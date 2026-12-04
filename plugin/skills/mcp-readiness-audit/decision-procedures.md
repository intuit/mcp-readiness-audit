# Decision procedures

Some DoD rules are objective: a version number, a file's presence, a decorator's arguments. Judging them with an LLM adds run-to-run noise for no benefit, so each carries an exact **Decision procedure** in its rule file and the audit adopts the outcome verbatim. The procedure is exact; its execution is not automated: the auditing model applies it by reading the text, so a misapplied procedure is possible. Repeat runs so far have given identical outcomes on these rules, and consistency check 8 re-verifies them, but neither is a guarantee.

**The rule files are the whole mechanism.** There is no script and no tooling requirement: an auditor applies the procedure from the text, so it travels with the rulebook through any distribution channel (symlink, plugin marketplace, CI). The shared scope — skipped directories, what counts as a test or documentation file, how stack and tool decorators are detected — and the informational signals are in `rules/00-index.md` → "Decision procedures — common scope".

## The twenty-two rules

| Rule | PASS | FAIL | Otherwise |
|---|---|---|---|
| `SRV-01` | Python: `mcp` ≥ 2.0.0, `fastmcp` absent or ≥ 4.0.0, both locked/pinned. Java: Java SDK ≥ 2.2.0 and/or Spring AI MCP ≥ 2.1.0, fixed, with modern-API evidence. Go: `go-sdk` ≥ v1.7.0 with `Stateless: true`. Rust: `rmcp` ≥ 3.0.0, locked or `=`-pinned. TypeScript: `@modelcontextprotocol/server` ≥ 2.0.0 locked/pinned, served through `createMcpHandler(` / `serveStdio(` | below minimum, unparseable or floating; Java: minimums met but only legacy-API evidence; Go: `go-sdk` ≥ v1.7.0 on a Streamable HTTP handler without `Stateless: true`; TypeScript: a v1 `@modelcontextprotocol/sdk` server, or only `*StdioServerTransport` / `*StreamableHTTPServerTransport` entries | judgment: no dependency found, unresolved Java version, or no Java API evidence either way; Go: `mark3labs/mcp-go`, stdio only, or an unresolved version; Rust: an unresolved `git`/`path` dependency; TypeScript: both packages declared, both entry kinds present, no server API of either package in use, or a v2 server reached only through `createMcpExpressApp(` / Hono / Fastify helpers (no `createMcpHandler(` / `serveStdio(` call). With a Python or Java marker and no TypeScript server evidence, the TypeScript clause adds no outcome |
| `SRV-03` | no SSE pattern in non-test, non-doc, non-tooling source; TypeScript: `.ts` / `.js` files searched too | — | a match → judgment |
| `NAM-01` | Python decorator, Java annotation, Go tool-literal or Rust `#[tool]` tools: all names valid, unique per server object (Java, Go, Rust: per file), no dynamic/programmatic registration; TypeScript: the same for `registerTool` / `.tool` names | an invalid name, or a duplicate on one server object (Java, Go, Rust: in one file) | judgment: unresolved/dynamic names, same name on different mounts (Java, Go, Rust: files), both Python and Java tools; TypeScript tools alongside Python or Java tools |
| `TOOL-04` | — | a Python decorator or `@McpTool` with no `annotations` argument, or a named Go `mcp.Tool{…}` with no `Annotations:`, or a Rust `#[tool]` with no `annotations(…)`; TypeScript: an inline `registerTool` config with no `annotations` | judgment (Spring AI `@Tool`, programmatic tools, mark3labs tools, programmatic Rust tools); never auto-PASS |
| `CI-01` | a CI pipeline definition (any listed CI system: `Jenkinsfile`, `.github/workflows/*`, `.gitlab-ci.yml`, `.tekton/*`, `.drone.yml`, `buildspec.yml`, `cloudbuild.yaml`, …), no allowed-to-fail markers | no CI pipeline definition and no possible CI definition | markers → judgment (each with its enclosing stage); only a possible CI definition (unlisted CI system) → judgment |
| `CI-03` | an artifact marker (container, package, binary release or serverless bundle) **and** a CI build step | no artifact marker | marker without a CI build step → judgment |
| `CI-07` | — | no test (incl. `*_test.go` and Rust test code) references `tools/call` or an MCP client session; TypeScript: TS test files and `callTool` / client transports count | candidates → judgment, with testpaths observation |
| `EVAL-01` | — | no eval files outside docs | files exist → judgment, with the CI-reference observation |
| `RUN-02` | — | no runbook file and no `CODEOWNERS` | artifacts exist → judgment, with the CODEOWNERS-placeholder and runbook observations |
| `SRV-04` | A blocking CI conformance step whose expected-failures file doesn't list the discover check; else Python, or Java with SDK dispatch: `SRV-01` is PASS and a repo file references `server/discover`; Java: a hand-rolled dispatcher has the route; TypeScript: as Java for a hand-rolled TS dispatcher, else as Python | The conformance step's expected-failures file lists `sep-2575-server-implements-discover`; else Java: hand-rolled dispatcher without the route; TypeScript: the same for a hand-rolled TS dispatcher | MANUAL (unverified) otherwise: SDK behaviour is not in the repo — ask for a conformance run |
| `TOOL-23` | no null-schema override; no no-parameter tool, or `additionalProperties` false asserted in the repo; TypeScript: `z.object({}).strict()` counts | null/absent `inputSchema` override; TypeScript: `inputSchema: null` (a positional `.tool(` registration → judgment) | no-parameter tool without that assertion → MANUAL (unverified); Java programmatic schemas → judgment |
| `TOOL-45` | — | a scope string containing a wildcard | otherwise MANUAL (unverified); never auto-PASS |
| `CI-10` | a `kind: Rollout` / `kind: Canary` manifest, a canary / blue-green / progressive deployment-strategy setting in any config, or a canary/progressive/staged/promote pipeline stage | — (never FAIL on absence alone) | otherwise MANUAL (unverified): rollout may be configured outside the repo |
| `VER-03` | semver version and a `CHANGELOG*` whose newest heading equals it and mentions `tool`; TypeScript: `package.json` `version` counts | neither a semver version nor a changelog | exactly one, or a stale/tool-less changelog → PARTIAL |
| `VER-07` | `list_changed` / `listChanged` / `ListChanged` in non-test, non-doc source | — | otherwise MANUAL (unverified) |
| `SEC-17` | (N/A first: only one downstream credential path, or no authenticated downstream) an identity/health tool whose body has identity, auth-layer and masking terms; TypeScript: the tool's handler is its body | no candidate tool, or none of the three | one or two of the three → PARTIAL |
| `CI-09` | rollback doc naming a rollback mechanism (revert, undo, previous release; any tool) **and** drill/test evidence | — | otherwise MANUAL (unverified); never FAIL/PARTIAL on absence |
| `HST-06` | gateway evidence **and** a response-size ceiling | — | no gateway evidence → N/A; otherwise MANUAL (unverified) |
| `HST-10` | any discovery marker: registry metadata, a plugin / extension / bundle manifest for any client, an install deep link, or a documented install command | — | otherwise MANUAL (unverified) |
| `SEC-21` | — | no injection eval files (path matches `inject|adversarial|red-team|jailbreak`, or content has a whole-word/phrase such as "prompt injection", "adversarial", "jailbreak") | injection evals exist → MANUAL (unverified): threat model / security review (distributed software: PASS, review half N/A) |
| `SEC-22` | no URL-taking tool unvalidated, plus an egress / network policy file | a URL-taking tool and no validation pattern; TypeScript: a URL-like `inputSchema` property (`z.string().url()` is not validation) | no egress policy file → judgment (each URL-taking tool validates scheme + host; or all outbound hosts fixed) |
| `OBS-06` | a non-test runbook, doc, dashboards-as-code or saved-query file matching both `(?i)mcp[_-]?method` and `(?i)mcp[_-]?name` (or a documented gateway-field list equivalent) | — | no gateway evidence (HST-06's definition) → N/A; otherwise MANUAL (unverified) |

None of the SHOULD rules here is unscored (`Breaking-risk: breaking` on a SHOULD rule), and MUST / MUST NOT rules are never unscored: the SHOULD ones (`EVAL-01`, `CI-10`, `VER-03`, `VER-07`, `TOOL-45`, `SEC-17`, `HST-06`, `HST-10`, `OBS-06`) are fixed by adding evals, rollout config, a changelog, a capability, narrower grants or a debug tool — none changes an identifier or response shape clients depend on.

## How the audit applies them (SKILL.md Phase 0b)

Apply each procedure; adopt every definite outcome (PASS, FAIL, PARTIAL, MANUAL/unverified) verbatim with `source: "procedure"`; send "judgment" outcomes through Phase 1 with the procedure's observations as input.

## Worked examples

Each line is a small repo and the outcome its rule must give.

| Rule | Repo contains | Outcome |
|---|---|---|
| SRV-01 | `uv.lock` with `mcp 1.27.0` | FAIL |
| SRV-01 | `uv.lock` with `mcp 2.2.0` | PASS |
| SRV-01 | `uv.lock` with `mcp 2.2.0` and `fastmcp 3.9.0` | FAIL |
| SRV-01 | `pyproject.toml` with `"mcp>=2.0"` and no lockfile | FAIL (floating) |
| SRV-01 | Java, `pom.xml` with `spring-ai.version` `1.1.2` (Spring AI MCP starter), `protocol: STATELESS` | FAIL (below 2.1.0) |
| SRV-01 | Java, `io.modelcontextprotocol.sdk:mcp-core:2.2.0`, a server importing `io.modelcontextprotocol.modern.server.McpServer` | PASS |
| SRV-01 | Java, `mcp-core:2.2.0`, only `io.modelcontextprotocol.server.McpServer` imports | FAIL (legacy API serves 2025-11-25) |
| SRV-01 | Java, `mcp-core` version `[2.2,3.0)` | FAIL (floating) |
| SRV-01 | Java, Spring AI version inherited from a parent POM outside the repo | judgment (unresolved) |
| SRV-01 | TypeScript, `package-lock.json` with `@modelcontextprotocol/sdk` `1.29.0` only, source importing `@modelcontextprotocol/sdk/server/mcp.js` | FAIL |
| SRV-01 | TypeScript, `@modelcontextprotocol/server` `2.1.0` locked, `createMcpHandler(…)` in source | PASS |
| SRV-01 | TypeScript, `@modelcontextprotocol/server` `2.1.0` locked, only `new StdioServerTransport()` | FAIL |
| SRV-01 | TypeScript, `@modelcontextprotocol/server` `2.1.0` locked, only `new NodeStreamableHTTPServerTransport()` | FAIL |
| SRV-01 | Python `uv.lock` with `mcp 2.2.0`, and a `package.json` whose only MCP package is a UI extension (no `sdk` / `server` dependency) | PASS (TypeScript clause not run) |
| SRV-01 | Python `uv.lock` with `mcp 2.2.0`, and a `package.json` listing `@modelcontextprotocol/sdk` in `dependencies` whose only importers are client code (`examples/ts-client/`, a demo UI) | PASS (no TypeScript server evidence: the clause adds no outcome) |
| SRV-01 | Python `uv.lock` with `mcp 2.2.0`, and a `package.json` listing `@modelcontextprotocol/sdk` only in `devDependencies`, no file importing its server modules | PASS (same) |
| SRV-01 | Python `uv.lock` with `mcp 2.2.0`, plus a TypeScript server on `@modelcontextprotocol/sdk` `1.29.0` | FAIL (any FAIL → FAIL) |
| SRV-01 | Go, `go.mod` requires `go-sdk v1.8.0`, `NewStreamableHTTPHandler(…, &mcp.StreamableHTTPOptions{Stateless: true})` | PASS |
| SRV-01 | Go, `go-sdk v1.8.0`, `NewStreamableHTTPHandler(getServer, nil)` | FAIL (stateful handler serves 2025-11-25) |
| SRV-01 | Go, `go-sdk v1.6.1` | FAIL |
| SRV-01 | Go, only `mark3labs/mcp-go v1.6.0` | judgment |
| SRV-01 | Rust, `Cargo.lock` with `rmcp 3.12.0` | PASS |
| SRV-01 | Rust, `Cargo.lock` with `rmcp 0.16.0` | FAIL |
| SRV-01 | Rust, `rmcp = "3"` in `Cargo.toml`, no `Cargo.lock` | FAIL (floating) |
| SRV-03 | no SSE pattern | PASS |
| SRV-03 | `app/main.py` calling `mcp.sse_app()` | judgment |
| SRV-03 | `scripts/gen.py` calling `mcp.sse_app()` | PASS (tooling directory ignored) |
| SRV-03 | TypeScript, `src/index.ts` importing `SSEServerTransport` | judgment |
| NAM-01 | `@mcp.tool(name="a_get", …)` | PASS |
| NAM-01 | `@mcp.tool(name="bad name")` | FAIL |
| NAM-01 | the same tool name twice on `mcp` | FAIL |
| NAM-01 | valid tools plus `server.add_tool(fn)` | judgment (dynamic) |
| NAM-01 | the same name on `mcp` and `other` | judgment (separate mounts) |
| NAM-01 | Java, `@McpTool(name = "orders_get_order", …)` tools only, all names valid and distinct | PASS |
| NAM-01 | Java, `@Tool` on method `getOrders` with no `name` | name is `getOrders` |
| NAM-01 | Java, `@McpTool(name = "get orders")` | FAIL |
| NAM-01 | Java, `@McpTool(name = TOOL_NAME)` | judgment (unresolved) |
| NAM-01 | Java, annotation tools plus `SyncToolSpecification.builder()` | judgment (programmatic) |
| NAM-01 | TypeScript, `server.registerTool("bad name", …)` | FAIL |
| NAM-01 | TypeScript, `registerTool` inside a `for` loop | judgment (dynamic) |
| NAM-01 | TypeScript, valid `registerTool` names inside a `createMcpHandler(() => { … })` factory | PASS |
| NAM-01 | Go, `mcp.Tool{Name: "repo_get", …}` literals only, all valid and distinct | PASS |
| NAM-01 | Go, `mcp.Tool{Name: "get repo"}` | FAIL |
| NAM-01 | Go, a tool literal with `Name: toolName` | judgment (unresolved) |
| NAM-01 | Rust, `#[tool(name = "repo_get")]` and a bare `#[tool]` on `fn repo_list`, nothing else | PASS (`repo_list` is the default name) |
| NAM-01 | Rust, `#[tool(name = "get repo")]` | FAIL |
| NAM-01 | Rust, `#[tool]` functions plus `router.add_route(…)` | judgment (programmatic) |
| TOOL-04 | `@mcp.tool(name="a_get")` with no `annotations` | FAIL |
| TOOL-04 | decorator with `annotations=ToolAnnotations(readOnlyHint=True)` | judgment |
| TOOL-04 | a `# it isn't a write` comment inside the decorator's parentheses | still parsed correctly: judgment, not FAIL |
| TOOL-04 | `"""use @mcp.tool(...) to register"""` in a docstring | not a tool: no TOOL-04 verdict from it |
| TOOL-04 | Java, `@McpTool(name = "a_get", description = "…")` with no `annotations` | FAIL |
| TOOL-04 | Java, `@McpTool` whose description string contains `1) … 2)` before `annotations = @McpTool.McpAnnotations(…)` | string skipped: judgment, not FAIL |
| TOOL-04 | Java, Spring AI `@Tool(name = "a_get")` only | judgment (no hint attribute) |
| TOOL-04 | TypeScript, `server.registerTool("a_get", { description: "…" }, handler)` | FAIL |
| TOOL-04 | TypeScript, `server.registerTool("a_get", config, handler)` | judgment (config by reference) |
| TOOL-04 | Go, `&mcp.Tool{Name: "repo_get", Description: "…"}` with no `Annotations:` | FAIL |
| TOOL-04 | Go, every named tool literal sets `Annotations: &mcp.ToolAnnotations{…}` | judgment |
| TOOL-04 | Rust, `#[tool(description = "Get (one) repo")]` with no `annotations(…)` | FAIL |
| TOOL-04 | Rust, `#[tool(description = r#"a ) b"#, annotations(read_only_hint = true))]` | raw string skipped: judgment, not FAIL |
| CI-01 | no `Jenkinsfile` and no other CI pipeline definition | FAIL |
| CI-01 | `Jenkinsfile` with plain stages | PASS |
| CI-01 | `.github/workflows/ci.yml` with plain jobs, no `Jenkinsfile` | PASS |
| CI-01 | `.tekton/pipeline.yaml` with plain tasks | PASS |
| CI-01 | only `ci/pipeline.yml` (no listed CI system) | judgment |
| CI-01 | `.buildkite/pipeline.yml` with `soft_fail: true` on the test step | judgment |
| CI-01 | `Jenkinsfile` with `catchError` in `stage('Scan')` | judgment |
| CI-03 | `Dockerfile` + a workflow running `docker build` | PASS |
| CI-03 | `pyproject.toml` with `[build-system]` + a workflow running `uv build` and publishing to PyPI | PASS |
| CI-03 | `Dockerfile`, no CI build step | judgment |
| CI-03 | no artifact marker | FAIL |
| CI-07 | tests that never mention `tools/call` or a client session | FAIL |
| CI-07 | a test that posts `{'method': 'tools/call'}` | judgment |
| CI-07 | TypeScript, `test/tools.test.ts` calling `client.callTool(…)` | judgment |
| CI-07 | Go, `server_test.go` calling `session.CallTool(ctx, …)` | judgment |
| CI-07 | Rust, `tests/wire.rs` calling `client.call_tool(…)` | judgment |
| EVAL-01 | no eval files | FAIL |
| EVAL-01 | only `docs/evals.md` | FAIL (docs excluded) |
| EVAL-01 | `evals/cases.json` | judgment |
| RUN-02 | no runbook, no CODEOWNERS | FAIL |
| RUN-02 | `RUNBOOK.md` | judgment |
| RUN-02 | CODEOWNERS line `* @global-owner1 @global-owner2` | placeholder = true |
| RUN-02 | CODEOWNERS line `* @search-team` | placeholder = false |
| SRV-04 | `SRV-01` PASS, and a test asserting `server/discover` | PASS |
| SRV-04 | `SRV-01` PASS, no reference to `server/discover` anywhere in the repo | MANUAL (unverified) — a sibling repo's or local install's SDK never counts |
| SRV-04 | workflow step `uses: modelcontextprotocol/conformance@v0.1.11` with `mode: server`, no expected-failures file | PASS (conformance) |
| SRV-04 | same step with `expected-failures: ./conformance-baseline.yml`, and that file lists `server-stateless:sep-2575-server-implements-discover` | FAIL |
| SRV-04 | same step with `continue-on-error: true` | not counted → static fallback |
| SRV-04 | same step with `scenario: tools-list` | not counted → static fallback |
| SRV-04 | Java, `McpDispatcher.java` contains `"tools/call"` but not `"server/discover"` | FAIL |
| SRV-04 | Java, no non-test file contains `"tools/call"` (SDK dispatch), SRV-01 FAIL | MANUAL (unverified) |
| SRV-04 | Java, SDK dispatch, SRV-01 PASS, a test asserting `server/discover` | PASS |
| SRV-04 | TypeScript, `src/dispatch.ts` has `case 'tools/call':` but not `server/discover`, no MCP SDK import | FAIL |
| SRV-04 | Go, `go-sdk` SRV-01 PASS, middleware naming `"tools/call"`, a test checking `method == "server/discover"` | PASS (SDK owns dispatch) |
| TOOL-23 | `inputSchema=None` in a tool definition | FAIL |
| TOOL-23 | a no-argument tool and no `additionalProperties: false` anywhere in the repo | MANUAL (unverified) |
| TOOL-23 | a no-argument tool and a test asserting `additionalProperties` is `false` | PASS |
| TOOL-23 | Java, `@McpTool` method whose only parameter is `McpSyncRequestContext ctx`, no `additionalProperties: false` in the repo | MANUAL (unverified) |
| TOOL-23 | Java, `Tool.builder("a_get", null)` | FAIL |
| TOOL-23 | TypeScript, `inputSchema: null` in a tool config | FAIL |
| TOOL-23 | TypeScript, a no-argument tool with `inputSchema: {}` and no `additionalProperties: false` in the repo | MANUAL (unverified) |
| TOOL-23 | TypeScript, a no-argument tool with `inputSchema: z.object({}).strict()` | PASS |
| TOOL-23 | Go, `mcp.AddTool(s, &mcp.Tool{Name: "ping"}, func(ctx, req, _ any) …)`, no `additionalProperties: false` in the repo | MANUAL (unverified) |
| TOOL-23 | Go, tool literals with hand-written `InputSchema:` | judgment |
| TOOL-23 | Rust, `#[tool] async fn ping(&self)`, no `additionalProperties: false` in the repo | MANUAL (unverified) |
| TOOL-23 | Rust, every `#[tool]` takes `Parameters<T>`, none sets `input_schema` | PASS |
| TOOL-45 | config line `scopes: ["orders:*"]` | FAIL |
| TOOL-45 | no wildcard scope string | MANUAL (unverified) |
| CI-10 | `Jenkinsfile` stage named `Canary Deploy` | PASS |
| CI-10 | no rollout evidence in the repo | MANUAL (unverified), not FAIL |
| CI-10 | `deploy/canary.yaml` with `kind: Canary` | PASS |
| CI-10 | `deploy.tf` with `deployment_type = "BLUE_GREEN"` | PASS |
| VER-03 | no version and no `CHANGELOG*` | FAIL |
| VER-03 | `version = "1.2.0"` but no changelog | PARTIAL |
| VER-03 | `version = "1.2.0"`, `CHANGELOG.md` with newest heading `1.2.0` that mentions a tool | PASS |
| VER-03 | `version = "1.2.0"`, changelog whose newest heading is `1.1.0` | PARTIAL |
| VER-03 | TypeScript, `package.json` `"version": "1.2.0"`, `CHANGELOG.md` newest heading `1.2.0` mentioning a tool | PASS |
| VER-07 | `list_changed` appears in source | PASS |
| VER-07 | no `list_changed` / `listChanged` anywhere | MANUAL (unverified) |
| SEC-17 | a single fixed downstream credential (one env-var API key), no other auth path | N/A |
| SEC-17 | two auth modes (delegated token or service key), no tool named like whoami/identity/health | FAIL |
| SEC-17 | `service_info` returning only env and URL (no identity, header or masking terms) | FAIL |
| SEC-17 | a `whoami` tool with identity and header terms but no masking | PARTIAL |
| SEC-17 | a `whoami` tool with identity, header and masking terms | PASS |
| SEC-17 | TypeScript, a `whoami` handler with identity and header terms and `token.slice(-4)` | PASS |
| CI-09 | runbook names Argo CD rollback, no drill or test mentioned | MANUAL (unverified) |
| CI-09 | runbook names Argo CD rollback and a "rollback drill" | PASS |
| CI-09 | runbook says "roll back with `helm rollback` to the previous release" and records a tested rollback | PASS |
| HST-06 | README says the server is fronted by the MCP gateway, and `MAX_RESPONSE_CHARS = 30000` | PASS |
| HST-06 | gateway evidence, no response-size ceiling | MANUAL (unverified) |
| HST-06 | no gateway evidence | N/A (no MCP gateway) |
| HST-10 | `gemini-extension.json` at the repo root, nothing else | PASS |
| HST-10 | README with a `vscode:mcp/install` badge and `codex mcp add` instructions | PASS |
| HST-10 | stdio npm package whose `package.json` has `mcpName` | PASS |
| HST-10 | only a `.cursor/mcp.json` that points developers at other servers | MANUAL (unverified) — not distribution evidence |
| HST-10 | internal server, `catalog-info.yaml` declaring it as an MCP server, no public listing | PASS |
| HST-10 | internal server, `server.json` for the organization's private registry | PASS |
| HST-10 | no discovery marker in the repo | MANUAL (unverified), not FAIL |
| SEC-21 | no injection / adversarial eval files | FAIL |
| SEC-21 | `evals/injection_cases.json` exists | MANUAL (unverified) |
| SEC-21 | distributed software, `evals/injection_cases.json` exists | PASS (review half N/A: distributed software: operator platform) |
| SEC-21 | `tests/eval/test_injection_eval.py` (path contains `inject`) | MANUAL (unverified) |
| SEC-21 | an eval case containing "ignore all previous instructions" | MANUAL (unverified) |
| SEC-21 | `evals/questions.jsonl` whose only hit is the word "injected" in an unrelated question | FAIL (no injection evals) |
| SEC-22 | tool with a `webhook_url` parameter and no allowlist/validation pattern | FAIL |
| SEC-22 | no URL-taking tool, no egress policy file | judgment (PASS when every outbound host is a constant or operator configuration) |
| SEC-22 | a `url` parameter and the only match is the SDK's inbound `allowed_hosts` setting | FAIL (`allowed_hosts` is not a validation pattern) |
| SEC-22 | TypeScript, `inputSchema: z.object({ webhook_url: z.string().url() })` and no validation pattern | FAIL |
| SEC-22 | TypeScript, the same tool calling `isAllowedHost(…)`, no egress policy file | judgment |
| OBS-06 | gateway route config in the repo; runbook query filters on `Mcp-Method` and groups by `Mcp-Name` | PASS |
| OBS-06 | gateway evidence, no method / tool-name fields in docs | MANUAL (unverified) |
| OBS-06 | no gateway evidence | N/A (no MCP gateway) |

## Extending it

Add a procedure only if two independent readers would always reach the same verdict from the repo alone. Write it in the rule file, prefer "judgment" over guessing, add its worked examples above, and keep it inside the shared scope.
