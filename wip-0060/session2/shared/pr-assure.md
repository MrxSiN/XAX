Adds the test programs and written contracts for three safety issues: protocols expressed as resource states, what happens to resources on failure, and a rejected example for every guarantee of the verifier. No compiler change.

Part of #458, #459 and #348; all three stay open. Merge after #481, whose commits this branch includes.

## Changes
- #458, ADR-508: ten protocol programs, two accepted and eight rejected (wrong order, skipped state, dropped, duplicated, look-alike type, callback address, wrong state at a foreign call).
- #459, ADR-509: what a trap, a status path, foreign unwinding and thread-local storage do, in the specification and the trust boundary document, with five programs.
- #348, ADR-511: 56 rejection fixtures, so every guarantee in the threat model has at least one, and a table from guarantee to rule to fixture.

## Details
- EXECUTED (Linux x86-64, release 0059 seed): `test_xax_selfhost_verify_exact` and `test_status_docs`: 16 passed, 1 skipped. All 105 rejection fixtures give the same record in the native and the reference verifier.
- The accepted programs exit 42 under Wine, which is not Windows evidence. Windows: NOT RUN. Full test suite: NOT RUN.
- Machine-checked proofs (#348) need the owner's choice of a proof tool. The release gate on open soundness gaps is a written procedure; no tool enforces it yet.
