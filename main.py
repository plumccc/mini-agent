"""
命令行入口：和 Agent 对话。

运行：
    python main.py
输入 exit / quit / q 退出。
"""

import os

from agent import Agent


def main():
    if not os.getenv("DEEPSEEK_API_KEY"):
        # dotenv 已在 agent.py 里 load 过，这里只是友好提示
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass
    if not os.getenv("DEEPSEEK_API_KEY"):
        print("❌ 没有找到 DEEPSEEK_API_KEY。请把 .env.example 复制为 .env 并填入你的 Key。")
        return

    agent = Agent(verbose=True)
    print("=" * 50)
    print("🤖 DeepSeek Agent 已启动（输入 exit 退出）")
    print("试试问：'现在几点？' / '算一下 25*8+17' / '搜索今天的科技新闻'")
    print("=" * 50)

    while True:
        try:
            user_input = input("\n你：").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if user_input.lower() in {"exit", "quit", "q"}:
            print("再见！")
            break
        if not user_input:
            continue

        answer = agent.chat(user_input)
        print(f"\n🤖 助手：{answer}")


if __name__ == "__main__":
    main()
