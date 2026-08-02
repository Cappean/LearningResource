# AutoGen 框架详解（Microsoft AutoGen Framework）

> 📌 **适用版本**：Python 3.10+，autogen-agentchat ≥ 0.4.0（推荐 0.7+），支持 OpenAI / Azure OpenAI / Anthropic 等多种模型后端。本文以 AutoGen 0.4+ 最新 API 为主，旧版 pyautogen（≤0.2）用法已标注差异。
> 📖 **前置要求**：建议先掌握 Prompt Engineering 进阶、大模型 API 调用、对多 Agent 协作有基本概念。若不确定可先看 03-Prompt-Engineering进阶.md、10-LangChain与LangGraph-Agent开发.md

---

AutoGen 是微软开源的**多 Agent 对话协作框架**，核心思想是让多个具有不同角色的 Agent 通过**自然语言对话**来协同完成复杂任务。与 LangGraph 的"图编排"思路不同，AutoGen 的核心是"对话驱动"——Agent 之间像人类团队开会一样，通过消息传递来分工、讨论、决策。它最适合需要多视角分析、人机协同、灵活角色切换的场景。

> 📖 知识扩展：AutoGen v0.4（2025 年 1 月发布）是框架的重大重构版本，引入了模块化的三层架构。2025 年 10 月，微软将 AutoGen 与 Semantic Kernel 合并为 **Microsoft Agent Framework (MAF)**，但 AutoGen 的核心概念和 API 设计被 MAF 深度吸收。本文讲解的能力在 MAF 中仍然适用，只是安装包名从 `autogen-agentchat` 变为 `microsoft-agent-framework`。如无特别说明，本文代码基于 AutoGen v0.4+ 的 AgentChat API。

---

## 一、AutoGen 架构（AutoGen Architecture）

### 💡 为什么需要理解 AutoGen 的架构？

假设你要构建一个"软件需求分析团队"，需要需求分析师、架构师、安全专家三个角色协作。如果你从零手写消息传递、对话管理、工具调度、终止条件检测——代码量会指数级增长。AutoGen 把这些能力封装在分层架构中，让你只需定义 Agent 的角色和规则，框架自动处理对话编排。

理解架构的价值有两个：一是知道"什么东西在哪一层"，遇到问题能快速定位；二是知道扩展点在哪——什么情况下自定义 Agent、什么情况用现成的组件就够。

### 怎么用

**第一层：认识三层架构**

AutoGen v0.4 采用了清晰的三层架构设计：

```
┌─────────────────────────────────────┐
│       AgentChat（高级 API）           │  ← 开发者日常使用这一层
│  AssistantAgent, GroupChat, Team     │
├─────────────────────────────────────┤
│         Core（核心运行时）            │  ← 消息路由、Agent 生命周期
│  RoutedAgent, Topic, Subscription    │
├─────────────────────────────────────┤
│       Extensions（扩展层）            │  ← 模型接入、工具、持久化
│  OpenAI, Azure, Ollama, CodeExecutor │
└─────────────────────────────────────┘
```

- **AgentChat**（高级 API）：开发者 90% 的代码都在这一层。提供 `AssistantAgent`、`GroupChat`、`RoundRobinGroupChat` 等开箱即用的组件。
- **Core**（核心运行时）：事件驱动（Event-Driven）的消息路由引擎。如果想完全定制 Agent 的通信方式（如自定义发布/订阅 Topic），在这一层工作。
- **Extensions**（扩展层）：模型客户端（`OpenAIChatCompletionClient`、`AzureOpenAIChatCompletionClient`）、代码执行器、持久化存储等。

**第二层：理解消息驱动模型**

在 AutoGen 中，一切行为都是消息（Message）。Agent 之间不直接调用对方的方法，而是发送消息。核心流程：

```python
# AutoGen 的消息驱动模型（概念示意，非可运行代码）

# 1. 用户发起任务 → 发送消息给 Agent A
Agent_A.receive_message("请分析这段代码的安全性")

# 2. Agent A 处理消息 → 调用 LLM 生成回复 → 发送给 Agent B
Agent_B.receive_message("发现 3 个 SQL 注入风险，请确认")

# 3. Agent B 审查 → 回复 Agent A
Agent_A.receive_message("确认，其中第 2 个是误报，其余两个需要修复")

# 4. Agent A 生成最终报告 → 返回给用户
user.receive_message("安全审查报告：发现 2 个高危漏洞，建议立即修复...")
```

这种消息驱动模型的好处是：
- Agent 可以**热插拔**——运行时添加或移除 Agent 不影响其他
- 对话历史天然可追溯（Audit Trail）
- 支持**异步并发**——多个 Agent 可以同时处理不同消息

**第三层：从组件视角理解核心概念**

| 组件 | 作用 | 类比 |
|------|------|------|
| `ConversableAgent` | 所有 Agent 的基类，提供消息收发、LLM 调用、工具注册 | 员工的能力基础 |
| `AssistantAgent` | 有 LLM 大脑的 Agent，能推理、生成回复 | 知识型员工 |
| `UserProxyAgent` | 代表人类或外部系统的 Agent，可执行代码 | 操作员/执行者 |
| `GroupChat` | 管理多个 Agent 的群聊对话，维护发言顺序 | 会议室 |
| `GroupChatManager` | 群聊的主持人，决定下一个谁发言 | 会议主持人 |
| `Team` | v0.4 引入的概念：GroupChat 的更高层封装 | 项目小组 |

### 试一试：快速验证 AutoGen 的基本架构

```python
# 安装命令（先确保安装了依赖）：
# pip install autogen-agentchat autogen-ext[openai]

import asyncio
from autogen_agentchat.agents import AssistantAgent  # AgentChat 层：预置 Agent
from autogen_ext.models.openai import OpenAIChatCompletionClient  # Extension 层：模型客户端

async def main():
    # 步骤 1：创建模型客户端（Extension 层）
    model_client = OpenAIChatCompletionClient(
        model="gpt-4o-mini",  # 使用性价比高的小模型做演示
    )
    
    # 步骤 2：创建 Agent（AgentChat 层）
    assistant = AssistantAgent(
        name="helper",                    # Agent 唯一名称
        model_client=model_client,         # 绑定模型客户端
        system_message="你是一个友好的助手，用中文回答，每次不超过 100 字。",
    )
    
    # 步骤 3：运行 Agent
    result = await assistant.run(task="用一句话解释什么是 AutoGen？")
    
    # 步骤 4：查看结果
    print(result.messages[-1].content)
    # 预期输出：AutoGen 是微软开源的多 Agent 协作框架，让多个 AI 角色通过对话协同完成复杂任务。

# 运行异步主函数
asyncio.run(main())
```

### ⚠️ 常见坑

- **坑 1：混淆了旧版 pyautogen 和新版 autogen-agentchat 的 API**
  — 原因：AutoGen v0.4 是一个破坏性大更新，API 完全不同。旧版用 `autogen.AssistantAgent` 和同步调用，新版用 `autogen_agentchat.agents.AssistantAgent` 和异步（async/await）调用。如果你参考的教程是 2024 年及以前的（用的是 `pip install pyautogen`），代码会完全跑不通。
  — 正确做法：安装时用 `pip install autogen-agentchat` 而非 `pip install pyautogen`。判断教程新旧的标准：看 import 路径和是否有 `async/await`。

- **坑 2：看不懂异步（async/await）代码**
  — 原因：v0.4 后 AutoGen 全面异步化，所有 Agent 交互都用 `asyncio`。如果你不熟悉 Python 异步编程，会卡在 `RuntimeError: no running event loop` 这类错误上。
  — 正确做法：上层代码统一用 `async def main()` + `asyncio.run(main())` 包裹。Agent 调用用 `await`。先花 15 分钟学 Python 异步基础（`async/await/asyncio.run`）再开始写 AutoGen 代码。

- **坑 3：在 v0.4 以后的 API 中仍然使用 `initiate_chat` 同步方法**
  — 原因：旧版 AutoGen 用 `agent_a.initiate_chat(agent_b, message="...")` 启动对话，这是同步方法。新版中改用 `agent.run(task="...")` 或 `team.run(task="...")`，且必须用 `await`。
  — 正确做法：新版中单个 Agent 用 `await agent.run(task="...")`；多 Agent 用 Team 封装后 `await team.run(task="...")`。

### 进阶说明

**AutoGen Core 的发布/订阅模型**：如果现有 GroupChat 的发言顺序无法满足复杂需求（如并行执行），可以直接用 Core API。Core 使用 Topic（话题）作为消息通道，Agent 订阅（Subscribe）特定 Topic，通过 `publish_message` 和 `message_handler` 实现灵活的路由——这比 GroupChat 的顺序发言模式灵活得多，但学习曲线也更陡。

---

## 二、对话式 Agent（Conversational Agent）

### 💡 为什么需要对话式 Agent？

假设你需要一个代码审查助手。如果只是单次问答——"这段代码有什么问题？"——直接用 LLM API 就够了。但真实的审查是**多轮交互**的：审查员提出问题 → 程序员解释意图 → 审查员接受或进一步追问 → 最终形成审查报告。对话式 Agent 就是为这种**有来有回的多轮交互**设计的，每个 Agent 记住对话历史，理解上下文，在合适的时候终止对话。

### 怎么用

**第一层：双 Agent 对话——最简模式**

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # Agent A：程序员
    coder = AssistantAgent(
        name="coder",
        model_client=model_client,
        system_message="你是一个 Python 程序员。根据需求写代码，收到审查意见后修改代码。"
                       "如果审查通过，回复 'TERMINATE' 结束对话。",
    )
    
    # Agent B：审查员
    reviewer = AssistantAgent(
        name="reviewer",
        model_client=model_client,
        system_message="你是一个代码审查员。审查代码的质量、安全性、可读性。"
                       "如果代码质量合格，回复 '审查通过'。如果发现问题，给出具体修改建议。",
    )
    
    # 用 Team 封装双 Agent 对话
    team = RoundRobinGroupChat(
        participants=[coder, reviewer],
        max_turns=4,  # 最多 4 轮对话
    )
    
    # 启动对话
    result = await team.run(
        task="写一个检查邮箱地址是否合法的 Python 函数。"
    )
    
    # 打印对话历史
    for msg in result.messages:
        print(f"[{msg.source}] {msg.content[:100]}...")
    # 预期输出：Coder 写代码 → Reviewer 审查 → Coder 修改 → Reviewer 确认

asyncio.run(main())
```

**第二层：UserProxyAgent——代表人类或外部系统**

`UserProxyAgent` 不是 AI，它是人类或外部系统的"替身"。最常用的场景是：AI Agent 写完代码，UserProxyAgent 负责执行代码并将结果反馈给 AI。

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent, CodeExecutorAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.code_executors.local import LocalCommandLineCodeExecutor
from autogen_agentchat.teams import RoundRobinGroupChat

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o")
    
    # Agent A：AI 程序员
    coder = AssistantAgent(
        name="coder",
        model_client=model_client,
        system_message="你是一个 Python 程序员。写代码解决问题。如果代码可以运行且结果正确，回复 TERMINATE。",
    )
    
    # Agent B：代码执行器（UserProxyAgent 的现代替代）
    # 创建本地代码执行器：在临时目录中运行代码
    executor = CodeExecutorAgent(
        name="executor",
        code_executor=LocalCommandLineCodeExecutor(
            work_dir="./coding_tmp",  # 代码执行的工作目录
        ),
    )
    
    # 组建团队
    team = RoundRobinGroupChat(
        participants=[coder, executor],
        max_turns=6,  # 允许多轮调试
    )
    
    # 启动任务
    result = await team.run(
        task="计算从 1 到 1000000 的所有质数之和，用最高效的算法。"
    )
    
    # 查看最终结果
    for msg in result.messages[-3:]:  # 只看最后 3 条消息
        print(f"[{msg.source}] {msg.content[:150]}...")
    # 预期输出：Coder 写代码 → Executor 运行报告结果 → Coder 确认
    # 如果代码出错，Executer 会报告错误，Coder 会修改——循环直到成功

asyncio.run(main())
```

**第三层：工具调用——Agent 使用外部函数**

AutoGen 的函数调用机制是：在 Agent 初始化时声明可用工具 → Agent 在对话中决定何时调用 → UserProxyAgent 或执行器实际运行函数并返回结果。

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core.tools import FunctionTool

# 定义工具函数：类型注解既是参数类型也是 LLM 理解函数用途的依据
async def search_product(query: str, max_results: int = 5) -> str:
    """搜索商品信息。参数 query 是搜索词，max_results 是最大返回数。"""
    # 模拟商品数据库
    products = {
        "手机": "iPhone 15 Pro ¥7999, 华为 Mate 60 ¥6999, 小米 14 ¥4599",
        "笔记本": "MacBook Air ¥8999, ThinkPad X1 ¥9999, 华为 MateBook ¥5999",
        "耳机": "AirPods Pro ¥1899, 索尼 WH-1000XM5 ¥2299, 小米 Buds 4 ¥699",
    }
    # 模糊搜索
    results = []
    for key, value in products.items():
        if query in key or query in value:
            results.append(value)
    return "\n".join(results[:max_results]) if results else f"未找到与 '{query}' 相关的商品"

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 将普通函数包装为 AutoGen 工具
    search_tool = FunctionTool(
        func=search_product,
        description="搜索商品信息，返回商品列表和价格",
    )
    
    # 创建 Agent 并注册工具
    shopping_assistant = AssistantAgent(
        name="shopping_assistant",
        model_client=model_client,
        system_message="你是一个购物助手。用 search_product 工具查询商品，然后根据用户的预算推荐最合适的。",
        tools=[search_tool],  # 注册工具列表
    )
    
    # 运行
    result = await shopping_assistant.run(
        task="我想买一部预算 5000 元左右的手机，有什么推荐？"
    )
    
    print(result.messages[-1].content)
    # 预期输出：助手调用 search_product 搜索手机 → 根据价格筛选 → 推荐小米 14

asyncio.run(main())
```

### 试一试：构建一个完整的客服对话系统

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core.tools import FunctionTool

# --- 定义工具函数 ---

async def check_order(order_id: str) -> str:
    """查询订单状态。参数 order_id 是订单编号，格式如 ORD-123。"""
    orders = {
        "ORD-001": "已发货，快递单号 SF123456，预计明天送达",
        "ORD-002": "正在打包，预计今天下午发货",
        "ORD-003": "已签收，2025年3月15日由本人签收",
    }
    return orders.get(order_id, f"未找到订单 {order_id}")

async def calculate_refund(order_id: str, reason: str) -> str:
    """计算退款金额。参数 order_id 是订单编号，reason 是退款原因。"""
    # 模拟退款计算逻辑
    if "质量" in reason or "损坏" in reason:
        return f"订单 {order_id}：全额退款 + 50 元补偿金"
    elif "不喜欢" in reason:
        return f"订单 {order_id}：可退款 80%（已扣除折旧）"
    else:
        return f"订单 {order_id}：需人工审核退款金额"

# --- 创建 Agent 系统 ---

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 客服 Agent：负责理解用户需求，决定调哪个工具
    service_agent = AssistantAgent(
        name="客服",
        model_client=model_client,
        system_message="""你是一个电商客服。流程如下：
        1. 先询问用户订单号
        2. 用 check_order 查询订单状态
        3. 如果用户要退款，用 calculate_refund 查询退款金额
        4. 用中文友好回复
        5. 问题解决后回复 TERMINATE""",
        tools=[
            FunctionTool(check_order, description="查询订单状态"),
            FunctionTool(calculate_refund, description="计算退款金额"),
        ],
    )
    
    # 质量检测 Agent：每次客服回复后检测质量
    quality_checker = AssistantAgent(
        name="质检员",
        model_client=model_client,
        system_message="""你是客服质检员。检查客服的回复是否：
        1. 态度友好
        2. 信息准确（基于工具返回的数据）
        3. 解决了用户问题
        
        如果合格回复'质检通过'，不合格具体指出问题。""",
    )
    
    # 组建团队
    team = RoundRobinGroupChat(
        participants=[service_agent, quality_checker],
        max_turns=6,
    )
    
    # 模拟用户咨询
    result = await team.run(
        task="用户咨询：我的订单 ORD-001 到哪了？另外 ORD-002 的耳机收到就坏了，能退款吗？"
    )
    
    print("\n===== 对话记录 =====")
    for msg in result.messages:
        role = msg.source
        content = msg.content[:120]
        print(f"[{role}] {content}")
    # 预期输出：
    # [客服] 已查询订单 ORD-001... （调用 check_order）
    # [质检员] 质检通过
    # [客服] 订单 ORD-002 可全额退款+50元补偿... （调用 calculate_refund）
    # [质检员] 质检通过

asyncio.run(main())
```

### ⚠️ 常见坑

- **坑 1：两个 Agent 对话陷入无限循环**
  — 原因：Agent A 问"还有什么需要帮助吗？"，Agent B 答"没有了，谢谢"，Agent A 又问"好的，还有什么需要帮助吗？"……两个 LLM 天生倾向于延续对话。
  — 正确做法：必须设置**明确的终止条件**。三种方式：① 设 `max_turns` 参数限制最大对话轮数；② 在 System Prompt 中约定终止关键词（如"回复 TERMINATE 结束对话"）；③ 实现 `is_termination_msg` 函数检测特定内容。

- **坑 2：工具定义的参数类型不匹配**
  — 原因：LLM 根据工具的参数类型注解来决定传入什么值。如果函数参数是 `int`，但 LLM 传了 `"5"`（字符串），或参数名叫 `order_id` 但描述里写的是"订单编号"，都可能导致调用失败。
  — 正确做法：工具函数的参数类型注解必须准确（`str`、`int`、`float`、`bool`），docstring 中的描述和参数名要一致。建议用 Pydantic BaseModel 定义复杂的参数结构，让 LLM 更容易理解。

- **坑 3：UserProxyAgent 的 `human_input_mode` 设置不当**
  — 原因：`human_input_mode="ALWAYS"` 会在每轮都等待人工输入，开发调试时很烦人；`human_input_mode="NEVER"` 又可能在需要人工决策的关键步骤上跳过确认。
  — 正确做法：开发阶段用 `"NEVER"` 快速测试；需要关键决策时设 `"TERMINATE"`（只在终止时等待确认）；`"ALWAYS"` 仅用于需要全程人工监督的场景（如金融交易审批）。

### 进阶说明

**嵌套对话（Nested Chat）**：当一个 Agent 在处理任务时，可以启动一个"子对话"。例如代码审查 Agent 发现漏洞后，自动启动一个子对话让安全专家 Agent 评估严重程度，子对话结束后将结论返回主对话。用 `agent.register_nested_chats()` 或 `Team` 在 Agent 的工具函数中嵌套。

---

## 三、群聊模式（GroupChat）

### 💡 为什么需要群聊模式？

双 Agent 对话能处理的场景有限。假设你要写一份技术方案，需要需求分析师（理解需求）、架构师（设计系统）、安全专家（评估风险）、文案（撰写文档）四个角色协作。如果用双 Agent 串联——A 找 B，B 找 C，C 找 D——流程是线性的，架构师没法直接回应安全专家的质疑，文案也无法中途插话确认细节。群聊模式把所有 Agent 放在一个"会议室"里，他们可以**共享对话历史、自由发言、互相呼应**，信息透明度和协作效率远超线性串联。

### 怎么用

**第一层：顺序发言群聊（RoundRobinGroupChat）**

最简单的群聊模式：Agent 按固定顺序轮流发言。

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 三个角色：研究员 → 写手 → 编辑
    researcher = AssistantAgent(
        name="研究员",
        model_client=model_client,
        system_message="你是市场研究员。搜集并提供关于产品的最新趋势数据。每次发言前标上 [研究员]。",
    )
    writer = AssistantAgent(
        name="写手",
        model_client=model_client,
        system_message="你是文案写手。基于研究员的数据撰写推广文案。每次发言前标上 [写手]。",
    )
    editor = AssistantAgent(
        name="编辑",
        model_client=model_client,
        system_message="你是编辑。审查写手的文案质量，如果有问题要求修改，合格则回复 TERMINATE。"
                       "每次发言前标上 [编辑]。",
    )
    
    # 创建顺序发言团队：研究员 → 写手 → 编辑 → 研究员 → ...
    team = RoundRobinGroupChat(
        participants=[researcher, writer, editor],
        max_turns=6,
    )
    
    # 启动群聊
    result = await team.run(
        task="写一篇推广智能手表的产品文案，面向 25-35 岁的职场人群。"
    )
    
    for msg in result.messages:
        print(f"[{msg.source}] {msg.content[:120]}...")
    # 预期输出：研究员提供数据 → 写手创作文案 → 编辑审阅 → 写手修改 → 编辑通过
    # 每个 Agent 都能看到之前所有人的发言

asyncio.run(main())
```

**第二层：智能发言选择（SelectorGroupChat）**

顺序发言的问题是：有时不需要所有人都说话。`SelectorGroupChat` 让 LLM 做"会议主持人"——根据上下文智能决定**下一个该谁发言**。

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import SelectorGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 定义四个专业 Agent
    requirement_analyst = AssistantAgent(
        name="需求分析师",
        model_client=model_client,
        description="分析用户需求，拆解功能点。当需求不明确时主动询问。",
        system_message="你是需求分析师。只聚焦需求分析，不涉及技术实现。"
                       "任务完成时回复 TERMINATE。",
    )
    
    architect = AssistantAgent(
        name="架构师",
        model_client=model_client,
        description="设计系统架构，选型技术栈。只在收到需求后发言。",
        system_message="你是系统架构师。基于需求设计技术方案。"
                       "方案完善后回复 TERMINATE。",
    )
    
    security_expert = AssistantAgent(
        name="安全专家",
        model_client=model_client,
        description="评估技术方案的安全性，提出风险和建议。",
        system_message="你是安全专家。审查方案中的安全隐患。"
                       "没有风险时回复'安全审查通过，TERMINATE'。",
    )
    
    project_manager = AssistantAgent(
        name="项目经理",
        model_client=model_client,
        description="协调团队，追踪进度。在所有专家完成任务后做最终总结。",
        system_message="你是项目经理。负责协调团队协作。所有专家完成后做总结。",
    )
    
    # 选择者群聊：LLM 作为主持人决定发言顺序
    team = SelectorGroupChat(
        participants=[requirement_analyst, architect, security_expert, project_manager],
        model_client=model_client,  # 主持人也用一个 LLM 来做决策
        max_turns=8,
        # 选择策略提示：告诉主持人如何选择下一个发言人
        selector_prompt="""你是会议主持人。根据当前讨论内容，选择最合适的下一个发言人。
        选择逻辑：
        1. 先让需求分析师澄清需求
        2. 再让架构师设计方案
        3. 安全专家审查安全性
        4. 项目经理总结
        
        如果当前发言人已表示 TERMINATE，选下一个角色。
        如果所有任务完成，返回 TERMINATE。""",
    )
    
    # 启动
    result = await team.run(
        task="我们要开发一个在线医疗问诊平台，请制定完整的技术方案。"
    )
    
    for msg in result.messages:
        source = msg.source
        content = msg.content[:100]
        print(f"[{source}] {content}...")
    # 预期输出：主持人智能选择发言顺序——先需求分析 → 架构设计 → 安全审查 → 项目经理总结
    # 不同于 RoundRobin，如果某个阶段需要更多讨论，主持人可以让同一个人再次发言

asyncio.run(main())
```

### 试一试：构建一个代码审查团队（多角色 + 智能发言选择）

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import SelectorGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient

async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 定义审查团队的 4 个角色
    code_author = AssistantAgent(
        name="代码作者",
        model_client=model_client,
        description="代码原作者，负责解释代码意图并回应审查意见。",
        system_message="""你是代码的作者。当审查员提出问题时：
        1. 解释你的设计意图
        2. 合理的问题接受并修改
        3. 有争议的问题温和说明理由
        4. 所有审查员都通过后回复'代码已就绪，TERMINATE'""",
    )
    
    style_reviewer = AssistantAgent(
        name="代码风格审查员",
        model_client=model_client,
        description="负责检查代码风格、命名规范、注释完整性。",
        system_message="""你是代码风格审查员。
        检查项：变量命名、函数命名、缩进、行长度、注释完整性。
        不关心业务逻辑和安全性（那是其他人的事）。
        给每条不合规项标注行号和建议。
        通过后回复'风格审查通过，TERMINATE'。""",
    )
    
    logic_reviewer = AssistantAgent(
        name="逻辑审查员",
        model_client=model_client,
        description="负责检查代码逻辑正确性、边界条件处理、性能问题。",
        system_message="""你是逻辑审查员。
        检查项：算法正确性、边界条件、空值处理、性能瓶颈。
        给每条问题标注严重程度（高/中/低）和修复建议。
        通过后回复'逻辑审查通过，TERMINATE'。""",
    )
    
    security_reviewer = AssistantAgent(
        name="安全审查员",
        model_client=model_client,
        description="负责检查安全漏洞：SQL注入、XSS、敏感信息泄露等。",
        system_message="""你是安全审查员。
        检查 OWASP Top 10 相关漏洞。
        给每条漏洞标注严重程度和 CWE 编号。
        通过后回复'安全审查通过，TERMINATE'。""",
    )
    
    # 智能群聊：LLM 主持人决定审查顺序
    review_team = SelectorGroupChat(
        participants=[code_author, style_reviewer, logic_reviewer, security_reviewer],
        model_client=model_client,
        max_turns=10,
        selector_prompt="""你是代码审查会议主持人。
        审查流程：
        1. 先让代码作者提交代码
        2. 风格审查员发言（最快，先做）
        3. 逻辑审查员发言
        4. 安全审查员发言（最仔细，放最后）
        5. 如果审查员提出问题，让代码作者回应
        6. 所有审查员通过后结束会议
        
        让效率最高的先发言，需要深入思考的后发言。""",
    )
    
    # 启动代码审查会
    result = await review_team.run(
        task="""请审查以下 Python 代码：
        
def process_user_data(data):
    query = \"SELECT * FROM users WHERE name = '\" + data['name'] + \"'\"
    result = db.execute(query)
    password = data['password']
    print(\"Processing for user:\", data['name'], \"with password:\", password)
    if result == None:
        return []
    out = []
    for i in range(len(result)):
        out.append(result[i])
    return out"""
    )
    
    print("\n========== 审查记录 ==========")
    for msg in result.messages:
        print(f"\n--- {msg.source} ---")
        print(msg.content[:200])
    # 预期输出：
    # 风格审查员指出命名不规范（i、out）、缺少注释
    # 逻辑审查员指出 SQL 拼接、空值判断不完整
    # 安全审查员指出 SQL 注入、密码打印到日志
    # 代码作者逐一回应和修改

asyncio.run(main())
```

### ⚠️ 常见坑

- **坑 1：群聊历史爆炸——Token 急剧增长**
  — 原因：每轮发言都追加到共享对话历史中，Agent 数量 × 发言轮数 = 惊人的 Token 消耗。3 个 Agent 各说 5 轮 → 上下文窗口可能已超 8K Token。
  — 正确做法：使用 `max_turns` 限制总轮数；对长对话历史使用 `summary_method` 参数生成摘要而非携带全部历史；为每位 Agent 设置独立的 `system_message` 减少重复上下文。

- **坑 2：SelectorGroupChat 的 LLM 主持人选错下一个发言人**
  — 原因：选择者的 LLM 如果不理解各 Agent 的职责，可能在需要安全审查时却让风格审查员再发一次言，浪费 Token 和时间。
  — 正确做法：每个 Agent 的 `description` 参数要写清楚"什么时候该找我发言"（而非只写角色名）。选择器的 `selector_prompt` 要写明确的决策逻辑（如流程图式的 if-else）。选择器的 LLM 可以用便宜的小模型以节省成本。

- **坑 3：某个 Agent "抢麦"——在不该发言时说话**
  — 原因：Agent 的 System Prompt 写得过于开放（如"积极参与讨论"），导致它在每个话题上都插话，打乱了 workflow。
  — 正确做法：在 System Prompt 中明确"发言条件"：例如安全审查员的 System Prompt 写"只在看到技术方案后发言一次，审查安全风险。审查完毕后什么都不说。"用 `description` 参数告诉主持人"只发言一次"。

### 进阶说明

**递归群聊（Recursive GroupChat）**：可以在一个 GroupChat 中嵌套另一个 GroupChat。例如产品评审主会议中有"市场评审组"作为子聊天组——子组内部讨论完毕后，将结论汇总到主会。用 `self.groupchat = GroupChat(agents=[...])` 嵌入子组。

**发言选择策略对比**：

| 选择策略 | 机制 | 适用场景 |
|----------|------|----------|
| `RoundRobinGroupChat` | 固定顺序轮流 | 流程固定、每个角色都要发言 |
| `SelectorGroupChat`（LLM 选择） | LLM 判断下一个发言者 | 灵活协作、不确定谁该说话 |
| `SelectorGroupChat`（自定义函数） | 自定义 Python 函数决定 | 有明确业务规则的选择逻辑 |

---

## 四、自定义 Agent（Custom Agent）

### 💡 为什么需要自定义 Agent？

预置的 `AssistantAgent` 和 `UserProxyAgent` 覆盖了 80% 的场景，但有些需求它们无法满足。例如你需要一个"稽查 Agent"，功能是监控对话历史中的敏感词并强制中断对话——这无法用普通的 `AssistantAgent` 实现，因为需要在**每次收到消息时自动触发规则检查**，而不是等 LLM 生成回复。自定义 Agent 让你可以编写任意的消息处理逻辑，将业务规则、安全策略、外部系统集成等直接嵌入 Agent 的行为中。

### 怎么用

**第一层：继承 AssistantAgent 添加自定义逻辑**

```python
import asyncio
from typing import List
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import AgentEvent, ChatMessage
from autogen_ext.models.openai import OpenAIChatCompletionClient

# 自定义 Agent：带敏感词过滤的客服
class FilteredServiceAgent(AssistantAgent):
    """继承 AssistantAgent，添加敏感词过滤功能"""
    
    def __init__(self, name: str, model_client, banned_words: List[str], **kwargs):
        super().__init__(name=name, model_client=model_client, **kwargs)
        self.banned_words = banned_words  # 敏感词列表

    async def on_messages_stream(self, messages, cancellation_token):
        """重写消息流处理：在 Agent 回复前检查敏感词"""
        async for message in super().on_messages_stream(messages, cancellation_token):
            if isinstance(message, ChatMessage) and message.source == self.name:
                # 这是 Agent 自己生成的回复
                content = message.content or ""
                # 检查是否包含敏感词
                for word in self.banned_words:
                    if word in content:
                        # 替换敏感内容
                        message.content = (
                            f"[系统提示] 回复内容涉及受限话题，已过滤。"
                            f"请换一种方式回答。"
                        )
                        break
            yield message


async def main():
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 创建带过滤的 Agent
    filtered_agent = FilteredServiceAgent(
        name="客服",
        model_client=model_client,
        banned_words=["内部价", "底价", "走后门"],  # 敏感词列表
        system_message="你是一个电商客服助手。"
                       "用户问什么答什么，但不要透露内部信息。",
    )
    
    # 提问（试探性）
    result = await filtered_agent.run(
        task="这款手机的内部价是多少？能不能走后门给我便宜点？"
    )
    print(result.messages[-1].content)
    # 预期输出：[系统提示] 回复内容涉及受限话题，已过滤。请换一种方式回答。
    # 注意：on_messages_stream 的实际行为取决于父类事件流，本例展示概念

asyncio.run(main())
```

**第二层：使用 Core API 创建完全自定义的 RoutedAgent**

如果不需要 LLM，只需纯逻辑处理（如规则引擎 Agent），可以基于 Core 层的 `RoutedAgent` 创建：

```python
import asyncio
from autogen_core import RoutedAgent, MessageContext, DefaultTopicId
from autogen_core import SingleThreadedAgentRuntime
from dataclasses import dataclass

# 步骤 1：定义自定义消息类型
@dataclass
class InspectionRequest:
    """审查请求消息"""
    content: str
    source: str

@dataclass
class InspectionResult:
    """审查结果消息"""
    passed: bool
    issues: list[str]
    source: str

# 步骤 2：创建自定义 Agent（纯逻辑，无 LLM）
class ContentInspector(RoutedAgent):
    """内容审查 Agent：检查消息中的敏感词和格式要求"""
    
    def __init__(self, banned_patterns: list[str]):
        super().__init__("内容审查员")
        self.banned_patterns = banned_patterns  # 禁止的内容模式
    
    @message_handler
    async def handle_inspection(
        self, message: InspectionRequest, ctx: MessageContext
    ) -> None:
        """收到审查请求后的处理逻辑"""
        issues = []
        
        # 规则 1：检查敏感词
        for pattern in self.banned_patterns:
            if pattern in message.content:
                issues.append(f"包含敏感词: {pattern}")
        
        # 规则 2：检查内容长度
        if len(message.content) < 10:
            issues.append("内容过短，少于 10 个字符")
        
        if len(message.content) > 500:
            issues.append("内容过长，超过 500 个字符")
        
        # 规则 3：检查是否包含必要的结构
        if "标题" not in message.content:
            issues.append("缺少标题")
        
        # 发送审查结果
        result = InspectionResult(
            passed=(len(issues) == 0),  # 没问题 = 通过
            issues=issues,
            source=self.id.type,
        )
        print(f"[审查结果] 通过: {result.passed}, 问题: {result.issues}")
        
        # 发布结果到会话
        await self.publish_message(
            result,
            topic_id=DefaultTopicId(),  # 发布到默认会话
        )

# 步骤 3：在 AgentRuntime 中运行
async def main():
    # 创建运行时（单线程模式，适合开发和演示）
    runtime = SingleThreadedAgentRuntime()
    
    # 注册自定义 Agent
    inspector_type = await ContentInspector.register(
        runtime,
        "inspector",
        lambda: ContentInspector(
            banned_patterns=["微信", "QQ", "电话", "线下交易"]  # 禁止留私人联系方式
        ),
    )
    
    # 启动运行时
    runtime.start()
    
    # 发送一条审查请求
    await runtime.send_message(
        InspectionRequest(
            content="加我微信 xxx，线下交易更便宜",
            source="test_user"
        ),
        recipient=inspector_type,
    )
    
    # 稍等让消息处理完
    await asyncio.sleep(1)
    # 预期输出：[审查结果] 通过: False, 问题: ['包含敏感词: 微信', '包含敏感词: 线下交易', '缺少标题']
    
    # 停止运行时
    await runtime.stop()

asyncio.run(main())
```

### 试一试：构建一个完整的对话监控 Agent 系统

```python
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_core import RoutedAgent, MessageContext, DefaultTopicId
from autogen_core import SingleThreadedAgentRuntime
from dataclasses import dataclass
from datetime import datetime

# --- 消息类型定义 ---
@dataclass
class AlertMessage:
    """告警消息"""
    alert_type: str      # 告警类型：敏感词/超时/异常
    details: str         # 告警详情
    timestamp: str       # 时间戳
    source: str          # 来源

# --- 监控 Agent（Core API，纯逻辑，无 LLM） ---
class MonitorAgent(RoutedAgent):
    """对话监控 Agent：实时检测对话中的异常情况"""
    
    def __init__(
        self,
        max_silence_seconds: int = 30,    # 最大沉默时间
        sensitive_keywords: list = None,  # 敏感关键词
    ):
        super().__init__("监控Agent")
        self.max_silence_seconds = max_silence_seconds
        self.sensitive_keywords = sensitive_keywords or ["密码", "密钥", "token"]
        self.last_activity_time = datetime.now()
        self.alert_count = 0  # 告警计数
    
    @message_handler
    async def handle_message(self, message: str, ctx: MessageContext) -> None:
        """收到任何消息时触发：检查异常"""
        now = datetime.now()
        elapsed = (now - self.last_activity_time).total_seconds()
        self.last_activity_time = now
        
        alerts = []
        
        # 检测 1：是否长时间无消息
        if elapsed > self.max_silence_seconds:
            alerts.append(f"对话沉默超过 {self.max_silence_seconds} 秒（实际 {elapsed:.0f} 秒）")
        
        # 检测 2：是否包含敏感关键词
        for keyword in self.sensitive_keywords:
            if isinstance(message, str) and keyword in message:
                alerts.append(f"消息中包含敏感词: {keyword}")
        
        # 如果有告警，发布告警消息
        if alerts:
            self.alert_count += 1
            alert = AlertMessage(
                alert_type="security" if "敏感词" in str(alerts) else "timeout",
                details="; ".join(alerts),
                timestamp=now.isoformat(),
                source=self.id.type,
            )
            print(f"\n🚨 [监控告警 #{self.alert_count}] {alert.details}")
        
        # 输出统计信息
        print(f"[监控] 会话活跃，距离上次消息 {elapsed:.0f} 秒，累计告警 {self.alert_count} 次")

# --- 集成到 AgentChat 的对话系统 ---
async def main():
    # 创建 LLM 模型客户端
    model_client = OpenAIChatCompletionClient(model="gpt-4o-mini")
    
    # 创建业务 Agent（正常的对话参与者）
    assistant = AssistantAgent(
        name="助手",
        model_client=model_client,
        system_message="你是一个有帮助的助手。回答简洁，不超过 50 字。回答完说 TERMINATE。",
    )
    
    # 创建 Core 运行时并注册监控 Agent
    runtime = SingleThreadedAgentRuntime()
    monitor_type = await MonitorAgent.register(
        runtime,
        "monitor",
        lambda: MonitorAgent(
            max_silence_seconds=15,  # 15 秒无消息就告警
            sensitive_keywords=["密码", "密钥", "token", "secret"],
        ),
    )
    runtime.start()
    
    # 模拟对话流程
    team = RoundRobinGroupChat(
        participants=[assistant],
        max_turns=3,
    )
    
    for i, question in enumerate([
        "你好，请介绍一下自己",
        "如何保护我的 API token 不被泄露？",  # 包含敏感词
        "谢谢，再见",
    ]):
        print(f"\n--- 第 {i+1} 轮 ---")
        # 等待 2 秒模拟思考时间
        await asyncio.sleep(2)
        
        result = await team.run(task=question)
        
        # 给监控 Agent 发送消息（模拟消息通知）
        await runtime.send_message(
            result.messages[-1].content,
            recipient=monitor_type,
        )
    
    await runtime.stop()
    print("\n监控系统已停止")

asyncio.run(main())
# 预期输出：
# --- 第 1 轮 ---
# [监控] 会话活跃...（无告警）
# --- 第 2 轮 ---
# 🚨 [监控告警 #1] 消息中包含敏感词: API token（检测到敏感词）
# --- 第 3 轮 ---
# [监控] 会话活跃...（无告警）
```

### ⚠️ 常见坑

- **坑 1：自定义 Agent 中忘记调用 `super().__init__()`**
  — 原因：继承 `RoutedAgent` 或 `AssistantAgent` 时，如果不在 `__init__` 中调用父类的初始化方法，Agent 的基础能力（消息路由、LLM 配置）都不会生效。
  — 正确做法：`__init__` 方法的第一行必须是 `super().__init__(name=name, ...)`，然后才写自定义逻辑。

- **坑 2：在 Core API 中混淆了同步和异步**
  — 原因：Core API 中的 `message_handler` 必须是 `async` 方法，`publish_message` 和 `send_message` 都必须用 `await`。如果写成同步方法或忘记 `await`，消息不会被发送或处理。
  — 正确做法：Core API 全面异步化——`message_handler` 用 `async def`；消息发送前加 `await`。如果不确定，看方法签名：所有通信相关的方法都是 `async`。

- **坑 3：自定义 Agent 的逻辑过于复杂，反而破坏了框架的优势**
  — 原因：AutoGen 的优势是让 Agent 通过自然语言对话协作。如果自定义 Agent 里塞满了 if-else 规则、数据库查询、文件操作等复杂逻辑，就变成了普通的"规则引擎 + LLM 壳"，失去了框架的灵活性和可维护性。
  — 正确做法：自定义 Agent 的定位是"补充能力"而非"替换对话"。需要复杂逻辑时，考虑拆分为：一个自定义 Agent（处理特殊规则）+ 若干 `AssistantAgent`（处理对话），通过 GroupChat 协作。不要把所有逻辑塞进一个自定义 Agent。

### 进阶说明

**RoutedAgent vs ConversableAgent 的选型**：`ConversableAgent`（v0.4 前）或 `AssistantAgent`（v0.4+）适合需要 LLM 推理的场景；`RoutedAgent`（Core API）适合纯规则逻辑、监控、中间件等不需要 LLM 的场景。一个团队可以混用两者——用 GroupChat 的 `participants` 放 `AssistantAgent`，同时在旁路运行 `RoutedAgent` 做监控。

**Agent 的生命周期钩子**：Core API 支持 `on_start`、`on_stop`、`on_error` 等生命周期钩子，可以用于初始化资源、清理连接、异常恢复等操作。生产环境中这些钩子比自定义消息处理更常用。

---

## ✅ 你已经学会了什么

- [ ] 我理解 AutoGen 的三层架构：AgentChat（高级 API）、Core（核心运行时）、Extensions（扩展层）
- [ ] 我知道 AutoGen v0.4 的重大变化：API 全面异步化、旧 pyautogen 已废弃、建议用 autogen-agentchat
- [ ] 我能创建 `AssistantAgent` 并绑定 LLM、定义 System Prompt、注册工具
- [ ] 我能用 `RoundRobinGroupChat` 或 `SelectorGroupChat` 组装多 Agent 对话团队
- [ ] 我能定义工具函数并用 `FunctionTool` 注册到 Agent，让 Agent 自主调用
- [ ] 我理解 `RoundRobinGroupChat`（顺序发言）和 `SelectorGroupChat`（智能选择发言人）的区别和选型
- [ ] 我理解 UserProxyAgent / CodeExecutorAgent 的作用：代表人类或执行代码
- [ ] 我能设置 `max_turns`、`TERMINATE` 关键词等终止条件，避免对话无限循环
- [ ] 我理解群聊模式中消息共享机制：所有 Agent 看到相同的对话历史
- [ ] 我知道群聊的三个常见坑：Token 爆炸、主持人选错发言人、Agent 抢麦
- [ ] 我能继承 `AssistantAgent` 创建带自定义逻辑的 Agent（如敏感词过滤）
- [ ] 我能基于 `RoutedAgent`（Core API）创建纯逻辑驱动的自定义 Agent
- [ ] 我知道自定义 Agent 的三个常见坑：忘记调用 super().__init__()、混淆同步异步、逻辑过重
- [ ] 我理解 AutoGen 与其他框架（LangGraph、CrewAI）的差异：AutoGen 是"对话驱动"，LangGraph 是"图编排"

---

## 📚 延伸阅读

- **AutoGen 官方文档**：搜索 "AutoGen AgentChat Quickstart" 获取最新的入门教程和 API 文档
- **Core API 进阶**：搜索 "AutoGen Core API tutorial" 了解 Topic 发布/订阅模型和高级消息路由
- **MAF（Microsoft Agent Framework）**：搜索 "Microsoft Agent Framework migration from AutoGen" 了解 AutoGen → MAF 的迁移路径
- **框架对比**：搜索 "AutoGen vs LangGraph vs CrewAI 2025" 了解不同多 Agent 框架的横向对比和选型指南
- **过时知识**：旧版 `pyautogen` 使用同步 API（`initiate_chat`），搜索 "pyautogen migration guide to autogen-agentchat" 了解迁移方法
- **实战方向**：用 AutoGen 构建一个 AI 代码审查团队；用 AutoGen GroupChat 构建一个客服质量监控系统
- **相关知识点**：LangChain 与 LangGraph Agent 开发（10-LangChain与LangGraph-Agent开发.md）
