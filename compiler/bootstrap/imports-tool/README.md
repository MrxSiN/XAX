# The import list of an image as an XAX program

A part of row 22 of [#358](https://github.com/MrxSiN/XAX/issues/358): the names that each image kind imports. The call sites
are in the sites section of [`../closure-tool`](../closure-tool/README.md).
`xax_imports.xax` is an XAX build request store for `x86_64-linux-elf-dynexec-v1`. It reads the finished image, not
the snapshot it was built from. `imports.batch` makes it from `../evolution/request-tool/xax_request.xax`
(`xaxc edit <request store> imports.batch xax_imports.xax`).

```sh
xaxc resolve xax_imports.xax snapshot && xaxc build snapshot imports provenance
./imports < image          # the image must be a file: the tool maps its standard input
```

## Output

One line per item, fields separated by tabs, in the order of the image.

| Line | Read from | Meaning |
|---|---|---|
| `lib <name>` | ELF `DT_NEEDED` | a shared library the loader must bring |
| `sym <name>` | ELF dynamic symbols that are undefined | a symbol another object must define |
| `method <class> <name>`, `field <class> <name>` | DEX member tables | a member of a class that this DEX does not define |
| `method`, `imethod`, `field` `<class> <name> <descriptor>` | class file constant pool | a member of another class |
| `wasm <module> <name>` | WebAssembly import section | a host import |
| `entry <name>` | ZIP directory (APK, JAR) | the code file that the following lines belong to |

A browser page is read through the one module it holds in base64. A static ELF file gives no lines.

## Every image kind

| Image XAX writes | Where its imports are | Listed by |
|---|---|---|
| Linux x86-64 and AArch64 executable, static | none: system calls are instructions | this tool (no lines) |
| Board image `aarch64-qemu-virt-v1`, a static ELF file | none: the build refuses a foreign call or declaration ([ADR-552](../../../XAX_DECISIONS.md#adr-552--the-native-compiler-builds-board-images-and-keeps-device-addresses-out-of-the-images-memory-rows-18-and-25-of-issue-358-issue-462-release-0062-2026-12-27)) | this tool (no lines) |
| Linux x86-64 and AArch64 executable, dynamic | `DT_NEEDED`, dynamic symbols | this tool; x86-64 also per call site by `build-report` |
| Android AArch64 shared object, plain and packed | the same | this tool |
| APK (unsigned, signed) | each DEX and each native library | this tool |
| JAR (executable, library) and its classes | class constant pools | this tool |
| WebAssembly module (core, WASI) and browser page | import section | this tool |
| Windows PE executable and DLL | import table | `build-report`, per call site ([ADR-463](../../../XAX_DECISIONS.md#adr-463--the-size-report-lists-every-import-site-with-its-foreign-contract-issue-355-release-0055-2026-12-11)) |
| SPIR-V, raw x86-64, AArch64 and RISC-V code | no import table | the build refuses a foreign call; this tool refuses the file |

XAX writes no x86-64 shared object. The accelerator profiles without a native lowering write no image, and `xaxc build`
declines the x86-64 views profiles, which the bootstrap reference alone compiles.

## Limits

- The list says what an image imports, not which XAX function calls it or under which contract. The
  [closure tool](../closure-tool/README.md) gives that from the snapshot, and `build-report` from an x86-64 ELF or PE
  build.
- A DEX and a class file are read alone: a member that another DEX or class of the same archive defines is listed.
  References to a type alone (a superclass, an interface, `instanceof`) are not listed. DEX lines carry no prototype.
- Input of 4 bytes to 64 MiB, output up to 8 MiB. ZIP entries must be stored, with no comment and no nested archive; a
  page holds one module. ELF files are 64-bit little-endian.
- A file that the tool cannot read ends it with a trap and no output. The tool is not a validator: a damaged file that
  is still readable gives the list of what it now holds. Time can grow with the square of the size of a hostile file.
- Linux x86-64 only.

## Evidence

EXECUTED 2026-12-31, Linux x86-64 (WSL 2), `compiler/tests/test_xax_image_imports.py`: 8 tests pass with the compiler
of the 0062 driver and with the pinned Linux seed. Every list equals a written list and the reading of llvm-readelf 18,
javap 21, Node 22 or a test-only DEX reader; the PE sites of `build-report` equal the import table that objdump reads.
Damaged copies of the images (truncated, and with bytes overwritten; 200 per image) give a list or a trap, never
another signal; a run with 2000 per image over the unsigned images did too. No image of this evidence was run on a
device.
