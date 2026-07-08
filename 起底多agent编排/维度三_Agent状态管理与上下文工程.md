# 维度三：Agent状态管理与上下文工程 —— 它们怎么"记住"

> **前置依赖：** 本文假设读者已理解维度一的核心概念（六大架构模式）和维度二的通信机制（三层通信模型、消息格式、会话管理）。多Agent系统在通信过程中需要管理大量的状态——对话历史、任务进度、知识积累、系统元信息。本维度系统性地拆解状态管理的四个层次和上下文窗口的工程实践。

---

# 条目1：Agent状态的四层模型

## 1.1 分类的理论参照

本四层分类综合了以下经典参照：

| 状态层次 | 理论参照 | 核心思想 |
|---------|---------|---------|
| **会话状态 + 任务状态** | **Harel状态图**（D. Harel, 1987）+ **BPMN流程实例** | Agent的行为是一系列状态迁移；任务状态流转遵循BPMN的流程实例生命周期（创建→活动→挂起→完成/终止） |
| **知识状态** | **MANN**（Memory-Augmented Neural Networks, Graves et al., 2014）+ **RAG范式**（Lewis et al., 2020） | Agent的知识不是静态的——需要外部记忆增强；知识状态是Agent对世界的动态认知快照 |
| **元状态** | **AWS Well-Architected Framework Pillar 5**（卓越运营，2024） | 任何生产系统都需要可观测性；Agent的日志、指标、追踪（traces）构成自我知识 |

## 1.2 四层模型

```
┌─────────────────────────────────────────────────────────────────┐
│  元状态（Meta State）                    存储：Prometheus / OTEL  │
│  Agent的自我知识：运行指标、日志、追踪、健康状态                  │
│  生命周期：永久（全生命周期监控）                                │
│  一致性：最终一致性                                              │
├─────────────────────────────────────────────────────────────────┤
│  知识状态（Knowledge State）              存储：向量DB / 知识图谱 │
│  Agent对世界的认知：事实、概念、规则、用户偏好                    │
│  生命周期：长期（跨会话持久化）                                  │
│  一致性：最终一致性 + 版本管理                                   │
├─────────────────────────────────────────────────────────────────┤
│  任务状态（Task State）                   存储：数据库 / checkpoint │
│  Agent正在执行的任务：进度、中间结果、待处理项                    │
│  生命周期：中期（1小时到数天）                                   │
│  一致性：强一致性（任务状态不一致会导致重复执行或遗漏）           │
├─────────────────────────────────────────────────────────────────┤
│  会话状态（Session State）                存储：上下文窗口 / Redis │
│  Agent当前对话的临时状态：对话历史、工具调用结果、实时上下文      │
│  生命周期：短期（1分钟到1小时）                                   │
│  一致性：Agent间最终一致性                                       │
└─────────────────────────────────────────────────────────────────┘
```

## 1.3 各框架对四层状态的支持度

| 框架 | 会话状态 | 任务状态 | 知识状态 | 元状态 |
|------|---------|---------|---------|--------|
| **LangGraph** | StateGraph State + Checkpointer | Checkpointer持久化任务进度 | 可外接向量库（LangChain集成） | LangSmith tracing |
| **CrewAI** | Crew上下文（process驱动） | Task序列（无内置持久化） | 无内置（需自建向量库） | 依赖LangSmith/自建 |
| **AutoGen** | ChatMessage history（内存） | save_state/load_state | TeachableAgent（内置知识积累） | 无内置（需自定义日志） |
| **OpenAI Swarm** | Context Variables（内存） | 无（无内置持久化） | 无 | 无 |
| **Google A2A** | 无（协议级，不定义会话） | Task状态机（核心概念） | 无（协议不定义知识层） | 需实现方自建 |

**来源标注：** Harel, "Statecharts: A Visual Formalism for Complex Systems", Science of Computer Programming (1987)；OMG, "BPMN 2.0 Specification" (2011)；Graves et al., "Neural Turing Machines" (arXiv:1410.5401, 2014)；Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks" (NeurIPS, 2020)；AWS, "Well-Architected Framework — Pillar 5: Operational Excellence" (2024)。

---

# 条目2：上下文窗口工程 —— 策略层

> **交叉引用：** 典型的Token预算分配比例见条目6的SVG可视化。

## 2.1 上下文窗口：最贵且最稀缺的资源

在LLM Agent系统中，上下文窗口（Context Window）是仅次于模型推理能力的第二大瓶颈。原因：

| 维度 | 影响 |
|------|------|
| **成本** | 每1K input tokens的API价格 × 上下文长度 → 长上下文的LLM调用成本可能数倍于短上下文 |
| **延迟** | 上下文越长 → 自注意力计算量O(n²)增长 → 响应延迟线性上升 |
| **准确性** | "Lost in the Middle"效应（Liu et al., 2023）——LLM更关注开头和结尾，中间信息容易被忽略 |
| **Agent数量** | 多Agent系统中，每个Agent都消费自己的上下文窗口 → N个Agent的开销是N倍 |

## 2.2 Token预算分配策略

一个多Agent系统的Token预算需要在以下五个区域之间做分配决策：

| 预算区域 | 典型占比 | 不可削减？ | 说明 |
|---------|---------|-----------|------|
| **系统提示（System Prompt）** | 5-15% | 几乎不可 | 定义Agent的角色、行为准则和工具描述 |
| **对话历史** | 30-50% | 可压缩 | 直接的对话上下文，多Agent通信的核心 |
| **工具调用结果** | 15-25% | 不可（保留关键结果） | 数据库查询、API返回、代码执行输出 |
| **共享记忆检索** | 5-15% | 可调整 | 从向量库/知识图谱检索的相关知识 |
| **预留/缓冲** | 5-10% | 必须 | 应对LLM输出的扩展、不可预见的工具返回 |

**典型5-Agent编排场景（如图6所示）：** 42%历史 / 22%工具结果 / 18%系统prompt / 10%共享记忆 / 8%预留

## 2.3 上下文压缩策略

当对话历史超出预算时，需要压缩。三种主流策略：

### 策略A：滑动窗口（Sliding Window）

```
[msg1] [msg2] [msg3] [msg4] [msg5] [msg6] [msg7] [msg8]
                                                   ↑窗口=4
                                                  保留: msg5-8, 丢弃: msg1-4
```

**优点：** 实现简单，O(1)复杂度
**缺点：** 丢失早期关键信息（如用户最初的需求描述）
**适用：** 信息价值与时间强相关（实时对话）

### 策略B：重要性采样

根据每条消息的"重要性分数"决定保留还是丢弃：

```
评分维度：消息类型权重 × 信息密度 × 与当前任务的相关性
保留策略：保留前K条最高分的消息
```

**优点：** 更智能的取舍，保留关键上下文
**缺点：** 需要额外的评分计算开销（每条消息需要经过小模型或规则评分）
**适用：** 信息价值不均匀分布（长任务）

### 策略C：LLM摘要压缩

让LLM自己对历史对话做摘要，用摘要替代原始对话：

```
历史对话（8000 tokens） → LLM摘要 → 摘要（1500 tokens）
```

**优点：** 保留了语义信息而非逐字内容
**缺点：** 摘要本身消耗Token + 可能丢失细节（"摘要偏见"）
**适用：** 信息密度较低、可以接受语义摘要的场景

### 三种策略的选择矩阵

| 场景 | 推荐策略 | 原因 |
|------|---------|------|
| 实时对话、延迟敏感 | 滑动窗口 | 无需额外计算，延迟最低 |
| 长任务、关键决策 | 重要性采样 | 保留关键上下文，丢失可控 |
| 多轮长对话、报告生成 | LLM摘要 | 语义压缩效率最高 |
| 混合方案（产线常见） | 滑动窗口+定期摘要 | 兼顾效率和可靠性 |

## 2.4 长上下文LLM对多Agent架构的影响

GPT-4-128K、Claude-200K、Gemini-1M等长上下文模型的兴起，从表面上看可以减少压缩需求。但：

| 表面优势 | 隐藏成本 |
|---------|---------|
| "不用压缩，全放进去就行" | 每次API调用成本线性增长（128K tokens的调用成本可能是8K的10倍+） |
| "更多历史=更好理解" | "Lost in the Middle"效应在128K窗口更严重 |
| "多Agent每轮都带全历史" | N个Agent × 长上下文 = 指数级Token消耗 |

**产线现实：** 即使有128K窗口，"不用管理上下文"是一个幻觉。上下文工程仍然是必须的——区别只是从"被迫压缩"变成了"有选择的压缩"。

**来源标注：** Liu et al., "Lost in the Middle: How Language Models Use Long Contexts" (TACL, 2023)；Wang et al., "A Survey on Large Language Model based Autonomous Agents" (2024), 第4.2节 "Memory"；Li et al., "A Survey on LLM-based Multi-Agent Systems" (2025), 第4.1节 "Context Management"；OpenAI, "GPT-4 Technical Report" (2023)；Anthropic, "Claude Model Card" (2024)。

---

# 条目3：Checkpoint与状态持久化

## 3.1 为什么多Agent系统需要Checkpoint

Checkpoint（检查点/快照）是多Agent系统从demo走向产线的关键工程能力：

1. **故障恢复**：Agent或编排器崩溃后，能从最近的checkpoint恢复而非从头开始
2. **人工介入**：Human-in-the-loop——在执行到关键步骤时挂起，等待人类审核后继续
3. **分支探索**：从checkpoint分叉出多个Agent策略尝试不同方案，选择最优
4. **调试审计**：回复到任意历史状态查看当时Agent的推理过程

## 3.2 各框架Checkpoint方案对比

| 维度 | LangGraph Checkpointer | AutoGen save_state | CrewAI | OpenAI Swarm |
|------|----------------------|-------------------|--------|--------------|
| **持久化介质** | SQLite（开发）/ Postgres（生产） | pickle文件（内存）/ 自定义 | 无内置 | 无 |
| **状态粒度** | 图节点级别（每次StateUpdate是一个checkpoint） | Agent级别（save_state/load_state） | - | - |
| **时间旅行** | 支持（get_state_history回退到任意checkpoint） | 支持（手动load_state） | - | - |
| **从中间恢复** | 原生支持（resume from checkpoint_id） | 手动实现 | - | - |
| **并发分支** | 支持（同一个checkpoint_id的多个fork） | 否 | - | - |
| **存储开销** | 每次checkpoint约1-100KB（取决于State大小） | pickle文件 = State大小 | - | - |
| **生产可用** | 是（PostgresSaver + 索引） | 否（需自建） | 否 | 否 |

## 3.3 自研Checkpoint方案的设计要点

如果各框架的内置方案不能满足需求（经常发生），自研checkpoint需要考虑：

| 设计要点 | 选项 | 取舍 |
|---------|------|------|
| **存储引擎** | Redis（快/内存限制） vs Postgres（慢/持久化） vs S3（便宜/高延迟） | 按恢复速度需求选择 |
| **序列化格式** | pickle（简单/不安全） vs JSON（可读/大） vs protobuf（高效/复杂） | JSON是LangGraph的默认选择 |
| **Checkpoint频率** | 每轮对话 vs 每N步 vs 关键决策点 | 权衡存储开销 vs 恢复精度 |
| **Cleanup策略** | TTL过期 vs 数量上限（保留最近K个） | 产线checkpoint会快速膨胀（每天数万条） |

**来源标注：** LangGraph官方文档 "Persistence" / "Checkpointer" (langchain.com)；AutoGen官方文档 "Save and Load State" (microsoft.github.io/autogen)；LangChain, "LangGraph: Cloud Deployment Guide" (2024)。

---

# 条目4：多Agent共享记忆

## 4.1 分类逻辑：按存取模式而非存储类型

共享记忆的四种技术方案已被维度一（条目7，Blackboard模式）预演过。本条目按**存取模式**重新分类——不是问"用什么存"，而是问"Agent怎么用"：

```
Agent视角的存取模式：

查询型记忆            流式型记忆            文档型记忆
(Agent主动检索)       (事件驱动推送)        (按需读取)
    ↓                    ↓                    ↓
向量DB / 知识图谱    消息队列 / Event Stream  共享文档 / Notebook
"我需要知道X"         "有Y事件发生了"         "让我看看Z文档"
```

## 4.2 分类详细对比

| 维度 | 查询型①：向量DB | 查询型②：知识图谱 | 流式型：消息队列 | 文档型：共享文档 |
|------|---------------|-----------------|----------------|---------------|
| **存取模式** | 语义检索（"相似于X"） | 图遍历（"X与Y的关系"） | 事件推送（"Y发生了"） | 按需读取（"打开Z文档"） |
| **访问速度** | ms级（ANN索引） | ms-s级（图遍历） | μs-ms级（内存/磁盘队列） | ms-s级（文件I/O） |
| **查询方式** | 语义相似度（余弦距离） | 精确匹配 + 图模式匹配 | Topic订阅 + 消息过滤 | 精确路径 / 章节索引 |
| **写入粒度** | 文档级 / 段落级chunk | 三元组（entity-relation-entity） | 单条事件/消息 | 段落 / 章节 |
| **过期策略** | TTL + 按时间衰减 | 版本管理（新事实覆盖旧） | 消息保留期（如Kafka 7天） | 文档版本管理 |
| **适用Agent数** | 2-100+ | 2-50+ | 2-1000+（消息队列天然高并发） | 2-10（协作编辑场景） |
| **LLM Agent代表** | LangGraph + Pinecone | LangGraph + Neo4j | AutoGen pub/sub pattern | ChatDev Shared Mind |
| **维度一对应** | 黑板模式变体① | 黑板模式变体② | 事件驱动通信 | 黑板模式变体③ |

## 4.3 共享记忆 vs 私有记忆

并非所有记忆都应该共享。设计决策树：

```
记忆类型：             共享 vs 私有
├─ 事实性知识（"公司地址是XX"）    → 共享（所有Agent需要一致认知）
├─ 工具调用熟练度（"Python Agent擅长复杂处理"） → 共享（元知识）
├─ 对话上下文（"用户刚才说..."）   → 在通信中传递，无需共享存储
├─ Agent内部推理（"我认为..."）    → 私有（每个Agent独立推理）
└─ 用户偏好（"用户喜欢简洁回答"）  → 共享（一致的服务体验）
```

**来源标注：** Qian et al., "ChatDev: Communicative Agents for Software Development" (ICLR, 2024)；Park et al., "Generative Agents: Interactive Simulacra of Human Behavior" (UIST, 2023) — 记忆流的检索-评分-反思架构；Lewis et al., "RAG" (NeurIPS, 2020)；AutoGen官方文档 "TeachableAgent" (microsoft.github.io/autogen)。

---

# 条目5（SVG-1）：Agent状态生命周期

```svg
<svg viewBox="0 0 900 520" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .state { stroke-width: 2; rx: 6; }
      .state-text { font-size: 11px; text-anchor: middle; }
      .state-desc { font-size: 8px; text-anchor: middle; fill: #666; }
      .storage-box { rx: 4; stroke-width: 1; }
      .storage-text { font-size: 8px; text-anchor: middle; }
      .arrow { fill: none; stroke: #555; stroke-width: 1.5; marker-end: url(#arrow); }
      .arrow-text { font-size: 8px; fill: #555; }
      .storage-arrow { fill: none; stroke: #999; stroke-width: 1; stroke-dasharray: 4,3; }
    </style>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#555"/>
    </marker>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">Agent状态生命周期</text>

  <!-- ===== 状态节点 ===== -->

  <!-- 创建 -->
  <rect x="70" y="45" width="140" height="55" class="state" fill="#e3f2fd" stroke="#1565c0"/>
  <text x="140" y="65" class="state-text" fill="#1565c0" font-weight="bold">已创建 (Created)</text>
  <text x="140" y="80" class="state-desc">Agent实例化, LLM初始化</text>
  <text x="140" y="93" class="state-desc">角色定义, 工具注册, 记忆加载</text>

  <!-- 活跃 -->
  <rect x="370" y="45" width="140" height="55" class="state" fill="#e8f5e9" stroke="#4caf50"/>
  <text x="440" y="65" class="state-text" fill="#2e7d32" font-weight="bold">活跃 (Active)</text>
  <text x="440" y="80" class="state-desc">执行任务, 与其他Agent通信</text>
  <text x="440" y="93" class="state-desc">持续产生日志和指标</text>

  <!-- 挂起 -->
  <rect x="670" y="45" width="140" height="55" class="state" fill="#fff3e0" stroke="#ff9800"/>
  <text x="740" y="65" class="state-text" fill="#e65100" font-weight="bold">已挂起 (Suspended)</text>
  <text x="740" y="80" class="state-desc">等待外部输入/人工审批</text>
  <text x="740" y="93" class="state-desc">状态持久化到checkpoint</text>

  <!-- 已失败 -->
  <rect x="670" y="180" width="140" height="55" class="state" fill="#ffebee" stroke="#f44336"/>
  <text x="740" y="200" class="state-text" fill="#c62828" font-weight="bold">已失败 (Failed)</text>
  <text x="740" y="215" class="state-desc">错误/超时/异常终止</text>
  <text x="740" y="228" class="state-desc">日志保留, 状态归档</text>

  <!-- 已完成 -->
  <rect x="370" y="180" width="140" height="55" class="state" fill="#f3e5f5" stroke="#9c27b0"/>
  <text x="440" y="200" class="state-text" fill="#7b1fa2" font-weight="bold">已完成 (Completed)</text>
  <text x="440" y="215" class="state-desc">任务成功, 结果输出</text>
  <text x="440" y="228" class="state-desc">记忆更新, 状态归档</text>

  <!-- 已归档 -->
  <rect x="370" y="310" width="140" height="55" class="state" fill="#f5f5f5" stroke="#9e9e9e"/>
  <text x="440" y="330" class="state-text" fill="#616161" font-weight="bold">已归档 (Archived)</text>
  <text x="440" y="345" class="state-desc">冷存储, 成本优化</text>
  <text x="440" y="358" class="state-desc">按需恢复, 合规审计</text>

  <!-- ===== 状态流转箭头 ===== -->

  <line x1="210" y1="72" x2="370" y2="72" class="arrow"/>
  <text x="290" y="65" class="arrow-text">开始执行</text>

  <line x1="510" y1="72" x2="670" y2="72" class="arrow"/>
  <text x="590" y="65" class="arrow-text">需要等待</text>

  <line x1="740" y1="100" x2="440" y2="72" class="arrow"/>
  <text x="570" y="78" class="arrow-text">等待完成, 恢复执行</text>

  <line x1="510" y1="207" x2="670" y2="207" class="arrow" stroke="#f44336"/>
  <text x="590" y="200" class="arrow-text" fill="#c62828">异常</text>

  <line x1="740" y1="100" x2="740" y2="180" class="arrow" stroke="#f44336"/>
  <text x="750" y="145" class="arrow-text" fill="#c62828">失败</text>

  <line x1="370" y1="100" x2="370" y2="180" class="arrow"/>
  <text x="360" y="145" class="arrow-text">正常完成</text>

  <line x1="440" y1="235" x2="440" y2="310" class="arrow"/>
  <text x="450" y="278" class="arrow-text">T+30天</text>

  <!-- ===== 存储层节点 ===== -->
  <text x="60" y="390" font-size="12" font-weight="bold" fill="#333">各生命周期的存储策略</text>

  <rect x="60" y="400" width="180" height="100" class="storage-box" fill="#e3f2fd" stroke="#1565c0"/>
  <text x="150" y="420" class="storage-text" font-weight="bold" fill="#1565c0">Active 阶段</text>
  <text x="150" y="438" class="storage-text">存储：内存（上下文窗口）</text>
  <text x="150" y="453" class="storage-text">速度：极快（μs级）</text>
  <text x="150" y="468" class="storage-text">持久化：否（易失）</text>
  <text x="150" y="483" class="storage-text">容量：受LLM窗口限制</text>

  <rect x="260" y="400" width="180" height="100" class="storage-box" fill="#fff3e0" stroke="#ff9800"/>
  <text x="350" y="420" class="storage-text" font-weight="bold" fill="#e65100">Suspended 阶段</text>
  <text x="350" y="438" class="storage-text">存储：Checkpoint (DB/Redis)</text>
  <text x="350" y="453" class="storage-text">速度：快（ms级读）</text>
  <text x="350" y="468" class="storage-text">持久化：是</text>
  <text x="350" y="483" class="storage-text">容量：≤ State大小（1-100KB）</text>

  <rect x="460" y="400" width="180" height="100" class="storage-box" fill="#f3e5f5" stroke="#9c27b0"/>
  <text x="550" y="420" class="storage-text" font-weight="bold" fill="#7b1fa2">Completed/Failed</text>
  <text x="550" y="438" class="storage-text">存储：向量库 / 知识图谱</text>
  <text x="550" y="453" class="storage-text">速度：中（ms-s级检索）</text>
  <text x="550" y="468" class="storage-text">持久化：是（长期记忆）</text>
  <text x="550" y="483" class="storage-text">容量：TB级（可无限扩展）</text>

  <rect x="660" y="400" width="180" height="100" class="storage-box" fill="#f5f5f5" stroke="#9e9e9e"/>
  <text x="750" y="420" class="storage-text" font-weight="bold" fill="#616161">Archived</text>
  <text x="750" y="438" class="storage-text">存储：S3 / 冷存储</text>
  <text x="750" y="453" class="storage-text">速度：慢（s级恢复）</text>
  <text x="750" y="468" class="storage-text">持久化：是（合规保留）</text>
  <text x="750" y="483" class="storage-text">容量：PB级（压缩归档）</text>

</svg>
```

---

# 条目6（SVG-2）：上下文窗口Token预算分配

> **交叉引用：** 预算策略的详细讨论见条目2。本图展示一个典型5-Agent编排场景中各区域的Token占比。

```svg
<svg viewBox="0 0 900 480" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; }
      .small { font-size: 9px; fill: #666; }
    </style>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">典型5-Agent编排场景的Token预算分配</text>
  <text x="450" y="38" class="small" text-anchor="middle">总预算：128K tokens | 策略详见条目2</text>

  <!-- ===== 左：饼状图 ===== -->
  <g transform="translate(80, 55)">
    <text x="140" y="10" class="label" text-anchor="middle">Token占比 (饼状图)</text>

    <!-- 对话历史 42% -->
    <path d="M 140 140 L 140 40 A 100 100 0 0 1 227 69 Z" fill="#1565c0" opacity="0.85"/>
    <!-- 工具调用结果 22% -->
    <path d="M 140 140 L 227 69 A 100 100 0 0 1 199 232 Z" fill="#e65100" opacity="0.85"/>
    <!-- 系统prompt 18% -->
    <path d="M 140 140 L 199 232 A 100 100 0 0 1 81 232 Z" fill="#4caf50" opacity="0.85"/>
    <!-- 共享记忆 10% -->
    <path d="M 140 140 L 81 232 A 100 100 0 0 1 53 69 Z" fill="#ffc107" opacity="0.85"/>
    <!-- 预留 8% -->
    <path d="M 140 140 L 53 69 A 100 100 0 0 1 140 40 Z" fill="#9e9e9e" opacity="0.6"/>

    <text x="140" y="148" text-anchor="middle" font-size="10" fill="#fff" font-weight="bold">128K</text>

    <!-- 图例 -->
    <g transform="translate(0, 260)">
      <rect x="0" y="0" width="14" height="14" fill="#1565c0" rx="2"/><text x="20" y="11" class="small">对话历史 42% (53.8K)</text>
      <rect x="0" y="18" width="14" height="14" fill="#e65100" rx="2"/><text x="20" y="29" class="small">工具调用结果 22% (28.2K)</text>
      <rect x="0" y="36" width="14" height="14" fill="#4caf50" rx="2"/><text x="20" y="47" class="small">系统prompt 18% (23.0K)</text>
      <rect x="0" y="54" width="14" height="14" fill="#ffc107" rx="2"/><text x="20" y="65" class="small">共享记忆检索 10% (12.8K)</text>
      <rect x="0" y="72" width="14" height="14" fill="#9e9e9e" rx="2"/><text x="20" y="83" class="small">预留/缓冲 8% (10.2K)</text>
    </g>
  </g>

  <!-- ===== 右：动态变化范围 ===== -->
  <g transform="translate(460, 55)">
    <text x="200" y="10" class="label" text-anchor="middle">各区域的变化范围（% of 128K）</text>

    <!-- 对话历史 -->
    <text x="0" y="35" class="small">对话历史</text>
    <rect x="100" y="25" width="280" height="14" fill="none" stroke="#ddd" rx="2"/>
    <rect x="142" y="25" width="168" height="14" fill="#1565c0" opacity="0.7" rx="2"/>
    <text x="395" y="36" class="small">30-50%</text>

    <!-- 工具结果 -->
    <text x="0" y="58" class="small">工具结果</text>
    <rect x="100" y="48" width="280" height="14" fill="none" stroke="#ddd" rx="2"/>
    <rect x="118" y="48" width="88" height="14" fill="#e65100" opacity="0.7" rx="2"/>
    <text x="395" y="59" class="small">15-25%</text>

    <!-- 系统prompt -->
    <text x="0" y="81" class="small">系统prompt</text>
    <rect x="100" y="71" width="280" height="14" fill="none" stroke="#ddd" rx="2"/>
    <rect x="106" y="71" width="72" height="14" fill="#4caf50" opacity="0.7" rx="2"/>
    <text x="395" y="82" class="small">5-15%</text>

    <!-- 共享记忆 -->
    <text x="0" y="104" class="small">共享记忆</text>
    <rect x="100" y="94" width="280" height="14" fill="none" stroke="#ddd" rx="2"/>
    <rect x="112" y="94" width="60" height="14" fill="#ffc107" opacity="0.7" rx="2"/>
    <text x="395" y="105" class="small">5-15%</text>

    <!-- 预留 -->
    <text x="0" y="127" class="small">预留</text>
    <rect x="100" y="117" width="280" height="14" fill="none" stroke="#ddd" rx="2"/>
    <rect x="118" y="117" width="40" height="14" fill="#9e9e9e" opacity="0.5" rx="2"/>
    <text x="395" y="128" class="small">5-10%</text>

    <!-- 变化说明 -->
    <text x="200" y="160" text-anchor="middle" font-size="9" fill="#888">变化范围取决于：Agent数量、任务复杂度、是否压缩</text>
    <text x="200" y="178" text-anchor="middle" font-size="9" fill="#888">更多Agent=更多系统prompt | 更多工具=更多结果 | 更长对话=更多历史</text>

    <!-- 压缩效果 -->
    <rect x="40" y="200" width="320" height="80" rx="6" fill="#fff3e0" stroke="#ff9800"/>
    <text x="200" y="218" text-anchor="middle" font-size="10" font-weight="bold" fill="#e65100">压缩效果</text>
    <text x="60" y="238" font-size="9" fill="#666">滑动窗口(保留最近50%): 历史42% → 21%</text>
    <text x="60" y="255" font-size="9" fill="#666">LLM摘要(语义压缩10:1): 历史42% → 4%</text>
    <text x="60" y="272" font-size="9" fill="#666">释放的Token可用于：更多工具调用 / 更长的推理链 / 额外的Agent轮次</text>
  </g>
</svg>
```

---

# 条目7a：跨Agent状态一致性 —— 数据 vs 信念

## 7a.1 两种一致性问题

多Agent系统中存在两种完全不同的一致性问题，它们的工程方案截然不同：

| 维度 | 数据一致性 | 信念一致性 |
|------|-----------|-----------|
| **典型问题** | Agent A读到的用户年龄=30，Agent B读到=31 | Agent A认为用户意图是"取消订单"，Agent B认为是"修改订单" |
| **根本原因** | 分布式系统经典问题——并发写入、网络分区、缓存不一致 | LLM对自然语言的理解歧义——同一段话被不同Agent解释为不同含义 |
| **问题域** | 分布式数据库（已有50年研究历史） | LLM语义理解（新问题，无成熟方案） |
| **检测方式** | 版本号/向量时钟/CRDT | 信念对比轮：显式输出"我的理解是..."然后对比 |
| **解决方向** | 乐观锁/悲观锁/Raft共识/Paxos | 仲裁Agent/用户确认/多票决/置信度阈值 |

## 7a.2 数据一致性的Agent场景映射

将分布式系统经典方案映射到Agent场景：

| 方案 | 经典场景 | Agent场景映射 | 适用 |
|------|---------|-------------|------|
| **乐观锁** | 更新带版本号，冲突时重试 | Agent A更新State时附带last_seen_version，冲突则提示用户选择 | 缓存/Redis状态 |
| **悲观锁** | 写入前加锁，完成后释放 | Orch分配任务给Worker前锁定该任务ID | 任务分配 |
| **Raft共识** | 多节点投票达成一致 | 3-Agent仲裁组：决策前需要2/3同意 | 关键决策（金融、医疗） |
| **CRDT** | 无冲突数据结构，自动合并 | 共享文档（类似Google Docs OT算法） | 共享文档编辑 |

## 7a.3 信念一致性的解决方案

信念一致性是LLM Agent独有的问题，需要全新的工程方案：

| 方案 | 实现 | 成本 | 效果 |
|------|------|------|------|
| **信念对比轮** | 关键决策前，所有相关Agent显式输出"我对当前情况的理解是..."，做diff比对 | 1轮额外LLM调用 | 高（直接暴露分歧） |
| **仲裁Agent** | 引入独立的"裁判"Agent，接收各方意见后裁决 | 1个额外Agent + 1-2轮调用 | 高（但仲裁Agent自身可能偏见） |
| **用户确认** | 当各Agent信念分歧时，暂停并将分歧呈现给用户 | 人机交互延迟 | 最高（人类是最终裁判） |
| **置信度阈值** | Agent输出附带置信度分数，低于阈值时自动触发确认 | 几乎零成本 | 中（置信度估计本身不准确） |

**来源标注：** Kleppmann, "Designing Data-Intensive Applications" (2017), Ch5-9 分布式一致性；Shapiro et al., "Conflict-Free Replicated Data Types" (2011)；Ongaro et al., "In Search of an Understandable Consensus Algorithm (Raft)" (USENIX, 2014)；Wei et al., "Chain-of-Thought Prompting Elicits Reasoning in Large Language Models" (NeurIPS, 2022) —— CoT的显式推理可作为信念输出的一种形式。

---

# 条目7b：记忆治理 —— 记忆的淘汰与膨胀控制

## 7b.1 从POC到生产最容易踩的坑

Agent的记忆会持续膨胀。POC阶段只有10轮对话时看不出问题，产线运行一周后：
- 向量库：数万条embedding → 检索延迟从50ms升到500ms → 检索精度下降（噪声增加）
- 上下文窗口历史：持续追加 → 80% → 90% → 95% → 触发截断 → 丢失关键信息
- 知识图谱：三元组数量线性增长 → 图遍历从O(100)到O(10000) → 查询超时

**记忆治理不是优化，是产线基础要求。**

## 7b.2 记忆TTL策略

| 策略 | 原理 | 公式 | 适用场景 |
|------|------|------|---------|
| **时间衰减** | 记忆的价值随时间指数/线性衰减 | `score(t) = score₀ × e^(-λt)` | 对话历史、实时信息（时效性强） |
| **重要性衰减** | 记忆的价值由访问频率+LLM评分决定 | `score = α×access_freq + β×LLM_score` | 知识积累、用户偏好（时效性弱） |
| **混合衰减** | 综合时间+重要性 | `score = (α×access_freq + β×LLM_score) × e^(-λt)` | 产线推荐（最健壮） |

## 7b.3 淘汰策略对比

| 策略 | 复杂度 | 精度 | 成本 | 适用场景 |
|------|--------|------|------|---------|
| **FIFO** | O(1) | 低 | 零 | 实时对话（时间顺序等于重要度顺序） |
| **LRU** | O(log N) | 中 | 低 | 有访问热度差别 |
| **语义重要性排序** | O(N log N) | 高 | 中（需要embedding计算） | 知识库维护 |
| **LLM辅助清理** | O(N) × LLM latency | 最高 | 高（每条记忆消耗一次LLM调用） | 大规模记忆库定期维护 |

## 7b.4 记忆膨胀的检测与告警

| 指标 | 告警阈值 | 监控方法 |
|------|---------|---------|
| **上下文窗口占用率** | 75% 警告 / 85% 严重 / 95% 紧急 | 每次LLM调用前检查`len(tokens) / max_tokens` |
| **记忆库增长速度** | > 20% / 天 | 每日统计向量库/知识图谱总条目数 |
| **检索延迟** | P95 > 500ms | 对向量库做定期的latency profiling |
| **检索精度下降** | Recall@10 < 0.7 | 用固定的golden query set定期评估检索质量 |

## 7b.5 各框架对记忆治理的内置支持

| 框架 | 内置治理能力 | 需自建的能力 |
|------|------------|------------|
| **LangGraph** | Checkpoint filter（按条件过滤历史checkpoint） | 向量库TTL/淘汰、上下文窗口占用率监控、检索质量评估 |
| **AutoGen** | max_round（限制对话轮次）、clear_history | 向量库治理、长期记忆淘汰策略 |
| **CrewAI** | 无内置记忆治理 | 全部需自建（最常见的产线痛点） |
| **OpenAI Swarm** | 无（设计目标不含产线场景） | 全部需自建 |

**来源标注：** LangGraph官方文档 "Persistence — Checkpoint Filtering" (langchain.com)；AutoGen官方文档 "ConversableAgent — max_consecutive_auto_reply" (microsoft.github.io/autogen)；Park et al., "Generative Agents" (UIST, 2023) — 记忆检索-评分-反思循环作为治理参考架构。

---

# 条目8（SVG-3）：记忆架构全景雷达图

> **交叉引用：** 各记忆介质的策略选择详见条目2（上下文压缩）和条目7b（记忆治理）。

```svg
<svg viewBox="0 0 900 520" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; text-anchor: middle; }
      .small { font-size: 9px; fill: #666; }
    </style>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">记忆架构全景对比 —— 四种存储介质在四维度的权衡</text>
  <text x="450" y="38" class="small" text-anchor="middle">1分=最弱 | 5分=最优 | 策略详见条目2和条目7b</text>

  <!-- ===== 雷达图 ===== -->
  <g transform="translate(50, 50)">
    <!-- 网格 (4维，4层) -->
    <polygon points="200,40 360,150 310,340 90,340 40,150" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="200,75 328,155 288,305 112,305 72,155" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="200,110 295,162 266,270 134,270 105,162" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="200,145 262,168 244,235 156,235 138,168" fill="none" stroke="#eee" stroke-width="1"/>

    <!-- 轴线 -->
    <line x1="200" y1="340" x2="200" y2="40" stroke="#ccc" stroke-width="0.5"/>
    <line x1="40" y1="150" x2="360" y2="150" stroke="#ccc" stroke-width="0.5"/>

    <text x="200" y="32" class="label">延迟↓</text>
    <text x="378" y="153" class="label">容量↑</text>
    <text x="310" y="358" class="label">检索精度↑</text>
    <text x="70" y="358" class="label">成本↓</text>

    <!-- 上下文窗口 (蓝, 实线, 5-1-3-1) -->
    <polygon points="200,55 240,164 265,280 120,280" fill="#1565c0" opacity="0.12" stroke="#1565c0" stroke-width="2.5"/>
    <circle cx="200" cy="55" r="5" fill="#1565c0"/><circle cx="240" cy="164" r="5" fill="#1565c0"/>
    <circle cx="265" cy="280" r="5" fill="#1565c0"/><circle cx="120" cy="280" r="5" fill="#1565c0"/>

    <!-- Redis (橙, 实线, 5-2-1-3) -->
    <polygon points="200,55 280,168 240,340 145,290" fill="#e65100" opacity="0.12" stroke="#e65100" stroke-width="2.5"/>
    <circle cx="200" cy="55" r="5" fill="#e65100"/><circle cx="280" cy="168" r="5" fill="#e65100"/>
    <circle cx="240" cy="340" r="5" fill="#e65100"/><circle cx="145" cy="290" r="5" fill="#e65100"/>

    <!-- 向量DB (绿, 实线, 4-5-4-4) -->
    <polygon points="200,85 360,150 290,310 125,290" fill="#4caf50" opacity="0.12" stroke="#4caf50" stroke-width="2.5"/>
    <circle cx="200" cy="85" r="5" fill="#4caf50"/><circle cx="360" cy="150" r="5" fill="#4caf50"/>
    <circle cx="290" cy="310" r="5" fill="#4caf50"/><circle cx="125" cy="290" r="5" fill="#4caf50"/>

    <!-- 知识图谱 (紫, 虚线, 3-4-5-3) -->
    <polygon points="200,130 330,158 310,310 140,295" fill="#9c27b0" opacity="0.10" stroke="#9c27b0" stroke-width="2.5" stroke-dasharray="6,3"/>
    <circle cx="200" cy="130" r="5" fill="#9c27b0"/><circle cx="330" cy="158" r="5" fill="#9c27b0"/>
    <circle cx="310" cy="310" r="5" fill="#9c27b0"/><circle cx="140" cy="295" r="5" fill="#9c27b0"/>

    <!-- 图例 -->
    <g transform="translate(10, 310)">
      <line x1="0" y1="6" x2="16" y2="6" stroke="#1565c0" stroke-width="2.5"/><text x="22" y="10" class="small">上下文窗口</text>
      <line x1="100" y1="6" x2="116" y2="6" stroke="#e65100" stroke-width="2.5"/><text x="122" y="10" class="small">Redis</text>
      <line x1="175" y1="6" x2="191" y2="6" stroke="#4caf50" stroke-width="2.5"/><text x="197" y="10" class="small">向量DB</text>
      <line x1="260" y1="6" x2="276" y2="6" stroke="#9c27b0" stroke-width="2.5" stroke-dasharray="4,2"/><text x="282" y="10" class="small">知识图谱</text>
    </g>
  </g>

  <!-- ===== 右侧评分表 ===== -->
  <g transform="translate(470, 55)">
    <text x="200" y="15" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">四维度详细评分 (1-5)</text>

    <rect x="0" y="25" width="100" height="22" fill="#16213e" rx="2"/><text x="50" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">存储</text>
    <rect x="105" y="25" width="85" height="22" fill="#1565c0" rx="2"/><text x="147" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">延迟</text>
    <rect x="195" y="25" width="85" height="22" fill="#e65100" rx="2"/><text x="237" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">容量</text>
    <rect x="285" y="25" width="85" height="22" fill="#4caf50" rx="2"/><text x="327" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">检索精度</text>
    <rect x="375" y="25" width="85" height="22" fill="#9c27b0" rx="2"/><text x="417" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">成本</text>

    <!-- 上下文窗口 -->
    <rect x="0" y="50" width="100" height="20" fill="#e3f2fd"/><text x="50" y="63" text-anchor="middle" font-size="9" font-weight="bold" fill="#1565c0">上下文窗口</text>
    <rect x="105" y="50" width="85" height="20" fill="#fafafa"/><text x="147" y="63" text-anchor="middle" font-size="9" fill="#2e7d32">★★★★★ 5</text>
    <rect x="195" y="50" width="85" height="20" fill="#fafafa"/><text x="237" y="63" text-anchor="middle" font-size="9" fill="#f57c00">★☆☆☆☆ 1</text>
    <rect x="285" y="50" width="85" height="20" fill="#fafafa"/><text x="327" y="63" text-anchor="middle" font-size="9" fill="#f57c00">★★★☆☆ 3</text>
    <rect x="375" y="50" width="85" height="20" fill="#fafafa"/><text x="417" y="63" text-anchor="middle" font-size="9" fill="#c62828">★☆☆☆☆ 1</text>

    <!-- Redis -->
    <rect x="0" y="73" width="100" height="20" fill="#fff3e0"/><text x="50" y="86" text-anchor="middle" font-size="9" font-weight="bold" fill="#e65100">Redis</text>
    <rect x="105" y="73" width="85" height="20" fill="#fafafa"/><text x="147" y="86" text-anchor="middle" font-size="9" fill="#2e7d32">★★★★★ 5</text>
    <rect x="195" y="73" width="85" height="20" fill="#fafafa"/><text x="237" y="86" text-anchor="middle" font-size="9" fill="#f57c00">★★☆☆☆ 2</text>
    <rect x="285" y="73" width="85" height="20" fill="#fafafa"/><text x="327" y="86" text-anchor="middle" font-size="9" fill="#c62828">★☆☆☆☆ 1</text>
    <rect x="375" y="73" width="85" height="20" fill="#fafafa"/><text x="417" y="86" text-anchor="middle" font-size="9" fill="#333">★★★☆☆ 3</text>

    <!-- 向量DB -->
    <rect x="0" y="96" width="100" height="20" fill="#e8f5e9"/><text x="50" y="109" text-anchor="middle" font-size="9" font-weight="bold" fill="#4caf50">向量DB</text>
    <rect x="105" y="96" width="85" height="20" fill="#fafafa"/><text x="147" y="109" text-anchor="middle" font-size="9" fill="#f57c00">★★★★☆ 4</text>
    <rect x="195" y="96" width="85" height="20" fill="#fafafa"/><text x="237" y="109" text-anchor="middle" font-size="9" fill="#2e7d32">★★★★★ 5</text>
    <rect x="285" y="96" width="85" height="20" fill="#fafafa"/><text x="327" y="109" text-anchor="middle" font-size="9" fill="#2e7d32">★★★★☆ 4</text>
    <rect x="375" y="96" width="85" height="20" fill="#fafafa"/><text x="417" y="109" text-anchor="middle" font-size="9" fill="#2e7d32">★★★★☆ 4</text>

    <!-- 知识图谱 -->
    <rect x="0" y="119" width="100" height="20" fill="#f3e5f5"/><text x="50" y="132" text-anchor="middle" font-size="9" font-weight="bold" fill="#9c27b0">知识图谱</text>
    <rect x="105" y="119" width="85" height="20" fill="#fafafa"/><text x="147" y="132" text-anchor="middle" font-size="9" fill="#f57c00">★★★☆☆ 3</text>
    <rect x="195" y="119" width="85" height="20" fill="#fafafa"/><text x="237" y="132" text-anchor="middle" font-size="9" fill="#f57c00">★★★★☆ 4</text>
    <rect x="285" y="119" width="85" height="20" fill="#fafafa"/><text x="327" y="132" text-anchor="middle" font-size="9" fill="#2e7d32">★★★★★ 5</text>
    <rect x="375" y="119" width="85" height="20" fill="#fafafa"/><text x="417" y="132" text-anchor="middle" font-size="9" fill="#f57c00">★★★☆☆ 3</text>

    <!-- 总结 -->
    <rect x="5" y="155" width="450" height="95" rx="6" fill="#f8f9fa" stroke="#ddd"/>
    <text x="230" y="175" text-anchor="middle" font-size="10" font-weight="bold" fill="#333">架构建议</text>
    <text x="15" y="195" font-size="9" fill="#666">• 上下文窗口：最快的访问速度但容量极小，适合活跃状态的瞬时存储</text>
    <text x="15" y="212" font-size="9" fill="#666">• Redis：速度+容量折中，适合工作记忆（当前任务的状态缓存）</text>
    <text x="15" y="229" font-size="9" fill="#666">• 向量DB：各维度均衡，适合长期知识存储（主要记忆介质）</text>
    <text x="15" y="246" font-size="9" fill="#666">• 知识图谱：检索精度最高但速度偏慢，适合高价值关系型知识</text>
  </g>
</svg>
```

---

# 维度三总结

## 产出清单

| 条目 | 内容 | 类型 | 来源标注 |
|------|------|------|----------|
| 1 | Agent状态四层模型（Harel/BPMN/MANN/AWS锚点） | 概念框架 | 有 |
| 2 | 上下文窗口工程：策略层（→见图6引用） | 工程实践 | 有 |
| 3 | Checkpoint与状态持久化对比 | 技术对比 | 有 |
| 4 | 多Agent共享记忆（按存取模式重分类） | 概念+对比 | 有 |
| 5 (SVG-1) | 状态生命周期 + 存储策略 | SVG | - |
| 6 (SVG-2) | Token预算分配可视化（→详见条目2） | SVG | - |
| 7a | 数据一致性 vs 信念一致性 | 工程问题 | 有 |
| 7b | 记忆治理：TTL/淘汰/膨胀/框架支持 | 工程实践 | 有 |
| 8 (SVG-3) | 记忆架构全景雷达图（→详见条目2） | SVG | - |

## 关键结论

1. **上下文窗口是最贵且最稀缺的资源**——长上下文LLM没有消除上下文工程的需求，只是把"被迫压缩"变成了"有选择的压缩"
2. **记忆的存取模式 > 存储类型**——按查询型/流式型/文档型分类比按向量DB/Redis/文档分类更有工程指导意义
3. **数据一致性 ≠ 信念一致性**——前者是分布式系统的50年老问题，后者是LLM Agent独有的新挑战，需要不同的工程方案
4. **记忆治理是产线基础要求**——记忆膨胀是POC到生产最常见的失败模式，TTL/淘汰/膨胀检测必须内置
5. **Checkpoint是状态管理的基石**——LangGraph的Checkpointer是目前唯一生产可用的方案，其他框架需自建
6. **记忆架构是分层存储体系**——上下文窗口(μs/极快/极小) → Redis(ms/快/中) → 向量DB(ms/较快/大) → 知识图谱(s/慢/极大)，各层互补

---

*维度三完。待杠精审查后发掌柜暂存。*
