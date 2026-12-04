# MCP Readiness Audit — Report Template

Render the audit report in this structure. Keep it terminal-friendly markdown; no HTML.

---

# MCP Readiness Audit — `<repo-name>`

**Overall compliance: NN%** (MUST-weighted) · **X MUST violations** · **Y need manual evidence** · **Z not-scored items** (SHOULD rules with a breaking fix)
**Verdict:** <one line — e.g. "Protocol/transport shape is solid; the gaps are concentrated in write safety and abuse protection.">

**Repo profile:** <stack> · <server/client/both, standalone/co-located> · <transport(s)> · <N> tools (<R> read / <W> write / <D> destructive) · <internal-only | externally exposed> · CI: <yes/no> · runbook: <yes/no>

> This report may contain security-relevant findings. Share it with the repo's maintainers, and don't post it publicly until they have addressed them.

## Scorecard

| Pri | Dimension | MUST | SHOULD | Top gap |
|---|---|---|---|---|
| P0 | Security & Authz (SEC) | NN% | NN% | <worst finding, one phrase> |
| P0 | MCP Eval (EVAL) | NN% | NN% | … |
| P0 | MCP Tools (TOOL) | NN% | NN% | … |
| P0 | Naming (NAM) | NN% | NN% | … |
| P1 | CI/CD & Releases (CI) | NN% | NN% | … |
| P1 | Hosting (HST) | NN% | NN% | … |
| P1 | Observability (OBS) | NN% | NN% | … |
| P1 | Governance & Accountability (GOV) | NN% | NN% | … |
| P1 | MCP Server (SRV) | NN% | NN% | … |
| P1 | MCP Client (CLI) | — | — | N/A (server-only repo) |
| P2 | Feature Flags (FLG) | NN% | NN% | … |
| P2 | Versioning (VER) | NN% | NN% | … |
| P3 | Local Testing (TST) | NN% | NN% | … |
| P3 | Runbook & Support (RUN) | NN% | NN% | … |

Use "—" for dimensions with no scoreable rules and say why. Within each priority band, order rows worst-first so the reader's eye lands on the biggest gaps. Fully-N/A rows go last within their band.

## MUST violations (fix first)

For each MUST FAIL, then MUST PARTIAL:

### ❌ SEC-10 · P0 · Credentials externalized, never committed, scoped per environment
- **Found:** hardcoded secret path in `app/config.py:42`; staging and prod share one secret.
- **Fix direction:** read from the secrets manager with per-environment paths from config.
- **Standard:** [rules/security.md](https://github.com/intuit/mcp-readiness-audit/blob/main/plugin/skills/mcp-readiness-audit/rules/security.md)
- **Rollout:** 🔴 **BREAKING CHANGE RISK** — this fix may break existing clients or agents; roll out via the VER-06 migration path.

### ❌ TOOL-23 · P0 · inputSchema is valid JSON Schema, never null; empty-object form for no-param tools
- **Found:** `inputSchema=None` on `ping` in `tools/health.py:14`.
- **Fix direction:** declare `{"type": "object", "properties": {}, "additionalProperties": false}`.
- **Standard:** [rules/tools-design.md](https://github.com/intuit/mcp-readiness-audit/blob/main/plugin/skills/mcp-readiness-audit/rules/tools-design.md)
- **Rollout:** 🟠 **CAUTION** — this fix changes behavior existing clients or agents may rely on; announce and test before release.

The two examples above show why the **Standard** file is looked up, not guessed: SEC-10 lives in `rules/security.md`, but TOOL-23 lives in `rules/tools-design.md` while TOOL-01…17 live in `rules/tools.md`. Always grep `rules/*.md` for the rule's `### <rule> ·` heading and use the file that matches.

The **Standard** line is a link to the rulebook file that holds the rule's heading (the rule id is already in the heading), built from the **Rulebook URL** in `rules/00-index.md` plus the file name; link text is `rules/<file>.md`. It is always present on MUST violations. The JSON `standard` stays the plain path (`rules/<file>.md`); only the markdown renders the link.

The **Rollout** line is a separate bullet, shown only when the rule has a Breaking-risk field, and it always leads with its colored marker so it stands out from the text around it:
- `breaking` → `- **Rollout:** 🔴 **BREAKING CHANGE RISK** — this fix may break existing clients or agents; roll out via the VER-06 migration path.`
- `caution` → `- **Rollout:** 🟠 **CAUTION** — this fix changes behavior existing clients or agents may rely on; announce and test before release.`

(Use ❌ for FAIL, ⚠️ for PARTIAL. Heading carries the dimension priority. Keep each finding ≤5 lines. Group by dimension.)

## SHOULD gaps

Same format, ❌/⚠️, grouped by dimension. Compress aggressively — one line per finding is fine here:
- ⚠️ **TOOL-09** (P0) pagination present but no `has_more` on `list_orders` (`tools/orders.py:88`). 🟠 **CAUTION** — this fix changes behavior existing clients or agents may rely on; announce and test before release. *(Same colored marker suffix, 🔴 or 🟠, when the rule has a Breaking-risk field.)*
- ⚠️ **NAM-05** (P0) ⚪ *not scored: breaking fix* — tool names are not `{namespace}_{verb}_{resource}` (`tools/orders.py:12`) — add new names alongside, deprecate old ones over the VER-05 window. 🔴 **BREAKING CHANGE RISK** — this fix may break existing clients or agents; roll out via the VER-06 migration path. Not-scored rows follow the scored rows of the same status.

## Manual verification needed

Checklist of every MANUAL rule, in two groups. **Repo cannot prove** (`repo-cannot-prove`): a human must confirm. **Unverified** (`unverified`): the auditor searched and found no evidence either way — say where it looked. Both score 0:
- [ ] **SEC-21** Security review + threat model completed — check the security review / threat-model record
- [ ] **HST-xx** MCP registry / catalog registration state — check the registry or catalog where the server is listed
- …

## Go-public preview (only when shown: an internal server whose docs state a plan to publish, or `--preview-public`)

Not scored — nothing here changes the scores above. Each exposure-dependent rule evaluated as if the server were external:

| Rule | Now (internal) | If public | Before publishing |
|---|---|---|---|
| SEC-21 | SHOULD · FAIL | MUST · FAIL | add injection evals; complete the threat model and security review |
| HST-09 | N/A | MUST · MANUAL | register in the target clients' directories (name them) |
| HST-11 | N/A | SHOULD · PARTIAL | `<client>`: no private path or public endpoint yet |

## Passing highlights (optional, ≤5 lines)

Only if the user benefits from seeing what's already solid — strongest dimensions, one line each.

## Delta vs previous (re-audits only — last section, just before the footer)

Previous: NN% / X MUST violations (`<date>`, `<short-sha>`, method `<fanout|sequential-groups|single-pass>`) → now NN% / Y. **Not like-for-like** if rulebook revision or method differs — say so here.

| Rule | Was → Now | Reason | Note |
|---|---|---|---|
| SEC-04 | PASS → FAIL | code-change | caller's access token now replayed downstream (`app/gw.py:88`) |

Reason is one of `code-change` · `rulebook-change` · `newly-examined` · `judgment-change`. Exposure assumption (internal/external) and its basis: <one line>.

---
*Rulebook: MCP DoD rulebook revision `<rulebook_revision>` dated `<date>` · Audit run `<date>` · Method `<fanout|sequential-groups|single-pass>` · Scoring: PASS=1 PARTIAL=0.5 FAIL=0 MANUAL=0 · Overall = Σ(score×must_w×pri_w)/Σ(must_w×pri_w) where must_w MUST=2/SHOULD=1, pri_w P0=3/P1=2/P2=1/P3=0 · N/A excluded · SHOULD rules with Breaking-risk: breaking weight 0 (reported, marked not scored).*
*Self-check: checks 1–10 passed; overall recomputed from per-rule scores = NN% (matches the scorecard).*
