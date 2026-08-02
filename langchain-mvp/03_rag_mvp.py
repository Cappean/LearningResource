"""
03 — 简易 RAG（检索增强生成）
================================
RAG = 检索 + 生成。这是目前 LLM 应用落地最主流的架构。
流程：加载文档 → 切分 → 向量化 → 存向量库 → 检索相关片段 → LLM 回答

MVP 版用内存向量库（FAISS），省去部署向量数据库的麻烦。
"""

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

DATA_FILE = "data/sample.txt"   # 可换成你自己的文档

# ── 1. 加载文档 ────────────────────────────────────────────────────
loader = TextLoader(DATA_FILE, encoding="utf-8")
docs = loader.load()
print(f"📄 加载了 {len(docs)} 个文档，共 {len(docs[0].page_content)} 字符")

# ── 2. 文本切分 ────────────────────────────────────────────────────
# 按 200 字符切一块，重叠 20 字符，避免切碎语义
splitter = RecursiveCharacterTextSplitter(
    chunk_size=200,
    chunk_overlap=20,
    separators=["\n\n", "\n", "。", " ", ""],
)
chunks = splitter.split_documents(docs)
print(f"✂️  切分为 {len(chunks)} 个片段")

# ── 3. 向量化 + 存入 FAISS ─────────────────────────────────────────
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = FAISS.from_documents(chunks, embeddings)
print(f"🧠 向量维度已构建完成，共 {vectorstore.index.ntotal} 个向量")

# ── 4. 检索器 ──────────────────────────────────────────────────────
retriever = vectorstore.as_retriever(
    search_type="similarity",    # 语义相似度检索
    search_kwargs={"k": 3},      # 召回 top-3 片段
)

# ── 5. 提示词模板：把检索到的上下文注入 ─────────────────────────────
rag_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "你是一个基于给定文档回答问题的助手。\n"
        "如果文档中没有相关信息，直接说不知道，不要编造。\n"
        "回答时尽量引用原文，用中文回答。\n\n"
        "参考文档：\n{context}"
    )),
    ("human", "{question}"),
])

# ── 6. 构建 RAG 链 ────────────────────────────────────────────────
# format_docs：把检索到的 Document 列表拼成一段文字
def format_docs(docs):
    return "\n\n---\n\n".join(doc.page_content for doc in docs)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)

rag_chain = (
    {
        "context": retriever | format_docs,   # 检索 + 格式化
        "question": RunnablePassthrough(),     # 用户问题原样传入
    }
    | rag_prompt
    | llm
    | StrOutputParser()
)


if __name__ == "__main__":
    questions = [
        "LangChain 的 Memory 有什么作用？",
        "LangChain 支持哪些模型供应商？",
    ]

    for q in questions:
        print(f"\n❓ {q}")
        print("=" * 60)
        answer = rag_chain.invoke(q)
        print(f"💡 {answer}")
