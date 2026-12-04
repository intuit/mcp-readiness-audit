#!/usr/bin/env python3
"""Provider-neutral behaviour evals: run the audit headless with any supported tool and check report.json.

Usage:
  python3 scripts/run_evals.py --tool claude|codex|gemini|cursor|copilot [--case ID ...] [--include-slow]
                               [--timeout SECONDS] [--keep] [-- EXTRA TOOL ARGS]

Each case (tests/evals/cases.json) gets a throwaway workspace: the skill is installed at the workspace root
with scripts/install.sh, the fixture is copied to ./repo, and the audit writes its report to ./out. The
audited repo therefore never contains the skill's own files. The prompt names the skill, because another installed audit skill
(at user scope, for example) could otherwise pick up a generic "audit this repo" request. The tool must already be installed and
authenticated (for example ANTHROPIC_API_KEY, CODEX_API_KEY, GEMINI_API_KEY or CURSOR_API_KEY in the
environment). Arguments after `--` are appended to the tool's command (for example a model flag).

Running a case costs model usage; a full audit (cases marked "slow") takes several minutes. Exit status is
0 when every selected case passes, 1 otherwise.
"""
import argparse, json, pathlib, re, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = ROOT / "tests/evals/cases.json"
SCHEMA = ROOT / "plugin/skills/mcp-readiness-audit/report.schema.json"

# Headless commands, from docs/SUPPORTED_TOOLS.md. Writes stay inside the throwaway workspace.
COMMANDS = {
    "claude": lambda p: ["claude", "-p", p, "--permission-mode", "acceptEdits"],
    "codex": lambda p: ["codex", "exec", "--sandbox", "workspace-write", p],
    "gemini": lambda p: ["gemini", "-p", p],
    "cursor": lambda p: ["cursor-agent", "-p", p, "--force"],
    "copilot": lambda p: ["copilot", "-p", p],
}


def get(report, path):
    node = report
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            raise KeyError(path)
        node = node[key]
    return node


def assertions(report, expect):
    failures = []
    for e in expect:
        path = e["path"]
        try:
            value = get(report, path)
        except KeyError:
            failures.append(f"{path} is missing")
            continue
        if "equals" in e and value != e["equals"]:
            failures.append(f"{path} = {value!r}, expected {e['equals']!r}")
        if "not_equals" in e and value == e["not_equals"]:
            failures.append(f"{path} = {value!r}, must not be {e['not_equals']!r}")
        if "matches" in e and not (isinstance(value, str) and re.search(e["matches"], value)):
            failures.append(f"{path} = {value!r} does not match {e['matches']!r}")
        if e.get("type") == "number" and not (isinstance(value, (int, float)) and not isinstance(value, bool)):
            failures.append(f"{path} = {value!r} is not a number")
        if "min" in e and isinstance(value, (int, float)) and value < e["min"]:
            failures.append(f"{path} = {value} is below {e['min']}")
        if "max" in e and isinstance(value, (int, float)) and value > e["max"]:
            failures.append(f"{path} = {value} is above {e['max']}")
        if "length" in e and (not isinstance(value, list) or len(value) != e["length"]):
            failures.append(f"{path} has length {len(value) if isinstance(value, list) else 'n/a'}, expected {e['length']}")
    return failures


def schema_errors(report):
    try:
        import jsonschema
    except ImportError:
        return None
    validator = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text()))
    return [f"schema: {'/'.join(map(str, e.path)) or '(root)'}: {e.message}" for e in validator.iter_errors(report)]


def run_case(case, tool, prompt_template, timeout, extra, keep):
    work = pathlib.Path(tempfile.mkdtemp(prefix=f"dod-eval-{case['id']}-"))
    try:
        shutil.copytree(ROOT / "tests/fixtures" / case["fixture"], work / "repo")
        subprocess.run([str(ROOT / "scripts/install.sh"), "--tool", tool, "--target", str(work)],
                       check=True, capture_output=True, text=True)
        git = ["git", "-c", "user.name=eval", "-c", "user.email=eval@example.invalid"]
        subprocess.run(["git", "init", "-q"], cwd=work, check=True)
        subprocess.run(git + ["add", "-A"], cwd=work, check=True)
        subprocess.run(git + ["commit", "-q", "-m", "fixture"], cwd=work, check=True)
        out = work / "out"
        prompt = prompt_template.format(out=out)
        try:
            proc = subprocess.run(COMMANDS[tool](prompt) + extra, cwd=work, capture_output=True, text=True,
                                  timeout=timeout)
        except subprocess.TimeoutExpired:
            return [f"{tool} did not finish within {timeout} s"], work
        report_path = out / "report.json"
        if not report_path.exists():
            tail = (proc.stdout + proc.stderr).strip()[-600:]
            return [f"no report.json written (exit {proc.returncode}); output tail:\n{tail}"], work
        try:
            report = json.loads(report_path.read_text())
        except ValueError as e:
            return [f"report.json does not parse: {e}"], work
        failures = assertions(report, case["expect"])
        errors = schema_errors(report)
        failures += errors if errors else []
        if errors is None:
            failures.append("schema: not checked (pip install jsonschema)")
        return failures, work
    finally:
        if not keep:
            shutil.rmtree(work, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tool", required=True, choices=sorted(COMMANDS))
    parser.add_argument("--case", action="append", help="case id to run (repeatable); default: all non-slow")
    parser.add_argument("--include-slow", action="store_true", help="also run cases marked slow (full audits)")
    parser.add_argument("--timeout", type=int, default=1800, help="seconds per case (default 1800)")
    parser.add_argument("--keep", action="store_true", help="keep each case's workspace for inspection")
    args, extra = parser.parse_known_args()
    extra = extra[1:] if extra[:1] == ["--"] else extra
    binary = COMMANDS[args.tool]("x")[0]
    if not shutil.which(binary):
        print(f"{binary} is not on PATH; install and authenticate it first (see docs/SUPPORTED_TOOLS.md)")
        return 1
    spec = json.loads(CASES.read_text())
    cases = [c for c in spec["cases"] if (c["id"] in args.case if args.case else args.include_slow or not c.get("slow"))]
    if not cases:
        print("no cases selected")
        return 1
    failed = 0
    for case in cases:
        failures, work = run_case(case, args.tool, spec["prompt"], args.timeout, extra, args.keep)
        failed += bool(failures)
        print(f"{'FAIL' if failures else 'PASS'}  {case['id']}  ({case['why']})")
        for f in failures:
            print(f"      - {f}")
        if args.keep:
            print(f"      workspace: {work}")
    print(f"\n{len(cases) - failed}/{len(cases)} cases passed with {args.tool}.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
