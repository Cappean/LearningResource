"""
02 — 对话记忆（Conversation + Memory）
========================================
LLM 本身是无状态的，每次调用都是独立请求。
Memory 模块让对话"记住之前说过什么"。

这里展示两种常用记忆：
  · ConversationBufferMemory    —— 记住全部历史（token 会膨胀）
  · ConversationSummaryMemory   —— 用 LLM 总结历史，省 token
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain.memory import ConversationBufferMemory
from langchain_core.runnables import RunnablePassthrough

# ── 1. 模型 ────────────────────────────────────────────────────────
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

# ── 2. 带历史槽位的提示词 ──────────────────────────────────────────
# MessagesPlaceholder("history") 会在运行时被历史消息替换
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个友善的助手。回答简洁自然。"),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}"),
])

# ── 3. 记忆容器 ────────────────────────────────────────────────────
memory = ConversationBufferMemory(
    return_messages=True,   # 返回 Message 对象而非纯文本
    memory_key="history",   # 必须和 MessagesPlaceholder 的 variable_name 一致
)

# ── 4. 处理带记忆的调用 ────────────────────────────────────────────
# 注意：带 memory 的链不能直接用管道符，需要手动编排 load → invoke → save
def chat(input_text: str) -> str:
    # ① 从记忆加载历史
    history = memory.load_memory_variables({}).get("history", [])

    # ② 组装完整的 messages（system + history + human）
    messages = prompt.invoke({"history": history, "input": input_text})

    # ③ 调用模型
    response = llm.invoke(messages)

    # ④ 把本轮对话存进记忆
    memory.save_context({"input": input_text}, {"output": response.content})

    return response.content


if __name__ == "__main__":
    print("🤖 带记忆的对话（输入 quit 退出）\n")

    while True:
        user_input = input("你: ")
        if user_input.strip().lower() in ("quit", "exit", "q"):
            break

        reply = chat(user_input)
        print(f"AI: {reply}\n")

    # 看看记忆里存了什么
    print("\n📋 本轮对话历史：")
    history = memory.load_memory_variables({})
    for msg in history["history"]:
        role = "🤖 AI" if msg.type == "ai" else "👤 你"
        print(f"  [{role}] {msg.content[:80]}...")
