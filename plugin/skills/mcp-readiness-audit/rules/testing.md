# TST — Local Testing
Dimension: **Local Testing**.

No single unified MCP test harness exists — testing is a staged, partly manual sequence a team walks through, not one push-button pipeline; this dimension covers the local/interactive stage.

Scope note: this dimension covers MCP Inspector → unit → integration and the local/interactive loop only. Evals live in the MCP Eval dimension (EVAL-*); staging / pre-production and external-entry-point release gates live in the CI/CD & Releases dimension.

### TST-01 · MUST · MCP Inspector manual baseline before deeper testing
**Check:** MCP Inspector run first (manual) to confirm discovery, transport, tool I/O, and schema rendering — the "what does normal look like" baseline. Run via `npx @modelcontextprotocol/inspector` (or pointed at the remote URL).
**Detect (Python/FastMCP):** Grep README/docs/Makefile/package scripts for `@modelcontextprotocol/inspector` or `mcp inspector`; a documented Inspector step in the repo's local-testing instructions → PASS evidence. No mention anywhere → MANUAL/unverified (a manual step that may be done but undocumented: list where you searched — README, docs, Makefile, package scripts — and ask for a documented Inspector step or owner confirmation).
**Detect (Java/Spring):** Same — grep README/runbook/Makefile for `inspector`. Absence of any documented Inspector workflow → MANUAL/unverified (same evidence request).
**Verifiability:** manual (static evidence only via docs/scripts)
**Refs:** https://modelcontextprotocol.io/docs/tools/inspector

### TST-02 · MUST · Unit tests per tool: logic, schema validation, error paths
**Check:** Every tool has unit tests covering its logic, input/output schema validation, and error paths.
**Detect (Python/FastMCP):** `tests/` dir with pytest files (`test_*.py`), `conftest.py`; per-tool test modules roughly matching tool names; tests asserting validation errors (e.g. `pytest.raises`, invalid-payload cases). Tests exist but not wired into CI (no pytest step in the CI pipeline definition, e.g. `Jenkinsfile`, GitHub Actions workflow) → PARTIAL. No unit tests → FAIL.
**Detect (Java/Spring):** `src/test/java` with JUnit tests per tool/handler class; assertions on schema/bean validation and exception paths. Present but not run in CI → PARTIAL.
**Detect (TypeScript/Node):** `*.test.ts` files (vitest/jest) per tool/handler; assertions on schema validation and error paths. Present but not run in CI → PARTIAL.
**Verifiability:** static (test presence and structure) + manual (semantic correctness — a 200 response shows only that the call completed, not that its result is right; a test asserting a 200 response does not prove the response content is correct — semantic correctness requires manual review)

### TST-03 · MUST · Integration tests: real transport, auth, downstream calls
**Check:** Integration tests exercise a real MCP transport — stdio or HTTP, whichever the server ships (each shipped transport where it ships both) — and downstream calls, not just in-process tool functions. Where the server has auth, the tests exercise it. A stdio-only server is not PARTIAL or FAIL for lacking an HTTP endpoint test, and a server with no auth is not marked down for untested auth.
**Detect (Python/FastMCP):** `tests/integration/` or markers (`@pytest.mark.integration`); for HTTP, tests that start the ASGI app (httpx `AsyncClient`/TestClient against the MCP route) and post JSON-RPC `tools/call`; for stdio, tests that launch the server as a subprocess through an SDK client (e.g. `stdio_client` + `ClientSession`) and call `tools/call`; mocked or sandbox downstream clients (with auth headers where the server has auth). Suite exists but excluded from CI → PARTIAL.
**Detect (Java/Spring):** `@SpringBootTest(webEnvironment=RANDOM_PORT)` / MockMvc / WireMock-based tests hitting the MCP endpoint over HTTP (with auth where the server has auth), or stdio client-transport tests that launch the server process. Present but not in CI → PARTIAL.
**Detect (TypeScript/Node):** tests calling JSON-RPC `tools/call` over the shipped transport — the HTTP MCP endpoint (e.g. `StreamableHTTPClientTransport`, supertest; with auth where the server has auth) or a spawned stdio server (e.g. `StdioClientTransport`). Present but not in CI → PARTIAL.
**Verifiability:** static (structure and CI wiring) + manual (whether tests cover meaningful semantic behaviors, not just transport-layer success)

### TST-04 · SHOULD · Validate the raw MCP JSON-RPC surface directly
**Check:** The raw JSON-RPC surface (`tools/list`, `tools/call`) is validated directly, without an LLM: with curl against the locally running HTTP service (e.g. `uvicorn app.server:app --reload` for a Python ASGI app), or, for a stdio server, with a smoke script that writes JSON-RPC messages to the server process's stdin. Where the server accepts stringified JSON arguments (a tool argument sent as a JSON string that the server parses), that string-encoded form is covered as well as the object form.
**Detect (Python/FastMCP):** Grep repo for curl examples or smoke scripts (HTTP, or JSON-RPC piped to a stdio process) hitting `tools/list` and `tools/call` (README, `scripts/`, Makefile targets). Where the server accepts stringified JSON arguments, look for test cases feeding arguments as a JSON string as well as a JSON object; accepted but not covered → PARTIAL. A server that accepts only object-encoded arguments is not marked down for the string form.
**Detect (Java/Spring):** Same — curl smoke scripts or HTTP-client test files (`.http`, Postman collection) exercising `tools/list`/`tools/call`, and the string-encoded form where the server accepts it.
**Verifiability:** static + manual

### TST-05 · SHOULD · In-editor interactive testing against the local endpoint
**Check:** An IDE or MCP client (e.g. Cursor, Windsurf, VS Code, Claude Code, Claude Desktop) is pointed at the local endpoint for interactive testing, or runs the server as a local subprocess.
**Detect (Python/FastMCP):** Presence of local MCP client config committed or documented: `.cursor/mcp.json`, `.windsurf/` config, `.vscode/mcp.json`, `.mcp.json`, or README instructions referencing the local port. No local-client config or docs → PARTIAL (interactive step may be ad hoc).
**Detect (Java/Spring):** Same config/doc presence check.
**Verifiability:** manual (static evidence only via committed config/docs)

> **TST-06 (retired; ID not reused).** Deterministic tool-call checks without an LLM are covered by TST-02 and TST-03; LLM-driven tool selection is covered by the MCP Eval dimension.

---
Cross-dimension references (do NOT duplicate here):
- Evals ("does the LLM pick the right tool?") — owned by the **MCP Eval** dimension (EVAL-* rules); poor descriptions cause many misrouted calls, the layer Inspector cannot cover.
- Pre-release stages (feature branch → deploy to a shared staging / pre-production environment as a hard gate → test against the deployed endpoint) and validation through the external entry point for external clients plus registration-manifest sync — release gates owned by the **CI/CD & Releases** dimension.
- Semantic correctness beyond a 200 response (a successful call that returns a wrong or malformed result) — tracked in the **CI/CD & Releases** and **MCP Eval** dimensions.
