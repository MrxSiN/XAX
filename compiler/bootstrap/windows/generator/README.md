# The Windows seed's build request, generated

Since OI-70 WP6 part 2 (2026-12-17) the compiler's Windows request is `../../evolution/request-tool/request.sh`
with `x86_64-windows-pe-v1.target`: the driver calls H1 members, which each target lowers. `generate.sh` still hosts
the tool stores (`*_windows.xax`) until they call H1 members too; what follows about the compiler request is
historical.

`sh generate.sh <request> <out>` writes the Windows seed's build request from the shared compiler request
(`../../seed/xax_compiler_request.xax`). Build it as `../README.md` describes:

```text
xaxc resolve <out> snapshot.xax
xaxc build snapshot.xax xaxc.exe xaxc.provenance
```

It replaces the hand-written `hosting.batch` and `pe_target.edit`, which had to be rewritten for each ledger (RFC
`docs/proposals/build-bootstrap-rotation-rfc.md` §7, step 5 of §13.7).

`xax_hosting.xax` is an XAX build request store with the general driver's entry (since 2026-11-25, `driver.batch`),
so it hosts itself: `xax_hosting_windows.xax` is its own `generate.sh` output, which `generate.sh` builds with the
Windows seed under Git for Windows' `sh`. It has three commands:

```text
xax_hosting e <request> <listing> - <out>    main's handle ("F<n>"): the request's package's build entry, found in
                                              the listing (`xaxc edit <request> <empty file>`)
xax_hosting b <view> <listing> <layer> <out> the hosting batch for main's view (`xaxc edit <request> F<n>`)
xax_hosting r <hosted> <template> - <out>    the ledger 0032 PE target record for the hosted store (no longer used)
```

`-` stands for any file; `generate.sh` passes `/dev/null`.

**The hosting batch** consists of:

1. the view's root line and main's handle;
2. the fixed layer: the head of `../host_layer.txt`, its Windows declarations, and the bodies `@w_open`…`@w_exit`,
   `@w_argc`, `@w_argcopy` and `@w_handler`;
3. `@w_main`: main's view, with three rewrites —
   - a call of a host function (`host_open`, `host_read`, `host_write`, `host_close`, `host_exit`, found by CID
     in the listing) calls its Windows body instead;
   - the startup read `argc` becomes a call of `@w_argc`;
   - the startup read `arg_copy` becomes a call of `@w_argcopy`, which also takes and returns the argument view.
     In every later line its value becomes `.R3`, its memory `.R2`, and the view parameter `.R1`;
4. the layer's tail, `@XAXC`, the process entry;
5. `replace F<main> @XAXC`;
6. `replace F<h> @w_open` (and `@w_read`, `@w_write`, `@w_close`, `@w_exit`) for each host function the listing holds,
   so a function other than `main` that calls one calls its Windows body too (`hosts.batch`, 2026-12-11). Where only
   `main` calls them the lines change nothing: every hosted store made before is made byte for byte again.

**The target** is replaced by a batch (2026-11-25): `generate.sh` writes the hosted store's root line and `F0` before
`pe_target.batch`, which supplies the `x86_64-windows-pe-v1` target (`define @pe` / `object 6 0x…`) and replaces the
shared request's target `28f1deec…` with it (`replace <CID> @pe`, ledger 0042). For the compiler request it makes the
same bytes as the earlier record template (`pe_target.template`, deleted), and it works for any store whose request
names that target, such as the status tool's.

How it was made, without a generator of its logic:

- It is a native batch, `generator.batch`, on `../../evolution/ledger-tool/seed.xax`. Its result is
  `xax_hosting.xax`, and `xaxc verify` accepts it.
- It reuses the request tool's declarations and byte helpers (`../../evolution/request-tool/README.md` gives
  their rules).
- Change it by a further batch on `xax_hosting.xax`, then `xaxc verify`.
- `entry.batch` (2026-11-25) is that: `e` read the package entry's reference index at body byte 22, the compiler
  package's layout, and so missed the ledger program's entry. It now reads it after the package identity and the entry
  name (one module, no dependencies, one entry, as every hosted request has). `xax_hosting.xax` is `generator.batch`
  then `entry.batch` on the ledger seed.
- `hosts.batch` (2026-12-11, release 0055) is item 6 above: `@mb` loops over the five host handles it already saved
  and writes a `replace` line for each one found. In release 0055 a driver function other than `main` (`2dfeea38…`)
  calls them, so without it the Windows request kept the Linux system calls and `build` declined
  (`NATIVE-FOREIGN-ABI`).
- `driver.batch` (2026-11-25) gives `main` the general driver's entry and host functions; every store `generate.sh`
  made before (the compiler request and the status, ledger, request and release tools) is made byte for byte again.
- `capacity.batch` (2026-12-16, OI-70 N7) gives the four file views 256 MiB instead of 64 MiB, as the driver's own
  store views have been since ledger 0005 (ADR-370). It supplies the 256 MiB view type (`4776812…`, the driver's) and
  `replace`s the 64 MiB one (`dfec06…`), supplies the free declaration again with the new type, and moves the scratch
  words from just under 60 MiB to just under 252 MiB, the same distance below the view's end. `main` and every
  function between it and a scratch word are redefined in the batch and call each other by `@name`, so only `main` and
  the type are replaced. Every other store `generate.sh` makes is made byte for byte again, the compiler's Windows
  request included (`f4c7000a…:65935054`, the 0055 confirmation).

**Limits:**

- Main must have at most two `arg_copy` reads, and each must take its view as the parameter right after its pointer
  (the shape main has had since ledger 0031).
- Every file must be under 252 MiB. A file is read in 64 KiB pieces and the read stops, without an error, when the
  next piece would pass 256 MiB; `generate.sh` lists the request with `xaxc` first, which rejects a store over
  268,435,328 bytes (`DRIVER-FILE-CAPACITY`), so the request is never cut. Until 2026-12-16 the views were 64 MiB, and
  `e` read only the request's first 64 MiB: it worked while the request's root object lay there.
- On Linux x86-64 the Linux seed builds `xax_hosting.xax`; on Windows the Windows seed builds `xax_hosting_windows.xax`
  (2026-11-25: there `generate.sh` makes the compiler's Windows request byte for byte, `0ee68b3c…`, in 296 s).
- A new host function or startup read needs a new layer and a new rewrite rule.
