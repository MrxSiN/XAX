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

Nothing persists between calls, and calls on different threads are independent: the object's only writable data are its `.dynamic` section and two GOT slots for `calloc` and `free` that the loader fills once (`R_AARCH64_GLOB_DAT`), checked on a `bbc compile android-arm64-jni` output (2026-12-11, #350). Each JNIEnv call is a function-table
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
- A tape kept between calls (#47's persistent prefix) needs the callback form: from a C caller (CALLBACKS.md) or
  from Java through the JNI-IO target below.

## Evidence

[jni_evidence.json](jni_evidence.json).

## JNI-IO: the callback form from Java (release 0053, issue #342)

```java
static native int run(Object host, java.lang.reflect.Method io, byte[] kept, long limits);
// io is a public instance method int io(int x) of host's class
```

The callback decision of [CALLBACKS.md](CALLBACKS.md), called from Java. Each `,` calls `host.io(256)` and each `.`
calls `host.io(byte)` through `CallIntMethod`, with the answers and the status table of `bfc_io_v1`; `limits` is its
liveness budget. `run` returns the decision's status. Decision: ADR-449.

```text
bbc compile android-arm64-jio:Java_<class>_<method> [-O0|-O1] libprogram.so < program.bf
bbc bind    android-arm64-jio:Java_<class>_<method> [-O0|-O1] < program.bf > program.edit
```

The host request is [bbc-android-arm64-jio.xax](bbc-android-arm64-jio.xax), the symbol rules are those of
`android-arm64-jni`. The export:

1. turns `io` into a method ID with `FromReflectedMethod`;
2. reserves the tape (2,147,246,080 bytes, `calloc`, zeroed) and copies `kept` into its first `kept.length` cells;
3. runs the decision with the host object, the JNIEnv, `limits` and the method ID;
4. copies the first `kept.length` cells back into `kept` (also after a nonzero status), frees the tape and returns the
   status.

So `kept` is the persistent prefix: its length is the caller's choice, the rest of the tape starts at zero on every
call. A Java exception thrown by `io` is cleared and counts as the end of input for a read (status 4) and as a refused
write (status 2).

BBC makes the JNI form from the callback importer's decision ([transactions/jio](transactions/jio/README.md)): the
entry block's `ctx` and `io` become the host reference and the JNIEnv, it gains the method ID, every block gains the
JNI memory effect, which each edge and return passes on, and each call of the `,`/`.` helper becomes a call of the
host's upcall function. Then the glue, export symbol and module are appended as for `android-arm64-jni`.

Limits:

- The method is passed from Java: the glue cannot call `GetMethodID`, which needs two C strings (XAX has no static
  data, and the verifier allows one stack pointer per `call.indirect`).
- Exceptions do not propagate to the caller of `run`; one symbol per library, as for `android-arm64-jni`.

Evidence: [jio_evidence.json](jio_evidence.json).
