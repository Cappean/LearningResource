# Agent 编排与工作流设计（Agent Orchestration & Workflow Design）

> 📌 **适用版本**：Python 3.10+, LangGraph ≥ 0.2（推荐 0.3+）
> 📖 **前置要求**：建议先掌握 Agent 架构模式（见 06-Agent架构模式.md），了解 LangGraph 基本概念（StateGraph / Node / Edge）

---

单个 LLM 调用只能完成一步推理。真实项目中的 Agent 需要"先查数据库→根据结果决定下一步→如果出错则重试→最终汇总输出"。把这些步骤串起来的，就是工作流（Workflow）。本文件以 LangGraph 为主线，逐一展开四个核心编排能力：**工作流设计**、**条件分支**、**循环和迭代**、**错误处理和重试**。

---

## 1. 工作流设计（Workflow Design）

> 💡 **为什么需要工作流设计？**

假设你要做一个发票处理 Agent：第一步用 OCR 识别发票图片，第二步提取金额和日期，第三步校验数据合法性，第四步录入财务系统。四步各有依赖（校验必须在提取之后），且每一步都可能失败需要不同的补救措施。如果不用工作流框架，你得写一堆 `if-else` + `try-catch` 嵌套来管理状态和流程——当步骤增加到 10 步时，代码变成意大利面。工作流设计（Workflow Design）就是用一个有向图（Directed Graph）来描述"先做什么、再做什么、什么情况下跳转到哪里"，让流程可视化、可测试、可维护。

### 怎么用

LangGraph 的工作流设计基于三个核心概念：

**① 状态（State）** — 一个可以在节点间传递的共享字典。通常用 `TypedDict` 定义字段，例如 `{"messages": list, "step_count": int}`。每个节点读取 State、返回部分更新的值，LangGraph 自动合并。

**② 节点（Node）** — 一个 Python 函数，接收 State 返回部分 State 更新。比如 `extract_text()` 节点读 State 里的图片路径，写入 `extracted_text` 字段。

**③ 边（Edge）** — 定义节点间的执行顺序。普通边（Normal Edge）是"A 执行完一定走 B"；条件边（Conditional Edge）是根据 State 动态决定走向。

最简单的线性工作流只有三步：`add_node` 注册节点 → `add_edge` 连成线 → `compile()` 编译。

### 试一试

```python
# 工作流设计演示：最简单的三节点线性流水线
# pip install langgraph

from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# ---------- 定义共享状态 ----------
class WorkflowState(TypedDict):
    raw_text: str      # 原始输入文本
    clean_text: str    # 清洗后的文本
    summary: str       # 摘要结果

# ---------- 节点函数 ----------
def clean_node(state: WorkflowState):
    # 清洗文本：去掉多余空格和换行
    raw = state["raw_text"]
    cleaned = raw.replace("\n", " ").strip()  # 统一换行为空格
    return {"clean_text": cleaned}  # 返回值自动合并到 State

def summarize_node(state: WorkflowState):
    # 模拟摘要生成（实际项目中调用 LLM）
    text = state["clean_text"]
    summary = text[:50] + "..." if len(text) > 50 else text  # 截取前50字
    return {"summary": summary}

def format_node(state: WorkflowState):
    # 格式化最终输出
    return {"summary": f"📝 {state['summary']}"}

# ---------- 构建图 ----------
builder = StateGraph(WorkflowState)  # 创建图，指定状态类型
builder.add_node("clean", clean_node)  # 注册节点：清洗
builder.add_node("summarize", summarize_node)  # 注册节点：摘要
builder.add_node("format", format_node)  # 注册节点：格式化

builder.add_edge(START, "clean")  # 入口 → 清洗
builder.add_edge("clean", "summarize")  # 清洗 → 摘要
builder.add_edge("summarize", "format")  # 摘要 → 格式化
builder.add_edge("format", END)  # 格式化 → 结束

app = builder.compile()  # 编译图

# ---------- 运行 ----------
result = app.invoke({"raw_text": "这是一段用于测试工作流的示例文本，包含多行\n内容需要处理。"})
print("清洗后:", result["clean_text"])
print("摘要:", result["summary"])
# 预期输出：
# 清洗后: 这是一段用于测试工作流的示例文本，包含多行 内容需要处理。
# 摘要: 📝 这是一段用于测试工作流的示例文本，包含多行 内容需要处理。...
```

### 常见坑

- **坑 1：节点间直接修改变量而不走 State** — 新手容易在节点内部用全局变量传递数据，绕过了 State 机制，导致图编译后无法追踪数据流向。正确做法：所有数据传递都通过 State 的 return 字典完成。
- **坑 2：State 字段没有给默认值** — 第一个节点尝试读取 `state["clean_text"]` 但 State 中没有这个字段且未设默认值，LangGraph 直接报错。正确做法：在 TypedDict 中给每个字段设默认值，或确保上游节点一定会写入。
- **坑 3：把业务逻辑全塞进一个节点** — "反正都可以在一个节点函数里做完，干嘛拆成三个？"结果：出问题时无法定位是哪个环节出错，也无法单独重试某个步骤。正确做法：每个节点（Node）只做一件明确的事（"单一职责"），用图结构表达业务流程。

### 📖 知识扩展：并行执行（Fan-out / Fan-in）

LangGraph 支持让多个无依赖的节点同时运行。当 `add_edge(START, "node_a")` 和 `add_edge(START, "node_b")` 同时存在时，两个节点并行执行，LangGraph 在两者都完成后才会进入下一个节点。这适合"同时查数据库、查天气、查新闻"等无依赖任务。注意：并行节点的状态更新如果写入同一字段，LangGraph 会用 reducer 合并（默认覆盖），需要自定义 reducer 避免冲突。

---

## 2. 条件分支（Conditional Branching）

> 💡 **为什么需要条件分支？**

线性工作流假设每个步骤都按计划执行——现实中不可能。用户说"帮我退个货"和"为什么我的货还没到"，处理路径完全不同：退货走退货流程节点，查物流走物流查询节点。条件分支（Conditional Branching）让 Agent 根据运行时的状态动态选择下一个节点，就像程序中的 `if-else` 语句。

典型场景：一个客服 Agent，先做意图识别（"退货"、"查物流"、"投诉"），根据识别结果跳转到不同的处理节点。如果所有用户请求都走同一条流水线，要么处理逻辑膨胀成一个巨大的 if-elif 嵌套，要么每次调用都要经过无关节点浪费 token。

### 怎么用

LangGraph 的条件分支通过 `add_conditional_edges` 实现，核心是一个"路由函数（Router Function）"：

**Step 1：定义路由函数。** 签名 `def router(state: State) -> str`，接收当前 State，返回一个字符串表示下一个节点名。这是纯 Python 函数，可以包含任意逻辑。

**Step 2：注册条件边。** `builder.add_conditional_edges("源节点", router, {"返回值1": "目标节点1", "返回值2": "目标节点2"})`。第三个参数是映射表，把路由函数返回值映射到实际节点名。

**Step 3：处理默认/其他情况。** 映射表中没有匹配的返回值时，LangGraph 会报错。建议在路由函数末尾加 `return "fallback"` 兜底。

### 试一试

```python
# 条件分支演示：根据用户意图路由到不同处理节点
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# ---------- 状态定义 ----------
class BranchState(TypedDict):
    user_query: str    # 用户输入
    intent: str        # 识别出的意图
    response: str      # 处理结果

# ---------- 意图识别节点 ----------
def classify_intent(state: BranchState):
    query = state["user_query"]
    # 简单关键词匹配（实际项目用 LLM 做意图分类）
    if "退货" in query:
        intent = "refund"  # 退货意图
    elif "物流" in query or "快递" in query:
        intent = "logistics"  # 物流查询意图
    elif "投诉" in query:
        intent = "complaint"  # 投诉意图
    else:
        intent = "general"  # 通用问答
    return {"intent": intent}

# ---------- 各处理节点 ----------
def handle_refund(state: BranchState):
    return {"response": "已为您创建退货申请单，请保持商品完好并在7天内寄回。"}

def handle_logistics(state: BranchState):
    return {"response": "您的包裹正在运输中，预计明天到达。快递单号：SF1234567890。"}

def handle_complaint(state: BranchState):
    return {"response": "您的投诉已记录，客服将在2小时内与您联系。"}

def handle_general(state: BranchState):
    return {"response": "您好！请问有什么可以帮助您的？"}

# ---------- 路由函数 ----------
def route_by_intent(state: BranchState) -> str:
    intent = state["intent"]
    # 路由函数返回意图对应的处理分支名
    return intent  # "refund" / "logistics" / "complaint" / "general"

# ---------- 构建条件分支图 ----------
builder = StateGraph(BranchState)
builder.add_node("classify", classify_intent)  # 意图识别
builder.add_node("refund", handle_refund)  # 退货处理
builder.add_node("logistics", handle_logistics)  # 物流处理
builder.add_node("complaint", handle_complaint)  # 投诉处理
builder.add_node("general", handle_general)  # 通用处理

builder.add_edge(START, "classify")  # 入口 → 意图识别

# 条件边：从 classify 出发，根据 route_by_intent 的结果分流
builder.add_conditional_edges(
    "classify",  # 源节点
    route_by_intent,  # 路由函数
    {
        "refund": "refund",       # 退货 → 退货节点
        "logistics": "logistics", # 物流 → 物流节点
        "complaint": "complaint", # 投诉 → 投诉节点
        "general": "general",     # 其他 → 通用节点
    }
)

# 所有处理节点结束后都到 END
builder.add_edge("refund", END)
builder.add_edge("logistics", END)
builder.add_edge("complaint", END)
builder.add_edge("general", END)

app = builder.compile()

# ---------- 测试三种意图 ----------
for query in ["我要退货", "查一下物流", "你们服务太差了我要投诉"]:
    result = app.invoke({"user_query": query})
    print(f"查询: {query}")
    print(f"意图: {result['intent']} → 回复: {result['response']}\n")
# 预期输出：
# 查询: 我要退货
# 意图: refund → 回复: 已为您创建退货申请单...
#
# 查询: 查一下物流
# 意图: logistics → 回复: 您的包裹正在运输中...
#
# 查询: 你们服务太差了我要投诉
# 意图: complaint → 回复: 您的投诉已记录...
```

### 常见坑

- **坑 1：路由函数返回值不在映射表中** — 路由函数返回了 `"unknown"` 但映射表里没有，LangGraph 抛出异常。正确做法：映射表里加 `"unknown": "general_fallback"` 或路由函数内加兜底 return。
- **坑 2：路由函数依赖 LLM 输出但不做格式校验** — LLM 多返了个空格或标点（比如 `"refund\n"` 而非 `"refund"`），路由匹配失败。正确做法：对 LLM 输出做 `.strip().lower()` 清洗后再路由。
- **坑 3：条件分支太深迷失追踪** — 连续 5 层 `add_conditional_edges` 嵌套，出问题时根本不知道哪个路由判断错了。正确做法：给每个条件分支起清晰的节点名（如 `route_by_intent`、`route_by_quality`），在日志中打印每次路由决策。

---

## 3. 循环和迭代（Loops & Iteration）

> 💡 **为什么需要循环和迭代？**

Agent 需要不断"尝试-检查-修正"直到满意。ReAct 模式本质上就是一个循环——思考→行动→观察→再思考。代码生成 Agent 写完代码后编译运行，如果失败则根据报错信息重新生成——这也是一种循环。没有循环机制，所有 Agent 都只能"一次性"执行，无法从错误中学习或逐步逼近正确结果。

### 怎么用

LangGraph 中实现循环有三种方式：

**① 回边循环（Back Edge Loop）** — 最直接的方式。从节点 B 引一条边回到节点 A，`add_edge("B", "A")` 就形成循环。需要配合 State 中的计数器防止死循环。

**② 条件边循环（Conditional Loop）** — 用 `add_conditional_edges` 实现。路由函数根据 State 中的检查结果决定"返回到上一步"还是"继续往下"。

**③ Send 并行迭代（Map-Reduce）** — `Send` API 允许为列表中的每一项动态创建并行执行分支。例如"为 10 篇论文各写一段摘要"，10 个任务同时跑、最后汇总。适合无依赖的批量处理。

### 试一试

```python
# 循环和迭代演示：代码生成 → 测试 → 通过则结束，失败则循环修正
from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END

# ---------- 状态定义 ----------
class LoopState(TypedDict):
    task: str       # 编程任务描述
    code: str       # 当前代码
    test_result: str  # 测试结果
    retry_count: int  # 重试计数 —— 防止死循环的关键

# ---------- 节点函数 ----------
def generate_code(state: LoopState):
    # 模拟代码生成：第1次生成有bug的代码，第2次修正
    attempt = state["retry_count"]
    if attempt == 0:
        code = "def add(a, b):\n    return a - b  # Bug: 应该是 a + b"  # 故意写错
    else:
        code = "def add(a, b):\n    return a + b  # 已修正"  # 根据反馈修正
    return {"code": code}

def test_code(state: LoopState):
    # 模拟测试：执行代码并检查结果
    code = state["code"]
    if "a - b" in code:  # 有bug
        return {"test_result": "FAIL: 加法函数返回了减法结果", "retry_count": state["retry_count"] + 1}
    else:  # 正确
        return {"test_result": "PASS: 测试通过"}

def report_success(state: LoopState):
    # 成功报告节点
    return {"test_result": f"SUCCESS: 第{state['retry_count']}次重试后通过"}

# ---------- 路由函数：决定是否循环 ----------
def should_retry(state: LoopState) -> str:
    if state["test_result"] == "PASS: 测试通过":
        return "success"          # 通过 → 结束
    elif state["retry_count"] < 3:  # 未超过最大重试次数
        return "retry"             # 失败 → 循环回去
    else:
        return "fail"              # 超过上限 → 失败退出

# ---------- 构建循环图 ----------
builder = StateGraph(LoopState)
builder.add_node("generate", generate_code)
builder.add_node("test", test_code)
builder.add_node("report", report_success)

builder.add_edge(START, "generate")  # 入口 → 生成
builder.add_edge("generate", "test")  # 生成 → 测试

# 条件边：测试后决定走哪条路（核心循环逻辑）
builder.add_conditional_edges(
    "test",
    should_retry,
    {
        "retry": "generate",  # ← 关键：回到 generate，形成循环
        "success": "report",
        "fail": END,
    }
)

builder.add_edge("report", END)
app = builder.compile()

# ---------- 运行 ----------
result = app.invoke({"task": "写一个加法函数", "code": "", "test_result": "", "retry_count": 0})
print(f"最终代码:\n{result['code']}")
print(f"结果: {result['test_result']}")
print(f"重试次数: {result['retry_count']}")
# 预期输出：
# 最终代码:
# def add(a, b):
#     return a + b  # 已修正
# 结果: SUCCESS: 第1次重试后通过
# 重试次数: 1
```

### 常见坑

- **坑 1：忘记加退出条件导致死循环** — 循环中某个路径没有正确通往 END，或路由函数在特定 State 下永远返回 `"retry"`。正确做法：State 中必须有计数器（如 `retry_count`），路由函数显式检查是否超限；编译时设 `recursion_limit` 兜底。
- **坑 2：循环中 State 膨胀** — 每次循环向 messages 列表追加新内容，10 轮后上下文爆炸。正确做法：对会增长的状态字段设 `max_size`（用 `add_messages` reducer 时指定），或定期用 LLM 做摘要压缩。
- **坑 3：用循环代替 Send 做并行** — 把 10 个独立任务写成 `for i in range(10)` 逐条执行，即使它们之间完全没有依赖，白白浪费总时间。正确做法：无依赖的批量任务用 `Send` API 并行执行。

### 📖 知识扩展：Send 并行迭代（Map-Reduce 模式）

`Send` 的用法：在条件边函数中返回 `[Send("node_name", {"key": item}) for item in items]`，LangGraph 会为每个 `Send` 创建一个独立的并行执行分支。所有分支执行完毕后自动汇聚到 `Send` 指定的下一个节点。适合场景：批量处理文档、并行调用多个 API、同时查询多个数据源。

---

## 4. 错误处理和重试（Error Handling & Retry）

> 💡 **为什么需要错误处理和重试？**

Agent 调外部 API 可能超时、数据库可能暂时不可用、LLM 可能返回无法解析的格式。没有错误处理，任何一个节点的异常都会导致整个工作流崩溃——用户看到的就是"抱歉，出错了"然后重头再来。错误处理和重试（Error Handling & Retry）让工作流在遇到可恢复错误时自动重试，遇到不可恢复错误时优雅降级，而不是整体崩溃。

典型场景：你的 Agent 每天凌晨自动生成数据日报，其中一步需要调用内部数据仓库 API。某天凌晨 API 正好在维护，如果工作流直接崩溃，用户第二天早上看不到日报。正确的做法是：重试 3 次（每次间隔递增），3 次后仍失败则跳过数据仓库步骤、用昨日缓存数据生成简化版日报，同时发通知给运维。

### 怎么用

LangGraph 提供三层错误处理：

**① 节点级重试（RetryPolicy）** — 最简单的方案。在 `add_node` 时指定 `retry_policy=RetryPolicy(max_attempts=3)`，节点函数抛出异常时自动重试。支持自定义重试条件（如只对网络错误重试，不对逻辑错误重试）。

**② Try-Catch 模式（自定义异常处理）** — 在节点函数内部用 `try-except` 捕获异常，根据异常类型返回不同的 State。这是最灵活的方式：你可以决定"这个错误是返回缓存、跳过该步骤、还是向上传播"。

**③ 回退节点（Fallback Node）** — 前两种方案都救不回来时，用条件边配合路由函数把流程导向一个"降级处理"节点。降级节点负责：① 记录错误日志；② 尝试用替代方案完成核心功能；③ 通知相关人员。

### 试一试

```python
# 错误处理和重试演示：API调用 → 失败重试 → 三次后降级
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy

# ---------- 状态定义 ----------
class ErrorState(TypedDict):
    request: str      # 请求内容
    api_result: str   # API 返回结果
    retry_count: int  # 重试计数
    fallback_used: bool  # 是否使用了降级方案

# ---------- 不稳定 API 模拟 ----------
call_count = 0  # 全局计数器，模拟 API 状态

def unstable_api_call(state: ErrorState):
    """模拟一个可能失败的 API 调用"""
    global call_count
    call_count += 1
    if call_count <= 2:  # 前两次调用失败
        raise ConnectionError(f"API 调用失败（第{call_count}次）—— 模拟网络超时")
    # 第三次成功
    return {"api_result": f"成功获取 '{state['request']}' 的数据"}

def fallback_node(state: ErrorState):
    """降级处理：使用缓存数据替代 API 返回"""
    return {
        "api_result": f"【降级】使用昨日缓存的数据替代 '{state['request']}' 的实时结果",
        "fallback_used": True
    }

def format_output(state: ErrorState):
    return {"api_result": f"输出: {state['api_result']}"}

# ---------- 路由函数 ----------
def route_after_api(state: ErrorState) -> str:
    # 检查 API 结果是否已获取
    if state.get("api_result") and "成功获取" in state["api_result"]:
        return "success"
    else:
        return "fallback"

# ---------- 构建带重试和降级的图 ----------
builder = StateGraph(ErrorState)

# 给 API 节点加重试策略：最多重试 3 次
builder.add_node(
    "api_call",
    unstable_api_call,
    retry_policy=RetryPolicy(max_attempts=3)  # 节点级自动重试
)
builder.add_node("fallback", fallback_node)  # 降级节点
builder.add_node("output", format_output)  # 输出节点

builder.add_edge(START, "api_call")  # 入口 → API 调用

# 条件边：API 成功后走输出，失败走降级
builder.add_conditional_edges(
    "api_call",
    route_after_api,
    {"success": "output", "fallback": "fallback"}
)

builder.add_edge("fallback", "output")  # 降级 → 输出
builder.add_edge("output", END)

app = builder.compile()

# ---------- 运行 ----------
result = app.invoke({
    "request": "今日销售额",
    "api_result": "",
    "retry_count": 0,
    "fallback_used": False
})
print(result["api_result"])
print(f"是否使用降级: {result['fallback_used']}")
# 预期输出：
# 输出: 成功获取 '今日销售额' 的数据
# 是否使用降级: False
# （前2次自动重试失败，第3次成功，未走降级路径）
```

### 常见坑

- **坑 1：RetryPolicy 对所有异常无差别重试** — 默认 `RetryPolicy` 会捕获所有 `Exception` 子类并重试，但像 `ValueError`（参数错误）重试 100 次也过不去。正确做法：用 `retry_on=lambda e: isinstance(e, (ConnectionError, TimeoutError))` 限定只对网络类错误重试。
- **坑 2：重试期间没有退避策略（Backoff）** — 连续 3 次立即重试可能让被调服务雪上加霜。正确做法：加指数退避 `RetryPolicy(initial_interval=1.0, backoff_factor=2)`，间隔依次为 1s、2s、4s、8s。
- **坑 3：降级路径产生"静默失败"** — 降级节点用了缓存数据但用户不知道，以为看到的是实时数据（比如股票价格用了 2 小时前的缓存）。正确做法：降级返回时必须标记来源（如 `【降级】` 前缀），并在最终回复中明确告知用户"部分数据可能不是最新"。

### 📖 知识扩展：LangGraph Command 对象的错误处理

LangGraph v0.3+ 引入了 `Command` 对象，允许节点在返回 State 更新的同时指定下一步路由（`Command(update=..., goto="next_node")`）。这个机制可以用于更精细的错误处理：节点内部 `try-except` 捕获异常后，不直接 raise，而是返回 `Command(goto="fallback")` 实现"错误时跳转到降级节点"而非"重试或崩溃"。比 `RetryPolicy` 更灵活，但代码量稍多。

---

## 横向对比：四种编排机制的关系

| 机制 | 解决的问题 | LangGraph 关键 API | 典型用法 |
|------|-----------|-------------------|---------|
| 工作流设计 | 步骤太多，逻辑复杂，代码成意大利面 | `StateGraph` + `add_node` + `add_edge` | 定义业务流程的所有步骤和顺序 |
| 条件分支 | 不同情况走不同路径 | `add_conditional_edges` + 路由函数 | 意图分类后路由到不同处理节点 |
| 循环和迭代 | 需要反复尝试直到满足条件 | `add_conditional_edges` 指向回边 + State 计数器 | 代码生成→测试→修正的 Agent 循环 |
| 错误处理和重试 | API/LLM 不可靠，单点失败不应整体崩溃 | `RetryPolicy` + `try-except` + 降级节点 | API 自动重试 + 超过上限则降级 |

这四种机制不是互斥的——一个完整的 Agent 应用通常会组合使用：用工作流设计搭骨架，用条件分支处理多路径，用循环实现 Agent 的反复推理，用错误处理保证健壮性。

---

## ✅ 你已经学会了什么

- [ ] 我能解释 LangGraph 的 State、Node、Edge 三个核心概念及其关系
- [ ] 我能用 `StateGraph` + `add_node` + `add_edge` + `compile` 构建一个线性工作流
- [ ] 我理解条件分支的实现原理：路由函数 + `add_conditional_edges` + 返回值映射表
- [ ] 我能写一个根据用户意图分流到不同处理节点的条件分支工作流
- [ ] 我知道三种循环实现方式：回边循环、条件边循环、Send 并行迭代
- [ ] 我能用条件边 + 回边实现一个"生成→测试→修正"的 Agent 循环，带重试计数和退出条件
- [ ] 我理解 Stop 的三种场景：成功（路由到 END）、失败超限（路由到 END）、还有改进空间（路由回上游）
- [ ] 我理解 LangGraph 的三层错误处理：`RetryPolicy`（节点级自动重试）、`try-except`（节点内灵活处理）、降级节点（回退路径）
- [ ] 我能给 API 调用节点设置 `RetryPolicy`，并配置重试条件只对网络错误生效
- [ ] 我能设计降级路径，让工作流在重试失败后优雅降级而非崩溃，并标记数据来源
- [ ] 我理解四种编排机制（工作流设计/条件分支/循环迭代/错误处理）的关系，知道它们如何组合使用
- [ ] 我能识别并避免"忘记退出条件死循环""无差别重试""降级静默失败"等常见坑

---

## 📚 延伸阅读

- LangGraph 完整教程：搜索 "LangGraph Quick Start" 了解所有 API 的官方用法；搜索 "LangGraph How-to Guides" 看常见模式的实现
- 条件分支进阶：搜索 "LangGraph Command Object" 了解 `Command(goto=...)` 的节点内路由方式
- 并行迭代详解：搜索 "LangGraph Send API Map-Reduce" 官方教程，了解动态并行分支的完整用法
- 重试策略最佳实践：搜索 "LangGraph RetryPolicy Backoff" 了解指数退避、初始间隔、最大间隔的配置方式
- 人机协作（HITL）：搜索 "LangGraph interrupt human-in-the-loop" 了解工作流中插入人工审核节点的方式
- 实战方向：用本文件的四种机制搭建一个"自动化数据报告 Agent"——定时触发 → 数据采集（重试+降级）→ 多源数据并行处理（Send）→ 质量检查（条件分支+循环修正）→ 生成报告
