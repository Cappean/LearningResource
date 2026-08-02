"""
LangChain MVP — 统一入口
==========================
用法：
    python main.py
    然后选数字 1/2/3 分别运行三个 Demo

首次运行前先装依赖 + 配 .env：
    pip install -r requirements.txt
    cp .env.example .env   # 然后填入你的 API Key
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = {
    "1": ("01 — 基础链（LLMChain）", "01_basic_chain.py"),
    "2": ("02 — 对话记忆（Conversation）", "02_conversation_memory.py"),
    "3": ("03 — 简易 RAG（RAG MVP）", "03_rag_mvp.py"),
}


def check_env():
    """检查 .env 是否存在，提醒用户配置"""
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        print("⚠️  未发现 .env 文件！请执行以下操作：")
        print("   cp .env.example .env")
        print("   然后填入你的 OPENAI_API_KEY\n")
        return False
    return True


def main():
    print("=" * 50)
    print("  🚀  LangChain MVP   v1.0")
    print("=" * 50)

    if not check_env():
        sys.exit(1)

    for key, (name, _) in SCRIPTS.items():
        print(f"  [{key}]  {name}")
    print("  [q]  退出")

    choice = input("\n请选择要运行的 Demo (1/2/3/q): ").strip()

    if choice == "q":
        return

    if choice not in SCRIPTS:
        print("无效输入，退出。")
        return

    name, script = SCRIPTS[choice]
    script_path = Path(__file__).parent / script
    print(f"\n▶ 正在运行 {name} ...\n")

    # 启动子进程运行对应脚本
    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=Path(__file__).parent,
    )
    print(f"\n✕ Demo 结束，返回码: {result.returncode}")


if __name__ == "__main__":
    main()
