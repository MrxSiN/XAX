# Callback decisions (release 0047, issues #47 and #267)

| Batch | Store | Parent root |
|---|---|---|
| `0047-bfx-callbacks-bbc.batch` | `../../bbc.xax` | `cfc97ded…` |
| `0047-bfx-callbacks-request.batch` | `../../bbc_request.xax` | `30bab348…` |

Both batches define `@imp_io` (the callback importer), `@frame_io`, `@imp_sel`, `@frame_sel`, `@compile_cb` and
`@bind_cb`, and replace F1063 (`compile`) and F97 (`bind`). Every other entity is a CID. What they do:
[CALLBACKS.md](../../CALLBACKS.md).
