# Changelog

User-visible changes to the plugin, the rulebook and the `report.json` contract. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); plugin versions follow
[Semantic Versioning](https://semver.org/) as described in [RELEASING.md](RELEASING.md).

Each entry says whether **scores change**, so you can tell a rulebook change from a change in your code
when a score moves. Rule-level detail is in the revision notes in
[`rules/00-index.md`](plugin/skills/mcp-readiness-audit/rules/00-index.md).

## [Unreleased]

## [1.8.4] - 2026-12-13

First public release. Ships rulebook revision **2026-12-03.1** and `report.json` `schema_version` **1.4**.
No score change from rulebook revision 2026-12-02.1: revision 2026-12-03.1 changes wording only.

### Added
- Initial public release.
  - Rulebook revision **2026-12-03.1**: 14 dimensions, MUST / SHOULD rules with `file:line` evidence, and
    22 rules with exact decision procedures.
  - `report.json` contract, `schema_version` **1.4**.
  - Runs in Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and other Agent Skills hosts.
- Structural checks (`scripts/check_repo.py`) that need no AI model, and behaviour evals
  (`scripts/run_evals.py --tool <tool>`) that run with any supported tool.
- Responsible-use guidance (README), `ACKNOWLEDGEMENTS.md` listing the cited standards and their
  licences, and a sharing note in every report. `SKILL.md` states the static, defensive design boundary:
  no requests to the audited server, no exploitation steps in reports. No score change.

### Fixed
- The minimal `report.json` written for a repo that is not an MCP server or client now validates against
  `report.schema.json`. No score change.
- Rulebook revision 2026-12-03.1: explanatory text rewritten in the project's own words, quoted source
  wording credited, and an unsourced statistic removed from HST-03 and RUN-01. The Code of Conduct
  attribution now states the CC BY 4.0 licence and the adaptation. No score change.
