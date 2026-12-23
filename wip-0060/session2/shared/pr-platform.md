This adds small, tested building blocks for four safety topics: what a program declares it can reach, constant-time byte handling, a two-process channel, and a thermal gate. It also writes down the design of the compiler rules that are still missing.

Part of #457, #351 and #462. All three stay open.

## Changes
- **What a build reaches (#457, ADR-507):** the closure record is now `xax-closure-v2` and lists the effect domains that each import and indirect call declares. It reports only; it enforces nothing.
- **Constant-time bytes (#351, ADR-505):** new library `xax.crypto.ct` with `equal`, `select`, `cmov` and `cswap`.
- **Safety-scope pieces (#462, ADR-513):** GPU kernel fixtures (one accepted, two rejected at build), the library `xax.ipc.request_reply` for one request and one reply between two processes, and the library `xax.platform.thermal`, which checks a platform report before each unit of work.
- **Tests:** five new test files. They are Python because they run in the repository's existing pytest harness; all program logic is XAX.

## Details
- EXECUTED (Linux x86-64, release 0059 seed): the five new test files, `test_status_docs` and `test_python_authority_inventory`: 27 passed, 2 skipped (no cooling device on this host; the Windows seed).
- EXECUTED: the constant-time functions leave identical instruction and data address traces for different secrets on x86-64. On AArch64, under qemu, only the instruction addresses were traced. This holds for the checked builds only.
- EXECUTED: the closure tool met 2,000 changed foreign declarations; one made it stop with a bounds trap and no output. Its README says so.
- NOT RUN: Windows, a physical GPU, `spirv-val`, a real thermal report, timing on hardware, and the full test suite.
- Left for later: verifier rules for capability values (#457); the `secret` type, `declassify` and a constant-time build profile (#351); a GPU launch library with a device run, one shared protocol declaration for both ends of a channel, and the actuator package (#462). No row of `docs/SAFETY_SCOPE.md` changes state.
- No driver, ledger or seed change.
