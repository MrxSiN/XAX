# BFX `05` (GMUL) in the decoder and both importers (issue #296)

One batch per store. Each replaces three functions: the decoder (`F15`, defined as `@dec05`), the standard importer
(`F757`, `@gstd`) and the callback importer (`F1071`, `@gio`); both importers call `@dec05`. The two stores hold the
same functions under the same handles, so the batches differ only in their `R` line.

| Batch | Store | Parent root | Result root |
|---|---|---|---|
| `0053-gmul-bbc.batch` | `../../bbc.xax` | `72208621…` | `33c90fb8…` |
| `0053-gmul-request.batch` | `../../bbc_request.xax` | `b529b831…` | `436c50a4…` |

Apply with `xaxc edit <store> <batch> <out>`, then `xaxc verify <out>`. The parents are the release 0052 stores. The
batches were generated from the functions' views by scratch tools that are not committed: the importer handler is
MUL's handler with its fragment rewritten, and every opcode-length formula and dispatch found by pattern.

What they do: [GMUL.md](../../GMUL.md).
