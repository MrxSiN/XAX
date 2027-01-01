# Safety scope: what XAX guarantees, and through what

A safety claim about XAX names its mechanism. This document classifies the domains that the safety audit
([#358](https://github.com/MrxSiN/XAX/issues/358)) lists beyond memory safety: each is guaranteed by the verifier
(with its rule), guaranteed by a target contract or a platform library (with the contract it checks), in scope and not
yet covered (with what is missing), or out of scope (with the reason).
Nothing here adds a rule; the rules are in the documents linked. The foreign-code boundary every claim stops at is in
[`TRUST_BOUNDARY.md`](TRUST_BOUNDARY.md).

## Contents

- [1. Classes](#1-classes)
- [2. Domains](#2-domains)
- [3. Reading a claim](#3-reading-a-claim)

## 1. Classes

- **Verifier:** the production verifier (`xaxc verify`) rejects every program that breaks the property; the rule is
  named. Evidence is the rule's rejection fixtures and conformance tests.
- **Target contract:** the verifier checks the program against a target package's declared contract (operation types,
  resource states). The property holds if the contract matches the hardware; the contract is trusted.
- **Platform library:** a library checks the property at run time or by construction under its own contract; programs
  that bypass the library get no guarantee.
- **In scope, not yet covered:** XAX intends to guarantee a stated subset and does not yet. The class in parentheses is
  the planned one. The subset, its trusted parts and its exclusions are recorded in
  [ADR-493](../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23).
- **Out of scope:** XAX makes no claim, for the reason given.

## 2. Domains

| Domain | Class | Mechanism | Limits |
|---|---|---|---|
| Hardware and device I/O: MMIO | Target contract | `device<K>` contracts and a target-defined address space ([`04_MEMORY_RESOURCES.md` §8.3](04_MEMORY_RESOURCES.md#83-mmio-and-device-memory)): access widths, alignment, read/write availability and side effects are checked against the declared contract; volatile accesses keep their trace (§8.2). | The contract is trusted to describe the device. No production target ships a device contract yet; the board profile uses fixed placement only. Next: one device contract in a production target, with a program that uses it and runs on the device. |
| Hardware and device I/O: DMA | Target contract | The six OI-07 buffer states on `resource<K,state>` ([§8.4](04_MEMORY_RESOURCES.md#84-dma)): a missing cache clean, invalidate or synchronize fails the target contract (`TARGET-OPERATION-TYPE`). | Experimental resource kind; the device's own access to memory is outside XAX. |
| Input | Verifier (memory safety of parsing) | Every access of XAX code is proved in bounds or checked and traps ([`XAX_SPEC.md` §5](../XAX_SPEC.md#5-memory-pointers-ownership-and-resources)), whatever the input says. XAX's own decoders are count-bounded and fuzzed per release (`compiler/bootstrap/evidence/records/<n>.fuzz`). | A foreign caller's pointer and extent are trusted ([`TRUST_BOUNDARY.md`](TRUST_BOUNDARY.md#2-edges)). That a parser accepts only well-formed input is not checked by the verifier. [`xax.parse.records` and `xax.parse.uints`](../compiler/stdlib/README.md#xaxparserecords-and-xaxparseuints) are tested for exact accept and reject sets over a hostile corpus, run natively on Linux x86-64. |
| Interoperability (foreign code) | Verifier (XAX side) and target contract | The edges and their rules are in [`TRUST_BOUNDARY.md`](TRUST_BOUNDARY.md#2-edges); [`closure-tool`](../compiler/bootstrap/closure-tool/README.md) lists the call sites of a build and [`imports-tool`](../compiler/bootstrap/imports-tool/README.md) the imports of its image (§4 there). The `FOREIGN-CALL-CODE-POINTER` stores are checked by `compiler/tests/test_xax_foreign_boundary_verdicts.py`. | What the other side does is trusted to match its declaration (§3 there). An indirect call is listed with its call contract, not with a callee. |
| GPU | Target contract (kernel), platform library (host launch) | A kernel built under `spirv-vulkan-compute-v1` accesses only its bound views and has no data race between invocations ([`XAX_SPEC.md` §21.9f](../XAX_SPEC.md#219f-spir-v-compute-for-vulkan); the build rejects, not `verify`). [`xax.gpu.launch`](../compiler/stdlib/README.md#xaxgpulaunch) supplies distinct buffers, bounds the count and copies results only after the queue is idle ([ADR-551](../XAX_DECISIONS.md#adr-551--a-gpu-launch-library-and-a-windows-thermal-gate-issue-462-release-0062-2026-12-26)); run on two physical GPUs on Windows. | Windows x86-64 host, Vulkan, two 64 KiB views. The module given to the library is trusted to be such a build. The driver, its shader compiler and the GPU are trusted. CUDA, Metal, DXIL, floats, 64-bit integers, workgroup memory, barriers, atomics and timing are excluded. A program that bypasses the library gets no launch guarantee. |
| Application correctness | In scope, not yet covered | The native oracle's `check` mode proves or refutes a function's contract over every input of at most 16 bits ([ADR-523](../XAX_DECISIONS.md#adr-523--the-oracle-checks-behavioural-obligations-by-enumeration-issue-356-release-0060-2026-12-24)), and at any width for straight-line wrapping add, subtract and multiply against one equality ([ADR-534](../XAX_DECISIONS.md#adr-534--wrapping-arithmetic-contracts-are-decided-at-any-width-by-evaluating-a-grid-issue-356-release-0062-2026-12-25)). `build` evaluates the calls with stated arguments that a contract profile names, under limits the profile states ([ADR-554 amendment 1](../XAX_DECISIONS.md#adr-554-amendment-1--the-compile-time-evaluator-issue-460-release-0062-2026-12-27)). | Every other contract over more than 16 bits is undecided. A contract on all inputs that a profile names makes `build` refuse the artifact; no build proves one or checks it at run time, and no evidence record binds a result to a program. The rest of [ADR-452](../XAX_DECISIONS.md#adr-452--behavioural-obligations-outside-program-identity-proposal-2026-12-10) is open ([#356](https://github.com/MrxSiN/XAX/issues/356)). |
| Energy and thermal | Platform library | A gate before each unit of work reads the platform's report and stops above the declared limit or when the query fails: Linux x86-64 ([`xax.platform.thermal`](../compiler/stdlib/README.md#xaxplatformthermal), a report file) and Windows x86-64 ([`xax.platform.thermal.pdh`](../compiler/stdlib/README.md#xaxplatformthermalpdh), a performance counter; [ADR-551](../XAX_DECISIONS.md#adr-551--a-gpu-launch-library-and-a-windows-thermal-gate-issue-462-release-0062-2026-12-26)). The real query has run on one physical Windows host; the stop paths use injected sources. | The platform's report and its throttling are trusted; a report of no throttling does not show a cool machine. Joules, watts, temperatures and the heat of one unit are excluded. A program that bypasses the gate, or ignores its answer, gets nothing. |
| Physical actuation | In scope, not yet covered (target contract, platform library) | Planned ([ADR-493](../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23)): actuator commands as target operations with resource states, and run-time command limits. | An interlock library exists for Linux x86-64 ([`compiler/stdlib`](../compiler/stdlib/README.md#xaxactuatorinterlock)), run with an injected device only. No actuator target package exists. Physical consequences are excluded; application invariants are [#356](https://github.com/MrxSiN/XAX/issues/356). |
| Distributed systems | Platform library | Subset ([ADR-493](../XAX_DECISIONS.md#adr-493--safety-scope-energy-physical-distributed-and-gpu-domains-come-into-scope-issue-462-2026-12-23)): two-party protocols as resource states over platform network or IPC capabilities ([`XAX_SPEC.md` §12.4](../XAX_SPEC.md#124-platform-capabilities)). | [`xax.ipc.reservation`](../compiler/stdlib/README.md#xaxipcreservation), Linux x86-64: one declaration builds both ends of a three-step protocol; order is checked by `verify`, shape and range at run time. Typestate is checked through calls and XAX callbacks; a foreign entry takes no protocol value, and a foreign callback takes a step through a ticket of the suspended protocol library ([ADR-553](../XAX_DECISIONS.md#adr-553--protocols-that-callbacks-continue-one-declaration-for-both-ends-and-two-parsers-issues-458-and-462-release-0062-2026-12-26)). XAX verifies each process separately. Consensus and liveness are excluded. |
| Updates | Verifier (artifact identity) and out of scope (deployment) | Every object is content-addressed and checked against its CID ([§15.6](../XAX_SPEC.md#156-integrity-signatures-provenance-trust)); a release pins exact seeds. | The records of a toolchain release are signed ([ADR-491](../XAX_DECISIONS.md#adr-491--release-records-signed-with-the-owners-ed25519-key-issue-354-2026-12-19)), and a consumer that keeps the record it accepted refuses an unsigned, altered or older one; an artifact can carry a producer signature ([`SECURITY.md`](../SECURITY.md#release-signatures), ADR-555). Each check is the consumer's step: nothing makes it run. Rollout and crash consistency of an update are the platform's. |

## 3. Reading a claim

- "Verified" means the verifier class above, for XAX code only; it never covers a foreign callee.
- "Checked against the target contract" means the contract is trusted.
- A domain marked in scope, not yet covered, carries no XAX guarantee.
- A domain marked out of scope carries no XAX guarantee, even when a program in it was compiled by XAX.
