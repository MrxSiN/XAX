# Safety scope: what XAX guarantees, and through what

A safety claim about XAX names its mechanism. This document classifies the domains that the safety audit
([#358](https://github.com/MrxSiN/XAX/issues/358)) lists beyond memory safety: each is guaranteed by the verifier
(with its rule), guaranteed by a platform library (with the contract it checks), or out of scope (with the reason).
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
- **Out of scope:** XAX makes no claim, for the reason given.

## 2. Domains

| Domain | Class | Mechanism | Limits |
|---|---|---|---|
| Hardware and device I/O: MMIO | Target contract | `device<K>` contracts and a target-defined address space ([`04_MEMORY_RESOURCES.md` §8.3](04_MEMORY_RESOURCES.md#83-mmio-and-device-memory)): access widths, alignment, read/write availability and side effects are checked against the declared contract; volatile accesses keep their trace (§8.2). | The contract is trusted to describe the device. No production target ships a device contract yet; the board profile uses fixed placement only. |
| Hardware and device I/O: DMA | Target contract | The six OI-07 buffer states on `resource<K,state>` ([§8.4](04_MEMORY_RESOURCES.md#84-dma)): a missing cache clean, invalidate or synchronize fails the target contract (`TARGET-OPERATION-TYPE`). | Experimental resource kind; the device's own access to memory is outside XAX. |
| GPU | Out of scope for now | OI-34 (first production GPU target) is open; SPIR-V/Vulkan lowering is tracked in [#301](https://github.com/MrxSiN/XAX/issues/301). Launch, transfer and synchronization are explicit effects when the target exists. | No GPU memory-safety or race-freedom claim is made. |
| Energy and thermal | Out of scope | XAX has no model of power or temperature; a cost model estimates instructions, not joules. | A platform library could enforce budgets through platform capabilities; none exists. |
| Physical actuation | Out of scope | Effects on the physical world go through foreign or device calls whose consequences XAX cannot see. | Application-specific invariants ([#356](https://github.com/MrxSiN/XAX/issues/356)) could state preconditions on actuator commands; not implemented. |
| Distributed systems | Out of scope | Network and IPC are platform capabilities ([`XAX_SPEC.md` §12.4](../XAX_SPEC.md#124-platform-capabilities)); XAX verifies each process separately and makes no claim about protocols, consensus or partial failure. | Protocol and typestate checking is a possible library capability (#358). |
| Updates | Verifier (artifact identity) and out of scope (deployment) | Every object is content-addressed and checked against its CID ([§15.6](../XAX_SPEC.md#156-integrity-signatures-provenance-trust)); a release pins exact seeds. | Producer identity and signatures are not provided ([#354](https://github.com/MrxSiN/XAX/issues/354)); rollout, rollback and crash consistency of an update are the platform's. |

## 3. Reading a claim

- "Verified" means the verifier class above, for XAX code only; it never covers a foreign callee.
- "Checked against the target contract" means the contract is trusted.
- A domain marked out of scope carries no XAX guarantee, even when a program in it was compiled by XAX.
