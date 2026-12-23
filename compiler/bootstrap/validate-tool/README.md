# Differential validation of compiled functions (ADR-510, issue #461)

`validate.sh` checks, function by function, that the machine code `xaxc build` makes for a function gives the same
results as the native oracle (`../oracle`, independent of the compiler) on 512 input tuples. It is differential
validation on inputs, not a proof: an input outside the 512 is not checked.

The subset check, the harness batch and the tally are a native XAX program, `xax_validate.xax`
([below](#the-validator-program)). `validate.sh` remains shell, as `../evolution/evolve.sh` does, because starting the
other programs (the compiler, the oracle, the harness under `timeout` and qemu) has not been written in XAX; XAX can
start processes, so this is unfinished work and not a limit of the language.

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
  types may be wider than the signature rule: other widths, floats, stack memory, aggregates, sums and direct calls
  as far as the oracle covers them.
- The target builds it (`skipped build`, with the compiler's rule; for example a rotate of 8 or 16 bits).

Outside the subset: effects, heap views, foreign calls, callbacks and every other target. The production compiler's
own functions take heap views, so this does not validate the compiler itself.

Recursion is not covered: a member of a recursion group has no workspace view, and the script stops with exit 3 at such
a function or at one that calls it. It does not list it as `skipped`.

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

## The validator program

```text
xaxc resolve xax_validate.xax tool.snapshot
xaxc build tool.snapshot xax_validate tool.provenance
xax_validate select <list> <entry> <out> [<function>...]
xax_validate check <views> <function> <out>
xax_validate batch <views> <function> <entry> <declarations> <template> <out>
xax_validate tally <CID> <cases> <summary> <results> <mismatches>
```

| Command | Reads | Writes |
|---|---|---|
| `select` | the workspace listing (`xaxc edit <store> <empty file> <list>`) | the root line, then `F<n> <CID>` for each function to check (default: all but `<entry>`) |
| `check` | one or more workspace views, one after the other | `need F<n>` for each referred function whose view is missing, else `skip signature`, `skip foreign` or `run <parameters>` |
| `batch` | the same views, `<target>.batch.in` and `harness.batch.in` | the harness batch |
| `tally` | one function's cases file | the transcript line without its hash, the case lines that are hashed, and the first five `mismatch` lines |

The cases file is `cases <n> <parameters>`, then one line per case, then `end`. A case line is its number, the harness's
exit status, the words it wrote (at most five) and, when it wrote the four input words, `; <oracle exit> <oracle text>`.
A case that the oracle declines (exit 2) is the last one.

Exit status: 0 done (`tally`: no difference); 1 a difference (`tally`); 2 the oracle declined the function (`tally`;
`<summary>` says `oracle <text>`); 3 malformed input, the wrong number of arguments or a file error. An input rejected
with status 3 gives no output, so a truncated, empty or zero-case cases file never counts as agreement.

`validate.batch` is a native batch (docs/09_AI_PROTOCOL.md §16) on `../evolution/request-tool/xax_request.xax`, whose
types and host declarations it uses; it replaces that store's `main`. A scratch script assigned the `P` and `N` numbers
and is not kept. Change the tool by a further batch on `xax_validate.xax`, then `xaxc verify`. The store is for Linux
x86-64 only; there is no Windows form.

```text
xaxc edit ../evolution/request-tool/xax_request.xax validate.batch xax_validate.xax
```

## Corpus and release record

`corpus.xax` holds 188 functions in the subset and a `main` that calls them (made once from the reference's graph
builder: 40 leaf and 16 calling programs of the register-lowering corpus; integer arithmetic, bit operations and every
comparison at 8, 16, 32 and 64 bits; rotates at 32 and 64 bits; and checked stack accesses). Its entry is `F153`.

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

That run used the earlier `validate.sh`, which held the checking logic in shell. The entries below check
`xax_validate.xax` on the same host and seed, 2026-12-23.

- EXECUTED: `validate.batch` gives the committed `xax_validate.xax` byte for byte, and `xaxc verify` accepts it.
- EXECUTED: the whole corpus on x86-64 and on AArch64 under `qemu-aarch64` (emulated), four parts per target: 188
  functions and 96,256 cases per target, of which 92,294 agree and 3,962 trap in both; 0 mismatch, unchecked or
  skipped. Each function's case-line hash is the same on both targets.
- EXECUTED: the same transcript, byte for byte, as the earlier script (commit `2cac2814`) for 36 corpus functions on
  x86-64 and 12 on AArch64 (emulated), for the seeded subtraction (exit 1 from both), and for a changed corpus with
  functions skipped as `signature`, `foreign`, `build` and `oracle`.
- EXECUTED: the subset verdict, and for a function in the subset the harness batch, equal what the earlier script's
  shell functions and `sed` command give, for every function of `corpus.xax` (188), `../oracle/xax_oracle.xax` (93),
  `../closure-tool/xax_closure.xax` (47) and `xax_validate.xax` (39).
- EXECUTED: 184 checks of the program's commands, with no failure. Status 3 and no output for: every byte prefix of a
  cases file; an empty, random or zero-filled file; zero cases; a missing, repeated, extra or malformed line; an absent
  handle. Every byte prefix of one view is rejected. A width of 1, 12 or 128 bits, a result that is not `bits`, 0 or 5
  parameters and 0 or 2 results give `skip signature`.

One difference from the earlier script: a harness that writes more than five words now stops the run, where the script
ignored the rest.

NOT RUN: Windows, AArch64 hardware.
