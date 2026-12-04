## What does this PR change?

<!-- One logical change. Link the issue it resolves (rule changes, new rules and procedure/report/schema
changes need an issue first; see CONTRIBUTING.md). -->

Resolves #

## Does it change scores?

<!-- Pick one. -->
- [ ] No: wording, docs or tooling only
- [ ] Yes: rule text, level, scope, Breaking-risk, a decision procedure, scoring, or how the audit runs

## Checklist

All pull requests:
- [ ] One logical change; unrelated fixes are in separate pull requests
- [ ] `version` bumped in `plugin/.claude-plugin/plugin.json` if anything under `plugin/` changed (patch for wording and fixes, minor for anything that can shift scores)
- [ ] `CHANGELOG.md` updated under "Unreleased" if users will notice the change
- [ ] The repo's structural checks pass locally (see TESTING.md)
- [ ] `plugin/skills/` stays host-neutral: provider-specific names only as labelled examples

If scores change:
- [ ] **Rulebook revision** updated in `rules/00-index.md`, with a revision note
- [ ] Every new or changed requirement cites a public source in **Refs**
- [ ] Rule IDs are never reused; a removed rule has a tombstone and is in the retired list
- [ ] Decision procedure lists updated together in `00-index.md`, `SKILL.md` and `decision-procedures.md` (if a procedure changed)
- [ ] Before / after result of at least one real audit where the rule applies (paste below)
- [ ] READMEs still describe scoring correctly

If `report.json`, `SKILL.md` or routing changed:
- [ ] `report-schema.md`, `report.schema.json` and the `schema_version` in `SKILL.md` updated together (additive only within major 1)
- [ ] `plugin/eval.yaml` covers the change

## Before / after (rule changes)

<!-- Rule ID, repo and commit audited, tool and model, old result → new result. -->

## Notes for reviewers

<!-- Anything else: trade-offs, follow-ups, how AI tools were used in preparing this change. -->
