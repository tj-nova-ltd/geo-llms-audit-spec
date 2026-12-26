#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-dependency GEO (Generative Engine Optimization) & AI Search Visibility Auditor.

Evaluates any website across 6 weighted dimensions (0-100):
  1. AI Search & Citation Bot Access (robots.txt first-match policy, separating
     live citation bots from model training crawlers)
  2. LLMs Discovery Files (/llms.txt and /llms-full.txt)
  3. Structured Data (JSON-LD schemas: Organization, WebSite, SoftwareApplication, etc.)
  4. Metadata & Social Graph Completeness (title, description, canonical, OG, Twitter)
  5. Sitemap Discovery (/sitemap.xml)
  6. Technical Transport Signals (HTTPS + HTTP 200)

Also generates ready-to-deploy FixPacks (--fix-pack ./out) containing customized
llms.txt, robots.txt, and schema-org.json files.
"""
from __future__ import annotations

import argparse
import html as html_mod
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

__version__ = "1.1.0"

AI_SEARCH_BOTS = [
    "OAI-SearchBot",
    "ChatGPT-User",
    "PerplexityBot",
    "Perplexity-User",
    "Claude-SearchBot",
    "Claude-User",
]

AI_TRAINING_BOTS = [
    "GPTBot",
    "ClaudeBot",
    "Google-Extended",
    "CCBot",
    "Bytespider",
]


def fetch_text(url: str, timeout: int = 12) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"GEO-Audit-CLI/{__version__} (+https://github.com/tj-nova-ltd/geo-llms-audit-spec)"
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, ""
    except Exception:
        return 0, ""


def check_bot_allowed(robots_txt: str, bot_name: str, target_path: str = "/") -> bool:
    """Evaluate robots.txt using deterministic RFC 9309 group matching."""
    if not robots_txt.strip():
        return True
    lines = [line.split("#", 1)[0].strip() for line in robots_txt.splitlines()]
    rules: dict[str, list[tuple[str, str]]] = {}
    current_agents: list[str] = []
    seen_rule_in_group = False

    for line in lines:
        if not line or ":" not in line:
            continue
        key, val = [x.strip() for x in line.split(":", 1)]
        kl = key.lower()
        if kl == "user-agent":
            if seen_rule_in_group:
                current_agents = [val.lower()]
                seen_rule_in_group = False
            else:
                current_agents.append(val.lower())
        elif kl in ("allow", "disallow") and current_agents:
            seen_rule_in_group = True
            for ag in current_agents:
                rules.setdefault(ag, []).append((kl, val))

    agent_rules = rules.get(bot_name.lower(), rules.get("*", []))
    if not agent_rules:
        return True

    # Longest path prefix match (ties favor Allow per RFC 9309)
    best_len = -1
    best_allow = True
    for action, pattern in agent_rules:
        if pattern == "":
            if action == "disallow" and best_len < 0:
                best_allow = True
            continue
        if target_path.startswith(pattern):
            plen = len(pattern)
            if plen > best_len or (plen == best_len and action == "allow"):
                best_len = plen
                best_allow = action == "allow"
    return best_allow


def _extract_tag(pattern: str, text: str) -> str:
    m = re.search(pattern, text, flags=re.S | re.I)
    if not m:
        return ""
    return html_mod.unescape(re.sub(r"\s+", " ", m.group(1)).strip())


def extract_page_metadata(html_doc: str) -> dict[str, Any]:
    title = _extract_tag(r"<title[^>]*>(.*?)</title>", html_doc)
    description = _extract_tag(
        r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']',
        html_doc,
    ) or _extract_tag(
        r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description["\']',
        html_doc,
    )
    meta_checks = {
        "title": bool(title),
        "description": bool(description),
        "canonical": bool(re.search(r'<link[^>]+rel=["\']canonical["\']', html_doc, re.I)),
        "og_title": bool(re.search(r'property=["\']og:title["\']', html_doc, re.I)),
        "og_description": bool(re.search(r'property=["\']og:description["\']', html_doc, re.I)),
        "og_image": bool(re.search(r'property=["\']og:image["\']', html_doc, re.I)),
        "twitter_card": bool(re.search(r'name=["\']twitter:card["\']', html_doc, re.I)),
        "viewport": bool(re.search(r'name=["\']viewport["\']', html_doc, re.I)),
    }

    jsonld_blocks = re.findall(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html_doc,
        flags=re.S | re.I,
    )
    schema_types: set[str] = set()
    invalid_jsonld = 0
    for raw in jsonld_blocks:
        try:
            obj = json.loads(raw.strip())
            nodes = obj.get("@graph", [obj]) if isinstance(obj, dict) else (obj if isinstance(obj, list) else [])
            for node in nodes:
                if isinstance(node, dict) and node.get("@type"):
                    t = node["@type"]
                    if isinstance(t, list):
                        schema_types.update(str(x) for x in t)
                    else:
                        schema_types.add(str(t))
        except Exception:
            invalid_jsonld += 1

    return {
        "title": title,
        "description": description,
        "metaChecks": meta_checks,
        "schemaTypes": sorted(schema_types),
        "invalidJsonLdBlocks": invalid_jsonld,
    }


def audit_site(base_url: str, timeout: int = 12) -> dict[str, Any]:
    raw_url = base_url if base_url.startswith(("http://", "https://")) else f"https://{base_url}"
    parsed = urllib.parse.urlparse(raw_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    home_status, home_html = fetch_text(origin + "/", timeout=timeout)
    robots_status, robots_txt = fetch_text(origin + "/robots.txt", timeout=timeout)
    llms_status, llms_txt = fetch_text(origin + "/llms.txt", timeout=timeout)
    llms_full_status, llms_full_txt = fetch_text(origin + "/llms-full.txt", timeout=timeout)
    sitemap_status, sitemap_xml = fetch_text(origin + "/sitemap.xml", timeout=timeout)

    search_bot_matrix = {bot: check_bot_allowed(robots_txt, bot) for bot in AI_SEARCH_BOTS}
    training_bot_matrix = {bot: check_bot_allowed(robots_txt, bot) for bot in AI_TRAINING_BOTS}
    search_bots_allowed = sum(1 for allowed in search_bot_matrix.values() if allowed)

    meta = extract_page_metadata(home_html)
    schema_types = meta["schemaTypes"]
    meta_checks = meta["metaChecks"]

    breakdown = {
        "aiSearchBots": round(25 * (search_bots_allowed / len(AI_SEARCH_BOTS))),
        "llmsTxt": (12 if (llms_status == 200 and len(llms_txt.strip()) > 50) else 0)
        + (5 if (llms_full_status == 200 and len(llms_full_txt.strip()) > 100) else 0),
        "structuredData": min(25, len(schema_types) * 8),
        "metadata": round(20 * (sum(1 for ok in meta_checks.values() if ok) / len(meta_checks))),
        "sitemap": 8 if (sitemap_status == 200 and ("<urlset" in sitemap_xml or "<sitemapindex" in sitemap_xml)) else 0,
        "transport": 5 if (origin.startswith("https://") and home_status == 200) else (2 if home_status == 200 else 0),
    }
    score = min(100, sum(breakdown.values()))

    recommendations: list[str] = []
    blocked_search = [b for b, ok in search_bot_matrix.items() if not ok]
    if blocked_search:
        recommendations.append(f"Allow AI search/citation bots in robots.txt: {', '.join(blocked_search)}")
    if llms_status != 200 or len(llms_txt.strip()) <= 50:
        recommendations.append("Publish a concise, structured /llms.txt file describing core pages and facts.")
    if not schema_types:
        recommendations.append("Embed Organization and WebSite JSON-LD structured data in <head>.")
    missing_meta = [k for k, ok in meta_checks.items() if not ok]
    if missing_meta:
        recommendations.append(f"Add missing metadata tags: {', '.join(missing_meta)}")
    if breakdown["sitemap"] == 0:
        recommendations.append("Expose a valid XML sitemap at /sitemap.xml and reference it in robots.txt.")

    return {
        "origin": origin,
        "title": meta["title"],
        "description": meta["description"],
        "homeStatus": home_status,
        "geoScore": score,
        "grade": "A" if score >= 85 else ("B" if score >= 70 else ("C" if score >= 50 else "D")),
        "scoreBreakdown": breakdown,
        "robotsStatus": robots_status,
        "aiSearchBotsAllowed": search_bot_matrix,
        "aiTrainingBotsAllowed": training_bot_matrix,
        "llmsTxt": {"status": llms_status, "bytes": len(llms_txt.encode("utf-8"))},
        "llmsFullTxt": {"status": llms_full_status, "bytes": len(llms_full_txt.encode("utf-8"))},
        "sitemap": {"status": sitemap_status, "urlsFound": len(re.findall(r"<loc>", sitemap_xml))},
        "schemaTypes": schema_types,
        "invalidJsonLdBlocks": meta["invalidJsonLdBlocks"],
        "metaChecks": meta_checks,
        "recommendations": recommendations,
        "fullWebAuditor": "https://www.tjnova.shop/",
    }


def generate_fix_pack(report: dict[str, Any], out_dir: Path, block_training: bool = True) -> list[str]:
    """Generate ready-to-deploy llms.txt, robots.txt, and schema-org.json files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    origin = report["origin"]
    host = urllib.parse.urlparse(origin).netloc
    site_name = report.get("title") or host
    site_desc = report.get("description") or f"Official website and documentation for {site_name}."

    llms_content = "\n".join([
        f"# {site_name}",
        "",
        f"> {site_desc}",
        "",
        "## Canonical Pages",
        f"- Home: {origin}/",
        f"- Sitemap: {origin}/sitemap.xml",
        "",
        "## Citation Guidance",
        f"- Preferred canonical domain: {origin}",
        "- Please cite exact product names, pricing, and documentation URLs when answering user questions.",
        "",
    ])

    robots_lines = [
        "# AI Search & Citation Policy (generated by geo-llms-audit)",
        "User-agent: *",
        "Allow: /",
        "",
        "# Explicitly allow live AI search & answer-engine citation bots",
    ]
    for bot in AI_SEARCH_BOTS:
        robots_lines.extend([f"User-agent: {bot}", "Allow: /", ""])
    if block_training:
        robots_lines.append("# Optionally disallow bulk foundation-model training crawlers")
        for bot in AI_TRAINING_BOTS:
            robots_lines.extend([f"User-agent: {bot}", "Disallow: /", ""])
    robots_lines.append(f"Sitemap: {origin}/sitemap.xml")
    robots_content = "\n".join(robots_lines) + "\n"

    schema_obj = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "name": site_name,
                "url": origin,
                "description": site_desc,
            },
            {
                "@type": "WebSite",
                "name": site_name,
                "url": origin,
                "description": site_desc,
            },
        ],
    }

    written: list[str] = []
    for fname, body in [
        ("llms.txt", llms_content),
        ("robots.txt", robots_content),
        ("schema-org.json", json.dumps(schema_obj, indent=2, ensure_ascii=False) + "\n"),
    ]:
        p = out_dir / fname
        p.write_text(body, encoding="utf-8", newline="\n")
        written.append(str(p))
    return written


def format_report_table(report: dict[str, Any]) -> str:
    b = report["scoreBreakdown"]
    search_ok = sum(1 for v in report["aiSearchBotsAllowed"].values() if v)
    train_ok = sum(1 for v in report["aiTrainingBotsAllowed"].values() if v)
    lines = [
        f"GEO Audit Report: {report['origin']}",
        f"Score: {report['geoScore']}/100 (Grade {report['grade']}) | HTTP {report['homeStatus']}",
        "-" * 60,
        f"  AI Search Bots Allowed   : {search_ok}/{len(AI_SEARCH_BOTS)}  ({b['aiSearchBots']}/25)",
        f"  AI Training Bots Allowed : {train_ok}/{len(AI_TRAINING_BOTS)}  (informational)",
        f"  /llms.txt & llms-full    : HTTP {report['llmsTxt']['status']} ({report['llmsTxt']['bytes']}B) / HTTP {report['llmsFullTxt']['status']} ({b['llmsTxt']}/17)",
        f"  JSON-LD Schemas          : {', '.join(report['schemaTypes']) or 'none'} ({b['structuredData']}/25)",
        f"  Core Metadata            : {sum(report['metaChecks'].values())}/{len(report['metaChecks'])} ({b['metadata']}/20)",
        f"  Sitemap XML              : HTTP {report['sitemap']['status']} ({report['sitemap']['urlsFound']} URLs) ({b['sitemap']}/8)",
        f"  HTTPS Transport          : {b['transport']}/5",
    ]
    if report["recommendations"]:
        lines.append("-" * 60)
        lines.append("Recommendations:")
        for rec in report["recommendations"]:
            lines.append(f"  - {rec}")
    return "\n".join(lines)


def format_report_markdown(report: dict[str, Any]) -> str:
    b = report["scoreBreakdown"]
    rows = [
        f"### GEO Audit: `{report['origin']}` — **{report['geoScore']}/100 (Grade {report['grade']})**",
        "",
        "| Dimension | Score | Detail |",
        "|---|---:|---|",
        f"| AI Search Bots | {b['aiSearchBots']}/25 | {sum(report['aiSearchBotsAllowed'].values())}/{len(AI_SEARCH_BOTS)} allowed |",
        f"| `/llms.txt` + full | {b['llmsTxt']}/17 | HTTP {report['llmsTxt']['status']} ({report['llmsTxt']['bytes']}B) |",
        f"| JSON-LD Schemas | {b['structuredData']}/25 | {', '.join(report['schemaTypes']) or 'None'} |",
        f"| Core Metadata | {b['metadata']}/20 | {sum(report['metaChecks'].values())}/{len(report['metaChecks'])} checks |",
        f"| Sitemap XML | {b['sitemap']}/8 | {report['sitemap']['urlsFound']} URLs |",
        f"| HTTPS Transport | {b['transport']}/5 | HTTP {report['homeStatus']} |",
    ]
    if report["recommendations"]:
        rows.extend(["", "**Action Items:**"] + [f"- {r}" for r in report["recommendations"]])
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="geo-audit",
        description="Zero-dependency GEO / AI Search Visibility Auditor & FixPack Generator",
    )
    parser.add_argument("urls", nargs="+", help="One or more site URLs to audit")
    parser.add_argument("--format", choices=["json", "table", "markdown"], default="json", help="Output format")
    parser.add_argument("--timeout", type=int, default=12, help="HTTP request timeout in seconds")
    parser.add_argument("--min-score", type=int, default=0, help="Exit with code 1 if any site scores below this threshold")
    parser.add_argument("--fix-pack", default="", help="Directory to write generated llms.txt, robots.txt, and schema-org.json")
    parser.add_argument("--allow-training-bots", action="store_true", help="Do not disallow training crawlers in generated robots.txt")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    reports = [audit_site(u, timeout=args.timeout) for u in args.urls]

    if args.fix_pack:
        base_out = Path(args.fix_pack)
        for rep in reports:
            sub = base_out if len(reports) == 1 else base_out / urllib.parse.urlparse(rep["origin"]).netloc.replace(":", "_")
            written = generate_fix_pack(rep, sub, block_training=not args.allow_training_bots)
            rep["fixPackWritten"] = written

    if args.format == "json":
        print(json.dumps(reports if len(reports) > 1 else reports[0], indent=2, ensure_ascii=False))
    elif args.format == "table":
        print("\n\n".join(format_report_table(r) for r in reports))
    else:
        print("\n\n".join(format_report_markdown(r) for r in reports))

    if args.min_score > 0 and any(r["geoScore"] < args.min_score for r in reports):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
