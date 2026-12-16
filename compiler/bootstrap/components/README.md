# Compiler components and their instances (ADR-469)

A component is a committed store under `compiler/bootstrap/` that more than one consumer uses: its template. An
instance is the template after one native batch that sets its parameters (ADR-469 (2)). A consumer holds the
instance's functions by CID (T-a). A function's CID covers its graph, types and callees, so equal CIDs mean equal
closures.

```text
components/<template>/<consumer>.batch
```

`<template>` and `<consumer>` name stores in `compiler/bootstrap/` without `.xax`. The batch is `xaxc edit` input
(docs/09 §16). An empty batch means the consumer holds the template's functions unchanged. CI's gate jobs check
every batch on Linux and Windows ("Component instances are their consumers' functions"):

1. Make the instance: `xaxc edit <template>.xax <batch> <instance>`, or the template itself when the batch is empty.
2. `xaxc verify` accepts the instance.
3. Every function CID in the instance's listing is in the consumer's listing.

| Template | Consumer | Parameter | Instance |
|---|---|---|---|
| `xax_dex_jvm` | `xax_android` | input source: the next input word comes from the workspace copy at word 264,241,152 plus the cursor, not from the input view | `define` of the reader (template F24, Android F224) and `replace`: 52 functions |
| `xax_aarch64_general` | `xax_android` | none | the template: 146 functions |
| `xax_jvm_general` | `xax_android` | none | the template: 98 functions |
| `xax_store_writer` | `xax_compiler_driver_general` | none | the template: 3 functions |
| `xax_blake3_compress` | `xax_compiler_driver_general`, `xax_blake3_hash`, `xax_store_writer` | none | the template: 1 function |
| `xax_x86_64_backend` | `xax_compiler_driver` | none | the template: 28 functions |

The DEX-JVM input source changes which view is read, so its instance is a `define` of the one reader that reads it,
not a `const` edit (ADR-469 "Limits"). The `replace` rebuilds its two callers (template F6 and F46, Android F60 and
F24), as it rebuilds every function whose closure includes the reader. Changing the constant 264,241,152 in the batch
makes the check fail on those 3 functions.

The production driver holds `xax_store_writer` and `xax_blake3_compress` unchanged, so they are checked against it
without changing it. Not yet components, from a scan of every pair of these stores by function CID (2026-12-16):
`xax_x86_64_general` (Android holds 26 of its 236 functions, the production driver none), `xax_op_typing` (42 of its
88 in `xax_compiler_driver`), `xax_store_verifier` (21 of 29 there), and Android's own parts `xax_dex_bridge` (31 of
35 in Android), `xax_dex_writer` (28 of 32), `xax_android_managed_rules` (21 of 26), `xax_android_resources` (17 of
22), `xax_android_elf` (8 of 11) and `xax_android_rules` (7 of 12). The production driver holds no function of the
others. Making the driver a consumer
changes the driver, so it is release work (`compiler/AGENTS.md`). The instances are derived and not committed: T-b
applies once an instance is committed. T-c is the oracle and corpus agreement of WP4.

Checked on 2026-12-16 with the release 0055 seeds, EXECUTED: the CI step passes on Windows 11 (8 batches, 84 s) and
on Linux x86-64 (WSL 2), and fails as described when the DEX-JVM parameter is changed.
