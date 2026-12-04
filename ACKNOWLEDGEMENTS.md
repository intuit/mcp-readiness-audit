# Acknowledgements

The MCP Definition of Done builds on public specifications, standards and guidance. Each rule cites its
sources in a **Refs** line. This file lists those sources, the licence each publisher states, and how this
project uses them.

**How this project uses them.** Rules are written in this project's own words. They cite sources by name,
rule ID or clause number and link to the original, and they don't reproduce the sources' text. Where a
rule quotes a measured figure from a source, it names the source. Nothing here is endorsed by, or affiliated
with, any of these publishers.

Licences are as each publisher states them at the time of writing. Check the source before you reuse its
material yourself.

| Source | Publisher | Licence as stated | How it is used here |
|---|---|---|---|
| [Model Context Protocol specification](https://modelcontextprotocol.io/specification/2026-07-28) | MCP project | Apache-2.0 for code and specification; CC BY 4.0 for other documentation ([governance](https://modelcontextprotocol.io/community/governance)) | Cited and linked; baseline for every dimension |
| [OWASP MCP Top 10](https://owasp.org/www-project-mcp-top-10/) | OWASP Foundation | CC BY-NC-SA 4.0 (the project page also says CC BY-SA 4.0) | Cited by category ID and name only. **Never quote its text in this repo.** |
| [OWASP Top 10 for LLM / Agentic Applications](https://genai.owasp.org/), [API Security Top 10](https://owasp.org/API-Security/), [ASVS](https://owasp.org/www-project-application-security-verification-standard/), [Cheat Sheets](https://cheatsheetseries.owasp.org/) | OWASP Foundation | CC BY-SA 4.0 | Cited by ID and linked |
| OAuth 2.1 draft, RFC 6750, 7636, 8707, 8725, 9068, 9207, 9700, 9728 | IETF | IETF Trust Legal Provisions | Cited and linked |
| [CWE](https://cwe.mitre.org/) | MITRE | CWE Terms of Use | Cited by CWE ID |
| NIST SP 800-53, 800-204D, 800-207, 800-207A, 800-218; NIST AI RMF | NIST | US government work, not subject to copyright in the US | Cited by control or section |
| [MCP security guidance (Jun 2026)](https://media.defense.gov/2026/Jun/02/2003943289/-1/-1/0/CSI_MCP_SECURITY.PDF) | NSA / CISA | US government work | Cited and linked |
| [SLSA](https://slsa.dev/) | OpenSSF | Community Specification License 1.0 | Cited and linked |
| [OpenSSF Scorecard](https://github.com/ossf/scorecard) | OpenSSF | Apache-2.0 | Cited by check name |
| [W3C Trace Context](https://www.w3.org/TR/trace-context/) | W3C | W3C Document License | Cited and linked |
| [Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents), [Advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) | Anthropic | All rights reserved | Tool-design and eval guidance described in this project's words; measured figures quoted with attribution |
| ISO/IEC 27001:2022, ISO/IEC 42001 | ISO / IEC | Copyrighted, sold by the publisher | Clause numbers only, in the informative regulatory mapping. **Never quote their text.** |
| SOC 2 (AICPA Trust Services Criteria), PCI DSS v4.0 | AICPA, PCI SSC | Copyrighted | Named only, in the informative regulatory mapping |
| EU AI Act, GDPR, DORA, HIPAA, SOX and other laws | Legislators | Official legal texts | Article or section references only, in the informative regulatory mapping |

## Trademarks

OWASP is a registered trademark of the OWASP Foundation. Model Context Protocol and MCP, SLSA, OpenSSF,
CWE, ISO, SOC 2 and PCI DSS, and the names of the AI tools in [docs/SUPPORTED_TOOLS.md](docs/SUPPORTED_TOOLS.md),
belong to their owners. They are used here only to identify the standard or product being referred to.

## Adding a source

A new or changed rule that cites a new source adds a row to this table in the same pull request. See
"Cite a source" in [CONTRIBUTING.md](CONTRIBUTING.md).
