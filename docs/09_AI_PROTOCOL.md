# XAX AI Workspace, Query, Transaction, and Diagnostic Protocol

## Contents

- [1. Purpose and scope](#1-purpose-and-scope)
- [2. Normative language](#2-normative-language)
  - [2.1 Core definitions](#21-core-definitions)
  - [2.2 Separation of identities](#22-separation-of-identities)
- [3. Semantic workspace model](#3-semantic-workspace-model)
  - [3.1 Workspace state](#31-workspace-state)
  - [3.2 Minimal-context principle](#32-minimal-context-principle)
  - [3.3 Deterministic views](#33-deterministic-views)
- [4. Query interface](#4-query-interface)
  - [4.1 Core query families](#41-core-query-families)
  - [4.2 Query result requirements](#42-query-result-requirements)
  - [4.3 Invalidation queries](#43-invalidation-queries)
- [5. Transaction model](#5-transaction-model)
  - [5.1 Atomic structure](#51-atomic-structure)
  - [5.2 Mutation operations](#52-mutation-operations)
  - [5.3 Mutation preconditions](#53-mutation-preconditions)
  - [5.4 Verification policy](#54-verification-policy)
- [6. Concurrent AI agents and conflict detection](#6-concurrent-ai-agents-and-conflict-detection)
  - [6.1 Conflict classes](#61-conflict-classes)
  - [6.2 Semantic rebase](#62-semantic-rebase)
- [7. Machine-first diagnostics](#7-machine-first-diagnostics)
  - [7.1 Diagnostic schema](#71-diagnostic-schema)
  - [7.2 Deterministic repair locality](#72-deterministic-repair-locality)
  - [7.3 Example](#73-example)
- [8. Minimal mutation protocol](#8-minimal-mutation-protocol)
  - [8.1 Objective](#81-objective)
  - [8.2 Minimal execution policy](#82-minimal-execution-policy)
  - [8.3 Compact transport](#83-compact-transport)
  - [8.4 Selection rules](#84-selection-rules)
- [9. Context and accounting](#9-context-and-accounting)
- [10. Interfaces with other XAX subsystems](#10-interfaces-with-other-xax-subsystems)
  - [10.1 Canonical semantic graph](#101-canonical-semantic-graph)
  - [10.2 Canonical serialization and Merkle DAG](#102-canonical-serialization-and-merkle-dag)
  - [10.3 Types, values, constants, and layout](#103-types-values-constants-and-layout)
  - [10.4 Memory, ownership, resources, effects, and errors](#104-memory-ownership-resources-effects-and-errors)
  - [10.5 Compile-time execution and specialization](#105-compile-time-execution-and-specialization)
  - [10.6 Target packages and cost models](#106-target-packages-and-cost-models)
  - [10.7 Compiler, optimizer, and artifacts](#107-compiler-optimizer-and-artifacts)
  - [10.8 Packages and build configuration](#108-packages-and-build-configuration)
- [11. Invariants](#11-invariants)
- [12. Rejected alternatives](#12-rejected-alternatives)
- [13. Open issues](#13-open-issues)
  - [13.1 Handle namespace shape](#131-handle-namespace-shape)
  - [13.2 Transport framing](#132-transport-framing)
  - [13.3 Repair-neighborhood minimization cost](#133-repair-neighborhood-minimization-cost)
  - [13.4 Semantic rebase granularity](#134-semantic-rebase-granularity)
- [14. Falsification criteria](#14-falsification-criteria)
- [15. Snapshot-bound local mutation adapter (ADR-186)](#15-snapshot-bound-local-mutation-adapter-adr-186)
- [16. The native workspace (ADR-360)](#16-the-native-workspace-adr-360)
- [Platform carrier replacement v1 (2026-10-07)](#platform-carrier-replacement-v1-2026-10-07)

## 1. Purpose and scope

This document specifies the AI-facing interaction model for XAX. It defines how an AI reasoning system observes, queries, modifies, verifies, and commits changes to an authoritative XAX semantic program without regenerating the canonical `.xax` artifact or depending on human-oriented source text.

The protocol carries **the smallest exact semantic change** while preserving exact semantics, local modification, conflict detection, and machine diagnostics. The workspace is a bounded transactional view over the canonical semantic graph.

This stage defines:

- semantic workspaces and minimal-context retrieval;
- local short handles and persistent identities;
- semantic queries;
- transactional graph mutation;
- concurrent-agent conflict detection;
- machine-first diagnostics and deterministic repair locality;
- minimal mutation objectives;
- provisional compact wire forms;
- context accounting;
- interfaces to serialization, verification, target, optimization, artifact, and package subsystems.

This stage does **not** define a programming language, source syntax, optimizer or lowering implementation, or final wire encoding. Textual notation here is non-authoritative tooling. The canonical semantic graph remains authoritative.

## 2. Normative language

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHOULD**, **SHOULD NOT**, and **MAY** are normative.

### 2.1 Core definitions

| Term | Normative definition |
|---|---|
| **persistent identity** | Content-derived or otherwise canonical identity used in the persistent XAX object graph. Normally represented by a cryptographic hash or compact canonical reference to one. |
| **workspace** | An ephemeral AI-facing view over one base program root, selected entities, derived facts, local handles, and zero or more uncommitted transactions. |
| **workspace root** | The persistent program root against which workspace facts and transaction preconditions are interpreted. |
| **local handle** | A short workspace-scoped identifier for an entity or derived object. A local handle has no persistent meaning outside its workspace binding. |
| **entity** | A semantic object addressable by the workspace, including modules, functions, blocks, operations, values, types, constants, resources, targets, artifacts, packages, and graph fragments. |
| **use** | A semantic dependency from one entity to another, including operand use, control transfer, effect dependency, type reference, resource dependency, metadata reference, or other explicitly typed relation. |
| **query** | A read-only request for semantic or derived information. Queries MUST NOT mutate the canonical program. |
| **mutation** | A requested semantic change expressed against entities, relations, or attributes. |
| **transaction** | An ordered or dependency-constrained set of mutations with an expected base root and atomic verification/commit semantics. |
| **diagnostic** | Structured machine data describing a violated rule, failed precondition, invalid graph state, or rejected transaction. |
| **repair neighborhood** | The smallest deterministic semantic neighborhood sufficient to explain and potentially repair a diagnostic under the verifier's dependency model. |
| **compact transport** | A compact non-authoritative wire form for queries and mutations. |
| **artifact mapping** | A relation between semantic entities and emitted or derived artifacts such as object sections, machine-code ranges, relocations, debug views, test observations, or profile records. |

### 2.2 Separation of identities

A workspace MUST distinguish:

1. persistent identity;
2. workspace-local handle;
3. transaction-local temporary handle.

Persistent identities are suitable for storage, deduplication, Merkle-DAG references, synchronization, and stale-root detection. They are usually inefficient for AI context.

Workspace-local handles MUST be short, dense, and scoped to a workspace generation. A workspace MAY bind:

```text
F0 -> persistent function identity
B0 -> block within F0
N0 -> operation within B0
T0 -> type
V0 -> SSA value
```

A transaction MAY introduce temporary handles before persistent identities exist:

```text
+n0 = add.wrap ...
+n1 = ...
```

Temporary handles MUST become invalid after rollback or failed commit unless explicitly rebound by a later transaction.

Local handles MUST NOT be interpreted as canonical serialization fields.

## 3. Semantic workspace model

### 3.1 Workspace state

A workspace is conceptually:

```text
Workspace {
    id
    base_root
    generation
    bindings
    selected_entities
    cached_facts
    active_transactions
    accounting
}
```

`base_root` identifies the exact canonical program state. `generation` changes when handle bindings are invalidated or rebound; incompatible-generation handles MUST be rejected. `bindings` map handles to entities or derived objects. `cached_facts` MAY contain verifier-derived type, effect, layout, ownership, use, cost, or invalidation information and are invalid when their dependencies are stale.

### 3.2 Minimal-context principle

The workspace MUST support task-local retrieval rather than whole-program presentation.

The default retrieval rule is:

> return the smallest semantic neighborhood that completely answers the query under the declared query mode.

A query SHOULD return identifiers and compact facts before full entity bodies. Expansion is explicit. For example, `callers F3` may return only `[F8@N2, F12@N7, F91@N1]`, after which the AI expands selected call sites.

A workspace SHOULD support bounded expansion by:

- edge kind;
- direction;
- depth;
- entity count;
- semantic region;
- effect domain;
- dominance region;
- ownership/resource dependency;
- target dependency;
- diagnostic dependency;
- response budget.

If a complete answer exceeds the budget, the response MUST indicate truncation and provide a continuation mechanism without pretending completeness.

### 3.3 Deterministic views

For the same program root, query parameters, target facts, and verifier version, query results that claim determinism MUST have deterministic ordering and deterministic identity.

Presentation compression MAY vary only when it does not change semantic interpretation.

## 4. Query interface

Queries are read-only. They MAY request authoritative facts, verifier-derived facts, optimizer-derived estimates, target-derived facts, or artifact mappings. Every derived result MUST be attributable to a dependency set or versioned subsystem.

### 4.1 Core query families

| Query | Required result |
|---|---|
| `entity(x)` | Kind, persistent identity, local handle, owning region, and compact semantic summary. |
| `expand(x, fields)` | Requested semantic fields of `x`. |
| `users(x, kinds?)` | Semantic uses of `x`, classified by relation kind. |
| `operands(x)` | Direct semantic operands/dependencies of `x`. |
| `callers(f)` | Call sites that may invoke `f` under the requested resolution mode. |
| `callees(f)` | Direct or resolved callees reachable from `f` under the requested mode. |
| `type(x)` | Exact type and relevant type dependencies. |
| `effects(x)` | Effect domains, effect edges, capabilities, and waived obligations attributable to `x`. |
| `layout(t, target)` | Target-dependent size, alignment, field placement, ABI classification, and unresolved layout conditions. |
| `cost(x, target, objective)` | Target cost estimate plus cost-model identity and assumptions. |
| `invalidate(change)` | Derived facts and semantic objects that would become stale if the hypothetical change occurred. |
| `map_semantic(x, artifact)` | Artifact ranges/records attributable to semantic entity `x`. |
| `map_artifact(a, offset/range)` | Semantic entities contributing to an artifact location. |
| `root()` | Current workspace base root and canonical identity metadata. |
| `diff(a, b, scope)` | Semantic differences between roots or entities, not line differences. |
| `proof(x, rule)` | Proof status, obligations, evidence references, and dependencies for a verifier rule. |
| `neighborhood(x, selector)` | Bounded semantic neighborhood selected by typed relations. |

### 4.2 Query result requirements

A query result MUST distinguish authoritative facts, derived facts, estimates, unavailable or unknown facts, and stale facts. Target-cost estimates MUST NOT be presented as measured performance unless explicitly backed by measured profile data. Target-dependent queries MUST identify their target package. `users` results MUST preserve relation kinds.

Artifact mapping results are derived facts keyed by the exact root, target/configuration, compiler/lowering identity, and artifact identity. A mapping binding SHOULD expose a compact artifact identity that commits to those dependencies plus the artifact digest and retained exact ranges; artifact inspection MAY expose the individual dependency identities needed to audit that binding. Compiler/lowering identities are explicit versioned tooling identities and MUST NOT be inferred from human-readable diagnostic text or disassembly.

Any dependency mismatch makes the binding stale. Byte intervals are half-open `[start,end)`. Exact mappings SHOULD be recorded while emitting/lowering the artifact; tooling MUST NOT reverse-infer authoritative provenance from nearby instructions when that provenance was not retained. Semantic entities that erase or influence code non-locally MAY have no exact contiguous range and MUST then be classified unavailable/unknown.

`map_artifact` returns all exactly known contributors within the declared bounds, using generation-local semantic handles. Artifact and mapping handles are workspace-local, generation-scoped tooling and participate in read-set/staleness rules when exposed as read dependencies. The query/result contract is target-neutral: raw machine-code images and structured containers such as WebAssembly modules use the same mapping semantics, while target-specific byte layout remains derived backend data.

`proof` results are verifier-status evidence, not canonical proof artifacts. If a workspace makes a reported proof fact reusable as a transaction read dependency, it SHOULD expose a compact local proof-dependency handle while privately retaining the exact semantic subject, observed root, verifier identity/version, and required freshness scope. The handle MUST NOT be a persistent semantic identity.

Subject-scoped proof dependencies may survive unrelated commits only when the exact content-addressed subject and verifier identity remain unchanged; root-scoped dependencies invalidate on any root change. A dependency-changing commit permanently invalidates that local proof handle even if later edits restore equivalent root bytes.

### 4.3 Invalidation queries

`invalidate(change)` is advisory and read-only. It reports dependencies that would become stale under a hypothetical mutation.

Conceptually:

```text
invalidate set N3.op = mul.wrap
=> {
    semantic: [N3],
    verify: [N3, B1, F2],
    cost: [F2],
    artifacts: [A7],
    callers: []
}
```

Dependency classes MUST be machine-readable.

## 5. Transaction model

### 5.1 Atomic structure

Every mutation of the canonical program MUST occur within a transaction.

A transaction contains:

```text
Transaction {
    expected_root
    optional_read_set
    mutations
    requested_checks
    commit_policy
}
```

`expected_root` is REQUIRED for canonical commit.

A workspace MAY use a compact generation-scoped local root handle as a transport abbreviation for `expected_root`. The handle is not semantic identity. Its generation/freshness scope MUST be checked again at the final atomic comparison, so an intervening change followed by restoration of identical root bytes does not revive a stale handle.

The canonical commit sequence is:

```text
open(base_root)
-> apply mutations to private candidate state
-> validate mutation preconditions
-> verify required invariants
-> derive new persistent objects
-> compute candidate root
-> atomically compare expected_root
-> commit candidate root
```

The same sequence as a diagram:

```mermaid
flowchart TD
  A["open(base_root)"] --> B["apply mutations to private candidate state"] --> C["validate mutation preconditions"] --> D["verify required invariants"] --> E["derive new persistent objects"] --> F["compute candidate root"] --> G["atomically compare expected_root"] --> H["commit candidate root"]
  G -->|"expected root is stale"| X["canonical commit fails; mutations not partially applied"]
```

If the expected root is stale, canonical commit MUST fail without partially applying mutations.

### 5.2 Mutation operations

The semantic mutation vocabulary MUST include the following operations. Exact binary opcodes remain implementation-defined.

| Operation | Semantics |
|---|---|
| `insert` | Create a new entity in a specified semantic container or relation position. |
| `delete` | Remove an entity if all required uses, ownership obligations, control obligations, and container invariants remain valid or are changed in the same transaction. |
| `replace` | Replace one entity or value with another under explicitly checked compatibility rules. |
| `connect` | Create a typed semantic relation or edge. |
| `disconnect` | Remove a typed semantic relation or edge. |
| `set` | Change a mutable semantic attribute of an entity in candidate state. |
| `move` | Change containment or permitted ordering without silently changing dependencies. |
| `specialize` | Request semantic specialization under explicit compile-time arguments or conditions, producing candidate specialized entities. |
| `verify` | Run requested verifier scopes/checks against candidate state without committing. |
| `commit` | Atomically publish candidate state if all required preconditions and verification rules succeed. |
| `rollback` | Discard the uncommitted candidate state and all transaction-local handles. |

Candidate-only `verify` is a workspace service boundary, not an alternate source representation. The bootstrap service may return a generation-scoped local handle such as `C0.0` only after the private candidate passes the same root/read/local-precondition checks and ordinary verifier used before commit. The response exposes verification/accounting facts, not candidate CIDs. Canonical root/generation remain unchanged, and transaction-local inserted-result identities remain private to candidate construction.

`rollback(C...)` discards that private state only; repeated/unknown rollback is a structured candidate-handle failure. Any successful canonical commit invalidates outstanding candidate handles instead of rebasing them implicitly. Candidate verification MUST reject stale ordinary/proof/artifact dependencies and MUST NOT refresh them.

`move` MUST NOT imply data-flow, control-flow, ownership, or effect rewiring unless those relations are explicitly included in the transaction or are defined as deterministic consequences of the moved container relation.

For graph nodes, a bootstrap `move` may use an exact source block/node precondition plus an existing destination node as an insert-before anchor with exact block/node coordinates. Source or anchor drift is a containment conflict. Surviving graph-local value references are remapped by producer identity when node numbering changes; they are not left pointing at the old numeric position. Same-block pure-node move legality after remapping is decided by the ordinary verifier, so a reorder that places a use before its producer is rejected as SSA dominance failure with no publication.

Self-anchor and unsupported cross-function/cross-block moves reject before publication. Typed carriers such as `MovePureNode` are tooling data only.

`replace` MUST specify what relation class is replaced when ambiguity exists. Replacing a value use is not the same operation as replacing an operation entity. A value-use replacement carries the containing operation, operand position, expected old value reference, and replacement value reference; mismatch of the old relation is a relation conflict, while an incompatible replacement is rejected by ordinary semantic verification. Bootstrap host-language structures used to carry this request are tooling only, not an authoritative mutation syntax.

`delete` MUST carry an exact containment precondition for the entity being removed. A graph-node deletion rejects as a containment conflict if the expected block/node relation no longer matches, and rejects as a delete/use conflict if a surviving operand, terminator value, or control-edge argument still references a produced value. Any node-index renumbering caused by deletion is a deterministic representation update, not an implicit semantic rewiring. The candidate is verified before publication. Bootstrap carriers such as a typed `DeleteNode` structure are tooling only.

`insert` MUST identify an exact semantic container/relation position and carry enough local precondition data to detect position drift before publication. A bootstrap graph insertion may use an existing node handle as an insert-before anchor plus expected block/node coordinates. Node-index changes caused by insertion are deterministic representation remapping, not hidden rewiring. When a later mutation in the same transaction consumes the new result before persistent identity exists, it uses a transaction-local temporary handle/reference; that temporary identity is discarded at commit/rollback and never becomes XAX source.

The candidate is verified normally after all transaction-local references are resolved. Bootstrap carriers such as typed `InsertPureNode` / `TransactionValueRef` structures are tooling only. An inserted node's result type MAY be named structurally (`bits<N>`) instead of by a bound handle: the canonical bits type is fully determined by its width, so the edit stays exact even when the store does not yet hold that type (ADR-255).

For a block-terminator edge argument, `disconnect` identifies the containing block, edge index, argument index, and exact expected old value relation. `connect` identifies the same relation position plus the new graph-local or transaction-local value. Drift in the containing block/edge position is a containment conflict; argument-index or expected-old-value drift is a relation conflict. A disconnect that would leave the completed candidate invalid does not publish.

A same-transaction disconnect+connect is applied only to private candidate state, after which the ordinary graph verifier decides branch-argument type/arity and SSA-dominance legality. Bootstrap carriers such as `DisconnectEdgeArgument` / `ConnectEdgeArgument` are typed tooling data, not XAX source or a permanent edit DSL.

`specialize` MUST not be a textual macro substitution. It is semantic construction and compile-time evaluation using XAX semantics.

The M6 bootstrap MAY expose a narrower tooling-only specialization request before the general compile-time evaluator exists: clone one already verified standalone straight-line pure function under explicit constant parameter arguments, verify the clone through the ordinary semantic verifier, and publish it without changing the source or callers. This is implementation evidence for the workspace transaction boundary, not META conformance or a second specialization language.

### 5.3 Mutation preconditions

Mutations MAY carry local preconditions such as:

```text
set N0.op = mul.wrap
if N0.op == add.wrap
if type(N0.result) == T4
```

Local preconditions reduce accidental edits and enable conflict detection below whole-root granularity. If a transaction declares a semantic read set, commit MUST fail when any read-set dependency changes incompatibly.

Proof-dependency reads are validated separately from ordinary entity handles. A stale proof read MUST produce a proof-dependency conflict rather than a generic missing/stale-handle conflict. Proof reads MUST be rechecked at final atomic publication so an intervening dependency change followed by root-byte restoration cannot revive an invalidated local proof handle. A currently valid proof dependency may be consumed by a transaction that changes its subject; after publication, that old dependency is no longer reusable unless its required subject/verifier dependencies were provably preserved.

### 5.4 Verification policy

A transaction MUST NOT commit a candidate graph that violates canonical XAX invariants.

A transaction MAY request stronger checks than the minimum commit rules, including whole-function, ownership/resource, effect, target-legality, compile-time determinism, equivalence, cost-regression, or artifact-regeneration checks. Failed verification produces diagnostics and leaves the canonical root unchanged.

## 6. Concurrent AI agents and conflict detection

Concurrent agents MUST NOT resolve conflicts by line-based merge because no normative source lines exist.

Conflict detection operates on semantic entities, relations, attributes, and dependency assumptions.

### 6.1 Conflict classes

At minimum, the transaction system MUST distinguish:

| Conflict | Example |
|---|---|
| identity/root conflict | transaction expected root `R1`, canonical root is `R2` |
| attribute conflict | two agents change `N0.op` incompatibly |
| relation conflict | one agent disconnects an edge another assumes |
| delete/use conflict | one agent deletes an entity another newly references |
| containment conflict | incompatible moves of the same entity |
| proof dependency conflict | a proof relied on a fact changed by another commit |
| artifact dependency conflict | a requested artifact mapping is stale after semantic change |

Changes to disjoint entities SHOULD be mergeable when dependency analysis proves they do not invalidate each other's assumptions.

### 6.2 Semantic rebase

After a stale-root failure, tooling MAY offer semantic rebase. Rebase is not blind replay.

For each mutation, rebase MUST confirm that the target still exists, relevant attributes/relations and read-set assumptions remain compatible, handles can be rebound deterministically, and local preconditions still hold. Otherwise it MUST return a structured conflict diagnostic.

## 7. Machine-first diagnostics

Diagnostics are structured program data. Natural-language explanation is optional presentation generated for humans and is not required by the AI protocol.

### 7.1 Diagnostic schema

Every verifier or transaction diagnostic SHOULD use the following core shape:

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

`code`, `entity`, `rule`, `expected`, `actual`, `dependencies`, and `repair_neighborhood` are required. Optional fields MAY include candidate repairs, proof traces, target identity, transaction operation index, or artifact mapping.

### 7.2 Deterministic repair locality

For the same candidate graph, verifier version, target package, and rule configuration, the core repair neighborhood MUST be deterministic.

Repair neighborhoods SHOULD follow typed dependency relations and include only what is needed to establish the rule, expose conflicting requirements, identify valid repair boundaries, and support bounded expansion. Diagnostics MUST NOT dump whole functions or modules merely because a failure occurs within them.

### 7.3 Example

Diagnostic notation is provisional:

```text
D17 {
  code: E_TYPE_OPERAND
  entity: N4
  rule: add.same_width
  expected: bits<64>
  actual: bits<32>
  dependencies: [N4.arg1=V8, type(V8)=T2]
  repair: [N4, V8, T2, users(V8)]
}
```

This notation is a tooling view, not XAX source.

## 8. Minimal mutation protocol

### 8.1 Objective

The protocol is judged by verified semantic changes. A change is complete when its transaction commits; the traffic it needs SHOULD include only:

- query input;
- query output;
- mutation request;
- diagnostics;
- repair queries;
- repaired mutation;
- verification response;
- commit response.

A shorter packet that causes more invalid transactions can be worse than a slightly larger packet that completes in one pass.

### 8.2 Minimal execution policy

An AI-facing XAX implementation MUST NOT require a client to reproduce any semantic fact that is uniquely reconstructible from the current workspace state, declared query or transaction mode, or previously bound protocol state. Exact semantics and successful verification come first.

The AI-facing protocol SHOULD:

- treat workspace state and semantic query results as authoritative;
- request only the smallest semantic neighborhood required to determine an exact valid change;
- emit only information that is not uniquely derivable from shared state;
- express the smallest exact mutation set that satisfies the requested semantic change;
- omit unchanged semantics, repeated context, redundant framing, natural-language explanation, formatting, and success text unless explicitly required;
- avoid exploratory queries when the required mutation is already determined exactly;
- after rejection, consume only the diagnostic and repair neighborhood needed to produce the correcting mutation;
- prefer a slightly larger one-pass representation over a smaller representation that measurably increases invalid generations or repair turns.

Workspace roots, generations, targets, handle bindings, types, proofs, transaction defaults, and other protocol facts MAY be bound out of band and omitted from client traffic when they are unambiguous and freshness requirements remain enforceable. Such omission MUST NOT weaken stale-root detection, transaction preconditions, verification, conflict detection, or canonical commit semantics.

When a query mode, transaction mode, or constrained decoder uniquely determines a field, that field SHOULD be omitted. When the mutation kind and target entity are uniquely bound, the client MAY emit only the remaining semantic value or values required to distinguish the intended mutation.

This policy optimizes semantic information transfer rather than textual brevity. Any elision that introduces ambiguity, changes semantics, or prevents deterministic decoding loses to the more explicit representation.

### 8.3 Compact transport

A compact transport carries queries and mutations. No textual alphabet is normatively preferred.

A candidate transport may look like:

```text
q users N3 kind=value
m set N7 op mul.wrap
v txn
c
```

or a denser framed representation:

```text
Q|U|N3|V
M|S|N7|op|mul.wrap
V
C
```

These shapes are **provisional**.

A compact transport MUST be unambiguous, deterministically framed, versioned, and independent of whitespace; it MUST preserve semantic field boundaries, distinguish handles/literals/persistent identities, reject unknown mandatory elements, and remain non-source tooling.

### 8.4 Selection rules

Candidate transports SHOULD be compared on completion rate, invalid packet and transaction rates, repair turns, semantic entities transmitted, protocol overhead, and packet bytes. Tests SHOULD cover creation, literal/operation/control-flow edits, type and ownership/effect repair, targeted optimization, and stale-root recovery.

## 9. Context and accounting

Every workspace SHOULD maintain machine-readable accounting:

```text
Accounting {
    semantic_entities_in
    semantic_entities_out
    query_count
    mutation_count
    rejected_transactions
    repair_rounds
    committed_changes
}
```

Accounting data is operational telemetry, not program semantics.

For benchmarkability, tooling SHOULD separately record protocol bytes, artifact bytes, semantic and diagnostic entities, verifier work, and target-cost query work.

Workspace servers SHOULD support response budgets. The current bootstrap workspace supports an exact serialized response-byte budget as a transport control: paginated queries deterministically shrink to the largest positive-progress prefix that fits and return continuation; non-paginated responses or pages too small to make progress fail with `XAX.WORKSPACE.RESPONSE_BUDGET`. Budget failure publishes no new local handles and charges no unreturned query-response bytes.

## 10. Interfaces with other XAX subsystems

### 10.1 Canonical semantic graph

The workspace operates on the canonical graph and does not redefine operation, SSA, control, effect, or ownership semantics.

### 10.2 Canonical serialization and Merkle DAG

Persistent identities, expected roots, object reuse, and commit results depend on canonical serialization and content addressing. Short handles MUST resolve to canonical identities at commit.

### 10.3 Types, values, constants, and layout

Type and layout queries depend on the canonical type/value model. Target-sensitive layout MUST identify the target package used.

### 10.4 Memory, ownership, resources, effects, and errors

Mutation verification depends on explicit provenance, ownership, resource, effect, and error/control semantics. Violations MUST be exposed as structured dependencies.

### 10.5 Compile-time execution and specialization

`specialize` invokes the compile-time semantic machinery. The workspace is only the control surface; it is not a separate macro or template language.

### 10.6 Target packages and cost models

`layout`, target-legality, and `cost` queries depend on versioned target packages. Cost queries are estimates unless explicitly backed by measured profile data.

### 10.7 Compiler, optimizer, and artifacts

Optimization and lowering MAY expose queryable derived facts, but these do not replace canonical semantics. Artifact mapping connects canonical semantic entities to generated outputs without making emitted code authoritative source.

### 10.8 Packages and build configuration

Workspace queries MAY traverse package/module identities and build-semantic objects. Package/build data remains XAX semantic data, not an external JSON/YAML/TOML protocol language.

## 11. Invariants

The AI protocol MUST preserve all of the following:

1. **Meaning is source.** Tooling notation is never authoritative XAX source.
2. **No mandatory whole-program context.** Local tasks are serviced by bounded semantic retrieval.
3. **No hash burden on normal AI context.** Persistent identities may be hidden behind workspace-local handles.
4. **No hidden mutation.** Every canonical change occurs in a transaction.
5. **No partial commit.** A failed transaction leaves the canonical root unchanged.
6. **Stale-root detection is mandatory.** A transaction cannot silently commit against an unexpected base.
7. **Semantic conflicts are first-class.** Conflict detection is entity/relation/dependency based, not line based.
8. **Diagnostics are data.** Natural-language explanation is optional.
9. **Repair locality is deterministic under fixed inputs.**
10. **Derived facts identify dependencies or subsystem versions.**
11. **Target-dependent facts identify the relevant target package.**
12. **Compact notation is tooling, not a second maintained language.**
13. **No protocol feature may introduce hidden allocation, synchronization, ownership transfer, exception edges, or runtime behavior into program semantics.**

## 12. Rejected alternatives

| Alternative | Rejection reason |
|---|---|
| Regenerate entire `.xax` artifacts for each edit | Defeats locality, retransmits unchanged semantics, and weakens conflict isolation. |
| Present persistent cryptographic hashes directly for every reference | Wastes model context and increases generation error without adding semantic value for local tasks. |
| Make a human-readable dump editable source | Creates a second programming language, reintroduces parsing/source-preservation obligations, and violates meaning-is-source. |
| Line-based diff and merge | Lines are non-normative and do not capture semantic dependencies or graph conflicts. |
| Unconditional last-writer-wins mutation | Can silently invalidate proof assumptions, ownership relations, control edges, or concurrent work. |
| English-first compiler diagnostics | Loses machine precision, and makes deterministic repair-neighborhood extraction harder. |
| Automatically transmit whole functions after every diagnostic | Violates minimal-context retrieval and can scale model context with repository size. |
| Treat byte size as the primary protocol metric | Small byte streams may increase invalid generations or repair turns. |
| Encode target costs as semantic truth | Costs are model- and target-dependent estimates or measurements, not core program meaning. |

## 13. Open issues

Only implementation evidence can settle the following:

Each item names the register record that tracks it, with that record's status on 2026-11-24; [`XAX_OPEN_ISSUES.md`](../XAX_OPEN_ISSUES.md) is authoritative, and a `CLOSED` record supersedes the word "open" here.

### 13.1 Handle namespace shape

Register: [OI-01](../XAX_OPEN_ISSUES.md#oi-01--ai-token-vocabulary-fallback-framing-and-handle-namespace), `OPEN`.

It is not yet fixed whether handles should use typed namespaces such as `F3`, `N7`, `T2`, or a single dense integer namespace with out-of-band kind information. Error rate must decide.

### 13.2 Transport framing

Register: [OI-01](../XAX_OPEN_ISSUES.md#oi-01--ai-token-vocabulary-fallback-framing-and-handle-namespace), `OPEN`.

Textual separators, binary framing, or compact CBOR-like structures remain candidates.

### 13.3 Repair-neighborhood minimization cost

Register: [OI-28](../XAX_OPEN_ISSUES.md#oi-28--diagnostic-payload-and-repair-neighborhood-minimum), `OPEN`.

The verifier must determine whether computing a strictly minimal repair neighborhood is worth its cost. A deterministic near-minimal neighborhood may be preferable if it reduces verifier cost without increasing repair turns.

### 13.4 Semantic rebase granularity

Register: [OI-64](../XAX_OPEN_ISSUES.md#oi-64--semantic-rebase-granularity-for-concurrent-agents), `OPEN`.

The correct balance between whole-root compare-and-swap, entity-level preconditions, and explicit read-set validation requires implementation experience with concurrent AI agents.

No other unresolved issue in this stage justifies weakening the invariants above.

## 14. Falsification criteria

This design should be reconsidered if implementation and benchmarking show any of the following:

1. Minimal semantic queries repeatedly require near-whole-program expansion for ordinary local edits, making repository size strongly correlate with context size.
2. Short local handles produce materially more reference mistakes than persistent identifiers.
3. Transactional semantic edits require more repair rounds than regenerating a compact source-like representation for representative workloads.
4. Structured diagnostics plus repair neighborhoods do not reduce repair turns relative to concise natural-language diagnostics.
5. Deterministic repair neighborhoods are consistently too large or too expensive to compute to justify their protocol value.
6. Entity/relation-level conflict detection fails to permit useful concurrent AI work beyond what whole-root serialization already provides.
7. Semantic rebase causes unacceptable silent misapplication risk even with explicit preconditions and read sets.
8. The best compact transport is so syntax-dependent that it effectively requires maintaining a second programming language and parser ecosystem.
9. Query and mutation protocol overhead dominates compiler/verifier work for small edits to the point that direct artifact regeneration is measurably superior.
10. Artifact/source mapping cannot remain deterministic enough to support targeted diagnostics, optimization feedback, and emitted-code inspection.

The architecture remains valid only if the workspace enables precise local reasoning, transactions prevent partial or stale mutation, diagnostics support machine repair, and measured protocol cost materially benefits from semantic locality.

## 15. Snapshot-bound local mutation adapter (ADR-186)

When every node in a projected function has the same single result type, the
view declares `node results=(TYPE)` once for that function and omits repeated
node result annotations. Function signatures and block parameter types remain
explicit. Mixed result types, zero-result nodes and multiple results retain
their exact per-node result lists. This is a lossless tooling view; canonical
types, transaction preconditions and verification are unchanged.

`session.bind(verb, node)` MAY bind a caller-selected mutation kind and exposed
node before requesting model output. It returns help for the remaining fields;
`session.commit_bound(response)` accepts those fields or an ordinary full command
whose kind and resolved target exactly match the binding, and expands them
through the ordinary exact transaction parser. Supported bindings are constant
and operation setters, operand replacement, movement, and edge-argument
replacement. No replacement value, operand, destination, or edge index is
selected by the binding adapter. Mutations with no remaining fields are not
offered as model requests in this mode.

Binding MUST retain the queried snapshot and target identity. A full command
with a different kind or target MUST reject. Extra commands,
wrong field counts, unexposed targets, and alias changes MUST reject. Stale
generations, including identical restored roots, MUST reject through ordinary
commit. A client may explicitly bind a fresh session only after reporting the
conflict and returning fresh context. The adapter has no benchmark task identity
or expected target; this is the out-of-band field elision allowed by §8.2.

An established binding MUST NOT be retargeted or change mutation kind while
awaiting a response. Repeating the identical binding is permitted; a different
binding requires a new session. `view(bound=True)` MAY expose only the selected
node's old value/operation and integer width for bound constant/arithmetic
setters: all operands, uses and other nodes remain immutable under that bound
request. Operand, movement and edge requests retain their full selected view
because the model must choose among exposed values or destinations. Every view
continues to read the captured snapshot, never a newer canonical root.

After reporting a rejected bound request, clients MAY query a fresh local
session and request the established full-batch carrier for repair. If field-only movement
requests cause more repairs, clients SHOULD retain the ordinary movement batch
rather than requiring redundant format repair. No parser may guess a different
mutation kind, target or replacement value to make a response pass.

`compiler/reference/xax_local_protocol.py` supplies `LocalMutationSession` for ordinary
workspaces. A session MUST be constructed from the same queried generation as
the supplied model view. It retains that snapshot and expands omitted old
operation, constant, operand, and containment preconditions from it. Submission
MUST NOT refresh the snapshot implicitly. Commit uses the existing transaction
verifier and final generation check, including rejection after an intervening
change restores identical root bytes.

The semicolon-separated command batch is a compact transport, never semantic
source. Aliases abbreviate exposed handles only. `N` used as a value means
result zero; other results require an exposed value handle. `@I` denotes an
existing transaction-local insertion result. Cross-function value references,
unexposed handles, malformed batches, and incomplete bounded function queries
MUST reject. Multiple mutations publish together or do not publish.

`LocalMutationSession.for_function(workspace, function_cid, limit=64)` binds a
selected function's nodes and parameters with dense local aliases; it rejects
truncation. `session.commit(command)` submits the batch without a separate
candidate verification round trip. External behavioral checks remain required
when a task needs more than semantic verification. Neither the session nor its
aliases constitute a canonical program or a benchmark-specific operation.

Optional intent roles (for example, a caller's names for two values) MAY bind
to exposed handles through ordinary session aliases. A model view that uses
such roles in its intent MUST supply those bindings explicitly rather than
expecting the model to infer them from numeric values. All handles in a batch
refer to the pre-batch snapshot; insertion does not change their meaning.
`BATCH_HELP` exposes this rule and `@ID` insertion-result addressing to clients.

A client MAY treat the model's final response as a mutation request and call
the bound session's `commit` itself. Successful host verification requires no
additional model acknowledgement. On failure the client MUST retain the failed
request, return the diagnostic and required repair neighborhood, and
obtain a new request. A stale snapshot MUST be rejected before any refresh;
refreshing is a separate query bound to a new session. This interaction is
ordinary tooling, available independently of benchmark tasks.

`session.view()` projects exposed functions from the captured snapshot,
including parameter/result types, nodes, operands, attributes, and control
edges. It rejects an incomplete node projection. Request-local result aliases
such as `N0.R1` abbreviate exposed results, including effect values.

For empty-program construction, `construct_program(request, limit=64)` decodes
a bounded construction-tool request into one verified straight-line integer
function and its canonical store. `parameters` and `returns` contain bit
widths; `nodes` contain ordinary operation/result-type/operand constructor
arguments; `return` contains result references. Parameter aliases `P0...` and
prior node-result aliases `@0...` are request-local and are erased before
semantic identity. This is a transport adapter over `GraphBuilder`, not an
alternative source language or a task-aware function template. Unknown values,
invalid types, malformed requests and verifier failures MUST reject before a
canonical store is returned.

General construction uses the `xax-construct-v1` carrier (`xax_construct.construct`,
ADR-210): one request carries type aliases, multi-block functions (block
parameters, nodes with attributes and platform or function entities, `ret`/`br`/
`cbr` ends), and a package with named build entries. It returns a verified build
snapshot store. Value names (`p0`, `n3.r1`, `B0.n1`) are request-local and erased.
The request is a transport record: once the store exists it is authoritative, and
every later change is a workspace transaction on it, never a re-sent request.

The carrier also names the `linux-x86_64-startup-v1` reads as `linux.startup.<name>`
entities (`argc`, `arg_length`, `arg_copy`, `envc`, `env_length`, `env_copy`,
`auxv_value`; ADR-223). They are valid only in the process entry function, so a
build of a program that reads them elsewhere rejects (`LINUX-STARTUP-PROCESS-ENTRY`).
With `"platform": "windows-x86_64"` (contract minor 4, ADR-252) the carrier builds an
`x86_64-windows-pe-v1` PE32+ executable and names kernel32 contracts as `win32.<name>`
(`read_file`/`write_file` over heap views, `exit_process`, `virtual_alloc`,
`{"win32.virtual_free_view": [TYPE, EXTENT]}`); it has no startup reads.
With `"platform": "linux-aarch64"` (contract minor 7, ADR-258) it builds an
`aarch64-linux-elf-exec-v1` static image from the same `linux.` names (resolved in
`linux_aarch64_api`); it has no startup reads.
With `"platform": "jvm"` (contract minor 6, ADR-257) it builds an executable JAR for
`jvm-classfile-memory` and names `xax_jvm.jvm_memory_api` as `jvm.<name>` (`read`, `write`,
`mmap_anonymous`, `exit_group`, `{"jvm.munmap_view": [TYPE, EXTENT]}`); the process entry returns
only proof values, and it has no startup reads.
Integrations depend on the carrier through `xax-host-contract-v1` (`xax_contract`,
ADR-225), not on the distribution version.
A host MAY call `xax_native.prepare(parallel=True)` (contract minor 3, ADR-250)
before its first verification: it lowers every missing XAX-hosted component image
and verified-store record into the image cache, in child processes, and returns
per-component status and timings. It is tooling: no store, CID or artifact changes.

An atomic batch MAY delete an entire dead dependency chain of supported pure
nodes. Uses inside that same deletion set do not survive publication. Any use
in a surviving node, terminator or control edge MUST still reject deletion;
each deleted operation remains subject to the ordinary purity checks.

`session.instructions()` advertises transport carriers from the exposed node
operations, types and control edges. It contains no task identity or expected
edit. Clients SHOULD send this applicable schema instead of retransmitting
unrelated mutation forms for every local request.

The edit grammar is also available as shared context (ADR-200).
`edit_grammar(compact=...)` is the complete carrier grammar. It is a pure
function of the protocol version, with no snapshot, task, generation or handle,
and `edit_grammar_id(compact=...)` is its content identity. A client SHOULD
send the grammar once per conversation or session as shared context (system
instructions, a cached prefix or a tool description) and then call
`session.instructions(shared=ID)`, which returns no per-request help. An ID
that does not match the session's current grammar MUST reject; the session
never silently falls back or mixes grammars. Holding the shared grammar changes
no acceptance rule: every carrier still checks exposure, the snapshot
generation, exact old fields and verification, and a form that does not apply
to the shown handles rejects with the ordinary diagnostic. Every form that
`instructions()` advertises for a neighborhood is covered by the shared grammar.

An exposed node alias `N0...` MAY omit its `N` prefix when the carrier field
expects a node or node-result value. Resolution is through the session's
existing `N` alias, never through a new global index; parameter aliases retain
`P`. Type and function fields MAY likewise omit `T` or `F` when the corresponding
alias or exposed handle is already bound. Field kinds make this resolution
unambiguous; it never constructs a type or selects an unexposed function.
This shorthand preserves the
same generation, exposure and function-ownership checks.

`view(functions=(...))` selects an already exposed function subset; an
unexposed function or ambiguous projected function alias MUST reject.
`diagnostic_view` returns the actual verifier code, rule, expected/actual facts
and repair neighborhood using exposed local identities where available.

Normal setters MAY reconstruct unique old fields from the captured snapshot:
`set-edge ANCHOR EDGE_INDEX ARG_INDEX VALUE` expands to the exact matching
disconnect/connect pair; the projection supplies a source-block anchor and
zero-based indices. `set-type NODE NEW_TYPE` requires one result; its indexed
variant requires an explicit result index. `set-signature FUNCTION PARAM_TYPES
RETURN_TYPES` derives the old interface. The ordinary carriers still check all
old attributes and the final generation. `edge0`, `arg0`, and `R0` MAY abbreviate
the corresponding integer-index fields; they never select unexposed state.

`prune-dead NODE` requires an unused supported pure root and computes its dead
pure dependency closure within the exposed function neighborhood. Dependencies
with any surviving use or effect MUST remain. Expansion uses ordinary exact
deletions; missing exposure, malformed requests, stale generations or verifier
rejection MUST publish nothing. This is deterministic construction of existing
mutations, not a task-aware optimization template.

Resource and effect types in a projection MUST identify their forms and
contracts sufficiently to distinguish resource values from effect values;
opaque type labels alone are inadequate for a resource-flow repair.

Ordinary sessions accept compact verb aliases: `const` = `set-constant`,
`op` = `set-op`, `operand` = `replace-operand`, `edge` = `set-edge`,
`type` = `set-type`, `sig` = `set-signature`, and `prune` = `prune-dead`.
Arguments and all exact snapshot preconditions are identical. These are
tool-transport aliases, erased before transaction verification; they introduce
no new semantic operation. `instructions()` advertises the compact forms by
default; `instructions(compact=False)` advertises the accepted long forms.
Applicable help SHOULD state result-index notation for multi-result nodes
and omit redundant optional spelling rules. A rejected pending request is
not applied to the projected snapshot.

## 16. The native workspace (ADR-360)

The production compiler (`xaxc`, an XAX program) is the workspace; no Python runs. Store files are the state and a
store's root CID is its freshness token. `edit` takes four kinds of input in its second argument:

```text
xaxc edit <store> <selector>     <view text>   an empty file lists the functions; F<n> shows one
xaxc edit <store> <batch>        <candidate>   R <root CID>, F<n>, then edits: the store they make
xaxc edit <store> <record>       <text>        any command's rejection record, as text
xaxc edit <store> <edit record>  <candidate>   an XAXEDIT1 record (``xax_selfhost_edit.edit_record``)
xaxc verify <candidate> <record>               publish a candidate only when this exits 0
```

The input is recognized by its first bytes: `XAXEDIT1` is an edit record, a first word that is a diagnostic string
tag is a rejection record, text whose first word is `R` is a batch, and any other text is a selector. Exit status 0 is
success, 1 a rejection (the output is then a diagnostic record), 2 a decline and 3 a usage or I/O failure. The
workspace adds no command of its own: the driver's function is at the general backend's values-per-function limit.

**View.** The first line is `R <root CID>`. An empty selector lists `F<n> <CID>` for every function in store order
(`group-member` marks a recursion group's member, which has no graph of its own). Selector `artifact` gives the same
list and then, when the root is a `BUILD` request, one line `artifact <KIND>` for each artifact it asks for
([ADR-517](../XAX_DECISIONS.md#adr-517--one-batch-turns-an-executable-store-into-a-windows-dll-artifact-kind-issue-472-release-0060-2026-12-23)).
Selector `F<n>` shows one function:

```text
R 50e526e2...
F3 9f0c...
(T0,T1)->(T0)
B0(P0:T0,P1:T1)
N0 constant 7 -> T0
N1 add.wrap P0 N0 -> T0
N2 call.direct entity=F5 N1 -> T0
ret N2
T0 bits64
T1 form3 ea03b9...
```

`N<i>` are the function's nodes in block order, `P<i>` its block parameters in block order, and `T<i>` its types in
order of first appearance (signature, then block parameters and node results). `N<i>.R<k>` is a node's result `k`.
A line `entry B<n>` after the signature names the entry block when it is not `B0`. A node line gives the operation, a constant's value or the entity (`F<n>`, or a CID), the operands, `-> ` the result
types, and `[..]` the attributes; terminators are `br`, `cbr`, `ret` and `trap`. The view is tooling output, not
source; the handles are only valid with the root CID they came with.

**Batches.** A batch names the root and the function, then edits, separated by `;` or white space:

```text
R <root CID>
F<n>
const N V                set-constant: a constant node's value
op N add.wrap|sub.wrap|mul.wrap
operand N K VALUE        replace-operand
delete N
insert-constant N ID V   a constant before node N, typed as N's single result; @ID names it in this batch
edge N E A VALUE         set-edge: argument A of edge E of N's block
type N T | type N K T    set-type: a node result's type
```

**Definitions (N0, ADR-367).** Two more batch forms build and install whole functions:

```text
define @name             a function in exactly the form the view prints it, from its signature line
(T0)->(T0)               (no R/F header lines), then a line `end`
B0(P0:T0)
N0 constant 2 -> T0
N1 mul.wrap P0 N0 -> T0
br B1(N1)
B1(P1:T0)
N2 call.direct entity=@other P1 -> T0
ret N2
T0 bits32
end
replace F<n> @name       every object of the store that refers to F<n> refers to @name's function instead
replace <CID> @name      the same for a TARGET (kind 6) or type (kind 4) object the store holds, @name its definition
member @name             the store's module gains @name's object as a reference (ADR-481)
member <CID>             the same for an object the store holds
```

`member` (ledger 0056, ADR-481) adds a module member that nothing has to call, for example a foreign declaration that
only one target's build imports: `define @d` / `object 6 0x<body>` / `end`, then `member @d`. The store must hold
exactly one module, and a `<CID>` operand must name an object it holds; otherwise the batch rejects
`WORKSPACE-BATCH-MEMBER`. The line becomes the edit record's MEMBER mutation (kind 10: the module's CID, then the
member's CID or supplied index), and the engine rebuilds the module and the program root as for `replace`. A member the
module already has changes nothing. A record whose MEMBER names an owner the store does not hold rejects
`WORKSPACE-HANDLE-GENERATION`, and one that is not a module `EDIT-MEMBER-OWNER`; a member that is neither held nor
supplied rejects `EDIT-REFERENCE-TARGET`. `verify` decides whether the member's kind belongs in a module.

The second `replace` form (issue #135, ledger 0042, ADR-416) swaps a carrier natively, for example a libxposed module's
v1 carrier for a v3 one: `define @c` / `object 6 0x<new body>` / `end`, then `replace <old carrier's CID> @c`; the
engine rebuilds the module and its ancestors as for a function. A 64-character operand is always read as a CID. One that
is not a TARGET the store holds rejects `WORKSPACE-BATCH-REPLACE`. The new object's kind is not checked: `verify`
decides whether the edited store holds. Since ledger 0044 (ADR-432) a type object is replaced the same way, so one
batch can change a type in every signature and graph that names it: `define @t` / `object 4 0x<body>` / `end`, then
`replace <old type's CID> @t`.

A definition whose body is the single line `object <kind> 0x<body>` (ledger 0012) supplies a canonical object with no
references, of that kind and body, instead of a function; `@name` then names it as an entity, for example a foreign
declaration a redefined function calls with `call.foreign entity=@name`. An object equal to one the store holds is
that object. Since ledger 0015 the line may go on with the object's references as space-separated 64-digit CIDs, in
canonical order: `object 2 0x0201000304 70bc…` is a stack `ptr<bits32>`. Each names an object the store holds or one
the batch supplied earlier, and a type line or entity names a supplied object by its CID the same way.
Floats are written this way (issue #95): `object 4 0x0701` is `float<binary32>` (`0x0702` binary64), named in a type
line as `T1 form7 3fbb0e67…`; a float constant is `0x` and its IEEE bytes (`constant 0x40000000 -> T1` is 2.0); and a JVM
member with a float descriptor is its `object 6` foreign declaration. `tests/test_native_float_authoring.py` builds both
on the JVM.

An entity is `F<n>`, a 64-digit CID, or `@<name>` defined earlier in the same batch; a constant's value is decimal for a
`bits` type, else `0x` and all its bytes, most significant first; `trap` is followed by `0x` and the payload's bytes. Hex digits
may be written in either case (issue #136, ledger 0040: `0x3FF0` and `0x3ff0` are the same bytes). Since
ledger 0041 the CIDs of `entity=`, type and `R` lines may be too, except that `entity=F…` reads as a function handle,
so a CID that starts with `f` is written in lowercase there.
Every constant, any `bits` type the store lacks, the graph and the function become objects the record supplies; a
reference to another of them is its supplied index, which the engine resolves, and a graph's or function's references
are put in canonical order by the engine. A supplied object that names a store object the same batch rebuilds (a
defined function calling a function whose type a `replace <CID>` changes) names its new version (ledger 0044,
ADR-432); a rebuilt object nothing reaches any more is left out. A batch holds at most 4,096 mutations (one per
replaced reference). A signature change redefines the callers in the same batch. Functions inside a
recursion group are not rebuilt yet (`WORKSPACE-RECURSION-REBUILD`). Any function's view given back this way makes the
same store.

`define` blocks may stand in any order, except that `entity=@name` names a definition earlier in the batch (ledger 0060,
ADR-432 amendment 1). When a definition or a rebuild can never be written because each waits for another (a replacement
that calls a function rebuilt to call it, or a record that makes two store objects name each other), the edit rejects
`XAX.WORKSPACE.RELATION_CONFLICT`, `EDIT-DEPENDENCY-CYCLE`, and writes no candidate. One case rejects without a cycle in
the finished store: a replaced function that calls another replaced one is still rebuilt, and a replacement that calls a
caller of it waits for that rebuild. Replace the calling function in an earlier batch.

A value is `P<i>`, `N<i>`, `N<i>.R<k>` or `@<id>` (`.R<k>`). Every old operation, value, operand, edge argument
and type a mutation's preconditions need is read from the store, as `LocalMutationSession` does; the translated
transaction is an edit record, applied by the same engine, so a stale root rejects
(`WORKSPACE-EXPECTED-ROOT`) and the mutation preconditions are the workspace's. The output is a candidate; the client
runs `verify` on it and publishes it only on success. `move` and `prune-dead` are Python-workspace forms only; a signature change or function-wide retyping is a
`define` and `replace` of the function and its callers.

**Artifact kind (ADR-517).** The batch line `artifact <KIND>` changes what the store's root `BUILD` request asks for.
`<KIND>` is `NATIVE_IMAGE`, `ACCELERATOR_DEPLOYMENT`, `ANDROID_UNSIGNED_APK`, `ANDROID_SIGNED_APK`,
`JVM_LIBRARY_JAR`, `JVM_EXECUTABLE_JAR` or `WINDOWS_DLL`; an executable is `NATIVE_IMAGE`. The line may stand anywhere
among the edits, once. The engine rebuilds the request and keeps its package, entry, target and profile; a `PACKAGE`
states no artifact kind. The kind the request already asks for changes nothing. `verify` decides whether the edited
store holds; whether the program can be built as that kind is decided by `resolve` and `build`.

The line becomes the edit record's ARTIFACT mutation: kind 11, the root request's CID, then the artifact kind as one
byte. The Python reference (`xax_selfhost_edit.edit_record`) has no such mutation.

| Rejected | Code and rule |
|---|---|
| no name, or an unknown one | `XAX.WORKSPACE.BATCH`, `WORKSPACE-BATCH-ARTIFACT` |
| a second `artifact` line or mutation | `XAX.WORKSPACE.RELATION_CONFLICT`, `EDIT-ARTIFACT-ONCE` |
| a root that is not a `BUILD` request (a program or snapshot store) | `XAX.WORKSPACE.RELATION_CONFLICT`, `EDIT-ARTIFACT-REQUEST` |
| a request for more than one artifact | `XAX.WORKSPACE.RELATION_CONFLICT`, `EDIT-ARTIFACT-COUNT` |
| a record that names an object other than the root | `XAX.WORKSPACE.RELATION_CONFLICT`, `EDIT-ARTIFACT-OWNER` |
| a record kind outside 1-7 | `XAX.EDIT.RECORD`, `EDIT-ARTIFACT-KIND` |

**Windows DLL (ADR-259, ADR-261).** Exports, forwards and the DllMain function are module members that nothing calls,
so they need `member`: an export is `object 6` with `windows-pe-export-v1`, the name and the function's CID, and the
DllMain carrier is `windows-pe-dllmain-v1` and the CID, each written as the length-prefixed identity. The package's build
entry must be one of the exports (`replace F<n> @name` on the old entry also moves the build entry). A batch cannot
write `@name` inside an object body, so a carrier for a function that the same batch defines needs that function's CID
first: apply the `define` and its `member` or `replace` line alone, read the CID from the candidate's list, then apply
the whole batch to the original store. A CID names content, so it is the same in both runs.
[`native/0060`](../compiler/bootstrap/evolution/native/0060/README.md#artifact-one-batch-turns-an-executable-into-a-windows-dll-adr-517-issue-472)
has a complete batch.

**Input limits (#352).** `xaxc` reads its whole input file into memory and then decodes it, so a malformed store or
batch costs about its own size in memory and is rejected (exit 1) before any further work. A batch holds at most
4,096 mutations (above). A count that the input states
(parameters, nodes, references, words of a constant) is bounded by the input's own length and the decoder's tables, so a
false count does not cost time. There is no separate limit on store size, object count or graph size: a valid store costs
time and memory in proportion to its contents. Measured with the 0054 Windows seed on 2026-12-11:

| Input | Exit | Seconds | Peak memory (MiB) |
|---|---:|---:|---:|
| `verify` of an empty file, half a store, or a header claiming 2^60 objects | 1 | 0.03 | 6–9 |
| `verify` of 100 MiB of zeros | 1 | 0.11 | 108 |
| `edit` with 100,000 batch lines, one 64 MiB token, or a 10,000-digit constant | 1 | 0.03–0.12 | 9–72 |
| `verify` of the 76 MB driver store (valid) | 0 | 31.4 | 1,631 |

A host that accepts stores from others should cap the input file's size before calling `xaxc` (about 21 MiB of memory
and 0.4 s per MB of valid store on this machine). Per-graph and per-function limits are target capacity limits, decided
by `xaxc build` (ADR-426), not by `verify`.

**Rejections.** A rejection record given to `edit` is rendered as `code`, `entity`, `rule`, `expected` and `actual` lines (then
`dependencies` and `repair` when present), each value as `xax_selfhost_diagnostics.decode_record` reads it.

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
