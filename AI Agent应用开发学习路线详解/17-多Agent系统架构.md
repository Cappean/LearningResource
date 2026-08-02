
# 多Agent系统架构（Multi-Agent System Architecture）

> 📌 **适用版本**：概念通用，涉及框架示例使用 LangGraph 0.3+ / CrewAI 0.80+ / AutoGen 0.4+ / Python 3.10+
> 📖 **前置要求**：建议先阅读「Agent核心概念」、「LangChain/LangGraph 基础」、「MetaGPT框架详解」，了解单 Agent 的基本工作原理和工具调用机制

---

## 一、多Agent协作模式（Multi-Agent Collaboration Patterns）

> 💡 **为什么需要多Agent协作模式？**

单 Agent 面临三大天花板：一是上下文窗口有限，一个复杂任务（如"分析竞争对手产品策略并生成市场报告"）需要大量背景信息，单个 Agent 的 Token 窗口装不下所有资料；二是能力分歧，一个既要写代码又要写文案还查数据库的 Agent，LLM 在多个任务间切换会"精神分裂"——代码质量下降、文案风格不统一；三是容错性差，单点故障意味着整个任务失败。多 Agent 协作模式的本质是用"专业化分工 + 结构化通信"来解决这三个问题。在设计一个多 Agent 系统之前，必须想清楚"哪种协作模式最适合当前任务的天然结构"——选错模式会让系统比单 Agent 还糟糕。

> 💡 **怎么用**

业界经过两年实践，提炼出五种主流协作模式。从简单到复杂逐一展开：

**1. 顺序管道模式（Sequential Pipeline）**

最简单的多 Agent 模式：A → B → C，每个 Agent 完成自己的工作后把结果传给下一个。没有循环，没有分支，没有并行——就像工厂流水线。

适用场景：任务天然是分阶段串行的，每个阶段的输出是下一个阶段的输入。例如：用户问题 → 分类 Agent（判断意图）→ 路由 Agent（分配到对应部门）→ 回复 Agent（生成回答）。

**2. 编排者-执行者模式（Orchestrator-Worker）**

由一个中心化的 Orchestrator（编排者/调度者）接收总任务，然后拆解、分配、追踪、汇总。每个 Worker（执行者）是某个领域的专业 Agent，只负责完成被分配的子任务。

这是目前生产环境中最常用的模式。以"生成产品分析报告"为例：
- Orchestrator 接收到"分析竞争对手 A 的最新策略"指令
- 拆解并分配给：Search Agent（搜集资料）→ Data Agent（查询历史数据）→ Analysis Agent（深度分析）→ Writer Agent（撰写报告）→ Reviewer Agent（审核）
- Orchestrator 追踪进度、处理异常（如某 Agent 超时）、最终汇总

**3. 对等协作 / 辩论模式（Peer-to-Peer / Debate）**

多个平等 Agent 从不同角度审视同一个问题，来回讨论甚至争论，最终由一个仲裁 Agent 或投票机制得出结论。

适用场景：需要多视角核验的任务。例如法律文件审查——辩方 Agent（找有利条款）和审方 Agent（找风险条款）各自分析，最后由仲裁 Agent 综合判断。又如代码审查——多个 Review Agent 用不同标准（安全性、性能、可读性）同时审查。

**4. 层次模式（Hierarchical）**

Orchestrator-Worker 的升级版——中层也可以有次级 Orchestrator，形成树状结构。顶层 Orchestrator 管理几个部门级 Orchestrator，每个部门下面又有若干 Worker。

适用场景：大型复杂项目。例如多模块软件系统开发——顶层 Orchestrator（项目总监）→ 前端 Team Lead / 后端 Team Lead / 测试 Team Lead → 各 Team 内部的 Worker Agent。

**5. 群体 / 涌现模式（Swarm / Emergent）**

多个简单 Agent 根据局部规则自主交互，没有中心调度者，全局秩序从局部交互中"涌现"出来。类似蚁群——每只蚂蚁行为简单，但整个蚁群能完成复杂的觅食和筑巢任务。

这是最前沿也最不成熟的模式，在 AI Agent 领域仍处于研究阶段（如 Swarm Intelligence），生产环境极少使用。目前仅在极少数实验性场景中尝试——如多 Agent 模拟股市交易、生态系统中种群行为模拟。

📖 **知识扩展：五种协作模式的横向对比**

| 维度 | 顺序管道 | 编排者-执行者 | 对等/辩论 | 层次 | 群体/涌现 |
|------|---------|-------------|---------|------|---------|
| **中心化程度** | 无中心（纯链式） | 中心化（一个 Orchestrator） | 去中心化 | 分层中心化 | 完全去中心化 |
| **复杂度** | ★☆☆☆☆ | ★★★☆☆ | ★★★★☆ | ★★★★★ | ★★★★★ |
| **容错性** | 低（一个环节断，全链断） | 中（Orchestrator 可重试） | 高（多个视角互补） | 高（各层可降级） | 最高（自愈） |
| **Token 成本** | 低 | 中 | 高（多轮辩论） | 高 | 不确定 |
| **适合任务** | 串行流水线 | 可拆解的复杂任务 | 需要多视角核验 | 大型多层项目 | 实验/研究 |
| **代表框架** | LangChain Chain | CrewAI, MetaGPT | AutoGen | LangGraph + Hierarchical State | 学术研究 |

**选型原则**：从最简模式开始——如果能用顺序管道解决就不要上编排者模式；8 个以内 Agent 不要用层次模式；生产环境优先用编排者模式或顺序管道。

> 💡 **试一试**

下面用代码对比演示五种协作模式的运行机制：

```python
# 示例：五种多Agent协作模式的对比演示
# 每种模式用独立的函数/类实现，便于理解各自的执行流程

import asyncio
from typing import List, Dict
from dataclasses import dataclass

@dataclass
class Task:
    """任务数据结构"""
    content: str      # 任务内容
    metadata: dict = None  # 附加元数据（优先级、截止时间等）

# ======== 模式1：顺序管道（Sequential Pipeline） ========
print("=" * 60)
print("  模式1：顺序管道 — A → B → C")
print("=" * 60)

def classify_agent(task: Task) -> str:
    """分类Agent：判断用户意图"""
    return f"[分类结果] {task.content} → 意图：技术咨询"

def route_agent(classified: str) -> str:
    """路由Agent：根据分类分配到对应部门"""
    if "技术咨询" in classified:
        return f"[路由结果] 分配到技术支持组"
    return f"[路由结果] 分配到普通客服组"

def reply_agent(routed: str) -> str:
    """回复Agent：生成最终回答"""
    return f"[最终回复] 已转接至{routed.split('分配到')[-1]}，请稍候"

# 按顺序执行
t = Task("我的 API Key 无法使用")
c = classify_agent(t)
r = route_agent(c)
reply = reply_agent(r)
print(f"输入：{t.content}")
print(f"步骤1：{c}")
print(f"步骤2：{r}")
print(f"步骤3：{reply}")
# 预期输出：
# 输入：我的 API Key 无法使用
# 步骤1：[分类结果] 我的 API Key 无法使用 → 意图：技术咨询
# 步骤2：[路由结果] 分配到技术支持组
# 步骤3：[最终回复] 已转接至技术支持组，请稍候


# ======== 模式2：编排者-执行者（Orchestrator-Worker） ========
print("\n" + "=" * 60)
print("  模式2：编排者-执行者 — Orchestrator 调度 Worker")
print("=" * 60)

class Orchestrator:
    """编排者：拆解任务、分配、汇总"""
    def __init__(self):
        self.workers = {}     # 注册的 Worker {名称: 能力描述}
        self.results = {}     # 收集的执行结果

    def register_worker(self, name: str, ability: str):
        """注册一个 Worker 及其专长"""
        self.workers[name] = ability

    def decompose(self, task: Task) -> List[Dict]:
        """拆解任务：将总任务拆为子任务列表"""
        subtasks = []
        if "分析报告" in task.content:
            subtasks = [
                {"assignee": "SearchAgent",  "task": "搜集相关市场资料"},
                {"assignee": "DataAgent",    "task": "提取历史数据对比"},
                {"assignee": "AnalysisAgent","task": "深度分析并提取洞察", "depends": ["SearchAgent", "DataAgent"]},
                {"assignee": "WriterAgent",  "task": "撰写结构化报告",    "depends": ["AnalysisAgent"]},
            ]
        print(f"  📋 Orchestrator 拆解了 {len(subtasks)} 个子任务")
        return subtasks

    def assign(self, subtask: Dict) -> str:
        """分配子任务并模拟 Worker 执行"""
        worker_name = subtask["assignee"]
        task_desc = subtask["task"]
        # 模拟 Worker 执行
        result = f"  ✅ [{worker_name}] 完成：{task_desc}"
        self.results[worker_name] = result
        return result

    def run(self, task: Task):
        """编排者主流程"""
        print(f"  🎯 Orchestrator 接收总任务：{task.content}")
        subtasks = self.decompose(task)
        for st in subtasks:
            print(self.assign(st))
        print(f"  📊 汇总完成，共执行 {len(subtasks)} 个子任务")

orch = Orchestrator()
orch.run(Task("生成 Q2 市场分析报告"))

# 预期输出：
#   模式2：编排者-执行者 — Orchestrator 调度 Worker
#   🎯 Orchestrator 接收总任务：生成 Q2 市场分析报告
#   📋 Orchestrator 拆解了 4 个子任务
#   ✅ [SearchAgent] 完成：搜集相关市场资料
#   ✅ [DataAgent] 完成：提取历史数据对比
#   ✅ [AnalysisAgent] 完成：深度分析并提取洞察
#   ✅ [WriterAgent] 完成：撰写结构化报告
#   📊 汇总完成，共执行 4 个子任务


# ======== 模式3：对等协作/辩论模式 ========
print("\n" + "=" * 60)
print("  模式3：对等协作 — 两个 Agent 辩论，仲裁 Agent 判定")
print("=" * 60)

def debate_agent(name: str, angle: str, topic: str) -> str:
    """辩论Agent：从特定角度分析问题"""
    if "辩方" in angle:
        return f"  🟢 [{name}]（{angle}）：认为该方案可行，理由是成本低、时间短"
    else:
        return f"  🔴 [{name}]（{angle}）：认为该方案有风险，理由是扩展性不足、依赖单一厂商"

def arbitrator(pro: str, con: str) -> str:
    """仲裁Agent：综合正反方观点做出判定"""
    decision = (
        f"  ⚖️  [Arbitrator] 综合判定：方案基本可行，但需补充扩展性预留设计和多厂商备用方案。"
        f"\n  ⚖️  正反方权重：PRO 45% / CON 55%（风险防控为优先考量）"
    )
    return decision

topic = "是否采用全托管云服务架构"
pro_opinion = debate_agent("Agent_A", "辩方-支持", topic)
con_opinion = debate_agent("Agent_B", "审方-反对", topic)
print(f"辩论主题：{topic}")
print(pro_opinion)
print(con_opinion)
print(arbitrator(pro_opinion, con_opinion))

# 预期输出：
# 辩论主题：是否采用全托管云服务架构
#   🟢 [Agent_A]（辩方-支持）：认为该方案可行，理由是成本低、时间短
#   🔴 [Agent_B]（审方-反对）：认为该方案有风险，理由是扩展性不足、依赖单一厂商
#   ⚖️  [Arbitrator] 综合判定：方案基本可行，但需补充扩展性预留设计和多厂商备用方案。
#   ⚖️  正反方权重：PRO 45% / CON 55%（风险防控为优先考量）


# ======== 模式4：层次模式 ========
print("\n" + "=" * 60)
print("  模式4：层次模式 — 顶层 → 中层 Lead → Worker")
print("=" * 60)

class TeamLead:
    """中层编排者：管理一个领域的子团队"""
    def __init__(self, name: str, domain: str):
        self.name = name
        self.domain = domain
        self.workers = []

    def add_worker(self, worker_name: str):
        self.workers.append(worker_name)

    def execute(self, task: str) -> str:
        """分配任务给组内成员"""
        results = []
        for w in self.workers:
            results.append(f"    [{self.name}/{w}] 完成：{task}（{self.domain}部分）")
        return "\n".join(results)

# 构建层次结构
top_orch = "Director（项目总监）"

frontend_lead = TeamLead("前端Lead", "Vue3前端")
frontend_lead.add_worker("FE-1")
frontend_lead.add_worker("FE-2")

backend_lead = TeamLead("后端Lead", "FastAPI后端")
backend_lead.add_worker("BE-1")
backend_lead.add_worker("BE-2")

print(f"  🏢 {top_orch}")
print(f"    ├── {frontend_lead.name} → {frontend_lead.workers}")
print(f"    └── {backend_lead.name} → {backend_lead.workers}")
print(f"\n  执行结果：")
print(frontend_lead.execute("实现用户管理模块"))
print(backend_lead.execute("实现用户管理模块"))

# 预期输出：
#   模式4：层次模式 — 顶层 → 中层 Lead → Worker
#   🏢 Director（项目总监）
#     ├── 前端Lead → ['FE-1', 'FE-2']
#     └── 后端Lead → ['BE-1', 'BE-2']
#   执行结果：
#     [前端Lead/FE-1] 完成：实现用户管理模块（Vue3前端部分）
#     [前端Lead/FE-2] 完成：实现用户管理模块（Vue3前端部分）
#     [后端Lead/BE-1] 完成：实现用户管理模块（FastAPI后端部分）
#     [后端Lead/BE-2] 完成：实现用户管理模块（FastAPI后端部分）
```

> ⚠️ **常见坑**

- **坑 1：用小任务套大模式** — 一个"判断用户情绪然后回复"的三步流程用编排者-执行者模式，Orchestrator 的调度成本（Token 消耗 + 通信延迟）比实际工作任务还大。正确做法是：Agent 数量 ≤ 3 且子任务极其简单时，用顺序管道；Agent 数量 3-10 且需要动态调度时，用编排者模式；10+ Agent 才考虑层次模式。

- **坑 2：对等辩论模式中缺少终止条件** — 两个 Agent 展开无休止的辩论，每轮消耗 Token 却没有实质进展。正确做法是：为辩论设置明确的"最大轮次"（通常 3-5 轮）或"共识阈值"（如双方观点差异 < 特定分数即终止），并在 Prompt 中写明"如果经过 X 轮仍无法达成一致，请汇总分歧点而非继续争论"。

- **坑 3：层次模式中上级 Orchestrator 成了瓶颈** — 如果 Director 需要等待所有 Team Lead 返回后逐个审查再分配下一批任务，整体吞吐量取决于 Director 的处理速度。正确做法是：尽量让中层 Lead 有自主决策权，Director 只做"例外管理"（异常场景干预），常规流程由中层自治。

> 💡 **进阶说明：什么时候用单 Agent，什么时候用多 Agent**

判断决策树（由简到繁）：

1. 任务能否由一个 Agent 在单次上下文窗口内完成？→ 能 → 用单 Agent
2. 是否有天然的角色分工边界（如研究 vs 写作 vs 审查）？→ 没有 → 考虑单 Agent + 工具调用
3. 任务是否需要在并行执行中提速？→ 不需要 → 顺序管道（最简单）
4. 是否需要动态调度和异常处理？→ 需要 → 编排者模式
5. Agent 数量是否超过 10 个？→ 超过 → 考虑层次模式

记住一个铁律：**每次增加一个 Agent，系统复杂度不是线性增长而是指数增长**。能用 3 个 Agent 搞定的场景绝不引入第 4 个。

---

## 二、Agent通信机制（Agent Communication Mechanisms）

> 💡 **为什么需要专门的通信机制？**

三个 Agent 如果都用纯自然语言随意聊天，会出现以下问题：Agent A 说"数据查完了"但没说数据在哪、Agent B 重复处理了 Agent C 的工作还浑然不知、一条错误消息经过三人转发后含义彻底扭曲。多 Agent 系统的通信不是简单的"聊天"，而是需要格式约束、路由规则和可靠性保障的结构化信息交换——这和一栋大楼里电话线乱接 vs 交换机 + 统一通信协议的区别是一样的。

> 💡 **怎么用**

从三个层次理解 Agent 通信机制：

**层次一：通信模式（Communication Mode）**

- **同步通信（Synchronous）**：发送方发出请求后阻塞等待，直到收到回复才继续。适合强依赖场景——如 Engineer Agent 必须等 Architect Agent 的架构设计完成后才能开始编码。缺点明显：如果接收方卡住，发送方会永久等待。

- **异步通信（Asynchronous / Event-driven）**：发送方发出请求后立即继续执行其他工作，回复到达时通过回调或轮询处理。适合并行场景——如 Orchestrator 同时向 3 个 Worker 下发任务，谁先完成谁先上报。实际开发中异步通信是主流选择，MetaGPT 和 LangGraph 都默认使用异步模型。

- **广播通信（Broadcast）**：一条消息发给所有 Agent，每个 Agent 自行判断是否响应。适合全局通知——如"任务取消"或"数据库已迁移，所有 Agent 请更新连接配置"。但广播必须慎用——过多的广播会让所有 Agent 频繁"抬眼看一眼"，浪费 Token。

**层次二：通信载体（Communication Medium）**

- **消息总线（Message Bus）**：所有消息发布到统一总线，Agent 通过订阅规则接收。这是 MetaGPT 的核心设计——Environment 里的消息历史就是 Message Bus。
- **共享状态（Shared State）**：多个 Agent 读写同一个状态对象，无需显式发送消息。LangGraph 的 StateGraph 是典型实现——所有节点写入同一个 State 字典，下游节点自动读取。
- **直接点对点（Direct Peer-to-Peer）**：Agent A 直接调用 Agent B 的接口。耦合度最高，但延迟最低，适合简单的双 Agent 协作。

**层次三：消息格式（Message Format）**

- **结构化消息（Structured Message）**：定义固定的 JSON Schema，每个 Agent 严格按格式发送和解析。例如：`{"sender": "SearchAgent", "type": "search_result", "data": {...}, "status": "success"}`。
- **自然语言消息（Natural Language）**：直接用自然语言传递，由 LLM 自行理解。灵活性高但可靠性低，只在非关键环节使用。
- **混合模式**：关键字段结构化（sender、type、status），内容字段自然语言（summary、detail）。这是业界推荐的最佳实践。

📖 **知识扩展：通信机制选型指南**

| 场景 | 推荐通信模式 | 推荐载体 | 推荐消息格式 |
|------|------------|---------|------------|
| 简单串行流水线（3 个 Agent） | 同步 | 直接调用 | 自然语言 |
| 编排者-执行者（5-8 个 Agent） | 异步 | 消息总线 | 混合模式 |
| LangGraph 状态机 | 异步（框架内置） | 共享 State | 结构化 |
| 对等辩论 | 同步（轮次制） | 直接调用 | 自然语言 |
| 大型层次系统（10+ Agent） | 异步 + 事件驱动 | 消息总线 + 共享状态 | 结构化 |

> 💡 **试一试**

下面实现三种通信机制的完整代码对比：

```python
# 示例：多Agent通信机制的三种实现方式对比
# 同步通信 vs 异步通信 vs 广播通信 vs 共享状态

import asyncio
import time
from typing import Dict

# ======== 通信机制1：同步通信 ========
print("=" * 60)
print("  通信机制1：同步（Synchronous）—— 阻塞等待")
print("=" * 60)

def sync_worker(name: str, work_time: float) -> str:
    """同步 Worker：执行耗时操作，调用方需要等待"""
    time.sleep(work_time / 5)  # 模拟实际工作中调用 API 的等待
    return f"[{name}] 工作完成（耗时 {work_time} 模拟单位）"

# 同步执行：A 执行完 B 才能开始，B 执行完 C 才能开始
sync_start = time.time()
result_a = sync_worker("Agent_A", 2.0)
print(f"  {result_a}")                        # Agent_A 先完成
result_b = sync_worker("Agent_B", 1.0)
print(f"  {result_b}")                        # Agent_B 等 A 完成后才执行
result_c = sync_worker("Agent_C", 3.0)
print(f"  {result_c}")                        # Agent_C 等 B 完成后才执行
print(f"  总耗时：{time.time() - sync_start:.1f}s（A+B+C 串行）")
# 预期输出：总耗时约 1.2s（6.0 / 5）


# ======== 通信机制2：异步通信 ========
print("\n" + "=" * 60)
print("  通信机制2：异步（Asynchronous）—— 并行执行")
print("=" * 60)

async def async_worker(name: str, work_time: float) -> str:
    """异步 Worker：执行时释放控制权给其他协程"""
    await asyncio.sleep(work_time / 5)  # 不阻塞，让出 CPU
    return f"[{name}] 工作完成（耗时 {work_time} 模拟单位）"

async def async_demo():
    """异步演示：三个 Agent 并行工作"""
    tasks = [
        async_worker("Agent_A", 2.0),  # 三个任务同时启动
        async_worker("Agent_B", 1.0),
        async_worker("Agent_C", 3.0),
    ]
    async_start = time.time()
    # gather 并发执行三个协程
    results = await asyncio.gather(*tasks)
    for r in results:
        print(f"  {r}")
    print(f"  总耗时：{time.time() - async_start:.1f}s（A/B/C 并行）")
    return results

# asyncio.run(async_demo())
# 预期输出：总耗时约 0.6s（3.0 / 5），而同步需要 1.2s
print("  (取消注释 asyncio.run(async_demo()) 来运行)")


# ======== 通信机制3：广播通信 ========
print("\n" + "=" * 60)
print("  通信机制3：广播（Broadcast）—— 一对多通知")
print("=" * 60)

class BroadcastBus:
    """广播总线：所有 Agent 监听，发布者不关心谁收到"""
    def __init__(self):
        self.listeners = []  # 所有注册的监听者

    def register(self, agent_name: str):
        """Agent 注册到广播总线"""
        self.listeners.append(agent_name)

    def broadcast(self, sender: str, message: str):
        """广播消息给所有监听者（除了发送者自己）"""
        print(f"  📢 [{sender}] 广播：{message}")
        for listener in self.listeners:
            if listener != sender:
                print(f"    ↪ [{listener}] 收到广播")

bus = BroadcastBus()
bus.register("Agent_A")
bus.register("Agent_B")
bus.register("Agent_C")

bus.broadcast("Agent_A", "数据库连接配置已更新")
bus.broadcast("Agent_B", "紧急通知：上游 API 限流，请降低调用频率")

# 预期输出：
#   📢 [Agent_A] 广播：数据库连接配置已更新
#     ↪ [Agent_B] 收到广播
#     ↪ [Agent_C] 收到广播
#   📢 [Agent_B] 广播：紧急通知：上游 API 限流，请降低调用频率
#     ↪ [Agent_A] 收到广播
#     ↪ [Agent_C] 收到广播


# ======== 通信机制4：共享状态 ========
print("\n" + "=" * 60)
print("  通信机制4：共享状态（Shared State）—— 读写同一对象")
print("=" * 60)

class SharedState:
    """共享状态：多个 Agent 通过读写同一个对象通信"""
    def __init__(self):
        self.data: Dict = {}  # 全局共享数据字典

    def write(self, agent_name: str, key: str, value):
        """Agent 写入数据（标注写入者便于追溯）"""
        self.data[key] = {"value": value, "written_by": agent_name}
        print(f"  ✏️  [{agent_name}] 写入 {key}={value}")

    def read(self, agent_name: str, key: str):
        """Agent 读取数据"""
        if key in self.data:
            entry = self.data[key]
            print(f"  👁️  [{agent_name}] 读取 {key}={entry['value']} (来自 {entry['written_by']})")
            return entry
        print(f"  ❓ [{agent_name}] 读取 {key}：不存在")
        return None

state = SharedState()
state.write("SearchAgent", "search_results", "3条相关资料")
state.write("DataAgent",   "historical_data", "去年增长率 15%")
state.read("AnalysisAgent", "search_results")   # 可以读到 SearchAgent 写入的数据
state.read("AnalysisAgent", "historical_data")  # 可以读到 DataAgent 写入的数据
state.read("WriterAgent",   "analysis_done")    # 还没人写，读不到

# 预期输出：
#   ✏️  [SearchAgent] 写入 search_results=3条相关资料
#   ✏️  [DataAgent] 写入 historical_data=去年增长率 15%
#   👁️  [AnalysisAgent] 读取 search_results=3条相关资料 (来自 SearchAgent)
#   👁️  [AnalysisAgent] 读取 historical_data=去年增长率 15% (来自 DataAgent)
#   ❓ [WriterAgent] 读取 analysis_done：不存在
```

> ⚠️ **常见坑**

- **坑 1：同步通信导致死锁** — Agent A 等待 Agent B 的消息，Agent B 又在等待 Agent A 的消息（循环依赖）。正确做法是：在系统设计阶段就画出"谁等谁"的依赖图，确保图中无环（使用 `networkx.is_directed_acyclic_graph()` 验证）。如果确实需要双向通信，改用异步 + 超时机制。

- **坑 2：共享状态中 key 命名冲突** — 两个 Agent 都用 `result` 作为 key 写入状态，后写入的会覆盖先写入的，导致数据丢失且难以排查。正确做法是：约定命名规范，如 `{agent_name}_{step}_{field}` 格式（例如 `search_step1_sources`），确保全局唯一。

- **坑 3：消息格式不一致导致解析失败** — Agent A 发 `{"status": True}`（布尔值），Agent B 期望 `{"status": "ok"}`（字符串），导致 B 的解析逻辑崩溃。正确做法是：用 JSON Schema 严格定义每条消息的字段类型和可选值，所有 Agent 必须遵守同一份 Schema 文档。

---

## 三、任务分配和协调（Task Distribution & Coordination）

> 💡 **为什么需要专门的分配和协调机制？**

"5 个 Agent 在等一个任务"和"一个复杂任务不知道该给谁"是多 Agent 系统中两个最常见的协调灾难。没有分配机制时，要么大家都抢着做同一件事（重复劳动），要么大家都在等别人做（任务落空）。协调机制的本质是回答三个问题：这个任务该拆分吗？拆分后给谁？给了之后怎么跟进？一套好的分配协调机制应该像餐厅的后厨——主厨接单、拆菜、分给切菜和掌勺、催进度、整合上菜，而不是一堆厨师挤在一个灶台前。

> 💡 **怎么用**

**一、任务分配（Task Distribution）的核心策略**

任务分配有三种策略，从简单到复杂：

**1. 静态分配（Static Assignment）**：预先定义好"什么类型的任务由哪个 Agent 处理"。例如"所有搜索任务 → SearchAgent，所有数据库任务 → DataAgent"。规则写死在代码里，行为可预测，适合流程固定的场景（如固定的报表生成流水线）。

**2. 动态分配 / 能力路由（Dynamic / Capability-based Routing）**：Orchestrator 根据任务描述 + 各 Agent 的能力声明，用 LLM 实时判断"这个任务最适合给谁"。灵活但 LLM 可能在边界情况"选错人"。典型实现：注册每个 Agent 时附带能力描述字符串（如"擅长网络搜索和数据抓取"），Orchestrator 将任务描述和所有能力描述一起发给 LLM 做匹配。

**3. 竞标分配（Auction-based / Bidding）**：Orchestrator 发布子任务，各 Agent 自行评估"我能做吗？我做多少时间？"，然后"竞标"。Orchestrator 选择最优投标。适合 Agent 能力动态变化（如有些 Agent 当前正在忙）的场景。复杂度高，生产环境较少使用。

**二、任务拆分（Task Decomposition）**

不是所有任务都适合拆成子任务——拆得过细，通信成本超过任务本身价值；不拆，单 Agent 处理不了复杂任务。拆分的黄金法则是：每个子任务应该能被一个 Agent 在单次 LLM 调用中独立完成。

拆分策略：
- **按步骤拆**：先查数据 → 再分析 → 最后写报告（串行拆分）
- **按维度拆**：同时查市场数据 + 竞品数据 + 内部数据（并行拆分）
- **按模块拆**：用户模块 + 订单模块 + 支付模块（模块拆分）

**三、协调追踪（Coordination & Tracking）**

任务分配后，Orchestrator 需要三种协调能力：
- **进度追踪**（Progress Tracking）：每个子任务的当前状态（pending / running / done / failed）
- **超时处理**（Timeout Handling）：子任务太久没响应 → 重试 or 降级 or 跳过
- **结果汇总**（Result Aggregation）：多个子任务的结果如何整合为最终输出

📖 **知识扩展：负载均衡策略**

在多 Worker 多并发场景下，同一类型可能有多个 Worker（如 3 个 Engineer Agent）。负载均衡策略有：
- **轮询（Round Robin）**：依次分配，最简单的公平策略
- **最少任务（Least Tasks）**：分配给当前任务最少的 Agent
- **智能匹配（Smart Match）**：根据任务的具体技术栈要求匹配"最对口"的 Agent（如"Python 后端"指派给擅长 FastAPI 的 Engineer）

> 💡 **试一试**

下面实现一个完整的任务分配协调系统——从任务拆分到动态分配再到进度追踪：

```python
# 示例：多Agent任务分配和协调的完整演示
# 包含：静态分配 + 动态路由 + 进度追踪 + 超时处理

import time
from enum import Enum
from typing import List, Dict, Optional

class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "⏳等待"
    RUNNING = "🔄执行中"
    DONE = "✅已完成"
    FAILED = "❌失败"
    TIMEOUT = "⏰超时"

class SubTask:
    """子任务：分配后跟踪的数据结构"""
    def __init__(self, task_id: int, description: str, assignee: str):
        self.task_id = task_id
        self.description = description
        self.assignee = assignee  # 分配的 Agent 名称
        self.status = TaskStatus.PENDING
        self.result = None
        self.started_at = None
        self.timeout = 10  # 秒

class Coordinator:
    """协调器：负责拆分、分配、追踪、汇总"""

    def __init__(self):
        self.subtasks: List[SubTask] = []        # 所有子任务
        self.task_counter = 0                     # 任务计数器
        self.agent_tasks: Dict[str, int] = {}     # 每个 Agent 当前任务数

    def register_agent(self, name: str, capability: str):
        """注册 Agent 及其能力声明"""
        self.agent_tasks[name] = 0
        print(f"  📌 注册 Agent：{name}（能力：{capability})")

    def decompose(self, main_task: str) -> List[str]:
        """将总任务拆分为子任务描述列表（模拟 LLM 拆分）"""
        print(f"\n🪓 拆分任务：{main_task}")

        # 模拟拆分逻辑（实际用 LLM 拆分）
        if "市场分析报告" in main_task:
            subtask_descs = [
                "搜集最近3个月的市场新闻",
                "提取历史销售数据对比",
                "分析竞品动态并洞察趋势",
                "撰写报告草稿",
                "审核报告准确性和格式",
            ]
        elif "代码审查" in main_task:
            subtask_descs = [
                "安全性审查（SQL注入、XSS等）",
                "性能分析（时间复杂度、资源泄露）",
                "代码规范检查（PEP8、类型标注）",
            ]
        else:
            subtask_descs = [f"处理：{main_task}"]

        for desc in subtask_descs:
            self.task_counter += 1
            st = SubTask(self.task_counter, desc, "")  # 暂不分配
            self.subtasks.append(st)

        print(f"  → 拆分出 {len(subtask_descs)} 个子任务")
        return subtask_descs

    def static_assign(self, rules: Dict[str, str]):
        """静态分配：根据预定义规则分配任务"""
        print("\n📋 静态分配（按规则匹配）：")
        for st in self.subtasks:
            if st.assignee != "":
                continue  # 已分配则跳过
            for keyword, agent in rules.items():
                if keyword in st.description:
                    st.assignee = agent
                    self.agent_tasks[agent] += 1
                    print(f"  [{st.task_id}] {st.description[:30]}... → {agent}")
                    break

    def dynamic_assign(self, agents_capability: Dict[str, str]):
        """动态分配：根据能力声明用匹配逻辑分配（实际生产用 LLM 匹配）"""
        print("\n🎯 动态分配（能力路由）：")
        for st in self.subtasks:
            if st.assignee != "":
                continue
            # 简单匹配：描述中如果包含能力关键词就分配
            best_agent = None
            best_score = 0
            for agent, cap_desc in agents_capability.items():
                score = sum(1 for word in cap_desc if word in st.description)
                if score > best_score:
                    best_score = score
                    best_agent = agent
            if best_agent:
                st.assignee = best_agent
                self.agent_tasks[best_agent] += 1
                print(f"  [{st.task_id}] {st.description[:30]}... → {best_agent} (匹配度:{best_score})")

    def track_progress(self):
        """追踪所有子任务的状态"""
        print("\n📊 进度追踪：")
        status_counts = {s: 0 for s in TaskStatus}
        for st in self.subtasks:
            status_counts[st.status] += 1
        for status, count in status_counts.items():
            if count > 0:
                bar = "█" * count  # 进度条
                print(f"  {status.value}：{bar} ({count}个)")
        done_count = status_counts[TaskStatus.DONE] + status_counts[TaskStatus.FAILED] + status_counts[TaskStatus.TIMEOUT]
        total = len(self.subtasks)
        print(f"  总进度：{done_count}/{total} 完成（{done_count*100//total if total else 0}%）")

    def execute_and_track(self):
        """模拟执行所有子任务并跟踪进度"""
        print("\n▶️  开始执行：")
        for st in self.subtasks:
            st.status = TaskStatus.RUNNING
            st.started_at = time.time()
            print(f"  [{st.task_id}] {st.status.value} {st.description[:40]}（负责人：{st.assignee}）")

            # 模拟执行（随机成功/失败）
            import random
            if random.random() > 0.15:  # 85% 成功率
                time.sleep(0.1)  # 模拟工作耗时
                st.result = f"结果：{st.description} — 完成"
                st.status = TaskStatus.DONE
            else:
                st.status = TaskStatus.FAILED
                st.result = "执行失败"

        self.track_progress()

    def handle_failures(self):
        """处理失败和超时：重试或降级"""
        print("\n🔧 异常处理：")
        for st in self.subtasks:
            if st.status == TaskStatus.FAILED:
                print(f"  [{st.task_id}] {st.description[:30]}... 失败 → 重新分配给备用 Agent")
                # 示例：降级策略——分配给通用 Agent
                st.assignee = "GeneralAgent"
                st.status = TaskStatus.DONE  # 假设重试成功

    def aggregate_results(self) -> str:
        """汇总所有子任务的结果"""
        print("\n📦 结果汇总：")
        summary_parts = []
        for st in self.subtasks:
            icon = "✅" if st.status == TaskStatus.DONE else "❌"
            summary_parts.append(f"  {icon} [{st.assignee}] {st.description} → {st.result}")
        print("\n".join(summary_parts))
        return f"任务完成：{len([s for s in self.subtasks if s.status == TaskStatus.DONE])}/{len(self.subtasks)} 个子任务成功"


# === 完整演示 ===
print("=" * 60)
print("  多Agent任务分配与协调演示")
print("=" * 60)

coord = Coordinator()

# 注册 Agent
coord.register_agent("SearchAgent",   "搜索 新闻 资料 网络")
coord.register_agent("DataAgent",     "数据 数据库 销售 历史")
coord.register_agent("AnalysisAgent", "分析 竞品 趋势 洞察")
coord.register_agent("WriterAgent",   "撰写 报告 文档 草稿")
coord.register_agent("ReviewerAgent", "审核 检查 准确性 格式")

# 拆分任务
coord.decompose("生成 Q2 市场分析报告")

# 先用静态规则分配（能匹配多少匹配多少）
coord.static_assign({
    "搜索": "SearchAgent",
    "搜集": "SearchAgent",
    "数据": "DataAgent",
    "销售": "DataAgent",
    "竞品": "AnalysisAgent",
    "分析": "AnalysisAgent",
    "撰写": "WriterAgent",
    "报告": "ReviewerAgent",
    "审核": "ReviewerAgent",
})

# 剩余未分配的任务用动态路由补充
coord.dynamic_assign({
    "SearchAgent":   ["搜索", "新闻", "资料"],
    "DataAgent":     ["数据", "数据库", "销售"],
    "AnalysisAgent": ["分析", "竞品", "趋势"],
    "WriterAgent":   ["撰写", "报告", "文档"],
    "ReviewerAgent": ["审核", "检查", "准确性"],
})

# 执行并追踪
coord.execute_and_track()

# 失败重试
coord.handle_failures()

# 汇总结果
coord.aggregate_results()

# 预期输出：
# ============================================================
#   多Agent任务分配与协调演示
# ============================================================
#   📌 注册 Agent：SearchAgent（能力：搜索 新闻 资料 网络)
#   📌 注册 Agent：DataAgent（能力：数据 数据库 销售 历史)
#   📌 注册 Agent：AnalysisAgent（能力：分析 竞品 趋势 洞察)
#   📌 注册 Agent：WriterAgent（能力：撰写 报告 文档 草稿)
#   📌 注册 Agent：ReviewerAgent（能力：审核 检查 准确性 格式)
#
# 🪓 拆分任务：生成 Q2 市场分析报告
#   → 拆分出 5 个子任务
#
# 📋 静态分配（按规则匹配）：
#   [1] 搜集最近3个月的市场新闻... → SearchAgent
#   [2] 提取历史销售数据对比... → DataAgent
#   [3] 分析竞品动态并洞察趋势... → AnalysisAgent
#   [4] 撰写报告草稿... → WriterAgent
#   [5] 审核报告准确性和格式... → ReviewerAgent
#   (全部 5 个任务都通过静态规则匹配成功)
#
# ▶️  开始执行：
#   [1] 🔄执行中 搜集最近3个月的市场新闻（负责人：SearchAgent）
#   ...
```

> ⚠️ **常见坑**

- **坑 1：任务拆得过细导致"通信税"超过程序收益** — 若一个 5 分钟的任务被拆成 20 个子任务，每个子任务执行 2 秒但通信调度花了 3 秒，整体反而变慢。正确做法是：每个子任务至少有意义地消耗 1 次 LLM 调用，颗粒度的底限是"子任务结果能独立验证和复用"。

- **坑 2：静态分配的规则覆盖不全面** — 只写了"搜索任务 → SearchAgent"和"数据任务 → DataAgent"，结果来了一个"搜索并分析数据"的混合任务就无法匹配。正确做法是：静态分配作为快速通道覆盖 80% 常规任务，剩余的用动态路由兜底，两种策略组合使用。

- **坑 3：结果汇总时丢失部分 Agent 的输出** — Orchestrator 将 5 个 Worker 的返回直接拼接，没有标注来源和顺序，导致最终报告逻辑混乱。正确做法是：每个 Worker 返回时携带结构化元信息（来源、时间戳、相关任务 ID），Orchestrator 按依赖关系和类别组织，而非简单拼接。

---

## 四、Agent角色设计（Agent Role Design）

> 💡 **为什么角色设计是多Agent系统的灵魂？**

多 Agent 系统不是"复制粘贴 N 个相同 Agent 各干各的"——那样跟开 N 个浏览器窗口没有区别。真正的价值在于每个 Agent 有不同的"专业视角"：一个看安全问题，一个看性能问题，同一个代码从两个 Agent 的输出中能得到维度互补的结论。角色设计做得好，5 个 Agent 的效果远超 5 个通用 Agent；角色设计做得差，20 个 Agent 也可能各自为战、互相矛盾。角色设计的核心不是"写一个好 Prompt"，而是"定义清晰的职责边界和输入输出契约"。

> 💡 **怎么用**

角色设计遵循四个步骤，从"想清楚"到"写出来"：

**步骤一：定义角色画像（Persona Definition）**

每个 Agent 必须有清晰的角色画像，这是所有后续设计的基础。角色画像包含四个核心要素：

- **角色名称（Name）**：给 Agent 起一个有意义的名字，如"SeniorFrontendReviewer"而非"Agent3"
- **专长描述（Profile）**：一句话概括这个 Agent 擅长什么，如"专注于前端代码的安全漏洞审查和最佳实践建议"
- **目标（Goal）**：这个 Agent 追求什么输出质量，如"确保每个 HTTP 请求都经过 XSS 和 CSRF 防护检查"
- **行为约束（Constraints）**：明确告诉 Agent 什么不能做，如"只审查前端代码，不要建议后端架构变更"

**步骤二：定义工具边界（Tool Boundary）**

给每个 Agent 分配的工具数量要精确控制在"刚好够完成工作"的范围。工具过多 → 决策混乱，工具过少 → 能力不足。

原则上：
- 通用工具（文件读写、HTTP 请求）→ 每个 Agent 都能用
- 专业工具（数据库查询、代码检查器、特定 API）→ 只分配给需要它的 Agent
- 敏感工具（删除操作、支付接口）→ 只有经过 Human-in-the-Loop 确认的 Agent 能访问

**步骤三：定义输入输出契约（I/O Contract）**

这是最容易被忽略但最重要的环节。每个 Agent 必须声明：
- **接收什么类型的数据**（输入 Schema）：如"接收 JSON 格式的需求文档，至少包含 features 和 constraints 两个字段"
- **产出什么格式的结果**（输出 Schema）：如"产出 JSON 格式的测试报告，包含 total_cases / pass / fail / suggestions 四个字段"

I/O 契约的作用：当 5 个 Agent 的输入输出格式都明确后，整个系统像拼乐高一样组装；反之，格式不一致的 Agent 就像不兼容的插头，需要写大量适配代码。

**步骤四：定义交互边界（Interaction Boundary）**

明确角色之间的"能谁跟谁说话"：
- 哪些 Agent 是"只读"角色（只接收不发布）？
- 哪些 Agent 是"广播"角色（向所有人发送）？
- 哪些 Agent 之间禁止直接通信（必须通过 Orchestrator）？

📖 **知识扩展：角色设计反模式（Anti-Patterns）**

以下是最常见的设计失误，需要避免：

| 反模式 | 表现 | 后果 | 正确做法 |
|--------|------|------|---------|
| "万能 Agent" | 一个 Agent 有 15 个工具，Prompt 写了几千字 | LLM 混乱，工具调用准确率 < 50% | 拆分为 2-3 个专注型 Agent |
| "花瓶 Agent" | Agent 只输出一句话总结，不产生实际价值 | 浪费 Token，拉低其他 Agent 输出质量 | 赋予该 Agent 明确的专业判断职责 |
| "越界 Agent" | 测试 Agent 擅自修改代码，写手 Agent 擅自决定技术栈 | 输出互相矛盾，无法定位责任 | 在 constraints 中明确禁止跨边界行为 |
| "影子 Agent" | 两个 Agent 负责同一件事，用户分不清该用哪个 | 重复工作和职责推诿并存 | 确保任意两个 Agent 的职责正交（无重叠） |

> 💡 **试一试**

下面用代码演示角色设计的完整流程——从定义到执行到验证：

```python
# 示例：Agent角色设计完整演示
# 展示角色画像定义、工具边界、I/O契约、交互边界的实际代码

import json
from typing import List, Dict, Optional

# ======== 步骤1-4 综合：完整角色设计 ========

class AgentRole:
    """Agent 角色定义（蓝图级别）"""
    def __init__(self, name: str, profile: str, goal: str, constraints: str):
        self.name = name
        self.profile = profile        # 角色专长
        self.goal = goal              # 角色目标
        self.constraints = constraints  # 行为约束
        self.tools = []               # 分配的工具列表
        self.input_schema = None      # 输入格式规范
        self.output_schema = None     # 输出格式规范
        self.can_talk_to = []         # 可以跟哪些角色通信
        self.cannot_talk_to = []      # 禁止跟哪些角色通信

    def add_tool(self, tool_name: str, access_level: str = "standard"):
        """添加工具并标注访问级别"""
        self.tools.append({"name": tool_name, "level": access_level})

    def set_io_contract(self, input_format: str, output_format: str):
        """设置输入输出契约"""
        self.input_schema = input_format
        self.output_schema = output_format

    def set_interaction(self, can_talk: List[str], cannot_talk: List[str]):
        """设置交互边界"""
        self.can_talk_to = can_talk
        self.cannot_talk_to = cannot_talk

    def describe(self):
        """打印角色设计摘要"""
        print(f"\n{'='*50}")
        print(f"  角色：{self.name}")
        print(f"{'='*50}")
        print(f"  📝 专长：{self.profile}")
        print(f"  🎯 目标：{self.goal}")
        print(f"  🚫 约束：{self.constraints}")
        print(f"  🔧 工具（{len(self.tools)}个）：{', '.join(t['name'] for t in self.tools)}")
        print(f"  📥 输入格式：{self.input_schema}")
        print(f"  📤 输出格式：{self.output_schema}")
        print(f"  💬 通信允许：{self.can_talk_to if self.can_talk_to else '所有人'}")
        print(f"  🔇 通信禁止：{self.cannot_talk_to if self.cannot_talk_to else '无'}")


# === 角色设计演示：代码审查团队 ===

print("=" * 60)
print("  多Agent角色设计演示：代码审查团队")
print("=" * 60)

# 角色1：安全审查 Agent
security_agent = AgentRole(
    name="SecurityReviewer",
    profile="专注 Web 应用安全漏洞审查，精通 OWASP Top 10",
    goal="找出所有潜在的安全风险，零遗漏",
    constraints="只输出安全相关建议，不评论代码风格和性能",
)
security_agent.add_tool("code_scanner", "professional")   # 专业工具
security_agent.add_tool("file_reader", "standard")         # 通用工具
security_agent.set_io_contract(
    input_format="接收 JSON：{code: str, language: str, framework: str}",
    output_format="返回 JSON：{vulnerabilities: [{type, severity: HIGH|MEDIUM|LOW, line, fix}]}"
)
security_agent.set_interaction(
    can_talk=["Orchestrator", "ReviewAggregator"],  # 只跟编排者和汇总者通信
    cannot_talk=["PerformanceReviewer"]              # 不跟性能审查者直接通信
)

# 角色2：性能审查 Agent
perf_agent = AgentRole(
    name="PerformanceReviewer",
    profile="专注代码性能优化，擅长时间复杂度和资源利用率分析",
    goal="找出性能瓶颈并给出可量化的优化建议",
    constraints="只输出性能相关建议，不要建议安全或架构层面的变更",
)
perf_agent.add_tool("profiler", "professional")     # 专业工具：性能分析器
perf_agent.add_tool("file_reader", "standard")       # 通用工具
perf_agent.set_io_contract(
    input_format="接收 JSON：{code: str, language: str}",
    output_format="返回 JSON：{bottlenecks: [{location, complexity, suggestion}]}"
)
perf_agent.set_interaction(
    can_talk=["Orchestrator", "ReviewAggregator"],
    cannot_talk=["SecurityReviewer"]
)

# 角色3：汇总审查 Agent
aggregator = AgentRole(
    name="ReviewAggregator",
    profile="汇总多个审查 Agent 的输出，合并去重，生成统一报告",
    goal="生成无冗余、逻辑清晰、优先级排序的审查报告",
    constraints="不要添加自己的审查意见，只汇总和合并其他人的输出",
)
aggregator.add_tool("report_generator", "standard")
aggregator.set_io_contract(
    input_format="接收多个审查报告的 JSON 列表",
    output_format="返回合并后的统一报告 JSON + Markdown 格式"
)
aggregator.set_interaction(
    can_talk=["SecurityReviewer", "PerformanceReviewer", "Orchestrator"],
    cannot_talk=[]
)

# 打印角色设计
security_agent.describe()
perf_agent.describe()
aggregator.describe()

# === 验证角色设计质量 ===
print("\n" + "=" * 60)
print("  角色设计质量检查")
print("=" * 60)

def validate_role_design(roles: List[AgentRole]):
    """验证一组角色设计的质量"""
    names = [r.name for r in roles]
    issues = []

    # 检查1：名称唯一性
    if len(names) != len(set(names)):
        issues.append("角色名称不唯一")

    # 检查2：职责正交性（避免重叠）
    for i, r1 in enumerate(roles):
        for j, r2 in enumerate(roles):
            if i < j:
                # 检查约束中是否有冲突
                if r1.goal == r2.goal:
                    issues.append(f"{r1.name} 和 {r2.name} 目标完全相同，职责重叠")

    # 检查3：每个角色至少有一个工具
    for r in roles:
        if not r.tools:
            issues.append(f"{r.name} 没有分配任何工具")

    # 检查4：每个角色有明确的 I/O 契约
    for r in roles:
        if not r.input_schema or not r.output_schema:
            issues.append(f"{r.name} 缺少输入/输出契约")

    if not issues:
        print("  ✅ 所有角色设计通过质量检查")
    else:
        for issue in issues:
            print(f"  ❌ {issue}")

validate_role_design([security_agent, perf_agent, aggregator])

# 预期输出：
# ============================================================
#   多Agent角色设计演示：代码审查团队
# ============================================================
#
# ==================================================
#   角色：SecurityReviewer
# ==================================================
#   📝 专长：专注 Web 应用安全漏洞审查，精通 OWASP Top 10
#   🎯 目标：找出所有潜在的安全风险，零遗漏
#   🚫 约束：只输出安全相关建议，不评论代码风格和性能
#   🔧 工具（2个）：code_scanner, file_reader
#   📥 输入格式：接收 JSON：{code: str, language: str, framework: str}
#   📤 输出格式：返回 JSON：{vulnerabilities: [{type, severity, line, fix}]}
#   💬 通信允许：['Orchestrator', 'ReviewAggregator']
#   🔇 通信禁止：['PerformanceReviewer']
#   ...（其他两个角色类似）
#
# ============================================================
#   角色设计质量检查
# ============================================================
#   ✅ 所有角色设计通过质量检查
```

> ⚠️ **常见坑**

- **坑 1：两个角色的职责边界模糊** — 例如 SecurityReviewer 和 CodeQualityReviewer 都声称"检查代码质量"，导致审查报告中重复内容或互相矛盾。正确做法是：在设计阶段用一张"角色职责矩阵表"（Role-Responsibility Matrix），确认任意两个角色的职责交集为空。

- **坑 2：角色约束（Constraints）写得过于模糊** — `constraints = "做好本职工作"` 这种约束等于没有约束。正确做法是：Constraints 必须包含具体的禁止行为，如"不要建议修改后端 API 设计"、"不要对数据库选型发表意见"、"如果发现安全漏洞不要自行修改代码"。

- **坑 3：工具分配过于"慷慨"** — 为了省事给所有 Agent 都配了数据库写权限，结果 WriterAgent 误删了 DataAgent 刚写入的数据。正确做法是：严格遵循最小权限原则（Least Privilege），每个 Agent 只分配"刚好够完成任务"的工具集。

---

## ✅ 你已经学会了什么

检查清单——逐项自我检验：

- [ ] 我能说出五种多 Agent 协作模式（顺序管道、编排者-执行者、对等/辩论、层次、群体/涌现）
- [ ] 我能为给定场景选择正确的协作模式（如"代码审查"对应辩论模式，"大型项目"对应层次模式）
- [ ] 我理解编排者-执行者模式的工作原理，能解释 Orchestrator 和 Worker 各自的职责
- [ ] 我能区分同步通信和异步通信，知道各自适用的场景和代价
- [ ] 我理解三种通信载体（消息总线、共享状态、点对点）的区别和选型原则
- [ ] 我知道结构化消息和自然语言消息各自的优劣，能设计合理混合格式
- [ ] 我能解释任务分配三种策略（静态分配、动态路由、竞标分配）的差异
- [ ] 我理解任务拆分的黄金法则：一个子任务应被一个 Agent 在单次 LLM 调用中独立完成
- [ ] 我知道任务协调需要三个核心能力：进度追踪、超时处理、结果汇总
- [ ] 我能用代码实现一个简单的任务分配协调器
- [ ] 我理解 Agent 角色设计的四个步骤：角色画像 → 工具边界 → I/O 契约 → 交互边界
- [ ] 我知道角色设计的四个反模式（万能 Agent、花瓶 Agent、越界 Agent、影子 Agent）及如何避免
- [ ] 我理解"职责正交"的含义，能在设计阶段画出角色职责矩阵检查重叠
- [ ] 我理解最小权限原则（Least Privilege）在工具分配中的重要性
- [ ] 我能解释序列管道、编排者、层次模式的深层区别及复杂度递增规律
- [ ] 我知道"每次增加 Agent，系统复杂度指数增长"这一铁律

---

## 📚 延伸阅读

- **理论深入**：搜索 "Multi-Agent Reinforcement Learning (MARL)" 了解 Agent 之间的博弈论基础
- **框架实战**：分别用 CrewAI、LangGraph、AutoGen 三种框架实现同一个"分析报告生成"多 Agent 系统，对比开发体验
- **设计模式**：搜索 "Agentic Design Patterns (Router, Orchestrator-Worker, Evaluator-Optimizer)"（Anthropic 官方博客）了解工业级设计范式
- **通信协议**：搜索 "Agent Communication Language (ACL) / FIPA-ACL" 了解学术界的标准 Agent 通信协议
- **任务调度深入**：搜索 "DAG-based task scheduling multi-agent" 了解基于有向无环图的高级调度算法
- **可靠性工程**：搜索 "Multi-agent fault tolerance" 了解 Agent 系统如何实现容错和自愈
- **性能优化**：搜索 "multi-agent token cost optimization 2025" 了解如何控制大规模 Agent 系统的运营成本
- **安全设计**：搜索 "Multi-agent prompt injection defense" 了解多 Agent 场景下的新型安全威胁和防御方案
- **前沿架构**：搜索 "Hierarchical Multi-Agent Architecture LLM" 了解分层 Agent 系统的最新研究进展
