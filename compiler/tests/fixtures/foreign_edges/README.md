# Rejected foreign edges

Each store is its batch applied to a BBC request store of
[`compiler/integration/bfx`](../../../integration/bfx/CALLBACKS.md). `compiler/tests/test_xax_foreign_edges.py` keeps
the verdicts. The other edges have their fixtures elsewhere: see
[the trust boundary](../../../../docs/TRUST_BOUNDARY.md#2-edges).

| Store | Request store | What the change does | `xaxc verify` |
|---|---|---|---|
| `jni-environment-read` | `bbc-android-arm64-jni` | loads a byte through `JNIEnv*` | `MEMORY-PROVENANCE-PROVEN` |
| `jni-reference-forged` | `bbc-android-arm64-jni` | passes `JNIEnv*` where a JNI reference is expected | `GRAPH-CALL-CONTRACT` |
| `jni-effect-dropped` | `bbc-android-arm64-jni` | returns a JNI memory effect that a table load consumed | `RESOURCE-LINEAR-CONTINUATION` |
| `io-arguments-swapped` | `bbc-windows-x86_64-io` | calls the host's `io` with two arguments exchanged | `INDIRECT-CALL-BOUNDED-CONTRACT` |
| `io-pointer-forged` | `bbc-windows-x86_64-io` | calls the context pointer as the `io` function | `GRAPH-CALL-CONTRACT` |
| `io-android-arguments-swapped` | `bbc-android-arm64-io` | calls the host's `io` with two arguments exchanged | `INDIRECT-CALL-BOUNDED-CONTRACT` |
| `io-android-pointer-forged` | `bbc-android-arm64-io` | calls the context pointer as the `io` function | `GRAPH-CALL-CONTRACT` |
| `jio-host-as-method` | `bbc-android-arm64-jio` | passes the host object as the method identity | `GRAPH-CALL-CONTRACT` |
| `jio-effect-dropped` | `bbc-android-arm64-jio` | returns a memory effect that an upcall consumed | `RESOURCE-LINEAR-CONTINUATION` |
