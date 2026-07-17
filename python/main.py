"""
命令行入口：和 Agent 对话。

运行：python main.py

输入 exit / quit / q 退出。
"""

import os

from agent import Agent

def main():
    agent = Agent(verbose=True)
    print("=" * 50)
    print("🤖 Agent 已启动（输入 exit 退出）")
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
