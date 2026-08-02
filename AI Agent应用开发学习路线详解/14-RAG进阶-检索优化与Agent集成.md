# RAG 进阶：检索优化与 Agent 集成（Advanced RAG: Retrieval Optimization & Agent Integration）

> 📌 **适用版本**：Python 3.10+, LangChain ≥ 0.3, ChromaDB / FAISS, sentence-transformers ≥ 2.3
> 📖 **前置要求**：建议先掌握 RAG 基础概念（文档加载、向量存储、语义搜索），了解 Agent 架构模式（见 06-Agent架构模式.md）

---

基础 RAG（Retrieval-Augmented Generation，检索增强生成）的流程很简单：用户提问 → 从向量数据库检索相关文档 → 和问题一起塞给 LLM 生成答案。但实际项目中，这个"朴素 RAG"（Naive RAG）往往不够用——检索回来的内容不相关、关键信息遗漏、Agent 不知道何时该检索何时该用模型自身知识。本文件深入两个进阶方向：**检索策略优化**和**RAG 与 Agent 的深度结合**。

---

## 1. 检索策略（Retrieval Strategies）

> 💡 **为什么需要检索策略？**

朴素 RAG 只有"一种检索方式"：把用户问题向量化（Embedding），在向量数据库里找最相似的 top-k 文档。但现实中有太多情况这种单一策略会翻车：用户问"什么叫动量梯度下降？"——这需要精确的段落级匹配；用户问"第三章和第二十一章各讲了什么？"——这需要跨文档信息聚合；用户问"公司退换货政策是什么？"——这需要精确的关键词匹配而非语义近似。每种问题类型对检索方式的要求不同，单一的检索策略注定遗漏大量相关信息。

典型翻车场景：你搭建了一个客服知识库 RAG，用户问"怎么退货？"向量检索返回的 top-3 结果全是"退货流程图"相关的技术文档，而关键的"退货条件"政策原文被排到第 7 位，因为它的语义向量和"怎么退货"不够接近——但如果用关键词匹配（BM25），"退货条件"四个字直接命中。

### 怎么用

检索策略从"单一路线"升级为"多路线 + 择优融合"，核心演进路径如下：

**Level 1：稠密检索（Dense Retrieval）—— 默认起点。** 把文本用嵌入模型（Embedding Model）转成向量，用余弦相似度检索。这一步所有 RAG 框架都默认支持，但单纯靠它容易遗漏关键词敏感的问题。

**Level 2：稀疏检索（Sparse Retrieval / BM25）—— 补上关键词短板。** BM25 是经典的信息检索算法，它按词频（TF）和逆文档频率（IDF）给文档打分。相比向量检索，BM25 对专有名词、编号、代码片段这类"不天然具备语义"的内容效果更好。在 Python 中用 `rank_bm25` 库即可实现。

**Level 3：混合检索（Hybrid Search）—— 稠密 + 稀疏取交集/并集。** 同时跑两路检索，把两路结果通过加权融合（Reciprocal Rank Fusion，RRF）合并成最终排序。这是目前生产环境的主流方案——LangChain 的 `EnsembleRetriever` 和 LlamaIndex 的 `HybridSearch` 都内置了这一模式。

**Level 4：重排序（Re-ranking）—— 粗筛之后再精排。** 先从向量数据库取 top-20（粗筛），再用一个更强的交叉编码器（Cross-Encoder）对 20 条结果逐条打分，取 top-5（精排）。粗筛牺牲精度换取速度，精排纠正排序偏差。`Cohere Rerank` 和 `BGE-Reranker` 是常用的重排序模型。

**Level 5：查询增强（Query Enhancement）—— 在检索前优化问题本身。** 包括三种常用手段：① 多查询检索（Multi-Query Retrieval）：让 LLM 把原问题改写为 3-5 个变体，分别检索后合并去重，覆盖不同表述方式；② 自查询检索（Self-Query Retrieval）：让 LLM 从问题中提取元数据过滤条件（如"2024 年的论文"→ `year=2024`），先用条件过滤再向量检索；③ HyDE（Hypothetical Document Embeddings）：先让 LLM 凭空生成一篇"理想答案"，再用这篇答案做向量化检索——用答案找答案，往往比用问题找答案更准。

### 试一试

```python
# 检索策略综合演示：稠密检索 → 混合检索 → 重排序
# pip install chromadb sentence-transformers rank-bm25

from sentence_transformers import SentenceTransformer
import chromadb
from rank_bm25 import BM25Okapi
import numpy as np

# ---------- 准备文档 ----------
documents = [
    "退货政策：购买后 7 天内可无理由退货，需保留原包装。",
    "退货流程图：打开App → 我的订单 → 申请退货 → 填写原因 → 提交审核。",
    "换货说明：商品存在质量问题时，30 天内可免费换货。",
    "Python 是一种广泛使用的编程语言，由 Guido van Rossum 创建。",
    "深度学习中的梯度下降算法通过迭代优化损失函数。",
    "动量梯度下降在标准梯度下降基础上引入动量项加速收敛。",
]

# ---------- 方案 1：稠密检索（Dense Retrieval）----------
model = SentenceTransformer("all-MiniLM-L6-v2")  # 加载开源嵌入模型
doc_embeddings = model.encode(documents)  # 将所有文档转为向量
chroma_client = chromadb.Client()  # 创建 ChromaDB 客户端
collection = chroma_client.create_collection("demo")  # 新建集合
for i, emb in enumerate(doc_embeddings):
    collection.add(
        ids=[str(i)],  # 文档 ID
        embeddings=[emb.tolist()],  # 向量
        documents=[documents[i]]  # 原文
    )

def dense_search(query, top_k=3):
    query_emb = model.encode([query])  # 将问题向量化
    results = collection.query(query_embeddings=query_emb.tolist(), n_results=top_k)
    return results["documents"][0]  # 返回文档列表

r1 = dense_search("怎么退货？")
print("=== 稠密检索（Dense） ===")
for doc in r1:
    print(f"  - {doc}")
# 预期输出：可能优先返回退货流程图（语义接近"怎么操作"），而非退货条件原文

# ---------- 方案 2：混合检索（稀疏 + 稠密融合 RRF）----------
tokenized = [doc.split() for doc in documents]  # 中文需先用 jieba 分词，此处简化
bm25 = BM25Okapi(tokenized)  # 创建 BM25 索引

def bm25_search(query, top_k=3):
    scores = bm25.get_scores(query.split())  # 计算 BM25 分数
    ranked = np.argsort(scores)[::-1][:top_k]  # 按分数降序排列
    return [documents[i] for i in ranked]

def rrf_fusion(results_a, results_b, k=60):
    """Reciprocal Rank Fusion：合并两路检索结果"""
    scores = {}
    for rank, doc in enumerate(results_a):
        scores[doc] = scores.get(doc, 0) + 1.0 / (k + rank + 1)  # RRF 公式
    for rank, doc in enumerate(results_b):
        scores[doc] = scores.get(doc, 0) + 1.0 / (k + rank + 1)
    return sorted(scores, key=scores.get, reverse=True)  # 按融合分数降序

dense_results = dense_search("怎么退货？", top_k=5)  # 稠密结果
sparse_results = bm25_search("怎么退货？", 5)  # 稀疏结果
hybrid_results = rrf_fusion(dense_results, sparse_results)  # 融合排序
print("\n=== 混合检索（Hybrid + RRF） ===")
for doc in hybrid_results[:3]:
    print(f"  - {doc}")
# 预期输出：退货政策（BM25 命中"退货"关键词）排到前面，流程图紧随其后

# ---------- 方案 3：重排序（Re-ranking 模拟）----------
def mock_rerank(query, docs, top_k=2):
    """模拟重排序：用简单的关键词重叠率代替 Cross-Encoder"""
    scores = []
    for doc in docs:
        overlap = len(set(query) & set(doc))  # 关键词重叠数
        scores.append(overlap)
    ranked = np.argsort(scores)[::-1][:top_k]
    return [docs[i] for i in ranked]

reranked = mock_rerank("怎么退货？", hybrid_results)
print("\n=== 重排序后（Re-ranked Top-2） ===")
for doc in reranked:
    print(f"  - {doc}")
# 预期输出：重排序后最相关的两条结果排在前面
```

### 常见坑

- **坑 1：只用稠密检索丢专有名词** — 向量模型对产品型号（如 "XPS-15-9520"）、法律法规编号（如 "GB/T 7714"）的语义理解很差。正确做法：混合检索中 BM25 必须参与，或多查询检索覆盖不同表述。
- **坑 2：重排序模型选错** — 用 BGE-Reranker 给 1000 条结果排序，延迟 5 秒以上。正确做法：重排序只作用于粗筛后的 top-15 ~ top-30，不要直接排全量。
- **坑 3：RRF 的 k 值用默认不动** — k=60 是论文默认值，但你的检索结果量不同时效果差异大。正确做法：在自己的数据集上用几个标准问题做网格搜索（k ∈ [20, 40, 60, 80]），选效果最好的。

### 📖 知识扩展：向量数据库选型

检索策略的实现离不开向量数据库（Vector Database）的选择。常用方案及选型：

| 数据库 | 部署方式 | 适合规模 | 特色 |
|--------|---------|---------|------|
| ChromaDB | 嵌入/本地 | 原型 ~ 10万条 | 零配置，Python 原生 |
| FAISS | 本地 | 100万+ 条 | Meta 出品，检索极致快 |
| Milvus | 独立部署 | 十亿级 | 分布式，GPU 加速索引 |
| Pinecone / Weaviate | 云托管 | 任意 | 免运维，企业级 SLO |

### 📖 知识扩展：分块策略（Chunking Strategy）

检索质量的上限由分块策略决定。常用方法：① 固定大小分块（`chunk_size=500, overlap=50`）——简单但可能切断句子；② 语义分块（Semantic Chunking）——按段落/句子边界切分，保持语义完整；③ 父子文档（Parent Document Retriever）——用小粒度 chunk 检索（精确定位），但返回大粒度父文档（完整上下文）。LangChain 的 `ParentDocumentRetriever` 已内置此模式。

---

## 2. RAG + Agent 结合（RAG-Agent Integration）

> 💡 **为什么需要 RAG + Agent 结合？**

朴素 RAG 的问题是"只要用户提问，我就检索"——这听起来没问题，但实际上很多问题不需要检索（如"你好，今天天气不错吧？"），有些问题需要多步检索才能回答（如"解释 A 概念并对比 B 概念"），还有些情况检索结果不可信需要二次验证。把 RAG 嵌入 Agent 循环，Agent 就能自主决策"什么时候检索、检索什么、检索后要不要再检索一轮"。这就是 Agentic RAG（Agent 驱动的检索增强生成）。

典型场景：你把公司内部 100 份产品文档做了 RAG，用户问"产品 A 和产品 B 的定价策略有什么区别？"朴素 RAG 一次性检索可能只召回到产品 A 的信息，遗漏产品 B。Agentic RAG 会让 Agent 先识别"需要查两个产品的信息"，分两步检索，再对比整合。

### 怎么用

RAG 与 Agent 结合的核心是把"检索能力"封装为 Agent 的一个工具（Tool），让 Agent 在 Reasoning 循环中按需调用。分层递进：

**Level 1：检索即工具（Retrieval as Tool）** — 最简单的方式。把文档检索函数像搜索工具一样注册给 Agent，Agent 在需要时主动调用它获取知识。这一步本质上就是把朴素 RAG 的"自动检索"改成了"Agent 按需检索"。

**Level 2：带有自我判断的检索（Self-RAG）** — 在 Level 1 基础上，Agent 检索到文档后，先判断文档是否相关、是否充分，再决定是直接回答、追加检索、还是坦诚说"我不知道"。Self-RAG 的核心是四个判断标记：① 是否需要检索（Retrieve）；② 检索结果是否相关（IsRel）；③ 检索结果是否支持结论（IsSup）；④ 生成内容是否完整（IsUse）。

**Level 3：纠正性检索增强生成（CRAG — Corrective RAG）** — 这是 Self-RAG 的升级版。CRAG 对检索结果做三分类：正确（Correct）、模糊（Ambiguous）、错误（Incorrect）。正确则直接生成；模糊则追加外部搜索（如网络搜索）补充信息；错误则完全抛弃检索结果，仅用外部搜索。这避免了"把不相关的检索结果硬塞给 LLM 导致幻觉"的问题。

**Level 4：自适应检索增强生成（Adaptive RAG）** — 进一步在检索前做路由（Routing）判断：简单问题不检索（直接答 → 省 token），事实性问题检索知识库，时效性问题走网络搜索。本质上是一个"检索决策路由器"前置在 Agent 循环中。

### 试一试

```python
# Agentic RAG 演示：Retrieval as Tool + Self-RAG 判断
import json

# ---------- 模拟知识库检索 ----------
KNOWLEDGE_BASE = {
    "退货政策": "购买后 7 天内可无理由退货，需保留原包装和发票。",
    "退货流程": "打开App → 我的订单 → 申请退货 → 填写原因 → 拍照上传 → 提交。",
    "运费补贴": "每月前 3 次退货免运费，超出后每单收取 8 元运费。",
}

def retrieve(query, top_k=2):
    """检索工具：从知识库中查找相关内容"""
    results = []
    for key, content in KNOWLEDGE_BASE.items():
        if any(word in query for word in key.split()):
            results.append(content)  # 简单关键词匹配
    return results[:top_k] if results else ["未找到相关内容"]

# ---------- 模拟 LLM 决策 ----------
def llm_decide(context, query, step):
    """
    模拟 Self-RAG 的判断逻辑。
    实际项目中这是真正的 LLM 调用。
    """
    if step == "decide_retrieve":
        # 判断是否需要检索：闲聊不需要，业务问题需要
        need = "退货" in query or "退款" in query or "运费" in query
        return {"action": "retrieve" if need else "skip"}
    elif step == "evaluate":
        # 评估检索结果质量
        if context and context[0] == "未找到相关内容":
            return {"quality": "poor", "action": "web_search"}
        elif context and len(context) >= 1:
            return {"quality": "good", "action": "answer"}
        return {"quality": "poor", "action": "apologize"}

# ---------- Agentic RAG 主循环 ----------
def agentic_rag(query):
    print(f"用户: {query}\n")

    # 步骤①：Agent 决策是否检索
    decision = llm_decide(None, query, "decide_retrieve")
    if decision["action"] == "skip":
        return "你好！有什么可以帮助你的？"
    print(f"  [Agent 决策] 需要检索知识库")

    # 步骤②：执行检索
    context = retrieve(query)
    print(f"  [检索结果] {context}")

    # 步骤③：Self-RAG 评估检索质量
    evaluation = llm_decide(context, query, "evaluate")
    print(f"  [Self-RAG 评估] 质量: {evaluation['quality']}, 决策: {evaluation['action']}")

    if evaluation["action"] == "answer":
        # 基于上下文生成答案
        return f"根据知识库：{context[0]}"
    elif evaluation["action"] == "web_search":
        return "知识库信息不足，已为您联网搜索..."
    else:
        return "抱歉，我暂时无法回答这个问题。"

# ---------- 测试用例 ----------
print("=== 用例1：业务问题（需要检索） ===")
print(f"Agent: {agentic_rag('退货怎么操作？')}\n")
print("=== 用例2：闲聊（跳过检索） ===")
print(f"Agent: {agentic_rag('今天天气不错')}\n")
print("=== 用例3：知识库无匹配（触发补救） ===")
print(f"Agent: {agentic_rag('店铺几点开门？')}")
# 预期输出：
# === 用例1：业务问题（需要检索） ===
# 用户: 退货怎么操作？
#   [Agent 决策] 需要检索知识库
#   [检索结果] ['打开App → 我的订单 → 申请退货 → ...', '购买后 7 天内可无理由退货...']
#   [Self-RAG 评估] 质量: good, 决策: answer
# Agent: 根据知识库：打开App → 我的订单 → 申请退货 → ...
#
# === 用例2：闲聊（跳过检索） ===
# Agent: 你好！有什么可以帮助你的？
#
# === 用例3：知识库无匹配（触发补救） ===
# 用户: 店铺几点开门？
#   [Agent 决策] 需要检索知识库
#   [检索结果] ['未找到相关内容']
#   [Self-RAG 评估] 质量: poor, 决策: apologize
# Agent: 抱歉，我暂时无法回答这个问题。
```

### 常见坑

- **坑 1：所有问题都检索——浪费 token 和延迟** — Agent 不分青红皂白对每个用户消息都调检索工具，闲聊"你好"也检索一次，成本高延迟大。正确做法：在 Agent 的 system prompt 中写清"只有涉及业务知识的问题才需要检索，日常问候直接回复"，或用路由分类器前置过滤。
- **坑 2：检索结果不可信还硬塞给 LLM** — CRAG 要解决的核心问题：不相关的检索文档被 LLM 当作"正确答案"生成幻觉。正确做法：必须加入评估步骤（Self-RAG 的 IsRel 判断），不相关的文档直接抛弃并走补救路径。
- **坑 3：Agent 在多轮对话中反复检索同一内容** — 用户追问"那退货要几天？"时，Agent 可能再次检索退货政策（上轮已经检索过）。正确做法：在 Agent 的 short-term memory 中缓存最近检索结果，新问题先检查缓存是否已覆盖。

### 📖 知识扩展：CRAG 完整流程

CRAG 的完整实现通常包含：① 检索评分器（Retrieval Evaluator），用 LLM 给每条检索结果打分（0-10 分，低于 5 分的抛弃）；② 查询重写器（Query Rewriter），在外部搜索前将原问题改写为更适合搜索引擎的格式；③ 知识精炼（Knowledge Refinement），把内部检索 + 外部搜索的结果合并去重，提取最相关的片段生成最终答案。在生产中，CRAG 通常比基础 Agentic RAG 的幻觉率低 30%-50%。

### 📖 知识扩展：Adaptive RAG 的查询路由器

Adaptive RAG 的"路由"前置决策可以用一个轻量级分类器实现：用 LLM 解析用户意图，输出 `{"route": "no_retrieval" | "knowledge_base" | "web_search"}`。选型上，如果延迟敏感（如用户等待 <200ms），可以用传统分类模型（`scikit-learn` 训练一个小型意图分类器）代替 LLM 做路由，速度提升 10 倍以上。

---

## 横向对比：检索策略 vs RAG-Agent 结合 模式全景

| 维度 | 朴素 RAG | 检索策略优化（混合+重排+查询增强） | Agentic RAG（检索即工具+Self-RAG） | CRAG / Adaptive RAG |
|------|---------|----------------------------------|-----------------------------------|---------------------|
| **检索方式** | 单次向量检索 | 多路检索 + 融合 + 重排 | Agent 按需自主检索 | 检索 + 评估 + 纠正 + 路由 |
| **检索次数** | 1 次 | 1-3 次（多查询） | 动态（0-N 次） | 动态（含回退） |
| **幻觉率** | 中高 | 中 | 中低 | 低 |
| **延迟** | 低 | 中 | 中高 | 高 |
| **实现复杂度** | 低 | 中 | 中 | 高 |
| **适用场景** | 原型、简单 FAQ | 企业内部知识库、文档问答 | 客服系统、研究助手 | 合规问答、医疗/金融等高准确率场景 |

**选型指南**：
- 刚开始做 RAG、文档量小于 1000 篇 → 朴素 RAG + 混合检索即可
- 检索质量不达标、用户反馈"查不到" → 加上重排序 + 多查询检索
- 需要 Agent 自主决策检索时机 → Agentic RAG（检索即工具）
- 对答案准确性有硬性要求（合规/金融/医疗） → CRAG 或 Adaptive RAG

---

## ✅ 你已经学会了什么

- [ ] 我能说出朴素 RAG 的三个核心不足，解释为什么需要检索策略优化
- [ ] 我理解稠密检索（Dense）和稀疏检索（Sparse/BM25）的区别，能解释各自的优势和短板
- [ ] 我能用 RRF 公式实现混合检索，将稠密和稀疏两路结果融合排序
- [ ] 我理解重排序（Re-ranking）的工作流程：粗筛取 top-N → Cross-Encoder 精排取 top-K
- [ ] 我知道查询增强的三种手段：多查询检索、自查询检索、HyDE
- [ ] 我能用代码搭建一个包含稠密检索、BM25、RRF 融合、重排序的完整检索流水线
- [ ] 我理解 Agentic RAG 的核心理念：将检索封装为 Agent 的工具，按需调用
- [ ] 我能解释 Self-RAG 的四个判断标记（Retrieve / IsRel / IsSup / IsUse）各自的含义和作用
- [ ] 我理解 CRAG 的三分类机制（正确/模糊/错误）及其对应的处理策略
- [ ] 我理解 Adaptive RAG 的"路由前置"思想：在检索前先判断该不该检索、走哪条检索路径
- [ ] 我能写出一个包含"决策检索→执行检索→评估质量→生成答案"四步的 Agentic RAG 循环代码
- [ ] 我知道检索策略和 RAG-Agent 结合的横向对比表，能根据实际需求选型
- [ ] 我能识别并避免"所有问题都检索""结果不相关还硬塞给 LLM""反复检索同一内容"等常见坑

---

## 📚 延伸阅读

- 检索策略理论与实践：搜索 "LangChain Retrievers 官方文档"（`EnsembleRetriever`、`MultiQueryRetriever`）；搜索 "LlamaIndex Advanced Retrieval" 了解 `HybridSearch` 和 `Node Postprocessor`
- 重排序模型选型：搜索 "BGE-Reranker-v2"（开源）和 "Cohere Rerank API"（商业）
- Self-RAG 原论文：搜索 "Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection"（Asai et al., 2024）
- CRAG 实现：搜索 "Corrective Retrieval Augmented Generation"（Yan et al., 2024）；LangGraph 官方教程中的 "Corrective RAG Agent"
- Adaptive RAG：搜索 "Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models"（Jeong et al., 2024）
- 实战方向：用 LangGraph 搭建一个完整的 CRAG 流水线——文档检索 + 检索评分 + 查询重写 + 外部搜索回退 + 知识精炼
