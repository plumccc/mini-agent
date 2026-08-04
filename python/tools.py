"""
工具集：Agent 的"手脚"。

设计思路：
- 每个工具就是一个普通 Python 函数。
- 用 @tool 装饰器注册工具，同时声明给大模型看的 JSON Schema。
- Agent 只需要 TOOL_SCHEMAS（告诉模型有哪些工具）和 TOOL_REGISTRY（真正执行）。

想加新工具？照着下面写一个函数 + @tool 即可，Agent 会自动发现。
"""

import ast
import json
import operator
import os
import subprocess
import sys
from datetime import datetime
from urllib import error, parse, request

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


# ---------------- 工具 4：查询订单状态（后台 API 示例） ----------------
@tool(
    name="get_order_status",
    description="查询订单状态。当用户询问订单进度、发货状态、物流单号、预计送达时间时使用。",
    parameters={
        "type": "object",
        "properties": {
            "order_id": {"type": "string", "description": "订单号，例如 '1001'"}
        },
        "required": ["order_id"],
    },
)
def get_order_status(order_id: str) -> str:
    order_id = str(order_id).strip()
    if not order_id:
        return "查询失败：缺少订单号。"

    base_url = os.getenv("ORDER_BACKEND_URL", "http://127.0.0.1:8000")
    url = f"{base_url.rstrip('/')}/orders/{parse.quote(order_id)}"

    try:
        with request.urlopen(url, timeout=5) as response:
            body = response.read().decode("utf-8")
            data = json.loads(body)
    except error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(body).get("error", body)
        except json.JSONDecodeError:
            detail = body or e.reason
        return f"订单查询失败：{detail}"
    except error.URLError:
        return "订单查询失败：无法连接订单后台。请先运行：python ../mock/backend.py"
    except TimeoutError:
        return "订单查询失败：订单后台响应超时。"
    except json.JSONDecodeError:
        return "订单查询失败：后台返回的不是有效 JSON。"
    except Exception as e:
        return f"订单查询失败：{e}"

    return json.dumps(data, ensure_ascii=False)


# ---------------- 文件操作的安全边界 ----------------
# 只允许在当前工作目录内读写，防止 Agent 乱动系统里的其它文件。
def _safe_path(path: str) -> str:
    base = os.path.abspath(os.getcwd())
    target = os.path.abspath(os.path.join(base, path))
    if not target.startswith(base):
        raise ValueError("禁止访问工作目录以外的路径")
    return target


# ---------------- 工具 5：读文件 ----------------
@tool(
    name="read_file",
    description="读取工作目录下某个文本文件的内容。",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "相对于当前目录的文件路径，如 'agent.py'"}
        },
        "required": ["path"],
    },
)
def read_file(path: str) -> str:
    try:
        with open(_safe_path(path), "r", encoding="utf-8") as f:
            content = f.read()
        # 太长时截断，避免撑爆上下文
        if len(content) > 4000:
            content = content[:4000] + "\n...（内容过长已截断）"
        return content or "（文件为空）"
    except FileNotFoundError:
        return f"文件不存在：{path}"
    except Exception as e:
        return f"读取出错：{e}"


# ---------------- 工具 6：写文件 ----------------
@tool(
    name="write_file",
    description="把内容写入工作目录下的文件（会覆盖原有内容）。用于保存结果、生成代码等。",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "相对于当前目录的文件路径"},
            "content": {"type": "string", "description": "要写入的完整文本内容"},
        },
        "required": ["path", "content"],
    },
)
def write_file(path: str, content: str) -> str:
    try:
        target = _safe_path(path)
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return f"已写入 {path}（{len(content)} 字符）"
    except Exception as e:
        return f"写入出错：{e}"


# ---------------- 工具 7：列出目录 ----------------
@tool(
    name="list_directory",
    description="列出工作目录下某个文件夹里的文件和子目录。",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "文件夹路径，默认当前目录 '.'"}
        },
    },
)
def list_directory(path: str = ".") -> str:
    try:
        target = _safe_path(path)
        entries = sorted(os.listdir(target))
        if not entries:
            return "（空目录）"
        lines = []
        for name in entries:
            full = os.path.join(target, name)
            tag = "📁" if os.path.isdir(full) else "📄"
            lines.append(f"{tag} {name}")
        return "\n".join(lines)
    except Exception as e:
        return f"列目录出错：{e}"


# ---------------- 工具 8：执行 Python 代码 ----------------
# 注意：这是在子进程里跑代码。学习/本地用没问题，生产环境请务必用沙箱隔离。
@tool(
    name="execute_python",
    description="执行一段 Python 代码并返回输出。适合做复杂计算、数据处理等 calculator 搞不定的事。",
    parameters={
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "要执行的 Python 代码，用 print() 输出结果"}
        },
        "required": ["code"],
    },
)
def execute_python(code: str) -> str:
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, timeout=15,
        )
        out = result.stdout.strip()
        err = result.stderr.strip()
        if err:
            return f"输出：{out}\n错误：{err}" if out else f"错误：{err}"
        return out or "（代码执行成功，但没有任何 print 输出）"
    except subprocess.TimeoutExpired:
        return "执行超时（超过 15 秒）"
    except Exception as e:
        return f"执行出错：{e}"
