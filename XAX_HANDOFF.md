# XAX Compiler Handoff

**Start here.** The last `## ` section of this file is the current handoff: what landed, what runs, what is open and
the next step. Every earlier section is a dated historical record (AGENTS.md); a later section supersedes it. List the
sections with `grep -n '^## ' XAX_HANDOFF.md` and read only the last one, plus older ones it names. Open design
questions are in `XAX_OPEN_ISSUES.md`; current levels are the generated blocks below.

A "Next", "Remaining" or "Queued" item in an earlier section records what was planned then. It is not an active task: only the
last section's next steps apply now, and only after checking them against `git log` and the open issues.

## Contents

Topic sections are listed first, then every dated section in file order (oldest first). The list can lag a newly
appended section: the last `## ` heading of the file is the current handoff, whatever this list ends with.

- [Invariants that must not drift](#invariants-that-must-not-drift)
- [Current repository state](#current-repository-state)
- [Milestones M0-M14 (historical status)](#milestones-m0-m14-historical-status) (5 entries)
- [Self-hosting steps (S0-S15)](#self-hosting-steps-s0-s15) (110 entries)
- [JVM](#jvm) (5 entries)
- [Android](#android) (11 entries)
- [Windows](#windows) (3 entries)
- [Replacement levels and performance](#replacement-levels-and-performance) (16 entries)
- [Other targets](#other-targets) (2 entries)
- [Compiler engineering](#compiler-engineering) (9 entries)
- [Open issues](#open-issues) (1 entries)
- [Documentation and process](#documentation-and-process) (2 entries)

Dated sections (historical records; a later section supersedes an earlier one):

- [N0 native-evolution bootstrap — 2026-11-05 (ADR-367, ADR-368)](#n0-native-evolution-bootstrap--2026-11-05-adr-367-adr-368)
- [N0 native-evolution bootstrap: N0.3 landed — 2026-11-05 (ADR-370, ADR-371)](#n0-native-evolution-bootstrap-n03-landed--2026-11-05-adr-370-adr-371)
- [N0 complete: native evolution — 2026-11-05 (ADR-372)](#n0-complete-native-evolution--2026-11-05-adr-372)
- [After N0: R1, the object form, and BBC's state — 2026-11-05 (ADR-373..375)](#after-n0-r1-the-object-form-and-bbcs-state--2026-11-05-adr-373375)
- [BBC on the native compiler: where it stands — 2026-11-06 (ADR-376)](#bbc-on-the-native-compiler-where-it-stands--2026-11-06-adr-376)
- [BBC's PE decline found and fixed: frame-path heap views — 2026-11-06 (ADR-377)](#bbcs-pe-decline-found-and-fixed-frame-path-heap-views--2026-11-06-adr-377)
- [Ledger 0015 and the self-hosting record — 2026-11-06 (ADR-378)](#ledger-0015-and-the-self-hosting-record--2026-11-06-adr-378)
- [The production driver on Windows, natively — 2026-11-06](#the-production-driver-on-windows-natively--2026-11-06)
- [BBC's driver on the production driver: ledgers 0016, 0017 — 2026-11-06 (ADR-379, ADR-380)](#bbcs-driver-on-the-production-driver-ledgers-0016-0017--2026-11-06-adr-379-adr-380)
- [The image buffer packed: ledger 0018 — 2026-11-07 (ADR-381)](#the-image-buffer-packed-ledger-0018--2026-11-07-adr-381)
- [BBC's `bbc.exe` built natively; C0 is the seed: ledger 0019 — 2026-11-07 (ADR-382, ADR-383)](#bbcs-bbcexe-built-natively-c0-is-the-seed-ledger-0019--2026-11-07-adr-382-adr-383)
- [Deep nesting on AArch64, the old-vs-new benchmark and hanoi -O0's limits: ledger 0020 — 2026-11-07 (ADR-384)](#deep-nesting-on-aarch64-the-old-vs-new-benchmark-and-hanoi--o0s-limits-ledger-0020--2026-11-07-adr-384)
- [Ledger 0022: constant folding and hoisted registers on x86-64 (2026-11-08)](#ledger-0022-constant-folding-and-hoisted-registers-on-x86-64-2026-11-08)
- [BBC's importer bounds branch, the capacity word (ledger 0023) and the plan completed — 2026-11-08](#bbcs-importer-bounds-branch-the-capacity-word-ledger-0023-and-the-plan-completed--2026-11-08)
- [Independent audit: x86-64 signed compares below 32 bits (2026-11-11)](#independent-audit-x86-64-signed-compares-below-32-bits-2026-11-11)
- [Android R4 re-measured, ledger 0025 and the Windows stack probe — 2026-11-11 (ADR-394)](#android-r4-re-measured-ledger-0025-and-the-windows-stack-probe--2026-11-11-adr-394)
- [OI-56 fixed in the stores: PE images commit their stack reserve (ledger 0026) — 2026-11-12 (ADR-396)](#oi-56-fixed-in-the-stores-pe-images-commit-their-stack-reserve-ledger-0026--2026-11-12-adr-396)
- [The Windows seed is the production compiler and builds itself on Windows 11 — 2026-11-12 (ADR-397)](#the-windows-seed-is-the-production-compiler-and-builds-itself-on-windows-11--2026-11-12-adr-397)
- [Windows row at R3: the compiler is the practical application — 2026-11-12](#windows-row-at-r3-the-compiler-is-the-practical-application--2026-11-12)
- [Seed rotated after ledgers 0024 and 0025; OI-55 closed on Linux — 2026-11-12 (ADR-393)](#seed-rotated-after-ledgers-0024-and-0025-oi-55-closed-on-linux--2026-11-12-adr-393)
- [Windows R4 measured and withheld: chains is at parity with rustc — 2026-11-12](#windows-r4-measured-and-withheld-chains-is-at-parity-with-rustc--2026-11-12)
- [Linux seed rotated to ledger 0026 — 2026-11-12](#linux-seed-rotated-to-ledger-0026--2026-11-12)
- [Windows chains: improved batch, a faster C arm, R4 still withheld — 2026-11-12](#windows-chains-improved-batch-a-faster-c-arm-r4-still-withheld--2026-11-12)
- [Windows maintenance cycle recorded on xbench (R5 evidence; R6 not yet) — 2026-11-12](#windows-maintenance-cycle-recorded-on-xbench-r5-evidence-r6-not-yet--2026-11-12)
- [Ledger 0027 (loop-slot rule) tried and dropped; OI-59 found — 2026-11-13](#ledger-0027-loop-slot-rule-tried-and-dropped-oi-59-found--2026-11-13)
- [OI-59 diagnosed: edge copies overwrite shared edge spill slots; reference fixed — 2026-11-13](#oi-59-diagnosed-edge-copies-overwrite-shared-edge-spill-slots-reference-fixed--2026-11-13)
- [Windows evolution ledger paths coexist — 2026-11-13](#windows-evolution-ledger-paths-coexist--2026-11-13)
- [Ledger 0027 (edge-copy staging), both seeds, four rows at R3 — 2026-11-13](#ledger-0027-edge-copy-staging-both-seeds-four-rows-at-r3--2026-11-13)
- [Native resolved-snapshot mutation handoff — 2026-11-13](#native-resolved-snapshot-mutation-handoff--2026-11-13)
- [Build/rotation campaign, steps 2–4 — 2026-11-15](#buildrotation-campaign-steps-24--2026-11-15)
- [Build/rotation campaign: step 5 started (request tool) — 2026-11-15](#buildrotation-campaign-step-5-started-request-tool--2026-11-15)
- [Build/rotation campaign: step 5 done (Windows generator) — 2026-11-15](#buildrotation-campaign-step-5-done-windows-generator--2026-11-15)
- [Build/rotation campaign: step 6 done (derived request) — 2026-11-15](#buildrotation-campaign-step-6-done-derived-request--2026-11-15)
- [Build/rotation campaign: step 7 started (C-x86) — 2026-11-16](#buildrotation-campaign-step-7-started-c-x86--2026-11-16)
- [Build/rotation campaign: release 0033 done — 2026-11-16](#buildrotation-campaign-release-0033-done--2026-11-16)
- [Build/rotation campaign: after release 0033 — 2026-11-16](#buildrotation-campaign-after-release-0033--2026-11-16)
- [Build/rotation campaign: phase 3 done (evidence V2) — 2026-11-16](#buildrotation-campaign-phase-3-done-evidence-v2--2026-11-16)
- [Build/rotation campaign: phase 6 done (RELEASES, POLICY, rotate.sh) — 2026-11-16](#buildrotation-campaign-phase-6-done-releases-policy-rotatesh--2026-11-16)
- [Native oracle: design and slice 1 done — 2026-11-16](#native-oracle-design-and-slice-1-done--2026-11-16)
- [Native oracle: slice 1 widened, slice 2 done — 2026-11-16](#native-oracle-slice-1-widened-slice-2-done--2026-11-16)
- [Release 0036 started: #49 part 1, the verifier — 2026-11-16](#release-0036-started-49-part-1-the-verifier--2026-11-16)
- [#49 part 2: anchors in the JVM program's F38 — 2026-11-16](#49-part-2-anchors-in-the-jvm-programs-f38--2026-11-16)
- [#49 parts 2+3: the JVM program's call path mapped, the change set designed — 2026-11-16](#49-parts-23-the-jvm-programs-call-path-mapped-the-change-set-designed--2026-11-16)
- [#49 parts 2+3 done: the JVM program lowers catching calls — 2026-11-16](#49-parts-23-done-the-jvm-program-lowers-catching-calls--2026-11-16)
- [#49 part 6, issues #95 and #96, release 0036 done — 2026-11-18](#49-part-6-issues-95-and-96-release-0036-done--2026-11-18)
- [ADR-410 pin retirement, OI-61 and #55 on release 0037 — 2026-11-18](#adr-410-pin-retirement-oi-61-and-55-on-release-0037--2026-11-18)
- [#55 at 1,048,576 and the #48 design — 2026-11-18](#55-at-1048576-and-the-48-design--2026-11-18)
- [ADR-411 (#48) mapped in the native programs — 2026-11-18](#adr-411-48-mapped-in-the-native-programs--2026-11-18)
- [ADR-411 implementation: the entry-word question — 2026-11-18](#adr-411-implementation-the-entry-word-question--2026-11-18)
- [#48 libxposed lifecycle entries on release 0037 — 2026-11-18](#48-libxposed-lifecycle-entries-on-release-0037--2026-11-18)
- [Native oracle slice 3 done; C-cap moved to the next release — 2026-11-18](#native-oracle-slice-3-done-c-cap-moved-to-the-next-release--2026-11-18)
- [Release 0037 rotated — 2026-11-19](#release-0037-rotated--2026-11-19)
- [Release 0037 on `main`; #55 closed; C-cap designed — 2026-11-19](#release-0037-on-main-55-closed-c-cap-designed--2026-11-19)
- [C-cap: OI-52 R2 on `release/0038`, sub-batches a–c — 2026-11-19](#c-cap-oi-52-r2-on-release0038-sub-batches-ac--2026-11-19)
- [Release 0038 on `main`: 64-bit checked offsets — 2026-11-19](#release-0038-on-main-64-bit-checked-offsets--2026-11-19)
- [OI-52 R2 on an Android device — 2026-11-19](#oi-52-r2-on-an-android-device--2026-11-19)
- [Release 0039 on `main`: OI-54 step 1 — 2026-11-20](#release-0039-on-main-oi-54-step-1--2026-11-20)
- [Release 0040 on `main`: consumer issues #136, #137, #133 — 2026-11-21](#release-0040-on-main-consumer-issues-136-137-133--2026-11-21)
- [Release 0041 on `main`: `versionName` and uppercase CID digits — 2026-11-23](#release-0041-on-main-versionname-and-uppercase-cid-digits--2026-11-23)
- [Release 0042 on `main`: carrier replace by CID, Wasm offset check, container sizing — 2026-11-24](#release-0042-on-main-carrier-replace-by-cid-wasm-offset-check-container-sizing--2026-11-24)
- [Release 0043 open on `release/0043`: one driver sub-batch in — 2026-11-25](#release-0043-open-on-release0043-one-driver-sub-batch-in--2026-11-25)
- [Release 0043 on `main`; release 0044 needs an owner decision — 2026-11-26](#release-0043-on-main-release-0044-needs-an-owner-decision--2026-11-26)
- [Release 0044 open: 8 GiB workspace, offsets and clamps in; arena move waits — 2026-11-26](#release-0044-open-8-gib-workspace-offsets-and-clamps-in-arena-move-waits--2026-11-26)
- [Release 0044 on `main`; Android items; the arena move narrowed — 2026-11-27](#release-0044-on-main-android-items-the-arena-move-narrowed--2026-11-27)
- [Release 0045 open: x86-64 arena above 2 GiB (hanoi -O0 builds), Android leaf inlining; rotation running — 2026-11-28](#release-0045-open-x86-64-arena-above-2-gib-hanoi--o0-builds-android-leaf-inlining-rotation-running--2026-11-28)
- [Release process speed and size: measurements, cleanup, ADR-433 — 2026-11-28](#release-process-speed-and-size-measurements-cleanup-adr-433--2026-11-28)
- [Release 0045 on `main`; BBC pinned; WSL memory and disk settings applied — 2026-11-28](#release-0045-on-main-bbc-pinned-wsl-memory-and-disk-settings-applied--2026-11-28)
- [Release 0060 paused: five pull requests merged, six work branches open — 2026-12-23](#release-0060-paused-five-pull-requests-merged-six-work-branches-open--2026-12-23)
- [Release 0060 paused again: memory change and three assurance pull requests merged — 2026-12-23](#release-0060-paused-again-memory-change-and-three-assurance-pull-requests-merged--2026-12-23)

## Invariants that must not drift

- Meaning is source: canonical XAX is the typed semantic graph/store, never diagnostic text, Python constructors, packet dumps, JSON, or CLI syntax.
- Bootstrap labels B0–B6 are evidence claims. Capability presence, plans, or host-language simulation do not satisfy them.
- B5/B6 claims are target-scoped. The M14 `xax-semantic-image-v1` result does not silently close the legacy native, WebAssembly, or accelerator backends.
- B levels come only from `xax_selfhost.bootstrap_status` (generated blocks below); S-step self-compilation is a component fixed point, never B1–B4 (ADR-177).
- Committed self-hosting stores are frozen and are their evolution ledger's chain ends (`tests/test_store_regeneration.py`, ADR-361); the M14 Python bootstrap is retired (ADR-362) and the native seed is the bootstrap seed; evidence that claims XAX-hosted execution runs with `XAX_REQUIRE_NATIVE=1`.
- No hidden allocation, synchronization, syscall, initialization, exception edge, ownership transfer, device runtime, or target runtime assistance.
- Tests/benchmarks count only when actually executed. Host-unavailable cases remain unavailable, not passed.

## Current repository state

<!-- xax-status:levels -->Replacement levels (generated from `XAX_REPLACEMENT_MATRIX.json`): R6: jvm, linux-aarch64; R5: linux-x86_64; R4: android-arm64, windows-x86_64-pe; R3: aarch64-baremetal, browser-web, gpu-spirv-cuda-metal-dxil, wasm32-wasi; R1: riscv64; no level yet: bsd-unix, dotnet-clr, macos-ios-apple, rtos-embedded-mcu.<!-- /xax-status:levels -->

<!-- xax-status:bootstrap -->Bootstrap status (derived by `xax_selfhost_seed.bootstrap_status` from `compiler/bootstrap/evidence/records/0061.record`): whole production compiler: B0, B1, B2, B3, B4, B5, B6 established (release 0061's V2 record, by `xax_evidence levels`); S-step component fixed points are not B milestones (`XAX_SPEC.md` §16.5). Bootstrap seed: native-elf `compiler/bootstrap/seed/xaxc-linux-x86_64`, 25,438,986 bytes, requires Python: no.<!-- /xax-status:bootstrap -->

Sections below are dated; a later section supersedes an earlier figure. The current full-suite result is in the latest release section of this file that reports one.

M1–M14 are complete for their explicitly declared prototype scopes. M14 adds function/graph introspection; generic semantic-object and byte META values; verifier-gated program materialization; canonical-store emission; semantic verification; recursive semantic-image compilation; and an immutable seed boundary.


OI-02 now has four measured objectization arms in `compiler/benchmarks/bench_oi02_granularity.py`: function, module, `call_indirect`, and block. The block arm splits multi-block graphs into a skeleton plus content-addressed block units and requires byte-identical canonical graph/function reassembly before verification/execution. It shows modest rewrite-byte reuse on shallow four-block edits, but higher store/query overhead and no protection from direct-call caller-CID cascades; `call_indirect` remains the strongest locality result. OI-02 is still open and the canonical format is unchanged.

OI-04 now includes the previously missing catalog-free comparator. `bench_oi04_type_vocabulary.py` carries a deterministic store-wide dictionary for every CID referenced by at least two objects, encodes those references as small indices, leaves one-use CIDs explicit, and requires byte-identical canonical reconstruction with CID/index/digest checks. Across the 26,703-byte integer corpus it saves 4,174 bytes (15.6%), compared with 4,991 bytes (18.7%) for `bits5` and 5,623 bytes (21.1%) for `common`. This shows that most byte savings are generic repeated-CID compression, though a fixed catalog retains an incremental advantage. OI-04 remains open for real floating-point workloads; no comparator is canonical.

The authoritative M14 closure target is `xax-semantic-image-v1`. Its XAX entry graph performs materialize → verifier-facing call → canonical semantic-image encode → finalization/build. Canonical graph verification and canonical store formation remain deliberate trusted META substrate operations consistent with the minimal trusted-core model. Legacy x86-64, AArch64, WebAssembly, and accelerator lowerers remain Python bootstrap/reference implementations and are not included in the M14 B5/B6 claim.

*(Corrected 2026-10-06, ADR-177: B5/B6 are withdrawn for this target; the evidence now records the derived status below. Historical wording kept.)* Executed evidence in `compiler/bootstrap/m14_selfhost_evidence.json` records B2–B6 for that target: compiler root `097da62f7ba9832620f5d202297fc522783ed5b4c9e68f8da6b77515b185164d`; entry function `4300342f92f9ba32bcefbb45af4aad117a3bbf3699bd66266b25cefdc874b6fc`; generation 0/1/2 BLAKE3-256 `6340c903f5da3e8aaf4d8ae886694a0d858687fc5c5520662a018518693f4788`; and 4/4 fixed-policy function vectors matching. The committed 46,255-byte seed runtime reconstructs the compiler byte-identically with repository `PYTHONPATH` removed. It is an immutable bootstrap artifact that internally contains Python modules; B6 does not claim interpreter elimination or diverse-trust proof.

## Milestones M0-M14 (historical status)

### Validation state at M14 (historical)

- Syntax/import compilation: passed.
- M14 narrow tests on final state: **7/7 passed**.
- Broad unfiltered regression before the final two artifact assertions: **237 tests**, exactly the same **8 environment-only errors** as M13: 6 Windows x86-64 native execution cases and 2 AArch64/QEMU cases.
- Exact final applicable regression: **231/231 passed** out of 239 current tests, excluding only those same 8 unavailable host-bound cases.
- M14 compiler image: **2,020 bytes**, SHA-256 `05eb15404836e9f77b2f2931489859c43c0f75dcb00c891504e9ddcdd427cd07`.
- M14 seed runtime: **46,255 bytes**, SHA-256 `4e0c64d6f360359cc263c39817ec8cbe4cc3069edf20823755755c4d2707fe52`, BLAKE3-256 `eb8157fd2a00fcca5666ea574b7641b4adcb43382f5fbb60f8addead5f04b7b6`.
- M14 evidence JSON: **3,240 bytes**, SHA-256 `36c2a9a57aea432250ff7a1595e19535ed1d37f2aa7588cd4edd1f01710c6dfa`.
- M14 artifact generation was repeated after the final evidence wording correction; all three committed artifact hashes were identical.
- Deterministic wheel: two `SOURCE_DATE_EPOCH=946684800` builds matched byte-for-byte at **117,715 bytes**, SHA-256 `fa4add6e966ca09fe5df6c02043e91d333f0726ec92f681a03bf7251e4a4a34e`.
- OI-04 CID-dictionary edit: the focused OI-04 tests pass natively. The attempted broad suite exceeded the current host execution window; no new broad-pass claim is made.

### Queued (deferred by the user, 2026-10-02)

- **Device run of the stateful app (ADR-111)**: on an arm64 device, run `compiler/integration/android/validate_counter_apk.sh`. It expects 0 → 1 → 2 → 3, then `force-stop` and relaunch → 3, then 4. Record the output in `compiler/benchmarks/android_counter_evidence.json` (`device`) and, if it passes, raise the Android `practical_application` matrix field from PROTOTYPE to EXECUTED. *(2026-10-04: done on an Android 12L x86_64 emulator through ARM translation, ADR-155; a run on arm64 hardware is still wanted.)*

### Exact next task

1. **After S6** (roadmap): S6 is EXECUTED for RV64 (ADR-150: every committed store decided by XAX; B1–B4 for the RISC-V backend and the store verifier; ADR-151: BLAKE3 through both RISC-V generators with aggregates, hidden result areas, and stack arguments). S7a is EXECUTED (ADR-152): the x86-64 views backend is an XAX program, byte-identical to `xax_x86_64_views.py`, closes over itself natively, and lowers every production helper (`host_image`). Next (S7b): the object table and image assembly, and exact rejection diagnostics, in XAX; then code quality for the x86-64 profile (fall-through layout, caller-saved registers), now 1.08–1.32× the optimizing backend's run time. B4 runs are opt-in (`XAX_FIXED_POINT=1`); regenerate evidence with `benchmarks/bench_selfhost_closure.py --write` and `bench_selfhost_fixed_point.py --write` after backend or helper-store changes.
2. **ADR-097 breadth**: done for wasm32/PE (ADR-098), calls, and padding (ADR-099). Cross-storage targets across calls done (ADR-101: `link_target`, x86-64 executed). Remaining: execute a cross-call program on wasm32 and PE.
3. **OI-38 remainder**: PE uses the converged allocator (ADR-095) and the ADR-148 optimizations; current PE evidence executes on Windows (ADR-170). Remaining: floats and aggregates in it, a cross-block allocator (shuffles and home reloads), and translation validation of the lowering view. All three Linux workloads are within 1.05× of the fastest of gcc/clang/rustc (ADR-147); keep it that way after every backend change (§15.0).
4. **U1.2b remainder**: stack-storage, float, aggregate, and indirect-call functions on the PE register path (ADR-083 covers compares, foreign calls, heap memory; `sum_to` 8.02x). Install a C toolchain to turn this into an R4 comparison.
5. **OI-33 (Linux)**: argv/env/auxv done (ADR-094); TLS and unwind/debug data remain. **OI-40**: register scalars, pure callbacks (ADR-102), and lend entries (ADR-115, OI-42 closed: `qsort_r`) done; aggregates, stack arguments, and variadics remain. Lend-entry follow-ups: writable lends, several views, and AArch64.
6. **Windows PE workload**: done under Wine (ADR-100: MinGW-w64 C twin; XAX file 20% smaller, code larger because gcc folds `sum_to`/dispatch). Still needed: a Windows host, and a run-time-bound PE workload.
7. **Stateful Android app (ADR-111)**: run `compiler/integration/android/validate_counter_apk.sh` on a device. It installs `android_counter_activity.apk` and checks 0 → 1 → 2 → 3, `force-stop` and relaunch → 3, then 4.
8. **Android (ADR-105/106)**: device-free evidence exists (`bench_android_bionic.py`, `bench_android_official_tools.py`, `bench_android_ndk_twin.py`; they need the host tooling listed in `XAX_STATE.md`). C → XAX callbacks run on bionic threads (ADR-107). ART verifies all 62 classes in all 20 APKs, libxposed included (ADR-108). All 12 libxposed module profiles execute on ART with a stand-in framework (ADR-109); what remains is LSPosed in a real target process. rebuild the environment with `integration/android/make_android_root.py`. Next: run the packed APK on a device, then make format 5 the default; AArch64 loops now use registers (ADR-110); next for code quality: pinning loop-invariant homes, and floats/memory on the register path. After that, a richer Activity (state, I/O, lifecycle: U1 workload 4) and libxposed runtime execution.
9. **Browser (ADR-103/104)**: click entries are done. Next: static storage, so state need not live in the DOM; a Web IDL-driven binding importer (OI-32 is closed by ADR-166 without Web IDL); and an Emscripten/Rust wasm size comparison for R4.
10. **JVM (ADR-112, ADR-156–167, OI-35)**: R4 is done. The next item is a CLI/IL container for OI-35's CLR half.
11. **RISC-V (ADR-113)**: compare/branch fusion and copy coalescing (Collatz 3.72× `clang -O2` instructions); F/D floats and memory; a Linux `ET_EXEC` profile through `xax_elf`; a QEMU-system or hardware run (OI-44).

### Reproduce M14 evidence

```text
cd compiler
export PYTHONPATH=src
python -m py_compile src/*.py tests/*.py benchmarks/*.py bootstrap/*.py
python -m unittest tests.test_xax_selfhost -v
python bootstrap/generate_m14.py
python -m unittest discover -s tests -v
SOURCE_DATE_EPOCH=946684800 python -m pip wheel . --no-deps --no-build-isolation --wheel-dir dist
```

Since ADR-114 the eight formerly host-bound cases execute on Linux x86-64: raw Win64 images go through a harness call thunk, and AArch64 images run in Unicorn when QEMU is absent (`pip install unicorn`). PE executables still need Windows or Wine. The JVM tests need `java`/`javac`; the RISC-V tests need Unicorn (`llvm-mc` adds an independent decode).

### Relevant specification

`XAX_SPEC.md` §8 and §16; `XAX_CONFORMANCE.md` §15; roadmap M14; ADR-027, ADR-057 and ADR-058; OI-25/OI-26/OI-27.

## Self-hosting steps (S0-S15)

Step: [S1](#step-s1) · [S4](#step-s4) · [S5](#step-s5) · [S6](#step-s6) · [S7](#step-s7) · [S8](#step-s8) · [S9](#step-s9) · [S10](#step-s10) · [S11](#step-s11) · [S12](#step-s12) · [S13](#step-s13) · [S14](#step-s14) · [S15](#step-s15) · [other](#other-self-hosting-records)

### Step S1

#### Self-hosting S1 — 2026-10-03 (ADR-116)

- The RISC-V encoder is an XAX function on the production path (`xax_selfhost_riscv64.py`, `bootstrap/xax_riscv64_encoder.xax`). Regenerate with `PYTHONPATH=src python -c "import xax_selfhost_riscv64 as m; m.write_encoder_store()"`; `test_xax_selfhost_riscv64.py` fails if the store drifts.
- Next is S2: pass a borrowed output view into a native leaf so a whole function's word stream comes from XAX. Then S3, the store codec and full BLAKE3, so CIDs are computed by XAX (ladder in the roadmap).
- Commits on `main` carry no Claude attribution, per the user.
- S2 (ADR-117): the whole BLAKE3 hash is XAX (`xax_selfhost_blake3.py`, `bootstrap/xax_blake3_hash.xax`), and `blake3.blake3()` uses it by default on Linux x86-64 (`XAX_BLAKE3_PYTHON_HASH=1` forces the driver). Next is S3: the store codec (ULEB, object framing, index) into lent views.
- S3 (ADR-118): the store container decoder is XAX (`xax_selfhost_store.py`); `StoreReader._decode_native` is the production path, and `XAX_STORE_PYTHON_DECODER=1` forces the bootstrap parser. Regenerate with `write_decoder_store()`, which always uses the bootstrap parser. Next is S3b: object bodies.
- S3b (ADR-119): object envelopes are parsed by XAX and `get` uses them. Next is S3c: typed body decoding (graph and function bodies).
- S3c (ADR-120): graph-body syntax is XAX (`XAX_GRAPH_PYTHON_DECODER=1` forces the bootstrap parser; regenerate with `write_graph_decoder_store()`). Next is S3d: branch targets, value definitions, and dominance over the decoded stream.
- S3d (ADR-121): control-flow analysis is XAX (`XAX_CFG_PYTHON=1` forces the bootstrap; regenerate with `write_cfg_store()`). Next is S3e: value definitions and SSA dominance.
- S3e (ADR-122): value definitions and dominance are checked in the same XAX CFG function (out word 2). Next is S4: per-operation typing rules.

### Step S4

#### S4 — 2026-10-03 (ADR-132)

- Scalar operation typing is XAX (`XAX_TYPING_PYTHON=1` forces the bootstrap; regenerate with `xax_selfhost_typing.write_typing_store()`). Wiring: `_native_typing()` and the `proven_nodes` gate in `_parse_graph_uncached`. Next is S4b: aggregate/sum/call typing, then memory and resource facts, which are the bulk of the remaining verifier.

#### S4b — 2026-10-03 (ADR-133)

- Aggregate and sum typing joined the XAX typing function (two-pass type decoding: scalars, then tuple/array/sum of scalars). Regenerate the store with `xax_selfhost_typing.write_typing_store()` after any change; `test_committed_store_is_the_built_program` fails otherwise. Next is S4c: move call, constant, and memory typing together with `_end_heap_views` and the pointer/owner/effect facts, which is most of the remaining verifier.

#### S4c — 2026-10-03 (ADR-134)

- Resource/effect and meta typing joined the XAX typing function (third type pass; nodes carry an extra-word count, used by `effect.step` for operand identities). The agreement test compares exact outcomes (code, rule, entity) with the path on and off, because later passes (linear flow, resource-join siblings) can still reject a node whose typing is proven. Next is S4d, which is a larger step: the call/memory branches update pointer, owner, and effect facts, so the fact tables must move with them.

#### S4d.1 — 2026-10-03 (ADR-135)

- Constants and terminators joined the XAX typing function. Python skips their checks via `proven_constants` and `proven_terminators` in `_parse_graph_uncached`; a proven constant still records its link fact. `NativeTyping.check` returns node verdicts and then block verdicts. Next is S4d.2, which is a design step: represent the fact tables (pointer facts with storage, offset, extent, permission, and window; owner and effect facts with initialized intervals; ended and live sets; per-edge exits; the fixpoint) as XAX data, starting with stack storage.

#### S4d.2a — 2026-10-03 (ADR-136)

- `fact_free` in `_parse_graph_uncached` gates the fact loop (`range(0 if fact_free else ...)`; the for-else fixpoint failure is guarded). The XAX check's last output word is the memory-free flag. Proven `call.direct` nodes are not added to `proven_nodes`, because their branch also does view and resource borrowing. Next is S4d.2b: model stack storage facts in XAX (allocation, owner, effect with initialized intervals, lifetime end, leaks), so graphs whose only memory is stack storage also skip the Python passes.

#### S4d.2b — 2026-10-03 (ADR-137)

- The facts engine is built from `xax_structured.Proc` helpers (`E` in `xax_selfhost_facts.py`): every helper is an XAX function `f(a, b, views) -> (bits<64>, views)`, with more arguments passed in header words `H_ARG + i`. State lives in the output view (layout in `_engine`). Add an operation by writing a handler and registering it in `build_engine`'s `handlers`; graph-level declines live in `_engine`. Then regenerate the store with `xax_selfhost_typing.write_typing_store()` and run `test_xax_selfhost_facts.py`.
- Cost: the per-process native compile is about 1.8 s. Caching the compiled image by store hash would remove it.

#### S4d.2c — 2026-10-03 (ADR-138)

- To see why the engine declines a graph, patch `NativeTyping.facts` (as `test_xax_selfhost_facts.py` does) and call `native.decline_reason()`; header word `H_NODE` holds the node record being modelled. The native image cache lives in `~/.cache/xax-native` (override with `XAX_NATIVE_CACHE`).

#### S4d.2d — 2026-10-03 (ADR-139): S4 complete

- To find graphs the engine declines, wrap `_parse_graph_uncached` and `NativeTyping.facts` over the suite and count graphs that parse but whose facts call did not accept. The result should be only seed graphs, parsed while `_TYPING_BUILDING` is set or while `_native_cfg()` is still loading.
- `target.op` lives in `xax_selfhost_target.py` and is registered in `build_engine`. Record and link helpers are `_layout`, `_has_link_function`, `_dependents_function`, and `_window_function` in `xax_selfhost_facts.py`.
- A direct call's aux words are `[count, summary blocks, operation count, operations, declaration count, (view, target) pairs]`, or `[0]` when there is neither a summary nor a declaration.
- After changing any XAX helper, rebuild its committed store: `write_typing_store()`, or `write_cfg_store()` for the CFG views. The store-equality tests check that the committed store is the built one.

### Step S5

#### S5a — 2026-10-03 (ADR-140)

- `xax_riscv64._object_table` copies the store objects for the backend program (S5b; the S5a `_marshal` is gone), and `_compile_with_xax` turns its output into a `Riscv64Image`. Use `backend="python"` to compare, or `XAX_RISCV64_BACKEND_PYTHON=1` to disable the program.
- After editing `xax_selfhost_riscv64_backend.py`, run `write_backend_store()`. A test checks that the committed store is the built one.
- The program declines with `give(NONE)` (`_ok`) and records nothing about why. To debug, bisect with the differential in `test_xax_selfhost_riscv64_backend.py`.

#### S5b — 2026-10-03 (ADR-141): S5 complete

- The backend program's front end (`_frontend`, `_translate`, `_interface`, `_erased`, `_node_info`, `_term_end`) reads the graph-decoder stream format from `xax_selfhost_graph`. A change to that stream must change these readers too.
- The output words are: `out[1]` the code word count, `out[2]` the range count, `out[3]` the offsets, `out[4]` the function order (object indices), `out[5]` the entry widths `[P, widths, R, widths]`, and `out[STREAM_AT]` the function count.

### Step S6

#### S6a — 2026-10-03 (ADR-142)

- `_linear_flow` in `xax_selfhost_facts.py` sets `H_LINEAR`. The engine runs it right after laying out the graph, so it is set even when the fact passes later decline. `NativeTyping.linear_flow()` reads the flag, but only after a check that returned status 0; otherwise the header may be stale.

#### S6b.1 — 2026-10-03 (ADR-143)

- `xax_compiler._XAX_VALID_OBJECTS` holds the CIDs XAX proved. `_xax_prove_objects` fills it at the start of `verify_store`. To compare against the bootstrap, clear the set, as `test_xax_selfhost_objects._bootstrap_accepts` does.

#### S6b.2 — 2026-10-03 (ADR-144)

- The store verifier (`xax_selfhost_verify.py`) records the check behind its last 0 verdict in `out[2]`, as an index into `DECLINE_SITES`. Call `build_verifier_program()` in-process first so the codes are assigned.
- **Open: x86-64 register-resident lowering and aliased variables.** In `_function_ok`, `e.var("ne_results", p["ne_at"])` followed by `e.set("ne_at", ...)` and a branch produced a native value equal to the *new* `ne_at`. Storing the snapshot to memory, or binding `ne_at + 0`, was correct. Small `Proc` programs with the same shape compiled correctly, and the frame (spill-all) lowering could not run the program to compare. The `E.var` fresh-copy rule avoids the pattern in every E-DSL program. A root-cause fix belongs in `xax_x86_64_regalloc` (edge copies or home slots for block parameters bound to two names), with a regression test.
- Helper programs import each other at hash time (`xax_structured` hashes its types at import). `_xax_verify_store` therefore returns "not proven" on `ImportError` and while any helper is building. Otherwise a swallowed `ImportError` leaves the native hasher off for the whole process, which slows the suite about 3×.

#### S6b.3 — 2026-10-03 (ADR-146)

- In the verifier's object table, a graph fragment's payload is its decoder stream followed by `[body length, body bytes]`. `_program`'s record walk skips both. The store verifier is the only reader of that layout; the S5b RISC-V table is unchanged.
- `graph` (in `_graph_ok`) is shared by ordinary functions and group members. In a group it writes `[count, (member, span start, span end)...]` for each member graph; `_group_ok` uses that for the breadth-first orders and the erased graph bytes.
- `NativeStoreVerifier.verify(words, count, groups)` returns each proven group's member graph indices (read under the lock). `verify_object` parses them in member order.
- To decide a store directly with `_xax_verify_store`, run `verify_store` on it first. Type verdicts (ADR-143) come from that run, and without them no function is proven.

### Step S7

#### S7b.1 rejection diagnostics — 2026-10-07 (ADR-179, ADR-180)

- A views ISA opts in with `DIAGNOSTICS = "<family>"`, `LOWERED`, and `LOWERED_NAME` (`X86_64` does; `RISCV64` does not, so `_legal` emits exactly `_ok` there and its store is unchanged). Each check is `_legal(e, isa, condition, rule, entity, expected, actual)`. Rules and codes live only in `VIEWS_RULES`. The per-function checks are in `_legality`, which runs inside `_translate` before the stream is written and keeps the bootstrap's order. Do not add a rejection anywhere else.
- Record format and renderer: `xax_selfhost_diagnostics.py`. Differential: `tests/test_xax_selfhost_diagnostics.py` (`backend="xax"` must equal `backend="python"`). Add a case there for every new rule.
- Next: S7b.2 (object table and image record from XAX), S7b.3 (RISC-V family), then S8 (verifier rejections). `compiler/migration/python_authority_inventory.json` lists what remains; update it when a component moves.

#### S7b.2 object table and image record — 2026-10-07 (ADR-181)

- Input of both views programs: `[S, entry CID words]`, then S store records in store order and the bound target record: `[kind, reference count, reference CIDs..., own CID, payload length, payload...]`. `G_REFS` holds the resolved indices; use `_reference` and `_cid_at`/`_cid_words`, and never read reference indices from the input.
- Output: words 1–5 are code count, range count, offsets, image record (`CID_WORDS + 1` words per function: CID, end), and widths. Read it with `collect_program_output`.
- A pinned closure size in `test_xax_selfhost_fixed_point.py` counts the backend's functions; adding a program function changes it.

#### S7b.3 and S7b complete — 2026-10-07 (ADR-182)

- Both views families opt into diagnostics. `_legal(..., deferred=True)` exists for checks the bootstrap makes after layout. It records the first failure in `G_PENDING`, and `_program` rejects only after patching succeeds. Keep that order if a family gains layout-time rejections.
- Next is S8: verifier totality. Start with the store container (`xax_selfhost_store.py`): one reject site per bootstrap check, two record value types (FORMAT for templated text such as `"{} available bytes"` and `"record:{}"`, HEX for byte strings), and a two-pass digest protocol (the decoder finds `digest_end`, the XAX hash computes the digest, a second pass decides the comparison and the index and root checks that follow it in the bootstrap's order).

### Step S8

#### S8c.1 integer typing rejections — 2026-10-08 (ADR-214)

- `_node_entry` (`xax_selfhost_typing.py`) calls `_integer_rejection`, which returns the first failing bootstrap check as a site and three payload words. The verdict becomes `REJECTED` and the record lands at `DIAGNOSTICS + 4 * node`; `rejection(record, cids)` renders it. Site 0 means "leave it to the bootstrap".
- Next (S8c.2): the float, compare, aggregate/sum, resource, meta, constant, and call families, same pattern; keep deferring every case whose bootstrap check would first raise a decode diagnostic. Then facts declines and object verification.

#### S8c.2 float and compare typing rejections — 2026-10-08 (ADR-215)

- `_rejection` holds one step list per family, in the bootstrap's check order; `_SITES` renders. Add a family by adding its steps and its site renderers.
- Next (S8c.3): aggregate and sum families. Their diagnostics quote element lists: render them from the program's `ITEMS`/`COUNT` tables (pass the owner's type index), not from Python decoding.

#### S8c.3 aggregate and sum typing rejections — 2026-10-08 (ADR-216)

- Renderers take a context `r`: `r.h` (CID hex), `r.items(type)` (program tables), `r.operands(position)` (input stream). Lists in a diagnostic must come from these, not from Python decoding.
- A changed typing store invalidates `selfhost_x86_64_evidence.json` and `selfhost_closure_evidence.json` (`test_audit_remediation`); re-run both benches with `--write` on Linux x86-64.
- Next (S8c.4): resource/effect and meta families, then constants and calls.

#### S8c.4 meta typing rejections — 2026-10-08 (ADR-217)

- `_meta_steps` builds each meta operation's checks from `META_RULES`. Undecoded `bits` and form-5 types defer; other non-opaque types reject.
- Next (S8c.5): resource/effect (`_verify_resource_effect_node`). Its diagnostics quote raw CID tuples, `_EffectType` reprs, flags, and transition lists; render them from the input stream and the program's tables (`EDOMAIN`, `EINST`, `RKIND`, `RSTATE`, `RFLAGS`, `TSTART`/`TCOUNT`).

#### S8c.5 resource/effect typing rejections — 2026-10-08 (ADR-218)

- Rejection logic lives in `build_rejection_pass` / `_rejection_entry` (its own function). Keep new rejection code there, not in `_node_entry`.
- If the XAX backends decline a helper program (`X86_64_VIEWS-XAX-BACKEND`), check the views backend's arena first: the largest function needs about 5 x blocks x values / 64 words for liveness. The region layout is in `xax_selfhost_views_backend.py`.
- Next (S8c.6): constants and call targets, then call contracts (they need the callee interface lists decoded separately from the comparison).

#### S8c.6 constant and call-target rejections — 2026-10-08 (ADR-219)

- `_entity_steps` covers both entity checks. Next (S8c.7): `GRAPH-CALL-CONTRACT` needs the callee interface lists decoded apart from the comparison (`_call_rule` fuses them); then the facts engine's declines and object verification.

#### S8c.7 call-contract rejections — 2026-10-08 (ADR-220)

- `_call_interface` decodes a fragment callee's interface into the pass's list area (after the records; overflow goes to `PASS_SINK` and defers). `NativeTyping.rejection` reads it back through `r.interface`.
- Next: the facts engine's declines (`xax_selfhost_facts`, `DECLINE_SITES`), which are the memory-fact rejections in `_parse_graph_uncached`; then object verification (`verify_object`).

#### S8c.8 stack-memory rejections — 2026-10-08 (ADR-221)

- Use `_reject(e, condition, M[site], payload..., renderable=...)` only where the engine check is exactly the bootstrap's check in its order; add the renderer in `memory_diagnostic`. `_pointer`, `_consume_effect`, and `_access` take `exact=True` in the handlers already verified (load, store, address offset, stack end).
- Next: heap views and checked accesses (`_heap_view_node`, `_checked`), whose corpus mutations still fall back; then calls, atomics, links; then object verification.

#### S8c.9 checked-access rejections — 2026-10-08 (ADR-226)

- `_access_size` is shared by plain and checked accesses. Next: rebase windows (`_pointer_rebase`), heap-view construction (`_heap_view_node`), returned views (`_return_views`), then calls, atomics, and links; then object verification.

#### S8c.10 rebase-window rejections — 2026-10-08 (ADR-227)

- Next: returned views (`_return_views`, `HEAP-VIEW-RETURN-*`), heap-view construction (`_heap_view_node`), then calls, atomics, links; then object verification. Another session also commits to `main`: fetch before pushing and take the next free ADR number.

#### S8c.11 returned-view rejections — 2026-10-08 (ADR-228)

- The corpus is fully engine-decided; extend it before converting more handlers (heap-view construction, foreign and view calls, atomics, links), each with a constructed case per rule as in `SelfhostTypedAccessTests`.

#### S8c.12 heap-view construction rejections — 2026-10-08 (ADR-229)

- `_heap_program` (tests) builds mmap-then-view programs for constructed cases. Next: foreign calls (`_call_foreign`), view-passing calls (`_view_call`), atomics, links, then object verification.

#### S8c.13 foreign-call memory rejections — 2026-10-08 (ADR-230)

- Next: view-passing direct calls (`_view_call`, `_verify_heap_view_call`), indirect calls, atomics, links; then object verification (`verify_object`). Superseded by S8c.14 below.

#### S8c.14 view-passing call rejections — 2026-10-08 (ADR-232)

- Next: released-view link dependents (`MEMORY-LINK-TARGET-OUTLIVES` at calls), indirect calls, atomics, links; then object verification (`verify_object`). Superseded by S8c.15 below.

#### S8c.15 indirect-call stack-proof rejections — 2026-10-08 (ADR-233)

- Next: released-view link dependents (`MEMORY-LINK-TARGET-OUTLIVES` at calls), atomics, links; then object verification (`verify_object`). Superseded by S8c.16 below.

#### S8c.16 atomic memory rejections — 2026-10-08 (ADR-234)

- Next: released-view link dependents (`MEMORY-LINK-TARGET-OUTLIVES` at calls), links; then object verification (`verify_object`). Superseded by S8c.17 below.

#### S8c.17 link memory rejections — 2026-10-08 (ADR-235)

- Next: the remaining memory declines (record field offsets and strides, byte-addressable values, link dependents of ended storage, foreign writes to link-bearing storage, atomic enums); then object verification (`verify_object`). Superseded by S8c.18 below.

#### S8c.18 address, record, and link-lifetime rejections — 2026-10-08 (ADR-236)

- Next: the remaining declines (atomic enum diagnostics, invalid record fields, ambiguous link dependents); then object verification (`verify_object`). Superseded by S8c.19 below.

#### S8c.19 object rejections: reference lists and call contracts — 2026-10-08 (ADR-237)

- Next: object rejections for functions (`_verify_function`), recursion groups, types, constants, targets, packages, and builds; the remaining memory declines. Superseded by S8c.20 below.

#### S8c.20 function object rejections — 2026-10-08 (ADR-238)

- Next: object rejections for recursion groups, types, constants, targets, packages, and builds; the remaining memory declines. Superseded by S8c.21 below.

#### S8c.21 recursion-group member-list rejections — 2026-10-08 (ADR-239)

- Next: group rejections after member parses (contracts, member calls, SCC, order), types, constants, targets, packages, and builds; the remaining memory declines. Superseded by S8c.22 below.

#### S8c.22 recursion-group member-graph rejections — 2026-10-08 (ADR-240)

- Next: the canonical member order (`GRAPH-RECURSION-ORDER`), types, constants, targets, packages, and builds; the remaining memory declines. Superseded by S8c.23 below.

#### S8c.23 target object rejections — 2026-10-09 (ADR-241)

- Next: target register lists and profile sections, the canonical group order, types, constants, packages, and builds; the remaining memory declines. Superseded by S8c.24 below.

#### S8c.24 constant object rejections — 2026-10-09 (ADR-242)

- Next: malformed constant bodies, types, target register lists and profile sections, the canonical group order, packages, and builds; the remaining memory declines. Superseded by S8c.25 below.

#### S8c.25 scalar type rejections — 2026-10-09 (ADR-243)

- Next: compound types (pointer, effect, resource, opaque, tuple, array, sum), malformed constant bodies, target register lists and profile sections, the canonical group order, packages, and builds; the remaining memory declines. Superseded by S8c.26 below.

#### S8c.26 compound type rejections — 2026-10-09 (ADR-244)

- Next: tuple and sum element checks, pointer element checks, resource transitions, opaque identity types, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, and builds; the remaining memory declines. Superseded by S8c.27 below.

#### S8c.27 tuple and sum item rejections — 2026-10-09 (ADR-245)

- Next: pointer element checks, resource transitions, opaque identity types, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, and builds; the remaining memory declines. Superseded by S8c.28 below.

#### S8c.28 pointer element and opaque identity rejections — 2026-10-09 (ADR-246)

- Next: resource transitions, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, and builds; the remaining memory declines. Superseded by S8c.29 below.

#### S8c.29 malformed constant body rejections — 2026-10-09 (ADR-247)

- Next: resource transitions, target register lists and profile sections, the canonical group order, packages, and builds; the remaining memory declines. Superseded by S8 below.

#### S8 verifier totality — 2026-10-09 (ADR-251)

- Done: every rejection the suite reaches on Linux x86-64 is XAX-decided (trace: 0 bootstrap sites; differential: 4,685 rejections, 0 differences). To re-check after a verifier change, from `compiler`: `S8_TRACE_OUT=/tmp/s8 PYTHONPATH=src:tests:migration:.:.. python -m pytest -s -n 3 -p s8_rejection_trace -p s8_differential tests`, then `python migration/s8_rejection_trace.py /tmp/s8` (expect an empty report) and grep `DIFF ` (expect none).
- New checks go into the XAX program first, as exact `_reject` records in the bootstrap's order; a `_require` only declines (Python then decides). Keep each XAX function inside the views backend's limits (5 MiB of code, the per-function arena): `test_xax_selfhost_x86_64_backend` fails otherwise, and `target.op`'s target parse was split into `_target_contract` for this reason.
- Graph decoder rejections keep their stream prefix in the store verifier's object table (a flag word follows the body bytes); graphs with an invalid use are typed over a trimmed copy. Both paths count a rejection only where the bootstrap would reach it first.
- The two wheel tests fail on this host for an environment reason (Debian setuptools: `AttributeError: install_layout` under `pip wheel --no-build-isolation`), not a code one.
- Next: S9 (canonical store writing in XAX).

#### S8a store-container rejections — 2026-10-07 (ADR-183)

- Add a container rule by adding a `SITES` entry (code, rule, value forms over v0–v3) and a `fail_unless(condition, site, entity, values)` at the bootstrap's point in `build_decoder_program`. Keep the bootstrap's order: trailer and end, then the digest, then the index, then the root.
- `NativeDecoder.decode(data, verify_digest, digest)` runs the two digest passes. `MODE_*`, `NEED_DIGEST`, and the out layout (`INDEX_AT`, `DIAG_AT`) are at the top of the module. The record is in (low, high) 32-bit pairs, read with `xax_selfhost_diagnostics.decode_record`.
- Next (S8b): object envelopes (`decode_object`, reached through `StoreReader.get`; the S3b parse marks bad envelopes unparsed today) and graph bodies (the S3c decoder rejects without a diagnostic). Use the same site-table pattern.

#### S8b.1 object envelopes — 2026-10-07 (ADR-184)

- `NativeDecoder.decode_object(envelope, cid_of)` runs the two object passes on one envelope. `StoreReader._decode_object_native` uses it for natively decoded stores and builds the object from the program's fields.
- Next (S8b.2): graph bodies. The S3c decoder (`xax_selfhost_graph.py`, its own `_GraphDecoder` over a 64-bit stream) rejects without a diagnostic, and `_parse_graph` then re-parses with the bootstrap. Give it the same site table and shared diagnostic block, and keep the bootstrap's order, including the deferred value checks that `_parse_graph` makes while it walks the stream.

#### S8b.2 graph-body rejections — 2026-10-07 (ADR-185)

- Decoder rejection sites share `_SiteDiagnostics` (`xax_selfhost_store.py`). A decoder supplies `SITES`, `ENTITIES`, `block_state`, `diagnostic_block`, `begin_record`/`put`/`finish_reject`, and optionally `d_custom`.
- In the graph decoder (`xax_selfhost_graph.py`), decide a value with `read` before you `emit` it: the stream prefix up to a rejection is walked by `_graph_syntax_from_stream(..., prefix=True)`, which must never see an undecided value.
- Next (S8c): what `_graph_syntax_from_stream` and the verifier still decide in Python: resolution, `_verify_type`, trap payloads, typing and facts declines, and object-level verification declines.


### Step S9

#### S9 canonical store writing — 2026-10-14 (ADR-262)

- Done: the XAX writer decides every store write on Linux x86-64 (`compiler/src/xax_selfhost_writer.py`; tests `tests/test_xax_selfhost_writer.py`). Opt out with `XAX_STORE_PYTHON_WRITER=1`; `_bootstrap_store_contents`/`_bootstrap_emit_store` are the oracle.
- After changing the writer builder or the hash builder, run `write_writer_store()` (and `write_hash_store()` if the hash graph changed); `tests/test_store_regeneration.py` covers both. Keep `hash_function()`'s defaults producing the committed hash graph.
- A writer rejection is a reason code mapped to the bootstrap's `ValueError` text (`REASONS`); add a new writer check to the XAX program first, in the bootstrap's order.
- The batch is a host marshal (fixed 64-bit fields), not a format. S10 should build objects and call the writer from XAX directly, the way the writer calls the hash (view-passing direct call).
- Next: S10 (the driver as a native Linux x86-64 XAX program: platform file I/O, target-package interpretation, verify → lower → assemble → write).

### Step S10

#### S10e semantic verification in the driver — 2026-10-14 (ADR-266)

- Done: `compiler/src/xax_selfhost_semantic.py` (seven marshal functions, workspace layout at the top) is linked into the driver store; tests `tests/test_xax_selfhost_semantic.py` (word equality) and `tests/test_xax_selfhost_driver.py` (semantic rejections).
- Capacities are shared: changing `xax_selfhost_typing.IN_EXTENT/OUT_EXTENT`, the store decoder's `DATA_EXTENT`, or the views stream region regenerates the typing, verifier, decoder, both backend, and driver stores. Keep `IN_WORDS <= (OUT_WORDS - TABLE) // 2` (asserted): otherwise the typing program defers every stream and Python silently decides.
- Debugging a driver decline: give `stop(DECLINED)` a distinct status per call site temporarily (status `2 + 16 * site`) and rebuild the driver in memory; nothing else reports where it declined.
- Next: S11 (process entry in the views profile, the ELF64 container written by the driver, a self-build loop of processes). S11: see above.

#### S10 the compiler driver as XAX — 2026-10-14 (ADR-265)

- Done: `compiler/src/xax_selfhost_driver.py` builds `xax_compiler_driver.xax`; `NativeDriver(image).run(store, target_package, output)` runs it in-process (statuses: 0 image, 1 rejected with a diagnostic record, 2 declined, 3 I/O failure). Tests: `tests/test_xax_selfhost_driver.py`; evidence: `benchmarks/bench_selfhost_driver.py --write`.
- The driver store contains the decoder, graph decoder, hash, and backend stores' objects. Rebuild it (`write_driver_store()`) after any of them changes; `tests/test_store_regeneration.py` fails otherwise.
- Lower the driver with `x86_64_views_syscall_target()` (v2). Helpers keep v1.
- Next: S10e (port `verify_store`'s orchestration: the typing marshal and fact sections, `verifier_input`, and the precedence logic) and S11 (wrap the driver image in an ELF64 executable with an explicit process entry, so no host process remains). S10e: see above.

#### S10a Linux syscalls in the views profile — 2026-10-14 (ADR-264)

- Done: `x86_64-linux-views-v2` (`x86_64_views_syscall_target`) lowers `call.foreign` of `linux-x86_64-syscall-v1` declarations in both views generators (`xax_x86_64_views._syscall`, the XAX backend's `foreign` case and `_syscall` parser); tests in `tests/test_xax_selfhost_syscalls.py`.
- ISA-only views rules go in the ISA class's `EXTRA_RULES`; gate ISA-only front-end work on a class flag (`SYSCALLS`) and keep the gated code from emitting nodes for other ISAs (argument expressions included), or the RISC-V backend store changes.
- After changing the backend builders: `write_backend_store()`, then `benchmarks/bench_selfhost_x86_64.py --write` (native, `XAX_REQUIRE_NATIVE=1`).
- Next: S10b, driver-owned memory (`mmap`/`munmap` heap contracts, `heap.view`, `pointer.cast`) in the views profile; then S10c (the `verify` driver) and S10d (the `lower` driver), per ADR-264.

### Step S11

#### S11 the driver as an ELF64 executable — 2026-10-14 (ADR-267)

- Done: `x86_64_views_exec_target()`, `xax_x86_64_views.views_executable(image)`; the driver store's entry is the process entry, and `NativeDriver(image).run(...)` runs the executable as a subprocess (the exit status is the driver status). Tests: `tests/test_xax_selfhost_process.py`, `tests/test_xax_selfhost_driver.py` (self-build loop).
- Lower the driver with the exec target only: under v1/v2 its startup reads reject. Helpers keep v1.
- Process-only backend work is gated on the ISA class's `PROCESS` (the identity; the front end distinguishes it by length, so keep `IDENTITIES` lengths distinct from it) and reads `G_PROCESS`; the RISC-V store must stay unchanged.
- A function cannot pass memory effects without views to a callee (`MEMORY-CALL-PASS-THROUGH`), so the process entry cannot wrap a separate driver function. The driver function is the entry.
- Next: S12 (the optimizing x86-64 backend's decisions for ordinary programs), then S13 and S14. S12a: see above.

### Step S12

#### S12 complete: S12f.4 — 2026-10-15 (ADR-280)

- Done:
  - `xax_selfhost_general_legacy.py`: `legacy_function`, run by `frame_function` where `_legacy_static` accepts. Its state record lives at `_ra` slot 242, and calls are recorded only in the real run, because `_record_call` and `_relative2` do not check `E_REAL`.
  - `_value_facts` no longer declines wide values or float constants.
  - Exact frame rejections: `value_reject`, `width_reject` (rotation amount in slot 243), and `fixed_reject` for links and rebases.
  - `xax_selfhost_store.DATA_EXTENT` is 32 MiB.
- Order matters for exactness: the bootstrap's `_arithmetic` and `_rotate_right_immediate` fail after the operand loads (a missing slot fails first), while division checks the width first.
- Next: S13. S14's negative equivalence should take up ADR-280's list of declined rules. S13a: see above.

#### S12f.3 atomics and by-reference aggregates — 2026-10-15 (ADR-279)

- Done in `xax_selfhost_general_frame.py`:
  - `atomic_check` (run by `_view` on the lifted graph, before the lowering view), `atomic_reject`, and `fr_atomic`;
  - `_hidden_result`, `_copy_at`, and the `F_RETPTR`, `F_COPIES`, `F_NCOPIES` slots (239..241).
- The front end keeps `G_TPROFILE`/`G_TATOMIC` (globals 61, 62).
- `reject_at` sets the REJECT status itself: `_call` turns NONE into a decline that would otherwise abort before the final status.
- Capacity: the general driver store is 16.19 MB against the store decoder's 16 MiB `DATA_EXTENT`. Enlarge it, and regenerate every store that embeds the decoder, before the general backend grows much more.
- Next: S12f.4:
  - Values wider than 64 bits. The simplifier must fold them exactly; the bootstrap uses Python integers.
  - The legacy register path.
  - Links and rebases on the frame path.
- S12f.4: see above.

#### S12f.2 code generation rejections — 2026-10-15 (ADR-278)

- Done: `xax_selfhost_general_emit.reject_at(e, write)`, which writes the diagnostic only while `I_OK` holds and sets `E_FAIL`. `E_F` names the function being lowered, and `graph_cid_words` names its graph, which is the bootstrap's `graph_object`.
- After a rejection, `_view` skips every later function and the front end's status is REJECT. `xax_linux` (differential) compares a code-generation rejection with the bootstrap's whole compile.
- Findings for S12f.3:
  - Atomics compile on Linux in the bootstrap (frame path). XAX declines them in `frame_layout`.
  - `_value_facts` declines any value wider than 64 bits, even dead ones the simplifier removes.
  - The legacy register path accepts only add/sub/mul/constant/direct-call integer graphs (Linux, not hosted); it was never taken in 400 random programs.

#### S12e.3 the general driver rebuilds itself — 2026-10-15 (ADR-277)

- Done: `xax_selfhost_typing.IN_EXTENT, OUT_EXTENT = 256 MiB, 1 GiB` (keep `IN_WORDS <= OUT_WORDS / 4`), and every dependent store regenerated. The RISC-V harness `_STACK_TOP = 0x10000000`, so the emulator maps the 1 GiB output view.
- The general driver self-build: `tests/test_xax_selfhost_general_driver.py::test_the_general_driver_rebuilds_itself_as_processes`, about 42 s per generation.
- Evidence after a view change: `bench_selfhost_closure.py --write`, `bench_selfhost_x86_64.py --write`, and `bench_selfhost_driver.py --write`, each natively.
- Next: S12f.2. S12f.2: see above.

#### S12e.2 the general driver — 2026-10-14 (ADR-276)

- Done:
  - `build_driver_program(general=True)` / `write_general_driver_store` (`xax_compiler_driver_general.xax`); with `general=False` the views driver is byte-identical, so keep every general-only `w.let` under `if general:` (the structured builder threads every live name).
  - During S10e graph verification, `collect` copies each graph's pointer extents (facts output `H_EXTENTS`, value ids in block parameter, then node result order) and trap heads (stream `[4, size, offset]`, body bytes) into side buffers.
  - `group_members` derives the missing `group_member_function` CIDs with the hash before the target store overwrites `data`.
  - `lower` calls the general program for the Linux identities, and the output is the ELF from the image record.
- The S10e marshal (`_callee_aux`) now resolves group member callees through the group's references (`c_holder`).
- Views backend layout (ADR-276): ranges 4M words, stream 12M..28M, arena from 28M; `GLOBALS` moved with the arena.
- Evidence: the regenerated backends need `bench_selfhost_x86_64.py --write` and `refresh_selfhost_store.py xax_selfhost_riscv64_backend --write` (the refresh script does not know the x86-64 backend).
- Next: S12e.3. Grow the typing/verifier input views (the general driver's verifier table is 28.3M words against 16.8M), so the general driver verifies and rebuilds itself and can replace the views driver. Then S12f.2. S12e.3: see above.

#### S12f.1 the frame lowering — 2026-10-14 (ADR-275)

- Done: `compiler/src/xax_selfhost_general_frame.py`:
  - `frame_layout`;
  - the node groups `fr_int`, `fr_float`, `fr_ftrunc`, `fr_data`, `fr_foreign`, `fr_memory`, `fr_call`, and `fr_tail`;
  - `fr_node`, `fr_term`, `frame_function`, `eligible_only`, and `frame_fallback`.
- The view calls `frame_fallback` before `write_emission`. The frame tables are `T_FSLOT`..`T_FESC` (48..54, `VALUE_TABLES` = 55).
- `_FN` names are global. The view's block `layout` shadows the front end's ABI `layout`, so the frame code registers it as `abi_layout`. Keep the `em_`/`fr_` prefixes.
- Keep each graph small. A ~300 KB graph (the whole float group) did not converge in the facts engine, so the S10 driver declined the store. Split such functions.
- Next: S12e.2 (the S11 driver runs the general backend) and S12f.2 (atomics, by-reference aggregate arguments and results, and the legacy register path). S12e.2: see above.

#### S12e.1 image assembly and the ELF container — 2026-10-14 (ADR-273)

- Done: `compiler/src/xax_selfhost_general_image.py` (`image_add` per emitted function, `image_adapter`, `image_finish`, `elf_static`, `elf_dynamic`, `image_record` at `IMAGE_AT`), run after the views; `general_with_xax(...).image` (`GeneralResult`), `xax_linux._executable_from_image`, `ASSEMBLY_COUNTS`.
- Prologue order matters: anything stored in the `_ra` table (`set_trap_section`) must follow `regalloc_prologue`, which allocates it.
- Call records are `(position, object, SysV entry label flag)` everywhere (emission, image, and the host's reader).
- Next: S12f, so every function is on an XAX path (the legacy register path `_compile_register_resident_function` and the frame lowering; the 14 host-assembled Linux test compiles name the functions), and S12e.2: link the general backend into the S11 driver so the driver lowers `x86_64-linux-elf-exec-v1` programs. S12f.1: see above.

#### S12d register-resident emission — 2026-10-14 (ADR-272)

- Done: `compiler/src/xax_selfhost_general_emit.py` (encoders, allocation state, `em_node`, `em_memory`, `direct_call`, `foreign_call`, `em_begin`, `em_block`/`em_block_copy`, `em_term`/`em_term_copy`, `emit_function`, `write_emission`), run by the view after the analyses. `general_with_xax` now returns `(closure, views, prefetches, code[, bounds, analyses])`; `compile_native(code=)` uses it; `xax_linux.check_emission`/`reference_emission` are the references.
- The builder's `NONE` is 2^32-1, not -1: encode the bootstrap's -1 explicitly (a biased comparison, or 2^64-1 from a subtraction).
- Graph objects reach the program as decoded streams: data that only the body holds (trap payloads) needs its own object-table section.
- Function names are global in `_FN`: the emission functions use `em_` where the front end already has the name (`node`, `layout`).
- Keep every function graph small enough for the XAX facts engine (the S10 driver verifies every committed store with it; `test_xax_selfhost_driver.py::test_every_committed_store` declines otherwise). A 422 KB graph did not converge; split large functions (as `em_node`/`em_node_a`/`em_node_b`).
- Debugging: `emdiff`-style per-range comparison (first range whose position or length differs) plus the `_ok` site recorder found every defect; disassemble with capstone for terminator differences.
- Next: S12e. Port `compile_native`'s image assembly (function placement, call and address fixups, the SysV entry adapters, the import table) and `emit_linux_elf_executable`, then let the S11 driver call the general backend. S12e.1: see above.

#### S12c.2 register-resident analyses — 2026-10-14 (ADR-271)

- Done: `compiler/src/xax_selfhost_general_regalloc.py` (`_analyse` and its 18 helpers, the `G_RA` table of per-value tables `T_*` and globals `R_*`), run by the view after `lower` where the values are bounded. `general_with_xax(..., audit=True)` returns `(closure, views, prefetches, bounds, analyses)`; `xax_x86_64_regalloc.ANALYSIS_AUDIT` (test-only) and `xax_linux.check_analyses`/`reference_analyses` are the references; `xax_selfhost_x86_64_general.analysis_form` normalizes the bootstrap's dict.
- The arena is only reset per view. A helper called per value or per block must release its scratch (`_release(e, mark, result)`) when its result does not escape, or a large function exhausts the arena and the whole program declines.
- Debugging a decline: the `_ok` recorder must also replace `_ok` in `xax_selfhost_general_ranges` and `xax_selfhost_general_regalloc` (they import it by name).
- Next: S12d. Port `compile_register_resident`'s emission (block lowering, the dry run, the assembler, stubs, traps, and tables) to read the program's analyses, and compare each function's bytes with the bootstrap's. S12d: see above.

#### S12c.1 value ranges and prefetch selection — 2026-10-14 (ADR-270)

- Done: `compiler/src/xax_selfhost_general_ranges.py` (value facts, `maximum0`-`maximum9`, `edge_bound`, `bounds`, `extent`, `cycle`, `prefetch_load`, `prefetch`; second globals table `G_MORE`/`_g2`), the view now runs `positions`, `value_facts`, and `prefetch` before `lower`, and writes marks (and, with the input's audit flag, every value's bound). `general_with_xax(..., audit=True)` returns `(closure, views, prefetches, bounds)`; `xax_linux.check_bounds` and `reference_view` are the references.
- Ranges take a width table (`G2_WIDTHS`): S12c.2 must point it at the register lowering's machine widths (`_eligible`), which include pointers, unlike the prefetch's bits widths.
- Stamps: every stamp word must be cleared when its value or block is created (`_clear_stamps`, `B_SCRATCH`), because rounds restart per run and the native runner reuses its output view.
- Next: S12c.2. Instrument `compile_register_resident` to export its analyses (a test-only hook), port them in the same order, and audit them value by value like the ranges. S12c.2: see above.

#### S12b the general backend's lowering view — 2026-10-14 (ADR-269)

- Done: `compiler/src/xax_selfhost_general_view.py` (17 functions, linked into `xax_x86_64_general.xax` by `add_view_functions`; `views_prologue` runs after the closure), `general_with_xax` → `(closure, views)`, `rebuild_views`, `_compile_function(view=)`. Tests: `tests/test_xax_selfhost_general_view.py`.
- Debugging a decline: build the program in memory with `_ok` replaced by a recorder of `inspect` sites that stores the first failing site in an output word, then lower it with `host_image(reader, function, None)` and run it with `_NativeRunner`. The two bugs found this way were helpers that returned NONE for "no" (use `NOT_CALL`, since `_call` treats NONE as a decline).
- Arena records: values are indices into `G_V*` tables (capacity `VCAP`); nodes and blocks are arena records (`N_*`, `B_*`). The arena is reset after each view (`views_prologue`), so everything a view needs from caches (interfaces, erased flags) must be filled during the closure.
- Next: S12c. Port `xax_ranges.upper_bounds` and the predicate tables, then `prefetch_next_iteration` (it rewrites the view, so add it after `_layout`/`_lower` or rebuild positions), then `compile_register_resident`'s analyses. S12c.1: see above.

#### S12a the general backend's front end — 2026-10-14 (ADR-268)

- Done: `compiler/src/xax_selfhost_x86_64_general.py` (store `xax_x86_64_general.xax`, `write_general_store`), `xax_linux.linux_closure` (the reference), `compile_linux_executable(frontend="auto"|"xax"|"python")`, `compile_native(closure=, verified=)`, `xax_riscv64.object_table_words`. Tests: `tests/test_xax_selfhost_general.py`; differential: run the Linux suites with `XAX_GENERAL_FRONTEND_DIFF=1`.
- The program grows into the whole general backend: add S12b-S12e as further functions of this store, as the views backend grew. Its globals extend the views front end's (`G_*` from slot 21) and reuse its readers (`_find`, `_node_info`, `_term_end`, `_erased`, `_borrowed`); `interface` is the group-aware `_group_interface`.
- Builder pitfalls hit here: never name a variable `ip`/`iv`/`im`/`op`/`ov`/`om` (the view triples), and read a ULEB before using the cursor it advances (`e.add(p["ta"], _payload_uleb(e, "ta"))` reads the old cursor).
- Next: S12b. Port `xax_inline.inline_leaf_calls` and `xax_prefetch.prefetch_next_iteration` as a rewrite of the graph stream. Check it word for word against a marshal of the Python view, then S12c/S12d (`xax_x86_64_regalloc`). S12b: see above (prefetch moved to S12c).

### Step S13

#### S13 complete: S13c package resolution — 2026-10-15 (ADR-283)

- Done: `xax_selfhost_resolve.py` (`select`, `snapshot`; control words `R_*` 48..58; workspace regions `SELECTED_AT`, `STACK_AT`, `SNAPSHOT_AT` at 40M..43M words). The driver's `resolve` command, a `batch` buffer (16 MiB, the S9 writer's batch; `object` is the writer's buffer), and the writer in the general driver store. `NativeGeneralDriver.resolve`.
- The input is a request store (root = the request). Oracle: `snapshot_store(resolve_packages(request, store objects + POLICY, POLICY, RESOLVER_IDENTITY), ...)`.
- Next: S14. S14a: see above. First, grow `xax_selfhost_writer`'s views (`IN_EXTENT`, `OUT_LIMIT`) beyond the general driver's own store (17.6 MB), regenerate the writer, the general driver, and their evidence. Then resolve and build the compiler's own package as C1 → C2 → C3, with identity records and ADR-280's declined rules in the negative equivalence.

#### S13b verify and inspect — 2026-10-15 (ADR-282)

- Done: `xax_selfhost_graph.BODY_EXTENT` is 2 MiB and `OUT_EXTENT` 32 MiB (decoder and both drivers regenerated). The general driver's commands are `COMMANDS` (name to file-argument count); `verify` and `inspect` stop after verification with the internal status `DONE`, which `done_out` turns into the output and exit status 0. `decode_inspection` renders `inspect`'s record; `NativeGeneralDriver.verify` and `.inspect`.
- The driver's function body is 1,100,353 bytes of 2 MiB.
- Next: S13c. Port `resolve_packages` (candidate selection by exact root and logical identity, the dependency closure, signatures) and `snapshot_store` (the reachable closure) as helper functions, and write the snapshot store with the S9 writer; a `resolve` command. Then S14. S13c: see above.

#### S13a build requests and provenance — 2026-10-15 (ADR-281)

- Done:
  - `xax_selfhost_request.py`: `build_request` and `provenance`, in the S10e helper convention (input: the verifier's object table, `OBJAT` from `index_objects`; output: the workspace). Arguments and results are in control words `B_*` (32..43); the provenance envelope is at `ENVELOPE_AT` (`_END`), one byte per word; rejection records are at the workspace's `DIAG_AT`, which `from_work` copies to the driver's record.
  - The general driver: argv[1] is `lower` or `build` (`NativeGeneralDriver.run` and `.build`). The views driver is untouched (keep every new `w.let` under `if general:`).
  - `XAX_GENERAL_DRIVER_COMPILER_IDENTITY_V1` in `xax_artifact`.
- Capacity: the driver function's graph body is 1,012,484 bytes; the graph decoder takes 1 MiB less 32. Logic added inline to the driver costs about 5 KB per `if`/`while`, because every construct carries all ~130 live values. Put new logic in helper functions; grow `xax_selfhost_graph.BODY_EXTENT` (and regenerate the decoder, both drivers, and their evidence) before S13b.
- Pitfall: Python evaluates `e.add(p["cur"], r.uleb())` left to right, so the cursor is read before the ULEB moves it. Bind the ULEB first.
- Next: S13b (`verify`, `inspect`), then S13c (resolution and snapshot formation with the S9 writer), then S14. S13b: see above.

### Step S14

#### S14 complete: S14b the production compiler's generations — 2026-10-15 (ADR-285)

- Done:
  - `xax_selfhost_compiler.compiler_request` (the compiler's request store).
  - `benchmarks/bench_full_selfhost.py` → `benchmarks/full_selfhost_evidence.json` (about 50 minutes; the bootstrap compile is 10 of them).
  - `xax_selfhost.linux_x86_64_status`, reported by `bootstrap_status` and the status blocks.
  - Writer views 32/64 MiB; the general driver's `written` buffer; the general program's views region 32M–56M words, arena from 56M.
- After a change to the general driver, the general program, or the writer: re-run `bench_full_selfhost.py --write`. `tests/test_full_selfhost_status.py` fails while the record describes another compiler store. Then `python bootstrap/generate_m14.py` and `python -m xax_status_docs --write`.
- Pitfall: changing `xax_selfhost_writer`'s constants breaks `write_store` (the native writer) until its store is regenerated; regenerate it with `XAX_STORE_PYTHON_WRITER=1`. Never run evidence against an uncommitted constant change: an earlier S14a evidence run did, and was discarded and re-run from a clean worktree.
- Next: S15. The remaining blockers are recorded in `full_selfhost_evidence.json`:
  - B1: exact verification rejections in the driver, and ADR-280's declined rules decided;
  - B5: signature verification, external inputs and effects, grants, and capacities;
  - B6: compiler evolution by semantic transactions instead of Python builders;
  - SH8: a seed that needs no Python (C1 itself can be the next seed);
  - the other targets.
- S15a: see above.

#### S14a the compiler compiles itself with its optimizing backend — 2026-10-15 (ADR-284)

- Done: the fixed point C0 → C1 → C2 → C3 through `lower` (`tests/test_xax_selfhost_compiler_fixed_point.py`); fixes in `xax_x86_64_regalloc` (value tables skip the fused branch compare) and the XAX general program (`uses`/`loop_slots` exact-size arrays, bounded `copy_edge`/`_machine_operands` writes, `MOVE_CAP` 4096, views region 32M–48M words, `GENERAL_ARENA_AT` 48M, `CODE_CAP`/`IMAGE_CAP` 8 MiB).
- Diagnosing a decline of the general program on a large input: `_ok` records nothing. Build an uncommitted variant whose `_ok` (swap `xax_selfhost_views_backend._ok.__code__`, so every module's binding changes) writes a ring of (site, `H_ARENA`) records near the end of the output view, lower it with `compile_x86_64_views(..., backend="xax")`, and run it on `general_object_table`'s words with `_NativeRunner`.
- Next: S14b (see above). First grow `xax_selfhost_writer`'s views beyond the compiler's own snapshot store (17.7 MB) so `resolve` can write it, then generations through `resolve` → `build` with provenance identity records, the positive/negative corpus run by C1, C2, and C3 (ADR-280's declined rules included), `benchmarks/full_selfhost_evidence.json`, and the B levels derived from it by `xax_selfhost.bootstrap_status`.

### Step S15

#### S15b.3d objects inside a graph's parse — 2026-10-15 (ADR-297)

- Done:
  - In `xax_selfhost_render`: `_prefix` (the stream's type references), the plan's `undecided` graph and `undecided_group`, and `group_types`.
  - In `xax_selfhost_verify`: `G_GROUP_REACHED`.
  - In `xax_selfhost_typing`: `SITE_CROSS_SUM`, and the list items' ULEB fault (`C4` holds its offset).
  - In the outcome: `G_OBJECT` for a constant node's unproven constant.
  - In the driver: `objected`, and `I_NODE` for a tie at the first invalid use's node.
- Diagnosing a decline: a copy of the driver with a unique exit code per `stop(DECLINED)`, and a copy of `render.py` whose `finish(P_DECLINE)` records its line; the plan's words are at `PLAN_AT`.
- Next: the pointer-decoder and declaration-decoding memory sites, stack-owner entries, the group-call-context function, nested build decoders.

#### S15b.3d nested decoders — 2026-10-15 (ADR-296)

- Done:
  - In `xax_selfhost_render._plan`: `member_types` and `snapshot`.
  - In `xax_selfhost_semantic`: `object_marshal`, with `C_OVERRIDE`/`C_OLEN` and the `OVERRIDE` region.
  - In the driver: `as_type`.
  - In `xax_selfhost_render_types`: `TYPE_SITE_NUMBER` and `BODY_QUOTING`.
- Reproducing a corpus row: generate it as `bench_full_selfhost` does, with `PYTHONHASHSEED=0`, then compare `NativeGeneralDriver.verify` with `verify_store`.
- Next: the declaration-decoding memory sites, stack-owner entries, and constants reached inside a graph's parse. The latter: see above.

#### S15b.3c exact invalid-use rejections — 2026-10-15 (ADR-295)

- Done:
  - In `xax_selfhost_semantic`: `trim`, with the `B_TRAP` and `CUT` regions; `C_USES`.
  - In the driver: `invalid_uses`; the trimmed verdict and `render_use`.
  - In the outcome: `O_POS` and `O_MODE`.
  - `tests/test_xax_selfhost_verify_exact.py::test_uses`.
- Workspace: `INV_AT` (36M words) holds the first use, the use block's dominators (at most 1024 words), the native order, and the positions.
- Next: S15b.3d.
  - The memory sites that quote decoded declarations (FOREIGN_*, LEND, TARGET_DEFINED/SCOPE_SUPPORTED/SPACES, INDIRECT_BOUNDED_CONTRACT).
  - Stack-owner entries.
  - Constants and types reached inside a graph's parse.

#### S15b.4 exact code generation rejections — 2026-10-15 (ADR-294)

- Done:
  - `xax_selfhost_general_rejects`: the reject functions, which are registered before the emission functions that call them.
  - The frame path's, register path's, legacy path's and image's `_ok` guards at the bootstrap's failures now reject.
  - The frame size limits are now 2^32.
  - `tests/test_xax_selfhost_general_rejects.py`.
- Finding reachable rules: build a verified program, then compare `compile_linux_executable(frontend="python")` with `general_with_xax`. Its `image` is None when a function's code was declined.
- Memory: a 2 GiB-frame program runs fine alone, but run probes under `ulimit -v` (an unbounded run once took the container down).
- Next: S15b.3c (invalid uses, declaration-decoding memory sites, constants inside a graph's parse). Then the evidence re-run. S15b.3c: see above.

#### S15b.3a-S15b.3b exact graph rejections — 2026-10-15 (ADR-292, ADR-293)

- Done:
  - `xax_selfhost_render_graph`: the typing program's final function. It computes `_parse_graph`'s outcome and writes the deciding record: typing sites, terminators, memory sites, linear codes, the unknown operation.
  - The driver reads the outcome (`OUTCOME_AT`) instead of verdicts and renders the CFG branch target.
  - Record tags `DICT`/`SINT`; enumerations `AtomicRmwKind` and `CompareExchangeStrength`.
  - Tests: `tests/test_xax_selfhost_verify_exact.py::test_graphs` and `::test_memory`, plus the differential plugin `migration/s15_graph.py`.
- Layout: the outcome sits in the typing output at `DIAGNOSTICS - 8M` words: status, cursor, entity mode, bad flag. Record words follow at +8 to +2M; the arrays the outcome reads from the facts section sit at +2M to +6M.
- Order the outcome follows:
  - With no facts, or with the engine accepted and every terminator proven, it goes straight to the linear stage.
  - Otherwise pass 1 runs over the CFG order:
    - the engine's operation-code rejection, then an unknown operation;
    - a memory rejection at the node;
    - typing proven/rejected/unproven;
    - the terminator (memory, then typing).
  - A later pass's memory rejection comes after pass 1, and linear flow comes last.
- Memory rendering:
  - `storage`, `ref` and `intervals` are helper functions; `storages` follows `facts_storages`' order.
  - Byte-view widening quotes the graph's own `bits<8*size>` entry.
  - Where the host's `memory_diagnostic` would raise (an index out of range, an invalid enumeration value, a carry), the outcome sets the bad flag and declines.
- Capacity:
  - The facts engine declines a function with tens of thousands of edge arguments (its arena, `each_exit`).
  - So the renderers are split: `NODE_PARTS` and `MEMORY_PARTS`.
  - The driver verifies its own store only when the engine accepts every graph in it. Check new builder functions with the uncached-parse loop: every graph's outcome must be `G_ACCEPT`.
- Next: S15b.3c.
  - Invalid uses: the trimmed re-typing.
  - The declaration-decoding memory sites.
  - Constants and types reached inside a graph's parse.

#### S15b room for the compiler's image — 2026-10-15 (ADR-291)

- Done:
  - `IMAGE_CAP` in `xax_selfhost_general_image.py` is now 12 MiB. At 16 MiB the arena left too little room, and the compiler could not rebuild itself.
  - The general program store, both drivers, and the request store are regenerated.
  - The seed is rotated; `SEED_SHA256` and `SEED_SIZE` are updated.
- Diagnosis, for the next capacity step:
  - The seed's `build` exit 2 came from the general program declining to assemble.
  - To find which check declines, use a debug copy of `xax_selfhost_views_backend._ok` that records its call site in output word 3.
  - Order matters: change the capacity alone, regenerate, check that the old seed still builds the request, then `rotate-seed`. Only after that land the work that grows the compiler.
- Next: S15b.3. S15b.3a-S15b.3b: see above.

#### S15b.1-S15b.2 exact object, type, and constant rejections — 2026-10-15 (ADR-288, ADR-289)

- Done:
  - `xax_selfhost_render` (the verifier's rendering phase: bank, `_plan`, `Writer`);
  - `xax_selfhost_render_types` (type/constant records, S10e helper);
  - the driver's `plan`/`verify_outcome`;
  - record tags `BYTES`/`ENUM`/`NAME`/`OBJECT`/`BOOL` and optional dependencies/repair;
  - `tests/test_xax_selfhost_render.py`, `tests/test_xax_selfhost_verify_exact.py`, `migration/s15_render.py`;
  - `bench_full_selfhost` records verification rejections with the bootstrap's diagnostic (`bootstrap_diagnostic`), and the B1/B3 derivation uses them.
- Layout: the bank is at verifier output words 7M–11M. The plan is at 11M. The driver keeps typing records, the plan, and the outcome's record at workspace words 32M–35M; type scratch is at 35M.
- Writing records in XAX: write through the `put`/`cid` functions (`R.Writer`), not inline stores. Inline writes made the verifier 4.7 MB and pushed the driver past its own verification capacity.
- Next: S15b.3 (image capacity: see above).
  - The typing program holds every graph decision and the type CIDs (the facts section). Give it a final function that computes `_parse_graph`'s outcome in its order and renders the deciding record, as the verifier's plan does for objects. That order is: pass 1 over `order` (memory reject at the node, typing proven/rejected/unproven), the terminator (memory reject at the terminator, typing terminator records), later passes, then linear flow.
  - In the driver: the CFG branch target needs only rendering (`GRAPH-BRANCH-TARGET`, `< blocks`, the target). Invalid uses must decline: Python re-types the graph trimmed at each invalid use.
  - Constants and types reached inside a graph's parse (a constant node naming a malformed constant) currently decline.
- S15b.3a-S15b.3b: see above.

#### S15b.0 room for the driver's own verification — 2026-10-15 (ADR-287)

- Done: `xax_selfhost_typing.IN_EXTENT` 512 MiB (the typing program's own input bounded by `TYPING_WORDS`, 32M words); every component on that view regenerated; the request store rewritten; the seed rotated and its pins updated.
- Why first: the pinned seed verifies only what fits its own views. A change that grows the driver store past them must follow a rotation to a seed that has room; the old seed cannot build it.
- Next: S15b.1 (the store verifier renders its own rejections; the driver follows `verify_store`'s order).
- S15b.1-S15b.2: see above.

#### S15a a Python-free seed — 2026-10-15 (ADR-286)

- Done: `compiler/bootstrap/seed/` (`xaxc-linux-x86_64`, `xax_compiler_request.xax`, `selfbuild.sh`), `xax_selfhost_seed` (pins, `write-request`, `rotate-seed`), `benchmarks/bench_python_free_seed.py` → `python_free_seed_evidence.json`, and `xax_selfhost.seed_requires_python`.
- After a driver-store change: `python -m xax_selfhost_seed write-request`, then `bench_full_selfhost.py --write`, then `bench_python_free_seed.py --write`. The seed itself need not change; rotate it only deliberately, with `rotate-seed` and a reviewed pin update.
- Next: S15b (B1), decomposed in the roadmap (S15b.1-S15b.4). The S8 components decide each rejection as a site code and raw values; Python renders the diagnostic (`xax_selfhost_verify.object_diagnostic`/`object_entity` and their `_build_rule_`, `_uleb_`, and `_target_*_diagnostic` helpers; `xax_selfhost_typing.object_rejections`; `xax_selfhost_facts.memory_diagnostic`; the linear and CFG renderers) and applies `verify_store`'s precedence (objects in store order through `verify_object`, early `OBJECT_MISSING`, `OTHER_OBJECT`, `AFTER_PARSE` sites, the store's rootedness last). The driver has neither: it checks types, then objects, then the store, then graphs, and writes `XAX.DRIVER.VERIFY`. Start with S15b.1: precedence plus the object sites, rendered with the `xax_selfhost_diagnostics` writers in a helper function (S10e convention) and checked against `verify_store` on the S8 mutation corpora (`migration/s8_differential.py`). S15c to S15e follow.
- S15b.0: see above.

#### S15c grants, inputs, signatures, capacities — 2026-10-16 (ADR-298 to ADR-302)

- `resolve <request> <snapshot> [input ...]` and `build <snapshot> <artifact> <provenance> [input ...]`: up to 64 input files, hashed by the driver. The bootstrap reference for `build` is now `build(..., signature_verifier=xax_ed25519.signature_verifier)`; tests and `bench_full_selfhost` use it.
- Ed25519 lives in `xax_selfhost_ed25519` (workspace words from `ED_AT`, 48 Mi words). `tests/test_xax_selfhost_ed25519.py` runs the helpers alone; `tests/test_xax_selfhost_s15c.py` runs the driver.
- The compiler image grew to 10.4 MB of the 12 MiB the general program can assemble (ADR-291). The general backend inlines the field multiplication at each call site; if a later change approaches the cap, rotate the seed with a larger `IMAGE_CAP` first (ADR-291's procedure).
- Run the heavy driver tests with at most two workers here: four parallel drivers exceed this container's memory.
- Next: S15d.1 (the `edit` command), then S15d.2-S15d.3; S15c.5 and the S15b.3d remainder after that (ADR-298).

#### S15d.0-S15d.1 views room, seed rotation, `edit` — 2026-10-16 (ADR-303, ADR-304)

- The seed was rotated (ADR-303): SHA-256 `7eb76449…`, 10,403,192 bytes. The general program's views region is 36M words; the compiler's own closure uses about 25.9M.
- `edit <store> <record> <output>`; records are made with `xax_selfhost_edit.edit_record`, `apply_reference` is the Python reference. Node positions are (block, node) within the function's graph.
- General-backend hazard (found here): do not use a `bits<1>` comparison value in a block other than the one that computed it; keep it as a 64-bit flag (`e.flag`) and compare again. The views backend hides this; only the self-built compiler shows it, so run new driver code through `selfbuild.sh` and test with the resulting compiler.
- Measuring the general program's memory: `GLOBALS + G_VIEW_OUT` is the views cursor after a run; a host harness can build a variant program in memory (`build_general_program` with changed module constants, then `host_image`).

#### S15d.2-S15d.3 ledger and the first compiler transaction — 2026-10-16 (ADR-305, ADR-306)

- The general driver's committed store = builder baseline + `compiler/bootstrap/evolution/LEDGER`. `write_general_driver_store` applies the ledger; `test_store_regeneration` checks it; `tests/test_xax_selfhost_evolution.py` checks the native `edit` makes the committed stores.
- To change the compiler: write a query in `xax_selfhost_evolution.QUERIES`, make the record (`edit_record`), apply it with the compiler (`xaxc edit` on the driver store and the request store, then `xaxc verify`), add the ledger line, run `selfbuild.sh`. If you change a builder, run `python -m xax_selfhost_evolution rebase` afterwards and review the records.
- The committed compiler's external-input bound is 100 (`xax_selfhost_evolution.INPUTS_LIMIT`); `xax_selfhost_request.INPUTS_LIMIT` (64) is the baseline's.
- Next: S15d.4 (InsertPureNode, DeleteNode, ReplaceUse, edge arguments, signatures in the XAX engine, then new functions) is what B6 needs; S15c.5 (signed resolution) is what B5 needs; the S15b.3d declines are what B1 needs.

#### S15e.0 code buffer and seed rotation — 2026-10-16 (ADR-307)

- `xax_selfhost_general_emit.CODE_CAP` is 2M words (largest compiler function: 466,416 bytes). The seed was rotated; the ledger record was rebased.
- Next: S15e.1, `build` for further targets by XAX backends in the driver.

#### S15e.1 RISC-V `build` — 2026-10-16 (ADR-308)

- `build` on a RISC-V raw target (architecture 6, format 1) calls `xax_riscv64_backend.xax` from the driver; `B_RISCV` is control word 45. Artifact = code words as 4-byte LE; lowering identity `RISCV64_LOWERING_IDENTITY_V1`.
- S15e.2-S15e.7 (other targets) are rows in the roadmap; each needs an XAX backend/container first.

#### S15c.5a ELF buffer after the views — 2026-10-16 (ADR-310)

- `xax_selfhost_general_image`: `I_ELF` is allocated in `image_after_views`. Seed rotated (11,191,528 bytes).

#### S15c.5 `resolve-trusted` — 2026-10-16 (ADR-309)

- `xaxc resolve-trusted <request> <snapshot> <trust file> [inputs]`; trust file = `xax_selfhost_resolve.trust_file(policy, signatures)`. `resolve` uses the same path with the driver's policy.
- Workspace: `TRUST_IN` (43M words), `TRUST_TABLE`/`EXTRA_AT` (44M); control words `R_TRUST` 20, `R_USED` 21.

#### S15b.3d remainder and S15d.4a — 2026-10-16 (ADR-311 to ADR-313)

- `verify` declines that remain: two different resource callees before a graph's decision (`rejection_exactness_gaps`). Fixtures: `compiler/tests/fixtures/declared_rejections` (36 stores, named by rule; `test_declared_rejections`).
- Header words of the typing output: 51/52 `H_TSTOP`, 53 `H_TCONTRACTS`, 54-56 the declared renderers' cursor (`render_graph.D_*`), 57-62 the first resource call (`H_RCALL_*`). `O_DEFER` (outcome word 6) names a resource callee whose graph the driver checks first (`xax_selfhost_semantic.rc_decide`, state at `SM.RC_AT` in the workspace).
- The driver's main function is at what the seed's facts engine decides (about 239k values): new driver logic goes in workspace helpers and workspace words, not `w.let` variables or new branches in the main function.
- The general x86-64 backend miscompiles a copy that stays live while its source advances (see the suggested task); `xax_selfhost_render._target_words` works around it.
- `edit` records: `REPLACE_REFERENCE` (kind 3) with supplied objects (`edit_record(mutations, root, objects)`); an empty supplied section is EDIT-RECORD-END. Next: S15d.4b (the workspace's fine-grained graph mutations in the engine) for B6.

#### S15d.4b structural `edit` and ledger entry 0002 — 2026-10-16 (ADR-314)

- `edit` record kinds 4-9 (`xax_selfhost_edit`: `REPLACE_USE`, `DELETE_NODE`, `INSERT_NODE`, `SET_RESULT_TYPE`, `DISCONNECT_EDGE`, `CONNECT_EDGE`); values are `ValueRef`s or `TransactionValueRef`s. Row fields 5 (payload record word), 6 (operand/result/argument/local id), 8 `M_EXTRA` (an edge's index, or a new constant), 9-11 what LOCATE found. `workspace_mutations` turns a record into the workspace transaction (the Python reference for structural records is `Workspace.commit`).
- Helper names must not shadow the facts engine's view variables (`ip`, `iv`, `im`, `op`, `ov`, `om`): a variable named `im` broke a call contract.
- The x86-64 views backend has its own region layout (`X86_*` in `xax_selfhost_x86_64_backend`): 44 MiB code, two-word jumps and ranges. The views-built seed driver is 42.2 MB.
- Ledger: `0002-dead-constants.edit` (`query_dead_constants`). `bench_full_selfhost` has C1 replay the ledger (`evolution`); `linux_x86_64_status` derives B6 from it.
- Next: S15e.2 (Linux AArch64 ELF in XAX: a port of `xax_aarch64`'s general lowering and register allocator, byte-equal to `build`), then S15e.3-S15e.7; B1's two-callee gap.

#### S15e.2 Linux AArch64 `build` — 2026-10-17 (ADR-315, ADR-316)

- Control word 45 is now `B_PATH` (`xax_selfhost_request.PATH_*`: 0 Linux x86-64, 1 RISC-V raw, 2 Linux AArch64); `HOSTED_PROFILES` lists the ELF profiles by identity. The driver's main function is at the seed's capacity: read `B_PATH` only where a program is called, put new logic in helpers.
- `xax_aarch64_general.xax` (`xax_selfhost_aarch64_general` and `_lower`, `_emit`, `_image`, `_frame`). The frame path's state is `_ra` slots from `FRAME_BASE` (100); `group_member_tables` is shared with the x86-64 front end.
- `IMAGE_CAP` is 16 MiB (S15e.2a); the seed was rotated (11,942,047 bytes). The x86-64 views backend keeps jumps/ranges below the header (`X86_ARENA_END`).
- Next: S15e.3 (Windows PE32+ in the general x86-64 program), then S15e.4-S15e.7; B1's two-callee gap.

#### S15e.3 Windows PE32+ `build` — 2026-10-17 (ADR-317)

- `G_WINDOWS` (general front-end word 63) selects the PE profile; `PATH_WINDOWS_PE` = 3 in `B_PATH` (any image format but 5/6). `xax_pe.compile_pe_executable` is `_hosted_container`'s PE path.
- Frame path on Windows: `E_FWD_*` emission words implement `_Assembler.forward_stores` in `frame_access` (cleared by `_label`); the hosted legacy register path declines (`_legacy_static` computes the hosted checks).
- PE container: `xax_selfhost_general_image._pe_fn`/`_pe_entry_fn`; `import_pairs` is shared with the dynamic ELF.
- x86-64 views backend layout: stream `X86_STREAM_AT` (1M, 21M words), jumps/ranges after it, code `X86_CODE_AT` below the header; the driver's `lower` reads `X86_CODE_AT`.
- Next: S15e.3b (DLLs), S15e.4-S15e.7; B1's two-callee gap.

#### S15b.3e every resource callee; B1 — 2026-10-21 (ADR-318)

- `xax_selfhost_semantic.ACC_AT` (workspace words after `RC_AT`): 1 per graph accepted in this `verify`, cleared by `index_objects`, set by `rc_decide`. `_callee_aux` marks a call to an accepted callee with a trailing aux word; `xax_selfhost_facts._known_callee` reads it. Typing header word 63 is `H_RCALL_STOP` (the engine's stop at a callee).
- A waiting graph is checked again after each accepted callee (`RC_FINAL` unused).
- The driver's main function is at the pinned seed's facts-engine arena: even one more helper call there makes the seed decline to verify the compiler (check with `xaxc-linux-x86_64 verify bootstrap/xax_compiler_driver_general.xax`). Put new logic in helpers already called.
- `__pycache__` files are tracked: run with `PYTHONDONTWRITEBYTECODE=1` or restore them before committing.
- Next: S15e.3b (DLLs), S15e.7 (accelerator, SPIR-V), S15e.4-S15e.6.

#### S15e.3c 64 MiB stores and seed rotation — 2026-10-21 (ADR-319)

- `DATA_EXTENT` and the writer's `IN_EXTENT`/`OUT_LIMIT` are 64 MiB. Regenerating the decoder or writer store after changing their constants needs `XAX_STORE_PYTHON_DECODER=1 XAX_STORE_PYTHON_WRITER=1` (the old native images disagree with the new Python buffers). Seed `66a3f91d…`, 14,372,181 bytes.

#### S15e.3b DLLs and S15e.7 accelerator/SPIR-V — 2026-10-21 (ADR-320, ADR-321)

- `xax_selfhost_general_dll` (state at `GLOBALS + 64`), `xax_selfhost_general_accel`, `xax_selfhost_general_spirv` (state at `GLOBALS + 96`) are functions of the general x86-64 program. A DLL request reaches it as the entry (`B_DLL`, control word 46); architectures 4 and 7 branch in the front end before the Linux target check and write the image record directly.
- `B_PATH`: 4 accelerator, 5 SPIR-V (a hosted profile). The driver's main function was not changed.
- Builder pitfalls met: a raw value used after a branch must travel in a variable (`_emit` binds operands); `NONE` (0xFFFFFFFF) is a valid data word, not a sentinel, in emitted code; reusing a variable name of the enclosing function (`pe_dll`) silently reassigns it.
- Corpora: `tests/dll_corpus.py`, `tests/accel_corpus.py`, `tests/spirv_corpus.py`.
- Next: S15e.4 (browser Wasm page), S15e.5 (JVM jars), S15e.6 (Android), the raw-image targets, and the Windows legacy register path.


#### S15e.4 browser pages — 2026-10-21 (ADR-322)

- `src/xax_selfhost_general_wasm.py`: `wasm` (front end, architecture 2) → `wa_closure` (explicit DFS, `wa_enter`), `wa_imports`, layout pass (`wa_index` + `wa_addr` per function), `wa_types` (signatures), the WASI-entry check, `wa_function` per function (`wa_slots`, the four `wa_node_*` parts, `wa_term`), `wa_sections`, `wa_page`. Byte buffers are triples at `BUF`; `W_CUR` selects the one `wa_b`/`wa_u`/`wa_s` write. State lives at `GLOBALS + 192` (`WA`).
- `abi_layout` with 4-byte pointers: `_layout(tables, wasm=True)` (only the general program's `abi_layout`, in `xax_selfhost_general_frame`) reads `W_ON`, which the front end clears and `wasm` sets. Call `abi_layout`, not `layout` (the views took that name).
- Routing: `xax_selfhost_request.PATH_WASM_PAGE` (a `HOSTED_PROFILES` entry); `xax_build._hosted_container` calls `browser_page` (Python fallback on decline, `XAX_GENERAL_FRONTEND_DIFF=1` compares).
- Pitfalls met: DSL variable names `ip/iv/im/op/ov/om` are the views (a variable named `op` or `iv` breaks the call contract); the compile pass must reset `W_CURSOR` before laying storage out again; packing a 64-bit raw float into an argument word overflows (thresholds go through `W_THR`).
- Capacity: the compiler's views filled `VIEW_END` (68M words); now 73M with under 1M spare, arena 73M-128M. The probe that found it reads `GLOBALS + G_VIEW_OUT` and the emitted count after a declined run. A seed that cannot build the next compiler is rotated in two stages (build a compiler with only the capacity change, rotate, then the full one).
- Corpus: `tests/wasm_corpus.py`; driver test `test_browser_pages`; bench cases "build: a browser page (...)".
- Next: S15e.5 (JVM jars), S15e.6 (Android), the raw-image targets, the Windows legacy register path. Before the next addition to the general program, make room in the views region.
- The components' output view is 2 GiB (`xax_selfhost_typing.OUT_EXTENT`): the views backend lowering the driver needed ~105M words. Regenerating after such a layout change needs every native opt-out set (`XAX_*_PYTHON*`), since the old native images read the old layout.

#### S15f.4 and S15e.3b — 2026-10-22 (ADR-325, ADR-326)

- `src/xax_selfhost_aarch64_legacy.py`: the AArch64 legacy register path (`a64l_*`; state at `_a` slot 130). It is registered inside `add_frame_functions` before `a64f_function`, because it calls `a64f_movimm`. The dry run emits too: the emission state (`X_LEN`, `X_NFIX`, `X_NCALLS`, `X_NRANGES`, `F_NEXT_LABEL`) is reset before the real run.
- Bare-metal routing:
  - `G_A64RAW` (GLOBALS slot 191) is set by the AArch64 front end for ABI 3 / format 1.
  - `a64_view` skips the Linux allocator.
  - `_layout_fn` does not share slots.
  - The image has no stub or thunks.
  - Request path: `PATH_A64_RAW` 9 (ABI 3 required).
  - Hook: `xax_selfhost_aarch64_general.aarch64_raw_image`.
- Hosted x86 legacy additions: `lg_hosted` in `xax_selfhost_general_legacy.py`. `lg_call` takes `(node, position, obj, com)`: `obj` NONE for a direct call, `com` NONE for an import.
- Corpora:
  - `tests/aarch64_raw_corpus.py` (kinds `legacy`, `eligible`, `general`, `random`).
  - `tests/pe_legacy_corpus.py` (faults `com`, `abi`, `malformed`, `bound`). An inlined float leaf makes the bootstrap try its legacy path.
- Tests:
  - `test_xax_selfhost_aarch64_raw.py`.
  - `test_xax_selfhost_pe_legacy.py`.
  - `test_raw_images` includes the AArch64 cases.
- Pitfall: do not edit a builder module while a regeneration chain runs. The rebase and the evolved build import it and would capture half-finished code.
- View tests:
  - The audit decoder now sorts `pointer_extents` by value reference, as the verifier does.
  - `test_legacy_register_path` no longer expects `NATIVE-BITS-SUPPORTED` (ADR-324 sends narrow arithmetic to the frame path).
- Next: S15e.5 (JVM jars; `xax_jvm._compile_method_pass` is a two-pass optimizer: aliases, folding, slot coloring, deferred stores, stack-kept values) and S15e.6 (Android).

#### S15e.5a JVM program — 2026-10-22 (ADR-327)

- Modules:
  - `xax_selfhost_jvm` (front end, methods, class file, JAR, host `jvm_with_xax`/`jvm_jar`).
  - `_jvm_class` (buffers, pool).
  - `_jvm_code` (code buffer; `jc_flush` emits a deferred store's bytes directly, because the DSL has no recursion).
  - `_jvm_method` (analyses).
  - `_jvm_lower` (task stack at `M_WORK + 2^20`, top in `M_ONE`).
  - `_jvm_emit`.
- Pitfalls:
  - A variable declared inside an `if_`/`for_` body is out of scope after it: declare it first.
  - `jk_emit_pass` gives, so call it through `_emit_pass_call`.
  - `M_NEEDS_PK` is reset after the counting pass. Pass 2 (all attempts) sets `J_PK`.
- Checks:
  - `tests/test_xax_selfhost_jvm.py`.
  - The JVM tests with `XAX_GENERAL_FRONTEND_DIFF=1`.
  - Recording every `compile_jvm_bound_target` call of a test module against `jvm_with_xax` finds the declines to port next.
- Next: floats and conversions (`test_conversions`, `test_arithmetic_and_compares`), platform calls, traps. After that, a driver request path for JARs (then rotate the seed), and S15e.6 (Android).

#### S15e.5b JVM floats — 2026-10-22 (ADR-328)

- `_float_nodes` in `xax_selfhost_jvm_lower.py`.
- `K_FCONST` is (raw bits, width).
- `_relation_of` maps both compare kinds. `_compare_to_int` sets `prefix` to the relation and `prefix_fl` for a float compare.
- The task stack runs the last pushed task first. When a lowering pushes a conditional tail and an unconditional head, push the tail first.
- `INTERNAL_LABELS` (in `_jvm_method`) feeds the interference `M_ACROSS` and the definite-assignment points.
- Next: `CALL_FOREIGN` (the platform calls of `java_base_api`, `jvm_static`/`jvm_virtual`), then their rejections (`test_descriptor_type_mismatch_rejects`, `test_foreign_abi_from_another_platform_rejects`, `test_static_arity_mismatch_rejects`).

#### S15e.5c JVM references and platform calls — 2026-10-22 (ADR-329)

- `xax_selfhost_jvm_foreign`:
  - `jk_intern` (codes `D_REF + k`; texts in the class store, `J_REFS`/`J_NREFS`).
  - `jk_vdesc` (every value type; `_jvm_desc` and `jm_types` call it).
  - `jk_matches`.
  - `jk_member` (an `MB_*` record whose texts are words).
- `kind(e, d)` maps a reference code to `D_A` for the opcode tables.
- Reference codes start at 16 so that they never collide with `ST_FREED`/`ST_TOP`.
- Store objects for a reference type need its opaque element: `opaque_identity_type(REFERENCE_PREFIX + text)`.
- Next:
  - The object kinds (`_object_member`: new, arrays, instance fields, `ldc`, `checkcast`, `instanceof`, `putstatic`).
  - Then the memory profile (`xax/jvm/Memory`, loads and stores through `xax$ld*`/`xax$st*`).
  - The general and object profiles.
  - The driver request path.

#### S15e.5d JVM object kinds — 2026-10-22 (ADR-330)

- `MB_KIND` (`OK_*`): `OK_CALL` is the call kinds.
- `K_FOREIGN` takes a phase: 1 is `new`'s head, 0 the instruction.
- The member record's `MB_FSIZE` is the field descriptor's size, which the Fieldref records for the depth scan.
- Next:
  - Callbacks: `_callbacks` and the `jvm-interface` code entries, which may add classes to the JAR.
  - Indirect calls: `_indirect_calls`, the `xax$i<k>` dispatchers.
  - Recursion groups.
  - The memory and general profiles.

#### S15e.5e JVM callbacks — 2026-10-22 (ADR-331)

- `xax_selfhost_jvm_callback`:
  - `jk_table` runs after the signatures: the table and the groups.
  - `jk_cb_signature`.
  - `jk_callbacks` runs inside `jk_class`, before `xax$pk`, whose record then moves ahead of the callback records.
- `jk_parse` (in `_jvm_foreign`) parses a descriptor without diagnostics.
- `jk_vdesc` gives a `jvm-interface` code entry's pointer the type `L<interface>;`.
- `scratchpad/jprobe.py`-style probing works: read `GLOBALS + J_STATE` and its fields after a native run to see how far a declined compile got. A zero state means a front-end decline.
- Next, the general profile's operations, in `xax_jvm`'s order:
  - aggregates and sums (flattened `long[]`);
  - links;
  - `STACK_ALLOC` and the shadow stack (`S`, `M`, the memory members);
  - atomics;
  - indirect calls (`xax$i<k>`).
- Then the memory profile's members, recursion groups, the threaded launcher, and the driver request path.

#### S15e.5g JVM memory profile — 2026-10-28 (ADR-336, ADR-337)

- ADR-336 drafts the rest of S15 (roadmap rows S15e.5g-S15e.5j, S15e.6a-S15e.6h, S15g).
- `xax_selfhost_jvm_memory`: the memory lowering (`memory_nodes`, `memory_call`, `run_head`), the runs analysis (`jm_runs`), the needs (`M_MNEEDS`, `M_MBYTES` per method, merged by `jm_merge` into `J_NEEDS`/`J_BYTES`), `initial_scan`, and `jk_members` from `memory_templates` (verify with `check_templates()`).
- Pitfall: a `_call` whose result is NONE is a decline; a helper that can legitimately answer "none" must return 0 (or use `_call_none`).
- The decline audit: a pytest plugin that wraps `xax_jvm.compile_jvm_bound_target` and also runs `jvm_with_xax`, logging equal/declined/different for successes and rejections (see ADR-336). Run it over `test_xax_jvm*.py` after each step.
- The general driver store and the seed are NOT regenerated yet (the driver merges the JVM program): do that once at S15e.5j (`xax_selfhost_evolution rebase` if needed, `write-request`, two-stage `rotate-seed`, `selfbuild.sh`).
- Next: S15e.5h (general profile: `STACK_ALLOC` frames and the shadow stack, links, raw loads, atomics), S15e.5i (recursion groups, the threaded launcher).

#### S15e.5h-S15e.5i JVM general profile and launcher — 2026-10-28 (ADR-338)

- Frames: `M_FSLOT`/`M_FSIZE`/`N_FOFF` (computed in `jm_slots` after the coloring); the prologue is in `_emit_pass`, the epilogue in `je_terminator`.
- `general_nodes` and `mem_access` (in `xax_selfhost_jvm_memory`) are the shared access lowering; `Fwd` writes tasks forwards.
- `jf_scan` (closure rejections in the bootstrap's order) and `jf_shadow` (JVM-ENTRY-SHADOW-STACK) walk the graph stream: each block is its parameter list, node count, nodes, terminator.
- Debugging a decline: run the native program and read `GLOBALS + J_STATE`/`M_STATE` (the task stack is at `M_WORK + 2^20`, five words a task, top `M_ONE`).
- Next: S15e.5j (regenerate the general driver store with the new JVM program: ledger rebase if the edit records no longer apply, `write-request`, two-stage seed rotation if the pinned seed cannot verify it, `selfbuild.sh`; then the driver's JVM test and the evidence).

#### S15e.6h unsigned APKs in the driver — 2026-10-29 (ADR-354, ADR-355, ADR-356)

- The Android program's frontend is twelve phase functions. Its variables live in memory words (`_Slotted`), so a new `yield` boundary can go anywhere at the generator's top level. Keep every phase graph well below 1.5 MB: the previous seed's general x86-64 program must emit each one, because the pinned seed builds the next.
- Debugging a declined seed build:
  - Build a HEAD driver with `XAX_DRIVER_DECLINE_SITES=1`, make its request store (`compiler_request(reader)`), and let the seed resolve and build it. The debug compiler's exit status minus 16 indexes `DECLINE_SITES`.
  - Read the general program's image state (`I_OK`, `I_COUNT`, `I_LEN` at `GLOBALS + G_RA`) to find a function without code. `general_with_xax(...)[3]` names it.
- Debugging the views backend (`compile_with_xax` "unavailable or declined"): read the header words `S_COUNT` (code bytes) and `S_FN` (the function reached), and `G_OUT`/`G_SEND` (the stream).
- Next: S15e.6i.
  - Signed APKs need a signing-effect input checked as `validate_build_effects` does, with the XAX signer chained.
  - libxposed JVM modules need the bytes of external inputs, with the JVM program, class translation and DEX writer chained.
  - Then S15g: derive the whole-compiler B levels.

#### S15e.6i.1 signed APKs in the driver — 2026-10-29 (ADR-357)

- The pinned seed verifies the next driver, so the driver's function must fit that seed's capacities.
  - The binding one is the CFG program's 2M input words: six per operand use, including every edge argument.
  - The graph decoder's 2 MiB comes second.
  - Measure with the main graph of `build_general_driver_program()` before a regeneration (count its blocks, edges, nodes and uses as `xax_selfhost_semantic._cfg_input` writes them). The function is at 2,078,110 words.
  - A seed that declines `resolve` of a new request store is the symptom. A decline-site debug build of HEAD (`XAX_DRIVER_DECLINE_SITES=1`, built and run by the seed) names the helper.
- Each `w.let` name at the function's level is a block argument of every later block, and so costs a use on every edge.
  - Keep new state in workspace words (`SIGN_AT`).
  - Put decisions in helper functions (`xax_selfhost_request`) or in the programs the driver calls. The APK signer writes `build`'s signing rejections itself.
  - Write copies as loops.
- Next: S15e.6i.2, libxposed JVM modules (roadmap row).
  - First raise the CFG and graph capacities in two rotations: a driver with larger capacities built by this seed, then the change built by it.
  - The driver must keep the external inputs' bytes.
  - A new libxposed JVM program chains the JVM program, class translation, the DEX writer and bridges, the manifest or branding, the metadata and the APK.
  - Branding archives in the tests are stored, not deflated.

#### S15e.6i.2 and S15g libxposed JVM modules; the whole compiler's B levels — 2026-10-30 (ADR-358)

- A capacity the pinned seed's verifier lacks needs two rotations: first a driver that only raises the capacity, built and verified by the current seed, then the change, built by that driver's seed. S15e.6i.2a raised the graph bodies (4 MiB) and the CFG input (8M words, at workspace word 160M).
- The Android program's libxposed JVM profile is four phases (J1-J4) after the managed-class profile's. `managed` is 2 for a JVM target, and every other phase skips.
  - Its layers are the JVM program (it reads this input, like the AArch64 program) and the class-translation and DEX-writer programs, built redirected.
  - The external inputs follow the package identity in the input: digest, length, packed bytes. The driver appends what it kept at `INPUT_BYTES_AT`.
- `bench_full_selfhost`'s scope has no `outside_scope`. `bootstrap_status` then takes the whole production compiler's levels from the Linux x86-64 compiler's derived ones. Keep its corpus covering every target and artifact `build` makes.

#### W4 reference layout — 2026-11-04 (ADR-363)

- Python compiler code (`xax_compiler`, backends, workspace, references) is in `compiler/reference/`. Native runners and tooling stay in `compiler/src/`. New compiler logic goes in `reference/`; `test_python_authority_inventory` checks the split by class.
- Run from `compiler` with `PYTHONPATH=src:reference:.`, or use plain `pytest`. A subprocess that sets `PYTHONPATH` must name both directories.
- The wheel tests skip on hosts whose setuptools cannot build without isolation. Check packaging with `pip wheel . --no-deps`, then install the wheel into a fresh venv.
- What remains for Python independence: in-process runners still lower and verify with `reference/`. The M11 bootstrap and the Python `xaxc` CLI are reference tooling.

#### W3 M14 bootstrap retired — 2026-11-04 (ADR-362)

- Regenerate the status blocks with `python -m xax_status_docs --write` from `compiler/src`. They call `xax_selfhost.bootstrap_status()`, which reads `full_selfhost_evidence.json` and `python_free_seed_evidence.json`; re-run those benches to change a level.
- Do not add a Python seed. `test_audit_remediation.SeedTests` fails on any `.pyz` in `bootstrap/`.
- OI-27's experiment no longer has a primary-seed arm; its committed evidence is the pre-W3 record. Regenerate it with `python -m benchmarks.bench_oi27_bootstrap_diversity --write` (needs Go) only for a new dated record.
- Next, W4: move the independent checks and Python references into `reference/`. *(Done: the W4 section above, ADR-363.)*

#### W2 frozen stores and the ledger — 2026-11-04 (ADR-361)

- There are no self-hosting builders. To change a component or the compiler, write an `XAXEDIT1` record (`xax_selfhost_edit.edit_record`, or translate a workspace batch with `xaxc edit` and record its effect) and run `python -m xax_selfhost_evolution apply <record> <store>...` on Linux x86-64. For the production compiler name both `xax_compiler_driver_general.xax` and `seed/xax_compiler_request.xax`, then `selfbuild.sh` and rotate the seed.
- An edit of the 62 MB driver store takes about a minute with the seed. Python's `apply_reference` takes about 30 s for a constant and several minutes for a structural record.
- `test_store_regeneration` reads earlier stores from git by blob id. Keep the history: a shallow clone skips those replays.
- B6 evidence: `bench_full_selfhost` writes `evolution` as `xax-evolution-replay-v2` (ledger replays plus the structural `probe_record` on the committed driver). `bootstrap_status` reads both v1 and v2.
- The S16a debugging aid (`XAX_DRIVER_DECLINE_SITES`) needed the driver builder and no longer exists. Instrument with a ledger transaction on a copy instead.

#### S16a native workspace — 2026-10-30 (ADR-360)

- The workspace helpers are `ws_*` in `xax_selfhost_edit.py`; `ws_command` classifies `edit`'s input. Helpers keep their state in workspace words (`WSC` control words, `EIN`/`WS_IN`/`BATCH` regions).
- E-DSL pitfalls met here: a helper argument or variable must not be named `ip`, `iv`, `im`, `op`, `ov` or `om` (the view triples); a graph over about 4,000 blocks declines in the XAX verifier; inline text output (`_out_text`, `D.text`) multiplies nodes, so tables of packed words and loops keep helpers small.
- The driver's main function has about 600 values left under `VCAP` (`xax_selfhost_general_view`). Count with the snippet in ADR-360's work (`values = sum(params + node results)` of the entry graph) before adding a driver stage; each `emit` call or new command adds dozens of blocks of about 95 parameters each.
- Debugging a seed decline: build the committed driver with `XAX_DRIVER_DECLINE_SITES=1`, let the seed build it, and run it (the exit status names the site). Inside the general backend, `_ok` records no reason; instrument it temporarily (`H_REASON`) to find the check. *(Superseded by the W2 section above, ADR-361: the driver builder no longer exists.)*

#### S15e.6i.3 records, compressed branding, large inputs — 2026-10-30 (ADR-359)

- The module record is decoded to code points (`an_jdecode`) and parsed with an explicit stack (`an_jparse`); value nodes are listed above `_jcp` in `xax_selfhost_android.py`. Python's rules over them are the `an_j*` helpers. A check belongs where the bootstrap fails: before `LIBXPOSED-JVM-INPUTS` only what fails before it (J1); the rest in J3/J4.
- Compressed entries go through `an_entry_bytes`: `an_inflate`, `an_bunzip` (libbz2 1.0.8) and `an_unlzma` (liblzma 5.4.5). Every stop on short input ends in `an_zfinish`, which keeps `file_size` bytes and checks the CRC.
- Large data lives in the image buffer once no AArch64 program can run again (`big_writer`, `an_bigalloc`): inputs from its start, records from its end.
- A decline must leave the status word 0: the frontend clears it. Debug declines with `XAX_ANDROID_WHY=1` after `build_android_program()` in the same process (it fills `DECLINE_SITES`). *(Superseded by W2, ADR-361: the Android builder is deleted.)*
- `test_xax_selfhost_android_records.agree` is the differential harness; seed its fuzz differently to search further.

### Other self-hosting records

#### B1–B4 (RISC-V backend) — 2026-10-03 (ADR-145)

- Rebuild `bootstrap/xax_riscv64_backend.xax` with `write_backend_store()` after any change to `xax_selfhost_riscv64_backend.py`. The views-profile front end (pass A2 in `_translate`) must mirror `_pointer_extents` and `_rewrite_borrowed_views` in `xax_riscv64.py`.
- B4 takes about 6 minutes under Unicorn: run `XAX_FIXED_POINT=1 python -m pytest tests/test_xax_selfhost_fixed_point.py`, or regenerate the evidence with `PYTHONPATH=src python benchmarks/bench_selfhost_fixed_point.py --write`.
- `run_riscv64_views` maps the input view at `0x20000000` and the output view at `0x40000000`, and passes them in `a0` and `a1`. Read the output with one bulk `mem_read`: reading word by word is quadratic for a 2 MB image.

#### ADR-320/ADR-321 evidence — 2026-10-21

- `benchmarks/full_selfhost_evidence.json` re-run on the compiler with DLL, accelerator and SPIR-V paths: C1 = C2 = C3 = `a8059c6d…` (15,451,493 bytes), 150 corpus cases with every generation agreeing, `rejection_exactness_gaps` empty. `python_free_seed_evidence.json`, `m14_selfhost_evidence.json` and the status blocks regenerated; B0-B6 still hold for the Linux x86-64 production compiler, and the whole-compiler blocker now lists only S15e.4-S15e.6, the raw images and the Windows legacy register path.

## JVM

### JVM and RISC-V targets — 2026-10-03 (ADR-112–ADR-114)

- Two architectures were added with zero kernel changes. Architecture 5, `jvm-classfile-v1`, lowers XAX directly to class-file bytecode in a deterministic JAR; it is EXECUTED on HotSpot 21 and the JVM row is at R2. Architecture 6, `riscv64-baremetal-raw-v1`, emits a raw RV64IM image; it is EXECUTED under Unicorn and the riscv64 row is at R1. Both pass the same differential corpus against the reference executor.
- MEASURED: JVM Collatz 1.04× `javac` kernel time, 1.51× class bytes. RISC-V Collatz 3.72× `clang -O2` emulated instructions, after a liveness-hull linear scan cut it from 15.9×.
- Repairs: OI-25/OI-26 evidence replays no longer depend on filesystem order or interpreter version; one stale code hash was re-pinned after execution; the wheel now packages `xax_web`, `xax_android_counter`, `xax_jvm`, and `xax_riscv64`.
- Regression here: 903 passed, 19 skipped, 1 failed (wheel needs Python ≥ 3.12).

### JVM R4 — 2026-10-04 (ADR-157)

- Re-measure with `PYTHONPATH=src:.:.. python -m benchmarks.bench_jvm_jsonmin --write` and `PYTHONPATH=src python benchmarks/bench_jvm_twin.py --write` from `compiler/`. They need `java`, `javac`, `jar`, and `kotlinc` on `PATH`; `kotlinc` 2.1.0 is the JetBrains release under `/opt/kotlinc` here.
- The jsonmin benchmark times each run through a small runner process. A child forked straight from the benchmark process inherits its ~1 GB Python heap in `ru_maxrss`.
- Backend invariants that the JVM tests guard:
  - every frame lists the same locals, and a slot is typed only if a value in it lives across a branch target;
  - a value left on the operand stack never feeds an edge or a copy, whose readers use its slot;
  - the generated `xax$ix`/`xax$cld1`/`xax$cst1` members throw the same `java.lang.Error` as the inline trap.

### JVM code size — 2026-10-05 (ADR-158)

- `_compile_method` runs a counting pass into a scratch pool, then the real pass. A `_KeepParameters` retry keeps a dead parameter's slot when reusing it would need a zero store before the parameter is read.
- Invariants that the JVM tests guard:
  - a value is evaluated at its reader only if it is pure, read once, in its own block, and not an edge argument or copy operand;
  - liveness charges such a tree's operands to its reader (`effective`);
  - aliases (`canon`) go through one-predecessor block parameters and repeated loads.
- `tests/test_xax_selfhost_riscv64.py::CrossTargetEncoderTests::test_encoder_lowered_to_the_jvm_agrees` is the largest JVM program in the suite. It caught both miscompiles found during ADR-157/158, so run it after any JVM backend change.


### JVM R6 — 2026-10-10 (ADR-257)

- `python -m benchmarks.bench_r6_xwc --write` needs `java` and GNU `wc` (Git Bash has coreutils 8.32); about 15 seconds. It rewrites both stores and the evidence; the tests in `test_xax_construct.py::XwcTests` fail if the request, the transaction, or the stores drift.
- Carrier on the JVM: the process entry returns only proof values (`proc`, `fs`, memory effects); exit through `jvm.exit_group`. Projection node numbers are function-wide, workspace handles count per block.
- XAX-MCP (`MrxSiN/XAX-MCP`, `compat.py`) should learn host contract minor 5 (Windows PE integer operations) and 6 (`jvm` construct platform).

### Handoff — 2026-10-22, JVM JARs in the driver (ADR-332, ADR-333, ADR-334)

- The driver dispatches `PATH_JVM` (10) to `jvm_program`.
  - `build_request` checks the JAR artifacts and sets `B_JVMEXE`.
  - The JVM image record uses the general layout `[1, 0, len, jar]` at `IMAGE_AT`.
- Capacity:
  - `xax_selfhost_typing.IN_EXTENT` is now `1 << 30`.
  - The x86-64 views backend's stream sits below the code, and the jumps and ranges share the code region.
  - A future growth of the driver may need these raised again. Rotate the seed in two stages when the pinned seed cannot verify the new store.
- Next:
  1. Re-run the evidence (`refresh_selfhost_store.py` per program, `bench_selfhost_x86_64.py --write`, `bench_full_selfhost --write`, `bench_python_free_seed --write`), then `generate_m14` and `xax_status_docs --write`.
  2. Re-run serially the tests that crashed under xdist.
  3. The JVM memory machinery, then S15e.6 Android packages.

## Android

### Android arm64-v8a direct shared object — 2026-10-01

- Production path: verified XAX -> existing register-resident AArch64 lowerer ->
  bounded direct Android ELF64 ET_DYN emitter. No LLVM, Clang, GCC, CMake,
  ndk-build, XAX runtime, or C/C++ runtime is in the production path.
- Target: `android-arm64-v8a-shared-v3`; ABI `android-aapcs64-c`; 16-KiB
  `PT_LOAD` alignment.
- Explicit exports only; explicit foreign imports only. No default `DT_NEEDED`.
- Current import implementation uses one GOT slot + `R_AARCH64_GLOB_DAT` per
  referenced foreign function and a local 3-instruction AArch64 thunk.
- libxposed native ABI fixture uses borrowed `NativeAPIEntries*` offsets 0/8/16
  and returns a local callback without allocation.
- JNI bootstrap fixture uses borrowed `JavaVM*`, loads `GetEnv` from the invoke table, and
  calls it directly with `BLR`; the local `JNIEnv*` output slot remains explicit
  semantic stack memory.
- JNI phase-1 platform package now exposes all Android public JNI 1.6 table slots
  (native slots 4..232 plus VM slots 3..7) through ordinary fixed-offset target
  operations. `JNIEnv*`, `JavaVM*`, IDs and reference classes use generic
  identity-qualified opaque ABI types; acquired local/global/weak-global refs
  carry linear owner proofs. Focused JNI evidence is
  `compiler/benchmarks/android_jni_platform_evidence.json`. Calls that may raise
  now thread a linear `clean` -> `maybe-pending` proof; ordinary safe JNI calls
  reject `maybe-pending`, and the supported explicit `ExceptionClear` policy
  restores `clean`. Nullable/non-null reference identities are distinct for the
  bounded mixed-pack path, but runtime null refinement/construction and successful
  thread-attach state are still open semantics.
- Structural evidence/tests are authoritative for this host. Android `dlopen`
  validation remains to be run on a real arm64 device/emulator using
  `compiler/integration/android/validate_on_device.sh`.

### Android direct managed-artifact progress — 2026-10-01

- A content-addressed Android UI target/platform carrier is now authoritative for
  the first Activity fixture: Activity/listener descriptors, initial `XAX` text,
  and click `Clicked` text are semantic identity, not compiler-only configuration.
  Lowering the same carrier is byte-deterministic. A click-text-only semantic edit
  changes only the listener DEX; the Activity DEX remains byte-identical.
- Direct DEX 039 now synthesizes a real bounded managed UI path. `onCreate(Bundle)`
  is 28 code units and performs `super`, one `Button` allocation, initial text, one
  listener allocation/registration, `setContentView`, one native lifecycle callback,
  and return. The Activity DEX is 1,236 bytes.
- The generated listener click path is 11 code units: `check-cast` clicked `View`,
  `setText("Clicked")`, one private native XAX callback, return. It emits zero
  click-time allocations and no reflection machinery; listener DEX is 764 bytes.
- One 17,352-byte AArch64 ELF exports both canonical JNI callbacks with zero imports,
  `DT_NEEDED`, or relocations.
- Direct binary manifest, deterministic aligned APK packaging, and direct APK v2
  RSA/SHA-256 signing remain implemented. Both unsigned and signed APKs are ordinary
  M10 build-request artifacts. Signed publication requires an explicit package/profile
  `SIGN` capability scoped to the certificate SHA-256 plus an ephemeral build effect
  carrying private RSA material; private material is absent from semantic stores,
  provenance, and build keys. Current signed structural fixture:
  `compiler/benchmarks/android_minimal_activity.apk` (**35,413 bytes**), containing
  `classes.dex`, `classes2.dex`, and the native library. `minSdk=28`, so the fixture
  requires no multidex support runtime on ART.
- Direct class/JAR/API-version import, JNI loader-domain identity, linear reference
  ownership, exception state, exact descriptor-driven member calls, narrow integer
  `jvalue[]` packs, and bounded `jlong`+strong-reference packs remain as previously
  documented.
- Real Android install/ART/lifecycle/render/click/JNI execution **EXECUTED and
  PASSED** on 2026-10-02 via `validate_activity_apk.sh` (3 cold runs, exit 0) on
  Pixel 8 Pro `google/husky/husky:17/CP3A.260905.009/16091614:user/release-keys`
  (SDK 37, arm64-v8a). Evidence: v2 signature accepted; ART dexopt
  `status=PERFORMED`, filter `verify`, no verifier rejections; nativeloader loaded
  `lib/arm64/libxaxapp.so` `: ok`; `am start -W` `Status: ok` (cold TotalTime
  394/275 ms); initial `XAX` text rendered; tap rendered `Clicked`; process alive
  after both JNI callbacks; no crash-buffer entries. gfxinfo: 122 frames, 2 janky.
  This covers only the minimal Activity fixture; libxposed runtime remains UNEXECUTED.
- Resource-table emission, optional Application/Service/BroadcastReceiver synthesis, current modern libxposed metadata, generated `XposedModule`, and bounded API-102 managed hook installation/mutation are implemented structurally. Separate canonical profiles cover pass-through, zero-argument result replacement, one-String argument replacement, and combined argument-then-result replacement. `compiler/benchmarks/android_libxposed_combined_evidence.json` records the most complete profile: a 34,347-byte deterministic module APK; one install-time `Class[1]` plus one Hooker allocation; and a 20-code-unit interceptor with one explicit `Object[1]` hot allocation, one `proceed(Object[])`, original-result capture, and constant result replacement. Runtime libxposed execution remains UNEXECUTED.
- Retained HookHandle/manual-unhook semantics are now implemented structurally as a separate `retained-manual-unhook` lifetime. The process profile remains field-free and its Hooker bytes are unchanged. `compiler/benchmarks/android_libxposed_unhook_evidence.json` records the retained field/store and 11-code-unit `xaxUnhook()` shape; actual framework unhook remains UNEXECUTED.
- Explicit libxposed deoptimization is now a separate canonical `best-effort` policy. It reuses the exact `Method` resolved for the companion hook, emits one API-102 `deoptimize(Executable)` before `hook`, adds zero allocation, and does not alter Hooker bytes. `compiler/benchmarks/android_libxposed_deopt_evidence.json` records a 1,956-byte module DEX and 43-code-unit package-ready path; actual ART deoptimization success remains UNEXECUTED.
- Explicit module-service semantics cover generated direct wrappers for framework name/version, remote preferences, remote file listing, and remote file open with `propagate` failure policy. `compiler/benchmarks/android_libxposed_services_evidence.json` records a 1,664-byte module DEX; every selected wrapper is five code units and emits no allocation.
- Remote resources now have separate capability-aware carriers. `libxposed-remote-preferences-v1` tests `PROP_CAP_REMOTE` before acquisition and exposes only direct boolean/int/long/float/String/contains reads; no Editor/write path is generated. `compiler/benchmarks/android_libxposed_remote_preferences_evidence.json` records a 34,289-byte APK and 2,144-byte managed DEX with a 16-code-unit acquisition gate plus six 5-code-unit read helpers. `libxposed-remote-files-v1` applies the same null-on-unsupported/propagate-on-supported-failure policy to list/open; `android_libxposed_remote_files_evidence.json` records a 34,289-byte APK and 1,428-byte managed DEX, with both helpers at 16 code units and zero emitted allocation. Runtime capability/service behavior remains UNEXECUTED.
- Bounded API-102 hot reload is implemented as `single-retained-hook-id-guarded-atomic-replace`, legal only for one Java entry and one `retained-manual-unhook` generated hook. Metadata adds `autoHotReload=true`; initial hook installation sets stable ID `xax.primary` and stores the target/app ClassLoader from `PackageReadyParam`. `onHotReloading` is an 11-code-unit path that rejects reload before target readiness or saves only that host-owned ClassLoader through `setSavedInstanceState`. `onHotReloaded` is a 51-code-unit path that restores the loader, checks for an empty old-handle list, validates `HookHandle.getId()` against the declared ID, skips absent/mismatched transfer state, then creates one new Hooker, performs one atomic `replaceHook`, and stores the returned handle. It emits no unhook/install gap, target reflection, array allocation, module-defined saved object, or hidden serialization runtime. `compiler/benchmarks/android_libxposed_hot_reload_evidence.json` records a 34,347-byte APK and 2,920-byte managed DEX; Hooker bytes are unchanged. Runtime saved-state and hot-reload behavior remain UNEXECUTED.
- *(2026-10-06, ADR-178: run `compiler/integration/android/vector/validate_vector_runtime.sh` on a rooted arm64 device with Zygisk and Vector v2.2+; it automates this and 26 further checks.)* Exact next implementation dependency: execute the paired controlled target/module on a compatible Android + current libxposed API-102 environment and record module discovery, package-ready delivery, argument/result mutation, retained-handle behavior, explicit unhook/idempotence, deoptimization return, PROTECTIVE exception behavior, capability-gated preferences/files, saved target-ClassLoader transfer/rejection behavior, stable hook-ID transfer/mismatch behavior, hot-reload callback delivery and replacement atomicity, process survival, latency, and ART/XAX-attributable allocations. If that environment remains unavailable, the next bounded compiler-side gap is multiple retained hooks keyed by unique API-102 IDs, followed by explicit package/process and external-resource cleanup/migration; preference writes/listeners and ParcelFileDescriptor consumption remain separate later contracts.

### Android counter upgrade and emulator notes — 2026-10-04 (ADR-153, ADR-154)

- Host setup for the full suite is in `README.md` (Getting started). The API 30 `google_apis` x86_64 emulator image with ARM translation is the only route to an `adb` target on a host without `/dev/kvm`; see `compiler/integration/android/README.md` for the watchdog, ANR, and attach-timeout problems and their workarounds.
- `python -m benchmarks.android_counter_app --device` records a device run of the committed counter APK (target identity, `hardware` flag). Only an EXECUTED run of the same APK hash is carried forward; rebuilding the APK resets it to UNEXECUTED.
- `python -m benchmarks.bench_android_counter_twin --device` is the R4 harness for the Android row: cold start and PSS of XAX against the Java + NDK twin. It counts only on arm64 hardware; the matrix must not cite an emulator run for performance or memory.
- Next for the Android row: the counter on a device (R3), the twin comparison on hardware (R4 sizes are already MEASURED), and write-then-rename persistence if torn writes matter. *(Later the same day the counter passed on an emulator, so the row is R3; see ADR-155.)*

### Android retained-hook identity — 2026-10-05 (ADR-171)

- Stable API-102 IDs now belong to hook-installation semantics. Hot reload requires its ID to match the retained installation; process-lifetime hooks cannot carry an ID. Legacy ID-free installation CIDs are preserved.
- `benchmarks.bench_android_libxposed_hot_reload` regenerates the structural fixture. APK and DEX bytes remain unchanged; semantic/build roots change because the previously implicit ID is now declared.
- Next compiler slice: admit multiple `(adapter, retained installation)` pairs, reject duplicate IDs in the build closure, and replace each transferred old handle by ID. Runtime execution still takes precedence when a compatible libxposed device is attached.

### Android arm64 hardware R4 — 2026-10-05 (ADR-172)

- Device: Pixel 8 Pro, Tensor G3, Android 17/API 37. The committed counter APK passes the lifecycle/persistence oracle natively; evidence is in `android_counter_evidence.json`.
- `bench_android_counter_twin.py --device`: 16 tracked cold starts per arm, XAX 227.0 ms vs Java + NDK 223.5 ms (`1.016×`); median PSS 112,862.0 vs 113,411.5 KiB. Android is now R4 for this workload.
- Windows reproduction uses NDK `28.2.13676358`, build-tools `37.0.0`, `android-37.0`, and the host-portable `_llvm`/`_sdk` lookup in `bench_android_ndk_twin.py`. libxposed requires a compatible framework installation.

### Android platform contracts on hardware — 2026-10-05 (ADR-173)

- `integration/android/validate_platform_contracts.sh` now runs from Git Bash with the Windows r28c NDK. It keeps Windows local paths for `clang.exe`/adb while preventing MSYS conversion of `/data/local/tmp`.
- Pixel 8 Pro printed `XAX_PLATFORM_RUNTIME_OK file=1 thread=1 socket=1`; `android_platform_runtime_probe_evidence.json` records native arm64 hardware execution.

### Android hardware follow-up (2026-10-07, ADR-197, ADR-198)

- Device setup: rooted Pixel 8 Pro over wireless adb (KernelSU 3.1.2, Zygisk Next, Vector v2.2). With more than one device attached, set `ANDROID_SERIAL`. Windows tools: SDK build-tools 36.0.0, NDK 28.2, `android-36`, Temurin 17. The libxposed AAR is `XAX_LIBXPOSED_AAR` (pinned SHA-256).
- Vector harness: `python integration/android/vector/vector_harness.py` from `compiler/` (heap oracle by default). Nine checks remain UNEXECUTED because JDWP attach aborts Vector-hosted ART on API 37. Re-test `--oracle jdwp` after a Vector or ART update.
- ART layers on hardware: `XAX_ART_DEVICE=1 python -m benchmarks.bench_android_art_verify` / `bench_android_art_execute`.
- R4: `python -m benchmarks.bench_android_counter_twin --device` (about 15 minutes; the phone must be on AC power with Battery Saver off). Next: more starts per pass to bound the drift, and a Kotlin arm if Android code size matters.
- The ART execute stand-in still never calls the hot-reload callbacks; only Vector exercises them.

### Android managed classes for AutoHead (2026-10-07, ADR-199)

- New Android callbacks: declare an `AndroidManagedClass` (`xax_android_managed.py`), export one function per method named by `jni_short_native_symbol(class, "xax<Name>")`, with ABI `(JNIEnv*, borrowed this, args...)`. Use `android_arm64_shared_general_target()` when the export needs comparisons or the other general operations. Fixture and device oracle: `benchmarks/bench_android_managed.py --device` (needs `ANDROID_SERIAL`; the phone must be unlocked; media volume is restored with VOLUME_DOWN because `volume --set` is ignored on this build).
- Next for AutoHead, in dependency order: (1) execute an XAX graph that calls SDK members over JNI on the device (construct `SurfaceView`, `getHolder().addCallback(new SurfaceCallback())`); (2) uses-permission/feature entries in the manifest carrier; (3) exact JNI `float` carriers (MotionEvent coordinates); (4) NDK imports for `AMediaCodec`/`ANativeWindow_fromSurface` and AAudio, which avoid JNI on media hot paths; (5) services and receivers in the managed-class profile.

### Android platform capability contracts (2026-10-08, ADR-202 to ADR-204)

JNI `F`/`D` are exact, the managed-class APK takes an `android-platform-declarations-v1` carrier, and `xax_android_platform` plus `xax_platform.posix_async_api` give ownership-typed NDK/POSIX contracts and an SDK capability table that the managed build enforces. Per-capability status: `docs/ANDROID_PLATFORM_CAPABILITIES.md`. Everything is STRUCTURAL. Next, on the authorized device: run a managed APK that forwards `onTouchEvent` and reads `getX`/`getY`, a SurfaceHolder callback that acquires and releases an `ANativeWindow`, an AMediaCodec decode loop, an AAudio output stream, and an RFCOMM connect/close; then close OI-47's gaps.

### Android cold start and AArch64 on hardware — 2026-10-10 (ADR-253, ADR-254)

- Android R4 is blocked by a framework-bound tie, not by XAX code: re-runs of `bench_android_counter_twin --device` need about 40 minutes and every arm stays within ±2.5%. Do not expect a code change in the app to move it; a workload whose own work is visible (as `jsonmin`) is where the backend shows.
- Device runs on Windows: put `adb` and a JDK on `PATH`, set `ANDROID_NDK_HOME`, `ANDROID_BUILD_TOOLS`, `ANDROID_JAR`, `KOTLIN_HOME`, and `RUSTC`, and `MSYS_NO_PATHCONV=1` in Git Bash. `XAX_AARCH64_ADB=1` runs the AArch64 Linux runtime tests on the device; `simpleperf stat -e instructions:u` and `simpleperf record --sort vaddr_in_file` work on it from `adb shell` (user-mode events only). The XAX image has no symbols: wrap it with `.inst` words to disassemble with the NDK's `llvm-objdump`.
- Next for Linux AArch64: a second hardware workload (`chains` has no AArch64 build yet; `filestat` needs zlib through glibc's loader, absent on Android, so a static zlib-free variant or a glibc host is needed), floats and aggregates on the register path, and an R5 maintenance record. Next for Android: keep the cold-start evidence current; R4 there needs a start-up path the app controls.
- With several devices on `adb`, set `ANDROID_SERIAL` for every harness. `android_jsonmin --output PATH` writes a run on another device or core beside the cited file. 32-bit ARM devices (`armeabi-v7a`, e.g. OnePlus One) cannot run any XAX artifact: there is no ARM32 target.

### Android R5 maintenance — 2026-10-10 (ADR-255)

- `python -m benchmarks.bench_r5_android_counter --write` (one device on `adb`, `ANDROID_NDK_HOME`): about 15 minutes. Android cannot derive R5 before R4; the record is in place for when it does.
- Structural edits: one insertion per anchor and one mutation per node, and a deletion sees its own generation's uses, so plan a structural change as several small transactions. A machine-target change is refused by the workspace on purpose.

## Windows

### 2026-10-27 — Native Windows seed distribution (ADR-335)

`compiler/bootstrap/windows` pins the existing XAX native alias-index compiler executable and its original
canonical source revision. `compiler/integration/windows_helpers/hash_request.xax` is a native-verified build
request for the unchanged BLAKE3 host. Its verify/resolve/build path runs with the native seed and no interpreter
bootstrap. Application source remains outside XAX. The seed's own source still declines native build; no B/R
promotion or self-build fixed point is claimed. See the seed contract and evidence for the exact limits.

### 2026-10-27 — Native Windows consumer requirements

The Windows checkout was fast-forwarded to remote `main` after preserving its earlier local state in the stash
`Preserve pre-sync Windows checkout 2026-10-27`; `feat/native-construct` remains intact. No compiler semantics,
canonical compiler state, replacement levels or bootstrap milestone claims were changed.

`docs/proposals/native-windows-workspace.md` records the native-only construction/seed gap and the smallest
host-independent verified-candidate/query requirements. The recovered Windows compiler can edit/verify/build
small new graphs but declines the current driver store. Native `edit` output must be verified before a consumer
publishes it: an invalid add candidate was accepted as an edit output and then rejected by native verification.
The proposal is not an implemented contract. No interpreter bootstrap or other-language replacement was added.

### Windows x86-64 R2 — 2026-10-05 (ADR-170)

- `xax_platform.win32_thread_api()` owns the bounded thread package: Win64 code-entry type, linear thread-handle resource, `CreateThread`, `WaitForSingleObject`, `GetExitCodeThread`, and `CloseHandle`.
- `win64-c` foreign entries are direct function addresses because the XAX Windows convention is already Win64. Keep them pure: proof parameters/results reject.
- Reproduce current evidence from `compiler/` with `PYTHONPATH=src:. python -m benchmarks.bench_windows_pe_hosted`; the thread artifact must exit 39 and the hosted fixture 1339.
- Next Windows work: file I/O plus a practical application for R3, then a Windows-host C + non-C runtime-bound comparison. PE exports, unwind/PDB/TLS, sockets, and float/aggregate allocator convergence remain open.

## Replacement levels and performance

### Replacement levels v3 — 2026-10-08 (ADR-207)

R4 = leadership (≤ 0.9999× the fastest non-XAX median, significant); R5 = autonomous maintenance; R6 = XAX-only application. JVM is R4, Android is R3. Next task is U2 (`XAX_IMPLEMENTATION_ROADMAP.md`): re-run the Linux workloads with raw samples (U2.1), then optimize toward ≤ 0.9999× (U2.2), then the Android re-run with a Kotlin arm (U2.3). Items in "Exact next task" that cite the 1.05× target are superseded by this section.

### Linux R4 progress — 2026-10-08 (ADR-208)

`filestat` and `jsonmin` lead clang (0.882x, 0.968x); `chains` ties rustc (0.984x, not significant), so Linux stays R3. Next for R4: `chains` (look at the walk loop: `found + 1` is recomputed every step, extra moves; memory latency dominates), then the Android re-run with a Kotlin arm (U2.3). Profile with `valgrind --tool=callgrind --dump-instr=yes` on the image; XAX images have no symbols, so group costs by address.

### R5 record — 2026-10-08 (ADR-209)

JVM is R5 for one cycle (`benchmarks.bench_r5_maintenance`). Next for R5 breadth: a structural edit (insert/delete nodes) and an interface change maintained the same way, and a second platform row (Linux x86-64 `jsonmin` after its R4). Next level: R6 (U2.5), a complete application whose logic, tests, and build definitions are all XAX.

### R6 groundwork — 2026-10-08 (ADR-210)

New applications are created with `xax_construct.construct` (one request) and then changed only through workspace transactions on the committed store. `xb64` is the first; rerun its record with `python -m benchmarks.bench_r6_xb64`. For an R6 row, the row also needs R4 and R5: Linux needs `chains` to lead; the JVM has R5 but no XAX-only application (the carrier has only the Linux platform surface).

### Linux R4 — 2026-10-08 (ADR-212)

Linux x86-64 is R4 (§15.33). Next for this row: an R5 maintenance record (`benchmarks.bench_r5_maintenance` is JVM-only; add a Linux variant with a before/after benchmark), after which `xb64` (R6 evidence, ADR-210) can lift it to R6. Keep `jsonmin`'s margin in view: re-run all three after any backend change and report the result whatever it is.

### Linux R6 — 2026-10-08 (ADR-213)

Linux x86-64 is R6 on the validator's rules. What would make it robust: R4 re-runs on another host (`jsonmin`'s margin is small), a maintenance cycle with a structural edit, and an XAX-only application larger than `xb64`, ideally built by an independent agent.

### Universal-replacement upgrade — 2026-10-02

- Normative: `XAX_SPEC.md` §21 (replacement definition, R0–R6, evidence labels, kernel admission rule, model lowerings, platform classes, containers, foreign import, libraries, observability) and explicit document precedence in §1. ADR-074–ADR-078; OI-32–OI-36; `XAX_CONFORMANCE.md` §22; `XAX_BENCHMARKS.md` §15; roadmap U1; architecture v0.2 (§35–§47).
- `XAX_REPLACEMENT_MATRIX.json` is machine-checked: `compiler/src/xax_replacement.py` derives each row's level from cited evidence; `tests/test_replacement_matrix.py` rejects overclaims. Update a row only with an existing evidence path.
- U1.2a EXECUTED: x86-64 heap views (checked dynamic heap array round trip; OOB traps). U1.4 WASI EXECUTED under Node (`wasi_command_evidence.json`). ADR-079 (pointer-free memory frontiers), ADR-080 (WASI), OI-37 (pointers in memory).
- U1.1 EXECUTED: direct PE32+ hosted executable with kernel32 imports (`xax_pe.py`, target `x86_64-windows-pe-v1`, `xax_platform.win32_kernel32_api`, evidence `compiler/benchmarks/windows_pe_hosted_evidence.json`). Process exit must be an explicit `ExitProcess` call.
- U1.3 EXECUTED/MEASURED on Linux x86-64 (ADR-084–ADR-089, OI-38–OI-40, conformance §22 item 11, benchmarks §15.1). It adds integer completion (operations 67–72), `linux-x86_64-syscall-v1`, `sysv-x86_64-c`, and static plus explicit-loader ELF64 executables (`xax_linux.py`, `xax_elf.py`) whose entry is the XAX entry function with an explicit `exit_group`. A separate Linux register allocator (`xax_x86_64_regalloc.py`) is differentially validated. The `filestat` workload (`compiler/benchmarks/linux_filestat.py`) runs at 0.95–1.14× `gcc -O2` and 1.41–1.82× `clang -O2`, with a 3,560-byte artifact; the Linux row is at R2.

### Multi-language performance rule and x86-64 optimization — 2026-10-03 (ADR-147, ADR-148)

- Rule (`XAX_BENCHMARKS.md` §15.0): every CPU/native runtime comparison includes optimized C/C++ and an implementation outside C/C++ (Rust twins in `compiler/benchmarks/rust_twins/`); XAX meets the target at ≤ 1.05× the fastest valid median. The Linux harness interleaves rounds with a rotating arm order and records `time_ratio_vs_fastest` / `performance_class`. The matrix validator rejects a competitive verdict whose results lack either.
- Result (§15.14): `filestat` 1.017× (clang fastest), `chains` XAX `soa` arm fastest, `jsonmin` 1.029× (clang fastest). Linux x86-64 row is R4 within that scope.
- Compiler: range facts with edge refinement, widening, and narrowing remove proven checks; SIB-scale and RMW folding; compare-with-memory; value and branch bit tests; loop pass-through slots; hoisted wide constants; callee-saved registers across calls (SysV saves rbx/rbp/r12–r15 only); lowering view `xax_inline.py` (leaf inlining, merging, jump threading, pack and store-truncation folding, DCE, innermost-loop-first layout).
- Environment for the full suite (this container): `pip install unicorn pytest pytest-xdist vulkan setuptools`; apt `qemu-user qemu-user-static qemu-system-arm gcc-aarch64-linux-gnu libc6-dev-arm64-cross spirv-tools glslang-tools mesa-vulkan-drivers libvulkan1 wine64 mingw-w64 busybox zlib1g-dev e2fsprogs unzip`; arm64 `libz.so.1` copied into `/usr/aarch64-linux-gnu/lib`; `python compiler/integration/android/make_android_root.py` for `/opt/android`; Rust via rustup. Run with `PYTHONPATH=src:.:..` from `compiler/`: 1,059 passed, 4 skipped (Windows host and physical Android device only). Debian's patched setuptools fails the wheel test; install `setuptools` with `pip install -U --ignore-installed setuptools wheel`.

### Universal-replacement continuation — 2026-10-02 (ADR-102, ADR-103)

- ADR-102: C can call pure XAX functions. The calling convention is part of the code-address type, and x86-64 generates a 20-byte SysV adapter for each such function. `sysv-x86_64-c` imports now take and return SSE-class scalars. EXECUTED with libc `tsearch`/`tfind` and libm. OI-40 remains open for aggregates, stack arguments, and variadics; OI-42 opened for effectful callbacks.
- ADR-103/104: the browser target with generated host pages and XAX click entries. EXECUTED in headless Chromium; the browser row is at R2. OI-43 opened and closed.
- Host: Linux x86-64 with gcc, clang, node 22, and Playwright Chromium. No Wine and no QEMU, so PE and AArch64 rows could not be re-executed here.
- Regression: identical failure set before and after (2 failures and 27 errors, all host or dependency bound: no pytest, Windows/Wine, or wheel build).

### Linux AArch64 — 2026-10-03 (ADR-123)

- `xax_linux_aarch64.py`: `aarch64-linux-elf-exec-v1`/`-dynexec-v1`, syscall and C-import thunks, `e_entry` stub. `benchmarks.linux_filestat.build_filestat_program("aarch64")` builds the same graph for it. Host setup: `apt-get install qemu-user gcc-aarch64-linux-gnu libc6-dev-arm64-cross`; for `filestat`, copy an arm64 `libz.so.1` (Ubuntu ports `zlib1g_*_arm64.deb`) into `/usr/aarch64-linux-gnu/lib/`.
- Fixed duplicate `_cset` in `xax_aarch64.py` (frame-path compares were wrong). Frame slots are liveness-shared only on the Linux identities; extending this to Android/bare metal changes committed artifacts and needs their evidence re-run.
- Next for this row: AArch64 register path for memory, logic, and division (the 6.6×), then a hardware run (OI-44).

### jsonmin — 2026-10-03 (ADR-126)

- `benchmarks/jsonmin.py` builds the program (`build_jsonmin(arch)`), states the contract (`reference_jsonmin`), and measures it (`python -m benchmarks.jsonmin --write`). `src/xax_structured.py` is the construction helper; call `drop()` on a linear token a node consumes, or it rides later edges twice (`RESOURCE-LINEAR-CONTINUATION`).
- To reach R4: keep parser state in registers instead of the context view (pass position and output length as scalars and return them packed), prune dead names at joins in `Proc`, and read straight into the input view (a `pointer_rebase` window instead of the chunk copy).

### C header import — 2026-10-03 (ADR-127)

- `import_c_functions(headers, soname, names, abi=..., overrides={...}, flags=[...])`; use `.function(name).inputs/.outputs` for node types and `.objects` for the store. POSIX names need `flags=["-D_GNU_SOURCE"]` (the importer parses as C11).
- Next: by-value struct ABI classification (OI-40) to import struct returns; typed argument packs for variadics; an executed program over the Android classfile importer (closes OI-32 together with the token comparison).

### Static linking — 2026-10-03 (ADR-129)

- `compile_board_image(..., objects=[...])`; compile C with `benchmarks.board_linked_c.CFLAGS` (`-fno-pic -fno-common -ffreestanding -fno-asynchronous-unwind-tables`).
- Next: archive member selection, x86-64 relocations so Linux static profiles can link C, and calls from linked C back into XAX (code-entry addresses through `externals`).

### Next steps: benchmarks below the 1.05× target — 2026-10-05

Every current result (superseded sections excluded) with XAX above 1.05× the fastest valid arm. Time misses come first, then size misses. Each item is a next step: profile, optimize, and rerun the full comparison (§15.0), without changing the workload or dropping a faster competitor.

**Run time (or its emulated proxy):**
1. **RISC-V RV64IM, `sum_to`** (§15.9, `riscv64_twin_evidence.json`): 1,216× clang `-O2` emulated instructions (17,030 vs 14). Clang turns the loop into a closed form; XAX runs it.
2. **AArch64 Linux `filestat`** (§15.10, `linux_aarch64_filestat_evidence.json`): 7.18× `aarch64-linux-gnu-gcc -O2` qemu wall time (0.513 vs 0.072 s). The frame path keeps every value in memory; the register path (ADR-110) does not cover this workload. *Done (ADR-168, §15.20): now the fastest arm, at 0.767× gcc and 0.924× clang.*
3. **SPIR-V Collatz** (§15.11, `spirv_compute_evidence.json`): 6.88× glslang dispatch time on llvmpipe (74.3 vs 10.8 ms). The dispatch-loop lowering blocks vectorization; structured lowering of reducible CFGs is next.
4. **RISC-V RV64IM, `collatz`** (§15.9): 3.72× clang `-O2` emulated instructions. No compare/branch fusion or copy coalescing yet.
5. **JVM direct emission vs the native-bridge arm** (§15.19, `jvm_strategies_evidence.json`): XAX's own native-plus-JNI arm runs `jsonmin` in 0.68× the direct class's process time, so the direct arm is 1.47× it. Direct emission still beats `javac` (0.90×) and `kotlinc`. The gap is the 256 MiB entry thread and HotSpot interpreting before JIT. This is an XAX-vs-XAX comparison, outside §15.0a's `javac`/`kotlinc` baselines.

Items 1–4 are emulated or software-device results. They are not hardware performance evidence (§23.17), but they are the gaps those backends must close before a hardware run.

**Code size:**
6. **RISC-V code bytes** (§15.9): `sum_to` 2.93×, `collatz` 3.23× clang `-O2`.
7. **Windows PE executable bytes** (§15.6, `windows_pe_c_wine_evidence.json`): 1.82× MinGW-w64 `-O2` (757 vs 416). gcc inlines and constant-folds `sum_to(10)` and the dispatch table; XAX does that work at run time. Wall time under Wine is 1.006×, but it is start-up bound.
8. **SPIR-V module bytes** (§15.11): 1.81× glslang (3,132 vs 1,732).
9. **JVM `jsonmin` program class** (§15.18): 1.49× `javac` (5,575 vs 3,730 bytes). It is 0.99× `kotlinc`. The rest of the gap is the program's shape: an inlined parser, packed results, and a checked view per access.
10. **Android native callbacks** (§15.15): `xaxOnCreate` 1.33× and `xaxOnClick` 1.27× the NDK twin (128/168 vs 96/132 bytes). *Done (ADR-169, §15.21): 96/128 vs 96/132 bytes.*
11. **Android DEX bytes**: counter app 1.19× (§15.15) and minimal Activity 1.17× (§15.7), from one DEX per class, an edit-locality choice.
12. **Linux x86-64 `jsonmin` artifact** (§15.14): 1.07× clang `-O2`'s stripped dynamic binary (15,631 vs 14,552 bytes). It is static, with no libc. Time meets the target (1.029×).

**Not yet measurable against a baseline** (unknown, not passing):
- WebAssembly, WASI, and the browser: no Emscripten/Rust/wasi-sdk run.
- Android start-up and memory: *done on Pixel 8 Pro (ADR-172, §15.23); XAX is 1.016× the Java + NDK twin's cold-start median with lower median PSS.*
- Windows: no run-time-bound comparison on a Windows host.
- .NET, Apple, RTOS/MCU, and BSD: no container yet.

**Within 1.05×, for reference:**
- Linux x86-64: `filestat` 1.017×, `chains` 1.000×, `jsonmin` 1.029× (§15.14).
- JVM: `jsonmin` 1.000× vs `javac`/`kotlinc` (§15.18) and Collatz 0.91× `javac`.
- Android arm64: counter cold start 1.016× Java + NDK, with 0.995× median PSS (§15.23).

`chains`' other XAX link representations are slower: record links 1.185×, `pointer_rebase` 1.639×, checked index 2.119×. They are alternative encodings; the struct-of-arrays arm is the one that meets the target.

### Shared edit grammar (2026-10-08, ADR-200)

The per-request edit-form help is now optional in the normal protocol. `edit_grammar()` is the complete, request-independent carrier grammar, and `edit_grammar_id()` is its identity. A client sends the grammar once as shared context, and `session.instructions(shared=ID)` then adds nothing per request. A stale ID rejects, and acceptance rules don't change. The protocol is specified in `docs/09_AI_PROTOCOL.md`.

The full grammar is about 1 KB, larger than the filtered help; it pays off when a client keeps one session for several requests or caches its context.

### Linux AArch64 R5 and R6 — 2026-10-10 (ADR-258)

- `python -m benchmarks.bench_r5_maintenance --row=linux-aarch64 --write` needs one AArch64 device on `adb` (`ANDROID_SERIAL` with several), `XAX_AARCH64_ADB=1`, and `ANDROID_NDK_HOME` (status helper and `runner.c`); about one minute. The default pin (`XAX_JSONMIN_CPU_MASK=100`) is a Pixel 8 Pro core.
- `python -m benchmarks.bench_r6_xcksum --write` deploys to every attached device whose `uname -m` is `aarch64` (or `XAX_R6_SERIALS`); about 25 seconds for two phones. The oracle is the device's toybox `cksum`.
- Put the SDK `platform-tools` directory on `PATH`; the harnesses call `adb` by name.
- XAX-MCP (`compat.py`) should learn host contract minor 7 (`linux-aarch64` construct platform).

## Other targets

### SPIR-V / Vulkan — 2026-10-03 (ADR-124)

- `xax_spirv.py` (compiler + `run_spirv_kernel` harness + `reference_dispatch`), kernels in `benchmarks/spirv_kernels.py`. Host setup: `apt-get install mesa-vulkan-drivers libvulkan1 spirv-tools glslang-tools` and `pip install vulkan`. Keep nested Vulkan create-info structs in named variables: inline temporaries in the bindings dangle (`VK_ERROR_UNKNOWN` at pipeline creation).
- Next: structured lowering for reducible CFGs (the 6.9×), floats, then an XAX host program that drives Vulkan through `sysv-x86_64-c` imports (R2), then a physical GPU (OI-34).

### Board packages — 2026-10-03 (ADR-128)

- `xax_board.py` (package, image, `run_board_image`), workload `benchmarks/aarch64_virt_board.py`. Host: `apt-get install qemu-system-arm`; QEMU needs `-net none` (no EFI ROMs installed).
- Next: static storage shared between handler and reset (a board RAM region as a declared heap view), linking foreign objects (R2), a second board (RISC-V `virt` needs RISC-V memory operations first), DMA with the OI-07 states.

## Compiler engineering

### Host integration contracts — 2026-10-08 (ADR-222 to ADR-225)

- `xax_native.verify_component_store` memoizes component-store verification in `XAX_NATIVE_CACHE`. Set `XAX_NATIVE_REVERIFY=1` when evidence must show the verifier running on component stores.
- `xax_construct` accepts `linux.startup.*`. `xax_linux.process_contract()` and `xax_contract` are the versioned host surface: when one of their names or clauses changes, bump `HOST_CONTRACT_MINOR` or the identity, and tell XAX-MCP (`MrxSiN/XAX-MCP`, `src/xax_mcp/compat.py`).
- Wide checked loads on byte views (proposal P4 from XAX-MCP) are not implemented: they would change the checked-access rule in the verifier, the XAX-hosted typing program, and every backend, which needs its own decision.

### Lazily zeroed component views — 2026-10-09 (ADR-248)

- Allocate any view of 1 MiB or more with `xax_native.zeroed_array(element, count)`, never `(element * count)()`; keep the returned array (it owns its mapping). Contents start zero and are never re-zeroed between calls, exactly as before.

### One-call BLAKE3 up to 16 MiB — 2026-10-09 (ADR-249)

- Regenerate the hash store with `XAX_BLAKE3_PYTHON_HASH=1 PYTHONPATH=src python -c "import xax_selfhost_blake3 as m; m.write_hash_store()"`: the running hash image was lowered for the old extent and traps on larger inputs, so build it on the Python driver.
- When only one helper store changes, `PYTHONPATH=src python benchmarks/refresh_selfhost_store.py <module> --write` re-executes that program's entries in both self-hosting evidence files.

### Fast first start: `xax_native.prepare` — 2026-10-09 (ADR-250)

- Hosts: call `xax_native.prepare(parallel=True)` once (install or start-up) before the first verification; it returns per-component status and timings and never raises on fallback. Sequential `prepare()` loads the components into the calling process instead.
- A new XAX-hosted component that verification loads goes into `PREPARE_COMPONENTS`, `_load_component`, `_STORE_NAMES`, and a stage in `_PREPARE_STAGES` (give it an opt-out in `_PREPARE_OPT_OUTS` if other components could load it while being lowered).
- Write cache files only with `xax_native.cache_write`.

### Compiler fast paths — 2026-10-02

- Fixed import-time `NameError` (`AARCH64_GENERAL_OPERATIONS` referenced `Operation` before definition) that broke every import of `xax_compiler`.
- Wheel `py-modules` now includes `xax_android_components`, `xax_libxposed`, `xax_resources` (previously lazily imported but not packaged).
- Store/verify/lower/workspace fast paths; generated code and M14 evidence unchanged. Numbers: `XAX_BENCHMARKS.md` "Compiler-latency fast paths".
- Five identical backend `_resolver` copies replaced by `xax_compiler.store_resolver`.
- Pre-existing failures, not caused by this change (both reproduce on pre-edit bytecode): `test_stack_memory_executes_natively` pins a stale code SHA-256 (43-byte code still executes correctly); `test_float_descriptor_is_not_accepted_semantics` now rejects with `XAX.CANON.TRAILING_BYTES` instead of `XAX.TYPE.FORM` since float types became form 7. Four test modules import `pytest`, which is not installed here.
- Self-hosting reality check: the M14 hosted compiler is four XAX nodes orchestrating Python META primitives (verify, canonical store); all verification, lowering, encoding, and emission still execute in Python. No compiler functionality migrated to XAX in this pass.

### Native XAX compiler leaf — 2026-10-02

BLAKE3 compression is now the first real compiler hot path implemented as an ordinary XAX graph and run through the normal x86-64 lowering path. The canonical store is `compiler/bootstrap/xax_blake3_compress.xax` and its regeneration/loader is `compiler/src/xax_native_blake3.py`; `compiler/src/blake3.py` keeps the pure-Python leaf for bootstrap/fallback and lazily switches to the verified native XAX compressor on compatible x86-64 hosts. The graph has CID `f1744e682b2f99c542100f0e987dced9a87f40dfa4b8f173596fb24b78faa216`; emitted x86-64 code is 19,744 bytes with 806 semantic ranges. Evidence and timings are in `compiler/benchmarks/xax_native_blake3_evidence.json`. The current Linux execution shim is only a SysV-to-Win64 ABI adapter around the ordinary emitted image; no BLAKE3 logic lives in the shim.

### Recursion — 2026-10-03 (ADR-125)

- `group_member_function(group, k)` is the callable member identity; `parse_function_graph(function, resolve)` is the lowering view every backend now uses instead of `_parse_graph` for function bodies. New backends must use it too, or they will see raw `call.group_member` nodes.
- Next: wasm shadow stack for recursive frames; a workspace mutation that creates member functions; a verified stack-depth bound where a real-time profile asks for one.

### Membership selection — 2026-10-03 (ADR-131)

- `membership` in `xax_x86_64_regalloc.compile_register_resident`: an analysis next to `fused`, plus `_member_bit_test`. Next: the same selection on the AArch64 frame and register paths, two-word masks for spans up to 127 (the JSON escape set), and a profile of the remaining `jsonmin` gap.

### Byte-view widening — 2026-10-08 (ADR-231)

- The rule is in `_verify_memory_node` (`BYTE_ELEMENT_CID`, `CHECKED_BYTE_VIEW_WIDTHS` in `xax_compiler.py`) and mirrored in the facts engine's `_checked`. A backend that cannot do unaligned wide access sets `BYTE_VIEW_WIDENING = False` on its ISA class (views backends) and rejects in its Python lowering with the same text (`BYTE_VIEW_WIDTH_EXPECTED`).
- In the XAX views backend, `value_id` advances the stream cursor: read an operand's id once and keep it.

## N0 native-evolution bootstrap — 2026-11-05 (ADR-367, ADR-368)

Superseded by "N0 native-evolution bootstrap: N0.3 landed" below.

**Rule (ADR-367).** After N0, compiler logic is authored only as canonical XAX graphs through native XAX transactions.
Until N0 completes, only N0's own infrastructure may be generated. The generator worktree used for N0 is the pre-W2
tree (commit `8f2c9f4`) with the ledger fixes ported in; it reproduces the committed driver byte for byte (generator
output, then the baseline queries `inputs_limit` and `dead_constants` of the pre-W2 `xax_selfhost_evolution`). Records
are authored by pairing old and new generator output by function name and replacing references at the changed
functions' owners outside the generated set, never at the old versions' own graphs.

**Done.**
- N0.1/N0.2 (ledger 0004, seed `1e5868c9…`): `define @name` (a function in view form, then `end`) and
  `replace F<n> @name` in `xaxc edit` batches; records may name their own supplied objects by index
  (`SUPPLIED_MARK`); the engine puts supplied graphs' and functions' references in canonical order; the reach fix for a
  rebuilt object equal to a supplied one; the view is lossless. A structural change was authored, applied, verified,
  lowered and run with the seed alone (exit 41).
- N0.3 reference half (ADR-369, superseding ADR-368): `growable.load/store.bits.le` (77, 78), checked accesses with a
  `bits<64>` limit operand, in `reference/xax_compiler.py` and `XAX_SPEC.md`;
  `tests/test_xax_growable_views.py` (reference passes only: it switches the native graph decoder and typing off).

**Next (N0.3 native half), in the generator worktree, then one ledger transaction and a seed rotation.**
1. Graph decoder (`xax_selfhost_graph`): the operation flag sets come from `xax_compiler`; regenerating it with the
   new operations differs from the committed store only by them (unmodified generation reproduces it exactly).
2. Typing and facts (`xax_selfhost_typing`, `xax_selfhost_facts`): 77 and 78 handled as the checked accesses with the
   `bits<64>` limit operand after the offset (`MEMORY-GROWABLE-LIMIT-BITS`), the value and memory operands one later.
   No type form is involved (ADR-369).
3. Backends: x86-64 general (`xax_selfhost_general_regalloc`/`_emit`) and AArch64 (`xax_selfhost_aarch64_lower`/
   `_emit`): the checked access's static compare, plus `offset + size <= limit` against the limit register. Other
   targets reject.
4. Regenerate the stores in the generator worktree, author one ledger transaction, self-build, rotate the seed, and run
   `tests/test_xax_growable_views.py` with the native programs on, then the program natively (lower and run).

**Then.** N0.4: recursion-group rebuilds in the edit engine; the ledger keyed by XAX hashes so native tools record and
replay it; the completion demo (a natively authored change adding a function, a block, a changed signature and a
growable view; a self-rebuild with identical artifacts). After N0: the dynamic limits (the 64 MiB store family, the
fixed tables), P1, packed bytes and OI-52 R1 through the native workflow only, then BBC.

## N0 native-evolution bootstrap: N0.3 landed — 2026-11-05 (ADR-370, ADR-371)

Superseded by "N0 complete" below.

**Done since the section above.**
- Ledger 0005 (ADR-370): the store family's views hold 256 MiB (decoder data view, S9 writer input and output; writer
  buffer 512 MiB), and the edit batch is about 130 MiB. Seed `a5a33e89…` (32,986,843 bytes).
- Ledger 0006 (ADR-371): growable accesses in the facts program, its rendering, the verifier's and the views backends'
  graph parsers, and the x86-64 and AArch64 general backends (register and frame paths). Seed `b37b6cb4…`
  (33,138,571 bytes).
- Ledger 0007 (ADR-371): the Linux x86-64 and AArch64 targets list operations 77 and 78. It is a separate
  transaction because a target may list only operations the applying seed's verifier knows
  (`TARGET-OPERATIONS-CANONICAL`). Its request self-builds to the same seed bytes, so the seed stays.
- `tests/test_xax_growable_views.py` runs the reference and the XAX front end, and lowers and runs natively on
  x86-64 and on AArch64 (qemu).

**How the N0 records are made.** Set up the worktree as `compiler/bootstrap/evolution/n0/README.md` describes, change
the generators, and regenerate the affected stores. The driver is generator output followed by the `inputs_limit` and
`dead_constants` queries; the request is `compiler_request(driver)`. Then run
`n0/diff_record.py <committed store> <regenerated store> <record>` and apply each record with
`python -m xax_selfhost_evolution apply`. Before a full apply, probe one store with the seed's `xaxc edit` then
`xaxc verify`. After the stores change, `selfbuild.sh` must give xaxc1 = xaxc2; copy xaxc1 as the seed and update the
pins.

**Next.** N0.4: recursion-group rebuilds in the edit engine; the ledger keyed by XAX hashes, so that native tools record
and replay it; the completion demo (a natively authored change adding a function, a block, a changed signature and a
growable view; a self-rebuild with identical artifacts). The Android shared-object targets do not list the growable
operations yet. After N0: dynamic limits through growable views (replacing ADR-370's fixed reservations), P1, packed
bytes and OI-52 R1, through the native workflow only, then BBC.

## N0 complete: native evolution — 2026-11-05 (ADR-372)

**Done.**
- Native ledger tool: `compiler/bootstrap/evolution/evolve.sh` (`apply`, `replay`, `check`; sh, the seed, git).
- Ledger 0008: the assembler takes every `bits<64>` decimal.
- **Ledger 0009, the completion change**, written only as batch text. It adds a new function and two new blocks,
  changes the decoder's signature and its call sites, and makes the decoder's 166 data reads growable loads bounded by
  the store's own length. It was applied with `evolve.sh`, and the edited request was self-built without Python, with
  identical results (xaxc1 = xaxc2). Seed `7302550b…` (33,141,194 bytes).

**How to change the compiler now.**
1. `xaxc edit <store> <empty file> <list>` lists the functions; `xaxc edit <store> <file with F<n>> <view>` shows
   one. Each takes about a minute on the driver.
2. Write the batch: `R <root>`, `F<n>`, then `define @name … end` (view form; handles in order) and
   `replace F<n> @name`. Mechanical edits of a large view (renumbering after an insertion) may be done with `awk`, as
   in `compiler/bootstrap/evolution/n0/0009/`.
3. Probe: `xaxc edit <store> <batch> <out>` then `xaxc verify <out> <report>`. Then try `selfbuild.sh` on copies,
   because a store that verifies can still fail to build.
4. Record: `sh compiler/bootstrap/evolution/evolve.sh apply <batch> <store>`, once per store (driver, then the
   request with its own `R` line). Then `selfbuild.sh`, copy xaxc1 to the seed, and update `SEED_SHA256` and
   `SEED_SIZE`.

**The general backend's limits for the driver.** These decide whether a change builds:
- the register path takes at most four machine parameters per function and four machine inputs per call; anything
  larger falls to the frame path, which cannot lower main's startup reads;
- main is 632 values below `VCAP` (262,144), and leaf calls are inlined into their callers, so add no call to main
  that would be inlined.

**Next.** Through the native workflow only: dynamic limits (growable views in place of ADR-370's fixed
reservations), P1, packed bytes, OI-52 R1. Then BBC: rebuild its driver from the production driver, build bbc.exe
natively, and run the Android-first checks. Still open in the native workspace: recursion-group rebuilds,
`set-signature`, `move`, `prune-dead`.

## After N0: R1, the object form, and BBC's state — 2026-11-05 (ADR-373..375)

**Done (all native batch records, `evolve.sh`, C1 = C2, seed rotated each time).**
- Ledgers 0010, 0011, OI-52 R1. x86-64 checked bounds of 2^31 or more are materialized on the register path
  (`em_memory`) and the frame path (`fr_memory`, `fr_tail`). The authoring scripts are in
  `compiler/bootstrap/evolution/native/0010`, `0011`.
- Ledger 0012, `define`'s `object <kind> 0x<body>` form. Native batches can supply reference-free objects (foreign
  declarations). `@a_object` and its wrappers were written by hand in view form (`native/0012`).

**BBC (still not on the current driver).**
- *Finding: the committed `integration/bfx/bbc.xax` does not pass the production compiler's own `xaxc verify`.* It fails
  with `MEMORY-CHECKED-STORE-TYPE` in graph `1cedb119…`: 8-byte checked stores of `bits64` values through a
  `ptr<bits8>` (byte-view widening, ADR-231).
  - The reference verifier accepts the graph.
  - The native facts program implements widening only when the pointer value's element fact (`PEL`) is `bits8`. So
    the gap is in how the native analysis derives `PEL` for these pointer values (a cast or block-parameter
    provenance), not in the widening rule.
  - The stores staged in `transactions/production_driver/` show the same failure.
  - Fix that natively first: a facts transaction, plus a regression test with a widened store through such a pointer.
- *Port plan* (native only; the Python `port_driver.py`/`port_bbc.py` may not author it any more):
  1. Windows declarations become `object` forms. The shims (`_read`, `_write`, `_open`, `_close`) are written by hand
     with `define`, and the old port's adapters are defined from their views in `bbc.xax`.
  2. Main's host calls are rewritten in its view: about 100 sites, with result remapping and the token rebinding of the
     view adapters.
  3. Then the BBC layer, again defined from views.
- *Risk:* main is 632 values below `VCAP`, and shims small enough to be inlined (256 nodes or fewer) add values at
  every call site. Make the shims non-inlinable (more than 256 nodes, or calls inside them), or raise `VCAP` first.

## BBC on the native compiler: where it stands — 2026-11-06 (ADR-376)

- Ledger 0013 (ADR-376) closed OI-53. The general backend no longer fuses a compare into its branch when a later block
  reads it, so the self-built compiler's verifier is correct. `integration/bfx/bbc.xax` passes the production
  `xaxc verify`.
- **The native build of BBC's driver declines.** With a PE build request for `bbc.xax` (its module's entry and
  `x86_64-windows-pe-v1`), the seed's `resolve` succeeds and `build` declines (exit 2). A probe of the general
  program's state at the decline found:
  - the closure is complete (557 functions);
  - lowering stops in function `51514b76a3f3…` (object 2230). It is one of the driver's word-workspace helpers,
    `(bits64, view, view) -> (bits64, view, view)`, which returns three machine values;
  - the register path takes at most one machine result, so the function goes to the frame path;
  - on the Windows (PE) host the frame path's hosted subset declines it. On Linux the same helpers lower.
- **So `bbc.exe` needs this backend feature first:** the hosted (Win64) frame path must return several machine values
  (pointers with borrowed views) the way the Linux frame path does. It has to be a native transaction on the general
  backend's frame path (`frame_function` and its hosted allow-lists). Only after it does the BBC port (Windows
  declarations through `define`'s `object` form, main's ~100 host-call sites, the BBC layer) become buildable.
- The probe scripts (scratch) read output words 0, 1 (status, closure count) and 16.. (the order), then `G_RA` at
  `GLOBALS + 60` and its `E_F`, `R_NPARAMS`, `R_NRETURNS` and `R_ELIGIBLE` slots.
- *Superseded in part:* the decline's diagnosis is corrected in "BBC's PE decline found and fixed: frame-path heap
  views — 2026-11-06 (ADR-377)" below.

## BBC's PE decline found and fixed: frame-path heap views — 2026-11-06 (ADR-377)

- **The diagnosis above was wrong.** F162 (`51514b76…`) is where the probe found the program stopped, not the
  function that failed. On its own (an entry calling it with its real 512 MiB and 1 GiB views) it compiles on the
  register path.
- **Method:** the per-function records the program writes in audit mode. `general_object_table(..., audit=True)` and
  `rebuild_views` read each function's analysis and emission record even when the run declines. Functions 97 (F97 of
  the bbc listing: eleven parameters, three views) and 151 (F151: two views, a call returning an aggregate) had no
  emission. They are ineligible for the register path, and the frame path declined them. The program goes on after
  such a function with `I_OK` cleared, so the last `E_F` said nothing about them.
- **Cause:** `frame_function` made heap-view pointers first-class (`F_DYN`) only off Windows. **Ledger 0014** sets it
  on every target. It is one compare attribute, in three batches written from each store's own view. The seed
  rotated (xaxc1 = xaxc2). `tests/test_native_pe_frame_heap_views.py` runs such a helper under wine: exact sums,
  and a `ud2` trap past the extent.
- **Next wall for the committed `bbc.xax`:** F163 (`51b36b76…`, 2,498 calls). Its inlined view passes `VCAP`
  (2^18 values): `G_VCOUNT` reaches 262,144 inside `_view`, so the run stops before F163's emission record. That
  driver is the old Windows copy. The port of the production driver (whose main is 632 values below `VCAP`) is still
  the way to `bbc.exe`. `VCAP` is encoded in about a dozen functions of each store (as `VCAP`, `VCAP + 1`,
  `VCAP + 2`, `2 * VCAP` and `v + VCAP` offsets, among other uses of the same numbers). Raising it is a careful,
  broad transaction.
- **Main's host calls**, for the port. Production main (F280 of the pre-0014 driver) has 100 foreign calls:
  - `mmap` 22, `munmap` about 25 (one declaration per extent), `openat` 17, `close` 17, `write` 13, `read` 5;
  - `exit_group`, and the startup `argc` and `arg_copy`.
- **Known failing tests, both failing at the commit before 0014 too:**
  - `test_python_free_seed.py::test_the_record_decides_whether_the_seed_requires_python`. The Python-free seed
    evidence names an older request store; it is re-recorded with `benchmarks/bench_python_free_seed.py --write`.
  - `test_xax_selfhost_evolution.py::test_the_raised_input_bound`. `NativeGeneralDriver` compiles the driver with the
    Python-hosted x86-64 views backend program, which rejects it with `X86_64_VIEWS.UNSUPPORTED_OPERATION`. The
    likely cause is ledger 0009's growable accesses in the driver.

## Ledger 0015 and the self-hosting record — 2026-11-06 (ADR-378)

- **Ledger 0015.** `define`'s `object` form takes references (`object <kind> 0x<body> <CID>...`). Native batches can
  now supply pointer types, which BBC's Windows adapters need. The view is hand-written (`native/0015`), the seed
  rotated (xaxc1 = xaxc2), and `tests/test_native_object_references.py` covers it.
- **The Python-free seed record is re-measured** (`benchmarks/python_free_seed_evidence.json`, seed `33046fc4…`).
- **The derived bootstrap status now reads "its seed requires Python: yes".** That is the honest derivation:
  `seed_requires_python` also needs `full_selfhost_evidence.json` to name the same request store and compiler. That
  record dates from before ledger 0001, and the committed status text was stale.
  - The full record cannot be re-measured yet. Its C0 is the driver lowered by the x86-64 *views* backend program in
    a Python host (`NativeGeneralDriver`), and that program does not lower operation 77 (`growable.load.bits.le`).
    The driver has used it since ledger 0009 (`X86_64_VIEWS-OP-TARGET-SUPPORTED`, actual 77). This is also why
    `test_xax_selfhost_evolution.py::test_the_raised_input_bound` fails.
  - Either the views backend learns operations 77/78 (a native transaction on its store and the views target lists),
    or `bench_full_selfhost` takes the pinned seed as C0. Changing C0 changes what the record means, so that needs
    an ADR first.

## The production driver on Windows, natively — 2026-11-06

- **Done:** `compiler/integration/bfx/transactions/production_driver/native/` rebuilds the Windows-hosted production
  driver from the current production store with native transactions only:
  - a batch: supplied objects (ADR-378), BBC's six host adapters defined from their views, and the entry redefined
    from its view by `port_main.awk`;
  - a one-mutation XAXEDIT1 record that sets the PE target, with operations 77 and 78.
  The seed's `verify` accepts the result. `resolve` and `build` make `xaxc.exe` (33,202,176 bytes).
- **Evidence:** under wine, `xaxc.exe resolve` and `build` of the production compiler's request make the Linux seed
  byte for byte, in 5 minutes. `tests/test_bbc_windows_host_port.py` replays the port.
- **Next:** BBC's layer on top of it, from the ledger-0003 staged record's 36 functions.
  - The 32 that are not variants of main call only driver helpers that are unchanged since 0003, so they can be
    defined from their views with handles remapped by CID. The entry's call of the old main becomes the new main.
  - The four main variants (lazy views; the three `compile` steps) are derived from the new main with each variant's
    differences from the old ported main.
  - BBC's own declarations and types are supplied with `object`.
  - Then build `bbc.exe` and run BBC's checks under wine.

## BBC's driver on the production driver: ledgers 0016, 0017 — 2026-11-06 (ADR-379, ADR-380)

- **BBC's layer is ported natively.** `integration/bfx/transactions/production_driver/native/rebuild.sh` rebuilds
  BBC's driver from any production driver store with native transactions only:
  - the Windows host;
  - the PE target;
  - BBC's layer: 32 functions from portable batches, plus four driver entry variants through stubs.
  The result verifies (72.4 MB).
- **`build` first rejected it.** BBC's frame-path functions call helpers that give back borrowed views, and the frame
  path counted them as machine results. **Ledger 0016** elides them at frame-path call sites, through a hand-written
  `@cl_borrow`.
  - The first version had five machine parameters, so the pre-0016 seed's own frame path rejected it while building
    the compiler. It now takes the two counts in one word.
- **The build then ran for more than an hour.** Sampling the running program with gdb, and mapping the program
  counter through the views image's function offsets, found `cycle` inside next-iteration prefetch: cubic in the
  view's block count, and F811 inlines 1,782 calls. **Ledger 0017** skips prefetch for views of more than 4096
  blocks (ADR-380).
- Both ledgers: xaxc1 = xaxc2, the seed rotated, and the Python-free seed record re-measured.
- **Next:**
  - build `bbc.exe` from the rebuilt driver with the new seed;
  - run BBC's checks under wine and qemu-aarch64: a scratch harness compiles Brainfuck programs for both targets and
    compares each run with an interpreter;
  - replace `integration/bfx/bbc.xax` and record the evidence.
- **Update (same day):** after 0017, the seed's `build` of the rebuilt BBC driver (root `661b785b…`, from the
  post-0017 production driver) *declines* after 6 minutes.
  - The audit records show functions 0–541 emitted. Function 542 (`85b25a0f…`, a production-driver function) has
    none, though alone it compiles on PE.
  - The image state at the decline gives the cause: `I_LEN` = 33,529,728 bytes against `IMAGE_CAP` = 2^25
    (33,554,432), with 954 of 1,060 functions placed.
  - **BBC's program does not fit the general program's 32 MiB image buffer.** The production compiler alone is
    33.15 MB, and BBC adds its layer and four copies of the entry.
- **Next:** a capacity transaction on the general program's layout. The image buffer (`IMAGE_BUFFER_AT` 200M words,
  one byte per word), the image record (232M–252M words) and the container buffer (`I_ELF`, `IMAGE_CAP` + 64 KiB, in
  the arena) all assume 32 MiB, and the arena already reaches about 187M words on large builds. Options:
  - pack eight bytes per word in the image and container buffers;
  - or give the views 4 GiB.
  Making BBC's four entry variants smaller would only postpone it. (Done: see "The image buffer packed: ledger 0018 —
  2026-11-07".)

## The image buffer packed: ledger 0018 — 2026-11-07 (ADR-381)

- **Ledger 0018** packs the general backend's x86-64 image buffer eight bytes to a word and raises `IMAGE_CAP` to
  48 MiB; the container buffer and its cap follow (48 MiB + 64 KiB, still one byte per word, in the arena).
  - Ten functions, the same objects in the driver, the request and the x86-64 general program, read or write the
    buffer or size the container: 25 accesses become word read-modify-writes or word loads with a byte extract
    (`native/0018/pack.awk`, `sites.txt`, `view.sh`, `mkbatch.sh`; the README tells how).
  - Two batches per store. Replacing a function whose every caller the batch redefines, or `image_add` together with
    the main, left an old object unreachable or missing; batch A replaces only the main and reaches the rest through
    `@` references, batch B replaces `image_add`.
- The seed rebuilt itself: xaxc1 = xaxc2 = `8f9eb1e3…` (33,161,530 bytes), now the pinned seed; the Python-free seed
  record was re-measured.
- **Checks:** `tests/test_native_large_image.py` (new, about 30 minutes): about 36 MiB of code built with
  `frontend="xax"` is assembled by the XAX program and runs. Every `GeneralBuildTests` case gives the reference
  build's artifact, provenance and diagnostic with the new compiler as the driver, as with the old seed (run through a
  scratch shim that puts an `xaxc` executable in `NativeGeneralDriver`'s place; that class's own setup needs step D).
- **Next:** step B, BBC's `bbc.exe` from the rebuilt driver. If a build declines at the container buffer's allocation
  (the arena after the views), pack the container buffer too (ADR-381, Limits). (Done: see "BBC's `bbc.exe` built natively; C0 is the seed:
  ledger 0019 — 2026-11-07".)

## BBC's `bbc.exe` built natively; C0 is the seed: ledger 0019 — 2026-11-07 (ADR-382, ADR-383)

- **Step B, `bbc.exe` from the production driver.** `rebuild.sh` on the post-0019 production driver gives
  `bbc.xax` root `1a582526…` (72.3 MB, verified), and the seed builds `bbc.exe` in under 4 minutes. Three walls:
  - **`VCAP`:** BBC's compile front (`51b36b76…`) inlined 2,434 leaf calls past 2^18 values. **Ledger 0019**
    (ADR-383) inlines only while a view has at most 2^17 values (`native/0019`). xaxc1 ≠ xaxc2 (the compiler's own
    largest functions keep some calls); xaxc2 = xaxc3 = `a9995432…` is the seed.
  - **A stale layer:** the port's layer came from an older `bbc.xax`, so every compile's edit step was rejected
    (`WORKSPACE-EXPECTED-ROOT`, the host request of 2026-10-21). `layer.sh` now takes the layer from the committed
    `bbc.xax`.
  - **The steps' argument counts:** resolve saw edit's `argc` (5 for 4). The step variants now call their own
    count, as the old store did.
  - Diagnosing: wine's relay log (`WINEDEBUG=+relay`, the bbc.exe thread's `ret=14…` calls) shows each step's
    file I/O; `bbc bind` gives the edit record, and the Linux seed replays edit, resolve and build on it.
- **Step C.** `integration/bfx/bbc.xax` is the rebuilt store; evidence
  `integration/bfx/production_driver_evidence.json`; `COMPILE.md` has a dated section.
  - `tools/check.py`: 93 programs, 370 of 372 compiles, 486 runs, no mismatch; error paths 1, 4, 4, 3, 3 with no
    leftovers. `deep512active` declines on android-arm64 in the AArch64 general program (the seed's own build
    declines too).
  - Mandelbrot -O0 and hanoi -O1 (declined on 2026-11-05) build and run; hanoi -O0 still declines.
  - `tools/bench.py` recorded build and run samples for six baseline programs. It is not an A/B run against the
    old `bbc.exe`, which was not rebuilt.
  - Capture wine output in files, not pipes: a wineserver a captured run starts inherits the pipe.
- **Step D (ADR-382).** C0 of `bench_full_selfhost` is the pinned seed: neither the views profile nor the Python
  reference lowers operation 77. `NativeGeneralDriver()` runs the seed, so the classes built on it run again.
  - The bench now reads native batch records, keeps the corpus rows apart from the replay rows, and chains a replay
    through a store git lacks (0018's two batches per store), as `evolve.sh replay` now does.
  - **Result:** `full_selfhost_evidence.json` re-recorded with `XAX_REQUIRE_NATIVE=1` (95 minutes): C1 = C2 = C3 =
    the seed, every snapshot the Python resolver's, 198 corpus cases agreeing, 66 ledger transactions replayed and
    verified by C1. The derived status: **B0–B6 hold and the seed requires no Python.**
  - Fixed with it: `test_the_record_decides_whether_the_seed_requires_python`, `test_the_raised_input_bound`, the
    capacity test (256 MiB views since ledger 0005), the fixed-point test (C1 now equals C0), and the status test's
    v1 replay checks.
- BBC's docs (`docs/25_NATIVE_COMPILE.md`, `docs/05_STATUS.md`, `docs/08_BENCHMARKS.md`) and a new evidence report
  follow on BBC's branch.
- **Next:** the AArch64 decline of `deep512active` and hanoi -O0; Windows-native and Pixel runs of the new
  artifacts; an A/B benchmark against the old `bbc.exe`; step E.
- *Followed by:* "Deep nesting on AArch64, the old-vs-new benchmark and hanoi -O0's limits: ledger 0020 —
  2026-11-07" below.

## Deep nesting on AArch64, the old-vs-new benchmark and hanoi -O0's limits: ledger 0020 — 2026-11-07 (ADR-384)

- **`deep512active` on Android ARM64.** Python-hosted, the native AArch64 program took 2,187 s on its snapshot and
  then declined. gdb sampling with the image's function offsets put all 40 samples in `_aliases` (`adc7c672…`): every
  round scanned every edge argument for every block parameter. Probing the stop state (arena cursor at `HEADER + 12`)
  showed the decline: `_intervals` (`0952bb79…`) asked for a blocks × values range pool, 228.7 M words, past the
  arena's end. **Ledger 0020** (`native/0020`, four stores: the driver, the request, `xax_aarch64_general.xax`,
  `xax_android.xax`) lists each parameter's incoming arguments once and sizes the pool from liveness
  (`@pool_bound`). The program builds the snapshot in 16 s. The request store equals `compiler_request` of the driver;
  the seed's build is xaxc1 = xaxc2 = `439ddb0d…` (31,543,498 bytes), the new seed. Both seed records re-recorded.
- **BBC rebuilt.** `rebuild.sh` from the new production driver (23 min 41 s; root `560978…`, 72.3 MB, verified),
  `bbc.exe` by the new seed (5 min 12 s, 35,964,416 bytes). `tools/check.py`: **372 of 372 compiles**, 488 runs, no
  mismatch, error paths 1, 4, 4, 3, 3; the campaign takes 4 min 50 s. `deep512active` builds on android-arm64 (3.5 s
  / 6.9 s), `deep512`'s Android compile falls from 122 s to 0.5–0.7 s. Evidence:
  `integration/bfx/production_driver_0020_evidence.json` (BBC: `evidence/production_driver_0020_2026-11-07.json`).
- **Old vs new `bbc.exe`.** The old one was rebuilt from `bbc.xax` at `6417125` with the documented generic-SDK
  recipes (16,007,680 bytes, not byte-identical to the baseline's `83404a20…`); `tools/bench.py` now takes several
  arms and interleaves them. Where both build, the executables are byte-identical; the new `bbc.exe` builds 1.0–1.8×
  slower; mandelbrot -O0 and hanoi -O1 build only with the new one (BBC: `evidence/old_new_benchmark_2026-11-07.json`,
  `docs/08_BENCHMARKS.md`).
- **hanoi -O0's limits.** Its decision graph is one 7.25 MB object (53,884 instructions; factor's O0 graph is 0.46 MB
  for 3,878). The seed's own `verify` and `edit` decline the request store (exit 2): the graph decoder's body view is
  4 MiB (`heap_view<4194304>` in `decode`'s signature and three `heap.view` buffers of the driver's main). Scaled from
  factor, the view would hold about 54,000 blocks and 620,000 values, past `VCAP` (2^18); on AArch64 its liveness bit
  sets alone (blocks × values / 64 words) would exceed the arena.
- **Device runs:** still BLOCKED; no computer is connected to this session.

## Open issues

### OI-45 self-hosting re-runs — 2026-10-07

- Done on Linux x86-64: `selfhost_closure_evidence.json` and `selfhost_x86_64_evidence.json` were regenerated under `XAX_REQUIRE_NATIVE=1`; no `native_rerun_required` entry is left. Native self-hosting tests pass: 97, plus 7 with `XAX_FIXED_POINT=1`.
- Still open in OI-45: the Linux and Android R4 re-measurements.
- Run evidence generators from a clean worktree at the revision you are recording. The closure generator takes about 22 minutes here.
- Cold-cache fix: with an empty `XAX_NATIVE_CACHE`, `XAX_REQUIRE_NATIVE=1` used to fail. Images made while the BLAKE3 hash, the store decoder, or the graph decoder is being built cannot be lowered by the XAX backend, because it reads graph-decoder streams. `host_image` now records them as Python lowering by design (`requested_authority: python`), like the backend's own image (`_bootstrap_order`). Earlier warm-cache evidence is unaffected: the cache key does not depend on which generator lowered an image, and gen1 equals the bootstrap reference byte for byte.

## Documentation and process

### Standard libraries — 2026-10-03 (ADR-130)

- `text_package(extent)` and `hashset_package(capacity)` return a `Library`: index it by export name for the function to call, and pass `.objects` to `program_store`. The application lives in `benchmarks/uniqcount.py`, and `python -m benchmarks.bench_oi36_stdlib` regenerates the evidence.
- Next: more families (arena allocator, growable vector over a caller-provided arena, UTF-8 validation), multi-value returns on native backends (removes span packing), and a versioning policy.

### Evidence and canonical-state integrity, EI — 2026-10-06 (ADR-177)

- Start S7b from this baseline. Summary in `XAX_STATE.md`; evidence `compiler/benchmarks/audit_remediation_evidence.json` (`python -m benchmarks.bench_audit_remediation --write` from `compiler`, about 6 minutes with the suite).
- First job on a Linux x86-64 host (OI-45): `PYTHONPATH=src python benchmarks/bench_selfhost_closure.py --write` and `benchmarks/bench_selfhost_x86_64.py --write` (they set `XAX_REQUIRE_NATIVE=1`), then the native self-hosting tests. Without Linux, `--bind-committed` refreshes only the host-independent fields and marks changed stores `native_rerun_required`.
- New modules and tests: `src/xax_native.py` (authority, W^X, cache, `bootstrap_dir`), `tests/test_store_regeneration.py`, `tests/test_audit_remediation.py`, `tests/test_wheel_install.py`, `tests/test_hosted_build_provenance.py`.
- Windows host: run tests with `PYTHONPATH=src;.;..` (semicolons). Skips are environment-only; none hides a failure.

## Ledger 0022: constant folding and hoisted registers on x86-64 (2026-11-08)

- The x86-64 register lowering's `basics` folds single-result `add.wrap`/`sub.wrap`/`mul.wrap`/`int.truncate`/
  `int.zero.extend` nodes over constants (widths 8/16/32/64) into constants and erases them; the emit function now
  saves the callee-saved register of every hoisted wide constant (a latent fault the fold exposed). ADR-388,
  `compiler/bootstrap/evolution/native/0022`.
- The first application of the fold alone (`d37ec08`) built a self-consistent but wrong compiler and was reverted
  (`bbeb04e`); the cause was found by bisection. With both changes, the previous code generator's build of the
  compiler and its own build agree byte for byte on `build`, `resolve` and `verify`.
- Seed `510a794a…` (31,887,691 bytes); B0–B6 re-recorded (`full_selfhost_evidence.json`,
  `python_free_seed_evidence.json`).
- BBC: `bbc.xax` rebuilt (root `4026acc5…`), `bbc.exe` 36,302,848 bytes, 372 of 372 compiles and 488 runs pass
  (`integration/bfx/production_driver_0022_evidence.json`). Under Wine, mandelbrot 1,147 ms (was 1,635 the day
  before; brainfry's Windows output 1,250 in the same run). No rulebook win (build time, no device runs).
- Open: hanoi -O0 (ADR-387, ledger 0021 prepared); the AArch64 backends have no fold yet.

## BBC's importer bounds branch, the capacity word (ledger 0023) and the plan completed — 2026-11-08

Supersedes the ledger-0022 section above for BBC's current driver.
- **BBC's importer** (ADR-389) writes each ADD/MUL as a bounds branch and an access block; an x86-64 ADD is 8
  instructions instead of 15. Under Wine: mandelbrot 1,198 → 1,092 ms, factor 63 → 60, life 50 → 46
  (`integration/bfx/importer_split_evidence.json`). The same constant fold for AArch64 measured no gain under qemu
  and stays a prototype (`native/0023-prototype`).
- **Fewer block parameters rejected** (ADR-390): the decision's pass-through views must travel with their effects
  (`HEAP-VIEW-RETURN-WHOLE`), so hanoi -O0 stays at about 620,000 values.
- **Ledger 0023** (ADR-391): the per-view value capacity is a workspace word (globals slot 170) set by the x86-64,
  AArch64 and JVM prologues to 262,144, read by the 18 functions that used `VCAP`. The compiler rebuilds itself and the
  previous seed's outputs byte for byte. Seed `a35fd59f…` (31,903,131 bytes); B0–B6 re-recorded.
- **BBC's driver** rebuilt after ledger 0023 (root `1e253130…`), 372 of 372 compiles, 488 runs, no mismatch
  (`integration/bfx/production_driver_0023_evidence.json`).
- **`XAX_CONTINUATION.md`** (the 2026-11-06 work plan, steps A–E) is complete and was removed; older sections that cite
  it refer to that plan.
- **Open:** OI-54 (hanoi -O0: the front-end regions, room for the tables, AArch64 liveness); device runs on Windows and
  a Pixel (BLOCKED: emulated hosts only).

## Independent audit: x86-64 signed compares below 32 bits (2026-11-11)

Does not supersede an earlier section. An independent audit of both repositories is recorded in
[`docs/audits/2026-11-11-independent-audit.md`](docs/audits/2026-11-11-independent-audit.md).

- **Defect found and fixed in the reference** (ADR-392): the Python x86-64 general backend compared `bits<N>`, N < 32,
  as 32-bit values, so the four signed predicates were wrong. The frame path now sign-corrects them and the register
  allocator leaves such functions to it. `tests/test_x86_64_narrow_signed_compare.py` checks every predicate at six
  widths against the reference executor (EXECUTED on Windows x86-64).
- **Native compilers unchanged** (OI-55, OPEN): the Windows seed reproduces the defect; the Linux production compiler
  was not run on the audit host and is expected to share it. No committed store contains such a compare.
- **Agent instructions**: `AGENT.md` and `CLAUDE.md` gained a shared engineering-principles section and are now
  byte-identical, checked by `tests/test_agent_instructions.py` (`AGENT.md` had lacked the seed-rotation rule).
- **Not run on the audit host** (Windows, no Linux): the ledger tools, self-hosting evidence and every
  `XAX_REQUIRE_NATIVE=1` test. No R level, B level or performance figure changed.

## Android R4 re-measured, ledger 0025 and the Windows stack probe — 2026-11-11 (ADR-394)

Built on ledger 0024 (the x86-64 signed-compare fix, commit `8d83f98`).

- **Android R4: FAIL, unchanged.** The counter was re-measured on the Pixel 8 Pro against the Java + NDK, Java and
  Kotlin twins (`XAX_BENCHMARKS.md` §15.37): medians 168 / 166 / 167 / 162 ms, no arm significantly faster. An
  `atrace` breakdown puts everything an arm's own code can touch inside about 7 ms of 150, the same on every arm. The
  benchmark is framework-bound; the row needs a workload whose time is generated code before a compiler change can
  show.
- **Ledger 0025** (ADR-394, `bootstrap/evolution/native/0025`): the AArch64 register lowering no longer runs the
  copies of an edge that leaves a loop before the test. BBC's mandelbrot on the Pixel: 0.928x the cycles, factor
  0.911x (§15.38); executables 8% to 12% larger. Four stores; `evolve.sh check` passes; the self-build is a fixed
  point (`fb31b03b…`, not rotated). `integration/bfx/bbc.xax` rebuilt (root `eabd31c1…`, 31 min 49 s), `bbc.exe`
  built by the self-built compiler (4 min 55 s, SHA-256 `462d2cc2…`).
- **First device runs of the native `bbc.exe`'s output**: 18 programs at -O0/-O1 for Android ARM64, 70 of 72 builds,
  all 70 runs correct on the Pixel, before and after.
- **OI-56 (new, OPEN):** the natively built `bbc.exe` does not start on Windows 11: a 78 KB frame with no stack
  probe. Wine hides it. The measurements used a copy with its header's stack commit raised.
- **Tests** (Linux x86-64, WSL 2, `XAX_REQUIRE_NATIVE=1`): the native AArch64 and Android self-hosting tests and
  the Android tests on the 0025 stores (158 passed, 867 subtests); on the committed tree,
  `test_xax_selfhost_general_build.py`, `test_store_regeneration.py`, `test_status_docs.py`,
  `test_replacement_matrix.py` and the two AArch64 allocator tests: 114 passed, 91 skipped, 215 subtests passed.
- **Not done:** seed rotation and the B-level records (a reviewed step, together with 0024); `tools/check.py` under
  Wine and qemu (neither is on the host); BBC's Windows outputs; the Linux AArch64 `jsonmin` re-measurement;
  the Windows seed.
- **Next:** rotate the seed for 0024 and 0025 after review; fix OI-56 natively; share stubs between edges with equal
  copies if size matters; the remaining measured AArch64 waste in BBC's loops is a zero extension after each byte
  load (1.4% of mandelbrot's cycles by the same `nop` experiment) and the clear loop's load-subtract-store.

## OI-56 fixed in the stores: PE images commit their stack reserve (ledger 0026) — 2026-11-12 (ADR-396)

- **Ledger 0026**: one constant of the native PE writer (`SizeOfStackCommit`, 4096 → 1048576, the reserve) in
  `xax_x86_64_general.xax`, `xax_compiler_driver_general.xax` and `seed/xax_compiler_request.xax`, applied with
  `evolve.sh apply` (the seed's `edit` and `verify`). `reference/xax_pe.py` has the same value so the reference stays
  byte-equal with the native compiler; `benchmarks/windows_pe_hosted_evidence.json` was re-executed on Windows 11
  for the new bytes.
- **Self-build**: `selfbuild.sh` on the new request store, generations 1 and 2 byte-identical (31,907,179 bytes,
  SHA-256 `7988e0d0…`).
- **BBC**: `bbc.xax` (SHA-256 `b57f9044…`) is the committed store with the same batch applied by the new
  `rebuild.sh`; the self-built compiler built `bbc.exe` from it (36,323,328 bytes, SHA-256 `a4717ac8…`). That file,
  with its header as built, runs on Windows 11 (build 26300): 18 corpus programs at -O0 and -O1 for windows-x86_64,
  36 of 36 builds and runs, every output equal to the expected bytes with exit 0 (standard input and output
  redirected). One earlier run of a built `hello.exe` with the console's own handles did not return and was not
  explained; the same program built again prints `Hello World!` with redirected handles.
- **BBC's rebuild has no Python or awk**: `rebuild.sh` now applies a production batch to BBC's store with
  `xaxc edit` and `verify`. Checked against the old rebuild: ledgers 0024 and 0025 applied to the ledger 0023
  `bbc.xax` give the committed ledger 0025 `bbc.xax` byte for byte. `bbc_request.xax` is BBC's build request, kept
  by the same batches (ledger 0026 applied to the request of the previous `bbc.xax` equals a request made for the new
  one, byte for byte). Removed: `cids.py`, `port_main.awk`, `main_map.txt`, `variants.sh`, `variant.awk`, the layer
  tools and `tools/request.py`.
- **Language rule** (`CLAUDE.md`, `AGENT.md`): the repository is XAX; another language only where XAX cannot do it;
  existing code in other languages is to be rewritten natively.
- **Not done:** the Linux seed rotation (ledgers 0024 to 0026, one reviewed step) and the B-level records; the
  Windows seed; BBC's Android outputs on a device with this `bbc.exe`; `tools/check.py`. `rebuild.sh` and
  `evolve.sh` are still shell around `xaxc`; BBC's `tools/*.py` and the `importer_split` awk files remain.
- **Next:** rotate the seed; cut a Windows seed from it and close OI-56; move the remaining tools to XAX.

## The Windows seed is the production compiler and builds itself on Windows 11 — 2026-11-12 (ADR-397)

- **Seed**: `compiler/bootstrap/windows/xaxc-windows-x86_64.exe` is now the production driver after ledger 0026 with
  the Windows hosting layer (31,959,040 bytes, SHA-256 `e2f68c00…`). It replaces the alias-index seed `aa72234d…`.
- **How it is made**: one native batch on `bbc.xax` (`bootstrap/windows/xaxc_entry.batch`): a four-node entry that
  registers the view-commit handler and calls the driver's command-line entry, installed with `replace`. The engine
  drops BBC's front. The same batch for `bbc_request.xax` gives the build request.
- **Fixed point on Windows**: the seed resolves and builds its own request to its own bytes (42 s and 2 min 45 s).
  The first copy was built on Linux by the self-built ledger 0026 compiler.
- **Same compiler as on Linux**: its `edit` of a native batch equals the Linux result byte for byte; it builds the
  Linux compiler's request to the Linux self-build's bytes (`7988e0d0…`); `bbc.exe` also rebuilds itself to its own
  bytes on Windows (`a4717ac8…`). Records: `compiler/benchmarks/windows_selfhost_evidence.json`.
- **Not a B level**: B levels are derived from the Linux records; this is a Windows fixed point recorded on its own.
- **Not done:** the Linux seed rotation (another session); a console-handle run; OI-55's cases through this seed;
  XAX-MCP's pin of the Windows seed (its own repository). The two entry batches must be rewritten when `bbc.xax`
  changes (three handles and the root).
- **Next:** the Windows row of the replacement matrix: R3 with this compiler as the workload, then R4 to R6.

## Windows row at R3: the compiler is the practical application — 2026-11-12

- `XAX_REPLACEMENT_MATRIX.json`: `windows-x86_64-pe` `practical_application` is EXECUTED on
  `compiler/benchmarks/windows_selfhost_evidence.json` (the production compiler on Windows 11: files, 3.5 GiB of
  lazily committed views, a byte-identical self-build). The validator derives R3; status blocks regenerated.
- `tests/test_replacement_matrix.py`: the over-claim case expected the Windows row at R2; it now expects R3 (one
  string in an existing Python test; the test is the validator's own and has no native form yet).
- **Not done:** R4 needs raw-sample measurements on this host against C and one non-C toolchain (gcc and rustc are
  installed); R5 and R6 need a maintenance cycle and an XAX-only application run on Windows.

## Seed rotated after ledgers 0024 and 0025; OI-55 closed on Linux — 2026-11-12 (ADR-393)

Everything below was built and run on commit `059a327` (ledger 0025) and is committed on top of `6490d4f` (ledger 0026 and the
Windows seed of ADR-397), which landed meanwhile. It settles the seed rotation for ledgers 0024 and 0025 that the sections before it leave open; the
rotation for ledger 0026 is the next step.

- **Seed:** `compiler/bootstrap/seed/xaxc-linux-x86_64` is now `fb31b03b…abb6b`, 31,907,179 bytes (was `a35fd59f…`,
  31,903,131). `selfbuild.sh` from the old seed: two generations byte-identical, equal to `rotate-seed`'s result;
  `write-request` changes nothing; `evolve.sh check` passes. The expected `1085c08a…` of the 2026-11-11 plan was the
  fixed point before ledger 0025 and is not a committed seed.
- **OI-55 on Linux:** `native/0024/probe.py` with the rotated seed: 240 of 240 programs equal the reference executor
  (128 of 240 differ with `a35fd59f…`). `native/0024/narrow_signed_compare.xax`, the same check as an XAX program:
  exit 0 built by the rotated seed, 1 by the old one. The OI-55 skip in `tests/test_xax_selfhost_general_build.py`
  and `x86_raw_corpus.has_narrow_signed_compare` are removed; with `XAX_RAW_TRIALS=80` the file passes. OI-55 stays
  open for Windows PE cases only.
- **Windows seed (ADR-397, `e2f68c00…`):** on Windows 11 it builds `narrow_signed_compare.xax` to the same ELF bytes
  as the rotated Linux seed (SHA-256 `39baf88c…`); that file exits 0 on Linux. No PE program with a narrow signed
  compare was built or run.
- **BBC:** `bbc.exe` built by the rotated seed from the committed `integration/bfx/bbc.xax` is `462d2cc2…`, the file
  ADR-394 measured. Mandelbrot, life and factor at `-O1` for Windows x86-64 are byte-identical to the outputs of the
  pre-0024 `bbc.exe` (`dd044715…`) and print the expected bytes on Windows 11 (run from a copy with the stack commit
  raised, OI-56). BBC's driver was not rebuilt here: `bbc.xax` already follows the ledger 0025 driver.
- **Evidence:** `benchmarks/full_selfhost_evidence.json` and `python_free_seed_evidence.json` re-recorded under
  `XAX_REQUIRE_NATIVE=1`; status blocks regenerated (B levels unchanged).
- **Tests** (Linux x86-64, WSL 2, `XAX_REQUIRE_NATIVE=1`, four workers): the whole suite without
  `test_native_large_image.py`: 1,516 passed, 243 skipped, 524,991 subtests passed, 15 failed;
  `test_native_large_image.py` alone: passed (33 min 32 s). The 15 failures are not from this change: seven need a
  Wasm host the machine lacks (`test_oi06_memory_surface.py` 2, `test_oi16_target_granularity.py` 2,
  `test_xax_compiler.py::WasmTests` 3), `test_xax_selfhost_jvm.py::test_callback_programs` needs a JDK (one subtest;
  it fails the same way on `059a327` with the old seed), and the rest are `test_xax_selfhost_general_view.py`
  (`test_jsonmin`, `test_random_programs` with three trials, `test_register_resident_analyses`,
  `test_executables_assembled_in_xax`), now OI-57.
- **Ledger replay:** `evolve.sh replay` with the rotated seed: 122 of 122 transactions (ledgers up to 0025) give
  their recorded stores (58 min).
- **Language rule (user, 2026-11-12):** this repository is XAX only; another language is allowed only where XAX
  cannot do the thing. The Linux check that the 2026-11-11 plan asked for as a Python test is therefore the XAX
  program above, and no Python was added. It is not in an automated run yet: the only test runner is pytest.
- **Not done:** OI-55's cases as PE programs through the Windows seed; the XAX-MCP pin;
  `tools/check.py` under Wine and qemu (neither is on the host); the AArch64 backends were not examined for the same
  defect; the seed is one transaction behind the request again: ledger 0026 changed the request
  after these runs, so `tests/test_python_free_seed.py` (the record names the request it was made from) fails until
  the seed is rotated to the ledger 0026 compiler (`7988e0d0…` by the previous section) and the two records are
  made again; no test was rerun on the ledger 0026 tree except those named in the commit.
- **Next:** rotate the seed to ledger 0026 and re-record; run OI-55's cases as PE programs and close it; OI-57; a native runner for
  `narrow_signed_compare.xax` and the other checks as the Python tests are replaced.

## Windows R4 measured and withheld: chains is at parity with rustc — 2026-11-12

- **Workload**: `compiler/benchmarks/windows_chains/`: the OI-37 chains program for Windows PE as a native batch,
  built by the Windows seed (2,560 bytes); C and Rust baseline twins (`gcc -O2`, `gcc -O3`, `rustc -O3`).
- **Harness**: `xbench`, an XAX program (native batch, six new kernel32 declarations supplied as objects):
  CreateProcessA, QueryPerformanceCounter, exit status, peak working set; 34 rotating rounds, 31 samples per arm.
- **Result** (`compiler/benchmarks/windows_chains_evidence.json`, Windows 11, Ryzen 9 5900HS, ordinary load): XAX
  median 0.1426 s, rustc 0.1399 s, gcc 0.223 s. XAX over rustc is 1.019 in the recorded run and 0.960, 1.028, 0.978
  in three repeats: parity within noise. The validator recomputes `competitive` false; the row stays R3.
- **R5 and R6 on Windows are not started.** The validator derives levels in order, so neither can be reached while
  R4 is withheld; their evidence fields could still be recorded.
- **To reach R4**: a real code-generation lead over rustc on this workload (the walk loop is memory-bound, so the
  lead has to come from the insert loop or start-up), a quieter host, or further workloads. No workload or
  competitor was dropped.
- The matrix test file is unchanged; `python -m xax_status_docs --write` regenerated the status blocks.

## Linux seed rotated to ledger 0026 — 2026-11-12

Built and run on commit `b2df99d`; committed on top of `745e801`, which changes no store, ledger line or seed. The seed is again the compiler of the committed request.

- **Seed:** `compiler/bootstrap/seed/xaxc-linux-x86_64` is now `7988e0d0…2fade9`, 31,907,179 bytes (was `fb31b03b…`,
  the same size). `selfbuild.sh` from `fb31b03b…`: two generations byte-identical, equal to `rotate-seed`'s result
  and to the hash the ledger 0026 record and the Windows seed's record name. `evolve.sh check` passes.
  `write-request` leaves the request store unchanged.
- **Correction to the section before this one:** its "`write-request` changes nothing" was not checked on the ledger
  0025 tree: the command had stopped on a missing module path and printed nothing that was read. It is checked here,
  on the ledger 0026 tree.
- **OI-55 cases:** `native/0024/probe.py`: 240 of 240 programs equal the reference executor.
  `native/0024/narrow_signed_compare.xax` builds to the same bytes as before (`39baf88c…`) and exits 0.
- **BBC:** the seed resolves `integration/bfx/bbc_request.xax` and builds `bbc.exe`: `a4717ac8…`, 36,323,328 bytes,
  the file the ledger 0026 section ran on Windows 11. Nothing of BBC was run again here.
- **Evidence:** `benchmarks/full_selfhost_evidence.json` and `python_free_seed_evidence.json` re-recorded under
  `XAX_REQUIRE_NATIVE=1`; status blocks regenerated.
- **Tests** (Linux x86-64, WSL 2, `XAX_REQUIRE_NATIVE=1`, four workers, `XAX_RAW_TRIALS=80`):
  `test_python_free_seed.py`, `test_store_regeneration.py`, `test_xax_selfhost_general_build.py`,
  `test_xax_selfhost_general_driver.py`, `test_xax_selfhost_x86_64_backend.py`,
  `test_x86_64_narrow_signed_compare.py`, `test_status_docs.py`, `test_agent_instructions.py` and
  `test_replacement_matrix.py`: 125 passed, 93 skipped, 4,845 subtests passed. The whole suite was not run again
  on this tree; its last run is the section before this one (ledger 0025).
- **Ledger replay:** `evolve.sh replay` with the new seed: 125 of 125 transactions give their recorded stores (58 min).
- **Not done:** OI-55's cases as PE programs through the Windows seed; the XAX-MCP pin; `tools/check.py`; OI-57;
  the AArch64 backends were not examined for OI-55's defect.

## Windows chains: improved batch, a faster C arm, R4 still withheld — 2026-11-12

Built and run on Windows 11 with the Windows seed (`e2f68c00…`), on commit `cdf7eb5`. No store, ledger line or seed changes.

- **Workload batch:** `compiler/benchmarks/windows_chains/chains.batch` is rewritten in the lookup walk (masked
  links over 2^21-slot views, raw bucket head kept for the prefetch, `steps` and `found` kept out of frame slots).
  `chains.exe` is `90e48100…`, 2,560 bytes, same output.
- **New arm:** `chains_soa.c`, C with the XAX arm's data layout. It is the fastest arm and is now in the comparison.
- **Measurement** (`compiler/benchmarks/windows_chains_soa_evidence.json`, four runs of six arms): XAX median 122
  to 132 ms; `rustc -O3` 135 to 152 ms (XAX 0.87x to 0.92x); `chains_soa.c` 97 to 112 ms (XAX 1.19x to 1.26x).
  The matrix row stays R3 with `competitive` false; it now points at this record.
- **Causes:** `XAX_OPEN_ISSUES.md` OI-58: the allocator's loop-slot rule puts `steps` in a frame slot on Win64, the
  prefetch pass matches one program shape, the walk closes on the link test, and code placement alone moves the
  result by up to 25%.
- **Supersedes** the result of "Windows R4 measured and withheld" above (parity with rustc): that record stays as
  the first batch's measurement.
- **Not done:** the backend changes OI-58 names (native transactions, then both seeds and BBC); R5 and R6 on
  Windows, which the matrix cannot derive while R4 is unmet; a second workload; a quiet host.
- **Tests:** `tests/test_replacement_matrix.py` and `tests/test_status_docs.py` pass (19) on Windows; nothing else
  was run.

## Windows maintenance cycle recorded on xbench (R5 evidence; R6 not yet) — 2026-11-12

Run on Windows 11 with the Windows seed (`e2f68c00…`) only, on commit `f114fb4`. No store, ledger line or seed changes.

- **Application:** `xbench`, the timing harness of `compiler/benchmarks/windows_chains` (4 functions, root `eb64f934…`).
- **Cycle** (`compiler/benchmarks/r5_windows_xbench_maintenance_evidence.json`, `compiler/benchmarks/windows_xbench`):
  request "50 rounds per arm instead of 34"; three views read through `xaxc edit` (11,357 bytes); one edit,
  `const N23 50` (an 83-byte batch); `verify` exit 0; new root `3b945072…`; rebuilt with `resolve` and `build`
  (3,584 bytes before and after). The same batch on the new store is rejected (`WORKSPACE-EXPECTED-ROOT`).
- **Tests:** one arm gives 34 lines before and 50 after; three arms 102 and 150; a child's exit status 7 is reported
  in every line; line format and rotation unchanged. The checks were shell commands.
- **Benchmark:** child time reported by each generation for the same program, three alternating runs: 0.109 s before,
  0.101 s after; run medians ranged 0.096 to 0.140 s, so no difference is shown, and none is expected.
- **Matrix:** `autonomous_maintenance` is EXECUTED with this record; `xax_only_application` is PROTOTYPE: the
  application's logic, compiler and both releases are XAX, its tests are not. The row stays R3: R5 and R6 are not
  derived while R4 is unmet.
- **Not done:** tests for `xbench` written in XAX; generation 1 adopted as the committed `xbench.batch`; the backend
  changes of OI-58.
- **Tests:** `tests/test_replacement_matrix.py` and `tests/test_status_docs.py` pass (19) on Windows.

## Ledger 0027 (loop-slot rule) tried and dropped; OI-59 found — 2026-11-13

Worked on top of `65bce1e`. Nothing of the attempt is committed: no store, ledger line, seed or BBC change.

- **Attempt:** a native batch per store (x86-64 backend, driver, request) that makes `loop_slots` reject a slot class
  written by a cyclic block holding no member (OI-58 item 1), with the same rule in the reference. The first form read
  a reachability matrix the function no longer has (ADR-365) and disagreed with the reference on `chains-soa`; the
  second used the per-block cycle flags and agreed with it.
- **What worked:** the Linux self-build reached a fixed point at the third generation (`ca87a63c…`, 31,511,387 bytes);
  the Windows seed cut from the rebuilt `bbc.xax` reached its fixed point on Windows 11 (`851776f3…`); the Windows
  `chains` walk kept `steps` in a register without the program's workaround; 125 seed-following tests passed.
- **Why it was dropped:** the new compiler rejects a correctly Ed25519-signed package (`TRUST-SIGNATURE-REQUIRED`) where
  the committed seed and the reference accept it: B3 is lost in `bench_full_selfhost`'s record. A scratch differential
  over nested loops then showed that the reference register path already miscompiles such functions, and that the
  change made the native compiler emit the reference's bytes for them (`XAX_OPEN_ISSUES.md` OI-59).
- **Windows chains** with the change: 1.17x to 1.41x the C twin (`chains_soa.c`), 0.77x to 0.94x rustc, the same as
  the committed batch with its workaround; R4 stays withheld (OI-58).
- **Host change:** WSL 2 (Ubuntu-24.04-D) now has clang 18.1.3 (apt) and rustc 1.97.0 (rustup), the versions of the
  host that recorded `oi37_chains_evidence.json`.
- **Repository on Windows:** `compiler/bootstrap/evolution/LEDGER` (file) and `compiler/bootstrap/evolution/ledger/`
  (directory) collide on a case-insensitive file system; a Windows checkout shows `LEDGER` deleted.
- **Next:** OI-59 (the reference fault, then the native compiler against the same family), then OI-58.

## OI-59 diagnosed: edge copies overwrite shared edge spill slots; reference fixed — 2026-11-13

- **Cause:** `copy_edge` stores frame-word destinations before later moves of the same edge read them; edge spill
  slots are shared across blocks. Traced on a five-block function with 8 allocatable registers. The native general
  backend has the same two phases, so the committed compiler carries the fault (`XAX_OPEN_ISSUES.md` OI-59, which
  also corrects its first version: those results came from the native backend through `compile_linux_executable`'s
  default mode).
- **Reference fix:** `compiler/reference/xax_x86_64_regalloc.py` stages every source in a word the edge writes into a
  free dynamic spill slot first. The family's programs now equal the executor (before: 1 to 9 of 40 wrong).
- **Tests** (Linux x86-64, WSL 2, `XAX_REQUIRE_NATIVE=1`): `test_xax_regalloc_differential.py`,
  `test_xax_x86_64_codegen.py`, `test_x86_64_optimizations.py`, `test_xax_chains.py`, `test_xax_linux.py` pass (43);
  `test_xax_selfhost_general.py`, `_general_build.py`, `_general_rejects.py` pass; `_general_view.py` has its 7 OI-57
  failures with and without the change.
- **Not done:** the native transaction (the edge-copy code of the native general backend), seeds, BBC.

## Windows evolution ledger paths coexist — 2026-11-13

The native ledger tool directory is now `compiler/bootstrap/evolution/ledger-tool/`,
so it coexists with the tracked `evolution/LEDGER` file on case-insensitive Windows
filesystems. The native stores and construction batches are unchanged. Only the
wrapper's program path and the copy-based evolution test's fixture path changed;
the wrapper is checked out with LF line endings for execution under WSL.

Validation: `sh compiler/bootstrap/evolution/evolve.sh check` reports every chain
at its committed store. With `XAX_REQUIRE_NATIVE=1`, the evolution copy/apply test
passes (1 test, 179.43 seconds). This resolves the Windows checkout collision
recorded above; native snapshot mutation work and OI-59 remain separate.

## Ledger 0027 (edge-copy staging), both seeds, four rows at R3 — 2026-11-13

Built on Linux x86-64 (WSL 2) and Windows 11 (build 26300), on top of `43054ce`.

- **Ledger 0027** (ADR-398, OI-59 fixed): the general backend's edge-copy function stages every source that sits in a
  frame word the same edge writes, as the reference does since `b137b66`; batches
  `0027-edge-copy-staging-x86-64.batch`, `0027-edge-copy-staging.batch`, `0027-edge-copy-staging-request.batch` on
  `xax_x86_64_general.xax`, the driver and the request store, applied with `evolve.sh apply`.
- **Linux seed:** `selfbuild.sh` gives generations that differ (the first is still the old compiler's code); the
  second rebuilds itself byte for byte (`59588633…`, 31,912,763 bytes, was 31,907,179). `rotate-seed` twice; the seed
  is that fixed point and the pins follow. `write-request` leaves the request unchanged.
- **BBC and the Windows seed:** `bbc.xax` and `bbc_request.xax` rebuilt with `rebuild.sh` from the 0027 batches. The
  Windows seed cut from them on Windows 11: the ledger 0026 seed built generation 1, generations 2 and 3 are equal
  (`91ce2a71…`, 31,964,672 bytes); new entry handles `F598`, `F988`, `F125`. The Windows `chains.exe` and `xbench.exe`
  built by it are byte-identical to the committed ones (`90e48100…`, `148fdd7a…`).
- **Correctness:** the OI-59 family (nested loops carrying 8 to 21 values) returns the executor's result for every
  program with the new backend (before: 1 to 9 of 40 wrong). The two Ed25519 trust cases of `bench_full_selfhost`'s
  corpus are images again (the first, dropped version of ledger 0027 had lost them).
- **Records:** `python_free_seed_evidence.json` and `full_selfhost_evidence.json` re-recorded with `XAX_REQUIRE_NATIVE=1`;
  B0 to B6 hold. The Linux `chains` artifacts are unchanged, so `oi37_chains_evidence.json` stands.
- **Tests** (Linux x86-64, WSL 2, `XAX_REQUIRE_NATIVE=1`, four workers, `XAX_RAW_TRIALS=80`): store regeneration,
  general build, driver, x86-64 backend, narrow signed compare, chains, x86-64 optimizations, register-allocator
  differential, evolution, Python-free seed, status docs, agent instructions, replacement matrix, general, general
  rejects, build and Linux: 205 passed, 96 skipped, 5,097 subtests passed (1 h 14 min). On Windows 11,
  `test_store_regeneration.py` now collects and runs: 65 passed, 93 skipped (the native replays need the Linux seed).
- **Host audit** (OI-60): the compiler is host-neutral; the ledger path collision is fixed (`ledger-tool/`, `43054ce`);
  `*.sh`, `*.batch` and `LEDGER` keep LF on every host; the reference names the PE identity once
  (`PE_HOSTED_IDENTITY`); OI-58 item 1's register-count explanation is corrected. Left open: OI-60.
- **Matrix** (ADR-399): `aarch64-baremetal` R2 to R3, `browser-web` R2 to R3, `wasm32-wasi` R1 to R3 and
  `gpu-spirv-cuda-metal-dxil` R1 to R3, each with a practical application (SHA-256 firmware under QEMU, Game of Life
  in Chrome, a `wc` counter under Node WASI, a fingerprint kernel on an RTX 3060 and an AMD iGPU through an XAX Vulkan
  host). `wasm32-core` and `accelerator-simt-packet` are removed. RISC-V is deferred.
- **Not done:** OI-60; RISC-V; R4 evidence for the four new R3 rows; tests for the Windows seed.
## Native resolved-snapshot mutation handoff — 2026-11-13

Ledger 0028 and `compiler/bootstrap/evolution/native/0028/README.md` describe
native snapshot ancestry rebuilding after the upstream ledger-0027 backend fix.
Both production stores, both rebuilt BBC stores and the Windows compiler entry
batches follow this transaction. Current seed identities are pinned in
`xax_selfhost_seed` and `compiler/bootstrap/windows/seed.json`; independent native
fixed points, JVM behavior, metadata/canonical-collection controls and BBC checks
are recorded in `compiler/benchmarks/snapshot_mutation_20261113_evidence.json`.

Run native `verify` before accepting any edited candidate. A result-type mutation
can pass edit staging and fail semantic verification. Signed-package changes,
signature/provenance rewriting and recursion-group users remain unsupported.
Keep the historical generator identities separate from their natively evolved
successors (`edit_begin` and `edit_next` now join the existing helper exclusions).
Full bootstrap levels come only from the executed benchmark records and their
ordinary status derivation.

## Build/rotation campaign, steps 2–4 — 2026-11-15

Base `main` = `897002e` (ledger 0032, 142 transactions, nothing pending). Execution order: RFC
`docs/proposals/build-bootstrap-rotation-rfc.md` §13.7. Every PR below waits for the owner's merge. Several append
to `XAX_STATE.md` or edit `XAX_OPEN_ISSUES.md`, so later merges may need a trivial rebase.

- **Step 2 (phase 0):** ADR-404 and the AGENTS.md amendment (rotation, full evidence and BBC's rebuild once per
  release; driver transactions on `release/<ledger>`). [PR #59](https://github.com/MrxSiN/XAX/pull/59). Steps 7 and
  9 wait for its merge.
- **Step 3 (phase 2):** profile of one driver `edit` and `verify` in WSL, and per-store replay times. File I/O is
  under 0.4 s of 40 s; peak RSS is 2.26 GB (edit) and 1.61 GB (verify); the RFC's 6.1 GB is corrected.
  [PR #62](https://github.com/MrxSiN/XAX/pull/62).
- **Step 4 (batch S):**
  - OI-55 closed: Windows-seed cases, 3,840 of 3,840 equal the executor. [PR #63](https://github.com/MrxSiN/XAX/pull/63)
  - OI-57 closed: the reference folds as ledger 0022 does. [PR #64](https://github.com/MrxSiN/XAX/pull/64)
  - Status lines: OI-21 to OI-24 closed; OI-15, 18 and 19 kept open, each missing one criterion.
    [PR #60](https://github.com/MrxSiN/XAX/pull/60)
  - OI-34 and OI-51 checked, both still open. [PR #61](https://github.com/MrxSiN/XAX/pull/61)
- **Tests run** (results in the `XAX_STATE.md` sections of 2026-11-15):
  - `test_x86_64_narrow_signed_compare.py` on Windows 11: 6 passed, 3,846 subtests.
  - `test_xax_selfhost_general_view.py` in WSL with `XAX_REQUIRE_NATIVE=1`: 17 passed.
  - 42 reference-x86-64 files in WSL: 413 passed, 6 environmental failures (no `node`, no JDK jmods; also on main).
  - 7 Windows reference files: 22 passed.
  - Not run: the full suite (by design); `test_xax_selfhost_compiler_fixed_point.py`; `test_the_compiler_replays_the_ledger`
    on its own.
- **Identities:**
  - Linux seed `0cd26742…` (31,942,651 bytes).
  - Windows seed `e88877d1…` (31,993,856 bytes).
  - Request `8345f64d…`; `hosted_sha256` `ff9dfa42…`; Windows `result_sha256` `5bf65de6…` (`windows/seed.json`).
- **Runs in progress:** none. WSL logs: `/root/work/profile/profile-20261115.log`, `/root/work/oi57-run1.log`,
  `/root/work/oi57-related.log`, `/root/work/oi57-related2.log`. `/root/work/campaign` is detached at `897002e`, and its
  `reference/xax_x86_64_regalloc.py` holds PR #64's version (restore it with `git checkout` before other work).
  `strace` is now installed in WSL.
- **WSL environment gaps:** no `node` and no JDK `jmods`, so Wasm and JVM-import tests fail there. One worker of the
  42-file run peaked at 11.6 GB RSS, so keep `-n 4` or fewer.
- **Blockers:** none new. Steps 7 and 9 need PR #59 merged.
- **Next step:** step 5. Write the native request tool `request <driver> <target> <out>` and the Windows hosting
  generator, then run their oracle checks at ledger 0032 before any driver change:
  - the Linux request equals the committed `8345f64d…` and the reference `compiler_request`;
  - the hosted store equals `ff9dfa42…`;
  - the Windows request equals `5bf65de6…`;
  - its build equals `e88877d1…`.
  Only then delete `hosting.batch` and `pe_target.edit`. Steps 6 and 8 follow; step 8 may start in parallel.

## Build/rotation campaign: step 5 started (request tool) — 2026-11-15

`main` = `6b47cea`. On the owner's instruction in chat, PRs #59–#65 were merged (phase 0 ADR-404, the phase 2
profile, OI-55, OI-57, the OI status lines, the OI-34/OI-51 checks, the previous handoff).

- **Done, open:** [PR #66](https://github.com/MrxSiN/XAX/pull/66), the native request tool
  (`compiler/bootstrap/evolution/request-tool/`). At ledger 0032 its output equals the committed request and the
  reference `compiler_request` byte for byte (`8345f64d…`), EXECUTED in WSL with the pinned Linux seed.
  `tests/test_request_tool.py`: 3 passed.
- **Identities:** Linux seed `0cd26742…`, Windows seed `e88877d1…`, LEDGER head ledger 0032 (142 transactions).
- **Runs in progress:** none. WSL scratch: `/root/work/rt/`. `/root/work/campaign` is detached at `d382e00` (the PR
  branch). `/tmp` in WSL does not survive between `wsl.exe` calls, so keep outputs under `/root/work`.
- **Verifier and backend rules learned while writing the tool** (native batch authoring; see its README):
  - an access through `ptr<bitsN>` must be N/8 bytes wide;
  - a cast from `ptr<bits8>` to `ptr<bits32>` is declined (verify exit 2, no record);
  - a function has at most one machine return value and at most four machine parameters, and a call at most four
    machine inputs;
  - every heap view needs its own memory-effect token (`MEMORY-EFFECT-PROVENANCE`), so an entry takes one memory
    parameter per view;
  - `heap.view`'s second attribute must equal the pointer's alignment;
  - the startup `arg_copy` does not NUL-terminate;
  - `xaxc edit` verifies its input store first, so an unverified candidate cannot be viewed.
- **Next step (rest of step 5):** the Windows hosting generator. It takes the request tool with a PE target and a
  frozen `windows/host_layer.xax` (RFC §7), rewrites main's host-function calls and startup reads by CID, and adds
  `@XAXC`. Its oracle checks use the ledger 0032 files, which git keeps after later ledgers too:
  - the hosted store equals `ff9dfa42…`;
  - the Windows request equals `5bf65de6…`;
  - its build equals `e88877d1…`.
  Then delete `hosting.batch` and `pe_target.edit`. After that, step 6 (`derived` line), with steps 7 and 8 as the
  RFC orders them.

## Build/rotation campaign: step 5 done (Windows generator) — 2026-11-15

`main` = `d47ba6d` (PR #66, the request tool, merged on the owner's instruction). This PR completes step 5.

- `compiler/bootstrap/windows/generator/` derives the Windows seed's request from the shared request.
- At ledger 0032 every oracle matched (batch, record, hosted store, request, the build `e88877d1…`), so
  `hosting.batch` and `pe_target.edit` are deleted (`XAX_STATE.md`, same date).
- After a future driver change, run `sh windows/generator/generate.sh` instead of rewriting handles.
- **Next step:** step 6. First the ledger tool accepts the `derived <store> <final blob> <tool root>` line, in its
  own commit, with every old line still accepted. Then LEDGER gets
  `derived seed/xax_compiler_request.xax <blob> <request-tool root>`, and `check` requires committed request =
  `request(driver)`. Steps 7 and 8 follow (step 2 / PR #59 is merged).
- Runs in progress: none. WSL scratch is `/root/work/win/`, holding the chain log and the cross-built
  `xaxc_win.exe`.

## Build/rotation campaign: step 6 done (derived request) — 2026-11-15

`main` = `2595e42` (PR #67 merged on the owner's instruction). This PR: the ledger tool reads `derived` lines, and
`LEDGER` marks the request as derived. From now on, a production driver change is one transaction on the driver
only, applied with `evolve.sh apply`, which rewrites the request. Windows requests come from
`windows/generator/generate.sh` (AGENTS.md updated).

- **Next step:** step 7. Cut `release/0033` from `main` and start batch C with C-x86: the OI-58 slot rule and native
  PE stack probes for frames over 4 KiB. Each sub-batch is a PR into the release branch, tested with C1 (and C2 for
  x86-64 code generation). Step 8 (V2 evidence runner, `rotate.sh`) can run in parallel on `main`.
- Runs in progress: none. WSL scratch: `/root/work/step6b` (a copy of `bootstrap/` with a test transaction; it can
  be deleted) and `/root/work/step6.log`.

## Build/rotation campaign: step 7 started (C-x86) — 2026-11-16

`main` = `660f9eb`, unchanged this session. `release/0033` is cut from it and pushed. Re-verified at the start:
no open PRs; issues #47, #48, #49, #51, #55 open; both seeds at their pins (`0cd26742…`, `e88877d1…`);
`evolve.sh check` passes.

- **Done (PRs open, owner to merge):**
  - [#69](https://github.com/MrxSiN/XAX/pull/69) into `release/0033` (`2220530`): ledger 0033, OI-58 item 1, the
    loop-slot rule, native and reference.
  - [#71](https://github.com/MrxSiN/XAX/pull/71), stacked on #69 (`0bc8e85`): ledger 0034, the OI-56 note, PE stack
    probes. Retarget it to `release/0033` after #69 merges.
- **Tests run:** listed in `XAX_STATE.md` (2026-11-16). Known failure on the release branch:
  `test_xax_chains.py::test_committed_artifact_identity_reproduces`. The `xax_link` chains executable has new bytes,
  `oi37_chains_evidence.json` is historical, and a new chains record is due at the release.
- **Compilers in use:** the pinned Linux seed. Candidates (WSL, not seeds): 0033 C1 `64fb4180…`, C2 = C3
  `daeeff12…` (`/root/work/sb0033a`); 0033+0034 C1 `738a89f5…`, C2 `e64a0291…` (`/root/work/sb0034`).
- **WSL working clone:** `/root/work/campaign` is on `c-x86-pe-probes` (equal to the pushed branch). A `main`
  worktree is at `/root/work/mainwt`. `/root/work/x86v` holds the 0033 views of `xax_x86_64_general.xax`.
- **Runs in progress:** none.
- **Blockers:** none. OI-58 stays open: the Windows `chains` measurement without its workaround, and the lead over
  every arm, need the release's Windows seed. The OI-56 note's DLL run also waits for the release's Windows confirm.
- **Learned:** the native edit engine rejects a batch that redefines both a function and a caller of it, in either
  `replace` order. Split such a change into two transactions. Driver functions are often not byte-twins of the
  backend store's (31 of 235 differ). Find a driver twin read-only with the reference reader, by walking up from a
  distinctive constant to its functions.
- **Next step:** C-a64 (OI-49), a branch from `release/0033` (stacked on #71 until #69 and #71 merge). After it,
  C-jvm (#49 with an ADR, then #48) and C-cap (OI-54 steps, OI-52 R2). In parallel on `main`, step 8's phase 3: the
  corpus input measurement is done (`XAX_STATE.md`). The external input files of the build cases still need
  counting, then the decision whether to freeze the corpus as data.

## Build/rotation campaign: release 0033 done — 2026-11-16

Merged by the agent on the owner's chat instruction ("merge it yourself with gh pr merge --merge" once a PR's
targeted tests pass). PRs: [#69](https://github.com/MrxSiN/XAX/pull/69), [#71](https://github.com/MrxSiN/XAX/pull/71)
(C-x86) and [#73](https://github.com/MrxSiN/XAX/pull/73) (C-a64) into `release/0033`;
[#70](https://github.com/MrxSiN/XAX/pull/70) (the owner's ADR-405), [#72](https://github.com/MrxSiN/XAX/pull/72) and
[#74](https://github.com/MrxSiN/XAX/pull/74) (ADR-406, the plan change) into `main`; then the rotation PR and the
release PR (this section's).

- **Seeds now**: Linux `36e2b756…` (31,549,147 bytes), Windows `ae43e32f…` (31,602,176 bytes), both at ledger 0035.
  Results are in `XAX_STATE.md` (2026-11-16, release 0033).
- **Calls made overnight** (recorded):
  1. C-jvm and C-cap were moved to the next release, because the JVM backend's emission is in single 41,000–46,000-line
     functions and OI-54 needs new layouts. ADR-406 designs #49.
  2. The chains and filestat evidence go into new files; the old records and the matrix's R4 citations stay.
  3. The graph-decoder fuzz test runs 3,000 trials, not 1,500.
  4. `qemu-user-static` is installed in WSL, with a `qemu-aarch64` link in `/usr/local/bin`.
  5. BBC's `check.py` ran in WSL with a scratch `wine` shim that executes Windows files natively through interop.
  6. BBC's local `build/bbc.exe` is the new one; the old one is `build/bbc.exe.0032`.
- **Runs in progress**: none. Logs: `/root/work/logs/{replay-0035,rotation-0033,full-0033,pfs-0033,suite-0033,bbc-check-0033b}.log`.
- **Open**: OI-58 (the Windows measurement), the OI-56 note's DLL run, OI-49 closes once the Android-target build is
  run (the fix is in the seed now), #47, #48, #49, #51, #55.
- **Next step**: step 8 on `main`. For phase 3, count the build cases' external input files (the corpus stores are
  about 411 KB generated), then write the V2 runner and evaluator; then phase 6 (`rotate.sh`, `RELEASES`, `POLICY`).
  After that, the next release branch with C-jvm (#49 per ADR-406, then #48) and C-cap.

## Build/rotation campaign: after release 0033 — 2026-11-16

`main` = `1f2fc4c` (release PR [#76](https://github.com/MrxSiN/XAX/pull/76)), equal to `release/0033`. No open PRs.
Seeds: Linux `36e2b756…`, Windows `ae43e32f…` (ledger 0035). `evolve.sh check` passes on `main`.

- **Phase 3 size check done** (RFC §13.7, the 2026-11-16 measurement): the generated corpus inputs are 474,826 bytes in
  132 files, so the corpus is frozen as data.
- **Runs in progress**: none.
- **Exact next step**: phase 3 in one PR on `main`. Write the native evidence runner (`bootstrap/evidence/`: a program
  like `ledger-tool/`, plus an `sh` wrapper). It reads a frozen corpus manifest (case, command, input paths or
  committed store paths, expected outcome), runs each case once per context, and writes the V2 record (§4). Freezing
  needs a one-time export of the 132 generated files and the reference outcomes: do it from `bench_full_selfhost.corpus()`
  with a scratch script that is not committed, and record that command in the PR as the oracle's. Then move the Python
  evaluator to `reference/` and make the native evaluator agree with it on the V1 record and on mutated copies. After
  phase 3: phase 6 (`rotate.sh`, `RELEASES`, `POLICY`), then the next release branch with C-jvm (ADR-406) and C-cap.

## Build/rotation campaign: phase 3 done (evidence V2) — 2026-11-16

`main` = `92ae7cd` ([#78](https://github.com/MrxSiN/XAX/pull/78), merged by the agent on the owner's standing
instruction). No compiler store, CID or seed byte changed. Seeds unchanged: Linux `36e2b756…`, Windows `ae43e32f…`
(ledger 0035). `evolve.sh check` passes on `92ae7cd` (WSL).

- **Done:** `compiler/bootstrap/evidence/`: the frozen corpus (`CORPUS`, `inputs/`, `SNAPSHOTS`), the native program
  `xax_evidence` (`sha`, `elf`, `diag`, `plan`, `levels`; SHA-256 written in XAX), and `run.sh`, which writes the V2
  line record. `src/xax_selfhost.py` moved to `reference/` as the oracle. ADR-407 records the calls; the RFC has a
  phase 3 note. The oracle's export command and scratch script are in #78's description.
- **Calls made** (ADR-407): the V2 record is line text, not JSON. The native evaluator reads only V2. Agreement on V1
  is shown in `tests/test_evidence_v2.py` by writing the V1 record and 15 mutated copies as V2 records. B6's probe
  now edits the status program, a frozen store. The corpus directory is `inputs/`, because `CORPUS` and `corpus/`
  collide on Windows. `RELEASES` and `POLICY` move to phase 6.
- **Tests:** `test_evidence_v2` passes (4 tests, 16 subtests). The WSL targeted run gave 24 passed and 1 failed; the
  failure is the baseline `test_every_b1_entry_is_bound_to_the_committed_store`. `run.sh quick` took 10 min 50 s
  and the record's levels are B0–B5 1, B6 0 (replay not run), rotated 1, python 0.
- **Runs in progress:** none. Logs: `/root/work/logs/ev-run1.log`, `/root/work/logs/ev-tests.log`; the quick record
  is at `/root/work/p3/run1/record` (WSL).
- **Not done yet:** `bootstrap_status` still reads the V1 JSON record. The next rotation records V2 with
  `sh compiler/bootstrap/evidence/run.sh <out>` (a full run, about 90 min including C1's ledger replay), commits the
  record, and points the status derivation at its native `levels`.
- **Exact next step:** phase 6 on `main`. Write `rotate.sh build|confirm|state|gate` in `bootstrap/seed/`, with
  `RELEASES` and `POLICY` (RFC §3, §8, §9). Put its logic in a native batch on `../evolution/ledger-tool/seed.xax`
  and reuse `evidence/evidence.batch`'s helpers (`@fend`, `@nextline`, `@fld`, `@dnum`, `@put`, `@s256`); see
  `bootstrap/evidence/README.md`. Probe running the Windows seed through WSL interop (§8). After that: the native
  oracle (ADR-405), then `release/0036` (C-jvm, C-cap).

## Build/rotation campaign: phase 6 done (RELEASES, POLICY, rotate.sh) — 2026-11-16

`main` = `552234a` ([#80](https://github.com/MrxSiN/XAX/pull/80)). No compiler store or seed changed. Seeds unchanged:
Linux `36e2b756…`, Windows `ae43e32f…` (ledger 0035). `rotate.sh gate` passes on the committed tree (profile released).

- **Done:** `compiler/bootstrap/RELEASES` (release 0033 restated from its committed evidence) and `POLICY`. The
  native `seed/rotate-tool/xax_rotate` provides `state`, `tests`, `pin`, `id` and `valid`, and `seed/rotate.sh` runs
  `build [--dry]`, `confirm`, `gate`, `state` and `validate`. Decisions are in ADR-408.
- **Executed:** the interop probe (the Windows seed from WSL gives the same bytes as from Git Bash and as the Linux
  seed); a dry rotation that rebuilt both pins byte for byte (9 min 42 s); and on a scratch copy, `confirm` for
  both hosts (Windows through interop, 9 min 35 s; Linux, 6 min 17 s), after which the state read
  `profile candidate`. `test_rotate_tool` passes (4 tests).
- **Calls made:**
  - `SEED_SHA256` and `windows/seed.json` stay until the first release made by `rotate.sh`; a test requires them
    to equal the pins.
  - The §9 repair-diff guard is not built.
  - `selfbuild.sh` is unchanged.
  - `confirm` runs an executable copy of the Windows seed, because a Linux checkout drops the `.exe`'s execute bit.
- **Runs in progress:** none. Logs: `/root/work/logs/rot-{dry,confirm-win,confirm-win2,confirm-linux}.log`; the scratch
  copy is `/root/work/p6/boot` (WSL).
- **Next release, with the new tools:** cut `release/0036`; land the C-jvm and C-cap sub-batches; run
  `rotate.sh build 0036`; run `confirm` for both hosts; run `sh evidence/run.sh <out>` (full, with the replay); run
  `validate <out>/record`. Then commit the V2 record, point `bootstrap_status` at the native levels, retire the older
  pins, and amend AGENTS.md's seed rule.
- **Exact next step:** step 3, the native oracle (ADR-405), a roadmap item. Begin with a design note for a native XAX
  reference executor that interprets canonical graphs (no code shared with the backends, nothing generated from the
  compiler's stores), scoped first to x86-64 register lowering's corpus. Alternatively, start step 4
  (`release/0036`, #49 per ADR-406) if the release is more urgent; neither depends on the other.

## Native oracle: design and slice 1 done — 2026-11-16

`main` = `d4379fa`. PRs: [#82](https://github.com/MrxSiN/XAX/pull/82) (design, `docs/proposals/native-oracle.md`) and
[#83](https://github.com/MrxSiN/XAX/pull/83) (slice 1). No compiler store, CID or seed changed. Seeds unchanged:
`36e2b756…` and `ae43e32f…`.

- **Done:** `compiler/bootstrap/oracle/xax_oracle` (native, hand-written batch on the ledger tool's seed; shares no
  compiler code). Slice 1 covers integer arithmetic, compares, truncation and extension, rotation, direct calls and
  the four terminators. The Python and native executors agree on all 160 programs of the x86-64 register-lowering
  corpus (`benchmarks/oracle_x86_64_regalloc_evidence.json`, EXECUTED). `test_xax_regalloc_differential` therefore
  now compares native code with the native oracle (ADR-405 (4)), and `test_native_oracle` keeps checking that both
  oracles agree.
- **Found and fixed during the work:** the decimal printer the tools share looped forever at 10^19 and above. The
  oracle's copy (`@wdec`) is fixed. The copies in `xax_evidence` (`@putd`) and `xax_rotate` (`@decc`) only print
  counts and sizes, far below that, and are left as they are; note it if one ever prints a 64-bit value.
- **Calls made:** the oracle does not verify, because the harness verifies first, as `execute` does. A non-`bits`
  type declines as `decline 0`. Fuel exhaustion is reported but never compared with Python's, because the units may
  differ.
- **Next:** in order of the design's §4,
  - slice 1 for `test_x86_64_narrow_signed_compare` and `test_native_branch_fusion` (they may need only the same
    operations: run the agreement first);
  - slice 2 (recursion groups);
  - slice 3 (views and memory);
  - or step 4, `release/0036` (C-jvm per ADR-406, then C-cap), which is the first release made with `rotate.sh`.

## Native oracle: slice 1 widened, slice 2 done — 2026-11-16

`main` = `c2bdb48`. PRs: [#85](https://github.com/MrxSiN/XAX/pull/85) (narrow compare and branch fusion) and
[#86](https://github.com/MrxSiN/XAX/pull/86) (slice 2, recursion groups). No compiler store or seed changed.

- **Areas checked against the native oracle on Linux x86-64 (ADR-405 (4)):**
  - x86-64 register lowering (160 programs);
  - narrow and signed compare (3,840 cases);
  - compare after branch (6 cases);
  - recursion groups (10 cases).
  Evidence: `benchmarks/oracle_x86_64_regalloc_evidence.json`, `oracle_x86_64_compare_evidence.json` and
  `oracle_recursion_evidence.json`.
- **Windows:** the oracle is a Linux program, so these tests use `oracle_execute` (`tests/test_native_oracle.py`).
  That is the native oracle on Linux x86-64 and the Python executor elsewhere (ADR-405 (3)). The Python executor
  cannot be retired for these areas until the oracle runs on Windows, by building it as a PE through the Windows
  hosting generator or a host layer.
- **Oracle store now:** `2f4ce48c…` (executable `2805816c…`, 18,178 bytes, built by the pinned seed).
- **Next:**
  - slice 3: heap views, checked and growable loads and stores, stack allocation, address offset and pointer
    rebase (`test_xax_x86_64_views`, `test_xax_byte_view_widening`, `test_xax_pointer_rebase`). It needs a memory
    model: an allocation table of base, extent and element per region, plus bounds and alignment traps exactly
    as `_execute_graph` raises them. Read that function's memory cases first.
  - or step 4, `release/0036`.

## Release 0036 started: #49 part 1, the verifier — 2026-11-16

`release/0036` was cut from `main` `991ef7a`. PR [#88](https://github.com/MrxSiN/XAX/pull/88) (`jvm-catch-abis`, commits
`5dfc89b` and `df29469`) goes into it. Merged by the agent on the owner's standing instruction once its tests passed.

- **Done:** the verifier accepts the three catching JVM ABIs of ADR-406. These are native transactions on
  `xax_op_typing.xax` and the driver, and the derived request follows:
  - ledger 0036: op-typing F61 (driver F716), the `FOREIGN-CALL-ABI` diagnostic's list;
  - ledger 0036 b: op-typing F9 (driver F90), the facts program's byte compares that decide acceptance.
  The reference `FOREIGN_ABIS` lists the same three names. The JVM backends still reject them with
  `JVM-FOREIGN-ABI`, which `tests/test_jvm_catch_abis.py` checks.
- **Tests (EXECUTED):**
  - WSL, `XAX_REQUIRE_NATIVE=1`: 94 passed, 0 failed (store regeneration, facts, typing, verify, verify-exact and
    catch ABIs). Windows: the new test passes.
  - C1 (`/root/work/c1-0036b/C1`): it verifies the three catching stores, which the seed rejects. The
    `bench_full_selfhost.corpus()` differential, seed against C1, found 0 of 198 cases different.
  - `evolve.sh check` passes.
- **Seeds:** unchanged (Linux `36e2b756…`, Windows `ae43e32f…`). The release is not rotated yet.
- **Logs:** `/root/work/logs/{c1-0036b,diff-0036a,slice1-tests,catch-tests}.log`.
- **How the patch batches were made:** each is a whole-function `define`/`replace`. A scratch script appended the
  table entries to the function's view and renumbered the nodes; it is not committed. Only the op-typing store and
  the driver hold these two functions (checked over all 29 bootstrap stores).
- **C-jvm plan for #49 (ADR-406), made from the native stores** (function numbers are `xax_jvm_general.xax`'s at its
  committed root `31f5aa52…`; the driver holds 94 of its 97 functions, `xax_android.xax` all 97, so each JVM slice is
  three batches like ledger 0035):
  1. **Verifier (done, ledger 0036 and 0036 b, this release).** Op-typing F61 is only the `FOREIGN-CALL-ABI`
     diagnostic's list; the acceptance is the facts program's byte-compare chain in op-typing F9. Both now hold the
     three names.
  2. **Classification (F38, 45,641 lines, 787 blocks).** F38 is `_foreign_member`: it compares the ABI bytes in
     branchy chains (the `jvm-invokestatic` 16-byte compare appears about 6 times, at view lines 2831, 10989, 15312,
     …) and builds the member record. The planned change is one insertion before the first chain: when the ABI is a
     catching one, compare against the base name (length minus 6), check the last output is
     `jvm-ref:Ljava/lang/Throwable;`, drop it from the outputs, and mark the member record. Every later chain then
     classifies the base ABI unchanged. The insertion point is F38's B87: its parameters P1064 and P1065 are the ABI's
     length and start (B84 has just checked that the ABI, library and name blobs are nonempty), and B87's edges thread
     them through every later block, so replacing P1064 by the adjusted length in B87's nodes and edges is enough. First find the member record's layout (where the opcode, the interface flag
     and the output count are stored) by following the stores after the `invokevirtual` chain.
  3. **Emission (F83 44,675 lines and F84 9,724 lines emit nodes; the invoke opcodes 182/184/185 appear there).** At a
     marked call: label before the invoke, label after it, store the result and `aconst_null` into the throwable's
     local, `goto` the join; the handler stores the throwable and the result's zero; the join is a branch target.
  4. **Frames and stack depth.** The handler is a branch target whose frame has one stack item (`Throwable`); the
     uniform frame elsewhere is unchanged. F95 (33,050 lines) is the next place to read: it calls the pool and frame
     helpers.
  5. **Code attribute (F12, 5,088 lines).** F12 writes `StackMapTable` and `LineNumberTable` (their bytes are at view
     lines 1448 and 2184); the exception table length is written as zero there today and becomes the entries
     `start, end, handler, catch_type` (`java/lang/Throwable` in the pool).
  6. **DEX (`xax_dex_jvm.xax`, 53 functions).** Replace the `DEX-EXCEPTION-TABLE` rejection with a `try_item` and an
     encoded catch handler whose code starts with `move-exception`.
  7. **Oracle: execution.** JVM (Android Studio JBR on Windows) and ART on the Pixel: a member that returns, throws a
     checked exception, throws an `Error`, and throws from a nested call, each with the expected result, throwable
     class and exit status. Then #48.
- Every emitter slice keeps the existing byte-for-byte differential (`tests/test_xax_selfhost_jvm.py`) for programs
  without a catching call; programs with one are checked only by execution (ADR-405: no Python reference).
- **Next step:** #49 part 2, the F38 classification, on a new branch from `release/0036`. Then the emitter, frames,
  the Code attribute and DEX, each a PR into the release. After those: C-cap, the rotation and the release PR.
  Native oracle slice 3 is independent and can go first if part 2 is blocked.

## #49 part 2: anchors in the JVM program's F38 — 2026-11-16

Found on `main` `4c45125` (the view of `xax_jvm_general.xax` at root `31f5aa52…`); no store changed. These
add to the C-jvm plan in the section above. F38's B87 parameters P1064 and P1065 are the ABI's length and start.

     - the member record is the arena record whose address is F38's P30, and field 0 is the invoke opcode, stored
  at B226 (184, static), around view line 15918 (182, virtual), 16512 (185, interface) and 16979 (184,
  interface static). A catching call can carry its mark there as `opcode + 256`, which every reader of field 0
  (the emitter in F83 and F84) must then mask;
- the outputs are counted by a loop over the declaration's non-proof outputs (B334 to B336,
  `N19032 = count + 1`). The method arity check at B723 tests `count == 1 - (result == 'V')` (P32273) and
  raises `JVM-FOREIGN-ARITY` at B724. A catching call takes one off that count after the loop, once its last
  output has been checked to be `jvm-ref:Ljava/lang/Throwable;`;
- parts 2 and 3 must land together. Classification without emission would compile the call as a plain invoke
  and leave the throwable result unset.

## #49 parts 2+3: the JVM program's call path mapped, the change set designed — 2026-11-16

Step 1a of the release 0036 plan. Read-only on `xax_jvm_general.xax` at root `31f5aa52…` (unchanged on `release/0036`
`e53833a`); no store changed and no PR into the release. It supersedes the "emission in F83/F84" guess in the C-jvm
plan two sections up: F83 and F84 emit no instructions.

- **Names for the anonymous functions.** The frozen store's high-level source is readable in git history:
  `git show f6d5b08:compiler/src/xax_selfhost_jvm_{foreign,lower,code,emit,method}.py` and
  `xax_selfhost_jvm.py` (the builders before ADR-361 froze the store). They are only a map for reading the lowered
  views. Nothing may be generated from them (AGENTS.md, ADR-367). Arguments go through the global words
  `268435424 + k`; the method state is the record at global word `29360338` (`GLOBALS + M_STATE`, GLOBALS = 29360128).
  Identified, with the old names:

  | F | Old name | Role |
  |---|---|---|
  | F38 | `jk_member` | `_foreign_member`: the member record (`MB_*`, 18 words) |
  | F53 | `jl_node` | node lowering: pushes tasks with F33; `_foreign_node` is its second F38 call (view line ~33,009) |
  | F33 | `jl_push` | pushes one task (kind, a, b, c) |
  | F54 | `jl_run` | the task loop; `K_FOREIGN` writes the opcode at N809 (`mb[0]`, through F92), then the pool entry, then for 185 the count (B168) |
  | F92 | `jc_op` | `code.op`: flush, append, set `ended` |
  | F94 | `jc_branch` | `code.branch` (the target flag, three bytes) |
  | F96 | `jc_depth` | the operand stack depth; it ignores a depth that wrapped below zero (`depth < 2^62`) |
  | F89 | `jk_method` | the per-method driver: state `alloc(100)`, zeroes words 0–97, pass 1, pass 2 with retries, finish, record |
  | F12 | `_serialize_method` | StackMapTable, LineNumberTable, the Code attribute |
  | F14 | the class entry | no callers |

- **Free words, so no masking is needed.** The member record is allocated as `MB_WORDS + 1` = 19 words, and word 18 is
  unused, so word 18 can hold the catching flag (written 0 or 1 in F38 for every member). This replaces the
  `opcode + 256` idea, which would have needed every reader of word 0 to mask. The method state is
  `alloc(STATE_WORDS + 2)` with `STATE_WORDS` = 98 (16 code fields, 20 value tables, 62 scalars), so words 98 and 99 are free
  for a per-method list of handler labels. They are not zeroed at allocation, so the emit pass must reset the count.
  Check that no ledger transaction since `f6d5b08` uses words 98–99 or 18 before relying on them.
- **The handler needs no change in the depth pass.** At the handler frame F96 restarts at 0 and the `astore` takes it to
  −1, which F96 ignores. The true depth there is at most 2, and `max_stack` is at least 8.
- **Planned change set** (each also a batch on `xax_android.xax` and the driver, mapped by CID):
  1. F38: at B87, a catching ABI (length > 6, ending `-catch`) continues with P1064 − 6, and `mb[18]` = 1, else 0.
     After the outputs loop, check that the last machine output is `jvm-ref:Ljava/lang/Throwable;` and take one off
     `fm_mout`.
  2. F53 `_foreign_node`: allow two machine results when `mb[18]`. Bump `C_READS` of both, so pass 2 never keeps
     them on the operand stack. Then push, in this order:
     `K_FOREIGN mb`, `K_BRANCH goto Lok`, `K_MARK H`, the throwable's store (or `pop` when unused), the result's zero
     and its store, `K_BRANCH goto Ljoin`, `K_MARK Lok`, the mask and the result's store, `aconst_null` and the
     throwable's store, `K_MARK Ljoin`. Labels come from `_fresh` (`2 NB + 1 + M_LABELN`), and the pair (H, invoke
     length 3 or 5) is appended to state words 98–99. The fixed layout `invoke; goto` puts the protected range at
     `[H − 3 − len, H − 3)`.
  3. The emit pass: reset the list count at its start, because pass 1 and every pass-2 retry re-emit.
  4. The record (`jk_record`): `_copy_words` allocates `nframes + 1`, so its last word is free. Store there a
     pointer to the entries `n, (start, end, handler)…`, resolved through `C_LABELS`, or NONE.
  5. F12: a frame whose offset is a handler becomes `same_locals_1_stack_item` (64 + delta, or 247 and u2 delta) with
     `Object java/lang/Throwable`, or a full frame with one stack item when it is the first. The exception table is the
     entries, with catch_type the Class `java/lang/Throwable` (`jp_ref1(pool, 7, jp_utf8(…))`, as F12 already does
     for `StackMapTable`), instead of u2 0.
  6. The two analyses that treat `INTERNAL_LABELS` nodes specially: definite assignment (the old `emit.py` `da_*`,
     "a label inside it") and interference (the old `method.py` `in_*`, unions into `M_ACROSS`). They must treat a
     catching call as such a node, or a typed local unassigned at H, Lok or Ljoin breaks the uniform frame. **Not
     found yet:** no view compares the operation against 23, 49, 59, 50 and 60 (`ATOMIC_CMPXCHG`,
     `UINT_TO_FLOAT`, `SINT_TO_FLOAT`, `FLOAT_TO_UINT_TRUNC`, `FLOAT_TO_SINT_TRUNC`) together, so the node operation
     there is probably not the `Operation` number. Next: find `_eop` (the node's operation field) in F53's
     dispatch and search for its codes. The candidates are F31, F34, F5 and F89 (F89 inlines `_analyses`). The check
     must call no rejecting function before lowering: a cheap ABI suffix test on the carrier, not F38.
- **Searches already done for item 6 (all negative):** no view holds the five operation constants within 200 lines
  of each other, and none holds their bit mask (`1731071106778923008`). F53's own dispatch does compare `Operation`
  numbers (42 at view line 174), so the analyses probably read a per-operation table instead of comparing. Counting
  `constant 57` (the old `M_ACROSS` word) finds operation numbers too, so trace the analyses F89 calls after it allocates
  `M_ACROSS`/`M_FRAMED` (view line ~8,771: F56, F10, F40, then the others) instead of grepping for constants.
- **Tests and oracle:** unchanged from the plan (`test_xax_selfhost_jvm.py` byte equality without catching calls; JBR
  execution for the four member behaviours; C1 and the 198-case differential).
- **Next step:** locate item 6, then write batch 1 (F38) and batch 2 (F53) on `jvm-catch-emit` from `release/0036`.
  Then items 3–6, the android and driver batches, and the tests. Land all of it as one PR into the release.

## #49 parts 2+3 done: the JVM program lowers catching calls — 2026-11-16

PR [#93](https://github.com/MrxSiN/XAX/pull/93) (`jvm-catch-emit`, commit `d33546d`) went into `release/0036`, which
is now `e5de5e5`. Merged by the agent on the owner's standing instruction once its tests passed. It completes the plan
of the two sections above, with these differences from that plan.

- **Ledger 0036 c to g:** five steps, each one transaction on `xax_jvm_general.xax` (`-jvm`), `xax_android.xax`
  (`-android`) and the driver (no suffix); 15 in all, and the request is re-derived.
  - c: a new function `jk_catching(c)`. It is F38's own payload parse (its first 87 blocks, which issue no
    diagnostics) followed by a `-catch` suffix test. F10 (interference) and F13 (definite assignment) call it, and
    only for operation 42, so they treat a catching call like an `INTERNAL_LABELS` node. The anchor search of the
    earlier section failed because bits64 is not `T0` in F10 and F13. Search views type-agnostically.
  - d: F38 (`jk_member`): at B87 the flag, the ABI length minus 6 for every later chain, and `mb[18]` = flag (the
    record's spare word). At B723 the arity compares outputs minus the flag.
  - e: F53 (`jl_node`). Two guarded regions are inserted before B1238 (the result's keep) and B1256 (the K_FOREIGN
    push), and the results loop runs over nres minus the flag. Run order: invoke; mark E; mask; store the result;
    aconst_null; store the throwable; goto J; mark H; store the throwable (or pop); the result's zero and its store;
    mark J. V_SINGLE is cleared for both outputs. Three fresh labels are taken; C_TARGET[H] = 2, plus 4 for a 5-byte
    invokeinterface.
  - f: F41 (`jc_mark`) ORs in its target bit. F52 (`jk_record`) scans the labels and stores `n, (E − 3 or 5, E,
    H)…` in the class store, and puts the pointer in the word after the copied frames (`_copy_words` allocates
    count + 1). F12 (`_serialize_method`) treats a frame whose first instruction pops (astore, astore_n, wide astore,
    pop) as a handler: every other frame has an empty stack. It writes it as a full frame with one stack item
    `java/lang/Throwable`, takes the record's entries in frame order, and declines on any mismatch. The exception
    table replaces u2 0.
  - g: F89 (`jk_method`; in the driver, its own copy) sizes the label table 2·blocks + 2 + 3·nodes.
- **Why the first layout failed:** a `goto` with the result still on the stack reaches a frame whose stack is empty.
  The result must be stored before any branch, so the range is marked by a label, not by an offset from H.
- **Function numbers change after every transaction.** Callers of a changed function get new CIDs. A function's CID
  is the same in every store that holds it (its body and its callees' CIDs are), so a CID found in one store finds the
  function in the others. The driver lacks F14, F89 and F9 and has its own versions; its F89 is F882 at root `004a7d07…`.
- **Tests (EXECUTED, WSL 2, `XAX_REQUIRE_NATIVE=1`; JVM runs on the Android Studio JBR through WSL interop, with
  `XAX_JAVA` and `XAX_JAVA_TMP` set):**
  - `test_jvm_catch_run`: 8 of 8 programs right (result, throwable text, exit status 4 or 7). They cover returns, a
    nested throw, a checked exception and an Error, plus invokevirtual and invokeinterface with and without a throw.
  - Store regeneration, `test_xax_selfhost_jvm` (byte equality), the catch tests, `test_xax_selfhost_android_jvm` and
    `test_xax_selfhost_general_build`: 110 passed, 137 skipped, 1 failed. The failure is the known
    `test_callback_programs` subtest (no JDK jmods in WSL), and it fails the same way on the release's stores.
  - C1 (`/root/work/c1-catch/C1`) verifies the three stores. The corpus differential, seed against C1: 0 of 198 differ.
    `evolve.sh check` passes.
- **Logs:** `/root/work/logs/{catch-targeted2,catch-apply,c1-catch,diff-catch,catch-run}.log`. The scratch generators
  are in `/root/work/catch` (`vt.py`, `em.py`, `chain.py`, `mk_*.py`, `build.py`) and are not committed.
- **Seeds:** unchanged (Linux `36e2b756…`, Windows `ae43e32f…`). The release is not rotated.
- **Open:**
  - F38 does not check that the throwable output is `jvm-ref:Ljava/lang/Throwable;`. A wrong type gives a JAR that
    fails to load with a VerifyError.
  - Part 6: DEX still rejects exception tables (`DEX-EXCEPTION-TABLE`), so Android builds of catching calls decline.
  - Part 7 on ART (Pixel) waits for part 6.
- **Next step:** part 6 on a new branch from `release/0036` (`xax_dex_jvm.xax`: a `try_item` and an encoded handler
  whose code starts with `move-exception`). Then ART on the Pixel, #48, C-cap, and the release.

## #49 part 6, issues #95 and #96, release 0036 done — 2026-11-18

`main` = `9720d90` (release PR [#101](https://github.com/MrxSiN/XAX/pull/101)). Merged by the agent under the owner's
standing merge authority once each PR's tests passed:
- [#97](https://github.com/MrxSiN/XAX/pull/97) (DEX lowering) into `release/0036`;
- [#98](https://github.com/MrxSiN/XAX/pull/98) and [#99](https://github.com/MrxSiN/XAX/pull/99) into `main`;
- [#100](https://github.com/MrxSiN/XAX/pull/100) (rotation) into `release/0036`;
- [#101](https://github.com/MrxSiN/XAX/pull/101) (the release) into `main`.

Issues #49, #95 and #96 are answered and closed. Still open: #47, #48, #51, #55.

- **#49 part 6 (#97, ADR-409, ledger 0036 dex-catch a–c).** Each step is a transaction on three stores: `-dexjvm` or
  `-dexwriter`, `-android`, and the driver (no suffix).
  - a: `dj_stack_map` accepts a full frame with one stack item. `dj_translate` makes each handler pc a target
    (`targets[h] = 2`); there it pushes the throwable, emits `move-exception`, and records `targets[h] = 4 + unit`.
  - b: `dj_method` parses the exception table into globals `STATE_AT + 48` (entries) and `+ 49` (count), accepting
    only a Class catch type named `java/lang/Throwable`. After the last pass it appends the tail units and emits
    code flag 2.
  - c: the writer entry keeps the flag at `us[2·nu]` and writes `tries_size`, `insns_size` and every unit but the
    last two. This is writer F15; it is Android F465 and driver F1012, all with CID `f8b84da3…`.
  - The record tail is in ADR-409. `an_entry_desc` walks it unchanged.
- **#96 (#98):** sign extension is the exact composition of docs/03 §4.2, tested on both executors. A dedicated
  operation stays a §21.5 admission.
- **#95 (#99):** floats are written with native `xaxc edit` batches: `object 4 0x0701`, `form7` type lines, IEEE
  constant bytes, and `object 6` declarations, as documented in docs/09 §16. `xax_construct.py` was not extended
  (AGENTS.md, ADR-405).
- **Release 0036 (#100):**
  - seeds: Linux `92375288…`, Windows `8f0d23e1…`;
  - `RELEASES` reads `validated 0036 evidence=88ae1a59…`; `rotate.sh state` reads `profile released`;
  - results in `XAX_STATE.md` (2026-11-18).
- **OI-61 (new):** the JVM program does not check a catching declaration's throwable output type. A wrong type gives
  a `VerifyError` at load, never a wrong value.
- **Calls made (recorded):**
  1. **#48 not started.** It needs a v3 carrier, native carrier decoding and Android-program and driver transactions.
     Its oracle is a `system_server` hook on the owner's Pixel and a reboot, which was not installed unattended.
  2. **C-cap (OI-54 steps, OI-52 R2) deferred.** It is multi-release layout work, so release 0036 shipped C-jvm only.
  3. **ADR-408's pin retirement deferred to a PR on `main`.** That covers `SEED_SHA256`, `windows/seed.json`, the
     AGENTS.md seed rule, and pointing `bootstrap_status` at the V2 levels. Eight Python consumers read the pins, so
     this release updated both pins and the V1 records as release 0033 did, and committed the V2 record beside them.
  4. **The DEX handler is catch-all with fixed-width LEB128** (ADR-409), checked by `dexdump` and ART.
  5. **V2 needs a `SNAPSHOTS` line for each release's request.** The first `validate` refused, with B1–B6 at 0, until
     the reference oracle's line for the 0036 request was added in its own commit. A diagnostic showed the record
     needed nothing else.
  6. **Intermediate driver blobs of #93 were never committed.** The BBC rebuild replayed the driver from the batches
     instead, and checked each blob against the LEDGER.
  7. **A WSL VM restart killed the first V1 full run.** The rerun used a log named per run
     (`rel0036-full-v1b.log`).
- **Unexplained:** the corpus differential counts 197 cases where earlier runs had 198. It was not investigated.
- **Runs in progress:** none.
- **Logs:** `/root/work/logs/rel0036-*.log`, `dex-*.log`, `c1-dex.log`, `diff-dex.log`. The scratch generators are in
  `/root/work/dex` (`mk_jv.py`, `mk_wr.py`, `build_dex.py`) and `/root/work/rel0036`; they are not committed.
- **Exact next step:** a PR on `main` for the ADR-408 retirement:
  - every Python reader of `SEED_SHA256`/`SEED_SIZE` and `windows/seed.json` reads the pin from the native rotate
    tool's `pin` (from `RELEASES`), then the two pins are deleted;
  - `bootstrap_status` derives B0–B6 from the native `levels` of the latest validated V2 record;
  - AGENTS.md's seed rule names `rotate.sh` and drops `rotate-seed`;
  - also fix the stale `xax_selfhost.py` entry in the Python authority inventory (it fails on `main` since 978bd60).

  After that: OI-61, #55 (command budget: `compile.xax` and `bbc.xax`), #48, C-cap, and native oracle slice 3.

## ADR-410 pin retirement, OI-61 and #55 on release 0037 — 2026-11-18

`main` = `d605a6b` (PR [#103](https://github.com/MrxSiN/XAX/pull/103)). `release/0037` = `47e5451`, cut from `main`
at `d605a6b`, with PRs [#104](https://github.com/MrxSiN/XAX/pull/104) (OI-61) and
[#105](https://github.com/MrxSiN/XAX/pull/105) (#55). Each was merged by the agent under the standing merge
authority once its tests passed. The seeds are unchanged (Linux `92375288…`, Windows `8f0d23e1…`); release 0037 is
not built, confirmed or rotated yet.

- **ADR-410 (#103, on `main`).**
  - `SEED_SHA256`/`SEED_SIZE` and `bootstrap/windows/seed.json` are deleted; `xax_selfhost_seed.pin()` reads the pin
    with the native rotate tool (built from the seed once per process, 0.04 s).
  - `bootstrap_status` is `xax_selfhost_seed.bootstrap_status`, from `xax_evidence levels` of
    `bootstrap/evidence/records/<latest validated>.record`.
  - `reference/xax_selfhost.py` is now only the V1 oracle (inventory class C), which fixes that inventory test's
    baseline failure.
  - AGENTS.md's seed rule names `rotate.sh build`, `confirm`, `run.sh` and `validate`; `rotate_seed` and
    `write-request` are gone.
  - The status blocks and every pin read need Linux x86-64.
- **OI-61 (#104, ledger 0037 `jvm-throwable`).**
  - It is three transactions: `-jvm`, `-android` and the driver.
  - `jk_member` is F68 in `xax_jvm_general.xax`, F325 in Android and F705 in the driver (CID `b1db2f96…` before;
    the OI-61 text's "F38" was wrong). A guarded region before B723 runs `jk_matches` (F71/F339/F736) on the last
    machine output against `Ljava/lang/Throwable;` and sets `mb[18]` = 2 on a mismatch, so B723's arity check
    rejects with `JVM-FOREIGN-ARITY`.
  - Generator: `/root/work/oi61/mk_oi61.py` (scratch, on `catch/chain.py`).
  - Checks:
    - the new `test_xax_jvm_program_rejects_another_throwable_type` fails 6 of 6 on the old stores and passes on the
      new ones;
    - `test_jvm_catch_run` still passes on the JBR;
    - store regeneration, `test_xax_selfhost_jvm`, `test_xax_selfhost_android_jvm` and `test_dex_catch_run`: 84
      passed, 1 failed (the known `test_callback_programs`);
    - C1 `e61543f9…` verifies the three stores, and the 198-case differential seed against C1 shows 0 differences.
- **#55 (#105, `integration/bfx/transactions/budget/`).**
  - The budget is N = 524,288. The record view is N + 10 (a new type, `3e380ee0…`) and the decoder scratch 8N (the
    existing type `6dff1135…`).
  - It is one batch each on `compile.xax`, `bbc.xax` and `bbc_request.xax`. Each defines the changed functions under
    new names and replaces only the top caller (F103; F1 in `compile.xax`). The README lists per function what
    changed.
  - Found on the way: the hosts' `VirtualFree` declarations embed the view type in their bodies (`object 6`), so the
    record one is supplied anew.
  - Generator: `/root/work/b55/mk55.py` (scratch).
  - Checks: `bbc.exe` `e1fb321b…` passes all six ThreadsHideAds programs and the N/N+1/bracket edge cases;
    `check.py` shows 372 of 372 compiles and 0 mismatches. `COMPILE.md` has the details.
- **Calls made (recorded):**
  1. #55's batches go on `release/0037`, not `main`, because the release rebuilds `bbc.xax` from the released
     driver, and a `main` change would conflict with that binary.
  2. N = 2^19, not the 1 MiB source limit. A smaller decoder scratch (4 MiB) keeps the capacity path reachable and
     testable.
  3. The standalone `bfx.xax`, `import_bfx.xax`, `pack.xax` and the Android hosts keep 65,536 (YAGNI). The issue
     names only `compile.xax` and BBC's stores.
  4. BBC's fixtures wait for release 0037 on `main`, because BBC pins exact XAX commits.
  5. #55 stays open (progress comment posted). OI-61 closes when release 0037 reaches `main`.
- **Open:** #47, #48, #51, #55, OI-61 (fixed on the release branch), C-cap, and native oracle slice 3.
- **Next step:**
  1. #48: write the v3 carrier design (an ADR). The carrier is `android-libxposed-jvm-module-v3` with optional
     `onModuleLoaded`/`onSystemServerStarting` entries; its native decoding goes in the Android program and the
     driver (a transaction on `release/0037`). Installing a `system_server` hook on the Pixel needs the owner: record
     it as BLOCKED.
  2. Then C-cap and native oracle slice 3.
  3. Then release 0037: `rotate.sh build 0037`, `confirm` both targets, `run.sh`, the SNAPSHOTS line,
     `validate`, rebuild BBC, `check.py`, the Pixel session, the full suite, and the release PR.
  4. After that, BBC's fixtures and pin.

## #55 at 1,048,576 and the #48 design — 2026-11-18

Supersedes the 524,288 budget in the section above. `release/0037` = `95c35fd`; `main` = `e674dd9`.

- **#55 (PR [#107](https://github.com/MrxSiN/XAX/pull/107), on the owner's request):**
  - The budget is now 1,048,576, the source limit. The record is 1,048,586 bytes and the scratch 8,388,608.
  - It is batch step 2 in `integration/bfx/transactions/budget/` (generator `/root/work/b55/mk55b.py`, scratch).
  - `bbc.exe` `31c90bae…`: 1,048,576 `+` passes; 1,048,577 exits 2. Overflow beats a bracket error through the
    frame's 1 MiB check. ThreadsHideAds is unchanged. `check.py` shows 372 of 372 compiles and 0 mismatches.
  - BBC's overflow fixtures become 1,048,577-byte sources once release 0037 is on `main`.
- **#48 (PR [#108](https://github.com/MrxSiN/XAX/pull/108), ADR-411, proposed):** the v3 carrier with `entries` by
  function CID, closure roots for every entry, and two more `Module` forwarding methods. The device check is
  BLOCKED on the owner.
- **Next step:**
  1. ADR-411's native steps on `release/0037`: the Android program's record parse and `Module` methods, then the
     JVM closure roots, then the driver copies. Check each with C1, `dexdump` and ART.
  2. Then C-cap and native oracle slice 3.
  3. Then the release 0037 run, then BBC's pin and fixtures.

## ADR-411 (#48) mapped in the native programs — 2026-11-18

Read-only; no store changed. Old builder sources, a map for reading views and never a generator: `git show
4a5d4b8^:compiler/src/xax_selfhost_android.py` (lines ~5560–5700) and `git show f6d5b08:compiler/src/xax_selfhost_jvm.py`.

- **Android program, JVM-module path (J2–J3).**
  - It lowers the entry through the JVM layer (class `xax/P<entry CID's first 16 hex>`).
  - It reads the `entry` method's descriptor back from the lowered class (`an_entry_desc`) and rejects
    `LIBXPOSED-JVM-ENTRY` on a mismatch.
  - Then it writes the `Module` bridge: one method `onPackageReady`, 2 registers, `invoke-static {v0, v1}` of
    `entry`, then `return-void`. A lifecycle entry adds the same block with its parameter type and method name, and
    the method count goes from 1 to 1 + entries.
  - The managed profile already knows `onModuleLoaded` (`CALLBACKS`, line 124), but that is another path.
- **JVM program.**
  - The closure is walked twice from one `entry`: `jf_scan` (the bootstrap's rejection order, a LIFO stack seeded
    with `entry`) and the depth-first frame walk (`_push(entry)`).
  - Methods are `entry` and `f<k>` in closure CID order.
  - Multiple roots: seed both walks with every root.
- **Open design point for ADR-411 (4).** The Android program must find each lifecycle entry's method. Either the JVM
  layer takes (root CID, method name) pairs and names extra roots `xaxOnModuleLoaded`/`xaxOnSystemServerStarting`,
  or it reports each root's `f<k>`. The first keeps `an_entry_desc`'s lookup by name and needs no new output, so
  prefer it. The layer's input words (where the entry CID is passed today) gain a root count and the pairs. Write
  this as an ADR-411 amendment before the first transaction.
- **Order:** the JVM program's roots (`xax_jvm_general.xax`, Android's and the driver's copies, mapped by CID), then
  the Android program's v3 parse and `Module` methods. Check each with C1, `dexdump` and ART. The device check
  stays BLOCKED.

## ADR-411 implementation: the entry-word question — 2026-11-18

Read-only; no store changed. ADR-411's amendment (#111) runs the JVM layer once per lifecycle entry. Before the first
transaction, settle how that run gets its entry:

- The JVM program finds its entry with `find(1)`, which reads the CID at word 1 of the program's input view
  (`rd`). The Android program never writes that view. In the old builder (`git show
  4a5d4b8^:compiler/src/xax_selfhost_android.py`, J2 around line 5500) the JVM layer is called directly, without
  `G_INBASE`.
- Option A: write the lifecycle CID's words into input words 1..4, run the layer, then restore them. This needs the
  input view's type to allow stores (it has the same `04 81 02 01 04` flags as the writable views; check it), and
  every later phase must see the restored table.
- Option B, preferred: a small JVM-program transaction. `find(1)` becomes `find(entry_at)`, with `entry_at` a
  global word (default 1 when it is 0) that the Android program sets to a memory copy of the CID. But `find` takes
  an input position, so it would first need a variant that matches a CID held in memory. Size that change first.
- Useful facts:
  - The Android program keeps its variables in memory slots (`SLOT_AT` = `CO_AT + 4096`, `CO_AT` = 252 MiB),
    so regions can read and write them without block parameters.
  - Texts are `K(value)` handles at `G_K + index` (`CO_AT + 64`), written once at the start. New texts (the v3
    prefix, `entries`, the two parameter types and method names) can be built inline, as OI-61 built its text.
  - `an_jparse`/`an_jin`/`an_jhex` parse the record.
- Dumping all 484 views of `xax_android.xax` takes over an hour. Find the J1–J3 phase functions with the reference
  reader instead (walk up from a distinctive constant, for example `0x71` beside `0x0E` in the Module bridge, or
  `CO_AT`-relative slot stores).

## #48 libxposed lifecycle entries on release 0037 — 2026-11-18

Supersedes "ADR-411 implementation: the entry-word question" above. `release/0037` = `f55ed07`; `main` = `3aa3f7a`.
Issue #48 is closed.

- **Decision (ADR-411 amendment 2, #115):** option A cannot verify (the input view's pointer type is read only). The
  JVM main's `find(1)` uses the input position in word `CO_AT + 24` when it is nonzero. The Android program gets
  J0b (before J1: a v3 carrier is shown to J1 under the v1 or v2 branding rule) and J2b (after J2: `entries`, then J2
  again per entry with its CID, descriptor and input position swapped in), and J3 writes 1 + entries `Module`
  methods. J1 and J2 are not edited.
- **Transactions:**
  - #113: `0037-lifecycle-a` on the JVM, Android and driver stores.
  - #114: `-b` and `-c` on Android and the driver, plus `tests/test_libxposed_lifecycle.py`. b and c share one PR,
    because b alone builds lifecycle classes with no forwarders.
- **Function map (pre-0037-lifecycle numbering):**
  - Android: main F116, J1 F70, J2 F403, J3 F234, JVM main F207.
  - Helpers: `put` F431, `text` F158, `an_dtext` F429 (raw in word 268435424), `an_jget` F412, `an_jhex` F101,
    `an_prefix` F371.
  - Driver: main F281, J2 F894, JVM main F649.
  - Slots: `entry` 10, `lid` 14, `kids` 26, `managed` 55, `lowered` 916, `jv_cdesc` 926, `jv_desc` 927. Slots
    0–1007 are used; the new phases use `SLOT_AT + 2000` on.
- **Evidence (EXECUTED):**
  - C1 verifies all changed stores; corpus differential seed vs C1: 197 cases, 0 differ.
  - The targeted suite passes but the baseline `test_callback_programs`.
  - `dexdump` and the ART harness on the Pixel pass.
  - LSPosed (Vector v2.2, Android 17) after a reboot: `org.xax.lifecycle: onModuleLoaded ran` and
    `onSystemServerStarting ran` from `system_server`, in `/data/adb/lspd/log/modules_*.log`.
- **Device notes:**
  - logcat's main buffer (256 KiB) rotates seconds after boot. Vector's persistent module log keeps only its own
    tags, so a test module logs through `XposedInterface.log` with tag `VectorModuleManager`.
  - The wireless adb port changes on each reboot: pick the serial from `adb devices` each time.
- **Next step:**
  1. C-cap and native oracle slice 3.
  2. Release 0037: build, confirm both targets, V2 evidence and the SNAPSHOTS line, validate, rebuild BBC,
     `check.py`, the Pixel session, the full suite, the release PR.
  3. Then the consumer (SyncthingLiveUpdate's `PromotionPolicyPatch`) on the released compiler.

## Native oracle slice 3 done; C-cap moved to the next release — 2026-11-18

`main` = `3ae5c16` (PR #117). `release/0037` is unchanged at `f55ed07`.

- **Slice 3 (stack memory):**
  - The native oracle runs `stack.alloc`, `address.offset`, `store`/`load.bits.le`, `stack.end` and
    `checked.load`/`store.bits.le`, with pointer, effect and resource values.
  - A checked access out of its allocation, or misaligned, traps `memory-check`.
  - Allocations take zeroed words from the frame stack (global 2) and are released when their frame returns. A
    pointer is (data address << 32) + offset, and the extent is the word before the data.
  - New functions `@mem` and `@opx` (scratch globals 900–939). `@exec`'s trap block takes the code: 2 is a
    division, 3 is `memory-check`, 4 is an error.
- **Evidence (EXECUTED):** 646 of 646 stack-memory cases agree (`benchmarks/oracle_memory_evidence.json`), and the
  earlier areas still agree (24 tests, 8,033 subtests). `test_xax_byte_view_widening` now uses the native oracle on
  Linux x86-64. NOT RUN: the Windows side, which keeps the Python executor.
- **The design's slice-3 test list was wrong in two places, now corrected:**
  - `test_xax_x86_64_views` needs slices 1 and 4.
  - `test_xax_pointer_rebase` runs executables (target addresses, `mmap`), so it never compares with `execute`.
- **Still declined:** `pointer.address` and `pointer.rebase` (target-only, also in Python), heap views and
  growable accesses. Their programs reach memory through foreign `mmap`.
- **C-cap (OI-54, OI-52 R2) moved to the next release**, on the owner's decision. It spans the semantic index, the
  edit engine, the x86-64 arena, AArch64 liveness, typing and both backends, and OI-52 R2 needs an ADR first.
- **Next step:**
  1. Release 0037 as it stands: build, confirm both targets, V2 evidence and the SNAPSHOTS line, validate,
     rebuild BBC, `check.py`, the Pixel session, the full suite, the release PR.
  2. Then the next release, starting with C-cap's ADR.
  3. Oracle slice 4 (aggregates, sums, floats) is independent and can go to `main` at any time.

## Release 0037 rotated — 2026-11-19

`release/0037` + PR #119 (`rotation-0037`). Owner's instruction for this run: work autonomously overnight, make
reasonable calls and record them here.

- **Rotation (EXECUTED, WSL 2):**
  - `rotate.sh build 0037`: Linux seed `8e0a4cf3…` (31,811,019 bytes), Windows `06ece4cf…` (31,864,320).
  - Confirmed on both targets.
  - `evidence/run.sh` full: the ledger replay passed 189 of 189.
  - `rotate.sh validate`: `validated 0037 evidence=82fccd30…`, with B0–B6 holding.
  - The SNAPSHOTS line `f4b649c8… d6fc3dc7…` is in its own commit. Status blocks were re-derived.
- **BBC:**
  - `bbc.xax` and `bbc_request.xax` follow the four 0037 driver transactions. The driver was replayed from
    `2cd6c8f…`, because the state between lifecycle b and c was never committed, and each blob was checked against
    the LEDGER.
  - `bbc.exe` `4b73ad61…` (36,109,312 bytes) was built by the new Windows seed.
  - `check.py`: 372 of 372 compiles, 488 runs, 0 mismatches, 5 of 5 error paths.
  - On the Pixel, BBC's Android outputs match qemu in 14 of 14 cases.
- **Full suite:** 33 failures in the full run (`-n 2`, 2 h 36 min). It overlapped validation and the status
  regeneration, so state tests saw a half-finished release. Rerun on the final tree: everything passes but the
  baseline (Wasm 3, OI-16 2, OI-06 2, the B1 binding, `test_callback_programs`) and the two V1 records, which
  describe the old seed until they are regenerated.
- **Calls made:**
  1. The first full suite at `-n 4` ran alongside the evidence replay and exhausted WSL's memory (0 GB available).
     I stopped it so the replay would survive and reran it at `-n 2`.
  2. The V1 records (`bench_python_free_seed`, `bench_full_selfhost`) are regenerated as in release 0036, because
     their tests still read them.
  3. `test_rotate_tool`'s fictional lifecycle moved to 0038 and 0039.
- **V1 records regenerated (EXECUTED):** `python_free_seed_evidence.json` (392 s) and `full_selfhost_evidence.json`
  (11,390 s); their tests and `test_status_docs` pass (11 of 11).
- **Next step:**
  1. merge #119 into `release/0037`;
  2. the release PR `release/0037` → `main` (#48's lifecycle entries reach `main`);
  3. BBC's pin and its 1,048,577-byte overflow fixtures (#55) once 0037 is on `main`;
  4. then C-cap's ADR for the next release.

## Release 0037 on `main`; #55 closed; C-cap designed — 2026-11-19

`main` = merge of #121 (release 0037) plus #120 (ADR-412). `rotate.sh state`: `validated 0037`, `profile released`.
Seeds: Linux `8e0a4cf3…`, Windows `06ece4cf…`. Open issues: #47, #51. The owner asked for an autonomous run; the
calls below were made without asking.

- **Release 0037 merged** (#119 into `release/0037`, then #121 into `main`).
  - `main` had gained #115–#118 and #120 meanwhile, so the release branch got a merge of `main` first. The only
    conflict was this file's appended sections, kept in date order.
  - The section I had appended from WSL had CRLF lines, but the repository stores this file LF (the Windows
    checkout converts it). A follow-up commit normalized it, so the diff is just the new text.
- **#55 closed** with the release evidence. BBC's capacity fixtures moved to the 1,048,576 edge (MrxSiN/BBC#6,
  merged), and its docs state the new budget.
  - EXECUTED: 1,048,577 commands exit 2, and 1,048,576 with an unmatched bracket exit 1, at `check`,
    `emit-bfx -O0` and `-O1` (BBC `evidence/instruction_cap_2026-11-19.json`, `bbc.exe` `4b73ad61…`).
  - NOT RUN: the ThreadsHideAds programs (no checkout on this host).
- **ADR-412 (proposed, #120):** C-cap for the next release.
  - OI-52 R2: checked and growable offsets may be `bits<64>` under the same bound. JVM, Wasm32, RISC-V and SPIR-V
    reject them.
  - OI-54's three limits, in the order a build meets them.
  - Before R2 lands, the native oracle's `@mem` must evaluate the bound without a 64-bit wrap.
- **Calls made:**
  1. BBC has no machine-readable XAX pin file. I did not invent one; BBC's evidence names the XAX commit (`bfddb32`)
     and the `bbc.exe` hash. Adding a real pin (one file, read by BBC's tools) is a small BBC change for later.
  2. The full suite ran once alongside the evidence replay, and state tests were rerun after validation (see the
     section above).
- **Next step (a new release branch from `main`, ADR-404):**
  1. Cut `release/0038`.
  2. Fix the oracle bound first, on `main` (ADR-412 (4)).
  3. OI-52 R2: verifier/facts and typing programs, then the x86-64 general backend (64-bit compare), then AArch64.
     Each is a ledger sub-batch with C1, plus C2 for x86-64.
  4. Then OI-54 step 1: the semantic index's graph-stream region, the edit engine's body limit and the decoder's
     body view.
  5. Oracle slice 4 (aggregates, sums, floats) is independent and can go to `main` at any time.

## C-cap: OI-52 R2 on `release/0038`, sub-batches a–c — 2026-11-19

`main` = merge of #123. `release/0038` was cut from it and holds #124–#126. The seed is still release 0037's
(`validated 0037`). The owner asked for an autonomous run, so the calls below were made without asking.

- **#123 (on `main`), ADR-412 (4):** the native oracle's `@mem` checks a checked access as
  `ptroff + size > extent` or `dyn > extent - (ptroff + size)`, so the bound never wraps.
  - New probes in `test_native_oracle` use a `bits<64>` offset near 2^64 on an unverified store. The old oracle
    fails 7 of them.
  - `_stack_callee` takes an `offset_type`.
- **#124, sub-batch a (ledger `0038-checked-offset64`, `-typing`): the verifier.**
  - The four facts functions of the checked forms (typing F25, F33, F61, F74, the same objects in the driver) accept
    width 32 or 64 as `((width - 32) & ~32) == 0`.
  - The renderer (typing F1) writes the expected value as `[32, 64]`.
  - The Python reference verifier and `src/xax_selfhost_facts.py`'s site table say the same. Python decodes
    host-side records with that table, so it had to change too; these are two literals, not new logic.
- **#125, sub-batch b (`0038-checked-offset64-frame-{a,b}`, `-x86-64`): the x86-64 frame path.**
  - The register path already compared a 64-bit index.
  - The frame path loaded the index with `mov r10d` (4 bytes). Its three `frame_access(0x8B, r10, slot, 4)` sites
    (`fr_memory` once, `fr_tail` twice) now load 8 bytes.
  - That is three `const` mutations. Values stay zero-extended in slots (ADR-393), so `bits<32>` reads the same.
  - The reference `xax_x86_64.py` has the same three sites and changed with them, because the general-build tests
    compare bytes.
- **#126 (test only): AArch64 needs no change.**
  - Under qemu-aarch64, 14 of 14 probes pass on both paths, built in-process and by C1/C2.
  - Under Unicorn, the Android ARM64 stack probes give 0 mismatches.
- **Gates (EXECUTED, WSL 2):**
  - C1 of a against the seed: 197 of 197 corpus cases identical.
  - b: C2 = C3 (fixed point). C2 passes 14 of 14 x86-64 probes, and the seed rejects them at verification.
  - C2 against the seed on the corpus: one Windows load image differed once while another test run was going. Three
    reruns on each compiler are identical.
  - The driver tests were rerun with C1/C2 installed as `NativeGeneralDriver`, using the scratch
    `/root/work/r2/withc1.py`; it works without `-n`, because xdist workers do not inherit the patch.
- **Expected until rotation:** with the pinned seed as the driver, `test_xax_selfhost_verify_exact` program 124
  expects `32` where the reference now says `[32, 64]`.
- **Not reproduced:** `test_object_sites` failed once in a `-n 2` run. It passes alone with the seed, a's C1 and C2.
- **Open in R2: sub-batch d, the rejections** (ADR-412 (2)). With C1:
  - JVM (`jvm_classfile_memory_target`), RISC-V views and Wasm32 (`oi06`) all build a `bits<64>` offset.
  - Wasm32 emits an invalid module (an `i64` parameter compared with `i32.gt_u`), not a silently wrong one.
  - Each needs its own `*-CHECKED-OFFSET-BITS` rejection, natively and in its Python reference.
  - The renderers that write each backend's `*-OP-TARGET-SUPPORTED` text are driver F10 (JVM), F589 (Wasm, one
    straight-line function of 10,322 lines), F610 (RISC-V), and F744/F1033 (SPIR-V), as of the driver after #125.
    The rejection itself is set where each backend checks a node's operation against its target.
  - Scratch probes: `/root/work/r2/tprobes2.py` (heap views: RISC-V views, JVM), `tprobes.py` (stack: Wasm).
- **Next:**
  1. Sub-batch d.
  2. Then the release: `selfbuild.sh`, rotation, V2 evidence, and the Windows x86-64 and Android ARM64 device runs
     of `test_xax_oi52_r2`'s program (OI-52's closing evidence).
  3. Then OI-54 step 1.

## Release 0038 on `main`: 64-bit checked offsets — 2026-11-19

`main` = merge of #130 (`c3fdaab`). `rotate.sh state`: `validated 0038`, `profile released`.
Seeds: Linux `15b6c6d9…` (31,811,995 bytes), Windows `1aa1f9dc…` (31,865,344).
BBC pins it (MrxSiN/BBC#8). Open issues: #47, #51. The owner asked for an autonomous run, so the calls below were made
without asking.

- **Sub-batch d (#128): no new rejections.** I measured instead of assuming ADR-412 (2):
  - RISC-V views (`bgeu` on the whole register), the JVM (`Long.compareUnsigned` before `l2i`) and general Wasm32
    (`i64.gt_u`, then `i32.wrap_i64`) already lower a `bits<64>` offset correctly. SPIR-V rejects it as
    `SPIRV-VALUE`.
  - Their evidence tests are in `test_xax_oi52_r2`, and ADR-412 is amended and accepted.
  - The only wrong target is the legacy Wasm32 profile (`oi06`). Its module fails Wasm validation, so it never runs.
    That is OI-62. The fix copies F112's width lookup into F784, which was not tractable in this run.
- **Rotation (#129, EXECUTED):**
  - `rotate.sh build 0038` took 16.5 min; `confirm` passed on both targets.
  - The first `evidence/run.sh` gave B3 0. The frozen corpus case 167, a random Windows load image with one
    frame-path checked access, still had the 0037 bytes: one byte, `0x44` → `0x4c`, the intended index load. The
    expectation moved in its own commit, and the rerun (97 min, replay 195 of 195) validated:
    `validated 0038 evidence=b0b0d849…`.
  - The SNAPSHOTS line (`a7a4a1a0…` → `7afa1b98…`) is in its own commit.
  - The V1 records were regenerated: python-free seed 7 min, full self-host 194 min.
- **BBC:**
  - The driver follows the three 0038 driver transactions.
  - `bbc.exe` `0ec701ee…` (36,110,336 bytes) was built by the new Windows seed.
  - `check.py`: 372 of 372 compiles, 488 runs, 0 mismatches.
  - The capacity fixtures and all six ThreadsHideAds programs match (the latter cloned read-only at cf28f66).
  - BBC's `XAX_PIN.json` moved to `c3fdaab`.
- **OI-52 closing evidence:**
  - Windows x86-64 EXECUTED: the release's Windows seed builds the 5 GiB-view probes (`WindowsTests`, both paths).
    10 of 10 give the expected result natively on Windows 11; interop keeps only the exit code's low byte.
  - Android ARM64 BLOCKED: no adb device on 2026-11-19, and nothing on mDNS. The Pixel's wireless debugging needs to
    be on.
  - Linux AArch64 under qemu: 14 of 14 (an emulator run).
  - OI-52 stays open for the device run and for R3/R4.
- **Full suite** (`-n 2`, 2 h 36 min, on the final tree): 1,657 passed, 11 failed.
  - Two are the baseline: the B1 binding and `test_callback_programs`.
  - One was `test_rotate_tool`'s pinned release, fixed in #129.
  - Seven JVM/JDWP failures came only from `/root/work/bin`'s Windows-`java` wrapper on PATH. Without it they pass or
    skip.
  - The Wasm, OI-16 and OI-06 baseline failures did not reproduce, because node was on PATH through a wrapper.
- **Calls made:**
  1. RISC-V and the JVM accept rather than reject: they are correct, and rejecting would remove a working
     capability. The ADR amendment says so.
  2. The first full suite ran next to `bench_full_selfhost`. A worker reached 9.5 GB and left 1 GB free, so I killed
     the suite by PID and reran it after the bench.
  3. The ThreadsHideAds checkout is a scratch clone, never committed.
- **Next step:**
  1. The Android ARM64 device run of `test_xax_oi52_r2.AArch64Tests` with `XAX_AARCH64_ADB=1`, once the Pixel is
     on adb. Update `/root/work/bin/adb`'s serial. It closes OI-52 R2's evidence.
  2. OI-54 step 1 on a new `release/0039`: the semantic index's graph-stream region, the edit engine's 4 MiB body
     limit, and the decoder's body view (prepared as ledger 0021).
  3. OI-62 (legacy Wasm32 rejection) and oracle slice 4 can go at any time.

## OI-52 R2 on an Android device — 2026-11-19

Supersedes step 1 of "Release 0038 on `main`" above: the Pixel 8 Pro came back on adb (`adb-38021FDJG00610-…`).

- **EXECUTED on the device** (`XAX_AARCH64_ADB=1`, `/root/work/bin/adb` pinned to that serial):
  - `test_xax_oi52_r2.AArch64Tests` passes 14 of 14: an 8 GiB view answers 42 at its last byte and past 2^32, and
    traps (`brk`, SIGTRAP) at the edge and near 2^64, for one and five parameters.
  - The same probes built by the release's Linux seed `15b6c6d9…`: 14 of 14.
- The adb runner needs `/data/local/tmp/xax-exec-status`. WSL has no Linux NDK, so I built it with the Windows NDK
  (28.2, `aarch64-linux-android28-clang`) from `integration/android/exec_status.c` and pushed it.
- R2's closing evidence is complete (`XAX_OPEN_ISSUES.md`). OI-52 stays open for R3 and R4.
- **Next:** OI-54 step 1 on `release/0039`, then OI-62 and oracle slice 4.
- Step 1 is done: see "Release 0039 on `main`: OI-54 step 1" below.

## Release 0039 on `main`: OI-54 step 1 — 2026-11-20

`main` = merge of #144 (`a134f24`). `rotate.sh state`: `validated 0039`, `profile released`.
Seeds: Linux `5657768e…` (31,812,331 bytes), Windows `d4a433db…` (31,865,856). BBC pins it (MrxSiN/BBC9).
The owner asked for an autonomous run, so the calls below were made without asking.

- **What landed** (ADR-413; eleven driver transactions in five PRs into `release/0039`, #138–#142):
  - `0039-cfg-view-1g`: the CFG program's output view is 1 GiB (was 128 MiB).
  - `0039-index-section-region`: the semantic index's block section is 3M words at 29M–32M (was 1M at 23M).
  - `0039-decoder-body-8m`: the graph decoder's body buffers are 8 MiB (ledger 0021 regenerated).
  - `0039-edit-body-8m-a`…`-h`: the edit engine's body region is 8M + 64K words.
- **Measurements** (they replaced OI-54's list as the order of work):
  - Every command declined an O0 function past 22,238 instructions, the same for a `+` chain and for the hanoi
    prefix: the CFG program keeps n·⌈n/64⌉ dominator words beside its other tables, and that ran out of the 128 MiB
    view first. Found with a ptrace snapshot of every workspace view at the first `munmap`.
  - hanoi -O0's estimated streams: 1.2M node words, 2.1M block words, 2.8M edge words. The index's 3M-word node
    stream (OI-54 step 1's first item) is not binding for hanoi.
- **The ledger-0006 regression.** The first rotation's replay failed on ledger 0006 with `DRIVER-EDIT-CAPACITY`:
  #141 had moved the 16M-word preimage region to make room for the larger body. #142 puts the preimages back and
  moves the new-object table and the batch up instead; the second rotation replayed 206 of 206.
- **Rotation (EXECUTED):** `rotate.sh build 0039`, `confirm` on both targets, `evidence/run.sh` (replay 206 of 206),
  `validated 0039 evidence=32a05f79…`. The SNAPSHOTS line (`0a4b9fab…` → `771c15d8…`) is its own commit. V1 records:
  python-free seed 393 s, full self-host 12,843 s, three generations to the same bytes.
- **BBC:**
  - The driver follows all eleven 0039 transactions (`3e2e71a`). `rebuild.sh` applied the index and the eight
    edit-engine transactions. The CFG-view and decoder transactions replace the production entry, which is past
    `rebuild.sh`'s ceiling, so BBC's five Windows copies of it (its driver entry and the four step variants) each took
    one batch written from that function's view: the CFG view's `VirtualAlloc` length, view and `VirtualFree`; the
    three body buffers' lengths, views, bounds and capacities; the new CFG function and decode, defined once with the
    production CIDs. `0039-edit-body-8m-e` moves the batch base in a production host function that BBC's Windows
    layer replaces, so the same two `const` mutations went into BBC's five copies. No old edit-engine region constant
    is left in either store. The generators were scratch (`mkbbc.py`, driven by `bbc0039-entry.sh`), never committed.
  - `bbc.exe` `a3a1c70c…` (36,111,872 bytes) was built by the 0039 Windows seed from the rotated `bbc_request.xax`.
  - `check.py`: 93 programs, 372 of 372 compiles, 488 runs, 0 mismatches, 5 of 5 error paths.
  - The capacity fixtures are unchanged from 0038, and all six ThreadsHideAds programs match at O0 and O1 (a
    read-only clone at cf28f66).
  - hanoi -O1 builds (23.5 s on Windows 11); hanoi -O0 now gets past the front end and declines in the backend
    (exit 5 after 4.6–8.1 s): OI-54 step 2.
  - The CFG view's 1 GiB is reserved, not committed: hanoi -O1 peaks at 499 MB of commit with the 0039 `bbc.exe`
    and 495 MB with 0038's.
- **Full suite** (`-n 2`, 2 h 53 min, on the final tree): 1,660 passed, 11 failed.
  - The B1 binding is the known baseline (`test_callback_programs` passed this time).
  - Eight JVM/JDWP tests fail only with `/root/work/bin`'s Windows-`java` wrapper on PATH (`ClassNotFoundException`);
    without it they skip.
  - The two kept-generator pins (`test_store_regeneration`, `xax_selfhost_edit` and `xax_selfhost_semantic`) failed
    because 0039 changed edit-engine and index helpers natively. The helpers joined `NATIVELY_EVOLVED` (#143), and
    the file passes.
- **Still open:** OI-54 steps 2 (x86-64 per-value tables and `VCAP`) and 3 (AArch64 liveness); the 21,000×37 chain
  that declines after the facts engine, not located; the edit engine's body region has no bound check of its own
  (today's bodies cannot reach it: the decoder caps them at 8M − 4,096 words).
- **Calls made:** the previous session's bench pipeline woke at 18:30 and committed and pushed the V1 records itself
  (`75322ce`); nothing else ran from it, so I continued from that commit.
- **Next:** release 0040 (consumer issues #133–#137) on `release/0040`; see the next section.

## Release 0040 on `main`: consumer issues #136, #137, #133 — 2026-11-21

`main` = merge of #150 (`151013c`). `rotate.sh state`: `validated 0040`, `profile released`.
Seeds: Linux `3b84d518…` (31,819,377 bytes), Windows `c326f7c5…` (31,873,024). BBC pins it (MrxSiN/BBC10).
Supersedes the "Next" of "Release 0039 on `main`" above. The owner asked for an autonomous overnight run, so the
calls below were made without asking.

- **What landed** (seven driver transactions, three sub-batch PRs into `release/0040`, #146–#148):
  - #136 (#146, five transactions `0040-hex-digits-*`): every `0x` digit test in the batch parser reads `c|32`.
    Before, an uppercase digit ended the scan: an odd prefix was rejected, an even one silently made a **shorter**
    constant or object body (`0x401921FB54442D18` became 3 bytes). One function per transaction: two `replace`s
    whose functions share a caller (F158 and F982 under F1005) fail `verify` with `ID-REFERENCE-RESOLVED`.
  - #137 (#147, `0040-jvm-single-result`, ADR-414): the JVM program's signature function writes the reference's
    `XAX.JVM.ABI` / `JVM-SINGLE-RESULT` record (function CID; actual = the count) where it declined, so `build` of a
    JVM or libxposed module with a two-result function exits 1 with the record instead of 2 with nothing.
  - #133 (#148, `0040-libxposed-auto-hot-reload`, ADR-415): a v3 record's `"auto_hot_reload": true` adds
    `autoHotReload=true` to `module.prop`. The minimum API version needed no new field: it is the libxposed metadata
    carrier's `min_api_version`, which the native program already writes (tested with 101).
  - ADR-416 (#135, design only): `replace <CID> @name` for identity-only TARGETs.
- **How the native edits were made** (scratch tools, never committed, in the session scratchpad and `/root/work`):
  views patched as text and relabelled (`orpatch.py`: insert `v|32` before named consumers; `autohex.py` finds the
  consumers), new helpers written node by node with the existing load/store pattern (`rej137.py`, `ahr133.py`),
  callers spliced by one `call.direct` first in a block whose six view/token parameters it rebinds. Sites were
  found with `fconst.py` (a function's constants), `callers.py`, `anc.py` and the deleted generators in
  `git show 4a5d4b8^:compiler/src/...`.
- **Rotation (EXECUTED, WSL 2):** `rotate.sh build 0040` 804 s; `confirm` Linux 391 s, Windows 617 s; SNAPSHOTS line
  `cf3a6849…` → `4bd6d00f…` (reference resolver, 227 s) in its own commit; `evidence/run.sh` 6,652 s, replay 213 of
  213; `validated 0040 evidence=f1e8dc7b…`. V1 records: python-free seed 394 s, full self-host 13,150 s, three
  generations to the same bytes. The full self-host bench refuses an unpinned seed, so it runs only after `validate`.
- **BBC:** `rebuild.sh` applied all seven transactions to `bbc.xax` and its request (none names the entry or a host
  function BBC's Windows layer replaces); none of the seven replaced 0039 CIDs is left. `bbc.exe` `6737decc…`
  (36,119,040 bytes, 253 s) by the 0040 Windows seed. `check.py`: 93 programs, 372 of 372, 488 runs, 0 mismatches,
  5 of 5 error paths. Capacity fixtures and all six ThreadsHideAds programs: identical to 0039 (a scratch runner
  that reproduces 0039's `pin2.json` exactly). hanoi -O1 builds (23.2 s); -O0 exits 5 in the backend.
- **Full suite** (`-n 2`, 2 h 57 min): 1,665 passed, 9 failed: the B1 binding (baseline) and the eight
  JVM/JDWP tests that fail only with the Windows-`java` wrapper on PATH, the same set as 0039.
- **Issues:** #136, #137 and #133 closed with their evidence; #134 and #135 commented with the plan and left open.
- **Calls made:**
  1. #137 rejects (the reference's diagnostic) instead of adding a generic "decline record" to the driver: a
     generic record could only name the entry, not the function.
  2. #133: only JSON `true` adds the line; other values add nothing and are not rejected.
  3. #134 and #135 were not in 0040: #134 is done for 0041 (below); #135 stays a design (ADR-416).
  4. The V1 benches were first started before `validate`; the full one refused, so both reran afterwards.
- **Prepared for release 0041** (branch `issue-134-version-name` in `/root/work/r41`, not pushed as a PR yet; every
  C1 gate passed: fixed point, corpus 197 of 197, the tests fail on the 0040 seed and pass on the candidate):
  - #134, `0041-manifest-version-name` (ADR-417): `android:versionName` on an unbranded module's manifest;
    `aapt2 dump xmltree` shows it. Device check BLOCKED: no adb device overnight.
  - #136 follow-up, `0041-hex-digits-type`, `-entity`, `-root`: the 64-digit CIDs of `entity=`, type and `R` lines
    still decoded lowercase only (rejected, not silent). An uppercase CID starting with `F` after `entity=` stays
    an `F<n>` handle; docs/09 says to write such a CID in lowercase.
  - BBC's stores for those batches must be rebuilt at release time (`rebuild.sh` per batch; the "before" driver
    blobs are in `/root/work/blobs/<blob>.xax`, since a chain in one commit has no git blobs).
- **Next:** release 0041 from `main` with the r41 commits (`644f5c3`, `e186334`); close #134 after it, then #135
  (the batch parser's `replace` lives inside `ws_translate`'s closure in the driver), OI-54 step 2, OI-62.

## Release 0041 on `main`: `versionName` and uppercase CID digits — 2026-11-23

`main` = merge of #155 (`45b39fb`). `rotate.sh state`: `validated 0041`, `profile released`.
Seeds: Linux `c5dfd5fb…` (31,822,689 bytes), Windows `ae6fe1f4…` (31,876,096). BBC pins it (MrxSiN/BBC11).
Supersedes the "Next" of "Release 0040 on `main`" above. The owner asked for the campaign to continue, so the
calls below were made without asking.

- **What landed** (four driver transactions, two sub-batch PRs into `release/0041`, #152 and #153):
  - #134 (#152, `0041-manifest-version-name`, ADR-417): `android:versionName` on an unbranded libxposed JVM
    module's `<manifest>` when `version_name` is non-empty; every other APK keeps its bytes.
  - #136 follow-up (#153, `0041-hex-digits-type`, `-entity`, `-root`): the 64-digit CIDs of `entity=`, type and
    `R` lines read hex digits in either case.
- **Rotation** (#154, EXECUTED, WSL 2): `rotate.sh build 0041`, `confirm` on both targets; SNAPSHOTS line
  `87861cd0…` → `c907535a…` (reference resolver); `validated 0041 evidence=02ae4269…`. V1 records with
  `XAX_REQUIRE_NATIVE=1`: python-free seed 412.6 s; full self-host 12,879 s, three generations to `c5dfd5fb…`,
  no fallback.
- **D: filled and stopped WSL.** The `Ubuntu-24.04-D` VHDX lives on D:; when D: ran out of space, WSL stopped
  mid-campaign. Freed by deleting scratch output only (`/root/work/c1-*`, `xaxc-c1-*`, `h1*`; the other listed
  paths were already gone). The VM also shuts down on its own when no `wsl.exe` client is attached: a bench
  started from an agent's background shell died with the agent process. Long runs now go in a Terminal panel
  tab (`wsl.exe ... bash /root/work/<script>.sh`), which survives it; the VM still stops once the run ends.
- **Full suite** (`-n 2`, 2 h 46 min): 1,666 passed, 9 failed: the B1 binding (baseline) and the eight JVM/JDWP
  tests that fail only with the Windows-`java` wrapper on PATH, the same set as 0040. Two subtest failures from
  the host, not the tree (both test files unchanged since 0040):
  - 336 `test_xax_x86_64_views` subtests: `os.fork()` ENOMEM while the other worker held memory; run alone the
    file passes (339 subtests).
  - `test_xax_selfhost_jvm.test_callback_programs`, module `test_xax_jvm_import`: `JMODS=None`, since the PATH
    `javac` is the Windows wrapper and has no `jmods`. The test should skip there like the module's own tests.
  - The system `python3` in WSL has no pytest: run the suite with `/root/venv/bin/python -m pytest`.
- **BBC:** `rebuild.sh` applied the four transactions to `bbc.xax` and its request. `bbc.exe` `f18ceda9…`
  (36,122,112 bytes) by the 0041 Windows seed. `check.py`: 93 programs, 372 of 372, 488 runs, 0 mismatches,
  5 of 5 error paths. Capacity fixtures and the six ThreadsHideAds programs: identical to 0039 and 0040 (the
  scratch runner's output equals `/root/work/rel0039/pin2.json`). hanoi -O1 builds (23.2 s); -O0 exits 5.
- **#134 on a device** (EXECUTED, Pixel 8 Pro, Android 17, wireless adb): the test module built by the 0041 seed
  reports `versionName=2.0.0-dev` in `dumpsys package`. The seed's APK is unsigned: `adb install` refused it
  until it was zipaligned and signed with the SDK debug key. #134 closed by the merge, evidence commented.
- **Next:** #135 (ADR-416, `replace <CID> @name`; the batch parser's `replace` lives inside `ws_translate`'s
  closure in the driver), OI-54 step 2 (hanoi -O0), OI-62. Small: make `test_callback_programs` skip without
  `jmods`.

## Release 0042 on `main`: carrier replace by CID, Wasm offset check, container sizing — 2026-11-24

`main` = merge of #171 (`d8c2c61`). `rotate.sh state`: `validated 0042`, `profile released`.
Seeds: Linux `8d7745ab…` (31,851,585 bytes), Windows `4d361a39…` (31,905,280). BBC pins it (MrxSiN/BBC#12).
Supersedes the "Next" of "Release 0041 on `main`" above. The owner asked for the campaign to continue, so the calls
below were made without asking.

- **What landed** (four driver transactions, three sub-batch PRs into `release/0042`):
  - #157 (#135, ADR-416, ADR-418): batch `replace <TARGET CID> @name` swaps a carrier natively.
  - #158 (OI-62): the legacy Wasm32 profile rejects a checked offset wider than 32 bits (`WASM-CHECKED-OFFSET-BITS`).
  - #161 (OI-54 step 2 part 1, ADR-419): the x86-64 container buffer is sized from the image.
- **Before the rotation** (Phase 1): `evolve.sh check` passed and `evolve.sh replay` replayed 221 of 221 (1 h 45 min).
  #47 and #51 were assessed and commented (not bounded for this release; XAX owns both; #47 waits on #51 and on an
  AArch64 callback ADR). OI-49, OI-56, OI-59 and OI-61 got CLOSED lines (#162). OI-54 part 2 moved to 0043 after a
  workspace census (#164): hanoi's per-value tables (56M words) do not fit the free spans above the arena.
- **Rotation** (#169, EXECUTED, WSL 2): build, `confirm` on both targets, SNAPSHOTS line, `evidence/run.sh` (replay
  221 of 221), `validated 0042 evidence=557aeaba…` on the first run. V1: python-free seed 390 s; full self-host
  13,537 s, three generations `8d7745ab…`. `main` was merged into the release branch twice (#163, #170); the native
  status tool reports every block current on the merged tree.
- **BBC:** `rebuild.sh` for the four transactions (every driver blob matched the ledger); `bbc.exe` `92b24c61…`
  (36,151,296 bytes); `check.py` 372 of 372, 488 runs, 0 mismatches, 5 of 5 error paths; capacity fixtures and
  ThreadsHideAds equal 0039-0041. hanoi on Windows 11: -O1 builds (24.2 s) and runs; -O0 exits 5 (OI-54). `bbc.exe`
  needs `bbc-windows-x86_64.xax` and `bbc-android-arm64.xax` beside it, or every command exits 3.
- **Device** (Pixel 8 Pro, wireless adb `192.168.50.88:44929`): `test_libxposed_lifecycle.py` 7 of 7 with the 0042
  seed, the v3 module run under `dalvikvm64`. The scratch `/root/work/bin/adb` wrapper lost its execute bit when edited
  through `\wsl.localhost` (`sed -i`); the ART step then returns silently. Check `adb devices` through the wrapper.
- **Full suite** (`-n 2`, 2 h 39 min): 1,666 passed, 11 failed. The expected nine (B1 binding, eight JVM/JDWP tests
  with the Windows-`java` wrapper); 336 `test_xax_x86_64_views` subtests from fork ENOMEM (the file alone passes).
  Two new, both pre-existing and found by hash-seed-dependent random corpora:
  - `test_xax_selfhost_verify_exact::test_object_sites`: a store with a missing object is rejected by the reference
    (`ID-REFERENCE-RESOLVED`) but declined by native `verify`, with the 0041 seed too; fails for `PYTHONHASHSEED` 0
    and 1, passes for 2-5.
  - `test_xax_selfhost_graph::test_mutated_bodies_give_the_same_parse_or_diagnostic`: the Python reference parser
    raises `IndexError` on one mutated body. Reproduces alone (16 min).
- **Also on `main` this session:** the agent entry point and task routes (#166, #167), deleted dead native dirs
  (#165), and the native status tool replacing `xax_status_docs.py` (#168; `status-tool/status.sh check|write`).
- **Next:**
  1. The status tool on Windows: make its main driver-shaped so `windows/generator/generate.sh` hosts it unchanged,
     and the PE target by batch `replace <target CID>` (needs the 0042 seed, now pinned); then
     `test_status_docs.py` runs its levels, targets and rewrite cases on Windows (bootstrap stays Linux-only, OI-60).
  2. The two new single-case failures above (a native verifier decline; a reference parser crash).
  3. OI-54 step 2 part 2 (choose packed tables, a second workspace view, or growable views), then step 3.
  4. `xax_replacement.py` and its test to native XAX (needs a JSON reader with exact binary64 conversion).

## Release 0043 open on `release/0043`: one driver sub-batch in — 2026-11-25

`main` = `39695c2`. `release/0043` = `75827cb` (cut from `5aadffa`), not rotated; the pinned seed is still 0042.
Continues "Release 0042 on `main`" above.

- **Release branch** (#175, ledger 0043 `snapshot-missing-reference`): native `verify` declined a snapshot whose
  package or signature reference is missing; the plan (F1012) now calls a new `@lmscan` and rejects with the
  reference's `ID-REFERENCE-RESOLVED`. C1 EXECUTED (3 min 27 s); with the candidate `test_xax_selfhost_verify_exact`
  8 of 8, `test_object_sites` under PYTHONHASHSEED 0 and 1 230 exact, 0 declined. The new fixture test fails with the
  0042 seed until rotation.
- **On `main`:** #176, the reference's memory-fact pass no longer raises `IndexError` on an operand-less node
  (`test_xax_selfhost_graph.py` 4 passed, 3,018 subtests, 21 min 53 s); #174, OI-60's two developer paths removed.
- **Not started:** OI-54 step 2 part 2 (a layout decision, then step 3), OI-58 item 1, so 1d stays closed by its own
  condition; the Windows status tool (2a), OI-60's ledger tool, OI-51, the measurement items, rotation, full suite.
- **Next:** OI-54 part 2 and OI-58 item 1 as further sub-batches into `release/0043`, then rotate once.
  Shell note: from Git Bash, run `wsl` with `MSYS_NO_PATHCONV=1`, or `/mnt/...` arguments are rewritten.

## Release 0043 on `main`; release 0044 needs an owner decision — 2026-11-26

`main` = merge of #195 (`631bef2`). `rotate.sh state`: `validated 0043`, `profile released`.
Seeds: Linux `0f009fe9…` (31,853,393 bytes), Windows `f95af786…` (31,906,816). BBC pins it (MrxSiN/BBC#13).
Supersedes "Release 0043 open on `release/0043`" above. The owner asked for the campaign to run overnight without
questions, so the calls below were made without asking.

- **Release 0043** (one driver transaction, #175: native `verify` rejects a snapshot whose package or signature
  reference is missing). Rotation #193, main merged in #194, release #195. EXECUTED on WSL 2 unless noted:
  - `evolve.sh check` and `replay` (222 of 222, 1 h 47 min) before the rotation; the evidence run's replay 222 of 222.
  - `rotate.sh build`, `confirm` on both targets, SNAPSHOTS line, `validated 0043 evidence=162dc6e2…`, B0-B6 hold.
  - V1: python-free seed 462 s; full self-host 16,201 s, three generations `0f009fe9…`.
  - BBC: `rebuild.sh` for the transaction (the driver blobs matched the ledger); `bbc.exe` `4521cc64…` (36,152,832
    bytes). `check.py` (WSL, qemu for Android) and the native check tool (#191) on Windows 11 with the Pixel 8 Pro
    (`192.168.50.88:43827`) both give 372 of 372 compiles, 488 runs, 0 mismatches, 5 of 5 error paths (native: 232 s).
    Capacity fixtures and the six ThreadsHideAds programs equal 0039-0042.
  - Full suite (`-n 2`, `XAX_REQUIRE_NATIVE=1`, 3 h 10 min): 1,671 passed, 9 failed, 302 skipped, 337 failed subtests.
    The expected nine (B1 binding, eight JVM/JDWP tests with the Windows-`java` wrapper); 336 `test_xax_x86_64_views`
    subtests from fork ENOMEM (the file alone: 4 passed, 336 subtests); one `test_xax_selfhost_driver` subtest: the
    frozen pre-0029 driver now rejects the 0043 driver store with `FOREIGN-CALL-ABI` first (fixed in #193; 29 subtests
    pass alone). On the tree with main merged (#194): `status.sh check` exit 0; the rotation, status, Windows
    generator, evidence and evolution tests 25 passed, 6 skipped (1 h 54 min, a full replay with main's `evolve.sh`).
  - hanoi with the 0043 `bbc.exe` on Windows 11: -O1 builds (21.7 s) and runs (exit 0, 19,090 bytes); -O0 exits 5.
- **Release 0044 (ADR-423 amendment 3) is blocked on an owner decision**, recorded as ADR-423 amendment 4 (#192,
  proposal). `release/0044` was not cut. EXECUTED on Windows 11 with the 0043 Windows seed:
  - (a) as one define batch (1,006 functions with 164,266 workspace offsets plus their callers: 1,036 definitions,
    176,763,558 bytes) is rejected at once: `XAX.DRIVER.CAPACITY`, `DRIVER-FILE-CAPACITY`, expected 16,777,216.
  - The edit engine keeps the batch text, the record and every new object's preimage inside the 2 GiB workspace, one
    byte per word, with 16 MiB / 2^24-byte / 256-mutation limits. (b) changes every workspace signature at once (it
    cannot be split) and needs about 62 MB of preimage. Amendment 4 lists three options; option 1 (recommended):
    `replace <CID>` for a type object plus larger mutation and preimage limits in 0044, (b) as a small batch in 0045.
  - Batch rules measured: several `replace`s per batch apply and verify, also when the replaced functions share a
    direct caller; a replaced function must not be an ancestor of another one in the same batch (verify then fails
    with a missing object, in either order, with or without `@` references). (a) split into antichains under the
    16 MiB text and an estimated 13 MB preimage per batch takes 61 transactions, so it was not started: the owner's
    choice decides whether larger limits come first.
  - (c) found: F86 sets the x86-64 arena to [125,829,120, 209,715,200) words (words 268,435,404/405, and the end once
    more at a record's +210); 42,545 constants lie between the arena's end and 2^28 − 1. Moving the arena to
    [2^28, 2^30) after (b) leaves them alone.
  - Amendment 3's overcommit risk, MEASURED on WSL 2 (`overcommit_memory` 0, 19.2 GiB RAM, 5 GiB swap, beside the
    full suite): main's 22 reservations with both workspaces at 8 GiB, as the Linux layer makes them
    (`mmap(0, n, 3, 34, -1, 0)`), all succeed, 20.46 GiB in all. The heuristic checks each mapping against RAM plus
    swap, so a host with less than 8 GiB of both would refuse each workspace.
  - The 0044 batch generators are scratch (never committed), kept outside the repository in WSL
    `/root/work/r44-tools/` (README.txt there). Views for them come from the test reference renderer
    (`tests/test_xax_selfhost_edit.ws_view`), byte-identical to `xaxc edit`'s views and 8 min for the whole driver
    against about 45 s per function natively.
- **Part C (ADR-424 to ADR-429) not started:** it waits for 0044's merge, and the architecture-review session's
  agreement not to touch main or the build entry before then still holds. Main's census on release 0043 equals the
  hand-off's (2,329 blocks, 41,097 nodes, 261,602 values, 542 below `VCAP`); main did not change in 0043.
- **Open issues touched:** OI-54 OPEN (step 2 part 2 waits on amendment 4's choice). OI-52 R3 OPEN. Others untouched.
- **Next:**
  1. The owner picks an option in ADR-423 amendment 4; then cut `release/0044` from `main` and follow it.
  2. Part C after 0044 merges.
## Release 0044 open: 8 GiB workspace, offsets and clamps in; arena move waits — 2026-11-26

`release/0044` = `9e14c77`, not rotated; the pinned seed is still 0043. Supersedes the "Next" of "Release 0043 on
`main`" above. The owner chose ADR-423 amendment 4's option 1 and asked for (b) and the rest in 0044.

- **On `release/0044`** (all EXECUTED on WSL 2):
  - #198 (ADR-430): `replace <CID>` accepts a type; 4,096 mutations; 2^26 preimage words. C1 = C2; C1 replays 226 of 226.
  - #199 (ADR-430): a supplied object names rebuilt objects by their new CIDs; unreached rebuilt objects are dropped.
    C1 = C2; C1 replays 228 of 228; the driver's (b) batch applies in 554 s and verifies.
  - #200: `0044-workspace-8gib`, applied with `XAXC` = the 0044 candidate (the 0043 seed cannot). C1 = C2; corpus
    differential against the 0043 seed 197 of 197 the same.
  - #201: `0044-workspace-offsets-01..25` (1,011 functions, 161,802 clamps). C1 = C2 (`161ed4be…`), C2 runs; corpus
    198 of 198 the same.
- **Not in 0044** (ADR-423 amendment 5): (c) the x86-64 arena move and (d) the capacity. With them C2 crashes; F86
  variants isolate the arena move. hanoi -O0 still declines.
- **Before the rotation**, `evolve.sh replay` and `test_store_regeneration` need `XAXC` set to a 0044 candidate
  (WSL `/root/work/c48/xaxc1`). Scratch generators are in WSL `/root/work/r44-tools/` (never commit them).
- **Not run:** rotation, V2 record, BBC rebuild and native check, status blocks, the full suite, Part C.
- **Next:** rotate release 0044 (the chain as for 0043, with `XAXC` for the pre-rotation replay), merge it into
  `main`, pin BBC; then find the arena dependency (amendment 5's lead) and land (c) and (d); then Part C.

## Windows R4 (`windows-x86_64-pe`): gap and causes, no timing — 2026-11-26

`main` = `1cc383a`. Release 0044 is open in another session; nothing here touches the driver, the request, `LEDGER`
or `release/0044`. The PC and WSL were busy, so no timing ran.

- **Gap** (validator `recompute_runtime_verdict`, EXECUTED): one workload, `windows_chains_soa_evidence.json`.
  The XAX arm's median is 0.13166 s against 0.10625 s for `gcc-O2-soa`, a ratio of 1.239. The one-sided p that XAX
  is faster is 0.999. It leads `rustc-O3` (0.866x).
- **Causes**: `XAX_OPEN_ISSUES.md` OI-58, "Static comparison with the 0043 seed". The 0043 seed builds the measured
  binary unchanged. The `steps` workaround is no longer needed. The per-lookup exit code explains only a small part
  of the gap.
- **Discrepancy, reported and not changed:** the `linux-x86_64` row's `competitive` entry cites
  `oi37_chains_evidence.json`, which recomputes as a lead. The newer `oi37_chains_evidence_0033.json` recomputes as
  1.0205x `rustc-O3`, which is not a lead.
- **Plan, in order** (each step changes one thing and needs a measurement before the next):
  1. When the PC is free: rerun the baseline with `xbench.exe` (six arms, 34 rounds). Also run 3 placements of each
     arm (XAX: the committed batch and the `bit.or`-free batch; C: `-falign-loops=16/32/64`). This tests OI-58
     item 4.
  2. Program side: drop the `bit.or` workaround (delete `N71`, pass `P67`, renumber `N72..` down by one). It needs
     no compiler change.
  3. Sub-batch A (release 0045, x86-64 general backend and driver, C1 + C2): bind a loop-header parameter to the
     pinned register when every incoming edge passes a value pinned there (or that value plus a constant). This
     removes the `r8`/`r14` copies and the exit stub. It is not drafted. The native twin of the positional binding
     in `lower_block` (reference `xax_x86_64_regalloc.py`, `allocatable[index]`) must be located with `xaxc edit`
     views first.
  4. Sub-batch B: let a stub's or a rotated copy's jump to a rotatable header run the header's test (rotation),
     with the nesting bounded to one level. It is not drafted.
  5. Sub-batch C: match a masked or bounds-checked head in the prefetch pass (OI-58 item 2), so the workload can
     use the Linux bounds-check form. Only if step 1 shows that the mask matters.
- **Not done:** native batch text for A to C. It is authored only after `xaxc edit` views of the driver functions,
  and it is applied only after 0044 merges. No sub-batch was applied anywhere.
- **Continuation prompt:** "Windows R4: read the last section of XAX_HANDOFF.md and OI-58's 2026-11-26 findings.
  When the owner says the PC is free, run plan step 1. Once release 0044 is on `main`, cut or join `release/0045`
  and do steps 3 to 5 as separate sub-batches, never editing another session's sub-batches."

## Windows R4: baseline re-measured, placement test — 2026-11-26

Continues "Windows R4 (`windows-x86_64-pe`): gap and causes, no timing" above; plan step 1 is done.

- **MEASURED** (XAX_BENCHMARKS.md 15.41): the XAX arm is 1.12x to 1.17x the C twin over four runs (p = 1.0). It
  leads rustc (0.93x to 0.94x). R4 stays withheld, and the matrix is unchanged.
- **Placement:** without the `bit.or` workaround the XAX arm is slower (1.17x, 1.22x), although it has fewer
  instructions. gcc's loop alignment moves its arm by under 7%. Plan step 2 is therefore not taken: the batch keeps
  the workaround until a layout fix makes the shorter form faster.
- **Next:** find what makes XAX code placement-sensitive before writing sub-batches A and B, for example by
  hand-padding copies of `chains.exe` as a diagnostic (never as evidence). After 0044 merges, the sub-batches go
  to `release/0045`.

## Windows R4: where the walk loses, and the v4 form — 2026-11-27

Continues "Windows R4: baseline re-measured, placement test" above. Release 0044 is still open, so no compiler
change was made.

- **Diagnosis** (C-hosted copies of XAX's lookup, paired with gcc's; a diagnostic, not evidence): OI-58 "Where the
  walk loses". The link mask costs about 15%; a predicted bounds compare costs as much. A prefetch 3 or 4 links
  deep with gcc's loop order gives 0.87 to 0.92 of gcc's lookup.
- **MEASURED** (XAX_BENCHMARKS.md 15.42): the v4 batch (wide views committed on touch, no mask, prefetch kept)
  is 1.13x and 1.18x the fastest arm. R4 stays withheld, and the matrix is unchanged.
- **Native fault found:** heap-view types equal to existing store objects, or of instance 2^35, make `resolve`
  decline silently (OI-58).
- **Next, on `release/0045` after 0044 merges** (one sub-batch each, C1 and C2):
  - (a) the ADR-211 prefetch, deepened 3 to 4 links;
  - (b) a walk layout that closes on the key compare;
  - (c) `mul.wrap(x, 1)` without `shl r, 0`.
  
  Then rebuild `chains_v4_request.batch` and measure. Authoring (a) needs the native prefetch function's view
  from the driver (`xaxc edit <driver> F<n>`) and a scratch application to test. The owner has not yet said
  whether a scratch-copy application is allowed before 0044 merges.
- **Continuation prompt:** "Windows R4: read the last XAX_HANDOFF.md section and OI-58 2026-11-27. Once release
  0044 is on main, cut or join release/0045 and do sub-batches (a) to (c) for the x86-64 general backend. Then
  rebuild chains_v4_request.batch and measure with xbench until the validator accepts R4."

## Release 0044 on `main`; Android items; the arena move narrowed — 2026-11-27

`main` = `72bea86`, the merge of the release 0044 PR [#218](https://github.com/MrxSiN/XAX/pull/218). `rotate.sh state`: `validated 0044`. Seeds: Linux `161ed4be…`
(34,020,447 bytes), Windows `0f58d119…` (34,075,136). Supersedes the "Next" of "Release 0044 open: 8 GiB workspace,
offsets and clamps in; arena move waits" above. The owner asked for the work to run overnight without questions, so
the calls below were made without asking.

- **Release 0044** (32 driver transactions: edit-engine limits, supplied objects after rebuilds, the 8 GiB workspace,
  64-bit workspace offsets and clamps at 2^30). Rotation #214, main merged into the release in #217, release PR #218. EXECUTED on WSL 2 unless noted:
  - `evolve.sh check` and `replay` with `XAXC` = the 0044 candidate: 254 of 254 (2 h 36 min). Evidence run's replay
    with the candidate seed: 254 of 254.
  - `rotate.sh build`, `confirm` on both targets, SNAPSHOTS line, `validated 0044 evidence=5900aaa6…`; B0-B6 hold.
  - BBC: 30 transactions through `rebuild.sh`. `limits-4` (two constants of main) and `workspace-8gib` name the
    production entry, which BBC holds as five Windows variants: `limits-4` as `const` batches per variant;
    `workspace-8gib` split in six batches (one batch is 30 MB, over the 16 MiB batch limit; the type replace alone
    passes the 2^26 preimage limit on BBC's 72 MB store): stub four variants, type + the fifth, then each variant
    with its callees mapped to their rebuilt CIDs and the two functions the stubs made unreachable supplied again.
    Recorded in `transactions/production_driver/native/README.md`. Scratch tools: WSL `/root/work/r44-tools/`
    (README.txt), `/root/work/bbc44*.sh`, `/root/work/bbc8split.sh`.
  - `bbc.exe` `3e85c76b…` (38,410,752 bytes, 243 s). Pin check (capacity fixtures, six ThreadsHideAds programs) equals
    0039-0043. hanoi on Windows 11: -O1 builds (23 s) and runs (exit 0, expected output); -O0 declines (exit 5).
  - BBC's native check (`xax_bbc_check.exe`, Windows 11): Pixel 8 Pro 372 of 372, 488 runs, 0 mismatches, 5 of 5
    (194 s); Pixel (sailfish) the same (345 s). BBC pinned to 0044 in [BBC#14](https://github.com/MrxSiN/BBC/pull/14)
    (the WSL `check.py` run: NOT RUN, the native check replaces it).
  - V1: python-free seed 432 s; full self-host 18,211 s, three generations `161ed4be…`. Full suite (3 h 54 min):
    1,673 passed, 13 failed, 340 skipped, 337 failed subtests: the nine known, 336 x86_64_views fork subtests, three
    kept-generator pins and one frozen-driver subtest (fixed in #214, 4 passed alone), and
    `test_request_tool::test_the_store_is_its_batch` (#216, open).
  - Merge of main (#217): `status.sh check` on an LF clone exit 0; rotation, status, evidence and full-self-host
    status tests 18 passed, 2 skipped (Windows-only).
  - ADR numbering: main's ADR-430/431 (R4 workload roles, Android leadership workload) kept their numbers; the
    release's ADR-430 (the edit engine changes a type in one batch) is ADR-432 since #217, as is ADR-423's reference
    to it. Commit messages and dated sections from before the merge that say "ADR-430" for the edit engine mean ADR-432.
- **Android items** (the owner's list of 2026-11-27):
  1. Pixel parity evidence committed (#210, host fixed in #211): parity derived and passed (XAX 1.0066x Kotlin).
  2. Native ADR-430 validator (#212): `compiler/bootstrap/verdict-tool/`. Not yet called by the matrix check.
  3. XAX `jsonmin` JNI library built natively: BLOCKED (#213). The production compiler declines (exit 2, no
     record) every native-image request for an Android shared target, even a one-function JNI export. The same
     AArch64 store builds natively for Linux to the cited image (`049cf5ee…`).
  4. Driver inlining sub-batch (ADR-431 (3)): not started; it goes on `release/0045`.
  5. Cited counter-parity runs: Pixel passes (#210); Pixel 8 Pro fails, Java (d8) faster at p = 0.0086, XAX 1.0189x
     (#215; block 5 rerun after the phone locked). The jsonmin APK leadership run needs item 3. The Pixel 8 Pro's
     screen-off timeout was set to 30 min during the run (old value not recorded).
- **ADR-423 amendment 5, narrowed** (all EXECUTED on WSL 2 on scratch copies of the final 0044 driver, `const`
  batches applied by the 0044 candidate; never committed). Census (`/root/work/a5/arena_census.txt`): 12 functions
  initialise the arena (cursor word 268,435,404 ← 125,829,120, limit word 268,435,405 ← 209,715,200), F467 (the
  x86-64 entry, amendment 5's "F86") among them; 4 more store the old end into word 264,241,155 and 3 add or
  subtract it (F279, F617, F654): a second allocator that starts there, which stays. Results:
  | arena [start, end) words, capacity | C1 = C2 | C2 runs |
  |---|---|---|
  | [2^28, 2^30), 2^20 (amendment 3 as written) | no | segfault |
  | [2^28, 2^28 + 84M), 262,144 | yes | yes |
  | [2^28, 2^30), 262,144 | no | segfault |
  | [2^28, 2^29), 262,144 | yes | yes |
  | [2^28, 2^30 − 2^20), 262,144 | no | illegal instruction |
  | [2^28, 2^28 + 2^29 + 2^20), 262,144 | yes | yes |
  | [2^28, 2^30 − 2^27), 262,144 | yes | yes |
  | [2^28, 2^30 − 2^27), 2^20 | yes | yes |

  So the place is fine and the capacity is fine; arena objects in the top 2^27 words of the view break C1. With the
  arena at [2^28, 2^30 − 2^27) the corpus differential against the 0044 seed gives 192 of 198 (G) and 191 of 197 (H)
  the same: the six APK and libxposed builds decline. Leads: those paths reach arena data through something still
  bounded at 2^28 words (17 functions keep a clamp at 2^28 − 1 in arithmetic that (b) did not convert, for example
  F228, which clamps an index there and truncates it to 32 bits: F19, F179, F216, F228, F264, F389, F391, F415, F43,
  F477, F564, F584, F658, F672, F702, F774, F928); and something reads or writes up to 2^27 words past an object.
- **Part C (ADR-424 to ADR-429)**: not started (it waited for release 0044 on `main`, as agreed).
- **Open issues touched:** OI-54 (step 2) narrowed as above. New issue #213 (Android shared native-image builds).
- **Next:**
  1. Cut `release/0045` from `main`. Find the APK/libxposed 2^28 bound and the top-2^27 dependency, then land (c) and
     (d) with C1 = C2, a working C2, the corpus differential and hanoi -O0.
  2. ADR-431 (3) inlining sub-batch and the Windows R4 sub-batches on `release/0045`; #213, #216.
  3. Part C.

## Release 0045 open: x86-64 arena above 2 GiB (hanoi -O0 builds), Android leaf inlining; rotation running — 2026-11-28

`main` = `d0c5184` (release 0044 merged in #218; #219 handoff; #220). `release/0045` = `cff6dfd`, cut from `main`
`b632940`, with main merged in (#222). Supersedes the "Next" of "Release 0044 on `main`; Android items; the arena move
narrowed" above. The owner asked for an unattended night with no questions; every call below was made without asking.

- **Release 0044 landed:** main merged into `release/0044` (#217: main's ADR-430/431 keep their numbers, the
  edit-engine ADR is ADR-432, also in ADR-423 amendment 5 and docs/09), release PR #218, BBC pinned to 0044
  ([BBC#14](https://github.com/MrxSiN/BBC/pull/14)), handoff #219.
- **#216 closed** (#220): not an engine change. `request.batch` alone has always made the 80,195-byte store (the one
  committed in `d382e00`); the committed store is that plus `driver.batch` (since `fdafb1f`). The test now applies both.
- **ADR-423 amendment 6** (#221, ledger `0045-x86-64-arena-above-2gib`): only F467 (the x86-64 entry) moves its arena,
  to [2^28, 2^30 − 2^27) words, with a value capacity of 2^20; the other 11 initialisers stay. EXECUTED: C1 = C2,
  corpus 197 of 197 the same; hanoi -O0 for Windows x86-64 builds with BBC's driver (318 s) and matches the expected
  output (Windows 11). Moving all 12 made six APK/libxposed builds decline; why, and what breaks above 2^30 − 2^27, is
  still not found (recorded as open in the amendment; F228's 2^28 clamp is dead code, F19/F43's clamp fixed globals).
- **ADR-431 (3)** (#223, ledger `0045-aarch64-android-leaf-inlining`): F778's `G_A64ANDROID` gate (globals slot 189,
  word 29,360,317; `GLOBALS` is 28 << 20) removed with one `operand` mutation; the reference inlines for every ABI.
  C1 = C2, corpus unchanged, reference counter library byte-identical. Not observable natively yet (the APK path takes
  only the v3 target; a v4/v5 native image is #213).
- **#213:** the reference raises `ValueError` (no lowering identity for the Android image format), so a native
  Android shared image is a design decision: a new lowering identity or a defined rejection. Findings in the issue;
  not started.
- **Part C:** not started. ADR-427 requires its baseline first; the frozen corpus (#188) still lacks its held-out
  fixture stores and answer keys, and the measured runs are at least 30 fresh agent sessions of up to 4 hours each,
  which need the owner's go-ahead for that scale.
- **Rotation 0045 running** (started 05:36, Terminal tab "release 0045 chain"): WSL `/root/work/chain45.sh` runs
  `rel45.sh` (check, replay with the 0045 candidate `/root/work/a6/c1`, rotate build/confirm, SNAPSHOTS, evidence,
  validate, status blocks, test_rotate_tool) then `rel45b.sh` (BBC's two `rebuild.sh` transactions, `bbc.exe` into
  `D:\GitHub\XAX-work-bbc45r`, pin run, V1 benches, full suite), committing on branch `rotation-0045` in
  `/root/work/r45r`. Logs: `/root/work/logs/rel0045{,b}.log`, `.term`, `.suite`. About 10 h.
- **Next:**
  1. When `rel0045b.log` says POST-DONE: read the suite failures against 0044's known list, fix what the release
     caused, fetch `rotation-0045` to Windows (`git fetch //wsl.localhost/Ubuntu-24.04-D/root/work/r45r
     rotation-0045:rotation-0045`), open the rotation PR into `release/0045`, then the release PR into `main`.
  2. BBC: native check (`xax_bbc_check.exe`) on both Pixels with the new `bbc.exe`, hanoi -O0 for Windows again, then
     pin BBC to 0045.
  3. #213 and ADR-431 (1)/(2) need the owner; Part C needs the owner's go-ahead for the ADR-427 runs.
- **Continuation prompt:** "Continue the XAX campaign: read the last XAX_HANDOFF.md section. Release 0045's rotation
  chain ran in WSL (`/root/work/logs/rel0045b.log`). If it reached POST-DONE, check the suite, open the rotation PR
  into release/0045 and the release PR into main, merge them once their gates pass, then BBC's native check on both
  Pixels and the BBC pin. If it stopped, read the log, fix and rerun from the failed step."

## Release process speed and size: measurements, cleanup, ADR-433 — 2026-11-28

Supersedes nothing; the "Next" of "Release 0045 open…" above still applies to release 0045 itself. Release 0045's
chain validated `0045` at 11:21 (`evidence=103843b7…`, branch `rotation-0045` in WSL `/root/work/r45r`) and was in
its post-validate half (`rel45b.sh`) during this work, which therefore ran only light jobs.

- **ADR-433** (#225) records the owner's decisions: one replay per release (in the V2 evidence run), checkpointed
  replay, V1 without its repeated generations, the suite once per release, derived stores stay committed for now
  (13 readers), seeds stay in git. The same PR makes `test_xax_selfhost_evolution`'s replay test read the evidence
  records (0.5 s instead of about 1 h 50 min when a record names the committed LEDGER blob; EXECUTED, WSL 2).
- **Measured** (EXECUTED):

  | What | Value |
  |---|---|
  | `D:\GitHub\XAX\.git` (`git count-objects -vH`) | 3.65 GiB in 3,349 loose objects, 437 MiB in 3 packs (4.1 GB on disk) |
  | `git gc --aggressive` on a `--mirror --no-hardlinks` clone | 2,865 s (12.9 GB peak RSS on Windows): 4.1 GB on disk becomes 694 MB, no loose objects, 14,671 objects in 2 packs (692.85 MiB); the clone was deleted afterwards |
  | Store history (blobs, raw) | request 109 (5.5 GB), driver 118 (5.7 GB), `bbc.xax` 31 (2.0 GB), `bbc_request.xax` 17 (1.2 GB), Linux seed 65 (1.8 GB), Windows seed 18 (0.6 GB) |
  | WSL VHDX `D:\WSL\Ubuntu-24.04\ext4.vhdx` | 64.9 GB file; 55 GB used inside before cleanup, 26 GB after |
  | WSL `/root/work` | 13 GB after cleanup (r45r 5.1 GB, a5 2.9 GB, rel0045 1.3 GB) |
  | Release 0045 chain steps | check 2 s; scratch replay 2 h 26 min; build 15 min; confirm 7 + 11 min; reference snapshot 4 min; V2 evidence 2 h 43 min (its own full replay included) |

- **Cleanup** (EXECUTED): WSL `/root/XAX` (its leftovers were ledger 0026, whose three batches equal main's byte for
  byte; a text patch is kept at `/root/work/keep/root-XAX-ledger0026-leftovers.patch`), `r43`, `r44`, `r44b`, `r44r`,
  `campaign`, `m44`, `i216`, `r45`, `a5/arena*`, `c48`, `rel0044` and older per-release scratch (`sb0034`, `sb0035`,
  `win0033`, `c37`, `c58`, `bbc41`, …). Their unpushed commits were checked first: all on `origin` except superseded
  tries (`rotation-0039-try1`, an old `r44-supplied` tip, a scratch `tmp`). Windows: worktrees `XAX-r4`, `XAX-r44`,
  `XAX-m44` and three scratchpad `wt-*` (all merged, clean), `XAX-work-bbc44`, and 45 merged local branches.
  NOT RUN: VHDX compaction (needs a WSL shutdown; after POST-DONE).
- **WSL memory** (written, not applied): `C:\Users\SiN\.wslconfig` (16 GB swap on `D:\WSL\swap.vhdx`,
  `autoMemoryReclaim=gradual`, `sparseVhd=true`) and `/etc/sysctl.d/90-xax-overcommit.conf` (`vm.overcommit_memory = 1`).
  Both take effect at the next WSL start. NOT RUN: the `test_xax_x86_64_views -n 2` rerun.
- **V1 bench:** BLOCKED on design, not started. `bench_full_selfhost` holds three generations, a corpus run by four
  executables and a fourth full ledger replay (its W2 `evolution` section, replayed by C1); the reference B-level
  derivation (`xax_selfhost.linux_x86_64_status`) requires exactly three generations and the C1 replay, and
  `test_evidence_v2` builds its V2 mutation cases from the V1 record. So dropping the generations changes
  `linux_x86_64_status`, `test_full_selfhost_status` and `test_evidence_v2` together; since the V2 record already holds
  the generations, the fixed point and the replay, the plan is: V1 records only C0's corpus outcomes against the
  reference, and the reference status reads generations and replay from the V2 record.
- **Release 0046 scripts** (scratch): `/root/work/rel46.sh` (from `rel45.sh`: no scratch replay, a `--shared` clone,
  `XAXC46` names the candidate). `rel46b.sh` is to be written once 0046's transactions are known.
- **Estimate for the next release** (from the measured parts): genesis replay once: build 15 + confirm 18 + snapshot 4
  + evidence 163 + BBC and `bbc.exe` about 15 + pin 10 + V1 corpus-only about 40 + suite about 120 (3 h 54 min minus
  the evolution replay) ≈ 6.5 h, against about 13.5 h for 0045 (two extra replays and V1's 5 h). A checkpointed
  release (evidence about 20 min plus the new transactions) ≈ 4 h.
- **Next:**
  1. After `rel0045b.log` says POST-DONE: the rotation and release PRs for 0045 (see the section above); then
     `wsl --shutdown`, `Optimize-VHD` or `diskpart compact vdisk` on the VHDX, start WSL and check that
     `vm.overcommit_memory` is 1 and swap is 16 GB; rerun `test_xax_x86_64_views.py -n 2`.
  2. Suite: one xdist group for the driver-sized reference tests, StoreReader caches cleared between tests; measure
     the full suite at `-n 4`.
  3. Tooling PRs on `main`: `xax_ledger after <bootstrap> <prefix ledger> <out>` (native batch on
     `xax_ledger.xax`: exit 1 unless the file is a byte prefix of the LEDGER, else the transaction lines after it) and
     `evolve.sh replay --from <LEDGER blob>` using it; a worker count for replay (transactions grouped so a chained
     transaction stays with its predecessor); the V1 change above; evolve.sh docs (one driver blob per PR). Show a
     checkpointed and a parallel replay give the full serial replay's `replayed` line.
  4. Release 0046 driver sub-batches once 0045 is on `main`: MAP_NORESERVE on the two workspace reservations, arena
     pages returned after each function, skip verifying a replay input that is a committed verified store, then a
     design note for ADR-423 amendment 4 option 3.
- **Continuation prompt:** "Continue the XAX release-speed work: read the last two XAX_HANDOFF.md sections. If
  `/root/work/logs/rel0045b.log` says POST-DONE, land release 0045 first, then do the Next list of the speed section
  in order."

## Python retirement, first pass: inventory, 61 files deleted, the oracle on Windows — 2026-11-28

`main` = `5936f76`. Supersedes nothing; ran beside release 0045's chain (`rel0045b.log` was at `pfs 469 s`, in
`bench_full_selfhost`, throughout), so only Windows jobs and small WSL stores ran. Calls made without asking, as
the owner asked.

- **Inventory** (#233): `compiler/migration/python_authority_inventory.json` now lists every Python file outside
  `reference/` (`files`: 108 entries with `class`, `run_by`, `release`; one `tests` entry; `release_roots`; a `release`
  flag on each `src/` module), from an `ast` import walk plus the non-import callers. Everything in `src/` and 101 of
  the 108 other files are reachable from the release's roots (the suite, `bench_full_selfhost.py`,
  `bench_python_free_seed.py`); `tests/test_python_authority_inventory.py` keeps the list complete.
- **Deleted, no caller** (EXECUTED: `pytest --collect-only` collects the same 2025 tests): six BBC probes and bench
  drivers in `production_driver/native/tools` (#227), 42 benchmark evidence drivers (#228), four store builders in
  `src/` (#230), the N0, S8, M11 and ledger-0024 tools (#231), two JVM bench drivers, `construct/probe_hash.py` and the
  MCP example client (#232). No `reference/` module lost its last importer.
- **Native oracle on Windows** (#234): `oracle/driver.batch` gives main the general driver's entry; `generate.sh`
  hosts it as `xax_oracle_windows.xax`; `oracle_execute` is native on Windows too. EXECUTED: both oracles agree on
  4,111 cases on Windows 11 and on Linux (WSL 2) (`benchmarks/oracle_windows_evidence.json`); both seeds make the
  same stores. The oracle-backed tests take 148 s on Windows instead of 42 s (a process per case). New limits: 4 to
  1,024 arguments, each under 4 KiB.
- **Slice 4: BLOCKED on design.** The prompt's slice 4 (heap views and pointers, then floats and foreign calls)
  differs from `docs/proposals/native-oracle.md` §4 (aggregates, sums, floats; foreign calls declined for good). The
  Python executor has no `heap.view` or `call.foreign` semantics; its only heap memory is borrowed-view parameters,
  and no test passes those to `execute`, so there is no corpus for both oracles to agree on. The owner decides: either
  the doc's slice 4 (corpus `test_xax_general_language`), or a heap-pointer argument form for both executors with a
  new corpus. Floats natively would use XAX float operations, whose lowering is what the oracle checks (an
  independence question for ADR-405).
- **Ports: NOT RUN.** Every remaining file outside `reference/` except seven is release-needed, and the prompt holds
  those until 0045 is on `main`. The seven: `bench_selfhost_x86_64.py` (re-records evidence a test checks),
  `make_android_root.py`, `construct/host.py` and `probe_seed.py` (README commands), `mcp/chain.py`, `bench.py`,
  `fingerprint.py` ("port pending"; `fingerprint` needs SHA-256 and a file list, no directory listing exists in the
  host functions).
- **Note:** #234 changed four test files on `main` (`test_native_oracle`, `test_windows_generator`,
  `test_xax_byte_view_widening`, and #233's inventory test) while the release's suite runs from its own clone
  (`/root/work/r45r`); its result is unaffected, but the release PR's merge into `main` meets them.
- **Plan: every tool runs natively on Windows** (the owner approved it in a side session, 2026-11-28: most work ran
  in WSL as if it depended on it). Every tool and script runs on Windows from the same store: host functions only,
  the Windows store made by `windows/generator/generate.sh`, no hand-kept duplicate. WSL stays only for running
  Linux target output (the Linux self-build fixed point, `rotate.sh confirm` for Linux, Linux corpus runs). Order:
  1. Done (#234): the oracle on the driver's host functions, `xax_oracle_windows.xax`.
  2. After 0045 is on `main` (the release-script rule): seed selection by host in `evolve.sh`, `rotate.sh`,
     `selfbuild.sh` and `evidence/run.sh`, as `status.sh` and now `oracle.sh` do (`uname` picks the Linux seed or
     `xaxc-windows-x86_64.exe`).
  3. Checked 2026-11-28: `status.sh` no longer refuses the bootstrap block on Windows; it builds
     `xax_evidence_windows.xax` and `xax_rotate_windows.xax` there. Only `status-tool/README.md` lines 15-16 still
     say it does. NOT RUN: `status.sh check` on Windows; fix the README once that run agrees with Linux.
  4. Optional: a test that every tool store has a generated Windows twin. Today every one does
     (evidence, ledger, request, oracle, rotate, status, verdict, hosting); `evolution/native/0024/narrow_signed_compare.xax`
     is a one-off Linux check program and `ledger-tool/seed.xax` the base store, so neither is a tool.
- **Next:**
  1. After 0045 is on `main`: port the release-needed tools one by one, smallest first, each proven by a byte diff
     against the Python on the real repository and fixtures, deleting the Python and its callers in the same PR.
  2. The owner's slice 4 decision, then that slice with an evidence JSON and the tests moved.
  3. The Windows-native plan above, items 2 to 4.
- **Continuation prompt:** "Continue the XAX Python retirement: read the last XAX_HANDOFF.md section. Once release
  0045 is on main, port the release-needed Python tools natively one PR each, smallest first; ask the owner for the
  oracle slice 4 decision."

## Native oracle slice 4 done: aggregates, sums, floats — 2026-11-28

`main` after #241. Supersedes the "Slice 4: BLOCKED on design" item of "Python retirement, first pass…" above: the owner
chose the design doc's slice 4 (aggregates, sums, floats).

- **Aggregates and sums** (#239, README #240): `slice4-types.batch` and `slice4-aggregates.batch` on `xax_oracle.xax`
  (`@op4`, an arena in the frame view, the `sum-variant` trap). EXECUTED: 10 cases agree on Windows and Linux.
- **Floats** (#241): `slice4-floats-types.batch` and `slice4-floats.batch` (`@op5`, integer soft-float, round to nearest
  even). XAX cannot reinterpret bits as a float (`pointer.cast` between element types is rejected, a checked load is
  always `bits`), so the float semantics are written in integers. EXECUTED: 2,038 float cases agree on Windows and Linux
  (NaNs compared as a class), 104 of them `float-conversion` traps.
- `test_xax_general_language` takes all eight of its checks from `oracle_execute` (floats as their bits).
- **Limits:** a 57,344-byte arena for aggregates and sums, never freed (past it, `decline 0`); aggregate and sum entry
  parameters and results are not checked.
- **Next:** the Python retirement's ports after 0045 is on `main` (the section above); the next oracle area is the one
  `docs/proposals/native-oracle.md` §4 lists after slice 4 (none: foreign calls, target and meta operations stay
  declined), so the remaining `reference/` executor users are the tests that need those.

## Release 0045 on `main`; BBC pinned; WSL memory and disk settings applied — 2026-11-28

`main` = `8a2cf32` (release PR #247). `rotate.sh state`: `validated 0045`. Seeds: Linux `2707127d…` (34,020,447
bytes), Windows `c6ea725a…` (34,075,136). Supersedes the "Next" items 1 of the two sections above.

- **Release 0045 chain** (EXECUTED, WSL 2, 05:36–20:35, unattended): check, replay 256 of 256 (2 h 26 min), build,
  confirm on both targets, SNAPSHOTS, V2 evidence (2 h 43 min, `validated 0045 evidence=103843b7…`), status blocks,
  BBC's two `rebuild.sh` transactions (819 s), `bbc.exe` `12b9566b…` (396 s), pin check equal to 0039-0044,
  python-free seed 469 s, full self-host 18,355 s (three generations `2707127d…`), full suite 3 h 44 min at `-n 2`:
  1,676 passed, 346 failed, 342 skipped. Failures: the nine known, the 336 `test_xax_x86_64_views` fork subtests, and
  `test_xax_selfhost_android_bundle::test_frame_path_and_register_allocator_builds`.
- **That new failure:** the frozen self-host stores `xax_aarch64_general.xax` (its F127 is the driver's F778 graph) and
  `xax_android.xax` keep ADR-431's Android inlining gate, so their output no longer equalled the changed reference. The
  ledger was already validated, so the rotation PR #245 took the reference change back (test passes, EXECUTED) and
  ADR-431's Implementation row says (3) is finished in release 0046: `R aa3cf100…` / `F127` / `operand N415 0 N414`
  on `xax_aarch64_general.xax`, the same on `xax_android.xax` once its twin is found (render its 488 views with
  `xaxc edit` and look for the function with two loads of word 29,360,317 and one of 29,360,319; the search in WSL
  `/root/work/g431` stopped at F73 for the WSL restart), then the reference change again.
- **PRs:** rotation #245 into `release/0045`; main merged in #246 (38 commits, no conflicts; status, rotation, evidence,
  evolution tests pass on the merged tree); release #247.
- **BBC:** pinned to 0045 ([BBC#16](https://github.com/MrxSiN/BBC/pull/16)). Native check on the Pixel 8 Pro: 372 of
  372, 488 runs, 0 mismatches, 5 of 5 (190 s). Pixel (sailfish): NOT RUN, not connected. hanoi with the release
  `bbc.exe` on Windows 11: -O0 builds (590 s, the machine busy) and matches the expected 19,090 bytes; -O1 builds
  (33 s) and matches. A first -O1 attempt exited 3 (`input, output or native XAX driver failure`) and the rerun
  passed: not explained. A run of `hanoiO0.exe` without its stdin redirected waited for input; redirect it.
- **WSL** (EXECUTED after POST-DONE): `wsl --shutdown`; `wsl --manage Ubuntu-24.04-D --set-sparse true`; `fstrim -v /`;
  the new settings are live (`vm.overcommit_memory` 1, swap 16 GB). The VHDX file is still 64.9 GB nominal (62.8 GB
  allocated per `du`); D: free went from 78.5 to 82.3 GB. A full compaction (`Optimize-VHD` or `diskpart compact vdisk`)
  needs an elevated shell: NOT RUN. `test_xax_x86_64_views.py -n 2` alone passes (336 subtests, 0 ENOMEM), as it did
  before; whether the fork failures are gone shows only in the next full suite.
- **Next:** the "Next" list of "Release process speed and size…" above, items 2 to 4, then release 0046 with ADR-431
  (3)'s two store batches and the reference change, and the driver sub-batches listed there.
- **Continuation prompt:** "Continue the XAX release-speed work: read the last three XAX_HANDOFF.md sections. Release
  0045 is on main. Do the speed section's Next items 2-4 (suite scheduling and a -n 4 measurement, the ledger `after`
  command and checkpointed/parallel replay, the V1 bench change, evolve.sh docs), then cut release/0046 with ADR-431
  (3)'s store batches and the driver sub-batches."

## Release 0046: release-speed tooling, ADR-431 (3), #160; the large items move to 0047 — 2026-11-29

`main` = `e0a5e8d` before the release PR; `release/0046` = `39d31e8` (rotation PR #262). Supersedes the "Next" lists of "Release process speed and size…" and
"Release 0045 on `main`…" above. The owner's standing rule (2026-11-28, `design-choices-delegated`): decide, do not ask.

- **Tooling on `main`** (ADR-433):
  - #253 suite scheduling: driver-sized test files in one xdist group, class state dropped after its class. MEASURED
    (WSL 2, `-n 4`): 4,092 s, against 3 h 44 min at `-n 2` for 0045; the 9 known failures; the 336
    `test_xax_x86_64_views` subtests pass with no ENOMEM.
  - #255 `xax_ledger after`, `evolve.sh replay --from <blob>` and `--jobs <n>`. EXECUTED: `--from` 0044's LEDGER, 87 s;
    `--jobs 4` of all 256, 5,727 s (one worker holds a 92-transaction chain); both print 0045's record line.
  - #257 V1 bench: the corpus against the reference only (1,225 s, was 18,211 s); `linux_x86_64_status` reads the
    generations and replay from the V2 record (a `compiler/reference` change outside the ADR-431 one; the prompt's
    Phase A item 4 named it).
  - #258 `evidence/run.sh` passes `XAX_REPLAY` to the replay; #251 one driver blob per PR; #256 the ADR-423 option 3
    design note (not adopted).
- **Release 0046 sub-batches** (into `release/0046`):
  - #259 ADR-431 (3) finished: `0046-aarch64-android-leaf-inlining-aarch64` (F127) and `-android` (F416, the same
    function object `db8ee4b5…`), and the reference inlining again; `test_xax_selfhost_android_bundle` passes.
  - #260 #160 (ADR-436): `0046-jvm-ldc-utf8` on F940. C1 = C2 `20ff5f40…`; corpus differential 198 of 199 the same (the
    new case: seed declines, C2 builds); hanoi -O0 Windows builds (551 s) and matches; "↓ down" APK builds, `dexdump`
    reads it. Limit: supplementary characters still decline.
  - #261 main merged in.
- **Decided, not done in 0046 (owner, 2026-11-29: "ship 0046 soon"):** #244 (ADR-434 accepted, PR #254 open with its
  spec text), #243 (ADR-435 drafted, 0047), #213, #51, #47 points 1-3 (BBC#4 is already closed), MAP_NORESERVE, arena
  page return, skip-verify on replay (checkpointed replay already 87 s). Maps of the driver code they touch are in the
  issue comments.
- **Rotation:** EXECUTED (WSL 2, unattended, `/root/work/chain46.sh` = `rel46.sh` then `rel46b.sh`, from 01:42): check, build 23.5 min,
  confirm 11 + 12 min, reference snapshot 4 min, V2 evidence 77 min (`XAX_REPLAY="--jobs 4"`: `replay 0 replayed 259 of 259
  LEDGER=1a37e9ba… xaxc=68948924…`), `validated 0046 evidence=d1b2f73d…`, B0-B6; seeds Linux `20ff5f40…` (34,020,943
  bytes), Windows `0bdc77db…` (34,075,648). BBC: one `rebuild.sh` transaction (362 s), `bbc.exe` `831aa40e…` (38,411,264
  bytes, the binary the #160 hanoi check used), pin equal to 0039-0045, native check on the Pixel 8 Pro 372 of 372, 488
  runs, 0 mismatches, 5 of 5 (189 s); Pixel (sailfish) NOT RUN, not connected. Python-free seed 437 s, V1 (corpus-only)
  528 s. Full suite `-n 4` 3,810 s: 1,687 passed, the 9 known failures, 345 skipped. Machine time 13,358 s (3 h 43 min, `chain46.sh`) against the 6.5 h estimate (13.5 h for 0045).
- **Calls made without asking** (the owner's rule and "run autonomously", 2026-11-29): the evidence run replayed from
  genesis on four workers (`--jobs 4`) rather than from 0045's LEDGER, the first release with the new tooling; ADR-434
  accepted and ADR-435 set for 0047 under the owner's delegation (PR #254 stays open: its spec text describes the 0047
  batch); skip-verify on replay deferred; BBC#4 needed nothing (closed since release 0037); the sailfish BBC check not
  run (not connected); the release C1 is the sub-batch check's C1 (`20ff5f40…`, the same request).
- **Next (release 0047):** #244 (ADR-434's batch: the JVM program scans its object table, which holds every snapshot object,
  for `jvm-export-v1` TARGETs; F854 class name, F145 method names), #213 (classifier F589 route plus an exports-only mode of the Android
  program), #51 on it, #47 points 1-3 last, #243 after #244; then MAP_NORESERVE and arena page return.
- **Continuation prompt:** "Continue XAX release 0047: read the last XAX_HANDOFF.md section. Cut release/0047 from
  main and do #244, #213, #51, #47 (1-3) and #243 in that order, one driver sub-batch each with C1 = C2, the corpus
  differential and hanoi -O0 on Windows."

## Release speed audit of 0046, and the 0047 quick wins — 2026-11-29

Adds to "Release 0046…" above; its Next list (the 0047 work) still applies.

- **Where 0046's 13,358 s went** (from `/root/work/logs/rel0046*.log` and the step directories' timestamps):
  build 23.5 min (Linux 11, of which the sub-batch had already computed the same C1 and C2; Windows 12.4, of which
  `generate.sh` 5.8); confirm 10.9 + 12.1 min (`generate.sh` again on the same input, 4.2); reference snapshot 4;
  V2 evidence 77.7 (**the replay 65**, generation 1 3.7, the empty-environment builds 7.3, corpus 1.6); BBC rebuild 6,
  `bbc.exe` 4.1, pin 4.1; Python-free seed 7.3; V1 8.8; suite 63.5. Every step ran after the previous one. The
  candidate rebuilds the request six times (build C2, confirm C1 and C2, generation 1, both empty runs).
- **Measured** (EXECUTED, WSL 2): one seed build of the request snapshot 3 min 29 s at 100 % of one core, 3.0 GB peak
  RSS; resolve 50 s, 1.7 GB. The suite (`suite46.mem`) ran at 19.6 GB used with 8-12 GB swap: memory-bound. The host
  (ROG Zephyrus G15, Ryzen 9 5900HS 8C/16T, 39.4 GB, already its maximum) gave WSL the default half.
- **Done on branch `release-speed-0047`:**
  - `evolve.sh replay --from` ends its last line in `from=<blob>`, so the V2 record (which keeps only that line) tells a
    checkpointed replay from a full one; `levels` and the reference evaluator read it unchanged (EXECUTED: B0-B6 1 on
    0046's record with the word added). `run.sh` refuses a `--from` blob that is not the `ledger` of a record validated
    in RELEASES (EXECUTED: 0046's blob accepted, `deadbeef` refused). `CheckpointReplayTests` and the replay test pass.
  - `run.sh` runs both empty-environment builds beside the generations: `run.sh quick` 865 s → 408 s, the record's
    header, generation, empty, context, outcome and repeat lines equal 0046's (EXECUTED).
  - The 9 known failures: 8 were the `/root/work/bin` Windows-JBR java wrappers (`-cp a:b` not converted, CRLF
    output); with Ubuntu's `openjdk-21-jdk-headless` in WSL all 8 pass (the wrappers moved to `/root/work/bin-win`).
    The ninth is stale evidence: the `xax_selfhost_typing` entries of `selfhost_closure_evidence.json` and
    `selfhost_x86_64_evidence.json` predate ledgers 0036 and 0038. Both rerun with `--write` (EXECUTED, native:
    8,414 s and 5.1 GB peak, 1,609 s); every gen1 image still equals the bootstrap's; `test_audit_remediation` passes.
  - `C:\Users\SiN\.wslconfig`: `memory=30GB`, applied by a WSL restart.
  - Full suite `-n 4` on this branch (`573763a`, `XAX_REQUIRE_NATIVE=1`, WSL 2 at 30 GB), EXECUTED: 3,550 s, 1,702
    passed, 0 failed, 338 skipped, 565,018 subtests (0046: 3,810 s, 1,687 passed, 9 failed, 345 skipped). Peak 29.7 GB
    used and 1.7 GB swap (0046: 19.6 GB and 8-12 GB swap); the suite fills what it is given, so less memory per
    test, not more workers, is the next suite saving.
  - Suite memory (`eb73c45`..`a2a0ca5`). Per-test RSS (a scratch pytest plugin, not committed) showed the peak is a few
    heavy tests at once, not workers sharing stores. `test_native_large_image` (2,602 s in the suite, 12.9 GB) now has
    the pinned seed build its program: 682 s, 5.0 GB. The reference compiler's parse caches are dropped after each
    file. The driver-sized xdist group (#253) never took effect under pytest 9 (xdist sets `item._nodeid`, which pytest
    9 no longer reads); made to work, it gave one worker 4,139 s and no lower peak, so it is removed. Full suite `-n 4`
    at `a2a0ca5`, EXECUTED: 3,569 s, 1,702 passed, 0 failed, peak 22.4 GB used, no swap (was 29.7 GB). Next heaviest:
    `test_xax_selfhost_driver::test_every_committed_store` (1,246 s, 7.4 GB): it compiled every store with the Python
    reference before skipping the ones listing the growable operations; now after the skip (`6fb0fc3`): 564 s, 2.4 GB
    alone, the same 29 subtests. The fixed-point tests stay as they are: their Python is the reference resolver's
    independent snapshot. NOT RUN: the full suite after `6fb0fc3`.
- **Not adopted, with the reason:** a cache for tool builds (the evidence and ledger tools build in under a second); a
  unified artifact store, a persistent compiler worker, incremental compilation, segmented genesis audits (no
  measured need yet). Skip-verify is now second; see the next item.
- **C1 reuse: not adopted; `rotate.sh build` overlaps instead.** Taking the last sub-batch's C1 into the release would
  drop the one step that ties the candidate to the pinned seed (nothing committed records that sub-batch build, and a
  fixed point alone does not show where a binary came from). Instead `build` runs `generate.sh` beside the Linux
  generations and cross-builds the Windows seed with generation 1's artifact beside generation 2, kept only when that
  artifact is the fixed point: the same outputs, no claim changed, no ADR needed. EXECUTED: with the 0045 seed swapped
  in, `build --dry` gave both 0046 pins in 571 s (release 0046's `build`: 1,413 s); with the pinned seed, 547 s.
- **Found: loading a large store is quadratic** (MEASURED, WSL 2, seed `20ff5f40…`, the 64,223,100-byte driver: 15,413
  objects, 83,364 references). `verify` 40.3 s, `edit` with an empty selector 41.0 s and a one-function view 38.7 s,
  all 1.6 GB peak, so a view pays a whole verify. Sampling the instruction pointer once a second (gdb attach; the image
  has no symbols): from 2 s to 17 s every sample is in one loop at `0x16e9898`-`0x16ea36c`, then 17-40 s the samples
  spread over many functions (the checks). The loop is, by its disassembly, for each reference (index at `rsp+0x130`,
  count `rsp+0x128`) a scan of the whole object table (index `rsp+0x140`, count `rsp+0xd0`) comparing 32-byte CIDs
  byte by byte with no early exit, storing the match or `0xffffffff` into a table capped at `0x8000000` entries:
  O(references × objects). `resolve` of the request spends 13 of 43 samples there too, so every command that loads the
  driver, the request or a snapshot pays about 16 s of it. Fix: resolve references against the object table sorted
  by CID (`XAX_SPEC.md` §767 and §775: records and the store index are CID-sorted, so a binary search needs no
  sort) instead of a linear scan; the results are the same indexes, so no output changes and no trust model changes. Expected: about 40 % off every
  driver `edit`, view, `verify`, `resolve` and `build` (replay, `generate.sh`, the evidence's six builds, authoring).
  NOT DONE: it is a driver transaction. Located by the 0047 session (2026-11-29, driver root `2566655b`): driver main F595, inlined
  five times; blocks B400-B411 (B403 `j < n && found == n`, B404 the 32 one-byte compares of the reference CID against
  object j's, B408 `j + 1`), and the copies B420/B421, B441/B442, B1316/B1317, B1435/B1436. Fix: a binary search over
  j (the records are CID-sorted), comparing from byte 0. Moved to release 0048; main changes, so BBC needs its own
  batch too.
- **Release 0047 chain** (scratch, WSL): `/root/work/rel47.sh` with `bbcexe47.sh`: every step resumable (a `done.<step>`
  file), timed with its peak RSS, and overlapped: build ∥ evidence (`XAXC` = the sub-batch C1, `--from` 0046's
  LEDGER) ∥ reference snapshot ∥ BBC rebuild; then both confirms ∥ `bbc.exe` and pin ∥ Python-free seed; then V1,
  validate, commits, the suite alone. `/root/work/bbc47.sh <repo> <work>` (the BBC rebuild of 0047's driver
  transactions) is still to be written once they are known. Estimate: about 100-120 min.

## Release 0047 rotated and validated; BBC's stores follow it — 2026-11-30

Supersedes the "Next" list of "Release 0046…" above. Release 0047 holds #244 and #213 (#271, `0047-jvm-export-*`),
the Android shared object (#272, ADR-437), BBC's 256 MiB command budget (#274, #275, issue #265) and the callback
decisions (#276, ADR-438, issues #47 and #267).

- **Rotation:** EXECUTED (WSL 2, unattended, `/root/work/rel47.sh` then `rel47b.sh`, from 20:37 on 2026-11-29 to
  00:44): check, build 19 min, both confirms 29 min, reference snapshot 5 min, V2 evidence 82 min; validated at 22:52
  (`evidence=31b1519d…`, B0-B6 hold). Seeds: Linux `68e232c7…`, Windows `62bad063…` (34,156,032 bytes). Then BBC's
  stores (`bbc.xax` `c8d9fed0…`, `bbc_request.xax` `092b389a…`: six `rebuild.sh` transactions from main's pre-0047
  driver, then `0047-android-shared-3` with its handles remapped by CID), `bbc.exe` `9620f322…` (38,774,784 bytes,
  311 s), Python-free seed 799 s, V1 926 s.
- **Suite** (`-n 4`, `XAX_REQUIRE_NATIVE=1`), EXECUTED: 4,139 s, 1,701 passed, 1 failed, 345 skipped. The failure:
  `release/0047` predates `2c3096e` on `main` (the self-host closure records for the committed typing store); merging
  `main` into the rotation (`ef1380c`) takes it, and `test_audit_remediation` and the files the merge touched pass.
- **Callbacks:** `bbc compile android-arm64-io` with the rotated stores (the same `bbc.exe`), EXECUTED on both phones:
  13 programs × O0/O1, 2,808 calls, 0 mismatches (`callbacks_evidence.json`).
- **BBC pin:** the capacity fixtures and ThreadsHideAds through the new `bbc.exe`, EXECUTED (Windows 11): every result
  equals 0039-0046's except the two 1,048,577-command overflow cases, which now exit 1 (their bracket error) instead
  of 2, as the 256 MiB budget predicts. A fixture at the new edge (268,435,457 commands) is NOT RUN (about two hours of
  `check`). Pinned in BBC's own PR.
- **Next (release 0048):**
  1. The store-load binary search (driver main F595, blocks above in "Release speed audit…"; BBC needs its own batch
     too). Expected about 40 % off every driver `edit`, `verify`, `resolve` and `build`.
  2. #51, then #243 (ADR-435), #268, #266 (32-bit cells; BBC#15 has the design), #269.
  3. The #267 liveness budget in the callback form (`limits` is reserved for it; status 3 today).
  4. BBC's usage message lists the two callback targets.
- **Continuation prompt:** "Continue XAX: read the last
  XAX_HANDOFF.md section. Cut release/0048 from main and do its Next list in order, one driver sub-batch each with
  C1 = C2, the corpus differential and hanoi -O0 on Windows."

## Release 0048 in progress: the store-load search, JNI calls on v5 and the JNI form (#51) — 2026-11-30

Supersedes the "Next" list of "Release 0047 rotated and validated…" above for items 1 and 2's #51. Worked unattended
overnight under the owner's "decide, do not ask" rule; the calls made are listed under **Decisions**.

- **BBC pin 0047:** MrxSiN/BBC#19 (XAX `8b7125d`, `bbc.exe` `9620f322…`). The two old-edge overflow fixtures now
  expect status 2 (their bracket error); BBC's docs give the 256 MiB budget.
- **Item 1, the store-load binary search:** MrxSiN/XAX#279 into `release/0048`, ledger `0048-store-load-binary-search`.
  EXECUTED: C1 = C2; corpus 202 of 202; driver `verify` 43 s to 27 s; hanoi -O0 compile 551 s (0046) to 411 s, its
  output matches. BBC's five entry variants take the same rewrite (one batch per variant, in the rotation's BBC step;
  the batches are generated by scratch tools, see the BBC native README).
- **#51, JNI calls on v5:** MrxSiN/XAX#280 (stacked on #279), ledger `0048-frame-target-op`: the AArch64 frame path
  lowers Android target operations. EXECUTED: C1 = C2, corpus 202 of 202, hanoi -O0 matches; JNIEnv calls on v5 build
  and run on both phones (the 0047 seed declines them).
- **#51, the JNI form (ADR-439, `compiler/integration/bfx/JNI.md`):** `native byte[] run(byte[])` over the standard
  decision. EXECUTED on both phones over four bound decisions.
- **Decisions:**
  - The store search keeps every block and parameter of the five inlined loops and moves the 32-byte compare into a
    helper, so main shrinks (it had about 600 values of room under `VCAP`).
  - The frame-path functions were generated with the frozen generator (`4a5d4b8^`, a scratch checkout) and brought
    to today's idioms by a post-processor; they are proven by regenerating three live functions byte for byte.
  - JNI `byte[]` copies, not direct `ByteBuffer`s: a JNI address cannot become a checked view.
  - The JNIEnv table loads sit in functions of their own and the indirect calls in view-free helpers (ADR-438's rule).
  - #47 is covered for C callers by ADR-438; its issue says what a Java caller still lacks (a JNI front for the
    callback form).
- **Next:**
  1. BBC's JNI target: `bbc compile|bind android-arm64-jni` with the Java class and method. Binding a record into
     `bbc-android-arm64-jni.xax` works natively (retarget the record's root and owner graph, `xaxc edit`, `resolve`),
     but the export symbol names the glue function's old CID (its body ends with the function CID), so `build`
     declines. BBC has to write the new glue graph, glue function, export symbol and module per program, as
     `frame_io` does for the callback module (the glue graph's reference indexes shift with the decision CID's
     sorted position). Scratch: `D:\GitHub\scratch48\jni` (`jhost.py` builds the host, `retarget.py`, `cases.sh`).
  2. Then the rest of the 0048 list: #243 (ADR-435), #268, #266, #269, the #267 liveness budget, the usage message.
  3. The rotation of 0048 (BBC's step applies item 1's five variant batches, then `rebuild.sh` for the others).
- **Continuation prompt:** "Continue XAX release 0048: read the last XAX_HANDOFF.md section and
  D:\GitHub\scratch48\NOTES.md. Land BBC's android-arm64-jni target (Next 1), then the rest of the Next list, one
  driver sub-batch each with C1 = C2, the corpus differential and hanoi -O0 on Windows."

## BBC's JNI target: bind works, compile exits 3 — 2026-11-30

Supersedes item 1 of the "Next" list in "Release 0048 in progress…" above.

- **Done (MrxSiN/XAX#281, stacked on #280):** `bbc bind android-arm64-jni:<symbol>` writes a record that binds into
  `bbc-android-arm64-jni.xax` (now a request store with two modules, like the callback hosts). `frame_jni` re-emits
  the glue graph and function from templates (the reference indexes shift with the decision CID's sorted position),
  the export symbol and the module. EXECUTED: the bound store equals a reference framing's byte for byte; four
  programs x O0/O1 run on the Pixel 8 Pro through `run(byte[])`; the other targets' records are byte-identical. The
  sailfish was not reachable (NOT RUN).
- **Open:** `bbc compile android-arm64-jni:<symbol>` exits 3 ("input, output or native XAX driver failure") at once,
  with the host file beside `bbc.exe`. The host name, parse and framing patches read right; not diagnosed. Next step:
  find where compile fails (for example a diagnostic build that exits with a distinct code at each stage, as the 0047
  session did for `bind`).
- **The batches** (`transactions/jni/`) are rooted at BBC's stores after 0048's driver transactions, so the rotation's
  BBC step applies them last. Their generators are scratch (`D:\GitHub\scratch48\jni`: `fjtpl.py` templates,
  `fjn.py` frame_jni, `pjni.py` bind/compile, `bbcj.sh`); regenerate them if a driver transaction changes BBC's
  bind or compile first.
- **Continuation prompt:** "Continue XAX release 0048: read the last two XAX_HANDOFF.md sections and
  D:\GitHub\scratch48\NOTES.md. Diagnose `bbc compile android-arm64-jni` (exit 3), then the rest of the 0048 Next list
  (#243, #268, #266, #269, the #267 liveness budget, the usage message), one driver sub-batch each with C1 = C2, the
  corpus differential and hanoi -O0 on Windows."

## BBC's JNI target: `compile` works; the usage message lists every target — 2026-11-30

Supersedes the "Open" item of "BBC's JNI target: bind works, compile exits 3" above and the usage-message item of the
0048 list.

- **Why `compile android-arm64-jni:<symbol>` exited 3:** `compile` wrote the record (byte-identical to `bind`'s), then
  its in-process `edit` step got an empty host path and failed before opening any file. That step's argument helper
  (`@L_e726006e` in BBC's production-driver layer, `transactions/production_driver/native/helpers.batch`) does not
  read the command line `compile` builds; it names the host `<dir>bbc-<argv[2]>.xax` itself and takes `argv[2]` only
  below 32 bytes. The name block that the JNI batch had patched inside `compile` feeds the multi-process fallback
  (`CreateProcessW`), which this path never runs. Found with the WinLibs `gdb` on `bbc.exe` (breakpoints on
  `NtCreateFile` and `MultiByteToWideChar`; no symbols needed).
- **Fix (MrxSiN/XAX#281, the two `transactions/jni/` batches regenerated):** `@edit_arg` replaces the helper and
  cuts the target at a `:` in byte 17, so the step opens `bbc-android-arm64-jni.xax`. The usage message names the
  five targets in all three of its copies: `compile`'s usage and usage-error messages (F55), and the layer's
  `@L_790702f4` (`@usage_err`, F542), which `compile` with a bad argument prints.
- **EXECUTED** (Windows 11, `bbc.exe` from the regenerated request batch, built by the 0048 candidate):
  - with the helper replaced: `compile` exits 0 at O0 and O1; four programs x O0/O1 run through `run(byte[])` on the
    Pixel 8 Pro, 8 of 8; the -O1 library and snapshot equal `bind` + `xaxc edit`, `resolve`, `build` byte for byte;
  - the `bbc.exe` from the committed batches (`6e620265…`) against the first JNI batches' `bbc.exe`: `bind` for five
    targets and `compile` for four, four programs x O0/O1, 72 of 72 byte-identical; its eight JNI libraries equal
    the phone-tested ones; `bbc foo`, `compile … -O9` and `bind … -O9` print the new usage.
- **NOT RUN:** the final `bbc.exe`'s libraries on a phone (neither was connected; they equal the tested ones), and
  the original Pixel throughout.
- **Next (release 0048), in order:**
  1. #267's liveness budget in the callback form: `imp_io` threads a loop-entry counter through the decision's
     blocks, resets it at `,`, and faults past `limits`' low half (0 = no budget); folded clear and multiply loops
     count none. A new status and ADR-438's interface text.
  2. #268: 0047's `windows-x86_64-io` DLL (`bfc_io_v1`, Win64, CALLBACKS.md) answers its DLL-with-export ask; say
     so on the issue, and decide whether a COFF object is still wanted.
  3. #266 (32-bit cells, BFX `03`), #243 (ADR-435, a libxposed JVM class carrier), #269 (a 32-bit x86 target, or
     an ADR that it is out of scope).
  4. The rotation of 0048: BBC's step applies item 1 of "Release 0048 in progress…"'s five variant batches, then
     `rebuild.sh` for `0048-frame-target-op`, then `transactions/jni/`.
- **Continuation prompt:** "Continue XAX release 0048: read the last XAX_HANDOFF.md section and
  D:\GitHub\scratch48\NOTES.md. Do its Next list in order, one driver sub-batch each with C1 = C2, the corpus
  differential and hanoi -O0 on Windows."

## Callback decisions get #267's liveness budget (release 0048, item 1) — 2026-11-30

Supersedes item 1 of the "Next" list in "BBC's JNI target: `compile` works…" above.

- **Done (stacked on MrxSiN/XAX#281):** `bfc_io_v1`'s `limits` low half is the budget N (0: none): more than N
  loop-body entries between two reads return the new status 6; a `,` resets the count; folded groups (`[`, then
  only ADD/MUL/CHECK/MOVE, then CLEAR, then `]`, BBC's -O1 multiply form; a clear loop is CLEAR alone) count none;
  status 3 is unchanged. Only `imp_io` changes (BBC batches `transactions/callbacks/0048-bfx-liveness-*`: `@fold`,
  `@imp_io2`, replace F244), so every other target's record is byte-identical. ADR-438's 0048 amendment,
  CALLBACKS.md and `callbacks_evidence.json` (entries dated 2026-11-30) say how.
- **How:** the callback form's unused second block parameter (the old input position) carries the count; the
  pre-pass gives each `[` a check block after its test block, both bracket tests enter it, and block 3 returns
  3 + 3 x its second parameter (B0 passes 0, a check block 1), so B0, its constants and the reference indexes keep
  their values. G29's own definition (its `docs/AOT.md`, "the budget unit") counts the same way.
- **EXECUTED** (Windows 11, candidate `c51/xaxc51.exe`): both batches apply and verify; the importer's stores equal an
  independent transform for 43 of 44 program/level pairs (hanoi -O0 is beyond the Python transform, as in 0047);
  `bbc compile windows-x86_64-io` DLLs: 43 builds, 2,440 calls with budgets 0 to 100,000, 0 mismatches against a
  BFX-level reference (549 expected status 6); the 72-case regression: the 40 non-callback cases byte-identical, the
  32 callback cases differ as intended.
- **NOT RUN:** the phones (neither answered adb). hanoi -O0 declines as a callback DLL with the previous `bbc.exe`
  too (exit 5; now in CALLBACKS.md's limits).
- **Scratch:** `D:\GitHub\scratch48\lb` (`budget.py` the transform, `ed.py` the view edits, `fold.def`, `bfxref.py`,
  `tbx.py`, `wcomp.sh`, `pdf.py` + `h4` for the phones, `reg4.sh`; `bx4/bbc.exe` is the budget build).
- **Next (release 0048), in order:**
  1. The phones, when they answer: `python pdf.py <names>` in `lb` (Android `bbc compile android-arm64-io`).
  2. #268: 0047's `windows-x86_64-io` DLL answers it; document the host ABI in CALLBACKS.md and COMPILE.md (no plain
     form, no COFF object); ask the owner before posting on the issue.
  3. #266 (BFX 03, int32 cells), #243 (ADR-435 JVM class carrier), #269 (32-bit x86 DLL or a deferring ADR).
  4. The 0048 rotation; BBC's step ends with `transactions/jni/` and then these liveness batches.
- **Continuation prompt:** "Continue XAX release 0048: read the last XAX_HANDOFF.md section and
  D:\GitHub\scratch48\NOTES.md, then do its Next list in order, one sub-batch per branch and PR."

## #268 answered by the callback DLL; its host ABI is written down (release 0048, item 2) — 2026-11-30

Supersedes item 2 of the "Next" list in "Callback decisions get #267's liveness budget…" above.

- **Done (stacked on MrxSiN/XAX#282):** no new code. 0047's `bbc compile windows-x86_64-io` DLL is the linkable
  output #268 asks for: exports `bfc_io_v1` and `bfc_io_abi_v1`, no imports, no entry point, no data. CALLBACKS.md
  ("Linking it into a Windows host") gives the ABI: Win64 registers, loading (import library from a `.def`, or
  `LoadLibraryW`), tape ownership and lazy commit, threads, and that `io` must not unwind across the decision (no
  `.pdata`). COMPILE.md has a dated pointer. Decided: no plain-form DLL (the callback form covers it) and no COFF
  object (both of BBC#15's x64 binaries load a DLL; a COFF writer would be a new driver artifact with no consumer).
- **EXECUTED** (Windows 11, WinLibs gcc host): import-library linking and `LoadLibraryW` agree; a reserve-only tape
  committed from a vectored exception handler works; two threads with separate tapes; the DLL loads away from its
  preferred base.
- **Not done:** no comment on #268 and the issue stays open, as the owner asked (draft: "0047's
  `windows-x86_64-io` DLL is the answer; ABI in CALLBACKS.md; no COFF object; 32-bit is #269").
- **Next (release 0048), in order:** #266 (BFX 03, int32 cells), #243 (ADR-435 JVM class carrier), #269 (32-bit x86
  DLL or a deferring ADR), then the rotation. The phones for item 1 when they answer (`lb/pdf.py`).
- **Continuation prompt:** "Continue XAX release 0048: read the last XAX_HANDOFF.md section and
  D:\GitHub\scratch48\NOTES.md, then do its Next list in order, one sub-batch per branch and PR."

## Release 0048 narrowed: #266, #243 and #269 move to 0049 — 2026-11-30

Supersedes the "Next" list of "#268 answered by the callback DLL…" above. The owner asked to release 0048 now.

- **In 0048:** the store-load search (MrxSiN/XAX#279), JNI calls on v5 and the JNI form (#280, ADR-439), BBC's
  `android-arm64-jni` target (#281), the #267 liveness budget (#282), #268's DLL ABI (#283).
- **Moved to 0049:** #266 (BFX 03, int32 cells), #243 (ADR-435 JVM class carrier), #269 (32-bit x86).
  #266 is half done in scratch (`D:\GitHub\scratch48\NOTES.md`, last section): format 03 in the decoder,
  compile_bfx and both importers works (72 of 72 byte-profile cases identical); the int32 importer edit does not
  verify yet; the `--cells int32` CLI is designed, not written.
- **Next (0048):**
  1. Merge the stack in order: #279, #280, #281, #282, #283 (each into its base, then `release/0048`).
  2. The rotation (compiler/AGENTS.md "Seeds, releases and bootstrap levels", `/root/work/rel47.sh` pattern). BBC's
     step: the five store-search variant batches, `rebuild.sh` with `0048-frame-target-op`, then
     `transactions/jni/`, then `transactions/callbacks/0048-bfx-liveness-*`. Then `bbc.exe`, the Python-free seed,
     V1, validate, `status.sh write`, the full suite with `XAX_REQUIRE_NATIVE=1 -n 4`, the `release/0048` -> `main`
     PR and BBC's pin PR.
  3. After the release merges: close #51 and #47 (owner's call), and run `lb/pdf.py` on the phones (#267 Android).

## Release 0048 rotated and validated; BBC follows it — 2026-11-30

Supersedes the "Next" list of "Release 0048 narrowed…" above.

- **Rotation (EXECUTED, WSL 2, `/root/work/chain48.sh`, 2 h 22 min):** `rotate.sh build 0048` from the candidate C1
  (C1 = C2) gave Linux `1eb0eb59…` (34,171,855 bytes) and Windows `9f04325a…` (34,226,688); `confirm` passed on both
  targets; the evidence run replayed 268 of 268 ledger transactions; `validated 0048 evidence=55ffb5e4…`, B0-B6 hold;
  `status.sh write` updated the status blocks.
- **BBC (EXECUTED):** `bbc.xax` `6ab6277a…` and `bbc_request.xax` `3afc86df…` (the five store-search variant batches,
  `rebuild.sh` with `0048-frame-target-op`, `transactions/jni/`, `transactions/callbacks/0048-bfx-liveness-*`; both
  verify). The 0048 Windows seed builds `bbc.exe` `09ec9040…` (38,917,632 bytes, 220 s), byte-identical to the one the
  #267 evidence used. BBC's pin fixtures: the same as 0047 (only the two old-edge overflow cases changed, in 0047);
  ThreadsHideAds' six programs match at O0 and O1.
- **V1 records** regenerated with `XAX_REQUIRE_NATIVE=1` (python-free seed 372 s, full self-host 483 s).
- **Full suite (EXECUTED):** `XAX_REQUIRE_NATIVE=1 pytest -n 4`: 1,702 passed, 347 skipped, 0 failed (42 min 50 s).
- **NOT RUN:** the native BBC check on the phones (neither answered adb), the #267 Android runs (`lb/pdf.py`).
- **Next:**
  1. Merge `release/0048` into `main`; BBC's 0048 pin PR follows (stacked on MrxSiN/BBC#19).
  2. Close #51 (done) and decide #47 (C callers since 0047, Java callers through the JNI form; a JNI front for the
     callback form is not built).
  3. Release 0049: #266 (BFX 03 and int32 cells; half done, `D:\GitHub\scratch48\NOTES.md`), #243, #269, and the phone
     runs for #267.
- **Continuation prompt:** "Start XAX release 0049: read AGENTS.md, compiler/AGENTS.md, the last XAX_HANDOFF.md section
  and the last section of D:\GitHub\scratch48\NOTES.md. Cut release/0049 from main, then finish #266 (the int32 importer
  edit in scratch48/lb/ei32.py does not verify yet; then the --cells int32 CLI and BBC's fixtures PR), then #243 and #269."

## #266 int32 cells and BFX `03` (release 0049, item 1); #267 on the phone — 2026-12-02

Supersedes item 3 of the "Next" list in "Release 0048 rotated and validated…" above.

- **Done (PR into `release/0049`):** six BBC-store batches in `compiler/integration/bfx/transactions/int32/` (format
  `03`, the int32 importer, `--cells int32`), [INT32.md](compiler/integration/bfx/INT32.md), ADR-440,
  `int32_evidence.json`. No driver transaction. `bbc.exe` from the result: `448f9984…`.
- **Found:** the scratch int32 edit failed `verify` because `ei32.py`'s dispatch blocks used the record token twice;
  the imp03 "profile 01 → status 7" gate had to come out of the standard importer; the record writer's own read of
  the level word always gave `00` (first taken for a miscompile; the writer zeroes that buffer's first 10 bytes before its
  header block, INT32.md), so `compile_bfx` writes the byte.
- **EXECUTED:** both stores verify after each batch; 72 of 72 cases byte-identical to 0048's `bbc.exe` without the
  flag; int32 known-answer runs 32 of 32 on Windows and 32 of 32 on the Pixel 8 Pro; the k corpus with
  `--cells int32` against an int32 reference, 192 runs, 0 mismatches. #267: `lb/pdf.py` on the Pixel 8 Pro, 2,388
  calls, 0 mismatches (`callbacks_evidence.json`).
- **NOT RUN:** the sailfish (no adb); JNI with `--cells int32` on a phone.
- **Decided:** int32 records are unfolded (`-O1` = `-O0`); the callback importer declines profile `01` (status 7)
  until new statuses are chosen; `hanoi` int32 is declined by the native backend (exit 5).
- **Next (release 0049), in order:**
  1. BBC's fixtures PR: BBC must emit id `03` (profile `00`) before it pins 0049, since XAX now rejects `02`
     (`compiler.bf`, `fold.bf`, `tests/bfx` fixtures; BBC docs/26 "Where each piece lives").
  2. (Done 2026-12-02, same PR: not a miscompile, see INT32.md; no issue opened.)
  3. #243 (ADR-435 JVM class carrier), then #269 (32-bit x86 DLL or a deferring ADR).
  4. The 0049 rotation (the int32 batches go after any driver rebuild; regenerate them if the driver changes), the
     release PR and BBC's pin PR. BBC#20 (the 0048 pin) merged into `xax-pin-0047`, not BBC's `main`: the 0049 pin
     PR has to carry 0048's pin too.
- **Continuation prompt:** "Continue XAX release 0049: read the last XAX_HANDOFF.md section and
  D:\GitHub\scratch48\NOTES.md, then do its Next list in order, one sub-batch per branch and PR."

## #269 deferred by ADR-441; BBC's `03` fixtures PR (release 0049, item 3 and item 1's BBC part) — 2026-12-02

Supersedes items 1 and 3 of the "Next" list in "#266 int32 cells and BFX `03`…" above.

- **Done:** ADR-441, no 32-bit x86 target for now (XAX has no IA-32 encoder; a target is a backend project).
  CALLBACKS.md points at it. #269 stays open, with no comment yet (owner's call). Draft comment: "Deferred by
  ADR-441: a 32-bit target is a new backend (IA-32 encoder, PE32 writer, 32-bit offsets); BBC#15's 64-bit hosts use
  `windows-x86_64-io`."
- **BBC:** draft MrxSiN/BBC#21 (`bfx-03`): `compiler.bf` emits `03 00`; 12 `tests/bfx` and 2 `tests/compile`
  fixtures follow; the contract describes `03`. EXECUTED: the seed under an independent interpreter, 12/12 before and
  after. It merges with BBC's 0049 pin, not before.
- **Order changed:** #269 went before #243 because its answer is a decision, not code.
- **Next (release 0049), in order:**
  1. #243 (ADR-435 JVM class carrier for the libxposed module, run under Vector on the Pixel 8 Pro).
  2. The 0049 rotation, the release PR, then BBC's pin PR stacked with BBC#21 (it must carry 0048's pin too: BBC#20
     merged into `xax-pin-0047`, not BBC's `main`).

## Release 0049 scope: every driver-dependent fix in one rotation — 2026-12-02

Supersedes the "Next" list of "#269 deferred by ADR-441…" above. The owner's scope for 0049, relayed by a side session:
all driver-dependent fixes go into this one rotation, including `hanoi` with `--cells int32`.

- **Next (release 0049), in order, each a driver sub-batch with C1 = C2, the corpus differential and hanoi -O0 on
  Windows:**
  1. #243 (ADR-435 JVM class carrier for the libxposed module, run under Vector on the Pixel 8 Pro).
  2. Raise the native backend's size limit so that `hanoi`'s int32 decision (8.0 MB, `bbc compile … --cells int32`
     exit 5) builds; the same kind of limit as OI-54.
  3. Rebuild BBC's stores from the driver, generate the `transactions/int32/` batches again on the rebuilt roots and
     apply them, then the rotation, the release PR, and BBC's pin PR together with BBC#21 (it also carries 0048's pin).
- **Not needed:** the record writer was never miscompiled (INT32.md).
- **Already fixed, still open on GitHub (closing is the owner's call):** #213, #244, #265 (0047), #267, #268 (0048).
  #269 is decided by ADR-441.

## #243 started: driver map and the ADR-435 amendment (release 0049, item 1) — 2026-12-02

- **Done:** ADR-435 amendment (implementation plan): trampolines `xaxSuper$<name>` for super calls instead of a
  `jvm-invokespecial` ABI; a `classes` key in the v3 module record instead of a separate carrier; per-method JVM runs
  like ADR-411's lifecycle entries; the class written by the `Module` writer's DEX bridge path; `service` through the
  managed profile's component writer.
- **Map (driver `xax_compiler_driver_general.xax` at release 0048, views in `D:\GitHub\scratch49\drv\`, made by
  `scratch49/vall.py` in 7 min):** `F374` the libxposed JVM v3 lowering (33,961 lines; `LIBXPOSED-JVM-ENTRIES`),
  `F578` the v1/v2 lowering it calls (entry check), `F496` = 0037-lifecycle-c's `@j3` (writes the `Module` class),
  `F76` = its `@lcm` (the extra lifecycle methods), `F812` calls `F496`, `F844` the JVM program's entry (22,921 lines).
  Driver text is not in constants: the Android program's texts are `compiler/src/xax_selfhost_android.py`'s
  `CONSTANTS` (handles at `G_K = CO_AT + 64`, `K_INDEX`). Precedent for every step: ledger 0037-lifecycle-a/b/c
  (one batch on `xax_android.xax` and the same on the driver).
- **Next:** the record key and its texts; the per-method JVM runs; the class writer; the manifest service; each a
  pair of transactions with C1 = C2; then the v3 module on the Pixel 8 Pro under Vector (memory: persistent logs in
  `/data/adb/lspd/log/`). Then the hanoi int32 size limit and the rotation (section "Release 0049 scope…" above).

## #243 implemented: JVM class carrier (release 0049, item 1) — 2026-12-02

- **Done:** ADR-435 amendment 2 (`XAX_DECISIONS.md`): the v3 record key `classes`, phase J2c (one JVM run per class
  method, class records to the code DEX writer), the J4 services word. Two transaction pairs, each the same change on
  `xax_android.xax` and the driver: `0049-jvm-class-a[-android]` (J2c, its wrapper around J2b, the phase sequencer)
  and `0049-jvm-class-b[-android]` (services in J4). Generator and batch scripts are scratch
  (`D:\GitHub\scratch49\`, `NOTES.md`).
- **Evidence:**
  - Ledger applies and verifies: EXECUTED, exit 0 for all four.
  - Windows C1 = C2: EXECUTED, `xaxc.exe` sha256 `93c2681c53b99ff253f0032b95d3a0bf7091ba99c345370507d220252be4aeaf`
    both times.
  - Linux C1 = C2 (WSL): EXECUTED, C1 473 s, C2 404 s, same `xaxc` (`183055e536e13236…`). Corpus differential
    against the release 0048 seed: EXECUTED, 202 of 202 the same, 1063 s.
  - Slice: EXECUTED. A v3 module with `classes` (a `View` subclass overriding `onDraw(Landroid/graphics/Canvas;)V`
    with an `int` field and a super call, and a `Service`) builds with C1; `dexdump` shows the classes, `<init>`,
    forwarders to `xax/P<16 hex>.entry` and `xaxSuper$onDraw` (invoke-super); the manifest has the `<service>`.
  - Device, Pixel 8 Pro: EXECUTED. `am start-service` runs the service, which draws twice through the subclass and
    logs `XAXDEMO : 2`; under Vector (scope Calculator) the persistent module log shows `onModuleLoaded` and
    `onPackageReady` ran.
  - hanoi -O0 on Windows: NOT RUN. The batches change only the Android program's phases; BBC's `bbc.exe` embeds its
    own driver copy, which takes these batches at rotation (release 0048 evidence stands).
- **Limits:** ADR-435 "Limits (amendment 2)".
- **Next:** the hanoi int32 size limit, then the rotation (section "Release 0049 scope…"), which must carry the four
  `0049-jvm-class` batches into BBC's driver copy.

## hanoi int32 builds (release 0049, item 2) — 2026-12-03

- **Done:** ADR-442. Eleven driver-only transactions (`0049-int32-front-end-{a,b,c}`, `0049-int32-labels-{1..4}`,
  `0049-int32-branches-ranges-{1..4}`): the semantic marshal's node stream and facts and the CFG program's input move to
  [2^28, 2^28 + 36M) with room for hanoi's int32 decision, and the x86-64 emitter's label, branch and range tables go
  from 2^16 to 2^17 entries. The batches and the debug drivers that located each limit are scratch
  (`D:\GitHub\scratch49\h32\`, `NOTES.md`); the debug drivers were never applied to a committed store.
- **Evidence:**
  - Ledger applies and verifies: EXECUTED, exit 0 for all eleven; `evolve.sh check` passes.
  - Windows C1 = C2: EXECUTED, `xaxc.exe` sha256 `62634d8127dfa27ee2cb5fa144a87e62b1ee8a6545665eb6eec1de5f2109e515`
    both times.
  - Linux C1 = C2 (WSL): EXECUTED, C1 214 s, C2 213 s, same `xaxc` (`f1dcbece72ab0b65…`). Corpus differential against
    the release 0048 seed: EXECUTED, 202 of 202 the same, 546 s.
  - hanoi -O0, int32 cells, Windows x86-64: EXECUTED. The decision from 0049's int32 `bbc bind` (seed `xaxc edit` of
    BBC's 0048 Windows store) builds with the Linux candidate (256 s, 1,418,752 bytes) and runs on Windows 11: exit 0,
    output equal to `expected.out` (19,090 bytes). Before: `resolve` exit 2, then `build` exit 2.
  - hanoi -O0, byte cells, Windows x86-64: EXECUTED. Built with the Linux candidate (413 s): byte-identical to release
    0048's `hanoiO0.exe` (984,064 bytes); output equal to `expected.out`.
  - The same two builds with the Windows candidate (C2) on Windows 11: EXECUTED, int32 229 s and byte 261 s, each
    executable byte-identical to the Linux-built one, both outputs equal to `expected.out`.
- **Limits:** ADR-442 "Limits". `bbc compile … --cells int32` still exits 5 until the rotation puts these batches
  into BBC's driver copy.
- **Next:** item 3 of "Release 0049 scope…": rebuild BBC's stores from the driver (with the `0049-jvm-class` and
  `0049-int32` batches), regenerate and apply the `transactions/int32/` batches, then the rotation, the release PR, and
  BBC's pin PR together with BBC#21.

## Release 0049 rotated: BBC rebuild, a verify fix and the second rotation (item 3) — 2026-12-03

- **Done:**
  - **BBC** (#290): both stores were rebuilt from the 0049 driver, with BBC's nine-batch form of `0049-int32-front-end-b`
    and `-c` (the 30 MB plain batch exceeds the 16 MiB batch limit, so the release 0044 stub method was used).
    The three `transactions/int32/` batches were regenerated on the new roots by renaming handles by CID.
  - **First rotation** (#291): validated, but the suite failed 2 tests in `test_xax_selfhost_verify_exact`. The 0049
    driver declined invalid stores (status 2) that 0048 rejected with the exact diagnostic: 148 cases in `test_uses`,
    1 in `test_object_sites`. #291 is marked superseded.
  - **Fix** (#292, ADR-442 amendment, ledger `0049-int32-cfg-result`): main read the CFG program's result at 8M + 67
    words, but `front-end-a` had moved the program's bound to 16M. Bisected by building the driver after each 0049
    transaction: `front-end-b` is the first that declines. BBC's stores get the same two-constant edit in their five
    entry variants.
  - **Second rotation** (#294, branch `rotation-0049-2`): seeds Linux `30211b9d…`, Windows `d3f14cb3…`; evidence
    `467bd848…`; B0–B6 hold.
  - **BBC pin** (BBC#22, cut from BBC#21 so the two land together): `bbc.exe` `9f1a4508…`. The six ThreadsHideAds
    programs' expected record hashes move to BFX 03.
  - **OI-63** (#293, docs only, on main): closed by measurement; the sorted CID index stays the only lookup structure.
- **Evidence:**
  - Both BBC stores pass `xaxc verify`: EXECUTED, before and after the fix.
  - The fix: EXECUTED. A driver built from the fixed store passes `test_uses` and `test_object_sites`. The ledger
    applies, and `evolve.sh check` passes.
  - hanoi -O0 on Windows 11 with the fixed `bbc.exe`: EXECUTED. Both `--cells int32` and byte cells build, each
    executable byte-identical to item 2's, both outputs equal to `expected.out`.
  - Second rotation on WSL 2: EXECUTED. Build, confirm on both targets, refsnap, evidence, validate. `bbc.exe` from the
    committed request with the new seed is the same hash as the Windows-built check.
  - V1 records: EXECUTED, `XAX_REQUIRE_NATIVE=1`, full_selfhost 534 s.
  - Full suite (`-n 4`): EXECUTED, 1,702 passed, 0 failed, 363 skipped.
  - BBC pin fixtures: EXECUTED. The capacity fixtures exit as in 0048, and both `tests/compile` O1 records equal BBC#21's
    BFX 03 fixtures. ThreadsHideAds' twelve records have the 0048 bodies with the profile byte added.
  - Phones: NOT RUN; neither answered adb.
- **Decisions:**
  - The rotation is cut from the top of the unmerged stack (#286 → #292), not from `release/0049`, so every driver fix
    rotates once.
  - The fix goes in its own PR, because a PR commits the driver store once.
  - BBC#22 pins the rotation head `0f25771`. The release PR into main cannot be opened yet: `release/0049` equals main
    until the stack merges into it, and GitHub refuses a PR with no commits.
- **Open issues** (the owner asked for the remaining GitHub issues and OIs in this release):
  - GitHub #243, #266 and #269 are covered by #288, #286 and #287.
  - OI-63 is closed (#293).
  - The other OPEN records need what this release cannot supply:
    - owner acceptance of a proposed ADR: OI-14 (ADR-421), OI-20 (ADR-422);
    - hardware: OI-17 (a second microarchitecture), OI-34 (an RTX 3060 timing), OI-44 (a second emulated ISA row on
      hardware), OI-47 (phone runs), OI-48 (Windows DX12 acceptance tests);
    - measurement campaigns: OI-04, OI-16, OI-64 (XAX-MCP#8), OI-65;
    - multi-day driver work, each needing its own rotation: OI-38, OI-40, OI-51 (the 16 MiB batch limit), OI-52 R3/R4,
      OI-54 (per-function capacity, AArch64 liveness), OI-58, OI-33;
    - OI-39 is a watch item: its decision stands until another target cannot select shifts.
- **Next:**
  1. The owner merges the stack in order: #286 → #287 → #288 → #289 → #290 → #292 → #294, into `release/0049`. #291
     can be closed.
  2. Open the release PR `release/0049` → main.
  3. Merge BBC#21 and BBC#22 together, then move BBC's pin commit to the release merge commit. The tree is the same.
  4. Release 0050: the first driver item from the open-issues list (OI-54 step 3 or OI-51 is the smallest).

## Release 0050 scope: BBC speed and R4 attempts on four rows — 2026-12-03

Supersedes the "Next" list of "Release 0049 rotated…" above. The owner asked to bundle BBC's speed work and an R4
attempt for Windows, browsers, GPU and WebAssembly into one release before it starts. R4 is not promised: each row's
workload is declared in XAX_BENCHMARKS.md before its cited run, and a negative verdict is recorded as evidence
(XAX_SPEC.md §21.2, ADR-207).

- **Measured first (Windows 11, best of 7, outputs correct; scratch scripts, not committed):** BBC's mandelbrot
  takes 949 ms with `bbc.exe` 0049. Its O1 record translated to C runs in 596 ms under gcc 16.2 `-O2`, 396 ms
  without the 221 multiply-loop guards, and Awib's C in 391 ms. The guards are a BFX question (#296); the rest is
  x86-64 code generation (#297).
- **Next (release 0050), in order; each driver item is a sub-batch with C1 = C2, the corpus differential and BBC's
  check:**
  1. #297: x86-64 peepholes (multiply by 1, `x - x`, the reload after a store). Measure BBC and `chains` before
     and after.
  2. #298: Windows R4. OI-58 (a) a deeper prefetch and (b) the rotated walk, then the declared run against gcc and
     rustc over several placements.
  3. #296: BFX opcode `05` in the decoder and importer, with BBC's `fold.bf` change and fixtures (BBC#24 holds the
     design).
  4. #299: the wasm lowering's missing operations, memory and data section, then jsonmin on WASI against wasi-sdk
     and Rust under Node.
  5. #300: the same kernel in Chrome against Emscripten and Rust.
  6. #301: structured SPIR-V lowering, GPU timestamps in the Vulkan host, then the fingerprint kernel against
     glslang and DXC on the RTX 3060.
  7. Rotation, the release PR, and BBC's pin together with the `fold.bf` change.
- **Needs the owner before steps 4 to 6:** downloading the competitor toolchains. None is on this host: wasi-sdk,
  Rust targets `wasm32-wasip1` and `wasm32-unknown-unknown` with `wasm-bindgen-cli`, Emscripten, and the Vulkan SDK
  (glslang, DXC).
- **Expectations:** Windows has a measured path to a lead (OI-58's diagnostic: 0.87x to 0.90x gcc with (a) and (b)).
  For wasm, browser and GPU the final code is made by V8 or the GPU driver for every arm, so a lead needs a real
  difference in the module, and the first run may well be negative.

## Release 0050 rotated: OI-66, OI-67 and the multiply-by-1 peephole — 2026-12-04

- **Done:**
  - **#297, item 1** (#303, ledger `0050-shl-zero`): `mul.wrap(x, 1)` emits no `shl r, 0` on x86-64, in the driver
    and the reference. #308 (ledger `0050-shl-zero-x86-64`) gives the general backend store the same edit, as the
    x86-64 batches of ledgers 0034 and 0038 did. Without #308 the first rotation's suite failed two S12d general-view
    tests.
  - **OI-66** (#305, ledgers `0050-oi66-indirect-proof` and `-typing`): `call.indirect` checks its pointer arguments for
    stack owners and views, as `call.foreign` does.
  - **OI-67** (#306, ledgers `0050-oi67-provenance` and `-typing`): pointer provenance kinds RAW, MERGED and STALE.
    Foreign and indirect calls reject a pointer to ended storage that the verifier no longer tracks. The rules and the
    residuals are in the OI-67 Resolution in `XAX_OPEN_ISSUES.md`.
  - **BBC** (#307): `rebuild.sh` with the three driver transactions, on `bbc.xax` and its request.
  - **Rotation** (branch `rotation-0050`, cut from #308): seeds Linux `03047f3a…`, Windows `fbdbff42…`; evidence
    `47c5b6e0…`; B0–B6 hold. The first rotation (cut from #307) was dropped: a ledger line after its record would have
    set the state back to development.
  - **Closure records**: `selfhost_closure_evidence.json` and `selfhost_x86_64_evidence.json` regenerated for the 0050
    typing store. Every gen1 image still equals the bootstrap's.
- **Evidence:**
  - OI-66 and OI-67 PoCs (8 cases, kept outside the repository): EXECUTED. The Windows candidate and the Linux native
    reference both reject all of them; `android_bfx` still verifies. Over 241 stores the verdicts and reports equal the
    OI-66 candidate's.
  - Windows 11 tests for #306: EXECUTED. 65 passed, 20 skipped; `test_store_regeneration` 65 passed, 257 skipped.
  - General-view tests with #308, `XAX_REQUIRE_NATIVE=1`: EXECUTED, 17 passed.
  - Rotation on WSL 2: EXECUTED. Build, confirm on both targets, refsnap, evidence (replayed 290 of 290), validate.
  - `bbc.exe` `d20259aa…` from the released seed: EXECUTED. BBC's pin fixtures: the six ThreadsHideAds programs match at
    O0 and O1; the capacity overflow cases exit 1, as in 0049.
  - V1 records: EXECUTED, full_selfhost 564 s.
  - Full suite (`-n 4`): EXECUTED, 1,701 passed, 1 failed, 369 skipped. The failure was
    `test_every_b1_entry_is_bound_to_the_committed_store` (the closure records); after they were regenerated it passes
    (7 passed in `test_audit_remediation.py`).
  - #296 and the four R4 rows: NOT RUN (moved to 0051).
- **Decisions** (taken autonomously overnight; the owner asked for decisions to be recorded here):
  - OI-66 and OI-67 went in first, as the owner asked through the peer session.
  - #296 (BFX opcode 05) moves to 0051. The std importer emits every node as encoded words; a 05 handler is about 200
    hand-written emitter calls plus the decoder, the io importer and BBC's fold. BBC's `fold.bf` change is on BBC branch
    `gmul-fold`, not pushed.
  - #298, #299, #300 and #301 move to 0051. Each is several days of new backend work and none was started.
  - #297 items 2 and 3 (`x - x` as 0, no reload after a store) move to 0051.
  - The rotation was redone after the general-store fix rather than adding a ledger line after the release.
- **Next:**
  1. Release 0051: #296, #297 items 2 and 3, then #298–#301 in the order of the 0050 scope.
  2. Rejection fixtures for OI-66 and OI-67, now that the seed rejects them.

## OI-66 and OI-67 closed; native images on Windows; OI-68 found — 2026-12-04

- **Done:**
  - **OI-66, OI-67 closed:** rejection fixtures `e021`–`e025` in `compiler/tests/fixtures/declared_rejections/`, and
    `MemorySafetyFixtureTests` (reference and pinned seed reject each with its rule). Records closed in
    `XAX_OPEN_ISSUES.md`.
  - **ADR-445:** the XAX-hosted helper images now run on Windows x86-64 hosts (`xax_native`: VirtualAlloc code memory,
    a 64 MiB worker stack, a reserved arena committed on first touch by a vectored handler, a Win64 argument prologue).
    The reference's Python fact passes no longer run on Windows by default, so it rejects the OI-67 cases there too.
  - **Step-5 rerun of the informal memory-safety proof** (programs kept outside the repository):
    - Stack-owner entry through `call.indirect`: a hole, recorded as **OI-68** (no pointer bounds check).
    - Growable views (Linux x86-64): hold.
    - Atomics: hold (seven modes; six refused).
    - Checked access on Windows PE, AArch64, RISC-V views, JVM and Wasm: hold.
- **Evidence:**
  - Both pinned seeds reject the five fixtures and the OI-67 loop case (`verify` exit 1); the controls stay rejected:
    EXECUTED.
  - Windows 11 suite (`-n 4`) with native images: EXECUTED, 1,235 passed, 787 skipped. The failures were in
    `test_native_startup` (fixed) and `test_verified_component_store`'s reverify test, which fails on Windows without
    this change too.
  - The indirect-call, C-interop, JNI, facts and typing tests: EXECUTED, 65 passed and 20 skipped on Windows (as before);
    on WSL 2 with `XAX_REQUIRE_NATIVE=1`, plus `test_native_startup` and `test_verified_component_store`, 102 passed.
  - OI-68 runs: EXECUTED on WSL 2 (native build, exit 7), a Windows PE on this host (exit 7) and `qemu-aarch64` (exit 7,
    not a device run).
  - AArch64 checked access on a phone: NOT RUN, no device attached.
- **Decisions:** the Windows native host is in place of a Python fact-pass fix, because the language rule forbids
  extending the Python passes and the native typing engine is the authority (ADR-445).
- **Next:**
  1. OI-68 on release 0051: the proposed fix in its record, as a driver transaction and in the reference.
  2. Release 0051 as planned in the previous section.

## Release 0052 rotated: OI-69, #297 items 2 and 3, native OI-69 rules — 2026-12-05

- **Done:**
  - **OI-69** (#319, #320): every address of an XAX function is typed by its call interface; `call.indirect`
    checks the callee's interface against the contract. Fixtures and tests that took generic addresses were rewritten.
  - **#297 items 2 and 3** (#321 `0052-sub-zero`, #322 `0052-store-forwarding`): `x - x` and `x ^ x` in one register
    emit `xor r32, r32`; a checked load of what the store before it wrote is a register copy. Driver and general
    x86-64 store. With item 1 (0050) the issue's three items are done.
  - **OI-69 native rules** (#323, ledger `0052-oi69-native-rules`, ADR-444): the driver rejects where it declined, with
    `GRAPH-FUNCTION-ADDRESS-TYPE`, `GRAPH-FUNCTION-ADDRESS-INTERFACE` and `INDIRECT-CALL-TARGET-INTERFACE`;
    declared-rejection fixtures `d017`–`d020`.
  - **BBC** (#324): `bbc.xax` and its request rebuilt through the five driver transactions.
  - **Evidence corpus** (#325): cases 109, 110 (d002, d003, rewritten by #319) and 144 (the Windows PE hosted
    executable, whose frozen input used a generic function address) follow OI-69. The first evidence run failed B1
    and B3 on exactly these three cases.
  - XAX-MCP #12 (server pinned to release 0049) merged; its CI passed.
  - **Rotation** (branch `rotation-0052`, cut from #325): seeds Linux `25688114…`, Windows `bc5c35ea…`; evidence
    `840e4cc5…`; B0–B6 hold. V1 and closure records regenerated.
- **Evidence:**
  - Windows 11 candidate with the native rules: EXECUTED. All 40 declared-rejection fixtures give the reference's exact
    record; the candidate before ADR-444 declines `d017`–`d020`.
  - Linux self-build of #323: EXECUTED. C2 = C3 `25688114…`, `evolve.sh check` passes, 141 related tests pass.
  - Rotation on WSL 2: EXECUTED. Build, confirm on both targets, refsnap, evidence (replayed 302 of 302), validate.
  - `bbc.exe` `752a7bc0…` (39,224,832 bytes) from the released Windows seed: EXECUTED. BBC's pin fixtures give results
    equal to 0051's (the two capacity overflow cases exit 1, as since 0049).
  - V1 records: EXECUTED, full_selfhost 485 s. Closure records: EXECUTED, 7,647 s.
  - Full suite (`-n 4`, `XAX_REQUIRE_NATIVE=1`): EXECUTED, 1,698 passed, 4 failed, 381 skipped. One failure was the
    checkpoint replay test's stale count (`xax_jvm_general.xax` has eight transactions since #319); fixed on this
    branch and passing. The other three are BLOCKED, see Decisions.
  - OI-58 placement sweep: MEASURED with a scratch harness (diagnostic, recorded in OI-58).
- **Decisions** (taken autonomously; the owner asked for them to be recorded here):
  - The OI-69 native rules went into 0052 rather than 0053, so the release closes OI-69 instead of leaving the driver
    declining.
  - The corpus fix (#325) went in as its own PR before the evidence rerun; the three rotation commits made before it
    were rebased onto it, since the seeds do not depend on the corpus. The candidate and confirm records are unchanged.
  - Three Android evidence tests fail: #319 (f644de3) rebuilt `android_libxposed_native_fixture.apk` for OI-69, and
    `android_official_tools_evidence.json`, `android_art_verify_evidence.json` and `android_art_execute_evidence.json`
    still record the old bytes. The ART rows come from the Pixel 8 Pro over adb, which was not reachable (no device,
    no mDNS service). BLOCKED: rerun `bench_android_official_tools`, `bench_android_art_verify` and
    `bench_android_art_execute` with the phone connected and commit their records. Re-hashing the rows without a run
    would claim evidence that was not produced, so it was not done. Because of this the release is not merged into
    `main`.
  - #296 (BFX opcode 05) stays open: it needs about 200 hand-written emitter calls in the std and io importers plus
    BBC's `fold.bf` (BBC branch `gmul-fold`). Not started in 0052.
  - #298–#301 (R4 targets) stay open; none was started. OI-58 placement research ran (OI-58, "Placement sweep"):
    the loop order, not the placement, is the effect to change first.
  - #312 is not merged: its ADR number (ADR-443) is already used on the release branch, its `e021`/`e022` indirect-call
    fixtures were made before OI-69 and are not checked against 0052, and it adds Python to `xax_native.py`, which the
    language rule leaves to the owner.
  - Three corrupt loose objects in the local `.git` (written 2026-11-29 and 2026-12-04) were restored from their
    sources; `git fsck --full` is clean. No pushed history was affected.
- **Next:**
  1. Connect the Pixel 8 Pro, rerun the three Android evidence benches, commit, then merge release 0052 into `main`
     and move the XAX-MCP and BBC pins to it.
  2. #312 on top of 0052 (fixtures, ADR number, the Python question).
  3. #296, then #298–#301 in the order of the 0050 scope; OI-51, OI-54, #243 stay open.

## #312 on release 0052: Windows helper images, OI-66 and OI-67 fixtures — 2026-12-05

Supersedes the #312 item in the release 0052 section's Decisions and Next.

- **Done:** #312 merged into `release/0052`. Its decision is ADR-445 (0052 had used ADR-443 and ADR-444). Fixtures
  `e021` and `e022` took a generic function address, which OI-69 rejects first; they were regenerated from the same PoC
  programs with call-interface addresses and reject with their own rules again. OI-68's record notes the release 0051
  fix (#314); its rejection fixtures are still pending.
- **Evidence:** Windows 11: `test_xax_selfhost_verify_exact` and `test_native_startup`, EXECUTED, 10 passed, 10 skipped;
  the 0052 seed writes the reference's exact record for `e020`–`e025`. WSL 2 with `XAX_REQUIRE_NATIVE=1`: verify-exact
  (45 declared rejections), native start-up, component store, C-interop, JNI, facts, typing and general-language
  tests, EXECUTED, 95 passed.
- **Decisions:** the Python in `xax_native.py` stays: it is the host loader that maps XAX images into a CPython process,
  which only CPython code can do (ADR-445, Limits); it adds no compiler logic.
- **Next:** unchanged from the release 0052 section, without its #312 item.

## BFX `05` (GMUL) in the decoder and importers; BBC's fold stays guarded (#296) — 2026-12-05

- **Done:** the decoder, the standard importer and the callback importer take `05 d k`
  ([GMUL.md](compiler/integration/bfx/GMUL.md), ADR-446, [transactions/gmul/](compiler/integration/bfx/transactions/gmul/README.md)).
  Both BBC stores carry the batch; every existing record imports as before.
- **Evidence** (`compiler/integration/bfx/gmul_evidence.json`):
  - The shipped `bbc.exe` against release 0052's on 44 cases (BBC tests and the 18-program corpus, `-O0` and `-O1`):
    EXECUTED, byte-identical.
  - With BBC's GMUL `fold.bf` swapped into `compile_bfx` (scratch build): EXECUTED, 44 of 44 outputs equal, 16 of 16
    edge programs agree across `-O0`, `-O1` and 0052. BBC's 21 fold fixtures and 600 random folded programs agree with
    an independent interpreter that runs `05` (scratch).
  - MEASURED: `-O1` mandelbrot 874 → 1,031 ms, factor 111 → 121 ms. GMUL is slower with XAX's code, so the `fold.bf`
    switch is not made (BBC's rule for this design).
  - NOT RUN: the Pixel 8 Pro (no device) and a callback host. Android ARM64 and both `-io` targets build.
- **Decided:** land the opcode, keep the fold guarded; BBC's branch `gmul-05` holds the `fold.bf` change, fixtures and
  docs for when the handler's native code is cheaper.
- **Next:** the release 0052 Next list stands (Pixel evidence, merge 0052, pins). This change goes into the next
  release's BBC stores with 0052's; #296 stays open for the fold switch. Then #298–#301.

## Release 0052: Android evidence rerun on the Pixel 8 Pro; #312 and #328 merged — 2026-12-06

- **Done:**
  - #312 (Windows helper images, OI-66 and OI-67 fixtures) and #328 (BFX `05` in BBC's decoder and importers, #296)
    merged into `release/0052`, in that order. #328 conflicted with #312 only in `XAX_DECISIONS.md` and this file
    (both added an ADR and a section); both were kept, ADR-445 before ADR-446.
  - The three Android evidence records that still held the pre-OI-69 bytes of `android_libxposed_native_fixture.apk`
    (`62e08e68…` → `d1b0ce18…`) were regenerated by running their benches, not by re-hashing.
- **Evidence** (Windows 11 host, Pixel 8 Pro `38021FDJG00610` over wireless adb, rooted, `XAX_ART_DEVICE=1`):
  - `bench_android_official_tools` (build-tools 36.0.0, NDK 28.2 `llvm-readelf`): EXECUTED, 21 of 21 APKs pass. Only
    the native fixture's `sha256` changed.
  - `bench_android_art_verify` (the phone's own `dex2oat64`/`oatdump`): EXECUTED, 21 of 21 APKs `Verified`; the
    ill-typed control is `NotReady` (rejected).
  - `bench_android_art_execute` (the phone's `dalvikvm64`): EXECUTED, 13 of 13 modules behave as declared.
  - The phone took an OTA since the last records: `CP3A.261005.005` → `CP4A.261205.008.B2`, ART APEX
    `372767600` → `374200420`. Its `oatdump` now prints class names in Java form (`xax.generated.XaxActivity`)
    instead of descriptors (`Lxax/generated/XaxActivity;`); the record keeps what the tool printed. No test reads
    those keys.
  - `test_xax_android_official_tools`, `test_xax_android_art_verify`, `test_xax_android_art_execute`,
    `test_xax_android_counter` (Windows): EXECUTED, 18 passed, 6 skipped.
  - Full suite (WSL 2, `-n 4`, `XAX_REQUIRE_NATIVE=1`): EXECUTED, 1,676 passed, 7 failed, 354 skipped, 562,201 subtests
    passed (59 min). The three Android tests now pass. All seven failures were WASM tests that found no `node`: the
    run's `PATH` lacked `/root/work/bin`. Their three files rerun with it (`test_oi06_memory_surface`,
    `test_oi16_target_granularity`, `test_xax_compiler`): EXECUTED, 137 passed, 1 skipped.
- **Decided:** record the new `oatdump` class-name form as printed rather than normalize it in the bench: the record
  is the tool's output, and normalizing would change the bench for one firmware.
- **Next:** merge `release/0052` into `main` (#327), then move the BBC and XAX-MCP pins to the merge commit.

## Release 0053 rotated: verifier hardening, #340 and the JNI-IO target — 2026-12-10

- **Done:**
  - **Verifier hardening** (#341, ledgers `0053-f1-direct-lifetime` and `-typing`, ADR-447): `call.direct` checks the
    lifetime of plain pointer operands, as foreign and indirect calls already do.
  - **#340** (#343, ledger `0053-foreign-nonempty`, ADR-448): the native verifier rejects an empty foreign-function name
    with the reference's rule (`XAX.FOREIGN.IDENTITY` / `FOREIGN-FUNCTION-NONEMPTY`) instead of declining (exit 2).
  - **#342** (#344, ADR-449): BBC target `android-arm64-jio:<symbol>`, the callback decision behind
    `static native int run(Object host, Method io, byte[] kept, long limits)`. Host request
    `compiler/integration/bfx/bbc-android-arm64-jio.xax`; batches in `compiler/integration/bfx/transactions/jio/`;
    usage in `compiler/integration/bfx/JNI.md`.
  - **BBC** (#345): `rebuild.sh` with the two driver transactions, then the jio batches, on `bbc.xax` and its request.
  - **Rotation** (branch `rotation-0053`, cut from #343, with #344 and #345 merged in): seeds Linux `40a2fb05…`,
    Windows `55ac31e5…`; evidence `e2fb1e70…`; B0–B6 hold.
  - **Records**: V1 (`full_selfhost`, `python_free_seed`) and closure (`selfhost_closure`, `selfhost_x86_64`) regenerated
    for the 0053 typing store.
- **Evidence:**
  - Rotation on WSL 2: EXECUTED. Build, confirm on both targets, refsnap, evidence (replayed 305 of 305), validate.
  - JNI-IO on the Pixel 8 Pro: EXECUTED (`compiler/integration/bfx/jio_evidence.json`).
  - BBC step with the 0053 Windows candidate: EXECUTED. Both stores verify; `bbc.exe` `7846a12b…` compiles BBC's
    `tests/*.bf` at `-O1` and the 4 programs print what the 0052 `bbc.exe`'s do; 108 of 108 `bind` outputs (six
    targets, 9 programs, -O0 and -O1) equal those of the `bbc.exe` checked in #344.
  - V1 records: EXECUTED, about 1,000 s.
  - Full suite (`-n 4`, `XAX_REQUIRE_NATIVE=1`, with #344 and #345 merged): EXECUTED, 1,703 passed, 0 failed, 337 skipped
    (40 min).
- **Decisions** (taken autonomously; the owner asked for decisions to be recorded here):
  - The JNI-IO glue takes a `java.lang.reflect.Method` instead of calling `GetMethodID` (ADR-449, Alternatives).
  - The three generation steps of the jio batches (framing, target parsing, usage text) were combined into one batch
    per store, accepted because the combined batch gives the same store byte for byte.
  - #344 and #345 were merged into the rotation branch before the full suite, so the suite covers the whole release.
    The release PR is `rotation-0053` into `main`; it contains #341, #343, #344 and #345, which were open, unmerged
    and stacked, while `release/0053` still equals `main`.
  - OI-68's rejection fixtures (`e026`–`e028`, `MEMORY-CALL-POINTER-BOUNDS`) went to their own PR on `main` (#361),
    not into this release: OI-68 was fixed in 0051, so main's pinned seed already rejects them, and the release
    records stay as validated. OI-68 is closed there.
  - The BBC step ran before the rotation finished: the candidate seed was already confirmed, and validation does not
    change its bytes.
  - Rotation interruptions: the WSL VM stopped twice (during evidence, and during the closure bench when the Claude
    session restarted). The clone's git index was rebuilt from HEAD once; resumable steps were rerun.
- **Next:**
  1. The owner reviews and merges the release PR; then pin release 0053 in BBC (as BBC#27 did for 0052).
  2. Draft comments on #339 and #340 wait for the owner's approval.
  3. Rejection fixtures for the 0053 verifier hardening wait for the owner (OI-68's are in #361).
  4. The owner's priorities 3–10, and #330 step 1 for release 0054.

## Release 0054 rotated: verifier hardening, constant-compare fold, security documents — 2026-12-10

- **Done:**
  - **Verifier hardening** (#363, ledgers `0054-stored-provenance` and `-typing`, ADR-450).
  - **#330 step 1** (#364, ledgers `0054-fold-unsigned-compare` and `-x86-64`, ADR-451): the x86-64 general backend
    folds `int.compare` with an unsigned or equality predicate and constant operands, in the native backend and the
    reference allocator. The self-built Linux compiler shrinks from 34,488,495 to 29,418,153 bytes (5,070,342 bytes,
    14.7 %).
  - **Documents** (#362): `SECURITY.md`, `docs/TRUST_BOUNDARY.md`, `docs/SAFETY_SCOPE.md`, `XAX_SPEC.md` FND-011.
  - **BBC** (#365): `bbc.xax` and its request rebuilt for 0054.
  - **Merged on `main` and into the release**: #313 (CI), #316 (closes #266 and #269), #361 (OI-68 fixtures), #270
    (XAX-MCP tests).
  - **Rotation** (branch `rotation-0054`): seeds Linux `bf054a5b…` (29,418,153 bytes), Windows `60033563…`
    (29,468,672 bytes); evidence `f2c7d87e…`; B0–B6 hold. V1 and closure records regenerated for the 0054 typing store.
- **Evidence:**
  - Rotation on WSL 2: EXECUTED. Build, confirm on both targets, refsnap (request equals the committed one), evidence
    (replayed 309 of 309), validate.
  - Full suite (`-n 4`, `XAX_REQUIRE_NATIVE=1`): EXECUTED, 1,702 passed, 1 failed, 341 skipped (45 min). The failure was
    `test_declared_rejections` expecting 46 fixtures: the release branch took `main` in before #361 changed it to 49.
    Fixed the same way; that test file then passed (9 tests, 1,336 subtests).
  - BBC step with the 0054 Windows seed: EXECUTED. `bbc.xax` verifies; `bbc.exe` `e78c59d8…` (34,201,088 bytes)
    compiles BBC's `tests/*.bf` at `-O1` to the same 4 executables as the 0053 `bbc.exe` `7846a12b…`, with the same
    output; 108 of 108 `bind` outputs (six targets, 9 programs, -O0 and -O1) are identical.
- **Decisions** (taken autonomously):
  - Verifier hardening went before #330, so the fold was built on the hardened driver.
  - Not in 0054: #359 and #330 steps 2–4 (the hand-edited functions they touch have no generator, so each needs hand
    extension), #335 (the native evidence tool cannot measure another process's RSS), and the larger feature issues.
  - Branch protection with CI as a required check is left to the owner (#346).
  - The WSL distribution used by earlier rotations was corrupted (ext4 damage in system libraries and the dpkg
    database) and was replaced by a fresh Ubuntu 24.04 with the same toolchain; the rotation ran on the new one.
- **Next:**
  1. Pin release 0054 in BBC (after BBC#28 pins 0053).
  2. #330 steps 2–4; #359; the remaining open issues.

## Release 0055 in progress: #330 steps 2–4, #331 step 1 — 2026-12-11

- **Done** (each a pull request into `release/0055`):
  - **#330 steps 2–4** (#368, #369, #370; ADR-453, ADR-454, ADR-455): the x86-64 general backend bounds the clamp idiom,
    lowers it to `cmp` + `cmovae` and folds `x * s | x * s` into the SIB scale. The self-built Linux compiler shrinks
    from 29,418,153 to 21,798,884 bytes. #330 closes when the release merges.
  - **#331 step 1** (ADR-456, ledgers `0055-size-report` and `-x86-64`): `build-report` writes a per-function size
    report keyed by CID whose sections sum to the artifact's size.
- **Evidence** (WSL 2, the candidate seeds C1 to C3 built from the candidate request):
  - #331 step 1: EXECUTED. C2 = C3 = 21,801,348 bytes; `build-report` of the compiler's own snapshot makes the same
    compiler and a report of 1,082 functions whose offsets do not overlap and whose sections sum to 21,801,348 bytes;
    1,076 of the 1,082 CIDs are functions of the previous driver store (the other six are the ones this change rewrites).
  - Ledger apply and `evolve.sh check`: EXECUTED, 0. Tests with C2 as the seed (`test_store_regeneration`, the general
    build, commands and driver tests, `test_x86_64_optimizations`): EXECUTED, 112 passed, 1 failed, 284 skipped (the ledger's
    batch replays), 291 subtests passed. The failure was `test_size_report` expecting every row to be a store function;
    jsonmin's report has 8 rows, its 6 functions and 2 the backend makes. With that expectation corrected it passed
    (rerun with the two Linux executable tests: 4 passed); with the 0054 seed it is skipped (NOT RUN).
- **Decisions** (taken autonomously):
  - The owner asked (2026-12-11) for every open issue to be fixed before 0055 is rotated, working through the night
    without stopping to ask.
  - #331's report is a separate command matched as `build` with four files, not a request flag: a flag would change the
    request's identity for an output that does not change the artifact.
  - The report's CID words keep the backend's big-endian word order (ADR-456), so the backend writes them unconverted.
  - `test_size_report` skips (NOT RUN) on a compiler that predates `build-report`, that is on the 0054 seed until 0055 is
    rotated; its evidence is the candidate run above.
- **Next:** #331 steps 2–4, then the remaining open issues, then the 0055 rotation.

## Release 0055: #331 step 2, frame bytes and bound checks per function — 2026-12-11

- **Done:** report version 2 (ADR-457, ledgers `0055-size-report-frames` and `-x86-64`): each function's row adds its
  `sub rsp` frame bytes and its emitted bound checks.
- **Evidence** (WSL 2, candidate seeds C1 to C3):
  - EXECUTED. C2 = C3 = 21,801,908 bytes; `build-report` of its own snapshot makes the same compiler. All 1,082 frames
    equal their prologue's `sub rsp` immediate (898 have a frame); all 1,082 check counts equal the function's `ja` to
    `ud2` sites (4,927 in all).
  - Ledger apply and `evolve.sh check`: EXECUTED, 0. Tests with C2 as the seed (same set as step 1): EXECUTED, 112
    passed, 1 failed, 286 skipped. The failure was `test_size_report` bounding each function's checks by its checked
    accesses (one function has 2 checks for 1 access); the test now requires the count to equal the function's `ja` to
    `ud2` sites and passed in a rerun (4 passed); with the 0054 seed it is skipped (NOT RUN).
  - Two earlier candidates were wrong and were not committed: counting at the `cmp` emission gave 7,886, because 15
    functions are emitted twice and the second pass added to the first, and it missed the `movabs` and register forms.
- **Decisions:**
  - Node and checked-access counts stay out of the report: they are facts of the function object its CID names.
  - #331 step 3 (repeated 16- and 32-byte chunks) can be computed from the report and the artifact by any reader, so
    it goes into the test and the evidence rather than into the compiler; step 4 (PE, Android and dynamic-ELF sections)
    follows.

## Release 0055: #331 steps 3 and 4, container sections — 2026-12-11

- **Done:** report version 3 (ADR-458, ledger `0055-size-report-containers`, driver only): eight sections that sum to the
  file size; the driver reads the artifact back and splits a PE by its section table and an APK by its ZIP entries.
  The repeated-chunk counts (item 3) are left to readers of the report and the artifact (ADR-458).
- **Evidence** (WSL 2, candidate seeds C1 to C3):
  - EXECUTED. C2 = C3 = 21,813,668 bytes; `build-report` of its own snapshot makes the same compiler. Its report:
    headers 176, code 21,805,360, padding 8,132, nothing else; 1,082 rows.
  - EXECUTED. Windows PE (the hosted fixture, 2,048 bytes): headers 512, code 600, padding 624, imports 312.
    Android APK (the Activity fixture, 34,010 bytes): headers 462, code 19,352 (two DEX files and the shared object),
    padding 13,064 (the shared object's page alignment), data 1,132 (the manifest); no function rows.
  - EXECUTED. Ledger apply and `evolve.sh check`: 0. The build, commands, driver and store-regeneration tests with C2
    as the seed: 100 passed, 0 failed, 287 skipped; `test_size_report`, `test_size_report_containers` and
    `test_android_apks` with C2 passed (3 passed). With the 0054 seed the two report tests are skipped (NOT RUN).
- **Decisions:**
  - #331's acceptance is met for x86-64 Linux, Windows PE and an Android APK. Per-function rows on arm64 (Android)
    are not recorded: the arm64 backend has no function table. That is the one part of item 1 left; it is recorded
    in ADR-458 and on #331.
  - Next: #359 (the hot-reload lifecycle entries), then the rest of the 0055 list.

## Release 0055: #359, hot-reload lifecycle entries — 2026-12-11

- **Done:** two more v3 `entries`, `hot_reloading` and `hot_reloaded` (ADR-459; ledgers
  `0055-libxposed-hot-reload-android` on `xax_android.xax` and `0055-libxposed-hot-reload` on the driver, the same
  edit to each program's J2b and `@lcm`). The Module gets `onHotReloading(HotReloadingParam)Z`, which returns its
  entry's result, and `onHotReloaded(HotReloadedParam)V`. ADR-415 (2) is corrected: `autoHotReload=true` without these
  callbacks makes Vector refuse the reload.
- **Evidence** (WSL 2; candidate seeds C1 to C3 from the edited driver):
  - EXECUTED. Ledger apply and `evolve.sh check`: 0; both stores equal the tested candidates. C2 = C3 = 21,869,876
    bytes.
  - EXECUTED. `test_libxposed_lifecycle.py` with C2 as the seed and the new Android store: 9 passed, nothing skipped.
    The Android program builds every combination of `module_loaded`, `system_server_starting`, `hot_reloading` and
    `hot_reloaded` with each entry's class in the code DEX; `dexdump` (build-tools 36.0.0) verifies both DEX files and
    shows `onHotReloading` as `invoke-static {v0, v1} …entry(…HotReloadingParam;)I`, `move-result v0`, `return v0`.
    `xaxc build` (C2) of a module with `auto_hot_reload` and both entries writes `autoHotReload=true`, and XAX's Vector
    contract check reports no `VECTOR-HOT-RELOAD` or `VECTOR-CALLBACK` violation.
  - EXECUTED. With C2 as the pinned seed and the new stores: the build, commands, driver, x86-64 optimization and
    store-regeneration tests, 114 passed, 0 failed, 289 skipped; the Android program, Android JVM, records, rules and
    Vector contract tests, 0 failed.
  - NOT RUN: an on-device reload under Vector (needs a signed module, a scoped app and an update cycle); the consumer
    in #359 (PixelStatusBarEvolved) is the natural first device run.
- **Decisions:**
  - A `jvm:Z` result lowers to an `I` entry, as every `bits<1>` result does, so the Z method returns the int (ART accepts
    int for a boolean return). The entry check compares with `…)I`; the rejection still names the callback's `…)Z`.
  - The record's kind word stays 1 for both new entries (it separates `module_loaded` from the rest; 2 and 3 made the
    program decline). The Z flag is record word 11.
  - J2b's epilogue was unrolled for two records and its merge buffer sat on record 3; it now merges four and the
    buffer is at 264,247,400. New texts use SLOT_AT + 2626 to + 2999 (below `@ahr`'s + 3000) and + 4072 to + 4397.
  - Not changed: the `expected` text of the `LIBXPOSED-JVM-ENTRIES` rejections still lists only `module_loaded` and
    `system_server_starting` (one packed constant in eight diagnostic blocks); the `actual` field names the problem.
  - Repaired here: ADR-458's record had not reached `XAX_DECISIONS.md` in #373 (only the handoff had); it is added.

## Release 0055: #332 profile and #333 first change, MAP_NORESERVE — 2026-12-11

- **#332 done:** measurement only (PR #375). Results are in `XAX_STATE.md`, "Profile of the driver `edit`, `verify`,
  `resolve` and `build` (#332)". *Correction to that section:* its last bullet says `MAP_NORESERVE` would make the
  reservation safe under strict overcommit. Mode 2 ignores the flag; the benefit is under heuristic overcommit
  (ADR-460).
- **#333, change 1:** `xax-host-v1` `reserve` maps with `MAP_NORESERVE` on Linux x86-64; `commit` is unchanged
  (ADR-460). Ledgers `0055-host-noreserve-x86-64` (`xax_x86_64_general.xax`) and `0055-host-noreserve` (driver) make
  the same edit to each program's `@host_record`. The reference `host_syscall_name` follows.
- **Evidence** (WSL 2; candidates C1 to C3 from the edited driver):
  - EXECUTED. Ledger apply and `evolve.sh check`: 0; the request equals its derivation. C2 = C3 = 21,869,888 bytes
    (+12 bytes).
  - MEASURED, `verify` of the driver store, three runs each (wall s / peak RSS KB / `Committed_AS` rise KB):
    - Before (0055 after #359): 17.46, 17.49, 17.37 / 1,658,660–1,658,824 / 21,592,000, 21,591,860, 21,591,860.
    - After: 17.37, 18.99, 18.57 / 1,658,932–1,659,172 / 5,940 each.
  - MEASURED, `build` of the compiler snapshot, one run each: before 98.67 s, 2,919,416 KB, `Committed_AS` +21,591,860
    KB; after 102.56 s, 2,919,812 KB, +14,132 KB.
  - So the change is in accounting only. RSS and wall time are unchanged within noise; the mapped regions are the same.
  - EXECUTED. With the new stores: `test_xax_host_abi.py` (the new `reserve` test, both frontends: the image differs
    from `commit` in the one flags byte, `0x00` to `0x40`, and runs), `test_xax_linux.py` and store regeneration, 93
    passed, 0 failed. With C2 as the pinned seed: the general build, commands and driver tests, the driver,
    x86-64 optimization and store-regeneration tests, 125 passed, 0 failed, 291 skipped.
- **Decisions:**
  - `MAP_NORESERVE` for `reserve` only. `commit` sites are buffers the kernel reads or writes, which keeps ADR-400's
    split.
  - #333's other items (byte-per-word buffers, `VCAP` tables, region sizes) need in-compiler use counters, which #332
    could not measure. They come next, one sub-batch each.

## Release 0055: #335, resource figures in release evidence — 2026-12-11

- **Done:** `evidence/run.sh` writes `<out>/resources` after the record (ADR-461; format in
  `compiler/bootstrap/evidence/README.md`, "Resource figures"). A release copies it to `records/<n>.resources`
  (`compiler/AGENTS.md`). The record, its hash and its levels are unchanged.
- **Evidence:**
  - EXECUTED. `sh run.sh <out> quick` in WSL 2 at `3e5b2f4`, with `XAXC` set to the candidate built from that request
    (as after rotation): exit 0 in 650 s. The record has 221 lines ending in `end`. `resources` holds:
    - Sizes: seed 21,869,888 bytes (Windows 29,468,672); stores 157,088,749; driver 65,893,210; request 65,893,530.
    - Applications: status 230, crc 952, jsonmin 17,472, chains 1,257 bytes.
  - MEASURED, from that file (wall s / peak RSS KB, three samples each, all exit 0):
    - `edit`: 20.59, 19.08, 21.10 / 2,361,008–2,361,264.
    - `verify`: 15.65, 15.67, 18.18 / 1,659,136–1,659,264.
    - `resolve`: 17.04, 19.36, 17.11 / 1,789,056–1,789,312.
    - `build`: 90.58, 91.73, 92.20 / 2,919,600–2,919,856.
- **Found, not changed:** with a seed that is not yet rotated (C1 differs from the seed), `run.sh` stops with exit 3:
  the generation file `C1` collides with the context directory `C1`. A release runs after `rotate.sh build`, where C1
  equals the seed, so release evidence is not affected.
- **Decisions:**
  - The figures live in a separate file, not the record, so they cannot gate a release.
  - Sizes come from `wc -c` and times from `/usr/bin/time`; there is no native `size` command because the evidence
    program's dispatch on first letters makes `size` collide with `sha`.
  - The four corpus applications stand in for filestat and BBC's mandelbrot, which are not in the corpus.
  - The 10% threshold for times and RSS is provisional; revisit it after three releases.

## Release 0055: #339, Windows keeps the reference Android path — 2026-12-11

- **Done:** on Windows, `xax_selfhost_android.android_with_xax` uses the reference path unless native is required
  (`required=True`, `XAX_REQUIRE_NATIVE=1`) or forced (`XAX_ANDROID_PYTHON=0`). Linux is unchanged. This is the second
  option #339 offers ("keep the reference path on Windows until it is" as fast).
- **Evidence** (Windows 11, Python 3.12, `release/0055` after #377; workload: PixelPhotosEvolved's module store,
  235 functions and 2,302 objects, with its three inputs, through `xax_android_libxposed_jvm.build_module`):
  - MEASURED, before the change, three alternating samples: native 31.51, 31.82, 31.55 s; reference
    (`XAX_ANDROID_PYTHON=1`) 13.23, 13.18, 13.25 s. Both APKs equal the committed `pixel_photos_module-unsigned.apk`
    (3,561,660 bytes).
  - MEASURED, after: default 13.23, 13.26, 13.19 s; forced native 31.81, 31.76, 31.56 s; same APK.
  - MEASURED, under cProfile with `XAX_REQUIRE_NATIVE=1`: `android_with_xax` 30.9 s, of which two native runs take
    28.8 s. The 0052 figure (636 s) is no longer seen: the native run is now 2.4x the reference, not 7x.
  - MEASURED, Linux (WSL 2, same workload, native): 30.3 s wall. The slowness is the program's, not the Windows
    hosting (commit-on-touch faults are 64 KiB each).
- **Decisions:**
  - Linux keeps native as the default: it is what evidence and the R levels measure. Only the Windows default moves.
  - Not done: making the native Android program as fast as the reference. It needs a per-function profile of the
    in-process image, which has no function map yet (the build report covers `xaxc build` artifacts only).

## Release 0055: #347, first differential fuzzing runs — 2026-12-11

- **Fixed:** the store verifier's diagnostic decoder (`compiler/src/xax_selfhost_verify.py`) quoted an object index the
  verifier reports as unresolved (a reference the store does not hold) by indexing the object list, and raised
  `IndexError` instead of rejecting. Quoted indices past the list now read `unresolved`; the native `xaxc verify` was
  not affected. Regression test: `MissingReferenceTests` (one 863-byte fuzzed store), which fails without the fix.
- **EXECUTED** (WSL 2 Ubuntu 24.04, release/0055 after #378, `xaxc` = C2 of the #333 change):
  - Verifier differential: 5,000 inputs, each a single mutation (bit flip, byte insert or delete, kind change,
    reference swap, byte increment) of one object in one of 58 small valid stores from `bootstrap/evidence/inputs`, with
    every referrer's CID re-derived so the mutation reaches the verifier. Reference `verify_store` against native
    `xaxc verify`: 4,193 reject/reject with the same rule, 123 accept/accept, 305 reference reject / native decline
    (exit 2, safe), 365 not writable, 14 reference crashes (the bug above; all 14 reject with the native rule after the
    fix). No accept/reject disagreement, no native crash or hang; every native run took under 1 s.
  - `xaxc edit` batch parser: 2,000 mutated batches (line drop, duplicate, swap, bit flip, token and number swaps,
    bad selectors) on `xax_evidence.xax`: every run exited 0 or 1 in under 20 s; no crash or hang. Constants past
    2^64−1 are rejected (WORKSPACE-BATCH-DEFINE).
- **Decisions:**
  - The generators stay outside the repository for now, with their corpus and findings (issue: keep findings private
    until triaged). They are Python; a committed fuzzer must be XAX under the language rule.
  - Not done from #347: BFX and BBC importer fuzzing, a nightly run, and a per-release fuzz evidence record with
    coverage.

## Release 0055: #334, per-function stack bounds in the size report — 2026-12-11

- **Done:** report version 4 (ADR-462) adds four words to each function row of `xaxc build-report`: the function's
  own stack bytes, the class of its stack bound (1 proven, 2 recursion, 3 `call.indirect`, 4 foreign call), the
  bound, and the row that is the reason. One driver transaction (ledger `0055-stack-bound`); the request is derived.
- **Evidence** (WSL 2 Ubuntu 24.04, `release/0055` at `87698f2`):
  - EXECUTED. C1 29,593,449 bytes (175 s); C2 21,881,076 bytes (188 s); C3 = C2. C2's `build-report` of its own
    request: a 104,032-byte v4 report, 1,082 rows, all class 1 (the driver has no recursion, indirect or foreign
    call). Own bytes agree with an independent prologue scan on every row.
  - The stack figures below were measured with the first candidate (C2 21,880,996 bytes), which differed only in
    `report_out`'s read-back check: it marked a function within 16 bytes of the file's end as not computed.
  - MEASURED. The compiler entry's bound is 227,976 bytes (own 47,480). The smallest `RLIMIT_STACK` (KiB, empty
    environment) under which C2 exits as at 8 MiB: `verify` of the evidence store 74, `resolve` 72, `build` 74;
    `verify` of the driver store 75 (122 s of probes); `resolve` of the request 75; self-build `build-report`
    76 (652 s of probes). Every run fits in the bound (222.6 KiB plus the kernel's start-up pages).
  - Tests: `test_stack_bound` (jsonmin's recursion group, every direct call's inequality, a run of the status
    program under its bound) and `test_stack_bound_unknown` (factorial recursion, `call.indirect`, a dynamic image's
    imports). They need a v4 compiler, so with the 0054 seed they skip; with C2 they pass, as does the rest of `test_xax_selfhost_general_build.py` and
    `test_store_regeneration.py`.
- **Decisions:**
  - Indirect calls are counted where the backend emits them; a byte scan would mark most functions unknown.
  - The arm64 backend has no function rows yet (ADR-458), so APKs have no stack bound; #352 tracks the rest of
    resource bounds.
  - Probing under a low stack limit makes `xaxc` segfault on purpose. WSL's crash handler copies the core (22 GB) to
    the Windows drive even with `ulimit -c 0`; probe with `prlimit --core=1:1` instead.

## Release 0055: #355, import sites in the size report — 2026-12-11

- **Done:** report version 5 (ADR-463) ends with the image's import sites: each site's caller row and the CID of the
  `foreign-function-v1` object it calls, which is the contract it was trusted under. `docs/TRUST_BOUNDARY.md` §4
  describes the audit view. One driver transaction (ledger `0055-import-sites`); the request is derived.
- **Evidence** (WSL 2 Ubuntu 24.04, `release/0055` after #381):
  - EXECUTED. C1 29,596,217 bytes (184 s); C2 21,883,860 bytes (166 s); C3 = C2. C2's `build-report` of its own
    request is version 5 with 1,082 rows and 0 import sites (a static image).
  - Tests with C2: `test_import_sites` (the dynamic crc program: one site, its entry calling libz `crc32`, with the
    declaration's CID), the static jsonmin image with no sites, and the rest of
    `test_xax_selfhost_general_build.py` and `test_store_regeneration.py` pass. With the 0054 seed they skip.
- **Decisions:**
  - The site names the contract by CID, not by library and symbol strings: the object holds them, so strings would
    be a second copy.
  - Not done from #355: the isolation mode for untrusted native libraries. Inline system calls and APK/JNI calls are
    not listed (ADR-463, Limits).
- **Method note:** handles in a batch can be found without dumping views: the workspace's `F<n>` list is the store's
  functions in CID order, so an old view can be re-handled by CID. A callee whose CID changed keeps a stale handle;
  the first attempt here failed verification (`GRAPH-CALL-CONTRACT`) for that reason.

## Release 0055: #336, library instances made natively — 2026-12-11

- **Done:** `xax.text` and `xax.collections.hashset_u64` instances are native workspace transactions on template
  stores in `compiler/stdlib/` (ADR-464). `compiler/src/xax_selfhost_stdlib.py` replaces `reference/xax_stdlib.py`,
  which is deleted; `uniqcount` and `test_xax_stdlib.py` import the new module.
- **Evidence:**
  - EXECUTED (Windows 11, the pinned Windows seed): the seven instances the tests and `uniqcount` use (text 32, 64,
    128 and 1,114,112; hashset 8, 16 and 65,536) have the package CIDs the Python construction gave, so every
    function, type, module and package is byte-identical. All seven take 2.1 s together. `test_xax_stdlib.py`: 4
    passed, 1 skipped (the native uniqcount run needs Linux x86-64).
  - EXECUTED (WSL 2 Ubuntu 24.04, Linux seed): `test_xax_stdlib.py` and `test_python_authority_inventory.py`, 10
    passed, including uniqcount built and run against `reference_uniqcount`.
- **Decisions:** no generator program and no per-instance files; the runner keeps each family's parameter sites
  (node numbers in the template's views), found by diffing two instances' views.
- **Unblocks:** #337 (build-time choice between implementations) needs families instantiated natively.

## Release 0055: #355, isolation mode — 2026-12-11

- **Done:** the `xax.sandbox.seccomp` library family (ADR-465): `enter` installs a seccomp filter that allows only
  the instance's system calls (others fail with `EPERM`). `docs/TRUST_BOUNDARY.md` §5 describes the isolation mode,
  which completes #355 with the audit view (ADR-463).
- **Evidence:**
  - EXECUTED (WSL 2 Ubuntu 24.04, kernel seccomp, pinned Linux seed): `test_sandbox_denies_calls_outside_its_set`
    builds a program that enters the sandbox and calls `close(99)`: exit 1 (`EPERM`) when close is not allowed, exit 9
    (`EBADF`) when it is. `test_sandbox_instances` passes on Windows and Linux.
- **Decisions:** 64 fixed filter slots so an instance is only `const` edits; the default action is `EPERM`, not kill,
  so a denied call is observable and testable. The template store was made by one native batch on the text template
  (scratch generator, not committed); the store is the source from now on.

## Release 0055: #337, top-k with a build-time choice — 2026-12-11

- **Done:** two template stores for one top-k contract (insertion and a binary heap) and `topk_package(k, extent,
  objective)`, which chooses at instantiation (ADR-466): `"time"` is the heap, `"size"` insertion. The runner now
  takes families with several parameters and view types (two view types may swap extents; they go through temporary
  extents below 2^32, since a 2^40 extent made later edits fail). A C twin is the baseline arm
  (`compiler/benchmarks/topk_c_twin/topk.c`).
- **Evidence** (WSL 2 Ubuntu 24.04, pinned Linux seed, `XAX_REQUIRE_NATIVE=1`, gcc 13.3 `-O2`):
  - EXECUTED. `test_topk_against_the_model`: both implementations, exhaustive for `n <= 6` over {0, 1, 2, 2^64-1}
    and `k` 1..7 (5,461 cases each), 100 random cases at `k` 1, 8 and 64; the `n > extent/8` trap gives the same exit
    and no output in both; the wrong-`k` mutant fails. `test_topk_selection` on Windows and Linux.
  - MEASURED, median of 5 wall times in seconds (raw samples in `compiler/benchmarks/topk_evidence.json`), whole
    process including input generation:
    - Ascending input, n = 2^20 (insertion's worst case), k = 1 / 8 / 64 / 1024: XAX insertion 0.0080 / 0.0166 /
      0.0875 / 1.305; XAX heap 0.0074 / 0.0152 / 0.0354 / 0.0648; C insertion 0.0059 / 0.0084 / 0.0328 / 0.269;
      C heap 0.0069 / 0.0098 / 0.0245 / 0.0385. A second pass at k = 12, 16, 24, 32 has the heap faster in XAX at each.
    - Random input, n = 2^24: 0.078–0.130 for every arm and k; generating the input dominates.
    - Code bytes of the function: XAX insertion 450–480, heap 1,920–2,000; C (gcc `-O2`) 156 and 251.
    - Peak RSS: the input storage (131,072 KB at n = 2^24, 8,192 KB at 2^20) in both XAX arms; C adds about 1.3 MB.
      A first measurement from `wait4` counted the forking Python process and was discarded; the figures are from
      `/usr/bin/time`.
- **Decisions:** the selection rule follows the data, not the issue's guess that insertion wins for small `k`. The
  XAX heap is 1.0–1.7x the C heap; XAX insertion is 1.4–4.8x C insertion (checked accesses in the inner loop).

## Release 0055: #351 step: OS randomness and zeroizing — 2026-12-11

- **Done:** `xax.platform.random` (ADR-467): `fill` (one `getrandom` call, at most 256 bytes) and `zeroize`, a template
  store plus `random_package(extent)`; the test runs on Linux x86-64.
- **Evidence:** EXECUTED on WSL 2: `test_random_fill_and_zeroize` and the instance tests pass (3 passed).
- **Open in #351:** the `secret` qualifier with `declassify`, the constant-time profile and its backend checks, and
  speculation hardening. Each changes the verifier or a backend, so each is a driver transaction for a later release.

## Release 0055: #349 step 1: checked and saturating arithmetic library — 2026-12-11

- **Done:** `xax.int.checked` (ADR-468): five overflow predicates and four saturating operations, checked against an
  exact model in the reference executor and on x86-64.
- **Evidence:** EXECUTED on WSL 2: 3 passed, 25 subtests; on Windows the reference-executor test passes.
- **Open in #349:** kernel `add.checked`/`sub.checked`/`mul.checked` and `.sat` operations, signed division, their
  lowering on every target, and the wrap-intended profile rule (specification and driver changes, a later release).

## Release 0055: #352 step: the compiler's input limits, measured — 2026-12-11

- **Done:** docs/09 §16 "Input limits" states what `xaxc` does with malformed and oversized stores and batches, with
  a measured table (scratch probe, Windows 0054 seed).
- **Evidence:** MEASURED on Windows 11: every malformed input exits 1 within 0.12 s using at most 108 MiB (for a
  100 MiB input); a valid 76 MB store verifies in 31.4 s at 1,631 MiB.
- **Open in #352:** a stack bound rejection under a bounded profile, runtime budget operands, and OI-14; these change
  the specification and the driver.

## Release 0055: #350 item 4: reentrancy of BBC's callback decisions — 2026-12-11

- **Done:** `compiler/integration/bfx/CALLBACKS.md` states that `io` may re-enter `bfc_io_v1` with another tape and
  that running calls must not share a tape.
- **Evidence:** EXECUTED on Windows 11 (scratch ctypes harness): the DLL has no writable section; 800 calls on 8
  threads, 80 of them nested inside `io`, all correct. The Android `-io` object's only writable segment is `.dynamic`.
- **JNI:** the JNI object's only writable data besides `.dynamic` are GOT slots for `calloc` and `free`, so its
  "calls on different threads are independent" holds by construction; `JNI.md` now says why.
- **Open in #350:** the thread model, the race rule and the lock library are verifier and specification work.

## Release 0055: the Windows request reaches every host call — 2026-12-11

- **Found by the rotation:** `rotate.sh build 0055` reached the Linux fixed point (21,883,860 bytes), but cross-building
  the Windows seed declined with `NATIVE-FOREIGN-ABI`: a 0055 driver function other than `main` calls the host I/O
  functions, and the Windows hosting batch redirected only `main`'s calls. The release candidates were tested with C1
  on Linux only, so this showed up first in the rotation.
- **Fixed:** `windows/generator/hosts.batch` makes the hosting tool also write `replace F<h> @w_<name>` for each host
  function. Every earlier hosted store (the 0054 request, the rotate, ledger and request tools) is made byte for byte
  again; the 0055 Windows request then builds (21,938,688 bytes, with the candidate Linux compiler).
- **Lesson:** a release candidate's checks should include the Windows cross-build (`rotate.sh build --dry` style)
  before the rotation, not only C1 on Linux.

## Release 0055 rotated, validated and checked — 2026-12-12

- **Rotation (EXECUTED, WSL 2):** build from `d6c536e`; Linux seed `acb7b3ab…` (21,883,860 bytes, down from 29,418,153
  in 0054), Windows seed `1c464197…` (21,938,688), each confirmed on its own target; reference snapshot; evidence run
  (replayed the whole ledger); `validated 0055 evidence=6b054d40…`. The 0054 seed built C1, C1 built C2 equal to the
  0055 seed (the SECURITY.md recipe, #393).
- **Follow-up commits:** `test_rotate_tool` pin, status blocks (`status.sh write`), V1 records
  (`bench_python_free_seed`, `bench_full_selfhost`, `XAX_REQUIRE_NATIVE=1`), `records/0055.fuzz`, `records/0055.checker`.
- **Full suite (`-n 4`, `XAX_REQUIRE_NATIVE=1`, 58 min):** 1,709 passed, 9 failed, 411 skipped. Eight failures were
  the WSL host: no Linux `node` (a Windows `node.exe` was on `PATH`) and no `llvm-readelf`; with Node 22 and the NDK's
  `llvm-readelf` on `PATH` those 22 tests pass. The ninth, `test_mutated_stores_render_exactly` (14 unrendered
  rejection records), fails the same way with the 0054 seed: filed as #394 for 0056 (a driver transaction).
- **Fuzzing (`records/0055.fuzz`):** verify 5,000 inputs, 103 outcomes, 7 findings: 6 are both-reject with another
  first rule (rule order is unspecified), 1 is open and tracked privately; it is not a soundness gap (no invalid store
  accepted), so the gate in `docs/VERIFIER_THREAT_MODEL.md` §5 is met. Batch 2,000 inputs, none. `bfx-info` 3,000
  inputs, 1 finding, not a bug (`05` is GMUL, #296; the fuzzer's model now has it).
- **Independent checker (`records/0055.checker`):** container mode passes the 0055 driver, request, `bbc.xax` and the
  8 stdlib stores; semantic mode stays not qualified (it decodes object kinds 4, 6, 7 only).
- **BBC:** driver and request rebuilt with the eleven 0055 transactions; the production entry's size-report parts are
  left out (BBC holds its entry as Windows variants; README "Release 0055", #395). `bbc.exe` `2446c358…` (26,463,744
  bytes) from the 0055 Windows seed equals the 0054 one on 96 `bind` outputs and 4 executables.
- **Decisions** (taken autonomously):
  - #394 and #395 go to 0056; neither changes what is accepted or what BBC compiles.
  - A verify finding that is not a soundness gap does not block the release; it is fixed in 0056.
  - The open issues that need specification or driver work beyond 0055's scope (#298–#301, #353, #356, and the
    remaining items of #333, #338, #348–#352, #354, #358) get a status comment and stay open.
- **Next:** merge release 0055 into `main`; pin 0055 in BBC; 0056: #394, #395, the private verify finding, then the
  remaining open issues.

## OI-70 started: baseline at release 0055, Windows CI gate — 2026-12-12

- **Gate:** release 0055 is validated on `main` `4e702fa` (candidate, both confirmations, validated line, confirm
  files, and `records/0055.record` hashing to the validated digest). OI-70 implementation is authorized from there.
- **Baseline:** recorded in OI-70 ("Baseline at release 0055"): F1–F19 classified, new findings N1–N7.
- **Done (EXECUTED):** Case A for the compiler's Linux target (Windows and Linux hosts give identical snapshot, seed
  and provenance); the 3 DEX functions classified (one hand-maintained input-source specialization, two callers);
  `xax_verdict` and Python agree on the ADR-207 verdict of all 36 evidence files; the Windows gate's four steps run
  natively on Windows 11.
- **PRs:** the baseline record, #398; the Windows CI gate and daily Windows job, #397 (gate passed on GitHub
  Actions, generation equality now also native on Windows); ADR-469 (ADR-A, Proposed), #399.
- **Decisions taken autonomously:**
  - ADR-207 keeps deciding levels in WP2 until the owner rules on ADR-430's effect (N6: all three R6 rows would fall
    to R3 without re-measured null-arm evidence).
  - The Windows gate runs on every pull request with no path filter.
  - A `workflow_dispatch` full-suite run on `4e702fa` (48863754610) settled N3: only #394 fails.
- **Needs the owner:** merging #397, #398, #399; ADR-469 (ADR-A); for ADR-B, whether ADR-422 (2) (parameterized
  families) is accepted apart from (1) (ABI carriers, which still need SysV and one more platform measured), so host
  families can build on it; N6 (ADR-430 and re-measurement); N7 (the request is 142,881 bytes below the hosting tool's
  limit and about 1.19 MB below the driver's 64 MiB views: plan a driver capacity release before 0056 adds code).
- **Native on Windows now (EXECUTED):** generation equality of the 9 generated tool stores and of the compiler's
  Windows request; whole-ledger replay (`--jobs 6`, 35 min locally; `--jobs 3`, 43 min on `windows-2025`).
- **Next:** WP2's native port of `xax_replacement.validate` (scope in OI-70 "Progress"), as a batch on
  `xax_verdict.xax`; WP0's transitive Python import closure; WP4's next oracle area (the AArch64 register-lowering
  differential onto `oracle_execute`); the Go checker's semantic scope once the owner decides it.

## OI-70: owner decisions, native matrix check, AArch64 oracle area, import closure — 2026-12-12

Supersedes the "Needs the owner" and "Next" items of "OI-70 started" above. Details are in OI-70 "Owner decisions
(2026-12-12)" and "Progress (2026-12-12, after the owner decisions)".

- **Owner decisions:** ADR-469 (ADR-A) accepted; N6: re-measure the R4 evidence with a null arm before ADR-430
  applies; N7: a driver capacity release before 0056, sized for years; ADR-B delegated, and the choice was ADR-422 (2)
  accepted on its own. Recorded in #400.
- **Done (EXECUTED):** WP2's native matrix check in `xax_verdict` (#402), with the same failing rows and fields as
  `xax_replacement.validate` on the committed matrix and 26 mutated copies; WP4's AArch64 register-lowering area on
  `oracle_execute` (#403), 288 of 288 cases agreeing on Windows and Linux. WP0's import closure is Inspected: 56 of 59
  `src/` modules reach `reference/`, and the two directories form one 86-module import cycle.
- **PRs open, none merged:** #400 (decisions), #402 (WP2), #403 (WP4), and this record, stacked on #400.
- **Needs the owner:** merging those four.
- **Next:** the N7 capacity release (its own release branch, ADR-319's procedure), before any driver work for 0056;
  the null-arm re-measurement of the R6 rows' R4 evidence (N6), after which ADR-430 goes into the matrix check; WP1
  (ADR-469) and, once ADR-B and ADR-C are written, WP5; retiring `xax_replacement.py` once the native check has run in
  CI; WP4's next area, RISC-V 64.

## OI-70 N7: the request tool and Windows generator read 256 MiB; the driver has about 16 MB of room — 2026-12-16

This supersedes the N7 item of "Next" in the section above. Details are in OI-70 "Progress (2026-12-16, N7 measured)".

- **Done (EXECUTED, MEASURED):** #407 gives the request tool and the Windows generator 256 MiB file views, with one
  batch on each tool store and no driver change. The request tool had 143,201 bytes of room left before it would have
  refused the driver. Measured on a 74.3 MB padded driver on Windows and Linux.
- **Finding:** the driver's own store views are 256 MiB (ADR-370), so the baseline's driver row was wrong. The next
  limits are inside the edit engine (65,536 objects; an 81,920,000-byte store, `DRIVER-SNAPSHOT-CAPACITY`) and the
  verifier (about 4.07 million nodes). For the real driver they fall near 82 MB, about 16 MB above today. No capacity
  driver release now (agent call, in OI-70); one is due when the room falls below about 5 MB.
- **Needs the owner:** merging #400, #402, #403, #404, #407 and this record.
- **Next:**
  - N6: re-measure the R4 evidence with a null arm, then ADR-430 in the native matrix check.
  - Then retiring `xax_replacement.py`, and WP4's RISC-V 64 area, as before.

## OI-70: null arm and ADR-430, WP4's areas, WP1 started — 2026-12-16

This continues the section above. Details are in OI-70 "Progress (2026-12-16, N6, WP2, WP4 and WP1)".

- **Done (EXECUTED, MEASURED):**
  - N6: R4 evidence re-measured with a null arm (#409). ADR-430 now decides R4 in the native matrix check, and the
    Python validator is retired (#410): `linux-x86_64` becomes R3.
  - WP4: RISC-V 64, BLAKE3, checked arithmetic, float authoring and the local protocol now take their values from the
    native oracle (#411–#415); then the optimizer, workspace, compiler-test and five more files' covered calls
    (#418–#421). The oracle's measured gaps: atomics, `function.address`, `pointer.cast`.
  - WP1: CI checks compiler components against their consumers by function CID (#416). 382 of Android's 490
    functions now come from component instances, its DEX, rules, resources and ELF parts included.
  - ADR-B and ADR-C written as ADR-471 and ADR-472 (#417), so WP5 may start.
- **Decisions taken autonomously** (the owner asked for an unattended run):
  - §15.0d named `xax` as chains' cited arm, where the cited R4 rested on `xax-soa`. This was disclosed in §15.46 and
    not re-declared, because the Holm test over all four arms fails either way.
  - The `linux-aarch64` row cites only the Pixel 8 Pro file, so its R4 no longer rests on the unmeasured sailfish.
  - Two status-doc tests used `linux-x86_64` as their R6 example; they now use `jvm`.
  - BLAKE3 runs through a test-side wrapper entry rather than an oracle extension for aggregate entry results.
  - ADR-469's open questions: instance batches are not ledger entries; DEX-JVM is the first component; an empty batch
    means "the template unchanged" (`xaxc edit` rejects a batch with no change); the driver as a consumer of x86-64
    general is left to a release.
  - ADR-471 is recorded as accepted under the owner's delegation of ADR-B; ADR-472 under the standing rule to decide.
    ADR-470 is #406's, so these are 471 and 472.
  - Tonight's OI-70 progress and handoff go in this one record, stacked on #408, so that the parallel PRs do not
    conflict on these files.
- **Merge order:** #400, #402, #409, #410 (stacked in that order). #403, #411–#416 and #418–#421 are independent
  of each other but share `oracle/README.md` and `test_native_oracle.py`, so each one after the first needs a small
  conflict fix. #416's ADR line sits next to #400's. After #418–#421 merge, switch the local helpers in #418–#420 to
  `agreed_execute`.
- **Needs the owner:** merging the open PRs; turning on Auto-fix for #414 and #416 if wanted (they opened with it off).
- **Next:** WP1: parameterize the bridge and resources templates by layout constants so their instances are `const`
  edits, and fold Android's three reader-B variants into one (ledger transactions on the templates); WP5 in a release (target lowering of ADR-471's H1 families); the sailfish null-arm run when that
  phone is connected; WP4's remaining direct-executor test files.

## OI-70: all PRs merged, WP1 instances small, oracle slice 5 — 2026-12-17

This continues the section above. Details are in OI-70 "Progress (2026-12-17, WP1 and WP4)".

- **Done (EXECUTED):** the owner said "Merge them all": #400, #402–#404, #406–#421 are in `main`. WP1 (#422): the
  bridge and resources templates and Android read single input words through `input_at`, and Android has one word
  reader, so every Android instance batch is a few hundred lines (ledger `0056-wp1-*`). WP4 (#423): the native
  oracle covers atomics, fences and pointer casts (slice 5), and the test-side oracle helpers are `agreed_execute`.
- **Decisions taken autonomously** (unattended run; the owner may amend):
  - Merge conflicts in the shared oracle README, `test_native_oracle.py` and `XAX_DECISIONS.md` were resolved by
    keeping both sides, without waiting for CI on each conflict commit (each was a union of independent additions;
    `test_native_oracle` passed locally after the first).
  - The rules templates' word-reader cap rises from 1,048,576 to 16,777,216 words, the value the DEX and resources
    templates use; the arena's own bound check makes this safe. The ELF byte reader is not folded (different input
    form). See the ADR-469 amendment of 2026-12-17.
  - `input_at` is a function boundary, not `const` edits: the difference is the data path, not a constant.
  - Template transactions are numbered `0056-*`, the next release's prefix, and land on `main` (they change no driver).
  - `function.address`/`call.indirect` stay declined: an indirect call is frame-push work, a separate slice.
  - WP5 is not started tonight: it is driver and seed-rotation work that needs a release branch and hours of
    self-build and evidence, which an unattended night cannot check safely.
- **Needs the owner:** merging #422 and #423 if their CI passes (the run may merge them itself if it is still going).
- **Next:** WP5 in a release (ADR-471's H1 families lowered per target: Linux startup ABI, Windows
  `GetCommandLineW`/`CommandLineToArgvW` and `kernel32`, rule `HOST-FAMILY-UNSUPPORTED`); oracle slice 6 for
  `function.address` and `call.indirect`; the sailfish null-arm run when that phone is connected.

## OI-70: oracle slice 6, indirect calls — 2026-12-17

This continues the section above. Details are in OI-70 "Progress (2026-12-17, oracle slice 6)".

- **Done (EXECUTED):** the native oracle runs `function.address` and `call.indirect` (`slice6-snode.batch`,
  `slice6-indirect.batch`); both oracles agree on 29 cases on Windows 11 and Linux x86-64.
- **Decisions taken autonomously** (unattended run; the owner may amend):
  - A function address is the callee CID's store-view address plus 2^62, not an index: it needs no table, and the
    tag separates it from stack pointers (below 2^52). A target without the tag declines rather than errors, as the
    oracle does for anything outside its slices.
  - Two batches instead of one: a batch with two `replace` lines left the first replacement's rebuilt ancestors
    unreachable (`ID-ROOTED-STORE`). The second batch replaces only the frame loop, whose new definition calls the
    new `@callp` and `@opx` directly, so the old call push and dispatcher drop out.
- **Next:** WP5 in a release (ADR-471's H1 families lowered per target: Linux startup ABI, Windows
  `GetCommandLineW`/`CommandLineToArgvW` and `kernel32`, rule `HOST-FAMILY-UNSUPPORTED`); the sailfish null-arm run
  when that phone is connected.

## OI-70: WP5 first sub-batch, H1 file and exit members — 2026-12-17

This continues the section above. Details are in OI-70 "Progress (2026-12-17, WP5 first sub-batch)".

- **Done (EXECUTED):** ledger `0056-h1-host-families` on `release/0056` (PR from `oi70-wp5-h1-file-exit`): the H1
  members `exit`, `open_read`, `open_write`, `read`, `write`, `close` lower on Linux and Windows; one store builds for
  both and behaves the same on both (`compiler/bootstrap/evolution/native/0056/README.md`).
- **Decisions taken autonomously** (unattended run; the owner may amend), recorded as ADR-473:
  - H1 members are `xax-host-v1` declarations whose library is the family, not a new ABI.
  - `open(path, mode)` became `open_read(path)` and `open_write(path)`: fixed templates, no mode encoding.
  - Windows file members use the C runtime (`_wopen`, `_read`, `_write`, `_close`, `_setmode` binary mode), not
    `kernel32` handles, so a descriptor is the same small integer on both hosts.
  - Windows imports come from `win64-c` declarations the program carries in a never-called function.
- **Pitfall:** `wsl -- sh -c '...$?...'` expands `$?` in the launcher's shell (always 0); use `wsl --exec`.
- **Next:** WP5 sub-batch 2: `argument_count`/`argument_copy` (the process entry saves argc/argv; Windows
  `GetCommandLineW` + `CommandLineToArgvW` with a WTF-8 copy), then `HOST-FAMILY-UNSUPPORTED` (including a missing
  import declaration) and the error classes; then the rest of OI-70, open issues and OIs before release 0056 (owner's
  instruction, 2026-12-17). Scratch generators live outside the repository (`D:\GitHub\scratch56`, not committed).

## OI-70: WP5 second sub-batch, H1 argument members — 2026-12-17

This continues the section above. Details are in OI-70 "Progress (2026-12-17, WP5 second sub-batch)".

- **Done (EXECUTED):** ledger `0056-h1-arguments` (branch `oi70-wp5-h1-arguments`, stacked on
  `oi70-wp5-h1-file-exit`): `argument_count`, `argument_length`, `argument_copy` on both hosts.
- **Decisions taken autonomously** (ADR-474): startup-read shapes, because a foreign call ends any heap-view token
  (ADR-471's `(index, ptr, view)` shape cannot be declared); Linux keeps them process-entry only; Windows parses the
  command line on every call and frees it.
- **Method:** `foreign_call` was edited by defining it again from its own view (two inserted calls, three callees
  switched) and one `replace`; its blocks thread about 35 values whose slot positions are stable (slot 9 `fc_obj`,
  13 `fc_n`, 16 `fc_saved`, 20 `fc_rec`, 22 `fc_start`).
- **Next:** `HOST-FAMILY-UNSUPPORTED` for an unknown H1 member and for a missing import declaration, then the error
  classes; then the remaining OI-70 work packages, open issues (#394, #395, #401, #405 first) and OIs, then release
  0056.

## OI-70: WP5 third sub-batch, HOST-FAMILY-UNSUPPORTED — 2026-12-17

This continues the section above. Details are in OI-70 "Progress (2026-12-17, WP5 third sub-batch)".

- **Done (EXECUTED):** branch `oi70-wp5-host-family-unsupported` (stacked on `oi70-wp5-h1-arguments`): the rule for an
  unknown member and for a missing import declaration, with a record naming the function, family or import, and
  member.
- **Decisions taken autonomously** (ADR-475): code `XAX.NATIVE.HOST`; a missing import is the same rule.
- **Method:** two transactions with one `replace` each (the two-replace pitfall); a rejection writer is a word append
  at `W[11534336]`, gated by `W[S+212]` and `W[S+152]`, ending with `W[S+152] = 1` and `W[0] = 2`.
- **Next:** ADR-471 (3)'s error classes, then the remaining OI-70 work packages, the open issues (#394, #395, #401,
  #405 first) and OIs, then release 0056.


## Issues #401 and #394 — 2026-12-17

This continues the section above.

- **#401 (PR #428):** JVM callbacks accept a `Z` parameter (ADR-476). Done in three copies of `jk_callbacks`: the JVM
  program, the Android program and the driver. EXECUTED on JBR 25. Not run: an Android device.
- **#394 (branch `issue-394-unresolved-contract-records`, stacked on #428):** the rejection bank quotes `unresolved`
  (ADR-477). The store verifier and the driver are changed. The render test passes in WSL.
- **Method:** a small fix in a large native function is a direct view edit. Add the nodes, renumber them densely,
  `define` the edited view and `replace` the old function in a single transaction. Find each store's copy by CID,
  else by op-sequence shape.
- **#395:** decided that BBC's entry does not carry the size report (integration README).
- **Next:** #405 (PE icon resources), then ADR-471 (3)'s error classes and the remaining OI-70
  work packages and OIs, then release 0056.

## OI-70: WP5 fourth sub-batch, error classes — 2026-12-17

This continues the section above.

- **Done (EXECUTED):** branch `oi70-wp5-error-classes`, stacked on `issue-395-bbc-size-report`. ADR-478 adds
  `-(class | native << 8)` failures; docs/11 §19.2b has the class table.
- **Decisions taken autonomously:** the native code is the CRT `errno` on Windows, not `GetLastError`; `EISDIR` is
  `permission`; every `host.file` member needs `_errno` declared.
- **Method:** a template's own call is the member's main import, so the tail may call imports, emitted by `htail2`
  through `h1rel`. On Linux, `h1fold` follows the `syscall` emit in `foreign_call` block B966 (slot 20 is the record).
  The scratch generator is `gen56e.py`; the asm is `rw2.s`, `foldl.s` and `fold.inc`.
- **Next:** OI-70 WP6+ (hosting by target packages replaces `main` rewriting), #405 (PE icon), the other OIs, then
  release 0056.

## Issue #405: Windows application icon — 2026-12-17

This continues the section above.

- **Done (EXECUTED):** branch `issue-405-pe-icon`, stacked on `release/0056`. Ledgers `0056-pe-icon` and
  `-x86-64` wrap the PE writer: a `windows-pe-icon-v1` carrier (the prefix, then ICO bytes) gives a `.rsrc` section
  with `RT_ICON` and `RT_GROUP_ICON` on executables and DLLs. Windows 11 reads both images.
- **Decisions taken autonomously** (ADR-479): the carrier's CID is the input digest, so it needs no separate digest
  and no second input file. Only icons are supported, with language 0 and IDs 1 to n plus group 1. PNG and BMP images
  are copied unchanged. The rules are `PE-ICON-UNIQUE` and `PE-ICON-DATA` under `XAX.WINDOWS.RESOURCE`.
- **Method:** a wrapper is easier than editing the PE writer in place (23,000 nodes): `pe2` calls `pe`, then
  appends the section and patches the header fields in the ELF buffer. The scratch generator is
  `D:\GitHub\scratch56\ico\gen405.py` and the test stores come from `mkico.py`.
- **Next:** OI-70 WP6+ (hosting by target packages), the other OIs, then release 0056.

## OI-70 WP6 part 1: `host.memory` `on_demand` — 2026-12-17

This continues the section above. #432 (PE icon) is merged into `release/0056`.

- **Done (EXECUTED):** branch `oi70-wp6-on-demand` from `release/0056`. Ledgers `0056-on-demand-record`, `-call`,
  `-tail` and `-fold` (each with its x86-64 twin) add the H1 member `host.memory` `on_demand` (ADR-480).
  - Windows: a vectored handler commits touched pages of reserved regions.
  - Linux: no code.
  - C2 = C1 on Windows.
- **Decisions taken autonomously (ADR-480, OI-70's ADR-D):**
  - The workspace's commit-on-touch, which `w_handler` gave the driver as hosted code, becomes a target-lowered member.
  - The driver's Linux declarations become H1 members with unchanged interfaces, and `host_open` picks its open by
    flags.
  - `win64-c` imports sit in a holder function guarded by `0 == 1`, because targets cannot reference them.
  - The Windows request is the request tool's output for the PE target.
  - Release 0056 takes two rotations, since the 0055 seeds cannot build a driver that calls H1 members.
- **Part 2 is ready but not committed.** Scratch: `D:\GitHub\scratch56\wp6\partB\`, holding `driver-d9.xax` and
  the D batches. Generators: `gen6m.py` (modes D1–D7, D9; D9 also defines the holder) and `applym.sh`.
  - On a scratch copy, the shared request built by C0 gave a Windows compiler that rebuilds itself byte-identically.
  - Apply part 2 after the first 0056 rotation. Regenerate the D batches against the then-current listing, because
    handles change.
  - In the same change, `rotate.sh build` must derive the Windows request with `request.sh` and a new
    `request-tool/x86_64-windows-pe-v1.target` (the PE target object as a file, 135 bytes of body), not with
    `generate.sh`.
  - Update `compiler/AGENTS.md`'s "The Windows seed's request comes from `windows/generator/generate.sh`".
- **Order chosen for the release:** finish every other ledger change first, rotate (rotation 1), then part 2 and
  rotation 2.
- **CI:** the scheduled full suite on `main` fails only on `test_mutated_stores_render_exactly` (#394). That is fixed
  on `release/0056` (ADR-477) and goes green when the release merges. A full run on `release/0056` was dispatched
  (run 49942030226) to confirm.
- **Next:** OI-70 WP7+ and the open OIs and issues, then release 0056 (two rotations).

## Verifier hardening on `release/0056` — 2026-12-17

This continues the section above.

- **Done (EXECUTED):** branch `verifier-hardening-0056` from `release/0056`. One driver ledger,
  `0056-verifier-hardening`, with evidence in `compiler/bootstrap/evolution/native/0056/README.md`. It has no x86-64
  twin: the function exists only in the driver.
- **CI:** run 49942030226 on `release/0056`. The gates passed. `full (windows x86-64)` fails only at "The generated
  Windows request is the released one", as expected until the rotation. The Linux full suite was still running.
- **Next:** rotation 1 of release 0056, then OI-70 WP6 part 2 and rotation 2 (section above).

## H1 record word fix on `release/0056` — 2026-12-17

- Rotation 1's full suite failed `test_random_programs`, `test_stack_bound` and Linux image tests. A bisection over the
  x86-64 store's 0056 transactions put the cause in `0056-h1-error-fold`: a stale word 11 in an ordinary system call
  record read as a `host.file` member code, so the fold was emitted after `exit_group` and other plain system calls.
- Fix: ledgers `0056-h1-record-word` (driver and x86-64 twin) clear word 11 of ordinary records in `soh2`; see
  `native/0056/README.md`. Decision: rotation 1 is rebuilt on this driver rather than released with the bug; the
  first rotation-1 attempt (branch `release-0056-rotation1` in the WSL clone) is discarded except for its scripts.

## Release 0056 rotation 1 — 2026-12-17

The first seed rotation of release 0056, from `release/0056` after #435 (ledger `0056-h1-record-word` last). All of
it EXECUTED on Windows 11 and WSL 2 (Ubuntu 24.04).

- Seeds: Linux `9bbf6242…` (24,065,540 bytes), Windows `adde019e…` (24,092,160 bytes). Both targets confirmed.
- Evidence: `evidence/run.sh` replayed 364 of 364 transactions from `7798c924`. Generation 1 is the fixed point, and
  `rotate.sh validate` holds every level (`validated 0056`). The SNAPSHOTS line is the reference resolver's snapshot
  of the request (`f323a015…`).
- V1 records: `bench_python_free_seed` and `bench_full_selfhost` pass with `XAX_REQUIRE_NATIVE=1`. The closure and
  x86-64 records are regenerated because 0056 changed the stores they bind.
- Fuzzing (records/0056.fuzz): 5,000 verifier inputs and 2,000 edit batches. The two findings are rejections on both
  sides with a different first rule, so none is open.
- Independent checker (records/0056.checker): driver, request, `bbc.xax` and the eight stdlib stores pass in
  container mode.
- BBC: `bbc.xax` and its request were rebuilt through the sixteen driver transactions. `bbc.exe` from the 0056
  Windows seed equals the 0055 one on 96 `bind` outputs and on BBC's four test executables. The BBC repository's pin
  moves at the final 0056 release, not now.
- Decision: a first attempt at this rotation was discarded. Its full suite exposed the `0056-h1-error-fold` bug that
  #435 fixes, so the seeds were rebuilt from the fixed driver.
- WP6 part 2 on these seeds (scratch, not committed): batches D1–D7 apply and build on both hosts. On Windows the
  whole part builds a compiler that rebuilds itself (C2 = C1, `723d3b6e…`), builds the 21 programs in
  `native/0056` and `bbc.exe` byte-identically, and has `rotate.sh`, `selfbuild.sh` and `compiler/AGENTS.md` moved to
  `request.sh` with `request-tool/x86_64-windows-pe-v1.target`. D9 breaks the Linux build: its import holder calls
  `win64-c` declarations behind `0 == 1`, and the Linux backend rejects them (`XAX.FOREIGN.ABI` /
  `NATIVE-FOREIGN-ABI`; `win64-c` is not owned on Linux, as in the reference). Without the holder's calls D9 builds
  on Linux. Part 2 waits for a way to put the Windows imports in the PE request only.
- Next: that holder design, then WP6 part 2 and rotation 2.

## OI-70 WP6 part 2 waits for a `member` batch form — 2026-12-17

- Release 0056 rotation 1 is merged (#436). A full CI run on `release/0056` was dispatched (run 50012894009).
- WP6 part 2 was rebuilt on the rotation 1 seeds (scratch `D:\GitHub\scratch56\wp6`: `rec2/` batches, `bis/` the
  intermediate drivers, `part2-scripts.patch` the `rotate.sh`, `selfbuild.sh` and `compiler/AGENTS.md` edits). The
  Windows part builds and rebuilds itself. The Linux build is rejected because of D9's import holder (ADR-481 (1)).
- Decision ADR-481: add a `member` batch line (edit engine, a new edit-record mutation), rotate (rotation 2), then
  land part 2 with the import declarations as module members and the `request.sh` switch, and rotate again for the
  release.
- Next: implement `member` in the edit engine (driver transaction; the Python `apply_reference` and the
  `test_xax_selfhost_edit` differential follow), docs/09 §16, then rotation 2.

## ADR-481 `member`: module members by batch — 2026-12-17

Release 0056, stacked on `release/0056` after #437. EXECUTED on Windows 11 with the rotation 1 seed.

- Ledger `0056-edit-member-1..3` (driver only; the request is rederived): the batch line `member @name|<CID>` and the
  edit record's MEMBER mutation (kind 10), as three wrappers (`@mtok`, `@mparse`, `@mrep`; ADR-481 Implementation).
  docs/09 §16 has the form and its rejections; `xax_selfhost_edit` has the reference (`MEMBER`) and
  `ReferenceTests.test_member` checks it.
- C1 (the pinned Windows seed's build of the candidate request) applies member records and batches to a small program
  store exactly as `apply_reference` does, and the results verify. The pinned seeds do not know `member` yet, so the
  native test of it lands with rotation 2, whose seeds do.
- Engine defect found on the way: a batch whose defined function calls a store function that the same batch rebuilds to
  call the definition back is a cycle, and the engine wrote the input store unchanged instead of rejecting it.
- Scratch (not committed): `D:\GitHub\scratch56\mem` (`genmem.py <listing> <out> <1|2|3>`, `chain.sh`, `t/` cases).
- Next: rotation 2 (`scratch56\rot`), then WP6 part 2 with the sixteen `win64-c` declarations as `member` lines.

## Release 0056 rotation 2 — 2026-12-17

The second seed rotation of release 0056, from `release/0056` after #438 (ledger `0056-edit-member-3` last), so that
the seeds know ADR-481's `member` line. All of it EXECUTED on Windows 11 and WSL 2 (Ubuntu 24.04). Its release label is
`0056-2`; `0056` stays rotation 1's record.

- Seeds: Linux `74e88048…` (24,160,404 bytes), Windows `2a89e6b5…` (24,187,392 bytes). Both targets confirmed.
- Evidence: `evidence/run.sh` replayed 367 of 367 transactions from `cee0275c`, and `rotate.sh validate` holds every
  level (`validated 0056-2`). The SNAPSHOTS line is the reference resolver's snapshot of the request (`f5adf60d…`).
- V1 records: `bench_python_free_seed` and `bench_full_selfhost` pass with `XAX_REQUIRE_NATIVE=1`. The closure (10,215 s)
  and x86-64 (1,723 s) records are regenerated, since the edit engine changed the driver they bind.
- Full suite on WSL 2: 1,729 passed, 387 skipped, 1 failed. The failure is
  `test_packed_activity_passes_the_official_tools`: `llvm-readelf` is not installed there, as in rotation 1 (NOT RUN,
  not a compiler result).
- `EditCommandTests.test_member` now runs the native `member` path on the pinned seed: by CID, by supplied index, a
  member the module already has, and the three rejections.
- Fuzzing, the independent checker and BBC run once, at the release rotation (rotation 3).
- WP6 part 2 on these seeds (branch `oi70-wp6-part2-members`, not yet a pull request): D1–D9 apply with `evolve.sh`,
  D9 adding the sixteen `win64-c` declarations as `member` lines. The compiler rebuilds itself on both hosts (Windows
  C2 = C1 `5e8db73c…`, Linux C2 = C1 `17f9dcd8…`), and the 21 `native/0056` stores build byte-identically to the
  rotation 2 seed's builds.
- Next: WP6 part 2 into `release/0056`, then rotation 3 (the release, with fuzzing, the checker and the BBC pin).

## OI-70 WP6 part 2: the driver on H1 members, the Windows request derived — 2026-12-17

Stacked on #442 (rotation 2). EXECUTED on Windows 11 and WSL 2 with the rotation 2 seeds.

- Ledgers `0056-wp6-D1`…`D9` (driver): `main` and the host functions call H1 members. D9 adds the sixteen `win64-c`
  PE imports as module members (`member` lines, ADR-481), not behind a holder.
- `rotate.sh`, `selfbuild.sh`, `compiler/AGENTS.md` and the daily Windows job use `request.sh` with the new
  `request-tool/x86_64-windows-pe-v1.target`. The daily job now finds the released confirmation through RELEASES; by
  file name, `0056-x86_64…` sorted after `0056-2-x86_64…`. The check that the Windows request is the released one moved
  from `test_windows_generator` to `test_request_tool`.
- C2 = C1 on both hosts (Windows `5e8db73c…`, Linux `17f9dcd8…`). The 21 `native/0056` stores build byte-identically
  to the rotation 2 seed. `evolve.sh check` passes. `test_the_windows_request_is_the_recorded_one` fails until
  rotation 3 confirms the new request.
- Scratch (not committed): `D:\GitHub\scratch56\wp6` (`gen6m.py`, `applym3.sh`, `rec3/`, `nc/` comparison).
- BBC cannot follow past `0056-edit-member-1`: the rebuilt store passes the driver's 1 GiB decoded-graph stream, and
  `verify`, `edit` and `resolve` decline (OI-70, "N7 follow-up"). `bbc.xax` stays at its rotation 1 state for 0056;
  the stream's capacity is a release of its own.
- Next: rotation 3 (`0056-3`, with fuzzing, the independent checker, and `bbc.exe` from the 0056-3 seed checked
  against 0055's), then release 0056 into `main` and the BBC pin; then the stream capacity release.

## Release 0056 rotation 3, the release rotation — 2026-12-17

The third and last seed rotation of release 0056, from `release/0056` after #448 (ledger `0056-wp6-D9` last). All of
it EXECUTED on Windows 11 and WSL 2 (Ubuntu 24.04). Release label `0056-3`.

- Seeds: Linux `17f9dcd8…` (24,161,124 bytes), Windows `5e8db73c…` (24,187,392 bytes), the builds WP6 part 2 was
  tested with. Both targets confirmed; the Windows confirmation derives its request with `request.sh` and the PE target.
- Evidence: `evidence/run.sh` replayed 375 of 375 transactions from `147e75f9`, and `rotate.sh validate` holds every
  level (`validated 0056-3`). The SNAPSHOTS line is the reference resolver's snapshot of the request (`ec981f04…`).
- V1 records pass with `XAX_REQUIRE_NATIVE=1`. The closure (8,001 s) and x86-64 (1,387 s) records are regenerated.
- Fuzzing (`records/0056-3.fuzz`): the same 5,000 verifier inputs and 2,000 edit batches as rotation 1 (the seed is
  the date) give the same outcomes: two findings that both sides reject with a different first rule, none open.
- Independent checker (`records/0056-3.checker`): driver, request, `bbc.xax` and the eight stdlib stores pass in
  container mode; 49 of 49 declared rejections are rejected.
- BBC: `bbc.xax` stays at rotation 1's store, since it cannot follow past `0056-edit-member-1` (#449). The 0056-3
  Windows seed builds `bbc.exe` `08ef4218…`, byte for byte rotation 1's, which rotation 1 checked against 0055.
- Full suite on WSL 2: 1,730 passed, 395 skipped, 1 failed (`test_packed_activity_passes_the_official_tools` needs
  `llvm-readelf`, not installed there; NOT RUN, not a compiler result).
- Next: release 0056 into `main` (one pull request), the BBC pin, then #449 (the decoded-graph stream capacity) as
  its own release, then OI-70 WP7+.

## Release 0057: the 2 GiB decoded-graph views (issue #449) — 2026-12-18

Release 0057 gives the driver's decoded-graph stream and its two sibling views 2 GiB, so BBC's store fits again
([ADR-484](XAX_DECISIONS.md#adr-484--the-decoded-graph-views-are-2-gib-issue-449-release-0057-2026-12-18)). One
rotation, from `release/0057` after #452 (ledger `0057-graph-stream-bounds-24` last). All of it EXECUTED on Windows 11
and WSL 2 (Ubuntu 24.04). Release label `0057`.

- Transactions: `0057-graph-stream-2gib` (the type, its `free` declaration, `main`, the type replace) and
  `0057-graph-stream-bounds-01` to `-24` (every bound on those views, in 406 functions; `-23` is `main`'s stream
  capacity, `-24` one cursor-plus-length guard found by probing). Batches stay under `DRIVER-FILE-CAPACITY` (8 MiB):
  the generator groups callers and callees into chains, callees defined first and replaced callers first.
- Seeds: Linux `bd2d3d70…` (24,161,130 bytes), Windows `ead142ec…` (24,187,392 bytes). Both targets confirmed.
- Evidence: `evidence/run.sh` replayed 400 of 400 transactions from `47f8cd90`, and `rotate.sh validate` holds every
  level (`validated 0057`).
- V1 records pass with `XAX_REQUIRE_NATIVE=1`. The closure (8,282 s) and x86-64 (1,387 s) records are regenerated.
- Fuzzing (`records/0057.fuzz`): 5,000 verifier inputs and 2,000 edit batches (the seed is the date): three
  findings that both sides reject with a different first rule, none open.
- Independent checker (`records/0057.checker`): driver, request, the new `bbc.xax` and the eight stdlib stores pass
  in container mode; 49 of 49 declared rejections are rejected.
- BBC follows (`compiler/integration/bfx/transactions/production_driver/native/README.md`, "Release 0057"): `bbc.exe`
  `3cbdc313…` matches 0056's on 96 of 96 `bind` outputs and BBC's four tests byte for byte.
- Full suite on WSL 2: 1,730 passed, 420 skipped, 1 failed (`test_packed_activity_passes_the_official_tools` needs
  `llvm-readelf`, not installed there; NOT RUN, not a compiler result).
- Decisions (agent calls under the owner's standing rule):
  - The edit snapshot limit (`DRIVER-SNAPSHOT-CAPACITY`, 81,920,000 bytes) stays: BBC's largest store is 78.25 MB,
    and the writer's batch region sits among other workspace regions, so moving it needs its own layout census.
  - Constants that also read 2^27 but bound other things stay (workspace offsets, masks, divisors, the 128 MiB view,
    `main`'s three header-word checks, six ambiguous compares). A kept bound can only make a larger input decline.
  - BBC skips `0056-wp6-D1` to `-D9`: they replace Linux declarations, the host function and the production entry's
    H1 form, none of which BBC holds or uses.
  - #439 to #441 merged into `main` on the owner's word; `release/0057` merged `main` before its status blocks.
- Open next: #445 (a Win64 call with stack arguments does not apply the callee's borrowed-view elision: the reference
  computes the call's machine results without `borrowed_view_returns`, `xax_x86_64.py` call lowering, so the native
  driver needs the same; a driver change, so its own release), #443, #444, #446, #447, then OI-70 WP7+.

## Release 0058: a frame-path call takes the result after a leading borrowed view (issue #445) — 2026-12-18

Release 0058 lifts ADR-379's limit: a Win64 call with stack arguments (the general backend's frame path) may now give
back a borrowed view before its machine result
([ADR-485](XAX_DECISIONS.md#adr-485--the-frame-path-takes-a-leading-borrowed-view-issue-445-release-0058-2026-12-18)).
One rotation, from `release/0058` (ledger `0058-frame-leading-borrow-x86-64` last). EXECUTED on Windows 11 and WSL 2
(Ubuntu 24.04). Release label `0058`.

- Transactions: `0058-frame-leading-borrow` (driver) and its x86-64 twin. Each defines `@cl_mach` (`fr_call`'s
  per-result machine test as a function), `@cl_borrow` (the first non-elided machine result, 2^32 to reject),
  `@fr_call` (its scan after the call starts from that result), `@own_keep` and `@fr_term` (a frame-path `ret`
  skips the function's own borrowed views), and replaces `fr_call` and `fr_term`. The reference does the same
  (`xax_x86_64.py`); `tests/test_native_frame_borrowed_returns.py` builds #445's program
  (`tests/fixtures/frame_leading_borrow.batch`), which exits 42 from both the reference and the 0058 seed.
- Seeds: Linux `a15ef14d…` (24,163,402 bytes), Windows `aef28711…` (24,189,440 bytes). Both targets confirmed. The
  0057 seed's build of the candidate differs from the candidate's self-build only in two driver functions that now
  return nothing in RAX where they returned their only (borrowed) view; the self-build is a fixed point.
- Evidence: `evidence/run.sh` replayed 402 of 402 transactions from `7958c003`; `rotate.sh validate` holds every level
  (`validated 0058`). V1 records pass with `XAX_REQUIRE_NATIVE=1`; the closure and x86-64 records are regenerated.
- Fuzzing (`records/0058.fuzz`): 5,000 verifier inputs and 2,000 edit batches: three findings where both sides reject
  with a different first rule, none open. Independent checker (`records/0058.checker`): driver, request, the new
  `bbc.xax` and the seven stdlib stores pass in container mode; 49 of 49 declared rejections are rejected.
- BBC follows (`compiler/integration/bfx/transactions/production_driver/native/README.md`, "Release 0058"): `bbc.exe`
  `5bae4de7…` matches 0057's on 132 of 132 `bind` outputs and BBC's four tests byte for byte.
- Full suite on WSL 2: 1,732 passed, 422 skipped, 1 failed (`test_packed_activity_passes_the_official_tools` needs
  `llvm-readelf`, not installed there; NOT RUN, not a compiler result).
- Decisions (agent calls under the owner's standing rule):
  - A call whose machine results are all elided views stays rejected (`NATIVE-CALL-ARITY`): nothing would take RAX.
  - The function's own borrowed map comes from the existing `borrowed` helper with the function's id, the same map
    the caller reads, so both sides agree by construction.
- Owner scope (2026-12-18, relayed): after #443, #444, #446 and #447, every row of safety tracking issue #358 is to
  reach Covered (plan in a #358 comment; issues #456 to #462; #462 needs an ADR amending `docs/SAFETY_SCOPE.md`).
  restricted-v1 stays in release 0070.
- Open next, as release 0059 (one rotation for all driver changes):
  - #444: a `windows-pe-subsystem-v1` carrier (an identity-only TARGET plus one byte, 2 GUI or 3 console). A wrapper
    `pe3` runs the current PE writer (`pe2`, ADR-479) and writes the byte into the image's Subsystem field;
    `PE-SUBSYS-UNIQUE` and `PE-SUBSYS-VALUE` under `XAX.WINDOWS.SUBSYSTEM`. A scratch generator exists; not applied.
  - #443 (Android service permission and the NotificationListenerService superclass), #446 (Win64 callbacks with
    state: needs a contract for how a callback reaches OS effects and program memory; ADR first), #447 (UTF-8/UTF-16
    in `xax.text`: a library store cannot gain a named export natively, so the edit engine needs a batch form for
    package build entries first), #455 (int32 CLEAR/ADD and `-io` forms, from BBC).

## Release 0059: PE subsystem, Android services, window procedures, UTF-16 text (issues #443, #444, #446, #447) — 2026-12-19

Release 0059 carries four owner-queued issues in one rotation, from `release/0059` (ledger `0059-wndproc-typing`
last). EXECUTED on Windows 11 and WSL 2 (Ubuntu 24.04). Release label `0059`.

- Changes (decisions in [`XAX_DECISIONS.md`](XAX_DECISIONS.md)):
  - #444 (PR #464, ADR-486): the `windows-pe-subsystem-v1` carrier sets the PE Subsystem field (2 GUI, 3 console).
  - #443 (PRs #465 and #466, ADR-487 and ADR-488): a declared Android service may extend
    `NotificationListenerService` and declares its bind permission.
  - #446 (PR #467, ADR-489): an XAX function may be a Win64 window procedure (`win64-c-effect` entry) and call
    `DefWindowProcA` and other OS functions. Registering an own window class is #468.
  - #447 (PR #469, ADR-490): `xax.text` gains `utf8_to_utf16` and `utf16_to_utf8` in WTF-8.
- Seeds: Linux `e7469401…` (24,231,498 bytes), Windows `6c569cfc…` (24,254,976 bytes). Both targets confirmed.
- Evidence: `evidence/run.sh` replayed 415 of 415 transactions from `421eb2ba`; `rotate.sh validate` holds every level
  (`validated 0059`). V1 records pass with `XAX_REQUIRE_NATIVE=1`; the closure and x86-64 records are regenerated.
- Fuzzing (`records/0059.fuzz`): 5,000 verifier inputs and 2,000 edit batches: three findings where both sides reject
  with a different first rule, none open. Independent checker (`records/0059.checker`): driver, request, the new
  `bbc.xax` and the seven stdlib stores pass in container mode; 49 of 49 declared rejections are rejected.
- BBC follows (`compiler/integration/bfx/transactions/production_driver/native/README.md`, "Release 0059"): all six
  driver transactions apply whole; `bbc.exe` `5865ff54…` matches 0058's on 132 of 132 `bind` outputs and BBC's four
  tests byte for byte.
- Full suite on WSL 2: 1,735 passed, 438 skipped, 1 failed (`test_packed_activity_passes_the_official_tools` needs
  `llvm-readelf` on `PATH`). Rerun with the NDK r28c `llvm-readelf` on `PATH`: that file's 2 tests pass.
- Process note: the first rotation attempt cloned a stale local `release/0059` (before #467 and #469) and was
  discarded unpushed; the rotation script now checks out and asserts the exact base commit.
- Open next:
  - Release 0060: #455 (int32 CLEAR/ADD and `-io` forms, from BBC), then the safety rows of #358 (#456 to #462;
    #462 needs an ADR amending `docs/SAFETY_SCOPE.md`). restricted-v1 stays in release 0070.
  - #468: `RegisterClassExA` with an XAX window procedure (a class-name pointer stored in a struct).
  - After this merges, BBC moves its pin to this release's commit.

## Release 0059 merged; release 0060 takes every open issue — 2026-12-19

Release 0059 merged into `main` (#470, `17b1c6dd`) and closed #443, #444, #446 and #447. Its records are signed with
the owner's key (#471, ADR-491). BBC pins it (BBC#35, `XAX_PIN.json`: Windows seed `6c569cfc…`, `bbc.exe`
`5865ff54…`); BBC#33 records BBC's int32 work as blocked on #455.

- Owner decision: release 0060 carries a fix for every open issue from #298 to #468. Branch `release/0060` starts from
  `main` (it holds #471); each issue lands by its own PR into it, and one rotation closes the release. After it
  merges, the owner signs its records (ADR-491).
- Why the issues were still open: the release 0055 status notes deferred #298–#301 and #333 to release 0056 and most
  of #348–#356 to "a later release"; releases 0056 to 0059 then took owner-set scopes (OI-70, #449, #445,
  #443/#444/#446/#447), and none was rescheduled. #455–#462 and #468 were filed on 2026-12-18 and 2026-12-19; #358's
  plan put #456–#462 after #443/#444/#446/#447, from release 0059 on.
- Open issues and what is left in each (each issue has a 2026-12-19 status note):

  | Issue | Left to do |
  |---|---|
  | #455 | int32 CLEAR and ADD lowering in profile `01` on `windows-x86_64` and `android-arm64`; int32 statuses for the `-io` callback forms. First, since BBC#15 waits on it |
  | #333, #338 | in-compiler use counters, then packed byte buffers, sized `VCAP` tables and region sizes, one sub-batch each with measured memory and time; #338 closes with #333 |
  | #349 | kernel `.checked` and `.sat` operations, signed division with a defined `MIN / -1`, flag-test lowering per target, the wrap-intended profile rule |
  | #352, #460 | rejection of unbounded stack under a bounded profile, runtime budget operands; compile-time fuel and memory limits in the build identity (OI-14) |
  | #350, #456 | thread and shared-memory model, race rejection, lock and channel library; loop and recursion bounds or a non-termination effect, progress contracts |
  | #351 | `secret` qualifier with `declassify`, constant-time profile with backend checks, speculation hardening |
  | #353 | a strict real-time profile in the verifier and a cycle bound per target |
  | #457, #458, #459, #461 | capabilities from entry grants; typestate protocols across calls and callbacks; cleanup, unwind and TLS contracts (OI-33); per-function translation validation on a stated subset |
  | #348, #356 | machine-checked core memory rules and a per-rule adversarial corpus; functional contracts. Target: covered within a stated, checked subset (#358 owner decision) |
  | #462 | an ADR amending `docs/SAFETY_SCOPE.md`, then its four rows |
  | #354 | closure record; independent checker semantic mode for object kinds 5 and 9. Signing is done (#471, ADR-491) |
  | #298–#301 | Windows `chains` walk, wasm/WASI, browser and GPU rows to R4, each with a benchmark declared in `XAX_BENCHMARKS.md` before its runs |
  | #468 | a sound way to give `WNDCLASSEXA.lpszClassName` a program string |
  | #358 | closes when every row is Covered |

- Next: #455 on `release/0060`, then the table's order. An issue larger than one release lands its largest sound piece
  with the reason recorded; none is dropped silently. restricted-v1 stays in release 0070 (ADR-470, OI-71).

## Release 0060 in progress: int32 folding, safety scope, closure record, window class — 2026-12-23

Interim record of the cloud session that continues release 0060. Nothing here is a validated release: no driver ledger
transaction, rotation or release record exists yet.

- Open pull requests, in merge order (each later branch includes the earlier ones, so merge from the top):

  | Pull request | Content | Left for its issue |
  |---|---|---|
  | [#475](https://github.com/MrxSiN/XAX/pull/475) | Ecosystem policy 2.0.0. Linked: [BBC#36](https://github.com/MrxSiN/BBC/pull/36), [XAX-MCP#16](https://github.com/MrxSiN/XAX-MCP/pull/16), [.github#1](https://github.com/MrxSiN/.github/pull/1) | - |
  | [#476](https://github.com/MrxSiN/XAX/pull/476) | ADR-493: the four out-of-scope domains get checkable subsets | #462: the libraries, packages and fixtures of the four rows |
  | [#477](https://github.com/MrxSiN/XAX/pull/477) | ADR-494: the closure record tool | #354: the independent checker's semantic mode for object kinds 5 and 9 |
  | [#478](https://github.com/MrxSiN/XAX/pull/478) | ADR-495: `WNDCLASSEXA.lpszClassName` from a program string | #468: the Windows run in `compiler/bootstrap/evolution/native/0060/README.md` |
  | [#479](https://github.com/MrxSiN/XAX/pull/479), with [BBC#37](https://github.com/MrxSiN/BBC/pull/37) | ADR-492: folded int32 records, int32 callback decisions (statuses 7 and 8) | #455: the Windows and phone runs in the pull request |

- Tested with XAX `e1920f9b` plus these branches, BBC `1999904f` plus BBC#36 and BBC#37, the release 0059 Linux seed.
  EXECUTED and MEASURED results are in each pull request and in
  `compiler/integration/bfx/int32_fold_evidence.json`. NOT RUN: anything on Windows or a phone. XAX-MCP needs no
  change for these.
- Decisions made by the agent under the owner's rule to decide: ADR-492 to ADR-495. The int32 callback failures got new
  statuses instead of reusing 4 and 5. Multiply loops stay loops in the int32 profile. `lpszClassName` needs no
  compiler change.
- In work on their own branches, not reviewed yet: `memory-tables` (#333, #338, the only holder of the production
  driver), `checked-arithmetic` (#349), `resource-bounds` (#352, #460), `chain-walk` (#298) and `checker-kinds` (#354).
  Except on `memory-tables`, their driver batches stay outside the ledger until they are applied in issue order.
- BBC's stores moved with #479, so the release's BBC rebuild starts from `bbc.xax` root `733f110f…` and
  `bbc_request.xax` root `ac8fa0e0…`. The driver batches of this release must follow there with `rebuild.sh`.
- Next: review and apply the branches above in the order #333, #349, #352/#460, then #350/#456 and the rest of the
  previous section's table; one rotation at the end. `confirm x86_64-windows-pe-v1` needs the owner's PC.

## Release 0060 paused: five pull requests merged, six work branches open — 2026-12-23

This section supersedes the previous one's pull request table and next step. Release 0060 is not validated: there is no
driver ledger transaction, rotation or release record yet.

- Merged into `release/0060` (`89b67323`): #475 to #479. Merged into `main`: BBC#36 and BBC#37 (`8fdf3bb`), XAX-MCP#16
  (`d308e79`), .github#1 (`719f40c`). XAX's Linux and Windows gates and XAX-MCP's jobs passed; BBC and .github have no
  pull request checks. The full suite is NOT RUN.
- Owner instruction: pull requests of this work are merged by the agent once their checks pass, in dependency order.
- Open work. Nothing here is reviewed, and no driver batch is in the ledger:

  | Issue | Branch | State | Next |
  |---|---|---|---|
  | #333, #338 | `memory-tables` (no commits) | A generator packs the byte-per-word buffer of state slot 222 eight bytes to a word; `a333/b1/pack.batch` exists and was never applied. NOT RUN: any memory or time measurement | Apply it to a driver copy, verify, self-build, measure; then the other sub-batches; ADR-496 and ADR-497 |
  | #349 | `checked-arithmetic` | ADR-498, specification text and the native oracle's operations 79 to 95 are committed. EXECUTED: the oracle passes its own edge checks at widths 1, 8, 16, 32 and 64. Fixtures are committed without a README entry | Finish the driver typing batches (`a349/apply.py`, 7 generated so far), then lowering |
  | #352, #460 | `resource-bounds` (no commits) | Hook point found; fixtures made in scratch | The stack rejection batch, then ADR-499 and ADR-500 |
  | #298 | `chain-walk` | The benchmark declaration is committed. Prototype of both passes as a patch of a scratch copy of the reference compiler (`a298/refcopy.diff`). Diagnostic of its programs under Wine, 34 runs in each of 3 or 4 placements, not evidence for a claim: median 155 ms as built, 146 ms with 4 links and rotation, 148 ms for the C twin | The native prefetch batch, then the rotation batch; ADR-501 |
  | #354 | `checker-kinds` | The checker reads object kinds 5 and 9. In random mutations it accepted nothing that `xaxc verify` rejects, but a directed case shows it accepts an operand from a block that does not dominate its use | Fix that case; ADR-502 with the exact claim |
  | - | `contract-owned-resources` (no commits) | Owner-approved verifier rule: a target contract can own a resource kind | ADR-503, then the native rule |

- The scratch generators, batches and notes named above are on branch `wip-0060-scratch`, folder `wip-0060`. That branch
  is never merged.
- NOT RUN, needs the owner's PC or phone: #455 (commands in #479), #468
  (`compiler/bootstrap/evolution/native/0060/README.md`), the closure tool on Windows, `confirm x86_64-windows-pe-v1`.
- Next: #333, since every other driver batch applies after it; then #349, #352/#460, the contract-owned rule, #298 and
  #354, then the rest of the table in the 2026-12-19 section.

## Release 0060 paused again: memory change and three assurance pull requests merged — 2026-12-23

This section supersedes the previous one's work table and next step. Release 0060 is not validated: it has one driver
transaction, no rotation and no release record.

- Merged into `release/0060` (`0c80c0a6`), each after its Linux and Windows gates passed:

  | Pull request | Content | Left open |
  |---|---|---|
  | [#481](https://github.com/MrxSiN/XAX/pull/481) | ADR-502: the independent checker's semantic mode, with real dominance | #354: the mode covers 2 of 297 stores |
  | [#482](https://github.com/MrxSiN/XAX/pull/482) | ADR-508, ADR-509, ADR-511: protocol, failure and rejection fixtures | #458, #459, #348; no automated test runs the `protocol-*` and `failure-*` stores |
  | [#483](https://github.com/MrxSiN/XAX/pull/483) | ADR-496, ADR-497, ledger `0060-packed-container`: about 103 MiB less peak memory in `build` | Nothing for #333 and #338 |
  | [#484](https://github.com/MrxSiN/XAX/pull/484) | ADR-505, ADR-507, ADR-513: capability report, `xax.crypto.ct`, channel, thermal gate, GPU fixtures | #457, #351, #462: verifier rules, devices |

- `test_the_windows_request_is_the_recorded_one` fails until the rotation records a new Windows request. The ledger
  replay from the release 0059 record passes (416 of 416, one entry replayed). The full replay and the full test suite
  are NOT RUN.
- Open work. Workers were stopped part way, so **nothing below is reviewed**, and no batch below is in the ledger.
  Results are the workers' own logs, on Linux x86-64:

  | Issue | Branch | State | Next |
  |---|---|---|---|
  | #349 | `checked-arithmetic` | Typing of operations 79 to 95: `b/00` to `b/06`, then `b2/00`, on the driver; `b-opt/00` to `04` on `xax_op_typing.xax`. EXECUTED: verify, a fixed-point self-build, 377 stores the same as the seed, the same verdicts as `add.wrap` on malformed shapes | The driver batches were made on the release 0059 driver: apply them to the merged one, and repeat the checks. Then lowering or a stated rejection on each target, and what the reference does with the operations (it rejects them, `GRAPH-OP-SUPPORTED`) |
  | #352, #460 | `resource-bounds` (no commits) | `stack.batch` on the merged driver, with fixtures for direct, indirect, callback and recursive calls. EXECUTED: C1 = C2; 377 stores the same as the seed | Finish the comparison on the large stores, commit the fixtures, write ADR-499 and ADR-500 |
  | - | `contract-owned-resources` (not pushed) | The native rule is written for the release 0059 driver; its final version has not been built | Move it to the current driver, run its checks, write ADR-503 |
  | #298 | `chain-walk` | Prefetch: `deep-drv.batch`, `deep-x86.batch`. Rotation, applied after it: `rot-drv.batch`, `rot-x86.batch`. EXECUTED: both reach a fixed point; the first changes none of 377 stores, the second 9, all of them tools; small matching and non-matching loops give the expected results. The timing under Wine is a single run and supports no claim | Time both as a diagnostic, land the rotation only if it gains, ADR-501, conformance item 43. The cited run needs the owner's PC |
  | #461, #350, #456, #353, #356 | `validation-models` | ADR-510, ADR-504, ADR-506, ADR-512 and `compiler/bootstrap/validate-tool`. EXECUTED: 188 compiled functions agree with the native oracle on x86-64 (96,256 cases) and on AArch64 under qemu | Review it. Decide whether the new 179-line `validate.sh` meets the language rule. Update the fixture count. The issues stay open; ADR-452 needs the owner |

- Not started: #299, #300, #301, #358. wasi-sdk and Emscripten are not installed. #299 may start with target-package
  operations only; #301 needs structured lowering in the driver.
- `docs/02_SEMANTIC_GRAPH.md` §7.2 says the entry block has no predecessor, but `xaxc verify` accepts one. Such programs
  built and ran correctly in 12 of 12 runs. The text or the verifier needs a decision (an ADR).
- The scratch files are on branch `wip-0060-scratch`, folder `wip-0060/session2` (its README lists them). That branch is
  never merged.
- NOT RUN, needs the owner's PC or phone: #455 (commands in #479), #468
  (`compiler/bootstrap/evolution/native/0060/README.md`), the closure tool on Windows, the #298 benchmark
  (`XAX_BENCHMARKS.md` §15.47 on `chain-walk`), `confirm x86_64-windows-pe-v1`.
- Next: one driver batch at a time, each with its request, ledger entry and pull request: #349, #352/#460, the
  contract-owned rule, #298. Then `validation-models` and the issues not started, the full suite, one rotation, the
  release pull request and BBC's pin pull request.

## Release 0060 paused a third time: fifteen pull requests merged, work moves to the owner's PC — 2026-12-24

This section supersedes the previous one's work table and next step. Release 0060 is not validated: it has no rotation
and no release record. Development continues on the owner's Windows PC, which can also run the Windows, browser and
phone steps.

- Merged into `release/0060` (`033d22d8`), each after its Linux and Windows gates passed:

  | Pull requests | Content |
  |---|---|
  | [#486](https://github.com/MrxSiN/XAX/pull/486), [#493](https://github.com/MrxSiN/XAX/pull/493) | #349: typing and lowering of the checked, saturating and signed-division operations (ADR-498) |
  | [#487](https://github.com/MrxSiN/XAX/pull/487) | #461, #350, #456, #353, #356: `validate-tool` and the models (ADR-504, ADR-506, ADR-510, ADR-512) |
  | [#488](https://github.com/MrxSiN/XAX/pull/488) | #352, #460: declared stack bounds, decoders bounded by input size (ADR-499, ADR-500) |
  | [#489](https://github.com/MrxSiN/XAX/pull/489) | Contract-owned resource types (ADR-503) |
  | [#490](https://github.com/MrxSiN/XAX/pull/490) | #298: a deeper prefetch on x86-64 (ADR-501) |
  | [#491](https://github.com/MrxSiN/XAX/pull/491), [#497](https://github.com/MrxSiN/XAX/pull/497) | #458: code pointers at foreign calls, callbacks and indirect calls (ADR-514) |
  | [#492](https://github.com/MrxSiN/XAX/pull/492) | #301: structured control flow in SPIR-V kernels (ADR-515) |
  | [#494](https://github.com/MrxSiN/XAX/pull/494) | JVM libraries with linear memory hold the class lock (ADR-516) |
  | [#495](https://github.com/MrxSiN/XAX/pull/495), [#496](https://github.com/MrxSiN/XAX/pull/496) | #472, #474, added by the owner: an executable store becomes a DLL (ADR-517); a WinRT delegate object (ADR-518) |
  | [#498](https://github.com/MrxSiN/XAX/pull/498), [#499](https://github.com/MrxSiN/XAX/pull/499) | Hash input of 256 MiB (ADR-520); a loop may start at the entry block (ADR-521) |

- Checks at #497: C1 = C2, and the ledger replay from the release 0059 record passes (459 of 459). The replay was not
  repeated after #498.
- The full Linux suite ran once, on `4bfe9f23`, before #498: 1707 passed, 10 failed, 520 skipped. Two failures were
  the 64 MiB hash limit, which #498 fixes. The others wait for the rotation, except the ledger replay, which needs
  the full git history and had a shallow clone. NOT RUN: the full suite on the current head.
- Open branches. No batch below is in the ledger:

  | Issue | Branch | State | Next |
  |---|---|---|---|
  | #299 | `wasm-workload` | ADR-519: `jsonmin` builds for WASI. Reviewed. EXECUTED on Linux x86-64: the six batches reproduce the reviewed driver, C1 = C2, 1,506 further inputs under Node equal `reference_jsonmin`, and of 454 stores only the five new fixtures differ. NOT RUN in the review: `verify` of the candidate driver and the repository's Wasm tests | A seventh batch: a foreign declaration with several machine results is rejected by name. Then `evolve.sh apply` for each batch, `check`, a replay, the pull request |
  | #300 | `browser-workload` (on `wasm-workload`) | Baseline pages in Rust and C, never built. The XAX page program is in scratch; its author's log says that the reference cases match in Chromium. Unreviewed | Review, commit the page store, ADR-522, declare `XAX_BENCHMARKS.md` §15.0f before any cited run |
  | #358 | - | Not started | Update the 36-row table and `docs/SAFETY_SCOPE.md`, last |

- The scratch files are on branch `wip-0060-scratch`, folder `wip-0060/session3` (its README lists them). That branch
  is never merged.
- The rotation changes these tests' expectations; adapt them without weakening them: `test_spirv_modules`, four cases
  of `test_jvm_jars` (class access flags and CRC), and the `two_returns` fault in `test_browser_pages` and
  `test_raw_images` once #299 has landed.
- NOT RUN, needs the owner's PC or phone: #455 (commands in #479); #468, #472 and #474
  (`compiler/bootstrap/evolution/native/0060/README.md`); the benchmarks of #298 (`XAX_BENCHMARKS.md` §15.47) and #299
  (§15.0e on `wasm-workload`); the closure tool on Windows; `confirm x86_64-windows-pe-v1`.
- Next: #299, #300, #358; then a check and update of all documentation; then an audit of every open issue against the
  finished code; the full suite; one rotation; the release pull request; BBC's pin pull request; a check of XAX-MCP.
  After the release, by the owner's order: the open items of `XAX_OPEN_ISSUES.md`, then the Python tools as native XAX.

## Release 0060 validated: the release pull request is open — 2026-12-25

This section supersedes the previous one's work table and next step. Release 0060 is validated: B0 to B6 hold in
`compiler/bootstrap/evidence/records/0060-2.record`. By the owner's order of 2026-12-25 the release
pull request merges to `main` when its checks pass; the owner signs the records afterwards (ADR-491).

- Landed in `release/0060` since the previous section:

  | Pull requests | Content |
  |---|---|
  | [#503](https://github.com/MrxSiN/XAX/pull/503), [#505](https://github.com/MrxSiN/XAX/pull/505) | #299: `jsonmin` builds for WASI, and its harness (ADR-519) |
  | [#504](https://github.com/MrxSiN/XAX/pull/504) | #300: the browser `jsonmin` page (ADR-522) |
  | [#507](https://github.com/MrxSiN/XAX/pull/507), [#508](https://github.com/MrxSiN/XAX/pull/508) | #301: the timing host and the fingerprint kernel; the results of the four declared runs |
  | [#509](https://github.com/MrxSiN/XAX/pull/509) | #348: a machine-checked model of the core memory rules in Lean 4 (ADR-524) |
  | [#510](https://github.com/MrxSiN/XAX/pull/510) | #356: the oracle checks a contract over all inputs of at most 16 bits (ADR-523) |
  | [#511](https://github.com/MrxSiN/XAX/pull/511) | Verifier hardening: ADR-514 also covers the signatures of exported functions |
  | [#513](https://github.com/MrxSiN/XAX/pull/513) | #512: `xaxc edit` applies definitions in any order and rejects an edit that cannot finish (ADR-432, amendment 1) |
  | [#501](https://github.com/MrxSiN/XAX/pull/501), [#506](https://github.com/MrxSiN/XAX/pull/506), [#514](https://github.com/MrxSiN/XAX/pull/514) | The Windows and phone runs; the documentation check |
  | [#515](https://github.com/MrxSiN/XAX/pull/515) | The first rotation: seeds and records |
  | [#516](https://github.com/MrxSiN/XAX/pull/516) | The channel and DMA types take the contract-owned flag (ADR-503) |
  | [#517](https://github.com/MrxSiN/XAX/pull/517) | The missing-member diagnostic of `xaxc edit`, rotation 2 with its records, BBC's driver |

- Two rotations. The full suite on the first rotation's seed failed two tests, which the earlier suite could not show
  because it ran on the 0059 seed. One test applied a cyclic edit that 0059 silently dropped; the test is corrected.
  The other was a wrong diagnostic: a record that names a member nobody holds was rejected as a cycle instead of
  `EDIT-REFERENCE-TARGET`. The ledger transaction `0060-edit-member-target` corrects it, and rotation 2 (`0060-2`) pins
  the result. Run the full suite on the candidate seed before `validate`.
- Seeds: Linux `fa509783…` (25,244,858 bytes), Windows `e782bfcd…` (25,245,696 bytes), driver `b1220b61…`. Both are
  confirmed, the Windows one natively on Windows.
- Checks (on rotation 2 unless a row says otherwise):

  | Check | Label | Result |
  |---|---|---|
  | Ledger replay, Linux | EXECUTED | 470 of 470 from genesis, in the recorded run (ADR-433 (2)) |
  | Ledger replay, Windows | EXECUTED | With rotation 1's compiler, 468 of 469 in the full run: `0059-pe-subsystem.batch` ended with an access violation while Windows reported low virtual memory. That transaction then gave its recorded result in 6 of 6 runs, and a second run replayed the 67 transactions since release 0058 without a failure. The run with rotation 2's compiler is in the release pull request |
  | Full Linux suite on the candidate | EXECUTED | 1743 passed, 490 skipped, 13 failed. All 13 needed the rotation's records and pass with them. On the final head: 1756 passed, 490 skipped, none failed |
  | RISC-V closure | EXECUTED | Emulated: 29 stores give the native verdicts and hashes, and generation 2 compiles the verifier |
  | Per-function validation (#461), `records/0060-2.validate` | EXECUTED | 188 of 188 functions on x86-64, and on AArch64 under qemu |
  | Fuzzing, `records/0060-2.fuzz` | EXECUTED | 5,000 stores and 2,000 batches, nothing open |
  | Independent Go checker, `records/0060-2.checker` | EXECUTED | Container pass for the driver, the request, BBC's driver and 13 of 13 library stores; semantic pass not qualified |
  | Structured SPIR-V modules of the evidence corpus (rotation 1) | EXECUTED | 72 of 72 launches on llvmpipe, a software device, equal the reference executor |

- The V2 corpus changed once, in a commit of its own: its three SPIR-V cases expect ADR-515's structured modules.
- The compiler's behaviour when Windows cannot commit memory (the access violation above) is not analyzed.
- Benchmarks (MEASURED, `XAX_BENCHMARKS.md` §15.49): no workload passes, so no replacement level changes. #298, #299,
  #300 and #301 stay open. By the owner's order they are the first work after this release, each to about 1.0x of its
  fastest baseline or its declared target: WASI `jsonmin` (2.67x), browser `jsonmin` (4.2x), the GPU kernel on the
  Radeon (3.5x) and on the RTX 3060 (1.00x, limited by the timestamps), Windows `chains` (0.99x, one of two runs passed).
- NOT RUN: real AArch64 or RISC-V hardware; the full test suite on Windows; BBC's int32 `jio` and `jni` forms on a phone.
- Next, in order:
  1. After the merge: BBC's pin pull request in the form of BBC#35, a check of XAX-MCP (pinned to 0057) and of
     `.github`.
  2. The five workloads above.
  3. #502 (two optimizer steps repeat whole-function work) and the other open issues.
  4. The open items of `XAX_OPEN_ISSUES.md`: check each and propose an order. OI-71 belongs to release 0070.
  5. The Python tools as native XAX.

## Release 0061 validated: the four slow workloads — 2026-12-25

This section supersedes the previous one's next steps 1 and 2. Release 0060 is on `main` (`8960ccc8`), and its pins are
merged in BBC (#38) and XAX-MCP (#17). Release 0061 is validated on `release/0061`: B0 to B6 hold in
`compiler/bootstrap/evidence/records/0061.record`. The owner merges the release pull request to `main` and signs the records.

- Landed in `release/0061`:

  | Pull request | Content |
  |---|---|
  | [#521](https://github.com/MrxSiN/XAX/pull/521) | #301: the GPU host times 256 dispatches in one sample |
  | [#522](https://github.com/MrxSiN/XAX/pull/522) | #299, #300: Wasm blocks and loops instead of one dispatch loop (ADR-525) |
  | [#523](https://github.com/MrxSiN/XAX/pull/523) | #301: SPIR-V loops written twice, with the checks tested once before the loop (ADR-526) |
  | [#524](https://github.com/MrxSiN/XAX/pull/524) | #298: placement of short loops in PE images (ADR-527); the declaration of the runs |
  | [#525](https://github.com/MrxSiN/XAX/pull/525) | The rotation: seeds, records, BBC's driver |

- Results (MEASURED, two runs each, [`XAX_BENCHMARKS.md` §15.51](XAX_BENCHMARKS.md#1551-results-of-the-runs-with-the-release-0061-compiler-measured-2026-12-25-issues-298-299-300-and-301)), as a ratio to the fastest baseline:

  | Workload | Release 0060 | Release 0061 | Leadership verdict |
  |---|---:|---:|---|
  | Windows `chains` | 0.985, 0.989 | 0.954, 0.956 | pass in both runs |
  | WASI `jsonmin` | 2.67, 2.66 | 1.009, 1.043 | not passed |
  | Browser `jsonmin` | 4.22, 4.20 | 1.115, 1.079 | not passed |
  | GPU kernel, Radeon | 3.61, 3.45 | 1.010, 1.014 | not passed |
  | GPU kernel, RTX 3060 | 1.00 (timestamp steps) | 1.042, 1.043 | not passed |

  No level changes: `windows-x86_64-pe` has a passing workload but lacks R5, and levels are cumulative.
- Seeds: Linux `2cfba12a…` (25,438,986 bytes), Windows `8490916f…` (25,543,680 bytes); both confirmed on their hosts.
- Checks:

  | Check | Label | Result |
  |---|---|---|
  | Ledger replay, Linux | EXECUTED | 475 of 475, from the checkpoint of release 0060 |
  | Full Linux suite on the candidate seed | EXECUTED | 1,751 passed, 495 skipped, 22 failed with subtests counted: 21 needed the rotation's records, one compared a PE image byte for byte with the reference and is corrected (ADR-527). The affected files were run again; the full suite was not |
  | Per-function validation, fuzzing, Go checker | EXECUTED | 188 of 188 on x86-64 and on emulated AArch64; nothing open; container pass, semantic pass not qualified |
  | BBC with the new driver (`bbc.exe` `212e53be…`) | EXECUTED | 186 of 186 Windows compiles run correctly; `bind` outputs equal release 0060's; compiled Windows programs differ in filler only |
  | XAX-MCP's gen9 server built with the new seed | EXECUTED | Snapshot equal; all 73,417 instructions equal, only filler differs. Its CI steps were not run with this seed |

- To run the suite on a candidate, validate the rotation in a scratch clone first: the tests read the last *validated* pin.
- NOT RUN: ledger replay on Windows; the full suite on Windows; Android programs on a phone; real AArch64 or RISC-V hardware; Firefox.
- Next, in order:
  1. After the release merge: BBC's pin pull request (form of BBC#38) and XAX-MCP's (form of XAX-MCP#17). Both need the
     merge commit on `main`.
  2. The rest of #300 (browser, 1.08x to 1.12x) and #301 (RTX 3060, 1.04x), if the owner wants a lead there.
  3. #502 and the other open issues, the open items of `XAX_OPEN_ISSUES.md`, then the Python tools as native XAX. OI-71
     belongs to release 0070.

## Release 0062 in progress — 2026-12-25

Release 0062 is open on `release/0062` (60dba204). Nothing is rotated and no release pull request exists. The pinned seed
is still 0061's. The owner moved restricted-v1 (#353, OI-71) from release 0070 into this release.

- Merged into `release/0062`:
  - #528: blocks are merged once and loops keep their own member list (#502). The compiler's build of itself takes
    50.86 s of user time instead of 89.77 s (MEASURED, 5 samples per arm, outputs identical).
  - #529: verifier comparison (#348, ADR-538), wider contract proofs (#356, ADR-534), protocol and actuator tests (#458,
    #462, ADR-537).
- In work, not pushed: driver batches for #349 (ADR-529), #456 and #460 (ADR-536), #457 (ADR-535), #519, #520, verifier
  hardening and ADR-528; a signature tool for #354 (ADR-533); a thread library for #350 (ADR-530). #351, #352 and #353 are
  unfinished.
- Checks still owed:

  | Check | Label |
  |---|---|
  | `test_xax_selfhost_evolution` with the #502 compiler | NOT RUN to the end: it timed out twice, with no failure seen |
  | Full suite on the candidate seed, Windows runs, rotation | NOT RUN |

- Next, in order:
  1. Finish #520, then rebase every batch onto one driver and commit the driver once, in one pull request.
  2. Finish #351, #352 and #353. The loop analysis of #456 goes in before #353.
  3. #299 to #301, the full suite on the candidate seed, the rotation and the release pull request.
  4. After the merge: the BBC and XAX-MCP pins. BBC#39 and XAX-MCP#18 (the 0061 pins) wait for the owner's merge.

## Release 0062: safety changes in the driver — 2026-12-25

Release 0062 is still open on `release/0062` (b21562ca). Nothing is rotated and no release pull request exists. The pinned
seed is still 0061's.

- Merged into `release/0062` since the section above: #531, #533 (#519), #532 (#354), #534 (#520, ADR-542), #536 (rotate
  tool test), #535 (#349), #537 (#456, #460), #538 (#457), #539 (#353).
- Open or pushed, to be merged in this order, one driver change each:

  | Branch | Content | State |
  |---|---|---|
  | `safety-352-int` | Stack bound for static AArch64 executables (#352, ADR-532) | #540, checks pending |
  | `entry-rules-int` | Verifier hardening at entries (ADR-541) | Pushed, no pull request |
  | `safety-351-int` | Secret bits values (#351, ADR-531) | Pushed, no pull request |
  | `safety-350` | Thread library (#350, ADR-530), no driver change | Reviewed, not pushed |
  | `wasm-0062` | One set test for a chain of equalities (#299, #300, ADR-543) | Pushed without its driver change; NOT reviewed |

- Checks, all on Linux x86-64 (WSL 2):

  | Check | Label |
  |---|---|
  | The compiler with every change up to `entry-rules-int` rebuilds itself to the same bytes (`66fda2f8…`) | EXECUTED |
  | Feature tests of #349, #352, #353, #456, #457 and #520 with the compiler up to `safety-352-int` | EXECUTED, all passed |
  | Driver `edit` and `verify` with `safety-351-int` | EXECUTED, accepted; its own C2 = C3 on that store by the worker only |
  | Suite with the candidate in the seed's place, up to `entry-rules-int` | Stopped at 201 test files. 7 files failed: 6 on release state, 1 on a verdict that ADR-541 changes |
  | Full suite on the final candidate, Windows runs, rotation | NOT RUN |

- With the rotation: `test_jvm_jars` needs its prepared change, `test_xax_foreign_boundary_verdicts` must expect
  `foreign-boundary-callback-machine-only` to be refused, and `full_selfhost_evidence.json` is regenerated.
- Next, in order:
  1. Merge the branches in the table; review #299 and #300 first.
  2. Finish the GPU change for #301. It was stopped before its compiler was built.
  3. Full suite on the candidate, rotation, benchmark runs on an idle PC, release pull request.
  4. After the merge: the BBC and XAX-MCP pins. BBC#39 and XAX-MCP#18 (the 0061 pins) wait for the owner's merge.
  5. Issue comments, the #358 table and #502.

## Release 0062: every safety row before the release — 2026-12-26

The owner decided on 2026-12-25 that release 0062 waits until every open issue is fixed and no row of #358 is partial or
missing; a missing design is part of the work. The rotation is paused. `release/0062` is at 4ab71692; the pinned seed is still 0061's.

- Merged since the section above: #540, #541, #542, #543 (#351), #544 (#299, #300), #545 (#350), #546, #548 (#547).
  The GPU change for #301 was tried and dropped.
- [ADR-544](XAX_DECISIONS.md#adr-544--what-covered-means-for-every-open-row-of-the-safety-audit-issue-358-release-0062-2026-12-25)
  sets the criterion of every open row and holds the designs that were missing. No row is covered by it.
- The work is split into packages on local branches `cover-<package>`, not pushed yet:

  | Package | Rows | Issues | ADR |
  |---|---|---|---|
  | `threads` | 7, 8 | #350, #456 | 545 |
  | `secrets` | 15, 23, 24 | #351 | 546 |
  | `bounds` | 5, 10, 34 | #352 | 547 |
  | `arith` | 4 | #349 | 548 |
  | `realtime` | 9 | #353, OI-71 | 549 |
  | `caps` | 11, 13, 14 | #457 | 550 |
  | `gpu` | 19, 20 | #462, #301 | 551 |
  | `devices` | 18, 25 | #462 | 552 |
  | `protocols` | 16, 17, 22, 33 | #458, #462 | 553 |
  | `contracts` | 26, 36 | #356, #460 | 554 |
  | `assurance` (not started) | 28, 30, 35 | #348, #354 | 555 |

- Next, in order:
  1. Review each package and merge it, one driver change per pull request.
  2. BBC's stores with the new driver changes, full suite on the final candidate, a new fuzz run, Windows runs, rotation.
  3. The declared runs of `XAX_BENCHMARKS.md` §15.53 on an idle PC (#299, #300).
  4. Release pull request, then the BBC and XAX-MCP pins. BBC#39 and XAX-MCP#18 wait for the owner's merge.
  5. Issue comments, the #358 table and #502.

## Release 0062 paused: safety packages started — 2026-12-26

Work stopped at the owner's request. `release/0062` is at f26dff40 (#549 merged); the pinned seed is still 0061's and nothing is
rotated. The plan, the packages and the order of the next steps are in the section above and still apply.

- Owner decisions: a recorded result, a win or not, is enough to close #299, #300 and #301. For #299 and #300 the declared
  runs of `XAX_BENCHMARKS.md` §15.53 are still needed; #301's are recorded in §15.51. BBC#15 and XAX-MCP#5 to #8 are not part
  of release 0062.
- State of the packages. None is finished or reviewed, and no driver batch exists yet:

  | Package | State |
  |---|---|
  | `threads` | Step 1 of 5 on `cover-threads`: agent states, a lock tied to its cell, a Windows form. NOT reviewed |
  | `protocols` | Step 1 of 4 in progress on `cover-protocols`: a suspended protocol. NOT reviewed, not finished |
  | `secrets`, `contracts`, `caps`, `devices`, `realtime`, `arith` | Designed; code started, nothing runs |
  | `gpu` | Launch library started; no result to cite |
  | `bounds` | Read only |
  | `assurance` | Not started |

- Fixed between packages: declaration tags are allocator 1, deallocator 2, stack need 3, time contract 4, progress class 5.
  `devices` owns the native board image (format 8) and target-operation lowering; `realtime` builds on them.
- Checks of the compiler with #547's fix, Linux x86-64 (WSL 2): C2 equals C3 (`ed3ea7c0…`), and 4,194 stores with an overlong count
  end without a hang, EXECUTED. Full suite, fuzz run, seeds and Windows runs on that compiler: NOT RUN.
- `rotate-0062` holds two commits for the rotation (JVM tests, declared benchmark runs); move them to the final release head.
- BBC's stores are carried up to `0062-request-bounds`. `0062-walk-counts` and every later driver change are still to do;
  `0062-aarch64-stack-bound` is left out on purpose, because it changes only the size report.

## Release 0062 paused again: first packages delivered — 2026-12-26

Work stopped at the owner's request. `release/0062` is at f7e11515 (#550 and #552 merged). The driver store, the ledger and the pinned
seed are unchanged since the section above, and nothing is rotated. The plan and order of the two sections above still apply.

- New owner instruction: every issue opened before the release is fixed in it. That adds
  [#551](https://github.com/MrxSiN/XAX/issues/551) (128-bit integer SIMD, the issue's proposed first set). It is not started and needs an ADR for the
  new operations. It starts after the open pull requests are merged. Look for new issues again before the rotation.
- Open pull requests into `release/0062`, reviewed, waiting for their checks: #553 (GPU launch library and Windows thermal gate, rows 19 and
  20), then #554 (suspended protocols, one declaration for two processes, two parsers; rows 16, 17 and 33). #554 contains #553.
- Packages. Every branch is local; "WIP" is an unreviewed commit of unfinished work:

  | Package | State | Next |
  |---|---|---|
  | `threads` | Step 1 merged (#552) | Generator for the spawn and join rules is written in part |
  | `protocols` | Steps 1 to 3 in #554. Step 4a (rejection fixtures for foreign edges) committed, tested by its author, NOT reviewed | Review 4a; import sites for every image kind (driver change) |
  | `gpu` | Finished, in #553 | None |
  | `secrets` | Step 1 (secret memory and results): the batch verifies and a compiler builds from it. WIP | Finish its tests, review |
  | `arith` | WebAssembly batch: verifies and a compiler builds from it. WIP | Finish its tests, then the other targets |
  | `bounds` | Step 1 (stack need of a foreign declaration): batch written. WIP | Reports for imports and AArch64, tests |
  | `realtime` | Batch 1 (time contract of a foreign declaration): a compiler builds from it. WIP | Tests, then the interrupt entry rules |
  | `caps` | Batch A (source, narrowing, return): written, in test. WIP | Finish A, then grants and imports |
  | `contracts` | Batch B1 (build forms 8 and 9): written | Check B1, then the evaluator |
  | `devices` | Reading the driver for the native board image | The board image batch; `realtime` waits for it |
  | `assurance` | Step 1 (a consumer refuses an older release; the checker reads every object kind). WIP | Finish step 1, then the Lean soundness proof |

- No row of #358 changed except through #553 and #554.
- NOT RUN: full suite, fuzz run, seeds, Windows seed runs and the declared runs for #299 and #300. BBC's stores still lack `0062-walk-counts` and later changes.

## Release 0062 paused: signature tool step landed, ten packages in work — 2026-12-26

Work stopped at the owner's request. `release/0062` is at 21598f5f (#553, #554, #555 and #556 merged). The driver store, the ledger and
the pinned seed are unchanged, and nothing is rotated. This section replaces the package table and the pull request list of the section
above; the rules and the order of the release steps in the sections above still apply.

- Merged elsewhere: BBC#39 and XAX-MCP#18 pin release 0061.
- Owner decision: BBC#15 is release 0063 work. Left of it: compiling `g29-main.bf`, about 1.27 million folded instructions
  ([OI-54](XAX_OPEN_ISSUES.md#oi-54--function-views-past-218-values-bbcs-hanoi--o0)), and a 32-bit x86 Windows DLL target
  ([ADR-441](XAX_DECISIONS.md#adr-441--no-32-bit-x86-windows-target-for-now-issue-269-2026-12-02)).
- Fixed numbers: ADR-556 is verifier hardening for the operands of platform table operations, ADR-557 is 128-bit integer SIMD
  ([#551](https://github.com/MrxSiN/XAX/issues/551)). Kernel operations 96 and up belong to SIMD.
- The first driver change to land is ADR-556, then the WebAssembly step of `arith`. One driver change per pull request.
- Packages. Every branch is local; "WIP" is an unreviewed commit of unfinished work:

  | Package | State | Next |
  |---|---|---|
  | `protocols` | ADR-556: the driver is being read, no batch yet. Step 4a (409bda76) reviewed, its tests pass | Write the ADR-556 batch; land it, then 4a; then import sites |
  | `arith` | Step 1, WebAssembly (6dddf679): reviewed, batch regenerated, tests pass with the new compiler and fail with the old one | Land it after ADR-556. Width gaps on x86-64 have a batch, not tested; then bare images, Android, JVM, SPIR-V and RISC-V rules |
  | `assurance` | Step 1 merged (#556): rows 30 and 35. A schema reference correction (2e24fffa) is committed, NOT reviewed | Row 28: the proof of the Lean checker; a count of repository functions in its subset was running |
  | `bounds` | Step 1a (stack need of a foreign declaration): batch, compiler, tests and documents written. WIP, NOT reviewed | Finish its checks, review; then the reports |
  | `contracts` | Batch B1 (build forms 8 and 9): verifies, a compiler builds from it, tests being written. WIP | Finish its tests, review; then the evaluator |
  | `caps` | Batch A: a compiler builds from it; a test failure was being traced. WIP | Finish A, then grants and imports |
  | `secrets` | Step 1: batch regenerated, compiler and tests not run on it. WIP | Build, test, review |
  | `threads` | Step 2 (spawn and join): a batch and a compiler exist, not tested | Test, review; then read shares |
  | `simd` | Step 1 (types and rules): design fixed, generator and tests in part. WIP | Finish the generator; draft ADR-557 |
  | `devices` | Generator of the board image batch in part | Finish the batch; the board part of `realtime` waits for it |
  | `realtime` | Not resumed; batch 1 as in the section above | Tests of batch 1 |
  | `gpu` | Finished (#553) | None |

- The independent checker's `read` mode runs over every committed store. A package that commits a new type form, build form or operation
  extends that decoder in the same change (`secrets`, `contracts`, `simd`).
- The pull request gate uses the pinned seed, so it skips the WebAssembly tests of `arith`; run them with the candidate compiler.
- NOT RUN: full suite, fuzz run, seeds, Windows seed runs and the declared runs for #299 and #300. BBC's stores still lack
  `0062-walk-counts` and later changes.
- Rows of #358: only 30 and 35 gained evidence, through #556. The table in the issue is not updated.

## Release 0062 paused: operand and view checks landed, ten packages restarted — 2026-12-26

Work stopped at the owner's request. `release/0062` is at be9a4961 and holds #557 to #561. The pinned seed is unchanged and nothing is
rotated. This section replaces the package table and the "first driver change" note of the section above; its rules, fixed numbers and
the order of the release steps still apply.

- Merged: #558 (schema reference), #559 (ADR-556, driver), #560 (ADR-558, view element types, driver), #561 (foreign-edge fixtures).
- Open: [#562](https://github.com/MrxSiN/XAX/pull/562), checked, saturating and signed integers on WebAssembly (ADR-548, driver). Its
  gate had not finished when this was written.
- ADR-558 is taken; the next free number is ADR-559.
- Base for every package batch: the driver of #562. A compiler built from it has C2 = C3 (sha256 `596263042df3…`). EXECUTED with it on
  Linux x86-64: `test_view_element_types`, `test_xax_foreign_edges`, `test_native_0062_operand_types` and `test_checked_arithmetic` pass.
- Packages. Every branch is local and every state below is a worker's report, NOT reviewed, except `protocols`. None is ready to land:

  | Package | State | Next |
  |---|---|---|
  | `bounds` | Step 1a (a758dc89): compiler C2 = C3, its 14 tests pass | Compare the committed stores, rerun two test files that lacked a path setting, review. Lands before `realtime` |
  | `realtime` | Batch 1 (b686b617), on top of `bounds`: C2 = C3, 26 restricted and 12 termination tests pass, 565 stores equal | Three large stores; two failures in the `bounds` test, one expected (tag 4 is now known), one not examined |
  | `caps` | Batch A (9d0f7bda): cause of the old failure found; 8 tests passed before the last change | Build the current batch, tests, store comparison |
  | `secrets` | Step 1 (90a1a09e): last fix (entry check in `lower`) not built | Build, tests, store comparison |
  | `threads` | Step 2 (85cf0f59): the batch applies; no compiler, tests never run | Build, tests, thread runs on Linux and Windows |
  | `contracts` | Batch B1 (5b0a050e): not regenerated on the new base; checker decoder written, not compiled | Regenerate, build, tests |
  | `simd` | Step 1 (54104203): design changed, vector load and store reuse operations 38 and 39; no current batch | Regenerate, build, tests, ADR-557 |
  | `devices` | Board image (71fd40ed): the batches apply and a compiler builds, but it still declines every board build | Find the remaining check, then compare with the reference writer |
  | `arith` | Widths 33 to 63 on x86-64: batch exists and MUST NOT land as it is; AArch64 Linux widths checked | Finish the x86-64 step, then the other targets |
  | `assurance` | Row 28 (8a05d7fd): soundness proof builds without `sorry`; of 4,400 functions 1,346 accepted, 0 rejected, 3,054 outside the subset | Restrict the count to stores that `verify` accepts, review; then direct calls |
  | `protocols` | Step 4a (409bda76): reviewed, landed as #561 | Import sites for every image kind (driver change) |

- Row 28 adds a release check written in Lean, while ADR-524 uses Lean for proofs only. That needs a recorded decision in ADR-555.
- NOT RUN: full suite, fuzz run, Windows seed runs, and the declared runs for #299 and #300. BBC's stores still lack `0062-walk-counts`
  and all later driver changes.
- The table in #358 is not updated.

## Release 0062 paused: APK signature fix landed, all packages on a new base — 2026-12-27

Work stopped at the owner's request. `release/0062` is at f021f696 and holds #562, #563, #565 and #566. The pinned seed is unchanged and
nothing is rotated. This section replaces the package table of the section above; its rules, fixed numbers and the order of the release
steps still apply.

- Merged: #562 (integer operations on WebAssembly, driver), #563 (handoff), #565 (the proved checker runs over the repository's stores).
- Merged: [#566](https://github.com/MrxSiN/XAX/pull/566), the fix of issue #564 (driver). `build-signed` in releases 0060 and 0061 writes a
  wrong content digest for an APK larger than 4 MiB. Both gates passed.
  NOT RUN: a signed build with the fixed Windows compiler, and the install on a phone.
- Base for every package batch: the driver of #566. The compiler built from it has C2 = C3 (sha256 `def500abea20…`). Every batch below was
  made on the driver of #562 and must be made again on this one.
- ADR-559 is taken by `links`; the next free number is ADR-560.
- Packages. Every branch is local. The states are the workers' reports; "reviewed" says what the coordinator checked:

  | Package | State | Next |
  |---|---|---|
  | `bounds` | Step 1a (c2d5a78f) reviewed; its batch is made again on the new base, the compiler build and store comparison had not finished. Step 1b (eb2fb45d): compiler C2 = C3, no test run | Finish the checks of 1a and land it, without the 1b commit; then the tests of 1b |
  | `realtime` | Batch 1 (b686b617), not touched this day | Make it again after `bounds` 1a lands |
  | `arith` | x86-64 widths 33 to 63 (28ef87c6): compiler C2 = C3, new test 5 of 5 | A second batch for element access widths, all widths and shapes, equal bytes for correct programs, existing tests, ADR-548 |
  | `links` | Verifier hardening (173b80e7, ADR-559): compiler C2 = C3, no test run with it | Tests, store comparison, review |
  | `contracts` | B1 (88751852): checks pass, generator reviewed. B2 (01da02cf): 64 tests pass, 5 fail | Land B1; then fix B2, then B3 |
  | `secrets` | Step 1 (85ee1c97): both requested changes made, 23 tests pass, 568 stores equal | Review and land; then the declassification list |
  | `caps` | Batch A (b1b57336): C2 = C3, 10 tests pass, 568 stores equal | Review and land; then batch B |
  | `threads` | Step 2 (13b9855c): a further operand rule is written, not run | Build, tests, review; then read shares, locks, row 8 |
  | `simd` | Step 1 (8414e177): the batches apply; no compiler kept, no test run | Build, tests, checker, store comparison |
  | `devices` | Board image (5dc3bd0f): a compiler builds, but every accepted board image still fails its test | Read the causes, compare with the reference writer, QEMU |
  | `assurance` | Row 28 step 2, direct calls (7ede407d): proof without `sorry`; of 4,297 functions 3,880 accepted, 0 rejected, 38 depend on an outside callee, 379 outside the subset | Review and land (no driver change) |
  | `protocols` | Not started: import sites for every image kind (driver change) | Start when a place is free |

- NOT RUN: full suite, fuzz run, Windows seed runs, and the declared runs for #299 and #300. BBC's stores still lack `0062-walk-counts`
  and all later driver changes.
- The table in #358 is not updated. Issue #564 has no comment yet.

## Release 0062 paused: stack needs landed, capability values and secret memory ready — 2026-12-30

Work stopped at the owner's request. `release/0062` is at 68835fca and holds #567, #569 and #570. The pinned seed is unchanged and nothing
is rotated. This section replaces the package table of the section above; its rules, fixed numbers and the order of the release steps still
apply.

- Merged: #567 (handoff), #569 (direct calls in the Lean model, no driver change), #570 (ADR-547, a foreign declaration states its stack
  need under the bounded-stack profile, driver).
- Open: [#571](https://github.com/MrxSiN/XAX/pull/571) (ADR-550, capability values, driver). Both gates passed; it is not merged.
- Ready to land after #571: `secrets` step 1 (ADR-546). Its batch is made on the driver of #571; EXECUTED on Linux x86-64: C2 = C3
  (`f67410a886bb…`), 26 tests of `test_xax_secret.py` and 15 related test files pass, 568 stores keep their verdict and record.
  `test_oi27_bootstrap_diversity` was skipped in that run and must run before the landing.
- Model verdicts (EXECUTED on the head of #569): of 4,298 functions 3,881 accepted, 0 rejected, 38 depend on an outside callee, 379 outside
  the subset. ADR-555 and the assurance README hold the run on the older base.
- New issue [#568](https://github.com/MrxSiN/XAX/issues/568): `xaxc edit` exits 0 and writes a store with a missing object. `verify` rejects
  that store. The fix belongs to this release (package `i568`). Issue #564 has its comment and stays open until the Windows build and the
  install have run.
- Base for every package batch: the driver of #571, compiler C2 = C3 (sha256 `13cf728f1a8e…`). Function identities moved with #570 and #571.
- ADR-560 is taken by `codeaddr`; the next free number is ADR-561.
- Packages. Every branch is local and every state is what the stopped workers left, NOT reviewed, except `secrets`:

  | Package | State | Next |
  |---|---|---|
  | `arith` | x86-64 widths 33 to 63 and element access widths (96beac6d): generator edited after its last compiler | Make the batch again, build, the whole test list, ADR-548 |
  | `links` | ADR-559 (c7f2cc6a): rule and fixtures written; generator edited after its last compiler | Make the batch again, build, tests, explain the 13 stores with another exit status and one failing related test |
  | `codeaddr` | ADR-560 (c3390112), verifier hardening: batch, documents and fixtures written; no compiler | Build, tests, store comparison |
  | `i568` | Cause found, batch and tests written (352d3079); no compiler, no test run | Build, tests, replay of committed batches, pins of the kept generators |
  | `threads` | Step 2 with the operand rule (f14917b6): C2 built, no test run | Tests, the named rejection on AArch64, Windows runs |
  | `contracts` | B1 alone on branch `contract-forms` (c776c6d8), compiler built; one test log shows 81 failures, not examined | Examine the log, then land B1; then B2 |
  | `secrets` | Step 1 reviewed (cea6895b), see above | Land; then the declassification list |
  | `caps` | Batch B (c629eff2): batch applies, no compiler | Build, tests; then the storage and network libraries |
  | `bounds` | Step 1b (02c1b0b0): compiler built, generator edited after it | The Windows DLL case, re-entry through exports, AArch64, tests |
  | `simd` | Step 1 (615fe58d): batches made again, no compiler | Build, tests, checker, store comparison |
  | `devices` | Board image (097004a6): image batch made again after new edits, no compiler | Frame batch, build, tests, QEMU |
  | `realtime`, `protocols` | Not touched this day | Start when a place is free; `realtime` can use #570 now |
  | `assurance` | Row 28 step 2 landed (#569) | Nothing until the release check |

- NOT RUN: full suite, fuzz run, Windows seed runs, and the declared runs for #299 and #300. BBC's stores still lack `0062-walk-counts`
  and all later driver changes.
- The table in #358 is not updated.

## Release 0062 paused: secret memory and contract profiles landed, view and capability checks next — 2026-12-30, evening

Work stopped at the owner's request. `release/0062` is at 7021b5f1 and holds #571, #572, #573 and #574. The pinned seed is unchanged and
nothing is rotated. This section replaces the package table of the section above; its rules, fixed numbers and the order of the release
steps still apply.

- Merged: #571 (ADR-550, capability values, driver), #572 (handoff), #573 (ADR-546 step 1, secret memory and results, driver) and
  [#574](https://github.com/MrxSiN/XAX/pull/574) (ADR-554 step 1, contract profiles, driver). `test_oi27_bootstrap_diversity`, skipped
  before, ran for #573 with Go on the path: 14 passed.
- Base for every package batch: the driver of #574, compiler C2 = C3 (sha256 `c8634bcc9059…`). Every batch below except `links` and
  `contracts` B2 was made on the driver of #573 and must be made again.
- The next free ADR number is ADR-561; `i568` amends ADR-432 and takes none.
- Packages. Every branch is local. The states are the stopped workers' reports; "reviewed" says what the coordinator checked:

  | Package | State | Next |
  |---|---|---|
  | `links` | ADR-559 (a38cf232) reviewed. Tests pass and 14 of 591 stores differ, all of them its own new fixtures. The generator got one more change in review; the rebuild on the new base stopped at C1 | Build, tests, store comparison, a fixture for a long identity; land first |
  | `caps` | Batch B (0047acfc) reviewed: C2 = C3, tests pass, 568 stores equal. Storage library `xax.fs.dir` written (88b74b67, WIP): its harness passes on x86-64 and on AArch64 under qemu-user, an emulator; its tests are NOT RUN | Make B again after `links`, land it; then the library tests, then `xax.net.tcp` |
  | `arith` | x86-64 widths 33 to 63 and element access widths (b86afc6b): C2 = C3; the value, shape and equal-bytes runs at the tested widths pass | The interrupted related tests, store comparison, ADR-548, review; then land |
  | `codeaddr` | ADR-560 (b4d2c277): C2 = C3; store comparison interrupted, so far only its own fixtures differ | Finish the comparison and the related tests, review; then land |
  | `i568` | Fix for issue #568 widened to deeper shapes (6a70f012): C2 built | Reproduction, tests, replay of committed batches, pins of the kept generators |
  | `threads` | Step 2 (53a1e50c): the generator changed after the last test run, C1 only. One committed store got another record in that run | Build, tests, explain that store, Windows runs |
  | `bounds` | Step 1b (9728b8a7): 21 bounded-stack tests pass with C1, C2 built | C2 = C3, store comparison, ADR-547 evidence, review |
  | `contracts` | B2, the evaluator (a79b698a): batch made on the new base, C1 only | Trap terminator case, four x86-64 width cases, tests |
  | `secrets` | Step 2, the declassification list and policy (4c519d94, WIP): C1 only | Build, tests, documents |
  | `simd` | Step 1 (e8eaf09f, WIP): faults of the last candidate corrected in the generator, no candidate built since | Batches, build, tests, store comparison |
  | `devices` | Board image (ad84338b): image and frame joined in one batch that verifies, C1 only | Why accepted board images fail their test, C2 = C3, QEMU |
  | `realtime`, `protocols` | Not touched | Start when a place is free; `realtime` can use #570 |
  | `assurance` | Nothing open | The release check |

- `test_full_selfhost_status` fails on the head of the release branch: its recorded hash is not that of the committed driver. The gates do
  not run it. Settle it before the full suite.
- `links`: a function that receives a lend entry and lends its view is refused unless it names the entry's view pointer type (ADR-559,
  limits). No committed store is affected; a later step may lift it.
- NOT RUN: full suite, fuzz run, Windows seed runs, the signed APK over 4 MiB and its install (#564), and the declared runs for #299 and
  #300. BBC's stores still lack `0062-walk-counts` and all later driver changes. The table in #358 is not updated.

## Release 0062 paused: lend entry uses landed, capability imports in review, two libraries and four packages near landing — 2026-12-31

Work stopped at the owner's request. `release/0062` is at 61a681ba and holds #575 and
[#576](https://github.com/MrxSiN/XAX/pull/576). The pinned seed is unchanged and nothing is rotated. This section replaces the package table
of the section above; its rules, fixed numbers and the order of the release steps still apply.

- Merged: #576 (ADR-559, uses of a lend entry value, driver). It was merged while its Linux gate still ran; the gate passed afterwards on the
  same commit.
- Open: [#577](https://github.com/MrxSiN/XAX/pull/577) (ADR-550, second part: a capability for foreign calls, system calls and unsafe code,
  driver). EXECUTED on Linux x86-64: C2 = C3 (`7c449ee10529…`), the capability tests and six related test files pass, 592 stores keep their
  verdict and record. Its gates had not finished. Merge it first.
- Base for every package batch: the driver of #577, compiler sha256 `7c449ee10529…`. The batches below were made on the driver of #574 unless
  the table says otherwise and must be made again at landing.
- The next free ADR number is ADR-561.
- Packages. Every branch is local. The states are the stopped workers' results; "reviewed" says what the coordinator checked:

  | Package | State | Next |
  |---|---|---|
  | `caps` | Libraries `xax.fs.dir` and `xax.net.tcp` (c5d59d23) reviewed, no driver change: tests pass on x86-64 and, where the README says so, for AArch64 under qemu-user, an emulator | Land both after #577. Then: the AArch64 backend declines two declarations of one symbol with different signatures |
  | `arith` | Second step of ADR-548 (57af19dd): C2 = C3, 568 stores equal, value and shape runs on x86-64 pass, 17 related test files pass | Rest of the related tests, AArch64 and Windows runs, evidence text, review; land |
  | `codeaddr` | ADR-560 (2d868dfb): C2 = C3 also on the driver of #576; only its own new fixtures differ, 32 related test files pass, 175 XAX-MCP stores equal | Evidence text, review; land |
  | `bounds` | Step 1b (306e68e0) reviewed: imports with a stated stack need count in the x86-64 stack bound; 23 tests pass, 568 stores equal | Land. Then the budget profile: designed, no code |
  | `threads` | Step 2 (9745317d): spawn and join with a moved view; 122 cases, 568 stores equal, 200 native Windows runs of each of five programs | Review of the text, land. Then read shares |
  | `i568` | Fix for issue #568 narrowed after its fuzz run found a wrong result in the first version (69874f13, WIP): C1 only | Build, tests, fuzz, replay of committed batches |
  | `contracts` | B2, the evaluator (d70a44d2, WIP): a fault in reading graphs with values of 128 or more is corrected in the generator, not built | Build, tests, store comparison, documents |
  | `secrets` | Step 2 (6e307429, WIP): a first version passed 17 related test files; the generator changed after it | Build, tests, store comparison, review |
  | `simd` | Step 1 (05edc1ee, WIP): C2 = C3 and the rejections work, but programs that use a vector operation are declined | Find the cause; tests, checker, store comparison. It lands as four batches in order |
  | `devices` | Board image (bc0eb5dd, WIP): the generator changed after the last build | Build, tests, QEMU |
  | `realtime`, `protocols` | Not touched | Start when a place is free |

- `test_full_selfhost_status`: settled. Its record describes the released seed and its driver and is written again after a rotation
  (`benchmarks/bench_full_selfhost.py`), so the hash differs on every release branch until then. It is an expected failure in the suite
  before the rotation, and must pass after it.
- `test_xax_selfhost_general_build` runs the pinned seed. Its `set-test` case (ADR-543) fails with the 0061 seed and passes with the
  candidate in the seed's place (EXECUTED).
- No new open issue on GitHub since #568. XAX-MCP and BBC are unchanged; their pins follow the release.
- NOT RUN: full suite, fuzz run, Windows seed runs, the signed APK over 4 MiB and its install (#564), and the declared runs for #299 and
  #300. BBC's stores still lack `0062-walk-counts` and all later driver changes. The table in #358 is not updated.

## Release 0062 paused: capability imports and two libraries landed, seven driver steps queued — 2026-12-31, afternoon

Work stopped at the owner's request. `release/0062` is at 19fc55d5 and holds #577, #578, #579 and #580. The pinned seed is unchanged and
nothing is rotated. This section replaces the package table of the section above; its rules, fixed numbers and the order of the release
steps still apply.

- Merged, each with both gates green: #577 (ADR-550, second part, driver), #578 (handoff),
  [#579](https://github.com/MrxSiN/XAX/pull/579) (libraries `xax.fs.dir` and `xax.net.tcp`, and the corrected limits sentence of ADR-550) and
  [#580](https://github.com/MrxSiN/XAX/pull/580) (protocol and parser tests take a chosen compiler). No pull request but the one of this
  section is open.
- Base for every package batch: the driver of #577, compiler sha256 `7c449ee10529…`. The driver has not moved since.
- The next free ADR number is ADR-561.
- Driver steps to land, in this order, one pull request each. "Reviewed" says what the coordinator read; results are the workers' unless
  marked otherwise, and each batch is made and tested again on the base of its turn:

  | Step | State | Left |
  |---|---|---|
  | 1. `arith`, ADR-548 second step (45c60d37) | C2 = C3 (`afdaa133e619…`), 592 stores equal, 20 related test files pass | Ledger replay (stopped, no result), Windows images (built, no result recorded), AArch64 access widths, evidence text, review |
  | 2. `codeaddr`, ADR-560 (2d868dfb) | Text reviewed; tested on the driver of #576 | Build and tests on the base after step 1, evidence row |
  | 3. `bounds` 1b (306e68e0) | Reviewed | Build and tests |
  | 4. `threads` step 2, ADR-545 (9745317d) | Text reviewed; tested on the driver of #574 | Build and tests, evidence row |
  | 5. `secrets` step 2, ADR-546 (6f36e271) | Reviewed. C2 = C3 (`fa9b48ce8dbb…`), 22 related test files pass, 592 stores equal: the closure record lists declassifications, `xax-no-declassify-v1` forbids them | Make again and land |
  | 6. `contracts` B2, ADR-554 amendment 1 (88a2ff1f) | Reviewed. C2 = C3 (`aa6715be9e90…`), 25 evaluator and 47 contract tests pass, 592 stores equal | Make again and land |
  | 7. `caps`, AArch64 (dc7af286 alone) | Reviewed. C2 = C3 (`0491d048fad1…`), 596 stores equal: two declarations of one symbol with different signatures build. AArch64 runs under qemu-user, an emulator; C imports on AArch64 NOT RUN (no glibc) | Make again and land |

- Packages in work. Every branch is local, and what follows is unreviewed:

  | Package | State | Next |
  |---|---|---|
  | `i568` (7fc8b769) | A build with C2 = C3 passed 151 edit tests and failed 1, `test_a_definition_keeps_being_the_object_beside_a_replaced_and_rebuilt_callee`. The generator was changed after it; not built | Build, tests, fuzz, replay, store comparison |
  | `devices` (1a3fb019) | Board image: C2 = C3 (`bd0759fc07bb…`), 4 board tests and 16 related test files pass, 592 stores with equal exit status; QEMU is an emulator | Check that every asked case is there, compare records, evidence text, review |
  | `simd` (443ba5c2) | Four batches made again, C2 = C3 (`6ae25c24eb4c…`). Programs with a vector operation are still declined; the cause is not found | The cause, tests, checker, store comparison |
  | `threads` step 3 | Read shares: design written, batch and C2 made | C2 = C3, tests, Windows runs |
  | `secrets` step 3 | Constant-time profile: design written, batch and C2 made | C2 = C3, tests, traces |
  | `bounds` step 2 | Budget profile: design refined, library stores written | The rule's batch, tests |
  | `contracts` B3 | Contracts on all inputs, run-time checks and an evidence record (row 36): started, no code | Design check, code |
  | `protocols` part B | Import sites for every image kind (row 22): a native tool that reads the finished image is begun. Its check script used 23 GB of memory and was stopped | Find out why, survey of the image kinds |
  | `links` | Accepting a callee that lends a view it received: three probe stores, no batch | Reproduction, fix |
  | `realtime` | Not touched | Waits for the board image of `devices` |

- Rows of #358: the workers judge 16, 17 and 33 met by what is landed, and 26 met for integer functions once B2 lands. Check each against
  ADR-544 before the table is changed. Row 22 and row 36 are open.
- `test_full_selfhost_status` is still expected to fail until the rotation.
- No new open issue since #568. BBC and XAX-MCP are unchanged and level with their `main`; their pins follow the release.
- NOT RUN: full suite, fuzz run, Windows seed runs, the signed APK over 4 MiB and its install (#564), and the declared runs for #299 and
  #300. BBC's stores still lack `0062-walk-counts` and all later driver changes. The table in #358 is not updated.

## Release 0062 paused: integer widths in review, three more packages reviewed, landing queue prepared — 2026-12-31, evening

Work stopped at the owner's request. `release/0062` is at 0d19b6f5 and holds #581 and
[#582](https://github.com/MrxSiN/XAX/pull/582) (a tool that lists the imports of every image kind; no driver change). The pinned seed is
unchanged and nothing is rotated. This section replaces both tables of the section above; its rules, fixed numbers and the order of the
release steps still apply.

- Open: [#583](https://github.com/MrxSiN/XAX/pull/583) (ADR-548 second step, driver). Its gates were still running. The driver it commits is
  the one that was tested: C2 = C3 (`afdaa133e619…`).
- Base for the next driver step: the driver of #583 with that compiler. The next free ADR number is ADR-561.
- Driver steps to land, in this order, one pull request each. Results are the workers' unless marked otherwise. Each batch is made and
  tested again on the base of its turn, and its ADR evidence is written from that run:

  | Step | State | Left |
  |---|---|---|
  | 1. `arith`, ADR-548 second step | Reviewed; #583 | Merge when both gates are green |
  | 2. `codeaddr`, ADR-560 (4c86cd26, WIP) | Made on the driver of step 1 by the coordinator, EXECUTED: C2 = C3 (`fb961db2981a…`), the 15 listed test files pass after two expectations changed, 591 of 592 stores equal; the other one is still rejected, by another rule | Evidence row, land |
  | 3. `bounds` 1b (306e68e0) | Reviewed; batch made on the driver of step 2 and verified | Build, tests, store comparison |
  | 4. `threads` step 2, ADR-545 (9745317d) | Text reviewed; generator moved to the new base, not run to the end | Batch, build, tests, evidence row |
  | 5. `secrets` step 2, ADR-546 (6f36e271) | Reviewed | Make again and land |
  | 6. `contracts` B2, ADR-554 amendment 1 (88a2ff1f) | Reviewed | Make again and land |
  | 7. `caps`, AArch64 (dc7af286 alone) | Reviewed | Make again and land |
  | 8. `threads` step 3, read shares (761ee988) | Reviewed. C2 = C3 (`f4e768d374ed…`), 127 share cases pass on Linux and Windows x86-64, 592 stores equal | Make again after step 4 and land |
  | 9. `secrets` step 3, constant-time profile (61214f2b) | Reviewed. C2 = C3 (`eecf78d8a9a1…`), traces equal over five inputs on x86-64 and on AArch64 under an emulator, both negative controls differ, 596 stores equal | Make again after step 5 and land |

- Packages in work. Every branch is local, and what follows is unreviewed:

  | Package | State | Next |
  |---|---|---|
  | `arith`, other targets | Not started | Operations 79 to 95 against every general target (row 4), then the gaps |
  | `i568` (a2e1c7b1, WIP) | A new batch is made, not built | Build, tests, fuzz, replay of committed batches, store comparison, amendment of ADR-432 |
  | `devices` (bead6623, WIP) | Board image, an actuator library and its test; the last log has 10 tests passing, under QEMU, an emulator | Compare records, evidence text, review |
  | `contracts` B3 (f45d746a, WIP) | Contracts proved on all inputs (row 36, points 1 and 3): 21 proof tests and 71 contract tests pass | Store comparison, evidence, review; then points 2 and 4 |
  | `links` (8efef072, WIP) | A batch that accepts a callee that lends a view it received, a compiler and new fixtures | C3, tests, store comparison, ADR text, review |
  | `simd` (443ba5c2) | A probable cause for the declined vector programs is found and patched; not confirmed by a run | Build, vector tests, checker, store comparison; four batches in order |
  | `bounds` step 2 (fddff44b, WIP) | Budget profile: batch and C1 made, test file written | C2 = C3, tests, review |
  | `secrets` step 4 | Speculation: design decided, no code | The masking pass, listing test, cost |
  | `threads` step 4 | Locks (row 7), then row 8: ordered, no code | Design, code |
  | `protocols`, import sites | Row 22, second part: ordered, no commit | Sites from the snapshot, checked against the image's import list |
  | `realtime` | Not touched | Waits for the board image of `devices` |

- Rows of #358: the coordinator read the decision text and recorded runs of 16, 17 and 33 against ADR-544 and judges them met (not run
  again). 26 waits for `contracts` B2. 4, 7, 8, 15, 22, 23, 24 and 36 are open.
- The full ledger replay was not finished for `arith`: a replay from the 0061 record passed 501 of 501 entries, of which 475 rest on that
  record. The full replay runs once for the release (ADR-433).
- `test_full_selfhost_status` is still expected to fail until the rotation.
- No new open issue since #568. BBC and XAX-MCP are unchanged and level with their `main`; their pins follow the release.
- NOT RUN: full suite, fuzz run, Windows seed runs, the signed APK over 4 MiB and its install (#564), and the declared runs for #299 and
  #300. BBC's stores still lack `0062-walk-counts` and all later driver changes. The table in #358 is not updated.

## Release 0062 paused: three more driver steps landed, one in review, three tested in part — 2027-01-01, night

Work stopped at the owner's request. `release/0062` is at 46790643 and holds #583 to #587. The pinned seed is unchanged and nothing is
rotated. This section replaces both tables of the section above; its rules, fixed numbers and the order of the release steps still apply.

- Merged since the section above, each with both gates green: #583 (ADR-548, second step), #584 (handoff),
  [#585](https://github.com/MrxSiN/XAX/pull/585) (ADR-560), [#586](https://github.com/MrxSiN/XAX/pull/586) (ADR-547, size report) and
  [#587](https://github.com/MrxSiN/XAX/pull/587) (ADR-545, second step).
- Open: [#588](https://github.com/MrxSiN/XAX/pull/588) (ADR-546, second step, driver). Its gates were still running. The driver it commits
  is the one that was tested: C2 = C3 (`00e894cb1a30…`), 616 stores equal.
- Base for package batches: the driver of #587, compiler `ddf0fc3c7699…`; after #588 the driver of #588. The next free ADR number is ADR-561.
- Driver steps to land, in this order. All four drivers are made one on the other and verified. Results are the coordinator's, EXECUTED:

  | Step | State | Left |
  |---|---|---|
  | 1. `contracts` B2, ADR-554 amendment 1 | C2 = C3 (`3f3f316ec60a…`), 14 of 15 test files pass, 616 stores equal | `test_native_large_image.py` (stopped, no result), land |
  | 2. `caps`, AArch64 | C2 built, 9 of 19 test files pass | C3, the other test files, store comparison, land |
  | 3. `threads` step 3, read shares | C2 = C3 (`4e2cabda8adc…`), 16 test files pass; `test_native_contracts.py` in the version of step 1 | Store comparison, land |
  | 4. `secrets` step 3, constant-time profile | C2 built, 4 of 16 test files pass | C3, the other test files, store comparison, land |

- Packages in work. Every branch is local, and what follows is unreviewed:

  | Package | State | Next |
  |---|---|---|
  | `i568` (b31f7d10, WIP) | A build failed edit tests; the generator was changed after it and a new batch is verified, not built | Build, tests, fuzz, replay, store comparison |
  | `devices` (b5cf576b, WIP) | Board image: C2 = C3 (`d48f6406a94f…`), 11 tests pass, under QEMU, an emulator | Store comparison, evidence text, review |
  | `contracts` B3 (012f9967, WIP) | C2 = C3, 28 proof tests and 71 contract and evaluator tests pass | One record that differs in the store comparison, the rest of the comparison, review; then points 2 and 4 of row 36 |
  | `links` (507b9fc8, WIP) | C2 = C3 (`b72a05271ac6…`), related test files pass, new fixtures | The rest of the store comparison, evidence text, review |
  | `bounds` step 2 (29b0e1d2, WIP) | Budget profile: C2 built | C3, tests, store comparison, review |
  | `simd` (a259cdc8) | The generator stops on an anchor that moved; the cause of the declined vector programs is not confirmed | Anchor, cause, tests |
  | `secrets` step 4 (96a7345c) | Speculation: conditional moves in the backends decided; a generator is begun, nothing built | Code, listing test, cost |
  | `threads` step 4 (266899d5) | Locks: design written, not implemented | Review of the design, code; then row 8 |
  | `protocols` (6a26aeeb, WIP) | Import sites for row 22: closure tool, tests and documents; 45 tests pass | Make the closure stores again on top of #588, sweep, review |
  | `arith` (ca8924de, WIP) | Operations 79 to 95 by target: no wrong result at widths 1 to 64. JVM, AArch64 raw images, x86-64 load images and Android do not lower 79 to 92 | One batch per target family, conformance test |
  | `realtime` | Not started; the board image is ready for it | Start |

- Rows of #358: unchanged from the section above.
- `test_full_selfhost_status` is still expected to fail until the rotation.
- No new open issue since #568 (checked 2026-12-31). BBC and XAX-MCP are unchanged and level with their `main`; their pins follow the release.
- NOT RUN: full suite, full ledger replay, fuzz run, Windows seed runs, the signed APK over 4 MiB and its install (#564), and the declared
  runs for #299 and #300. BBC's stores still lack `0062-walk-counts` and all later driver changes. The table in #358 is not updated.

## Release 0062 paused: compile-time evaluation and AArch64 symbol thunks landed, two pull requests open, vector operations first — 2027-01-01, morning

Work stopped at the owner's request. `release/0062` is at 54a2872b and holds #588 to #591. The pinned seed is unchanged and nothing is
rotated. This section replaces both tables of the section above; its rules, fixed numbers and the order of the release steps still apply.

- Merged since the section above, each with both gates green: #588 (ADR-546, second step), #589 (handoff),
  [#590](https://github.com/MrxSiN/XAX/pull/590) (ADR-554, amendment 1) and [#591](https://github.com/MrxSiN/XAX/pull/591) (AArch64: one
  symbol declared with two signatures).
- Open, tested, gates were still running:
  [#592](https://github.com/MrxSiN/XAX/pull/592) (call sites of every image, no driver change) and
  [#593](https://github.com/MrxSiN/XAX/pull/593) (ADR-548, third step, driver; C2 = C3 `1502a224b49b…`, 616 stores equal).
- Base for package batches: the driver of #591, compiler `6dd1869f3d40…`; after #593 the driver of #593. The next free ADR number is ADR-561.
- The owner's instructions for the next session: at most three workers at once, and the integer vector operations (#551, ADR-557) first.
- `threads` step 3 did not land. Its store comparison found that it refuses `xax.fs.dir`, `xax.net.tcp` and their two harnesses, which
  the base accepts: the rule on releases through a read pointer also covered stores without a thread. It is being corrected; `secrets`
  step 3, which passed every check on top of it, is made again afterwards.

Packages. Every branch is local. Results are the workers', EXECUTED on the driver of #588 and not reviewed, unless marked otherwise:

| Package | State | Next |
|---|---|---|
| `simd` (2bc88eff, WIP) | The moved anchor is fixed; the four batches have a new order (driver, leaf, verify, admit); the first is made | The other three, the cause of the declined vector programs (not confirmed), build, tests, both walks of the closure tool, store comparison |
| `bounds` step 2 (bc853a6c, WIP) | Budget profile ready: C1 = C2 = C3 (`8dba18b9da66…`), 40 tests and the related files pass, 617 stores equal | Review, make again on the base, land |
| `threads` step 3 (9cbeb309, WIP) | Corrected batch and compiler made | C3, tests, comparison of every store, land; then `secrets` step 3; then locks (design accepted with four conditions) and row 8 |
| `links` (811cb013, WIP) | C1 = C2 (`3e4f32a8dca5…`), 2512 stores compared without a difference | Evidence, review for programs accepted wrongly, land |
| `contracts` B3 (240c364d, WIP) | On the driver of #590: C2 = C3 (`b7511ed8cb62…`), 31 proof tests and the related files pass, one of four parts of the store comparison done. The record that differed is explained by ADR-560 | The other three parts, evidence, review; then points 2 and 4 of row 36 (design in the notes) |
| `devices` (98b6c3b0, WIP) | Board image: 12 tests pass under QEMU, an emulator; 583 of 617 lines of the store comparison, all equal; one failure in `test_xax_selfhost_general_build.py` | Cause of the failure, the rest of the comparison, evidence, review |
| `i568` (22d1639b, WIP) | C2 = C3 (`38794a5fec3e…`); 18 of 19 new tests pass | The last case, existing edit tests, fuzz, replay, store comparison |
| `arith` step 2 | Only reading begun | JVM, AArch64 raw images, x86-64 load images, Android |
| `secrets` step 4 (5eddbc3a, WIP) | x86-64 batch and C2 made; its listing test has 58 failures | Cause, the rest of the backends |
| `realtime` | Not begun; its first merge was undone | Time contract, loop bounds, interrupt entry, cycle estimate, board program |

- Rows of #358: the coordinator judges 26 met by #590. 16, 17 and 33 as before. 22 is judged met when #592 is merged. 4, 7, 8, 9, 15, 23, 24
  and 36 are open. The table in #358 is not updated.
- `test_full_selfhost_status` is still expected to fail until the rotation.
- No new open issue since #568 (checked 2027-01-01). BBC and XAX-MCP are unchanged and level with their `main`; their pins follow the release.
- NOT RUN: full suite, full ledger replay, fuzz run, Windows seed runs, the signed APK over 4 MiB and its install (#564), and the declared
  runs for #299 and #300. BBC's stores still lack `0062-walk-counts` and all later driver changes.

## Release 0062 paused: call lending, contract proofs, board images and the budget profile landed, read shares in review — 2027-01-01, afternoon

Work stopped at the owner's request. `release/0062` is at d060d6fc and holds #592 to #598. The pinned seed is unchanged and nothing is
rotated. This section replaces the state and the package table of the section above; its rules, fixed numbers and the order of the release
steps still apply.

- Merged since the section above, each with both gates green: #592 (call sites of every image), #593 (ADR-548, third step), #594 (handoff),
  [#595](https://github.com/MrxSiN/XAX/pull/595) (ADR-559: a received view is lent on),
  [#596](https://github.com/MrxSiN/XAX/pull/596) (ADR-554, amendment 2: contract proofs),
  [#597](https://github.com/MrxSiN/XAX/pull/597) (ADR-552: board images) and
  [#598](https://github.com/MrxSiN/XAX/pull/598) (ADR-547, amendment 1: the budget profile).
- Base for package batches: the driver of #598, compiler `66c4898d687f…`. The next free ADR number is ADR-561.
- Open, tested, gates were still running: [#599](https://github.com/MrxSiN/XAX/pull/599) (ADR-545 step 3, read shares; driver). C2 = C3
  `ba8e454f7788…`, 648 stores equal, 20 test files pass. After it is merged its driver and that compiler are the base.
- The owner's limit stays: at most three workers at once, integer vector operations (#551, ADR-557) always one of them.

Packages. Every branch is local. Results are the workers' and not reviewed, unless marked otherwise:

| Package | State | Next |
|---|---|---|
| `simd` (fffdb8cf, WIP) | The cause of the declined vector programs is confirmed: programs with scalar code only are accepted after the fix. Four batches exist on the driver of #596; for functions with memory `test_xax_vector.py` has 7 passes and 4 failures, and the fix for them is written but not built | Build it, 11 passes expected, make the four batches again on the base, final C2 and C3, both walks of the closure tool, store comparison, land one by one, then the lowering step |
| `threads` step 3 (8312bf9c) | Reviewed; see above | `secrets` step 3 again on it; then locks (design in ADR-545 step 4, four conditions); then row 8 |
| `i568` (47cabaf1, WIP) | New design: `edit` rejects a candidate that names an object it does not hold (`EDIT-OBJECT-REFERENCE`). C2 = C3 on the base (`98f6b8f2…`). On the older base: new tests, 24,000 fuzz cases and the replay of 511 batches pass; three existing edit tests fail, two of them with the pinned seed too | The third failure, every check on the final build, store comparison, ADR-432 amendment, review |
| `frame` (no commit) | Verifier hardening: stack probes for every target with a guarded stack. Only the existing emitter for Windows images is read | Read the other frame paths, then the batch, tests, ADR-561 |
| `arith` step 2, `secrets` step 4, `realtime`, `contracts` points 2 and 4 of row 36 | As in the section above | As in the section above |

- Rows of #358: the coordinator judges 16, 17, 22, 26 and 33 met. 10 and 34 (after #598), 18 and 25 (after #597) still have to be checked
  against ADR-544. 4, 7, 8, 9, 15, 23, 24 and 36 are open. The table in #358 is not updated.
- `test_full_selfhost_status` is expected to fail until the rotation. So is the `set-test` case of `test_xax_selfhost_general_build.py`: it
  uses the pinned seed, which lacks ADR-543.
- `test_xax_foreign_edges.py` fails on d060d6fc since #597 (the trust boundary's table has a ninth row). The read shares change corrects it.
- NOT RUN: full suite, full ledger replay, fuzz run on the candidate, Windows seed runs, the signed APK over 4 MiB and its install (#564),
  and the declared runs for #299 and #300. BBC's stores still lack all driver changes from `0062-walk-counts` on. BBC and XAX-MCP are
  unchanged; their pins follow the release.
