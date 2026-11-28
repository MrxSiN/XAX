# Edit engine: packing its byte-per-word regions (ADR-423 amendment 4, option 3)

Design note, 2026-11-29 (release 0046). Not adopted; it records what option 3 would take and when it pays.

## What the engine keeps one byte per word

The driver's edit engine stores byte data in the 64-bit-word workspace one byte per word (ADR-423 amendment 4,
"Finding"). The live layout after release 0044 (amendment 4, "Order chosen"):

| Region | Start (word) | Size (words) | Holds |
|---|---|---|---|
| Batch or record file | (input region) | 2^24 (16 MiB) | the `xaxc edit` input; past it, `DRIVER-FILE-CAPACITY` |
| Preimages | 65,208,320 | 2^26 | each new object's canonical bytes, for hashing |
| New-object table | 81,985,536 + 48 Mi | — | one row per new object (words, not bytes) |
| Writer's batch | 82,575,360 + 48 Mi | 81,920,000 | the output store's bytes before they are written |

So 16 Mi + 64 Mi + 78 Mi words (about 1.25 GiB of the 8 GiB workspace) hold bytes at an eighth of their density.

## Option 3

Store those regions packed, eight bytes to a word, with two helpers that every byte access goes through:
`@getb(base, i)` loads word `base + i / 8` and shifts and masks byte `i % 8`, and `@putb(base, i, b)` reads, merges
and writes the word back (the read-modify-write the native tools already use for byte stores, see the request
tool). The region sizes in bytes stay as they are; their sizes in words shrink by 8.

Staging, one sub-batch each, every one replayed from genesis (it changes the edit engine, ADR-433 (2)):
1. Add `@getb`/`@putb` and convert the writer's batch: its producer (the store writer) and its one consumer (the file
   write, which can then write whole words).
2. Convert the preimage region: the object encoder writes it, BLAKE3 reads it (BLAKE3 takes words, so it gets
   faster).
3. Convert the input file region: the batch and record parsers read it byte by byte.

## Cost and gain

- Gain: about 140 Mi words of the workspace back, and the input limit could grow from 16 MiB to 128 MiB in the same
  space. Writing the output store and hashing preimages read whole words instead of bytes.
- Cost: each byte access becomes a shift, a mask and (for stores) a read-modify-write; the parsers are byte loops,
  so a batch's parse gets slower by roughly 2 to 3 times, a small part of an `edit` (most of it is verifying the
  input store: listing the driver took 82 s and `verify` 103 s on Windows 11, 2026-11-28).
- Risk: every edit-engine function that touches these regions changes, so every later transaction must replay to
  the same stores; a genesis replay checks it.

## When to do it

Not now. The limit that blocked release 0044 was the 16 MiB input for a 176 MB whole-driver batch; packing raises the
input to 128 MiB, which still would not hold it, and grouped batches (option 1) did the job. The writer's batch holds
the largest store (73 MB) with room to spare. Option 3 pays when a store approaches 80 MB, or when one batch must be
larger than 16 MiB and cannot be split: then the input region alone (step 3) is the change to make.
