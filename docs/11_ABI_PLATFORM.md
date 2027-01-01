# XAX Documentation Stage 11: ABI, Foreign Interoperability, Platform Capabilities, and Standard Environment

## Contents

- [1. Purpose and scope](#1-purpose-and-scope)
- [2. Normative definitions](#2-normative-definitions)
- [3. Architectural boundary](#3-architectural-boundary)
  - [3.1 Core XAX owns meaning, not platform convention](#31-core-xax-owns-meaning-not-platform-convention)
  - [3.2 No second ABI or platform language](#32-no-second-abi-or-platform-language)
- [4. First-class ABI model](#4-first-class-abi-model)
  - [4.1 Parameter and return classification](#41-parameter-and-return-classification)
  - [4.2 Register and stack conventions](#42-register-and-stack-conventions)
  - [4.3 Variadic calls](#43-variadic-calls)
  - [4.4 Unwind metadata](#44-unwind-metadata)
- [5. Foreign import and export](#5-foreign-import-and-export)
  - [5.1 Foreign import contract](#51-foreign-import-contract)
  - [5.2 Foreign export contract](#52-foreign-export-contract)
  - [5.3 Explicit loss of guarantees](#53-explicit-loss-of-guarantees)
  - [5.4 Semantic adapters](#54-semantic-adapters)
  - [5.5 C and other ecosystems](#55-c-and-other-ecosystems)
- [6. Syscall, kernel, firmware, and device ABIs](#6-syscall-kernel-firmware-and-device-abis)
- [7. Platform capability model](#7-platform-capability-model)
  - [7.1 Capability requirements](#71-capability-requirements)
  - [7.2 Compile-time checking](#72-compile-time-checking)
  - [7.3 Optional and dynamic capabilities](#73-optional-and-dynamic-capabilities)
- [8. Freestanding-first standard environment](#8-freestanding-first-standard-environment)
- [9. Dynamic linking](#9-dynamic-linking)
- [10. Exact unsupported-platform behavior](#10-exact-unsupported-platform-behavior)
  - [10.1 Portable trap reason and target detail](#101-portable-trap-reason-and-target-detail)
- [11. Invariants](#11-invariants)
- [12. Rejected alternatives](#12-rejected-alternatives)
  - [12.1 Make the C ABI the universal XAX ABI](#121-make-the-c-abi-the-universal-xax-abi)
  - [12.2 Require libc as the platform abstraction](#122-require-libc-as-the-platform-abstraction)
  - [12.4 Treat every foreign pointer as a normal proven XAX pointer](#124-treat-every-foreign-pointer-as-a-normal-proven-xax-pointer)
  - [12.5 Give foreign calls implicit "may do anything" semantics](#125-give-foreign-calls-implicit-may-do-anything-semantics)
  - [12.6 Require dynamic linking for foreign imports](#126-require-dynamic-linking-for-foreign-imports)
  - [12.7 Define one mandatory standard runtime](#127-define-one-mandatory-standard-runtime)
- [13. Interfaces with other XAX subsystems](#13-interfaces-with-other-xax-subsystems)
- [14. Open issues](#14-open-issues)
  - [14.1 Capability granularity](#141-capability-granularity)
  - [14.2 Foreign contract inference](#142-foreign-contract-inference)
  - [14.3 ABI classification representation](#143-abi-classification-representation)
- [15. Falsification criteria](#15-falsification-criteria)
- [16. Android arm64-v8a / modern libxposed bounded ABI slice (2026-10-01)](#16-android-arm64-v8a--modern-libxposed-bounded-abi-slice-2026-10-01)
  - [16.1 Explicit exports and imports](#161-explicit-exports-and-imports)
  - [16.2 libxposed native ABI](#162-libxposed-native-abi)
  - [16.3 JNI bounded ABI slice](#163-jni-bounded-abi-slice)
  - [16.4 Android shared-object startup surface](#164-android-shared-object-startup-surface)
  - [16.4a C callbacks into XAX (ADR-107)](#164a-c-callbacks-into-xax-adr-107)
  - [16.4b Stateful Activity (ADR-111)](#164b-stateful-activity-adr-111)
  - [16.5 libxposed API-102 remote-capability ABI surface](#165-libxposed-api-102-remote-capability-abi-surface)
  - [16.6 libxposed API-102 bounded hot-reload ABI surface](#166-libxposed-api-102-bounded-hot-reload-abi-surface)
  - [16.7 General managed classes (`android-managed-class-v1`, ADR-199)](#167-general-managed-classes-android-managed-class-v1-adr-199)
  - [16.8 Platform declarations and capability contracts (ADR-202 to ADR-204)](#168-platform-declarations-and-capability-contracts-adr-202-to-adr-204)
- [17. Windows x86-64 hosted PE slice (2026-10-02)](#17-windows-x86-64-hosted-pe-slice-2026-10-02)
  - [17.1 Imports](#171-imports)
  - [17.2 Ownership of foreign ABIs](#172-ownership-of-foreign-abis)
  - [17.3 Process lifecycle](#173-process-lifecycle)
  - [17.4 Heap views](#174-heap-views)
  - [17.5 Win64 callbacks and thread handles](#175-win64-callbacks-and-thread-handles)
  - [17.6 Application icon (ADR-479)](#176-application-icon-adr-479)
  - [17.7 Subsystem (ADR-486)](#177-subsystem-adr-486)
  - [17.8 Bounded stack (ADR-499)](#178-bounded-stack-adr-499)
  - [17.9 Proved termination (ADR-536)](#179-proved-termination-adr-536)
  - [17.10 Budgets (ADR-547 amendment 1)](#1710-budgets-adr-547-amendment-1)
- [18. wasm32 WASI slice (2026-10-02)](#18-wasm32-wasi-slice-2026-10-02)
- [18a. wasm32 browser slice (`wasm32-browser-v1`, ADR-103)](#18a-wasm32-browser-slice-wasm32-browser-v1-adr-103)
- [19. Linux x86-64 hosted slice (2026-10-02)](#19-linux-x86-64-hosted-slice-2026-10-02)
  - [19.1 `linux-x86_64-syscall-v1`](#191-linux-x86_64-syscall-v1)
  - [19.2 `sysv-x86_64-c`](#192-sysv-x86_64-c)
  - [19.2a `linux-x86_64-startup-v1`](#192a-linux-x86_64-startup-v1)
  - [19.2b `xax-host-v1` host families](#192b-xax-host-v1-host-families)
  - [19.3 Process lifecycle](#193-process-lifecycle)
  - [19.4 `linux-x86_64-process-v1` (ADR-224, 2026-10-08)](#194-linux-x86_64-process-v1-adr-224-2026-10-08)
- [20. JVM slice (`jvm-classfile-v1`, ADR-112, 2026-10-03)](#20-jvm-slice-jvm-classfile-v1-adr-112-2026-10-03)
  - [20.1 Member declarations](#201-member-declarations)
  - [20.2 Values, traps, and exceptions](#202-values-traps-and-exceptions)
  - [20.3 Process lifecycle](#203-process-lifecycle)
- [21. RISC-V RV64 raw slice (`riscv64-baremetal-raw-v1`, ADR-113, 2026-10-03)](#21-risc-v-rv64-raw-slice-riscv64-baremetal-raw-v1-adr-113-2026-10-03)
- [22. Linux AArch64 slice (`aarch64-linux-elf-*-v1`, ADR-123, 2026-10-03)](#22-linux-aarch64-slice-aarch64-linux-elf--v1-adr-123-2026-10-03)
- [23. SPIR-V compute slice (`spirv-compute-v1`, ADR-124, 2026-10-03)](#23-spir-v-compute-slice-spirv-compute-v1-adr-124-2026-10-03)
- [24. Concurrent and reentrant entry (ADR-504)](#24-concurrent-and-reentrant-entry-adr-504)

## 1. Purpose and scope

This document defines the boundary between core XAX semantics, binary application binary interfaces (ABIs), platform facilities, foreign ecosystems, and optional hosted environments.

XAX remains freestanding-first. A valid XAX program requires a program graph and a target package; it does not inherently require an operating system, libc, allocator, scheduler, dynamic loader, exception runtime, reflection system, or other hosted facility. Any such facility exists only when explicitly required by program semantics and supplied by the selected target/platform environment.

This stage specifies:

- first-class ABI descriptions;
- calling and data-transfer conventions at binary boundaries;
- syscall, kernel, firmware, and device ABIs;
- import/export of representable foreign binary interfaces;
- explicit adapters for semantic mismatches;
- explicit loss of XAX guarantees at foreign boundaries;
- platform capabilities and compile-time requirement checking;
- freestanding and hosted environment layering;
- optional dynamic linking;
- exact failure behavior for unsupported requirements.

## 2. Normative definitions

| Term | Definition |
|---|---|
| **core XAX** | The target-independent semantic system whose program meaning is represented directly by typed semantic graphs. Core XAX does not imply any operating system, runtime, allocator, loader, scheduler, exception mechanism, or standard library. |
| **target package** | A semantic package describing machine-level properties required for lowering and code generation, including machine types, registers, instructions, encodings, memory spaces, relocations, executable formats, calling-convention primitives, and related target constraints. |
| **ABI** | A first-class semantic description of externally observable binary conventions: argument and result placement, preserved machine state, stack rules, layout constraints, symbol conventions, variadic conventions, unwind requirements, and other boundary rules. |
| **ABI instance** | An ABI description specialized for a concrete target/platform combination and all parameters needed to make its rules exact. |
| **platform** | A semantic description of facilities exposed above or beside the raw target, such as syscalls, filesystems, networking, processes, threads, clocks, displays, accelerators, device interfaces, loaders, and security domains. |
| **platform capability** | A typed, versioned semantic contract stating that a platform can provide a particular externally observable facility. |
| **environment** | The selected combination of target package, platform package, capability set, and optional hosted packages under which a program is built. |
| **freestanding environment** | An environment that assumes no hosted facilities beyond those explicitly declared by the target and program. |
| **hosted package** | An ordinary XAX package that provides higher-level facilities by depending on explicit platform capabilities. |
| **foreign entity** | A function, object, symbol, service, or callable interface whose defining semantics are outside canonical XAX. |
| **foreign boundary** | A semantic boundary across which XAX guarantees may differ from or be weaker than guarantees inside verified XAX code. |
| **semantic adapter** | Explicit XAX semantics that convert between XAX representations/contracts and foreign representations/contracts. |
| **capability requirement** | A declarative condition that must be satisfied by the selected environment before the dependent program or package is valid for that environment. |
| **dynamic capability** | A capability whose availability or usable instance is intentionally resolved at runtime rather than proven present at build time. |
| **dynamic linking** | Runtime or load-time resolution of external binary symbols through a platform-supported loader facility. It is never implied by importing a foreign symbol. |

## 3. Architectural boundary

### 3.1 Core XAX owns meaning, not platform convention

Core XAX defines program semantics independently of platform ABI conventions. A call inside canonical XAX is a semantic call. It does not inherently mean "place value in register R0", "reserve 32 bytes of shadow space", "emit a PLT entry", or "invoke a system call".

C ABI rules, syscall numbering, red zones, loader behavior, visibility, name mangling, unwind tables, TLS conventions, startup rules, libc behavior, and device calling conventions are non-core and belong in target, ABI, platform, or hosted packages.

### 3.2 No second ABI or platform language

ABI and platform descriptions are XAX semantic objects and XAX compile-time computations. XAX does not introduce a permanently maintained ABI DSL, target DSL, syscall DSL, or build-language syntax.

Diagnostic or human-readable renderings may exist, but they are not authoritative program representations.

## 4. First-class ABI model

An ABI description MUST be complete enough that every exported or imported binary boundary has deterministic classification and compatibility rules.

Conceptually:

```text
abi {
    identity
    target_constraints
    data_representation
    call_conventions[]
    symbol_conventions
    unwind_models[]
    object_constraints
}
```

A call convention conceptually contains:

```text
call_convention {
    input_classification
    output_classification
    register_roles
    stack_rules
    preserved_state
    variadic_rules
    aggregate_rules
    tail_call_constraints
    unwind_policy
}
```

### 4.1 Parameter and return classification

Every ABI call convention MUST deterministically classify each parameter and result into one or more ABI locations or transfer mechanisms.

Possible outcomes include:

- machine registers;
- register pairs or register groups;
- stack slots;
- indirect-by-address transfer;
- hidden structure-return pointers;
- split aggregate transfer;
- target-defined special locations.

Classification MAY depend on semantic type, ABI-visible layout, size/alignment, aggregate composition, register availability, variadic status, target features, and ABI revision.

If classification is algorithmic, the algorithm MUST be deterministic compile-time XAX computation in the ABI package.

A boundary must prove semantic/ABI representation compatibility or use an explicit adapter.

### 4.2 Register and stack conventions

An ABI instance MUST define, where applicable:

- argument register classes and ordering;
- return register classes and ordering;
- caller-preserved and callee-preserved state;
- special-purpose registers;
- stack growth convention when externally observable;
- call-site stack alignment;
- entry stack alignment;
- stack argument ordering and slot alignment;
- mandatory shadow/home space;
- red-zone existence, size, and invalidation conditions;
- frame-pointer obligations, if any;
- return-address representation where ABI-visible.

A red zone is an ABI fact, not a generic XAX stack feature.

### 4.3 Variadic calls

Variadic behavior is ABI-specific and MUST NOT be modeled as an untyped, implicit core-language ellipsis.

A foreign variadic call requires an ABI-defined variadic argument pack whose construction applies all required promotions, register-save behavior, classification differences, alignment rules, and metadata.

Each actual variadic argument remains semantically typed in XAX before boundary conversion.

If the selected ABI cannot deterministically represent a requested variadic argument sequence, the call is rejected.

### 4.4 Unwind metadata

Core XAX has no mandatory exception mechanism and no implicit exception edge.

An ABI MAY define unwind metadata or foreign unwinding requirements. Such requirements are active only for boundaries that explicitly select them.

A foreign call that may unwind across XAX frames MUST have an explicit semantic representation of that control behavior compatible with the control/effect model. Otherwise one of the following must be true:

1. the foreign declaration guarantees no unwind across the boundary;
2. an explicit adapter contains the foreign unwind and converts it to ordinary XAX control/results;
3. an explicit adapter terminates or traps on unwind;
4. the import is rejected.

Unwind-table emission is therefore a consequence of selected ABI semantics, never an implicit language runtime feature.

## 5. Foreign import and export

### 5.1 Foreign import contract

A foreign import MUST identify at least:

- foreign symbol or service identity;
- ABI instance;
- foreign-visible type representation;
- XAX-visible semantic type;
- parameter and result mapping;
- effect contract;
- ownership/lifetime contract where resources or memory cross the boundary;
- aliasing/provenance guarantees that remain valid;
- unwind behavior;
- symbol-resolution mode.

### 5.2 Foreign export contract

A foreign export MUST identify:

- exported symbol identity;
- selected ABI instance;
- exported binary signature;
- semantic XAX entry point;
- adapter rules, if binary and semantic signatures differ;
- preserved-state obligations;
- unwind policy;
- visibility/binding policy if relevant to the object or executable format.

Exporting a XAX function does not weaken its internal semantics. Any required weakening or conversion occurs at the explicit boundary adapter.

### 5.3 Explicit loss of guarantees

Foreign code is not assumed to satisfy XAX invariants merely because it is callable.

The boundary MUST state which guarantees are preserved, converted, weakened, or unknown.

| XAX property | Foreign-boundary rule |
|---|---|
| pointer provenance | Preserved only if the foreign contract supplies sufficient provenance semantics; otherwise the returned/reference value carries a weaker foreign/raw provenance contract. |
| bounds | Preserved only when the boundary proves or supplies an extent. An address alone does not fabricate bounds. |
| alignment | Must be proven from the foreign ABI/contract or represented as a weaker alignment guarantee. |
| aliasing | Must follow the foreign contract. XAX MUST NOT infer no-alias properties that the foreign side does not guarantee. |
| ownership | Transfer, borrow, shared access, and release responsibility must be explicit. Ownership cannot silently change at the boundary. |
| lifetime | Foreign lifetime guarantees must be stated or treated conservatively. |
| effects | The call must declare all externally observable effects required for sound ordering and verification. |
| unwind | Must be explicitly absent, represented, contained, or rejected. |
| thread safety | Never assumed from symbol type alone. |
| determinism | Never assumed unless part of the foreign semantic contract. |
| resource release | Must use explicit XAX or foreign release semantics; no destructor is inferred. |

A boundary that cannot express a required loss of guarantee is invalid.

### 5.4 Semantic adapters

Adapters are explicit semantic objects or functions. They may perform:

- layout conversion;
- integer width/sign interpretation conversion;
- string or slice representation conversion;
- handle wrapping;
- ownership transfer;
- bounds reconstruction from separately supplied lengths;
- error-code to sum-value conversion;
- callback trampoline construction;
- unwind containment;
- calling-convention bridging.

There is no privileged "FFI magic" that can allocate, copy, lock, translate errors, or acquire resources invisibly.

### 5.5 C and other ecosystems

C-family ABIs are ordinary ABI packages, not foundational XAX rules.

Other ecosystems are importable only when their binary and behavioral contracts, including required runtime participation, can be represented explicitly. Otherwise the interface is rejected.

## 6. Syscall, kernel, firmware, and device ABIs

System-call and device interfaces are foreign binary contracts.

A platform package MAY define:

- syscall numbers or selectors;
- register placement;
- memory-buffer conventions;
- privilege transitions;
- error-result conventions;
- blocking behavior;
- memory effects;
- capability checks;
- device command formats;
- kernel object handles;
- interrupt or callback entry ABIs.

Core XAX assigns no universal meaning to syscall numbers, interrupt vectors, firmware tables, device register maps, or kernel handles.

A syscall-like operation that can block, mutate memory, access files, use networking, read time, or perform privileged work must expose the corresponding semantic effects and capability requirements.

Bare-metal targets may instead expose device or firmware interfaces directly, with no operating-system layer.

## 7. Platform capability model

A platform capability is a semantic contract, not merely a Boolean feature name.

Conceptually:

```text
capability {
    identity
    version
    operations
    type_contracts
    effects
    resource_contracts
    availability
    constraints
}
```

Typical capabilities include:

- filesystem;
- network;
- process;
- threads;
- clocks;
- entropy/randomness;
- display/windowing;
- audio;
- GPU/accelerator;
- dynamic loading;
- virtual memory;
- environment variables;
- user identity/security context;
- interprocess communication;
- device classes.

### 7.1 Capability requirements

A package or program MAY declare requirements such as:

```text
requires capability filesystem >= V
requires capability monotonic_clock
requires capability gpu with feature X
```

The notation above is diagnostic only.

A requirement may constrain identity, compatible version, operations, semantic features, statically known limits, and required platform properties. Satisfaction is semantic and deterministic.

### 7.2 Compile-time checking

For statically selected environments, all mandatory capability requirements MUST be resolved before the program is considered valid for that environment.

The toolchain MUST NOT silently:

- substitute a different capability with weaker semantics;
- add an operating system;
- add libc;
- add an allocator;
- add a scheduler;
- add a dynamic loader;
- emulate unsupported facilities;
- convert a required capability into a runtime probe.

Fallbacks are legal only when the program or package explicitly encodes them.

### 7.3 Optional and dynamic capabilities

A program that intentionally supports environments where a facility may or may not exist must model that choice explicitly.

Two valid patterns are:

1. compile-time alternatives selected by environment capability satisfaction;
2. a runtime dynamic-capability acquisition/query whose result is an ordinary XAX value representing success or absence.

A dynamic capability therefore requires a platform facility capable of performing that query. Its presence is not universal.

Runtime capability acquisition MUST expose effects and resource ownership when applicable.

## 8. Freestanding-first standard environment

XAX has no mandatory monolithic standard runtime.

The standard environment is a family of semantic packages layered by dependency.

A useful conceptual layering is:

| Layer | Meaning |
|---|---|
| **core semantic packages** | Pure or target-independent facilities requiring no hosted platform capability. |
| **target facilities** | Target-specific operations and representations supplied by the target package. |
| **platform capability interfaces** | Typed contracts for external facilities. |
| **hosted service packages** | Files, sockets, threads, clocks, processes, loaders, displays, GPUs, and similar APIs implemented against capabilities. |
| **policy/convenience packages** | Higher-level APIs that may select allocators, schedulers, buffering, executors, text conventions, or other policies explicitly. |

No package gains authority to introduce hidden behavior. Unused allocators, schedulers, libc layers, and operating-system facilities remain absent.

## 9. Dynamic linking

Dynamic linking is optional.

A program uses dynamic linking only when:

1. the selected platform exposes a dynamic-loader capability;
2. the program or a dependency explicitly requests dynamic symbol resolution;
3. the requested ABI and object/executable formats support it.

A foreign import does not imply dynamic linking. It may instead be resolved statically, provided by firmware, fixed at an address, supplied by a kernel/service table, or bound by another explicit mechanism.

Dynamic lookup failure is explicit. Loader policies such as lazy binding, interposition, and version lookup must not silently change effects, identity, or determinism assumptions.

If dynamic loading is unavailable and no explicit alternative is encoded, the environment is rejected.

## 10. Exact unsupported-platform behavior

An environment mismatch is not an invitation to guess.

Validation MUST produce machine-readable failure identifying the unsatisfied semantic fact.

Required failure classes include at least:

| Failure | Meaning |
|---|---|
| `abi.unsupported` | The requested ABI is not valid for the selected target/platform instance. |
| `abi.unclassifiable_type` | A boundary type cannot be classified by the selected ABI. |
| `abi.varargs_unrepresentable` | Requested variadic arguments cannot be represented exactly. |
| `abi.unwind_unrepresentable` | Required unwind behavior cannot be represented or contained. |
| `foreign.representation_mismatch` | XAX and foreign representations are incompatible and no explicit adapter is supplied. |
| `foreign.contract_incomplete` | Effects, ownership, provenance, lifetime, unwind, or another required boundary fact is missing. |
| `platform.missing_capability` | A mandatory capability is absent. |
| `platform.capability_version_mismatch` | A capability exists but does not satisfy the required semantic version/feature contract. |
| `platform.unsupported_operation` | The capability exists but lacks a required operation or semantic guarantee. |
| `platform.dynamic_loader_unavailable` | Dynamic linking was explicitly required but is unsupported. |
| `environment.unsatisfied_requirement` | A higher-level environment constraint cannot be satisfied. |

Diagnostics SHOULD identify the requiring entity, selected environment, required capability/ABI, known alternatives, and nearest repair neighborhood.

The toolchain MUST NOT continue by weakening semantics unless that weakening is explicitly encoded as an alternative program path.

### 10.1 Portable trap reason and target detail

Core `trap` carries a 16-bit portable reason plus optional opaque target/platform detail. The portable reason is not an exception class and does not imply unwinding, cleanup, allocation, or a runtime. Current native bootstrap mappings make the reason observable without standardizing the suffix: x86-64 Windows writes the reason to `rax` and executes `ud2`; AAPCS64 writes it to `x0` and executes `brk` with the same 16-bit immediate. A debugger, supervisor, crash collector, or firmware handler may inspect that target-specific machine state. The opaque suffix remains available to semantic diagnostics and may be mapped only by an explicit target/platform contract.

## 11. Invariants

1. Core XAX remains independent of C, POSIX, Windows, ELF, PE, Mach-O, WASI, libc, or any other specific hosted ecosystem.
2. ABI behavior is explicit and first-class.
3. Platform facilities are explicit capabilities, not assumed ambient services.
4. Foreign effects cannot be hidden behind a pure-looking call.
5. Foreign ownership transfer cannot be implicit.
6. Bounds, provenance, aliasing, lifetime, and alignment guarantees cannot be fabricated at a foreign boundary.
7. A foreign call cannot secretly introduce an exception/unwind edge.
8. Varargs are ABI-defined typed boundary construction, not untyped core semantics.
9. Hosted packages cannot force unrelated runtimes into a program.
10. Dynamic linking is never mandatory.
11. Absence of a required capability is a validation failure unless the program explicitly models an alternative.
12. No adapter may introduce hidden allocation, synchronization, syscall, initialization, or resource transfer.
13. ABI/platform descriptions use XAX semantic data and compile-time XAX computation rather than a second permanent language.
14. Freestanding deployment remains a first-class valid environment.

## 12. Rejected alternatives

### 12.1 Make the C ABI the universal XAX ABI

Rejected. C ABIs vary by target and platform, cannot express all XAX types or guarantees, and would make a historical foreign convention foundational.

### 12.2 Require libc as the platform abstraction

Rejected. libc is unavailable or undesirable for firmware, kernels, accelerators, constrained systems, and many direct platform interfaces. It would also violate freestanding-first semantics.

### 12.4 Treat every foreign pointer as a normal proven XAX pointer

Rejected. A raw address does not establish provenance, bounds, alignment, ownership, lifetime, or alias properties.

### 12.5 Give foreign calls implicit "may do anything" semantics

Rejected as the default. Overly broad effects destroy optimization and verification information. Foreign effects must be declared precisely enough for soundness; conservative broad effects are permitted only when that is the actual known contract.

### 12.6 Require dynamic linking for foreign imports

Rejected. Static, firmware, fixed-address, kernel-table, device-table, and other binding mechanisms are valid.

### 12.7 Define one mandatory standard runtime

Rejected. It would contradict the requirements that unused facilities disappear and that bare-metal programs require no allocator, scheduler, libc, or OS.

## 13. Interfaces with other XAX subsystems

| Subsystem | Dependency/interface |
|---|---|
| Foundations | Uses canonical semantic identity, explicitness rules, and machine-verifiable invariants. |
| Core semantic graph | Represents ABI selections, foreign declarations, adapters, capability requirements, and explicit control/effect relationships. |
| Type/value/layout system | Supplies semantic types and layout facts used to prove or adapt foreign binary representations. |
| Memory/pointer/resource model | Governs provenance, bounds, permissions, ownership, lifetimes, handles, and explicit resource release across boundaries. |
| Effects/control/calls | Represents foreign effects, explicit failure, trap behavior, call control behavior, and any modeled unwind path. |
| Concurrency/atomics | Supplies thread, atomic, and synchronization semantics; platform thread APIs do not redefine the core memory model. |
| Compile-time execution | Specializes ABI classification and capability-dependent alternatives without requiring a separate ABI language. |
| Canonical serialization | Provides stable identities for ABI, platform, capability, and adapter semantic objects. |
| AI workspace/protocol | Allows local query and mutation of foreign contracts and capability requirements through semantic entities rather than source text. |
| Universal target model | Supplies machine properties, object formats, relocations, instruction constraints, and target-level ABI primitives on which ABI instances depend. |
| Package system | Distributes content-addressed ABI, platform, and hosted-library packages and records exact dependencies. |

## 14. Open issues

Only issues requiring implementation or ecosystem evidence remain open.

Each item names the register record that tracks it, with that record's status on 2026-11-24; [`XAX_OPEN_ISSUES.md`](../XAX_OPEN_ISSUES.md) is authoritative, and a `CLOSED` record supersedes the word "open" here.

### 14.1 Capability granularity

Register: [OI-20](../XAX_OPEN_ISSUES.md#oi-20--abiplatform-capability-and-classification-representation), `OPEN`.

The correct granularity for widely used capabilities such as filesystem, networking, GPU, and process control may require prototype experience. Capabilities that are too coarse reduce portability; capabilities that are too fine increase graph and package overhead.

The invariant is fixed: capability boundaries must preserve exact semantics and permit deterministic requirement checking.

### 14.2 Foreign contract inference

Register: [OI-20](../XAX_OPEN_ISSUES.md#oi-20--abiplatform-capability-and-classification-representation), `OPEN`.

Future tooling may infer candidate foreign effect, ownership, or representation contracts from machine-readable external metadata. Such inference cannot become authoritative unless verified against the imported interface contract.

### 14.3 ABI classification representation

Register: [OI-20](../XAX_OPEN_ISSUES.md#oi-20--abiplatform-capability-and-classification-representation), `OPEN`.

Some ABIs may be best represented as declarative tables; others may require deterministic compile-time classifiers. The canonical system may support both forms as ordinary semantic data/computation, provided there is no second language and behavior remains deterministic.

## 15. Falsification criteria

This design should be reconsidered if later implementation evidence shows one or more of the following:

1. Real ABIs cannot be represented without adding target- or ecosystem-specific semantics to the XAX core.
2. ABI classification expressed as XAX semantic data/compile-time computation is materially less reliable or substantially more complex than a separate representation, without compensating benefits.
3. Explicit boundary adapters impose unavoidable runtime overhead compared with equivalent hand-written foreign interfaces even after specialization and optimization.
4. Capability decomposition causes prohibitive package or semantic-graph overhead for ordinary programs.
5. Compile-time capability checking cannot express common portable fallback structures without excessive duplication.
6. The foreign guarantee-loss model is too weak to represent major C, C++, system-call, kernel, GPU, or device interfaces soundly.
7. Required unwind interoperation cannot be represented without introducing hidden exception semantics into ordinary XAX calls.
8. Freestanding-first layering prevents hosted programs from achieving competitive binary size, startup cost, or native performance because optional services cannot be erased or specialized effectively.
9. Dynamic and static linking policies cannot coexist cleanly without ambiguous symbol identity or observable-semantic differences that the model fails to expose.
10. Real platform APIs routinely require implicit process-global state that cannot be made explicit enough for verification and optimization without unreasonable semantic overhead.

Any such failure must be demonstrated with concrete ABI/platform cases or measured compiler/tooling evidence. Convenience alone is insufficient reason to move hosted assumptions into core XAX.

## 16. Android arm64-v8a / modern libxposed bounded ABI slice (2026-10-01)

The implemented Android ABI profile is `android-aapcs64-c` over the existing
AAPCS64 register contract (`x0..x7` arguments, `x0` result, 16-byte stack
alignment). Effects/resources/proofs remain semantic values and erase from the
machine calling sequence; integer and pointer carriers use the normal AAPCS64
registers.

### 16.1 Explicit exports and imports

An Android export is a content-addressed build/target declaration containing:

```text
ABI        = android-aapcs64-c
visibility = default
name       = exact unmangled byte string
function   = exact function CID
```

Only these declarations become externally visible `.dynsym` definitions.
Internal reachable functions remain local. An export is also an emission
reachability root, so a callback referenced by an exported function can remain
internal without being removed.

Foreign functions use a separate bounded declaration carrying exact ABI,
library, symbol name, input types, and output types. No library is inferred from
a symbol name. Only referenced foreign declarations become undefined dynamic
symbols and `DT_NEEDED` dependencies.

### 16.2 libxposed native ABI

For the currently verified native-hook ABI on AArch64, the borrowed
`NativeAPIEntries*` layout used by the target package is:

```text
offset 0   uint32_t version
offset 8   HookFunType hook_func
offset 16  UnhookFunType unhook_func
```

The padding between `version` and the first pointer is ordinary AAPCS64 struct
layout. The compiler does not copy or wrap this object. Loads lower directly
from the borrowed pointer. `hook_func`/`unhook_func` are bounded opaque function
pointers and calls lower directly to `BLR` after ordinary ABI argument setup.

The sample module exports exactly `native_init` and returns an internal
`NativeOnModuleLoaded` function address. No registration table, adapter object,
allocator, or runtime dispatcher is emitted.

This layout and the `native_init(const NativeAPIEntries *) -> NativeOnModuleLoaded`
signature match Vector v2.2 (`native/include/core/native_api.h` at commit
`88f8e1fa`), the tested reference framework (ADR-178). Vector calls `native_init`
from its `do_dlopen` hook when a library whose path ends with a
`native_init.list` name is opened, so the module's Java entry must load the
library; Vector never opens native entries itself, and a module without a Java
entry is not loaded at all.

### 16.3 JNI bounded ABI slice

JNI is represented as borrowed opaque pointers and fixed table loads. The
current fixture proves the `JNI_OnLoad(JavaVM*, void*)` path needed to obtain
`JNIEnv*` through `JavaVM->functions->GetEnv` and invokes that function pointer
with `BLR`. A local output slot for `JNIEnv*` remains explicit XAX stack memory,
including exact owner/effect proof across the indirect call. There is no JNI
wrapper runtime or generic dispatcher.

Each JNI and libxposed table operation takes the exact opaque type of its table or handle
([`XAX_SPEC.md` §11.4](../XAX_SPEC.md#114-opaque-operations), ADR-556).

`JNI_OnLoad` exists only when explicitly exported. Modules without it have no
JNI-specific code or startup work.

### 16.4 Android shared-object startup surface

The direct ELF emitter produces two 16-KiB-aligned `PT_LOAD` segments plus the
minimal dynamic metadata required by the specific module. The target's image
format selects the container (ADR-105): format 4 maps each segment at its file
offset, with the RW segment at the next 16 KiB file boundary. Format 5 packs RW
right after RX in the file and maps it at the next 16 KiB page, congruent to
its offset, so a small module is about 1.5 KB rather than 17 KB. It emits no implicit
`.init_array`, `.fini_array`, TLS segment, exception/unwind runtime, C++ runtime,
allocator initialization, or default libc/libdl dependency.

The modern packaging fixture places native module metadata under
`META-INF/xposed/` and packages the already-generated `arm64-v8a` `.so`; Gradle
is not part of XAX native code generation.

### 16.4a C callbacks into XAX (ADR-107)

C code on Android may call a pure XAX function whose address has type `android_c_entry_api().c_entry` (`ptr<opaque_identity<"code-entry:android-aapcs64-c">>`). On AArch64 the address is the function itself. XAX code uses only x0–x7 and x9, never x18 or x19–x28, and keeps SP 16-byte aligned, so no adapter is needed. Parameters must be 64-bit integers or pointers, because AAPCS64 leaves the upper bits of narrower arguments unspecified. `android_c_entry_api().pthread_create` takes such an entry as its start routine. Effectful callbacks are OI-42.

### 16.4b Stateful Activity (ADR-111)

`xax_android_counter.counter_activity_semantics` describes an Activity whose state lives in one private file. The generated DEX opens `<files dir>/<state file>` read-write/create, detaches the descriptor, and passes it as a `jint` to a private native method (`xaxOnCreate(Bundle, int)` or `xaxOnClick(View, int)`, both returning `long`). The XAX function owns the descriptor from then on and closes it before returning. Managed bodies are emitted through `DexAssembledMethod`.

### 16.5 libxposed API-102 remote-capability ABI surface

Remote framework resources are target/platform calls, not XAX kernel operations.  The
bounded managed ABI profile materializes `PROP_CAP_REMOTE` as the API-102 property bit
`1L << 1`.  A generated remote acquisition helper first calls
`XposedModule.getFrameworkProperties()`, masks that bit, and branches before any remote
call.  The unsupported branch returns null.  The supported branch directly invokes the
selected API method and lets framework exceptions escape under the semantic `propagate`
policy.

The current remote-preferences ABI imports `android.content.SharedPreferences` only when
reachable and emits direct `invoke-interface` reads for boolean, int, long, float,
String, and contains.  No `SharedPreferences.Editor` ABI surface is emitted.  The current
remote-files ABI imports only the `String[]` listing and `ParcelFileDescriptor` result
contracts needed by list/open.  Neither profile adds a cache, retry layer, service
manager, or allocation in generated helpers.

### 16.6 libxposed API-102 bounded hot-reload ABI surface

The first hot-reload ABI is deliberately single-entry/single-hook.  Build closure requires
one API-102 Java module entry and one retained generated HookHandle.  Metadata sets
`autoHotReload=true`; the generated entry therefore exposes API-102
`onHotReloading(HotReloadingParam)` and `onHotReloaded(HotReloadedParam)` methods.

`onHotReloading` returns true without calling ordinary package/module lifecycle callbacks.
`onHotReloaded` consumes `HotReloadedParam.getOldHookHandles()`, takes the sole handle
allowed by the build invariant, casts it to `HookHandle`, constructs one replacement
Hooker, invokes `HookHandle.replaceHook(Hooker)`, and stores the returned handle in the
existing retained field.  No native ABI changes are introduced.  There is no
unhook/install window, no generated target-member lookup in the reload callback, and no
implicit state/resource migration.  Multiple-hook matching and saved-instance-state are
not ABI commitments of this bounded profile.

### 16.7 General managed classes (`android-managed-class-v1`, ADR-199)

One identity-only carrier declares a DEX class: descriptor, superclass, sorted interfaces, native library, and methods `(name, JVM descriptor, public|protected, call_super)`. Each method forwards its exact arguments to a private native method named `xax<Name>`, bound by JNI short name to an `android-aapcs64-c` export, and returns the export's result. `call_super` (void only) first runs `invoke-super` with the same registers. The class always gets a no-argument constructor calling the superclass constructor and a `<clinit>` that loads the library.

DEX forms: a void method with at most three one-register parameters keeps the original `invoke-direct` (35c) form byte for byte. Any other method uses `invoke-*/range` (3rc): `ins = this + parameters` (J/D take two registers), with one or two result registers below them, `move-result{,-wide,-object}` and the matching `return`.

The export's non-proof ABI must be `(JNIEnv*, borrowed this, arguments...)` with JNI widths (`Z`/`B` 8 bits, `C`/`S` 16, `I` 32, `J` 64, `F` `f32`, `D` `f64`, references as borrowed JNI references of the exact class). Its non-proof results must be empty for `V`, the JNI width for primitives, or a local or borrowed reference of the exact class. The build checks this per method (`ANDROID-MANAGED-JNI-SIGNATURE`).

`F`/`D` are exact IEEE carriers since ADR-202. A managed-class APK contains only these carriers, one manifest whose Activity is one of them, optional resources, optional platform declarations (§16.8), and exports. It accepts the v3 or the general v4 Android target and needs `minSdk >= 28` (DEX 039).

### 16.8 Platform declarations and capability contracts (ADR-202 to ADR-204)

**JNI floats.** `jfloat`/`jdouble` are `f32`/`f64`. `jvalue[]` packs that are not homogeneous integers or `jlong`-plus-references are one record (`typed_record`): each slot's value at offset `8 * slot`, then zero padding fields (`b8`, `b16`, `b32` as needed) to 8 bytes. A reference slot holds its `jvalue.l` word.

**Declarations.** `android-platform-declarations-v1` (`xax_manifest.AndroidPlatformDeclarations`) emits `uses-permission` (`maxSdkVersion` `0x01010271`, `usesPermissionFlags` `0x01010644` = `neverForLocation` `0x10000`), `uses-feature` (`required` `0x0101028e`), and `service`/`receiver` elements (`foregroundServiceType` `0x01010599`, `TYPE_INT_HEX`). A declared service whose intent actions include `android.service.notification.NotificationListenerService` also gets `android:permission` (`0x01010006`) = `android.permission.BIND_NOTIFICATION_LISTENER_SERVICE`, which Android requires before it binds a listener (ADR-488); its class may extend `NotificationListenerService` (ADR-487). These IDs join the resource map only when used.

**Contracts.** `xax_platform.posix_async_api` (owned sockets, `accept4`, `poll`, `timerfd_*`, `eventfd`, pthread mutex/condition, `rename`/`fsync`/`unlink`) and `xax_android_platform` (`native_window_api`, `media_codec_api`, `aaudio_api(direction)`) are typed `android-aapcs64-c` declarations; their libraries become `DT_NEEDED` entries and their tokens and effects erase. `CAPABILITIES` lists exact SDK members with permission rules, release pairs and minimum API; `CALLBACK_ABSTRACT_METHODS` lists the methods each callback type requires. The managed-APK build applies them (`ANDROID-PLATFORM-RULES`, `ANDROID-DECLARATIONS-RULES`).

## 17. Windows x86-64 hosted PE slice (2026-10-02)

Target `x86_64-windows-pe-v1` adds the `win64-c` foreign ABI to the general x86-64 operation set. It is a platform/ABI package choice; no Windows concept enters the kernel.

### 17.1 Imports

A `call_foreign` declaration names `(abi, library, symbol, typed interface)`. The x86-64 backend lowers it to `call qword [rip+disp32]`; the PE container allocates one import-address-table slot per distinct `(library, symbol)` and the Windows loader binds it. Effect and resource arguments are proof values and erase. Pointer-sized platform words (`HANDLE`, `LPOVERLAPPED`) are typed `b64`; caller buffers are borrowed address-space-1 pointers whose lifetime the verifier checks at the call. Allocator/deallocator contracts (HeapAlloc/HeapFree) carry the same linear heap-owner rules as the POSIX package.

### 17.2 Ownership of foreign ABIs

Each foreign ABI string is owned by one backend and profile: x86-64 accepts `win64-c` on the PE profile and `linux-x86_64-syscall-v1`/`sysv-x86_64-c` on the Linux profiles (§19), AArch64 accepts only `android-aapcs64-c`, wasm32 accepts only `wasm32-import`, and the JVM accepts only `jvm-invokestatic`, `jvm-invokevirtual`, and `jvm-getstatic` (§20). The RISC-V raw profile accepts no foreign ABI. Declarations for another ABI reject (`XAX.FOREIGN.ABI`) rather than being reinterpreted. Raw load images cannot bind imports and reject import-bearing images (`XAX.NATIVE.IMPORTS`).

### 17.3 Process lifecycle

The PE entry point is the XAX entry function itself: it takes no machine parameters and returns only integers (`XAX.PE.ENTRY`). The container emits no startup or exit code. Because a process whose loader worker threads are alive does not end when the entry returns, termination is the program's explicit `ExitProcess` call. TLS callbacks and exception/unwind tables are absent until explicit contracts require them (OI-33). Exports are §21.9h's DLL members; the only resource is an application icon (§17.6).

### 17.4 Heap views

`heap_view` lowers to a null test plus `ud2` on failure, then stores the base. Static heap accesses fold the view offset into `[base+disp]`; checked accesses compare the dynamic offset against `extent - size` and trap with `ud2` before `[base+index+disp]`. `VirtualAlloc` is declared with a zero-filled, 4096-aligned allocator contract (committed pages are zero-filled by the platform), so checked loads over the whole view are initialization-proven; `VirtualFree(view, 0, MEM_RELEASE)` consumes the view.

### 17.5 Win64 callbacks and thread handles

A `win64-c` code-entry pointer names a pure XAX function with no proof parameters or results. Because the XAX Windows convention is already Win64, its address is the function entry; no adapter or runtime is emitted. `win32_thread_api` declares `CreateThread`, `WaitForSingleObject`, `GetExitCodeThread`, and `CloseHandle`. The returned thread handle travels with a linear proof resource through wait and result queries and is consumed by close. The committed Windows-host fixture executes that complete lifecycle and obtains the XAX callback's exit code (ADR-170).

A `win64-c-effect` code-entry pointer (ADR-489) names a function whose parameters begin with non-memory effect tokens and whose results begin with the same tokens, returned unchanged; the machine values after them carry no proof. Windows supplies that authority on each call, as it does for the process entry, and the tokens erase, so the address is again the function entry. Such a function may make foreign calls with its effects, so a window procedure is `(effects…, hwnd: b64, msg: b32, wparam: b64, lparam: b64) -> (effects…, b64)` and can call `DefWindowProcA`. Memory effects and views stay out of the interface: a procedure keeps state across calls in OS storage named by integers (window extra bytes, `GWLP_USERDATA`) and allocates and frees any memory it needs during the call. Windows calls a window procedure on the window's thread inside `DispatchMessage`, `SendMessage` and similar calls, which are ordinary foreign calls with the same effect. The committed Windows-host fixture installs a procedure on a `STATIC` window with `SetWindowLongPtrA(GWLP_WNDPROC)`, sends it a message and destroys the window.

A program registers its own window class by writing exposed addresses into `WNDCLASSEXA` (ADR-495): the class name's `pointer_address` goes into `lpszClassName` and the procedure's into `lpfnWndProc`, and the `RegisterClassExA` declaration takes the memory effects of both the struct and the name, so neither ends before the call. `compiler/bootstrap/evolution/native/0060/wndclass-name.xax` registers a class, creates a window of it, handles `WM_PAINT` and `WM_CLOSE` and unregisters it.

A WinRT delegate, such as the callback of `Application.Start` or a XAML event handler, is an object the program builds itself (ADR-518). It is a `HeapAlloc` block held as a `bits<64>` integer: the vtable pointer, then the vtable (`QueryInterface`, `AddRef`, `Release`, `Invoke` as the exposed addresses of `win64-c-effect` functions), then the reference count and state. The methods receive `this` as `bits<64>` and reach the block only by copying to and from their own stack views with `RtlMoveMemory` declarations. The count is not atomic, so every caller is in one apartment, and the object is not agile. `compiler/bootstrap/evolution/native/0060/winrt-delegate.xax` makes one and checks its methods, and `winrt-delegate-retained.xax` keeps one in the COM Global Interface Table after its creator has released it. `winui-start.xax` passes one to `Application.Start`; it has not run on Windows.

### 17.6 Application icon (ADR-479)

A `windows-pe-icon-v1` carrier is an identity-only TARGET: the prefix, then an ICO file's bytes. When the store holds one, an executable or DLL gets a `.rsrc` section after its last section, and the resource data directory names it. The section holds one `RT_ICON` per image (IDs 1 to n, in file order) and one `RT_GROUP_ICON` with ID 1, all with language 0. The image bytes are copied unchanged, so PNG entries need no conversion. The layout is deterministic: the directories, the data entries, then the images in order and the group, each padded to 8 bytes. An image without the carrier is unchanged. More than one carrier rejects `XAX.WINDOWS.RESOURCE` / `PE-ICON-UNIQUE`. Data the loader cannot use rejects `PE-ICON-DATA`, with actual `header` (reserved not 0 or type not 1), `entries` (no entry, or the directory past the data) or `image` (an image shorter than 8 bytes, outside the data, or neither PNG nor a 40-byte `BITMAPINFOHEADER`). Other targets ignore the carrier.

### 17.7 Subsystem (ADR-486)

A `windows-pe-subsystem-v1` carrier is an identity-only TARGET: the prefix, then one byte, 2 (`IMAGE_SUBSYSTEM_WINDOWS_GUI`) or 3 (`IMAGE_SUBSYSTEM_WINDOWS_CUI`). When the store holds one, the image's optional-header `Subsystem` field is that byte; without one, an executable is 3 and a DLL 2, as before. The carrier is part of the build's snapshot, so the same request always gives the same image. More than one carrier rejects `XAX.WINDOWS.SUBSYSTEM` / `PE-SUBSYS-UNIQUE` (actual: the count). A carrier whose byte is not 2 or 3, or whose identity is not the prefix plus exactly one byte, rejects `PE-SUBSYS-VALUE` (actual: the byte, or 0 for a wrong length). Other targets ignore the carrier.

### 17.8 Bounded stack (ADR-499)

An `xax-bounded-stack-v1` carrier is an identity-only TARGET, a module member like the subsystem carrier. While a store holds one, `verify`, `resolve` and `build` reject every function with a `call.group_member`, `call.indirect` or `function.address` node (`XAX.BOUNDS.STACK`, rules `STACK-BOUND-RECURSION`, `STACK-BOUND-INDIRECT-CALL` and `STACK-BOUND-CALLBACK`). It holds for every target. The rules, what they guarantee and what they do not cover are in [ADR-499](../XAX_DECISIONS.md#adr-499--bounded-stack-a-program-can-declare-that-its-call-graph-is-finite-and-closed-issue-352-release-0060-2026-12-23).

A foreign declaration may state its stack need, contract tag 3 at the end of its identity: the most bytes below the caller's stack pointer at the call that the callee, and everything it calls, may use (functions of this program that it re-enters included), below 2^32. It is trusted. While the store holds the carrier, a declaration without it rejects (`STACK-BOUND-FOREIGN`), except the Linux system calls and startup reads, which the compiler expands in place. The encoding and limits are in [ADR-547](../XAX_DECISIONS.md#adr-547--bounded-stack-a-foreign-declaration-states-its-stack-need-issue-352-release-0062-2026-12-26).

### 17.9 Proved termination (ADR-536)

An `xax-terminates-v1` carrier is an identity-only TARGET, a module member like the one above. While a store holds one, `verify`, `resolve` and `build` reject every function for which the compiler finds no proof that each run of it ends (`XAX.BOUNDS.TERMINATION`): a recursion group, an indirect call, a cycle with two entries, or a loop without a counter that moves strictly toward a limit that stays the same. A rejection does not say that the function runs forever. Foreign calls and target operations are assumed to return. It holds for every target. The accepted loop forms and the assumptions are in [ADR-536](../XAX_DECISIONS.md#adr-536--proved-termination-a-program-can-declare-that-every-function-of-it-ends-issue-456-release-0062-2026-12-25).
The size report gives the bound for x86-64 ([ADR-462](../XAX_DECISIONS.md#adr-462--the-size-report-gives-each-functions-stack-bound-issue-334-release-0055-2026-12-11)) and for static AArch64 ELF executables ([ADR-532](../XAX_DECISIONS.md#adr-532--the-size-report-gives-a-stack-bound-for-static-aarch64-elf-images-issue-352-release-0062-2026-12-25)). The other AArch64 outputs have none. The x86-64 bound counts the stated need of each import under the bounded-stack profile, in an image without a Windows export; in any other image, and for an import without a need, it is unknown.

### 17.10 Budgets (ADR-547 amendment 1)

An `xax-budget-v1` carrier is an identity-only TARGET, a module member like the ones above. While a store holds one,
`verify`, `resolve` and `build` hold every graph outside the pinned library `xax.budget` to the rules of
[`XAX_SPEC.md` §7](../XAX_SPEC.md) (`XAX.BUDGET`), and a build request names `x86_64-linux-elf-exec-v1` or
`x86_64-linux-elf-dynexec-v1`. The library, the limits, the statuses and what is not bounded are in
[ADR-547 amendment 1](../XAX_DECISIONS.md#adr-547-amendment-1--the-budget-profile-issue-358-rows-10-and-34-release-0062-2026-12-31).

## 18. wasm32 WASI slice (2026-10-02)

The Wasm family lowers `rotate.right` for a target that lists it (ADR-519). Widths 32 and 64 use `i32.rotr` and `i64.rotr`. Another width `N` with a zero amount copies the value; otherwise it ORs the right shift by `k` with the left shift by `N - k` and truncates to `N` bits. The result equals `XAX_SPEC.md` §4.2's for every width from 1 to 64.

The family lowers `call.group_member` (`XAX_SPEC.md`, recursion groups) as a direct call of the member, for a target that lists `call.direct`, so recursion groups build. `WASM-REENTRANT-FRAME` still rejects stack storage and aggregate results in a recursive function.

A function other than the module entry MAY have more than one machine result (ADR-519). The function type then lists the results in declaration order (WebAssembly multi-value), and proof results have no wasm value. None of them may be an aggregate or a sum (`WASM-ABI-VALUE`). The module entry keeps at most one machine result, and the legacy core-module targets are unchanged (`WASM-ABI-BITS`). The rule covers calls between the program's own functions. A foreign declaration has at most one machine result on every Wasm target: a call of a declaration with two or more rejects with `WASM-ABI-VALUE` (`WASM-ABI-BITS` on the legacy core-module targets), and the record names the declaration and its number of machine results. A function type whose parameters and machine results number more than 61 together declines (exit 2).

`heap_view` lowers to a null test with `unreachable`, then the base pointer (ADR-519). The extent of a pointer is the one the verifier proves. A borrowed view triple among a function's parameters or a node's results gives its pointer the token type's extent. `address.offset` and `pointer.cast` derive an extent as they do for stack storage, and `pointer.rebase` states one. A view pointer passed over block edges keeps the extent that all its edges agree on, and has none when they differ. A checked access traps outside that extent. `pointer.rebase` traps unless the address lies in the view at a multiple of the result's alignment (ADR-092); a 64-bit address rejects (`WASM-ADDRESS-POINTER-WIDTH`). A stack pointer passed over a block edge still has no extent (`WASM-CHECKED-POINTER-EXTENT`).

The family lowers the `xax-host-v1` memory members (§19.2b) with `memory.grow` (ADR-519). `commit` and `reserve` take `(bits<64>, memory) -> (ptr, heap owner, memory)` with an allocator contract whose size input is the operand and whose alignment is at most 65536. `free` takes `(ptr, view or heap owner, memory) -> (bits<64>, memory)` with a deallocator contract. An allocation takes `ceil(size / 65536)` new pages and returns their address. It returns null when the size is 0 or above `2^32 - 1`, or when the host refuses to grow the memory; `heap_view` then traps. `free` returns 0 and keeps the memory. Static storage stays below 65536 in the initial page, allocations start at 65536, and no memory is reused, so blocks never overlap. Any other `xax-host-v1` declaration rejects with `WASM-FOREIGN-ABI`. A host that holds a `Uint8Array` over `memory.buffer` must make a new one after a call, because growing the memory detaches it.

Target `wasm32-wasi-v1` adds `call_foreign` under the `wasm32-import` ABI: a declaration's `library` is the wasm import module and its `name` the field. Value types follow the wasm32 general profile (pointers are i32 linear-memory addresses). The module exports `_start` and `memory`; the entry takes and returns no machine values; termination is the program's explicit `proc_exit`. The WASI host is a platform-required runtime (UR-002); no JavaScript glue is generated or required.

Control flow ([ADR-525](../XAX_DECISIONS.md)). Every module of the Wasm family writes a function whose control-flow graph is reducible with nested `block`, `loop` and `if`, and any other function as one loop over block numbers. The two forms have the same results, traps, host calls and memory. The number, order and use of a function's locals are not part of the contract.

Bounded package: `xax_platform.wasi_preview1_api` (`args_sizes_get`, `fd_write`, `proc_exit`). `fd_write` iovec buffer words are exposed addresses (`pointer_address`, ADR-081); its declaration takes the buffer storage's memory effect as a second memory input/output so the buffer cannot end before the call. APIs that need provenance-carrying pointers reloaded from memory wait on OI-37.

## 18a. wasm32 browser slice (`wasm32-browser-v1`, ADR-103)

The target shares the WASI command container (§18): the module exports `_start` and `memory`, and `_start` takes and returns proof values only. Browser APIs are `wasm32-import` declarations in `xax_web.web_api()`, import module `xax-web-v1`:

| Binding | Inputs | Outputs | Host meaning |
|---|---|---|---|
| `query_copy` | `ptr<b8,rw>`, `bits<32>` capacity, `effect<io>`, memory | `bits<32>` length, `effect<io>`, memory | Copy the UTF-8 query string (without `?`) into at most `capacity` bytes; return its full length (a result above `capacity` reports truncation). |
| `set_body_text` | `ptr<b8,read>`, `bits<32>` length, `effect<io>`, memory | `effect<io>`, memory | Replace `document.body`'s text with the UTF-8 bytes. |
| `body_text_copy` | `ptr<b8,rw>`, `bits<32>` capacity, `effect<io>`, memory | `bits<32>` length, `effect<io>`, memory | As `query_copy`, for `document.body.textContent`. |
| `body_on_click` | event entry, `effect<io>` | `effect<io>` | Call the entry on every click on the body, after the current entry returns. |

`emit_browser_page(image)` returns one HTML file containing the base64 module plus a script that defines host functions for the imported bindings only, instantiates the module, and calls `_start` once. Any other import rejects (`WEB-IMPORT-DECLARED`). The script holds no allocator, scheduler, or event loop. The harness `run_browser_page` (tests only) loads the page in headless Chromium through Playwright and can click the body.

**Event entries (ADR-104).** A handler is passed as `FUNCTION_ADDRESS` with type `web_api().event_entry` (`ptr<opaque_identity<"code-entry:wasm32-browser-event">>`). Its parameters must be non-memory effects that it returns unchanged; the host supplies them on each call, as it does for `_start`. On wasm32 the address is `i32.const k`, and the module exports the handler as `entry_<k>`. The generated listener calls `exports["entry_" + k]()`. Listeners run to completion one at a time and no binding dispatches events synchronously, so entries never overlap.

## 19. Linux x86-64 hosted slice (2026-10-02)

Targets `x86_64-linux-elf-exec-v1` (static) and `x86_64-linux-elf-dynexec-v1` (explicit dynamic loader) keep XAX-internal calls on the general x86-64 register convention. Their external boundaries are the process entry, syscalls, and declared C imports. No Linux concept enters the kernel (ADR-084–ADR-089).

### 19.1 `linux-x86_64-syscall-v1`

A declaration has library `linux` and a canonical register-template name:

```text
name = nr                      -- machine operands passed in order
name = nr ":" arg ("," arg)*   -- arg = "$k" (k-th machine operand) | unsigned 64-bit decimal literal
```

Each machine operand is used exactly once, with at most six arguments, placed in `rdi, rsi, rdx, r10, r8, r9`; `eax` carries the number, and the result is the exact 64-bit `rax`. Proof values erase. With an allocator contract, the kernel's error range `-4095..-1` projects to the contract's nullable (zero) pointer, and `heap_view` then traps on null. Fixed literals (`PROT_READ|PROT_WRITE`, `MAP_PRIVATE|MAP_ANONYMOUS`, `fd = -1`) live in the template, so "anonymous private mappings are zero-filled" is part of the `mmap_anonymous` declaration identity rather than an assumption about caller arguments.

Syscalls that read or write program memory take the reached storage's memory effect. Bounded package: `xax_linux.linux_api()` (`read`, `write`, `openat`, `close`, `mmap_anonymous`, `munmap_view`, `exit_group`). Platform pointers are address-space-2 (heap/external) pointers.

### 19.2 `sysv-x86_64-c`

A declaration imports a C symbol from the shared library named by its soname (`library`). It lowers only on the explicit-loader profile; on the static profile it rejects (`SYSV-C-REQUIRES-DYNAMIC-PROFILE`). The artifact's `PT_INTERP` is exactly `/lib64/ld-linux-x86-64.so.2`; `DT_NEEDED` lists exactly the declared sonames (no default libc); each import gets one bind-now `R_X86_64_GLOB_DAT` GOT slot and is called through the shared `call_import` path.

Signatures are limited to register-passed psABI scalars: at most six integer or pointer arguments in `rdi, rsi, rdx, rcx, r8, r9`, at most eight f32/f64 arguments in `xmm0`–`xmm7` (the two sequences are independent), and at most one scalar result in `rax` or `xmm0` (`SYSV-C-SCALAR-CLASS`, ADR-102). ELF symbol lookup is global, so one symbol name cannot be imported from two libraries (`XAX.LINUX.IMPORT`); the declared library is a load dependency, not a direct binding.

Aggregates, stack arguments, variadics, and symbol versioning are OI-40.

**Callbacks (ADR-102).** A function C may call is passed as `FUNCTION_ADDRESS` with result type `xax_linux.linux_api().c_callback` (`ptr<opaque_identity<"code-entry:sysv-x86_64-c">>`), and the foreign declaration names that same type for its callback parameter. The calling convention is part of the type, so the verifier rejects an internal address passed to C and a C-entry address called with `CALL_INDIRECT`. The target must be pure (no proof parameters or results), because C cannot pass effect or resource tokens. Callbacks that read memory the C caller passes are OI-42. The backend places one adapter per such function after all functions; unused functions get none. The adapter is `sub rsp, 40`, zero-extending moves from `rdi, rsi, rdx, rcx` into the internal `rcx, rdx, r8, r9` (highest position first, so no source is overwritten before it is read), `call`, `add rsp, 40`, `ret`. Internal callees preserve `rbx, rbp, r12`–`r15`, the SysV callee-saved set, and the result is already in `rax`. Limits: at most four parameters of 8/16/32/64 bits, at most one integer or pointer result (`SYSV-ENTRY-SIGNATURE`), Linux profiles only (`SYSV-ENTRY-TARGET`).

### 19.2a `linux-x86_64-startup-v1`

`linux-x86_64-startup-v1` (ADR-094) reads the initial process stack inline, with no code before the entry function. It is owned by the Linux profiles and allowed only in the process entry function (`LINUX-STARTUP-PROCESS-ENTRY`). The declarations have library `linux` and these names: `argc() -> bits<64>`, `arg_length(i)`, `arg_copy(i, ptr<bytes,rw>, memory) -> (bits<64>, memory)`, `envc`, `env_length`, `env_copy`, and `auxv_value(type) -> bits<64>`.

An index at or past `argc`/`envc` traps. `*_length` excludes the terminating NUL. `*_copy` copies at most the destination view's static extent and returns the bytes copied, so a result below `*_length` reports truncation. `auxv_value` returns 0 when the type is absent. Lowering: the entry frame has no pushes, so `&argc = rsp + frame size`. Each read uses only volatile registers (`rax, rcx, rdx, rsi, rdi, r11`), with bounded scans to the `envp` NULL and `AT_NULL`, and `rep movsb` for copies.

Each read is treated like a call for allocation.

### 19.2b `xax-host-v1` host families

A foreign declaration with ABI `xax-host-v1` names one host member; its lowering belongs to the target, so one store
builds for Linux and Windows (ADR-400, ADR-471, ADR-473). The Wasm family lowers the memory members only (§18). ADR-400's memory members have library `xax` (`commit`,
`reserve`, `free`). The H1 members have the family as library and the member as name, and are recognized by name and
machine-operand count:

| Family | Member | Machine operands | Linux x86-64 | Windows x86-64 (PE) |
|---|---|---|---|---|
| `host.process` | `exit` | code | `exit_group(code)` | `ExitProcess(code)` |
| `host.process` | `argument_count` | none | startup `argc` (§19.2a) | `CommandLineToArgvW(GetCommandLineW())`'s count |
| `host.process` | `argument_length` | index | startup `arg_length` | the WTF-8 length of that argument |
| `host.process` | `argument_copy` | index, destination | startup `arg_copy` | the WTF-8 sequences that fit in the destination view |
| `host.file` | `open_read` | path | `openat(AT_FDCWD, path, O_RDONLY)` | `_wopen(path, _O_BINARY \| _O_RDONLY)` |
| `host.file` | `open_write` | path | `openat(AT_FDCWD, path, O_WRONLY \| O_CREAT \| O_TRUNC, 0644)` | `_wopen(path, _O_BINARY \| _O_WRONLY \| _O_CREAT \| _O_TRUNC, _S_IREAD \| _S_IWRITE)` |
| `host.file` | `read` | fd, buffer, bytes | `read` | `_setmode(fd, _O_BINARY)`, then `_read` |
| `host.file` | `write` | fd, buffer, bytes | `write` | `_setmode(fd, _O_BINARY)`, then `_write` |
| `host.file` | `close` | fd | `close` | `_close` |
| `host.memory` | `on_demand` | none | nothing (`reserve` is lazily backed) | a vectored handler that commits a touched page of a reserved region (ADR-480) |

- The argument members have the shapes of the startup reads: `argument_count() -> bits<64>`,
  `argument_length(index) -> bits<64>` and `argument_copy(index, ptr<bytes,rw>, memory) -> (bits<64>, memory)`, which
  copies at most the destination view's static extent and returns the bytes copied (a result below the length reports
  truncation). An index at or past the count traps on both hosts. Values are native (ADR-472): Linux bytes, Windows
  WTF-8. On Linux they are startup reads, so they are allowed only in the process entry
  (`LINUX-STARTUP-PROCESS-ENTRY`); Windows lowers them in any function, freeing the argument array after each call
  (ADR-474).
- A path is a NUL-terminated native value (ADR-472). On Windows the lowering converts its WTF-8 bytes to UTF-16 in a
  2048-unit stack buffer: a path of more than 2047 units fails as `too_long` (`ENAMETOOLONG`, 38), and a lead byte
  without its continuation bytes fails as `invalid` (`EINVAL`, 22), with no call.
- A result is `bits<64>`: the descriptor or the byte count. A failed `host.file` member returns
  `-(class | native << 8)` (ADR-478), so `(-r) & 255` is the portable class and `(-r) >> 8` the native code:

  | Class | Value | Linux `errno` | Windows CRT `errno` |
  |---|---|---|---|
  | `not_found` | 1 | `ENOENT`, `ENOTDIR` | `ENOENT`, `ENOTDIR` |
  | `permission` | 2 | `EACCES`, `EPERM`, `EISDIR` | `EACCES`, `EPERM`, `EISDIR` |
  | `exists` | 3 | `EEXIST` | `EEXIST` |
  | `invalid` | 4 | `EINVAL`, `EBADF` | `EINVAL`, `EBADF` |
  | `too_long` | 5 | `ENAMETOOLONG` (36) | `ENAMETOOLONG` (38) |
  | `io` | 6 | `EIO` | `EIO` |
  | `other` | 7 | any other | any other |

  The native code is the Linux `errno` or the Windows C runtime's `errno` (the members are CRT calls). A directory
  opened for writing is `permission` on both hosts. On Linux `open_read` of a directory succeeds and `read` then fails
  as `permission` (`EISDIR`); on Windows the open fails as `permission`. This is a declared target difference.
- On Windows every descriptor a member reads or writes is in binary mode: no CRLF translation, as on Linux.
- On Windows the lowering calls imports through `win64-c` declarations the store carries, as `commit` does with
  `VirtualAlloc`: `kernel32.dll` `ExitProcess`, `GetCommandLineW` and `LocalFree`, `shell32.dll` `CommandLineToArgvW`,
  and `msvcrt.dll` `_read`, `_write`, `_close`, `_setmode`, `_wopen` and `_errno` (every `host.file` member). A
  function that the module lists and never calls keeps them without code. Without the declaration the build fails.
- A declaration with library `host.` and a member this target does not lower (another name, or another operand
  count) is rejected with `XAX.NATIVE.HOST` / `HOST-FAMILY-UNSUPPORTED`: the calling function's CID, the family as
  expected and the member as actual. On Windows a member whose import declaration the store lacks gets the same rule,
  with the import (`msvcrt.dll _setmode`) as expected (ADR-475). Other `xax-host-v1` names stay unknown declarations
  (`NATIVE-FOREIGN-ABI`).

### 19.3 Process lifecycle

As on Windows (§17.3), the container emits no code: `e_entry` is the XAX entry function, which takes no machine parameters, returns at most one integer (`XAX.LINUX.ENTRY`), and ends the process with an explicit `exit_group`. Linux starts a process with RSP 16-byte aligned and no return address, so the entry function is lowered as a process entry. Its frame uses that alignment, it saves no callee-saved registers, and its `ret` lowers to `ud2`, so returning traps instead of exiting or jumping to an unknown address. argv/env/auxv, TLS, signals, and unwind data are absent until explicit contracts require them (OI-33).

### 19.4 `linux-x86_64-process-v1` (ADR-224, 2026-10-08)

`xax_linux.process_contract()` states, as versioned data, what a host may rely on when it runs a Linux x86-64 XAX executable. It describes behaviour §19.1–§19.3 already define and adds no runner or runtime. Container: ELF64 `ET_EXEC` whose `e_entry` is the XAX entry function. Runtime: none. Entry: §19.3. Inputs: fd 0 through `linux.read`, and argc/argv/envp/auxv only through §19.2a reads in the entry function (this supersedes the last sentence of §19.3 for argv/env/auxv).

Outputs: fds 1 and 2 through `linux.write`. Termination: only an explicit `exit_group`, whose `b32` argument modulo 256 is the exit status; a failed check or a return from the entry executes `ud2`, so the process receives `SIGILL`. System calls: exactly the declared syscall imports the program reaches. Confinement is the host's concern. `tests/test_xax_linux_process_contract.py` exercises every clause; changing a clause requires a new identity.

## 20. JVM slice (`jvm-classfile-v1`, ADR-112, 2026-10-03)

The JVM is a target; no Java semantics enter the kernel. One class file (major version 61) holds every reachable function as a `public static` method and is packaged in a stored, byte-deterministic JAR. A library JAR's module may name its class and methods with `jvm-export-v1` members (ADR-434): `jvm-export-v1`, `uleb(len) class`, `uleb(len) method`, the function's CID. The class name is a binary internal name (segments of ASCII letters, digits, `_` and `$`, not starting with a digit, joined by `/`), the method an ASCII Java identifier without `$` that is not `f` and digits, each at most 256 bytes; the native compiler implements it (ledger 0047-jvm-export-*, the reference does not); rejections are `XAX.JVM.EXPORT` (`JVM-EXPORT-CARRIER`, `-NAME`, `-CLASS`, `-DUPLICATE`, `-ENTRY`, `-TARGET`).

Exported methods of a library class with linear memory hold the class lock, so Java threads may call them (ADR-516): `entry` and every exported method are `public static synchronized`. The `f<index>` and `xax$` methods of every library class are `private` (ADR-528). After a trap in a library class, later calls may trap too. In an APK build, a class with linear memory has an `entry` that holds the class monitor around the function's code. Callback methods take no lock: a JVM interface callback does not reach the linear memory (`JVM-CALLBACK-LINEAR-MEMORY`).

### 20.1 Member declarations

A declaration's `library` is the class's internal name (`java/io/PrintStream`). Its `name` is `member(descriptor)` for methods or `field:descriptor` for static fields. The machine inputs and outputs must match the descriptor exactly: Z/B/C/S/I/J ↔ `bits` 1/8/16/16/32/64, F/D ↔ f32/f64, and `L…;`/`[…` ↔ `ptr<opaque-identity "jvm-ref:" + descriptor>` (`xax_jvm.jvm_reference_type`). For `jvm-invokevirtual` the receiver is the first machine input and has type `L<library>;`. Effects ride along as proof inputs and outputs, as on every other platform, and are erased. Rejections: `JVM-FOREIGN-DESCRIPTOR-TYPE`, `JVM-FOREIGN-ARITY`, `JVM-METHOD-DESCRIPTOR`.

### 20.2 Values, traps, and exceptions

Narrow JVM arguments (B, C, S) are narrowed explicitly with `i2b`/`i2c`/`i2s`, and B/S results are masked back to unsigned bits, so the conversion is part of the declaration rather than an assumption. A Java exception escaping a foreign member is not an XAX value: it unwinds through XAX frames and ends the program, exactly like a trap. Catching one would need an explicit foreign-unwind adapter (`XAX_SPEC.md` §21.6), which does not exist yet.

### 20.3 Process lifecycle

`JVM_EXECUTABLE_JAR` requires an entry that takes and returns only proof values. The generated `main(String[])` calls it and returns, which ends the JVM with status 0 when no other non-daemon thread exists; this is the platform's lifecycle. Other statuses are an explicit `System.exit(I)V` call.

## 21. RISC-V RV64 raw slice (`riscv64-baremetal-raw-v1`, ADR-113, 2026-10-03)

LP64 integer calling convention: arguments in a0–a7, one result in a0, `ra` for the return address, and s0–s11 preserved (the allocator uses s1–s11 and saves the ones it touches). The image needs only RV64I plus M and contains no data, relocations, or runtime. A wrapping container (Linux ELF, board package) adds the platform's entry contract, as on the other ISAs.

## 22. Linux AArch64 slice (`aarch64-linux-elf-*-v1`, ADR-123, 2026-10-03)

Syscalls: `linux-aarch64-syscall-v1`, the §19 template identity with asm-generic numbers, `x0..x5` arguments and `x8` number, reached through a compiler-generated thunk for each referenced name (operands staged in `x9..x14`). Declarations of one name share it when the thunks are equal; one with the allocator contract and one without it have their own. A C symbol has one import and one thunk for all its declarations. C imports: `aapcs64-linux-c`, AAPCS64 register arguments, through `/lib/ld-linux-aarch64.so.1` on the dynexec profile only. The process entry is reached from an 8-byte stub that traps if the entry returns.

## 23. SPIR-V compute slice (`spirv-compute-v1`, ADR-124, 2026-10-03)

Entry contract: `(bits<32> invocation, (ptr<bits<32>>, heap_view<E>, memory)...) -> (view triples)`. Binding *i* of set 0 is triple *i*; binding *k* is the status word; push constant 0 is the launch count. The Vulkan loader and driver are platform-required and recorded as such; the module contains no runtime. Traps raise the status word with `atomicMax` and end only their own invocation.

Control flow ([ADR-515](../XAX_DECISIONS.md)). A graph in the structured class is lowered with `OpSelectionMerge` and
`OpLoopMerge` and real blocks; every other graph is a dispatch loop (one `OpSwitch` in a loop). The structured class:

- at most 256 blocks and 512 edges, every block reachable, no `trap` terminator;
- every block emitted exactly once, in a place its edges reach by a branch, a merge, `continue` or `break`;
- a back edge goes only to the innermost loop's header;
- a loop has one target outside it where control goes on; any other way out is a path only that branch reaches;
- a block with several predecessors follows the merge of the innermost selection they all leave.

Each loop is entered through a selection that every live invocation takes, so no value computed in the loop dominates
the code after it. Both lowerings keep values in Function variables and have the same bindings, traps and race rule.

Checked accesses in loops ([ADR-526](../XAX_DECISIONS.md)). A structured loop with no loop inside it, a header test
`counter < bound`, a counter that moves by multiples of 4 and a bound that is fixed in the loop is written twice when
its body has 4-byte accesses at the counter. A test before the loop picks the copy without those checks when the
counter is a multiple of 4 and the bound lies within every view they read or write. Otherwise the checked loop runs.
Buffers, status word and the access that traps are the same either way.

## 24. Concurrent and reentrant entry (ADR-504)

No kernel operation names mutable global storage: a function reaches bytes only in its own stack allocations, in
allocations it makes, through its parameters and foreign results, and through target operations (a device or system
register). So two activations share storage only when a caller, a foreign contract or a target contract gives it to both.
The table says, for the main ways the platform enters XAX code, whether a second activation may
start while one is running: on another thread (concurrent) or on the same thread, inside a call the first one made
(reentrant).

| Entry | Concurrent | Reentrant | Why, and what the caller owes |
|---|---|---|---|
| Process entry (ELF `e_entry`, PE entry, browser `_start`, JAR `main`) | No | No | The platform starts it once. |
| Thread entry `thread-v1` (`XAX_SPEC.md` §7.3) | Yes | No | The one function with a view and a memory effect that a foreign call starts on a new thread. The spawner has no access to that view until the join. |
| C callbacks: `sysv-x86_64-c`, `win64-c`, `android-aapcs64-c` | Yes | Yes | The entry has no proof parameters or results (`GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY`), so it receives no view, memory effect or resource; each activation uses its thread's stack. What an integer or pointer argument refers to is outside the proof. |
| `win64-c-effect` (§17.5) | Yes | Yes | Its only proof values are non-memory effect tokens, beside machine values, and no XAX state survives a call. Windows calls a window procedure on the window's thread. An effect token orders one activation, never two; state kept in OS storage is the program's to synchronize. |
| `sysv-x86_64-c-lend` (`XAX_SPEC.md` §21.9a) | Yes | Yes | The lent view is read-only. The caller must not write the lent bytes while the C call that was lent them runs (a duty this table states; the verifier cannot check it). |
| `wasm32-browser-event` (§18a) | No | No | The browser runs one handler to completion and no binding of the package dispatches an event synchronously. Another binding that did would need this row to change first. |
| JVM interface callbacks (`XAX_SPEC.md` §21.9c) | Yes | Yes | No proof parameters or results, no stack allocation is reachable (`JVM-ENTRY-SHADOW-STACK`), and the linear memory is not reached (`JVM-CALLBACK-LINEAR-MEMORY`), so a callback takes no lock. |
| Native exports: JNI bridge (`XAX_SPEC.md` §21.9c, ADR-165), Android shared-object JNI (ADR-437), Windows DLL (`XAX_SPEC.md` §21.9h) | Yes | Yes | As for C callbacks. Where an export has a view or memory parameter (the bridge has none), that proof is erased and the caller owes it: no other call may run while this one can write the bytes, or while another writes bytes this one reads. JNI ties a `JNIEnv*` to its thread. |
| Windows `DllMain` (§21.9h) | No | Not stated | The loader holds its lock, so no second thread enters; `WINDOWS-DLLMAIN-LOADER-LOCK` bounds what it may call. |
| JVM library export (`jvm-export-v1`, ADR-434) | Yes | Yes | With linear memory the exported methods hold the class lock, so one activation runs at a time and the same thread may enter again (ADR-516). Without it a method has no shared storage of its own. The caller does not make a method wait for another thread that calls the same class. After a trap, later calls may trap too. |
| `entry` of a class in an APK build (libxposed module, class method override) | Yes | Yes | With linear memory `entry` holds the class monitor (ADR-516), as for a library export. Without it the class has no shared storage of its own. |
| Board interrupt and trap handlers (`XAX_SPEC.md` §21.9g) | By contract | By contract | The package's entry contract states it (docs/06 §6.2). |
| SPIR-V kernel (`XAX_SPEC.md` §21.9f) | Yes | No | Invocations run together by design; each stores only to its own element (`SPIRV-KERNEL-OWN-ELEMENT`). |

Not in the table: the board reset entry, the views profiles that a test host calls, and the generated Android
managed-class and Activity bridges, which end in one of the native exports above.

A foreign thread API is not an entry of its own: the platform packages' thread declarations take a C callback, under the
second row. So a thread started this way receives no view, memory effect or resource and returns none. A foreign
declaration can move one view to a new thread through a thread entry ([`XAX_SPEC.md`
§7.3](../XAX_SPEC.md#73-data-races-and-synchronization-libraries)). The library `xax.thread`
([ADR-545](../XAX_DECISIONS.md#adr-545--threads-an-agent-with-the-states-free-and-holding-one-agent-for-a-thread-and-a-windows-form-issues-350-and-456-release-0062-2026-12-26),
[`compiler/stdlib`](../compiler/stdlib/README.md#xaxthread)) starts and joins such threads on Linux and Windows x86-64
and passes values between them by copy. Nothing here claims that a program is free of data races. The verifier checks
one activation at a time; what foreign code, a raw access or an exposed address shares between threads is not checked
(ADR-504).
