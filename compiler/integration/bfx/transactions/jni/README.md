# The JNI target (release 0048, issue #51)

| Batch | Store | Parent root |
|---|---|---|
| `0048-bfx-jni-bbc.batch` | `../../bbc.xax` | `374dc643…` |
| `0048-bfx-jni-request.batch` | `../../bbc_request.xax` | `8ca296fa…` |

The parents are BBC's stores after release 0048's driver transactions (the five store-search variant batches, then
`rebuild.sh` with `0048-frame-target-op`), so these batches come after them in the rotation's BBC step,
followed by the liveness batches in `../callbacks/`. Both define
`@frame_jni`, `@imp_sel2`, `@frame_sel2`, `@bind2`, `@compile2`, `@edit_arg` and `@usage_err`, and replace `bind`,
`compile`, the `edit` step's argument helper and the layer's usage-error writer; every other entity
is a CID. Apply with `xaxc edit <store> <batch> <out>`, then `xaxc verify <out>`.

- `bind` and `compile` accept the target `android-arm64-jni:<symbol>` (the Java symbol, 1 to 50 bytes): the flag word
  61448 gets 4, the token's length goes to control word 61520 and its symbol bytes to control bytes 62000-62049, and
  before framing the symbol goes to the hash view (words at 1792, its length at 1856).
- `imp_sel2` gives flags 2 and 3 the callback importer and every other flag the standard one; `frame_sel2` gives
  flag 4 `frame_jni`, 2 and 3 `frame_io`, others the standard framing.
- `frame_jni` writes the standard record for Android, then this program's glue graph, glue function, export symbol and
  JNI module (templates of [bbc-android-arm64-jni.xax](../../bbc-android-arm64-jni.xax)'s, re-indexed for the
  decision's sorted position), and retargets the record to that host: `REPLACE_REFERENCE(package, placeholder module,
  new module)`.

The existing targets give byte-identical records (checked for `android-arm64`, `windows-x86_64` and
`android-arm64-io`).

They also replace the argument helper of `compile`'s in-process `edit` step (`@edit_arg`, the BBC layer's
`@L_e726006e`): it names the host `<dir>bbc-<target>.xax` from the target argument, which it takes only below 32
bytes, so `android-arm64-jni:<symbol>` gave an empty host path and `compile` exited 3. The target is now cut at a `:`
in byte 17. The usage message lists the five targets in its three copies: `compile`'s usage and usage-error
messages, and the layer's `@L_790702f4` (`@usage_err`), which `compile` with a bad argument prints. See [JNI.md](../../JNI.md).
