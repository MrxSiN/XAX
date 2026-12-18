# The runtime verdict as an XAX program (ADR-207, ADR-430)

`xax_verdict` recomputes a runtime evidence file's R6 verdict (R4 before ADR-482) from its raw `wall_seconds_samples`, twice: under
ADR-207 alone, as the retired `xax_replacement.recompute_runtime_verdict` did, and under ADR-430 (the null arm, the
derived role, and the leadership or parity verdict). It is the native rewrite ADR-430's Consequences call for. Given
the replacement matrix instead, it is the repository's matrix validator: the native port of the retired
`xax_replacement.validate` (OI-70 WP2), deciding R6 by ADR-430 since `adr430.batch` (OI-70 N6, after the cited
evidence was re-measured with a null arm, XAX_BENCHMARKS.md §15.46).

```text
xax_verdict <evidence.json> <out>
xax_verdict <matrix.json> <out>      a JSON object with a "platforms" key; run from the repository root
```

For evidence, `<out>` gets two lines:

```text
adr207 pass <XAX arm> leads <fastest non-XAX arm>      or   adr207 fail <reason>
adr430 role <derived> declared <declared> pass ...     or   adr430 [role ... declared ...] fail <reason>
```

Exit status: 0 when `<out>` was written (whatever the verdicts); 2 unless there are exactly two arguments; 3 when a
file cannot be read or written, an argument is 4 KiB or longer, or the evidence is 8 MiB or larger.

For a matrix, `<out>` gets `validate`'s error lines in its order, with the same text, and is empty when the matrix
is valid. One line differs: `<id>.competitive: verdict … but recomputation from raw samples gives …` ends there,
without the reasons Python appends in parentheses. CI runs it on Linux and Windows (`gate` jobs) and fails on any
line.

## What it decides

- **Common checks** (both lines): `results` is an object, `host` is an object, and every arm whose value is an
  object has a `wall_seconds_samples` list of at least 5 numbers.
- **ADR-207**: an arm is XAX when its name starts with `xax`; every other arm, `null` included, is a baseline. There
  must be an XAX arm and two baselines, and the baselines meet the 15.0/15.0a policy (`javac` needs `kotlinc`;
  otherwise a C-family arm, by lowercase prefix `gcc`, `clang`, `msvc`, `c-`, `cpp` or `c++`, and one outside it).
  The XAX arm with the smallest median must be at most 0.9999x the fastest baseline's median and significantly
  faster (one-sided Mann–Whitney, p < 0.05). Ties in medians go to the bytewise smaller name.
- **ADR-430**: the arm named `null` is the null arm and is not a baseline; the file must declare `role`. With `c` the
  fastest baseline, the derived role is leadership when median(c) − median(null) ≥ median(c) / 2 and the null arm is
  significantly faster than `c`; otherwise parity. A declared role the samples contradict fails. Leadership passes
  when one of the k XAX arms (k ≤ 4) is at most 0.9999x `c` and significantly faster at p < 0.05 / k (Holm's first
  step). Parity needs exactly one XAX arm and passes when no baseline is significantly faster than it.

The test is `faster_p_value`'s (normal approximation, tie correction, continuity correction toward the null)
decided in integers: with D = 2U − nm − 1, N = n + m and K = (N + 1)N(N − 1) − Σ(t³ − t), p < α exactly when
D > 0 and 3D²N(N − 1)·2^30 > Z·nm·K in 128-bit arithmetic, Z = round(z_α² · 2^30) for z_α the one-sided normal
critical value. Medians are kept doubled, so they are exact.

## The matrix check

Every rule of the retired `xax_replacement.py` v3: row shape (unique `id`, non-blank `name` and `summary`, known fields, a field
`UNIMPLEMENTED`, `NOT_APPLICABLE` with a justification, or `[LABEL, path...]`), every cited path exists, label strength
by path text (supporting suffixes and prefixes; `MEASURED` needs a `.json` or `.csv`; `MEASURED` performance needs a
list of 5+ numbers under a key containing `samples`, as `_sample_lists` finds them), the emulator-only rule, the
`competitive` entry recomputed per cited file (the ADR-430 line above, then each XAX arm's `time_ratio_vs_fastest` and
`time_ratio_vs_fastest_competitor` against the medians, the null arm left out of both), true only when every cited
file passes and one passes as leadership (ADR-430 (4)), and the claimed level against `REQUIREMENTS`. The published
ratio P is checked exactly: |P·m_f − 10^q·m_a|·2·10^12 ≤ (10^12 + 2·10^q)·m_f in 128-bit products, with m_a and m_f the
doubled medians and q = max(decimals of P, 3).

## Limits

- Samples are read as decimal fixed point in units of 10^-12 s, truncated, from at most 18 significant digits; two
  samples that differ only beyond that compare equal. A negative sample, `true`, `false`, `null`, a string or a
  nested value in a sample list makes that arm fail the common check.
- At most 32 arms of names under 80 bytes, 8,192 samples per arm, and an evidence file under 8 MiB. JSON string
  escapes are skipped, not decoded, so a key or arm name is compared as its raw bytes.
- Evidence mode does not check published ratios (`time_ratio_vs_fastest`, `time_ratio_vs_fastest_competitor`)
  against the samples; matrix mode does, for every cited file.
- A row's R6 is not scoped to devices (ADR-430 (6)): every cited file must pass, so a row cites the files of the
  devices it claims.
- The boundary p = α is decided against Z rounded to 2^-30, so a z within about 10^-9 (relative) of z_α can differ
  from the floating-point result.
- Matrix mode reads JSON leniently: brackets, strings and literals are checked, commas and colons are not, and string
  escapes are not decoded (keys, ids and paths compare as raw bytes; a blank `name` is spaces, tabs, CR and LF only).
  Python rejects such malformed files; a well-formed file is read the same.
- A published ratio with a sign, an exponent, more than 9 integer digits, or more than 9 decimal places once trailing
  zeros are dropped counts as a mismatch; Python would compare it. Python's 10^-12 slack is exact here, so a ratio
  within about 10^-15 of the boundary can be decided differently.
- A path exists when it opens for reading, so on Windows a cited directory is missing; Python counts it.
- At most a 4 MiB matrix, 4,096 distinct cited paths under 4 KiB, 16 MiB of cited files read (every `.json` and every
  `competitive` path), and the verdict's own limits per evidence file.

## How it was made

`verdict.batch` is a native batch (docs/09_AI_PROTOCOL.md §16) on `../evolution/ledger-tool/seed.xax`; its result is
`xax_verdict.xax`, which `xaxc verify` accepts. Its first 145 lines are `../status-tool/status.batch`'s (the driver's
declarations and view types, its five host functions, `@put` and `@putw`); the rest defines the tool and replaces the
seed's main. `xax_verdict_windows.xax` is `sh ../windows/generator/generate.sh xax_verdict.xax xax_verdict_windows.xax`.
Change the tool by a further batch on `xax_verdict.xax`, then `xaxc verify`.

`matrix.batch` is a further native batch on that store (root `e68cc266…`): it defines the matrix check (`@dispatch`
and its callees) and inserts one call in main, after the output path is copied and before it is opened. `@dispatch`
keeps the 4 KiB argument view's contents, so the evidence route is unchanged. It was written with a scratch SSA
emitter and numbered once; the batch text is the source. Memory it uses, in the 256 MiB view: 1–64 MiB (the verdict
keeps 64–107 MiB, and its output text at offset 0).

`adr430.batch` is a further native batch on that store (root `5ad4b115…`), written with the same scratch emitter
and by editing two functions' views: `@isnull` (an arm named `null`), `@l430` (reads the output's `adr430` line: 2 a
leadership pass, 1 a parity pass, 0 otherwise), `@ratios` and `@vrun` (that line decides, and the null arm is
neither the fastest arm nor the fastest competitor), and `@rec430`, which replaces the `competitive` recomputation
(F67). Evidence mode is unchanged.

`rlevels.batch` is a further native batch on that store (ADR-482): it redefines `@derived` so the stages after R3 run
in the order autonomous maintenance (R4), 100% XAX application (R5), performance leadership (R6). Checked on
2026-12-17 with the release 0055 Windows seed, EXECUTED: `xaxc verify` accepts the store, the committed matrix gives
no line, and every vector gives its `.out`.

`vectors/` holds conformance vectors (`XAX_CONFORMANCE.md` items 6 and 39): evidence files and one-row matrices, each
with the output it must give; CI compares them on Linux and Windows. They replace `tests/test_replacement_matrix.py`'s
margin, noise, overclaim, bare-label, missing-evidence and R4/R5 cases.

Checked on 2026-12-16 with the release 0055 Windows seed, EXECUTED (OI-70 N6): `xaxc verify` accepts both stores;
`generate.sh` makes `xax_verdict_windows.xax` from `xax_verdict.xax`; the committed matrix gives no line; with the
three R6 rows citing their pre-N6 files, each row gives its `competitive` and level lines; every vector gives its
`.out`.

Checked on 2026-12-12 with the release 0055 seeds, EXECUTED (OI-70 "WP2: native matrix check"): on the committed matrix
and 26 mutated copies, one or more per rule, the output equals `validate`'s error list line for line (27 of 27, the
parenthesized reasons aside); the Linux build (WSL 2) writes the same bytes as the Windows build for all 27; for all
190 `compiler/benchmarks/*.json` files the new Windows build writes the same bytes as the previous one, and the
Linux build the same bytes as the Windows build.

Checked on 2026-11-27 with the release 0043 seeds, EXECUTED:

- On Windows 11, for every file of `compiler/benchmarks/` with a `results` key (28 at the time), the ADR-207 line
  passes exactly when `recompute_runtime_verdict` returns no reason. The Linux build (run in WSL 2) writes the same
  bytes as the Windows build for all 34 files that contain `"results"`.
- On 900 generated files (3 seeds of 300; 5 to 90 samples per arm, with and without ties, about 13% with a p between
  0.02 and 0.1) both lines equal a reference computed with `faster_p_value` and the ADR texts: 0 mismatches.
- `android_counter_parity_pixel1_2026-11-27.json` gives `adr430 role parity declared parity pass`.
