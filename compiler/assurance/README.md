# Machine-checked model of the core memory rules

A Lean 4 proof that a small model of XAX's memory and linearity rules is sound: a program the model's checker accepts,
with every function it can call, does none of the bad things listed below, on any arguments that match its inputs. It covers guarantees G1–G4 and G6
of [`docs/VERIFIER_THREAT_MODEL.md`](../../docs/VERIFIER_THREAT_MODEL.md#2-guarantees) for one subset of XAX
([ADR-524](../../XAX_DECISIONS.md#adr-524--a-machine-checked-model-of-the-core-memory-rules-in-lean-4-issue-348-release-0060-2026-12-24),
issue [#348](https://github.com/MrxSiN/XAX/issues/348)).

**This is a proof about a model of the rules, not about the verifier's code.** No proof connects the model to
`xaxc verify` or to the Python reference. The connection is the reading of the rules in
[the table below](#rules-modelled), and a [translator](#verdicts-on-repository-stores) that gives the model's verdict on
repository functions. The translator is trusted. Lean also holds that one release check, the translator and driver that
run the proved checker over the repository stores, because the proved definition exists only in Lean; it generates and
implements no production logic, and nothing in the compiler, its build or its tests needs it
([ADR-555](../../XAX_DECISIONS.md#lean-also-holds-one-release-check-row-28-of-issue-358-2026-12-27)).

## What is proved

The subset: functions of a module, each a graph with blocks, block parameters, `br`, `cbr`, `return`, `trap` and loops
(a branch may go back to the entry block), that call each other directly. Values are unbounded naturals, pointers
(storage, offset, view length, permission), memory tokens and owners. Operations are integer constant, add, less-than
and `prim` (any other operation on integers, which may give any integer), `stack.alloc`, `address.offset`,
`pointer.cast`, `load`, `store`, checked load, checked store, `stack.end` and `call`. A function may also be lent storage
and heap views by its caller, whose owners and tokens it must give back.

**Calls.** A function declares its results: integers, and lent views. A call lends each view whole (its base pointer,
live owner and token, initialized if the callee's view is), and gets it back as new values. Each function is checked
alone against its own declarations and those of the functions it calls; `good M` says that every function of module `M`
checks. The theorems are about the whole run, with a stack of waiting callers:

- a callee gets new linear values for the lent storage, and only for it;
- a function that consumes a linear value of a caller, or ends a caller's storage, goes to `ub`;
- a return must consume every linear value of its own call;
- a trap in any function ends the program, and a callee need not return.

Recursion needs no special case: the proof is by induction on the number of steps.

`checks M d p : Bool` is executable: `d` is what `p` declares it returns, and `check p` is the case of a function that
calls nothing. `step M` is a small-step semantics that does not consult the checker: it tests every operation, call and
return as it runs and goes to `ub why` when one is not allowed; a checked access out of bounds goes to `trapped`
instead. The theorems, in [`XaxModel/Soundness.lean`](XaxModel/Soundness.lean), all assume `good M = true`,
`checks M d p = true` and `Matches p.inputs args`, and hold after any number of steps `n` and for every choice `ch` of
the results of the `prim` nodes:

| Theorem | Says |
|---|---|
| `sound` | no run reaches `ub`, for any reason |
| `no_out_of_bounds` (G1) | no access leaves the pointer's view or its storage, and every view passed to a call or return is whole |
| `no_permission_violation` (G2) | no read without read permission, no write without write permission |
| `no_use_after_lifetime` (G3) | no access after a lifetime ended, no second end, and no end of a caller's storage |
| `no_uninitialized_read` (G4) | no read of a byte never written |
| `no_linear_violation` (G6) | no token or owner is used twice or taken from a caller, and none is left over at a return |
| `tokens_consumed_exactly_once` (G6) | when a run returns, the consumed list is exactly the tokens created by all its calls, each once |

[`XaxModel/Examples.lean`](XaxModel/Examples.lean) shows for each kind of `ub` a program that the checker rejects and
that reaches it when run anyway, so the semantics can express what the theorems exclude. It also shows accepted
straight-line, branching, looping, re-allocating, calling and recursive programs.

### Axioms

Every theorem above depends on Lean's own `propext`, `Classical.choice` and `Quot.sound`, and on nothing else: no
`sorry`, no declared `axiom`, no `native_decide`. [`XaxModel/Audit.lean`](XaxModel/Audit.lean) holds the
`#print axioms` output under `#guard_msgs`, so the build fails if it changes.

## Verdicts on repository stores

[`Verdicts.lean`](Verdicts.lean) reads stores, translates each function ([`XaxModel/Store.lean`](XaxModel/Store.lean),
[`XaxModel/Translate.lean`](XaxModel/Translate.lean)) and runs the checker on it
([ADR-544](../../XAX_DECISIONS.md#adr-544--what-covered-means-for-every-open-row-of-the-safety-audit-issue-358-release-0062-2026-12-25),
"Proved verdicts"). Give it the stores that `xaxc verify` accepts:

```sh
cd compiler/assurance
lake build verdicts
.lake/build/bin/verdicts <store>...
```

Exit 0: the model accepts every function of the subset. Exit 1: a line `rejected <rule> <function CID> <store>` for each
function the model rejects, or an `unread` line for each store or function that could not be read. Exit 2: no store was
given. A rejection stops the release until it is explained and fixed. The list of stores for a release is every
committed store that the release's `xaxc verify` accepts. Over all of them the tool takes 7 to 9 minutes and about 4.4 GB of
memory:

```sh
git ls-files '*.xax' | while read -r s; do xaxc verify "$s" /tmp/record >/dev/null 2>&1 && echo "$s"; done >/tmp/accepted
compiler/assurance/.lake/build/bin/verdicts $(cat /tmp/accepted)
```

[`test_assurance_verdicts.py`](../tests/test_assurance_verdicts.py) builds the tool and runs it on an accepted, a
rejected, an unreadable and a partly-outside store, and on a store with calls, when the pinned toolchain is installed,
and reports NOT RUN otherwise.

**The claim.** For a function that the tool counts as accepted, the theorems above hold for the model program that the
translator makes of it, running with the functions it calls. A function is counted as accepted only when every function
it reaches through calls is accepted; the tool then runs `good` on exactly the accepted functions, which is the
hypothesis of the theorems. A function that checks but reaches a function outside the subset, or a rejected one, is
counted as depending on it and is not accepted. That the program behaves as the function does is trusted, not proved: the store decoder, the
translation and the Lean compiler that builds the tool are all trusted. A function outside the subset gets no verdict.

**The subset.** A function is in it when all of these hold:

- its parameters are `bits<N>` values and lent heap views (`ptr<space 2>`, `heap-view<N>`, `effect<memory>`);
- its results are `bits<N>` values and the lent views, each back as pointer, view and effect;
- its operations are integer constants and integer operations (with the checked, saturating and signed ones),
  `stack.alloc`, `address.offset`, `stack.end`, `load`, `store`, checked load, checked store, `pointer.cast` and the
  direct call of a function whose parameters and results are as above;
- its block parameters and node results have those types or are a stack owner.

So recursion-group, foreign and indirect calls, atomics, vectors, records, links, raw and growable accesses, resource
operations, stack-owner entries and returned stack owners, and effects other than memory are outside it.

**What the translation does.**

- A value that a block uses from another block becomes one more parameter of every block on the way. A linear value used
  that way, or a use that a path from the entry reaches without the definition, counts as a rejection.
- Every integer operation and constant becomes `prim`: the model keeps no integer value, width, wrapping or operand
  typing.
- A result view is the next lent view of the same view type, so views of one type come back in the order lent.
- The extent of a view is the `N` of `heap-view<N>`; state 1 means its bytes are initialized. Permission comes from the
  pointer type. Only the memory effect of instance 0 is a memory token.

**What the translator tests itself.** The model keeps one type for all integers and none for element types or address
spaces, so these are tested on the types the store declares; a failure is a rejection:

- the entry block, every edge argument, every returned value and every argument and result of a call have exactly the
  declared type;
- an access goes through a pointer type that grants it, and its value is as wide as the access and has the pointer's
  element type (a checked access also reads or writes 1, 2, 4 or 8 bytes of a `bits<8>` view);
- `address.offset` and `pointer.cast` keep the address space and add no permission;
- `stack.alloc` makes, and `stack.end` takes, a stack owner and not a heap view.

A wrong number of attributes, a value that does not exist, a field left over in an object and an operation or form the
decoder does not know are reported as unread. [`XaxModel/TranslateExamples.lean`](XaxModel/TranslateExamples.lean)
checks at build time that faults written as store graphs are still rejected after translation, each with a rule name.

### Result

EXECUTED 2026-12-27, Linux x86-64 (WSL 2), Lean 4.37.1. Of the 568 committed stores, `xaxc verify` (the compiler built
from the release 0062 driver) accepts 358, rejects 209 and declines 1. Over exactly those 358 stores: 4,297 functions,
the model accepts 3,880 (3,060 of them load or store, 2,457 call another function), rejects none and reads all; 38 depend
on a function outside the subset and 379 are outside it themselves, counted by the first thing that puts each one there:

| First reason outside the subset | Functions |
|---|---:|
| an effect other than memory (system call 128, filesystem 112, device 7, input/output 5, network 1) | 253 |
| a resource other than a heap view or a stack owner | 49 |
| a parameter that is neither an integer nor a lent heap view | 40 |
| function address 12, foreign call 9, recursion-group call 5, `meta.declared_input`, `pointer.address` and growable load 1 each | 29 |
| another type form (8: 3, 5: 4, 11: 1) | 8 |

Without calls in the model (the same day, the same stores) the tool accepted 1,423 functions.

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
| [`XaxModel/Soundness.lean`](XaxModel/Soundness.lean) | edges, returns, loops, calls and the theorems |
| [`XaxModel/Examples.lean`](XaxModel/Examples.lean), [`XaxModel/Fixtures.lean`](XaxModel/Fixtures.lean) | accepted and rejected programs |
| [`XaxModel/Store.lean`](XaxModel/Store.lean), [`XaxModel/Translate.lean`](XaxModel/Translate.lean), [`Verdicts.lean`](Verdicts.lean) | the translator and the tool (trusted) |
| [`XaxModel/TranslateExamples.lean`](XaxModel/TranslateExamples.lean) | translated store graphs, accepted and rejected |
| [`../tests/test_assurance_verdicts.py`](../tests/test_assurance_verdicts.py) | the tool's exit status and counts |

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
| a lent view returns whole, equal views in order | `HEAP-VIEW-RETURN-WHOLE`, `-ORDER` (reported as `MEMORY-RESOURCE-TRANSFER`) |
| a call names a function and passes and returns its types | `GRAPH-CALL-TARGET`, `GRAPH-CALL-CONTRACT` (the types are tested by the translator) |
| a call lends each view whole, with a live owner and its token, initialized if the callee's view is | `HEAP-VIEW-CALL-BASE`, `-OWNER`, `-INITIALIZED`, `MEMORY-EFFECT-LINEAR` |
| a call lends a pointer that grants what the callee's view type says | equal types in the verifier; `MEMORY-CALL-PERMISSION` in the model |
| `stack.end` only of storage that the function allocated | `MEMORY-LIFETIME-TYPES` |
| edge argument types, target, condition | `GRAPH-BLOCK-PARAMETERS`, `GRAPH-BRANCH-TARGET`, `GRAPH-CBR-CONDITION` |
| join: ended and live sites united, initialized bytes intersected, a differing fact dropped | `_merge_block_facts` |

## Differences from the verifier

- **No cross-block values.** A block uses its parameters and its own results. The verifier also lets a non-linear
  value be used in any block its definition dominates; `GRAPH-SSA-DOMINANCE` is not modelled. The translator adds the
  block parameters.
- **Heap views.** A view is lent storage whose bytes are all initialized or none. A `trap` need not give it back. A view
  that the caller initialized is not listed byte by byte, so its extent may be large.
- **Re-allocation forgets.** At `stack.alloc` the model drops every fact that names that site. The verifier has no such
  step: it keys storage by site and relies on SSA dominance to keep an older pointer out of scope. That the two accept
  the same programs is argued, not proved.
- **Integers** are one unbounded type: no widths and no wrapping, and `prim` gives any value. A partial operation that
  traps (a zero divisor) is not modelled as a trap; it only removes runs. A store keeps the low `size` bytes. Offset
  arithmetic is therefore exact, as the checked forms require.
- **No element types.** An access has any byte size; `MEMORY-ACCESS-SIZE`, byte-view widening and value-type rules are
  not modelled (the translator tests the width and element type of each access). A store takes only an integer, so no
  pointer is ever stored.
- **Permission** is part of a pointer's fact, not of its type, so the model does not check a cast of a
  pointer without a fact (the translator tests the types of every cast).
- **Alignment** is not part of a fact. In the verifier it is, and `pointer.cast` lowers it to the cast type's, so at a
  join the verifier can drop a fact that the model keeps.
- **A checked load of an empty view** is accepted (it always traps). The verifier rejects it
  (`MEMORY-CHECKED-LOAD-INITIALIZED-VIEW`).
- **Calls.** A callee of the model gives every lent view back; the verifier also lets one release a view, which needs a
  foreign call and is outside the subset. After a call the model keeps what the caller knew about the bytes of a view
  that is not initialized as a whole; the verifier forgets it. In the model a caller can lend its own stack storage as a
  view; the types forbid it in XAX, and the translator tests the types. The proof covers recursion; the translator has no
  recursion-group calls.
- **Lent storage** keeps one rule of the stack-owner entry contract: the owner and token come back. The closed list of
  body and return shapes and the single-block rule are not modelled, so the model accepts more such functions than the
  verifier; the theorems hold for those too. The model has no declared return types; the translator tests them.
- **Order of analysis.** The model iterates blocks by index, again only where facts changed, up to `4n + 4` rounds; the
  reference uses reverse postorder and `2n + 2`. The model skips unreachable blocks; the verifier checks them with no facts.
- **Stack lifetimes.** The model's lifetime check at a return or trap is over the sites allocated and not ended on any
  incoming path: joins unite the ended sites. So that check alone does not require every path to end each allocation.
  A path that has not ended one still holds its owner: a function with declared results can return integers and lent
  views only, and a trap with a stack owner held is rejected, so in a module every path that returns or traps has ended
  what it allocated. A function with no declared results (some of `Examples.lean`) can return the owner of storage that
  one path ended and another did not. No theorem states that allocations are ended.
- **Diagnostics.** The model reports one rule name; for a program with several faults the verifier may report another.
- A `stack.alloc` of zero bytes is accepted here.

## What it does not say

- Nothing about the verifier's code, the compiler, a backend or a target.
- Nothing about G5 (alignment) or G7–G13.
- Nothing about recursion-group, indirect or foreign calls as they are translated, heap allocation, arenas, static storage, records, links, `pointer.address`,
  `pointer.rebase`, atomics, raw accesses, resource operations, effects other than memory, or concurrency.
- Nothing about termination or the depth of the call stack, and nothing about a token or owner on a path that traps or
  never returns, beyond that it is never used twice.
- Nothing about whether a function's own storage has been ended; the theorems cover uses of storage (see "Stack
  lifetimes" above).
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
stack-owner entry's body or return shape (e001, e002, e013, e019, e020), stack-owner parameters, foreign or indirect
calls or effects other than memory (e005, e016, e021–e028), alignment (e006, e009), resource operations (r001–r008), values used across blocks (r013, u001,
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

Outside the hand subset of that comparison (values used across blocks, or too large for the model): 16,839, of which the verifier accepts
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
