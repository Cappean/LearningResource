# RAG 基础——文档处理与向量存储（RAG Basics: Document Processing & Vector Storage）

> 📌 **适用版本**：Python 3.10+，LangChain ≥ 0.3，ChromaDB ≥ 0.5
> 📖 **前置要求**：理解 Token 和 Embedding 的基本概念（见 `01-AI大模型基础.md`、`09-记忆系统.md`）；了解向量数据库的基本用法会更顺利，但非必需

---

RAG（Retrieval-Augmented Generation，检索增强生成）是让大模型"越狱"的关键技术——不是真正的越狱，而是打破模型知识截止时间的牢笼。没有 RAG 时，你问模型"公司最新的产品定价是多少"，它只能靠训练数据瞎编。有了 RAG，你先把公司最新的价目表、产品手册喂给检索系统，模型在回答之前先去文档里"翻一翻"，找到相关内容再回答。

本文件聚焦 RAG 的第一阶段：**文档摄入（Ingestion）**——如何把各种格式的文档加载进来、切成合适的片段（Chunk）、转成向量（Embedding）、存入向量数据库。这是整个 RAG 系统的基础：切片没切好，后面的检索再优化也是"垃圾进，垃圾出"。

---

## 1. 文档加载和分割（Document Loading & Chunking）

### > 💡 为什么文档加载和分割是 RAG 的第一道关卡？

你手上有一批文档要喂给 RAG 系统：产品说明书（PDF）、技术博客（HTML）、API 文档（Markdown）、会议纪要（TXT）。你写了一段代码把所有文件一口气读进来——然后发现 PDF 里的表格变成了无意义的乱码，Markdown 的代码块和正文糊在一起，HTML 标签混在正文里。用户搜索"Python SDK 安装步骤"时，检索系统返回了一段莫名其妙的 HTML body 标签内容。

更关键的问题是 **如何切块（Chunking）**。你如果把 50 页产品手册切成 1 个块，Embedding 向量代表的是"整本书的语义平均"，搜索"故障排除步骤"时这条记忆几乎不可能被召回——它被全书的语义稀释了。如果你把每句话切成 1 个块，搜索"OAuth 2.0 授权码流程"时只能召回碎片化的半句话，缺少上下文。**找到 Chunk Size 和 Overlap 的甜点区，是 RAG 质量的第一道分水岭。**

### 怎么用

**第一部分：从五种常见文档格式加载文本**

LangChain 提供了 100+ 种文档加载器（Document Loader），覆盖 PDF、Word、Markdown、HTML、CSV、甚至 Notion 和飞书文档。最常用的集中在以下五种：

**PDF 文档**——最常见的知识库格式。内部有两种类型：可选中文字型 PDF（有文本层），和扫描件型 PDF（只有图片层，需要 OCR）。加载器选择直接取决于 PDF 类型。如果是普通文本型 PDF，首选 `PyPDFLoader`（轻量、快速）；如果 PDF 含复杂表格，考虑 `UnstructuredPDFLoader`（能保留表格结构但更慢更耗内存）。

**网页/HTML 文档**——技术团队的文档经常以静态网页形式存在，如内部 Wiki、产品帮助中心。加载时核心问题是 HTML 标签的去留：浏览器渲染用的 `<div>`、`<script>`、CSS 样式对你毫无意义，反而是噪音。

**Markdown 文档**——技术文档最常见的格式。加载本身简单（就是纯文本），但切块时需要特殊处理：不要从代码块的中间切断，不要把头尾的 # 标题切开。

**文本文件**——最简单的情况，直接按行或按字符读取即可。但要注意编码问题（UTF-8 vs GBK），中文文档常有这个坑。

**CSV / 表格类文档**——需要把"一行数据"当作一条记录来理解和检索。用逗号分隔的原始文本会丢失列名的语义，应考虑把每行转成自然语言描述。

**第二部分：文档分割的三种策略**

**策略一：按字符递归分割（RecursiveCharacterTextSplitter）**

最常用、最稳定。原理简单：先按"段落分隔符"（两个换行 `\n\n`）切，如果某段还是太长，再按"单换行"切，然后按"句号"切，最后按"字符"硬切。这种"先粗后细"的递归策略能尽量在自然断句处切开，减少截断句子的情况。

两个核心参数：
- **chunk_size**（块大小）：每块最多多少个 Token 或字符。常见取值范围：200~1000 Token。
- **chunk_overlap**（块间重叠）：前后两块之间重叠多少字符。常见取值：chunk_size 的 10%~20%。

**策略二：按语义分割（Semantic Chunking）**

不是按固定字符数切割，而是计算相邻句子的 Embedding 差异。当两个句子的语义差异超过阈值时，认为这里是一个"主题边界"，在此处切分。它的优点是块内语义更一致，检索更准；缺点是需要对每个句子做 Embedding，计算成本高。

**策略三：按文档结构分割（Structural Chunking）**

按 Markdown 标题层级或 HTML 的 `<h1>`/`<section>` 等标签来切分。适合结构清晰的文档（API 文档、技术手册），能保持每块的标题层级信息。

**分割参数的选择指南：**

| 参数 | 设小了 | 设大了 | 推荐范围 |
|------|--------|--------|----------|
| chunk_size | 块太碎，上下文断裂，搜索"安装步骤"只返回"第3步" | 语义稀释，搜索结果不精准 | 300~800 Token |
| chunk_overlap | 相邻块间信息衔接缺失 | 存储冗余，搜索重复结果多 | chunk_size 的 10%~20% |

### 试一试

```python
# 示例：用 LangChain 加载五种常见文档格式，然后统一做字符递归分割
# 安装依赖：pip install langchain langchain-community pypdf unstructured chromadb

# ---------- 第一组：文档加载 ----------

# 1. 加载 PDF 文档
from langchain_community.document_loaders import PyPDFLoader

pdf_loader = PyPDFLoader("sample.pdf")  # 替换为你的 PDF 文件路径
pdf_pages = pdf_loader.load()  # 返回列表，每元素是一页 Document 对象
print(f"PDF 总页数: {len(pdf_pages)} 页")  # 预期输出如：PDF 总页数: 12 页
print(f"第一页前 100 字符: {pdf_pages[0].page_content[:100]}...")  # 第一页的内容预览

# 2. 加载 Markdown 文档（按标题分割，保留标题层级）
from langchain_community.document_loaders import TextLoader

md_loader = TextLoader("doc.md", encoding="utf-8")  # TextLoader 也适合 Markdown
md_docs = md_loader.load()  # Markdown 作为纯文本加载
print(f"Markdown 文档字符数: {len(md_docs[0].page_content)}")  # 预期输出具体数字

# 3. 加载 HTML 网页（自动去除标签，保留正文）
from langchain_community.document_loaders import WebBaseLoader

web_loader = WebBaseLoader("https://docs.python.org/3/")  # 替换为实际 URL
web_docs = web_loader.load()
# 预期输出：纯文本，没有 <div> / <script> 等 HTML 标签

# 4. 加载 TXT 文本文件
txt_loader = TextLoader("notes.txt", encoding="utf-8")
txt_docs = txt_loader.load()
print(f"TXT 文档行数: {len(txt_docs[0].page_content.split(chr(10)))} 行")

# 5. 加载 CSV 文件（每行转为自然语言描述）
from langchain_community.document_loaders import CSVLoader

csv_loader = CSVLoader(
    file_path="products.csv",  # 替换为你的 CSV 文件
    csv_args={"delimiter": ",", "quotechar": '"'},  # CSV 分隔符设置
    source_column="product_name",  # 指定哪一列作为"来源标题"
)
csv_docs = csv_loader.load()
print(f"CSV 记录数: {len(csv_docs)} 条")  # 预期输出：数据行数
print(f"第一条示例: {csv_docs[0].page_content[:60]}...")
# 预期输出：第一条示例: product_name: 商品A  price: 99.0 ...


# ---------- 第二组：文档分割 ----------

from langchain.text_splitter import RecursiveCharacterTextSplitter

# 创建分割器：块大小 500 字符，重叠 50 字符
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,       # 每个块的目标大小（单位：字符数）
    chunk_overlap=50,     # 相邻块重叠 50 字符，确保边界信息不丢失
    separators=["\n\n", "\n", "。", ".", " ", ""],  # 分割优先级：段落→行→句→空格→硬切
    length_function=len,  # 用字符长度计算（也可用 tiktoken 按 Token 计算）
)

# 拿一段模拟的文档内容做分割演示
sample_text = """## 产品概述
本产品是一个基于 AI 的智能客服系统。

## 安装步骤
1. 克隆代码仓库。
2. 安装依赖：pip install -r requirements.txt。
3. 配置 API Key：将你的密钥写入 .env 文件。
4. 启动服务：python main.py。

## 故障排除
如果遇到 401 错误，请检查 API Key 是否正确配置。
如果遇到超时错误，请检查网络连接或增加 timeout 参数。"""

# 把文本转为 Document 对象，然后分割
from langchain.schema import Document
docs = [Document(page_content=sample_text)]
chunks = text_splitter.split_documents(docs)

print(f"\n分割结果：共 {len(chunks)} 个块")  # 预期输出：2~3 个块
for i, chunk in enumerate(chunks):
    # 每个块的 page_content 是切好的一段文本
    print(f"\n--- Chunk {i+1} ({len(chunk.page_content)} 字符) ---")
    print(chunk.page_content[:100] + "..." if len(chunk.page_content) > 100 else chunk.page_content)
# 预期输出：每个 Chunk 约 500 字符，且相邻块有约 50 字符的重叠
```

```python
# 示例：对比不同 chunk_size 对检索质量的影响
from langchain.text_splitter import RecursiveCharacterTextSplitter

# 模拟一段技术文档
doc_text = """
Python 的 asyncio 库提供了异步编程能力。通过 async 和 await 关键字，
你可以编写非阻塞的并发代码。事件循环（Event Loop）是 asyncio 的核心，
它负责调度和执行协程（Coroutine）。一个常见的异步编程模式是使用
aiohttp 库发送 HTTP 请求。相比同步的 requests 库，aiohttp 可以同时
发起多个请求而不用等待前一个完成。

FastAPI 是一个基于 Starlette 的现代 Web 框架，它原生支持异步，
与 asyncio 深度集成。在 FastAPI 中声明异步路由函数时，框架会自动
将请求处理放入事件循环，从而充分利用异步 I/O 的优势。
"""

# 实验：分别用 chunk_size=200 和 chunk_size=800 做分割
splitters = {
    "小块(200)": RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=30),
    "中块(500)": RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50),
    "大块(800)": RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=80),
}

from langchain.schema import Document

for name, splitter in splitters.items():
    chunks = splitter.split_documents([Document(page_content=doc_text)])
    print(f"\n{name} → {len(chunks)} 个块:")
    for c in chunks:
        # 展示每块的前 50 字符作为预览
        preview = c.page_content[:50].replace("\n", " ")
        print(f"  [{len(c.page_content)}字] {preview}...")
# 预期输出：
# 小块(200) → 3~4 个块（但某些块可能只有半句话）
# 中块(500) → 2 个块（每块约一段完整内容）
# 大块(800) → 1~2 个块（一块可能包含两个不相关主题）
```

### ⚠️ 常见坑

- **坑 1：PDF 加载后发现全是乱码或空文本** — PDF 分为"文本型"和"扫描型"。扫描型 PDF 实际上是一张张图片，`PyPDFLoader` 读不出文字。正确做法：先用 `pdfplumber` 或 `PyMuPDF` 的检测方法判断 PDF 类型；扫描型需要先走 OCR（如 Tesseract）转文本。国内部分 PDF 文件使用 GBK/GB2312 编码也可能导致乱码，注意加载时指定编码。
- **坑 2：chunk_overlap 设为 0** — 你切出来的块边界正好切断了一个连续的描述。比如"第3步：配置 API Key，将其填入 `.env`"文件的 `KEY=` 后面"被切成两块，前半句在 Chunk A，后半句在 Chunk B。搜索结果检索到 Chunk A，但丢失了最关键的后半句。正确做法：永远不要设 overlap=0，至少保留 chunk_size 的 10% 作为 overlap。
- **坑 3：忽略 Markdown 代码块的完整性** — 你的分割器在 "```python" 和 "```" 之间硬切了一把，结果代码块被拆成两份：一份以 "```python" 开头但缺少结尾的 "```"，另一份以不带语言标记的代码片段开头。检索到的代码片段不带语言标记，LLM 可能误以为是普通文本。正确做法：对 Markdown 文档使用 `MarkdownHeaderTextSplitter` 或自定义 separator，先按标题切，再对代码块区域做保护性处理。

---

## 2. 向量化和存储（Embedding & Vector Storage）

### > 💡 为什么要在文档分割之后做向量化？

文档被切成几百个小块之后，每一块都是一段"独立的文本"。你的用户搜索"怎么配置数据库连接"——RAG 系统怎么知道这 500 个块里哪 3 块正好讲的是数据库连接配置？不能靠关键词搜索，因为用户可能写的是"连数据库的方法"，而文档里写的是"MySQL 连接设置"，关键词不匹配就搜不到。

这就引出了 Embedding（向量化）的核心价值：**把"怎么配置数据库连接"和"MySQL 连接设置"这两个写法不同但语义相同的问题，映射到向量空间中相近的位置**。语义搜索不关心你用词是否一致，只关心"意思是不是靠近"。

> 整个向量化流程是：每块文本 → Embedding 模型 → 一个固定长度的浮点数向量 → 存入向量数据库。检索时，用户的问题也走同一个流程，然后在数据库中找余弦相似度（Cosine Similarity）最高的向量，返回对应的原始文本块。

### 怎么用

**第一步：选择 Embedding 模型**

Embedding 模型的选择直接决定 RAG 系统的检索质量。核心考量是"该模型生成的语言向量能否准确反映中文语义"——很多英文 Embedding 模型（如早期的 OpenAI text-embedding-ada-002）对中文的表现一般。

| 模型 | 维度 | 中文能力 | 价格/部署 | 推荐场景 |
|------|------|---------|----------|---------|
| OpenAI text-embedding-3-small | 512/1536 | 良好 | ~$0.02/1M Token | 快速原型、英文为主的场景 |
| OpenAI text-embedding-3-large | 3072 | 优秀 | ~$0.13/1M Token | 对质量要求高的生产环境 |
| 智谱 Embedding-2 | 1024 | 优秀 | 公有云/私有化 | 需要数据不出境的纯中文场景 |
| BGE-large-zh（智源） | 1024 | 优秀 | 免费开源 | 本地部署、对成本敏感的团队 |
| Jina Embeddings v3 | 1024 | 优秀 | 有免费额度 | 多语言场景（中英日韩混合） |

**第二步：批量生成向量并存入数据库**

单个文本转向量很简单，但在 RAG 里你要处理的是几百上千个文本块。如果一条一条调用 Embedding API，网络往返开销会非常大。正确做法是**批量处理（Batching）**——把多个文本块打包成一个请求，一次生成所有向量。OpenAI 的单次 API 调用最多支持 2048 条文本同时 Embedding。

**第三步：存入向量数据库时带上元数据**

存入向量数据库时，除了向量和文本，**元数据（Metadata）** 是决定检索质量的关键。没有元数据，你只能做全局语义搜索——"数据库配置"的搜索结果会混入"产品数据库"和"账户数据库"等不相关的块。有了元数据（来源文件、页码、章节标题），你可以先过滤再搜索，大幅提升精度。

常用元数据字段：
- `source`：来源文件路径
- `page`：在原 PDF 的第几页
- `chunk_index`：在该文档中的第几个块
- `title`：所在章节标题
- `doc_type`：文档类型（technical_doc / faq / tutorial）

### 试一试

```python
# 示例：完整的文档摄入流水线——加载 → 分割 → 向量化 → 存储
# 安装依赖：pip install langchain langchain-community chromadb openai tiktoken

from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
import os

# 第一步：加载文档
loader = TextLoader("technical_doc.txt", encoding="utf-8")  # 加载技术文档
docs = loader.load()
print(f"已加载文档，共 {len(docs[0].page_content)} 字符")  # 预期输出具体数字

# 第二步：递归分割
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,        # 每块 500 字符
    chunk_overlap=50,      # 块间重叠 50 字符
    separators=["\n\n", "\n", "。", ".", " ", ""],
)
chunks = text_splitter.split_documents(docs)
print(f"分割后共 {len(chunks)} 个块")  # 预期输出：按文档长度计算

# 第三步：向量化并存入 ChromaDB
# OpenAIEmbeddings 内部会调用 OpenAI Embedding API
embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",  # 选择 Embedding 模型
    dimensions=512,                   # 指定向量维度，越小越快但精度越低
    api_key=os.getenv("OPENAI_API_KEY"),  # 从环境变量安全读取
)

# 用 from_documents 一次性完成向量化 + 存储（内部自动批量处理）
# persist_directory 指定本地存储路径，数据持久化到磁盘
vector_store = Chroma.from_documents(
    documents=chunks,                # 要存入的文档块
    embedding=embeddings,            # Embedding 函数（生成向量用）
    persist_directory="./rag_db",   # 持久化存储路径
    collection_name="technical_docs",  # 集合名——一个项目一个 Collection
)

print(f"已存入 {len(chunks)} 条向量记录到 ./rag_db/")
# 预期输出：已存入 N 条向量记录到 ./rag_db/
```

```python
# 示例：给每个块添加丰富元数据后再存入
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
import os

# 第一步：加载文档
loader = TextLoader("faq.md", encoding="utf-8")
faq_docs = loader.load()

# 第二步：分割
text_splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=40)
chunks = text_splitter.split_documents(faq_docs)

# 第三步：给每个 Chunk 增加业务元数据
for i, chunk in enumerate(chunks):
    chunk.metadata["source"] = "faq.md"                # 来源文件
    chunk.metadata["chunk_index"] = i                  # 序号
    chunk.metadata["doc_type"] = "faq"                 # 文档类型
    chunk.metadata["created_at"] = "2025-03-15"        # 录入时间
    # 如果文档有章节标题，也可以根据 chunk 内容自动推断（简化示例）
    if "安装" in chunk.page_content:
        chunk.metadata["category"] = "install"          # 按内容打标签
    elif "配置" in chunk.page_content:
        chunk.metadata["category"] = "config"

# 第四步：向量化 + 存储
embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",
    api_key=os.getenv("OPENAI_API_KEY"),
)

vector_store = Chroma.from_documents(
    documents=chunks,
    embedding=embeddings,
    persist_directory="./faq_db",
    collection_name="faq_collection",
)

# 第五步：带元数据过滤的语义搜索
results = vector_store.similarity_search(
    "怎么安装依赖",             # 用户自然语言提问
    k=3,                         # 返回最相似的 3 条
    filter={"category": "install"},  # 只看 category 为 install 的块
)
print("过滤搜索 '怎么安装依赖' + category=install 的结果：")
for i, doc in enumerate(results):
    preview = doc.page_content[:60].replace("\n", " ")
    print(f"  [{i+1}] {preview}...  (来源: {doc.metadata['source']})")
# 预期输出：只返回 category 为 install 的块，不会混入 config 类别的内容
```

```python
# 示例：批量 Embedding——避免逐条调用 API 的性能陷阱
from openai import OpenAI
import time

client = OpenAI(api_key="sk-your-api-key-here")

# 模拟 100 个文3本块
texts = [f"这是第 {i} 段文档内容，涉及系统架构、API 设计、部署运维等主题。" for i in range(100)]

# ❌ 错误做法：逐条调用（网络往返 100 次）
start = time.time()
for text in texts[:10]:  # 为演示只测 10 条
    client.embeddings.create(model="text-embedding-3-small", input=[text], dimensions=512)
slow_time = time.time() - start
print(f"逐条调用 10 次耗时: {slow_time:.2f} 秒")  # 预期输出：约 2~5 秒

# ✅ 正确做法：批量调用（1 次网络往返）
start = time.time()
response = client.embeddings.create(
    model="text-embedding-3-small",
    input=texts[:10],  # 一次传入 10 条，API 内部并行处理
    dimensions=512,
)
# 返回结果中 data 列表按 input 顺序排列
for i, data_item in enumerate(response.data):
    if i == 0:  # 只验证第一条
        print(f"第 1 条向量的前 5 个维度: {data_item.embedding[:5]}")  # 预期输出：5 个浮点数
batch_time = time.time() - start
print(f"批量调用 10 条耗时: {batch_time:.2f} 秒")  # 预期输出：约 0.3~1 秒
print(f"速度提升约 {slow_time / batch_time:.1f} 倍")  # 预期输出：约 3~10 倍提升
# 注意：单次 API 调用最多 2048 条，100 条以上需分批
```

```python
# 示例：不同 Embedding 模型的向量维度对比与兼容性检查
from openai import OpenAI
import numpy as np

client = OpenAI(api_key="sk-your-api-key-here")

# 生成不同维度的 Embedding（同一模型，不同 dimensions 参数）
text = "人工智能正在改变世界"

# 低维度版本：512 维（快，适合资源受限场景）
emb_512 = client.embeddings.create(
    model="text-embedding-3-small", input=[text], dimensions=512
).data[0].embedding

# 高维度版本：1536 维（精度更高，text-embedding-3-small 的默认维度）
emb_1536 = client.embeddings.create(
    model="text-embedding-3-small", input=[text], dimensions=1536
).data[0].embedding

print(f"512 维向量长度: {len(emb_512)}")    # 预期输出：512
print(f"1536 维向量长度: {len(emb_1536)}")  # 预期输出：1536

# 计算同一个文本在不同维度向量之间的余弦相似度（应接近 1.0，因为是同一文本）
def cosine_similarity(a, b):
    """两个向量的余弦相似度：-1 到 1 之间，1 意味着方向完全一致"""
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

# 注意：不同维度的向量不能直接比较——必须先统一维度
# 以下示例错误目的就是说明这一点（运行时需要统一维度才能比较）
print(f"维度不匹配时直接计算的示范（应报错或维度错误），实际不能直接将 512 维与 1536 维比较")
# 正确做法：存储时确定一个维度，后续查询都用同一维度
```

### ⚠️ 常见坑

- **坑 1：存数据和查数据用了不同维度或不同 Embedding 模型** — 你用 `text-embedding-3-small`（1536 维）存了向量，过了几天切换成 BGE（1024 维）查询，直接报错"维度不匹配"或更糟——ChromaDB 降维查询返回随机错误结果。正确做法：一个 Collection 从创建到废弃，始终使用同一个 Embedding 模型和维度，写在配置里并在初始化时校验。
- **坑 2：逐条 Embedding 导致处理 1000 条数据时 API 超时或速率受限** — OpenAI 的 Embedding API 有速率限制（RPM / Rate Per Minute）。逐条调用 1000 次，不仅慢（网络往返 × 1000），还容易触发限流。正确做法：每次调用传入最大批次（20~100 条），内部做分组批次处理。LangChain 的 `Chroma.from_documents` 内部已经做了批量优化，直接使用即可。
- **坑 3：元数据里存了敏感信息又没有过滤机制** — 你把用户的姓名、邮箱、手机号随手写进了元数据（如 `{"user_info": "张三, zhang@example.com"}`）。检索时元数据随结果一起返回给前端，敏感信息泄露。正确做法：敏感信息不存元数据（或脱敏处理）；如果必须存，在检索结果的返回层做字段白名单过滤，只返回 `source`、`page` 等安全字段。

### 📖 知识扩展

以下是 RAG 文档处理阶段需要了解但在进阶文件中才会详细展开的方向：

- **文档解析增强**：对于 PDF 中的表格、图片、流程图，纯文本加载会丢失结构化信息。`Unstructured.io` 库支持保留表格的 HTML/Markdown 结构，`LlamaParse`（LlamaIndex 提供）专为复杂 PDF 设计，能保留文档原始排版。
- **语义分块（Semantic Chunking）** — `langchain_experimental` 中的 `SemanticChunker` 通过 Embedding 差异判断主题边界，实现"按意思切"而非"按字符切"，块内语义更纯净。
- **父子文档（Parent Document Retriever）** — 不直接检索小块的原始文本，而是检索小块后，返回它所属的"父文档"（更大的上下文）。LangChain 的 `ParentDocumentRetriever` 已封装此模式。
- **增量索引更新** — 知识库会不断有新文档加入。如何在不清空重跑的前提下增量更新向量索引？ChromaDB 支持按 `ids` 更新，更高级的方案需要索引版本管理和差量计算。
- **多语言 Embedding 选型深入** — 针对中英混合文本的 Embedding 效果评测（如 C-MTEB 基准），了解为什么 BGE-M3 对多语言混合文本的表现比纯英文模型好得多。

---

## ✅ 你已经学会了什么

请逐一自检，确认你能做到以下每一项：

- [ ] 我能说出 RAG 的基本流程：加载 → 分割 → 向量化 → 存储 → 检索 → 增强生成
- [ ] 我能用 LangChain 的 `PyPDFLoader` 加载 PDF 文档，知道文本型 PDF 和扫描型 PDF 的区别
- [ ] 我能用 `WebBaseLoader` 加载网页内容并自动去除 HTML 标签
- [ ] 我能用 `CSVLoader` 加载 CSV 表格，将每行转为可检索的自然语言描述
- [ ] 我理解 `RecursiveCharacterTextSplitter` 的递归分割原理——从段落 → 行 → 句 → 字符
- [ ] 我知道 chunk_size 和 chunk_overlap 的含义，能在不同场景下选择合适的参数值
- [ ] 我理解 chunk_size 设太小的后果（碎片化、上下文断裂）和设太大的后果（语义稀释）
- [ ] 我理解 chunk_overlap 的作用：保证块间边界信息不丢失，避免关键内容被截断
- [ ] 我能用 `Chroma.from_documents` 一次性完成向量化和存储
- [ ] 我知道如何给文档块添加元数据（source、page、category），并用元数据过滤来提升检索精度
- [ ] 我理解 Embedding 模型的选型因素：中文能力、维度大小、价格、是否支持本地部署
- [ ] 我知道为什么要批量调用 Embedding API 而非逐条调用——减少网络往返，避免速率限制
- [ ] 我清楚存数据和查数据必须使用同一个 Embedding 模型和维度
- [ ] 我了解 `ParentDocumentRetriever` 和 `SemanticChunker` 是两种高级的文档处理增强技术
- [ ] 我知道敏感信息不应存入元数据，如有必要需在返回结果时做字段白名单过滤

---

## 📚 延伸阅读

- **文档加载器大全**：LangChain 官方文档的 Document Loaders 章节列出 100+ 加载器
- **分割策略深入**：搜索 "LangChain Text Splitters" 了解 MarkdownHeaderTextSplitter、TokenTextSplitter 等高级分割器
- **Embedding 模型评测**：MTEB Leaderboard（huggingface.co/spaces/mteb/leaderboard）和 C-MTEB 排行榜提供各模型检索精度对比
- **向量数据库选型**：ChromaDB（本地轻量）→ Pinecone（SaaS）→ Weaviate（开源全功能）→ Milvus（分布式高性能）
- **LlamaIndex 替代方案**：LlamaIndex 提供了比 LangChain 更细粒度的文档解析和索引管理能力，特别适合复杂文档结构场景
- **相关知识点**：RAG 检索优化（见 `14-RAG进阶-检索优化与Agent集成.md`）
