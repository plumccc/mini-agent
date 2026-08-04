# mini-agent/python 原理说明

这个目录是 mini-agent 的 Python 实现层，重点用最少代码说明 Agent 的核心机制：大模型负责判断和表达，Python 代码负责执行工具。

## 文件职责

```text
python/
├── main.py            # 命令行入口，读取用户输入并调用 Agent
├── agent.py           # ReAct 循环：请求模型、执行工具、回填工具结果
├── tools.py           # 工具注册表、工具 schema、具体工具函数
├── prompts.py         # 系统提示词、工具使用规则、防编造规则
├── requirements.txt   # Python 依赖
└── .env               # 本地模型配置
```

## 快速开始

在 `python` 目录下安装依赖：

```bash
pip install -r requirements.txt
```

配置 `.env`，根据当前使用的模型服务填写：

```env
PROVIDER=QIANWEN
QIANWEN_API_KEY=你的 API Key
QIANWEN_BASE_URL=你的模型服务地址
QIANWEN_MODEL=你的模型名称
```

启动命令行 Agent：

```bash
python main.py
```

可以尝试：

```text
现在几点？
帮我算一下 25 * 8 + 17
搜索一下最近的 AI 新闻
帮我查一下订单 1001 的状态
```

如果要测试订单查询工具，需要先在另一个终端启动项目根目录下的 mock 后台：

```bash
python ../mock/backend.py
```

## 核心流程

`agent.py` 里的 `Agent.chat()` 是整个流程的中心：

```text
用户输入
  ↓
追加到 messages
  ↓
请求大模型，并把 TOOL_SCHEMAS 一起传过去
  ↓
模型决定是否返回 tool_calls
  ↓
如果没有 tool_calls，直接返回模型回答
  ↓
如果有 tool_calls，Python 执行对应工具
  ↓
工具结果作为 role=tool 消息塞回 messages
  ↓
再次请求模型，直到模型给出最终回答
```

对应代码关系：

- `messages` 保存系统提示词、用户输入、模型回复和工具结果。
- `tools=TOOL_SCHEMAS` 告诉模型有哪些工具可以用。
- `tool_choice="auto"` 让模型自己判断是否调用工具。
- `TOOL_REGISTRY` 根据工具名找到真正的 Python 函数。
- `max_steps` 防止模型和工具来回调用导致死循环。

## 大模型负责什么

大模型不直接执行工具，它只负责：

- 理解用户输入。
- 判断是否需要工具。
- 选择工具名。
- 生成工具参数。
- 读取工具返回结果。
- 组织最终中文回答。

例如用户输入：

```text
帮我算一下 100 * 100 + 100 / 100
```

模型可能返回：

```text
调用 calculator，参数 expression = "100 * 100 + 100 / 100"
```

真正的计算由 Python 工具函数执行。

## Python 代码负责什么

Python 代码负责真实执行：

- 调用大模型 API。
- 维护对话历史。
- 注册工具 schema。
- 根据模型返回的 `tool_calls` 执行工具函数。
- 把工具结果重新传给模型。

所以 Agent 不是“大模型自己会做所有事情”，而是：

```text
大模型判断下一步
Python 执行下一步
大模型根据执行结果继续思考和表达
```

## 工具注册机制

`tools.py` 里有两个核心对象：

```python
TOOL_REGISTRY = {}
TOOL_SCHEMAS = []
```

它们的作用不同：

- `TOOL_SCHEMAS` 给大模型看，说明工具名、用途和参数格式。
- `TOOL_REGISTRY` 给 Python 用，根据工具名找到实际函数。

`@tool(...)` 装饰器会同时完成两件事：

```text
把工具 schema 加入 TOOL_SCHEMAS
把 Python 函数加入 TOOL_REGISTRY
```

因此新增工具时，只需要写一个普通函数，再加上 `@tool` 装饰器。

## 工具描述为什么重要

工具描述是写给大模型看的。

例如：

```python
@tool(
    name="get_current_time",
    description="获取当前的日期和时间。当用户问'现在几点''今天几号'时使用。",
    parameters={"type": "object", "properties": {}},
)
```

这段描述会影响模型判断：

```text
用户问“现在几点”
  ↓
模型看到 get_current_time 的 description
  ↓
模型决定调用 get_current_time
```

如果工具描述写得不清楚，模型就更可能不用工具、用错工具，或者自己编答案。

## 工具结果如何回到模型

工具执行完成后，`agent.py` 会把结果追加成一条 `role=tool` 消息：

```python
self.messages.append({
    "role": "tool",
    "tool_call_id": call.id,
    "content": str(result),
})
```

这一步很关键。模型下一轮请求时能看到工具结果，才能基于真实结果继续回答。

所以完整链路是：

```text
模型要求调用工具
  ↓
Python 执行工具
  ↓
Python 把工具结果放回 messages
  ↓
模型读取工具结果
  ↓
模型生成最终回答
```

## 提示词规则

`prompts.py` 负责定义系统提示词。它会告诉模型：

- 哪些问题应该使用哪些工具。
- 没有合适工具时不要编造结果。
- 输入是乱码或意图不明确时，要给友好提示。
- 工具返回结果后，不要歪曲或扩大工具结果。

这类规则属于“软约束”。模型通常会遵守，但不是绝对强制。如果要 100% 强制某种行为，需要在 Python 代码里加校验逻辑。

## 后台交互在 Python 层的位置

如果要和后台、数据库或第三方 API 交互，应该写在 `tools.py` 的工具函数里。

例如 `get_order_status`：

```text
用户问订单状态
  ↓
模型决定调用 get_order_status
  ↓
Python 工具函数请求后台接口
  ↓
后台返回订单数据
  ↓
模型基于订单数据回答
```

大模型不会直接请求后台，它只决定“需要查询订单状态”。真正的网络请求由 Python 工具函数执行。

## 没有合适工具时会怎样

当问题需要外部能力，但 `tools.py` 没有对应工具时，模型有三种可能：

- 直接说明无法完成。
- 提醒需要补充工具或信息。
- 如果提示词约束不够强，可能产生编造。

当前 `prompts.py` 已经要求模型：

```text
没有合适工具或缺少可靠信息时，不要编造结果。
```

但更可靠的做法是：关键业务能力都做成明确工具，并让工具返回清晰错误。

## 新增工具示例

新增工具时，在 `tools.py` 里写：

```python
@tool(
    name="get_weather",
    description="查询指定城市的天气。当用户询问天气时使用。",
    parameters={
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "城市名"}
        },
        "required": ["city"],
    },
)
def get_weather(city: str) -> str:
    return f"{city} 今天晴，25 度"
```

然后可以在 `prompts.py` 的工具清单里补一句：

```text
- 需要查询天气时用 get_weather
```

这样模型更容易在合适场景调用新工具。

## 这个目录要看懂什么

看懂 `python` 目录，重点是理解这几个问题：

1. 大模型为什么会调用工具？
2. 工具描述是如何提供给大模型的？
3. 工具函数是谁执行的？
4. 工具结果如何重新交给大模型？
5. 为什么没有工具时容易产生编造？

如果这几个问题清楚了，就基本理解了最小 Agent 的工作方式。
