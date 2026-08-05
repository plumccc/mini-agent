# mini-agent

一个手写的最小 Agent 示例，不依赖 LangChain、LangGraph 等 Agent 框架，用来理解大模型如何判断工具、调用工具、读取工具结果并组织最终回答。

核心流程是：

```text
用户输入 -> 大模型判断是否需要工具 -> Python 执行工具 -> 工具结果返回给大模型 -> 大模型生成最终回答
```

## 功能

- 支持 OpenAI 兼容接口的大模型调用。
- 支持 ReAct 风格的工具调用循环。
- 内置计算器、当前时间、联网搜索、文件读写、目录查看、Python 代码执行等工具。
- 支持通过工具请求本地 mock 后台，演示 Agent 与业务后台交互。
- 支持在 `python/prompts.py` 中集中维护系统提示词、工具规则和防幻觉规则。

## 项目结构

```text
mini-agent/
├── README.md
├── mock/
│   ├── main.py            # mock 后台启动入口
│   ├── api/
│   │   └── orders.py      # 订单查询接口
│   ├── utils/
│   │   ├── server.py      # 通用 HTTP 服务工具
│   │   └── router.py      # 通用路由工具
└── python/
    ├── main.py            # 命令行入口
    ├── agent.py           # Agent 核心循环
    ├── tools.py           # 工具注册和工具实现
    ├── prompts.py         # 系统提示词和行为规则
    ├── requirements.txt   # Python 依赖
    └── .env               # 模型配置，本地使用，不要提交真实密钥
```

## 运行Agent

安装依赖：

```bash
cd python
pip install -r requirements.txt
```

启动 Agent：

```bash
python main.py
```

可以尝试输入：

```text
现在几点？
帮我算一下 25 * 8 + 17
搜索一下最近的 AI 新闻
帮我查一下订单 1001 的状态
你好，介绍下你自己
```

运行时会打印工具调用过程，方便观察模型什么时候决定调用工具，以及工具返回了什么。

## 运行 mock 后台

订单查询工具 `get_order_status` 需要本地 mock 后台配合。

在项目根目录下，另开一个终端运行：

```bash
python mock/main.py
```

后台默认监听：

```text
http://127.0.0.1:8000
```

示例接口：

```text
GET /orders/1001
GET /orders/1002
GET /orders/1003
```

然后再运行 Agent：

```bash
cd python
python main.py
```

输入：

```text
帮我查一下订单 1001 的状态
```

调用链路如下：

```text
用户询问订单状态
  ↓
模型判断需要调用 get_order_status
  ↓
Agent 执行 Python 工具函数
  ↓
工具请求 mock 后台 /orders/1001
  ↓
后台返回订单 JSON
  ↓
模型根据工具结果组织中文回复
```

如果后台没有启动，工具会返回：

```text
订单查询失败：无法连接订单后台。请先运行：python ../mock/main.py
```

## 核心原理

`python/agent.py` 是核心。它做的事情很少，但正好覆盖 Agent 的本质：

```text
把用户消息和工具列表发给模型
  ↓
模型返回普通回答，直接结束
  ↓
或者模型返回 tool_calls
  ↓
Python 根据 tool_calls 执行真实工具
  ↓
把工具结果作为 role=tool 的消息放回上下文
  ↓
再次请求模型，直到得到最终回答
```

关键点：

1. 大模型不直接执行工具，只会提出“我要调用哪个工具、参数是什么”。
2. Python 代码才是真正执行工具的一方。
3. 工具描述来自 `python/tools.py` 中的 JSON Schema，用来帮助模型理解工具用途。
4. 工具结果会重新进入对话上下文，模型才能基于结果继续回答。
5. `max_steps` 用来防止模型和工具陷入无限循环。

## 进阶方向

- 记忆：把对话历史保存到数据库。
- RAG：接入向量库，实现知识库问答。
- 规划：让 Agent 先拆解任务，再逐步调用工具。
- 反思：让 Agent 检查自己的回答和工具结果。
- 服务化：用 FastAPI 把 Agent 封装成 HTTP API。
- 可观测性：记录每次模型请求、工具调用、耗时和错误。
