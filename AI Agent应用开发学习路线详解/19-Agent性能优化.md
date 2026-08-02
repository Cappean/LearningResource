# Agent 性能优化（Agent Performance Optimization）

> 📌 **适用版本**：Python 3.10+，OpenAI SDK ≥ 1.0，LangChain / LangGraph / AutoGen 等框架通用。本文件的优化策略与具体框架无关，适用于所有 LLM Agent 开发场景。
> 📖 **前置要求**：建议已掌握 Agent 基础开发（Prompt Engineering、API 调用、至少一种 Agent 框架）。若不确定可先看 03-Prompt-Engineering进阶.md、10-LangChain与LangGraph-Agent开发.md

---

Agent 从"能用"到"好用"的关键分水岭是性能。一个每次响应要等 15 秒、每月 API 费用上万的 Agent，用户不会用第二次。本文件从五个维度系统讲解 Agent 性能优化：Prompt 优化（减少 Token 消耗）、缓存策略（避免重复调用）、并行执行（缩短总耗时）、流式输出（改善感知延迟）、成本控制（让预算可控）。每个优化都有具体可量化的效果——读完你会发现，一个优化良好的 Agent 可以比原型版本快 3-5 倍、便宜 40-60%。

---

## 一、Prompt 优化（Prompt Optimization）

### 💡 为什么需要优化 Prompt？

假设你的客服 Agent 每天处理 10,000 条用户咨询。每条请求的 System Prompt 有 500 Token，其中包含"你是一个专业的、负责任的、友好的客服助手，请认真回答用户问题..."这类废话 200 Token。10,000 × 200 Token = 每天浪费 200 万 Token。按 GPT-4o 的输入价格（$2.5/百万 Token），每天多花 $5，每月 $150，一年 $1,800——只为了一些无效的形容词。

Prompt 优化的本质是**用更少的 Token 传达相同（或更好）的指令质量**。有研究表明，系统性 Prompt 压缩可以减少 10-67% 的 Token 消耗而不影响输出质量。在 Agent 场景中，Prompt 优化还需要结合 System Prompt + 上下文管理两个维度。

### 怎么用

**第一层：System Prompt 瘦身——删除"废话 Token"**

```python
# ❌ 优化前：冗余的 System Prompt（约 120 Token）
BAD_SYSTEM_PROMPT = """
你是一个非常优秀的、专业的、值得信赖的客户服务助手。
你的工作是用友好和热情的态度帮助用户解决关于我们产品的问题。
请务必认真对待每一个用户的问题，并且用亲切的语气回应。
最重要的是保证信息的准确性，同时让用户感受到我们的关怀和重视。
"""

# ✅ 优化后：精简但同样有效的 System Prompt（约 45 Token，节省 62%）
GOOD_SYSTEM_PROMPT = """
你是客服助手。规则：
1. 基于提供的政策回答，不编造
2. 无法回答时引导转人工
3. 每次回复 ≤ 3 句
"""

# 验证：两个 Prompt 对同样问题的回答质量对比
from openai import OpenAI
client = OpenAI()

for label, prompt in [("优化前", BAD_SYSTEM_PROMPT), ("优化后", GOOD_SYSTEM_PROMPT)]:
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "退货需要什么条件？"},
        ],
    )
    print(f"[{label}] {resp.choices[0].message.content}")
    # 预期输出：两个版本回复质量接近，但优化后节省了 62% 的 Token
```

**第二层：Few-shot 示例压缩——保留信号，去除噪音**

```python
from openai import OpenAI
client = OpenAI()

# ❌ 冗余的 Few-shot 示例（每个示例约 80 Token）
verbose_examples = [
    {
        "user": "你好，我想问一下我的订单 ORD-001 目前的配送情况是怎么样的？",
        "assistant": "您好！感谢您的咨询。您查询的订单 ORD-001 目前的状态是：已发货，预计在明天送达。"
    },
    {
        "user": "麻烦帮我查一下订单 ORD-002 送到哪里了？我想知道具体的位置。",
        "assistant": "好的，为您查询。订单 ORD-002 目前在深圳中转站，预计后天送达目的地。"
    },
]

# ✅ 压缩后的 Few-shot（每个示例约 30 Token，节省 62%）
compact_examples = [
    {"user": "查 ORD-001 配送", "assistant": "ORD-001：已发货，明天到"},
    {"user": "ORD-002 到哪了", "assistant": "ORD-002：深圳中转，后天到"},
]

print(f"优化前总 Token 估算：{sum(len(e['user']) + len(e['assistant']) for e in verbose_examples)} 字符")
print(f"优化后总 Token 估算：{sum(len(e['user']) + len(e['assistant']) for e in compact_examples)} 字符")
# 预期输出：优化前约 230 字符，优化后约 90 字符，节省约 61%
```

**第三层：动态上下文窗口管理——只传必要的历史**

Agent 在多轮对话中最大的 Token 浪费源是**无差别携带全部对话历史**。需要实现上下文窗口裁剪策略。

```python
from openai import OpenAI
client = OpenAI()

# 上下文裁剪策略：只保留最近的 N 条消息 + System Prompt
def build_optimized_messages(
    system_prompt: str,
    history: list[dict],
    current_input: str,
    max_history_messages: int = 6  # 只保留最近 3 轮对话（一问一答 = 2 条）
) -> list[dict]:
    """构建优化后的消息列表，裁剪旧历史"""
    
    messages = [{"role": "system", "content": system_prompt}]
    
    # 如果历史太长，只取最近 N 条
    recent_history = history[-max_history_messages:] if len(history) > max_history_messages else history
    
    messages.extend(recent_history)
    messages.append({"role": "user", "content": current_input})
    
    return messages


# 模拟 20 轮对话历史
long_history = []
for i in range(20):
    long_history.append({"role": "user", "content": f"第 {i+1} 个问题"})
    long_history.append({"role": "assistant", "content": f"第 {i+1} 个回答"})

# 使用优化后的消息构建
optimized = build_optimized_messages(
    system_prompt="你是客服助手。",
    history=long_history,
    current_input="我的订单到哪了？",
    max_history_messages=6  # 只保留最近 3 轮
)

print(f"完整历史：{len(long_history)} 条消息")
print(f"优化后携带：{len(optimized)} 条消息（含 System + 当前输入）")
# 预期输出：完整历史：40 条消息，优化后携带：8 条消息（节省 80% Token）

# 对于需要保留关键信息的场景，可用 LLM 生成摘要
def summarize_history(history: list[dict]) -> str:
    """用 LLM 对历史对话生成摘要（适合超长对话）"""
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "将以下对话压缩为 1-2 句摘要，保留关键信息。"},
            {"role": "user", "content": str(history[-10:])}  # 对最近 10 条消息摘要
        ],
    )
    return resp.choices[0].message.content

summary = summarize_history(long_history)
print(f"摘要：{summary}")
# 预期输出：摘要概括了 20 轮对话的核心内容，用 1-2 句话代替 40 条消息
```

### 试一试：构建一个 Prompt 优化分析器

```python
import tiktoken
from openai import OpenAI

client = OpenAI()

class PromptOptimizer:
    """Prompt 优化分析器：统计 Token 消耗，给出优化建议"""
    
    def __init__(self, model: str = "gpt-4o"):
        # tiktoken 编码器用于精确计算 Token 数
        self.encoder = tiktoken.encoding_for_model(model)
    
    def count_tokens(self, text: str) -> int:
        """计算文本的 Token 数"""
        return len(self.encoder.encode(text))
    
    def analyze_messages(self, messages: list[dict]) -> dict:
        """分析消息列表的 Token 分布"""
        total = 0
        breakdown = {}
        
        for i, msg in enumerate(messages):
            content = msg.get("content", "")
            tokens = self.count_tokens(content)
            role = msg.get("role", "unknown")
            breakdown[f"{role}[{i}]"] = tokens
            total += tokens
        
        return {
            "total_tokens": total,
            "message_count": len(messages),
            "breakdown": breakdown,
            # 估算费用（GPT-4o 输入 $2.5/百万 Token）
            "estimated_cost_usd": round(total / 1_000_000 * 2.5, 4)
        }
    
    def suggest_optimizations(self, messages: list[dict]) -> list[str]:
        """给出具体的优化建议"""
        analysis = self.analyze_messages(messages)
        suggestions = []
        
        # 建议 1：System Prompt 过长
        system_tokens = self.count_tokens(messages[0]["content"]) if messages else 0
        if system_tokens > 200:
            suggestions.append(
                f"System Prompt 占用 {system_tokens} Token（建议 ≤ 100）。"
                "删去形容词堆砌、冗余的礼貌用语。"
            )
        
        # 建议 2：历史消息过多
        history_count = len([m for m in messages if m["role"] in ("user", "assistant")])
        if history_count > 10:
            suggestions.append(
                f"携带了 {history_count} 条历史消息。"
                "建议用消息摘要代替旧历史，或只保留最近 6 条。"
            )
        
        # 建议 3：总 Token 过高
        if analysis["total_tokens"] > 2000:
            suggestions.append(
                f"单次请求 {analysis['total_tokens']} Token（建议 ≤ 2000）。"
                "考虑拆分复杂任务或使用模型路由。"
            )
        
        if not suggestions:
            suggestions.append("Prompt 已经比较精简，无优化建议。")
        
        return suggestions


# --- 使用示例 ---
optimizer = PromptOptimizer()

# 一个"臃肿"的消息列表
bloated_messages = [
    {"role": "system", "content": "你是一个非常优秀的、专业的、值得信赖的助手，请务必以最高的标准要求自己，认真对待每一个问题，用专业又亲切的语气回答。你的职责是帮助用户解决关于产品的各种疑问，包括但不限于使用方法、故障排查、退换货政策等。"},
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "您好！有什么可以帮您的？"},
    {"role": "user", "content": "产品有问题"},
    {"role": "assistant", "content": "请问具体是什么问题呢？"},
    {"role": "user", "content": "退换货政策是什么？"},
]

analysis = optimizer.analyze_messages(bloated_messages)
print(f"总 Token: {analysis['total_tokens']}")
print(f"估算费用: ${analysis['estimated_cost_usd']}/次")
# 预期输出：总 Token: ~150-200，估算费用: $0.0004/次

print("\n优化建议：")
for s in optimizer.suggest_optimizations(bloated_messages):
    print(f"  • {s}")
# 预期输出：建议压缩 System Prompt 和减少历史消息
```

### ⚠️ 常见坑

- **坑 1：System Prompt 写得太"礼貌"**
  — 原因：很多开发者习惯把对人类的礼貌用语写进 System Prompt，如"非常感谢你的帮助""请一定认真对待"。但 LLM 不需要礼貌——这些词只占用 Token 而不提升输出质量。
  — 正确做法：System Prompt 用祈使句写指令，删掉所有"请""谢谢""务必"等礼貌词。按 Token 预算思维写：每个词都要为输出质量负责，否则就删掉。

- **坑 2：上下文窗口裁剪时丢失关键信息**
  — 原因：简单粗暴地"只保留最近 N 条"会在用户引述很早之前的信息时丢失上下文。例如用户在第 20 轮说"和之前那个问题一样"，Agent 已经忘了"之前那个问题"是什么。
  — 正确做法：裁剪前用轻量 LLM 对旧历史生成摘要（Summarization），保留关键实体和决策。摘要内容追加到 System Prompt 末尾，既能保留上下文又节省 Token。

- **坑 3：盲目压缩 Few-shot 示例导致分类准确率下降**
  — 原因：示例压缩过狠（如输出从 20 字缩到 2 字），模型学不到完整的输出模式，边界情况准确率反而下降。
  — 正确做法：压缩后必须用测试集验证。分类准确率下降超过 3% 就回退。保留"核心信号"：输出标签、关键字段、特殊格式——但删掉解释性文字和凑字数的客套话。

### 进阶说明

**Token 预算注入**：最新研究表明，在 System Prompt 中明确告知模型"本次回复请控制在 50 Token 以内"，模型会显著缩短输出。结合 `max_tokens` 参数做双重限制，前者是"软约束"（模型有意控制），后者是"硬截断"（API 强制停止）。软约束效果更好，因为它不会截断到句子中间。

**模型路由（Model Routing）**：不是所有请求都需要 GPT-4o。简单查询（如"你好""退货政策是什么"）可以用 GPT-4o-mini（便宜 90%）。在 Agent 入口层加一个分类器判断请求复杂度，简单请求路由到小模型，复杂请求才用大模型。这比单纯压缩 Prompt 的节省效果更显著。

---

## 二、缓存策略（Caching Strategy）

### 💡 为什么需要缓存？

假设你的客服 Agent 每天被问"退货政策是什么"500 次。如果没有缓存，Agent 每次都调用 LLM 处理相同的问题——500 次 API 调用 × 每次 $0.005 = 每天 $2.5 的冤枉钱。一年的浪费是 $900。

缓存策略的目标是**识别并复用已有的回答**，避免为相同（或相似）的问题重复支付 API 费用和等待延迟。在 Agent 场景中，缓存分两个层次：精确缓存（完全相同的输入）和语义缓存（意思相近的输入）。研究显示，语义缓存可以再减少 40-60% 的 API 调用。

### 怎么用

**第一层：精确缓存——最简单的 Python 字典缓存**

```python
from openai import OpenAI
import hashlib
from functools import lru_cache

client = OpenAI()

# 精确缓存：完全相同的输入 → 直接返回缓存结果
cache = {}  # 简单的字典缓存

def call_llm_with_cache(system_prompt: str, user_input: str) -> str:
    """带精确缓存的 LLM 调用"""
    
    # 生成缓存键：System Prompt + 用户输入的 hash
    cache_key = hashlib.md5(
        (system_prompt + user_input).encode()
    ).hexdigest()
    
    if cache_key in cache:
        print(f"[缓存命中] 复用已有结果")
        return cache[cache_key]  # 缓存命中，直接返回
    
    # 缓存未命中，调用 LLM
    print(f"[缓存未命中] 调用 LLM...")
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input},
        ],
    )
    result = resp.choices[0].message.content
    
    # 存入缓存
    cache[cache_key] = result
    return result

# 测试：两次相同问题
print(call_llm_with_cache("你是客服助手。", "退货政策是什么？"))
# 预期输出：[缓存未命中] 调用 LLM...（返回退货政策）
print("--- 第二次调用 ---")
print(call_llm_with_cache("你是客服助手。", "退货政策是什么？"))
# 预期输出：[缓存命中] 复用已有结果（直接返回，不调用 API）
```

**第二层：语义缓存——意思相近的问题也复用**

语义缓存使用文本 Embedding 计算语义相似度，相似度超过阈值的视为"同一个问题"。

```python
from openai import OpenAI
import numpy as np

client = OpenAI()

class SemanticCache:
    """语义缓存：用 Embedding 相似度匹配相似问题"""
    
    def __init__(self, similarity_threshold: float = 0.92):
        self.threshold = similarity_threshold  # 相似度阈值（0-1，越高越严格）
        self.cache: list[dict] = []  # 缓存存储：{"embedding": ..., "question": ..., "answer": ...}
    
    def get_embedding(self, text: str) -> list[float]:
        """获取文本的 Embedding 向量"""
        resp = client.embeddings.create(
            model="text-embedding-3-small",  # 性价比最高的 Embedding 模型
            input=text,
        )
        return resp.data[0].embedding
    
    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """计算余弦相似度"""
        a_arr, b_arr = np.array(a), np.array(b)
        return np.dot(a_arr, b_arr) / (np.linalg.norm(a_arr) * np.linalg.norm(b_arr))
    
    def lookup(self, question: str) -> str | None:
        """查找缓存：如果找到相似问题，返回对应的答案"""
        question_embedding = self.get_embedding(question)
        
        best_score = 0
        best_answer = None
        
        for entry in self.cache:
            score = self.cosine_similarity(question_embedding, entry["embedding"])
            if score > best_score and score >= self.threshold:
                best_score = score
                best_answer = entry["answer"]
        
        if best_answer:
            print(f"[语义缓存命中] 相似度 {best_score:.3f}，复用已有答案")
        return best_answer
    
    def store(self, question: str, answer: str):
        """将问答对存入缓存"""
        self.cache.append({
            "embedding": self.get_embedding(question),
            "question": question,
            "answer": answer,
        })
        print(f"[缓存存储] 已存入，当前缓存 {len(self.cache)} 条")


# --- 使用示例 ---
semantic_cache = SemanticCache(similarity_threshold=0.88)

def ask_with_semantic_cache(system: str, question: str) -> str:
    """带语义缓存的 LLM 调用"""
    # 先查缓存
    cached = semantic_cache.lookup(question)
    if cached:
        return cached
    
    # 缓存未命中，调用 LLM
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "system", "content": system}, {"role": "user", "content": question}],
    )
    answer = resp.choices[0].message.content
    
    # 存入缓存
    semantic_cache.store(question, answer)
    return answer

# 测试相似问题的缓存命中
print("=== 第 1 次 ===")
print(ask_with_semantic_cache("你是客服。", "退货政策是什么？"))
# 预期输出：[缓存存储] 已存入

print("\n=== 第 2 次（语义相近但措辞不同）===")
print(ask_with_semantic_cache("你是客服。", "怎么退货？有什么要求吗？"))
# 预期输出：[语义缓存命中] 相似度 0.9xx，复用已有答案

print("\n=== 第 3 次（完全不同的问题）===")
print(ask_with_semantic_cache("你是客服。", "我的订单什么时候发货？"))
# 预期输出：[缓存存储] 已存入（新的问题，缓存未命中）
```

**第三层：分层缓存架构——生产级方案**

```python
import time
from openai import OpenAI

client = OpenAI()

class LayeredCache:
    """分层缓存：内存(L1) + Embedding语义(L2) + 无缓存(L3)"""
    
    def __init__(self):
        # L1：精确缓存（最快，字典查找 O(1)）
        self.exact_cache: dict[str, dict] = {}
        # L2：语义缓存（较慢，需要调用 Embedding API）
        self.semantic_cache = SemanticCache(similarity_threshold=0.92)
        # 统计
        self.stats = {"l1_hits": 0, "l2_hits": 0, "misses": 0}
    
    def get(self, question: str) -> tuple[str | None, str]:
        """
        分层查找缓存
        返回：(答案或None, 命中层级)
        """
        # L1：精确匹配（O(1)，不消耗 API）
        cache_key = hashlib.md5(question.encode()).hexdigest()
        if cache_key in self.exact_cache:
            entry = self.exact_cache[cache_key]
            # 检查是否过期（默认 1 小时过期）
            if time.time() - entry["timestamp"] < 3600:
                self.stats["l1_hits"] += 1
                return entry["answer"], "L1-精确缓存"
            else:
                # 过期删除
                del self.exact_cache[cache_key]
        
        # L2：语义匹配（需调 Embedding API）
        answer = self.semantic_cache.lookup(question)
        if answer:
            self.stats["l2_hits"] += 1
            # 命中的语义缓存也写入 L1，加速后续完全相同的问题
            self.exact_cache[cache_key] = {
                "answer": answer,
                "timestamp": time.time()
            }
            return answer, "L2-语义缓存"
        
        # 缓存全部未命中
        self.stats["misses"] += 1
        return None, "未命中"
    
    def set(self, question: str, answer: str):
        """同时写入两层缓存"""
        cache_key = hashlib.md5(question.encode()).hexdigest()
        # 写入 L1
        self.exact_cache[cache_key] = {"answer": answer, "timestamp": time.time()}
        # 写入 L2
        self.semantic_cache.store(question, answer)
    
    def report(self):
        """输出缓存统计报告"""
        total = self.stats["l1_hits"] + self.stats["l2_hits"] + self.stats["misses"]
        if total == 0:
            return "无调用记录"
        l1_rate = self.stats["l1_hits"] / total * 100
        l2_rate = self.stats["l2_hits"] / total * 100
        hit_rate = l1_rate + l2_rate
        return (
            f"总调用: {total} | "
            f"L1命中率: {l1_rate:.1f}% | "
            f"L2命中率: {l2_rate:.1f}% | "
            f"总命中率: {hit_rate:.1f}% | "
            f"API调用节省: {hit_rate:.0f}%"
        )

# --- 使用示例 ---
layered_cache = LayeredCache()

questions = [
    "退货政策是什么？",
    "退货政策是什么？",    # 完全相同 → L1 命中
    "怎么退货？有哪些要求？", # 语义相近 → L2 命中
    "换货流程是怎样的？",   # 语义相近 → L2 命中
    "我的订单什么时候到？", # 全新问题 → 未命中
]

for q in questions:
    answer, hit_level = layered_cache.get(q)
    if answer:
        print(f"问: {q} → {hit_level}")
    else:
        print(f"问: {q} → {hit_level}，调用 LLM...")
        # 模拟 LLM 调用结果
        layered_cache.set(q, f"这是关于「{q}」的回答")

print(f"\n{layered_cache.report()}")
# 预期输出：总调用: 5 | L1命中率: 20% | L2命中率: 40% | 总命中率: 60% | API调用节省: 60%
```

### ⚠️ 常见坑

- **坑 1：语义缓存阈值设得太低导致答非所问**
  — 原因：相似度阈值设为 0.8 时，"怎么退货"和"怎么发货"可能被判定为相似，因为它们共享大量高维向量中的"物流"相关维度。但这两个问题的答案完全不同。
  — 正确做法：语义缓存的阈值应从 0.95 开始，逐步下调并观察误判率。每次下调阈值后跑一批测试用例，确认没有错误匹配。对于客服等对准确率要求高的场景，阈值不要低于 0.90。

- **坑 2：缓存无限增长导致内存溢出**
  — 原因：简单字典缓存没有淘汰机制，运行一个月后可能存了几万条记录，内存占用几百 MB。
  — 正确做法：实现 LRU（Least Recently Used，最近最少使用）淘汰策略或 TTL（Time To Live，过期时间）。Python 的 `functools.lru_cache` 或 `cachetools.TTLCache` 提供了开箱即用的方案。生产环境用 Redis 等外部缓存更合适。

- **坑 3：忽略缓存失效问题——用户问"现在几点了"返回缓存里的旧时间**
  — 原因：时间敏感的问题（如"现在天气""最新新闻"）不应被缓存。但简单的语义缓存无法区分哪些问题需要实时数据。
  — 正确做法：在缓存键中加入"时效性标记"。对明显有时间依赖的问题（检测关键词：现在、今天、最新、当前），强制跳过缓存直接调 API。或给缓存设短 TTL（1 分钟）以平衡新鲜度和性能。

### 进阶说明

**Prompt Caching（提示词缓存）**：Anthropic Claude 和 Google Gemini 支持服务端 Prompt Caching——如果多个请求共享相同的 System Prompt 前缀，模型服务会自动缓存这部分计算的中间结果（KV Cache，键值缓存），输入价格可降低 90%。使用方式只需要把不变的 System Prompt 放在消息列表最前面，重复调用时自动生效，无需额外代码。

**向量数据库缓存方案**：生产级语义缓存通常用向量数据库（如 Pinecone、Milvus、Chroma）存储 Embedding，而非内存列表。这样既能持久化，又支持高效的近似最近邻搜索（Approximate Nearest Neighbor Search），查询延迟从 O(n) 降到 O(log n)。

---

## 三、并行执行（Parallel Execution）

### 💡 为什么需要并行执行？

假设你的 Agent 在回答问题前需要做三件事：查数据库（1 秒）、搜索网页（2 秒）、调 LLM 分析（3 秒）。如果顺序执行，用户要等 1 + 2 + 3 = 6 秒。但查数据库和搜索网页之间没有依赖关系——完全可以同时进行。并行执行让它们同时启动，总耗时近似于最慢的那个（3 秒），而不是三者之和（6 秒）。在 Agent 场景中，多个独立工具调用、多模型对比、批量处理用户请求等场景，并行化可以带来 2-5 倍的提速。

### 怎么用

**第一层：`asyncio.gather`——同时启动多个独立 API 调用**

```python
import asyncio
import time
from openai import AsyncOpenAI

client = AsyncOpenAI()  # 异步客户端

async def search_database(query: str) -> str:
    """模拟数据库查询（耗时 1 秒）"""
    await asyncio.sleep(1)  # 模拟 I/O 等待
    return f"数据库结果：找到 {query} 的 3 条记录"

async def search_web(query: str) -> str:
    """模拟网页搜索（耗时 2 秒）"""
    await asyncio.sleep(2)
    return f"网页结果：搜索 {query} 返回 15 条结果"

async def analyze_with_llm(query: str) -> str:
    """调用 LLM 分析（耗时 3 秒）"""
    resp = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": f"分析：{query}"}],
    )
    return f"LLM 分析：{resp.choices[0].message.content[:50]}..."

# --- 顺序执行 vs 并行执行对比 ---

async def sequential_execution(query: str):
    """顺序执行：一个接一个"""
    start = time.time()
    
    db_result = await search_database(query)      # 等 1 秒
    web_result = await search_web(query)           # 再等 2 秒
    llm_result = await analyze_with_llm(query)     # 再等 3 秒
    
    elapsed = time.time() - start
    print(f"[顺序执行] 耗时 {elapsed:.1f} 秒")
    # 预期输出：[顺序执行] 耗时 6.0 秒（1+2+3）
    return db_result, web_result, llm_result

async def parallel_execution(query: str):
    """并行执行：同时启动"""
    start = time.time()
    
    # asyncio.gather 同时启动三个协程
    db_result, web_result, llm_result = await asyncio.gather(
        search_database(query),   # 同时开始
        search_web(query),        # 同时开始
        analyze_with_llm(query),  # 同时开始
    )
    
    elapsed = time.time() - start
    print(f"[并行执行] 耗时 {elapsed:.1f} 秒")
    # 预期输出：[并行执行] 耗时 3.0 秒（近似最慢的那个 = LLM 3 秒）
    return db_result, web_result, llm_result

# 运行对比
async def main():
    await sequential_execution("Python 性能优化")
    print("---")
    await parallel_execution("Python 性能优化")

asyncio.run(main())
```

**第二层：控制并发数——用 `Semaphore` 防止触发速率限制**

```python
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI()

# 信号量：限制同时并发的 API 调用数
MAX_CONCURRENT = 5  # 最多同时 5 个请求
semaphore = asyncio.Semaphore(MAX_CONCURRENT)

async def ask_llm_limited(prompt: str, index: int) -> str:
    """带并发限制的 LLM 调用"""
    async with semaphore:  # 获取信号量许可，满 5 个后等待
        print(f"  [{index}] 开始处理：{prompt[:30]}...")
        resp = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
        )
        result = resp.choices[0].message.content[:40]
        print(f"  [{index}] 完成：{result}...")
        return result

async def batch_process_with_limit(prompts: list[str]):
    """批量处理（带并发限制）"""
    start = time.time()
    
    # 创建所有任务
    tasks = [ask_llm_limited(p, i) for i, p in enumerate(prompts)]
    
    # 全部并发执行（但受 Semaphore 限制，最多同时 5 个）
    results = await asyncio.gather(*tasks)
    
    elapsed = time.time() - start
    print(f"\n处理 {len(prompts)} 个请求，耗时 {elapsed:.1f} 秒，" f"并发限制 {MAX_CONCURRENT}")
    return results

# 测试：批量处理 10 个请求
asyncio.run(batch_process_with_limit([
    f"用一句话解释：{topic}" for topic in [
        "Python", "asyncio", "机器学习", "量子计算", "区块链",
        "Docker", "Kubernetes", "REST API", "GraphQL", "WebSocket",
    ]
]))
# 预期输出：10 个请求分成 2 批（5+5）并发执行
# 总耗时远小于串行执行的 10 倍单次耗时
```

**第三层：并行 + 依赖图——有依赖关系的任务调度**

```python
import asyncio
import time

# 模拟三个任务：A 和 B 可并行，C 依赖 A 和 B 的结果
async def task_a():
    await asyncio.sleep(1.5)
    return "A 的结果"

async def task_b(input_data: str):
    await asyncio.sleep(2)
    return f"B 基于「{input_data}」的结果"

async def task_c(result_a: str, result_b: str):
    await asyncio.sleep(1)
    return f"C 综合「{result_a}」和「{result_b}」的结果"

# 有依赖关系的并行调度
async def dependency_aware_execution(user_input: str):
    """根据依赖关系智能并行"""
    start = time.time()
    
    # 阶段 1：A 和 B 没有依赖，可以并行
    result_a, result_b = await asyncio.gather(
        task_a(),
        task_b(user_input),  # B 需要用户原始输入
    )
    print(f"阶段 1 完成（{time.time() - start:.1f}s）：A={result_a}, B={result_b}")
    
    # 阶段 2：C 依赖 A 和 B 的结果，必须在阶段 1 之后执行
    result_c = await task_c(result_a, result_b)
    print(f"阶段 2 完成（{time.time() - start:.1f}s）：C={result_c}")
    
    elapsed = time.time() - start
    print(f"总耗时 {elapsed:.1f} 秒")
    # 预期输出：阶段 1 1.5-2s → 阶段 2 1s → 总耗时约 3s
    # 如果全串行：1.5 + 2 + 1 = 3.5s。节省 0.5s（14%）

asyncio.run(dependency_aware_execution("用户问题"))
```

### 试一试：构建一个并行 Agent 工具调度器

```python
import asyncio
import time
from typing import Any

# 模拟三个独立工具
async def tool_search_kb(query: str) -> str:
    """工具 1：搜索知识库"""
    await asyncio.sleep(1.2)
    return f"知识库结果：{query} 的常见问题有 5 条"

async def tool_check_inventory(product: str) -> str:
    """工具 2：查询库存"""
    await asyncio.sleep(0.8)
    return f"库存结果：{product} 当前有货，库存 256 件"

async def tool_check_price(product: str) -> str:
    """工具 3：查询价格"""
    await asyncio.sleep(0.6)
    return f"价格结果：{product} 当前售价 ¥299，会员价 ¥269"

async def tool_get_user_history(user_id: str) -> str:
    """工具 4：查询用户历史"""
    await asyncio.sleep(0.9)
    return f"用户历史：{user_id} 过去 3 个月购买 8 次，总消费 ¥2,400"


class ParallelToolScheduler:
    """并行工具调度器：自动分析依赖并并行执行"""
    
    async def execute_all(self, inputs: dict[str, Any]) -> dict[str, str]:
        """执行所有工具，自动并行化"""
        start = time.time()
        
        # 分析工具列表（实际场景可基于 Agent 决策动态生成）
        tasks = {}
        
        # 根据用户输入决定需要哪些工具
        if "query" in inputs:
            tasks["knowledge_base"] = tool_search_kb(inputs["query"])
        if "product" in inputs:
            # 库存和价格可并行（两者都只依赖 product，互不依赖）
            tasks["inventory"] = tool_check_inventory(inputs["product"])
            tasks["price"] = tool_check_price(inputs["product"])
        if "user_id" in inputs:
            tasks["user_history"] = tool_get_user_history(inputs["user_id"])
        
        # 构建并行任务列表
        task_names = list(tasks.keys())
        task_coros = list(tasks.values())
        
        # 全部并行执行
        results_list = await asyncio.gather(*task_coros)
        
        # 组装结果
        results = {name: result for name, result in zip(task_names, results_list)}
        elapsed = time.time() - start
        
        print(f"执行了 {len(tasks)} 个工具，并行耗时 {elapsed:.1f} 秒")
        serial_estimate = sum([1.2, 0.8, 0.6, 0.9])  # 如果串行约为 3.5 秒
        print(f"相比串行（约 {serial_estimate:.1f}s）节省了 {serial_estimate - elapsed:.1f} 秒")
        return results

# --- 测试 ---
async def main():
    scheduler = ParallelToolScheduler()
    
    results = await scheduler.execute_all({
        "query": "退货政策",
        "product": "无线耳机 Pro",
        "user_id": "USER-8891",
    })
    
    print("\n各工具结果：")
    for name, result in results.items():
        print(f"  [{name}] {result}")

asyncio.run(main())
# 预期输出：
# 执行了 4 个工具，并行耗时约 1.2 秒（最慢的是 knowledge_base 1.2s）
# 相比串行（约 3.5s）节省了约 2.3 秒
```

### ⚠️ 常见坑

- **坑 1：大量并行请求触发 API 速率限制（Rate Limit）**
  — 原因：OpenAI 等 API 对每分钟/每天的请求数有严格限制。Tier 1 用户的 GPT-4o-mini 限制约为 500 RPM（每分钟请求数）。如果一次性用 `asyncio.gather` 发起 100 个并发请求，会立即触发 429 错误。
  — 正确做法：用 `asyncio.Semaphore` 限制并发数（建议 5-10 个）。或者用 `asyncio.Queue` + Worker 模式，控制消费速率。关键原则：不要让并发数超过 API 速率限制的 1/3，留足余量。

- **坑 2：并行执行中某个协程的异常导致整个 gather 中断**
  — 原因：`asyncio.gather` 默认行为是：如果任一协程抛异常，gather 立即取消所有其他协程并上抛异常。一个工具调用失败会导致整套并行流程崩溃。
  — 正确做法：使用 `asyncio.gather(*tasks, return_exceptions=True)`，让 gather 返回异常对象而非上抛。然后在结果中检查 `isinstance(result, Exception)`，对失败的单独处理。或者用 `asyncio.wait` + `FIRST_EXCEPTION` + 逐个重试。

- **坑 3：把有依赖关系的任务也用 gather 并行**
  — 原因：任务 B 需要任务 A 的结果作为输入，但 A 还没执行完 B 就开始了——B 拿到的是 None 或不完整的数据。
  — 正确做法：把任务按依赖关系分组。互相独立的归为一个 gather，有依赖的串行等待。画依赖图（DAG，有向无环图）可视化分析：入度为 0 的可以并行，有入边的必须等上游完成。

### 进阶说明

**`asyncio.TaskGroup`（Python 3.11+）**：比 `gather` 更安全的并行管理方式。如果某个任务失败，TaskGroup 会自动取消所有其他任务，并提供结构化的异常组。适合对可靠性要求高的场景。

**分布式并行**：当单个进程无法满足并发需求时，用消息队列（Redis、RabbitMQ）分发任务到多个 Worker 进程/机器，每个 Worker 独立调用 API——这是真正的水平扩展。但会增加架构复杂度，仅在高并发生产场景才需要。

---

## 四、流式输出（Streaming Output）

### 💡 为什么需要流式输出？

假设你的 Agent 要生成一篇 2000 字的分析报告，LLM 需要 10 秒才能生成完毕。如果等全部生成完才返回，用户盯着白屏 10 秒以为系统卡死了。流式输出的核心价值是**改善感知延迟**（Perceived Latency）而非实际的生成速度——首个 Token 在 0.5 秒内就开始返回，用户看到内容在"逐字输出"，主观感受快得多。研究显示，即使总耗时相同，流式输出让用户觉得"快了 30-50%"。

### 怎么用

**第一层：OpenAI SDK 最简流式调用**

```python
from openai import OpenAI

client = OpenAI()

# 最简流式调用：设 stream=True
stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "用三句话介绍 Python 的优点"}],
    stream=True,  # 开启流式输出
)

# 逐 Token 接收并打印
for chunk in stream:
    if chunk.choices[0].delta.content is not None:
        print(chunk.choices[0].delta.content, end="", flush=True)
# 预期输出：Python 是一门...（逐字出现，而不是等 3 秒后一次性显示）
# 注意：delta.content 可能是 None（如第一个 chunk 只有 role 信息）
```

**第二层：异步流式——配合 Agent 框架使用**

```python
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI()

async def stream_agent_response(system_prompt: str, user_input: str):
    """Agent 流式输出：逐步返回 Token"""
    
    stream = await client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input},
        ],
        stream=True,
    )
    
    full_response = ""
    
    async for chunk in stream:
        delta = chunk.choices[0].delta
        
        if delta.content:
            full_response += delta.content
            # 实时打印（生产环境中发给 WebSocket/SSE）
            print(delta.content, end="", flush=True)
        
        # 可检测特殊标记并做出反应
        if "[TOOL:" in full_response:
            print("\n[检测到工具调用，暂停流式...]")
            # 实际场景中这里可以中断流式、执行工具、再继续
    
    print()  # 换行
    return full_response

# 运行
asyncio.run(stream_agent_response(
    "你是技术顾问。",
    "Python 和 JavaScript 各有什么优缺点？"
))
# 预期输出：字符逐个出现，约 0.5 秒后就开始显示内容
```

**第三层：流式 + 工具调用混合——Agent 的复杂响应处理**

```python
import asyncio
import json
from openai import AsyncOpenAI

client = AsyncOpenAI()

async def streaming_agent_with_tools(user_input: str):
    """带工具调用的流式 Agent：在流中检测 tool_calls 并处理"""
    
    # 定义工具
    tools = [{
        "type": "function",
        "function": {
            "name": "search_product",
            "description": "搜索商品信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"}
                },
                "required": ["query"]
            }
        }
    }]
    
    # 第一段：流式检测是否需要工具调用
    stream = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "你是购物助手。先搜索商品再回答。"},
            {"role": "user", "content": user_input},
        ],
        tools=tools,
        stream=True,
    )
    
    # 收集流式响应
    tool_calls = []
    content_parts = []
    
    async for chunk in stream:
        delta = chunk.choices[0].delta
        
        # 收集文本内容
        if delta.content:
            content_parts.append(delta.content)
            print(delta.content, end="", flush=True)
        
        # 收集工具调用信息
        if delta.tool_calls:
            for tc in delta.tool_calls:
                # 流式返回的 tool_calls 可能分多个 chunk
                while len(tool_calls) <= tc.index:
                    tool_calls.append({"id": "", "function": {"name": "", "arguments": ""}})
                if tc.id:
                    tool_calls[tc.index]["id"] = tc.id
                if tc.function:
                    if tc.function.name:
                        tool_calls[tc.index]["function"]["name"] = tc.function.name
                    if tc.function.arguments:
                        tool_calls[tc.index]["function"]["arguments"] += tc.function.arguments
    
    print()  # 换行
    
    # 如果 LLM 决定调用工具
    if tool_calls:
        print(f"\n[执行工具调用] {tool_calls[0]['function']['name']}")
        # 执行工具（模拟）
        args = json.loads(tool_calls[0]["function"]["arguments"])
        tool_result = f"搜索「{args['query']}」结果：手机 ¥2999，耳机 ¥699"
        print(f"[工具结果] {tool_result}")
        
        # 第二阶段：用工具结果流式生成最终回答
        print("\n[最终回答] ", end="")
        final_stream = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "基于工具结果回答。"},
                {"role": "user", "content": user_input},
                {"role": "assistant", "content": None, "tool_calls": tool_calls},
                {"role": "tool", "tool_call_id": tool_calls[0]["id"], "content": tool_result},
            ],
            stream=True,
        )
        
        async for chunk in final_stream:
            if chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)

# 运行
asyncio.run(streaming_agent_with_tools("推荐一款 3000 元以内的手机"))
# 预期输出：先流式显示工具调用准备 → 显示工具结果 → 流式显示最终推荐
```

### 试一试：构建 SSE（Server-Sent Events）流式 API 端点

```python
# 文件：streaming_api.py
# 这是一个完整的 FastAPI 流式 API 端点示例
# 安装依赖：pip install fastapi uvicorn sse-starlette openai

import asyncio
import json
from openai import AsyncOpenAI
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

client = AsyncOpenAI()
app = FastAPI()

async def event_generator(user_input: str):
    """
    SSE 事件生成器：每个 Token 作为一个 SSE 事件发送
    前端用 EventSource API 订阅事件流
    """
    stream = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "你是客服助手，用中文回答。"},
            {"role": "user", "content": user_input},
        ],
        stream=True,
    )
    
    chunk_count = 0
    async for chunk in stream:
        delta = chunk.choices[0].delta
        
        if delta.content:
            chunk_count += 1
            # 发送 SSE 事件给前端
            yield {
                "event": "token",                    # 事件类型
                "id": chunk_count,                   # 事件 ID
                "data": json.dumps({                 # 事件数据（JSON）
                    "content": delta.content,
                    "index": chunk_count,
                }, ensure_ascii=False),
            }
    
    # 发送完成事件
    yield {
        "event": "done",
        "data": json.dumps({"total_chunks": chunk_count}),
    }

@app.get("/chat/stream")
async def chat_stream(q: str = ""):
    """流式聊天 API 端点：GET /chat/stream?q=你的问题"""
    return EventSourceResponse(event_generator(q))

# 启动方式：uvicorn streaming_api:app --reload
# 前端 JavaScript 调用示例：
# const eventSource = new EventSource("/chat/stream?q=退货政策");
# eventSource.addEventListener("token", (e) => {
#     const { content } = JSON.parse(e.data);
#     document.getElementById("output").innerText += content;
# });
# eventSource.addEventListener("done", () => eventSource.close());

print("启动 FastAPI 服务器：uvicorn streaming_api:app --reload")
# 预期：访问 /chat/stream?q=你好 会逐字流式返回内容
```

### ⚠️ 常见坑

- **坑 1：忘记处理 `delta.content` 为 None 的情况**
  — 原因：流式响应的第一个 chunk 通常只有 `role: "assistant"` 而 `content` 为 None，或者某些 chunk 的 `delta` 中 `content` 为空但 `tool_calls` 有值。
  — 正确做法：每次处理 delta 前都检查 `if delta.content is not None:`（用 `is not None` 而非 `if delta.content`，因为空字符串 `""` 是合法的 content 值但在 `if` 中为 falsy）。

- **坑 2：流式输出未用 `flush=True` 导致前端感知不到"流式"**
  — 原因：Python 的 `print` 和许多 Web 框架默认缓冲输出，导致多个 chunk 被合并后一次性发送——用户还是得等全部生成完才看到。
  — 正确做法：`print(..., flush=True)` 或在 Web 框架中显式调用 `response.flush()`。FastAPI 的 StreamingResponse 默认不缓冲，但自定义中间件可能引入缓冲。用 SSE（Server-Sent Events）协议可以避免缓冲问题。

- **坑 3：流式 + 工具调用时 tool_calls 参数跨 chunk 拼接错误**
  — 原因：流式返回的工具调用参数（特别是 `arguments`）是分多个 chunk 逐步返回的，直接赋值会覆盖而非追加。
  — 正确做法：维护一个工具调用列表，对每个 chunk 中的 `tool_calls` 用 `tc.index` 索引定位，对 `arguments` 做字符串累加（`+=`）。完整代码见上方"第三层"的示例。

### 进阶说明

**SSE vs WebSocket 选型**：流式输出大多用 SSE（单向：服务端 → 客户端）就够了，因为用户不需要向 Agent 发送大量实时数据。WebSocket 适合需要双向实时通信的场景（如用户在 Agent 生成过程中发"停"或"换个方向"）。SSE 比 WebSocket 更轻量，浏览器原生支持 `EventSource` API 无需额外库。

**流式并发**：多个流式请求可以同时进行——每个请求的 `async for chunk in stream` 是独立的协程，互不阻塞。这在 Web 服务中自动生效：每个 HTTP 连接对应一个协程，FastAPI/Starlette 框架自动处理协程调度。

---

## 五、成本控制（Cost Control）

### 💡 为什么需要成本控制？

Agent 的成本很容易失控。一个看似无害的"多 Agent 群聊"可能在单次对话中产生 30+ 次 LLM 调用；一个忘记设置 `max_turns` 的 Agent 可能陷入无限循环；一个追求完美的开发者可能所有请求都用 GPT-4o 而非 mini。真实案例：某团队的测试阶段 Agent 在周末跑了 $800 的 API 费用，原因是忘记限制递归深度。

成本控制的核心不是"少花钱"而是"花得明白"——知道每一分钱花在了哪个环节，设置预算上限防止失控，选择性价比最高的模型配置。

### 怎么用

**第一层：Token 用量追踪——知道钱花在哪**

```python
from openai import OpenAI
from dataclasses import dataclass, field
import time

client = OpenAI()

@dataclass
class CostTracker:
    """成本追踪器：记录每次 API 调用的 Token 消耗和费用"""
    
    records: list[dict] = field(default_factory=list)
    
    # 价格表（美元/百万 Token，2025 年参考价）
    PRICING = {
        "gpt-4o": {"input": 2.50, "output": 10.00},
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
        "gpt-4": {"input": 30.00, "output": 60.00},
    }
    
    def track(self, model: str, usage):
        """记录一次调用的 Token 消耗和费用"""
        pricing = self.PRICING.get(model, {"input": 0, "output": 0})
        
        input_tokens = usage.prompt_tokens
        output_tokens = usage.completion_tokens
        
        input_cost = input_tokens / 1_000_000 * pricing["input"]
        output_cost = output_tokens / 1_000_000 * pricing["output"]
        total_cost = input_cost + output_cost
        
        record = {
            "time": time.strftime("%H:%M:%S"),
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": round(total_cost, 6),
        }
        self.records.append(record)
        return record
    
    def report(self):
        """输出成本报告"""
        if not self.records:
            return "无调用记录"
        
        total_input = sum(r["input_tokens"] for r in self.records)
        total_output = sum(r["output_tokens"] for r in self.records)
        total_cost = sum(r["cost"] for r in self.records)
        
        return (
            f"调用次数: {len(self.records)} | "
            f"输入 Token: {total_input:,} | "
            f"输出 Token: {total_output:,} | "
            f"总费用: ${total_cost:.4f}"
        )

# --- 使用示例 ---
tracker = CostTracker()

questions = [
    ("gpt-4o-mini", "你好"),
    ("gpt-4o-mini", "Python 是什么？"),
    ("gpt-4o", "详细分析微服务架构的优缺点"),
]

for model, q in questions:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": q}],
    )
    record = tracker.track(model, resp.usage)
    print(f"[{record['time']}] {model}: {record['input_tokens']}+{record['output_tokens']} Token = ${record['cost']:.6f}")

print(f"\n{tracker.report()}")
# 预期输出：
# [时间] gpt-4o-mini: 10+15 Token = $0.000011
# [时间] gpt-4o-mini: 12+40 Token = $0.000026
# [时间] gpt-4o: 15+200 Token = $0.002038
# 
# 调用次数: 3 | 输入 Token: 37 | 输出 Token: 255 | 总费用: $0.0021
```

**第二层：模型分级路由——用便宜模型处理简单任务**

```python
from openai import OpenAI
import re

client = OpenAI()

class ModelRouter:
    """模型路由：根据问题复杂度自动选择模型"""
    
    def classify_complexity(self, user_input: str) -> str:
        """简单规则判断问题复杂度"""
        
        # 简单指标：问题很短、是问候、没有专业术语
        if len(user_input) < 10:
            return "simple"
        if any(word in user_input for word in ["你好", "谢谢", "再见", "帮助"]):
            return "simple"
        
        # 复杂指标：长问题、包含分析/比较要求
        if len(user_input) > 100:
            return "complex"
        if any(word in user_input for word in ["分析", "比较", "原因", "为什么", "区别"]):
            return "complex"
        
        # 默认中等
        return "medium"
    
    def route(self, user_input: str) -> str:
        """路由决策"""
        complexity = self.classify_complexity(user_input)
        
        routing = {
            "simple": "gpt-4o-mini",    # 简单问题用小模型（便宜 94%）
            "medium": "gpt-4o-mini",    # 中等问题也用小模型（够用）
            "complex": "gpt-4o",        # 复杂问题用大模型
        }
        return routing[complexity]

# --- 使用示例 ---
router = ModelRouter()

test_queries = [
    "你好",
    "退货政策是什么？",
    "详细分析一下微服务架构和单体架构在可扩展性、维护成本、部署复杂度三个维度的区别，并给出选型建议。",
]

for q in test_queries:
    model = router.route(q)
    complexity = router.classify_complexity(q)
    
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": q}],
    )
    
    input_cost = resp.usage.prompt_tokens / 1_000_000 * (0.15 if "mini" in model else 2.50)
    output_cost = resp.usage.completion_tokens / 1_000_000 * (0.60 if "mini" in model else 10.00)
    
    print(f"[{complexity}] → {model} | 费用 ${input_cost + output_cost:.6f} | {q[:40]}...")
# 预期输出：
# [simple] → gpt-4o-mini | 费用 $0.0000xx | 你好
# [medium] → gpt-4o-mini | 费用 $0.0000xx | 退货政策是什么？...
# [complex] → gpt-4o | 费用 $0.00xxx | 详细分析一下微服务架构...
```

**第三层：预算上限控制——防止费用失控**

```python
from openai import OpenAI
from dataclasses import dataclass
import time

client = OpenAI()

@dataclass
class BudgetController:
    """预算控制器：限制每日/每月 API 费用上限"""
    
    daily_budget: float       # 每日预算（美元）
    monthly_budget: float     # 每月预算（美元）
    
    daily_spent: float = 0.0   # 今日已花费
    monthly_spent: float = 0.0 # 本月已花费
    last_reset_day: str = ""   # 上次重置日期
    
    def _check_reset(self):
        """检查是否需要重置每日计数器"""
        today = time.strftime("%Y-%m-%d")
        if today != self.last_reset_day:
            self.daily_spent = 0.0
            self.last_reset_day = today
    
    def can_call(self, estimated_cost: float = 0.001) -> tuple[bool, str]:
        """检查是否还有预算"""
        self._check_reset()
        
        if self.daily_spent >= self.daily_budget:
            return False, f"日预算已用完（${self.daily_spent:.2f}/${self.daily_budget:.2f}）"
        if self.monthly_spent >= self.monthly_budget:
            return False, f"月预算已用完（${self.monthly_spent:.2f}/${self.monthly_budget:.2f}）"
        
        return True, "预算充足"
    
    def record(self, model: str, input_tokens: int, output_tokens: int):
        """记录一次调用的费用"""
        pricing = {"gpt-4o": (2.50, 10.00), "gpt-4o-mini": (0.15, 0.60)}
        input_price, output_price = pricing.get(model, (0, 0))
        
        cost = (
            input_tokens / 1_000_000 * input_price +
            output_tokens / 1_000_000 * output_price
        )
        self.daily_spent += cost
        self.monthly_spent += cost
        return cost


# --- 使用示例 ---
budget = BudgetController(daily_budget=0.50, monthly_budget=10.00)

def safe_llm_call(prompt: str, model: str = "gpt-4o-mini") -> str | None:
    """带预算检查的安全 LLM 调用"""
    
    can_call, reason = budget.can_call()
    if not can_call:
        print(f"[预算阻止] {reason}")
        return f"服务暂时不可用：{reason}"
    
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    
    cost = budget.record(model, resp.usage.prompt_tokens, resp.usage.completion_tokens)
    
    print(f"[调用] {model} | 费用 ${cost:.6f} | "
          f"今日: ${budget.daily_spent:.4f}/{budget.daily_budget:.2f} | "
          f"本月: ${budget.monthly_spent:.4f}/{budget.monthly_budget:.2f}")
    
    return resp.choices[0].message.content

# 测试正常调用
print(safe_llm_call("用一句话介绍 Python")[:50])
# 预期输出：[调用] gpt-4o-mini | 费用 $0.0000xx | 今日: $0.00xx/0.50 ...
```

### 试一试：构建完整的成本监控仪表板

```python
from openai import OpenAI
from dataclasses import dataclass, field
from collections import defaultdict
import time

client = OpenAI()

@dataclass
class CostDashboard:
    """Agent 成本监控仪表板"""
    
    records: list[dict] = field(default_factory=list)
    
    def log_call(self, agent_name: str, model: str, usage, purpose: str = ""):
        """记录一次 Agent 调用"""
        pricing = {
            "gpt-4o": (2.50, 10.00),
            "gpt-4o-mini": (0.15, 0.60),
            "gpt-4": (30.00, 60.00),
        }
        ip, op = pricing.get(model, (0, 0))
        cost = (
            usage.prompt_tokens / 1_000_000 * ip +
            usage.completion_tokens / 1_000_000 * op
        )
        
        self.records.append({
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "agent": agent_name,
            "model": model,
            "purpose": purpose,
            "input_tokens": usage.prompt_tokens,
            "output_tokens": usage.completion_tokens,
            "cost": cost,
        })
    
    def report(self) -> str:
        """生成成本分析报告"""
        if not self.records:
            return "无调用记录"
        
        total_cost = sum(r["cost"] for r in self.records)
        total_tokens = sum(r["input_tokens"] + r["output_tokens"] for r in self.records)
        total_calls = len(self.records)
        
        # 按 Agent 分组统计
        by_agent = defaultdict(lambda: {"cost": 0, "calls": 0})
        for r in self.records:
            by_agent[r["agent"]]["cost"] += r["cost"]
            by_agent[r["agent"]]["calls"] += 1
        
        # 按模型分组统计
        by_model = defaultdict(lambda: {"cost": 0, "calls": 0})
        for r in self.records:
            by_model[r["model"]]["cost"] += r["cost"]
            by_model[r["model"]]["calls"] += 1
        
        # 生成报告
        report = [
            "=" * 50,
            "         Agent 成本监控报告",
            "=" * 50,
            f"总调用次数：{total_calls}",
            f"总 Token：{total_tokens:,}",
            f"总费用：${total_cost:.4f}",
            f"平均每次费用：${total_cost/total_calls:.6f}",
            "",
            "--- 按 Agent 分组 ---",
        ]
        
        for agent, stats in sorted(by_agent.items(), key=lambda x: x[1]["cost"], reverse=True):
            pct = stats["cost"] / total_cost * 100
            report.append(
                f"  {agent}: ${stats['cost']:.4f} ({pct:.1f}%) | "
                f"{stats['calls']} 次调用"
            )
        
        report.append("\n--- 按模型分组 ---")
        for model, stats in sorted(by_model.items(), key=lambda x: x[1]["cost"], reverse=True):
            pct = stats["cost"] / total_cost * 100
            report.append(
                f"  {model}: ${stats['cost']:.4f} ({pct:.1f}%) | "
                f"{stats['calls']} 次调用"
            )
        
        report.append("=" * 50)
        return "\n".join(report)

# --- 模拟一个多 Agent 系统的成本追踪 ---
dashboard = CostDashboard()

# 模拟各种 Agent 调用
agents_calls = [
    ("客服Agent", "gpt-4o-mini", "用户咨询"),
    ("客服Agent", "gpt-4o-mini", "用户咨询"),
    ("客服Agent", "gpt-4o-mini", "用户咨询"),
    ("分析Agent", "gpt-4o", "复杂问题分析"),
    ("审核Agent", "gpt-4o-mini", "内容审核"),
    ("审核Agent", "gpt-4o-mini", "内容审核"),
    ("分析Agent", "gpt-4o", "数据分析"),
    ("客服Agent", "gpt-4o-mini", "用户咨询"),
]

for agent, model, purpose in agents_calls:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": f"[{purpose}] 示例输入"}],
    )
    dashboard.log_call(agent, model, resp.usage, purpose)

print(dashboard.report())
# 预期输出：按 Agent 和模型分组的费用统计报告
# 客服Agent 调用次数最多但费用低（用 mini），分析Agent 调用少但费用高（用 4o）
```

### ⚠️ 常见坑

- **坑 1：只看 Token 价格，忽略"每百万 Token"这个单位**
  — 原因：GPT-4o-mini 的输入价格是 $0.15/百万 Token，看起来微不足道。但 100 万 Token 约等于 75 万字——你一天的用量可能远超这个数。日处理 1000 万 Token 时，mini 每天也是 $1.5 的费用。
  — 正确做法：永远用实际用量估算而非凭直觉。公式：每日 Token 量 ÷ 1,000,000 × 单价 = 实际日费用。部署前做一个公式计算，而不是"mini 很便宜随便用"。

- **坑 2：Agent 循环中的 Token 消耗被忽视**
  — 原因：Agent 的 ReAct 循环每轮都重新把全部对话历史 + 工具结果发给 LLM。3 轮循环后输入 Token 可能翻倍。群聊 Agent 每多一个参与者、多一轮发言，Token 都呈线性增长。
  — 正确做法：设置 `max_turns`（和 LangGraph 的 `recursion_limit`）硬限制循环次数。监控 Agent 的实际轮次分布，如果平均轮次 > 5，说明 Agent 效率低需要优化 Prompt 或工具设计。

- **坑 3：生产环境没有设置硬预算上限**
  — 原因：开发阶段每次调用的费用微乎其微（几分钱），所以容易忽视预算控制。但生产上线后，Bug 或恶意用户可能导致 Agent 被反复调用，费用指数级增长。
  — 正确做法：在 API 层面设置 Usage Limit（OpenAI 后台可以设）；在应用层实现 BudgetController（如上方代码）；设告警阈值（如"单日费用超过 $5 自动暂停并通知管理员"）。

### 进阶说明

**Batch API（批量 API）**：OpenAI 提供了异步批处理 API（Batch API），将多个请求打包提交，24 小时内返回结果，费用是实时 API 的 50%。适合非实时场景（如离线数据标注、批量内容生成）。不适合用户实时交互。

**成本优化组合拳**：单项优化效果有限，组合使用可以叠加。例如：Prompt 压缩（-15%）+ 语义缓存（-40%）+ 模型路由（-30%）+ 上下文裁剪（-20%）+ Batch API（-50%）。综合可节省 70-85% 的成本。关键是从最便宜的实施（Prompt 压缩、缓存）开始，逐步叠加。

**成本优化方案选型指南**：

| 优化手段 | 成本节省 | 实现难度 | 适用场景 |
|---------|---------|---------|----------|
| Prompt 压缩 | 10-30% | 低 | 所有场景 |
| 精确缓存 | 10-20% | 低 | FAQ、查询重复率高的场景 |
| 语义缓存 | 30-50% | 中 | 客服、知识问答 |
| 模型路由 | 40-70% | 中 | 有简单和复杂查询混合的场景 |
| 上下文裁剪 | 15-40% | 低 | 多轮对话 Agent |
| 并行执行 | 0%（提速度不省成本） | 中 | I/O 密集型 Agent |
| Batch API | 50% | 低 | 离线批处理场景 |
| 流式输出 | 0%（改善体验不省成本） | 低 | 所有面向用户的场景 |

---

## ✅ 你已经学会了什么

- [ ] 我理解 Prompt 优化的三个层次：System Prompt 瘦身、Few-shot 压缩、上下文窗口管理
- [ ] 我能用 tiktoken 精确计算 Prompt 的 Token 消耗，并给出优化建议
- [ ] 我知道 Prompt 优化的三个常见坑：System Prompt 太礼貌、裁剪丢上下文、压缩影响准确率
- [ ] 我能实现精确缓存（字典 hash）和语义缓存（Embedding + 余弦相似度）
- [ ] 我能构建分层缓存架构（L1 精确 + L2 语义），并输出缓存统计报告
- [ ] 我知道缓存的三个常见坑：阈值过低、缓存无限增长、忘记失效时间敏感数据
- [ ] 我能用 `asyncio.gather` 并行执行多个独立的 API 调用
- [ ] 我能用 `asyncio.Semaphore` 控制并发数避免触发 API 速率限制
- [ ] 我能分析任务的依赖关系，画出 DAG，正确组织并行 + 串行执行
- [ ] 我知道并行执行的三个常见坑：触发限流、异常崩溃、错误并行了有依赖的任务
- [ ] 我能用 `stream=True` 实现 LLM 流式输出，理解 `delta.content` 的处理方式
- [ ] 我能结合流式输出和工具调用（tool_calls）处理 Agent 的复杂响应
- [ ] 我能用 FastAPI + SSE 构建流式 API 端点
- [ ] 我知道流式输出的三个常见坑：None 处理、flush 缺失、tool_calls 拼接错误
- [ ] 我能实现 Token 用量追踪和成本监控仪表板
- [ ] 我能实现模型分级路由（简单请求用 mini，复杂请求用 4o）
- [ ] 我能实现预算上限控制，防止费用失控
- [ ] 我知道成本控制的三个常见坑：忽视 Token 单位、忽略循环消耗、没设硬预算上限
- [ ] 我理解 8 种优化手段的适用场景和组合策略

---

## 📚 延伸阅读

- **Prompt 优化进阶**：搜索 "Token-budget-aware reasoning" 了解在 Prompt 中注入 Token 预算的学术研究；搜索 "DSPy prompt optimization" 了解自动优化 Prompt 的框架
- **缓存方案**：搜索 "Redis semantic caching" 了解生产级缓存实现；搜索 "Anthropic Prompt Caching" 了解服务端 KV Cache 的具体用法
- **并行执行**：搜索 "asyncio TaskGroup" 了解 Python 3.11+ 的结构化并发；搜索 "Temporal.io" 了解分布式工作流编排
- **流式输出**：搜索 "Server-Sent Events vs WebSocket" 了解两种流式协议的详细对比；搜索 "LangGraph streaming" 了解 LangGraph 的流式输出机制
- **成本控制**：搜索 "OpenAI Usage Dashboard" 了解 API 后台的用量监控；搜索 "Helicone" 了解第三方的 LLM 成本追踪平台
- **实战方向**：为现有 Agent 做一次完整的成本审计和优化；用 LangChain Callback 实现自动化的 Token 追踪
