# Machine-checked model of the core memory rules

A Lean 4 proof that a small model of XAX's memory and linearity rules is sound: a program the model's checker accepts
does none of the bad things listed below, on any arguments that match its inputs. It covers guarantees G1–G4 and G6
of [`docs/VERIFIER_THREAT_MODEL.md`](../../docs/VERIFIER_THREAT_MODEL.md#2-guarantees) for one subset of XAX
([ADR-524](../../XAX_DECISIONS.md#adr-524--a-machine-checked-model-of-the-core-memory-rules-in-lean-4-issue-348-release-0060-2026-12-24),
issue [#348](https://github.com/MrxSiN/XAX/issues/348)).

**This is a proof about a model of the rules, not about the verifier's code.** Nothing here reads a `.xax` store, and
no proof connects the model to `xaxc verify` or to the Python reference. The connection is the reading of the rules in
[the table below](#rules-modelled) and hand translations of some rejection stores. Lean is used only for proofs; it
generates and implements no production logic (owner's decision, 2026-12-24).

## What is proved

The subset: one function graph with blocks, block parameters, `br`, `cbr`, `return`, `trap` and loops (a branch may go
back to the entry block). Values are unbounded naturals, pointers (storage, offset, view length, permission), memory
tokens and owners. Operations are integer constant, add and less-than, `stack.alloc`, `address.offset`,
`pointer.cast`, `load`, `store`, checked load, checked store and `stack.end`. A function may also be lent storage by
its caller, which it must give back.

`check : Program → Bool` is executable. `step` is a small-step semantics that does not consult the checker: it tests
every operation as it runs and goes to `ub why` when it is not allowed; a checked access out of bounds goes to
`trapped` instead. The theorems, in [`XaxModel/Soundness.lean`](XaxModel/Soundness.lean), all assume
`check p = true` and `Matches p.inputs args`, and hold after any number of steps `n`:

| Theorem | Says |
|---|---|
| `sound` | no run reaches `ub`, for any reason |
| `no_out_of_bounds` (G1) | no access leaves the pointer's view or its storage |
| `no_permission_violation` (G2) | no read without read permission, no write without write permission |
| `no_use_after_lifetime` (G3) | no access after a lifetime ended, and no second end |
| `no_uninitialized_read` (G4) | no read of a byte never written |
| `no_linear_violation` (G6) | no token or owner is used twice, and none is left over at a return |
| `tokens_consumed_exactly_once` (G6) | when a run returns, the consumed list is exactly the tokens created, each once |

[`XaxModel/Examples.lean`](XaxModel/Examples.lean) shows for each kind of `ub` a program that the checker rejects and
that reaches it when run anyway, so the semantics can express what the theorems exclude. It also shows accepted
straight-line, branching, looping and re-allocating programs.

### Axioms

Every theorem above depends on Lean's own `propext`, `Classical.choice` and `Quot.sound`, and on nothing else: no
`sorry`, no declared `axiom`, no `native_decide`. [`XaxModel/Audit.lean`](XaxModel/Audit.lean) holds the
`#print axioms` output under `#guard_msgs`, so the build fails if it changes.

## Run it

With [elan](https://github.com/leanprover/elan) and the toolchain that [`lean-toolchain`](lean-toolchain) pins (Lean
4.37.1), and no other library:

```sh
cd compiler/assurance
lake build
```

A successful build is the check: every theorem, every `example ... := by decide` and the axiom record.

## Files

| File | Holds |
|---|---|
| [`XaxModel/Syntax.lean`](XaxModel/Syntax.lean) | programs |
| [`XaxModel/Semantics.lean`](XaxModel/Semantics.lean) | run-time values, memory, `step`, initial states |
| [`XaxModel/Check.lean`](XaxModel/Check.lean) | facts, transfer, joins, fixpoint, `check` |
| [`XaxModel/Rel.lean`](XaxModel/Rel.lean) | the relation between facts and states |
| [`XaxModel/Nodes.lean`](XaxModel/Nodes.lean) | one operation preserves it or traps |
| [`XaxModel/Soundness.lean`](XaxModel/Soundness.lean) | edges, returns, loops and the theorems |
| [`XaxModel/Examples.lean`](XaxModel/Examples.lean), [`XaxModel/Fixtures.lean`](XaxModel/Fixtures.lean) | accepted and rejected programs |

The proofs do not look at how the block-entry facts are found. `infer` iterates to a fixpoint and `validate` checks
that every edge proves what its target assumes; only `validate` is used by the proofs.

## Rules modelled

Rule names are the reference verifier's (`compiler/reference/xax_compiler.py`); the text is in
[`04_MEMORY_RESOURCES.md`](../../docs/04_MEMORY_RESOURCES.md) and [`XAX_SPEC.md` §5](../../XAX_SPEC.md#5-memory-pointers-ownership-and-resources).

| In the model | Verifier rule |
|---|---|
| `load`, `store`: the access fits the view | `MEMORY-BOUNDS` |
| checked access: run-time bounds test, else trap | checked-access trap (`XAX_SPEC.md` §5.2, `04` §5.2.1) |
| `address.offset` stays in the view | `MEMORY-ADDRESS-BOUNDS` |
| read and write permission of each access | `MEMORY-READ-PERMISSION`, `MEMORY-WRITE-PERMISSION` |
| a cast only narrows | `MEMORY-POINTER-CAST-NO-AUTHORITY-GAIN` |
| every memory operation needs a known pointer fact | `MEMORY-PROVENANCE-PROVEN` |
| a pointer or owner of an ended storage is unusable | `MEMORY-LIFETIME-LIVE` |
| a site is not allocated again while live; the lifetime-end check at return and trap | `MEMORY-LIFETIME-EXPLICIT-END` |
| `load` needs its bytes initialized; `store` adds them | `MEMORY-INITIALIZED` |
| checked load needs the whole view initialized; checked store adds nothing | `MEMORY-CHECKED-LOAD-INITIALIZED-VIEW` |
| one consumer per memory token, of the same storage | `MEMORY-EFFECT-LINEAR`, `-PROVEN`, `-PROVENANCE` |
| `stack.end` takes an owner with a fact | `MEMORY-OWNER-PROVEN` |
| no linear value dropped or passed twice; both `cbr` edges pass each | `RESOURCE-LINEAR-CONTINUATION`, `RESOURCE-EACH-CONTROL-PATH` |
| lent storage's owner and token are returned | `MEMORY-RESOURCE-TRANSFER` |
| edge argument types, target, condition | `GRAPH-BLOCK-PARAMETERS`, `GRAPH-BRANCH-TARGET`, `GRAPH-CBR-CONDITION` |
| join: ended and live sites united, initialized bytes intersected, a differing fact dropped | `_merge_block_facts` |

## Differences from the verifier

- **No cross-block values.** A block uses its parameters and its own results. The verifier also lets a non-linear
  value be used in any block its definition dominates; `GRAPH-SSA-DOMINANCE` is not modelled.
- **Re-allocation forgets.** At `stack.alloc` the model drops every fact that names that site. The verifier has no such
  step: it keys storage by site and relies on SSA dominance to keep an older pointer out of scope. That the two accept
  the same programs is argued, not proved.
- **Integers** are one unbounded type: no widths and no wrapping. A store keeps the low `size` bytes. Offset
  arithmetic is therefore exact, as the checked forms require.
- **No element types.** An access has any byte size; `MEMORY-ACCESS-SIZE`, byte-view widening and value-type rules are
  not modelled. A store takes only an integer, so no pointer is ever stored.
- **Permission** is part of a pointer's fact, not of its type, so a cast of a pointer without a fact is not checked.
- **Alignment** is not part of a fact. In the verifier it is, and `pointer.cast` lowers it to the cast type's, so at a
  join the verifier can drop a fact that the model keeps.
- **A checked load of an empty view** is accepted (it always traps). The verifier rejects it
  (`MEMORY-CHECKED-LOAD-INITIALIZED-VIEW`).
- **Lent storage** keeps one rule of the stack-owner entry contract: the owner and token come back. The closed list of
  body and return shapes and the single-block rule are not modelled, so the model accepts more such functions than the
  verifier; the theorems hold for those too. A function has no declared return types.
- **Order of analysis.** The model iterates blocks by index up to `4n + 4` rounds; the reference uses reverse postorder
  and `2n + 2`. The model skips unreachable blocks; the verifier checks them with no facts.
- **Diagnostics.** The model reports one rule name; for a program with several faults the verifier may report another.
- A `stack.alloc` of zero bytes is accepted here.

## What it does not say

- Nothing about the verifier's code, the compiler, a backend or a target.
- Nothing about G5 (alignment) or G7–G13.
- Nothing about calls, foreign functions, heap views, arenas, static storage, records, links, `pointer.address`,
  `pointer.rebase`, atomics, raw accesses, resource operations, effects other than memory, or concurrency.
- Nothing about termination, and nothing about a token or owner on a path that traps or never returns, beyond that it
  is never used twice.
- Nothing about whether a function's own storage has been ended when it returns; the theorems cover uses of storage.
- A token orders nothing at run time in this semantics: execution is sequential, and using the token of another storage
  is a checker rejection, not `ub`.

## Rejection stores in the subset

[`XaxModel/Fixtures.lean`](XaxModel/Fixtures.lean) translates 15 stores of
`compiler/tests/fixtures/declared_rejections/` by hand. For each, the model rejects the faulty program with the rule in
the store's name and accepts a corrected one.

| Guarantee | Stores |
|---|---|
| G2 | e003, e004, e007, e010, e011, e012 |
| G4 | e015 |
| G6 | e008 (its call written as the callee's load), e014, e017, e018, r009, r010, r011, r012 |

G1 and G3 have no store in the subset; the examples cover them. The other stores need something outside it: a
stack-owner entry's body or return shape (e001, e002, e013, e019, e020), calls, heap views or foreign functions (e005,
e016, e021–e028), alignment (e006, e009), resource operations (r001–r008), values used across blocks (r013, u001,
u002), an unreachable block (r014), or the `a`, `d`, `p`, `s` and remaining `u` series.

## Comparison with the verifier

EXECUTED 2026-12-25, Linux x86-64 (WSL Ubuntu 24.04), pinned seed of release 0061 (`xaxc verify`), Lean 4.37.1
([ADR-538](../../XAX_DECISIONS.md#adr-538--the-verifier-is-compared-with-the-model-and-with-execution-issue-348-release-0062-2026-12-25)). A throwaway generator, not committed, made 60,842 programs: valid functions
with loops, joins and several stack storages, arbitrary control graphs, random blocks, mutations of all of these, and
large cases (up to 257 storages, 260 diamonds, 2,100 stores, extents and offsets up to 2^64). Each was verified by the
seed, walked by a path interpreter and, when in the model's subset, given to `check`.

| In the model's subset: 44,003 | verifier accepts | verifier does not accept |
|---|---:|---:|
| model accepts | 19,508 | 2,154 |
| model rejects | 0 | 22,341 |

Outside the subset (values used across blocks, or too large for the model): 16,839, of which the verifier accepts
7,934. The interpreter found an invalid use in 26,648 of the 60,842 programs and in none of the 27,442 that the
verifier accepts. A further 4,000 programs for alignment and storage identity: 805 accepted, none of them invalid.

The 2,154 programs that only the model accepts: 1,954 have unreachable blocks, which the verifier checks with no facts;
144 return values that do not match the signature, which the model has not; 34 are declined by the verifier (exit 2,
no claim); 19 load from an empty view; 2 lose a fact to a cast's alignment; 1 is declined once its unreachable blocks
are removed. The verifier declined 521 of all programs. The Python reference was run on those and on a sample of the
rest (4,540 programs): it gave the seed's verdict on every one that the seed did not decline. NOT RUN: Windows,
AArch64; calls, lent storage, foreign, heap, record, raw and atomic operations, and access sizes other than four bytes.

## Evidence

EXECUTED 2026-12-24, Linux x86-64 (WSL Ubuntu 24.04), Lean 4.37.1: `lake build` from a clean directory succeeds, in
about 6 s of wall time and 600 MB peak memory on 4 threads. NOT RUN: Windows-native Lean, and no CI job, which would
have to download the toolchain.
