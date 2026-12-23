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

## Release 0060: folded int32 records and the callback forms (issue #455)

| Batch | Store | Parent root | Result root |
|---|---|---|---|
| `0060-int32-fold-bbc.batch` | `../../bbc.xax` | `7aa3751e…` | `733f110f…` |
| `0060-int32-fold-request.batch` | `../../bbc_request.xax` | `02ed799a…` | `ac8fa0e0…` |

The two batches differ only in their `R` line. Each defines and replaces:

- `@std32`: the standard importer. It lowers CLEAR, ADD, CHECK and MOVE for profile `01` and drops the pre-pass flag
  that declined them. In profile `01` the seven int32 constants now come before the constant pool.
- `@io32`: the callback importer. It lowers profile `01` (it returned status 7 before).
- `@cbfx32` and `@fold32`: `compile_bfx` runs the fold at level `1` in both profiles and puts the profile byte in front
  of its input. `@fold32` is BBC's `compiler/fold.bf` (SHA-256 `e5526f4d…`) compiled by the release 0059 `bbc.exe`
  with `bind windows-x86_64 -O1`, with the source view's type and bound (268,500,991) in place of the tape's. The
  fold it replaces was a `-O0` import.

A profile `00` record imports to the same decision as before, byte for byte.
