"""
Mock order APIs.
"""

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


def register_order_routes(router):
    @router.get("/orders/{order_id}")
    def get_order(order_id: str):
        order = ORDERS.get(order_id)
        if not order:
            return 404, {"error": f"订单不存在：{order_id}"}

        return 200, order
