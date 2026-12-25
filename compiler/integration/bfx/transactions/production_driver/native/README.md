# The production driver hosted on Windows, natively (2026-11-06)

BBC's driver follows the production driver. This directory rebuilds the Windows-hosted production driver from the
current production store with native transactions: the seed's `xaxc edit` applies them and `xaxc verify` accepts the
result. It does not use the Python porter that wrote `../1_windows_host.edit` for ledger 0003, whose root no longer
exists.

| Step | Applies to | Result root |
|---|---|---|
| `1_windows_host.batch` | the production driver after ledger 0015, root `d1beeea0…3604` (blob `fc32dfd8`) | `ad201ea4…63f3` |
| `2_pe_target.edit` | that result | `b4273875…2827` |

1. **`1_windows_host.batch`** is a native batch.
   - It supplies 30 objects with `define`'s `object` form (ADR-375, ADR-378):
     - five types: `bits16`, a resource type, and stack `ptr<bits32>`, `ptr<bits64>`, `ptr<bits16>`;
     - the Win64 declarations: `VirtualAlloc`, `ExitProcess`, `VirtualFree` per (pointer, view) type pair, and the
       msvcrt and kernel32 functions the adapters call.
   - It defines BBC's six host adapters (`read`, `write`, `open`, `close`, `argc`, `argcopy`) from their views.
   - It redefines the entry from its own view, rewritten by `port_main.awk` with `main_map.txt`, and installs it with
     `replace`.
   - The objects and adapters are those of the ledger-0003 port, copied as they are. The two `VirtualFree`
     declarations for view types that ledger 0005 introduced (`45de6fb2`, `47768124`) are the `ed7f465b:dfec0616` one
     with the view type replaced.
2. **`2_pe_target.edit`** is an XAXEDIT1 record written by `replace_reference.sh`. It makes the module's target
   `x86_64-windows-pe-v1`, with the growable accesses (operations 77 and 78) in its list. The driver has used them
   since ledger 0009, and ADR-371 put them in the Linux lists only.

**`port_main.awk`** maps each Linux host call of the entry's view to its Windows form:
- `mmap` becomes `VirtualAlloc(0, n, MEM_COMMIT|MEM_RESERVE, PAGE_READWRITE)`;
- `munmap` becomes `VirtualFree(p, 0, MEM_RELEASE)`, its `bits32` result widened;
- `openat`, `read`, `write` and `arg_copy` become the adapters, which take and give back the view token of the memory
  they touch. Later uses of that token take the returned one, and the results are renumbered;
- `close`, `argc` and `exit_group` keep their operands.

On ledger 0003's entry it reproduces the old port's entry exactly (with type handles named by CID).
`vtypes.awk` lists each host call's operand types; it keys the `VirtualFree` map.

**Build and check.** A build request for the result (its module's entry, the PE target), the seed's `resolve` and
`build`: `xaxc.exe`, 33,202,176 bytes, SHA-256 `be6ea1d3…`. Under wine its `edit` listing and `verify` match the
Linux compiler's. Under wine it also resolves and builds the production compiler's request
(`bootstrap/seed/xax_compiler_request.xax`, ledger 0015) in 5 minutes. The result is byte for byte the Linux
x86-64 seed (`33046fc4…`), so the Windows-hosted driver compiles exactly as the Linux one does.

`tests/test_bbc_windows_host_port.py` replays the two steps with the seed. It starts from the production driver blob
`fc32dfd8` (from git) and checks the roots and `verify`.

## BBC's layer

BBC's own layer goes on top in native batches. It comes from the committed `../../../bbc.xax` (2026-11-07): the first
port took it from the ledger-0003 staged record `../2_bbc_layer.edit`, an older layer whose framing expected the host
request of 2026-10-21, so every compile's edit step was rejected (`WORKSPACE-EXPECTED-ROOT`).

- `layer.sh <bbc.xax> <W2 store> <work>` writes `layer_functions.batch`:
  - `layer.py` finds the layer: what BBC's entry reaches before the driver (functions W2 holds, and the entry's
    callees with 24 or more parameters: the driver entry and its four variants);
  - each function's view goes through `portable.awk` (a layer function becomes `@L_<cid8>`, any other callee its
    CID), callees before callers (`tsort`);
  - then four `@STUB` places for the variants, `helpers.batch` (the compile steps' argument helpers and argument
    counts), and BBC's entry, `entry.view`: the store's entry without the graph proof cache (its 64 MiB reservation,
    passed to the step entries, is not carried).
- **Batch 3a** supplies the layer's declarations and types (`layer_objects.batch`) and defines the layer, with four
  distinct stubs in place of the driver entry variants. Then `replace` makes BBC's entry (the batch's last
  definition) the module's.
- `variants.sh` then replaces each stub with its variant, one batch each (`variant.awk` on that store's own main view):
  - all four variants reserve 17 of the 22 allocation sites with `MEM_RESERVE`/`PAGE_NOACCESS`;
  - the three `compile` steps call their argument helper instead of `arg_copy`, their own argument count instead of
    `argc` (resolve 4, edit and build 5: the main reads `argc` once), and `SetLastError` instead of `ExitProcess`.
  - One batch for all of it would exceed the driver's 16 MiB file view (`DRIVER-FILE-CAPACITY`).
- **Result** on the production driver after ledger 0019: root `1a582526…`, 72.3 MB, verified; it is now
  `../../../bbc.xax`. The seed builds `bbc.exe` in under 4 minutes (35,956,736 bytes). On the way, `build` first
  rejected the port (`NATIVE-CALL-ARITY`, fixed by ledger 0016), ran for hours (ledger 0017), filled the image buffer
  (ledger 0018) and passed `VCAP` (ledger 0019).

## Rebuilding BBC's driver after a production transaction (2026-11-12)

`rebuild.sh <production driver store before> <batch> <BBC driver store> <out>` applies one production ledger
transaction to BBC's store: the transaction's own batch through `xaxc edit`, then `xaxc verify`. It rewrites only the
batch's store handles (the root line; a production handle `F<n>` becomes the function's CID as an entity, or BBC's
handle on the function line and in `replace`). The edit engine rebuilds every caller, so BBC's entry and its four
driver entries follow without being named. It runs sh, grep, cut, sed, sort and `xaxc`; no Python and no awk.

It replaces the from-scratch rebuild below, which needed `cids.py`, `port_main.awk`, `main_map.txt`, `variants.sh`
and `variant.awk` (removed; they are in git history). Check that it makes the same store: ledgers 0024 (two
transactions) and 0025 applied in order to the `bbc.xax` of ledger 0023 (blob `deca732e`) give the `bbc.xax` the old
rebuild made after ledger 0025, byte for byte (SHA-256 `d01ec218…`), in 3.5 minutes per transaction where the old
rebuild took 32.

`../../../bbc_request.xax` is BBC's build request (the module's entry and PE target, as `compiler_request` makes one).
Run `rebuild.sh` on it with the same batch, then `xaxc resolve bbc_request.xax <snapshot>` and `xaxc build <snapshot>
bbc.exe <provenance>`. It replaces `tools/request.py`: ledger 0026 applied to the request of the previous `bbc.xax`
equals the request made for the new one, byte for byte (SHA-256 `48099bcf…`).

Ceiling: a batch that names the production entry itself declines (exit 2): BBC's entry is that function's Windows
form. Such a transaction needs its own native batch for BBC's entry, written from BBC's view of it. The layer tools
(`layer.sh`, `layer.py`, `portable.awk`, `cnorm.awk`, `vtypes.awk`, `dump_objects.py`) are removed too: a change to
BBC's layer is a native batch on `bbc.xax`, written from `xaxc edit`'s view of the function. `tools/*.py` and the
`importer_split` awk files are still Python and awk; nothing in the rebuild runs them.

## Rebuilding BBC's driver from any production driver (superseded 2026-11-12)

`rebuild.sh <production driver store> <work directory>` ran every step with the seed and ended with `xaxc verify` of
`<work>/bbc.xax`:
1. the Windows-host batch, with the entry ported by `port_main.awk`;
2. the PE-target record;
3. batch 3a, BBC's layer with stubs;
4. the four variant batches (`variants.sh`).

Its inputs are portable: they name driver functions by CID, not by store handle, and the eager entry by `@MAIN`.
- `windows_objects.batch`: Win64 declarations and types;
- `adapters.batch`: the six host adapters;
- `layer_objects.batch`: BBC's declarations and types;
- `layer_functions.batch`: the 32 layer functions in call order, `@STUB` marking the variants' places, from
  `portable.awk` over the 0003 views;
- `main_map.txt`, `pe_target_growable.hex`.

`cids.py` only reads the CIDs a listing does not show: module, target, entry, and stubs.

**First run** on the production driver after ledger 0016: BBC's driver root `b032947f…`, 72.4 MB; `verify` accepts
it.

## Release 0044: two transactions that name the production entry (2026-11-27)

Thirty of release 0044's 32 driver transactions follow with `rebuild.sh`. The other two redefine the production entry,
which BBC holds only as its five Windows entry variants (the functions that reserve the workspace view), so each got
BBC's own native batches, applied by the 0044 candidate's `xaxc edit` and accepted by `xaxc verify`:

- `0044-edit-engine-limits-4` changes two constants of main (82,575,360 to 132,907,008). In BBC that is one batch per
  variant with two `const` mutations, at the same nodes as in main (`N27252`, `N27280` in each variant's view).
- `0044-workspace-8gib` gives main the 8 GiB workspace and replaces the 2 GiB view type by CID. BBC's form of it does
  the same to all five variants: their workspace offsets and clamps as in the production main, the two 8 GiB
  reservations, and their `VirtualFree` declaration for the workspace view supplied again with the 8 GiB type. As one
  batch it is 30 MB (`DRIVER-FILE-CAPACITY`, 16 MiB), and the type replace alone already passes the engine's preimage
  limit on BBC's 72 MB store (`DRIVER-EDIT-CAPACITY`, 2^26). It is split into six batches:
  1. four variants become stubs that return their parameters (each with its own constant, so their CIDs differ);
  2. the type replace and the fifth variant's 8 GiB form, as the production batch does for main;
  3. each other variant's 8 GiB form in place of its stub, its callees named by the CIDs the second batch gave them
     (read from the fifth variant's new view, call by call).

## Release 0047: one transaction that names the production entry (2026-11-29)

Six of release 0047's seven driver transactions follow with `rebuild.sh`. `0047-android-shared-3` changes main: the
Android program's mode word gets bit 2 of `SG_SIGNED` on both calls, and signing needs `SG_SIGNED` = 1. BBC holds
that code in one of its entry variants (the build path; the variant that reads `SG_SIGNED`). Its block labels are
main's (`B1621`, `B1699`, `B1755`) but its node labels and type handles differ, so BBC got its own native batch for
it: the same three edits at that variant's nodes (`N35946`, `N36795`, `N37610`-`N37612`; the work view is `T12`, the
bits-1 type `T20`). It was applied by `xaxc edit` and accepted by `xaxc verify` on both `bbc.xax` and its request.

## Release 0048: the store-load binary search names the production entry (2026-11-30)

`0048-store-load-binary-search` rewrites the five inlined reference-resolution loops of main (blocks `B403`/`B404`,
`B420`/`B421`, `B441`/`B442`, `B1316`/`B1317`, `B1435`/`B1436`) and adds the helper `cidcmp` (`e5ad5933…`). All five
of BBC's entry variants hold those loops at the same block labels, so each gets the same rewrite at its own nodes:
one batch per variant (a batch with two variants passes the edit engine's text capacity, `DRIVER-FILE-CAPACITY`),
applied in order, the first also defining `cidcmp` and the later four naming it by CID; callees are named by CID, as
`rebuild.sh` does. All five apply with `xaxc edit` and the result passes `xaxc verify`, on `bbc.xax` and on its
request.

## Release 0049: the int32 front end names the production entry (2026-12-03)

Eleven of release 0049's thirteen driver transactions follow with `rebuild.sh` (`0049-jvm-class-a`, `-b`,
`0049-int32-front-end-a`, the four `0049-int32-labels-*` and the four `0049-int32-branches-ranges-*`). The other two,
`0049-int32-front-end-b` and `-c`, change main: its four CFG-input bases (160 MiB to 2^28 + 20 MiB), and its CFG input
view from 64 MiB to 128 MiB (the two allocation sizes, the two `heap.view` extents, a new view type that replaces the
old one by CID). BBC's form does the same to all five entry variants (`F104`, `F473`, `F589`, `F595`, `F747` of the
front-end-a store). As one batch it is 30 MB (`DRIVER-FILE-CAPACITY`); the type replace alone fails
`HEAP-VIEW-TOKEN-TYPE`, and one variant without the type fails `GRAPH-CALL-CONTRACT`, because the callees take the
view. So it was applied as in release 0044, in nine batches:

1. four variants become stubs that return their parameters (each with its own constant);
2. the fifth variant's new form, the new type and `replace` of the old one, and BBC's foreign declaration whose input
   is the CFG view (`ebd4b805…`) supplied again with the new type (`d6a5787c…`; production's `@rel` does the same);
3. each other variant's new form in place of its stub, its callees named by the versions the second batch made (read
   from the fifth variant's old and new views, call by call), and the functions and the declaration that only the
   stubbed variants reach supplied again: after step 1 nothing reached them, so the store had dropped them.

Every batch applies with `xaxc edit` and the end store passes `xaxc verify`, on `bbc.xax` and on its request. Then the
three [`transactions/int32/`](../../int32/README.md) batches apply on the rebuilt stores.

The fourteenth transaction, `0049-int32-cfg-result` (ADR-442 amendment), changes two constants in main: where it
reads the CFG program's result (`8388675` to `16777283`). BBC's form is five batches of two `const` edits, one per
entry variant (nodes `N13594` and `N13876` in each), with each handle looked up again by CID after the previous edit.
They apply after the `transactions/int32/` batches, on both stores, and each end store passes `xaxc verify`.

## Release 0050: three driver transactions (2026-12-04)

All three of release 0050's driver transactions follow with `rebuild.sh`, in ledger order: `0050-shl-zero`,
`0050-oi66-indirect-proof` and `0050-oi67-provenance`. The two `-typing` batches change the typing store, which BBC
does not hold. Each step applies to `bbc.xax` and to its request, and the end store passes `xaxc verify`. `bbc.exe`
built from the request with the 0050 Windows candidate compiles BBC's `tests/*.bf` at `-O1`. The programs it
produces print the same output as those from the 0049 `bbc.exe`.

## Release 0051: one driver transaction (2026-12-04)

Release 0051's driver transaction `0051-oi68-indirect-bounds` (OI-68) follows with `rebuild.sh`. Its `-typing` batch
changes the typing store, which BBC does not hold. The step applies to `bbc.xax` and to its request, and both end stores
pass `xaxc verify`. `bbc.exe` built from the request with the 0051 Windows candidate compiles BBC's `tests/*.bf` at
`-O1`. The programs it produces print the same output as those from the 0050 `bbc.exe`.

## Release 0052: five driver transactions (2026-12-05)

Release 0052's driver transactions follow with `rebuild.sh`, in ledger order: `0052-oi69-call-interface`,
`0052-oi69-jvm-call-interface`, `0052-sub-zero`, `0052-store-forwarding` and `0052-oi69-native-rules`. Their
`-typing`, `-android`, `-jvm` and `-x86-64` batches change stores BBC does not hold. Each step applies to `bbc.xax`
and to its request, and both end stores pass `xaxc verify`. `bbc.exe` built from the request with the 0052 Windows
candidate compiles BBC's `tests/*.bf` at `-O1`. The programs it produces print the same output as those from the
0051 `bbc.exe`.

## Release 0053: two driver transactions and the JNI-IO target (2026-12-09)

Release 0053's driver transactions follow with `rebuild.sh`, in ledger order: `0053-f1-direct-lifetime` and
`0053-foreign-nonempty`. Their `-typing` batch changes a store BBC does not hold. Each step applies to `bbc.xax` and
to its request, and then the [`transactions/jio/`](../../jio/README.md) batches (issue #342) apply on top. Both end
stores pass `xaxc verify`. `bbc.exe` built from the request with the 0053 Windows candidate compiles BBC's
`tests/*.bf` at `-O1`. The programs it produces print the same output as those from the 0052 `bbc.exe`.

## Release 0054: two driver transactions (2026-12-10)

Release 0054's driver transactions follow with `rebuild.sh`, in ledger order: `0054-stored-provenance` and
`0054-fold-unsigned-compare`. Their `-typing` and `-x86-64` batches change stores BBC does not hold. Each step applies
to `bbc.xax` and to its request, and both end stores pass `xaxc verify` (the pinned 0053 Windows seed).

## Release 0055: eleven driver transactions, the entry's size report left out (2026-12-12)

Release 0055's eleven driver transactions follow with `rebuild.sh`, in ledger order. Four of them change the production
entry and the size-report printer only the entry calls (`@rout` and its host wrappers for open, write, close and exit),
which BBC does not hold: BBC's entry is its own Windows variants. Those parts were taken out of each batch before
`rebuild.sh`: a define was dropped when it calls a production function BBC lacks, or a dropped define, and a `replace`
when its target or its define was dropped; no kept define calls a dropped one. Dropped: `0055-size-report`'s `@main`
and `@rout`, and the `@rout` of `-containers` (nothing else in it), `stack-bound` and `import-sites`. Everything else
applied. Porting the entry's size report into BBC's variants is #395.

Both end stores pass `xaxc verify` (`bbc.xax` `4ac3a5db…`, `bbc_request.xax` `2a88161a…`), and the production chain
ends at the release driver. EXECUTED, Windows 11: `bbc.exe` `2446c358…` (26,463,744 bytes, 235 s) from the request
with the 0055 Windows seed. Against the 0054 `bbc.exe` `e78c59d8…`: 96 of 96 `bind` outputs equal (8 programs, the
six targets, `-O0` and `-O1`), and BBC's four `tests/*.bf` at `-O1` compile to the same executables byte for byte.

## Decision: BBC's entry does not carry the size report (#395, 2026-12-17)

BBC's entry keeps no size report. The 0055 transactions' `@main` and `@rout` parts stay out of BBC's variants. Later
production transactions that change only the size report are left out the same way.

- Nothing asks for it. BBC's commands are `bind` and `compile`, and neither prints a size report. The report belongs to
  XAX's own `xaxc` entry.
- Porting it would add `@rout`, four Windows host wrappers and a dispatch to each of the five entry variants. That code
  would never run.
- If BBC gains a command that needs the report, that command brings the port with it.


## Release 0056: sixteen driver transactions (2026-12-17)

Release 0056's sixteen driver transactions follow with `rebuild.sh`, in ledger order, from `0056-h1-host-families`
to `0056-h1-record-word`. Their `-x86-64` twins change a store BBC does not hold. None changes the production entry,
so every batch applied whole. Each step applies to `bbc.xax` and to its request. Both end stores pass `xaxc verify`
(`bbc.xax` `80f51323…`, `bbc_request.xax` `e1254c5e…`), and the production chain ends at the release driver.

EXECUTED, Windows 11: `bbc.exe` `08ef4218…` (28,617,728 bytes) from the request with the 0056 Windows seed. Against
the 0055 `bbc.exe` `2446c358…`: 96 of 96 `bind` outputs equal (8 programs, the six targets, `-O0` and `-O1`), and
BBC's four `tests/*.bf` at `-O1` compile to the same executables byte for byte.

## Release 0056, rotations 2 and 3: BBC stays at the first rotation's store (2026-12-17)

The release's later driver transactions do not follow. `rebuild.sh` applies `0056-edit-member-1`, but after
`0056-edit-member-2` the store (78,249,898 bytes) passes the driver's 1 GiB decoded-graph stream, so `verify`, `edit`
and `resolve` decline (exit 2). BBC holds five near-copies of the driver's `main`, so it reaches that limit about 11.5 MB
before the production driver ([issue #449](https://github.com/MrxSiN/XAX/issues/449); `XAX_OPEN_ISSUES.md` OI-70,
"N7 follow-up"). `bbc.xax` and `bbc_request.xax` therefore stay at the first rotation's stores. The `member` line and
the driver's move to H1 members add nothing that BBC's compile steps use.

EXECUTED, Windows 11: the release's final Windows seed (`0056-3`, `5e8db73c…`) builds `bbc.exe` `08ef4218…` from that
request, byte for byte the first rotation's.

## Release 0057: the 2 GiB decoded-graph views (2026-12-18)

With the release's first build (the 0056-3 seed's build of the candidate request) as `XAXC`, BBC follows the rest of
release 0056 and release 0057. Each step applies to `bbc.xax` and to its request, in this order:

1. `0056-edit-member-1` to `-3` follow with `rebuild.sh`. `0056-wp6-D1` to `-D9` do not: they replace the Linux
   system-call declarations, the host function and the production entry's H1 form, which BBC does not hold
   (`WORKSPACE-BATCH-REPLACE`). They add nothing BBC's compile steps use ([ADR-480](../../../../../../XAX_DECISIONS.md)
   Limits).
2. `0057-graph-stream-2gib` redefines the production entry, so it gets BBC's own form, split as in release 0044: four
   variants become stubs; the type replace, the `VirtualFree` declaration with the 2 GiB type and the fifth variant's
   2 GiB form; then each other variant's 2 GiB form in place of its stub. Their callees are mapped by structural hash
   from the fifth variant's new view, and the three callees the stubs left unreferenced are supplied again.
3. `0057-graph-stream-bounds-01` to `-22` and `-24` follow with `rebuild.sh`. `-23` changes four constants of the
   production entry (the stream capacity, 2^27 − 64 to 2^28 − 64), so BBC applies it as one `const` batch per variant,
   at the same constants.

Both end stores pass `xaxc verify` with the release's Windows seed (`bbc.xax` `52102a25…`, 78,219,951 bytes;
`bbc_request.xax` `298d70d3…`). EXECUTED, Windows 11: that seed (`0057`, `ead142ec…`) builds `bbc.exe` `3cbdc313…`
(28,712,448 bytes) from the request. Against the 0056 `bbc.exe` `08ef4218…`: 96 of 96 `bind` outputs equal, and
BBC's four `tests/*.bf` at `-O1` compile to the same executables byte for byte, with the same output. The same seed
builds release 0056's request to `08ef4218…` byte for byte.

## Release 0058: a frame-path call takes the result after a leading borrowed view (2026-12-18)

With the release's first build (the 0057 Windows seed's build of the candidate request) as `XAXC`,
`0058-frame-leading-borrow` follows with `rebuild.sh` on `bbc.xax` and on its request. Its x86-64 twin is skipped as
usual. Both end stores pass `xaxc verify` with the release's Windows seed (`bbc.xax` `3cc9bf2a…`, 78,224,430 bytes;
`bbc_request.xax` `5084cd73…`).

EXECUTED, Windows 11: that seed (`0058`, `aef28711…`) builds `bbc.exe` `5bae4de7…` (28,715,008 bytes) from the
request. Against the 0057 `bbc.exe` `3cbdc313…`, which the 0057 seed still builds byte for byte from 0057's request,
all 132 `bind` outputs are equal (BBC's 11 `.bf` files, the six targets, `-O0` and `-O1`). BBC's four `tests/*.bf`
at `-O1` compile to the same executables byte for byte.

## Release 0059: PE subsystem, Android services, window procedures (2026-12-19)

Release 0059's six driver transactions follow with `rebuild.sh`, in ledger order: `0059-pe-subsystem`,
`-service-subclass`, `-listener-permission-writer`, `-listener-permission`, `-wndproc-entry` and `-wndproc`. Their
Android, typing and x86-64 twins change stores BBC does not hold. None names BBC's entry, so every batch applied whole,
to `bbc.xax` and to its request, with the release's Linux seed as `XAXC`. The production stores before
`-listener-permission` and `-wndproc` are not in git; applying the batch before each to the store before it gives
exactly the ledger's blobs (`3774f143…`, `86a7b460…`). Both end stores pass `xaxc verify` with the release's Windows
seed (`bbc.xax` `fc7db9db…`, 78,306,838 bytes; `bbc_request.xax` `4e1f4f2b…`).

EXECUTED, Windows 11: that seed (`0059`, `6c569cfc…`) builds `bbc.exe` `5865ff54…` (28,780,032 bytes) from the
request. Against the 0058 `bbc.exe` `5bae4de7…`, all 132 `bind` outputs are equal (BBC's 11 `.bf` files, the six
targets, `-O0` and `-O1`). BBC's four `tests/*.bf` at `-O1` compile to the same executables byte for byte, with the
same output and exit status.

## Release 0060: forty-three driver transactions, three of them in the entry (2026-12-25)

Release 0060's 43 driver transactions, the `LEDGER` lines after release 0059's ledger (blob `f90034d4`), follow in
ledger order, from `0060-packed-container` to `0060-edit-member-target`, on top of the
[`int32` batches](../../int32/README.md) of #455. Their typing and target twins change stores BBC does not hold. They
apply to `bbc.xax` and to its request with release 0060's first Linux seed (`c16dc49c…`) as `XAXC`. A production
store that is not in git is the store before it with that transaction's batch applied, and has exactly the ledger's
blob.

Forty follow with `rebuild.sh`. Three change the production entry, so each got BBC's own form for all five entry
variants, one batch per variant:

- `0060-checked-01-node-range` raises one constant (78 to 95): one `const` batch per variant.
- `0060-bounded-stack` adds two calls to the entry (`@bsc_store` in `B523`, `@bsc_unit` in `B707`).
- `0060-checked-wrap-intended` adds one call (`@xax_wrap_intended` in `B1678`).

For the last two, each batch holds the production batch's helper definitions and the variant's view with the same calls
at the same blocks and the same operands moved to their results. The generator, applied to the production entry itself,
gives the production batch's entry line for line. It is a scratch tool (not committed). The size report stays out, as
before.

At the end both stores hold the same 1,227 functions: by CID, the release driver's 1,179 except seven (the entry, the
size report and its five host wrappers), and 55 of their own. EXECUTED, Linux x86-64: both pass `xaxc verify`
(`bbc.xax` `bf03ecc0…`, 79,148,351 bytes; `bbc_request.xax` `50ad2165…`, 79,148,660 bytes).

EXECUTED, Windows 11: the Windows seed of candidate `0060-2` (`e782bfcd…`), whose driver has all 43 transactions,
verifies both stores and builds `bbc.exe` `2f97897d…` (28,807,168 bytes) from the request. Against the 0059 `bbc.exe`
`5865ff54…`, built again from 0059's request with 0059's seed:

- All 132 `bind` outputs are equal (BBC's 11 `.bf` files, the six targets, `-O0` and `-O1`), and BBC's four
  `tests/*.bf` at `-O1` compile to the same executables byte for byte. In the byte profile, `tests/loops.bf` also gives
  the same artifacts for the five other targets at both levels. So 0060's code generation changes none of these.
- The differences are in `--cells int32`, which the [`int32` batches](../../int32/README.md) of #455 changed. On 41
  programs, all `-O0` `bind` outputs are equal; at `-O1` 3 are equal and 38 differ, because the record is folded now.
  The `windows-x86_64` programs of the 0059 `bbc.exe` at `-O1` and of the new one at `-O0` and `-O1` give the same
  output and exit status as the 0059 `-O0` programs (171 runs). The `windows-x86_64-io` DLL, which 0059 declines
  (exit 4), gives the same status (4 and 5 as 7 and 8) and, on status 0, the same output (114 runs).
  `android-arm64-io` and `android-arm64-jio`, declined by 0059 too, now build.

BBC's checks with the new `bbc.exe`, on a copy of BBC at `8fdf3bb`, all pass: the program fixtures (12), `fold.bf` built
natively on `fold-cases.json` (74), `emit-bfx -O1` on the same cases (37), `compiler.bf` on the `tests/bfx` requests
(24), the `stream_chunks` cases (20), `frame_source.bf` (6), the `tests/compile` cases through `check` and `emit-bfx`
(16), the depth-512 programs (4), the byte-profile callback DLL on `basic` and `loops`, and the error paths (6). The
harness is scratch code (not committed).

BBC's check tool, `tools/xax_bbc_check.xax` built by the same seed, gives for `windows-x86_64` 186 of 186 compiles (93
programs at `-O0` and `-O1`), every run with the expected output and exit status, and 5 of 5 error paths. It had no
phone: a program that does nothing stood in for `adb`, so its `android-arm64` compiles all exit 0 and its Android run
results count for nothing.

NOT RUN: Android artifacts on a device, the JNI forms from Java, and the ThreadsHideAds programs (their sources are not
in BBC).

## Release 0061: Wasm control flow, SPIR-V loops, short-loop placement (2026-12-25)

Release 0061's four driver transactions follow with `rebuild.sh`, in ledger order: `0061-wasm-local-reuse`,
`-wasm-structured`, `-spirv-versioned-loops` and `-short-loop-placement`. The x86-64 twin of the last changes a store
BBC does not hold. None names BBC's entry, so every batch applied whole, to `bbc.xax` and to its request, with the
release's Linux seed as `XAXC`. EXECUTED, Linux x86-64: both pass `xaxc verify` (`bbc.xax` `ff722dc9…`, 79,289,855
bytes; `bbc_request.xax` `a3ff21b3…`, 79,290,164 bytes).

EXECUTED, Windows 11: the release's Windows seed (`0061`, `8490916f…`) builds `bbc.exe` `212e53be…` (29,309,440 bytes)
from the request. Against the 0060 `bbc.exe` `2f97897d…`, built again from 0060's request with 0060's seed:

- All 132 `bind` outputs are equal (BBC's 11 `.bf` files, the six targets, `-O0` and `-O1`).
- Of BBC's four `tests/*.bf` compiled at `-O1` for the six targets, the 16 Android artifacts are equal. The 8 Windows
  ones differ, because ADR-527 moves short loops: instruction by instruction, each has the same instructions, jump
  targets and constant data, and only filler differs. The four `windows-x86_64` programs give the same output and exit
  status as before.
- BBC's check tool, `tools/xax_bbc_check_windows.xax` built by the same seed, gives for `windows-x86_64` 186 of 186
  compiles, every run with the expected output and exit status, and 5 of 5 error paths. A program that does nothing
  stood in for `adb`, so its Android run results count for nothing.
- With `--cells int32`, all 132 `bind` outputs are equal, and the 22 `windows-x86_64` programs (`-O0` and `-O1`) give the
  same output and exit status. `check` and `emit-bfx` on the 11 `.bf` files and BBC's `tests/compile` requests, and
  `info` on its `.bfx` files, give the same output and exit status (90 calls).

NOT RUN: Android artifacts on a device (their bytes did not change), and BBC's `tests/bfx` and `stream_chunks` cases.
