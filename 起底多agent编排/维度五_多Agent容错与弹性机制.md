# 维度五：多Agent系统的容错与弹性机制

> **前置依赖：** 本文假设读者已理解维度一的架构模式、维度二的通信机制、维度三的状态管理和维度四的框架对比。多Agent系统的故障面比单Agent大得多——每个Agent的LLM API都可能失败、Agent间的通信可能中断、编排层可能崩溃。本维度覆盖从故障模型到容错策略的全链路。

---

# 条目1：多Agent故障模型

## 1.1 四层故障分类

多Agent系统的故障分布在四个堆叠层上：

| 层级 | 故障类型 | 典型表现 | 频率（相对） |
|------|---------|---------|------------|
| **LLM层** | API限流(429)、超时(504)、返回异常、**幻觉输出** | Agent调用LLM失败或收到错误内容 | 高（每日数次到数十次） |
| **通信层** | 网络分区、消息丢失、Agent离线、序列化失败 | Agent间消息无法送达或延迟送达 | 中（每日数次） |
| **编排层** | Orchestrator崩溃、死锁、无限循环、超时 | 整个任务流程卡死 | 低（每周/每月） |
| **状态层** | Checkpoint损坏、状态不一致、记忆丢失 | 恢复时找不到有效checkpoint | 低（需多重合因素） |

## 1.2 LLM层硬故障

| 故障类型 | HTTP状态/现象 | 是否可重试？ | 累计影响 |
|---------|-------------|-----------|---------|
| **API限流(429)** | 429 Too Many Requests | 是（需退避） | 并发Agent越多越频繁 |
| **服务端超时** | 504/502/无响应 | 是 | 长上下文+复杂推理=高风险 |
| **内容过滤器** | 400 content_filter | 否（改输入重试） | 不规则、难预测 |
| **Token超限** | 400 context_length_exceeded | 否（压缩后重试） | 上下文膨胀累积后果 |

## 1.3 通信层与编排层故障

| 故障 | 触发条件 | 级联影响 |
|------|---------|---------|
| **Agent离线** | Agent进程崩溃/网络断开 | 其他Agent等待超时→任务失败 |
| **消息丢失** | 网络抖动、消息队列满 | 关键指令未送达→Agent处于不一致状态 |
| **Orch崩溃** | OOM/异常/资源耗尽 | 所有Worker失去调度→整个任务中断 |
| **死锁** | 两个Agent互相等待对方输出 | 任务永久卡死 |

## 1.4 LLM幻觉：多Agent系统独有的"软故障"

### 为什么幻觉是独立的故障类别？

LLM幻觉（Hallucination）与传统故障有本质区别：

| 维度 | 硬故障（超时/限流） | 幻觉（软故障） |
|------|-------------------|--------------|
| **API层面** | 返回错误码，易于检测 | 返回200，格式正确，内容错误 |
| **Retry能否解决** | 通常可以 | **不能**——同一prompt可能反复产生相同幻觉 |
| **检测成本** | 零（HTTP状态码） | 高（需语义分析/交叉验证） |
| **多Agent级联** | 线性（故障在传出链路） | **指数（错误信息被多个Agent消费+固化）** |

### 幻觉的三种形态

| 形态 | 表现 | 多Agent场景示例 |
|------|------|---------------|
| **事实幻觉** | 编造不存在的数据/事实/引用 | Agent A引用一篇不存在的论文，Agent B基于这篇"论文"推理 |
| **推理幻觉** | 逻辑链路断裂、因果倒置 | Agent A错误推断"销售额下降→应该裁员"，Agent B执行裁员分析 |
| **格式幻觉** | 输出不遵循预定义schema | Agent A输出`{"score":"85分"}`而非`{"score":85}`，Agent B解析失败 |

### 幻觉的多Agent级联传播

```
Agent A(研究员): "根据XX机构2024报告，中国市场增长率为15%"
                                    ↓  ← 幻觉数据
Agent B(分析师): 基于"15%增长率"推导："预计2025年达到20%"
                                    ↓  ← 基于错误的推导
Agent C(决策者): 基于B的分析输出策略建议："加速扩张"
                                    ↓  ← 错误决策
共享记忆(向量库): "中国市场增长率=15%"被写入
                                    ↓  ← 错误固化
Agent D(新任务): 从记忆中检索到"15%"，在新的上下文中基于错误继续推理
```

级联传播的核心特征：
1. **错误信息一旦被一个Agent接受并写入共享记忆，全系统污染**
2. **后续Agent无法感知到污染**——对它来说，共享记忆中的信息是"经过验证的知识"
3. **传播不可逆**——如果没有检测机制，错误会持续累积

### 检测手段

| 手段 | 原理 | 成本 | 效果 |
|------|------|------|------|
| **自一致性（Self-Consistency）** | 同一问题多次推理(5次)，对比输出一致性 | 5×LLM调用 | 对事实幻觉有效，对推理幻觉有限 |
| **外部验证** | 关键声明通过工具调用验证（如搜索确认数据来源） | 1-2×额外工具调用 | 对可验证的事实幻觉有效 |
| **交叉检查** | 多个Agent对同一问题独立推理，比对输出 | N×LLM调用 | 最全面，但成本最高 |
| **置信度阈值** | Agent输出附带置信度，低于阈值触发人工审核 | 几乎零额外成本 | 依赖LLM自我评估的准确性（本身不可靠） |

### 与硬故障的本质区别

**"不需要语义层防火墙"**的故障（超时、限流、网络中断）可以在传输层/消息层用重试+熔断解决。**"需要语义层防火墙"**的故障（幻觉）需要完全不同的机制——它不是"传输失败"，而是"传输了错误内容"。维度二的语义层讨论在这里获得了具体的工程意义。

## 1.5 故障依赖链：四层如何互相触发

四层故障不是孤立的——下层故障必然触发上层连锁反应：

### 链路1：LLM超时 → 编排层任务失败

```
LLM层: GPT-4 API返回504 (超时)
  ↓
编排层: LangGraph节点执行超时(节点定义了timeout)
  ↓
编排层: 节点重试 → 第2次还是504 → 第3次还是504
  ↓
编排层: 重试耗尽(max_retries=3) → 节点标记为FAILED
  ↓
编排层: 条件边{FAILED → END} → 任务终止
  ↓
用户: 任务失败，丢失所有中间状态(没有checkpoint)
```

### 链路2：通信层分区 → 状态层损坏

```
通信层: Agent A和Agent B之间的网络分区
  ↓
消息层: A发送的消息未被B接收
  ↓
编排层: B超时等待A的输入 → B自行决策(基于不完整信息)
  ↓
状态层: B的输出被写入State → 该State是基于不完整信息产生的
  ↓
状态层: Checkpoint保存了这个"不完整状态" → 后续从该checkpoint恢复也继承了问题
```

### 链路3：LLM幻觉 → 全链污染

```
LLM层: Agent A产生幻觉(事实错误) → API返回200
  ↓
消息层: A的"正常输出"被编码为消息传递给B
  ↓
语义层: B无法区分"正确信息"和"幻觉信息" → B基于幻觉推理
  ↓
编排层: 流程正常继续(编排器不检查语义正确性)
  ↓
状态层: B的错误推导被写入State和共享记忆
  ↓
全链: 所有后续Agent从共享记忆中读到错误信息
```

**来源标注：** Huang et al., "A Survey on Hallucination in Large Language Models" (2023)；Wang et al., "Self-Consistency Improves Chain of Thought Reasoning in Language Models" (ICLR, 2023)；Li et al., "A Survey on LLM-based Multi-Agent Systems" (2025), 第5节"Challenges"；Nygard, "Release It! Design and Deploy Production-Ready Software" (第2版, 2018) — 故障模型和稳定性模式；OpenAI, "Error Codes" (platform.openai.com/docs/guides/error-codes)。

---

# 条目2：重试策略深度对比

> **边界说明：** 本条目聚焦重试策略的算法选择和退避机制本身。超时的配置阈值（多长算超时）和熔断器（什么时候停止重试）见条目4。

## 2.1 四种重试策略梯度

| 策略 | 算法 | 示例（首延迟1s） | 优点 | 缺点 |
|------|------|----------------|------|------|
| **固定间隔** | `wait = N seconds` | 1s → 1s → 1s | 简单 | 容易触发限流（同步重试） |
| **指数退避** | `wait = base × 2^n` | 1s → 2s → 4s → 8s | 减轻服务器压力 | 无抖动时多client仍可能同步 |
| **指数退避+抖动** | `wait = base × 2^n + random(0, jitter)` | 1.2s → 2.7s → 4.1s | 防同步风暴 | 实现稍复杂 |
| **限流感知** | 读取Retry-After header动态设置 | Retry-After: 30s → wait 30s | 尊重服务端建议 | 可能等待过长 |
| **降级模型切换** | 失败后切换到备用LLM | GPT-4失败 → Claude → Gemini | 最高可用性 | 成本增加、输出一致性下降 |

### 选择建议

```
你的LLM API调用模式：                   推荐策略：
├─ 单Agent低并发                         → 固定间隔（简单即最优）
├─ 单Agent高并发或间歇爆发               → 指数退避+抖动
├─ 多Agent共享LLM API key               → 限流感知+全局并发控制
├─ 生产关键任务、不能失败                 → 降级模型切换（多model fallback chain）
└─ 极度成本敏感                          → 先指数退避，3次后fast fail通知人工
```

## 2.2 各框架对重试的内置支持

| 框架 | 内置重试 | 退避算法 | 可自定义？ | 降级模型支持 |
|------|---------|---------|-----------|------------|
| **LangGraph** | 否（依赖LangChain的RetryMiddleware） | 需自定义（通过BaseCallbackHandler） | 是 | 是（可写custom node wrapper） |
| **CrewAI** | 否 | — | 需自建wrapper | 否 |
| **AutoGen** | 否 | — | 是（agent级别加retry decorator） | 是（每个Agent可配不同LLM config） |
| **OpenAI Swarm** | 否 | — | 需自建 | 否 |
| **Dify** | 是（工作流节点重试） | 固定间隔（默认）+可配重试次数 | 有限（只能改次数和间隔） | 否 |

**关键结论：没有任何框架在生产级提供足够的重试机制。重试几乎总是要靠外部基础设施实现。**

## 2.3 幂等性：重试的基础前提

重试的前提是操作幂等——重复执行产生相同结果。但在LLM Agent中，幂等性很难保证：

| 操作 | 是否天然幂等 | 如何保证幂等 |
|------|-----------|------------|
| LLM文本生成 | **否**（同一prompt两次可能不同输出，temperature>0时必不同） | 对于需要确定性输出的场景，使用temperature=0 |
| 工具调用（API读） | 是 | 天然幂等 |
| 工具调用（API写） | **否** | 加idempotency_key + 检查是否已执行 |
| State更新 | 是（覆盖写） | 天然幂等（但可能丢失中间版本） |
| Checkpoint保存 | 是（同checkpoint_id覆盖） | 天然幂等 |

**来源标注：** AWS, "Timeouts, Retries, and Backoff with Jitter" (aws.amazon.com/blogs/architecture)；Google, "gRPC Retry Design" (github.com/grpc/proposal)；LangChain "Retry Middleware" (python.langchain.com)；OpenAI, "Rate Limits" (platform.openai.com/docs/guides/rate-limits)。

---

# 条目3（SVG-1）：多Agent故障传播链——蝴蝶效应可视化

```svg
<svg viewBox="0 0 900 520" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 10px; font-weight: bold; fill: #333; }
      .small { font-size: 8px; fill: #666; }
      .agent-ok { fill: #4caf50; rx: 4; }
      .agent-err { fill: #f44336; rx: 4; }
      .agent-warn { fill: #ff9800; rx: 4; }
      .agent-dead { fill: #9e9e9e; rx: 4; }
      .agent-text { font-size: 8px; fill: #fff; text-anchor: middle; font-weight: bold; }
      .arrow { fill: none; stroke: #555; stroke-width: 1; marker-end: url(#a); }
      .err-arrow { fill: none; stroke: #f44336; stroke-width: 1.5; marker-end: url(#ae); stroke-dasharray: 5,3; }
      .warn-arrow { fill: none; stroke: #ff9800; stroke-width: 1; marker-end: url(#aw); }
    </style>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5"><path d="M 0 0 L 10 5 L 0 10 z" fill="#555"/></marker>
    <marker id="ae" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5"><path d="M 0 0 L 10 5 L 0 10 z" fill="#f44336"/></marker>
    <marker id="aw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5"><path d="M 0 0 L 10 5 L 0 10 z" fill="#ff9800"/></marker>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">多Agent故障传播链——蝴蝶效应</text>
  <text x="450" y="38" class="small" text-anchor="middle">一个Agent的LLM超时如何级联影响整个编排链</text>

  <!-- T0: 正常状态 -->
  <g transform="translate(20, 55)">
    <text x="120" y="10" class="label" text-anchor="middle">T0: 正常状态</text>

    <rect x="30" y="20" width="60" height="22" class="agent-ok"/><text x="60" y="34" class="agent-text">Agent A</text>
    <rect x="150" y="20" width="60" height="22" class="agent-ok"/><text x="180" y="34" class="agent-text">Agent B</text>
    <rect x="270" y="20" width="60" height="22" class="agent-ok"/><text x="300" y="34" class="agent-text">Agent C</text>
    <rect x="390" y="20" width="60" height="22" class="agent-ok"/><text x="420" y="34" class="agent-text">共享记忆</text>

    <line x1="90" y1="31" x2="150" y2="31" class="arrow"/>
    <text x="120" y="27" class="small">消息</text>
    <line x1="210" y1="31" x2="270" y2="31" class="arrow"/>
    <line x1="330" y1="31" x2="390" y2="31" class="arrow"/>
    <text x="360" y="27" class="small">写入</text>
  </g>

  <!-- T1: Agent A异常 -->
  <g transform="translate(20, 120)">
    <text x="120" y="10" class="label" text-anchor="middle">T1: Agent A LLM超时</text>

    <rect x="30" y="20" width="60" height="22" class="agent-err"/><text x="60" y="34" class="agent-text">Agent A</text>
    <text x="60" y="52" class="small" fill="#f44336">LLM 504</text>
    <rect x="150" y="20" width="60" height="22" class="agent-ok"/><text x="180" y="34" class="agent-text">Agent B</text>
    <rect x="270" y="20" width="60" height="22" class="agent-ok"/><text x="300" y="34" class="agent-text">Agent C</text>

    <!-- 错误箭头 -->
    <line x1="60" y1="42" x2="60" y2="65" class="err-arrow"/>
    <text x="70" y="58" class="small" fill="#f44336">超时,重试中...</text>
  </g>

  <!-- T2: 级联影响 -->
  <g transform="translate(20, 195)">
    <text x="120" y="10" class="label" text-anchor="middle">T2: 级联等待→B超时→写错误记忆</text>

    <rect x="30" y="20" width="60" height="22" class="agent-dead"/><text x="60" y="34" class="agent-text">Agent A</text>
    <text x="60" y="52" class="small" fill="#9e9e9e">重试耗尽</text>
    <rect x="150" y="20" width="60" height="22" class="agent-warn"/><text x="180" y="34" class="agent-text">Agent B</text>
    <text x="180" y="52" class="small" fill="#ff9800">超时等A</text>
    <rect x="270" y="20" width="60" height="22" class="agent-ok"/><text x="300" y="34" class="agent-text">Agent C</text>
    <rect x="390" y="20" width="60" height="22" class="agent-warn"/><text x="420" y="34" class="agent-text">共享记忆</text>

    <line x1="90" y1="31" x2="150" y2="31" class="err-arrow"/>
    <text x="120" y="25" class="small" fill="#f44336">消息未送达</text>
    <line x1="240" y1="31" x2="270" y2="31" class="warn-arrow"/>
    <text x="255" y="25" class="small" fill="#ff9800">B兜底决策</text>
    <line x1="330" y1="31" x2="390" y2="31" class="err-arrow"/>
    <text x="360" y="27" class="small" fill="#f44336">错误写入</text>
  </g>

  <!-- T3: 全链污染 -->
  <g transform="translate(20, 275)">
    <text x="120" y="10" class="label" text-anchor="middle">T3: 全链失败→状态不可恢复</text>

    <rect x="30" y="20" width="60" height="22" class="agent-dead"/><text x="60" y="34" class="agent-text">Agent A</text>
    <text x="60" y="52" class="small" fill="#9e9e9e">已死</text>
    <rect x="150" y="20" width="60" height="22" class="agent-err"/><text x="180" y="34" class="agent-text">Agent B</text>
    <text x="180" y="52" class="small" fill="#f44336">错误输出</text>
    <rect x="270" y="20" width="60" height="22" class="agent-err"/><text x="300" y="34" class="agent-text">Agent C</text>
    <text x="300" y="52" class="small" fill="#f44336">基于错误推理</text>
    <rect x="390" y="20" width="60" height="22" class="agent-err"/><text x="420" y="34" class="agent-text">共享记忆</text>
    <text x="420" y="52" class="small" fill="#f44336">已污染</text>

    <line x1="240" y1="31" x2="270" y2="31" class="err-arrow"/>
    <line x1="330" y1="31" x2="390" y2="31" class="err-arrow"/>
    <text x="360" y="27" class="small" fill="#f44336">持续污染</text>
  </g>

  <!-- 底部总结 -->
  <g transform="translate(20, 365)">
    <rect x="0" y="0" width="460" height="130" rx="6" fill="#f8f9fa" stroke="#ddd"/>
    <text x="230" y="20" text-anchor="middle" font-size="11" font-weight="bold" fill="#333">故障传播的时间窗口</text>

    <rect x="20" y="35" width="420" height="85" rx="4" fill="#fff"/>
    <!-- 时间轴 -->
    <line x1="40" y1="60" x2="430" y2="60" stroke="#333" stroke-width="1"/>
    <text x="40" y="55" class="small">T0</text><text x="160" y="55" class="small">T+3s</text>
    <text x="260" y="55" class="small">T+10s</text><text x="430" y="55" class="small">T+30s</text>

    <!-- 事件标注 -->
    <rect x="40" y="68" width="60" height="18" fill="#c8e6c9" rx="2"/>
    <text x="70" y="80" text-anchor="middle" font-size="7" fill="#2e7d32">正常</text>

    <rect x="140" y="68" width="80" height="18" fill="#ffcdd2" rx="2"/>
    <text x="180" y="80" text-anchor="middle" font-size="7" fill="#c62828">A超时,等待</text>

    <rect x="230" y="68" width="90" height="18" fill="#ffcdd2" rx="2"/>
    <text x="275" y="80" text-anchor="middle" font-size="7" fill="#c62828">重试中,延迟累积</text>

    <rect x="340" y="68" width="100" height="18" fill="#ffcdd2" rx="2"/>
    <text x="390" y="80" text-anchor="middle" font-size="7" fill="#c62828">污染记忆,全链崩溃</text>

    <text x="230" y="110" text-anchor="middle" font-size="9" fill="#888">关键窗口：T+3s~T+10s — 超时检测+降级必须在10秒内完成决策</text>
  </g>
</svg>
```

---

# 条目4：超时与熔断机制

> **边界说明：** 本条目聚焦超时配置和熔断决策。超时后的重试策略（退避算法、幂等性）见条目2的详细讨论。

## 4.1 超时层次

多Agent系统需要在三个层次上设置超时：

| 超时层次 | 粒度 | 典型值 | 超时后果 |
|---------|------|--------|---------|
| **per-call timeout** | 单次LLM API调用 | 30-120s | 本次调用失败，触发重试 |
| **task-level timeout** | 一个Agent的完整任务 | 5-30分钟（取决于任务复杂度） | Agent任务失败，触发上游编排逻辑 |
| **workflow-level timeout** | 整个编排链 | 1-24小时 | 整个任务失败，通知用户 |

### 三者的协作关系

```
per-call timeout (30s)
  → 超时触发 retry (最多3次, 条目2的指数退避)
    → 3次后仍失败触发 circuit breaker (条目5)
      → circuit open → task-level timeout (剩余时间 < 安全窗口)

如果 task-level timeout 到期
  → 通知 orchestator
    → orchestator: "是否使用降级策略？" (条目8 Graceful Degradation)
      → workflow-level timeout 开始倒计时
```

## 4.2 熔断器模式

**Circuit Breaker**（Nygard, 2007）在Agent场景的映射：

| CB状态 | 含义 | Agent场景 |
|--------|------|----------|
| **Closed** | 正常，请求通过 | LLM API调用正常 |
| **Open** | 熔断，直接拒绝 | 切换到降级模型或返回缓存结果 |
| **Half-Open** | 试探性恢复 | 允许1-2个请求通过，成功→Closed，失败→Open |

### 配置参数

| 参数 | Agent场景建议值 | 原因 |
|------|---------------|------|
| 失败阈值 | 5次/60秒窗口 | LLM API偶发失败率高，太敏感的CB会产生抖动 |
| Open持续时间 | 30-300秒 | 取决于API恢复速度（429限流=30s，502=可能更长） |
| Half-Open探测请求数 | 1-2个 | 试探性请求应该尽量少，降低用户感知 |

**来源标注：** Nygard, "Release It!" (2007/2018), Chapter 5 "Circuit Breaker"；Fowler, "CircuitBreaker" (martinfowler.com, 2014)；OpenAI, "Production Best Practices — Timeouts" (platform.openai.com)。

---

# 条目5（SVG-2）：熔断器状态机与多Agent映射

```svg
<svg viewBox="0 0 900 480" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; }
      .small { font-size: 8px; fill: #666; }
    </style>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">Circuit Breaker 状态机 + 多Agent场景映射</text>

  <!-- ===== 状态机 ===== -->
  <g transform="translate(30, 40)">
    <text x="200" y="15" class="label" text-anchor="middle">熔断器状态机 (Circuit Breaker FSM)</text>

    <!-- Closed -->
    <rect x="110" y="30" width="180" height="65" rx="8" fill="#c8e6c9" stroke="#4caf50" stroke-width="2.5"/>
    <text x="200" y="52" class="label" fill="#2e7d32">CLOSED (闭合)</text>
    <text x="200" y="68" font-size="9" fill="#333" text-anchor="middle">请求正常通过</text>
    <text x="200" y="83" font-size="8" fill="#666" text-anchor="middle">计数失败(滑动窗口)</text>

    <!-- Open -->
    <rect x="110" y="160" width="180" height="65" rx="8" fill="#ffcdd2" stroke="#f44336" stroke-width="2.5"/>
    <text x="200" y="182" class="label" fill="#c62828">OPEN (断开)</text>
    <text x="200" y="198" font-size="9" fill="#333" text-anchor="middle">直接拒绝请求</text>
    <text x="200" y="213" font-size="8" fill="#666" text-anchor="middle">快速失败 → 降级/缓存返回</text>

    <!-- Half-Open -->
    <rect x="110" y="290" width="180" height="65" rx="8" fill="#fff9c4" stroke="#ffc107" stroke-width="2.5"/>
    <text x="200" y="312" class="label" fill="#f57f17">HALF-OPEN (半开)</text>
    <text x="200" y="328" font-size="9" fill="#333" text-anchor="middle">试探性请求通过</text>
    <text x="200" y="343" font-size="8" fill="#666" text-anchor="middle">成功→Closed | 失败→Open</text>

    <!-- 转换箭头 -->
    <line x1="200" y1="95" x2="200" y2="160" stroke="#f44336" stroke-width="2" marker-end="url(#ma)"/>
    <text x="210" y="130" font-size="8" fill="#c62828">失败>阈值</text>

    <line x1="310" y1="192" x2="380" y2="130" stroke="#ffc107" stroke-width="2" marker-end="url(#ma)"/>
    <text x="360" y="155" font-size="8" fill="#f57f17">timeout后</text>

    <line x1="310" y1="322" x2="380" y2="240" stroke="#4caf50" stroke-width="2" marker-end="url(#ma)"/>
    <text x="370" y="280" font-size="8" fill="#2e7d32">探测成功</text>

    <line x1="390" y1="180" x2="390" y2="300" stroke="#f44336" stroke-width="2" marker-end="url(#ma)"/>
    <text x="400" y="245" font-size="8" fill="#c62828">探测失败</text>

    <marker id="ma" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5"><path d="M 0 0 L 10 5 L 0 10 z" fill="#555"/></marker>
  </g>

  <!-- ===== 多Agent场景映射 ===== -->
  <g transform="translate(500, 40)">
    <text x="190" y="15" class="label" text-anchor="middle">多Agent场景映射</text>

    <text x="15" y="45" font-size="10" font-weight="bold" fill="#333">每个Agent的LLM调用层应部署独立的CB</text>

    <rect x="15" y="60" width="180" height="140" rx="6" fill="#e3f2fd" stroke="#1565c0"/>
    <text x="105" y="80" font-size="9" font-weight="bold" fill="#1565c0" text-anchor="middle">Agent A 的 CB</text>
    <text x="30" y="100" font-size="8" fill="#666">• LLM API调用经过CB</text>
    <text x="30" y="118" font-size="8" fill="#666">• CB Open → 自动降级到Claude</text>
    <text x="30" y="136" font-size="8" fill="#666">• CB Half-Open → 试探GPT-4是否恢复</text>
    <text x="30" y="154" font-size="8" fill="#666">• 通知编排器：当前降级中</text>
    <text x="30" y="172" font-size="8" fill="#666">• 恢复后通知：GPT-4已恢复</text>

    <rect x="15" y="215" width="180" height="140" rx="6" fill="#fff3e0" stroke="#e65100"/>
    <text x="105" y="235" font-size="9" font-weight="bold" fill="#e65100" text-anchor="middle">Agent B 的 CB</text>
    <text x="30" y="255" font-size="8" fill="#666">• LLM API调用经过CB</text>
    <text x="30" y="273" font-size="8" fill="#666">• CB Open → 使用上次缓存输出</text>
    <text x="30" y="291" font-size="8" fill="#666">• CB Half-Open → 试探恢复</text>
    <text x="30" y="309" font-size="8" fill="#666">• 关键差异：B的缓存策略vs A的切换</text>
    <text x="30" y="327" font-size="8" fill="#666">• 通知编排器：当前使用缓存</text>

    <text x="15" y="380" font-size="9" fill="#888">关键：A和B的CB相互独立</text>
    <text x="15" y="397" font-size="9" fill="#888">避免单点CB影响所有Agent</text>
  </g>
</svg>
```

---

# 条目6：Agent死锁与循环检测

## 6.1 三种死锁/循环模式

| 模式 | 触发条件 | 表现 | 典型场景 |
|------|---------|------|---------|
| **对话循环** | A和B互相"求证"，形成无限对话 | "还有风险吗?" → "有的" → "哪些?" → "A/B/C" → "还有吗?" →... | AutoGen GroupChat, 无max_round限制 |
| **Handoff循环** | A→B→C→A形成环路 | Agent在环中传递控制权，永不终止 | Swarm handoff链路 |
| **图环路死锁** | 条件边在特定State下形成死循环 | Graph中的node持续被触发，永远不满足退出条件 | LangGraph条件边 |
| **等待死锁** | A等B的输出，B等A的输出，双方都在等 | 所有Agent都不活动 | 编排型架构中错误的依赖链 |

### 对话循环示例

```
审查员: "报告需补充A/B/C三点数据"
研究员: "已补充A/B/C数据"  (实际上没有补充——LLM推理出错)
审查员: "请确认A/B/C数据准确"
研究员: "A=10, B=20, C=30"  (编造的数据)
审查员: "请核实数据来源"
研究员: "数据来自内部资料"  (模糊回应)
审查员: "内部资料的具体名称?"
研究员: "2024年度报表"
审查员: "请确认是否包含A/B/C..."
→ 无限循环：审查员永远觉得不够，研究员永远有"解释"
```

## 6.2 检测策略

| 策略 | 原理 | 实现 | 适用 |
|------|------|------|------|
| **硬上限** | max_round / max_turns | 最简单的防循环机制 | 所有场景的基础防线 |
| **语义相似度检测** | 检测连续N轮对话的语义相似度，若>阈值(0.9)则判定为循环 | 计算embedding余弦相似度 | 对话型循环 |
| **图环路检测** | 在StateGraph构建时做静态分析，检测条件边可能形成的环路 | DFS/BFS遍历图 | LangGraph条件边 |
| **心跳超时** | 每个Agent定时发送心跳，超过N秒无心跳被标记为死锁 | Agent watchman进程 | 等待死锁 |

## 6.3 各框架内置防护

| 框架 | 循环防护 | 死锁防护 | 用户自定义 |
|------|---------|---------|-----------|
| **LangGraph** | recursion_limit(默认25) | 无（图结构下死锁概率低） | 可自定义 |
| **CrewAI** | 无内置循环防护 | 无 | 需自建（最常见痛点） |
| **AutoGen** | max_consecutive_auto_reply | 无 | 可自定义termination condition |
| **OpenAI Swarm** | 无 | 无 | 需自建 |
| **Dify** | 循环节点有max_iterations | 无 | 有限配置 |

**来源标注：** LangGraph官方文档 "Recursion Limit" (langchain.com)；AutoGen官方文档 "Termination Conditions" (microsoft.github.io/autogen)；Silberschatz et al., "Operating System Concepts" (10th ed, 2018), Ch7 "Deadlocks" — 经典死锁理论的Agent场景映射。

---

# 条目7（SVG-3）：四层容错架构全景

```svg
<svg viewBox="0 0 900 620" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .layer-label { font-size: 11px; font-weight: bold; fill: #333; }
      .small { font-size: 8px; fill: #666; }
    </style>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">四层容错架构全景</text>

  <!-- ===== 四层堆叠架构 ===== -->
  <!-- 第1层：重试层 -->
  <g transform="translate(30, 38)">
    <rect x="0" y="0" width="450" height="95" rx="8" fill="#e3f2fd" stroke="#1565c0" stroke-width="2"/>
    <text x="225" y="22" class="layer-label" text-anchor="middle" fill="#1565c0">① 重试层 (Retry Layer) → 条目2</text>
    <text x="20" y="42" font-size="9" fill="#333">职责：透明重试，让上层感知不到瞬时故障</text>
    <text x="20" y="58" font-size="8" fill="#666">• 指数退避+抖动(无同步风暴)</text>
    <text x="180" y="58" font-size="8" fill="#666">• 限流感知(Retry-After header)</text>
    <text x="20" y="73" font-size="8" fill="#666">• 幂等性保证(idempotency_key, task_id+version)</text>
    <text x="180" y="73" font-size="8" fill="#666">• 各框架：均缺乏内置→需自建retry wrapper</text>
    <text x="20" y="88" font-size="7" fill="#1976d2">适用：LLM超时(504)、429限流、网络抖动 | 不适用：幻觉、content_filter</text>
  </g>

  <!-- 第2层：熔断层 -->
  <g transform="translate(30, 150)">
    <rect x="0" y="0" width="450" height="95" rx="8" fill="#fff3e0" stroke="#ff9800" stroke-width="2"/>
    <text x="225" y="22" class="layer-label" text-anchor="middle" fill="#e65100">② 熔断层 (Circuit Breaker Layer) → 条目4/5</text>
    <text x="20" y="42" font-size="9" fill="#333">职责：快速失败，防止无效重试，保护系统资源</text>
    <text x="20" y="58" font-size="8" fill="#666">• 失败计数(5次/60s窗口)</text>
    <text x="180" y="58" font-size="8" fill="#666">• Closed→Open→Half-Open 状态流转</text>
    <text x="20" y="73" font-size="8" fill="#666">• per-Agent独立CB(避免单点CB影响全局)</text>
    <text x="180" y="73" font-size="8" fill="#666">• 各框架：均无内置 → 需外部CB基础设施</text>
    <text x="20" y="88" font-size="7" fill="#e65100">适用：LLM API持续失败、下游服务异常 | 不适用：偶发性超时(重试即可)</text>
  </g>

  <!-- 第3层：降级层 -->
  <g transform="translate(30, 262)">
    <rect x="0" y="0" width="450" height="95" rx="8" fill="#f3e5f5" stroke="#9c27b0" stroke-width="2"/>
    <text x="225" y="22" class="layer-label" text-anchor="middle" fill="#7b1fa2">③ 降级层 (Fallback Layer) → 条目8原则1</text>
    <text x="20" y="42" font-size="9" fill="#333">职责：在熔断期间或task超时后，提供降级的服务响应</text>
    <text x="20" y="58" font-size="8" fill="#666">• 模型降级：GPT-4→Claude→Gemini(成本优先链)</text>
    <text x="180" y="58" font-size="8" fill="#666">• 缓存降级：返回上次成功结果(标注"缓存结果")</text>
    <text x="20" y="73" font-size="8" fill="#666">• 部分结果：返回已完成步骤的结果(标注"不完整")</text>
    <text x="180" y="73" font-size="8" fill="#666">• 各框架：AutoGen支持多模型配置，其他需自建</text>
    <text x="20" y="88" font-size="7" fill="#7b1fa2">适用：CB Open期间、workflow超时、所有Agent无法完成任务</text>
  </g>

  <!-- 第4层：恢复层 -->
  <g transform="translate(30, 374)">
    <rect x="0" y="0" width="450" height="95" rx="8" fill="#e8f5e9" stroke="#4caf50" stroke-width="2"/>
    <text x="225" y="22" class="layer-label" text-anchor="middle" fill="#2e7d32">④ 恢复层 (Recovery Layer) → 维度三条目3 / 条目8原则4</text>
    <text x="20" y="42" font-size="9" fill="#333">职责：故障后从checkpoint恢复，避免全量重算</text>
    <text x="20" y="58" font-size="8" fill="#666">• 策略选择：last-good-checkpoint vs causal-consistent-snapshot</text>
    <text x="20" y="73" font-size="8" fill="#666">• 任务幂等重放：通过task_id+version防重/WAL日志标记已完成的步骤</text>
    <text x="20" y="88" font-size="8" fill="#666">• 恢复通知：心跳/事件发布/Agent Card重新注册通知其他Agent(见维度二)</text>
  </g>

  <!-- 层间关系 -->
  <text x="500" y="80" font-size="9" fill="#555">重试耗尽 → 触发CB</text>
  <line x1="485" y1="85" x2="500" y2="160" stroke="#555" stroke-width="1" marker-end="url(#aa)"/>
  <text x="500" y="200" font-size="9" fill="#555">CB Open → 路由降级</text>
  <line x1="485" y1="205" x2="500" y2="272" stroke="#555" stroke-width="1" marker-end="url(#aa)"/>
  <text x="500" y="330" font-size="9" fill="#555">降级后/任务失败 → 恢复</text>
  <line x1="485" y1="335" x2="500" y2="384" stroke="#555" stroke-width="1" marker-end="url(#aa)"/>
  <marker id="aa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5"><path d="M 0 0 L 10 5 L 0 10 z" fill="#555"/></marker>

  <!-- ===== 恢复层详情 ===== -->
  <g transform="translate(510, 374)">
    <text x="180" y="10" font-size="10" font-weight="bold" fill="#2e7d32" text-anchor="middle">恢复层关键决策</text>

    <text x="15" y="28" font-size="8" font-weight="bold" fill="#333">Checkpoint恢复策略</text>
    <text x="20" y="43" font-size="7" fill="#666">• last-good：回退到最近的healthy checkpoint(简单但有gap)</text>
    <text x="20" y="55" font-size="7" fill="#666">• causal-consistent：回退到故障点之前且保证因果一致性(复杂但无损)</text>
    <text x="20" y="67" font-size="7" fill="#666">• 选择依据：任务重要性↑→causal | 恢复速度优先↑→last-good</text>

    <text x="15" y="82" font-size="8" font-weight="bold" fill="#333">任务重放幂等性(→条目8 Idempotent Retry)</text>
    <text x="20" y="97" font-size="7" fill="#666">• task_id+version：每次重放时version+1，Worker检查是否已处理该版本</text>
    <text x="20" y="109" font-size="7" fill="#666">• WAL(Write-Ahead Log)：Agent执行步骤前先记录intent，恢复后跳过已记录的步骤</text>

    <text x="15" y="124" font-size="8" font-weight="bold" fill="#333">恢复通知机制(→维度二条目1/5)</text>
    <text x="20" y="139" font-size="7" fill="#666">• 心跳恢复：Agent恢复后重新发送心跳，Orch检测到心跳重启→重新注册</text>
    <text x="20" y="151" font-size="7" fill="#666">• 事件发布：Agent恢复后发布"AgentStatusChanged: AVAILABLE"事件</text>
    <text x="20" y="163" font-size="7" fill="#666">• Agent Card重新注册：A2A场景中，恢复后重新发布Card</text>
  </g>

  <!-- ===== 框架容错能力总览表 ===== -->
  <g transform="translate(30, 485)">
    <text x="420" y="10" font-size="11" font-weight="bold" fill="#333" text-anchor="middle">各框架容错内置能力汇总 (✓=内置 | △=部分/需定制 | ✗=无)</text>

    <rect x="0" y="16" width="100" height="18" fill="#16213e" rx="2"/><text x="50" y="28" text-anchor="middle" fill="#fff" font-size="8" font-weight="bold">框架</text>
    <rect x="105" y="16" width="105" height="18" fill="#1565c0" rx="2"/><text x="157" y="28" text-anchor="middle" fill="#fff" font-size="8">重试</text>
    <rect x="215" y="16" width="105" height="18" fill="#ff9800" rx="2"/><text x="267" y="28" text-anchor="middle" fill="#fff" font-size="8">熔断</text>
    <rect x="325" y="16" width="105" height="18" fill="#9c27b0" rx="2"/><text x="377" y="28" text-anchor="middle" fill="#fff" font-size="8">降级</text>
    <rect x="435" y="16" width="105" height="18" fill="#4caf50" rx="2"/><text x="487" y="28" text-anchor="middle" fill="#fff" font-size="8">恢复</text>
    <rect x="545" y="16" width="105" height="18" fill="#f44336" rx="2"/><text x="597" y="28" text-anchor="middle" fill="#fff" font-size="8">死锁检测</text>
    <rect x="655" y="16" width="180" height="18" fill="#546e7a" rx="2"/><text x="745" y="28" text-anchor="middle" fill="#fff" font-size="8">最大风险</text>

    <rect x="0" y="37" width="100" height="18" fill="#f5f5f5"/><text x="50" y="49" text-anchor="middle" font-size="8" font-weight="bold">LangGraph</text>
    <rect x="105" y="37" width="105" height="18" fill="#fff"/><text x="157" y="49" text-anchor="middle" font-size="8">△ (LangChain)</text>
    <rect x="215" y="37" width="105" height="18" fill="#fff"/><text x="267" y="49" text-anchor="middle" font-size="8">✗</text>
    <rect x="325" y="37" width="105" height="18" fill="#fff"/><text x="377" y="49" text-anchor="middle" font-size="8">△ (自建wrapper)</text>
    <rect x="435" y="37" width="105" height="18" fill="#e8f5e9"/><text x="487" y="49" text-anchor="middle" font-size="8" fill="#2e7d32">✓ Checkpointer</text>
    <rect x="545" y="37" width="105" height="18" fill="#fff3e0"/><text x="597" y="49" text-anchor="middle" font-size="8">△ recursion_limit</text>
    <rect x="655" y="37" width="180" height="18" fill="#fff"/><text x="745" y="49" text-anchor="middle" font-size="7">重试/熔断需全自建</text>

    <rect x="0" y="58" width="100" height="18" fill="#f5f5f5"/><text x="50" y="70" text-anchor="middle" font-size="8" font-weight="bold">CrewAI</text>
    <rect x="105" y="58" width="105" height="18" fill="#ffebee"/><text x="157" y="70" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="215" y="58" width="105" height="18" fill="#ffebee"/><text x="267" y="70" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="325" y="58" width="105" height="18" fill="#ffebee"/><text x="377" y="70" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="435" y="58" width="105" height="18" fill="#ffebee"/><text x="487" y="70" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="545" y="58" width="105" height="18" fill="#ffebee"/><text x="597" y="70" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="655" y="58" width="180" height="18" fill="#fff"/><text x="745" y="70" text-anchor="middle" font-size="7">全部需自建,产线最弱</text>

    <rect x="0" y="79" width="100" height="18" fill="#f5f5f5"/><text x="50" y="91" text-anchor="middle" font-size="8" font-weight="bold">AutoGen</text>
    <rect x="105" y="79" width="105" height="18" fill="#fff3e0"/><text x="157" y="91" text-anchor="middle" font-size="8">△ (agent级)</text>
    <rect x="215" y="79" width="105" height="18" fill="#ffebee"/><text x="267" y="91" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="325" y="79" width="105" height="18" fill="#fff3e0"/><text x="377" y="91" text-anchor="middle" font-size="8">△ (多LLM config)</text>
    <rect x="435" y="79" width="105" height="18" fill="#fff3e0"/><text x="487" y="91" text-anchor="middle" font-size="8">△ save_state</text>
    <rect x="545" y="79" width="105" height="18" fill="#fff3e0"/><text x="597" y="91" text-anchor="middle" font-size="8">△ max_round</text>
    <rect x="655" y="79" width="180" height="18" fill="#fff"/><text x="745" y="91" text-anchor="middle" font-size="7">对话循环风险高</text>

    <rect x="0" y="100" width="100" height="18" fill="#f5f5f5"/><text x="50" y="112" text-anchor="middle" font-size="8" font-weight="bold">Swarm</text>
    <rect x="105" y="100" width="105" height="18" fill="#ffebee"/><text x="157" y="112" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="215" y="100" width="105" height="18" fill="#ffebee"/><text x="267" y="112" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="325" y="100" width="105" height="18" fill="#ffebee"/><text x="377" y="112" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="435" y="100" width="105" height="18" fill="#ffebee"/><text x="487" y="112" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="545" y="100" width="105" height="18" fill="#ffebee"/><text x="597" y="112" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="655" y="100" width="180" height="18" fill="#fff"/><text x="745" y="112" text-anchor="middle" font-size="7">完全不适用产线</text>

    <rect x="0" y="121" width="100" height="18" fill="#f5f5f5"/><text x="50" y="133" text-anchor="middle" font-size="8" font-weight="bold">Dify</text>
    <rect x="105" y="121" width="105" height="18" fill="#e8f5e9"/><text x="157" y="133" text-anchor="middle" font-size="8" fill="#2e7d32">✓(节点级)</text>
    <rect x="215" y="121" width="105" height="18" fill="#ffebee"/><text x="267" y="133" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="325" y="121" width="105" height="18" fill="#fff3e0"/><text x="377" y="133" text-anchor="middle" font-size="8">△ (工作流状态)</text>
    <rect x="435" y="121" width="105" height="18" fill="#fff3e0"/><text x="487" y="133" text-anchor="middle" font-size="8">△ (管道状态恢复)</text>
    <rect x="545" y="121" width="105" height="18" fill="#fff3e0"/><text x="597" y="133" text-anchor="middle" font-size="8">△ (循环节点上限)</text>
    <rect x="655" y="121" width="180" height="18" fill="#fff"/><text x="745" y="133" text-anchor="middle" font-size="7">平台级限制,不可定制</text>
  </g>
</svg>
```

---

# 条目8：弹性设计原则

## 8.1 四大弹性原则

### 原则1：Graceful Degradation（优雅降级）

> "当某个Agent无法正常工作时，系统应返回力所能及的最好结果，而不是完全失败"

**策略表：**

| 当前状态 | 降级方案 | 例子 |
|---------|---------|------|
| GPT-4不可用 | 切换Claude/Gemini | "AI助手当前使用备用模型，响应质量可能略有下降" |
| 审查Agent超时 | 跳过审查步骤 | "以下内容未经AI审查，请注意核查" |
| 外部API(搜索)超时 | 返回"缺少外部数据"标注的本地知识 | "以下分析未包含实时数据" |
| 整个pipeline失败 | 返回已完成的部��结果 | "第1-3步已完成，第4步失败。请手动完成剩余部分" |

### 原则2：Partial Results（部分结果）

```
完整任务: 研究→分析→总结→美化
            ↓
Agent A(研究): ✅完成  →  产出"研究报告"
Agent B(分析): ✅完成  →  产出"分析报告"
Agent C(总结): ❌超时
Agent D(美化): ❌跳过(等待C)

→ 部分结果返回:
{
  "status": "partial",
  "completed_steps": ["研究", "分析"],
  "failed_step": "总结(LLM超时)",
  "artifacts": ["研究报告.pdf", "分析报告.pdf"],
  "suggestion": "请基于已完成部分手动完成总结"
}
```

### 原则3：Idempotent Retry（幂等重试）

> "同一操作执行N次，效果等同于执行1次"

**Agent场景的实现：**

```python
# 任务重放防重（恢复层的幂等基础）
def execute_task(task_id, version):
    if db.has_been_processed(task_id, version):
        return db.get_result(task_id)  # 返回已缓存的结果
    result = agent.execute(task)       # 执行任务
    db.mark_processed(task_id, version, result)
    return result
```

### 原则4：Compensating Actions（补偿操作）

> "当某个步骤失败后，需要清理已执行的副作用"

**Agent场景的补偿链：**

```
Agent A: 发送邮件通知用户 ✓ (副作用: 用户收到邮件)
Agent B: 处理用户订单      ✓
Agent C: 生成发票         ✗ 失败
→ 补偿操作:
  1. 撤销Agent B的订单处理(API调用撤销)
  2. 发送第二封邮件:"抱歉,上封通知有误,订单处理失败"
```

## 8.2 Agent Chaos Engineering（混沌工程）

### 当前状态

截至2025年中，尚**没有专门的Agent系统混沌测试工具**。但可以通过现有工具组合实现：

| 混沌实验 | 工具 | 注入方法 |
|---------|------|---------|
| LLM API故障 | 自定义代理(proxy)在LLM API前注入故障 | 随机返回429/504/超时 |
| Agent进程崩溃 | Kubernetes Chaos Mesh / kill -9 | 随机终止Agent Pod |
| 网络分区 | iptables规则阻断Agent间端口通信 | 隔离网络命名空间 |
| 消息丢失 | Kafka topic manipulation | 随机丢弃消息 |
| 状态损坏 | 手动修改checkpoint/数据库 | 注入不一致的状态数据 |

### 推荐的最小混沌测试套件

```
每周一次：
├─ LLM 504响应率提升至30% → 观察重试+CB行为
├─ 随机kill 1个Agent Pod → 观察恢复+任务重放
└─ 网络延迟注入500ms → 观察超时配置是否合理

每次部署前：
└─ LLM API完全不可用 → 观察降级链是否按预期执行
```

**来源标注：** Nygard, "Release It!" (2018), Ch3 "Stability Patterns"；AWS, "Reliability Pillar — AWS Well-Architected Framework" (2024)；Google, "Site Reliability Engineering" (O'Reilly, 2016), Ch21 "Handling Overload"；Basiri et al., "Chaos Engineering" (IEEE Software, 2016)；LangGraph官方文档 "Persistence" (langchain.com)。

---

# 维度五总结

## 产出清单

| 条目 | 内容 | 类型 | 来源标注 |
|------|------|------|----------|
| 1 | 多Agent故障模型：四层分类 + LLM幻觉独立子节 + 故障依赖链 | 概念框架 | 有 |
| 2 | 重试策略深度对比：五种梯度 + 框架支持 + 幂等性前提 | 工程实践 | 有 |
| 3 (SVG-1) | 故障传播链：蝴蝶效应可视化(T0→T3时间轴) | SVG | - |
| 4 | 超时与熔断：三层超时 + Circuit Breaker参数 | 工程实践 | 有 |
| 5 (SVG-2) | 熔断器状态机 + 多Agent per-Agent CB映射 | SVG | - |
| 6 | 死锁与循环检测：4种模式 + 检测策略 + 框架防护对比 | 工程问题 | 有 |
| 7 (SVG-3) | 四层容错架构全景：恢复层展开 + 框架容错总览表 | SVG | 有 |
| 8 | 弹性四原则 + 混沌工程最小套件 | 设计原则 | 有 |

## 关键结论

1. **LLM幻觉是多Agent系统最隐蔽的故障模式**——API返回200但内容错误，传统容错手段(重试/熔断/超时)对其无效，需要语义层防火墙
2. **四层故障通过依赖链级联放大**——一个Agent的LLM超时可能在30秒内导致整个编排链崩溃
3. **没有任何框架在生产级提供足够的容错机制**——重试/熔断/降级/恢复基本都需要自建或依赖外部基础设施
4. **Circuit Breaker必须per-Agent独立部署**——避免一个Agent的LLM API故障通过共享CB影响全系统
5. **幂等性是容错的前提条件**——没有幂等保证，重试和恢复都会产生副作用

---

*维度五完。待杠精审查后发掌柜暂存。*
