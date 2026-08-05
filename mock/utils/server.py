"""
Reusable HTTP server helpers for mock APIs.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


def create_handler(router):
    class JsonMockHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlparse(self.path)
            status_code, data = router.handle("GET", parsed.path)
            self._send_json(status_code, data)

        def log_message(self, format, *args):
            # Keep terminal output focused on demo messages.
            return

        def _send_json(self, status_code: int, data: dict):
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return JsonMockHandler


def run_server(router, host="127.0.0.1", port=8000):
    server = HTTPServer((host, port), create_handler(router))
    print(f"Mock backend started: http://{host}:{port}")
    print(f"Try: http://{host}:{port}/orders/1001")
    server.serve_forever()
