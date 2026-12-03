# Checked int32 cells and BFX `03` (release 0049, issue #266)

Three batches per store, applied in this order. Each parent is the store the previous batch makes; the first parents
are BBC's stores rebuilt from the release 0049 driver (`bbc.xax` `e7db993e…`, `bbc_request.xax` `bc7da94b…`, file
SHA-256; see [the native README](../production_driver/native/README.md#release-0049-the-int32-front-end-names-the-production-entry-2026-12-03)).

| Batch | Store | Parent root |
|---|---|---|
| `0049-bfx-03-bbc.batch` | `../../bbc.xax` | `6753caae…` |
| `0049-bfx-int32-bbc.batch` | `../../bbc.xax` | `e467da51…` |
| `0049-bfx-cells-bbc.batch` | `../../bbc.xax` | `a9c82135…` |
| `0049-bfx-03-request.batch` | `../../bbc_request.xax` | `1c7f9721…` |
| `0049-bfx-int32-request.batch` | `../../bbc_request.xax` | `b709a803…` |
| `0049-bfx-cells-request.batch` | `../../bbc_request.xax` | `b6f43796…` |

The two stores hold the same functions under the same handles, so each pair differs only in its `R` line. Apply
with `xaxc edit <store> <batch> <out>`, then `xaxc verify <out>`. The results are `bbc.xax` root `e19ab1fb…` and
`bbc_request.xax` root `32035173…`. The batches were first made on the release 0048 stores (roots `94f1847a…` and
`eb10533c…`) and generated again here by renaming their store handles by CID: every function they name or call is
the same in both stores. They were generated from function views by scratch tools that are not committed.

- `03`: the decoder (`@dec03`), the record writer (`@f172`), `compile_bfx` (`@f865`) and both importers (`@std3`,
  `@io3`) take format `03`. `02` is rejected.
- `int32`: the standard importer lowers profile `01` (`@i32`).
- `cells`: `--cells int32` on the command line (`@cellsk`, `@wceq`, and the wrappers `@argc2`, `@argv2`, `@cbfx2`
  around private copies `@argc0`, `@argv0`, `@cb0`).

What they do: [INT32.md](../../INT32.md).
