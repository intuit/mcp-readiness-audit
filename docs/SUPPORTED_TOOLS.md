# Supported AI tools

The audit is a plain-Markdown skill in the open [Agent Skills](https://agentskills.io) format
(`SKILL.md` + `rules/` + schemas). Nothing in the rulebook, scoring or `report.json` contract depends on a
particular model provider. Only installation and invocation differ per tool.

| Tool | Install (project scope) | Install (user scope) | Subagent fan-out |
|---|---|---|---|
| Claude Code | `/plugin marketplace add` (see README) or `scripts/install.sh --tool claude` | `--scope user` | Yes (`fanout`) |
| OpenAI Codex CLI | `scripts/install.sh --tool codex` (`.agents/skills/`) | `--scope user` (`~/.agents/skills/`) | Depends on version; else `sequential-groups` |
| Cursor | `scripts/install.sh --tool cursor` (`.cursor/skills/`), or copy `adapters/cursor/mcp-readiness-audit.mdc` to `.cursor/rules/` | `--scope user` | Depends on version; else `sequential-groups` |
| Gemini CLI | `scripts/install.sh --tool gemini` (`.gemini/skills/`) | `--scope user` | Depends on version; else `sequential-groups` |
| GitHub Copilot | `scripts/install.sh --tool copilot` (`.github/skills/`) | `--scope user` (`~/.copilot/skills/`) | Depends on version; else `sequential-groups` |
| Any other agent that reads `AGENTS.md` or Agent Skills | `scripts/install.sh --tool agents` (`.agents/skills/`), or point it at `plugin/skills/mcp-readiness-audit/SKILL.md` | n/a | Depends |

The install paths were checked against each vendor's official documentation on 2026-11-19 (sources below). They
are still evolving, so re-check if a tool stops finding the skill, and if a path differs, copy `plugin/skills/mcp-readiness-audit/` to the
directory your tool scans. The installer copies by default; use `--link` to symlink while developing, and
`--dry-run` to preview.

### Verified paths

| Tool | Project | User | Official source |
|---|---|---|---|
| Codex | `.agents/skills/` (scanned from the working directory up to the repo root) | `~/.agents/skills/` | [OpenAI Codex skills](https://learn.chatgpt.com/docs/build-skills.md) |
| Cursor | `.cursor/skills/` or `.agents/skills/` | `~/.cursor/skills/` or `~/.agents/skills/` | [Cursor skills](https://cursor.com/docs/skills) |
| Gemini CLI | `.gemini/skills/` or `.agents/skills/` (alias) | `~/.gemini/skills/` or `~/.agents/skills/` | [Gemini CLI skills](https://geminicli.com/docs/cli/creating-skills.md) |
| GitHub Copilot | `.github/skills/`, `.agents/skills/` or `.claude/skills/` | `~/.copilot/skills/` or `~/.agents/skills/` | [GitHub Docs](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) |

`.agents/skills/` is read by all four, so `--tool agents` is the single portable install, and `--tool all` installs
only `.agents/skills/` plus `.claude/skills/` (Claude Code). Cursor and Copilot read both of those, so with
`all` they see two identical copies; GitHub documents project-path precedence for Copilot, Cursor does not
document how it resolves duplicate names. If only one of those tools is used, prefer `--tool agents` (plus
`--tool claude` only if Claude Code is also used), and do not add `.cursor/skills/` or `.github/skills/` on top. Cursor also loads
`.claude/skills/` and `.codex/skills/` for compatibility. Each skill folder name must match the `name` in its
`SKILL.md` (here `mcp-readiness-audit`). The Cursor `.mdc` rule fallback has not been tested.

## Invoking

Natural language works in every tool: "audit this MCP repo against the DoD", "how far is this MCP server from
the Definition of Done?". Flags can be written in the request: "run the MCP DoD audit, `--dimension security`",
"run the MCP DoD audit non-interactively with `--out dod-report`".

Explicit invocation syntax is tool-specific: `/mcp-readiness-audit` in Claude Code; other tools have their own
skill-mention syntax (see their docs). If it does not trigger, ask in plain words or tell the agent to follow
`.agents/skills/mcp-readiness-audit/SKILL.md`.

## What differs between hosts

- **Fan-out.** The skill asks for eight parallel read-only subagents. Hosts without subagents use the
  documented fallback and record `audit.method: sequential-groups`. Both are valid; the scores are just not
  like-for-like with each other.
- **Model.** `audit.model` records whichever model ran. Different models can score judgment rules a few
  points apart; the 22 procedure rules are meant to be identical. Treat a model change as a new baseline
  (see the README's "Reliability and known limits").
- **File writes.** `--json` / `--out` need a host that can write files. If a write is denied, the skill
  prints the full JSON instead.

## Running in CI with a non-Claude tool

Use the tool's headless mode with a prompt such as:

```
Run the MCP DoD audit on this repo non-interactively, writing report.md and report.json into dod-report/.
```

Headless entry points, checked against each tool's official docs on 2026-11-19:

| Tool | Command | Notes |
|---|---|---|
| Claude Code | `claude -p "<prompt>"` | Allow file writes for the run (permission settings) so `report.json` is written |
| Codex | `codex exec --sandbox workspace-write "<prompt>"` | Default sandbox is read-only, which blocks writing the report. `--full-auto` is deprecated. Set `CODEX_API_KEY` inline for the step, not job-wide ([docs](https://developers.openai.com/codex/noninteractive)) |
| Gemini CLI | `gemini -p "<prompt>"` | Do not pass a positional prompt as well as `-p` ([docs](https://google-gemini.github.io/gemini-cli/docs/cli/headless.html)) |
| Cursor | `cursor-agent -p "<prompt>"` | Auth via `CURSOR_API_KEY`; actions that need approval are rejected unless `--force`. Team admins can disable headless mode. Forum reports of print mode hanging on long runs ([docs](https://cursor.com/docs/cli/headless)) |
| GitHub Copilot CLI | `copilot -p "<prompt>"` | Prompt mode disables workspace extensions, hooks and MCP servers by default; `COPILOT_TASK_WAIT_TIMEOUT_SECONDS` (default 600) caps the wait ([docs](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference)) |

None of these has been run end-to-end with this skill yet. Then gate on the report exactly as before:

```sh
jq -e '.summary.must_violations == 0' dod-report/report.json
```

Pin the model in your CI configuration where the tool allows it, to keep runs comparable.

## Frontmatter

`SKILL.md` uses only fields from the [Agent Skills specification](https://agentskills.io/specification)
(`name`, `description`, `license`, `metadata`) and passes the reference validator:

```sh
uvx --from skills-ref agentskills validate plugin/skills/mcp-readiness-audit
```

The argument usage string is kept under `metadata.argument-hint` for reference. Claude Code reads a top-level
`argument-hint` for autocomplete, so it no longer shows that hint; the flags are documented in `SKILL.md` and the README.

## Not yet covered

- Routing evals (`plugin/eval.yaml`) run on the Claude Code eval runner only; routing is specific to each
  host. Behaviour evals run with any of these tools: `scripts/run_evals.py --tool <tool>` (see TESTING.md).
  The fast cases have passed with Claude Code and Codex; Gemini CLI, Cursor and Copilot have not been run yet.
- The `.claude-plugin/` manifests are Claude Code specific; other tools use the skill directory directly.
