# XAX Specification

**Status:** merged v0.1 normative architecture

**Source set:** founding architecture plus Stages 01–17

**Authority:** this document is the canonical merged documentation specification; it does not replace the canonical semantic program representation defined here.

## Contents

- [1. Normative language and precedence](#1-normative-language-and-precedence)
- [2. Foundational invariants](#2-foundational-invariants)
- [3. Canonical semantic program model](#3-canonical-semantic-program-model)
  - [3.1 Entities and containment](#31-entities-and-containment)
  - [3.2 Identity classes](#32-identity-classes)
  - [3.3 Recursive functions](#33-recursive-functions)
  - [3.4 Block-parameter SSA](#34-block-parameter-ssa)
  - [3.5 Edge classes](#35-edge-classes)
  - [3.6 Operations and nodes](#36-operations-and-nodes)
  - [3.7 Control](#37-control)
- [4. Types, values, constants, and layout](#4-types-values-constants-and-layout)
  - [4.1 Core type families](#41-core-type-families)
  - [4.2 Exact scalar semantics](#42-exact-scalar-semantics)
  - [4.3 Aggregates and sums](#43-aggregates-and-sums)
  - [4.4 Pointer and function types](#44-pointer-and-function-types)
  - [4.5 Effect and capability separation](#45-effect-and-capability-separation)
  - [4.6 Constants, zero, poison, and undefined values](#46-constants-zero-poison-and-undefined-values)
  - [4.7 Semantic type versus physical layout](#47-semantic-type-versus-physical-layout)
  - [4.8 Reinterpretation and proof facts](#48-reinterpretation-and-proof-facts)
- [5. Memory, pointers, ownership, and resources](#5-memory-pointers-ownership-and-resources)
  - [5.1 Storage objects](#51-storage-objects)
  - [5.2 Pointer facts and addressing](#52-pointer-facts-and-addressing)
  - [5.3 Load, store, copy, and move](#53-load-store-copy-and-move)
  - [5.4 Aliasing](#54-aliasing)
  - [5.5 Volatile, MMIO, and DMA](#55-volatile-mmio-and-dma)
  - [5.6 Raw operations](#56-raw-operations)
  - [5.7 Resources](#57-resources)
- [6. Effects, calls, and errors](#6-effects-calls-and-errors)
  - [6.1 Effect partial order](#61-effect-partial-order)
  - [6.2 Effect summaries](#62-effect-summaries)
  - [6.3 Recoverable errors and foreign exceptions](#63-recoverable-errors-and-foreign-exceptions)
- [7. Concurrency, atomics, interrupts, and real-time profiles](#7-concurrency-atomics-interrupts-and-real-time-profiles)
  - [7.1 Atomic operations and orders](#71-atomic-operations-and-orders)
  - [7.2 Target atomic capability](#72-target-atomic-capability)
  - [7.3 Data races and synchronization libraries](#73-data-races-and-synchronization-libraries)
  - [7.4 Interrupts and target traps](#74-interrupts-and-target-traps)
  - [7.5 SIMD/GPU boundary](#75-simdgpu-boundary)
  - [7.6 Real-time profiles](#76-real-time-profiles)
- [8. Compile-time execution, specialization, and metaprogramming](#8-compile-time-execution-specialization-and-metaprogramming)
  - [8.1 One semantic language](#81-one-semantic-language)
  - [8.2 Isolation and authority](#82-isolation-and-authority)
  - [8.3 Generic programming](#83-generic-programming)
  - [8.4 Semantic introspection and construction](#84-semantic-introspection-and-construction)
  - [8.5 Determinism, boundedness, caching](#85-determinism-boundedness-caching)
- [9. Canonical serialization, identity, and versioning](#9-canonical-serialization-identity-and-versioning)
  - [9.1 Store invariants](#91-store-invariants)
  - [9.2 Container v1](#92-container-v1)
  - [9.3 Primitive encoding](#93-primitive-encoding)
  - [9.4 Semantic object envelope and CID](#94-semantic-object-envelope-and-cid)
  - [9.5 Core object kinds](#95-core-object-kinds)
  - [9.6 References and interning](#96-references-and-interning)
  - [9.7 CID, lineage, Merkle DAG, and mutation](#97-cid-lineage-merkle-dag-and-mutation)
  - [9.8 Non-semantic metadata, record order, index, and integrity](#98-non-semantic-metadata-record-order-index-and-integrity)
  - [9.9 Version evolution, compatibility, and corruption](#99-version-evolution-compatibility-and-corruption)
- [10. AI workspace, queries, transactions, and diagnostics](#10-ai-workspace-queries-transactions-and-diagnostics)
  - [10.1 Workspace model](#101-workspace-model)
  - [10.2 Core query families](#102-core-query-families)
  - [10.3 Transactions](#103-transactions)
  - [10.4 Conflict classes](#104-conflict-classes)
  - [10.5 Machine-first diagnostics](#105-machine-first-diagnostics)
  - [10.6 Compact transport](#106-compact-transport)
- [11. Universal target model](#11-universal-target-model)
  - [11.1 Target package](#111-target-package)
  - [11.2 Capabilities and memory spaces](#112-capabilities-and-memory-spaces)
  - [11.3 Registers and instructions](#113-registers-and-instructions)
  - [11.4 Opaque operations](#114-opaque-operations)
  - [11.5 Legalization, selection, scheduling, formats](#115-legalization-selection-scheduling-formats)
- [12. ABI, foreign interoperability, platform capabilities, and standard environment](#12-abi-foreign-interoperability-platform-capabilities-and-standard-environment)
  - [12.1 ABI boundary](#121-abi-boundary)
  - [12.2 ABI model](#122-abi-model)
  - [12.3 Foreign import/export contracts](#123-foreign-importexport-contracts)
  - [12.4 Platform capabilities](#124-platform-capabilities)
  - [12.5 Freestanding-first environment and dynamic linking](#125-freestanding-first-environment-and-dynamic-linking)
- [13. Compiler core, verifier, incrementality, and semantic database](#13-compiler-core-verifier-incrementality-and-semantic-database)
  - [13.1 Services](#131-services)
  - [13.2 Verification layers](#132-verification-layers)
  - [13.3 Dependencies and invalidation](#133-dependencies-and-invalidation)
  - [13.4 Determinism and parallelism](#134-determinism-and-parallelism)
  - [13.5 Trusted core](#135-trusted-core)
- [14. Optimization, lowering, code generation, and cost model](#14-optimization-lowering-code-generation-and-cost-model)
  - [14.1 Pipeline](#141-pipeline)
  - [14.2 Optimization legality](#142-optimization-legality)
  - [14.3 Correctness mechanisms](#143-correctness-mechanisms)
  - [14.4 Lowering and machine code](#144-lowering-and-machine-code)
  - [14.5 Cost model](#145-cost-model)
- [15. Packages, builds, security, reproducibility, and supply chain](#15-packages-builds-security-reproducibility-and-supply-chain)
  - [15.1 Package identity and resolution](#151-package-identity-and-resolution)
  - [15.2 Snapshots](#152-snapshots)
  - [15.3 Builds](#153-builds)
  - [15.4 Reproducible input closure and modes](#154-reproducible-input-closure-and-modes)
  - [15.5 Capability security](#155-capability-security)
  - [15.6 Integrity, signatures, provenance, trust](#156-integrity-signatures-provenance-trust)
- [16. Bootstrapping, self-hosting, and repository continuity](#16-bootstrapping-self-hosting-and-repository-continuity)
  - [16.1 Bootstrap roles](#161-bootstrap-roles)
  - [16.2 Bootstrap milestones](#162-bootstrap-milestones)
  - [16.3 Trust](#163-trust)
  - [16.4 Repository continuity](#164-repository-continuity)
  - [16.5 Compiler migration steps](#165-compiler-migration-steps)
- [17. Conformance model reference](#17-conformance-model-reference)
- [18. Benchmark and evidence reference](#18-benchmark-and-evidence-reference)
- [19. Open implementation choices](#19-open-implementation-choices)
- [20. Versioning and change rule](#20-versioning-and-change-rule)
- [21. Universal replacement](#21-universal-replacement)
  - [21.1 Definition](#211-definition)
  - [21.2 Replacement conformance levels](#212-replacement-conformance-levels)
  - [21.3 Evidence labels](#213-evidence-labels)
  - [21.4 Universal Replacement Matrix](#214-universal-replacement-matrix)
  - [21.5 Kernel admission rule](#215-kernel-admission-rule)
  - [21.6 Lowering of conventional programming models](#216-lowering-of-conventional-programming-models)
  - [21.7 Platform classes](#217-platform-classes)
  - [21.8 Executable and object formats](#218-executable-and-object-formats)
  - [21.9 Foreign ecosystem import](#219-foreign-ecosystem-import)
  - [21.9a Linux x86-64 hosted profiles](#219a-linux-x86-64-hosted-profiles)
  - [21.9b Browser pages](#219b-browser-pages)
  - [21.9c JVM class files](#219c-jvm-class-files)
  - [21.9d RISC-V RV64 raw images](#219d-risc-v-rv64-raw-images)
  - [21.9d.1 x86-64 views profile](#219d1-x86-64-views-profile)
  - [21.9e Linux AArch64 hosted profiles](#219e-linux-aarch64-hosted-profiles)
  - [21.9f SPIR-V compute for Vulkan](#219f-spir-v-compute-for-vulkan)
  - [21.9g Board packages](#219g-board-packages)
  - [21.9h Windows x86-64 hosted profile: DLLs, imports, COM](#219h-windows-x86-64-hosted-profile-dlls-imports-com)
  - [21.10 Standard semantic libraries](#2110-standard-semantic-libraries)
  - [21.11 Observability](#2111-observability)
- [Appendix A. Android arm64-v8a hosted target note (2026-10-01)](#appendix-a-android-arm64-v8a-hosted-target-note-2026-10-01)
- [Appendix B. Android direct artifact and SDK-package note (2026-10-01)](#appendix-b-android-direct-artifact-and-sdk-package-note-2026-10-01)
  - [Declarative Surface Activity profile (2026-10-07)](#declarative-surface-activity-profile-2026-10-07)
  - [Platform declarations and capability contracts (2026-10-08, ADR-203/204)](#platform-declarations-and-capability-contracts-2026-10-08-adr-203204)
- [Platform carrier replacement v1 (2026-10-07)](#platform-carrier-replacement-v1-2026-10-07)

## 1. Normative language and precedence

The keywords **MUST**, **MUST NOT**, **SHOULD**, **SHOULD NOT**, and **MAY** are normative when uppercase.

When requirements conflict, implementations and future revisions MUST resolve them in this order:

1. semantic correctness and exact meaning;
2. deterministic machine interpretation of meaning;
3. AI generation reliability and repair cost per successful semantic change;
4. runtime performance/latency, then memory footprint, then binary footprint;
5. compilation (generated-code) quality;
6. universal hardware/platform portability and target extensibility;
7. deterministic/reproducible builds and tooling behavior;
8. locality and incremental operation;
9. compiler/toolchain simplicity;
10. human convenience.

(Refined by ADR-078; ranks 1–2 together are the mission's "semantic correctness".)

Human readability, writability, naming style, formatting, and textual source preservation have no normative weight.

Document precedence: this specification is normative; `docs/NN_*.md` stage documents are detailed normative text subordinate to it on conflict; `XAX_CONFORMANCE.md` and `XAX_BENCHMARKS.md` define test and measurement obligations; `XAX_DECISIONS.md` records adopted rationale; `XAX_AI_Native_Programming_Language_Architecture.md` states founding principles and architecture intent and never overrides this specification; `XAX_STATE.md`, `XAX_HANDOFF.md`, and `XAX_REPLACEMENT_MATRIX.json` record evidence, never requirements.

A later implementation choice MUST NOT silently weaken a higher-ranked requirement. Performance, portability, and self-hosting claims are objectives until supported by the evidence required in `XAX_BENCHMARKS.md` or `XAX_CONFORMANCE.md`.

## 2. Foundational invariants

| ID | Requirement |
|---|---|
| FND-001 | **Meaning is source.** The authoritative XAX program is its canonical semantic state. |
| FND-002 | Human-readable dumps, diagrams, pseudocode, diagnostic notation, disassembly, and protocol fallback text are projections, never authoritative XAX source. |
| FND-003 | XAX MUST NOT require a permanent second language or DSL for targets, ABI descriptions, builds, packages, macros, templates, or metaprogramming. |
| FND-004 | XAX MUST NOT require a runtime, GC, allocator, scheduler, reference-counting runtime, exception runtime, libc, OS, dynamic loader, or startup library unless explicitly required by the program or selected target/platform contract. |
| FND-005 | No allocation, deallocation, synchronization, syscall, initialization, ownership transfer, exception edge, scheduler interaction, I/O, or capability acquisition/release may be introduced invisibly. |
| FND-006 | Core semantics MUST NOT hardcode contemporary CPU, accelerator, OS, object-format, or ABI assumptions. |
| FND-007 | AI interaction SHOULD be local, query-driven, machine-first, and transactional; whole-repository context is not a requirement. |
| FND-008 | XAX MUST NOT claim universal superiority over all assembly. Code-quality claims MUST identify target, workload, semantic contract, objective, baseline, and measurement method. |
| FND-009 | A bare-metal deployment consisting only of a program graph and sufficient target package is valid. |
| FND-010 | Every abstraction either erases before runtime or has explicitly requested runtime semantics. |
| FND-011 | A safety claim MUST name its mechanism (a verifier rule, a target contract, or a platform library) and MUST NOT extend to foreign code or to a domain the implementation does not cover. The current classification is [`docs/SAFETY_SCOPE.md`](docs/SAFETY_SCOPE.md); the foreign boundary is [`docs/TRUST_BOUNDARY.md`](docs/TRUST_BOUNDARY.md). |

## 3. Canonical semantic program model

### 3.1 Entities and containment

A XAX program is a persistent, typed, directed semantic graph using block-parameter SSA plus explicit data, control, effect, resource, and target-dependency relations.

Conceptually:

```text
ProgramRoot
  -> Module*
       -> Type*
       -> Constant*
       -> Function* / RecursionGroup*
            -> Function+
                 -> Block+
                      -> BlockParameter*
                      -> Node*
                      -> Terminator
       -> TargetRequirement*
       -> Import*
       -> Export*
```

The notation is explanatory only.

A module owns or references functions, types, constants, imports, exports, required target/platform semantics, and module capabilities. File paths, symbol spelling, source-line order, formatting, and human names MUST NOT determine meaning.

A function has:

```text
Function {
  interface
  call_contract
  declared_capabilities
  entry_block
  blocks
  semantic_attributes
}
```

External dependencies enter through explicit values, resources, capabilities, immutable entity references, or target/platform references. There are no implicit captures.

### 3.2 Identity classes

XAX distinguishes:

- **persistent identity:** immutable content identity across sessions;
- **graph-local identity:** block/node/parameter/result identity inside one immutable graph carrier;
- **workspace handle:** compact session-local reference used by query/mutation tooling;
- **logical lineage identity:** optional non-semantic continuity identity mapping successive immutable revisions.

Workspace handles and lineage identities MUST NOT replace content integrity.

### 3.3 Recursive functions

Content-addressed objects MUST remain acyclic at the CID level. Therefore:

- a non-recursive function MUST be serialized as a standalone `function` object;
- a recursive strongly connected component, including a self-recursive singleton, MUST be serialized in a `recursion_group` carrier;
- a `recursion_group` MUST contain exactly one recursive strongly connected component of its group-local call graph: every member reaches every member through `call.group_member` edges, and a singleton member calls itself. A group violating this rejects (`GRAPH-RECURSION-SCC`);
- members of a recursion group use deterministic group-local indices for internal recursive references;
- member order is canonical (`GRAPH-RECURSION-ORDER`). Each member has an erased key: its graph-fragment reference table and body with every group-local member index removed, plus its parameter and return type CIDs. For each start member, the candidate order is breadth-first discovery from that member following group calls in block/node order; its descriptor is, per position, the member's erased key and its callee indices renumbered to candidate positions. The canonical order is the candidate with the lexicographically smallest descriptor; candidates with equal descriptors encode byte-identical groups. A group not in canonical order rejects;
- a persistent member identity is `(recursion_group CID, member_index)`.
- that identity is callable as a **group member function** (ADR-125): a `function` object whose single reference is the `recursion_group` and whose body is the canonical ULEB `member_index` (no parameter or return lists; its interface is the member's). `call.direct` and `function_address` accept it like any function, which is how code outside a group calls into it; a member index outside the group rejects (`GRAPH-RECURSION-MEMBER`). `call.group_member` remains legal only inside group members (`GRAPH-GROUP-CALL-CONTEXT`). A `function` over a `graph_fragment` keeps its encoding and identity. A group call obeys the whole-heap-view borrowing contract of a direct call; any other memory-carrying operand or result of a group call (stack pointer, stack owner, bare memory frontier) rejects (`GROUP-CALL-MEMORY-VIEWS-ONLY`). Backends lower `call.group_member k` inside member function *m* as a direct call of member function *k* of the same group, so a target that supports `call.direct` supports recursion; a backend whose frame storage is not reentrant MUST reject recursive functions that use it rather than share it between activations (wasm32: `WASM-REENTRANT-FRAME`).

This rule resolves recursion without cyclic hash computation and does not add runtime semantics.

### 3.4 Block-parameter SSA

1. Every SSA value is immutable and defined once.
2. Node results are identified by producer and result index.
3. Block parameters are identified by block and parameter index.
4. Ordinary uses obey dominance; predecessor terminators supply successor block parameters.
5. Loops carry data, resource state, and effect frontiers through block parameters.
6. Every block has exactly one terminator.
7. Serialization or construction order never defines execution order.
8. XAX has no core mutable-variable or phi-node primitive.

A block is conceptually:

```text
Block {
  parameters { data* resource* effect* }
  nodes*
  terminator
}
```

Each successor edge MUST supply exactly one argument for every destination parameter with matching class and type.

### 3.5 Edge classes

| Edge | Meaning | Principal verifier obligation |
|---|---|---|
| data | ordinary SSA value | type, producer, dominance |
| control | successor and argument bundle | terminator and block-parameter compatibility |
| effect | effect frontier | domain/instance ordering correctness |
| resource | linear/affine semantic state | no illegal duplication, disappearance, or transition |
| target dependency | target/platform semantic reference | contract availability and exact configuration compatibility |

### 3.6 Operations and nodes

An operation definition is equivalent to:

```text
OperationDefinition {
  op_identity
  semantic_version
  family
  type_parameters
  data_inputs
  data_outputs
  effect_contract
  resource_contract
  control_contract
  attribute_schema
  proof_obligations
  target_contract
}
```

A node is equivalent to:

```text
Node {
  operation_ref
  type_arguments
  data_operands
  resource_operands
  effect_inputs
  attributes
  target_dependencies
  data_results
  resource_results
  effect_outputs
}
```

A node MUST NOT contain hidden operands, effects, allocations, ownership transfers, synchronization, syscalls, exception edges, target assumptions, or observable temporaries.

Operation families are `value`, `aggregate`, `control`, `memory`, `resource`, `atomic`, `target`, and `meta`.

### 3.7 Control

Core terminators are:

```text
br target(args...)
cbr bits<1>, true(args...), false(args...)
switch key, cases..., default
ret values...
trap payload...
unreachable
```

There is no fallthrough and no truthiness coercion. `switch` has no fallthrough and requires unique cases plus either a default or proof of exhaustiveness.

`trap` is explicit fatal control. It performs no implicit unwinding or cleanup. Its portable payload core is a 16-bit unsigned reason: the empty payload is reason 0 (`unspecified`) with no target detail; a non-empty payload begins with the canonical ULEB encoding of a reason in `0..65535`, followed by target/platform-specific bytes, with the zero encoding permitted only when such suffix bytes are present.

Prototype portable reason 1 denotes `explicit`; reason 2 denotes `integer-divide-by-zero` (ADR-084); reason 3 denotes `integer-overflow` (ADR-498); additional portable meanings require an explicit specification decision. Target-specific suffix bytes are semantic data but do not acquire portable meaning or implicit cleanup/unwind behavior. `unreachable` is a verifier assertion and MUST be proven unreachable unless a separately defined raw/target construct supplies different semantics.

A function MUST consume, by an operation of the block, every resource value that a block ending in `trap` holds; effect frontiers MAY end at a `trap`. A trap raised while the program holds resources, inside an operation or in a callee, runs no release. What the platform reclaims and whether code outside XAX can intercept a trap are platform facts, not XAX guarantees ([`docs/TRUST_BOUNDARY.md`](docs/TRUST_BOUNDARY.md#6-failure-traps-status-paths-unwinding-and-thread-local-storage)).

Core `call` has no hidden exceptional successor.

## 4. Types, values, constants, and layout

### 4.1 Core type families

The canonical core families are:

```text
bits<N>
float<F>
vec<N,T>
tuple<T...>
sum<T...>
ptr<space,T,permission,alignment>
resource<K,state>
fn<input...,output...>
effect<D>
opaque<K>
opaque-id<I>
```

Types are immutable and internable by canonical identity. `opaque-id<I>` is an
identity-qualified ABI/platform carrier type. It has no core runtime behavior,
does not manufacture provenance or ownership, and is valid only through explicit
ABI/platform contracts that define its representation and lifetime.

### 4.2 Exact scalar semantics

`bits<N>` is an exact N-bit value domain for arbitrary positive `N`. Stored bits have no global signedness. Signedness is an operation property where required.

Integer arithmetic MUST identify exact behavior, including overflow semantics. Representative families include wrapping, checked, saturating, signed, and unsigned interpretations where applicable. Pure bit operations likewise have width-exact semantics. `bit.xor`, `bit.and`, and `bit.or` return the N-bit exclusive-or, conjunction, and disjunction of two `bits<N>` values; `rotate.right k` rotates one `bits<N>` value right by the explicit amount `0 <= k < N` without changing width.

Operations 79 to 95 ([ADR-498](XAX_DECISIONS.md#adr-498--checked-and-saturating-integer-operations-signed-division-and-the-wrap-intent-profile-issue-349-release-0060-2026-12-23)) take two `bits<N>` operands and yield one `bits<N>` result, with no entity and no attributes. Let `u(x)` be a pattern's unsigned value, `s(x)` its two's-complement value and `z` the exact integer result on those values; the unsigned range is `[0, 2^N-1]` and the signed range `[-2^(N-1), 2^(N-1)-1]`.

| Operations (number) | Result | Traps |
|---|---|---|
| `add.checked.u` (79), `add.checked.s` (80), `sub.checked.u` (81), `sub.checked.s` (82), `mul.checked.u` (83), `mul.checked.s` (84) | `z mod 2^N` | reason 3 when `z` is outside the operation's range |
| `add.sat.u` (85), `add.sat.s` (86), `sub.sat.u` (87), `sub.sat.s` (88), `mul.sat.u` (89), `mul.sat.s` (90) | `z` clamped to the range | never |
| `sdiv` (91) | the quotient truncated toward zero | reason 2 for a zero divisor; reason 3 for `-2^(N-1) / -1` |
| `srem` (92) | `s(a) - s(b) * trunc(s(a)/s(b))`, which is 0 for `-2^(N-1) / -1` | reason 2 for a zero divisor |
| `add.wrap.intended` (93), `sub.wrap.intended` (94), `mul.wrap.intended` (95) | as the `*.wrap` operation | never |

A checked operation, `sdiv` and `srem` are pure nodes that may trap, with no effect token. A compiler MUST NOT remove one whose result is unused, execute one on a path that did not reach it, or move it above a branch that guards it, unless it proves the node cannot trap. Constant folding MAY replace a saturating or wrap-intended node, or a trapping node whose constant operands do not trap; a node whose constants would trap stays and traps at run time, and is not a verification error. A lowering MUST give the composition of existing kernel operations that ADR-498 states and SHOULD place the trap path out of line; a target with arithmetic flags SHOULD test them.

`udiv` and `urem` return the unsigned quotient and remainder of two `bits<N>` values; a zero divisor executes an explicit trap with portable reason 2 and never yields a value. `int.truncate` maps `bits<M>` to `bits<N>` for `N < M` by keeping the low N bits; `int.zero_extend` maps `bits<M>` to `bits<N>` for `N > M`; identity width changes are invalid nodes. Constant shifts and sign extension are not kernel operations: they are the exact compositions `mul.wrap 2^k`, `udiv 2^k`, and `(zext(x) xor 2^(M-1)) - 2^(M-1)`, which lowering MAY select as single instructions (ADR-084, OI-39).

There are no implicit integer promotions or implicit value conversions.

`float<F>` identifies an exact floating format/semantic contract sufficient to determine supported values, exceptional values, rounding behavior, and other required observable semantics. Ambient host floating-point state MUST NOT silently affect canonical semantics.

### 4.3 Aggregates and sums

`vec<N,T>`, `tuple<T...>`, and `sum<T...>` are semantic value types independent of target ABI layout. Sum variants and aggregate fields are exact semantic structure; physical placement is a separate target/context query unless an explicit-layout type is selected.

### 4.4 Pointer and function types

`ptr<space,T,permission,alignment>` identifies semantic address space, addressed element type, static permission, and guaranteed minimum alignment. Provenance, object identity, extent, lifetime, alias class, and initialization are memory facts rather than hidden pointer payload requirements. For precise object-backed storage, provenance/alias class is derived from the storage identity; a redundant serialized local alias ID is not required.

A pointer type does not imply nullability. Null exists only when its address-space contract explicitly defines it.

`fn<input...,output...>` identifies exact value-level input/output types. Calling convention, effects, capabilities, resource transfer, and unwind/control behavior are carried by an explicit **CallContract** where required:

```text
CallContract {
  input_types
  output_types
  effect_summary
  resource_contract
  capability_requirements
  control_summary
}
```

Every indirect callable MUST have a bounded CallContract before an indirect call is valid. The bare function type alone is insufficient for an effectful or capability-bearing indirect call.

**OI-09 representation decision.** A CallContract is a separately content-addressed semantic object and callable values reference that contract identity. The contract is implementation-independent: changing a function body or function CID without changing its bounded interface/effect/control contract does not change the CallContract CID. Exact sealed dispatch sets MAY be attached as additional optimization facts for devirtualization, but target membership is not the sole contract authority because implementation-CID churn would otherwise churn package-facing callable contracts. Repeating the full contract inside every callable value is not the semantic representation; a future serializer MAY compress a low-reuse reference by deterministic inlining only if reconstruction yields the identical referenced CallContract identity.

**Call-interface pointers (OI-69, ADR-443).** `function.address` of an XAX function yields either a foreign entry type
(`code-entry:...`) or `ptr<opaque_identity<I>>` with `I = "call-interface:" ‖ uleb(P) ‖ P input type CIDs ‖ R output
type CIDs`, and `I` MUST equal the function's interface. `call.indirect` through a call-interface pointer is valid only
when its CallContract's inputs and outputs equal that interface. The generic `ptr<opaque<function>>` denotes foreign
code only (a JNI function-table entry): `call.indirect` trusts its contract, so where such a pointer comes from is a
foreign trust boundary like `call.foreign`'s declaration. No operation turns an integer into a pointer, and
`pointer.cast` keeps the element, so a call-interface pointer cannot be retyped.

A `call.foreign`, and a `call.indirect` through the generic `ptr<opaque<function>>`, MUST NOT take or return a value
whose type reaches a call-interface pointer whose interface holds a proof type, meaning a type with no machine value: an
effect or a resource, which includes a heap view. `function.address` MUST NOT give a foreign entry type to a function
with a parameter or result type that reaches such a pointer. An exported function, one that a `TARGET` carrier or a
package's build entry names, MUST NOT have such a parameter or result type either (`XAX.FOREIGN.CALL`,
`FOREIGN-CALL-CODE-POINTER`, ADR-514).
A foreign callback is a foreign entry type, not a call-interface pointer. A type reaches such a pointer when it is one,
or when it is a pointer, tuple, array or sum with an element type that reaches one; the input and output types of an
interface are followed the same way, so a proof type behind a further call-interface pointer counts. An interface that
lists a type the store does not hold is refused too, because that type cannot be classified. A call-interface pointer
whose interface reaches no proof type and a foreign entry type, whose interface has no proof values, stay valid under that rule.
`function.address` also MUST NOT give a foreign entry type to a function with a parameter whose type reaches a code
pointer: a call-interface pointer of any interface, a `code-entry:` pointer or `ptr<opaque<function>>`. A type reaches
one through the elements of pointers, tuples, arrays and sums (the same code and rule, ADR-541).

Prototype schema v1 stores exact input/output type references plus return/trap bounds in kind 11. Effect-domain bounds and resource/capability-bearing value requirements are reconstructed from the exact typed interface in the current prototype. There is no unknown/unbounded effect form. General indirect-call operations remain a later implementation step and MUST reference a verified bounded contract when introduced.

### 4.5 Effect and capability separation

`effect<D>` denotes a semantic effect frontier for ordering in domain or refined domain instance `D`. It normally has no runtime representation.

Authority/capability values are not represented by `effect<D>` merely because both are compile-time-visible. Capabilities are explicit semantic authority objects/resources defined by their owning subsystem. This separation prevents effect ordering from being confused with permission to perform an operation.

A **capability value** is a value of `resource<K,state>` (§5.7) with `K` from `0x7000` to `0x700F`. The named kinds are
`0x7000` all, `0x7001` filesystem, `0x7002` network, `0x7003` process, `0x7004` memory-map, `0x7005` time, `0x7006`
random, `0x7007` device and `0x7008` io. The state is a set of rights bits. A capability has no runtime representation.

A store turns the rules below on with a module member that is an identity-only `TARGET` of identity
`xax-capabilities-v1`; an identity that begins `xax-capabilities` and is another is rejected. Without it a resource of
these kinds is an ordinary resource. While it is on, `verify`, `resolve` and `build` MUST require
([ADR-550](XAX_DECISIONS.md#adr-550--the-verifier-enforces-capability-values-issue-457-release-0062-2026-12-26)):

- `CAP-SOURCE`: a capability type is affine and partitionable and nothing else, has instance 0, a named kind and a
  state below 128. A node result of a capability type comes only from `call.direct`, `call.group_member`,
  `call.indirect`, `call.foreign`, `resource.transfer`, `resource.transition`, `resource.split` or `resource.join`.
  A function with a capability parameter is not the operand of `function.address`, and no `TARGET` module member names
  it, by reference or by its CID in the member's identity.
- `CAP-NARROW`: each state `t` that a capability type of state `s` lists as a transition has `t & s == t`.
- `CAP-RETURN`: each function and recursion-group member returns each capability type at least as many times as it takes
  it. A call contract and a `foreign-function-v1` declaration take and return each capability type equally often.

While it is on they MUST also require that nothing reaches the operating system or the hardware without the capability
for it:

- `CAP-IMPORT`: for each class that a `foreign-function-v1` declaration needs, it takes a capability of that class, or
  of kind `all`, with the rights below. The class of a Linux system call, a Linux startup read, an `xax-host-v1`
  operation and the three named `kernel32.dll` imports is the one of
  [ADR-535](XAX_DECISIONS.md#adr-535--a-profiles-import-grants-bound-what-build-accepts-issue-457-release-0062-2026-12-25).
  Every other declaration needs `all`, whatever effects it states: C, COM and other imports, and a system call whose
  number is not listed or is not a literal. An `xax-host-v1` `commit`, `reserve` or `free` needs `memory-map` besides
  the class of its library. A function with a target operation takes an `all` capability.
- `CAP-INDIRECT`: a function with `call.indirect` takes an `all` capability.
- `CAP-UNSAFE`: a function that takes `effect<unsafe>`, or has an operation that waives a proof obligation
  (`raw.load`), takes an `all` capability. Both are therefore visible in the signature.

| Class of the need | Rights a capability of the class states |
|---|---|
| `filesystem` | read 1, write 2, create 4. `openat` whose template has literal flags with no `O_ACCMODE` bit, `O_CREAT` or `O_TRUNC` needs 1; every other call 7. |
| `network` | connect 1, listen 2. `connect` needs 1; `accept`, `accept4`, `bind` and `listen` need 2; `socket` needs either; every other call 3. |
| every other class | 1 |
| `all` | 1; it covers every class. |

A store that holds a build request is also refused unless:

- `CAP-GRANT`: the profile of each request grants `import:<class>`, or `import:all`, for the class of every capability
  type in the store.
- `CAP-TARGET`: the request's target is Linux x86-64, Linux AArch64 or Windows x86-64 PE.

`verify` of a store without a build request cannot decide these two; it takes the capability parameters as supplied, and
nothing is built from such a store.

A refusal is `XAX.CAPABILITY` with the rule above, or `CAP-CARRIER`, and names the refused object; a store that holds
no function is declined instead, with no record, since it has no function at which to report. Limits: a capability is a
class with rights and is not tied to a directory, an address or a descriptor; a descriptor that the process inherits or
receives is usable with `io`; the right to write files includes `/proc/self/mem`; a trap ends the process without a
capability; declarations and foreign libraries stay trusted
([`docs/TRUST_BOUNDARY.md`](docs/TRUST_BOUNDARY.md)).

### 4.6 Constants, zero, poison, and undefined values

Constants are typed canonical objects.

XAX has no canonical poison or `undef`. Undefined optimizer-internal states MAY exist only as non-source implementation artifacts and MUST NOT escape into canonical program semantics.

There is no universal zero/default value for every type. A zero/default construction is valid only where the type contract defines it.

### 4.7 Semantic type versus physical layout

Ordinary semantic types MUST NOT embed target ABI layout assumptions. Layout is queried under an explicit layout context, normally including target/platform/ABI identities.

Where physical representation is itself part of program meaning, XAX uses an interned explicit-layout type:

```text
ExplicitLayoutType {
  logical_type
  storage_extent
  alignment
  members_or_slices
  representation_constraints
  byte_or_bit_order
  target_scope
}
```

Conversion between logical and explicit-layout forms is explicit.

### 4.8 Reinterpretation and proof facts

The compiler MUST distinguish type equality, semantic-domain equivalence, representation compatibility, and safe reinterpretability.

Safe reinterpretation requires proof of extent, alignment, destination-valid bit patterns, and preservation of pointer/resource/effect/function contracts. Raw reinterpretation may waive only explicitly named obligations.

Ranges, known bits, nonzero facts, alignment, active variants, and similar refinements are verifier/optimizer proof facts in v0.1, not general runtime-distinct refinement types.

### 4.9 Secret bits

`secret<bits<N>>` (type form 12, [ADR-531](XAX_DECISIONS.md#adr-531--the-native-verifier-checks-secret-bits-values-issue-351-release-0062-2026-12-25), [ADR-546](XAX_DECISIONS.md#adr-546--secret-memory-and-secret-results-rows-15-23-and-24-of-issue-358-issue-351-release-0062-2026-12-26)) is `bits<N>` marked as secret. Its body is the form and then `N` as the `bits<N>` body encodes it, and its only reference is that `bits<N>` type; it wraps
nothing else. It has the width of `bits<N>` and a distinct identity, so a secret value and a public one never stand for each other in an operand pair, a block argument, a call argument or a result. A type that references a secret type, directly or through other types (a pointer, tuple, sum or array), is secret too.

A **secret pointer** is a pointer whose element is a secret type: the storage that it points to holds secret values.

The program MUST obey these rules. An operation that the table does not name for a secret value or a secret pointer rejects it.

| Rule | Statement |
|---|---|
| `SECRET-FLOW` | `add.wrap`, `sub.wrap`, `bit.and`, `bit.or`, `bit.xor`, `rotate.right`, `int.truncate`, `int.zero_extend` and `int.compare` take secret values; every result is then secret (`secret<bits<1>>` for a comparison). Declassification is the one exception. |
| `SECRET-BRANCH` | A `cbr` condition is public. |
| `SECRET-RESULT` | A function returns a secret only as a secret value or a secret pointer, never inside a composite value. |
| `SECRET-SIGNATURE` | The parameter and result types of a build entry and of an export hold no secret type; the function that `lower` takes as its entry is one. |
| `SECRET-CALL` | `call.direct` takes and gives secret values and secret pointers where the callee's parameter or result has that exact type. `function.address` rejects a function whose parameter or result types hold a secret type. `call.indirect` and a recursion-group call take and give none. `call.foreign` gives none, and takes none except one secret pointer in the call that releases it: the declaration's deallocator contract names that operand and a heap view token, the declaration has no allocator contract, and the call returns no heap view. |
| `SECRET-MEMORY` | A secret pointer is an operand or a result of these operations only: `stack.alloc` and `heap.view` (result); `address.offset` and `pointer.cast` (operand and result, with the same element); `load.bits.le`, `store.bits.le` and their checked and growable forms (pointer operand); and the calls, block arguments and returns that the other rules admit. |
| `SECRET-OP` | No other operation takes a secret operand or gives a result of a type that holds a secret pointer or a secret composite; this includes multiplication, division, remainder, the operations 79 to 95 (§4.2: several trap or clamp on their operands), floating-point conversion and aggregate construction. |
| `SECRET-UNWRITTEN` | In a store that has a secret type, storage passed to foreign code is written first. A `stack.alloc` of public elements is written whole, from its first byte and without a gap, by `store.bits.le` operations of the block that allocates it, before its pointer, or one that `address.offset` or `pointer.cast` derived from it, is used in any way but as the address of a `load.bits.le` or a `store.bits.le` or the operand of another such offset or cast; a checked or growable access is such a use and does not count as writing. A `call.foreign` declaration that allocates declares zeroed storage. Both hold in every function, whether or not the storage ever leaves it. |

The element of a secret pointer is `secret<bits<N>>`, so no storage holds a composite, or a pointer, that holds a secret type. A load through a secret pointer gives exactly the element, and a store through it takes exactly the element; a checked or growable access
over a `secret<bits<8>>` element MAY give or take `secret<bits<8*size>>` (§5.4 byte views). An access through a public pointer takes no secret value; a checked or growable load over a public byte view MAY give `secret<bits<8*size>>`, which conceals the bytes. Offsets and limits are public.

A `heap.view` with a secret element takes a pointer that a `call.foreign` of the same function gave and that has no other use. In a store that has a secret type, `raw.load` MUST NOT waive initialization, in any function.

`int.zero_extend` between `bits<N>` and `secret<bits<N>>` of the same width is valid: public to secret conceals a value, secret to public declassifies it. Declassification is the only way from a secret value to a public one. A widening `int.zero_extend` or an `int.truncate` of a
public value to a secret type is valid under the ordinary width rules and conceals too.

**Listing and forbidding declassification.** A store that holds a `TARGET` object with no reference and the identity
`xax-no-declassify-v1` is under the no-declassification profile. The [closure record](compiler/bootstrap/closure-tool/README.md)
of a build lists every node that declassifies and every foreign declaration that takes a secret pointer, with or without
the profile ([ADR-546](XAX_DECISIONS.md#adr-546--secret-memory-and-secret-results-rows-15-23-and-24-of-issue-358-issue-351-release-0062-2026-12-26)).

| Rule | Statement |
|---|---|
| `SECRET-DECLASS` | Under the profile, `int.zero_extend` MUST NOT take `secret<bits<N>>` to `bits<N>`, in any function. A releasing foreign call stays admitted. |
| `SECRET-CARRIER` | A `TARGET` object whose identity begins with `xax-no-declassify` is exactly `xax-no-declassify-v1` with no reference; any other one rejects a store that holds a graph. |

These are source rules. They make no statement about the instructions a backend emits, their timing or the data a processor keeps: no constant-time property is claimed. Nothing erases ended secret storage, registers or spill slots.

## 5. Memory, pointers, ownership, and resources

### 5.1 Storage objects

Storage creation is always semantically visible. A storage object has an identity and enough canonical semantics to determine class, address space, extent/layout requirements, lifetime policy, placement, ownership, and required effects.

Supported conceptual storage classes include `static`, `stack`, `region`, `arena`, `target-memory`, and `raw`. A heap is not fundamental; heap allocation is an explicit allocator operation supplied by a program/environment package.

Dynamic lifetime end is explicit. Scope exit does not imply destruction or release.

### 5.2 Pointer facts and addressing

Ordinary pointer-derived access is governed by proof of:

- live provenance;
- sufficient extent/bounds;
- required alignment;
- access permission;
- compatible access size/layout;
- legal alias relation;
- required initialization state.

Address construction uses semantic operations such as field/index/offset/narrow. A derived pointer cannot gain authority outside the source object's proven extent.

If an obligation cannot be proven, the graph MUST use an explicit checked operation, establish stronger evidence, or use an explicit raw waiver. Hidden bounds checks are forbidden.

### 5.3 Load, store, copy, and move

Ordinary `load` and `store` are non-atomic and non-volatile unless their operation contract says otherwise.

A memory operation on a bits or floating element reads or writes 1, 2, 4 or 8 bytes. An element of `bits<N>` is
accessed only for N = 8, 16, 32 or 64; an access of any other element width is rejected
(`MEMORY-BYTE-ADDRESSABLE-VALUE`, ADR-548).

Copy operations distinguish overlap semantics. Ordinary copying cannot duplicate linear ownership. `move` transfers initialized contents and contained linear resources and renders the source unavailable for ordinary read until reinitialized.

### 5.4 Aliasing

Aliasing is provenance/relation based, not type-name based.

- distinct simultaneously live storage object identities do not alias unless an explicit raw/target mapping says otherwise;
- views of one object may alias only where extents overlap;
- numeric address reuse does not merge provenance;
- casts do not silently strengthen no-alias guarantees.

Alias facts may include exclusive, shared-read, may-alias class, or unknown/conservative relations.

### 5.5 Volatile, MMIO, and DMA

Volatile access is observable but is not atomic and does not create synchronization.

MMIO/device memory is governed by target-defined address-space/device contracts describing legal access widths, alignment, side effects, speculation restrictions, ordering hooks, and other relevant behavior.

DMA buffers, mappings, ownership transitions, cache maintenance, and synchronization are explicit resources/operations when required by the target/platform contract. DMA buffer resource kinds that use the shared cross-target vocabulary distinguish `host-unmapped`, `host-mapped`, `host-dirty`, `device-owned`, `device-pending`, and `host-stale`. `device-pending` means device work has not yet passed the required explicit synchronization point; `host-dirty` and `host-stale` mean required non-coherent cache maintenance has not yet occurred.

A coherent package may omit the dirty/stale states and maintenance operations when its target contract proves they are unnecessary, but it may not silently omit ownership, mapping, or synchronization transitions that remain semantically required. These states use the existing compact `resource<K,state>` encoding; no DMA-specific core object kind is required.

### 5.6 Raw operations

Unsafety is operation-local. A raw operation MUST enumerate waived obligations, such as provenance, bounds, alignment, permission, aliasing, initialization, or lifetime.

A waiver never removes unrelated typing, SSA, effect, resource, capability, or control obligations. Missing proof never silently becomes unchecked behavior.

`pointer_address` (ADR-081) converts a pointer to `bits<N>`, N equal to the selected target's pointer width. It carries a mandatory provenance-exposure waiver attribute, requires live storage when the pointer has a local fact, and produces an integer with no provenance. Only `pointer_rebase` converts such an integer back into a dereferenceable pointer, and only inside a live view that already carries the provenance.
`pointer_address` MUST NOT take a pointer whose type reaches a call-interface pointer, whatever its interface, or a
lend-entry pointer (`XAX.MEMORY.ADDRESS_EXPOSE`, `MEMORY-ADDRESS-CODE-POINTER`, ADR-560): the pointer itself, or memory
that holds one. A type reaches one through the elements of pointers, tuples, arrays and sums. The type of either states
what the function takes; an integer states nothing. The address of any other foreign entry (`code-entry:...`) is made
for foreign code and stays an operand, as does `ptr<opaque<function>>` and memory that holds either.

`pointer_rebase` (operation 73, ADR-092) takes a view pointer with a local storage fact, a `bits<32|64>` address (the backend requires the target pointer width), and an extent attribute E. The result type MUST be in the view's address space, with the same element, no added permission, and alignment A no greater than the view's. The result carries the view's storage, lifetime, and alias class, and extent E (1 <= E <= view extent).

At run time, let d be the address minus the view address, modulo 2^N. If d > view extent - E or d is not a multiple of A, the program traps; no value is produced. The verifier models the unknown position as a *window* (view extent - E, accumulated across nested rebases). A load through a windowed pointer proves initialization only when the whole window plus the access is initialized. A store through it records no new initialized interval.

Atomics, heap-call contracts, and view-base requirements reject windowed pointers. The reference executor rejects the operation, because addresses are target facts. Lowering on x86-64 Linux is `sub`, `ror log2(A)`, `cmp`, then a cold trap branch; on wasm32 it is `i32.sub`, `i32.rotr`, `i32.gt_u`, then `unreachable`. A target whose storage could start at address 0 MUST reserve it, because programs may use 0 as a null link (wasm32 reserves bytes 0–15; ADR-093).

Foreign code that dereferences an exposed address MUST receive that storage's memory effect so lifetime ordering stays explicit.

Pointer-typed memory elements (ADR-082) hold one target pointer word (access size 4 or 8; the backend requires its pointer width). Only provenance-free pointers — function addresses and foreign/external pointers without a local storage fact — may be stored; a reloaded pointer carries no facts. Storing a pointer with local storage provenance is rejected (`MEMORY-POINTER-STORE-LOCAL-PROVENANCE`) until container/referent lifetime coupling exists (OI-37). Pointer-linked data over XAX-owned storage uses arena + index representations.

No storage has an opaque element type. A pointer with a local storage fact, as an operand or a result of any operation,
MUST NOT have an opaque element (a function, identity or other opaque type), so `stack.alloc` and `heap.view` of such an
element are rejected (`MEMORY-ELEMENT-OPAQUE`, ADR-556). A slot of pointers to opaque types stays legal. A raw load
whose result is a pointer or a link MUST NOT waive initialization (`MEMORY-RAW-WAIVER`); it may waive alignment.

`growable.load.bits.le` (operation 77) and `growable.store.bits.le` (78) (ADR-369) are the checked forms with a `bits<64>` limit operand after the offset (`(pointer, offset, limit, memory)` and `(pointer, offset, limit, value, memory)`): the runtime condition is `offset + size <= limit` and `offset + size <=` the pointer's extent, else trap; every other checked-access rule holds unchanged. A growable view is an ordinary heap view reserved at its largest extent and used through a limit the program grows with ordinary arithmetic and capacity checks, committing the memory it grows into (lazily committing hosts need nothing), so no host needs a fault handler. Targets without support reject the operations.

`link` (type form 11, ADR-097) is an 8-byte scalar whose only constant is null. A view whose element is a tuple of whole-byte bits, float, or link fields is a record array: its extent is a whole number of records, `address_offset` moves by whole records or lands exactly on a field (and then has the field's extent), and checked dynamic-offset accesses cannot reach it. `link_make` (operation 74) turns a record-start pointer into a link.

`link_follow` (75) takes the storage's whole record view and a link, and yields a one-record pointer after a null test. Each storage's link fields point into one fixed target: itself, or the record view named by an optional fourth `heap_view` operand. A store into a link field accepts only null or a link into that target. Foreign calls may not receive a link-bearing storage's memory effect except to deallocate it.

Atomics may not write link fields. A target must outlive the storages that target it. Links compare only with `eq`/`ne`. `link_target` (76, ADR-101) in an entry block declares that one borrowed view parameter's links point into another borrowed view parameter. Each direct call site must pass a matching pair. Without it, borrowed views link into themselves. Under these rules every loaded link is null or a record start of a known live storage, so following it needs no range check.

A heap view crosses a call with its own element type ([ADR-558](XAX_DECISIONS.md#adr-558--verifier-hardening-a-heap-view-crosses-a-call-with-its-own-element-type-release-0062-2026-12-26)). The pointer that carries a view into `call.direct` or `call.group_member` MUST point to the view's first byte, MUST have the element type of the view's storage and MUST have the view's whole extent (`HEAP-VIEW-CALL-BASE`). The pointer that a function returns with a view MUST do the same (`HEAP-VIEW-RETURN-WHOLE`).

### 5.7 Resources

A canonical resource has type `resource<K,state>`.

Resource acquisition, transfer, state transition, split/join where supported, release, and permitted affine discard are explicit graph operations.

A linear resource MUST reach exactly one allowed terminal transfer/release on every terminating path unless transferred out. An affine resource may be discarded only by an explicit kind-approved operation. No implicit RAII destructor exists.

A resource type may be **contract-owned** ([ADR-503](XAX_DECISIONS.md#adr-503--a-target-or-platform-contract-can-own-a-resource-type-release-0060-2026-12-23)). Such a type is linear and has no other flag. The generic resource operations MUST NOT make a value of it, move a value of it to another state or type, or release, discard, split or join one; a transfer at the same type is allowed. Only a target operation whose contract names the contract-owned kind and state, or a call whose declared interface returns the type, yields a value of it. Through a target operation the value keeps its instance, and its exact type while the state is unchanged.

A function that a build request names as its entry MUST NOT take or return a linear resource (a resource type without
the affine flag) other than a heap view (resource kind 257, state 1 or 2, with only the releasable flag, no transitions
and an extent), and MUST return each heap view type as many times as it takes it. A function that a `TARGET` export
carrier names (`android-export-v1`, `windows-pe-export-v1`) MUST NOT return more values of a linear resource type than it
takes parameters of that type; its foreign caller supplies the parameters. Both refusals are `XAX.RESOURCE.CONTRACT`,
`RESOURCE-ENTRY-SIGNATURE` (ADR-541). These rules do not limit effect values, affine resources, other functions, or a
package's build entry that no build request in the store names.

## 6. Effects, calls, and errors

### 6.1 Effect partial order

Effects form an explicit partial order. A pure operation has no effect frontier. An effectful operation consumes and produces frontiers for every domain instance it orders.

Standard domains include `memory`, `io`, `syscall`, `device`, `filesystem`, `network`, `time`, `random`, `privileged`, `unsafe`, and `atomic` where concurrency semantics require it.

Domains are not automatically hierarchical. Domain refinement is allowed only with proof of independence. Unrelated domains MAY progress independently. For memory, filesystem, network, and device effects, the canonical granularity rule is the narrowest verifier-proven semantic domain instance; when independence is not proven, operations MUST share a conservative instance rather than inventing a finer partition. XAX does not impose a deeper universal object/file/socket/device partition taxonomy.

Persistent encoding MAY compress or reconstruct effect edges only when reconstruction is deterministic and produces exactly the same semantic dependency relation. OI-08 evidence prefers domain-grouped semantic topological runs with explicit operation handles and explicit predecessor deltas at roots/forks/joins over repeated full frontiers. Any such run order is itself semantic effect-order data; ordinary node, record, CID, file, construction, or traversal order MUST NOT be used to infer an effect dependency. Canonical store v1 is unchanged by that benchmark-only selection.

### 6.2 Effect summaries

Every callable with observable behavior MUST expose a verified upper-bound effect/control contract. A conceptual summary includes observed/modified domains, return behavior, trap behavior, and any explicit foreign-exception contract.

Stored and derived summaries MUST agree. Recursive summary inference MUST reach a deterministic conservative fixed point.

A direct call consumes and produces the frontiers required by the callee contract and has no hidden cleanup or exception edge.

A direct call that transfers a linear resource MUST consume exactly one live incoming resource value and every associated ordered effect frontier, then produce exactly the declared successor resource/effect values. The caller MUST NOT reuse pre-call values, and the callee MUST explicitly return, release, or otherwise legally terminate every incoming linear resource on every return path. An initial bootstrap subset MAY support only the exact single-block pass-through contract `(resource<stack-storage,live>, effect<memory>) -> (resource<stack-storage,live>, effect<memory>)`; that restriction is an implementation limit, not a second calling language or implicit ABI.

### 6.3 Recoverable errors and foreign exceptions

Recoverable errors are ordinary values, normally sums such as `sum<ok:T,err:E>`, and are handled by ordinary control flow.

Foreign unwinding is not core exception semantics. A foreign ABI that may unwind requires an explicit interoperability operation/adapter with visible exceptional control. Such an adapter converts, contains, traps, or explicitly rethrows under the same foreign ABI contract.

A foreign declaration under an ABI without such an adapter is a claim that no unwinding crosses the boundary. A declaration that names an ABI the compiler does not support, an unwinding one included, MUST be rejected. The verifier does not check the foreign function against that claim.

## 7. Concurrency, atomics, interrupts, and real-time profiles

### 7.1 Atomic operations and orders

Portable atomic families are:

```text
atomic.load
atomic.store
atomic.rmw
atomic.cmpxchg
atomic.fence
```

Portable orders are `relaxed`, `acquire`, `release`, `acq_rel`, and `seq_cst`; `consume` is not a portable order.

Valid order constraints include:

- load: relaxed/acquire/seq_cst;
- store: relaxed/release/seq_cst;
- RMW: all five;
- compare-exchange failure: relaxed/acquire/seq_cst, never release-like, never stronger than the success read-side guarantee;
- fence: acquire/release/acq_rel/seq_cst; relaxed fence is invalid.

Atomic arithmetic retains the exact arithmetic contract of the selected update operation.

### 7.2 Target atomic capability

Atomic legality is target-dependent and must query exact address space, width, alignment, family, order, and scope. Target support may be `native`, `bounded_sequence`, `runtime_assist`, or `unsupported`, with progress/retry/alignment properties.

A compiler MUST NOT silently insert a lock, scheduler call, allocator use, syscall, or helper runtime. Runtime assistance is legal only when declared by the target/platform and explicitly permitted by the selected build/profile policy.

### 7.3 Data races and synchronization libraries

Non-atomic conflicting shared accesses must be ordered so no data race exists. If proof is unavailable, use atomics, explicit synchronization, stronger ownership/separation evidence, or an explicit raw/target operation with defined concurrent semantics.

Data races do not grant arbitrary compiler freedom.

Threads, tasks, actors, fibers, coroutines, futures, event loops, mutexes, channels, and similar mechanisms are optional semantic libraries unless a target requires a primitive. Their blocking, progress, scheduler, ownership, and synchronization behavior MUST remain explicit.

**Spawn and join with a moved view** ([ADR-545](XAX_DECISIONS.md#adr-545--threads-an-agent-with-the-states-free-and-holding-one-agent-for-a-thread-and-a-windows-form-issues-350-and-456-release-0062-2026-12-26)). A *thread entry type* is `ptr<opaque_identity<"code-entry:thread-v1:" + P + V>>`, where `P` and `V` are the 32-byte identities of a view pointer type and a heap-view token type. A *thread resource* is a resource of kind `0x104`. The verifier MUST apply these rules:

- `function.address` at a thread entry type names a function `(P, V, memory) -> (P, V, memory)`, where `V` is an initialized heap view and `P` a heap pointer (`THREAD-ENTRY-INTERFACE`). The element of `P` is a type of plain bits (`THREAD-SEND`); an entry over secret memory is rejected as every address of a function with a secret type is (`SECRET-CALL`, §4.9).
- A value of a thread entry type is an operand or result only of `function.address`, `call.direct`, `call.group_member` and `call.foreign` (`THREAD-ENTRY-USE`). So it is not stored, cast, put into an aggregate or passed to `call.indirect`.
- A `call.foreign` with a thread entry operand is a **spawn**. It has one such operand, one thread result and no thread operand. Its declaration has no allocator contract, and the call passes an operand of type `P`, an operand of type `V` and the memory effect of that storage with the whole view initialized. A spawn whose declaration has a deallocator contract over those two operands is a **moved spawn**; one whose declaration has none is a **read spawn**. Every operand that is a pointer to a non-opaque element is the view's base pointer, as for a lend entry (§21.9a), and every operand but the entry is a bit vector, a float, a pointer to a non-opaque element, an effect or a resource, so no pointer or link is inside an aggregate and the call takes no other code address (`THREAD-SPAWN-CONTRACT`). The release of a moved spawn ends the spawner's access to the storage. In a read spawn no pointer operand to a non-opaque element has write permission, so `P` is a read pointer and the declaration is given no way to write the view; exactly one operand has type `V`, and the results hold exactly one `V` and the view's memory effect again (at the position that it has among the memory operands).
- A spawn whose first result has 32 bits returns a status, and the next node is `sub.checked.u` of the constant 0 and that result (`THREAD-SPAWN-TRAPS`).
- A `call.foreign` with a thread operand is a **join**. The operand is the thread result of a spawn earlier in the same block, and operand 0 is its handle: the spawn's first result when that has not 32 bits, and otherwise a load, with the memory effect that the spawn returned, of the pointer whose `pointer.address` was the spawn's first operand. No node from the spawn to the join takes operand 0 as an operand, and none takes the memory effect that the load of operand 0 returned, so the slot is not read a second time. No operand is a memory effect. After a moved spawn the results hold exactly one `V`, one memory effect and no other resource, and the view and its memory effect are then the spawner's again, for the same storage; after a read spawn they hold no memory effect and no resource (`THREAD-JOIN-RETURNS`).
- The node after a join is `sub.checked.u` of the constant 0 and the join's first result (`THREAD-JOIN-TRAPS`), so no later node runs unless that status is zero.
- From a read spawn to its join, the view token and the memory effect that it returned are operands only of `load.bits.le`, `checked.load.bits.le` and further read spawns of that view, whose results take their place; the block has no other `call.direct`, `call.group_member`, `call.indirect`, `call.foreign` or target operation in between than spawns and joins; a join in between takes bit vectors and resources only; and the block holds the join (`THREAD-SHARE-USE`). So while a read thread may run, nothing writes or releases the view. Each read spawn is one share of the view, its thread resource stands for it, and the view is writable again after the last of those joins.
- A function releases a heap view that it received through a pointer without write permission, or passes it to a `call.foreign`, `call.direct`, `call.group_member` or `call.indirect` that does not give it back, only when it has a `return` and no `return` of it gives a view of that view's type (`THREAD-SHARE-RELEASE`). This holds in every function, whether or not the store has a thread. A function that does so consumes the view: its results hold no view of that type, so every caller loses it. A function whose results hold the type borrows the view, and neither it nor a function that never returns can give it up, directly or through a call. A thread function returns the view that it was given, so neither it nor what it calls can release what others read, and no operation adds permission to a pointer, so it cannot write the view. A view received through a writable pointer, and a view that the function made itself, are not restricted.

The thread function is verified like any function of its type, so it returns the view that it was given and no other (`HEAP-VIEW-RETURN-ORDER`): the join gives back that storage. Trusted, as for every foreign declaration: that the spawn declaration starts the entry at most once, with exactly the released view, and writes the handle; that the join declaration returns zero only after that thread has returned; that no foreign code closes the handle, or another handle with the same value, before the join; and every integer operand, including an exposed address. Only x86-64 Linux (through a System V adapter) and x86-64 Windows (the function's own entry) have a thread entry; a build for another target MUST make no artifact, and an AArch64 executable build MUST reject a thread entry by name (`AARCH64-FOREIGN-ENTRY-TARGET`). A store that declares a bounded stack ([`docs/11_ABI_PLATFORM.md` §17.8](docs/11_ABI_PLATFORM.md#178-bounded-stack-adr-499)) rejects every `function.address`, so it has no thread. These rules give no atomic sharing, no share that outlives its block, no deadlock or progress guarantee and no claim about threads that foreign code starts otherwise.

### 7.4 Interrupts and target traps

Interrupt/fault/target-trap handlers are ordinary functions referenced by target/platform entry contracts stating ABI, privilege, priority, nesting, reentrancy, allowed effects, stack/storage contract, saved state, and resume/termination behavior.

Asynchronous entry does not imply a scheduler, heap, libc, exception runtime, or thread runtime.

### 7.5 SIMD/GPU boundary

`vec<N,T>` is a value type and does not create execution agents. GPU/accelerator execution topology, scopes, barriers, memory spaces, launches, and host-device synchronization belong to target/platform semantics and explicit libraries.

### 7.6 Real-time profiles

A real-time profile is a rejection policy applied after specialization and again after lowering. It may forbid blocking, unbounded retry, allocation, dynamic initialization, runtime assistance, scheduler/kernel interaction, unknown external calls, unbounded stack/recursion/interrupt masking, or unknown progress.

Unknown is not safe under a strict profile.

Timing information is classified as semantic proof, target/platform guarantee, or cost estimate. Only the first two, plus explicit bounded environment assumptions, may support hard guarantees. Cost estimates MUST NOT be relabeled as guarantees.

A build request MAY select the strict profile `restricted-v1` (ADR-470) with a build profile whose verification level is
2 or 3 ([ADR-540](XAX_DECISIONS.md#adr-540--restricted-v1-in-the-production-compiler-issue-353-oi-71-release-0062-2026-12-25)); a
request whose level is above 3 rejects with `RESTRICTED-PROFILE`. The profile applies to the program's reachable closure
after specialization, and each predicate rejects with its own rule:

1. `RESTRICTED-RECURSION`: no `recursion_group`, group member function or `call.group_member` is reachable.
2. `RESTRICTED-LOOP-BOUND`: every cycle of every reachable graph has an iteration bound the verifier establishes. A
   cycle is bounded when a loop-carried integer changes by the same nonzero constant on every iteration and either the
   cycle exits once it passes a constant limit, or the integer is the offset of a checked access to a fixed-extent view
   on every iteration. Further bound forms are added only by a later ADR; any other cycle rejects.
3. `RESTRICTED-ALLOCATION`: an allocator operation (a call of a declaration with an allocator contract, or the growth
   of a growable view) occurs only in the entry function and on no cycle. Releases are not restricted. A verifier that
   cannot tell the growth of a growable view from its use counts every growable access; an operation whose lowering
   allocates, such as an `xax-host-v1` argument member, counts too.
4. `RESTRICTED-UNUSED-RESULT`: every result of `call.direct`, `call.foreign` or `call.indirect` whose type is `bits<N>`
   or a float type has a use.
5. `RESTRICTED-INDIRECT`: no `call.indirect` is reachable, and `function.address` occurs only with a code-entry result
   type that a target or platform entry contract requires.

The profile inserts no runtime mechanism and changes no meaning: a program it accepts runs as it does without the
profile. A backend that would introduce recursion, an unbounded cycle or an allocation into a program built under the
profile MUST reject instead. The production compiler checks the profile from release 0062 and rejects it with
`RESTRICTED-PROFILE` for a target outside x86-64, AArch64, RISC-V, wasm32 and SPIR-V; the reference verifier does not
check it ([OI-71](XAX_OPEN_ISSUES.md#oi-71--the-restricted-profile-restricted-v1)).

A program MAY declare the strict profile `wrap-intent-v1` by a module member: a `TARGET` object without references whose
identity is `xax-wrap-intent-v1` ([ADR-529](XAX_DECISIONS.md#adr-529--the-wrap-intent-profile-is-declared-by-the-program-and-the-adr-498-lowerings-have-a-conformance-test-issue-349-release-0062-2026-12-25)). The declaration is part of the program's
root, so a build request cannot drop it. In a program that declares it, a node whose operation is `add.wrap`, `sub.wrap`
or `mul.wrap`, in any function of the store, rejects with `OVERFLOW-WRAP-UNMARKED`; a program marks a wanted wrap with
`add.wrap.intended`, `sub.wrap.intended` or `mul.wrap.intended` (§4.2). An identity that starts with `xax-wrap-intent`
and is not exactly that carrier rejects with `OVERFLOW-WRAP-CARRIER`. No proof that a plain wrap cannot wrap is
accepted. The profile changes no meaning and no code, and is independent of `restricted-v1`.

A program MAY declare the strict profile `bounded-stack-v1` by a module member: an identity-only `TARGET` object whose
identity is `xax-bounded-stack-v1` ([ADR-499](XAX_DECISIONS.md#adr-499--bounded-stack-a-program-can-declare-that-its-call-graph-is-finite-and-closed-issue-352-release-0060-2026-12-23),
[ADR-547](XAX_DECISIONS.md#adr-547--bounded-stack-a-foreign-declaration-states-its-stack-need-issue-352-release-0062-2026-12-26)). In a program that declares it, `call.group_member`, `call.indirect` and `function.address` reject
(`STACK-BOUND-RECURSION`, `STACK-BOUND-INDIRECT-CALL`, `STACK-BOUND-CALLBACK`), and so does a `foreign-function-v1`
declaration that states no stack need and that the compiler does not expand in place (`STACK-BOUND-FOREIGN`). A stated
need is trusted. The profile alone states no byte limit.

A program MAY declare the strict profile `budget-v1` by a module member: a `TARGET` object without references whose
identity is `xax-budget-v1` ([ADR-547 amendment 1](XAX_DECISIONS.md#adr-547-amendment-1--the-budget-profile-issue-358-rows-10-and-34-release-0062-2026-12-31)). The host gives the limits for steps, heap
bytes and output bytes at entry, to the library `xax.budget`. While a store declares the profile, every graph of it that
is not a graph of that library, pinned by identity:

- has no `call.group_member`, `call.foreign`, `call.indirect`, `function.address` or target operation, and no operation
  numbered above 95 (`BUDGET-OPERATION`);
- uses a value of the budget pointer type, `ptr<bits<64>, read-write, align 4096, space 2>`, only as an operand or result
  of `call.direct` (`BUDGET-STATE`);
- passes, on every cycle, a block with a direct call of the library's `step`, also where a termination proof exists
  (`BUDGET-CYCLE`);
- calls `step` in its entry block if it calls a function that is not of the library (`BUDGET-CALL`).

A graph has at most 4096 blocks and the store at most 65536 objects (`BUDGET-CAPACITY`), and a build request names
x86-64 Linux (`BUDGET-TARGET`). Another identity that starts with `xax-budget`, or the carrier with references, rejects
(`BUDGET-CARRIER`). Exceeding the steps, the heap bytes or the output bytes ends the program with status 120, 121 or 122;
123 means that the library could not start or could not keep its account. The program itself cannot give these statuses.

## 8. Compile-time execution, specialization, and metaprogramming

### 8.1 One semantic language

XAX metaprogramming is XAX executing XAX. There is no macro language, template language, or preprocessor.

Compile-time and runtime are semantic stages. Stage crossing is explicit; a compile-time value becomes runtime program semantics only through explicit materialization/construction.

Types, constants, canonical semantic references, and explicitly provided capability values may be compile-time values.

### 8.2 Isolation and authority

Compile-time execution has no ambient filesystem, network, clock, randomness, process state, host API, or device authority. Such inputs/effects require explicit capabilities and, in reproducible mode, explicit declared inputs.

Target packages are inspected/executed as XAX semantic data/computation; compiling for a device never grants compiler-host device access.

### 8.3 Generic programming

Generic programming is ordinary XAX computation plus specialization. No distinct generics type system is required.

Specialization may erase abstraction, clone or reuse semantic objects, and choose target-specific alternatives under explicit facts. Monomorphization is a policy, not a language mandate.

### 8.4 Semantic introspection and construction

Compile-time XAX may inspect canonical types, constants, operation contracts, graph structure, capabilities, target contracts, pointer facts, and identities according to granted introspection authority.

It may construct candidate constants, types, operations, blocks, functions, graph/module fragments, and authorized target objects directly as semantic structures. It MUST NOT generate text and reparse it as a required semantic path.

Generated candidate semantics MUST pass the same verifier as non-generated semantics before commit.

### 8.5 Determinism, boundedness, caching

Successful compile-time evaluation under the same complete semantic inputs and policy MUST produce the same semantic result.

Every evaluation has finite budgets for evaluation work, recursion depth, memory, semantic-object creation, and generated graph growth. Exhaustion is a deterministic failed attempt and cannot yield a partial accepted result.

Memoization is permitted only when the complete meaning-affecting dependency closure matches. Immutable verified results SHOULD be internable by canonical identity.

## 9. Canonical serialization, identity, and versioning

### 9.1 Store invariants

A canonical `.xax` store is deterministic, content-addressed, corruption-detecting, and locally readable. Immutable CID-addressed objects are never changed in place. A changed hashed semantic fact changes its object CID and propagates through semantic ancestors; unchanged objects retain their CIDs.

Non-semantic metadata never changes semantic CIDs or root identity.

### 9.2 Container v1

A v0.1 canonical store has ordered regions:

1. container header;
2. semantic object records;
3. optional non-semantic records;
4. canonical index and integrity trailer.

Header fields, in canonical order:

```text
magic                    = 58 41 58 00   # XAX\0
container_major          = minimal ULEB128, value 1
container_minor          = minimal ULEB128
hash_suite               = minimal ULEB128 enum
root_cid                 = digest for selected suite
semantic_object_count    = minimal ULEB128
nonsemantic_record_count = minimal ULEB128
feature_flags            = minimal ULEB128 bitset
```

For v0.1, **hash suite 1 is BLAKE3-256 and CIDs are 32 bytes**. Readers MUST reject unsupported major versions, mandatory feature bits, or hash suites. Future hash migration is versioned; a reader MUST never substitute a different hash algorithm under suite ID 1.

### 9.3 Primitive encoding

- unsigned integers: minimal ULEB128;
- signed schema integers: ZigZag then minimal ULEB128;
- booleans: `00` false, `01` true;
- lengths/counts: minimal ULEB128;
- byte strings: length plus raw bytes;
- lists: count then canonical elements;
- unordered semantic sets: schema-defined canonical order.

Overlong, ambiguous, unknown-forbidden, out-of-bounds, or otherwise noncanonical encodings MUST be rejected rather than normalized as canonical input.

### 9.4 Semantic object envelope and CID

Each semantic record is:

```text
record_length
cid
kind_id
schema_version
reference_table
body_length
semantic_body
```

CID input is:

```text
"XAX-SEM-1" || kind_id || schema_version || reference_table || body_length || semantic_body
```

The stored CID, outer length, file offset, container version, index, non-semantic metadata, and integrity trailer are excluded. Decoders MUST recompute and verify every CID.

### 9.5 Core object kinds

| ID | Kind |
|---:|---|
| 1 | program_root |
| 2 | module |
| 3 | function |
| 4 | type |
| 5 | constant |
| 6 | target |
| 7 | graph_fragment |
| 8 | recursion_group |
| 9 | package |
| 10 | build |
| 11 | call_contract |

Kind 8 resolves the recursive-function carrier required by the semantic graph model. Kinds 9 and 10 are the package/build semantic carriers. Kind 11 is the reusable bounded CallContract selected by OI-09. Other kinds require a versioned registry/schema.

### 9.6 References and interning

Each object has one canonical direct-reference table: collect referenced external CIDs, deduplicate, sort by unsigned lexicographic bytes, assign dense indices, and encode the sorted list. Body references use minimal ULEB128 indices.

Local entities inside one semantic body use schema-defined canonical definition order.

Duplicate semantic records for one CID are forbidden.

### 9.7 CID, lineage, Merkle DAG, and mutation

CID is authoritative immutable content identity. Optional 128-bit lineage/workspace LIDs may map a logical editable entity across revisions but are non-semantic and excluded from semantic hashes.

The semantic root heads a Merkle DAG. Mutation is copy-on-write: replace the lowest changed semantic object, canonicalize/hash it, rebuild only ancestors whose child CID changed, and retain every unchanged object.

Graph-fragment boundaries are identity-relevant objectization choices but not observable runtime behavior. For v0.1, canonical byte equality across implementations is required only for the same object graph/schema/objectization. A future canonical-normalization policy may further constrain fragmentation after evidence is available.

### 9.8 Non-semantic metadata, record order, index, and integrity

Debug names, source-origin descriptions, comments, UI layout, profiling observations, timestamps, local handles, and diagnostic caches are non-semantic unless another specification explicitly promotes them. They are stored outside semantic envelopes and may refer to CIDs/LIDs. Changing or removing them MUST NOT change semantic CIDs or the semantic root.

Semantic records in a canonical store are sorted by CID in ascending unsigned lexicographic byte order. Non-semantic records follow them and use their tooling-schema ordering. Record order is independent of graph traversal and construction history.

The canonical index has one entry per semantic record:

```text
cid || file_offset || record_length
```

Entries are CID-sorted; offsets and lengths use minimal ULEB128. The index is non-semantic but participates in canonical container bytes and whole-store integrity. A random-access reader SHOULD be able to locate and validate one object without deserializing unrelated objects.

The store ends with:

```text
index_length   # minimal ULEB128
index_bytes
store_digest   # 32 bytes
trailer_magic  # 58 41 58 45 = XAXE
```

For container v1, `store_digest` is BLAKE3-256 over every byte from the start of the file through the final byte of `index_bytes`, excluding the digest and trailer magic. A bounded reader MAY validate an individual record without the whole-store digest; it MUST validate the digest before claiming whole-store integrity.

### 9.9 Version evolution, compatibility, and corruption

Container version, object schema version, and hash suite are independent version dimensions. A major container version may break framing. A minor version of the same major MUST preserve record location and deterministic rejection of unsupported mandatory features. Semantic reinterpretation or canonical object-encoding changes require a new object schema version. Hash-suite migration is an explicit store-wide identity migration; CIDs from different suites are never silently interchangeable.

A newer implementation SHOULD read older supported versions when their exact semantics remain implemented. A writer MAY emit an older schema only when meaning is preserved exactly. An older reader MAY preserve newer framed records opaquely, but MUST reject verification/optimization/compilation/mutation when any reachable kind, schema, required feature, or hash suite is unsupported. Unknown reachable semantic fields are never silently ignored.

Canonical schema migration decodes under the exact old schema, constructs the corresponding new semantic object, serializes under the new schema, recomputes changed CIDs, rebuilds affected Merkle ancestors, and produces a new root. It is never in-place reinterpretation.

Readers MUST fail deterministically on invalid header/trailer magic, unsupported required versions/features/schemas/hash suites, non-minimal integers, invalid booleans/enums, length/count overflow, record-boundary violations, missing/trailing semantic-body bytes, noncanonical/duplicate reference tables, invalid local indices, duplicate record CIDs, CID mismatch, illegal CID cycles, missing reachable objects, noncanonical semantic-record order, inconsistent index, or store-digest mismatch when full validation is requested. They MUST NOT heuristically repair corrupted semantics. Separate recovery tooling may copy intact objects into a new store but cannot represent guessed meaning as the original artifact.

## 10. AI workspace, queries, transactions, and diagnostics

The normal AI-facing query/mutation workflow MUST carry the smallest exact
semantic change and keep AI generation reliability working.

Clients MAY apply a model's final construction or mutation request directly
through normal compiler tooling and return diagnostics only on rejection.
Successful verification does not require another model acknowledgement.
Construction-tool argument records and local mutation transports are erased
before canonical identity; neither constitutes alternative program source.
The same verification, freshness and atomicity requirements apply (ADR-187).

### 10.1 Workspace model

A workspace binds a canonical base root, optional target/platform/configuration identities, verifier/compiler versions, local handle tables, derived facts, and transaction state.

The default retrieval principle is: return the smallest semantic neighborhood that completely answers the query under the declared mode.

Queries SHOULD support bounded expansion by relation kind, direction, depth, entity count, region, effect domain, dominance, ownership, target dependency, diagnostic dependency, and response budget. Truncated results MUST identify truncation and continuation.

A compiler-service implementation MAY additionally enforce an exact serialized **response-byte budget** as a transport/tooling control. For paginated queries, if the caller-requested page exceeds the byte budget, the service MAY return the largest deterministic positive-progress prefix whose exact serialized response fits and MUST return continuation for the next unreturned entity. If no positive-progress page can fit, or if a non-paginated response cannot fit, the query MUST fail deterministically without publishing local handles or accounting response bytes for data that was not returned. Omitting the byte budget MUST preserve the unbudgeted query result.

### 10.2 Core query families

Required families include `entity`, `expand`, `users`, `operands`, `callers`, `callees`, `type`, `effects`, `layout`, `cost`, `invalidate`, `map_semantic`, `map_artifact`, `root`, `diff`, `proof`, and `neighborhood`.

Query results MUST distinguish authoritative facts, derived facts, estimates, unknown/unavailable facts, and stale facts. Target-dependent results MUST identify the target package/configuration.

Artifact mappings are derived compiler facts, never canonical program semantics. Exact byte mappings MUST be attributable to the exact semantic root, target/configuration, compiler/lowering identity, and emitted artifact. Output-affecting compiler and lowering implementations MUST have explicit versioned identities; those identities MUST NOT be reverse-derived from diagnostic text or disassembly. A reusable mapping binding records the semantic root, target/configuration identity, compiler identity, lowering identity, emitted-artifact identity/digest, and retained exact ranges.

If any recorded dependency changes, the binding is stale and mapping queries MUST reject or return stale rather than reuse it. Byte ranges use half-open intervals `[start,end)`. An implementation MUST NOT infer an exact semantic range merely from instruction adjacency or disassembly when emission provenance is unavailable. A semantic entity that emits no independently attributable byte range, or an artifact range whose contributors cannot be established exactly, MUST be reported as unavailable/unknown rather than assigned a guessed mapping.

Workspace-local artifact/mapping handles are generation-scoped and become stale when their dependency scope changes. The `map_semantic` / `map_artifact` query contract is target-independent: backend-specific provenance carriers and artifact container layouts are tooling details, not alternate semantic interfaces or source forms.

A `proof` query reports verifier-status evidence, not a canonical proof certificate. When a proof result is exposed as a transaction read dependency, the workspace MUST bind a local proof-dependency identity to the exact semantic subject observed, the root at which it was observed, the verifier identity/version, and the freshness rule required by that result. The binding MUST NOT become semantic source or require persistent CIDs in ordinary AI context.

A proof dependency MAY remain reusable across an unrelated commit only when the implementation can establish that the exact semantic subject and verifier identity required by the reported fact are unchanged. Root-scoped proof dependencies become stale on any root change. Once a proof dependency is invalidated by a dependency-changing commit, later restoration of equal-looking state MUST NOT silently revive that old local dependency handle.

### 10.3 Transactions

Every canonical mutation occurs in a transaction:

```text
Transaction {
  expected_root
  optional_read_set
  mutations
  requested_checks
  commit_policy
}
```

Commit sequence:

```text
open expected root
-> apply mutations to private candidate state
-> validate local preconditions/read set
-> verify required invariants
-> derive immutable replacement objects
-> compute candidate root
-> atomically compare expected root
-> publish candidate root
```

Stale-base or failed verification MUST leave the canonical root unchanged.

A workspace-local handle MAY abbreviate `expected_root` in a transaction only when the handle resolves unambiguously to a particular workspace root and freshness scope. Such a handle is non-semantic tooling. The final atomic comparison MUST validate the handle's freshness scope in addition to the resolved root identity; matching root bytes after an intervening change do not make a stale generation-scoped handle current again.

Mutation vocabulary includes `insert`, `delete`, `replace`, `connect`, `disconnect`, `set`, `move`, `specialize`, `verify`, `commit`, and `rollback`.

A relation replacement MUST identify the exact relation being changed and carry a local precondition for the old relation. For an operand/use replacement, the mutation identifies the containing operation and operand position plus the expected old value reference and replacement value reference. If the old relation does not match, commit MUST reject with a relation conflict before publication. The candidate graph MUST then pass the ordinary type, dominance, control, effect/resource, and structural verifier obligations before publication.

A bootstrap API MAY represent this as a typed host-language structure such as `ReplaceUse`; that structure is tooling only and is not XAX source or a permanent mutation DSL.

A node deletion MUST carry an exact local containment precondition for the entity being removed. For graph nodes this includes the expected containing block and node position or an equivalent exact containment identity. A deletion MUST reject before publication if the target is no longer at that containment relation. It MUST also reject if any semantic use that survives the transaction still refers to a produced value of the deleted node.

After deletion, any deterministic local-position renumbering required by the graph representation is tooling/canonicalization work and MUST preserve all surviving value relations. The resulting candidate graph MUST pass the ordinary verifier before publication. A bootstrap implementation MAY initially restrict deletion to a verifier-safe pure-node subset; such a typed host-language carrier (for example `DeleteNode`) is tooling only and is not XAX source or a permanent mutation DSL.

A graph-node insertion MUST carry an exact semantic container/position precondition. If a bootstrap implementation uses an existing node as an insert-before anchor, the request MUST also state the expected containing block and anchor position; drift rejects atomically as a containment/position conflict. Surviving references to pre-existing nodes MUST be deterministically remapped when local node numbering shifts.

An inserted result needed by another mutation in the same transaction MAY be named only by a transaction-local temporary identity until commit; that temporary identity MUST NOT become a persistent semantic identity or workspace-global source notation. The candidate graph MUST pass the ordinary verifier before publication. A bootstrap implementation MAY initially restrict insertion to verifier-safe pure constants and wrapping arithmetic and MAY require an existing anchor; typed host-language carriers used for that bootstrap are tooling only.

A graph-node `move` MUST carry exact old containment and exact destination-anchor preconditions. A same-block move changes only containment/order: semantic uses continue to refer to the same producer identities and any local node-position representation MUST be deterministically remapped. Source or destination drift rejects before publication. A move MUST NOT silently rewire data flow, control flow, effects, ownership, or resources.

The completed candidate MUST pass the ordinary type, SSA-dominance, control, effect/resource, and structural verifier obligations before publication. A bootstrap implementation MAY initially restrict move to one verifier-safe pure constant/wrapping-arithmetic node moved immediately before an existing anchor in the same block; a typed host-language carrier such as `MovePureNode` is tooling only and is not XAX source or a permanent mutation DSL.

A workspace `specialize` request MUST identify an exact source function and explicit compile-time arguments, including exact parameter positions and types. Construction remains private candidate state until commit and MUST pass the ordinary semantic verifier before publication. Existing source functions and callers remain unchanged unless separate explicit mutations rewire them. A bootstrap implementation MAY initially clone only a verified standalone, straight-line, single-block function containing constants and pure wrapping arithmetic by materializing exact constant arguments and removing those parameters from the clone interface.

A typed host-language carrier such as `SpecializeFunction` is tooling only; this restricted semantic clone is not textual substitution, a macro/template language, a general compile-time evaluator, or a META conformance claim.

A control-edge argument `disconnect` MUST identify the exact containing block, terminator edge position, argument position, and expected old value relation. Containment/edge drift and old-relation drift MUST reject before publication. A corresponding `connect` identifies the same exact relation position and a graph-local or transaction-local replacement value. A transaction MAY carry disconnect+connect together so no verifier-invalid intermediate graph is ever published.

The completed private candidate MUST pass the ordinary branch-arity/type, SSA-dominance, control-flow, and structural verifier obligations before publication. Bootstrap host-language carriers used to represent this operation are tooling only and MUST NOT become a textual graph-edit language or authoritative source form.

A candidate-only `verify` service MAY construct and retain private candidate state without publishing it. Verification MUST apply the same transaction root/read/local-precondition checks, mutation construction path, and ordinary semantic verifier obligations required before commit. A successful candidate-only verification MAY return a short workspace-local candidate handle, but MUST NOT expose candidate semantic CIDs, transaction-local inserted-result identities, or otherwise make the private candidate authoritative source.

The canonical root and workspace generation MUST remain unchanged. Candidate handles are tooling-only and scoped to the verified base generation/verifier context; a successful canonical commit invalidates outstanding private candidates rather than silently rebasing them. `rollback`/discard removes the named private candidate and its transaction-local state without changing the canonical root or generation.

Failed verification and failed/repeated rollback MUST likewise leave canonical state unchanged. Stale root, ordinary read, proof-dependency, and artifact-dependency assumptions MUST reject candidate verification rather than being refreshed merely because a private candidate was requested. Candidate verification MUST revalidate dependencies before returning a reusable candidate handle so raw-root ABA cannot revive an invalidated local dependency.

Read sets MAY contain proof-dependency handles returned by `proof`. Commit MUST validate those dependencies distinctly from ordinary entity-handle freshness. If a recorded proof dependency is no longer valid, commit MUST reject atomically with a proof-dependency conflict before publication. Proof dependencies MUST be revalidated at final publication, not only when candidate construction begins, so root-byte ABA cannot revive an invalidated local proof dependency. A transaction may rely on a currently valid proof dependency while changing its subject; that dependency is then stale for later transactions unless the workspace obtains a new verified dependency.

Semantic rebase is permitted only after revalidating targets, attributes/relations, read-set assumptions, handles, and local preconditions. Blind replay is forbidden.

A transaction MAY edit a recursion-group member. The implementation rebuilds the group with the edited member graph in canonical member order, renumbering group-local call indices when the order changes, and replaces every member function identity of the old group (ADR-209).

### 10.4 Conflict classes

At minimum the system distinguishes root/identity, attribute, relation, delete/use, containment, proof-dependency, and artifact-dependency conflicts. Disjoint transactions SHOULD merge only when dependency analysis proves compatibility.

### 10.5 Machine-first diagnostics

Diagnostics are structured data:

```text
Diagnostic {
  code
  entity
  rule
  expected
  actual
  dependencies
  repair_neighborhood
  severity
  phase
}
```

The core fields through `repair_neighborhood` are required. Under fixed inputs, the core repair neighborhood MUST be deterministic. Natural-language explanation is optional presentation.

### 10.6 Compact transport

A compact transport MUST be versioned, deterministic, unambiguous, whitespace-independent, and explicitly non-source.

Workspace accounting SHOULD track semantic entities, query/mutation counts, rejected transactions, repair rounds, committed changes, protocol bytes, artifact bytes, verifier work, and target-cost query work.

## 11. Universal target model

### 11.1 Target package

A target package is an immutable content-addressed XAX module graph describing a machine family or exact target configuration. Exact revision identity is authoritative; names are metadata.

Conceptually:

```text
TargetPackage {
  logical_identity
  revision_identity
  compatibility_metadata
  capabilities
  machine_value_types
  memory_spaces
  register_units
  physical_registers
  register_classes
  instruction_definitions
  target_operations
  legalization_rules
  selection_rules
  scheduling_model
  calling_conventions
  relocation_kinds
  image_object_profiles
  platform_profiles
}
```

A target configuration fixes exact target revision, selected capabilities, ABI/platform profile, object/image profile, legality-changing parameters, and any permitted emulation/runtime assistance.

### 11.2 Capabilities and memory spaces

Capabilities are structured machine-verifiable facts. Absence means not proven available.

Every memory space states identity, address representation/width, address unit, endianness where applicable, alignment/access-width rules, device/volatility semantics, coherence, atomic support, visibility/scope, and pointer-conversion legality.

Same numeric address width does not make two spaces equivalent.

### 11.3 Registers and instructions

Target register modeling MUST support irregular, overlapping, banked, aliased, fixed-purpose, paired, tied, and partially addressable registers using explicit register units/classes and constraints.

An instruction definition states operands/results, constraints, implicit uses/defs, semantic contract, deterministic encoding, control behavior, effects, trap behavior, and optional cost metadata.

Semantic behavior and cost metadata are separate.

### 11.4 Opaque operations

An opaque target operation is permitted only when it still declares input/output types, resources, effects, memory spaces/access classes, ordering, control/trap/blocking/synchronization behavior, privilege/state requirements, alias/visibility constraints, and optimization restrictions sufficient for sound compilation.

Opacity is never permission for hidden effects.

The platform table operations of the Android shared package take the exact opaque type of their table or handle: the
API-table operations `ptr<opaque<object>>`; the Java VM, invocation-table, environment and native-table operations the
pointer to `android.jni.JavaVM`, `android.jni.JNIInvokeInterface`, `android.jni.JNIEnv` and
`android.jni.JNINativeInterface`; the reference-word operations a pointer to an identity that begins with
`android.jni.ref/`. The Java VM and environment table loads give exactly the invocation-table and native-table pointer
(`TARGET-OPERATION-TYPE`, ADR-556). A package operation that this list does not name is rejected.

### 11.5 Legalization, selection, scheduling, formats

Target packages supply semantics-preserving legalizations, instruction-selection constraints/rules, scheduling resources/costs, calling conventions, relocation kinds, object/executable/image formats, and accelerator execution facts.

Failure to realize a required semantic operation is an explicit unsupported-target failure, not license to weaken semantics.

## 12. ABI, foreign interoperability, platform capabilities, and standard environment

### 12.1 ABI boundary

Core XAX calls are semantic calls. Register placement, stack rules, symbol conventions, unwind tables, loader behavior, syscall numbering, TLS, startup conventions, red zones, and similar facts belong to target/ABI/platform packages.

ABI descriptions are XAX semantic objects and deterministic compile-time XAX computation.

### 12.2 ABI model

An ABI defines deterministic parameter/result classification, register/stack conventions, preserved state, aggregate and variadic rules, tail-call constraints, unwind policy, symbol conventions, data representation, and object constraints.

Foreign variadic calls use ABI-defined typed argument packs; there is no untyped core ellipsis.

### 12.3 Foreign import/export contracts

A foreign boundary MUST identify symbol/service identity, ABI, foreign-visible representation, XAX-visible type, parameter/result mapping, effects, ownership/lifetime, alias/provenance guarantees, unwind behavior, and resolution/binding mode.

A boundary MUST explicitly preserve, adapt, weaken, or mark unknown each required property. It cannot fabricate provenance, bounds, alignment, no-alias, ownership, lifetime, thread-safety, determinism, or resource-release guarantees.

Adapters may perform representation conversion, ownership transfer, bounds reconstruction, error conversion, callback bridging, unwind containment, and other explicit work, but may not allocate, copy, lock, call a syscall, initialize, or acquire resources invisibly.

### 12.4 Platform capabilities

Platform facilities are explicit semantic capabilities. Examples include filesystem, network, process, threads, clocks, entropy, display, audio, GPU, dynamic loading, virtual memory, environment data, identity/security context, IPC, and devices.

Mandatory capability requirements are resolved at compile/build validation for a statically selected environment. The toolchain MUST NOT silently add an OS, libc, allocator, scheduler, dynamic loader, emulator, or runtime probe.

Optional/dynamic capabilities require an explicit compile-time alternative or runtime acquisition/query operation with its own effects/resources.

### 12.5 Freestanding-first environment and dynamic linking

The standard environment is layered semantic packages, not one mandatory runtime. Freestanding use is first-class.

Dynamic linking is optional and requires an explicit dynamic-loader capability plus explicit program/dependency request. Foreign import does not imply dynamic linking.

Unsupported ABI/platform facts produce structured validation failures, never silent semantic weakening.

## 13. Compiler core, verifier, incrementality, and semantic database

### 13.1 Services

The compiler core includes canonical reading, content-addressed object storage, root management, structural verification, semantic verification, proof handling, dependency/invalidation tracking, bounded query service, cache management, transaction service, deterministic diagnostics, and compilation coordination.

Derived facts are separate from authoritative semantic objects and are valid only under their complete dependency/configuration/target/compiler-version closure.

### 13.2 Verification layers

Verification is layered:

1. framing/canonical decoding;
2. identity verification;
3. structural graph verification;
4. semantic verification;
5. proof-obligation discharge;
6. target/platform legality where required;
7. selected profile checks.

Deserialization is not semantic verification.

Proof obligations may be `proven`, `runtime-enforced` by explicit semantics, `waived` by a permitted explicit raw operation, or `unsatisfied`. `unsatisfied` rejects the candidate/root.

### 13.3 Dependencies and invalidation

Every reusable derived fact or artifact MUST be keyed by all meaning/output-affecting dependencies. A cached fact survives change only when the compiler proves its dependencies unchanged.

Conservative over-invalidation is permitted; unsound under-invalidation is not.

Local transactions SHOULD verify and recompile an affected dependency frontier rather than the whole repository.

### 13.4 Determinism and parallelism

Parallel compiler work is permitted only when deterministic modes preserve deterministic semantic results and required artifact bytes. Scheduling accidents, map iteration order, host pointers, wall-clock time, and similar ambient data MUST NOT become semantic inputs.

### 13.5 Trusted core

The trusted core SHOULD remain minimal: canonical semantic definitions, canonical decoding/serialization, verifier, and minimal target-independent lowering/encoding needed to establish executable output. High-risk optimizer/search transformations SHOULD be independently checked or translation-validated so they need not join the trusted core.

## 14. Optimization, lowering, code generation, and cost model

### 14.1 Pipeline

The canonical performance pipeline is:

```text
verify
-> specialize
-> normalize
-> optimize
-> target-lower
-> legalize/select
-> schedule
-> register-allocate
-> machine-optimize
-> layout
-> encode/relocate
-> emit
```

Implementations may interleave stages but MUST preserve their semantic contracts.

### 14.2 Optimization legality

Optimizations may include constant folding, DCE, CSE/GVN, SROA, escape analysis, devirtualization, load/store forwarding, CFG and loop transforms, vectorization, interprocedural optimization, equality saturation, profile-guided profitability, and bounded superoptimization.

Legality always follows exact semantics: arithmetic/FP mode, traps, effects, provenance/aliasing, resources, atomics, target contracts, and selected real-time/profile constraints.

Profile data affects profitability, never semantic legality, and remains non-semantic.

### 14.3 Correctness mechanisms

Every transformation uses at least one explicit correctness mechanism: verifier-checked rewrite, mechanically checked proof, equivalence checking, translation validation, conservative legality with verified premises, or validated target semantic expansion.

A failed check rejects the candidate transformation.

### 14.4 Lowering and machine code

Legalization may split/widen/scalarize values, expand operations, rewrite addressing, lower atomics, or invoke explicitly available helpers. It MUST NOT create an undeclared runtime dependency.

Scheduling and register allocation obey target constraints and semantic dependencies. Spilling is a compiler machine transformation, not a language allocation; if no legal spill storage exists, compilation fails rather than assuming one.

Object/executable emission is direct from target package semantics; LLVM, an external assembler, or external linker may be transitional/interoperability tools but are not permanent architectural requirements.

### 14.5 Cost model

Target packages MAY expose objective-specific cost data/functions for latency, throughput, code size, energy, memory pressure, deterministic latency, or weighted objectives. Cost estimates are optimization evidence, not core semantic truth.

Expensive search modes are explicit build policies with visible compile-time/memory budgets.

## 15. Packages, builds, security, reproducibility, and supply chain

### 15.1 Package identity and resolution

A package is a content-addressed XAX module graph plus canonical package metadata. Exact package root is authoritative. Logical package identity and human version labels support continuity but do not establish integrity.

Dependencies are semantic requirements over exact roots or logical identities plus exact semantic constraints. Given the same root request, candidate set, trust policy, target/profile/configuration, and resolver identity, resolution MUST select the same immutable package roots or fail identically.

There is no implicit `latest` selector.

### 15.2 Snapshots

A content-addressed `Snapshot` fixes the resolved dependency closure and relevant build inputs, including target roots, profile, features, external artifact digests, trust policy, and resolver identity. It is the canonical lock mechanism.

### 15.3 Builds

Build descriptions and build-time algorithms are XAX semantic data/programs. A build request identifies package root, build entry, target, profile, features, configuration, requested artifacts, and capability policy.

Output-affecting configuration is typed semantic input and changes build identity.

A build request MAY name a contract profile in place of its build profile ([ADR-554](XAX_DECISIONS.md#adr-554--behavioural-obligations-in-a-build-the-obligation-object-the-contract-profile-and-a-gate-that-proves-nothing-yet-issues-356-and-460-release-0062-2026-12-26)): a build profile that also states behavioural obligations and the evaluation limits for them. An obligation names a subject function, optional precondition and postcondition functions and parameter ranges; it is part of the request's identity and of no program root. A contract profile keeps every rule of the profile it extends. `build` MUST refuse an artifact while the compiler cannot prove an obligation of the profile.

An obligation of scope 2 is an evaluation: it has no precondition, and one range with equal ends for each parameter states the arguments. `build` evaluates the subject on them and then the postcondition on the arguments and results, and the obligation holds only if the postcondition returns 1. The verdict depends on no target, and nothing is folded into the code. The profile states the limits: steps (one for each block entered and each node evaluated, summed over the build), call depth (active calls; the obligation's call is 1) and memory (the bytes of the active calls; a call holds 72, plus 24 for each block, 8 for each node and 16 for each block parameter and node result of its function). Exceeding a limit MUST reject (`META-STEP-BUDGET`, `META-CALL-DEPTH`, `META-MEMORY-BUDGET`). A function whose graph holds anything outside the evaluated set (the pure integer operations on `bits<1>` to `bits<64>` values, `constant`, `call.direct`, and the four terminators) MUST reject, also when the part is on a path not taken. A scope 2 range is never enumerated: scope 2 states one point.

An obligation of scope 1 is a contract: for every input within its ranges (a parameter without one takes every value of its type) that meets its precondition, the subject returns without trapping and the postcondition returns 1. `build` MUST prove it by evaluating every such input under the profile's limits, or refuse the artifact; a precondition that no input meets MUST refuse. A contract stated for some inputs only (a precondition, or a range that leaves out a value of its type) restricts its callers: the build MUST refuse unless nothing but obligations names the subject. One stated for every input admits `call.direct` nodes, and nothing else, that name it: no module member, build entry, export, address or constant. An object names a function by a reference or by holding the 32 bytes of its identity, as an export or entry-point declaration does ([ADR-554 amendment 2](XAX_DECISIONS.md#adr-554-amendment-2--contracts-are-proved-by-enumeration-and-close-over-their-callers-row-36-of-issue-358-release-0062-2026-12-31)). The production compiler has no run-time check form.

### 15.4 Reproducible input closure and modes

For each artifact, the build system MUST be able to identify the complete allowed input closure. Reproducible mode rejects undeclared observable inputs.

Execution modes include:

- `hermetic-reproducible`;
- `hermetic-nondeterministic` with explicitly granted nondeterministic capabilities;
- `ambient` development/integration mode with explicit host effects and no reproducibility claim.

Hermetic mode SHOULD be the release default.

### 15.5 Capability security

Build effects such as external reads, artifact writes, network access, clocks, randomness, signing, tool invocation, or publication require explicit narrow capabilities. Dependency code does not inherit unrestricted user authority merely because it is selected.

### 15.6 Integrity, signatures, provenance, trust

Content hashes prove immutable content relative to an expected identity; they do not prove producer identity or trust. Signatures, provenance, and trust policy are separate mechanisms.

Caches and fetched content MUST be validated against expected roots/digests and active trust/provenance policy before use.

A fully resolved build can run without network access when its declared closure is locally available.

## 16. Bootstrapping, self-hosting, and repository continuity

### 16.1 Bootstrap roles

A bootstrap seed is temporary. It may use a pre-existing language or historical executable but MUST NOT define XAX semantics or remain a permanently maintained implementation dependency after closure.

An XAX-hosted compiler has authoritative implementation as XAX semantic artifacts.

Self-hosting, toolchain closure, and bootstrap independence are distinct claims.

### 16.2 Bootstrap milestones

| ID | Claim | Required evidence class |
|---|---|---|
| B0 | seed viability | seed accepts required subset and emits runnable compiler |
| B1 | first XAX compiler | authoritative compiler implementation is XAX semantic state |
| B2 | recursive compilation | XAX compiler compiles its own authoritative graph |
| B3 | semantic self-equivalence | generations agree on required accept/reject semantics under fixed policy |
| B4 | deterministic fixed point | repeated self-build reaches required binary identity or versioned canonical projection |
| B5 | toolchain closure | required assembler/linker/object/target/build/package paths are XAX-hosted |
| B6 | bootstrap independence | no maintained second implementation language is needed for ordinary evolution |

No milestone may be claimed without committed evidence naming exact roots, targets, policies, and comparison method.

### 16.3 Trust

Recursive self-compilation alone is not proof of trust. Trust-sensitive releases SHOULD support diverse double compilation or comparably strong checks using independently sourced seeds and a fixed, auditable canonical projection when byte identity is not meaningful.

### 16.4 Repository continuity

Repository collaboration is semantic and transactional. A repository root SHOULD identify specification, decisions, program, targets, packages, conformance evidence, build policy, bootstrap state, status, and handoff state.

A new AI session MUST be able to continue from canonical repository/continuation state without relying on conversation history. Multi-agent conflicts are detected at semantic entities, bindings, decisions, invariants, and proof dependencies, not source lines.

Normative semantic changes MUST update affected decision records, conformance vectors/evidence validity, status claims, and handoff state consistently.

### 16.5 Compiler migration steps

The bootstrap compiler moves into XAX one component at a time. Steps `S1`, `S2`, ... are tracked in the roadmap. A component counts as migrated only when all of these hold:

1. its authoritative logic is a committed canonical XAX store that regenerates byte-identically and verifies on load;
2. the production compiler path executes that logic as code lowered by an XAX backend, not by the reference executor;
3. any remaining bootstrap implementation is only a fallback and reference, and is differentially checked against the XAX component on committed vectors; and
4. its outputs on the production path are byte-identical to the bootstrap reference's; and
5. its rejections are decided on the production path by the XAX component, which produces the exact stable diagnostic (code, entity, rule, expected, actual) that the reference produces (ADR-180). A component that accepts in XAX but declines invalid input to the bootstrap, so that the bootstrap decides the rejection, is migrated **for acceptance only**.

A migration step is not a B-milestone. B1–B6 still require the whole compiler (§16.2).

## 17. Conformance model reference

Implementations claim one or more levels:

| Level | Capability |
|---|---|
| C0 | Canonical Store |
| C1 | Semantic Verifier |
| C2 | Semantic Executor |
| C3 | Native Compiler for named targets |
| C4 | Transactional Workspace |

C1–C4 claims include `CORE` and may additionally claim `MEMORY`, `RESOURCE`, `CONCURRENT`, `META`, `TARGET`, `PLATFORM`, and `WORKSPACE` profiles as defined in `XAX_CONFORMANCE.md`.

Conformance is established by positive and negative vectors. Silently accepting an invalid semantic artifact is non-conforming even if valid programs compile.

## 18. Benchmark and evidence reference

Performance, cost-model quality, context scaling, self-hosting maturity, and similar empirical claims MUST use the definitions and fairness rules in `XAX_BENCHMARKS.md`.

The first decisive semantic-edit comparison is C-like text versus conventional SSA text versus compact XAX graph transactions. Unavailable arms are reported as unavailable, never simulated.

## 19. Open implementation choices

Unresolved evidence-dependent choices are listed only in `XAX_OPEN_ISSUES.md`. Those choices MAY alter representation, granularity, heuristics, or performance policy, but MUST NOT weaken the normative invariants in this specification.

## 20. Versioning and change rule

A change that can alter accepted program meaning, canonical identity, verifier validity, target behavior, transaction semantics, ABI behavior, or build reproducibility requires a versioned specification/schema/contract change and corresponding conformance updates.

No implementation behavior, benchmark result, common practice, or human-facing syntax silently changes XAX semantics.

## 21. Universal replacement

### 21.1 Definition

XAX is a candidate replacement for authoring software otherwise written in C, C++, Rust, assembly, Java, Kotlin, C#, Swift, Objective-C, JavaScript, TypeScript, Python, Go, PHP, Ruby, Dart, Solidity, Fortran, COBOL, CUDA-style languages, shell languages, and comparable languages. Replacement means sufficiency for the **software those languages build**, not reproduction of their features.

A platform/workload class is **replacement-capable** when an AI can perform

```text
intent -> construct XAX semantics -> verify -> optimize -> build -> deployable artifact
```

without any human-authored program in another programming language.

| ID | Requirement |
|---|---|
| UR-001 | Compiler-generated adapters (DEX entry shims, host bindings, loader stubs, import tables) are permitted only when deterministically generated from XAX semantic/platform contracts and recorded in build provenance. They are never authored source. |
| UR-002 | A platform-required runtime (ART, a WebAssembly engine, CLR, JVM, a GPU driver) is permitted only when the selected platform itself requires it and its observable behavior is represented by explicit platform/ABI contracts. XAX MUST NOT add a runtime of its own. |
| UR-003 | Replacement claims are scoped to `(platform package, workload class, R-level)` and MUST be backed by the evidence in §21.3. Architecture goals are not implementation facts. |
| UR-004 | A program pays only for semantics it requests. No domain (managed, web, GPU, real-time, scripting-style) may impose runtime, code, data, or verification cost on programs that do not use it. |

### 21.2 Replacement conformance levels

Since [ADR-483](XAX_DECISIONS.md) a platform has no single cumulative level. It is assessed in four independent
dimensions, each from its own evidence. No dimension SHALL depend on another dimension's result, and no combined
maturity score SHALL be published. Records written before 2026-12-17 use the former R0-R6 levels (ADR-207, ADR-482);
they keep that meaning.

#### 21.2.1 Functional completeness

Functional completeness SHALL be determined by semantic correctness, specification conformance, target capability
coverage, platform interoperability, application completeness and verification evidence, against a versioned
**target profile** per platform: the matrix fields that platform requires, each with its minimum evidence label.
Its stages are cumulative within this dimension only:

| Stage | Name | Required evidence |
|---|---|---|
| F0 | Semantic expressibility | The workload is represented exactly in verified XAX (STRUCTURAL or stronger). |
| F1 | Executable lowering | XAX directly produces a valid executable representation that EXECUTED on the target (a harness, emulator, or device must be named). Emulated execution counts for correctness only, never as performance evidence (ADR-114, OI-44). |
| F2 | Platform interoperability | Required ABI, system APIs, libraries, callbacks, dynamic loading, resources, and platform lifecycle EXECUTED. |
| F3 | Practical application | A nontrivial real application or workload EXECUTED successfully, and every field of the target profile holds its minimum label. |

#### 21.2.2 Platform support tier

A tier states coverage, maintenance commitment, verification guarantees and release support: **Experimental** (F1;
no commitment), **Supported** (F3; its tests run in CI on every change), **Maintained** (Supported, and a named host
runs it on every release), **Release** (Maintained, and its artifacts are part of the release record). Performance
SHALL NOT be a prerequisite for any tier.

#### 21.2.3 AI-native engineering

Two independent results, each EXECUTED or PROVEN with cited evidence:

- **Autonomous maintenance:** query, modify, verify, benchmark, rebuild and commit of an application EXECUTED through
  semantic transactions without whole-source regeneration.
- **XAX-only application:** a complete, nontrivial, deployable application designed, implemented, tested, built,
  deployed and maintained with XAX as the sole authoritative language for all application-owned logic, tests and
  build definitions, with reproducible provenance, an auditable change history, executed functional tests and at
  least one verified XAX-only maintenance or release cycle. Compiler-generated adapters, external system libraries,
  platform-required runtimes and existing non-XAX bootstrap tools are permitted only when disclosed and free of
  hand-authored application logic. It does not claim the compiler is self-hosted.

Neither result depends on performance.

#### 21.2.4 Performance

Performance leadership SHALL remain an independent engineering objective. It is assessed per workload and per
**metric**, never as one score. The metric set is versioned in `XAX_BENCHMARKS.md` (time: run time, launch or cold
start, warm start, tail latency; resources: CPU time, peak and mean memory, energy; size: binary, installed and
written storage; build: compile time and compiler memory). Each workload declares which metrics apply; the others are
not applicable, which is not a failure. Unmeasured applicable metrics are reported as NOT RUN.

Each applicable metric gets one verdict against the best valid implementation of the identical workload in any other
language, on the same hardware, with a null arm (ADR-430). XAX is never in the denominator; lower is better.

| Verdict | Rule |
|---|---|
| Lead | XAX's median is at most 0.9999x the best other arm's median, unrounded, and a one-sided Mann-Whitney test on the raw samples gives p < 0.05 after Holm's correction over the workload's metrics and XAX arms. |
| Parity | No other arm is significantly better. |
| Behind | Another arm is significantly better. It MUST be reported. |
| Bounded | The platform, not the program, sets the floor: the null arm's median is at least 0.95x the best arm's, so no program can lead by the Lead rule. It MUST cite that null-arm evidence. |

A workload's verdicts combine into one label:

| Label | Rule |
|---|---|
| Leader | Lead on every applicable metric. |
| Dominant | No metric Behind, at least one Lead (Parity and Bounded allowed). |
| Competitive | No metric Behind, no Lead. |
| Mixed | At least one Lead and at least one Behind; reported per metric. |
| Behind | At least one Behind, no Lead. |

Leader is the stretch objective; Dominant is the leadership claim: on the measured metrics no other language beats
XAX, and XAX wins on at least one. A platform's performance is the list of its workloads' labels; one workload never
establishes universal leadership. The former 1.05x/1.10x bands (ADR-147, ADR-157) confer nothing.

Every Behind, Mixed or Bounded-without-evidence result SHALL be recorded as an optimization item and tracked
independently. A performance deficiency SHALL NOT invalidate functional completeness, a support tier or an AI-native
result. Measurement SHOULD start during implementation; comprehensive optimization SHOULD be prioritized as the
implementation reaches F3. Optimization SHALL preserve normative semantics, correctness, safety guarantees and
interoperability requirements. A significant regression of a Lead or Parity verdict between releases SHOULD block the
release unless the release record states why.

### 21.3 Evidence labels

Every implemented claim in state, matrix, handoff, or benchmark documents carries exactly one label:

| Label | Meaning |
|---|---|
| PROVEN | machine-checked proof or exhaustive verification of the stated property |
| EXECUTED | the artifact ran and produced the checked result; host/harness/device named |
| MEASURED | quantitative result recorded under benchmark rules, with raw data |
| STRUCTURAL | verified or inspected artifact structure; not executed |
| PROTOTYPE | bounded implementation exists; scope is narrower than the claim's name suggests |
| UNIMPLEMENTED | absent |

A stronger label requires stronger evidence. Host-unavailable executions remain unavailable, never passed.

### 21.4 Universal Replacement Matrix

`XAX_REPLACEMENT_MATRIX.json` is the machine-maintained per-platform evidence record. Its levels are derived from cited evidence and checked by the native `compiler/bootstrap/verdict-tool/xax_verdict.xax`, which CI runs on every change; a claimed level above the derived level, an uncited label, or a missing evidence path is rejected. A field may be `NOT_APPLICABLE` only with a written justification in the row's `not_applicable` map, and only `dynamic_linking` is satisfied that way (a platform with no loader, ADR-129).

Because a MEASURED label only says that a comparison exists, R4 additionally requires the row's `competitive` verdict `[true, evidence...]` (the recomputed R4 leadership verdict, §21.2); a row with `[false, ...]` or no verdict derives at most R3 (ADR-126). An emulator-only row cannot cite performance evidence (§21.2). Every row also carries a `name` and a one-sentence `summary`, from which `compiler/bootstrap/status-tool/xax_status.xax` generates the README Targets table and every other current-level summary; a platform with no evidence yet keeps a row at level `NONE` so that unstarted platforms stay visible.

The matrix records evidence; it never defines requirements.

### 21.5 Kernel admission rule

Universal replacement is achieved by layering, not by kernel growth:

```text
tiny XAX kernel -> compile-time construction -> zero-cost semantic libraries
-> platform packages -> ABI packages -> target packages -> artifact
```

The kernel remains approximately: values, exact arithmetic, aggregates, control, calls, memory, resources, effects, atomics, target operations, and compile-time/meta operations. A kernel addition MUST be recorded as an ADR demonstrating that the semantics cannot be expressed exactly, with equal-or-better generated cost and verification precision, using existing primitives plus libraries/packages. Language-specific concepts (class, object, trait, interface, async, future, string, dictionary, exception, GC object) are not kernel concepts unless that demonstration exists.

### 21.6 Lowering of conventional programming models

These are library or compile-time patterns over existing semantics. None is mandatory, and none adds cost to programs that do not use it.

| Model | XAX realization |
|---|---|
| closures | function + explicit environment aggregate (+ explicit storage when escaping) |
| objects | storage + functions; layout is explicit |
| interfaces/traits | compile-time specialization; dynamic dispatch = explicit table + `call_indirect` under a referenced CallContract |
| generics | compile-time specialization (§8.3) |
| async/coroutines | explicit state machine; scheduler/event loop only as an explicitly linked capability |
| exceptions | sums + explicit control; foreign unwinding only through an explicit ABI adapter (§6.3) |
| GC | optional collector package with explicit roots, barriers, and allocation effects |
| reference counting | explicit library operations on linear resources |
| reflection | compile-time introspection; runtime metadata only when explicitly retained |
| dynamic typing | tagged sums/boxed representations supplied by libraries |
| strings, collections | explicit representations + semantic libraries |
| actors/tasks | libraries over atomics, resources, and platform thread capabilities |
| GPU kernels | target/platform packages over `target_op`, memory spaces, and scopes |

### 21.7 Platform classes

Without changing kernel semantics, the target/platform/ABI package architecture MUST be able to describe: CPU ISAs (x86-64, AArch64, RISC-V, future ISAs) including registers, calling conventions, relocations, object/executable formats, TLS, atomics, vectors, unwind data, and static/dynamic linking; operating systems (Linux, Windows, macOS, BSD/Unix, Android, Apple mobile OSes, RTOS, bare metal); the web (WebAssembly, WASI, browser host APIs/DOM/WebGPU through compiler-generated bindings, never handwritten JavaScript); managed runtimes (JVM, DEX/ART, CLI/CLR) as targets, never as kernel semantics; accelerators (SIMT/SIMD, memory spaces, synchronization scopes, barriers, launches, host/device ownership); embedded systems (no runtime, deterministic startup, exact sections, interrupts, MMIO, DMA, volatile access, fixed budgets, optional bounded-stack analysis); and legacy/specialized targets (mainframes, DSPs, consoles, custom accelerators) whenever target/ABI information is available.

Target packages MUST be able to express irregular registers, predication, vector-length-dependent execution, SIMT, capabilities, tagged memory, multiple memory spaces, non-coherent memory, asynchronous devices, special calling conventions, target atomics, unusual traps, and security features without an imaginary universal CPU.

### 21.8 Executable and object formats

Executable/object containers (raw images, ELF, PE/COFF, Mach-O, WebAssembly, DEX/APK, classfile/JAR, CLI assemblies, GPU binaries) are target/platform package responsibilities. A container MUST add no code beyond what explicit platform contracts require; container metadata (import tables, relocations, headers) is derived deterministically from semantic identity. Process start/exit, loader behavior, and platform lifecycle are explicit platform contracts: when a platform does not end a process on entry return, the program performs the explicit exit operation; the container supplies no hidden exit path.

### 21.9 Foreign ecosystem import

Interoperability is mandatory. Deterministic importers SHOULD convert external metadata (C headers/API descriptions, POSIX, Win32, Objective-C runtime metadata, JVM/DEX metadata, .NET metadata, Web IDL, syscall tables, GPU API descriptions, shared/static library symbol tables) into XAX platform/ABI packages of typed foreign declarations. Importers are build-time XAX or bootstrap tooling; their output is canonical semantic state, never wrapper source.

No universal ABI is assumed; C++ and similar ABIs require explicit ABI packages. Foreign exceptions, ownership, aliasing, lifetime, callbacks, thread requirements, dynamic loading, and calling conventions remain verifier-visible (§12). Each foreign ABI is owned by exactly one backend, which rejects declarations of any other ABI. The C header importer (ADR-127) MUST be deterministic over its declared inputs (header digests, clang version, names, soname, ABI, overrides), MUST refuse rather than approximate any type outside its LP64 subset (by-value aggregates, arrays, `long double`, variadics), MUST give every import a memory frontier unless an explicit override states `pure`, and MUST map pointers to non-scalar C types to opaque identity handles.

### 21.9a Linux x86-64 hosted profiles

`linux-x86_64-syscall-v1` declarations encode the syscall number and an explicit register template (`nr` or `nr:arg,...`, with `$k` machine-operand references each used exactly once and unsigned 64-bit literals). Arguments use `rdi, rsi, rdx, r10, r8, r9`, the result is the exact 64-bit `rax`, and allocator-contract failures `-4095..-1` project to null (ADR-085). `sysv-x86_64-c` declarations import a C symbol from a shared library named by soname. They lower only on `x86_64-linux-elf-dynexec-v1`, which explicitly requests `/lib64/ld-linux-x86-64.so.2`, derives `DT_NEEDED` only from declared sonames, and is bounded to register-passed psABI scalars: at most six INTEGER-class and eight SSE-class (f32/f64) arguments and one scalar result (ADR-087, ADR-102). A code address that foreign code may call has type `ptr<opaque_identity<"code-entry:" + abi>>` for an `abi` in `FOREIGN_ENTRY_ABIS` (currently `sysv-x86_64-c`, `win64-c`, `android-aapcs64-c`, `wasm32-browser-event`, and the bounded SysV lend entry). Except for the separately constrained browser and lend entries, `FUNCTION_ADDRESS` with that result type MUST name a function with no proof parameters or results. The backend MUST lower the address to the exact target-ABI entry, either the function itself when conventions already match or a compiler-generated adapter (ADR-102, ADR-107, ADR-170). Such an address is not a `ptr<opaque<function>>`, so it cannot be called with `CALL_INDIRECT`.

A lend entry (`sysv-x86_64-c-lend`, ADR-115) is the one exception to purity. Its type names one view's pointer and token types; a function that handles such a value need not name these two types otherwise. A `call.foreign` that passes an entry whose two types are not type objects of the store, whose first type is no pointer type or whose identity has another length MUST reject (`LEND-ENTRY-VIEW-LENT`, ADR-559). The callee MUST take scalars followed by exactly that read-only, initialized view triple, and MUST return one integer followed by the same triple. An operand of that type MUST only be passed to a `sysv-x86_64-c` call that lends a whole, live, initialized view of that extent, passes its memory effect, and returns a memory effect (`LEND-ENTRY-VIEW-LENT`). In a call that passes a lend entry, every operand that is a pointer to a non-opaque element MUST be the lent view's base pointer: the first byte of the lent storage, with its whole extent and its element type, which MUST also be the element type of the entry's view pointer (ADR-558, `LEND-ENTRY-VIEW-LENT`). Integer, floating-point and opaque-pointer operands are not limited by this rule. What the foreign function passes to the entry stays part of the declaration's contract (ADR-115). A value of a lend entry type MUST be used only as an operand of `call.foreign` (as above), of `call.direct` or of `call.group_member`, and as a block edge argument. Any other operation with such an operand, `call.indirect` included, and a return of such a value MUST reject. A `call.foreign` that passes a lend entry MUST take only operands whose type is a bits, pointer, effect, resource or floating-point type, so that no aggregate, sum, link or opaque value stands beside the entry (ADR-559, `LEND-ENTRY-VIEW-LENT`).

`android-aapcs64-c` entries follow the same purity rule. On AArch64 they are the function's own address, and their parameters MUST be 64-bit integers or pointers (ADR-107). `win64-c` entries also follow the purity rule and are the function's own address on x86-64 Windows; another x86-64 ABI profile MUST reject them (`WIN64-ENTRY-TARGET`, ADR-170). A `win64-c-effect` entry (ADR-489) MUST begin its parameters with non-memory effect tokens that begin its results unchanged, and MUST carry no proof value after them (`GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY`); Windows supplies those effects on each call, and the entry is otherwise a `win64-c` entry, rejected the same way on another profile. On both Linux profiles `e_entry` is the XAX entry function; the program exits explicitly with `exit_group`, the entry is lowered for Linux's aligned no-return-address entry, and returning traps (ADR-086, §21.8).

`linux-x86_64-startup-v1` (ADR-094) reads the initial process stack inline, with no code before the entry function. It is owned by the Linux profiles and allowed only in the process entry function (`LINUX-STARTUP-PROCESS-ENTRY`). The declarations have library `linux` and these names: `argc() -> bits<64>`, `arg_length(i)`, `arg_copy(i, ptr<bytes,rw>, memory) -> (bits<64>, memory)`, `envc`, `env_length`, `env_copy`, and `auxv_value(type) -> bits<64>`.

An index at or past `argc`/`envc` traps. `*_length` excludes the terminating NUL. `*_copy` copies at most the destination view's static extent and returns the bytes copied, so a result below `*_length` reports truncation. `auxv_value` returns 0 when the type is absent.

### 21.9b Browser pages

`wasm32-browser-v1` (ADR-103) uses the WASI command container (`_start` and `memory` exports; proof-only entry). Browser APIs are `wasm32-import` declarations of a platform package. Each has exactly one fixed host meaning, and host state is ordered by an `effect<io>` token supplied to `_start`. The host page MUST be generated from the imported declarations alone: an import outside the package rejects, and unused bindings emit nothing.

Event handlers are foreign entries of ABI `wasm32-browser-event` (ADR-104): their parameters MUST be non-memory effects returned unchanged, with no machine values, and the host supplies that authority on each call. On wasm32 the address is the export number of `entry_<k>`.

### 21.9c JVM class files

`jvm-classfile-v1` (ADR-112) is target architecture 5 with the exact machine tuple (profile 1, ABI 6, format 1, 64, 64). It emits one class file of major version ≥ 61 (strict IEEE 754) in a byte-deterministic JAR. Its operation set is the scalar general subset: integer arithmetic and completion operations, compares, rotates, float arithmetic, compares and conversions, direct and foreign calls, and the erased resource/effect operations. Any other operation MUST reject (`JVM-OP-TARGET-SUPPORTED`).

Bits up to 32 lower to `int` and up to 64 to `long`, kept zero-extended. Every observable result MUST equal the reference executor's, including traps. A trap MUST terminate the program abruptly and MUST NOT be catchable by XAX code.

Foreign members use the ABIs `jvm-invokestatic`, `jvm-invokevirtual`, `jvm-getstatic`, `jvm-invokeinterface` (receiver first), and `jvm-invokestatic-interface` (a static method declared on an interface; ADR-161).

Objects and arrays use further ABIs (ADR-162):
- `jvm-new`: library is the class; name is `<init>(descriptor)V`; the result is `L<class>;`.
- `jvm-newarray`: library is the element descriptor; the input is a 32-bit length; the result is `[<element>`.
- `jvm-arrayload`, `jvm-arraystore`, `jvm-arraylength`: library is the array descriptor; inputs are the array and an index, plus the value for a store.
- `jvm-ldc`: library is `java/lang/String`; name is the literal, as UTF-8: printable ASCII and characters U+0080 to U+FFFF, without control characters (ADR-436). It is written to the constant pool as modified UTF-8, which for these characters is the same bytes; a supplementary character (four UTF-8 bytes) is not supported yet. The native compiler implements this; the Python reference still accepts printable ASCII only.
- `jvm-checkcast`: library is the target class or array descriptor; the input is one reference.
- `jvm-getfield`, `jvm-putfield` (ADR-163): library is the class; name is `field:descriptor`; inputs are the object, plus the value for a store; a read results in the field's type.
- `jvm-instanceof` (ADR-163): library is the class or array descriptor; the input is one reference; the result is `bits 1`.
- `jvm-putstatic` (ADR-167): library is the class; name is `name:descriptor`; the input is the value; no result.
- `jvm-multianewarray` (ADR-164): library is an array descriptor of rank ≥ 2; the inputs are 1 to rank 32-bit lengths, outermost first; the result is the array.

Narrow array elements load zero-extended to their XAX width. A Java exception they raise (index, cast, negative size) terminates the program like a trap. The declaration's library is the class's internal name and its name is `member(descriptor)` or `field:descriptor`. Each descriptor component MUST match the declared machine type: Z/B/C/S/I/J ↔ `bits` 1/8/16/16/32/64, F/D ↔ f32/f64, and an object or array descriptor ↔ `ptr<opaque-identity "jvm-ref:" + descriptor>`. For `jvm-invokevirtual` the receiver comes first. A Java exception escaping a foreign member terminates the program like a trap.

A `JVM_LIBRARY_JAR` module MAY hold `jvm-export-v1` members (ADR-434): identity-only TARGET carriers naming a binary class name, a method name and a function. The JAR's class then has that name, and each exported function is a `public static` method with the member's name and its function's descriptor; the build entry MUST be exported, every member MUST name the same class, and a function MUST be exported once. Every exported function is a closure root. A method's descriptor is its function's, with the build entry's parameters in order and another function's one-slot parameters (`I`, `F`, references) before its `J` and `D` ones, as for every non-entry method. Names are at most 256 bytes; a method name has no `$` and is not `f` followed by digits (the generated names). Without such members the class is `xax/P` plus 16 hex digits of the entry's CID and its method is `entry`. `JVM_EXECUTABLE_JAR` rejects the members (`JVM-EXPORT-TARGET`); non-JVM targets ignore them.

When a `JVM_LIBRARY_JAR` class has linear memory, `entry` and every exported method MUST be `public static synchronized`, so Java threads MAY call them (ADR-516). The generated `f<index>` and `xax$` methods of every `JVM_LIBRARY_JAR` class MUST be `private` (ADR-528). After a trap in such a class, later calls MAY trap too. When a class that an APK build lowers to DEX has linear memory, its `entry` MUST hold the class monitor while the function's code runs and MUST release it on a return and on anything thrown. The native compiler implements this; the Python reference does not.

`JVM_EXECUTABLE_JAR` requires a proof-only entry. Its `Main-Class` is the generated `main(String[])` that calls the entry and returns (JVM exit status 0); any other status MUST be an explicit `java/lang/System.exit` call.

`jvm-classfile-memory-v1` (ADR-156) is the same machine tuple with linear memory: it adds `heap.view`, plain and checked `load/store.bits.le`, `address.offset`, `pointer.cast`, `pointer.address`, and `pointer.rebase`. Memory is one `byte[]` field of the generated class; a memory pointer (`ptr` to anything but a `jvm-ref` identity) lowers to an `int` offset into it, and offset 0 is never storage. Accesses are little-endian and exact-width; checked accesses and rebases trap exactly as on native targets.

Heap blocks come only from the reserved package `xax/jvm/Memory`, declared with `jvm-invokestatic`, whose members the backend MUST generate into the program's own class rather than load from the class path: `alloc(J)I` (allocator contract: a fresh zero-filled block aligned to 16, or 0 when the request exceeds 2^31 − 1 bytes), `free(I)J` (deallocator; the block is not reused), `read(IIJ)J` (descriptor 0 is `System.in`; returns the byte count, 0 at end of input), and `write(IIJ)J` (descriptors 1 and 2 are `System.out` and `System.err`, flushed); another descriptor returns −9 (`EBADF`).

Any other member MUST reject (`JVM-MEMORY-MEMBER`), as MUST memory on the v1 profile (`JVM-OP-TARGET-SUPPORTED`). On this profile the generated `main` runs the entry on a thread with a 256 MiB stack and joins it; an entry that ends by a trap leaves exit status 1.

`jvm-classfile-general-v1` (ADR-159) is the memory profile plus `aggregate.make/get`, `sum.make/tag/get`, `stack.alloc/end`, `function.address`, and `call.indirect`.
- **Aggregates and sums.** An aggregate or sum value lowers to an immutable `long[]` holding its flattened contents. Each scalar takes one element holding its raw bits (`int` values sign-extended, floats as raw bits). Nested aggregates are copied into place. A sum is its tag followed by the largest variant's slots. A `jvm-ref` value MUST NOT appear inside one (`JVM-AGGREGATE-SCALAR`). `sum.get` of another variant traps.
- **Stack allocations.** These live in a shadow stack occupying `[16, 16 + 2^20)` of the linear memory; the heap starts above it. Each activation takes a frame, 16-aligned and sized for all of its allocations, from the static stack pointer on entry. Each allocation has a fixed offset in that frame and is zero-filled when it executes. Every return gives the frame back. Exhausting the region traps.
- **Indirect calls.** A function pointer lowers to a nonzero `int` index of a function whose address the program takes. `call.indirect` calls a generated dispatcher for its contract, which invokes the addressed function of exactly the contract's types or traps.
- **Links, raw loads, and atomics** (ADR-160). The profile also has `link.make/follow/target`, `raw.load.bits.le`, and the atomic operations.
  - A link is its record's `int` offset (0 is null). It is stored as 8 bytes, zero-extended, and `link.follow` of null traps.
  - A raw load is an ordinary load: the memory is zero-filled and has no alignment.
  - One XAX activation at a time has access to the linear memory of a JVM profile: the profiles create no threads, callbacks (below) are pure and MUST NOT reach it, and the methods that platform threads may call hold the class lock (ADR-516). So each atomic operation is its sequential effect on the linear memory, and orderings and fences add nothing. A profile that admits a second thread with memory access MUST lower atomics to JVM atomics instead.
- **Callbacks** (ADR-161). On the general profile, `function.address` at `jvm_interface_entry_type(interface, "name(descriptor)")` (identity `code-entry:jvm-interface:<interface>.<name><descriptor>`) is an object of type `L<interface>;`. It is an instance of the program's class whose implementation of that interface method calls the function.
  - As for C entries (ADR-102), the function MUST have no proof parameters or results (`GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY`).
  - Its machine signature MUST equal the descriptor, where a `Z` result is a `bits<1>` result and a `Z` parameter is an
    `I` parameter (an integer of at most 32 bits; ADR-476) (`JVM-ENTRY-SIGNATURE`).
  - No stack allocation may be reachable from it, because the shadow stack belongs to the entry thread (`JVM-ENTRY-SHADOW-STACK`).
  - It MUST NOT reach the linear memory (`JVM-CALLBACK-LINEAR-MEMORY`, ADR-516): neither it nor a function it calls
    may hold a stack, load, store, atomic, heap-view or link operation, or call a member of `xax/jvm/Memory`. The
    functions it calls are those of its `call.direct` and `call.group_member` nodes and, for a `call.indirect`, every
    function of exactly the contract's types whose address the program takes; taking an address calls nothing. The
    rule holds in library JARs, executable JARs and APK builds. The native compiler implements it; the Python
    reference does not.
  - Java may call it on any thread.

**Native code plus a generated bridge** (ADR-165) is the second JVM strategy. It is not a JVM profile: the code is compiled for `x86_64-linux-elf-exec-v1`. `xax_jvm_bridge` packages it as an x86-64 `ET_DYN` with one export, `Java_<class>_<method>` (JNI short-name mangling). That export is the generated SysV entry adapter (ADR-102). The library MUST have no relocations, `DT_NEEDED`, or executable stack, and the code MUST make no C imports (`JNI-NO-IMPORTS`).
- The entry's machine parameters MUST be two `bits<64>` (the `JNIEnv*` and the `jclass`), then at most two integers. It returns at most one integer (`JNI-ENTRY-SIGNATURE`). Integers map to Z/B/S/I/J by width 1/8/16/32/64.
- The generated bridge class declares the `public static native` method of that descriptor and loads `lib<name>.so` in `<clinit>`.
- For a process entry (`(env, class) -> bits<32>`, `JNI-PROCESS-ENTRY`), the bridge's `main` MUST call the method and pass its result to `System.exit`.
- A trap in the native code faults in a JNI frame and ends the process abnormally.

**Imported declarations** (ADR-166): `xax_jvm_import` derives these declarations from class files. An imported declaration MUST be byte-identical to the hand-built declaration with the same curated facts. A member MUST import only if it is a public member of a public class in a package its module exports unqualified. A non-final static field's write imports as `jvm-putstatic` (ADR-167). By default every member takes and returns the I/O effect, references are nullable `jvm-ref` pointers, and functional-interface parameters are plain references; purity, other effects, and callback parameters MUST be stated by the importer's caller.

### 21.9d RISC-V RV64 raw images

`riscv64-baremetal-raw-v1` (ADR-113) is target architecture 6 with the exact machine tuple (profile 1, ABI 7 LP64, format 1 raw, 64, 64). It needs only RV64I plus M. Functions follow the LP64 integer calling convention (a0–a7, a0, ra; s0–s11 preserved). A zero divisor MUST trap even though `divu`/`remu` do not. The image MUST be position-independent, with the entry at offset 0, and contain no loader, relocation, data section, or runtime.

`riscv64-baremetal-views-v1` (ADR-145) adds 64-bit pointers into lent heap views with checked accesses, far (`auipc`/`jalr`) jumps, and (ADR-151) aggregates of `bits<N <= 64>` fields. Machine arguments past a7 MUST be passed on the stack in 8-byte slots at the caller's `sp`. A function whose non-proof result is one aggregate MUST take the address of a caller-owned result area as a hidden first argument (LP64's indirect return) and store field k as a zero-extended doubleword at offset 8k. `aggregate.make` and `aggregate.get` of a made aggregate emit no code; an aggregate MUST NOT reach a block parameter, edge, or call argument in this profile.

### 21.9d.1 x86-64 views profile

`x86_64-linux-views-v1` (ADR-152) is target architecture 1 with the Linux x86-64 machine tuple and the views operations of §21.9d. Arguments MUST be passed in rcx, rdx, r8, r9 and then in 8-byte stack slots above the caller's 32-byte shadow area; one result in rax. A function whose non-proof result is one aggregate MUST take the address of a caller-owned result area as a hidden first argument, store field k as a zero-extended quadword at offset 8k, and return the address in rax. rbx, rbp, rsi, rdi, and r12–r15 MUST be preserved. A trap MUST be `ud2`. The code MUST be position-independent and contain no loader, relocation, data section, or runtime.

### 21.9e Linux AArch64 hosted profiles

`aarch64-linux-elf-exec-v1` and `aarch64-linux-elf-dynexec-v1` (ADR-123) are architecture 3 with ABI 5 and formats 6 (static) and 7 (explicit loader), profile 1. `linux-aarch64-syscall-v1` declarations use the §21.9a template identity with asm-generic syscall numbers; arguments go in `x0..x5` and the number in `x8`, and allocator-contract failures project to null. `aapcs64-linux-c` declarations import a C symbol by soname and MUST reject on format 6. Format 7 MUST request exactly `/lib/ld-linux-aarch64.so.1` with `DT_NEEDED` derived only from declared sonames and bind-now `R_AARCH64_GLOB_DAT` slots.

The only container code is the compiler-generated `e_entry` stub (`bl entry; brk`, so returning traps), one thunk per referenced syscall declaration, and one `adrp`/`ldr`/`br` thunk per C import. The AArch64 backend MUST reject a foreign ABI owned by another AArch64 platform (`AARCH64-FOREIGN-ABI`).

On these Linux profiles a function is first lowered by the function-wide register allocator (ADR-168). Its observable behavior, including every trap code, MUST equal the frame path's. Functions it does not cover fall back.

### 21.9f SPIR-V compute for Vulkan

`spirv-vulkan-compute-v1` (ADR-124) is target architecture 7 with the exact machine tuple (profile 1, ABI 8, format 1, 32, 32); the artifact is a SPIR-V 1.3 module with one `GLCompute` entry `main` and a fixed workgroup of 64. A kernel is an ordinary function under the `spirv-compute-v1` entry contract: parameters `(bits<32> invocation, (ptr<bits<32>>, heap_view<E>, memory)...)` and results equal to the view triples, in order.

Triple *i* is storage-buffer binding *i* of descriptor set 0 (read-only pointers are `NonWritable`); binding *k* (one past the last triple) is the status word; push constant 0 is the launch count. Invocations whose `GlobalInvocationId.x` is at or past the launch count MUST have no effect. A trap MUST end its invocation before the trapping access and raise the status word with `atomicMax` to `0x10000 | portable reason` (explicit traps and zero divisors) or `0x20000` (a failed checked access).

Pointers MUST resolve to one static binding and 4-aligned byte offset. Every store, and every load from a binding the kernel stores to, MUST address exactly `invocation * 4` (`SPIRV-KERNEL-OWN-ELEMENT`); this is the profile's data-race rule, so no unchecked concurrency assumption exists. A launch MUST supply buffers of exactly each view's extent and a count below 2^30.

### 21.9g Board packages

A board package (ADR-128) is target profile 5: the profile-2 concurrency section followed by profile-4 target-operation contracts. Device registers, system registers, and board instructions are `target` operations of the package, each consuming and returning the board's device effect; a backend MUST reject a board operation when compiling for any other target. An image names a reset entry and one handler per declared event.

Both MUST have proof-only interfaces, and each handler MUST satisfy its event's contract (effect domains, stack bound). The generated startup MUST only set the declared stack, install the vector table, and call the reset entry. Every exception without a handler, every trap, and a returning reset entry MUST end in the board's declared fault path (for `aarch64-qemu-virt-v1`: `!` on the UART, then PSCI `SYSTEM_OFF`).

A board image MAY statically link ELF relocatable objects (ADR-129). Each `aapcs64-c` declaration's library MUST name the object defining its symbol, the linker MUST refuse relocation types outside its declared subset before resolving symbols, and undefined, duplicate, or common symbols MUST reject.

The machine operand and result of an operation class are fixed bits values: class 1 takes 8 bits, class 2 takes 32, class 3 yields 32, class 4 yields 64, class 5 takes 64, and classes 6 to 9 have none. The build of a board image MUST reject a package with any other machine operand or result, in particular a pointer or a function pointer (`BOARD-OPERATION-VALUES`), so a device never yields an address.

A board's operation identifiers MUST be strictly increasing (`TARGET-OPERATIONS-CONTRACT-CANONICAL`), so the verifier and the lowering read one contract for each identifier, and the whole identity string names the board (`BOARD-TARGET`). The build writes no image that would reach the reset stack's top; how deep a stack grows toward the image is not bounded. A resource operand or result of an operation has no machine value: a contract-owned state says which operation ran (ADR-503), not what the device did.

A device address MUST NOT lie in the image's memory. The build of a board image checks every operation contract of the package, whether the program uses it or not: an operation that reads or writes memory MUST lie wholly within one device window that the image writer knows for the board, a register or instruction operation MUST name one that the writer lists (`BOARD-DEVICE-MEMORY`), and any other operation class rejects (`BOARD-OPERATION-LOWERING`, ADR-552). That a package describes the hardware correctly is trusted. A native build links nothing into a raw image: a foreign call in one MUST reject, on a board and on any other bare-metal target (a target that does not list the call rejects it by its operation list; for a target that lists it, AArch64: `AARCH64-FOREIGN-ABI` for a C convention, else `BOARD-STATIC-SYMBOL` or `BARE-METAL-STATIC-SYMBOL`; RISC-V: the lowering rejects the operation), and an AArch64 raw image also rejects a foreign declaration that no call uses.

### 21.9h Windows x86-64 hosted profile: DLLs, imports, COM

`x86_64-windows-pe-v1` imports `win64-c` declarations through a loader-filled import table. The declared library is a bare file name that the Windows loader resolves. A build request for `WINDOWS_DLL` (ADR-259) emits a PE32+ DLL. Its export directory names the functions of the package's `windows-pe-export-v1` members. Its entry point is 0, so the image has no DllMain and no XAX code runs under the loader lock. Proof parameters and results of an exported function are erased: the host that calls the export supplies that authority.

A DLL may also carry loader forwards (`windows-pe-forward-v1`: an export whose address entry is the string `module.Symbol`, with a bare module name and no path) and at most one entry point (`windows-pe-dllmain-v1`, ADR-261). The entry point is `fn(b64 hinst, b32 reason, b64 reserved, proof...) -> (b32, proof...)`, and its proofs are erased like an export's. It runs under the loader lock, so the build rejects it unless every function it can reach calls only `kernel32.dll` `VirtualAlloc`, `VirtualFree`, `GetProcAddress`, `CreateThread`, `CloseHandle` or `DisableThreadLibraryCalls` and makes no indirect calls (`WINDOWS-DLLMAIN-LOADER-LOCK`).

Longer work goes to a thread that starts after the lock is released.

An executable or DLL MAY carry one application icon (`windows-pe-icon-v1`, ADR-479): an identity-only TARGET holding the prefix and an ICO file's bytes. The container then writes a deterministic `.rsrc` section with `RT_ICON` and `RT_GROUP_ICON` entries (docs/11 §17.6). A second carrier, or data that is not a usable ICO file, MUST reject (`PE-ICON-UNIQUE`, `PE-ICON-DATA`).

COM interface methods (ADR-260) are `win64-c` declarations whose library is `com:<Interface>` and whose name is `vtable:<k>` (canonical decimal, `k < 2^24`). A colon cannot occur in a Windows file name, so such a library never names a DLL. Input 0 MUST be the `bits<64>` interface pointer. The call passes it as `this` and calls `(*(void***)this)[k]` under `win64-c`, lowered on x86-64 as `mov rax, [rcx]; call [rax + 8k]`.

No import slot is created, and no code address becomes an XAX value. A malformed method rejects at lowering (`WIN64-COM-METHOD`). The interface pointer is a foreign handle, like a `HANDLE` passed to kernel32: XAX never dereferences it, and its validity is part of the declared foreign contract.

### 21.10 Standard semantic libraries

The standard ecosystem is a set of independently linked semantic packages (allocators, arenas, text, slices, arrays, maps, sets, numerics, big integers, filesystem, sockets, HTTP, TLS integration, threads, synchronization, event loops, serialization, compression, cryptography interfaces, graphics, audio, database interfaces, SIMD, tensors, GPU compute). There is no mandatory runtime: unused packages contribute zero code and data, and every package's runtime semantics are explicit effects, resources, and capabilities.

Package form (ADR-130). A library is a `PACKAGE` object whose logical identity is `name/version/parameters`, with one `MODULE` of functions and one named build entry per export. Applications call exports by CID, so a program store contains exactly the exports it reaches (unreachable objects are rejected, §3). Families are instantiated per static parameter (view extent, capacity); an instance's view types are part of each export's interface, and a call with another instance's view is rejected (`GRAPH-CALL-CONTRACT`).

Library functions take memory only as borrowed heap-view triples and never allocate. Implemented families: `xax.text` and `xax.collections.hashset_u64` (template stores in `compiler/stdlib/`, instantiated by native workspace transactions, ADR-464).

`xax.text` converts between UTF-8 and UTF-16LE (ADR-490): `utf8_to_utf16` and `utf16_to_utf8` take `(n, cap, source view, destination view)` and return the number of bytes written to `destination[0..result)`, `2^32 - 1` for invalid input, or `2^32 - 2` when the output exceeds `cap` bytes. The UTF-8 side is WTF-8 (ADR-472): a lone surrogate is its three-byte sequence in both directions, so every UTF-16 value round-trips; an encoded surrogate pair, an overlong form, a value above U+10FFFF, a truncated sequence and an odd UTF-16 byte count are invalid.

### 21.11 Observability

Semantic-to-machine maps, crash/stack mapping where platforms permit, disassembly maps, profiling, debugger integration, coverage, and instrumentation/sanitizer builds are derived, non-authoritative views (§9.8, ADR-030). Instrumented builds are distinct build policies; their artifacts never become source and never alter release semantics.

## Appendix A. Android arm64-v8a hosted target note (2026-10-01)

The prototype includes `android-arm64-v8a-shared-v3` as an ordinary target/ABI
package. This does not add Android, JNI, libxposed, or ELF operations to the XAX
semantic kernel. Generic function-address, bounded indirect-call, and explicit
foreign-call operations are used with target/package contracts.

A `NATIVE_IMAGE` request on an `android-arm64-v8a-shared-*` target builds the shared object alone: its dynamic exports are the modules' `android-export-v1` members and its provenance names `ANDROID_SHARED_NATIVE_IMAGE_LOWERING_IDENTITY_V1` (ADR-437; native compiler only).

Android C-ABI exports and foreign imports are content-addressed target/build
carriers with exact names, ABI identities, function/type identities, and (for
imports) exact library identity. Exported symbols are explicit; no XAX function
is exported merely because it exists.

Opaque borrowed pointers are valid ABI carriers but do not fabricate
provenance. Local stack provenance exists only for verified local storage and
must continue through any opaque/indirect call using explicit owner/effect
facts. There is no unknown-effects foreign-call mode.

The Android emitter is a bounded direct ELF64 ET_DYN emitter. It preserves the
existing register-resident AArch64 lowering and introduces no XAX runtime,
startup runtime, implicit allocation, cleanup, exception, TLS, or scheduler
semantics.

The v3 Android package exposes the Android public JNI 1.6 invocation and native
function tables only through ordinary fixed-offset `target-op` contracts.
`JNIEnv*`, `JavaVM*`, method/field IDs, and JNI reference classes use
identity-qualified opaque ABI carrier types; they do not add Java/JNI concepts
to the core type vocabulary. JNI call signatures remain bounded `CallContract`
objects. Acquired local/global/weak-global JNI references additionally carry an
explicit linear ownership proof value; release calls consume that proof. A
borrowed JNI reference has no release proof and therefore cannot be silently
treated as owned. A JNI reference, class handle, method ID, or field ID MAY carry
an explicit class-loader domain in its semantic identity. When such a domain is
known, local/global/weak reference lifetime transitions MUST preserve it, and a
call/member contract requiring a different loader domain MUST reject rather than
coerce identities. Loader identity is proof state and does not by itself imply a
runtime class lookup or cache.

A JNI call whose contract may establish a Java exception MUST make that fact
verifier-visible. In the current bounded profile, an explicit linear exception
state has at least `clean` and `maybe-pending` states. Ordinary JNI operations
whose safe precondition is `clean` MUST NOT consume `maybe-pending`; an explicitly
selected exception-policy operation MAY restore `clean` when its JNI semantics
justify that transition. The current profile supports explicit `ExceptionClear`
as that recovery operation. This does not establish conditional refinement to a
definite pending/clean branch or successful thread-attachment state; those
require separate explicit semantics before they may be claimed. The bounded
mixed-argument path MAY distinguish nullable from proven-non-null JNI reference
carrier identity, but this identity alone MUST NOT be described as a runtime null
check or branch refinement.

## Appendix B. Android direct artifact and SDK-package note (2026-10-01)

Android managed/platform support remains ordinary platform/package semantics rather
than additions to the fundamental XAX kernel.  For the current bounded Android
profile, the compiler MAY directly emit DEX, binary Android XML, ZIP/APK layout,
and APK Signature Scheme v2 bytes from verified semantic build data.  These are
target/build representations and MUST NOT become authoritative program source.

The current Activity bridge profile synthesizes a managed override only when the
Android lifecycle contract requires it. `Activity.onCreate(Bundle)` first invokes
the superclass implementation, then performs exactly one direct call to a private
native XAX callback, then returns. The generated class performs one static
`System.loadLibrary` call for the selected native library.

For an interface callback whose platform contract does not require a superclass
implementation, the same DEX bridge machinery MAY emit a public interface method
that performs exactly one direct invocation of a private native XAX callback and
returns. The class MUST encode its implemented interface(s) in the DEX interface
type list. Such a bridge MUST NOT synthesize a superclass callback, reflection,
dynamic member lookup, per-callback object/array allocation, Java/Kotlin source,
D8/R8, or a generic runtime. Adapter object construction and registration remain
explicit platform behavior and are not implied by bridge emission.

Android resource and component declarations in the current bounded profile are
also ordinary content-addressed platform/build carriers. A resource carrier MAY
describe a canonical application string table whose deterministic IDs are resolved
into generated DEX before publication; applications with no semantic resources MUST
NOT gain a resource table or runtime resource parser. A manifest-declared broadcast
receiver MAY be derived from a semantic component carrier. Its generated DEX class
subclasses `android.content.BroadcastReceiver` and its `onReceive(Context,Intent)`
method MAY forward directly to one private native XAX callback without a superclass
call. The matching JNI export and manifest component declaration MUST both exist
before the APK is published. Component delivery and resource loading remain runtime
claims and MUST NOT be inferred from structural artifact validation alone.

The bounded component profile MAY also synthesize an optional `Application` whose
`onCreate()` invokes the superclass implementation before one private native XAX
callback, and an optional concrete unbound `Service` whose `onCreate()` and
`onDestroy()` preserve superclass behavior before one native callback each while
`onBind(Intent)` returns null entirely in managed DEX.  These components MUST be
absent when no corresponding semantic carrier is reachable.  This service profile
does not imply Binder-object result support.

Modern libxposed support is likewise an ordinary Android platform package.  The
bounded API-102 managed profile uses a content-addressed module-entry carrier, hook
adapter carrier, and hook-installation carrier plus current `META-INF/xposed/*`
metadata.  The generated Java entry subclasses `io.github.libxposed.api.XposedModule`;
framework attachment is external platform behavior.  The runtime contract is
XAX -> libxposed API-102 module -> framework -> ART: generated modules MUST reference
only the public `io.github.libxposed.api` surface (never a framework implementation
package, bundled API classes, or the legacy `de.robv.android.xposed` API), and Vector
(pinned in `compiler/integration/android/vector/vector_runtime_pin.json`) is the
tested reference framework (ADR-178).  A module MUST declare at least one Java entry;
native entries are loaded by that entry and initialized by the framework.  A module
that names any API-102-only member MUST declare `minApiVersion=102`.  A hook installation MUST name
its target class/method, generated Hooker class, parameter types, exception policy,
failure policy, and lifetime policy explicitly.  The current bounded profiles accept
either a zero-argument method or exactly one `java.lang.String` parameter,
`PROTECTIVE` exception mode, `propagate` installation failure, and either `process`
or `retained-manual-unhook` lifetime.  `onPackageReady` resolves the target through
the supplied package ClassLoader, obtains the exact `Executable`, invokes `hook`,
selects the exception mode, creates exactly one Hooker object, and installs it.
Resolving the one-String profile MAY allocate one `Class[1]` during installation;
this allocation MUST remain visible in generated-code evidence.  The `process`
profile MUST discard the returned HookHandle and remain field-free.  The
`retained-manual-unhook` profile MUST store exactly one HookHandle in the generated
module and MUST expose an idempotent `xaxUnhook()` operation that returns immediately
when no handle is retained, otherwise invokes `HookHandle.unhook()`, clears the
stored field, and returns.  Retained-handle support MUST NOT change the generated
Hooker/interceptor bytes.

Deoptimization is a separate content-addressed libxposed policy and MUST NOT be
inferred merely because a hook exists.  The current bounded profile accepts one
explicit `best-effort` deoptimization request for the exact executable already
resolved by the companion hook installation.  Lowering MUST reuse that resolved
`Method`, invoke API-102 `deoptimize(Executable)` exactly once before `hook`, and
MUST NOT add allocation or deoptimization work to the Hooker hot path.  Because
the current policy explicitly ignores libxposed's boolean success result, that
choice is semantic data rather than an implicit compiler fallback.  Other result
policies and caller-deoptimization sets are outside this bounded profile.

Framework/module services are likewise opt-in semantic platform data.  The
bounded direct module-service carrier MAY request `getFrameworkName`,
`getFrameworkVersion`, `getRemotePreferences(String)`, `listRemoteFiles`, and
`openRemoteFile(String)`.  Each selected direct service lowers to one generated
module method containing exactly one direct `invoke-virtual` of the API-102
wrapper followed by object-result forwarding.  No cache, reflection layer,
hidden retry, or exception translation is permitted.  Unselected services MUST
add no DEX methods or runtime machinery.

Remote-resource use is a separate canonical policy rather than an implicit
property of those direct wrappers.  The current bounded remote-preferences and
remote-files carriers MUST test
`(getFrameworkProperties() & PROP_CAP_REMOTE) != 0` before acquisition.  Under
the explicit `nullable-on-unsupported` policy, an absent capability MUST return
null without invoking the remote operation; once the capability is present,
framework failure MUST propagate and MUST NOT be translated into null, retried,
or silently cached.  The bounded remote-preferences profile MAY expose only
`SharedPreferences` reads for boolean, int, long, float, String, and `contains`;
each selected typed read lowers directly to the corresponding interface method.
No `Editor`, write, apply, or commit path is part of this profile.  The bounded
remote-files profile MAY expose only remote listing and remote-file open.  Both
acquisition profiles and all typed read helpers MUST remain allocation-free in
emitted DEX unless a later explicit semantic carrier requests an allocation.

Hot reload is also a separate canonical libxposed policy.  The current bounded
profile is `single-retained-hook-id-guarded-atomic-replace` with `propagate`
framework-failure policy, stable hook ID `xax.primary` by default, explicit
`skip-replacement` old-handle mismatch policy, `package-ready-class-loader`
saved-state policy, and `reject-reload` policy when package-ready state was never
captured.  It is legal only for an API-102 module with exactly one generated Java
entry and exactly one generated hook whose lifetime is `retained-manual-unhook`.
The stable ID MUST be part of that hook installation's canonical semantics and
MUST equal the hot-reload policy's declared ID; the compiler MUST NOT inject an
ID that the installation did not declare.  A process-lifetime installation MUST
NOT declare a stable hook ID.
Selecting the policy MUST emit `autoHotReload=true` in module metadata, MUST
configure the initial HookBuilder with `setId(<stable-id>)` before interception,
and MUST retain the target/app `ClassLoader` obtained from `PackageReadyParam` in
a generated field.  The generated `onHotReloading(HotReloadingParam)` MUST reject
the reload if that field is null; otherwise it MUST pass only that host-owned
`ClassLoader` through `setSavedInstanceState(...)` and accept the transition.  It
MUST NOT serialize a module-defined object, module lambda, HookHandle, or hidden
resource container.  The generated `onHotReloaded(HotReloadedParam)` MUST restore
that saved target `ClassLoader`, obtain the old hook-handle list, return without
replacement if saved state or the list is absent, fetch the sole old handle,
compare `HookHandle.getId()` with the declared stable ID, return without
replacement on mismatch, and only then allocate one replacement Hooker and invoke
`HookHandle.replaceHook(...)` exactly once.  The returned handle MUST replace the
existing retained-handle field.  It MUST NOT implement replacement as `unhook`
followed by a new installation, because that would create an observable unhooked
interval.  Framework/API exceptions still propagate.  Multi-hook matching,
lifecycle replay, listener/thread cleanup, and arbitrary external-resource
migration remain outside this bounded profile.

The corresponding bounded Hooker hot path MAY be a pure pass-through interceptor:
exactly one `Chain.proceed()` followed by returning its result.  Such a hot path MUST
contain no target lookup, reflection, Hooker allocation, Java/Kotlin source, or
generic runtime.  Installation-time reflection and allocation MUST remain visible in
the generated artifact/evidence and MUST NOT be described as hot-path work.  Managed
hook installation/interception is a runtime claim and requires execution under a
compatible current libxposed implementation (Vector, through
`compiler/integration/android/vector/vector_harness.py`); structural DEX/APK
evidence and the ART stand-in framework alone do not establish that claim.

Hook mutation policy is a separate content-addressed semantic carrier and MUST NOT
silently change Hooker identity.  The bounded result policy currently accepts only a
zero-argument target returning `java.lang.String`; it calls `Chain.proceed()` exactly
once, captures the original result, and returns one declared constant replacement
String without emitted hot-path allocation.  The bounded argument policy currently
accepts only argument index 0 of an exact `(java.lang.String) -> java.lang.String`
target.  Because current API 102 exposes replacement through
`Chain.proceed(Object[])` rather than an in-place argument setter, generated DEX MUST
make the required one-element `Object[]` allocation and replacement store explicit.
This profile therefore MUST NOT be described as zero-allocation.  Reusable/shared
argument arrays MUST NOT be introduced without a separate concurrency/lifetime proof.
A separate bounded combined mutation policy MAY compose these two effects only for the
exact `(java.lang.String) -> java.lang.String` profile: replace argument 0, invoke
`Chain.proceed(Object[])` exactly once, capture its original result, then return one
declared constant replacement String.  The combined policy MUST preserve the same
explicit one-element `Object[]` allocation; result replacement MUST NOT introduce an
additional emitted hot-path allocation.  Separate result-only and argument-only carrier
identities MUST retain their existing meaning and byte shape.

APK signing authority is an explicit external build capability.  Private key
material MUST NOT be encoded into program semantics, content-addressed public
objects, diagnostics, or evidence.  The current direct v2 profile uses a
certificate-bound RSA key capability and deterministic RSA PKCS#1 v1.5 with
SHA-256; changing signature algorithm/profile is build policy, not program
meaning.  Packaging/alignment MUST complete before v2 signing because subsequent
APK-byte modification invalidates the v2 content digest.

Android SDK metadata import is likewise a platform-library operation.  A direct
class/JAR importer produces canonical content-addressed target carriers for class
and member identity, exact JVM descriptors, access flags, selected annotations,
and Android API availability metadata.  JAR entry order MUST NOT affect the
result.  Multi-release JARs MUST reject unless an explicit version-selection
policy is supplied.  Imported `since`/removal metadata MUST be checked against
the compile SDK and the exact reachable runtime API interval.  A runtime API
branch may narrow that interval explicitly; no silent availability fallback is
permitted.

Typed JNI member IDs bind owner, name, descriptor, and staticness.  Descriptor-
driven method invocation selects an exact `Call*MethodA` JNI entry and an explicit
fixed-size `jvalue[]` argument pack rather than a C varargs path.
Descriptor-driven field access selects the exact get/set entry. Object-returning
calls produce owned local-reference semantics. The bounded AArch64 stack-pack
profile supports homogeneous integer JNI parameters `Z/B/C/S/I/J`; each 8-byte
`jvalue` union slot MUST be fully initialized, and subword values MUST use exact
byte/halfword stores rather than wider over-stores. The bounded mixed profile MAY
combine `jlong` with strong JNI references only when each reference has an exact
semantic descriptor, optional imported superclass/interface proof for subtyping,
and any required defining-loader identity. Converting such a reference to the
`jvalue.l` machine word MUST be an explicit target ABI operation, not an unchecked
core pointer cast. Owned local/global references MUST thread their linear owner
proof through that projection and through the JNI call. Weak-global references
and unproved subtype/loader combinations MUST reject. `jfloat`/`jdouble` are the
`f32`/`f64` kernel types (ADR-202). Any other argument shape (floats, or narrow
integers mixed with other slots) MUST use the typed-record pack: one record per
`jvalue[]` whose fields store each exact value at its 8-byte slot offset followed
by explicit zero padding, with no conversion or bit cast. Pending-exception state is verifier-visible in the bounded
profile above, but the implementation MUST NOT describe that as complete Java
exception handling until conditional `ExceptionCheck`/`ExceptionOccurred` control
refinement and corresponding runtime evidence exist.

### Declarative Surface Activity profile (2026-10-07)

`android-surface-activity-v1` is an identity-only ordinary platform carrier with
two length-prefixed canonical UTF-8 fields: an Activity class descriptor and an
accessible content description. Its bounded lowering calls Activity.onCreate,
constructs one platform SurfaceView, sets the description and attaches the view.
It introduces no JNI/native implementation, Surface consumer or runtime dependency.
The ordinary APK build service MUST reject nonempty build-selector functions,
additional module policy/logic and mismatched manifest Activity identity for this
profile; it MUST NOT silently discard them. The empty selector is build metadata
and emits no runtime method. The current DEX 039 profile requires minSdk >= 28.
Surface lifetime remains owned by Android while there is no application consumer.
MediaCodec or other consumers require separately verified SurfaceHolder callback
and destruction synchronization contracts before use. This profile demonstrates
an Activity/display surface only, not video decoding or protocol interoperability.
See `compiler/integration/android/SURFACE_ACTIVITY.md` and
`compiler/tests/test_xax_android_surface.py`.

### Platform declarations and capability contracts (2026-10-08, ADR-203/204)

`android-platform-declarations-v1` is an identity-only carrier listing
`uses-permission`, `uses-feature` and Service/BroadcastReceiver components (with
`foregroundServiceType` flags and intent actions). Only the managed-class APK
profile accepts it; other profiles MUST reject it. A manifest without
declarations MUST keep its exact bytes. The build MUST reject: a foreground
service without `FOREGROUND_SERVICE`, or at `targetSdk >= 34` without its
per-type permission and declarable prerequisite; a `BOOT_COMPLETED` receiver
without `RECEIVE_BOOT_COMPLETED`; a declared component that is not a managed
class extending `android.app.Service`/`android.content.BroadcastReceiver`
directly; a service MAY instead extend a named `Service` subclass, which is
`android.service.notification.NotificationListenerService` (ADR-487).
A declared service whose intent actions include that class name MUST be
written with `android:permission="android.permission.BIND_NOTIFICATION_LISTENER_SERVICE"`
(ADR-488).

For every managed-class APK the build MUST also reject, from the JNI method
identities and NDK symbols reachable from its exports and the capability table in
`xax_android_platform`: a missing permission (honouring target and device
levels and `maxSdkVersion`), a member above `minSdk`, an acquiring member whose
release member is unreachable, a managed class that omits an abstract method of
a listed callback type, and an `Activity` lifecycle override without `call_super`.
These are manifest and structure facts; runtime permission grants remain runtime
observations. NDK window, codec, format and AAudio objects and POSIX descriptors
carry linear tokens that the ordinary resource rules consume exactly once; the
AAudio direction is part of the token type. Open gaps are recorded in OI-47.

## Platform carrier replacement v1 (2026-10-07)

Workspace exposes bind_object(cid, byte_budget=...) and ReplaceTarget(handle,
expected_old_cid, new_identity_only_target). Transactions require RootRef and
current generation handles; old CIDs are exact preconditions. Canonical
constructors rebuild supported acyclic MODULE/PACKAGE/REQUEST/SNAPSHOT ancestors.
The new frontier passes ordinary verification, and affected Android APK requests
lower privately before final generation/root/read comparison. Verify/rollback
publish nothing. Machine targets, duplicate handles, stale rebase and rebuilding
signature/provenance objects reject. Renew signatures/evidence separately.
Capabilities, policy, resolver identity and external digests are preserved.
This tooling contract adds no kernel opcode or textual program authority.
Platform-specific checking outside an affected Android request is not promised.
See compiler/integration/android/CARRIER_TRANSACTIONS.md and
compiler/tests/test_xax_workspace_targets.py.
