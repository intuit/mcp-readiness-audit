# mcp-readiness-audit

A Claude Code plugin (also usable as a plain Agent Skill in Codex, Cursor, Gemini CLI and Copilot) that
audits an MCP server or MCP client repo against the **MCP Definition of Done (DoD)**, this project's
standard of 14 dimensions of MUST and SHOULD rules. It produces a scorecard with per-dimension scores,
MUST/SHOULD violations with `file:line` evidence, and a manual verification checklist.

**Status: preview.** See the repository README for known limits.

## Install

```
/plugin marketplace add intuit/mcp-readiness-audit
/plugin install mcp-readiness-audit@mcp-readiness-audit
```

## Usage

```
/mcp-readiness-audit                         # full audit of the current repo
/mcp-readiness-audit --dimension security    # one or more dimensions only
/mcp-readiness-audit --exposure external     # score as if public (pre-launch audit)
/mcp-readiness-audit --preview-public        # internal server: add a not-scored go-public preview
/mcp-readiness-audit --out dod-report        # CI: write report.md + report.json, never prompt
```

The audit only reads files; it never runs, builds or imports the audited code. It is carried out by the
model behind your tool, so the files it reads go to that tool's model provider.

## More

- [Repository README](https://github.com/intuit/mcp-readiness-audit#readme): ways to use it, CI setup,
  scoring, data handling, and what an audit is not.
- [Getting started](https://github.com/intuit/mcp-readiness-audit/blob/main/GETTING_STARTED.md)
- [Skill details](https://github.com/intuit/mcp-readiness-audit/blob/main/plugin/skills/mcp-readiness-audit/README.md): phases, scoring, decision procedures, guardrails.
- [Rulebook](https://github.com/intuit/mcp-readiness-audit/blob/main/plugin/skills/mcp-readiness-audit/rules/00-index.md)
- [Issues](https://github.com/intuit/mcp-readiness-audit/issues)

## License

Apache License 2.0.
