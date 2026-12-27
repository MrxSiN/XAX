# Release 0060 fixtures

## Windows, phone and GPU runs (2026-12-24)

These runs supersede the "NOT RUN" labels of the sections that point here.

- **Compiler under test.** The pinned 0059 Windows seed (SHA-256 `6c569cfc…`) builds the driver of `release/0060` at
  `06b180c6` (store `5e1fef1e…`) into C1, and C1 builds the same bytes again: 25,140,224 bytes, SHA-256 `e0b092585bc4f4526563888e923c847d63ad2c934768f40ac9d740be93418c73`.
- **Hosts.** Windows 11 Pro 10.0.26300 on an AMD Ryzen 9 5900HS; NVIDIA GeForce RTX 3060 Laptop GPU (driver 621.01)
  and AMD Radeon integrated GPU; a Pixel 8 Pro with Android 17.
- **Harnesses.** The loader, the thread test, the Vulkan host and the scripts are scratch files, not committed.

| Section | EXECUTED | Result |
|---|---|---|
| [`wndclass-name`](#wndclass-name-a-window-class-named-by-a-program-string-adr-495-issue-468) | seed's build, five runs; `verify` of the six stores | exit 54; the PE has the Linux build's hash; verdicts as in the table |
| [`winrt-delegate`](#winrt-delegate-a-winrt-delegate-object-written-in-xax-adr-518-issue-474), and the retained form | seed's build, five runs each; `verify` of the stores | exit 74 each; hashes as on Linux; verdicts as in the table |
| `winui-start` | seed's build, three runs with the installed Windows App Runtime 2.7.2 (x64), the pinned bootstrap DLL and the manifest of that section | exit 74 each: the window opens, the `Loaded` handler runs once, and both objects are freed exactly once |
| [`artifact`](#artifact-one-batch-turns-an-executable-into-a-windows-dll-adr-517-issue-472) | C1: both batches, `verify`, `build`, a loader | the committed stores; `fix.dll` has the Linux hash and gives `Run() = 6007`, `Mix(2,3) = 2003`; the refusing DLL fails to load with 1114; `artifact-two` rejects `EDIT-ARTIFACT-COUNT` |
| `protocol`, `failure`, `foreign-pointer`, `foreign-boundary` | C1: the 27 batches, `verify` of every store of the tables, eight builds, three runs each | the committed stores; verdicts as in the tables; hashes as on Linux; exit 42 |
| `stack` | C1: `verify` of the stores | verdicts as in the table; `build` rejects `compile-time-operation` |
| `entry-loop` | C1: batch, `verify`, `build`, three runs | the committed store; the Linux hash; exit 42 |
| `checked` | Pixel 8 Pro: `checked-edges-aarch64-linux`, three runs. Windows: a scratch executable that calls the five `edges` functions, three runs, and one executable for each of the 44 trapping rows of `checked-traps.tsv` | exit 0; exit 0; each trap ends the process with `0xC000001D`. With a wrong expectation put in, the edge programs exit nonzero |
| `jvm-library-lock` | C1: the four fixtures. OpenJDK 25.0.3 on Windows with `-Xverify:all`, 1, 4 and 16 threads, with and without `-Xint`; D8 9.4.14 and ART on the phone, the same thread counts | flags as in the table; no wrong sum; `jvm-callback-memory` rejects. `dexdump` shows the module's `entry` with one catch-all handler and three monitor instructions |
| `spirv` | C1 and the seed: the seven kernels, `spirv-val --target-env vulkan1.1`, both GPUs, 80 cases for each kernel, build and GPU (launch counts 64, 37, 1 and 0) | hashes as in the table; all valid; 2,240 of 2,240 results equal the reference executor's buffers and status word |

The 107 `declared_rejections` stores give the same records from C1 and from the seed on Windows.

NOT RUN: `failure`'s failure path (`SetEvent` succeeds), the module APK under libxposed, a device with DMA, and any
timing.

## `wndclass-name`: a window class named by a program string (ADR-495, issue #468)

These are program stores, not ledger transactions: no compiler store changes.

| Store | Made by | On | `xaxc verify` |
|---|---|---|---|
| `wndclass-name.xax` | `wndclass-name.batch` | `../0059/wndproc-static.xax` | accepts |
| `wndclass-name-lifetime-ok.xax` | the batch of the same name | `wndclass-name.xax` | accepts |
| `wndclass-name-ended-before-call.xax` | the batch of the same name | `wndclass-name.xax` | `MEMORY-EFFECT-LINEAR` |
| `wndclass-name-exposed-after-end.xax` | the batch of the same name | `wndclass-name.xax` | `MEMORY-LIFETIME-LIVE` |
| `wndclass-name-no-waiver.xax` | the batch of the same name | `wndclass-name.xax` | `MEMORY-ADDRESS-EXPOSE-WAIVER` |
| `wndclass-name-pointer-stored.xax` | the batch of the same name | `wndclass-name.xax` | `MEMORY-POINTER-STORE-LOCAL-PROVENANCE` |

`wndclass-name.xax` stores the exposed addresses of its window procedure and of the stack string `XaxClass468` in a
`WNDCLASSEXA`, registers the class, overwrites the string, creates a visible window by the returned atom, forces
`WM_PAINT`, reads the class name back, sends `WM_CLOSE` and unregisters the class. The exit code is 54: the procedure's
`WM_CLOSE` reply 42 (21 left by `WM_PAINT`, doubled once `DestroyWindow` succeeds), 1 for `UnregisterClassA`, and 11,
the name's length, counted only if the name read back is the one registered.

The declarations' object bytes in `wndclass-name.batch` came from a scratch encoder over the reference's declaration
builder (not committed); the graphs are hand-written view text.

### Run

Linux x86-64, from the repository root (Wine is not Windows evidence):

```sh
e=compiler/bootstrap/evolution; x=compiler/bootstrap/seed/xaxc-linux-x86_64; t=$(mktemp -d)
sh $e/request-tool/request.sh $e/native/0060/wndclass-name.xax $e/request-tool/x86_64-windows-pe-v1.target $t/req.xax
$x resolve $t/req.xax $t/res.xax && $x build $t/res.xax $t/wndclass.exe $t/prov
xvfb-run -a wine $t/wndclass.exe; echo $?
```

Windows x86-64, in Git for Windows' `sh`, from the repository root (`request.sh` then uses the Windows seed):

```sh
e=compiler/bootstrap/evolution; x=compiler/bootstrap/windows/xaxc-windows-x86_64.exe; t=$(mktemp -d)
sh $e/request-tool/request.sh $e/native/0060/wndclass-name.xax $e/request-tool/x86_64-windows-pe-v1.target $t/req.xax
$x resolve $t/req.xax $t/res.xax && $x build $t/res.xax $t/wndclass.exe $t/prov
$t/wndclass.exe; echo $?
```

### Evidence

EXECUTED 2026-12-23, Linux x86-64, the 0059 Linux seed: the six batches apply, `verify` gives the table's results, and
the reference gives the same verdicts and rules. The seed's PE is 2,560 bytes, SHA-256
`ebad8e85d0396b55e7dab93493961c0b2a1649266fa2a19ed13ae0549cbb7b75`, equal to the reference's; it exits 54 under Wine
9.0 with Xvfb. NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test ran these stores then;
`compiler/tests/test_xax_protocol.py` does since ADR-537.

## Ledger 0060-packed-container: the container buffer packed eight bytes to a word (ADR-496, issue #333)

`0060-packed-container.batch` on the driver redefines nine functions and replaces the topmost, F956 (the native image
build). The others are reached through it: F266, F491, F519, F889, F388, F929, F881 and F922.

- The sites are the 407 loads and stores whose address derives from state slot 222, the buffer's start. They were found
  by following that value through arithmetic, block parameters, calls and returns over every function's view.
- Each site reloads the slot, takes word `R + (A - R) / 8` and lane `(A - R) mod 8`, and reads or replaces that byte, as
  `../0018/README.md` describes. The allocation in F956 becomes `(cap + 7) / 8` words.
- The generator was a scratch script (not committed); the store is the source from now on.

Checks are in ADR-496 and `XAX_BENCHMARKS.md` §15.48.
## `protocol`: a typestate protocol checked through calls (ADR-508, issue #458)

Program stores, not ledger transactions. Each batch applies to `../0056/pe-icon-none.xax` (a Windows x86-64
executable); the store has the batch's name.

The protocol has one resource type per state, `resource<458, state>`, with the contract-owned flag (ADR-503,
[below](#contract-owned-a-resource-type-that-its-contract-owns-adr-503)) and no transitions. Three
`win64-c` declarations name the states: `CreateEventA` gives state 1, `SetEvent` takes state 1 and gives state 2,
`CloseHandle` takes state 2. The XAX functions `open`, `signal` and `finish` each wrap one declaration, and `main`
calls them with `call.direct`.

| Store | What the program does | `xaxc verify` |
|---|---|---|
| `protocol-ok` | open, signal, finish | accepts |
| `protocol-both-paths` | open, signal, branch on the status, finish on both paths | accepts |
| `protocol-wrong-order` | finishes before signalling | `GRAPH-CALL-CONTRACT` |
| `protocol-state-skipped` | moves state 1 to state 2 with `resource.transition` | `RESOURCE-STATE-TRANSITION` |
| `protocol-released-generically` | ends the value with `resource.release` | `RESOURCE-TERMINAL-ALLOWED` |
| `protocol-dropped-on-path` | one of two paths does not finish | `RESOURCE-EACH-CONTROL-PATH` |
| `protocol-duplicated` | signals the same value twice | `RESOURCE-LINEAR-CONTINUATION` |
| `protocol-look-alike` | passes a same-kind type that lists a transition to `signal` | `GRAPH-CALL-CONTRACT` |
| `protocol-foreign-wrong-state` | passes state 1 to the `CloseHandle` declaration | `FOREIGN-CALL-CONTRACT` |
| `protocol-callback-address` | takes the `win64-c` entry address of a function that takes the value | `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY` |

In `protocol-look-alike` the other type is only a parameter type of a module member (`member`), so the rejection is at
the call.

### Run

Linux x86-64, from the repository root (Wine is not Windows evidence):

```sh
x=<a compiler with ADR-503>; f=compiler/bootstrap/evolution/native/0060; t=$(mktemp -d)
$x build $f/protocol-ok.xax $t/protocol.exe $t/prov && wine $t/protocol.exe; echo $?
```

### Evidence

EXECUTED 2026-12-23, Linux x86-64, the 0059 Linux seed's build of the driver with `0060-contract-owned` (the 0059 seed
itself does not know the flag and rejects these stores with `TYPE-RESOURCE-CANONICAL`): the ten batches apply to the
stores committed here and `verify` gives the table's results. `protocol-ok` builds (1,536 bytes, SHA-256 `172d4550…`)
and `protocol-both-paths` builds (1,536 bytes, SHA-256 `4a67ef7f…`); both exit 42 under Wine 9.0. The first version of
these stores, without the flag, gave the same results with the seed and the reference.
NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs these stores.

## `failure`: status paths, traps and an unwinding ABI (ADR-509, issue #459)

Program stores on `../0056/pe-icon-none.xax`, made and run as the `protocol` stores above. `work` creates an event
(its handle's owner is the contract-owned `resource<459, 1>`, which only `CloseHandle` takes), calls `SetEvent`, and branches on the
status.

| Store | On the failure path | `xaxc verify` |
|---|---|---|
| `failure-status-cleanup` | closes the handle and returns a status | accepts |
| `failure-status-leak` | returns the status with the handle open | `RESOURCE-LINEAR-CONTINUATION` |
| `failure-trap-holding` | traps with the handle open | `RESOURCE-LINEAR-CONTINUATION` |
| `failure-trap-after-release` | closes the handle, then traps | accepts |
| `failure-unwinding-abi` | none: `main` calls a declaration under `win64-c-unwind` | `FOREIGN-CALL-ABI` |

### Evidence

EXECUTED 2026-12-23, Linux x86-64, with the same compiler as the `protocol` stores: the five batches apply to the
stores committed here and `verify` gives the table's results. The two accepted programs build
(1,536 bytes each, SHA-256 `178a4b5d…` and `e3a9f750…`) and exit 42 under Wine 9.0; `SetEvent` succeeds there, so
neither run takes the failure path. NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs these stores.

## `spirv`: structured control flow in SPIR-V kernels (ADR-515, issue #301)

Build snapshot stores of seven `spirv-vulkan-compute-v1` kernels. Every kernel reads `r = src[invocation]`, runs its
control-flow graph on `r` with a fuel counter of 12, and stores into `out[invocation]`; `src` and `out` are 64 words.
The stores were written by a scratch script over the reference's graph builder (not committed).

| Batch | Store | Change |
|---|---|---|
| `0060-spirv-structured` | the driver | the structured lowering, tried before the dispatch loop (ADR-515) |

The 0059 seed emits the dispatch loop for all seven.

| Store (`spirv-….xax`) | Graph (blocks) | Lowering with the change | Module bytes, seed → changed driver | SHA-256, seed / changed |
|---|---|---|---|---|
| `if-else` | an if with two arms and a join (5) | structured | 4,372 → 3,832 | `e735b8e8…` / `9aa765b1…` |
| `loop-break` | a loop with a break that has its own `if` on the way out (9) | structured | 7,436 → 6,700 | `bbcba4be…` / `58a48853…` |
| `nested-loops` | three nested loops (10) | structured | 7,900 → 7,528 | `69d2a77d…` / `0246a6a5…` |
| `trap-in-loop` | a loop with a bounds check and a division check (5) | structured | 5,692 → 5,356 | `9b456499…` / `05b16e67…` |
| `access-after-loop` | a loop with a return inside a branch, then more accesses (7) | structured | 7,840 → 7,356 | `1634e45e…` / `4d5e2b2c…` |
| `irreducible` | two blocks that jump to each other, both entered from outside (5) | dispatch loop | 5,516 → 5,516 | `9460e386…` (same bytes) |
| `two-exit-targets` | an inner loop that leaves to two places outside it (8) | dispatch loop | 6,956 → 6,956 | `77097549…` (same bytes) |

### Run

Linux x86-64, from the repository root. With the committed seed this gives the "seed" bytes; put a compiler built from
the changed driver in `x` for the others.

```sh
x=compiler/bootstrap/seed/xaxc-linux-x86_64; f=compiler/bootstrap/evolution/native/0060; t=$(mktemp -d)
$x build $f/spirv-if-else.xax $t/m.spv $t/prov && spirv-val --target-env vulkan1.1 $t/m.spv
```

### Evidence

EXECUTED 2026-12-23, Linux x86-64. The committed seed (SHA-256 `e7469401…`) accepts the seven stores (`verify`) and
builds them; its modules equal the Python reference's. The changed driver (ADR-515, "Evidence") builds them too. All
modules of both pass `spirv-val --target-env vulkan1.1`. The changed driver's modules give the reference executor's
buffers and status word on llvmpipe (Mesa 25.2.8, a CPU) for launch counts 64, 37, 1 and 0. NOT RUN: a physical GPU ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)).
No automated test runs these stores.

## Ledgers 0060-checked: typing of the checked and saturating operations (ADR-498, issue #349)

| Batches | Store | Change |
|---|---|---|
| `0060-checked-01-*` to `0060-checked-08-*` | the driver | eight functions |
| `0060-checked-typing-01-*` to `0060-checked-typing-06-*` | `xax_op_typing.xax` | the six functions of the same rules |

Each batch changes one function, because the edit engine does not replace a function and its ancestor in one batch.
Two kinds of change, nothing else:

- **Known operations.** A check `operation <= 78` becomes `operation <= 95`.
- **Binary integer class.** A test `operation == urem` (or the last test of the same chain) also holds for 79 to 95, so
  the operations get the arity and type rules of `add.wrap`.

A target package cannot list the operations (`TARGET-OPERATIONS-CANONICAL`). The typing ledgers alone lower none of
them; the next subsection gives what each target does once they are lowered.

### Lowering on x86-64 and AArch64

Four further driver changes, applied in this order, none to `xax_op_typing.xax`:

- **93 to 95** (`0060-checked-wrap-intended`). One pass after verification, in front of the choice of code generator, rewrites the operation number
  in the decoded graph to `add.wrap`, `sub.wrap` or `mul.wrap`. Identities and digests still describe the input.
- **79 to 92, x86-64** (`0060-checked-x86-*`). Admission and the register path's operation list treat them as `udiv`; the register emitter
  calls one new function where it would emit `div`.
- **79 to 92, AArch64** (`0060-checked-a64-*`). The same for admission and path choice; one new emitter serves the register path and the
  frame path, and a new helper drops the words that do not apply.
- **79 to 92, x86-64 frame path** (`0060-checked-x86-frame-path`). The frame path's `udiv` emitter calls the same function
  as the register emitter, which there puts the trap in line.

| Target | 79 to 92 | 93 to 95 |
|---|---|---|
| x86-64 Linux, Windows PE | lowered, register and frame path; on the frame path at widths 32 and 64, as `udiv` (others `NATIVE-BITS-SUPPORTED`) | as the wrap operation |
| AArch64 Linux | lowered, register and frame path | as the wrap operation |
| Android arm64 shared object | declines (exit 2), as `udiv` does | as the wrap operation |
| x86-64 Windows and AArch64 bare code | `NATIVE-` / `AARCH64-OP-TARGET-SUPPORTED` | as the wrap operation |
| RISC-V, WebAssembly, JVM, SPIR-V | that family's `-OP-TARGET-SUPPORTED` rule | as the wrap operation |

A zero divisor of `sdiv` or `srem` traps as `udiv` does on the same target: on AArch64 that is `brk #6`, which does not
set `x0`. Overflow traps with reason 3 in the reason register (`RAX`, `x0`).

#### Evidence of the lowering

EXECUTED 2026-12-23, Linux x86-64, with the changed driver (C1, built by the 0059 Linux seed: 24,898,106 bytes, 287,232
more than without the lowering; C1 builds the same bytes again). AArch64 programs ran under `qemu-aarch64`, Windows
programs under Wine; neither is device or Windows evidence.

- `xaxc verify` accepts the changed driver.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the driver without the lowering.
- Against the native oracle, 513 functions on x86-64 and on AArch64: each of 79 to 95 at widths 8, 16, 32 and 64 over
  all pairs of edge values and random pairs (2,000 per function), plus widths 1, 7, 24, 33 and 63, an unused result, a
  guarded node, twelve live values, a loop parameter, the same value as both operands, constant operands and a callee
  (200 random pairs on AArch64 for these). Results and trap or no trap agree; 3,053 (x86-64) and 3,140 (AArch64) traps
  also had their reason read. The only failures are widths 33 and 63 on x86-64, which do not build
  (`NATIVE-AND-IMM32`), as with `udiv`.
- A recursion-group member and its caller (x86-64 Linux, Windows PE, AArch64 Linux), and a store before a trapping
  operation that has happened while one after it has not (both architectures, 24 cases each).
- AArch64 functions on the frame path (they build an aggregate): 350 cases at widths 8, 16, 24, 32 and 64.
- Both `checked-edges-*` programs exit 0.
- 93 to 95 beside the wrap operations: byte-identical programs (x86-64 Windows, RISC-V, WebAssembly, AArch64 bare
  code, SPIR-V); the same instructions in another function order (x86-64 Linux and Windows PE) or under other class
  names (JVM). On the Android shared object, 2,886 results of 93 to 95 are correct under `qemu-aarch64` through a test
  loader.

NOT RUN: Windows, physical Android or AArch64 hardware (both: [run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)), and DEX.

EXECUTED 2026-12-23 for the x86-64 frame path, Linux x86-64 (C1 25,030,442 bytes, 3,184 more than the driver
without it; C1 builds the same bytes again):

- `xaxc verify` accepts the changed driver.
- 385 stores of the repository (all below 5 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the driver without it.
- Against the native oracle, 168 functions that build an aggregate: each of 79 to 92 at widths 32 and 64, alone, with
  an unused result, with several live aggregates, after a store, beside a call and in a loop, over pairs of edge
  values and 2,000 random pairs per function. 272,383 value cases and 74,369 trap cases agree; 1,152 traps also had
  their reason read. Widths 1, 7, 8, 16, 24, 31, 33, 48 and 63 reject as `udiv` does (each of 79 to 92, beside `udiv` and `urem`).
- Windows PE under Wine: 875 value cases and 42 trap cases at widths 32 and 64 (the traps not by reason).
- Each of 79 to 92 built beside `udiv` in 28 function shapes at widths 8, 16, 32 and 64 (some shapes also at 1, 24,
  33 and 63) on x86-64 and AArch64 Linux: no case ends in exit 2 or a rejection where `udiv` does not.

### Fixtures

- `checked-w1`, `-w8`, `-w16`, `-w32` and `-w64`: one function per operation at that width, and an `edges` function that
  returns the number of its checks that fail (0). `checked-traps.tsv` lists the calls and their results, which the
  native oracle gives.
- `checked-edges-x86_64-linux.xax` and `checked-edges-aarch64-linux.xax`: build requests for a process that calls the
  five `edges` functions and exits 1 if any check fails, else 0. They need the lowering.
- `checked-reject-*`: malformed uses, rejected with `TYPE-BITS`, `GRAPH-OP-TYPE` or `GRAPH-OP-ARITY`, and operation 96,
  rejected with `GRAPH-OP-SUPPORTED`.

To run one: `xaxc resolve <fixture> snapshot`, `xaxc build snapshot program provenance`, then run `program`
(`qemu-aarch64 program` for AArch64).

The `expected` list of `GRAPH-OP-SUPPORTED` still names operations 1 to 78. The Python reference does not know the
operations and rejects all of them with that rule: it is migration debt (ADR-405), and the native oracle defines them.

Views and batches write the operations as `op79` to `op95`; they have no names there yet.

### Evidence

EXECUTED 2026-12-23, Linux x86-64, with the 0059 Linux seed's build of the changed driver (C1, 24,448,954 bytes; C1
builds the same bytes again):

- `xaxc verify` accepts the changed driver and the changed `xax_op_typing.xax`.
- With the typing ledgers alone, operations 79, 85, 91 and 93 (JVM and Android: 79 and 91) did not build beside
  `add.wrap`, which did: each family rejected with its `-OP-TARGET-SUPPORTED` rule and the Android library declined.
- For 15 malformed shapes, each of the 17 operations gets the verdict and rule of `add.wrap`.
- The native oracle gives every result of `checked-traps.tsv`.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the seed. 153 build and 242 verify.

NOT RUN: Windows, and DEX (its request form for one program declines with and without the operations).

## `stack`: a program that declares a bounded stack (ADR-499, issue #352; ADR-500, issue #460)

The ledger transaction `0060-bounded-stack` adds four functions to the driver and two calls in its `main`: the check of
the `xax-bounded-stack-v1` carrier. The transactions `0060-decode-limits-01` to `-03` change five functions of the driver
that decode an object or a batch: a loop over a count that the input states also ends at the end of the input, at the
table's capacity, or at the first rejection. Before, a malformed count could make `verify` and `edit` run for a very
long time before they rejected the input ([docs/09 §16](../../../../../docs/09_AI_PROTOCOL.md#16-the-native-workspace-adr-360), "Input limits"). One of the five is the APK
signer, whose limits were wrong and are removed again ([0062](../0062/README.md#signed-apk-the-content-digest-covers-the-whole-apk-issue-564)).
The other files are program stores. Each batch adds the carrier to the
`stack-base-*` store of the same shape, and the store has the batch's name.

| Store | What the program has | `xaxc verify` | with the carrier |
|---|---|---|---|
| `stack-base-direct` / `stack-direct` | direct calls | accepts | accepts |
| `stack-base-recursion` / `stack-recursion` | a recursion group | accepts | `STACK-BOUND-RECURSION` |
| `stack-base-indirect` / `stack-indirect` | a `call.indirect` | accepts | `STACK-BOUND-INDIRECT-CALL` |
| `stack-base-callback` / `stack-callback` | a `function.address` | accepts | `STACK-BOUND-CALLBACK` |
| `stack-base-direct` / `stack-carrier-unknown` | an identity `xax-bounded-stack-v2` | accepts | `STACK-BOUND-CARRIER` |

`compile-time-operation.xax` has a `meta.declared_input` whose result is unused. `verify` and `resolve` accept it, and
`build` rejects the snapshot (`NATIVE-OP-TARGET-SUPPORTED`, actual 28), so no compile-time operation reaches code generation (ADR-500).

### Evidence

EXECUTED 2026-12-23, Linux x86-64, with the 0059 Linux seed's build of the changed driver (C1, 24,464,970 bytes; C1
builds the same bytes again):

- The table's results. The seed accepts all of the stores, and the batches make them byte for byte.
- `xaxc verify` accepts the changed driver.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the seed.
- 25,556 mutated stores, edit records and batches: every command ends within the 5-second limit with an exit status of
  0 to 2.

NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)).

## `foreign-pointer`: code pointers with proof interfaces at a foreign call (ADR-514, issue #458)

| Batch | Store | Change |
|---|---|---|
| `0060-foreign-code-pointer` | the driver | the rule `FOREIGN-CALL-CODE-POINTER` |
| `0060-foreign-code-pointer-typing` | `xax_op_typing.xax` | the same rule |

Program stores on `../0056/pe-icon-none.xax`, made as the `protocol` stores above. Each takes the address of a XAX
function, which is a call-interface pointer (`XAX_SPEC.md`, "Call-interface pointers"), or declares a foreign function
that returns one. `IsBadCodePtr`, `IsBadReadPtr` and `GetProcAddress` stand for any declaration with such a parameter or
result.

| Store | What the program does | `xaxc verify` |
|---|---|---|
| `foreign-pointer-machine-only` | passes the address of a `(bits32) -> (bits32)` function to a declaration | accepts |
| `foreign-pointer-proof-interface` | the same, with a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-pointer-through-pointer-machine-only` | a member passes a pointer to a pointer to a `(bits32) -> (bits32)` function | accepts |
| `foreign-pointer-through-pointer` | the same, with a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-pointer-result` | a declaration returns a pointer to a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |

The declarations' and types' object bytes came from a scratch encoder over the reference's builders (not committed); the
graphs are hand-written view text. A foreign entry type passed to a declaration is unaffected: its interface has no
proof values (`GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY`).

### Evidence

EXECUTED 2026-12-23, Linux x86-64, the 0059 Linux seed's build of the changed driver (C1; C1 builds the same bytes
again): the five batches apply to the stores committed here and `verify` gives the table's results. The two accepted
programs build (1,536 bytes each, SHA-256 `8f6fa6de…` and `79878597…`) and exit 42 under Wine 9.0. The changed
`xax_op_typing.xax` gives the same verdicts; run through the Python reference, which renders its records, the three
rejections read `FOREIGN-CALL-CONTRACT`. The reference itself is frozen and does not have the rule (ADR-405). NOT RUN:
Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs these stores.

## `foreign-boundary`: the same rule at foreign callbacks and at calls of foreign code (ADR-514, issue #458)

| Batch | Store | Change |
|---|---|---|
| `0060-foreign-boundaries` | the driver | `FOREIGN-CALL-CODE-POINTER` at a foreign entry type and at a `call.indirect` of foreign code |
| `0060-foreign-boundaries-typing` | `xax_op_typing.xax` | the same checks |

Program stores on `../0056/pe-icon-none.xax`, made as the `foreign-pointer` stores above. In the `callback` stores `main`
takes the address of a function at the `win64-c` entry type and passes it to a declaration. In the `indirect` stores a
member calls the generic code address `ptr<opaque<function>>`; `main` takes the member's address and does not call it.

| Store | What the program does | `xaxc verify` |
|---|---|---|
| `foreign-boundary-callback-machine-only` | the callback takes a pointer to a `(bits32) -> (bits32)` function | accepts; refused from release 0062 ([ADR-541](../../../../../XAX_DECISIONS.md#adr-541--verifier-hardening-at-foreign-entry-types-and-at-entry-signatures-release-0062-2026-12-25)) |
| `foreign-boundary-callback-parameter` | the same, with a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-boundary-callback-result` | the callback returns a pointer to a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-boundary-callback-through-pointer` | the callback takes a pointer to a pointer to such a function | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-boundary-indirect-machine-only` | the member passes a pointer to a `(bits32) -> (bits32)` function | accepts |
| `foreign-boundary-indirect-argument` | the same, with a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-boundary-indirect-result` | the member receives a pointer to a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |

`build` runs the same verifier on each graph, so it refuses the five rejected stores with the same rule.

### Evidence

EXECUTED 2026-12-24, Linux x86-64, on the driver of `release/0060` after #495:

- The changed driver, built by the pinned seed, rebuilds itself byte for byte (25,139,274 bytes).
- The batches' seven stores give the table's results with that compiler. The two accepted programs build (1,536 bytes
  each, SHA-256 `8f20657c…` and `8d949c32…`) and exit 42 under Wine 9.0.
- The `foreign-pointer` stores give the same results, with the same rejection records, as with the unchanged driver.
- The 107 `declared_rejections` stores give the same records as the unchanged driver.
- `winrt-delegate.xax`, `winrt-delegate-retained.xax` and `winui-start.xax` verify and
  build the same artifacts as with the unchanged driver; `winrt-delegate` exits 74 under Wine 9.0.
- The repository's stores below 2 MB (437) resolve, build and verify with the same exit codes, records and artifacts as
  with the unchanged driver.
- `tests/test_xax_selfhost_typing.py` passes (7 tests) with the changed `xax_op_typing.xax`.

NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs these stores.

## `foreign-export`: the same rule at the signatures of exported functions (ADR-514)

| Batch | Store | Change |
|---|---|---|
| `0060-foreign-exports` | the driver | `FOREIGN-CALL-CODE-POINTER` at the signature of an exported function |

An exported function is one that a `TARGET` carrier or a package's build entry names. A carrier names a function when its
identity holds the function's CID, as 32 bytes or as 64 hexadecimal digits of a JSON text with the escapes read. The walk
of the store runs once, beside the `bounded-stack` pass, and the record is written when the function's graph is verified:
its entity is that graph and its actual value the refused parameter or result type. `xax_op_typing.xax` checks
operations, not modules, and is unchanged.

Program stores on `../0056/pe-icon-none.xax`. Each adds a function as a module member and a `windows-pe-export-v1`
member that names it.

| Store | The exported function | `xaxc verify` |
|---|---|---|
| `foreign-export-machine-only` | takes a pointer to a `(bits32) -> (bits32)` function | accepts |
| `foreign-export-parameter` | the same, with a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-export-result` | returns a pointer to a function that takes and returns a resource | `FOREIGN-CALL-CODE-POINTER` |
| `foreign-export-through-pointer` | takes a pointer to a pointer to such a function | `FOREIGN-CALL-CODE-POINTER` |

The types' object bytes are those of the `foreign-boundary-callback` stores; the carrier's bytes, which hold the
function's CID, came from a scratch encoder (not committed).

### Evidence

EXECUTED 2026-12-24, Linux x86-64 (WSL 2), the driver of `release/0060` with `0060-foreign-exports`:

- `verify` accepts the changed driver. Built by the pinned seed, it rebuilds itself byte for byte (25,239,770 bytes,
  SHA-256 `308c39e6...`).
- The four stores give the table's results with that compiler, by `verify`, `resolve` and `build`. The accepted program
  builds to the same 1,536 bytes as with the unchanged driver (SHA-256 `d38da420...`).
- The repository's 458 `.xax` stores under 2,000,000 bytes, the 107 `declared_rejections` fixtures among them, resolve,
  build and verify with the same exit codes, records and artifacts as with the unchanged driver. The 13 larger stores
  give the same `verify` results.
- MEASURED: `verify` of the unchanged driver store takes 18.5 s with both compilers (mean of eight alternating runs
  each; the runs span 16.5 to 20.9 s).

EXECUTED 2026-12-24, Windows 11 x86-64, the compiler that this driver cross-builds for Windows (SHA-256 `87579331...`):
`verify`, `resolve` and `build` reject the three stores of the table and accept `foreign-export-machine-only`, which
builds to the same 1,536 bytes. The pinned Windows seed accepts all four.

NOT RUN: Wine. No automated test runs these stores.

## `contract-owned`: a resource type that its contract owns (ADR-503)

| Batch | Store | Change |
|---|---|---|
| `0060-contract-owned` | the driver | flag 16 of a resource type, value constraint 6 of a target operation, and the rules of ADR-503 |
| `0060-contract-owned-typing` | `xax_op_typing.xax` | the same functions |
| `0060-contract-owned-store-verifier` | `xax_store_verifier.xax` | the decoder of a target package accepts constraint 6 |

The DMA types and the two OI-07 target packages of the Python reference use the flag and the constraint, and so do the
`protocol` and `failure` stores above and the channel `xax.ipc.request_reply`.

### Evidence

EXECUTED 2026-12-23, Linux x86-64, with the 0059 Linux seed's build of the changed driver (C1, 24,466,618 bytes; C1
builds the same bytes again):

- `xaxc verify` accepts the three changed stores.
- The DMA flow of the reference, built with the flag, verifies.
- The `protocol` and `failure` stores give the results of their tables.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the seed.

NOT RUN: Windows; a device with DMA.

## `prefetch`: the next lookup's chain is prefetched three links further (ADR-501, issue #298)

| Batch | Store | Change |
|---|---|---|
| `0060-chain-prefetch` | the driver | the ADR-211 prefetch step also follows three links of the next iteration's chain |
| `0060-chain-prefetch-x86` | `xax_x86_64_general.xax` | the same step |

The `prefetch-*.xax` stores are Linux x86-64 executables that need no `resolve`. Each is a small `chains` program (a hash
table with chained nodes, inserted and looked up) that writes `8191 531645` and exits 0.

| Store | The walk | `prefetcht0` before and after |
|---|---|---|
| `prefetch-match` | the pattern, with the link masked | 2, 8 |
| `prefetch-three` | the pattern, with the mask at the link load | 1, 4 |
| `prefetch-wide` | the mask allows an index past the end of the links | 2, 2 |
| `prefetch-unbounded` | no mask, so no bound for the next link | 2, 2 |
| `prefetch-twoback` | two edges go back to the walk's header | 2, 2 |
| `prefetch-store` | the walk stores to the links | 2, 2 |
| `prefetch-rebase` | the links' pointer is made inside the walk | 1, 1 |

### Evidence

EXECUTED 2026-12-23, Linux x86-64, with the 0059 Linux seed's build of the changed driver (C1, 24,610,874 bytes; C1
builds the same bytes again):

- `xaxc verify` accepts both changed stores.
- Each program gives its output from the seed's build and from C1's build. The five programs that do not match the
  pattern have the same bytes from both.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the driver before the change.

Diagnostic timing, not evidence for a performance claim: the Windows `chains` program under Wine on a shared Linux
machine with other work running, 76 rounds in random order. Medians: 200.5 ms before, 184.7 ms with the deeper
prefetch, 190.1 ms with the deeper prefetch and a rotated walk. So the rotation is not adopted.

NOT RUN: Windows, and so the run declared in [`XAX_BENCHMARKS.md` §15.47](../../../../../XAX_BENCHMARKS.md#1547-windows-chains-with-a-deeper-prefetch-and-a-rotated-walk-declared-2026-12-23-issue-298).

## `jvm-library-lock`: classes with linear memory hold the class lock (ADR-516)

Exported methods of a library class with linear memory hold the class lock, so Java threads may call them. In an APK
build, the `entry` of a class with linear memory holds the class monitor around the function's code.

| Store | Program |
|---|---|
| `jvm-library-lock.xax` | A build snapshot of a `JVM_LIBRARY_JAR`; no `resolve` is needed. Its module names the class `xax/fixture/Sum` and two exports. `sum(n)` is `n + (n - 1) + ... + 1`, recursive, with one stack slot in each activation. `sumTwice(n)` calls `sum` twice and adds the results with a function that is not exported. |
| `jvm-entry-lock-module.xax` | A build snapshot of a libxposed module whose package entry holds one stack slot. |

| Method of `xax/fixture/Sum` | Access in the JAR |
|---|---|
| `sum(I)I` (the build entry, recursive) | `public static synchronized` |
| `sumTwice(I)I` | `public static synchronized` |
| `f0(II)I` (not exported), the `xax$…` memory methods | `private static` |

In the module's APK, the run's class has `public static entry` with one catch-all handler and three monitor
instructions, and the private `xax$entry` with the function's code.

A JVM interface callback takes no lock, because it does not reach the linear memory
(`JVM-CALLBACK-LINEAR-MEMORY`, `XAX_SPEC.md` §21.9c). Both stores are build snapshots of a `JVM_LIBRARY_JAR` with the
class `xax/fixture/Operator`, the exports `sum` (as above) and `operator`, which returns an `IntUnaryOperator` whose
function calls a helper. `xaxc verify` accepts both.

| Store | Helper | `xaxc build` |
|---|---|---|
| `jvm-callback-pure.xax` | Squares its argument, so `applyAsInt(n)` is `n * n + 1`. | builds |
| `jvm-callback-memory.xax` | The same, with the argument kept in a block of the linear memory in between. | rejects with `XAX.JVM.ENTRY`, `JVM-CALLBACK-LINEAR-MEMORY` |

### Run

`xaxc build jvm-library-lock.xax sum.jar provenance` with the changed driver, then `javap -p -v -cp sum.jar xax.fixture.Sum`.
`xaxc build jvm-entry-lock-module.xax module.apk provenance`, then `dexdump -d` on the APK's `classes2.dex`.
`xaxc build jvm-callback-pure.xax operator.jar provenance`, and the same with `jvm-callback-memory.xax`.

### Evidence

The driver change is the four ledger steps `0060-jvm-lock-marker`, `-entry`, `-lock` and `-callbacks`, applied in this
order. They were made again on the driver with the lowering of the checked operations; EXECUTED 2026-12-23 on that
driver, Linux x86-64, OpenJDK 21: `verify` accepts it, C1 (25,097,850 bytes) builds the same bytes again, the four
fixtures give the results above, `sum` and `sumTwice` are right on 1, 4 and 16 threads under `java -Xverify:all` with
and without `-Xint`, and of 433 repository stores below 2 MB only these four fixtures give another result than before.
The evidence below is from the driver before that rebase.

EXECUTED 2026-12-23, Linux x86-64, OpenJDK 21, with the 0059 Linux seed's build of the changed driver (C1, 24,807,434
bytes; C1 builds the same bytes again), on `release/0060` at `aa3d4af4`:

- `xaxc verify` accepts the changed driver.
- `jvm-callback-pure.xax` builds the same JAR as the driver before the change. Under `java -Xverify:all`, 16 threads
  call `sum` and the callback and every result is right. `jvm-callback-memory.xax` is rejected.
- Programs from a scratch script (not committed) are rejected by the same rule where a callback reaches the memory
  through two direct calls, through a recursion group, through an indirect call, with a memory effect that another
  class's member gives, in an executable JAR and in the hooker of a libxposed module. Callbacks that only compute, call
  helpers directly and indirectly, or take a function's address without calling it give the same bytes as before.
- The library fixture's JAR has the access flags of the table. Under `java -Xverify:all`, 1, 4 and 16 threads call both
  exports and every call returns the sum, in each of three runs.
- A library with linear memory, a callback object and an indirect call passes `java -Xverify:all` with 16 threads.
- The `entry` of the APK form, built into a JAR by a test variant of the driver that applies it outside APK builds
  (without the callback check), passes `java -Xverify:all` for integer, long, reference, array and `void` signatures, also with `-Xint`. A trap in it
  releases the class monitor.
- The module fixture's APK builds; its DEX was read with a small lister, not with `dexdump`.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the driver before the change.
- JVM programs of the tests: libraries without linear memory and the executable JARs have the same bytes as before. The
  libraries with linear memory differ in the method access flags.
- One run of `tests/test_xax_jvm*.py`, `tests/test_xax_selfhost_jvm.py`, `tests/test_jvm_catch_*.py`,
  `tests/test_xax_selfhost_android_jvm.py`, `tests/test_xax_selfhost_dex_jvm.py`, `tests/test_libxposed_lifecycle.py`,
  `tests/test_xax_libxposed.py`, `tests/test_xax_android_libxposed_jvm.py` and
  `tests/test_xax_selfhost_general_build.py`: `test_jvm_jars` fails in four cases (`memory`, `stack frames`, `atomics`,
  `links`). Each is a library with linear memory: the JAR differs from the Python reference's in method access flags and
  ZIP checksums only, and the provenance with it (ADR-516, Implementation). `test_spirv_modules` and `test_stack_bound`
  fail too; both also fail in the same run with the driver before this change, and `test_stack_bound` (out of memory
  when it starts its program) passes when its file runs alone. The other tests pass.

Diagnostic timing, not evidence for a performance claim: one thread calls the fixture's `sum` on a shared Linux machine,
three runs, the best of eight rounds in each, before and after the lock. It was measured on `release/0060` at
`ad9d86ac`, before the `xax$` methods became private. `sum(0)`, a call the JIT compiler removed before: about 6.2 ns
after. `sum(10)`, eleven nested entries: 67 to 80 ns before, 125 ns after. `sum(1000)`: 16.5 to 23.7 µs before, 18.4 to
18.6 µs after. The APK form was not timed.

NOT RUN: Windows, D8, ART, `dexdump` ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)).

## `winrt-delegate`: a WinRT delegate object written in XAX (ADR-518, issue #474)

These are program stores, not ledger transactions: no compiler store changes.

| Store | Made by | On | `xaxc verify` |
|---|---|---|---|
| `winrt-delegate.xax` | `winrt-delegate.batch` | `../0059/wndproc-static.xax` | accepts |
| `winrt-delegate-pointer-stored.xax` | the batch of the same name | `winrt-delegate.xax` | `MEMORY-POINTER-STORE-LOCAL-PROVENANCE` |
| `winrt-delegate-memory-effect.xax` | the batch of the same name | `winrt-delegate.xax` | `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY` |

The object is a `HeapAlloc` block that XAX holds as a `bits<64>` integer (ten 8-byte words):

| Words | Content |
|---|---|
| 0 | address of the vtable, which is word 1 of the same block |
| 1 to 4 | the vtable: `QueryInterface`, `AddRef`, `Release`, `Invoke`, each the exposed address of a `win64-c-effect` function |
| 5 | reference count |
| 6 | address of the witness block |
| 7 and 8 | the delegate's IID |
| 9 | 0 |

The witness is a second `HeapAlloc` block that outlives the object. It counts the successful `HeapFree` of the object and
the `Invoke` calls, and keeps the last argument. The delegate IID is that of
`Microsoft.UI.Xaml.ApplicationInitializationCallback` (see "Metadata" below).

`winrt-delegate.xax` makes the object and calls it through `com:XaxDelegate` declarations (ADR-260). Exit code 74 means
that every check held. A failed check ends the process at once with its number:

| Exit | Failed check |
|---:|---|
| 1 | one of the two allocations |
| 2 | the reference count of a new object is 1 |
| 3 | `QueryInterface(IUnknown)`: `S_OK`, the same pointer, count 2 |
| 4 | `QueryInterface` of the delegate's IID: `S_OK`, the same pointer, count 3 |
| 5 to 8 | `IAgileObject`, `IMarshal`, `IActivationFactory`, half of one IID and half of another: `E_NOINTERFACE`, a null out pointer, no reference |
| 9 | `AddRef` returns 4 |
| 10 | `Invoke` returns `S_OK`, once, with its argument |
| 11 | three `Release` calls return 3, 2, 1 and the object is not freed |
| 12 | the last `Release` returns 0 and the object is freed exactly once |
| 13 | the witness is freed |

The declarations' object bytes in the batches came from a scratch encoder over the reference's declaration builder, and
the graphs from a scratch emitter of the view text; neither is committed.

### Run

Linux x86-64, from the repository root (Wine is not Windows evidence). `request.sh` and the commands below use the
pinned Linux seed; set `XAXC` and `x` to use another compiler.

```sh
e=compiler/bootstrap/evolution; x=compiler/bootstrap/seed/xaxc-linux-x86_64; t=$(mktemp -d)
sh $e/request-tool/request.sh $e/native/0060/winrt-delegate.xax $e/request-tool/x86_64-windows-pe-v1.target $t/req.xax
$x resolve $t/req.xax $t/res.xax && $x build $t/res.xax $t/winrt-delegate.exe $t/prov
wine $t/winrt-delegate.exe; echo $?
```

Windows x86-64, in Git for Windows' `sh`, from the repository root:

```sh
e=compiler/bootstrap/evolution; x=compiler/bootstrap/windows/xaxc-windows-x86_64.exe; t=$(mktemp -d)
sh $e/request-tool/request.sh $e/native/0060/winrt-delegate.xax $e/request-tool/x86_64-windows-pe-v1.target $t/req.xax
$x resolve $t/req.xax $t/res.xax && $x build $t/res.xax $t/winrt-delegate.exe $t/prov
$t/winrt-delegate.exe; echo $?
```

### Evidence

EXECUTED 2026-12-24, Linux x86-64, with the pinned seed and with the release 0060 driver's build (driver store SHA-256
`993836682be9ccb3…`, compiler `a171bb9f7f262824…`):

- the three batches apply and both compilers give the table's verdicts; the reference gives the same ones;
- both compilers build the same PE twice (5,120 bytes, SHA-256
  `6905ce56dc291c626a20cbe52ed5e67b7bece62928853a74796e2d3e1d9c5bff`), equal to the reference's;
- it exits 74 under Wine 9.0 (five runs);
- eight scratch mutants of the methods (not committed) each end at the check that covers the change: exits 4, 3, 12,
  10, 9, 11, 5 and 5.

NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs these stores.

### Kept by a foreign holder

`winrt-delegate-retained.xax` (made by `winrt-delegate-retained.batch` on `../0059/wndproc-static.xax`; `verify`
accepts) hands the object to the COM Global Interface Table in a single-threaded apartment, releases its own reference,
gets the object back, calls it and revokes the registration. It registers it as `IUnknown`: no proxy is registered for
the delegate's IID, so Wine refuses to register it under that IID with `E_NOINTERFACE`. The checks compare counts with
the count seen after registration, because how many references the table takes is its own choice (two under Wine 9.0).

| Exit | Failed check |
|---:|---|
| 1, 2, 3 | the allocations, `CoInitializeEx`, `CoCreateInstance` of the table |
| 4 | `RegisterInterfaceInGlobal` returns `S_OK` and the table holds at least one reference |
| 5 | the creator's `Release` leaves the object allocated |
| 6 | `GetInterfaceFromGlobal` returns the same pointer and one more reference |
| 7 | `QueryInterface` of the delegate IID and `Invoke` through that pointer |
| 8 | `Release` of the pointer got back leaves the object allocated |
| 9 | `RevokeInterfaceFromGlobal` releases the last reference: freed exactly once |
| 10 | the cookie no longer works, and nothing is freed again |
| 11 | still freed exactly once after `CoUninitialize` |
| 12 | the witness is freed |

It is built and run like `winrt-delegate.xax`. EXECUTED 2026-12-24, Linux x86-64: both compilers build the same PE twice
(5,632 bytes, SHA-256 `6519c07c7b24d738931f9a73c76f47279d180e8ca9e3a22fd99328b2b95bf195`), equal to the reference's;
it exits 74 under Wine 9.0 (five runs). Two scratch mutants end at their checks: without the revoke, exit 9; with
`Release` freeing while the table still holds the object, exit 5. NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)).

### `winui-start`: `Application.Start` with the delegate

`winui-start.xax` (made by `winui-start.batch` on `../0059/wndproc-static.xax`; `verify` accepts) is the WinUI 3
program of issue #474. It has two delegates made as above: the `ApplicationInitializationCallback` given to
`Application.Start`, and a `RoutedEventHandler` for a `TextBlock`'s `Loaded` event.

1. `MddBootstrapInitialize2`, `RoInitialize` (single-threaded), the three class names as `HSTRING`s, the
   `Application` statics, the callback object, `Application.Start`.
2. The callback creates an `Application`, a `Window` and a `TextBlock`, sets the window's content, adds the `Loaded`
   handler, releases its own reference to the handler and activates the window.
3. The handler revokes its registration and closes the window, which ends the application.
4. After `Start` returns, the program releases its reference to the callback and undoes step 1 in reverse order.

A failed step records its number, releases what it holds and ends the message loop (`PostQuitMessage`). The state block
is freed only when both objects were freed; otherwise it is left to process exit, because a delegate that something
still holds writes to it.

| Exit | Meaning |
|---:|---|
| 74 | the callback and the handler each ran once, and each object was freed exactly once |
| 1 to 6 | state block, bootstrap, `RoInitialize`, class names, `Application` statics, callback object |
| 7, 8, 9 | `Start` failed; the callback, or the handler, did not run exactly once |
| 11 to 21 | in the callback: `Application` factory and instance, `Window` factory and instance, `TextBlock`, `IUIElement`, `IFrameworkElement`, `put_Content`, handler object, `add_Loaded`, `Activate` |
| 31, 32 | in the handler: `remove_Loaded`, `Close` |
| 41, 42 | after teardown: the callback object, or the handler object, was not freed exactly once |

The interface slots and IIDs come from the metadata below (an interface's own methods start at slot 6, in metadata
order): `IApplicationStatics.Start` 7, `IApplicationFactory.CreateInstance` and `IWindowFactory.CreateInstance` 6,
`IWindow.put_Content` 9, `Activate` 26, `Close` 27, `IFrameworkElement.add_Loaded` 61, `remove_Loaded` 62. The release
2.7 (`0x00020007`) and runtime version `0x0002000700020000` passed to the bootstrap are those of
`include/WindowsAppSDK-VersionInfo.h` in the pinned runtime package.

#### Run on Windows x86-64

In Git for Windows' `sh`, from the repository root. Installing the runtime packages changes the machine.

```sh
e=compiler/bootstrap/evolution; x=compiler/bootstrap/windows/xaxc-windows-x86_64.exe; t=$(mktemp -d)
sh $e/request-tool/request.sh $e/native/0060/winui-start.xax $e/request-tool/x86_64-windows-pe-v1.target $t/req.xax
$x resolve $t/req.xax $t/res.xax && $x build $t/res.xax $t/winui-start.exe $t/prov
n=https://api.nuget.org/v3-flatcontainer
for p in foundation runtime; do curl -sSfL -o $t/$p.nupkg $n/microsoft.windowsappsdk.$p/2.7.2/microsoft.windowsappsdk.$p.2.7.2.nupkg; done
sha256sum $t/foundation.nupkg $t/runtime.nupkg    # must equal the two hashes under "Metadata"
unzip -j -o $t/foundation.nupkg runtimes/win-x64/native/Microsoft.WindowsAppRuntime.Bootstrap.dll -d $t
unzip -j -o $t/runtime.nupkg 'tools/MSIX/win10-x64/*.msix' -d $t/msix
powershell -NoProfile -Command "Get-ChildItem '$(cygpath -w $t/msix)' -Filter *.msix | ForEach-Object { Add-AppxPackage \$_.FullName }"
cat > $t/winui-start.exe.manifest <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<assembly manifestVersion="1.0" xmlns="urn:schemas-microsoft-com:asm.v1">
  <compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1">
    <application>
      <maxversiontested Id="10.0.19041.0"/>
      <supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/>
    </application>
  </compatibility>
</assembly>
XML
$t/winui-start.exe; echo $?
```

The XAX PE carries no application manifest, so the commands put one beside it. A window should appear and close by
itself, and the exit code should be 74.

#### Evidence

EXECUTED 2026-12-24, Linux x86-64: both compilers build the same PE twice (8,192 bytes, SHA-256
`d28115c16f4d0c67410f69010e2c10e90a3d5cc0ed22888bfbf2e5b64d8f000f`), equal to the reference's. Under Wine 9.0 the program
cannot run: the pinned bootstrap DLL calls `combase.RoOriginateErrorW`, which Wine does not implement. Two scratch
variants without the bootstrap call (not committed) ran under Wine: as built otherwise, the `Application` class is not
registered and the program exits 5; with the callback called in place of `Start`, it records step 11, frees the callback
object exactly once and exits 11.

NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24), exit 74, which answers the questions below). Before that run, nothing past the first `Application` factory call had executed: not the window, not the `Loaded`
handler, not their cleanup. Not known until it runs on Windows: whether XAML accepts delegates that are not agile,
whether it releases the handler at `remove_Loaded`, and whether the manifest above is enough.

EXECUTED 2026-12-24, Windows 11 x86-64, startup failure: the same PE beside a scratch DLL (not committed) in place of the
bootstrap DLL, which prints a line for each call; three runs each. The program undoes the steps it had done and leaves
with the failed step's number:

| `MddBootstrapInitialize2` of the scratch DLL | Failed step | Exit | `MddBootstrapShutdown` |
|---|---|---:|---|
| returns `E_FAIL` | bootstrap | 2 | not called |
| returns `S_OK` and does nothing | `Application` statics (the class is not registered), after `RoInitialize` and the class names | 5 | called once |

The program with the real DLL also exits 74 without the manifest on this host (three runs). NOT RUN on Windows: a failure
inside the callback (exits 11 to 21); the scratch variant above ran under Wine only.

### Metadata

The IIDs, method order and signatures come from `metadata/Microsoft.UI.Xaml.winmd` of the NuGet package
`Microsoft.WindowsAppSDK.WinUI` 2.7.2, the version that the package `Microsoft.WindowsAppSDK` 2.7.2 depends on. The
file is Microsoft's and is not committed.

| File | SHA-256 |
|---|---|
| `microsoft.windowsappsdk.winui.2.7.2.nupkg` (api.nuget.org) | `59eda5a550a80c0613d4ad8529b51241fbbbcec20da8a029fd9931e71f2b6435` |
| `microsoft.windowsappsdk.foundation.2.7.2.nupkg` (bootstrap DLL) | `a9adc6a1b868aa3ff4b726a27998f2c6d40de025ca3aa5f695d7d93b04062b38` |
| `microsoft.windowsappsdk.runtime.2.7.2.nupkg` (version header, runtime packages) | `635593bfb285050f72806e50fe2d0d29a2a4371bc89348c446df49dde91ad4a2` |
| `metadata/Microsoft.UI.Xaml.winmd` inside the first | `3f7dfa198dca0f7c94a826e4f73b228f9b2e500ad460df7c8e67bd6c0638d466` |

The hashes above are of the downloaded files. A delegate has `IUnknown`'s three methods and then `Invoke` (slot 3).

| Type | IID | `Invoke` |
|---|---|---|
| `Microsoft.UI.Xaml.ApplicationInitializationCallback` | `d8eef1c9-1234-56f1-9963-45dd9c80a661` | `(ApplicationInitializationCallbackParams)` |
| `Microsoft.UI.Xaml.RoutedEventHandler` | `dae23d85-69ca-5bdf-805b-6161a3a215cc` | `(object sender, RoutedEventArgs e)` |

## `artifact`: one batch turns an executable into a Windows DLL (ADR-517, issue #472)

These are request stores, not ledger transactions. Each batch applies to `artifact-exe.xax`.

| Store | What it is | Result |
|---|---|---|
| `artifact-exe.xax` | a Windows x86-64 executable: `main` calls `mix(6,7)` and exits with 6007 (`a * 1000 + b`) | `artifact NATIVE_IMAGE` |
| `artifact-dll.xax` | from `artifact-dll.batch`: a DLL that exports `Run` and `Mix` and has a DllMain that returns 1 | loads |
| `artifact-dll-refuses.xax` | from `artifact-dll-refuses.batch`: the same, with a DllMain that returns 0 on attach (`reason == 1`) | `LoadLibrary` fails with 1114 |
| `artifact-two.xax` | a request for `NATIVE_IMAGE` and `WINDOWS_DLL` | `artifact` rejects `EDIT-ARTIFACT-COUNT` |

One batch defines the new entry `Run` (the old entry without `ExitProcess`) and the DllMain, adds three carriers
(`object 6` and `member`), moves the build entry with `replace F1 @run` and ends with `artifact WINDOWS_DLL`. The CIDs
inside the carriers were read from a first run of the two definitions alone
([docs/09 §16](../../../../../docs/09_AI_PROTOCOL.md#16-the-native-workspace-adr-360)). `artifact-exe.xax` and
`artifact-two.xax` were made by scratch scripts over the reference's constructors (not committed).

### Run

Linux x86-64, from the repository root, with a compiler `$x` built from a driver that has ADR-517 (the seed has it from
release 0060's rotation on; Wine is not Windows evidence):

```sh
d=compiler/bootstrap/evolution/native/0060; t=$(mktemp -d); : > $t/empty; echo artifact > $t/kind
$x edit $d/artifact-exe.xax $d/artifact-dll.batch $t/dll.xax && cmp $t/dll.xax $d/artifact-dll.xax
$x verify $t/dll.xax $t/record && $x edit $t/dll.xax $t/kind $t/view && tail -1 $t/view
$x resolve $t/dll.xax $t/res.xax && $x build $t/res.xax $t/fix.dll $t/prov
```

A loader calls `LoadLibraryA("fix.dll")`, then `GetProcAddress` for `Run` (`uint32_t (*)(void)`) and `Mix`
(`uint64_t (*)(uint64_t, uint64_t)`).

### Evidence

EXECUTED 2026-12-23, Linux x86-64, `release/0060` driver blob `8574e79a` with the two ADR-517 batches:

- The compiler built from it reaches a fixed point (25,067,290 bytes, SHA-256 `3d1042ba8c8ff5f4bee95dd9e56319a7b88572380781106dc552d95744913636`).
  Both batches give the table's stores.
- `fix.dll` is 1,536 bytes, SHA-256 `9266e4889b048d6e72d29a6230145d0fbeccbc077c7f21b895c88974f86e61e4`. It is byte for
  byte the reference's build of the same program written as `xax-construct-v1`, and the converted store's root is that
  request's CID.
- Under Wine 9.0 a loader gets `Run() = 6007` and `Mix(2,3) = 2003`; the refusing DLL fails to load with 1114.
- `artifact WINDOWS_DLL` and then `artifact NATIVE_IMAGE` give `artifact-exe.xax` byte for byte.
- The rejections of the docs/09 table give their codes and rules.
- With the same compiler, the four `0060-jvm-lock` ledger batches replay to their recorded blobs, and 383 stores of the
  repository below 2 MB give the same `resolve`, `build` and `verify` results as before (built 153, verified 242).

The ledger steps `0060-artifact-view` and `0060-artifact` are the two batches made again for the driver with the JVM
lock (blob `dd661642`). EXECUTED 2026-12-23 on that driver: `verify` accepts it, C1 (25,134,698 bytes) builds the same
bytes again, the two batches give the table's stores and the DLL above, both DLLs behave as above under Wine, the
batch rejections give their rules, the record form gives the batch's store, and 3,900 altered batches and records end
within 10 seconds with exit status 0 or 1. NOT RUN: Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs these stores.

## `entry-loop`: a loop whose header is the entry block (ADR-521)

`entry-loop.xax` is made by `entry-loop.batch` on `../0056/pe-icon-none.xax`; `verify` accepts it. The function `sum`
adds the numbers from 8 down to 1 to 6. Its `cbr` goes back to its own entry block eight times, with new values for both
parameters.

EXECUTED 2026-12-24, Linux x86-64: the pinned seed and the release 0060 compiler (25,139,274 bytes) make the same store
and the same program (1,536 bytes, SHA-256 `970109c4f6970dbb…`), which exits 42 under Wine 9.0 (three runs). NOT RUN:
Windows ([run 2026-12-24](#windows-phone-and-gpu-runs-2026-12-24)). No automated test runs this store.

## `wasm-rotate`: `rotate.right` and 64-bit division on WASI (ADR-519, issue #299)

`wasm-rotate.xax` is a program store (a build snapshot for `wasm32-wasi-v1`), not a ledger transaction. Its target
lists `call.foreign`, `bit.xor`, `udiv`, `urem`, `int.truncate`, `int.zero.extend` and `rotate.right`. A pure function
runs 1,000 rounds of a 64-bit rotate, xor, divide, remainder and a 17-bit rotate; the entry passes its result modulo
251 to `proc_exit`. It was made by a scratch script over the reference's graph builder (not committed).

A compiler with the lowering builds a module that exits 14; the release 0059 seed declines it (exit 2). From the
repository root, with `$xaxc` a compiler that has the lowering:

```sh
t=$(mktemp -d)
"$xaxc" build compiler/bootstrap/evolution/native/0060/wasm-rotate.xax $t/rotate.wasm $t/prov
node --no-warnings -e "const{WASI}=require('node:wasi'),fs=require('fs');const w=new WASI({version:'preview1',returnOnExit:true});const m=new WebAssembly.Module(fs.readFileSync(process.argv[1]));console.log(w.start(new WebAssembly.Instance(m,w.getImportObject())))" $t/rotate.wasm
```

### Evidence

EXECUTED 2026-12-24, Linux x86-64, Node 22.24, a candidate driver built by one batch from the driver with SHA-256
`5e1fef1e...` (C1 = C2).

- `verify` accepts the candidate driver and the fixture. The module is 456 bytes, passes `WebAssembly.validate` and
  exits 14; the native oracle gives 14 for the hash function.
- Differential against the native oracle under Node, no mismatch: every rotate amount at every width 1 to 64 (29,120
  calls); and at every width 1 to 64, sampled rotate amounts, `bit.xor`, `bit.and`, `bit.or`, `udiv`, `urem`,
  `int.truncate` and `int.zero.extend`, zero divisors included (a trap in both). The harness is scratch code.
- The repository's 390 `.xax` stores under 30 MB resolve, build and verify identically with the old and new compiler.
- `test_raw_images` and `test_browser_pages` (740 subtests) pass with the candidate compiler in place of the seed.
- NOT RUN: Windows, wabt, a browser. No automated test runs this store.

## `wasm-multivalue`: recursion groups and several results on WASI (ADR-519, issue #299)

`wasm-multivalue.xax` is a program store (a build snapshot for `wasm32-wasi-v1`), not a ledger transaction. Two members
of a recursion group call each other 100 times and return three results (64, 32 and 64 bits). The entry calls the
first member, folds the three results and passes the fold modulo 251 to `proc_exit`. It was made by a scratch script
over the reference's graph builder (not committed).

A compiler with the lowerings builds a module of 726 bytes that exits 17, the value of the same recursion computed
outside XAX. The release 0059 seed and the driver with SHA-256 `5e1fef1e...` reject it (exit 1). The commands are
those of `wasm-rotate` with this store.

### Evidence

EXECUTED 2026-12-24, Linux x86-64, Node 22.24, a candidate driver built from the driver with SHA-256 `5e1fef1e...` by
three batches: `rotate.right`, then `call.group_member`, then several results (C1 = C2 after the second and the third).

- `verify` accepts each candidate driver and the fixture.
- Recursion groups: the factorial and the two even/odd programs of `test_xax_recursion` give modules byte for byte
  equal to the reference's (181, 277 and 277 bytes). A recursive function with a stack allocation is rejected with
  `WASM-REENTRANT-FRAME`, as by the reference.
- Several results, against the native oracle under Node, no mismatch in 448 calls: two, five and three results of mixed
  widths, a proof result between two machine results, unused results, results carried round a loop, and a recursion
  group entered from outside.
- An entry with two results and a callee with an aggregate among its results are rejected with `WASM-ABI-VALUE`; a
  legacy target rejects two results with `WASM-ABI-BITS`, as before. A foreign declaration's module is unchanged.
- The repository's 390 `.xax` stores under 30 MB resolve, build and verify identically with the old and new compiler.
- `test_xax_wasm_links`, `test_xax_wasm_rebase`, `test_xax_wasi` and `test_xax_recursion` pass (23 tests).
  `test_xax_selfhost_general_build` has the same failures with both compilers at 24 wasm trials. At 200 wasm and 60
  raw trials, `test_browser_pages` and `test_raw_images` also fail on the fault `two_returns` (12 subtests): the new
  compiler builds what the reference rejects.
- NOT RUN: Windows, a browser, a benchmark.

## `wasm-heap-view`: heap views and pointer extents on WASI (ADR-519, issue #299)

`wasm-heap-view.xax` is a program store (a build snapshot for `wasm32-wasi-v1`), not a ledger transaction. It takes a
16-byte view from the host import `xax-wasm-memory-v1` / `alloc`, fills it, reads it through a callee's view
parameters, through a returned view, through an offset pointer in a later block and through a `pointer.rebase` window,
and passes the sum modulo 101 to `proc_exit`. It was made by a scratch script over the reference's graph builder (not
committed).

A compiler with the lowering builds a module of 857 bytes. It exits 55, the value computed outside XAX, under a host
that gives `alloc` an address in the module's memory. The release 0059 seed rejects the store (exit 1).

```sh
xaxc build compiler/bootstrap/evolution/native/0060/wasm-heap-view.xax m.wasm m.provenance
node --no-warnings -e 'const fs=require("fs");const{WASI}=require("node:wasi");
const w=new WASI({version:"preview1",returnOnExit:true});const imports=w.getImportObject();
imports["xax-wasm-memory-v1"]={alloc:()=>32768,free:()=>{}};
process.exitCode=w.start(new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync("m.wasm")),imports))' ; echo $?
```

### Evidence

EXECUTED 2026-12-24, Linux x86-64, Node 22.24, a candidate driver built from the driver with SHA-256 `5e1fef1e...` by
five batches: the three above, then the pointer extents, then `heap.view` and `pointer.rebase` (C1 = C2).

- `verify` accepts the candidate driver and the fixture.
- A test module with host-chosen offsets, 100 runs: checked loads of 1 and 4 bytes through a parameter view, an offset
  pointer in a later block, a returned view and a rebase window give the expected byte or trap exactly outside the
  view's extent. A null allocation traps.
- `pointer.rebase` over stack storage: 58 modules (alignments 1 and 4, extents 4 to 64, addresses inside, outside and
  misaligned) are byte for byte the reference's and trap as ADR-092 states. A 64-bit address gives the reference's
  `WASM-ADDRESS-POINTER-WIDTH` diagnostic.
- A block that receives two different extents, and a `heap.view` larger than its allocation, are rejected by the build
  with the verifier's rules (`MEMORY-PROVENANCE-PROVEN`, `HEAP-VIEW-BOUNDS`).
- The repository's 390 `.xax` stores under 30 MB resolve, build and verify identically with the old and new compiler.
- `test_xax_selfhost_general_build` has the same failures with the old and new compiler at 24 wasm trials, and the
  several-results checks above still pass.
- NOT RUN: Windows, a browser, a benchmark.


## `wasm-host-memory`: `xax-host-v1` allocation on WASI (ADR-519, issue #299)

`wasm-host-memory.xax` is a program store (a build snapshot for `wasm32-wasi-v1`), not a ledger transaction. It
allocates 200000, 65536 and 3 bytes with `xax-host-v1` `commit`, views each block whole, writes a mark at both ends of
each, reads them back after all are written, frees the blocks and passes the sum modulo 101 to `proc_exit`. It was made
by a scratch script over the reference's graph builder (not committed).

A compiler with the lowering builds a module of 864 bytes. It exits 7, the value computed outside XAX, with 7 pages of
memory at the end. The release 0059 seed rejects the store (exit 1, `WASM-FOREIGN-ABI`).

```sh
xaxc build compiler/bootstrap/evolution/native/0060/wasm-host-memory.xax m.wasm m.provenance
node --no-warnings -e 'const fs=require("fs");const{WASI}=require("node:wasi");
const w=new WASI({version:"preview1",returnOnExit:true});
process.exitCode=w.start(new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync("m.wasm")),w.getImportObject()))'
echo $?
```

### Evidence

EXECUTED 2026-12-24, Linux x86-64, Node 22.24, a candidate driver built from the driver with SHA-256 `5e1fef1e...` by
six batches: the five above, then the memory members (C1 = C2).

- `verify` accepts the candidate driver and the fixture.
- 192 allocations with sizes given by the host at run time (0, page boundaries, about `2^32`, up to `2^64 - 1`, and
  random values): after each one the memory has the number of pages that the rule gives.
- Blocks viewed whole keep their marks. A refused allocation (`2^32`, `0xffff0001` and `0xfffffffe` bytes) is null, and
  its `heap.view` traps.
- A 32-bit size, an alignment above 65536, another member name, a `free` without a 64-bit result and a `commit` with two
  size operands reject with `WASM-FOREIGN-ABI`.
- A constant size of `2^63` makes the build decline (exit 2). The release 0059 seed declines the same store, so the
  decline is not from this lowering.
- The repository's 390 `.xax` stores under 30 MB resolve, build and verify identically with the old and new compiler.
- `test_xax_selfhost_general_build` has the same failures with the old and new compiler at 24 wasm trials; at 200 wasm
  and 60 raw trials only the `two_returns` checks fail, as with the multiple-results batch.
- The Wasm link, rebase, WASI and web tests pass (23 tests).
- NOT RUN: Windows, a browser, a benchmark.

## `wasm-jsonmin`: jsonmin on WASI (ADR-519, issue #299)

`wasm-jsonmin.xax` is a program store (a build snapshot for `wasm32-wasi-v1`), not a ledger transaction. It holds the
parser functions of `benchmarks/jsonmin.py` unchanged and a WASI process entry: two buffers from `xax-host-v1`
`commit`, input from `fd_read`, output through `fd_write`, the exit status through `proc_exit`. It was made by a
scratch script over the reference's graph builder (not committed).

A compiler with the lowerings builds a module of 38697 bytes. The release 0059 seed rejects the store (exit 1).

```sh
xaxc build compiler/bootstrap/evolution/native/0060/wasm-jsonmin.xax jsonmin.wasm jsonmin.provenance
printf '{ "a" : [1, 2] }' >in.json
node --no-warnings --no-turbo-fast-api-calls --stack-size=2000 -e 'const fs=require("fs");const{WASI}=require("node:wasi");
const w=new WASI({version:"preview1",returnOnExit:true});
process.exitCode=w.start(new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync("jsonmin.wasm")),w.getImportObject()))' <in.json
# {"a":[1,2]}
```

Two Node flags are part of the evidence below. They are host settings, not properties of the module:

- `--no-turbo-fast-api-calls`: with Node 22.24's default flags, 7 of 100 runs of a four-byte input ended in a
  segmentation fault of `node` (a garbage collection inside the fast call of `node:wasi` `fd_write`); 0 of 100 with the
  flag.
- `--stack-size=2000`: with the default stack, documents nested 200 deep pass and 300 deep end in
  `RangeError: Maximum call stack size exceeded` (exit 1). Linear memory is not touched by the overflow.

### Evidence

EXECUTED 2026-12-24, Linux x86-64, Node 22.24, the candidate driver of `wasm-host-memory`.

- With standard input and output as files and again as pipes, exit status, standard output and standard error equal
  `reference_jsonmin` for: the 30 cases of `tests/test_jsonmin.py`; 156 generated documents and mutations of them; a
  document of 8390986 bytes, the same cut short and with a byte appended; and 7 inputs at the capacity and depth limits
  (16 MiB, 16 MiB + 1, nesting 512, 513 and 100000, a 3 MiB string).
- The Rust twin `benchmarks/jsonmin_rs/jsonmin.rs` (`rustc` 1.97.0, `wasm32-wasip1`, `-C opt-level=3`) matches the
  reference on the same inputs.
- NOT RUN: the wasi-sdk clang arm, Windows, a benchmark.

## `web-jsonmin`: jsonmin as a browser page (ADR-522, issue #300)

`web-jsonmin.xax` is a program store (a build snapshot for `wasm32-browser-v1`), not a ledger transaction.
`web-jsonmin.batch` over `wasm-jsonmin.xax` makes it, byte for byte; the batch was written by a scratch script (not
committed). It keeps the parser functions unchanged, replaces the WASI entry with a page entry and the WASI target
with the browser profile's operations plus `heap.view` and `rotate.right`, and declares `body_text_copy` and
`set_body_text` over heap views.

The page reads the body's text when `_start` runs and replaces it with the minified text and a newline, or with
`jsonmin: invalid JSON at byte N` and a newline. An input over 16 MiB leaves the body empty. Opened as it is, the
body's text is the page's own script, so it shows `jsonmin: invalid JSON at byte 2`.

```sh
xaxc edit compiler/bootstrap/evolution/native/0060/wasm-jsonmin.xax \
    compiler/bootstrap/evolution/native/0060/web-jsonmin.batch web-jsonmin.xax
xaxc verify web-jsonmin.xax web-jsonmin.record
xaxc build web-jsonmin.xax page.html page.provenance
```

`xaxc` is a compiler with ADR-519's lowerings. It builds a page of 41185 bytes that holds a module of 30392 bytes. The
release 0059 seed verifies the store and rejects the build (exit 1, `WASM-ABI-VALUE`).

The baseline pages of [`XAX_BENCHMARKS.md` §15.0f](../../../../../XAX_BENCHMARKS.md#150f-browser-application-leadership-workload-jsonmin-in-a-page-declared-2026-12-24-issue-300-not-run)
are `benchmarks/jsonmin_c/jsonmin_page.c` (Emscripten; with `-DJSONMIN_NULL` the null arm) and
`benchmarks/jsonmin_rs/page.rs` (wasm-bindgen); that section has their build commands.

### Nesting depth

Recursion uses the engine's stack. Deepest nesting that passes on a freshly loaded page, each load in a new browser
process. The `xax` numbers were the same in three repeats; each baseline passes 512, the program's limit.

| Page | Arrays | Objects |
|---|---:|---:|
| `xax` | 262 | 193 |
| Emscripten | 512 | 512 |
| wasm-bindgen | 512 | 512 |

- One level deeper, the `xax` page stops with `RangeError: Maximum call stack size exceeded` and the body keeps the
  input. The program's own limit is 512 (513 is invalid JSON); the engine's limit comes first, also for invalid input
  nested that deep.
- After the 8 MiB document in the same load, 512 nested arrays pass and 512 nested objects still overflow. The limit
  therefore depends on the engine's optimization state and is not a property of the module.

### Evidence

EXECUTED 2026-12-24, Windows 11 x86-64, Chrome 159.0.8154.113, headless, default flags. The compiler is the
repository's driver store (SHA-256 `5e1fef1e…`) with the six candidate batches of ADR-519 (`81045525…`), built with the
pinned Windows seed into an executable (`b08612fa…`). The committed driver with all seven `0060-wasm-*` transactions
(`a12d9f46…`, Linux x86-64, WSL 2) builds the same page.

- `xaxc edit` reproduces `web-jsonmin.xax` (`4454e599…`), `verify` accepts it, and the page is `e1bbe3fc…`.
- On all three pages the body's text equals `reference_jsonmin` of the text the page read for: the cases of
  `tests/test_jsonmin.py`; generated documents and mutations of them; every prefix and some trailing-garbage forms of a
  small document; NUL, BOM and non-ASCII bytes (271 inputs); and 8 MiB documents (whole, cut short, with a byte
  appended), inputs at and over the capacity in bytes and long or deeply nested inputs (16 inputs). The exceptions are
  on the `xax` page alone: the four inputs nested deeper than the engine's stack allows.
- Three of the inputs are not valid UTF-8, so the page reads them with U+FFFD in place of the bad bytes.
- Over the 8 MiB document all three pages give the reference output (4,308,036 bytes, SHA-256 `7705cd8a…`).
- NOT RUN: a benchmark, Firefox, Safari, a mobile browser, a host other than this one.

## `wasm-foreign-results`: one machine result from a foreign declaration (ADR-519, issue #299)

Both stores are program stores (build snapshots for `wasm32-wasi-v1`), not ledger transactions. Each entry calls a host
import with 3 and passes its first result to `proc_exit`. They were made by a scratch script over the reference's graph
builder (not committed).

| Store | Import | A driver with the rule |
|---|---|---|
| `wasm-foreign-one-result.xax` | `env.one`, one machine result and a proof result | builds 141 bytes; exit 7 when the host gives `x + 4` |
| `wasm-foreign-two-results.xax` | `env.two`, two machine results and a proof result | rejects, `XAX.WASM.ABI` / `WASM-ABI-VALUE`, naming the declaration and the count 2 |

The release 0059 seed accepts and builds both. From the repository root, with `$xaxc` a compiler that has the rule:

```sh
t=$(mktemp -d)
"$xaxc" build compiler/bootstrap/evolution/native/0060/wasm-foreign-one-result.xax $t/one.wasm $t/prov
node --no-warnings -e 'const fs=require("fs");const{WASI}=require("node:wasi");
const w=new WASI({version:"preview1",returnOnExit:true});const imports=w.getImportObject();
imports.env={one:x=>x+4};
process.exitCode=w.start(new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(process.argv[1])),imports))' $t/one.wasm
echo $?
"$xaxc" build compiler/bootstrap/evolution/native/0060/wasm-foreign-two-results.xax $t/two.wasm $t/prov; echo $?  # 1
```

### Evidence

EXECUTED 2026-12-24, Linux x86-64 (WSL 2), Node 22.12, the driver with all seven `0060-wasm-*` transactions (C1 = C2;
C1 is 25217194 bytes, SHA-256 `49b2b318...`).

- `verify` accepts the driver and both fixtures. The control exits 7 under Node; the other store rejects with the record
  above.
- Scratch probes (not committed): declarations with 2, 3 and 9 machine results, mixed widths, a proof result before or
  between them, a call in a called function, the `wasm32-core-module-v2`, browser and legacy targets all reject, the
  legacy one with `WASM-ABI-BITS`. Controls with no or one machine result build or reject alike with the unchanged driver,
  after six batches and after seven.
- A scan of the earlier committed stores and the WASI and web platform packages, and a search of the test sources,
  found no `wasm32-import` declaration with more than one machine result.
- The repository's 456 `.xax` stores under 2,000,000 bytes resolve, build and verify identically with the compiler of
  the unchanged driver and the new one, except the five other `wasm-*` fixtures, which now build, and
  `wasm-foreign-two-results.xax`, which now rejects.
- NOT RUN: Windows, a browser, stores of 2,000,000 bytes and more in that comparison.

## `edit-order`: definitions in any order (ADR-432 amendment 1, issue #512)

The edit engine wrote supplied objects strictly in batch order. A definition that calls a store function the batch
rebuilds, placed before the definition that replaces what that function calls, stopped the edit, and the engine still
wrote the candidate with exit 0. `edit-order-base.xax` holds `a`, `b`, `g` (calls `a`) and `h` (calls `b`), all module
members; it is `seed.xax` of the ledger tool with these four added.

| Files | On | Unchanged driver | This driver |
|---|---|---|---|
| `edit-order-noop.batch`: `define @t` (calls `g`), `define @a2`, `member @t`, `replace a @a2` | `edit-order-base.xax` | exit 0, the input store byte for byte | exit 0, applied; `verify` accepts |
| `edit-order-holes.batch`: the same with an independent `b2` defined first and `replace b @b2` | the same | exit 0, a store with missing objects (`ID-REFERENCE-RESOLVED`) | exit 0; `verify` accepts |
| `edit-order-control.batch`: `edit-order-holes.batch` with `@a2` before `@t` | the same | exit 0; `verify` accepts | the same store, and the same store as `edit-order-holes.batch` |
| `edit-order-cycle.batch`: `define @t` (calls `g`), `replace a @t` | the same | exit 0, the input store byte for byte | exit 1, `EDIT-DEPENDENCY-CYCLE` |
| `edit-order-cycle.record`: an edit record whose `REPLACE_REFERENCE` makes `g` call `h`, which calls `g` | `edit-order-cycle-base.xax` (`a`, `g`, `h`) | exit 0, the input store byte for byte | exit 1, `EDIT-DEPENDENCY-CYCLE` |

From the repository root, with `$xaxc` a compiler that has the rule:

```sh
d=compiler/bootstrap/evolution/native/0060
t=$(mktemp -d)
for c in noop holes control cycle; do
    "$xaxc" edit $d/edit-order-base.xax $d/edit-order-$c.batch $t/$c.xax; echo "$c edit $?"       # 0 0 0 1
    [ $c = cycle ] || { "$xaxc" verify $t/$c.xax $t/record; echo "$c verify $?"; }                 # 0 0 0
done
cmp $t/holes.xax $t/control.xax
"$xaxc" edit $d/edit-order-cycle-base.xax $d/edit-order-cycle.record $t/record.xax; echo $?          # 1
: > $t/text; "$xaxc" edit $d/edit-order-base.xax $t/cycle.xax $t/text; cat $t/text                   # the rejection
```

No test module runs these: the suite's native tests use the pinned seed, which keeps the old behaviour until the
release rotates it.

A missing target (a `MEMBER` or child that neither the store nor the record holds) is not a cycle: the ledger
transaction `0060-edit-member-target` keeps the rejection already recorded for it, so the edit reports
`EDIT-REFERENCE-TARGET` with the module and the member. EXECUTED, Linux x86-64, 2026-12-25: C1 = C2, sha256
`fa50978360a119b3c533d718f01d288bf773ba9cdc68447aaf57fdfaf3c07c13`; with C1 the missing-member record gives the 0059
seed's diagnostic byte for byte, the commands above behave as listed, and every other `edit` of `EditCommandTests`
gives the pinned seed's bytes.

### Evidence

EXECUTED, Linux x86-64 (WSL Ubuntu 24.04), 2026-12-24:

- `evolve.sh apply` of `../../0060-edit-define-order.batch` with the pinned seed; `evolve.sh check` passes.
- C1 = C2, sha256 `c16dc49c2114f3ccbc5b0e00c1ad3456662ac24a91e437900f7a121998ab8e36`, 25,244,762 bytes; C1's `verify`
  accepts the driver (sha256 `661ce62b44eadbd36d3ad5764337600ad4516a36739fe9f00fd4eefc86b5bee5`).
- The commands above with C1, and the "Unchanged driver" column with the pinned seed.

EXECUTED, Windows 11, with a Windows compiler cross-built from this driver:

- The commands above.
- `evolve.sh replay --jobs 3`: 469 of 469 transactions give the committed stores.
- 132 batch files outside the ledger (the oracle's slices among them) applied with the previous compiler and with this
  one: the same exit status and bytes for each. 44 other batch files had no matching base store here: NOT RUN.
- 240 generated call graphs (4 to 10 functions, a few replacements and definitions in random order) against the same
  batch in dependency order: two batches rejected under the limit ADR-432 amendment 1 states, one batch the previous compiler
  dropped in either order and this one applies, and otherwise equal bytes or a rejection of a cycle.

MEASURED, Windows 11, three alternating runs, previous compiler against this one, on the driver store before the
change: applying `0060-edit-define-order.batch` 19.4 s against 19.3 to 19.6 s; the function list 17.2 to 17.7 s against
17.0 to 17.1 s.
