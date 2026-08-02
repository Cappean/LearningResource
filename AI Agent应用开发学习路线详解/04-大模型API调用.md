# 大模型API调用（LLM API Calling）

> 📌 **适用版本**：Python 3.10+，openai 库 ≥ 1.0.0，各平台 SDK 建议使用最新稳定版
> 📖 **前置要求**：需了解 Python 基础语法（变量、函数、异常处理）和 HTTP 请求基本概念。建议先掌握 Python 包管理（pip install）

---

## 一、OpenAI API

### 为什么需要它

> 💡 **为什么需要 OpenAI API？**

假设你正在开发一个智能客服系统，用户问"我的订单什么时候到？"，你需要在代码中让大模型理解这句话、提取关键信息"订单"和"到达时间"，然后调用数据库查询并生成回复。如果不通过 API，你无法在程序代码中驱动大模型完成这项工作——你只能手动打开 ChatGPT 网页一步步操作。OpenAI API 正是让你的程序能够**以编程方式**调用 GPT 系列模型的接口，使大模型能力成为你代码的一个"函数调用"，而非独立的聊天工具。任何需要 AI 驱动后端逻辑的场景——自动摘要、代码审查、内容审查、Agent 工具调用链——都依赖 API 调用。

### 怎么用

使用 OpenAI API 分三步：安装 SDK → 设置密钥 → 调用接口。

**第一步：安装官方 SDK。** 官方提供了 Python SDK，内置了连接池复用、自动重试、流式处理等能力，不要用 `requests` 直接拼接 HTTP 请求。

```bash
pip install openai
```

**第二步：获取并设置 API Key（密钥）。** 登录 [platform.openai.com](https://platform.openai.com) 的 API Keys 页面创建密钥（格式为 `sk-xxx`）。密钥只在创建时显示一次，务必立即存入环境变量，**绝不硬编码**进源码：

```bash
export OPENAI_API_KEY="sk-你的密钥"
```

SDK 会自动从 `OPENAI_API_KEY` 环境变量读取密钥，无需在代码中传递。

**第三步：发起调用。** 最小调用包括三个必填字段：`model`（模型名）、`messages`（消息列表）、然后调用 `client.chat.completions.create()`：

```python
from openai import OpenAI

# SDK 自动从环境变量 OPENAI_API_KEY 读取密钥
client = OpenAI()

# 发起一次聊天补全请求
response = client.chat.completions.create(
    model="gpt-4o-mini",  # 指定模型，小模型成本低、速度快
    messages=[
        {"role": "user", "content": "用一句话解释什么是大模型API"}
    ]
)

# 从返回对象中提取模型回复文本
print(response.choices[0].message.content)
```

`messages` 是一个数组，每条消息包含 `role`（角色）和 `content`（内容）两个字段。`role` 有三种：`system`（系统指令，定义模型身份和行为规则）、`user`（用户输入）、`assistant`（模型的回复，多轮对话时用来携带历史）。

**第四步：多轮对话。** 模型本身是无状态（Stateless）的——它不"记得"上轮对话。你需要自己在代码中维护一个 `messages` 列表，每次调用时把完整历史发过去：

```python
from openai import OpenAI

client = OpenAI()

# 初始化历史，system 消息放在最前面只用一次
history = [
    {"role": "system", "content": "你是一个简短精炼的编程助手。"}
]

# 第一轮
history.append({"role": "user", "content": "Python 中如何读取文件？"})
response = client.chat.completions.create(model="gpt-4o-mini", messages=history)
answer1 = response.choices[0].message.content
history.append({"role": "assistant", "content": answer1})  # 追加模型回复

# 第二轮：基于上一轮的上下文继续
history.append({"role": "user", "content": "那写入呢？"})
response = client.chat.completions.create(model="gpt-4o-mini", messages=history)
answer2 = response.choices[0].message.content
print(answer2)
# 输出：模型知道上下文，会给出文件写入相关回答
```

### 试一试

**示例：发送带 system 指令的请求并获取 token 消耗**

```python
from openai import OpenAI

client = OpenAI()  # 自动读取环境变量中的 OPENAI_API_KEY

# 构造消息：system 定义角色，user 给出任务
response = client.chat.completions.create(
    model="gpt-4o-mini",          # 选择模型
    messages=[                    # messages 是消息数组
        {"role": "system", "content": "你是一个 JSON 格式的翻译助手。"},  # 系统指令
        {"role": "user", "content": "请把'你好世界'翻译成英文"}            # 用户输入
    ],
    max_tokens=100                # 限制输出最多 100 token，防止超支
)

# 提取回复内容
reply_text = response.choices[0].message.content  # 从第一个选项取消息内容
print(f"模型回复：{reply_text}")  # 输出：模型回复：{"translation": "Hello World"} 或类似 JSON

# 查看本次调用的 token 消耗
usage = response.usage  # usage 对象包含 token 用量
print(f"输入 token：{usage.prompt_tokens}")      # 输出：输入 token：约 30（system + user 消息的 token 数）
print(f"输出 token：{usage.completion_tokens}")  # 输出：输出 token：约 15（模型生成的 token 数）
print(f"总计 token：{usage.total_tokens}")       # 输出：总计 token：约 45
```

### ⚠️ 常见坑

- **坑 1：密钥硬编码进源码并提交 Git。** 很多人图方便把 `api_key = "sk-xxx"` 直接写在 `.py` 文件里，然后 `git push` 一推送，几分钟内密钥就可能被 GitHub 上的扫描机器人抓走并盗刷。正确做法：始终通过环境变量或 `.env` 文件注入密钥，并确保 `.env` 已在 `.gitignore` 中。如果已经泄露，立即去平台控制台**吊销旧密钥**并重新生成，光删 Git 提交记录没有用。

- **坑 2：忘记维护多轮对话历史。** 初学者常写：先发送"我叫小王"，再发送"我叫什么名字？"，结果模型回答"我不知道"。原因是每次调用都是独立的，你没有把第一次对话追加进 `messages` 数组再发给第二次调用。正确做法：调用后立即执行 `history.append({"role": "assistant", "content": reply})`，把模型回复追加进历史，下次调用时整个 `history` 一起发送。

- **坑 3：用字符数估算 token 数。** 中文和英文的 token 划分比例差异巨大（中文约 1 字 ≈ 1.5~2 token，英文约 4 字符 ≈ 1 token，不同模型分词器不同），用 `len(string)` 除以某个系数去猜极其不准。正确做法：每次调用后读取 `response.usage.total_tokens` 做实际统计，或用官方 tokenizer 库（如 `tiktoken`）精确计算。

### 进阶说明

OpenAI 从 2025 年起推出了新的 **Responses API**，统一了文本生成、工具调用、内置搜索等能力。对于新项目，OpenAI 推荐使用 Responses API 而非 Chat Completions，但 Chat Completions 仍然支持且稳定。本文件以 Chat Completions 为例，因为它是目前最广泛兼容的格式，国产大模型几乎都兼容此格式。

📖 **知识扩展**：标准入门教程通常还会涵盖 **结构化输出（Structured Output）** 和 **提示缓存（Prompt Caching）**。结构化输出让模型强制返回合法 JSON，适合将模型输出喂给下游程序；提示缓存能自动缓存重复的系统提示前缀，降低 50% 以上输入成本。这两种能力在当前 Agent 开发中十分实用，建议搜索 "OpenAI structured output" 和 "prompt caching" 了解详情。

---

## 二、国产大模型API

### 为什么需要它

> 💡 **为什么需要国产大模型 API？**

你的 AI 应用需要在**中国境内低延迟**部署、必须通过 **ICP 备案和合规审查**、或者用户群体主要使用中文、需要模型在内网私有化部署——这些场景下直接使用 OpenAI API 会面临网络延迟高、数据出境合规风险、以及访问不稳定等问题。国产大模型 API 提供了同等的编程接口能力，且在国内部署、延迟更低、中文理解往往更优。更重要的是，国内多个平台互相竞争，整体调用成本比 OpenAI 低 50%~80%。

### 怎么用

国产大模型 API 在**接口设计上几乎全部兼容 OpenAI Chat Completions 格式**。你只需修改 `base_url` 和 `api_key` 两个参数，代码本身几乎不需要改动。这是国内开发者的一种"准标准"共识。

**接入不同平台的对照表：**

| 平台 | SDK 安装方式 | base_url | 常用模型 |
|------|-------------|----------|---------|
| DeepSeek | `pip install openai`（直接用 OpenAI SDK） | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 通义千问（阿里） | `pip install dashscope` 或兼容 OpenAI SDK | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus`, `qwen-max` |
| Kimi（月之暗面） | `pip install openai`（直接用 OpenAI SDK） | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |
| 文心一言（百度） | `pip install qianfan` | 使用百度千帆 SDK 原生接口 | `ernie-4.0-8k` |

**方式一：使用 OpenAI 兼容接口（推荐，代码通用性最高）**

国内多数平台（DeepSeek、Kimi、智谱 GLM、通义千问等）都提供 OpenAI 兼容端点，你只需要更换 `base_url` 和 `api_key`：

```python
from openai import OpenAI

# 接入 DeepSeek：只改了 base_url 和 api_key，其余代码不变
client = OpenAI(
    api_key="sk-你的deepseek密钥",       # DeepSeek 控制台获取
    base_url="https://api.deepseek.com/v1"  # DeepSeek 的兼容端点
)

response = client.chat.completions.create(
    model="deepseek-chat",   # DeepSeek 的模型名
    messages=[{"role": "user", "content": "用 Python 写一个快速排序"}],
)

print(response.choices[0].message.content)
```

**方式二：使用平台原生 SDK（某些平台独有功能需要）**

百度千帆是典型例子——虽然它也提供 OpenAI 兼容接口（需手动开启），但推荐用 `qianfan` SDK 以获取百度独家能力（如 ERNIE 的搜索增强插件）：

```python
import qianfan  # 百度千帆 SDK

# 通过环境变量 QIANFAN_ACCESS_KEY 和 QIANFAN_SECRET_KEY 鉴权
chat_comp = qianfan.ChatCompletion()

response = chat_comp.do(
    model="ernie-4.0-8k",   # ERNIE 模型名
    messages=[{"role": "user", "content": "介绍一下北京故宫"}],
    temperature=0.7
)

print(response["body"]["result"])  # 百度的返回结构与 OpenAI 不同，取 "result" 字段
```

**平台横向对比与选型指南：**

| 维度 | DeepSeek | 通义千问 | Kimi | 文心一言 |
|------|----------|---------|------|---------|
| 接口兼容性 | 100% 兼容 OpenAI | 兼容但有差异字段 | 100% 兼容 OpenAI | 需原生 SDK（也支持兼容模式） |
| 中文能力 | 优秀 | 极佳（阿里语料） | 长文本极强 | 中文理解好 |
| 上下文窗口 | 64K | 128K | 128K | 8K~128K |
| 成本（相对 OpenAI） | 约 1/10 | 约 1/8 | 约 1/5 | 约 1/6 |
| 私有化部署 | 开源模型可私有化 | 灵积平台支持 | 不开放 | 千帆私有化方案 |
| 适合场景 | 通用对话、编码 | 中文创作、商业文案 | 长文档分析 | 企业级定制 |

选型建议：快速原型用 DeepSeek（成本极低且 100% 兼容）；中文商业文案用通义千问；长文档/超长上下文用 Kimi；企业定制需求用百度千帆。

📖 **知识扩展**：国内还有**智谱 GLM**（ChatGLM API）、**字节豆包**（火山引擎 API）、**MiniMax** 等平台，接口风格类似，读者可在选型时按需调研。标准教程还会强调**多平台聚合网关**的概念——通过一个中间层统一管理多个平台的 API Key 和模型路由，开发时只调一个 `base_url`，后端根据负载和成本自动选模型。

### 试一试

**示例：用 DeepSeek API 对比中英文翻译效果**

```python
from openai import OpenAI

# 接入 DeepSeek（接口完全兼容 OpenAI）
client = OpenAI(
    api_key="sk-你的deepseek密钥",         # 替换为你的密钥
    base_url="https://api.deepseek.com/v1"  # DeepSeek 端点
)

prompt = "请把以下中文翻译成英文：今天天气真好，适合出去散步。"  # 翻译任务

response = client.chat.completions.create(
    model="deepseek-chat",              # DeepSeek 主模型
    messages=[{"role": "user", "content": prompt}],
    max_tokens=200                       # 限制输出长度
)

# 打印翻译结果
result = response.choices[0].message.content  # 提取翻译文本
print(f"翻译结果：{result}")  # 输出：翻译结果：The weather is great today, perfect for a walk.

# 查看费用（DeepSeek 输入每百万 token 约 1 元，输出约 2 元）
print(f"本次消耗 token：{response.usage.total_tokens}")  # 输出：本次消耗 token：约 50
```

### ⚠️ 常见坑

- **坑 1：以为所有平台的兼容端点 100% 一致。** 虽然主流平台都"兼容 OpenAI 格式"，但细节字段存在差异：通义千问的 `finish_reason` 取值可能不同，Kimi 的不支持某些参数组合（如同时设置 `temperature=0` 和 `top_p`），百度的原生 SDK 返回字段完全不同于 OpenAI 结构。正确做法：切换平台后必须重跑一遍错误处理和字段解析逻辑，不要假设"能跑起来"就等于"完全兼容"。

- **坑 2：国内平台密钥管理方式不一致。** OpenAI 的密钥是一个 `sk-xxx` 字符串，传到 `api_key` 就行。但百度千帆用的是 Access Key + Secret Key 双密钥（类似云厂商的 AK/SK），阿里通义千问在兼容模式下用 `api_key`，在原生 `dashscope` SDK 中又是另一种方式。接入每个平台前**必须先读该平台的官方文档**了解鉴权方式，不要想当然。

- **坑 3：忽略国内 API 的网络环境和代理配置。** 国内服务器访问 OpenAI API 可能需要代理，而访问国内平台又可能因为代理设置导致请求失败（走代理绕到境外再回来）。正确做法：为不同平台的 API 调用配置不同的网络策略——国内平台关代理直连，境外平台按需配置代理。

---

## 三、API参数详解

### 为什么需要它

> 💡 **为什么需要理解 API 参数？**

你开发了一个 AI 写作助手。第一次测试时每次输出都是一样的内容毫无变化，第二次改了参数后又输出了一堆不知所云的天马行空，第三次输出到一半就被截断了。这三个问题的根源分别是 `temperature`、`top_p`、`max_tokens` 三个核心参数的设置问题。不理解这些参数的含义和相互作用，你的 AI 应用就永远是一个"勉强能用但不可控"的黑盒子——要么太死板、要么太发散、要么内容被截断。掌握参数调优是从"能调通"到"可投产"的分水岭。

### 怎么用

**参数一：`temperature`（温度）——控制随机性**

`temperature` 的取值范围通常为 0~2（不同模型上限略有不同）：
- **低值（0 ~ 0.3）**：输出更确定、更有重复性，适合事实性任务（翻译、代码生成、数学计算）
- **中值（0.5 ~ 0.8）**：平衡随机性和确定性，适合日常对话和内容生成
- **高值（0.9 ~ 1.5）**：输出更发散、更有创意，适合创意写作、头脑风暴

```python
# temperature 对比实验
from openai import OpenAI
client = OpenAI()

# 低 temperature：输出稳定且可复现
resp_low = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "写一个5个字的短语"}],
    temperature=0    # 温度最低，每次输出几乎一样
)
print(f"低温度 (0)：{resp_low.choices[0].message.content}")
# 输出：低温度 (0)：春暖花开放（几乎每次都一样）

# 高 temperature：每次输出不同，更有创意
resp_high = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "写一个5个字的短语"}],
    temperature=1.5   # 温度高，输出多样化
)
print(f"高温度 (1.5)：{resp_high.choices[0].message.content}")
# 输出：高温度 (1.5)：星河流转处（每次都不同）
```

**参数二：`top_p`（核采样 / Nucleus Sampling）——控制候选词范围**

`top_p` 的取值范围为 0~1。模型生成每个词时先按概率从高到低排序，累加到 `top_p` 阈值内的词作为候选池：
- `top_p=0.1`：只考虑概率最高的前 10% 词，输出很保守
- `top_p=1`：考虑所有词，最发散

```python
# top_p 对比：限制候选词范围
resp_restricted = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "描述一种颜色的感觉"}],
    top_p=0.1   # 只选概率最高的 10% 词汇，输出保守
)
print(f"top_p=0.1：{resp_restricted.choices[0].message.content}")
# 输出：top_p=0.1：蓝色给人冷静安宁的感觉（用词保守标准）
```

`temperature` 和 `top_p` 一般**不同时设置**——OpenAI 官方建议只调一个。通常场景：需要严格控制时调 `temperature`；需要微调多样性时调 `top_p`。

**参数三：`max_tokens`（最大输出 token 数）——控制输出长度**

`max_tokens` 硬限制模型**输出部分**的 token 数上限。它不是字数，而是 token 数（中文约 1 字 ≈ 1.5~2 token）：

```python
# max_tokens 限制输出长度
resp_short = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "详细介绍一下 Python 语言"}],
    max_tokens=50    # 只输出约 25~30 个中文字
)
short_answer = resp_short.choices[0].message.content
print(f"限制50 token：{short_answer}")
# 输出：限制50 token：Python 是一种高级编程语言，以简洁易读著称（内容短，不完整）

# 检查 finish_reason 可以知道是否被截断
finish_reason = resp_short.choices[0].finish_reason  # 完成原因
print(f"完成原因：{finish_reason}")
# 输出：完成原因：length（说明因达 token 上限而截断，非自然结束）
```

`finish_reason`（完成原因）字段很重要：`stop` 表示自然结束，`length` 表示因 `max_tokens` 限制被截断，`content_filter` 表示因安全策略被拦截。

**参数综合对比与选型表：**

| 参数 | 作用层面 | 典型值 | 适合场景 | 不适合场景 |
|------|---------|--------|---------|-----------|
| `temperature` | 采样随机性 | 0~0.3（事实）/ 0.7~1.0（创意） | 所有场景首选调它 | 不需要 | 
| `top_p` | 候选词范围 | 0.1（保守）/ 0.9（发散） | 微调多样性 | 与 temperature 同时设 |
| `max_tokens` | 输出长度硬上限 | 按任务需求（200~4096） | 所有生产场景 | 不设上限让模型自由生成 |

### 试一试

**示例：对比不同参数组合对代码生成的影响**

```python
from openai import OpenAI

client = OpenAI()  # 使用环境变量中的密钥

# 任务：让模型写一个斐波那契函数
prompt = "用 Python 写一个计算第 n 个斐波那契数的函数"

# 参数组合 A：确定性高（适合代码生成）
resp_a = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": prompt}],
    temperature=0,       # 最低温度，代码生成要求确定性
    max_tokens=300,      # 代码通常不长，设 300 够用
    top_p=1              # top_p=1 表示不考虑核采样限制
)
print("=== 组合 A（temperature=0，确定性高）===")
print(resp_a.choices[0].message.content)
# 输出：标准的迭代或递归实现，代码稳定规范
print(f"finish_reason: {resp_a.choices[0].finish_reason}")  # 输出：stop（自然结束）

# 参数组合 B：发散性高（创意写作类场景）
resp_b = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "用 Python 写一个有趣的注释来描述斐波那契数列"}],
    temperature=1.2,     # 高温度，鼓励创意
    max_tokens=200,
    top_p=1
)
print("=== 组合 B（temperature=1.2，创意性高）===")
print(resp_b.choices[0].message.content)
# 输出：风趣幽默的注释风格，类似"兔子家族繁衍史"
```

### ⚠️ 常见坑

- **坑 1：同时设置 `temperature` 和 `top_p`。** 初学者以为两个参数都得调，实际上 OpenAI 官方文档明确建议二者只设一个。设了两个会导致采样逻辑复杂化，输出效果难以预测。正确做法：选择其中一个调，另一个保持为 `1` 或不传。

- **坑 2：`max_tokens` 设太小导致输出截断而不自知。** 很多人在开发时不检查 `finish_reason` 字段，输出内容被截断了才发现。正确做法：每次调用后检查 `response.choices[0].finish_reason`，如果是 `length` 则说明被截断，需要增大 `max_tokens` 或缩短提示词。

- **坑 3：用 `temperature=0` 就以为输出永远相同。** 极低温度让分布收敛但**不保证完全确定性**——不同硬件、不同请求之间可能仍有微小差异。对于要求严格可复现的场景（如评测、自动化测试），建议使用 `seed` 参数固定随机种子。

### 进阶说明

除了这三个核心参数，实际开发中常用参数还包括：`stop`（指定停止词，遇到即停止生成）、`presence_penalty`（惩罚已出现词，鼓励话题多样性）、`frequency_penalty`（惩罚高频词，抑制重复）。这些参数在对话类应用调优中很实用，建议参考各平台官方文档了解。

📖 **知识扩展**：标准教材通常还会介绍 `n`（一次请求生成多个候选回答）、`logprobs`（获取每个 token 的对数概率，用于置信度分析）以及 `seed`（固定随机种子以实现可复现输出）。这些参数在高级场景（A/B 测试、模型评估、置信度校准）中十分有用。

---

## 四、流式输出

### 为什么需要它

> 💡 **为什么需要流式输出？**

开发聊天机器人时，用户问"帮我写一篇 2000 字的产品介绍"，如果不开启流式输出（Streaming），用户需要盯着空白屏幕等待 10~20 秒，直到模型把整篇文章全部生成完毕才一次性显示出来。这个等待过程会让用户怀疑"是不是卡死了？"。流式输出让模型**一边生成一边逐字推送**，就像 ChatGPT 打字机效果一样，用户能立刻看到内容在"生长"，体验好而且首字延迟（TTFT, Time To First Token）大幅降低。对任何 C 端对话类产品，流式输出几乎不是可选项而是必选项。

### 怎么用

开启流式输出只需在请求中加 `stream=True`，然后遍历返回的迭代器处理增量数据。模型一边生成，SDK 一边将每个 token 以 **SSE（Server-Sent Events，服务器推送事件）** 格式推送给你：

```python
from openai import OpenAI

client = OpenAI()

# 开启流式输出：stream=True
stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "写一首关于秋天下雨的短诗，50 字左右"}],
    stream=True,          # 开启流式
    max_tokens=200
)

# 遍历流式响应的每个 chunk（数据片段）
full_text = ""                      # 用于拼接完整回答
for chunk in stream:                # 每次迭代拿到一个新生成的数据块
    delta = chunk.choices[0].delta  # delta 包含本次新增的 token
    content = delta.content or ""   # content 可能为 None（如首个 chunk）
    print(content, end="", flush=True)  # flush=True 确保即时显示
    full_text += content            # 拼接完整内容

print(f"\n\n完整回复共 {len(full_text)} 字")
# 输出：诗句逐字打印出来，类似打字机效果
```

流式输出的关键点：
- 非流式请求返回 `response` 对象，流式请求返回一个**迭代器**
- 每个 `chunk`（数据块）只包含一段增量内容，不是完整回复
- 首个 chunk 可能 `delta.content` 为 `None`（只有元数据），需要做空值判断
- 流结束时，最后一个 chunk 的 `finish_reason` 会有值（如 `stop`）

### 试一试

**示例：边流式输出边统计生成速度**

```python
import time
from openai import OpenAI

client = OpenAI()

prompt = "请用 100 字介绍一下杭州西湖"
start_time = time.time()  # 记录开始时间

# 开启流式请求
stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": prompt}],
    stream=True,
    max_tokens=300
)

first_token_time = None   # 记录收到第一个 token 的时间
token_count = 0           # 统计生成的 token 数量
full_content = ""         # 拼接完整内容

for chunk in stream:
    delta = chunk.choices[0].delta          # 获取增量数据
    content = delta.content or ""           # 处理空值
    if content:
        if first_token_time is None:        # 第一个 token 到达
            first_token_time = time.time()  # 记录首字时刻
            ttft = first_token_time - start_time  # 计算首字延迟
            print(f"[首字延迟：{ttft:.2f} 秒]\n")  # 输出：首字延迟约 0.5~1 秒
        print(content, end="", flush=True)  # 即时打印每个 token
        token_count += 1                    # 累计 token 数
        full_content += content

end_time = time.time()
print(f"\n\n统计：共 {token_count} 个 token 片段")   # 输出：约 40~60 个 token 片段
print(f"总耗时：{end_time - start_time:.2f} 秒")       # 输出：约 2~4 秒
print(f"完整回复：{full_content}")
```

### ⚠️ 常见坑

- **坑 1：用 `requests` 库直接消费流式响应导致"假流式"。** 老版 `requests` 库对 SSE 长连接支持不好，经常出现"缓冲区攒够一批才吐出来"的现象——表面上是流式，实际上用户看到的是等了好几秒突然蹦出整段文字。正确做法：使用官方 SDK 或 `httpx` 库的流式接口（`stream=True` + `iter_lines()`），它们底层正确处理了 SSE 协议。

- **坑 2：网络中断后不做状态恢复，直接重试导致浪费。** 流式请求中如果网络断开，直接重试会重新发送请求，模型会**从头重新生成**整段回复，浪费之前已经收到的部分内容和对应的费用。正确做法：已经收到的部分先缓存起来，重连后根据场景决定是继续还是提示用户"回复被中断"。

- **坑 3：前端不做渲染防抖，每个 token 触发一次 DOM 重排。** 高频 DOM 更新（每秒 30~50 次）会导致页面卡顿，在移动端尤其明显。正确做法：在前端攒够一小段字符（如遇到标点或固定字符数）再批量渲染一次，兼顾"看起来是流式"和渲染性能。

---

## 五、错误处理

### 为什么需要它

> 💡 **为什么需要错误处理？**

你的 AI 应用上线后凌晨 3 点自动挂了——因为 API Key 过期了（401 错误）。重启后又挂了——因为请求频率太高被限流了（429 错误）。修复限流后又挂了——模型服务器抽风返回了 500。三次故障的根源都是**代码里没有针对每种错误类型做分类处理**，一个 `try-except` 兜了所有异常然后崩溃退出。生产级的 AI 应用必须区分：认证错误（401）要告警但不能重试、限流错误（429）要退避重试、服务端错误（5xx）要重试并降级、请求格式错误（400）要检查参数后修正。缺少分类错误处理，系统就是在裸奔。

### 怎么用

OpenAI SDK 内置了多种异常类型，使用分层 `try-except` 结构分类处理。按照从具体到一般的顺序排列 `except`：

```python
from openai import OpenAI, APIError, APIConnectionError, RateLimitError, AuthenticationError

client = OpenAI()

def call_with_error_handling(prompt: str, max_retries: int = 3) -> str | None:
    """带完整错误处理的 API 调用"""
    import time
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500
            )
            return response.choices[0].message.content

        except AuthenticationError:
            # 401：密钥无效或过期，不应重试，直接告警
            print("认证失败：请检查 API Key 是否有效")
            return None  # 快速失败

        except RateLimitError:
            # 429：被限流，指数退避重试
            if attempt == max_retries - 1:
                print("已达最大重试次数，请求失败")
                return None
            wait_seconds = 2 ** attempt  # 指数退避：1s, 2s, 4s...
            print(f"被限流，{wait_seconds} 秒后重试...")
            time.sleep(wait_seconds)

        except APIConnectionError:
            # 网络连接失败
            if attempt == max_retries - 1:
                print("网络连接失败，已达最大重试次数")
                return None
            time.sleep(2 ** attempt)  # 退避重试

        except APIError as e:
            # 其他 API 层面错误（400, 5xx 等）
            print(f"API 错误：{e}")
            if hasattr(e, 'status_code') and e.status_code and e.status_code >= 500:
                # 5xx 服务端错误可以重试
                time.sleep(2 ** attempt)
                continue
            return None  # 4xx 客户端错误不重试

    return None

# 使用
result = call_with_error_handling("解释量子计算")
if result:
    print(result)
```

**错误类型与处理策略对照表：**

| HTTP 状态码 | 异常类型 | 含义 | 处理策略 |
|------------|---------|------|---------|
| 401 | `AuthenticationError` | 密钥无效或过期 | 快速失败 + 报警，不要重试 |
| 429 | `RateLimitError` | 速率限制或额度不足 | 指数退避重试，检查额度 |
| 5xx | `APIStatusError` | 服务端异常 | 重试 + 降级到备用模型 |
| 400 | `BadRequestError` | 请求参数错误 | 检查参数，修正后重发 |
| 网络中断 | `APIConnectionError` | 连接失败 | 退避重试，检查网络 |

### 试一试

**示例：模拟完整错误处理流程**

```python
import time
from openai import (
    OpenAI,
    AuthenticationError,   # 401 认证错误
    RateLimitError,        # 429 限流错误
    APIConnectionError,    # 网络连接错误
    APIError               # 通用 API 错误基类
)

client = OpenAI()

def safe_chat(prompt: str) -> str:
    """一个完整的带错误处理和安全兜底的 API 调用函数"""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200,
            timeout=30  # 30 秒超时，防止请求卡住
        )
        # 成功后检查 finish_reason
        reason = response.choices[0].finish_reason  # 获取完成原因
        if reason == "length":
            print("警告：回复被截断，请增大 max_tokens")
        return response.choices[0].message.content

    except AuthenticationError:
        # 401：密钥问题，不应重试
        return "服务暂时不可用"  # 友好降级提示

    except RateLimitError:
        # 429：限流，简单退避重试一次
        print("被限流，等待 3 秒后重试...")
        time.sleep(3)  # 等待 3 秒
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                timeout=30
            )
            return response.choices[0].message.content
        except Exception:
            return "请求太频繁，请稍后再试"  # 重试失败后的兜底

    except APIConnectionError:
        # 网络错误，重试一次
        print("网络连接失败，重试中...")
        time.sleep(2)
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                timeout=30
            )
            return response.choices[0].message.content
        except Exception:
            return "网络异常，请检查网络连接"  # 网络问题兜底

    except APIError as e:
        # 其他 API 错误
        return f"请求出错：{e}"  # 输出：具体错误信息

# 测试正常调用
result = safe_chat("1+1等于几？")
print(f"结果：{result}")
# 输出：结果：1+1等于2。

# 该示例在密钥无效时会输出："服务暂时不可用"
```

### ⚠️ 常见坑

- **坑 1：`except Exception` 一把梭兜底所有异常。** 很多初学者写 `try-except Exception as e: print(e)` 处理一切，结果 401 认证失败时也重试（无意义且浪费）、429 限流时也立即崩溃（应该退避等待）。正确做法：按照上面表格分类处理，每种异常对症下药。

- **坑 2：收到 429 错误时不做退避立即重试。** 429 错误通常还附带 `Retry-After` 响应头告知建议等待时间。很多代码直接 `try-except` 后紧接重试，往往再次被限流，形成无效重试循环。正确做法：重试间隔用指数退避（1 秒 → 2 秒 → 4 秒 → 8 秒），并加一点随机抖动（Jitter，0~500ms 随机延迟）避免大量请求同时重试形成"雪崩"。

- **坑 3：忽视超时设置导致请求永久挂起。** SDK 默认的超时时间可能只有十几秒，而非流式长文本请求可能需要 60~120 秒才能完成。正确做法：非流式请求显式设置 `timeout=60` 或更长，流式请求也必须设置读取超时，否则长回复可能被 SDK 提前掐断。

### 进阶说明

生产环境建议结合 **Tenacity** 等重试库实现更精细的重试策略，支持自定义退避算法、回调钩子、统计重试次数等。另外，**熔断器（Circuit Breaker）** 模式在 AI API 调用中也很实用：当错误率超过阈值（如 50%）时自动熔断停止请求，保护服务端也保护自己的调用成本。

📖 **知识扩展**：标准教材通常会专门讲解 **Token 成本监控**（通过 `usage` 字段记录每次调用的 token 消耗，按业务线/用户维度分摊成本）和**日志记录最佳实践**（记录每次请求的 model、prompt、response、延迟、token 数等，用以后续排查和优化）。建议在生产环境中接入日志系统（如 ELK、日志平台），对每次调用做全链路追踪。

---

## ✅ 你已经学会了什么

逐项自检，确认掌握后再继续：

- [ ] 我能用 OpenAI SDK 发起一次 Chat Completions 请求，理解 `model` 和 `messages` 字段的作用
- [ ] 我理解 `system`、`user`、`assistant` 三种 role 的区别和用法
- [ ] 我能在代码中正确维护多轮对话的 `messages` 历史
- [ ] 我知道如何安全存储 API Key（环境变量 / .env），不硬编码进源码
- [ ] 我能接入 DeepSeek、通义千问、Kimi 等国产大模型 API，理解切换平台的关键参数（`base_url` 和 `api_key`）
- [ ] 我了解主要国产大模型平台的差异，能根据场景选择合适的平台（DeepSeek 通用低价、通义中文创作、Kimi 长文本、百度企业定制）
- [ ] 我能解释 `temperature` 的含义，知道低值用于事实性任务、高值用于创意任务
- [ ] 我能解释 `top_p`（核采样）的含义，知道与 `temperature` 不应同时设置
- [ ] 我能用 `max_tokens` 控制输出长度，并通过 `finish_reason` 检查是否被截断
- [ ] 我能开启 `stream=True` 实现流式输出，理解 SSE 的基本原理
- [ ] 我能处理流式输出的空值 chunk 和结束标记
- [ ] 我能分类处理 API 错误：401 不重试告警、429 指数退避重试、5xx 重试降级、400 修正参数
- [ ] 我理解令牌（Token）计费的基本原理，能通过 `response.usage` 查看调用消耗
- [ ] 我知道如何为 API 调用设置合理的超时，防止请求永久挂起

---

## 📚 延伸阅读

- 想深入了解：搜索各平台官方 API 文档（OpenAI API Reference、DeepSeek API Docs、百度千帆文档）
- 相关知识点：提示词工程（Prompt Engineering）、Function Calling 工具调用（见对应文件）
- Token 精确计算：搜索 `tiktoken` 库用法和 Token 计费计算器
- 生产级实践：搜索 "指数退避 + 抖动"（Exponential Backoff with Jitter）和"熔断器模式"（Circuit Breaker Pattern）
- 结构化输出：搜索 "OpenAI Structured Outputs" 或 "JSON Mode"
- 提示缓存降本：搜索 "Prompt Caching"（OpenAI/Claude 均支持）
- 国产 Model 更新：关注各平台公告，模型名和定价会随版本迭代变化
