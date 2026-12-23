# Guard-free multiply: BFX `05` (issue #296)

BBC's [design](https://github.com/MrxSiN/BBC/blob/main/docs/27_GUARD_FREE_MULTIPLY.md) defines the opcode and
the `fold.bf` change. This page says what XAX's side does. The batches are in
[transactions/gmul/](transactions/gmul/README.md); the decision is ADR-446.

## The opcode

| Bytes | Meaning |
|---|---|
| `05 d k` | GMUL: if cell `p` is not 0, bounds check `p+d` (status 1), then cell `p+d` += cell `p` × `k`. If cell `p` is 0, nothing is checked and nothing changes |

- The decoder accepts `05` in profile `00`; in profile `01` it is status 5, as MUL (`02`) is. Its length is 3.
- The format id stays `03`. A record with `05` fails with status 5 on a decoder that predates it.

## What changed

| Function | Change |
|---|---|
| Decoder (`@dec05`) | `05` is valid in profile `00`, status 5 in profile `01`; instruction length 3 |
| Standard and callback importers (`@gstd`, `@gio`) | Pre-pass: length 3, `d` and `k` count towards the constant pool's maximum, two blocks per GMUL. Emission loop: length 3. Dispatch: `05` goes to a new handler |

The GMUL handler writes two decision blocks, as MUL's does, with no branch on the counter:

```text
block b:   a    = p ± |d|
           out  = a >u E−1
           a'   = a × (1 − out)          the access address: a, or cell 0 when a is off the tape
           c    = load cell p
           fail = out ∧ (c ≠ 0)
           cbr fail → the status-1 block, else b+1 (a', c)
block b+1: t = load cell a'; store cell a' = t ± c × |k|; br to the next instruction
```

When the counter is 0 the handler adds 0 to cell `a'`, which is on the tape. Either importer has its own
parameter layout (nine block parameters in the standard importer, five in the callback importer); the handler
follows MUL's in each.

## BBC's `fold.bf` stays on the guarded form

BBC's design keeps the change only if run time improves. It does not yet: with the new `fold.bf` in `compile_bfx`
(imported by `bbc bind windows-x86_64 -O0`, given the frontend's view type and tape bound, behind a wrapper that
packs the two lengths), every program gives the same output, but `-O1` runs slower on Windows 11 (best of 9,
interleaved):

| Program | Guarded (`[ 02 … 00 ]`) | GMUL (`05 … 00`) |
|---|---:|---:|
| mandelbrot | 874 ms | 1,031 ms |
| factor | 111 ms | 121 ms |

Each GMUL loads cell `p`, masks its address and tests the counter, and a loop whose counter is 0 now does that
work instead of skipping it. The branch the guard cost is smaller than that with XAX's x86-64 code. The importer
keeps `05`, so BBC can switch `fold.bf` when the native code for the handler is cheaper (a select instead of the
mask, one load of cell `p` per group).

## Limits

- No BBC program emits `05` yet; the handler is tested through a `fold.bf` that does (see the evidence).
- Profile `01` (int32) does not fold multiply loops, so it never sees `05`.
- Android ARM64 builds use the same importer; no phone run is recorded here (see the evidence).
