The compiler now needs about 103 MiB less memory to build a large program. The buffer in which it assembles an ELF or PE file held one byte in each 64-bit word; it now holds eight, and the output files do not change.

Closes #333. Closes #338.

## Changes
- Compiler driver (ledger `0060-packed-container`): the container buffer holds eight bytes to a word, little-endian. All 407 accesses change in place; the byte addresses the writers compute stay the same.
- ADR-496 records the packing. ADR-497 records why the remaining compiler tables stay as they are, based on a page profile of `build`, and why no counters are added inside the compiler.
- `XAX_BENCHMARKS.md` §15.48: the measurement, declared and pushed before it ran, with every sample.

## Details
- MEASURED (5 rounds, one cloud VM): peak resident memory of `build` 2,989,232 KiB before, 2,884,208 KiB after. `edit`, `verify` and `resolve` change by at most 1,024 KiB. The machine was shared during the run, so the times support no claim.
- EXECUTED (Linux x86-64): the changed driver passes `edit`, `verify` and `resolve`; it builds itself to a fixed point (C1 = C2, 24,448,618 bytes, +0.9%).
- EXECUTED: the release 0059 seed and the new compiler agree on 284 repository stores (146 built, 225 verified, 0 different), and the new compiler builds the release 0059 driver for Windows to the committed Windows seed's bytes.
- The seeds are not rotated here; the release does that once.
- EXECUTED: `test_status_docs` and `test_python_authority_inventory` pass. `test_request_tool`: 3 pass, 1 fails. The failing one, `test_the_windows_request_is_the_recorded_one`, compares the current driver's Windows request with the one recorded for release 0059, so it fails after any driver change until the release rotation records the new one.
- NOT RUN: the full test suite, and a run on a Windows machine.
