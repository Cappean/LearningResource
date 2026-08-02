# Function Calling 基础（Function Calling / Tool Calling）

> 📌 **适用版本**：Python 3.10+，openai 库 ≥ 1.0.0，各主流大模型 API 均支持（GPT / Claude / DeepSeek / 通义千问 / Kimi 等）
> 📖 **前置要求**：需已掌握大模型 API 调用基础（参考 04-大模型API调用.md），理解 `messages` 结构和多轮对话原理

---

## 一、Function Calling 概述

### 为什么需要它

> 💡 **为什么需要 Function Calling？**

你开发了一个 AI 客服机器人。它聊天很流畅，但当用户问"我的订单 ORD-12345 到哪了？"时，大模型只能瞎编一个答案——因为它没有订单数据库的访问权限。你尝试在 System Prompt 里写规则："如果用户问订单，就输出 `ORDER_QUERY:订单号`"，然后用代码解析这段文本来触发查询。但用户问"我的那个东西发货没"时，模型根本识别不出这是订单查询，自然也就不会输出 `ORDER_QUERY`。

Function Calling（函数调用，也称 Tool Calling / 工具调用）正是解决这个问题的原生能力：你以结构化 JSON Schema 格式告诉模型"你可以调用哪些函数、每个函数做什么、需要什么参数"，模型自己判断何时调用、调用哪个、传什么参数，并以稳定结构化的 JSON 返回调用指令——你的代码只需执行函数，然后返回结果给模型继续生成回答。它把"意图识别 + 参数提取 + 工具调度"三个环节打包成了大模型的原生能力，不再依赖脆弱的 Prompt 规则。

### 怎么用

Function Calling 的核心工作流程是**四步循环**：定义工具 → 发送请求 → 执行函数 → 回传结果。

**第一步：注册工具（定义函数清单）。** 用 JSON Schema 描述每个可用工具——包括函数名、功能说明、参数定义。这份"说明书"会在每次请求中发给模型，模型全靠它来决定该调用什么：

```python
# 定义一个获取天气的工具描述
tools = [
    {
        "type": "function",               # 固定值，表示这是一个函数类工具
        "function": {
            "name": "get_weather",         # 函数名，模型会原样返回这个名称
            "description": "获取指定城市的实时天气，包括温度、天气状况和风力。当用户询问天气时使用此工具。",
            "parameters": {                # 参数定义，使用 JSON Schema 格式
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、深圳"
                    }
                },
                "required": ["city"],      # city 是必填参数
                "additionalProperties": False  # 严格模式：不允许额外参数
            }
        }
    }
]
```

**关键原则**：`description` 是模型判断"何时调用"的唯一依据，必须说清**什么场景用这个工具**，而不仅是"它做什么"。写 `"当用户询问天气时使用"` 比只写 `"获取天气信息"` 效果好得多。

**第二步：发送请求。** 把用户消息和工具定义一起发给模型。模型会判断：直接回答 or 返回函数调用：

```python
from openai import OpenAI

client = OpenAI()

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "北京今天天气怎么样？"}],
    tools=tools  # 把工具清单传进去
)

# 检查模型是否要调用函数
msg = response.choices[0].message
print(msg.content)        # 输出：None（模型决定调用工具时不输出文本）
print(msg.tool_calls)     # 输出内含 tool_calls 列表
```

**第三步：解析并执行函数。** 如果模型返回了 `tool_calls`，你需要提取函数名和参数，然后执行真正的函数：

```python
import json

# 提取第一个工具调用的参数
tool_call = msg.tool_calls[0]                    # 取第一个调用
function_name = tool_call.function.name          # 函数名
arguments = json.loads(tool_call.function.arguments)  # 参数是 JSON 字符串，需解析
call_id = tool_call.id                           # 调用 ID，用于回传结果时匹配

print(function_name)  # 输出：get_weather
print(arguments)      # 输出：{'city': '北京'}

# 执行真实函数（这里用模拟数据）
def get_weather(city):
    return {"city": city, "temperature": "22°C", "condition": "晴", "humidity": "45%"}

result = get_weather(**arguments)
```

**第四步：回传结果，获取最终回答。** 把函数执行结果以 `tool` 角色追加到消息历史，再次调用模型：

```python
from openai import OpenAI
import json

client = OpenAI()

tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "获取指定城市的实时天气信息",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "城市名"}},
            "required": ["city"]
        }
    }
}]

# 模拟获取天气的函数
def get_weather(city):
    return {"city": city, "temp": "22°C", "condition": "晴"}

messages = [{"role": "user", "content": "北京今天天气怎么样？"}]

# 第一轮：模型决定调用函数
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    tools=tools
)
assistant_msg = response.choices[0].message

# 把助手的 tool_calls 回复追加到历史
messages.append(assistant_msg)

# 执行函数并把结果作为 tool 消息追回
for tc in assistant_msg.tool_calls:
    args = json.loads(tc.function.arguments)          # 解析参数
    result = get_weather(**args)                       # 执行函数
    messages.append({
        "role": "tool",                               # 角色是 tool，不是 user/assistant
        "tool_call_id": tc.id,                        # 必须绑定对应的 call_id
        "content": json.dumps(result, ensure_ascii=False)  # 结果必须是字符串
    })

# 第二轮：模型基于函数结果生成自然语言回答
final_response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages
)
print(final_response.choices[0].message.content)
# 输出：北京今天天气晴，气温约22°C，适合外出活动。
```

### 试一试

**示例：完整的天气查询 Function Calling 流程**

```python
import json
from openai import OpenAI

client = OpenAI()  # 从环境变量读取 OPENAI_API_KEY

# ---------- 第1步：定义工具 ----------
tools = [
    {
        "type": "function",                       # 工具类型固定为 function
        "function": {
            "name": "get_weather",                 # 函数名
            "description": "查询指定城市的实时天气。当用户问天气时使用。",
            "parameters": {                        # JSON Schema 参数定义
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名，如'北京''上海'"  # 描述越具体越好
                    }
                },
                "required": ["city"]               # 必填参数
            }
        }
    }
]

# ---------- 第2步：模拟真实天气函数 ----------
def get_real_weather(city: str) -> dict:
    """实际项目中这里调用和风天气/心知天气等 API"""
    weather_db = {                                 # 模拟数据
        "北京": {"temp": 18, "condition": "晴", "aqi": 52},
        "上海": {"temp": 22, "condition": "多云", "aqi": 68},
    }
    return weather_db.get(city, {"temp": "未知", "condition": "无数据"})

# ---------- 第3步：主流程 ----------
user_question = "上海现在的天气如何？"
messages = [{"role": "user", "content": user_question}]

# 第一次调用：模型决定是否调用工具
resp1 = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    tools=tools                                  # 传入工具清单
)
msg1 = resp1.choices[0].message

# 判断模型是否返回了 tool_calls
if msg1.tool_calls:                              # 有工具调用请求
    print(f"模型决定调用 {len(msg1.tool_calls)} 个工具")

    messages.append(msg1)                        # 追加助手的 tool_call 消息

    # 逐个执行工具调用
    for tc in msg1.tool_calls:                   # 遍历每个 tool_call
        func_name = tc.function.name              # "get_weather"
        func_args = json.loads(tc.function.arguments)  # {"city": "上海"}
        print(f"  调用 {func_name}({func_args})")

        # 执行实际的函数
        result = get_real_weather(**func_args)   # 解包参数传给函数
        print(f"  返回结果：{result}")

        # 回传结果
        messages.append({
            "role": "tool",                      # 角色是 tool
            "tool_call_id": tc.id,               # 绑定调用 ID
            "content": json.dumps(result, ensure_ascii=False)  # 序列化为字符串
        })

    # 第二次调用：模型基于真实数据生成自然语言回答
    resp2 = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )
    final_answer = resp2.choices[0].message.content
    print(f"\n最终回答：{final_answer}")
    # 输出：上海当前的天气为多云，气温约22°C，空气质量指数68，适合外出活动。

else:
    # 模型不需要调用工具，直接输出文本回答
    print(f"直接回答：{msg1.content}")
```

### ⚠️ 常见坑

- **坑 1：误以为模型真的执行了函数。** 很多初学者看到"Function Calling"四个字，以为大模型自己会联网查天气或调数据库。实际上模型**永远不会执行任何代码**——它只是输出一段 JSON，告诉你"我建议调用这个函数，参数是这些"。真正执行函数的永远是你的程序。理解这一点才能正确理解整个流程。

- **坑 2：`function_call` 已废弃但还在用。** OpenAI 最初使用的参数名是 `functions`（复数）和 `function_call`，但早在 2024 年就已被 `tools`（复数）和 `tool_choice` 替代。很多旧教程和博客仍在使用旧参数，直接照抄会导致 API 报错。正确做法：新项目一律用 `tools` 参数，收到回复后从 `message.tool_calls` 获取调用指令，而不是旧版的 `message.function_call`。

- **坑 3：工具描述太笼统导致模型调用错误。** `description` 写成 `"获取天气"` 太简短，模型无法判断什么情况下该用。正确写法要包含**触发条件**和**输出说明**：`"当用户询问某个城市的天气时使用此工具。返回温度、天气状况和空气质量指数。"`

### 进阶说明

多工具场景下，如果让模型在 10+ 个工具中做选择，可能因上下文过长导致选择错误。OpenAI 从 gpt-5.4 起支持 **Tool Search**——可以定义大量工具，但只在需要时按关键词动态加载相关子集，减少上下文压力。此外，**Parallel Tool Calling（并行调用）** 让模型在一次回复中同时调用多个独立工具（如同时查两个城市的天气），减少交互轮次。

📖 **知识扩展**：标准教材通常会专门介绍 **`tool_choice` 参数**的用法——它控制模型是否强制调用工具，取值有 `"auto"`（自动判断）、`"none"`（不调用）、`"required"`（必须调用）和指定函数名四种。对于需要严格控制的业务场景（如客服一定需调工具获取订单信息），用 `"required"` 可避免模型跳过工具直接编造答案。

---

## 二、工具定义和描述

### 为什么需要它

> 💡 **为什么需要关注工具定义和描述？**

你在开发一个 AI 助手，同时提供了查天气、查订单、发邮件三个工具。用户说"帮我查一下 order-123"，模型却调了天气查询函数——因为三个工具的 description 都是`"获取信息"`这种模糊表述，模型无法区分。写好工具定义是 Function Calling 的"质量控制"环节，工具描述写不好，模型的选择和参数抽取就会全盘跑偏。一份清晰准确的定义是模型正确调用工具的唯一保证。

### 怎么用

工具定义使用 **JSON Schema** 格式，包含三个核心层级：

**层级一：基本身份。** `name` 和 `description` 是工具的名片。

```python
# 好的工具定义 vs 差的工具定义
good_tool = {
    "type": "function",
    "function": {
        "name": "search_orders",  # 动词+名词格式，一目了然
        "description": (
            "根据用户邮箱或订单号精确查询订单状态。"
            "当用户询问"我的订单""订单在哪"等配送相关问题时使用。"
            "返回订单状态（待发货/运输中/已签收）和预计送达时间。"
            "不应在用户询问退款/售后时使用。"
        ),
        # ... parameters 省略
    }
}

bad_tool = {
    "type": "function",
    "function": {
        "name": "do_stuff",          # 名称含混不清
        "description": "处理业务",    # 太笼统，模型不知道何时用
        # ... parameters 省略
    }
}
```

**描述黄金法则（三条）：**
1. **说清触发场景**：`"当用户询问天气时使用"` 而不是 `"获取天气"`
2. **说明返回值**：`"返回温度、天气状况和空气质量"` 帮模型理解后续如何使用数据
3. **排除误用场景**：`"不应用于退款/售后查询"` 明确边界防止错误调用

**层级二：参数类型。** 每个参数的基础类型声明：

```python
"properties": {
    "order_id": {
        "type": "string",           # 参数类型：string / integer / number / boolean
        "description": "订单号，格式如 ORD-12345"
    }
}
```

**层级三：参数约束。** 用 JSON Schema 高级约束减少模型传错参的概率：

```python
{
    "name": "send_email",
    "description": "发送邮件。当用户要求发邮件时使用。",
    "parameters": {
        "type": "object",
        "properties": {
            "to": {
                "type": "string",
                "description": "收件人邮箱地址"
            },
            "priority": {
                "type": "string",
                "enum": ["low", "normal", "high"],  # 枚举约束：只允许这三个值
                "description": "邮件优先级"
            },
            "word_count": {
                "type": "integer",
                "minimum": 1,                        # 最小值约束
                "maximum": 5000,                     # 最大值约束
                "description": "邮件内容字数上限"
            }
        },
        "required": ["to"],                          # 必填参数列表
        "additionalProperties": False                # 严格模式：禁止额外参数
    }
}
```

**关键约束类型：**
- `enum`：限定可选值范围，防止模型输出"urgent"这种不在列表中的值
- `minimum` / `maximum`：数值范围限制
- `required`：标记必填参数。如果模型判断缺少必填参数，会询问用户而不是瞎编一个值
- `additionalProperties: False`：开启严格模式（Strict Mode），API 层面保证参数格式 100% 符合 Schema

### 试一试

**示例：设计一个多工具清单并观察模型的选择行为**

```python
import json
from openai import OpenAI

client = OpenAI()

# 定义三个工具，每个的 description 都精确描述了触发场景
tools = [
    {
        "type": "function",
        "function": {
            "name": "check_order_status",
            "description": (
                "查询用户订单的配送状态。"
                "当用户询问'订单到哪了''物流''配送进度'时使用。"
                "返回状态（待发货/运输中/已签收）和预计到达时间。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "订单号，如 ORD-12345"
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_product_price",
            "description": (
                "查询商品当前售价。"
                "当用户询问'多少钱''价格''便宜还是贵'时使用。"
                "返回金额（元）和是否有优惠。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {
                        "type": "string",
                        "description": "商品名称"
                    }
                },
                "required": ["product_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "apply_refund",
            "description": (
                "为用户发起退款申请。"
                "当用户明确说'退款''退货''不要了'时使用。"
                "退款不可逆，仅在有明确退款意图时调用。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "要退款的订单号"
                    },
                    "reason": {
                        "type": "string",
                        "enum": ["不想要了", "商品损坏", "发错货", "其他"],  # 枚举限定
                        "description": "退款原因"
                    }
                },
                "required": ["order_id", "reason"]   # 两个都必填
            }
        }
    }
]

# 测试不同问题，模型自动选对工具
test_questions = [
    "我的订单 ORD-888 物流到哪了？",
    "iPhone 15 现在多少钱？",
    "我想把昨天买的那个退了，寄过来是坏的",
    "今天天气真好啊"      # 不需要工具的问题
]

for question in test_questions:
    print(f"\n用户：{question}")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": question}],
        tools=tools
    )
    msg = response.choices[0].message
    if msg.tool_calls:
        for tc in msg.tool_calls:
            print(f"  → 选中工具：{tc.function.name}")
            print(f"    参数：{tc.function.arguments}")
    else:
        print(f"  → 不调用工具，直接回答：{msg.content}")
# 输出：
# 用户：我的订单 ORD-888 物流到哪了？
#   → 选中工具：check_order_status  参数：{"order_id":"ORD-888"}
# 用户：iPhone 15 现在多少钱？
#   → 选中工具：get_product_price  参数：{"product_name":"iPhone 15"}
# 用户：我想把昨天买的那个退了，寄过来是坏的
#   → 选中工具：apply_refund  参数：{"order_id":..., "reason":"商品损坏"}
# 用户：今天天气真好啊
#   → 不调用工具，直接回答：是的，今天天气确实不错...
```

### ⚠️ 常见坑

- **坑 1：description 写成"功能说明书"而非"使用说明书"。** `"这是一个 HTTP POST 接口，接收 city 参数"` 是功能说明书，应该写成 `"当用户用中文问某城市天气时调用此工具"`。模型不懂你的系统架构，它只需要知道**什么情况下该调这个工具**。

- **坑 2：参数描述缺失或过于简短。** 如果参数的 `description` 只写 `"城市"`，模型可能传 `"北京朝阳区"` 而不是 `"北京"`。正确写法是指定格式和示例：`"城市名称，例如北京、上海，不含区县名"`。描述中加一两个示例（`"如 ORD-12345"`）比纯文字说明效果更好。

- **坑 3：忘记用 `enum` 约束可选值。** 如果 `priority` 参数描述为 `"优先级"` 但不设 `enum`，模型可能传 `"urgent"` 而你的代码只认 `"high"`，导致函数执行报错。正确做法：所有有限可选值的参数都用 `enum` 锁定范围。

---

## 三、工具参数解析

### 为什么需要它

> 💡 **为什么需要关注参数解析？**

模型返回的 `arguments` 是**一个 JSON 字符串**，不是 Python 字典。初学者最常见的错误是直接 `tool_call.function.arguments["city"]`，然后得到一个 TypeError。这背后还有更多坑：参数可能缺失必填项、类型可能不对（如传了字符串"5"而不是整数 5）、JSON 本身可能格式错误。参数解析是将模型的"意图"转化为代码能执行的"指令"的关键桥梁，跳过校验就直接执行是生产事故的温床。

### 怎么用

参数解析分为三个步骤：解析 JSON 字符串 → 校验参数合法性 → 安全调用函数。

**步骤一：从 JSON 字符串到字典。** `arguments` 始终是字符串，必须用 `json.loads()`：

```python
import json

# 错误写法
city = tool_call.function.arguments["city"]  # TypeError: string indices must be integers

# 正确写法
args = json.loads(tool_call.function.arguments)  # 先解析为字典
city = args["city"]  # '北京'
```

**步骤二：校验参数合法性。** 不能盲目信任模型的输出，必须加入防御性校验：

```python
import json

def safe_parse_args(tool_call):
    """安全解析并校验工具参数"""
    try:
        args = json.loads(tool_call.function.arguments)
    except json.JSONDecodeError as e:
        raise ValueError(f"模型返回的 arguments 不是合法 JSON：{e}")

    # 校验必填参数
    required_fields = {"order_id"}  # 根据你的工具定义设置
    missing = required_fields - set(args.keys())
    if missing:
        raise ValueError(f"缺少必填参数：{missing}")

    # 校验参数类型
    if not isinstance(args.get("order_id"), str):
        raise TypeError(f"order_id 应为字符串，实际为 {type(args['order_id'])}")

    # 校验 enum 枚举值
    valid_reasons = {"不想要了", "商品损坏", "发错货", "其他"}
    if "reason" in args and args["reason"] not in valid_reasons:
        raise ValueError(f"reason 值不合法：{args['reason']}，允许值：{valid_reasons}")

    return args
```

**步骤三：用函数映射表安全调度。** 如果有多个工具，用一个字典做函数映射（Function Map），比写一串 `if-elif` 更清晰：

```python
# 函数映射表
def check_order(order_id):
    return {"status": "已签收", "order_id": order_id}

def get_price(product_name):
    return {"product": product_name, "price": 5999}

FUNCTION_MAP = {
    "check_order_status": check_order,
    "get_product_price": get_price,
}

# 安全调度
def dispatch_and_execute(tool_call):
    func_name = tool_call.function.name
    args = safe_parse_args(tool_call)  # 先校验参数

    if func_name not in FUNCTION_MAP:
        return {"error": f"未知函数：{func_name}"}

    try:
        result = FUNCTION_MAP[func_name](**args)  # 解包参数调用函数
        return result
    except Exception as e:
        return {"error": f"函数执行失败：{str(e)}"}
```

### 试一试

**示例：完整的参数解析 + 校验 + 执行 + 错误回传流程**

```python
import json
from openai import OpenAI

client = OpenAI()

# ---------- 工具定义 ----------
tools = [{
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "执行四则运算。当用户询问数学计算时使用。",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "第一个数"},       # number 类型
                "b": {"type": "number", "description": "第二个数"},
                "operation": {
                    "type": "string",
                    "enum": ["add", "subtract", "multiply", "divide"],   # 枚举约束
                    "description": "运算类型：add加减subtract减multiply乘divide除"
                }
            },
            "required": ["a", "b", "operation"]  # 三项全部必填
        }
    }
}]

# ---------- 实际的运算函数 ----------
def do_calculate(a: float, b: float, operation: str) -> dict:
    if operation == "add":
        return {"result": a + b, "expression": f"{a} + {b} = {a + b}"}
    elif operation == "subtract":
        return {"result": a - b, "expression": f"{a} - {b} = {a - b}"}
    elif operation == "multiply":
        return {"result": a * b, "expression": f"{a} × {b} = {a * b}"}
    elif operation == "divide":
        if b == 0:
            return {"error": "除数不能为零"}       # 业务校验：除零保护
        return {"result": a / b, "expression": f"{a} ÷ {b} = {a / b}"}

# ---------- 安全参数解析 ----------
def safe_parse(tool_call):
    try:
        args = json.loads(tool_call.function.arguments)     # 解析 JSON 字符串
    except json.JSONDecodeError as e:
        return None, {"error": f"参数 JSON 格式错误：{e}"}  # 返回错误而不是抛异常

    # 校验必填字段
    for field in ["a", "b", "operation"]:
        if field not in args:
            return None, {"error": f"缺少必填参数：{field}"}

    # 校验 operation 枚举值
    if args["operation"] not in ["add", "subtract", "multiply", "divide"]:
        return None, {"error": f"不支持的运算：{args['operation']}"}

    return args, None  # 解析成功

# ---------- 主流程 ----------
messages = [{"role": "user", "content": "帮我算一下 128 乘以 256"}]

resp1 = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages,
    tools=tools
)

msg = resp1.choices[0].message
messages.append(msg)

for tc in (msg.tool_calls or []):
    args, error = safe_parse(tc)            # 安全解析
    if error:
        # 解析失败，把错误作为工具结果回传，让模型向用户解释
        result = error
        print(f"参数解析失败：{error}")
    else:
        result = do_calculate(**args)       # 解析成功，执行计算
        print(f"参数解析成功：{args}")

    messages.append({                       # 回传结果
        "role": "tool",
        "tool_call_id": tc.id,
        "content": json.dumps(result, ensure_ascii=False)
    })

# 第二次调用生成最终回答
resp2 = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=messages
)
print(f"最终回答：{resp2.choices[0].message.content}")
# 输出：参数解析成功：{'a': 128, 'b': 256, 'operation': 'multiply'}
#       最终回答：128 × 256 = 32768
```

### ⚠️ 常见坑

- **坑 1：直接下标访问 `arguments` 而不先 `json.loads()`。** `tool_call.function.arguments` 始终是 JSON 字符串。写 `arguments["city"]` 会报 `TypeError: string indices must be integers`。正确做法：永远先 `json.loads()` 再访问字段。

- **坑 2：把错误用 `raise` 抛出而不是回传给模型。** 如果参数校验失败或函数执行崩溃后直接 `raise Exception`，用户会看到一个白屏或"系统错误"页面。正确做法：把错误信息以 `{"error": "具体原因"}` 格式作为工具结果回传给模型，模型会自然地告诉用户"抱歉，参数有误，请重新描述"。

- **坑 3：盲信模型传参类型。** 模型可能把数字传成字符串（如 `{"a": "128"}` 而不是 `{"a": 128}`），在开启 `additionalProperties=False` 严格模式的 API 中这种情况较少，但不同平台实现质量参差。正确做法：在函数内部做类型转换兜底，如 `float(args.get("a", 0))`。

---

## 四、工具执行和结果返回

### 为什么需要它

> 💡 **为什么需要关注工具执行和结果返回？**

你的函数执行了查询，返回了 `{"status": "OK", "data": {"order_id": "123", "tracking": "已发货"}}`，但模型收到后回复用户"我找不到这个订单的信息"——因为 `content` 字段被深度嵌套，模型根本没理解你的数据结构。工具执行不只是"调函数拿到结果"，还包括**结果的格式化、回传的格式、异常情况的处理**。结果返回环节出错，前面的工具定义和参数解析做得再好也是徒劳。

### 怎么用

**规则一：结果以字符串形式回传。** 无论你的函数返回什么——字典、列表、数字——最终放入 `content` 字段的必须是字符串，且推荐处理中文数据时用 `ensure_ascii=False` 保持可读性：

```python
# 正确：结果序列化为字符串
result = {"order_id": "123", "status": "运输中", "eta": "8月5日"}
tool_message = {
    "role": "tool",
    "tool_call_id": call_id,
    "content": json.dumps(result, ensure_ascii=False)  # ensure_ascii=False 保留中文
}

# 错误：直接传字典（不符合 API 要求）
tool_message = {
    "role": "tool",
    "tool_call_id": call_id,
    "content": result  # 应为字符串！
}
```

**规则二：结果要简洁且对模型友好。** 查询数据库返回了 200 条记录，如果把原始 JSON 全文塞给模型，不仅浪费大量 token，还会因为上下文过长导致模型遗漏关键信息。结果应该**提炼关键字段**：

```python
# 不好：直接把数据库返回的完整对象扔给模型
def search_products_bad(keyword):
    return db.query(f"SELECT * FROM products WHERE name LIKE '%{keyword}%'")
    # 返回 200 条完整记录，每条约 30 个字段 → 数千行 JSON

# 好：只提取模型需要的关键字段
def search_products_good(keyword):
    rows = db.query_f"SELECT name, price, stock FROM products WHERE name LIKE '%{keyword}%'")
    # 只取三条最重要的信息
    return [
        {"name": r.name, "price": r.price, "in_stock": r.stock > 0}
        for r in rows[:5]  # 最多返回 5 条
    ]
```

**规则三：错误要优雅处理，不要崩溃。** 函数执行失败时，不要抛出异常终止流程，而是返回一个结构化的错误对象，让模型能理解并转述给用户：

```python
def safe_execute(func_name, args):
    try:
        result = FUNCTION_MAP[func_name](**args)
        return {"success": True, "data": result}
    except KeyError:
        return {"success": False, "error": f"工具 '{func_name}' 不存在"}
    except TypeError as e:
        return {"success": False, "error": f"参数类型错误：{e}"}
    except Exception as e:
        return {"success": False, "error": f"执行失败：{str(e)}"}
```

模型收到 `{"success": False, "error": "参数类型错误"}` 后，能自然地回复用户："抱歉，输入格式有误，请重新描述一下您的需求。"

### 试一试

**示例：多个工具调用串联——先查用户再查订单**

```python
import json
from openai import OpenAI

client = OpenAI()

# 定义两个工具：查用户信息 + 查订单
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_user_info",
            "description": "根据用户名查用户ID和会员等级。当需要获取用户身份信息时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string", "description": "用户名"}
                },
                "required": ["username"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_orders_by_user",
            "description": "根据用户ID查询该用户的所有订单。当需要查看某用户的订单列表时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "string", "description": "用户ID，如 U-001"}
                },
                "required": ["user_id"]
            }
        }
    }
]

# 模拟数据库
USER_DB = {"张三": {"id": "U-001", "level": "VIP"}, "李四": {"id": "U-002", "level": "普通"}}
ORDER_DB = {
    "U-001": [{"order_id": "ORD-101", "status": "已签收", "item": "MacBook Pro"}],
    "U-002": [{"order_id": "ORD-202", "status": "运输中", "item": "iPad"}]
}

def get_user_info(username):
    user = USER_DB.get(username)
    if not user:
        return {"error": f"未找到用户：{username}"}
    return user  # 返回 {"id": "U-001", "level": "VIP"}

def get_orders_by_user(user_id):
    orders = ORDER_DB.get(user_id, [])
    if not orders:
        return {"message": "该用户暂无订单"}
    # 精简结果：只保留关键字段
    return [{"oid": o["order_id"], "status": o["status"], "item": o["item"]} for o in orders]

FUNCTION_MAP = {"get_user_info": get_user_info, "get_orders_by_user": get_orders_by_user}

# 多轮工具调用循环
messages = [{"role": "user", "content": "张三有哪些订单？"}]
MAX_ROUNDS = 5       # 最多 5 轮，防止无限循环

for round_num in range(MAX_ROUNDS):
    print(f"\n--- 第 {round_num + 1} 轮 ---")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=tools
    )
    msg = response.choices[0].message

    if not msg.tool_calls:               # 没有工具调用，任务完成
        print(f"最终回答：{msg.content}")
        break

    messages.append(msg)

    for tc in msg.tool_calls:
        func_name = tc.function.name       # 当前轮要调用的函数名
        args = json.loads(tc.function.arguments)  # 解析参数
        print(f"  调用 {func_name}({args})")

        func = FUNCTION_MAP.get(func_name)
        if not func:
            result = {"error": f"未知工具：{func_name}"}
        else:
            result = func(**args)          # 执行函数

        print(f"  结果：{result}")
        messages.append({
            "role": "tool",
            "tool_call_id": tc.id,
            "content": json.dumps(result, ensure_ascii=False)
        })

else:
    print("达到最大轮次，任务未完成")
    # 输出：
    # --- 第 1 轮 ---
    #   调用 get_user_info({'username': '张三'})
    #   结果：{'id': 'U-001', 'level': 'VIP'}
    # --- 第 2 轮 ---
    #   调用 get_orders_by_user({'user_id': 'U-001'})
    #   结果：[{'oid': 'ORD-101', 'status': '已签收', 'item': 'MacBook Pro'}]
    # --- 第 3 轮 ---
    #   最终回答：张三（VIP会员）当前有 1 个订单：ORD-101（MacBook Pro），状态为已签收。
```

### ⚠️ 常见坑

- **坑 1：结果回传时忘记绑定 `tool_call_id`。** 如果模型同时调用了多个工具（并行调用），回传结果时丢失 `tool_call_id` 会导致模型无法匹配"这个结果对应哪个调用"，输出混乱甚至幻觉。正确做法：每次回传结果必须精确绑定 `tool_call_id` 为对应调用块的 `id` 字段。

- **坑 2：单轮循环中只处理第一个 `tool_call`。** `tool_calls` 是一个列表，模型可能在一次回复中同时调用多个工具（如并行查北京和上海的天气）。很多代码只写了 `tool_call = msg.tool_calls[0]`，丟掉了其余调用。正确做法：用 `for tc in msg.tool_calls` 遍历处理每一个。

- **坑 3：工具执行过程中抛出异常导致流程中断。** 网络超时、数据库宕机、参数类型错误——工具执行时异常很常见。如果抛出异常后不把错误信息回传给模型，流程就此中断，用户得不到任何反馈。正确做法：用 `try-except` 包裹每个函数调用，异常结果也封装为 `{"error": "..."}` 格式回传给模型。

### 进阶说明

**多轮调用中注意 Token 消耗。** 每轮对话都会累积历史消息，如果工具返回的数据量很大且轮次较多，`messages` 会迅速膨胀。实际项目建议监控累积 token 数，接近上限时做摘要压缩或截断历史。另外，**并行调用（Parallel Tool Calling）** 允许模型在一次回复中同时发起多个独立工具调用（如同时查北京和上海天气），能显著减少交互轮次和总延迟，是你的代码需要支持的场景。

📖 **知识扩展**：标准教材通常会涉及 **Pydantic / Zod 生成工具 Schema**——用代码定义类型模型，然后自动生成 JSON Schema，避免手写难以维护。Python 用 Pydantic 的 `BaseModel`，JS 用 Zod，能自动同步工具定义和类型约束。还应关注 **幂等性设计**——对于支付、退款等有副作用的操作，每次工具调用应携带 `idempotency_key`，防止重试导致重复扣款。

---

## ✅ 你已经学会了什么

- [ ] 我理解 Function Calling 不是模型执行代码，而是模型输出结构化 JSON，由我的程序执行函数
- [ ] 我能说出 Function Calling 四步工作流程：定义工具 → 发送请求 → 执行函数 → 回传结果
- [ ] 我能用 `tools` 参数（而不是已废弃的 `functions` 参数）定义工具清单并传给 API
- [ ] 我理解 `tool_calls` 的结构，能正确提取 `function.name` 和 `function.arguments`
- [ ] 我能写好工具描述的黄金三条：说清触发场景、说明返回值、排除误用场景
- [ ] 我知道参数 Schema 中用 `enum`、`minimum`/`maximum`、`required` 做约束
- [ ] 我能区分 `type: "string"`、`"number"`、`"integer"`、`"boolean"` 四种常用参数类型
- [ ] 我能用 `json.loads()` 正确解析 `arguments` 字符串，不会直接用下标访问
- [ ] 我能加入参数校验（必填项、类型、枚举值），不盲信模型输出
- [ ] 我知道函数执行出错时不抛异常，而是返回 `{"error": "原因"}` 回传给模型
- [ ] 我能正确构造 `role: "tool"` 消息回传结果，精确绑定 `tool_call_id`
- [ ] 我理解多轮调用的循环机制：模型可能需要先后调用多个工具完成一个复杂任务
- [ ] 我知道结果回传要简洁精炼，不把原始数据库返回的完整结构塞给模型
- [ ] 我能识别并行调用场景，用 `for` 循环处理 `tool_calls` 列表中的每个调用

---

## 📚 延伸阅读

- 想深入了解：搜索 "OpenAI Function Calling Guide" 官方文档（目前推荐 Responses API 下的工具调用）
- 跨平台对比：搜索 "Anthropic Claude Tool Use"、"DeepSeek Function Calling" 了解不同平台的实现差异
- Schema 自动生成：搜索 "Pydantic Function Calling" 或 "Zod OpenAI tools" 用代码类型定义自动生成 JSON Schema
- 高级模式：搜索 "ReAct Pattern"（推理+行动循环）和 "Plan-and-Execute"（先规划再执行）了解更复杂的 Agent 编排模式
- 安全设计：搜索 "tool calling idempotency" 了解幂等性设计，防止支付/退款等操作因重试而重复执行
- 并行优化：搜索 "Parallel Tool Calling" 了解如何让模型一次调用多个独立工具，减少交互延迟
