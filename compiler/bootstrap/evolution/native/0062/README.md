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

## JVM library methods (ADR-528)

The ledger entry `0062-jvm-library-methods` makes the generated methods of every JVM library class private.

## Evidence

EXECUTED 2026-12-25 in WSL 2 (Ubuntu 24.04) with C1, the compiler that the pinned 0061 seed builds from the driver with
both entries (25,442,394 bytes).

- `verify` of C1 accepts the driver and gives the verdicts above.
- NOT RUN with these entries alone: C2, the full suite. The release runs both on its candidate seed.
