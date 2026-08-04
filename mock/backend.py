"""
Local mock backend entry point.

Run from the python directory with:
    python ../mock/backend.py
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

from orders import register_order_routes
from router import MockApiRouter


def create_router():
    router = MockApiRouter()
    register_order_routes(router)
    return router


router = create_router()


class MockBackendHandler(BaseHTTPRequestHandler):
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


def main():
    server = HTTPServer(("127.0.0.1", 8000), MockBackendHandler)
    print("Mock backend started: http://127.0.0.1:8000")
    print("Try: http://127.0.0.1:8000/orders/1001")
    server.serve_forever()


if __name__ == "__main__":
    main()
