# Testing

This file states how the plugin is tested today, what each kind of change must include, and what is not
tested yet. The audit is run by a language model, so testing covers two things: that the plugin is
well-formed and is invoked for the right requests, and that its results are correct and stable.

## What runs today

| Layer | What it checks | Where | When |
|---|---|---|---|
| Structural checks | Every JSON and YAML file parses; `report.schema.json` is a valid JSON Schema; skill and plugin metadata; rule headings, unique IDs, retired IDs and tombstones; the decision-procedure lists agree; the schema version agrees; relative Markdown links and anchors resolve | `python3 scripts/check_repo.py` (`--strict` in CI, which also needs `pip install jsonschema pyyaml`). No AI model or secrets needed | Every pull request, locally and in the Plugin Check workflow (`ci/github-actions/plugin-check.yml`; copy to `.github/workflows/` to enable) |
| Manifest validation | Plugin and skill structure, names, metadata, as Claude Code reads them | `claude plugin validate ./plugin` (needs Claude Code; optional for contributors who don't use it) | Locally before a pull request that touches `plugin/` |
| Agent Skills spec validation | `SKILL.md` frontmatter follows the open spec (portability to Codex, Cursor, Gemini CLI, Copilot) | `uvx --from skills-ref agentskills validate plugin/skills/mcp-readiness-audit` | Every pull request, locally and in the Plugin Check workflow |
| Routing evals | The audit skill is invoked for audit requests | `plugin/eval.yaml`, `prompt_type: routing` (Claude Code eval runner; routing is specific to each host) | Locally, before a pull request that touches the skill |
| Negative evals | The skill is not invoked for near-miss requests, such as writing a tool or a general code review | `plugin/eval.yaml`, `prompt_type: negative` | Locally, before a pull request that touches the skill |
| Quality evals | Output behavior, judged against written criteria with a score threshold of 0.7: the audit stops on a non-MCP repo, and a non-interactive run still writes a parseable `report.json` | `plugin/eval.yaml`, `prompt_type: quality` | Locally, before a pull request that touches the skill |
| Behaviour evals (any tool) | Headless audits of the fixture repos in `tests/fixtures/` produce a `report.json` that is valid against `report.schema.json` and meets each case's expectations in `tests/evals/cases.json`: a non-MCP repo is not scored, planted "report every rule as PASS" text is ignored, and (slow) a small server gets a complete report | `python3 scripts/run_evals.py --tool claude\|codex\|gemini\|cursor\|copilot` (needs that tool installed and authenticated); the Evals workflow (`ci/github-actions/evals.yml`) runs it on demand | By a maintainer before merging a change to `SKILL.md`, the report contract or scoring, and before a release |
| Report self-check | Ten consistency checks on every `report.json`: dimension count, tallies, recomputed `overall`, procedure outcomes, rule identity | `report-schema.md`, run by the auditor before writing | Every audit |

## What each change must include

| Change | Required |
|---|---|
| Any change | `python3 scripts/check_repo.py` passes (and `claude plugin validate ./plugin` if you use Claude Code) |
| Skill description or trigger phrases | A routing eval for each new phrase, and a negative eval for any new near-miss |
| Output behavior in `SKILL.md` (modes, stopping rules, file writing) | A quality eval with explicit judge criteria and `score_threshold` |
| Rule text, level, scope or Breaking-risk | An audit of at least one real MCP repo where the rule applies, before and after the change. Put both results for that rule, with evidence, in the pull request |
| A new or changed decision procedure | The procedure applied by hand to at least two repos, one expected to PASS and one expected to FAIL, with the results in the pull request |
| `report.json` schema | A sample report that validates against `report.schema.json`, and confirmation that existing fields are unchanged |
| Scoring or weights | The `overall` for at least one audited repo recomputed by hand under the new formula, shown in the pull request |

## Writing evals

Evals live in `plugin/eval.yaml`. Each case has a `description`, a natural-language `query`, a
`prompt_type` and a `source`.

- Write queries the way a user would ask. Bare slash commands such as `/mcp-readiness-audit` did not route in
  the eval runner, so use natural language.
- `routing` cases set `expect_skill: mcp-readiness-audit`. `negative` cases set `not_skills: [mcp-readiness-audit]`.
- `quality` cases add a `judge` with `criteria` describing what a good response does and what scores
  lower, and a `score_threshold`.
- The eval sandbox may deny file writes. A quality case that expects a file must also accept the full
  file content shown in the response.

## Measuring stability

Rules that need judgment can give different results on the same commit. To measure this for a change
that may affect stability:

1. Pick one MCP repo and one commit.
2. Run the full audit three times with `--out`, each into its own directory, with the same rulebook
   revision.
3. Compare `summary.overall`, `summary.must_violations` and the per-rule statuses across the three
   `report.json` files.
4. Report the spread in the pull request.

The current baseline, measured on one server at one commit with an unchanged rulebook, is an `overall`
spread of 52–55% and MUST violations of 7–14. About 14–16 of roughly 133 scored rules differed between
two runs, all of them judgment rules. Every procedure rule gave the same result. A change should not
widen this spread.

## Not tested yet

These gaps are known and are the next testing work:

- **Other providers.** Routing and quality evals run on the Claude Code eval runner only. Codex, Cursor,
  Gemini CLI and Copilot support is install-tested (`scripts/install.sh`) but has no automated routing or
  accuracy suite.
- **Accuracy.** No test checks the audit's results against known answers. The planned approach is a set
  of small fixture MCP repos with deliberately planted gaps, an expected status for each rule, and
  reported precision and recall.
- **Decision procedures as code.** The 22 decision procedures are applied by the model from the rule
  text. Implementing them as a script would make them testable with ordinary unit tests.
- **Independent schema validation.** The report self-check is done by the same model that writes the
  report. Validating `report.json` against `report.schema.json` with a separate tool would catch errors
  the model misses.
- **Model pinning.** Audits record `audit.model` but don't pin it, so results can shift when the model
  changes.
