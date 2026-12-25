# Release 0062 fixtures

## `stack-lifetime-paths`: verifier hardening

The verifier requires that every path through a function ends the lifetime of each stack allocation that the path made.
Two program stores (not ledger transactions) hold the rule. Both allocate twice and branch.

| Store | Verdict of the native `verify` |
|---|---|
| `stack-lifetime-paths-ok.xax` | accepted: both paths end both allocations |
| `stack-lifetime-paths.xax` | rejected with rule `MEMORY-LIFETIME-EXPLICIT-END` |

The verdicts are the native compiler's; `compiler/tests/test_native_0062_verdicts.py` checks them. The ledger entry is
`0062-verifier-hardening`.

## `call-pass-through`: a record instead of a bare decline (issue #519)

`call-pass-through.xax` is the store of issue #519: a call passes a stack pointer and its memory effect without the
storage region. `verify`, `resolve` and `edit` with an empty input exited with status 2 and wrote nothing. With the ledger
entry `0062-call-pass-through-record` they exit with status 1 and write `XAX.MEMORY.CALL_CONTRACT`, rule
`MEMORY-CALL-PASS-THROUGH`, with the interfaces that the rule allows and the one that the call has.

## JVM library methods (ADR-528)

The ledger entry `0062-jvm-library-methods` makes the generated methods of every JVM library class private.

## Evidence

EXECUTED 2026-12-25 in WSL 2 (Ubuntu 24.04) with C1, the compiler that the pinned 0061 seed builds from the driver with
both entries (25,442,394 bytes).

- `verify` of C1 accepts the driver and gives the verdicts above.
- NOT RUN with these entries alone: C2, the full suite. The release runs both on its candidate seed.
- `call-pass-through.xax`: the record of C1 (the pinned 0061 seed's build of the driver with this entry and the next ones
  of the release) equals the Python reference's diagnostic in every field, for all three commands. The issue's second
  program keeps its record, `MEMORY-PROVENANCE-PROVEN`.

## `termination`: a program declares that every function of it ends (ADR-536, issue #456)

The programs are built by `compiler/tests/test_native_termination.py` from a tooling-only description of each function;
no store is committed. Its cases are:

| Group | Cases | Verdict |
|---|---|---|
| Accepted loops | counting up and down, constant and larger steps, `<=` a constant, `!=`, signed, `add.wrap` of -1, test below the header, test at the bottom, two back edges, a joined condition, nested loops, a limit computed before the loop | accepted; each ends and runs natively |
| Wrap-around and limits | step zero; step 2 or 3 that can pass the limit; `<=` the largest value or a parameter; countdown by 2 to zero; `>=` zero; `==`; `!=` with step 2; a limit that moves or follows the counter; a limit computed from constants that wraps in the counter's width | `TERMINATION-NOT-PROVED-LOOP` |
| Loop shape | wrong direction; counter unchanged on one path; a path around the test; no exit; an inner loop that resets the outer counter or never ends | `TERMINATION-NOT-PROVED-LOOP` |
| Graph shape | a cycle with two entries | `TERMINATION-NOT-PROVED-IRREDUCIBLE` |
| Size | 4,096 and 4,097 blocks | accepted; `TERMINATION-NOT-PROVED-CAPACITY` |
| Calls (the `stack-base-*` stores of release 0060 and a mutual recursion group) | direct calls and `function.address` accept; indirect calls and recursion reject | `TERMINATION-NOT-PROVED-INDIRECT-CALL`, `-RECURSION` |
| Carrier | v2, v10 and another `xax-terminates` identity reject; `xax-terminate` is not the carrier | `TERMINATION-CARRIER` |
| Random | loops with perturbed tests, steps and limits, and random graphs, at width 4 | every accepted function ends on all 256 inputs |

The same file checks that `build` refuses a compile-time (`meta.*`) operation and that no target package lists one
(ADR-500 amendment 1, issue #460).

### Evidence

EXECUTED 2026-12-25, Linux x86-64 (WSL 2, Ubuntu 24.04). The compiler is the pinned 0061 seed's build of the driver with
the batch (25,500,682 bytes, SHA-256 `1ee658ee6b306ff0…`); the batch replaces `bsc_store`, `parse_graph` and `bsc_unit`.

- The compiler builds the same resolved request and the same bytes again (C1 = C2). It and the seed `verify` the changed
  driver.
- `test_native_termination.py`: 12 tests pass with the compiler. The random test also passes with 20,000 programs of each
  kind.
- 466 repository stores of up to 2 MB give the same `verify`, `resolve` and `build` results with the seed and with the
  compiler (300 verify, 49 build).
- Iteration bounds: a scratch variant of the compiler (not committed) wrote each loop header's bound into a record. Over
  2,424 random and named programs with 464 loops and 105,727 loop entries, no entry took its back edges more often than
  the bound, and 333 loops reached it.

The termination cases need the compiler with the batch; the pinned seed accepts the carrier's programs until a release
rotation includes it.
