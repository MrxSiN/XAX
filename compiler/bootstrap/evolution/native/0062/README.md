# Release 0062 fixtures

## `stack-lifetime-paths`: verifier hardening

The verifier requires that every path through a function ends the lifetime of each stack allocation that the path made.
Two program stores (not ledger transactions) hold the rule. Both allocate twice and branch.

| Store | Verdict of the native `verify` |
|---|---|
| `stack-lifetime-paths-ok.xax` | accepted: both paths end both allocations |
| `stack-lifetime-paths.xax` | rejected with rule `MEMORY-LIFETIME-EXPLICIT-END` |

The verdicts are the native compiler's; `compiler/tests/test_native_0062_verdicts.py` checks them. The ledger entry is
`0062-verifier-hardening`.

## `call-pass-through`: a record instead of a bare decline (issue #519)

`call-pass-through.xax` is the store of issue #519: a call passes a stack pointer and its memory effect without the
storage region. `verify`, `resolve` and `edit` with an empty input exited with status 2 and wrote nothing. With the ledger
entry `0062-call-pass-through-record` they exit with status 1 and write `XAX.MEMORY.CALL_CONTRACT`, rule
`MEMORY-CALL-PASS-THROUGH`, with the interfaces that the rule allows and the one that the call has.

## `view-*`: a heap view crosses a call with its own element type (ADR-558)

Each `view-*.xax` is a program store (not a ledger transaction). `compiler/tests/test_view_element_types.py` checks the
verdicts and runs the accepted programs, each of which exits 0. They were made by a scratch script over the reference's
graph builder (not committed).

| Stores | Verdict of the native `verify` |
|---|---|
| `view-call-base`, `-offset-zero`, `-cast`, `-rebase-whole`, `-follow-single`, `-group-base` | accepted |
| `view-return-base`, `-offset-zero` | accepted |
| `view-lend-same-element`, `-same-record`, `-opaque-operand`, `-two-entries` | accepted |
| `view-call-field`, `-field-one`, `-group-field-one` | rejected with rule `HEAP-VIEW-CALL-BASE` |
| `view-return-field-one` | rejected with rule `HEAP-VIEW-RETURN-WHOLE` |
| `view-lend-record-element`, `-bits-element`, `-field-one`, `-offset-operand`, `-other-storage`, `-foreign-pointer`, `-two-entries-element` | rejected with rule `LEND-ENTRY-VIEW-LENT` |
| `view-lend-use-direct`, `-edge`: the entry is handed to a callee (there also over a block edge) that lends its view | accepted (ADR-559) |
| `view-lend-use-indirect-stack`, `-indirect-integers`, `-address`, `-aggregate`, `-sum`, `-return`, `-stored`: the entry is used by another operation, written to memory or returned (ADR-559); `-direct-unlent`: the callee that receives it lends no view | rejected with rule `LEND-ENTRY-VIEW-LENT` |
| `view-lend-use-long-identity`, `-longest-identity`: the entry's type identity has 200 and 4093 bytes, and an aggregate holds the entry | rejected with rule `LEND-ENTRY-VIEW-LENT` |
| `view-lend-use-identity-over-limit`: an identity of 16384 bytes, which the compiler does not read | rejected with rule `SER-ULEB-TERMINATED` |
| `view-lend-use-group`: a recursion group member hands the entry on by `call.group_member` | rejected with rule `GROUP-CALL-MEMORY-VIEWS-ONLY` (ADR-125) |
| `view-lend-operand-scalars`, `-forwarded-scalars`: a float and an opaque pointer stand beside the entry, in the function that has it or in a callee (ADR-559) | accepted |
| `view-lend-operand-tuple`, `-nested`, `-array`, `-sum`, `-tuple-integers`, `-forwarded`, `-received`: an aggregate or sum stands beside the entry, also in a callee and as a parameter (ADR-559); `-record`: a pointer to another record that holds a link (ADR-558) | rejected with rule `LEND-ENTRY-VIEW-LENT` |
| `view-lend-received`, `-edge`, `-forwarded`, `-two-entries`, `-twice`, `-own-entry`, `-group`, `-each-view`: a function lends a view that it received, and its graph does not name the entry's two types by itself (also over a block edge, through two more calls, with a second entry over the same view, twice in a row, with an entry that it makes, in a recursion group member, and two views each with its own memory) | accepted (ADR-559) |
| `view-lend-received-element`, `-extent`, `-extent-smaller`, `-offset`, `-own-storage`, `-two-views`, `-two-elements`, `-group-element`, `-group-extent`, `-crossed`, `-merged`, `-tuple`, `-no-view`: there, the entry reads another element type, more or fewer bytes than the view has, the pointer is not the view's base, two entries differ, the pointer of one view goes with the memory of another or comes from either view over block arguments, an aggregate holds it, or the function has no view; `-absent-types`: the store does not hold the two types that the entry's type names; `-not-a-pointer`: the first of them is no pointer type; `-longer-identity`: the identity has one byte more than a lend entry's | rejected with rule `LEND-ENTRY-VIEW-LENT` |
| `view-lend-received-stale-load`, `-stale-lend`, `-moved`: the memory token of before the lend or before the view moved on is used again | rejected with rule `MEMORY-EFFECT-LINEAR` |
| `view-lend-received-aliased`, `-slice`, `-readonly`: the caller passes one view twice, or a pointer into the view with the whole view, or the read-only pointer goes to a declaration that takes a writable one | rejected with rule `HEAP-VIEW-CALL-OWNER`, `HEAP-VIEW-CALL-BASE`, `FOREIGN-CALL-CONTRACT` |

## `address-*`: what `pointer.address` takes (ADR-560)

Each `address-*.xax` is a program store (not a ledger transaction). `compiler/tests/test_code_addresses.py` checks the
verdicts and runs the accepted programs, each of which exits 0. They were made by a scratch script over the reference's
graph builder (not committed).

| Stores | Verdict of the native `verify` |
|---|---|
| `address-data`, `-entry`, `-entry-slot`, `-indirect`, `-foreign-code`, `-lend-call` | accepted |
| `address-function`, `-function-empty`, `-function-long`, `-function-data`, `-function-unused`, `-function-parameter`, `-function-tuple`, `-function-slot`, `-function-slot-nested`, `-function-slot-array`, `-function-slot-sum`, `-lend`, `-lend-slot` | rejected with rule `MEMORY-ADDRESS-CODE-POINTER` |

## JVM library methods (ADR-528)

The ledger entry `0062-jvm-library-methods` makes the generated methods of every JVM library class private.

## `wasm-set-test`: chains of `x == constant` on Wasm (ADR-543, issues #299 and #300)

`wasm-set-test.xax` is a program store (a build snapshot for `wasm32-core-module-v2`), not a ledger transaction. Its
entry `(bits<32> k)` loops over 260 values and folds thirteen `or` chains into one result: white space, constants first,
narrow and wrapped values, windows of 31 and 32, and the shapes that keep their compares (two leaves, two values, an
ordered compare, a balanced tree, 64 bits). It was made by a scratch script over the reference's graph builder (not
committed). `GeneralBuildTests.test_raw_images` compares its results with the Python reference's module and checks that
a set test is in the driver's module.

## Evidence

EXECUTED 2026-12-25 in WSL 2 (Ubuntu 24.04) with C1, the compiler that the pinned 0061 seed builds from the driver with
both entries (25,442,394 bytes).

- `verify` of C1 accepts the driver and gives the verdicts above.
- NOT RUN with these entries alone: C2, the full suite. The release runs both on its candidate seed.
- `call-pass-through.xax`: the record of C1 (the pinned 0061 seed's build of the driver with this entry and the next ones
  of the release) equals the Python reference's diagnostic in every field, for all three commands. The issue's second
  program keeps its record, `MEMORY-PROVENANCE-PROVEN`.

## `termination`: a program declares that every function of it ends (ADR-536, issue #456)

The programs are built by `compiler/tests/test_native_termination.py` from a tooling-only description of each function;
no store is committed. Its cases are:

| Group | Cases | Verdict |
|---|---|---|
| Accepted loops | counting up and down, constant and larger steps, `<=` a constant, `!=`, signed, `add.wrap` of -1, test below the header, test at the bottom, two back edges, a joined condition, nested loops, a limit computed before the loop | accepted; each ends and runs natively |
| Wrap-around and limits | step zero; step 2 or 3 that can pass the limit; `<=` the largest value or a parameter; countdown by 2 to zero; `>=` zero; `==`; `!=` with step 2; a limit that moves or follows the counter; a limit computed from constants that wraps in the counter's width | `TERMINATION-NOT-PROVED-LOOP` |
| Loop shape | wrong direction; counter unchanged on one path; a path around the test; no exit; an inner loop that resets the outer counter or never ends | `TERMINATION-NOT-PROVED-LOOP` |
| Graph shape | a cycle with two entries | `TERMINATION-NOT-PROVED-IRREDUCIBLE` |
| Size | 4,096 and 4,097 blocks | accepted; `TERMINATION-NOT-PROVED-CAPACITY` |
| Calls (the `stack-base-*` stores of release 0060 and a mutual recursion group) | direct calls and `function.address` accept; indirect calls and recursion reject | `TERMINATION-NOT-PROVED-INDIRECT-CALL`, `-RECURSION` |
| Carrier | v2, v10 and another `xax-terminates` identity reject; `xax-terminate` is not the carrier | `TERMINATION-CARRIER` |
| Random | loops with perturbed tests, steps and limits, and random graphs, at width 4 | every accepted function ends on all 256 inputs |

The same file checks that `build` refuses a compile-time (`meta.*`) operation and that no target package lists one
(ADR-500 amendment 1, issue #460).

### Evidence

EXECUTED 2026-12-25, Linux x86-64 (WSL 2, Ubuntu 24.04). The compiler is the pinned 0061 seed's build of the driver with
the batch (25,500,682 bytes, SHA-256 `1ee658ee6b306ff0…`); the batch replaces `bsc_store`, `parse_graph` and `bsc_unit`.

- The compiler builds the same resolved request and the same bytes again (C1 = C2). It and the seed `verify` the changed
  driver.
- `test_native_termination.py`: 12 tests pass with the compiler. The random test also passes with 20,000 programs of each
  kind.
- 466 repository stores of up to 2 MB give the same `verify`, `resolve` and `build` results with the seed and with the
  compiler (300 verify, 49 build).
- Iteration bounds: a scratch variant of the compiler (not committed) wrote each loop header's bound into a record. Over
  2,424 random and named programs with 464 loops and 105,727 loop entries, no entry took its back edges more often than
  the bound, and 333 loops reached it.

The termination cases need the compiler with the batch; the pinned seed accepts the carrier's programs until a release
rotation includes it.

## `restricted`: the build request selects `restricted-v1` (ADR-540, issue #353)

The programs are built by `compiler/tests/test_native_restricted.py`; no store is committed. Each rejected program is
accepted without the profile (verification level 1), and rejected with levels 2 and 3.

| Group | Cases | Verdict |
|---|---|---|
| Level | 0 to 3; 4, 5, 127, 200 | accepted; `RESTRICTED-PROFILE` |
| Malformed request | wrong or missing references, a cut body, an overlong count in the request, its package or its entry | a structural rejection, not `RESTRICTED-PROFILE` |
| Target | a JVM target | `RESTRICTED-PROFILE` |
| Recursion | a mutual recursion group | `RESTRICTED-RECURSION` |
| Indirect | a foreign entry address; an interface address, a `call.indirect` of it, a `call.indirect` of a parameter | accepted; `RESTRICTED-INDIRECT` |
| Allocation | in the entry off cycles, released in place; in a callee; on a cycle of the entry; an argument member on a cycle and off it | accepted or `RESTRICTED-ALLOCATION` |
| Unused result | a call, foreign and float result dropped; returned or compared | `RESTRICTED-UNUSED-RESULT`; accepted |
| Counted loops | constant limits, up and down, `<=`, `!=`, signed, nested; a parameter or computed limit; every loop ADR-536 rejects | accepted; `RESTRICTED-LOOP-BOUND` |
| View walk | steps 1, 8, 2^32 and -1; steps 0 and above 2^32, a shifted offset, a 32-bit counter, no access, an access not on every iteration | accepted; `RESTRICTED-LOOP-BOUND` |
| Random | loops with perturbed tests, steps and limits, and random graphs, at width 4 | every accepted function ends on all 256 inputs |
| Handler | a board image whose handler graph drains until the device says so | `RESTRICTED-LOOP-BOUND` |
| Execution | a walk and a counted loop built with and without the profile: the same bytes; walks of step 1 and -1 end in the bounds trap; a rejected `build` | EXECUTED |

The pinned 0061 seed does not have the profile, so the tests skip until a rotation includes it; `XAXC` names a compiler
that does.

### Evidence (`restricted`)

EXECUTED 2026-12-25, Linux x86-64 (WSL 2, Ubuntu 24.04). The driver is release 0061's with the wrap-intent, termination
and restricted batches in that order; the compiler is the pinned 0061 seed's build of it (25,573,770 bytes, SHA-256
`47183bcca6e318bc…`).

- The compiler and the seed `verify` the edited driver. The compiler builds the same resolved request and the same bytes
  again (C1 = C2).
- `test_native_restricted.py` (20 tests) and `test_native_termination.py` (12 tests) pass with it. The random test of the
  restricted loop rule also passes with 4,000 programs of each kind. The restricted tests skip on the pinned seed.
- 466 repository stores of up to 2 MB give the same `verify`, `resolve` and `build` results with the seed and with the
  compiler (300 verify, 49 build).
- A counted-loop program built under the profile for `x86_64-windows-pe-v1` ran on Windows 11 x86-64 and returned its
  count, 100. It was built by the compiler with the restricted batch alone.
- `validate-tool/corpus.xax` built under the profile and ran on Linux (exit 80); the image equals the seed's.

NOT RUN: any AArch64, RISC-V, wasm32 or SPIR-V program under the profile; only their verdicts follow from the same graph
rules.

## Entry types and entry signatures (ADR-541)

[`test_entry_signatures.py`](../../../../tests/test_entry_signatures.py) runs these stores. "Entry type" is the foreign
entry type that `function.address` gives a function; "entry" is the function a build request names.

| Store | What it has | Verdict |
|---|---|---|
| `entry-type-plain` | entry type over a `bits<64>` parameter | accepted |
| `entry-type-data-pointer` | a data pointer parameter | accepted |
| `entry-type-tuple` | a tuple of `bits<64>` | accepted |
| `entry-type-code-pointer-result` | a result that is a code pointer, no such parameter | accepted |
| `entry-type-code-pointer` | a call-interface pointer parameter | `FOREIGN-CALL-CODE-POINTER` |
| `entry-type-second-parameter` | the same, as the second parameter | `FOREIGN-CALL-CODE-POINTER` |
| `entry-type-code-pointer-behind-pointer` | a pointer to a call-interface pointer | `FOREIGN-CALL-CODE-POINTER` |
| `entry-type-code-pointer-in-tuple` | a tuple that holds one | `FOREIGN-CALL-CODE-POINTER` |
| `entry-type-entry-address` | a `code-entry:` pointer parameter | `FOREIGN-CALL-CODE-POINTER` |
| `entry-type-opaque-function` | a `ptr<opaque<function>>` parameter | `FOREIGN-CALL-CODE-POINTER` |
| `entry-result-effects` | the entry takes an effect and returns it | accepted, exit 0 |
| `entry-result-affine` | a new affine resource | accepted, exit 0 |
| `entry-result-library` | a new linear resource from a package entry that no build request names | accepted, exit 0 |
| `entry-view-returned` | the entry takes a heap view and returns it | accepted |
| `entry-result-member` | a module member that nothing names as entry or export | accepted |
| `entry-result-export-received` | a Windows export that returns what it took | accepted |
| `entry-result-fresh` | a new contract-owned resource | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-result-releasable` | a new releasable resource that is not affine | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-result-doubled` | the one it took and a new one of the same type | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-result-group-fresh` | a recursion group member as entry; returns a new one | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-result-export-android` | an Android export that returns a new one | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-result-export-windows` | a Windows export that returns a new one | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-takes-resource` | the entry takes a contract-owned resource and returns it | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-takes-resource-group` | the same, the entry a recursion group member | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-view-handed-away` | the entry takes a heap view and does not return it | `RESOURCE-ENTRY-SIGNATURE` |
| `entry-view-other-form` | the same kind without the heap view's flags | `RESOURCE-ENTRY-SIGNATURE` |

`../0060/foreign-boundary-callback-machine-only`, accepted in release 0060, is now `FOREIGN-CALL-CODE-POINTER`.

The stores are Python reference builds. The rules are in the native verifier only (ADR-405).

## `signed-apk`: the content digest covers the whole APK (issue #564)

The releases 0060 and 0061 write a wrong APK Signature Scheme v2 content digest when the APK is larger than 4 MiB, and
Android refuses to install it. The ledger entry `0060-decode-limits-01` ended 24 loops of the APK signer after 4,194,304
steps. These loops count file offsets, not decoded items, so the digest left out the content past that offset. The ledger
entry `0062-apk-digest-length` removes those 24 limits. The test checks that a false length in the signing transport is
still rejected at once.

[`test_native_0062_signed_apk.py`](../../../../tests/test_native_0062_signed_apk.py) builds signed modules with libraries
from 4 KiB to 9 MiB and recomputes the digest and the signature.

EXECUTED 2026-12-27, Linux x86-64: a compiler of the ledger before this entry fails the test at 4 of the 6 sizes; the
compiler built from the changed driver passes at all of them, and C2 = C3.
`verify` gives the same exit status and record for the 568 committed stores as before. NOT RUN: Windows, and the install on a phone.

## AArch64 Linux: one symbol name declared with two signatures (issue #457)

The native AArch64 Linux emitter declined (exit 2) a program with two declaration objects of one library and symbol
name; the pinned seed does too. A C import now has one symbol and one thunk for all its declarations. A system call
declaration is checked and lowered for itself, and its thunk is dropped when an earlier one has the same bytes, so a
declaration with the allocator contract and one without it keep their own.

[`test_native_0062_two_declarations.py`](../../../../tests/test_native_0062_two_declarations.py) runs system calls by one,
two and three declarations on AArch64 under qemu-user, an emulator, and on x86-64, and both allocator forms of `mmap`.
The AArch64 images of the `write` programs and of the C import program are compared with the reference's. The C import
program is not run on AArch64: the build machine has no AArch64 glibc.

EXECUTED 2026-12-31, Linux x86-64: the test fails with the compiler of the ledger before this change and passes with the
compiler built from the changed driver, for which C2 = C3. `verify` gives the same exit status and record for the 596
committed stores as before, and 8 AArch64 images that both compilers build are byte-identical. The `xax.net.tcp` AArch64
harness with protocol 0 for both `socket` calls is declined by the old compiler and runs under qemu-user, an emulator,
with the new one. NOT RUN: AArch64 hardware, C imports on AArch64 (no glibc sysroot), Windows.
