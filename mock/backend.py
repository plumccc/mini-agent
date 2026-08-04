"""
Local mock backend for the mini-agent order query demo.

Run from the python directory with:
    python ../mock/backend.py
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlparse


ORDERS = {
    "1001": {
        "order_id": "1001",
        "status": "shipped",
        "status_text": "已发货",
        "items": ["机械键盘", "鼠标垫"],
        "tracking_no": "SF1234567890",
        "estimated_delivery": "2026-08-06",
    },
    "1002": {
        "order_id": "1002",
        "status": "processing",
        "status_text": "处理中",
        "items": ["USB-C 数据线"],
        "tracking_no": None,
        "estimated_delivery": None,
    },
    "1003": {
        "order_id": "1003",
        "status": "delivered",
        "status_text": "已签收",
        "items": ["显示器支架"],
        "tracking_no": "YT9876543210",
        "estimated_delivery": "2026-08-03",
    },
}


class MockBackendHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        parts = [unquote(part) for part in parsed.path.strip("/").split("/") if part]

        if len(parts) == 2 and parts[0] == "orders":
            self._handle_order(parts[1])
            return

        self._send_json(404, {"error": "接口不存在，请使用 /orders/{order_id}"})

    def log_message(self, format, *args):
        # Keep terminal output focused on demo messages.
        return

    def _handle_order(self, order_id: str):
        order = ORDERS.get(order_id)
        if not order:
            self._send_json(404, {"error": f"订单不存在：{order_id}"})
            return

        self._send_json(200, order)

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
