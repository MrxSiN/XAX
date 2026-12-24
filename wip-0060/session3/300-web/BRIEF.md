# Issue #300: the browser runs the jsonmin workload; its comparison is declared (ADR-522)
Read S/BRIEF2.md first (S=/tmp/claude-0/s/814335570761/scratchpad); binding. Issue: S/audit/XAX.jsonl number 300. Read ADR-103, docs/11's browser section,
ADR-519 and the wasm-jsonmin notes in compiler/bootstrap/evolution/native/0060/README.md, XAX_BENCHMARKS.md 15.0d and 15.0e, tests/test_xax_web.py, the row
browser-web of XAX_REPLACEMENT_MATRIX.json. Scratch S/k-web, worktree /home/user/wt/browser-workload (branch browser-workload, on top of
wasm-workload, whose worker is adding one last commit; merge it before your last commit). Compiler: S/rev-wasm/c13/c1.

## Goal, in this order; each step can land without the next
1. A page program for wasm32-browser-v1: the jsonmin parser functions unchanged (as wasm-jsonmin.xax has them), input and output through the existing
   xax-web-v1 bindings, memory through xax-host-v1. State how a multi-MiB input reaches the page with the bindings that exist. If the bindings
   have a size limit that makes the workload meaningless, say so and propose the smallest change; a new binding or glue change is a driver change
   (native only): first report its size to me, do not start it.
2. Correctness in headless Chromium (Playwright is installed: require('playwright'), do not install another): the reference cases of
   tests/test_jsonmin.py, generated and damaged documents, a large document, nesting limits with the browser's default stack. Record where the stack overflows.
   Also say whether the browser crashes as Node 22's fast WASI call did (it should not: no WASI there).
3. Declare the benchmark in XAX_BENCHMARKS.md 15.0f before any cited run: the workload, how time is taken inside the page for every arm the same way
   (module instantiation separate from the kernel), arms xax, Emscripten -O2, Rust wasm32-unknown-unknown with wasm-bindgen, metrics (time, memory, sizes of
   module and glue), rounds and verdict rule as the Linux row. Host: the owner's Windows PC with Chrome, Firefox if available. Label NOT RUN; do not run it, and
   do not quote timings from here.
4. The two baseline sources (C and Rust files; each must be in its language because it is a comparison arm) next to jsonmin_c and jsonmin_rs, sharing their
   code instead of copying it. Build and check what this machine can: Rust if the target installs from static.rust-lang.org; Emscripten only if an
   allowed registry has it (hosts are limited; do not work around a refused host). Give the owner's exact Windows commands.
Rules: no new Python or JavaScript in the repository except what an arm must have; harness code stays in scratch. If the benchmark needs a page harness,
describe the smallest one and ask me before adding it. Docs: ADR-522, 0060 README, matrix blockers only where a fact changed.
Commit on browser-workload with the configured identity, no AI attribution, no push. Progress lines in S/k-web/progress.txt. Another worker shares the
machine: wait while free -g shows under 5 GB available. Final message: what works, checks with results, what is left and why.
