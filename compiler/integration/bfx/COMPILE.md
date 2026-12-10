# Unified BBC compilation

`compile.xax` is the single supported public BBC source compilation entry.
Its `compile_bfx` function calls the existing BBC Brainfuck filtering, validation,
run-packing and clear algorithms. `source.xax` and `pack.xax` are private
components. The bounded BF compiler is a private seed/reference, not a second
public source workflow. The BFX wire format and shared strict decoder are unchanged.

## Typed interface

Four distinct initialized writable borrowed views, in order:
source/work 268,500,992; record 268,435,466; output/work 268,500,992;
tape/work 268,500,992 bytes, reserved and committed on touch (since issue #265; see the last section). Pointer/view/memory tokens accompany each pointer.
Raw pointers alone establish none of the ownership or lifetime preconditions.

Set source/work u32 actual frame length at offset 0 and u32 optimization level
at offset 4. At offset 65,531 place `source_length:u32le || source || 01`.
The declared length counts binary bytes, including NUL and FF. Actual length
must equal declared length plus five. The maximum source is 268,435,456 bytes (issue #265; 1,048,576 before).
The coordinator validates the complete frame before moving its source bytes
one byte right, in reverse order, for the private chunk ABI.

Return `(record_bytes << 32) | status`: 0 success, 1 framing, 2 brackets,
3 capacity, 4 unsupported level/internal component failure. Failure length is
zero; discard provisional buffers. Framing/configuration failures tested by
this interface leave every buffer untouched. Check order: physical frame
range, declared source capacity, exact frame length, terminator, supported
level, pre-optimization instruction capacity, bracket validity. Only sticky
bracket status is deferred across chunks; component/framing failures are immediate.

O0 preserves primitive instructions. O1 packs arithmetic and monotone moves
through `stream_runs.bf`, then applies `optimize.bf` when packed count is at
most 3,840. Larger modules conservatively retain clear loops. O2/O3 are rejected.
Source validation remains `stream_chunks.bf`; no native parser or optimizer
substitutes for it. Record output is provisional until success. The CLI and
importer use the same strict decoder before publication/import.

## Native Windows command

`compile_windows.xax` contains one native Windows process host. Commands:

```text
bbc emit-bfx [-O0|-O1]     raw binary source stdin, BFX stdout; default O1
bbc check                 raw binary source stdin, no success output
bbc info                  BFX stdin, instruction count stdout
```

Exits: 0 success; 1 invalid source/BFX; 2 resource capacity; 3 I/O failure;
4 usage/unsupported level. Errors write stderr and publish no BFX. An OS write
may fail after a prefix; callers must discard output on nonzero exit. Every
ordinary completion explicitly frees all seven allocations (4,001,802 declared
bytes). Allocation-failure and forced-short-write injection are not claimed.

These commands execute without Python. Executable compilation is the later
[`bbc compile`](#native-source-to-executable-compilation--2026-10-21) command;
library packaging is not implemented. Bootstrapping `bbc.exe` itself still uses
the unchanged generic SDK.
The Android shared component executes on-device; the CLI host is Windows-only.

## Bootstrap the Windows command with the generic SDK

Run the following generic API recipe from XAX `compiler/src`, with Python 3.13
on Windows x86-64. It builds into ignored BBC `build/` when that output is selected.
This is initial toolchain bootstrap, not the runtime of the commands above.
Existing five-machine-argument BF calls need the disclosed generic inlining
configuration. All original canonical graphs are fully verified first.

```python
from pathlib import Path
import xax_compiler as c
import xax_inline as I
from xax_x86_64 import _compile_native_with_target
from xax_pe import emit_pe_executable
p = Path('../integration/bfx/compile_windows.xax')
r = c.StoreReader(p.read_bytes(), proof_cache=c.ProofCache())
c.verify_store(r)
entry = bytes.fromhex('6b9b179df6db4b53aa04c9ece994e3a381548f69bcc31b1464c2bb540e02fe03')
views = {o.cid: c.parse_function_graph(o, r.get)
         for o in r.objects() if o.kind == c.Kind.FUNCTION}
for cid, view in tuple(views.items()):
    blocks, first = I._lift(view)
    sites = [(b, i) for b in blocks for i, n in enumerate(b.nodes)
             if n.node.operation == c.Operation.CALL_DIRECT
             and len(c._decode_function_interface(n.node.entity, r.get)[1]) == 11]
    if not sites:
        continue
    for b, i in reversed(sites):
        I._splice(blocks, b, i, views[b.nodes[i].node.entity.cid])
    while (I._merge_blocks(blocks, first) or I._thread_jumps(blocks, first)
           or I._store_truncations(blocks, r.get) or I._local_parameters(blocks, first)
           or I._dead_code(blocks)):
        pass
    views[cid] = I._lower(view, I._layout(blocks, first), first)
image = _compile_native_with_target(
    r, entry, c.x86_64_windows_pe_target(), verified=True, views=views,
    prefetches={cid: {} for cid in views})
Path('bbc.exe').write_bytes(emit_pe_executable(image))
```

`unified_compilation_evidence.json` records graph roots, exact transactions,
final image hashes, native regression cases, self-compilation and limitations.
The expected SHA-256 of this recipe's executable is recorded there.

## Transaction provenance

The baseline is XAX 9214bfbc3b0a629c3655ae87ff33753f828bd54a.
Initial facade construction uses existing generic canonical graph construction;
all subsequent changes use expected-root transactions and Workspace.save.
`transactions/unified/` retains:

- Clear view widening from the BF-native compiled optimize store.
- Fresh stream_chunks native import view widening and source binding.
- Facade binding to the reproducible native BF core.
- Host main binding against windows_helpers/hash_host.xax, then the small
  diagnostics insertion and reproducible frontend binding.
- The local source error-precedence correction and its facade/host bindings.

Every accepted edit received full verification and stale-root replay rejection.
All three frontend generations reproduce the embedded BF core. The final
wrapper's unchanged graph is reused by content identity after that check;
no no-op transaction is used as evidence of a rebuild. The final three
Windows DLL and Android shared images are also rebuilt identically.
Initial authoring transport and intermediate parents are archived outside BBC;
current runtime stores are closed and do not load historical parents or seeds.
Generic SDK Python files and all BBC BF instruction streams remain unchanged.

## Native source-to-executable compilation — 2026-10-21

`compile_windows.xax` now also implements `bbc compile` and `bbc bind`. The
change is one expected-root transaction,
[transactions/native_compile.edit](transactions/native_compile.edit): its
expected root is the previous host root
`fcbea87b30cbf359ec073c1c54cde985d4ca3b9350e12f0075647815ac9c98a4`, and it
replaces the module's process entry with a new entry that handles the two new
commands and calls the unchanged previous entry for `emit-bfx`, `check` and
`info`. The result root is
`db853d409115d4b87bf032613c8f5379b0d4220050b07530c61c0e903645c789`.
Full canonical verification and `Workspace.save` produced the store; replaying
the record against the result rejects its stale root.

```text
bbc compile <android-arm64|windows-x86_64> [-O0|-O1] <output> < program.bf
bbc bind    <android-arm64|windows-x86_64> [-O0|-O1] < program.bf > program.edit
```

`bind` runs, in one process, the unchanged BF frontend (`compile_bfx`), the
unchanged strict decoder/importer (`import_bfx`) and a new canonical framing
function. Framing reads the importer's canonical decision store and writes one
`XAXEDIT1` record: the host request's expected root, a `REPLACE_REFERENCE` of
the host graph's empty decision with the imported decision, and every store
object as a supplied object. It accepts only a store with magic, version 1,
BLAKE3 suite, no non-semantic records, 1 to 256 objects (the native driver's
supplied-object limit; more is a capacity failure), schema 1 records whose
lengths stay inside the store, and exactly one FUNCTION object. Nothing is
trusted from this record: the driver checks the expected root, recomputes every
supplied object's CID and verifies the result.

`compile` writes that record beside the output and runs the native XAX driver
(`xaxc.exe`) three times with `CreateProcessW`, waiting for each: `edit` binds
the decision into the target's host request, `resolve` makes the build snapshot
and `build` verifies, lowers and packages it. `<output>.xax` (the verified
snapshot) and `<output>.provenance` remain; the record and request are deleted.
On failure every output, snapshot and provenance file is deleted. No Python,
interpreter or foreign compiler logic runs at any stage.

The host requests are canonical build requests, `bbc-android-arm64.xax` and
`bbc-windows-x86_64.xax`, with package identity `bbc`, entry `main`, the
default hermetic profile and a native-image artifact. They wrap the unchanged
`standalone_arm64.xax` and `standalone_windows.xax` programs; their roots are
`4b2c3e190b548d96b5c504e8fd95c09edb204685340290e9741918f1ccd95d7f` and
`e2c3f5574a423cb17d54c5bb440508ca0c42faafbd848e6a5a9270ca62ad4560`. They were
created once with the generic `xax_build` constructors and verified; later
changes use expected-root transactions.

Install layout: put `bbc.exe`, the driver as `xaxc.exe` and both request stores
in one directory. `bbc compile` finds them with `GetModuleFileNameW`; output
paths are relative to the working directory. Combined command lines are limited
to 3,900 UTF-8 bytes (`2 * directory + 3 * output + 120`), larger paths exit 4.

| Exit | Meaning |
|---|---|
| 0 | Success |
| 1 | Invalid Brainfuck source |
| 2 | A source or importer resource limit |
| 3 | I/O failure, the driver could not start, or the driver reported I/O failure |
| 4 | Usage, or an internal component or edit/resolve rejection |
| 5 | The native backend rejects or declines the program for the target |

### Bootstrap

Build `bbc.exe` from the new store with the generic recipe above (the same
11-parameter callee inlining configuration). Build the driver with the recipe in
[DRIVER.md](../windows_helpers/DRIVER.md); its PE must be SHA-256
`aa72234d6dd8a111efde62b47ced8449a482c4c5506d876714ff7fbe0968ab79`.

### Bootstrap backend finding

The generic bootstrap's Windows PE lowering of the new entry lost scalar values
carried from early blocks across later loops and calls: a standard handle
reached `WriteFile` as 2, and the selected target reached framing as an invalid
value, although each value has a single definition in the verified graph. The
entry therefore keeps process scalars in words of its own initialized chunk view
and fetches standard handles where it uses them. This is a defect in the
disclosed generic bootstrap backend, not a graph rule; it is recorded here
because any other long-lived bootstrap-lowered entry can meet it.

### Execution evidence

See [native_compile_evidence.json](native_compile_evidence.json). It was run on
Linux x86-64 with Wine 9.0 hosting the Windows PEs and `qemu-aarch64` user
emulation running Android ARM64 artifacts. These are emulated environments, not
Windows or Android device executions. The artifacts are nonetheless compared
byte for byte with earlier native-driver artifacts that ran on Windows 11 and
a Pixel 8 Pro.

The first campaign run with the previous driver rejected nine Windows builds of
decisions the lowering view does not inline (over 256 nodes, such as O0 hello
and both depth-512 programs) with `NATIVE-CALL-ARITY` `[5,4]`: the x86-64 frame
path counted the three borrowed views the decision gives back as machine
results. The [call elision](../windows_helpers/DRIVER.md#x86-64-borrowed-view-call-elision--2026-10-21)
driver change removes that gap; with it all 332 campaign builds (83 programs,
O0/O1, both targets) succeed and 588 executions match the reference
interpreter. `bbc compile` requires that driver (PE SHA-256
`110a76a2578f5f55777e6b0438b05642013e9587cae902ef3729229af8e5420e`); exit 5
remains for any other native backend rejection or decline.

| Fresh-process complete build, Linux host, median of 10 (s) | `bbc compile` under Wine | Previous Python SDK path |
|---|---:|---:|
| hello | 0.245 | 1.271 |
| nested_math | 0.247 | 1.238 |
| checksum_four | 0.237 | 1.236 |
| deep_nesting_512 | 0.853 | 11.218 |

Both arms produce identical artifacts. The Python arm starts from the native
record, so it excludes frontend and import. Each Wine process launch costs about
0.044 s here and `bbc compile` launches four, so these are not Windows-native
times and carry no competitor verdict. Stage medians under Wine are bind 0.050,
edit 0.065, resolve 0.069 and build 0.075 s, each including that launch cost.

## Single-process compilation — 2026-10-21

[bbc.xax](bbc.xax) is one program that holds BBC's commands and the whole native
XAX driver, so `bbc compile` runs in one process. It is the driver store
(`../windows_helpers/driver.xax`, root
`9bf3f203349cf8712ca93f968db2bd63f1c20b6277181891724ee4fbdd60aafc`) with one
expected-root transaction,
[transactions/bbc_single_process.edit](transactions/bbc_single_process.edit),
that replaces the module's entry. Result root:
`84478ecaeb21337d68707db175d6c85fc6628466fc4e6b119e50d19e46933f78`. Full
verification, `Workspace.save` and stale-root rejection pass.

The new entry dispatches on the first argument:

- `verify`, `inspect`, `resolve`, `build`, `edit`, `lower`, `resolve-trusted`:
  the unchanged driver entry.
- `compile`: an in-process front (argument checks, source read, the unchanged
  `compile_bfx` and importer, framing, `<output>.edit`), then the driver entry
  three more times as ordinary calls, then cleanup and one exit.
- anything else: the BBC command entry (`emit-bfx`, `check`, `info`, `bind`,
  usage).

Each of the three driver calls uses a variant of the driver entry whose graph
differs in three references only: its argument count and argument helpers
synthesize that step's command line from this process's own arguments (`edit
<dir>bbc-<target>.xax <output>.edit <output>.request.xax`, `resolve
<output>.request.xax <output>.xax`, `build <output>.xax <output>
<output>.provenance`), and its final `ExitProcess` is `SetLastError`, so the
step's exit status is read with `GetLastError` immediately after the call.
Every step still verifies its inputs; the intermediate request and snapshot
remain files. No other state passes between steps. Each step allocates and
releases the driver's views as before.

Install `bbc.exe` with the two host requests only; `xaxc.exe` is no longer
needed. Exits and outputs are those of the native compilation section above.
`bbc.exe` also answers the driver's own commands.

### Bootstrap

Build `bbc.exe` from `bbc.xax` with the generic SDK, choosing a lowering view
per function: functions of the driver entry's closure and the three step
variants use the driver recipe in [DRIVER.md](../windows_helpers/DRIVER.md);
every other function uses the recipe above (inline 11-parameter callee sites,
otherwise the parsed graph). The tested PE is 14,747,648 bytes, SHA-256
`4e5b03d49ce0759156e7f229c564c0816e214523423d455edc37d87b4d5afa01`.

The compile front is deliberately loop-free: its two loops (reading source and
writing the record) are small helper functions with at most four machine
arguments. An earlier front with its loops inline failed under the generic
bootstrap's register-resident x86-64 lowering: a loop-carried view pointer's
spill slot was shared with another value, so the record copy read a wrong
pointer. The graph was valid; this is the same bootstrap defect class recorded
above and remains open in the generic SDK.

### Evidence

[single_process_evidence.json](single_process_evidence.json), Wine and qemu
user emulation on Linux x86-64:

- 83 programs, O0/O1, both targets: 332 builds, 588 executions matching the
  reference interpreter; all 332 artifacts equal the multi-process pipeline's.
- Driver commands through `bbc.exe` give byte-identical exits, diagnostics,
  artifacts and provenance to the driver PE on 141 regression and
  declared-rejection stores.
- Error paths (invalid source, target, level, missing host request, missing
  output directory) give exits 1, 4, 4, 3, 3 and leave no files.

| Complete Android build, median of 10 (s) | Single process | Previous four processes | Python SDK path |
|---|---:|---:|---:|
| hello | 0.110 | 0.271 | 1.409 |
| nested_math | 0.113 | 0.272 | 1.347 |
| checksum_four | 0.111 | 0.275 | 1.444 |
| deep_nesting_512 | 0.883 | 0.993 | 13.094 |

All arms produce identical artifacts. One Wine launch (about 0.044 s) remains
in the single-process time; these are not Windows-native times and give no
competitor verdict. The remaining work in a small build is three driver entry
runs, each committing the driver's fixed views and re-reading and re-verifying
its inputs; handing verified stores between steps in memory is the next step.
That plan is revised by
[Lazily committed driver views](#lazily-committed-driver-views--2026-10-22),
which replaces this store.

## Lazily committed driver views — 2026-10-22

[bbc.xax](bbc.xax) now commits the driver's large views on first touch instead of
up front. It is the driver store (root
`9bf3f203349cf8712ca93f968db2bd63f1c20b6277181891724ee4fbdd60aafc`) with one
expected-root transaction,
[transactions/bbc_lazy_views.edit](transactions/bbc_lazy_views.edit). Result
root: `654f7dd3022ff251215ab03ba8a980e67365bf23f7870e4f8f4c6e1b7c69c0f4`, entry
`4d129bdbf510f1152b9cba3610ff7b43265e1215b02fde2f8cd74730399a39e5`. Full
verification, `Workspace.save` and stale-root rejection pass. The earlier
transaction [bbc_single_process.edit](transactions/bbc_single_process.edit)
remains as the record of the previous store.

The driver entry allocates 22 views, 3,550,558,208 bytes, each with
`VirtualAlloc(MEM_COMMIT | MEM_RESERVE)`. Four backend views (`table`, `image`,
`vtable`, `work`, 0.5 to 1 GiB each) make up 3 GiB, and a small build touches a
few MiB in all. All driver file I/O goes through the 64 KiB `chunk` view.

- **Reservation.** All four driver entries in `bbc.xax` (the command-line one
  and the three `compile` steps) differ from their predecessors in the two
  constant operands of 17 allocation calls: `MEM_RESERVE` with `PAGE_NOACCESS`
  as the reservation's protection. These are the views of at least 1 MiB that
  the driver never hands to the C runtime. `chunk`, `path`, `arguments`,
  `argument` and the 2 KiB `scratch` view stay committed, because a kernel copy
  into a reserved page fails instead of faulting. Views, extents, proofs and
  releases are unchanged. The compile front reserves its two large views the
  same way: the importer's 512 MiB arena and the 16 MiB record view.
- **Commit on touch.** The entry first registers one vectored exception handler,
  a `win64-c` entry with no proof parameters. For an access violation it asks
  `VirtualQuery` about the faulting address. It acts only when the page is
  reserved, private, and its reservation was made with `PAGE_NOACCESS`. Then it
  commits the touched 1 MiB-aligned slice of that reserved run as
  `PAGE_READWRITE`, which zero-fills it, and resumes the faulting instruction.
  Every other exception passes on unchanged, and the thread's last-error value
  is restored. The allocation contract still holds: every page the program
  reads is zero until written.
- **Fallback.** If registration fails, driver commands run the unchanged eager
  entry and `compile` exits 4.

Standalone Wine checks: scattered touches across a 64 MiB reservation read back
exactly and untouched bytes read zero; the same program without the handler
faults; with the handler installed, a reservation not marked `PAGE_NOACCESS`
and a stray access still fault.

### Bootstrap

As above, with the four lazy entries in the driver recipe and the handler in the
BBC recipe. The tested PE is 15,284,224 bytes, SHA-256
`b745e5c2aea562145be250831af01c455ff8e68f642e2c89d244136ac22f64af`.

### Evidence

[lazy_views_evidence.json](lazy_views_evidence.json), Wine and qemu user
emulation on Linux x86-64. Commit is measured as the process's peak private
writable mappings, which is what Wine's committed pages are; reserved pages are
`PROT_NONE` there and count for nothing.

- 83 programs, O0/O1, both targets: 332 builds and 588 executions match the
  reference interpreter; all 996 output files (executables, snapshots,
  provenance) equal those of the previous single-process `bbc.exe`.
- Driver commands give byte-identical exits, diagnostics, artifacts and
  provenance to the previous `bbc.exe` on 141 regression and
  declared-rejection stores.
- Error paths give exits 1, 4, 4, 3, 3 and leave no files.

| Complete Android build, -O1 | Peak commit before (MiB) | Peak commit now (MiB) | Median before (s) | Median now (s) |
|---|---:|---:|---:|---:|
| hello | 3,398 | 67–98 | 0.100 | 0.100 |
| nested_math | 3,398 | 67–74 | 0.096 | 0.097 |
| checksum_four | 3,398 | 66–88 | 0.093 | 0.096 |
| deep_nesting_512 | 3,398 | 117–131 | 0.676 | 0.652 |

Peak commit is the range over three runs; medians are of ten alternating
trials. Artifacts are identical in both arms. Latency does not change: under
Wine, committing untouched pages was already cheap. These are not Windows
measurements, and Windows commit counters were not read.

### Remaining build latency

A Wine relay timeline for hello gives front 3 ms, edit 10 ms, resolve 10 ms and
build 23 ms. Reading and writing the intermediate files takes under 1 ms per
step. Each step spends about 8 ms on the first full verification of a different
store: `edit` does not verify the store it produces and `resolve` does not
verify the snapshot it writes. Build spends about 14 ms more lowering and
packaging. Handing the files over in memory would therefore save under 1 ms, so
it was not done. Most objects are shared between the request and the snapshot;
a per-process proof cache keyed by CID inside the driver's verifier, changed
through the evolution ledger, is the remaining build-latency step.
That step is taken in [Graph proof cache](#graph-proof-cache--2026-10-22), as
a transaction on this store rather than a change to the production driver.

## Graph proof cache — 2026-10-22

[bbc.xax](bbc.xax) now lets `compile`'s three driver steps share graph checks. It
is the driver store (root
`9bf3f203349cf8712ca93f968db2bd63f1c20b6277181891724ee4fbdd60aafc`) with one
expected-root transaction,
[transactions/bbc_proof_cache.edit](transactions/bbc_proof_cache.edit). Result
root: `80fabd92f7812ccdcef82689e3b0fbf32da249b01898708574eea83b606f6537`, entry
`147827c216435f2feda6b95018d7628139d67e85a0d61878c94be22b75a73807`. Full
verification, `Workspace.save` and stale-root rejection pass. The earlier
transactions remain as records of the earlier stores. The production driver
store, its builder and the evolution ledger are unchanged.

### Where the time was

Profiled with `perf` under Wine, with PE addresses mapped to function CIDs from
the bootstrap image's offsets. For hello's stores:

- Verification was 52% of the three steps' machine-code time and build's
  lowering was 40%.
- About 60% of verification was the typing program, which runs once over the
  store's types and constants and once per graph.
- The host request, the request and the snapshot hold the same 2 graphs, 11
  types and 14 constants. The snapshot only adds BUILD objects.

### Change

The three step entries differ from the lazy ones in the per-graph verification
loop. The command-line entry is unchanged.

- **Lookup.** Before a graph is checked, a lookup searches a process-wide
  table by the graph's CID. The lookup runs only on the loop's ordinary path:
  no resource-callee override, no pending deferral, no earlier objection, still
  running.
- **Hit.** The graph's check is skipped. The step replays what an ordinary
  acceptance leaves:
  - the graph's `collect` records (pointer extents and trap heads, which the
    build step's lowering reads), appended at the loop's counters;
  - the counters themselves;
  - `rc_decide`'s accepted state: action 0, the graph's accepted flag,
    `C_GRAPH`, and the RC fields of an accepted outcome.
  The loop then continues at its join.
- **Miss.** The graph is checked as before. If it was accepted ordinarily
  (accept status, no deferral, no trim, no override, no objection), its
  records are added to the table.

A graph's verdict and records depend only on its CID: its references are CIDs,
and everything the check reads is reached through them. Every object's CID is
still re-derived from its bytes before the loop. Checks of types and constants,
store-level checks, the hashing and everything outside the graph loop still run
in every step.

The table lives in a 64 MiB region that the `bbc.exe` entry reserves for one
`compile` and releases at the end; the commit-on-touch handler commits it as it
is used. The verifier does not let the step entries take a view next to their
bare memory capabilities. So each step entry takes the region's address as one
integer parameter. Block 0 stores it, with a check word, in the last words of
the `work` view, which no component uses. Seven small helpers move words
between the region and the views with `RtlMoveMemory`, on the views' memory
effects, within ranges they bound themselves. The address is not threaded
through every block, because the generic bootstrap's x86-64 lowering loses
values carried that far. A first build that threaded it never reached the
table.

### Bootstrap

As above, with the three cached step entries in the driver recipe and the
helpers in the BBC recipe. The tested PE is 15,294,976 bytes, SHA-256
`d9cb64919be09322758590b6e9cd9d46672e0477b32fdfba3ccbfcf7957d106d`.

### Evidence

[proof_cache_evidence.json](proof_cache_evidence.json), Wine and qemu user
emulation on Linux x86-64:

- 332 builds and 588 executions match the reference interpreter; all 996
  output files equal those of the previous `bbc.exe`.
- Driver commands match the previous `bbc.exe` byte for byte on 141 stores.
- Error paths give exits 1, 4, 4, 3, 3 and leave no files.
- Typing-program samples fall from 3,931 to 2,301 over 10 hello compiles and
  from 9,779 to 6,062 over 5 deep_nesting_512 compiles. All machine-code samples
  fall by 10.5% and 5%.

| Complete Android build, -O1 | Median before (s) | With cache (s) | Change |
|---|---:|---:|---:|
| hello | 0.113 | 0.109 | −3% |
| nested_math | 0.100 | 0.097 | −3.5% |
| checksum_four | 0.103 | 0.096 | −6.6% |
| deep_nesting_512 | 0.690 | 0.639 | −7.5% |

These are 20 alternating trials per case. Host stalls of several seconds hit
both arms in about half of nested_math's trials; they are excluded and counted
in the evidence. Artifacts are identical in both arms. These are not
Windows-native times and give no competitor verdict.

What remains is mostly build's lowering, which is 40% of the steps' machine
time for hello and most of it for deep_nesting_512. After that come the
first verification of each store's types, constants and new graphs, and one Wine
process launch.

## Linear layout and loop-slot analysis — 2026-11-05

[transactions/backend_linear_layout_loop_slots.edit](transactions/backend_linear_layout_loop_slots.edit)
ports XAX evolution ledger transaction 0002 into `bbc.xax`'s embedded driver: block layout's
breadth-first search releases its queue (it leaked one block-count-sized allocation per call
into the bump arena), and loop-slot analysis keeps one cycle flag per block instead of a
blocks x blocks reachability matrix (quadratic memory). BBC's two functions differed from the
production pre-fix functions only in their 1 GiB workspace constants (2^27 words) and one no-op
addition; the ported functions are the fixed production functions with BBC's constants, view
types and callees (mapped by aligning the pre-fix graphs). Applied with the reference edit
engine and fully verified by the reference verifier: no native driver can edit this store, the
production verifier rejects its byte-view checked stores and BBC's own driver declines a store
past 32 MiB (`DRIVER-FILE-CAPACITY`). With it, hanoi still declines in BBC's own `verify` (exit 2)
while the production compiler builds it; see XAX_STATE.md.

## BBC's driver is the production driver, built natively — 2026-11-07

`bbc.xax` is now XAX's production driver after ledger 0019 plus only the Windows hosting layer, rebuilt by
[transactions/production_driver/native/rebuild.sh](transactions/production_driver/native/rebuild.sh) with native
batches (the pinned seed's `xaxc edit`; `xaxc verify` accepts it): root `1a582526…`, 72.3 MB. The pinned seed builds
`bbc.exe` from it in 3 minutes 46 seconds (35,956,736 bytes). It replaces the generic-SDK build; the previous
`bbc.xax` (with the graph proof cache) is in git history. Evidence:
[production_driver_evidence.json](production_driver_evidence.json).

What it took, after ledgers 0016–0018:
- **The current layer.** The port's BBC layer had come from an older `bbc.xax`, whose framing still expected the
  host request of 2026-10-21, so every compile's edit step was rejected (`WORKSPACE-EXPECTED-ROOT`). `layer.sh` now
  takes the layer from the committed `bbc.xax`; BBC's entry is that store's entry without the proof cache.
- **Each step's argument count.** The compile steps fake `argv` through their argument helpers; they now also give
  the driver's main their own `argc` (resolve 4, edit and build 5), as the old store did.
- **Ledger 0019 (ADR-383).** BBC's compile front inlined 2,434 leaf calls past `VCAP`; the inliner now stops at
  2^17 values per view.

Checks (wine 9.0 and qemu-aarch64 user mode on one Linux host; not Windows-native or device runs):
- 93 programs at -O0/-O1 for both targets (`tools/check.py`): 370 of 372 compiles, 486 runs, no output or exit
  mismatch. `deep512active` declines on android-arm64 (exit 5): the seed's own build of that decision declines too,
  so the limit is the AArch64 general program's.
- The error paths exit 1, 4, 4, 3, 3 and leave no files.
- Mandelbrot at -O0 and hanoi at -O1, which declined in the 2026-11-05 baseline, build and run correctly. Hanoi at
  -O0 still declines (exit 5).
- *Superseded:* rebuilt after ledger 0020, `deep512active` builds on android-arm64; see "BBC's driver after ledger
  0020" below.

## BBC's driver after ledger 0020: deep nesting on Android ARM64 — 2026-11-07

Ledger 0020 (ADR-384) changed the AArch64 general program in the production driver: `_aliases` reads each block
parameter's incoming arguments from lists built once, and `_intervals` sizes its range pool from liveness. `bbc.xax`
was rebuilt from the new production driver with `rebuild.sh` (23 min 41 s, root `560978…`, 72.3 MB, verified), and
the new seed built `bbc.exe` from it in 5 min 12 s (35,964,416 bytes). Evidence:
[production_driver_0020_evidence.json](production_driver_0020_evidence.json).

Checks (wine 9.0 and qemu-aarch64 user mode on one Linux host; not Windows-native or device runs):
- 93 programs at -O0/-O1 for both targets (`tools/check.py`): **372 of 372 compiles**, 488 runs, no output or exit
  mismatch; the whole campaign takes 4 min 50 s.
- `deep512active` builds and runs on android-arm64 (3.5 s at -O0, 6.9 s at -O1; it declined before), and `deep512`'s
  Android compile takes 0.5–0.7 s instead of 122 s.
- The error paths exit 1, 4, 4, 3, 3 and leave no files.
- Hanoi at -O0 still declines: its decision graph (7.25 MB, about 54,000 blocks and 620,000 values) exceeds the graph
  decoder's 4 MiB body view and `VCAP` (2^18 values per view).

## BBC's driver after ledger 0022: constant folding on x86-64 — 2026-11-08

Ledger 0022 (ADR-388) changed the x86-64 general program in the production driver: the register lowering folds pure
integer nodes over constants, and a function saves the callee-saved register of every wide constant it hoists. This
supersedes the ledger-0020 section above for current figures. `bbc.xax` was rebuilt from the new production driver
with `rebuild.sh` (17 min 36 s, root `4026acc5…`, verified), and the new seed built `bbc.exe` from it in 3 min 49 s
(36,302,848 bytes). Evidence: [production_driver_0022_evidence.json](production_driver_0022_evidence.json).

Checks (wine 9.0 and qemu-aarch64 user mode on one Linux host; not Windows-native or device runs): `tools/check.py`'s
93 programs at -O0/-O1 for both targets, **372 of 372 compiles**, 488 runs, no output or exit mismatch (4 min 1 s);
the five error paths exit 1, 4, 4, 3, 3 and leave no files. Windows decisions are built by the new lowering; the
Android ones are unchanged. Hanoi at -O0 still declines (ADR-387).

## BBC's driver after ledger 0023: the value capacity is a word — 2026-11-08

Ledger 0023 (ADR-391) made the per-view value capacity a workspace word; the compiler behaves as before. `bbc.xax`
was rebuilt with `rebuild.sh` (18 min 41 s, root `1e253130…`, verified) and the seed built `bbc.exe` (36,319,232
bytes); `tools/check.py`: 372 of 372 compiles, 488 runs, no mismatch, five error paths as expected. Evidence:
[production_driver_0023_evidence.json](production_driver_0023_evidence.json).

## BBC's driver after ledger 0025: loop-exit copies on AArch64 — 2026-11-11

Ledger 0025 (ADR-394) keeps the copies of an edge that leaves a loop out of the loop in the AArch64 register lowering.
`bbc.xax` was rebuilt with `rebuild.sh` from the new production driver by the self-built compiler (31 min 49 s, root
`eabd31c1…`, verified) and that compiler built `bbc.exe` (4 min 55 s, 36,319,744 bytes, SHA-256 `462d2cc2…`).
Checks on hardware instead of emulators: `tools/device_bench.py` builds 18 programs at -O0/-O1 for Android ARM64 on
Windows 11 and runs them on a Pixel 8 Pro: 70 of 72 builds (mandelbrot -O0 declines, as before), 70 runs matching.
Mandelbrot runs in 0.928x the cycles of the ledger 0023 build's output. `tools/check.py` (Wine, qemu) was not run,
and `bbc.exe` itself needs OI-56's workaround to start on Windows. Evidence:
[loop_exit_copies_evidence.json](loop_exit_copies_evidence.json).

## BBC's driver after ledger 0026: the stack is committed; the rebuild is native — 2026-11-12

Ledger 0026 (ADR-396, XAX OI-56) makes PE images commit their whole stack reserve. `bbc.xax` is the previous store
with that batch applied by `rebuild.sh` (3 min 34 s, SHA-256 `b57f9044…`, verified), and
[bbc_request.xax](bbc_request.xax) is its build request, kept the same way. The self-built compiler resolved and built
`bbc.exe` from the request (36,323,328 bytes, SHA-256 `a4717ac8…`). It starts on Windows 11 as built: 18 programs at
-O0 and -O1 for windows-x86_64, 36 of 36 builds and runs equal to the expected output. `rebuild.sh` no longer uses
Python or awk ([transactions/production_driver/native/README.md](transactions/production_driver/native/README.md)).
Android outputs were not re-run on a device.
## BBC follows snapshot rebuilding — 2026-11-13

After the upstream ledger-0027 edge-copy fix, ledger 0028 extends the production
editor to rebuild unsigned resolved snapshots. BBC's driver and request were
rebuilt with the same production transaction through native edit and verify;
there is no separate BBC compiler implementation. The rebuilt Windows host
passed 44 O0/O1 builds and 88 runs against an independent primitive interpreter,
including binary input and depth-512 nesting. The fixed points, artifact
identities and exact scope are recorded in
`../../benchmarks/snapshot_mutation_20261113_evidence.json`. Android device output
was not re-run by this increment.

## BBC's driver after release 0033 (ledgers 0033 to 0035) — 2026-11-16

The four driver transactions of release 0033 (the OI-58 loop-slot rule, the two PE stack-probe batches and the OI-49
AArch64 copy register) were applied to `bbc.xax` and `bbc_request.xax` with `rebuild.sh`, in ledger order (about
165 s each, all verified). The intermediate driver after 0034 (a) is not a committed blob; it was rebuilt with `xaxc
edit` and its blob checked (`6356e7e6…`). The new Linux seed (`36e2b756…`) built `bbc.exe` from the request in 245 s:
35,847,168 bytes, SHA-256 `54a84a1f…` (`bbc.xax` `0b5b4b89…`, `bbc_request.xax` `776657f7…`).

Checks (EXECUTED): `tools/check.py` with the Windows outputs and `bbc.exe` run natively on Windows 11 through WSL
interop (a `wine` shim that executes the file), and the Android outputs under `qemu-aarch64`: 93 programs, 372 of 372
compiles, 488 runs, 0 mismatches, and the five error paths as expected (222 s). On a Pixel 8 Pro, 14 Android ARM64
executables (BBC's tests and examples at -O0 and -O1) gave the same output and exit status as under QEMU.

## The command budget is 524,288 — 2026-11-18

Superseded the same day by the 1,048,576 budget (the next section).

Issue #55 (BBC issue #4): `compile_bfx` now accepts up to N = 524,288 commands before folding, not 65,536, and the
record view it shares with the strict decoder, the importer and BBC's hosts is N + 10 = 524,298 bytes; the decoder's
scratch is 8N = 4,194,304 bytes. The check order, the sticky bracket status across chunks and "too big beats an
earlier bracket error" are unchanged. The transactions and what each changes are in
[transactions/budget/README.md](transactions/budget/README.md). The standalone stores (`bfx.xax`, `import_bfx.xax`,
`pack.xax`, the Android and older Windows hosts) keep 65,536; the sections above describe them.

Checks (EXECUTED, Windows 11; `bbc.exe` `e1fb321b…`, 5,912,192 bytes, built by the pinned Linux seed from the new
`bbc_request.xax`):

- Edge cases, `check`, `emit-bfx -O0` and `-O1` (old `bbc.exe` in brackets): 65,537, 300,000 and 524,288 `+` exit 0
  (2); 524,289 `+` exits 2 (2); N + 2 commands with a bracket error before or after exits 2 (2); N commands with an
  unmatched `]` or `[` exits 1 (2). `info` decodes each record: 524,288 instructions at O0.
- ThreadsHideAds `cf28f66`, all six policy programs: `check` exits 0, and `info` on the O0 record gives exactly the
  issue's command counts (core 155,368, detect 231,216, nested 296,307, pando 113,160, sanitize 69,343, text
  225,546); the O1 records hold 26,181, 26,283, 37,061, 14,830, 9,077 and 104,371 instructions.
- `tools/check.py` (Windows outputs through WSL interop, Android under `qemu-aarch64`): 93 programs, 372 of 372
  compiles, 488 runs, 0 mismatches, 5 of 5 error paths, as before.

Not run: `bbc compile` of the ThreadsHideAds programs (OI-54: one function view holds 2^18 values). BBC's capacity
fixtures (`tests/compile/*`) still pin the 65,536 edge; they move in BBC with the new `bbc.exe`.

## The command budget is 1,048,576, the source limit — 2026-11-18

This supersedes the 524,288 budget of the section above, on the owner's choice. The budget is now N = 1,048,576: the
1 MiB source limit, so every source that fits the frame fits the budget. The record view is N + 10 = 1,048,586 bytes
and the decoder scratch 8N = 8,388,608 (step 2 in [transactions/budget/README.md](transactions/budget/README.md)).
A source over 1 MiB still fails with status 3 before its brackets are checked (the frame's declared-capacity check),
so "too big beats an earlier bracket error" holds, at 1,048,577 bytes.

Checks (EXECUTED, Windows 11; `bbc.exe` `31c90bae…`, 5,912,192 bytes, from the new `bbc_request.xax`):

- `check`, `emit-bfx -O0` and `-O1`: 524,289 and 1,048,576 `+` exit 0, and `info` gives 1,048,576 instructions at
  O0. 1,048,577 `+`, or 1,048,576 commands plus a bracket error before or after, exits 2. 1,048,576 commands with an
  unmatched `]` or `[` exits 1.
- ThreadsHideAds' six programs give the same O0 and O1 instruction counts as in the section above.
- `tools/check.py`: 93 programs, 372 of 372 compiles, 488 runs, 0 mismatches, 5 of 5 error paths.

## The command budget is 33,554,432, a 32 MiB source — 2026-11-29

Issue #265 (BBC#15). The budget N and the source limit are 33,554,432, the work views N + 65,536, the record view
N + 10, the decoder scratch 8N ([transactions/budget/README.md](transactions/budget/README.md), step 3). The standalone
stores keep their earlier limits, as before. `bbc compile` of a program this large still meets OI-54.

Checks (EXECUTED, Windows 11; `bbc.exe` 38,411,264 bytes, built by the release 0046 Windows seed from the new
`bbc_request.xax` in 263 s):

- `g29-main.bf` (19,487,037 bytes): `check` exits 0 (566 s; release 0046's `bbc.exe` stops at once with "resource
  limit exceeded"); `emit-bfx -O0` exits 0 (406 s; `info`: 19,220,297 instructions) and `-O1` exits 0 (565 s; 1,267,855
  instructions).
- BBC's fixtures through the pin-check script (capacity cases, depth 512, ThreadsHideAds' six programs): every value
  equals release 0046's except the two overflow cases, which hold 1,048,577 commands and a bracket error: they now fit,
  so they exit 1 (brackets) instead of 2 (capacity). BBC moves those fixtures to the new edge.

## The command budget is 268,435,456, a 256 MiB source — 2026-11-29

Supersedes the 32 MiB step the same day, on the owner's choice. N = 2^28; the hosts reserve the large buffers and the
commit-on-touch handler commits what a run touches ([transactions/budget/README.md](transactions/budget/README.md),
step 4).

Checks (EXECUTED, Windows 11; `bbc.exe` 38,411,264 bytes from the new `bbc_request.xax`):

- `g29-main.bf`: `check` exits 0 (500 s); `emit-bfx -O0` and `-O1` exit 0 with records byte-identical to the 32 MiB
  build's (19,220,297 and 1,267,855 instructions).
- 41,943,040 `+` (40 MiB, over the 32 MiB step's limit): `check` exits 0 (1,089 s); the 32 MiB build exits 2. A source
  at the new edge was NOT RUN (at this rate about two hours).
- BBC's fixtures: the same as for the 32 MiB step (only the two old-edge overflow cases change, to exit 1).
- A 10-byte program commits 11 MB per run (410 MB with the 32 MiB step's committed buffers).

## Callback targets — 2026-11-29

`bbc compile` and `bbc bind` take two more targets, `android-arm64-io` and `windows-x86_64-io`, which build a
decision that calls its host for every `,` and `.` (issues #47 and #267). The existing targets give byte-identical
records and executables. Interface, transactions and evidence: [CALLBACKS.md](CALLBACKS.md). BBC's usage message
still lists only the two original targets (see the next section).

## JNI target and the usage message — 2026-11-30

`bbc compile` and `bbc bind` take `android-arm64-jni:<symbol>`, a shared object whose export is the Java method
`<symbol>` ([JNI.md](JNI.md), ADR-439). The usage message names all five targets:

```text
Usage: bbc compile <target> [-O0|-O1] <output> < program.bf
       bbc bind <target> [-O0|-O1] < program.bf > program.edit
       bbc emit-bfx [-O0|-O1] | check | info; raw stdin
Targets: android-arm64, windows-x86_64, android-arm64-io, windows-x86_64-io, android-arm64-jni:<symbol>
```

## Windows DLL for a host (#268) — 2026-11-30

The Windows output a host links is 0047's `windows-x86_64-io` DLL: `bfc_io_v1` with the Win64 host callback, and
the ABI (calling convention, tape ownership and lazily committed views, threads, unwinding) in
[CALLBACKS.md, "Linking it into a Windows host"](CALLBACKS.md#linking-it-into-a-windows-host-268). No plain-form
DLL and no COFF object or static library are built: the callback form covers the whole-input form, and BBC#15's x64
binaries both load a DLL. The liveness budget of #267 is in the same DLL since release 0048 (status 6).


## JNI-IO target — 2026-12-09

`bbc compile` and `bbc bind` take `android-arm64-jio:<symbol>`: the callback decision behind a Java method
`static native int run(Object host, Method io, byte[] kept, long limits)` ([JNI.md](JNI.md#jni-io-the-callback-form-from-java-release-0053-issue-342),
ADR-449, issue #342). The other five targets give byte-identical output. The usage message's last line is now:

```text
Targets: android-arm64, windows-x86_64, android-arm64-io, windows-x86_64-io, android-arm64-jni:<symbol>, android-arm64-jio:<symbol>
```
