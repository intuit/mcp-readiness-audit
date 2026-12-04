# Contributing

Thanks for helping improve the MCP readiness audit. Most contributions are changes to the rulebook, so most
of this guide is about rules. Every rule change can change every user's score, so rule changes get the
most review.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). How decisions are made is in
[GOVERNANCE.md](GOVERNANCE.md). To report a security problem, follow [SECURITY.md](SECURITY.md), not a public issue.

## Ways to contribute

| You want to | Start with |
|---|---|
| Report a rule that gave a wrong result | An issue, with the rule ID, the repo and commit audited, and the finding from `report.json` |
| Change what a rule requires, its level or its scope | An issue first, explaining the reason and which servers it affects. Then a pull request |
| Add a new rule | An issue first, with the requirement and its public source. Then a pull request |
| Fix a typo, a broken link or unclear wording | A pull request directly |
| Change the audit procedure, report format or JSON schema | An issue first. These change every report |
| Report a security problem | [SECURITY.md](SECURITY.md), privately |

Issues use templates: pick the one that fits, and fill in every required field.

## Repository layout

```
plugin/
├── .claude-plugin/plugin.json      # plugin name and version
├── eval.yaml                       # routing, negative and quality evals
└── skills/mcp-readiness-audit/
    ├── SKILL.md                    # the audit procedure
    ├── rules/                      # the rulebook: one file per dimension, plus 00-index.md
    ├── decision-procedures.md      # exact procedures for objectively checkable rules
    ├── report-template.md          # terminal report format
    ├── report-schema.md            # report.json contract and consistency checks
    └── report.schema.json          # JSON Schema for report.json
```

## Writing or changing a rule

The rule format is defined in [`rules/00-index.md`](plugin/skills/mcp-readiness-audit/rules/00-index.md)
under "Rule anatomy". Read that file before changing a rule. In short, every rule looks like this:

```markdown
### <ID> · <MUST | MUST NOT | SHOULD> · <title>
**Check:** what compliance looks like.
**Detect (<stack>):** static hints for finding evidence. Hints, not scripts.
**Applies when:** optional. Conditions outside which the rule is N/A.
**Breaking-risk:** optional. breaking | caution — what a compliant fix may break for existing clients.
**Verifiability:** static | manual | both, with what each part covers.
**Refs:** optional. Sources for the rule, each with a one-line reason.
```

Follow these rules when you change the rulebook:

- **One requirement, one owner.** If a requirement already belongs to another dimension, don't add it
  again. Reference the owning rule instead.
- **Never reuse an ID.** A removed rule becomes a tombstone (`> **XXX-nn (retired — scored under YYY)** …` when another rule owns it, otherwise `> **XXX-nn (retired; ID not reused).**`)
  and its ID is added to "Retired rule IDs" in `00-index.md`. New rules take the next unused number.
- **Cite a source.** Every new or changed requirement needs a reference in **Refs**: the MCP
  specification or another publicly available standard or document. Don't copy text from
  sources under restrictive licences; describe the requirement in your own words and link to it.
  Citing a rule ID or clause number is fine. Some sources, such as the OWASP MCP Top 10 and the ISO/IEC
  standards, must never be quoted; see [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md). A new source goes in
  that file too.
- **Detect hints stay library-neutral.** A library named in **Detect** is one example of meeting the
  rule, never the test. See "Library-neutral evaluation" in `00-index.md`.
- **Set Breaking-risk deliberately.** A SHOULD rule marked `breaking` is reported but not scored. When
  unsure between `breaking` and `caution`, choose `breaking`.
- **Decision procedures are exact.** If you add or change a **Decision procedure**, it must be decidable
  from the repo's files alone, using the common scope in `00-index.md`, and you must update the list of
  procedure rules in `00-index.md`, `SKILL.md` and `decision-procedures.md` together.
- **Levels, weights and priorities are pinned.** Changing a rule's level or a dimension's priority
  changes every score. Say so in the pull request and explain why.

### Update the revision

Any change to rule text, level, scope or Breaking-risk changes audit results. In the same pull request:

1. Update **Rulebook revision** in `rules/00-index.md` (format `YYYY-MM-DD.N`).
2. If the change affects scoring, check that `README.md` and the skill `README.md` still describe
   scoring correctly.

Reports record the rulebook revision, so teams can tell a rule change from a code change when their
score moves.

## Changing the procedure, report or schema

- `report.json` is a contract that CI pipelines depend on. Within major version 1, changes must be
  additive: add fields, don't remove or retype them. Update `report-schema.md`, `report.schema.json` and
  the `schema_version` that `SKILL.md` writes, together.
- If you change `SKILL.md`, check that the trigger phrases in its description still match the evals in
  `plugin/eval.yaml`.

## Testing your change

Follow [TESTING.md](TESTING.md). At minimum:

1. Run `claude plugin validate ./plugin`.
   To try the change in Claude Code, add your clone as a local marketplace (`/plugin marketplace add .`)
   and install the plugin from it (`/plugin install mcp-readiness-audit@mcp-readiness-audit`).
2. Add or update a case in `plugin/eval.yaml` when you change routing, trigger phrases or output
   behavior.
3. For a rule change, audit at least one real MCP repo where the rule applies, before and after the
   change, and put the old and new result for that rule in the pull request.

## Pull requests

1. Fork the repo and branch from `main`. Use a short descriptive branch name, for example
   `rulebook-consistency-fixes`. Reference the issue number in the pull request description.
2. Keep one logical change per pull request. A rule change and an unrelated wording fix go in separate
   pull requests.
3. Keep `plugin/skills/` host-neutral: no provider-specific tool names except as labelled examples, and no assumption of subagents. Update `docs/SUPPORTED_TOOLS.md` if install paths change.
4. Bump `version` in `plugin/.claude-plugin/plugin.json` for any change to plugin content. Use a patch
   bump for wording and fixes, and a minor bump for new rules, new report fields, or changes to how
   the audit runs (such as rule grouping or the evidence handed to subagents) that can shift scores.
5. Fill in the [pull request template](PULL_REQUEST_TEMPLATE.md), including whether the change alters
   scores, and add an entry under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) if users will notice it.
6. The **Plugin Check** workflow (`ci/github-actions/plugin-check.yml`) validates the plugin's JSON
   files; copy it to `.github/workflows/` to run it on pull requests. Until it runs there, run its
   steps locally. It must pass before merge. Run the evals in `plugin/eval.yaml` locally (see [TESTING.md](TESTING.md)).
7. A maintainer reviews every pull request. Changes that alter scores need two maintainer approvals,
   even when the checks pass (see [GOVERNANCE.md](GOVERNANCE.md)).

### Commit messages

Write the subject in the imperative, under about 72 characters (for example "Scope HST-05 to mesh
platforms"), and explain the why in the body. Reference the issue (`Refs #123`). Pull requests are
squash-merged, so the pull request title becomes the commit subject on `main`.

### Review and merge

- Maintainers aim to give a first response within 5 working days. If a pull request has had no response
  after that, a comment asking for a review is welcome.
- Approvals: one maintainer for changes with no score effect, two for changes that alter scores
  ([GOVERNANCE.md](GOVERNANCE.md)). A maintainer does not approve their own pull request.
- Reviewers may ask for an issue first if a score-changing pull request arrives without one.
- Labels in use: `rule-result`, `rule-change`, `bug`, `question`, `docs`, `good first issue`,
  `help wanted`, `breaking` (changes scores or the report contract). Issues labelled
  `good first issue` are small, well-scoped starting points.

## Contributing without Claude Code

You don't need any particular AI tool to contribute:

- **Rule, docs and wording changes** are plain Markdown.
- **Structural checks** need no AI model, network service or secrets: run
  `python3 scripts/check_repo.py` and
  `uvx --from skills-ref agentskills validate plugin/skills/mcp-readiness-audit`. See
  [TESTING.md](TESTING.md). `claude plugin validate ./plugin` is an extra check when Claude Code is
  installed.
- **A before/after audit** for a rule change can be run in any supported tool (Claude Code, Codex,
  Cursor, Gemini CLI, Copilot); say which tool and model you used.
- **Behaviour evals** run with any supported tool: `python3 scripts/run_evals.py --tool <tool>` (needs
  that tool installed and authenticated, and uses model credits). **Routing evals** in `plugin/eval.yaml`
  run on the Claude Code eval runner. If you can't run either, say so in the pull request and a
  maintainer will.

## AI-assisted contributions

AI tools are welcome; this project is itself an AI skill. You are responsible for every line you submit:
read and understand it, check any rule against its cited source yourself, and run the checks. Say in the
pull request how AI tools were used. Don't submit generated rules, references or audit results you have
not verified.

## Questions

Open an issue in [GitHub Issues](https://github.com/intuit/mcp-readiness-audit/issues).

## License

By contributing, you agree that your contributions are licensed under the
[Apache License 2.0](LICENSE).
