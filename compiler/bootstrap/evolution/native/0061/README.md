# Release 0061 fixtures

## `wasm-control-flow`: structured control flow on Wasm (ADR-525, issues #299 and #300)

`wasm-control-flow.xax` is a program store (a build snapshot for `wasm32-core-module-v2`), not a ledger transaction. Its
entry `(bits<32> k, bits<64> a, bits<64> b)` calls function `k` of nine functions with random control-flow graphs of 2 to
14 blocks: seven have loops, three (0, 3 and 8) are irreducible and keep the dispatch loop, and one block traps. It was
made by a scratch script over the reference's graph builder (not committed).

With `a` = 12345 and `b` = 6789, functions 0 to 8 return 19134, 640587648753028, 46097448291930, 152399482197072,
6788014600, 12346041108, 2245426917, 6789020367 and 3000010. The release 0060 seed's module (9,788 bytes) and the module
with the change (7,467 bytes) agree. `GeneralBuildTests.test_raw_images` builds the store and compares results, traps and
memory with the Python reference's module.

The ledger entries are `0061-wasm-local-reuse` (reading and writing locals) and `0061-wasm-structured` (the lowering).

### Evidence

EXECUTED 2026-12-25. Linux runs are WSL 2 (Ubuntu 24.04) with Node 22; "old" is the pinned 0060 seed and "new" the
compiler that it builds from the changed driver (C1, 25,271,754 bytes, SHA-256 `7bd9b45e9e936c3a…`).

- C1 builds the same bytes and the same resolved request again (C1 = C2). `verify` accepts the driver.
- Old and new modules of 762 random programs (12 or 16 functions, 24 calls of each) give the same result or trap for every
  call, in Node. The generator makes loops, nested joins, irreducible graphs and traps; it is scratch code.
- 464 repository stores of up to 3 MB verify and build the same with both compilers, except eleven Wasm programs, whose
  modules differ by design.
- `test_browser_pages` with 80 trials and `test_raw_images` with 20 per kind, against the Python reference: all agree
  except four `two_returns` programs that the driver builds and the reference rejects since ADR-519; the old compiler
  has the same four.
- The Wasm, WASI, browser, recursion, byte-view and compiler test files pass with the new compiler in place of the seed.
- jsonmin on Windows 11 with Node: the module shrinks from 38,697 to 9,863 bytes and the page from 41,185 to 12,453;
  the output for the benchmark document is identical. Documents nested 300 and 512 deep now pass with Node's default
  stack; the old module fails on both.
- Diagnostic timing on the same PC, not a benchmark result: `start()` takes 23.1 ms (old 122.6, clang 20.2); the
  browser page 32.1 ms (old 121.7, Emscripten 30.0).
- NOT RUN: engines other than V8, wabt.
