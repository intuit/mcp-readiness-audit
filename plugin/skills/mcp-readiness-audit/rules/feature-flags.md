# FLG — Feature Flags

Dimension: **Feature Flags**.

**Scope of this file:** Applies when the server uses runtime gating of any kind — access/rollout gating (may this caller invoke a tool at all: beta allow-lists, staged ramps, kill switches — an authorization decision layered on top of real authz) or behavior gating (flag selects between old and new code paths). If the repo has no flags at all, most rules are N/A — but first check FLG-01 (a home-grown flag store) and FLG-12 (env-var toggles and hardcoded allow-lists ARE flags in disguise). Flags are delivered through a feature-flag service (e.g. an OpenFeature-compatible provider, LaunchDarkly, Unleash, Flagsmith). A feature flag is a runtime switch that changes behavior WITHOUT a redeploy — used to ship code dark, ramp a capability to an allow-list or a percentage, gate a risky path, and kill a bad rollout in seconds.

### FLG-01 · MUST · No home-grown flag store — runtime flags go through a feature-flag service
**Check:** Do not build your own flag system: a custom flags table or JSON/YAML store, a home-grown evaluator, or a service that serves per-caller or per-tenant on/off decisions at runtime. Runtime flags are delivered through a feature-flag service — the organization's own where it has one, otherwise any commercial or self-hosted open-source service (e.g. flagd, Unleash, Flagsmith, Flipt, GrowthBook) — via its SDK (or an OpenFeature client), its REST flag API, or its MCP tools, so they can be ramped, audited and killed without a redeploy. A flag definition file evaluated by such a service or provider (e.g. flagd reading a JSON flag file) passes; what fails is the server evaluating its own store. Env-var toggles and hardcoded allow-lists are covered by FLG-12, not here.
**Detect (Python/FastMCP):** A custom flag store → FAIL: a flags table or model, a JSON/YAML/dict store keyed by flag name or caller/tenant that the server reads and evaluates itself, or a custom evaluator class that decides per-caller on/off. Feature-flag service SDK, OpenFeature client, client module or REST usage → PASS shape. Do not FAIL for env-var booleans or allow-list literals; those belong to FLG-12.
**Detect (Java/Spring):** A custom flag table, entity or evaluator service → FAIL; a feature-flag service SDK / OpenFeature dependency in `pom.xml`/`build.gradle` or a flag-service REST client → PASS shape.
**Breaking-risk:** caution — Replacing a home-grown store with a feature-flag service changes how and when behavior ramps and can change defaults callers see.
**Verifiability:** static

### FLG-02 · MUST · One discoverable flag registry with typed, safe/no-op defaults
**Check:** Every flag is declared once in ONE discoverable registry module (key + typed default in code), so rollout state is auditable in one place rather than scattered as string literals across tools. The default MUST be the safe / no-op value.
**Detect (Python/FastMCP):** Look for a single registry module (e.g. `flags.py` / `feature_flags.py`) declaring typed flags (e.g. `FeatureFlag[bool](key=..., default=...)`). Grep flag-key string literals inline in tool handlers → FAIL if keys are scattered. Default that enables the new/risky path → FAIL (unsafe default).
**Detect (Java/Spring):** Look for a flags enum/constants class with key + typed default; same scattered-literal and unsafe-default mapping.
**Detect (TypeScript/Node):** Look for a single registry module (e.g. `flags.ts`) declaring typed flags (key + default); same scattered-literal and unsafe-default mapping.
**Breaking-risk:** caution — Switching an unsafe default to the safe no-op value changes behavior callers see when the flag is unset.
**Verifiability:** static
**Refs:** sample: see "Reference samples" below (typed registry)

### FLG-03 · MUST · Fail direction matches the use: access gates fail CLOSED, behavior flags fail OPEN
**Check:** The fail direction is chosen by use and encoded: an ACCESS/rollout gate fails CLOSED (`default_value=False`, deny on any evaluation error); a BEHAVIOR/rollout flag fails OPEN (returns the flag's safe default on any error, timeout, or missing context) so the flag service is never on the critical path of a tool call. Evaluation must be deterministic for a stable entity (user/tenant) and cheap enough for the hot path (cache; never let the flag service add real latency or a hard dependency). Getting this backwards is the classic flag incident — a flag outage that silently flips behavior, or a kill switch that fails open and can't kill anything.
**Detect (Python/FastMCP):** For access gates: `default_value=False` / `return False` in the exception/missing-auth path (fail CLOSED). For behavior flags: try/except (or SDK wrapper) returning the registry default on error/timeout — an unhandled exception from the flag-service call propagating into the tool → FAIL (flag service on the critical path). An access gate whose error path allows → FAIL. A behavior flag whose error path raises or flips behavior → FAIL. No caching on hot-path evaluation → PARTIAL.
**Detect (Java/Spring):** Same analysis on the flag-service client wrapper: catch clause returning default vs. rethrowing; gate default `false`.
**Detect (TypeScript/Node):** Same analysis on the flag-service client wrapper: `catch` returning default vs. rethrowing; gate default `false`.
**Breaking-risk:** caution — Failing access gates closed denies callers who were admitted on evaluation errors before.
**Verifiability:** static
**Refs:** see "Reference samples" below (typed `FeatureFlag[T]` + `evaluate_feature_flag()` failing OPEN to default; a global fail-CLOSED gatekeeper middleware on every tool call)

### FLG-04 · MUST · Evaluate against the correct entity and namespace
**Check:** Per-user gates key on the identifier type the flag's targeting rules use (e.g. email vs opaque user id) — they are not interchangeable, and the code must match which one the flag's targeting is keyed under. Per-tenant flags key on the tenant id in the right context kind. A gate that evaluates the wrong entity type silently denies (or admits) everyone.
**Detect (Python/FastMCP):** In gate code, check the identity passed to the flag evaluation (`user_id=`, `targeting_key=`, identity extraction from the auth token) and per-tenant calls passing the tenant id + namespace / context kind. Which keying the allow-list actually uses is flag-service-side → the code/comment/docs stating the verified entity type is the static evidence; ambiguous/mixed entity types → PARTIAL, evidence needed.
**Detect (Java/Spring):** Same: inspect the entity id and namespace arguments on the flag-service client call.
**Breaking-risk:** caution — Correcting the evaluated identity or namespace can newly deny or admit callers.
**Verifiability:** static + manual (allow-list keying lives in the flag service — evidence needed)

### FLG-05 · MUST · Scope evaluation to the running environment (flag-service environment from the running-environment setting)
**Check:** Evaluation is scoped to the running environment — the flag service's environment (prod/staging/dev) mapped from the running-environment setting (e.g. `APP_ENV`) — so a dev ramp never reads a prod allow-list.
**Detect (Python/FastMCP):** Grep the running-environment → flag-service environment mapping in the flag client/config (or per-environment SDK keys). Hardcoded environment (always prod) → FAIL. No env argument at all → FAIL.
**Detect (Java/Spring):** Check Spring profile / env property mapped to the flag-service environment parameter; same mapping.
**Verifiability:** static

### FLG-06 · SHOULD · Local-dev bypass gated on the running environment only; staging/prod unaffected
**Check:** A local-dev bypass (`APP_ENV=local` ⇒ allow gated tools) so the gated flow is usable on a laptop where the flag service is unreachable, WITHOUT weakening staging/prod, which still enforce the real allow-list. The bypass is gated on env, not on a build flag.
**Applies when:** the server has access gates; else N/A.
**Detect (Python/FastMCP):** Grep a running-environment == `local` short-circuit in the gate. Bypass keyed on a build flag, a dedicated env-var toggle, or reachable in staging/prod → FAIL this rule (and likely FLG-03).
**Detect (Java/Spring):** `@Profile("local")` or local-env conditional in the gate; same failure mapping.
**Verifiability:** static

### FLG-07 · SHOULD · Middleware access gates also hide gated tools from tools/list
**Check:** An access gate implemented as middleware ALSO filters gated tools out of `tools/list` for callers who are not allow-listed (on_list_tools), so an LLM agent without access never sees — and never repeatedly retries — a tool it can only get denial prose from. (Intersects Versioning & Compatibility: the tool set a caller sees is now flag-dependent.)
**Applies when:** access gates are implemented as middleware; else N/A.
**Detect (Python/FastMCP):** In the gate middleware, grep an `on_list_tools` override filtering the gated tool group (alongside `on_call_tool`). Gate blocks calls but lists the tools to everyone → SHOULD finding.
**Detect (Java/Spring):** Check the tools/list handler/provider filters gated tools by caller access.
**Detect (TypeScript/Node):** Check the `tools/list` path (or the per-request server's registration) filters gated tools by caller access.
**Breaking-risk:** caution — Hiding gated tools from tools/list changes the tool set non-allow-listed callers see.
**Verifiability:** static
**Refs:** see "Reference samples" below (per-tool-group gate that ALSO filters the group out of `tools/list` for unlisted callers)

### FLG-08 · MUST · Distinct, actionable denial errors — deny vs. evaluator failure
**Check:** A distinct, actionable error per denial outcome, and "you are not allow-listed" (a real deny) is distinguished from "the flag could not be evaluated" (an evaluator failure, NOT a denial) — the agent's next action differs (request access vs. retry/escalate). The denial message points the caller at the access-request channel (chat channel, ticket queue or form) + flag key.
**Applies when:** the server has access gates; else N/A.
**Detect (Python/FastMCP):** Grep distinct error types/messages per outcome (reference shape: `ff_denied` / `ff_evaluation_failed` / `ff_identity_unresolved`) and the access-request channel + flag key in the denial text. Single generic "access denied" for both outcomes → FAIL; distinct errors but no access-request/flag-key pointer → PARTIAL.
**Detect (Java/Spring):** Same on the exception/error-response types returned by the gate.
**Breaking-risk:** caution — Distinct deny and evaluation-failure errors change error types and text clients may act on.
**Verifiability:** static

### FLG-09 · MUST · Log every evaluation with full decision context
**Check:** Every evaluation is logged with the decision context — flag key, entity, environment, job id (for offline/batch evaluations), allowed/denied, and the request / trace ID — so a "why was I denied / why did behavior change" question is answerable from one log line.
**Detect (Python/FastMCP):** Grep the log statement in the shared evaluation wrapper (not per call site) and check the field set. No logging on evaluations → FAIL; logging without decision or request / trace ID → PARTIAL.
**Detect (Java/Spring):** Same on the flag-service client wrapper's logger.
**Verifiability:** static

### FLG-10 · MUST · Test both flag states AND the evaluation-failure path
**Check:** Both states of every flag (on and off) are tested, AND the evaluation-failure path is tested — assert an access gate denies and a behavior flag returns its default when the SDK/HTTP call raises. A flag whose off-path or fail-path is untested is an outage waiting to happen. (Every live flag is a branch that must be tested in both states.)
**Detect (Python/FastMCP):** In `tests/`, grep per-flag tests mocking the flag-service client to return True, False, and raise (reference shape: `tests/test_*_feature_flags.py`). Only the on-state tested → FAIL; both states but no raise/failure-path test → FAIL that clause.
**Detect (Java/Spring):** Same via mocked flag-service client in JUnit tests (true / false / throw).
**Detect (TypeScript/Node):** Same via mocked flag-service client in vitest/jest tests (true / false / throw).
**Verifiability:** static

### FLG-11 · SHOULD · Every flag has a removal plan / expiry
**Check:** Every flag has a removal plan / expiry: once fully ramped, delete the flag, the dead branch, the wrapper, and its tests (expiring-flag cleanup tooling helps here). Track flags like debt, not config — a flag with no removal plan is a permanent untested code path.
**Detect (both stacks):** Grep the registry for expiry/removal metadata (expiry date, owner, cleanup ticket) or repo docs tracking flag debt. Fully-ramped flags still present with live dead branches → SHOULD finding. Whether a flag is "fully ramped" is flag-service-side → evidence needed for that half.
**Verifiability:** static + manual

### FLG-12 · SHOULD · Behavior toggles and caller allow-lists use the feature-flag service, not env vars or code literals
**Check:** A switch that turns a feature or code path on or off, selects behavior, or admits or denies callers at runtime is delivered through the feature-flag service, so it can be ramped or killed without a redeploy. A boolean or enum env var (or Spring property) acting as a behavior toggle, an env-sourced allow-list, and a hardcoded allow-list literal are flags that only a redeploy can change. **What does not count:** numeric operational tunables read from the environment (rate limits, timeouts, pool and batch sizes, response-size caps); deployment configuration (ports, URLs, log level); for distributed software (a server others install and run themselves), operator-facing configuration — env vars or a config file the operator edits — which is deployment configuration, not a flag; and a structural or local-only bypass that is gated on the running environment per FLG-06 and locked in every other environment. An allow-list carried as a flag-service-evaluated JSON flag value is fine.
**Detect (Python/FastMCP):** `os.environ`, `os.getenv` or pydantic `BaseSettings` booleans or enums that switch a code path or select behavior, env-sourced allow-lists, or hardcoded user/tenant allow-list literals used for gating, excluding the carve-outs above. Count the in-scope toggles and allow-lists: none in env or code → PASS; all in env or code and none delivered through the flag service → FAIL; some delivered through the flag service and some not → PARTIAL.
**Detect (Java/Spring):** `@Value`, `@ConditionalOnProperty` or system-property toggles and allow-list constants used for gating, with the same counting and carve-outs.
**Detect (TypeScript/Node):** `process.env` booleans or enums used as behavior toggles, env-sourced allow-lists and allow-list constants used for gating, with the same counting and carve-outs.
**Breaking-risk:** caution — Moving a toggle to the flag service changes how it ramps and fails; the default when the flag service is unavailable must match today's behavior.
**Verifiability:** static

## Reference samples

### Typed flag registry + fail-OPEN behavior evaluation

```python
from app.flags.client import FeatureFlag, evaluate_feature_flag
# registry (one module; safe default fixes the value type)
USE_NEW_SEARCH_RANKER = FeatureFlag[bool](key="search-mcp-use-new-ranker", default=False)
# behavior gate: fails OPEN to default, flag service never on the critical path
if await evaluate_feature_flag(USE_NEW_SEARCH_RANKER):   # error/timeout ⇒ default(False)
    results = await new_ranker(...)
else:
    results = await legacy_ranker(...)
```

### ACCESS gate as FastMCP middleware, fail-CLOSED + hides gated tools

```python
_GATE_KEY = "example-mcp-beta-tools"
def _caller_allowed(ctx: str) -> bool:
    auth = get_http_headers().get("authorization")
    if not auth:                                  # fail CLOSED on missing/unparseable auth
        return False
    user_id = get_user_id_from_auth_header(auth)
    return bool(user_id) and check_feature_flag_access(user_id=user_id, flag_key=_GATE_KEY, default_value=False)   # default=False ⇒ deny
class BetaGate(Middleware):
    async def on_call_tool(self, ctx, call_next):
        if ctx.message.name in BETA_TOOLS and not _caller_allowed(ctx.message.name):
            return ToolResult(content=[TextContent(type="text", text=_BLOCKED_MESSAGE)])
        return await call_next(ctx)
    async def on_list_tools(self, ctx, call_next):   # hide gated tools from callers who lack access
        tools = await call_next(ctx)
        return tools if _caller_allowed("list_tools") else [t for t in tools if t.name not in BETA_TOOLS]
```

This sample is simplified: it collapses every denial into one `_BLOCKED_MESSAGE`, so on its own it would FAIL FLG-08. A conforming gate distinguishes a real deny from an evaluator failure — Sketch:

```python
result = check_feature_flag_access(user_id=user_id, flag_key=_GATE_KEY, default_value=False)   # ALLOWED | DENIED | EVAL_FAILED
if result == DENIED:
    return error("ff_denied", f"Not allow-listed for {_GATE_KEY}. Request access in <access-request channel>.")
if result == EVAL_FAILED:
    return error("ff_evaluation_failed", "The flag could not be evaluated. Retry, or escalate.")
```

---

**Cross-dimension references (not duplicated here):**
- Flag-service / AuthN credentials come from outside the repo (a secrets manager or runtime-injected environment), never a committed value — restates the Security & Authorization dimension's secrets rule; audit it there (security.md, SEC-10).
- Access gating is an authorization decision layered on top of real authz — tool-level authorization itself → Security & Authorization dimension.
- Gated tools appearing/disappearing on `list_changed` is a compatibility event → Versioning & Compatibility dimension.
- Evaluation-log sink and request / trace ID propagation details → Observability dimension.
