
(() => {
  "use strict";

  const REPOSITORY = "https://github.com/intuit/mcp-readiness-audit";
  const BRANCH = "main";

  const content = document.getElementById("document-content");
  const toc = document.getElementById("table-of-contents");
  const themeToggle = document.getElementById("theme-toggle");
  const searchInput = document.getElementById("search-input");
  const searchResults = document.getElementById("search-results");
  const mobileMenuButton = document.getElementById("mobile-menu-button");
  const mobileOverlay = document.getElementById("mobile-overlay");

  let headingIndex = [];

  // --------------------------------------------------
  // Theme
  // --------------------------------------------------

  function setTheme(theme) {
    document.documentElement.dataset.theme = theme;

    const isLight = theme === "light";

    themeToggle.setAttribute(
      "aria-label",
      isLight ? "Switch to dark theme" : "Switch to light theme"
    );

    const highlightTheme = document.getElementById("highlight-theme");

    highlightTheme.href = isLight
      ? "https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.10.0/styles/github.min.css"
      : "https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.10.0/styles/github-dark.min.css";

    try {
      localStorage.setItem("mcp-docs-theme", theme);
    } catch (_) {
      // Theme still works when browser storage is unavailable.
    }
  }

  function initialiseTheme() {
    let savedTheme = "dark";

    try {
      savedTheme = localStorage.getItem("mcp-docs-theme") || "dark";
    } catch (_) {
      // Dark theme is the default.
    }

    setTheme(savedTheme);

    themeToggle.addEventListener("click", () => {
      const nextTheme =
        document.documentElement.dataset.theme === "dark"
          ? "light"
          : "dark";

      setTheme(nextTheme);
    });
  }

  // --------------------------------------------------
  // Markdown rendering helpers
  // --------------------------------------------------

  function slugify(value) {
    return value
      .toLowerCase()
      .trim()
      .replace(/[`~!@#$%^&*()=+[\]{}|\\:;"'<>,.?/]/g, "")
      .replace(/\s+/g, "-")
      .replace(/-+/g, "-");
  }

  function resolveRepositoryLink(href) {
    if (!href) return href;

    // Keep in-page anchors, absolute URLs, email links and special URLs.
    if (
      href.startsWith("#") ||
      href.startsWith("https://") ||
      href.startsWith("http://") ||
      href.startsWith("mailto:") ||
      href.startsWith("tel:") ||
      href.startsWith("data:")
    ) {
      return href;
    }

    // Resolve README-relative links to their actual repository files.
    const cleanHref = href.replace(/^\.\//, "");
    const [path, ...fragmentParts] = cleanHref.split("#");

    const fragment = fragmentParts.length
      ? `#${fragmentParts.join("#")}`
      : "";

    return `${REPOSITORY}/blob/${BRANCH}/${path}${fragment}`;
  }

  function configureMarkdown() {
    marked.setOptions({
      gfm: true,
      breaks: false
    });

    const renderer = new marked.Renderer();

    renderer.link = function ({ href, title, tokens, text }) {
      // Render inline markdown inside link text (e.g. [`security`](...)).
      const label = tokens ? this.parser.parseInline(tokens) : text;
      const safeHref = resolveRepositoryLink(href);

      const titleAttribute = title
        ? ` title="${escapeAttribute(title)}"`
        : "";

      const external = /^https?:\/\//.test(safeHref);

      const target = external
        ? ' target="_blank" rel="noopener noreferrer"'
        : "";

      return `<a href="${escapeAttribute(safeHref)}"${titleAttribute}${target}>${label}</a>`;
    };

    marked.use({ renderer });
  }

  function escapeAttribute(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/"/g, "&quot;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  // --------------------------------------------------
  // Load and render README
  // --------------------------------------------------

  // Initialise documentation features on the rendered README.
  function initialiseContent() {
    decorateHeadings();
    orderSectionsByGroup();
    enhanceContent();
    decorateCodeBlocks();
    buildSearchIndex();
    observeSections();
    updateSidebarFromHash();
  }

  async function loadReadme() {
    // The published site is built by scripts/build_site.py with the README
    // already in the page, so crawlers can read it. Fetch only when serving
    // docs/ as is (local preview).
    if (content.dataset.prerendered === "true") {
      initialiseContent();
      return;
    }

    try {
      // Fetch the single source-of-truth README from GitHub.
      // No docs/README.md copy is required.

      const README_URL =
        "https://raw.githubusercontent.com/intuit/mcp-readiness-audit/main/README.md";

      const response = await fetch(README_URL, {
        cache: "no-cache"
      });

      if (!response.ok) {
        throw new Error(`README request failed: ${response.status}`);
      }

      const markdown = await response.text();

      content.innerHTML = marked.parse(markdown);
      initialiseContent();

    } catch (error) {
      console.error("Unable to load README:", error);

      content.innerHTML = `
        <div class="load-error">
          <h1>Unable to load documentation</h1>
          <p>The README could not be loaded.</p>
          <p>Please check that the repository is public
          and the README is accessible.</p>
          <p class="error-detail">
            ${escapeAttribute(error.message)}
          </p>
        </div>
      `;
    }
  }

  function decorateHeadings() {
    const headings = content.querySelectorAll("h1, h2, h3, h4");
    const usedIds = new Set();

    headings.forEach((heading) => {
      const baseId = slugify(heading.textContent) || "section";

      let id = baseId;
      let counter = 2;

      while (usedIds.has(id)) {
        id = `${baseId}-${counter++}`;
      }

      usedIds.add(id);
      heading.id = id;
    });
  }

  // --------------------------------------------------
  // RIGHT SIDEBAR: SUBHEADINGS ONLY
  // --------------------------------------------------

  // Left nav = groups. Right TOC = the h2 headings inside the active group.
  let currentGroup = null;

  function buildTableOfContents(group) {
    toc.innerHTML = "";

    const ids = group.dataset.sections.split(",");
    const headings = ids
      .map((id) => document.getElementById(id))
      .filter(Boolean);

    if (!headings.length) {
      toc.innerHTML = '<span class="toc-placeholder">No sections</span>';
      return;
    }

    headings.forEach((heading) => {
      const link = document.createElement("a");
      link.href = `#${heading.id}`;
      link.textContent = heading.textContent;
      link.className = "toc-link toc-h3";
      link.dataset.target = heading.id;
      link.addEventListener("click", closeMobileSidebar);
      toc.appendChild(link);
    });

    observeSubHeadings(headings);
  }

  function activateGroup(group) {
    if (group === currentGroup) return;
    currentGroup = group;
    setActiveSidebarLink(group);

    const crumb = document.querySelector(".breadcrumbs strong");
    if (crumb) crumb.textContent = group.textContent.trim();

    buildTableOfContents(group);
  }

  function groupForId(id) {
    return Array.from(document.querySelectorAll(".nav-group")).find((g) =>
      g.dataset.sections.split(",").includes(id)
    );
  }

  function observeSections() {
    const h2s = Array.from(content.querySelectorAll("h2"));
    if (!h2s.length) return;

    const TOP_LINE = 220;

    const update = () => {
      // Sections in the last screen of the page can never scroll up to
      // TOP_LINE. Over that last screen, slide the activation line down to
      // the bottom of the viewport so each of them still becomes active.
      const vh = window.innerHeight;
      const remaining =
        document.documentElement.scrollHeight - vh - window.scrollY;
      const line =
        remaining < vh
          ? TOP_LINE + (vh - TOP_LINE) * (1 - Math.max(remaining, 0) / vh)
          : TOP_LINE;

      let current = h2s[0];
      for (const h of h2s) {
        if (h.getBoundingClientRect().top <= line) current = h;
        else break;
      }

      // After a nav click that lands at the very bottom, honour the link.
      if (remaining <= 4) {
        const hashTarget = document.getElementById(
          decodeURIComponent(window.location.hash.slice(1))
        );
        if (hashTarget && h2s.includes(hashTarget)) {
          const top = hashTarget.getBoundingClientRect().top;
          if (top >= 0 && top < vh) current = hashTarget;
        }
      }

      const group = groupForId(current.id);
      if (group) activateGroup(group);
    };

    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  let subObserver = null;

  function observeSubHeadings(elements) {
    if (subObserver) subObserver.disconnect();

    subObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible.length) setActiveTocLink(visible[0].target.id);
      },
      { rootMargin: "-100px 0px -70% 0px", threshold: 0 }
    );

    elements.forEach((el) => subObserver.observe(el));
  }

  function setActiveTocLink(id) {
    document.querySelectorAll(".toc-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.target === id);
    });
  }

  // --------------------------------------------------
  // LEFT SIDEBAR: MAJOR HEADINGS
  // --------------------------------------------------

  function setActiveSidebarLink(activeLink) {
    document.querySelectorAll(".nav-link").forEach((link) => {
      link.classList.toggle("active", link === activeLink);
    });
  }

  function updateSidebarFromHash() {
    const id = decodeURIComponent(window.location.hash.slice(1));
    const group = id && groupForId(id);
    if (group) activateGroup(group);
  }

  document.querySelectorAll(".nav-link").forEach((link) => {
    link.addEventListener("click", closeMobileSidebar);
  });

  window.addEventListener("hashchange", updateSidebarFromHash);

  // The README interleaves groups (e.g. "Using it in CI" sits between
  // Usage and How it works). Render sections in left-nav group order so
  // scrolling runs through one group at a time.
  function orderSectionsByGroup() {
    const order = Array.from(document.querySelectorAll(".nav-group"))
      .flatMap((g) => g.dataset.sections.split(","));

    const sections = new Map();

    content.querySelectorAll("h2").forEach((h2) => {
      const nodes = [h2];
      let node = h2.nextElementSibling;
      while (node && node.tagName !== "H2") {
        nodes.push(node);
        node = node.nextElementSibling;
      }
      sections.set(h2.id, nodes);
    });

    const ordered = [
      ...order.filter((id) => sections.has(id)),
      // Any heading not assigned to a group keeps its place at the end.
      ...Array.from(sections.keys()).filter((id) => !order.includes(id))
    ];

    ordered.forEach((id) => {
      sections.get(id).forEach((n) => content.appendChild(n));
    });
  }

  // --------------------------------------------------
  // Reader enhancements (presentation only; README stays the source)
  // --------------------------------------------------

  const PRIORITY_WEIGHT = { P0: 3, P1: 2, P2: 1, P3: 0 };
  const STATUSES = ["PASS", "PARTIAL", "FAIL", "MANUAL", "N/A"];

  function badge(text, kind) {
    const el = document.createElement("span");
    el.className = `badge badge-${kind}`;
    el.textContent = text;
    return el;
  }

  function enhanceTables() {
    content.querySelectorAll("table").forEach((table) => {
      // Horizontal scroll for wide tables instead of squashed columns.
      const wrap = document.createElement("div");
      wrap.className = "table-wrap";
      table.parentNode.insertBefore(wrap, table);
      wrap.appendChild(table);

      let hasPriority = false;

      table.querySelectorAll("tbody tr").forEach((row) => {
        row.querySelectorAll("td").forEach((cell) => {
          const text = cell.textContent.trim();

          if (/^P[0-3]$/.test(text)) {
            hasPriority = true;
            const level = text.toLowerCase();
            row.classList.add("row-priority", `row-${level}`);
            cell.textContent = "";
            cell.appendChild(badge(text, level));
          } else if (STATUSES.includes(text)) {
            const kind = text === "N/A" ? "na" : text.toLowerCase();
            cell.textContent = "";
            cell.appendChild(badge(text, `status-${kind}`));
          } else if (/^[A-Z]{2,4}$/.test(text) && cell.cellIndex === 2) {
            cell.innerHTML = `<code class="prefix-chip">${text}</code>`;
          }
        });
      });

      if (hasPriority) {
        const legend = document.createElement("div");
        legend.className = "priority-legend";
        legend.append("Priority weight in the overall score:");
        Object.entries(PRIORITY_WEIGHT).forEach(([p, w]) => {
          const item = document.createElement("span");
          item.className = "legend-item";
          item.append(badge(p, p.toLowerCase()), ` ×${w}`);
          legend.appendChild(item);
        });
        wrap.after(legend);
      }
    });
  }

  function enhanceCallouts() {
    content.querySelectorAll("blockquote").forEach((quote) => {
      const lead = quote.querySelector("p > strong:first-child");
      if (lead && /^status/i.test(lead.textContent)) {
        quote.classList.add("callout", "callout-warning");
      } else {
        quote.classList.add("callout");
      }
    });
  }

  function enhanceLists() {
    content.querySelectorAll("ul").forEach((list) => {
      const items = Array.from(list.children);
      const allLead =
        items.length >= 3 &&
        items.every(
          (li) =>
            li.firstElementChild &&
            li.firstElementChild.tagName === "STRONG" &&
            li.firstChild === li.firstElementChild
        );
      if (!allLead) return;

      list.classList.add("keypoints");
      items.forEach((li) => {
        const lead = li.firstElementChild;
        lead.classList.add("keypoint-title");
        lead.textContent = lead.textContent.replace(/[.:]\s*$/, "");
      });

      // Short, parallel benefits read better side by side.
      if (items.length >= 6 && items.every((li) => li.textContent.length < 260)) {
        list.classList.add("keypoints-grid");
      }
    });

    // Numbered procedures (e.g. "How it works") become steps.
    content.querySelectorAll("ol").forEach((list) => {
      const items = Array.from(list.children);
      if (items.length >= 3 && items.every((li) => li.firstElementChild?.tagName === "STRONG")) {
        list.classList.add("steps");
      }
    });
  }

  function enhanceIntro() {
    const h1 = content.querySelector("h1");
    const first = h1 && h1.nextElementSibling;
    if (first && first.tagName === "P") first.classList.add("lead");
  }

  function enhanceContent() {
    enhanceIntro();
    enhanceCallouts();
    enhanceTables();
    enhanceLists();
  }

  function initReadingProgress() {
    const bar = document.createElement("div");
    bar.className = "reading-progress";
    document.body.appendChild(bar);

    const update = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = `scaleX(${max > 0 ? window.scrollY / max : 0})`;
    };
    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  // --------------------------------------------------
  // Code blocks and copy buttons
  // --------------------------------------------------

  function decorateCodeBlocks() {
    content.querySelectorAll("pre code").forEach((code) => {

      // Language as written in the README; blocks without one (command
      // lists, trees, report excerpts) are left as plain text rather than
      // letting highlight.js guess.
      const lang = (code.className.match(/language-(\w+)/) || [])[1];

      if (window.hljs && lang) {
        window.hljs.highlightElement(code);
      }

      const pre = code.parentElement;

      if (pre.querySelector(".copy-code")) return;

      const button = document.createElement("button");

      button.className = "copy-code";
      button.type = "button";
      button.textContent = "Copy";

      button.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(code.innerText);

          button.textContent = "Copied!";

          setTimeout(() => {
            button.textContent = "Copy";
          }, 1400);

        } catch (error) {
          button.textContent = "Copy failed";

          setTimeout(() => {
            button.textContent = "Copy";
          }, 1400);
        }
      });

      pre.appendChild(button);

      if (lang && !pre.querySelector(".code-lang")) {
        const label = document.createElement("span");
        label.className = "code-lang";
        label.textContent = lang === "sh" ? "shell" : lang;
        pre.appendChild(label);
      }
    });
  }

  // --------------------------------------------------
  // Search
  // --------------------------------------------------

  function buildSearchIndex() {
    headingIndex = Array.from(
      content.querySelectorAll("h1, h2, h3, h4")
    ).map((heading) => {

      const sectionText = getSectionText(heading);

      return {
        id: heading.id,
        title: heading.textContent.trim(),
        text: sectionText
      };
    });
  }

  function getSectionText(heading) {
    let text = "";

    let node = heading.nextElementSibling;

    while (node && !/^H[1-4]$/.test(node.tagName)) {
      text += ` ${node.innerText || ""}`;
      node = node.nextElementSibling;
    }

    return text.trim();
  }

  function showSearchResults(query) {
    const normalized = query.toLowerCase().trim();

    if (!normalized) {
      searchResults.hidden = true;
      searchResults.innerHTML = "";
      return;
    }

    const matches = headingIndex
      .map((item) => {

        const titleMatch = item.title.toLowerCase().includes(normalized);
        const textMatch = item.text.toLowerCase().includes(normalized);

        return {
          ...item,
          score: titleMatch ? 2 : textMatch ? 1 : 0
        };
      })
      .filter((item) => item.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, 8);

    searchResults.innerHTML = "";
    searchResults.hidden = false;

    if (!matches.length) {
      searchResults.innerHTML =
        '<div class="search-empty">No matching sections found.</div>';

      return;
    }

    matches.forEach((match) => {

      const link = document.createElement("a");

      link.className = "search-result";
      link.href = `#${match.id}`;

      const title = document.createElement("span");

      title.className = "search-result-title";
      title.textContent = match.title;

      const snippet = document.createElement("span");

      snippet.className = "search-result-snippet";
      snippet.textContent =
        match.text.slice(0, 130) || "Jump to this section";

      link.append(title, snippet);

      link.addEventListener("click", () => {
        searchResults.hidden = true;
        searchInput.value = "";
        closeMobileSidebar();
      });

      searchResults.appendChild(link);
    });
  }

  searchInput.addEventListener("input", (event) => {
    showSearchResults(event.target.value);
  });

  document.addEventListener("click", (event) => {

    if (
      !searchResults.contains(event.target) &&
      !searchInput.contains(event.target)
    ) {
      searchResults.hidden = true;
    }
  });

  document.addEventListener("keydown", (event) => {

    if (
      event.key === "/" &&
      !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)
    ) {
      event.preventDefault();
      searchInput.focus();
    }

    if (event.key === "Escape") {
      searchResults.hidden = true;
      searchInput.blur();
      closeMobileSidebar();
    }
  });

  // --------------------------------------------------
  // Mobile navigation
  // --------------------------------------------------

  function closeMobileSidebar() {
    document.body.classList.remove("sidebar-open");
  }

  mobileMenuButton.addEventListener("click", () => {
    document.body.classList.toggle("sidebar-open");
  });

  mobileOverlay.addEventListener("click", closeMobileSidebar);

  // --------------------------------------------------
  // Start
  // --------------------------------------------------

  initialiseTheme();
  initReadingProgress();
  configureMarkdown();
  loadReadme();

})();
