# XAX AI Instructions

XAX is an AI-native programming language: a program is a verified, content-addressed semantic graph stored as
canonical `.xax` objects, edited by small typed transactions and compiled directly to machine code or platform
artifacts. XAX has no canonical human-written source syntax. Do not invent or emit textual XAX programs as
authoritative source; protocol examples and diagnostic notation are tooling views, not XAX source.

## Start here

1. Read this file (always loaded; `CLAUDE.md` imports it).
2. Read the scoped rules that apply to the files you change (mandatory, not optional):

   | You change or run | Mandatory rules |
   |---|---|
   | anything under `compiler/` (stores, seeds, ledger, evidence, benchmarks, tests, BBC integration) | [`compiler/AGENTS.md`](compiler/AGENTS.md) |
   | an XAX program (query, edit, verify, commit) | [`docs/09_AI_PROTOCOL.md`](docs/09_AI_PROTOCOL.md) |
   | Markdown or status data | "Documents and status" below; [`docs/DOCUMENTATION_STYLE.md`](docs/DOCUMENTATION_STYLE.md) |

3. Find your task in [`docs/README.md` → Task routes](docs/README.md#task-routes) and read only what its row names.
4. To continue earlier work, read the last `## ` section of [`XAX_HANDOFF.md`](XAX_HANDOFF.md) (see its top).

## Authority

Document precedence is [`XAX_SPEC.md` §1](XAX_SPEC.md#1-normative-language-and-precedence): the specification is
normative, `docs/NN_*.md` are subordinate detail, conformance and benchmark documents define obligations,
`XAX_DECISIONS.md` records adopted rationale, and state, handoff and the replacement matrix record evidence, never
requirements. For a program, the canonical semantic graph and current workspace state are authoritative.
Implementation behavior is evidence of what the compiler does, not authority to change the specification: when they
disagree, report the discrepancy; do not rewrite the specification to match the code.

## XAX programming

1. Read `docs/09_AI_PROTOCOL.md` and follow its normative requirements.
2. Treat the canonical semantic graph and current workspace state as authoritative.
3. Query only the smallest semantic neighborhood required for the task.
4. Use short workspace-local handles instead of persistent identities when available.
5. Emit only the minimum exact semantic mutation and do not repeat facts uniquely reconstructible from shared workspace
   or protocol state.
6. Do not regenerate unchanged program state or the canonical `.xax` artifact for a local edit.
7. Use structured diagnostics and the supplied repair neighborhood for rejected mutations; do not request unrelated
   context.
8. Verify required invariants and commit only through the XAX transaction/workspace interface.

If the XAX workspace/compiler interface is available, use it instead of producing a source-like textual substitute. The
native one is `xaxc edit <store> <input> <output>` (views, batches and rejection text; `docs/09_AI_PROTOCOL.md` §16).

## Repository rules

- Language rule (2026-11-12): this repository is written in XAX. Any other language (Python, shell, awk, C, Go and the
  rest) is prohibited unless the thing cannot be written in XAX, for example a benchmark's baseline arm that must be in
  a specific language. Add no new file or logic in another language; where one is truly unavoidable, say why in the
  change. Existing code in other languages is to be rewritten as native XAX: when a change touches such a tool, replace
  it natively instead of extending it, and delete it once nothing runs it. BBC (`compiler/integration/bfx` and BBC's own
  repository) is Brainfuck and XAX only.
- Evidence follows the ecosystem rule below. A skipped test, a successful compilation, existing code or a plan is not
  evidence of a capability. Native-execution and performance evidence rules are in `compiler/AGENTS.md`.

## Documents and status

- `XAX_REPLACEMENT_MATRIX.json` is the source of current replacement levels and of the README Targets table (each row's
  `name` and `summary`). After changing it, run `sh compiler/bootstrap/status-tool/status.sh write` (Linux x86-64) to
  regenerate every `<!-- xax-status:levels -->` and `<!-- xax-status:targets -->` block; `compiler/tests/test_status_docs.py`
  fails while a block is stale.
- Follow [`docs/DOCUMENTATION_STYLE.md`](docs/DOCUMENTATION_STYLE.md) when you create or change Markdown. It governs
  form only and never overrides this section, the instruction hierarchy or the specification.
- Never write a `<!-- xax-status:... -->` block by hand. B levels are derived from the latest validated release record
  (`compiler/AGENTS.md`, "Seeds, releases and bootstrap levels").
- Dated sections in `XAX_STATE.md`, `XAX_HANDOFF.md`, `XAX_BENCHMARKS.md`, and `XAX_DECISIONS.md` are historical
  records; record a new result in a new section and point the superseded one at it instead of rewriting it.
- Keep one authoritative owner per fact: link to it instead of restating it. When a change affects a rule, capability,
  interface, level or decision, update its owner (route "Documentation maintenance" in `docs/README.md`), regenerate
  generated blocks, and leave unrelated documents alone. Add no session summaries or audit reports beyond the dated
  sections above.

## Git workflow

- Do not add AI attribution to commits or pull requests: no `Co-Authored-By` trailers naming an AI assistant, no session
  links, no "Generated with" footers.
- Commits are authored and committed by the repository's git identity (`git config user.name` / `user.email`), never by
  Claude or `noreply@anthropic.com`; check `git log -1 --format='%an <%ae> / %cn <%ce>'` before pushing. Claude never
  appears as a GitHub contributor (the only exceptions are past benchmark-evidence-only commits).
- Pull request titles say what the change does in plain words, under about 70 characters ("General backend: limit
  prefetch to small views"). Never use the branch name (`Ccr 9a7d54f8 ss6wxl`, `Claude/...`), a "WIP" prefix, or a title
  cut off mid-word; spell out internal IDs (ADR, ledger, step numbers) only as a parenthetical after the plain
  description.
- Pull request descriptions start with one or two sentences a newcomer can follow: what changed and why. Then a
  `## Changes` list with one plain line per commit or logical change, and an optional `## Details` section for technical
  depth. Never leave the description empty.
- Open a pull request as soon as each task is finished and its tests pass; do not hold finished work until a larger set
  is complete.

<!-- ecosystem-policy:begin version=2.0.0 repository=XAX -->

Canonical: https://github.com/MrxSiN/.github/blob/main/ECOSYSTEM_POLICY.md (verify current version).

## Universal rules

- **Authority:** All humans, agents and automation MUST follow this policy, applicable project/family rules and scoped `AGENTS.md`. Local rules may strengthen but not weaken it; stop and ask on conflicts. Classify unknown repositories before development.
- **Ownership:** XAX owns semantic graphs, verification, compilation, ABI and backends; BBC owns Brainfuck frontend, BFX and optimization; XAX-MCP owns MCP transport, tools, permissions and agent integration. Consumers own domain logic. No duplicated toolchains, reversed ownership or circular dependencies.
- **Languages:** New/replaced production logic MUST use the project's designated XAX/Brainfuck architecture. Existing legacy code is not permission to extend it. No alternative language, hidden executable tooling or generated-source workaround. Assets, declarative formats and authorized retained code follow project rules.
- **No hardcoding:** Discover, derive or configure dynamic values; prohibit secrets, machine/toolchain paths, device IDs, obfuscated host symbols, brittle offsets, undocumented magic numbers, duplicated settings and assumed capabilities. Validate discovery; reject ambiguity safely. Define documented invariant specification/ABI/protocol constants, stable public identifiers, test fixtures and exact dependency pins once; never disguise dynamic values as constants.
- **Upstream issue → STOP → ASK:** If required XAX, BBC or XAX-MCP functionality is missing, unsupported, incomplete, incorrect or regressed, verify against latest upstream, identify its owner, search existing reports and open an issue (or reference/update an equivalent one). Include exact SHAs, reproduction, expected/actual behavior, evidence and impact. Record the URL, mark the entire task `BLOCKED-UPSTREAM`, stop implementation and ask the owner whether to continue. No automatic fixes, shims, private patches, language fallback, feature omission or downgrades. If reporting fails, supply proposed issue text and remain blocked; report security issues privately. Resume only with explicit recorded authorization; approval to resume does not waive other rules.
- **Always latest, always pinned:** Every BBC/XAX consumer (and XAX-MCP where used) MUST use the latest official default-branch commit, pinned by exact SHA in an authoritative machine-readable manifest. Check upstream at task start, before completion and release; update pins, rebuild and verify actual artifact identities. No stale pins, floating refs or silent downgrades. Recheck and retest if upstream advances; stop if freshness is unverifiable. Incompatibility invokes the upstream stop rule. Historical pins are for labeled historical replay only.
- **Three-repository development:** Any development task in XAX, BBC or XAX-MCP MUST include all three: obtain latest heads, read instructions/specs, assess impact, implement necessary changes in owning repos, synchronize pins/interfaces/docs/examples/artifacts and run relevant regression and integration tests. Record tested SHAs and justify unchanged repos; no artificial edits or commits. Use linked PRs and exact candidate SHAs for pre-merge integration; merge in dependency order, then repin to actual latest upstream heads, rebuild and reverify. Do not declare completion until all three are consistent and verified. Newly discovered upstream blockers trigger the stop rule even within an owner-requested task; explicit authorization to resolve a reported issue covers only that issue.
- **Engineering:** Apply SOLID, DRY, KISS, YAGNI, Law of Demeter, Separation of Concerns and Boy Scout Rule. Prefer correctness, compatibility and safety before optimization; avoid scope creep. Measure performance against comparable baselines and verify behavior parity.
- **Security:** Private vulnerability reporting, least privilege, input validation, sandbox integrity, sanitized logs and user privacy. No secret exposure, concealment, attestation spoofing or security bypass. Fail safely; preserve legitimate host behavior, fail closed for authorization/integrity checks.
- **Evidence:** Record exact source/toolchain SHAs, artifact hashes, environment, commands, results and limitations. Distinguish EXECUTED, MEASURED, NOT RUN and BLOCKED; distinguish compile, emulator and physical-device results. Preserve historical evidence; no fabricated results or readiness claims based on builds alone. Verify provenance, signing and reproducibility where applicable.
- **Git:** Work on branches; preserve unrelated edits. Use configured identity, plain commit/PR titles and no AI attribution. Link issues and PRs, document checks and blockers; owner reviews/merges. No direct default-branch pushes, force pushes, history rewrites or unauthorized releases. Update specs/docs at their authoritative source.
- **Policy sync:** Keep applicable canonical sections in marked root `AGENTS.md` blocks; preserve and reconcile local instructions. Synchronize affected repos in linked PRs. Exceptions require explicit owner approval, scope, rationale, approval link and expiry/review condition; no self-approved exceptions or weakening security, evidence or integrity.

## Family: Core tooling
- Preserve canonical XAX graphs, verified mutations, bootstrap provenance and deterministic artifacts; test semantic equivalence, validation failures, boundaries and affected targets across the three repos.
- New capabilities require execution and conformance evidence, not generated code or compilation alone; coordinate public format/API migrations.

## Project: XAX
- XAX implementation/tooling; `XAX_SPEC.md` and scoped AI/compiler rules govern semantics. No invented textual XAX; unavoidable alternative tooling requires explicit approval and upstream stop where applicable.
- Use minimal expected-root verified graph transactions; preserve seed/bootstrap/ledger provenance and generated status. Verify conformance, native targets, bootstrap and BBC/MCP integration.

<!-- ecosystem-policy:end -->
