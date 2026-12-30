# Verifier threat model

What a program the production verifier (`xaxc verify`) accepts may never do, stated so that each guarantee can be
tested, and what the verifier assumes in order to give it. Issue [#348](https://github.com/MrxSiN/XAX/issues/348).
The rules themselves are normative in [`XAX_SPEC.md`](../XAX_SPEC.md) and [`04_MEMORY_RESOURCES.md`](04_MEMORY_RESOURCES.md);
this document names them and links their fixtures. The foreign edge is in [`TRUST_BOUNDARY.md`](TRUST_BOUNDARY.md),
the safety domains beyond memory in [`SAFETY_SCOPE.md`](SAFETY_SCOPE.md).

## Contents

- [1. Attacker](#1-attacker)
- [2. Guarantees](#2-guarantees)
- [3. Assumptions](#3-assumptions)
- [4. Soundness argument, by rule](#4-soundness-argument-by-rule)
- [5. Release gate and metric](#5-release-gate-and-metric)
- [6. Not yet provided](#6-not-yet-provided)

## 1. Attacker

The attacker writes the whole store: every object, every byte of its encoding, every graph, type, contract and
batch. The store is untrusted until `verify` accepts it. The verifier, the pinned seed that runs it and the target
package are trusted (§3). A store the verifier accepts is compiled; a guarantee below fails only if the verifier
accepts a store that breaks it, which is a soundness gap.

## 2. Guarantees

Each line is one testable statement about every accepted program's XAX code. The rejection fixtures of each are in
the corpus table (§2.1); the adversarial fuzzing of #347 adds generated cases.

| # | An accepted program never… | Rules |
|---|---|---|
| G1 | reads or writes outside the storage a pointer derives from | `MEMORY-CALL-POINTER-BOUNDS`, checked-access bounds (runtime trap), `MEMORY-ENTRY-STORE-SLICE` |
| G2 | writes through a read pointer or reads through a write-only one | `MEMORY-WRITE-PERMISSION`, `MEMORY-READ-PERMISSION` |
| G3 | uses storage after its lifetime ends | `MEMORY-LIFETIME-LIVE` |
| G4 | reads memory before it is initialized | `MEMORY-INITIALIZED` |
| G5 | performs a misaligned typed access | `MEMORY-ALIGNMENT` |
| G6 | duplicates or drops a linear token (memory effect, resource) | `MEMORY-EFFECT-LINEAR`, `RESOURCE-LINEAR-*`, `MEMORY-RESOURCE-TRANSFER` |
| G7 | calls a function with arguments its contract does not admit | `GRAPH-CALL-CONTRACT`, `FOREIGN-CALL-CONTRACT`, `INDIRECT-CALL-*` |
| G8 | takes the address of a function as an entry it does not implement | `GRAPH-FUNCTION-ADDRESS-*` |
| G9 | lends a view it does not own, or keeps one after lending it | `LEND-ENTRY-VIEW-LENT` |
| G10 | uses a target operation, scope or memory space its target does not declare | `TARGET-OPERATION-*` |
| G11 | turns an integer into a dereferenceable pointer outside a live view | `pointer.rebase` rules (§4 of the memory document); `pointer.address` needs a waiver |
| G12 | reaches undefined behavior: every partial operation (division by zero, a failed checked access) traps with a portable reason | `XAX_SPEC.md` §4.2, §5 |
| G13 | is a store whose objects do not match their CIDs or that holds an unreachable object | the store decoder and reachability check |

Raw accesses (`raw.*`) are outside G1–G5: each needs an explicit waiver attribute and an `unsafe` effect, so the
exception is visible in the graph (`MEMORY-RAW-*`).

### 2.1 Adversarial corpus

Each fixture is one store in `compiler/tests/fixtures/declared_rejections/`, named `<id>_<rule>.xax`: the reference
verifier rejects it with that rule and the production verifier writes the same diagnostic record
(`compiler/tests/test_xax_selfhost_verify_exact.py`). Every guarantee has at least one. A fixture shows one way of
breaking a guarantee being refused; it does not show that no other way exists.

| Guarantee | Rule | Fixtures |
|---|---|---|
| G1 | `MEMORY-ENTRY-STORE-SLICE` | e001, e002, e019 |
| G1 | `MEMORY-ENTRY-STORE-LOAD-RESULT` | e013 |
| G1 | `MEMORY-CALL-POINTER-BOUNDS` | e026–e028 |
| G2 | `MEMORY-WRITE-PERMISSION` | e003, e010, e011 |
| G2 | `MEMORY-READ-PERMISSION` | e004, e007, e012 |
| G2 | `ATOMIC-WRITE-PERMISSION` | a002 |
| G2 | `ATOMIC-READ-PERMISSION` | a003 |
| G3 | `MEMORY-LIFETIME-LIVE` | e005, e016, e023–e025 |
| G4 | `MEMORY-INITIALIZED` | e015 |
| G4 | `ATOMIC-INITIALIZED` | a001 |
| G5 | `MEMORY-ALIGNMENT` | e006, e009, a004 |
| G6 | `MEMORY-EFFECT-LINEAR` | e008, e014, a005 |
| G6 | `MEMORY-RESOURCE-TRANSFER` | e017, e018, e020 |
| G6 | `RESOURCE-ACQUIRE-ALLOWED` | r001 |
| G6 | `RESOURCE-TERMINAL-ALLOWED` | r002, r003 |
| G6 | `RESOURCE-STATE-TRANSITION` | r004 |
| G6 | `RESOURCE-PARTITION-CONTRACT` | r005 |
| G6 | `RESOURCE-PARTITIONABLE` | r006 |
| G6 | `RESOURCE-JOIN-SIBLINGS` | r007 |
| G6 | `RESOURCE-EFFECT-OP-CONTRACT` | r008 |
| G6 | `RESOURCE-LINEAR-CONTINUATION` | r009, r010, r012 |
| G6 | `RESOURCE-EACH-CONTROL-PATH` | r011 |
| G6 | `RESOURCE-EXPLICIT-BLOCK-PARAMETER` | r013 |
| G6 | `RESOURCE-BLOCK-PREDECESSOR` | r014 |
| G6 | `ATOMIC-MEMORY-EFFECT` | a006 |
| G6 | `ATOMIC-FENCE-EFFECT` | a010 |
| G7 | `INDIRECT-CALL-BOUNDED-CONTRACT` | d002 |
| G7 | `FOREIGN-CALL-CONTRACT` | d003, d011 |
| G7 | `INDIRECT-CALL-TARGET-INTERFACE` | d019 |
| G7 | `INDIRECT-CALL-TARGET-TYPE` | d020 |
| G7 | `FOREIGN-FUNCTION-NONEMPTY` | d021 |
| G7 | `INDIRECT-CALL-STACK-POINTERS` | e021 |
| G7 | `INDIRECT-CALL-STACK-PROOF` | e022 |
| G8 | `GRAPH-FUNCTION-ADDRESS-FOREIGN-ENTRY` | d001, d005, d007, d009, d010, d012–d014, d022, d023 |
| G8 | `GRAPH-FUNCTION-ADDRESS-TYPE` | d017 |
| G8 | `GRAPH-FUNCTION-ADDRESS-INTERFACE` | d018 |
| G9 | `LEND-ENTRY-VIEW-LENT` | d004, d006, d008 |
| G10 | `TARGET-OPERATION-SCOPE-SUPPORTED` | d015 |
| G10 | `TARGET-OPERATION-MEMORY-SPACES` | d016 |
| G11 | `MEMORY-ADDRESS-EXPOSE-WAIVER` | p001 |
| G11 | `MEMORY-REBASE-ADDRESS-WIDTH` | p002 |
| G11 | `MEMORY-REBASE-NO-AUTHORITY-GAIN` | p003 |
| G11 | `MEMORY-REBASE-EXTENT` | p004 |
| G11 | `MEMORY-REBASE-ALIGNMENT` | p005 |
| G11 | `MEMORY-ADDRESS-NO-AUTHORITY-GAIN` | p006 |
| G11 | `MEMORY-ADDRESS-ALIGNMENT` | p007 |
| G11 | `MEMORY-POINTER-STORE-LOCAL-PROVENANCE` | p008 |
| G11 | `MEMORY-LINK-RECORD-ONLY` | p009 |
| G11 | `MEMORY-LINK-MAKE-RECORD` | p010 |
| G11 | `MEMORY-LINK-MAKE-TYPE` | p011 |
| G11 | `MEMORY-LINK-FOLLOW-NO-AUTHORITY-GAIN` | p012 |
| G11 | `MEMORY-LINK-FOLLOW-ALIGNMENT` | p013 |
| G12 | `GRAPH-SSA-DOMINANCE` | u001 |
| G12 | `GRAPH-VALUE-DEFINED` | u002 |
| G12 | `INT-ROTATE-AMOUNT` | u003 |
| G12 | `INT-TRUNCATE-NARROWS` | u004 |
| G12 | `MEMORY-RAW-WAIVER` | u005 |
| G12 | `ATOMIC-RESULT-TYPE` | a007 |
| G12 | `ATOMIC-VALUE-TYPE` | a008 |
| G12 | `ATOMIC-CMPXCHG-RESULT` | a009 |
| G12 | `ATOMIC-ORDER-ENUM` | a011 |
| G12 | `ATOMIC-ORDER-LEGAL` | a012 |
| G12 | `ATOMIC-SCOPE-ENUM` | a013 |
| G12 | `ATOMIC-RMW-KIND` | a014 |
| G12 | `ATOMIC-CMPXCHG-FAILURE-NOT-STRONGER` | a015 |
| G12 | `ATOMIC-CMPXCHG-FAILURE-ORDER` | a016 |
| G12 | `ATOMIC-CMPXCHG-STRENGTH` | a017 |
| G13 | `ID-ROOTED-STORE` | s001 |
| G13 | `ID-REFERENCE-RESOLVED` | s002 |
| G13 | `ID-CID-INTEGRITY` | s003 |
| G13 | `SER-STORE-DIGEST` | s004 |
| G13 | `SER-STORE-LENGTH` | s005 |
| G13 | `SER-RECORDS-SORTED-UNIQUE` | s006 |
| G13 | `ID-ROOT-PRESENT` | s007 |

For G12 the fixtures cover what is rejected before a program runs: a value used where it is not defined, an immediate
with no meaning for its width, a raw access without a waiver, and an atomic operation with no defined type or order.
That a partial operation traps at run time (a zero divisor, a failed checked access) is not a rejection; the
conformance and differential tests cover it.

### 2.2 Execution differential

`compiler/tests/test_xax_verify_execution.py` builds 400 random functions that pass one to three stack storages
through loops, joins and irreducible graphs, verifies each with the pinned seed and walks the paths of each in a small
interpreter. No accepted program may make an invalid memory use ([ADR-538](../XAX_DECISIONS.md#adr-538--the-verifier-is-compared-with-the-model-and-with-execution-issue-348-release-0062-2026-12-25)). It covers G1, G3, G4 and G6 for stack
storage with a fixed access size, up to a bound on path length; it is a test, not a proof. A larger comparison with the
Lean model of §4 is recorded in [`compiler/assurance/`](../compiler/assurance/README.md#comparison-with-the-verifier).

## 3. Assumptions

- **The target.** The target package describes the machine: widths, alignment, the operations it lists. A target
  whose contract is wrong breaks G1, G5 and G10 at run time without a verifier gap (`SAFETY_SCOPE.md`, "Target
  contract").
- **Foreign code.** A foreign callee is trusted to keep its declared contract; it can break every guarantee
  (`TRUST_BOUNDARY.md` §3). The seccomp sandbox (§5 there) bounds what it can ask of the kernel, not what it does to
  memory.
- **The hardware.** Memory holds what was written and instructions do what the target says. Faults, rowhammer and
  speculative execution are out of scope (speculation: #351).
- **The toolchain.** The pinned seed is the compiler the release records name (`compiler/bootstrap/RELEASES`); its
  authenticity is #354's subject. The backend preserves the meaning of an accepted graph: checked by the reference
  executor's differential tests, not by the verifier.
- **Resources.** Running out of stack, heap or time ends the program; it does not break G1–G13 (#352 tracks bounds).

## 4. Soundness argument, by rule

On paper and short. For G1–G4 and G6 in one subset (stack storage and lent heap views, checked and unchecked access,
integer operations, blocks and loops) a [Lean proof](../compiler/assurance/README.md) is machine-checked
([ADR-524](../XAX_DECISIONS.md#adr-524--a-machine-checked-model-of-the-core-memory-rules-in-lean-4-issue-348-release-0060-2026-12-24)). It is a proof about a model of
the rules, not about the verifier's code: the bullets below remain the argument for the verifier itself.

- **Provenance (G1, G11).** Every pointer value carries a storage fact: it comes from an allocation, a view or a
  parameter's contract, and `address.offset`, `pointer.cast` and `pointer.rebase` only narrow it. No operation creates
  a fact from an integer; `pointer.rebase` re-derives one inside a live view and traps if the address is outside it.
  A checked access compares offset and size with the fact's extent at run time. So every access stays inside the
  storage its pointer derives from.
- **Permission (G2).** A pointer type's permission can only shrink (`MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN`); every
  access checks the permission it needs.
- **Lifetime (G3).** Storage ends at one explicit node; the verifier keeps the set of ended storages along every path
  and rejects any later use of a pointer whose fact names one. Joins take the union, so a storage ended on any
  incoming path counts as ended.
- **Initialization (G4).** Fresh storage is uninitialized unless its allocator contract says zero-filled; a load needs
  the range to be written on every path first.
- **Linearity (G6).** Effects and linear resources are values used exactly once on every path; a join requires the
  same set on every edge, and a function's summary requires each to be returned or released.
- **Calls (G7–G9).** A call is checked against the callee's declared interface and contract, never its body; a
  contract's pointer bounds are checked at the call site (`MEMORY-CALL-POINTER-BOUNDS`).

## 5. Release gate and metric

- **Gate.** No release while a known soundness gap (an accepted store that breaks a guarantee in §2) is open without a
  recorded decision in `XAX_DECISIONS.md`. The release's fuzzing record (`records/<n>.fuzz`,
  [`compiler/bootstrap/evidence/README.md`](../compiler/bootstrap/evidence/README.md)) states how many findings are
  open.
- **Proved verdicts.** `verdicts` ([`compiler/assurance/`](../compiler/assurance/README.md#verdicts-on-repository-stores))
  is run over the repository stores that the release's verifier accepts. A function that the model rejects, or that
  the tool cannot read, is a disagreement and stops the release. It covers the functions of the stated subset only,
  and counts one that calls another as accepted only when all it reaches are.
- **Metric.** The same record counts the soundness fixes the release carries (`soundness fixes=<n>`). Fixes are
  described publicly only as verifier hardening until any advisory is published.
- **Enforcement.** These are procedure, not tooling: no step of `compiler/bootstrap/seed/rotate.sh` (`gate`, `build`,
  `confirm`, `validate`) reads `records/<n>.fuzz`, so a release can be validated with no fuzzing record or with an open
  finding. The person releasing is responsible for the gate.

## 6. Not yet provided

Tracked in [#348](https://github.com/MrxSiN/XAX/issues/348)
([ADR-511](../XAX_DECISIONS.md#adr-511--verifier-assurance-a-rejection-corpus-for-every-guarantee-issue-348-release-0060-2026-12-23)):

- a mechanized proof about the verifier's code, or a proved link from it to the model of
  [`compiler/assurance/`](../compiler/assurance/README.md): the link is tested (§2.2), not proved;
- a mechanized proof of G5, and of G1–G6 for indirect and foreign calls, foreign edges, arenas, records, links, raw and
  atomic operations and resource operations, which the model leaves out (of heap views it has lent views, not
  allocation; of calls, direct calls that pass integers and lent views);
- several cases for every rule: the corpus covers each guarantee and the `ATOMIC-*` and `RESOURCE-*` families, not every
  rule the verifier has;
- a release tool that enforces the gate of §5.
