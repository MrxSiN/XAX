# Differential validation of compiled functions (ADR-510, issue #461)

`validate.sh` checks, function by function, that the machine code `xaxc build` makes for a function gives the same
results as the native oracle (`../oracle`, independent of the compiler) on 512 input tuples. It is differential
validation on inputs, not a proof: an input outside the 512 is not checked.

```text
sh validate.sh <store> <entry> [<function>...]
```

`<store>` is a verified store, `<entry>` the handle of a function the harness may replace (its process entry), and the
`<function>`s the handles to check (default: every other one). Handles come from `xaxc edit <store> <empty file> <out>`.
`XAX_VALIDATE_TARGET=aarch64-linux` checks the AArch64 code under `qemu-aarch64`: emulation, not device evidence.
Exit 0 means no difference, 1 a difference, 3 a usage or tool failure.

## The subset

A function is checked when all of this holds; any other one is listed as `skipped` with the reason.

- 1 to 4 parameters and exactly one result, each `bits<8>`, `bits<16>`, `bits<32>` or `bits<64>`.
- Neither it nor a function it calls names a foreign function, a raw address or a heap view (`skipped foreign`).
- The oracle runs it: its operations are in `../oracle/README.md`'s slices (`skipped oracle`). Inside the function the
  types may be wider than the signature rule: other widths, floats, stack memory, aggregates, sums, calls and recursion
  as far as the oracle covers them.
- The target builds it (`skipped build`, with the compiler's rule; for example a rotate of 8 or 16 bits).

Outside the subset: effects, heap views, foreign calls, callbacks and every other target. The production compiler's
own functions take heap views, so this does not validate the compiler itself.

## What one check is

1. The harness, `harness.batch.in` with the target's declarations, is applied to `<store>` as an ordinary native batch.
   It replaces `<entry>` with a program that reads a case number from standard input (the number of bytes), makes the
   input tuple, writes it, calls the function and writes the result. The store is verified, and it holds the checked
   function under the same CID.
2. Cases 0 to 255 combine 16 edge values (0, 1, 2, 3 and the signed and unsigned limits of 8, 16, 32 and 64 bits);
   cases 256 to 511 are pseudo-random words made in the harness from the case number. A narrower parameter takes the low
   bytes of the word.
3. The oracle evaluates the same function of `<store>` on the same words. A case agrees when both give the same value,
   or both trap (trap payloads are not compared; the harness sees only the signal). A case on which the oracle exits 3
   (fuel or memory) is counted `unchecked`.

The function is compiled inside the harness, where the compiler may inline it. So the check is of the compiler's
lowering of the function, not of the bytes of a particular image.

## Transcript

Deterministic: the compiler's, oracle's, harness's and store's SHA-256, then per function
`function <CID> agree <n> trap-agree <n> unchecked <n> mismatch <n> results <SHA-256 of the case lines>` (up to five
`mismatch` lines after it) or `skipped <CID> <reason>`, then `checked <n> skipped <n>`. The case lines hold the inputs
and the result or `trap`, so the hashes of two targets that agree are equal.

## Corpus and release record

`corpus.xax` holds 188 functions in the subset and a `main` that calls them (made once from the reference's graph
builder: 40 leaf and 16 calling programs of the register-lowering corpus, every integer operation and comparison at
8, 16, 32 and 64 bits, and checked stack accesses). Its entry is `F153`.

`seeded-wrong.batch` on `corpus.xax` turns the 32-bit addition (`F57`) into a subtraction. Validating the result
(its `F43`, entry `F148`) against the original function must exit 1:

```sh
x=../seed/xaxc-linux-x86_64; t=$(mktemp -d)
$x edit corpus.xax seeded-wrong.batch $t/wrong.xax
XAX_VALIDATE_REFERENCE_STORE=corpus.xax \
XAX_VALIDATE_REFERENCE_CID=4f31c6ac1fe3c280a4886ba745272ff15cfcb500f021c0dcddfe335066da2c7e \
    sh validate.sh $t/wrong.xax F148 F43
```

A release records the two transcripts, x86-64 then AArch64, in `../evidence/records/<n>.validate`:

```sh
{ sh validate.sh corpus.xax F153; XAX_VALIDATE_TARGET=aarch64-linux sh validate.sh corpus.xax F153; } \
    > ../evidence/records/<n>.validate
```

It is a record beside the V2 record, like `<n>.fuzz` and `<n>.resources`: it changes no B level, and `rotate.sh` does
not read it.

## Evidence

EXECUTED 2026-12-23 on Linux x86-64 with the 0059 Linux seed (SHA-256 `e7469401...`):

- A program whose entry calls one function with checked stack accesses: 34 cases agree and 478 trap in both, no
  difference, on x86-64 and on AArch64 under `qemu-aarch64` (emulated).
- The seeded subtraction above (run on the 32-bit corpus addition): differences reported, exit 1.

NOT RUN: Windows, AArch64 hardware.
