# Governance

The rulebook in `plugin/skills/mcp-readiness-audit/rules/` is a standard other teams score themselves
against, so changes to it are decided in the open and recorded. This file says who decides and how.

## Roles

- **Contributors** open issues and pull requests. Anyone can be one.
- **Maintainers** ([MAINTAINERS.md](MAINTAINERS.md)) review and merge pull requests, triage issues, cut
  releases ([RELEASING.md](RELEASING.md)), and enforce the [Code of Conduct](CODE_OF_CONDUCT.md).

## How decisions are made

| Change | Decided by |
|---|---|
| Wording, docs, tooling, fixes with no score effect | One maintainer approval |
| Anything that changes scores: rule text, level, scope, Breaking-risk, decision procedures, scoring, how the audit runs | An issue discussed first, then **two maintainer approvals** on the pull request |
| A breaking change to the `report.json` contract (schema major version) | An issue open for at least two weeks, then two maintainer approvals |
| Changes to this file or to the maintainer list | Two maintainer approvals |

Maintainers aim for consensus. If they can't reach it on an issue, the change does not go in until they
do; a requirement stays as it is rather than changing on a split vote. Every decision that changes scores
is recorded in the pull request and in the rulebook revision notes.

A maintainer does not approve their own pull request.

## Becoming a maintainer

A contributor who has made sustained, high-quality contributions (for example several merged rule or
procedure changes, and helpful reviews) can be nominated by any maintainer in an issue. They become a
maintainer with the approval of two existing maintainers and no objection from the others within one week.

## Stepping down

A maintainer can step down at any time by opening a pull request that moves them to the "Emeritus"
section of [MAINTAINERS.md](MAINTAINERS.md). A maintainer who has been inactive for six months may be
asked whether they want to stay on.

## Changing this document

Open a pull request; it needs two maintainer approvals.
