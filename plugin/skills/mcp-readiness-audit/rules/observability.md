# OBS — Observability
Dimension: **Observability**.

### OBS-01 · MUST · W3C Trace Context propagated in `_meta`
**Check:** W3C Trace Context (SEP-414) carried in `_meta`: `traceparent`, `tracestate`, `baggage` propagated so traces correlate across SDKs and gateways (e.g. `{"_meta": {"traceparent": "00-...-01"}}`).
**Detect (Python/FastMCP):** Grep for `traceparent`, `tracestate`, `baggage`, `_meta` propagation; OTel propagator config (`OTEL_PROPAGATORS` containing `tracecontext,baggage`); `opentelemetry.propagate` usage on the MCP request path.
**Detect (Java/Spring):** `W3CTraceContextPropagator` / `ContextPropagators` bean, Spring Sleuth/OTel starter config (`otel.propagators=tracecontext,baggage`); grep `traceparent` handling in MCP handlers.
**Detect (TypeScript/Node):** `@opentelemetry/api` propagation of `traceparent` / `tracestate` / `baggage` from `_meta`, OTel propagator config (`OTEL_PROPAGATORS`); grep `traceparent` handling in MCP handlers.
**Verifiability:** static

### OBS-02 · MUST NOT · Legacy logging control — per-request logLevel honored, no unsolicited log notifications
**Check:** `logging/setLevel` is removed. Logging goes to stderr for stdio and OpenTelemetry for cloud. Per-request log level is set via `io.modelcontextprotocol/logLevel` in `_meta`; servers MUST NOT emit `notifications/message` for requests that omit it. Do not double-score with VER-02 (dependence on removed features, including logging): OBS-02 owns the per-request logLevel / unsolicited-notification behavior.
**Detect (Python/FastMCP):** Grep `logging/setLevel`, `set_level`, `notifications/message`, `send_log_message` → FAIL if `setLevel` handler exists or log notifications are emitted unconditionally; look for `io.modelcontextprotocol/logLevel` handling in `_meta`.
**Detect (Java/Spring):** Grep `logging/setLevel` handler registration, `LoggingMessageNotification` emitted without checking request-scoped logLevel → FAIL.
**Detect (TypeScript/Node):** Grep `logging/setLevel`, `SetLevelRequestSchema`, `sendLoggingMessage(` → FAIL if a setLevel handler exists or log notifications are emitted unconditionally; look for `io.modelcontextprotocol/logLevel` handling in `_meta`.
**Breaking-risk:** caution — Removing `logging/setLevel` and unsolicited log notifications makes calls or listeners that rely on them fail or go silent.
**Verifiability:** static

### OBS-03 · MUST · Emits metrics and distributed traces to an observability backend, with trace-context propagation and correlation-header capture
**Applies when:** the repo is an operated service (`00-index.md` → "Deployment model") that serves an HTTP transport. Stdio-only servers and distributed software → N/A (reason "no operated HTTP service: the operator's telemetry applies").
**Check:** Emits metrics and distributed traces to an observability backend (any vendor; e.g. OpenTelemetry/OTLP, Prometheus, Datadog, CloudWatch), propagates trace context (e.g. W3C `tracecontext,baggage`, or the backend's equivalent), and captures the correlation headers (request / trace ID, tenant ID, user ID — whatever names the organization's gateway or load balancer injects); health/metrics endpoints excluded from tracing.
**Detect (Python/FastMCP):** env/deployment config or code: tracing enabled (e.g. `OTEL_SDK_DISABLED: "false"` or the SDK's enable flag), an exporter endpoint (e.g. `OTEL_EXPORTER_OTLP_ENDPOINT`), propagators (e.g. `OTEL_PROPAGATORS: "tracecontext,baggage"`), header capture (e.g. `OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST` listing the correlation headers), health/metrics exclusions (e.g. `OTEL_PYTHON_EXCLUDED_URLS: "health,metrics"`); a metrics client or vendor agent (e.g. `prometheus_client`, `opentelemetry-sdk` metrics, `ddtrace`, CloudWatch embedded metrics) in requirements/pyproject. **Score as PARTIAL, not PASS, on config-only evidence** — telemetry enabled in config means it is configured; whether metrics and traces actually reach the backend is runtime behavior that cannot be confirmed from code alone.
**Detect (Java/Spring):** a Micrometer registry or OTel exporter for the chosen backend (e.g. `micrometer-registry-prometheus`, `micrometer-registry-datadog`, OTLP exporter config in application.yml), `management.metrics`/actuator exposure; tracing exclusions for `/health`/`/metrics`. Same PARTIAL-on-config-only rule applies.
**Detect (TypeScript/Node):** `@opentelemetry/sdk-node` with an exporter and the same `OTEL_*` env config, or a vendor SDK; a metrics client (e.g. `prom-client`); tracing exclusions for `/health`/`/metrics`. Same PARTIAL-on-config-only rule applies.
**Reference shape — OpenTelemetry env block (one backend among many):**

```yaml
OTEL_SDK_DISABLED: "false"
OTEL_EXPORTER_OTLP_ENDPOINT: "http://<collector>:4317"
OTEL_PROPAGATORS: "tracecontext,baggage"
OTEL_INSTRUMENTATION_HTTP_CAPTURE_HEADERS_SERVER_REQUEST: "x-request-id,<tenant-header>,x-user-id"   # e.g. a tenant header your gateway sets
OTEL_PYTHON_EXCLUDED_URLS: "health,metrics"
```

**Verifiability:** static (configuration presence → PARTIAL) + manual (runtime confirmation that metrics and traces reach the backend → PASS)

### OBS-04 · MUST · Per-tool metrics — latency, error rate, call volume per Mcp-Name, mapped to gen_ai.*
**Applies when:** as OBS-03 — an operated service that serves an HTTP transport. Stdio-only servers and distributed software → N/A (reason "no operated HTTP service: the operator's telemetry applies").
**Check:** Metrics emitted per `Mcp-Name` (tool): latency, error rate, tool-call volume; mapped to `gen_ai.*` OpenTelemetry attributes so dashboards are portable. (A gateway can meter the same volume from the `Mcp-Method` / `Mcp-Name` headers without parsing bodies — SRV-06.)
**Detect (Python/FastMCP):** Grep metric emitters tagged by tool name (`labels(tool=`, `Mcp-Name`, `gen_ai.`); counters/histograms in the tool wrapper.
**Detect (Java/Spring):** Micrometer `Counter`/`Timer` tagged with tool name; grep `gen_ai.` attribute keys, `Mcp-Name` tag usage.
**Detect (TypeScript/Node):** `prom-client` / OTel meters tagged with tool name; grep `gen_ai.` attribute keys, `Mcp-Name` tag usage.
**Verifiability:** static (emission in repo) + manual (dashboards showing per-tool latency/error/volume)

### OBS-05 · MUST · Secure, redacted logging keyed by a request / trace ID — no secrets, no backend topology
**Check:** Logging is redacted and keyed by a request / trace ID; `api_key`/`token`/`secret`/`password` values redacted; secrets and backend topology never logged. (Full secret-handling and topology-disclosure rules live in the Security & Authorization dimension.)
**Detect (Python/FastMCP):** Grep for a redaction helper/filter covering `api_key|token|secret|password`; logger context binding of the request / trace ID; FAIL on `logger.*(.*api_key|.*password|.*token)` logging raw values or logging backend hostnames/connection strings.
**Detect (Java/Spring):** Logback/Log4j masking converters or redaction filters; MDC put of the request / trace ID; FAIL on log statements interpolating credentials or datasource URLs.
**Detect (TypeScript/Node):** logger redaction config (e.g. pino `redact`); request / trace ID bound to every log line; FAIL on log statements interpolating credentials or connection strings.
**Verifiability:** static

### OBS-06 · SHOULD · Monitor with the MCP gateway's per-method and per-tool log fields
**Applies when:** the repo shows the server is fronted by an MCP gateway (gateway evidence as defined in HST-06's Decision procedure). Otherwise N/A with reason "no MCP gateway".
**Check:** Where gateway/proxy access logs record the MCP method (e.g. `tools/call`, `resources/list`, `resources/read`) and tool name, monitoring and triage use them: queries or dashboards grouped by status, MCP method and tool name, and — where the gateway records it — whether an error came from the gateway itself (e.g. 413/415/401, with its reason) or from the upstream server.
**Detect (Python/FastMCP & Java/Spring):** Grep runbook / docs / dashboards-as-code / saved log queries for the MCP method and tool name as the gateway logs them.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; any outcome other than "judgment" is not re-judged):** 1. **N/A** (reason "no MCP gateway") if the repo has no gateway evidence (HST-06's definition). 2. **PASS** if any non-test runbook, documentation, dashboards-as-code or saved-query file contains both a reference to the MCP method — a match of `(?i)mcp[_-]?method`, the spec's `Mcp-Method` header name — and a reference to the tool name — a match of `(?i)mcp[_-]?name`, the spec's `Mcp-Name` header name — or a field list the runbook documents as the gateway's record of the MCP method and tool name. Otherwise **MANUAL (unverified)** — which queries triage actually uses lives in the log platform: ask for the saved queries or dashboards.
**Verifiability:** static (queries/runbook in repo) + manual (live log-platform usage)

### OBS-07 · SHOULD · Single tool middleware with redaction, correlation id, fail-closed gate
**Check:** Every tool is wrapped in a single decorator/middleware that logs tool name, env, redacted inputs, the authenticated caller, status, latency, and error code, and threads a correlation/trace id through every response — with a fail-closed access gate in the same middleware.
**Detect (Python/FastMCP):** Grep for a shared decorator or middleware (e.g. a shared logging middleware or decorator) applied to all `@mcp.tool` functions; verify it covers redaction (`api_key,token,secret,password`), timing, and an access check that denies by default; FAIL/PARTIAL if some tools are unwrapped.
**Detect (Java/Spring):** AOP aspect / `HandlerInterceptor` / servlet filter on the MCP tool path doing structured logging + auth gate; check every `@Tool`/handler is covered.
**Detect (TypeScript/Node):** one shared wrapper or middleware on every `registerTool` handler doing structured logging + auth gate; check every tool is covered.
**Reference shape — a shared tool wrapper (any name):**

```python
@logged_tool   # e.g. a shared logging middleware or decorator: tool_start/tool_end · redact {api_key,token,secret,password} · time · correlation id · deny by default
async def order_get(...): ...
```

**Breaking-risk:** caution — A fail-closed access gate in the middleware may reject callers accepted today; added correlation id is additive.
**Verifiability:** static
**Refs:** OWASP MCP Top 10 — MCP08 Lack of Audit and Telemetry (a per-call record of who invoked which tool, with what outcome) · OWASP Logging Cheat Sheet

---
**Related rules in other dimensions:**
- Detailed secret-handling / backend-topology non-disclosure requirements → Security & Authorization dimension (security.md); OBS-05 keeps only the logging-side MUST stated in this dimension.
