#!/usr/bin/env python3
"""Build the documentation site as static HTML, so search engines and AI crawlers can read it.

Usage: python3 scripts/build_site.py [--out _site]

Copies docs/ into the output directory, then:
  - renders README.md into index.html (the page script no longer has to fetch it to show anything),
  - writes one page per rulebook dimension and one page per rule under rules/,
  - writes sitemap.xml, llms.txt and llms-full.txt (the whole rulebook in one file), a Markdown twin (index.md) next to
    every page, and title, description, canonical, Open Graph, Twitter card, image and JSON-LD tags
    (SoftwareApplication and FAQPage on the home page, BreadcrumbList on rule pages).

docs/ stays the source: the published site is the output directory, deployed by .github/workflows/pages.yml.
Needs the `markdown` package (pip install markdown).
"""
import argparse, html, json, pathlib, posixpath, re, shutil, sys

try:
    import markdown
except ImportError:
    sys.exit("build_site.py needs the markdown package: pip install markdown")

ROOT = pathlib.Path(__file__).resolve().parent.parent
RULES = ROOT / "plugin/skills/mcp-readiness-audit/rules"
SITE = "https://intuit.github.io/mcp-readiness-audit/"
REPO = "https://github.com/intuit/mcp-readiness-audit"
NAME = "MCP Readiness Audit"
IMAGE = SITE + "assets/img/social-preview.png"
HOME_TITLE = "MCP Readiness Audit: security and production-readiness checklist for MCP servers"
RULE_HEADING = re.compile(r"^### ([A-Z]+-\d{2}) · ([A-Z* ]+?) · (.+)$")
FENCE = re.compile(r"^\s*(```|~~~)")


def render(text):
    return markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"], output_format="html")


def plain(fragment):
    """Markdown or HTML fragment -> one line of plain text."""
    text = re.sub(r"<[^>]+>", "", fragment)
    text = re.sub(r"[*`]|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", text)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def clip(text, limit=158):
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def slug_github(text):
    return re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")


def slug_app(text):
    """Same algorithm as slugify() in docs/assets/js/app.js, so in-page nav anchors work before the script runs."""
    text = re.sub(r"[`~!@#$%^&*()=+\[\]{}|\\:;\"'<>,.?/]", "", text.lower().strip())
    return re.sub(r"-+", "-", re.sub(r"\s+", "-", text))


def add_heading_ids(fragment, slug, levels="1-4"):
    used = set()

    def name(match):
        base = slug(plain(match.group(2))) or "section"
        ident, n = base, 2
        while ident in used:
            ident, n = f"{base}-{n}", n + 1
        used.add(ident)
        return f'<h{match.group(1)} id="{ident}">{match.group(2)}</h{match.group(1)}>'

    return re.sub(rf"<h([{levels}])>(.*?)</h\1>", name, fragment, flags=re.S)


class Site:
    def __init__(self):
        self.pages = []  # (url path, title, description)
        self.dims = []   # dimension records, in rulebook priority order
        self.by_file = {}
        self.revision = ""

    # ---------- links ----------

    def page_for_repo_path(self, path):
        """Repo file path -> site page path, for files that have a page; else None."""
        if path.startswith("plugin/skills/mcp-readiness-audit/rules/") and path.endswith(".md"):
            stem = path.rsplit("/", 1)[1][:-3]
            return "rules/" if stem == "00-index" else f"rules/{stem}/"
        return None

    def rewrite_links(self, fragment, source_dir, page):
        """Resolve repo-relative links: rulebook files go to their site page, everything else to GitHub."""

        def fix(match):
            href = html.unescape(match.group(1))
            if re.match(r"^(#|[a-z]+:)", href):
                return match.group(0)
            path, _, anchor = href.partition("#")
            path = posixpath.normpath(posixpath.join(source_dir, path)) if path else source_dir
            target = self.page_for_repo_path(path)
            if target is not None:
                url = posixpath.relpath(target.rstrip("/"), page.rstrip("/") or ".") + "/"
            else:
                url = f"{REPO}/blob/main/{path}"
            return f'href="{html.escape(url + (("#" + anchor) if anchor else ""))}"'

        return re.sub(r'href="([^"]*)"', fix, fragment)

    # ---------- page chrome ----------

    @staticmethod
    def breadcrumb_schema(crumbs):
        """crumbs: (name, page path or None for the current page, which is filled in by the caller)."""
        items = [{"@type": "ListItem", "position": i + 1, "name": name, "item": SITE + (path or "")}
                 for i, (name, path) in enumerate(crumbs)]
        return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}

    def head(self, page, title, description, schema, crumbs=None):
        url = SITE + page
        if crumbs:
            schema = [schema, self.breadcrumb_schema(crumbs)]
        tags = [
            f"<title>{html.escape(title)}</title>",
            f'<meta name="description" content="{html.escape(description)}">',
            f'<link rel="canonical" href="{url}">',
            f'<meta property="og:type" content="{"website" if not page else "article"}">',
            f'<meta property="og:site_name" content="{NAME}">',
            f'<meta property="og:title" content="{html.escape(title)}">',
            f'<meta property="og:description" content="{html.escape(description)}">',
            f'<meta property="og:url" content="{url}">',
            f'<meta property="og:image" content="{IMAGE}">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta property="og:image:alt" content="{NAME}: score the production readiness of your MCP server and gate it in CI. Example scorecard with an overall percentage and per-dimension scores">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:image" content="{IMAGE}">',
            f'<link rel="alternate" type="text/markdown" href="{url}index.md">',
            f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>',
        ]
        self.pages.append((page, title, description))
        return "\n  ".join(tags)

    def rule_page_shell(self, page, head, crumbs, body):
        up = posixpath.relpath(".", page) + "/"
        nav = "\n".join(
            f'<a class="nav-link{" active" if page.startswith(d["page"]) else ""}" '
            f'href="{posixpath.relpath(d["page"], page)}/">{html.escape(d["prefix"])} · {html.escape(d["name"])}</a>'
            for d in self.dims)
        crumb_html = '<span class="breadcrumb-separator">/</span>'.join(
            f'<a href="{posixpath.relpath(p, page)}/">{html.escape(t)}</a>' if p is not None else f"<strong>{html.escape(t)}</strong>"
            for t, p in crumbs)
        return f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#0b1020">
  {head}
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{up}assets/css/style.css">
  <script>try{{document.documentElement.dataset.theme=localStorage.getItem("mcp-docs-theme")||"dark"}}catch(_){{}}</script>
</head>
<body>
  <div class="app-shell">
    <aside class="sidebar" id="sidebar">
      <div class="brand">
        <a class="brand-mark" href="{up}" aria-label="{NAME} home"><span class="brand-mark-inner">M</span></a>
        <div class="brand-copy"><span class="brand-name">MCP Readiness</span><span class="brand-subtitle">RULEBOOK</span></div>
      </div>
      <nav class="side-nav" aria-label="Rulebook dimensions">
        <a class="nav-link" href="{up}">OVERVIEW</a>
        <a class="nav-link{" active" if page == "rules/" else ""}" href="{up}rules/">ALL RULES</a>
        {nav}
      </nav>
    </aside>
    <main class="main-area" id="top">
      <header class="topbar">
        <button class="mobile-menu-button" id="mobile-menu-button" aria-label="Open navigation"><span></span><span></span><span></span></button>
        <div class="breadcrumbs">{crumb_html}</div>
        <div class="topbar-actions"><a class="github-link" href="{REPO}" target="_blank" rel="noopener">GitHub <span>↗</span></a></div>
      </header>
      <div class="content-layout">
        <article class="document-content">
{body}
        </article>
      </div>
      <footer class="page-footer"><span>{NAME}</span><span>Generated from the rulebook in <a href="{REPO}/tree/main/plugin/skills/mcp-readiness-audit/rules">{REPO.split("github.com/")[1]}</a></span></footer>
    </main>
  </div>
  <div class="mobile-overlay" id="mobile-overlay"></div>
  <script>
    document.getElementById("mobile-menu-button").onclick=()=>document.body.classList.toggle("sidebar-open");
    document.getElementById("mobile-overlay").onclick=()=>document.body.classList.remove("sidebar-open");
  </script>
</body>
</html>
"""

    def cta(self, dimension_flag, page):
        return f"""<blockquote class="callout">
<p><strong>Check your MCP server or client against this.</strong> The audit reads your repo and reports each
rule as PASS, PARTIAL, FAIL, MANUAL or N/A with <code>file:line</code> evidence. In Claude Code:</p>
<pre><code>/plugin marketplace add intuit/mcp-readiness-audit
/plugin install mcp-readiness-audit@mcp-readiness-audit
/mcp-readiness-audit --dimension {dimension_flag}</code></pre>
<p>Codex, Cursor, Gemini CLI and Copilot are supported too: see <a href="{posixpath.relpath(".", page)}/#install">Install</a>.</p>
</blockquote>"""

    # ---------- rulebook ----------

    def load_rulebook(self):
        index = (RULES / "00-index.md").read_text()
        m = re.search(r"\*\*Rulebook revision:\*\* (\S+)", index)
        self.revision = m.group(1) if m else ""
        order = []
        for line in index.splitlines():
            m = re.match(r"^\| (P\d) \| ([a-z0-9.,\- ]+\.md) \| ([A-Z]+) \| (.+?) \|$", line)
            if m:
                for f in m.group(2).split(","):
                    order.append((f.strip(), m.group(1), m.group(3), m.group(4)))
        for filename, priority, prefix, name in order:
            text = (RULES / filename).read_text()
            title = text.splitlines()[0].lstrip("# ").strip()
            dim = {
                "file": filename, "stem": filename[:-3], "page": f"rules/{filename[:-3]}",
                "priority": priority, "prefix": prefix, "title": title,
                "name": name + (", part 2" if filename == "tools-design.md" else ""),
                "topic": (name if name.startswith("MCP ") else f"MCP {name}") + (", part 2" if filename == "tools-design.md" else ""),
                "flag": "tools" if filename == "tools-design.md" else filename[:-3],
                "text": text, "rules": self.split_rules(text),
            }
            self.dims.append(dim)
            self.by_file[filename] = dim

    @staticmethod
    def split_rules(text):
        rules, current, in_fence = [], None, False
        for line in text.splitlines():
            if FENCE.match(line):
                in_fence = not in_fence
            heading = None if in_fence else re.match(r"^(#{1,3}) ", line)
            if heading:
                if current:
                    rules.append(current)
                    current = None
                m = RULE_HEADING.match(line)
                if m:
                    current = {"id": m.group(1), "level": m.group(2), "title": m.group(3).strip(), "body": []}
                    continue
            if current:
                current["body"].append(line)
        if current:
            rules.append(current)
        for r in rules:
            body = "\n".join(r["body"]).strip()
            # Each **Field:** line reads as its own paragraph rather than one run-on paragraph.
            r["md"] = re.sub(r"\n(?=\*\*[A-Z][^*\n]{0,40}:\*\*)", "\n\n", body)
            check = re.search(r"\*\*Check:\*\*(.+)", body)
            r["summary"] = clip(plain(check.group(1) if check else body))
        return rules

    # ---------- pages ----------

    def build_home(self, out):
        page_file = out / "index.html"
        doc = page_file.read_text()
        content = render((ROOT / "README.md").read_text())
        content = self.rewrite_links(content, "", "")
        content = add_heading_ids(content, slug_app)
        content = self.order_like_nav(content, doc)
        n_rules = sum(len(d["rules"]) for d in self.dims)
        description = clip(
            f"Open-source audit for Model Context Protocol (MCP) servers and clients: {n_rules} MUST/SHOULD rules "
            "across 14 dimensions (security, OAuth, tool design, CI/CD, observability), with file:line evidence. "
            "Runs in Claude Code, Codex, Cursor, Gemini CLI and Copilot.", 300)
        version = json.loads((ROOT / "plugin/.claude-plugin/plugin.json").read_text())["version"]
        schema = [{"@context": "https://schema.org", "@type": ["SoftwareApplication", "SoftwareSourceCode"], "name": NAME,
                   "url": SITE, "description": description, "codeRepository": REPO, "sameAs": [REPO],
                   "license": "https://www.apache.org/licenses/LICENSE-2.0", "programmingLanguage": "Markdown",
                   "applicationCategory": "DeveloperApplication", "softwareVersion": version, "isAccessibleForFree": True,
                   "author": {"@type": "Organization", "name": "MCP Readiness Audit maintainers", "url": REPO},
                   "keywords": "MCP, Model Context Protocol, MCP security, MCP server checklist, audit"}]
        faq = self.faq_schema((ROOT / "README.md").read_text())
        if faq:
            schema.append(faq)
        head = self.head("", HOME_TITLE, description, schema)
        doc = self.replace_marked(doc, "head", head)
        doc = self.replace_marked(doc, "content", content)
        doc = doc.replace('id="document-content"', 'id="document-content" data-prerendered="true"', 1)
        page_file.write_text(doc)
        self.write_md(out, "", (ROOT / "README.md").read_text(), "")

    @staticmethod
    def faq_schema(readme):
        """FAQPage JSON-LD from the README's "## Frequently asked questions" section (### question, then the answer)."""
        section = re.search(r"^## Frequently asked questions\n(.*?)(?=^## |\Z)", readme, re.S | re.M)
        if not section:
            return None
        entities = []
        for block in re.split(r"^### ", section.group(1), flags=re.M)[1:]:
            question, _, answer = block.partition("\n")
            text = plain(render(answer.strip()))
            if question.strip() and text:
                entities.append({"@type": "Question", "name": question.strip(),
                                 "acceptedAnswer": {"@type": "Answer", "text": text}})
        return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities} if entities else None

    @staticmethod
    def order_like_nav(content, doc):
        """Put README sections in left-nav group order, as app.js does, so the page does not reorder on load."""
        order = [s for group in re.findall(r'data-sections="([^"]+)"', doc) for s in group.split(",")]
        parts = re.split(r'(?=<h2 id=")', content)
        lead, sections = parts[0], {re.match(r'<h2 id="([^"]+)"', p).group(1): p for p in parts[1:]}
        ids = [i for i in order if i in sections] + [i for i in sections if i not in order]
        return lead + "".join(sections[i] for i in ids)

    @staticmethod
    def replace_marked(doc, name, value):
        pattern = re.compile(rf"(<!-- build:{name} -->).*?(<!-- /build:{name} -->)", re.S)
        if not pattern.search(doc):
            sys.exit(f"docs/index.html is missing the <!-- build:{name} --> markers")
        return pattern.sub(lambda m: f"{m.group(1)}\n{value}\n{m.group(2)}", doc)

    def build_rules(self, out):
        page = "rules/"
        n_rules = sum(len(d["rules"]) for d in self.dims)
        cards = "\n".join(
            f'<tr><td>{d["priority"]}</td><td><a href="{d["stem"]}/">{html.escape(d["name"])}</a></td>'
            f'<td><code>{d["prefix"]}</code></td><td>{len(d["rules"])}</td></tr>' for d in self.dims)
        index_html = add_heading_ids(self.rewrite_links(
            render((RULES / "00-index.md").read_text()), "plugin/skills/mcp-readiness-audit/rules", page), slug_github)
        body = (f"<h1>MCP Definition of Done rulebook</h1>\n<p class=\"lead\">{n_rules} MUST and SHOULD rules for "
                "production-ready MCP servers and clients, in 14 dimensions. Each rule says what to check, how to "
                "detect it in a repo, when it applies, and which public standard it comes from.</p>\n"
                f"<table><thead><tr><th>Priority</th><th>Dimension</th><th>Prefix</th><th>Rules</th></tr></thead>"
                f"<tbody>\n{cards}\n</tbody></table>\n{self.cta('<dimension>', page)}\n<hr>\n{index_html}")
        description = clip(f"The MCP Definition of Done: {n_rules} MUST/SHOULD rules for MCP servers and clients across "
                           "security, OAuth, tool design, CI/CD, hosting, observability and governance.")
        head = self.head(page, f"MCP server and client checklist: {n_rules} rules in 14 dimensions | {NAME}", description,
                         {"@context": "https://schema.org", "@type": "CollectionPage", "name": "MCP Definition of Done rulebook",
                          "url": SITE + page, "description": description},
                         [(NAME, ""), ("Rulebook", page)])
        self.write(out, page, self.rule_page_shell(page, head, [("Overview", "."), ("Rulebook", None)], body))
        self.write_md(out, page, (RULES / "00-index.md").read_text(), "plugin/skills/mcp-readiness-audit/rules")
        for d in self.dims:
            self.build_dimension(out, d)

    def build_dimension(self, out, d):
        page = d["page"] + "/"
        listing = "\n".join(
            f'<li><a href="{r["id"].lower()}/"><code>{r["id"]}</code> {html.escape(r["title"])}</a> · {r["level"]}</li>'
            for r in d["rules"])
        full = add_heading_ids(self.rewrite_links(render(d["text"]), "plugin/skills/mcp-readiness-audit/rules", page),
                               slug_github, "1-3")
        full = re.sub(r"<h1[^>]*>.*?</h1>", "", full, count=1, flags=re.S)
        body = (f"<h1>{html.escape(d['title'])}</h1>\n<p class=\"lead\">Priority {d['priority']} dimension of the MCP "
                f"Definition of Done: {len(d['rules'])} rules.</p>\n<ul>\n{listing}\n</ul>\n{self.cta(d['flag'], page)}\n<hr>\n{full}")
        description = clip(f"{d['name']} rules for MCP servers and clients: " +
                           "; ".join(r["title"] for r in d["rules"]))
        head = self.head(page, f"{d['topic']} checklist ({len(d['rules'])} rules) | {NAME}", description,
                         {"@context": "https://schema.org", "@type": "CollectionPage", "name": d["title"],
                          "url": SITE + page, "description": description},
                         [(NAME, ""), ("Rulebook", "rules/"), (d["name"], page)])
        self.write(out, page, self.rule_page_shell(page, head, [("Overview", "."), ("Rulebook", "rules"), (d["name"], None)], body))
        self.write_md(out, page, d["text"], "plugin/skills/mcp-readiness-audit/rules")
        for i, r in enumerate(d["rules"]):
            self.build_rule(out, d, r, d["rules"][i - 1] if i else None, d["rules"][i + 1] if i + 1 < len(d["rules"]) else None)

    def build_rule(self, out, d, r, prev, nxt):
        page = f"{d['page']}/{r['id'].lower()}/"
        rel = lambda x: posixpath.relpath(f"{d['page']}/{x['id'].lower()}", page) + "/"
        pager = " · ".join(filter(None, [
            prev and f'<a href="{rel(prev)}">← {prev["id"]} {html.escape(prev["title"])}</a>',
            f'<a href="../">All {html.escape(d["name"])} rules</a>',
            nxt and f'<a href="{rel(nxt)}">{nxt["id"]} {html.escape(nxt["title"])} →</a>']))
        content = self.rewrite_links(render(r["md"]), "plugin/skills/mcp-readiness-audit/rules", page)
        body = (f"<h1>{r['id']}: {html.escape(r['title'])}</h1>\n<p class=\"lead\"><strong>{r['level']}</strong> · "
                f"<a href=\"../\">{html.escape(d['name'])}</a> (priority {d['priority']}) · MCP Definition of Done, rulebook revision {self.revision}</p>\n"
                f"{content}\n{self.cta(d['flag'], page)}\n<p>{pager}</p>")
        title = f"{r['title']} ({r['id']}) | {d['topic']} checklist"
        head = self.head(page, title, r["summary"],
                         {"@context": "https://schema.org", "@type": "TechArticle", "headline": f"{r['id']}: {r['title']}",
                          "description": r["summary"], "url": SITE + page,
                          "isPartOf": {"@type": "CollectionPage", "name": d["title"], "url": SITE + d["page"] + "/"}},
                         [(NAME, ""), ("Rulebook", "rules/"), (d["name"], d["page"] + "/"), (r["id"], page)])
        crumbs = [("Overview", "."), ("Rulebook", "rules"), (d["name"], d["page"]), (r["id"], None)]
        self.write(out, page, self.rule_page_shell(page, head, crumbs, body))
        self.write_md(out, page, f"# {r['id']}: {r['title']}\n\n**{r['level']}** · {d['name']} · rulebook revision {self.revision}\n\n{r['md']}\n",
                      "plugin/skills/mcp-readiness-audit/rules")

    @staticmethod
    def write_md(out, page, text, source_dir):
        """Markdown twin of a page (<page>index.md), with repo-relative links made absolute so they work off GitHub."""

        def fix(match):
            href = match.group(2)
            if re.match(r"^(#|[a-z]+:)", href):
                return match.group(0)
            path, _, anchor = href.partition("#")
            path = posixpath.normpath(posixpath.join(source_dir, path)) if path else source_dir
            return f"{match.group(1)}({REPO}/blob/main/{path}{('#' + anchor) if anchor else ''})"

        target = out / page / "index.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(re.sub(r"(\[[^\]]*\])\(([^)\s]+)\)", fix, text))

    @staticmethod
    def write(out, page, text):
        target = out / page / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def build_indexes(self, out):
        urls = "\n".join(f"  <url><loc>{SITE}{p}</loc></url>" for p, _, _ in self.pages)
        (out / "sitemap.xml").write_text(
            f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
        lines = [f"# {NAME}", "",
                 "> Open-source audit for MCP (Model Context Protocol) servers and clients against the MCP Definition of "
                 "Done: MUST/SHOULD rules in 14 dimensions, reported with file:line evidence. Runs as an Agent Skill in "
                 "Claude Code, Codex, Cursor, Gemini CLI and Copilot.", "",
                 f"- [Overview, install and usage]({SITE})", f"- [Source repository]({REPO})",
                 f"- [Rulebook index]({SITE}rules/)", ""]
        for d in self.dims:
            lines += [f"## {d['title']}", ""]
            lines += [f"- [{r['id']}: {r['title']}]({SITE}{d['page']}/{r['id'].lower()}/): {r['level']}. {r['summary']}"
                      for r in d["rules"]]
            lines.append("")
        lines.insert(lines.index(f"- [Rulebook index]({SITE}rules/)") + 1,
                     f"- [Full rulebook in one file]({SITE}llms-full.txt)")
        (out / "llms.txt").write_text("\n".join(lines))
        full = [f"# {NAME}: full rulebook", "",
                f"> Every rule of the MCP Definition of Done in one file. Rulebook revision {self.revision}. "
                f"Source: {REPO}. Per-rule pages: {SITE}rules/", ""]
        for d in self.dims:
            full += [f"## {d['title']}", ""]
            for r in d["rules"]:
                full += [f"### {r['id']} · {r['level']} · {r['title']}", f"{SITE}{d['page']}/{r['id'].lower()}/", "", r["md"], ""]
        (out / "llms-full.txt").write_text("\n".join(full))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default="_site", help="output directory (default: _site)")
    out = (ROOT / parser.parse_args().out).resolve()
    if out == ROOT / "docs" or ROOT not in out.parents:
        sys.exit("--out must be a new directory inside the repo, not docs/")
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "docs", out)
    site = Site()
    site.load_rulebook()
    site.build_home(out)
    site.build_rules(out)
    site.build_indexes(out)
    print(f"Built {len(site.pages)} pages into {out.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
