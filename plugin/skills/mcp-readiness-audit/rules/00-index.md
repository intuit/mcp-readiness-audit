# MCP DoD Rulebook — Index

This rulebook is the **source of truth** for the MCP Definition of Done (DoD).

- **Rulebook revision:** 2026-12-03.1
- **Rulebook date:** 2026-12-02 (reported as `rulebook_extracted`)
- **Spec baseline:** MCP revision 2026-07-28 (stateless, no protocol sessions) — applies across all dimensions.
- **Rulebook URL:** `https://github.com/intuit/mcp-readiness-audit/blob/main/plugin/skills/mcp-readiness-audit/rules/` — base for the report's **Standard** links; append the rule file name (e.g. `security.md`). Tracks `main`, so a link may show newer text than the audited revision.

## Dimensions

Ordered by priority (P0 = highest, P3 = lowest). Report scorecard and `dimensions[]` JSON array follow this order.

| Priority | File | Prefix | Dimension |
|---|---|---|---|
| P0 | security.md | SEC | Security & Authorization |
| P0 | eval.md | EVAL | MCP Eval |
| P0 | tools.md, tools-design.md | TOOL | MCP Tools |
| P0 | naming.md | NAM | Naming Conventions |
| P1 | cicd.md | CI | CI/CD & Releases |
| P1 | hosting.md | HST | Hosting |
| P1 | observability.md | OBS | Observability |
| P1 | governance.md | GOV | Governance & Accountability |
| P1 | server.md | SRV | MCP Server |
| P1 | client.md | CLI | MCP Client |
| P2 | feature-flags.md | FLG | Feature Flags |
| P2 | versioning.md | VER | Versioning & Compatibility |
| P3 | testing.md | TST | Local Testing |
| P3 | runbook.md | RUN | Runbook & Support |

## Standards basis

Requirements are drawn from public standards, cited per rule in **Refs**. The security rules rest on: the MCP specification 2026-07-28 (Authorization, Security Best Practices, Transports, Tools, Resources, Prompts, Elicitation); the OWASP MCP Top 10; OWASP ASVS and the OWASP Cheat Sheet Series; OWASP Top 10 for LLM Applications, for Agentic Applications and for API Security; OAuth 2.1 and RFC 9700 (OAuth security best current practice) with RFC 7636, 8707, 9068, 9207 and 9728; CWE; and, for the supply chain, NIST SP 800-204D, the NIST SSDF, SLSA and the OpenSSF Scorecard checks. The link table is "Standards referenced" at the end of `security.md`. Where a rule's level is stricter than its source, the rule says so in Refs.

## Level pinning

A rule's MUST / MUST NOT / SHOULD level in these files is fixed so audit scores stay stable, and it is authoritative.

## Library-neutral evaluation

SEC-24 and TOOL-07/34 state this; this section generalizes it. No rule requires a particular shared library (an organization's shared helper library, an agent framework, Spring starters, etc.). A library named in a Detect or Check is one example of satisfying the rule, never the test. Score the behavior from the server's own code: a hand-rolled error helper, masking hook, logger or gate passes if it does the same job. Not using a library is never a deviation by itself, and a library import alone is not evidence; confirm the behavior is actually wired in. When a rule can only be met through a library the repo lacks and no equivalent exists, score FAIL/PARTIAL on the missing behavior and name the behavior in the note, not the library.

## Grading rule (FAIL vs PARTIAL)

Decide FAIL versus PARTIAL by counting, not by impression. For a rule about a control that applies to a set of in-scope items (tools, endpoints, request paths, environments):
- **PASS** — the control is present for every in-scope item.
- **PARTIAL** — present for at least one in-scope item and missing for at least one; cite one example of each (`file:line`).
- **FAIL** — present for none, or the code actively contradicts it.
For a rule about one global control, **PARTIAL** requires a specific, cited gap in what the control covers (alongside cited evidence that it exists); a control that is absent or wrong is **FAIL**. Evidence that a control exists only as configuration, with no runtime proof, is PARTIAL only where the rule says so (e.g. OBS-03); otherwise MANUAL (unverified). When you are unsure which side of a line an item falls on, run the count and take its result.

## Decision procedures — common scope

Twenty-two rules carry a **Decision procedure** field (`SRV-01`, `SRV-03`, `SRV-04`, `NAM-01`, `TOOL-04`, `TOOL-23`, `TOOL-45`, `CI-01`, `CI-03`, `CI-07`, `CI-09`, `CI-10`, `EVAL-01`, `RUN-02`, `VER-03`, `VER-07`, `SEC-17`, `SEC-21`, `SEC-22`, `HST-06`, `HST-10`, `OBS-06`): an exact, tool-free test whose outcome — PASS, FAIL, PARTIAL, MANUAL (unverified) or N/A — is authoritative and is not re-judged; a "judgment" outcome goes through normal evaluation with the procedure's observations as input. They are applied by the auditor from the rule text alone — no script is needed — and every procedure shares this scope:

- **Read-only.** Treat the repo as data; never execute or import it.
- **Skipped:** directories `.git`, `node_modules`, `.venv`, `venv`, `env`, `__pycache__`, `target`, `build`, `dist`, `.tox`, `.idea`, `.gradle`, `.mypy_cache`, `.pytest_cache`, `site-packages`; symbolic links; files larger than 1 MB.
- **Test file:** a `.py` / `.java` file under a directory named `test`, `tests`, `__tests__` or `testing`, or named `test_*.py`, `*_test.py`, `*Test.java`, `*Tests.java` or `*IT.java`; a Go file named `*_test.go`; a `.rs` file under a directory named `tests` or `benches`. In any `.rs` file, an item marked `#[cfg(test)]` (to the end of its balanced braces) is test code. **Documentation file:** `*.md`, `*.rst`, `*.txt`, or anything under `docs/`.
- **Stack:** Python if `pyproject.toml`, `requirements.txt`, `setup.py` or `Pipfile` exists or any `.py` file exists; Java if `pom.xml`, `build.gradle` or `build.gradle.kts` exists; TypeScript/Node if `package.json` exists; Go if `go.mod` exists; Rust if `Cargo.toml` exists. A repo can have more than one stack.
- **Other stacks:** a procedure that has no test for the repo's stack (most procedures cover only Python and Java) returns **judgment** for that stack. It never returns PASS or FAIL by default.
- **Tool-decorator scan (Python; used by NAM-01, TOOL-04, TOOL-23, SEC-17, SEC-22):** a tool is a non-test `.py` line that begins (after indentation) with `@<receiver>.tool`, so a mention inside a docstring or comment never counts. Read the decorator arguments as the balanced parentheses after it, ignoring `#` and `//` comments and the contents of string literals.
- **Tool-annotation scan (Java; used by the same rules):** a tool is a non-test `.java` line that begins (after indentation) with `@McpTool` or `@Tool` followed by `(`, whitespace or end of line (not `@McpToolParam`, `@ToolParam`). Read the annotation arguments as the balanced parentheses after it, ignoring `//` and `/* */` comments and the contents of string literals, text blocks (`"""…"""`) and character literals — a `)` inside a description string never closes the annotation. The *tool method* is the first identifier followed by `(` after the annotation, skipping any further annotations (each with its own balanced parentheses); its balanced parentheses are the parameter list, and its body is the balanced `{ … }` that follows. The name is the literal `name = "…"` argument, else the method name (Spring AI's default); a `name =` that is not a single string literal (a constant, a concatenation) is *unresolved*. *Programmatic registration* is a non-test match of `Tool\.builder\(|SyncToolSpecification|AsyncToolSpecification|McpSyncTool\.of|McpAsyncTool\.of|FunctionToolCallback`; tools registered that way are not in this scan.
- **Tool-registration scan (TypeScript; used by the `(TypeScript/Node)` clauses of NAM-01, TOOL-04, TOOL-23, SEC-17 and SEC-22):** a tool is a `.registerTool(` or `.tool(` call, outside comments and string literals, in a non-test `.ts` / `.js` / `.mts` / `.mjs` file that imports from an `@modelcontextprotocol/` module. Read its arguments as the balanced parentheses after it, ignoring comments and the contents of string literals: the name is the first argument when it is a string literal, the config is the second argument of `registerTool`, and the handler is the last argument. An argument that is an identifier is read from its declaration in the same file; one declared in another file makes the clause return judgment for that tool. A `.tool(` call is positional (name, optional description string, optional params-shape object, optional annotations object, handler) and has no `inputSchema` property: the name is read as above and the handler is still the last argument, but the TOOL-23 and SEC-22 clauses return judgment for a tool registered that way (by this scan it is neither no-parameter nor URL-taking). If the scan finds no tool, or the repo has a `setRequestHandler(ListToolsRequestSchema` handler, the clauses that use the scan return judgment, except where the `(TypeScript/Node)` bullet below says the clause adds no outcome. TypeScript test files are files named `*.test.*` or `*.spec.*` with a `.ts`, `.tsx`, `.mts`, `.js` or `.mjs` extension, and those files under `test`, `tests`, `__tests__` or `testing`; "non-test" in a `(TypeScript/Node)` clause excludes them.
- **`(TypeScript/Node)` clauses:** a clause runs only when a `package.json` lists `@modelcontextprotocol/sdk` or `@modelcontextprotocol/server` in `dependencies`, `devDependencies` or `peerDependencies`. *TypeScript server evidence* is any of: a non-test `.ts` / `.js` / `.mts` / `.mjs` file that imports from `@modelcontextprotocol/server` or `@modelcontextprotocol/sdk/server`; a tool from the tool-registration scan; a `setRequestHandler(ListToolsRequestSchema` handler. Code that imports only client modules (`@modelcontextprotocol/client`, `@modelcontextprotocol/sdk/client`) is not server evidence, so a demo UI, `examples/` client or e2e harness never counts. A clause extends the procedure and never replaces it: steps not limited to Python or Java still apply. Three cases:
  - **No Python, Java, Go or Rust MCP marker** (SKILL.md Phase 0): the procedure's Python-, Java-, Go- or Rust-only parts ("Python stacks only", "no decorators → judgment", "no tools from any scan → judgment", the decorator, annotation, tool-literal or tool-attribute inventory) are skipped and the clause decides for them, including "empty scan → judgment".
  - **A Python, Java, Go or Rust MCP marker and no TypeScript server evidence:** the clause adds no outcome and no judgment; the Python, Java, Go or Rust result stands unchanged.
  - **A Python, Java, Go or Rust MCP marker and TypeScript server evidence:** for the clauses that carry their own TypeScript test (SRV-01, SRV-04, NAM-01, TOOL-04, TOOL-23), combine the two outcomes: any FAIL → FAIL; PASS only if both are PASS; a judgment from either → judgment; otherwise the lower-scoring of the two. The clauses of SRV-03, CI-07, VER-03, SEC-17 and SEC-22 only widen the procedure's inputs (files searched, tests counted, candidate tools, version source), so there is no second outcome: run the procedure once over the wider inputs and combine nothing.
- **Tool-literal scan (Go; used by NAM-01, TOOL-04, TOOL-23, SEC-17, SEC-22):** a tool is an `mcp.Tool{…}` composite literal (official SDK, also `&mcp.Tool{`) or an `mcp.NewTool(` call (mark3labs/mcp-go) in a non-test `.go` file. Read the literal as its balanced braces (the call as its balanced parentheses), ignoring `//` and `/* */` comments and the contents of interpreted (`"…"`), raw (`` `…` ``) and rune literals. Its fields are its top-level `Field:` entries, not those of nested literals. The name is the top-level `Name:` value when that is a single string literal (mark3labs: the first argument when it is one); any other value, or no `Name:` field (a literal filled in or copied later), is *unresolved*. The *handler* is the function passed with the tool to `AddTool(`; its body is the balanced `{ … }` of that function's declaration or function literal in the same package.
- **Tool-attribute scan (Rust; used by NAM-01, TOOL-04, TOOL-23, SEC-17, SEC-22):** a tool is a non-test `.rs` line that begins (after indentation) with `#[tool` followed by `(` or `]` (not `#[tool_router`, `#[tool_handler`). Read the attribute arguments as the balanced parentheses after it, ignoring `//` and `/* */` comments and the contents of string literals (including raw strings `r"…"` / `r#"…"#`) and character literals (not lifetimes such as `'a`). The *tool function* is the first `fn <name>` after the attribute, skipping further attributes and the qualifiers `pub`, `pub(crate)`, `async`, `const`, `unsafe`; its balanced parentheses are the parameter list and its balanced `{ … }` the body. The name is the literal `name = "…"`, else the function name (rmcp's default); any other `name =` value is *unresolved*. *Programmatic registration* is a non-test match of `ToolRoute::new|\.add_route\(|\.with_route\(|Tool::new\(|Tool::new_with_raw\(`; tools registered that way are not in this scan.
- **Evidence** is `file:line` (1-based).
- **Order of use:** apply a procedure's FAIL test, then its PASS test; anything else is judgment.

### Evidence boundary

Evidence must come from the audited repository at the audited ref — its files, lockfiles and git history. **Never cite a sibling repository, a local virtualenv or `site-packages`, a globally installed package, or any other source outside the repo.** If proving a rule needs such a source (for example, what an SDK does at runtime when the SDK is not vendored in the repo), the rule is **MANUAL (unverified)** and the finding states what evidence is needed. This applies to every rule, not only those with a Decision procedure.

### Informational signals

Not decisions — quick, repeatable evidence pointers. Count matches in non-test, non-documentation `.py` / `.java` / `.yaml` / `.yml` files and cite the first few `file:line`s.

| Signal | Regex | Feeds |
|---|---|---|
| `isError` usage | `isError\|is_error\s*=\|CallToolResult\(\|ToolError` | TOOL-33 |
| DNS-rebinding / allowed hosts | `enable_dns_rebinding_protection\|TransportSecuritySettings\|allowed_hosts\|enableDnsRebindingProtection\|hostHeaderValidation\|createMcpExpressApp` | SEC-23 |
| Feature-flag service usage | `(?i)openfeature\|flagd\|launchdarkly\|unleash\|flagsmith\|configcat\|growthbook\|statsig\|flipt\|posthog\|splitio\|split_?factory\|feature[_-]?(flag\|toggle)\|is_?feature_?enabled` | FLG-01, FLG-12 |
| OpenTelemetry usage | `(?i)opentelemetry\|otel` | OBS-03 |
| LLM tracing SDK usage | `(?i)langfuse\|langsmith\|arize\|phoenix\|helicone\|weave` | SEC-24 |
| Secrets read from the environment (an observation — a runtime-injected environment variable is an external source, not a failure; see SEC-09) | `os\.(getenv\|environ)[^\n]{0,60}(secret\|key\|token\|password)` (case-insensitive tail) | SEC-09, SEC-10 |
| Injection sinks | `shell\s*=\s*True\|os\.system\(\|os\.popen\(\|\beval\(\|\bexec\(\|Runtime\.getRuntime\(\)\.exec\|child_process\|execSync\(\|new Function\(\|exec\.Command\(\|Command::new\(` | SEC-26 |
| Resources / prompts / elicitation in use | `\.resource\(\|registerResource\(\|AddResource\|\.prompt\(\|registerPrompt\(\|AddPrompt\(\|(?i)elicit` | SEC-29, SEC-30, SEC-31 |
| Bind address | `0\.0\.0\.0\|host\s*=\s*["']\|\.listen\(` | SEC-27 |

The signals above also apply to `.ts` / `.js` / `.mts` / `.mjs` / `.go` / `.rs` files for the TypeScript/Node, Go and Rust stacks.

## Deployment model and exposure

Two profile facts (SKILL.md Phase 0, steps 6–7) are decided here, from repo evidence only. Both are recorded in `repo_profile` with the evidence they rest on.

### Deployment model

- **Distributed software** — the repo publishes a server for others to run on their own infrastructure. Evidence: a release or publish workflow, a package or image pushed to a public registry (PyPI, npm, Maven Central, a container registry), or install / launch instructions aimed at third parties (`pip install`, `npx`, `docker run`, a marketplace listing) — **and** no deployment configuration for the owner's own production service (Kubernetes manifests, Helm chart, Kustomize overlays, GitOps application, platform service definition, or gateway / mesh onboarding config).
- **Operated service** — the repo deploys its own server (it carries deployment configuration for a service the owner runs), whether or not it is also published.
- **Unclear or mixed evidence → operated service.** Never choose distributed software by default; the test needs positive publishing evidence and the absence of operator deployment config.

`repo_profile.deployment_model` records `operated-service` or `distributed-software`.

### Exposure

`exposure` is **external** when any of these holds, otherwise **internal**:
- the repo contains configuration that publishes the server outside the organization: publication to a public registry (e.g. `mcp-publisher publish` in CI), a public directory or connector listing (e.g. a claude.ai or ChatGPT connector config, a provider domain-verification file), or a public gateway route. A `server.json`, catalog entry or gateway entry on its own is not external evidence: private registries, service catalogs and internal gateways use the same formats;
- the server is **distributed software that serves an HTTP transport** — the operator, not the repo, decides where it is reachable, so score as external;
- documentation states the server is reachable from outside the organization.

Distributed software that is stdio-only is internal. Exposure decides whether SEC-19…SEC-22 score as MUST (external) or SHOULD (internal).

Internal is a first-class choice, not a gap: no rule requires an internal server to be publicly listed or publicly reachable. A README or docs statement that the server is internal-only is recorded with the profile; it does not override external evidence above (a public listing or public route wins, and the conflict goes in the note).

#### Going public later

A server often runs internally first and is published after testing. Two mechanisms support this without changing what an internal audit scores:
- **`--exposure internal|external`** overrides the detected exposure for the whole run, for example a pre-launch audit scored as if public. `repo_profile.exposure_basis` records `flag` instead of `detected`.
- **Go-public preview.** When the exposure is internal and either the README / docs state a plan to publish (a line matching `(?i)\b(will be|to be|planned to be|before (it is |being )?)(made )?(public|published|externally available)\b|\bplanned (public|external) (launch|release)\b`) or `--preview-public` is passed, the report adds a *Go-public preview*: each **exposure-dependent rule** evaluated as if the server were external, with the level and status it would then have, and what to do before publishing. The preview never changes a score, a count or the verdict; `repo_profile.planned_exposure` records `external`.

*Exposure-dependent rules:* SEC-19 … SEC-22 (SHOULD → MUST), HST-09 (N/A → applies), HST-11 (its public-reachability part, and applicability when no hosted client was targeted), and CI-08's external-client half. SEC-21 is the pre-exposure gate: in the preview it states what must be done before publishing (threat model, security review, injection evals).

When a re-audit finds the exposure changed, each resulting status or level change on these rules is a delta with reason `code-change` when the repo gained or lost a publication (a public listing, route or connector config), or `judgment-change` when the basis was a flag or a docs statement; the note says "exposure internal → external" (or the reverse), and the report says those rules are not like-for-like with the previous run.

### N/A pre-pass for distributed software

For distributed software the operator's platform is not the repo's to provide. These rules, or the stated part of a rule, are **N/A** — mark each N/A with the reason "distributed software: operator platform" and never drop it silently. The pre-pass takes precedence over a rule's Decision procedure (so `CI-09`, `CI-10`, `HST-06`, `OBS-06` are not evaluated by their procedures):

| Rules | Why N/A |
|---|---|
| `CI-02` | declarative production deployment / GitOps is the operator's pipeline |
| `CI-08` | the staging / pre-production environment and external-entry-point gate belong to the operator |
| `CI-09`, `CI-10` | rollback drills and staged rollout are properties of the operator's deployment |
| `HST-01` … `HST-09` | hosting, warm capacity, health-check wiring, service mesh, MCP gateway, registry and catalog registration are operator platform concerns (HST-04 and HST-08 are retired) |
| `OBS-03`, `OBS-04` | exporting metrics and traces to a telemetry backend is the operator's platform (also scoped by the rules' own Applies-when) |
| `OBS-06` | gateway log fields exist only behind an operator's MCP gateway |
| `RUN-01` | the uptime SLO and its alerting belong to the operator |
| `HST-11` (public-reachability part) | where the server runs and which networks reach it are the operator's; score its transport and auth parts alone and say so in the note |
| `SEC-11` (mTLS half) | mesh mTLS is the operator's platform; score the per-tool authorization half alone and say so in the note |
| `SEC-13` | no gateway in front of the server (also scoped by the rule's own Applies-when) |
| `GOV-16` | which regulations apply, and the governance review, belong to the organization operating the server |
| `GOV-08` (connection-level gate and security-approval halves), `GOV-15` (recertification half) | security approval of autonomous agents, the gate enforcing it, and recertification of agent identities are the operator's processes; score the in-code half alone (GOV-08: recording `autonomous=true`) and say so in the note |
| `SEC-21` (threat model and security-review half) | the security review belongs to the organization operating the server; score the injection-eval half alone: injection evals present → PASS, absent → FAIL |
| `FLG-01` | distributed software cannot depend on an operator's feature-flag service; operator-facing configuration is deployment configuration (see FLG-12) |

Everything else is scored normally for distributed software, including `HST-10` (discovery and install surfaces for every client), `HST-11` (transport and auth parts), `CI-03`, `CI-14` … `CI-19`, all other SEC rules, and the OBS rules that live in the server's own code (`OBS-01`, `OBS-02`, `OBS-05`, `OBS-07`). `CI-03` accepts a published package or binary as well as a container image.

## Breaking-risk field

A rule may carry a **Breaking-risk** field warning that making it pass can break clients or agents already using a server. It is a fixed property of the rule — decided here by the rulebook owner, never per audit — and the auditor copies it verbatim, like the rule title. A rule with no Breaking-risk field is `none`.

Format: `**Breaking-risk:** <breaking|caution> — <one line: what may break>`, placed just before **Verifiability**.

- **breaking** — the typical compliant fix does at least one of: removes, renames or retypes a tool, parameter or response field; adds a required parameter; changes the shape or wire format of a response, error or confirmation handshake.
- **caution** — the fix keeps every shape but changes behavior callers may rely on: rejects callers or inputs accepted today (stricter validation; new authorization, ACL, quota or approval gates), changes defaults or values clients act on (for example `retryable`), or edits tool descriptions that steer model tool selection.
- **none (field absent)** — additive tools, fields or metadata, tests, CI, docs, logging, internal config or secret sourcing.
- **Tie-break:** when a rule could reasonably be either `breaking` or `caution`, classify it `breaking` — the conservative reading.

**Scoring effect.** A **SHOULD** rule whose Breaking-risk is `breaking` is **not scored** (weight 0): it is evaluated and reported (status, evidence, fix direction) in the normal SHOULD gaps table, marked `not scored`, but is excluded from the numerator and denominator of every score, from the SHOULD %, from `must_violations` and from the manual-verification count. The reasoning is that a SHOULD fix which itself breaks clients should not pull a score down. A **MUST / MUST NOT** rule can be `breaking` or `caution` but stays scored — the field is a rollout reminder, not a score change; a **SHOULD** rule that is `caution` also stays scored with the reminder. Which rules are unscored is derived from the field, so there is no separate list to maintain; changing it is a rulebook-owner decision made on the rule.

Reports repeat the field on each finding (`breaking_risk`, plus a rollout reminder at the end of the fix line, with `breaking` visually stronger than `caution`). Where a breaking fix is adopted, use the VER-06 migration path (new name or flagged shape alongside the old, VER-05 deprecation window).

## Retired rule IDs

Where the same requirement appears in multiple dimensions, exactly ONE dimension owns it for scoring. The other files keep a tombstone (`> **XXX-nn (retired — scored under YYY)** …`) with any detection detail worth preserving. A rule removed outright keeps a bare tombstone (`> **XXX-nn (retired; ID not reused).**`). Evaluators skip tombstones; IDs are never reused. Retired: TOOL-15, TOOL-20, TOOL-41, TOOL-42, TOOL-44, TOOL-50, TOOL-51, VER-01, VER-04, NAM-03, CI-04, CI-05, CI-11, CI-13, CLI-08, CLI-09, HST-04, HST-08, RUN-03, SEC-12, TST-06.

## Rule anatomy

Every rule: `### <ID> · <MUST|MUST NOT|SHOULD> · <title>` with fields **Check** (what compliance looks like), **Detect** (static heuristics per stack — Python/FastMCP and Java/Spring, with TypeScript/Node, Go and Rust where a rule gives them; `all stacks` means the hint is language-independent; hints, not scripts), optional **Applies when** (conditional scope; outside it → N/A or noted severity change), optional **Breaking-risk** (see below), **Verifiability** (`static` / `manual` / both), optional **Refs** (URLs / repo paths cited for that rule, with a one-line reason).

## Status vocabulary (audit output)

| Status | Meaning |
|---|---|
| PASS | Evidence shows compliance (evidence required) |
| FAIL | Evidence shows violation (evidence required) |
| PARTIAL | Positive evidence of BOTH an implemented part and a missing part (cite file:line for each). "No evidence either way" is NOT partial — use MANUAL (unverified) |
| N/A | Applies-when excludes this repo (reason required) |
| MANUAL | Compliance cannot be established from the repo — the auditor searched and found no evidence either way, or the proof lives outside the repo. State where you searched and what evidence is needed. Scores 0. `manual_kind` is **derived, not chosen**: `repo-cannot-prove` when the rule's **Verifiability** field is exactly `manual`; otherwise `unverified` |

## Scoring

- Rule score: PASS = 1, PARTIAL = 0.5, FAIL = 0, MANUAL = 0. Only N/A is excluded from denominators.
- MANUAL items score 0 — unverified compliance is not credited. They are also listed in the "manual verification needed" checklist so owners know what to confirm.
- Per dimension: MUST % and SHOULD % separately (unweighted within the dimension, for readability; not-scored rules are excluded from SHOULD %).
- **Overall = priority-and-MUST-weighted mean** across all scoreable rules:
  `overall = Σ(rule_score × must_weight × priority_weight) / Σ(must_weight × priority_weight)`
  where:
  - `must_weight`: MUST/MUST NOT → 2, SHOULD → 1, **SHOULD with `Breaking-risk: breaking` → 0** (evaluated and reported, marked `not scored`, but excluded from numerator and denominator, like N/A for scoring)
  - `priority_weight` (from dimension priority): P0 → 3, P1 → 2, P2 → 1, P3 → **0** (P3 dimensions are still evaluated and shown — per-dimension MUST % / SHOULD %, findings, `must_violations`, `manual_needed` — but carry no weight in `overall`)
  - N/A rules excluded from both numerator and denominator; MANUAL rules included (score 0).
- Dimension priority weights: SEC/EVAL/TOOL/NAM = 3, CI/HST/OBS/GOV/SRV/CLI = 2, FLG/VER = 1, TST/RUN = 0.
- External-exposure rules (SEC-19…22) score as MUST when the server is externally reachable, as SHOULD when internal-only. SEC-23 is MUST on every HTTP transport.

## Revision notes

Newest first. Each entry says whether scores are like-for-like with the previous revision and lists the rules whose text, level, scope or Breaking-risk changed.

**2026-12-03.1** — wording only; scores are like-for-like with 2026-12-02.1. Rewrote explanatory text in our own words and credited quoted source wording: TST-02 (Verifiability), EVAL-01, EVAL-06, TOOL-18, TOOL-29, HST-03 and RUN-01 (removed an unsourced statistic), the Local Testing cross-dimension notes, and the CLI-08 tombstone. SEC-08 and SEC-31: Refs now give the current OWASP MCP Top 10 title for MCP06 (Prompt Injection via Contextual Payloads). No level, scope, Detect or Breaking-risk changed.

**2026-12-02.1** — initial public release.
