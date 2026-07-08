# 维度二：Agent间通信协议与消息机制 —— 它们怎么"说话"

> **前置依赖：** 本文假设读者已理解维度一的核心概念（LLM-native多Agent定义、六大架构模式、编排vs协作的区别）。多Agent系统不论采用Orch-Worker还是Peer-to-Peer，所有模式都建立在某种通信协议之上。本维度系统性拆解Agent间的通信机制——从传输层到语义层，从P2P对话到1:N广播。

---

# 条目1：Agent通信三层模型 —— 传输层 → 消息层 → 语义层

## 1.1 分层模型的理论来源

本分层模型并非凭空设计，它综合了两个经典参照：

| 参照 | 本模型映射 | 说明 |
|------|-----------|------|
| **FIPA ACL抽象栈**（FIPA, 2002） | 语义层 | FIPA定义了通信行为（Communicative Acts）作为语义层的基本单位——inform, request, propose, agree等。LLM Agent的语义层用自然语言承载了等价的意图表达，但比FIPA ACL更灵活（不限于预设CA类型） |
| **OSI七层模型简化** | 传输层 + 消息层 | OSI的物理层/数据链路层/网络层/传输层在Agent通信场景中合并为"传输层"（HTTP/TCP/gRPC）；OSI的表示层/会话层合并为"消息层"（序列化格式 + 会话管理）。应用层在Agent场景中被语义层取代 |

**为什么压缩为三层而非沿用OSI七层？** LLM Agent通信的核心矛盾不在物理层或网络层（这些被现代基础设施解决了），而在语义层——Agent如何理解对方的意图、如何保证消息的语义一致性。三层划分将讨论焦点集中在Agent特有的问题上，避免陷入网络协议的低层细节。

## 1.2 三层模型

```
┌──────────────────────────────────────────────────────┐
│  语义层（Semantic Layer）                             │
│  核心问题：Agent间如何进行有语义的对话？               │
│  承载方式：自然语言对话 / 结构化意图声明               │
│  挑战：LLM理解偏差、语义漂移、歧义消解                  │
│  参照：FIPA ACL 通信行为层（但用NL替代CA）              │
├──────────────────────────────────────────────────────┤
│  消息层（Message Layer）                              │
│  核心问题：消息如何编码、存储、路由？                   │
│  承载方式：JSON / Protobuf / TypedDict / Pydantic     │
│  挑战：schema演进、消息大小限制、多模态支持             │
│  参照：OSI 表示层（encoding）+ 会话层（session mgmt）   │
├──────────────────────────────────────────────────────┤
│  传输层（Transport Layer）                            │
│  核心问题：字节如何可靠传输？谁在通信？安全吗？          │
│  承载方式：HTTP / gRPC / WebSocket / SSE              │
│  挑战：延迟、可靠性、身份认证、传输加密                  │
│  参照：OSI 传输层+网络层（TCP/HTTP）                   │
└──────────────────────────────────────────────────────┘
```

## 1.3 各框架在哪层做差异化

| 框架 | 传输层 | 消息层 | 语义层 | 特色 |
|------|--------|--------|--------|------|
| **LangGraph** | HTTP（LangChain协议） | TypedDict/Pydantic State | 自然语言（Agent间通过State字段传递文本） | State作为中心化消息总线 |
| **CrewAI** | HTTP（框架内部RPC） | Pydantic BaseModel (Task.output) | 自然语言（角色扮演对话） | Task作为消息载体，强类型输出 |
| **AutoGen** | gRPC（分布式部署）/ HTTP | ChatMessage + TypedDict context | 自然语言（ConversableAgent对话） | 消息即对话，最接近纯语义通信 |
| **OpenAI Swarm** | HTTP（OpenAI API通道） | Context Variables (plain dict) | 自然语言 + system prompt切换 | 最简消息模型，context dict即状态 |
| **Google A2A** | gRPC/HTTP（标准协议） | JSON（Agent Card + Task + Message + Artifact） | 结构化意图 + 自然语言正文 | 唯一跨框架标准协议 |

## 1.4 传输层的安全基础

传输层不仅负责字节传输，还承担Agent间身份认证的基础责任。当前主流实践：

| 安全机制 | 说明 | 典型场景 |
|---------|------|---------|
| **Token/API Key** | 框架级认证，最常见的形式是LLM API Key承载Agent身份 | 同框架内Agent通信（LangChain/CrewAI/AutoGen） |
| **mTLS 双向证书** | 双方需持有可信CA签发的证书 | 跨组织联邦集群、生产环境Agent间通信 |
| **A2A Agent Card 签名** | Agent Card 包含公钥/证书，用于声明和验证Agent身份 | 跨组织A2A协议通信 |
| **TLS 传输加密** | 所有生产环境Agent通信的基础要求 | 无例外——明文Agent通信是不可接受的 |

> 以上仅为基础简述。完整的认证体系（OAuth2/API Gateway/服务网格）、授权模型（RBAC/ABAC/Agent级权限）、审计日志和安全事件响应机制，见**维度六：Agent系统的安全与治理**。

**来源标注：** FIPA, "FIPA ACL Message Structure Specification" (SC00061G, 2002)；FIPA, "FIPA Communicative Act Library Specification" (SC00037J, 2002)；ISO/IEC 7498-1:1994 "OSI Basic Reference Model"；Google, "A2A Protocol Specification" (2025), Security Considerations section。

---

# 条目2：自然语言 vs 结构化 vs 半结构化通信

## 2.1 三种通信模式的本质

| 维度 | 纯自然语言 | 结构化消息 | 半结构化通信 |
|------|-----------|-----------|-------------|
| **示例** | "我觉得这个方案可行，但有三个风险..." | `{"action":"approve","score":0.85,"risks":["成本","时间","质量"]}` | LLM推理后输出 `{"decision":"approve","reasoning":"根据成本分析..."}` |
| **灵活性** | ★★★★★ 极高 | ★★☆☆☆ 低 | ★★★★☆ 高 |
| **可解析性** | ★☆☆☆☆ 需另一LLM解析 | ★★★★★ 程序直接解析 | ★★★★☆ 字段可解析+文本需LLM |
| **类型安全** | 无 | 强（schema约束） | 中等（字段有schema，reasoning无） |
| **跨Agent互操作** | 差（各Agent理解可能不同） | 好（共享schema） | 中（字段互操作，文本有偏差风险） |
| **典型实现** | AutoGen Two-Agent纯对话 | MCP Tool Schema | CrewAI Task(output_pydantic) |

## 2.2 半结构化通信：产线最常见的实践

纯自然语言和纯结构化是两个极端，产线中最常见的实践是**半结构化通信**——LLM用自然语言推理，但最终输出遵循预定义的schema。这是LLM Agent独有的通信模式，也是它在灵活性（利用LLM推理能力）和可靠性（利用schema约束）之间找到的最佳平衡点。

**工作流程：**
```
Agent A（推理阶段）                  Agent B（接收阶段）
"分析数据后发现两个趋势...     →    {"trends":[{"name":"增长","confidence":0.9},
如果增长预测成立，建议..."                {"name":"波动","confidence":0.7}],
                                         "recommendation":"谨慎增持",
                                         "reasoning":"基于Q3营收数据的分析..."}
```

**关键设计原则：**
1. **字段是schema的，内容可包含自然语言**——例如`reasoning`字段是string类型但内容为自然语言
2. **schema版本管理**——当Agent升级后输出新字段，老Agent需要向后兼容
3. **fallback机制**——当LLM输出无法满足schema时，降级为纯自然语言+人工干预

## 2.3 选择决策树

```
你需要Agent间通信：         推荐模式：
├─ 固定流程、需要程序解析    → 结构化消息（JSON schema / Protobuf）
├─ 创意发散、开放式讨论      → 纯自然语言对话
├─ 两者都需要（产线最常见）  → 半结构化：schema定义关键输出字段，reasoning自然语言
└─ 跨组织互操作             → 结构化+标准协议（A2A）
```

**来源标注：** CrewAI官方文档 "Task Output" (docs.crewai.com)；AutoGen官方文档 "ConversableAgent" (microsoft.github.io/autogen)；Anthropic, "MCP Specification — Tool Schema" (modelcontextprotocol.io)；Shavit et al., "Practices for Governing Agentic AI Systems" (OpenAI, 2023)。

---

# 条目3：主流框架消息格式对比

## 3.1 结构化维度对比表

| 框架 | 消息格式 | 最大体量 | 可嵌套 | 多模态 | 类型系统 | 流式支持 |
|------|---------|---------|--------|--------|---------|---------|
| **LangGraph** | State (dict + Pydantic) | 受LLM上下文窗口限制 (128K-1M tokens) | 是（structured output嵌套对象/列表） | 文本为主，通过字段引用外部资源URL | Pydantic / TypedDict | 是（StateUpdate + streaming graph events） |
| **CrewAI** | Task.output (Pydantic BaseModel) | 受LLM上下文窗口限制 | 否（单层BaseModel） | 文本 | Pydantic（强类型，output_pydantic属性） | 否（CrewAI返回完整结果） |
| **AutoGen** | ChatMessage (dict) | 受LLM上下文窗口限制 | 是（嵌套对话历史、inner monologue） | 文本 + 图片（多模态Agent） | TypedDict / 弱约束 | 是（ConversableAgent streaming reply） |
| **OpenAI Swarm** | Context Variables (plain dict) | 受LLM上下文窗口限制 | 否（flat key-value） | 文本 | 无（plain Python dict） | 否（Swarm设计偏向simple demo） |
| **Google A2A** | Task + Message + Artifact (JSON) | 协议不设限，由实现定义 | 是（Task嵌套subtask，Message嵌套thread） | 是（Artifact支持任意MIME type） | JSON Schema（Agent Card声明） | 是（SSE for task events） |

## 3.2 各框架消息格式的关键限制

| 框架 | 关键限制 |
|------|---------|
| **LangGraph** | State必须是JSON-serializable（如果用checkpointer持久化）；大规模State的序列化/反序列化是性能瓶颈 |
| **CrewAI** | Task.output不支持流式，Agent需要等待整个任务完成后才能把结果传给下一个Agent；不适合需要实时交互的长任务 |
| **AutoGen** | ChatMessage结构灵活但缺乏强制schema约束；Agent间可能产生无限循环对话（需设置max_round限制） |
| **OpenAI Swarm** | Context Variables是plain dict，没有类型检查，无法在编译时发现消息格式错误 |
| **Google A2A** | 协议本身功能完备但生态系统仍在早期（2025年发布），生产环境的中间件/监控/负载均衡工具链不成熟 |

## 3.3 消息格式选择建议

| 场景 | 推荐框架/格式 | 原因 |
|------|-------------|------|
| 需要图状态管理的复杂流程 | LangGraph State | State作为统一消息总线，支持checkpoint和human-in-the-loop |
| 快速原型、简单多Agent流水线 | CrewAI Task | 最小消息设计，学习曲线低 |
| 灵活的多Agent对话、研究实验 | AutoGen ChatMessage | 消息模型最接近纯语义通信 |
| 快速demo、概念验证 | OpenAI Swarm | 极简消息模型 |
| 跨组织互操作 | Google A2A | 唯一跨框架标准，Agent Card自描述 |

**来源标注：** LangGraph官方文档 "State Management" (langchain.com)；CrewAI官方文档 "Tasks" / "Output Pydantic" (docs.crewai.com)；AutoGen官方文档 "ChatMessage" / "Streaming" (microsoft.github.io/autogen)；OpenAI Swarm README (github.com/openai/swarm)；Google, "A2A Protocol Specification — Message Types" (2025)。

---

# 条目4a（SVG-1）：点对点通信流 —— 四种模式对比

```svg
<svg viewBox="0 0 900 580" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; }
      .small { font-size: 9px; fill: #666; }
      .agent-a { fill: #1565c0; stroke: none; rx: 4; }
      .agent-b { fill: #e65100; stroke: none; rx: 4; }
      .agent-text { font-size: 9px; fill: #fff; text-anchor: middle; font-weight: bold; }
      .msg-box { fill: #e3f2fd; stroke: #90caf9; stroke-width: 1; rx: 4; }
      .msg-text { font-size: 8px; fill: #333; }
      .delay-text { font-size: 8px; fill: #e53935; }
      .pro { font-size: 8px; fill: #2e7d32; }
      .con { font-size: 8px; fill: #c62828; }
    </style>
    <marker id="arrowBlue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#1565c0"/>
    </marker>
    <marker id="arrowOrange" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#e65100"/>
    </marker>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">点对点通信流：四种模式时序对比</text>

  <!-- ===== 模式1：轮询 ===== -->
  <g transform="translate(10, 40)">
    <rect x="0" y="0" width="210" height="250" rx="6" fill="none" stroke="#ddd"/>
    <text x="105" y="18" class="label" text-anchor="middle">① 轮询 (Polling)</text>

    <!-- Agent A -->
    <rect x="5" y="35" width="55" height="22" class="agent-a"/><text x="32" y="50" class="agent-text">Agent A</text>
    <!-- Agent B -->
    <rect x="150" y="35" width="55" height="22" class="agent-b"/><text x="177" y="50" class="agent-text">Agent B</text>

    <!-- Messages -->
    <rect x="65" y="65" width="140" height="16" class="msg-box"/><text x="135" y="76" class="msg-text">请求: status?</text>
    <line x1="60" y1="73" x2="65" y2="73" stroke="#1565c0" stroke-width="1" marker-end="url(#arrowBlue)"/>

    <rect x="65" y="88" width="140" height="16" class="msg-box"/><text x="135" y="99" class="msg-text">响应: not ready</text>
    <line x1="205" y1="96" x2="210" y2="96" stroke="#e65100" stroke-width="1" marker-end="url(#arrowOrange)"/>

    <text x="105" y="116" text-anchor="middle" class="delay-text">⏱ 等待间隔</text>

    <rect x="65" y="128" width="140" height="16" class="msg-box"/><text x="135" y="139" class="msg-text">请求: status?</text>
    <line x1="60" y1="136" x2="65" y2="136" stroke="#1565c0" stroke-width="1" marker-end="url(#arrowBlue)"/>

    <rect x="65" y="151" width="140" height="16" class="msg-box"/><text x="135" y="162" class="msg-text">响应: ready! 结果=xxx</text>
    <line x1="205" y1="159" x2="210" y2="159" stroke="#e65100" stroke-width="1" marker-end="url(#arrowOrange)"/>

    <line x1="60" y1="46" x2="60" y2="175" stroke="#1565c0" stroke-width="0.5" stroke-dasharray="2,2"/>
    <line x1="210" y1="46" x2="210" y2="175" stroke="#e65100" stroke-width="0.5" stroke-dasharray="2,2"/>

    <text x="105" y="190" text-anchor="middle" class="pro">✓ 简单、无状态</text>
    <text x="105" y="203" text-anchor="middle" class="con">✗ 轮询间隔=延迟、浪费带宽</text>
    <text x="105" y="220" text-anchor="middle" class="small">适用：短任务、不确定完成时间</text>
  </g>

  <!-- ===== 模式2：回调 ===== -->
  <g transform="translate(230, 40)">
    <rect x="0" y="0" width="210" height="250" rx="6" fill="none" stroke="#ddd"/>
    <text x="105" y="18" class="label" text-anchor="middle">② 回调 (Callback)</text>

    <rect x="5" y="35" width="55" height="22" class="agent-a"/><text x="32" y="50" class="agent-text">Agent A</text>
    <rect x="150" y="35" width="55" height="22" class="agent-b"/><text x="177" y="50" class="agent-text">Agent B</text>

    <rect x="65" y="65" width="140" height="16" class="msg-box"/><text x="135" y="76" class="msg-text">任务: do_work + callback_url</text>
    <line x1="60" y1="73" x2="65" y2="73" stroke="#1565c0" stroke-width="1" marker-end="url(#arrowBlue)"/>

    <text x="105" y="97" text-anchor="middle" class="small">Agent B 异步处理中...</text>
    <text x="105" y="112" text-anchor="middle" class="small">Agent A 空闲等待</text>

    <rect x="65" y="128" width="140" height="16" class="msg-box"/><text x="135" y="139" class="msg-text">回调: 结果=xxx, 状态=done</text>
    <line x1="205" y1="136" x2="210" y2="136" stroke="#e65100" stroke-width="1" marker-end="url(#arrowOrange)"/>

    <line x1="60" y1="46" x2="60" y2="165" stroke="#1565c0" stroke-width="0.5" stroke-dasharray="2,2"/>
    <line x1="210" y1="46" x2="210" y2="165" stroke="#e65100" stroke-width="0.5" stroke-dasharray="2,2"/>

    <text x="105" y="190" text-anchor="middle" class="pro">✓ 零轮询延迟、节省带宽</text>
    <text x="105" y="203" text-anchor="middle" class="con">✗ 需要Agent A有可访问endpoint</text>
    <text x="105" y="220" text-anchor="middle" class="small">适用：长任务、Agent A有公网IP</text>
  </g>

  <!-- ===== 模式3：事件驱动 ===== -->
  <g transform="translate(450, 40)">
    <rect x="0" y="0" width="210" height="250" rx="6" fill="none" stroke="#ddd"/>
    <text x="105" y="18" class="label" text-anchor="middle">③ 事件驱动 (Event-Driven)</text>

    <rect x="5" y="35" width="55" height="22" class="agent-a"/><text x="32" y="50" class="agent-text">Agent A</text>
    <rect x="150" y="35" width="55" height="22" class="agent-b"/><text x="177" y="50" class="agent-text">Agent B</text>

    <!-- Event Bus -->
    <rect x="75" y="60" width="60" height="14" fill="#f5f5f5" stroke="#999" stroke-width="0.5" rx="2"/>
    <text x="105" y="70" text-anchor="middle" font-size="7" fill="#888">Event Bus (SSE/WS)</text>

    <rect x="65" y="82" width="140" height="16" class="msg-box"/>
    <text x="135" y="93" class="msg-text">subscribe: task_complete.#</text>
    <line x1="55" y1="90" x2="65" y2="90" stroke="#1565c0" stroke-width="0.8" marker-end="url(#arrowBlue)"/>

    <rect x="65" y="105" width="140" height="16" class="msg-box"/>
    <text x="135" y="116" class="msg-text">publish: task_complete.123</text>
    <line x1="210" y1="113" x2="220" y2="113" stroke="#e65100" stroke-width="0.8" marker-end="url(#arrowOrange)"/>

    <text x="105" y="138" text-anchor="middle" font-size="8" fill="#888">Event Bus 自动路由给订阅者</text>

    <rect x="65" y="150" width="140" height="16" class="msg-box"/>
    <text x="135" y="161" class="msg-text">deliver: task_complete.123</text>
    <line x1="55" y1="158" x2="65" y2="158" stroke="#1565c0" stroke-width="0.8" marker-end="url(#arrowBlue)"/>

    <text x="105" y="190" text-anchor="middle" class="pro">✓ 解耦、多订阅者、实时</text>
    <text x="105" y="203" text-anchor="middle" class="con">✗ 需事件总线基础设施</text>
    <text x="105" y="220" text-anchor="middle" class="small">适用：异步解耦、多Agent监听</text>
  </g>

  <!-- ===== 模式4：流式 ===== -->
  <g transform="translate(670, 40)">
    <rect x="0" y="0" width="210" height="250" rx="6" fill="none" stroke="#ddd"/>
    <text x="105" y="18" class="label" text-anchor="middle">④ 流式 (Streaming)</text>

    <rect x="5" y="35" width="55" height="22" class="agent-a"/><text x="32" y="50" class="agent-text">Agent A</text>
    <rect x="150" y="35" width="55" height="22" class="agent-b"/><text x="177" y="50" class="agent-text">Agent B</text>

    <rect x="65" y="65" width="140" height="16" class="msg-box"/>
    <text x="135" y="76" class="msg-text">stream: generate_report</text>
    <line x1="60" y1="73" x2="65" y2="73" stroke="#1565c0" stroke-width="1" marker-end="url(#arrowBlue)"/>

    <!-- Stream chunks -->
    <rect x="65" y="88" width="100" height="12" class="msg-box" fill="#e8f5e9" stroke="#a5d6a7"/><text x="115" y="97" class="msg-text" font-size="7">chunk1: "根据分析..."</text>
    <line x1="205" y1="94" x2="210" y2="94" stroke="#2e7d32" stroke-width="0.5"/>

    <rect x="65" y="104" width="100" height="12" class="msg-box" fill="#e8f5e9" stroke="#a5d6a7"/><text x="115" y="113" class="msg-text" font-size="7">chunk2: "数据显示..."</text>
    <line x1="205" y1="110" x2="210" y2="110" stroke="#2e7d32" stroke-width="0.5"/>

    <rect x="65" y="120" width="100" height="12" class="msg-box" fill="#e8f5e9" stroke="#a5d6a7"/><text x="115" y="129" class="msg-text" font-size="7">chunk3: "建议方案..."</text>
    <line x1="205" y1="126" x2="210" y2="126" stroke="#2e7d32" stroke-width="0.5"/>

    <rect x="65" y="140" width="140" height="16" class="msg-box" fill="#fff3e0" stroke="#ffcc80"/><text x="135" y="151" class="msg-text" font-size="7">[DONE] stream结束</text>
    <line x1="205" y1="148" x2="210" y2="148" stroke="#e65100" stroke-width="1"/>

    <text x="105" y="190" text-anchor="middle" class="pro">✓ 首字延迟低、渐进式呈现</text>
    <text x="105" y="203" text-anchor="middle" class="con">✗ 连接需保持、断线重连复杂</text>
    <text x="105" y="220" text-anchor="middle" class="small">适用：长文本生成、实时交互</text>
  </g>

  <!-- ===== 底部对比总结 ===== -->
  <g transform="translate(10, 305)">
    <text x="440" y="12" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">四种通信流模式对比总结</text>

    <rect x="0" y="20" width="140" height="22" fill="#16213e" rx="2"/><text x="70" y="34" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">对比维度</text>
    <rect x="145" y="20" width="175" height="22" fill="#1565c0" rx="2"/><text x="232" y="34" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">① 轮询</text>
    <rect x="325" y="20" width="175" height="22" fill="#e65100" rx="2"/><text x="412" y="34" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">② 回调</text>
    <rect x="505" y="20" width="175" height="22" fill="#4caf50" rx="2"/><text x="592" y="34" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">③ 事件驱动</text>
    <rect x="685" y="20" width="175" height="22" fill="#9c27b0" rx="2"/><text x="772" y="34" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">④ 流式</text>

    <rect x="0" y="45" width="140" height="20" fill="#f5f5f5"/><text x="70" y="58" text-anchor="middle" font-size="8">延迟</text>
    <rect x="145" y="45" width="175" height="20" fill="#fafafa"/><text x="232" y="58" text-anchor="middle" font-size="8">高（轮询间隔）</text>
    <rect x="325" y="45" width="175" height="20" fill="#fafafa"/><text x="412" y="58" text-anchor="middle" font-size="8">低（事件触发）</text>
    <rect x="505" y="45" width="175" height="20" fill="#fafafa"/><text x="592" y="58" text-anchor="middle" font-size="8">极低（实时推送）</text>
    <rect x="685" y="45" width="175" height="20" fill="#fafafa"/><text x="772" y="58" text-anchor="middle" font-size="8">极低（首字延迟）</text>

    <rect x="0" y="68" width="140" height="20" fill="#f5f5f5"/><text x="70" y="81" text-anchor="middle" font-size="8">Agent A要求</text>
    <rect x="145" y="68" width="175" height="20" fill="#fafafa"/><text x="232" y="81" text-anchor="middle" font-size="8">需轮询逻辑</text>
    <rect x="325" y="68" width="175" height="20" fill="#fafafa"/><text x="412" y="81" text-anchor="middle" font-size="8">需公网endpoint</text>
    <rect x="505" y="68" width="175" height="20" fill="#fafafa"/><text x="592" y="81" text-anchor="middle" font-size="8">需订阅逻辑</text>
    <rect x="685" y="68" width="175" height="20" fill="#fafafa"/><text x="772" y="81" text-anchor="middle" font-size="8">需流处理</text>

    <rect x="0" y="91" width="140" height="20" fill="#f5f5f5"/><text x="70" y="104" text-anchor="middle" font-size="8">LLM Agent适用</text>
    <rect x="145" y="91" width="175" height="20" fill="#fafafa"/><text x="232" y="104" text-anchor="middle" font-size="8" fill="#c62828">差（LLM慢任务不适合）</text>
    <rect x="325" y="91" width="175" height="20" fill="#fafafa"/><text x="412" y="104" text-anchor="middle" font-size="8" fill="#f57c00">中（基础设施要求高）</text>
    <rect x="505" y="91" width="175" height="20" fill="#fafafa"/><text x="592" y="104" text-anchor="middle" font-size="8" fill="#2e7d32">好（解耦+实时）</text>
    <rect x="685" y="91" width="175" height="20" fill="#fafafa"/><text x="772" y="104" text-anchor="middle" font-size="8" fill="#2e7d32">极好（LLM天然流式）</text>

    <rect x="0" y="114" width="140" height="20" fill="#f5f5f5"/><text x="70" y="127" text-anchor="middle" font-size="8">代表框架</text>
    <rect x="145" y="114" width="175" height="20" fill="#fafafa"/><text x="232" y="127" text-anchor="middle" font-size="8">CrewAI(非流式返回)</text>
    <rect x="325" y="114" width="175" height="20" fill="#fafafa"/><text x="412" y="127" text-anchor="middle" font-size="8">A2A(webhook回调)</text>
    <rect x="505" y="114" width="175" height="20" fill="#fafafa"/><text x="592" y="127" text-anchor="middle" font-size="8">AutoGen (pub/sub)</text>
    <rect x="685" y="114" width="175" height="20" fill="#fafafa"/><text x="772" y="127" text-anchor="middle" font-size="8">LangGraph/AutoGen</text>
  </g>
</svg>
```

---

# 条目4b（SVG-2）：一对多通信模式 —— 广播/组播/Pub-Sub

```svg
<svg viewBox="0 0 900 540" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; }
      .small { font-size: 9px; fill: #666; }
      .orch-box { fill: #e94560; stroke: none; rx: 4; }
      .worker-box { fill: #16213e; stroke: none; rx: 4; }
      .topic-box { fill: #1565c0; stroke: none; rx: 4; }
      .agent-text { font-size: 9px; fill: #fff; text-anchor: middle; }
    </style>
    <marker id="arrRed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#e94560"/>
    </marker>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">一对多通信模式</text>

  <!-- ===== 广播 ===== -->
  <g transform="translate(10, 40)">
    <rect x="0" y="0" width="280" height="260" rx="6" fill="none" stroke="#ddd"/>
    <text x="140" y="18" class="label" text-anchor="middle">① 广播 (Broadcast)</text>
    <text x="140" y="32" class="small" text-anchor="middle">所有Worker收到相同消息</text>

    <rect x="90" y="42" width="100" height="24" class="orch-box"/><text x="140" y="58" class="agent-text">Orchestrator</text>

    <rect x="10" y="100" width="70" height="22" class="worker-box"/><text x="45" y="114" class="agent-text">Worker A</text>
    <rect x="105" y="100" width="70" height="22" class="worker-box"/><text x="140" y="114" class="agent-text">Worker B</text>
    <rect x="200" y="100" width="70" height="22" class="worker-box"/><text x="235" y="114" class="agent-text">Worker C</text>

    <line x1="140" y1="66" x2="55" y2="100" stroke="#e94560" stroke-width="1.5" marker-end="url(#arrRed)"/>
    <line x1="140" y1="66" x2="155" y2="100" stroke="#e94560" stroke-width="1.5" marker-end="url(#arrRed)"/>
    <line x1="140" y1="66" x2="245" y2="100" stroke="#e94560" stroke-width="1.5" marker-end="url(#arrRed)"/>

    <text x="140" y="145" text-anchor="middle" font-size="9" fill="#333" font-weight="bold">框架支持度</text>
    <rect x="20" y="155" width="100" height="18" rx="2" fill="#e8f5e9"/><text x="70" y="167" text-anchor="middle" font-size="8" fill="#2e7d32">LangGraph ✓</text>
    <rect x="160" y="155" width="100" height="18" rx="2" fill="#e8f5e9"/><text x="210" y="167" text-anchor="middle" font-size="8" fill="#2e7d32">AutoGen ✓</text>
    <rect x="20" y="178" width="100" height="18" rx="2" fill="#ffebee"/><text x="70" y="190" text-anchor="middle" font-size="8" fill="#c62828">CrewAI ✗</text>
    <rect x="160" y="178" width="100" height="18" rx="2" fill="#ffebee"/><text x="210" y="190" text-anchor="middle" font-size="8" fill="#c62828">Swarm ✗</text>

    <text x="140" y="215" text-anchor="middle" font-size="8" fill="#888">LangGraph: fan-out via conditional edges</text>
    <text x="140" y="230" text-anchor="middle" font-size="8" fill="#888">AutoGen: GroupChat天然广播</text>
  </g>

  <!-- ===== 组播 ===== -->
  <g transform="translate(305, 40)">
    <rect x="0" y="0" width="280" height="260" rx="6" fill="none" stroke="#ddd"/>
    <text x="140" y="18" class="label" text-anchor="middle">② 组播/定向分发 (Multicast)</text>
    <text x="140" y="32" class="small" text-anchor="middle">基于角色/能力定向分发</text>

    <rect x="50" y="42" width="100" height="24" class="orch-box"/><text x="100" y="58" class="agent-text">Orch</text>
    <rect x="5" y="100" width="60" height="22" class="worker-box"/><text x="35" y="114" class="agent-text">A(分析)</text>
    <rect x="110" y="100" width="60" height="22" class="worker-box"/><text x="140" y="114" class="agent-text">B(分析)</text>
    <rect x="215" y="100" width="60" height="22" class="worker-box" fill="#546e7a"/><text x="245" y="114" class="agent-text">C(编码)</text>
    <text x="215" y="134" font-size="7" fill="#546e7a" text-anchor="middle">不接收</text>

    <line x1="85" y1="66" x2="40" y2="100" stroke="#e94560" stroke-width="1.5" marker-end="url(#arrRed)"/>
    <line x1="120" y1="66" x2="145" y2="100" stroke="#e94560" stroke-width="1.5" marker-end="url(#arrRed)"/>
    <text x="100" y="86" font-size="8" fill="#e94560" font-weight="bold">topic: "分析任务"</text>

    <text x="140" y="155" text-anchor="middle" font-size="9" fill="#333" font-weight="bold">实现方式</text>
    <text x="20" y="175" font-size="8" fill="#666">LangGraph: StateGraph + filter</text>
    <text x="20" y="190" font-size="8" fill="#666">AutoGen: agent selection</text>
    <text x="20" y="205" font-size="8" fill="#666">CrewAI: sequential(非1:N)</text>
    <text x="20" y="220" font-size="8" fill="#666">Swarm: 不支持</text>
  </g>

  <!-- ===== 发布订阅 ===== -->
  <g transform="translate(600, 40)">
    <rect x="0" y="0" width="280" height="260" rx="6" fill="none" stroke="#ddd"/>
    <text x="140" y="18" class="label" text-anchor="middle">③ 发布订阅 (Pub/Sub)</text>
    <text x="140" y="32" class="small" text-anchor="middle">Topic-based解耦 + 实时推送</text>

    <!-- Topic -->
    <rect x="85" y="42" width="110" height="24" class="topic-box" rx="12"/><text x="140" y="58" class="agent-text">Topic: task.status</text>

    <!-- Publisher -->
    <rect x="10" y="12" width="65" height="22" class="orch-box" fill="#16213e"/><text x="42" y="26" class="agent-text">Publisher A</text>
    <line x1="50" y1="34" x2="120" y2="42" stroke="#1565c0" stroke-width="1"/>

    <!-- Subscribers -->
    <rect x="10" y="100" width="70" height="22" class="worker-box"/><text x="45" y="114" class="agent-text">Sub A</text>
    <rect x="105" y="100" width="70" height="22" class="worker-box"/><text x="140" y="114" class="agent-text">Sub B</text>
    <rect x="200" y="100" width="70" height="22" class="worker-box"/><text x="235" y="114" class="agent-text">Sub C</text>

    <line x1="120" y1="66" x2="55" y2="100" stroke="#1565c0" stroke-width="1" stroke-dasharray="3,2"/>
    <line x1="120" y1="66" x2="155" y2="100" stroke="#1565c0" stroke-width="1" stroke-dasharray="3,2"/>
    <line x1="120" y1="66" x2="245" y2="100" stroke="#1565c0" stroke-width="1" stroke-dasharray="3,2"/>
    <text x="160" y="86" font-size="8" fill="#1565c0">event routing</text>

    <text x="140" y="155" text-anchor="middle" font-size="9" fill="#333" font-weight="bold">LLM Agent场景映射</text>
    <text x="20" y="175" font-size="8" fill="#666">Publisher = Orch发布任务状态变更</text>
    <text x="20" y="190" font-size="8" fill="#666">Sub = 监听特定task的监控Agent</text>
    <text x="20" y="205" font-size="8" fill="#666">Topic = task.category / task.id</text>
    <text x="20" y="220" font-size="8" fill="#666">A2A: SSE推送task events</text>
  </g>

  <!-- ===== 底部：框架1:N支持度总表 ===== -->
  <g transform="translate(10, 315)">
    <text x="440" y="15" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">各框架对1:N通信的支持度总表</text>

    <rect x="0" y="25" width="120" height="22" fill="#16213e" rx="2"/><text x="60" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">框架</text>
    <rect x="125" y="25" width="150" height="22" fill="#e94560" rx="2"/><text x="200" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">广播</text>
    <rect x="280" y="25" width="150" height="22" fill="#1565c0" rx="2"/><text x="355" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">组播/定向</text>
    <rect x="435" y="25" width="150" height="22" fill="#2e7d32" rx="2"/><text x="510" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">Pub/Sub</text>
    <rect x="590" y="25" width="140" height="22" fill="#546e7a" rx="2"/><text x="660" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">实现方式</text>
    <rect x="735" y="25" width="145" height="22" fill="#546e7a" rx="2"/><text x="807" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">限制</text>

    <rect x="0" y="50" width="120" height="20" fill="#f5f5f5"/><text x="60" y="63" text-anchor="middle" font-size="8" font-weight="bold">LangGraph</text>
    <rect x="125" y="50" width="150" height="20" fill="#e8f5e9"/><text x="200" y="63" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (fan-out条件边)</text>
    <rect x="280" y="50" width="150" height="20" fill="#e8f5e9"/><text x="355" y="63" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (State + filter)</text>
    <rect x="435" y="50" width="150" height="20" fill="#fff3e0"/><text x="510" y="63" text-anchor="middle" font-size="8" fill="#f57c00">△ (graph event emit)</text>
    <rect x="590" y="50" width="140" height="20" fill="#fafafa"/><text x="660" y="63" text-anchor="middle" font-size="8">ConditionalEdge + filter</text>
    <rect x="735" y="50" width="145" height="20" fill="#fafafa"/><text x="807" y="63" text-anchor="middle" font-size="7">fan-out节点最多并行N</text>

    <rect x="0" y="73" width="120" height="20" fill="#f5f5f5"/><text x="60" y="86" text-anchor="middle" font-size="8" font-weight="bold">AutoGen</text>
    <rect x="125" y="73" width="150" height="20" fill="#e8f5e9"/><text x="200" y="86" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (GroupChat天然)</text>
    <rect x="280" y="73" width="150" height="20" fill="#e8f5e9"/><text x="355" y="86" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (speaker selection)</text>
    <rect x="435" y="73" width="150" height="20" fill="#fff3e0"/><text x="510" y="86" text-anchor="middle" font-size="8" fill="#f57c00">△ (需自定义pub/sub)</text>
    <rect x="590" y="73" width="140" height="20" fill="#fafafa"/><text x="660" y="86" text-anchor="middle" font-size="8">GroupChatManager调度</text>
    <rect x="735" y="73" width="145" height="20" fill="#fafafa"/><text x="807" y="86" text-anchor="middle" font-size="7">无内置fan-out并行</text>

    <rect x="0" y="96" width="120" height="20" fill="#f5f5f5"/><text x="60" y="109" text-anchor="middle" font-size="8" font-weight="bold">CrewAI</text>
    <rect x="125" y="96" width="150" height="20" fill="#ffebee"/><text x="200" y="109" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="280" y="96" width="150" height="20" fill="#fff3e0"/><text x="355" y="109" text-anchor="middle" font-size="8" fill="#f57c00">△ (sequential+多crew)</text>
    <rect x="435" y="96" width="150" height="20" fill="#ffebee"/><text x="510" y="109" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="590" y="96" width="140" height="20" fill="#fafafa"/><text x="660" y="109" text-anchor="middle" font-size="8">sequential默认串行</text>
    <rect x="735" y="96" width="145" height="20" fill="#fafafa"/><text x="807" y="109" text-anchor="middle" font-size="7">无原生1:N机制</text>

    <rect x="0" y="119" width="120" height="20" fill="#f5f5f5"/><text x="60" y="132" text-anchor="middle" font-size="8" font-weight="bold">OpenAI Swarm</text>
    <rect x="125" y="119" width="150" height="20" fill="#ffebee"/><text x="200" y="132" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="280" y="119" width="150" height="20" fill="#ffebee"/><text x="355" y="132" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="435" y="119" width="150" height="20" fill="#ffebee"/><text x="510" y="132" text-anchor="middle" font-size="8" fill="#c62828">✗</text>
    <rect x="590" y="119" width="140" height="20" fill="#fafafa"/><text x="660" y="132" text-anchor="middle" font-size="8">Handoff仅支持1→1</text>
    <rect x="735" y="119" width="145" height="20" fill="#fafafa"/><text x="807" y="132" text-anchor="middle" font-size="7">教育/演示用途</text>

    <rect x="0" y="142" width="120" height="20" fill="#f5f5f5"/><text x="60" y="155" text-anchor="middle" font-size="8" font-weight="bold">Google A2A</text>
    <rect x="125" y="142" width="150" height="20" fill="#e8f5e9"/><text x="200" y="155" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (协议级fan-out)</text>
    <rect x="280" y="142" width="150" height="20" fill="#e8f5e9"/><text x="355" y="155" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (Agent Card routing)</text>
    <rect x="435" y="142" width="150" height="20" fill="#e8f5e9"/><text x="510" y="155" text-anchor="middle" font-size="8" fill="#2e7d32">✓ (SSE event stream)</text>
    <rect x="590" y="142" width="140" height="20" fill="#fafafa"/><text x="660" y="155" text-anchor="middle" font-size="8">Task分发 + SSE推送</text>
    <rect x="735" y="142" width="145" height="20" fill="#fafafa"/><text x="807" y="155" text-anchor="middle" font-size="7">生态不成熟(2025)</text>
  </g>
</svg>
```

---

# 条目5：Google A2A协议深度解析

## 5.1 A2A的核心设计

Google于2025年4月发布的A2A（Agent-to-Agent）协议，是目前唯一面向跨组织多Agent互操作的开放标准。它的核心设计理念：**Agent Card自描述 + Task异步管理 + Message结构化 + Artifact产出物共享**。

### Agent Card（Agent名片）

作为Agent的服务发现机制，每个Agent发布一个JSON格式的Agent Card来描述自己的能力：

```json
{
  "name": "数据分析Agent",
  "description": "处理CSV/JSON数据，生成统计报告",
  "url": "https://agent.company.com/a2a",
  "capabilities": {
    "streaming": true,
    "multimodal": false
  },
  "skills": [
    {"id": "data_analysis", "description": "统计分析、可视化、趋势预测"}
  ],
  "defaultInputModes": ["text"],
  "defaultOutputModes": ["text", "file"],
  "authentication": {
    "schemes": ["bearer_token", "mtls"]
  }
}
```

### Task生命周期

A2A的Task是最核心的数据结构，异步管理跨Agent的任务状态：

```
[已提交] → [处理中] → [需输入] ↔ [处理中] → [已完成]
(submitted) (working)   (input_required)       (completed)
              ↓                      ↓
         [已失败]               [已取消]
         (failed)               (canceled)
```

**关键特性：**
- 长任务支持：Task可以持续数小时甚至数天，通过SSE推送状态更新
- 人工介入：`input_required`状态允许Agent向人类请求额外信息
- 幂等性：Task ID全局唯一，重复提交不会创建重复任务

### Message类型

| 消息类型 | 用途 | 方向 |
|---------|------|------|
| `task` | 创建/查询/取消Task | Client → Agent |
| `message` | Agent间文本/多模态对话 | 双向 |
| `artifact` | 共享产出物（文件/数据） | Agent → Client/Agent |
| `status` | 查询/推送Task状态 | 双向 |

### Artifact机制

Artifact是A2A区别于纯对话协议的关键特性——Agent可以将产出物（报告、代码、数据文件）作为一等公民直接共享：

```json
{
  "artifactId": "report-001",
  "mimeType": "application/pdf",
  "url": "https://storage.example.com/reports/report-001.pdf",
  "metadata": {
    "generatedBy": "data-analysis-agent",
    "size": 1048576
  }
}
```

## 5.2 A2A在协议生态中的位置

读者容易产生一个误区：A2A是不是多Agent通信的唯一选择？以下对比表帮助理解A2A在整个协议生态中的定位：

| 协议/机制 | 定位 | 覆盖层次 | 适用场景 | 跨组织？ | 成熟度 |
|-----------|------|---------|---------|---------|--------|
| **A2A** | Agent间通信标准协议 | 消息层 + 语义层（Agent Card能力声明） | 跨组织Agent互操作、联邦Agent集群 | 是 | 2025年发布，生态早期 |
| **MCP** | Agent与工具/资源通信协议 | 传输层 + 消息层（Tool Schema + Resource） | Agent连接外部工具、数据库、文件系统 | 否（同一信任域） | 2024年底发布，快速成长 |
| **框架内置通信** | 框架级Agent间通信（无统一标准） | 消息层 + 语义层（框架约定格式） | 同一框架内的多Agent协作 | 否 | 成熟（各框架稳定版） |
| **自研协议** | 特定业务需求定制 | 任意层（按需设计） | 有特殊合规/性能需求的内部系统 | 酌情 | 视实现而定 |

**关键结论：**
- A2A和MCP是**互补关系，不是竞争关系**。A2A解决Agent ↔ Agent的通信，MCP解决Agent ↔ Tools/Resources的通信
- 框架内置通信在**同一框架内**是最优选择（免协议开销），但跨框架时A2A是必要的抽象层
- 自研协议在**需要极端性能优化或有特殊合规要求**时才有意义，否则复用标准协议的成本更低

**来源标注：** Google, "Announcing the Agent-to-Agent Protocol (A2A)" (developers.googleblog.com, 2025.04)；Google, "A2A Protocol Specification" (github.com/google/A2A)；Anthropic, "MCP Specification" (modelcontextprotocol.io)；Surapaneni et al., "A2A: An Open Protocol Enabling Agent-to-Agent Interoperability", Google Research (2025)。

---

# 条目6（SVG-3）：A2A Task生命周期状态机

```svg
<svg viewBox="0 0 900 400" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .state-box { stroke-width: 2; rx: 8; }
      .state-text { font-size: 11px; text-anchor: middle; }
      .state-desc { font-size: 8px; text-anchor: middle; }
      .arrow { fill: none; stroke-width: 2; marker-end: url(#arrowState); }
      .arrow-text { font-size: 8px; fill: #555; }
    </style>
    <marker id="arrowState" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#555"/>
    </marker>
  </defs>

  <text x="450" y="25" class="title" text-anchor="middle">A2A Task 生命周期状态机</text>

  <!-- submitted -->
  <rect x="350" y="45" width="140" height="50" class="state-box" fill="#e3f2fd" stroke="#1565c0"/>
  <text x="420" y="65" class="state-text" fill="#1565c0" font-weight="bold">已提交 (submitted)</text>
  <text x="420" y="80" class="state-desc" fill="#666">客户端创建Task, 等待处理</text>

  <!-- working -->
  <rect x="350" y="145" width="140" height="50" class="state-box" fill="#fff3e0" stroke="#ff9800"/>
  <text x="420" y="165" class="state-text" fill="#e65100" font-weight="bold">处理中 (working)</text>
  <text x="420" y="180" class="state-desc" fill="#666">Agent正在执行任务</text>

  <!-- input_required -->
  <rect x="100" y="230" width="160" height="50" class="state-box" fill="#f3e5f5" stroke="#9c27b0"/>
  <text x="180" y="250" class="state-text" fill="#7b1fa2" font-weight="bold">需输入 (input_required)</text>
  <text x="180" y="265" class="state-desc" fill="#666">需要人类或调用方提供信息</text>

  <!-- completed -->
  <rect x="600" y="145" width="140" height="50" class="state-box" fill="#e8f5e9" stroke="#4caf50"/>
  <text x="670" y="165" class="state-text" fill="#2e7d32" font-weight="bold">已完成 (completed)</text>
  <text x="670" y="180" class="state-desc" fill="#666">任务成功, 产出Artifact</text>

  <!-- failed -->
  <rect x="600" y="250" width="140" height="50" class="state-box" fill="#ffebee" stroke="#f44336"/>
  <text x="670" y="270" class="state-text" fill="#c62828" font-weight="bold">已失败 (failed)</text>
  <text x="670" y="285" class="state-desc" fill="#666">错误/超时/无法完成</text>

  <!-- canceled -->
  <rect x="100" y="145" width="140" height="50" class="state-box" fill="#f5f5f5" stroke="#9e9e9e"/>
  <text x="170" y="165" class="state-text" fill="#616161" font-weight="bold">已取消 (canceled)</text>
  <text x="170" y="180" class="state-desc" fill="#666">调用方主动取消</text>

  <!-- Arrows -->
  <line x1="420" y1="95" x2="420" y2="145" class="arrow"/>
  <text x="425" y="125" class="arrow-text">Agent接受</text>

  <line x1="490" y1="170" x2="600" y2="170" class="arrow"/>
  <text x="545" y="163" class="arrow-text">完成</text>

  <line x1="420" y1="195" x2="260" y2="230" class="arrow"/>
  <text x="320" y="215" class="arrow-text">需要更多信息</text>

  <line x1="260" y1="230" x2="350" y2="170" class="arrow"/>
  <text x="280" y="205" class="arrow-text">输入已提供, 继续</text>

  <line x1="420" y1="195" x2="420" y2="250" class="arrow" stroke="#f44336"/>
  <text x="425" y="228" class="arrow-text" fill="#c62828">失败</text>

  <line x1="350" y1="170" x2="240" y2="170" class="arrow"/>
  <text x="280" y="163" class="arrow-text">用户取消</text>

  <!-- 从任何状态可取消的说明 -->
  <rect x="620" y="320" width="260" height="55" rx="6" fill="#fafafa" stroke="#ddd"/>
  <text x="750" y="340" text-anchor="middle" font-size="9" font-weight="bold" fill="#333">关键设计要点</text>
  <text x="750" y="355" text-anchor="middle" font-size="8" fill="#666">• submitted/working/input_required 均可被client cancel</text>
  <text x="750" y="368" text-anchor="middle" font-size="8" fill="#666">• input_required 是A2A独有的"human-in-the-loop"状态</text>

  <!-- SSE说明 -->
  <rect x="100" y="320" width="500" height="55" rx="6" fill="#e8f5e9" stroke="#a5d6a7"/>
  <text x="350" y="340" text-anchor="middle" font-size="9" font-weight="bold" fill="#2e7d32">SSE 事件推送对应状态变更</text>
  <text x="350" y="355" text-anchor="middle" font-size="8" fill="#333">submitted → task.submitted | working → task.working | input_required → task.input_required</text>
  <text x="350" y="368" text-anchor="middle" font-size="8" fill="#333">completed → task.completed + artifact | failed → task.failed + error | canceled → task.canceled</text>

</svg>
```

---

# 条目7（SVG-4）：多Agent会话管理三模式架构图

```svg
<svg viewBox="0 0 900 480" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; text-anchor: middle; }
      .small { font-size: 8px; fill: #666; }
      .agent-a { fill: #1565c0; stroke: none; rx: 4; }
      .agent-b { fill: #e65100; stroke: none; rx: 4; }
      .state-box { fill: #e8f5e9; stroke: #4caf50; stroke-width: 1.5; rx: 4; }
      .agent-text { font-size: 9px; fill: #fff; text-anchor: middle; font-weight: bold; }
    </style>
    <marker id="arrA" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#1565c0"/>
    </marker>
    <marker id="arrB" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#e65100"/>
    </marker>
  </defs>

  <text x="450" y="22" class="title" text-anchor="middle">多Agent会话管理的三种模式</text>

  <!-- ===== 模式1：单轮对话 ===== -->
  <g transform="translate(10, 35)">
    <rect x="0" y="0" width="280" height="200" rx="6" fill="none" stroke="#ddd"/>
    <text x="140" y="18" class="label">① 单轮对话 (One-Shot)</text>

    <rect x="15" y="35" width="60" height="24" class="agent-a"/><text x="45" y="51" class="agent-text">Agent A</text>
    <rect x="200" y="35" width="60" height="24" class="agent-b"/><text x="230" y="51" class="agent-text">Agent B</text>

    <rect x="80" y="75" width="170" height="20" class="state-box"/><text x="165" y="89" text-anchor="middle" font-size="8" fill="#2e7d32">请求: query + context</text>
    <line x1="75" y1="47" x2="80" y2="85" stroke="#1565c0" stroke-width="1" marker-end="url(#arrA)"/>

    <rect x="80" y="105" width="170" height="20" class="state-box"/><text x="165" y="119" text-anchor="middle" font-size="8" fill="#2e7d32">响应: result</text>
    <line x1="250" y1="95" x2="255" y2="95" stroke="#e65100" stroke-width="1" marker-end="url(#arrB)"/>

    <text x="140" y="150" text-anchor="middle" class="small">会话状态：不保留 | 上下文：请求内嵌</text>
    <text x="140" y="165" text-anchor="middle" class="small">典型：function calling / API调用</text>
    <text x="140" y="180" text-anchor="middle" class="small">延迟：最低 | 一致性：各自独立</text>
  </g>

  <!-- ===== 模式2：多轮对话 ===== -->
  <g transform="translate(305, 35)">
    <rect x="0" y="0" width="280" height="200" rx="6" fill="none" stroke="#ddd"/>
    <text x="140" y="18" class="label">② 多轮上下文对话 (Multi-Turn)</text>

    <rect x="15" y="35" width="60" height="24" class="agent-a"/><text x="45" y="51" class="agent-text">Agent A</text>
    <rect x="200" y="35" width="60" height="24" class="agent-b"/><text x="230" y="51" class="agent-text">Agent B</text>

    <rect x="80" y="70" width="170" height="16" class="state-box"/><text x="165" y="81" text-anchor="middle" font-size="7" fill="#2e7d32">A: "方案A可行吗?"</text>
    <rect x="80" y="90" width="170" height="16" class="state-box"/><text x="165" y="101" text-anchor="middle" font-size="7" fill="#e65100">B: "有一定风险, 具体是..."</text>
    <rect x="80" y="110" width="170" height="16" class="state-box"/><text x="165" y="121" text-anchor="middle" font-size="7" fill="#2e7d32">A: "那方案B呢?"</text>
    <rect x="80" y="130" width="170" height="16" class="state-box"/><text x="165" y="141" text-anchor="middle" font-size="7" fill="#e65100">B: "建议方案B+A的混合..."</text>

    <!-- Context window -->
    <rect x="260" y="70" width="15" height="76" fill="#1565c0" opacity="0.3"/>
    <text x="278" y="112" font-size="6" fill="#1565c0" transform="rotate(-90,278,112)">上下文窗口</text>

    <text x="140" y="165" text-anchor="middle" class="small">会话状态：上下文窗口累积 | 上下文：对话历史</text>
    <text x="140" y="180" text-anchor="middle" class="small">典型：AutoGen对话 / CrewAI sequential</text>
  </g>

  <!-- ===== 模式3：长任务状态追踪 ===== -->
  <g transform="translate(600, 35)">
    <rect x="0" y="0" width="280" height="200" rx="6" fill="none" stroke="#ddd"/>
    <text x="140" y="18" class="label">③ 长任务状态追踪 (Long-Running)</text>

    <!-- External state store -->
    <rect x="85" y="30" width="110" height="20" fill="#ffc107" rx="3"/>
    <text x="140" y="44" text-anchor="middle" font-size="8" fill="#333" font-weight="bold">外部状态存储</text>

    <rect x="15" y="65" width="60" height="24" class="agent-a"/><text x="45" y="81" class="agent-text">Agent A</text>
    <rect x="200" y="65" width="60" height="24" class="agent-b"/><text x="230" y="81" class="agent-text">Agent B</text>

    <!-- checkpoints -->
    <rect x="5" y="100" width="14" height="14" fill="#ffc107" rx="2"/><text x="12" y="110" font-size="6" fill="#333" text-anchor="middle">C1</text>
    <rect x="5" y="125" width="14" height="14" fill="#ffc107" rx="2"/><text x="12" y="135" font-size="6" fill="#333" text-anchor="middle">C2</text>
    <rect x="5" y="150" width="14" height="14" fill="#ffc107" rx="2"/><text x="12" y="160" font-size="6" fill="#333" text-anchor="middle">C3</text>

    <!-- Lines -->
    <line x1="19" y1="107" x2="25" y2="110" stroke="#ffc107" stroke-width="0.5"/>
    <line x1="19" y1="132" x2="25" y2="135" stroke="#ffc107" stroke-width="0.5"/>
    <line x1="19" y1="157" x2="25" y2="160" stroke="#ffc107" stroke-width="0.5"/>

    <!-- A to state -->
    <line x1="75" y1="77" x2="90" y2="45" stroke="#1565c0" stroke-width="0.8" stroke-dasharray="3,2"/>
    <text x="65" y="55" font-size="6" fill="#1565c0">读写状态</text>

    <!-- B to state -->
    <line x1="200" y1="77" x2="190" y2="45" stroke="#e65100" stroke-width="0.8" stroke-dasharray="3,2"/>
    <text x="155" y="55" font-size="6" fill="#e65100">读取状态</text>

    <!-- A to B -->
    <line x1="75" y1="77" x2="200" y2="77" stroke="#555" stroke-width="1" marker-end="url(#arrB)"/>
    <text x="137" y="72" font-size="6" fill="#555">"继续上次C2的点..."</text>

    <!-- B to A -->
    <line x1="200" y1="89" x2="75" y2="89" stroke="#555" stroke-width="1" marker-end="url(#arrA)"/>
    <text x="137" y="97" font-size="6" fill="#555">"从C3继续..."</text>

    <text x="140" y="185" text-anchor="middle" class="small">会话状态：外部存储 | 上下文：checkpoint</text>
  </g>

  <!-- ===== 底部对比 ===== -->
  <g transform="translate(10, 250)">
    <text x="440" y="15" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">三种会话模式的特性对比</text>

    <rect x="0" y="25" width="120" height="22" fill="#16213e" rx="2"/><text x="60" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">特性</text>
    <rect x="125" y="25" width="220" height="22" fill="#1565c0" rx="2"/><text x="235" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">① 单轮</text>
    <rect x="350" y="25" width="220" height="22" fill="#e65100" rx="2"/><text x="460" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">② 多轮上下文</text>
    <rect x="575" y="25" width="220" height="22" fill="#ffc107" rx="2"/><text x="685" y="39" text-anchor="middle" fill="#333" font-size="9" font-weight="bold">③ 长任务状态追踪</text>

    <rect x="0" y="50" width="120" height="20" fill="#f5f5f5"/><text x="60" y="63" text-anchor="middle" font-size="8">会话上下文</text>
    <rect x="125" y="50" width="220" height="20" fill="#fafafa"/><text x="235" y="63" text-anchor="middle" font-size="8">请求内嵌</text>
    <rect x="350" y="50" width="220" height="20" fill="#fafafa"/><text x="460" y="63" text-anchor="middle" font-size="8">上下文窗口累积</text>
    <rect x="575" y="50" width="220" height="20" fill="#fafafa"/><text x="685" y="63" text-anchor="middle" font-size="8">外部存储 + checkpoint</text>

    <rect x="0" y="73" width="120" height="20" fill="#f5f5f5"/><text x="60" y="86" text-anchor="middle" font-size="8">状态持久化</text>
    <rect x="125" y="73" width="220" height="20" fill="#fafafa"/><text x="235" y="86" text-anchor="middle" font-size="8">无</text>
    <rect x="350" y="73" width="220" height="20" fill="#fafafa"/><text x="460" y="86" text-anchor="middle" font-size="8">LLM上下文=状态</text>
    <rect x="575" y="73" width="220" height="20" fill="#fafafa"/><text x="685" y="86" text-anchor="middle" font-size="8">数据库/checkpoint</text>

    <rect x="0" y="96" width="120" height="20" fill="#f5f5f5"/><text x="60" y="109" text-anchor="middle" font-size="8">故障恢复</text>
    <rect x="125" y="96" width="220" height="20" fill="#ffebee"/><text x="235" y="109" text-anchor="middle" font-size="8" fill="#c62828">差（无状态可恢复）</text>
    <rect x="350" y="96" width="220" height="20" fill="#fff3e0"/><text x="460" y="109" text-anchor="middle" font-size="8" fill="#f57c00">中（上下文可重建）</text>
    <rect x="575" y="96" width="220" height="20" fill="#e8f5e9"/><text x="685" y="109" text-anchor="middle" font-size="8" fill="#2e7d32">好（checkpoint恢复）</text>

    <rect x="0" y="119" width="120" height="20" fill="#f5f5f5"/><text x="60" y="132" text-anchor="middle" font-size="8">跨Agent一致性</text>
    <rect x="125" y="119" width="220" height="20" fill="#e8f5e9"/><text x="235" y="132" text-anchor="middle" font-size="8" fill="#2e7d32">各自独立(无冲突)</text>
    <rect x="350" y="119" width="220" height="20" fill="#fff3e0"/><text x="460" y="132" text-anchor="middle" font-size="8" fill="#f57c00">中（可能有分歧）</text>
    <rect x="575" y="119" width="220" height="20" fill="#fff3e0"/><text x="685" y="132" text-anchor="middle" font-size="8" fill="#f57c00">中（checkpoint协调）</text>

    <rect x="0" y="142" width="120" height="20" fill="#f5f5f5"/><text x="60" y="155" text-anchor="middle" font-size="8">最佳场景</text>
    <rect x="125" y="142" width="220" height="20" fill="#fafafa"/><text x="235" y="155" text-anchor="middle" font-size="8">简单查询、API调用</text>
    <rect x="350" y="142" width="220" height="20" fill="#fafafa"/><text x="460" y="155" text-anchor="middle" font-size="8">对话协商、迭代分析</text>
    <rect x="575" y="142" width="220" height="20" fill="#fafafa"/><text x="685" y="155" text-anchor="middle" font-size="8">数小时级长任务</text>
  </g>
</svg>
```

---

# 条目8：通信可靠性的挑战与语义漂移

## 8.1 LLM Agent通信特有的可靠性问题

| 问题 | 描述 | 根本原因 | 当前应对 |
|------|------|---------|---------|
| **消息格式漂移** | Agent A期望`{"score": float}`，Agent B实际返回`{"score": "85分"}` | LLM非确定性输出 + 缺乏强类型约束 | Pydantic schema + output validation + fallback parser |
| **语义漂移** | 多轮通信中Agent A原始意图与Agent B理解之间的渐进式偏差累积 | 自然语言的歧义性 + 缺乏确认循环 | 交叉验证 / 回溯审计 / 显式摘要确认 |
| **幻觉级联** | Agent A输出一个事实性错误，Agent B基于该错误进一步推理，错误在Agent链中放大 | LLM自身幻觉率 × Agent通信链长度 | Grounding check / 每步输出交叉验证 |
| **循环对话** | 两个Agent陷入无限"确认-反馈"循环 | 缺乏终止条件 + Agent设计为"永远有话说" | max_round限制 + 循环检测 + 第三方终结者Agent |
| **超时处理** | LLM API调用超时导致整个Agent链卡死 | LLM API的不确定性和多Agent通信的耦合 | 异步超时机制 / heartbeat / 超时降级策略 |

## 8.2 语义漂移：多轮通信的隐形杀手

### 定义

**语义漂移（Semantic Drift）** 是指多轮Agent通信中，原始意图在传递、理解、再表达的过程中逐步偏离的现象。与普通的"理解偏差"不同，语义漂移是**渐进式**的——每一轮的偏差都很小，累积效应却可能导致完全偏离原始意图。

### 漂移模型

```
轮次0: Agent A 原始意图 = "评估方案A的财务可行性，关注成本超支风险"
   ↓
轮次1: Agent B 理解 = "分析方案A的成本"（丢失了"风险"维度）
   ↓  Agent B 回应基于此理解
轮次2: Agent A 基于B的回应继续 = "好的，那关注人力成本部分"
   ↓  （此时A的焦点已经漂移到"成本分类"而非"可行性评估+风险"）
轮次3: Agent B 进一步收窄 = "人力成本为XX万元"
   ↓
最终结果: 回答了"人力成本是多少"，
          但原始问题"财务是否可行？有哪些风险？"完全没有被回答
```

**关键特征：**
- 每一轮的偏差都很小（A → B丢失"风险"关键词）
- Agent A自己不察觉（因为它在回应B而不是回溯自己的原始意图）
- 漂移是单向的、不可逆的——一旦漂移发生，不会自动"回正"

### 检测策略

| 策略 | 方法 | 适用场景 |
|------|------|---------|
| **交叉验证** | 每N轮后，由一个独立Agent检查当前对话是否仍在讨论原始问题 | 层级模式（Manager做交叉验证） |
| **回溯审计** | 定期将当前对话状态与原始任务描述做语义相似度比对 | 长任务（checkpoint处做审计） |
| **显式摘要确认** | 每轮结束时，要求Agent显式输出"我的理解是XXX，确认吗？" | 关键决策点（避免累积误差） |

### 修复策略

| 策略 | 方法 | 优缺点 |
|------|------|--------|
| **回滚** | 回到上一确认节点，丢弃之后的所有对话 | 简单但丢失有效工作 |
| **第三方校对** | 引入校对Agent，定期修正对话方向 | 增加一轮LLM调用成本，但效果最好 |
| **周期性上下文重置** | 每隔K轮，清空对话历史并重新注入原始任务描述 | 适合长对话，但丢失中间上下文 |
| **约束性确认** | 任务描述本身包含不可偏离的约束条件，由程序检查 | 适合有明确评价标准的任务 |

## 8.3 通信可靠性的系统工程视角

通信可靠性的核心矛盾可以归结为一个公式：

```
多Agent系统的总故障率 ≈ 1 - (单个LLM调用的成功率 ^ (Agent数量 × 平均通信轮次))
```

如果单次LLM API调用的成功率是99.9%（当前SOTA），一个5-Agent各5轮通信的系统：
```
总成功率 ≈ 0.999 ^ (5 × 5) = 0.999 ^ 25 ≈ 97.5%
```

这意味着每100次任务有2-3次会因LLM API不可靠而失败。随着Agent数量和通信轮次的增加，这个数字会快速恶化。后续维度五将专门讨论容错和重试机制。

**来源标注：** Li et al., "A Survey on LLM-based Multi-Agent Systems" (2025), 第5节 "Challenges"；Wang et al., "A Survey on Large Language Model based Autonomous Agents" (2024), 第6节 "Safety and Robustness"；AutoGen官方文档 "Termination Conditions" (microsoft.github.io/autogen)；LangGraph官方文档 "Human-in-the-loop" (langchain.com)；Huang et al., "A Survey on Hallucination in Large Language Models" (2023)。

---

# 维度二总结

## 产出清单

| 条目 | 内容 | 类型 | 来源标注 |
|------|------|------|----------|
| 1 | Agent通信三层模型：传输层/消息层/语义层（FIPA ACL+OSI锚点+安全简述） | 概念框架 | 有 |
| 2 | 自然语言 vs 结构化 vs 半结构化通信（含半结构化讨论） | 概念+对比 | 有 |
| 3 | 主流框架消息格式对比（6维结构化表） | 技术对比表 | 有 |
| 4a (SVG-1) | 点对点通信流：轮询/回调/事件驱动/流式 | SVG | - |
| 4b (SVG-2) | 一对多通信模式：广播/组播/Pub-Sub + 框架1:N支持度表 | SVG | - |
| 5 | A2A协议深度解析 + 协议生态定位对比表 | 协议+对比 | 有 |
| 6 (SVG-3) | A2A Task生命周期状态机 | SVG | - |
| 7 (SVG-4) | 多Agent会话管理：单轮/多轮/长任务三种模式 | SVG | - |
| 8 | 通信可靠性挑战 + 语义漂移概念 | 实践问题 | 有 |

## 关键结论

1. LLM Agent通信的核心矛盾在**语义层**，不在传输层或消息层——基础设施已经解决了字节传输和消息编码
2. **半结构化通信**（LLM推理+结构化输出）是当前产线中最常见的折中方案，平衡了灵活性和可靠性
3. **A2A和MCP是互补关系不是竞争关系**——A2A解决Agent↔Agent，MCP解决Agent↔Tools/Resources
4. 框架内置通信在**同一框架内最优**，跨框架互操作必须依赖标准协议（A2A）
5. **语义漂移**是多轮Agent通信的隐形杀手——渐进式偏差难以检测和修复
6. 通信可靠性遵循**链式乘律**：总故障率随Agent数量和通信轮次指数上升（维度五详述容错）

---

*维度二完。待杠精审查后发掌柜暂存。*
