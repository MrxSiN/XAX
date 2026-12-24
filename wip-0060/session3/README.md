# Release 0060, third session's scratch files (2026-12-24)

Never merge this branch. Scripts contain absolute paths of the old machine (`/tmp/claude-0/s/814335570761/scratchpad`,
`/home/user/...`): rewrite them. State and next steps: the last section of `XAX_HANDOFF.md`.

| Folder | Use |
|---|---|
| `tools/` | `c12.sh` (self-build twice, fixed point), `corpus.py` (compares two compilers over all stores), `adr_add.py`, `union.py` (merge conflicts in `XAX_DECISIONS.md`), `apply.sh`, `pr.sh` |
| `299-wasm/` | The six driver batches `01` to `06`, in order, on the driver of `release/0060` at `033d22d8` (SHA-256 `5e1fef1e...`); their generators; `ab.py` and `scan.py`, the start of a seventh batch that rejects a foreign declaration with several machine results |
| `299-review/` | The review's independent jsonmin inputs (`jt.py`, `run.js`), its corpus log and its build log |
| `300-web/` | The page program: `gen.py` writes `web-jsonmin.batch`, which turns `wasm-jsonmin.xax` into `cand.xax`; `page.html` is its build; `cases.py`, `run.js`, `depth.js` drive it in Chromium. Unreviewed |
