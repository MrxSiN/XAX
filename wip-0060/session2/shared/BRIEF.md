# Shared brief: XAX release 0060 workers

Read first in your worktree: AGENTS.md, compiler/AGENTS.md, docs/09_AI_PROTOCOL.md section 16 (native batches), the last
two `## ` sections of XAX_HANDOFF.md. They are binding.

Paths
- S=/tmp/claude-0/s/258041426501/scratchpad. Old notes and generators (UNREVIEWED, verify before trusting):
  $S/wip/wip-0060 (README.md; notes/*.md; a333 a349 a352 a354 a298). Absolute paths in them were already rewritten.
- Your scratch: $S/w-<your topic>/ (create it). Never write scratch files into the repository.
- Seed: compiler/bootstrap/seed/xaxc-linux-x86_64. Driver: compiler/bootstrap/xax_compiler_driver_general.xax
  (root 66d94761..., same as the old notes, so their F<n> handles hold). Work on COPIES of stores.
- Driver function views: `xaxc edit <store> <file containing "F<n>"> <out>`; an empty file lists functions. ~25 s each.
- Wine: put $S/wip/wip-0060/bin first on PATH. qemu-aarch64 is installed. Wine/qemu is not Windows/device evidence.
- Tests: `cd compiler && XAX_REQUIRE_NATIVE=1 python -m pytest -q -p no:cacheprovider <files>`.

Learned today
- `xaxc verify` exit 2 (decline, no record) on a driver batch: a new helper took the heap pointer and the memory token
  without its heap view. Helpers need the usual signature (T0 ptr,T1 view,T2 mem,T3 ptr,T4 view,T2 mem) and return the
  views and tokens; or expand the code in place.
- Driver edit 30 s / 2.5 GB, verify 25 s / 1.7 GB, resolve 25 s / 1.8 GB, build 110 s / 3 GB.
- Batches: one F<n> line after R; all `replace` lines last; at most 4 machine parameters, 4 machine call inputs, 1
  machine return; never replace a function and its ancestor in one batch; a definition whose every caller is also
  redefined is only named by @name, not replaced; an x86-64 code generation change needs the same batch on
  xax_x86_64_general.xax; a typing change also xax_op_typing.xax.

Machine: 4 cores and 15 GB shared by five workers. At most ONE process above 1 GB at a time per worker. Before a job
above 2 GB check `free -g` shows at least 5 GB available; else wait. Run long jobs in the background with a log. Never
kill a process you did not start.

Rules
- New repository logic is native XAX. Scratch generators outside the repository may be Python.
- Do NOT commit a driver ledger transaction, and do not change compiler/bootstrap/xax_compiler_driver_general.xax,
  seed/ or LEDGER in the repository. Keep driver batches in your scratch folder, re-applicable after other batches
  (touched functions listed by CID, generator script kept). The lead applies them in order.
- Do not implement restricted-v1 (ADR-470, OI-71) or ADR-452.
- If you find an exploitable soundness gap (verify accepts an unsafe program), put it ONLY in your final report. Never in
  a commit, document, fixture name, branch or issue.
- Evidence labels: EXECUTED, MEASURED, NOT RUN, BLOCKED. Report what actually ran, with failures.
- Git: commit in your worktree on your branch as the configured identity (Ahmad Syafiq <mrxsin@gmail.com>). No AI
  attribution, session links, or model names, anywhere. Do not push, open pull requests or comment; the lead does.
- Do not start other agents.
- If the task is too large, finish the largest SOUND piece and say precisely what is left and why. Do not overstate.

Final report (concise): commits; design and deviations; batch files, parent roots, touched functions with CIDs; checks
with labels and results; what is left; anything confidential in its own section.

Shared cache (being written now, about 6 minutes, complete when $S/render.log shows a count): $S/views/F<n>.v holds the
view of every function of the committed driver. Do not render your own copy. Read only.

Differential corpus (50 s): `python3 $S/corpus.py <seed> <your compiler> $S/w-<topic>/corpus 2000000 2` resolves, builds and
verifies every repository store under 2 MB with both compilers and lists each difference.

Reserved ADR numbers: 496-497 #333; 498 #349; 499 #352; 500 #460; 501 #298; 502 #354; 503 contract-owned; 504 #350/#456;
505 #351; 506 #353; 507 #457; 508 #458; 509 #459; 510 #461; 511 #348; 512 #356; 513 #462; 514 #299; 515 #300/#301.
Write each ADR as its own section above ADR-495 with a Contents line. Keep edits to shared documents small: other
branches edit the same files and I merge them.
