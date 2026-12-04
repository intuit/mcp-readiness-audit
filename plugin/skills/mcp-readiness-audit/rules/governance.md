# GOV — Governance & Accountability

Dimension: **Governance & Accountability**.

**Scope of this file:** these rules govern MCP servers whose tools can take **high-impact actions** or expose **regulated data**, in any industry and any jurisdiction. The dimension applies when the server exposes at least one tool that:

- moves money or other value (payments, refunds, credits, transfers, trades, orders);
- grants, changes or revokes access (roles, permissions, memberships, credentials, API keys);
- deletes, voids, purges, publishes or otherwise irreversibly changes records or data;
- acts in the outside world on someone's behalf (sends email or messages, files or signs documents, posts publicly);
- changes production infrastructure, deployments or configuration; or
- reads regulated data — personal, health, financial, payment-card, credential or otherwise classified data under the organization's data-classification policy — for one subject or in bulk.

If the server exposes none of these, report the whole file as N/A (state why). Individual rules narrow scope further through **Applies when**.

**Single-user local server.** A server that uses the stdio transport, acts only for the user who launched it, and calls downstream systems only with that user's own credentials has no second identity to separate duties from, no shared audit trail to keep, and no organization operating it. For such a server only two rules are scored: **GOV-02** (every tool declares a risk tier) and **GOV-04** (destructive writes are gated), where GOV-04 is satisfied either by the host's human-in-the-loop confirmation — the Tier 4 tool is annotated `readOnlyHint: false`, `destructiveHint: true` and nothing in the server suppresses or bypasses the host's confirmation — or by a TOOL-13 two-phase stage → confirm. Every other GOV rule is N/A with the reason "single-user local server". A server that also serves HTTP, acts for more than one user, or uses credentials other than the invoking user's own is not a single-user local server and is scored in full.

The rules are written as engineering controls, not as any one law. Accountability requirements for privileged actions — segregation of duties, attributable identities, approval of high-impact changes, tamper-evident audit trails, change management — appear in financial-reporting controls, information-security management standards, health and payment-card data rules, privacy law and AI regulation alike; "Regulatory mapping" at the end of this file lists where. Using an AI agent does not change these requirements. Enforcement lives in the MCP server, not the host: MCP itself cannot enforce these controls at the protocol level, and an MCP gateway does NOT enforce tool-level business authorization.

An audit under these rules is a readiness assessment. It is not a legal opinion, a regulatory attestation, or evidence of certification under any regime.

Tier vocabulary used below (each tool declares one tier; risk reflects data sensitivity and impact, not read vs. write): Tier 0 `public_knowledge`, Tier 1 `tenant_read`, Tier 1.5 `sensitive_read`, Tier 2 `preview`, Tier 3 `safe_write`, Tier 4 `destructive_write`, Tier 5 `bulk_export`. These names are the rulebook's reference vocabulary, not a required field or value set: a server may use its own field name and values, provided each value maps to one of these tiers (GOV-02).

**Operation risk-tier reference.** Reference only — idempotency key, reason code and preview-result expiry are stated controls that no rule below scores on its own.

| Tier | Reference name | Example operations (across domains) | Governance controls required (MUST) |
|---|---|---|---|
| 0 | `public_knowledge` | Docs, API snippets, code samples, public catalog lookup | No tenant auth; anonymous access permitted. Bulk/aggregate variants escalate to Tier 5. |
| 1 | `tenant_read` | Get issue, read ticket, list a project's deployments, look up an order, read a repository's settings | OAuth / scoped credential. Role-based access control. Audit log. |
| 1.5 | `sensitive_read` | Get payment method, read patient record, get employee profile, read a stored secret's metadata | OAuth / scoped credential. Role- and attribute-based access control. Data-classification attribute checked at call time (not just at tier assignment). Audit log. Field masking for personal and regulated data. |
| 2 | `preview` | Dry-run a deployment, diff a permission change, draft a message without sending, preview an order change | No mutation of the target. Preview-result expiry. Audit log. |
| 3 | `safe_write` | Update a contact, add a label, put an order on hold, scale a service within limits | Scoped write credential. Idempotency key. Audit log with effective actor. |
| 4 | `destructive_write` | Delete a repository, revoke a user's access, deploy to production, send an external message, publish, refund or cancel an order | Preview mandatory. Human approval required (structured approval). Idempotency key. Reason code. Full before/after audit. Effective actor recorded. Approver ≠ initiating agent identity (when agent-initiated). |
| 5 | `bulk_export` | Customer-list export, order-history export, audit-log export, bulk patient or employee records | Masking of personal and regulated fields. Volume limits. Approval for large exports. Retention and purge controls. Audit log. |

### GOV-01 · MUST · AI agents governed as privileged users for high-impact operations
**Check:** Any agent that can execute a high-impact write (see Scope: moving value, changing access, irreversible data changes, external actions, production changes) is governed with the same controls as a privileged human operator — segregation of duties, audit, change management and approval gates all apply.
**Applies when:** the server exposes high-impact write tools; else N/A.
**Detect (both stacks):** This is the umbrella control — evidenced by the presence of GOV-02..GOV-07 mechanisms on write tools. If write tools exist with no tiering/approval/audit scaffolding at all → FAIL here in addition to the specific rules.
**Breaking-risk:** caution — approval, audit and segregation-of-duties gates added to agent writes reject calls accepted today.
**Verifiability:** static
**Refs:** OWASP Top 10 for LLM Applications — LLM06 Excessive Agency · NIST SP 800-53 AC-6 (least privilege) · ISO/IEC 27001:2022 Annex A 8.2 (privileged access rights)

### GOV-02 · MUST · Every tool declares exactly one risk tier
**Check:** Every tool declares exactly one risk classification in code. The field name and values are the server's choice (`risk_tier` with the reference values `public_knowledge`, `tenant_read`, `sensitive_read`, `preview`, `safe_write`, `destructive_write`, `bulk_export` is one example; `riskLevel`, `tier` or an enum of the author's own names equally qualify), provided every value used maps to exactly one reference tier, in code or in documentation in the repo. A value that maps to no tier, or to more than one, fails. Below, "tier" means the mapped reference tier. The declared tier agrees with the tool's TOOL-04 annotations: `public_knowledge`, `tenant_read`, `sensitive_read` and `bulk_export` ⇒ `readOnlyHint: true`; `safe_write` and `destructive_write` ⇒ `readOnlyHint: false`; `destructive_write` ⇒ `destructiveHint: true` (`preview` is not constrained, since staging can write state). GOV-04/05 still judge Tier 4 by what the tool does.
**Detect (Python/FastMCP):** Find the per-tool classification field in tool decorators, annotations/meta, or a tool-registry module (e.g. `risk_tier`, `riskLevel`, `tier`, `operation_type`), then the mapping from its values to the reference tiers (identity when the reference names are used). Every `@mcp.tool` should carry one; missing on any tool → FAIL for that tool; a value with no mapping to a reference tier → FAIL; declared in docs only, not code → PARTIAL; tier and annotations contradict (e.g. `destructive_write` with `destructiveHint=False`, or a read tier with `readOnlyHint=False`) → FAIL for that tool.
**Detect (Java/Spring):** The classification field in `@Tool`/`@McpTool` annotations, tool spec builders, or a tool metadata enum/registry class, and its mapping to the reference tiers. Same FAIL/PARTIAL mapping, including the tier/annotation contradiction check.
**Detect (TypeScript/Node, Go):** the classification field in the tool's `annotations` / `_meta` object or a tool-registry module, and its mapping to the reference tiers; same mapping.
**Verifiability:** static

### GOV-03 · MUST · Tool-level scope check before every Tier 1–5 handler, with structured deny events
**Check:** Authorization is enforced at the tool level, not the server level: a shared scope check (for example a function or middleware that takes the caller's token and the tool's required tier) runs at the top of every Tier 1–5 handler, before the handler body. A `tenant_read`-scoped token invoking a `destructive_write` tool is rejected at the handler. Every denied call emits a structured deny event to the audit log. (A gateway validates the bearer token only — per-tool authorization stays with the server.) Where the identity token carries no fine-grained per-tool scope claims (e.g. RFC 9396 Rich Authorization Requests), the check validates the scope the token does carry, so a coarse token can still reach a handler that must reject it.
**Detect (Python/FastMCP):** a shared per-tool authorization helper, decorator or middleware keyed on tier or required scope (e.g. `require_scope`, a policy-engine call such as OPA or Cedar, `check_tier`; names vary). Verify it is called in every Tier 1–5 handler (or applied via middleware covering all tools) and that the deny path logs/emits an audit event. Server-level-only auth check with no per-tool tier enforcement → FAIL. Deny path silent (no audit emit) → PARTIAL.
**Detect (Java/Spring):** a shared check per tool method, `@PreAuthorize` per tool method, or a shared interceptor mapping tool → required tier. Blanket Spring Security on the endpoint only → FAIL.
**Breaking-risk:** caution — tokens whose scope lacks the required tier are rejected at tool handlers.
**Verifiability:** static
**Refs:** OWASP API Security Top 10 — API5 Broken Function Level Authorization · RFC 9396 · Open Policy Agent https://www.openpolicyagent.org/ and Cedar https://www.cedarpolicy.com/ (two ways to enforce per-tool scopes)

### GOV-04 · MUST · Preview → commit with a human segregation-of-duties gate for destructive writes
**Check:** Tier 4 `destructive_write` tools require a mandatory preview and are unreachable without a valid approval. The agent identity MUST NOT traverse preview → commit in a single uninterrupted chain — explicit human confirmation is the segregation-of-duties gate (no single identity, human or agent, both initiates and approves a high-impact action; an agent that can both propose and commit such a change is a control failure). Human oversight of high-impact actions is the conservative, defensible default: automated execution of such an action requires documented, structured approval.
**Applies when:** the server has Tier 4 destructive-write tools; else N/A. **Tier 4 is determined by what the tool does, not by the tier the server declares:** any tool that refunds, voids, cancels, deletes, purges, revokes access, publishes, sends an external communication, deploys to production, or places/commits an order or other irreversible effect is Tier 4 for this rule even when declared at a lower tier — evaluate it here and record the declared-vs-actual mismatch in the finding's note. For a single-user local server the host's confirmation or a TOOL-13 stage → confirm satisfies this rule (see Scope).
**Detect (all stacks):** For each Tier 4 tool: grep for a paired preview tool and for an approval parameter validated before mutation (`approvalToken`, `approval_token`, `approval_id`). Commit tool callable with no approval check → FAIL. Preview exists but commit doesn't require the approval → FAIL. Approval checked but nothing prevents the same agent chain from self-approving → see GOV-05.
**Breaking-risk:** breaking — destructive tools gain a mandatory preview and approval step, changing the commit call pattern and signature.
**Verifiability:** static (gate code present) + manual (that a human actually interrupts the chain at runtime — evidence needed)
**Refs:** NIST SP 800-53 AC-5 (separation of duties) · ISO/IEC 27001:2022 Annex A 5.3 (segregation of duties) · EU AI Act (Regulation (EU) 2024/1689) Art. 14 (human oversight) · OWASP Top 10 for LLM Applications — LLM06 Excessive Agency · MCP spec 2026-07-28 Security & Trust & Safety https://modelcontextprotocol.io/specification/2026-07-28#security-and-trust-safety

### GOV-05 · MUST · Structured, system-captured approval for Tier 4–5 commits
**Check:** Documented approval is a structured, system-captured approval record (workflow engine or signed audit-store entry) tied to the specific operation — carrying approving userId, toolName, input hash, and expiry. When the change was proposed by an agent, the commit tool validates the approval and enforces `approver != initiating agentId` (the segregation-of-duties check against self-approval); when the change was proposed directly by a human with no agent in the path, this specific check is N/A for that call (there is no agentId to compare), but the structured approval is still required. An informal chat-message "go ahead" or an engineer's config flag is NOT documented approval and fails regardless of caller type.
**Applies when:** Tier 4–5 tools exist; else N/A. As in GOV-04, a tool is Tier 4 by what it does, not by its declared tier; a mislabelled tool is evaluated here. Where the organization has no platform standard for the approval mechanism, a server-side approval-token gate is the expected shape and passes. N/A for a single-user local server (see Scope).
**Detect (all stacks):** In the commit path, grep for validation of approval fields (approver/userId, toolName binding, input hash comparison, expiry check) and, for agent-initiated proposals, an explicit `approver != agentId` / self-approval rejection. Boolean "approved" flag or config toggle standing in for an approval record → FAIL regardless of caller type. Approval validated but no approver≠agent check on an agent-proposed commit → PARTIAL.
**Breaking-risk:** breaking — commit tools require a structured approval, changing the confirmation handshake and request shape.
**Verifiability:** static
**Refs:** NIST SP 800-53 AC-5 · NIST SP 800-53 AU-10 (non-repudiation)

### GOV-06 · MUST · Effective actor identity on every audit record; reject Tier 3–5 without any actor identity
**Check:** Not every call is agent-initiated — a human or service calling the MCP tool directly is identified by `humanPrincipalId` (or a service identity) alone, with no `agentId` at all. `agentId` is populated only when the call IS agent-initiated (autonomous, or on behalf of a human via delegation/impersonation); when it is, the audit record MUST carry both `agentId` and `humanPrincipalId` (authenticated via the caller's identity token) — recording only the agent identity breaks the authorization chain. The actual MUST: Tier 3–5 calls are rejected before the tool runs only when **no effective actor identity is present at all** (neither `agentId` nor `humanPrincipalId`/service identity) — not whenever `agentId` specifically is absent. Field names are illustrative; any names carrying the same two identities pass.
**Applies when:** always within this dimension's scope, except N/A for a single-user local server (see Scope).
**Detect (Python/FastMCP):** Grep the agent and human/service identity fields (e.g. `agentId`/`agent_id`, `humanPrincipalId`/`human_principal_id`/`principal`/`sub`) in the audit-event builder and in request-context extraction (identity-token parsing). Verify write-tool handlers (Tier 3–5) reject only when BOTH identities are absent — rejecting solely for missing `agentId` on a legitimately direct (non-agent) call fails clause 3 (over-broad enforcement). An agent-initiated audit event with only one identity fails clause 1. No rejection when both identities are missing on a write fails clause 2.
**Detect (Java/Spring):** Same greps in the audit event POJO/builder and auth filter; check the interceptor rejects Tier 3–5 only when both the agent claim and the human/service claim are missing — a blanket "reject if no agentId" check regardless of caller type fails clause 3.
**Scoring (counting test):** evaluate three clauses — (1) every agent-initiated audit event carries both the agent and the human/service identity; (2) Tier 3–5 calls are rejected when neither identity is present; (3) direct (non-agent) calls are not rejected merely for a missing agent identity. **PASS** if all three hold; **PARTIAL** if at least one holds and at least one fails (cite one of each); **FAIL** if none holds.
**Breaking-risk:** caution — Tier 3-5 calls with no actor identity, accepted today, are rejected before running.
**Verifiability:** static
**Refs:** NIST SP 800-53 AU-3 (content of audit records) · OWASP Non-Human Identity Top 10 — NHI9 https://owasp.org/www-project-non-human-identities-top-10/

### GOV-07 · MUST · Immutable in-server audit event per Tier 1–5 call, with the minimum field set
**Check:** An immutable tool-call audit event is emitted from inside the MCP server for every Tier 1–5 invocation, durably written to an audit sink (an audit service, a SIEM, or append-only/WORM storage). A gateway typically does not forward the agent identity downstream — when the call is agent-initiated, the MCP audit event is the only record connecting the agent to tool semantics, so it MUST NOT be skipped in that case. The trace ID is actively extracted from the request (W3C Trace Context `traceparent`, or the tracing system's own header) into every event — it is not automatic. Minimum fields: agent identity (when agent-initiated — omitted for direct human/service calls) · human principal (or service identity for non-agent calls) · toolName · the tool's risk tier (the GOV-02 field) · inputHash · policyDecision (approved/denied/escalated, with reason) · approval reference (Tier 4–5) · result summary · responseCode · idempotencyKey (Tier 3–5) · trace ID · tenant · environment · timestamp. Denied and escalated calls are logged with the same fields. Audit trails are complete and tamper-evident — what action was taken, what data was accessed, which authorization chain approved it, and what the output was; audit expectations for AI-initiated actions are still forming across regimes, so over-logging is the correct posture. (Where the organization publishes no audit-event schema, writing directly to the audit sink against this field list is the minimum viable path and passes.)
**Applies when:** always within this dimension's scope, except N/A for a single-user local server (see Scope).
**Detect (Python/FastMCP):** Grep for an audit emit in shared tool middleware/decorator (not per-tool ad hoc), an audit-service / SIEM / append-only sink, and extraction of the trace ID from request headers (`traceparent`, `trace_id`, `traceId`, a tracing SDK's context). Compare the emitted field set against the list — count the four key fields — agent identity (agent-initiated events only; a directly-initiated event counts it as present), human principal, trace ID, `policyDecision`: all four present on the emitted event → PASS-shape (still capped at PARTIAL below when the evidence is config-only); at least one present and at least one missing → PARTIAL (cite one of each); none present, or audit only in gateway/access logs with nothing in-server → FAIL. Missing only lesser fields from the list → PARTIAL. **Score as PARTIAL, not PASS, when the only evidence is a log appender/forwarder to the audit sink configured in code** — a forwarder config means events are shipped; whether they reach the immutable audit sink and are queryable there is runtime evidence that requires MANUAL confirmation.
**Detect (Java/Spring):** Grep audit logger/appender config (SIEM forwarder, logback appender) plus the event builder field set; same mapping. Same PARTIAL-on-config-only scoring rule applies.
**Verifiability:** static (emit code + field set → PARTIAL at best) + manual (runtime confirmation that events reach the audit sink and are durable/tamper-evident → required for PASS)
**Refs:** NIST SP 800-53 AU-2, AU-3, AU-9 (event logging, record content, protection of audit information) · ISO/IEC 27001:2022 Annex A 8.15 (logging) · EU AI Act Art. 12 (record-keeping) · W3C Trace Context https://www.w3.org/TR/trace-context/ · NSA/CISA MCP security (Jun 2026) https://media.defense.gov/2026/Jun/02/2003943289/-1/-1/0/CSI_MCP_SECURITY.PDF

### GOV-08 · MUST · Security approval gates autonomous agents; record autonomous=true
**Check:** Autonomous / headless agents have the organization's security approval before Tier 3–5 production access, enforced as a connection-level gate. When no human principal is in the delegation chain (the call carries an agent or service identity and no `humanPrincipalId`), `autonomous=true` is recorded in the audit event (the agent's trace is then the only explanation of why it acted).
**Applies when:** autonomous/headless agents can reach Tier 3–5 tools; else N/A.
**Detect (all stacks):** Static half: grep for the connection-level gate and for `autonomous` being set in the audit event when no human principal is in the delegation chain; absent → FAIL the static half. Manual half: security-approval completion itself is external — report as "evidence needed" (link/ticket), never guessed.
**Breaking-risk:** caution — autonomous agents without security approval lose Tier 3-5 production access.
**Verifiability:** static + manual

### GOV-09 · MUST · Environment separation; test, simulate and data-reset tools reject in production
**Check:** Dev/staging/test MCP profiles never hold production credentials or reach production service routes. Test, simulate or data-reset tools are environment-gated and reject in production.
**Detect (Python/FastMCP):** Inspect env profiles/config (`config/*.yaml`, running-environment setting such as `APP_ENV`): prod secrets or prod base-URLs reachable from dev/staging/test profiles → FAIL. For any test, simulate or data-reset tool, grep an explicit environment guard that raises/denies when env == prod; missing → FAIL.
**Detect (Java/Spring):** Inspect `application-*.yml` per Spring profile for prod credentials/routes in non-prod profiles; grep `@Profile` / env checks on test, simulate or data-reset tools.
**Breaking-risk:** caution — test, simulate and data-reset tools and non-production credentials stop working against production.
**Verifiability:** static
**Refs:** ISO/IEC 27001:2022 Annex A 8.31 (separation of development, test and production environments)

### GOV-10 · MUST · Bulk/aggregate reads escalate to Tier 5 with export controls
**Check:** Bulk / aggregate variants of tenant reads escalate to Tier 5 (`bulk_export`) and apply masking of personal and regulated fields, volume limits, approval for large exports, and retention/purge controls. (This includes bulk variants of Tier 0 public tools.)
**Applies when:** the server exposes bulk/list/export variants of reads; else N/A.
**Detect (all stacks):** For each bulk/export/list-all tool: check declared tier is 5/`bulk_export`, grep masking helpers (`mask`, `redact`) on personal and regulated fields, a page/row/volume limit, an approval requirement for large exports, and retention/purge logic or config. Bulk tool declared `tenant_read` → FAIL. Tier right but no masking or no volume limit → FAIL that control; missing retention/purge only → PARTIAL.
**Breaking-risk:** breaking — bulk reads gain masking, volume limits and approvals, changing returned values and rejecting large exports.
**Verifiability:** static (masking/limits/approval code) + manual (retention/purge execution — evidence needed)
**Refs:** ISO/IEC 27001:2022 Annex A 8.11 (data masking), 8.12 (data leakage prevention) · OWASP Top 10 for LLM Applications — LLM02 Sensitive Information Disclosure

### GOV-11 · MUST · Least-privilege, individually attributable agent credentials
**Check:** Agents have scoped, time-bound credentials — never inherited user credentials (delegation over impersonation is the safer audit posture). Individual, attributable credentials: shared service accounts cannot produce an attributable audit trail (a shared `ops-bot@` account issuing refunds or deleting records is an untraceable privileged action). Every agent gets its own registered identity.
**Applies when:** always within this dimension's scope, except N/A for a single-user local server (see Scope).
**Detect (all stacks):** Grep credential/identity config for a shared service account used across agents, or downstream calls made with a raw inherited end-user token instead of a delegated/scoped credential → FAIL. Static analysis sees the wiring only; identity registration itself is external.
**Verifiability:** static + manual (identity registration/issuance — evidence needed)
**Refs:** NIST SP 800-207 https://csrc.nist.gov/pubs/sp/800/207/final · NIST SP 800-207A https://csrc.nist.gov/pubs/sp/800/207/a/final · OWASP Non-Human Identity Top 10 https://owasp.org/www-project-non-human-identities-top-10/ · NIST SP 800-53 AC-2 (account management)

### GOV-12 · MUST · Change management applies to AI-driven high-impact changes
**Check:** Change-management controls apply to the server's high-impact tools, and to changes those tools make, the same as to any other production change: reviewed, approved, versioned, traceable. (This is a control dimension where nearly everything is MUST.)
**Detect (all stacks):** Static half: repo shows PR review requirements (CODEOWNERS, branch protection config if vendored), versioned releases/changelog, CI gating on the deploy path. Manual half: the review/approval process itself — evidence needed.
**Verifiability:** static + manual
**Refs:** ISO/IEC 27001:2022 Annex A 8.32 (change management) · NIST SP 800-53 CM-3 (configuration change control)

### GOV-13 · SHOULD · Impact thresholds at the tool-handler level
**Check:** Impact thresholds are enforced in the handler, measured in whatever unit fits the domain — an amount of money, a number of records or recipients, a share of users or hosts affected. Below the threshold the action may auto-approve; above it, explicit per-operation approval is required (e.g. a refund under a floor auto-approves; a bulk delete over N records or a message to more than N recipients pauses for sign-off).
**Applies when:** tools act on a variable quantity (amount, record count, recipient count, blast radius); else N/A.
**Detect (all stacks):** Grep amount/count/threshold comparisons in write handlers (`threshold`, `max_amount`, `max_records`, `max_recipients`, `materiality`, floor constants) branching to auto-approve vs. approval-required. Absent on such tools → FAIL at SHOULD level (reported as a SHOULD gap, never a MUST violation).
**Breaking-risk:** caution — operations above the threshold now require approval instead of auto-executing.
**Verifiability:** static

### GOV-14 · SHOULD · Ship playbooks that put the safe sequence and stop gates into runtime context
**Check:** Playbooks (via the `@prompt` construct or a `get_playbook` tool) encode the correct sequence, stop gates, confirmation requirements and governance controls into runtime context — guidance layered on top of, never a substitute for, the tool-level gate.
**Detect (Python/FastMCP):** Grep `@mcp.prompt` / `@prompt` definitions or a `get_playbook` tool covering the destructive-write flows.
**Detect (Java/Spring):** Grep prompt registrations in the MCP server spec / prompt provider beans.
**Detect (TypeScript/Node):** Grep `registerPrompt(` definitions or a `get_playbook` tool covering the destructive-write flows.
**Verifiability:** static

### GOV-15 · SHOULD · Periodic recertification and a documented kill-switch/RTO for agent identities
**Check:** The server supports periodic recertification (quarterly/annual) of the agent identities it exposes, and a documented kill-switch with a defined RTO — how fast an anomalous agent can be shut down and what the rollback state is.
**Detect (all stacks):** Static half: grep runbook/docs for kill-switch procedure + RTO and a disable mechanism in code/config (deny-list, master gate). Recertification execution is an external access-review process — evidence needed.
**Verifiability:** static + manual
**Refs:** OWASP Non-Human Identity Top 10 — NHI2 improper offboarding, NHI4 overprivileged, NHI9 human-vs-NHI attribution https://owasp.org/www-project-non-human-identities-top-10/ · ISO/IEC 27001:2022 Annex A 5.18 (access rights)

### GOV-16 · MUST · Applicable regulations identified and governance review recorded
**Check:** Before build or launch, any MCP server exposing Tier 3 (`safe_write`) or higher tools, or Tier 1.5 / Tier 5 reads of regulated data, has a recorded review with the organization's risk, compliance or privacy function that (a) names the regulations and frameworks that apply to the data and actions involved (for example financial-reporting controls, privacy law, health-data or payment-card rules, AI regulation, sector rules — see "Regulatory mapping"), and (b) registers the use of AI agents in those processes for disclosure and review. This is a governance/process gate in addition to, not a substitute for, the engineering controls elsewhere on this dimension.
**Applies when:** the server exposes any Tier 3+ tool, or any Tier 1.5 / Tier 5 tool, per the tier vocabulary; else N/A.
**Detect (all stacks):** no static detection — this is an external governance artifact, not code. Evidence is the recorded review (ticket, register entry or link), not repo content.
**Verifiability:** manual
**Refs:** ISO/IEC 27001:2022 Annex A 5.31 (legal, statutory, regulatory and contractual requirements) · ISO/IEC 42001 (AI management system) · NIST AI Risk Management Framework (GOVERN function) https://www.nist.gov/itl/ai-risk-management-framework

### GOV-17 · MUST · Non-bulk reads that return personal or regulated data are Tier 1.5 and mask it in the response
**Check:** A read tool that is not a bulk/export variant but returns personal data or regulated identifiers (payment-card and bank-account numbers, national / tax identifiers, health identifiers, contact details, names, addresses, dates of birth) is declared Tier 1.5 `sensitive_read`, not `tenant_read`, and applies field-level masking to the response before returning it: identifiers masked to their last four characters, secrets redacted whole, a full value returned only where the tool's purpose requires it and the caller is authorized for it. The data-classification attribute (per the organization's data-classification policy) is checked at call time, not only when the tier is assigned. Tenant/company/account ids are tenant identifiers, not personal data, and are not required to be masked. This is distinct from SEC-24 (what reaches logs and traces), TOOL-36 (error text) and GOV-10 (bulk/aggregate reads) — do not double-score; a log/trace masking hook (e.g. a tracing client's `mask=` helper, which is log-and-trace only) is NOT evidence for this rule.
**Applies when:** the server exposes any non-bulk read tool whose response can contain personal data or regulated identifiers; else N/A (give the reason).
**Detect (all stacks):** For each read tool, trace the response model / handler return for personal or regulated fields (e.g. `accountNumber`, `cardNumber`, `iban`, `taxId`, `nationalId`, `ssn`, `patientId`, `dateOfBirth`, `email`, `phone`, `firstName`/`lastName`, `addressLine*`, `nameOnCard`, `securityCode`). Declared `tenant_read` (or no tier) while returning such fields → FAIL (mis-tiered). Declared `sensitive_read` but the fields reach the response raw, with no masking/redaction step in the response path (grep `mask`, `redact`, last-four helpers on those fields) → FAIL. Masking present but no data-classification / attribute check at call time → PARTIAL. Masking applied in the response path and a call-time classification check → PASS. Payment-method, contact, profile, patient and employee reads are the usual candidates.
**Breaking-risk:** breaking — personal and regulated identifiers in read responses are masked, changing values clients receive.
**Verifiability:** static (declared tier, masking in the response path) + manual (which fields are personal or regulated per the organization's data classification — evidence needed)
**Refs:** ISO/IEC 27001:2022 Annex A 8.11 (data masking) · OWASP API Security Top 10 — API3 Broken Object Property Level Authorization · OWASP Top 10 for LLM Applications — LLM02 Sensitive Information Disclosure

---

**Cross-dimension references (not duplicated here):**
- Identity-token mechanics and the full audit-event field semantics → Security & Authorization dimension (security.md).
- The per-tool risk tier is defined only here (GOV-02). The related MCP Tools rules are TOOL-04 (behavioral annotations) and TOOL-13 (stateless two-phase stage → confirm), which GOV-04's preview → commit builds on; both are in tools.md.
- Audit sink and trace ID propagation details → Observability dimension.
- Per-tool/method rate-limiting may be enforced by an MCP gateway (429 before the server), along with a request-size limit (413) and a content-type check (415) — confirm the gateway covers it before removing an existing in-server throttle. The gateway does NOT do tool-level business authorization (that stays GOV-03).
- An MCP registry / catalog is a control-plane record with a publish/approval workflow — the fleet-level discovery/approval record; it does NOT touch requests in flight. Where a mesh, gateway and registry all exist, they are complementary layers, not substitutes.

## Regulatory mapping (informative)

This table shows where the controls above support common regimes, so a team in any jurisdiction or industry can see why a rule matters to them. It is **informative only**: it does not change any rule's level or score, it is not exhaustive, and passing these rules does not establish compliance with any regime. Which regimes apply is decided by the organization (GOV-16); verify clause references against the current text of each source.

| Regime | Where it applies | Requirements these rules support | Rules |
|---|---|---|---|
| ISO/IEC 27001:2022 (Annex A) | Any organization; information-security management | 5.3 segregation of duties, 5.18 access rights, 5.31 legal and regulatory requirements, 8.2 privileged access, 8.11 data masking, 8.15 logging, 8.31 environment separation, 8.32 change management | GOV-01 … GOV-17 |
| ISO/IEC 42001 · NIST AI RMF | Any organization; AI management and AI risk | Governance, accountability and human oversight of AI systems; impact assessment | GOV-01, GOV-04, GOV-08, GOV-16 |
| EU AI Act (Regulation (EU) 2024/1689) | AI systems placed on or used in the EU market (obligations depend on risk class) | Art. 12 record-keeping; Art. 14 human oversight | GOV-04, GOV-05, GOV-07 |
| NIST SP 800-53 | US federal systems; widely used as a control catalogue elsewhere | AC-2, AC-5, AC-6, AU-2, AU-3, AU-9, AU-10, CM-3 | GOV-01, GOV-04 … GOV-07, GOV-11, GOV-12 |
| SOC 2 (AICPA Trust Services Criteria) | Service organizations reporting to customers | Logical access, monitoring and change-management criteria | GOV-03, GOV-06, GOV-07, GOV-11, GOV-12 |
| Financial-reporting internal controls (e.g. US SOX §404, Japan J-SOX, and equivalents) | Companies whose systems affect financial reporting | IT general controls: access, segregation of duties, change management, audit trail | GOV-01 … GOV-07, GOV-11, GOV-12, GOV-13 |
| PCI DSS v4.0 | Systems that store, process or transmit payment-card data | Restricting access by need to know; logging and monitoring; masking card numbers on display | GOV-03, GOV-07, GOV-10, GOV-17 |
| Health-data rules (e.g. US HIPAA Security Rule) | Systems handling health information | Access control; audit controls; minimum necessary disclosure | GOV-03, GOV-06, GOV-07, GOV-10, GOV-17 |
| Privacy law (e.g. EU/UK GDPR, India DPDP Act, Brazil LGPD) | Systems processing personal data | Data minimisation; security of processing; accountability and records | GOV-06, GOV-07, GOV-10, GOV-16, GOV-17 |
| Financial-sector operational resilience (e.g. EU DORA) | Financial entities and their ICT providers | ICT risk management: access control, change management, logging, incident response | GOV-07, GOV-09, GOV-11, GOV-12, GOV-15 |

## Further reading

- OWASP Top 10 for LLM Applications (LLM06 Excessive Agency) and OWASP Top 10 for Agentic Applications https://genai.owasp.org/
- NIST SP 800-53 Rev. 5 https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final
- The organization's own policies on AI use, data classification, human oversight and regulatory scope.
