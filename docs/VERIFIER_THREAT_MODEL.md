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

Each line is one testable statement about every accepted program's XAX code. "Fixtures" are rejection cases in
`compiler/tests/fixtures/declared_rejections/` named by rule; the adversarial fuzzing of #347 adds generated cases.

| # | An accepted program never… | Rules | Fixtures |
|---|---|---|---|
| G1 | reads or writes outside the storage a pointer derives from | `MEMORY-CALL-POINTER-BOUNDS`, checked-access bounds (runtime trap), `MEMORY-ENTRY-STORE-SLICE` | e001, e002, e019, e026–e028 |
| G2 | writes through a read pointer or reads through a write-only one | `MEMORY-WRITE-PERMISSION`, `MEMORY-READ-PERMISSION` | e003, e004, e007, e010–e012 |
| G3 | uses storage after its lifetime ends | `MEMORY-LIFETIME-LIVE` | e005, e016, e023–e025 |
| G4 | reads memory before it is initialized | `MEMORY-INITIALIZED` | e015 |
| G5 | performs a misaligned typed access | `MEMORY-ALIGNMENT` | e006, e009 |
| G6 | duplicates or drops a linear token (memory effect, resource) | `MEMORY-EFFECT-LINEAR`, `RESOURCE-LINEAR-*`, `MEMORY-RESOURCE-TRANSFER` | e008, e014, e017, e018, e020 |
| G7 | calls a function with arguments its contract does not admit | `GRAPH-CALL-CONTRACT`, `FOREIGN-CALL-CONTRACT`, `INDIRECT-CALL-*` | d002, d003, d011, d019, d020, e021, e022 |
| G8 | takes the address of a function as an entry it does not implement | `GRAPH-FUNCTION-ADDRESS-*` | d001, d005, d007, d009, d010, d012–d014, d017, d018 |
| G9 | lends a view it does not own, or keeps one after lending it | `LEND-ENTRY-VIEW-LENT` | d004, d006, d008 |
| G10 | uses a target operation, scope or memory space its target does not declare | `TARGET-OPERATION-*` | d015, d016 |
| G11 | turns an integer into a dereferenceable pointer outside a live view | `pointer.rebase` rules (§4 of the memory document); `pointer.address` needs a waiver | — |
| G12 | reaches undefined behavior: every partial operation (division by zero, a failed checked access) traps with a portable reason | `XAX_SPEC.md` §4.2, §5 | conformance tests |
| G13 | is a store whose objects do not match their CIDs or that holds an unreachable object | the store decoder and reachability check | store regeneration and #347 |

Raw accesses (`raw.*`) are outside G1–G5: each needs an explicit waiver attribute and an `unsafe` effect, so the
exception is visible in the graph (`MEMORY-RAW-*`).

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

On paper and short; a mechanized proof of the core rules (G1–G6) is not done (§6).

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
- **Metric.** The same record counts the soundness fixes the release carries (`soundness fixes=<n>`). Fixes are
  described publicly only as verifier hardening until any advisory is published.

## 6. Not yet provided

Tracked in [#348](https://github.com/MrxSiN/XAX/issues/348): a mechanized proof (Lean or Coq) of G1–G6, and an
adversarial corpus with several cases for every rule (G11–G13 have none in `declared_rejections`).
