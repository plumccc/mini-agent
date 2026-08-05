# mock 后台说明

这个目录用于存放 mini-agent 的本地模拟后台，方便演示 Agent 如何通过工具和业务后台交互。

当前提供的是订单查询 demo：

```text
mock/
├── main.py      # 启动入口：组装路由并启动服务
├── api/
│   └── orders.py    # 订单类接口：订单数据和订单路由
├── utils/
│   ├── server.py    # 通用 HTTP 服务工具：JSON 响应、服务启动
│   └── router.py    # 通用路由类：注册接口、匹配路径参数
```

## 作用

`main.py` 只负责组装和启动。HTTP 服务公共逻辑放在 `utils/server.py`，路由公共逻辑放在 `utils/router.py`，具体业务接口放在 `api/` 目录里，例如订单接口在 `api/orders.py`。

它不依赖 FastAPI、Flask 等框架，只使用 Python 标准库里的 `http.server`，适合用来学习 Agent 调用后台的完整流程。

## 启动方式

在项目根目录运行：

```bash
python mock/main.py
```

如果当前已经在 `python` 目录下，则运行：

```bash
python ../mock/main.py
```

启动成功后会监听：

```text
http://127.0.0.1:8000
```

## 接口

查询订单：

```text
GET /orders/{order_id}
```

可用测试订单：

```text
1001
1002
1003
```

示例：

```text
GET http://127.0.0.1:8000/orders/1001
```

## 和 Agent 的关系

Agent 本身不会直接请求这个后台。调用链路是：

```text
用户询问订单状态
  ↓
大模型判断需要调用 get_order_status
  ↓
python/tools.py 执行 get_order_status
  ↓
get_order_status 请求 mock/main.py
  ↓
mock 后台返回订单 JSON
  ↓
大模型根据工具结果组织回复
```

也就是说，`mock` 是被工具函数调用的模拟业务系统。

## 后续扩展

可以继续在这个目录里增加更多模拟接口，例如：

- 用户信息查询
- 商品库存查询
- 支付状态查询
- 工单状态查询

`utils/router.py` 里提供了 `MockApiRouter`。新增接口时，建议每类接口单独起一个文件。

例如新增用户接口，可以创建 `api/users.py`：

```python
USERS = {
    "u1001": {"user_id": "u1001", "name": "张三"}
}


def register(router):
    @router.get("/users/{user_id}")
    def get_user(user_id: str):
        user = USERS.get(user_id)
        return (200, user) if user else (404, {"error": f"用户不存在：{user_id}"})
```

然后在 `main.py` 的 `build_router()` 中注册：

```python
from users import register as register_user_routes


API_ROUTE_REGISTRARS = [register_order_routes, register_user_routes]
```

路由支持 `{参数名}` 形式的路径参数：

```text
/orders/{order_id}
/users/{user_id}
/products/{product_id}
```

对应地，在 `python/tools.py` 中新增工具函数，让大模型在合适场景调用这些后台能力。
