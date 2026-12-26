import http.server
import json
import socketserver
import tempfile
import threading
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import geo_audit_cli  # noqa: E402
import mcp_server  # noqa: E402


GOOD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <title>Acme Labs — Developer Tools</title>
  <meta name="description" content="Fast open-source developer tools for modern engineering teams." />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="canonical" href="https://acme.example/" />
  <meta property="og:title" content="Acme Labs" />
  <meta property="og:description" content="Fast open-source tools." />
  <meta property="og:image" content="https://acme.example/og.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <script type="application/ld+json">
    {"@context":"https://schema.org","@graph":[{"@type":"Organization","name":"Acme Labs"},{"@type":"WebSite","name":"Acme Labs"},{"@type":"SoftwareApplication","name":"Acme CLI"}]}
  </script>
</head>
<body><h1>Acme Labs</h1></body>
</html>
"""

ROBOTS_TXT = """User-agent: *
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: GPTBot
Disallow: /

User-agent: CCBot
Disallow: /
"""

LLMS_TXT = """# Acme Labs
> Fast open-source developer tools for modern engineering teams.
- Docs: https://acme.example/docs
"""

SITEMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://acme.example/</loc></url>
  <url><loc>https://acme.example/docs</loc></url>
</urlset>
"""


class MockSiteHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        routes = {
            "/": (200, "text/html", GOOD_HTML),
            "/robots.txt": (200, "text/plain", ROBOTS_TXT),
            "/llms.txt": (200, "text/plain", LLMS_TXT),
            "/llms-full.txt": (200, "text/plain", LLMS_TXT * 4),
            "/sitemap.xml": (200, "application/xml", SITEMAP_XML),
        }
        code, ctype, body = routes.get(self.path, (404, "text/plain", "Not Found"))
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        return


class TestGeoAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), MockSiteHandler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_robots_separates_search_and_training_bots(self):
        self.assertTrue(geo_audit_cli.check_bot_allowed(ROBOTS_TXT, "OAI-SearchBot"))
        self.assertTrue(geo_audit_cli.check_bot_allowed(ROBOTS_TXT, "PerplexityBot"))
        self.assertFalse(geo_audit_cli.check_bot_allowed(ROBOTS_TXT, "GPTBot"))
        self.assertFalse(geo_audit_cli.check_bot_allowed(ROBOTS_TXT, "CCBot"))

    def test_full_local_audit_and_fix_pack(self):
        url = f"http://127.0.0.1:{self.port}"
        rep = geo_audit_cli.audit_site(url, timeout=5)
        self.assertGreaterEqual(rep["geoScore"], 90)
        self.assertEqual(rep["grade"], "A")
        self.assertEqual(rep["sitemap"]["urlsFound"], 2)
        self.assertIn("Organization", rep["schemaTypes"])
        self.assertTrue(rep["aiSearchBotsAllowed"]["OAI-SearchBot"])
        self.assertFalse(rep["aiTrainingBotsAllowed"]["GPTBot"])

        with tempfile.TemporaryDirectory() as tmp:
            written = geo_audit_cli.generate_fix_pack(rep, Path(tmp))
            self.assertEqual(len(written), 3)
            self.assertTrue((Path(tmp) / "llms.txt").is_file())
            self.assertTrue((Path(tmp) / "robots.txt").is_file())
            schema = json.loads((Path(tmp) / "schema-org.json").read_text(encoding="utf-8"))
            self.assertEqual(schema["@context"], "https://schema.org")

    def test_min_score_gate_exit_codes(self):
        url = f"http://127.0.0.1:{self.port}"
        self.assertEqual(geo_audit_cli.main([url, "--min-score", "80", "--format", "table"]), 0)
        self.assertEqual(geo_audit_cli.main([url, "--min-score", "100", "--format", "markdown"]), 1)

    def test_mcp_server_protocol(self):
        init_resp = mcp_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "geo-llms-audit")

        tools_resp = mcp_server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
        self.assertIn("audit_geo_visibility", tool_names)
        self.assertIn("generate_geo_fixpack", tool_names)

        call_resp = mcp_server.handle_request({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "audit_geo_visibility", "arguments": {"url": f"http://127.0.0.1:{self.port}"}},
        })
        payload = json.loads(call_resp["result"]["content"][0]["text"])
        self.assertGreaterEqual(payload["geoScore"], 90)


if __name__ == "__main__":
    unittest.main()
