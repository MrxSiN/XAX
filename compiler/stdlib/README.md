# Standard library stores

Each `.xax` store here is a library family or a program that exercises one. Families and their instances are
[ADR-464](../../XAX_DECISIONS.md#adr-464--library-instances-are-native-workspace-transactions-on-template-stores-issue-336-release-0055-2026-12-11) (spec section 21.10). This file records the stores made by a committed batch.

## `xax.crypto.ct`

Constant-time primitives over bytes ([ADR-505](../../XAX_DECISIONS.md#adr-505--secrets-a-constant-time-library-now-the-secret-qualifier-and-its-rules-are-designed-not-implemented-issue-351-release-0060-2026-12-23)). Guarantee: platform library, by construction,
for the builds checked below. It is not a verifier property: nothing stops a caller from branching on a secret.

| Export | Parameters | Result |
|---|---|---|
| `equal` | `n`, view `a`, view `b` | 1 when the first `n` bytes are equal, else 0; then both triples |
| `select` | `c`, `x`, `y` | `x` when bit 0 of `c` is 1, else `y` |
| `cmov` | `c`, `n`, destination view, source view | copies `n` bytes when bit 0 of `c` is 1; both triples |
| `cswap` | `c`, `n`, view `a`, view `b` | swaps `n` bytes when bit 0 of `c` is 1; both triples |

`n` is public and at most the view extent (64); a larger `n` traps. `c` and the view contents may be secret. Another
extent is one batch that replaces the view type (ADR-464).

### Stores and batches

| Store | Made by | Parent root | Expected result |
|---|---|---|---|
| `xax.crypto.ct.harness.xax` | `xax.crypto.ct.batch` on `../bootstrap/evolution/request-tool/xax_request.xax` | `b3e6c029…` | root `a7565eda…`; verify accepts |
| `xax.crypto.ct.xax` | the harness's four functions, packaged by `xax_build.package` (the ADR-465 step) | harness `a7565eda…` | root `c43dfb41…`; verify accepts |
| (not committed) | `xax.crypto.ct.aarch64.batch` on the harness | `a7565eda…` | root `831c374b…`; the AArch64 harness |
| (not committed) | `xax.crypto.ct.mutant.batch` on the harness | `a7565eda…` | root `74c279e7…`; `equal` returns at the first difference |

The harness reads 131 bytes from standard input (`n`, `c` for select and cmov, `c2` for cswap, `a[64]`, `b[64]`) and
writes 194 bytes: `equal(n, a, b)`, `select(c, a[0], b[0])`, `a` after `cmov(c, n, a, b)`, then `a` and `b` after
`cswap(c2, n, a, b)`. `tests/test_xax_crypto_ct.py` compares the output with that model and runs the trace checks.

### Build and check

Run from `compiler` with `S=bootstrap/seed/xaxc-linux-x86_64`; `in` is one 131-byte input.

```sh
$S resolve stdlib/xax.crypto.ct.harness.xax ct.snap && $S build ct.snap ct.bin ct.prov && chmod +x ct.bin
valgrind --tool=lackey --trace-mem=yes --log-file=trace ./ct.bin < in > /dev/null
grep -E '^(I| [LSM])' trace | sha256sum
llvm-objdump -d --no-show-raw-insn ct.bin | grep -B1 -wE 'j(a|ae|b|be|e|ne)' | grep -wE 'cmpq|testq'
llvm-objdump -d --no-show-raw-insn ct.bin | grep -oE '\(%[a-z0-9]+(,%[a-z0-9]+)?\)' | sort | uniq -c
```

- Trace: for one `n`, the hash of all instruction and data addresses is the same for every `c`, `c2`, `a` and `b`.
- Listing: every conditional branch follows a compare of a loop counter with `n` or with the view extent, or a check of
  an `mmap` result. Every memory operand is a base pointer with a loop counter, or a stack slot.
- Mutant: the listing gains `cmpq %rax, %r10` (two loaded bytes) before a `jne`, and the trace hashes differ.

For AArch64, apply `xax.crypto.ct.aarch64.batch` to the harness with `$S edit`, then resolve and build the result:

```sh
qemu-aarch64 -one-insn-per-tb -d exec,nochain -D trace ./ct.bin < in > /dev/null
sed -n 's|^Trace .*\[[0-9a-f]*/\([0-9a-f]*\)/.*|\1|p' trace | sha256sum
llvm-objdump -d --no-show-raw-insn ct.bin | grep -B1 -wE 'b\.[a-z]+|cbn?z|tbn?z'
llvm-objdump -d --no-show-raw-insn ct.bin | grep -oE '\[[^]]*\]' | sort | uniq -c
```

The qemu trace holds instruction addresses only. Data addresses on AArch64 are checked from the listing, not traced.

### Limits

- The checked builds are those of the pinned Linux seed for `x86_64` and `aarch64` Linux. Another backend, another
  compiler version or an inlining change needs the checks again. Windows and Android: NOT RUN.
- The processor's data-independent timing modes (Intel DOITM, Arm DIT) are not set. Real hardware timing is NOT RUN.
- The harness itself is a test program. It does not erase its buffers (`xax.platform.random` has `zeroize`).
