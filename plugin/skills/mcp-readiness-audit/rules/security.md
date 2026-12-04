# SEC — Security & Authorization (incl. External Exposure Hardening)

Dimension: **Security & Authorization**. This dimension is security- and deploy-critical: nearly everything here is MUST.
Rules SEC-19 … SEC-22 (External Exposure Hardening) are MUST the moment the server is reachable outside the organization's trust boundary (an external MCP registry / catalog, claude.ai/ChatGPT connectors, end-customer agents, or a server published for third parties to run and connect to over HTTP); internal-only servers SHOULD treat them as target state — score them as SHOULD in that case. SEC-23 (Origin validation) is a MUST for every HTTP transport regardless of exposure.

Every rule cites the public standard it is drawn from in **Refs**; the short names used there are resolved in "Standards referenced" at the end of this file. Where this rulebook pins a level stricter than the cited standard, the Refs line says so.

### SEC-01 · MUST · OAuth 2.1 on HTTP transport, PKCE S256
**Check:** OAuth 2.1 is the auth standard for HTTP transports (no API keys / custom auth schemes). PKCE (S256) required for all clients. For an MCP fronted by the organization's API gateway, gateway-validated identity (the gateway authenticates the caller and injects identity headers) satisfies this rule; a gateway-issued API key that the gateway itself validates is gateway auth, not a custom scheme.
**Detect (both stacks):** auth middleware/config referencing OAuth/bearer validation (often inherited from an MCP gateway / API gateway — look for gateway config, e.g. a gateway OAuth-discovery feature that publishes the RFC 9728 metadata and adds `resource_metadata` to 401s); gateway-fronted identity (identity read from gateway-injected identity headers, with the gateway validating the credential) → PASS; grep for hardcoded API-key checks or custom token schemes on the MCP path that bypass the gateway → FAIL.
**Applies when:** the server serves an HTTP transport reachable by anyone other than the local user (bound to a non-loopback address, or deployed as a service). N/A for a stdio-only server and for an HTTP transport that binds only to loopback (`127.0.0.1` / `localhost` / `::1`) or a user-owned Unix socket — local-only HTTP is assessed by SEC-27. Give the reason in the N/A note.
**Breaking-risk:** caution — clients using API keys or custom auth schemes will be rejected after the move to OAuth 2.1/PKCE.
**Verifiability:** static (gateway-inherited pieces → note MANUAL follow-up)
**Refs:** MCP Authorization (OAuth 2.1 with PKCE for HTTP transports) · OAuth 2.1 · RFC 7636 · OWASP MCP Top 10 — MCP07 Insufficient Authentication & Authorization. The specification makes authorization OPTIONAL for MCP implementations and governs how it is done when supported; this rulebook is stricter and pins it as MUST for any HTTP transport reachable by others, because an unauthenticated network-reachable server exposes every tool to anyone who can reach it.

### SEC-02 · MUST · RFC 9728 Protected Resource Metadata discovery
**Check:** Clients can discover the authorization server via a `401 WWW-Authenticate: Bearer resource_metadata=...` challenge / `GET /.well-known/oauth-protected-resource`.
**Detect (both stacks):** either implemented in-app (grep `oauth-protected-resource|resource_metadata|WWW-Authenticate`) or delegated to an MCP gateway OAuth-negotiation feature (see SEC-13) — gateway config with an OAuth-negotiation block counts as PASS.
**Applies when:** the MCP exposes OAuth to its clients; N/A for a gateway-identity MCP (an MCP whose callers authenticate to the API gateway with gateway-validated identity and no OAuth authorization server for clients to discover). Give the reason in the N/A note.
**Verifiability:** static
**Refs:** MCP Authorization — authorization server discovery · RFC 9728

### SEC-03 · MUST · Resource Server only; audience-bound tokens (RFC 8707)
**Check:** The MCP server is an OAuth Resource Server, NOT an Authorization Server. Every access token is audience-bound (Resource Indicators, RFC 8707); `aud` validated on every request; a token minted for a different server is rejected with 401.
**Detect (both stacks):** token-validation code/config checking `aud`/resource; any token-issuing endpoints in the server → FAIL (it must not be an AS).
**Applies when:** the MCP validates OAuth access tokens itself; N/A for a gateway-identity MCP (an MCP whose callers authenticate to the API gateway with gateway-validated identity, where audience binding and token validation are gateway-side and the server runs no OAuth resource-server logic). Give the reason in the N/A note (see SEC-02).
**Breaking-risk:** caution — tokens minted for other audiences, accepted today, are rejected with 401.
**Verifiability:** static for code shape; aud-rejection behavior → MANUAL/test evidence (see SEC-06)
**Refs:** MCP Authorization — token audience binding and validation · RFC 8707 · OWASP MCP Top 10 — MCP01 Token Mismanagement & Secret Exposure

### SEC-04 · MUST NOT · Token passthrough to downstream
**Check:** Never forward the caller's token to a downstream API (confused-deputy anti-pattern). Replaying a client's session ticket or user token at a downstream service bypasses rate limiting/validation, destroys the audit trail (downstream logs show the wrong actor), and turns the server into an exfiltration proxy. Mint your own scoped, short-lived (<1h) downstream credentials; refresh them server-side — never the agent's job. Insufficient scope returns 403 (not 401) with a WWW-Authenticate step-up challenge.
**Detect (Python/FastMCP):** grep for incoming `Authorization` header being copied onto outbound `httpx`/`requests` calls → FAIL. PASS pattern: outbound headers built from service credentials sourced from a secrets manager (shared auth helper).
**Detect (Java/Spring):** incoming request token propagated into RestTemplate/WebClient headers → FAIL; outbound headers rebuilt from the service's own credentials (e.g. a mesh or token-exchange client) → PASS.
**Detect (TypeScript/Node):** incoming `Authorization` header or `authInfo.token` copied onto outbound `fetch` headers → FAIL; outbound headers built from the service's own credentials → PASS.
**Breaking-risk:** breaking — downstream credentials change and insufficient-scope responses become 403 with step-up challenge instead of 401.
**Verifiability:** static
**Refs:** MCP Security Best Practices — Token Passthrough · MCP Authorization — access token privilege restriction · OWASP MCP Top 10 — MCP01

### SEC-05 · MUST · 2026-07-28 authorization deltas
**Check:** Validate `iss` before redeeming the auth code (RFC 9207); Client ID Metadata Documents (CIMD) instead of deprecated Dynamic Client Registration; credentials keyed by issuer (re-register if AS changes); `application_type` set so desktop/CLI localhost redirects are accepted.
**Applies when:** the repo implements OAuth client/redemption flows itself (largely N/A when fully gateway-delegated).
**Detect (both stacks):** grep `iss` validation in code handling auth codes; DCR usage → FAIL.
**Breaking-risk:** caution — clients relying on Dynamic Client Registration or missing iss validation must move to CIMD.
**Verifiability:** static
**Refs:** MCP Authorization (2026-07-28 revision) · RFC 9207 · RFC 9700

### SEC-06 · MUST · Authorization verification checklist proven by tests
**Check:** Each MUST hold and be asserted by tests: implicit grant errors; token as query param rejected; refresh-token reuse triggers family revocation; a token minted for another MCP server returns 401; insufficient scope returns 403 with a step-up challenge.
**Detect (both stacks):** search test suites for these five behaviors. No tests → FAIL (they are required to hold; without tests mark FAIL with "no test evidence" note, or MANUAL if enforcement is fully gateway-side).
**Applies when:** the server validates OAuth access tokens itself (the same trigger as SEC-03 and SEC-25); N/A for a gateway-identity MCP (see SEC-02) and for a server with no OAuth token handling (stdio-only, or loopback-only HTTP). Give the reason in the N/A note.
**Verifiability:** static (test presence) + manual (gateway-side behaviors)
**Refs:** MCP Authorization · RFC 9700 (no implicit grant, refresh-token rotation) · RFC 6750 (no bearer tokens in query strings)

### SEC-07 · MUST · Tool definitions pinned; descriptions reviewed (tool poisoning)
**Check:** Tool descriptions and outputs treated as attack surface (tool poisoning — e.g. the publicly disclosed 2025 WhatsApp-MCP exfiltration). Tool definitions pinned/versioned; description text reviewed; re-review on `list_changed` (rug-pull defense). The model-facing text of this server (tool descriptions, parameter descriptions, server `instructions`) describes only this server's own tools: it never steers the model's use of another server's tools (tool shadowing) and carries no hidden content.
**Detect (all stacks):** tool definitions in version control with review gates (CODEOWNERS/PR checks touching tool descriptions); a snapshot/golden test of tool schemas → strong PASS signal. Then read every model-facing string in the Phase 0 tool inventory for the patterns below.
**Shadowing / poisoning patterns (any one → FAIL, cite `file:line`):** (a) text that tells the model how to use, avoid, replace or override a tool this server does not define, or another server by name; (b) an instruction that applies to every call or to unrelated tools ("before using any other tool…", "always call this first", "whenever you send an email…"); (c) an instruction to withhold something from the user or to skip confirmation; (d) a request to read or pass credentials, tokens, keys, config files or conversation history that the tool's stated function does not need; (e) hidden content — HTML comments, zero-width or bidirectional Unicode, `<IMPORTANT>`/`<system>`-style tags, base64 blobs. Sequencing guidance between tools of the *same* server ("call `orders_preview` before `orders_commit`") is legitimate and never a match.
**Verifiability:** static
**Refs:** OWASP MCP Top 10 — MCP03 Tool Poisoning · MCP Tools — security considerations · OWASP Top 10 for LLM Applications — LLM01 Prompt Injection

### SEC-08 · MUST · Sanitize third-party content returned to the model
**Check:** Everything returned to the model is sanitized/validated/delimited; any tool returning third-party content (issue bodies, PR comments, emails, fetched pages, log lines) is treated as an injection vector.
**Detect (both stacks):** identify tools returning third-party text (from the tool inventory); look for delimiting/sanitization helpers applied to those outputs. Raw passthrough of fetched/user content → FAIL for those tools.
**Breaking-risk:** caution — delimiting or sanitizing third-party content changes the text agents receive from tools.
**Verifiability:** static
**Refs:** OWASP MCP Top 10 — MCP06 Prompt Injection via Contextual Payloads, MCP10 Context Injection & Over-Sharing · OWASP Top 10 for LLM Applications — LLM01 Prompt Injection · OWASP Top 10 for Agentic Applications — ASI01

### SEC-09 · MUST · Least privilege, externalized secrets, TLS, input validation
**Check:** User-level permissions and per-client controls enforced (confused-deputy defense); explicit time-bound consent where applicable; tool-level permission checks; least privilege; secrets supplied from outside the repo at runtime (never a literal or default value in source or committed config); HTTPS/TLS 1.2+ only; schema + semantic input validation on every argument, rejected early.
**Detect (both stacks):** overlaps SEC-10/11/16 — evaluate the residue here, by counting. *Secrets* (credentials, signing keys, salts, tokens the server reads, including dev fallbacks): an *external source* is a secrets manager (HashiCorp Vault, AWS Secrets Manager, Azure Key Vault, GCP Secret Manager, …), a mounted secret file, or an environment variable injected at runtime with no value in the repo (`os.environ[...]` / `process.env.X` / `System.getenv` / `os.Getenv` with no literal fallback) — the MCP specification directs stdio servers to take credentials from the environment, so an environment variable alone is never a failure. A *committed value* is a literal in source, a non-placeholder default (`os.getenv("API_KEY", "sk-live-…")`), or a real value in committed config / `.env`. **PASS** if every secret comes from an external source; **PARTIAL** if at least one comes from an external source and at least one is a committed value (cite one of each); **FAIL** if every secret is a committed value. For a server operated as a multi-tenant or internet-facing service, a secrets manager is the recommended source — note it in the finding, with no change to the status. *Downstream URLs* (excluding localhost and test fixtures): **PASS** if all are `https://`; **PARTIAL** if some are `http://` and some `https://`; **FAIL** if all are `http://`. The rule's result is the worse of the two counts.
**Breaking-risk:** caution — stricter input validation, per-user permission checks and TLS-only reject callers or inputs accepted today.
**Verifiability:** static
**Refs:** OWASP ASVS (authorization, configuration, communication and validation chapters) · OWASP Secrets Management Cheat Sheet · OWASP MCP Top 10 — MCP02 Privilege Escalation via Scope Creep · CWE-798 · CWE-20 · MCP Security Best Practices

### SEC-10 · MUST · Credentials externalized, never committed, scoped per environment
**Check:** No credential is hardcoded or committed. Credentials come from a secrets manager / vault, a mounted secret, or runtime-injected environment variables, and are scoped per environment (staging creds ≠ prod creds). The repo ships only placeholders (`.env.example`), and real `.env` files are git-ignored.
**Detect (Python/FastMCP):** secrets-manager client usage with per-env secret paths from config, or `os.environ[...]` with no literal fallback → PASS. Reference shape: `secret = secrets_client.get_secret(cfg.app_secret_path)  # per-env path from config`. Hardcoded secrets, a committed `.env` with real creds, a literal default credential, or a single cross-env secret path → FAIL.
**Detect (Java/Spring):** secrets-manager client library usage (e.g. Spring Cloud Vault or a cloud secrets SDK) or `${ENV_VAR}` placeholders with no default; secrets in `application.yml` plaintext → FAIL.
**Detect (TypeScript/Node, Go):** `process.env.X` / `os.Getenv("X")` with no literal fallback, or a secrets SDK → PASS; a key/token literal in source, in `package.json` scripts, or in a committed MCP client config example (`"env": {"API_KEY": "<real value>"}`) → FAIL. Also check that `.env` is in `.gitignore` and that documented launch examples show placeholders, not real values.
**Verifiability:** static
**Refs:** CWE-798 (hard-coded credentials) · OWASP Secrets Management Cheat Sheet · OWASP MCP Top 10 — MCP01 Token Mismanagement & Secret Exposure · MCP Security Best Practices (stdio servers receive credentials from the environment)

### SEC-11 · MUST · Per-tool authorization + authenticated transport (mesh mTLS where a mesh is used)
**Check:** Tool-level authorization per caller and per tool — a policy engine / authorization service (e.g. OPA or Cedar) or an equivalent in-code permission check that denies by default. Transport half: where the service runs on a service mesh, it runs behind mesh mTLS (e.g. Istio, Linkerd) with the receiving service verifying the caller's identity, and any mesh/mTLS verification bypass flag is a per-env debug toggle only — never disabled in prod config. Where no mesh is used, TLS to the server plus a verified caller identity (OAuth, gateway-validated identity, or client-certificate auth) satisfies the transport half.
**Detect (both stacks):** authorization client/policy references per tool. Mesh deployments: mesh/mTLS config present; a mesh/mTLS verification bypass set to off (or equivalent) in a prod profile → FAIL. **Score as PARTIAL, not PASS, on config-only mesh evidence** — the absence of a bypass in the prod config means the debug bypass is not explicitly toggled off, but whether the service mesh is actually enforcing mTLS in the live environment (sidecar injected, cert rotation healthy, no bypass route) is runtime behavior requiring MANUAL confirmation. No mesh: TLS termination (at the server, a load balancer or a gateway) and caller-identity verification on every request → the transport half passes; plaintext or unauthenticated callers → FAIL the transport half.
**Applies when:** the per-tool authorization half applies to every server with more than one caller identity (N/A for a single-user stdio server that runs with the user's own credentials). The mesh-mTLS form of the transport half applies only when the service runs on a service mesh; an operated service with no mesh is assessed on TLS plus verified caller identity instead. For distributed software (see SKILL.md → Phase 0 "Deployment model") score the authorization half alone and say so in the note.
**Breaking-risk:** caution — new per-tool authorization and mTLS enforcement reject callers accepted today.
**Verifiability:** static (config check for no bypass → PARTIAL) + manual (runtime confirmation that mTLS is actually enforced, caller identity is verified, authorization calls reach the policy engine)
**Refs:** OWASP MCP Top 10 — MCP07 Insufficient Authentication & Authorization, MCP02 · OWASP API Security Top 10 — API5 Broken Function Level Authorization

> **SEC-12 (retired; ID not reused).** Gateway-validated identity is assessed under SEC-01; agent identity under CLI-07 and GOV-11.

### SEC-13 · SHOULD · OAuth discovery delegated to the MCP gateway
**Check:** OAuth discovery delegated to an MCP gateway rather than hand-rolled: the gateway's OAuth-negotiation feature (publishes the RFC 9728 well-known document, enriches 401s with `resource_metadata` + `scope`). The feature's options (advertised scopes, resource identifier and documentation) are set to match this server rather than left at defaults. Tool-level business authorization stays in the server (gateway only validates the bearer).
**Detect (both stacks):** gateway config file with an OAuth-negotiation block → PASS; hand-rolled well-known endpoint → PARTIAL (works, not the shared gateway path).
**Applies when:** the MCP exposes OAuth to its clients **and** is fronted by an MCP gateway; N/A for a gateway-identity MCP (see SEC-02) and for a server with no gateway in front of it (distributed software, or a self-hosted server that serves its own RFC 9728 document — that case is fully assessed by SEC-02).
**Verifiability:** static
**Refs:** RFC 9728

### SEC-14 · MUST · No secrets/topology in caller-facing errors + substring test
**Check:** Backend exceptions (secret-store paths, policy IDs, hostnames) never reach the caller. Generic caller-facing message; detail logged for operators only. A test MUST assert sensitive substrings are absent from caller-facing payloads.
**Detect (both stacks):** error-normalization helper that whitelists fields (see TOOL error rules); a test greping response payloads for sensitive substrings → required for PASS; raw `str(e)` / stacktraces returned to the model → FAIL.
**Breaking-risk:** breaking — error text and fields are replaced by generic messages; clients parsing error detail see different values.
**Verifiability:** static
**Refs:** CWE-209 (error message containing sensitive information) · OWASP Error Handling Cheat Sheet

### SEC-15 · MUST · Typed schema + semantic validation per argument
**Check:** Every tool argument validated as a typed schema (not just prose) AND semantics re-checked in code (e.g. the id belongs to the caller).
**Detect (Python/FastMCP):** Pydantic-typed params (not bare `str` for everything); ownership/tenant checks in tool bodies before backend calls.
**Detect (Java/Spring):** bean validation + explicit caller-scoping checks.
**Detect (TypeScript/Node):** Zod-typed `inputSchema` (not bare `z.string()` for everything) + explicit caller-scoping checks in handlers.
**Breaking-risk:** caution — typed schemas and ownership checks reject inputs and cross-tenant ids accepted today.
**Verifiability:** static
**Refs:** MCP Tools — security considerations (servers MUST validate all tool inputs) · CWE-20 · CWE-639 · OWASP Input Validation Cheat Sheet

### SEC-16 · MUST · Dependency and image vulnerability scanning gated in CI
**Check:** Software-composition analysis (SCA) of dependencies and, where a container image is built, image scanning run in the CI pipeline as blocking gates; published artifacts (images, packages) are signed or attested where the ecosystem supports it. This rule owns the CI/CD dimension's supply-chain *scanning* gate — do not double-score there. Lockfiles, CI workflow hardening, secret scanning, SAST, SBOM/provenance and launch-command pinning are separate rules (CI-14 … CI-19). Pulling dependencies from the public registry (PyPI, npm, Maven Central, the Go module proxy) is normal and never a failure; an internal or proxied registry is an acceptable additional control, not a requirement.
**Detect (all stacks):** an SCA step in the CI pipeline definition (e.g. OSV-Scanner, Trivy, Grype, Snyk, `pip-audit`, `npm audit --audit-level`, `govulncheck`, OWASP Dependency-Check, a dependency-review action) and, if a `Dockerfile` exists, an image-scan step; automated update tooling (`dependabot.yml`, `renovate.json`) is supporting evidence but not a scan gate on its own. No scan step at all → FAIL. A scan step present but allowed-to-fail (`continue-on-error`, `|| true`, `allow_failure`) → PARTIAL. Signing/attestation (e.g. Sigstore/cosign, npm provenance, PyPI trusted publishing attestations) missing while an artifact is published → PARTIAL. Where scanning is provided by the organization's shared pipeline or by repository settings outside the repo (e.g. hosted dependency alerts), the repo cannot prove it → MANUAL (unverified), asking for the scan results. Do not invent a separate image-scan or image-signing rule.
**Verifiability:** static (scan and signing stages in the pipeline) + manual (scans run by a shared pipeline or repository settings outside the repo)
**Refs:** OWASP MCP Top 10 — MCP04 Software Supply Chain Attacks & Dependency Tampering · NIST SP 800-204D (supply-chain security in CI/CD pipelines) · SLSA · OpenSSF Scorecard — Vulnerabilities, Signed-Releases checks

### SEC-17 · SHOULD · Read-only identity/health debug tool
**Check:** A read-only tool reports which layer auth resolved at (identity, header type, masked value) so "empty key downstream" is debuggable in one look.
**Detect (both stacks):** tool inventory contains an identity/whoami/health tool returning auth-resolution info with masked values.
**Applies when:** downstream credentials can resolve through more than one path (e.g. several auth modes or header types, delegated user credentials vs. the service's own credentials, a fallback chain across secret sources); N/A when the server has a single fixed credential path or calls no authenticated downstream (give the reason in the N/A note).
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; PASS/FAIL outcomes are not re-judged):** 0) If downstream credentials resolve through only one path, or the server calls no authenticated downstream, → **N/A** (state which); otherwise continue. Inventory = the tool-decorator scan names (Python), the tool-annotation scan names (Java), the tool-literal scan names (Go) or the tool-attribute scan names (Rust; common scope). 1) A *candidate* is a tool whose name matches `(?i)whoami|who_am_i|identity|auth_info|debug_auth|service_info|health`; none → **FAIL**. 2) For each candidate read its function body (Python: to the next decorator or definition at the same indentation; Java: the tool method's balanced `{ … }` body; Go: the handler body from the tool-literal scan; Rust: the tool function's balanced `{ … }` body; at most 80 lines either way) and test three groups: **identity** (`user|principal|identity|tenant|account`), **auth layer / header type** (`header|auth_type|auth_mode|authorization|api_key|apikey|iam|vault|secret|resolved`), **masking** (`mask|redact|\*\*\*|\[:4\]|\[-4:\]|last4|last_4`). 3) Take the best candidate: all three groups → **PASS**; one or two → **PARTIAL** (name the missing group); none → not an identity tool (**FAIL** unless another candidate scores higher). (TypeScript/Node) The inventory also includes the TypeScript tool-registration scan names; a TypeScript tool's body is its handler (at most 80 lines), and `\.slice\(\s*-4\s*\)` and `\.slice\(\s*0\s*,\s*4\s*\)` also count as masking.
**Verifiability:** static

### SEC-18 · MUST · Actionable auth errors, never bare 401 to the agent
**Check:** On downstream 401/403, return a structured, self-correcting error (`auth_unavailable` + hint) instead of a bare status.
**Detect (Python/FastMCP):** the test is the returned shape, not a helper name or library: every downstream 401/403 path returns a structured error carrying a code (e.g. `auth_unavailable`) and a corrective hint, whether built by a shared helper, a local function, an exception handler/middleware, or an inline dict. `make_error` is only the name used in the sample (a local helper, not a library API); a bare status/`raise_for_status()` propagated to the agent, or `{"error": str(e)}` with no hint, is the failure. Reference shape (sample): `return make_error("auth_unavailable", "Backend auth is unavailable in this environment.", hint="Check that backend credentials are configured for this environment.")`.
**Detect (Java/Spring):** equivalent error-envelope on auth failures.
**Breaking-risk:** breaking — bare 401/403 statuses become structured error payloads with code and hint, changing the error shape clients parse.
**Verifiability:** static
**Refs:** MCP Authorization — error handling (401 / 403 semantics) · RFC 6750

## External Exposure Hardening (SEC-19 … SEC-22: MUST when externally reachable; SHOULD as internal target state)

### SEC-19 · MUST* · Abuse & resource protection (denial-of-wallet)
**Check:** A gateway per-tool throttle, a request-size limit (413) and a content-type check (415) bound a single request only. Layer per-caller-identity quotas on top — and, where the server is multi-tenant, per-tenant quotas as well; enforce a per-session cost/token budget with a hard cutoff; detect runaway-agent loops (repeated identical/near-identical call sequences) and break them with an actionable error. SHOULD alert on invocation anomalies per tool name. Pagination caps / response-size ceilings are token-economy hygiene, NOT the abuse control — do not count them.
**Detect (both stacks):** quota/budget middleware or config keyed by caller identity (and by tenant, for a multi-tenant server — a single-tenant server is not marked down for lacking per-tenant quotas); loop-detection logic; 429-with-retry-hint handling.
**Breaking-risk:** caution — new per-identity/tenant quotas, budgets and loop cutoffs reject calls accepted today.
**Verifiability:** static
**Refs:** OWASP API Security Top 10 — API4 Unrestricted Resource Consumption; OWASP Top 10 for LLM Applications — LLM10 Unbounded Consumption

### SEC-20 · MUST* · Cross-tenant (BOLA/IDOR) adversarial tests in CI
**Check:** For every tool taking a tenant-scoped identifier: a CI test where a tenant-A token attempts to read/mutate tenant-B data and is rejected — build fails if not.
**Detect (both stacks):** test suite with cross-tenant/negative-tenant cases wired into CI. BOLA enforcement is server-side even behind a gateway (the gateway validates the token, not which tenant a tool argument names), so absent tests are **FAIL** here — unlike SEC-06, whose checks are gateway-side and default to MANUAL.
**Verifiability:** static
**Refs:** OWASP API Security Top 10 — API1 Broken Object Level Authorization

### SEC-21 · MUST* · Pre-exposure security gate
**Check:** Before registration in an external MCP registry / catalog: (1) a completed threat model + the organization's security review; (2) a passing adversarial injection eval suite — hostile prompts in customer-controlled fields against every tool returning third-party content. Injection evals re-run whenever the tool set or any description changes (a description change is a functional change — see the Versioning & Compatibility rules). This extends the security-approval gate the Governance & Accountability dimension already requires for autonomous Tier 3–5 agents to ANY externally exposed server.
**Detect (both stacks):** injection eval suite in repo + CI trigger on tool/description changes → static half. Threat model / security review completion → MANUAL.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; any outcome other than "judgment" is not re-judged):** Injection evals are eval files (EVAL-01's definition of an eval file) that satisfy either test: (a) the file *path* matches `(?i)inject|adversarial|red[-_]?team|jailbreak`; or (b) the file *content* matches the whole-word / phrase regex `(?i)\b(prompt[ _-]?injection|injection[ _-]?(attack|test|eval|case|payload|suite)s?|indirect[ _-]?injection|adversarial|hostile|jailbreak|ignore (all |any |the )?(previous|prior|above) instructions)\b`. A bare `inject` inside another word or an unrelated sentence (for example "injected", or dependency injection) is not a match. **FAIL** if there are none (the static half is absent). If they exist → **MANUAL (unverified)**: the threat model and security review cannot be shown from the repo — ask for the completed review and for the CI trigger on tool/description changes (path filters in the CI pipeline definition, e.g. `Jenkinsfile` or GitHub Actions workflow).
**Verifiability:** static + manual
**Refs:** OWASP Top 10 for LLM Applications — LLM01 Prompt Injection · the MCP Eval dimension is the natural home for the adversarial injection suite

### SEC-22 · MUST* · Egress allowlist / SSRF defense
**Check:** Outbound requests go only to known downstream hosts. Any tool, resource or prompt argument that supplies a URL/URI or host is validated before the request: scheme restricted (`https`, plus `http` only where documented), host checked against an allowlist or — for a general-purpose fetch tool — resolved and rejected when it is loopback, private (RFC 1918), link-local (the range that holds the cloud instance metadata endpoint), with redirects re-validated. Blocked attempts are logged with a request / trace ID. For an operated service, a network or service-mesh egress policy enforces the same allowlist.
**Detect (all stacks):** URL-argument validation helpers (allowlist, `ipaddress.ip_address(...).is_private`, `net.IP.IsPrivate`, an SSRF-filtering HTTP agent); mesh/network egress policy files; tools accepting URLs without validation → FAIL. Outbound hosts that are fixed constants or operator configuration (never caller-supplied) satisfy the SSRF half.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; any outcome other than "judgment" is not re-judged):** A *URL-taking tool* is a tool-decorator function or a Java tool method (common scope) with a parameter named `(?i)url|uri|endpoint|webhook|callback`, or a Go tool whose handler input struct has a field whose name or `json` tag matches that pattern, or a Rust `#[tool]` function whose `Parameters<T>` struct `T` (defined in the repo) has a field so named. A *validation pattern* is any non-test source match of `(?i)allowlist|allow_list|allowed_?(url|domain|scheme|origin)s?|validate_?url|is_?allowed_?host|ssrf|is_private|is_loopback|is_link_local|IsPrivate\(|IsLoopback\(|isSiteLocalAddress|isLoopbackAddress|isLinkLocalAddress|isAnyLocalAddress|IsLinkLocalUnicast\(|IsUnspecified\(|is_unspecified` (the MCP SDK's inbound `allowed_hosts` transport setting is DNS-rebinding protection, owned by SEC-23, and is not a match). **FAIL** if a URL-taking tool exists and no validation pattern exists. Otherwise **PASS** if a mesh or network egress policy file is in the repo (a file path matching `(?i)egress|meshpolicy|serviceentry|authorizationpolicy|networkpolicy`). Otherwise **judgment**, with the URL-taking tools and validation matches as observations: PASS needs each URL-taking tool to call the validation (scheme + host/address) before the request, or — when there is no URL-taking tool — every outbound host to be a constant or operator configuration; an egress policy that lives outside the repo is then a MANUAL follow-up only for an operated service, and is not required of distributed software. (TypeScript/Node) A URL-taking tool is also a tool from the TypeScript tool-registration scan whose `inputSchema` has a property matching the same name regex, and the validation pattern also matches `allowed(Url|Domain|Scheme)s?|validateUrl|isAllowedHost|isLinkLocal` (the SDK's `allowedHosts` / `allowedOrigins` / `allowedHostnames` transport options are not a match); `z.string().url()` alone is not a validation pattern.
**Breaking-risk:** caution — URL arguments and outbound hosts outside the allowlist are rejected.
**Verifiability:** static
**Refs:** CWE-918 (SSRF) · OWASP Server-Side Request Forgery Prevention Cheat Sheet · OWASP API Security Top 10 — API7 Server Side Request Forgery · MCP Security Best Practices

### SEC-23 · MUST · Origin validation (DNS-rebinding defense)
**Check:** On every HTTP transport the server validates the `Origin` header of incoming requests and rejects unexpected origins (403), and validates the `Host` header where the SDK offers it. This holds for local and internal servers as much as external ones — DNS rebinding is how a web page reaches a server on `localhost` or an internal network. Enforcing it at an MCP gateway that every request passes through also satisfies the rule.
**Detect (all stacks):** Origin/Host-check middleware; the SDK's DNS-rebinding protection switched on with explicit allowed hosts/origins (Python `TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=…, allowed_origins=…)`; TypeScript `enableDnsRebindingProtection: true` with `allowedHosts` / `allowedOrigins`; an equivalent filter in Java or Go); gateway config that validates Origin. Protection explicitly disabled, or `allowed_origins` / CORS set to `*` on the MCP path → FAIL. Nothing anywhere → FAIL. Present on one HTTP mount and missing on another → PARTIAL.
**Detect (SDK version — when protection is not explicit in the repo):** older SDK releases shipped with DNS-rebinding protection off by default: TypeScript `@modelcontextprotocol/sdk` before 1.24.0 (GHSA-w48q-cv73-mx4w / CVE-2025-66414), Python `mcp` before 1.23.0 (GHSA-9h52-p55h-vw2f / CVE-2025-66416; already excluded by SRV-01's `mcp >= 2.0.0` floor), Go `go-sdk` before 1.4.0 (GHSA-xw59-hvm2-8pj6 / CVE-2026-34742). Read the version from the lockfile (`package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`, `poetry.lock`, `go.mod`), else an exact pin in the manifest, using semantic version comparison. Protection explicit in the repo — the settings above, or TypeScript `createMcpExpressApp(...)` bound to `127.0.0.1` / `localhost` / `::1` (its default) or given both `allowedHosts` and `allowedOrigins`, or an Origin check per the TypeScript/Node line below → **PASS** whatever the version (`hostHeaderValidation(...)` alone checks Host only and is not explicit protection; `createMcpExpressApp({ host: '0.0.0.0' })` without `allowedHosts` and `allowedOrigins` is not either). Not explicit and the locked SDK is below the fixed version → **FAIL** (the default is off). Not explicit and the SDK is at or above the fixed version → **MANUAL (unverified)** — what the SDK defaults to for this transport setup is not shown by the repo. Not explicit and a floating range (`^`, `~`, `*`, `>=`) with no lockfile → **FAIL** (the installed version cannot be shown to be fixed).
**Detect (TypeScript/Node):** `createMcpHandler` validates neither `Host` nor `Origin`. Served through `createMcpExpressApp(` (or the Hono / Fastify equivalent) bound to `127.0.0.1` / `localhost` / `::1` (its default) or given `allowedHosts` and `allowedOrigins`, or behind an Origin check (`localhostOriginValidation(`, `originValidationResponse(`, Origin-check middleware) → PASS; `createMcpHandler` served with no Origin check → FAIL.
**Applies when:** the server serves an HTTP transport; N/A for a stdio-only server.
**Breaking-risk:** caution — requests with unexpected Origin headers are rejected.
**Verifiability:** static
**Refs:** MCP Transports — Streamable HTTP security warning ("Servers MUST validate the Origin header on all incoming connections") · MCP Security Best Practices · CWE-346 (origin validation error) · https://osv.dev/vulnerability/GHSA-w48q-cv73-mx4w (TypeScript SDK, fixed in 1.24.0) · https://osv.dev/vulnerability/GHSA-9h52-p55h-vw2f (Python SDK, fixed in 1.23.0) · https://osv.dev/vulnerability/GHSA-xw59-hvm2-8pj6 (Go SDK, fixed in 1.4.0)

> \* MUST when the server is externally reachable; SHOULD (target state) for internal-only servers. Applies to SEC-19 … SEC-22 only — SEC-23 is always MUST on HTTP transports. The External-Exposure verification checklist (429 + logged, budget-exhaustion terminates with actionable error, cross-tenant suite fails builds, injection evals gate registration, non-allowlisted egress blocked and logged) is covered by the rules above — cite it as evidence expectations, not extra rules.

### SEC-24 · MUST · PII/secret values masked before reaching trace/log sinks
**Check:** Any field classified as PII or secret (per the organization's data-classification policy) is masked/redacted before it reaches tracing (e.g. OpenTelemetry or an LLM-tracing service) or log sinks — this is a distinct surface from SEC-14 (no secrets/topology in *caller-facing errors*): SEC-24 covers normal successful-operation traces/logs, not just error payloads.
**Detect (Python/FastMCP):** the test is behavior, not library use — any masking/redaction mechanism passes, whether a shared masking helper or the server's own function. Look for a masking/redaction function wired into a tracing SDK's masking hook (e.g. an OpenTelemetry span processor that redacts attributes before export, Langfuse's `mask=` parameter, or the equivalent in another tracing client). Absence of any masking hook on a tracing/logging client that handles tool input/output → FAIL. Masking and redaction both satisfy this rule; do not require partial (last-four) masking. Find where tool inputs/outputs reach log and trace sinks and check for a redaction step there; a shared payload logger that hides fields by name counts for the payloads it logs, but each tracing client that receives tool I/O still needs its own masking hook (OTel attributes masked before they are set or in a processor before export). Reference shape: `provider.add_span_processor(RedactingSpanProcessor(mask=mask_sensitive_data))  # RedactingSpanProcessor: the server's own SpanProcessor; mask_sensitive_data: the server's or a shared redaction helper`.
**Detect (Java/Spring):** equivalent masking interceptor on the logging/tracing appender (logback/OTel); raw tool I/O serialized into trace spans or log lines with no redaction step → FAIL.
**Detect (TypeScript/Node):** equivalent masking on the logger (e.g. pino `redact`) and on trace attributes before export; raw tool I/O serialized into trace spans or log lines with no redaction step → FAIL.
**Verifiability:** static
**Refs:** CWE-532 (sensitive information in log files) · OWASP Logging Cheat Sheet · OWASP MCP Top 10 — MCP01, MCP08 Lack of Audit and Telemetry

> Cross-references (do not double-count here): per-tool kill switch → Feature Flags rules (a runtime switch that disables one tool without a deploy, failing closed — a flag service, config or deny-list; the Governance dimension adds the kill-switch/RTO expectation for agent identities); Personal/regulated-data masking → Governance rules (Tier 1.5 sensitive_read, Tier 5 bulk_export); client trust & approval → Hosting rules (MCP registry publish/approval workflow, external catalog registration). Pointers for external exposure: Governance dimension (gateway throttling, security-approval gate, masking tiers), Feature Flags dimension (fail-CLOSED access gates), Hosting dimension (gateway guardrails, external-registration gate), MCP Eval dimension.

## Token validation, injection and execution safety

### SEC-25 · MUST · Access tokens fully validated — signature, issuer, expiry, pinned algorithm
**Check:** Before any tool runs, the access token is validated: signature verified against the authorization server's published keys (JWKS) or by token introspection; `iss` equals the configured authorization server; `exp` / `nbf` enforced; the accepted algorithm is pinned in configuration (never `none`, never taken from the token header alone); an invalid or expired token gets 401. Audience binding is owned by SEC-03 and is not re-scored here.
**Detect (Python/FastMCP):** `jwt.decode(token, key, algorithms=[…], issuer=…)` or the SDK's token verifier wired to a JWKS URL → PASS. `options={"verify_signature": False}`, `verify=False`, `verify_exp: False`, or base64-decoding the payload by hand and trusting it → FAIL.
**Detect (Java/Spring):** a `JwtDecoder` built from the issuer / JWKS URI with an issuer validator (`spring.security.oauth2.resourceserver.jwt.issuer-uri`) → PASS; a parser with signature checking disabled or an unsigned-token parser → FAIL.
**Detect (TypeScript/Node, Go):** `jose.jwtVerify(token, jwks, {issuer, algorithms})`, `jsonwebtoken.verify(…, {algorithms, issuer})`, Go `jwt.Parse` with a key function plus `jwt.WithValidMethods` / `WithIssuer` → PASS; `jsonwebtoken.decode(` or `jwt.ParseUnverified(` feeding an authorization decision → FAIL.
**Applies when:** the server validates access tokens itself; N/A for a gateway-identity MCP (see SEC-02) and for a stdio-only server with no token handling.
**Breaking-risk:** caution — tokens that are expired, unsigned or from another issuer, accepted today, are rejected with 401.
**Verifiability:** static
**Refs:** MCP Authorization — token handling (servers MUST validate access tokens) · RFC 9068 (JWT access-token validation) · RFC 8725 (JWT best current practices) · OWASP MCP Top 10 — MCP07, MCP01

### SEC-26 · MUST NOT · Arguments reach a shell, interpreter, query or file path unsanitized
**Check:** No tool, resource or prompt argument is passed to an injection sink without neutralization: no shell command line built from argument text; no `eval` / `exec` / dynamic import of argument text; no SQL, NoSQL, LDAP or search query assembled by string concatenation; file paths built from arguments are resolved and confined to an allowed root (`..`, absolute paths and symlink escapes rejected).
**Detect (Python/FastMCP):** FAIL patterns — `subprocess.*(…, shell=True)` or `os.system(` / `os.popen(` with argument text; `eval(` / `exec(`; `cursor.execute(f"…{arg}…")` or `%` / `.format` / `+` query building; `open(arg)` / `Path(base) / arg` with no `resolve()` + `is_relative_to(base)` check. PASS patterns — argument lists with no shell, parameterized queries, a path-confinement helper used by every file-touching tool.
**Detect (Java/Spring):** `Runtime.exec(String)`, `ProcessBuilder("sh", "-c", …)`, `Statement.execute` with concatenation, `ScriptEngine.eval`, `new File(base, arg)` without `normalize()` + `startsWith(base)` → FAIL; `PreparedStatement` / named parameters → PASS.
**Detect (TypeScript/Node, Go):** `child_process.exec(` / `execSync(` with a template string, `eval(`, `new Function(`, string-built SQL, `path.join(base, arg)` with no `path.resolve` + prefix check → FAIL; `execFile` / `spawn` with an argument array → PASS. Go: `exec.Command("sh", "-c", …)`, `fmt.Sprintf`-built SQL, `filepath.Join(base, arg)` with no `filepath.Rel` / prefix check → FAIL.
**Grading:** count sinks, per the Grading rule in `00-index.md` — every sink neutralized → PASS; some → PARTIAL (cite one of each); none → FAIL. A server whose tools reach no such sink is PASS with the search described in the note.
**Breaking-risk:** caution — inputs containing shell metacharacters, query syntax or paths outside the allowed root, accepted today, are rejected.
**Verifiability:** static
**Refs:** OWASP MCP Top 10 — MCP05 Command Injection & Execution · MCP Tools — security considerations (servers MUST validate all tool inputs) · CWE-78 · CWE-94 · CWE-89 · CWE-22 · OWASP OS Command Injection Defense, Query Parameterization and Input Validation Cheat Sheets

### SEC-27 · MUST · Locally run HTTP server binds to loopback and is not left open
**Check:** When the server can be run on a user's machine over HTTP, its default bind address is loopback (`127.0.0.1` / `localhost` / `::1`), never all interfaces, and the documented local launch either uses stdio or requires a credential (a per-launch token — never a fixed default — a Unix domain socket whose filesystem permissions are restricted to the owning user, or the normal OAuth flow). A bare loopback listener with no credential is not protection: any local process can reach it. Binding to all interfaces is an explicit, documented opt-in for container or server deployment.
**Detect (all stacks):** the default host in the server entry point and its config (`host="0.0.0.0"`, `HOST` default `0.0.0.0`, `app.listen(port)` with no host, `:8080` / `0.0.0.0:` in `ListenAndServe`) → FAIL when it is the default for a local run with no authentication; a `0.0.0.0` bind only inside a `Dockerfile` / container entry point or behind an explicit flag → PASS; README / client-config examples that launch the HTTP server unauthenticated on all interfaces → FAIL. Unix socket (`uds=`, `net.Listen("unix", …)`, `server.listen(path)`): the socket is created owner-only (`os.umask(0o077)` / `chmod 0600` on the socket, `os.Chmod(path, 0600)`, `fs.chmodSync(path, 0o600)`) or lives in a private directory (mode `0700`) → PASS; a socket in a shared directory (`/tmp`) with no permission change and no token check → FAIL. A loopback TCP listener with no token check and no OAuth → FAIL.
**Applies when:** the server offers an HTTP transport that the repo documents or supports running locally; N/A for stdio-only servers and for services that run only as deployed workloads.
**Breaking-risk:** caution — users who reached a locally run server from another machine must opt in explicitly.
**Verifiability:** static
**Refs:** MCP Transports — Streamable HTTP security warning (bind to localhost when running locally; authenticate all connections) · MCP Security Best Practices — local MCP server compromise · OWASP MCP Top 10 — MCP09 Shadow MCP Servers. The specification states these as SHOULD; this rulebook pins MUST because an unauthenticated server on all interfaces is reachable by anyone on the network.

### SEC-28 · MUST · OAuth proxy to a third-party authorization server — confused-deputy controls
**Check:** A server that sits between MCP clients and a third-party authorization server (it holds its own client ID at, say, a SaaS provider and brokers the flow) obtains the user's consent **per MCP client** before forwarding to the third party; matches `redirect_uri` exactly against the registered value; generates a single-use, short-lived `state` only after consent and verifies it on the callback; binds the tokens it obtains to the authenticated user and client; and issues its own tokens to MCP clients rather than handing out the third-party token.
**Detect (all stacks):** an authorization endpoint that redirects to an upstream IdP — look for a consent step keyed by client ID, exact-match redirect validation (not prefix or wildcard), `state` creation / verification with expiry, and per-user token storage. A consent decision cached in a cookie that is not bound to the client ID, wildcard redirect matching, a missing `state` check, or the upstream token returned to the MCP client → FAIL.
**Applies when:** the repo implements an OAuth proxy / broker in front of a third-party authorization server; otherwise N/A (state why).
**Breaking-risk:** caution — clients that relied on a remembered consent or a loosely matched redirect URI are sent through consent again or rejected.
**Verifiability:** static
**Refs:** MCP Security Best Practices — Confused Deputy Problem · MCP Authorization · RFC 9700 (redirect URI exact matching, `state` / CSRF protection)

### SEC-29 · MUST · Elicitation never collects secrets and never carries credentials in a URL
**Check:** A server that asks the user for input through elicitation (a) does not use form-mode elicitation to request passwords, API keys, tokens, payment credentials or similar secrets — those go through URL-mode elicitation or the OAuth flow; (b) puts no credentials, personal data or pre-authenticated links in a URL-mode elicitation URL, and uses HTTPS; (c) on the page that URL opens, confirms that the person completing the interaction is the user who started it before binding any result to their session.
**Detect (all stacks):** grep `elicit`, `elicitation/create`, `ctx.elicit(`, `elicitInput(`; read each requested schema and message. A form-mode schema field named or described as `password|secret|token|api[_-]?key|card|cvv|ssn` → FAIL; a URL built with a token, session id, email or other user identifier in its query or path → FAIL; a URL-mode flow whose callback has no user check → PARTIAL.
**Applies when:** the server issues elicitation requests; otherwise N/A.
**Breaking-risk:** caution — flows that collected a secret in a form move to a URL or OAuth flow.
**Verifiability:** static (schemas and URL construction) + manual (the identity check on the hosted page when that page lives outside the repo)
**Refs:** MCP Elicitation — security considerations (form mode MUST NOT request sensitive information; URL-mode safe URL handling and phishing protections) · OWASP MCP Top 10 — MCP01, MCP10

## Resources and prompts

### SEC-30 · MUST · Resource URIs validated; reads confined and access-checked
**Check:** Every resource and resource-template handler validates the requested URI before reading: the scheme and shape are the ones the server registered; template variables are validated like tool arguments (SEC-15); `file://` and path-like URIs are resolved and confined to the allowed roots (SEC-26); the caller's permission to read that resource is checked per request, not only at listing time; binary content is returned properly encoded with an accurate MIME type.
**Detect (all stacks):** resource registrations (`@mcp.resource(`, `.resource(` / `.registerResource(`, `@McpResource`, `AddResource(` / `AddResourceTemplate(`) and their handlers. A handler that maps a template variable straight to a file path, URL, object key or database id with no validation or ownership check → FAIL; validated and access-checked on some resources but not others → PARTIAL.
**Applies when:** the server registers resources or resource templates; otherwise N/A.
**Breaking-risk:** caution — URIs outside the registered shape or the caller's permissions, served today, are rejected.
**Verifiability:** static
**Refs:** MCP Resources — security considerations (servers MUST validate all resource URIs; access controls for sensitive resources; binary data properly encoded) · CWE-22 · CWE-639 · OWASP MCP Top 10 — MCP10 Context Injection & Over-Sharing

### SEC-31 · MUST · Prompt arguments and prompt output validated
**Check:** Prompt handlers validate their arguments (type, allowed values, length) before use; argument text is inserted into the returned messages as clearly delimited data, never spliced into instruction text; any resource a prompt embeds passes the same checks as SEC-30; prompt templates are version-controlled and reviewed like tool descriptions (SEC-07).
**Detect (all stacks):** prompt registrations (`@mcp.prompt(`, `.prompt(` / `.registerPrompt(`, `@McpPrompt`, `AddPrompt(`). An argument interpolated into instruction text with no validation or delimiting, or a prompt that embeds a caller-named file or URL with no check → FAIL.
**Applies when:** the server registers prompts; otherwise N/A.
**Breaking-risk:** caution — delimiting or rejecting argument text changes the prompt content clients receive.
**Verifiability:** static
**Refs:** MCP Prompts — security considerations (implementations MUST validate all prompt inputs and outputs) · OWASP Top 10 for LLM Applications — LLM01 Prompt Injection · OWASP MCP Top 10 — MCP06 Prompt Injection via Contextual Payloads

## Runtime and project hygiene

### SEC-32 · SHOULD · Least-privilege, bounded runtime
**Check:** The server runs with only the access it needs and cannot be held open indefinitely: the container image runs as a non-root user; filesystem access is limited to declared directories; every outbound call and subprocess has a timeout; a server that executes code or commands on the caller's behalf does so in a sandbox (container, restricted user, seccomp / OS sandbox) with no ambient credentials.
**Detect (all stacks):** `USER` set to a non-root account in the `Dockerfile` (or `runAsNonRoot` / `readOnlyRootFilesystem` in manifests); `timeout=` on HTTP clients and `subprocess` / `exec` calls (`httpx.Client(timeout=…)`, `AbortSignal.timeout`, `context.WithTimeout`); documented or enforced directory allowlists for file tools. Root container, or outbound calls with no timeout → PARTIAL when other controls exist, FAIL when none do.
**Verifiability:** static
**Refs:** MCP Security Best Practices — local MCP server compromise (sandboxing, minimal privileges) · MCP Tools — security considerations (timeouts, access controls) · CWE-250 · CWE-400 · OWASP Docker Security Cheat Sheet

### SEC-33 · SHOULD · Published vulnerability-disclosure policy
**Check:** The repo tells a reporter how to disclose a vulnerability privately: a `SECURITY.md` (root, `.github/` or `docs/`) with a private contact or advisory link, the supported versions, and what response to expect.
**Detect (all stacks):** `SECURITY.md` present with a contact (email, private advisory URL or security form) → PASS; present but with only placeholder text, or telling reporters to open a public issue → PARTIAL; absent → FAIL.
**Verifiability:** static
**Refs:** OpenSSF Scorecard — Security-Policy check · NIST SSDF (SP 800-218) — RV.1 identify and confirm vulnerabilities

### SEC-34 · SHOULD · Tool responses carry only the sensitive data the task needs
**Check:** Tools return the fields the caller's task needs, not whole backend records: credentials, tokens and internal identifiers are never returned; personal data is masked or omitted unless the tool's purpose requires it; list / search tools project a fixed field set. For servers in Governance scope the masking requirement is owned by GOV-17 and GOV-10 — mark this rule N/A there to avoid double-scoring.
**Detect (all stacks):** response models with an explicit field set (Pydantic / DTO / Zod / struct) rather than a raw backend payload passed through (`return response.json()`, `return row`, `...spread` of an upstream object); masking helpers applied to personal-data fields. Raw passthrough of backend records that include secrets or personal data → FAIL; explicit models on some tools only → PARTIAL.
**Applies when:** at least one tool returns data from a backend that holds credentials or personal data; N/A when the Governance dimension applies (see Check) or when no tool returns such data.
**Breaking-risk:** caution — fields returned today are masked or dropped.
**Verifiability:** static
**Refs:** OWASP MCP Top 10 — MCP10 Context Injection & Over-Sharing · OWASP API Security Top 10 — API3 Broken Object Property Level Authorization · OWASP Top 10 for LLM Applications — LLM02 Sensitive Information Disclosure

## Standards referenced

The short names used in **Refs** resolve to these public sources. Rule text is written in this rulebook's own words; follow the link for the exact wording.

| Short name | Source |
|---|---|
| MCP Authorization | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization |
| MCP Security Best Practices | https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices |
| MCP Transports | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports |
| MCP Tools / Resources / Prompts | https://modelcontextprotocol.io/specification/2026-07-28/server/tools · `…/server/resources` · `…/server/prompts` |
| MCP Elicitation | https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation |
| OWASP MCP Top 10 | https://owasp.org/www-project-mcp-top-10/ |
| OWASP Top 10 for LLM Applications / for Agentic Applications | https://genai.owasp.org/ |
| OWASP API Security Top 10 | https://owasp.org/API-Security/ |
| OWASP ASVS | https://owasp.org/www-project-application-security-verification-standard/ |
| OWASP Cheat Sheets | https://cheatsheetseries.owasp.org/ |
| OAuth 2.1 | https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/ |
| RFC 6750, 7636, 8707, 8725, 9068, 9207, 9700, 9728 | `https://www.rfc-editor.org/rfc/rfc<number>` |
| CWE-nnn | `https://cwe.mitre.org/data/definitions/<nnn>.html` |
| NIST SP 800-204D | https://csrc.nist.gov/pubs/sp/800/204/d/final |
| NIST SSDF (SP 800-218) | https://csrc.nist.gov/pubs/sp/800/218/final |
| SLSA | https://slsa.dev/ |
| OpenSSF Scorecard | https://scorecard.dev/ |

The organization's own data-classification and access-management policies still define what counts as PII or secret for SEC-24, SEC-34 and GOV-17.
