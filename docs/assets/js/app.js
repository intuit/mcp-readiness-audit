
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
  let scrollObserver = null;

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

    renderer.link = function ({ href, title, text }) {
      const safeHref = resolveRepositoryLink(href);

      const titleAttribute = title
        ? ` title="${escapeAttribute(title)}"`
        : "";

      const external = /^https?:\/\//.test(safeHref);

      const target = external
        ? ' target="_blank" rel="noopener noreferrer"'
        : "";

      return `<a href="${escapeAttribute(safeHref)}"${titleAttribute}${target}>${text}</a>`;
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

  async function loadReadme() {
    try {
      // Fetch the root README directly from GitHub.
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

      // Preserve all existing documentation functionality.
      decorateHeadings();
      buildTableOfContents();
      decorateCodeBlocks();
      buildSearchIndex();
      observeActiveHeading();
      updateSidebarFromHash();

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

      headingIndex.push({
        id,
        text: heading.textContent.trim(),
        level: Number(heading.tagName.substring(1))
      });
    });
  }

  // --------------------------------------------------
  // Right-side table of contents
  // --------------------------------------------------

  function buildTableOfContents() {
    const headings = content.querySelectorAll("h2, h3");

    toc.innerHTML = "";

    if (!headings.length) {
      toc.innerHTML =
        '<span class="toc-placeholder">No sections found</span>';

      return;
    }

    headings.forEach((heading) => {
      const link = document.createElement("a");

      link.href = `#${heading.id}`;
      link.textContent = heading.textContent;

      link.className = `toc-link ${
        heading.tagName === "H3" ? "toc-h3" : ""
      }`;

      link.dataset.target = heading.id;

      link.addEventListener("click", () => {
        closeMobileSidebar();
      });

      toc.appendChild(link);
    });
  }

  function observeActiveHeading() {
    if (scrollObserver) {
      scrollObserver.disconnect();
    }

    const headings = content.querySelectorAll("h2, h3");

    scrollObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort(
            (a, b) =>
              a.boundingClientRect.top - b.boundingClientRect.top
          );

        if (visible.length) {
          setActiveTocLink(visible[0].target.id);
        }
      },
      {
        rootMargin: "-100px 0px -70% 0px",
        threshold: 0
      }
    );

    headings.forEach((heading) => {
      scrollObserver.observe(heading);
    });
  }

  function setActiveTocLink(id) {
    document.querySelectorAll(".toc-link").forEach((link) => {
      link.classList.toggle("active", link.dataset.target === id);
    });

    const matchingNav = document.querySelector(
      `.nav-link[href="#${CSS.escape(id)}"]`
    );

    if (matchingNav) {
      setActiveSidebarLink(matchingNav);
    }
  }

  // --------------------------------------------------
  // Left sidebar navigation
  // --------------------------------------------------

  function setActiveSidebarLink(activeLink) {
    document.querySelectorAll(".nav-link").forEach((link) => {
      link.classList.toggle("active", link === activeLink);
    });
  }

  function updateSidebarFromHash() {
    const hash = window.location.hash;

    if (!hash) return;

    const link = document.querySelector(
      `.nav-link[href="${CSS.escape(hash)}"]`
    );

    if (link) {
      setActiveSidebarLink(link);
    }
  }

  document.querySelectorAll(".nav-link").forEach((link) => {
    link.addEventListener("click", () => {
      setActiveSidebarLink(link);
      closeMobileSidebar();
    });
  });

  window.addEventListener("hashchange", updateSidebarFromHash);

  // --------------------------------------------------
  // Code blocks and copy buttons
  // --------------------------------------------------

  function decorateCodeBlocks() {
    content.querySelectorAll("pre code").forEach((code) => {
      if (window.hljs) {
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
  configureMarkdown();
  loadReadme();

})();
