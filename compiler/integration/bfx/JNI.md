# BFX decisions behind a JNI export (release 0048)

A Java or Kotlin caller loads the shared object with `System.load` and calls the policy as a `native` method:

```java
static native byte[] run(byte[] in);   // exported as Java_<class>_<method>
```

The library is an `android-arm64-v8a-shared-v5` shared object. Its export copies `in` into the decision's input,
runs the standard BFX decision (the one `bbc bind android-arm64` makes), and returns the output as a new array. A
decision that ends with a nonzero status (the tape edge, or more than 16 MiB of output) returns an empty array.
Decision: ADR-439.

## The export

[bbc-android-arm64-jni.xax](bbc-android-arm64-jni.xax) is the host request, with the standard host's placeholder
decision and the symbol `Java_xax_bfc_Policy_run`. Its export:

1. reserves the decision's three 2,147,246,080-byte views (input, output, tape) with `calloc`: zeroed, and Android
   commits only the pages a program touches;
2. copies `in` into the input view with `GetArrayLength` and `GetByteArrayRegion`;
3. calls the decision with `in_len | 16,777,216 << 32` (input length, output capacity), as the standard host does;
4. makes the result with `NewByteArray` and `SetByteArrayRegion` from the output view, and frees the three views.

Nothing persists between calls, and calls on different threads are independent. Each JNIEnv call is a function-table
load (a target operation, lowered on the AArch64 frame path since ledger `0048-frame-target-op`) in a function of its
own, and the indirect call in a helper without views, because the frame path declines indirect calls (ADR-438).

## Limits

- BBC has no JNI target yet. An export symbol names its function's CID, so binding a program needs that symbol
  recomputed, as BBC's `frame_io` does for the callback form; until BBC does it, a library is made by binding a
  standard record and adding the export (the evidence's method).
- The symbol is one name per library. Two policies in one app are two libraries with two symbols.
- Input and output are copied; a direct `ByteBuffer` cannot be a view (a JNI address has no allocation behind it).
- A tape kept between calls (#47's persistent prefix) needs the callback form from a C caller (CALLBACKS.md).

## Evidence

[jni_evidence.json](jni_evidence.json).
