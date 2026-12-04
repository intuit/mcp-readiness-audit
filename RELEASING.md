# Releasing

How versions work and how a maintainer cuts a release.

## Three version numbers

| Number | Where | Changes when |
|---|---|---|
| **Plugin version** (`MAJOR.MINOR.PATCH`) | `plugin/.claude-plugin/plugin.json` | Anything under `plugin/` changes. **Patch:** wording, docs and fixes that don't shift scores. **Minor:** new rules, new report fields, or changes to how the audit runs that can shift scores. **Major:** a breaking change to the `report.json` contract (schema major version 2). |
| **Rulebook revision** (`YYYY-MM-DD.N`) | `rules/00-index.md` | Rule text, level, scope or Breaking-risk changes. Recorded in every report as `rulebook_revision`. |
| **Report schema version** (`1.x`) | `report-schema.md`, `report.schema.json`, `SKILL.md` | The `report.json` shape changes. Additive only within major `1`; a breaking reshape is `2.0`. |

A release that changes the rulebook revision is a **minor** release at least, because scores can move.

## Cutting a release

1. Make sure `main` is green: the structural checks pass (see [TESTING.md](TESTING.md)), and for a
   release that changes scores, a maintainer has run the evals and at least one before/after audit.
2. Move the "Unreleased" entries in [CHANGELOG.md](CHANGELOG.md) under a new heading
   `## [X.Y.Z] - YYYY-MM-DD`. State whether scores change, and the rulebook revision and schema version
   the release ships.
3. Check that the version in `plugin/.claude-plugin/plugin.json` is `X.Y.Z`.
4. Merge that change, then tag the merge commit `vX.Y.Z` and publish a GitHub release whose notes are the
   changelog entry.
5. If the release changes how users install the skill, update [docs/SUPPORTED_TOOLS.md](docs/SUPPORTED_TOOLS.md).

Users who installed through the Claude Code marketplace get the new version when they update the
marketplace; users of other tools re-run `scripts/install.sh` or copy the skill directory again.

## Checks before tagging

- The plugin manifest version, the changelog heading and the tag agree.
- `rules/00-index.md` revision notes have an entry for the new rulebook revision, if it changed.
- No placeholder text is left in public files.
