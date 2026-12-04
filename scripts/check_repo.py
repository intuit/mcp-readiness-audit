#!/usr/bin/env python3
"""Structural checks for this repository. No AI model, network or secrets needed.

Usage: python3 scripts/check_repo.py [--strict]

Checks that every JSON and YAML file parses, that report.schema.json is a valid JSON Schema, that the
skill and plugin metadata are well formed, that the rulebook is internally consistent (rule headings,
unique IDs, retired IDs and tombstones, the decision-procedure lists, the schema version), and that
relative Markdown links and anchors resolve.

PyYAML and jsonschema are optional: without them those checks are skipped, and --strict (used in CI)
turns a skipped check into a failure. Exit status is 0 when every check passes, 1 otherwise.
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugin/skills/mcp-readiness-audit"
RULES = SKILL / "rules"
NUMBER_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
for tens, base in (("twenty", 20), ("thirty", 30)):
    for i, w in enumerate("one two three four five six seven eight nine".split(), 1):
        NUMBER_WORDS[f"{tens}-{w}"] = base + i
NUMBER_WORDS["thirty"] = 30
ID = r"[A-Z]+-\d{2}"
results = []


def check(name):
    def wrap(fn):
        try:
            problems = fn()
        except Skip as s:
            results.append(("SKIP", name, [str(s)]))
            return fn
        results.append(("FAIL" if problems else "PASS", name, problems or []))
        return fn
    return wrap


class Skip(Exception):
    pass


def tracked(*suffixes):
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        files = [ROOT / f for f in out.splitlines()]
    except (OSError, subprocess.CalledProcessError):
        files = [p for p in ROOT.rglob("*") if ".git" not in p.parts and p.is_file()]
    return sorted(p for p in files if p.suffix in suffixes and p.exists())


def rel(p):
    return str(p.relative_to(ROOT))


def ids_in(text):
    return set(re.findall(r"`(" + ID + r")`", text))


@check("JSON files parse")
def _():
    bad = []
    for p in tracked(".json"):
        try:
            json.loads(p.read_text())
        except ValueError as e:
            bad.append(f"{rel(p)}: {e}")
    return bad


@check("YAML files parse")
def _():
    try:
        import yaml
    except ImportError:
        raise Skip("PyYAML not installed (pip install pyyaml)")
    bad = []
    for p in tracked(".yml", ".yaml"):
        try:
            yaml.safe_load(p.read_text())
        except yaml.YAMLError as e:
            bad.append(f"{rel(p)}: {e}")
    return bad


@check("report.schema.json is a valid JSON Schema")
def _():
    try:
        import jsonschema
    except ImportError:
        raise Skip("jsonschema not installed (pip install jsonschema)")
    schema = json.loads((SKILL / "report.schema.json").read_text())
    try:
        jsonschema.validators.validator_for(schema).check_schema(schema)
    except jsonschema.SchemaError as e:
        return [str(e).splitlines()[0]]
    return []


@check("skill and plugin metadata")
def _():
    bad = []
    text = (SKILL / "SKILL.md").read_text()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return ["SKILL.md has no YAML frontmatter"]
    front = m.group(1)
    name = re.search(r"^name:\s*(\S+)", front, re.M)
    if not name or name.group(1) != SKILL.name:
        bad.append(f"SKILL.md name must equal its directory name '{SKILL.name}'")
    if not re.search(r"^description:\s*\S", front, re.M):
        bad.append("SKILL.md has no description")
    plugin = json.loads((ROOT / "plugin/.claude-plugin/plugin.json").read_text())
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", plugin.get("name", "")):
        bad.append("plugin.json name must be kebab-case")
    if not re.fullmatch(r"\d+\.\d+\.\d+", plugin.get("version", "")):
        bad.append("plugin.json version must be MAJOR.MINOR.PATCH")
    return bad


def rule_files():
    index = (RULES / "00-index.md").read_text()
    prefix = {}
    for files, pre in re.findall(r"^\| P\d \| ([^|]+) \| ([A-Z]+) \|", index, re.M):
        for f in re.findall(r"[\w-]+\.md", files):
            prefix[f] = pre
    return index, prefix


@check("rule headings, unique IDs, retired IDs")
def _():
    index, prefix = rule_files()
    bad, seen, tomb = [], {}, set()
    for p in sorted(RULES.glob("*.md")):
        if p.name == "00-index.md":
            continue
        if p.name not in prefix:
            bad.append(f"{p.name} is not listed in the 00-index.md dimension table")
        for n, line in enumerate(p.read_text().splitlines(), 1):
            if re.match(r"^### " + ID + r"\b", line):
                m = re.match(r"^### (" + ID + r") · (MUST NOT|MUST\*|MUST|SHOULD) · \S", line)
                if not m:
                    bad.append(f"{p.name}:{n}: heading must be '### ID · LEVEL · title'")
                    continue
                rid = m.group(1)
                if prefix.get(p.name) and not rid.startswith(prefix[p.name] + "-"):
                    bad.append(f"{p.name}:{n}: {rid} does not use this file's prefix {prefix[p.name]}")
                if rid in seen:
                    bad.append(f"{p.name}:{n}: {rid} already defined in {seen[rid]}")
                seen[rid] = p.name
            t = re.match(r"^> \*\*(" + ID + r") \(retired", line)
            if t:
                tomb.add(t.group(1))
    listed = re.search(r"Retired: ([^\n]*)", index)
    retired = set(re.findall(ID, listed.group(1))) if listed else set()
    for rid in sorted(retired - tomb):
        bad.append(f"{rid} is in the retired list but has no tombstone")
    for rid in sorted(tomb - retired):
        bad.append(f"{rid} has a tombstone but is not in the retired list in 00-index.md")
    for rid in sorted(retired & set(seen)):
        bad.append(f"{rid} is retired but still has a rule heading")
    return bad


@check("decision-procedure lists agree")
def _():
    bad, actual = [], set()
    for p in RULES.glob("*.md"):
        for block in re.split(r"(?m)^(?=### )", p.read_text()):
            m = re.match(r"### (" + ID + r") · ", block)
            if m and "**Decision procedure" in block:
                actual.add(m.group(1))
    sources = {
        "rules/00-index.md": (RULES / "00-index.md", r"(\S+) rules carry a \*\*Decision procedure\*\* field \(([^)]*)\)"),
        "SKILL.md": (SKILL / "SKILL.md", r"(\S+) rules are decided by exact procedures, not judgment: ([^\n]*)"),
        "skill README.md": (SKILL / "README.md", r"(\S+) objectively checkable rules — ([^\n]*?) — "),
    }
    for label, (path, pattern) in sources.items():
        m = re.search(pattern, path.read_text())
        if not m:
            bad.append(f"{label}: list of procedure rules not found")
            continue
        listed = ids_in(m.group(2))
        if listed != actual:
            bad.append(f"{label}: list differs from the rules with a Decision procedure "
                       f"(missing {sorted(actual - listed)}, extra {sorted(listed - actual)})")
        word = NUMBER_WORDS.get(m.group(1).lower())
        if word is not None and word != len(actual):
            bad.append(f"{label}: says '{m.group(1)}' but {len(actual)} rules have a Decision procedure")
    table = set(re.findall(r"^\| `(" + ID + r")` \|", (SKILL / "decision-procedures.md").read_text(), re.M))
    if table != actual:
        bad.append(f"decision-procedures.md summary table differs (missing {sorted(actual - table)}, "
                   f"extra {sorted(table - actual)})")
    return bad


@check("schema version agrees")
def _():
    skill = re.search(r"Set `schema_version` to `\"([\d.]+)\"`", (SKILL / "SKILL.md").read_text())
    example = re.search(r'"schema_version": "([\d.]+)"', (SKILL / "report-schema.md").read_text())
    if not skill or not example:
        return ["schema_version not found in SKILL.md or report-schema.md"]
    if skill.group(1) != example.group(1):
        return [f"SKILL.md writes {skill.group(1)} but report-schema.md shows {example.group(1)}"]
    return []


def anchors(path, cache={}):
    if path not in cache:
        text = re.sub(r"(?ms)^```.*?^```", "", path.read_text())
        cache[path] = {re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
                       for h in re.findall(r"^#{1,6}\s+(.*)$", text, re.M)}
    return cache[path]


@check("relative Markdown links and anchors resolve")
def _():
    bad = []
    for p in tracked(".md"):
        text = re.sub(r"(?ms)^```.*?^```", "", p.read_text())
        text = re.sub(r"`[^`\n]*`", "", text)
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if re.match(r"[a-z]+:", target):
                continue
            path, _, anchor = target.partition("#")
            dest = (p.parent / path).resolve() if path else p
            if not dest.exists():
                bad.append(f"{rel(p)}: missing target {target}")
            elif anchor and dest.suffix == ".md" and anchor.lower() not in anchors(dest):
                bad.append(f"{rel(p)}: no heading for #{anchor} in {rel(dest)}")
    return bad


def main():
    strict = "--strict" in sys.argv[1:]
    failed = False
    for status, name, details in results:
        print(f"{status:4}  {name}")
        for d in details:
            print(f"      - {d}")
        failed |= status == "FAIL" or (strict and status == "SKIP")
    print("\nAll checks passed." if not failed else "\nSome checks failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
