# XAX Compiler State

What holds now, then the dated record of every result, grouped by topic. Dated entries are historical: a later entry
supersedes an earlier figure, and a superseded entry is kept rather than rewritten. Decisions are in
[`XAX_DECISIONS.md`](XAX_DECISIONS.md), the plan in [`XAX_IMPLEMENTATION_ROADMAP.md`](XAX_IMPLEMENTATION_ROADMAP.md).

Only [Current status](#current-status) says what holds now. Every later section, including lists such as "Known gaps" and
"Current blockers", records what was observed or planned when it was written.

## Contents

Topic sections are listed first, then every dated section in file order (oldest first). The list can lag a newly
appended section: `grep -n '^## ' XAX_STATE.md` is authoritative.

- [Current status](#current-status)
- [Prototype milestones (M1-M14)](#prototype-milestones-m1-m14)
- [Milestones M0-M14 (historical status)](#milestones-m0-m14-historical-status) (9 entries)
- [Self-hosting steps (S0-S15)](#self-hosting-steps-s0-s15) (120 entries)
- [JVM](#jvm) (13 entries)
- [Android](#android) (17 entries)
- [Windows](#windows) (8 entries)
- [Replacement levels and performance](#replacement-levels-and-performance) (18 entries)
- [Other targets](#other-targets) (6 entries)
- [Compiler engineering](#compiler-engineering) (11 entries)
- [Upgrade U1 targets](#upgrade-u1-targets) (4 entries)
- [Open issues](#open-issues) (9 entries)
- [Documentation and process](#documentation-and-process) (5 entries)

Lists kept inside the historical status section (not current; the owners in [Current status](#current-status) say what holds now):

- [Known gaps (as recorded at M14)](#known-gaps)
- [Executed test state](#executed-test-state)
- [Latest benchmark status](#latest-benchmark-status)
- [Bootstrap dependencies](#bootstrap-dependencies)
- [Current blockers (as recorded at M14)](#current-blockers)
- [Prototype choices pending evidence](#prototype-choices-pending-evidence)

Dated sections (historical records; a later section supersedes an earlier figure):

- [Ledger 0022: constant folding and hoisted registers on x86-64 (2026-11-08)](#ledger-0022-constant-folding-and-hoisted-registers-on-x86-64-2026-11-08)
- [BBC's importer bounds branch, the capacity word (ledger 0023) and the plan completed — 2026-11-08](#bbcs-importer-bounds-branch-the-capacity-word-ledger-0023-and-the-plan-completed--2026-11-08)
- [Full self-hosting evidence for the ledger 0023 seed — 2026-11-10](#full-self-hosting-evidence-for-the-ledger-0023-seed--2026-11-10)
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
- [Native resolved-snapshot edits — 2026-11-13](#native-resolved-snapshot-edits--2026-11-13)
- [Ledger 0029 (portable host memory ABI `xax-host-v1`), both seeds — 2026-11-14](#ledger-0029-portable-host-memory-abi-xax-host-v1-both-seeds--2026-11-14)
- [Ledger 0030 (main allocates through `xax-host-v1`), Linux seed — 2026-11-14](#ledger-0030-main-allocates-through-xax-host-v1-linux-seed--2026-11-14)
- [Ledger 0031 (main's file and exit calls are host functions), Linux and Windows seeds — 2026-11-14](#ledger-0031-mains-file-and-exit-calls-are-host-functions-linux-and-windows-seeds--2026-11-14)
- [Ledger 0032 (DEX writer output for large modules), Linux and Windows seeds — 2026-11-15](#ledger-0032-dex-writer-output-for-large-modules-linux-and-windows-seeds--2026-11-15)
- [OI-50 closed: cross-block compares through the native compiler — 2026-11-15](#oi-50-closed-cross-block-compares-through-the-native-compiler--2026-11-15)
- [OI-50 test on the ledger 0032 seeds — 2026-11-15](#oi-50-test-on-the-ledger-0032-seeds--2026-11-15)
- [Phase 2 profile: driver `xaxc edit` and `verify` — 2026-11-15](#phase-2-profile-driver-xaxc-edit-and-verify--2026-11-15)
- [OI-55 closed: narrow signed compares through the Windows seed — 2026-11-15](#oi-55-closed-narrow-signed-compares-through-the-windows-seed--2026-11-15)
- [OI-57 closed: the reference register lowering folds as the native `basics` does — 2026-11-15](#oi-57-closed-the-reference-register-lowering-folds-as-the-native-basics-does--2026-11-15)
- [Native request tool at ledger 0032 (RFC step 5, Linux half) — 2026-11-15](#native-request-tool-at-ledger-0032-rfc-step-5-linux-half--2026-11-15)
- [Windows generator at ledger 0032 (RFC step 5, Windows half) — 2026-11-15](#windows-generator-at-ledger-0032-rfc-step-5-windows-half--2026-11-15)
- [The compiler request is derived (RFC step 6) — 2026-11-15](#the-compiler-request-is-derived-rfc-step-6--2026-11-15)
- [Batch C, C-x86: ledgers 0033 and 0034 on `release/0033` — 2026-11-16](#batch-c-c-x86-ledgers-0033-and-0034-on-release0033--2026-11-16)
- [Release 0033: ledgers 0033 to 0035, both seeds rotated — 2026-11-16](#release-0033-ledgers-0033-to-0035-both-seeds-rotated--2026-11-16)
- [Evidence V2: frozen corpus, native runner and evaluator (RFC phase 3) — 2026-11-16](#evidence-v2-frozen-corpus-native-runner-and-evaluator-rfc-phase-3--2026-11-16)
- [Seed rotation by release: RELEASES, POLICY, rotate.sh (RFC phase 6) — 2026-11-16](#seed-rotation-by-release-releases-policy-rotatesh-rfc-phase-6--2026-11-16)
- [Native reference executor, slice 1 (ADR-405) — 2026-11-16](#native-reference-executor-slice-1-adr-405--2026-11-16)
- [Native oracle: compare areas and recursion groups (ADR-405) — 2026-11-16](#native-oracle-compare-areas-and-recursion-groups-adr-405--2026-11-16)
- [Release 0036: catching JVM ABIs verify (#49 part 1, ADR-406) — 2026-11-16](#release-0036-catching-jvm-abis-verify-49-part-1-adr-406--2026-11-16)
- [#49 parts 2+3: the JVM call path mapped (ADR-406) — 2026-11-16](#49-parts-23-the-jvm-call-path-mapped-adr-406--2026-11-16)
- [Release 0036: catching JVM calls lower (#49 parts 2–3, ADR-406) — 2026-11-16](#release-0036-catching-jvm-calls-lower-49-parts-23-adr-406--2026-11-16)
- [Release 0036: catching JVM calls on the JVM and Android, seeds rotated — 2026-11-18](#release-0036-catching-jvm-calls-on-the-jvm-and-android-seeds-rotated--2026-11-18)
- [ADR-410 pin retirement; release 0037 in progress (OI-61, #55) — 2026-11-18](#adr-410-pin-retirement-release-0037-in-progress-oi-61-55--2026-11-18)
- [Profile of the driver `edit`, `verify`, `resolve` and `build` (#332) — 2026-12-11](#profile-of-the-driver-edit-verify-resolve-and-build-332--2026-12-11)

## Current status

Where each kind of status lives (one owner each):

| Question | Owner |
|---|---|
| Per-target level, what runs and what blocks it | `XAX_REPLACEMENT_MATRIX.json` (rendered as the generated Targets table in `README.md`) |
| Bootstrap levels B0–B6 | the latest validated release record (generated block below) |
| Open, partial or blocked work | `XAX_OPEN_ISSUES.md` (each OI's newest status line) and GitHub issues |
| Planned work | `XAX_IMPLEMENTATION_ROADMAP.md` |
| Latest results and the next step | the last section of `XAX_HANDOFF.md`; releases 0038 onward are recorded there only |

### Replacement levels

<!-- xax-status:levels -->Replacement levels (generated from `XAX_REPLACEMENT_MATRIX.json`): R6: jvm, linux-aarch64; R5: linux-x86_64; R4: android-arm64, windows-x86_64-pe; R3: aarch64-baremetal, browser-web, gpu-spirv-cuda-metal-dxil, wasm32-wasi; R1: riscv64; no level yet: bsd-unix, dotnet-clr, macos-ios-apple, rtos-embedded-mcu.<!-- /xax-status:levels -->

### Bootstrap levels

<!-- xax-status:bootstrap -->Bootstrap status (derived by `xax_selfhost_seed.bootstrap_status` from `compiler/bootstrap/evidence/records/0056-3.record`): whole production compiler: B0, B1, B2, B3, B4, B5, B6 established (release 0056-3's V2 record, by `xax_evidence levels`); S-step component fixed points are not B milestones (`XAX_SPEC.md` §16.5). Bootstrap seed: native-elf `compiler/bootstrap/seed/xaxc-linux-x86_64`, 24,161,124 bytes, requires Python: no.<!-- /xax-status:bootstrap -->

### Self-hosting

- The Linux x86-64 production compiler is an XAX program that rebuilds itself byte for byte from a pinned seed with no
  Python (S15a, B0-B6 for that compiler).
- The self-built compiler builds Linux x86-64 and AArch64 executables, Windows PE32+ executables and DLLs, RISC-V, Wasm,
  Windows load-image and bare-metal AArch64 raw images, accelerator deployments, SPIR-V modules, browser pages, JVM JARs
  signed and unsigned Android APKs and libxposed JVM modules (S15b-S15f, S15e.6h, S15e.6i): everything `build` makes.
- The whole production compiler's B levels are derived from the same executed record (S15g, ADR-358).

## Prototype milestones (M1-M14)

M1 — minimal canonical semantic store and structural verifier: **complete for prototype schema revision 1**.

M2 — arithmetic, functions, calls, and branches: **complete for the prototype operation set**.

M3 — stack memory, pointer facts, and explicit lifetime: **complete for the straight-line prototype subset**.

M4 — first direct native backend: **complete for the declared x86-64 Windows raw-load-image subset**.

M5 — second architecturally different native backend: **complete for the declared AArch64 bare-metal load-image subset**.

M6 — transactional AI workspace: **complete for the declared prototype workspace capability**. The bounded query/mutation/specialization surface, dependency-aware verification, target-neutral artifact mappings, retained multi-generation diff/rebase, and durable canonical workspace save/load all have executable evidence. General recursion-group editing, changed-entity semantic merge, and multi-process coordination remain later capability growth rather than missing prototype exit criteria.

M7 — effects and resources: **complete for the declared prototype operation set**. Generic acquire/transfer/transition/release/discard, partitionable split/join, multiple domain-instance effects, cross-block linear flow, derived direct-call summaries, reference execution, and proof-value ABI erasure are implemented and validated. Indirect calls are not an accepted operation in this schema; recursive general summaries and persistent summary objects remain future extensions.

M8 — atomics, interrupts, and real-time profiles: **complete for the declared prototype slice**. All five portable atomic families and orders, target capability rejection, x86-64 lowering, race/litmus validation, target-driven handler contracts, latency-property queries, and strict post-lowering rejection profiles have executable evidence. OI-11 now adds one explicit bounded-inline x86-64 case plus legalization policy selection; cross-target implemented atomics, real runtime-assisted atomics, persistent timing proofs, and a normative external litmus corpus remain future work.

M9 — compile-time XAX specialization/metaprogramming: **complete for the declared prototype slice**. Ordinary verified XAX graphs execute under a deterministic bounded compile-time stage with explicit semantic inputs/capabilities, typed type/constant/function/target references, target inspection, candidate function construction, dependency-complete memoization, verifier-gated materialization, and compile-time abstraction erasure. Broader semantic construction and richer introspection remain future extensions.

M10 — package/build/security/reproducibility semantics: **complete for the declared prototype slice**. Canonical package/profile/request/snapshot/trust/provenance/signature objects, exact/logical deterministic resolution, typed feature/configuration bindings, exact offline closure, package-local capability grants, reproducible-mode rejection, verified cache entries, signature hooks, and direct x86-64/WebAssembly builds have executable evidence. Compatibility constraint algebra, persistent/remote caches, action-level provenance, and OS sandbox adapters remain future extensions.

M11 — XAX self-hosting subset: **complete for the declared B0/B1 prototype slice**. The authoritative arithmetic-folding compiler component is committed as canonical XAX semantic state, the fixed hermetic WebAssembly bootstrap snapshot rebuilds it through the ordinary package/build path, exact tool/policy/provenance roots are recorded, and six seed-versus-hosted conformance vectors execute equivalently. M11 itself claims B0/B1 only; later M14 evidence supplies B2–B6 for a separate, explicitly scoped semantic-image closure target.

M12 — optimizer expansion and validated search: **complete for the declared prototype slice**. Deterministic local simplification/CFG passes, conservative pure direct-call inlining, non-semantic profile-guided profitability, a canonical optimization-policy build object with explicit deterministic work/memory budgets, lowering-derived target code-size selection, and bounded wrapping-arithmetic search with exact modular-polynomial equivalence validation are implemented. Search candidates that fail validation cannot become accepted output. Broader optimizer organization, calibrated runtime cost models, loop/vector/SROA optimization, and richer proof mechanisms remain open under OI-17–OI-19.

M13 — accelerator target path: **complete for the declared prototype slice**. A canonical non-CPU SIMT packet target package declares execution topology/scopes, host/global/workgroup memory spaces, and six typed target-operation contracts. Generic `target` nodes carry the exact package plus operation/scope/space attributes; host/device buffer ownership and the device effect are explicit and linear. The direct accelerator backend emits a deterministic deployment packet, build/provenance/workspace mapping use the existing target-neutral interfaces, and unsupported scope/memory-space requests reject deterministically. This is deployment-format/conformance evidence only; it is not physical-GPU throughput/latency evidence and does not close OI-13 or OI-16.

M14 — full self-hosting transition: **complete for the declared `xax-semantic-image-v1` closure target**. The authoritative XAX compiler graph materializes a program root, invokes an XAX-hosted verifier-facing service, emits the reachable canonical store through the trusted serialization substrate, and performs XAX-hosted finalization/build orchestration. Executed recursive generations establish B2, four generation-equivalence vectors establish B3, generation 0/1/2 reach exact byte identity for B4, the declared semantic-image service path establishes target-scoped B5, and reconstruction through the committed immutable seed runtime with repository Python sources removed from the import path establishes the declared B6 seed boundary. This B5/B6 claim explicitly excludes the legacy x86-64, AArch64, WebAssembly, and accelerator lowerers.

**Correction (ADR-177, 2026-10-06):** the B5/B6 part of the M14 statement above is withdrawn. Its verifier-facing and encoding services are single `META_VERIFY_SEMANTICS`/`META_CANONICAL_STORE` nodes executed by the Python reference executor, so they are not XAX-hosted, and the repository's own readiness derivation always reported B6 false. B levels are now derived by `xax_selfhost.bootstrap_status` and generated below; the M14 result is a scoped META-wrapper fixed point (B2–B4), not whole-compiler self-hosting.



Repository: repository root. Compiler: `compiler/`.

U1 — universal-replacement proof set: **in progress**. Step status is in `XAX_IMPLEMENTATION_ROADMAP.md` U1; the dated sections below are the history of each step.

<!-- xax-status:levels -->Replacement levels (generated from `XAX_REPLACEMENT_MATRIX.json`): R6: jvm, linux-aarch64; R5: linux-x86_64; R4: android-arm64, windows-x86_64-pe; R3: aarch64-baremetal, browser-web, gpu-spirv-cuda-metal-dxil, wasm32-wasi; R1: riscv64; no level yet: bsd-unix, dotnet-clr, macos-ios-apple, rtos-embedded-mcu.<!-- /xax-status:levels -->

S — compiler migration ladder: **S0–S5 EXECUTED** on the production path (native XAX leaves on Linux x86-64 only; Python on every other host) and **S6 EXECUTED** with component fixed points for the RISC-V backend and the store verifier on RV64 under emulation (ADR-116–ADR-151). BLAKE3 also closes on RV64 (ADR-151). **S7a EXECUTED** (ADR-152): the x86-64 views backend is an XAX program with a native component fixed point on x86-64; it lowers every native helper except its own production image, which the bootstrap generator lowers (byte-identical by that fixed point). These are S-step component results, not B milestones (`XAX_SPEC.md` §16.5; ADR-177 renamed the earlier "B1–B4" wording). **S7b.1 EXECUTED** (ADR-179): on Linux x86-64 the XAX x86-64 views program decides its own target legality and writes the exact rejection diagnostic. **S7b.2 EXECUTED** (ADR-181): both views programs resolve references, place the target, find the entry, and produce the image record themselves. **S7b.3 EXECUTED** (ADR-182): the RISC-V views program decides its rejections too, so S7b is complete for the views profiles. **S8a EXECUTED** (ADR-183): every store-container rejection is decided by XAX with the exact diagnostic. **S8b.1 EXECUTED** (ADR-184): object envelopes and their CID check are decided by XAX on `get`. **S8b.2 EXECUTED** (ADR-185): graph-body syntax rejections are decided by XAX through the shared site mechanism. Next: S8c (resolution, typing, facts, and object verification). Since ADR-180, S3–S7a count as migrated for acceptance only (`XAX_SPEC.md` §16.5 condition 5); the ladder continues with S8–S15, and migration is reported as SH1. The typing store was stale against its builder until ADR-177 regenerated it; its native and emulated evidence was re-run on Linux x86-64 on 2026-10-07 and matches (OI-45, self-hosting half).

<!-- xax-status:bootstrap -->Bootstrap status (derived by `xax_selfhost_seed.bootstrap_status` from `compiler/bootstrap/evidence/records/0056-3.record`): whole production compiler: B0, B1, B2, B3, B4, B5, B6 established (release 0056-3's V2 record, by `xax_evidence levels`); S-step component fixed points are not B milestones (`XAX_SPEC.md` §16.5). Bootstrap seed: native-elf `compiler/bootstrap/seed/xaxc-linux-x86_64`, 24,161,124 bytes, requires Python: no.<!-- /xax-status:bootstrap -->

Dated sections below are historical records: a figure in them (a ratio, a level, a test count) is current only if no later section supersedes it.

## Milestones M0-M14 (historical status)

### Implemented

- Python 3.11+ bootstrap library and `xaxc` diagnostic CLI.
- M14 compile-time function/graph introspection plus generic semantic-object/byte opaque values, verifier-gated program materialization, canonical-store emission, and semantic verification under explicit META capabilities. Executed bootstrap labels are recorded separately from mere capability presence.
- Container major 1 header/trailer with `XAX\0`/`XAXE` magic.
- Minimal ULEB128, ZigZag, boolean, byte-string, list/count encoding checks.
- Hash suite 1 using BLAKE3-256 and `XAX-SEM-1` semantic domain separation.
- Semantic envelopes, sorted/deduplicated direct-reference tables, CID checks, CID-sorted records, canonical index, and whole-store digest.
- Indexed object lookup without decoding unrelated semantic bodies.
- Prototype schema revision 1 for all core kind IDs, documented in `XAX_PROTOTYPE_SCHEMA_V1.md`.
- Stored 1,229-byte all-kinds fixture plus expected root/object CID manifest.
- Canonical opaque non-semantic record framing that preserves semantic root identity.
- `bits<N>` types and canonical bit constants.
- Prototype `add.wrap`, `sub.wrap`, `mul.wrap`, constant, direct-call, and recursion-group member-call contracts.
- Functions, blocks, block parameters, `br`, `cbr`, `ret`, and `trap` structural verification.
- Recursion groups with verified local call contracts, restricted to exactly one recursive SCC in canonical member order.
- Operation arity/type, direct-call contract, branch argument, return contract, local-reference, SSA dominance, reachability, CID-cycle, and direct-reference verification.
- Deterministic machine diagnostics with stable rule/code fields.
- Bounded semantic executor for constants, wrapping arithmetic, direct calls, recursion-group member calls, branches, returns, and explicit traps.
- Stored executable direct-call fixture with exact root/entry CIDs, inputs, and expected output.
- `ptr<stack,bits<N>,permission,alignment>`, `effect<memory>`, and distinct `resource<stack-storage,live>` prototype types.
- General `effect<domain,instance>` types for memory, I/O, syscall, device, filesystem, network, time, random, privileged, unsafe, and atomic domains; general resource kind/state/instance types with affine, partitionable, releasable, acquirable, and declared-transition flags.
- Generic acquire, transfer, state transition, release, affine discard, sibling-checked split/join, and multi-domain effect-step operations with exact cross-block linear consumption through edges, returns, and traps.
- Derived direct-function effect summaries report domain instances plus return/trap behavior; workspace `effects` queries expose these summaries without making them canonical source objects.
- OI-08 closes effect partition granularity for memory/filesystem/network/device: use the narrowest verifier-proven `effect<domain,instance>` partition, with instance 0 as the conservative fallback when independence is unproven. The four 8-event pair fixtures gain 16 unordered pairs and halve the effect critical path (8 -> 4) for +4 graph-body bytes/+2 ideal token atoms; the 36-event mixed fixture gains 162 unordered pairs and shortens 13 -> 6 for +16 bytes/+8 atoms.
- OI-08's benchmark-only persistent comparator reconstructs the exact same partial order from domain-grouped semantic runs plus explicit fork/join predecessor deltas. Refined pair sections shrink 48 -> 36 B and 44 -> 32 ideal token atoms; the mixed section shrinks 230 -> 162 B and 226 -> 158 atoms; the branch/merge fixture preserves two roots and a two-predecessor join at 22 -> 20 B. Canonical store v1 is unchanged.
- Resource/effect proof values erase from x86-64, AArch64, and WebAssembly ABIs, edge copies, calls, returns, and emitted bytes; proof-only direct calls emit no runtime call.
- General language target profiles now carry native `f32`/`f64`, tuple/array/sum construction and extraction, signed/unsigned integer↔float conversion, pointer values, and recursive C-layout aggregate lowering. `abi_layout` lays out tuples, arrays, and tagged sums. x86-64 Win64 lowers ABI-sized aggregates directly, larger/non-power-of-two aggregates through 16-byte-aligned caller copies, and arguments beyond the first four through the standard stack/home area; AArch64 AAPCS64 classifies scalar FP, homogeneous FP aggregates, one/two-register composites, stack arguments, indirect large arguments, and `x8` indirect aggregate returns; wasm32 uses native float locals and deterministic linear-memory C-layout aggregate values. Legacy wasm32 profiles route through the retained v1 lowering so their module bytes and evidence hashes remain unchanged; the other legacy target profiles retain their original narrower contracts and hashes.
- Foreign allocator contracts can now make an explicitly sized `HEAP_VIEW` from allocator-returned storage. `HEAP_VIEW` consumes the allocator pointer, linear owner, and allocator memory-effect continuation, then produces an extent-bearing pointer/view/effect triple. The verifier tracks foreign-allocation provenance, exact extent, alignment, permission, initialization frontier, and linear owner/effect state; direct core load/store is permitted only through that proof. POSIX/Android `malloc` declares its allocator contract and `free_heap_view(...)` creates a matching typed deallocator declaration so the extent-bearing view owner is consumed explicitly rather than weakened to raw foreign memory.
- Library-level UTF-8/string support in `src/xax_strings.py` provides strict UTF-8 validation, byte-boundary searching/counting, deterministic scalar formatting, and allocator-backed owned strings with explicit clone/concat/append/format/free operations. It introduces no core string type, finalizer, hidden allocator, or implicit lifetime.
- Android/AArch64 platform runtime evidence has an executable v4 shared-object probe plus `integration/android/validate_platform_contracts.sh`. Pixel 8 Pro arm64 hardware executed the XAX-lowered file open/write/read/close, pthread create/join, and loopback socket connect/send/recv/close contracts; `android_platform_runtime_probe_evidence.json` records `runtime.executed=true`, `hardware=true`, and `arm64_native=true` (ADR-173).
- Explicit stack allocation, constant address offset, little-endian bits load/store, and stack lifetime end operations.
- Verifier facts for allocation-node provenance, allocation-derived precise alias class, remaining extent, alignment, permission, initialization intervals, linear per-allocation memory effects, owner consumption, and live lifetime.
- Direct calls may consume one live stack owner/memory-effect pair and return the same symbolic provenance exactly once. A verifier-internal `_ResourceCallContract` descriptor is authoritative for caller recognition, entry proof seeding, supported callee access shape, and owner/effect result positions; it is derived tooling state and is not serialized XAX source or a permanent DSL. The bootstrap supports owner/effect pass-through; 1–8 same-pointer stores for `(ptr<stack,T,P,A>, T, owner, effect) -> (owner, effect)`; 1–8 same-pointer loads for `(ptr<stack,T,P,A>, owner, effect) -> (T, owner, effect)`; and 2–8 same-pointer mixed store/load accesses for `(ptr<stack,T,P,A>, T, owner, effect) -> (T, owner, effect)` when the final access is a load returned as the ordinary value. The verifier derives the mixed-call precondition from the verified callee access order: load-first mixed sequences require exact-range incoming initialization, while store-first mixed sequences do not; any store establishes initialization for the successor frontier. Mixed sequences require read+write authority. The 8-access bound is a bootstrap verifier capability limit, not canonical language semantics. Drop, duplicate/reuse, effect fork, unsupported body shape/order, insufficient extent/alignment/permission, uninitialized range, wrong returned value, and mismatched provenance reject deterministically.
- OI-09 adds kind-11 reusable `call_contract` objects as the semantic placement for bounded indirect-call contracts. Prototype v1 stores exact input/output type references plus `may_return`/`may_trap`; effect bounds and explicit resource/capability-bearing values are reconstructed from those exact types. `derive_call_contract` creates the implementation-independent contract from a verified direct function, and `verify_function_call_contract` rejects signature/effect/control overflow. The indirect-call opcode/verifier contract and x86-64/AArch64 bounded runtime dispatch are implemented; wasm32 indirect-call lowering and an unknown-effects contract remain absent.
- OI-10 fixes the portable trap payload core as a canonical u16 reason plus optional opaque target/platform bytes. Empty payload is reason 0 with no target detail; non-empty payload begins with canonical u16 ULEB plus target detail, with zero allowed only when suffix bytes follow. `XaxTrap` and CLI diagnostics expose reason/target-data separately while retaining exact payload bytes. x86-64 Windows maps the portable reason through `rax` before `ud2`; AAPCS64 maps it through `x0` and `brk #imm16`. Trap remains non-returning with no implicit cleanup or unwind.
- Bounded reference execution for the straight-line stack-memory subset; verifier facts add no runtime metadata to emitted semantics.
- Stable 1,030-byte M3 vector identities for allocate/store/load/end, with negative tests for bounds, alignment, permission, initialization, effect forks, owner/effect separation, lifetime leaks, and use after lifetime.
- Canonical x86-64 Windows target package with machine width, ABI registers, stack alignment/shadow space, raw load-image profile, and supported operation/terminator sets.
- Direct deterministic x86-64 instruction encoding, rel32 call/branch fixups, stack-slot register allocation, Windows x64 entry/call ABI, and raw callable load-image emission in `src/xax_x86_64.py`.
- Native isolated execution for wrapping 32/64-bit arithmetic, constants up to 64 bits, direct calls, block-parameter branches, conditional branches, returns/traps, and the straight-line M3 stack subset.
- Canonical atomic load/store/RMW/compare-exchange/fence operations with explicit portable order, scope, alignment, compare-exchange strength/failure order, and wrapping-update semantics. Verification rejects invalid order pairs, permissions, initialization, bounds, alignment, types, and scopes.
- Target atomic capability queries classify exact address-space/width/alignment/family/order/scope requests as native, bounded sequence, runtime assist, or unsupported and expose lock-free, retry, required-alignment, supported-order/scope, and latency facts. The implemented target set currently produces native, one bounded x86-64 case, or unsupported; no target currently declares a real runtime assist. Unsupported operations reject; no lock, helper, scheduler, syscall, allocator, or runtime is inserted.
- x86-64 lowering emits aligned 32/64-bit loads/stores, `xchg`, locked `xadd`/`cmpxchg`, and fences. The existing system-scope 32/64-bit seq-cst load path is explicitly classified as a bounded inline load+`mfence` sequence; acquire loads remain native. Strong lowering is valid for weak compare-exchange; no spurious failure is introduced by this backend.
- Implementation-local race/litmus validation covers per-agent order, explicit happens-before, conflicting non-atomic access rejection, modification order, release sequences, seq-cst order, and explicit weak compare-exchange spurious-failure witnesses.
- Target profile revision 2 carries atomic widths/scopes/families and explicit interrupt-handler entry contracts. Handler validation enforces proof-only ABI, allowed effect domains, strict real-time policy, and stack bound.
- Workspace atomic capability, real-time, and handler-entry queries expose target-qualified facts. Real-time analysis derives stack/control/recursion/retry/progress/effect/assist facts and strict profiles reject forbidden or unknown target support, progress, bounds, runtime assistance, effects, timing guarantees, or interrupt-mask bounds when requested.
- Type form 5 carries typed opaque compile-time references to types, constants, functions, and targets. Meta operations 25–29 inspect bit widths/constants/target operation support, read indexed declared inputs, and construct verified constant-return functions.
- `CompileTimeEvaluator` executes ordinary arithmetic, constants, calls, recursion-group calls, branches, traps, and meta operations with explicit step, call-depth, memory, semantic-object, and emitted-node budgets. Runtime-only memory/effect/resource/atomic operations reject at the compile-time stage; no filesystem, network, clock, random, process, environment, or device API exists in the evaluator.
- Compile-time cache keys include callable/member identity, semantic arguments, ordered declared inputs, capabilities, reproducibility policy, and evaluator/verifier identities while excluding terminating-only budget ceilings. Only successful verified results cache; budget/stage/capability failures publish nothing.
- `materialize_compile_time` creates a private replacement module/root, retains only its reachable closure, and runs the ordinary whole-store verifier before returning it. Generated constant functions contain no meta operations and execute through reference and isolated x86-64 paths.
- Kind 9 encodes canonical package identity, modules, exact/logical dependency requirements, build entries, typed feature/configuration schemas, and declared build capabilities. Kind 10 tagged forms encode profiles, build requests, snapshots, trust policies, provenance, and signatures.
- The M10 resolver consumes an explicit candidate set, selects exact roots directly, accepts a logical identity only with exactly one candidate, and produces a content-addressed exact transitive snapshot closure. Discovery order is non-semantic; missing/ambiguous requirements reject deterministically.
- Hermetic build validation requires exact external BLAKE3 inputs, isolates capability grants by package logical identity, rejects live network/clock/random observations in reproducible mode, and exposes no ambient host API in the implemented pure direct-emission action.
- Build keys bind snapshot/request/compiler/lowering identities; requests and snapshots transitively bind target, profile, typed feature/configuration values, trust, packages, signatures, and external inputs. Cache reads revalidate artifact digest, provenance closure, and optional provenance signatures.
- Stored objdump inspection and stable native-image hashes: 238-byte branch/call image and 43-byte stack-memory image.
- Canonical WebAssembly target package with direct core-module ABI, 32-bit linear-memory addresses, 32/64-bit scalar storage, and the same supported operation/terminator sets.
- Direct deterministic WebAssembly binary encoding in `src/xax_wasm.py`; no WAT, external compiler, imports, libc, allocator, or XAX runtime.
- Dispatcher-based CFG lowering, direct calls, subword masking, static one-page stack-storage lowering for acyclic calls, and Node-isolated execution.
- Stable WebAssembly hashes: 185-byte branch/call module and 78-byte stack-memory module; both M4 semantic vectors execute with identical results on both targets.
- Canonical AArch64 bare-metal target package with AAPCS64 argument/result registers, 16-byte stack alignment, no shadow space, and raw callable load-image profile.
- Direct deterministic AArch64 encoding in `src/xax_aarch64.py`: stack frames, link-register preservation, branches, calls, wrapping 32/64-bit arithmetic, and M3 stack memory.
- QEMU 11.0.1 executes the same branch/call and stack-memory programs on a `virt`/`cortex-a72` machine; Capstone 5.0.9 disassembly is stored. The invocation wrapper alone uses semihosting.
- Stable AArch64 hashes: 212-byte branch/call image and 44-byte stack-memory image; results match x86-64, WebAssembly, and reference execution.
- `xaxc verify`, `xaxc inspect`, and `xaxc run` entrypoints.
- Bounded per-function node queries with generation-scoped local handles, deterministic pagination, authoritative operation/literal facts, and exposed-entity accounting.
- Deterministic bounded direct-`users` queries backed by a per-root reverse-reference index and generation-scoped object handles.
- Deterministic bounded `callers`/`callees` queries for standalone functions return only generation-scoped `F*` handles, support continuation, update entity accounting, and make exposed function handles valid read-set members.
- Bounded `operands` queries accept exposed node handles and return only graph-local value handles plus authoritative local type handles. Results paginate deterministically, update entity accounting, join transaction read sets, and reject stale node/value/type handles after commit.
- `type` queries accept exposed `T*` handles and return authoritative local facts for bits, pointers, general domain-instance effects, and general kind/state/flag/transition resources. Nested pointer element types remain local handles; no persistent CID is exposed. Type reads update entity accounting, join transaction read sets, and reject stale handles after commit.
- `effects` queries accept exposed node handles or function-bound node handles, report pure nodes explicitly, return authoritative frontier input/output values for stack and general effect/resource operations, and expose derived function domain-instance/return/trap summaries. Nested value/type handles join transaction read sets; query accounting and stale rejection are deterministic.
- One-hop `neighborhood` queries accept exposed node handles and return deterministic operand/result handles with explicit effect-input/effect-output relations. A caller-supplied entity limit, continuation, query accounting, read-set bindings, and stale-handle rejection are enforced without exposing persistent CIDs.
- Bounded `expand` queries accept exposed value handles, an explicit `producer` or `users` direction, positive depth, entity limit, and continuation. Deterministic breadth-first traversal alternates node/value handles, labels producer/user/operand/result relations, deduplicates revisited entities, updates read-set bindings/accounting, rejects stale handles, and exposes no persistent CIDs.
- Bounded `invalidate` queries accept exposed function or object handles and traverse the existing reverse-reference index transitively. Deterministic dependent object handles paginate under an entity limit, join read sets, reject stale handles, and expose no persistent CIDs.
- Bounded retained-generation `diff` queries compare any retained verified reader with the current root. Removed and added object kinds are returned in deterministic CID order through opaque `D*` handles with continuation; unavailable bases reject, and persistent CIDs are not exposed.
- Bounded `repair_neighborhood` queries paginate the deterministic local handles already attached to rejected-transaction diagnostics. Stale-root and read conflicts include the root/read handle plus mutation targets; attribute conflicts identify the target. No additional persistent CID is exposed.
- Every implemented workspace query records exact response bytes using a compact sorted-key JSON bootstrap projection. The API accepts an optional exact serialized response-byte budget: paginated queries shrink to the largest positive-progress prefix that fits and return continuation; non-paginated or too-small pages fail deterministically with `XAX.WORKSPACE.RESPONSE_BUDGET`. Only returned handles are published and only returned response bytes are charged. This framing is removable tooling, not authoritative XAX source; without a byte budget the two-page three-node vector remains 472 bytes.
- The `root` query atomically returns `R0`, the explicit canonical root identity, and workspace generation. Target, platform, and configuration contexts are individually classified unavailable until bound; the fixed response is 249 bootstrap bytes before and after a commit.
- A workspace may bind one separately verified native target package. Target-qualified `layout` queries return derived byte size/alignment for standard `bits<8|16|32|64>` and pointer forms, classify absent targets/unsupported forms unavailable, reject stale type handles, and identify the target CID. x86-64 and wasm32 pointer layouts differ as 8 and 4 bytes.
- Target-qualified `cost` queries report operation identity and package-declared support authoritatively. Numeric instruction cost, latency, and code bytes remain explicitly unavailable because current target packages encode no cost model; missing targets and stale node handles are handled deterministically.
- `proof` queries accept `R0` or exposed current-generation entity handles and report verified-under-current-root status plus bootstrap verifier identity authoritatively. Formal proof artifacts remain explicitly unavailable; stale handles reject and no persistent entity CID is exposed.
- Artifact provenance uses the shared tooling-only `ArtifactSemanticRange` / `MappableArtifact` interface across x86-64 raw load images, AArch64 raw load images, and WebAssembly modules. `ArtifactProvenanceBinding` records the exact semantic root, target/configuration CID, opaque explicit compiler/lowering V1 identities, SHA-256 emitted-artifact digest, and retained ranges; a compact SHA-256 binding identity commits to the binary dependency record. Same inputs reproduce the identity; root-only, target, or lowering changes alter it, while same-generation compiler/lowering mismatches stale mapping/read-set reuse. Each backend retains exact half-open function spans and node spans only where a node directly emits attributable bytes; emitted bytes are unchanged. Workspace `artifact`, `map_semantic`, and `map_artifact` use one target-neutral query contract, generation-local `A<generation>.<function-index>` handles, bounded pagination, read-set participation, and dependency staleness. On the common 32-bit stack vector: x86-64 maps function/store/load to `[0,43)` / `[12,21)` / `[21,30)`; AArch64 to `[0,44)` / `[12,20)` / `[20,28)`; WebAssembly to body `[39,78)` / `[56,63)` / `[63,70)`. Stack allocation/lifetime semantics and WebAssembly container bytes without exact semantic contributors remain unavailable rather than guessed.
- `entity` queries inspect already-exposed function, object, node, value, type, and artifact handles through one generation-checked entrypoint. Results contain only minimal authoritative/derived kind/fact views and local cross-references; persistent semantic CIDs are not exposed.
- Atomic expected-root transactions for canonical handle-ordered batches of wrapping-operation substitutions, constant-literal edits, typed operand/use replacement, and the first typed pure-node deletion across standalone functions, with explicit local-handle read sets, per-mutation attribute/relation/containment preconditions, duplicate-target rejection, private candidate verification, stale/read-conflict rejection, generation invalidation, and protocol-byte accounting.
- `ReplaceUse` changes exactly one node operand relation using an explicit operand index, expected old `ValueRef`, and replacement `ValueRef`. Wrong-old relations reject as `XAX.WORKSPACE.RELATION_CONFLICT`; type/dominance incompatibilities flow through the ordinary graph verifier before publication. The Python carrier is bootstrap tooling only, not XAX source.
- `DeleteNode` removes exactly one current pure constant/wrapping-arithmetic node using an explicit expected block/node containment precondition. Wrong containment rejects as `XAX.WORKSPACE.CONTAINMENT_CONFLICT`; any ordinary operand, terminator value, or control-edge argument use rejects as `XAX.WORKSPACE.DELETE_USE_CONFLICT`. Surviving node-result references are deterministically renumbered and the rebuilt candidate passes the ordinary verifier before publication. The Python carrier is bootstrap tooling only, not XAX source.
- `InsertPureNode` inserts one pure constant or wrapping-arithmetic node immediately before an existing current node under exact expected block/index preconditions. Surviving old node references are deterministically shifted. `TransactionValueRef` gives another mutation in the same transaction a nonpersistent integer-scoped reference to the inserted result; it is resolved only while constructing the private candidate and is never published as a semantic/workspace identity. Wrong position rejects as `XAX.WORKSPACE.CONTAINMENT_CONFLICT`, and type/dominance legality remains the ordinary graph verifier's responsibility.
- `DisconnectEdgeArgument` / `ConnectEdgeArgument` edit one block-terminator edge argument in private candidate state. The disconnect carries exact expected block, edge index, argument index, and old graph-local `ValueRef`; the connect carries the same position plus a graph-local or `TransactionValueRef` replacement. Wrong block/edge position rejects as `XAX.WORKSPACE.CONTAINMENT_CONFLICT`; wrong argument index/old value rejects as `XAX.WORKSPACE.RELATION_CONFLICT`; branch arity/type and dominance remain ordinary verifier obligations. A matching pair may share one node anchor in the same transaction; request ordering does not affect the candidate root.
- Copy-on-write mutation retains unchanged semantic objects while rebuilding the changed constant when needed plus graph/function/module/root ancestors. Deterministic candidate roots and structured conflict diagnostics are tested.
- Mutation input order does not affect candidate root or transaction size. Every batch precondition is checked before rebuilding; empty, duplicate, cyclic-topology, or partially invalid batches reject without publication.
- Disjoint functions and standalone caller/callee pairs may be edited in one transaction. Edited functions rebuild in call-dependency order, preserving caller-local edits while substituting edited callees; shared callers/modules/root rebuild once. Direct caller/callee output roots remain identical under reversed mutation order.
- Transaction results return every changed function CID in deterministic old-CID order; the compatibility `changed_entity` view is available only for single-function transactions.
- Changed function CIDs propagate through complete acyclic `call.direct` caller chains via the reverse-reference index; every affected graph/function/module/root is rebuilt once per final dependency state. Only newly created/rebuilt reachable objects are then verified; unchanged objects retain the verification established when the workspace root was opened. Unsupported recursion-group caller topology rejects without publication.
- Transaction results and workspace accounting record exact frontier objects examined by the verifier. A full-store verifier remains the regression oracle, and candidate-verification failure rejects atomically without changing the root.
- Explicit retained-generation rebase translates previously exposed node/object/function/value/type handles only when their persistent function/object identities remain reachable and unchanged after independent commits. Mutation preconditions are rechecked against the current root; changed targets, changed read-set entities, and dependency-rebuilt functions reject with deterministic rebase-conflict diagnostics.
- Transactions may use a workspace-local `R0.<generation>` expected-root alias instead of retransmitting the 32-byte root. Byte-root transactions remain supported. Alias freshness is checked before candidate work and again at the final atomic compare, so an ABA sequence that restores identical root bytes still rejects the stale generation.

- `SpecializeFunction` clones one current standalone straight-line single-block function containing only constants and wrapping arithmetic under explicit `(parameter index, expected type, constant value)` arguments. Specialized parameters become constant nodes and disappear from the clone interface. The clone remains private during candidate verification, is published alongside the unchanged source, does not rewire callers, has deterministic content identity/accounting, participates in stale-root/read-set and retained-generation rebase checks, and uses the ordinary verifier. This is workspace semantic construction only, not general compile-time XAX/META.


- M12 optimizer service in `compiler/src/xax_optimizer.py` implements deterministic constant folding, wrapping identities, block-local exact CSE, pure-node DCE, constant-branch CFG simplification, and conservative pure single-block direct-call inlining. Effect/resource/atomic regions are preserved conservatively and excluded from current search/inlining.
- Canonical kind-10 build form 7 is an `optimization_policy` carrying code-size objective ID plus explicit pass/search/candidate/memory/polynomial/inlining budgets and a deterministic flag. Profile observations remain tooling-only and are not serialized into canonical program/build semantics.
- Target-aware code-size selection lowers each verified candidate through the existing target backend and measures its exact emitted function extent. The current cost report is explicitly a lowering-derived estimate, not latency/throughput/energy calibration.
- The first bounded higher-effort path enumerates pure one-block `add.wrap`/`sub.wrap`/`mul.wrap` expressions and validates candidates by the ordinary verifier plus exact polynomial equivalence over `Z/(2^N)` under a declared polynomial-term budget. Invalid/non-equivalent candidates are rejected without altering accepted output.

- Generic operation 30 `target` references an exact target package and carries target-defined operation ID, execution scope, source memory space, and destination memory space. The core verifier checks declared signatures, exact supported scopes/spaces, legal resource-state transitions, and exact effect continuation without knowing accelerator opcodes.
- Canonical target profile 3 / architecture 4 `simt32-packet-accelerator-v1` declares 32-lane execution, device/workgroup scopes, host/global/workgroup memory spaces, and six target-defined contracts for allocation, H→D transfer, launch, synchronization, D→H transfer, and release. No target runtime dependency is declared in this revision.
- `compiler/src/xax_accelerator.py` emits the deterministic `XAXA\x01` deployment packet directly. The fixed M13 path uses an explicit device effect and a linear buffer resource through all six operations; the deterministic harness executes the target-defined wrapping-add launch for conformance only.
- Accelerator deployment is artifact kind 2 and uses the ordinary package/build snapshot and provenance path plus a versioned lowering identity. Workspace artifact/mapping queries consume the same target-neutral `MappableArtifact` ranges used by CPU/WebAssembly targets.

### Build and test commands

```text
cd compiler
PYTHONPATH=src:. python -m py_compile src/*.py tests/*.py benchmarks/*.py bootstrap/*.py
PYTHONPATH=src python -m unittest tests.test_xax_selfhost -v
PYTHONPATH=src python bootstrap/generate_m14.py
PYTHONPATH=src python -m unittest discover -s tests -v
SOURCE_DATE_EPOCH=946684800 python -m pip wheel . --no-deps --no-build-isolation --wheel-dir dist
```

Since ADR-114 the raw Win64 images also execute on Linux x86-64 hosts (a harness call thunk), and AArch64 raw images run in Unicorn when `qemu-system-aarch64` is absent (`pip install unicorn`). The RISC-V tests need Unicorn, and the JVM tests need `java` and `javac`. M14's `xax-semantic-image-v1` closure tests themselves are host-portable under the approved Python seed execution environment.

### Executed test state

- 2026-09-30 Linux x86-64 / Python 3.13.5 final M14 repository contains **239 test methods**.
- Basic Python syntax/import compilation passed for `compiler/src`, `compiler/tests`, `compiler/benchmarks`, and `compiler/bootstrap`.
- M14 narrow gate on the final repository state: **7/7 passed**. This includes graph introspection/capability checks, executed B2–B5 recursive evidence, committed compiler/evidence integrity, and repository-source-independent reconstruction through the committed seed runtime.
- The broad unfiltered regression was executed before the final two artifact-integrity assertions were added: **237 tests**, with exactly the same **8 environment-only execution errors** as M13 (6 Windows x86-64 native execution cases and 2 AArch64/QEMU cases). No M14 or hash regression appeared.
- Final applicable regression on the exact final code/test state, excluding only those same 8 host-bound cases: **231/231 passed** in **13.371 seconds**. The current total is 239 tests: 231 executed applicable passes plus 8 unavailable host-bound cases.
- Executed M14 recursive evidence: closure target `xax-semantic-image-v1`; compiler function `4300342f92f9ba32bcefbb45af4aad117a3bbf3699bd66266b25cefdc874b6fc`; compiler root `097da62f7ba9832620f5d202297fc522783ed5b4c9e68f8da6b77515b185164d`; generation 0/1/2 canonical-store BLAKE3-256 `6340c903f5da3e8aaf4d8ae886694a0d858687fc5c5520662a018518693f4788`; all three roots are identical; all **4/4** fixed-policy function vectors match.
- The committed compiler image is **2,020 bytes**, SHA-256 `05eb15404836e9f77b2f2931489859c43c0f75dcb00c891504e9ddcdd427cd07`. The immutable seed runtime is **46,255 bytes**, SHA-256 `4e0c64d6f360359cc263c39817ec8cbe4cc3069edf20823755755c4d2707fe52`, BLAKE3-256 `eb8157fd2a00fcca5666ea574b7641b4adcb43382f5fbb60f8addead5f04b7b6`. The evidence JSON is **3,240 bytes**, SHA-256 `36c2a9a57aea432250ff7a1595e19535ed1d37f2aa7588cd4edd1f01710c6dfa`.
- The M14 artifact generator was run twice after the final evidence-wording correction; compiler image, seed archive, and evidence JSON hashes were byte-identical across both runs.
- Deterministic wheel reproducibility passed twice with `SOURCE_DATE_EPOCH=946684800`: `xax_compiler-0.1.0-py3-none-any.whl`, **117,715 bytes**, SHA-256 `fa4add6e966ca09fe5df6c02043e91d333f0726ec92f681a03bf7251e4a4a34e`. The build used setuptools 82.0.1.
- Tiny AI-native benchmark validation on 2026-09-30: focused tests pass **7/7** and the full compiler suite passes **246/246**.
- OI-02 granularity harness on 2026-10-01 (Windows x86-64, Python 3.12.10): focused tests passed **4/4** and the full compiler suite **257/257** in 36.8 seconds; after `call_indirect`, focused **6/6** and full suite **276/276** in 45.1 seconds. The completed fourth `block` candidate now passes the focused OI-02 suite **7/7** in the current repository; no new full-suite pass is claimed for this later edit.
- OI-03 recursion-carrier harness and verifier enforcement on 2026-10-01 (Windows x86-64): focused tests passed **10/10**; the historical concurrent full-suite run saw one OI-02 evidence mismatch while `call_indirect` was being added. That OI-02 evidence mismatch is no longer present; the current OI-02 focused reproduction test passes.
- OI-04 type-vocabulary harness on 2026-10-01 (Windows x86-64, Python 3.12.10): pre-dictionary focused tests passed **7/7** and the full compiler suite passed **271/271** in 39.2 seconds. For the later store-wide CID-dictionary edit, the OI-04 suite passes natively on the current host. A new broad-suite run was attempted but exceeded this host's execution window, so no new full-suite pass is claimed.
- OI-07 DMA-vocabulary harness on 2026-10-01: focused tests pass **7/7**. The non-coherent split-memory and coherent shared-memory target packages both verify, compile deterministically, and execute **4/4** fixed DMA vectors; omitting non-coherent cache clean or either target's synchronization rejects by resource/target type state. Portable core/workspace/build/optimizer/bootstrap/selfhost plus OI-05/OI-06/OI-07 regression passed **265 tests with 1 existing skip** after excluding exactly the same 8 host-bound execution cases. In addition, all six non-evidence OI-02 tests passed. The OI-02 committed-evidence replay exceeded this host's execution window. No semantics or tests were weakened to hide those environment/tooling limits.
- OI-08 effect partition/edge-encoding harness on 2026-10-01: focused tests pass **8/8**. Syntax compilation passed for all compiler source, benchmark, and test modules. The broad core/workspace/build/optimizer/bootstrap/selfhost/accelerator plus OI-05/OI-06/OI-07/OI-08 run produced **260 passes** and exactly the same **8 host-bound execution failures** (6 Windows x86-64, 2 AArch64/QEMU); rerunning with only those eight collected node IDs deselected produced **260/260 passed**. The portable non-evidence OI-02/OI-03/OI-04 subset added **24/24 passed**, and the AI-native test module added **13 passed / 1 existing skip**. No semantic test was weakened or skipped to make OI-08 pass.

### Known gaps

- Workspace specialization is deliberately restricted to one explicit-constant clone of a standalone straight-line single-block constants/wrapping-arithmetic function. It does not evaluate calls, control flow, effects/resources, target queries, types as values, or arbitrary compile-time XAX; it does not automatically rewire callers or implement specialization caching policy.
- No external normative fixture corpus exists yet; current vectors are implementation-local.
- Switch and checked/saturating arithmetic remain unimplemented. General target profiles now implement sum values; x86-64 and AArch64 general profiles also lower bounded indirect calls. wasm32 indirect-call lowering, recursion-group ABI, and native multi-result ABI remain outside this completion.
- Stack-memory proof flow remains deliberately limited to one transferred pointer/range and its fixed direct-call contracts. Multiple pointer alias classes, checked/raw access forms, and a second memory model remain absent. General resources/effects have cross-block flow and derived direct-call summaries, but no persistent summary objects or recursive summary fixed point.
- Legacy `x86_64-windows-load-image-v2` and `aarch64-baremetal-load-image-v1` keep their original bounded scalar ABIs for compatibility. The general profiles (`x86_64-windows-load-image-v5`, `aarch64-baremetal-load-image-v2`, `wasm32-core-module-v2`, and Android arm64 shared v4) add pointer/float/product/sum values and target ABI aggregate classification. Native general functions still expose at most one machine return; recursion-group ABI and native multi-result ABI remain absent. x86 remains a raw load image; bare-metal AArch64 remains a raw load image; Android uses the separate ET_DYN emitter.
- Target instruction semantics/encodings still reside in removable Python bootstrap code. M12 can derive exact emitted function byte extents through target lowering, but target packages still do not encode calibrated latency/throughput/energy cost models.
- WebAssembly stack storage uses deterministic static linear-memory offsets and rejects direct-call cycles. Reentrant/recursive stack lowering is absent.
- Store parser loads container bytes into memory, though it decodes object bodies lazily.
- Prototype ULEB decoder limits values to ten encoded bytes.
- M6 queries inspect roots/entities, nodes/operands/results/effects/types, users/callers/callees, bounded neighborhoods/expansion/invalidation, retained-generation diffs, and target-neutral semantic/artifact mappings. Compatible unchanged entities can rebase from any retained generation; changed entities reject rather than guess. `Workspace.save/load` durably round-trips canonical store bytes atomically. Artifact indexes, candidate state, and retained history remain process-local; recursion-group edits, changed-entity merge, workspace-integrated general META transactions, and multi-process commit coordination remain unsupported.
- M9 construction currently emits only constant-return functions; it does not yet expose arbitrary type/block/operation/module/target constructors, persistent on-disk compile-time caches, scoped introspection views, or general workspace transaction integration. Its memory accounting is a deterministic evaluator-frame bound, not measured host process memory. OI-14 and OI-15 remain open.
- M10 logical requirements deliberately support only the deterministic exactly-one-candidate rule; version/compatibility algebra, coexisting logical versions, registry discovery, persistent/remote caches, arbitrary build-time XAX action graphs, publication, real signing implementations, OS sandbox adapters, and action-level provenance remain unavailable. Signature algorithms are explicit caller-supplied verification hooks. OI-23, OI-24, and OI-30 remain open.
- M11 remains historical B0/B1 evidence for its arithmetic-folding component. M14 later establishes B2–B6 only for `xax-semantic-image-v1`; the legacy x86-64, AArch64, WebAssembly, and accelerator lowering/emission paths remain Python bootstrap/reference implementations and are outside that closure claim. Diverse-double-compilation trust evidence remains unavailable under OI-27.
- M12 search is restricted to pure one-block same-width wrapping integer polynomial expressions with one or two parameters and constants 0/1/2. The exact polynomial validator is intentionally independent of target lowering but is not a general solver/proof object. Interprocedural optimization only inlines verified pure single-block direct calls. Profile data currently contains call weights only. OI-17, OI-18, and OI-19 remain open.
- M6 mutation handles batches across disjoint functions and standalone call-dependency DAGs. Recursion-group callers and other unsupported parent kinds reject. Frontier verification currently relies on the restricted mutation vocabulary preserving the verified old DAG; generalized insert/connect/disconnect mutations will require explicit candidate reachability/cycle frontier checks.
- Runtime ABI layout now covers byte-sized bit/float/pointer values plus recursive tuples, arrays, and tagged sums under the general target profiles. Arbitrary non-byte-sized runtime fields, user-declared packed/over-aligned/explicit-offset layouts, platform/configuration-dependent record definitions, and package-defined custom alignment rules remain unavailable.
- Current target packages still carry no calibrated numeric cost model. M12 adds a tooling-side lowering-derived exact function-size oracle for candidate selection, while workspace `cost` and target packages do not yet claim instruction latency, throughput, energy, or predictive magnitude calibration. OI-17 remains open.
- `proof` reports successful verifier status retained by the workspace, not a portable proof object, proof certificate, or independently checkable derivation. Each successful proof query also publishes an ephemeral `P<n>.<generation>` read-dependency handle backed privately by the exact semantic subject, observed root, and explicit verifier identity. Subject proof reads may survive unrelated commits only when the same content-addressed subject/verifier dependency remains valid; root proofs invalidate on any root change; changed proof reads reject distinctly as `XAX.WORKSPACE.PROOF_CONFLICT`.
- OI-05 adds an optional non-semantic proof-cache sidecar for successful object-verification facts. Keys contain verifier identity, exact subject CID, and exact direct-reference CID tuple; cache bytes are canonical/integrity-checked but never enter the semantic store/root. `StoreReader` may carry the cache, `Workspace.load/save` may persist it separately, and local commits replace/prune only affected proof entries. Missing/stale entries recompute and corrupt sidecars reject explicitly. On the committed 96-function evidence workload, the cache is 33,639 B versus a 42,155 B program store; a one-function edit invalidates/writes 5 entries while reusing 286 objects. OI-05 is closed; the sidecar remains optional because its storage/maintenance cost is material.
- M8/OI-11 atomic lowering exists only for aligned system-scope 32/64-bit x86-64 stack storage; seq-cst load is the sole bounded-inline case and the remaining implemented x86-64 cases are native. AArch64/WebAssembly atomics, shared pointer parameters, runtime-assist packages, additional bounded-inline cases, GPU scopes, external thread/lock/channel fixtures, and target cost/timing guarantees remain unavailable rather than guessed.
- Handler policy fields are explicit target data, but only the current x86-64 entry contract is implemented; a second interrupt architecture and persistent timing/interrupt-mask proof representation remain absent. The litmus/race corpus is implementation-local and does not close OI-12 or OI-29. OI-11 remains open for its own measured latency and multi-architecture implementation evidence.

- M13 proves one synthetic non-CPU deployment target and target-package contract path only. It does not execute on physical GPU hardware, normalize multiple vendor scope lattices, lower general kernels, prove coherence/barrier semantics across devices, or calibrate accelerator cost/performance. OI-13 and OI-16 remain open.

### Latest benchmark status

- **OI-05 proof-cache persistence (2026-10-01):** `compiler/benchmarks/oi05_proof_cache_evidence.json` records seven raw samples per arm over a deterministic 96-function workload. Median verifier-only cold/warm is 92.65/42.46 ms; restart-inclusive load+verify 135.98/124.27 ms; compiler-only cold/warm 127.55/79.36 ms; restart-inclusive load+compile 171.70/162.73 ms; build-only cold/warm 218.56/171.81 ms; restart-inclusive load+build 319.64/253.19 ms. A local edit verifies 5 objects, reuses 286, invalidates/writes 5 cache entries, and reduces the following compile from 127.61 to 81.68 ms while adding about 2.5% commit-time maintenance in this run. Program/build cache sizes are 33,639/34,123 B (79.8%/79.5% of their stores). Artifact/provenance identity is unchanged. These are host timing observations, not normative thresholds.


- 2026-09-29 narrow specialization smoke (`compiler/benchmarks/m6_specialize_smoke.json`): 479 bootstrap query bytes, 4 exposed entities, 15 transaction bytes, 5 touched/verified objects, 5 reused objects, stable specialized CID `28e05c5b4a7dceca1ab59e4e7522d072ab1fc1c20dc2decb7a2e372f1bac0942`, and result 8 while source/caller behavior remained unchanged. This is deterministic non-timing accounting and semantic-execution evidence only; no META or performance claim.
The separate deterministic M6 accounting smoke measurement exposed 4 entities in 534 bootstrap response bytes, validated a 4-handle read set, encoded a 101-byte three-mutation transaction, created 6 objects, and reused 2 objects; raw data is `compiler/benchmarks/m6_workspace_smoke.json`. No timing or runtime-performance conclusion is claimed.

The first relation-mutation accounting smoke (`compiler/benchmarks/m6_relation_transaction_smoke.json`, reproduced by `bench_relation_transaction.py`) records one generation-root `ReplaceUse` transaction at **24 bootstrap bytes**. In its one-caller fixture it changes the direct callee result for `(2,3)` from 5 to 6, rebuilds/verifies 6 affected objects, and reuses 1 reachable object. This is non-timing accounting/conformance evidence, not a token or performance result.

The first deletion accounting smoke (`compiler/benchmarks/m6_delete_node_smoke.json`, reproduced by `bench_delete_node.py`) records one generation-root `DeleteNode` transaction at **17 bootstrap bytes**. In its one-caller fixture it removes an unused constant node (2 nodes → 1), preserves the direct callee result for `(2,3)` at 5, rebuilds/verifies 6 affected objects, reuses 2 reachable objects, and retains one direct caller relationship. This is non-timing accounting/conformance evidence, not a token or performance result.


The first insertion accounting smoke (`compiler/benchmarks/m6_insert_node_smoke.json`, reproduced by `bench_insert_node.py`) records **576 bootstrap query bytes** for the node/type context and a **43-byte** generation-root two-mutation transaction that inserts a constant before a stable anchor and replaces a later operand with transaction-local result `I4.R0`. The fixed fixture changes from 3 to 4 nodes and result 5→12, rebuilds/verifies 5 affected objects, and reuses 4 reachable objects. This is non-timing accounting/conformance evidence, not a compile-time or runtime-performance result.

The first control-edge argument accounting smoke (`compiler/benchmarks/m6_edge_argument_smoke.json`, reproduced by `bench_edge_argument.py`) records **301 bootstrap query bytes** for two node handles and a **39-byte** generation-root disconnect+connect transaction. In its one-caller fixture it changes edge argument 0 from source parameter 0 to source parameter 1 and changes the callee result for `(2,3,300)` from 2 to 3, rebuilds/verifies 6 affected objects, reuses 4 reachable objects, and retains one direct caller relationship. This is non-timing accounting/conformance evidence, not a compile-time or runtime-performance result.

The candidate-only verification accounting smoke (`compiler/benchmarks/m6_candidate_verify_smoke.json`, reproduced by `bench_candidate_verify.py`) records **424 bootstrap query bytes** for three node handles and a **26-byte** generation-root candidate transaction. Candidate verify touches/verifies 4 objects, reuses 4 reachable objects, returns `C0.0`, and leaves canonical root/generation unchanged; explicit rollback also leaves canonical root/generation unchanged. The same ordinary transaction then commits successfully and changes result 5→6. Candidate verification accounting is separate from ordinary commit accounting. This is non-timing accounting/conformance evidence, not a compile-time or runtime-performance result.

The same-block pure-node move accounting smoke (`compiler/benchmarks/m6_move_node_smoke.json`, reproduced by `bench_move_node.py`) records **424 bootstrap query bytes** for three node handles and a **28-byte** generation-root `MovePureNode` transaction. It moves constant 3 immediately before constant 2, remaps the arithmetic operands by original producer identity, preserves the callee result at 5, rebuilds/verifies 6 affected objects, reuses 4 reachable objects, and retains one direct caller relationship. This is non-timing accounting/conformance evidence, not a compile-time or runtime-performance result.

The proof-dependency accounting smoke (`compiler/benchmarks/m6_proof_dependency_smoke.json`, reproduced by `bench_proof_dependency.py`) records a **299-byte** bootstrap `proof` response exposing local dependency `P0.0` without a persistent semantic CID. A one-mutation transaction guarded by that proof dependency is **22 bootstrap bytes**, changes the fixture result from 5 to 6, rebuilds/verifies 4 affected objects, reuses 4 reachable objects, and then rejects reuse of the invalidated proof as `XAX.WORKSPACE.PROOF_CONFLICT` / `WORKSPACE-PROOF-DEPENDENCY`. This is non-timing accounting/conformance evidence, not a formal-proof, token, or performance result.


The response-budget accounting smoke uses the same three-node query to show the bound/cost tradeoff explicitly: the unbounded one-page response is 424 bootstrap JSON bytes; with an exact 178-byte budget the deterministic positive-progress pages are 171/171/178 bytes (one entity each, continuations 1/2/none), totaling 520 returned bytes. Raw data/reproducer: `compiler/benchmarks/m6_response_budget_smoke.json` and `compiler/benchmarks/bench_response_budget.py`. This is transport accounting only and is not a token or timing result.

The deterministic x86 artifact-mapping accounting smoke emitted the unchanged 43-byte stack image and issued 7 artifact/mapping queries exposing 9 local entities in **2,499** bootstrap response bytes after explicit dependency attribution was added. The artifact response is 564 bytes; function mapping 282; unavailable stack-allocation mapping 223; store mapping 285; and the two one-entity reverse-mapping pages 290/297 bytes. Raw data and reproducer are `compiler/benchmarks/m6_artifact_mapping_smoke.json` and `compiler/benchmarks/bench_artifact_mapping.py`. This increase versus the earlier 1,713-byte record is preserved as attribution overhead, not hidden. A second cross-target accounting smoke runs the identical seven-query shape for all three emitted formats: x86-64 2,499 response bytes, AArch64 2,502, and WebAssembly 2,495, each exposing 9 entities and preserving the target-specific exact ranges listed above. Raw data/reproducer: `compiler/benchmarks/m6_artifact_mapping_cross_target.json` and `compiler/benchmarks/bench_artifact_mapping_cross_target.py`. This comparison is accounting/conformance evidence only; it is not a runtime benchmark.

The 2026-09-30 M7 proof-erasure check compares a bits-only baseline with an otherwise equivalent resource/effect lifecycle for each backend. Emitted bytes are identical: x86-64 **25/25** (`6d9e24dc5ddc2dbe5c55f3e8e932e162a6f1ed3033fd4eaedfaf730100ba2fc0`), AArch64 **28/28** (`fb5970c1e6ab2c3be407a4a0a7ef6003051549e163cc76811138a552d3ca68db`), and WebAssembly **59/59** (`40997b5662863f0ba9253c23bf4e915b1e32c0a2878f0e4635d00063532bfc88`). This is deterministic erasure evidence, not a performance result.

The 2026-09-30 M8 deterministic atomic smoke (`compiler/benchmarks/m8_atomic_smoke.json`, reproduced by `bench_m8_atomic.py`) emits a **108-byte** x86-64 image with SHA-256 `3766932e195970e563376f48093c6ccf479aa838d08845b70571a8903266d938`. Reference and isolated native execution both return **8** for `(5,3,11)`; the record declares zero runtime assists. This is artifact/execution evidence only, not a synchronization-cost, latency, throughput, or cross-target performance result.

The final M8 reproducible-wheel check with `SOURCE_DATE_EPOCH=946684800` passed; the produced `xax_compiler-0.1.0-py3-none-any.whl` is **75,365 bytes**, SHA-256 `7f812534ddd002efbaa29510071f5bcf0886e70da67debfcca5d7ceb40a82db4`. An earlier ad hoc dirty/non-normalized wheel comparison remains discarded as invalid evidence.

The 2026-09-30 M9 deterministic compile-time smoke (`compiler/benchmarks/m9_comptime_smoke.json`, reproduced by `bench_m9_comptime.py`) performs **8 evaluator steps**, confirms a memoized cache hit, constructs three canonical objects, materializes function CID `03dfe6520ab043dd40d391d8834a41ce4314481ce6d7cc8dd8bf15ea560b5adc`, and emits a **35-byte** x86-64 image with SHA-256 `6fba4d01d380cba2d2dc500f6ac96b6cdee1df35e810e587ee517be248bf754e`. Reference and isolated native execution both return **44**; target inspection reports `add.wrap` supported. This is deterministic construction/cache/artifact evidence, not compile-time or runtime performance evidence.

The final M9 reproducible wheel built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: **79,608 bytes**, SHA-256 `407922eb7017f5a0bb841fa7b69e915654afd0bf14c19d4e0b7e8f4143ac5a67`.

The 2026-09-30 M10 deterministic package/build smoke (`compiler/benchmarks/m10_package_build_smoke.json`, reproduced by `bench_m10_package_build.py`) creates canonical package/request/snapshot/provenance objects and verified cache entries for x86-64 and WebAssembly. Repeated builds are byte-identical; cross-target cache keys differ. The x86-64 snapshot/build/artifact are `0441036881fb4ca91a8f3acf52d0bcb8b076e1a92592039da0a11a6668767349` / `cf3528c16cc24b16c341568282b11871ad49079b5034722ef88bf8e8158dd3be` / **35 bytes**. WebAssembly uses `0c7823663324f58e25e73e477356407f4e004720d245d23d5517bb674082c117` / `92b705a924300f62ac1897f0a855486054f94d6e1e509a4a6fe9ee707a7be590` / **62 bytes**. This is deterministic identity/artifact/cache evidence, not performance or sandbox-portability evidence.

The final M10 reproducible wheel built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: **89,076 bytes**, SHA-256 `05d55cc76e28d3e677465c37afe06af5820a41b112a3e2a8dbab5dfd653cb482`.

The 2026-09-30 M11 deterministic bootstrap evidence (`compiler/bootstrap/m11_bootstrap_evidence.json`, reproduced by `compiler/benchmarks/bench_m11_bootstrap.py`) records an **820-byte** authoritative XAX program store, **1,566-byte** fixed hermetic WebAssembly snapshot, **144-byte** seed-built artifact with BLAKE3-256 `3f9f35e6fe8c8ec00e0490fa3e9f9b613255f6ab930c8d8ab2b9d18a221be09a`, repeated build identity, exact provenance/tool roots, and **6/6** matching seed-versus-hosted conformance vectors. This is B0/B1 artifact/conformance evidence only, not recursive self-hosting, fixed-point, bootstrap-minimality, timing, or runtime-performance evidence.

The final M11 reproducible wheel built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: **92,769 bytes**, SHA-256 `7be816707f5e4270d4cfd94be3591461410b76ecc5dfe3a1f57fa8630f450d97`.


The 2026-09-30 M12 deterministic optimizer evidence (`compiler/benchmarks/m12_optimizer_evidence.json`, reproduced by `compiler/benchmarks/bench_m12_optimizer.py`) records policy root `924e070eceab1b9abba8c1cbb67fb2365fa7cc9f21362537f4b228bcdbd90dba`. On the fixed pure wrapping-arithmetic fixture, target-aware validated search changes exact emitted function extent from **59→43 bytes** for x86-64 and **36→32 bytes** for WebAssembly. Per target, 64 candidates were examined, 4 passed exact equivalence, 60 failed validation, 64 deterministic search steps were consumed, and peak deterministic search accounting was 6,560 bytes. Hot/cold profile data changes inlining profitability without appearing in canonical store bytes. This is code-size/validation/determinism evidence only, not runtime latency/throughput/energy, broad optimization quality, or calibrated cost-model evidence.

The final M12 reproducible wheel built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: **102,449 bytes**, SHA-256 `e21d519dff45f9972f4a094a2998cef26d6971c7fbdbd10d77041298875591ab`.


The 2026-09-30 M13 deterministic accelerator evidence (`compiler/benchmarks/m13_accelerator_evidence.json`, reproduced by `compiler/benchmarks/bench_m13_accelerator.py`) records target root `202e9d0db81107e8380f27ef1f233327c34fe8a1f56431d38814ec4ee6feee04`, program root `6e088c0ff84c0723a9c3b7f527bf2bd98b886f8e5846f0200f5b1ee2ecf7db5c`, and a deterministic **122-byte** deployment packet. The packet contains six explicit target operations (allocate, H→D, launch, synchronize, D→H, free), no runtime dependencies, and exact semantic ranges. All **6/6** wrapping-add conformance vectors match; unsupported execution scope and memory-space pair reject under the expected verifier rules. Evidence JSON SHA-256 is `58e12d090e82c330e554728638b4070c9514a73d5861fad56afdea3aa463ce9a`. This is artifact/semantic/conformance evidence, not physical-accelerator performance evidence.

The final M13 reproducible wheel built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: **109,836 bytes**, SHA-256 `b2180788ecfb0cc697f43613f6cd553f2b26ebd1f486739b8327319988db85e7`.

The 2026-09-30 M14 bootstrap evidence (`compiler/bootstrap/m14_selfhost_evidence.json`) records executed B2–B6 for the declared `xax-semantic-image-v1` closure target. The authoritative compiler image is 2,020 bytes; compiler root `097da62f7ba9832620f5d202297fc522783ed5b4c9e68f8da6b77515b185164d`; entry function `4300342f92f9ba32bcefbb45af4aad117a3bbf3699bd66266b25cefdc874b6fc`. Generation 0, 1, and 2 are byte-identical with BLAKE3-256 `6340c903f5da3e8aaf4d8ae886694a0d858687fc5c5520662a018518693f4788`; four independently compiled function vectors match. The committed immutable seed runtime reconstructs that compiler with repository Python sources removed from the import path and is itself deterministic at 46,255 bytes / SHA-256 `4e0c64d6f360359cc263c39817ec8cbe4cc3069edf20823755755c4d2707fe52`. This is self-hosting/closure/reproducibility evidence, not native-target performance, compiler-speed, or diverse-trust evidence. B5/B6 do not apply to the legacy native/WebAssembly/accelerator lowerers.

The final M14 reproducible wheel built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: **117,715 bytes**, SHA-256 `fa4add6e966ca09fe5df6c02043e91d333f0726ec92f681a03bf7251e4a4a34e`.

### M6/M7/M8/M9/M10/M11/M12/M13/M14 exit audit

- M6 exit is satisfied for the declared prototype: atomic local transactions, exact preconditions/conflicts, dependency-aware affected-frontier verification, bounded queries, candidate verify/rollback, narrow specialization, retained multi-generation diff/rebase for unchanged entities, and durable canonical store save/load have executable coverage.
- M7 exit is satisfied for the declared operation set: generic lifecycle/state transitions, affine/linear handling, split/join, domain-instance effect ordering and independence, cross-block flow, derived direct-call summaries, reference execution, deterministic diagnostics, and native/WebAssembly proof erasure have executable coverage.
- M8 exit is satisfied for the declared prototype slice: portable atomic operation/order verification, exact target capability rejection, x86-64 lowering without runtime help, race/litmus checks, explicit target handler contracts, workspace latency queries, and strict post-lowering profile rejection have executable coverage.
- M9 exit is satisfied for the declared prototype slice: identical explicit inputs/policy yield identical canonical results; all five mandatory budgets reject deterministically without commit; ambient authority is absent; declared non-reproducible input is explicit; invalid generated semantics fail the ordinary verifier barrier; memoization invalidates on semantic/tool identities; generated compile-time-only abstractions erase from the emitted function.
- M10 exit is satisfied for the declared prototype slice: identical resolver inputs reproduce roots/failure; complete local snapshots build offline; undeclared/mismatched external inputs and live network/clock/random effects reject in reproducible mode; cache/fetched content verifies exact identity; trust/provenance hooks are separate; no external manifest/build DSL exists.
- M11 exit is satisfied for the declared B0/B1 slice: the authoritative compiler component is canonical XAX semantic state; the fixed hermetic snapshot rebuilds it through the approved seed; exact program/package/request/target/profile/tool/provenance roots are recorded; and six seed-versus-hosted behavior vectors match. B2–B6 remain explicitly unclaimed.
- Final M11 validation on 2026-09-30: syntax/import checks passed; all **6/6 M11 checks** executed successfully across the gate; the final applicable regression passed **211/211** after excluding exactly 8 unavailable host-bound execution cases (6 Windows x86-64, 2 AArch64/QEMU); the M11 deterministic bootstrap record passed; and the wheel reproduced byte-for-byte at **92,769 bytes**, SHA-256 `7be816707f5e4270d4cfd94be3591461410b76ecc5dfe3a1f57fa8630f450d97`.
- M12 exit is satisfied for the declared optimizer slice: deterministic local/interprocedural transforms execute behind ordinary verification, explicit deterministic work/memory budgets constrain search, exact modular-polynomial validation rejects non-equivalent candidates before acceptance, target lowering supplies code-size ranking on two targets, and profile data affects profitability only.
- Final M12 validation on 2026-09-30: syntax compilation passed; M12 narrow tests passed **6/6** after one grouped optimizer fix; the final applicable regression passed **217/217** after excluding exactly the same 8 unavailable host-bound cases; deterministic optimizer evidence reproduced; and the wheel reproduced byte-for-byte at **102,449 bytes**, SHA-256 `e21d519dff45f9972f4a094a2998cef26d6971c7fbdbd10d77041298875591ab`.
- M13 exit is satisfied for the declared accelerator slice: one non-CPU target package carries topology/scopes/memory spaces/operation contracts; deployment encoding/build/provenance/workspace mapping use existing target abstractions; host/device transfer, synchronization, effect, and linear buffer ownership are explicit; unsupported scope/space behavior rejects deterministically; and the target declares no runtime dependency.
- Final M13 validation on 2026-09-30: syntax compilation passed; M13 narrow tests passed **7/7** after correcting two test-only rule assertions; the final applicable regression passed **224/224** after excluding exactly the same 8 unavailable host-bound cases; deterministic accelerator evidence passed **6/6** execution vectors plus both negative cases; and the wheel reproduced byte-for-byte at **109,836 bytes**, SHA-256 `b2180788ecfb0cc697f43613f6cd553f2b26ebd1f486739b8327319988db85e7`.
- M14 exit is satisfied for the declared `xax-semantic-image-v1` closure target: B2 recursive compilation executed; B3 fixed-policy equivalence passed **4/4** vectors; B4 reached exact byte identity across generations 0/1/2; B5 is satisfied by the XAX-hosted semantic-image materialize→verify→encode→finalize/build path with verifier/serializer retained as deliberate trusted META substrate; and B6 is satisfied at the declared immutable-seed boundary by reconstructing the release compiler without repository Python sources on the import path. The claim does **not** extend to legacy x86-64, AArch64, WebAssembly, or accelerator target maintenance.
- Final M14 validation on 2026-09-30: syntax compilation passed; M14 narrow tests passed **7/7**; the broad pre-artifact-finalization suite had **237 tests** with the same 8 host-only errors; the exact final applicable regression passed **231/231** out of 239 current tests after excluding those same 8 unavailable cases; M14 artifacts regenerated deterministically twice; and the wheel reproduced byte-for-byte at **117,715 bytes**, SHA-256 `fa4add6e966ca09fe5df6c02043e91d333f0726ec92f681a03bf7251e4a4a34e`.

### Bootstrap dependencies

- Python 3.13.5 — execution environment for the committed immutable M14 seed runtime and the removable bootstrap/reference implementation. The declared B6 claim does not assert elimination of the interpreter; it asserts that ordinary `xax-semantic-image-v1` release reconstruction need not import or edit repository Python implementation sources.
- In-tree `compiler/src/blake3.py` — dependency-free suite-1 BLAKE3 implementation. The external platform-specific `blake3` wheel dependency has been removed from `pyproject.toml`.
- `setuptools` 82.0.1 — wheel build only.
- Node 24.19.0 — WebAssembly validation/execution harness only; outside the M14 semantic-image closure claim.
- MSYS2 QEMU 11.0.1 plus its runtime package dependencies — AArch64 execution harness only; outside the M14 semantic-image closure claim.
- Capstone 5.0.9 — transitive QEMU-package dependency used only to inspect AArch64 bytes.

### Current blockers

- **S7b** (object table, image assembly, and XAX-produced rejection diagnostics) is the next compiler migration step; it starts from the ADR-177 baseline.
- **OI-45:** the self-hosting re-runs were executed on Linux x86-64 on 2026-10-07; no `native_rerun_required` entry is left (see the dated section below). Linux x86-64 and Android R4 still need re-measurement with raw samples and the full baseline set before the matrix can derive R4 again.
- External conformance fixtures still do not exist; current evidence remains implementation-local.
- No B milestone is established for the whole production compiler; the M14 semantic-image META wrapper holds B2–B4 only (generated status above).
- Calibrated target cost models, broader optimizer/search organization, stronger transformation proof systems, recursive general effect-summary fixed points, broader META construction, richer package constraints/actions, cross-target atomics, durable timing proofs, a normative atomic litmus corpus, changed-entity semantic merge, and multi-process workspace coordination remain explicit future extensions, not silently claimed behavior.

*(Corrected 2026-10-06, ADR-177: this list previously still named OI-27 as open after its closure, and listed indirect calls as future work after they were implemented.)*

### Prototype choices pending evidence

- Index `record_length` currently repeats the semantic envelope payload length; `file_offset` points at the record-length prefix.
- Graph fragments own block/node-local numbering. Their reference tables contain external type/entity CIDs used by the body.
- Recursion-member call indices are interpreted through the owning kind-8 closure.
- OI-03 recursion-carrier harness (2026-10-01): `bench_oi03_recursion.py` shows a one-member group costs one byte over a direct `function`, a compact singleton form would save only that byte, and a mutual SCC group is 14.4% smaller in store bytes than per-member objects while an edit changes every member identity in its SCC only. OI-03 is closed: non-recursive functions must use `function`; self- and mutually recursive SCCs keep `recursion_group`. The verifier rejects groups that are not exactly one recursive SCC (`GRAPH-RECURSION-SCC`) or not in canonical member order (`GRAPH-RECURSION-ORDER`); `canonical_recursion_order` gives producers that order.
- OI-04 type-vocabulary harness (2026-10-01): `bench_oi04_type_vocabulary.py` now measures both the catalog-alias container and a catalog-free store-wide CID-reference dictionary. The dictionary indexes exactly the CIDs referenced by at least two semantic objects, carries those full CIDs once per store, leaves singleton references explicit, re-derives every object CID, and expands byte-identically to the canonical store. On the 26,703 B integer corpus it saves 4,174 B (15.6%), versus 4,991 B (18.7%) for `bits5` and 5,623 B (21.1%) for `common`; it beats `bits5` on the OI-03 reference-heavy stores, showing that most raw byte gain is generic reference compression while a fixed type vocabulary retains a smaller incremental advantage. Float catalog entries still matter only for synthetic float-typed stores. OI-04 remains open for model mutation reliability and real floating-point workloads. Neither comparator changes the canonical store format.
- OI-06 closes the bounded alias/provenance choice for ordinary object-backed memory: precise local alias class is derived from allocation/storage identity and consumes no extra semantic field. Measurement-only checked load/store and raw-load candidates preserve provenance/permission, make trap/waiver behavior explicit, and lower on OI-06 x86-64 frame-relative and WebAssembly linear-memory target packages without changing the canonical M4/M5 target CIDs.
- Memory effects are ordering frontiers; the separate stack-owner resource authorizes lifetime end, preserving ADR-010.
- M4 uses a spill-every-value stack allocator and raw callable image to minimize trusted code. Improve only after measurement; no performance claim follows from native execution alone.
- M5 validated the same semantic graphs on x86-64, WebAssembly, and AArch64. It removed x86 ABI/register/shadow-space assumptions from the shared target decoder, but does not close OI-16 without measured package/cost/verifier evidence.
- M8 plus OI-11 use native x86-64 atomics, one bounded inline seq-cst-load sequence, and hard rejection on unsupported targets. They do not yet establish a portable non-native synthesis threshold across multiple implemented architectures or measured atomic latency/cost, so OI-11 remains open; persistent timing-proof format and sufficient normative litmus evidence remain open under OI-12 and OI-29.
- M9 counts deterministic semantic evaluator steps, active frame storage, constructed objects, and emitted nodes. These prototype units satisfy boundedness but do not select portable long-term fuel/memory accounting or final introspection authority granularity; OI-14 remains open. Constant-function objectization and canonical reuse provide first general META evidence, but no representative generic corpus establishes the best specialization boundary; OI-15 remains open.
- M10 uses exact roots or exactly-one logical candidate, closure-level provenance, in-memory verified cache entries, and pure direct-backend build actions. These choices prove the milestone base case but do not select version constraint algebra, provenance granularity, persistent cache format, general build-action semantics, or portable sandbox enforcement; OI-23, OI-24, and OI-30 remain open.
- M12 uses a small deterministic pass pipeline, pure direct-call inlining, lowering-derived code-size selection, and exact polynomial validation for bounded wrapping-arithmetic search. These choices establish the milestone base case but do not select a permanent optimizer/machine-IR organization, calibrated multi-objective target cost model, or general transformation-proof granularity; OI-17, OI-18, and OI-19 remain open.
- M13 uses one generic target-operation node family and one synthetic SIMT packet target with three memory spaces and six operation contracts. This demonstrates package-driven accelerator semantics without selecting a universal GPU scope lattice or permanent per-instruction/shared-primitive target organization; OI-13 and OI-16 remain open.
- M6 ordinary semantic handles are generation-scoped and invalidated after commit. Proof-dependency handles record an origin generation but may remain valid across unrelated commits only while their exact content-addressed subject and verifier identity are preserved; invalidated proof handles do not revive. The reverse-reference index is rebuilt per root. The prototype transaction accounting is canonical for its same-function mutation subset; it does not close OI-02/OI-21/OI-28 or claim C4 conformance.
- M6 caller propagation follows the verified CID DAG and preserves unrelated objects. Recursion-group rebuilding remains deliberately unsupported until member/objectization mutation semantics are explicit.
- M6 multi-function propagation topologically rebuilds edited standalone functions and their affected users, preserving local caller edits plus callee replacements. Recursion-group rewriting remains deliberately unsupported until member/objectization mutation semantics are explicit.
- M6 artifact provenance is retained at emission time through the shared tooling-only `ArtifactSemanticRange` carrier for x86-64, AArch64, WebAssembly, and the M13 accelerator deployment packet. `ArtifactProvenanceBinding` adds explicit root/target/compiler/lowering/artifact/range attribution using opaque V1 toolchain identities that are deliberately not derived from human text or disassembly. Backend container layout remains private to the backend while workspace mapping semantics are target-neutral. Zero-code/non-local semantics and un-attributed container bytes remain unavailable rather than being assigned neighboring bytes. Durable persisted mapping indexes remain future work.
- Python remains removable bootstrap/reference code and the execution format of the immutable M14 seed artifact; it is not XAX semantics. The M14 B6 claim is scoped to ordinary semantic-image release reconstruction, not to elimination of all Python-based legacy target tooling.
- OI-02 granularity harness (2026-10-01): `bench_oi02_granularity.py` now measures four arms: canonical function grain, tooling-only module packing, `call_indirect`, and block grain (graph skeleton + content-addressed per-block units). Block reassembly must reproduce canonical graph/function CIDs exactly; the reassembled entry is verified and executed. In `star-8x16-b4`, block grain reduces the leaf-edit rewrite from 6,628 B to 5,668 B and same-module conflict bytes from 924 B to 846 B, but grows the store from 74,938 B/396 objects to 88,617 B/537 and query bytes from 324 to 710. In `chain-8x16-b4`, direct-call CID propagation dominates and block grain is worse (394 objects/56,635 B rewritten versus function grain 266/50,581 B). `call_indirect` remains the strongest locality arm (8x16 chain leaf edit 5 objects/1,774 B) but still has a 259-object conservative verification frontier without interface-only summaries. The canonical format is unchanged; OI-02 remains open (synthetic corpus, byte-only AI context, block+indirection not combined, no interface-only callee-summary contract).
- OI-06 memory-surface harness (2026-10-01): `bench_oi06_memory_surface.py` measures two independent allocation-derived alias classes, checked dynamic scalar load/store, and explicit raw load. Derived local alias identity costs 0 extra graph bytes/semantic atoms versus +2/+2 for redundant explicit IDs in the two-allocation comparator. Checked load/store cost +3 graph-body bytes and +1 semantic atom each, with +24 x86-64 code bytes / +12 WebAssembly module bytes for the required runtime bounds branch. Raw initialized load costs +6 graph-body bytes / +3 atoms but 0 emitted bytes on both targets. The WebAssembly checked-load fixture executes correctly at offsets 0 and 4. OI-06 is closed for this bounded scalar/object-backed design; conservative raw/target mappings use explicit class IDs only when precise object identity is unavailable.
- OI-07 DMA-state harness (2026-10-01): the shared `resource<K,state>` vocabulary is `host_unmapped`, `host_mapped`, `host_dirty`, `device_owned`, `device_pending`, and `host_stale`. A split host/device non-coherent target uses all six plus explicit clean/invalidate; a coherent shared-memory target uses the same vocabulary subset and omits cache maintenance while retaining explicit mapping, ownership, device work, synchronization, and release. Deterministic packets are 163 B and 148 B respectively and both execute 4/4 vectors. `device_pending` makes synchronization verifier-visible; missing clean/sync transitions reject. OI-07 is closed without adding a device framework or changing the existing M13 target identity.
- OI-08 effect-edge harness (2026-10-01): six representative workloads compare conservative versus proven domain-instance partitioning and explicit-frontier versus domain-grouped reconstruction. Reconstruction verifies the exact footprint/frontier relation before measurement, is deterministic under input-map ordering, rejects changed/corrupt frontiers, and includes a real XAX branch/merge fixture so compression is not limited to total chains. The selected policy is proof-directed instance granularity plus domain-grouped semantic runs with explicit non-run predecessor deltas; the carrier remains benchmark-only and store v1/CIDs are unchanged.
- OI-09 CallContract harness (2026-10-01): five direct-contract families, 15 exact dispatch sets, and two 960-call profiles compare callable-embedded, referenced-contract, and sealed-set placement. Reuse-heavy bytes/atoms are 9,962/1,801 embedded, 9,737/1,231 referenced, and 11,651/1,341 sealed; sparse-callable bytes/atoms are 2,087/1,066, 2,387/1,021, and 4,301/1,131 respectively. Referenced verification is fastest in both measured profiles; sealed sets expose exact target sets and one-third singleton-devirtualizable calls but an implementation-only function-CID replacement churns 3 set identities and 192 affected call references while the referenced CallContract CID remains unchanged. Kind 11 is therefore the bounded semantic contract identity; sealed sets remain optional optimization facts and embedding remains only a possible future low-reuse serialization compression. OI-09 is closed as a representation decision; general indirect-call operations are still unimplemented.
- OI-10 trap-payload harness (2026-10-01): focused tests pass 9/9, including committed-evidence reproduction. Reason `0x1234` maps on x86-64 Windows to `rax` plus `ud2` and on AAPCS64 to `x0` plus `brk #0x1234`; target-specific suffix changes semantic identity but not the portable native sequence. Diagnostic JSON preserves raw payload while exposing reason and suffix. The portable u16-reason/opaque-suffix split closes OI-10 without exception, unwind, cleanup, or runtime semantics. The unchanged core run produced 112 passes plus exactly the same 8 host-bound execution failures; deselecting only those eight yielded 112/112 portable passes. Remaining portable compiler/OI modules added 190 passes with 1 existing skip, and the non-evidence OI-02/OI-03/OI-04 subset added 24/24 passes.
- OI-11 atomic-legalization harness (2026-10-01): focused tests pass **6/6**, including committed-evidence reproduction. x86-64 acquire load remains `native`; system-scope 32-bit seq-cst load is explicitly `bounded_sequence` and emits a deterministic 12-byte node range versus 9 bytes for acquire, with the exact +3-byte delta being `mfence`. The bounded case remains `lock_free=always`, `retry=none`, and real-time analysis reports `wait_free`, retry bound 0, and no runtime assist. Build policy permits bounded inline by default to preserve existing lowering and rejects it deterministically when disabled; runtime assistance is rejected by default and can only be selected when both target capability and policy say `runtime_assist`, but no current target implements such an assist. AArch64 bare-metal and wasm32 remain hard-rejection endpoints for this request. The evidence records no latency bound because current target packages provide none and this host cannot execute the Windows artifact; no second architecture implements a bounded/assisted path, so **OI-11 remains OPEN**. Portable regression after the change: **258 passed / 8 documented host-bound cases deselected** across `test_xax_*`, **52 passed** across OI-05..OI-11, and **24/24 passed** for the non-evidence OI-02/OI-03/OI-04 subset; syntax compilation passed.
- These choices do not close OI-02, OI-04, OI-05, OI-11, OI-12, OI-13, OI-14, OI-15, OI-16, OI-17, OI-18, OI-19, OI-21, OI-22, OI-23, OI-24, OI-28, OI-29, or OI-30.


## Self-hosting steps (S0-S15)

Step: [S1](#step-s1) · [S2](#step-s2) · [S3](#step-s3) · [S4](#step-s4) · [S5](#step-s5) · [S6](#step-s6) · [S7](#step-s7) · [S8](#step-s8) · [S9](#step-s9) · [S10](#step-s10) · [S11](#step-s11) · [S12](#step-s12) · [S13](#step-s13) · [S14](#step-s14) · [S15](#step-s15) · [other](#other-self-hosting-records)

### Step S1

#### Self-hosting step S1: XAX-authored RISC-V encoder on the production path (ADR-116) — 2026-10-03

- `xax_selfhost_riscv64.py` builds `encode(kind, a1..a6)`, covering all RV64 formats plus the `li` planner, as one XAX function. Its committed store is `bootstrap/xax_riscv64_encoder.xax` (10,129 bytes). On Linux x86-64 the RISC-V backend encodes through it by default, natively, with the Python encoders as reference and fallback.
- EXECUTED: the native leaf agrees with Python on 12,072/12,072 cases. The encoder also runs on RISC-V (emulated, 300/300) and on the JVM. Corpus images are byte-identical with either encoder, and the encoder compiling itself is a fixed point (`test_xax_selfhost_riscv64.py`, `selfhost_s1_evidence.json`).
- Cost: about 2.0 µs per native call against 0.18 µs in Python; a RISC-V compile takes 2.30 ms against 2.15 ms. The compiler is still mostly Python; see the S ladder in the roadmap.

### Step S2

#### Self-hosting step S2: every CID from an XAX-authored hash (ADR-117) — 2026-10-03

- `xax_selfhost_blake3.py` implements the whole BLAKE3-256 hash as one XAX function over lent input and scratch views (store `bootstrap/xax_blake3_hash.xax`, 34,025 bytes; native leaf 44,387 bytes). `blake3.blake3()` uses it by default on Linux x86-64, so the compiler's content identities come from XAX code.
- EXECUTED: official vectors, boundary and random lengths up to 1 MiB, and 3,000/3,000 agreement with the Python driver. MEASURED: 11.6× faster object hashing (49 ms against 568 ms for 3,000 objects).

### Step S3

#### Self-hosting step S3: the store container decoder is XAX (ADR-118) — 2026-10-03

- `xax_selfhost_store.py` (store `bootstrap/xax_store_decoder.xax`) decides container acceptance and builds the record index. `StoreReader` uses it by default on Linux x86-64, checking digests with the S2 XAX hash, and runs the bootstrap parser only to produce diagnostics or for deferred cases. EXECUTED: identical accept/reject and index over 2,000 mutations (6,000 in development), and identical diagnostics on rejection. MEASURED: 0.70 ms against 1.17 ms per read of a 34 KB store.
- With S0–S3 on the production path, an object's identity (hash) and the container that holds it are both computed by XAX code.
- S3b (ADR-119): the XAX decoder also parses every object envelope; `StoreReader.get` builds objects from it and checks CIDs with the S2 hash. Objects or their exact diagnostics are identical to the bootstrap decoder's on committed stores and 600 mutations. Read plus decode of a 34 KB store: 1.90 ms against 3.48 ms.
- S3c (ADR-120): graph-body syntax is decoded by XAX (`xax_selfhost_graph.py`, store `bootstrap/xax_graph_decoder.xax`); `_parse_graph` walks its stream. Parses and diagnostics are identical on real graphs and 1,500 mutations. Full suite: 936 passed, 1 host-bound failure.
- S3d (ADR-121): branch targets, dominators, and block order are computed by XAX (`xax_selfhost_cfg.py`, store `bootstrap/xax_cfg_analysis.xax`), identical to the bootstrap on 400 random CFGs. Full suite: 941 passed, 1 host-bound failure.
- S3e (ADR-122): every value use's definition and dominance is checked by XAX; `value_type` is a plain lookup when XAX proves them all. Full suite: 942 passed, 1 host-bound failure.

### Step S4

#### Self-hosting step S4: scalar operation typing is XAX (ADR-132) — 2026-10-03

- `xax_selfhost_typing.py` (store `bootstrap/xax_op_typing.xax`) types the integer, compare, rotate, float, and conversion nodes, decoding type objects itself. It is the default verifier path on Linux x86-64. The bootstrap checks only the nodes it does not prove, so diagnostics are unchanged. EXECUTED: on 600 random nodes, the proven set is exactly the bootstrap-accepted set. MEASURED: all 2,419 covered nodes in four real stores are proven, with verify time roughly unchanged. Full suite: 868 tests, 17 skipped.

#### Self-hosting step S4b: aggregate and sum typing is XAX (ADR-133) — 2026-10-03

- The XAX typing function now also decodes tuple, array, and sum types (of scalar elements) and checks `aggregate.make/get` and `sum.make/tag/get`. On 1,000 random nodes it agrees with the bootstrap: every proven node is accepted, and every accepted node is proven except those with nested aggregates. 2,444/2,444 covered corpus nodes are proven. Full suite: 868 tests, 17 skipped. Next is S4c: call, constant, memory, and resource nodes together with the fact tracking.

#### Self-hosting step S4c: resource, effect, and meta typing is XAX (ADR-134) — 2026-10-03

- The XAX typing function now decodes effect, resource, and opaque types and checks `effect.step`, `resource.*`, and `meta.*` nodes. Every node check that reads only types is now XAX. For 2,000 random nodes, outcomes and exact diagnostics are identical with the path on and off. 2,447/2,447 covered corpus nodes are proven. Full suite: 868 tests, 17 skipped. Next is S4d: call, constant, memory, atomic, and target typing, which needs the pointer/owner/effect fact tracking.

#### Self-hosting step S4d.1: constants and terminators typed by XAX (ADR-135) — 2026-10-03

- The XAX typing function now validates constant objects and values, and terminator condition and edge types. Outcomes are identical with the path on and off on random nodes and 150 random branching graphs. 3,374/3,374 covered corpus nodes and 427/427 terminators are proven. Full suite: 870 tests, 17 skipped. Remaining in Python: call contracts and the pointer/owner/effect fact system (S4d.2).

#### Self-hosting step S4d.2a: memory-free graphs skip the fact system (ADR-136) — 2026-10-03

- XAX now checks `call.direct` contracts and reports whether a graph is memory-free. When it is, and every node and terminator is proven, the verifier runs no memory-fact passes. Outcomes are identical with the path on and off on random nodes, calls, and branching graphs. 5 of 20 corpus graphs take the skip path. Full suite: 870 tests, 17 skipped. Next is S4d.2b: stack-storage facts in XAX.

#### Self-hosting step S4d.2b: memory-fact engine in XAX, stack storage (ADR-137) — 2026-10-03

- `xax_selfhost_facts.py` runs the bootstrap's memory-fact passes as XAX (same facts, merge, and fixpoint), accept or decline. It models stack storage now; on acceptance the verifier skips its Python passes and takes the pointer extents from XAX. Identical outcomes and extents on 300 random stack programs; full suite 872 tests, 17 skipped. Next: heap views (S4d.2c), then links, atomics, and the rest (S4d.2d).

#### Self-hosting step S4d.2c: the facts engine models heap views and calls (ADR-138) — 2026-10-03

- Borrowed and allocated views, checked accesses, rebase windows, foreign calls (carrier decoded in XAX), view-passing direct and group calls, and view returns are modelled. All 20 corpus graphs are verified by the XAX engine with identical pointer extents, and `verify_store` is 20–30% faster on the view-heavy stores. Full suite: 872 tests, 17 skipped. Remaining for S4d.2d: links and records, atomics, raw loads, stack resource contracts, lend entries, indirect calls, function addresses, and target operations.

#### Self-hosting step S4d.2d: S4 complete (ADR-139) — 2026-10-03

- The XAX facts engine now decides atomics, raw loads, stack resource contracts, function addresses, indirect calls, lend entries, and target operations, the last through a target-package decoder in XAX (`xax_selfhost_target.py`). It also decides records and links: layouts, field addresses, padding-aware windows, the link operations, link stores and loads, link targets, dependents, and declarations.
- Across the whole suite, every graph the bootstrap accepts is now decided by XAX. Python only produces diagnostics on a decline or a rejection. The exceptions are the helper programs' own seed graphs, parsed while those programs are built or loaded.
- Larger views let the engine handle the biggest self-hosting graphs (98K values, 1,594 blocks).
- `verify_store` is 10–25% faster with the XAX path on the measured stores. Full suite: 875 tests, 17 skipped. Next: S5, the RISC-V backend in XAX.

### Step S5

#### Self-hosting step S5a: RISC-V code generation in XAX (ADR-140) — 2026-10-03

- `compile_riscv64` now generates code with an XAX program (`xax_selfhost_riscv64_backend.py`): liveness, linear scan, frame layout, lowering, the `li` planner, and jump fixups. Images are byte-identical to the bootstrap's, which stays as the fallback and the source of diagnostics.
- Compiling is 2.3× faster on a 300-value loop. Full suite: 881 tests, 17 skipped. Next: S5b, which feeds the program from the XAX decoders instead of the Python marshal.

#### Self-hosting step S5b: S5 complete, store objects to RISC-V image in XAX (ADR-141) — 2026-10-03

- The XAX backend program now reads the store's objects and the XAX graph decoder's streams itself. It decides the target's operation sets, function interfaces, value widths, constants, the call closure (skipping erased proof callees), and the function order. Python only copies objects and assembles the image object.
- Images are byte-identical to the bootstrap's. `compile_riscv64` is 6.4× faster on a 300-value loop. Full suite: 882 tests, 17 skipped. Next: S6.

### Step S6

#### Self-hosting step S6a: linear flow in XAX (ADR-142) — 2026-10-03

- The facts engine proves resource and effect linearity (`_verify_linear_flow`), and the verifier skips the Python pass when it does. 6,518 suite graphs are proven, none of them wrongly. Full suite: 883 tests, 17 skipped. Next: S6b, object-level verification.

#### Self-hosting step S6b.1: types and constants decided by XAX (ADR-143) — 2026-10-03

- `verify_store` asks the typing program for a verdict on every type and constant, and skips the Python decoders for each one proven. On 600 random and mutated objects, XAX proved every valid one and no invalid one. Full suite: 884 tests, 17 skipped. Next: S6b.2 (functions, groups, contracts, reference lists, build objects, targets).

#### Self-hosting step S6b.2: functions, lists, contracts, and rootedness decided by XAX (ADR-144) — 2026-10-03

- A native XAX store verifier decides ordinary functions (interface and graph contract), module and root reference lists, call contracts, and store rootedness and acyclicity. Every ordinary corpus function is proven. Full suite: 885 tests, 17 skipped.
- The E DSL now binds a value already held by another variable as a fresh copy. This avoids an x86-64 register-resident lowering issue (aliased variables across control flow) whose root cause is open.

#### Self-hosting step S6b.3: recursion groups, group member functions, and targets decided by XAX (ADR-146) — 2026-10-03

- The store verifier decides recursion groups, with the bootstrap's full member key for the canonical order. It also decides group member functions, and identity carriers plus general and concurrency targets. Every corpus function (including jsonmin's group member), group, list, contract, and target is proven. Full suite: 890 tests, 18 skipped. Next: S6b.4 (build and package objects, the remaining target profiles, and the per-graph glue).

#### Self-hosting step S6b.4: packages, build objects, all target profiles, and per-graph glue decided by XAX (ADR-149) — 2026-10-03

- The store verifier decides packages; profiles, trust policies, signatures, and optimization policies; then requests, snapshots, and provenance in later passes (closures, grants, signature coverage); platform, accelerator, and board targets; and every streamed graph's type references, reference use, and trap payloads. Randomized and mutated stores agree with the bootstrap exactly, and no verdict holds for an object the bootstrap rejects. Full suite: 1,064 passed, 4 skipped. Next: the remaining S6 work (the bootstrap's graph checks that are not yet XAX passes, then B1–B4 for the real compiler on one target).

#### Self-hosting step S6c: all committed stores decided by XAX; B1–B4 for the store verifier on RV64 (ADR-150) — 2026-10-04

- The graph decoder and the verifier windows now hold the largest helper stores, so every object of all 12 committed stores, the verifier's own included, is decided by XAX. The XAX RISC-V backend reclaims each function's arena and compiles the verifier and the typing program like the bootstrap. The verifier's RISC-V image verifies every committed store with the native verdicts (B2/B3). The backend's RISC-V image recompiles the verifier byte for byte (B4). The backend's own fixed point was re-run and still holds. S6 is EXECUTED for RV64. Next: aggregates in the RISC-V views profile (BLAKE3), and moving the Python driver's lowering structures and the x86-64 backend into XAX.

#### S6d: aggregates and stack arguments in the RISC-V views profile (2026-10-04, ADR-151)

- Both RISC-V generators lower `aggregate.make`/`aggregate.get` for tuples and arrays of up to 255 scalar fields, LP64 indirect results (a hidden result-area address in a0, field k at offset 8k), and stack arguments past a7. Frames without such calls are unchanged, so every earlier image is byte-identical. The shared, instruction-set-neutral analysis moved to `compiler/src/xax_views_lowering.py`.
- BLAKE3 (`xax_blake3_hash.xax`) compiles through both generators to one 18,844-byte RV64 image. Emulated, it matches the official vectors and the reference across chunk and tree boundaries, and gives the production digest of every committed store under 1 MiB. gen2 (the backend's own RISC-V image) compiles the BLAKE3 store to gen1's image (a default test, 3 s).
- Evidence regenerated: `selfhost_closure_evidence.json` (B1 now includes BLAKE3; B4 verifier image unchanged, 4,559,444 bytes) and `selfhost_fixed_point_evidence.json` (backend store 902,679 bytes; gen2 = reference = gen3, 2,810,964 bytes).

### Step S7

#### S7a: the x86-64 backend as XAX; B1–B4 natively on x86-64 (2026-10-04, ADR-152)

- `x86_64_views_target()` (`x86_64-linux-views-v1`) and its bootstrap reference `compiler/src/xax_x86_64_views.py` (Win64 registers, stack arguments above the shadow area, aggregate results through a hidden area, `ud2` traps). It matches the reference executor on 320 random calls and executes aggregates of 3–255 fields.
- The XAX backends now share `compiler/src/xax_selfhost_views_backend.py` (front end, liveness, linear scan, edge copies, driver, native runner); the RISC-V store is byte-identical after the split. `compiler/src/xax_selfhost_x86_64_backend.py` adds the x86-64 hooks and lowering (store `compiler/bootstrap/xax_x86_64_backend.xax`, 974,862 bytes).
- B1 on all nine helper programs, itself included; the native verifier image agrees with the bootstrap verifier on all 13 committed stores; gen2 reproduces itself natively in 0.95 s (`benchmarks/selfhost_x86_64_evidence.json`).
- Production: every native helper is lowered by the XAX x86-64 backend (`host_image`); the optimizing `compile_native` lowers no XAX helper. MEASURED cost: 1.08–1.32× the optimizing images' run time; warm self-hosting suites 1.14×, cold 0.67×.
- `blake3.py` now retries the native hasher when a module on its path is still importing (it previously gave up for the process). Full suite: **1,087 passed, 5 skipped** (the same host-bound five).


#### S7b.1: x86-64 views rejections decided by XAX (2026-10-07, ADR-179, ADR-180)

- EXECUTED on Linux x86-64: the XAX x86-64 views program decides every target-legality check of the bootstrap lowering, in the bootstrap's order, and writes the diagnostic record (code, entity CID, rule, expected, actual). `compile_with_xax` raises it, and no Python check decides an x86-64 views rejection there. `tests/test_xax_selfhost_diagnostics.py`: 14 rejection programs covering every reachable rule, with `Diagnostic` equal in every field and in repr. Accepted programs, the helpers, and the native fixed point are unchanged byte for byte.
- Store `xax_x86_64_backend.xax`: 1,369,383 bytes (S7a: 974,862). The RISC-V store is unchanged.
- ADR-180: `compiler/migration/python_authority_inventory.json` classifies all 67 compiler modules (35 A, 5 B, 6 C, 4 D, 1 E, 2 F, 14 G; 26 components). `XAX_SPEC.md` §16.5 gains condition 5 (rejections migrate too). The roadmap gains S7b.1–S7b.3 and S8–S15. Migration level: SH1. `FULL_PRODUCTION_SELF_HOSTED`: NO.

#### S7b.2: object table and image record decided by XAX (2026-10-07, ADR-181)

- EXECUTED on Linux x86-64: the views backend programs take the store objects (and the bound target) with references and identities as CID words, and their payloads unselected. A new program function, `find`, bisects the CID-ordered objects; with it the program places the target, finds the entry, and resolves every reference. After patching, the program writes the image record: each function's CID and code range in layout order. Python only copies words in (`_object_table`) and renders the record (`image_record`).
- Images are unchanged byte for byte on both backends; the native x86-64 and emulated RV64 component evidence was regenerated. Stores: x86-64 1,384,123 bytes, RISC-V 917,236 bytes.

#### S7b.3: RISC-V views rejections decided by XAX; S7b complete (2026-10-07, ADR-182)

- EXECUTED on Linux x86-64: the RISC-V views program opts into the legality pass (`DIAGNOSTICS = "RISCV64"`), and `_compile_with_xax` raises the diagnostic it writes. Both generators share `LOWERED_OPERATIONS` (`xax_views_lowering`). The entry-interface width check is deferred in both programs until the code is laid out, which is where the bootstrap makes it, after its RISC-V range limits.
- `tests/test_xax_selfhost_diagnostics.py`: 14 rejection programs × 2 families, all equal to the bootstrap in every field and repr; production rejections record `actual_authority: xax`. Images and component fixed points are unchanged.
- S7b is complete for the views profiles: their legality, diagnostics, object table, and image record are XAX decisions on Linux x86-64, except RISC-V range rejections, which only images over ±1 MiB reach. Migration level remains SH1. `FULL_PRODUCTION_SELF_HOSTED`: NO.

### Step S8

#### S8c.1 integer typing rejections — 2026-10-08 (ADR-214)

On Linux x86-64 the XAX typing program now rejects integer-family nodes (arity, type, width, rotate amount) with the bootstrap's exact diagnostic; `verify_store` raises it at the node's own position. The rest of S8c (other typing families, facts, object verification) is still Python. Migration stays SH1.

#### S8c.2 float and compare typing rejections — 2026-10-08 (ADR-215)

The XAX typing program also rejects float, conversion, and integer-compare nodes with the bootstrap's exact diagnostic. Still Python in S8c: aggregate, sum, resource, meta, constant, and call typing; facts declines; object verification.

#### S8c.3 aggregate and sum typing rejections — 2026-10-08 (ADR-216)

Aggregate and sum nodes are now rejected by XAX too. Still Python in S8c: resource, meta, constant, and call typing; facts declines; object verification.

#### S8c.4 meta typing rejections — 2026-10-08 (ADR-217)

Meta operations are now rejected by XAX too. Still Python in S8c: resource/effect, constant, and call typing; facts declines; object verification.

#### S8c.5 resource/effect typing rejections — 2026-10-08 (ADR-218)

Resource and effect nodes are now rejected by XAX too. The rejection logic is its own XAX function, and the views backends' output regions were resized so the typing program still lowers natively. Still Python in S8c: constant and call typing; facts declines; object verification.

#### S8c.6 constant and call-target rejections — 2026-10-08 (ADR-219)

Constant targets and contracts and direct-call targets are now rejected by XAX. Still Python in S8c: call contracts, facts declines, object verification.

#### S8c.7 call-contract rejections — 2026-10-08 (ADR-220)

Direct-call contract mismatches against graph-fragment callees are now rejected by XAX. Still Python in S8c: group-member call contracts, facts declines, object verification.

#### S8c.8 stack-memory rejections — 2026-10-08 (ADR-221)

The XAX facts engine now decides the stack-memory rejections (lifetime, bounds, alignment, permission, frontier linearity, uninitialized loads, leaks) with the bootstrap's exact diagnostic: over 90% of the memory corpus's rejections. Still Python: heap-view, checked-access, call, atomic, and link memory rejections; object verification.

#### S8c.9 checked-access rejections — 2026-10-08 (ADR-226)

Checked accesses and the type checks of loads and stores are now rejected by the XAX facts engine; 820 of 824 corpus rejections are engine-decided.

#### S8c.10 rebase-window rejections — 2026-10-08 (ADR-227)

`pointer.rebase` rejections are now decided by the XAX facts engine; 822 of 824 corpus rejections are engine-decided.

#### S8c.11 returned-view rejections — 2026-10-08 (ADR-228)

Returned-view rejections are now decided by the XAX facts engine; all 824 rejections of the memory corpus are engine-decided.

#### S8c.12 heap-view construction rejections — 2026-10-08 (ADR-229)

`heap.view` rejections are now decided by the XAX facts engine. Still Python: foreign and view-passing calls, atomics, links, stored-pointer provenance, element/record checks; object verification.

#### S8 verifier totality — 2026-10-09 (ADR-251)

S8 is complete: on Linux x86-64 every verifier rejection the suite reaches is decided by an XAX program with the bootstrap's exact diagnostic. The full-suite trace (`compiler/migration/s8_rejection_trace.py`) reports 0 bootstrap-decided rejection sites, and the differential plugin (`compiler/migration/s8_differential.py`) matched 4,685 live rejections to the bootstrap's with 0 differences. Python still decides off Linux x86-64 and where an XAX program declines (oversized or unmodelled inputs); it remains the differential oracle. Next: S9 (canonical store writing in XAX).
#### S8c.29 malformed constant body rejections — 2026-10-09 (ADR-247)

The XAX typing program now rejects constants with an out-of-range type index, a truncated value, or trailing bytes. Still Python: resource transitions, target register lists and profile sections, the canonical group order, packages, builds; the remaining memory declines. Superseded by S8 above.

#### S8c.28 pointer element and opaque identity rejections — 2026-10-09 (ADR-246)

The XAX typing program now rejects pointers to proof types or with extra references, and malformed opaque identity types. Still Python: resource transitions, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, builds; the remaining memory declines.

#### S8c.27 tuple and sum item rejections — 2026-10-09 (ADR-245)

The XAX typing program now rejects tuple and sum types with an item index out of range, trailing bytes, a proof-type item, or an unused reference. Still Python: pointer element checks, resource transitions, opaque identity types, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, builds; the remaining memory declines.

#### S8c.26 compound type rejections — 2026-10-09 (ADR-244)

The XAX typing program now rejects malformed opaque, effect, sum, pointer, resource, and array types (their own fields, before element types) with the bootstrap's diagnostics. Still Python: tuple and sum element checks, pointer element checks, resource transitions, opaque identity types, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, builds; the remaining memory declines.

#### S8c.25 scalar type rejections — 2026-10-09 (ADR-243)

The XAX typing program now rejects malformed bits, float, and link types and unsupported type forms with the bootstrap's diagnostics. Still Python: compound type rejections, malformed constant bodies, target register lists and profile sections, the canonical group order, packages, builds; the remaining memory declines.

#### S8c.24 constant object rejections — 2026-10-09 (ADR-242)

The XAX typing program now rejects constants whose value does not fit their type (bits width or spare bits, float width, non-canonical NaN, non-null link, non-scalar type) with the bootstrap's diagnostics. Still Python: malformed constant bodies, types, target register lists and profile sections, the canonical group order, packages, builds; the remaining memory declines.

#### S8c.23 target object rejections — 2026-10-09 (ADR-241)

The XAX store verifier now rejects malformed target objects (references, identity, architecture, trailing bytes, profile, and each architecture's machine and profile rules) with the bootstrap's diagnostics. Still Python: target register lists and profile sections, the canonical group order, types, constants, packages, builds; the remaining memory declines.

#### S8c.22 recursion-group member-graph rejections — 2026-10-08 (ADR-240)

The XAX store verifier now rejects recursion groups whose member graphs break the member interface, call a member out of range or with the wrong types, or do not form one recursive component. Still Python: the canonical member order, types, constants, targets, packages, builds; the remaining memory declines.

#### S8c.21 recursion-group member-list rejections — 2026-10-08 (ADR-239)

The XAX store verifier now rejects malformed recursion-group member lists (empty group, reference index, carrier, trailing bytes, unused references) with the bootstrap's diagnostics. Still Python: group checks after member parses, types, constants, targets, packages, builds; the remaining memory declines.

#### S8c.20 function object rejections — 2026-10-08 (ADR-238)

The XAX store verifier now rejects malformed function objects (reference index, carrier, trailing bytes, group member, entry and return contracts, unused references) with the bootstrap's diagnostics. Still Python: rejections of recursion groups, types, constants, targets, packages, and builds; the remaining memory declines.

#### S8c.19 object rejections: reference lists and call contracts — 2026-10-08 (ADR-237)

The XAX store verifier now rejects malformed program-root and module reference lists and call contracts with the bootstrap's diagnostics. Still Python: rejections of functions, groups, types, constants, targets, packages, and builds; the remaining memory declines.

#### S8c.18 address, record, and link-lifetime rejections — 2026-10-08 (ADR-236)

Address offsets into records (field offset, stride, authority, alignment), unsized access elements, foreign writes to link-bearing storage, and storage ending before its link dependents are now rejected by the XAX facts engine. Still Python: atomic enum diagnostics, invalid record fields, ambiguous link dependents; object verification.

#### S8c.17 link memory rejections — 2026-10-08 (ADR-235)

Link make/follow/target, stored-link and stored-pointer provenance, and record-view checks are now rejected by the XAX facts engine. Still Python: record field offsets and strides, byte-addressable values, link dependents of ended storage, foreign writes to link-bearing storage, atomic enums; object verification.

#### S8c.16 atomic memory rejections — 2026-10-08 (ADR-234)

Atomic load/store/read-modify-write/compare-exchange and fence rejections (contract, access, frontier, permission, value types, initialization) are now decided by the XAX facts engine. Still Python: atomic order and scope enum diagnostics, link dependents of released views, links; object verification.

#### S8c.15 indirect-call stack-proof rejections — 2026-10-08 (ADR-233)

The stack proof of an indirect call (one local pointer, its owner and frontier crossing the call) is now rejected by the XAX facts engine. Still Python: link dependents of released views, atomics, links; object verification.

#### S8c.14 view-passing call rejections — 2026-10-08 (ADR-232)

View borrowing at direct and group-member calls (owner, base, link target, effect provenance, liveness, forks, initialization) and group-call memory slots are now decided by the XAX facts engine. Still Python: link dependents of released views, indirect calls, atomics, links; object verification.

#### S8c.13 foreign-call memory rejections — 2026-10-08 (ADR-230)

Foreign-call memory rejections (release, use after release, frontier forks) are now decided by the XAX facts engine. Still Python: view-passing and indirect calls, atomics, links; object verification.

#### S8a: store-container rejections decided by XAX (2026-10-07, ADR-183)

- EXECUTED on Linux x86-64: the XAX store decoder makes every `StoreReader` container check in the bootstrap's order and writes the exact diagnostic (16 codes across 20 sites). That includes the digest comparison: two passes, with the digest computed by the XAX hash and compared by the decoder. `StoreReader` raises the program's diagnostic; the bootstrap parser now runs only for deferred containers and off Linux x86-64.
- `tests/test_xax_selfhost_store.py`: 31 constructed stores, one per rule including 70-bit ULEB values, and 1,200 mutations, all equal to the bootstrap in every field and repr.
- Store `xax_store_decoder.xax`: 212,454 bytes (was 29,910); the rule table is written once in a shared diagnostic block.
- Full suite on this host (Linux x86-64, Python 3.13): 1,177 passed, 49 skipped, 5 failed in the first run. Three were fixed before commit: the graph-decoder store had drifted through the shared `_Decoder` base, now restored, with the S8a machinery in a `_ContainerDecoder` subclass; and the evidence binding, after regeneration. The other two were environmental. The affected suites were re-run green (122 passed).

#### S8b.1: object envelopes decided by XAX (2026-10-07, ADR-184)

- EXECUTED on Linux x86-64: `StoreReader.get` hands each object's envelope to the XAX decoder's object mode, which makes every `decode_object` check in its order and compares the CID, which the XAX hash computes over the span the program reports. The program writes the exact diagnostic (five new sites; entity `object:<CID hex>`). The Python CID comparison (`_object_from_parse`) is gone.
- `tests/test_xax_selfhost_store.py`: 13 malformed-object stores match the bootstrap in every field and repr; every object of 600 mutated stores matches the bootstrap reader.

#### S8b.2: graph-body syntax rejections decided by XAX (2026-10-07, ADR-185)

- EXECUTED on Linux x86-64: the S3c graph decoder decides every syntax rule of a graph body (entry block, reference index, value tag, terminator kind, trailing bytes, ULEB rules, trap truncation), deciding each value before it enters the stream and keeping all 70 bits of the decisive ones. On a rejection it reports the stream prefix; `_parse_graph_uncached` walks it (resolution and type checks, still Python) before raising the program's diagnostic, so the bootstrap's order holds.
- The S8a site machinery is now a mixin, `_SiteDiagnostics`, shared by the container and graph decoders.
- `tests/test_xax_selfhost_graph.py`: 18 constructed bodies are rejected by the XAX decoder with exact diagnostics, the resolution-first case holds, and 1,500 mutated bodies match the bootstrap.


### Step S9

#### S9 canonical store writing — 2026-10-14 (ADR-262)

S9 is complete on Linux x86-64: `write_store`, `StoreReader.from_objects`, and lazy serialization run the XAX store writer (`xax_store_writer.xax`). It re-derives every object's CID with the S2 hash graph over its own view, decides schema versions, reference order, duplicate CIDs, the root, and record order and duplicates in the bootstrap's precedence, and emits the container with its digest. Committed stores (shuffled), 150 random stores, and every rejection with its precedence match the bootstrap writer exactly; the writer writes its own store byte for byte. Python still decides off Linux x86-64 and for inputs over the writer's capacity, and `SemanticObject.create` still proposes CIDs in Python (re-derived at write). Next: S10 (the driver as a native XAX program).

### Step S10

#### S10e semantic verification in the driver — 2026-10-14 (ADR-266)

S10 is complete in a host process. The driver builds `verify_store`'s inputs itself in XAX (`xax_selfhost_semantic.py`, word-identical to the Python marshals) and calls the typing, store-verifier, CFG, and facts programs directly; a store `verify_store` rejects is rejected with the driver's `XAX.DRIVER.VERIFY` record (or declined), never lowered. Shared view capacities grew so the driver handles its own 8.8 MB store, and it verifies and lowers itself to its own image. With verification included it is about twice as fast as Python orchestrating the same components. Next: S11 (the driver as a standalone ELF64 executable). Superseded by S11 above.

#### S10 the compiler driver as XAX — 2026-10-14 (ADR-265)

S10a-S10d are complete on Linux x86-64. One XAX program, `xax_compiler_driver.xax`, owns its memory (`mmap`, `heap.view`, `munmap`) and does its own file I/O. It reads a program store and a target-package store, and decides the container, digest, and every object CID with the XAX decoder and hash. It streams graphs with the XAX graph decoder, builds the object table, lowers with the XAX backend, and writes the image or the exact diagnostic. On all 16 committed stores its output equals `compile_x86_64_views`, and it lowers its own store to its own image. It takes about the same time as Python orchestrating the same components. Semantic verification (typing, facts, object and store verification) is still orchestrated by Python and is re-cut to S10e (open). Next: S10e, and S11 (the driver as an ELF64 executable). Superseded by S10e above.

#### S10a Linux syscalls in the views profile — 2026-10-14 (ADR-264)

S10 is cut into S10a-S10d (I/O, owned memory, the `verify` driver, the `lower` driver). S10a is complete on Linux x86-64: the `x86_64-linux-views-v2` profile adds explicit Linux syscalls, and the XAX x86-64 backend program decodes each declaration and its register template, lowers it byte-identically to the bootstrap generator, and decides every rejection with the exact diagnostic. An XAX views image opens, reads, writes, and closes files natively with its own syscalls. The RISC-V backend store is unchanged. No driver is XAX yet. Next: S10b (driver-owned memory).

### Step S11

#### S11 the driver as an ELF64 executable — 2026-10-14 (ADR-267)

S11 is complete on Linux x86-64. The views profile has a process-entry variant (`x86_64-linux-views-exec-v1`: aligned entry frame, `argc`/`arg_copy`, `ud2` on return). Both generators lower it identically, and images package as a static ELF64 executable that adds no code. The compiler driver is that executable: it takes its three paths from argv, does all its work, and exits with its status. The executable rebuilds itself through three generations byte for byte as plain processes (about 25 s each). This is a component fixed point of the views-profile compiler path, not a whole-compiler B milestone. Next: S12 (general x86-64 lowering in XAX). S12a: see above.

### Step S12

#### S12 complete: S12f.4 wide values and the legacy register path — 2026-10-15 (ADR-280)

S12 is complete on Linux x86-64. The general backend program now compiles, byte for byte, every function the bootstrap compiles for the Linux executable profiles. That includes functions with values wider than 64 bits, functions on the bootstrap's legacy register path, atomics, and aggregates passed by reference. The general driver, a standalone XAX executable, does all of this itself, from the store file to the ELF file, and rebuilds itself through three generations. The bootstrap's remaining code-generation rejections for malformed or extreme inputs are declined rather than decided; ADR-280 lists them, and S14's negative equivalence covers them. These are component results, not B milestones. Next: S13 (build, package, and provenance, and the minimal command surface). S13a: see above.

#### S12f.3 atomics and by-reference aggregates — 2026-10-15 (ADR-279)

The general backend program now lowers atomics, with the bootstrap's capability check and rejections. It also lowers aggregates passed or returned by reference, byte for byte the bootstrap's. Such programs are now compiled entirely by XAX. Next: S12f.4 (values wider than 64 bits, the legacy register path, and links and rebases on the frame path). S12f.4: see above.

#### S12f.2 code generation rejections — 2026-10-15 (ADR-278)

The general backend program now makes the bootstrap's code-generation rejections itself, with the exact diagnostics. Every compile in the Linux test suites is decided entirely by XAX: 152 executables and 5 rejections. Next: S12f.3 (atomics, aggregates passed by reference, values wider than 64 bits, and the legacy register path). S12f.3: see above.

#### S12e.3 the general driver rebuilds itself — 2026-10-15 (ADR-277)

S12e.3 is complete on Linux x86-64. The verifier views doubled, so the general driver now verifies its own store. It rebuilds itself through three generations as plain processes, byte for byte, like the views driver (S11). This is a component fixed point, not a B milestone. S12e is complete. Next: S12f.2. S12f.2: see above.

#### S12e.2 the general driver — 2026-10-14 (ADR-276)

S12e.2 is complete on Linux x86-64. A second driver store, the general driver, links the general x86-64 backend program into the S11 driver. As a plain Linux process with no Python inside, it reads a program store and a Linux target, verifies the store, builds every input the general program needs (recursion-group member functions included), and writes the executable. On the Linux test programs its output is byte for byte `compile_linux_executable`'s: 117 executables and 2 rejections. It declines what the general program still leaves to the bootstrap. It cannot yet rebuild itself: its own store is beyond the verifier's input view. Next: S12e.3 (larger verifier views, so the general driver is a fixed point) and S12f.2. S12e.3: see above.

#### S12f.1 the frame lowering — 2026-10-14 (ADR-275)

S12f is cut into S12f.1 (the frame lowering) and S12f.2 (atomics, by-reference aggregates, and the legacy register path). S12f.1 is complete on Linux x86-64. The general backend program now lowers, byte for byte the bootstrap's, the functions the register-resident lowering cannot take, including floating-point code. 152 of the 157 Linux test compiles are produced entirely by XAX, and no function in those suites is left on the bootstrap's paths. Next: S12e.2 and S12f.2. S12e.2: see above.

#### S12d.2 every startup read — 2026-10-14 (ADR-274)

The XAX emission now covers every Linux startup read (arguments, environment, auxiliary vector). 148 of the 157 Linux test compiles are produced entirely by XAX; the functions still on the bootstrap's paths in those suites are floating-point code (the frame lowering). Next: S12f and S12e.2. S12f.1: see above.

#### S12e.1 image assembly and the ELF container — 2026-10-14 (ADR-273)

S12e is cut into S12e.1 (assembly and container) and S12e.2 (the driver runs the general backend). S12e.1 is complete on Linux x86-64. When the general backend program emits every function, it also places them, builds the SysV entry adapters, binds every fixup and import, and writes the static or dynamic ELF64 executable, byte for byte the bootstrap's. 143 of the 157 Linux test compiles are now produced entirely by XAX from the closure to the executable file; jsonmin compiles in 189 ms against 1,003 ms in Python. Next: S12e.2 and S12f (the remaining lowering paths).

#### S12d register-resident emission — 2026-10-14 (ADR-272)

S12d is complete on Linux x86-64. The general backend program now also emits each register-resident function's machine code, call fixups, and semantic ranges, byte for byte the bootstrap's: 827 random-program functions, jsonmin, chains, and every Linux test compile agree, and Linux compiles now use the XAX code. On jsonmin the whole per-function pipeline (closure through code) takes 247.5 ms in XAX against 977.3 ms in Python. Image assembly, the ELF container, and the other lowering paths are still Python. Next: S12e (image assembly and the container). S12e.1: see above.

#### S12c.2 register-resident analyses — 2026-10-14 (ADR-271)

S12c is complete on Linux x86-64. The general backend program now makes every analysis of the register-resident lowering: eligibility and its rejections, widths, folding, predicate tables, membership tests, uses, homes, pins, hoisted constants, and the frame. An audit compares them with the bootstrap's: 2,840 random-program functions and every Linux test compile agree. Emission still uses the bootstrap's analyses. Closure, views, prefetch, and analyses together take 114.7 ms in XAX on jsonmin; the bootstrap's analyses alone take 543.5 ms. Next: S12d (register-resident emission). S12d: see above.

#### S12c.1 value ranges and prefetch selection — 2026-10-14 (ADR-270)

S12c is cut into S12c.1 (ranges and prefetch) and S12c.2 (the register-resident analyses). S12c.1 is complete on Linux x86-64. The general backend program bounds values exactly as `upper_bounds` does: 81,492 audited bounds over jsonmin, chains, and 550 random programs agree, and so do all Linux test compiles. It selects the next-iteration prefetch on the view (the chains lookup's mark included), byte-identical executables. Closure, views, and prefetch together take 73.5 ms in XAX against 163 ms in Python on jsonmin. Next: S12c.2. S12c.2: see above.

#### S12b the general backend's lowering view — 2026-10-14 (ADR-269)

S12b is complete on Linux x86-64. The general backend program now also decides each closure function's lowering view: leaf inlining, the simplification fixed point, and the fall-through block layout. Every view of every Linux test compile, and of 340 random programs, equals `inline_leaf_calls`. The XAX path (closure and views) is about 2.6x faster than Python on jsonmin. Prefetch selection moved to S12c with value ranges. Code generation is still Python. Next: S12c. S12c.1: see above.

#### S12a the general backend's front end — 2026-10-14 (ADR-268)

S12 is cut into S12a-S12f by measurement: every function the Linux test corpus lowers for `x86_64-linux-elf-exec-v1` takes the inlining → register-resident path, so that path is ported next and the frame lowering last. S12a is complete on Linux x86-64. `xax_x86_64_general.xax` decides the target and process-entry checks, the general backend's function closure in the bootstrap's depth-first order with every pre-codegen rejection (arity, ABI layouts computed in XAX, operations, terminators, foreign entries), recursion-group members, and the image order. `compile_linux_executable` now verifies first and takes the closure from that program. Both front ends agree on all 160 compiles of the Linux test suites. Code generation is still Python. Next: S12b (the lowering view). S12b: see above.

### Step S13

#### S13 complete: S13c package resolution — 2026-10-15 (ADR-283)

S13 is complete on Linux x86-64. The general driver process now resolves a build request's packages and writes the snapshot store with the XAX store writer, byte for byte `snapshot_store(resolve_packages(...))`'s, under the default trust policy and its own resolver identity. With S13a and S13b, the whole ordinary build path runs in the XAX process: from a request store to a snapshot, from the snapshot to the executable and its provenance, plus `verify` and `inspect`. Signature-checking policies, external inputs, and profile grants decline. The store writer's 16 MiB capacity is below the general driver's own store, so S14 must grow it first. These are component results, not B milestones. Next: S14 (full-compiler generations C1 → C2 → C3). S14a: see above.

#### S13b verify and inspect — 2026-10-15 (ADR-282)

S13b is complete on Linux x86-64. The general driver process now answers `verify` and `inspect` itself: it accepts exactly the stores `xaxc verify` accepts, and its inspection records equal `xaxc inspect`'s output. The graph decoder's body view doubled to 2 MiB first, so the driver's own function body has room to grow again. Next: S13c (package resolution and snapshot formation). These are component results, not B milestones. S13c: see above.

#### S13a build requests and provenance — 2026-10-15 (ADR-281)

S13 is decomposed into S13a (build requests and provenance), S13b (`verify` and `inspect`), and S13c (package resolution and snapshot formation). S13a is complete on Linux x86-64. The general driver now takes a command. Its `build` command makes, as a plain process with no Python inside, what `xax_build.build` makes for a resolved snapshot's request: the Linux x86-64 executable and its canonical provenance object, byte for byte. The digest and the CID come from the S2 hash, and `build`'s rejections before lowering and for the requested artifacts are exact. Android packages, Windows DLLs, and other targets decline. The general driver still rebuilds itself through three generations, now with its `lower` command. These are component results, not B milestones. Next: S13b; first, grow the graph decoder's body view, because the driver's function body is 36 KB below its capacity. S13b: see above.

### Step S14

#### S14 complete: S14b the production compiler's generations — 2026-10-15 (ADR-285)

On Linux x86-64 the production compiler now builds itself through its ordinary path. Each generation resolves the compiler's own build request to its snapshot and builds the snapshot into the next compiler and its provenance, all as plain processes with no Python inside. Generations 1, 2, and 3 are byte for byte the same executable, equal to the bootstrap's own compile, and they agree with each other and with the bootstrap on a 72-case positive and negative corpus. The B levels are derived from the committed record for this declared scope: B0, B2, B3, and B4 hold; B1, B5, and B6 do not. The driver's verification rejections are its own record, required package paths such as signatures and external inputs are not XAX-hosted, and compiler evolution still edits Python builders. The seed still requires Python, every other target is still compiled by Python, and the whole production compiler is not self-hosted. Next: S15. S15a: see above.

#### S14a the compiler compiles itself with its optimizing backend — 2026-10-15 (ADR-284)

The production compiler on Linux x86-64 (the general driver) is now compiled by its own optimizing backend. The views-built driver (C0) compiles it to C1; C1 compiles it to C2, and C2 to C3. C1, C2, and C3 are byte for byte the same 6.9 MB executable, and equal to the bootstrap's own compile. That executable is four times smaller than the views-built one and rebuilds the compiler in 31 s instead of 103 s. Getting there fixed a register-allocator bug in the bootstrap reference (mirrored in XAX), quadratic memory use and unchecked buffer writes in the XAX backend program, and capacities. This is a component fixed point, not yet the B-milestone generations. Next: S14b (generations through `resolve` and `build` with provenance, and the positive/negative equivalence corpus). S14b: see above.

### Step S15

#### S15e.4 browser pages — 2026-10-21 (ADR-322)

The production compiler's `build` now makes the browser page of a `wasm32-browser-v1` target itself: the general x86-64 program lowers the closure to the WebAssembly module and writes the page, byte for byte the bootstrap's (`compile_wasm_bound_target` + `emit_browser_page`), with the same diagnostic on every rejection; 340 differential pages agree and none declined. The compiler's own lowering views needed a larger region (41M words; the arena now starts at 73M), so the seed was rotated in two stages; the new seed (16,131,490 bytes) rebuilds itself to a fixed point. JVM jars, Android packages and the raw images remain the bootstrap's (S15e.5, S15e.6).

#### S15e.3b, S15e.3c, S15e.7 DLLs, accelerator deployments and SPIR-V modules — 2026-10-21 (ADR-319 to ADR-321)

The production compiler's `build` now makes Windows DLLs (exports, loader forwards, DllMain and its loader-lock rules), accelerator deployment packets and SPIR-V compute modules itself, inside the general x86-64 program; each equals the bootstrap's bytes or exact rejection on its test programs and on random corpora (620 DLL requests, 120 accelerator requests, 420 SPIR-V kernels), with none declined. The compiler outgrew the driver's 32 MiB store views, so they were raised to 64 MiB first and the seed rotated (ADR-319); the new compiler is a fixed point of `selfbuild.sh` from that seed. Still Python: the browser Wasm page, JVM jars, Android packages, the raw x86-64, Wasm and AArch64 images, and Windows functions only the legacy register path takes.

#### S15b.3e B1 holds for the Linux x86-64 production compiler — 2026-10-21 (ADR-318)

The production compiler's `verify` now decides graphs that call several different resource callees before their own decision: it remembers which graphs it has already accepted (the bootstrap does not parse those again), waits on the first callee it has not, and checks the waiting graph again once that callee is accepted. On 800 random multi-callee programs every outcome is the bootstrap's and none declines. The evidence re-run has C1 = C2 = C3 = the bootstrap's compile with no recorded rejection gap: **B0 to B6 all hold for the Linux x86-64 production compiler**, and the Python-free seed rebuilds it. The whole multi-target compiler still holds none of B0-B6 (other targets are built by Python backends). Next: S15e.3b-S15e.7.

#### S15e.3 Windows executables built by the production compiler — 2026-10-17 (ADR-317)

The production compiler's `build` now makes Windows PE32+ executables itself: the general x86-64 program lowers the Windows calling convention (imports through the import table, COM methods, arguments on the stack), applies the bootstrap's Windows-only peephole, and writes the PE container. On the Windows test programs and 850 random ones the executable and every rejection equal the bootstrap's. The compiler rebuilds itself from the pinned seed with no rotation. Windows DLLs, and functions only the bootstrap's older register path takes on Windows, are still built by the bootstrap (S15e.3b). Next: S15e.4 (the browser Wasm page).

#### S15e.2 Linux AArch64 executables built by the production compiler — 2026-10-17 (ADR-315, ADR-316)

The production compiler's `build` now makes Linux AArch64 executables, static and dynamic, with a new AArch64 backend written in XAX: its register allocator, its general frame lowering (floats, products, sums, aggregates, stack storage), the syscall and import thunks and the ELF container. On every AArch64 test program and 340 random ones the executable, its provenance and every rejection equal the bootstrap's. The compiler grew past its image buffer, which was raised to 16 MiB; the seed was rotated deliberately and rebuilds itself to the same bytes. The evidence re-run keeps B0 and B2-B6 for the Linux x86-64 production compiler (B1 still has its one gap). Code addresses, indirect calls, atomics and the legacy register path on AArch64 still decline to the bootstrap. Next: S15e.3 (Windows PE32+).

#### S15d.4b the compiler changes itself by structural transactions — 2026-10-16 (ADR-314)

The compiler's `edit` command now takes the protocol's own graph mutations: insert a pure node before another, delete an unused one, replace an operand, change a result type, disconnect and connect edge arguments, with inserted nodes usable by later mutations in the same transaction. It checks every precondition exactly as the Python workspace does (same rule, same expected and actual) and produces the same store byte for byte. With it the compiler was changed structurally through its evolution ledger: entry 0002 deletes six unused constants from the compiler's main function. The self-built compiler replays the whole ledger from the builders' baseline to exactly the committed stores and verifies them, rebuilds itself to a fixed point from the pinned seed, and B6 (ordinary evolution without a second implementation) is now derived as holding for the Linux x86-64 production compiler. The x86-64 views backend needed room for the larger compiler (44 MiB of code, two-word node ranges). Still open: B1's one gap and the other targets (S15e.2-S15e.7); the whole multi-target production compiler stays at none of B0-B6.

#### Evidence after S15b.3d: every corpus rejection is the bootstrap's — 2026-10-16 (ADR-313)

The re-run (`benchmarks/full_selfhost_evidence.json`) has C1 = C2 = C3 = the bootstrap's own compile (11,674,511 bytes) and all 38 verification rejections of the 123-case corpus written exactly as the bootstrap writes them. B0 and B2-B5 hold. B1 still does not: the one recorded gap (a graph calling two different resource callees before its own decision) declines. The x86-64 views backend's jump table had filled with the larger driver; a jump record is now two words. The Python-free seed rebuilds the same compiler.

#### S15b.3d the compiler's verification rejections, nearly complete — 2026-10-16 (ADR-311, ADR-313)

The production compiler's `verify` now writes the bootstrap's exact rejection in the cases it used to leave undecided: builds that reference each other (a provenance's snapshot, a request's package), stores missing objects that a nested build object reaches, function and type corner cases, and the memory checks that quote a declaration (a foreign function's signature, a call contract, a code-entry type, an accelerator target's operation contracts) or a stack-owner entry's body. A caller's check now waits for the callee's graph when the bootstrap would parse the callee first. Over the randomized verification corpora (16 hash seeds of the object-site corpus and the type, graph, memory and use corpora) and 36 collected declaration and stack-owner stores, the self-built compiler declined none and wrote no diagnostic that differs from the bootstrap's. One narrow class still declines: a graph that calls two different resource callees before its own decision. Two compiler bugs were found on the way: the general x86-64 backend miscompiles a variable copy whose source keeps advancing (worked around here; the backend fix is its own task), and an internal header word was shared by two uses. Whether B1 holds is decided by the evidence re-run (see the evidence section above: it does not yet).

#### S15d.4a structural compiler changes as transactions — 2026-10-16 (ADR-312)

The compiler's `edit` command can now replace any reference in the store (a function's graph, a module's function, a type or constant) with new objects carried in the transaction record, rebuilding everything that depends on it, byte for byte as the Python reference does. That makes every structural compiler change expressible as a transaction; writing the fine-grained graph mutations (insert, delete, rewire nodes) in the engine is the next step (S15d.4b), and B6 is not yet established. (Superseded by the S15d.4b section above.)

#### S15c.5a room for the compiler's largest function — 2026-10-16 (ADR-310)

The program that compiles the compiler kept a 12.6M-word buffer for the final executable reserved through the whole compilation, although it is only used at the very end; with the next feature the compiler's largest function no longer fit beside it. The buffer is now taken at the end. The seed was rotated deliberately and rebuilds itself to the same bytes. Next: S15c.5.

#### Evidence after S15c.5: B5 holds for the Linux x86-64 production compiler — 2026-10-16

`bench_full_selfhost.py` and `bench_python_free_seed.py` were re-run (with `XAX_REQUIRE_NATIVE=1`) on the committed compiler after S15c.5, S15c.5a and S15e.1. Derived by `xax_selfhost.linux_x86_64_status`: **B0, B2, B3, B4, B5 hold; B1 and B6 do not.** B5 holds because no required build path of the declared scope is left to Python any more (signed resolution was the last) and no generation has an ELF interpreter. B1 is still blocked by the rejection-exactness gaps (S15b.3d) and one of 23 corpus verification rejections; B6 by the edit engine's vocabulary (S15d.4). The seed still requires no Python.

#### S15c.5 signed resolution in the production compiler — 2026-10-16 (ADR-309)

The production compiler can now resolve a build under a trust policy that requires package signatures: the new `resolve-trusted` command takes the policy and the signatures as a small file of objects, verifies every signature in XAX, and writes the same signed snapshot as the bootstrap resolver, or the same rejection. That was the last required build path the compiler left to Python for its declared scope. Whether B5 now holds is decided by the evidence re-run, not by this note.

#### S15e.1 RISC-V images built by the production compiler — 2026-10-16 (ADR-308)

The production compiler's `build` now makes RISC-V raw images itself, with the RISC-V backend that was already written in XAX: the artifact, its provenance, and every rejection equal the bootstrap's. The remaining targets (AArch64 Linux, Windows, the browser, JVM, Android, accelerators and SPIR-V) are listed as their own steps; each still needs its lowering written in XAX, and until then only the bootstrap builds them. Next: the evidence re-run and the final gate report.

#### S15e.0 room for target backends in the compiler — 2026-10-16 (ADR-307)

The compiler's own build nearly filled the scratch memory of the program that compiles it (62.21M of 62.91M words), mostly because the buffer for one function's machine code was 18 times larger than the compiler's largest function needs. The buffer is now 2M words, freeing about 6M words for the backends S15e adds to the driver. The seed was rotated deliberately and rebuilds itself to the same bytes. Next: S15e.1.

#### S15d.2-S15d.3 the compiler changed by its own transactions — 2026-10-16 (ADR-305, ADR-306)

The compiler's committed store is now its historical Python construction plus a ledger of transactions, and the first transaction is a real change made without touching any Python compiler code: the compiler's `resolve` and `build` now accept up to 100 external input files instead of 64. The compiler applied the transaction to its own store with its `edit` command, verified the result, rebuilt itself to identical bytes, and the new compiler behaves as intended while still matching the bootstrap's results. B6 (bootstrap independence) is still not established: the transaction engine can only change operations and constants, so most compiler changes still need the Python builders. Next: S15d.4 (a larger transaction vocabulary), S15c.5, the S15b.3d remainder, S15e.

#### S15d.1 semantic transactions in the production compiler — 2026-10-16 (ADR-304)

The production compiler can now change a canonical store itself. Its new `edit` command takes a small transaction record (change an arithmetic operation, or the value of a constant, at a named node of a named function), verifies the store, rebuilds every object that depends on the change, and writes the new store. The result is byte for byte what the existing Python workspace commits for the same transaction, and it rejects where the workspace rejects. On the compiler's own store an edit takes about 15 seconds and the result verifies. Next: S15d.2 (the committed compiler stores become authoritative, with a ledger of transactions) and S15d.3 (a real compiler change made this way).

#### S15d.0 room for the compiler's own lowering views — 2026-10-16 (ADR-303)

The general x86-64 program keeps the lowering view of every function of the compiler at once, and after S15c those views filled 99.6 % of their region. The program image's buffer now lives in a part of the program's memory that was unused, which lets the views region grow by half without taking memory from anything else. The seed was rotated deliberately: the previous seed built the new compiler, which rebuilds itself to the same bytes with no Python on `PATH`. Next: S15d.1.

#### S15c.1-S15c.4 grants, external inputs, Ed25519 signatures, capacities — 2026-10-16 (ADR-298 to ADR-302)

The production compiler now decides four build paths it used to leave to Python. `resolve` checks profile grants and rejects an undeclared one with the bootstrap's own diagnostic. `resolve` and `build` take external input files, hash them in XAX, and record or check their digests. `build` verifies package signatures under a policy that requires them, with Ed25519 implemented in XAX (SHA-512 and the curve arithmetic), and rejects in the bootstrap's order with its exact diagnostics. An input past one of the compiler's declared capacities is the compiler's own rejection instead of a decline. Every scenario equals the bootstrap given the same inputs and the reference verifier, on the views-built driver and on the compiler built by its own backend, which still rebuilds itself to identical bytes from the pinned seed. Still open for B5: making signed snapshots (S15c.5). The B levels are unchanged until the evidence is re-run. Next: S15d.

#### S15b.3d objects inside a graph's parse — 2026-10-15 (ADR-297)

A graph that names a malformed type, uses an unproven constant, applies a sum operation to a type of another form, or belongs to an undecided recursion group is now rejected with the bootstrap's own diagnostic. So is a sum or tuple type with a malformed item index, and an invalid use the bootstrap reaches at the same node as another check. Over the exactness corpora, declined rejections fell from 54 to 10, and none differs from the bootstrap. Still declining: the memory engine's declaration and pointer decoders, stack-owner entries, a few nested build decoders. B1 does not hold yet. Next: the remaining S15b.3d sites, then evidence.

#### S15b.3d nested decoders — 2026-10-15 (ADR-296)

The production compiler now follows the bootstrap into two more nested decoders: a recursion group's member types, and a build snapshot's request and packages. It also types an object named as a type on demand. The two corpus rejections that were not yet exact now are. Next: the remaining S15b.3d sites, then evidence. S15b.3d objects inside a graph's parse: see above.

#### S15b.3c exact invalid-use rejections — 2026-10-15 (ADR-295)

A graph that uses a value that does not exist, or that does not dominate its use, is now rejected with the bootstrap's own diagnostic. Any earlier check the bootstrap's first pass makes comes first, and the compiler no longer writes a record of its own for any verification rejection. What still declines: memory rejections that quote a foreign, lend, target-operation or bounded indirect-call declaration; a stack-owner entry's contract; and a constant or type the bootstrap first reaches inside a graph. B1 does not hold yet. Next: S15b.3d.

#### S15b.4 exact code generation rejections — 2026-10-15 (ADR-294)

The production compiler now rejects with the bootstrap's own diagnostic where it reaches the bootstrap's code generation failures on malformed or extreme inputs. These include unencodable stack offsets, malformed syscall names, foreign calls of other ABIs, startup reads of other names, a call with two machine results, wrong pointer widths, and one symbol imported from two libraries. Every such program a test builds is the bootstrap's exact rejection. Rules no verified program reaches are recorded as such. B1 still waits on S15b.3c, a graph's invalid uses. Next: S15b.3c. S15b.3c: see above.

#### S15b.3a-S15b.3b exact graph rejections — 2026-10-15 (ADR-292, ADR-293)

The production compiler now writes the bootstrap's own diagnostic for a graph that fails operation typing, a terminator, a memory-fact check, linear resource flow, or a branch target. The typing program follows `_parse_graph`'s order and renders the record that decides the graph's outcome. On every corpus and mutated graph the compiler's `verify` either matches the bootstrap exactly or declines. Over the typing, linear and memory corpora, 2290 rejections are exact, none differs, and 18 decline. Still declining: memory sites that quote a foreign, lend, target-operation or bounded indirect-call declaration, and a stack-owner entry's contract. Invalid uses still carry the driver's own record. B1 does not hold yet. Next: S15b.3c. S15b.4: see above.

#### S15b room for the compiler's image — 2026-10-15 (ADR-291)

The general x86-64 program can now assemble a compiler image of up to 12 MiB, up from 8 MiB. The compiler's own image is about 8 MiB and grows as S15b adds the bootstrap's diagnostics. The seed was rotated deliberately: the previous seed built the new compiler, which rebuilds itself to the same bytes with no Python on `PATH`. The B levels are unchanged. Next: S15b.3. S15b.3a-S15b.3b: see above.

#### S15b.1-S15b.2 exact object, type, and constant rejections — 2026-10-15 (ADR-288, ADR-289)

The production compiler now reports the bootstrap's own diagnostic when it rejects a store for an object, type, constant, or store-level fault, and it reports the first one in the bootstrap's order. The store verifier writes every object rejection itself, including entity, values and their exact types. It also computes which graphs `verify_store` parses, in which order, before which object fails. The driver follows that order, and renders type and constant rejections from the typing program's records. On 480 mutated stores the compiler's `verify` accepts exactly what the bootstrap accepts, and every rejection it makes outside the graph checks is the bootstrap's. Graph rejections (operation typing, terminators, memory facts, linear flow, invalid uses) still carry the driver's own record. A few cases the bootstrap decides through another object's decoder decline. B1 does not hold yet. Next: S15b.3. Image capacity and S15b.3a-S15b.3b: see above.

#### S15b.0 room for the driver's own verification — 2026-10-15 (ADR-287)

The input view the verifier and the backends read grew from 256 MiB to 512 MiB, so the driver can keep verifying its own store as S15b adds the bootstrap's diagnostics to it. The typing program's own input stays bounded at its former size. The seed was rotated deliberately: the S15a seed built the new compiler, which rebuilds itself to the same bytes with no Python on `PATH`. The B levels are unchanged. Next: S15b.1. S15b.1-S15b.2: see above.

#### S15a a Python-free seed — 2026-10-15 (ADR-286)

The Linux x86-64 production compiler no longer needs Python to start. Its seed is a pinned copy of the compiler as its own build made it, committed with the compiler's build request. A shell script makes the seed rebuild the compiler twice, and both builds equal the seed, with only `sh`, `dirname`, `mkdir`, `chmod`, and `cmp` on `PATH` and no Python anywhere. The committed record derives "seed requires Python: no". The B levels are unchanged (B1, B5, and B6 still do not hold). Next: S15b to S15e. S15b.0: see above.

#### S15f.4 bare-metal AArch64 images and S15e.3b hosted legacy path — 2026-10-22 (ADR-325, ADR-326)

The production compiler now builds bare-metal AArch64 load images itself. Before, only Python did. The AArch64 program gained the bootstrap's legacy register path, which these profiles use, and the image is the bundle code. On 600 random programs (spills, calls, homes, wide joins, loops, traps, narrow-width rejections) and the frame and offset rejections, the output equals the bootstrap's. On Windows, functions the bootstrap lowers on its hosted legacy register path are now built by the general program too, including compares, imports and COM calls, code addresses, heap views and checked accesses. 230 programs that reach that path and 20 rejection cases equal the bootstrap's. The seed was rotated (`ec14532e…`) and rebuilds itself (seed = C1 = C2). Every target except JVM jars and Android packages is now built by the production compiler.

#### S15e.5a JVM JARs for the integer subset through XAX — 2026-10-22 (ADR-327)

A standalone XAX program (`xax_selfhost_jvm`, store `compiler/bootstrap/xax_jvm_general.xax`) now builds JVM JARs for `jvm-classfile-v1` programs that use only integer operations, byte for byte equal to `compile_jvm_bound_target`'s. `build` asks it first and falls back to the bootstrap when it declines. Results:

- 330 seeded random programs agree, none declined.
- Inside `test_xax_jvm.py`, 39 JARs and 1 rejection agree, 61 decline (floats, platform calls, traps), none disagree.

The production driver does not contain the program yet, so the bootstrap status is unchanged.

#### S15e.5b JVM floats and conversions through XAX — 2026-10-22 (ADR-328)

The XAX JVM program now also lowers float constants, arithmetic, compares and conversions, including the trapping float-to-integer truncations. Results, checked against the bootstrap:

- In `test_xax_jvm.py`, 86 JARs and 1 rejection agree, 14 decline (platform calls and their rejections), none disagree.
- In `test_xax_selfhost_jvm.py`, every conversion across eleven integer widths and both float formats agrees byte for byte.

#### S15e.5c JVM references and platform calls through XAX — 2026-10-22 (ADR-329)

The XAX JVM program now handles JVM reference values and platform calls: static, virtual and interface methods, and static fields. It decides `_foreign_member`'s rejections exactly. Checked against the bootstrap, `test_xax_jvm.py` gives 94 JARs and 4 rejections that agree, and 1 decline (the memory profile), none disagreeing. The memory, general and object profiles still fall back to the bootstrap.

#### S15e.5d JVM object kinds through XAX — 2026-10-22 (ADR-330)

The XAX JVM program now builds the object kinds byte for byte with the bootstrap: `new`, arrays, `ldc`, instance and static fields, `checkcast` and `instanceof`. In `test_xax_jvm_objects.py`, 6 JARs and 3 rejections agree, and 1 callback declines.

#### S15e.5e JVM callbacks through XAX — 2026-10-22 (ADR-331)

The XAX JVM program now builds callbacks: JDK streams and comparators that call XAX functions. It also accepts the memory and general class-file profiles. Every compile in `test_xax_jvm_callbacks.py`, `test_xax_jvm_objects.py`, `test_xax_jvm_import.py` and `test_xax_jvm.py` either agrees with the bootstrap or declines, and none disagree. The declines are a stack allocation and the memory-profile rejection.

#### S15e.5f/S15e.5 JVM aggregates, the full test run, and JVM JARs through the production compiler — 2026-10-22 (ADR-332, ADR-333, ADR-334)

- The XAX JVM program builds aggregates and sums as flattened `long[]` values. In `test_xax_jvm_general.py`, 3 compiles agree and 12 decline (the memory machinery); none disagree.
- The full suite after the S15 steps: its failures are fixed (the Linux request bit, the 64 MiB BLAKE3 input, the inventory, the native-width test) or environmental (wheel setuptools, and xdist workers that crashed under memory pressure).
- The production driver builds JVM library and executable JARs. The verifier's input view is now 1 GiB, and the x86-64 views backend has more room. The seed was rotated in two stages to `445bdf00…` (seed = C1 = C2). The seed binary's hello JAR is byte-equal to `build`'s.
- Still open:
  - The selfhost closure and full-selfhost evidence have not been re-run against the new stores.
  - The serial rerun of the seven crashed tests.

#### S15e.6, S15g and the full test run after them — 2026-10-29 (ADR-340 to ADR-353)

- Android's layers are XAX programs that `build` asks first: the APK container, v2 signing, the binary manifest and `resources.arsc`, the bridge DEX, the multi-export ELF container, the unsigned and managed carrier decisions, and the JVM-to-DEX lowering and writer (S15e.6a-S15e.6g). The driver's Android path is drafted as four steps (S15e.6h, ADR-351). Until those steps are done, the whole compiler's blocker still names Android packages.
- The DEX bridge frontend was split into two graphs to fit the graph decoder's capacity (ADR-352).
- The views backend's closure work stack now grows; it used to decline once one function called the same helper more times than its store had objects (ADR-353). The backend and driver stores were regenerated, the ledger rebased, and the seed rotated to `f968cdd7…` (seed = C1 = C2).
- S15g evidence was re-run on the final stores with `XAX_REQUIRE_NATIVE=1`:
  - x86-64, closure (8 B1 images and 28 stores, all agreeing), full self-host, and the Python-free seed.
  - The Linux x86-64 production compiler holds B0-B6, and its seed requires no Python.
- The full suite (`-n 2`, before ADR-353): 1594 passed, 59 skipped, 13 failed, 3 errors. The fixed regression:
  - The S11 driver declined the four stores the work stack overflowed.
  - After the fix, those four stores, store regeneration, the driver suites and the evolution test pass: 42 passed, 324 subtests.
- The four tests whose xdist workers crashed under memory pressure pass serially: `test_argument_counts`, the general driver's self-rebuild, the evolution test and `test_declared_rejections`.
- Environmental failures:
  - The `compiler` package import needs the repository root on `sys.path` (`test_oi03`, `test_oi06`, the `test_oi07`-`test_oi09` collection errors).
  - Wheel builds fail on this host's setuptools (`install_layout`).
- Already failing before this work: `test_windows_construct_platform_is_on_the_host_surface`. `xax_contract`'s construct platforms lack `android-libxposed`, added in `5d390bd`.

#### S15e.6h unsigned APKs in the self-built compiler — 2026-10-29 (ADR-354, ADR-355, ADR-356)

- The Android shared object bundles are built by the XAX AArch64 program (S15e.6h.1, ADR-354).
- One XAX program, `xax_selfhost_android`, builds every unsigned APK (S15e.6h.2, ADR-355). It decodes the package's carriers, decides their rules (U1-U60, M1-M7) and chains the AArch64, ELF, manifest, resource-table, DEX and APK programs. Under `XAX_GENERAL_FRONTEND_DIFF=1`, 127 APKs and 88 rejections equal the bootstrap's, and none is declined.
- The general driver builds unsigned APKs through that program (S15e.6h.3, ADR-356). The request takes the Android path, the program is called twice (roots, then build), and its rejections are the driver's own.
- The regenerated driver did not fit two capacities, and both were fixed (S15e.6h.4, ADR-356):
  - The previous seed's general x86-64 program could not emit the Android program's 1.56 MB decoding phase. The decoding is now three phases.
  - The views backend program ran out of code at 79.7 MiB. Its code region is now 128 MiB.
- The driver, request, S10 driver and backend stores were regenerated, and the ledger rebased. The seed was rotated to `ee974928…` (29,183,659 bytes; seed = C1 = C2).
- `bootstrap_status` now names only signed APKs and libxposed JVM modules (S15e.6i) as outside the production compiler.

#### S15e.6i.1 signed APKs in the self-built compiler — 2026-10-29 (ADR-357)

- `build-signed <snapshot> <artifact> <provenance> <transport> [inputs]` is `build` with one SIGN effect: the package's SIGN capability, with the transport file's bytes as its value.
- The request helper checks the effect as `validate_build_effects` does and lays out the signer's input. The XAX APK signer's transport mode makes `build`'s signing rejections, then signs the APK the Android program wrote.
- `test_signed_apks` covers the signed APK and its provenance and every signing rejection; all equal `build`'s.
- The driver's function takes 2,078,110 of the pinned seed's 2,097,152 CFG input words; its graph is 2.02 MB of the graph decoder's 2 MiB.
- The stores were regenerated and the ledger rebased. The seed was rotated to `c25276ad…` (seed = C1 = C2).

#### Ledger transactions 0001–0003 and the dynamic-limit work — 2026-11-05 (ADR-364, ADR-365, ADR-366)

- 0001 (ADR-364): the edit engine checks each new object's exact preimage instead of reserving about 6 MiB per object in its 16 MiB region. Seed `d21bd059…`.
- 0002 (ADR-365): the native general backend's block layout no longer leaks a queue per search, and loop slots keep one cycle flag per block instead of an nb × nb matrix. BBC's hanoi decision (12,142 blocks) now builds. Seed `e3df0fe0…`.
- 0003 (ADR-366, OI-52): a record's supplied objects are bounded by the transaction's new-object table, not by the 256-row mutation table. The extra rows grow from past the batch as they are touched. The old layout also let 256 supplied objects plus a new constant overrun the next table. Seed `ab9621b6…` (C1 = C2, 616 s).
- Still fixed (OI-52 follow-up): the 64 MiB store family. That is the driver's file view, the writer's input, the edit batch and the native container decoder. A 71.7 MB store (BBC's Windows driver) is rejected with `DRIVER-FILE-CAPACITY` (verify) and `DRIVER-SNAPSHOT-CAPACITY` (edit). Other fixed limits are 256 mutations per record and 65,536 objects per store.
- The Python reference `StoreReader` copied the rest of the store for every object that the native decoder had not parsed. A store past the decoder's capacity took over 5 minutes to read; it now takes 12 s.

#### Optimization P0 baseline and the P1 blocker — 2026-11-05

- P0 ([compiler_cost_2026-11-05.json](compiler/benchmarks/compiler_cost_2026-11-05.json)): with the pinned seed on an idle 4-vCPU host, `verify`, `edit` and `resolve` of the compiler's own stores each take about 54 s (1.6, 2.2 and 1.7 GB peak); `build` takes 260–271 s (2.9 GB) and reproduces the seed byte for byte.
- 98.7% of the 62 MB driver store is graph bodies. 83% of its 3.85 M block parameters are single-source: the deleted builders' DSL threaded every live variable through every block.
- P1 (remove those parameters by graph-replacing transactions) is blocked by the edit engine's fixed preimage region. It reserves about 6 MiB per new object in 16 MiB, and a function replacement cascades through every caller up to the 2 MB driver main graph, so one transaction can rebuild only about 10 MB. Even 73 functions are refused (`DRIVER-EDIT-CAPACITY`). The next step is an edit-engine change that grows that region on demand, then a self-build and seed rotation.

- *Followed by:* "P1 measured as a lowering-view pass; not adopted — 2026-11-07" below.

#### P1 measured as a lowering-view pass; not adopted — 2026-11-07

- A reference prototype of P1 (SCC form: a strongly connected set of block parameters whose outside arguments are one
  value is that value) removes about 90% of the lowering views' block parameters and edge arguments on three compiler
  stores (store writer 9,482 → 882, graph decoder 2,178 → 425, DEX JVM 41,245 → 3,225).
- On the reference x86-64 register path the effect is mixed: `jsonmin` +8% bytes and +10% time, `uniqcount` −5% bytes
  and −8% time ([p1_view_pass_2026-11-07.json](compiler/benchmarks/p1_view_pass_2026-11-07.json), MEASURED). P1 is
  not added natively (ADR-385); the next forms to try are P1 on the frame path only, or live-range splitting.

#### Self-hosting evidence re-run on the committed stores — 2026-11-05

- `selfhost_x86_64_evidence.json` and `selfhost_closure_evidence.json` were stale: the CFG, graph-decoder and x86-64 backend stores changed in S15e.6i.2a after they were recorded. Both were re-run on Linux x86-64 with `XAX_REQUIRE_NATIVE=1`; every component's authority is `xax`.
- x86-64: all ten gen1 images equal the bootstrap references. RV64 closure: all eight gen1 images equal the references; the emulated store verifier equals the native one on all 29 committed stores (now including the 62 MB general driver and the 30 MB Android store); the emulated hash equals production on all 29; B4 holds.
- The closure bench now verifies each store in a child process of its own, and the emulator packs its input words in one buffer: the driver store's verification had exceeded a 16 GB host. `test_every_b1_entry_is_bound_to_the_committed_store` passes again. (Stale again after ledger 0006; see "Full test run on Linux x86-64 — 2026-11-06".)

#### Full test run on Linux x86-64 — 2026-11-06

- The run left unfinished on Windows (1613 of 1749) was repeated on Linux x86-64 (Python 3.13, 4 vCPUs, 15 GB, `core.autocrlf` unset) at `3e05f4e`: `python -m pytest -v -n 4 --durations=15`, log written to a file.
- No test hangs. With 4 workers the run exceeds 15 GB: 16 workers were killed for memory and xdist stopped at 1724 of 1749. The 17 tests running in a killed worker and the 26 never started were rerun one at a time (`-n 0 -v`, 73 min). `test_the_compiler_replays_the_ledger` alone takes about an hour (it replays ledgers 0001–0017 with the seed's `edit` and `verify`); it is slow, not hung. On a host of this size run the slow group with `-n 1` or `-n 2`.
- Result: everything passes except the failures below. None comes from the commit-ID remap or from line endings.
  - **Fixed:** the four OI-19 and OI-20 tests. Both benches read the reference compiler's modules from `compiler/src/`, which ADR-363 had moved to `compiler/reference/`.
  - **Fixed:** `selfhost_x86_64_evidence.json` was stale (the graph decoder, store decoder, typing, store verifier and store writer stores changed in ledgers 0006 and later). Re-run natively with `XAX_REQUIRE_NATIVE=1` (12 min): all ten gen1 images equal the bootstrap references, the native verifier agrees on all 29 stores, gen3 = gen2, authority `xax`. `selfhost_closure_evidence.json` is stale for the same stores; its re-run emulates the RV64 verifier over every store, which the last record puts at about 9,400 s (not the 22 minutes noted in `XAX_HANDOFF.md`). `test_every_b1_entry_is_bound_to_the_committed_store` passes once both are current (closure re-run: see "RV64 self-hosting closure evidence re-run — 2026-11-06").
  - **Target change (3 tests):** ledger 0007 (ADR-371) added operations 77 and 78 to `x86_64-linux-elf-exec-v1`, which changes the target's CID. The committed R6 generation-0 stores (`r6_xb64`, `r6_xcksum`) and `oi37_chains_evidence.json` embed the old target, so `test_request_reconstructs_generation_0` (twice) and `test_committed_artifact_identity_reproduces` fail. All three pass at `733e29b`, the commit before. Not changed in this run; rebuilt afterwards (see "R6 stores and the chains identity rebuilt for the ADR-371 targets — 2026-11-06").
  - **Step D (`XAX_CONTINUATION.md`):** the x86-64 views backend program does not lower operations 77 and 78 (`XAX.X86_64_VIEWS.UNSUPPORTED_OPERATION`), and the driver uses them since ledger 0009. `NativeGeneralDriver` therefore cannot lower the driver, which fails the setup of every class built on it: 55 tests in `test_xax_selfhost_general_build`, `_general_commands`, `_general_driver`, `_general_resolve`, `_verify_exact`, `_s15c`, `_edit`, plus `test_xax_selfhost_compiler_fixed_point` (2) and `test_the_raised_input_bound`. In `test_xax_selfhost_driver::test_every_committed_store`, the S11 views driver rejects the six stores that use the operations (`XAX.TARGET.OP…`) where the reference views backend builds them. The stale `full_selfhost_evidence.json` (it predates ledger 0001) also fails `test_the_record_describes_the_committed_compiler`, `test_the_record_decides_whether_the_seed_requires_python` and `test_the_bootstrap_seed_is_native`.

#### R6 stores and the chains identity rebuilt for the ADR-371 targets — 2026-11-06

- Ledger 0007 (ADR-371) changed the `x86_64-linux-elf-exec-v1` and Linux AArch64 target objects, so the committed R6 stores and the OI-37 chains programs embedded the old targets' CIDs. Rebuilt on the user's decision; every built executable is byte-identical to the one recorded.
- `r6_xb64`: re-recorded in full (`bench_r6_xb64 --write`, Linux x86-64): generation 0 from the construction request, generation 1 by the same maintenance transaction (same transaction size, touched and reused objects), the deployed `xb64` matches coreutils `base64 -w 64` on 40/40 cases, and the selftests exit 0. The `app` and `test` artifact digests are unchanged; the stores, roots, provenance and request objects are new.
- `r6_xcksum`: its phones are not attached here. New `bench_r6_xcksum --rebind <reason>` rebuilds both generations exactly as `--write` does and keeps the recorded phone deployments only when every artifact the phones ran is byte-identical: `app` and `test` of both generations, and the incomplete-edit guard, rebuilt from the previously committed generation 0 with that store's own target. All are identical, so the stores, roots, provenance, request objects and maintenance record were recomputed and the evidence carries a `rebound` record.
- `oi37_chains_evidence.json` (MEASURED): new `linux_chains --bind-committed <reason>` recompiles the four programs and, only when each executable is byte-identical to the measured one, replaces the program roots and the index program's target CID; the raw samples are kept, since they time exactly those executables. All four are identical.
- `test_xax_construct.py` (both `test_request_reconstructs_generation_0`) and `test_xax_chains.py::test_committed_artifact_identity_reproduces` pass, with `test_replacement_matrix.py` and `test_status_docs.py`.

#### RV64 self-hosting closure evidence re-run — 2026-11-06

- `selfhost_closure_evidence.json` re-run on Linux x86-64 at `8f23334` with `XAX_REQUIRE_NATIVE=1` (`bench_selfhost_closure.py --write`, 6,572 s; most of it is the emulated verifier on the driver, Android and x86-64 general stores). Every component's authority is `xax`.
- All eight gen1 RV64 images equal the bootstrap references and name the committed stores; the emulated store verifier equals the native one on all 29 committed stores; the emulated hash equals production on all 29; B4 holds (gen2 equals the gen1 verifier image).
- `test_every_b1_entry_is_bound_to_the_committed_store` passes. The run takes longer than a 2-hour tool limit here; start it detached (`setsid nohup …`).

#### W4 the Python compiler in `compiler/reference/` — 2026-11-04 (ADR-363)

- 56 Python compiler modules (inventory classes A, B, C and `xax_bootstrap`) moved to `compiler/reference/`. `compiler/src/` keeps 72 modules: the native runners and tooling.
- Both directories are on the import path (`src` first). pytest sets it from `pyproject.toml`. `setup.py` packages every module of both directories.
- Fixed in passing: the wheel's hand-kept module list had drifted and left out 15 modules. A wheel built with isolation now installs all 128 modules and runs `xaxc`.

#### W3 the M14 Python bootstrap retired — 2026-11-04 (ADR-362)

- Deleted: the M14 Python zipapp seed, the three OI-26 candidates, `generate_m14.py`, `m14_selfhost_evidence.json`, and the Python code that ran the M14 wrapper's generations. The OI-25 and OI-26 benchmarks and tests were deleted with them.
- B levels come from `bootstrap_status()` over the native compiler's two executed records. The status blocks no longer show M14 levels. The bootstrap seed is the native ELF `seed/xaxc-linux-x86_64`, which requires no Python. The whole production compiler still has B0-B6.
- `m14_selfhost_compiler.xax` is a frozen corpus store (ledger baseline). The OI-27 Go checker verifies it and re-emits it byte for byte.
- The M11 WebAssembly bootstrap is unchanged.

#### W2 frozen self-hosting stores — 2026-11-04 (ADR-361)

- Every committed self-hosting store is frozen: 25 stores (the general and views drivers and the 23 components they embed) plus the ledger-tracked request store. The file is the source; no Python builder makes it.
- The evolution ledger (`bootstrap/evolution/LEDGER`, v2) starts at the W2 baselines and records each `xaxc edit` application as `<record> <store> <before blob> <after blob>`. `python -m xax_selfhost_evolution apply` runs `edit` and `verify` and appends the lines. No transaction has been recorded since the freeze; `rebase` and the queries are gone.
- About 50,300 of 84,080 lines in `xax_selfhost_*.py` were deleted: every builder and everything only builders reached. Kept: the runners, the Python references, and the edit, semantic and Ed25519 helper generators (pinned to the frozen driver by a test).
- The seed's `edit` on the committed driver store matched the Python reference and its `verify` accepted the result. B levels and the committed evidence are unchanged.

#### S16a the native AI workspace — 2026-10-30 (ADR-360)

- `xaxc edit <store> <input> <output>` is the workspace: an empty file or `F<n>` writes a view (root CID, then the functions, or one function with `N`/`P`/`T` handles); text starting with `R` is a batch of edits in those handles; a rejection record is written as text; an `XAXEDIT1` record is applied as before. No Python runs.
- Batches become the edit engine's records with every old value read from the store, so their stores equal `LocalMutationSession.commit`'s (differential, `NativeWorkspaceTests`).
- The driver's function is at the general backend's 2^18 values per function (261,518 values); the workspace added no command for that reason.
- Seed rotated (seed = C1 = C2). Evidence re-run with `XAX_REQUIRE_NATIVE=1`; B levels unchanged.

#### S15e.6i.3 the libxposed JVM path's last declines — 2026-10-30 (ADR-359)

- Module records are read as `json.loads` reads them (every encoding, value kind and Python rule; floats correctly rounded); branding entries may be stored, deflated, bzip2 or LZMA; layer inputs and records share the 256 MB image buffer (was about 20 MB).
- Fixed: a decline after a layer left status 1, so a stale image was read as the artifact; float manifest attributes in `manifest_with_xax`.
- Seed rotated to `5b85b618…` (32,455,051 bytes); the Python-free selfbuild is a fixed point. Evidence re-run; B levels unchanged.
- Remaining declines on this path: rejections quoting non-ASCII text, nesting past 9000 levels, and two kinds of crafted compressed data (see ADR-359).

#### S15e.6i.2 and S15g libxposed JVM modules; the whole compiler's B levels — 2026-10-30 (ADR-358)

- The seed's capacities were raised first, in a driver the previous seed could still verify (S15e.6i.2a): graph bodies to 4 MiB, the CFG program's input to 8M words. The seed was rotated to `08883af1…`.
- The Android program's libxposed JVM profile builds libxposed JVM modules (S15e.6i.2b). It decodes the module record and the metadata carrier, checks the record's rules and inputs, and runs the JVM program on the entry. It lowers the JAR's classes with the class-translation program, writes the code DEX, the Module and native bridges, the manifest (generated or branding) and the metadata, then the APK. The driver keeps the external inputs' bytes for it.
- Under `XAX_GENERAL_FRONTEND_DIFF=1`, `test_xax_selfhost_android_jvm` and the driver's `test_libxposed_jvm_modules` equal the bootstrap's.
- The driver's function takes 2,109,631 of the new seed's 8M CFG words. The seed was rotated to `1ea22576…` (seed = C1 = C2).
- The full-selfhost corpus now builds every target and artifact `build` makes. `bootstrap_status` derives the whole production compiler's levels from it: B0-B6 are established (S15g).

### Other self-hosting records

#### B1–B4 for the XAX RISC-V backend: a self-compilation fixed point (ADR-145) — 2026-10-03

- A RISC-V views profile (checked heap-view loads and stores, 64-bit pointers, borrowed-view returns elided, `auipc`/`jalr` far jumps) lets the XAX RISC-V backend compile its own store. The XAX backend's image is identical to the bootstrap generator's (1,959,876 bytes).
- That image, run in the RV64 emulator, compiles a corpus exactly as the native backend does. Compiling the backend store with it reproduces it byte for byte (gen3 == gen2, at most 22 billion emulated instructions).

#### Native self-hosting evidence re-executed on Linux x86-64 (2026-10-07, OI-45)

- Host: Linux x86-64, Python 3.13.16. `bench_selfhost_closure.py --write` (22 min) and `bench_selfhost_x86_64.py --write` (3.5 min) were run against the committed stores at `5e0fd93`, both under `XAX_REQUIRE_NATIVE=1`. Every component in both evidence files records `actual_authority: xax` with no fallback.
- The typing store (`xax_op_typing.xax`, SHA-256 `c3395d39…`), stale until ADR-177, now has executed entries again: its gen1 RV64 image equals the bootstrap reference (46 functions, 4,728,348 code bytes, image SHA-256 `0cd34705…`); the verifier's emulated verdict on it equals the native one (95 objects proven); and its x86-64 image matches its bootstrap reference with the native verifier agreeing. No `native_rerun_required` entry is left in either file.
- Native self-hosting tests at that revision with `XAX_REQUIRE_NATIVE=1`: 97 passed (2 opt-in skips). The opt-in fixed-point tests (`XAX_FIXED_POINT=1`) also passed: 7 tests, 31 subtests, 31 minutes, two workers.
- A cold image cache exposed a bootstrap-order bug: `XAX_REQUIRE_NATIVE=1` failed when the XAX backend could not yet lower the hash and decoder images. Those images are now recorded as Python lowering by design (`lowering:<component>` entries in `xax_native.AUTHORITY`). The x86-64 evidence was regenerated from a cold cache: its content is identical apart from timings, and it now records the lowering authority of each image.
- Still open in OI-45: the Linux x86-64 R4 re-runs with raw samples, and the Android second baseline. The matrix is unchanged.

## JVM

### JVM and RISC-V targets; evidence hosts (ADR-112–ADR-114) — 2026-10-03

- JVM (ADR-112): `xax_jvm.py`. EXECUTED: integer differential corpus (widths 8/13/32/47/64), float/conversion grid, `java -jar` run (stdout through `System.out`, exit 7 via `System.exit`), a trap stack trace mapped to its node, package build (`JVM_EXECUTABLE_JAR`/`JVM_LIBRARY_JAR`), and workspace mapping (`test_xax_jvm.py`, 18 tests and 78 subtests). MEASURED: Collatz 1.04× `javac` kernel time, 1.51× class bytes, 1.01× peak RSS (`XAX_BENCHMARKS.md` §15.8). JVM row: R2.
- RISC-V (ADR-113): `xax_riscv64.py`, with liveness-hull linear scan into s1–s11. EXECUTED under Unicorn: the same differential corpus, a register-pressure loop, traps; every word decodes under `llvm-mc` (`test_xax_riscv64.py`, 9 tests and 383 subtests). MEASURED (emulated): Collatz 3.72× `clang -O2` instructions, 3.23× bytes (§15.9). riscv64 row: R1.
- Evidence hosts (ADR-114): the six Windows-only x86-64 tests and both QEMU-only AArch64 tests now execute on Linux. One stale code hash was re-pinned after execution.
- Repairs: OI-25's projection benchmark wrote zip entries in filesystem order (Python 3.11 `zipapp` uses an unsorted `rglob`), so its replay failed on some hosts; it now writes them in declared order. OI-26's replay compared the generating interpreter's version, a host observation. The wheel listed neither `xax_web` nor `xax_android_counter`.
- Regression on this host (Linux x86-64, Python 3.11.15, OpenJDK 21.0.11, clang 18.1.3, unicorn 2.1.0): **903 passed, 19 skipped, 2 failed**. The two failures are environment-bound (the wheel build requires Python ≥ 3.12). Before this pass: 862 passed, 16 failed.

### JVM linear memory and the JVM R3 application (2026-10-04, ADR-156)

- `jvm-classfile-memory-v1`: linear memory as one `byte[]` with `int` pointers, the generated `xax/jvm/Memory` package (allocate, free, read, write), view-return elision, and a 256 MiB entry thread. `tests/test_xax_jvm_memory.py` (widths, floats, traps, profile rejection).
- `jsonmin` runs unchanged on HotSpot (`build_jsonmin("jvm")`) and matches its reference on every test input; JVM row R3 (`practical_application` EXECUTED).
- MEASURED against a `javac` twin on an 8 MiB document: 1.178× process wall time, 1.00× peak RSS, 8.9× class bytes (`jvm_jsonmin_evidence.json`, `XAX_BENCHMARKS.md` §15.16). Superseded by the ADR-157 section below (JVM R4).
- Full suite: **1,106 passed, 5 skipped**.

### JVM R4: code quality and the javac/kotlinc comparison (2026-10-04, ADR-157)

- The JVM backend gained liveness-based slot coloring with coalescing, Top frame slots, folded and rematerialized constants, deferred and `dup`ed stores, `if_icmp`/`if` compare fusion, jump threading, rotate-to-shift forms, and shared bounds-check and byte-access members. `jsonmin`'s class went from 33,330 to 8,539 bytes.
- MEASURED under the JVM runtime rule (`XAX_BENCHMARKS.md` §15.0a, §15.17). On 8 MiB, XAX takes 0.1336 s; the `javac` twin is 1.023× that and the `kotlinc` twin 1.094×. XAX is meets-primary-target with the lowest peak RSS (0.89× javac). Its program class is 2.29× javac's (blocker recorded). Collatz: 0.93× `javac` kernel time, 0.99× class bytes.
- `xax_replacement.py` checks JVM verdicts for `javac` and `kotlinc` arms. JVM row **R4** (`jvm_jsonmin_evidence.json` competitive). Superseded: the ADR-156 section above (1.178×, R3).
- Full suite: **1,108 passed, 5 skipped**. Code size superseded by the ADR-158 section below.

### JVM code size: `jsonmin`'s class below kotlinc's (2026-10-05, ADR-158)

- The JVM backend now evaluates single-use pure values at their reader, as stack expressions. Branches on OR/AND trees of compares short-circuit.
- Values get one name each:
  - one-predecessor block parameters alias their edge arguments;
  - a repeated load is the earlier load;
  - copies and given-back views share locals.
- Dead block parameters, dead pure nodes, and unused call results are dropped.
- Frames exist only at branch targets. The trap label has its own empty frame, and definite assignment decides which locals need a zero store.
- Blocks are laid out in fallthrough chains. Identical return blocks merge, and `x = x + c` is one `iinc`.
- Constant ASCII stores become one `String.getBytes`. Internal methods take one-slot parameters first.
- MEASURED (`XAX_BENCHMARKS.md` §15.18):
  - **`jsonmin` class:** 33,330 bytes (ADR-156) → 8,539 (ADR-157) → **5,575**. That is 0.99× the `kotlinc` twin's classes (5,649) and 1.49× the `javac` twin's class (3,730).
  - **`jsonmin` time and memory:** XAX is still the fastest arm (javac 1.197×, kotlinc 1.251×) with the lowest peak RSS.
  - **Collatz:** class 724 vs 760 bytes, kernel 0.91× `javac`.
- **Not met: 1.05× javac's class.** The remaining gap comes from the unchanged XAX program's shape, the same graph as on Linux. The parser is inlined into large functions, every call returns a packed (pos, out) state that is checked and unpacked, and every byte access goes through an explicit view. The line table maps each of 104 raising sites to its node (javac emits 98 entries for its statements).
- Full suite: **1,111 passed, 5 skipped**.

### JVM general profile (2026-10-05, ADR-159)

- `jvm-classfile-general-v1` adds aggregates and sums (immutable flattened `long[]` values), stack allocations (a per-activation shadow stack in the linear memory), and indirect calls (a function table plus a generated dispatcher per contract). Recursion through stack storage and aggregates is exact.
- EXECUTED against the reference executor (`tests/test_xax_jvm_general.py`), including the wrong-variant and shadow-stack overflow traps. The JVM row stays R4; the remaining operation gaps are atomics, links, and raw loads.
- Full suite: **1,118 passed, 5 skipped**.

### JVM links, raw loads, and atomics (2026-10-05, ADR-160)

- The general profile now has record links (an `int` offset, stored as 8 bytes; null traps), raw loads, and atomics. Atomics are exact as sequential memory operations because exactly one XAX thread runs on the JVM profiles. The JVM now has every operation of the native general profiles.
- EXECUTED (`tests/test_xax_jvm_general.py`): atomics match the reference executor at 32 and 64 bits; a linked list walk sums its keys; a null follow traps. JVM `atomics` field EXECUTED.
- Full suite: **1,121 passed, 5 skipped**.

### JVM callbacks (2026-10-05, ADR-161)

- XAX functions become Java functional-interface objects (`jvm-interface:` code-entry types; the program class implements the interfaces). Two new foreign ABIs, `jvm-invokeinterface` and `jvm-invokestatic-interface`, call interface methods. EXECUTED: a JDK `IntStream` pipeline calls three XAX callbacks (`tests/test_xax_jvm_callbacks.py`). The self-hosted typing store was regenerated.
- Full suite: **1,125 passed, 5 skipped**.

### JVM objects, arrays, string constants, and casts (2026-10-05, ADR-162)

- Seven typed foreign ABIs: `jvm-new`, `jvm-newarray`, `jvm-arrayload`, `jvm-arraystore`, `jvm-arraylength`, `jvm-ldc`, and `jvm-checkcast`. EXECUTED (`tests/test_xax_jvm_objects.py`):
  - an `int[]` sorted by `Arrays.sort`;
  - a `StringBuilder` string;
  - an `Integer[]` sorted by an XAX `Comparator` callback that takes objects;
  - an out-of-bounds load that terminates.
- The JVM row's object-construction blocker is closed.
- Full suite: **1,129 passed, 5 skipped**.

### JVM instance fields and `instanceof` (2026-10-05, ADR-163)

- Three typed foreign ABIs: `jvm-getfield`, `jvm-putfield`, and `jvm-instanceof`. EXECUTED (`tests/test_xax_jvm_objects.py`): a `java.awt.Point` has its fields read and written and is type-tested as `Point2D` (true) and `String` (false).
- `putstatic` is not added: there is no `java.base` field to execute it against.
- Full suite: **1,130 passed, 5 skipped**.

### JVM multi-dimensional arrays and the native-bridge arm (2026-10-05, ADR-164, ADR-165)

- `jvm-multianewarray` (ADR-164). EXECUTED (`tests/test_xax_jvm_objects.py`): `int[a][b]` and a partial `long[b][a][]`.
- Native code plus a generated bridge (ADR-165, `xax_jvm_bridge`). EXECUTED (`tests/test_xax_jvm_bridge.py`): `jsonmin` runs on HotSpot as an x86-64 JNI library behind a generated 352-byte bridge class, and Java code calls a native XAX kernel.
- MEASURED (§15.19), native bridge over direct emission for `jsonmin`:
  - 0.68× start-up and process time;
  - 0.64× peak RSS;
  - 2.86× artifact bytes.
- **OI-35 is closed for the JVM.** The answer is per workload, defaulting to direct emission. CLR is not covered.

### JVM class-file importer; OI-32 closed (2026-10-05, ADR-166)

- `xax_jvm_import` imports typed `jvm-*` declarations from JDK `.jmod`/JAR class files (exported public API only, conservative effects, opt-in callbacks). EXECUTED (`tests/test_xax_jvm_import.py`): a program over imported declarations only runs on HotSpot, and `java_base_api` is reproduced byte for byte.
- MEASURED (`oi32_import_evidence.json`):
  - 14,973 of 15,806 public and protected `java.base` members import, in 1.79 s.
  - Declaration error rate is 0/30 (JVM) and 0/5 (C).
- **OI-32 is closed.** The JVM row's importer blocker is removed.

### JVM static field writes (2026-10-05, ADR-167)

- `jvm-putstatic`. EXECUTED (`tests/test_xax_jvm_objects.py`) against a `javac`-compiled class on the class path, because no JDK module has a public mutable static field. Java code observes the XAX writes and XAX reads Java's.
- The importer now imports static field writes; `tests/test_xax_jvm_import.py` reproduces the hand-built declarations byte for byte.
- The JVM direct-emission gaps listed in OI-35 are all closed.

### JVM R6: `xwc` — 2026-10-10 (ADR-257)

- `xwc`, a GNU `wc`-compatible word counter, is the JVM row's XAX-only application: one hand-written `xax-construct-v1` request (platform `jvm`), an XAX selftest, canonical package and builds, and a second release (UTF-8 words) made by one workspace transaction. Both releases match GNU `wc` on every test input; the JVM row derives R6.
- The JVM backend sizes `max_stack` from the method's own bytecode when the fixed bound is too small (nested 64-bit expression trees); existing JARs are unchanged. Host contract minor 6 (`jvm` construct platform).

## Android

### Android arm64-v8a shared-library target — 2026-10-01

A bounded `android-arm64-v8a-shared-v3` target now reuses the register-resident
AArch64 backend and directly emits ELF64 little-endian `ET_DYN` / `EM_AARCH64`
shared objects. The emitter supports explicit exports, explicit foreign imports,
local PC-relative calls/function addresses, read-only/initialized/zero-filled
static data, a minimal dynamic symbol/string/hash table, Android-compatible RELA
for referenced imports, and 0x4000-aligned load segments.

Deterministic structural/codegen evidence is committed at
`compiler/benchmarks/android_arm64_evidence.json` and reproduced by
`bench_android_arm64.py`. The measured fixtures include simple add, minimal
`native_init`, libxposed table access/function-pointer call, `JNI_OnLoad`, and
one explicit Bionic import. The minimal no-import module has 2 `PT_LOAD`
segments, 1 export, 0 imports, 0 dynamic relocations, 0 `DT_NEEDED`, 0
constructors, and 0 TLS entries. Its `native_init` hot path is two AArch64
instructions (`ADR x0,<callback>; RET`) with no stack frame. A trivial exported
add remains exactly `ADD w0,w0,w1; RET`.

*(2026-10-06, ADR-178: this Gradle fixture has no Java entry, so Vector and other API-102 frameworks do not load it; it remains a packaging/dlopen oracle. See "Vector as the libxposed runtime" below.)* The modern libxposed fixture is at
`compiler/integration/android/libxposed_fixture`; it packages the generated
`.so` from `jniLibs/arm64-v8a` and uses `META-INF/xposed/native_init.list`,
`module.prop`, and `scope.list`. A device/emulator validation script is included.

Android loader execution is **not claimed on this host**: no Android `adb`
device/emulator or Android NDK is installed here. `readelf`/`llvm-objdump`
structural validation is available and used. The NDK C reference sources are
committed only as future benchmark oracles; no C/C++ stage participates in XAX
production code generation.


#### JNI platform package phase 1 — 2026-10-01

Android JNI remains outside the XAX kernel. The generic type system now has an
identity-qualified opaque ABI carrier used for distinct `JavaVM*`, `JNIEnv*`,
JNI table, ID, and reference-class identities. `android-arm64-v8a-shared-v3`
exposes all JNI 1.6 VM invocation slots 3..7 and native interface slots 4..232
as fixed-offset target operations, with exact call signatures represented by
bounded `CallContract` objects. Acquired local/global/weak-global JNI references
carry explicit linear ownership proofs; a verifier test rejects dropping an
owned global reference. No wrapper library, hidden reference cleanup, dynamic
lookup helper, allocation, or runtime dependency was added.

Deterministic evidence is committed at
`compiler/benchmarks/android_jni_platform_evidence.json`. On this host, direct
`JNIEnv->GetVersion` emits 36 bytes / 9 AArch64 instructions and the typed
`NewGlobalRef`→`DeleteGlobalRef` round trip emits 72 bytes / 18 instructions;
both ELF fixtures have zero imports, `DT_NEEDED`, and relocations. This is
structural/codegen evidence only. JNI calls that may raise now thread an explicit
linear exception-state proof from `clean` to `maybe-pending`; ordinary safe JNI
calls cannot consume `maybe-pending`, and the supported explicit `ExceptionClear`
policy restores `clean`. JNI reference/class/member identities may carry an
explicit loader domain, and local/global/weak lifetime transitions preserve it;
loader-mismatched call operands reject. Nullable and non-null reference argument
identities are now distinct in the bounded mixed-pack path. Android arm64 target
operations 11..13 expose a verifier-visible `jobject` -> 64-bit `jvalue.l` ABI
projection; local/global forms thread the linear owner proof and the borrowed
last-use form emits zero instructions. Actual Android JNI execution, conditional
exception refinement (`pending` versus `clean`), runtime null-check/refinement and
explicit null construction, successful thread-attachment state, runtime
loader-relative resolution/caching, and floating-point AAPCS64 JNI calls remain
unvalidated/unimplemented.

#### Direct managed Android artifacts, signing, and SDK import — 2026-10-01

The Android prototype now directly emits deterministic DEX 039 managed classes,
binary `AndroidManifest.xml`, an aligned deterministic APK ZIP container, and an
APK Signature Scheme v2 block without Java/Kotlin source, D8/R8, AAPT2, Gradle,
external linker, or `apksigner` in the production path. The first UI-bearing
Activity is now derived from a content-addressed Android target/platform semantic
carrier (CID `2f5d4c1e16498da946dbfd64c815782b831c28af6311907add0bcc598b2fc7bb`)
rather than only compiler configuration. The carrier declares the Activity and
listener class identities plus initial/click text; it adds no Android operation to
the XAX kernel and has no runtime representation by itself.

The generated `XaxActivity.onCreate(Bundle)` is 28 DEX code units: it calls
`super.onCreate`, constructs one `Button`, sets initial text `XAX`, constructs and
registers the generated listener, installs the button with `setContentView`, calls
one private native `xaxOnCreate` callback, and returns. The primary DEX is 1,236
bytes. The generated `XaxOnClickListener.onClick(View)` is 11 code units: it
narrows the clicked view to `TextView`, loads the constant `Clicked`, calls
`setText`, invokes one private native `xaxOnClick` callback, and returns. It emits
no click-time allocation or reflection machinery; the secondary DEX is 764 bytes.
The combined 17,352-byte XAX AArch64 shared object exports both canonical JNI
symbols and has zero imports, `DT_NEEDED`, or relocations. A click-text-only
semantic edit changes the semantic carrier CID and secondary listener DEX while
leaving the primary Activity DEX byte-identical.

The directly emitted signed fixture APK is 35,413 bytes and contains the 1,132-byte
binary manifest, 1,236-byte `classes.dex`, 764-byte `classes2.dex`, and aligned
17,352-byte `lib/arm64-v8a/libxaxapp.so`. The fixture has `minSdk=28`; ART on
API 21+ natively supports secondary DEX files, so no multidex support runtime is
introduced. Repeated generation/signing is byte-identical; committed evidence is
`compiler/benchmarks/android_managed_bridge_evidence.json` and
`compiler/benchmarks/android_apk_evidence.json`.

Both `ANDROID_UNSIGNED_APK` and `ANDROID_SIGNED_APK` are now ordinary M10
requested artifact kinds. The signed request requires a package-declared/profile-
granted `SIGN` capability whose 32-byte scope is the signer certificate SHA-256.
Only that public identity participates in canonical package/profile/request/snapshot
state; RSA private material is transported solely in the ephemeral `BuildEffect`
value, is absent from the canonical store and provenance, and is never placed in
the build key. Repeated signed builds are byte-identical. The committed signer is
test-only fixture material. The direct verifier confirms certificate/public-key
match, PKCS#1-v1.5 SHA-256 signature, and v2 chunked content digest; tamper tests
cover both signed content and signed-data mutation. Independent Android `apksig`
or package-manager verification has not run because no Android SDK/device/runtime
is installed and binary retrieval is unavailable in this host environment.
Therefore installability and UI execution are **not claimed**.

`xax_android_sdk.py` directly parses Java class files, ordinary JARs, and
AOSP-style API-version XML into canonical content-addressed target carriers.
Archive entry order does not change semantic object CIDs. Imported API
`since`/removal metadata is verifier-checked against `compileSdk` and the exact
reachable runtime API interval; an explicit runtime guard can narrow that interval.
`xax_jni.py` derives typed method/field IDs and exact JNI `Call*MethodA`/field
access plans from JVM descriptors, including explicit `jvalue[]` byte counts and
owned local-reference results for object returns. Homogeneous integer argument
packs cover `Z/B/C/S/I/J`: every 8-byte JNI union slot is fully initialized, and
AArch64 uses exact byte/halfword/word/dword stores. The bounded mixed path supports
`jlong` plus strong JNI references. Reference arguments require exact descriptor
compatibility or imported superclass/interface evidence and may require an exact
defining-loader domain; weak globals and mixed narrow integers still reject.
Float/double JNI plans still hard-reject until exact float carriers and AAPCS64 FP
lowering exist. *(Superseded 2026-10-08 by ADR-202: see "Android platform capability contracts" below.)* Committed deterministic SDK/JNI evidence is
`compiler/benchmarks/android_sdk_import_evidence.json` and
`compiler/benchmarks/android_jni_platform_evidence.json`.

No Android runtime/device evidence has been fabricated. Package installation, ART
DEX verification/class initialization, `System.loadLibrary`, Activity launch,
actual rendering/click delivery, conditional pending-exception refinement, general
mixed-narrow/reference/float JNI argument-pack lowering, explicit null
construction/refinement, runtime loader-relative resolution/caching, and modern
managed libxposed execution remain open. A bounded cached
`View.setVisibility(I)V` hot-path probe emits 84 bytes / 21 AArch64 instructions;
`View.setClickable(Z)V` emits 108 bytes / 27 instructions; and
`View.postDelayed(Runnable,long)` emits 88 bytes / 22 instructions. All have no
helper/import/relocation and are structural codegen evidence, not Android latency
evidence.

#### Android resources, components, and modern libxposed managed-hook structure — 2026-10-01

The generic Android APK builder now accepts an optional content-addressed string-resource carrier and emits deterministic `resources.arsc` only when reachable. Resource-backed UI semantics resolve exact resource IDs into DEX; the bounded resource-backed fixture is 34,742 bytes and keeps `XAX`/`Clicked` literals out of the managed classes. Resource-free APKs remain byte-unchanged and acquire no resource runtime machinery. Android runtime `AssetManager` acceptance remains UNEXECUTED.

Optional semantic component carriers now cover one manifest-declared `BroadcastReceiver`, one concrete unbound `Service`, and one `Application`. The receiver's `onReceive(Context,Intent)` is four DEX code units and performs one direct native callback. The service DEX is 1,052 bytes; `onCreate`/`onDestroy` preserve superclass lifecycle then call XAX, while `onBind(Intent)` is a two-code-unit null return and does not imply Binder support. `Application.onCreate` likewise preserves the superclass call before one XAX callback. Absent component carriers produce no component class/manifest entry.

Current modern libxposed API-102 structural support now covers explicit zero-argument and one-`String` hook installation. Canonical installation identity includes target class/method, Hooker identity, parameter types, `PROTECTIVE` exception mode, `propagate` failure policy, and an explicit lifetime policy. `onPackageReady` resolves through `PackageReadyParam.getClassLoader`; the one-String profile constructs one `Class[1]` only during installation. Both profiles allocate exactly one Hooker at install time. `process` lifetime remains field-free and discards the returned HookHandle. A distinct `retained-manual-unhook` lifetime stores one HookHandle in the generated module and adds an 11-code-unit `xaxUnhook()` method that null-checks, calls `HookHandle.unhook()`, clears the field, and returns. `android_libxposed_unhook_evidence.json` records a 2,016-byte retained module DEX versus 1,896 bytes for the process profile; the Hooker DEX remains byte-identical.

Four deterministic hot-path profiles are now separated by canonical policy: pass-through; zero-argument constant result replacement; one-String argument replacement; and one-String combined argument-then-result replacement. Pass-through and result-only emitted Hookers contain zero hot-path allocations. API-102 argument mutation requires `Chain.proceed(Object[])`, so argument-only and combined profiles explicitly emit one `Object[1]` allocation and one array store per interception; no zero-allocation claim is made. `android_libxposed_combined_evidence.json` records the most complete structural Fixture-E shape: a 34,347-byte module APK, 1,952-byte install DEX with a 51-code-unit `onPackageReady`, and an 852-byte Hooker DEX whose 20-code-unit interceptor reads arg0, allocates/stores one replacement array, calls `proceed(Object[])` exactly once, captures the original result, and returns constant `HookedResult` without any additional object allocation. The paired controlled target is `hookTarget(String):String`, a one-code-unit direct return of its incoming argument. Repeated outputs are byte-identical and the native 17,352-byte ELF remains import/`DT_NEEDED`/relocation free.

Explicit API-102 deoptimization and module-service semantics are now implemented structurally. Deoptimization is a separate canonical carrier with `best-effort` result policy; it must match the companion hook target and adds exactly one `deoptimize(Executable)` invocation between `getDeclaredMethod` and `hook`, reusing the resolved `Method`. `android_libxposed_deopt_evidence.json` records a 1,956-byte module DEX with a 43-code-unit `onPackageReady`; the extra operation emits no allocation and the 5-code-unit Hooker remains deoptimization-free. A separate module-service carrier can reachably expose framework name/version, remote preferences, remote file listing, and remote file open. `android_libxposed_services_evidence.json` records a 1,664-byte module DEX where each selected helper is exactly five code units (`invoke-virtual`, `move-result-object`, `return-object`) with zero emitted allocation; remote failures use explicit `propagate` policy with no hidden cache/retry/exception translation.

Remote-resource capability policy is now explicit rather than delegated to exceptions. A `libxposed-remote-preferences-v1` carrier checks `PROP_CAP_REMOTE` before `getRemotePreferences`, returns null only on capability absence, propagates supported-path framework failures, and exposes a bounded read-only `SharedPreferences` surface: boolean, int, long, float, String, and `contains`. `android_libxposed_remote_preferences_evidence.json` records a deterministic 34,289-byte APK, 2,144-byte managed DEX, one 16-code-unit acquisition gate, and six 5-code-unit typed read helpers, all with zero emitted allocation and no Editor/write surface. A separate `libxposed-remote-files-v1` carrier applies the same capability/failure policy to list/open. `android_libxposed_remote_files_evidence.json` records a deterministic 34,289-byte APK and 1,428-byte managed DEX; each file helper is 16 code units with one capability mask/branch, two direct virtual calls, one null fallback, and zero allocation.

Bounded API-102 hot reload is also implemented structurally. `libxposed-hot-reload-v1` accepts only `single-retained-hook-id-guarded-atomic-replace` with `propagate` framework-failure policy, stable ID `xax.primary`, explicit `skip-replacement` transfer-mismatch policy, `package-ready-class-loader` saved-state policy, and `reject-reload` when package-ready state was never captured. Build closure requires exactly one Java entry, exact min/target API 102, and exactly one `retained-manual-unhook` generated hook. Metadata adds `autoHotReload=true`; initial package-ready installation calls `HookBuilder.setId("xax.primary")` and stores the target/app ClassLoader. The generated 11-code-unit `onHotReloading` rejects a missing loader or saves only that host-owned ClassLoader through `setSavedInstanceState`. The 51-code-unit `onHotReloaded` restores the loader, rejects absent/empty transfer state, verifies `HookHandle.getId()` with `String.equals`, skips mismatched state, then creates one replacement Hooker, calls atomic `HookHandle.replaceHook(...)`, and stores the returned handle; it emits no unhook/install gap, target-member reflection, array allocation, module-defined saved object, or hidden serialization runtime. `android_libxposed_hot_reload_evidence.json` records a deterministic 34,347-byte APK and 2,920-byte managed DEX; the Hooker remains byte-identical to the retained baseline.

*(2026-10-06, ADR-178: the runtime target is now Vector; the harness exists but is UNEXECUTED. See "Vector as the libxposed runtime" below.)* This does **not** establish working managed hooking on Android. Module discovery, framework attachment, package-ready delivery, class-loader resolution, hook installation, interception, argument/result mutation, original invocation, exception-mode behavior, retained-handle behavior, actual unhook/idempotence, ART deoptimization result, remote capability/value behavior, preference/file operations, hot-reload callback delivery, saved target-ClassLoader transfer, stable-ID transfer/mismatch behavior, atomic replacement, ART allocation counts, and process survival remain UNEXECUTED because no compatible Android/libxposed runtime is available on this host. Broader method signatures/boxing, remote-file-descriptor consumption, preference writes/listeners, multi-hook stable-identity reload, package/process/resource/listener/thread migration, and measured runtime latency remain unimplemented or unproven.

### Android without a device (ADR-105, ADR-106) — 2026-10-02

- Host tooling (not in the repository): `qemu-user-static` 8.2.2, NDK r28c, build-tools 34 and 36.1, platform 35, and the official Android 14 arm64 system image. `linker64` and bionic were extracted from it into a qemu root (paths in `bench_android_bionic.py`).
- EXECUTED under Android's `linker64` and bionic, via `qemu-aarch64` (`android_bionic_qemu_evidence.json`, 29/29). That covers the platform-contract probe (file, pthread, socket through 10 bionic imports; first execution ever), libxposed `native_init`, nine JNI fixtures checked slot by slot against recording stubs generated from the NDK `jni.h`, `JNI_OnLoad`/`GetEnv`, a bionic `getpid` import, and both callbacks from the device-validated APK. Every case runs in both ELF containers.
- XAX's 229 native and 5 invoke JNI slot names equal the `jni.h` order exactly.
- STRUCTURAL: all 20 committed APKs pass `apksigner`, `zipalign -c -P 16`, `aapt2`, `dexdump`, D8 re-dex, and `llvm-readelf` (`android_official_tools_evidence.json`). A first run reported 12 false `apksigner` failures; the cause was the benchmark's signed-APK detector, not the APKs (libxposed fixtures carry unsigned `META-INF/xposed/` metadata).
- ADR-105: the packed container (format 5) cuts the Activity library from 17,352 to 1,496 bytes and the APK from 35,413 to 19,557 bytes. The format-4 APK is byte-identical.
- MEASURED against a Java + NDK twin (`XAX_BENCHMARKS.md` §15.7): format 4 is 1.43× the twin's APK; packed is 0.79× the APK and 0.39× the native library. DEX is 1.17× (one DEX per class). With equal 16 KiB alignment, the first comparison (2.83×) was unfair to XAX, because the twin had only 4 KiB alignment.
- ADR-107: C code on Android calls pure XAX functions with no adapter (the address is the function itself). bionic `pthread_create` ran four concurrent XAX start routines (looping `fib`), all joined correctly in both containers. The suite is now 31/31. The worker is lowered by the AArch64 frame path, so code quality is poor.
- ADR-108: ART's own verifier (`dex2oat64 --compiler-filter=verify` plus `oatdump`, from the system image, under qemu) reports all 20 committed APKs and 62 classes `Verified`. That includes every libxposed module, checked against libxposed API 102.0.0 as parent class loader. An ill-typed listener control is `NotReady`. `integration/android/make_android_root.py` rebuilds the environment from SHA-256-pinned archives. A fresh rebuild into a second prefix (77 s, from cached archives) reproduced identical ART class statuses (20/20 plus the control) and the bionic suite (31/31, identical library hashes).
- ADR-109: all 12 libxposed module profiles EXECUTED on ART (`dalvikvm64` from the system image) with a stand-in framework. Each matches its declared behaviour: argument/result/combined replacement, deopt before hook, stable hook ID, unhook through the retained handle, capability-gated remote preferences/files, and service pass-through with `propagate`. ART's nativeloader loads each module's XAX library and JNI dispatches into it. A patched-literal control is observed. Hooks on `Activity` methods use a simulated receiver.
- ADR-110: the AArch64 register path now covers general (v4 and bare-metal general) functions with integer, pointer, and compare values, including loops: `cmp`/`cset` compares, plus value homes for cross-block uses. The differential corpus (48 programs, 288 results under bionic) matches the reference executor, and two mutation checks prove it can fail. v3 bytes are unchanged; the packed probe is 3,016 → 2,760 B and the thread library 1,936 → 1,664 B.
- ADR-111: stateful app `xax.counter` (`benchmarks/android_counter_app.py`). XAX native code owns the count, the file reads and writes, and descriptor closing; DEX only opens the descriptor and shows the number. ART verifies both classes. Under bionic the APK's library restores, increments, and persists across a simulated restart (0,1,2,3 → 3 → 4; 8-byte file; descriptors closed). The DEX emitter gained generic assembled methods, and existing DEX is byte-identical. The official-tools and ART evidence now cover 21 APKs (64 classes, all `Verified`). Device run pending: `integration/android/validate_counter_apk.sh`.
- Regression: 717 tests. The failure set equals the baseline.

### Android counter: verified descriptor ownership, durable writes, Java + NDK twin (2026-10-04, ADR-153)

- `xax_platform.posix_descriptor_api()`: a linear `descriptor` resource consumed only by the owning `close`, plus `fdatasync`. The counter's JNI callbacks take the token with the descriptor, so a leak (`XAX.RESOURCE.DROP`) or double close (`XAX.RESOURCE.DUPLICATE`) is rejected; a click syncs its write before closing. The rebuilt APK passes Google's tools and ART's verifier and runs the same sequence under bionic (`android_counter_evidence.json`).
- `bench_android_counter_twin.py` and `benchmarks/android_counter_twin/`: a same-behavior Java + NDK twin. Sizes MEASURED: APK 0.715×, native library 0.561×, DEX 1.188× (`android_counter_twin_evidence.json`). `--device` measures cold start and PSS; it counts as evidence only on arm64 hardware.
- `validate_counter_apk.sh` polls the UI with a timeout; `android_counter_app.py --device` records the target and whether it is hardware.
- Android row: still R2. The device run of the stateful app is still outstanding. *(Superseded: R3 on an emulator, see the ADR-155 section below.)*
- Full suite: **1,094 passed, 5 skipped** (the same host-bound five).

### Android R3: the counter app on an x86_64 emulator with ARM translation (2026-10-04, ADR-155)

- The committed counter APK passed `validate_counter_apk.sh` on an Android 12L (API 32) `google_apis` x86_64 emulator, its arm64 library run through `libndk_translation`: 0 → 1 → 2 → 3, restore 3 after `force-stop`, 4, state file 4 (`android_counter_evidence.json` `device`, `hardware: false`).
- Android row: `practical_application` EXECUTED, level R3. Correctness evidence only; arm64 hardware is still wanted, and start-up and memory against the twin need it.
- Full suite: **1,096 passed, 5 skipped**.
- The host has no KVM: the run needed `ro.hw_timeout_multiplier=20` (Android 12+), a JDWP connection on `system_server`, and hidden error dialogs (`compiler/integration/android/README.md`). The oracle now reads the state file correctly on non-debuggable builds and can retry a lost tap.

### Android twin harness checked on the emulator (2026-10-04, ADR-153)

- `bench_android_counter_twin.py --device` ran end to end on the API 32 emulator (`XAX_TWIN_RUNS=4`, `XAX_TWIN_WARMUP=1`): both apps installed, launched, and passed the click check, and every launch was tracked. Recorded with `hardware: false`; the timings and PSS there are not evidence. The run found and fixed four harness problems (dumpsys's 10 s limit, untracked launches, install races, lost taps).
- Size comparison recorded in `XAX_BENCHMARKS.md` §15.15.
- Platform contracts: `validate_platform_contracts.sh` (the `XAX_ANDROID_RUNTIME=1` test) passed on the same emulator: the XAX library's own `open/write/read/close`, `pthread_create/join`, and loopback socket calls printed `XAX_PLATFORM_RUNTIME_OK file=1 thread=1 socket=1` under the Android 12L kernel, arm64 code translated (`android_platform_runtime_probe_evidence.json`, `hardware: false`). The Android oracle scripts were not executable in git, so that test could not have passed anywhere before; they are now.
- Test coverage on this host: the default suite gives 1,096 passed and 5 skipped. Of the five, the Android runtime test passes with the emulator (`XAX_ANDROID_RUNTIME=1`) and the two opt-in self-hosting files pass with `XAX_FIXED_POINT=1` (7 tests, about 40 minutes). Only the two Windows-host PE runs cannot run here.

### Android callbacks on the ADR-168 allocator (2026-10-05, ADR-169)

- The general Android profile (v4) uses the function-wide allocator, with `stp`/`ldp` pair saves.
- The counter callbacks are now 96 and 128 bytes, against the NDK twin's 96 and 132 (§15.21). The native library is 0.488× the twin's.
- Every v4 artifact was regenerated by re-execution:
  - bionic under qemu: 31/31;
  - the counter under bionic;
  - the platform probe on the emulator;
  - ART verification and official tools: 21/21 each.

### Android retained-hook identity ownership (2026-10-05, ADR-171)

- A stable API-102 hook ID is now canonical data on `LibxposedHookInstallationDescription`; process-lifetime installations reject IDs, and hot reload rejects a missing or mismatched installation ID instead of injecting one implicitly.
- Existing installations without an ID keep their canonical identity. The hot-reload fixture now explicitly declares `xax.primary`; its APK/DEX bytes stay unchanged, while its semantic package/request/build identities change as required.
- STRUCTURAL evidence was regenerated in `android_libxposed_hot_reload_evidence.json`. Focused standard-library tests pass (16/16); compatible libxposed runtime execution and multiple retained installations remain outstanding.

### Android arm64 hardware R4 (2026-10-05, ADR-172)

- Physical Pixel 8 Pro (Tensor G3, Android 17/API 37) passed the counter oracle natively: 0→1→2→3, restored 3 after process death, then 4. `android_counter_evidence.json` records `hardware: true`, `arm64_native: true`, and the exact APK hash/target.
- The Java + NDK twin comparison completed with 16 measured cold starts per arm after three warmups per pass. XAX median `TotalTime` is 227.0 ms versus 223.5 ms (`1.016×`, primary target met); median PSS is 112,862.0 versus 113,411.5 KiB. APK/native-library size ratios are 0.703/0.471.
- `bench_android_ndk_twin.py` now resolves native Windows SDK/NDK executables; NDK r28c rebuilt the behavioral twin. The Android matrix row advances R3→R4. libxposed runtime remains outstanding; physical file/thread/socket execution followed in ADR-173 below.

### Android platform contracts on arm64 hardware (2026-10-05, ADR-173)

- The XAX-generated `android-arm64-v8a-shared-v4` probe executed on Pixel 8 Pro and printed `XAX_PLATFORM_RUNTIME_OK file=1 thread=1 socket=1`. Its own calls cover open/write/read/close, pthread create/join, and loopback socket connect/send/recv/close.
- `validate_platform_contracts.sh` now supports Windows-host NDK r28c under Git Bash without allowing MSYS to rewrite remote adb paths. `android_platform_runtime_probe_evidence.json` records `hardware: true`, `arm64_native: true`, API 37, and the exact 17,496-byte artifact hash.

### Vector as the libxposed runtime (2026-10-06, ADR-178)

- **Contract**: XAX -> libxposed API-102 module -> Vector -> ART. Generated modules link only `io.github.libxposed.api`; Vector v2.2 (commit `88f8e1fa`) with libxposed-api `39cac084` and libxposed-service `33189408` is pinned in `compiler/integration/android/vector/vector_runtime_pin.json`, together with the API-102 member table from the SHA-256-pinned `api-102.0.0` AAR.
- **Corrected**: a module needs at least one Java entry (Vector ignores native-only APKs and never opens native entries itself); the native fixture now carries the generated `XposedModule` and its APK, ART verify/execute (13/13) and official-tools evidence were regenerated by running the tools. A stable hook ID now requires `minApiVersion=102`.
- **Kept**: every other emitted descriptor, lifecycle override, hook/Chain/HookHandle call, capability constant, hot-reload path and native ABI already matched API 102 as Vector implements it.
- **Layer 1 (STRUCTURAL)**: `xax_vector.check_vector_module_apk` accepts all 13 module fixtures; `tests/test_xax_vector_contract.py` pins exact descriptor sets and rejects native-only, API-102-behind-101, legacy, implementation and bundled-API modules.
- **Layer 4 (Vector runtime)**: `compiler/integration/android/vector/vector_harness.py` - 27 checks over 14 signed profiles (`android_vector_profiles_evidence.json`). **UNEXECUTED**: no rooted arm64 device with Zygisk and Vector v2.2+ on this host; `android_vector_runtime_evidence.json` records the plan.
- Full suite (Linux x86-64, Python 3.13, `/opt/android` built by `make_android_root.py`, pip setuptools): **1184 passed, 36 skipped, 1 failed**; the failure fails identically on the pre-change tree (clean baseline: 1144 passed, 47 skipped, 3 failed; two were wheel builds under Debian's patched setuptools).

### Declarative Android Surface Activity (2026-10-07)

General `android-surface-activity-v1` carrier in `xax_android_components` generates
an Activity with one platform-owned SurfaceView using the existing DEX assembler.
The standard package/build/signing path emits a manifest and DEX only, rejecting
extra executable policies, a nonempty build selector, mismatched Activity names
and minSdk below 28. No handwritten Android code, native runtime, media consumer,
network or timer is introduced. Existing UI lowering remains unchanged.

Windows checks: 166 passed / 10 environment-dependent skipped across Android,
APK, DEX, manifest and build tests, followed by 12/12 focused surface tests after
adding the nonempty-selector rejection case. AutoHead's verified canonical store
produces two identical 3,727-byte development APKs with 924-byte DEX. Google
apksigner, zipalign and aapt2 pass; Windows dexdump 36.0.0 has an anonymous-mmap
tool failure and is not claimed as passing. Physical original Pixel/API 35 runtime
evidence is recorded separately by AutoHead's explicit-device oracle. No Android
Auto projection/media/wireless capability or replacement-level promotion is claimed.

The AutoHead oracle subsequently passed on physical original Pixel (`sailfish`,
API 35, arm64-v8a): install, real SurfaceView compositor layer and three process
recreation cycles. This APK is DEX-only; it does not demonstrate native pipeline
or codec execution. AutoHead retains exact store/APK hashes, raw launch samples,
accessible hierarchy and screenshot in its evidence directory. The initial secure
lock-screen attempts and oracle corrections are not counted as runtime passes.

### Android hardware: Vector runtime and R4 restored (2026-10-07, ADR-197, ADR-198)

- Vector v2.2 on a rooted Pixel 8 Pro (Android 17/API 37) loads and runs the generated libxposed API-102 modules. `android_vector_runtime_evidence.json` has 18 PASS, 0 FAIL and 9 UNEXECUTED (breakpoint/invocation checks). Attaching JDWP aborts Vector-hosted ART on this build, so the harness uses heap dumps.
- The run found and fixed a codegen bug: `onHotReloading` passed `{ClassLoader, HotReloadingParam}` to `setSavedInstanceState` in the wrong order. API-102 hot reload with stable IDs now works on hardware.
- ART verify (21/21) and ART execute (13/13) now run on the device's own ART (`XAX_ART_DEVICE=1`). The official-tools check runs on Windows.
- Android counter R4 (§15.29): XAX 1.007× the fastest of Java + NDK and pure Java twins, with per-pass ratios 1.00/1.053/1.06/1.00. The Android row is R4 again.

### Android general managed classes (2026-10-07, ADR-199)

- `android-managed-class-v1` declares any DEX class whose methods forward to XAX JNI exports: lifecycle overrides, callback interfaces, and value-returning callbacks. The range form adds non-void results, `long` parameters and five or more registers; existing DEX bytes are unchanged.
- The build checks each export's ABI against the Java descriptor. Pixel 8 Pro: ART verifies all classes, the XAX `jboolean` result consumes VOLUME_UP (with a control), and `call_super` lifecycle survives pause/resume (`android_managed_evidence.json`).


### Exact platform carrier maintenance (2026-10-07)

Platform-carrier-replacement-v1 rebuilds package/build ancestors transactionally
under generation, handle/read and exact-CID preconditions. Private Android APK
lowering rejects incompatible carriers before publication. Rollback, durable
save/reopen, multi-carrier changes, provenance rejection and ABA race tests pass.
AutoHead changed its existing manifest versionCode from 1 to 2: five frontier
objects verified, six reused, DEX identical. Two signed builds are identical;
original Pixel API35 installation, actual SurfaceView and three relaunches pass.
This closes a tooling maintenance blocker; it adds no protocol/media/wireless
behavior or replacement-level promotion. Recovery patch and exact roots/hashes
are retained in AutoHead. Upstream ADR-199 managed callback forwarding is reused
as the starting point for subsequent lifecycle work.

### Android platform capability contracts (2026-10-08, ADR-202 to ADR-204)

This follows the AutoHead capability audit of 2026-10-07, whose rows were partial or unsupported. All new work is STRUCTURAL with verified lowering; nothing here ran on a device, and no replacement level changes.

- **JNI floats (ADR-202).** `jfloat`/`jdouble` are exact `f32`/`f64` carriers for calls, fields and managed callbacks. Narrow-integer and float argument packs use a typed-record `jvalue[]`. Touch coordinates, axis values and `MediaCodec.queueInputBuffer(IIIJI)V` now verify and lower.
- **Platform declarations (ADR-203).** Permissions, features, foreground-service types and Service/BroadcastReceiver components for the managed-class APK profile, with build-time platform rules. Manifests without declarations are byte-identical.
- **Capability contracts (ADR-204).** POSIX owned sockets, readiness, deadlines, cancellation, locks and atomic replacement; NDK `ANativeWindow`, `AMediaCodec`/`AMediaFormat` and direction-typed AAudio with linear tokens; an SDK capability table (permissions, Bluetooth, RFCOMM/SDP, network callbacks, Wi-Fi Direct, local-only hotspot, `SSLEngine`, MediaCodec, SurfaceHolder, AudioTrack/AudioRecord, audio focus, touch, keys) that the managed-APK build enforces.

Tests: `compiler/tests/test_xax_jni_float.py`, `compiler/tests/test_xax_android_platform.py`. The per-capability status is in `docs/ANDROID_PLATFORM_CAPABILITIES.md`. Open gaps: OI-47 (path-exact ownership for buffers, NULL windows and JNI-held SDK objects) and device evidence for every new contract.

### Android cold start and AArch64 hardware — 2026-10-10 (ADR-253, ADR-254)

- Android counter cold start (U2.3, §15.34): every arm installed side by side, six fresh-install blocks, 90 cold starts per arm, plus a Kotlin arm. XAX 202.5 ms, Java + NDK 205.0, Java 200.0, Kotlin 202.0: a tie, so the Android row stays R3 (1.0125x the fastest arm).
- Linux AArch64 static images run on hardware: the Pixel 8 Pro's Android kernel runs them through `adb` (`XAX_AARCH64_ADB=1`), and the Linux AArch64 runtime tests pass there (first hardware AArch64 run, OI-44).
- The AArch64 register path now covers borrowed-view returns and recursion groups, and has predicate tables (analysis shared with x86-64 in `xax_ranges`), hoisted loop check bounds, redundant block-parameter removal, copy-partner register preference, jump threading, small-header loop rotation, and leaf inlining on the Linux profiles. `jsonmin` on AArch64: 246 M → 128 M user instructions per run.
- `jsonmin` on the Pixel 8 Pro (§15.35): 0.956x NDK `clang -O2 -static` (Cortex-X3, p < 1e-6; 0.924x on a Cortex-A715 core), ahead of `rustc -O3`; the lowest peak RSS. The Linux AArch64 row derives R4 for this one workload.

- Second AArch64 device (§15.36): on an original Pixel (Snapdragon 821) the same `jsonmin` image is 0.898x NDK `clang -O2 -static`, and the AArch64 runtime tests pass. A OnePlus One is ARMv7-only: no XAX target runs there.

### Android R5 maintenance record — 2026-10-10 (ADR-255)

- One maintenance cycle of the Android counter app: cap the count at 9999 in three semantic transactions (insert compare and extension, retarget the add, delete the old constant); the rebuilt APK passes the device oracle, and the library behaves at the cap on Pixel 8 Pro; no cold-start change (p = 0.14). The Android row records R5 evidence but stays R3 until R4 holds.
- Workspace transactions can insert compares, extensions, truncations, and bitwise nodes, with `bits<N>` result types the store need not hold yet. New Android profile `android-arm64-v8a-shared-v5` (v4 plus the full integer set).

## Windows

### 2026-10-27 — Pinned native Windows seed (ADR-335)

The existing Windows compiler is distributed under `compiler/bootstrap/windows`, tied to source root
`ec66899f...45ebd` at `37a4c95`, with historical bootstrap trust and decline limits disclosed. The unchanged
BLAKE3 host now has `hash_request.xax`; native verify/resolve/build and empty/abc digest vectors pass. Native
semantic edits and small application builds were also exercised. This is a usable trusted native Windows seed,
not whole-compiler migration or a Windows self-build result. Generated milestone and B/R-level blocks are unchanged.

### PE row: first C comparison (ADR-100) — 2026-10-02

- `hosted.c` is now an exact twin of the fixture (exit 1339). MinGW-w64 no-CRT build; `CTwinTests` checks parity under Wine.
- MEASURED-UNDER-WINE: file 2,048 B (XAX) against 2,560 B (C); code 757 B against 416 B (gcc folds `sum_to` and the dispatch table); wall time equal, start-up bound.

### Windows x86-64 R2 (2026-10-05, ADR-170)

- `win64-c` is now a foreign-entry ABI. Pure XAX callbacks use their existing Win64 function entry; no adapter or runtime is emitted.
- `win32_thread_api` adds `CreateThread`, `WaitForSingleObject`, `GetExitCodeThread`, and `CloseHandle`. The handle is a linear resource returned by creation, passed through wait/result queries, and consumed by close.
- EXECUTED on Windows 11: the 1,536-byte thread PE calls an XAX worker returning 37, retrieves that value, closes the handle, and exits 39. The current 2,048-byte hosted PE also executed 20/20 times, writing `XAX\n` and exiting 1339. Evidence: `compiler/benchmarks/windows_pe_hosted_evidence.json`.
- The `windows-x86_64-pe` matrix row advances from R1 to R2. Remaining blockers include file/socket APIs, PE exports, Windows-host performance baselines, and unwind/PDB/TLS.

### Windows construct platform — 2026-10-10 (ADR-252)

`xax-construct-v1` now builds Windows programs: `"platform": "windows-x86_64"` targets `x86_64-windows-pe-v1`, and the build service emits a PE32+ executable. The carrier names kernel32 contracts as `win32.*`; the new `win32_stdio_api()` gives `ReadFile`/`WriteFile` heap-view pointers, so a constructed program can read stdin and write stdout. EXECUTED on Windows 11 x86-64: a constructed stdin echo (1,536-byte PE) returns its input and exits with the byte count. Linux stores are byte-identical. Host contract minor 4. Open: Windows startup reads (command line) and a published Windows process contract.

### Windows PE integer-completion operations — 2026-10-10 (ADR-256)

`x86_64-windows-pe-v1` declares bit and/or, udiv/urem, truncate, and zero-extend (as Linux x86-64), so constructed Windows programs can use them; a program over the runtime stdin length runs on Windows. Host contract minor 5.

### Windows PE32+ DLLs — 2026-10-13 (ADR-259)

`xax-construct-v1` on `windows-x86_64` accepts `package.exports`; the build is then a PE32+ DLL (`ArtifactKind.WINDOWS_DLL`) with a `win64-c` export directory and no DllMain. EXECUTED on Windows 11 x86-64: a constructed DLL loads with `LoadLibrary` and its exports return the expected values (`tests/test_xax_pe_dll.py`). Host contract minor 8. Executable bytes are unchanged.

### Windows imports and COM calls — 2026-10-13 (ADR-260)

`xax-construct-v1` on `windows-x86_64` declares any `win64-c` import (`win32.import`) and any COM method (`win32.com`: a `win64-c` declaration on library `com:<Interface>`, called through vtable slot k of a `b64` interface pointer). EXECUTED on Windows 11 x86-64: an XAX DLL reads the DXGI local-memory budget through `CreateDXGIFactory1` and four interface methods, and the value matches an independent reading (`tests/test_xax_pe_dll.py`). Host contract minor 9.

### Windows DLL forwards and DllMain — 2026-10-13 (ADR-261)

A Windows XAX DLL may forward exports to another module (`package.forwards`) and have a DllMain (`package.dll_main`) whose reachable calls the build limits to a loader-lock-safe kernel32 allowlist. EXECUTED on Windows 11 x86-64: an XAX DllMain's result governs `LoadLibrary`, forwards resolve to kernelbase, and a `version.dll` proxy built from XAX loads from a game-style executable's directory and starts a thread (`tests/test_xax_pe_dll.py`, VRAMBoost `tools/proxy_check.py`). Host contract minor 10.

## Replacement levels and performance

### Replacement levels v3 — 2026-10-08 (ADR-207)

R4 is now performance leadership: XAX's median must be at most 0.9999× the fastest non-XAX median, compared unrounded, with a significant one-sided Mann–Whitney advantage on raw samples (validator `xax-replacement-validator-v3`). R5 is autonomous maintenance; R6 is a proven 100% XAX-developed application (new field `xax_only_application`). Effect: JVM keeps R4 (`jsonmin` 0.835× `javac`, p ≈ 3e-5); `android-arm64` drops from R4 to R3 (1.007273× `clang_ndk_java`). No row has R5 or R6 evidence. Earlier dated statements that Android holds R4 are superseded by this section. Next milestone: U2 in `XAX_IMPLEMENTATION_ROADMAP.md`.

Test state on this host (Python 3.13, x86-64, no QEMU/Wine/JDK/Android tools): 1,305 passed, 74 skipped, and 4 failed for host reasons (wheel build and install without a working setuptools; two AArch64 execution tests without `qemu-aarch64`), with `unicorn` installed.

### Linux x86-64 raw-sample re-run — 2026-10-08 (ADR-208)

Predicate tables on the x86-64 register path; `jsonmin`'s string loop in the C twin's shape. Re-run with 31 raw samples per arm (`XAX_BENCHMARKS.md` §15.30): `filestat` 0.882x and `jsonmin` 0.968x clang -O2 (significant), `chains` 0.984x rustc -O3 (p = 0.29). Linux x86-64 stays R3; `performance` is MEASURED; OI-45 closed. The program change also re-ran the JVM comparison (§15.31): XAX 0.884x javac, JVM keeps R4. Full suite on this host: 1,332 passed, 51 skipped, 2 failed for host reasons (wheel build and install without a working setuptools).

### First R5 maintenance record — 2026-10-08 (ADR-209)

The workspace now edits recursion-group members. One maintenance cycle of the JVM `jsonmin` application (depth limit 512 → 1024) ran through query, one 13-byte agent edit, verified commit, rebuild, contract tests (16/16), a before/after benchmark (no measurable change), and a canonical save: `compiler/benchmarks/r5_jvm_jsonmin_maintenance_evidence.json`. The JVM row derives R5. No row has R6 evidence.

### First XAX-only application — 2026-10-08 (ADR-210)

`xax_construct` builds general programs from one typed request. `xb64` (base64 encoder) was constructed that way, tested by its own XAX `selftest`, built through the canonical build service, deployed, and maintained by one workspace transaction (release 2: 64-column lines); both releases match coreutils `base64`. Evidence: `compiler/benchmarks/r6_xb64_evidence.json`. The Linux row cites it but stays R3 (R4 not met).

### chains leads; jsonmin inside noise — 2026-10-08 (ADR-211)

Next-iteration prefetch and edge sinking: `chains` 0.943x rustc (p = 0.019), `filestat` 0.896x clang. `jsonmin`'s unchanged binary measured 1.029x clang this run (0.968x before), so Linux stays R3 until `jsonmin` has a margin larger than run-to-run variation (§15.32).

### Linux x86-64 reaches R4 — 2026-10-08 (ADR-212)

`filestat` 0.852x and `jsonmin` 0.959x clang, `chains` 0.911x rustc, all significant in one run on one shared host (§15.33); the row derives R4. `jsonmin`'s margin is small (its previous binary measured 0.968x and 1.029x). JVM stays R5 (0.865x javac; R5 record re-recorded).

### Linux x86-64 derives R6 — 2026-10-08 (ADR-213)

A Linux R5 maintenance record (`compiler/benchmarks/r5_linux_jsonmin_maintenance_evidence.json`) joins the R4 run (§15.33) and `xb64` (R6, ADR-210): the validator derives R6 for `linux-x86_64`. Each level rests on one run or one cycle; see the row's blockers.

### C callbacks and SSE-class SysV arguments (ADR-102, OI-40) — 2026-10-02

- A code address's calling convention is now part of its type. `FUNCTION_ADDRESS` returns `ptr<opaque<function>>` (internal) or `ptr<opaque_identity<"code-entry:sysv-x86_64-c">>` (`linux_api().c_callback`). The verifier requires foreign-entry targets to be pure and rejects both convention mismatches. No new operation, object kind, or type form.
- x86-64 emits one 20-byte SysV-to-internal adapter per C-entry function after all functions. `sysv-x86_64-c` imports pass f32/f64 in `xmm0`–`xmm7` and return them in `xmm0`.
- EXECUTED (`compiler/benchmarks/linux_c_interop.py`, `linux_c_interop_evidence.json`): libc `tsearch`/`tfind` with an XAX comparator exits 31 (a constant comparator, as a control, exits 78); libm `ldexp`/`pow`/`sqrtf` exits 68. Artifacts are 1,640 and 1,536 bytes and deterministic. Vectors: `compiler/tests/test_xax_c_interop.py` (12 tests).
- Bug fixed: the Linux register allocator silently dropped SysV C arguments past the sixth. It now defers to the frame path, which rejects (`SYSV-C-SCALAR-CLASS`).
- Open: effectful callbacks such as a `qsort` comparator that reads elements (OI-42); aggregates, stack arguments, and variadics (OI-40).

### Linux argv/env/auxv (ADR-094) — 2026-10-02

- New foreign ABI `linux-x86_64-startup-v1`: `argc`, `arg_length`, `arg_copy`, `envc`, `env_length`, `env_copy`, `auxv_value`, lowered inline in the process entry (`xax_linux.linux_startup_api()`). `run_linux_executable` accepts `arguments` and `env`.
- EXECUTED: an echo-style tool, envc, `AT_PAGESZ`, truncation reporting, and traps (`test_xax_linux_startup.py`). Full suite: 796 passed, plus the 17 pre-existing failures.

### Linux AArch64 executables (ADR-123) — 2026-10-03

- New platform row `linux-aarch64` at R2 (emulator-only): static and explicit-loader ELF64 executables from the shared AAPCS64 lowerer, `linux-aarch64-syscall-v1` thunks, `aapcs64-linux-c` imports, and the unchanged `filestat` graph executed under qemu-aarch64 with glibc and `libz.so.1`. 14,024 bytes vs 67,496 for gcc -O2; 6.6× gcc's emulated time (frame path).
- AArch64 frame path: integer completion operations; liveness-shared value slots on the Linux identities (filestat frame 4,848 → 240 bytes).
- Fixed a miscompile: a duplicate `_cset` made frame-path integer and float compares crash or pick the wrong condition. Regression test executes every compare kind.
- Matrix validator now enforces conformance §22.17 (no performance evidence on emulator-only rows). `requires-python` lowered to 3.11, where the full suite passes.
- Full suite: 809 tests pass, 17 skipped (host-bound), on Python 3.11 with qemu-user, pytest, and unicorn installed.

### First R3 application: `jsonmin` (ADR-126) — 2026-10-03

- Linux x86-64 R2 → R3 and Linux AArch64 R2 → R3 (emulated). `jsonmin` validates and minifies JSON from stdin; it matches its reference contract and Python's parser on generated and mutated inputs. Against C twins it now takes 1.56× gcc -O2 and 1.67× clang -O2 time (from 2.11× before program and compiler changes) with the smallest RSS and binary, so it is not R4.
- The matrix validator now gates R4 on an explicit `competitive` verdict.
- Fixed: narrow-width register binary operations on the Linux x86-64 allocator; extents of pointers that calls give back.
- Full suite: 840 passed, 17 skipped.

### C header import (ADR-127) — 2026-10-03

- `xax_c_import` turns C prototypes (clang JSON AST) into canonical foreign declarations. It is byte-identical to the hand-built `crc32`, libm, and `strlen` declarations, and an XAX program using imported glibc stdio executes. Coverage: 855 of 1,084 functions across zlib.h, string.h, stdio.h, and math.h; the rest are refused with reasons (variadics, by-value types).

### Static linking into bare-metal images (ADR-129) — 2026-10-03

- `xax_elf_link` links freestanding AArch64 ELF objects (exact relocation subset) into board images. XAX calls C through `aapcs64-c` declarations imported from the header, including a C-side allocator under an explicit contract. The aarch64-baremetal row R1 → R2 (emulated). Matrix: `NOT_APPLICABLE` needs a justification and satisfies only `dynamic_linking`.

### Small-set membership selection (ADR-131) — 2026-10-03

- The Linux x86-64 register allocator lowers `x == c1 || x == c2 || …` branches to one `bt`. `jsonmin` went from 1.56× to 1.20× gcc -O2, and from 1.67× to 1.31× clang -O2. Linux stays at R3 (not competitive).

### Multi-language performance rule; x86-64 within 1.05× of the fastest (ADR-147, ADR-148) — 2026-10-03

- Performance requirements were updated: each CPU/native runtime comparison now includes C/C++ and Rust, and XAX must be within 1.05× of the fastest valid implementation. The first run measured XAX at 1.57× (`filestat`), 1.18× (`chains`), and 1.21× (`jsonmin`) the fastest: unmet.
- After ADR-148 (range-proven checks, a lowering view with leaf inlining and layout, call-aware allocation), the interleaved re-run measures 1.017×, 1.000× (XAX fastest), and 1.029×: MEASURED, primary target met on all three. Linux x86-64 row: R4 for that scope. Full suite: 1,059 passed, 4 skipped. Next: S6b.4.

### Linux AArch64 register allocation (2026-10-05, ADR-168)

- `xax_aarch64_regalloc`: function-wide allocation for the Linux AArch64 profiles. Live ranges keep their holes, values are assigned hottest first, and constants are folded or hoisted. It adds compare/branch fusion, branch layout, proven bounds checks, a flag-free membership bit test, and `bic`. The range analysis is shared with x86-64 (`xax_ranges`).
- EXECUTED: a random differential corpus against the reference executor (`tests/test_xax_aarch64_linux_regalloc.py`), plus the existing Linux AArch64 execution tests.
- MEASURED-EMULATED (§15.20): `filestat` under qemu is the fastest of XAX, clang, rustc, and gcc. XAX takes 0.767× gcc `-O2`'s time (was 7.18×), with a 4,688-byte executable.
- Full suite: **1,150 passed, 5 skipped**.

### Shared edit grammar (2026-10-08, ADR-200)

The per-request edit-form help is now optional in the normal protocol. `edit_grammar()` is the complete, request-independent carrier grammar, and `edit_grammar_id()` is its identity. A client sends the grammar once as shared context, and `session.instructions(shared=ID)` then adds nothing per request. A stale ID rejects, and acceptance rules don't change. The protocol is specified in `docs/09_AI_PROTOCOL.md`.

### Linux AArch64 R5 and R6: `jsonmin` maintenance and `xcksum` — 2026-10-10 (ADR-258)

- R5: the `jsonmin` depth-limit cycle (one local mutation) ran on the AArch64 store; the rebuilt static image passes every contract case on a Pixel 8 Pro and runs at 0.994x the original there.
- R6: `xcksum`, a POSIX `cksum`, is the row's XAX-only application: one hand-written `xax-construct-v1` request (new platform `linux-aarch64`), an XAX selftest, canonical package and builds, and a second release (`cksum -H`) made by one workspace transaction. Both releases match toybox `cksum` on every test input on a Pixel 8 Pro and an original Pixel; the row derives R6. Host contract minor 7.

## Other targets

### Browser pages with generated host bindings (ADR-103, U1.4) — 2026-10-02

- Target `wasm32-browser-v1`, platform package `compiler/src/xax_web.py` (`xax-web-v1`: `query_copy`, `set_body_text`; host state ordered by `effect<io>`). `emit_browser_page` generates one deterministic HTML page containing the module plus host functions for the imported bindings only. Imports outside the package reject.
- The wasm backend lowers `bit.and`/`bit.or`/`bit.xor`/`udiv`/`urem`/`int.truncate`/`int.zero_extend`, but only on targets that list them. Existing wasm targets and their evidence are byte-identical.
- EXECUTED in headless Chromium 141 through Playwright (`compiler/benchmarks/browser_fib.py`, `browser_fib_evidence.json`). The XAX program reads the URL query, parses `n`, computes `fib(n)` modulo 2^64, formats it, and renders it into the DOM. Four queries pass with no page errors. Module 1,270 B, page 2,343 B. Vectors: `compiler/tests/test_xax_web.py` (7 tests).
- Event entries (ADR-104, closes OI-43): `code-entry:wasm32-browser-event` addresses lower to exported `entry_<k>`; `body_on_click` and `body_text_copy` bindings. The interactive page (`n fib(n)`, advanced by XAX on each click) passes 4 queries × 2 clicks in Chromium. Module 3,700 B, page 5,843 B.
- Matrix: `browser-web` NONE → R2 (bounded bindings executed, including events). R3 needs a nontrivial application.

### SPIR-V compute kernels on Vulkan (ADR-124) — 2026-10-03

- GPU row NONE → R1. `xax_spirv.py` lowers ordinary XAX functions (the `spirv-compute-v1` entry contract) to SPIR-V 1.3 compute modules; they pass `spirv-val` and run on Mesa llvmpipe with buffers and trap status equal to the reference executor. Concurrency safety is a checked rule (`SPIRV-KERNEL-OWN-ELEMENT`). Collatz: 6.9× glslang's time on llvmpipe, 1.81× module bytes (dispatch-loop lowering).
- `GraphBuilder` blocks gained `trap()`; the reference executor accepts reference-backed heap-space pointer arguments.

### Bare-metal board on QEMU virt (ADR-128) — 2026-10-03

- Board profile 5 and `aarch64-qemu-virt-v1`: a bare-metal XAX program prints over UART MMIO, takes three GICv2 virtual-timer interrupts through a contract-checked XAX handler, and powers off via PSCI (5,420-byte image, exact output). U1.6 is executed (emulated); the row stays R1 because bare metal cannot link foreign objects yet.
- The semihosting AArch64 harness now passes `-net none`: with `qemu-system-aarch64` installed but no EFI ROMs, its default NIC failed to start (3 tests errored in the commit that added the board; fixed in the next commit). Full suite: 853 passed, 17 skipped.

### AArch64 register path: heap views and heap loads/stores (2026-10-04, ADR-154)

- General AArch64 functions with null-checked heap views and full-width heap loads/stores now stay on the register path. A 40-program heap corpus matches its mirror under bionic (160 results); the ADR-110 corpus is unchanged.
- The counter's callbacks shrink from 224/324 to 128/168 bytes (clang twin 96/132); APK 20,393 bytes, 0.706× the Java + NDK twin. No other committed artifact changes.
- Full suite: **1,096 passed, 5 skipped** (the counter APK pin was the only failure before regenerating it).
- Emulator: the API 30 x86_64 image runs arm64 code through ARM translation, but without KVM an arm64 app misses Android 11's fixed 10-second process-attach deadline, so the counter did not launch there (`compiler/integration/android/README.md`). The device run is still outstanding. *(Superseded: it passed on API 32, see the ADR-155 section below.)*

### Emulated JNI float execution (2026-10-08, ADR-205)

The ADR-202 float carriers and typed-record packs now run: the compiled arm64 code executes under Unicorn with a mock `JNIEnv`, and the call receives the exact `jvalue[]` bytes and returns a float in `s0` (`compiler/tests/test_xax_jni_float.py`). This is emulated execution, not device evidence (OI-44).

### Emulated NDK and POSIX contract programs (2026-10-08, ADR-206)

Codec lifecycle, an AAudio output stream (build, configure, open, start, write, stop, close) and an owned nonblocking socket run under Unicorn through their real ELF import slots (`compiler/tests/test_xax_android_platform_emulated.py`, `compiler/benchmarks/android_elf_emulator.py`). AAudio handles are now 64-bit words loaded from stack out-cells. Emulated execution, not device evidence.

## Compiler engineering

### Host integration contracts and component-verification memo — 2026-10-08 (ADR-222 to ADR-225)

Component stores are verified once per store bytes and compiler version (`verify_component_store`, ADR-222). A first `construct` in a fresh process with a populated image cache dropped from 21.9 s to 2.7 s. The construction carrier reaches argv/env/auxv through `linux.startup.*` (ADR-223). `linux-x86_64-process-v1` (ADR-224) and `xax-host-contract-v1` (ADR-225) give integrations a versioned surface. First consumer: XAX-MCP.

### Fast first start: `xax_native.prepare` — 2026-10-09 (ADR-250)

`xax_native.prepare(parallel=True)` readies every component image and verified-store record in child processes (host contract minor 3); cache entries are published by atomic rename; lowering no longer re-verifies a store its loader just verified. First construct of the warm-up carrier, `XAX_REQUIRE_NATIVE=1`, this host:

| | Before (4e16e32) | After P6 (ADR-248) | After P6+P7 (ADR-249) | After P6+P7+P8 (ADR-250) |
|---|---|---|---|---|
| Warm cache, wall (median of 5) | 2.235 s | 1.962 s | 0.528 s | 0.523 s |
| Warm cache, added peak RSS | +764.7 MB | +43.3 MB | +45.0 MB | +44.9 MB |
| Empty cache, sequential | 47.3 / 47.0 s, +1.36 GB | 46.0 / 47.3 s, +694 MB | 45.5 / 45.0 s, +697 MB | 47.4 / 44.5 s, +703 MB |
| Empty cache, `prepare(parallel=True)` + construct | — | — | — | 25.5 / 25.7 s |

The constructed store (root `70cff343…`), every image, and every CID are unchanged except the regenerated BLAKE3 hash store (ADR-249). Prebuilt images are not shipped (ADR-250).

### One-call BLAKE3 up to 16 MiB — 2026-10-09 (ADR-249)

The XAX BLAKE3 hash lends a 16 MiB input view (`xax_blake3_hash.xax` regenerated; its CID is the only one that changes), so every committed store hashes in one native call; the per-block driver reuses its argument buffers. Warm first construct: 1.96 s → 0.53 s, +45 MB peak RSS. Digests are unchanged.

### Lazily zeroed component views — 2026-10-09 (ADR-248)

The XAX-hosted components' views are lazily zeroed anonymous mappings. Warm first construct: 2.24 s and +765 MB peak RSS before, 1.96 s and +43 MB after; no change to any store, CID, or artifact.

### Native XAX compiler leaf — BLAKE3 compression (2026-10-02)

The first performance-critical compiler leaf now executes as ordinary XAX semantics. `compiler/bootstrap/xax_blake3_compress.xax` is the committed canonical implementation; `compiler/src/xax_native_blake3.py` can regenerate the full seven-round BLAKE3 compression function as one verified graph with 28 `bits<32>` inputs and one 16-word tuple result. The graph uses ordinary `add.wrap`, new width-exact `bit.xor` and `rotate.right`, aggregate construction, and the existing x86-64 general target; there is no handwritten BLAKE3 lowering or target intrinsic. The graph CID is `f1744e682b2f99c542100f0e987dced9a87f40dfa4b8f173596fb24b78faa216`, function CID `3d3a391c22e1baf03a0a037e33ce7689df0aaceea0f5e65e1bbdf0677a2bf564`, and the normal x86-64 backend emits 19,744 bytes with 806 semantic machine-code ranges.

`compiler/src/blake3.py` retains its dependency-free Python compressor as the immutable bootstrap/fallback path. After `xax_compiler` is available on a compatible x86-64 host, the first compression lazily loads/verifies/lowers the committed XAX graph; recursive hashing during accelerator initialization is forced through the Python leaf. Subsequent compiler BLAKE3 compression calls use the XAX-generated native leaf. The Linux host boundary uses a 279-byte SysV-to-Win64 argument trampoline only because the repository x86-64 target ABI is Win64; the trampoline contains no hash logic.

Executed evidence is in `compiler/benchmarks/xax_native_blake3_evidence.json`, reproduced by `bench_xax_native_blake3.py`. The native graph matched the Python compressor on the committed vector and full public BLAKE3 digests. On the evidence host (`x86_64` Linux, Python 3.13.5), median 5,000-call leaf timing improved by **5.18x** and two 1 MiB whole-hash iterations improved by **4.77x** after warm-up. These are host measurements, not a cross-platform performance guarantee. The existing official BLAKE3 vector tests remain authoritative for digest compatibility.

### Record links on wasm32 and PE (ADR-098) — 2026-10-02

- wasm32: 8-byte link fields holding zero-extended `i32` addresses; `link_follow` as `i32.eqz`/`unreachable`. PE: operations 73–75 admitted and lowered by the converged allocator.
- EXECUTED: `test_xax_wasm_links.py` (walk exits 42, null traps) and `test_xax_pe_links.py` (exit 42 under Wine 9.0). Full suite: 807 passed, plus the 17 pre-existing failures.

### Links across calls and padding (ADR-099) — 2026-10-02

- Borrowed record views link into themselves (callers may pass only such views). Windowed record loads ignore uninitialized padding.
- EXECUTED: a callee walk (exit 42); a cross-target table cannot be passed; padded wasm32 stack records walk to 42; an unwritten field still rejects.

### Cross-call link targets (ADR-101) — 2026-10-02

- `link_target` (op 76) lets a callee borrow a table and the arena its links point into. Every call site checks the pair. It lowers to no code.
- x86-64 elides returned borrowed views when a function has more than one machine return. Executed: callee walks cross-storage links, exit 42. Three rejection vectors.
- Linux target profiles now list op 76. That changes the `chains` and `filestat` program roots; the executables are byte-identical. Evidence JSONs are updated.

### Lend entries: `qsort_r` with an XAX comparator (ADR-115, OI-42 closed) — 2026-10-03

- `sysv-x86_64-c-lend` entries read a view lent by the C call that receives them. EXECUTED: glibc `qsort_r` sorts a 16-element XAX heap array; exit 117 (`linux_qsort_evidence.json`). Seven rejection vectors (`test_xax_lend_entry.py`, 9 tests).

### Recursion is callable (ADR-125) — 2026-10-03

- Group member functions make `(group, member)` callable; recursion now compiles and runs on the reference executor, wasm32, RISC-V, the JVM, AArch64 bare metal, and Linux x86-64/AArch64 executables (factorial, even/odd, and recursion over a borrowed view). Previously no compiled program could recurse.
- AArch64 now elides borrowed-view returns (ADR-101), so view-passing functions compile there.
- Full suite: 833 passed, 17 skipped.

### Byte-view widening — 2026-10-08 (ADR-231)

A checked load or store on a `bits<8>` view can now move 2, 4, or 8 bytes as one little-endian integer (a `u64` from a `bytes_rw` view is one node instead of eight). Every proof obligation is unchanged. x86-64, AArch64, JVM, and wasm run it; RISC-V rejects it (`RISCV64-CHECKED-BYTE-VIEW-WIDTH`); SPIR-V kernels take word views only. The XAX facts engine decides these accesses itself. Host contract minor 2.

## Upgrade U1 targets

### U1.1 hosted Windows PE32+ executable — 2026-10-02

- Path: verified XAX -> existing x86-64 frame lowering -> `xax_pe.py` PE32+ container -> Windows loader. No CRT, linker, assembler, LLVM, startup stub, or base-relocation table (code is position independent; image is ASLR/NX compatible).
- `call_foreign` lowers to `call [rip+disp32]`; each distinct `(library, symbol)` gets one IAT slot. Foreign ABI ownership is now explicit: verifier accepts `android-aapcs64-c` and `win64-c`; x86-64 rejects non-`win64-c`, AArch64 rejects non-`android-aapcs64-c`; raw load images reject import-bearing images (`XAX.NATIVE.IMPORTS`). `x86_64-windows-load-image-v5` CID unchanged.
- Escaping stack pointers are materialized by one `lea` only at foreign/direct call argument sites; 1/2-byte stack loads/stores now lower (previously rejected). Existing 4/8-byte encodings unchanged.
- Bounded platform package `xax_platform.win32_kernel32_api`: GetStdHandle, WriteFile, GetProcessHeap, HeapAlloc (verified heap-owner allocator contract), HeapFree (deallocator contract), ExitProcess.
- Returning from a PE entry left the process alive (observed hang; loader worker threads), so termination is an explicit `ExitProcess` call; the container adds no exit path (ADR-076).
- EXECUTED at U1.1 (evidence file since regenerated by U1.2a below): 2,048-byte PE (SHA-256 `4c0bffdf87a5042eccb3737f7e0891e6ebb563e41a5fa75c2d7bc15efd6c7c46`), 918 code bytes, six kernel32 imports; fixture writes `XAX\n` from stack storage, allocates/frees 64 heap bytes, runs a looping `sum_to(10)` direct call, exits 57; 20/20 runs on Windows 11 10.0.26200 AMD64 (AMD Family 25 Model 80). Process wall median 19.3 ms (includes CreateProcess/pipe; not a code-quality claim).
- Historical limit at U1.1: R2 was not claimed because callbacks/threads/files/sockets were absent. ADR-170 later adds executed callbacks and thread lifecycle and advances the row to R2. R4, files/sockets, unwind/PDB/TLS, and the other listed gaps remain open.
- Tests: `tests/test_xax_pe.py` 5/5 (execution test runs only on Windows x86-64), `tests/test_replacement_matrix.py` 3/3. Full suite: 577 tests; the 31 failures/errors are identical by name to the pre-change baseline (missing `pytest` modules, stale pinned evidence/code hashes, host-bound cases); 0 new.

### U1.2a heap views on x86-64 and U1.4 WASI — 2026-10-02

- x86-64 frame lowering now lowers `heap_view` (null test + `ud2`), static heap loads/stores with folded offsets, and checked dynamic heap loads/stores (`[base+index+disp32]` after an unsigned bound check + `ud2`). Heap `address_offset`/`pointer_cast` results are materialized so calls/returns/branches see them. Atomics on heap views reject explicitly. `x86_64-windows-pe-v1` adds `heap_view`; its CID changed to `f9385ae2…`.
- Verifier (ADR-079): pointer-free memory-effect call interfaces are pure ordering frontiers; previously any effect-bearing direct call needed a stack contract.
- `win32_kernel32_api` adds `VirtualAlloc` (zero-filled, 4096-aligned allocator contract) and `virtual_free_view`.
- EXECUTED (Windows 11 x86-64): the PE fixture now also calls `squares_sum`, which fills a 16 x b32 heap array with i*i in one loop and sums it in another through checked heap accesses, then frees it. Exit 1298 = 55 + 1 + 1 + 1240 + 1. Evidence: 3,072-byte PE, 1,997 code bytes, 8 kernel32 imports, 20/20 runs (`windows_pe_hosted_evidence.json`, SHA-256 `ab3d7a86…`). Out-of-bounds variant (17 elements) traps with `STATUS_ILLEGAL_INSTRUCTION` (test).
- WASI (ADR-080): `wasm32-wasi-v1` + `wasm32-import` ABI + `xax_platform.wasi_preview1_api`; `run_wasi_isolated` runs modules under Node `node:wasi`. EXECUTED: 451-byte module; host writes argc/argv size into XAX stack storage via `args_sizes_get`; XAX reads them, runs `sum_to(10)`, and calls `proc_exit(97)`; 10/10 runs on Node v26.7.0 (`wasi_command_evidence.json`).
- U1.2b prototype: `x86_64-windows-pe-v1` frame functions get a chunk-exact store→load forwarding peephole (reload deleted, or `mov dst, src`; never at a branch target; labels/branches/calls/semantic ranges shifted). Legacy load-image targets keep pinned bytes. PE fixture code 1,997 → 1,873 bytes (−6.2%); evidence regenerated (3,072-byte PE, SHA-256 `87e1edaa…`), still exit 1298 on 20/20 runs.
- Regression after all U1 changes: 584 tests; the 31 failures/errors are identical by name to the pre-change baseline; 0 new.
- Not done: real register allocation for frame functions (U1.2b); pointer values in memory (OI-37) — blocks `fd_write` iovecs and linked structures; browser bindings.

### U1.2b register path for hosted x86-64 — 2026-10-02

- ADR-083: on `x86_64-windows-pe-v1` the register-resident allocator now also lowers compares, foreign calls (with shadow space), function addresses, heap views, heap pointer arithmetic, static/checked heap loads/stores, and cross-block SSA uses (frame homes). Stack-storage/float/aggregate/indirect-call functions remain on the frame path with the forwarding peephole. Legacy targets unchanged.
- MEASURED (`x86_register_path_evidence.json`): `sum_to(200,000,000)` frame path 433 B / 738.7 ms median vs register path 89 B / 92.1 ms (8.02x), 7 runs.
- EXECUTED: PE fixture code 1,269 bytes (was 2,181), PE 2,560 bytes (SHA-256 `a5e01731…`), exit 1339, 20/20 runs; OOB heap store still traps.

### U1.3 Linux x86-64 executables and the Linux register path — 2026-10-02

- Kernel integer completion (ADR-084): `bit.and` 67, `bit.or` 68, `udiv` 69, `urem` 70, `int.truncate` 71, `int.zero_extend` 72, with verifier rules, reference semantics, and x86-64 lowering. Portable trap reason 2 is `integer-divide-by-zero`. Only the Linux target packages advertise these operations.
- Foreign ABIs: `linux-x86_64-syscall-v1` (ADR-085, register templates in declaration identity) and `sysv-x86_64-c` (ADR-087, INTEGER class only), both added to the single `FOREIGN_ABIS` registry. Typed declarations live in `xax_linux.py` (`read`, `write`, `openat`, `close`, `mmap_anonymous`, `munmap_view`, `exit_group`, and `c_function` for C imports).
- Containers (ADR-086/087): `xax_linux.py` emits static or explicit-loader ELF64 `ET_EXEC` with no container code. Generic ELF packing is in `xax_elf.py`, shared with the Android emitter (Android bytes unchanged). Linux imports use the shared `call_import`/`NativeImage.imports` path.
- Process entry: the entry function is lowered for Linux's aligned, no-return-address start (`compile_native(..., process_entry=True)`); its `ret` lowers to `ud2`, and exit is the program's explicit `exit_group` (ADR-076 rule).
- Frame path (ADR-088): on Linux profiles only, escaping frame pointers are materialized and value pointers use base-register access, alongside main's heap-view lowering. `pointer_extent_from_graph` is shared with AArch64.
- Register path (ADR-089): `xax_x86_64_regalloc.py`, separate from the PE allocator (ADR-083); convergence is OI-38. Differential corpus: `compiler/tests/test_xax_regalloc_differential.py` (120 seeded programs executed natively versus the reference executor).
- Workload: `compiler/benchmarks/linux_filestat.py`. MEASURED (`u1_linux_filestat_evidence.json`, `XAX_BENCHMARKS.md` §15.1): 0.95–1.14× `gcc -O2` and 1.41–1.82× `clang -O2` over seven runs; 3,560-byte artifact; 1,184 KiB peak RSS (loader + libz + libc). R4 is not met.
- Construction tooling: `xax_graph_builder.py` (block/node builder and reachable-closure store writer); it is not a source language.
- Regression on Linux x86-64 (Python 3.11.15, pytest installed): the merged tree has exactly main's 17 environment/evidence failures — host-bound Windows/QEMU cases, the stale stack-memory hash pin, the OI-25/OI-26 replays, and the wheel build — with 781 tests passing.

## Open issues

### OI-37 first slice: `pointer_address` — 2026-10-02

- New memory operation `pointer_address` (id 66, ADR-081): pointer -> `bits<pointer width>`, mandatory exposure waiver, live-storage check, provenance-free result; lowered on x86-64 (`lea`/load) and wasm32 (no-op); reference executor rejects. Added to `x86_64-windows-pe-v1` (CID now `9c6224e5…`; PE bytes unchanged) and `wasm32-wasi-v1`.
- `wasi_preview1_api.fd_write` declared with iovec/nwritten memory effect plus buffer memory effect.
- EXECUTED: WASI fixture now prints `XAX\n` to stdout through `fd_write` and exits 97; 635-byte module; 10/10 runs on Node v26.7.0 (`wasi_command_evidence.json`, SHA-256 `88df1893…`).
- Still open (OI-37): provenance-carrying pointer stores/reloads (linked structures, vtables).

### OI-37 second slice: provenance-free pointer elements — 2026-10-02

- ADR-082: memory elements may be pointer types; only provenance-free pointers (function addresses, external pointers) may be stored; reloads carry no facts. x86-64 checks pointer-element accesses against the 64-bit pointer width. Reference executor rejects pointer elements explicitly.
- EXECUTED (Windows 11 x86-64): PE fixture adds `dispatch()` — a two-entry function-pointer table in stack memory, reloaded by checked loads and called via `call_indirect` (41). Exit 1339; 3,584-byte PE, 2,181 code bytes, SHA-256 `87fd6168…`, 20/20 runs.
- Negative: storing the table's own stack address rejects (`MEMORY-POINTER-STORE-LOCAL-PROVENANCE`).

### OI-37 measurement: arena + index versus pointer links — 2026-10-02

- Workload `compiler/benchmarks/linux_chains.py` (chained hash table, 2^20 nodes, 2^16 buckets) in XAX with arena indices and checked access. Its C twin uses pointer links, and diagnostic C twins use index links with and without checks. Shared tooling: `benchmarks/linux_graph_kit.py` and `benchmarks/linux_harness.py` (filestat ported with a byte-identical artifact).
- MEASURED (`oi37_chains_evidence.json`, two runs): XAX 3.49–3.58× `gcc -O2`, 1,598 B, 16,896 KiB RSS. Attribution: representation 1.44–1.47×, checks 1.34–1.41×, XAX code generation 1.73–1.80×. Decision ADR-090: OI-37 pointer provenance is justified but follows OI-38.
- Tests: `compiler/tests/test_xax_chains.py` (small-table correctness against an independent reference, plus artifact identity).

### OI-38 step 1: Linux allocator (ADR-091) — 2026-10-02

- `xax_x86_64_regalloc.py`: cross-block values used in loops are pinned to `rbx/rbp/r12–r15`; fall-through branch layout with out-of-line edge stubs; shared cold trap stubs; power-of-two `udiv`/`urem` as shift/mask; 16-byte loop-header alignment.
- MEASURED (one run each): `chains` 1.91× `gcc -O2` (was 3.49×), and 1.06× equivalent checked-index C (was 1.80×). `filestat` 0.94× `gcc -O2`, 1.47× `clang -O2`.
- Differential corpus: 120 + 40 programs (the 40 call while values are pinned). Evidence JSONs regenerated.

### OI-37 step: `pointer_rebase` (ADR-092) — 2026-10-02

- Operation 73 in the kernel. Verifier windows, executor and frame-path rejection, Linux allocator lowering (`sub; ror; cmp; ja` to a cold trap). Spec §5.6, conformance §22 item 12.
- `chains` builds `links="pointer"`, and C gains a `-DCHECKED` diagnostic. MEASURED: pointer links 1.64× `gcc -O2` (1.07× checked-pointer C); index links 2.00×. The Linux allocator also keeps a layout-next successor inline when both edges copy.
- Tests: `compiler/tests/test_xax_pointer_rebase.py` (executed traps, verifier rejections), and `test_xax_chains.py` covers both link kinds.

### OI-37 step: `pointer_rebase` on wasm32 (ADR-093) — 2026-10-02

- `wasm32-wasi-v1` lowers operation 73 (`i32.sub; i32.rotr; i32.gt_u; unreachable`). The wasm static layout reserves address 0–15, so 0 is never a storage address.
- EXECUTED: a WASI linked-list walk exits 42, and four corrupted-link vectors trap (`test_xax_wasm_rebase.py`). Full suite: 790 passed, plus the 17 pre-existing failures.

### OI-38: PE on the converged allocator (ADR-095) — 2026-10-02

- `x86_64-windows-pe-v1` uses `xax_x86_64_regalloc.py` first. It adds Win64 calls (including stack arguments), `function_address`, `call_indirect`, and stack storage, with per-profile foreign ABI ownership. It also fixes the constant-return epilogue bug.
- PE fixture: 6/6 functions converged; code 700 B (was 1,269); EXECUTED-UNDER-WINE 9.0 (`windows_pe_wine_evidence.json`; `WineExecutionTests` runs when wine64 is installed).

### OI-37 closed (ADR-096) — 2026-10-02

- Closure evidence: iovecs (ADR-081); pointer-linked traversal on x86-64 (heap) and wasm32 (stack storage, the stated deviation); forged/expired vectors on both targets; verifier cost and edit cost (`oi37_closure_evidence.json`).
- Check-free reloads move to OI-41 (typed mixed storage, deferred).

### OI-41 closed: record links (ADR-097) — 2026-10-02

- Kernel: type `link` (form 11), operations `link_make` (74) and `link_follow` (75), record views over tuple elements, and an optional `heap_view` link-target operand. Verifier rules: 21 (`oi41_links_evidence.json`).
- Allocator (shared by Linux and PE): null-test elision, displacement folding, loop rotation with aligned targets, edge hints, and range-proven rebase elision.
- MEASURED: `chains` record links 1.066× `gcc -O2`. Tests: `test_xax_links.py` (9 rejection vectors, null-only constants, a walk, and a null-follow trap). Full suite: 801+ passed, plus the 17 pre-existing failures.

## Documentation and process

### Supported targets

- x86-64 Windows, raw callable load-image profile revision 2 with native system-scope 32/64-bit atomics and one explicit handler entry, target CID `24e312c773b777ac4dd892b39a9477f1758ff8bf05d7708bfb8282120a9ded56`. Invocation uses an isolated Windows host harness.
- WebAssembly core module, target CID `946143a04b0b1ba8ed7312af6c85f70cbb4f71644fb20f7aea3be8ed06da41ed`. Invocation uses Node/V8 only as a test harness; emitted modules have no imports.
- AArch64 bare-metal raw callable load image, target CID `0af5a0c8db7996951be281cf7ab22a7ee158287c43f195c9518f782f5832e355`. Invocation uses QEMU/semihosting only as a test harness; emitted code contains neither.
- Prototype SIMT packet accelerator, profile 3 / architecture 4, target CID `202e9d0db81107e8380f27ef1f233327c34fe8a1f56431d38814ec4ee6feee04`. It emits a deterministic deployment packet with no declared runtime dependency; `run_accelerator_deployment` is a conformance harness, not an emitted runtime or physical-GPU claim.

- x86-64 Windows hosted PE32+ executable, target `x86_64-windows-pe-v1` (CID `9c6224e5e314c60a1bbfd2dc54b28ccac19b570d5113ba2c70bb7686fbf67d1c`): v5 operations plus `call_foreign`, `heap_view`, and `pointer_address` under the `win64-c` ABI, bound through a loader-filled import table by `xax_pe.emit_pe_executable`. Runs as an ordinary Windows process; no harness.

- x86-64 Linux `x86_64-linux-elf-exec-v1` (static) and `x86_64-linux-elf-dynexec-v1` (explicit `ld.so`, declared `DT_NEEDED` only): direct ELF64 `ET_EXEC`, EXECUTED natively on Linux x86-64. `e_entry` is the XAX entry; the program exits explicitly with `exit_group`.

- JVM `jvm-classfile-v1` (architecture 5, ADR-112): one class file (major 61) in a stored deterministic JAR, EXECUTED on OpenJDK 21 HotSpot with `java -jar`. Foreign members are typed `jvm-invokestatic`/`jvm-invokevirtual`/`jvm-getstatic` declarations; `xax_jvm.java_base_api()` covers `System.out`, `println`, `print(char)`, `flush`, `System.exit`, `Math.sqrt`, `System.nanoTime`, and `Long.bitCount`.

- RISC-V `riscv64-baremetal-raw-v1` (architecture 6, ADR-113): a raw position-independent RV64IM image with the LP64 integer convention, EXECUTED under the Unicorn RV64 emulator (test harness only).

All emitted forms have no mandatory XAX runtime, allocator, libc, assembler, linker, or LLVM dependency. The M13 accelerator package declares an empty runtime-dependency set.

### Standard semantic libraries (ADR-130) — 2026-10-03

- `xax_stdlib`: the `xax.text` and `xax.collections.hashset_u64` package families (canonical `PACKAGE` objects, function-granular, instantiated per extent or capacity, target independent). `uniqcount` uses them and is EXECUTED on Linux x86-64 and AArch64. OI-36 CLOSED.

### Documentation sync (2026-10-04)

- Replacement levels in `README.md`, this file, `XAX_HANDOFF.md`, the roadmap, and the architecture document are now generated from `XAX_REPLACEMENT_MATRIX.json` by `compiler/src/xax_status_docs.py`; `tests/test_status_docs.py` fails while any copy is stale. Stale current-status text was corrected (README: "no platform is above R2", the 1.4–1.8× `clang` figure, and Python 3.12; the architecture snapshot after ADR-129; roadmap U1.8). Superseded benchmark sections (§15.1, §15.12) now point at §15.14.
- Markdown structure: one H1 per document (architecture, specification, bootstrap README), fence languages in `docs/10_TARGET_MODEL.md` and `docs/11_ABI_PLATFORM.md`, and a store table in `compiler/bootstrap/README.md`.
- `compiler/pyproject.toml` gains a `test` extra (`pytest`, `pytest-xdist`, `unicorn`).
- Full suite on Linux x86-64 (Python 3.11.15, the `XAX_HANDOFF.md` environment, Android root from `make_android_root.py`): **1,070 passed, 5 skipped** (two Windows-host PE runs, the physical arm64 device, and the two opt-in `XAX_FIXED_POINT=1` emulation runs).

### Documentation sync: generated Targets table and R0–R6 summary (2026-10-04)

- `README.md` explains the replacement levels R0–R6 and the evidence labels, and its Targets table is now generated from `XAX_REPLACEMENT_MATRIX.json` (a new `<!-- xax-status:targets -->` block in `compiler/src/xax_status_docs.py`). Every matrix row carries a `name` and `summary`; the validator rejects a row without them. Platforms that have not started stay visible at level `NONE` (shown as "—"): Apple, .NET, RTOS/MCU, and a new `bsd-unix` row.
- Roadmap: the U1 progress paragraph and levels block had drifted into M1 and are back under U1; the U1.3 row no longer states the Linux rows' old R2 levels as current.
- README test command fixed (`PYTHONPATH=src:.:..`; `compiler.benchmarks` imports need the repository root) and the complete Ubuntu host environment written out.
- Full suite on Linux x86-64 (Python 3.11.15, that environment): **1,089 passed, 5 skipped** (two Windows-host PE runs, the physical arm64 device, and the two opt-in `XAX_FIXED_POINT=1` runs). A statically linked `busybox` fails the three OI-24 sandbox tests; the dynamic build is required.

### Evidence and canonical-state integrity, EI (2026-10-06, ADR-177)

- An independent audit found claims ahead of evidence. This milestone repairs the causes before S7b; it migrates nothing.
- **Typing store**: `xax_op_typing.xax` was stale. ADR-170 added `win64-c` to `FOREIGN_ENTRY_ABIS`, which the facts builder embeds, without regenerating the store; and decline-site codes were numbered per process, so a second build in one process differed. Both are fixed. Regenerated store: root `4681e6c50bd88ba3d96ab87ddc45ea294a8a9ae3b0658868c8f0b77beb0383ce`, SHA-256 `c3395d39e7f3556910ea1483c59cbc29a8ef3e0a20fee2892b49d4b9f8f99c02`, 2,840,749 bytes. All nine helper stores now regenerate byte-identically twice per process, in either build order, on any host (`tests/test_store_regeneration.py`). Self-hosting evidence entries are bound to store hashes; the typing entries are `native_rerun_required` (OI-45).
- **B status**: derived only by `xax_selfhost.bootstrap_status`. The M14 semantic-image META wrapper holds B2–B4; B5/B6 are withdrawn; no whole-compiler B level. Component fixed points are no longer called B1–B4.
- **Seed**: pinned (46,255 bytes, `4e0c64d6…`); `generate_m14.py` never writes it; `rotate-seed` is the reviewed path; packing is deterministic. Requires Python.
- **Authority**: `xax_native.AUTHORITY` per component; `XAX_REQUIRE_NATIVE=1` forbids silent fallback; W^X mappings; authenticated image cache.
- **Packaging**: the wheel now has all 65 modules and the 13 stores; a clean install verifies a store and reports authority.
- **Matrix**: validator v2. Linux x86-64 R4→R3 and Android arm64 R4→R3; no other level changed.
- **Provenance**: Linux ELF (x86-64, AArch64), PE32+, browser pages, and SPIR-V build through `xax_build.build`.
- Full suite on Windows 11 x86-64, Python 3.12.10: **975 passed, 0 failed, 219 skipped**; every skip names an unavailable host tool (75 Linux x86-64, 34 Java, 20 native leaf, 10 Go, …). Native-host behaviour of the new mechanisms is UNVERIFIED until run on Linux x86-64.

#### Step E closed: ledger 0020, P1 measured, the remaining limits planned — 2026-11-07

- **Ledger 0020 (ADR-384):** the AArch64 program's `_aliases` reads per-parameter argument lists and `_intervals`
  sizes its pool from liveness; BBC's `deep512active` builds on Android ARM64 and BBC's campaign passes 372 of 372.
- **P1 (ADR-385):** measured as a lowering-view pass (about 90% of block parameters removable), mixed on the register
  path (`jsonmin` slower, `uniqcount` faster); not added.
- **Dynamic limits, packed bytes, `cycle` (ADR-386):** the `VCAP` census and the arena budget show that 2^20 values
  need growable per-function tables; nothing declines at today's limits except BBC's hanoi -O0, which needs that and a
  larger graph-body view. No transaction until a program needs one.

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

## Full self-hosting evidence for the ledger 0023 seed — 2026-11-10

Supersedes the self-hosting evidence claim in the 2026-11-08 ledger 0023 section above. The Python-free seed record was
already current; the full self-hosting record still described the previous seed and has now been re-recorded.

- The detached `benchmarks/bench_full_selfhost.py --write` run completed with `rc=0` under `XAX_REQUIRE_NATIVE=1`
  on Linux x86-64 (Ubuntu 26.04.1 in WSL 2, Python 3.14.4). Its authority records show no fallback.
- The pinned seed and all three self-built generations, C1–C3, are byte-identical: SHA-256
  `a35fd59fc9effe08f58f6d1db0d2e951abbd56a065dc0dca729c9bc6f5ec793b`, 31,903,131 bytes each.
- The record covers 198 corpus cases across C0–C3 and an empty-environment run of C1. C1 replayed all 112 ledger
  transactions to their recorded stores and verified them; its structural probe matches the Python reference and
  verifies.
- `xax_selfhost.bootstrap_status` derives B0–B6 as holding for the Linux x86-64 and whole production compiler. The
  generated status blocks now report the current seed size, 31,903,131 bytes.
- Validation: `pytest tests/test_status_docs.py tests/test_full_selfhost_status.py` — **7 passed**.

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
## Native resolved-snapshot edits — 2026-11-13

Ledger 0028 extends native workspace ancestry rebuilding to unsigned resolved
build snapshots. It follows ledger 0027's edge-copy staging fix. Package module
and exact-dependency collections, and snapshot package/signature collections,
are rebuilt in mapped CID order with full ULEB indices. Reference collisions
reject with `WORKSPACE-REBUILD-DISTINCT`; resolver identity and external digest
bytes are preserved. Signed-package changes, recursion-group users and
signature/provenance rewriting remain outside this editing boundary.

The driver and its build request were changed through separate exact-root native
ledger transactions and verified. Linux and Windows seeds were rebuilt to
identical native generations. The Linux seed was rotated through the existing
rotation tool. BBC's matching stores were rebuilt from the production change;
its native Windows executable passed 44 builds and 88 independently checked runs.
Native JVM mutation checks cover constants, operations, operands, insertion and
edge reconnection, with byte-exact reference comparisons and actual JVM output.
Mandatory native verification rejects a type-invalid staged candidate before
publication. Signed-package/trusted-resolution checks passed 2 tests and 25
subtests; repository consistency checks passed 6 tests.

Exact identities and scope are in
`compiler/benchmarks/snapshot_mutation_20261113_evidence.json` and
`compiler/benchmarks/windows_selfhost_20261113_evidence.json`. Broader bootstrap
levels remain derived from the current executed benchmark records, never from
these component fixed points. This increment does not close wider security or
publication gates in downstream hosts.

The final broad run reproduced all 130 ledger transactions, all 198 corpus cases
across three identical generations, and the structural probe's reference bytes.
Its bindings are in `compiler/benchmarks/snapshot_selfhost_20261113_evidence.json`;
the all-nine-operation supplement is
`compiler/benchmarks/snapshot_mutation_operations_20261113_evidence.json`.

## Ledger 0029 (portable host memory ABI `xax-host-v1`), both seeds — 2026-11-14

Built on Linux x86-64 (WSL 2) and Windows 11 (build 26300), on top of `5f4b6d4`. The first step of one production
compiler for both hosts (ADR-400): the driver's main can now allocate and release memory the same way on both.

- **Reference:** `xax-host-v1` (`commit`, `reserve`, `free`) is the last name in the verifier's ABI list; the x86-64
  register path owns it on both targets. Linux lowers it to the syscall declarations' mmap/munmap (`free`'s length is
  the released view type's extent); PE to VirtualAlloc/VirtualFree, importing through the program's kernel32
  declarations. A declaration of another name, contract or operand count is not owned (`NATIVE-FOREIGN-ABI`).
- **Ledger 0029:** native batches on `xax_op_typing.xax` (the ABI check and its expected list), `xax_x86_64_general.xax`
  (new `host_*` and `syscall_or_host` functions; the register path's foreign call), the driver and the request
  (`evolution/native/0029/README.md`).
- **Linux seed:** rotated twice; the seed rebuilds itself byte for byte (`60210e9e…`, 31,941,787 bytes, was
  31,922,107); `write-request` leaves the request unchanged.
- **BBC and the Windows seed:** `bbc.xax` and `bbc_request.xax` rebuilt with `rebuild.sh` from the driver batch; the
  entry batches name the new handles (entry `F547`, handler `F1005`, command-line entry `F1002`). On Windows 11 the
  ledger 0028 seed built generation 1, and generations 1, 2 and 3 are equal (`4308ea90…`, 31,993,856 bytes).
- **Correctness:** `tests/test_xax_host_abi.py`: the host program's Linux image equals the mmap/munmap program's,
  with the reference and with the XAX general program, and runs; its PE image is the same bytes from both and exits
  18 on Windows 11.
- **Records:** `python_free_seed_evidence.json` and `full_selfhost_evidence.json` re-recorded with
  `XAX_REQUIRE_NATIVE=1` (2 h 33 min); the B levels hold.
- **Tests** (Linux x86-64, WSL 2, `XAX_REQUIRE_NATIVE=1`, four workers, `XAX_RAW_TRIALS=80`): the ledger 0027 set plus
  host ABI, verify-exact, S4d.2d and S8 graphs: 230 passed, 102 skipped, 6,775 subtests passed (1 h 27 min).
- **Not done:** ledger 0030 (main calls the host ABI and host functions), the Windows hosting batch on the shared
  request, and the Windows seed built from it.

## Ledger 0030 (main allocates through `xax-host-v1`), Linux seed — 2026-11-14

Built on Linux x86-64 (WSL 2), on top of `affbb53` (ADR-401). This supersedes the "Not done" line of the ledger 0029
section for main's memory calls.

- **Ledger 0030:** one batch each on the driver and the request (`evolution/native/0030/README.md`): main's 22 mmap
  calls call `xax-host-v1` `reserve` (17) or `commit` (5, the kernel's buffers), its 22 munmap calls the `free` of
  the same types; 14 declarations supplied with `define`'s `object` form. No other node changes.
- **Linux seed:** the ledger 0029 seed builds the new request; generations 1 and 2 are byte-identical
  (`4d081904…`, 31,941,787 bytes, the old size: code is unchanged, its placement follows main's new identity). That
  compiler is the seed; `write-request` leaves the request unchanged; `evolve.sh check` passes.
- **Records:** `python_free_seed_evidence.json` and `full_selfhost_evidence.json` re-recorded with
  `XAX_REQUIRE_NATIVE=1` (5 h 39 min together); the B levels hold.
- **Tests** (`XAX_REQUIRE_NATIVE=1`, four workers): store regeneration, host ABI, Python-free seed, status docs,
  bootstrap: 77 passed, 109 skipped, 6 subtests passed.
- **Not run / not done:** BBC's driver and the Windows seed are unchanged (`rebuild.sh` declines a batch naming the
  production entry; BBC's entry already allocates with `VirtualAlloc` in the same split). Still open: main's other host
  calls and kernel32 declarations in the shared store (the Windows hosting batch), and the Windows seed built from it.

## Ledger 0031 (main's file and exit calls are host functions), Linux and Windows seeds — 2026-11-14

Built on Linux x86-64 (WSL 2) and Windows 11, on top of `cf27e01` (ADR-402). This supersedes the "Still open" line of
the ledger 0030 section for main's other host calls and the Windows seed.

- **Ledger 0031:** one batch each on the driver and the request (`evolution/native/0031/README.md`): five host
  functions (`host_open`, `host_read`, `host_write`, `host_close`, `host_exit`) with the Windows adapters'
  signatures; main's 53 `openat`, `read`, `write`, `close` and `exit_group` calls call them. No other node changes.
- **Linux seed:** the ledger 0030 seed builds the new request; generations 1 and 2 are byte-identical (`89ca6b02…`,
  31,942,651 bytes, 864 more for the host functions). That compiler is the seed; `write-request` leaves the request
  unchanged; `evolve.sh check` passes.
- **Windows seed:** built from the shared request with `windows/hosting.batch` and `windows/pe_target.edit`
  (`windows/README.md`), no BBC store: `b9a1ba46…`, 31,993,856 bytes; it rebuilds itself byte for byte on Windows 11
  and the Linux seed cross-builds the same bytes (`benchmarks/windows_selfhost_20261114_evidence.json`).
- **Records:** `python_free_seed_evidence.json` (29 min) and `full_selfhost_evidence.json` (5 h 33 min) re-recorded
  with `XAX_REQUIRE_NATIVE=1`; every component reports `xax` authority with no fallback; the B levels hold. The host
  crashed during the first full-record run; it was re-run from the start on the unchanged stores.
- **Tests** (`XAX_REQUIRE_NATIVE=1`, four workers): store regeneration, host ABI, Python-free seed, status docs,
  bootstrap: 77 passed, 111 skipped, 6 subtests passed (13 min 48 s).
- **Not run / not done:** BBC's driver is not rebuilt (`rebuild.sh` declines batches naming the production entry;
  BBC's entry already calls the same adapters) and BBC's checks were not rerun. `argc` and `arg_copy` stay Linux
  startup reads in main; the hosting batch ports them.

## Ledger 0032 (DEX writer output for large modules), Linux and Windows seeds — 2026-11-15

Built on Linux x86-64 (WSL 2) and Windows 11, on top of `e3e65e0` (ADR-403). PR #53's change, first written as ledger
0030, is replayed as ledger 0032 after main's 0030 and 0031.

- **Ledger 0032:** one batch each on the driver and the request (`evolution/native/0032/README.md`): the DEX writer's
  output capacity constant (`F966`, `N3331`) becomes 16, as in the PR's `xax_dex_writer.xax` and `xax_android.xax`
  transactions (same blobs). No other node changes.
- **Linux seed:** the ledger 0031 seed builds the new request; generations 1 and 2 are byte-identical (`0cd26742…`,
  31,942,651 bytes, the old size). That compiler is the seed; `write-request` leaves the request unchanged;
  `evolve.sh check` passes.
- **Windows seed:** `windows/hosting.batch` remapped to the new request's handles and `windows/pe_target.edit` to the new
  hosted root and module object; the ledger 0031 Windows seed builds `e88877d1…` (31,993,856 bytes) in 7 minutes, which
  rebuilds itself byte for byte on Windows 11, and the Linux seed cross-builds the same bytes (`windows/seed.json`).
- **BBC:** `rebuild.sh` with the 0032 batches on main's BBC stores gives the PR's `bbc.xax` and `bbc_request.xax`.
  `bbc.exe` built from them with the new Windows seed (`d6264e70…`) compiles BBC's 7 test programs at O0 and O1 for
  windows-x86_64 and android-arm64 to the same 28 outputs as main's BBC request built with main's Windows seed; 8
  Windows runs print the same output.
- **Records:** `python_free_seed_evidence.json` (8 min) and `full_selfhost_evidence.json` (3 h 4 min) re-recorded with
  `XAX_REQUIRE_NATIVE=1`; every component reports `xax` authority with no fallback; the B levels hold.
- **Tests:** Linux (`XAX_REQUIRE_NATIVE=1`, five workers): DEX writer (with the large-code case), Android JVM,
  evolution, Python-free seed: 12 passed, 64 subtests passed (2 h 6 min). Windows 11: status docs, Python-free seed,
  evolution, store regeneration: 72 passed, 114 skipped.
- **Not run:** the PPE APK rebuild on the 0032 compiler (its module snapshot cannot be reconstructed exactly); the
  ledger 0029 APK run stands for that path.

## OI-50 closed: cross-block compares through the native compiler — 2026-11-15

On top of `e3e65e0`. No store, ledger or seed changes. ADR-376 (ledger 0013, 2026-11-06) repaired OI-50 in the
production compiler. That decision is unchanged, so this section adds no ADR.

- **Test:** `tests/test_native_branch_fusion.py` gains `SeedBranchFusionTests`, built with `xax_construct` and the
  host's pinned native compiler (`build`): the Windows seed (pinned by `windows/seed.json`) or the Linux seed. A
  compare that drives the branch and is read in both arms and the join, and a branch-only compare. Each runs on taken,
  not-taken and equal inputs and is checked against `xax_compiler.execute`.
- **EXECUTED, Windows 11:** both new tests pass (6 subtests). With `test_store_regeneration`,
  `test_python_free_seed` and `test_status_docs`: 74 passed, 109 skipped (Linux-only checks and native-batch replays),
  6 subtests passed (2 h 0 min, one worker).
- **EXECUTED, Linux x86-64 (WSL 2), test file only:** 3 passed, 1 skipped (AArch64), 8 subtests passed.
- **EXECUTED, pre-fix check (WSL 2):** the same snapshots built by hand with three seeds from git history. The pre-0013
  seed (`74fac54f…`) returns 1 for the taken case, where the reference gives 51. The ledger 0013 seed (`58505b20…`)
  and the current seed (`89ca6b02…`) return 51. All three build byte-identical branch-only executables, so the
  sole-use fusion path is unchanged.
- **Python reference emitter:** `compiler/reference/xax_x86_64_regalloc.py` still fuses without counting later blocks.
  Through `xax_x86_64.compile_native` the reused case returns garbage; branch-only results are right. It is not the
  production path and is not repaired (language rule).
- **Not run:** `BranchFusionTests.test_aarch64` (no AArch64 runner); the full test suite.

## OI-50 test on the ledger 0032 seeds — 2026-11-15

On top of `4112a06`. This adds to the OI-50 section above, whose "current seed" means the ledger 0031 seed
(`89ca6b02…`). PR #53 rotated both seeds after that section's runs.

- **EXECUTED, Windows 11:** `tests/test_native_branch_fusion.py` with `test_status_docs`, Windows seed `e88877d1…`:
  6 passed, 2 skipped, 6 subtests passed.
- **EXECUTED, Linux x86-64 (WSL 2):** the test file, seed `0cd26742…`: 3 passed, 1 skipped (AArch64), 8 subtests
  passed. Built by hand, the ledger 0032 seed's six executables are byte-identical to the ledger 0031 seed's.

## Phase 2 profile: driver `xaxc edit` and `verify` — 2026-11-15

Measurement only (RFC `docs/proposals/build-bootstrap-rotation-rfc.md` phase 2). Host: WSL 2 (kernel
6.18.58.1-microsoft-standard-WSL2, 16 logical CPUs, about 19 GB), clone at `897002e`, pinned Linux seed `0cd26742…`,
strace 6.8. Input: the ledger 0032 driver transaction, `0032-dex-writer-output-cap.batch` (87 bytes) on its `before`
store `7feaf5b6…` (62,593,215 bytes). Log: `/root/work/profile/profile-20261115.log` in WSL.

- **MEASURED, `xaxc edit` (`/usr/bin/time -v`):** wall 39.76 s, user 38.11 s, system 1.64 s, peak RSS 2,259,456 KB.
  The result is the recorded `after` blob `7a5a219b…`, and the strace run wrote the same bytes.
- **MEASURED, `xaxc verify` of that result:** wall 39.54 s, user 38.26 s, system 1.26 s, peak RSS 1,609,600 KB.
- **MEASURED, phases (`strace -f -r -T -e trace=openat,read,write,mmap,munmap`):**
  - `edit`: 22 `mmap` calls in the first 2 ms, 959 `read` calls of up to 64 KiB ending at 0.139 s, then no system
    call for 39.0 s, then 956 `write` calls from 39.113 s to 39.329 s, then 22 `munmap` calls, exiting at 39.48 s.
  - `verify`: its reads end at 0.181 s, then 38.5 s without a system call, then `munmap` and exit at 38.65 s.
  - So file I/O is under 0.4 s of each run. The 38–39 s is in-process work: decoding the 62 MB store, then the
    edit or the checks. System calls cannot separate decoding from that work. *Inference, not measured:* a one-node
    edit and a whole-store `verify` take the same time, which suggests that decoding and indexing the store, not
    the edit itself, dominate both. A profiler with symbols would be needed to confirm this.
- **MEASURED, per-transaction replay times** (the timestamps in `/root/work/replay-baseline.log`, seconds since the
  start, differenced; the 2026-11-15 strict replay of 142 transactions, total 4,481 s, user 4,261.57 s):
  - `xax_compiler_driver_general.xax`: 51 transactions, 2,115 s in total, mean 41.5 s, max 48 s.
  - `seed/xax_compiler_request.xax`: 51, 2,113 s, mean 41.4 s, max 48 s.
  - Driver and request together: 4,228 s, 94% of the replay.
  - The rest: `xax_x86_64_general` 19 transactions, 115 s; `xax_android` 6, 106 s; `xax_aarch64_general` 5, 14 s;
    `xax_op_typing` 3, 10 s; `xax_store_verifier` 2, 6 s; the decoder, writer and DEX writer stores, 1 s or less.
  - The first difference includes building the ledger program.
- **Correction:** the RFC's "6.1 GB" per `edit` is not what this host measures: peak RSS is 2.26 GB for one driver
  `edit` and 2.45 GB for the whole replay. The large figure is close to the address space the compiler reserves at
  start (anonymous `mmap` calls of up to 2 GiB each), not memory it touches.
- **Consequences:** two compiler processes at once use under 5 GB, so the two-process limit holds with room. Each
  `evolve.sh apply` on the driver and the request costs about 4 × 40 s (`edit` and `verify` on each store). A
  request derived from the driver (RFC phase 4) removes the request's `edit` and `verify`, about half of that.
- **Not run:** a symbol-level profile; `verify` on any store but the driver.

## OI-55 closed: narrow signed compares through the Windows seed — 2026-11-15

On `897002e`. `tests/test_x86_64_narrow_signed_compare.py` gets `SeedNarrowCompareTests`. For each width (5, 8, 16, 24,
32, 64), one `xax-construct-v1` program calls `f_<kind>(x, y) = zext(compare(truncate(x), truncate(y)))` for all ten
predicates on all 64 operand pairs. It XORs each result with the reference executor's, and exits with the mismatch count.

- **EXECUTED, Windows 11, pinned Windows seed `e88877d1…`:** the file: 6 passed, 3,846 subtests passed (30 s). The seed
  class alone: 6 widths, 3,840 cases, exit status 0 for each, 28 s.
- **EXECUTED, mutation check:** flipping one expected bit (width 8, case 300) makes the program exit 1 and the test fail.
- **Inspected:** the width-8 PE (22,528 bytes) has one `call` (the exit). The seed inlines the callees and keeps one
  operand of each compare as an immediate. The other operand is in a register or on the stack, and signed predicates
  are sign-corrected at run time (`shl $0x18`, then `cmp` and `setl`), as in the ledger 0024 lowering.
- **Not run:** the class on Linux (it skips there; the Linux half closed with ADR-393's 240 probes).

## OI-57 closed: the reference register lowering folds as the native `basics` does — 2026-11-15

On `897002e`. `compiler/reference/xax_x86_64_regalloc.py` takes both halves of ADR-388 (ledger 0022). First, after
it collects the function's constants, it folds single-result `add.wrap`, `sub.wrap`, `mul.wrap`, `int.truncate` and
`int.zero_extend` of width 8, 16, 32 or 64 over constants, in value order, into constants whose nodes are erased.
Second, the frame saves the register of every hoisted constant. The reference is the oracle, so this keeps it
describing the graph the native backend lowers. It adds no production logic.

- **EXECUTED, WSL 2, Linux seed `0cd26742…`, `XAX_REQUIRE_NATIVE=1`:** `tests/test_xax_selfhost_general_view.py`, 17
  passed, 119 subtests passed. On main it fails in 7 tests: `test_jsonmin`, `test_random_programs` trials 2, 17 and 39,
  `test_register_resident_analyses` and one subtest of `test_executables_assembled_in_xax`, the failures OI-57
  recorded. With the fold alone, the analyses agree and two S12d emissions still differ by 2 bytes: the native frame
  pushes `r15`, which holds a hoisted constant. The register save fixes them.
- **EXECUTED, WSL 2, the 42 other test files that compile through the reference x86-64 lowering**
  (`test_xax_selfhost_compiler_fixed_point.py` excluded), four workers, 30 min 35 s: 413 passed, 27 skipped, 5,076
  subtests passed, 6 failed. The six are three `WasmTests`, two `OI06MemorySurfaceTests` and one subtest of
  `test_xax_selfhost_jvm.py::test_callback_programs`. They fail on main the same way: this WSL has no `node`
  (`XAX.WASM.HOST`, `/root/venv/node/bin/node.exe`) and no JDK `jmods`.
- **EXECUTED, Windows 11:** `test_xax_pe`, `test_x86_64_optimizations`, `test_xax_x86_64_codegen`,
  `test_xax_regalloc_differential`, `test_xax_pe_links`, `test_x86_64_narrow_signed_compare` and
  `test_xax_member_bit_test`: 22 passed, 15 skipped, 3,846 subtests passed.
- **Not run:** `test_xax_selfhost_compiler_fixed_point.py`; the full suite.

## Native request tool at ledger 0032 (RFC step 5, Linux half) — 2026-11-15

On `6b47cea`. `compiler/bootstrap/evolution/request-tool/` holds `xax_request.xax`, an XAX program that writes the
build request store for a driver store and a target object (RFC §6). It is a native batch, `request.batch`, on the
ledger tool's seed, with no generator of its logic. Its BLAKE3 is the S2 component's two functions, copied as views.

- **EXECUTED, WSL 2, pinned Linux seed `0cd26742…`:** `xax_request xax_compiler_driver_general.xax
  x86_64-linux-elf-exec-v1.target out` writes `out` equal to `seed/xax_compiler_request.xax` byte for byte (SHA-256
  `8345f64d…`). The reference `compiler_request` gives the same SHA-256 (EXECUTED on Windows 11).
- **MEASURED:** 3.26 s wall, 2.02 s user, 1.20 s system, 122,624 KB peak RSS. A request-mirror ledger transaction's
  `edit` takes about 41 s and 2.3 GB (phase 2 profile above).
- **EXECUTED:** `tests/test_request_tool.py` with `XAX_REQUIRE_NATIVE=1` in WSL: 3 passed. They check that the store is
  the seed's `edit` of the batch, that the request equals the committed one and the reference, and that a missing
  driver exits 1 and writes nothing.
- **Limits:** the driver must be under 63 MiB (it is 62.6 MB; the tool refuses above that). Metadata records are not
  copied (there are none).
- **Not done:** the Windows hosting generator and its three oracle checks (`hosted_sha256` `ff9dfa42…`,
  `result_sha256` `5bf65de6…`, the build equal to `e88877d1…`). `hosting.batch` and `pe_target.edit` stay. The
  `derived` ledger line (step 6) is not added.

## Windows generator at ledger 0032 (RFC step 5, Windows half) — 2026-11-15

On `d47ba6d`. `compiler/bootstrap/windows/generator/` holds `xax_hosting.xax`, an XAX program, a native batch on the
ledger tool's seed, with no generator of its logic. With `../host_layer.txt` (the fixed Windows layer) and
`pe_target.template`, it replaces the hand-written `hosting.batch` and `pe_target.edit`, which are deleted.
`generate.sh` runs the whole chain.

- **EXECUTED, WSL 2, pinned Linux seed `0cd26742…`, each output compared with the deleted file or the `seed.json`
  record:**
  - `xax_hosting e` on the request and its listing gives `F426`;
  - `xax_hosting b` on main's view gives the hosting batch byte for byte (`afa009b9…`, 6,090,986 bytes);
  - `xaxc edit` of the request with it gives the hosted store `ff9dfa42…`, and `verify` accepts it;
  - `xax_hosting r` gives `pe_target.edit` byte for byte (`d13fb5b9…`);
  - `xaxc edit` of the hosted store with it gives the Windows request `5bf65de6…`, and `verify` accepts it;
  - `resolve` and `build` of that request give `e88877d1…`, 31,993,856 bytes: the pinned Windows seed, cross-built.
- **MEASURED:** `e` 0.27 s and `b` 0.11 s (65–77 MB peak RSS). The chain took 369 s: the two `edit`s, two
  `verify`s and the build.
- **EXECUTED:** `tests/test_windows_generator.py` and `tests/test_request_tool.py` with `XAX_REQUIRE_NATIVE=1` in
  WSL: 5 passed (3 min 52 s). `generate.sh` makes `seed.json`'s `result_sha256` from the committed request.
- **Not run:** the generator on Windows (it is a Linux program), and a native Windows build of the generated request
  (the build above is the Linux seed's cross-build, which `seed.json` already records as equal).

## The compiler request is derived (RFC step 6) — 2026-11-15

On `2595e42`. Two commits:
- the ledger tool reads `derived <store> <final blob> <tool root>` lines (`ledger-tool/derived.batch`);
- `LEDGER` gets `derived seed/xax_compiler_request.xax 3b123e3d… 03284c0d…` (the request tool's root).

`evolve.sh apply` rewrites the request with `request-tool/request.sh` after a driver transaction and refuses a
transaction on the request. `evolve.sh check` requires the committed request to be the driver's derivation. The 52
historical request transactions are unchanged and still replay.

- **EXECUTED, WSL 2, pinned Linux seed `0cd26742…`:**
  - on the committed tree, the new ledger program's `check`, `transactions` (142 lines, byte for byte) and `head`
    equal the old one's;
  - with the derived line, `check` exits 0, `head` of the request exits 1, and a changed request is no longer
    flagged by the program, while a changed driver is;
  - a derived line with a wrong final blob fails;
  - `evolve.sh check` passes on the committed tree;
  - on a copy of `bootstrap/`, `apply` on the request is refused;
  - on that copy, `apply` of a driver record (the input bound 100 → 99) appends its line and rewrites the request,
    which equals the reference `compiler_request` of the new driver, and `check` on the copy passes;
  - `pytest` (`XAX_REQUIRE_NATIVE=1`): `test_store_regeneration` (chains, frozen set, request derivation) and
    `test_xax_selfhost_evolution`'s `apply` test, 4 passed.
- **Not run:** a full `evolve.sh replay` (the transaction list is byte-identical to the one replayed 142 of 142
  earlier today), and the Python reference replays in `test_store_regeneration`.

## Batch C, C-x86: ledgers 0033 and 0034 on `release/0033` — 2026-11-16

Linux x86-64, WSL 2 (Ubuntu-24.04-D), pinned seed `0cd26742…`. PRs [#69](https://github.com/MrxSiN/XAX/pull/69)
and [#71](https://github.com/MrxSiN/XAX/pull/71). Nothing is on `main` yet, and no seed is rotated.

- **Ledger 0033, OI-58 item 1** (`0033-loop-slot-writes*.batch`; F79 of `xax_x86_64_general.xax`, F357 of the
  driver): `loop_slots` rejects a slot class that a cyclic block holding no member writes. The reference
  `_loop_parameter_slots` has the same rule.
  - C1 `64fb4180…` (31,942,747 bytes); C2 `daeeff12…` (31,547,883 bytes); C3 = C2 (EXECUTED, fixed point at the
    second generation; 18:46 for C1 and C2, 9:38 for C3, peak 2.83 GB).
  - `test_xax_selfhost_general_view.py` (`XAX_REQUIRE_NATIVE=1`): 17 passed, 119 subtests, 6:51.
  - `test_xax_regalloc_differential.py`, `test_x86_64_optimizations.py`, `test_xax_chains.py` and
    `test_xax_x86_64_codegen.py`: 19 passed, 1 failed (`test_committed_artifact_identity_reproduces`, the `xax_link`
    artifact is now `6698581b…`). Its output equals the C twin's.
  - `bench_full_selfhost` corpus, seed against C2: 0 status differences and 1 image difference (`lower jsonmin`).
    C2's image equals the new reference's `68035ee8…`, and it equals `reference_jsonmin` on 5 documents.
- **Ledger 0034, OI-56 note** (`0034-pe-stack-probes-{a,b}{,-x86-64}.batch`): `@reserve_tail` emits per-page PE
  probes for frames over 4 KiB at the general backend's three prologue sites.
  - The native general program equals the reference byte for byte on PE frames of 4 to 44 pages (`main`'s stores:
    no probes, not equal).
  - C1 `738a89f5…`, C2 `e64a0291…` (31,549,099 bytes).
  - Corpus differentials against 0033's C1 and C2: 0 differences each.
- **Driver growth:** 62,593,194 → 62,593,377 (0033) → 62,595,841 bytes (0034). The request tool's ceiling is
  66,060,288 (63 MiB). The two transactions change no function that inlines into main (0033 adds 16 nodes to
  `loop_slots`; `@reserve_tail` is called only by the prologue functions); main's `VCAP` margin was not recounted
  (NOT RUN). `@reserve_tail` takes 2 machine parameters and returns 1.
- **Phase 3 corpus size (RFC 13.7 item 5), MEASURED:** `corpus()` makes 198 cases with 235,494,126 bytes of input
  stores. 151,872,664 bytes of them are the committed bootstrap stores (verified), plus 14,917,970 bytes of the same
  stores (inspected), a 65 MiB zero store and 113,168 bytes of committed fixtures. About 411 KB is generated by the
  reference and the test helpers. The external input files of the build cases are not in that count (NOT RUN).
- **NOT RUN:** the Windows measurements (OI-58), a DLL frame over 4 KiB on Windows 11 (OI-56 note), and BBC.

## Release 0033: ledgers 0033 to 0035, both seeds rotated — 2026-11-16

Linux x86-64 (WSL 2), Windows 11 (build 26300) and a Pixel 8 Pro over `adb`. Ships C-x86 (OI-58 item 1, the
OI-56 note) and C-a64 (OI-49). C-jvm and C-cap move to the next release (RFC §13.7 plan change, ADR-406).

- **Strict replay** (EXECUTED): `replayed 151 of 151 LEDGER=0ab63aff67ac19f064f2e3d8bb23a579b1f5c265
  xaxc=0ecdcd6bcc8180d3727881dbea7c2d1042d2a403`, no `FAIL`, 1:15:57, peak 2.45 GB.
- **Linux seed**: the pinned seed (`0cd26742…`) built C1 `1729392e…`, then C2 = C3 = `36e2b756…` (31,549,147 bytes,
  about 212 s and 2.83 GB per generation). `rotate-seed` twice gives the same file; `SEED_SHA256` and `SEED_SIZE`
  follow.
- **Windows seed**: `generate.sh` gave request `67f7cfa4…`; the new Linux seed cross-built `ae43e32f…` (31,602,176
  bytes, 210 s). On Windows 11 (native, no Wine) it rebuilt itself byte for byte (197 s), and that build rebuilt the
  next one identically (195 s). Recorded in `windows/seed.json`.
- **Evidence** (`XAX_REQUIRE_NATIVE=1`): `python_free_seed_evidence.json` (395 s) and `full_selfhost_evidence.json`
  (2:45:55, peak 6.1 GB) re-recorded; B0 to B6 hold.
- **New MEASURED records** for executables the release changed: `oi37_chains_evidence_0033.json` (XAX_BENCHMARKS
  15.39) and `u1_linux_filestat_evidence_0033.json` (15.40: XAX 0.716x the fastest other arm on this host).
- **Full suite** (once, `-n 4`, `XAX_REQUIRE_NATIVE=1`, 1:32:55, peak 8.5 GB): 1,543 passed, 257 skipped, 13 failed,
  526,171 subtests.
  - 8 of the failures fail on `main` too (`75ac6e4`): `test_audit_remediation`'s B1 binding, two OI-16, three Wasm and
    two OI-06 tests. The Wasm ones need Node, which this host lacks.
  - 5 pass on their own or after a fix. Filestat's artifact identity: the new record. The graph decoder's mutation
    count: 10 bodies still parsed, not more than 10, with native equal to the reference on every trial; the trials
    doubled to 3,000 and it passes. The large-image test passes alone (30:51, peak 12.1 GB) and `verify_exact`
    object sites passes alone; under `-n 4` both were short of memory.
- **BBC**: `bbc.xax` and `bbc_request.xax` follow the four driver transactions (`rebuild.sh`); `bbc.exe`
  `54a84a1f…`. `check.py` (Windows outputs native through WSL interop, Android under `qemu-aarch64`): 372 of 372
  compiles, 488 runs, 0 mismatches, 5 error paths. On the Pixel 8 Pro, 14 Android executables matched QEMU's output
  and status.
- **Device** (OI-49): 18 composite-return programs; 0 of 18 right on `main`'s backend, 18 of 18 after ledger 0035.
- **NOT RUN**: the Windows `chains` measurement without its workaround and the lead over every arm (OI-58); a DLL with
  a frame over 4 KiB on Windows (the OI-56 note); the Android-target build of the OI-49 programs.

## Evidence V2: frozen corpus, native runner and evaluator (RFC phase 3) — 2026-11-16

EXECUTED on Linux x86-64 (WSL 2) with the pinned seed `36e2b756…` (`main` `92ae7cd`, [#78](https://github.com/MrxSiN/XAX/pull/78), ADR-407).

| Item | Result |
|---|---|
| Frozen corpus | 199 cases (198 from V1 plus B6's probe); 133 generated inputs, 474,994 bytes; `SNAPSHOTS` gives request `41709ade…` → snapshot `8f530b26…`, the V1 record's reference |
| `xax_evidence sha` | equals `sha256sum` on test inputs, the 31,549,147-byte seed and the 62 MB driver (0.34 s) |
| `xax_evidence plan` | byte-equal to an awk reading of `CORPUS` |
| `sh run.sh <out> quick` | 10 min 50 s; fixed point at generation 1 (C1 = seed); both empty-environment rebuilds equal the seed |
| `xax_evidence levels` on that record | B0–B5 1, B6 0 (replay not run), rotated 1, python 0 |
| `test_evidence_v2` | native levels equal the reference on the V1 record and 15 mutations |

The committed bootstrap records are still V1 (release 0033). B levels in the status docs are unchanged.

## Seed rotation by release: RELEASES, POLICY, rotate.sh (RFC phase 6) — 2026-11-16

EXECUTED on Linux x86-64 (WSL 2) with the pinned seed `36e2b756…` (`main` `552234a`, [#80](https://github.com/MrxSiN/XAX/pull/80), ADR-408).

| Item | Result |
|---|---|
| Interop probe | the Windows seed started from WSL (`wslpath -w` paths) writes the same bytes as from Git Bash and as the Linux seed |
| `rotate.sh build --dry` | both pinned seeds rebuilt byte for byte (9 min 42 s) |
| `rotate.sh confirm` (scratch copy, test candidate = current pins) | Windows through interop: 2 rebuilds identical (9 min 35 s); Linux: 2 rebuilds identical (6 min 17 s) |
| `rotate.sh state` / `gate` on `main` | release 0033 validated, profile released; gate passes |
| `test_rotate_tool` | 4 passed |

## Native reference executor, slice 1 (ADR-405) — 2026-11-16

EXECUTED on Linux x86-64 (WSL 2) with the pinned seed `36e2b756…` (`main` `d4379fa`, [#83](https://github.com/MrxSiN/XAX/pull/83)).

| Item | Result |
|---|---|
| Agreement with `execute` on the x86-64 register-lowering corpus | 160 of 160 programs (`benchmarks/oracle_x86_64_regalloc_evidence.json`) |
| Edge cases | division by zero, explicit trap payload, signed compare, rotate, two results and fuel all agree; float operations and types decline |
| `test_native_oracle` + `test_xax_regalloc_differential` | 6 passed, 327 subtests (WSL) |
| Comparison test moved | `test_xax_regalloc_differential` now checks native code against the native oracle |

## Native oracle: compare areas and recursion groups (ADR-405) — 2026-11-16

EXECUTED in WSL 2 with the pinned seed `36e2b756…` (`main` `c2bdb48`).

| Area moved to the native oracle (Linux) | Agreement |
|---|---|
| x86-64 register lowering | 160 / 160 |
| narrow and signed `int.compare` | 3,840 / 3,840 |
| compare reused after its branch (OI-50) | 6 / 6 |
| recursion groups (slice 2) | 10 / 10 |

## Release 0036: catching JVM ABIs verify (#49 part 1, ADR-406) — 2026-11-16

EXECUTED in WSL 2 on `release/0036` `e53833a` ([#88](https://github.com/MrxSiN/XAX/pull/88)). These are ledger 0036 and 0036 b,
on the op-typing store, the driver and the derived request. The seed is not rotated.

| Check | Result |
|---|---|
| `tests/test_jvm_catch_abis.py` + store regeneration, facts, typing, verify, verify-exact (`XAX_REQUIRE_NATIVE=1`) | 94 passed, 0 failed |
| C1 `verify` of the three catching stores | accepted (the seed rejects them: `FOREIGN-CALL-ABI`) |
| `bench_full_selfhost.corpus()`, seed against C1 (status and outputs) | 0 of 198 differ |
| `evolve.sh check` | every chain ends at its committed store |
| JVM backends on a catching call | both reject with `JVM-FOREIGN-ABI` (lowering: #49 parts 2–7) |

## #49 parts 2+3: the JVM call path mapped (ADR-406) — 2026-11-16

Analysis only, NOT RUN against any test (no store changed). Release 0036 is still at `e53833a` with ledger 0036 and
0036 b, and no catching call lowers yet. Seeds unchanged (Linux `36e2b756…`, Windows `ae43e32f…`); `rotate.sh state`
on the release: validated 0033, candidate none; `evolve.sh check` passes. The JVM program's foreign-call path,
the free words it can use and the planned change set are in `XAX_HANDOFF.md`, same date.

## Release 0036: catching JVM calls lower (#49 parts 2–3, ADR-406) — 2026-11-16

EXECUTED in WSL 2 on `release/0036` `e5de5e5` ([#93](https://github.com/MrxSiN/XAX/pull/93), ledger 0036 c–g on the JVM,
android and driver stores). The seed is not rotated.

| Check | Result |
|---|---|
| `test_jvm_catch_run` (built by the XAX JVM program, run on the Android Studio JBR) | 8 of 8 programs right |
| Store regeneration, JVM selfhost byte equality, catch ABIs, android JVM, general build | 110 passed, 137 skipped, 1 known failure (no JDK jmods in WSL) |
| C1 `verify` of the three stores | accepted |
| `bench_full_selfhost.corpus()`, seed against C1 | 0 of 198 differ |
| DEX lowering of a catching call | NOT RUN: still rejected (`DEX-EXCEPTION-TABLE`, part 6) |

## Release 0036: catching JVM calls on the JVM and Android, seeds rotated — 2026-11-18

`main` `9720d90`. This is the first release made with `rotate.sh` and validated by V2 evidence (ADR-408).

| Check | Result |
|---|---|
| Shipped | ledger 0036 to 0036 dex-catch c: the three catching JVM ABIs, verified (#88), lowered by the JVM program (#93) and to DEX (#97) |
| `rotate.sh build 0036` | Linux `92375288d8e5c0f323145d7ff0ddfbc5ce725bb3aa711cb6a601a46e5122ea3c` (31,614,043 bytes), fixed point at generation 2 from the pinned seed; Windows `8f0d23e1b749a10969b7cdd1db4d4a57705c4aa9a15cc04906ad497963409f9f` (31,667,200 bytes) from request `15cd8772…` |
| `rotate.sh confirm`, both targets | EXECUTED: each seed rebuilds itself twice. Windows ran as a Windows process through WSL interop (`bootstrap/evidence/confirm/0036-*.txt`) |
| V2 `evidence/run.sh` (full, 95 min) | EXECUTED: generation 1 is the seed's fixed point; 198 cases and the 10-case repeat in C0; replay 179 of 179 |
| `rotate.sh validate` | B0–B6 hold, rotated 1, python 0: `validated 0036 evidence=88ae1a59…` (`bootstrap/evidence/records/0036.record`). Needs the `SNAPSHOTS` line `226bf2ca… 4c09bd49…` (the reference resolver's snapshot, equal to the native one) |
| V1 records | `bench_full_selfhost` (10,738 s) and `bench_python_free_seed` (409 s). Derived: B0–B6 hold; the seed requires no Python |
| BBC | `bbc.xax` and `bbc_request.xax` through the ten driver transactions; `bbc.exe` `0a72abc9…`. `check.py`: 372 of 372 compiles, 488 runs, 0 mismatches, 5 of 5 error paths |
| Pixel 8 Pro | 14 of 14 BBC Android executables equal to QEMU. The 8 catching programs run on ART (`dalvikvm64`) with the expected lines, throwable class and exit status |
| DEX lowering (#97) | 8 of 8 lower and write, and `dexdump` accepts each with one `<any>` handler. DEX equality tests: 5 passed, 76 subtests. C1 verifies the five changed stores. Corpus differential: 0 of 197 differ |
| Full suite (`-n 4`, WSL 2) | 1,566 passed, 12 failed. 9 are the known baseline (audit B1 binding, 2 OI-16, 3 Wasm, 2 OI-06, `test_callback_programs`). 1 is the stale `xax_selfhost.py` inventory entry, which also fails on `main`. 2 were killed for memory and pass alone: `test_xax_selfhost_stores` (283 s) and `test_native_large_image` (31:46, peak 13.1 GB) |
| NOT RUN | #48 (needs a `system_server` hook on the owner's device); C-cap (OI-54, OI-52 R2); the ADR-408 pin retirement (next PR on `main`) |

## ADR-410 pin retirement; release 0037 in progress (OI-61, #55) — 2026-11-18

| Label | Result |
|---|---|
| EXECUTED | ADR-410 (#103, `main`): the targeted tests (status docs, rotate tool, Python-free seed, evidence V2, the authority inventory, audit remediation, Windows generator, branch fusion, full-selfhost status): 35 passed; 1 failed, the known `test_every_b1_entry_is_bound_to_the_committed_store`. The inventory's `xax_selfhost.py` failure is fixed |
| EXECUTED | OI-61 (#104, `release/0037`, ledger 0037 `jvm-throwable`): the catch tests pass (the new rejection test fails 6 of 6 on the old stores); store regeneration and the JVM/Android/DEX selfhost tests: 84 passed, 1 failed (`test_callback_programs`); C1 `e61543f9…` verifies the three stores; seed against C1 on the corpus: 0 of 198 differ |
| EXECUTED | #55 (#105, `release/0037`): `bbc.exe` `e1fb321b…` on Windows 11: ThreadsHideAds' six programs pass `check`, `emit-bfx -O0`/`-O1` and `info`; 524,289 commands exits 2; `check.py`: 372 of 372 compiles, 488 runs, 0 mismatches, 5 of 5 error paths |
| NOT RUN | release 0037's build, confirm, V2 evidence and rotation; BBC's fixture move (waits for release 0037 on `main`); #48; C-cap; native oracle slice 3 |

## Profile of the driver `edit`, `verify`, `resolve` and `build` (#332) — 2026-12-11

Measurement only; no code changed. This answers #332's six questions and updates
[Phase 2 profile](#phase-2-profile-driver-xaxc-edit-and-verify--2026-11-15).

**Setup**

- Host: WSL 2 (kernel 6.18.58.1-microsoft-standard-WSL2, 16 logical CPUs, 29 GB).
- Compiler: the release 0055 candidate after #359, `xaxc3`, 21,869,876 bytes (sha256 `f9b866f8…`). `build-report` of its
  own snapshot rebuilds it byte for byte. This is not a pinned release: 0054's seed has no build report, so its
  functions cannot be named.
- Store: `xax_compiler_driver_general.xax` at `e0950d2`, 65,446,878 bytes (sha256 `6403dc37…`).
- Edit input: a one-node batch (one constant changed in `F630`, 2,024 bytes).
- `resolve` reads the compiler request; `build` turns the 65,893,449-byte snapshot into the compiler.
  `selfbuild.sh` is `resolve` then `build`, so it was not profiled as a whole.
- Sampler: a scratch ptrace sampler (outside the repository). Every 10 ms it stops the process and reads RIP, and every
  second it reads `VmRSS`/`VmHWM`, `/proc/<pid>/smaps` and `/proc/<pid>/pagemap`.
- Attribution: from the image's ELF load segment and the build report's function rows (offset, size), with CIDs
  matched to `F<n>` by the driver's function list. No sample fell outside a function.

**MEASURED, unsampled runs, three each** (wall s, user s, peak RSS KB):

| Command | Wall | User | Peak RSS |
|---|---|---|---|
| `edit` | 21.26, 21.18, 21.20 | 18.10, 18.07, 18.03 | 2,326,576 |
| `verify` | 19.00, 18.98, 18.92 | 16.47, 16.35, 16.41 | 1,650,816 |
| `resolve` | 20.55, 20.83, 20.57 | 17.78, 17.93, 17.78 | 1,786,752 |
| `build` | 104.38, 103.78, 103.66 | 93.17, 92.63, 92.51 | 2,919,680 |

`edit` and `verify` take about half the 2026-11-15 times (39.76 s and 39.54 s) on a larger store. Peak RSS is about the
same.

**MEASURED, instrumentation overhead** (sampled run against the unsampled mean): `edit` +2.7% (21.82 s), `verify` +2.1%,
`resolve` +1.4%, `build` +2.6% (106.61 s). Peak RSS is unchanged.

**MEASURED, CPU by function** (10 ms samples: `edit` 1,963, `verify` 1,746, `resolve` 1,886, `build` 9,588):

| Function | Code bytes | `edit` | `verify` | `resolve` | `build` | Marker operations (inferred role) |
|---|---|---|---|---|---|---|
| `F431` | 83,250 | 21.9% | 25.0% | 21.9% | 4.6% | 171 compares with 128 (decoding) |
| `F725` | 31,265 | 12.3% | 15.5% | 15.0% | 2.6% | 474 loads, 191 stores |
| `F759` | 172,468 | 9.6% | 11.1% | 11.7% | 2.0% | 1,586 compares with 128; calls `F431` (decoding) |
| `F1015` | 7,088 | 8.5% | 9.2% | 6.4% | 1.4% | |
| `F761` | 976 | 6.6% | 6.7% | 6.3% | 1.4% | 18 stores, no frame |
| `F273` | 19,744 | 7.1% | 3.7% | 8.3% | 0.7% | 224 rotates and the BLAKE3 IV (BLAKE3 compression) |
| `F845`, `F486` | 24,678 each | 5.0% | 2.7% | 4.4% | 0.7% | each calls `F273` three times (BLAKE3 chunks) |
| `F70` | 93,286 | 4.3% | 5.3% | 4.6% | 0.9% | |
| `F287` | 1,747 | — | — | — | 25.8% | loop over the words at 28 × 2^20 + 48…60 |
| `F573` | 2,339 | — | — | — | 20.2% | same region |
| `F685` | 7,227 | — | — | — | 9.4% | same region |

- **`edit`, `verify` and `resolve` have the same profile.** Decoding and indexing (`F431`, `F759` and the functions
  they reach) take about 60–65%. BLAKE3 takes 9–13%.
- **The edit itself is not visible.** A one-node `edit` costs what a whole-store `verify` costs, which confirms the
  2026-11-15 inference.
- **`build` is dominated by three small functions.** `F287`, `F573` and `F685` take 55% of `build`. They work on the
  region at 28 × 2^20. Which generator pass owns them is *not measured*.

**Not measured by phase.** Only per-function attribution is measured. Splitting the time into the phases #332 lists
(decode, CID checks, index, verification, ranges, lowering, emission) would need named functions. The roles in the
table are inferred from operation counts in each function's view; they are not symbols.

**MEASURED, memory** (`smaps` and `pagemap` near the end of each sampled run):

- **Reserved versus touched.** Every run reserves one 21,080 MiB anonymous span, made by 22 `mmap` calls (18 of 1 MiB
  or more). `edit` touches 1,608 MiB of it; `build` touches 2,688 MiB. PSS equals RSS: nothing is shared.
- **Touched per mapping** (in call order, `build` / `edit`, MiB):

  | Mapping | Reserved | `build` | `edit` |
  |---|---|---|---|
  | #1 | 256 | 62 | 62 |
  | #8 | 1,024 | 417 | 16 |
  | #9 | 8,192 | 1,212 | 539 |
  | #12 | 1,024 | 873 | 868 |
  | #13 | 8,192 | 68 | 68 |
  | #14 | 128 | 16 | 16 |
  | #18 | 32 | 13 | 13 |

  Mappings #19 to #22 (784 MiB) are never touched.
- **Not measured:** peak arena and views use against their capacities, and `VCAP` use against value counts. These need
  counters inside the compiler.

**MEASURED, items 4 and 5:**

- **Table clearing (item 4).** No function in any top-25 list is a zero-fill loop, so per-function clearing does not
  show at 10 ms resolution. Whether the other tables are cleared per function is not answered by samples.
- **`MAP_NORESERVE` and arena page return (item 5): not done.** strace of `build` and `edit` shows 22 anonymous
  `mmap` calls with `MAP_PRIVATE|MAP_ANONYMOUS` only (no `MAP_NORESERVE`), and 22 `munmap` calls, all at exit. No
  compiler source calls `madvise`.

**Consequences:**

- **For #333 (memory).** 784 MiB of reservation is never touched in these four commands. Mapping #13 (8 GiB) touches
  68 MiB. Mapping #12 is 85% touched by every command, so it is the real working set. `MAP_NORESERVE` would make the
  21 GB reservation safe under strict overcommit; it would not change RSS.
- **For speed.** Decoding (`F431`/`F759`) and BLAKE3 are the targets for `edit`, `verify` and `resolve`. For `build`
  the target is the three loops over the 28 × 2^20 region.

