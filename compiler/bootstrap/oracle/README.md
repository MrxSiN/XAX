# The native reference executor (ADR-405)

`xax_oracle.xax` is an XAX build request store: an interpreter of canonical graph semantics, independent of the
compiler (design: `docs/proposals/native-oracle.md`). Its main has the general driver's entry and reaches files only
through the driver's host functions, so it runs as a Linux x86-64 process and, hosted by
`../windows/generator/generate.sh`, as a Windows x86-64 one (`xax_oracle_windows.xax`). `sh oracle.sh <arguments>`
builds the host's store with that host's pinned seed and runs it.

```text
xax_oracle run <store> <function CID> <argument>...
xax_oracle check <store> <subject CID> <post CID> [<pre CID>]
```

`check` is described in [Check mode](#check-mode-adr-523); the rest of this list is `run`.

- Arguments and results are unsigned decimals, one per `bits<N>` parameter or result.
- Exit 0 prints the results, one per line.
- Exit 1 prints `trap <payload hex>`: the trap terminator's payload, `02` for a division by zero, or `03` for an
  integer overflow (operations 79-84 and 91).
- Exit 2 prints `decline <operation>`. An operation outside the slices, or `decline 0` for a type that is not
  `bits<1..64>` or a callee that is not a function. `decline 512` and `decline 16384` are the [limits](#limits) on
  values and trap payloads.
- Exit 3 prints `fuel` (100,000 block entries and nodes) or `error`.

The store is not verified here; run `xaxc verify` on it first, as `execute` verifies first.

## Check mode (ADR-523)

`check` decides one behavioural obligation by running it on a finite set of inputs
([ADR-523](../../../XAX_DECISIONS.md#adr-523--the-oracle-checks-behavioural-obligations-by-enumeration-issue-356-release-0060-2026-12-24);
[ADR-534](../../../XAX_DECISIONS.md#adr-534--wrapping-arithmetic-contracts-are-decided-at-any-width-by-evaluating-a-grid-issue-356-release-0062-2026-12-25);
[ADR-452](../../../XAX_DECISIONS.md#adr-452--behavioural-obligations-outside-program-identity-proposal-2026-12-10)).
It runs the whole set in one process: for every input, `pre(inputs)` (if given), then `subject(inputs)`, then
`post(inputs, results)`. Run `xaxc verify` on the store first; `check` does not verify it.

- **Signatures.** Every parameter and result is `bits<1..64>`. The subject is a function that is not a recursion-group
  member, with at most 16 parameters and 16 results. `post` takes the subject's parameter types followed by its result
  types and returns one `bits<1>`; `pre` takes the parameter types and returns one `bits<1>`.
- **Inputs, at most 16 parameter bits.** All values of the parameter types (65,536 inputs at most), for any subject.
- **Inputs, more than 16 parameter bits.** Only for the [polynomial class](#more-than-16-bits-the-polynomial-class): a
  grid of at most 65,536 points that decides the obligation for every input.
- **Order.** Inputs are unsigned and the first parameter is the most significant.
- **Fuel.** Each of the three calls gets its own 100,000 block entries and nodes, as `run` does. All calls of one
  check share 268,435,456 (about half a minute); past that the report is `unknown ... fuel` at the input it stopped on.
- **Report.** One line; `<in>` and `<out>` are unsigned decimals in parameter and result order.

| Exit | Report | Meaning |
|---|---|---|
| 0 | `proven-exhaustive <inputs> <inputs where pre is 1>` | every input where `pre` is 1 returns and satisfies `post`; all of them were run |
| 0 | `proven-validator <points> <points>` | polynomial class: every input of the parameter types returns and satisfies `post`; the grid points were run and the rest follows from the degree bound |
| 1 | `refuted in <in>... out <out>...` | the first input where `post` is 0 |
| 1 | `refuted in <in>... <pre\|subject\|post> trap <payload>` | the first input where that call traps |
| 2 | `unknown in <in>... <pre\|subject\|post> <decline N\|fuel\|error>` | the oracle could not evaluate that call |
| 2 | `unknown vacuous <inputs>` | `pre` is 0 everywhere, so nothing was checked |
| 2 | `unknown domain` | more than 16 parameter bits, and outside the polynomial class or over 65,536 grid points: not decided, nothing was run |
| 2 | `unknown signature` | a CID is missing or is not a function, or a signature does not fit |
| 3 | `error` | not two or three 64-character CIDs |

Each answer means one of three things:

- **Proved** (exit 0). The statement holds for every input of the subject's parameter types on which `pre` is 1. It is
  partial correctness (termination within the fuel), says nothing about other types or other functions, and is relative
  to this oracle and a verified store: an oracle fault is not detected by it.
- **Refuted** (exit 1). The reported input fails. It was run: `run` on the subject and then on `post` repeats it.
- **Not decided** (exit 2, any `unknown`). Neither. It is not a pass, and nothing was sampled.

### More than 16 bits: the polynomial class

With no `pre`, `check` also decides a `subject` and `post` that are straight-line wrapping arithmetic, at any width:

- each ends its entry block with `ret` and uses only `constant`, `add.wrap`, `sub.wrap` and `mul.wrap`, the operands
  and result of one operation having one width;
- `post`'s last node is one equality `int.compare`, and `post` returns it.

For each parameter the oracle bounds the degree d of the compared difference (`mul.wrap` adds degrees, `add.wrap` and
`sub.wrap` take the larger) and runs that parameter over 0 to d, or over all its values if there are no more. A
polynomial over Z/2^w of those degrees that is 0 on that grid is 0 everywhere
([ADR-534](../../../XAX_DECISIONS.md#adr-534--wrapping-arithmetic-contracts-are-decided-at-any-width-by-evaluating-a-grid-issue-356-release-0062-2026-12-25)
gives the argument). A refutation is the first failing grid point in canonical order.

Not in the class, so `unknown domain`: comparisons other than the last equality, bit operations, shifts, divisions,
width changes, calls, branches, loops and any precondition.

**Slice 1** covers:

- `constant`, `add.wrap`, `sub.wrap`, `mul.wrap`, `bit.xor`, `bit.and`, `bit.or`, `udiv`, `urem`, `rotate.right`,
  `int.compare` (all ten predicates), `int.truncate`, `int.zero.extend` and `call.direct`;
- the terminators `br`, `cbr`, `ret` and `trap`.

**Slice 2** adds recursion groups. A group member function's graph is its group's member, and `call.group.member`
calls a member of the caller's own group: each frame records its group.

**Slice 3** adds stack memory: `stack.alloc`, `address.offset`, `store.bits.le`, `load.bits.le`, `stack.end`,
`checked.load.bits.le` and `checked.store.bits.le`, with pointer, effect and resource types as values. A checked access
past its allocation, or misaligned within it, traps with the payload `memory-check` (exit 1, `trap 6d656d6f72792d636865636b`),
as `execute` does. The bound `offset + size <= extent` is evaluated without a 64-bit wrap, so a `bits<64>` offset near
2^64 traps (ADR-412 (4)). Pointers into the target's address space (`pointer.address`, `pointer.rebase`), heap views and growable
accesses stay declined.

**Slice 4** adds `aggregate.make`, `aggregate.get`, `sum.make`, `sum.tag`
and `sum.get`, with tuple, array and sum types as values. An aggregate or sum value is the frame view's address of its
words in an arena from byte 983,040 to 1,040,384, whose cursor is control slot 1000: an aggregate is its operands'
words, a sum its tag and its value. The arena is never freed, so a value outlives the frame that made it; past
57,344 bytes a call declines (`decline 0`). The wrong variant traps with the payload `sum-variant`, written to the
store view's last 32 bytes (after the 32-byte function CID). An aggregate or sum entry parameter or result is outside
the command line and is not checked: give the oracle bits and float entries.

Slice 4 also adds the float operations `float.add`, `float.sub`, `float.mul`, `float.div`, `float.compare`,
`uint.to.float`, `sint.to.float`, `float.convert`, `float.to.uint.trunc` and `float.to.sint.trunc` on `float<binary32>`
and `float<binary64>` values. A float argument or result is its IEEE bits as an unsigned decimal. The arithmetic is
integers only (`@op5` and the `@fadd`… helpers of `slice4-floats.batch`), because XAX cannot reinterpret bits as a
float: a `pointer.cast` between element types is rejected (`XAX.MEMORY.POINTER_CAST`) and a checked load is always
`bits`. So the oracle does not trust the compiler's float lowering either. Results are rounded to nearest, ties to
even, like the Python executor (binary32 through binary64 and one narrowing, which gives the same result for these
operations). A NaN result is the canonical quiet NaN (`0x7FF8000000000000`, `0x7FC00000`), so a comparison with
another executor treats any two NaNs as equal. A float-to-integer truncation that is not defined traps with
`float-conversion`: NaN, an infinity, a negative value for the unsigned form, or a value out of the result's range.

How it works:

- The store is read into one view. Objects are found by CID through a walk of the records.
- A call builds a frame in two passes over its graph's body: the first counts nodes and slots; the second lays out
  the block table (parameter slots, first node, node count, terminator position), the node table (position,
  result slot, operation) and the slots (value, mask).
- Frames are on an explicit stack with caller, destination and resume fields, because tools cannot recurse.
- A stack allocation takes zeroed words from the top of the same frame stack, after its extent word, and is released
  when its frame returns. A pointer is the allocation's data address times 2^32 plus its offset, so a checked access
  finds the allocation's extent and its own offset from the pointer alone.
- An edge copies its values through a buffer, so that parallel block arguments are correct.
- A binary operation computes every candidate result and keeps the one its operation selects; division by zero
  traps.
- A signed comparison flips the operand's sign bit; a rotation uses the result's mask.

It shares no code with the compiler. It copies no compiler function, decodes the canonical bytes itself and reads
no `xaxc edit` view.

How it was made: `oracle.batch` is a native batch (docs/09_AI_PROTOCOL.md §16) on
`../evolution/ledger-tool/seed.xax`, written by hand without a generator of its logic. Its result is `xax_oracle.xax`,
and `xaxc verify` accepts it. Change it by a further batch on `xax_oracle.xax`, then `xaxc verify`.

### Limits

Each is enforced by the oracle itself, so a run or a check past one is never a pass.

| Limit | Past it | Enforced in |
|---|---|---|
| 512 values on one edge, call or return | `decline 512` | `@evals` (writes the value buffer), `@tstore` and `@prints` (read it), `@run` (its one exit) |
| a trap payload of 16,384 bytes | `decline 16384` | `@run` |
| 896 KiB of frames and stack allocations in all | `error` | `@enterx` (frames), `@mem` (`stack.alloc`, also an extent over 896 KiB) |
| 57,344 bytes of aggregates and sums in one run | `decline 0` | `@op4` |
| 100,000 block entries and nodes in one call | `fuel` | `@run` |
| 268,435,456 block entries and nodes in one check | `fuel` | `@chk_eval` |
| `check`: 16 parameters, 16 results | `unknown signature` or `unknown domain` | `@chk_subj` |
| `check`: 16 parameter bits, or past them a grid of 65,536 points | `unknown domain` | `@chk_plan` |
| a store of at most 268,434,430 bytes (256 MiB less `check`'s 1 KiB) | exit 3 | `@main` |
| 1,024 command-line arguments, each under 4 KiB, 48 KiB in all | exit 3 | `@main` |

A CID argument is 32 bytes in hexadecimal. The oracle does not check what `xaxc verify` checks, among it the number of
operands of an operation and that every value and block reference exists: verify a store first.

**Checked (EXECUTED, WSL 2, the pinned seed `36e2b756…`, 2026-11-16):**

- On the whole x86-64 register-lowering corpus (160 programs of `test_xax_regalloc_differential`), the native and
  Python executors give the same results (`../../benchmarks/oracle_x86_64_regalloc_evidence.json`).
- They also agree on division by zero, an explicit trap with a payload, signed comparisons on `bits<8>`, a
  32-bit rotation, two results and fuel exhaustion.
- A float operation and a float parameter decline.
- So `test_xax_regalloc_differential` compares the native code with this oracle (ADR-405 (4)), and
  `tests/test_native_oracle.py` keeps checking that both oracles agree.
- Slice 1 also covers two more corpora. Narrow and signed `int.compare` (3,840 cases of
  `test_x86_64_narrow_signed_compare`) and compares reused after their branch (6 cases of
  `test_native_branch_fusion`) agree in both executors (`../../benchmarks/oracle_x86_64_compare_evidence.json`).
  Both tests now take their expected values from `oracle_execute`: the native oracle on Linux x86-64 and, since
  2026-11-28, on Windows x86-64 (see "The Windows build" below); the Python executor elsewhere.
- Slice 2: recursion groups agree in both executors (10 cases of `test_xax_recursion`, among them mutual recursion
  200 calls deep; `../../benchmarks/oracle_recursion_evidence.json`), and the register-lowering corpus still agrees
  160 of 160. `test_xax_recursion`'s execution check uses `oracle_execute`. Frames take about 0.5 KiB each, so about
  1,800 calls fit; the Python executor stops at its host recursion limit sooner.
- Slice 3: on the stack-memory corpus of `test_xax_byte_view_widening` (sizes 1, 2, 4 and 8, loads and stores, offsets
  0 to 33, 646 cases) both executors give the same results and traps (`../../benchmarks/oracle_memory_evidence.json`).
  The earlier areas still agree. That test's execution check now takes its expected values from the native oracle on
  Linux x86-64, and `tests/test_native_oracle.py` keeps checking that both oracles agree.

## The Windows build (2026-11-28)

`driver.batch` gives `@main` the general driver's entry (the file system, the process and 22 memory tokens), as the
request tool's `driver.batch` did for that tool. The rest of the program is unchanged.

- Views come from the driver's `xax-host-v1` declarations: a committed 64 KiB view A (reads, the current argument's
  text), a committed 64 KiB argument stash S, a committed 4 KiB view Q, the committed 1 MiB frame view and a reserved
  256 MiB store view.
- `argc` is read once and one `arg_copy` site copies every argument, from the last down to 2, into Q and then into S
  (offset and length at `16k`, text from 16 KiB on). Argument 2, the store path, is still in Q, the view
  `host_open` takes. Each later use of an argument copies it from S into A, where the unchanged code reads it.
- The store is read with `host_read` in 64 KiB pieces through A, because Windows `ReadFile` into a reserved page
  fails. The output goes from the frame view through A in 64 KiB pieces to `host_write` on standard output.
- New limits: 4 to 1,024 arguments, each under 4 KiB, at most 48 KiB of argument text in all. Anything else exits 3
  with `error`. On Windows the host layer's `_write` writes text mode, so each output line ends with CR LF.
- `xax_oracle.xax` is `oracle.batch`, `driver.batch`, then slice 4's `slice4-types.batch` (`@tmask`: tuple, array
  and sum types get a mask), `slice4-aggregates.batch` (`@snode` knows operations 51-55, `@opx` sends them to the new
  `@op4`), `slice4-floats-types.batch` (float masks) and `slice4-floats.batch` (operations 44-50 and 58-60, `@op5`)
  on `../evolution/ledger-tool/seed.xax`, then slice 5's `slice5-atomics.batch` (`@op6`; `@snode` and `@opx` know
  operations 20-24 and 56), then slice 6's `slice6-snode.batch` and `slice6-indirect.batch`
  (`function.address` and `call.indirect`), then slice 7's `slice7-checked.batch`, `slice7-kind.batch`,
  `slice7-known.batch` and `slice7-trap.batch`, then `slice8-check.batch` (check mode),
  `slice9-limits.batch` and `slice9-exit.batch` (the limits), then `slice10-poly.batch` and `slice10-domain.batch`
(the polynomial class) (`tests/test_native_oracle.py`), and `xax_oracle_windows.xax` is `generate.sh`'s output for it
  (`tests/test_windows_generator.py`). Change the program by a further batch on `xax_oracle.xax`, then regenerate the
  Windows store.

**Checked (EXECUTED, 2026-11-28):** `tests/test_native_oracle.py` on Windows 11 with the Windows store built by the
pinned Windows seed: 8 passed (the Linux-only store check skipped), 4,111 subtests. Both oracles agree on the
register-lowering (160), narrow-compare (3,840), branch-fusion (6), recursion (10), stack-memory (60) and trap (7)
corpora (`../../benchmarks/oracle_windows_evidence.json`). The same file on Linux x86-64 (WSL 2, the pinned Linux
seed, `XAX_REQUIRE_NATIVE=1`): 9 passed, 4,111 subtests. Both seeds make the same two stores byte for byte. The tests
that take their expected values from `oracle_execute` (narrow compare, recursion, branch fusion, sign-extend
composition, byte-view widening) pass on Windows with the native oracle (23 passed, 3,875 subtests). They take
148 s instead of 42 s, because each case starts a process.

**Slice 4, aggregates and sums (EXECUTED, 2026-11-28):** both oracles agree on 10 cases on Windows 11 and on Linux
x86-64 (WSL 2): test_xax_general_language's tuple/array and sum programs at three inputs each, the sum-variant trap, a
tag with a 64-bit value, nested aggregates and an aggregate returned by a callee
(`../../benchmarks/oracle_aggregates_evidence.json`). The earlier corpora still agree (4,121 subtests on each host), and
test_xax_general_language's two checks now take their values from `oracle_execute`.

**Slice 4, floats (EXECUTED, 2026-11-28):** both oracles agree on 2,038 float cases on Windows 11 and on Linux x86-64
(WSL 2): the four arithmetic operations on 14 by 14 values per width (zeros, subnormals, the largest finite values,
infinities, NaN, seeded random values), every compare predicate, both conversions between the widths, integer to float
from three widths, and float to integer with 104 `float-conversion` traps (`../../benchmarks/oracle_floats_evidence.json`).
test_xax_general_language's float checks now take their values from `oracle_execute`, which passes floats as their bits.
Slice 4 is complete as `docs/proposals/native-oracle.md` §4 defines it.

**AArch64 register lowering (EXECUTED, 2026-12-12):** both oracles agree on the 288 cases (48 programs, 6 argument
pairs each) of `test_xax_aarch64_regalloc_differential` on Windows 11 and on Linux x86-64 (WSL 2)
(`../../benchmarks/oracle_aarch64_regalloc_evidence.json`). That test's expected values now come from
`oracle_execute`, and `tests/test_native_oracle.py` keeps checking the agreement. The test itself still needs the NDK,
`qemu-aarch64` and a bionic root, so it was NOT RUN here.

**RISC-V 64 lowering (EXECUTED, 2026-12-16):** both oracles agree on the 386 cases (48 programs) of
`test_xax_riscv64`'s `corpus()` on Windows 11 and on Linux x86-64 (WSL 2) (`../../benchmarks/oracle_riscv64_evidence.json`).
That test's expected values now come from the native oracle where it runs, and `tests/test_native_oracle.py` keeps
checking the agreement. The test ran under the unicorn RV64 emulator on both hosts (EXECUTED; emulator, not hardware).

**BLAKE3 compression (EXECUTED, 2026-12-16):** both oracles agree on the 65 cases of `test_xax_native_blake3`'s
`corpus()` on Windows 11 and on Linux x86-64 (WSL 2) (`../../benchmarks/oracle_blake3_evidence.json`). Since an
aggregate entry result is outside the command line, the cases run through `words_program()`, an entry that calls the
committed `compress` and returns its 16 words. That test's expected values now come from the native oracle where it
runs, checked against the `blake3` package's `_compress_python`; `tests/test_native_oracle.py` keeps checking the
agreement.

**Standard library, checked arithmetic (EXECUTED, 2026-12-16):** both oracles agree on the 4,356 cases (9 functions of
`checked_package()`, every pair of 22 values) on Windows 11 and on Linux x86-64 (WSL 2)
(`../../benchmarks/oracle_stdlib_checked_evidence.json`). `test_xax_stdlib`'s model check now takes its values from the
native oracle where it runs, and `tests/test_native_oracle.py` keeps checking the agreement. The library's other
packages are checked by building and running Linux executables, not through either oracle.

**Float authoring (EXECUTED, 2026-12-16):** both oracles agree on the batch-authored float function of
`test_native_float_authoring` over its 62 `INPUTS`, 5 of which trap with `float-conversion`, on Linux x86-64 (WSL 2) and,
with the store that test made, on Windows 11 (`../../benchmarks/oracle_float_authoring_evidence.json`). The test's
expected value now comes from the native oracle, and it checks the agreement itself, on Linux x86-64 only, since it
needs the Linux seed's `xaxc edit`.

**Local protocol (EXECUTED, 2026-12-16):** both oracles agree on the 96 cases (3 functions made by local-protocol
commits or `construct_program`, 32 arguments each) of `test_xax_local_protocol` on Windows 11 and on Linux x86-64 (WSL 2)
(`../../benchmarks/oracle_local_protocol_evidence.json`). Its expected values now come from the native oracle where it
runs, and its `assert_executes` keeps checking the agreement. With this area, WP4's list of next areas is done.

**Optimizer (EXECUTED, 2026-12-16):** both oracles agree on all 38 calls of `test_xax_optimizer`, on the functions
before and after `optimize_function`, on Windows 11 and on Linux x86-64 (WSL 2)
(`../../benchmarks/oracle_optimizer_evidence.json`). That test's `execute` now checks the agreement on every call and
returns the native oracle's results where it runs.

**Workspace transactions (EXECUTED, 2026-12-16):** both oracles agree on all 84 calls of `test_xax_workspace`, on the
functions its transactions make, on Windows 11 and on Linux x86-64 (WSL 2)
(`../../benchmarks/oracle_workspace_evidence.json`). That test's `execute` now checks the agreement on every call and
returns the native oracle's results where it runs.

**Compiler tests (EXECUTED, 2026-12-16):** both oracles agree on the 16 calls of `test_xax_compiler` that its
`oracle()` makes (stack memory, pointer data across calls, bounded access sequences, wide results, a generated
function, recursion-group members), on Windows 11 and on Linux x86-64 (WSL 2)
(`../../benchmarks/oracle_compiler_evidence.json`). Its other 9 `execute` calls stay on the Python executor: the native
oracle declines the atomic operations (`decline 21`), and resource-token arguments, a fuel limit and an exception type
are outside its command line.

**Remaining direct calls (EXECUTED, 2026-12-16):** `tests/test_native_oracle.py`'s `agreed_execute` checks that both
oracles agree on a call and returns the native oracle's results. Five more test files use it at the call sites the
native oracle covers: 785 calls agree on Windows 11 and on Linux x86-64 (WSL 2), 770 of them from the AArch64 Linux
register-lowering differential (`../../benchmarks/oracle_remaining_direct_calls_evidence.json`). Not covered, so left
on the Python executor: the atomic operations, `function.address` and `pointer.cast` (the native oracle declines them),
float or object arguments that are not in that file's form, and traps checked by their exception type.

**Slice 5, atomics and pointer casts (EXECUTED, 2026-12-17):** `slice5-atomics.batch` adds `atomic.load`, `atomic.store`,
`atomic.rmw` (exchange and wrapping add), `atomic.cmpxchg`, `atomic.fence` and `pointer.cast`. `@op6` reads the node
as the memory operations do and also keeps each operand's mask, so a store writes only its value's bytes. An atomic
access is the plain access of its width on stack memory, since one thread runs; the orders, scope and alignment
attributes are read and not checked, as in `execute`. A fence passes its effect on, and a cast returns its operand
unchanged without reading memory, so a cast of a pointer the oracle does not own (an external pointer parameter)
works. Both oracles agree on 112 atomic cases (4 widths, 4 operation sequences, 7 argument pairs) and on the 7
atomic and cast calls that `test_xax_compiler`, `test_oi11_atomic_policy` and `test_xax_general_language` now make
through `agreed_execute` (`../../benchmarks/oracle_atomics_evidence.json`). `test_xax_optimizer`, `test_xax_workspace`
and `test_xax_compiler` use `agreed_execute` instead of their own copies of it. Still declined: `function.address`
and `call.indirect` (`decline 41`), because an indirect call needs the interpreter's frame-push path, not an operation
handler (slice 6 adds them); `pointer.address`, `pointer.rebase` and heap views as before.

**Slice 6, function addresses and indirect calls (EXECUTED, 2026-12-17):** two batches, because one batch with two
`replace` lines leaves the first replacement's rebuilt ancestors unreachable (`ID-ROOTED-STORE`).
`slice6-snode.batch` lets `@snode` lay out operations 41 and 43 and skip their entity. `slice6-indirect.batch`
replaces the frame loop with `@run`, which sends `call.indirect` to `@callp` (the call push, now for operations 4, 5
and 43) and the rest to `@opx`, which sends `function.address` to `@op7`.

- A function address is the store-view address of the callee's CID in the graph's entity table, plus 2^62. Stack
  pointers stay below 2^52, so the tag tells the two apart.
- `call.indirect` reads operand 0, declines (`decline 43`) a value without the tag, then gathers the other operands
  and pushes the callee's frame as `call.direct` does. A callee that is not a function declines as before.

Both oracles agree on 28 cases: a callee chosen by a branch, a pointer passed to a helper that calls it, and a trap
in the callee, at 32 and 64 bits. `test_xax_general_language`'s indirect call now goes through `agreed_execute`
(`../../benchmarks/oracle_indirect_calls_evidence.json`). Still declined: `call.foreign`, `pointer.address`,
`pointer.rebase` and heap views.

**Slice 7, checked and saturating operations and signed division (EXECUTED, 2026-12-23, Linux x86-64):** operations
79-95 of ADR-498 (`add`, `sub` and `mul` `.checked.u/s`, `.sat.u/s` and `.wrap.intended`, `sdiv`, `srem`).
`slice7-checked.batch` adds `@ckv` (the result) and `@ckc` (0, 1 for a zero divisor, 2 for overflow) over the masked
operands and lets the binary-operation path add them; `slice7-kind.batch` turns code 2 into its own trap kind (100),
`slice7-known.batch` lets the node classifier know the numbers and `slice7-trap.batch` prints `trap 03`. The text of
`@ckv` and `@ckc` is straight-line code that a scratch script (not committed) wrote out; it is not copied from the
compiler. `slice7-kind.batch` through `slice7-trap.batch` are separate batches because one batch takes one `replace`
here (see slice 6).

- 27,319 cases agree with the operations' mathematical definition: all 17 operations at widths 1, 2, 7, 8, 16, 32, 33,
  63 and 64, every pair of edge values (0, 1, 2, 3, -1, -2, MIN, MIN+1, MAX, MAX-1, two half-width values and three
  seeded random ones).
- 5,625 cases at 64 bits agree with `xax.int.checked`, run by this oracle too: the four `*_overflows_*` predicates for
  add and sub and `mul_overflows_u64` are true exactly where the checked operation traps `03`, and the four saturating
  functions return the saturating operation's result (25 values, every pair). The library has no signed multiply,
  division or wrapping function to compare.

The differential harness is scratch code and is not committed, so no automated test repeats these two runs.
`tests/test_native_oracle.py` with the Windows generator's tests: 24 passed, 11,394 subtests (Windows x86-64 NOT RUN).

**Slice 8, check mode (EXECUTED, 2026-12-24):** `slice8-check.batch` adds the `@chk_*` functions and one branch in
`@main`: argument 1 equal to `check` selects it, and any other word runs as before. The check's state is in the store
view, which no interpreted program writes; before each call it resets the fuel, the status, the frame stack and the
aggregate arena. A scratch script (not committed) numbered the nodes and block parameters of the batch; the logic was
written by hand and copies nothing from the compiler. Results, Windows 11 and Linux x86-64 (WSL 2), are in
[the fixtures](../../tests/fixtures/obligations/README.md).

**Slice 9, limits (EXECUTED, 2026-12-24):** `slice9-limits.batch` (`@evals`, `@tstore`, `@prints`, `@mem`) and then
`slice9-exit.batch` (`@run`, `@chk_eval`, `@main`) enforce the [limits](#limits). Before them the oracle did not check
the 512-value bound (values past it reach its control slots from the 869th), wrote a trap payload of any length into its
64 KiB output buffer, let a `stack.alloc` extent near 2^64 wrap past the frame bound, and cut a longer store short
without saying so. A call or return over 512 values now stops before another node runs and declines. Two batches,
because `xaxc edit` given all seven replacements at once produced a store with a missing object, which `xaxc verify`
rejected (`ID-REFERENCE-RESOLVED`). `run.sh` of [the fixtures](../../tests/fixtures/obligations/README.md) checks each
limit on Windows 11 and Linux x86-64 (WSL 2). The store bound was run by hand on Windows 11: a store padded to
268,434,430 bytes is read, and one of 268,434,431 bytes exits 3 in `run` and in `check`.

**Slice 10, the polynomial class (EXECUTED, 2026-12-25):** `slice10-poly.batch` adds `@poly_deg` (the degree walk) and
`@chk_plan` (the radix of every parameter) and changes `@chk_prove` to take one radix per parameter instead of one bit
width. `slice10-domain.batch` then stops `@chk_subj` from declining over 16 parameter bits. A scratch script (not
committed) numbered the nodes and block parameters of the first batch; the logic was written by hand and copies nothing
from the compiler. Results, Windows 11 and Linux x86-64 (WSL 2), are in
[the fixtures](../../tests/fixtures/obligations/README.md).
