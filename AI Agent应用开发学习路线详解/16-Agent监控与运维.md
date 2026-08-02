# Agent 监控与运维（Agent Monitoring & Operations）

> 📌 **适用版本**：Python 3.10+，LangSmith SDK ≥ 0.1，各可观测平台 API 均兼容（LangSmith / Langfuse / OpenTelemetry）
> 📖 **前置要求**：需已掌握 Agent 基础开发（Function Calling、多轮对话、工具调用），建议先了解 HTTP 请求和 JSON 结构的基本概念

---

## 一、LangSmith

### 为什么需要它

> 💡 **为什么需要 LangSmith？**

你花两周开发了一个 Agent，它能调用搜索引擎、查数据库、发邮件，本地测试各项功能都正常。上线第一天就收到用户反馈："Agent 查天气时说上海今天下雪"，而实际是 28 度晴天。你去代码里翻日志，只有一行 `[INFO] LLM call completed`，完全看不出模型到底收到了什么输入、返回了什么输出，更无法知道是搜索工具返回了错误数据还是模型产生了幻觉（Hallucination）。LangSmith（LangChain 官方推出的可观测性平台）解决了这个"过程不可见"的问题——它自动记录每次 LLM 调用的完整链路（Trace），包括输入消息、模型回复、工具调用、每步耗时和 Token 消耗，让你像看"慢动作回放"一样诊断 Agent 的每一次决策。

### 怎么用

LangSmith 接入分三步：注册获取 API Key → 设置环境变量 → 自动追踪。

**第一步：获取 API Key。** 访问 [smith.langchain.com](https://smith.langchain.com) 注册账号，进入 Settings → API Keys → Create API Key，保存密钥（格式为 `lsv2_pt_xxx`）。

**第二步：安装 SDK 并设置环境变量。** LangSmith 通过环境变量自动激活追踪，无需修改业务代码：

```bash
pip install langsmith openai
```

```bash
# 设置环境变量（写入 ~/.bashrc 或系统环境变量以持久化）
export LANGSMITH_TRACING=true                    # 开启追踪
export LANGSMITH_API_KEY="lsv2_pt_你的密钥"       # API 密钥
export LANGSMITH_PROJECT="my-agent"             # 项目名，用于组织追踪记录
```

**第三步：使用 `@traceable` 装饰器手动追踪自定义函数。** 如果不用 LangChain，可以通过 `@traceable` 标记你想追踪的函数：

```python
from langsmith import traceable
from openai import OpenAI

client = OpenAI()

# @traceable 标记函数后，调用自动记录输入、输出、耗时
@traceable(run_type="tool", name="search_knowledge")  # run_type 标记为工具类
def search_knowledge(query: str) -> str:
    """模拟知识库检索"""
    return f"关于'{query}'的检索结果：LangSmith 支持全链路追踪。"

@traceable(run_type="chain", name="agent-pipeline")   # 最外层标记为 chain 类
def agent_respond(user_input: str) -> str:
    # 先调用工具
    context = search_knowledge(user_input)
    # 再调用 LLM
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": f"使用以下上下文回答：{context}"},
            {"role": "user", "content": user_input}
        ]
    )
    return response.choices[0].message.content

# 触发一次运行，LangSmith 会自动记录完整链路
result = agent_respond("什么是可观测性？")
print(result)
# 输出：可观测性是指...（同时 LangSmith 后台已生成一条完整 Trace）
```

运行后打开 LangSmith 控制台的 Tracing 页面，你会看到一条完整的 Trace 树：最外层是 `agent-pipeline`（Chain），里面嵌套了 `search_knowledge`（Tool）和一次 OpenAI 调用（LLM）。每个节点的输入、输出、耗时、Token 消耗都会呈现。

**查看 Trace 的三个关键区域：**
- **Details 面板**：看完整的 run tree（调用树），每一层展开可以看到实际的输入/输出数据
- **Messages 面板**：看发给模型的原始 prompt 和模型的 raw response
- **Feedback 面板**：给这次运行打分（thumbs up/down），用于后续质量评估

### 试一试

**示例：LangSmith 追踪多步 Agent 完整链路**

```python
import time
from langsmith import traceable
from openai import OpenAI

client = OpenAI()

# 工具 1：搜索（标记为 tool 类型）
@traceable(run_type="tool", name="web-search")
def search_web(topic: str) -> str:
    """模拟网络搜索"""
    time.sleep(0.5)                     # 模拟网络延迟
    return f"搜索结果：{topic} 是 2025 年发布的技术标准。"

# 工具 2：格式化（标记为 tool 类型）
@traceable(run_type="tool", name="text-formatter")
def format_text(raw_text: str, style: str) -> str:  # style 参数模拟格式选项
    """模拟文本格式化"""
    if style == "summary":              # 摘要模式
        return f"[摘要] {raw_text[:50]}..."
    return f"[{style}] {raw_text}"      # 其他格式

# Agent 主流水线（最外层标记为 chain 类型）
@traceable(run_type="chain", name="research-agent")
def run_agent(question: str) -> str:
    # 步骤 1：搜索信息
    search_result = search_web(question)       # 触发子 span
    # 步骤 2：格式化搜索结果
    formatted = format_text(search_result, "summary")  # 触发另一个子 span
    # 步骤 3：LLM 总结
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "用一句话总结以下信息。"},
            {"role": "user", "content": formatted}
        ]
    )
    return response.choices[0].message.content  # 最终输出

# 执行 Agent
print(run_agent("Agent 可观测性"))
# 输出：一句话总结...（LangSmith 后台可见三层嵌套的 Trace 树）
# Trace 结构：research-agent → [web-search, text-formatter, ChatOpenAI]
```

### ⚠️ 常见坑

- **坑 1：`LANGSMITH_TRACING=true` 在生产环境忘记关闭导致高昂费用。** LangSmith 按 Trace 数量收费。如果在生产环境全量开启，每天数十万次调用会产生大量费用。正确做法：开发/调试阶段开启，生产环境按采样比例开启（如 10% 流量）或仅在排查问题时临时开启。

- **坑 2：环境变量名混乱导致追踪不工作。** 旧教程用 `LANGCHAIN_TRACING_V2` 和 `LANGCHAIN_API_KEY`，新版用 `LANGSMITH_TRACING` 和 `LANGSMITH_API_KEY`。两个命名体系 SDK 都兼容，但混用（如设置了 `LANGSMITH_API_KEY` 却不设置 `LANGSMITH_TRACING`）会导致追踪不生效。正确做法：统一使用 `LANGSMITH_*` 前缀。

- **坑 3：追踪数据中包含敏感信息且未脱敏。** `@traceable` 默认记录函数的全部输入和输出，如果参数中包含用户的 API Key、手机号等敏感数据，会被完整上传到 LangSmith 云端。正确做法：使用 `@traceable` 的 `hide_inputs` 和 `hide_outputs` 参数对敏感字段做隐藏，或在上传前做脱敏处理。

### 进阶说明

LangSmith 不止是追踪工具，它还内置了 **在线评估（Online Evaluation）** 能力——你可以在 Trace 上运行自动评分脚本（如用 LLM-as-Judge 评估回答质量），并设置告警规则在质量评分下降时自动通知。此外，LangSmith 的 **Playground** 功能支持在同一界面测试不同 Prompt 版本的效果差异，是 Prompt 迭代的利器。

📖 **知识扩展**：LangSmith 的替代品 **Langfuse**（开源，可自托管）和 **Arize Phoenix**（开源，侧重 Embedding 可视化）在社区中使用广泛。OpenTelemetry 作为跨框架的追踪标准协议，也在 LLM 可观测领域逐渐普及，许多团队选择在 OpenTelemetry 之上自建追踪体系以统一传统服务和 AI 服务的监控。

---

## 二、日志分析

### 为什么需要它

> 💡 **为什么需要日志分析？**

用户投诉"Agent 刚才给我推荐了一个 5000 块的课程，但我只问了一句'Python 难吗'"。你翻遍了代码找不到问题在哪——因为 Agent 经历了 6 轮思考、3 次工具调用、两次 LLM 回答，而你只记录了最终的输出文本。日志分析（Log Analysis）的核心价值在于**全链路结构化记录**：不仅是"结果是什么"，还包括"每一步的输入输出是什么""哪个工具返回了什么数据""LLM 的 completion token 是多少"。没有结构化的过程日志，排查 Agent 问题就像在黑暗中摸索——你只知道"出事了"，但不知道"在哪一步出的事"。

### 怎么用

日志分析的关键不是"多打 print"，而是**结构化输出**和**关键节点埋点**。

**层级一：使用 Python 标准 logging 模块建立基础日志体系。**

```python
import logging
import json

# 配置日志格式和级别
logging.basicConfig(
    level=logging.INFO,                                      # 生产环境建议 INFO
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    handlers=[logging.FileHandler('agent.log'), logging.StreamHandler()]  # 同时写文件和屏幕
)
logger = logging.getLogger("agent")

# 在关键节点打印结构化日志
def call_llm(prompt: str) -> str:
    logger.info("LLM_CALL_START | prompt_length=%d", len(prompt))  # 百分比格式更高效
    # ... 调用 LLM
    logger.info("LLM_CALL_DONE | tokens=%d | latency_ms=%d", 150, 820)
    return "response"

def execute_tool(tool_name: str, args: dict) -> dict:
    logger.info("TOOL_CALL | tool=%s | args=%s", tool_name, json.dumps(args, ensure_ascii=False))
    # ... 执行工具
    logger.info("TOOL_RESULT | tool=%s | result_size=%d | success=%s", tool_name, 256, True)
    return {"data": "result"}
```

**层级二：结构化 JSON 日志。** 纯文本日志难以搜索和分析。生产环境推荐输出 JSON 格式日志，方便后续用 grep / ELK / 日志平台解析：

```python
import logging
import json
import time

class JSONFormatter(logging.Formatter):
    """输出 JSON 格式的结构化日志"""
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "event": record.getMessage(),         # 事件类型
            "module": record.name,
            "extra": getattr(record, "extra_data", {})  # 附加数据
        }
        return json.dumps(log_entry, ensure_ascii=False)

logger = logging.getLogger("agent")
handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logger.addHandler(handler)
logger.setLevel(logging.INFO)

# 使用时附加结构化数据
def agent_step(step_name: str, input_data: dict, output_data: dict):
    record = logging.LogRecord(
        name="agent", level=logging.INFO,
        pathname="", lineno=0, msg=step_name, args=(), exc_info=None
    )
    record.extra_data = {                            # 附加结构化数据
        "input": input_data,
        "output": output_data,
        "latency_ms": 230
    }
    logger.handle(record)
```

**层级三：日志的搜索与过滤技巧。** 日志量大时，高效的过滤是关键：

```bash
# 只看错误级别的日志
grep '"level":"ERROR"' agent.log

# 只看某个工具调用的记录
grep '"tool":"web-search"' agent.log | head -20

# 统计不同事件的频次
grep -oP '"event":"[^"]+"' agent.log | sort | uniq -c | sort -rn
```

### 试一试

**示例：多节点 Agent 的结构化日志记录**

```python
import logging, json, time

# 配置 JSON 格式日志
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s',                     # 交由 handler 格式化
    handlers=[logging.FileHandler('agent_trace.log', encoding='utf-8')]
)
logger = logging.getLogger("multi-agent")     # logger 名称用于区分不同模块

def log_event(event: str, **kwargs):
    """统一的结构化日志方法"""
    logger.info(json.dumps({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),  # 可读时间戳
        "event": event,                                    # 事件名
        **kwargs                                           # 扩展字段
    }, ensure_ascii=False))

class SimpleAgent:
    def think(self, user_input: str) -> dict:
        log_event("THINK_START", input=user_input)      # 思考开始
        # 模拟 LLM 思考
        decision = {"tool": "search", "query": user_input}
        log_event("THINK_DONE", decision=decision,       # 思考完成
                  tokens_used=42)
        return decision

    def act(self, decision: dict) -> str:
        log_event("ACT_START", tool=decision["tool"],    # 执行开始
                  query=decision["query"])
        # 模拟工具执行
        result = f"关于 {decision['query']} 的检索结果"
        log_event("ACT_DONE", tool=decision["tool"],     # 执行完成
                  result_len=len(result), success=True)
        return result

    def respond(self, result: str) -> str:
        log_event("RESPOND_START", context_len=len(result))  # 回复开始
        # 模拟 LLM 回复
        response = f"基于以下信息回答：{result}"
        log_event("RESPOND_DONE", response_len=len(response),  # 回复完成
                  tokens_total=195)
        return response

    def run(self, user_input: str) -> str:
        log_event("AGENT_RUN", input=user_input)         # Agent 运行开始
        decision = self.think(user_input)                # Think 阶段
        result = self.act(decision)                      # Act 阶段
        response = self.respond(result)                  # Respond 阶段
        log_event("AGENT_DONE", output=response)          # Agent 运行完成
        return response

agent = SimpleAgent()
agent.run("什么是日志分析？")
# 输出文件 agent_trace.log 包含 8 条结构化 JSON 日志条目
# 每条依次为：AGENT_RUN → THINK_START → THINK_DONE → ACT_START → ACT_DONE
#            → RESPOND_START → RESPOND_DONE → AGENT_DONE
```

### ⚠️ 常见坑

- **坑 1：只记日志不设日志级别导致磁盘爆满。** 全量 DEBUG 日志（每条 LLM 响应的完整内容 + 每次工具调用的大段数据）在日调用量 10 万次时一天就能产生几百 MB 甚至几个 GB 的日志。正确做法：按环境分级——开发环境 DEBUG、生产环境 INFO、关键错误 WARNING 以上，同时设置日志轮转（Log Rotation，如每天切一个文件、最多保留 7 天）。

- **坑 2：日志格式不统一导致搜索困难。** 有的日志用空格分隔，有的用冒号，有的用中文，搜索时需要写多个正则表达式。正确做法：从一开始就用结构化的键值对格式，统一字段命名如 `event`、`tool`、`latency_ms`、`tokens`，避免自由文本。

- **坑 3：没有为日志关联 Trace ID。** 一次用户请求可能触发多个 Agent 步骤、跨越多个微服务，如果没有统一的 Trace ID 串联这些步骤，排查时就需要手动拼接。正确做法：每次 Agent 运行入口生成一个 UUID 作为 Trace ID，所有后续日志都携带此 ID。

---

## 三、性能监控

### 为什么需要它

> 💡 **为什么需要性能监控？**

你的 Agent 上线两周后，用户逐渐变多。某天中午突然发现 Slack 群里炸了——"Agent 回复要等 30 秒""一直在转圈圈"。你登录服务器一看 CPU 正常、内存正常，不知道瓶颈在哪。性能监控（Performance Monitoring）的核心就是**持续采集 Agent 运行时的关键指标**，让你能回答三个问题：Agent 现在健康吗？哪些环节最慢？趋势是在变好还是变坏？

### 怎么用

性能监控的核心是**埋点 → 采集 → 可视化 → 告警**四个环节。对于 Agent 应用，需要关注的指标与传统 Web 服务不同：

**Agent 专属关键指标：**

| 指标 | 含义 | 告警建议 |
|------|------|---------|
| 端到端延迟（p50/p95/p99） | 从用户提问到 Agent 回复的总时间 | p95 > 30s 告警 |
| 首字延迟（TTFT, Time To First Token） | 用户看到第一个字的等待时间 | TTFT > 3s 告警 |
| LLM 推理耗时 | 每次 LLM 调用的耗时 | 单次 > 10s 告警 |
| 工具调用耗时 | 每次工具执行的耗时 | 单次 > 5s 告警 |
| Token 消耗/请求 | 每次请求的输入+输出 Token 数 | 单次 > 10K 告警 |
| 工具成功率 | 工具调用成功次数 / 总次数 | < 95% 告警 |
| Agent 任务成功率 | 最终成功完成任务的比例 | < 90% 告警 |
| 步数/请求 | 一次请求的思考-行动循环数 | 均值 > 8 告警 |

**基础实现：在代码中埋点并输出指标。**

```python
import time
import statistics

class AgentMetrics:
    """轻量级 Agent 性能指标收集器"""
    def __init__(self):
        self.latencies = []          # 端到端延迟列表
        self.llm_durations = []      # LLM 调用耗时列表
        self.tool_durations = []     # 工具调用耗时列表
        self.tool_results = []       # 工具调用成功/失败记录
        self.token_counts = []       # Token 消耗列表

    def record_llm_call(self, duration_ms: float, tokens: int):
        self.llm_durations.append(duration_ms)   # 记录 LLM 耗时
        self.token_counts.append(tokens)         # 记录 Token 消耗

    def record_tool_call(self, duration_ms: float, success: bool):
        self.tool_durations.append(duration_ms)  # 记录工具耗时
        self.tool_results.append(success)        # 记录工具成功/失败

    def record_end_to_end(self, duration_ms: float):
        self.latencies.append(duration_ms)       # 记录端到端延迟

    def summary(self) -> dict:
        """输出当前指标摘要"""
        return {
            "avg_latency_ms": statistics.mean(self.latencies) if self.latencies else 0,
            "p95_latency_ms": sorted(self.latencies)[int(len(self.latencies)*0.95)] if self.latencies else 0,
            "avg_llm_duration_ms": statistics.mean(self.llm_durations) if self.llm_durations else 0,
            "avg_tool_duration_ms": statistics.mean(self.tool_durations) if self.tool_durations else 0,
            "tool_success_rate": sum(self.tool_results)/len(self.tool_results) if self.tool_results else 1.0,
            "avg_tokens_per_request": statistics.mean(self.token_counts) if self.token_counts else 0,
        }

# 使用示例
metrics = AgentMetrics()

start = time.time()
# ... 模拟 Agent 运行 ...
time.sleep(0.5)  # 模拟 LLM 调用
metrics.record_llm_call(500, 320)  # 500ms，320 token
time.sleep(0.3)  # 模拟工具调用
metrics.record_tool_call(300, True)  # 300ms，成功
metrics.record_end_to_end((time.time() - start) * 1000)

print(metrics.summary())
# 输出：{'avg_latency_ms': 约 800, 'p95_latency_ms': 约 800, 'avg_llm_duration_ms': 500.0,
#        'avg_tool_duration_ms': 300.0, 'tool_success_rate': 1.0, 'avg_tokens_per_request': 320.0}
```

### 试一试

**示例：Agent 运行中实时采集性能指标并输出报告**

```python
import time, random

class MonitoredAgent:
    def __init__(self):
        self.metrics = AgentMetrics()    # 复用上面的指标收集器

    def _call_llm(self, prompt: str) -> str:
        """带埋点的 LLM 调用"""
        start = time.time()
        # 模拟 LLM 调用（实际项目中替换为真实 API 调用）
        time.sleep(random.uniform(0.3, 0.8))        # 模拟随机延迟
        tokens = random.randint(100, 500)            # 模拟 Token 数

        self.metrics.record_llm_call(
            (time.time() - start) * 1000,            # 转换为毫秒
            tokens
        )
        return "模拟回复"

    def _call_tool(self, tool_name: str) -> dict:
        """带埋点的工具调用"""
        start = time.time()
        # 模拟工具执行
        time.sleep(random.uniform(0.1, 0.5))        # 模拟工具延迟
        success = random.random() > 0.05             # 95% 成功率

        self.metrics.record_tool_call(
            (time.time() - start) * 1000,
            success
        )
        return {"tool": tool_name, "success": success, "data": "模拟数据"}

    def run(self, task: str, steps: int = 3) -> str:
        """运行 Agent 并采集全流程指标"""
        start = time.time()
        for i in range(steps):                        # 模拟多步 Agent 循环
            self._call_llm(f"step {i+1}: {task}")     # Think 阶段
            self._call_tool(f"tool_{i+1}")            # Act 阶段
        self.metrics.record_end_to_end((time.time() - start) * 1000)
        return "任务完成"

# 运行 5 次模拟请求
agent = MonitoredAgent()
for run_id in range(5):
    agent.run(f"分析请求 #{run_id+1}")
    print(f"运行 #{run_id+1} 指标：", agent.metrics.summary())
    # 输出：
    # 运行 #1 指标：{'avg_latency_ms': 约 2500, 'p95_latency_ms': 约 2500, ...}
    # ... 每次运行的指标累加变化
```

### ⚠️ 常见坑

- **坑 1：只监控端到端延迟而不拆分各环节耗时。** 端到端延迟 8 秒，如果只看这个数字，你会怀疑 LLM 太慢，但实际可能是某个工具调用超时占了 6 秒。正确做法：对 LLM 推理、每个工具调用、上下文构造等环节分别埋点，用"节点耗时分布"定位真正瓶颈。

- **坑 2：告警阈值一刀切不顾场景。** 同样是"延迟 10 秒"，对闲聊 Agent 需要 P0 报警，对复杂数据分析 Agent 可能完全正常。正确做法：按 Agent 任务类型分级设置延迟告警——简单任务（闲聊/翻译）阈值低，复杂任务（长文档分析/多步推理）阈值高。

- **坑 3：只采集指标不设大盘导致"数据有但看不到"。** 代码里埋了指标但每次都是 print 到控制台然后消失，出问题时根本没有历史数据对照。正确做法：把指标推送到 Prometheus / Grafana 或云监控平台，建立实时大盘，保留至少 7 天历史数据用于趋势分析。

---

## 四、错误追踪

### 为什么需要它

> 💡 **为什么需要错误追踪？**

你的 Agent 在凌晨 2 点因为一次 LLM 返回 JSON 格式错误而崩溃，第二天早上你醒来发现有 300 条用户投诉。传统错误处理（`try-except` 打印错误然后继续）只能告诉你"出了什么错"，但无法告诉你"这个错误在哪个上下文下发生的""输入是什么导致了这个错误""同样的错误之前出现过多少次"。错误追踪（Error Tracking）让你不仅能捕获异常，还能**关联异常发生的上下文信息、统计同类错误的频次、发现复现模式**。

### 怎么用

错误追踪分三个层次：捕获异常 → 丰富上下文 → 聚合分析。

**层次一：异常捕获并附加上下文。** 不应该只记录 `str(e)`，而要同时记录引发异常的输入数据：

```python
import traceback
import json

def safe_agent_step(step_name: str, **context):
    """带错误追踪的 Agent 步骤包装器"""
    try:
        # 实际的 Agent 逻辑放在这里
        result = _do_agent_work(context)
        return result
    except Exception as e:
        # 构造包含完整上下文的错误记录
        error_record = {
            "event": "AGENT_ERROR",
            "step": step_name,                        # 错误发生的步骤
            "error_type": type(e).__name__,            # 异常类型
            "error_message": str(e),                   # 异常消息
            "traceback": traceback.format_exc(),        # 完整堆栈
            "context": context,                        # 发生时的上下文
            "user_input": context.get("user_input", "N/A")  # 用户输入
        }
        print(json.dumps(error_record, ensure_ascii=False, indent=2))
        return {"error": str(e), "step": step_name}   # 优雅降级
```

**层次二：错误分类与计数。** 追踪错误不仅为了记录，更为了发现模式：

```python
from collections import defaultdict
import time

class ErrorTracker:
    """简易错误追踪器"""
    def __init__(self):
        self.error_counts = defaultdict(int)           # 按类型计数的错误
        self.recent_errors = []                        # 最近 N 个错误的详情

    def record(self, error_type: str, step: str, detail: str):
        key = f"{error_type}@{step}"                   # 组合键：类型@步骤
        self.error_counts[key] += 1
        self.recent_errors.append({
            "time": time.strftime("%H:%M:%S"),          # 发生时间
            "type": error_type,
            "step": step,
            "detail": detail[:200]                      # 截取前 200 字
        })
        # 只保留最近 100 条
        if len(self.recent_errors) > 100:
            self.recent_errors.pop(0)

    def top_errors(self, n: int = 5) -> list:
        """返回 Top N 最频繁的错误"""
        return sorted(self.error_counts.items(), key=lambda x: x[1], reverse=True)[:n]

tracker = ErrorTracker()

# 模拟多次错误
for i in range(5):
    tracker.record("JSONDecodeError", "parse_llm_output", "Expecting ',' delimiter")
for i in range(2):
    tracker.record("TimeoutError", "tool_call", "Connection timed out")

top = tracker.top_errors()
print("Top 错误：")
for (key, count) in top:
    print(f"  {key}: {count} 次")
# 输出：
# Top 错误：
#   JSONDecodeError@parse_llm_output: 5 次
#   TimeoutError@tool_call: 2 次
```

### 试一试

**示例：带错误追踪和处理策略的 Agent 执行器**

```python
import traceback, json, time

class RobustAgent:
    def __init__(self):
        self.tracker = ErrorTracker()       # 复用前面的错误追踪器

    def call_llm_with_retry(self, prompt: str, max_retries=3) -> str:
        """带重试和错误追踪的 LLM 调用"""
        for attempt in range(max_retries):
            try:
                # 模拟 LLM 调用
                if attempt < 2:                              # 前两次模拟失败
                    raise ValueError("Invalid JSON response")  # 模拟 JSON 解析错误
                return f"LLM 回复：{prompt[:20]}..."          # 第三次成功

            except Exception as e:
                error_type = type(e).__name__                # 获取错误类型名
                self.tracker.record(error_type, "llm_call", str(e))
                print(f"LLM 调用失败（第 {attempt+1} 次）：{e}")
                time.sleep(0.5)                              # 重试前等待

        return "抱歉，暂时无法处理您的请求。"                # 重试全部失败，友好降级

    def call_tool_safe(self, tool_name: str, args: dict) -> dict:
        """带错误追踪的工具调用"""
        try:
            # 模拟工具执行
            if tool_name == "broken_tool":                    # 模拟某个工具坏掉了
                raise ConnectionError("数据库连接失败")
            return {"status": "ok", "data": f"{tool_name}({args}) executed"}
        except Exception as e:
            error_type = type(e).__name__
            self.tracker.record(error_type, f"tool:{tool_name}", str(e))
            print(f"工具 {tool_name} 调用失败：{e}")
            return {"status": "error", "message": str(e)}    # 返回错误对象，不抛异常

    def run(self, task: str) -> str:
        # 步骤 1：LLM 思考
        thought = self.call_llm_with_retry(task)
        # 步骤 2：工具调用
        tool_result = self.call_tool_safe("broken_tool", {"task": task})
        print(f"错误统计：{dict(self.tracker.tracker.error_counts)}")
        # 输出：错误统计：{'ValueError@llm_call': 2, 'ConnectionError@tool:broken_tool': 1}
        return f"{thought} | 工具结果：{tool_result}"

agent = RobustAgent()
agent.run("帮我查一下天气")
```

### ⚠️ 常见坑

- **坑 1：只捕获 `Exception` 却忽略了 LLM 输出层面的"静默错误"。** 如果 LLM 返回了 `choices[0].message.content` 但内容是胡说八道（幻觉），代码层面没有任何异常，但业务层面是错的。正确做法：对 LLM 输出加验证层——如果是 JSON 检查格式合法性，如果是事实性内容用另一个 LLM 做事实性校验。

- **坑 2：错误追踪时记录完整 prompt 导致日志膨胀和安全风险。** 每次错误都记录完整的 prompt（可能包含几千字的上下文 + 用户输入），10 次错误就能生成几十 MB 日志。正确做法：记录 prompt 摘要（如 `prompt_length=3200` 或截取前 100 字作为样本），仅在必要时才展开完整内容。

- **坑 3：Agent 多步调用中一处出错后没有恢复策略。** Agent 进行到第 4 步工具调用时出错，直接抛出异常结束——前面 3 步已经消耗了 Token 但没有产出有效结果。正确做法：在 Agent 循环中为每步独立设置 try-except，单步失败后给模型一次自我修正的机会（如把错误信息回传让模型换一种方式重试），而非整体崩溃。

---

## 五、A/B 测试

### 为什么需要它

> 💡 **为什么需要 A/B 测试？**

你改了一行 Prompt——从"回复要详细"改成"回复要简洁专业"，本地测试感觉效果不错，就全量上线了。结果第二天一看数据：用户留存率下降了 15%，因为"简洁"变成了"敷衍"。A/B 测试（A/B Testing）让你在上线前或小范围验证时**科学对比两个版本的效果**——不是凭直觉判断"哪个更好"，而是用真实数据和统计显著性来判断。对于 LLM 应用，A/B 测试不只是"改个按钮颜色看点击率"，而是关乎 Prompt 调整、模型切换、工具配置等技术变更对最终用户体验的实际影响。

### 怎么用

A/B 测试的标准流程：假设 → 分流 → 采集 → 对比 → 决策。

**第一步：制定假设和评估指标。** 明确你对比什么、用什么指标衡量：

| 假设 | 对照组 (A) | 实验组 (B) | 主指标 | 辅助指标 |
|------|-----------|-----------|--------|---------|
| 简短 Prompt 提高响应速度 | 原 Prompt | 精简 Prompt | 端到端延迟 | 用户满意度 |
| 新模型降低 Token 成本 | GPT-4o | GPT-4o-mini | 单次请求成本 | 回答准确率 |
| 增加工具提高任务成功率 | 2 个工具 | 4 个工具 | 任务完成率 | 平均步数 |

**第二步：用户级流量分流。** 关键原则：同一个用户在整个实验期间始终看到同一个版本（基于用户 ID 哈希固定分配），避免用户看到 A 版后又看到 B 版造成体验不一致：

```python
import hashlib

def get_variant(user_id: str, experiment_id: str, ratio: float = 0.5) -> str:
    """基于用户 ID 哈希的稳定流量分割"""
    # 将 user_id + experiment_id 拼接后哈希
    hash_input = f"{experiment_id}:{user_id}".encode()
    hash_val = int(hashlib.md5(hash_input).hexdigest(), 16) % 100  # 0~99
    return "B" if hash_val < ratio * 100 else "A"    # B 组对应 ratio 比例的流量

# 示例：user_001 始终被分到 A 组
print(get_variant("user_001", "prompt-v2-test"))  # 输出：A 或 B（同用户始终相同）
print(get_variant("user_002", "prompt-v2-test"))  # 可能不同
```

**第三步：对两组用户使用不同的 Prompt/模型配置并采集指标：**

```python
PROMPTS = {
    "A": "你是一个详细的客服助手，回答尽量全面。",      # 对照组：详细 Prompt
    "B": "你是一个简洁的客服助手，用最少的字解决问题。"   # 实验组：简洁 Prompt
}

class ABTestAgent:
    def __init__(self):
        self.results = {"A": [], "B": []}  # 记录每组的结果

    def respond(self, user_id: str, question: str) -> str:
        variant = get_variant(user_id, "prompt-v2-test", ratio=0.5)  # 50% 流量到 B
        system_prompt = PROMPTS[variant]          # 选择对应的 Prompt

        # 模拟 LLM 调用并采集指标
        import random
        response_len = len(system_prompt) + random.randint(20, 100)
        latency = random.uniform(0.2, 0.6) if variant == "B" else random.uniform(0.5, 1.0)

        # 记录指标
        self.results[variant].append({
            "user": user_id,
            "response_length": response_len,
            "latency": latency
        })
        return f"[{variant}组] {'简洁回复' if variant == 'B' else '详细回复'}"

# 运行实验
agent = ABTestAgent()
for uid in [f"user_{i:03d}" for i in range(100)]:  # 100 个用户
    agent.respond(uid, "如何退款？")

# 查看 A/B 组的指标差异
import statistics
for variant in ["A", "B"]:
    results = agent.results[variant]
    avg_len = statistics.mean(r["response_length"] for r in results)
    avg_lat = statistics.mean(r["latency"] for r in results)
    print(f"{variant}组 (n={len(results)})：平均长度={avg_len:.1f}，平均延迟={avg_lat:.2f}s")
# 输出：
# A组 (n=50)：平均长度=约 80，平均延迟=约 0.75s
# B组 (n=50)：平均长度=约 70，平均延迟=约 0.40s
```

### 试一试

**示例：带置信度判断的 A/B 实验分析器**

```python
import hashlib, random, math
from collections import defaultdict

def hash_variant(user_id: str, experiment: str) -> str:
    """稳定分流"""
    h = int(hashlib.md5(f"{experiment}:{user_id}".encode()).hexdigest(), 16) % 100
    return "B" if h < 50 else "A"

class ExperimentRunner:
    def __init__(self):
        self.data = {"A": [], "B": []}  # 记录每次请求的核心指标

    def run_request(self, user_id: str) -> float:
        """模拟一次请求，返回任务完成评分（0~1）"""
        variant = hash_variant(user_id, "model-test")
        # 模拟：B 组（新模型）稍好一点
        base_score = 0.75 if variant == "B" else 0.70          # B 组基准更高
        noise = random.uniform(-0.1, 0.1)                      # 随机噪声
        score = min(1.0, max(0.0, base_score + noise))          # 限制在 0~1
        self.data[variant].append(score)
        return score

    def analyze(self) -> dict:
        """简单分析 A/B 结果"""
        result = {}
        for variant in ["A", "B"]:
            scores = self.data[variant]
            if not scores:
                continue
            mean = sum(scores) / len(scores)                     # 均值
            # 计算标准差
            variance = sum((s - mean) ** 2 for s in scores) / len(scores)
            std = math.sqrt(variance)                            # 标准差
            result[variant] = {
                "count": len(scores),
                "mean": round(mean, 4),                          # 保留 4 位小数
                "std": round(std, 4)
            }
        # 计算提升幅度和置信判断
        if "A" in result and "B" in result:
            improvement = (result["B"]["mean"] - result["A"]["mean"]) / result["A"]["mean"] * 100
            result["verdict"] = (
                "B 显著优于 A" if improvement > 5 else
                "B 略优于 A" if improvement > 0 else
                "A 优于 B"
            )
            result["improvement_pct"] = round(improvement, 2)
        return result

# 运行实验
runner = ExperimentRunner()
for i in range(500):                                    # 500 次请求
    runner.run_request(f"user_{i:04d}")

analysis = runner.analyze()
print(json.dumps(analysis, ensure_ascii=False, indent=2))
# 输出：
# {
#   "A": {"count": 约 250, "mean": 约 0.70, "std": 约 0.06},
#   "B": {"count": 约 250, "mean": 约 0.75, "std": 约 0.06},
#   "verdict": "B 略优于 A",
#   "improvement_pct": 约 7.14
# }
```

### ⚠️ 常见坑

- **坑 1：按请求而非按用户分流。** 如果对每次请求随机分配 A/B 组而非按用户固定，同一个用户可能第一次看到 A 版的详细回答，第二次看到 B 版的敷衍回答，体验混乱且数据被污染（用户行为受两次不一致体验影响）。正确做法：始终基于用户 ID 哈希确定分组，确保单用户在实验期内始终看到同一版本。

- **坑 2：实验期间频繁查看结果并提前下结论。** A/B 测试的数据存在波动，样本量不足时偶然的差异看起来像"显著结果"，但实际上只是随机噪声。正确做法：预先确定样本量目标（如每个变体至少 200 个用户）和实验周期（如至少 3 天），到达目标后再分析，不要在实验中途因"看起来 B 更好"就提前终止。

- **坑 3：只关注一个指标而忽略代价。** B 版 Prompt 让用户满意度提升了 5%，但 Token 消耗增加了 40% 导致成本翻倍，整体 ROI（投资回报率）反而是负的。正确做法：同时监控质量指标（满意度、完成率）和成本指标（Token 消耗、延迟），综合决策而不是只看单一指标。

### 进阶说明

A/B 测试的进阶模式包括 **Canary 发布（金丝雀部署）** 和 **Shadow Testing（影子测试）**。Canary 发布是先让 5% 用户看到新版本，无问题后逐步扩大到 25% → 50% → 100%；Shadow Testing 是让新版本在后台静默运行（用户看不到），只记录结果用于评估，等评估通过后再上线。这两种模式比全量 A/B 测试风险更低，是生产环境推荐的安全上线策略。

📖 **知识扩展**：标准教材通常会涉及 **LLM-as-Judge**（用大模型做自动评分）和 **离线评估数据集构建**。离线评估是上线前的安全阀——用 15~20 条典型测试用例组成"黄金数据集"，每次 Prompt 变更后先跑一遍看评分是否下降。工具方面，**Braintrust**、**promptfoo** 等平台提供了从管 Prompt 到管实验的一站式方案。**统计检验**（如 t 检验判断显著性、p < 0.05 阈值）在严谨的 A/B 实验中是必过的关卡。

---

## ✅ 你已经学会了什么

- [ ] 我能注册 LangSmith 并配置环境变量，用 `@traceable` 装饰器追踪自定义 Agent 函数
- [ ] 我能看懂 LangSmith Trace 树的结构——区分 Chain、Tool、LLM 三种 run_type
- [ ] 我理解 LangSmith 的 Trace、Span、Feedback 三个核心概念
- [ ] 我能用 Python logging 模块输出结构化 JSON 格式的日志，而非纯文本
- [ ] 我知道日志应包含 Trace ID 以便串联一次请求的全部步骤
- [ ] 我理解 Agent 专属的性能指标：TTFT、端到端延迟、工具成功率、步数/请求
- [ ] 我能用 Prometheus 风格的 Histogram 和 Counter 采集 Agent 运行指标
- [ ] 我知道告警阈值应该按 Agent 任务复杂度和业务级别分类设置
- [ ] 我能在 Agent 每个步骤中嵌入错误追踪，记录错误类型、上下文和发生频次
- [ ] 我理解 LLM 的"静默错误"（幻觉）——代码不报错但内容错误，需要独立验证
- [ ] 我能用用户 ID 哈希实现 A/B 流量分流，确保单用户稳定看到同一版本
- [ ] 我知道 A/B 实验的核心三指标：质量分、延迟、成本，需综合判断
- [ ] 我理解 Canary 发布和 Shadow Testing 的区别和应用场景

---

## 📚 延伸阅读

- 想深入了解：搜索 "LangSmith 官方文档"（smith.langchain.com/docs）获取最新的追踪与评估功能
- 替代工具对比：搜索 "Langfuse vs LangSmith vs Arize Phoenix" 了解不同可观测平台的选型差异
- 大规模监控：搜索 "OpenTelemetry LLM Instrumentation" 了解如何用标准协议统一 Agent 和传统服务的监控
- 可视化看板：搜索 "Grafana LLM Dashboard" 了解 Agent 专属监控面板的构建方法
- 自动评估：搜索 "LLM-as-Judge" 了解如何用大模型自动评估另一个大模型的回答质量
- 实验平台：搜索 "Braintrust AI" 和 "promptfoo" 了解专业的 Prompt 版本管理与 A/B 实验工具
- 统计基础：搜索 "t-test A/B testing statistical significance" 了解如何严谨判断实验结论是否可信
