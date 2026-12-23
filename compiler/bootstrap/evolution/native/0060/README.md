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
