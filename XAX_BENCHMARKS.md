# XAX Benchmark Specification

This document defines benchmark methodology, result templates, and current result status. Raw observations are stored separately. No result is fabricated.

Part I states the requirements: the methodology, validity rules and result templates a benchmark claim must meet. Part II
records results as historical evidence; a later entry supersedes an earlier figure and nothing in Part II is a
requirement or a target, except the rules marked normative in §15.0 and §15.0a. Part III is host setup.

## Contents

- [Part I — Benchmark specification](#part-i--benchmark-specification)
  - [1. Purpose](#1-purpose)
  - [2. Benchmark case schema](#2-benchmark-case-schema)
  - [3. Global validity and fairness rules](#3-global-validity-and-fairness-rules)
  - [4. Runtime/compiler benchmark family](#4-runtimecompiler-benchmark-family)
    - [4.1 Metrics](#41-metrics)
    - [4.2 Build-policy separation](#42-build-policy-separation)
    - [4.3 C/Rust baseline rules](#43-crust-baseline-rules)
    - [4.4 Assembly baseline rules](#44-assembly-baseline-rules)
    - [4.5 Runtime case classes](#45-runtime-case-classes)
  - [5. Target-cost-model validation](#5-target-cost-model-validation)
  - [7. Context-scaling experiment](#7-context-scaling-experiment)
  - [8. Serialization/compiler-service microbenchmarks](#8-serializationcompiler-service-microbenchmarks)
  - [9. Reproducibility protocol](#9-reproducibility-protocol)
  - [10. Anti-cherry-picking rules](#10-anti-cherry-picking-rules)
  - [11. Result templates](#11-result-templates)
    - [11.1 Runtime case result](#111-runtime-case-result)
    - [11.2 Aggregate summary](#112-aggregate-summary)
  - [12. Milestone gating](#12-milestone-gating)
  - [13. Falsification conditions](#13-falsification-conditions)
- [Part II — Results](#part-ii--results)
  - [14. Current result status](#14-current-result-status)
    - [M6 relation-transaction accounting smoke](#m6-relation-transaction-accounting-smoke)
    - [M6 node-deletion accounting smoke](#m6-node-deletion-accounting-smoke)
    - [M6 proof-dependency accounting smoke](#m6-proof-dependency-accounting-smoke)
    - [M6 pure-node insertion accounting smoke](#m6-pure-node-insertion-accounting-smoke)
    - [M6 control-edge argument accounting smoke](#m6-control-edge-argument-accounting-smoke)
    - [M6 candidate-only verify/rollback accounting smoke](#m6-candidate-only-verifyrollback-accounting-smoke)
    - [M6 narrow specialization accounting smoke](#m6-narrow-specialization-accounting-smoke)
    - [M6 same-block pure-node move accounting smoke](#m6-same-block-pure-node-move-accounting-smoke)
    - [M7 resource/effect proof-erasure check](#m7-resourceeffect-proof-erasure-check)
    - [M8 atomic artifact/execution smoke](#m8-atomic-artifactexecution-smoke)
    - [M9 compile-time construction/cache smoke](#m9-compile-time-constructioncache-smoke)
    - [M10 deterministic package/build smoke](#m10-deterministic-packagebuild-smoke)
    - [M11 B0/B1 bootstrap evidence](#m11-b0b1-bootstrap-evidence)
    - [M12 optimizer/validated-search evidence](#m12-optimizervalidated-search-evidence)
    - [M13 accelerator deployment/conformance evidence](#m13-accelerator-deploymentconformance-evidence)
  - [M14 recursive self-hosting/closure evidence — non-performance](#m14-recursive-self-hostingclosure-evidence--non-performance)
  - [Android libxposed API-102 structural evidence — non-runtime](#android-libxposed-api-102-structural-evidence--non-runtime)
  - [Compiler-latency fast paths — 2026-10-02 (timed, host-local)](#compiler-latency-fast-paths--2026-10-02-timed-host-local)
  - [15. Universal-replacement benchmarks](#15-universal-replacement-benchmarks)
    - [15.0 Multi-language runtime rule (normative, ADR-147, ADR-207)](#150-multi-language-runtime-rule-normative-adr-147-adr-207)
    - [15.0a JVM runtime rule (normative, ADR-157)](#150a-jvm-runtime-rule-normative-adr-157)
    - [15.0b Android application leadership workload: `jsonmin` in an APK (declared 2026-11-27, ADR-430, ADR-431)](#150b-android-application-leadership-workload-jsonmin-in-an-apk-declared-2026-11-27-adr-430-adr-431)
    - [15.0c Android parity workload: counter cold start with a null arm (declared 2026-11-27, ADR-430)](#150c-android-parity-workload-counter-cold-start-with-a-null-arm-declared-2026-11-27-adr-430)
    - [15.0d Null-arm re-measurement of the R4 evidence the R6 rows cite (declared 2026-12-16, ADR-430, OI-70 N6)](#150d-null-arm-re-measurement-of-the-r4-evidence-the-r6-rows-cite-declared-2026-12-16-adr-430-oi-70-n6)
    - [15.0e WebAssembly/WASI application leadership workload: `jsonmin` (declared 2026-12-24, issue #299; NOT RUN)](#150e-webassemblywasi-application-leadership-workload-jsonmin-declared-2026-12-24-issue-299-not-run)
    - [15.0f Browser application leadership workload: `jsonmin` in a page (declared 2026-12-24, issue #300; NOT RUN)](#150f-browser-application-leadership-workload-jsonmin-in-a-page-declared-2026-12-24-issue-300-not-run)
    - [15.0g GPU fingerprint kernel: XAX against glslang and DXC on two devices (declared 2026-12-24, issue #301; NOT RUN)](#150g-gpu-fingerprint-kernel-xax-against-glslang-and-dxc-on-two-devices-declared-2026-12-24-issue-301-not-run)
    - [15.1 U1.3 Linux `filestat` (MEASURED, 2026-10-02)](#151-u13-linux-filestat-measured-2026-10-02)
    - [15.2 OI-37 `chains`: arena + index versus pointer links (MEASURED, 2026-10-02)](#152-oi-37-chains-arena--index-versus-pointer-links-measured-2026-10-02)
    - [15.3 After ADR-091 (OI-38 step 1): `filestat` and `chains` re-measured (MEASURED, 2026-10-02)](#153-after-adr-091-oi-38-step-1-filestat-and-chains-re-measured-measured-2026-10-02)
    - [15.4 `chains` with `pointer_rebase` links (ADR-092; MEASURED, 2026-10-02)](#154-chains-with-pointer_rebase-links-adr-092-measured-2026-10-02)
    - [15.5 `chains` with record links (ADR-097, OI-41; MEASURED, 2026-10-02)](#155-chains-with-record-links-adr-097-oi-41-measured-2026-10-02)
    - [15.6 Windows PE hosted fixture: XAX vs MinGW-w64 C, under Wine (MEASURED-UNDER-WINE, 2026-10-02)](#156-windows-pe-hosted-fixture-xax-vs-mingw-w64-c-under-wine-measured-under-wine-2026-10-02)
    - [15.7 Android minimal Activity: XAX vs Java + NDK twin, size only (MEASURED, 2026-10-02)](#157-android-minimal-activity-xax-vs-java--ndk-twin-size-only-measured-2026-10-02)
    - [15.8 JVM: XAX class file vs `javac` on the same HotSpot (ADR-112; MEASURED, 2026-10-03)](#158-jvm-xax-class-file-vs-javac-on-the-same-hotspot-adr-112-measured-2026-10-03)
    - [15.9 RISC-V RV64IM: XAX raw image vs `clang -O2`, emulated (ADR-113; MEASURED-EMULATED, 2026-10-03)](#159-risc-v-rv64im-xax-raw-image-vs-clang--o2-emulated-adr-113-measured-emulated-2026-10-03)
    - [15.10 Linux AArch64 `filestat`: XAX vs `aarch64-linux-gnu-gcc -O2`, emulated (ADR-123; MEASURED-EMULATED, 2026-10-03)](#1510-linux-aarch64-filestat-xax-vs-aarch64-linux-gnu-gcc--o2-emulated-adr-123-measured-emulated-2026-10-03)
    - [15.11 SPIR-V Collatz: XAX vs glslang on Mesa llvmpipe (ADR-124; MEASURED-SOFTWARE-DEVICE, 2026-10-03)](#1511-spir-v-collatz-xax-vs-glslang-on-mesa-llvmpipe-adr-124-measured-software-device-2026-10-03)
    - [15.12 `jsonmin` (R3 application): XAX vs C twins on Linux x86-64 (ADR-126; MEASURED, 2026-10-03)](#1512-jsonmin-r3-application-xax-vs-c-twins-on-linux-x86-64-adr-126-measured-2026-10-03)
    - [15.13 Standard libraries in `uniqcount` (ADR-130, OI-36; MEASURED, 2026-10-03)](#1513-standard-libraries-in-uniqcount-adr-130-oi-36-measured-2026-10-03)
    - [15.14 Multi-language comparison after ADR-148 (MEASURED, 2026-10-03)](#1514-multi-language-comparison-after-adr-148-measured-2026-10-03)
    - [15.15 Android counter app: XAX vs Java + NDK twin, size only (ADR-153/154; MEASURED, 2026-10-04)](#1515-android-counter-app-xax-vs-java--ndk-twin-size-only-adr-153154-measured-2026-10-04)
    - [15.16 `jsonmin` on the JVM: XAX vs a `javac` twin (ADR-156; MEASURED, 2026-10-04)](#1516-jsonmin-on-the-jvm-xax-vs-a-javac-twin-adr-156-measured-2026-10-04)
    - [15.17 JVM R4: `jsonmin` vs `javac` and `kotlinc` twins, Collatz vs `javac` (ADR-157; MEASURED, 2026-10-04)](#1517-jvm-r4-jsonmin-vs-javac-and-kotlinc-twins-collatz-vs-javac-adr-157-measured-2026-10-04)
    - [15.18 JVM code size: `jsonmin` class below kotlinc's (ADR-158; MEASURED, 2026-10-05)](#1518-jvm-code-size-jsonmin-class-below-kotlincs-adr-158-measured-2026-10-05)
    - [15.19 OI-35 on the JVM: direct emission vs native code plus a generated bridge (ADR-165; MEASURED, 2026-10-05)](#1519-oi-35-on-the-jvm-direct-emission-vs-native-code-plus-a-generated-bridge-adr-165-measured-2026-10-05)
    - [15.20 Linux AArch64 `filestat` after ADR-168: XAX vs gcc, clang, and rustc, emulated (MEASURED-EMULATED, 2026-10-05)](#1520-linux-aarch64-filestat-after-adr-168-xax-vs-gcc-clang-and-rustc-emulated-measured-emulated-2026-10-05)
    - [15.21 Android counter callbacks after ADR-169 (MEASURED, 2026-10-05)](#1521-android-counter-callbacks-after-adr-169-measured-2026-10-05)
    - [15.22 Windows Win64 callback and thread lifecycle (EXECUTED, 2026-10-05)](#1522-windows-win64-callback-and-thread-lifecycle-executed-2026-10-05)
    - [15.23 Android counter on arm64 hardware: XAX vs Java + NDK (ADR-172; MEASURED, 2026-10-05)](#1523-android-counter-on-arm64-hardware-xax-vs-java--ndk-adr-172-measured-2026-10-05)
    - [15.29 Android counter on arm64 hardware: XAX vs Java + NDK and pure Java (ADR-198; MEASURED, 2026-10-07)](#1529-android-counter-on-arm64-hardware-xax-vs-java--ndk-and-pure-java-adr-198-measured-2026-10-07)
    - [15.30 Linux x86-64 raw-sample re-run after predicate tables (ADR-208; MEASURED, 2026-10-08)](#1530-linux-x86-64-raw-sample-re-run-after-predicate-tables-adr-208-measured-2026-10-08)
    - [15.31 JVM `jsonmin` re-run after the string-loop change (MEASURED, 2026-10-08)](#1531-jvm-jsonmin-re-run-after-the-string-loop-change-measured-2026-10-08)
    - [15.32 Linux x86-64 re-run after next-iteration prefetch (ADR-211; MEASURED, 2026-10-08)](#1532-linux-x86-64-re-run-after-next-iteration-prefetch-adr-211-measured-2026-10-08)
    - [15.33 Linux x86-64 and JVM re-run after ADR-212 (MEASURED, 2026-10-08)](#1533-linux-x86-64-and-jvm-re-run-after-adr-212-measured-2026-10-08)
    - [15.34 Android counter cold start: side-by-side arms, fresh-install blocks, and a Kotlin arm (ADR-253; MEASURED, 2026-10-10)](#1534-android-counter-cold-start-side-by-side-arms-fresh-install-blocks-and-a-kotlin-arm-adr-253-measured-2026-10-10)
    - [15.35 `jsonmin` on AArch64 hardware: Linux AArch64 static image on a Pixel 8 Pro (ADR-254; MEASURED, 2026-10-10)](#1535-jsonmin-on-aarch64-hardware-linux-aarch64-static-image-on-a-pixel-8-pro-adr-254-measured-2026-10-10)
    - [15.36 `jsonmin` on a second AArch64 device: original Pixel (ADR-254; MEASURED, 2026-10-10)](#1536-jsonmin-on-a-second-aarch64-device-original-pixel-adr-254-measured-2026-10-10)
    - [15.37 Android counter cold start re-measured, with a start-up trace (MEASURED, 2026-11-11)](#1537-android-counter-cold-start-re-measured-with-a-start-up-trace-measured-2026-11-11)
    - [15.38 BBC's Android ARM64 executables on a Pixel 8 Pro, before and after ledger 0025 (ADR-394; MEASURED, 2026-11-11)](#1538-bbcs-android-arm64-executables-on-a-pixel-8-pro-before-and-after-ledger-0025-adr-394-measured-2026-11-11)
    - [15.39 Linux `chains` after ledger 0033 (OI-58 slot rule; MEASURED, 2026-11-16)](#1539-linux-chains-after-ledger-0033-oi-58-slot-rule-measured-2026-11-16)
    - [15.40 Linux `filestat` after release 0033 (MEASURED, 2026-11-16)](#1540-linux-filestat-after-release-0033-measured-2026-11-16)
    - [15.43 Android counter cold start and AArch64 `jsonmin` on two phones; the DEX-only XAX counter (ADR-430 evidence; MEASURED, 2026-11-26/27)](#1543-android-counter-cold-start-and-aarch64-jsonmin-on-two-phones-the-dex-only-xax-counter-adr-430-evidence-measured-2026-11-2627)
    - [15.44 Android counter cold-start parity on the Pixel, with the null arm (ADR-430; MEASURED, 2026-11-27)](#1544-android-counter-cold-start-parity-on-the-pixel-with-the-null-arm-adr-430-measured-2026-11-27)
    - [15.45 Android counter cold-start parity on the Pixel 8 Pro: parity fails (ADR-430; MEASURED, 2026-11-27)](#1545-android-counter-cold-start-parity-on-the-pixel-8-pro-parity-fails-adr-430-measured-2026-11-27)
    - [15.46 Null-arm re-measurement of the R6 rows' R4 evidence: four pass, `chains` fails (ADR-430, OI-70 N6; MEASURED, 2026-12-16)](#1546-null-arm-re-measurement-of-the-r6-rows-r4-evidence-four-pass-chains-fails-adr-430-oi-70-n6-measured-2026-12-16)
    - [15.47 Windows `chains` with a deeper prefetch and a rotated walk (declared 2026-12-23, issue #298)](#1547-windows-chains-with-a-deeper-prefetch-and-a-rotated-walk-declared-2026-12-23-issue-298)
    - [15.48 Compiler memory with the packed container buffer (declared 2026-12-23, issue #333)](#1548-compiler-memory-with-the-packed-container-buffer-declared-2026-12-23-issue-333)
    - [15.49 Results of the chains, WASI, browser and GPU runs (MEASURED 2026-12-24, issues #298, #299, #300 and #301)](#1549-results-of-the-chains-wasi-browser-and-gpu-runs-measured-2026-12-24-issues-298-299-300-and-301)
    - [15.50 The chains, WASI, browser and GPU runs again, with the release 0061 compiler (declared 2026-12-25, issues #298, #299, #300 and #301)](#1550-the-chains-wasi-browser-and-gpu-runs-again-with-the-release-0061-compiler-declared-2026-12-25-issues-298-299-300-and-301)
    - [15.51 Results of the runs with the release 0061 compiler (MEASURED 2026-12-25, issues #298, #299, #300 and #301)](#1551-results-of-the-runs-with-the-release-0061-compiler-measured-2026-12-25-issues-298-299-300-and-301)
    - [15.52 Compiler time with block merging and loop membership done once (declared 2026-12-25, issue #502)](#1552-compiler-time-with-block-merging-and-loop-membership-done-once-declared-2026-12-25-issue-502)
- [Part III — Host setup](#part-iii--host-setup)
  - [Host setup for the full test and benchmark suite](#host-setup-for-the-full-test-and-benchmark-suite)

## Part I — Benchmark specification

### 1. Purpose

The benchmark suite measures generated-program and compiler quality.

Every result MUST identify exact benchmark-suite version, compiler/toolchain revision, semantic root, target/platform package, build policy, and measurement environment.

### 2. Benchmark case schema

Every case has a machine-readable logical record equivalent to:

```text
BenchmarkCase {
  case_id
  case_version
  family                 # runtime
  semantic_contract
  inputs
  target_set
  build_policies
  baselines
  metrics
  oracle
  measurement_protocol
  exclusions
  environment
  artifacts
  notes                  # non-normative
}
```

Changing semantic requirements, inputs, baseline flags, target configuration, or metric procedure creates a new case version.

Measured/profile data remains non-semantic.

### 3. Global validity and fairness rules

1. Correct semantics precede performance measurement.
2. Invalid programs receive no invented performance value.
3. Direct comparisons require meaning-equivalent workloads.
4. Cases/results are version/content identified.
5. Per-case outcomes remain available behind aggregates.
6. Failures, timeouts, unsupported cases, verifier rejection, and regressions remain visible.
7. Compilation effort is reported when optimization effort differs.
8. Claims do not generalize beyond measured targets, workloads, and objectives.
9. A transformation receives performance credit only if verifier/oracle requirements pass.
10. Benchmark corpus, target set, build policies, baselines, and primary metrics are fixed before comparative execution for a published suite run.
11. Exploratory results are labeled and separated from preregistered results.
12. XAX-specific tuning is not permitted unless equivalent permitted tuning is available to baselines.
15. Semantic weakening is valid only when every compared implementation receives the same relaxed contract.
16. Simulated benchmark outcomes are forbidden; missing capability is reported unavailable.

### 4. Runtime/compiler benchmark family

#### 4.1 Metrics

Where meaningful, collect:

| Metric | Rule |
|---|---|
| execution time | wall-clock and/or cycles under declared protocol |
| throughput | completed work per declared time unit |
| tail latency | declared high percentile for latency-sensitive cases |
| code size | emitted text plus separately reported required static data |
| peak program memory | maximum benchmark-attributable memory |
| dynamic allocations | count and bytes, when allocation exists |
| startup cost | entry-to-ready or entry-to-completion as declared |
| interrupt latency | hardware event to declared handler milestone |
| compile time | end-to-end and stage-attributed when available |
| compiler peak memory | maximum compiler memory attributable to build |
| target-cost estimate | selected target model prediction |
| measured target cost | empirical counterpart where observable |

Use `not_applicable`, not fabricated zero, for inapplicable metrics.

#### 4.2 Build-policy separation

Published suites SHOULD distinguish at least:

- fast-development;
- normal optimized;
- size-oriented where applicable;
- high-effort search/optimization where enabled.

Compile-time/memory cost of expensive modes remains visible.

#### 4.3 C/Rust baseline rules

CPU/native runtime comparisons that judge performance MUST include an optimized C or C++ baseline and at least one implementation outside C/C++ (§15.0). When used, C/Rust baselines MUST:

- implement the same semantic contract/algorithm unless the case explicitly studies algorithm choice;
- name exact compiler versions and flags;
- receive normal whole-program/LTO facilities where customary and permitted;
- not be intentionally degraded;
- report linked/runtime library components affecting startup, memory, size, or allocation;
- identify unavoidable semantic/runtime differences.

A case need not include C/Rust when fair expression would change the semantic contract.

#### 4.4 Assembly baseline rules

Assembly comparisons are limited to kernels with a credible expert, vendor, published, or otherwise independently reviewable implementation.

If the assembly baseline relies on alignment, vector width, target features, relaxed semantics, restricted inputs, or other assumptions, XAX receives the same assumptions.

No result supports a universal “faster than assembly” claim.

#### 4.5 Runtime case classes

The initial suite SHOULD include, as implementation milestones permit:

- exact integer arithmetic kernels;
- branch/control kernels;
- stack/address/load/store kernels;
- no-allocation/bare-metal startup cases;
- resource/effect-heavy cases;
- atomic/synchronization kernels;
- interrupt/real-time cases on capable hardware;
- specialization/generic-erasure cases;
- interprocedural optimization cases;
- code-size-sensitive firmware-style cases;
- ABI/foreign-boundary cases;
- package/build incrementality cases;
- selected credible assembly kernels;
- accelerator/GPU kernels when target path exists;
- compiler self-build stages after self-hosting milestones.

### 5. Target-cost-model validation

For candidate variants, preserve both predicted and measured values.

Evaluate:

1. **ordering accuracy** — whether lower predicted cost generally corresponds to lower measured cost;
2. **magnitude error** — normalized predicted-versus-measured difference after the declared unit mapping.

Candidate sets MUST contain materially different legal implementations; testing only the final chosen implementation is insufficient.

Objectives that cannot be credibly measured on a target are marked unvalidated.

### 7. Context-scaling experiment

Hold the requested local semantic edit and its dependency neighborhood constant while increasing unrelated project content.

Measure task-attributable context and semantic entities, not total repository bytes.

A successful local-query architecture should have context growth dominated by the semantic dependency neighborhood rather than unrelated repository size.

A harness that serializes the entire repository into each request invalidates this experiment.

### 8. Serialization/compiler-service microbenchmarks

Before runtime code generation exists, valid benchmark categories include:

- canonical store bytes by object kind;
- encode/decode throughput;
- CID/hash throughput;
- sorted-reference-table construction;
- random object lookup;
- malformed-object rejection throughput;
- full versus local graph-fragment rewrite size;
- verifier throughput by rule family;
- local invalidation frontier size;
- derived-fact cache hit/recompute cost;
- deterministic diagnostic construction;
- transaction apply/verify/commit cost.

### 9. Reproducibility protocol

A published benchmark run records at least:

```text
ResultEnvironment {
  suite_root/version
  case_id/version
  compiler/toolchain root
  semantic program root
  target/platform/ABI roots
  build policy/profile root
  package snapshot root
  machine/firmware identifiers
  OS/runtime identifiers if present
  measurement-tool identity
  warmup/reset/run-count protocol
  input seeds/digests
  timestamp as non-semantic observation
}
```

Timing measurements SHOULD report raw per-run observations or sufficient summary distribution data to audit aggregation.

Outlier handling, warm-up, CPU/device frequency controls, affinity, power state, background-load policy, and timer source MUST be declared when relevant.

### 10. Anti-cherry-picking rules

A published summary MUST NOT:

- report only favorable targets/cases;
- remove slow cases after observation;
- hide unsupported or failed cases;
- compare different semantic contracts without labeling the difference;
- grant target-specific assumptions to only one side;
- compare high-effort XAX optimization against low-effort baseline builds while hiding build effort;
- use a faster algorithm on only one side and call it a compiler comparison;
- merge materially different hardware environments into one score.

### 11. Result templates

#### 11.1 Runtime case result

```text
RuntimeResult {
  case_id
  case_version
  target/configuration
  build_policy
  semantic_oracle_status
  execution_time_samples
  throughput_samples?
  tail_latency?
  code_size
  peak_memory
  allocations?
  startup_cost?
  interrupt_latency?
  compile_time
  compiler_peak_memory
  predicted_target_cost?
  measured_target_cost?
  output_artifact_root
  notes
}
```

#### 11.2 Aggregate summary

```text
Aggregate {
  suite_version
  preregistration_identity
  included_cases
  failed_cases
  unsupported_cases
  primary_metrics
  per_case_result_references
  aggregation_method
  confidence/dispersion_method
  exclusions_with_predeclared_reason
}
```

The aggregate never replaces per-case data.

### 12. Milestone gating

A benchmark becomes valid only after the implementation capability it measures exists. The staged gates are defined in `XAX_IMPLEMENTATION_ROADMAP.md`.

Examples:

- before direct native backend: no native runtime-performance claims;
- before calibrated target model: magnitude accuracy unvalidated;
- before self-hosting subset: no self-build benchmarks;
- before GPU/accelerator path: accelerator performance unavailable.

### 13. Falsification conditions

The architecture must be reconsidered if reproducible fair measurements establish any of the following after reasonable implementation maturity:

1. local-edit context grows approximately with unrelated repository size;
2. a second substantially different native target requires changes to fundamental program semantics;
3. calibrated target cost models cannot usefully rank candidate implementations;
4. generated code remains materially worse across a preregistered fair corpus for selected objectives despite reasonable optimizer maturity/effort;
5. programs with no semantic runtime requirement still acquire allocator/scheduler/libc/GC/reference-counting/etc. dependencies;
6. local edits routinely rewrite/retransmit unrelated program regions because identity/objectization is too coarse;
7. exact verification becomes too globally coupled for practical incremental checking;
8. aggressive optimization cannot be paired with adequate correctness validation;
9. self-hosting closure requires a permanently maintained second compiler/backend/target/build/package language.

A falsified claim is recorded as falsified. Benchmark definitions must not be changed after results merely to preserve a preferred conclusion.

## Part II — Results

### 14. Current result status

`compiler/benchmarks/m6_workspace_smoke.json` records one exploratory deterministic M6 accounting check: 4 entities exposed in 534 response bytes, 4 read handles, 101 transaction bytes, 6 new objects, and 2 reused objects for three verified mutations committed through one graph rebuild. It contains no timing data and supports no performance conclusion.

`compiler/benchmarks/m6_artifact_mapping_smoke.json` records deterministic non-timing artifact-query accounting reproduced by `bench_artifact_mapping.py`. The unchanged x86-64 stack artifact is 43 bytes. The v2 record includes semantic-root handle, target CID, explicit compiler/lowering identities, artifact SHA-256 digest, and compact provenance-binding identity. Seven artifact/mapping queries expose 9 local entities in **2,499** bootstrap response bytes: artifact 564 bytes, function mapping 282, unavailable stack-allocation mapping 223, store mapping 285, and two one-entity reverse-mapping pages 290/297. The exact store span is `[12,21)` and the stack-allocation node is explicitly unavailable because it emits no independently attributable bytes. The increase from the prior v1 accounting is retained evidence of attribution overhead, not a regression selected away. This is accounting/conformance evidence only and supports no runtime performance conclusion.

`compiler/benchmarks/m6_artifact_mapping_cross_target.json` extends the same non-timing seven-query v2 accounting shape to all currently emitted artifact formats using `bench_artifact_mapping_cross_target.py`. Each target exposed 9 entities. Total bootstrap response bytes are x86-64 **2,499**, AArch64 **2,502**, and WebAssembly **2,495**. Exact function/store ranges remain x86-64 `[0,43)` / `[12,21)`, AArch64 `[0,44)` / `[12,20)`, and WebAssembly body `[39,78)` / `[56,63)`. Stack allocation remains unavailable on all three because it emits no independently attributable bytes. These response-byte counts include dependency-attribution identities and are not timings or code-quality results.


`compiler/benchmarks/m6_response_budget_smoke.json` records deterministic non-timing response-byte-budget accounting reproduced by `bench_response_budget.py`. For the three-node workspace query, the unbounded one-page response is **424 bytes**. An exact **178-byte** budget forces three positive-progress pages of **171 / 171 / 178 bytes**, exposing one entity per page with continuations `1 / 2 / none`; total returned bytes increase to **520** because pagination metadata and repeated framing are retained rather than hidden. This is transport accounting only. It makes no timing claim.


#### M6 relation-transaction accounting smoke

`compiler/benchmarks/m6_relation_transaction_smoke.json` is reproduced by `bench_relation_transaction.py`. It is a deterministic **non-timing** accounting/conformance record for the first operand/use relation mutation. The one-mutation `ReplaceUse` transaction uses a generation-scoped root alias and encodes to **24 bootstrap transaction bytes**. In the harness fixture it changes `add(p0,p1)` to `add(p1,p1)`, changing the direct function result for `(2,3)` from **5 to 6**, rebuilds/verifies **6** affected objects, reuses **1** reachable object, and retains one direct caller relationship to the rebuilt callee. These values are implementation/accounting evidence only; they are not compile-time, or runtime-performance results.

#### M6 node-deletion accounting smoke

`compiler/benchmarks/m6_delete_node_smoke.json` is reproduced by `bench_delete_node.py`. It is a deterministic **non-timing** accounting/conformance record for the first containment-preconditioned node deletion. The one-mutation `DeleteNode` transaction uses a generation-scoped root alias and encodes to **17 bootstrap transaction bytes**. In the harness fixture it deletes one unused constant from a two-node callee, deterministically renumbers the surviving arithmetic node and return reference, preserves the callee result for `(2,3)` at **5**, rebuilds/verifies **6** affected objects, reuses **2** reachable objects, and retains one direct caller relationship to the rebuilt callee. These values are implementation/accounting evidence only; they are not compile-time, or runtime-performance results.

#### M6 proof-dependency accounting smoke

`compiler/benchmarks/m6_proof_dependency_smoke.json` is reproduced by `bench_proof_dependency.py`. It is a deterministic **non-timing** accounting/conformance record for verifier-status proof reads. The `proof` query returns local dependency handle `P0.0` without exposing a persistent semantic CID and accounts **299 bootstrap response bytes**. A one-mutation transaction guarded by that dependency uses **22 bootstrap transaction bytes**, changes the fixed fixture result from **5 to 6**, rebuilds/verifies **4** affected objects, and reuses **4** reachable objects. Reusing the same proof handle after its semantic subject changes rejects as `XAX.WORKSPACE.PROOF_CONFLICT` / `WORKSPACE-PROOF-DEPENDENCY`. These values are byte-accounting/conformance evidence only; they are not formal-proof, compile-time, or runtime-performance results.

#### M6 pure-node insertion accounting smoke

`compiler/benchmarks/m6_insert_node_smoke.json` is reproduced by `bench_insert_node.py`. It is a deterministic **non-timing** accounting/conformance record for the first exact-position pure-node insertion plus same-transaction consumption of the new result. The two context queries expose **4 entities in 576 bootstrap response bytes**. The generation-root transaction contains `InsertPureNode` plus `ReplaceUse`, uses transaction-local result `I4.R0`, and encodes to **43 bootstrap transaction bytes**. In the fixed fixture it changes 3 nodes to 4 and the function result from **5 to 12**, rebuilds/verifies **5** affected objects, and reuses **4** reachable objects. These values are implementation/accounting evidence only; they are not compile-time, or runtime-performance results.

#### M6 control-edge argument accounting smoke

`compiler/benchmarks/m6_edge_argument_smoke.json` is reproduced by `bench_edge_argument.py`. It is a deterministic **non-timing** accounting/conformance record for the first exact-position block-terminator edge-argument reconnect. The bootstrap context query exposes **2 node entities in 301 response bytes**. The generation-root transaction contains one `DisconnectEdgeArgument` and one `ConnectEdgeArgument`, changes edge argument 0 from source parameter 0 to source parameter 1, and encodes to **39 bootstrap transaction bytes**. In the fixed one-caller fixture the callee result for `(2,3,300)` changes from **2 to 3**, rebuilds/verifies **6** affected objects, reuses **4** reachable objects, and retains one direct caller relationship. These values are implementation/accounting evidence only; they are not compile-time, or runtime-performance results.

#### M6 candidate-only verify/rollback accounting smoke

`compiler/benchmarks/m6_candidate_verify_smoke.json` is reproduced by `bench_candidate_verify.py`. It is a deterministic **non-timing** accounting/conformance record for private candidate verification, explicit rollback, and a subsequent ordinary commit from the unchanged base. The bootstrap context query exposes **3 node entities in 424 response bytes**. Candidate verification of one generation-root `SetOperation` transaction uses **26 bootstrap transaction bytes**, touches/verifies **4** objects, reuses **4** reachable objects, returns local candidate handle `C0.0`, and leaves canonical root/generation unchanged. Rollback also leaves root/generation unchanged. The same ordinary transaction then commits successfully and changes the fixed result **5→6**. Candidate verification/verified-object accounting is maintained separately from ordinary commit accounting. These values are implementation/accounting evidence only; they are not compile-time, or runtime-performance results.

#### M6 narrow specialization accounting smoke

`compiler/benchmarks/m6_specialize_smoke.json` is reproduced by `bench_specialize.py`. It is a deterministic **non-timing** accounting/conformance record for one exact-constant `SpecializeFunction` request. Three bootstrap queries expose **4 entities in 479 response bytes**. The generation-root transaction specializes parameter 0 of a two-parameter `bits<8>` wrapping-add function to constant 5 and encodes **15 bootstrap transaction bytes**. The published one-parameter clone returns **8** for input 3, while the original source and direct caller remain unchanged. Construction adds/verifies **5** objects and reuses **5** reachable objects. These values are implementation/accounting and semantic-execution evidence only; they are not general META, compile-time-performance, or runtime-performance results.

#### M6 same-block pure-node move accounting smoke

`compiler/benchmarks/m6_move_node_smoke.json` is reproduced by `bench_move_node.py`. It is a deterministic **non-timing** accounting/conformance record for the first exact-source/exact-anchor same-block pure-node move. The bootstrap context query exposes **3 node entities in 424 response bytes**. The generation-root `MovePureNode` transaction moves the second constant immediately before the first, encodes to **28 bootstrap transaction bytes**, remaps the arithmetic operands by original producer identity, preserves the callee result at **5**, rebuilds/verifies **6** affected objects, reuses **4** reachable objects, and retains one direct caller relationship. These values are implementation/accounting evidence only; they are not compile-time, or runtime-performance results.

#### M7 resource/effect proof-erasure check

`compiler/benchmarks/bench_m7_resource_effect.py` is a deterministic non-timing comparison between a bits-only baseline and the same observable computation surrounded by a verified generic resource/effect lifecycle. Each backend emits byte-identical artifacts for the pair:

| Target | Baseline bytes | Lifecycle bytes | SHA-256 |
|---|---:|---:|---|
| x86-64 | 25 | 25 | `6d9e24dc5ddc2dbe5c55f3e8e932e162a6f1ed3033fd4eaedfaf730100ba2fc0` |
| AArch64 | 28 | 28 | `fb5970c1e6ab2c3be407a4a0a7ef6003051549e163cc76811138a552d3ca68db` |
| WebAssembly | 59 | 59 | `40997b5662863f0ba9253c23bf4e915b1e32c0a2878f0e4635d00063532bfc88` |

This proves zero emitted-byte overhead for this fixed proof-only lifecycle fixture. It is not a runtime-performance, compile-time-performance, or general generated-code-quality result.

The M7 clean deterministic wheel was built twice with `SOURCE_DATE_EPOCH=946684800` and matched byte-for-byte: `xax_compiler-0.1.0-py3-none-any.whl`, **66,118 bytes**, SHA-256 `578486a736f73d82db13dbcc82bbe21a9ba13ee68ae12a58bf5693c71534d9ba`. This is packaging/reproducibility evidence only. An earlier dirty/non-normalized ad hoc wheel comparison was discarded and is not evidence.

#### M8 atomic artifact/execution smoke

`compiler/benchmarks/m8_atomic_smoke.json` is reproduced by `bench_m8_atomic.py`. It is a deterministic **non-timing** artifact/execution record for one verified x86-64 stack-resident atomic sequence containing release store, wrapping acq-rel RMW, strong seq-cst/acquire compare-exchange, seq-cst fence, and seq-cst load. The raw load image is **108 bytes**, SHA-256 `3766932e195970e563376f48093c6ccf479aa838d08845b70571a8903266d938`; reference and isolated native execution both return **8** for inputs `(5,3,11)`. The selected target CID is `24e312c773b777ac4dd892b39a9477f1758ff8bf05d7708bfb8282120a9ded56`, and the record declares no runtime assists. This is direct-emission/conformance evidence only; it is not synchronization-cost, latency, throughput, or cross-target evidence.

The M8 `SOURCE_DATE_EPOCH=946684800` wheel reproducibility test passed. The final wheel is **75,365 bytes**, SHA-256 `7f812534ddd002efbaa29510071f5bcf0886e70da67debfcca5d7ceb40a82db4`. This is packaging/reproducibility evidence only.

#### M9 compile-time construction/cache smoke

`compiler/benchmarks/m9_comptime_smoke.json` is reproduced by `bench_m9_comptime.py`. It is a deterministic **non-timing** META construction/cache/artifact record. One ordinary XAX compile-time function inspects a `bits<32>` type, constant 5, and the x86-64 target package; reads declared input 7; computes 44; and constructs a verified constant-return function. Evaluation uses **8 semantic steps**, creates three canonical objects, and a repeated identical request is a cache hit. The generated function CID is `03dfe6520ab043dd40d391d8834a41ce4314481ce6d7cc8dd8bf15ea560b5adc`. Explicit materialization emits a **35-byte** x86-64 image with SHA-256 `6fba4d01d380cba2d2dc500f6ac96b6cdee1df35e810e587ee517be248bf754e`; reference and isolated native execution both return **44**. This record is not a compile-time-duration, runtime-performance, cache-hit-rate, or general generated-code-quality result.

The M9 `SOURCE_DATE_EPOCH=946684800` wheel built twice and matched byte-for-byte: **79,608 bytes**, SHA-256 `407922eb7017f5a0bb841fa7b69e915654afd0bf14c19d4e0b7e8f4143ac5a67`. This is packaging/reproducibility evidence only.

#### M10 deterministic package/build smoke

`compiler/benchmarks/m10_package_build_smoke.json` is reproduced by `bench_m10_package_build.py`. It creates one canonical package, hermetic profile, trust policy, typed build request, complete snapshot, verified cache entry, and direct artifact for each of x86-64 and WebAssembly. Repeating each build produces byte-identical `BuildResult` data, and target-specific requests produce distinct cache keys.

| Target | Snapshot root | Build key | Artifact bytes | Artifact BLAKE3-256 |
|---|---|---|---:|---|
| x86-64 | `0441036881fb4ca91a8f3acf52d0bcb8b076e1a92592039da0a11a6668767349` | `cf3528c16cc24b16c341568282b11871ad49079b5034722ef88bf8e8158dd3be` | 35 | `4c6bd5edce503f68519033d7d58cc43c5a2bd8fe0636cc625855ee63f6b3b889` |
| WebAssembly | `0c7823663324f58e25e73e477356407f4e004720d245d23d5517bb674082c117` | `92b705a924300f62ac1897f0a855486054f94d6e1e509a4a6fe9ee707a7be590` | 62 | `1cc566ee4cc39286fd638b71a81e5e148637cf7cfe827a3bdd630b90f826f022` |

Both cache reads revalidated artifact digest and provenance closure. This is deterministic identity/artifact/cache evidence, not resolver performance, runtime performance, build-time performance, sandbox portability, or supply-chain security evidence.

The final M10 `SOURCE_DATE_EPOCH=946684800` wheel built twice and matched byte-for-byte: **89,076 bytes**, SHA-256 `05d55cc76e28d3e677465c37afe06af5820a41b112a3e2a8dbab5dfd653cb482`. This is packaging/reproducibility evidence only.

#### M11 B0/B1 bootstrap evidence

`compiler/bootstrap/m11_bootstrap_evidence.json` is reproduced by `compiler/benchmarks/bench_m11_bootstrap.py`. It is deterministic **non-timing** bootstrap/conformance evidence for the first XAX-hosted compiler component.

The authoritative compiler program store is **820 bytes** with program root `e73735dff5be8c569a94fa434abf73015330d59fc13c4e4bf8e81aad87e2b92e`. The fixed hermetic WebAssembly bootstrap snapshot is **1,566 bytes** with root `ad0af6c240790d0e9845c2776fa8f4431fd7bf149997348995a323a1a262ad0e`. The seed uses compiler identity `13dbd0cf3458d70b1e2f817928fa7248dabd7c6dade5ca52624ace6d6c296c78` and WebAssembly lowering identity `546ca644b02be7c240931ee7ed46e236ac02b10047506044e82eed530836821b`, producing provenance root `2b951daac225cb560c650332e97299346f786fbd3f3a34c08e60676c7534f6aa`.

The resulting import-free WebAssembly artifact is **144 bytes** with BLAKE3-256 digest `3f9f35e6fe8c8ec00e0490fa3e9f9b613255f6ab930c8d8ab2b9d18a221be09a`. Repeating the build produces identical `BuildResult` data. Six conformance vectors compare the Python seed/reference execution against the seed-built XAX-hosted artifact, including wrapping-add and wrapping-multiply cases; all **6/6 match**.

This establishes implementation-local B0/B1 evidence for the declared arithmetic-folding compiler component only. It is **not** a self-build timing benchmark, recursive self-hosting result, B2/B3/B4 fixed-point result, toolchain-closure claim, bootstrap-independence claim, or runtime-performance result.

The M11 `SOURCE_DATE_EPOCH=946684800` wheel built twice and matched byte-for-byte: **92,769 bytes**, SHA-256 `7be816707f5e4270d4cfd94be3591461410b76ecc5dfe3a1f57fa8630f450d97`. This is packaging/reproducibility evidence only.

#### M12 optimizer/validated-search evidence

`compiler/benchmarks/m12_optimizer_evidence.json` is reproduced by `compiler/benchmarks/bench_m12_optimizer.py`. It is deterministic **non-timing** optimizer/cost/validation evidence for the declared M12 slice. The canonical optimization-policy root is `924e070eceab1b9abba8c1cbb67fb2365fa7cc9f21362537f4b228bcdbd90dba`; its fixed evidence budget uses 4 local-pass iterations, 96 search steps, 64 candidate attempts, 262,144 bytes search memory, 256 polynomial terms, cold/hot inline limits 2/8, and hot-call threshold 10.

For the fixed pure `bits<32>` wrapping-arithmetic fixture equivalent to `x * 2`, bounded search examines 64 candidates per target. Exactly **4** candidates pass exact polynomial equivalence and **60** are rejected by validation; 64 deterministic steps are consumed and peak deterministic search accounting is **6,560 bytes**. The selected semantic function CID is `949339b59e4a8283ca0b269155c0f7db1573663e44bcf5cde1cd182a11ae9a7b` on both targets.

| Target | Before function extent | After function extent | Change |
|---|---:|---:|---:|
| x86-64 | 59 bytes | 43 bytes | -16 bytes (-27.1%) |
| WebAssembly | 36 bytes | 32 bytes | -4 bytes (-11.1%) |

The x86-64 target root is `24e312c773b777ac4dd892b39a9477f1758ff8bf05d7708bfb8282120a9ded56`; the WebAssembly target root is `946143a04b0b1ba8ed7312af6c85f70cbb4f71644fb20f7aea3be8ed06da41ed`. The cost classification is **lowering-derived estimate**: the oracle measures exact emitted function extent for code-size selection. It is not measured runtime latency, throughput, energy, or a calibrated predictive model.

The same evidence record includes profile-guided inlining: a tooling-only hot call-weight profile changes profitability/output relative to the cold case, all before/after/reference vectors match, and the profile identity bytes do not occur in the canonical store. This demonstrates non-semantic profile separation for the declared fixture only.

The evidence JSON was generated twice and compared byte-for-byte; SHA-256 is `046d6996ec1619a6e3150b728cd3256fea02bda7d570fb862d433f620f89dfff`. This is not broad optimizer-quality, compile-time-duration, runtime-performance, or solver-generality evidence.

The M12 `SOURCE_DATE_EPOCH=946684800` wheel built twice and matched byte-for-byte: **102,449 bytes**, SHA-256 `e21d519dff45f9972f4a094a2998cef26d6971c7fbdbd10d77041298875591ab`. This is packaging/reproducibility evidence only.


#### M13 accelerator deployment/conformance evidence

`compiler/benchmarks/m13_accelerator_evidence.json` is reproduced by `bench_m13_accelerator.py`. It is deterministic **non-timing** target/deployment/conformance evidence for one prototype non-CPU SIMT packet target. The program root is `6e088c0ff84c0723a9c3b7f527bf2bd98b886f8e5846f0200f5b1ee2ecf7db5c`; target root is `202e9d0db81107e8380f27ef1f233327c34fe8a1f56431d38814ec4ee6feee04`.

The target package declares 32-lane execution, device/workgroup scopes, and three explicit memory spaces (host staging, device global, workgroup). Its six target-operation contracts encode explicit allocate, host→device transfer, launch, synchronize, device→host transfer, and release steps. The emitted deployment packet is **122 bytes**, BLAKE3-256 `b4ba34f70945722503a3927b8a44ca308055a0786873aa5e98f69356d5da4f5b`, SHA-256 `4e3c8522d322a3c0edceb93df393813c5f7017ca82c2427e94dbf258447ec79f`, and declares no runtime dependency. Repeated compilation is byte-identical.

Six wrapping-add vectors, including 32-bit wraparound, all match the expected result. Two negative fixtures prove deterministic rejection of unsupported execution scope (`TARGET-OPERATION-SCOPE-SUPPORTED`) and memory-space pairing (`TARGET-OPERATION-MEMORY-SPACES`). Evidence JSON SHA-256 is `58e12d090e82c330e554728638b4070c9514a73d5861fad56afdea3aa463ce9a`.

This is not physical-GPU execution, runtime latency/throughput/energy, compiler-performance, multi-vendor scope portability, or cost-model evidence.

The M13 `SOURCE_DATE_EPOCH=946684800` wheel built twice and matched byte-for-byte: **109,836 bytes**, SHA-256 `b2180788ecfb0cc697f43613f6cd553f2b26ebd1f486739b8327319988db85e7`. This is packaging/reproducibility evidence only.


### M14 recursive self-hosting/closure evidence — non-performance

`compiler/bootstrap/m14_selfhost_evidence.json` is deterministic **bootstrap/conformance evidence**, not a performance benchmark. It records executed B2–B6 only for `xax-semantic-image-v1`. *(Superseded 2026-10-06, ADR-177: B5/B6 withdrawn; the file now records the derived `bootstrap_status`.)*

The authoritative compiler image is **2,020 bytes**, program root `097da62f7ba9832620f5d202297fc522783ed5b4c9e68f8da6b77515b185164d`, entry function `4300342f92f9ba32bcefbb45af4aad117a3bbf3699bd66266b25cefdc874b6fc`, and SHA-256 `05eb15404836e9f77b2f2931489859c43c0f75dcb00c891504e9ddcdd427cd07`. Generation 0, generation 1, and generation 2 are byte-identical with BLAKE3-256 `6340c903f5da3e8aaf4d8ae886694a0d858687fc5c5520662a018518693f4788`. Four independent function-CID generation vectors match **4/4**.

The immutable seed runtime is **46,255 bytes**, SHA-256 `4e0c64d6f360359cc263c39817ec8cbe4cc3069edf20823755755c4d2707fe52`, BLAKE3-256 `eb8157fd2a00fcca5666ea574b7641b4adcb43382f5fbb60f8addead5f04b7b6`. It reconstructs the compiler byte-identically with repository `PYTHONPATH` removed. The seed internally contains Python modules and requires a Python interpreter; this is an immutable-seed B6 boundary, not an implementation-language-elimination or diverse-trust claim. Evidence JSON is **3,240 bytes**, SHA-256 `36c2a9a57aea432250ff7a1595e19535ed1d37f2aa7588cd4edd1f01710c6dfa`.

The compiler image, seed runtime, and evidence JSON were generated twice after the final evidence-label correction and matched byte-for-byte. No self-build wall time, native code speed, throughput, latency, memory footprint, or diverse-double-compilation result is inferred from these numbers. Legacy x86-64, AArch64, WebAssembly, and accelerator lowerers are explicitly outside the B5/B6 closure target.

The final M14 `SOURCE_DATE_EPOCH=946684800` wheel built twice and matched byte-for-byte: **117,715 bytes**, SHA-256 `fa4add6e966ca09fe5df6c02043e91d333f0726ec92f681a03bf7251e4a4a34e`. This is packaging/reproducibility evidence only.
### Android libxposed API-102 structural evidence — non-runtime

The Android/libxposed structural evidence suite records deterministic generated DEX/APK shape and MUST NOT be interpreted as runtime framework validation. Current bounded evidence includes direct service wrappers, capability-gated remote preferences/files, deoptimization, retained manual unhook, and stable-ID guarded hot reload with host-owned target-ClassLoader saved-state transfer. `android_libxposed_hot_reload_evidence.json` currently records a **34,347-byte** deterministic APK and **2,920-byte** generated module DEX. Initial install contains API-102 `HookBuilder.setId("xax.primary")` and stores the package-ready ClassLoader. `onHotReloading` is **11 code units** with a missing-loader rejection branch plus one `setSavedInstanceState`; `onHotReloaded` is **51 code units**, restores that loader, then uses explicit saved-state, empty-transfer, and ID-mismatch guards before one `HookHandle.replaceHook`. The Hooker/interceptor DEX is byte-identical to the retained non-hot-reload baseline. All runtime fields in that evidence remain `UNEXECUTED`.

### Compiler-latency fast paths — 2026-10-02 (timed, host-local)

Host: Windows 11 x86-64, CPython 3.12.10, bytecode cache enabled. "Before" = the pre-change tree with only the `AARCH64_GENERAL_OPERATIONS` import-order fix applied. Medians of 5–7 runs; the global graph-parse memo is cleared before every sample (cold). Reproduce the scaling rows with `python -m benchmarks.bench_compile_scaling 10 100 1000`.

| Measurement | Before | After |
|---|---:|---:|
| verify, n=1000 straight-line nodes | 104.7 ms | 43.8 ms |
| x86-64 compile (verify+lower), n=1000 | 214.0 ms | 64.0 ms |
| AArch64 compile (verify+lower), n=1000 | 227.8 ms | 62.0 ms |
| x86-64 compile, n=10 | 7.5 ms | 2.8 ms |
| canonical store write, n=1000 | 31.7 ms | 9.5 ms |
| M14 recursive self-build (B2–B4 evidence path) | 264.4 ms | 80.1 ms |
| workspace one-node commit, 170,031-byte store | 2,164 ms | 15.9 ms |
| workspace open (full verification), same store | 1,884 ms | 552 ms |
| traced peak allocation, x86-64 compile n=1000 | 1,052 KiB | 1,028 KiB |
| `import xax_compiler` (cumulative) | 89.8 ms | 91.2 ms (noise) |
| full unittest discovery | 90.6 s | 45.0 s |

Generated x86-64/AArch64 code is byte-identical before/after; M14 compiler root, generation digests, equivalence vectors, and fixed point are unchanged. Mechanisms: `StoreReader.get` decodes and CID-checks each record once; `_parse_graph` is memoized by graph CID with dependency-resolve replay (falling back to an uncached parse on any replay failure so diagnostics stay exact); `Cursor.uleb` checks minimality without re-encoding; BLAKE3 compression uses inlined local-word rounds (official vectors pass); objects created or decoded by the compiler carry a non-copyable CID-checked flag; and `StoreReader.from_objects` validates contents eagerly but emits canonical bytes and the container digest only when `.data` is read. Remaining measured bottleneck: pure-Python BLAKE3 is ~40% of cold verification.

### 15. Universal-replacement benchmarks

Replacement level R4 (`XAX_SPEC.md` §21.2) is earned only through this section.

#### 15.0 Multi-language runtime rule (normative, ADR-147, ADR-207)

For each CPU/native runtime benchmark used to judge performance:

- benchmark XAX, an optimized C or C++ baseline, and at least one additional relevant language/toolchain outside C/C++ (Rust, Zig, Fortran, or another established implementation of the workload);
- run all implementations with identical observable semantics, inputs, hardware, OS conditions, measurement harness, warmup policy, and repetition policy; the Linux harness (`compiler/benchmarks/linux_harness.py`) interleaves repetitions, each round running every arm once with the order rotating by one;
- the reference is the fastest valid **non-XAX** implementation by median execution time; the XAX ratio is XAX's median divided by that competitor's median (XAX is never in the denominator). R4 needs a ratio ≤ 0.9999× (strictly below preferred), compared unrounded, and a one-sided Mann–Whitney test on the raw samples of XAX and that competitor with p < 0.05, so a margin inside measurement noise withholds R4. Above 0.9999× the target is unmet: profile, optimize, and rerun the full comparison; never weaken the workload or remove a faster valid competitor. The former 1.05×/1.10× bands (ADR-147) confer no level (ADR-207);
- workload roles (ADR-430, in the validator since 2026-12-16): each cited workload has a null arm (the shell without the workload's work) and a role derived from the baselines alone: *leadership* when the fastest competitor's own time over the null arm is at least 50% of its median and significant, else *parity*. Leadership takes the R4 verdict above; parity needs only that no competitor is significantly faster than XAX. A row's R4 needs one leadership workload and every cited workload passing. Workloads, arms, samples and the one cited XAX arm are declared here before the cited run; verdicts hold per device and samples are never pooled across devices;
- record memory footprint and binary size for every arm and disclose tradeoffs; neither is claimed superior without evidence;
- after performance-relevant compiler or backend changes, rerun the multi-language comparison instead of relying on earlier, published, or cross-machine results.

Each implementation may choose its own data representation for the same observable contract (idiomatic for its language); diagnostic arms that restate another language's representation are not baselines. Evidence JSON records `time_ratio_vs_fastest` (legacy, against the fastest arm of all), `time_ratio_vs_fastest_competitor` (ADR-207), and an informational `performance_class` for every XAX arm; the validator checks each published ratio at the precision it was stored with. Results before ADR-147 (§15.1–15.13) compare against C only and are historical. Since ADR-177 every arm also records its raw `wall_seconds_samples`, and the matrix validator recomputes medians, the fastest arm, the published ratios, and the baseline policy from them; summary statistics alone (median/min/stdev) do not support MEASURED performance or an R4 verdict.

**Workloads.** The U1 workloads (`XAX_IMPLEMENTATION_ROADMAP.md`): hosted native application, bare-metal program, WebAssembly/WASI or browser application, Android application, accelerator workload; later, representative per-domain workloads (server, database, compiler, game loop, HPC kernel, AI runtime operator) as the matrix grows. Workload definitions are fixed before XAX results are seen and are not tuned to favor XAX.

**Baselines.** The platform's established toolchains at stated versions and settings: optimized C/C++ (Clang/GCC/MSVC), Rust, platform-native compilers (Kotlin/Java for Android/JVM, C# for CLR, Swift for Apple), Emscripten/wasi-sdk or Rust for WebAssembly, vendor GPU toolchains, and hand-written assembly where a credible implementation exists (§4.4). "Faster than assembly" is never claimed universally; the objective is minimum selected target cost subject to exact semantics.

**Record per result.** Exact hardware; OS/build; compiler/toolchain versions and flags; optimization/build policy; workload and input; warmup; repetitions; median, p95/p99 where meaningful, and dispersion (MAD/IQR); binary size; peak memory; execution time; startup where relevant; generated instruction/code properties when useful; platform-required runtime and generated adapters. Unavailable baselines are recorded as unavailable with the reason; they are never estimated.


**Current status.** `compiler/benchmarks/windows_pe_hosted_evidence.json` is EXECUTED evidence for the hosted Windows PE fixture (current fixture: 2,560-byte executable, 1,269 code bytes after the PE register path (2,181 before), eight kernel32 imports, heap-array round trip and function-pointer dispatch table; 20/20 runs; process wall time includes CreateProcess and pipe overhead). `compiler/benchmarks/wasi_command_evidence.json` is EXECUTED evidence for the WASI command module (635 bytes, stdout via `fd_write`, Node v26.7.0, 10/10 runs). It is not an R4 result: no C/Rust baseline toolchain exists on the measuring host and the code is from the spill-every-value frame lowering. `compiler/benchmarks/windows_c_reference/hosted.c` is the fixed semantic twin for the baseline run. `compiler/benchmarks/x86_register_path_evidence.json` is MEASURED intra-XAX evidence: the register path runs `sum_to(200,000,000)` 8.02x faster than the frame path (92.1 vs 738.7 ms median, 7 runs); it is not a cross-toolchain claim.

#### 15.0a JVM runtime rule (normative, ADR-157)

A JVM performance comparison applies §15.0 with the platform's own compilers as the baselines: a Java twin built by `javac` and a Kotlin twin built by `kotlinc`, each written the way a programmer of that language would write it, and run the same way as the XAX artifact (`java -jar`, the same HotSpot, flags, input, interleaving, warmup, and repetitions). R4 needs XAX's median ≤ 0.9999× the faster of the `javac` and `kotlinc` medians with a significant advantage, as in §15.0 (ADR-207). Each arm deploys as its toolchain builds it, so the Kotlin JAR carries the Kotlin runtime (`-include-runtime`). Program class bytes, JAR bytes, and peak RSS are recorded for every arm, and a code-size or memory gap is stated in the row's blockers. Evidence JSON has a `results` map with `javac*` and `kotlinc*` arms; `xax_replacement.py` rejects a competitive JVM verdict without both.

#### 15.0b Android application leadership workload: `jsonmin` in an APK (declared 2026-11-27, ADR-430, ADR-431)

Declared before any cited run (ADR-430 (5)); the role is derived again from the cited samples.

- **Workload.** `jsonmin` (`benchmarks/jsonmin.py`'s contract) over `benchmark_document(8 MiB, seed=125)`
  (8,390,986 bytes), stored uncompressed as `assets/input.json` in every arm's APK. A run counts only when its output
  is the reference (4,308,036 bytes, SHA-256 `7705cd8a…`). Declared role: leadership.
- **Shell (measurement apparatus, the same for every arm).** One Activity, built by `javac` and `d8`, reads the asset
  before the timer. For a managed arm it redirects `System.in` and `System.out` to memory; for a native arm it writes
  the asset to a cache file and `dup2`s it onto fd 0 and an output file onto fd 1. It then reads `System.nanoTime`,
  calls the arm's program body on the UI thread, and stops the timer in a shutdown hook that `System.exit` runs; the
  hook logs the time and the output's digest.
- **Arms.**
  - `xax`, the one cited XAX arm: XAX's AArch64 code as the APK's JNI library (`Java_xax_bench_Native_run`, bionic
    `read`, `write`, `mmap`, `munmap`), built by the production compiler of release 0045 or later (ADR-431 (3));
  - `clang_ndk`: `jsonmin_c/jsonmin.c` with `-Dmain=jsonmin_main`, NDK `aarch64-linux-android28-clang -O2 -fPIC -shared`,
    called through a two-line JNI wrapper;
  - `java_d8`: the §15.0a Java twin in package `xax.bench`, `javac --release 11`, `d8 --release --min-api 28`;
  - `kotlin_r8`: the §15.0a Kotlin twin in package `xax.bench`, `kotlinc`, then R8 `--release` over the program and
    `kotlin-stdlib`;
  - `null`: the shell whose body is `System.exit(0)`.
- **Protocol.** Every arm installed side by side and compiled with `cmd package compile -f -m speed`, three warm-up
  launches per arm. Six blocks, each a fresh install of every arm (install order rotating), of 50 rounds; each round
  launches every arm once, the order rotating by one: force-stop, start, wait 2.5 s, take the first log line,
  force-stop (Android relaunches an Activity whose process exited). 300 samples per arm per device.
- **Devices.** Pixel 8 Pro (husky, Android 17) and Pixel (sailfish, LineageOS 15), each run its own evidence file and
  verdict, never pooled. The phone is charging with the screen held on, idle apart from the run; governor, battery and
  temperatures are recorded before and after each block.
- **Host logic.** The on-device loop is POSIX `sh` and the shell is Java: an XAX host program cannot start processes
  (its host functions are open, read, write, close and exit), and both are apparatus shared by every arm, not arms.

Exploratory runs (2026-11-27, not cited): `compiler/benchmarks/android_jsonmin_app_exploratory_pixel1_2026-11-27.json`.

#### 15.0c Android parity workload: counter cold start with a null arm (declared 2026-11-27, ADR-430)

Declared before the cited runs (ADR-430 (5)).

- **Workload and arms.** §15.34's counter cold start (median `TotalTime` of `am start -W`): `xax`, the one cited XAX
  arm (`compiler/benchmarks/android_counter_activity.apk`, unchanged), `clang_ndk_java`, `java_d8` and `kotlin_r8`
  (§15.34's twins), and `null` (`compiler/benchmarks/android_counter_null_twin/`: the same Activity showing a fixed
  `0`, no state file, no listener; `javac` and `d8` like the Java twin, installed as `xax.counter.null`). Declared
  role: parity.
- **Protocol.** `bench_android_counter_twin.measure_device` unchanged, one block per process (a failed
  `dumpsys meminfo` loses only that block, which is rerun); six blocks of 15 rounds, a fresh install of every arm
  per block with the install order rotated by one per block; 90 samples per arm per device.
- **Devices.** Pixel 8 Pro and Pixel (sailfish), one evidence file and verdict each; phone state as §15.0b.
- **Evidence fields read by the ADR-430 verdict** (this workload and §15.0b): `results.<arm>.wall_seconds_samples`
  (seconds), an arm named `null`, `role` (`leadership` or `parity`), `r4_device` (the device's name), and `host`.

#### 15.0d Null-arm re-measurement of the R4 evidence the R6 rows cite (declared 2026-12-16, ADR-430, OI-70 N6)

Declared before the cited runs (ADR-430 (5)). The owner's N6 decision (OI-70) re-measures, with a null arm, every file
the three R6 rows cite for R4, so that ADR-430 can decide those rows. The cited files stay as they are; each run below
writes a new file, named here.

- **Workloads, inputs and arms.** Each file's own workload, input, baselines, flags and harness, unchanged, plus a null
  arm. The one cited XAX arm of every workload is `xax`. `chains` also times its diagnostic XAX arms (`xax-link`,
  `xax-pointer`, `xax-soa`); they are not cited, but the verdict counts every arm named `xax…`, so Holm's correction
  covers them.
  | Cited file | Harness | New file | Rounds |
  |---|---|---|---|
  | `u1_linux_filestat_evidence.json` | `linux_filestat.py` | `u1_linux_filestat_null_2026-12-16.json` | 3 warm-up, 31 timed |
  | `oi37_chains_evidence.json` | `linux_chains.py` | `oi37_chains_null_2026-12-16.json` | 3 warm-up, 31 timed |
  | `jsonmin_evidence.json` | `jsonmin.py` | `jsonmin_null_2026-12-16.json` | 2 warm-up, 31 timed |
  | `android_jsonmin_evidence.json` | `android_jsonmin.py` | `android_jsonmin_null_pixel8pro_2026-12-16.json` | 3 warm-up, 101 timed |
  | `android_jsonmin_pixel1_evidence.json` | `android_jsonmin.py` | `android_jsonmin_null_pixel1_2026-12-16.json` | 3 warm-up, 101 timed |
  | `jvm_jsonmin_evidence.json` | `bench_jvm_jsonmin.py` at `591da7a^` | `jvm_jsonmin_null_2026-12-16.json` | 2 warm-up, 31 timed |
- **Null arms (ADR-430 (1)).** The same shell with no work, timed by the same timer in the same interleaved rounds and
  never checked against the output:
  - native: `benchmarks/null_c/null.c` (`int main(void) { return 0; }`), built like the static C baseline (`gcc -O2
    -static`; on Android, NDK `aarch64-linux-android28-clang -O2 -static`), run by `runner.c` with the same stdin and,
    on Android, the same `taskset` mask;
  - JVM: a class whose `main` returns at once, built by `javac --release 17` and run as `java -jar` on a fresh JVM.
- **Declared role: leadership, for all six.** For the JVM, an exploratory run on the Linux host below with the
  baselines and the null arm only (no XAX arm, not cited) gave medians javac 118.0 ms, kotlinc 130.9 ms, null 36.1 ms.
  The native workloads take tens of milliseconds against one process start.
- **Hosts, each its own verdict, never pooled (ADR-430 (6)).**
  - Linux x86-64 and JVM: WSL 2 (kernel 6.18.58.1-microsoft-standard-WSL2, Ubuntu 24.04) on an AMD Ryzen 9 5900HS,
    16 logical CPUs, Windows 11; gcc 13.3.0, clang 18.1.3, rustc 1.97.0, OpenJDK 21.0.13.1, kotlinc 2.3.10. It is a
    virtual machine on real hardware, as the cited files' cloud host was, and a different machine from it.
  - Pixel 8 Pro (husky, Android 17), mask `100`; Pixel (sailfish, LineageOS 15), mask `8`; NDK 28.2.13676358.
- **XAX artifacts.** Built by each harness as for the cited file. Each new file records its artifact's SHA-256; a
  different artifact from the cited file's is stated with the result.
- **Fields the verdict reads.** As §15.0c: `results.<arm>.wall_seconds_samples`, the `null` arm, `role`, `r4_device`
  and `host`. The harnesses write the samples; `role` and `r4_device` are added to each file after its run, from
  this declaration.
- **Harness logic.** `linux_harness.py`, `android_jsonmin.py` and the JVM harness stay in Python: they start and time
  processes, which an XAX host program cannot do (§15.0b "Host logic"). The JVM harness was deleted from the
  repository (`591da7a`) and runs from that history.

#### 15.0e WebAssembly/WASI application leadership workload: `jsonmin` (declared 2026-12-24, issue #299; NOT RUN)

**Result:** [§15.49](#1549-results-of-the-chains-wasi-browser-and-gpu-runs-measured-2026-12-24-issues-298-299-300-and-301).

Declared before any cited run (ADR-430 (5)). No benchmark run has been made, and the `wasm32-wasi` row claims
nothing from this section. The XAX arm builds with a driver that has [ADR-519](XAX_DECISIONS.md)'s lowerings.

- **Workload.** `benchmarks/jsonmin.py`'s contract over `benchmark_document(8 MiB, seed=125)` on standard input, the
  Linux x86-64 row's leadership workload (§15.12). Every arm's output must equal `reference_jsonmin`.
- **Arms.** Each is one `wasm32` WASI preview 1 command module:
  - `xax`: the `jsonmin` graph for `wasm32-wasi-v1`, from
    [`wasm-jsonmin.xax`](compiler/bootstrap/evolution/native/0060/README.md#wasm-jsonmin-jsonmin-on-wasi-adr-519-issue-299);
  - `clang_wasi`: `benchmarks/jsonmin_c/jsonmin.c`, wasi-sdk `clang --target=wasm32-wasip1 -O2`;
  - `rustc_wasi`: a Rust twin of `jsonmin.c`, `rustc -C opt-level=3 --target wasm32-wasip1`, in
    `benchmarks/jsonmin_rs/jsonmin.rs` (a baseline arm that must be in Rust);
  - `null`: `benchmarks/null_c/null.c` built as `clang_wasi` (ADR-430 (1)).
- **Host and runtime.** The owner's Windows x86-64 PC, one stated Node version and its `node:wasi`. Every arm starts
  a fresh `node` process with the same runner, input file and flags. The versions of Node, wasi-sdk and `rustc` are
  recorded. The flags are `--no-turbo-fast-api-calls` (Node 22.24's `node:wasi` can crash when a garbage
  collection starts inside its fast `fd_write` call) and `--stack-size=2000` (the XAX module's recursion needs it past a nesting of a few hundred).
- **Harness** (added 2026-12-24, before any cited run). `compiler/benchmarks/wasi_jsonmin.js`, one file for Node with
  no packages. It is JavaScript because `node:wasi` is the runtime under test and an XAX host program cannot start
  processes (§15.0b "Host logic"). It times each process from its start to its exit, checks the exit status and the
  output's digest after every sample, and ends without evidence on a mismatch. The process reports its own peak
  working set. EXECUTED 2026-12-24 on a 64 KiB document, one round, not timing evidence: all arms pass, and a wrong
  reference output ends the run.
- **Metrics.** Wall time of the process (raw `wall_seconds_samples`), peak working set of the `node` process, and
  module size in bytes.
- **Protocol and verdict.** As the Linux row (§15.0d): 2 warm-up and 31 timed rounds, arms interleaved, role
  `leadership`, `r4_device` the PC's name, two runs into two evidence files, the ADR-430 verdict of `compiler/bootstrap/verdict-tool`. Memory and size
  gaps are stated in the row's blockers.
- **Commands** (`cmd`, from the repository root; `xaxc` is a driver with ADR-519's lowerings). `doc.json` is
  `benchmark_document(8 << 20)` and `doc.out` its `reference_jsonmin` output. The row claims only what both runs give:

```bat
set OUT=%TEMP%\wasi-jsonmin
mkdir %OUT%
xaxc build compiler\bootstrap\evolution\native\0060\wasm-jsonmin.xax %OUT%\xax.wasm %OUT%\xax.provenance
wasi-sdk\bin\clang.exe --target=wasm32-wasip1 -O2 -Wl,--strip-all -o %OUT%\clang_wasi.wasm compiler\benchmarks\jsonmin_c\jsonmin.c
wasi-sdk\bin\clang.exe --target=wasm32-wasip1 -O2 -Wl,--strip-all -o %OUT%\null.wasm compiler\benchmarks\null_c\null.c
rustc -C opt-level=3 -C strip=symbols --target wasm32-wasip1 -o %OUT%\rustc_wasi.wasm compiler\benchmarks\jsonmin_rs\jsonmin.rs
node compiler\benchmarks\wasi_jsonmin.js %OUT% %OUT%\doc.json %OUT%\doc.out compiler\benchmarks\wasi_jsonmin_evidence.json
node compiler\benchmarks\wasi_jsonmin.js %OUT% %OUT%\doc.json %OUT%\doc.out compiler\benchmarks\wasi_jsonmin_evidence_run2.json
```

#### 15.0f Browser application leadership workload: `jsonmin` in a page (declared 2026-12-24, issue #300; NOT RUN)

**Result:** [§15.49](#1549-results-of-the-chains-wasi-browser-and-gpu-runs-measured-2026-12-24-issues-298-299-300-and-301).

Declared before any cited run (ADR-430 (5)). No timed run has been made, and the `browser-web` row claims nothing from
this section. Why the program has this form:
[ADR-522](XAX_DECISIONS.md#adr-522--the-browser-form-of-jsonmin-is-a-page-that-runs-in-_start-over-the-bodys-text-issue-300-release-0060-2026-12-24).

- **Workload.** `benchmarks/jsonmin.py`'s contract over `benchmark_document(8 MiB, seed=125)` (8,390,986 bytes, ASCII),
  placed as the body's text before the page's scripts run. A sample counts only when the body's text afterwards is the
  reference output (4,308,036 bytes, SHA-256 `7705cd8a…`). Declared role: leadership.
- **Arms.** Each is one page plus the files it loads. The names are the evidence file's keys; the verdict tool takes a
  C-family baseline by its `clang` prefix.
  - `xax`, the one cited XAX arm: `page.html` from
    [`web-jsonmin.xax`](compiler/bootstrap/evolution/native/0060/README.md#web-jsonmin-jsonmin-as-a-browser-page-adr-522-issue-300),
    built by a driver with ADR-519's lowerings;
  - `clang_emscripten`: `benchmarks/jsonmin_c/jsonmin_page.c` and `jsonmin_page.html`, `emcc -O2
    -sALLOW_MEMORY_GROWTH` (without growth the two 16 MiB buffers cannot be allocated);
  - `rustc_wasm_bindgen`: `benchmarks/jsonmin_rs/page.rs` and `page.html`, `cargo build --release --locked` for
    `wasm32-unknown-unknown` (`opt-level=3`, `lto`, `codegen-units=1`, `panic=abort`), `wasm-bindgen --target web`,
    then `wasm-opt -O`, which `wasm-pack` also runs in a release build;
  - `null`: `jsonmin_page.c` built as `clang_emscripten` with `-DJSONMIN_NULL`: the same page and runtime, which write
    a fixed `0` and do none of the workload (ADR-430 (1)).
- **Host.** The owner's Windows 11 x86-64 PC, one stated Chrome version, headless (`--headless=new`), no other flag
  that changes the engine (default stack, default tiering). Every sample starts a new browser process with an empty
  profile, so no compiled code is cached from an earlier sample. The harness serves each arm's files from `127.0.0.1`
  with `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Embedder-Policy: require-corp` (for the finer
  `performance.now`) and `Cache-Control: no-store`.
- **Timing, the same in every arm.** A script injected before the page's own scripts places the document when
  `readyState` becomes `interactive`, wraps `WebAssembly.instantiate` and `WebAssembly.instantiateStreaming`, and wraps
  the body's `textContent` setter. It takes `performance.now` at the call of either instantiation function (`t0`), at
  its resolution (`t1`) and at the return of the page's write of the body's text (`t2`).

  | Field | Value | Holds |
  |---|---|---|
  | `wall_seconds_samples` (cited) | `t2 - t1` | runtime start, memory growth, reading the text, parsing, writing the result into the DOM (no layout or paint) |
  | `instantiate_seconds_samples` | `t1 - t0` | compilation and instantiation; `xax` compiles bytes already in the page, the others compile while they fetch |
  | `page_seconds_samples` | `t2` minus the placing of the document | also script loading and `xax`'s base64 decoding |

- **Protocol.** 2 warm-up and 31 timed rounds; each round runs every arm once, the order rotating by one.
- **Memory and size.** `memory_bytes`: the length of the module's linear memory after the write. `module_bytes`: the
  `.wasm` module (for `xax`, the decoded base64). `page_bytes`: all files the page loads. The renderer's working set and
  the JavaScript heap are not measured.
- **Verdict.** ADR-430 by `compiler/bootstrap/verdict-tool`: `results.<arm>.wall_seconds_samples`, the `null` arm,
  `role`, `r4_device` (the PC's name) and `host` (Windows build, CPU, Chrome version). The verdict holds for this PC and
  browser only. Memory and size gaps are stated in the row's blockers.
- **Evidence files.** `compiler/benchmarks/web_jsonmin_evidence.json` and `web_jsonmin_evidence_run2.json`, with the SHA-256 of every served file; the
  tool versions are recorded with the result.
- **Differences between arms, not removed.** `xax` is one HTML file with the module in base64 and compiles it from
  bytes; the others fetch separate files and use streaming compilation, so `instantiate_seconds_samples` and
  `page_seconds_samples` are not like for like. The wasm-bindgen glue decodes the result with `ignoreBOM` and `fatal`,
  the other three arms' glue with `TextDecoder`'s defaults. `xax` and the C arm reserve both 16 MiB buffers before they
  read; the Rust arm copies the text first and reserves its output while parsing. All of this lies inside the cited
  interval except where stated.
- **Harness.** `compiler/benchmarks/web_jsonmin.js`, one file for Node with no packages: the server, the
  DevTools-protocol client that starts and closes Chrome, the injected script above, the arm rotation, the output check
  and the evidence writer. It is JavaScript because only a script can instrument a page, and an XAX host program cannot
  start a browser (§15.0b "Host logic"). A wrong output, an exception or a page without cross-origin isolation ends the
  run without evidence. EXECUTED 2026-12-24 on a 64 KiB document, one round, not timing evidence: all arms pass, and a
  wrong reference output ends the run.
- **Build commands** (`cmd`, from the repository root; `xaxc` is a driver with ADR-519's lowerings; `emsdk_env.bat`
  puts `emcc` on the path, and `wasm-opt` is in `emsdk\upstream\bin`):

```bat
set OUT=%TEMP%\web-jsonmin
mkdir %OUT%\xax %OUT%\em %OUT%\null
xaxc build compiler\bootstrap\evolution\native\0060\web-jsonmin.xax %OUT%\xax\page.html %OUT%\xax.provenance
call emcc -O2 -sALLOW_MEMORY_GROWTH compiler\benchmarks\jsonmin_c\jsonmin_page.c -o %OUT%\em\jsonmin_em.js
copy compiler\benchmarks\jsonmin_c\jsonmin_page.html %OUT%\em\page.html
call emcc -O2 -sALLOW_MEMORY_GROWTH -DJSONMIN_NULL compiler\benchmarks\jsonmin_c\jsonmin_page.c -o %OUT%\null\jsonmin_em.js
copy compiler\benchmarks\jsonmin_c\jsonmin_page.html %OUT%\null\page.html
cargo build --release --locked --target wasm32-unknown-unknown --manifest-path compiler\benchmarks\jsonmin_rs\Cargo.toml --target-dir %OUT%\target
wasm-bindgen --target web --no-typescript --out-dir %OUT%\rs %OUT%\target\wasm32-unknown-unknown\release\jsonmin_page.wasm
wasm-opt -O --strip-debug --strip-producers %OUT%\rs\jsonmin_page_bg.wasm -o %OUT%\rs\jsonmin_page_bg.wasm
copy compiler\benchmarks\jsonmin_rs\page.html %OUT%\rs\page.html
```

- **Run command**, twice into two evidence files, each its own verdict; the row claims only what both give. `doc.json`
  is `benchmark_document(8 << 20)` and `doc.out` its `reference_jsonmin` output:

```bat
set CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe
node compiler\benchmarks\web_jsonmin.js %OUT% %OUT%\doc.json %OUT%\doc.out compiler\benchmarks\web_jsonmin_evidence.json
node compiler\benchmarks\web_jsonmin.js %OUT% %OUT%\doc.json %OUT%\doc.out compiler\benchmarks\web_jsonmin_evidence_run2.json
```

- **NOT RUN.** Every timed run; Firefox, Safari and mobile browsers; hosts other than the PC above.

#### 15.0g GPU fingerprint kernel: XAX against glslang and DXC on two devices (declared 2026-12-24, issue #301; NOT RUN)

**Result:** [§15.49](#1549-results-of-the-chains-wasi-browser-and-gpu-runs-measured-2026-12-24-issues-298-299-300-and-301).

Declared before any cited run (ADR-430 (5)). No timed run has been made, and the `gpu-spirv-cuda-metal-dxil` row claims
nothing from this section. The hosts were run for correctness only; no timestamp value from those runs is reported or
was used to choose anything here.

- **Workload.** The record-fingerprint kernel of
  [`hash_records.batch`](compiler/benchmarks/vulkan_gpu/hash_records.batch): 16,384 records of 16 32-bit words
  (1,048,576 input bytes, the LCG of the [host README](compiler/benchmarks/vulkan_gpu/README.md)), one invocation per
  record, 256 workgroups of 64, 65,536 output bytes. Declared role: **leadership**. The kernel arms do 262,144 loads and
  rotate/multiply/add steps in each dispatch and the null arm does none of them, so generated code is what the
  timestamps are meant to hold. `xax_verdict` derives the role from the samples; if it rejects the declaration, that is
  the recorded result, and the declaration is not changed after a run.
- **Arms.** Five SPIR-V 1.3 modules in one host process, with one descriptor layout (bindings 0 input, 1 output, 2
  status; a 4-byte push constant holding the launch count):

  | Arm | Module |
  |---|---|
  | `xax` | `hash_records.batch` on `kernel_base_request.xax`, built by a driver with ADR-515 |
  | `c-glslang` | `hash_records.comp`, `glslang -V --target-env vulkan1.1` |
  | `c-glslang_opt` | the `c-glslang` module through `spirv-opt -O --target-env=vulkan1.1` |
  | `dxc` | `hash_records.hlsl`, `dxc -spirv -T cs_6_0 -E main -O3 -fspv-target-env=vulkan1.1` |
  | `null` | `null_kernel.batch` on the same base, built as `xax`: the adapter and no work (ADR-430 (1)) |

  The names are the evidence keys. The verdict tool applies the baseline policy of §15.0 and takes a C-family arm by
  prefix, so the two GLSL arms carry `c-`; `dxc` is the arm outside that family.
- **Differences between arms, not removed.** `xax` checks every load and store against the view's length and records a
  failed check or a division trap in binding 2 (ADR-124); the twins check nothing and leave binding 2 unused. All four
  kernel arms stop invocations at or past the launch count. The XAX loop also carries ADR-515's guard selection.
- **Devices.** The owner's Windows 11 PC, one verdict per device, never pooled (ADR-430 (6)): the NVIDIA GeForce RTX
  3060 Laptop GPU (the device issue #301 names) and the AMD Radeon integrated GPU. All buffers use the first
  `DEVICE_LOCAL | HOST_VISIBLE | HOST_COHERENT` memory type, on both devices.
- **Host.** [`vkbench.batch`](compiler/benchmarks/vulkan_gpu/vkbench.batch), an XAX program. One command buffer for each
  rotation of the five arms is recorded once; each round submits one command buffer, waits for the queue to be idle and
  reads its ten timestamps. 256 warm-up rounds, then 31 timed rounds; round `k` runs arm `(slot + k) mod 5` in slot
  `slot`, so the order rotates by one each round.
- **What a sample covers.** A compute-to-compute memory barrier, then `vkCmdWriteTimestamp` at the compute-shader stage,
  `vkCmdDispatch`, and a second write at the same stage; the sample is their difference, masked to
  `timestampValidBits`, times `timestampPeriod`. It holds the launch and execution of one dispatch. It does not hold
  pipeline creation, command recording, submission, the barrier to the host or the copy of the results.
- **Correctness.** After the last round the host compares every arm's output with its own CPU computation of the kernel
  (the `null` arm's output must be untouched) and every status word with 0, and exits 7 on a difference. A run with a
  nonzero exit status is invalid, is reported, and is run again whole.
- **Protocol and verdict.** Each device is run twice (two processes), into two evidence files. `xax_verdict`
  (`compiler/bootstrap/verdict-tool`) applies ADR-430 to each file: `xax` passes leadership when its median is at most
  0.9999x the fastest of `c-glslang`, `c-glslang_opt` and `dxc` and a one-sided Mann-Whitney test gives p < 0.05. A
  device passes only when both its runs pass. No sample or arm is dropped, and no run is repeated to change a verdict.
- **Recorded with the result.** The SHA-256 of the compiler, the host executables and the five modules; the tool
  versions; the Vulkan driver versions; the power plan, mains power and background load. The run is made on an otherwise
  idle PC on mains power, with implicit Vulkan layers (overlay and capture hooks) disabled.
- **Evidence files.** `compiler/benchmarks/vulkan_gpu_fingerprint_<rtx3060|radeon>_run<1|2>.json`:
  `results.<arm>.wall_seconds_samples` (31 timestamp differences in seconds), the raw tick pairs, `role`, `r4_device`,
  `host`. The conversion from the host's report
  ([layout](compiler/benchmarks/vulkan_gpu/README.md#vkbench-the-timing-host-xax_benchmarksmd-150g)) to JSON is a
  one-off command.
- **Limits.** One integer kernel of one size. The GPU clocks are not locked, and the GPU is idle between rounds while
  the host reads the timestamps. The output check sees each arm's buffer after its last dispatch, not after each one.
  No validation layer is installed on the PC (NOT RUN). The compiler of the `xax` and `null` arms is a build of the
  release 0060 driver; the pinned 0059 seed still emits the dispatch loop.
- **Commands** (Windows, `cmd.exe`, from `compiler\benchmarks\vulkan_gpu`; `X` is the compiler under test; `glslang`,
  `spirv-opt`, `spirv-val` and `dxc` on the path):

```bat
set X=..\..\..\out\xaxc2.exe
mkdir build
%X% edit kernel_base_request.xax hash_records.batch build\k.xax && %X% verify build\k.xax build\k.rej
%X% resolve build\k.xax build\ks.xax && %X% build build\ks.xax build\xax.spv build\k.prov
%X% edit kernel_base_request.xax null_kernel.batch build\n.xax && %X% verify build\n.xax build\n.rej
%X% resolve build\n.xax build\ns.xax && %X% build build\ns.xax build\null.spv build\n.prov
glslang -V --target-env vulkan1.1 -o build\glslang.spv hash_records.comp
spirv-opt -O --target-env=vulkan1.1 build\glslang.spv -o build\glslang_opt.spv
dxc -spirv -T cs_6_0 -E main -O3 -fspv-target-env=vulkan1.1 -Fo build\dxc.spv hash_records.hlsl
for %m in (xax glslang glslang_opt dxc null) do spirv-val --target-env vulkan1.1 build\%m.spv
copy /b build\xax.spv+build\glslang.spv+build\glslang_opt.spv+build\dxc.spv+build\null.spv build\bundle.bin
%X% edit ..\..\integration\windows_helpers\hash_request.xax vkbench.batch build\h.xax && %X% verify build\h.xax build\h.rej
%X% resolve build\h.xax build\hs.xax && %X% build build\hs.xax build\vkbench0.exe build\h.prov
%X% edit build\h.xax vkbench_device1.batch build\h1.xax && %X% verify build\h1.xax build\h1.rej
%X% resolve build\h1.xax build\h1s.xax && %X% build build\h1s.xax build\vkbench1.exe build\h1.prov
%X% resolve ..\..\bootstrap\verdict-tool\xax_verdict_windows.xax build\v.xax && %X% build build\v.xax build\xax_verdict.exe build\v.prov
```

- **Timed runs** (the same directory). Device index 0 was the Radeon and index 1 the RTX 3060 on 2026-12-24; each report
  names its device.

```bat
set VK_LOADER_LAYERS_DISABLE=~implicit~
for %r in (1 2) do (build\vkbench1.exe < build\bundle.bin > build\rtx3060_run%r.bin || echo FAILED %r)
for %r in (1 2) do (build\vkbench0.exe < build\bundle.bin > build\radeon_run%r.bin || echo FAILED %r)
```

  Then, after the conversion, for each of the four evidence files:

```bat
build\xax_verdict.exe ..\vulkan_gpu_fingerprint_rtx3060_run1.json build\verdict_rtx3060_run1.txt
```

- **NOT RUN.** Every timed run; PTX, Metal and DXIL; other GPUs, drivers and hosts.

#### 15.1 U1.3 Linux `filestat` (MEASURED, 2026-10-02)

> Historical record. The current Linux x86-64 result is §15.14 (ADR-147/148), which supersedes the ratios and the R4 verdict here.

This is the first cross-toolchain comparison. Source: `compiler/benchmarks/linux_filestat.py` (XAX graph and harness), `compiler/benchmarks/linux_filestat_c/filestat.c` (fixed semantic twin, linked with `-lz`), and `compiler/benchmarks/linux_filestat_c/runner.c` (fork/exec/`wait4` timer). Evidence: `compiler/benchmarks/u1_linux_filestat_evidence.json`.

The workload opens `input.dat`, reads it in 64 KiB chunks into an anonymous `mmap` buffer, and counts bytes, lines, and words. It also computes FNV-1a 64, keeps a 256-entry histogram in a second mapping, and folds each chunk into `libz.so.1` `crc32`. It then writes six decimal fields and exits explicitly. Host: Intel Xeon @ 2.10 GHz, 4 logical CPUs, Linux 6.18.44 x86-64, gcc 13.3.0, clang 18.1.3, zlib 1.3. Input: 32 MiB deterministic text (`shake_256` + 77-symbol alphabet). 3 warmup runs and 31 repetitions per arm; `CLOCK_MONOTONIC` around fork/exec/`wait4`; peak RSS from `ru_maxrss`. All arms produce identical output, and each matches an independent Python reference contract on a 200,003-byte input.

| Arm | Median wall (s) | Stdev (s) | vs gcc -O2 | vs best baseline | Peak RSS (KiB) | File / stripped bytes |
|---|---:|---:|---:|---:|---:|---:|
| clang 18 -O2 (dynamic glibc + libz) | 0.0694 | 0.0090 | 0.64 | 1.00 | 1,860 | 16,352 / 14,576 |
| gcc 13 -O2 (dynamic glibc + libz) | 0.1079 | 0.0136 | 1.00 | 1.55 | 1,792 | 16,256 / 14,472 |
| gcc 13 -O3 | 0.1004 | 0.0069 | 0.93 | 1.45 | 1,800 | 16,256 / 14,472 |
| gcc 13 -O2 -static (+ libz.a) | 0.1040 | 0.0133 | 0.96 | 1.50 | 716 | 798,120 / 718,872 |
| XAX `x86_64-linux-elf-dynexec-v1` | 0.1133 | 0.0242 | 1.05 | 1.63 | 1,184 | 3,560 / 3,560 |

Seven independent 31-repetition runs on this shared host gave XAX/`gcc -O2` 0.95–1.14 and XAX/`clang -O2` 1.41–1.82; the committed JSON is the last written run. **R4 is not met**: `clang -O2` is fastest, and peak memory exceeds the static baseline because the explicitly requested loader maps `libz` and the libc it requires. Binary size is the smallest of all arms. Before the Linux register allocator (ADR-089), the frame path measured 5.9× `gcc -O2` with a 23,472-byte artifact. The remaining gap is attributed to per-block allocation: loop-invariant pointers reload from home slots each iteration, one edge-induced spill, and no unrolling (OI-38).

#### 15.2 OI-37 `chains`: arena + index versus pointer links (MEASURED, 2026-10-02)

Source: `compiler/benchmarks/linux_chains.py`; C twins `linux_filestat_c/chains.c` (pointer links) and `chains_index.c` (diagnostic: XAX's index representation, optionally with XAX-equivalent bounds checks). Evidence: `compiler/benchmarks/oi37_chains_evidence.json`. Same host and method as §15.1 (3 warmup runs, 31 repetitions). Every arm prints `1048576 9437420`, and each matches an independent reference on smaller tables in the test suite.

| Arm | Median wall (s) | Stdev (s) | vs gcc -O2 | Peak RSS (KiB) | File bytes |
|---|---:|---:|---:|---:|---:|
| gcc 13 -O2 (pointer links) | 0.2813 | 0.0605 | 1.00 | 18,272 | 16,096 |
| gcc 13 -O3 | 0.2781 | 0.0796 | 0.99 | 18,272 | 16,096 |
| clang 18 -O2 | 0.3509 | 0.2060 | 1.25 | 18,272 | 16,160 |
| gcc 13 -O2 -static | 0.2678 | 0.0459 | 0.95 | 17,420 | 785,304 |
| diagnostic: gcc -O2, index links | 0.4062 | 0.1110 | 1.42 | 18,272 | 16,104 |
| diagnostic: gcc -O2, index links + checks | 0.5450 | 0.1239 | 1.90 | 18,272 | 16,136 |
| XAX `x86_64-linux-elf-exec-v1` (index links, checked) | 0.9815 | 0.0691 | 3.49 | 16,896 | 1,598 |

Across two runs, the attribution (median ratios within one run) was: index vs pointer 1.44–1.47×, checked vs unchecked index 1.34–1.41×, and XAX vs checked-index C 1.73–1.80×. In total XAX ran 3.49–3.58× `gcc -O2`. Decision: ADR-090. The diagnostic arms are not baselines and are excluded from "best baseline" ratios; their file sizes are unstripped.

#### 15.3 After ADR-091 (OI-38 step 1): `filestat` and `chains` re-measured (MEASURED, 2026-10-02)

Same host, method, and sources as §15.1–15.2; one 31-repetition run each. Outputs are unchanged and validated as before.

`filestat` (`u1_linux_filestat_evidence.json`):

| Arm | Median wall (s) | Stdev (s) | vs gcc -O2 | vs best baseline | Peak RSS (KiB) | File bytes |
|---|---:|---:|---:|---:|---:|---:|
| gcc 13 -O2 | 0.1013 | 0.0119 | 1.00 | 1.57 | 1,792 | 16,256 |
| gcc 13 -O3 | 0.1005 | 0.0045 | 0.99 | 1.56 | 1,792 | 16,256 |
| clang 18 -O2 | 0.0643 | 0.0075 | 0.64 | 1.00 | 1,792 | 16,352 |
| gcc 13 -O2 -static | 0.0974 | 0.0061 | 0.96 | 1.51 | 716 | 798,120 |
| XAX `x86_64-linux-elf-exec-v1` | 0.0948 | 0.0088 | 0.94 | 1.47 | 1,184 | 3,400 |

`chains` (`oi37_chains_evidence.json`):

| Arm | Median wall (s) | Stdev (s) | vs gcc -O2 | vs best baseline | Peak RSS (KiB) | File bytes |
|---|---:|---:|---:|---:|---:|---:|
| gcc 13 -O2 | 0.2418 | 0.0288 | 1.00 | 1.04 | 18,272 | 16,096 |
| gcc 13 -O3 | 0.2328 | 0.0364 | 0.96 | 1.00 | 18,272 | 16,096 |
| clang 18 -O2 | 0.2967 | 0.0848 | 1.23 | 1.27 | 18,272 | 16,160 |
| gcc 13 -O2 -static | 0.2513 | 0.0394 | 1.04 | 1.08 | 17,420 | 785,304 |
| diagnostic: index links | 0.3563 | 0.0554 | 1.39 | — | 18,272 | 16,104 |
| diagnostic: index links + checks | 0.4336 | 0.0484 | 1.69 | — | 18,272 | 16,136 |
| XAX (index links, checked) | 0.4609 | 0.0579 | 1.91 | 1.98 | 16,896 | 1,352 |

The `chains` attribution in this run is index vs pointer 1.47×, checks 1.22×, and XAX vs checked-index C 1.06×. Code generation is no longer the dominant factor (it was 1.73–1.80×, §15.2). **R4 is still not met**: `clang -O2` is 1.47× faster on `filestat`, and pointer-linked C is 1.91× faster on `chains`.

#### 15.4 `chains` with `pointer_rebase` links (ADR-092; MEASURED, 2026-10-02)

Same host and method as §15.1–15.3, one 31-repetition run (this host's stdev is 13–25% of the median). Every arm prints `1048576 9437420`. Diagnostic arms are not baselines.

| Arm | Median wall (s) | Stdev (s) | vs gcc -O2 | Peak RSS (KiB) | File bytes |
|---|---:|---:|---:|---:|---:|
| gcc 13 -O2 (pointer links) | 0.2697 | 0.0349 | 1.00 | 18,272 | 16,096 |
| gcc 13 -O3 | 0.2718 | 0.0693 | 1.01 | 18,272 | 16,096 |
| clang 18 -O2 | 0.3322 | 0.1354 | 1.23 | 18,272 | 16,160 |
| gcc 13 -O2 -static | 0.2948 | 0.0939 | 1.09 | 17,420 | 785,304 |
| diagnostic: pointer links + rebase-equivalent check | 0.4106 | 0.0689 | 1.47 | 18,272 | 16,128 |
| diagnostic: index links | 0.3811 | 0.0739 | 1.37 | 18,272 | 16,104 |
| diagnostic: index links + checks | 0.5615 | 0.1141 | 2.02 | 18,272 | 16,136 |
| XAX, pointer links (`pointer_rebase`) | 0.4411 | 0.0681 | 1.64 | 16,896 | 1,336 |
| XAX, index links (checked) | 0.5382 | 0.0724 | 2.00 | 16,896 | 1,352 |

Attribution in this run: index vs pointer links (C) 1.41×; checks on pointer links (C) 1.52×; checks on index links (C) 1.47×. XAX pointer vs checked-pointer C 1.07×; XAX index vs checked-index C 0.96×. `filestat` in the same session: XAX 0.96× `gcc -O2`, 1.37× `clang -O2`. **R4 is not met.** The remaining `chains` gap is the per-link check, which only check-free reloads (OI-37 typed storage) remove.

#### 15.5 `chains` with record links (ADR-097, OI-41; MEASURED, 2026-10-02)

Same host and method as §15.1–15.4; one 31-repetition run. Every arm prints `1048576 9437420`. Diagnostic arms are not baselines.

| Arm | Median wall (s) | Stdev (s) | vs gcc -O2 | Peak RSS (KiB) | File bytes |
|---|---:|---:|---:|---:|---:|
| gcc 13 -O2 (pointer links) | 0.2326 | 0.0486 | 1.00 | 18,272 | 16,096 |
| gcc 13 -O3 | 0.2414 | 0.0565 | 1.04 | 18,272 | 16,096 |
| clang 18 -O2 | 0.2748 | 0.0538 | 1.18 | 18,272 | 16,160 |
| gcc 13 -O2 -static | 0.2431 | 0.0462 | 1.04 | 17,420 | 785,304 |
| diagnostic: pointers + rebase-equivalent check | 0.3668 | 0.0624 | 1.41 | 18,272 | 16,128 |
| diagnostic: index links | 0.3150 | 0.0500 | 1.21 | 18,272 | 16,104 |
| diagnostic: index links + checks | 0.4017 | 0.0597 | 1.54 | 18,272 | 16,136 |
| XAX, record links (`link_follow`, ADR-097) | 0.2479 | 0.0425 | 1.07 | 16,896 | 1,408 |
| XAX, `pointer_rebase` links | 0.3700 | 0.0645 | 1.59 | 16,896 | 1,472 |
| XAX, index links (checked) | 0.3953 | 0.0243 | 1.70 | 16,896 | 1,496 |

Record links run at 1.066× `gcc -O2` with real pointers. That meets the OI-41 criterion (≤ 1.1×), at the edge of this host's noise (A/B probes measured 1.04–1.12×). Verifier: 3.6 ms for links against 3.5 ms for index links. `filestat` in this session: 0.95× `gcc -O2`, 1.38× `clang -O2`.

#### 15.6 Windows PE hosted fixture: XAX vs MinGW-w64 C, under Wine (MEASURED-UNDER-WINE, 2026-10-02)

| Arm | File bytes | Executable bytes | Median process wall (ms) |
|---|---:|---:|---:|
| XAX `x86_64-windows-pe-v1` | 2,048 | 757 | 2564.19 |
| C, `x86_64-w64-mingw32-gcc (GCC) 13-win32` `-O2`, no CRT | 2,560 | 416 | 2549.87 |

21 runs each, interleaved, under wine-9.0 (Ubuntu 9.0~repack-4build3). Both print `XAX\n` and exit 1339 (59 mod 256). Wall time is Wine start-up. The C code is smaller because gcc folds work XAX performs at run time. Source: `bench_windows_pe_c_wine.py`.

#### 15.7 Android minimal Activity: XAX vs Java + NDK twin, size only (MEASURED, 2026-10-02)

| Arm | APK | DEX | Manifest | Native library | Native code per callback |
|---|---:|---:|---:|---:|---:|
| XAX, format 4 (device-validated) | 35,413 | 2,000 (2 files) | 1,132 | 17,352 | `ret` (4 B) |
| XAX, packed format 5 (ADR-105) | 19,557 | 2,000 (2 files) | 1,132 | 1,496 | `ret` (4 B) |
| Java + NDK twin | 24,792 | 1,708 (1 file) | 1,736 | 3,840 | `ret` (4 B) |

The twin (`benchmarks/android_ndk_twin/`) has the same classes, methods, strings, manifest, and native callbacks. It is built with `javac --release 11` against the API 35 `android.jar`, `d8 --release --min-api 28` (build-tools 36.1.0), NDK r28c `clang -O2 -fPIC -shared -Wl,-z,max-page-size=16384 -Wl,--gc-sections` plus `llvm-strip --strip-unneeded`, and `aapt2 link`. Like the XAX APK, every entry is stored uncompressed, the `.so` is 16 KiB-aligned (`zipalign -P 16`), and the signature is v2-only RSA-2048. `aapt2` reports the same package, SDK, and launchable activity for all three. The twin's library also needs `libc.so` and `libdl.so`; XAX's needs nothing. XAX's DEX is larger because it emits one DEX per class, so a listener-only edit leaves the Activity DEX byte-identical. Native code is equal; the 16-byte symbol size reported for one XAX callback includes 12 bytes of alignment `nop`s. Start-up time and memory need a device. Source: `bench_android_ndk_twin.py`, evidence `android_ndk_twin_evidence.json`.

#### 15.8 JVM: XAX class file vs `javac` on the same HotSpot (ADR-112; MEASURED, 2026-10-03)

> Historical record. The current JVM Collatz result is §15.17 (ADR-157).

Workload: total Collatz steps for every start value 1..1,000,000 (u64; nested loops; data-dependent branch). Result 131,434,424 on both arms. Each repetition is a fresh JVM with default flags; the kernel runs 5 times before the timed call, and only the timed call is measured with `System.nanoTime`. The two arms run interleaved, 7 repetitions each. Host: Intel(R) Xeon(R) Processor @ 2.80GHz, 4 logical CPUs, Linux 6.18.44-fc-v64; openjdk version "21.0.11" 2026-04-21; javac 21.0.11.

| Arm | Class bytes | JAR bytes | Kernel median (ms) | min–max (ms) | Process wall median (s) | Peak RSS (KiB) |
|---|---:|---:|---:|---:|---:|---:|
| XAX `jvm-classfile-v1` | 1,147 | 1,509 | 258.4 | 256.7–273.4 | 1.6325 | 41,020 |
| Java twin, `javac` | 760 | 989 | 248.5 | 244.0–272.1 | 1.5022 | 40,616 |

Ratios XAX / `javac`: kernel time 1.04×, class bytes 1.509×, peak RSS 1.01×. The optimization history on this workload is 1.37× (first lowering), 1.056× (compare/branch fusion), 1.04× (scratch locals), and the class file went from 2,147 to 1,147 bytes. The remaining size gap is uncoalesced block parameters. The twin's loop compare is signed; XAX bits are unsigned, so XAX flips the sign bit before `lcmp`. Process wall time is dominated by JVM start-up and includes the warmup calls. Source: `bench_jvm_twin.py`; raw samples: `jvm_twin_evidence.json`.

#### 15.9 RISC-V RV64IM: XAX raw image vs `clang -O2`, emulated (ADR-113; MEASURED-EMULATED, 2026-10-03)

Metric: RV64IM instructions executed in Unicorn (unicorn 2.1.0), counted per executed basic block, plus code bytes. This is not hardware time. Baseline: Ubuntu clang version 18.1.3 (1ubuntu1), `--target=riscv64-unknown-elf -march=rv64im -mabi=lp64 -O2 -ffreestanding -fno-builtin -mno-relax -c`, `.text` extracted with `llvm-objcopy`.

| Kernel | Input | XAX instructions | clang instructions | Ratio | XAX bytes | clang bytes | Ratio |
|---|---|---:|---:|---:|---:|---:|---:|
| sum_to | 1000 | 17,030 | 14 | 1216.43× | 176 | 60 | 2.93× |
| collatz | 300 | 304,143 | 81,678 | 3.72× | 336 | 104 | 3.23× |

Before register allocation (every value spilled), Collatz measured 15.9× instructions and 8.85× bytes. clang turns `sum_to` into a closed form (14 instructions); XAX runs the loop. XAX does not yet fuse compares into branches or coalesce edge copies. Source: `bench_riscv64_twin.py`; data: `riscv64_twin_evidence.json`.

#### 15.10 Linux AArch64 `filestat`: XAX vs `aarch64-linux-gnu-gcc -O2`, emulated (ADR-123; MEASURED-EMULATED, 2026-10-03)

> Historical record. The current result is §15.20 (ADR-168), and `linux_aarch64_filestat_evidence.json` now holds that run.

The unchanged U1.3 `filestat` graph, built with the Linux AArch64 platform package. Executor: qemu-aarch64 8.2.2 user mode on x86-64; baseline: `aarch64-linux-gnu-gcc` 13.3.0 `-O2`, stripped, linked against the same `libz.so.1` (zlib 1.3). Input: 4 MiB generated corpus; 7 runs after 1 warmup; both outputs equal the reference contract.

| Arm | Artifact bytes | Emulated wall time (median) |
|---|---:|---:|
| XAX (`aarch64-linux-elf-dynexec-v1`) | 14,024 | 0.498 s |
| gcc -O2 (stripped) | 67,496 | 0.075 s |
| Ratio | 0.21× | 6.6× |

Re-run after the target package gained `pointer_address`/`pointer_rebase` (ADR-126; new target identity, same code): 7.2× emulated time, same sizes (`linux_aarch64_filestat_evidence.json`).

Times are emulated and are not performance evidence (conformance §22.17); they rank two programs under one translator. The gap is the AArch64 frame path, which keeps every value in a stack slot; gcc's size includes 64 KiB segment padding. Source: `compiler/benchmarks/linux_aarch64_filestat.py`; data: `linux_aarch64_filestat_evidence.json`.

#### 15.11 SPIR-V Collatz: XAX vs glslang on Mesa llvmpipe (ADR-124; MEASURED-SOFTWARE-DEVICE, 2026-10-03)

Device: llvmpipe (LLVM 20.1.2, 256 bits), Vulkan 1.4 through the `vulkan` Python bindings. Baseline: the equivalent GLSL kernel (`GLSL_COLLATZ` in `spirv_kernels.py`) compiled by glslang 15.1.0 (`-V --target-env vulkan1.1`), with the same bindings, push constant, and 64-wide workgroups. Input: 2^18 random values in [1, 10^6); 5 dispatches each; outputs identical. Time is submit-to-fence.

| Arm | Module bytes | Dispatch (median) |
|---|---:|---:|
| XAX | 3,132 | 0.0743 s |
| glslang | 1,732 | 0.0108 s |
| Ratio | 1.81× | 6.88× |

A CPU implementation is not GPU performance evidence (conformance §22.17). The gap is the dispatch-loop lowering, which keeps llvmpipe from vectorizing the loop across invocations. Source: `compiler/benchmarks/spirv_kernels.py`; data: `spirv_compute_evidence.json`.

#### 15.12 `jsonmin` (R3 application): XAX vs C twins on Linux x86-64 (ADR-126; MEASURED, 2026-10-03)

> Historical record. The current Linux x86-64 result is §15.14 (ADR-147/148), which supersedes the ratios and the R4 verdict here.

Workload: read stdin, validate RFC 8259 JSON (depth ≤ 512), write it minified. XAX: the `jsonmin` graph (recursion group value/array/object plus four plain functions) as a static `x86_64-linux-elf-exec-v1` executable with no libc, loader, or allocator. Baselines: `jsonmin_c/jsonmin.c`, the same algorithm in C, built by the U1.3 harness (gcc 13.3 `-O2`, `-O3`, `-O2 -static`; clang 18 `-O2`). Input: `benchmark_document(8 MiB)` (8,390,986 bytes, pretty-printed records with escapes and numbers) on stdin through `runner.c`; 31 runs after 3 warmups; every output equals `reference_jsonmin`.

| Arm | Wall (median) | vs gcc -O2 | vs best | Peak RSS | Stripped bytes |
|---|---:|---:|---:|---:|---:|
| XAX | 32.7 ms | 1.20× | 1.31× | 12,416 KiB | 10,584 (static) |
| gcc -O2 | 27.2 ms | 1.00× | 1.09× | 13,672 KiB | 14,472 (dynamic) |
| gcc -O3 | 26.2 ms | 0.96× | 1.05× | 13,672 KiB | 14,552 (dynamic) |
| clang -O2 | 24.9 ms | 0.91× | 1.00× | 13,800 KiB | 14,552 (dynamic) |
| gcc -O2 -static | 27.8 ms | 1.02× | 1.12× | 13,000 KiB | 706,584 (static) |

The first version measured 2.11× gcc -O2 (59.8 ms, 16,250 bytes). Three program changes (a 0 sentinel byte after the input instead of bounds compares, parser state passed as one `bits<64>` instead of through a context view, reads straight into the input view through a `pointer_rebase` window) and one compiler change (`ror` on the Linux register allocator) brought it to 1.56× (42.3 ms; 36.7M executed instructions on a 1 MiB input, against 20.8M for gcc -O2 under Valgrind). Small-set membership selection (ADR-131) then lowered each `c == ' ' || c == '\t' || …` branch to one bit test, bringing it to 1.20× gcc -O2 and 1.31× clang -O2 (29.5M instructions, 10,584 bytes). Not competitive in time, so the Linux row is R3, not R4. Peak RSS and binary size are the smallest of all arms. The remaining gap is not yet profiled. One known contributor is the escape-set test, whose span (82 values) is too wide for one 64-bit mask, so it still lowers to compares. Source: `compiler/benchmarks/jsonmin.py`; data: `jsonmin_evidence.json`.

#### 15.13 Standard libraries in `uniqcount` (ADR-130, OI-36; MEASURED, 2026-10-03)

`uniqcount` counts the distinct decimal numbers on stdin. It calls four exports of three package instances: `xax.text` at the 1,114,112-byte input extent (`find_digits`, `parse_u64`), `xax.text` at the 32-byte output extent (`format_u64`), and `xax.collections.hashset_u64` at capacity 65,536 (`insert`). Every run matches `reference_uniqcount` on x86-64 (native) and AArch64 (qemu-aarch64).

| Function | x86-64 bytes | AArch64 bytes (frame path) | Graph nodes |
|---|---:|---:|---:|
| `uniqcount` entry | 1,145 | 5,580 | 73 |
| `hashset_u64.insert` | 326 | 2,656 | 42 |
| `text.find_digits` | 232 | 2,508 | 34 |
| `text.format_u64` | 258 | 1,184 | 21 |
| `text.parse_u64` | 130 | 1,412 | 20 |
| artifact | 2,306 | 13,748 | |

Unused exports (`contains`, `skip_spaces`, and the other instance's functions) and the package objects are absent from the 2,306-byte artifact and from the store. Cost (medians of 5): building the packages takes 10.8 ms, verifying the store 1.6 ms, and compiling 60.3 ms on x86-64 and 37.2 ms on AArch64. Source: `compiler/benchmarks/bench_oi36_stdlib.py`; data: `oi36_stdlib_evidence.json`.

#### 15.14 Multi-language comparison after ADR-148 (MEASURED, 2026-10-03)

> Re-evaluated 2026-10-06 (ADR-177): the evidence JSONs keep only median/min/stdev per arm, one run each, so the ratios below cannot be recomputed and no longer support R4 (row now R3, `performance` PROTOTYPE); `chains` met the target only with the `xax-soa` representation. Re-measurement with raw samples is OI-45; the re-run is §15.30 (ADR-208).

Host: Intel(R) Xeon(R) Processor @ 2.10GHz (Emerald Rapids, model 207), 4 logical CPUs, Linux 6.18.44 x86-64, shared. Toolchains: gcc 13.3.0, Ubuntu clang 18.1.3, rustc 1.97.0 (`-C opt-level=3 -C panic=abort -C codegen-units=1`). Rust twins: `compiler/benchmarks/rust_twins/{filestat,chains,jsonmin}.rs` (same contract; `filestat` links the same `libz.so.1`). Method: fork/exec/`wait4` runner, 3 warmup rounds and 31 interleaved rounds with rotating arm order; every output checked as before. Ratios are against the fastest valid arm; stripped bytes for C/Rust (dynamic unless `-static`), file bytes for XAX (no section table).

| Workload | Fastest | XAX median | XAX / fastest | Class | Rust / fastest | XAX peak RSS (KiB) | XAX bytes |
|---|---|---:|---:|---|---:|---:|---:|
| `filestat` (32 MiB) | clang -O2, 63.3 ms | 64.4 ms | 1.017 | meets primary target | 1.106 | 1,192 (smallest) | 4,048 (smallest) |
| `chains` (2^20 nodes) | XAX `soa`, 201.9 ms | 201.9 ms | 1.000 | meets primary target | 1.039 | 12,544 (smallest) | 1,302 (smallest) |
| `jsonmin` (8 MiB) | clang -O2, 24.1 ms | 24.8 ms | 1.029 | meets primary target | 1.121 | 12,416 (smallest) | 15,631 (clang 14,552 dynamic) |

The first multi-language run, before ADR-148, measured XAX/fastest 1.566 (`filestat`), 1.183 (`chains`, record links), and 1.208 (`jsonmin`). In `chains`, the other XAX arms remain slower (record links 1.185, `pointer_rebase` 1.639, checked index 2.119): they encode different link representations of the same contract, and the struct-of-arrays arm mirrors the Rust twin's. Run-to-run stdev on this host is 4–15% of the median. Sources: `linux_filestat.py`, `linux_chains.py`, `jsonmin.py`; data: `u1_linux_filestat_evidence.json`, `oi37_chains_evidence.json`, `jsonmin_evidence.json`.

#### 15.15 Android counter app: XAX vs Java + NDK twin, size only (ADR-153/154; MEASURED, 2026-10-04)

> Historical record. The current Android hardware and size result is §15.23 (ADR-172); `android_counter_twin_evidence.json` now holds that run.

The twin (`compiler/benchmarks/android_counter_twin/`) has the counter app's package, classes, native methods, state file, and behavior (read, increment, write, `fdatasync`, close). It is built with `javac --release 11` + `d8 --release --min-api 28`, NDK r28c `clang -O2 -fPIC -shared` + `llvm-strip`, `aapt2`, `zipalign -P 16`, and a v2-only `apksigner` signature (build-tools 36.1.0, `android-35`). Evidence: `compiler/benchmarks/android_counter_twin_evidence.json` (`bench_android_counter_twin.py`).

| Bytes | XAX | Java + NDK | XAX / twin |
|---|---:|---:|---:|
| APK | 20,393 | 28,892 | 0.706 |
| DEX (XAX: one per class) | 2,936 | 2,472 | 1.188 |
| Manifest | 1,132 | 1,736 | 0.652 |
| Native library (XAX: packed container, no `libdl.so`) | 2,328 | 4,608 | 0.505 |
| `xaxOnCreate` / `xaxOnClick` code | 128 / 168 | 96 / 132 | 1.33 / 1.27 |

The native functions were 224 and 324 bytes before ADR-154 put heap access on the AArch64 register path. Start-up time and memory need arm64 hardware: `bench_android_counter_twin.py --device` measures cold-start `TotalTime` and total PSS, and an emulator run of it (recorded in the same evidence file with `hardware: false`) only shows that the harness works.

#### 15.16 `jsonmin` on the JVM: XAX vs a `javac` twin (ADR-156; MEASURED, 2026-10-04)

> Historical record. The current JVM result is §15.17 (ADR-157); `jvm_jsonmin_evidence.json` now holds that run (this one is in its git history).

Host: Intel Xeon @ 2.80 GHz, 4 logical CPUs, Linux x86-64 (shared container); OpenJDK 21, default flags. Workload: `benchmark_document(8 MiB, seed=1)`; both arms must print `reference_jsonmin`'s output. Each run is a fresh JVM (whole-process wall time, start-up included in both arms); 7 runs per arm, interleaved. The twin is a line-for-line Java port of `jsonmin_c/jsonmin.c` (`javac --release 17`). Evidence: `compiler/benchmarks/jvm_jsonmin_evidence.json` (`bench_jvm_jsonmin.py`).

| Arm | Median wall | Peak RSS | Class bytes |
|---|---:|---:|---:|
| XAX (`jvm-classfile-memory-v1`) | 0.228 s | 1.00× | 8.9× |
| `javac` twin | 0.194 s | 1.00× | 1.00× |

XAX / twin wall time: 1.178. This compares the same platform's own compiler, not a CPU/native comparison under §15.0, so it carries no competitive verdict. The class-size gap comes from method-wide typed locals and helper calls for multi-byte accesses (ADR-156 limits).

#### 15.17 JVM R4: `jsonmin` vs `javac` and `kotlinc` twins, Collatz vs `javac` (ADR-157; MEASURED, 2026-10-04)

> Historical record for timing and the R4 verdict's first run. The current code-size result is §15.18 (ADR-158), and `jvm_jsonmin_evidence.json` / `jvm_twin_evidence.json` now hold that run.

Host: Intel Xeon @ 2.80 GHz, 4 logical CPUs, Linux x86-64 (shared container); OpenJDK 21.0.11, default flags; `javac 21.0.11 --release 17`; `kotlinc-jvm 2.1.0 -include-runtime`. Rule: §15.0a.

**`jsonmin`.** Workload `benchmark_document(8 MiB, seed=1)`; every run of every arm must print `reference_jsonmin`'s output. All three arms run as `java -jar` on a fresh JVM, so the wall time is the whole process, start-up included. There are 2 warmup rounds and 15 timed rounds, interleaved with the arm order rotating by one each round. Peak RSS is the largest `wait4` `ru_maxrss` over the timed runs, taken by a small runner process. Forking the benchmark process directly would count its own ~1 GB of Python heap. The twins are line-for-line ports of `jsonmin_c/jsonmin.c`. Evidence: `compiler/benchmarks/jvm_jsonmin_evidence.json` (`bench_jvm_jsonmin.py`).

| Arm | Median wall (s) | Ratio vs fastest | Peak RSS (KiB) | Program class bytes | JAR bytes |
|---|---:|---:|---:|---:|---:|
| XAX (`jvm-classfile-memory-v1`) | 0.1336 | 1.000 (meets-primary-target) | 82,428 | 8,539 | 8,901 |
| `javac` twin | 0.1367 | 1.023 | 92,284 | 3,730 | 2,647 |
| `kotlinc` twin | 0.1461 | 1.094 | 94,048 | 5,649 | 4,775,072 |

XAX was the fastest arm in all five full runs taken while preparing this record. Its ratio to `javac` was 0.92, 0.98, 0.96, 0.90, and 0.98 (the committed run, taken after the ADR-157 operand-order fix); the spread is this shared host's noise. XAX has the lowest peak RSS (0.89× `javac`, 0.88× `kotlinc`). Code size is where XAX trails. Its one program class is 2.29× the Java class and 1.51× the Kotlin classes. Its JAR is 3.4× the one-class Java JAR and 0.002× the Kotlin JAR, which bundles the Kotlin standard library. The XAX program keeps its graph's shape: the parser is inlined into a few large methods with packed (status, position) results and an explicit bounds-checked view per access. The twins call small helpers on two global arrays.

From ADR-156 (1.178×, 33,330-byte class) to this result the backend gained the following (ADR-157):
- liveness-based local slots with coalescing hints and parallel edge copies;
- rematerialized and folded integer constants;
- `if_icmp` compare fusion;
- deferred stores, and `dup` before a store that is read next;
- shared bounds-check and byte-access members;
- rotate-to-shift forms;
- Top frame slots, so block-local slots are never initialized;
- jump threading;
- copies coalesced through known value widths;
- a pre-sized linear memory.

**Collatz kernel** (§15.8 workload and protocol, `bench_jvm_twin.py`, `jvm_twin_evidence.json`):

| Arm | Class bytes | JAR bytes | Kernel median (ms) | min–max (ms) | Process wall median (s) | Peak RSS (KiB) |
|---|---:|---:|---:|---:|---:|---:|
| XAX `jvm-classfile-v1` | 753 | 1,115 | 250.9 | 233.0–269.7 | 1.5646 | 40,312 |
| Java twin, `javac` | 760 | 989 | 270.1 | 257.8–320.2 | 1.6841 | 40,136 |

Ratios XAX / `javac`: kernel time 0.93×, class bytes 0.99×, peak RSS 1.00×. The §15.8 size gap (uncoalesced block parameters) is closed. This kernel has no Kotlin twin, so it is supporting evidence, not the §15.0a verdict.

#### 15.18 JVM code size: `jsonmin` class below kotlinc's (ADR-158; MEASURED, 2026-10-05)

Same host, toolchains, rule (§15.0a), and protocol as §15.17: 2 warmup and 15 timed interleaved rounds of fresh `java -jar` processes on `benchmark_document(8 MiB, seed=1)`, every output equal to `reference_jsonmin`. Evidence: `compiler/benchmarks/jvm_jsonmin_evidence.json`.

| Arm | Median wall (s) | Ratio vs fastest | Peak RSS (KiB) | Program class bytes | JAR bytes |
|---|---:|---:|---:|---:|---:|
| XAX (`jvm-classfile-memory-v1`) | 0.1222 | 1.000 (meets-primary-target) | 82,416 | 5,575 | 5,937 |
| `javac` twin | 0.1463 | 1.197 | 92,736 | 3,730 | 2,647 |
| `kotlinc` twin | 0.1529 | 1.251 | 94,900 | 5,649 | 4,775,072 |

**Class bytes by step:** 33,330 (ADR-156) → 8,539 (ADR-157) → 5,575 (ADR-158). XAX / `kotlinc` is 0.987; XAX / `javac` is 1.495. **The requested 1.05× of the smallest class (javac's) is not met.**

**Where the remaining bytes go** (XAX against javac):
- constant pool: 1,509 vs 1,512;
- code (generated members included): 2,708 vs 939;
- line table: 104 vs 98 entries;
- stack maps and method headers make up the rest.

**What the code gap comes from:** the XAX program's shape, not the lowering. Every call returns a packed (pos, out) state that is tested for failure and unpacked (about 20 bytes per call site). Every byte access is a checked view access. The parser's helpers are inlined into a few large functions, where the javac twin calls `at()`/`copy()` on two global arrays.

**Collatz** (`jvm_twin_evidence.json`):

| Arm | Class bytes | JAR bytes | Kernel median (ms) | min–max (ms) | Process wall median (s) | Peak RSS (KiB) |
|---|---:|---:|---:|---:|---:|---:|
| XAX `jvm-classfile-v1` | 724 | 1,086 | 263.8 | 261.0–285.7 | 1.6809 | 41,104 |
| Java twin, `javac` | 760 | 989 | 289.2 | 283.3–309.7 | 1.8205 | 40,800 |

Ratios XAX / `javac`: kernel 0.91×, class bytes 0.95×, peak RSS 1.01×. The timings ran on a busier host than §15.17's (both arms slower).

#### 15.19 OI-35 on the JVM: direct emission vs native code plus a generated bridge (ADR-165; MEASURED, 2026-10-05)

Same host as §15.18 (4 logical CPUs, Intel Xeon @ 2.10 GHz; OpenJDK 21; JVM defaults). `benchmarks/bench_jvm_strategies.py` ran 2 warmup and 15 timed interleaved rounds with rotating arm order. Each run is a fresh `java` process on `benchmark_document(8 MiB, seed=1)` (*process*) and on `[]` (*start-up*). Every output equals `reference_jsonmin`. Evidence: `compiler/benchmarks/jvm_strategies_evidence.json`.

| Arm | Start-up median (s) | Process median (s) | Work (s) | Peak RSS (KiB) | Artifact bytes | Generated adapter bytes |
|---|---:|---:|---:|---:|---:|---:|
| Direct (`jvm-classfile-memory-v1`, one class) | 0.0811 | 0.1323 | 0.0512 | 82,784 | 5,937 (JAR) | 462 |
| Native + bridge (x86-64 JNI library + bridge JAR) | 0.0553 | 0.0902 | 0.0349 | 52,556 | 16,990 (16,296 `.so` + 694 JAR) | 372 (20 native adapter + 352 bridge class) |
| `javac` twin (baseline) | 0.0797 | 0.1464 | 0.0667 | 93,124 | 2,647 | — |

- *Work* is process minus start-up.
- The direct arm's adapter bytes are its launcher (`main`, `run`, `<init>`), memory initializer (`<clinit>`), and memory package members, counted as `method_info` bytes.

Native + bridge over direct:
- 0.68× start-up, process time, and work;
- 0.64× peak RSS;
- 2.86× artifact bytes;
- 0.81× generated adapter bytes.

The direct arm pays for:
- its 256 MiB entry thread (ADR-156);
- the HotSpot interpreter and JIT warming over the parser.

The native arm pays in:
- portability: x86-64 Linux only;
- deployment: two files;
- managed interop: no Java objects or callbacks;
- traps: a native trap aborts the JVM.

#### 15.20 Linux AArch64 `filestat` after ADR-168: XAX vs gcc, clang, and rustc, emulated (MEASURED-EMULATED, 2026-10-05)

Same graph, input (4 MiB), and executor (qemu-aarch64 8.2.2 user mode on the x86-64 host) as §15.10. Every arm links the same `libz.so.1` (zlib 1.3) and is stripped. Every output equals `reference_filestat`. 31 timed interleaved rounds with rotating arm order, after 3 warmup rounds (`benchmarks/linux_aarch64_filestat.py`; evidence `linux_aarch64_filestat_evidence.json`, format v2).

| Arm | Median wall (s) | Ratio vs fastest | Artifact bytes |
|---|---:|---:|---:|
| XAX (`aarch64-linux-elf-dynexec-v1`, ADR-168) | 0.0568 | 1.000 | 4,688 |
| clang 18.1.3 `-O2` | 0.0615 | 1.082 | 67,704 |
| rustc 1.97.0 `-C opt-level=3` | 0.0722 | 1.271 | 332,480 |
| aarch64-linux-gnu-gcc 13.3.0 `-O2` | 0.0741 | 1.304 | 67,496 |

**Ratios.** XAX / gcc is 0.767 in time (7.18 in §15.10) and 0.069 in bytes. The code is 3,688 bytes.

**Start-up and loop measured separately** (9 runs each):
- start-up (0-byte input): XAX 20–22 ms, gcc and clang 23–26 ms, rustc 35–37 ms;
- 32 MiB input: XAX 298 ms, clang 315 ms.

**The inner loop is 21 instructions with one backward branch.** It holds:
- the byte load;
- the newline test;
- the flag-free whitespace bit test and the `bic` word start;
- the scaled table update;
- three counters;
- FNV-1a;
- the index step;
- one copy and the fused compare.

**qemu's costs are not hardware's.** A `cmp`/`ccmp` chain for the whitespace test was slower under qemu (395 vs 365 ms at 32 MiB) despite fewer instructions; the flag-free bit test beat both (298 ms). These are emulated times, so they are not performance evidence (§23.17, OI-44).

#### 15.21 Android counter callbacks after ADR-169 (MEASURED, 2026-10-05)

> Historical size record. The current rebuilt twin and physical-device result is §15.23 (ADR-172).

Same twin, toolchains, and measurement as §15.15 (symbol sizes from `llvm-readelf`). Evidence: `android_counter_twin_evidence.json`.

| Bytes | XAX | Java + NDK | XAX / twin |
|---|---:|---:|---:|
| `xaxOnCreate` | 96 (92 code + 4 padding) | 96 | 1.000 |
| `xaxOnClick` | 128 | 132 | 0.970 |
| Native library | 2,248 | 4,608 | 0.488 |
| APK | 20,313 | 28,892 | 0.703 |

Both callbacks keep their values in callee-saved registers saved by `stp`/`ldp` pairs, as clang's do. XAX's code also null-checks `malloc`'s result (a `cbz` to a shared `brk`), which the C twin does not.

#### 15.22 Windows Win64 callback and thread lifecycle (EXECUTED, 2026-10-05)

`benchmarks/windows_pe_hosted_evidence.json` records two current PE artifacts executed on Windows 11 x86-64. The hosted fixture is 2,048 bytes (636 code bytes), imports eight declared kernel32 functions, writes `XAX\n`, and exits 1339 on 20/20 runs. Its 16.1 ms median is process start-up/loader/pipe time, not a code-quality claim.

The thread fixture is 1,536 bytes (176 code bytes) and imports only `CreateThread`, `WaitForSingleObject`, `GetExitCodeThread`, `CloseHandle`, and `ExitProcess`. The Windows loader calls a pure XAX `win64-c` entry on the new thread; the callback returns 37, the parent retrieves it, closes the linearly tracked handle, and exits 39. This is execution evidence for R2 interoperability, not a performance comparison. No Windows-host C/Rust twin was available.

#### 15.23 Android counter on arm64 hardware: XAX vs Java + NDK (ADR-172; MEASURED, 2026-10-05)

> Historical record. The current Android result is §15.29 (ADR-198).

Hardware: Pixel 8 Pro, Google Tensor G3, `arm64-v8a`; Android 17/API 37, security patch 2026-09-05, kernel `6.1.162-android14-11-g2ec90535fa34-ab15810641`. Host: Windows 11 build 26200 x86-64. Toolchains: NDK r28c (`28.2.13676358`), build-tools 37.0.0, `android-37.0`, Microsoft OpenJDK `javac 17.0.20.1`. Evidence: `compiler/benchmarks/android_counter_twin_evidence.json`.

The two APKs implement the same stateful counter contract and share package/class/native-method identities. Each arm passed its click check. The harness used two alternating install-once passes; per arm and pass it performed three warmups, then collected eight cold starts, for 16 measured starts per arm. `am start -W` supplied `TotalTime`; `dumpsys meminfo` supplied total PSS after each launch. All launches were tracked.

| Arm | Median `TotalTime` (ms) | Stdev (ms) | Ratio vs fastest | Median PSS (KiB) | PSS stdev | APK bytes | Native `.so` bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| XAX | 227.0 | 80.25 | 1.016 | 112,862.0 | 1,864.40 | 20,313 | 2,248 |
| Java + NDK | 223.5 | 37.29 | 1.000 | 113,411.5 | 1,073.23 | 28,892 | 4,768 |

*(Re-evaluated 2026-10-06, ADR-177: one Java + NDK baseline arm does not meet the §15.0 baseline set, and the pooled median hides a pass effect — XAX/twin medians are 0.84× in pass 1 and 1.20× in pass 2 — so the Android row is R3; OI-45.)* XAX meets the primary runtime target because `1.016 <= 1.05`. It also uses 0.995× the twin's median PSS, 0.703× its APK bytes, and 0.471× its native-library bytes. Its two directly emitted DEX files remain 1.188× the twin's single DEX, the deliberate edit-locality tradeoff recorded in ADR-153. This advances the Android arm64 workload row to R4; the scope is this application on this device, not a universal Android performance claim.

#### 15.29 Android counter on arm64 hardware: XAX vs Java + NDK and pure Java (ADR-198; MEASURED, 2026-10-07)

*(Superseded by §15.34, ADR-253: this install-per-pass protocol let device drift fall on whichever arm a pass held.)* Supersedes §15.23 as the current Android result. Hardware: Pixel 8 Pro, Google Tensor G3, `arm64-v8a`; Android 17/API 37 (`CP3A.261005.005`), security patch 2026-10-05, kernel `6.1.162-android14-11-g9dd05ae3a1de`, on AC power, Battery Saver off. Host: Windows 11 x86-64. Toolchains: NDK r28c (`28.2.13676358`) `clang -O2`, build-tools 36.0.0, `android-36`, Temurin `javac 17.0.20.1`, `d8 --release --min-api 28`. Evidence: `compiler/benchmarks/android_counter_twin_evidence.json` (`results` holds raw `wall_seconds_samples` per arm).

Arms share the package, Activity/listener classes, state file, and observable behaviour; each passed its click check. `clang_ndk_java` is the ADR-153 Java + NDK twin. `java_d8` is a new pure Java twin (`benchmarks/android_counter_java_twin/`): `FileChannel` read of the 8-byte little-endian count, write, and `force(false)` (fdatasync). Protocol: four passes; the arm order rotates by one each pass. Every pass reinstalls each arm and compiles it with `cmd package compile -f -m speed`, runs three warmups, then four cold starts (`am force-stop`, `am start -W` `TotalTime`, total PSS from `dumpsys meminfo`). That gives 16 tracked starts per arm, with no untracked launch.

| Arm | Median `TotalTime` (ms) | Stdev (ms) | Ratio vs fastest | Pass medians (ms) | Median PSS (KiB) | APK bytes | DEX bytes | Native `.so` bytes |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| XAX | 277.0 | 62.90 | 1.007 | 147.5 / 278.0 / 302.0 / 277.0 | 107,168.0 | 20,313 | 2,936 | 2,248 |
| Java + NDK (`clang -O2`) | 275.0 | 48.86 | 1.000 | 177.0 / 264.0 / 285.0 / 302.0 | 107,161.5 | 28,892 | 2,472 | 4,768 |
| Java (`javac` + `d8`) | 286.5 | 131.71 | 1.042 | 209.0 / 274.0 / 334.0 / 301.0 | 107,050.0 | 12,432 | 3,088 | 0 |

XAX meets the §15.0 primary target: 1.007 is at most 1.05 against the fastest valid arm, and `xax_replacement.recompute_runtime_verdict` reproduces the verdict from the raw samples. XAX against the fastest arm of each pass is 1.00, 1.053, 1.06 and 1.00, so no pass exceeds 1.10. Every arm slows across the run (pass 1 to 4 medians rise by about 100–150 ms), and the pooled margin is within that drift. Median PSS is equal within 0.11% across arms. XAX's APK is 0.703× the NDK twin's and 1.634× the pure Java twin's, which has no native library. XAX's DEX is 0.951× the Java twin's. The row returns to R4; the scope is this application on this device. No Kotlin arm was run.

#### 15.30 Linux x86-64 raw-sample re-run after predicate tables (ADR-208; MEASURED, 2026-10-08)

Supersedes the ratios of §15.14. Host: Intel Xeon @ 2.10 GHz, 4 logical CPUs (shared cloud VM), Linux 6.18.44, gcc 13.3.0, clang 18.1.3, rustc stable; harness `compiler/benchmarks/linux_harness.py` (fork/exec/`wait4`, interleaved rounds with rotating arm order), 31 repetitions per arm, raw `wall_seconds_samples` recorded. Ratios are XAX's median over the fastest non-XAX median; p is the one-sided Mann–Whitney test of §15.0.

| Workload | Fastest non-XAX | XAX median / competitor | p | Stripped bytes XAX / competitor | Peak RSS KiB XAX / competitor |
|---|---|---:|---:|---:|---:|
| `filestat` (32 MiB) | clang -O2 | 0.881962 | < 1e-7 | 4,296 / 14,576 | 1,188 / 1,932 |
| `jsonmin` (8 MiB) | clang -O2 | 0.967682 | 0.008 | 17,615 / 14,552 | 12,416 / 13,796 |
| `chains` (`xax-soa`) | rustc -O3 | 0.983564 | 0.29 | 1,302 / 342,376 | 12,544 / 14,764 |

`filestat` and `jsonmin` meet R4; `chains` does not (its margin is inside the noise of a memory-latency-bound pointer walk), so the Linux row stays R3. What changed: (1) a boolean computed from one value below 256 by three or more compare/arithmetic nodes is read from a byte table that the compiler evaluates exactly for every value (ADR-208): `filestat`'s whitespace test went from eight instructions to two, and `jsonmin`'s hex-digit and escape tests from 17 to three; (2) `jsonmin`'s string loop now has the C twin's shape (test the current byte, exit at the closing quote). Instruction counts under callgrind: `jsonmin` 188 M → 154 M (clang 145 M). Evidence: `compiler/benchmarks/u1_linux_filestat_evidence.json`, `jsonmin_evidence.json`, `oi37_chains_evidence.json`. One shared host and three workloads; not a general claim.

#### 15.31 JVM `jsonmin` re-run after the string-loop change (MEASURED, 2026-10-08)

ADR-208 changed `jsonmin`'s string loop, so the JVM comparison of §15.17/§15.18 was re-run on the same kind of host (Xeon @ 2.10 GHz, 4 vCPUs), OpenJDK 21.0.12.1, javac `--release 17`, kotlinc 2.1.0 `-include-runtime`, 15 fresh-JVM runs per arm after 2 warmup rounds: XAX 126.3 ms, javac 142.8 ms, kotlinc 157.0 ms median. XAX is 0.884x javac (p = 2e-5), so the JVM row keeps R4. Program class 5,603 bytes (1.50x javac's, 0.99x kotlinc's); peak RSS 0.89x javac's. Evidence: `compiler/benchmarks/jvm_jsonmin_evidence.json`.

#### 15.32 Linux x86-64 re-run after next-iteration prefetch (ADR-211; MEASURED, 2026-10-08)

Same host and harness as §15.30, 31 interleaved runs per arm.

| Workload | Fastest non-XAX | XAX median / competitor | p | XAX / competitor median (ms) |
|---|---|---:|---:|---|
| `filestat` | clang -O2 | 0.896075 | 2.5e-5 | 57.30 / 63.95 |
| `jsonmin` | clang -O2 | 1.029472 | 0.63 | 24.66 / 23.96 |
| `chains` (`xax-soa`) | rustc -O3 | 0.943346 | 0.019 | 212.22 / 224.97 |

`chains` now leads: the walk loop is the same as rustc's, and the next lookup's first node is prefetched while the current chain is walked. `jsonmin`'s binary is byte-identical to §15.30's, which measured 0.967682x; on this shared host a ~6% swing between runs of the same binaries is possible, so `jsonmin`'s lead is not established and the Linux row stays R3. Evidence: `u1_linux_filestat_evidence.json`, `jsonmin_evidence.json`, `oi37_chains_evidence.json`.

#### 15.33 Linux x86-64 and JVM re-run after ADR-212 (MEASURED, 2026-10-08)

Same host and harnesses as §15.30–15.32 (31 interleaved runs per Linux arm; 15 fresh-JVM runs per JVM arm).

| Workload | Fastest non-XAX | XAX median / competitor | p | XAX / competitor median (ms) |
|---|---|---:|---:|---|
| `filestat` | clang -O2 | 0.851851 | 3.4e-7 | 58.71 / 68.92 |
| `jsonmin` | clang -O2 | 0.959479 | 0.031 | 22.30 / 23.24 |
| `chains` (`xax-soa`) | rustc -O3 | 0.911278 | 0.0094 | 197.25 / 216.45 |
| JVM `jsonmin` | javac | 0.865214 | 0.0012 | 127.1 / 146.9 |

All Linux workloads lead, so the Linux x86-64 row derives R4. Caveat: `jsonmin`'s margin is small; its previous binary measured 0.967682x (§15.30) and 1.029472x (§15.32) on this host, so these numbers are one run, not a robust bound. Memory and size: XAX's peak RSS is below every competitor's on all three; `jsonmin`'s stripped binary is 1.21x clang's, `filestat`'s 0.29x, `chains`' far smaller than rustc's.

#### 15.34 Android counter cold start: side-by-side arms, fresh-install blocks, and a Kotlin arm (ADR-253; MEASURED, 2026-10-10)

Supersedes §15.29. Hardware: Pixel 8 Pro, Google Tensor G3, Android 17/API 37 (`CP3A.261005.005`), security patch 2026-10-05. Host: Windows 11 x86-64. Toolchains: NDK `28.2.13676358` `clang -O2`, build-tools 36.0.0, `android-36`, `javac 25.0.3 --release 11` + `d8 --release --min-api 28`, Kotlin `2.3.10` + R8 8.10 (over the program and `kotlin-stdlib`). Evidence: `compiler/benchmarks/android_counter_twin_evidence.json` (raw `TotalTime` per arm in `results`).

Protocol: every arm is installed at once (the twins under renamed application packages; classes, state file, and behaviour unchanged) and compiled with `cmd package compile -f -m speed`. Six blocks, each a fresh install of every arm (install order rotating) and three warmup starts per arm, then 15 rounds; each round cold-starts every arm once (`am force-stop`, `am start -W`), the order rotating by one. 90 tracked starts per arm, none untracked; every arm's click path works.

| Arm | Median `TotalTime` (ms) | Stdev (ms) | Ratio vs fastest | Median PSS (KiB) | APK bytes | DEX bytes | Native `.so` bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| XAX | 202.5 | 25.26 | 1.0125 | 104,258.5 | 20,313 | 2,936 | 2,248 |
| Java + NDK (`clang -O2`) | 205.0 | 34.20 | 1.0250 | 104,248.0 | 28,892 | 2,472 | 4,768 |
| Java (`javac` + `d8`) | 200.0 | 28.20 | 1.0000 | 104,176.0 | 12,432 | 3,088 | 0 |
| Kotlin (`kotlinc` + R8) | 202.0 | 25.55 | 1.0100 | 104,178.5 | 12,432 | 5,436 | 0 |

A tie: no arm is significantly faster than another (one-sided Mann–Whitney; XAX against Java + NDK p = 0.24, Java against XAX p = 0.22). XAX is 1.0125x the fastest arm, above the 0.9999x R4 target, so the Android row stays R3. Start-up is framework-bound; each arm's own work is a JNI library load or a `FileChannel` open and an 8-byte read. Why blocks: in an exploratory probe, the XAX classes as two DEX files started 17 ms faster than the same classes merged into one DEX by d8 (p = 6e-5), so placement of one install can outweigh any code difference. Median PSS differs by under 0.1%.

#### 15.35 `jsonmin` on AArch64 hardware: Linux AArch64 static image on a Pixel 8 Pro (ADR-254; MEASURED, 2026-10-10)

The XAX arm is the `aarch64-linux-elf-exec-v1` image (raw syscalls, no libc or loader); it runs unchanged on the phone's Linux kernel (`6.1.162-android14-11`). Baselines: `jsonmin_c/jsonmin.c` by the NDK's `aarch64-linux-android28-clang -O2` (bionic, dynamically linked PIE) and `-O2 -static`, and `rust_twins/jsonmin.rs` by `rustc 1.99.0 -C opt-level=3 -C panic=abort -C codegen-units=1 --target aarch64-linux-android`. Harness: `compiler/benchmarks/android_jsonmin.py`. Every arm's output on the 8 MiB benchmark document equals the reference before timing. Three warmup rounds, then 101 rounds; each round runs every arm once, the order rotating; every run is pinned with `taskset`, timed by `runner.c` (fork/exec/`wait4`, CLOCK_MONOTONIC, `ru_maxrss`). Evidence: `compiler/benchmarks/android_jsonmin_evidence.json` (Cortex-X3 core, cited) and `android_jsonmin_cpu80_evidence.json` (Cortex-A715 core, cross-check).

| Arm | Median (ms), X3 | Ratio, X3 | Median (ms), A715 | Ratio, A715 | Peak RSS (KiB) | Stripped bytes |
|---|---:|---:|---:|---:|---:|---:|
| XAX | 58.58 | 1.000 | 63.63 | 1.000 | 12,428 | 18,044 |
| clang -O2 -static | 61.26 | 1.046 | 68.88 | 1.083 | 13,112 | 419,936 |
| clang -O2 (dynamic) | 68.11 | 1.163 | 76.73 | 1.206 | 16,032 | 7,480 + `libc.so` |
| rustc -O3 | 75.34 | 1.286 | 82.27 | 1.293 | 16,228 | 331,792 |

XAX is 0.956284x the fastest non-XAX arm on the X3 core and 0.923764x on the A715 core, p < 1e-6 in both runs, so the Linux AArch64 row derives R4 for this workload. The Android row cites the same file but keeps R3 (§15.34). User-mode instructions per run (`simpleperf stat`, X3): XAX 128.2 M, clang static 138.6 M, rustc 161.7 M. Before ADR-254 every `jsonmin` function took the AArch64 frame path (246.0 M instructions); the steps and their counts are in ADR-254. Scope: one workload, one device and session; the C baselines link bionic, not glibc.

#### 15.36 `jsonmin` on a second AArch64 device: original Pixel (ADR-254; MEASURED, 2026-10-10)

Same harness, arms, and XAX image (`049cf5ee…`) as §15.35, on an original Google Pixel (`sailfish`): Qualcomm Snapdragon 821 (Kryo), LineageOS (Android 15), kernel `4.4.302`, every run pinned to cpu 3 (2.15 GHz Kryo core, `XAX_JSONMIN_CPU_MASK=8`), 101 rounds after 3 warmup rounds. Evidence: `compiler/benchmarks/android_jsonmin_pixel1_evidence.json`. All AArch64 Linux runtime tests also pass on this device (`XAX_AARCH64_ADB=1`).

| Arm | Median (ms) | Ratio | Peak RSS (KiB) |
|---|---:|---:|---:|
| XAX | 55.01 | 1.000 | 12,412 |
| clang -O2 -static | 61.23 | 1.113 | 12,876 |
| clang -O2 (dynamic) | 68.76 | 1.250 | 14,408 |
| rustc -O3 | 82.97 | 1.508 | 14,468 |

XAX is 0.898444x the fastest non-XAX arm, p < 1e-6: the lead holds on a second microarchitecture and kernel. A OnePlus One (`bacon`, Snapdragon 801) was also tried: it is 32-bit ARMv7 (`armeabi-v7a` only), so the AArch64 image gets `Exec format error`; XAX has no 32-bit ARM target.

#### 15.37 Android counter cold start re-measured, with a start-up trace (MEASURED, 2026-11-11)

Does not supersede §15.34: the cited evidence file is unchanged. Same harness, arms and toolchains as §15.34 on the
same Pixel 8 Pro after a system update (`CP4A.261105.040.A1`, kernel `6.1.172`), on battery over Wi-Fi `adb`.

| Arm | Median `TotalTime` (ms) | Stdev (ms) | Untracked launches |
|---|---:|---:|---:|
| XAX | 168.0 | 30.19 | 0 |
| Java + NDK (`clang -O2`) | 166.0 | 30.44 | 0 |
| Java (`javac` + `d8`) | 167.0 | 28.93 | 1 |
| Kotlin (`kotlinc` + R8) | 162.0 | 30.15 | 0 |

90 cold starts per arm in six blocks (`benchmarks/android_counter_twin_rerun_2026-11-11.json`). One Java launch was
not tracked by Android, so the harness withholds its ratios; block medians rose from about 137 to 204 ms as the phone
warmed (39 °C at the end), on every arm alike. XAX against each other arm, one-sided Mann-Whitney: p = 0.57, 0.67 and
0.53 that XAX is faster, so no arm leads. A first run the same evening (medians 143.5 to 146 ms) lost 20 launches per
arm while the screen was off and is not recorded. **Android R4: FAIL** (still a tie; XAX's median is 1.037x the
fastest arm's).

Where the time goes (`benchmarks/android_counter_startup_trace.py`, `atrace` slices of the app process, 12 cold
starts per arm, medians in ms; `android_counter_startup_trace_2026-11-11.json`):

| Slice | XAX | Java + NDK | Java | Kotlin |
|---|---:|---:|---:|---:|
| `bindApplication` | 10.67 | 11.28 | 10.84 | 10.98 |
| `activityStart` | 14.60 | 14.48 | 14.33 | 14.66 |
| of it `performCreate` | 9.37 | 9.71 | 9.64 | 10.22 |
| of it `inflate` | 2.43 | 2.54 | 2.43 | 2.49 |
| `activityResume` | 13.01 | 12.86 | 13.30 | 12.92 |
| first frames (`Choreographer#doFrame`) | 33.12 | 34.43 | 32.49 | 33.37 |
| `TotalTime` | 152.0 | 151.5 | 150.5 | 146.0 |

Everything an arm's own code can touch is inside `performCreate` less `inflate`: 6.8, 7.2, 7.1 and 7.6 ms at the
median, with the same floor on every arm (6.0 to 6.2 ms minimum), and most of that is the framework's own
`Activity.onCreate` and window set-up. No slice separates the arms; the library load and the two 96- and 128-byte
native functions are below what the trace resolves. The rest is process start, `bindApplication`, resume, the first
frames and time outside the app process. No compiler change can move this benchmark by a measurable amount, so the
Android row needs a workload whose time is XAX-generated code (§15.38 is one such measurement, not yet an R4 arm).

#### 15.38 BBC's Android ARM64 executables on a Pixel 8 Pro, before and after ledger 0025 (ADR-394; MEASURED, 2026-11-11)

The first device runs of executables built by the natively built `bbc.exe`. Before: the committed driver after
ledger 0023. After: the driver after ledger 0025. Both compilers build on the Windows host; the executables run on
the phone pinned to the Cortex-X3 core (`taskset 100`); brainfry `e55d457` (`bfnative --target linux-aarch64`) is the
outside arm. Driver: `integration/bfx/transactions/production_driver/native/tools/device_bench.py`; evidence:
`integration/bfx/loop_exit_copies_evidence.json` (raw samples).

| Program (-O1) | Arm | Instructions (M) | Cycles (M) | Wall median (ms) | Bytes |
|---|---|---:|---:|---:|---:|
| mandelbrot | before | 11,992 | 2,863 | 1,171 | 67,944 |
| | after | 10,568 | 2,656 | 1,119 | 74,572 |
| | brainfry | 10,115 | 3,027 | 1,229 | 56,320 |
| factor | before | 587.2 | 152.8 | 220 | 21,816 |
| | after | 525.3 | 139.3 | 209 | 23,608 |
| | brainfry | 525.5 | 164.1 | 215 | 19,008 |
| life | before | 90.2 | 26.8 | 127 | 19,236 |
| | after | 82.0 | 26.1 | 127 | 20,724 |
| | brainfry | 62.7 | 24.1 | 120 | 15,152 |

Instructions and cycles are user-mode `simpleperf stat` counts (median of three; the instruction counts repeat
exactly); wall time is the median of 15 interleaved rounds and includes about 45 ms of process start. After ledger
0025 BBC runs mandelbrot in 0.878x and factor in 0.849x brainfry's cycles; life still trails (1.086x). Correctness:
18 programs at -O0 and -O1, 70 of 72 builds per compiler (mandelbrot -O0 declines in both) and every device run
matches the expected output with exit 0. The host copy of `bbc.exe` has its stack commit patched (OI-56). One
device, one session, on battery; not an R4 claim.

#### 15.39 Linux `chains` after ledger 0033 (OI-58 slot rule; MEASURED, 2026-11-16)

The loop-slot rule of ledger 0033 changes two of the four XAX `chains` executables: `xax_link` (`43211a74…` →
`6698581b…`) and `xax_soa` (`bf6b1e21…` → `b6dc1dea…`). `xax` and `xax_pointer` are unchanged. The new record is
`compiler/benchmarks/oi37_chains_evidence_0033.json` (`linux_chains.EVIDENCE` now names it).
`oi37_chains_evidence.json` is the ADR-212 run on another host (a shared 4-vCPU Xeon at 2.10 GHz) and is kept
unchanged. It still holds the matrix's R4 citation for the old executables until the release re-records the
evidence.

The run was `python -m benchmarks.linux_chains` with `XAX_REQUIRE_NATIVE=1` on `c-x86-loop-slot-writes`
(`2220530`): WSL 2 on a Ryzen 9 5900HS laptop, 31 repetitions and 3 warm-ups, gcc, clang 18.1.3 and rustc 1.97.0.

| arm | median (s) |
|---|---|
| rustc -O3 | 0.154 |
| xax-soa | 0.157 |
| gcc -O2 static | 0.247 |
| gcc -O2 | 0.253 |
| xax-link | 0.254 |
| gcc -O3 | 0.258 |
| clang -O2 | 0.350 |
| xax-pointer | 0.411 |
| xax | 0.421 |

In the new `soa` lookup loop, `found` and `steps` stay in `r8` and `r9`: two loads and two stores fewer per lookup
than the old executable, which kept them at `0x20(%rsp)` and `0x28(%rsp)`. Interleaved on the same host, though, the
old `soa` timed min/median 110.9/151.3 ms against the new one's 125.4/154.1 ms (61 runs; rustc 108.8/147.2 ms). The
loop moved by two bytes, and OI-58 item 4 records up to 25% between placements of the same instructions, so a
few percent here is not attributed to the rule. On this host neither executable leads rustc clearly; the lead needs
more than one placement per arm (OI-58).

#### 15.40 Linux `filestat` after release 0033 (MEASURED, 2026-11-16)

Release 0033's x86-64 changes give the `filestat` executable new bytes (`7a267511…` → `e29f9c30…`). The new record is
`compiler/benchmarks/u1_linux_filestat_evidence_0033.json` (`linux_filestat.EVIDENCE` names it).
`u1_linux_filestat_evidence.json` (the shared Xeon host) is kept unchanged and still holds the matrix's R4 citation.
The run was `python -m benchmarks.linux_filestat` with `XAX_REQUIRE_NATIVE=1` on the release tree: WSL 2 on a Ryzen 9
5900HS, 31 repetitions, a 32 MiB input. Medians: XAX 0.0419 s; gcc -O3 0.0585, clang -O2 0.0599, gcc -O2 static 0.0620,
gcc -O2 0.0622, rustc -O3 0.0624. XAX is 0.716x the fastest other arm, so the lead holds on this host.

#### 15.47 Windows `chains` with a deeper prefetch and a rotated walk (declared 2026-12-23, issue #298)

**Result:** [§15.49](#1549-results-of-the-chains-wasi-browser-and-gpu-runs-measured-2026-12-24-issues-298-299-300-and-301).

Declared before any cited run (ADR-430 (5)). Nothing below has run as evidence. It replaces neither §15.41 nor §15.42.
Amended 2026-12-23, before any cited run: the compiler under test has the deeper prefetch and no loop rotation, which
ADR-501 does not adopt. Arms, placements and analysis are unchanged.
The cited run needs a real Windows host: **BLOCKED** where none is available, and a Wine or Linux timing is a
diagnostic that this declaration does not read.

**Workload.** The `chains` program of `compiler/benchmarks/windows_chains` (1,048,576 inserts, then 1,048,576
successful lookups). Every binary of every arm must write `1048576 9437420` and exit 0 before it is timed.

**Arms.** One cited XAX arm and five baselines, each built at four placements, plus one null arm:

| Arm | Program | Build |
|---|---|---|
| `xax` | the v4 walk (§15.42), as `chains_place.batch` | the compiler under test |
| `gcc-O2`, `gcc-O3` | `chains.c` | `gcc -O2`, `gcc -O3`, each with `-DPAD=p` |
| `gcc-O2-soa`, `gcc-O3-soa` | `chains_soa.c` | `gcc -O2`, `gcc -O3`, each with `-DPAD=p` |
| `rustc-O3` | `chains.rs` | `rustc -C opt-level=3 -C panic=abort -C codegen-units=1`, `--cfg pad="p"` |
| `null` | `../null_c/null.c` | `gcc -O2 -static` (one binary) |

The compiler under test is the Windows compiler that holds the change under test: `out\xaxc2.exe` of
`sh compiler/bootstrap/seed/selfbuild.sh out`, or the release 0060 Windows seed once it is rotated. Its SHA-256 and
those of all binaries, the gcc and rustc versions, the host, power plan and background load are recorded.

**Placements (four per arm).** §15.41 and OI-58 found that code placement moves this workload by more than the margin
sought, so no arm is timed at one address only.

- Baselines: `p` is 0, 16, 32 and 48. `p` bytes of NOPs at the start of `main` move every later loop by `p` bytes.
- XAX: `chains_place.batch` is the v4 form plus a call of a function `@PAD` that returns 0 (`k = 0`);
  `chains_place1.batch` to `chains_place8.batch` replace `@PAD` by one with `k` additions before the 0. For each of
  the four 16-byte slots of a 64-byte line, the arm takes the smallest `k` whose binary has its first `prefetcht0` in
  that slot, judged by disassembly only, before any timing. If `k` of 0 to 8 does not fill all four slots, further
  variants of the same form are added until they are filled, before any timing.

**Harness.** `xbench.exe` from `xbench_request.batch`, built by the compiler under test: 34 rounds, each running all
25 binaries once, the order rotating by one per round; the first 3 rounds are warm-up and are dropped. That gives 31
samples per binary and 124 per arm. Samples are `ticks / 10,000,000` seconds.

**Analysis.** The 124 samples of an arm's four placements are pooled. `xax_verdict` (`compiler/bootstrap/verdict-tool`)
reads the seven pooled arms and applies ADR-430: the declared role is **leadership**; XAX passes when its pooled median
is at most 0.9999x the fastest baseline's pooled median and a one-sided Mann-Whitney test gives p < 0.05. The whole
command set runs **twice** (two separate `xbench` invocations of the same binaries); the workload passes only when both
runs pass. Every placement's own median is reported beside the pooled one. No sample, placement or arm is dropped, and
no run is repeated to change a verdict; a run with a nonzero exit status or wrong output is invalid, is reported, and
is run again whole.

**Evidence.** `compiler/benchmarks/windows_chains_r4_<date>_run1.json` and `_run2.json`: the fields of
`windows_chains_soa_evidence_20261126.json` (`results.<arm>.wall_seconds_samples`, `host`, `method`), plus
`role: "leadership"`, `r4_device`, and each arm's per-placement samples under `placements`. The raw `xbench` output is
committed as `samples_r4_run1.txt` and `samples_r4_run2.txt`. The conversion to JSON is a one-off command, as before.

**Commands** (Windows, `cmd.exe`, from `compiler\benchmarks\windows_chains`; `X` is the compiler under test):

```text
set X=..\..\..\out\xaxc2.exe
mkdir build
git show f114fb45:compiler/integration/bfx/bbc_request.xax > build\bbc_request_f114.xax
%X% edit build\bbc_request_f114.xax chains_place.batch build\place0.xax
%X% verify build\place0.xax build\place0.rej
for /L %k in (1,1,8) do %X% edit build\place0.xax chains_place%k.batch build\place%k.xax && %X% verify build\place%k.xax build\place%k.rej
for /L %k in (0,1,8) do %X% resolve build\place%k.xax build\snap%k.xax && %X% build build\snap%k.xax build\xax%k.exe build\xax%k.provenance
for /L %k in (0,1,8) do llvm-objdump -d --x86-asm-syntax=intel build\xax%k.exe | findstr prefetcht0
for %p in (0 16 32 48) do gcc -O2 -DPAD=%p chains.c -o build\gcc-O2_%p.exe
for %p in (0 16 32 48) do gcc -O3 -DPAD=%p chains.c -o build\gcc-O3_%p.exe
for %p in (0 16 32 48) do gcc -O2 -DPAD=%p chains_soa.c -o build\gcc-O2-soa_%p.exe
for %p in (0 16 32 48) do gcc -O3 -DPAD=%p chains_soa.c -o build\gcc-O3-soa_%p.exe
rustc -C opt-level=3 -C panic=abort -C codegen-units=1 chains.rs -o build\rustc-O3_0.exe
for %p in (16 32 48) do rustc -C opt-level=3 -C panic=abort -C codegen-units=1 --cfg pad=\"%p\" chains.rs -o build\rustc-O3_%p.exe
gcc -O2 -static ..\null_c\null.c -o build\null.exe
%X% edit build\bbc_request_f114.xax xbench_request.batch build\xbench.xax
%X% resolve build\xbench.xax build\xbench_snap.xax && %X% build build\xbench_snap.xax build\xbench.exe build\xbench.provenance
```

Copy the four chosen XAX binaries to `build\xax_0.exe` to `build\xax_3.exe`, then run in `build`, once per run:

```text
xbench.exe null.exe xax_0.exe gcc-O2_0.exe gcc-O3_0.exe gcc-O2-soa_0.exe gcc-O3-soa_0.exe rustc-O3_0.exe xax_1.exe gcc-O2_16.exe gcc-O3_16.exe gcc-O2-soa_16.exe gcc-O3-soa_16.exe rustc-O3_16.exe xax_2.exe gcc-O2_32.exe gcc-O3_32.exe gcc-O2-soa_32.exe gcc-O3-soa_32.exe rustc-O3_32.exe xax_3.exe gcc-O2_48.exe gcc-O3_48.exe gcc-O2-soa_48.exe gcc-O3-soa_48.exe rustc-O3_48.exe >NUL 2>..\samples_r4_run1.txt
```

The verdict, per evidence file:

```text
%X% resolve ..\..\bootstrap\verdict-tool\xax_verdict_windows.xax build\verdict.xax && %X% build build\verdict.xax build\xax_verdict.exe build\verdict.provenance
build\xax_verdict.exe ..\windows_chains_r4_<date>_run1.json build\verdict_run1.txt
```

#### 15.48 Compiler memory with the packed container buffer (declared 2026-12-23, issue #333)

Declared before any cited run. It compares two XAX compilers and makes no claim against another language.

| Item | Declaration |
|---|---|
| Question | Peak resident memory and time of `xaxc edit`, `verify`, `resolve` and `build` before and after ledger `0060-packed-container` (ADR-496) |
| Arms | `before`: the release 0059 Linux seed. `after`: that seed's build of the driver with only this ledger entry added (C1, equal to C2) |
| Input | The same for both arms: the release 0059 driver store, its request and its snapshot (`edit` replaces function `F0` with itself, as `evidence/run.sh` does) |
| Tool | GNU `time -f "%e %U %M %x"`, one process at a time |
| Samples | 5 per arm and command, arms alternating within each round, every sample reported |
| Result | Median peak RSS and its difference in KiB; median wall and user seconds; the size of both compilers. No sample is dropped or repeated |
| Correctness | Both arms must write byte-identical outputs |
| Limits | One cloud virtual machine with 4 cores. User time is the time figure to read; wall time is reported but may include other load |

**Result (MEASURED, 2026-12-23).** Compiler size: 24,231,498 bytes before, 24,448,618 after (+0.9%). Outputs were byte-identical in every round. Medians of 5:

| Command | Peak RSS before (KiB) | after (KiB) | Difference (KiB) | User time before (s) | after (s) | Wall time before (s) | after (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `edit` | 2,360,496 | 2,359,472 | -1,024 | 32.53 | 26.01 | 33.76 | 28.31 |
| `verify` | 1,671,680 | 1,671,204 | -476 | 28.07 | 25.08 | 28.80 | 27.30 |
| `resolve` | 1,803,392 | 1,802,824 | -568 | 29.64 | 26.55 | 30.65 | 29.16 |
| `build` | 2,989,232 | 2,884,208 | -105,024 | 152.93 | 127.31 | 166.33 | 140.14 |

Every sample, in round order (user seconds; peak RSS in KiB):

| Command | Arm | User time | Peak RSS |
|---|---|---|---|
| `edit` | before | 24.30, 25.65, 34.82, 32.53, 37.11 | 2,360,496, 2,360,368, 2,360,240, 2,360,496, 2,360,624 |
| `edit` | after | 26.01, 25.58, 33.51, 23.75, 30.58 | 2,359,644, 2,359,452, 2,359,236, 2,359,472, 2,359,664 |
| `verify` | before | 23.18, 23.85, 38.72, 28.07, 30.78 | 1,671,680, 1,671,552, 1,671,680, 1,671,936, 1,671,680 |
| `verify` | after | 22.61, 25.08, 28.74, 22.35, 28.84 | 1,671,456, 1,671,204, 1,671,068, 1,671,200, 1,671,440 |
| `resolve` | before | 23.99, 26.16, 35.00, 29.64, 33.45 | 1,803,392, 1,803,264, 1,803,264, 1,803,392, 1,803,520 |
| `resolve` | after | 23.96, 27.69, 24.17, 27.77, 26.55 | 1,802,956, 1,802,824, 1,802,636, 1,802,800, 1,803,084 |
| `build` | before | 110.62, 152.93, 146.20, 164.32, 159.27 | 2,989,232, 2,989,232, 2,989,232, 2,989,488, 2,989,488 |
| `build` | after | 122.58, 128.79, 107.86, 162.57, 127.31 | 2,884,560, 2,884,612, 2,883,804, 2,883,852, 2,884,208 |

Read the memory columns only. Other processes shared the machine during the run: user time for one arm of `build` varies by more than 50 s between rounds, more than the difference between the arms, so the times support no claim of a gain or a loss.

#### 15.49 Results of the chains, WASI, browser and GPU runs (MEASURED 2026-12-24, issues #298, #299, #300 and #301)

The four benchmarks declared in §15.47, §15.0e, §15.0f and §15.0g, each run twice as declared, in one session on the
owner's PC (Windows 11 Pro 10.0.26300, Ryzen 9 5900HS, 40 GB, mains power, "Balanced" plan). The PC was idle, WSL was
shut down, and the CPU load read between the parts was 5% to 7%. Every output was correct and every process exited 0. No
run was repeated or dropped. The verdicts are `xax_verdict`'s, computed from the committed files.

**No workload passes.** `chains` passed in one of its two runs, and the declaration needs both. No replacement level
changes.

| Workload | Run | `xax` median | Fastest baseline, median | Ratio | One-sided p | Verdict (ADR-430) |
|---|---:|---:|---|---:|---:|---|
| Windows `chains` | 1 | 77.07 ms | `gcc-O3-soa`, 78.27 ms | 0.985 | 0.00008 | pass |
| | 2 | 77.31 ms | `gcc-O2-soa`, 78.13 ms | 0.989 | 0.07 | fail: not significant |
| WASI `jsonmin` | 1 | 156.5 ms | `clang_wasi`, 58.6 ms | 2.67 | 1 | fail: the samples give role parity |
| | 2 | 156.8 ms | `clang_wasi`, 58.9 ms | 2.66 | 1 | fail: as run 1 |
| Browser `jsonmin` | 1 | 124.0 ms | `clang_emscripten`, 29.4 ms | 4.22 | 1 | fail |
| | 2 | 124.4 ms | `clang_emscripten`, 29.6 ms | 4.20 | 1 | fail |
| GPU kernel, RTX 3060 | 1 | 5.12 µs | `c-glslang`, 5.12 µs | 1.00 | 0.96 | fail |
| | 2 | 5.12 µs | `c-glslang`, 5.12 µs | 1.00 | 0.96 | fail |
| GPU kernel, Radeon | 1 | 87.6 µs | `c-glslang_opt`, 24.2 µs | 3.61 | 1 | fail |
| | 2 | 79.4 µs | `c-glslang`, 23.0 µs | 3.45 | 1 | fail |

- **`chains`.** Code placement still moves the result by more than the lead. Medians per placement, in ms:

  | Arm | Run 1 | Run 2 |
  |---|---|---|
  | `xax`, slots 0 to 3 | 76.7, 75.4, 77.6, 77.6 | 77.0, 75.2, 94.3, 77.6 |
  | `gcc-O2-soa`, pads 0, 16, 32, 48 | 76.9, 79.0, 84.2, 76.6 | 76.7, 80.4, 78.7, 76.9 |
  | `gcc-O3-soa`, pads 0, 16, 32, 48 | 76.9, 78.8, 89.5, 76.8 | 76.9, 92.6, 79.2, 76.8 |

  `xax` is 0.77x `rustc-O3` in both runs. In §15.41 and §15.42 it was behind the gcc twin with the same data layout. The
  chosen XAX binaries are `k` = 0, 1, 6 and 2. The release's later driver changes build the same four binaries.
- **WASI.** Process start and module compilation take about 38 ms of every sample (the `null` arm), more than half of the
  fastest baseline's time, so the declared role does not hold for this input. That stands as the result. Peak working
  set: `xax` 54 MiB, both baselines 60 MiB. Module: `xax` 38,697 bytes, clang 27,873, rustc 51,043.
- **Browser.** Chrome 159.0.8154.113. The whole page (`page_seconds_samples`) takes 0.68 s with `xax` and 0.60 s with both
  baselines. Linear memory: `xax` 34.8 MB, Emscripten 33.7 MB, wasm-bindgen 26.5 MB.
- **GPU.** Most RTX 3060 timestamps differ by a multiple of 1.024 µs, so a dispatch of about 5 µs cannot separate the arms there.
  On the Radeon the difference is clear. The XAX kernel checks every load and store, and the others do not (§15.0g); how much of
  the difference that explains was not measured.
- **Evidence** (`compiler/benchmarks/`): `windows_chains_r4_2026-12-24_run1.json` and `_run2.json` with the raw
  `windows_chains/samples_r4_run1.txt` and `_run2.txt`; `wasi_jsonmin_evidence.json` and `_run2.json`;
  `web_jsonmin_evidence.json` and `_run2.json`; `vulkan_gpu_fingerprint_rtx3060_run1.json`, `_run2.json`,
  `vulkan_gpu_fingerprint_radeon_run1.json` and `_run2.json`.

#### 15.50 The chains, WASI, browser and GPU runs again, with the release 0061 compiler (declared 2026-12-25, issues #298, #299, #300 and #301)

Declared before any cited run (ADR-430 (5)). Section 15.49 stands as recorded. These runs repeat its four benchmarks
because the compiler changed. Workloads, arms, baselines, protocols, roles, verdicts and commands are those of
[§15.47](#1547-windows-chains-with-a-deeper-prefetch-and-a-rotated-walk-declared-2026-12-23-issue-298) and §15.0e to
§15.0g, except for the following.

- **Compiler under test.** The release 0061 seeds: the Windows seed after its rotation. It has ADR-525 (Wasm blocks and
  loops), ADR-526 (SPIR-V loops written twice) and ADR-527 (placement of short loops in PE images). The `xax` arms are
  built with it from the same inputs as in §15.49.
- **GPU sample.** One timestamp pair covers 256 dispatches of the arm with a compute-to-compute barrier between them
  (the [host](compiler/benchmarks/vulkan_gpu/README.md) since 2026-12-25), not one: the RTX 3060's timestamps step by
  1.024 us, a fifth of one dispatch. A sample is the pair's difference divided by 256. It applies to all arms.
- **`chains` placements.** The slot rule is unchanged: the smallest `k` for each slot of the first `prefetcht0`. The
  baselines keep their four pads.
- **Evidence files** (`compiler/benchmarks/`): `windows_chains_r4_<date>_run1.json` and `_run2.json`;
  `wasi_jsonmin_0061_run1.json`, `_run2.json`; `web_jsonmin_0061_run1.json`, `_run2.json`;
  `vulkan_gpu_fingerprint_0061_<rtx3060|radeon>_run1.json`, `_run2.json`.
- **Known before the runs** (diagnostics made while the compiler was changed, not cited): WASI and browser `jsonmin`
  came within about 10% of the C baseline, the Radeon kernel within about 2% and the RTX 3060 kernel within about 5% of
  GLSL without checks. A leadership verdict is therefore not expected for these three.
- **NOT RUN.** Every cited run.

**Result:** [§15.51](#1551-results-of-the-runs-with-the-release-0061-compiler-measured-2026-12-25-issues-298-299-300-and-301).

#### 15.51 Results of the runs with the release 0061 compiler (MEASURED 2026-12-25, issues #298, #299, #300 and #301)

The runs declared in §15.50, each made twice in one session on the owner's PC (Windows 11 Pro 10.0.26300, Ryzen 9
5900HS, 40 GB, mains power, "Balanced" plan) with WSL shut down and no build or suite running. Other programs were open:
the CPU load read for five seconds before each run averaged 3% to 18% (`load_before` in each file), more than in §15.49.
Every output was correct and every process exited 0. No run was repeated or dropped. The verdicts are `xax_verdict`'s,
computed from the committed files. The compiler is the release 0061 Windows seed (`8490916f…`).

**Windows `chains` passes in both runs.** The other three do not pass a leadership verdict, as §15.50 expected, but the
large gaps of §15.49 are gone. No replacement level changes: `windows-x86_64-pe` still lacks R5, and levels are cumulative.

| Workload | Run | `xax` median | Fastest baseline, median | Ratio | §15.49 | One-sided p | Verdict (ADR-430) |
|---|---:|---:|---|---:|---:|---:|---|
| Windows `chains` | 1 | 74.79 ms | `gcc-O2-soa`, 78.38 ms | 0.954 | 0.985 | 0.002 | pass |
| | 2 | 69.59 ms | `gcc-O3-soa`, 72.77 ms | 0.956 | 0.989 | < 0.000001 | pass |
| WASI `jsonmin` | 1 | 62.74 ms | `clang_wasi`, 62.18 ms | 1.009 | 2.67 | 0.91 | fail: the samples give role parity |
| | 2 | 62.51 ms | `clang_wasi`, 59.96 ms | 1.043 | 2.66 | 1 | fail: as run 1 |
| Browser `jsonmin` | 1 | 32.92 ms | `clang_emscripten`, 29.52 ms | 1.115 | 4.22 | 1 | fail |
| | 2 | 30.92 ms | `clang_emscripten`, 28.64 ms | 1.079 | 4.20 | 1 | fail |
| GPU kernel, RTX 3060 | 1 | 3.572 µs | `c-glslang_opt`, 3.428 µs | 1.042 | 1.00 | 1 | fail |
| | 2 | 3.604 µs | `c-glslang`, 3.456 µs | 1.043 | 1.00 | 1 | fail |
| GPU kernel, Radeon | 1 | 26.56 µs | `dxc`, 26.30 µs | 1.010 | 3.61 | 0.73 | fail |
| | 2 | 26.10 µs | `c-glslang`, 25.74 µs | 1.014 | 3.45 | 0.78 | fail |

- **`chains`.** Medians per placement, in ms:

  | Arm | Run 1 | Run 2 |
  |---|---|---|
  | `xax`, slots 0 to 3 | 75.6, 74.1, 75.6, 74.8 | 68.6, 69.2, 70.3, 69.6 |
  | `gcc-O2-soa`, pads 0, 16, 32, 48 | 75.7, 78.3, 80.7, 78.8 | 71.7, 73.8, 74.2, 71.9 |
  | `gcc-O3-soa`, pads 0, 16, 32, 48 | 75.9, 82.5, 81.5, 78.8 | 71.6, 73.0, 73.9, 71.7 |

  The four XAX placements differ by at most 1.7 ms, because ADR-527 gives the walk loop the same place in each. In run 1
  the lead over gcc's best placement alone is under 2%, and that run was noisier: the plain `gcc-O3` arm took 155 ms in it and
  101 ms in run 2. `xax` is 0.75x and 0.77x `rustc-O3`. The XAX binaries are `k` = 0, 1, 6 and 2.
- **WASI.** Without the `null` arm's 39.7 and 38.2 ms, `xax` is 1.02x and 1.12x clang. Peak working set: `xax` 53 MiB, both
  baselines 60 MiB. Module: `xax` 9,863 bytes (38,697 in §15.49), clang 27,873, rustc 51,043.
- **Browser.** Chrome 159. The whole page takes 0.62 and 0.57 s with `xax`, 0.64 and 0.58 s with Emscripten. Page and
  scripts: `xax` 12,453 bytes, Emscripten 24,295, wasm-bindgen 33,476. Linear memory as in §15.49.
- **GPU.** With 256 dispatches in one sample the RTX 3060 separates the arms: §15.49's 1.00 came from its timestamp steps, so
  1.04 is not a regression. On the Radeon no baseline is significantly faster than `xax`. A sample now includes a barrier for
  each dispatch, so its times do not compare with §15.49's. The XAX kernel checks every access; the baselines check none.
- **NOT RUN.** Firefox; any other machine.
- **Evidence** (`compiler/benchmarks/`): the files named in §15.50, dated 2026-12-25 for `chains`, whose raw samples are
  `windows_chains/samples_r4_0061_run1.txt` and `_run2.txt`.

#### 15.52 Compiler time with block merging and loop membership done once (declared 2026-12-25, issue #502)

Declared before any cited run. It compares two XAX compilers and makes no claim against another language.

| Item | Declaration |
|---|---|
| Question | Time and peak resident memory of `xaxc build`, `verify` and `edit` before and after ledger `0062-loop-members` and `0062-merge-blocks-once` |
| Arms | `before`: the release 0061 Linux seed. `after`: that seed's build of the driver with only these two ledger entries added (C1, equal to C2) |
| Input | The same for both arms: the release 0061 driver store and the snapshot of its request (`edit` replaces function `F0` with itself, as `evidence/run.sh` does) |
| Tool | GNU `time -f "%e %U %M %x"`, one process at a time |
| Samples | 5 per arm and command, arms alternating within each round, every sample reported |
| Result | Median user and wall seconds; median peak RSS in KiB; the size of both compilers. No sample is dropped or repeated |
| Correctness | Both arms must write byte-identical outputs |
| Limits | One WSL 2 virtual machine on the owner's PC. User time is the time figure to read; wall time may include other load |

**Result (MEASURED 2026-12-25).** The compiler builds itself in 43% less user time. `verify` and `edit` change little. All
outputs of the two arms were byte-identical in every round, and every exit status was 0.

| Command | Arm | User s (median) | Wall s (median) | Peak RSS KiB (median) |
|---|---|---:|---:|---:|
| `build` | before | 89.77 | 91.65 | 2941248 |
| `build` | after | 50.86 | 51.71 | 2930392 |
| `verify` | before | 16.70 | 18.26 | 1708608 |
| `verify` | after | 16.17 | 18.14 | 1691288 |
| `edit` | before | 17.83 | 19.01 | 2405888 |
| `edit` | after | 17.68 | 18.12 | 2391312 |

The compiler grows from 25,438,986 to 25,442,314 bytes. All samples, in the order of the rounds:

| Command | Arm | User s | Wall s |
|---|---|---|---|
| `build` | before | 89.61, 89.77, 89.55, 90.44, 95.35 | 91.30, 91.65, 91.25, 92.23, 97.94 |
| `build` | after | 50.71, 50.76, 50.86, 50.94, 52.31 | 51.58, 51.71, 51.68, 54.51, 53.61 |
| `verify` | before | 16.24, 16.70, 16.19, 16.77, 17.84 | 15.86, 18.58, 18.26, 18.98, 18.07 |
| `verify` | after | 16.17, 16.17, 16.09, 16.10, 16.41 | 18.14, 18.08, 18.29, 15.77, 18.82 |
| `edit` | before | 17.80, 17.83, 17.73, 18.55, 22.74 | 20.29, 18.04, 18.13, 19.01, 23.40 |
| `edit` | after | 17.69, 17.65, 17.68, 17.62, 18.97 | 18.20, 18.00, 17.88, 18.12, 20.31 |

Other work on the same PC (making Git worktrees) overlapped the fourth and fifth rounds; the first `edit` sample of round 5
shows it. An earlier start of the run used a rejected `edit` batch; it was stopped after two samples, and none of its samples
is used. SHA-256: `before` `2cfba12ac70d583a…`, `after` `c858215d6b854eaa…`.

## Part III — Host setup

### Host setup for the full test and benchmark suite

Tests that need a host tool skip when it is absent; skipped is not passed. The complete host environment on Ubuntu 24.04 x86-64:

```bash
pip install -U --ignore-installed setuptools wheel   # Debian's patched setuptools fails the wheel test
pip install vulkan
# busybox must be the dynamic build, not busybox-static (the OI-24 sandbox test resolves its shared libraries)
sudo apt-get install qemu-user qemu-user-static qemu-system-arm gcc-aarch64-linux-gnu \
    libc6-dev-arm64-cross spirv-tools glslang-tools mesa-vulkan-drivers libvulkan1 \
    wine64 mingw-w64 busybox zlib1g-dev e2fsprogs unzip curl time \
    clang llvm lld default-jdk-headless nodejs
# arm64 zlib for the qemu-aarch64 sysroot (filestat's libz.so.1 crc32 import)
curl -sSfLO http://ports.ubuntu.com/ubuntu-ports/pool/main/z/zlib/zlib1g_1.3.dfsg-3.1ubuntu2_arm64.deb
dpkg-deb -x zlib1g_*_arm64.deb zlib-arm64 && sudo cp -a zlib-arm64/usr/lib/aarch64-linux-gnu/libz.so* /usr/aarch64-linux-gnu/lib/
# Android 14 system image, NDK r28c, build-tools, platform, libxposed API (pinned, ~1 GB) into /opt/android
sudo python compiler/integration/android/make_android_root.py
curl --proto '=https' -sSf https://sh.rustup.rs | sh -s -- -y   # rustc twins for the multi-language benchmark rule
```

`..` must be on `PYTHONPATH` because some tests import `compiler.benchmarks.*`. What still cannot run on such a host: the Windows-host PE execution test (Wine covers the rest). The Android device oracles in [`compiler/integration/android/`](compiler/integration/android/README.md) need `adb` and a device or an x86_64 Android emulator image with ARM translation. Emulator runs are correctness evidence only.

With an arm64 Android device on `adb` (ADR-253, ADR-254): `XAX_AARCH64_ADB=1` runs the Linux AArch64 runtime tests on the device's kernel (static images only; needs `ANDROID_NDK_HOME` for the exit-status helper); `python -m benchmarks.android_jsonmin --write` needs the NDK and `rustc` with the `aarch64-linux-android` target (`RUSTC` names it); `python -m benchmarks.bench_android_counter_twin --device` also needs `KOTLIN_HOME` (a kotlinc distribution: `lib/kotlin-compiler.jar`, `lib/kotlin-stdlib.jar`) and a JDK with `javac` and `keytool`. On Windows, Git Bash rewrites `/data/...` arguments unless `MSYS_NO_PATHCONV=1` is set.

#### 15.41 Windows `chains` re-measured with the 0043 seed, and a placement test (MEASURED, 2026-11-26)

This is Windows 11 on a Ryzen 9 5900HS on AC power with the Balanced plan, using `xbench.exe` (34 rounds, the arms
interleaved, 3 warm-up rounds, 31 samples per arm). The XAX binary is the one measured on 2026-11-12: the 0043 seed
builds it byte for byte.

| File | Fastest non-XAX arm | XAX ratio | p (XAX faster) |
| --- | --- | ---: | ---: |
| `windows_chains_soa_evidence_20261126.json` (run 9) | `gcc-O2-soa` 92.0 ms | 1.167 | 1.0 |
| run 10 (`samples_run10.txt`) | `gcc-O3-soa` 91.0 ms | 1.149 | 1.0 |
| `windows_chains_placement_evidence_20261126.json` (run 1) | `gcc-O2-soa` 93.1 ms | 1.122 | 1.0 |
| placement run 2 (`placement_run2.txt`) | `gcc-O2-soa` 90.2 ms | 1.140 | 1.0 |

XAX leads `rustc -O3` (0.93x to 0.94x). R4 stays withheld.

The placement runs add two arms:

- `gcc -falign-loops=32/64`, which moves the C twin by 2 to 7%;
- the XAX batch without the `bit.or` workaround (OI-58 item 1, no longer needed since ledger 0033).

The second arm runs 3 fewer instructions per lookup, yet it is slower: 1.216x and 1.173x. Every arm ran faster
than on 2026-11-12, by about 20%; the background load was lower.

#### 15.42 Windows `chains`, the v4 program form (MEASURED, 2026-11-27)

`windows_chains_v4_evidence_20261127.json`, same host and harness as 15.41. `xax-v4`
(`windows_chains/chains_v4_request.batch`, OI-58 2026-11-27) reads keys and links from views wide enough that
every 32-bit link is in bounds. The views are reserved and committed on touch (ADR-400), so the walk carries no
mask and no check and keeps the ADR-211 prefetch.

| Run | Fastest non-XAX arm | `xax-v4` | committed batch | p (v4 faster) |
| --- | --- | ---: | ---: | ---: |
| 1 | `gcc-O3-soa` 103.5 ms | 1.128 | 1.138 | 0.995 |
| 2 (`v4_run2.txt`) | `gcc-O3-soa` 97.1 ms | 1.182 | 1.216 | 1.0 |

R4 stays withheld. All arms ran 5 to 15% slower than in 15.41.

#### 15.43 Android counter cold start and AArch64 `jsonmin` on two phones; the DEX-only XAX counter (ADR-430 evidence; MEASURED, 2026-11-26/27)

Does not supersede §15.34 or §15.35: their cited files are unchanged, and none of these files is cited by the matrix
(ADR-430 needs a declared null arm and a leadership workload). The devices are kept apart and never pooled: Pixel 8 Pro
(Android 17, `sched_pixel`) and the original Pixel (sailfish, LineageOS 15 / API 35, `interactive`; a second user runs
in the background). Both were charging with the screen held on (`svc power stayon true`); each file records the
phone's battery, governor and temperatures before and after. Harnesses ran unchanged from Windows 11 over wireless
`adb`, one `ANDROID_SERIAL` per phone, both phones at once; toolchains as §15.34 (`javac 25.0.3`, Kotlin 2.3.10, NDK
`28.2.13676358`, build-tools 36.0.0), `rustc 1.99.1`. The twin APKs and the XAX APK are byte-identical to §15.34's.

Counter cold start, 6 fresh-install blocks × 15 rounds, 90 starts per arm (median `TotalTime`, ms):

| Device | XAX | Java + NDK | Java (d8) | Kotlin (R8) | XAX vs fastest | Smallest p, baseline faster |
|---|---:|---:|---:|---:|---:|---:|
| Pixel 8 Pro (`android_counter_twin_pixel8pro_2026-11-26.json`) | 198.0 | 198.0 | 194.0 | 196.0 | 1.0206 | 0.10 (Java) |
| Pixel (`android_counter_twin_pixel1_2026-11-26.json`) | 316.5 | 314.5 | 313.5 | 312.0 | 1.0144 | 0.15 (Kotlin) |

A tie on both phones, as in §15.34. AArch64 `jsonmin`, 101 rounds, pinned to one big core (median, ms; p < 1e-6):

| Device | XAX | `clang -O2 -static` | `clang -O2` | `rustc -O3` | XAX vs fastest |
|---|---:|---:|---:|---:|---:|
| Pixel 8 Pro, cpu8 (`android_jsonmin_pixel8pro_2026-11-26.json`; thermal status 1) | 58.90 | 62.09 | 68.69 | 75.94 | 0.949 |
| Pixel, cpu3 (`android_jsonmin_pixel1_cpu8_2026-11-26.json`) | 79.71 | 89.87 | 100.88 | 121.15 | 0.887 |

The XAX image is §15.35's (`049cf5ee…`). Under ADR-430 this is Linux AArch64 evidence, not an Android-application workload.

Start-up phases (`android_counter_startup_phases_2026-11-26.json`): atrace of 12 cold starts per arm per phone. XAX's
only work of its own is its JNI library load: `dlopen` of `libxaxcounter.so` takes 0.42 ms on the Pixel 8 Pro and
1.02 ms on the Pixel (the Java + NDK twin's library: 0.42 and 1.04 ms). No other phase differs beyond the noise of
12 launches; the rest is framework work (`bindApplication`, the default theme's decor, the first frame).

The DEX-only XAX counter (`android_counter_dex_pixel1_2026-11-27.json`): `xax_android_counter.counter_dex` (the
JVM class-file backend lowered to DEX, file I/O through `android.system.Os`, one `classes.dex`, no native library),
installed as `xax.counter.dex`, against the three twins on the Pixel. Six single-block harness runs of 100 rounds
(600 starts per arm), install order rotated by block:

| Arm | Median `TotalTime` (ms) | Stdev (ms) |
|---|---:|---:|
| XAX DEX-only | 303.0 | 39.9 |
| Java + NDK | 304.5 | 39.2 |
| Java (d8) | 300.5 | 37.7 |
| Kotlin (R8) | 299.5 | 40.7 |

XAX is 1.0117x Kotlin (p = 0.97 that XAX is faster); removing the library load does not move cold start. Block
medians of one arm move by about ±8 ms between installs. An exploratory run of 60 starts per arm (in the same file)
had looked like a lead over Java (p = 0.03); the larger run does not confirm it. The APK is not committed; the file
gives its SHA-256 and how it was built.

#### 15.44 Android counter cold-start parity on the Pixel, with the null arm (ADR-430; MEASURED, 2026-11-27)

The first run of §15.0c's declared protocol, on the Pixel (sailfish) only; the Pixel 8 Pro is BLOCKED (in use,
unplugged and hot). `android_counter_parity_pixel1_2026-11-27.json`: six blocks of 15 rounds, 90 starts per arm, no
block retried, phone on AC at 41.7 to 43.7 °C.

| Arm | Median `TotalTime` (ms) | p that it is faster than XAX |
|---|---:|---:|
| XAX (`android_counter_activity.apk`) | 306.0 | — |
| Java + NDK | 308.0 | 0.70 |
| Java (d8) | 304.5 | 0.35 |
| Kotlin (R8) | 304.0 | 0.59 |
| null | 304.5 | — |

Role, derived from the baselines and the null arm (ADR-430 (2)): the fastest baseline, Kotlin, is not slower than the
null arm (its own time is −0.2% of its median; p = 0.15), so the role is parity, as declared. Parity verdict
(ADR-430 (3)): no baseline is significantly faster than XAX (smallest p = 0.35); XAX is 1.0066x Kotlin. The validator
does not read this file yet (ADR-430 is not implemented), so ADR-207 still decides and no level changes.

#### 15.45 Android counter cold-start parity on the Pixel 8 Pro: parity fails (ADR-430; MEASURED, 2026-11-27)

§15.0c's declared protocol on the Pixel 8 Pro (husky, Android 17): `android_counter_parity_pixel8pro_2026-11-27.json`,
six blocks of 15 rounds, 90 starts per arm, phone on AC, thermal status 1 (light) before the first and the last block.
Block 5 was rerun: in its first attempt the phone dozed and locked, and starts returned no `TotalTime`.

| Arm | Median `TotalTime` (ms) | p that it is faster than XAX |
|---|---:|---:|
| XAX (`android_counter_activity.apk`) | 189.0 | — |
| Java + NDK | 188.0 | 0.28 |
| Java (d8) | 185.5 | 0.0086 |
| Kotlin (R8) | 186.0 | 0.059 |
| null | 186.0 | — |

The derived role is parity (Java's own time over the null arm is −0.3% of its median). The parity verdict fails:
Java (d8) is significantly faster than XAX (XAX 1.0189x). `compiler/bootstrap/verdict-tool` and the Python reference
give the same verdict. Block 0 was about 30 ms faster for every arm than blocks 1 to 5. With the Pixel's pass (§15.44),
the counter workload passes on one device and fails on the other (ADR-430 (6)).

#### 15.46 Null-arm re-measurement of the R6 rows' R4 evidence: four pass, `chains` fails (ADR-430, OI-70 N6; MEASURED, 2026-12-16)

The runs §15.0d declares, on the hosts it names. Every file holds an arm named `null`, `role` (`leadership`, as
declared) and `r4_device`. Verdicts are `compiler/bootstrap/verdict-tool`'s ADR-430 line (the release 0055 Windows
seed's build of #402's store); its ADR-207 line now fails every file, because it counts the null arm as a baseline.

| New file | Fastest baseline (median) | Null arm | Baseline's own time | XAX median | XAX / baseline | ADR-430 |
|---|---:|---:|---:|---:|---:|---|
| `u1_linux_filestat_null_2026-12-16.json` | gcc -O3, 69.5 ms | 0.6 ms | 99.1% | 50.3 ms | 0.724 | leadership, pass |
| `oi37_chains_null_2026-12-16.json` | rustc -O3, 193.5 ms | 0.5 ms | 99.7% | `xax-soa` 188.3 ms, `xax` 529.3 ms | 0.973, 2.735 | leadership, **fail** |
| `jsonmin_null_2026-12-16.json` | clang -O2, 23.1 ms | 0.6 ms | 97.4% | 19.5 ms | 0.846 | leadership, pass |
| `jvm_jsonmin_null_2026-12-16.json` | javac, 129.9 ms | 38.7 ms | 70.2% | 108.2 ms | 0.833 | leadership, pass |
| `android_jsonmin_null_pixel8pro_2026-12-16.json` | clang -O2 -static, 59.8 ms | 3.3 ms | 94.5% | 57.1 ms | 0.955 | leadership, pass |

- **`chains` fails on this host.** No XAX arm is significantly faster than rustc at Holm's level over the four XAX
  arms (`xax-soa` is 0.973x). The `xax` arm, index links with checked access, is 2.7x rustc here; on the cited
  file's Xeon it was 2.04x rustc, and the cited R4 came from `xax-soa` (0.911x). The artifacts are the cited
  file's, byte for byte (`b86b9055…`). Under ADR-430 (4) the `linux-x86_64` row's R4 needs this workload to pass on
  the device it is scoped to, so it does not hold on this host.
- **Declaration slip.** §15.0d names `xax` as `chains`' cited arm; the cited file's R4 rested on `xax-soa`. The
  verdict does not depend on it: it tests all four XAX arms with Holm's correction, and none passes.
- **Artifacts.** The Pixel 8 Pro image (`049cf5ee…`) and the `chains` images are the cited files'. The current
  reference compiler builds other x86-64 images for `filestat` (`e29f9c30…`, cited `7a267511…`) and `jsonmin`
  (`68035ee8…`, cited `a4f7a202…`); the JVM harness records no artifact digest.
- **JVM harness.** `bench_jvm_jsonmin.py` from `591da7a^` with three additions, not committed: the null arm, 31
  timed rounds, and an output path.
- **Hosts.** WSL 2 for the x86-64 and JVM files; the Pixel 8 Pro ran on battery (41%, not charging) with its
  screen on, thermal status 0 before and after.
- **Not run:** the Pixel (sailfish) file, BLOCKED because the phone was not connected to adb on 2026-12-16.

