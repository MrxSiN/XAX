# Checked int32 cells and BFX `03` (release 0049, issue #266)

Three batches per store, applied in this order. Each parent is the store the previous batch makes; the first parents
are BBC's release 0048 stores (`bbc.xax` `6ab6277a…`, `bbc_request.xax` `3afc86df…`, file SHA-256).

| Batch | Store | Parent root |
|---|---|---|
| `0049-bfx-03-bbc.batch` | `../../bbc.xax` | `94f1847a…` |
| `0049-bfx-int32-bbc.batch` | `../../bbc.xax` | `7721b81d…` |
| `0049-bfx-cells-bbc.batch` | `../../bbc.xax` | `454ae289…` |
| `0049-bfx-03-request.batch` | `../../bbc_request.xax` | `eb10533c…` |
| `0049-bfx-int32-request.batch` | `../../bbc_request.xax` | `b6521a87…` |
| `0049-bfx-cells-request.batch` | `../../bbc_request.xax` | `c8bdb2a2…` |

The two stores hold the same functions under the same handles, so each pair differs only in its `R` line. Apply
with `xaxc edit <store> <batch> <out>`, then `xaxc verify <out>`. The results are `bbc.xax` root `3e36e03c…` and
`bbc_request.xax` root `406de944…`. If release 0049 also changes the driver, the rotation rebuilds the stores first
and these batches have to be generated again on the rebuilt roots. They were generated from function views by scratch
tools that are not committed.

- `03`: the decoder (`@dec03`), the record writer (`@f172`), `compile_bfx` (`@f865`) and both importers (`@std3`,
  `@io3`) take format `03`. `02` is rejected.
- `int32`: the standard importer lowers profile `01` (`@i32`).
- `cells`: `--cells int32` on the command line (`@cellsk`, `@wceq`, and the wrappers `@argc2`, `@argv2`, `@cbfx2`
  around private copies `@argc0`, `@argv0`, `@cb0`).

What they do: [INT32.md](../../INT32.md).
