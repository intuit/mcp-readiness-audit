# CLI — MCP Client
Dimension: **MCP Client**.

Scope: the consuming side — the agent/app that discovers and calls MCP tools; server and client are two halves of one pattern.
**Applies when:** the repo consumes MCP servers (agent/client code present); otherwise entire dimension is N/A.

### CLI-01 · MUST · Interoperable remote connectivity — Streamable HTTP + HTTPS + OAuth 2.1/PKCE
**Check:** Client connects to remote MCP servers over Streamable HTTP + HTTPS, using OAuth 2.1 + PKCE for servers that implement MCP Authorization (the interoperable lowest common denominator across Claude, ChatGPT, Cursor, VS Code Copilot, etc.). Other spec-permitted authentication (an API key, an mTLS client certificate) sent to a server that uses that scheme is compliant. HTTPS is enforced — non-HTTPS remote URLs are rejected.
**Applies when:** the client connects to remote MCP servers. The OAuth 2.1 + PKCE half applies only to remote servers that implement MCP Authorization. N/A for a client that talks only to stdio servers (give the reason in the N/A note). Native remote-MCP support in 2026 spans Claude (all tiers, Desktop, Code), ChatGPT (Plus/Pro/Business/Enterprise via Developer Mode + Responses API), Grok (paid), Cursor, VS Code Copilot, Zed, Amazon Q, Kiro; Gemini is weakest — it needs the `mcp-remote` bridge and has limited OAuth.
**Detect (Python/FastMCP):** Grep client config / `MultiServerMCPClient` server maps for `"transport": "streamable_http"` and `https://` URLs; any `http://` remote server URL (non-localhost) → FAIL. For servers that implement MCP Authorization, look for OAuth 2.1/PKCE token acquisition (auth headers factory, OAuth client) rather than a static API key; an API key or client certificate supplied at runtime to a server whose documented scheme it is → PASS for that server.
**Detect (Java/Spring):** Grep MCP client beans / WebClient config for HTTPS base URLs and OAuth2 client registration (`spring.security.oauth2.client`) for OAuth-protected servers; plaintext `http://` remote endpoints or bearer tokens hardcoded in source → FAIL.
**Detect (TypeScript/Node):** Grep `StreamableHTTPClientTransport` URLs for `https://` and an `authProvider` (OAuth 2.1/PKCE) for OAuth-protected servers; plaintext `http://` remote endpoints or bearer tokens hardcoded in source → FAIL.
**Verifiability:** static

### CLI-02 · MUST · Capability discovery and graceful degradation via server/discover
**Check:** Client uses `server/discover` + advertised capabilities for version selection and graceful degradation; never assumes a client or server supports an extension. Tools are the universal surface; resources/prompts/apps/tasks are treated as progressive enhancement, not hard dependencies.
**Detect (Python/FastMCP):** Grep for discovery/capability handling (`server/discover`, capability checks before using resources/prompts). Hard, unguarded dependence on resources/prompts/apps/tasks (e.g. failing startup if a prompt is missing) → FAIL; guarded/optional use → PASS.
**Detect (Java/Spring):** Same pattern — capability negotiation before optional-feature use; unconditional resource/prompt consumption → FAIL.
**Verifiability:** static

### CLI-03 · SHOULD · Client security posture — confirm, show, validate, timeout, log
**Check:** Client implements the spec SHOULDs: prompt for user confirmation on sensitive operations; show tool inputs to the user before calling; validate results before passing to the model; implement timeouts on tool calls; log tool usage for audit.
**Detect (Python/FastMCP):** Grep agent loop for human-in-the-loop confirmation hooks (interrupt/approval on write tools), `timeout` params on tool invocation/HTTP clients, result validation, and audit logging of tool calls. Missing timeouts or no tool-usage logging → PARTIAL; none of the five present → FAIL.
**Detect (Java/Spring):** Timeout config on MCP/WebClient calls, audit log statements around tool invocation, confirmation gates for mutating tools.
**Verifiability:** static + manual (UX confirmation flows may live outside the repo)

### CLI-04 · MUST · Tool annotations are untrusted hints, never a security boundary
**Check:** Tool annotations (`readOnlyHint`, `destructiveHint`, …) are treated as UNTRUSTED hints for UX/governance only. No authorization or safety decision may rely on an annotation.
**Detect (Python/FastMCP):** Grep for `readOnlyHint`/`destructiveHint`/`annotations` in client code; if annotation values gate auth/permission logic (e.g. skip confirmation or skip authz because `readOnlyHint=True`) → FAIL. Annotations used only for display/routing → PASS.
**Detect (Java/Spring):** Same grep on annotation fields feeding security decisions → FAIL.
**Verifiability:** static

### CLI-05 · MUST NOT · No dependence on Sampling, Roots, Logging, or stateful sessions
**Check:** Client does not depend on Sampling, Roots, Logging, or stateful sessions — these are removed/deprecated or inconsistently supported across the ecosystem.
**Detect (Python/FastMCP):** Grep for `sampling`, `roots`, MCP `logging` capability usage, `Mcp-Session-Id`, session persistence between requests in client code → FAIL if the client requires them; optional/guarded use → PARTIAL.
**Detect (Java/Spring):** Same greps on the MCP client layer; session-scoped client state required for correctness → FAIL.
**Verifiability:** static

### CLI-06 · SHOULD · Uses a maintained MCP client library
**Check:** The consuming agent uses a maintained MCP client library — an official MCP SDK or an equivalent maintained library (e.g. langchain-mcp-adapters' `MultiServerMCPClient`) — to connect, discover tools and bind them to the LLM, rather than a hand-rolled protocol client.
**Detect (Python/FastMCP):** Grep `requirements.txt`/`pyproject.toml` and imports for the official `mcp` SDK client (`ClientSession`, `streamablehttp_client`, `stdio_client`), `fastmcp.Client`, or `langchain-mcp-adapters` / `MultiServerMCPClient` → PASS. Hand-rolled protocol client (raw JSON-RPC over HTTP/stdio) → PARTIAL, with the rationale (e.g. a missing SDK feature, a constrained runtime) in the note; never FAIL.
**Detect (Java/Spring):** the official MCP Java SDK client (`io.modelcontextprotocol.sdk`) or Spring AI's MCP client starter → PASS; hand-rolled protocol client → PARTIAL with rationale.
**Detect (TypeScript/Node, Go, Rust):** `@modelcontextprotocol/sdk` `Client`, `@langchain/mcp-adapters`, the official Go SDK (`github.com/modelcontextprotocol/go-sdk`) or `rmcp` client, or another maintained MCP client library → PASS; hand-rolled protocol client → PARTIAL with rationale.
**Verifiability:** static
**Refs:** MCP SDKs https://modelcontextprotocol.io/docs/sdk · https://github.com/langchain-ai/langchain-mcp-adapters

### CLI-07 · MUST · Dedicated bot/service identity for the agent — never borrowed human credentials
**Check:** An agent that acts under its own identity runs under a dedicated service / bot identity in its identity provider (an agent-identity profile where the provider offers one) — agents get their own accounts and never borrow a human's credentials. Downstream auth is minted server-side, not passed through (details owned by Security & Authorization dimension).
**Applies when:** the client is an autonomous or backend agent acting under its own identity (a scheduled job, a headless service, a bot). An interactive client (IDE plugin, CLI, desktop app) that acts for the signed-in user through user-delegated OAuth is compliant — the user's delegated token is the intended credential there, not a borrowed one; mark the rule N/A for such a client and say so in the note.
**Detect (Python/FastMCP):** Grep config/secrets for bot-account/service-account identity (agent-identity profile, service client credentials). Personal user tokens, hardcoded human credentials, or pass-through of the caller's token as the agent identity → FAIL.
**Detect (Java/Spring):** Same — `spring.security.oauth2.client` registration with a service/bot identity vs. user-delegated tokens used as the agent's own identity.
**Verifiability:** static + manual (verifying the account is actually a registered agent/bot identity requires an IAM lookup)
**Refs:** OWASP Non-Human Identity Top 10 https://owasp.org/www-project-non-human-identities-top-10/

> **CLI-08 (retired; ID not reused).** Scored under SRV: agent-guidance rules shipped with coding-agent-facing MCPs are owned by SRV-09 (it's a server-repo artifact; this dimension is usually N/A anyway). The same SHOULD appears in both the MCP Client and MCP Server dimensions; it is scored once, under SRV-09.

> **CLI-09 (retired; ID not reused).**

### CLI-10 · SHOULD · Keep bound tool count and description size modest for bridged/web clients
**Check:** Tool count and description size kept modest so clients with documented limits stay within them (e.g. VS Code: 128 tools per request; Gemini Enterprise: 100 enabled actions; see the client reference table in `hosting.md`); the server-side ≤20-tool ceiling and progressive-disclosure tiering directly help client-side selection accuracy (see the MCP Tools dimension: Tool Scope and tool tiering).
**Detect (Python/FastMCP):** Count tools bound to the LLM across all connected servers (e.g. `MultiServerMCPClient` server map × tool lists); a client binding a very large aggregate tool set with no tiering/filtering → PARTIAL, with note.
**Detect (Java/Spring):** Same — inspect tool registration/binding config for filtering or tier selection.
**Verifiability:** static

### CLI-11 · SHOULD · Multi-server tool isolation — namespacing, collision handling, definition pinning
**Check:** A client that connects to more than one MCP server keeps their tools apart: tool names are presented to the model namespaced by server; a name collision between servers is detected and surfaced, never resolved silently by "last one wins"; each server's tool definitions (name, description, schema) are recorded when approved, and a changed definition (`list_changed`, a new hash) is re-approved before use; one server's descriptions are not treated as instructions about another server's tools.
**Detect (all stacks):** the server map / tool-binding code — a per-server prefix or namespace on bound tool names (e.g. `tool_name_prefix`, `<server>__<tool>`), a duplicate-name check, a stored hash or snapshot of tool definitions compared on reconnect, an allowlist of tools per server. Tools from several servers merged into one flat list with no collision check → FAIL; namespacing without change detection → PARTIAL.
**Applies when:** the client connects to two or more MCP servers, or lets users add servers; N/A for a client bound to exactly one fixed server.
**Verifiability:** static
**Refs:** OWASP MCP Top 10 — MCP03 Tool Poisoning (tool shadowing, rug pull), MCP09 Shadow MCP Servers · MCP Tools — security considerations (clients treat tool annotations and descriptions as untrusted unless the server is trusted) · OWASP Top 10 for Agentic Applications — tool misuse

### CLI-12 · SHOULD · OAuth client obligations — resource indicator, token confinement, safe metadata fetch
**Check:** A client that runs the MCP authorization flow itself (a) sends the `resource` parameter naming the target MCP server on both the authorization and token requests; (b) sends an access token only to the server it was issued for — never to another MCP server or a URL taken from a tool result; (c) uses PKCE (S256) and verifies `state` (and `iss` where the authorization server supplies it) on the callback; (d) stores tokens in the platform's secure storage, not in plain config files or logs; (e) fetches authorization metadata only over HTTPS and refuses metadata URLs that resolve to loopback, private or link-local addresses unless the server itself is local.
**Detect (all stacks):** OAuth client code or SDK configuration — a `resource` parameter in the authorization and token requests; a token store keyed by server / issuer; PKCE and `state` handling; where tokens are written (keychain / credential manager vs a JSON file or log line); validation of discovered metadata URLs. One token reused across servers, a token written to a plain file or log, or metadata fetched over `http://` from a non-local host → FAIL.
**Applies when:** the client implements or configures the OAuth flow itself; N/A when authentication is fully delegated to a host application or gateway, or when the client only talks to stdio servers.
**Breaking-risk:** caution — authorization servers or MCP servers that accepted requests without a resource indicator may now issue differently scoped tokens.
**Verifiability:** static
**Refs:** MCP Authorization — client requirements (resource parameter per RFC 8707; token audience binding; PKCE) · MCP Security Best Practices — token passthrough, SSRF in authorization-metadata discovery · RFC 9700 · RFC 9207 · OWASP MCP Top 10 — MCP01 Token Mismanagement & Secret Exposure

---
**Skipped as cross-dimension (referenced here, owned elsewhere):**
- Server-side ≤20-tool ceiling and progressive-disclosure tiering → owned by **MCP Tools dimension** (see CLI-10 for the client-side aspect only).
- Server-side minting of downstream auth (token exchange details) → owned by **Security & Authorization dimension** (CLI-07 keeps only the agent-identity requirement).
- MCP registry publishing mechanics → covered in **CI/CD & Releases dimension** (CI-08).
