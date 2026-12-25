# Behavioural-obligation fixtures (ADR-452)

Conformance fixtures for [ADR-452](../../../../XAX_DECISIONS.md#adr-452--behavioural-obligations-outside-program-identity-proposal-2026-12-10)
(accepted 2026-12-24): well-typed functions that `xaxc verify` accepts, each paired with a postcondition written as a pure XAX
function, and checked over its whole input domain by the native oracle
([`compiler/bootstrap/oracle`](../../../bootstrap/oracle/README.md)). They record two facts: the verifier accepts
every wrong implementation, and an exhaustive check of the postcondition refutes every wrong one without rejecting
a correct one. The same obligations are checked again by the oracle's check mode, one process per obligation
([ADR-523](../../../../XAX_DECISIONS.md#adr-523--the-oracle-checks-behavioural-obligations-by-enumeration-issue-356-release-0060-2026-12-24)),
with edge cases for that mode, and by the polynomial path that decides a class of obligations over more than 16 bits
([ADR-534](../../../../XAX_DECISIONS.md#adr-534--wrapping-arithmetic-contracts-are-decided-at-any-width-by-evaluating-a-grid-issue-356-release-0062-2026-12-25)).

```text
sh compiler/tests/fixtures/obligations/run.sh
```

The runner applies `obligations.batch`, `edges.batch`, `poly.batch` and the two limits batches to
`compiler/bootstrap/evolution/ledger-tool/seed.xax` with the host's pinned seed, requires `xaxc verify` to accept the
results (not `limits-unverified.batch`'s, see [the limits](#the-oracles-limits)) and builds the oracle. It runs every
harness row, every obligation and the limit subjects, and compares the three transcripts with `expected.txt`,
`check-expected.txt` and `limits-expected.txt` byte for byte (exit 0 on a match, 1 with a diff otherwise).

## Files

- `obligations.batch`: the fixtures, as one native batch (docs/09 §16). It is the only source of the store.
- `harnesses.txt`: `<tag> <harness CID>`, one line per harness, in run order.
- `expected.txt`: `<tag> <a> <exit> <results...>` for every harness and row `a` = 0..255 (6,400 lines).
- `checks.txt`: `<tag> <subject CID> <post CID> [<pre CID>]`, the harness subjects for check mode (7084 has no `pre`).
- `edges.batch`, `edges.txt`: the edge-case functions, as a second batch, and their obligations in the same form.
- `poly.batch`, `poly.txt`: obligations over more than 16 bits, in the same form.
- `check-expected.txt`: `<tag> <exit> <report>` for `checks.txt`, `edges.txt` and `poly.txt`, then one `replay` line for
  each refuting input of `poly.txt` (70 lines).
- `run.sh`: starts the processes; XAX has no host function that starts one, and the fuel bound of `run` allows one
  harness row per process.

## What a harness checks

Each harness `@chk_<impl>[_<pre>]` takes a row `a` and loops over `b` = 0..255. For a two-argument subject it
evaluates `pre(a, b)` and, where it holds, `post(a, b, impl(a, b))`; for a one-argument subject the input is
`x = 256a + b` (`bits<16>`). Either way the 256 rows cover all 65,536 inputs. It returns three `bits<64>` values: failures in the row, the first failing `b` plus one (0 for
none) and the tag. The subject without a precondition (7084) traps on the division by zero instead.

| Tag | Subject | Failing inputs | First counterexample |
|---|---|---|---|
| 7001 / 7002 | unsigned max, correct / returns `a` | 0 / 32,640 | (0, 1) |
| 7011 / 7012 | average without overflow, correct / `(a + b) / 2` wrapping | 0 / 32,640 | (1, 255) |
| 7021 / 7022 / 7023 | saturating add, correct / wrong overflow test / equivalent rewrite | 0 / 255 / 0 | (0, 0) |
| 7031 / 7032 | absolute difference, correct / `a - b` wrapping | 0 / 32,512 | (0, 1) |
| 7041 / 7042 | `3a + b`, correct / `2a + b` | 0 / 65,280 | (1, 0) |
| 7051 / 7052 | signed min, correct / unsigned compare | 0 / 32,768 | (0, 128) |
| 7061 / 7062 | `a² + b` inlined, correct / `b² + b` | 0 / 63,488 | (0, 1) |
| 7071 / 7072 | `(a ^ b) & 15`, correct / `a & 15` | 0 / 61,440 | (0, 1) |
| 7081 / 7082 / 7083 | `a urem b` with `pre: b ≠ 0`, correct / wrong / equivalent rewrite | 0 / 16,256 / 0 | (2, 1) |
| 7084 | `a urem b` without the precondition | every row exits 1, `trap 02` | b = 0 |
| 7091 / 7092 | integer square root, correct / `<` for `≤` in the loop test | 0 / 255 | x = 1 |
| 7101 / 7102 | popcount, correct / stops one step early | 0 / 1 | x = 1 |

## Check mode

`check` gives one line per obligation. The 25 harness subjects give the table's verdicts and first counterexamples;
7081 and 7083 report 65,280 of 65,536 inputs inside `pre`. The edge cases:

| Tags | What they show |
|---|---|
| `trap_pre`, `trap_post`, `trap_subject` | a trap in each of the three calls refutes and names the call |
| `fuel` | a subject that loops at input 3 is `unknown`, not a pass |
| `vacuous`, `half` | `pre` false everywhere is reported as such; `pre` true on half counts 128 of 256 |
| `bits1`, `no_params`, `two_results`, `two_refuted` | the smallest domains; more than one result |
| `domain_17`, `domain_32` | 17 and 32 bits, proved by the polynomial path on 2 points |
| `post_arity`, `post_not_bit`, `post_param_type`, `pre_param_type`, `subject_is_type`, `post_missing` | signatures that do not fit |
| `decline_subject` | `pointer.address` is outside the oracle: `unknown` |
| `stack_reset`, `aggregate_reset` | stack memory and aggregates over every input of one process |
| `entry_block` | a subject whose entry block is not the first |

## More than 16 bits

The `poly.txt` lines, derived by hand. `proven-validator` counts grid points, not inputs.

| Tags | What they show |
|---|---|
| `commute`, `binomial`, `two_results` | proofs over `bits<64>` pairs on 4 and 9 points |
| `same_function` | 2^63 x^2 and 2^63 x have other coefficients and are proved equal: functions are compared |
| `binomial_wrong`, `two_wrong` | refuted |
| `last_point` | the two sides agree at 0, 1 and 2 and differ at 3, the last grid point |
| `grid_max`, `degree_max`, `degree_over` | 65,536 points by parameters and by degree; degree 65,536 is one point too many |
| `all_values`, `all_values_wrong` | a `bits<8>` parameter of degree 300 takes all 256 values |
| `op_outside`, `trapping_op`, `not_equality`, `constant_verdict`, `eq_not_returned`, `two_equalities`, `with_pre` | outside the class: `unknown domain` |

Each `replay` line runs a refuting input again with `run`: the subject's results, and `post` giving 0 for them.

## The oracle's limits

`limits.batch` (verified) and `limits-unverified.batch` hold subjects at and past each
[limit of the oracle](../../../bootstrap/oracle/README.md#limits); `limits.txt` and `limits-unverified.txt` list their
checks, `limits-run.txt` four direct runs, and `limits-expected.txt` the lines. `xaxc verify` of the 0059 seed declines a
call of 62 or more values and a `stack.alloc` of an extent near 2^64, so those subjects are not verified; the oracle
reads a store without verifying it. `burn` needs about 30 seconds: it spends the budget of one check.

## Changing them

Change `obligations.batch` (add a subject, its predicate and a harness, and call the harness from `@all`), apply it
as the runner does, list the new harness CID in `harnesses.txt` and regenerate `expected.txt` only from a run whose
counts were derived by hand first. For check mode, add the obligation to `checks.txt` or `edges.txt` and derive its
line by hand before comparing. A transcript that differs from `expected.txt` for an unchanged batch is a bug in the
oracle, the edit engine or the verifier, never a reason to rewrite `expected.txt`.
