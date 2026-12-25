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
