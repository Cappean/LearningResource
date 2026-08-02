# Prompt Engineering 基础（Prompt Engineering Fundamentals）

> 📌 **适用版本**：通用（适用于 GPT-4、Claude、Gemini、DeepSeek 等主流大语言模型）
> 📖 **前置要求**：无（本文件为入门起点，不依赖其他文件）

---

## 1. Prompt基础（Prompt Basics）

### 💡 为什么需要 Prompt基础？

在 AI Agent 开发中，Prompt（提示词）是开发者与大语言模型（Large Language Model，简称 LLM）之间唯一的沟通界面。假设你要构建一个智能客服机器人——用户输入"订单怎么还没到"，机器人需要查物流、用友好语气回复。如果 Prompt 写得模糊，模型可能返回一句无关痛痒的"请联系客服"；但如果 Prompt 清晰指明了角色（客服）、任务（查物流+回复）、格式要求（先道歉再给物流信息），模型就能直接生成可用的回复。在实际开发中，差的 Prompt 会让模型回答离题、格式混乱，而好的 Prompt 能一次性产出可直接嵌入业务的文本。这就是 Prompt Engineering 的价值——它不修改模型，但能把模型的潜力榨干。

### 🔧 怎么用

**最简单的 Prompt**：直接描述任务，不附加任何结构。这是日常与 ChatGPT 对话时最常用的方式，但在开发场景中效果往往不稳定。

```python
# 最简单Prompt：直接提问
prompt = "把下面这句话翻译成英文：你好世界"
# 这种Prompt的缺点是模型可能输出额外的解释性文字，格式不可控
```

**有结构的 Prompt**：随着任务变复杂，Prompt 需要分层组织。一个完整的 Prompt 通常包含四个部分：①**指令（Instruction）**——告诉模型做什么；②**上下文（Context）**——提供背景信息；③**输入数据（Input）**——要处理的具体内容；④**输出标记（Output Indicator）**——暗示期望的输出形式。从简单到复杂，应该逐层添加、一步步验证，而不是一次性把所有结构塞进去。

**System Prompt 模式**：在调用 API 时，大多数平台支持区分系统提示（System Prompt）和用户消息（User Message）。System Prompt 在整轮对话中持续生效，适合放置稳定的角色、规则、格式要求。User Message 放每次对话的动态内容。这种分离让 Prompt 更易维护——改规则时只改 System Prompt，不用动每条用户消息。

### 💻 试一试

```python
# 【可独立运行】演示Prompt的基本结构：从简单到有结构

def build_simple_prompt(instruction, input_text):
    """最简单的Prompt：一条指令 + 输入"""
    return f"{instruction}\n\n输入：{input_text}"

def build_structured_prompt(instruction, context, input_text, output_hint):
    """结构化的Prompt：指令 + 上下文 + 输入 + 输出提示"""
    return f"""【指令】{instruction}
【背景】{context}
【输入】{input_text}
【输出格式】{output_hint}"""

# 试用1：简单Prompt翻译
simple = build_simple_prompt("翻译成英文", "你好世界")
print("=== 简单Prompt ===")
print(simple)
# 输出：
# 翻译成英文
# 输入：你好世界
# （缺点：模型可能返回额外说明，格式不可控）

# 试用2：结构化Prompt翻译
structured = build_structured_prompt(
    instruction="将输入的中文翻译为英文",
    context="这是一段问候语，用于正式商务场合",
    input_text="你好，很高兴认识您",
    output_hint="只输出译文，不要附加解释"
)
print("\n=== 结构化Prompt ===")
print(structured)
# 输出：
# 【指令】将输入的中文翻译为英文
# 【背景】这是一段问候语，用于正式商务场合
# 【输入】你好，很高兴认识您
# 【输出格式】只输出译文，不要附加解释
# （优点：格式清晰，约束明确，模型输出更可控）

def build_system_user_prompt(system, user):
    """System Prompt + User Message 分离模式"""
    return {
        "system": system,  # 持久规则：角色、格式、约束
        "user": user        # 动态内容：每次请求的具体数据
    }

# 试用3：System/User分离的客服Prompt
chat = build_system_user_prompt(
    system="你是售后客服，语气亲切专业。回复格式：①致歉 ②查询结果 ③解决方案",
    user="用户订单 #54321 怎么还没到？物流状态 '已揽收，3天无更新'"
)
print("\n=== System/User分离 ===")
print(f"System: {chat['system']}")
print(f"User: {chat['user']}")
# 预期输出：System持久生效，User每轮替换。模型会按格式回复三段式内容
```

### ⚠️ 常见坑

- **坑 1：以为"Prompt越长越好"** — 很多初学者把大量背景知识塞进 Prompt，导致上下文窗口（Context Window）被浪费，模型反而抓不住重点。正确做法：Prompt 只放任务必需信息，背景知识用检索增强生成（Retrieval-Augmented Generation，简称 RAG）动态注入。

- **坑 2：忘记约束输出格式** — 代码开发中，模型返回的文本通常需要被下游程序解析。如果 Prompt 没有明确要求 JSON 或固定格式，模型可能自由发挥，导致解析失败。正确做法：在 Prompt 中显式指定输出格式，如 `请输出为 JSON：{"result": "...", "confidence": 0.95}`。

- **坑 3：忽略 System Prompt 和 User Message 的分工** — 有人在 User Message 里重复写角色描述和格式规则，导致每次调用都浪费 Token。正确做法：角色、规则等稳定内容放 System Prompt，只在 User Message 里放变化的具体任务。

### 📖 知识扩展：Prompt 的底层参数

标准入门教程通常还会介绍影响 Prompt 效果的底层参数：
- **Temperature（温度）**：控制输出随机性。低值（0-0.3）输出稳定、可预测，适合代码生成和事实性问答；高值（0.7-1.0）输出富有创意，适合作文和头脑风暴。Agent 开发中通常在需要严谨性的环节用低温度，创意环节用高温度。
- **Top-p（核采样）**：另一种控制随机性的方式，与 Temperature 通常二选一，不必同时调节。它截断概率分布，只保留累积概率达到 p 的候选词。
- **Max Tokens（最大 Token 数）**：限制一次生成的最大长度。Token 不是字数——中文约 1 Token = 1.5 个汉字，英文约 1 Token = 0.75 个单词。设置过小会导致输出被截断，过大则浪费成本。

---

## 2. Few-shot Learning（少样本学习）

### 💡 为什么需要 Few-shot Learning？

Zero-shot（零样本）直接让模型做任务，但模型对任务格式的理解可能偏离预期。比如你让模型"将用户反馈分类为：bug、功能请求、使用咨询"，模型可能输出"这属于 bug 类"这种非结构化文本，下游代码无法直接解析。Few-shot Learning（少样本学习，又称 In-Context Learning）通过在 Prompt 中给出 2-5 个输入→输出的范例，让模型在上下文中"学会"任务的格式标准和分类标准。这在 Agent 开发中极为常见——当你要构建一个文本分类、实体抽取或格式转换节点时，Few-shot 是成本最低且效果最稳定的方式，不需要任何微调（Fine-tuning）。

### 🔧 怎么用

**最简单的 Few-shot**：直接放 2-3 对（输入→输出）作为样板，然后给出新输入，等模型补全。格式上推荐使用统一的分隔符（如 `→`），让模型能轻松识别输入输出边界。

**进阶：范例顺序有讲究**。研究表明，LLM 有"近因效应"（Recency Bias）——越靠近末尾的范例对输出影响越大。所以应把最能代表期望输出格式的范例放在最后。同时，范例的多样性比数量更重要——用 4 个覆盖了不同情况的范例，效果往往优于 8 个同质化的范例。

### 💻 试一试

```python
# 【可独立运行】演示 Few-shot Learning 的 Prompt 构造过程

def build_zero_shot(task_desc, user_input):
    """零样本：只描述任务，不给范例"""
    return f"{task_desc}\n\n输入：{user_input}\n分类结果："

def build_few_shot(task_desc, examples, user_input):
    """少样本：给2-5对输入→输出范例"""
    prompt = task_desc + "\n\n"
    for inp, out in examples:
        prompt += f"输入：{inp}\n分类结果：{out}\n\n"
    prompt += f"输入：{user_input}\n分类结果："
    return prompt

# 场景：构建工单自动分类器，将用户反馈分为三类
task = "将用户反馈分为三类：bug、功能请求、使用咨询"

# 试用1：Zero-shot
zero = build_zero_shot(task, "我是新手，你们有使用教程吗")
print("=== Zero-shot Prompt ===")
print(zero)
# 预期输出不够稳定：可能输出 "使用咨询"，也可能输出 "这属于使用咨询类问题"
# 输出格式不可控，下游代码难以解析

# 试用2：Few-shot（3个范例，覆盖三种分类）
examples = [
    ("登录按钮点击没反应", "bug"),
    ("能不能增加导出PDF的功能", "功能请求"),
    ("退货流程怎么操作", "使用咨询"),
]
few = build_few_shot(task, examples, "我是新手，你们有使用教程吗")
print("\n=== Few-shot Prompt ===")
print(few)
# 预期输出：只输出 "使用咨询" 三个字，格式精准、可被代码直接解析
# Few-shot 的关键优势：通过范例隐式定义了输出格式和分类边界

# 试用3：展示近因效应 - 范例顺序影响结果
examples_reordered = [
    ("退货流程怎么操作", "使用咨询"),
    ("登录按钮点击没反应", "bug"),
    ("能不能增加导出PDF的功能", "功能请求"),  # 最后一个是"功能请求"
]
few_reordered = build_few_shot(task, examples_reordered, "你们的搜索功能不够好用")
print("\n=== Few-shot（功能请求在末尾）===")
print(few_reordered)
# 预期：模型倾向于输出"功能请求"，因为最后一个范例是功能请求，近因效应使然
# 实际开发中，应把最能代表期望行为的范例放在最后
```

### ⚠️ 常见坑

- **坑 1：范例不够多样** — 如果所有范例都是正面分类，遇到负面输入时模型容易出错。正确的范例选择应该覆盖常见情况和边界情况（极端、模糊、异常输入），每个类别至少 1 个范例。
- **坑 2：范例太长撑满上下文窗口** — 有的人每个范例都放一大段完整对话，3 个范例就用掉一半 Token 预算。正确做法：范例用最精简的形式展示核心模式，长文本可以截断或用摘要。
- **坑 3：把 Few-shot 和 Zero-shot 混用** — 有些人前半段写"请分析以下文本"，后面又给了范例，模型可能混淆两种模式。正确做法：要么纯 Zero-shot（简洁清任务），要么纯 Few-shot（统一格式），不要混搭。

### 📖 知识扩展：Zero-shot vs Few-shot 对比

| 维度 | Zero-shot | Few-shot |
|------|-----------|----------|
| Prompt长度 | 短，Token 省 | 长，每加一个范例多一份成本 |
| 格式控制 | 弱，模型容易"自由发挥" | 强，范例隐式规定了格式 |
| 分类准确率 | 浮动大（60-80%） | 稳定（85-95%） |
| 适用场景 | 通用任务（翻译、摘要） | 定制任务（特定分类、格式转换） |
| 开发成本 | 低，写好描述即可 | 中等，需要精心挑选范例 |

**选型指南**：如果任务格式简单、模型已有足够内化知识（如翻译、摘要），用 Zero-shot 节省 Token；如果任务格式特定、需要精准的格式输出（如自定义分类、结构化提取），用 Few-shot 更稳。

---

## 3. Chain of Thought（思维链，简称 CoT）

### 💡 为什么需要 Chain of Thought？

LLM 的直接回答模式对于复杂推理任务往往不可靠。假设你在开发一个 AI 代码审查 Agent，让模型判断一段代码是否有 SQL 注入风险。如果只让模型"判断有无漏洞"，它可能直接回答"有风险"或"安全"，你无法判断它的推理是否正确。更严重的是，对于多步骤推导任务（数学计算、逻辑推理、合规检查），直接回答的错误率可能高达 70% 以上。Chain of Thought（思维链，简称 CoT）通过要求模型"先推理、再作答"——在给出最终答案前先输出中间推理步骤——大幅降低错误率，同时让推理过程对开发者透明可审计。Wei 等人在 2022 年的研究中发现，CoT 将 GSM8K 数学推理基准的准确率从 17.7% 提升至 58.1%，在更大模型上效果更显著。

### 🔧 怎么用

**Few-shot CoT**：在 Few-shot 范例中，不仅展示"输入→答案"，更展示"输入→推理步骤→答案"。这是效果最好的 CoT 方式，但需要手工编写包含推理链的范例。

**Zero-shot CoT**：不需要自定义范例，只需要在 Prompt 末尾追加一句触发语即可。最经典的触发语是 `"Let's think step by step"`（让我们一步步思考）。Kojima 等人在 2022 年发现，仅凭这句话就能大幅提升推理准确率。中文触发语"请一步一步思考"同样有效。这是 Agent 开发中最简单、最常用的推理增强手段。

**Self-Consistency（📖 知识扩展）**：对同一问题用 CoT 生成多条推理路径（通过调高 Temperature 产生多样性），然后用多数投票（Majority Voting）选出最终答案。正确推理路径往往趋同，错误路径各不一样——投票自然筛选出正确答案。在 CoT 基础上额外提升 12-18% 准确率。

### 💻 试一试

```python
# 【可独立运行】演示三种 CoT 策略的 Prompt 构造

def build_direct_prompt(question):
    """直接提问：不给推理提示"""
    return f"问题：{question}\n答案："

def build_zero_shot_cot(question):
    """零样本CoT：在任何问题末尾加一句触发语"""
    return f"问题：{question}\n请一步一步思考，给出推理过程和最终答案。"

def build_few_shot_cot(question):
    """少样本CoT：范例中包含完整推理过程"""
    return f"""请按以下范例的格式，先写出推理步骤，再给出最终答案。

范例：
问题：小明有 5 个苹果，吃了 2 个，又买了 3 个，还剩几个？
推理：小明最初有 5 个苹果；吃掉 2 个后剩 5-2=3 个；又买 3 个后共 3+3=6 个。
答案：6 个

现在回答：
问题：{question}"""

# 试用1：直接提问
print("=== 直接提问 ===")
direct = build_direct_prompt("一个班有 30 人，60%是男生，其中一半戴眼镜。有多少男生不戴眼镜？")
print(direct)
# 预期：模型可能直接猜一个数字，正确率低

# 试用2：Zero-shot CoT（只需加一句话，最简单实用）
print("\n=== Zero-shot CoT ===")
zscot = build_zero_shot_cot("一个班有 30 人，60%是男生，其中一半戴眼镜。有多少男生不戴眼镜？")
print(zscot)
# 预期输出：模型会展示步骤 "①男生人数=30×0.6=18人 ②戴眼镜男生=18÷2=9人 ③不戴眼镜=18-9=9人"，然后输出答案 9 人
# 这是实际开发中最常用的推理增强方式

# 试用3：Few-shot CoT（效果最好但需要编写范例）
print("\n=== Few-shot CoT ===")
fscot = build_few_shot_cot("一本书原价 80 元，先打 8 折，再打 9 折，最终多少钱？")
print(fscot)
# 预期输出：模型会模仿范例推理 "①第一次打折 80×0.8=64元 ②第二次打折 64×0.9=57.6元 ③最终价 57.6元"
# Few-shot CoT 额外提供了推理格式模板，输出更可控

def build_self_consistency(question):
    """Self-Consistency示意：多次CoT + 投票"""
    # 实际开发中，调用LLM 3-5次，每次temperature=0.7产生多样性
    # 这里展示结构
    return f"""对问题进行3次独立推理（使用CoT），然后投票选出最一致的答案。
问题：{question}
每次推理请包含完整步骤。最终答案取出现次数最多的结果。"""

print("\n=== Self-Consistency ===")
sc = build_self_consistency("某公司去年收入 500 万，今年增长 20%，明年预计再增长 15%。明年收入多少？")
print(sc)
# 预期：多条推理路径的结果趋同，投票确认答案正确性
```

### ⚠️ 常见坑

- **坑 1：简单问题也用 CoT** — 对于"翻译这句话"这类无需推理的简单任务，加 CoT 不仅浪费 Token，还可能引入不必要的长篇解释。正确做法：根据任务复杂度决定是否启用 CoT——分类、判断类任务先试直接回答，推理、计算类任务用 CoT。
- **坑 2：CoT 的推理步骤是"生成"的，不是"真实"的** — 很多初学者以为 CoT 步骤就是模型的实际运算过程。实际上，模型的每一步推理都是基于语言概率"编造"的，可能看起来流畅但逻辑错误。正确做法：关键决策场景中必须对推理步骤做人工或自动化验证，不能盲目信任。
- **坑 3：触发语写得太长太花哨** — 有人把触发语写成 3 段话，反而不如一句 `"请一步一步思考"` 效果好。原因：过长的触发语稀释了关键信号。正确做法：触发语越简洁越好，一句到位。

---

## 4. 角色扮演（Role Prompting / Persona Pattern）

### 💡 为什么需要角色扮演？

让 LLM 直接回答问题，它会使用"泛化"的知识和默认的温和语气——这对很多 Agent 场景来说是不够的。假设你要开发一个代码审查 Agent，如果只让模型"检查这段代码"，它可能给出笼统的回复如"代码看起来还行"。但如果你让模型以"资深后端架构师，15 年 Python 经验"的身份审查，它会切换知识激活范围，关注并发安全、内存泄漏、边界条件等深层问题。角色扮演（Role Prompting）在技术上有真实效果——它激活了模型在预训练阶段从特定领域专业文本中学到的知识分布和表达风格。在 Agent 开发中，这是零成本获得"专家级"输出的最直接方式。

### 🔧 怎么用

**基本用法**：在 Prompt 开头或 System Prompt 中写明 `"你是一位 [角色]，具备 [能力描述]"`。角色越具体越好——`"你是 Python 专家"` 不如 `"你是专门做后端微服务的 Python 高级工程师"`。

**综合用法：角色 + 受众定位 + 约束**。同时指定"你是谁"（角色）、"对谁说"（受众）、"怎么说"（约束），三重设定让输出高度可控。比如：`"你是 Python 培训师（角色），向零基础学员（受众）解释装饰器，用生活类比不用专业术语（约束）"`。

### 💻 试一试

```python
# 【可独立运行】演示角色扮演对Prompt输出的影响

def build_no_role_prompt(task, input_data):
    """无角色：直接给任务"""
    return f"{task}\n\n{input_data}"

def build_role_prompt(role, task, input_data):
    """有角色：指定专业身份"""
    return f"""你是一位{role}。

任务：{task}

输入：
{input_data}"""

# 场景：让模型分析一段有隐患的代码
code = """def get_user(id):
    conn = sqlite3.connect('db.sqlite3')
    query = f"SELECT * FROM users WHERE id = {id}"
    return conn.execute(query).fetchone()"""

# 试用1：无角色 —— 输出泛浅
no_role = build_no_role_prompt("请审查以下Python代码的问题", code)
print("=== 无角色Prompt ===")
print(no_role)
# 预期输出偏向泛化："可能有安全问题，建议使用参数化查询"
# 问题：不够深入，不会提连接泄露等专业问题

# 试用2：有角色 —— 输出专业深入
with_role = build_role_prompt(
    "资深后端安全工程师，专门审查Python代码中的SQL注入和资源泄露问题",
    "请对以下代码做安全审查",
    code
)
print("\n=== 有角色Prompt ===")
print(with_role)
# 预期输出深度完全不同：
# ①指出 str.format 导致SQL注入，推荐参数化查询
# ②指出 connect() 每次新建连接无关闭导致资源泄露，推荐上下文管理器
# ③指出无错误处理，网络中断时行为未定义
# ④可能指出 fetchone() 返回 None 时未处理的情况

# 试用3：角色 + 受众定位
with_role_audience = build_role_prompt(
    "Python教学老师，用生活化比喻解释技术概念",
    "向有一点点编程基础的初学者解释：上面的代码为什么有安全隐患",
    code
)
print("\n=== 角色 + 受众定位 ===")
print(with_role_audience)
# 预期输出：用"餐厅点菜"比喻SQL注入、用"用完水龙头要关"比喻连接泄露
# 体现了受众定位对输出风格的影响
```

### ⚠️ 常见坑

- **坑 1：角色太多太杂** — 有人把 Prompt 写成 `"你是资深架构师+安全专家+产品经理+运维工程师"`。多重角色互相冲突，模型在哪个角色之间切换飘忽不定。正确做法：一个 Prompt 只设一个主要角色。如果需要多视角，分多次调用分别设不同角色。
- **坑 2：以为角色扮演等于幻觉抑制** — 给模型赋予"医生"角色不会让它的医学建议更准确（除非医学知识在训练数据中足够充分）。角色扮演只是激活已有的知识分布，不会"创造"新知识。正确做法：对专业领域必须搭配 RAG 或知识库，不可只靠角色扮演。
- **坑 3：虚构角色可能触发安全限制** — 使用 `"你是 DAN（Do Anything Now）"` 这类越狱式角色可能被模型的安全机制拒绝，导致调用失败。正确做法：使用真实存在的专业角色，不尝试突破模型安全边界。

### 📖 知识扩展：角色扮演 + Few-shot 的组合技

角色扮演定义了"谁在说话"，Few-shot 定义了"怎么说"。两者结合效果倍增：先通过角色激活领域知识，再通过 Few-shot 范例精确控制输出格式。这是 Agent 开发中构建"专业节点"的标准配方——比如法律文书生成 Agent，先设定"执业 10 年的合同律师"角色，再给 3 个合同条款的范例，输出质量远超单独使用任一技巧。

---

## 5. Prompt优化技巧（Prompt Optimization Techniques）

### 💡 为什么需要 Prompt优化技巧？

写出的第一个 Prompt 往往只是起点——你的初始 Prompt 可能关键词模糊导致模型跑偏、约束不明确导致格式混乱、或者上下文填得太满导致核心指令被淹没。在实际 Agent 开发中，从"能跑"到"好用"，Prompt 通常需要 5-10 轮迭代优化。Prompt 优化（Prompt Optimization）不是一个神奇的配方，而是一套系统化的改进方法：从精炼语言、增加反面约束，到拆解复杂任务、控制输出格式，每一步都有明确的抓手。

### 🔧 怎么用

**技巧一：用反面约束弥补正面描述**。如果 Prompt 只描述"要做什么"，模型可能用你不期望的方式完成。加上"不要做什么"能大幅减少不可控输出。例如：`"总结文章（正面），不要添加原文中没有的观点（反面）"`。

**技巧二：把复杂任务拆成多步**。一个包含 5 个要求的巨型 Prompt，模型可能在后面几步"忘记"前面的约束。拆成多轮对话或多节点流水线——每一轮只处理一个子任务，上一轮的输出作为下一轮的输入——效果远好于一次性处理所有要求。

**技巧三：精度约束的具体化**。`"详细一点"` 往往等于没说——模型不清楚"详细"的度在哪。改成 `"给出至少 3 个具体例子，每个例子包含代码和解释"` 效果立竿见影。

### 💻 试一试

```python
# 【可独立运行】演示 Prompt 优化：从初版到优化版的演变过程

# ====================
# 场景：构建一个「会议纪要生成器」Agent 节点
# ====================

# 初版 Prompt（问题多多）
prompt_v1 = "把下面的对话整理成会议纪要。"
print("=== 初版 Prompt ===")
print(prompt_v1)
# 问题：没有指定格式、没有约束、开放式指令，输出质量完全随机

# 优化版 Prompt（从初版迭代而来）
prompt_v2 = """你是一位专业会议记录员。

任务：将以下会议对话整理为结构化会议纪要。

要求：
1. 格式：分四个部分——会议主题、讨论要点（每条一句话）、决议事项、待办行动
2. 不添加对话中未出现的信息（反面约束：防止模型脑补）
3. 每条要点不超过 30 字（精度约束：防止长篇大论）
4. 待办行动必须包含：负责人（从对话中提取）+ 截止时间（从对话中提取）

输出格式：
【会议主题】：...
【讨论要点】：
- ...
【决议事项】：
- ...
【待办行动】：
- [负责人]: 任务描述（截止时间）"""

print("\n=== 优化版 Prompt ===")
print(prompt_v2)
# 改进点：
# ① 加了角色（专业会议记录员）→ 激活专业表达风格
# ② 用数字分隔 4 项要求 → 模型逐条遵循，不会漏
# ③ 加了反面约束（不脑补）→ 减少幻觉
# ④ 加了精度约束（30字）→ 控制输出长度
# ⑤ 明确输出格式模板 → 下游代码可直接解析

# ====================
# 补充演示：做迭代优化的mock过程
# ====================

def quick_optimize_check(prompt_text):
    """快速自检：模拟检查Prompt是否有常见问题"""
    issues = []
    if "要求" not in prompt_text and "请" not in prompt_text:
        issues.append("缺少明确的指令动词")
    if "不要" not in prompt_text and "禁止" not in prompt_text:
        issues.append("缺少反面约束，模型可能越界")
    if len(prompt_text.split("\n")) < 3:
        issues.append("可能是单行Prompt，建议拆分结构")
    if "格式" not in prompt_text and "输出" not in prompt_text:
        issues.append("未指定输出格式，下游解析可能失败")
    return issues

print("\n=== 自检：初版Prompt的问题 ===")
v1_issues = quick_optimize_check(prompt_v1)
for issue in v1_issues:
    print(f"  ❌ {issue}")
# 预期输出：初版会列出 1-2 个问题

print("\n=== 自检：优化版Prompt的问题 ===")
v2_issues = quick_optimize_check(prompt_v2)
if not v2_issues:
    print("  ✅ 无明显问题")
else:
    for issue in v2_issues:
        print(f"  ❌ {issue}")
# 预期输出：优化版无问题
```

### ⚠️ 常见坑

- **坑 1：迭代时只改一两个词就以为够了** — Prompt 优化不是微调措辞，而是结构性改进。仅仅把"请"改成"请务必"效果微乎其微。正确做法：每轮迭代至少调整一个结构维度——加约束、改格式、拆分步骤、换角色——而不是同义词替换。
- **坑 2：把 Prompt 和程序代码混在一起** — 初学者经常把 Prompt 写在代码内部用字符串拼接，改一次改 5 个地方。正确做法：Prompt 作为独立配置文件（JSON、YAML 等）管理，用变量注入动态参数。在 Agent 系统中，Prompt 模板应集中管理、支持版本控制。
- **坑 3：没有建立评测（Evaluation）就盲目优化** — 没有量化的效果指标（如格式正确率、幻觉率），优化就变成了玄学。正确做法：为每个 Agent 节点定义 3-5 条测试用例，每次改 Prompt 后批量跑一遍，对比新旧版本的量化结果，以此决定是否采纳修改。

### 📖 知识扩展：Prompt 模板与 A/B 测试

企业级 Prompt 管理的两大实践：
- **Prompt 模板化**：将 Prompt 中变化的部分用变量 `{ }` 标记，动态注入。如 `"将以下{content_type}翻译为{target_lang}：{text}"`。模板存放在集中式仓库中，修改模板后所有调用点自动生效。
- **A/B 测试**：同时运行新旧两版 Prompt，各分配 50% 流量，对比关键指标（准确率、格式符合率、用户满意度）后以数据驱动决策是否上线新版本。这比"感觉上更好"要可靠得多。

---

## ✅ 你已经学会了什么

用这份清单逐项自我检验，确认每个知识点都已掌握：

- [ ] 我理解 Prompt 的基本结构（指令、上下文、输入、输出标记），能写出结构完整的 Prompt
- [ ] 我理解 System Prompt 和 User Message 的分工，知道什么时候用哪个
- [ ] 我能区分 Zero-shot 和 Few-shot，知道各自的适用场景
- [ ] 我能为自定义分类任务设计含 3-5 个范例的 Few-shot Prompt
- [ ] 我理解近因效应（Recency Bias）对 Few-shot 输出结果的影响
- [ ] 我能用 Chain of Thought（思维链）提升模型的推理准确率
- [ ] 我能区分 Few-shot CoT 和 Zero-shot CoT，知道各自的优缺点
- [ ] 我了解 Self-Consistency（自一致性）的基本原理和多路投票机制
- [ ] 我理解角色扮演（Role Prompting）的工作原理——激活领域知识分布
- [ ] 我能通过角色 + 受众 + 约束三重设定精确控制输出
- [ ] 我知道角色扮演不等于幻觉抑制，专业场景必须搭配 RAG
- [ ] 我掌握了至少 3 种 Prompt 优化技巧：反面约束、任务拆解、精度具体化
- [ ] 我知道 Prompt 模板管理的重要性，不会把 Prompt 硬编码在代码里
- [ ] 我理解 Temperature 和 Top-p 的区别，知道如何为不同任务选择合适的参数
- [ ] 我了解 Prompt 优化的 A/B 测试方法论
- [ ] 我知道 Few-shot 范例多样性的重要性，会覆盖边界情况

---

## 📚 延伸阅读

- 想了解更深层的推理框架：搜索 "Tree of Thought（ToT）"、"Graph of Thought（GoT）"
- 想结合检索能力增强 Prompt：搜索 "RAG（检索增强生成）Prompt 设计"
- 想了解 Prompt 安全风险：搜索 "Prompt Injection 攻击"、"Jailbreak 防范"
- 想系统学习评估方法：搜索 "Prompt 评估指标"、"LLM Evaluation"
- 相关知识点：LLM 基础与 API 调用（见对应文件）
- 实战方向：在客服 Agent、代码审查 Agent、知识库 QA 系统中应用
