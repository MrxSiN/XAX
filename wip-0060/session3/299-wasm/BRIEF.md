# Issue #299: WebAssembly + WASI can express a jsonmin-class program (ADR-519)
Read S/BRIEF2.md first (S=/tmp/claude-0/s/814335570761/scratchpad); binding. Issue: S/audit/XAX.jsonl, number 299 (and 300, which reuses this
lowering). Read ADR-125, the wasm sections of XAX_SPEC.md and docs/11, OI-62, the row wasm32-wasi of XAX_REPLACEMENT_MATRIX.json, and how
XAX_BENCHMARKS.md declares the Linux jsonmin workload. Scratch S/k-wasm, worktree /home/user/wt/wasm-workload (branch wasm-workload).
Base driver S/k-wasm/base.xax, its compiler S/rev-dll/c11/c1. A wider code-pointer rule lands before this: one generator
`gen.py <in> <out> <batchdir>`, functions found by CID or body, no fixed F-handles, no hard-coded region that a later change may move without a check.

## Goal: the largest sound part, native compiler only (no change to the Python reference: repository rule)
Work in this order; after each step the driver verifies, C1 = C2, and the step has its own batches, so a stop leaves a landable part.
0. Audit (short, write it to S/k-wasm/audit.md): which kernel operations and widths jsonmin needs, which the wasm family lowers today, what the
   profile states about memory, stack slots and constants. Then fix the list for step 1; do not add operations jsonmin does not need unless they are
   the same case of one emitter.
1. Missing operations (zero and sign extension, truncation, xor, division and remainder, whatever the audit adds). Semantics exactly as XAX_SPEC
   section 4.2; a trap stays a trap. Widths a rule rejects must reject by name, never exit 2.
2. Constant data: a data section for the constant bytes the other targets put in read-only data.
3. Memory of more than one page and a shadow stack for functions with stack slots, recursion included. Exhaustion traps; it never overwrites data.
   State where data, stack and heap lie. The size comes from the program or the build request if there is a field for it; otherwise choose the
   smallest rule and write it in the ADR. No undocumented constants.
4. jsonmin itself as a wasm32-wasi program, from the existing jsonmin graph, with its reference cases under Node's WASI. Check for node first.
5. Benchmark: only DECLARE the workload in XAX_BENCHMARKS.md (arms: XAX, wasi-sdk clang -O2, Rust wasm32-wasip1; Node's WASI on the owner's Windows PC; metrics
   time, memory, module size; decision rule as in the Linux row). Do not run a cited benchmark. Give the owner's commands. Label it NOT RUN.

## Checks (label them)
verify; C1 = C2 through S/bin/c12.sh only (locks); S/corpus.py old against new compiler: only wasm stores that did not build may change, explain every
difference; differential of each new operation against the native oracle (validate-tool), edges plus random pairs, all widths, under Node; the module validates
(WebAssembly.validate, wabt if it installs); stack exhaustion, data next to stack, recursion depth; existing wasm tests.
If something that builds today would be rejected or give other bytes, stop and report.
Docs: ADR-519, spec text of the profile, docs/11, 0060 README section, matrix row text only where a fact changed (then status.sh write). Small fixtures.
Machine: a second worker shares it; wait while free -g shows under 5 GB available. Progress line to S/k-wasm/progress.txt after each step.
Final message: batches, command to regenerate, checks with results, what is left and why.
