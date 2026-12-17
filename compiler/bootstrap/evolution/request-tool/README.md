# The build request a driver store compiles to, as an XAX program

`xax_request.xax` is an XAX build request store (RFC `docs/proposals/build-bootstrap-rotation-rfc.md` §6, step 5 of
§13.7). Since 2026-11-25 (`driver.batch`) its main has the general driver's entry and reaches files only through the
driver's host functions, so `../../windows/generator/generate.sh` hosts it: `xax_request_windows.xax` is its output,
which `request.sh` builds with the pinned Windows seed under Git for Windows' `sh`.

```text
xax_request <driver> <target> <out>
```

It writes the build request store for the driver store `<driver>`: the same transformation as the reference
`xax_selfhost_compiler.compiler_request`. `<target>` is a target object as a file: kind, schema, references and body,
the bytes a CID hashes after the domain. `x86_64-linux-elf-exec-v1.target` is the Linux one and
`x86_64-windows-pe-v1.target` the Windows one (the target object of the Windows requests `generate.sh` made). Since
OI-70 WP6 part 2 (ledgers `0056-wp6-D*`) the driver reaches the host only through H1 members, so the Windows seed's
request is this tool's output for the PE target and `generate.sh` no longer rewrites the compiler.

- The driver's objects are kept byte for byte, except its program root.
- Three objects are added: the profile, the package `xax-compiler` (its module and, as build entry `xaxc`, the
  module's first function), and the build request. The target object is added too when the driver lacks it.
- Each new object's reference indices follow CID order, and each CID is the program's own BLAKE3 hash.
- The store is written: the header naming the request as root, the records in CID order, the index, and the
  whole-store digest.

`sh request.sh <driver> <target> <out>` builds the program with the pinned seed (`XAXC` names another compiler) and
runs it. Exit status 0 means the store was written; 1 means the driver has no program root, module or function
entry, or is not under 240 MiB, and nothing is written.

How it was made, without a generator of its logic:

- `request.batch` is a native batch (docs/09_AI_PROTOCOL.md §16) on `../ledger-tool/seed.xax`, the ledger tool's
  one-function seed. Its result is `xax_request.xax`, and `xaxc verify` accepts it.
- The batch supplies its own pointer, view and declaration objects:
  - buffers are `ptr<bits32>` views, because the BLAKE3 entry takes that type, and a cast from `bits8` to `bits32`
    is declined;
  - so every access is 4 bytes wide, and a byte store is a read-modify-write of its word;
  - mmap, munmap, read and write declarations are supplied for those pointer and view types.
- `@b3` and `@b3c` are the views of `../../xax_blake3_hash.xax` (S2) as `xaxc edit` shows them. Their CIDs are
  unchanged.
- Change it by a further batch on `xax_request.xax` (`xaxc edit` lists and shows its functions), then `xaxc verify`.

Limits:

- The driver must be under 240 MiB (251,658,240 bytes). The index is staged above that in the 256 MiB output view,
  and the BLAKE3 entry reads at most 256 MiB (2026-12-16, `capacity.batch`; until then 63 MiB and 64 MiB, which the
  release 0055 driver, 65,917,087 bytes, missed by 143,201 bytes). The tool refuses a larger driver.
- A target file holds at most 191 bytes.
- The driver's metadata records are not copied. It has none, and the request has none.

Checked on Linux x86-64 (WSL 2, the pinned seed `0cd26742…`), EXECUTED:

- On the ledger 0032 driver with the Linux target, the output equals `seed/xax_compiler_request.xax` byte for byte
  (SHA-256 `8345f64d…`), which the reference `compiler_request` also gives.
- It took 3.3 s wall time and 123 MB peak RSS; a request-mirror ledger transaction takes about 41 s of `edit`.
- A missing driver file exits 1 and writes nothing.

## Driver-shaped main (2026-11-25)

`driver.batch` on the previous `xax_request.xax` replaces `main` (F9) and keeps the computation: the same calls, in the
same order, on views of the same `ptr<bits32>` types, which the driver's `xax-host-v1` reserve and commit give through
`heap.view`. It supplies the driver's declarations (and a free declaration for `ptr<bits32>` with the 64 MiB view, the
driver's 2 KiB one with that view type swapped in) and the driver's five host functions. Files are read through a
64 KiB byte staging view and copied in 4-byte words, the last partial word by read-modify-write; the target is one read
of at most 191 bytes, as before. EXECUTED: in WSL 2 with the release 0042 seed its output for the current driver and
the Linux target equals the previous program's and `seed/xax_compiler_request.xax` (`fa474368…`), and a missing driver
or a non-driver file exits 1 and writes nothing, as before. On Windows 11 the Windows build (65,024 bytes) writes the
same request (1 s), and `evolve.sh check`, which derives it, passes there (4 s).

## 256 MiB views (2026-12-16, OI-70 N7)

`capacity.batch` on the previous `xax_request.xax` gives the three 64 MiB views 256 MiB, as the driver's own store
views have been since ledger 0005 (ADR-370), and raises the driver limit and the index's staging offset from 63 MiB to
240 MiB. As in `../../windows/generator/capacity.batch`, it supplies the 256 MiB view type (`4776812…`) and `replace`s
the 64 MiB one (`dfec06…`), which the BLAKE3 entry takes too, and supplies the free declaration again with the new
type; `main` and every function between it and a changed constant are redefined and call each other by `@name`.
