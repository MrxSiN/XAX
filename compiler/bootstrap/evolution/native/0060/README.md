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

## Ledgers 0060-checked: typing of the checked and saturating operations (ADR-498, issue #349)

| Batches | Store | Change |
|---|---|---|
| `0060-checked-01-*` to `0060-checked-08-*` | the driver | eight functions |
| `0060-checked-typing-01-*` to `0060-checked-typing-05-*` | `xax_op_typing.xax` | the five functions of the same rules |

Each batch changes one function, because the edit engine does not replace a function and its ancestor in one batch.
Two kinds of change, nothing else:

- **Known operations.** A check `operation <= 78` becomes `operation <= 95`.
- **Binary integer class.** A test `operation == urem` (or the last test of the same chain) also holds for 79 to 95, so
  the operations get the arity and type rules of `add.wrap`.

A target cannot list the operations (`TARGET-OPERATIONS-CANONICAL`) and no backend lowers them, so `build` rejects a
program that has one. The table gives the rule for each target family; a used result, an unused result, constant
operands and a node in a callee all give it.

| Target family | Rule |
|---|---|
| x86-64 (Windows, Linux) | `NATIVE-OP-TARGET-SUPPORTED` |
| AArch64 | `AARCH64-OP-TARGET-SUPPORTED` |
| RISC-V | `RISCV64-OP-TARGET-SUPPORTED` |
| WebAssembly | `WASM-OP-TARGET-SUPPORTED` |
| SPIR-V | `SPIRV-OP-TARGET-SUPPORTED` |
| JVM | `JVM-OP-TARGET-SUPPORTED` |
| Android arm64 library | exit 2 (declined) |

### Fixtures

- `checked-w1`, `-w8`, `-w16`, `-w32` and `-w64`: one function per operation at that width, and an `edges` function that
  returns the number of its checks that fail (0). They run on the native oracle only. `checked-traps.tsv` lists the
  calls and their results.
- `checked-reject-*`: malformed uses, rejected with `TYPE-BITS`, `GRAPH-OP-TYPE` or `GRAPH-OP-ARITY`, and operation 96,
  rejected with `GRAPH-OP-SUPPORTED`.

The `expected` list of `GRAPH-OP-SUPPORTED` still names operations 1 to 78. The Python reference does not know the
operations and rejects all of them with that rule: it is migration debt (ADR-405), and the native oracle defines them.

Views and batches write the operations as `op79` to `op95`; they have no names there yet.

### Evidence

EXECUTED 2026-12-23, Linux x86-64, with the 0059 Linux seed's build of the changed driver (C1, 24,448,954 bytes; C1
builds the same bytes again):

- `xaxc verify` accepts the changed driver and the changed `xax_op_typing.xax`.
- The table's rules, for operations 79, 85, 91 and 93 (JVM and Android: 79 and 91), beside `add.wrap`, which builds.
- For 15 malformed shapes, each of the 17 operations gets the verdict and rule of `add.wrap`.
- The native oracle gives every result of `checked-traps.tsv`.
- 383 stores of the repository (all below 2 MB): `resolve`, `build` and `verify` give the same bytes, records and exit
  codes as the seed. 153 build and 242 verify.

NOT RUN: Windows, and DEX (its request form for one program declines with and without the operations).

## `stack`: a program that declares a bounded stack (ADR-499, issue #352; ADR-500, issue #460)

The ledger transaction `0060-bounded-stack` adds three functions to the driver and one call in its `main`: the check of
the `xax-bounded-stack-v1` carrier. The transactions `0060-decode-limits-01` to `-03` change five functions of the driver
that decode an object or a batch: a loop over a count that the input states also ends at the end of the input, at the
table's capacity, or at the first rejection. Before, a malformed count could make `verify` and `edit` run for a very
long time before they rejected the input ([docs/09 §16](../../../../../docs/09_AI_PROTOCOL.md#16-the-native-workspace-adr-360), "Input limits"). The other files are program stores. Each batch adds the carrier to the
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

NOT RUN: Windows.

## `foreign-pointer`: code pointers with proof interfaces at a foreign call (ADR-514, issue #458)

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
again): the five batches apply to the stores committed here and `verify` gives the table's results. The two accepted programs build (1,536 bytes each, SHA-256
`8f6fa6de…` and `79878597…`) and exit 42 under Wine 9.0. The changed `xax_op_typing.xax` gives the same verdicts; run
through the Python reference, which renders its records, the three rejections read `FOREIGN-CALL-CONTRACT`. The
reference itself is frozen and does not have the rule (ADR-405). NOT RUN: Windows. No automated test runs these stores.
