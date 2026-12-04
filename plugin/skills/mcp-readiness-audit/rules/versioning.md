# VER — Versioning & Compatibility

Dimension: **Versioning & Compatibility**.

> **VER-01 (retired — scored under SRV):** spec-revision pinning is SRV-01; `server/discover` implementation is SRV-04. Do not double-score. The pin-the-revision requirement also asks for a backward-compat path for older clients where feasible.

### VER-02 · MUST NOT · Depend on removed/deprecated protocol features (sessions, sampling, roots, logging)
**Check:** No dependence on removed/deprecated features: sessions, sampling, roots, logging. (Some older clients still assume sessions — test both directions.) Stateless server core itself is the MCP Server dimension's rule — this rule is only the "don't depend on removed spec features" half.
**Detect (Python/FastMCP):** Grep `Mcp-Session-Id`, `sampling/createMessage`, `roots/list`, `notifications/message` (MCP logging), and capability declarations advertising `sampling`/`roots`/`logging` → FAIL if the MCP path depends on any.
**Detect (Java/Spring):** Grep the same protocol strings plus session-scoped state on the MCP path; SDK feature flags enabling sampling/roots/logging capabilities → FAIL.
**Detect (TypeScript/Node):** Grep the same protocol strings plus SDK calls (`createMessage(`, `listRoots(`, `sendLoggingMessage(`) and a `sessionIdGenerator` that mints ids → FAIL.
**Breaking-risk:** caution — Removing sessions, sampling, roots or logging use changes behavior older clients may still rely on.
**Verifiability:** static

### VER-03 · SHOULD · Semver the tool surface with the broadened definition of "breaking"; changelog every tool change
**Check:** Semantic versioning (MAJOR.MINOR.PATCH) applies to the tool surface, where "breaking" includes: removing/renaming a tool or parameter; adding a required parameter; narrowing an enum or tightening validation; changing response shape or a field's meaning; and materially changing a description. Every tool change is changelogged.
**Detect (Python/FastMCP):** Semver `version` in `pyproject.toml` and/or FastMCP server version; `CHANGELOG.md` present and mentioning tool changes. Git history showing a removed/renamed tool or added required param without a MAJOR bump → FAIL; no changelog → PARTIAL.
**Detect (Java/Spring):** Semver in `pom.xml`/`build.gradle` + `CHANGELOG.md`; same history heuristic.
**Detect (TypeScript/Node):** Semver `version` in `package.json` and/or `new McpServer({ version })` + `CHANGELOG.md`; same history heuristic.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; PASS/FAIL outcomes are not re-judged):** 1) *Version:* a semver `MAJOR.MINOR.PATCH` in `[project] version` or `[tool.poetry] version` of `pyproject.toml`, in `setup.py` / `setup.cfg`, the project `<version>` of `pom.xml` (a `${revision}`-style property resolved from `<properties>` or `.mvn/maven.config` in the repo), `version` in `build.gradle` / `build.gradle.kts` or `gradle.properties`, `[package] version` in `Cargo.toml` (or `[workspace.package] version` when it says `version.workspace = true`), a `__version__` constant, or a Go line matching `^\s*(const|var)\s+[Vv]ersion\s*=\s*"v?\d+\.\d+\.\d+"`. 2) *Changelog:* a file whose name starts with `CHANGELOG` (case-insensitive) at the repo root or under `docs/`. 3) Neither found → **FAIL**. Exactly one found → **PARTIAL** (the other is the missing part). Both found → **PASS** if the changelog's newest version heading — the first heading in the file that contains a semver `MAJOR.MINOR.PATCH`; headings such as `[Unreleased]` carry none and are skipped — equals the declared version AND the changelog text mentions `tool` (case-insensitive); otherwise **PARTIAL**. 4) *Exception — history:* this procedure does not read git history. An auditor may downgrade a PASS/PARTIAL to FAIL only by citing a commit range in the audited ref that removes or renames a tool, or adds a required parameter, without a MAJOR bump (record that finding as `source: "judgment"`). (TypeScript/Node) The top-level `version` of the `package.json` that declares the MCP SDK dependency also counts as a version in step 1.
**Verifiability:** static

> **VER-04 (retired — scored under EVAL):** "any description change is a functional change → re-run the eval suite" is owned by EVAL-04 (MUST there). Best detection heuristic, for EVAL-04's use: CI path filters (e.g. `Jenkinsfile`, GitHub Actions workflow) triggering the eval suite on changes to tool-definition files; suite exists but not wired to description changes → PARTIAL.

### VER-05 · SHOULD · Published deprecation window, in-description notice, old tool kept working
**Check:** Lifecycle Active → Deprecated → Removed, with a published deprecation window between deprecation and earliest removal (12 months recommended; a shorter window that is published and followed is compliant); the description says it (`[DEPRECATED — use search_issues_v2. Removed after 2027-06-01.]`); the old tool keeps working for the whole published window; the deprecation policy stating the window, with breaking-change comms, is published. What is scored is whether the server follows its own published window, not the window's length.
**Detect (both stacks):** Grep `[DEPRECATED` in tool descriptions — deprecated tools without a successor name + removal date → PARTIAL. Deprecation policy doc in-repo (README/docs/CHANGELOG) stating a window → PASS half; no published window → PARTIAL (policy missing), and removal timing is reported as an informational note against the 12-month recommendation, not as FAIL. Git history: tool deleted sooner after its deprecation marker appeared than the published window allows → FAIL. Comms evidence → evidence needed.
**Breaking-risk:** caution — Adding deprecation notices edits tool descriptions, which can change how models select tools.
**Verifiability:** static + manual

### VER-06 · SHOULD · New name over in-place mutation; version-isolate during migration; flag-gate response-shape changes
**Check:** Prefer a new tool name (`search_issues_v2`) over mutating a schema in place, and isolate API versions as SEPARATE tool definitions during a migration (not a single tool with a version switch), retiring the old tool when done. Response-shape changes SHOULD be flag-gated server-side (run both shapes, cut over once evals confirm — e.g. a `RESPONSE_SHAPE_V2` flag); that is a server-side switch, not a client-visible version parameter on a tool (which stays FAIL).
**Detect (both stacks):** A tool parameter acting as an API-version switch (enum/param named `version`, `api_version`, `v`) selecting between behaviors → FAIL. Git history showing an existing tool's schema/behavior rewritten in place across a migration instead of a `_v2` sibling → FAIL; `_v2` sibling with old tool retained → PASS. A response-shape change shipped in place with neither a flag nor a `_v2` sibling → PARTIAL.
**Renaming an existing tool (migration path):** (1) add the new name next to the old one in the same release — both callable, never rename in place; (2) mark the old name deprecated in its description (`[DEPRECATED …]` pointing to the new name — see VER-05; a description change re-triggers the evals, EVAL-04); (3) record it in `CHANGELOG.md` and bump the minor version (VER-03); (4) update everything keyed on tool names — ACL/tier maps, gateway per-`Mcp-Name` metering and throttling, dashboards/alerts, eval suites, agent prompts/skills; (5) keep audit continuity — log old and new names under one canonical tool id; (6) watch old-name usage via audit events or gateway metrics; (7) retire the old name only after the published deprecation window (VER-05; 12 months recommended) has passed and its usage is effectively zero — until then keep it callable, and stop listing it in `tools/list` earlier if duplicate definitions cost too much context. Not a scored check on its own; it is the reference path for NAM-05 renames.
**Verifiability:** static

### VER-07 · SHOULD · Emit `notifications/tools/list_changed` and declare the `listChanged` capability on tool-list changes
**Check:** When the tool list changes (lifecycle transitions, additions/removals), the server emits `notifications/tools/list_changed` and declares the `listChanged` capability.
**Detect (Python/FastMCP):** Grep `list_changed` / `listChanged` in server code and capability declarations; FastMCP notification emission on dynamic tool changes. Dynamic tool surface with no `list_changed` anywhere → FAIL; fully static tool set → PASS (nothing to emit) but capability declaration still checked.
**Detect (Java/Spring):** Grep `listChanged` in SDK server capabilities builder and notification send sites; same mapping.
**Detect (TypeScript/Node):** Grep `listChanged` and `sendToolListChanged(`; same mapping.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; PASS/FAIL outcomes are not re-judged):** **PASS** if `list_changed`, `listChanged` or `ListChanged` (Go), or `WithToolCapabilities(true)` (mark3labs/mcp-go), appears in non-test, non-documentation source (an emission site or a capability declaration). Otherwise **MANUAL (unverified)**: whether the tool list is static at runtime, and which capabilities the server declares, cannot be shown from the repo — ask for the `initialize` / `server/discover` output showing `tools.listChanged`. (A tool list that varies per caller or ramp is judged under VER-09 / VER-10.)
**Verifiability:** static

### VER-08 · SHOULD · Cross-platform lowest common denominator: core in TOOLS, extensions gated on advertised capabilities
**Check:** Works across the major MCP clients (e.g. Claude, ChatGPT, Gemini, Grok) on the transports it ships; a remote server does so over Streamable HTTP + HTTPS with the spec's authorization flow where it requires auth. Whether the endpoint meets each target client's transport, reachability and auth requirements is scored under HST-11; this rule scores tools-first design and capability gating. Core functionality lives in TOOLS (universally supported); resources/prompts/apps/tasks are progressive enhancement gated on advertised capabilities — never assume a client supports an extension; degrade gracefully. some clients need a bridge (e.g. `mcp-remote`) — keep tool count and description size modest.
**Detect (Python/FastMCP):** Core features implemented as resources/prompts only (no tool equivalent) → FAIL; use of resources/prompts/tasks without checking client-advertised capabilities → PARTIAL. Static size heuristics: very large tool count or very long descriptions → PARTIAL flag.
**Detect (Java/Spring):** Same: capability-gated use of non-tool primitives; core paths must be tools. Actual behavior on each client platform → evidence needed.
**Verifiability:** static + manual

### VER-09 · MUST NOT · Bump the version for flag-driven tool-visibility differences
**Check:** Feature-flag-driven tool visibility is a compatibility event, NOT a version change (the framing is SHOULD, the prohibition is MUST NOT): when an access gate filters tools out of `tools/list` per caller, the SAME server version legitimately advertises different tool sets to different callers — this is expected and MUST NOT be "fixed" by bumping the version.
**Applies when:** The server filters tools out of `tools/list` per caller — behind feature flags / access ramps (see Feature Flags dimension) **or** by an AuthZ policy (per-tool grants, e.g. a tool-ACL middleware). An AuthZ-scoped `tools/list` IS an access gate for this rule. Else N/A.
**Detect (both stacks):** Locate flag-based filtering of `tools/list`; then check changelog/git history for version bumps whose only content is ramp/visibility changes → FAIL if found; no such bumps → PASS.
**Verifiability:** static

### VER-10 · MUST · Emit `list_changed` on mid-session ramp-state change; gated tools still get the full lifecycle
**Check:** When a caller's ramp state (or, for AuthZ-scoped visibility, the caller's grants) changes while a client is subscribed, the server MUST emit `notifications/tools/list_changed` (with `listChanged` declared) so the client re-lists; and a gated tool's removal/rename still follows the full VER-05 lifecycle (the server's published deprecation window; 12 months recommended) for the callers who can see it — a ramp is not a deprecation.
**Applies when:** Per-caller tool visibility is in use — flag/ramp-gated or AuthZ-policy-scoped (see VER-09). Else N/A.
**Gateway-fronted servers:** under MCP 2026-07-28 a server delivers `notifications/tools/list_changed` only on a `subscriptions/listen` stream the client opens (an SSE stream on HTTP). A server fronted by an MCP gateway that does not support streaming cannot hold that stream (VER-11; SRV-03), so for it the emission test is **MANUAL (unverified)** — ask how clients learn that the visible tool set changed (for example TOOL-22 `ttlMs` / `cacheScope` re-listing); do not FAIL solely for the absence of `list_changed`. A server not fronted by such a gateway that supports `subscriptions/listen` is tested normally. The gated-tool lifecycle test below still applies.
**Detect (Python/FastMCP):** In the flag-evaluation path (or the AuthZ-policy evaluation path, for AuthZ-scoped visibility), look for a `list_changed` notification triggered on ramp/flag re-evaluation → missing = FAIL. Gated tools removed without the VER-05 lifecycle markers, or sooner than the server's published deprecation window allows → FAIL.
**Detect (Java/Spring):** Same greps around the flag/access-gate component and notification sender.
**Verifiability:** static

### VER-11 · MUST · Fit the MCP gateway transport envelope: `application/json`, ≤ payload limit, no WebSockets/streaming, client-owned retries
**Applies when:** Server is fronted by an MCP gateway that accepts only JSON, enforces a request payload limit, does not support streaming and does not retry (the envelope below). Else N/A.
**Check:** Requests must be `Content-Type: application/json` (a JSON-only gateway rejects other content types) and within whatever payload limit the gateway enforces (the limit and any per-host overrides are the gateway owner's decision); WebSockets/streaming are not supported (aligns with stateless HTTP); there is no gateway-side retry — retry is the client's responsibility.
**Detect (Python/FastMCP):** Grep `websocket`, SSE/streaming-only response paths on the MCP route → FAIL if core functionality depends on them; `json_response=True` / plain-JSON Streamable HTTP → PASS. Tools whose schemas invite request payloads above the gateway's documented limit (large blob/base64 params) → PARTIAL. Server-side assumptions of gateway retry (comments/config) → PARTIAL.
**Detect (Java/Spring):** Grep WebSocket starters/`spring-websocket`, SSE emitters on the MCP path → FAIL; JSON-only transport config → PASS; same payload-size heuristic.
**Detect (TypeScript/Node):** `enableJsonResponse: true` / `responseMode: "json"` → PASS; WebSocket or SSE-only responses on the MCP path → FAIL; same payload-size heuristic.
**Breaking-risk:** caution — Enforcing JSON content type and the gateway payload limit may reject or truncate requests and responses accepted today.
**Verifiability:** static

---

**Cross-dimension references (not duplicated here):**
- "Stateless — no session/handshake" server core: owned by the **MCP Server** dimension (SRV-02); VER-02 only covers non-dependence on the removed spec features.
- Flag/access-gate mechanics themselves (how tools are ramped and filtered): owned by the **Feature Flags** dimension; VER-09/VER-10 cover only the versioning/compatibility obligations.
- Eval suite content and thresholds for the description-change re-run (EVAL-04): owned by the **MCP Eval** dimension.
