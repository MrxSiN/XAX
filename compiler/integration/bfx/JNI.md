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
decision and the symbol `Java_xax_bfc_Policy_run`: a package with two modules, `bfc_jni_abi_v1` (the build entry)
and the JNI module (the glue function and its export). Its export:

1. reserves the decision's three 2,147,246,080-byte views (input, output, tape) with `calloc`: zeroed, and Android
   commits only the pages a program touches;
2. copies `in` into the input view with `GetArrayLength` and `GetByteArrayRegion`;
3. calls the decision with `in_len | 16,777,216 << 32` (input length, output capacity), as the standard host does;
4. makes the result with `NewByteArray` and `SetByteArrayRegion` from the output view, and frees the three views.

Nothing persists between calls, and calls on different threads are independent. Each JNIEnv call is a function-table
load (a target operation, lowered on the AArch64 frame path since ledger `0048-frame-target-op`) in a function of its
own, and the indirect call in a helper without views, because the frame path declines indirect calls (ADR-438).

## Building one

```text
bbc compile android-arm64-jni:Java_<class>_<method> [-O0|-O1] libprogram.so < program.bf
```

`compile` runs the four steps below in one process, with the host request beside `bbc.exe`, and writes
`libprogram.so`, `libprogram.so.xax` and `libprogram.so.provenance`. By hand:

```text
bbc bind android-arm64-jni:Java_<class>_<method> [-O0|-O1] < program.bf > program.edit
xaxc edit bbc-android-arm64-jni.xax program.edit bound.xax
xaxc resolve bound.xax snapshot.xax
xaxc build snapshot.xax libprogram.so provenance
```

The symbol is the JNI name of the Java method (`Java_` + the class with `_` for `.` + `_` + the method), 1 to 50
bytes. BBC writes the program's glue, export symbol and module itself ([transactions/jni](transactions/jni/README.md)).

## Limits

- The symbol is one name per library, at most 50 bytes. Two policies in one app are two libraries with two symbols.
- Input and output are copied; a direct `ByteBuffer` cannot be a view (a JNI address has no allocation behind it).
- A tape kept between calls (#47's persistent prefix) needs the callback form from a C caller (CALLBACKS.md).

## Evidence

[jni_evidence.json](jni_evidence.json).
