# Getting started

This guide takes you from install to your first audit report, then shows how to read it and how to run
the audit in CI.

## Before you start

You need:

- **An AI coding tool**, signed in: Claude Code, OpenAI Codex, Cursor, Gemini CLI, GitHub Copilot or another Agent Skills host. The audit runs inside an agent session. Details per tool: [docs/SUPPORTED_TOOLS.md](docs/SUPPORTED_TOOLS.md).
- **A local checkout of the MCP repo you want to audit.** The audit reads files only. It never runs,
  builds or imports the code.
- **An MCP server or MCP client repo.** For any other repo the audit stops and says what it checked.

## 1. Install the plugin

**Not using Claude Code?** Run `scripts/install.sh --tool <codex|cursor|gemini|copilot|agents> --target <repo-to-audit>` from a clone of this repo, then skip to step 2 and ask in plain language.

In Claude Code:

```
/plugin marketplace add intuit/mcp-readiness-audit
/plugin install mcp-readiness-audit@mcp-readiness-audit
```

To work on the plugin itself, install it from a local clone instead:

```sh
git clone https://github.com/intuit/mcp-readiness-audit.git
cd mcp-readiness-audit
claude plugin validate ./plugin
```

Then, in Claude Code, run `/plugin marketplace add .` from the clone.

## 2. Run your first audit

Open your AI coding tool in the repo you want to audit and ask in plain language. This works in every
supported tool:

```
Run an MCP readiness audit on this repo.
```

To name the skill explicitly, say "Use the mcp-readiness-audit skill on this repo."

In Claude Code you can also run the slash command `/mcp-readiness-audit`.
To audit a different checkout, name its path in your request, or pass it to the slash command:
`/mcp-readiness-audit path/to/repo`.

The report appears in the chat or terminal. To also get files, ask for them ("write the report to
`dod-report/`") or use `--out dod-report`. `report.md` is plain Markdown. It renders formatted on GitHub and GitLab and in the Markdown preview of editors such as VS Code (and forks like Cursor and Windsurf), JetBrains IDEs, Zed, Obsidian and Typora, but it shows as plain text if you open it directly in a browser. See [Run it in CI](#5-run-it-in-ci) if you want a pipeline gate.

A full audit evaluates the repo in eight parallel groups of rules, so expect it to take several minutes.
For a faster first look, audit one dimension:

```
Run an MCP readiness audit on this repo, security dimension only.
```

In Claude Code, the slash-command form is `/mcp-readiness-audit --dimension security`.

`--dimension` takes a rule file name: `server`, `tools`, `security`, `governance`, `versioning`,
`feature-flags`, `testing`, `eval`, `client`, `cicd`, `observability`, `hosting`, `runbook`, `naming`.

## 3. Read the report

The report is printed in the terminal, in this order:

1. **Header.** The overall score (0–100), the number of MUST violations, how many rules need manual
   evidence, a one-line verdict, and the **repo profile**: stack, transport, tool inventory (read,
   write, destructive) and whether the server is internal or externally reachable. Check the profile
   first. If it is wrong, findings that depend on it will be wrong too.
2. **Scorecard.** A MUST % and a SHOULD % for each of the 14 dimensions, highest priority first, with
   the top gap in each.
3. **MUST violations**, then **SHOULD gaps.** Each finding gives the rule ID, the `file:line` evidence,
   a fix direction and a link to the rule. Fixes that may break existing clients carry a rollout warning.
4. **Manual verification needed.** Rules the repo can't prove by itself, such as a live on-call
   rotation. These score 0 until someone confirms them.
5. **Passing highlights**, and on a re-audit, **Delta vs previous**.
6. **Footer.** The rulebook revision, the audit method, the audit date and the self-check result.

Each rule result is one of:

| Status | Meaning |
|---|---|
| PASS | The repo shows compliance, with evidence |
| PARTIAL | The repo shows part of the control and a gap, with evidence for each |
| FAIL | The control is missing, or the code contradicts it |
| MANUAL | The repo can't prove it either way. Listed for manual verification and scored 0 |
| N/A | The rule doesn't apply to this repo, with the reason |

**Start with the MUST failures in P0 dimensions** (Security, Eval, Tools, Naming). They have the
largest effect on the score.

Scores from rules that need judgment can move by a few points between runs on the same commit. In
`report.json`, trust findings marked `source: procedure` the most. See
[Reliability and known limits](README.md#reliability-and-known-limits) before treating a small change
as a regression.

## 4. Fix and re-audit

After making fixes, run the audit again. The new report includes a **Delta vs previous** section that
lists every rule whose result changed and why: `code-change`, `rulebook-change`, `newly-examined` or
`judgment-change`. Compare scores only when both runs used the same rulebook revision and audit method.
The report says when they didn't.

To re-check only the area you fixed, re-run that dimension with `--dimension`.

## 5. Run it in CI

`--json` and `--out` make the run non-interactive: it never asks a question and always writes a
parseable `report.json`, even for a repo that isn't an MCP server.

In a pipeline, run it with your tool's headless mode, for example:

```sh
claude -p "Run the MCP DoD audit on this repo non-interactively with --out dod-report" --permission-mode acceptEdits
```

The commands for Codex, Gemini CLI, Cursor and Copilot, and an example GitHub Actions job, are in the
README under [Using it in CI](README.md#using-it-in-ci).

This writes `dod-report/report.md` and `dod-report/report.json`. A pipeline gate reads two fields:

| Field | Meaning |
|---|---|
| `summary.overall` | 0–100 weighted score, or `null` for a repo that isn't an MCP server |
| `summary.must_violations` | Number of MUST and MUST NOT rules with status FAIL |

For example, to fail the build on any MUST violation:

```sh
jq -e '.summary.must_violations == 0' dod-report/report.json
```

`must_violations` is the least stable number between runs, and the gate has no tolerance band, so
choose thresholds with that in mind. The full contract is in
[`report-schema.md`](plugin/skills/mcp-readiness-audit/report-schema.md).

## Troubleshooting

| What you see | What to do |
|---|---|
| "This does not look like an MCP repo" | The audit found no MCP dependency or tool registration. Check that you ran it from the repo root or passed the right path |
| The repo profile has the wrong exposure (internal vs external) | Security rules SEC-19 to SEC-22 change level with exposure. Pass `--exposure internal` or `--exposure external` (works in CI), or tell the auditor the correct exposure, and re-run |
| `report.json` was not written | The session denied the file write. The report prints the full JSON in the terminal instead; copy it from there |
| Scores differ between repos audited at the same time | Too many audits ran in parallel and some fell back to a single pass. Audit repos one at a time |
| A rule result looks wrong | Open an issue in [GitHub Issues](https://github.com/intuit/mcp-readiness-audit/issues) with the rule ID, the repo and commit, and the finding from `report.json` |

## Next steps

- [README](README.md): scoring, dimensions and known limits
- [Rulebook index](plugin/skills/mcp-readiness-audit/rules/00-index.md): rule IDs, status definitions and the grading rule
- [CONTRIBUTING.md](CONTRIBUTING.md): how to propose a rule change
