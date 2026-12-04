# EVAL — MCP Eval
Dimension: **MCP Eval**. The eval guidance draws on Anthropic, "Writing effective tools for agents" (https://www.anthropic.com/engineering/writing-tools-for-agents).

Scope note: eval is the layer Inspector/unit/integration cannot cover — does the LLM pick the RIGHT tool from your descriptions, and does it complete a real multi-step task? This is non-negotiable: failures are empirical and model-dependent; you cannot reason your way to a good tool surface.

### EVAL-01 · SHOULD · ≥3 real multi-step eval tasks per tool
**Check:** Evaluations look like real work — multi-step tasks that may take many tool calls, drawn from things people actually ask (e.g. "Schedule a meeting with the design team, attach the latest spec, and reserve a room"); at least 3 multi-step eval tasks shipped per tool. Single-call tests pass while missing the failures that hurt: misrouting between similar tools, running out of context mid-task, failure to recover from an error. (Scoring: no eval suite at all → FAIL; single-call-only prompts → PARTIAL.)
**Detect (Python/FastMCP):** `evals/` or `tests/evals/` dir with task/scenario definitions (YAML/JSON/py); count tasks per tool vs tool count in the server; single-turn-only prompts → PARTIAL. No eval suite → FAIL. **Score as FAIL (not PARTIAL) when the eval suite consists only of placeholder entries (e.g. marked as unverified or TODO), contains synthetic IDs that cannot match real data, or has no evidence of having been executed** — a skeleton eval file that has never run against a real environment provides no compliance signal.
**Detect (Java/Spring):** Same — eval scenario files (`src/test/resources/evals/` or a sibling evals module). Suite exists but not runnable/wired anywhere → PARTIAL. Placeholder-only content → FAIL.
**Decision procedure (exact — authoritative; apply exactly, see "Decision procedures — common scope" in `00-index.md`; PASS/FAIL outcomes are not re-judged):** An eval file is any non-documentation file (not `*.md`/`*.rst`/`*.txt`, not under `docs/`) with a path component equal to `eval`, `evals`, `eval_*`, or named `*_eval` / `*_evals`. **FAIL** if there are none. Otherwise → judgment (are they real multi-step tasks, ≥3 per tool?). Observe, as inputs: the eval-file count and list, and every `file:line` where a CI pipeline definition (the files listed in CI-01's decision procedure), `tox.ini`, `Makefile`, any `Dockerfile*`, `pyproject.toml`, `pytest.ini`, `setup.cfg`, `pom.xml`, `build.gradle`, `build.gradle.kts` or a shell script under `scripts/` matches the case-insensitive regex `\beval`, and whether a `testpaths` value includes an eval directory (is the suite wired into CI?).
**Verifiability:** static (task presence/count/quality signals) + manual (task realism — whether prompts reflect real user workflows and results have been reviewed)

### EVAL-02 · SHOULD · Track accuracy + tokens + call count + error rate; gate merges on regression in any
**Check:** Metrics collected go beyond accuracy: task accuracy, total runtime, total token consumption, tool calls per task, tool error rate — and merges are gated on a regression in any of them. A task that succeeds in 40 calls and 200k tokens is a design defect even at 100% accuracy. (Scoring: metrics recorded but no CI gate on regression → PARTIAL.)
**Detect (Python/FastMCP):** Eval harness code recording tokens/call-count/error-rate (grep `tokens`, `usage`, `tool_calls`, `error_rate` in evals/); CI step failing the build on metric regression vs a stored baseline (baseline JSON/threshold config). Metrics recorded but no CI gate → PARTIAL.
**Detect (Java/Spring):** Same harness + CI-gate check in the CI pipeline definition (e.g. `Jenkinsfile`, GitHub Actions workflow).
**Verifiability:** static + manual (actual scores/dashboards)

### EVAL-03 · SHOULD · Three eval gates: frozen code-judged READ, sandbox read-back WRITE, BEHAVIOR (skipped mandatory step = FAIL)
**Check:** Eval/behavior gates beyond unit + integration, targeting: (a) a frozen, code-judged READ eval with a regression gate; (b) a sandbox WRITE eval scored on read-back; (c) a BEHAVIOR eval where a correct answer with a skipped mandatory step is a FAIL (the "200 is not confirmation" rule from write-safety).
**Detect (Python/FastMCP):** Grep evals/ for distinct read vs write vs behavior suites (frozen fixture datasets, code judges vs LLM judges, sandbox env config, read-back assertions after writes, mandatory-step assertions). Only one of the three present → PARTIAL.
**Detect (Java/Spring):** Same structural check on the eval module.
**Verifiability:** static + manual

### EVAL-04 · MUST · Re-run the eval suite on any tool description change
**Check:** The eval suite is re-run on ANY tool description change — a description change is a functional change (see Versioning dimension).
**Detect (Python/FastMCP):** CI trigger/path-filter that runs evals when tool definition files change (paths containing tool decorators/descriptions), or evals run unconditionally on every PR. Evals exist but CI does not run them on description-only changes → FAIL of this rule (PARTIAL overall if run manually per docs).
**Detect (Java/Spring):** Same — CI path filters covering `@Tool`/tool-spec classes or unconditional eval stage.
**Detect (TypeScript/Node):** Same — CI path filters covering the files that call `registerTool(`, or unconditional eval stage.
**Verifiability:** static (CI wiring) + manual (evidence of re-runs)

### EVAL-05 · SHOULD · Maintain a held-out test set; iterate with the model without overfitting
**Check:** Iterate with the model (e.g. use an LLM such as Claude to read transcripts and propose tool improvements) while holding out a test set so descriptions are not overfitted to the team's own suite. Measure, then iterate.
**Detect (Python/FastMCP):** Eval data split into dev vs held-out sets (separate dirs/files, `holdout`/`test_set` naming); held-out set excluded from the iteration loop. Single undivided task set → PARTIAL.
**Detect (Java/Spring):** Same data-split presence check.
**Verifiability:** static (split exists) + manual (process actually followed)

### EVAL-06 · SHOULD · Review reasoning/chain-of-thought on failures, not just the score
**Check:** Failure analysis inspects the agent's chain-of-thought for where it gets stumped, and looks as hard at what the agent leaves out as at what it does — a tool the agent never picks, or quietly works around, is failing without ever emitting an error.
**Detect (Python/FastMCP):** Eval harness persists full transcripts/reasoning traces (artifact upload in CI, transcript dirs); triage docs/templates referencing transcript review. Scores-only output with no transcript retention → PARTIAL.
**Detect (Java/Spring):** Same transcript-retention check.
**Verifiability:** manual (static evidence via transcript artifacts/triage docs)

### EVAL-07 · SHOULD · Quarantine flaky live/LLM-judge evals; gate CI on the deterministic core; triage baseline-then-diff
**Check:** Flaky live/LLM-judge evals are quarantined as excludable, CI gates only on the deterministic core, and failures are triaged by baseline-then-diff.
**Detect (Python/FastMCP):** Pytest markers/exclusion lists (`@pytest.mark.flaky`, `quarantine`, deselect config) separating LLM-judge suites from the CI-gating set; CI config running only the deterministic subset as a gate. LLM-judge evals gating CI directly → PARTIAL (flakiness risk).
**Detect (Java/Spring):** JUnit tags/categories excluding live-LLM suites from the gating stage.
**Detect (TypeScript/Node):** vitest/jest projects or exclude patterns keeping live-LLM suites out of the gating stage.
**Verifiability:** static

### EVAL-08 · SHOULD · Gate promotion on the eval/scorecard readiness check
**Check:** Promotion is gated on the eval/scorecard readiness check as the suite matures (mechanics owned by the CI/CD & Releases dimension).
**Applies when:** the EVAL-01 decision procedure found eval files (that is, its "no eval files" FAIL did not fire — independent of how EVAL-01 is later judged) and the repo has a promotion/deploy pipeline (a CI pipeline definition with a deploy or promote stage); N/A otherwise. (An objective test replaces "matured enough".)
**Detect (Python/FastMCP):** Promotion/deploy pipeline step referencing eval results or a scorecard/readiness artifact before promote. Evals run but promotion ignores them → PARTIAL.
**Detect (Java/Spring):** Same pipeline check.
**Verifiability:** static (pipeline wiring) + manual (gate actually enforced)

---
Cross-dimension references (do NOT duplicate here):
- Promotion-gate mechanics and release stages — owned by the **CI/CD & Releases** dimension (EVAL-08 only asserts the eval gate itself).
- "A description change is a functional change" versioning rule — owned by the **Versioning & Compatibility** dimension (EVAL-04 covers only the re-run obligation).
- Agent-level full-workflow eval — a pointer, not a rule: evaluate the whole agent workflow and define a primary metric function per output. Deterministic tool-call tests without an LLM are covered under the **Local Testing** dimension (TST-02 / TST-03).
