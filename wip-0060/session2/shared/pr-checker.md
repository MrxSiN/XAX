The independent checker (a second program that re-checks compiler stores) now reads constants and packages and checks that every value is defined before it is used on every path. A new decision record states exactly what it checks and what it does not.

Part of #354. The issue stays open: this mode still covers 2 of the 297 committed stores, and not the current compiler.

## Changes
- `oi27_independent_checker.go`: constant and package objects, real block dominance for operands, conditions, edge arguments and returns, and strict number and record decoding.
- 22 committed fixtures (7 accepted, 15 rejected) and one test method that runs them.
- ADR-502 with the exact claim; the bootstrap README and the OI-27 report point to it.

## Details
- EXECUTED (Linux x86-64, release 0059 seed): `test_oi27_bootstrap_diversity`, `test_status_docs`, `test_python_authority_inventory` and `test_audit_remediation`: 30 passed, 1 skipped.
- EXECUTED: 32,951 generated or mutated stores compared with `xaxc verify`; the checker accepted none that `xaxc verify` did not accept.
- Known discrepancy: `docs/02_SEMANTIC_GRAPH.md` §7.2 says the entry block has no predecessor, but `xaxc verify` accepts one. The checker follows `xaxc verify`.
- NOT RUN: the full test suite.
