# The foreign-code trust boundary

This document states where XAX's verified guarantees stop. The verifier checks the XAX side of every edge to code it
did not verify. What the other side does is trusted through a declared contract and is not proved.

Normative rules are in [`XAX_SPEC.md` §12.3](../XAX_SPEC.md#123-foreign-importexport-contracts) (foreign contracts) and
[§13.5](../XAX_SPEC.md#135-trusted-core) (trusted core); this document only collects them per edge and links to them.
Report a way across this boundary that breaks a guarantee as [`SECURITY.md`](../SECURITY.md) describes.

## Contents

- [1. What "verified" covers](#1-what-verified-covers)
- [2. Edges](#2-edges)
- [3. What the other side is trusted to do](#3-what-the-other-side-is-trusted-to-do)
- [4. Audit view](#4-audit-view)
- [5. Isolation mode](#5-isolation-mode)
- [6. Failure: traps, status paths, unwinding and thread-local storage](#6-failure-traps-status-paths-unwinding-and-thread-local-storage)

## 1. What "verified" covers

A program the verifier accepts never reads or writes outside live storage, never uses storage after its lifetime, and
keeps its effect frontiers linear, **through XAX memory operations**
([`docs/04_MEMORY_RESOURCES.md` §12](04_MEMORY_RESOURCES.md#12-core-invariants)). The guarantee covers XAX code only. A
foreign function receives pointers, lengths and memory effects, and nothing in XAX checks what it does with them.

The trusted computing base therefore includes, besides the verifier and the compiler (§13.5):

- every foreign function the program calls, within its declared contract;
- the operating system, loader and platform runtime (ART for JNI and libxposed modules, the Windows loader, `libc`);
- the hardware.

## 2. Edges

| Edge | The verifier checks (XAX side) | Trusted (other side) | Rejection fixtures |
|---|---|---|---|
| `call.foreign` | Operand types match the declared contract; pointer operands come with the memory effect of their storage; a pointer whose storage has ended, or whose fact is stale, is rejected (`MEMORY-LIFETIME-LIVE`, OI-67); allocator results start a raw fact; the call consumes and returns the effect frontiers it names; no operand or result reaches a call-interface pointer whose interface has a proof value (`FOREIGN-CALL-CODE-POINTER`, ADR-514); `pointer.address` of a call-interface or lend-entry pointer, or of memory that holds one, is refused (`MEMORY-ADDRESS-CODE-POINTER`, ADR-560). | The callee touches only the memory its contract names, within the extents passed, only for the duration of the call, and returns values of the declared types. | `declared_rejections/` d003, d011 (contract), e023-e025 (`MEMORY-LIFETIME-LIVE`); `native/0060/failure-unwinding-abi` (`FOREIGN-CALL-ABI`) |
| `call.indirect` | The target is a `function.address` of a matching interface (OI-69); heap-view triples in the contract are whole, live views of the right storage (OI-66); stack pointers pass the stack proof; pointer operands are bounds-checked against the contract (OI-68); through the generic code address of foreign code, no operand or result reaches a call-interface pointer whose interface has a proof value (ADR-514). | Nothing beyond `call.foreign` when the target is foreign; an XAX target is verified on its own. | `declared_rejections/` d002, d019, d020, e021, e022 |
| `call.direct`, `call.group` | The callee is verified; plain pointer operands name live storage (ADR-447); group calls take pointers only inside view triples. | Nothing. | not a foreign edge |
| Stored pointers | A pointer written to memory must be provenance-free: no local fact, defined by `function.address`, `call.foreign` or a load (ADR-450). | A pointer read back from memory that foreign code wrote is trusted to be valid for its declared use. | `declared_rejections/` p008 |
| Exports and lend entries | An exported function is verified like any other; a lend entry takes only C scalars and one read-only, initialized view triple and returns it unchanged (ADR-115). A foreign entry with proof parameters is refused. `function.address` gives a foreign entry type only to a function whose parameters and results reach no call-interface pointer whose interface has a proof value, and an exported function (named by a `TARGET` carrier or a package's build entry) has no parameter or result that reaches one (ADR-514). A function given a foreign entry type has no parameter that reaches a code pointer, a build request's entry takes and returns no linear resource other than a heap view and returns each one it takes, and a function an export carrier names returns no linear resource that it did not take (ADR-541). | The foreign caller passes a pointer and extent that really describe one live, readable region for the duration of the call. | `declared_rejections/` d004, d006, d008; `native/0060/foreign-export-*`, `native/0062/entry-*` |
| Board `target` operations | A device address does not lie in the image's memory: every access of the package lies in a device window the image writer knows, and registers and instructions are listed ones (`BOARD-DEVICE-MEMORY`, ADR-552). No operation yields or takes a pointer (`BOARD-OPERATION-VALUES`). A contract-owned resource state is moved only by the package's operations (`RESOURCE-STATE-TRANSITION`, ADR-503). | The device in a window behaves as the board package describes it, and the package's states describe the device. | `test_native_0062_board.py`, `test_xax_board_actuator.py` |
| JNI | `JNIEnv`, `jobject` and method identities are opaque values the program cannot forge or dereference; JNI calls go through declared contracts. | The JVM and ART: reference validity, exception state, and the behavior of every JNI function. | `foreign_edges/jni-*` |
| Callbacks (BBC `-io`, `-jio`) | The callback decision is an ordinary verified function; host pointers stay opaque. | The host's `io` function and, for JNI-IO, the Java `Method` passed in. | `foreign_edges/io-*`, `jio-*` |
| Platform capabilities | Each capability is an explicit effect resolved at build time (§12.4); no runtime probe is added. | The platform implements the capability as specified. | `CAP-IMPORT` cases of `test_xax_selfhost_capability.py` |
| Seeds and stores | Every object is content-addressed and checked against its CID before use (§15.6). | The pinned seed binaries themselves: they are self-built (C2 = C3) but not independently verified or signed (#354). | `declared_rejections/` s001-s007 |

The fixtures are under `compiler/tests/fixtures/` (`declared_rejections`, `foreign_edges`) and
`compiler/bootstrap/evolution/` (`native/`).

## 3. What the other side is trusted to do

A foreign contract can preserve, adapt, weaken or mark unknown each property it carries, but cannot create one
(§12.3). In practice every foreign contract XAX ships assumes:

- **Bounds:** the callee accesses only `[pointer, pointer + extent)` for each pointer and extent passed.
- **Lifetime:** the callee keeps no pointer after it returns, unless the contract declares an ownership transfer.
- **Aliasing:** two pointers the contract declares distinct are used as distinct.
- **Effects:** the callee performs only the effects the contract names; no hidden allocation, locking or I/O.
- **Return:** a foreign function either returns to its caller or ends the whole process. It does not end only the calling
  thread, unwind XAX frames or jump past them. JVM exceptions are described in §6.
- **Unwinding:** no foreign exception crosses into XAX code except through an explicit adapter (§6.3); see §6.
- **Concurrency:** the callee does not run XAX code on another thread. A thread start is the declared exception: it runs
  a function that was verified as a foreign entry, with a machine value as its argument
  ([ADR-530](../XAX_DECISIONS.md#adr-530--the-first-thread-library-structured-start-and-join-and-a-mutex-whose-value-is-copied-issue-350-release-0062-2026-12-25)).
  A spawn through a thread entry (`XAX_SPEC.md` §7.3) is trusted to start it at most once with exactly the released
  view and to write the handle, and its join to report zero only after that thread returned. The verifier keeps the
  handle from every other node between the spawn and its join and lets the slot be read once. That no foreign code
  closes it in another way (a guessed value, or a value that was closed before and was given out again) is trusted.
  A read spawn is trusted to give the thread the view for reading only, and every foreign function is trusted to write
  nothing through a pointer whose type has no write permission.
- **Secrets:** a declaration that releases a heap view of secret memory is given its secret pointer and is trusted with
  the bytes; no other declaration is given secret memory. In a program with secrets, a declaration that allocates is
  trusted to zero the storage it gives, and storage passed to foreign code is written first. The closure record lists each such declaration and each node that
  declassifies; the profile `xax-no-declassify-v1` refuses declassification, not a release. Nothing erases ended secret storage
  ([ADR-546](../XAX_DECISIONS.md#adr-546--secret-memory-and-secret-results-rows-15-23-and-24-of-issue-358-issue-351-release-0062-2026-12-26)).

A foreign function that breaks one of these can break every XAX guarantee, as a C library can for a Rust program.

## 4. Audit view

`xaxc build-report` (report version 5, [ADR-463](../XAX_DECISIONS.md#adr-463--the-size-report-lists-every-import-site-with-its-foreign-contract-issue-355-release-0055-2026-12-11))
lists every import site of an x86-64 image: the calling function's row and the CID of the `foreign-function-v1`
object it calls. That object is the contract: its identity holds the ABI, library, symbol, typed interface and heap
contracts. System calls and `xax-host-v1` calls are lowered inline and are not sites in that report.

For every image kind, [`compiler/bootstrap/closure-tool`](../compiler/bootstrap/closure-tool/README.md) lists the sites
from the snapshot (system calls and host operations included, and each `call.indirect` with its call contract), and
[`compiler/bootstrap/imports-tool`](../compiler/bootstrap/imports-tool/README.md) lists the imports of the finished
image. `compiler/tests/test_xax_image_imports.py` checks one against the other in both directions.

A declaration may also state its stack need ([ADR-547](../XAX_DECISIONS.md#adr-547--bounded-stack-a-foreign-declaration-states-its-stack-need-issue-352-release-0062-2026-12-26)): XAX does not check it against the foreign code. The need includes what the callee calls, XAX functions that it re-enters included. The x86-64 size report adds it to the stack bound only where foreign code holds no XAX code address (the profile holds and there is no export); elsewhere the bound is unknown.

## 5. Isolation mode

`xax.sandbox.seccomp` ([ADR-465](../XAX_DECISIONS.md#adr-465--isolation-mode-a-seccomp-sandbox-library-family-issue-355-release-0055-2026-12-11))
is a standard library family whose parameter is the set of allowed Linux x86-64 system calls. Its one export,
`enter`, writes a seccomp filter into a view the caller provides and installs it on the calling thread, after
`prctl(PR_SET_NO_NEW_PRIVS)`. From then on every other system call of that thread and the threads it starts fails
with `EPERM`, whether XAX or foreign code makes it, and a call through another architecture's entry ends the process.
`exit_group` is always allowed. The foreign calls keep their declared contracts; the filter bounds what the foreign
side can do to the rest of the system.

To isolate an untrusted library from the XAX program itself, call it in a separate process: the process calls `enter`
with the calls the library needs and then the library, and returns results through a pipe or a shared mapping. The
filter does not protect memory inside one process: a foreign function there can still write any XAX memory (§3).

Limits: Linux x86-64 only; at most 64 allowed calls; system call arguments are not filtered.

## 6. Failure: traps, status paths, unwinding and thread-local storage

The contracts of [ADR-509](../XAX_DECISIONS.md#adr-509--failure-contracts-traps-status-paths-foreign-unwinding-and-thread-local-storage-issue-459-release-0060-2026-12-23).
Fixtures: `failure-*` in
[`compiler/bootstrap/evolution/native/0060/`](../compiler/bootstrap/evolution/native/0060/README.md).

| Subject | The verifier checks | Trusted or not provided |
|---|---|---|
| Status paths | A status is an ordinary value. Every path, a status path included, consumes each linear value: a resource, a storage owner, an effect (`RESOURCE-LINEAR-CONTINUATION`, `RESOURCE-EACH-CONTROL-PATH`). | Only what is typed as a resource or storage owner is tracked. A handle a declaration types as `bits<64>` is not. |
| `trap` in a function | The block that ends in `trap` consumes every resource value it holds; effects end there ([`XAX_SPEC.md` §3.7](../XAX_SPEC.md#37-control)). | - |
| A trap inside an operation or callee | Nothing is released: no handler or destructor runs. | The platform reclaims what it reclaims for an ended process. External state (files, peers, devices) stays as it was. |
| What a trap ends | - | On the native targets the trap is a faulting instruction, and the process ends when nothing handles the fault. A foreign signal or exception handler that catches it and continues is outside the contract. On the JVM a trap throws `java.lang.Error` (a zero divisor `ArithmeticException`), which a Java caller of an XAX method can catch: the process does not necessarily end. |
| Foreign unwinding | A declaration names a supported ABI; any other name, an unwinding one included, rejects (`FOREIGN-CALL-ABI`). The JVM catching ABIs return the exception as a value ([ADR-406](../XAX_DECISIONS.md#adr-406--catching-jvm-foreign-calls-issue-49)). | That the function behind any other declaration does not unwind across XAX frames. x86-64 PE and ELF images carry no unwind tables. On the JVM an exception escaping a non-catching foreign call unwinds the XAX frames with no release, like a trap. |
| Thread-local storage | XAX has no thread-local operation, and no x86-64 image declares a TLS segment or TLS callbacks ([`11_ABI_PLATFORM.md` §17](11_ABI_PLATFORM.md#17-windows-x86-64-hosted-pe-slice-2026-10-02), [§19](11_ABI_PLATFORM.md#19-linux-x86-64-hosted-slice-2026-10-02)). | Foreign code may use its own thread-local storage, such as a C runtime's `errno`, inside its contract. |

Process entry and exit on further platforms, TLS in XAX code and unwind tables stay open
([OI-33](../XAX_OPEN_ISSUES.md#oi-33--hosted-process-lifecycle-unwind-and-tls-contracts)).

