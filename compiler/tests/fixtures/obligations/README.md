# Behavioural-obligation fixtures (ADR-452)

Conformance fixtures for [ADR-452](../../../../XAX_DECISIONS.md#adr-452--behavioural-obligations-outside-program-identity-proposal-2026-12-10)
(proposed): well-typed functions that `xaxc verify` accepts, each paired with a postcondition written as a pure XAX
function, and checked over its whole input domain by the native oracle
([`compiler/bootstrap/oracle`](../../../bootstrap/oracle/README.md)). They record two facts: the verifier accepts
every wrong implementation, and an exhaustive check of the postcondition refutes every wrong one without rejecting
a correct one.

```text
sh compiler/tests/fixtures/obligations/run.sh
```

The runner applies `obligations.batch` to `compiler/bootstrap/evolution/ledger-tool/seed.xax` with the host's pinned
seed, requires `xaxc verify` to accept the result, builds the oracle, runs every harness row and compares the
transcript with `expected.txt` byte for byte (exit 0 on a match, 1 with a diff otherwise).

## Files

- `obligations.batch`: the fixtures, as one native batch (docs/09 §16). It is the only source of the store.
- `harnesses.txt`: `<tag> <harness CID>`, one line per harness, in run order.
- `expected.txt`: `<tag> <a> <exit> <results...>` for every harness and row `a` = 0..255 (6,400 lines).
- `run.sh`: starts the processes; XAX has no host function that starts one, and the oracle's fuel bound allows one
  row per run.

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

## Changing them

Change `obligations.batch` (add a subject, its predicate and a harness, and call the harness from `@all`), apply it
as the runner does, list the new harness CID in `harnesses.txt` and regenerate `expected.txt` only from a run whose
counts were derived by hand first. A transcript that differs from `expected.txt` for an unchanged batch is a bug in the
oracle, the edit engine or the verifier, never a reason to rewrite `expected.txt`.
