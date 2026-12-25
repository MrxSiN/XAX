# XAX — Xenial Agent Xenogenesis

**An AI-native programming language. Meaning is the source.**

![Status](https://img.shields.io/badge/status-pre--1.0%2C%20self--hosting-blue)
![Runtime](https://img.shields.io/badge/runtime-none-brightgreen)
![Hosts](https://img.shields.io/badge/hosts-Linux%20%7C%20Windows-informational)

XAX has no text syntax. A program is a verified **semantic graph**. AI agents read the smallest part they need, send a
small typed edit, and the compiler verifies it and builds machine code or a platform artifact directly.

## What XAX already does

- **Compiles itself, natively.** The XAX compiler is an XAX program. It rebuilds itself byte for byte on Linux and on
  Windows, and the shipped compiler needs no Python, C toolchain or runtime.
- **One program, many targets, no toolchain in between.** The same compiler writes Linux ELF, Windows PE, signed Android
  APKs, JVM JARs, WebAssembly, browser pages and SPIR-V GPU modules that run on real GPUs.
- **Edited by AI, not regenerated.** Changes are small typed transactions against a content-addressed graph; the
  compiler verifies each one before it lands. Apps written 100% in XAX (`xb64`, `xcksum`, `xwc`) match the standard
  tools and shipped later releases through single transactions.
- **Zero hidden runtime cost.** No mandatory GC, allocator, VM, exceptions or runtime library: you pay only for what a
  program uses.

The goal: one small language that can build what C, Rust, Java, Kotlin, Swift, JavaScript, Python and others build
today, from firmware to apps to GPU kernels.

## Contents

- [What XAX already does](#what-xax-already-does)
- [Overview](#overview)
- [Status](#status)
- [Getting started](#getting-started)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [BFX integration](#bfx-integration)
- [Contributing](#contributing)

## Overview

### How it works

```text
intent -> AI -> small semantic edit -> verified XAX graph -> optimize -> target artifact
```

The same flow as a diagram:

```mermaid
flowchart LR
  A[intent] --> B[AI] --> C[small semantic edit] --> D[verified XAX graph] --> E[optimize] --> F[target artifact]
```

### Design

- **Tiny kernel**: values, arithmetic, aggregates, control, calls, memory, resources, effects, atomics, target ops,
  compile-time meta.
- **Everything else is a library or package**: strings, collections, objects, async, GC — you pay only for what you use.
- **Platforms are packages**: ABI, OS, and target packages lower the same semantics to ELF, PE, DEX/APK, JVM class
  files, WebAssembly, SPIR-V, and raw images.

## Status

Pre-1.0 and self-hosting. The compiler, its verifier, code generators, platform containers, release tooling and
correctness oracle are XAX programs; Python remains only in the test suite, some benchmarks and the reference compiler
the tests compare against, and is being retired ([OI-70](XAX_OPEN_ISSUES.md)).

### Replacement levels

A platform gets a level only when evidence exists. Levels are cumulative. Full rules: [`XAX_SPEC.md`](XAX_SPEC.md)
§21.2. Performance leadership is the last level ([ADR-482](XAX_DECISIONS.md)).

| Level | Meaning |
|---|---|
| R0 | The workload can be expressed exactly in XAX |
| R1 | XAX builds a target artifact that runs |
| R2 | Platform ABI, system APIs, and libraries work |
| R3 | A real application runs |
| R4 | An AI maintains the app through semantic transactions |
| R5 | A complete app is built and maintained 100% in XAX |
| R6 | **Faster**: median time ≤ 0.9999× the fastest build in any other language, with a real (not noise) advantage |

### Targets

Generated from [`XAX_REPLACEMENT_MATRIX.json`](XAX_REPLACEMENT_MATRIX.json). "—" means not started.

<!-- xax-status:targets -->
| Target | Matrix id | Level | Status |
|---|---|---|---|
| AArch64 Linux | `linux-aarch64` | R6 | Native ELF executables. On a Pixel 8 Pro, jsonmin beats NDK clang and rustc (ADR-254, ADR-430). An AI maintained it on-device (ADR-258). `xcksum` is 100% XAX and matches toybox cksum (ADR-258). |
| JVM | `jvm` | R6 | Direct class files and JARs calling the JDK. jsonmin runs 0.83x javac (ADR-430). An AI maintained it through one transaction (ADR-209). `xwc` is 100% XAX and matches GNU wc (ADR-257). |
| x86-64 Linux | `linux-x86_64` | R5 | Native ELF executables. An AI maintained one app through semantic transactions (ADR-213). `xb64` is 100% XAX (ADR-210). Faster than C and Rust on filestat and jsonmin, but not on chains under the null-arm rule, so R6 is not held (ADR-430). |
| x86-64 Windows | `windows-x86_64-pe` | R4 | Native PE32+ executables run on Windows 11. The production compiler runs there and builds itself byte for byte (ADR-397). Measured against gcc and rustc on one workload: ahead of both (0.95x the fastest gcc build); the row stays at R4 because it lacks R5. An AI maintained one app there through a native edit (R4). |
| Android (arm64-v8a) | `android-arm64` | R4 | Signed APKs with DEX, JNI and libxposed modules, run on Pixel 8 Pro. An AI maintained one app through semantic transactions (ADR-255). Cold start ties the Java and Kotlin versions, so performance leadership (R6) is not held (ADR-253). |
| AArch64 bare metal | `aarch64-baremetal` | R3 | Bare-metal images with a QEMU board package; run under QEMU only. |
| WebAssembly + WASI | `wasm32-wasi` | R3 | WebAssembly modules with basic WASI imports; run under Node.js. |
| Browser (WebAssembly + generated glue) | `browser-web` | R3 | WebAssembly page with generated JavaScript glue; four DOM bindings run. |
| GPU (SPIR-V/Vulkan; PTX, Metal, DXIL planned) | `gpu-spirv-cuda-metal-dxil` | R3 | SPIR-V compute modules built by the production compiler run on an RTX 3060 and an AMD iGPU, driven by an XAX Windows host program through vulkan-1.dll; integers only. |
| RISC-V (RV64IM) | `riscv64` | R1 | Raw RV64IM images; run under the Unicorn emulator. |
| macOS / iOS / iPadOS / watchOS / tvOS / visionOS | `macos-ios-apple` | — | Not started. |
| .NET CLI/CLR | `dotnet-clr` | — | Not started. |
| RTOS / embedded MCU (Cortex-M, RISC-V MCU) | `rtos-embedded-mcu` | — | Not started. |
| BSD / other Unix | `bsd-unix` | — | Not started. |
<!-- /xax-status:targets -->

### Self-hosting

On Linux x86-64 the XAX compiler rebuilds itself byte for byte, and its seed needs no Python. The self-built compiler
builds Linux and Windows executables, bare-metal, RISC-V and WebAssembly images, SPIR-V modules, browser pages, JVM JARs
signed and unsigned Android APKs and libxposed JVM modules: everything `build` makes (S15, ADR-358). The whole compiler's
bootstrap levels are derived from its executed record (S15g). The self-hosting steps
(S0-S15) and the bootstrap levels (B0-B6) are tracked in [`XAX_IMPLEMENTATION_ROADMAP.md`](XAX_IMPLEMENTATION_ROADMAP.md)
and [`compiler/bootstrap/README.md`](compiler/bootstrap/README.md).

### Recent results

Details in [`XAX_BENCHMARKS.md`](XAX_BENCHMARKS.md).

- **Linux x86-64**: faster than the fastest C/Rust build on `filestat` (0.72x gcc) and `jsonmin` (0.85x clang),
  but not on `chains` under the null-arm rule (ADR-430), so the row holds R5, not R6. `xb64` is 100% XAX.
- **Linux AArch64 is R6**: `jsonmin` beats NDK clang and rustc on a Pixel 8 Pro. `xcksum` is 100% XAX.
- **JVM is R6**: `jsonmin` runs 0.83x javac. `xwc` is 100% XAX.
- **XAX-only apps**: `xb64`, `xcksum` and `xwc` match the standard tools, and each shipped a second release through one
  transaction.
- **Android**: every unsigned APK profile is built by one XAX program, which decodes the package's carriers, decides
  their rules and chains the native-code, container, manifest and DEX programs (ADR-355). The self-built compiler
  builds them with it (ADR-356) and signs them with the XAX APK signer (ADR-357).

## Getting started

### Requirements

The production compiler is the native seed: `compiler/bootstrap/seed/xaxc-linux-x86_64` (Linux x86-64) and
`compiler/bootstrap/windows/xaxc-windows-x86_64.exe`, pinned by `compiler/bootstrap/RELEASES`; it needs no Python.
The test suite and the Python reference compiler (the oracle the tests compare against) need Python 3.11+, with no
third-party runtime dependencies.

### Install and test

1. Enter the compiler directory:

   ```bash
   cd compiler
   ```

2. Install the package with its test dependencies:

   ```bash
   pip install -e '.[test]'
   ```

3. Run the test suite:

   ```bash
   python -m pytest -n 2 tests
   ```

The native compiler's commands are `edit`, `verify`, `resolve` and `build`
(`bootstrap/seed/xaxc-linux-x86_64 build <snapshot> <image> <provenance>`); the `xaxc` the install puts on `PATH`
is the Python reference.

Size `-n` from memory, not CPU count: one worker has peaked at 9.5 GB. Tests that need a missing host tool (QEMU,
Wine, JDK, Android tools, …) are skipped; skipped is not passed. Full host setup:
[`XAX_BENCHMARKS.md`](XAX_BENCHMARKS.md#host-setup-for-the-full-test-and-benchmark-suite).

### For AI agents

Start at [`AGENTS.md`](AGENTS.md); it routes to [`docs/09_AI_PROTOCOL.md`](docs/09_AI_PROTOCOL.md) and the rest.

## Repository layout

| Path | Contents |
|---|---|
| [`docs/`](docs/) | The normative documentation (index: [`docs/README.md`](docs/README.md)) |
| [`compiler/src/`](compiler/src/) | The native compiler's Python-side runners and tooling: in-process native images (`xax_native`), the frozen self-hosting programs' runners (`xax_selfhost_*`), the evolution ledger and seed tools, status derivation |
| [`compiler/reference/`](compiler/reference/) | The Python reference compiler (`xaxc`, `xax_compiler`, backends, workspace): the bootstrap implementation tests compare the native compiler against |
| [`compiler/bootstrap/`](compiler/bootstrap/) | The committed XAX program stores, the seeds, the evolution ledger and the bootstrap evidence |
| [`compiler/tests/`](compiler/tests/) | The test suite |
| [`compiler/benchmarks/`](compiler/benchmarks/) | Benchmarks, evidence runners and their recorded results |
| [`compiler/integration/`](compiler/integration/) | External integrations and platform helpers: `android/`, `bfx/` (BFX), `construct/`, `mcp/`, `windows_helpers/` |
| `XAX_*.md` | The specification, the state, the roadmap and the decision records (below) |

## Documentation

Precedence is set by [`XAX_SPEC.md`](XAX_SPEC.md) §1: the specification is normative, the stage documents are subordinate
to it, and the state and handoff documents record evidence, never requirements. The class of every document is in the
[documentation index](docs/README.md#repository-documents).

| Purpose | Document | What it holds |
|---|---|---|
| Architecture and design | [`XAX_AI_Native_Programming_Language_Architecture.md`](XAX_AI_Native_Programming_Language_Architecture.md) | The design rationale |
| Normative specification | [`XAX_SPEC.md`](XAX_SPEC.md) | The language, the replacement levels and the bootstrap levels |
| Documentation index and stage documents | [`docs/README.md`](docs/README.md) | The index of document classes, the normative stage documents 01-18 and the task routes |
| AI interaction | [`docs/09_AI_PROTOCOL.md`](docs/09_AI_PROTOCOL.md) | The workspace, queries, transactions and diagnostics |
| Schema and serialization | [`XAX_PROTOTYPE_SCHEMA_V1.md`](XAX_PROTOTYPE_SCHEMA_V1.md) | The prototype's canonical encoding |
| Conformance | [`XAX_CONFORMANCE.md`](XAX_CONFORMANCE.md) | The conformance suite and its coverage |
| Benchmarks | [`XAX_BENCHMARKS.md`](XAX_BENCHMARKS.md) | The benchmark specification, the measured results and the host setup |
| Decisions | [`XAX_DECISIONS.md`](XAX_DECISIONS.md) | The architecture decision records (ADRs) |
| Open issues | [`XAX_OPEN_ISSUES.md`](XAX_OPEN_ISSUES.md) | What is known to be missing or wrong |
| Current state | [`XAX_STATE.md`](XAX_STATE.md) | What holds now, with dated results |
| Roadmap | [`XAX_IMPLEMENTATION_ROADMAP.md`](XAX_IMPLEMENTATION_ROADMAP.md) | The milestones and the self-hosting steps |
| Development handoffs | [`XAX_HANDOFF.md`](XAX_HANDOFF.md) | The working notes between sessions |
| Contributor and agent instructions | [`AGENTS.md`](AGENTS.md), [`compiler/AGENTS.md`](compiler/AGENTS.md) | How agents and contributors work here |
| Documentation style | [`docs/DOCUMENTATION_STYLE.md`](docs/DOCUMENTATION_STYLE.md) | How Markdown documents are formatted |
| Security | [`SECURITY.md`](SECURITY.md), [`docs/TRUST_BOUNDARY.md`](docs/TRUST_BOUNDARY.md), [`docs/SAFETY_SCOPE.md`](docs/SAFETY_SCOPE.md) | How to report a vulnerability; where verified guarantees stop; which safety domains are covered and by what |

## BFX integration

BBC emits BFX modules for the [canonical XAX decoder](docs/18_BFX_IMPORT.md), which executes on Android ARM64 and
Windows x86-64. The [native BFX importer](compiler/integration/bfx/IMPORT.md) emits complete canonical decision stores
and executes on Android and Windows. Three frontend generations on each platform produce identical artifacts. The
[canonical Android app](compiler/integration/bfx/ANDROID.md) passes eight Activity cases. Native lowering uses the
Windows build host.

## Contributing

Work on a branch from the default branch and land it by pull request. The rules for commits, pull requests, evidence and
documentation are in [`AGENTS.md`](AGENTS.md) and, for `compiler/`, [`compiler/AGENTS.md`](compiler/AGENTS.md).
