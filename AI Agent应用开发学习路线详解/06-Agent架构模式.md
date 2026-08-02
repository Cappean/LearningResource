# Agent 架构模式（Agent Architecture Patterns）

> 📌 **适用版本**：Python 3.10+, LangChain ≥ 0.3, LangGraph ≥ 0.2, OpenAI API ≥ 1.0（或兼容接口的 DeepSeek / Claude 等）
> 📖 **前置要求**：建议先掌握 Python 基础与 LLM 调用基础（API 调用、Prompt 设计），了解 Agent 的核心概念（模型、工具、记忆三大组件）

---

Agent 架构模式（Agent Architecture Pattern）是指 Agent 在完成任务时采用的"思考-行动"流程设计。同一个模型配上同样的工具，架构模式不同，最终表现可能天差地别。本文件逐一展开四种主流模式：**ReAct**、**Plan and Execute**、**Reflection** 和 **Multi-Agent 协作**。

---

## 1. ReAct（Reasoning and Acting）

> 💡 **为什么需要 ReAct？**

假设你让一个 Agent "查一下北京今天天气，如果下雨就提醒我带伞"。如果 Agent 只做一次推理就直接输出，它可能凭空编造天气数据——这就是"幻觉"（Hallucination）。ReAct 模式让 Agent 分步走：先思考需要查天气，再调用天气工具获取真实数据，看到结果后再决定要不要提醒带伞。每一步"思考→行动→观察"的循环保证了输出有据可查，而不是靠猜。

更具体的场景：你在做客服 Agent，用户问"我的订单到哪了？"Agent 需要在思考后调用订单查询接口，拿到物流数据后再组织自然语言回复，而不是直接瞎编"您的订单已签收"。

### 怎么用

ReAct 最简流程是一个 while 循环，直到 Agent 认为可以给出最终答案时退出：

**Step 1：给模型挂载工具列表。** 把每个工具的名称、功能描述和参数 schema 告诉模型，模型在推理时会输出"我想调用某个工具"的意图。

**Step 2：解析模型的输出。** 模型输出可能包含一段"思考（Thought）"和一段"行动（Action）"。思考是自然语言推理，行动是结构化的工具调用指令。

**Step 3：执行工具并回传结果。** 用代码实际调用工具，把返回结果作为"观察（Observation）"追加到对话历史中，让模型基于观察继续下一轮思考。

**Step 4：判断是否结束。** 当模型输出 Final Answer 而不是新的 Action 时，循环终止。

在现代框架（如 LangChain / LangGraph）中，这四个步骤被封装为 `agent_executor` 或 `ToolNode`，但理解底层循环对所有调试都有帮助。

### 试一试

```python
# 最简 ReAct Agent 演示（纯 Python，无框架依赖）
import json

# ---------- 模拟 LLM 调用 ----------
# 实际项目中使用 openai.ChatCompletion.create 或 langchain 的 ChatModel
def mock_llm(messages):
    """
    简化版：根据对话历史返回下一步决策。
    实际场景中这是真正的 LLM API 调用。
    """
    # 获取最后一轮工具执行结果（如果有）
    last = messages[-1]["content"] if messages else ""
    if "天气查询结果" in last:
        # 观察到了工具结果 → 输出最终答案
        return '{"thought": "已获取天气数据", "action": null, "final_answer": "今日晴天，无需带伞"}'
    # 初次调用 → 输出工具调用指令
    return '{"thought": "用户查天气，需调用工具", "action": "get_weather", "action_input": "北京"}'

# ---------- 工具定义 ----------
def get_weather(city):
    # 真实项目中这里是 API 调用，此处为模拟
    return f"天气查询结果：{city} 今日晴，23°C"

tools = {"get_weather": get_weather}  # 工具注册表

# ---------- ReAct 核心循环 ----------
def react_agent(user_input, max_steps=5):
    messages = [{"role": "user", "content": user_input}]  # 对话历史初始化
    for step in range(max_steps):
        response_str = mock_llm(messages)  # ① 调用 LLM 获取决策
        response = json.loads(response_str)  # ② 解析为结构化对象
        print(f"[第{step+1}步] 思考：{response['thought']}")  # 展示推理过程

        if "final_answer" in response and response["final_answer"]:  # ③ 判断是否终止
            return response["final_answer"]

        tool_name = response.get("action")  # ④ 提取工具名
        tool_input = response.get("action_input")  # ⑤ 提取工具参数
        if tool_name and tool_name in tools:
            observation = tools[tool_name](tool_input)  # ⑥ 执行工具
            print(f"[第{step+1}步] 观察：{observation}")
            # ⑦ 将观察结果追加到对话历史
            messages.append({"role": "assistant", "content": response_str})
            messages.append({"role": "user", "content": f"工具结果：{observation}"})
        else:
            return "无法识别工具调用"
    return "超过最大步数"

result = react_agent("查一下北京天气，如果下雨提醒我带伞")
print(f"最终答案：{result}")
# 预期输出：
# [第1步] 思考：用户查天气，需调用工具
# [第1步] 观察：天气查询结果：北京 今日晴，23°C
# [第2步] 思考：已获取天气数据
# 最终答案：今日晴天，无需带伞
```

### 常见坑

- **坑 1：无限循环** — Agent 反复调用同一个工具却没有推进任务。原因通常是工具返回的信息不够明确，导致模型"看不懂"又重试。正确做法：工具返回时加一句"这是本次查询的最终结果，请据此回答用户"，或设置 `max_steps` 上限。
- **坑 2：工具描述不清晰导致调用错误** — 模型完全靠工具描述（tool description）来判断该调用哪个工具。如果 `get_weather` 的描述只写了"获取信息"，模型可能把"查订单"也路由到这个工具。正确做法：描述写清楚"用于查询指定城市的当日天气，输入城市名称"。
- **坑 3：把 ReAct 当成唯一模式** — ReAct 适合需要反复查询、逐步推理的任务（客服、搜索、数据分析），但对于步骤固定且明确的任务（如"每天 9 点发日报"），Plan and Execute 更高效。

### 📖 知识扩展：ReAct 提示词模板

在实际框架中，ReAct 依赖一个精心设计的系统提示词（System Prompt），告诉模型"你可以用以下格式调用工具"：

```
You have access to the following tools:
- get_weather(city): 查询指定城市的天气

Use the following format:
Thought: 需要做什么
Action: 工具名
Action Input: 工具参数
Observation: 工具返回结果
... (可多轮重复)
Thought: 现在可以给答案了
Final Answer: 给用户的最终回复
```

这个模板最早来自 ReAct 论文（Yao et al., 2023），现代框架如 LangChain 已内置多种变体。

---

## 2. Plan and Execute（计划-执行）

> 💡 **为什么需要 Plan and Execute？**

ReAct 是"走一步看一步"，对于复杂任务可能走弯路——比如 Agent 在执行第 5 步时才发现第 1 步的决策是错的，前面的工作全部浪费。Plan and Execute 模式要求 Agent **先把整条路规划好**，再按计划逐条执行。典型的例子：你让 Agent "帮我整理这 10 篇论文，按主题分类并写摘要"。用 ReAct 可能分类到一半发现漏了重要论文，用 Plan and Execute 则先输出一个 3 步计划（① 读取所有论文 → ② 聚类分类 → ③ 逐类写摘要），再逐条执行，出错概率低得多。

另一个关键场景是多工具编排：你的 Agent 需要先调数据库、再调图表工具、最后调邮件发送，没有计划很难保证顺序正确。

### 怎么用

Plan and Execute 拆为两个阶段：

**阶段一：规划（Plan）** — 用一个专门的 Planner 模型（或同一个模型用不同 prompt）接收用户任务，输出一个编号的执行计划列表。计划中的每一项应该是"单步即可完成"的原子任务。

**阶段二：执行（Execute）** — 按计划顺序逐条执行，每条执行结果作为下一条的上下文。如果某一步失败，可以选择：跳过、重试、触发重新规划（Re-plan）。

在代码层面，通常用一个列表 `plan` 存储计划，一个循环逐条执行。LangGraph 中用 `Send` API 可以并行执行无依赖的计划步骤。

### 试一试

```python
# Plan and Execute 演示：为旅行规划 Agent 生成并执行计划
import json

# ---------- 模拟 Planner 模型 ----------
def planner_llm(user_request):
    # 实际项目中这里是调用 LLM，用 prompt 要求其输出 JSON 格式的计划
    plans = {
        "帮我规划一次北京三日游": [
            {"step": 1, "task": "查询北京热门景点", "tool": "search_attractions", "input": "北京"},
            {"step": 2, "task": "根据景点安排三天的行程", "tool": "plan_itinerary", "input": "三日游"},
            {"step": 3, "task": "估算总费用", "tool": "estimate_cost", "input": "三日行程"},
        ]
    }
    return json.dumps(plans.get(user_request, []), ensure_ascii=False)

# ---------- 模拟执行器工具 ----------
def executor_tool(tool_name, tool_input):
    results = {
        "search_attractions": f"[搜索结果] 北京热门景点：故宫、长城、颐和园",
        "plan_itinerary": f"[行程] 第1天故宫-天安门，第2天长城，第3天颐和园",
        "estimate_cost": f"[费用] 门票+交通+住宿 ≈ 2000元/人",
    }
    return results.get(tool_name, "未知工具")

# ---------- Plan and Execute 主流程 ----------
def plan_and_execute(user_request):
    # 阶段一：生成计划
    plan_json = planner_llm(user_request)
    plan = json.loads(plan_json)
    print(f"📋 生成的计划：共 {len(plan)} 步")
    for p in plan:
        print(f"  步骤{p['step']}: {p['task']}")

    # 阶段二：逐条执行
    history = []  # 存储执行历史，供后续步骤参考
    for item in plan:
        print(f"\n▶ 执行步骤{item['step']}: {item['task']}")
        result = executor_tool(item["tool"], item["input"])  # 执行工具
        print(f"  结果：{result}")
        history.append({"step": item["step"], "result": result})  # 记录历史

    # 汇总输出
    print(f"\n✅ 全部 {len(plan)} 步执行完毕")
    return history

result = plan_and_execute("帮我规划一次北京三日游")
# 预期输出：
# 📋 生成的计划：共 3 步
#   步骤1: 查询北京热门景点
#   步骤2: 根据景点安排三天的行程
#   步骤3: 估算总费用
#
# ▶ 执行步骤1: 查询北京热门景点
#   结果：[搜索结果] 北京热门景点：故宫、长城、颐和园
# ▶ 执行步骤2: 根据景点安排三天的行程
#   结果：[行程] 第1天故宫-天安门，第2天长城，第3天颐和园
# ▶ 执行步骤3: 估算总费用
#   结果：[费用] 门票+交通+住宿 ≈ 2000元/人
# ✅ 全部 3 步执行完毕
```

### 常见坑

- **坑 1：计划过于粗糙** — 如果 Planner 把"规划三日游"当作一步而不是拆成查询→安排→估价，Plan and Execute 就退化成了一步到位。正确做法：在 Planner 的 prompt 里明确要求"每步必须是可单次工具调用完成的原子任务"。
- **坑 2：执行偏差后不重新规划** — 某一步结果不符合预期（比如查到的景点太少），却硬着头皮走完剩余计划，最终输出质量差。正确做法：每步执行后检查结果质量，发现关键信息缺失立即触发重新规划。
- **坑 3：忽视步骤间依赖** — 步骤 2 需要步骤 1 的结果，但 Planner 没有把步骤 1 的输出传递进去。正确做法：执行时把已完成步骤的结果摘要作为上下文传给当前步骤。

### 进阶说明

在实际框架中，LangGraph 的 `Send` API 支持将 Plan and Execute 的独立步骤并行执行——比如"同时查天气和查酒店"这两个无依赖的计划项可以并发跑，大幅缩短总耗时。AutoGen 中的 GroupChat 也内置了"先规划再分工"的协作模式。

---

## 3. Reflection（反思）

> 💡 **为什么需要 Reflection？**

Agent 和其他软件最大的区别是它会犯错——而且错得一本正经。比如你让 Agent 生成一份 Python 代码，它可能写了一段有语法错误的代码还自信满满地说"这段代码可以直接运行"。Reflection 模式要求 Agent 在输出最终答案之前，先用一个"批评者"视角审视自己的输出，发现问题并修正。

典型场景：代码生成 Agent 写完代码后，自动运行 lint 检查或让同一个模型切换角色"你是代码审查员，检查这段代码是否有 bug"，根据反馈修正后再发给用户。这就像一个会自己改作业的学生，而不是交了卷就不管了。

### 怎么用

Reflection 最常见的实现是两阶段：

**阶段一：生成（Generate）** — Agent 正常产生一个初步输出。

**阶段二：反思（Reflect）** — 用一个独立的"反思提示词"让模型审视刚才的输出。提示词通常包含："请严格批评你刚才的输出，指出其中的逻辑错误、遗漏或改进点。"模型的反思内容作为反馈回传。

**阶段三：修正（Revise）** — Agent 根据反思意见重新生成输出。这个过程可以循环多次，直到反思者认为"无进一步改进空间"。

LangChain 中的 `Reflexion` 模式和 LangGraph 中的 `self-reflective agent` 教程都基于这个模式。

### 试一试

```python
# Reflection Agent 演示：代码生成 → 自我审查 → 修正
import json

# ---------- 模拟 LLM ----------
def call_llm(prompt, role="generator"):
    """
    根据角色输出不同内容。
    generator: 生成初稿代码
    critic:    审查代码挑错
    revisor:   根据审查意见修正
    """
    if role == "generator":
        # 模拟：生成了一段有问题的代码（忘记 import）
        return 'print(f"今天是 {datetime.now()}")  # 第2行：缺少 import datetime'
    elif role == "critic":
        # 模拟：审查发现缺少 import
        return json.dumps({
            "issue": "缺少 import datetime",
            "suggestion": "在文件开头添加 from datetime import datetime",
            "severity": "error"
        }, ensure_ascii=False)
    elif role == "revisor":
        # 模拟：根据审查意见修正
        return 'from datetime import datetime\nprint(f"今天是 {datetime.now()}")'
    return ""

# ---------- Reflection 主流程 ----------
def reflection_agent(task, max_reflections=3):
    # 阶段一：生成
    print("🔧 [生成阶段]")
    draft = call_llm(task, role="generator")
    print(f"初稿：\n{draft}\n")

    for i in range(max_reflections):
        # 阶段二：反思
        print(f"🔍 [反思阶段 第{i+1}轮]")
        critique = call_llm(draft, role="critic")  # 审查初稿/修正稿
        critique_data = json.loads(critique)
        print(f"问题：{critique_data['issue']}")
        print(f"建议：{critique_data['suggestion']}")

        if critique_data["severity"] == "none":
            print("✅ 无进一步问题，输出最终版本")
            return draft

        # 阶段三：修正
        print("✏️ [修正阶段]")
        draft = call_llm(task, role="revisor")  # 基于反馈重新生成
        print(f"修正稿：\n{draft}\n")

    return draft

final = reflection_agent("写一段打印当前时间的 Python 代码")
print(f"=== 最终输出 ===\n{final}")
# 预期输出：
# 🔧 [生成阶段]
# 初稿：
# print(f"今天是 {datetime.now()}")  # 第2行：缺少 import datetime
#
# 🔍 [反思阶段 第1轮]
# 问题：缺少 import datetime
# 建议：在文件开头添加 from datetime import datetime
# ✏️ [修正阶段]
# 修正稿：
# from datetime import datetime
# print(f"今天是 {datetime.now()}")
#
# === 最终输出 ===
# from datetime import datetime
# print(f"今天是 {datetime.now()}")
```

### 常见坑

- **坑 1：反思过度导致性能浪费** — 反思 5 轮可能比生成 1 轮的延迟高 5 倍，但质量提升可能微乎其微。正确做法：设置 `max_reflections=2` 或让反思模型输出 `severity: "none"` 时提前终止。
- **坑 2：反思者与生成者用同一个模型** — 同一个模型既当写作者又当批评者，可能"看不见自己的盲区"。正确做法：如果条件允许，用不同模型（如 GPT-4 生成、Claude 审查）做交叉检查；退一步至少用不同的 system prompt。
- **坑 3：反思意见过于模糊** — 模型输出的"建议"是"代码可以写得更好"，没有具体到行号。正确做法：在反思 prompt 里要求"必须指出具体行号和修改方案，否则视为不合格"。

### 📖 知识扩展：Reflexion 框架与 Verbal Reinforcement

Reflexion（Shinn et al., 2023）是这个方向的重要论文，它让 Agent 把每次失败的经验存储在"长期记忆"中，下次遇到类似情况时先查记忆再做决策，实现"从错误中学习"。在 LangChain 中可通过 `Reflexion` 类集成。与基础 Reflection 的区别：Reflection 只在当次任务内循环修正，Reflexion 是跨任务的持续学习——这涉及到了 Agent 的"记忆"模块，超出了架构模式的范畴。

---

## 4. Multi-Agent（多Agent协作）

> 💡 **为什么需要 Multi-Agent？**

单个 Agent 的能力边界受限于其工具集和上下文窗口。当你需要同时处理"分析财报数据"和"写新闻稿"这两个差异巨大的任务时，单 Agent 需要在一个 prompt 里塞下所有工具和背景知识——token 消耗大、推理质量下降。Multi-Agent 协作让每个 Agent 只负责一个专长领域：数据分析 Agent 算数字，写作 Agent 写文案，协调 Agent 整合输出。这是工程上"关注点分离"原则在 Agent 系统中的应用。

典型场景：自动化投资研究——一个 Agent 爬取财报，一个 Agent 计算财务指标，一个 Agent 做行业对比，一个 Agent 汇总成研究报告。四个 Agent 各司其职，复杂度远低于一个"万能 Agent"。

### 怎么用

Multi-Agent 有几种经典协作拓扑：

**① 顺序流水线（Sequential）** — Agent A 的输出直接作为 Agent B 的输入。适合有明确先后顺序的任务（如"翻译→润色→审核"）。

**② 层级结构（Hierarchical）** — 一个管理者 Agent 负责拆分任务、分发给下属 Agent、收集结果并整合。AutoGen 的 `GroupChatManager` 和 CrewAI 的 `Crew` 都是这种模式。

**③ 辩论模式（Debate）** — 多个 Agent 分别给出答案，互相质疑，最终由裁判 Agent 决定。适合需要高准确率的决策场景（如医疗诊断建议）。

框架选择上：
- **AutoGen（Microsoft）**：以"对话即编程"为理念，Agent 之间通过消息自然交互，适合快速搭建协作原型。
- **CrewAI**：把 Agent 抽象为不同"角色"（Researcher、Writer、Reviewer），加"任务"和"流程"，上手门槛最低。
- **LangGraph**：提供最灵活的图结构编排，你可以自定义任意拓扑（包括循环、条件分支、并行），适合复杂生产级工作流。

### 试一试

```python
# Multi-Agent 顺序流水线演示：翻译 Agent → 润色 Agent
import json

# ---------- 模拟三个 Agent ----------
def translator_agent(text, target_lang="英文"):
    # 模拟翻译：实际项目中使用不同 prompt 调用 LLM
    translations = {
        "人工智能正在改变世界": "Artificial intelligence is changing the world",
        "深度学习是机器学习的一个分支": "Deep learning is a branch of machine learning",
    }
    return translations.get(text, f"[翻译] {text} → {target_lang}")

def polisher_agent(text, style="学术风"):
    # 模拟润色：实际项目中用 prompt 要求模型优化措辞
    return text.replace("is changing", "is fundamentally reshaping")

def reviewer_agent(text):
    # 模拟审核：检查输出质量
    issues = []
    if len(text) < 20:
        issues.append("输出过短")
    return {"approved": len(issues) == 0, "issues": issues}

# ---------- 编排流水线 ----------
def multi_agent_pipeline(chinese_text):
    print(f"📥 输入：{chinese_text}")

    # Agent 1：翻译
    translated = translator_agent(chinese_text)
    print(f"🌐 翻译Agent：{translated}")

    # Agent 2：润色
    polished = polisher_agent(translated)
    print(f"✨ 润色Agent：{polished}")

    # Agent 3：审核
    review = reviewer_agent(polished)
    print(f"✅ 审核Agent：{'通过' if review['approved'] else '不通过 - ' + ', '.join(review['issues'])}")

    return polished

result = multi_agent_pipeline("人工智能正在改变世界")
print(f"\n📤 最终输出：{result}")
# 预期输出：
# 📥 输入：人工智能正在改变世界
# 🌐 翻译Agent：Artificial intelligence is changing the world
# ✨ 润色Agent：Artificial intelligence is fundamentally reshaping the world
# ✅ 审核Agent：通过
# 📤 最终输出：Artificial intelligence is fundamentally reshaping the world
```

### 常见坑

- **坑 1：Agent 间通信格式不一致** — Agent A 输出自然语言，Agent B 期望 JSON。在流水线中断裂。正确做法：每个 Agent 的输出格式在 prompt 中明确定义，或用 Schema 约束（如 OpenAI 的 Structured Output）。
- **坑 2：全员用同一个模型浪费成本** — 翻译 Agent 用 GPT-4 是大材小用，但审核 Agent 用 GPT-3.5 可能漏检。正确做法：根据任务复杂度分层选模型——简单任务用 `gpt-4o-mini` 或本地模型，复杂推理任务用 `gpt-4o` 或 `Claude Sonnet`。
- **坑 3：管理者 Agent 成为瓶颈** — 层级结构中所有消息都要经过管理者转发，Agent 数量增加后延迟线性增长。正确做法：对于纯顺序任务用流水线模式绕过管理者，或使用 LangGraph 的并行分支能力。

### 📖 知识扩展：Agent 通信协议

多 Agent 系统的生产化部署还需要考虑 Agent 之间的通信协议（Communication Protocol）。目前行业有几种方案：
- **自然语言消息**（AutoGen / CrewAI 采用）：最灵活，但解析成本高
- **结构化 JSON 消息**：解析可靠，但灵活性差
- **函数调用（Function Calling）**：Agent A 直接调用 Agent B 暴露的工具函数，最精确但耦合度高

选型建议：原型阶段用自然语言，生产环境转向结构化 JSON 或函数调用。

---

## 横向对比：四种模式怎么选？

| 维度 | ReAct | Plan and Execute | Reflection | Multi-Agent |
|------|-------|------------------|------------|-------------|
| **适用任务** | 需要逐步探索、信息不完整的任务 | 步骤明确、可预先规划的复杂任务 | 对输出质量要求极高、容错率低的任务 | 需要多个专长领域协作的复合任务 |
| **延迟** | 中（逐步推理） | 低（计划一次，执行多次） | 高（2-3 轮生成+审查） | 中到高（取决于 Agent 数量） |
| **Token 消耗** | 中 | 中 | 高（重复生成） | 高（多个 Agent 各自消耗） |
| **实现复杂度** | 低 | 中 | 中 | 高 |
| **典型场景** | 客服问答、按需搜索 | 自动化报告生成、流程编排 | 代码审查、内容质量保证 | 投资研究、软件开发全流程 |

**选型指南**：
- 任务信息不全、需要边做边看 → **ReAct**
- 任务复杂但步骤清晰可预见 → **Plan and Execute**
- 对输出质量有硬性要求、出错代价高 → 在 ReAct 之上叠加 **Reflection**
- 任务跨多个专业领域、单一 Agent 上下文不够装 → **Multi-Agent**

---

## ✅ 你已经学会了什么

- [ ] 我能画出 ReAct 的"思考→行动→观察→思考"循环图，并解释每一步的作用
- [ ] 我能用 Python 写一个最小 ReAct Agent 循环（含工具调用和终止判断）
- [ ] 我能区分 ReAct 和 Plan and Execute 的适用场景：什么时候该一步一推理，什么时候该先规划后执行
- [ ] 我能写出 Plan and Execute 的 Plan → Execute 两阶段代码，并理解步骤间如何传递上下文
- [ ] 我能解释 Reflection 的三个阶段（生成→反思→修正），并说出它与 Reflexion 的关键区别
- [ ] 我能用代码实现一个简单的 Reflection Agent 循环，包含自我审查和根据反馈修正
- [ ] 我理解 Multi-Agent 的三种经典协作拓扑（顺序/层级/辩论），并能说出各适合什么场景
- [ ] 我知道 AutoGen、CrewAI、LangGraph 三个框架在 Multi-Agent 场景中的各自优势和选型原则
- [ ] 我知道四种模式的横向对比表，能根据实际需求快速选出合适的架构模式
- [ ] 我能识别并避免 ReAct 的无限循环、Plan and Execute 的执行偏差、Reflection 的过度反思、Multi-Agent 的通信格式不一致等常见坑

---

## 📚 延伸阅读

- 想深入了解 ReAct 的理论基础：搜索 "ReAct: Synergizing Reasoning and Acting in Language Models"（Yao et al., 2023 原论文）
- 想学习 Reflexion 的跨任务学习机制：搜索 "Reflexion: Language Agents with Verbal Reinforcement Learning"（Shinn et al., 2023）
- 想动手搭建 Multi-Agent 系统：参考 AutoGen 官方教程中的 GroupChat 示例；CrewAI 官方文档中的 Quickstart；LangGraph 官方文档中的 Multi-Agent Supervisor 教程
- 架构模式的工程化落地：搜索 "LangGraph Agent Supervisor Pattern" 和 "AutoGen ConversableAgent"
- 实战方向：用本文介绍的四种模式搭建一个"自动化代码审查流水线"——ReAct 收集代码上下文 → Plan and Execute 分步检查 → Reflection 自检 → Multi-Agent 多人交叉审查
