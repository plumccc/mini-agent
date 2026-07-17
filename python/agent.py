"""
Agent 核心：ReAct 循环。

一句话原理：
    把"用户消息 + 可用工具"发给大模型 → 模型要么直接回答，要么要求调用工具
    → 我们执行工具、把结果塞回对话 → 再问模型 → 如此循环，直到模型给出最终答案。

这就是所有 Agent 的本质。框架（LangGraph 等）只是把这个循环包装得更花哨。
"""

import json
import os

from dotenv import load_dotenv
from dotenv import dotenv_values
from openai import OpenAI
from tools import TOOL_REGISTRY, TOOL_SCHEMAS

load_dotenv()

# 一次性读取 .env 的全部配置，返回一个只含 .env 内容的字典
ENV = dict(dotenv_values(".env"))

SYSTEM_PROMPT = """
你是一个乐于助人的智能助手。
你可以使用提供的工具来完成任务：
- 需要算数时用 calculator
- 需要当前时间时用 get_current_time
- 需要最新/实时信息时用 web_search
- 需要读文件用 read_file、写文件用 write_file、看目录用 list_directory
- 需要跑代码做复杂计算/数据处理时用 execute_python
请根据需要自主决定是否调用工具。回答用中文，简洁清晰。
"""


class Agent:
    def __init__(self, env: dict = ENV, max_steps: int = 8, verbose: bool = True):
        provider = env["PROVIDER"]

        self.client = OpenAI(
            api_key=env[provider + "_API_KEY"],
            base_url=env[provider + "_BASE_URL"]
        )
        self.model = env[provider + "_MODEL"]
        print(f"✅ 当前使用模型：{provider} / {self.model}")
        self.max_steps = max_steps          # 防止无限循环的护栏
        self.verbose = verbose              # 是否打印思考过程
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def _log(self, text: str):
        if self.verbose:
            print(text)

    def chat(self, user_input: str) -> str:
        """处理一轮用户输入，内部可能经过多步工具调用。"""
        self.messages.append({"role": "user", "content": user_input})

        for step in range(self.max_steps):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",     # 让模型自己决定要不要调工具
            )
            msg = response.choices[0].message
            self.messages.append(msg.model_dump(exclude_none=True))

            # 情况 A：模型不再需要工具 —— 得到最终答案
            if not msg.tool_calls:
                return msg.content or ""

            # 情况 B：模型要求调用一个或多个工具 —— 逐个执行
            for call in msg.tool_calls:
                name = call.function.name
                args = json.loads(call.function.arguments or "{}")
                self._log(f"  🔧 调用工具 {name}({args})")

                func = TOOL_REGISTRY.get(name)
                result = func(**args) if func else f"未知工具：{name}"

                self._log(f"  📥 工具返回：{str(result)[:200]}")

                # 把工具结果塞回对话，模型下一轮就能看到
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": str(result),
                })

        return "（已达到最大步数，任务可能过于复杂，请拆分后再试。）"
