# Release 0060 fixtures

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
9.0 with Xvfb. NOT RUN: Windows. No automated test runs these stores.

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

The protocol has one resource type per state, `resource<458, state>`, with no flags and no transitions. Three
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
x=compiler/bootstrap/seed/xaxc-linux-x86_64; f=compiler/bootstrap/evolution/native/0060; t=$(mktemp -d)
$x build $f/protocol-ok.xax $t/protocol.exe $t/prov && wine $t/protocol.exe; echo $?
```

### Evidence

EXECUTED 2026-12-23, Linux x86-64, the 0059 Linux seed: the ten batches apply to the stores committed here, `verify`
gives the table's results, and the reference gives the same verdicts and rules. `protocol-ok` builds (1,536 bytes,
SHA-256 `393d5ea2…`) and `protocol-both-paths` builds (1,536 bytes, SHA-256 `7108a29f…`); both exit 42 under Wine 9.0.
NOT RUN: Windows. No automated test runs these stores.

## `failure`: status paths, traps and an unwinding ABI (ADR-509, issue #459)

Program stores on `../0056/pe-icon-none.xax`, made and run as the `protocol` stores above. `work` creates an event
(its handle's owner is `resource<459, 1>`, which only `CloseHandle` takes), calls `SetEvent`, and branches on the
status.

| Store | On the failure path | `xaxc verify` |
|---|---|---|
| `failure-status-cleanup` | closes the handle and returns a status | accepts |
| `failure-status-leak` | returns the status with the handle open | `RESOURCE-LINEAR-CONTINUATION` |
| `failure-trap-holding` | traps with the handle open | `RESOURCE-LINEAR-CONTINUATION` |
| `failure-trap-after-release` | closes the handle, then traps | accepts |
| `failure-unwinding-abi` | none: `main` calls a declaration under `win64-c-unwind` | `FOREIGN-CALL-ABI` |

### Evidence

EXECUTED 2026-12-23, Linux x86-64, the 0059 Linux seed: the five batches apply to the stores committed here, `verify`
gives the table's results, and the reference gives the same verdicts and rules. The two accepted programs build
(1,536 bytes each, SHA-256 `178a4b5d…` and `67e8a8a3…`) and exit 42 under Wine 9.0; `SetEvent` succeeds there, so
neither run takes the failure path. NOT RUN: Windows. No automated test runs these stores.

## `spirv`: structured control flow in SPIR-V kernels (ADR-515, issue #301)

Build snapshot stores of seven `spirv-vulkan-compute-v1` kernels. Every kernel reads `r = src[invocation]`, runs its
control-flow graph on `r` with a fuel counter of 12, and stores into `out[invocation]`; `src` and `out` are 64 words.
The stores were written by a scratch script over the reference's graph builder (not committed).

The driver change itself is not in these commits: it is an edit batch held for integration (ADR-515). The committed
seed therefore still emits the dispatch loop for all seven.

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

Linux x86-64, from the repository root. With the committed seed this gives the "seed" bytes; put a driver that has the
change in `x` for the others.

```sh
x=compiler/bootstrap/seed/xaxc-linux-x86_64; f=compiler/bootstrap/evolution/native/0060; t=$(mktemp -d)
$x build $f/spirv-if-else.xax $t/m.spv $t/prov && spirv-val --target-env vulkan1.1 $t/m.spv
```

### Evidence

EXECUTED 2026-12-23, Linux x86-64. The committed seed (SHA-256 `e7469401…`) accepts the seven stores (`verify`) and
builds them; its modules equal the Python reference's. The changed driver (ADR-515, "Evidence") builds them too. All
modules of both pass `spirv-val --target-env vulkan1.1`. The changed driver's modules give the reference executor's
buffers and status word on llvmpipe (Mesa 25.2.8, a CPU) for launch counts 64, 37, 1 and 0. NOT RUN: a physical GPU.
No automated test runs these stores.
