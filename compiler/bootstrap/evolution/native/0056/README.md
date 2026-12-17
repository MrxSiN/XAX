# Ledger 0056-h1: the H1 host families as `xax-host-v1` members (ADR-471, ADR-473)

The batches were applied with `../../evolve.sh apply`, one to each store. Both were written as native view text and
accepted by `xaxc verify`:

| Batch | Store | Replaced |
|---|---|---|
| `0056-h1-host-families.batch` | the driver | F827 `syscall_or_host`, F823 `host_call`, F618 `host_tail` |
| `0056-h1-host-families-x86-64.batch` | `xax_x86_64_general.xax` | F212, F134, F106 (the same three functions) |

The x86-64 store's functions match the driver's node for node. Only its smaller `b` view differs (2^28 words, its own
view type). The twin batch is therefore the same batch with that limit and type, and with that store's handles.

**Backend.** Each replacement wraps the function it replaces (ADR-400's wrapper pattern):

- `soh2(obj, n)`: `syscall_or_host`. When that gives no record, it calls `h1rec`.
- `h1rec(obj, n)`: `h1code` recognizes the member by abi, library, name and machine-operand count (docs/11 §19.2b).
  `h1rec` then writes a 12-word Linux system call record: `host_record`'s layout, at most four operand pairs, and the
  member code in word 11. The record makes the Linux path the ordinary inline syscall: `exit_group`, `read`, `write`,
  `close`, and `openat(AT_FDCWD, $0, flags, mode)` with literal operands.
- `hcall2(obj, rec)`: `host_call`, except for an H1 record. For an H1 record it emits the member's Windows template up
  to its last `call [rip + slot]` and returns that import's declaration, which `foreign_call` records as it records its
  own. Each earlier import call in the template goes through `h1rel`, which records it in `foreign_call`'s
  import-call list (`W[S+110]`, count `W[S+111]`, at most 16384).
- `htail2(rec, x)`: `host_tail`, except for an H1 record. For an H1 record it emits the slot and the template's tail.
- `h1imp(j)`: the object index of the store's `win64-c` declaration of import `j`, or NONE when the store has none.

**Windows templates** (rcx, rdx, r8 already hold the operands, with the stack ready for a call):

- `read`, `write`: `sub rsp, 64`; save rcx, rdx, r8; `_setmode(fd, 0x8000)`; restore; `add rsp, 64`; `call _read` or
  `_write`; `movsxd rax, eax`.
- `close`: `call _close`; `movsxd rax, eax`.
- `exit`: `call ExitProcess`.
- `open_read`, `open_write`: allocate 4144 bytes of stack, touching the page below first. Convert the NUL-terminated
  WTF-8 path to UTF-16 in a 2048-unit buffer, checking every continuation byte. A bad sequence or an overlong path
  gives `rax = -1` with no call. Otherwise `_wopen(buffer, 0x8000 or 0x8301, 0x180)`; `movsxd rax, eax`; free the
  stack.

**Evidence (EXECUTED, 2026-12-17).**

- Program: `h1-linux.xax` is a construct (`linux-x86_64`). Its `main` uses only H1 members and ADR-400's
  `commit`/`free`. It writes `ok\n` to `h1.tmp`, reads it back into a buffer it has overwritten, writes the buffer to
  stdout, closes descriptor 99, opens the missing file `h1.nope`, and exits with
  `3 + 4 + 10·(close < 0) + 20·(open < 0)`.
- Carrier: a never-called function holds the `win64-c` declarations.
- Targets: `h1-windows.xax` is the same store with the PE target swapped in. Both were built by the candidate compiler
  (the pinned Windows seed's build of this driver's request).
- Results on both hosts: Windows 11 exits 37, stdout `ok\n` (binary mode: no CR), and `h1.tmp` holds `ok\n`. Linux
  x86-64 under WSL 2 behaves the same: exit 37, stdout `ok\n`, `h1.tmp` holds `ok\n`.
- `strace` shows the expected calls: `openat(AT_FDCWD, "h1.tmp", O_WRONLY|O_CREAT|O_TRUNC, 0644)`, ...,
  `close(99) = -EBADF`, `openat(..., "h1.nope", O_RDONLY) = -ENOENT`, `exit_group(37)`.
- C2: the candidate compiler's build of its own request is byte-identical to the candidate (Windows), since the driver
  calls no H1 member.
- An unknown member (`host.process` `quit`) is rejected as `XAX.FOREIGN.ABI` / `NATIVE-FOREIGN-ABI`.
- A store without the `_setmode` declaration fails the PE build with no diagnostic record. That case gets a rejection
  in WP5's `HOST-FAMILY-UNSUPPORTED` sub-batch.

## Ledger 0056-h1-arguments: the argument members (ADR-474)

| Batch | Store | Replaced |
|---|---|---|
| `0056-h1-arguments.batch` | the driver | F601 `foreign_call` (whose callees ledger 0056-h1 changed) |
| `0056-h1-arguments-x86-64.batch` | `xax_x86_64_general.xax` | F234 (the same function) |

`foreign_call` is defined again from its view with two calls added and its three host callees switched to new
definitions. Replacing only `foreign_call` drops the 0056-h1 wrappers, which nothing else calls.

- In block B704, the Linux branch that chooses a startup read, `fc_start` becomes `h1start(fc_obj, fc_n, fc_start)`.
  For `argument_count`, `argument_length` and `argument_copy` that is the startup read `argc`, `arg_length` or
  `arg_copy`.
- In block B756, on the Windows import path before `host_call`, `h1ext(fc_rec, fc_saved)` stores `argument_copy`'s
  destination extent (`foreign_call`'s `extent` of operand 1) in the member's record.
- Windows templates: `GetCommandLineW`, `CommandLineToArgvW` and `LocalFree`. In between, the count, or a walk of the
  argument's UTF-16 units that sums or writes their WTF-8 bytes. The copy writes only whole sequences that fit the
  extent, which is an imm32 taken from the record. An index at or past the count is `ud2`.

**Evidence (EXECUTED, 2026-12-17).**

- Program: `h1-arguments-linux.xax` (and `h1-arguments-windows.xax`, the same store with the PE target). It copies
  argument 1 into a 64-byte view, writes the copied bytes and exits with `count + 16 · (length ≠ copied)`.
- Results, built by the candidate and identical on Windows 11 and Linux x86-64 (WSL 2):
  - `"héllo wörld 𝄞"` gives exit 2 and the argument's UTF-8 bytes (the surrogate pair as 4 bytes);
  - a 70-byte argument gives exit 18 and 64 bytes;
  - no argument traps (exit 132).
- Linux keeps bytes that are not UTF-8 (`ff fe`).
- On Windows an unpaired surrogate `a\uD800b` gives `61 ed a0 80 62`.
- The 0056-h1 program still exits 37 with the same output on both hosts, and C2 equals C1 on Windows.

## Ledgers 0056-h1-unsupported-member and -import: `HOST-FAMILY-UNSUPPORTED` (ADR-475)

Two transactions per store, each with one `replace`: the first adds `h1rej` and replaces `h1rec`, the second replaces
`hcall2`.

- `h1rej(obj, which, j)` writes the record as `reject_at` does. It writes only when diagnostics are on (`W[S+212]`) and
  no record exists yet (`W[S+152]`). It sets both flags and returns NONE.
- The record is `XAX.NATIVE.HOST`, the function's CID (`graph(W[W[S]+151])`, dereferenced), `HOST-FAMILY-UNSUPPORTED`,
  the expected value, then the member.
- `h1rec` calls it for an `xax-host-v1` declaration with library `host.` that no member matches. `hcall2` calls it when
  `h1imp` finds no declaration of an import a template needs.

**Evidence (EXECUTED, 2026-12-17, candidate compiler).**

- `h1-unknown-member.xax` (exit member renamed `quit`) is rejected on Linux and on Windows (PE target) with
  `XAX.NATIVE.HOST`, `main`'s CID (the one `NATIVE-FOREIGN-ABI` named before), `HOST-FAMILY-UNSUPPORTED`,
  `host.process`, `quit`.
- `h1-missing-import-windows.xax` (no `_setmode` declaration) is rejected with expected `msvcrt.dll _setmode` and
  actual `write`.
- The file and argument programs above still give the same results on both hosts.
- C2 equals C1 on Windows for this candidate.

## Ledgers 0056-jvm-callback-boolean: a `Z` parameter in a JVM callback (ADR-476, issue #401)

One transaction per copy of the JVM program (`xax_jvm_general.xax`, `xax_android.xax`, driver). Each widens
`jk_callbacks`' first `c == 73` test (`I`, in the parameter-code chain) to `c == 73 | c == 90`, so a one-letter `Z`
parameter takes `I`'s code.

**Evidence (EXECUTED, 2026-12-17, candidate compiler).**

- `jvm-callback-boolean-request.xax` is a JVM library request: callback `bits<1> -> bits<32>` = `zext(b) + 5` as
  `p/BoolFn.apply(Z)I`, entry `p/Run.run(cb)` = `apply(true) * 10 + apply(false)`.
- `resolve` then `build` give the reference's JAR (byte-identical). JBR 25 with `-Xverify:all` returns 65 for the entry.
- The pinned seed rejects it with `JVM-ENTRY-SIGNATURE` (`apply(Z)I`, `[[I], [I]]`).
- C2 equals C1 on Windows.

## Ledgers 0056-unresolved-cid: the rejection bank quotes `unresolved` (ADR-477, issue #394)

`cid(o)` in the store verifier and in the driver: for `o` past the objects, block B1 writes the text `unresolved`
instead of marking the record bad.

**Evidence (EXECUTED, 2026-12-17).**

- WSL 2: the render test's 14 unrendered contract records (`GROUP_ENTRY_CONTRACT`, `FUNCTION_RETURN_CONTRACT`, all with
  an unresolved contract) are rendered, and the test passes.
- Windows: the driver verifies.
- Windows: C2 equals C1 for the candidate compiler.

## Ledgers 0056-h1-error-call, -tail, -fold: portable error classes (ADR-478)

Three transactions per store, each with one `replace`:

- **`-call`** replaces `hcall2`. It checks every import of a member's template first (`HOST-FAMILY-UNSUPPORTED` on a
  missing one), then emits the template up to the member's own call. `h1imp` and `h1rej` gain `_errno`.
- **`-tail`** replaces `htail2`. After the own call's slot, the tail is emitted, including the `_errno` call through
  `h1rel`.
- **`-fold`** adds `h1fold` after `foreign_call`'s `syscall` (block B966). For a `host.file` member it emits the Linux
  fold of `-errno`.

**Evidence (EXECUTED, 2026-12-17, candidate compiler).**

- `h1-errors-linux.xax` and `h1-errors-windows.xax`, the same construct for both hosts:
  `close(99)`, `open_read("h1.nope")`, and `open_write("h1dir")` on a directory. The three results go to standard
  output, and the exit is `class(close) + 8 * class(missing) + 64 * class(directory)`.

  | Host | close | missing | directory | exit |
  |---|---|---|---|---|
  | Windows 11 | -2308 | -513 | -3330 | 140 |
  | Linux (WSL 2) | -2308 | -513 | -5378 | 140 |

- The file and argument programs keep their results on both hosts (37; "héllo wörld 𝄞" with exit 2). Their stores now
  declare `_errno`. The older evidence stores above lack it and are rejected by this compiler.
- A store without the `_errno` declaration is rejected with `msvcrt.dll _errno`, `open_write`.
- C2 equals C1 on Windows, and the request is the driver's.

## Ledgers 0056-pe-icon: the Windows application icon (ADR-479, issue #405)

| Batch | Store | Replaced |
|---|---|---|
| `0056-pe-icon.batch` | the driver | F734 `pe` (the PE writer) |
| `0056-pe-icon-x86-64.batch` | `xax_x86_64_general.xax` | F86 (the same function) |

Each batch adds two functions and replaces `pe` with the wrapper (ADR-400's pattern):

- `pe2()` runs `pe`, then looks for reference-free TARGETs whose identity starts with `windows-pe-icon-v1`. Without
  one it returns `pe`'s result, so the image is unchanged. With one it checks the ICO data and appends the `.rsrc`
  section at the file end, which is already on a 512-byte boundary. It then patches `NumberOfSections`,
  `SizeOfInitializedData`, `SizeOfImage`, data directory 2 and a new section header. Its RVA is the old
  `SizeOfImage`. The section is written in the ELF buffer (`_ra` slots 222 and 223), within the buffer's
  capacity.
- `icorej(k, which, n)` writes the rejection as `reject_at` does (only with `I_OK` set and no earlier record):
  `XAX.WINDOWS.RESOURCE`, the carrier's CID, then `PE-ICON-UNIQUE` or `PE-ICON-DATA` with its actual value.

**Evidence (EXECUTED, 2026-12-17, Windows 11, candidate compiler).** The stores are constructs with the carrier as a
module member:

- `pe-icon.xax`: an executable whose `main` exits 42. Its icon has a 32×32 PNG image (red) and a 16×16 32-bit
  BMP image (green). The built image runs and exits 42. `ExtractAssociatedIcon` gives the red 32×32 image.
  `FindResource` finds `RT_ICON` 1 (99 bytes), `RT_ICON` 2 (1,128 bytes) and `RT_GROUP_ICON` 1 (34 bytes), and
  `LoadImage(…, 16, 16)` gives the green image.
- `pe-icon-dll.xax`: a DLL exporting `Add` with the same icon. It loads, `Add(40, 2)` is 42, and Explorer's
  extraction gives the red image.
- `pe-icon-none.xax`: the same program without the carrier. Its image is byte-identical to the seed's build.
- Rejections: `pe-icon-bad-header.xax` (type 2) and `pe-icon-bad-short.xax` (4 bytes) give `header`.
  `pe-icon-bad-entries.xax` (100 entries) gives `entries`. `pe-icon-bad-offset.xax` (an image past the end) and
  `pe-icon-bad-format.xax` (a `GIF8` image) give `image`. `pe-icon-two.xax` gives `PE-ICON-UNIQUE` with actual 2.
- C2 equals C1 on Windows for this candidate, because the driver has no icon carrier.

## Ledgers 0056-on-demand: the `host.memory` `on_demand` member (ADR-480, OI-70 WP6 part 1)

| Batch | Store | Replaced |
|---|---|---|
| `0056-on-demand-record` | driver, x86-64 | `h1rec`, with `h1code` and `h1rej`: the member table gains `host.memory` `on_demand` (code 10, record number 39, no operands) |
| `0056-on-demand-call` | driver, x86-64 | `hcall2`, with `h1imp`, `h1rel` and `h1rej`: the Windows template and its imports |
| `0056-on-demand-tail` | driver, x86-64 | `htail2`, with `h1imp` and `h1rel`: the template's tail |
| `0056-on-demand-fold` | driver, x86-64 | `h1fold`: on Linux the member takes back the 7 bytes of its `mov eax, 39; syscall` |

The member was added last, so the codes of the earlier members are unchanged. The Windows template
(`AddVectoredExceptionHandler(1, handler)`, then a jump over the handler):

- The handler saves `GetLastError`. Unless the exception is `0xC0000005` with at least two parameters, it returns 0
  (`EXCEPTION_CONTINUE_SEARCH`).
- `VirtualQuery` on the faulting address must give `MEM_RESERVE` and `MEM_PRIVATE`.
- The handler commits the 1 MiB-aligned chunk around the address, clamped to the reserved run, with
  `VirtualAlloc(MEM_COMMIT, PAGE_READWRITE)`.
- It restores the last error and returns -1 (`EXCEPTION_CONTINUE_EXECUTION`), or 0 when the commit fails.

**Evidence (EXECUTED, 2026-12-17, the candidate C0: the pinned Windows seed's build of this driver's hosted request).**

- `on-demand-linux.xax` reserves 1 GiB (ADR-400 `reserve`) and calls `on_demand`. It stores 7 at offset
  2^29 + 12345 with no commit, loads the value back, frees the region and exits with 6 times the value.
  `on-demand-windows.xax` is the same store with the PE target. `on-demand-none-windows.xax` has no `on_demand` call.
- Windows 11: `on-demand-windows` exits 42; `on-demand-none-windows` faults (exit 139 under Git for Windows' `sh`).
- Linux x86-64 (WSL 2): the image is byte-identical with or without the call, and it exits 42.
- C2 equals C1 on Windows (`f4ef8f29…`). The existing H1 programs build identically.

**Part 2 (not in these ledgers).** The driver's `main` and host functions switch to H1 members and `main` calls
`on_demand` first. The Windows request is then `request.sh <driver> x86_64-windows-pe-v1.target`, with no rewrite.
This was EXECUTED on a scratch copy built by C0: the shared request built a Windows compiler S1 (24,092,160 bytes).
S1 runs, builds the H1 and icon programs byte-identically to C0, and rebuilds its own snapshot byte-identically
(C2 = C1, `bc0f0ee6…`). The pinned 0055 seeds cannot build that driver, so it lands after release 0056's first
rotation (ADR-480 (5)).

## Ledger 0056-verifier-hardening

| Batch | Store | Replaced |
|---|---|---|
| `0056-verifier-hardening` | driver | one driver function (CID `0fe3dfe8…`), by a definition with two added checks (118 nodes) |

Verifier hardening. The ledger has no x86-64 twin: the function exists only in the driver.

**Evidence (EXECUTED, 2026-12-17, Windows 11, the candidate built by the pinned Windows seed from this driver).**

- All 209 stores under 2 MB in `compiler/tests`, `compiler/stdlib`, `compiler/integration` and
  `evolution/native` give the same exit status and a byte-identical record as on the candidate without this ledger.
- C2 equals C1 on Windows.

## Ledgers 0056-h1-record-word: only H1 records carry a member code (fix to 0056-h1-error-fold)

| Batch | Store | Replaced |
|---|---|---|
| `0056-h1-record-word` | driver | F972 `soh2` |
| `0056-h1-record-word-x86-64` | `xax_x86_64_general.xax` | F232 `soh2` |

`h1fold`, `hcall2` and `htail2` treat a record as an H1 member's when its word 11 holds a member code. An ordinary
system call record from `syscall_or_host` is 15 words: word 11 is the fifth operand's tag, and with at most four
operands nothing writes it, so it can hold a stale value. When that value matched a `host.file` code, `foreign_call`
emitted the error-class fold after an ordinary system call (for example `exit_group`), and an ordinary call's
`-errno` result was folded. `soh3` replaces `soh2`: when `syscall_or_host` gives a record with at most four
operands, it writes 0 to word 11 before returning it. Tags are 0 or 1 and member codes of `host.file` are 2 to 6, so
a record with five or more operands cannot match either.

**Evidence (EXECUTED, 2026-12-17).**

- `test_xax_selfhost_general_view.py::test_random_programs` failed from `-fold` on (trials 7 and 29: the fold after
  `exit_group`) and passes with this x86-64 store. `test_xax_selfhost_general_build.py`, `test_xax_linux.py`,
  `test_xax_c_import.py`, `test_xax_stdlib.py` and the view tests pass (86 tests, WSL 2, the release 0056 candidate
  seed).
- The H1 error-class programs keep their results with the candidate C1 (`adde019e…`): Windows 11 -2308, -513, -3330;
  Linux (WSL 2) -2308, -513, -5378; exit 140 on both.
- C2 equals C1 on Windows. `evolve.sh check` passes.
