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

## `spirv-window`: a loop written twice (ADR-526, issue #301)

`spirv-window.xax` is a program store (a build snapshot for `spirv-vulkan-compute-v1`), not a ledger transaction. Its
kernel runs over 32 elements with a loop that walks a window of a view. The window of late invocations reaches past the
view, so they take the checked copy of the loop and invocation 31 traps (status 0x20000). It was picked by a scratch
script from random kernels (below). The release 0060 seed's module is 5,300 bytes, the one with the change 7,832 bytes.
`GeneralBuildTests.test_spirv_modules_execute` runs it on a Vulkan device against the reference executor.

The ledger entry is `0061-spirv-versioned-loops`.

### Evidence

EXECUTED 2026-12-25. "New" is the compiler that the pinned 0060 seed builds from the changed driver (C1, 25,437,242
bytes, SHA-256 `f0648c60…`); "old" is the pinned seed.

- C1 builds the same bytes and the same resolved request again (C1 = C2). `verify` accepts the driver.
- Linux, llvmpipe (Mesa 25.2.8): 2,400 random loop kernels, 806 of them written twice and 441 of those with a trap.
  Every new module passes `spirv-val --target-env vulkan1.1` and gives the old module's buffers and status word. The
  loops vary the start, step, bound, comparison, window, nesting and branches in the body; the generator is scratch code.
- Of the same kernels 2,005 also match the reference executor. The others mostly have odd starts or steps, where the
  lowering traps a misaligned index and the reference executor reads it. One aligned kernel of an earlier run differed
  under both compilers: its loop ends with `!=`, and changing only that instruction of the module to the equivalent `<`
  gives the right result, so this is a fault of llvmpipe.
- 464 repository stores of up to 3 MB verify and build the same with and without the change.
- `test_spirv_modules`, `test_spirv_modules_execute`, `test_xax_spirv.py` and `test_xax_gpu_kernel_fixtures.py` pass
  with the new compiler in place of the seed.
- Diagnostic timing on Windows 11, 256 dispatches of the hash-records kernel per sample, not a benchmark result: Radeon
  6.29 to 6.35 ms (old 21.2 to 21.4, GLSL without checks 6.25 to 6.30); RTX 3060 907 us (old 906, GLSL 871).
- NOT RUN: the random kernels on the Radeon and RTX GPUs.

## Placement of short loops (ADR-527, issue #298)

| Ledger entry | Store | Step |
|---|---|---|
| `0061-short-loop-placement` | the driver | the block emitter asks a new function for the NOP bytes before a block |
| `0061-short-loop-placement-x86` | `xax_x86_64_general.xax` | the same step |

In a PE image the new function finds a loop of at most 6 consecutive blocks and 12 nodes that starts at the block, and
returns the bytes to offset 32 of the next 64-byte line. For other loop heads it returns what the emitter used before.

### Evidence

EXECUTED 2026-12-25 with C1, the compiler that the pinned 0060 seed builds from the changed driver (25,438,986 bytes).

- C1 builds the same bytes and the same resolved request again. `verify` accepts both stores.
- Of 464 repository stores of up to 3 MB, 14 give other bytes than with the compiler before this change, and all 14 are
  PE programs. Compared instruction by instruction, the two builds of each have the same instructions, jump targets and
  constant data; only filler (NOPs, and `int3` before constant tables) differs.
- `chains` at the nine placements of `XAX_BENCHMARKS.md` §15.47: the walk loop is at offset 32 in all of them (before:
  16, 32, 0, 32, 32, 0, 48, 16, 16). Every program writes `1048576 9437420` and exits 0 on Windows 11.
- Diagnostic timing on Windows 11, Ryzen 9 5900HS, 34 rounds, PC not idle, not a benchmark result. Minimum of the four
  placements chosen by §15.47: 64.9 to 65.9 ms (before: 65.6 to 67.3; `gcc-O2-soa` 67.8 to 69.7, `gcc-O3-soa` 67.7 to
  69.9).
- NOT RUN: other processors.
