# Release 0060 working files

Saved from a cloud session on 2026-12-23. Never merge this branch: these are scratch generators, batches, probes and
notes, not project code. The state and next steps are in the last section of `XAX_HANDOFF.md`.

- `a333` memory tables (#333, #338); `b1/pack.batch` is generated and was never applied to a store.
- `a349` checked arithmetic (#349); `b/*.batch` are the driver batches made by `apply.py`, which was still running.
- `a352` bounded resources (#352, #460); `a298` chain walk (#298), `diag/s1.txt` holds the Wine diagnostic samples.
- `a354` closure tool and checker comparison scripts; `b` and `bin` the int32 test harness and the clean Wine wrappers.
- `notes` working notes for #349, #352/#460 and #298.

Scripts hold absolute paths of the old scratch folder; change them first. Left out because they are rebuilt from the
repository: store copies, built programs, and the rendered function views.
