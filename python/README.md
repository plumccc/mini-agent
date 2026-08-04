# mini-agent — 从 0 到 1 手写一个 Agent（Python + DeepSeek/千问）

这是一个**不依赖任何 Agent 框架**、纯手写的最小智能体，用来理解 Agent 的本质：

> **LLM 思考 → 调用工具 → 观察结果 → 再思考 → 直到给出答案**（即 ReAct 循环）

## 项目结构

```
mini-agent/
├── requirements.txt   # 依赖
├── .env               # 配置模板
├── prompts.py         # 系统提示词和行为规则：工具使用 / 防止编造 / 友好提示
├── tools.py           # 工具集：计算器 / 当前时间 / 联网搜索
├── agent.py           # ⭐ 核心：ReAct 循环（Agent 的大脑）
└── main.py            # 命令行入口
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

填入你的 DeepSeek Key（在 https://platform.deepseek.com/api_keys 获取）：

```
DEEPSEEK_API_KEY=sk-你的key
```

### 3. 运行

```bash
python main.py
```

然后就可以对话了，试试：

- `现在几点？` → 触发 `get_current_time` 工具
- `帮我算 25*8+17` → 触发 `calculator` 工具
- `搜索一下最近的 AI 新闻` → 触发 `web_search` 工具
- `你好，介绍下你自己` → 不需要工具，直接回答

运行时会打印出 Agent 每一步调用了什么工具、拿到什么结果，方便你观察它的"思考过程"。

## 核心原理（看懂 agent.py 就够了）

```
用户提问
   ↓
┌────────────────────────────┐
│ 把「对话历史 + 工具列表」发给模型 │◄──────┐
└────────────────────────────┘       │
   ↓                                 │
模型返回 tool_calls？                   │
   ├── 有 → 执行工具，把结果塞回对话 ──────┘
   └── 无 → 这就是最终答案，返回给用户
```

关键点：

1. **工具告诉模型**：通过 `tools` 参数把工具的 JSON Schema 传给模型，模型据此决定调用哪个。
2. **模型不执行工具**：模型只会"说"要调用哪个工具、传什么参数；真正执行的是我们的代码。
3. **结果塞回对话**：工具结果作为 `role: "tool"` 消息追加到历史，模型下一轮就能看到。
4. **护栏**：`max_steps` 防止无限循环。

## 如何扩展

### 加一个新工具

在 `tools.py` 里照葫芦画瓢加个函数即可，Agent 会自动发现：

```python
@tool(
    name="get_weather",
    description="查询指定城市的天气",
    parameters={
        "type": "object",
        "properties": {"city": {"type": "string", "description": "城市名"}},
        "required": ["city"],
    },
)
def get_weather(city: str) -> str:
    # 这里调用真实天气 API
    return f"{city} 今天晴，25 度"
```

## 下一步进阶方向

- **记忆**：把对话历史存到数据库；接入向量库做 RAG（知识库问答）
- **规划**：让 Agent 先拆解任务再逐步执行（Plan-and-Execute）
- **反思**：让 Agent 检查自己的结果并改进（Reflection）
- **多智能体**：多个 Agent 分工协作（可看 CrewAI / LangGraph）
- **上生产**：用 FastAPI 包成接口 + 加日志追踪（Langfuse）

```

```
