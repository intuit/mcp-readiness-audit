# MCP Readiness Audit — skill details

The skill that audits an MCP server or MCP client repo against the **MCP Definition of Done (DoD)**. It
works in any Agent Skills host (Claude Code, Codex, Cursor, Gemini CLI, Copilot).

Install, usage, CI, data handling and the list of dimensions are in the
[repository README](https://github.com/intuit/mcp-readiness-audit#readme). This file covers the details:
the audit phases, scoring, decision procedures, and the guardrails that keep scores stable.

## Files

- `SKILL.md` — the instructions the agent follows (modes, phases, scoring).
- `rules/` — the rulebook: one file per dimension, plus `00-index.md` (ID scheme, status vocabulary,
  retired rule IDs, rulebook revision).
- `decision-procedures.md` — worked examples for the 22 rules with exact procedures.
- `report-template.md` — the human-readable report layout.
- `report-schema.md` / `report.schema.json` — the `report.json` contract (additive-only under major `1`).

## Phases

1. **Phase 0 — fingerprint.** Is it an MCP repo? Stack (Python, Java, TypeScript/Node, Go, Rust), shape,
   transport, tool inventory, deployment model, external vs internal exposure. Rules that do not apply are
   marked N/A with a reason.
2. **Phase 1 — evaluate.** Parallel read-only subagents (the host's equivalent of a read-only explore agent;
   sequential fallback otherwise) check every rule against the repo and return
   `PASS | FAIL | PARTIAL | N/A | MANUAL` with evidence.
3. **Phase 2 — score.** Per-dimension MUST % and SHOULD %, plus a weighted overall score.
4. **Phase 3 — report.** Terminal markdown per `report-template.md`, and `report.json` per
   `report-schema.md` when `--json`/`--out` is set.

It never invents or relaxes requirements: the rulebook in `rules/` is the standard. A PASS without
evidence is scored PARTIAL.

## Scoring

| Status | Score | Meaning |
|---|---|---|
| PASS | 1 | Evidence shows compliance |
| PARTIAL | 0.5 | Positive evidence of both an implemented and a missing part |
| FAIL | 0 | Evidence shows a violation |
| MANUAL | 0 | Repo cannot prove it, or searched and found no evidence either way (`unverified`); listed in the "manual verification needed" checklist |
| N/A | excluded | Rule does not apply to this repo |

```
overall = Σ(rule_score × must_weight × priority_weight) / Σ(must_weight × priority_weight)
```

- `must_weight`: MUST / MUST NOT = 2, SHOULD = 1, **SHOULD with `Breaking-risk: breaking` = 0** (evaluated and reported in the SHOULD gaps table, marked `not scored` — for guidance whose fix is itself a breaking change; see `rules/00-index.md`).
- **Breaking-risk** (optional per-rule field, `rules/00-index.md` → "Breaking-risk field"): `breaking` or `caution` marks a rule whose fix can break clients or agents already using a server. It is fixed in the rulebook, never judged per audit; reports end the finding's fix line with a rollout reminder and `report.json` carries `breaking_risk`. It changes no score, except that a SHOULD rule that is `breaking` is not scored.
- `priority_weight`: P0 (SEC, EVAL, TOOL, NAM) = 3 · P1 (CI, HST, OBS, GOV, SRV, CLI) = 2 ·
  P2 (FLG, VER) = 1 · P3 (TST, RUN) = 0 (still evaluated and shown, and still counted in
  `must_violations`, but no weight in `overall`).

So a MUST FAIL in SEC has 6× the drag of a SHOULD gap in a P2 dimension, and P3 findings (TST, RUN) do not move `overall`. The CI gate reads only
`summary.overall` and `summary.must_violations` from `report.json`.

## Decision procedures

Twenty-two objectively checkable rules — `SRV-01`, `SRV-03`, `SRV-04`, `NAM-01`, `TOOL-04`, `TOOL-23`, `TOOL-45`, `CI-01`, `CI-03`, `CI-07`, `CI-09`, `CI-10`, `EVAL-01`, `RUN-02`, `VER-03`, `VER-07`, `SEC-17`, `SEC-21`, `SEC-22`, `HST-06`, `HST-10`, `OBS-06` — carry an exact **Decision procedure** in their rule file, which makes them far less likely to vary between runs. There is no script: the auditing model applies the procedure from the rule text, which works through any distribution channel but means a procedure can still be misapplied (identical outcomes in repeat runs so far; not guaranteed). Every non-"judgment" outcome (PASS, FAIL, PARTIAL or MANUAL) is adopted verbatim and not re-judged; evidence must come from the audited repo only (`rules/00-index.md` → "Evidence boundary"); shared scope and informational signals are in `rules/00-index.md`; worked examples are in `decision-procedures.md`.

`PARTIAL` now means positive evidence of both an implemented and a missing part. "I searched and found no evidence either way" is `MANUAL` (`manual_kind: unverified`), which scores 0 — so unverifiable rules no longer earn half credit that depends on how hard the auditor looked.

## Guardrails: keeping scores stable

The goal: the same commit, audited against the same rulebook, should give nearly the same report. Rules with an exact procedure are fully stable; rules that need judgment can still move by a few points. The guardrails below limit that drift, and the limits section says honestly where they stop.

### What stabilizes the audit

| Guardrail | What it prevents | Defined in |
|---|---|---|
| **Decision procedures** (22 rules) | Different calls on objectively checkable rules. The outcome is adopted as-is and marked `source: procedure` | each rule's **Decision procedure** field · `rules/00-index.md` → Decision procedures · `decision-procedures.md` |
| **Grading rule (counting tests)** | FAIL vs PARTIAL decided by impression | `rules/00-index.md` → Grading rule |
| **PARTIAL vs MANUAL definition** | Half credit for "I didn't look hard"; `manual_kind` is derived from the rule's Verifiability, not chosen | `rules/00-index.md` → Status vocabulary |
| **Evidence boundary** | Evidence taken from a sibling repo, a virtualenv or an installed package | `rules/00-index.md` → Evidence boundary |
| **Pinned levels, weights and priorities** | Per-run reweighting of rules | `rules/00-index.md` → Level pinning, Scoring |
| **Breaking-risk fixed per rule** | Per-run guesses about which fixes break clients; unscored SHOULD rules are derived from it | `rules/00-index.md` → Breaking-risk field |
| **Fan-out by eight rule groups** (never one pass) | Late rules getting generic judgments from memory of the rulebook | `SKILL.md` → Phase 1 |
| **Rulebook-only rules** | Invented, renamed or re-levelled rules (an earlier run invented rule IDs) | `SKILL.md` → Phase 1 instructions · consistency check 10 |
| **Per-audit scratch directories, one audit at a time** | Audits overwriting each other, or silently degrading to a single pass | `SKILL.md` → Phase 1 · "Running many audits by hand" below |

### Checks on the output

| Check | What it catches | Defined in |
|---|---|---|
| **Ten consistency checks**, shown in the footer as `Self-check: checks 1–10 passed` | Wrong dimension count, wrong tallies, `overall` not recomputable from per-rule scores, procedure outcomes re-judged, rule identity (check 10) | `report-schema.md` → Consistency rules |
| **Rule identity (check 10)** | A finding whose rule id, title, level, priority, `breaking_risk` or `scored` differs from its heading in `rules/*.md` | `report-schema.md` check 10 |
| **Delta vs previous** | Unexplained changes: every changed rule needs a reason code, and runs that differ in method or rulebook are labelled not like-for-like | `SKILL.md` → Phase 3 |

### Known limits

What we measured on one commit, with the rulebook text unchanged between runs:

| Measure | Observed |
|---|---|
| One server at a single commit, independent identical-text runs | overall 52–55%; MUST violations 7–14 |
| Rules that differ between two such runs | about 14–16 of ~133 scored rules, all judgment rules; every procedure rule was identical |

A second server scored 51–57% across four runs of one commit, but the rulebook changed in between, so that spread is not pure noise.

- **Judgment rules** (roughly 110 of ~133 scored) have no exact procedure, so they carry the remaining variance.
- **`must_violations` is the least stable number**, and it is one of only two values the CI gate reads (with `overall`). The gate has no tolerance band.
- **The model is not pinned.** `audit.model` is recorded, but different runs can use different models.
- **The self-check is done by the same model that wrote the report.** There is no independent validator yet.
- **Delta rows can be inferred.** If the previous report omitted PASS and N/A rows, "was PASS" is a guess.

### Reading a score

- On an unchanged commit and rulebook, treat a difference of a few points as noise, not a regression.
- Trust `source: procedure` outcomes most. A change on a `source: judgment` rule between two runs usually needs a second look before anyone acts on it.
- Compare runs only when `rulebook_revision` and `audit.method` match; the report says when they don't.

### Possible next steps (not built)

- Carry-forward: store each rule's verdict with its evidence-file hashes and re-check only rules whose files changed.
- Convert more judgment rules to exact procedures.
- Pin the model for audits.
- A tolerance band in the CI gate.

## Running many audits by hand

- Run audits one at a time; each one fans out eight subagents. If a subagent limit is hit, the
  skill falls back to `sequential-groups` and records it in `audit.method` — scores from different methods
  or rulebook revisions are not like-for-like, so don't read the difference as a trend.
- Re-audits include a "Delta vs previous" section (reason codes: code-change, rulebook-change,
  newly-examined, judgment-change) so a score move can be traced to its cause.
