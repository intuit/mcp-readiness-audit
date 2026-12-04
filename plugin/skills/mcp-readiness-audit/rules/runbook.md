# RUN — Runbook & Support
Dimension: **Runbook & Support**.

Discovery/registration lives in the Hosting dimension (Discovery & Distribution).

Scope: keeping a live MCP healthy and supported after deploy — owner, on-call, incident triage, SLO/alerting, deprecation comms, support channels.

### RUN-01 · MUST · Uptime SLO per environment with alerting wired to observability signals
**Applies when:** the repo is an operated service (`00-index.md` → "Deployment model"). Distributed software → N/A (reason "distributed software: operator platform").
**Check:** An uptime SLO is monitored per environment, with alerting wired off the metrics and health signals from the Observability dimension (any monitoring backend). (The health-check + graceful shutdown requirement itself is owned by the Hosting dimension — this dimension owns monitoring it and responding when it fires. Uptime monitoring is a baseline expectation for a remote server.)
**Detect (Python/FastMCP & Java/Spring):** Alerts/SLOs-as-code in repo (Prometheus alert rules, Grafana / Datadog / other monitoring detector configs, SLO YAML such as OpenSLO); README/RUNBOOK documenting SLO targets per env (dev/staging/prod).
**Verifiability:** static (alert/SLO config in repo) + manual (live alert wiring, dashboards)

### RUN-02 · MUST · Named owner, on-call/escalation path, incident-response runbook, tested rollback
**Check:** A named owner and an on-call / escalation path exist, plus an incident-response runbook (symptoms → dashboards → first checks → rollback). The runbook's rollback step uses a tested rollback path, by any mechanism (the deploy/rollback mechanics are owned by the CI/CD & Releases dimension, CI-09).
**Detect (Python/FastMCP & Java/Spring):** RUNBOOK.md / README oncall or escalation sections; CODEOWNERS / owner metadata; runbook covering symptoms→dashboards→first checks→rollback; a rollback procedure naming how to return to the previous release (any tool, e.g. a Git revert, `helm rollback`, `kubectl rollout undo`, a deployment service's rollback).
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; PASS/FAIL outcomes are not re-judged):** **FAIL** if the repo has no file whose name contains `runbook` (case-insensitive) AND no file named `CODEOWNERS`. Otherwise → judgment, using these facts: the CODEOWNERS file is a *placeholder* if it has no non-comment line, or no line with an `@` handle, or any line matches `todo|tbd|fixme|changeme|placeholder|your-team|<…>|global-owner|\bowner[-_]?\d\b|@(org|your|my)[-_/]?(team|org|owner)|@example` (case-insensitive); and for the runbook note whether it mentions on-call/escalation, a rollback procedure (any mechanism), an SLO, and the count of `TODO`/`TBD` markers.
**Verifiability:** static (runbook/owner files in repo) + manual (live on-call rotation/schedule, rollback actually exercised)

> **RUN-03 (retired — scored under SEC):** the read-only identity/health debug tool is owned by SEC-17 (the Runbook dimension restates it). Detection detail for SEC-17: an `@mcp.tool` like `whoami`/`identity`/`health` returning resolved identity, auth/header type, masked credential value; verify it is read-only.

### RUN-04 · SHOULD · MCP gateway error contract documented for incident triage
**Applies when:** the server sits behind an MCP gateway.
**Check:** Triage docs know the MCP gateway error contract, for example: 413 (payload over the gateway size limit), 415 (non-JSON content-type), 401 (missing/expired/invalid bearer — check the `WWW-Authenticate` header), 429 (per-tool/method throttle), 503/504 (server unreachable / timed out). Where the gateway's logs or responses show that it generated an error itself rather than passing one on from the upstream server, that gives a fast first split during an incident. If the gateway does not retry, retry logic is the client's responsibility.
**Detect (Python/FastMCP & Java/Spring):** RUNBOOK/README triage section covering 413/415/401/429/503/504 and how to tell gateway-generated errors apart; grep `WWW-Authenticate`, a gateway error-code table.
**Verifiability:** static

### RUN-05 · SHOULD · Sunset communicated well ahead; old tools keep working for the whole deprecation window
**Check:** Sunset is communicated well ahead of removal and old tools keep working for the entire deprecation window. This dimension owns the breaking-change comms and support side; the deprecation/sunset policy itself (published deprecation window, removal date in the description, new-name-over-mutate) is owned by the Versioning & Compatibility dimension.
**Detect (Python/FastMCP & Java/Spring):** Deprecation notices in tool descriptions/CHANGELOG with removal dates and comms plan; deprecated tools still registered (not deleted) during the window; grep `deprecat`, `sunset` in tool defs and docs.
**Verifiability:** static (notices/CHANGELOG) + manual (comms actually sent to consumers)

### RUN-06 · MUST · Graceful degradation — design for graceful failure, not resumability
**Check:** Graceful degradation is treated as non-negotiable: a broken stream means the client re-issues the request, so the server is designed for graceful failure rather than relying on stream resumability.
**Detect (Python/FastMCP):** No reliance on resumable/stateful streams (grep `resumab`, event-store/replay-on-reconnect machinery on the MCP path → flag); error paths return structured errors rather than hanging or corrupting state.
**Detect (Java/Spring):** Same — no server-side stream-resumption state; SSE/stream handlers fail cleanly.
**Verifiability:** static

---
**Related rules in other dimensions:**
- Health-check endpoint + graceful shutdown requirement → Hosting dimension (hosting.md HST-03); this dimension only owns monitoring/alerting on it (RUN-01).
- Correlation / request ID threaded through every response → Observability dimension (observability.md OBS-07); the Runbook checklist repeats it but the mechanism is owned there.
- Deprecation/sunset policy details (published deprecation window, removal date in description, new-name-over-mutate) → Versioning & Compatibility dimension (versioning.md); RUN-05 keeps only the comms/support side.
- Discovery/registration surfaces → Hosting dimension (hosting.md HST-10).
