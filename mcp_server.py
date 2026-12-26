#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Zero-dependency stdio JSON-RPC 2.0 MCP Server for GEO / AI Search Visibility Auditing.
Connect from Claude Desktop, Cursor, or Windsurf using:
  {"command": "python", "args": ["mcp_server.py"]}
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import geo_audit_cli

SERVER_INFO = {"name": "geo-llms-audit", "version": geo_audit_cli.__version__}

TOOLS = [
    {
        "name": "audit_geo_visibility",
        "description": "Audit a website URL for Generative Engine Optimization (GEO): AI search vs training bot robots.txt rules, /llms.txt, JSON-LD schemas, metadata, and sitemap.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target site URL (e.g. https://example.com)"},
                "timeout": {"type": "integer", "default": 12, "description": "HTTP timeout seconds"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "generate_geo_fixpack",
        "description": "Audit a site and write customized llms.txt, robots.txt, and schema-org.json files to a local output directory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target site URL"},
                "out_dir": {"type": "string", "description": "Output directory path for fix-pack files"},
                "block_training_bots": {"type": "boolean", "default": True},
            },
            "required": ["url", "out_dir"],
        },
    },
]


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": SERVER_INFO,
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "audit_geo_visibility":
                rep = geo_audit_cli.audit_site(str(args["url"]), timeout=int(args.get("timeout", 12)))
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(rep, indent=2, ensure_ascii=False)}]},
                }
            if name == "generate_geo_fixpack":
                rep = geo_audit_cli.audit_site(str(args["url"]))
                files = geo_audit_cli.generate_fix_pack(
                    rep,
                    Path(str(args["out_dir"])),
                    block_training=bool(args.get("block_training_bots", True)),
                )
                payload = {"geoScore": rep["geoScore"], "filesWritten": files}
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(payload, indent=2, ensure_ascii=False)}]},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
