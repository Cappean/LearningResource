# LangChain 与 LangGraph Agent 开发（Agent Development with LangChain & LangGraph）

> 📌 **适用版本**：Python 3.10+，LangChain ≥ 0.3.0，LangGraph ≥ 0.2.0（推荐 LangGraph 1.0+），支持 OpenAI / Anthropic / 国产大模型
> 📖 **前置要求**：建议先掌握 Prompt Engineering 进阶、大模型 API 调用、Python 异步编程基础。若不确定概念可先看 03-Prompt-Engineering进阶.md

---

LangChain 和 LangGraph 是目前最主流的 AI Agent 开发框架。LangChain 提供了 Agent 的"零部件"——工具定义、Prompt 模板、模型绑定；LangGraph 提供了 Agent 的"骨架"——用有向图（Directed Graph）编排多步骤、多分支的复杂工作流。这两者通常配合使用：用 LangChain 定义组件，用 LangGraph 编排流程。

本文件聚焦两个核心主题：LangChain Agent（如何创建能自主调用工具的 Agent）和 LangGraph（如何用图结构构建生产级 Agent 工作流）。

---

## 一、LangChain Agent

### 💡 为什么需要 LangChain Agent？

假设你开发了一个客服机器人，用户问"我的订单 ORD-123 到哪了？"。普通 Chain（链式调用）只能按固定流程走——先查数据库、再调用 LLM 生成回复。但如果用户说"帮我退款"，Chain 就傻眼了——它不知道怎么"决定"该调用哪个工具。Agent 的核心能力是**动态决策**：根据当前上下文，自主选择下一步操作——是查数据库、调 API、还是直接回答。

直接裸调 LLM API 也能做 Agent，但需要自己写大量样板代码（Boilerplate）：解析工具调用、管理对话历史、处理重试、格式化 Prompt。LangChain Agent 把这些抽象为可复用的组件，让你专注于业务逻辑而非重复造轮子。

### 怎么用

**第一层：用 `create_tool_calling_agent` 创建最简 Agent**

这是目前 LangChain 推荐的创建 Agent 方式，底层利用模型的 Function Calling（函数调用）能力。

```python
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool

# 步骤 1：初始化 LLM（支持 Function Calling 的模型）
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# 步骤 2：用 @tool 装饰器定义工具
@tool
def get_order_status(order_id: str) -> str:
    """查询订单状态。参数 order_id 是订单编号。"""  # 描述会被模型读取，所以必须写清楚
    # 模拟数据库查询
    orders = {
        "ORD-123": "已发货，预计 3 天后送达",
        "ORD-456": "正在打包，预计 1 天后发货",
    }
    return orders.get(order_id, "未找到该订单")

@tool
def calculate_refund(amount: float, days_since_purchase: int) -> str:
    """计算退款金额。amount 是订单金额，days_since_purchase 是购买后天数。"""
    if days_since_purchase <= 7:
        refund = amount  # 7 天内全额退款
    elif days_since_purchase <= 15:
        refund = amount * 0.8  # 15 天内退 80%
    else:
        refund = 0  # 超过 15 天不退款
    return f"退款金额为 {refund:.2f} 元"

tools = [get_order_status, calculate_refund]

# 步骤 3：定义 Prompt 模板（{agent_scratchpad} 是 Agent 的内部工作区，必须保留）
prompt = ChatPromptTemplate.from_messages([
    ("system", "你是一个专业的电商客服助手。用中文回复，语气友好。"),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),  # Agent 的"草稿纸"，记录思考过程
])

# 步骤 4：创建 Agent 和执行器
agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,           # 打印 Agent 的思考和执行过程（调试时开启）
    handle_parsing_errors=True,  # 解析出错时自动重试
    max_iterations=5,       # 防止无限循环
)

# 步骤 5：运行 Agent
result = agent_executor.invoke({"input": "我的订单 ORD-123 发货了吗？"})
print(result["output"])
# 预期输出：您的订单 ORD-123 已发货，预计 3 天后送达！如有其他问题请随时联系我。
```

**第二层：用 `create_react_agent` 实现可观测的推理过程**

ReAct（Reasoning + Acting，推理加行动）是 Agent 的经典范式：模型先思考（Thought）→ 决定行动（Action）→ 观察结果（Observation）→ 再思考，循环直到得出最终答案。`create_tool_calling_agent` 的推理过程是隐式的，如果你需要看到 Agent 完整思考链，用 ReAct 方式。

> ⚠️ **知识说明**：`create_react_agent` 在 LangChain 0.3+ 中已从 `langchain.agents` 移动到 `langgraph.prebuilt`。旧的 `langchain.agents.create_react_agent` 使用传统的 ReAct Prompt 模板（需要手动从 Hub 拉取），而新的 `langgraph.prebuilt.create_react_agent` 底层就是 LangGraph，提供了更完整的工具循环和状态管理。旧版仍可使用但建议迁移到新版。

```python
# 新版 ReAct Agent（推荐）：底层基于 LangGraph
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

# MemorySaver 提供短期状态持久化（内存中，重启失效）
memory = MemorySaver()

# 一行创建 ReAct Agent：model + tools + checkpointer
react_agent = create_react_agent(
    model=llm,
    tools=tools,
    checkpointer=memory,  # 可省略，但加上后支持多轮对话
)

# 用 config 区分不同会话（thread_id 相当于 session ID）
config = {"configurable": {"thread_id": "user-session-1"}}

# 第一次交互
response = react_agent.invoke(
    {"messages": [{"role": "user", "content": "查一下订单 ORD-456 的状态"}]},
    config=config
)
print(response["messages"][-1].content)
# 预期输出：您的订单 ORD-456 正在打包，预计 1 天后发货。

# 第二次交互（Agent 记住上下文，能理解"这个订单"指 ORD-456）
response = react_agent.invoke(
    {"messages": [{"role": "user", "content": "这个订单多少钱？我能退款吗？"}]},
    config=config
)
print(response["messages"][-1].content)
# 预期输出：Agent 会尝试调用 calculate_refund 工具来回答退款问题
```

### 试一试：构建一个具备多工具的智能客服 Agent

```python
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
import datetime

# 初始化 LLM（temperature=0 让决策更稳定）
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# --- 定义三个工具，覆盖客服常见场景 ---

@tool
def search_knowledge_base(query: str) -> str:
    """搜索客服知识库。用于回答产品说明、使用教程、政策类问题。
    参数 query 是搜索关键词。"""
    # 模拟知识库数据
    kb = {
        "退换": "7 天内无理由退货，15 天内质量问题可换货。退货需保留原包装和发票。",
        "发货": "下单后 24 小时内发货，默认发顺丰快递。全国 1-3 天送达。",
        "保修": "电子产品享有一年免费保修，凭订单号即可申请。",
        "支付": "支持微信支付、支付宝、银行卡转账。支持分期付款（3/6/12 期）。",
    }
    # 简单关键词匹配（生产环境应用向量检索）
    for key, value in kb.items():
        if key in query:
            return value
    return f"未找到与'{query}'相关的信息，建议转人工客服。"

@tool
def check_inventory(product_name: str) -> str:
    """查询商品库存。参数 product_name 是商品名称。"""
    inventory = {
        "iPhone 15": "有货，库存 156 台",
        "AirPods Pro": "有货，库存 423 个",
        "MacBook Pro": "暂时缺货，预计 5 天后到货",
    }
    return inventory.get(product_name, f"未找到商品'{product_name}'，请确认名称是否正确。")

@tool
def create_ticket(user_name: str, issue: str, priority: str = "普通") -> str:
    """创建工单（用于需要人工处理的问题）。参数 user_name 是客户姓名，issue 是问题描述，priority 可选'普通'或'加急'。"""
    # 模拟工单创建
    ticket_id = f"TK-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
    return f"工单已创建。工单号：{ticket_id}，客户：{user_name}，问题：{issue}，优先级：{priority}。预计 2 小时内回复。"

# 组装 Agent
tools = [search_knowledge_base, check_inventory, create_ticket]
memory = MemorySaver()

agent = create_react_agent(
    model=llm,
    tools=tools,
    checkpointer=memory,
)

# --- 多轮对话测试 ---
config = {"configurable": {"thread_id": "demo-thread"}}

# 场景：用户先问产品信息，再查库存，最后反馈问题
conversation = [
    "iPhone 15 支持分期付款吗？",
    "那有货吗？我现在就下单。",
    "我收到了但是屏幕有个坏点，帮我处理一下。"
]

for msg in conversation:
    response = agent.invoke(
        {"messages": [{"role": "user", "content": msg}]},
        config=config
    )
    # 只打印最后一条 AI 回复
    print(f"用户：{msg}")
    print(f"客服：{response['messages'][-1].content}")
    print("---")
# 预期输出：
# 用户：iPhone 15 支持分期付款吗？
# 客服：根据支付政策，支持微信支付、支付宝、银行卡及分3/6/12期。（Agent 调用了 search_knowledge_base，关键词"支付"）
# ---
# 用户：那有货吗？我现在就下单。
# 客服：iPhone 15 有货，库存 156 台，可以下单。（Agent 调用了 check_inventory）
# ---
# 用户：我收到了但是屏幕有个坏点，帮我处理一下。
# 客服：工单已创建。工单号：TK-2024...（Agent 调用了 create_ticket，priority 可能自动设为"加急"）
# ---
```

### ⚠️ 常见坑

- **坑 1：工具描述（docstring）写得太模糊**
  — 原因：模型的 Function Calling 依赖工具描述来理解"什么时候该调用这个工具"。写个"返回订单信息"的描述，模型不知道什么情况该用它。
  — 正确做法：工具描述要写明"用途 + 参数说明 + 适用场景"。例如不是写"查询信息"，而是写"查询客户的订单物流状态。参数 order_id 是 3 位订单编号。适用于用户问'我的订单到哪里了'这类查询。"

- **坑 2：工具太多导致模型选错**
  — 原因：当 Agent 有 10+ 个工具时，模型在决策时容易混淆功能相近的工具（如 `search_web` vs `search_db`）。
  — 正确做法：控制每个 Agent 的工具数量在 3-7 个。如果需要更多工具，用路由（Router）模式：先由一个分类 Agent 决定走哪条"工具管道"，再由专业 Agent 处理。或者给工具描述加明确的区分词。

- **坑 3：`handle_parsing_errors=True` 掩盖了真正的问题**
  — 原因：开启此参数后，模型输出格式错误时 AgentExecutor 会静默重试，开发者可能看不到底层问题。反复重试还可能耗尽 Token。
  — 正确做法：开发阶段先关闭 `handle_parsing_errors`，观察真实错误率。如果错误率 < 5% 再开启。同时设置 `max_iterations` 限制重试次数，避免无限循环消耗费用。

### 进阶说明

**`create_react_agent` vs `create_tool_calling_agent` 选型**：如果模型支持 Function Calling（GPT-4、Claude 3.5+ 等），用 `create_react_agent`（LangGraph 版）——推理过程透明、天然支持多轮、已内置重试循环。`create_tool_calling_agent` 适合需要完全自定义执行循环的场景。

**工具设计的安全边界**：Agent 会"自主"决定调用哪个工具，所以工具实现必须有输入校验和访问控制。不要在工具内部直接执行删除数据、转账等不可逆操作——先返回确认信息，等用户二次确认后再执行。

📖 **知识扩展**：除了 `@tool` 装饰器，LangChain 还支持用 `StructuredTool.from_function()` 创建带多参数校验的工具，以及用 Pydantic BaseModel 定义复杂的工具输入 Schema。此外，LangChain 内置了 `TavilySearch`、`Wikipedia` 等现成工具，可通过 `pip install langchain-community` 使用。

---

## 二、LangGraph

### 💡 为什么需要 LangGraph？

LangChain Agent 的问题是"扁平"——Agent 拿到问题 → 调工具 → 回答，流程是线性的。但真实复杂场景需要分支逻辑、循环、并行执行、人工审批节点。例如一个文档审核 Agent：检索 → 判断相关性 → 相关则生成摘要 → 不相关则重写查询重新检索 → 生成后人工审核 → 通过则发布。这是一个有环、有条件分支的图（Graph）而非直线。

LangGraph 的核心思想是**用有向图建模 Agent 工作流**：每个"节点"（Node）是一个处理步骤，每条"边"（Edge）决定下一步走哪里。图状态（State）在节点间流转、累积、更新。配合 Checkpointer（检查点机制）还能实现断点恢复和人工介入（Human-in-the-Loop）。

### 怎么用

**第一层：最简 Graph — 问答 + 工具调用循环**

```python
from typing import TypedDict, Annotated
import operator
from langgraph.graph import StateGraph, START, END
from langgraph.graph import add_messages
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage

# 步骤 1：定义 State（整个 Graph 的"共享内存"）
class AgentState(TypedDict):
    """Agent 的状态：所有节点读写同一个 state 对象"""
    messages: Annotated[list, add_messages]  # Annotated + add_messages = 新消息追加而非替换

# 步骤 2：准备模型和工具
llm = ChatOpenAI(model="gpt-4o", temperature=0)

@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气"""
    weather_data = {"北京": "晴，25°C", "上海": "多云，28°C", "深圳": "阵雨，30°C"}
    return weather_data.get(city, f"未找到 {city} 的天气数据")

tools = [get_weather]
tools_by_name = {t.name: t for t in tools}  # 按名称索引，方便快速查找
llm_with_tools = llm.bind_tools(tools)       # 把工具"绑定"到模型上

# 步骤 3：定义节点函数（每个节点是一个 Python 函数，接收 state 返回部分 state）

def call_llm(state: AgentState):
    """节点 1：调用 LLM，让它决定是否需要工具"""
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}  # 返回的 dict 会合并到主 state

def execute_tools(state: AgentState):
    """节点 2：执行 LLM 要求的工具调用"""
    last_message = state["messages"][-1]
    tool_results = []
    for tool_call in last_message.tool_calls:
        tool = tools_by_name[tool_call["name"]]
        result = tool.invoke(tool_call["args"])
        # ToolMessage 告诉 LLM "这是工具执行结果"
        tool_results.append({"role": "tool", "tool_call_id": tool_call["id"], "content": result})
    return {"messages": tool_results}

# 步骤 4：定义路由逻辑（条件边）
def should_continue(state: AgentState) -> str:
    """判断 LLM 输出中是否有工具调用请求"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"  # 有工具调用 → 去工具执行节点
    return END           # 无工具调用 → 结束

# 步骤 5：构建 Graph
graph = StateGraph(AgentState)

# 添加节点
graph.add_node("llm", call_llm)
graph.add_node("tools", execute_tools)

# 添加边
graph.add_edge(START, "llm")                    # 入口 → LLM
graph.add_conditional_edges("llm", should_continue, {  # LLM → 根据条件分支
    "tools": "tools",
    END: END,
})
graph.add_edge("tools", "llm")                  # 工具执行完后 → 回到 LLM（形成循环）

# 编译
app = graph.compile()

# 步骤 6：运行
result = app.invoke({"messages": [HumanMessage(content="北京今天天气怎么样？")]})
print(result["messages"][-1].content)
# 预期输出：北京今天天气晴朗，气温 25°C。（Agent 自动调用了 get_weather 工具）
```

**第二层：带持久化（Checkpointing）— 支持断点恢复和多轮对话**

```python
from langgraph.checkpoint.memory import MemorySaver

# MemorySaver 将 state 保存在内存中（重启丢失）
# 生产环境建议用 SqliteSaver 或 PostgresSaver
checkpointer = MemorySaver()

# 编译时传入 checkpointer
app_with_memory = graph.compile(checkpointer=checkpointer)

# 每个会话用一个唯一的 thread_id
config = {"configurable": {"thread_id": "weather-chat-1"}}

# 第一次调用
result = app_with_memory.invoke(
    {"messages": [HumanMessage(content="深圳天气怎么样？")]},
    config=config
)
print(result["messages"][-1].content)
# 预期输出：深圳今天阵雨，气温 30°C。

# 第二次调用（同一 thread_id）：Agent 记住上一轮说的城市
result = app_with_memory.invoke(
    {"messages": [HumanMessage(content="那上海呢？")]},
    config=config
)
print(result["messages"][-1].content)
# 预期输出：上海今天多云，气温 28°C。Agent 理解了"那...呢"指的是天气查询。
```

**第三层：人工介入（Human-in-the-Loop）— 关键操作前暂停等待审批**

```python
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt  # LangGraph 0.2+ 的新 API

# --- 模拟一个需要人工审批的文档发布流程 ---

def write_document(state: dict):
    """节点：AI 生成文档内容"""
    content = llm.invoke([
        {"role": "system", "content": "你写一段 100 字的公司声明。"},
        {"role": "user", "content": state.get("topic", "新产品发布")}
    ])
    return {"draft": content.content}

def human_review(state: dict):
    """节点：人工审核——调用 interrupt() 会暂停 Graph 执行"""
    print(f"\n📄 草稿内容：\n{state['draft'][:200]}...")
    # interrupt() 暂停执行，等待外部输入
    feedback = interrupt("请审核以上草稿，输入'通过'或修改意见：")
    return {"review_feedback": feedback}

def finalize_or_revise(state: dict):
    """节点：根据审批结果决定发布还是修改"""
    if state["review_feedback"] == "通过":
        return {"status": "已发布 ✅"}
    else:
        # 根据反馈重新生成
        revised = llm.invoke([
            {"role": "system", "content": "你根据反馈修改文档。"},
            {"role": "user", "content": f"原文：{state['draft']}\n修改意见：{state['review_feedback']}"}
        ])
        return {"draft": revised.content, "status": "已修改，待重新审核"}

# 构建 Graph
review_graph = StateGraph(dict)
review_graph.add_node("write", write_document)
review_graph.add_node("review", human_review)
review_graph.add_node("decide", finalize_or_revise)

review_graph.add_edge(START, "write")
review_graph.add_edge("write", "review")
review_graph.add_conditional_edges(
    "decide",
    lambda s: "review" if s["status"] != "已发布 ✅" else END,
    {"review": "review", END: END}
)
review_graph.add_edge("review", "decide")

# 编译（必须带 checkpointer，因为 interrupt 依赖它保存状态）
app_human = review_graph.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["review"]  # 在 review 节点前自动暂停
)

config = {"configurable": {"thread_id": "doc-review-1"}}

# 首次运行：走到 review 节点时暂停
state = app_human.invoke(
    {"topic": "公司新 AI 产品发布"},
    config=config
)
print(f"当前状态：{state.get('status', '等待审批')}")
# 预期输出：当前状态：等待审批
# 注：interrupt() 的反馈需要在外部通过 app_human.update_state() 传入
# 后续可以用 app_human.invoke(None, config) 继续执行
```

### 试一试：构建一个 RAG 质量自检 Agent（多节点 + 重试循环）

下面是一个更复杂的例子，模拟 RAG（检索增强生成）系统中自动质量检查的闭环——检索出问题就重写查询重新检索，直到答案质量达标。

```python
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.graph import add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage

llm = ChatOpenAI(model="gpt-4o", temperature=0)

# --- 定义 State ---
class RAGState(TypedDict):
    """RAG 自检系统的状态"""
    question: str          # 用户原始问题
    query: str             # 当前检索查询（可能被重写）
    documents: list[str]   # 检索到的文档列表
    answer: str            # 生成的答案
    is_relevant: bool      # 文档是否相关
    is_hallucination: bool # 答案是否存在幻觉
    retry_count: int       # 重试次数


# --- 定义节点函数 ---

def retrieve(state: RAGState):
    """模拟检索：用当前 query 搜索文档"""
    query = state.get("query", state["question"])
    # 模拟文档库
    fake_docs = {
        "Python": ["Python 3.12 支持更快的异常处理", "Python 的 GIL 在 3.13 中可禁用"],
        "LangGraph": ["LangGraph 1.0 于 2024 年发布", "支持 StateGraph、Subgraph、Checkpoint"],
        "default": ["这是默认文档，不包含具体信息"]
    }
    docs = fake_docs.get(query, fake_docs["default"])
    print(f"  检索 '{query}' → 找到 {len(docs)} 条文档")
    return {"documents": docs, "retry_count": state.get("retry_count", 0)}

def grade_documents(state: RAGState):
    """评估文档相关性：使用 LLM 判断"""
    prompt = f"""问题：{state['question']}
检索到的文档：
{chr(10).join(f'- {d}' for d in state['documents'])}

请判断这些文档是否与问题相关。回答'相关'或'不相关'。"""
    result = llm.invoke(prompt)
    is_relevant = "相关" in result.content
    print(f"  文档相关性评估：{'相关' if is_relevant else '不相关'}")
    return {"is_relevant": is_relevant}

def generate(state: RAGState):
    """基于文档生成答案"""
    prompt = f"""基于以下文档回答问题。
问题：{state['question']}
文档：
{chr(10).join(f'- {d}' for d in state['documents'])}
请简洁回答，不编造信息。"""
    result = llm.invoke(prompt)
    print(f"  生成答案：{result.content[:80]}...")
    return {"answer": result.content}

def check_hallucination(state: RAGState):
    """检查答案是否包含幻觉（超出文档范围的信息）"""
    prompt = f"""请判断以下答案是否完全基于给定文档，还是包含了文档中没有的信息。

文档内容：
{chr(10).join(f'- {d}' for d in state['documents'])}

答案内容：
{state['answer']}

如果答案完全基于文档，回答 YES。如果包含了文档外的信息，回答 NO。"""
    result = llm.invoke(prompt)
    is_hallucination = "NO" in result.content.upper()
    print(f"  幻觉检测：{'发现幻觉' if is_hallucination else '无幻觉'}")
    return {"is_hallucination": is_hallucination}

def rewrite_query(state: RAGState):
    """重写查询：让检索更精准"""
    retry_count = state.get("retry_count", 0) + 1
    prompt = f"""原始问题：{state['question']}
之前的查询：{state.get('query', state['question'])}
检索结果不理想（{'不相关' if not state.get('is_relevant', True) else '答案有幻觉'}）

请重新写一个更好的搜索查询词（3-5个词即可）。"""
    result = llm.invoke(prompt)
    new_query = result.content.strip()
    print(f"  重写查询 ({retry_count})：{new_query}")
    return {"query": new_query, "retry_count": retry_count}


# --- 定义路由逻辑 ---

def decide_next(state: RAGState) -> str:
    """根据质量检测结果决定下一步"""
    if state.get("retry_count", 0) >= 3:  # 重试上限
        print("  达到重试上限，强制结束")
        return END
    if not state.get("is_relevant", True):
        return "rewrite"  # 相关性不够，重写查询
    if state.get("is_hallucination", False):
        return "rewrite"  # 有幻觉，重写查询
    return END


# --- 构建 Graph ---

rag_graph = StateGraph(RAGState)

rag_graph.add_node("retrieve", retrieve)
rag_graph.add_node("grade", grade_documents)
rag_graph.add_node("generate", generate)
rag_graph.add_node("check", check_hallucination)
rag_graph.add_node("rewrite", rewrite_query)

rag_graph.add_edge(START, "retrieve")
rag_graph.add_edge("retrieve", "grade")
rag_graph.add_edge("grade", "generate")
rag_graph.add_edge("generate", "check")
rag_graph.add_conditional_edges("check", decide_next, {"rewrite": "rewrite", END: END})
rag_graph.add_edge("rewrite", "retrieve")  # 重写后回到检索，形成闭环

app = rag_graph.compile()

# --- 运行 ---
result = app.invoke({"question": "LangGraph 的最新版本有什么新功能？"})
print(f"\n=== 最终答案 ===\n{result['answer']}")
# 预期输出：
#   检索 'LangGraph 的最新版本有什么新功能？' → 找到 1 条文档
#   文档相关性评估：相关
#   生成答案：...
#   幻觉检测：无幻觉
# === 最终答案 ===
# LangGraph 1.0 于 2024 年发布，支持 StateGraph、Subgraph、Checkpoint 等功能。
```

### ⚠️ 常见坑

- **坑 1：State 中的列表字段直接用 `=` 赋值导致数据丢失**
  — 原因：如果不使用 `Annotated[list, add_messages]` 或 `operator.add`，每次节点返回的 `{"messages": [new_msg]}` 会**覆盖**而非**追加**到之前的消息列表。
  — 正确做法：需要用累加逻辑的字段必须用 `Annotated` 标注 reducer。LangGraph 内置了 `add_messages`（专门处理消息的追加、去重和 ID 管理）和 `operator.add`（简单列表追加）。

- **坑 2：忽略 `recursion_limit` 导致无限循环**
  — 原因：LangGraph 默认递归调用上限是 25 次。如果工具调用和 LLM 推理之间形成死循环（如工具返回格式始终无法被解析），Agent 会在 25 次后抛出 `GraphRecursionError`，但仍消耗大量 Token。
  — 正确做法：设置合理的 `recursion_limit`（如 `{"recursion_limit": 10}`），并在节点中手动计数（如上例的 `retry_count`），达到上限后走降级（degradation）路径。

- **坑 3：Checkpointer 选了 MemorySaver 但期望生产环境可用**
  — 原因：MemorySaver 把状态存在进程内存中，服务重启就全丢了。多轮对话 Agent 上线后用户发现"聊到一半失忆了"。
  — 正确做法：开发阶段用 MemorySaver 没问题，但生产环境必须用持久化实现。推荐 `SqliteSaver.from_conn_string("checkpoints.db")`（单机）或 `PostgresSaver`（分布式）。LangGraph 的 Checkpointer 接口统一，切换只需改一行代码。

### 进阶说明

**Subgraph（子图）模式**：复杂 Agent 可以用子图拆分为独立模块。例如一个"客服 Agent"包含"订单查询子图""退款处理子图""投诉升级子图"。每个子图有自己的 State，父图通过映射字段传递数据。使用 `graph.add_node("sub", subgraph.compile())` 嵌入子图。

**流式输出（Streaming）**：LangGraph 支持 `graph.stream(input, stream_mode="values")`，在每个节点执行完后推送当前 State，实现类似 ChatGPT 的逐段输出体验。`stream_mode` 可选 `"values"`（推送完整 State）或 `"updates"`（只推送增量变更）。

**Supervisor（监督者）多 Agent 模式**：用一个"监督者 Agent"作为路由器，根据当前 State 决定交给哪个专业 Agent（研究员、编码员、审核员）处理。这是 LangGraph 最经典的多 Agent 协作模式，核心是用 `add_conditional_edges` 实现动态路由。

**LangGraph vs 其他框架选型指南**：

| 框架 | 核心抽象 | 适合场景 |
|------|---------|----------|
| LangGraph | 有向图（StateGraph） | 多步骤、有分支、需持久化的复杂 Agent |
| CrewAI | 角色（Role）协作 | 简单多 Agent 任务分解，快速原型 |
| AutoGen | 对话驱动 | 多 Agent 对话、人机协作 |
| Dify/Coze | 可视化拖拽 | 非开发者、快速搭建 |

---

## ✅ 你已经学会了什么

- [ ] 我能用 `@tool` 装饰器定义工具，并写出清晰的工具描述让 LLM 正确调用
- [ ] 我能用 `create_tool_calling_agent` + `AgentExecutor` 创建最简 LangChain Agent
- [ ] 我能用 `langgraph.prebuilt.create_react_agent` 创建带多轮对话记忆的 ReAct Agent
- [ ] 我理解 `create_react_agent`（LangGraph 版）和 `create_tool_calling_agent`（LangChain 版）的区别和选型依据
- [ ] 我能在 LangGraph 中定义 State、添加节点、配置条件边、构建完整的 Agent 循环
- [ ] 我理解 `Annotated[list, add_messages]` 的作用——它确保消息追加而非覆盖
- [ ] 我能用 Checkpointer 实现状态持久化，支持断点恢复和多轮对话
- [ ] 我理解 Human-in-the-Loop 模式：用 `interrupt()` 暂停执行等待人工审批
- [ ] 我能构建带质量自检闭环的 RAG Agent（检索 → 评估 → 生成 → 幻觉检测 → 重写查询）
- [ ] 我知道 LangChain Agent 的三个常见坑：工具描述模糊、工具太多、`handle_parsing_errors` 滥用，并会避免它们
- [ ] 我知道 LangGraph 的三个常见坑：State 覆盖、递归无限循环、MemorySaver 不可用于生产，并会避免它们
- [ ] 我理解 LangGraph 与其他框架（CrewAI、AutoGen、Dify）的差异和适用场景

---

## 📚 延伸阅读

- **深入 LangChain Agent**：搜索 "LangChain Agent Custom Tool" 了解自定义工具的高级用法；搜索 "LangChain Tool Calling vs Structured Output" 了解两种模式的取舍
- **深入 LangGraph**：搜索 "LangGraph Multi-Agent Supervisor Pattern" 了解多 Agent 协作；搜索 "LangGraph Streaming" 了解流式输出实现
- **持久化方案**：搜索 "LangGraph PostgresSaver" 了解生产级状态持久化
- **过时知识了解**：搜索 "LangChain initialize_agent deprecated" 了解旧 API 为何被废弃，帮助你阅读旧代码和迁移项目
- **实战方向**：用 LangGraph 构建一个多 Agent 代码审查系统；用 LangGraph + RAG 构建一个企业级智能客服
- **相关知识点**：Prompt Engineering 进阶（03-Prompt-Engineering进阶.md）、大模型 API 调用（参考对应文件）
