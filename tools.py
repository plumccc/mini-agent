"""
工具集：Agent 的"手脚"。

设计思路：
- 每个工具就是一个普通 Python 函数。
- 用 @tool 装饰器注册工具，同时声明给大模型看的 JSON Schema。
- Agent 只需要 TOOL_SCHEMAS（告诉模型有哪些工具）和 TOOL_REGISTRY（真正执行）。

想加新工具？照着下面写一个函数 + @tool 即可，Agent 会自动发现。
"""

import ast
import operator
from datetime import datetime

# ---- 工具注册表 ----
TOOL_REGISTRY = {}   # 名称 -> 可调用的函数
TOOL_SCHEMAS = []    # 提供给大模型的工具描述（OpenAI function calling 格式）


def tool(name: str, description: str, parameters: dict):
    """装饰器：把一个函数注册为 Agent 可以调用的工具。"""
    def decorator(func):
        TOOL_REGISTRY[name] = func
        TOOL_SCHEMAS.append({
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters,
            },
        })
        return func
    return decorator


# ---------------- 工具 1：安全计算器 ----------------
# 用 AST 解析而不是 eval，避免执行任意代码带来的安全风险。
_ALLOWED_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.FloorDiv: operator.floordiv,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPS:
        return _ALLOWED_OPS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("表达式包含不支持的运算")


@tool(
    name="calculator",
    description="计算一个数学表达式，支持 + - * / ** % // 和括号。例如 '25 * 8 + 3'。",
    parameters={
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "要计算的数学表达式"}
        },
        "required": ["expression"],
    },
)
def calculator(expression: str) -> str:
    try:
        tree = ast.parse(expression, mode="eval")
        return str(_safe_eval(tree.body))
    except Exception as e:
        return f"计算出错：{e}"


# ---------------- 工具 2：获取当前时间 ----------------
@tool(
    name="get_current_time",
    description="获取当前的日期和时间。当用户问'现在几点''今天几号'时使用。",
    parameters={"type": "object", "properties": {}},
)
def get_current_time() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S %A")


# ---------------- 工具 3：联网搜索 ----------------
@tool(
    name="web_search",
    description="联网搜索实时信息（新闻、天气、事实等）。当问题超出你的知识或需要最新信息时使用。",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "搜索关键词"},
            "max_results": {"type": "integer", "description": "返回结果数量，默认 5"},
        },
        "required": ["query"],
    },
)
def web_search(query: str, max_results: int = 5) -> str:
    try:
        from ddgs import DDGS
    except ImportError:
        return "未安装搜索库，请先运行：pip install ddgs"

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "没有搜索到相关结果。"
        lines = []
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r.get('title', '')}\n   {r.get('body', '')}\n   来源：{r.get('href', '')}")
        return "\n".join(lines)
    except Exception as e:
        return f"搜索出错：{e}"
