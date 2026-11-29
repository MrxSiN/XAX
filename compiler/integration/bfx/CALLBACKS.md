# BFX callback decisions (release 0047)

A callback decision calls its host for every `,` and `.` while it runs, instead of taking all its input up front and
returning its output at the end. `bbc` builds one for two new targets:

| Target | Artifact | Host request |
|---|---|---|
| `android-arm64-io` | AArch64 shared object (`android-arm64-v8a-shared-v5`) | [bbc-android-arm64-io.xax](bbc-android-arm64-io.xax) |
| `windows-x86_64-io` | PE32+ DLL | [bbc-windows-x86_64-io.xax](bbc-windows-x86_64-io.xax) |

```text
bbc compile <android-arm64-io|windows-x86_64-io> [-O0|-O1] <output> < program.bf
bbc bind    <android-arm64-io|windows-x86_64-io> [-O0|-O1] < program.bf > program.edit
```

The existing targets, the importer they use and every decision they produce are unchanged. Decision: ADR-438.

## C interface

```c
typedef int32_t (*bfc_io_fn)(uint32_t x, uint64_t ctx);
uint64_t bfc_io_v1(uint8_t *tape, uint64_t ctx, bfc_io_fn io, uint64_t limits);
uint64_t bfc_io_abi_v1(void);  /* returns 1 */
```

AAPCS64 on Android, Win64 on Windows; all four arguments travel in registers.

| Instruction | Call | Host answer |
|---|---|---|
| `,` | `io(256, ctx)` | 0 to 255: the byte; -1: end of input (status 4); anything else: status 5 |
| `.` | `io(byte, ctx)` | 0: accepted; anything else: refused (status 2) |

| Status | Meaning |
|---:|---|
| 0 | The program ended |
| 1 | The tape pointer left the tape (first crossing, as in the other decisions) |
| 2 | The host refused a write |
| 3 | A 32-bit half of `limits` is above 2,147,246,079 (pass 0: `limits` is reserved for the liveness budget) |
| 4 | The host ended the input |
| 5 | The host returned a read value outside 0 to 255 and other than -1 |

- `tape` must be a zero-filled, writable 2,147,246,080-byte region (the decision's view; a lazily committed
  reservation costs only the pages a program touches: `mmap` with `MAP_NORESERVE` on Android, `MEM_RESERVE` plus
  commit on Windows). The decision does **not** clear it: cells a host keeps between calls stay as they are, so a
  persistent tape prefix is the host's choice, and the host clears the rest. After a nonzero status the tape is
  unspecified.
- Calls are synchronous on the caller's thread; the decision keeps no state outside the tape.
- `ctx` is passed to `io` unchanged.

## How it is built

`imp_io` is a copy of BBC's importer that writes the callback form; `imp_sel` and `frame_sel` choose it and the new
framing `frame_io` for the two targets (`bbc` stores the target as 2 or 3 where the existing targets are 0 and 1).

- Decision blocks carry the tape view only; the input and output views are gone, so the decision has four machine
  parameters (tape, ctx, io, limits).
- `,` and `.` call a helper `(x, io, ctx) -> io(x, ctx)` (`fa52fbf8…`, contract `(bits32, bits64) -> bits32`) with
  `call.direct`; the helper holds the only `call.indirect`, because the AArch64 frame path, which a function with a
  borrowed view takes, declines indirect calls. The helper and the function pointer type (`fff9644b…`) sort after
  the importer's fixed references, so no existing reference index moves. A program without `,` or `.` does not
  reference the helper (a flag the pre-pass sets).
- The tape reset loop starts at 65,536, so it never runs.
- A host request is a package with two modules: `bfc_io_abi_v1` (the build entry) and the decision with its
  `bfc_io_v1` export. `frame_io` writes one `REPLACE_REFERENCE` of the second module, with the export symbol and
  module objects it hashes (an export symbol names its function's CID in its body, so it is rebuilt per program).

## Transactions

[transactions/callbacks/](transactions/callbacks/): one batch per store (`bbc.xax`, `bbc_request.xax`; they differ
only in the root line). Each defines `imp_io`, `frame_io`, `imp_sel`, `frame_sel` and the changed `compile` (F1063)
and `bind` (F97), and replaces those two. Apply with `xaxc edit <store> <batch> <out>`, then `xaxc verify <out>`.

The host requests were made once with the generic `xax_build` constructors from a short external script (not
committed); their placeholder decision is `imp_io`'s decision for `,.`, so the helper is reachable before binding.

## Limits

- BBC's usage message does not list the two targets yet.
- The liveness budget of #267 is not implemented; `limits` is reserved for it.
- Cells are 8-bit and wrap (#266 adds 32-bit cells).
- `bbc compile android-arm64-io` needs the release 0047 driver inside `bbc.xax` (ledger `0047-android-shared-*`,
  ADR-437); until BBC's stores take it at rotation, `bbc bind android-arm64-io` plus `xaxc edit`, `resolve` and
  `build` with the 0047 driver builds the shared object.
- hanoi at -O1 does not build as an Android shared object in either decision form; its DLL builds.

## Evidence

[callbacks_evidence.json](callbacks_evidence.json).
