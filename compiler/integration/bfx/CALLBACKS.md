# BFX callback decisions (release 0047; liveness budget release 0048)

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

The existing targets, the importer they use and every decision they produce are unchanged. Decision: ADR-438
(its 0048 amendment adds the liveness budget). A Java caller gets the same decision through
`android-arm64-jio:<symbol>` (release 0053, [JNI.md](JNI.md#jni-io-the-callback-form-from-java-release-0053-issue-342)).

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
| 3 | A 32-bit half of `limits` is above 2,147,246,079 |
| 4 | The host ended the input |
| 5 | The host returned a read value outside 0 to 255 and other than -1 |
| 6 | The liveness budget ran out: more than N loop-body entries since the last read (release 0048) |
| 7 | int32 cells only: a cell would leave int32 (release 0060) |
| 8 | int32 cells only: `.` on a cell outside 0 to 255; the host is not called (release 0060) |

- `tape` must be a zero-filled, writable 2,147,246,080-byte region (the decision's view; a lazily committed
  reservation costs only the pages a program touches: `mmap` with `MAP_NORESERVE` on Android, `MEM_RESERVE` plus
  commit on Windows). The decision does **not** clear it: cells a host keeps between calls stay as they are, so a
  persistent tape prefix is the host's choice, and the host clears the rest. After a nonzero status the tape is
  unspecified.
- `limits`: the low 32 bits are the liveness budget N, the high 32 bits are reserved (pass 0). N = 0 means no
  budget. Otherwise the decision allows at most N loop-body entries between two reads and returns status 6 at the
  next one: the first entry counts, every jump back into the body counts, and each `,` that reads a byte starts the
  count again from 0. A folded group counts none: BBC's -O1 writes a clear loop as CLEAR and a multiply loop as
  `[`, then only ADD, MUL, CHECK and MOVE, then CLEAR, then `]` (its body runs at most once); -O0 folds nothing, so
  every loop counts there. The G29 host uses N = 100,000.
- **int32 cells** (`--cells int32`, release 0060, [INT32.md](INT32.md)): the tape is the same region, read as
  536,811,520 little-endian signed 32-bit cells at 4-byte steps. `,` stores 0 to 255. The plain forms' statuses 4 and
  5 mean something else here, so the two int32 failures have their own numbers, 7 and 8. A budget failure is still 6.
- Calls are synchronous on the caller's thread; the decision keeps no state outside the tape.
- `ctx` is passed to `io` unchanged.

## Linking it into a Windows host (#268)

`bbc compile windows-x86_64-io` writes a PE32+ DLL (internal name `bbc.dll`) that exports `bfc_io_abi_v1` and
`bfc_io_v1` and nothing else. It has no imports, no entry point (`DllMain`) and no data section, and loads at any base.

- **Calling convention:** Win64 for both the export and `io`: `tape` in `rcx`, `ctx` in `rdx`, `io` in `r8`, `limits`
  in `r9`, the status in `rax`; `io` gets `x` in `ecx` and `ctx` in `rdx` and returns in `eax`.
- **Loading:** `LoadLibraryW` and `GetProcAddress(h, "bfc_io_v1")`, or load-time linking through an import library
  made from a two-line `.def` file (`lib /def:bbc.def /machine:x64`); an in-process COM server loads it the same way.
- **Ownership:** the host owns the tape, `ctx` and `io`. Reserve the 2,147,246,080 bytes with `VirtualAlloc`
  (`MEM_RESERVE | MEM_COMMIT` charges commit for the whole region but uses physical pages only for touched cells;
  committing on demand, for example from a vectored exception handler as `bbc.exe`'s own views do, avoids the
  charge). The decision writes only the tape and calls only `io`.
- **Threads:** a call runs on the caller's thread; with separate tapes, calls on several threads at once are
  independent.
- **Reentrancy (#350):** `io` may call `bfc_io_v1` again, of the same DLL or another, with another tape: the DLL has
  no writable section and keeps no state outside the tape. Two calls that are running at the same time must not share
  a tape; that is a data race on the tape, and its result is undefined. Checked on Windows 11 (2026-12-11, EXECUTED):
  the PE has only `.text` and `.edata`, neither writable, and 800 calls of `,[.>,]` on 8 threads at once, 80 of them
  re-entering the DLL from inside `io`, all returned status 4 with their own input echoed.
  The Android shared object (`android-arm64-io`) has one writable segment, and it is exactly its `.dynamic` section,
  so the same holds by construction; it has not been run on several threads.
- **Unwinding:** the DLL has no unwind data (`.pdata`), so `io` must return normally: no C++ exception, SEH
  unwind or `longjmp` may cross the decision. To stop a run from `io`, return -1 at a read or a nonzero value
  at a write.

This is the whole answer to #268: a decision DLL with a named export, a host-callback entry from C and a written
ABI. No plain-form DLL (the `bfc_call_v1`-style whole-input entry) is built, because the callback form does
everything it does (a host can feed a buffer through `io`) and BBC#15 needs the callbacks; no COFF object or
static library is built, because both of BBC#15's x64 binaries (`g29ctl.exe` and the COM DLL) can load a DLL, and
a COFF writer would be a new artifact kind in the driver with no consumer. The 32-bit x86 build (#269) is deferred: ADR-441.
EXECUTED from a C host: an import library, `LoadLibraryW`, a commit-on-touch tape, two threads and a load
away from the preferred base (`callbacks_evidence.json`, #268).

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
- The liveness budget (release 0048): the decision blocks' second parameter, the input position the callback form
  never used, is the loop-entry count (0 on entry). The pre-pass gives each `[` one more block, its check block,
  right after its test block; both bracket tests enter the body through it. A check block adds 1 to the count and
  goes to block 3 when the count before the entry is above N - 1 (unsigned, so N = 0 never faults), else to the
  body; a folded group's check block only jumps to the body. A helper, `fold`, scans the `[`'s body in the record
  to tell the two apart. A `,` that stored its byte passes 0 as the count. Block 3, the `limits` status, returns
  3 + 3 x its second parameter: B0 passes 0 (status 3) and a check block 1 (status 6), so B0, its constants and
  the reference indexes are unchanged (with int32 cells it returns 3 + the parameter, which is 0, 3, 4 or 5); the blocks after a `[` move up by one per earlier `[`.
- A host request is a package with two modules: `bfc_io_abi_v1` (the build entry) and the decision with its
  `bfc_io_v1` export. `frame_io` writes one `REPLACE_REFERENCE` of the second module, with the export symbol and
  module objects it hashes (an export symbol names its function's CID in its body, so it is rebuilt per program).

## Transactions

[transactions/callbacks/](transactions/callbacks/): one batch per store (`bbc.xax`, `bbc_request.xax`; they differ
only in the root line). Each defines `imp_io`, `frame_io`, `imp_sel`, `frame_sel` and the changed `compile` (F1063)
and `bind` (F97), and replaces those two. Apply with `xaxc edit <store> <batch> <out>`, then `xaxc verify <out>`.
The two `0048-bfx-liveness-*` batches (release 0048) define `@fold` and the budget importer `@imp_io2` and replace
`imp_io` (F244); their parents are BBC's stores after `transactions/jni/`.

The host requests were made once with the generic `xax_build` constructors from a short external script (not
committed); their placeholder decision is `imp_io`'s decision for `,.`, so the helper is reachable before binding.

## Limits

- Cells are 8-bit and wrap, or checked 32-bit with `--cells int32`.
- hanoi at -O1 does not build as an Android shared object in either decision form; its DLL builds.
- hanoi at -O0 declines as a callback DLL (exit 5), with and without the liveness budget (EXECUTED 2026-11-30).

## Evidence

[callbacks_evidence.json](callbacks_evidence.json).
