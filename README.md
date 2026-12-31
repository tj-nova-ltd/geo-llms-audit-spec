<p align="center"><img src="./assets/banner.png" alt="geo-llms-audit-spec banner" width="100%" /></p>

# GEO / AI Search Visibility Auditor, FixPack Generator & MCP Server

> Zero-dependency Python CLI, GitHub Action, and **MCP Server** to measure and fix how ChatGPT Search, Perplexity, Claude Search, and Google AI Overviews discover and cite your site.

[![CI](https://github.com/tj-nova-ltd/geo-llms-audit-spec/actions/workflows/ci.yml/badge.svg)](https://github.com/tj-nova-ltd/geo-llms-audit-spec/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/geo-llms-audit.svg)](https://pypi.org/project/geo-llms-audit/)
[![License: MIT](https://img.shields.io/badge/License-MIT-0f766e.svg)](./LICENSE)
[![Findable Web App](https://img.shields.io/badge/Live_Web_Auditor-tjnova.shop-2563eb)](https://www.tjnova.shop/)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-tj-nova-ltd-geo-llms-audit-spec-4410fa94/badge.svg)](https://www.tensorblock.co/mcp/servers/github-tj-nova-ltd-geo-llms-audit-spec-4410fa94)


---

## Why GEO Needs Its Own Linter

Many sites accidentally block live **AI search/citation bots** (`OAI-SearchBot`, `PerplexityBot`, `Claude-SearchBot`) while trying to block **training crawlers** (`GPTBot`, `ClaudeBot`, `Google-Extended`, `CCBot`), or ship without `/llms.txt` and machine-readable JSON-LD.

`geo-llms-audit-spec` runs in under 2 seconds with **zero third-party dependencies** and gives you:
1. **0–100 Weighted GEO Score** across AI Bot Radar, `/llms.txt` & `/llms-full.txt`, JSON-LD schemas, metadata, XML sitemap, and HTTPS transport.
2. **One-Command FixPack (`--fix-pack ./out`)** generating ready-to-deploy `llms.txt`, search-friendly `robots.txt`, and `schema-org.json`.
3. **CI Gate (`--min-score 80`)** + composite **GitHub Action**.
4. **Native MCP Server (`mcp_server.py`)** so Claude Desktop, Cursor, or Windsurf can audit and patch any site inline.

---

## Quick Start (30 Seconds)

```bash
# Audit any live site as a readable table
python geo_audit_cli.py https://example.com --format table

# Audit and auto-generate ready-to-deploy llms.txt + robots.txt + schema-org.json
python geo_audit_cli.py https://example.com --fix-pack ./geo-fixpack

# Enforce a minimum GEO score in CI
python geo_audit_cli.py https://example.com --min-score 80 --format markdown
```

Or install as a package:

```bash
pip install geo-llms-audit
geo-audit https://example.com --format table
```

---

## Use as an MCP Server (Claude Desktop / Cursor)

```json
{
  "mcpServers": {
    "geo-audit": {
      "command": "python",
      "args": ["/path/to/geo-llms-audit-spec/mcp_server.py"]
    }
  }
}
```

Exposed MCP tools:
- `audit_geo_visibility(url)` — full 0–100 JSON diagnostic + bot matrix + recommendations
- `generate_geo_fixpack(url, out_dir, block_training_bots=true)` — writes `llms.txt`, `robots.txt`, `schema-org.json`

---

## Use as a GitHub Action

```yaml
- name: Enforce GEO / AI Search Score
  uses: tj-nova-ltd/geo-llms-audit-spec@main
  with:
    url: https://your-domain.com
    min-score: "80"
    format: markdown
```

---

## Templates & Benchmarks

- [`templates/llms.txt.example`](./templates/llms.txt.example) — clean `llms.txt` specification template
- [`templates/robots-ai-friendly.txt`](./templates/robots-ai-friendly.txt) — separate search/citation vs. training crawlers
- [`case-studies/production-geo-benchmarks.md`](./case-studies/production-geo-benchmarks.md) — production benchmark observations

Need a hosted web dashboard with multi-page crawling and historical tracking? Try **[Findable (`www.tjnova.shop`)](https://www.tjnova.shop/)**.

## License

MIT License — Copyright (c) 2026 TJ NOVA LTD. See [`LICENSE`](./LICENSE).
