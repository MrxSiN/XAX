# Checked int32 cells and BFX `03` (release 0049, issue #266)

BBC's [int32 profile design](https://github.com/MrxSiN/BBC/blob/main/docs/26_INT32_PROFILE.md) defines the language,
the statuses and the record. This page says what XAX's side does and where it stops. The batches are in
[transactions/int32/](transactions/int32/README.md); the decision is ADR-440.

## The record

```text
Success: 42 46 58 00 | 03 | profile | 00     | body | FF
Failure: 42 46 58 00 | 03 | profile | status
```

- The decoder accepts only id `03` and profile `00` or `01`. Id `02` and any other profile are rejected (decoder
  status 7 for an unknown profile). MUL (`02 d k`) in profile `01` is decoder status 5.
- `compile_bfx` takes the profile in the level word: bit 256 is int32. Level `1` with profile `00` is the only
  combination that takes the `-O1` rewrite. An int32 record is always the unfolded `-O0` body.
- `compile_bfx` writes the profile byte itself, after the record writer returns.

## The command line

```text
bbc compile <target> [-O0|-O1] <output> --cells int32 < program.bf
bbc bind <target> [-O0|-O1] --cells int32 < program.bf > program.edit
bbc emit-bfx [-O0|-O1] --cells int32 < program.bf
```

The pair `--cells int32` may stand anywhere after the program name. `argc` and `argv` hide it from the rest of the
command line, and `compile_bfx` gets bit 256. Without it, every output is byte-identical to release 0048's `bbc.exe`.
Any other `--cells` value is a usage error (exit 4). The usage text does not mention the option yet.

## What runs

| Target | `--cells int32` |
|---|---|
| `windows-x86_64`, `android-arm64` | Runs: checked int32 cells, status 4 when a cell would leave int32, status 5 on `.` outside 0 … 255 |
| `android-arm64-jni:<symbol>` | Builds (the standard importer); not run on a phone yet |
| `windows-x86_64-io`, `android-arm64-io` | Declined: the callback importer returns status 7, `bbc` exits 4 |

A compiled executable's exit code is the decision's status.

## Limits

- No folded int32 instructions: `-O1` gives the same program as `-O0`. CLEAR and ADD for profile `01` (BBC's design)
  are not lowered yet.
- The callback forms decline profile `01`. There, status 4 already means "the host ended the input" and 5 "a read value
  outside 0 to 255", so int32 in the callback form needs new statuses.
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
