# Release 0060, second session's scratch files (2026-12-23, unreviewed)

Never merge this branch. Each archive holds one work folder: generators, batches, views and logs, without files over
8 MB. Scripts contain absolute paths of the old scratch folder (`/tmp/claude-0/s/258041426501/scratchpad`): rewrite
them. What each one holds and what is next: the last section of `XAX_HANDOFF.md`.

| Archive | Use |
|---|---|
| `349-checked-arithmetic.tar.xz` | `b/00..06` then `b2/00` on the driver, `b-opt/00..04` on `xax_op_typing.xax`; `apply_typing.py`, `apply_opt.py`, `par.py` (verdict comparison) |
| `352-460-resource-bounds.tar.xz` | `stack.batch` on the driver, `gen.py`, fixtures in `fx/` |
| `298-chain-walk.tar.xz` | `deep-*.batch`, then `rot-*.batch` (`-drv` driver, `-x86` x86-64 program); `gen/tests.py`, `walk.sh` |
| `validation-models.tar.xz` | Corpus logs of `validate.sh` on x86-64 and AArch64 |
| `shared/` | Worker brief, `corpus.py` (compares two compilers over all stores), `measure.sh`, `union.py` (merges shared documents), `dc.py`, pull request texts |
