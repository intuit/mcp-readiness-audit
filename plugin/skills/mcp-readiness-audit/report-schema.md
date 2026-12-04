# MCP Readiness Audit — `report.json` schema (contract v1)

When invoked with `--json` (or `--out <dir>`), the audit writes a machine-readable
`report.json` **in addition to** the human markdown report. This file is the stable
contract that CI (a DoD gate stage) and any downstream renderer read.

**Contract discipline — read before changing this file:**
- The CI gate reads **only** `summary.overall` and `summary.must_violations`.
- Evolution is **additive only**: new optional fields or new skill flags. Never rename,
  retype, or remove a field under `schema_version` major `1`. A breaking reshape bumps
  `schema_version` to `2.0` (and the gate, which asserts major == 1, fails loudly).
- Mirror the rulebook vocabulary exactly (`rules/00-index.md`). No invented enums.

## Enums (from rules/00-index.md)
- `status`: `PASS` | `FAIL` | `PARTIAL` | `N/A` | `MANUAL`
- `level`:  `MUST` | `MUST NOT` | `SHOULD`  (per-finding; a SHOULD finding with `scored:false` has weight 0 — reported but never scored; SEC-19…22 resolve to MUST when
  the server is externally exposed, SHOULD when internal-only — stamp the *resolved* level)
- `dimension id` (14, fixed order by priority): `SEC EVAL TOOL NAM CI HST OBS GOV SRV CLI FLG VER TST RUN`

## Shape

```jsonc
{
  "schema_version": "1.4",

  "repo":  { "name": "example-mcp-server", "commit": "<sha|null>", "path": "." },

  "audit": {
    "audited_at": "<ISO-8601 UTC>",
    "model": "<model id as the host reports it, any provider, e.g. claude-opus-4-8; \"unknown\" if not exposed>",
    "rulebook_revision": "<from rules/00-index.md>",
    "rulebook_extracted": "<YYYY-MM-DD: Rulebook date in 00-index.md>",
    "method": "fanout",                // optional. fanout | sequential-groups | single-pass — how Phase 1 was run
    "previous": {                      // optional, re-audits only
      "audited_at": "<ISO-8601 UTC>", "commit": "<sha|null>", "overall": 60, "must_violations": 16,
      "rulebook_revision": "<...>", "method": "fanout"
    }
  },

  "summary": {
    "overall": 72,                     // 0-100, priority-and-MUST-weighted: Σ(score×must_w×pri_w)/Σ(must_w×pri_w). GATE. must_w: MUST=2/SHOULD=1. pri_w: P0=3/P1=2/P2=1/P3=0.
    "must_violations": 4,              // count of MUST/MUST NOT findings with status FAIL. GATE.
    "must_partials": 3,
    "unscored_rules": 16,              // optional (1.2): number of SHOULD rules in the rulebook with Breaking-risk: breaking; excluded from every score
    "unscored_gaps": 4,                // optional (1.2): findings with scored:false at FAIL/PARTIAL/MANUAL (never counted in must_violations/should_gaps/manual_needed)
    "should_gaps": 9,                  // SHOULD findings at FAIL or PARTIAL
    "manual_needed": 6,
    "rules_total": 175,                // non-tombstone rules considered
    "rules_scored": 142,               // denominator = total − N/A (MANUAL included, scores as 0)
    "verdict": "<one line, ≤160 chars>"
  },

  "repo_profile": {
    "stack": "python-fastmcp",         // free-form: python-fastmcp | java-spring | node | go | ...
    "shape": "server",                 // server | client | both
    "colocated": false,
    "transport": ["streamable-http"],  // streamable-http | stdio | sse
    "exposure": "internal",            // internal | external  (drives SEC-19..22 level)
    "exposure_basis": "detected",      // optional (1.4): detected | flag (--exposure override)
    "planned_exposure": "external",    // optional (1.4): present only when the go-public preview is on
    "deployment_model": "operated-service", // optional (1.3): operated-service | distributed-software (drives the operator-platform N/A pre-pass)
    "tools": { "total": 12, "read": 8, "write": 3, "destructive": 1 },
    "ci_present": true,
    "runbook_present": true
  },

  "dimensions": [                      // EXACTLY 14, in priority order: P0 SEC EVAL TOOL NAM · P1 CI HST OBS GOV SRV CLI · P2 FLG VER · P3 TST RUN
    {
      "id": "SEC",
      "name": "Security & Authorization",
      "scoreable": true,               // false => all rules N/A; must/should null; md shows "—"
      "must": 66,                      // 0-100 or null
      "should": 80,                    // 0-100 or null
      "counts": { "pass": 9, "fail": 3, "partial": 2, "na": 1, "manual": 2 },
      "top_gap": "credentials not sourced from a secrets manager"   // nullable
    }
    // … all 14, even fully-N/A ones (scoreable:false)
  ],

  "findings": [                        // every non-PASS, non-N/A rule. PASS + N/A omitted (see defaults).
    {
      "rule": "SEC-10",
      "dimension": "SEC",
      "title": "Credentials externalized, never committed, scoped per environment",
      "priority": "P0",                // optional: the dimension's priority (P0–P3); checked by check 10
      "level": "MUST",                 // resolved level
      "status": "FAIL",
      "evidence": "app/config.py:42",  // file:line | file | null
      "note": "Hardcoded secret path; staging and prod share one secret.",
      "fix": "Read from the secrets manager with per-environment paths from config.",  // nullable
      "standard": "rules/security.md",  // the rulebook file that holds this rule's `### <rule> ·` heading (check 10)
      "manual_kind": "unverified",     // optional, MANUAL only; DERIVED from the rule's Verifiability field: exactly "manual" -> repo-cannot-prove, anything else -> unverified
      "scored": false,                 // optional (1.2): only on a SHOULD finding whose rule has Breaking-risk: breaking — weight 0, never scored; omitted otherwise
      "breaking_risk": "caution",      // optional (1.2): "breaking" | "caution", copied from the rule's Breaking-risk field; omitted when the rule has none. Informational — never affects a score or any count
      "source": "judgment"             // optional: procedure (outcome of the rule's Decision procedure) | judgment. Older reports may carry "facts" — read it as "procedure"
    }
    // order: MUST FAIL → MUST PARTIAL → SHOULD FAIL → SHOULD PARTIAL → MANUAL; within a status group, scored:false findings come last
  ],

  "deltas": [                          // optional, re-audits only: one entry per rule whose status changed
    { "rule": "SEC-04", "from": "PASS", "to": "FAIL", "reason": "code-change", "note": "caller's access token now replayed downstream (app/gw.py:88)" }
    // reason: code-change | rulebook-change | newly-examined | judgment-change
  ],

  "public_preview": [                  // optional (1.4): go-public preview; NEVER counted in summary, dimensions or findings
    { "rule": "SEC-21", "level_now": "SHOULD", "status_now": "FAIL", "level_if_public": "MUST", "status_if_public": "FAIL", "note": "add injection evals; complete threat model + security review" }
  ],

  "manual_checklist": [                // projection of findings where status==MANUAL
    { "rule": "SEC-21", "note": "Security review + threat model", "where": "the security review / threat-model record", "kind": "repo-cannot-prove" }
  ]
}
```

**Repo that is not an MCP server or client.** The audit still writes a minimal report with exactly these fields.
`dimensions` and `findings` are required only when `summary.overall` is a number.

```jsonc
{
  "schema_version": "1.4",
  "repo": { "name": "<repo name>", "path": "<path audited>", "commit": "<git rev-parse HEAD, or null>" },
  "audit": { "audited_at": "<ISO-8601 UTC>", "model": "<model id>", "rulebook_revision": "<from rules/00-index.md>" },
  "summary": { "overall": null, "must_violations": 0, "verdict": "<why it is not an MCP repo, at most 160 characters>" }
}
```
 A CI gate that should fail on a non-MCP repo
checks `.summary.overall != null` as well as `must_violations`.

## Locked defaults (v1)
- **PASS findings omitted** from `findings[]` (kept as `dimensions[].counts.pass`). A future
  `--include-pass` flag adds them back — additive, same object shape.
- **N/A rules omitted** from `findings[]` (kept as `dimensions[].counts.na`). A future
  `--include-na` flag adds them with a `na_reason` field — additive.
- `verdict` ≤ 160 chars, one line.
- No extra trend fields: `summary.overall` + `dimensions[].must/should` already support both
  overall and per-dimension trend graphs built by a downstream reader over archived artifacts.

- `audit.method`, `audit.previous` and `deltas[]` are optional and additive. A consumer must not compare `summary.overall` across two reports whose `rulebook_revision` or `audit.method` differ without flagging them as not like-for-like.

## Consistency rules the writer MUST satisfy (self-check before writing)
1. `dimensions` has exactly 14 entries; ids are the fixed set, no dups.
2. `summary.must_violations` == count of `findings` with `level` ∈ {MUST, MUST NOT} and `status` == FAIL.
3. `summary.manual_needed` == len(`manual_checklist`) == count of `findings` with status MANUAL and `scored` != false.
4. `summary.rules_scored` == `rules_total` − (Σ counts.na) − `unscored_rules`. MANUAL rules are included in the denominator (they score 0). Unscored rules (SHOULD + Breaking-risk: breaking) are in neither `dimensions[].counts` nor the scored denominator.
5. Every `findings[].dimension` is one of the 14 ids.
6. `overall` recomputed as Σ(score×must_w×pri_w)/Σ(must_w×pri_w) with PASS=1/PARTIAL=0.5/FAIL=0/MANUAL=0, N/A excluded.
   must_w: MUST/MUST NOT=2, SHOULD=1, SHOULD with scored:false=0 (excluded). pri_w: P0 dims=3, P1=2, P2=1, P3=0 (P3 rules stay in `rules_scored` and the dimension rows and still count in `must_violations`, but add nothing to `overall`). Must match the markdown scorecard exactly.
   Per-dim `must`/`should` are unweighted within the dimension (readable %). Only `overall` applies priority weighting.
7. If `deltas[]` is present: every entry has a valid `reason`; `from` != `to`; and `audit.previous` is present.
8. A rule whose Decision procedure yields a definite outcome (PASS, FAIL, PARTIAL, MANUAL/unverified or N/A — anything but "judgment") must appear with exactly that status and the procedure's evidence, marked `source: "procedure"`; it must not be re-judged to anything else.
9. `summary.unscored_gaps` == count of `findings` with `scored` == false; no such finding contributes to `must_violations`, `should_gaps`, `manual_needed`, `dimensions[].must/should` or `overall`.
10. **Rule identity matches the rulebook.** For every finding, look up its heading `### <rule> ·` in `rules/*.md` (grep the file — never from memory) and confirm: the `rule` id exists; `title` equals the heading title; `level` equals the heading level (MUST* resolves to MUST or SHOULD by exposure); `priority` is the rule's dimension priority; `breaking_risk` equals the rule's `**Breaking-risk:**` class and is omitted when the rule has none; `standard` is the rulebook file that actually contains the heading, `rules/<file>.md` (e.g. TOOL-04 → `rules/tools.md`, TOOL-23 → `rules/tools-design.md`); and `scored: false` appears exactly on SHOULD rules whose Breaking-risk is `breaking`. A finding whose rule id is not in the rulebook, or whose title, level or breaking_risk differs, is a report defect — fix it (or move the issue to the unmapped notes) before writing. The same applies to every rule id in `deltas[]` and `manual_checklist[]`.
