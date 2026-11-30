# Callback decisions (release 0047, issues #47 and #267; liveness budget release 0048)

| Batch | Store | Parent root |
|---|---|---|
| `0047-bfx-callbacks-bbc.batch` | `../../bbc.xax` | `cfc97ded…` |
| `0047-bfx-callbacks-request.batch` | `../../bbc_request.xax` | `30bab348…` |

Both batches define `@imp_io` (the callback importer), `@frame_io`, `@imp_sel`, `@frame_sel`, `@compile_cb` and
`@bind_cb`, and replace F1063 (`compile`) and F97 (`bind`). Every other entity is a CID. What they do:
[CALLBACKS.md](../../CALLBACKS.md).

## The liveness budget (release 0048, #267 point 3)

| Batch | Store | Parent root |
|---|---|---|
| `0048-bfx-liveness-bbc.batch` | `../../bbc.xax` | `c072a9a8…` |
| `0048-bfx-liveness-request.batch` | `../../bbc_request.xax` | `a5b5fc66…` |

The parents are BBC's stores after `../jni/`, so these go after the JNI batches in the rotation's BBC step. Both
define `@fold` (is a `[`'s body a folded group?) and `@imp_io2` (`imp_io` with the budget) and replace `imp_io`
(F244); entities are CIDs. They were generated from `imp_io`'s view by a scratch tool (not committed) and checked
against an independent transform of `imp_io`'s output. What they do: [CALLBACKS.md](../../CALLBACKS.md).
