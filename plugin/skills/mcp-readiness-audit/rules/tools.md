# TOOL — MCP Tools (design, schema, errors, write safety, knowledge surfaces)

Dimension: **MCP Tools**. Standard: the MCP specification 2026-07-28 (server / tools) plus public tool-design guidance, notably Anthropic's "Writing effective tools for agents" (https://www.anthropic.com/engineering/writing-tools-for-agents) and "Advanced tool use" (https://www.anthropic.com/engineering/advanced-tool-use), the source of the measured figures quoted in this file and `tools-design.md`. Each rule's level (MUST / MUST NOT / SHOULD) is fixed in its heading.

Spec baseline: 2026-07-28 (Tasks are a formal extension; stateless transport, no protocol sessions). The token/latency mechanisms (Tool Search / defer_loading, tool-use examples, programmatic tool calling) are client-platform features (e.g. Anthropic's), not MCP-spec primitives — audit them as adoptable independent of spec revision.

**Refs:** MCP specification 2026-07-28 — Server / Tools · Anthropic, "Writing effective tools for agents"

## Core tool rules

### TOOL-01 · MUST · Never block the event loop; cache repeated hot lookups where they exist
**Check:** No tool blocks the event loop: network and other blocking I/O is async, and synchronous/blocking backend calls (JDBC, synchronous vendor SDK clients) are wrapped to run off-loop. One naive blocking call stalls every concurrent tool call on the server. Conditional part: where the server repeats identical lookups of rarely changing data (e.g. identity, capability or reference-data lookups on every call), those lookups are cached with a short TTL — short enough that a change is picked up promptly. A server with no such repeated lookups has no caching gap.
**Detect (Python/FastMCP):** `requests.`, sync SDK clients, or blocking DB drivers inside `async def` tool bodies without `asyncio.to_thread`/`run_in_executor` → FAIL. Only if the server repeats identical lookups of rarely changing data: grep for a TTL cache (`cachetools.TTLCache`, `async_lru`, custom TTL dict) around them → missing = PARTIAL. No such lookups → not a gap.
**Detect (Java/Spring):** blocking JDBC/RestTemplate calls on the reactive/event-loop thread (WebFlux `Mono.fromCallable` without `subscribeOn(Schedulers.boundedElastic())`) → FAIL. Where repeated hot lookups exist: Caffeine/`@Cacheable` with `expireAfterWrite` on those clients → present = PASS, missing = PARTIAL.
**Detect (TypeScript/Node):** synchronous I/O or CPU-heavy work (`fs.readFileSync`, `execSync`, sync DB drivers) inside tool handlers without moving it off the event loop → FAIL. Only if the server repeats identical lookups of rarely changing data: grep for a TTL cache (e.g. `lru-cache` with `ttl`, custom TTL map) around them → missing = PARTIAL. No such lookups → not a gap.
**Verifiability:** static

### TOOL-02 · SHOULD · Bounded parallel fan-out with an explicit concurrency cap
**Check:** Any parallel fan-out over backends (multi-tenant gets, batch lookups) runs under an explicit concurrency cap, not unbounded `gather`. This is the load-bearing pattern for parallel gets in dynamic agent workflows.
**Detect (Python/FastMCP):** `asyncio.gather(*...)` over unbounded lists without `asyncio.Semaphore`/`TaskGroup` cap → FAIL. Look for a named cap constant (e.g. `MAX_CONCURRENCY`).
**Detect (Java/Spring):** `flatMap` without a concurrency argument / unbounded `parallelStream()` fan-out over external calls → FAIL; `flatMap(fn, concurrency)` or a bounded executor → PASS.
**Detect (TypeScript/Node):** `Promise.all(...)` over unbounded lists without a concurrency limiter (e.g. `p-limit`) → FAIL. Look for a named cap constant.
**Verifiability:** static

### TOOL-03 · MUST · Typed vocab & safe defaults — enums (drift-tested when they mirror an external system), bounds, defaults, non-prod default env
**Check:** Every closed-set string is a typed enum/Literal; required fields, numeric bounds (`minimum`/`maximum`), and defaults on every optional parameter are set; any `env`/environment parameter defaults to non-prod. Where enum values mirror an external system of record (a backend's status codes, a third-party API's types), a test asserts them against that source so they cannot drift; enums defined locally by the server need no drift test.
**Detect (Python/FastMCP):** tool signatures use `Literal[...]`/`Enum` for closed sets (not bare `str`); Pydantic `Field(ge=, le=, default=)`; `env: Literal["dev","staging","prod"] = "dev"` or similar non-prod default. Bare `str` for status/type/env params → FAIL. For enums that mirror an external system of record: a test asserts the values against the source of truth; missing drift test → PARTIAL. Locally defined enums → no drift test required.
**Detect (Java/Spring):** Java `enum` types or `@Pattern`/allowed-values on `@Tool` params; `@Min`/`@Max`/default values in the schema; env default not `prod`. String-typed closed sets → FAIL. Externally mirrored enum without a drift test → PARTIAL.
**Detect (TypeScript/Node):** `z.enum([...])` for closed sets (not bare `z.string()`); `.min()` / `.max()` / `.default()`; `env: z.enum(["dev","staging","prod"]).default("dev")` or similar non-prod default. Bare `z.string()` for status/type/env params → FAIL. For enums that mirror an external system of record: a test asserts the values against the source of truth; missing drift test → PARTIAL. Locally defined enums → no drift test required.
**Breaking-risk:** caution — stricter enum/bound validation rejects inputs accepted today; changing env default alters behavior
**Verifiability:** static

### TOOL-04 · MUST · All four behavioral annotations on every tool, set truthfully
**Check:** Every tool sets readOnlyHint, destructiveHint, idempotentHint, openWorldHint. Missing hints force clients to assume the worst; a mislabelled destructive tool (readOnlyHint on a refund) is a security bug, not a doc error — it defeats the client-side human-deny gate. Examples: `readOnlyHint` → `subscription_get`; `destructiveHint` → `subscription_cancel`, `payment_issue_refund`; `idempotentHint` → `subscription_set_auto_renew`; `openWorldHint` → `true` only when the tool can reach entities outside the organization's network — the public internet, a third-party API, or a caller-supplied URL/host; `false` when the tool works on the server's own data or calls only a fixed set of the organization's own internal services. Calling an internal upstream is not by itself a violation; flag `openWorldHint=false` only with `file:line` evidence of an external call (e.g. `httpx`/`requests` to a host outside the organization, a web-fetch/search tool, or a URL taken from tool arguments).
**Detect (Python/FastMCP):** every `@mcp.tool(...)` carries `annotations=ToolAnnotations(readOnlyHint=..., destructiveHint=..., idempotentHint=..., openWorldHint=...)` — any tool missing any of the four → FAIL. Cross-check truthfulness: a tool whose body calls POST/PUT/DELETE or a mutating client while `readOnlyHint=True` → FAIL.
**Detect (Java/Spring):** `@McpTool(annotations = @McpTool.McpAnnotations(readOnlyHint=…, destructiveHint=…, idempotentHint=…, openWorldHint=…))`, or the tool registration/`ToolAnnotations` builder, sets all four; mutation in the handler vs `readOnlyHint = true` → FAIL.
**Detect (TypeScript/Node):** every `registerTool(...)` config carries `annotations: { readOnlyHint, destructiveHint, idempotentHint, openWorldHint }` — any tool missing any of the four → FAIL. Cross-check truthfulness: a handler that calls POST/PUT/DELETE or a mutating client while `readOnlyHint: true` → FAIL.
**Detect (Go):** `Annotations: &mcp.ToolAnnotations{ReadOnlyHint: …, DestructiveHint: …, IdempotentHint: …, OpenWorldHint: …}` on every `mcp.Tool` (`DestructiveHint` / `OpenWorldHint` are `*bool`: nil means the worst-case default); mark3labs: `mcp.WithReadOnlyHintAnnotation(…)` and the three sibling options.
**Detect (Rust):** `#[tool(…, annotations(read_only_hint = …, destructive_hint = …, idempotent_hint = …, open_world_hint = …))]` on every tool; mutation in the body vs `read_only_hint = true` → FAIL.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; PASS/FAIL outcomes are not re-judged):** (Python decorator tools, Java annotation tools, Go tool literals and Rust `#[tool]` attributes.) For each `@<receiver>.tool(...)` decorator, and each `@McpTool` annotation from the tool-annotation scan: **FAIL** if its arguments contain no `annotations` argument at all (for `@McpTool`, omitted hints fall back to Spring AI's worst-case defaults — `readOnlyHint=false`, `destructiveHint=true`, `openWorldHint=true` — which the tool never set). Otherwise → judgment (are all four hints set, and truthful?). Spring AI `@Tool` has no hint attribute, and programmatically registered tools set hints in builder code: both → judgment, listed as observations (does other code attach all four hints?). (Go) For each official-SDK `mcp.Tool{…}` literal with a resolved name: **FAIL** if it has no top-level `Annotations:` field and no non-test line assigns `.Annotations =` (the field is `omitempty`, so no hints are sent); otherwise judgment. `mark3labs/mcp-go` `mcp.NewTool(` tools → judgment, observing which `With…HintAnnotation` / `WithToolAnnotation` options each sets (whether it sends default hints is not documented). (Rust) For each `#[tool]` attribute from the tool-attribute scan: **FAIL** if it has no `annotations(…)` argument (rmcp then sends no hints: the field defaults to `None`); otherwise judgment. Programmatically registered tools → judgment (does the code call `.with_annotations(…)` with all four?). This rule is never auto-PASS. (TypeScript/Node) For each `registerTool(` call from the TypeScript tool-registration scan whose config is an inline object literal: **FAIL** if it has no `annotations` property. Otherwise → judgment. Never auto-PASS.
**Breaking-risk:** caution — corrected hints change client confirmation prompts and auto-approval behavior
**Verifiability:** static + manual (truthfulness of hints vs behavior)

### TOOL-05 · MUST · Descriptions carry filter syntax, gotchas, and "do NOT pass X" anti-patterns with a concrete example
**Check:** Tool descriptions put specialized filter/query syntax, known gotchas, and explicit anti-patterns ("do NOT pass X") directly in the description with a concrete example — not in external docs the model never sees.
**Detect (Python/FastMCP):** docstrings/`description=` of search/filter tools contain example values and at least one negative instruction for tools with known misuse shapes; bare one-line descriptions on complex tools → FAIL.
**Detect (Java/Spring):** same check on `@Tool(description=...)` / description constants.
**Detect (TypeScript/Node):** same check on the `registerTool` `description` and `.describe(...)` texts.
**Breaking-risk:** caution — edited tool descriptions can change model tool selection and argument choices
**Verifiability:** static + manual

### TOOL-06 · MUST · Never surface raw exceptions — normalize into structured, self-correcting errors
**Check:** Failures are normalized into a structured, self-correcting error object; nothing is ever thrown to the model. JSON-RPC error objects are reserved for transport-level failures only.
**Detect (Python/FastMCP):** raw `raise` reaching the model from tool bodies (no top-level try/except or error-normalizing decorator/middleware on every tool) → FAIL. One shared normalization helper imported by all tools → PASS.
**Detect (Java/Spring):** uncaught exceptions propagating from `@Tool` methods; no `@ControllerAdvice`/interceptor mapping exceptions to structured tool results → FAIL.
**Detect (TypeScript/Node):** raw `throw` reaching the model from tool handlers (no try/catch or error-normalizing wrapper on every tool) → FAIL. One shared normalization helper used by all tools → PASS.
**Breaking-risk:** breaking — uncaught exceptions/protocol errors become structured results, changing the error wire shape clients parse
**Verifiability:** static

### TOOL-07 · SHOULD · One shared error helper: code / message / hint / retryable / your_input / corrected_example
**Check:** All execution errors route through one shared helper producing a consistent branchable shape: `code`, `message`, `hint`, `retryable` (canonical field name; `retriable` is also accepted as a back-compat alias; a library is optional, a server's own helper satisfies this equally), and — for input errors — `your_input` (actual PII masked; a tenant id is not personal data and may be echoed plainly) + `corrected_example`. Message follows the template: what failed, why, what to do instead, with a concrete example; names the offending parameter and shows a valid value; names the failing layer and what remains trustworthy ("Inventory service unavailable, order status still valid"). Reference shape: `{"code": "tenant_not_found", "message": "No tenant found for the supplied tenant_id.", "hint": "Verify the tenant_id (an opaque id such as tnt_000000), or use tenants_search by display name.", "retryable": false, "your_input": {"tenant_id": "tnt_000099"}, "corrected_example": {"tenant_id": "<tenant_id, e.g. tnt_000000>"}}`. Error-copy examples: "Inventory service timed out after 30s. Stock levels unavailable; order status from the order service is still valid."; "warehouse_id is required. Get one from inventory_search_warehouses."; "Token lacks the write scope for this operation (it cancels an order). Re-request with the required scope (WWW-Authenticate step-up), or use orders_get_order for read-only."
**Detect (Python/FastMCP):** grep for a single error-builder used by all tools — any local function, module, decorator or exception-handler/middleware, library-provided or not (`make_error(code=, message=, hint=...)` is just the sample name); ad-hoc `{"error": str(e)}` dicts scattered per-tool → PARTIAL; error payloads missing `code`/`hint` → FAIL.
**Detect (Java/Spring):** one shared error class/record + factory; per-tool bespoke error strings → PARTIAL.
**Breaking-risk:** breaking — fix changes what a tool returns or how it is called (response content, shape or default, or the call pattern); clients that depend on the current contract may break.
**Verifiability:** static

### TOOL-08 · SHOULD · Structured result against a declared outputSchema, plus a human-readable summary
**Check:** Every tool returns structuredContent against a declared outputSchema (spec 2026-07-28) plus a human/model-readable summary in a TextContent block (it may accompany the serialized JSON that TOOL-31 requires). No particular envelope or wrapper class is required. A schema/version tag in the payload (e.g. `"schema": "orders.order.v1"`) is recommended, not required.
**Detect (Python/FastMCP):** tools declare an output model / outputSchema and return structuredContent plus a TextContent summary → PASS (a version tag is not required); structured result with no human-readable summary → PARTIAL; bare raw-payload passthrough with no outputSchema → FAIL for this SHOULD.
**Detect (Java/Spring):** tools declare an outputSchema and return structuredContent plus a text summary → PASS; raw backend objects returned with no declared outputSchema → FAIL for this SHOULD.
**Detect (TypeScript/Node):** `registerTool` configs declare `outputSchema` and handlers return `structuredContent` plus a text summary in `content` → PASS; no summary → PARTIAL; no `outputSchema` → FAIL for this SHOULD.
**Breaking-risk:** breaking — raw payloads become structuredContent plus a text summary, changing the response shape clients parse
**Verifiability:** static

### TOOL-09 · MUST · Paginate every list/search tool — limit default 20–50, cap ~200, has_more/total; truncation visible in-band
**Applies when:** the server exposes list/search/collection-returning tools.
**Check:** Every list/search tool paginates: `limit` defaulting 20–50, capped ~200, with `has_more`/`total` (or cursor). Truncation is stated in the body ("Showing 25 of 1,847 open issues. Narrow with label or created_after") — a silently truncated list reads as complete. Filtering happens server-side.
**Detect (Python/FastMCP):** every `list_*`/`search_*`/`get_all_*` tool has `limit: int = Field(default=20..50, le=~200)` and returns `has_more`/`total`/cursor; unbounded list returns → FAIL; truncation without an in-band message → PARTIAL.
**Detect (Java/Spring):** page/limit params with defaults and max on list tools; unbounded repository `findAll()` passthrough → FAIL.
**Detect (TypeScript/Node):** every `list_*`/`search_*`/`get_all_*` tool has `limit: z.number().max(~200).default(20..50)` and returns `has_more`/`total`/cursor; unbounded list returns → FAIL; truncation without an in-band message → PARTIAL.
**Breaking-risk:** caution — new default limit and cap truncate lists callers previously received in full; adds has_more/total
**Verifiability:** static

### TOOL-10 · MUST · Response-size ceiling (~30k chars)
**Check:** A response-size ceiling of ~30k characters is enforced on tool results (e.g. Claude Code caps MCP tool output at 25,000 tokens by default; one oversized payload blows the window). When the ceiling cuts a response, the body says so and how to get the rest: narrow the query, page through the tool's own cursor/limit arguments (TOOL-09; protocol pagination covers list methods only, not `tools/call` results), or return a `resource_link` (TOOL-32). A silently truncated payload reads as complete, the same failure TOOL-09 rules out for lists.
**Detect (Python/FastMCP):** a shared truncation/size-guard (constant like `MAX_RESPONSE_CHARS ≈ 30_000`) applied in the envelope/serialization path, with an in-band truncation notice → PASS; a guard that truncates without a notice → PARTIAL; no ceiling anywhere → FAIL.
**Detect (Java/Spring):** size check in the shared response builder/interceptor, with an in-band truncation notice → PASS; truncation without a notice → PARTIAL; absent → FAIL.
**Breaking-risk:** caution — oversized responses now truncated; callers relying on full payloads see cut-off results
**Verifiability:** static

### TOOL-11 · SHOULD · Write safety: read → modify → write → read-back; send the full object where no PATCH
**Applies when:** the server exposes mutating tools.
**Check:** "A 200 is not confirmation": every mutation follows read → modify → write → read-back verification. Where the backend has no PATCH, the tool sends the complete object and the description documents forbidden/server-computed fields.
**Detect (Python/FastMCP):** mutating tool bodies fetch current state before writing and re-fetch after; description mentions server-computed/forbidden fields for full-object writes. Write tools that fire-and-return the backend 200 → FAIL.
**Detect (Java/Spring):** same pattern in write handlers; write path with no post-write verification read → FAIL.
**Verifiability:** static + manual

### TOOL-12 · MUST · Guard caller-selected production targets — confirm-production flag or a separate prod tool; env defaults non-prod
**Applies when:** a mutating tool takes a caller-selected environment/target argument (`env`, `target`, `stage`, cluster, base URL…) that can select production; otherwise N/A. A write tool that simply runs in the production deployment, with no caller-selectable target, is not in scope.
**Check:** When the caller chooses the environment, selecting production for a write requires an explicit confirm-production flag or a separate prod-only tool; the env/target parameter stays defaulted to non-prod (see TOOL-03).
**Detect (Python/FastMCP):** mutating tools with an env/target parameter check `confirm_production: bool = False` (or exist as distinct `*_prod` tools) before writing to prod; a write tool whose env/target argument can select prod with no explicit confirmation parameter → FAIL.
**Detect (Java/Spring):** same flag/tool split in write handlers that take an env/target argument; env routing that hits prod by default → FAIL.
**Detect (TypeScript/Node):** mutating tools with an env/target parameter check `confirm_production: z.boolean().default(false)` (or exist as distinct `*_prod` tools) before writing to prod; a write tool whose env/target argument can select prod with no explicit confirmation parameter → FAIL.
**Breaking-risk:** caution — prod writes without the confirm flag are now rejected; existing callers must pass it
**Verifiability:** static

### TOOL-13 · MUST · Stateless two-phase confirmation for destructive/irreversible tools
**Applies when:** the server exposes destructive/irreversible tools (cancel, refund, delete, grant access).
**Check:** Destructive/irreversible operations require a stateless two-phase confirmation: phase 1 stages, phase 2 confirms; caller identity comes from the auth header on BOTH calls; the agent is explicitly told not to self-confirm. The spec-native mechanism is `resultType: "input_required"` elicitation (TOOL-37) so the human gate cannot be skipped.
**Detect (Python/FastMCP):** destructive tools split into stage/confirm pairs (or take a server-minted confirmation token from a prior call), identity re-derived from the request auth context in both handlers; description tells the agent not to self-confirm. Single-shot destructive tools → FAIL.
**Detect (Java/Spring):** two-phase handler pair with auth-principal check in each; single-call irreversible mutations → FAIL.
**Breaking-risk:** breaking — single-shot destructive tools become stage/confirm handshake, changing call pattern and response shape
**Verifiability:** static + manual

### TOOL-14 · SHOULD · Lifecycle transitions via a dedicated, legality-validating tool; irreversible transitions stop at a checkpoint
**Applies when:** the domain has lifecycle/state transitions (order fulfilment, ticket workflow, deployment stages).
**Check:** Lifecycle transitions are a dedicated tool that validates transition legality. Transitions with a financial or irreversible effect additionally return a human verification link (or equivalent checkpoint) and stop there rather than completing end-to-end autonomously; ordinary reversible state changes need no checkpoint.
**Detect (Python/FastMCP + Java/Spring):** a transition tool that checks allowed-transitions before acting; for financial/irreversible transitions, a verification URL/checkpoint in its result. Generic write tools performing transitions with no legality check → FAIL for this SHOULD; a financial/irreversible transition that completes with no checkpoint → FAIL for this SHOULD. A reversible transition without a checkpoint is not a finding.
**Breaking-risk:** caution — transitions through generic write tools now rejected if illegal; irreversible transitions stop at a checkpoint
**Verifiability:** static + manual

> **TOOL-15 (retired; ID not reused).**

### TOOL-16 · SHOULD · Tool tiering / progressive disclosure — 20-tool working ceiling, ~12–18 core always-loaded, defer the rest
**Check:** Treat 20 tools per server as a working ceiling; past that, split the server or gate tools behind context-dependent loading. With Anthropic's Tool Search Tool, mark all but ~3–5 core tools `defer_loading: true` (reported ~85% token cut, 72K→8.7K, with selection-accuracy gains) — the 20-tool ceiling goes soft for deferred tools but stays hard for always-loaded ones. Keep ~12–18 core always-loaded; 40+ always-loaded tools measurably degrades selection accuracy. (Client-platform mechanism, adopt independent of spec revision.)
**Detect (Python/FastMCP):** count `@mcp.tool` registrations; >20 always-loaded with no defer_loading/tiering/server split → FAIL (not scored: breaking fix); 20–40 → PARTIAL with note.
**Detect (Java/Spring):** count registered tools; same thresholds.
**Detect (TypeScript/Node):** count `registerTool(` registrations; same thresholds.
**Breaking-risk:** breaking — fix changes what a tool returns or how it is called (response content, shape or default, or the call pattern); clients that depend on the current contract may break.
**Verifiability:** static

### TOOL-17 · SHOULD · Guidance for multi-step or risky flows is delivered in context
**Applies when:** the server supports multi-step or risky operations (ordered call sequences, destructive or irreversible writes).
**Check:** Cross-cutting guidance for those flows reaches the model in context — in tool descriptions, MCP prompts, or a playbook/how-to tool — not only in READMEs or external docs the model never loads. Any mechanism satisfies this; no particular tool name is required. One-question test for any new tool, rule or piece of guidance: "At the moment the agent must use this, is it guaranteed to be in context — and will a test fail if it drifts from reality?" Conditional security requirement: if a tool serves guidance by reading files, it resolves names only within a fixed set of allowed directories (no caller-supplied paths, no traversal).
**Detect (all stacks):** guidance for multi-step/risky flows present in tool descriptions, registered MCP prompts, or a guidance-serving tool → PASS; a test asserting that guidance against actual tool behavior strengthens the PASS; risky multi-step flows documented only in READMEs → FAIL for this SHOULD. A file-reading guidance tool that accepts arbitrary paths → FAIL for this SHOULD.
**Verifiability:** static + manual


> Rules TOOL-18 onward (§1–§10) and the "Skipped as cross-dimension duplicates" list are in `tools-design.md`.
