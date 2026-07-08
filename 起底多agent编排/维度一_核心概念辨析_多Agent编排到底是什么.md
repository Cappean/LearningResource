# 维度一：核心概念辨析 —— 多Agent编排到底是什么

> **研究范围：** 本文聚焦 **LLM-native 的多Agent系统** —— 即每个Agent的核心推理能力由大语言模型驱动。传统MAS（Multi-Agent System）理论、BDI模型、合同网协议等经典概念作为历史参照系和概念来源被引用，但不作为讨论主体。

---

# 条目0：范围界定 —— 我们在讨论什么、不讨论什么

## 0.1 为什么必须先划范围

多Agent系统是一个横跨30年的研究领域。1980年代的分布式人工智能（DAI）、1990年代到2000年代的MAS理论、2020年之后的LLM Agent革命，都在使用"Agent"和"多Agent系统"这两个词，但底层假设截然不同。不划定边界，后文所有讨论都会产生歧义。

## 0.2 本次讨论的边界

| 维度 | **包含（讨论主体）** | **排除或仅作参照** |
|------|-------------------|------------------|
| Agent核心推理 | 由LLM驱动的决策与生成 | 纯规则引擎、经典BDI推理机、有限状态机 |
| 多Agent交互 | Agent间通过自然语言/结构化消息协作 | 纯API调用链（一个Agent调用另一个的API不算多Agent交互） |
| 编排层 | LLM-native的编排框架（LangGraph、CrewAI、AutoGen、OpenAI Swarm等） | 传统工作流引擎（Temporal、Airflow）本身，但讨论其与Agent编排的关系 |
| 系统规模 | 2到数百个LLM Agent组成的系统 | 单LLM多工具调用系统（不是多Agent） |
| 时间范围 | 2022年（ChatGPT发布）至今的LLM Agent实践，回溯MAS理论作为参照 | 2022年之前的纯经典MAS实现（除非作为对比基准） |

## 0.3 关键澄清：什么"不是"多Agent系统

以下场景 **不属于** 本文讨论的多Agent系统：
- 单个LLM使用function calling调用多个外部API（没有第二个Agent参与推理）
- 一个LLM在循环中扮演不同角色（同一模型实例，对话角色切换不属于多Agent）
- 多个微服务各有一个本地小模型做文本分类（Agent间无交互、无社交推理）
- Retrieval-Augmented Generation（RAG）本身（知识检索不是Agent）

## 0.4 LLM-native Agent 判断矩阵

实践中，"每个Agent的核心推理由LLM驱动"这句话需要可操作的判断标准。以下三维矩阵用于快速判定一个系统是否属于LLM-native多Agent范畴：

| 维度 | LLM-native Agent | 传统Agent / 非LLM系统 |
|------|-------------------|----------------------|
| **决策来源** | LLM推理输出决定下一步行动（调用哪个工具、与哪个Agent通信、何时终止） | 规则引擎/状态机/硬编码逻辑决定控制流；LLM仅用于文本生成 |
| **工具调用** | LLM自主选择、编排、组合工具调用序列；可根据执行结果动态调整策略 | 固定流程中在预定义位置外挂LLM做文本处理；工具调用顺序由外部状态机预先确定 |
| **上下文管理** | LLM上下文窗口承载Agent的状态记忆、对话历史和部分环境模型 | 外部状态机、数据库或规则引擎管理状态；LLM每次调用是无状态的 |

**判定规则：**
- 满足全部3个维度 → **LLM-native 多Agent系统**（本文讨论主体）
- 满足2个维度 → **混合系统**（本文会提及，但不作重点展开）
- 满足0-1个维度 → **传统系统 / 非LLM多Agent**（不在本文讨论范围内）

**来源标注：** Wooldridge, "An Introduction to MultiAgent Systems" (第2版, 2009), 第1章 Agent定义；Shavit et al., "Practices for Governing Agentic AI Systems" (OpenAI, 2023)；Wang et al., "A Survey on Large Language Model based Autonomous Agents" (2024), 第2节 Agent定义。

---

# 条目1：多Agent系统的精确定义与核心特征 —— 从Wooldridge到LLM Agent

## 1.1 经典定义：Wooldridge的Agent四性

Michael Wooldridge在《An Introduction to MultiAgent Systems》(2009)中定义了Agent的四个核心特征：

1. **自主性（Autonomy）**：Agent在没有人类或其他系统直接干预的情况下运行，对自己的行为和内部状态有一定程度的控制
2. **社交性（Social Ability）**：Agent通过某种Agent通信语言（ACL）与其他Agent（可能也包括人类）交互
3. **反应性（Reactivity）**：Agent感知环境（可能是物理世界、GUI、其他Agent的集合、互联网或这些的组合）并及时响应变化
4. **主动性（Pro-activeness）**：Agent不仅仅是响应环境刺激，还能通过主动发起行为来展现目标导向的行动

## 1.2 LLM Agent对经典四性的重新诠释

当Agent的"大脑"从规则引擎变成大语言模型，Wooldridge的四性发生了根本性变化：

### 自主性：从有限状态到开放域决策

- **经典MAS**：自主性受限于预设规则集；Agent只能在有限状态空间内做决策
- **LLM Agent**：LLM可以在开放域进行推理，处理训练数据中未见过的场景；自主性的是质的跃升
- **但**：LLM幻觉（hallucination）引入了一类新的自主性风险 —— Agent可能"自信地"自主决策做错误的事，且错误模式不可预测

### 社交性：从ACL到自然语言

- **经典MAS**：Agent使用标准化的ACL（如FIPA-ACL、KQML），语义由消息类型（inform, request, propose等）定义
- **LLM Agent**：Agent间通信使用自然语言，语义由上下文共同构建；可以协商、争论、说服，无需预定义消息格式
- **但**：自然语言的多义性和上下文依赖性使可靠协作更难保证；ACL虽然没有自然语言灵活，但语义是严格定义的

### 反应性：从传感器到文本/API

- **经典MAS**：反应性通常指对物理传感器输入的实时响应（如机器人避障）
- **LLM Agent**：反应性体现在对工具调用返回结果的实时处理、对用户消息的即时响应、对执行错误的恢复尝试
- **但**：LLM推理延迟（数百ms到数秒）限制了硬实时场景的适用性

### 主动性：从目标规划到意图涌现

- **经典MAS**：主动性基于显式的BDI（Belief-Desire-Intention）模型，Goal显式编程
- **LLM Agent**：主动性表现为基于指令（system prompt）的意图推导和子目标分解；可以在没有显式规划的情况下"涌现"出下一条行动路径
- **但**：LLM的"主动性"本质上是模式补全而非真正意图驱动；可能产生目标漂移（goal drift）

## 1.3 核心特征映射表

| Wooldridge特征 | 经典MAS实现 | LLM Agent实现 | 继承/失效/重新定义 |
|---------------|------------|--------------|------------------|
| 自主性 | 有限状态空间决策 | 开放域推理决策 | **重新定义**：质的跃升，但同时引入不可预测性 |
| 社交性 | FIPA-ACL/KQML结构化消息 | 自然语言对话 | **重新定义**：灵活性提升，可靠性下降 |
| 反应性 | 传感器/事件触发 | 工具调用结果/用户输入响应 | **重新定义**：场景从物理世界转移到数字世界 |
| 主动性 | BDI显式目标规划 | System Prompt驱动的意图推导 | **重新定义**：从显式规划到意图涌现 |

## 1.4 多Agent系统的操作定义

综合以上讨论，本文对"LLM-native多Agent系统"采用以下操作定义：

> 一个LLM-native多Agent系统由 **两个或以上** 独立的Agent实例组成，其中每个Agent：① 使用LLM作为核心推理引擎；② 自主决策其行动序列（包括与其他Agent的通信）；③ 通过自然语言或结构化消息与其他Agent进行有语义的交互。Agent间的交互不是简单的API调用传递，而是包含推理、协商、信息共享或任务委托的过程。

**来源标注：** Wooldridge, "An Introduction to MultiAgent Systems" (第2版, Wiley, 2009)；Wang et al., "A Survey on Large Language Model based Autonomous Agents", Frontiers of Computer Science (2024)；Xi et al., "The Rise and Potential of Large Language Model Based Agents: A Survey" (2023), 第3节；Li et al., "A Survey on LLM-based Multi-Agent Systems: Workflow, Infrastructure, and Challenges", Vicinagearth (2025)。

---

# 条目2："编排"的三层语境辨析

## 2.1 三个"编排"，三个世界

"编排"（Orchestration）在分布式系统中至少出现在三个完全不同但相互关联的层面。混淆这三者是多Agent领域理解混乱的主要来源之一。

### 第一层：基础设施编排（Infrastructure Orchestration）

| 维度 | 说明 |
|------|------|
| 代表 | Kubernetes, Docker Swarm, Nomad |
| 编排对象 | 容器、虚拟机、网络、存储 |
| 核心问题 | Pod放在哪个节点？服务发现怎么做？故障自愈？ |
| 决策机制 | 声明式配置 + 控制循环（reconciliation loop） |
| 与Agent的关系 | Agent系统运行在其上，但与Agent行为无关 |

### 第二层：应用编排（Application Orchestration）—— **Agent编排所在层**

| 维度 | 说明 |
|------|------|
| 代表 | LangGraph, CrewAI, AutoGen, OpenAI Swarm, Dify, Coze |
| 编排对象 | LLM Agent的调用顺序、通信路由、状态流转 |
| 核心问题 | 哪个Agent处理当前任务？下一步调用谁？何时把控制权交回用户？ |
| 决策机制 | DAG/状态图 + LLM动态路由（既有固定流程也有LLM自主决策） |
| 与Agent的关系 | **这把Agent当作被编排的实体**；编排器决定Agent的执行顺序和交互模式 |

### 第三层：业务编排（Business Process Orchestration）

| 维度 | 说明 |
|------|------|
| 代表 | Temporal, Apache Airflow, Camunda BPMN, Prefect |
| 编排对象 | 业务流程步骤、数据管道、审批流 |
| 核心问题 | 订单处理流程的A步骤完成后触发B步骤？异常重试？SLA监控？ |
| 决策机制 | 显式DAG/BPMN流程定义 + Saga模式补偿 |
| 与Agent的关系 | 可以把Agent作为流程中的一个步骤调用；但Agent内部的交互不归业务编排管 |

## 2.2 三层关系图

```
        ┌──────────────────────────────────────┐
        │  第三层：业务编排                     │
        │  Temporal / Airflow / BPMN            │
        │  "订单流程的第三步是调用AI助手..."      │
        ├──────────────────────────────────────┤
        │  第二层：应用编排 ← Agent编排在此     │
        │  LangGraph / CrewAI / AutoGen / Swarm │
        │  "研究员Agent产出后交给评审Agent..."   │
        ├──────────────────────────────────────┤
        │  第一层：基础设施编排                  │
        │  K8s / Docker Swarm / Nomad           │
        │  "Agent服务实例部署在3个节点..."       │
        └──────────────────────────────────────┘
```

**关键理解：** Agent编排（第二层）位于K8s编排之上、业务流程编排之下。一个典型的产线可能三层同时存在：K8s管理容器生命周期 → LangGraph管理Agent间的推理协作 → Temporal管理整个业务流程的Saga事务。

## 2.3 桥接说明："编排"在Agent语境下的语义

条目3即将讨论"编排 vs 协作"的核心区别，但在此之前必须澄清一个关键的术语歧义：**在Agent语境中，"编排"一词是否天然隐含中心化语义？**

### 2.3.1 各框架对"Orchestration"的使用方式

| 框架 | 自称 | 架构模式 | "编排"的语义 |
|------|------|---------|-------------|
| **LangGraph** | Agent orchestration framework | DAG + 条件边（可静态也可LLM动态路由） | 编排 = 定义Agent执行的图和状态流转规则。可以是中心化的Supervisor，也可以是Peer-to-Peer通过图结构表达 |
| **CrewAI** | Multi-agent orchestration | 顺序(Sequential) / 层级(Hierarchical) | 编排 = 显式的任务分配和执行顺序控制，本质是中心化 |
| **AutoGen** | Multi-agent conversation framework | GroupChat + GroupChatManager（中心化）或直接Two-Agent对话（去中心化） | 编排 = 管理Agent间的对话流转；GroupChatManager模式下是中心化编排；直接对话模式下没有编排层 |
| **OpenAI Swarm** | Agent orchestration | Routines + Handoffs（中心化路由） | 编排 = Agent间的控制权转移（handoff），天然是中心化的 |

### 2.3.2 关键结论

| 问题 | 答案 |
|------|------|
| Agent语境下的"编排"是否一定隐含中心化语义？ | **不一定。** LangGraph和AutoGen都支持去中心化的Agent交互模式，但仍自称"orchestration"。在这些框架中，"编排"更多指 **交互协议的定义和执行管理**，而非必须有一个中心协调者 |
| "去中心化协作"和"编排"是什么关系？ | **包含关系。** 在LLM Agent语境中，"编排"是上位概念，包含：① 中心化编排（Orchestrator-Worker / Hierarchical）、② 去中心化协作（Peer-to-Peer / Federated）、③ 混合模式（如GroupChatManager接收建议但Agent自行决定） |
| 各框架对应条目5的哪种架构？ | LangGraph → 可映射到全部4种主流模式；CrewAI → Orchestrator-Worker + Hierarchical；AutoGen → Peer-to-Peer (Two-Agent) 或 Hierarchical (GroupChat)；OpenAI Swarm → Orchestrator-Worker |

**来源标注：** LangGraph官方文档 "LangGraph Overview" (langchain.com)；AutoGen官方文档 "Ecosystem Overview" (microsoft.github.io/autogen)；CrewAI官方文档 "Core Concepts" (docs.crewai.com)；OpenAI Swarm README (github.com/openai/swarm)；Kubernetes官方文档 "What is Kubernetes" (kubernetes.io)；Temporal官方文档 "Temporal Application Development" (temporal.io)。

---

# 条目3："Agent编排" vs "Agent协作"的本质区别

## 3.1 核心辨析

> **重要前置说明：** 条目2.3.2明确了LLM Agent语境中的"编排"是上位概念，包含中心化和去中心化两种模式。本条目的对比表使用的是"编排"的**狭义**含义——指存在一个显式中心协调者的场景。读者在比较时请注意：该表中"编排" = 中心化编排（Orchestrator-Worker / Hierarchical），"协作" = 去中心化协作（Peer-to-Peer / Federated）。广义编排同时包含这两类。

| 维度 | Agent编排（狭义·中心化） | Agent协作（去中心化） |
|------|--------------------------|---------------------------|
| **控制结构** | 中心化调度，有明确的编排器/路由器 | 去中心化，Agent直接对话协商 |
| **决策权** | 编排器决定"谁做什么、何时做" | 各Agent自行决定何时与谁对话 |
| **信息流** | 星型：编排器 ←→ 各Agent | 网状：Agent ←→ Agent |
| **任务分配** | 推送式：编排器分配任务给Agent | 协商式：Agent自行认领或竞争任务 |
| **代表框架** | OpenAI Swarm, CrewAI(Hierarchical) | AutoGen(Two-Agent直连), LangGraph(Peer-to-Peer) |
| **经典MAS原型** | Master-Slave, Contract Net（招标方） | Blackboard, P2P协商 |
| **优点** | 可预测、可审计、易于全局优化 | 鲁棒性强、单点故障影响小、可扩展 |
| **缺点** | 编排器是单点瓶颈和故障点 | 全局优化困难、可能死锁或循环 |

## 3.2 不是二元对立，是光谱

实践中，绝大多数LLM多Agent系统处于"纯编排"和"纯协作"之间的连续光谱上：

```
（狭义）编排                  混合模式                    协作（去中心化）
  │                          │                          │
OpenAI Swarm         CrewAI(Sequential)        AutoGen Two-Agent
(硬中心化)           (固定顺序，无协调)        (完全对等)
                          │
                    LangGraph with LLM Router
                    (图结构+LLM动态路由)
                          │
                    AutoGen GroupChat
                    (GCManager建议,Agent决策)
```

## 3.3 什么时候选编排、什么时候选协作？

| 场景 | 推荐模式 | 原因 |
|------|---------|------|
| 任务流程固定、步骤可枚举 | 编排 | 效率高、可审计 |
| 创意发散、头脑风暴 | 协作 | Agent间不受约束的对话更有创造力 |
| 需要严格的质量把关 | 编排+协作混合 | 协作产出 → 编排审核 → 不通过退回协作 |
| 多专家联合决策 | 协作 | 无预设方案时各Agent平等贡献 |
| 生产流水线（低延迟要求） | 编排 | 固定流程减少无效通信 |

**来源标注：** Wu et al., "AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation" (2023), 第2-3节；Li et al., "A Survey on LLM-based Multi-Agent Systems" (2025), 第3节"Coordination Mechanisms"；Dibia et al., "OpenAI Swarm: A Framework for Agent Orchestration" (OpenAI Blog, 2024)。

---

# 条目4："联邦Agent"的双重含义辨析

## 4.1 两种"联邦"，两条技术路线

"联邦Agent"（Federated Agent）在中文技术社区中指向两个截然不同但都叫这个名字的概念：

### 含义A：联邦学习 + Agent

| 维度 | 说明 |
|------|------|
| 核心问题 | 如何用联邦学习训练Agent模型，保护数据隐私 |
| "联邦"的含义 | 数据不出本地 → FL意义上的"联邦" |
| Agent角色 | Agent是联邦学习的使用者/受益者；Agent本身不一定多实例或多交互 |
| 典型论文 | Park et al., "Federated Learning for LLM-based Agents" |
| 关键词 | 差分隐私、安全聚合、横向/纵向联邦、Non-IID数据 |

### 含义B：多Agent联邦集群

| 维度 | 说明 |
|------|------|
| 核心问题 | 多个独立组织的Agent系统如何跨边界协作 |
| "联邦"的含义 | 组织自治 + 互操作 → 政治/架构意义上的"联邦" |
| Agent角色 | 每个组织运行自己的Agent集群，集群间通过标准化协议通信 |
| 代表协议 | Google A2A (Agent-to-Agent) Protocol |
| 关键词 | 互操作性、信任域、服务发现、能力注册 |

## 4.2 具体实例

### 实例A：FATE + LLM 联邦学习Agent

FATE（Federated AI Technology Enabler，微众银行开源）是一个工业级联邦学习框架。

**场景：** 三家银行各有一个本地LLM Agent（处理客户理财咨询），但每家银行的数据量不够训练高质量Agent。使用FATE框架进行横向联邦学习——模型梯度在参与方之间安全聚合，每家的客户对话数据不出行内网络。

**系统架构：**
- FATE Board（控制台）：管理联邦学习任务
- FATE Flow（调度层）：协调多方训练流程
- FATE FederatedML（算法层）：提供联邦学习算法
- LLM Agent（应用层）：各银行本地的理财咨询Agent，使用联邦学习训练的参数

**关键特征：** Agent实例分布在不同组织；模型训练是联邦的，但推理时各Agent独立运行，**Agent之间不直接通信**。

**来源：** FATE官方文档 (fate.fedai.org)；WeBank, "FATE: An Industrial Grade Platform for Federated Learning" (github.com/FederatedAI/FATE)。

### 实例B：跨组织多Agent联邦集群 via Google A2A

Google于2025年4月发布A2A（Agent-to-Agent）协议，目标是让不同组织、不同框架的Agent系统能够互操作。

**场景：** 一家旅游公司的行程规划Agent需要与航空公司、酒店、租车公司的Agent自动协商。各公司的Agent独立部署在不同的基础设施上，没有任何共享状态。

**A2A协议的四个核心机制：**

| 机制 | 在联邦Agent中的作用 |
|------|-------------------|
| **Agent Card** | 服务发现：每个组织发布JSON元数据描述其Agent能力（类似OpenAPI Spec但针对Agent） |
| **Task** | 跨组织任务管理：异步任务状态追踪（提交 → 处理中 → 完成/失败）、长任务支持 |
| **Message** | 多模态消息：文本、文件、结构化数据，Agent间协商的载体 |
| **Artifact** | 产出物共享：Agent产出文档/代码/数据后自动回传给发起方 |

**关键特征：** 各Agent实例独立运行，**Agent之间主动通信协作**；联邦体现在组织自治（每个组织决定自己的Agent如何实现）和标准化的互操作协议（A2A）。

**来源：** Google, "Announcing the Agent-to-Agent Protocol (A2A)" (developers.googleblog.com, 2025.04)；A2A Protocol Specification (github.com/google/A2A)。

## 4.3 对比总结

| 维度 | 含义A：联邦学习Agent | 含义B：多Agent联邦集群 |
|------|---------------------|---------------------|
| 核心动机 | 数据隐私 | 组织自治 + 互操作 |
| Agent间是否通信 | 否，学习时聚合梯度 | 是，通过标准化协议通信 |
| 代表性技术 | FATE, FedML | Google A2A |
| 本文讨论重点 | 仅作概念辨析，不深入 | **是**，作为多Agent架构模式之一（条目5的Federated模式） |
| 联邦的本质 | 模型参数的联邦 | Agent能力的联邦 |

**来源标注：** Yang et al., "Federated Learning" (2019), 第2节；Kairouz et al., "Advances and Open Problems in Federated Learning" (2021)；Rao et al., "A2A: An Open Protocol Enabling Agent-to-Agent Interoperability", Google Research (2025)。

---

# 条目5：六大经典多Agent架构模式概览

## 5.1 展开策略

六大模式按在LLM Agent时代的实际重要性分两组：

- **主流组（条目5.1-5.4，重点展开，配SVG-1）：** Orchestrator-Worker / Peer-to-Peer / Hierarchical / Federated —— 这四个模式在LangGraph、CrewAI、AutoGen、OpenAI Swarm等主流框架中有直接实现
- **遗产组（条目5.5-5.6，简述+变体讨论，配SVG-2）：** Blackboard / Market-based —— 这两个是经典MAS的标志性模式，在LLM Agent语境中有新的变体，但不如前四种常用

## 5.2 模式一：Orchestrator-Worker（编排器-工人模式）

| 维度 | 说明 |
|------|------|
| **拓扑** | 星型：一个Orchestrator → N个Worker |
| **控制流** | Orchestrator接收任务 → 分解为子任务 → 分配给Worker → 收集结果 → 合成输出 |
| **典型实现** | OpenAI Swarm（Routines + Handoffs）、CrewAI Sequential |
| **优点** | 控制集中、流程可预测、易于审计、延迟可控 |
| **缺点** | Orchestrator是单点故障、扩展瓶颈、Worker不互知 |
| **适用场景** | 流程固定的流水线任务（代码审查流水线、多步内容生成） |

## 5.3 模式二：Peer-to-Peer（对等模式）

| 维度 | 说明 |
|------|------|
| **拓扑** | 全连通网状：任一Agent可直接与任一其他Agent通信 |
| **控制流** | 无中央调度器；Agent自行决定何时与谁通信、通信什么内容 |
| **典型实现** | AutoGen Two-Agent Chat、LangGraph Peer StateGraph |
| **优点** | 鲁棒（无单点故障）、可扩展、适合创意发散 |
| **缺点** | 全局优化困难、可能出现死锁或无限循环、难以审计 |
| **适用场景** | 头脑风暴、辩论式推理、多角度审查 |

## 5.4 模式三：Hierarchical（层级模式）

| 维度 | 说明 |
|------|------|
| **拓扑** | 树型：顶层Manager → 中层子Manager → 底层Worker |
| **控制流** | 任务沿层级逐级分解下达，结果逐级汇总上报 |
| **典型实现** | CrewAI Hierarchical Process、AutoGen Nested Chat |
| **优点** | 复杂任务逐层分解、职责清晰、适合大规模系统 |
| **缺点** | 层级深度增加延迟、中间层可能是瓶颈 |
| **适用场景** | 复杂项目分解（如软件开发中的PM→TL→Developer层级） |

## 5.5 模式四：Federated（联邦模式）

| 维度 | 说明 |
|------|------|
| **拓扑** | 岛屿互联：N个自治Agent集群通过标准化协议通信 |
| **控制流** | 集群内部独立控制，集群间通过A2A等标准化协议交换任务 |
| **典型实现** | Google A2A协议集群 |
| **优点** | 组织边界清晰、隐私保护、可独立演进 |
| **缺点** | 标准化协议仍在演进中、跨集群延迟高、安全信任模型复杂 |
| **适用场景** | 跨组织协作（B2B场景）、多租户SaaS Agent平台 |

## 5.6 模式五：Blackboard（黑板模式）—— 经典MAS遗产

| 维度 | 说明 |
|------|------|
| **经典定义** | 多个Agent共享一个"黑板"（共享数据结构）；Agent读取黑板上的问题（部分解），贡献自己的专家知识更新黑板，直到问题完全解决 |
| **控制流** | 无显式协调；由Controller监视黑板状态，触发匹配的Knowledge Source（Agent） |
| **经典实现** | Hearsay-II语音理解系统（1970s） |
| **在LLM Agent时代的变体** | ① **Memory-Grounded协作模式**：多个Agent通过共享的向量数据库/记忆库异步读写，不直接对话，类似Autogen的teachable agent + shared memory；② **多Agent共享Notebook模式**：如ChatDev的Shared Mind概念，多个Agent通过共享文档协同编程 |
| **为何不重点展开** | 黑板模式的核心假设是"Agent通过共享数据结构间接协作而无需直接对话"——这个设计在LLM Agent时代被自然语言对话替代了大部分价值。保留其"异步共享状态"的思路作为设计启示 |

## 5.7 模式六：Market-based（市场模式）—— 经典MAS遗产

| 维度 | 说明 |
|------|------|
| **经典定义** | Agent通过"市场机制"（竞标、拍卖、合同网协议）竞争任务执行权 |
| **控制流** | 任务公告 → Agent投标 → 评标 → 合同授予 → 执行 → 验收 |
| **经典实现** | Contract Net Protocol (Smith, 1980) |
| **在LLM Agent时代的变体** | ① **竞价式Agent路由（Agent Router with Bidding）**：一个Router收到任务后，不是硬编码路由规则，而是让多个Agent"自荐"（描述自己为什么适合处理该任务），Router通过LLM评估各Agent的自荐文本做路由决策；② **多模型竞价（Multi-Model Bidding）**：同一任务发给不同模型（GPT-4, Claude, Gemini），根据输出质量+成本+延迟选择最佳结果 |
| **为何不重点展开** | 市场模式在LLM Agent时代的最直接等价实现——"竞价式路由"——已经融入了Orchestrator-Worker模式的增强变体。单独的Market-based架构在LLM Agent文献中很少作为独立范式出现 |

## 5.8 六种模式对比总表

| 模式 | 控制结构 | 通信拓扑 | LLM框架实现 | 本章展开深度 |
|------|---------|---------|------------|------------|
| Orchestrator-Worker | 中心化 | 星型 | OpenAI Swarm, CrewAI Sequential | ★★★ 重点 |
| Peer-to-Peer | 去中心化 | 全连通图 | AutoGen Two-Agent, LangGraph | ★★★ 重点 |
| Hierarchical | 层级中心化 | 树型 | CrewAI Hierarchical, AutoGen Nested Chat | ★★★ 重点 |
| Federated | 联邦式 | 岛屿互联 | Google A2A | ★★★ 重点 |
| Blackboard | 共享数据驱动 | 无直接通信 | ChatDev Shared Mind, Autogen Shared Memory | ★☆☆ 简述 |
| Market-based | 市场竞价 | 星型+竞标 | Agent Router Bidding, Multi-Model Routing | ★☆☆ 简述 |

**来源标注：** Stone & Veloso, "Multiagent Systems: A Survey from a Machine Learning Perspective", Autonomous Robots (2000)；Bond & Gasser, "Readings in Distributed Artificial Intelligence" (1988)；Li et al., "A Survey on LLM-based Multi-Agent Systems" (2025), 第3节；Qian et al., "ChatDev: Communicative Agents for Software Development" (2024)；Smith, "The Contract Net Protocol" (1980)。

---

# 条目6（SVG-1）：四种主流架构控制流拓扑对比

## 6.1 架构拓扑对比图

```svg
<svg viewBox="0 0 900 750" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .subtitle { font-size: 11px; fill: #666; }
      .agent-box { fill: #16213e; stroke: none; rx: 6; }
      .agent-text { font-size: 10px; fill: #fff; text-anchor: middle; }
      .orch-box { fill: #e94560; stroke: none; rx: 6; }
      .orch-text { font-size: 10px; fill: #fff; text-anchor: middle; font-weight: bold; }
      .line-orch { stroke: #e94560; stroke-width: 1.5; fill: none; marker-end: url(#arrowRed); }
      .line-peer { stroke: #0f3460; stroke-width: 1.5; fill: none; marker-end: url(#arrowBlue); }
      .line-hier { stroke: #533483; stroke-width: 1.5; fill: none; marker-end: url(#arrowPurple); }
      .line-fed { stroke: #00b894; stroke-width: 1.5; fill: none; stroke-dasharray: 6,3; }
      .label { font-size: 12px; font-weight: bold; fill: #333; text-anchor: middle; }
      .desc { font-size: 9px; fill: #888; text-anchor: middle; }
      .cluster { fill: none; stroke: #ddd; stroke-width: 1; stroke-dasharray: 4,4; rx: 10; }
      .cluster-label { font-size: 10px; fill: #999; }
    </style>
    <marker id="arrowRed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#e94560"/>
    </marker>
    <marker id="arrowBlue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#0f3460"/>
    </marker>
    <marker id="arrowPurple" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#533483"/>
    </marker>
  </defs>

  <!-- ===== 模式一：Orchestrator-Worker ===== -->
  <rect x="20" y="10" width="200" height="340" class="cluster"/>
  <text x="120" y="30" class="label">Orchestrator-Worker</text>
  <text x="120" y="45" class="desc">中心化调度 · 星型拓扑</text>

  <!-- Orchestrator -->
  <rect x="70" y="60" width="100" height="30" class="orch-box"/>
  <text x="120" y="79" class="orch-text">Orchestrator</text>
  <!-- Workers -->
  <rect x="70" y="120" width="90" height="30" class="agent-box"/>
  <text x="115" y="139" class="agent-text">Worker A</text>
  <rect x="70" y="170" width="90" height="30" class="agent-box"/>
  <text x="115" y="189" class="agent-text">Worker B</text>
  <rect x="70" y="220" width="90" height="30" class="agent-box"/>
  <text x="115" y="239" class="agent-text">Worker C</text>
  <!-- Arrows -->
  <line x1="120" y1="90" x2="115" y2="120" class="line-orch"/>
  <line x1="120" y1="90" x2="115" y2="170" class="line-orch"/>
  <line x1="120" y1="90" x2="115" y2="220" class="line-orch"/>

  <text x="120" y="280" class="desc">框架：OpenAI Swarm, CrewAI</text>
  <text x="120" y="295" class="desc">优点：可预测、可审计</text>
  <text x="120" y="310" class="desc">缺点：单点故障、扩展瓶颈</text>
  <text x="120" y="330" class="desc">适用：固定流水线任务</text>

  <!-- ===== 模式二：Peer-to-Peer ===== -->
  <rect x="240" y="10" width="200" height="340" class="cluster"/>
  <text x="340" y="30" class="label">Peer-to-Peer</text>
  <text x="340" y="45" class="desc">去中心化 · 全连通拓扑</text>

  <!-- Peers -->
  <rect x="280" y="80" width="90" height="30" class="agent-box"/>
  <text x="325" y="99" class="agent-text">Agent A</text>
  <rect x="260" y="160" width="90" height="30" class="agent-box"/>
  <text x="305" y="179" class="agent-text">Agent B</text>
  <rect x="330" y="160" width="90" height="30" class="agent-box"/>
  <text x="375" y="179" class="agent-text">Agent C</text>
  <!-- Arrows (bidirectional) -->
  <line x1="305" y1="110" x2="325" y2="110" class="line-peer"/>
  <line x1="330" y1="145" x2="370" y2="145" class="line-peer"/>
  <line x1="305" y1="190" x2="355" y2="150" class="line-peer"/>

  <text x="340" y="280" class="desc">框架：AutoGen Two-Agent, LangGraph</text>
  <text x="340" y="295" class="desc">优点：鲁棒、可扩展</text>
  <text x="340" y="310" class="desc">缺点：全局优化困难</text>
  <text x="340" y="330" class="desc">适用：头脑风暴、辩论推理</text>

  <!-- ===== 模式三：Hierarchical ===== -->
  <rect x="460" y="10" width="200" height="340" class="cluster"/>
  <text x="560" y="30" class="label">Hierarchical</text>
  <text x="560" y="45" class="desc">层级中心化 · 树型拓扑</text>

  <!-- Top Manager -->
  <rect x="510" y="60" width="100" height="30" class="orch-box"/>
  <text x="560" y="79" class="orch-text">Manager</text>
  <!-- Sub Managers -->
  <rect x="480" y="120" width="80" height="28" class="agent-box"/>
  <text x="520" y="138" class="agent-text">Sub-Mgr A</text>
  <rect x="560" y="120" width="80" height="28" class="agent-box"/>
  <text x="600" y="138" class="agent-text">Sub-Mgr B</text>
  <!-- Workers -->
  <rect x="475" y="180" width="55" height="25" class="agent-box"/>
  <text x="502" y="196" class="agent-text" font-size="8">W1</text>
  <rect x="535" y="180" width="55" height="25" class="agent-box"/>
  <text x="562" y="196" class="agent-text" font-size="8">W2</text>
  <rect x="595" y="180" width="55" height="25" class="agent-box"/>
  <text x="622" y="196" class="agent-text" font-size="8">W3</text>
  <!-- Arrows -->
  <line x1="545" y1="90" x2="520" y2="120" class="line-hier"/>
  <line x1="575" y1="90" x2="600" y2="120" class="line-hier"/>
  <line x1="520" y1="148" x2="502" y2="180" class="line-hier"/>
  <line x1="520" y1="148" x2="562" y2="180" class="line-hier"/>
  <line x1="600" y1="148" x2="622" y2="180" class="line-hier"/>

  <text x="560" y="280" class="desc">框架：CrewAI Hierarchical, AutoGen Nested</text>
  <text x="560" y="295" class="desc">优点：职责清晰、适合大规模</text>
  <text x="560" y="310" class="desc">缺点：层级深=延迟高</text>
  <text x="560" y="330" class="desc">适用：复杂项目分层管理</text>

  <!-- ===== 模式四：Federated ===== -->
  <rect x="680" y="10" width="200" height="340" class="cluster"/>
  <text x="780" y="30" class="label">Federated</text>
  <text x="780" y="45" class="desc">联邦自治 · 岛屿互联拓扑</text>

  <!-- Cluster 1 -->
  <rect x="695" y="65" width="80" height="100" rx="5" fill="#e8f8f5" stroke="#00b894" stroke-width="1"/>
  <text x="735" y="80" class="desc" fill="#00b894" font-weight="bold">集群 A</text>
  <rect x="705" y="90" width="55" height="20" class="agent-box" fill="#16213e"/>
  <text x="732" y="104" class="agent-text" font-size="7">A1</text>
  <rect x="705" y="115" width="55" height="20" class="agent-box" fill="#16213e"/>
  <text x="732" y="129" class="agent-text" font-size="7">A2</text>
  <text x="735" y="152" class="desc" font-size="7">(自治)</text>

  <!-- Cluster 2 -->
  <rect x="785" y="65" width="80" height="100" rx="5" fill="#e8f8f5" stroke="#00b894" stroke-width="1"/>
  <text x="825" y="80" class="desc" fill="#00b894" font-weight="bold">集群 B</text>
  <rect x="795" y="90" width="55" height="20" class="agent-box" fill="#16213e"/>
  <text x="822" y="104" class="agent-text" font-size="7">B1</text>
  <rect x="795" y="115" width="55" height="20" class="agent-box" fill="#16213e"/>
  <text x="822" y="129" class="agent-text" font-size="7">B2</text>
  <text x="825" y="152" class="desc" font-size="7">(自治)</text>

  <!-- Inter-cluster links -->
  <line x1="775" y1="115" x2="785" y2="115" class="line-fed" stroke="#00b894" stroke-width="2"/>
  <text x="780" y="110" class="desc" font-size="7" fill="#00b894">A2A</text>

  <!-- Cluster 3 -->
  <rect x="735" y="200" width="85" height="100" rx="5" fill="#e8f8f5" stroke="#00b894" stroke-width="1"/>
  <text x="777" y="215" class="desc" fill="#00b894" font-weight="bold">集群 C</text>
  <rect x="748" y="225" width="55" height="20" class="agent-box" fill="#16213e"/>
  <text x="775" y="239" class="agent-text" font-size="7">C1</text>
  <line x1="750" y1="215" x2="775" y2="215" class="line-fed" stroke="#00b894" stroke-width="2"/>

  <text x="780" y="280" class="desc">框架：Google A2A</text>
  <text x="780" y="295" class="desc">优点：组织边界清晰</text>
  <text x="780" y="310" class="desc">缺点：协议仍在演进</text>
  <text x="780" y="330" class="desc">适用：跨组织B2B协作</text>

  <!-- ===== 底部对比总结 ===== -->
  <rect x="20" y="370" width="860" height="370" rx="8" fill="#f8f9fa" stroke="#dee2e6" stroke-width="1"/>
  <text x="450" y="395" class="title" text-anchor="middle">四种架构模式的核心决策维度对比</text>

  <!-- 对比小表 -->
  <g transform="translate(40, 415)">
    <!-- Headers -->
    <rect x="0" y="0" width="120" height="25" fill="#16213e" rx="3"/>
    <text x="60" y="17" text-anchor="middle" fill="#fff" font-size="10" font-weight="bold">对比维度</text>
    <rect x="125" y="0" width="175" height="25" fill="#e94560" rx="3"/>
    <text x="212" y="17" text-anchor="middle" fill="#fff" font-size="10" font-weight="bold">Orchestrator-Worker</text>
    <rect x="305" y="0" width="175" height="25" fill="#0f3460" rx="3"/>
    <text x="392" y="17" text-anchor="middle" fill="#fff" font-size="10" font-weight="bold">Peer-to-Peer</text>
    <rect x="485" y="0" width="175" height="25" fill="#533483" rx="3"/>
    <text x="572" y="17" text-anchor="middle" fill="#fff" font-size="10" font-weight="bold">Hierarchical</text>
    <rect x="665" y="0" width="170" height="25" fill="#00b894" rx="3"/>
    <text x="750" y="17" text-anchor="middle" fill="#fff" font-size="10" font-weight="bold">Federated</text>

    <!-- Row 1: 通信数 -->
    <rect x="0" y="30" width="120" height="22" fill="#f0f0f0"/>
    <text x="60" y="45" text-anchor="middle" font-size="9">N个Agent通信次数</text>
    <rect x="125" y="30" width="175" height="22" fill="#fff5f5"/>
    <text x="212" y="45" text-anchor="middle" font-size="9">O(N)</text>
    <rect x="305" y="30" width="175" height="22" fill="#f0f5ff"/>
    <text x="392" y="45" text-anchor="middle" font-size="9">O(N²)</text>
    <rect x="485" y="30" width="175" height="22" fill="#f8f0ff"/>
    <text x="572" y="45" text-anchor="middle" font-size="9">O(N)</text>
    <rect x="665" y="30" width="170" height="22" fill="#f0fff8"/>
    <text x="750" y="45" text-anchor="middle" font-size="9">O(K) K=集群数</text>

    <!-- Row 2: 单点故障 -->
    <rect x="0" y="57" width="120" height="22" fill="#f0f0f0"/>
    <text x="60" y="72" text-anchor="middle" font-size="9">单点故障风险</text>
    <rect x="125" y="57" width="175" height="22" fill="#fff5f5"/>
    <text x="212" y="72" text-anchor="middle" font-size="9" fill="#e94560">高 (Orchestrator)</text>
    <rect x="305" y="57" width="175" height="22" fill="#f0f5ff"/>
    <text x="392" y="72" text-anchor="middle" font-size="9" fill="#0f3460">极低</text>
    <rect x="485" y="57" width="175" height="22" fill="#f8f0ff"/>
    <text x="572" y="72" text-anchor="middle" font-size="9" fill="#533483">中 (顶层Manager)</text>
    <rect x="665" y="57" width="170" height="22" fill="#f0fff8"/>
    <text x="750" y="72" text-anchor="middle" font-size="9" fill="#00b894">极低</text>

    <!-- Row 3: 审计难度 -->
    <rect x="0" y="84" width="120" height="22" fill="#f0f0f0"/>
    <text x="60" y="99" text-anchor="middle" font-size="9">可审计性</text>
    <rect x="125" y="84" width="175" height="22" fill="#fff5f5"/>
    <text x="212" y="99" text-anchor="middle" font-size="9">极高（集中日志）</text>
    <rect x="305" y="84" width="175" height="22" fill="#f0f5ff"/>
    <text x="392" y="99" text-anchor="middle" font-size="9">低（散落各Agent）</text>
    <rect x="485" y="84" width="175" height="22" fill="#f8f0ff"/>
    <text x="572" y="99" text-anchor="middle" font-size="9">中（需要追踪层级）</text>
    <rect x="665" y="84" width="170" height="22" fill="#f0fff8"/>
    <text x="750" y="99" text-anchor="middle" font-size="9">低（跨组织边界）</text>

    <!-- Row 4: 扩展性 -->
    <rect x="0" y="111" width="120" height="22" fill="#f0f0f0"/>
    <text x="60" y="126" text-anchor="middle" font-size="9">Agent扩展性</text>
    <rect x="125" y="111" width="175" height="22" fill="#fff5f5"/>
    <text x="212" y="126" text-anchor="middle" font-size="9">中（Orch瓶颈）</text>
    <rect x="305" y="111" width="175" height="22" fill="#f0f5ff"/>
    <text x="392" y="126" text-anchor="middle" font-size="9">极高</text>
    <rect x="485" y="111" width="175" height="22" fill="#f8f0ff"/>
    <text x="572" y="126" text-anchor="middle" font-size="9">高（分层扩展）</text>
    <rect x="665" y="111" width="170" height="22" fill="#f0fff8"/>
    <text x="750" y="126" text-anchor="middle" font-size="9">极高（独立扩缩）</text>

    <!-- Row 5: 延迟 -->
    <rect x="0" y="138" width="120" height="22" fill="#f0f0f0"/>
    <text x="60" y="153" text-anchor="middle" font-size="9">端到端延迟</text>
    <rect x="125" y="138" width="175" height="22" fill="#fff5f5"/>
    <text x="212" y="153" text-anchor="middle" font-size="9" fill="#e94560">低</text>
    <rect x="305" y="138" width="175" height="22" fill="#f0f5ff"/>
    <text x="392" y="153" text-anchor="middle" font-size="9" fill="#0f3460">中-高</text>
    <rect x="485" y="138" width="175" height="22" fill="#f8f0ff"/>
    <text x="572" y="153" text-anchor="middle" font-size="9" fill="#533483">中（层级开销）</text>
    <rect x="665" y="138" width="170" height="22" fill="#f0fff8"/>
    <text x="750" y="153" text-anchor="middle" font-size="9" fill="#00b894">高（跨网络）</text>

    <!-- 选择建议 -->
    <text x="450" y="195" text-anchor="middle" font-size="11" font-weight="bold" fill="#333">选择建议</text>
    <text x="450" y="215" text-anchor="middle" font-size="10" fill="#666">流程固定、效率优先 → Orchestrator-Worker</text>
    <text x="450" y="232" text-anchor="middle" font-size="10" fill="#666">创意发散、鲁棒优先 → Peer-to-Peer</text>
    <text x="450" y="249" text-anchor="middle" font-size="10" fill="#666">大规模分层管理 → Hierarchical</text>
    <text x="450" y="266" text-anchor="middle" font-size="10" fill="#666">跨组织、隐私优先 → Federated</text>
  </g>
</svg>
```

## 6.2 图示说明

上图展示了四种主流LLM多Agent架构的拓扑结构和核心对比。关键观察：

- **Orchestrator-Worker** 和 **Hierarchical** 本质上都是中心化模式，区别在于是否有中间管理层级。Hierarchical是Orchestrator-Worker的递归嵌套。
- **Peer-to-Peer** 和 **Federated** 都是去中心化模式，区别在于Peer-to-Peer假定Agent在同一信任域内，Federated假定Agent分布在有组织边界的多个信任域中。
- 通信开销方面，Peer-to-Peer的O(N²)是最高的，但实践中N通常不会很大（多数LLM多Agent系统在2-10个Agent之间），因此通信开销不是主要瓶颈。

---

# 条目7（SVG-2）：Blackboard模式与Market-based模式拓扑图

## 7.1 Blackboard模式 —— 共享内存协作

```svg
<svg viewBox="0 0 900 400" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .subtitle { font-size: 11px; fill: #666; }
      .agent-box { fill: #16213e; stroke: none; rx: 6; }
      .agent-text { font-size: 10px; fill: #fff; text-anchor: middle; }
      .bb-box { fill: #ffc107; stroke: #e0a800; stroke-width: 2; rx: 6; }
      .bb-text { font-size: 11px; fill: #333; text-anchor: middle; font-weight: bold; }
      .market-box { fill: #fd7e14; stroke: #e06a00; stroke-width: 2; rx: 6; }
      .market-text { font-size: 11px; fill: #fff; text-anchor: middle; font-weight: bold; }
      .ctrl-box { fill: #6c757d; stroke: #555; stroke-width: 1.5; rx: 6; }
      .ctrl-text { font-size: 9px; fill: #fff; text-anchor: middle; }
      .line-bb { stroke: #ffc107; stroke-width: 1.5; fill: none; stroke-dasharray: 4,2; }
      .line-market { stroke: #fd7e14; stroke-width: 1.5; fill: none; }
      .line-ctrl { stroke: #6c757d; stroke-width: 1; fill: none; stroke-dasharray: 3,3; }
      .label { font-size: 12px; font-weight: bold; fill: #333; text-anchor: middle; }
      .desc { font-size: 9px; fill: #888; text-anchor: middle; }
      .note { font-size: 9px; fill: #888; }
    </style>
    <marker id="arrowBB" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#ffc107"/>
    </marker>
    <marker id="arrowMarket" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#fd7e14"/>
    </marker>
    <marker id="arrowCtrl" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#6c757d"/>
    </marker>
  </defs>

  <!-- ===== 左半：Blackboard ===== -->
  <text x="230" y="25" class="title" text-anchor="middle">经典Blackboard模式</text>
  <text x="230" y="42" class="subtitle" text-anchor="middle">共享数据结构驱动的间接协作</text>

  <!-- Blackboard -->
  <rect x="130" y="60" width="200" height="65" class="bb-box"/>
  <text x="230" y="80" class="bb-text">Blackboard（黑板）</text>
  <text x="230" y="97" class="bb-text" font-size="9">共享数据结构 · 部分解 · 全局状态</text>
  <text x="230" y="112" class="bb-text" font-size="9">向量数据库 / 共享文档 / 消息队列</text>

  <!-- Controller -->
  <rect x="320" y="140" width="80" height="25" class="ctrl-box"/>
  <text x="360" y="156" class="ctrl-text">Controller</text>
  <text x="360" y="175" font-size="8" fill="#666" text-anchor="middle">触发匹配</text>

  <!-- Agents reading/writing -->
  <rect x="30" y="140" width="80" height="25" class="agent-box"/>
  <text x="70" y="156" class="agent-text">Agent A</text>
  <text x="70" y="178" font-size="8" fill="#888" text-anchor="middle">专家知识源1</text>

  <rect x="180" y="200" width="80" height="25" class="agent-box"/>
  <text x="220" y="216" class="agent-text">Agent B</text>
  <text x="220" y="238" font-size="8" fill="#888" text-anchor="middle">专家知识源2</text>

  <rect x="380" y="200" width="80" height="25" class="agent-box"/>
  <text x="420" y="216" class="agent-text">Agent C</text>
  <text x="420" y="238" font-size="8" fill="#888" text-anchor="middle">专家知识源3</text>

  <!-- Arrows -->
  <line x1="110" y1="152" x2="155" y2="125" class="line-bb" marker-end="url(#arrowBB)"/>
  <line x1="155" y1="110" x2="110" y2="152" class="line-bb"/>
  <line x1="220" y1="200" x2="210" y2="130" class="line-bb" marker-end="url(#arrowBB)"/>
  <line x1="200" y1="120" x2="220" y2="200" class="line-bb"/>
  <line x1="420" y1="200" x2="300" y2="130" class="line-bb" marker-end="url(#arrowBB)"/>
  <line x1="290" y1="120" x2="400" y2="200" class="line-bb"/>

  <!-- Controller to BB -->
  <line x1="360" y1="140" x2="280" y2="120" class="line-ctrl" marker-end="url(#arrowCtrl)"/>

  <!-- LLM变体说明 -->
  <rect x="30" y="270" width="400" height="110" rx="6" fill="#fff8e1" stroke="#ffc107" stroke-width="1"/>
  <text x="230" y="290" font-size="11" font-weight="bold" fill="#333" text-anchor="middle">LLM Agent时代的Blackboard变体</text>
  <text x="40" y="310" font-size="9" fill="#666">① Memory-Grounded：多个Agent通过共享向量数据库异步读写，</text>
  <text x="50" y="327" font-size="9" fill="#666">不直接对话，类似Autogen teachable agent + shared memory</text>
  <text x="40" y="347" font-size="9" fill="#666">② Shared Notebook：如ChatDev的Shared Mind，多Agent通过</text>
  <text x="50" y="364" font-size="9" fill="#666">共享文档协同编程，黑板=Notebook文件</text>

  <!-- ===== 右半：Market-based ===== -->
  <text x="670" y="25" class="title" text-anchor="middle">经典Market-based模式</text>
  <text x="670" y="42" class="subtitle" text-anchor="middle">市场竞价驱动的任务分配</text>

  <!-- Task Announcer -->
  <rect x="620" y="60" width="100" height="30" class="market-box"/>
  <text x="670" y="80" class="market-text">任务公告</text>

  <!-- Bidders -->
  <rect x="500" y="120" width="80" height="25" class="agent-box"/>
  <text x="540" y="136" class="agent-text">Agent A</text>
  <text x="540" y="158" font-size="8" fill="#888" text-anchor="middle">投标方</text>

  <rect x="630" y="120" width="80" height="25" class="agent-box"/>
  <text x="670" y="136" class="agent-text">Agent B</text>
  <text x="670" y="158" font-size="8" fill="#888" text-anchor="middle">投标方</text>

  <rect x="760" y="120" width="80" height="25" class="agent-box"/>
  <text x="800" y="136" class="agent-text">Agent C</text>
  <text x="800" y="158" font-size="8" fill="#888" text-anchor="middle">投标方</text>

  <!-- Evaluator -->
  <rect x="620" y="190" width="100" height="30" class="market-box" fill="#e65100"/>
  <text x="670" y="210" class="market-text">评标 & 签约</text>

  <!-- Arrows: Announce -->
  <line x1="670" y1="90" x2="550" y2="120" class="line-market" marker-end="url(#arrowMarket)"/>
  <line x1="670" y1="90" x2="680" y2="120" class="line-market" marker-end="url(#arrowMarket)"/>
  <line x1="670" y1="90" x2="790" y2="120" class="line-market" marker-end="url(#arrowMarket)"/>

  <!-- Arrows: Bid -->
  <line x1="550" y1="145" x2="620" y2="190" class="line-market" stroke-dasharray="4,2"/>
  <line x1="680" y1="145" x2="635" y2="190" class="line-market" stroke-dasharray="4,2"/>
  <line x1="790" y1="145" x2="680" y2="190" class="line-market" stroke-dasharray="4,2"/>

  <!-- LLM变体说明 -->
  <rect x="470" y="270" width="400" height="110" rx="6" fill="#fff3e0" stroke="#fd7e14" stroke-width="1"/>
  <text x="670" y="290" font-size="11" font-weight="bold" fill="#333" text-anchor="middle">LLM Agent时代的Market-based变体</text>
  <text x="480" y="310" font-size="9" fill="#666">① Agent Router Bidding：Router让多个Agent"自荐"（描述自己</text>
  <text x="490" y="327" font-size="9" fill="#666">为什么适合该任务），LLM评估自荐文本做路由决策</text>
  <text x="480" y="347" font-size="9" fill="#666">② Multi-Model Bidding：同一任务发给多个模型（GPT-4/Claude/</text>
  <text x="490" y="364" font-size="9" fill="#666">Gemini），根据质量+成本+延迟选择最佳结果</text>

</svg>
```

## 7.2 图示说明

**Blackboard模式**的核心思想是：Agent之间不直接通信，通过共享的"黑板"数据结构间接协作。Controller监视黑板状态，当某个部分解出现时触发匹配的专家Agent来贡献知识。

在LLM Agent时代，黑板可以是：① 共享向量数据库（Memory-Grounded模式）；② 共享文档/Notebook（ChatDev的Shared Mind）。核心优势是Agent间完全解耦，核心劣势是效率依赖于黑板上信息的分发机制和Controller的触发准确性。

**Market-based模式**的核心思想是：Agent通过竞标争夺任务执行权。在LLM Agent时代，"竞价式路由"已经融入到Orchestrator-Worker的增强变体中——Router不是硬编码路由规则，而是让Agent"自荐"，然后LLM评估自荐质量做决策。

**为什么这两个模式不重点展开？** Blackboard的"间接协作"优势在LLM Agent的自然语言对话能力面前被弱化（为什么要走共享数据结构间接通信而不是直接对话？）；Market-based的"竞价分配"作为一种路由策略本身很有价值，但作为一个独立的架构范式出现的频率很低，更多是Orchestrator模式的一种增强机制。

---

# 条目8：单Agent vs 多Agent vs Agent Swarm 的分界线

## 8.1 核心区别

| 维度 | 单Agent + 工具 | 多Agent（本文主体） | Agent Swarm |
|------|---------------|-------------------|-------------|
| Agent实例数 | 1个 | 2-N个（每个独立） | 大量（通常10+）同质/异质 |
| 决策权 | 唯一个体决策 | 各自独立决策 | 涌现式集体决策 |
| 推理 | 线性"感知→推理→行动" | Agent间有语义交互 | 简单规则 → 复杂行为 |
| 通信 | Agent→工具（单向调用） | Agent↔Agent（双向对话） | Agent↔Agent（局部广播） |
| 典型实现 | GPT-4 + function calling | CrewAI, AutoGen | OpenAI Swarm Handoffs, 群体智慧模式 |
| 类比 | 单人完成任务 | 团队协作 | 蚁群/蜂群涌现行为 |

## 8.2 为什么function calling ≠ 多Agent？

一个常见误区：看到系统里有多个function calls，就以为是"多Agent"。

**两个关键测试问题：**

1. 工具执行过程中，有没有产生**新的推理**？——如果工具只是执行了一个数据库查询并返回结果，每次返回的数据LLM只是"读取"而没有其他Agent参与理解/评估，那不是多Agent。
2. 工具调用之间，有没有**独立的Agent自主决策**？——如果每一步工具调用都由同一个LLM实例自己决策（"调用A→拿到结果→决定调用B"），那仍然是单Agent。多Agent需要的是：Agent 1 决策调用了Agent 2，Agent 2 **独立推理**后决定回复什么，这个回复可能完全改变Agent 1的原计划。

## 8.3 判断决策树

```
开始
 │
 ├─ 系统中有 ≥2 个独立LLM推理实例？ ──否──→ 单Agent系统（本文不讨论）
 │
 是
 │
 ├─ Agent间是否有对话/协商（非单向API调用）？ ──否──→ 单Agent多工具系统
 │
 是
 │
 ├─ 每个Agent是否自主决策（非被唯一编排器严格调度）？ ──否──→ 编排型多Agent（属本文范围）
 │
 是
 │
 ├─ Agent数量 ≥10 且个体行为简单（非复杂推理）？ ──是──→ Agent Swarm（边缘，简提）
 │
 否
 │
 └─→ 协作型多Agent（本文讨论主体）
```

## 8.4 边界案例一：LangGraph Dynamic Routing（单LLM多工具）

**系统描述：** 一个LangGraph图定义了多个节点，每个节点封装了不同的LLM调用和工具操作。图的边由LLM Router根据当前状态动态选择。

**判断过程：**
1. 多个独立LLM推理实例？→ **否**（虽然每个节点可能调用LLM，但它们是同一个Agent的不同执行步骤，共享同一个推理线程和身份）
2. → **结论：单Agent系统。** 名称中的"routing"只是图的路由逻辑，不是Agent间通信。

## 8.5 边界案例二：CrewAI 2-Agent协作（研究员+评审员）

**系统描述：** 一个"研究员"Agent搜索资料并撰写初稿，一个"评审员"Agent审查初稿并提修改意见。CrewAI Sequential Process串联。

**判断过程：**
1. 多个独立LLM推理实例？→ **是**（2个Agent各有独立的LLM调用、system prompt、工具）
2. Agent间有对话/协商？→ **是**（评审员发送审查意见，研究员可回应/修改）
3. 每个Agent自主决策？→ **是**（评审员独立决定哪些部分需要修改，研究员决定如何修改）
4. Agent数量 ≥10？→ **否**
5. → **结论：协作型多Agent系统，本文讨论主体。**

## 8.6 边界案例三：GPT-4 + 多个function calls

**系统描述：** 单次用户请求中，GPT-4依次调用了"搜索网页→读取搜索结果→调用翻译API→生成Markdown"四个工具。

**判断过程：**
1. 多个独立LLM推理实例？→ **否**（始终是同一个GPT-4实例在做所有决策调用）
2. → **结论：单Agent多工具系统。** 工具调用的多样性 ≠ Agent的多实例性。

**来源标注：** LangGraph官方文档 "How-to Guides: Dynamic Routing" (langchain.com)；CrewAI官方文档 "Quickstart - Multi-Agent Crew" (docs.crewai.com)；OpenAI "Function Calling Guide" (platform.openai.com)。

---

# 条目9：历史溯源 —— 三股洪流的汇合

## 9.1 溯源地图说明

本条目采用 **"时间轴 + 三股概念支流"** 的可视化形式：
- **横轴**：时间（1980年 → 2025年）
- **纵轴**：三股支流 —— MAS理论与架构 / 分布式AI与系统工程 / LLM与Agent框架
- 标注关键节点、里程碑事件和三股支流的交汇点

## 9.2 溯源地图

```svg
<svg viewBox="0 0 900 520" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .label { font-size: 14px; font-weight: bold; fill: #1a1a2e; }
      .stream-label { font-size: 12px; font-weight: bold; }
      .event-text { font-size: 9px; fill: #444; }
      .event-year { font-size: 8px; fill: #888; }
      .connector { stroke: #aaa; stroke-width: 1; fill: none; }
      .merge { stroke: #e94560; stroke-width: 2.5; fill: none; stroke-dasharray: 8,4; }
      .merge-label { font-size: 10px; fill: #e94560; font-weight: bold; }
    </style>
  </defs>

  <!-- 背景 -->
  <rect x="0" y="0" width="900" height="520" fill="#fafafa"/>
  <text x="450" y="20" class="label" text-anchor="middle">多Agent系统的三条历史支流</text>
  <text x="450" y="38" font-size="10" fill="#888" text-anchor="middle">1980                          1990                          2000                          2010                          2020                          2025</text>

  <!-- 时间轴 -->
  <line x1="50" y1="55" x2="850" y2="55" stroke="#333" stroke-width="1.5"/>
  <text x="130" y="50" font-size="7" fill="#999" text-anchor="middle">1980</text>
  <text x="210" y="50" font-size="7" fill="#999" text-anchor="middle">1984</text>
  <text x="290" y="50" font-size="7" fill="#999" text-anchor="middle">1990</text>
  <text x="370" y="50" font-size="7" fill="#999" text-anchor="middle">2000</text>
  <text x="450" y="50" font-size="7" fill="#999" text-anchor="middle">2010</text>
  <text x="530" y="50" font-size="7" fill="#999" text-anchor="middle">2014</text>
  <text x="610" y="50" font-size="7" fill="#999" text-anchor="middle">2017</text>
  <text x="690" y="50" font-size="7" fill="#999" text-anchor="middle">2020</text>
  <text x="770" y="50" font-size="7" fill="#999" text-anchor="middle">2022</text>
  <text x="830" y="50" font-size="7" fill="#999" text-anchor="middle">2025</text>

  <!-- ===== 支流一：MAS理论与架构 ===== -->
  <rect x="15" y="65" width="875" height="130" rx="5" fill="#e3f2fd" stroke="#1565c0" stroke-width="1" opacity="0.5"/>
  <text x="40" y="85" class="stream-label" fill="#1565c0">支流一：MAS理论与架构（学术驱动）</text>

  <!-- 1980: Contract Net -->
  <rect x="110" y="95" width="65" height="28" rx="3" fill="#bbdefb" stroke="#1565c0" stroke-width="1"/>
  <text x="142" y="106" class="event-text" text-anchor="middle">合同网协议</text>
  <text x="142" y="118" class="event-year" text-anchor="middle">Smith, 1980</text>
  <line x1="130" y1="55" x2="142" y2="95" class="connector"/>

  <!-- 1990s: DAI / BDI -->
  <rect x="245" y="95" width="65" height="28" rx="3" fill="#bbdefb" stroke="#1565c0" stroke-width="1"/>
  <text x="277" y="106" class="event-text" text-anchor="middle">分布式AI</text>
  <text x="277" y="118" class="event-year" text-anchor="middle">Bond &amp; Gasser</text>
  <line x1="290" y1="55" x2="277" y2="95" class="connector"/>

  <!-- 1995: BDI -->
  <rect x="320" y="95" width="75" height="28" rx="3" fill="#bbdefb" stroke="#1565c0" stroke-width="1"/>
  <text x="357" y="106" class="event-text" text-anchor="middle">BDI模型</text>
  <text x="357" y="118" class="event-year" text-anchor="middle">Rao 95</text>
  <line x1="370" y1="55" x2="357" y2="95" class="connector"/>

  <!-- 2000s: MAS教科书 -->
  <rect x="400" y="95" width="85" height="28" rx="3" fill="#bbdefb" stroke="#1565c0" stroke-width="1"/>
  <text x="442" y="106" class="event-text" text-anchor="middle">MAS导论</text>
  <text x="442" y="118" class="event-year" text-anchor="middle">Wooldridge 00</text>
  <line x1="450" y1="55" x2="442" y2="95" class="connector"/>

  <!-- 黑board / Market -->
  <rect x="120" y="139" width="90" height="22" rx="3" fill="#e8eaf6" stroke="#7986cb" stroke-width="1"/>
  <text x="165" y="153" font-size="8" fill="#555" text-anchor="middle">Blackboard / Market-based</text>

  <rect x="300" y="139" width="120" height="22" rx="3" fill="#e8eaf6" stroke="#7986cb" stroke-width="1"/>
  <text x="360" y="153" font-size="8" fill="#555" text-anchor="middle">Orchestrator-Worker / Hierarchical / P2P</text>

  <!-- ===== 支流二：分布式AI与系统工程 ===== -->
  <rect x="15" y="210" width="875" height="90" rx="5" fill="#e8f5e9" stroke="#2e7d32" stroke-width="1" opacity="0.5"/>
  <text x="40" y="230" class="stream-label" fill="#2e7d32">支流二：分布式AI与系统工程（工程驱动）</text>

  <!-- 2014: K8s -->
  <rect x="500" y="240" width="80" height="28" rx="3" fill="#c8e6c9" stroke="#2e7d32" stroke-width="1"/>
  <text x="540" y="251" class="event-text" text-anchor="middle">Kubernetes</text>
  <text x="540" y="263" class="event-year" text-anchor="middle">2014</text>
  <line x1="530" y1="55" x2="540" y2="240" class="connector"/>

  <!-- Spark -->
  <rect x="420" y="240" width="65" height="28" rx="3" fill="#c8e6c9" stroke="#2e7d32" stroke-width="1"/>
  <text x="452" y="251" class="event-text" text-anchor="middle">Spark</text>
  <text x="452" y="263" class="event-year" text-anchor="middle">2014</text>

  <!-- 2020: Ray -->
  <rect x="660" y="240" width="65" height="28" rx="3" fill="#c8e6c9" stroke="#2e7d32" stroke-width="1"/>
  <text x="692" y="251" class="event-text" text-anchor="middle">Ray框架</text>
  <text x="692" y="263" class="event-year" text-anchor="middle">2020</text>
  <line x1="690" y1="55" x2="692" y2="240" class="connector"/>

  <!-- ===== 支流三：LLM与Agent框架 ===== -->
  <rect x="15" y="315" width="875" height="200" rx="5" fill="#fff3e0" stroke="#e65100" stroke-width="1" opacity="0.5"/>
  <text x="40" y="335" class="stream-label" fill="#e65100">支流三：LLM与Agent框架（爆发驱动）</text>

  <!-- Transformer -->
  <rect x="590" y="345" width="75" height="28" rx="3" fill="#ffe0b2" stroke="#e65100" stroke-width="1"/>
  <text x="627" y="356" class="event-text" text-anchor="middle">Transformer</text>
  <text x="627" y="368" class="event-year" text-anchor="middle">2017</text>
  <line x1="610" y1="55" x2="627" y2="345" class="connector"/>

  <!-- GPT-3 -->
  <rect x="690" y="345" width="70" height="28" rx="3" fill="#ffe0b2" stroke="#e65100" stroke-width="1"/>
  <text x="725" y="356" class="event-text" text-anchor="middle">GPT-3</text>
  <text x="725" y="368" class="event-year" text-anchor="middle">2020</text>
  <line x1="690" y1="55" x2="725" y2="345" class="connector"/>

  <!-- ChatGPT -->
  <rect x="750" y="345" width="70" height="28" rx="3" fill="#ff8a65" stroke="#e65100" stroke-width="1.5"/>
  <text x="785" y="356" class="event-text" text-anchor="middle" font-weight="bold" fill="#fff">ChatGPT</text>
  <text x="785" y="368" class="event-year" text-anchor="middle" fill="#fff">2022.11</text>
  <line x1="770" y1="55" x2="785" y2="345" class="connector"/>

  <!-- AutoGen -->
  <rect x="750" y="395" width="80" height="28" rx="3" fill="#ffcc80" stroke="#e65100" stroke-width="1"/>
  <text x="790" y="406" class="event-text" text-anchor="middle">AutoGen</text>
  <text x="790" y="418" class="event-year" text-anchor="middle">2023.09</text>

  <!-- CrewAI -->
  <rect x="750" y="435" width="80" height="28" rx="3" fill="#ffcc80" stroke="#e65100" stroke-width="1"/>
  <text x="790" y="446" class="event-text" text-anchor="middle">CrewAI</text>
  <text x="790" y="458" class="event-year" text-anchor="middle">2023.10</text>

  <!-- LangGraph -->
  <rect x="690" y="435" width="80" height="28" rx="3" fill="#ffcc80" stroke="#e65100" stroke-width="1"/>
  <text x="730" y="446" class="event-text" text-anchor="middle">LangGraph</text>
  <text x="730" y="458" class="event-year" text-anchor="middle">2024.01</text>

  <!-- OpenAI Swarm -->
  <rect x="620" y="435" width="80" height="28" rx="3" fill="#ffcc80" stroke="#e65100" stroke-width="1"/>
  <text x="660" y="446" class="event-text" text-anchor="middle">OpenAI Swarm</text>
  <text x="660" y="458" class="event-year" text-anchor="middle">2024.10</text>

  <!-- Google A2A -->
  <rect x="540" y="435" width="80" height="28" rx="3" fill="#ffcc80" stroke="#e65100" stroke-width="1"/>
  <text x="580" y="446" class="event-text" text-anchor="middle">Google A2A</text>
  <text x="580" y="458" class="event-year" text-anchor="middle">2025.04</text>

  <!-- Function Calling -->
  <rect x="750" y="475" width="90" height="25" rx="3" fill="#fff3e0" stroke="#e65100" stroke-width="1"/>
  <text x="795" y="491" class="event-text" text-anchor="middle">function calling工具范式</text>

  <!-- ===== 汇合标记 ===== -->
  <!-- 第一次汇合：LLM + MAS 概念 = -->
  <line x1="770" y1="345" x2="450" y2="180" class="merge"/>
  <text x="560" y="260" class="merge-label">第一次汇合：LLM Agent</text>
  <text x="560" y="275" font-size="9" fill="#e94560">借用MAS概念描述LLM Agent行为</text>

  <!-- 第二次汇合：AutoGen等框架 + MAS理论 = -->
  <line x1="790" y1="395" x2="450" y2="160" class="merge"/>
  <text x="500" y="320" class="merge-label">第二次汇合：多Agent框架</text>
  <text x="500" y="335" font-size="9" fill="#e94560">AutoGen/CrewAI实现MAS架构</text>

  <!-- 第三次汇合：系统 + 协议 = -->
  <line x1="580" y1="435" x2="580" y2="290" stroke="#e94560" stroke-width="2" stroke-dasharray="6,3"/>
  <text x="520" y="380" class="merge-label">第三次汇合：标准协议</text>
  <text x="520" y="395" font-size="9" fill="#e94560">A2A实现跨框架互操作</text>

</svg>
```

## 9.3 关键交汇事件

### 第一次汇合：LLM Agent 概念的出现（2022-2023）

当ChatGPT让"用自然语言指示AI做事"成为日常，ReAct（Yao et al., 2022）和AutoGPT等项目率先把LLM包装成"Agent"。这不是简单的品牌命名——它把经典MAS理论中的"Agent以推理驱动行动"这一核心假设，从学术论文搬到了GitHub仓库。

此时MAS概念被重新发现和借用，但借用是选择性的——"自主性"和"社交性"被频繁使用，"BDI"被完全忽略。原因：LLM Agent的设计者大多没有MAS学术背景，他们是从产品直觉出发设计"Agent"的。

### 第二次汇合：多Agent框架的爆发（2023.09-2024.01）

AutoGen（Microsoft Research, 2023.09）首次在LLM生态中系统性地提出"multi-agent conversation"概念。CrewAI（2023.10）将多Agent打包成"AI团队"的产品隐喻。LangGraph（2024.01）从状态机视角解决了Agent间的控制流问题。

这个阶段，"编排"一词开始频繁出现——它同时吸收了三股支流的语义：MAS的架构模式、分布式系统的任务调度、LLM的数百万行"对话即协作"范式。

### 第三次汇合：标准化协议的出现（2025.04）

Google A2A的出现标志着多Agent系统从"框架内的玩具"走向"跨组织互操作"——类似于SOA时代HTTP/XML/REST协议的标准化过程。当多个独立团队需要让Agent互操作时，框架级的耦合成为瓶颈，协议成为必要的抽象层。同期Anthropic发布的MCP（Model Context Protocol）虽然名字也带"Protocol"，但它解决的是另一个问题——**Agent如何连接外部工具和数据源**（Agent ↔ Resources），而非Agent间的通信（Agent ↔ Agent）。两者是互补关系而非同类。

**来源标注：** Smith, "The Contract Net Protocol", IEEE Transactions (1980)；Wooldridge & Jennings, "Intelligent Agents: Theory and Practice" (1995)；Bond & Gasser, "Readings in Distributed AI" (1988)；Weiss, "Multiagent Systems" (2nd ed, MIT Press, 2013)；Radford et al., "Improving Language Understanding by Generative Pre-Training" (OpenAI, 2018)；Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models" (2022)；Wu et al., "AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation" (2023)；Google, "A2A Protocol" (2025)。

---

# 条目10：核心权衡维度坐标系

## 10.1 为什么要建立坐标系

后面的维度将深入技术细节（消息协议、状态管理、容错机制等）。如果不先建立评价坐标系，后续每一维度的讨论都会是孤立的。以下五大维度是所有多Agent架构的核心权衡维度：

## 10.2 五大权衡维度

| 维度 | 定义 | 典型度量 | 为什么重要 |
|------|------|---------|-----------|
| **延迟（Latency）** | 从任务提交到获得最终结果的时间 | P50/P95/P99 端到端延迟（秒） | 直接影响用户体验；不适合交互式场景的架构在产线无法使用 |
| **吞吐（Throughput）** | 单位时间内可处理的并发任务数 | QPS / TPM（任务/分钟） | 决定系统的扩展成本和规模上限 |
| **一致性（Consistency）** | 多个Agent对同一事实/状态的认知一致程度 | 冲突检测率 / 分歧解决时间 | 不一致的Agent可能相互矛盾或产生错误输出 |
| **容错（Fault Tolerance）** | Agent或通信链路故障后系统的恢复能力 | RTO（恢复时间）/ RPO（数据丢失量） | LLM API本身已有不可靠性，叠加多Agent通信让故障面更大 |
| **成本（Cost）** | 计算和API调用的经济成本 | Token消耗 / API调用次数 × 单价 | LLM API调用的边际成本不容忽视；多Agent系统天然比单Agent多N倍的LLM调用 |

## 10.3 六种架构模式在各维度的定性评分

| 架构模式 | 延迟 | 吞吐 | 一致性 | 容错 | 成本 | 最佳场景 |
|---------|------|------|--------|------|------|---------|
| **Orchestrator-Worker** | ★★★★★（最低） | ★★★☆☆ | ★★★★★（最高） | ★★☆☆☆（Orch单点） | ★★★☆☆ | 固定流水线、低延迟要求 |
| **Peer-to-Peer** | ★★☆☆☆ | ★★★★★（最高） | ★★★☆☆ | ★★★★★（最高） | ★★☆☆☆（N²通信） | 创意发散、高鲁棒性 |
| **Hierarchical** | ★★★★☆ | ★★★★☆ | ★★★★☆ | ★★★☆☆ | ★★★☆☆ | 大规模分层管理 |
| **Federated** | ★☆☆☆☆（跨网络） | ★★★★★ | ★★☆☆☆（跨组织） | ★★★★★ | ★★☆☆☆ | 跨组织B2B |
| **Blackboard** | ★★☆☆☆ | ★★★☆☆ | ★★★☆☆ | ★★★★☆ | ★★★☆☆ | 异步知识积累 |
| **Market-based** | ★★☆☆☆（竞标开销） | ★★★★☆ | ★★★☆☆ | ★★★★☆ | ★★☆☆☆（多报价） | 动态任务分配 |

## 10.4 权衡雷达图

```svg
<svg viewBox="0 0 820 620" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <style>
      text { font-family: 'Segoe UI', Arial, sans-serif; }
      .title { font-size: 16px; font-weight: bold; fill: #1a1a2e; }
      .label { font-size: 11px; font-weight: bold; fill: #333; text-anchor: middle; }
      .small { font-size: 9px; fill: #666; }
    </style>
  </defs>

  <text x="410" y="22" class="title" text-anchor="middle">五大权衡维度的雷达图对比</text>
  <text x="410" y="40" class="small" text-anchor="middle">空点=1分(最差) | 外圈=5分(最优) | 实线=主流 / 虚线=经典</text>

  <!-- ===== 左上：四种主流模式 ===== -->
  <g transform="translate(15, 55)">
    <text x="190" y="15" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">主流模式</text>

    <!-- 网格 (5边形，4层) -->
    <polygon points="190,70 385,155 355,310 25,310 -5,155" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,100 353,160 328,280 52,280 27,160" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,130 320,168 300,250 80,250 60,168" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,160 288,175 273,220 107,220 92,175" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,190 255,182 245,195 135,195 125,182" fill="none" stroke="#eee" stroke-width="1"/>

    <!-- 轴线 -->
    <line x1="190" y1="310" x2="190" y2="70" stroke="#ccc" stroke-width="0.5"/>
    <line x1="-5" y1="155" x2="385" y2="155" stroke="#ccc" stroke-width="0.5"/>

    <!-- 顶点 -->
    <text x="190" y="62" class="label">延迟↓</text>
    <text x="400" y="158" class="label">吞吐↑</text>
    <text x="355" y="325" class="label">一致性↑</text>
    <text x="10" y="325" class="label">容错↑</text>
    <text x="-20" y="158" class="label">成本↓</text>

    <!-- Orch-Worker (红, 实线, 5-3-5-2-3) -->
    <polygon points="190,85 335,180 340,300 110,295 50,190"
             fill="#e94560" opacity="0.1" stroke="#e94560" stroke-width="2"/>
    <circle cx="190" cy="85" r="4" fill="#e94560"/><circle cx="335" cy="180" r="4" fill="#e94560"/>
    <circle cx="340" cy="300" r="4" fill="#e94560"/><circle cx="110" cy="295" r="4" fill="#e94560"/>
    <circle cx="50" cy="190" r="4" fill="#e94560"/>

    <!-- P2P (蓝, 实线, 2-5-3-5-2) -->
    <polygon points="190,230 385,170 310,290 70,275 90,210"
             fill="#0f3460" opacity="0.1" stroke="#0f3460" stroke-width="2"/>
    <circle cx="190" cy="230" r="4" fill="#0f3460"/><circle cx="385" cy="170" r="4" fill="#0f3460"/>
    <circle cx="310" cy="290" r="4" fill="#0f3460"/><circle cx="70" cy="275" r="4" fill="#0f3460"/>
    <circle cx="90" cy="210" r="4" fill="#0f3460"/>

    <!-- Hierarchical (紫, 实线, 4-4-4-3-3) -->
    <polygon points="190,125 345,178 330,290 130,290 60,200"
             fill="#533483" opacity="0.1" stroke="#533483" stroke-width="2"/>
    <circle cx="190" cy="125" r="4" fill="#533483"/><circle cx="345" cy="178" r="4" fill="#533483"/>
    <circle cx="330" cy="290" r="4" fill="#533483"/><circle cx="130" cy="290" r="4" fill="#533483"/>
    <circle cx="60" cy="200" r="4" fill="#533483"/>

    <!-- Federated (绿, 实线, 1-5-2-5-2) -->
    <polygon points="190,305 385,170 285,300 70,275 120,225"
             fill="#00b894" opacity="0.1" stroke="#00b894" stroke-width="2"/>
    <circle cx="190" cy="305" r="4" fill="#00b894"/><circle cx="385" cy="170" r="4" fill="#00b894"/>
    <circle cx="285" cy="300" r="4" fill="#00b894"/><circle cx="70" cy="275" r="4" fill="#00b894"/>
    <circle cx="120" cy="225" r="4" fill="#00b894"/>

    <!-- 图例 -->
    <g transform="translate(10, 315)">
      <line x1="0" y1="6" x2="16" y2="6" stroke="#e94560" stroke-width="2"/><text x="21" y="10" class="small">Orch-Worker</text>
      <line x1="110" y1="6" x2="126" y2="6" stroke="#0f3460" stroke-width="2"/><text x="131" y="10" class="small">P2P</text>
      <line x1="200" y1="6" x2="216" y2="6" stroke="#533483" stroke-width="2"/><text x="221" y="10" class="small">Hierarchical</text>
      <line x1="300" y1="6" x2="316" y2="6" stroke="#00b894" stroke-width="2"/><text x="321" y="10" class="small">Federated</text>
    </g>
  </g>

  <!-- ===== 右上：两种经典模式 ===== -->
  <g transform="translate(410, 55)">
    <text x="190" y="15" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">经典模式</text>

    <polygon points="190,70 385,155 355,310 25,310 -5,155" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,100 353,160 328,280 52,280 27,160" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,130 320,168 300,250 80,250 60,168" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,160 288,175 273,220 107,220 92,175" fill="none" stroke="#eee" stroke-width="1"/>
    <polygon points="190,190 255,182 245,195 135,195 125,182" fill="none" stroke="#eee" stroke-width="1"/>

    <line x1="190" y1="310" x2="190" y2="70" stroke="#ccc" stroke-width="0.5"/>
    <line x1="-5" y1="155" x2="385" y2="155" stroke="#ccc" stroke-width="0.5"/>

    <text x="190" y="62" class="label">延迟↓</text>
    <text x="400" y="158" class="label">吞吐↑</text>
    <text x="355" y="325" class="label">一致性↑</text>
    <text x="10" y="325" class="label">容错↑</text>
    <text x="-20" y="158" class="label">成本↓</text>

    <!-- Blackboard (黄, 虚线, 2-3-3-4-3) -->
    <polygon points="190,230 330,200 295,285 90,285 90,210"
             fill="#ffc107" opacity="0.12" stroke="#ffc107" stroke-width="2" stroke-dasharray="6,3"/>
    <circle cx="190" cy="230" r="4" fill="#ffc107"/><circle cx="330" cy="200" r="4" fill="#ffc107"/>
    <circle cx="295" cy="285" r="4" fill="#ffc107"/><circle cx="90" cy="285" r="4" fill="#ffc107"/>
    <circle cx="90" cy="210" r="4" fill="#ffc107"/>

    <!-- Market-based (橙, 虚线, 2-4-3-4-2) -->
    <polygon points="190,230 355,185 290,285 90,285 90,215"
             fill="#fd7e14" opacity="0.1" stroke="#fd7e14" stroke-width="2" stroke-dasharray="6,3"/>
    <circle cx="190" cy="230" r="4" fill="#fd7e14"/><circle cx="355" cy="185" r="4" fill="#fd7e14"/>
    <circle cx="290" cy="285" r="4" fill="#fd7e14"/><circle cx="90" cy="285" r="4" fill="#fd7e14"/>
    <circle cx="90" cy="215" r="4" fill="#fd7e14"/>

    <g transform="translate(10, 315)">
      <line x1="0" y1="6" x2="16" y2="6" stroke="#ffc107" stroke-width="2" stroke-dasharray="4,2"/><text x="21" y="10" class="small">Blackboard</text>
      <line x1="115" y1="6" x2="131" y2="6" stroke="#fd7e14" stroke-width="2" stroke-dasharray="4,2"/><text x="136" y="10" class="small">Market-based</text>
    </g>
  </g>

  <!-- ===== 底部：评分详细对照表 ===== -->
  <g transform="translate(40, 430)">
    <text x="370" y="15" font-size="12" font-weight="bold" fill="#333" text-anchor="middle">各模式五维评分对照表（1-5分）</text>

    <!-- 表头 -->
    <rect x="0" y="25" width="90" height="20" fill="#16213e" rx="2"/>
    <text x="45" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">模式</text>
    <rect x="95" y="25" width="100" height="20" fill="#16213e" rx="2"/>
    <text x="145" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">延迟(低=好)</text>
    <rect x="200" y="25" width="100" height="20" fill="#16213e" rx="2"/>
    <text x="250" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">吞吐(高=好)</text>
    <rect x="305" y="25" width="100" height="20" fill="#16213e" rx="2"/>
    <text x="355" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">一致性(高=好)</text>
    <rect x="410" y="25" width="100" height="20" fill="#16213e" rx="2"/>
    <text x="460" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">容错(高=好)</text>
    <rect x="515" y="25" width="120" height="20" fill="#16213e" rx="2"/>
    <text x="575" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">成本(低=好)</text>
    <rect x="640" y="25" width="110" height="20" fill="#16213e" rx="2"/>
    <text x="695" y="39" text-anchor="middle" fill="#fff" font-size="9" font-weight="bold">平均分</text>

    <!-- Orch-Worker -->
    <rect x="0" y="48" width="90" height="18" fill="#fff5f5"/>
    <text x="45" y="60" text-anchor="middle" font-size="9" fill="#e94560" font-weight="bold">Orch-Worker</text>
    <rect x="95" y="48" width="100" height="18" fill="#fafafa"/><text x="145" y="60" text-anchor="middle" font-size="9">★★★★★ 5</text>
    <rect x="200" y="48" width="100" height="18" fill="#fafafa"/><text x="250" y="60" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="305" y="48" width="100" height="18" fill="#fafafa"/><text x="355" y="60" text-anchor="middle" font-size="9">★★★★★ 5</text>
    <rect x="410" y="48" width="100" height="18" fill="#fafafa"/><text x="460" y="60" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="515" y="48" width="120" height="18" fill="#fafafa"/><text x="575" y="60" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="640" y="48" width="110" height="18" fill="#fafafa"/><text x="695" y="60" text-anchor="middle" font-size="9" font-weight="bold">3.6</text>

    <!-- P2P -->
    <rect x="0" y="69" width="90" height="18" fill="#f0f5ff"/>
    <text x="45" y="81" text-anchor="middle" font-size="9" fill="#0f3460" font-weight="bold">P2P</text>
    <rect x="95" y="69" width="100" height="18" fill="#fafafa"/><text x="145" y="81" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="200" y="69" width="100" height="18" fill="#fafafa"/><text x="250" y="81" text-anchor="middle" font-size="9">★★★★★ 5</text>
    <rect x="305" y="69" width="100" height="18" fill="#fafafa"/><text x="355" y="81" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="410" y="69" width="100" height="18" fill="#fafafa"/><text x="460" y="81" text-anchor="middle" font-size="9">★★★★★ 5</text>
    <rect x="515" y="69" width="120" height="18" fill="#fafafa"/><text x="575" y="81" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="640" y="69" width="110" height="18" fill="#fafafa"/><text x="695" y="81" text-anchor="middle" font-size="9" font-weight="bold">3.4</text>

    <!-- Hierarchical -->
    <rect x="0" y="90" width="90" height="18" fill="#f8f0ff"/>
    <text x="45" y="102" text-anchor="middle" font-size="9" fill="#533483" font-weight="bold">Hierarchical</text>
    <rect x="95" y="90" width="100" height="18" fill="#fafafa"/><text x="145" y="102" text-anchor="middle" font-size="9">★★★★☆ 4</text>
    <rect x="200" y="90" width="100" height="18" fill="#fafafa"/><text x="250" y="102" text-anchor="middle" font-size="9">★★★★☆ 4</text>
    <rect x="305" y="90" width="100" height="18" fill="#fafafa"/><text x="355" y="102" text-anchor="middle" font-size="9">★★★★☆ 4</text>
    <rect x="410" y="90" width="100" height="18" fill="#fafafa"/><text x="460" y="102" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="515" y="90" width="120" height="18" fill="#fafafa"/><text x="575" y="102" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="640" y="90" width="110" height="18" fill="#fafafa"/><text x="695" y="102" text-anchor="middle" font-size="9" font-weight="bold">3.6</text>

    <!-- Federated -->
    <rect x="0" y="111" width="90" height="18" fill="#f0fff8"/>
    <text x="45" y="123" text-anchor="middle" font-size="9" fill="#00b894" font-weight="bold">Federated</text>
    <rect x="95" y="111" width="100" height="18" fill="#fafafa"/><text x="145" y="123" text-anchor="middle" font-size="9">★☆☆☆☆ 1</text>
    <rect x="200" y="111" width="100" height="18" fill="#fafafa"/><text x="250" y="123" text-anchor="middle" font-size="9">★★★★★ 5</text>
    <rect x="305" y="111" width="100" height="18" fill="#fafafa"/><text x="355" y="123" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="410" y="111" width="100" height="18" fill="#fafafa"/><text x="460" y="123" text-anchor="middle" font-size="9">★★★★★ 5</text>
    <rect x="515" y="111" width="120" height="18" fill="#fafafa"/><text x="575" y="123" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="640" y="111" width="110" height="18" fill="#fafafa"/><text x="695" y="123" text-anchor="middle" font-size="9" font-weight="bold">3.0</text>

    <!-- Blackboard (虚线分隔) -->
    <rect x="0" y="137" width="90" height="18" fill="#fff8e1"/>
    <text x="45" y="149" text-anchor="middle" font-size="9" fill="#e0a800" font-weight="bold">Blackboard</text>
    <rect x="95" y="137" width="100" height="18" fill="#fafafa"/><text x="145" y="149" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="200" y="137" width="100" height="18" fill="#fafafa"/><text x="250" y="149" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="305" y="137" width="100" height="18" fill="#fafafa"/><text x="355" y="149" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="410" y="137" width="100" height="18" fill="#fafafa"/><text x="460" y="149" text-anchor="middle" font-size="9">★★★★☆ 4</text>
    <rect x="515" y="137" width="120" height="18" fill="#fafafa"/><text x="575" y="149" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="640" y="137" width="110" height="18" fill="#fafafa"/><text x="695" y="149" text-anchor="middle" font-size="9" font-weight="bold">3.0</text>

    <!-- Market-based -->
    <rect x="0" y="158" width="90" height="18" fill="#fff3e0"/>
    <text x="45" y="170" text-anchor="middle" font-size="9" fill="#e06a00" font-weight="bold">Market-based</text>
    <rect x="95" y="158" width="100" height="18" fill="#fafafa"/><text x="145" y="170" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="200" y="158" width="100" height="18" fill="#fafafa"/><text x="250" y="170" text-anchor="middle" font-size="9">★★★★☆ 4</text>
    <rect x="305" y="158" width="100" height="18" fill="#fafafa"/><text x="355" y="170" text-anchor="middle" font-size="9">★★★☆☆ 3</text>
    <rect x="410" y="158" width="100" height="18" fill="#fafafa"/><text x="460" y="170" text-anchor="middle" font-size="9">★★★★☆ 4</text>
    <rect x="515" y="158" width="120" height="18" fill="#fafafa"/><text x="575" y="170" text-anchor="middle" font-size="9">★★☆☆☆ 2</text>
    <rect x="640" y="158" width="110" height="18" fill="#fafafa"/><text x="695" y="170" text-anchor="middle" font-size="9" font-weight="bold">3.0</text>
  </g>
</svg>
```

## 10.5 关于权衡维度的关键理解

1. **没有最佳架构，只有最佳权衡。** 每个维度的提升通常意味着其他维度的下降。例如Orch-Worker在延迟上最优，但在容错上最弱（Orchestrator单点故障）。
2. **成本维度在LLM Agent中不可忽视。** 一个4-Agent Peer-to-Peer系统的API调用量可能轻易超过单Agent系统10倍以上（因为每轮对话每个Agent都要调用LLM）。在产线场景中，成本往往是没有被认真考虑的隐性约束。
3. **容错维度在2025年变得更加关键。** 随着多Agent系统从实验走向产线，单点故障（Orchestrator崩溃、某个Agent的LLM API限流）的处理成为工程实践中无法回避的问题。后面的维度将专门讨论容错模式。

**来源标注：** Li et al., "A Survey on LLM-based Multi-Agent Systems" (2025), 第4-5节；Wang et al., "A Survey on Large Language Model based Autonomous Agents" (2024), 第5节"Evaluation"；Google, "A2A: Agent-to-Agent Protocol Specification", Section Trust & Security (2025)。

---

# 维度一总结

## 产出清单

| 条目 | 内容 | 类型 | 来源标注 |
|------|------|------|----------|
| 0 | 范围界定：LLM-native判断矩阵 | 前置声明+判断表 | 有 |
| 1 | 从Wooldridge到LLM Agent的特征映射 | 概念+对比表 | 有 |
| 2 | "编排"三层语境辨析+框架用词桥接 | 概念+金字塔图+帧桥接表 | 有 |
| 3 | "编排" vs "协作" 本质区别 | 概念+光谱图 | 有 |
| 4 | "联邦Agent"双重含义 + 2个实例 | 概念+案例 | 有 |
| 5 | 六大架构模式概览 | 概念+对比总表 | 有 |
| 6 (SVG-1) | 四种主流模式拓扑对比图 | SVG图 | - |
| 7 (SVG-2) | Blackboard + Market-based拓扑图 | SVG图 | - |
| 8 | 单Agent vs 多Agent vs Swarm + 边界案例 | 决策树+3个案例 | 有 |
| 9 | 三股支流历史溯源地图 | SVG时间轴图 | 有 |
| 10 | 五大权衡维度坐标系 + 雷达图 | 评分表+SVG雷达图 | 有 |

## 关键结论

1. "多Agent系统""Agent编排""联邦Agent"是三个不同层次但在实践中高度混淆的概念
2. "编排"在LLM Agent语境中不是天然中心化的——它是一种上位概念，包含中心化和去中心化两种模式
3. LLM Agent不是经典MAS Agent的简单延续——它继承了一部分概念（如自主性、社交性），但重新定义了一部分语义（如"主动性"从BDI意图规划变为LLM模式补全）
4. 六大架构模式中，四个（Orch-Worker / P2P / Hierarchical / Federated）是LLM Agent时代的主流，两个（Blackboard / Market-based）是经典MAS遗产但有新变体
5. 判定单Agent vs 多Agent的关键不在于工具调用数量，而在于"是否有第二个独立推理的LLM实例参与语义交互"
6. 所有架构选择都是在五大权衡维度上的取舍——没有银弹

---

*维度一完。等待杠精审查内容质量，通过后发给掌柜暂存。*
