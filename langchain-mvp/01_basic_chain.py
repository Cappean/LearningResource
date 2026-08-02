"""
01 — 基础链（LLMChain）
========================
LangChain 最基础的用法：PromptTemplate + LLM + 输出解析 = 一条链。
对应工业界"套模板调模型"的标准流程。
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# ── 1. 模型：用 GPT-4o-mini（便宜够用） ──────────────────────────────
# 如果 .env 填的是中转 API，改 base_url 即可
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.7,               # 0~2，越高越发散
)

# ── 2. 提示词模板：用 {变量} 插值 ─────────────────────────────────────
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个精通 {domain} 的专家。回答要简洁、准确、有深度。"),
    ("human", "{question}"),
])

# ── 3. 输出解析：把 LLM 返回的 AIMessage 提纯为字符串 ────────────────
output_parser = StrOutputParser()

# ── 4. 链（Chain）：用管道符 | 串联起来 ─────────────────────────────
# prompt → llm → str_output  这个 | 就是 LangChain 可组合运行接口（Runnable）
chain = prompt | llm | output_parser


if __name__ == "__main__":
    # 跑一次看看
    result = chain.invoke({
        "domain": "Python 异步编程",
        "question": "async/await 和多线程比，核心优势是什么？",
    })
    print("=" * 60)
    print(result)
    print("=" * 60)

    # 再试一个
    result2 = chain.invoke({
        "domain": "数据库原理",
        "question": "简述 B+ 树为什么适合做索引",
    })
    print(result2)
    print("=" * 60)
