# Checked int32 cells and BFX `03` (release 0049, issue #266; folding and callbacks release 0060, issue #455)

BBC's [int32 profile design](https://github.com/MrxSiN/BBC/blob/main/docs/26_INT32_PROFILE.md) defines the language,
the statuses and the record. This page says what XAX's side does and where it stops. The batches are in
[transactions/int32/](transactions/int32/README.md); the decisions are ADR-440 and ADR-492; the evidence is
[int32_evidence.json](int32_evidence.json) and [int32_fold_evidence.json](int32_fold_evidence.json).

## The record

```text
Success: 42 46 58 00 | 03 | profile | 00     | body | FF
Failure: 42 46 58 00 | 03 | profile | status
```

- The decoder accepts only id `03` and profile `00` or `01`. Id `02` and any other profile are rejected (decoder
  status 7 for an unknown profile). MUL (`02 d k`) in profile `01` is decoder status 5.
- `compile_bfx` takes the profile in the level word: bit 256 is int32. Level `1` takes the `-O1` rewrite in both
  profiles (since release 0060): the embedded `fold.bf` reads the profile byte in front of the body.
- `compile_bfx` writes the profile byte itself, after the record writer returns.

## The command line

```text
bbc compile <target> [-O0|-O1] <output> --cells int32 < program.bf
bbc bind <target> [-O0|-O1] --cells int32 < program.bf > program.edit
bbc emit-bfx [-O0|-O1] --cells int32 < program.bf
```

The pair `--cells int32` may stand anywhere after the program name. `argc` and `argv` hide it from the rest of the
command line, and `compile_bfx` gets bit 256. Without it, the profile `00` paths run.
Any other `--cells` value is a usage error (exit 4). The usage text does not mention the option yet.

## What runs

| Target | `--cells int32` |
|---|---|
| `windows-x86_64`, `android-arm64` | Runs: checked int32 cells, status 4 when a cell would leave int32, status 5 on `.` outside 0 … 255 |
| `android-arm64-jni:<symbol>` | Builds (the standard importer); not run on a phone yet |
| `windows-x86_64-io`, `android-arm64-io` | Runs since release 0060: status 7 when a cell would leave int32, status 8 on `.` outside 0 … 255 ([CALLBACKS.md](CALLBACKS.md)) |
| `android-arm64-jio:<symbol>` | Builds since release 0060 with the same statuses; not run on a phone yet |

A compiled executable's exit code is the decision's status.

## Folded instructions (release 0060)

| Record | Lowering in profile `01` |
|---|---|
| `00` CLEAR | Load; a negative cell fails with the overflow status; otherwise store 0. `[-]` on a negative cell counts down to −2³¹ and fails, so the statuses agree |
| `01 d k` ADD | Bounds check of `p + d`, then `cell + k` with an overflow check |
| `02`, `05` | Rejected by the decoder, as before: multiply loops stay loops |
| `03 d` CHECK, `04 n` MOVE | Bounds check of `p + d`; MOVE also steps the pointer |

- The decision addresses cells by byte offset, so `d` is scaled by 4 (`4|d|` is `|d|` rotated right by 30) and compared
  with the last cell's offset. One unsigned comparison finds both tape edges.
- ADD adds 2³¹ to the cell, adds or subtracts `|k|` with wrap-around, and compares unsigned: the sum is below `|k|`
  exactly when an increase leaves int32, and the biased cell is below `|k|` exactly when a decrease does.
- The order of failures is the source's: `fold.bf` ends an int32 segment at a turning point, at a change of sign and at
  `|k|` = 127, so each ADD fails exactly where one of its steps would, and ADDs run in path order. The proof is
  BBC's ([int32 profile](https://github.com/MrxSiN/BBC/blob/main/docs/26_INT32_PROFILE.md)).
- After a nonzero status the tape is unspecified, as in every form.

## Limits

- Multiply loops are not folded in profile `01`: a per-target product check would report an overflow where the source
  fails at the tape edge first.
- `hanoi` (BBC's largest test program) builds with `--cells int32` since release 0049 (ADR-442, the larger front-end
  regions and emission tables). Before that it was declined (exit 5): its int32 decision store is 8.0 MB against
  7.3 MB for the byte profile.

## Why `compile_bfx` writes the profile byte

The first version of the record writer read the level word itself, at offset 4 of its first buffer, and always
produced profile `00`. It looked like a miscompile, but it isn't one. The writer also uses that buffer as working
space, and its block 3 zeroes bytes 0 to 9 before the header block reads offset 4. `compile_bfx` reads the level word
on entry, before the writer runs, so it stores the profile byte after the writer returns. (Reduced 2026-12-02: the
writer alone, as a DLL, returns a zero level word and leaves the buffer's first 8 bytes zeroed; the header pattern
without the earlier blocks builds and runs correctly.)
