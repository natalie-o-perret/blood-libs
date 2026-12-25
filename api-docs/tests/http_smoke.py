#!/usr/bin/env python3
"""Build and exercise only loopback HTTP. Never download or execute vendored UI bundles."""

import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.current = [dict(attrs), ""]

    def handle_data(self, text):
        if self.current is not None:
            self.current[1] += text

    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.items.append(self.current)
            self.current = None


def workspace_root(package):
    return next(parent for parent in package.parents if (parent / "workspace.blood").is_file())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, help="Use an already-built api_docs_example.main")
    parser.add_argument("--require-node", action="store_true", help="Fail rather than skip JS syntax/bootstrap checks")
    args = parser.parse_args()
    package = Path(__file__).resolve().parents[1]
    assets = package / "assets"
    root = workspace_root(package)
    node = shutil.which("node")
    if args.require_node:
        assert node, "Node is required for JavaScript checks"
    for line in (assets / "SHA256SUMS").read_text().splitlines():
        expected, relative = line.split("  ", 1)
        assert hashlib.sha256((assets / relative).read_bytes()).hexdigest() == expected, relative
    with tempfile.TemporaryDirectory(prefix="api-docs-smoke-") as directory:
        binary = args.binary.resolve() if args.binary else Path(directory) / "example"
        if not args.binary:
            subprocess.run(["blood", "build", "api_docs_example.main", "-o", str(binary)], cwd=root, check=True)
        environment = dict(os.environ, API_DOCS_PORT="0", API_DOCS_ASSETS=str(assets))
        with tempfile.TemporaryFile() as errors:
            server = subprocess.Popen([str(binary)], cwd=root, env=environment, stdout=subprocess.PIPE, stderr=errors)
            try:
                with selectors.DefaultSelector() as ready:
                    ready.register(server.stdout, selectors.EVENT_READ)
                    assert ready.select(15), "server did not report readiness"
                    line = server.stdout.readline().decode()
                match = re.fullmatch(r"Listening on 127\.0\.0\.1:(\d+)\n", line)
                if not match:
                    errors.seek(0)
                    raise AssertionError(f"server startup failed: {errors.read().decode()}")
                port = int(match.group(1))

                def request(method, path, body=None):
                    client = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                    try:
                        client.request(method, path, body, {"Content-Type": "application/json"})
                        response = client.getresponse()
                        return response.status, dict(response.getheaders()), response.read()
                    finally:
                        client.close()

                status, _, raw = request("GET", "/openapi.json")
                spec = json.loads(raw)
                assert status == 200 and spec["openapi"] == "3.1.0"
                assert spec["paths"]["/tasks"]["post"]["responses"]["201"]["content"]["application/json"]["schema"]["$ref"] == "#/components/schemas/Task"
                checked = 0
                for path in ["/reference", "/swagger"]:
                    status, headers, raw = request("GET", path)
                    assert status == 200 and headers["Content-Type"] == "text/html; charset=utf-8"
                    assert headers["X-Content-Type-Options"] == "nosniff"
                    assert b"https://cdn.jsdelivr.net" not in raw
                    page = Scripts()
                    page.feed(raw.decode())
                    data = {attrs["id"]: source for attrs, source in page.items if attrs.get("type") == "application/json"}
                    assert json.loads(data["api-docs-config"])["url"] == "/openapi.json"
                    for attrs, source in page.items:
                        if attrs.get("type") == "application/json" or "src" in attrs:
                            continue
                        if node:
                            subprocess.run([node, "--check"], input=source, text=True, capture_output=True, check=True)
                            harness = "const assert = require('node:assert/strict'); const data = " + json.dumps(data) + ";\n"
                            harness += "let captured; global.window = {Scalar:{createApiReference:(_,cfg)=>captured=cfg}}; global.document = {getElementById:(id)=>({textContent:data[id]})};\n"
                            harness += "global.SwaggerUIBundle = (cfg)=>{captured=cfg;return cfg}; SwaggerUIBundle.presets={apis:{}}; SwaggerUIBundle.plugins={DownloadUrl:{}}; global.SwaggerUIStandalonePreset={};\n"
                            harness += source + "\nif(window.onload) window.onload(); assert.equal(captured.url, '/openapi.json');\n"
                            if path == "/swagger":
                                harness += "assert.equal(captured.requestInterceptor({headers:{}}).headers['X-Example'],'local');\n"
                            subprocess.run([node], input=harness, text=True, capture_output=True, check=True)
                            checked += 1
                    status, headers, raw = request("HEAD", path)
                    assert status == 200 and not raw and int(headers["Content-Length"]) > 0
                resources = {
                    "/scalar.js": "scalar/scalar.min.js",
                    "/swagger-ui-bundle.js": "swagger/swagger-ui-bundle.min.js",
                    "/swagger-ui-standalone-preset.js": "swagger/swagger-ui-standalone-preset.min.js",
                    "/swagger-ui.css": "swagger/swagger-ui.min.css",
                }
                for url, relative in resources.items():
                    status, headers, raw = request("GET", url)
                    assert status == 200 and raw == (assets / relative).read_bytes(), relative
                    assert headers["Cache-Control"] == "public, max-age=31536000, immutable"
                    assert headers["X-Content-Type-Options"] == "nosniff"
                    assert request("HEAD", url)[2] == b""
                status, _, raw = request("POST", "/tasks", '{"title":"Live task"}')
                assert status == 201 and json.loads(raw) == {"id": 42, "title": "Live task"}
                assert request("POST", "/tasks", '{"title":""}')[0] == 400
                assert request("GET", "/tasks/invalid")[0] == 400
                assert request("GET", "/tasks/42")[0] == 200
                assert request("GET", "/missing")[0] == 404
                status, headers, _ = request("POST", "/reference")
                assert status == 405 and headers["Allow"] == "GET, HEAD"
                print(f"PASS: loopback HTTP, OpenAPI, 2 offline docs pages, 4 byte-identical assets, HEAD, typed JSON, 400/404/405, {checked} JS syntax/bootstrap checks")
                if not node:
                    print("SKIP: Node not installed, JS syntax/bootstrap checks not run")
            finally:
                server.terminate()
                try:
                    server.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.communicate()


if __name__ == "__main__":
    main()
