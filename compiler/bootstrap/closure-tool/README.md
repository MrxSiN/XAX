# The closure record of an artifact, as an XAX program (ADR-494, ADR-507 and ADR-463; issues #354, #457 and #358)

`xax_closure.xax` is an XAX build request store. It writes an SBOM-like record of one artifact's semantic closure from
what a build already leaves: the provenance record, the snapshot store it names and the artifact. It also lists what the
declarations of that closure say they reach (the capability section), where secrets leave it (declassifications)
and which function calls each foreign contract (the sites section).

```text
xaxc resolve xax_closure.xax tool.snapshot     # xax_closure_windows.xax with the Windows seed
xaxc build tool.snapshot xax_closure tool.provenance
xax_closure <snapshot> <artifact> <provenance> <out>
```

`<snapshot>` and `<provenance>` are those of `xaxc build <snapshot> <artifact> <provenance>`. Exit status:

| Status | Meaning |
|---|---|
| 0 | the record was written |
| 1 | rejected: nothing is written, or the sites section is cut short (see "What is checked") |
| 3 | not four arguments, a file that cannot be read or written, or an input of 240 MiB or more |

`<out>` is opened only after every check of the record passed. A graph that the sites walk cannot read ends with
status 1 after `<out>` was opened: use the record only after status 0. After a status 3 from writing it, it may be
partial.

## The record (`xax-closure-v3`)

`v3` is new in release 0062 and no release has shipped it, so it carries both the declassification lines and the sites
section and there is no `v4`: a reader can hold no `v3` record of a released tool without them.

ASCII lines, each ended by a newline, in this order. CIDs and identities are lowercase hexadecimal.

```text
xax-closure-v3
artifact blake3 <digest> bytes <length>
snapshot <cid>
request <cid>
target <cid>
profile <cid>
compiler <identity>
lowering <identity>
producer <bytes in hexadecimal, or - when empty>
objects <count>
object <cid> <kind number>               one per object, in CID order; the three lines below follow their object
import <cid> <abi> <library> <symbol>    after an object that is a `foreign-function-v1` declaration
secret-release <cid>                     after the `import` line of a declaration that takes a secret pointer
package <cid> <logical identity>         after a package object
declassify <graph cid> <block> <node>    after a graph object, one per node that declassifies, in body order
capabilities
capability <cid> <domains>               one per `foreign-function-v1` declaration, in CID order
indirect <cid> <domains>                 one per indirect call contract (kind 11), in the same CID order
sites
site <caller cid> <cid> <abi> <library> <symbol>      one per `call.foreign` node that the build can reach
indirect-site <caller cid> <contract cid>             one per `call.indirect` node that the build can reach
end
```

`capability` and `indirect` lines are one list in CID order. `<cid>` of a `capability` line is that of the `import` line.

In `abi`, `library`, `symbol` and the logical identity, the bytes `0x21` to `0x7e` stand for themselves, except the
backslash. Every other byte is `\x` and two hexadecimal digits, so a field holds no space or newline. The record holds no
path, time or host name: the same inputs make the same bytes.

## The capability section

It lists every declaration through which the snapshot closure can leave XAX code: system calls
(`linux-x86_64-syscall-v1`, `linux-aarch64-syscall-v1`), startup reads, `xax-host-v1` host operations, and C, Win32,
COM, JVM and Wasm imports. An `indirect` line is a contract of `call.indirect`, whose callee may be foreign code.
`<domains>` are the effect domains of the types in the declared interface (inputs and outputs), in domain number order,
comma separated: `memory`, `io`, `syscall`, `device`, `filesystem`, `network`, `time`, `random`, `privileged`,
`unsafe`, `atomic`. `-` means the interface names no effect. `unresolved` means an interface type is not an object of
the store, so its domain is unknown.

**It is not enforcement and not a permission set.** The domains are what the declaration's author wrote. The verifier
does not check that a system call needs the domain it names, or names one at all (a startup read declares none). The
rule that would make this a capability, a grant-derived value that every OS call needs, is designed in
[ADR-507](../../../XAX_DECISIONS.md#adr-507--capabilities-the-build-records-what-each-import-declares-grant-derived-capability-values-are-designed-not-implemented-issue-457-release-0060-2026-12-23)
and not implemented. What `build` itself refuses under a profile's `import:` grants is
[ADR-535](../../../XAX_DECISIONS.md#adr-535--a-profiles-import-grants-bound-what-build-accepts-issue-457-release-0062-2026-12-25);
this record does not read those grants. The host's own calls behind a `xax-host-v1` operation (for example `mmap` for `commit`) are the
target's lowering and are not listed. Target operations (`target.op`) are not listed.

## Declassifications

A `declassify` line names an `int.zero_extend` that takes `secret<bits<N>>` to `bits<N>`: the block and the node within
it, both counted from 0 in the body of that graph. A `secret-release` line names a `foreign-function-v1` declaration with
an input that is a pointer to a secret type; `verify` admits such an operand only in the call that releases the memory
([ADR-546](../../../XAX_DECISIONS.md#adr-546--secret-memory-and-secret-results-rows-15-23-and-24-of-issue-358-issue-351-release-0062-2026-12-26)).
The two kinds of line are every way a secret leaves XAX values in a verified program. A program that wants none of the
first kind holds the profile `xax-no-declassify-v1` ([`XAX_SPEC.md` §4.9](../../../XAX_SPEC.md#49-secret-bits)).

The tool reads each graph that references a secret type. It knows operations 1 to 95 and ends with status 1 on another
one there, rather than skip it.

## The sites section

`<caller cid>` is the CID of the function that holds the call (for a member of a recursion group, the CID of that
function, not of the group). The second CID of a `site` line is that of the `foreign-function-v1` object, the contract,
and its three fields are those of its `import` line. A call that is written twice gives two lines. An `indirect-site`
line names the call contract: the callee is a value (a platform function table, a thread or lend entry, a callback), so
the record cannot name an import for it.

The walk starts at the build request's entry, at the functions that `android-export-v1`, `windows-pe-export-v1` and
`windows-pe-dllmain-v1` carriers of the package's modules name, and, for a module with an
`android-libxposed-jvm-module-v3` carrier, at every function member of the module (its JSON names the entries). It
follows `call.direct`, group member calls and `function.address`, whether or not a branch can run.
Like the declassification walk, it knows operations 1 to 95 and ends with status 1 on another one, so a new operation
must be added to both.

To check an image, compare the sites with the names that
[`../imports-tool`](../imports-tool/README.md) reads from it: every import has a site or a reason why the compiler added
it, and every site has its import or is expanded in place. The rules of each image kind are in
`compiler/tests/test_xax_image_imports.py`.

## What is checked

Nothing is written unless all of these hold:

- the provenance envelope is a build object of form `PROVENANCE`, its CID is the BLAKE3 of its bytes, and its artifact
  digest is the BLAKE3 of `<artifact>`;
- the snapshot's header root is the provenance's snapshot CID, and the request, target and profile it names are objects
  of the store;
- the store's records are in CID order, each CID is the BLAKE3 of its object, every reference is an object of the store
  and every object but the root is referenced. So the listed objects are exactly the root's closure;
- each function graph the sites walk reads ends where its object ends.

## What it does not say

- A provenance record is not signed. The record does not prove that the compiler built the artifact from the snapshot:
  rebuild and compare, or verify a signature, for that.
- The tool does not check semantic validity or the store's index and digest: run `xaxc verify <snapshot> <out>`.
- `import` lines are the declarations in the snapshot's closure, which may be more than the artifact links: an `import`
  without a `site` is a declaration that the build does not reach. Other kind 6 objects (targets, exports, Android
  component and SDK declarations) appear only as `object` lines.
- The sites are read from the snapshot, not from the artifact. A call that the compiler removes or adds itself does not
  change them; the comparison with the image shows it. A root kind that the walk does not know shows as an import
  without a site.
- A `call.foreign` in a snapshot that is only a build input of another (the library inside an APK) is in the record of
  that library's own build.

Limits: snapshot and artifact under 240 MiB, fewer than 2^20 objects, object records under 128 MiB, a provenance under
4 KiB with a producer identity of at most 64 bytes, argument paths under 4 KiB.

## How it was made

`closure.batch` is a native batch (docs/09_AI_PROTOCOL.md §16) on `../evolution/request-tool/xax_request.xax`, whose
byte helpers, BLAKE3 and file functions it calls by CID; it replaces that store's `main`. `capability.batch` is a second
batch on the store `closure.batch` makes: it adds the capability section and writes the `v2` header.
`declassify.batch` is the third batch: it adds the declassification lines and writes the `v3` header. `sites.batch`
adds the sites section on that store. A scratch script assigned the `P` and `N` numbers and is not kept. Change the
tool by a further batch on `xax_closure.xax`, then `xaxc verify`.

The pinned seed keeps a function's Linux calls only while each call passes four machine values at most, and it refuses,
in a function of five or more, a call whose results are all borrowed views (ADR-485). So `sites.batch` passes the exit
status to the new section through memory and wraps three such calls. A later compiler needs neither.
`xax_closure_windows.xax` is `sh ../windows/generator/generate.sh xax_closure.xax xax_closure_windows.xax`.

```text
xaxc edit ../evolution/request-tool/xax_request.xax closure.batch closure.xax
xaxc edit closure.xax capability.batch capability.xax
xaxc edit capability.xax declassify.batch declassify.xax
xaxc edit declassify.xax sites.batch xax_closure.xax
```

## Checked

Linux x86-64 with the pinned seed, 2026-12-23. `compiler/tests/test_xax_closure_tool.py` checks the capability
section of the tool's own build against the reference decoders, and the declassification lines against programs whose
declassifying nodes are known by construction. `compiler/tests/test_xax_image_imports.py` checks the sites section against
the images; no test covers the rest of the record.

Sites section (`v3`), 2027-01-01, Linux x86-64 (WSL 2), with a compiler of the release 0062 driver (SHA-256
`00e894cb1a30…`):

- EXECUTED: the four batches make the committed store byte for byte with the pinned seed.
- EXECUTED: every committed `.xax` store (620) was resolved and built; each of the 86 that gave an image (58 ELF, 23 PE,
  2 browser pages, 1 WebAssembly module, 1 JAR, 1 raw image) has the sites of its imports and no other; the 36 x86-64 ELF
  and PE images with C or Win64 calls have the sites of `build-report`. The other 534 are rejected or declined and give no image. No committed
  store builds an APK by itself: the test builds those.
- EXECUTED on Windows 11 x86-64: the Windows store, resolved and built by the Windows seed, writes the same record as
  the Linux build of the tool, byte for byte, for both builds of the tool.

Declassification lines (`v3`), 2026-12-31:

- EXECUTED on x86-64 Linux: `declassify.batch` makes the committed store byte for byte from the store before it, with the
  pinned seed; for programs with declassifications in one block, a later block, a recursion-group member, a block that
  nothing reaches, the second result of a node and a byte read from secret storage, the `declassify` lines are exactly
  those of the fixtures; a release of secret memory gives one `secret-release` line; a second run writes the same record.
  The programs are built by a compiler that has the secret memory rules ([ADR-546](../../../XAX_DECISIONS.md#adr-546--secret-memory-and-secret-results-rows-15-23-and-24-of-issue-358-issue-351-release-0062-2026-12-26)).
- EXECUTED on Windows 11 x86-64: the Windows store is resolved and built by the Windows seed, and the built tool records
  its own build with the `v3` header, the same record on a second run. No build with a secret was recorded on Windows.

Capability section (`v2`):

- EXECUTED: the two batches make the committed store byte for byte, and `xaxc verify` accepts it and the Windows store.
- EXECUTED: for this tool's build and for builds of `bbc-android-arm64-jio.xax`, `-jni.xax` and
  `bbc-windows-x86_64-io.xax` (`compiler/integration/bfx`), the `capability` and `indirect` lines equal those derived
  with the reference decoders, line for line (13, 8, 5 and 1 lines).
- EXECUTED: 3,000 byte mutations of one build's snapshot and provenance ended with status 1 (2,897), or with status 0
  and the unchanged record (103).
- EXECUTED under Wine (not Windows evidence): the Windows store's build writes the same record.
- EXECUTED: 2,000 stores with consistent CIDs and one changed `foreign-function-v1` declaration (truncated, bytes
  changed or inserted): 793 ended with status 0, 1,206 with status 1, and one with a bounds trap (`SIGILL`) and no
  output. That one has an identity length encoded in more than 64 bits. The tool does not check that a declaration is
  well formed: run `xaxc verify` for that.

The record before the capability section (`v1`), checked with the store `closure.batch` makes:

- EXECUTED: the batch makes the committed store, which `xaxc verify` accepts.
- EXECUTED: the records of the evidence tool's build (425 objects, 13 imports) and of the compiler's self-build (16,525
  objects, 39 imports, 24 MB artifact) equal, line for line, records derived with the reference decoders. MEASURED: the
  second took 1.85 s wall time and 67 MB peak RSS.
- EXECUTED, status 1 and no output: a changed or truncated artifact; another build's provenance; a truncated, extended,
  empty or wrong-CID provenance, and one naming a snapshot, request, target or profile that the store does not hold; a
  store with an object removed, added, repeated, reordered or changed in kind or body, with another header root or with
  a missing reference; a 65-byte producer identity.
- EXECUTED, status 3: a missing input, three arguments, an unwritable output.
- EXECUTED: 3,000 byte mutations of one build's snapshot and provenance ended with status 1, or with status 0 and the
  unchanged record.
- EXECUTED 2026-12-24 on Windows 11 with the pinned Windows seed: the Windows store's build (SHA-256 `a8244b0d…`) writes
  the same record as the Linux build of the tool, byte for byte, for its own build, for the Linux tool's build and for the
  Windows compiler's self-build (16,785 objects, 39 imports, 25 MB artifact); a wrong artifact ends with status 1 and
  no output, and missing arguments with status 3.
