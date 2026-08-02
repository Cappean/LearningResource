# Agent 调试基础（Agent Debugging Fundamentals）

> 📌 **适用版本**：Python 3.10+，适用于 LangChain、LangGraph、OpenAI Agents SDK 等主流 Agent 框架
> 📖 **前置要求**：建议先学习大模型 API 调用和 Agent 基本架构（如 ReAct 模式），若无则本文件也可独立阅读

---

## 1. 日志记录（Logging）

### 💡 为什么需要日志记录？

假设你在开发一个客服 Agent，上线后用户反馈"问了几次物流就卡住不回了"。你打开服务器，面对几百次调用记录，却不知道 Agent 在哪一步出错——是 LLM 返回了空内容？是工具调用超时？还是 Planning（规划）环节输出了解析不了的格式？没有日志，你只能靠猜。日志记录（Logging）的本质是给 Agent 装上一套透明的"神经系统"：记录每一次 LLM 调用（Prompt + 返回）、每一次工具调用（输入参数 + 输出结果）、每一步推理选择（Thought），让你在事后可以逐帧回放 Agent 的整个执行过程。

在实际 Agent 开发中，从 `print()` 到结构化日志再到链路追踪，是一个逐步升级的过程。很多初学者停留在 `print()` 阶段，出了问题就加一句 `print`、重跑一遍，这在原型阶段勉强够用，但进入生产环境后就无法追溯历史请求了。

### 🔧 怎么用

**第一层：用 print() 快速调试**。在原型阶段，最简单的方式是在关键步骤加 print。优点是零依赖、极快上手；缺点是输出杂乱、无法按级别过滤、无法持久化。

**第二层：使用 Python 标准库 logging**。logging 模块提供日志级别（DEBUG / INFO / WARNING / ERROR）、输出目标（控制台 / 文件）、格式控制。这是 Agent 开发的基本配置。

**第三层：结构化日志**。用 JSON 格式输出每条日志，包含固定字段：timestamp、step_type（llm_call / tool_call / agent_thought）、input、output、duration_ms、status。结构化日志可以被 ELK（Elasticsearch + Logstash + Kibana）等工具索引和搜索，实现"搜一行日志即可定位某个用户某次请求的全过程"。

### 💻 试一试

```python
# 【可独立运行】演示三层日志演进：print -> logging -> 结构化日志

import logging
import json
import time
from datetime import datetime

# ============ 第一层：print 调试（原型阶段）============
def agent_v1(user_query):
    """最简单的Agent模拟，用print看执行过程"""
    print(f"收到用户问题：{user_query}")  # 记录用户输入
    response = f"关于'{user_query}'的回答..."  # 模拟LLM返回
    print(f"Agent返回：{response}")  # 记录最终输出
    return response

print("=== 第一层：print 调试 ===")
agent_v1("我的订单到哪里了")
# 输出：
# 收到用户问题：我的订单到哪里了
# Agent返回：关于'我的订单到哪里了'的回答...
# 缺点：无时间戳、无法区分级别、无法持久化

# ============ 第二层：logging 模块（标准做法）============
logging.basicConfig(
    level=logging.DEBUG,                    # 设置最低日志级别
    format='%(asctime)s [%(levelname)s] %(message)s',  # 格式：时间 + 级别 + 内容
    handlers=[
        logging.FileHandler('agent.log'),   # 输出到文件（持久化）
        logging.StreamHandler()             # 同时输出到控制台
    ]
)
logger = logging.getLogger('Agent')         # 创建一个名为'Agent'的日志记录器

def agent_v2(user_query):
    """使用logging记录Agent执行过程"""
    logger.info(f"用户请求：{user_query}")          # INFO级别：常规信息
    try:
        start = time.time()                         # 记录开始时间
        logger.debug("开始调用LLM...")               # DEBUG级别：调试细节
        time.sleep(0.1)                              # 模拟LLM调用耗时
        response = f"关于'{user_query}'的详细回答"
        elapsed = (time.time() - start) * 1000       # 计算耗时（毫秒）
        logger.info(f"LLM调用完成，耗时 {elapsed:.0f}ms")  # INFO：性能数据
        return response
    except Exception as e:
        logger.error(f"Agent执行失败：{e}")           # ERROR级别：异常信息
        raise

print("\n=== 第二层：logging 模块 ===")
agent_v2("我的订单到哪里了")
# 预期输出（控制台和agent.log文件同步记录）：
# 2026-08-02 10:30:15 [INFO] 用户请求：我的订单到哪里了
# 2026-08-02 10:30:15 [DEBUG] 开始调用LLM...
# 2026-08-02 10:30:15 [INFO] LLM调用完成，耗时 100ms

# ============ 第三层：结构化日志（生产级）============
class StructuredLogger:
    """生产级Agent日志器：输出JSON格式，便于搜索和分析"""
    def __init__(self, agent_name="main_agent"):
        self.agent_name = agent_name              # Agent名称
        self.session_id = f"sess_{int(time.time())}"  # 本次会话ID

    def _log(self, level, step_type, **kwargs):
        """内部方法：记录一条JSON格式的日志"""
        record = {
            "timestamp": datetime.now().isoformat(),  # 时间戳（ISO格式）
            "level": level,                          # 日志级别
            "agent": self.agent_name,                # 哪个Agent产生的
            "session_id": self.session_id,           # 关联到哪个会话
            "step_type": step_type,                  # 步骤类型：llm_call/tool_call/thought
            **kwargs                                 # 额外字段（input/output/duration等）
        }
        # 输出为紧凑JSON，方便机器解析；实际生产中写入文件或发送到ELK
        print(json.dumps(record, ensure_ascii=False))

    def log_llm_call(self, prompt, response, duration_ms, tokens):
        """记录一次LLM调用"""
        self._log("INFO", "llm_call",
                  prompt=prompt[:50] + "...",        # 只记录前50字，保护隐私
                  response_preview=response[:100],    # 只记录前100字
                  duration_ms=duration_ms,            # 调用耗时（毫秒）
                  tokens_used=tokens)                 # Token消耗量

    def log_tool_call(self, tool_name, args, result, duration_ms, success):
        """记录一次工具调用"""
        self._log("INFO" if success else "ERROR", "tool_call",
                  tool=tool_name,                     # 工具名称
                  args=str(args)[:100],               # 输入参数（截断）
                  result_preview=str(result)[:100],    # 返回结果（截断）
                  duration_ms=duration_ms,            # 工具调用耗时
                  success=success)                    # 是否成功

print("\n=== 第三层：结构化日志 ===")
slogger = StructuredLogger("customer_service_agent")
slogger.log_llm_call("用户问物流状态", "您的订单已从上海发出...", 320, 45)
slogger.log_tool_call("query_order", {"order_id": 12345}, {"status": "运输中"}, 150, True)
# 预期输出（JSON格式）：
# {"timestamp": "2026-08-02T10:30:15", "level": "INFO", "agent": "customer_service_agent",
#  "session_id": "sess_...", "step_type": "llm_call", "prompt": "用户问物流状态...",
#  "response_preview": "您的订单已从上海发出...", "duration_ms": 320, "tokens_used": 45}
# {"timestamp": "2026-08-02T10:30:16", "level": "INFO", "agent": "customer_service_agent",
#  "session_id": "sess_...", "step_type": "tool_call", "tool": "query_order", ...}
# 优势：可被 grep、ELK 等工具直接搜索，按 session_id 追踪完整执行链路
```

### ⚠️ 常见坑

- **坑 1：print() 泛滥成灾** — 开发阶段用 print() 没问题，但提交代码前必须替换为 logging。原因：print 输出到 stdout 不可控，无法按级别过滤，也不支持写入文件。正确做法：持续集成（CI/CD）中加入代码审查，禁止提交含 print 的调试代码到主分支。
- **坑 2：日志级别乱用** — 有人把所有日志都写成 INFO 级别，故障时在几万行日志中找一条错误信息如同大海捞针。正确做法：DEBUG 放开发期细节、INFO 放关键操作里程碑、WARNING 放可恢复异常、ERROR 放需要人工介入的失败。生产环境通常设置 INFO 及以上级别。
- **坑 3：敏感信息泄露** — 日志中直接记录用户的手机号、身份证、密码等敏感字段，造成安全合规风险。正确做法：日志输出前对敏感字段脱敏（如 `phone[:3] + "****" + phone[-4:]`），或干脆不记录敏感字段。

### 📖 知识扩展：日志轮转（Log Rotation）

生产环境中，Agent 日志会快速增长（一个繁忙的 Agent 每天可能产生数 GB 日志）。Python logging 提供 `RotatingFileHandler`：按文件大小轮转（如每个文件 50MB，保留 5 个历史文件）和 `TimedRotatingFileHandler`：按时间轮转（每天/每小时一个文件）。日志轮转防止磁盘被占满，同时保留历史日志供回溯分析。

---

## 2. 中间步骤可视化（Intermediate Step Visualization）

### 💡 为什么需要中间步骤可视化？

Agent 的典型执行过程通常包含 5-30 步 LLM 调用和工具调用。假设你写了一个数据查询 Agent，它需要先理解用户意图，再决定调用哪个工具，最后综合多轮查询结果生成答案。如果只在最后输出结果，中间某一步的工具调用返回了错误数据，你完全不知道。中间步骤可视化（Trace Visualization）把 Agent 的每一次思考（Thought）和每一次行动（Action）按时间线串联成"执行轨迹"，让你看清楚 Agent 到底是怎么得出结论的——这就像给 Agent 装了一个行车记录仪。

在 LangChain 生态中，`agent_executor.invoke` 时设置 `verbose=True` 就能在控制台看到每一步输出。但控制台文本对复杂推理不够直观，进阶做法是借助 LangSmith 或 LangFuse 的 Web UI，将执行轨迹渲染为一棵可交互的调用树（Trace Tree）。

### 🔧 怎么用

**入门用法：开启 verbose 模式**。大部分 Agent 框架内置了 `verbose=True` 参数，开启后会在控制台输出每一轮的 Thought、Action、Observation。

**进阶用法：自定义回调（Callback）**。通过回调机制在 Agent 的每个生命周期节点（on_llm_start / on_llm_end / on_tool_start / on_tool_end）插入自定义逻辑，将数据导出到可视化平台或本地文件。

### 💻 试一试

```python
# 【可独立运行】演示三种中间步骤可视化方式：内置verbose -> 自定义回调 -> 简单本地追踪

import time
import json

# ============ 方案一：模拟框架内置 verbose ============
class SimpleAgent:
    """模拟一个Agent的执行过程，展示verbose输出"""

    def __init__(self):
        self.steps = []  # 存储所有执行步骤

    def think(self, question):
        """模拟思考步骤"""
        thought = f"用户提问'{question}'，需要先查天气数据"
        self.steps.append({"type": "thought", "content": thought})  # 记录思考
        return thought

    def call_tool(self, tool_name, args):
        """模拟工具调用"""
        result = f"[{tool_name}] 返回：查询{args}的结果"
        self.steps.append({"type": "tool_call", "tool": tool_name, "args": args, "result": result})
        return result

    def answer(self, question):
        """模拟完整的Agent执行流程"""
        thought = self.think(question)                          # 第1步：思考
        data = self.call_tool("weather_api", "北京天气")        # 第2步：调用工具
        self.steps.append({"type": "final_answer",             # 第3步：综合回答
                           "content": f"基于{data}，回答: 北京今天晴天，25°C"})
        return self.steps

# 试用：观察Agent的中间步骤
agent = SimpleAgent()
trace = agent.answer("北京今天天气怎么样")
print("=== 中间步骤可视化（verbose 模式模拟）===")
for i, step in enumerate(trace):
    print(f"\n步骤 {i+1}: [{step['type']}]")  # 步骤序号 + 步骤类型
    if step['type'] == 'thought':
        print(f"  💭 {step['content']}")       # 思考内容
    elif step['type'] == 'tool_call':
        print(f"  🔧 调用 {step['tool']}({step['args']})")  # 工具调用
        print(f"  📥 {step['result']}")                       # 工具返回
    elif step['type'] == 'final_answer':
        print(f"  ✅ {step['content']}")       # 最终答案
# 预期输出：
# 步骤 1: [thought]
#   💭 用户提问'北京今天天气怎么样'，需要先查天气数据
# 步骤 2: [tool_call]
#   🔧 调用 weather_api(北京天气)
#   📥 [weather_api] 返回：查询北京天气的结果
# 步骤 3: [final_answer]
#   ✅ 基于[weather_api] 返回：查询北京天气的结果，回答: 北京今天晴天，25°C

# ============ 方案二：自定义回调 + 简版追踪器 ============
class TraceCollector:
    """本地中间步骤追踪器，模拟LangSmith等平台的核心功能"""
    def __init__(self):
        self.traces = []       # 存储所有执行记录
        self.trace_id = 0      # 追踪ID

    def new_trace(self, user_input):
        """开始一个新的追踪"""
        self.trace_id += 1     # 生成新ID
        trace = {
            "id": self.trace_id,
            "user_input": user_input,   # 用户输入
            "start_time": time.time(),  # 开始时间
            "steps": []                 # 步骤列表
        }
        self.traces.append(trace)
        return trace

    def add_step(self, trace, name, input_data, output_data, duration_ms):
        """向追踪中添加一个步骤"""
        trace["steps"].append({
            "name": name,                    # 步骤名（如 "LLM调用"）
            "input": str(input_data)[:300],  # 输入（截断到300字符）
            "output": str(output_data)[:300],# 输出（截断到300字符）
            "duration_ms": duration_ms       # 耗时
        })

    def print_trace_tree(self, trace):
        """将追踪渲染为树状结构（模拟调用树）"""
        print(f"\n📋 追踪 #{trace['id']}: {trace['user_input']}")
        for i, step in enumerate(trace["steps"]):
            indent = "  ├─" if i < len(trace["steps"]) - 1 else "  └─"
            print(f"{indent} [{step['duration_ms']}ms] {step['name']}")
            print(f"  │  输入: {step['input'][:50]}...")
            print(f"  │  输出: {step['output'][:50]}...")

# 试用：构建追踪树
collector = TraceCollector()
trace = collector.new_trace("帮我查一下北京天气和人口")
collector.add_step(trace, "LLM推理：确定意图", "帮我查一下北京天气和人口",
                   "需要查询天气+人口两个维度", 150)
collector.add_step(trace, "工具调用：weather_api", "city=北京",
                   '{"temp": 25, "condition": "晴"}', 200)
collector.add_step(trace, "工具调用：population_api", "city=北京",
                   '{"population": 21540000}', 180)
collector.add_step(trace, "LLM综合：生成回答", "天气数据+人口数据",
                   "北京今天晴，25°C，人口约2154万", 300)

print("\n=== 调用树可视化 ===")
collector.print_trace_tree(trace)
# 预期输出：
# 📋 追踪 #1: 帮我查一下北京天气和人口
#   ├─ [150ms] LLM推理：确定意图
#   │  输入: 帮我查一下北京天气和人口...
#   │  输出: 需要查询天气+人口两个维度...
#   ├─ [200ms] 工具调用：weather_api
#   │  输入: city=北京...
#   │  输出: {"temp": 25, "condition": "晴"}...
#   ├─ [180ms] 工具调用：population_api
#   │  输入: city=北京...
#   │  输出: {"population": 21540000}...
#   └─ [300ms] LLM综合：生成回答
#      输入: 天气数据+人口数据...
#      输出: 北京今天晴，25°C，人口约2154万...
```

### ⚠️ 常见坑

- **坑 1：verbose 在生产环境忘记关闭** — verbose 模式会在控制台输出完整的 Prompt 和工具参数，生产环境中不仅影响性能，还可能泄露敏感数据。正确做法：用环境变量控制：`verbose=(os.getenv("AGENT_VERBOSE", "0") == "1")`。
- **坑 2：追踪数据量爆炸** — 一个用户请求可能触发 30+ 次 LLM 调用，每次调用的完整 Prompt 都有几千 Token。如果全量记录，1 万次请求就能产生数十 GB 追踪数据。正确做法：抽样记录（如 1% 流量全量追踪），其余只记录元数据（耗时、成功/失败、Token 量）。
- **坑 3：只看不分析** — 装了追踪系统就当摆设，出问题时仍然用"猜"的方式定位。正确做法：建立"Trace First"的工作习惯——每次排查问题第一步就去追踪平台搜索对应的 session_id，沿着调用树逐节点检查。

### 📖 知识扩展：追踪工具对比（LangSmith vs LangFuse vs OpenTelemetry）

| 工具 | 类型 | 优势 | 适用场景 |
|------|------|------|----------|
| LangSmith | 商业SaaS | 与LangChain深度集成，开箱即用 | 小团队快速上手 |
| LangFuse | 开源/云 | 免费自部署，数据可控 | 对数据安全敏感的企业 |
| OpenTelemetry GenAI | 开源标准 | 厂商中立，可接入任何后端 | 已有OTel基础设施的团队 |

选型指南：如果使用 LangChain 框架且预算允许，用 LangSmith 最快上线；如果数据必须在公司内网，用 LangFuse 自部署；如果已有 OpenTelemetry 体系，按 GenAI 规范扩展 Tracing 即可。

---

## 3. 错误分析（Error Analysis）

### 💡 为什么需要错误分析？

Agent 的错误和传统程序不同——传统程序报异常就有堆栈跟踪（Stack Trace），一目了然；Agent 的错误往往是"静默失败"：它可能自信满满地给出了一个看似合理但完全错误的回答，或者陷入循环不断调用同一个工具，或者用幻觉编造的参数调用工具。没有错误分析（Error Analysis），你根本不知道 Agent 什么时候出的错、为什么出错。常见的 Agent 失败模式有四类：①**死循环**：Agent 在某个步骤反复调用同一个工具无法收敛；②**工具误用**：用错误的参数调用了正确的工具；③**幻觉参数**：编造了一个不存在的工具或参数去调用；④**上下文漂移**：随着多轮调用，Agent 渐渐"忘记"了最初的用户需求，开始回答无关内容。

### 🔧 怎么用

**模式识别法**：对失败历史做分类，建立错误模式库。比如发现 40% 的失败是因为工具返回格式变化导致解析失败——这就是一个需要优先修复的模式。

**最小复现法**：从失败 trace 中提取最小输入，反复重放（Replay）直到能稳定复现问题。能复现 = 能修复。

**评估驱动法**：对关键环节设定自动化 Check——比如"Agent 最终输出必须包含订单号"或"工具调用的参数必须在允许的枚举值内"。每次修改 Prompt 或代码后批量跑评估用例。

### 💻 试一试

```python
# 【可独立运行】演示Agent执行过程中的错误检测和分类

import json
import re
from collections import Counter

# ============ 错误模式检测器 ============
class AgentErrorDetector:
    """检测Agent执行中的常见错误模式"""

    def __init__(self):
        self.error_patterns = []   # 收集到的所有错误模式

    def detect_loop(self, steps):
        """检测死循环：同一个工具是否被连续调用了3次以上"""
        tools_called = []  # 记录工具调用序列
        for step in steps:
            if step["type"] == "tool_call":
                tools_called.append(step["tool"])  # 只收集工具名
        # 检查连续3次以上调用同一工具
        count = 1  # 当前连续次数
        for i in range(1, len(tools_called)):
            if tools_called[i] == tools_called[i-1]:
                count += 1
            else:
                count = 1  # 换了工具，重置计数
            if count >= 3:
                self.error_patterns.append({
                    "type": "loop",
                    "tool": tools_called[i],
                    "count": count,
                    "advice": f"工具'{tools_called[i]}}'被连续调用{count}次，建议检查工具返回是否满足停止条件"
                })
                return True  # 发现循环，立即返回
        return False

    def detect_hallucinated_args(self, step, valid_args):
        """检测幻觉参数：检查工具调用参数是否在合法范围内"""
        if step.get("args") is None:
            return False
        for key, value in step["args"].items():
            if key in valid_args:
                if value not in valid_args[key]:  # 参数值不在允许的枚举中
                    self.error_patterns.append({
                        "type": "hallucinated_arg",
                        "tool": step["tool"],
                        "param": key,
                        "value": value,
                        "valid_values": valid_args[key],
                        "advice": f"参数'{key}'使用了非法值'{value}'，允许的值：{valid_args[key]}"
                    })
                    return True
        return False

    def check_context_drift(self, original_intent, final_output):
        """检测上下文漂移：最终回答是否还关联原始意图"""
        # 简单检查：原始意图中的关键词是否出现在最终回答中
        intent_keywords = re.findall(r'[\u4e00-\u9fff]{2,}', original_intent)
        matched = [kw for kw in intent_keywords if kw in final_output]
        if len(matched) < len(intent_keywords) * 0.3:  # 匹配率低于30%
            self.error_patterns.append({
                "type": "context_drift",
                "original_intent": original_intent,
                "matched_keywords": matched,
                "advice": "Agent可能遗忘了用户原始意图，最终回答与问题关联度低"
            })
            return True
        return False

    def print_report(self):
        """打印错误分析报告"""
        if not self.error_patterns:
            print("✅ 未检测到已知错误模式")
            return
        print(f"\n⚠️ 检测到 {len(self.error_patterns)} 个错误模式：")
        for i, err in enumerate(self.error_patterns, 1):
            print(f"\n  {i}. [{err['type']}] 建议：{err['advice']}")

# ============ 场景一：检测死循环 ============
print("=== 场景一：死循环检测 ===")
detector = AgentErrorDetector()
loop_steps = [
    {"type": "thought", "content": "需要查询天气"},
    {"type": "tool_call", "tool": "weather_api", "args": {"city": "北京"}},
    {"type": "tool_call", "tool": "weather_api", "args": {"city": "北京"}},  # 重复#2
    {"type": "tool_call", "tool": "weather_api", "args": {"city": "北京"}},  # 重复#3 = 循环!
    {"type": "tool_call", "tool": "order_query", "args": {"id": 123}},
]
detector.detect_loop(loop_steps)
detector.print_report()
# 预期输出：
# ⚠️ 检测到 1 个错误模式：
#   1. [loop] 建议：工具'weather_api'被连续调用3次，建议检查工具返回是否满足停止条件

# ============ 场景二：检测幻觉参数 ============
print("\n=== 场景二：幻觉参数检测 ===")
detector2 = AgentErrorDetector()
# 定义了合法参数值的白名单
valid_args = {"city": ["北京", "上海", "广州"], "method": ["GET", "POST"]}
fake_step = {"type": "tool_call", "tool": "weather_api",
             "args": {"city": "火星", "method": "DELETE"}}  # 两个参数都不合法
detector2.detect_hallucinated_args(fake_step, valid_args)
detector2.print_report()
# 预期输出：
# ⚠️ 检测到 1 个错误模式：
#   1. [hallucinated_arg] 建议：参数'city'使用了非法值'火星'，允许的值：['北京', '上海', '广州']

# ============ 场景三：检测上下文漂移 ============
print("\n=== 场景三：上下文漂移检测 ===")
detector3 = AgentErrorDetector()
detector3.check_context_drift(
    original_intent="查询北京到上海的机票价格",  # 用户想查机票
    final_output="上海是中国最大的城市之一，拥有丰富的历史文化..."  # Agent在介绍城市
)
detector3.print_report()
# 预期输出：
# ⚠️ 检测到 1 个错误模式：
#   1. [context_drift] 建议：Agent可能遗忘了用户原始意图，最终回答与问题关联度低

# ============ 综合：对完整Trace做错误分析 ============
print("\n=== 综合错误分析 ===")
def analyze_trace(user_input, steps, final_output, valid_args_map):
    """对一次完整Agent执行做综合分析"""
    d = AgentErrorDetector()
    d.detect_loop(steps)                           # 检查1：有无死循环
    for step in steps:                             # 检查2：逐个步骤检查参数合法性
        if step["type"] == "tool_call":
            if step["tool"] in valid_args_map:
                d.detect_hallucinated_args(step, valid_args_map[step["tool"]])
    d.check_context_drift(user_input, final_output)  # 检查3：上下文漂移
    d.print_report()
    return d.error_patterns

# 测试一个复合错误场景
errors = analyze_trace(
    "查询深圳天气",
    [
        {"type": "tool_call", "tool": "weather", "args": {"city": "深圳"}},
        {"type": "tool_call", "tool": "weather", "args": {"city": "深圳"}},
        {"type": "tool_call", "tool": "weather", "args": {"city": "深圳"}},  # 循环
        {"type": "tool_call", "tool": "order", "args": {"status": "done"}},  # 参数不在白名单
    ],
    "中国的首都是北京，历史悠久...",  # 上下文漂移
    {"weather": {"city": ["北京", "上海", "广州"]}, "order": {"status": ["pending", "shipped"]}}
)
# 预期输出：同时检测到 loop、hallucinated_arg、context_drift 三种错误模式
```

### ⚠️ 常见坑

- **坑 1：只关注异常而不关注意外正确** — 很多人以为"没报错 = 没问题"。但 Agent 最常见的失败是返回了"看起来合理但实际错误"的内容（静默失败）。正确做法：为关键输出定义校验规则（regex / schema / LLM-as-Judge），在 Agent 返回后自动验证。
- **坑 2：错误分类太粗糙** — 把所有失败都归类为"LLM 输出不好"，不去区分是循环、幻觉、工具误用还是上下文漂移。正确做法：先建立错误分类体系，再按类别统计分布，优先修复占比最高的类别。
- **坑 3：修复一个错误引入新错误** — 修改 Prompt 来解决幻觉问题后，可能破坏了 Few-shot 范例的一致性，导致格式输出变差。正确做法：修复后对同样的测试集重新跑一遍，对比所有指标（不只是修复的那个）。

### 📖 知识扩展：评估驱动调试（Eval-driven Debugging）

企业级 Agent 团队的调试流程是：① 收集失败 Case → ② 提炼为评估用例（eval cases），包含输入 + 期望输出 + 校验规则 → ③ 修改代码/Prompt → ④ 对全部 eval cases 重放（replay）→ ⑤ 对比新旧版本在各维度的分数 → ⑥ 所有指标无退化才能上线。这避免了"按下葫芦浮起瓢"式的调试。评估工具推荐：LangSmith Evaluation（在线）、promptfoo（本地开源 CLI 工具）、Ragas（用于 RAG 场景的评估框架）。

---

## 4. 性能优化（Performance Optimization）

### 💡 为什么需要性能优化？

一个 Agent 处理一次请求可能调用 5-10 次 LLM、3-5 次工具——每次调用都有网络延迟（Latency）和 Token 成本。不优化的情况下，一次简单对话可能需要 8-15 秒，用户等得关掉页面；一天的 Token 费用可能上百元。性能优化（Performance Optimization）不是"照抄代码让 Agent 快一点"，而是先找到瓶颈在哪（LLM 推理太慢？工具调用串行太多？Cache 没用上？），再针对性地用并行化、缓存、模型选择等手段缩小瓶颈。

### 🔧 怎么用

**技巧一：并行化独立调用**。如果 Agent 需要同时查天气和查订单，这两个工具调用之间没有依赖，应该并行发起而非串行等待。Python 中可使用 `asyncio.gather()` 或线程池。

**技巧二：LLM 调用的响应缓存**。相同的 Prompt 在短时间内可能被反复调用（不同用户问类似问题），用 Prompt 的 hash 作为 key 缓存响应，可节省 Token 费用和延迟。注意设置合理的过期时间，避免用户拿到过时答案。

**技巧三：精简 Prompt + 选择合适模型**。把 System Prompt 中不必要的"礼貌用语"和冗长描述砍掉，改用更小的模型（如 Claude Haiku、GPT-4o-mini）处理简单环节（分类、格式化），只在复杂推理环节用大模型。

### 💻 试一试

```python
# 【可独立运行】演示Agent性能优化的三个关键技术

import time
import hashlib
import asyncio

# ============ 技巧一：并行化工具调用 ============
def query_weather(city):
    """模拟查询天气（耗时500ms）"""
    time.sleep(0.5)  # 模拟网络延迟
    return f"{city}：晴，25°C"

def query_order(order_id):
    """模拟查询订单（耗时400ms）"""
    time.sleep(0.4)  # 模拟网络延迟
    return f"订单#{order_id}：运输中"

def serial_execution(city, order_id):
    """串行执行：先查天气，再查订单"""
    start = time.time()
    weather = query_weather(city)   # 等500ms
    order = query_order(order_id)   # 再等400ms
    elapsed = (time.time() - start) * 1000
    return {"weather": weather, "order": order, "total_ms": elapsed}

# 试用串行
result_serial = serial_execution("北京", 12345)
print(f"串行耗时：{result_serial['total_ms']:.0f}ms")  # 预期：约900ms = 500 + 400

async def async_query_weather(city):
    """异步查天气"""
    await asyncio.sleep(0.5)  # 模拟异步网络调用
    return f"{city}：晴，25°C"

async def async_query_order(order_id):
    """异步查订单"""
    await asyncio.sleep(0.4)  # 模拟异步网络调用
    return f"订单#{order_id}：运输中"

async def parallel_execution(city, order_id):
    """并行执行：同时发起天气和订单查询"""
    start = time.time()
    # asyncio.gather 同时启动两个协程，两者并行等待
    weather, order = await asyncio.gather(
        async_query_weather(city),   # 同时发起，不互相等待
        async_query_order(order_id)  # 同时发起，不互相等待
    )
    elapsed = (time.time() - start) * 1000
    return {"weather": weather, "order": order, "total_ms": elapsed}

# 试用并行
result_parallel = asyncio.run(parallel_execution("北京", 12345))
print(f"并行耗时：{result_parallel['total_ms']:.0f}ms")  # 预期：约500ms（取最大值）
# 优化效果：从约900ms降到约500ms，节省约44%的响应时间

# ============ 技巧二：LLM响应缓存 ============
class LLMCache:
    """基于PromptHash的LLM响应缓存"""

    def __init__(self, ttl_seconds=300):
        self.cache = {}           # {hash: (response, timestamp)}
        self.ttl = ttl_seconds    # 缓存有效期（秒）

    def _hash(self, prompt, model):
        """基于Prompt内容和模型名生成哈希值"""
        content = f"{model}||{prompt}"  # 拼接模型名和Prompt
        return hashlib.md5(content.encode()).hexdigest()  # MD5哈希

    def get(self, prompt, model):
        """从缓存获取响应，过期或无缓存时返回None"""
        key = self._hash(prompt, model)              # 计算哈希
        if key not in self.cache:
            return None                               # 缓存未命中
        response, timestamp = self.cache[key]
        if time.time() - timestamp > self.ttl:       # 检查是否过期
            del self.cache[key]                       # 清理过期缓存
            return None
        return response                               # 返回缓存响应

    def set(self, prompt, model, response):
        """将响应存入缓存"""
        key = self._hash(prompt, model)  # 计算哈希
        self.cache[key] = (response, time.time())  # 存储：内容 + 当前时间戳

# 试用缓存
cache = LLMCache(ttl_seconds=10)  # 10秒有效期
prompt = "翻译：Hello World"
model = "gpt-4o-mini"

# 第一次调用（缓存未命中）
t1 = time.time()
cached = cache.get(prompt, model)
if cached is None:
    result = "你好，世界"  # 模拟实际LLM调用
    cache.set(prompt, model, result)
    print(f"第1次：缓存未命中，模拟LLM调用，结果='{result}'，耗时{(time.time()-t1)*1000:.0f}ms")

# 第二次调用（缓存命中）
t2 = time.time()
cached = cache.get(prompt, model)
if cached is not None:
    print(f"第2次：缓存命中！结果='{cached}'，耗时{(time.time()-t2)*1000:.0f}ms")
# 预期：第1次模拟LLM调用（有延迟），第2次缓存命中（几乎0延迟）

# ============ 技巧三：性能剖析器 ============
class AgentProfiler:
    """记录Agent每一步的耗时，生成性能报告"""
    def __init__(self):
        self.metrics = []  # 存储所有步骤的耗时记录

    def record(self, step_name, duration_ms, tokens=0):
        """记录一个步骤的耗时"""
        self.metrics.append({
            "step": step_name,            # 步骤名称
            "duration_ms": duration_ms,   # 耗时（毫秒）
            "tokens": tokens              # Token消耗量
        })

    def report(self):
        """打印性能剖析报告"""
        if not self.metrics:
            print("无性能数据")
            return
        total_time = sum(m["duration_ms"] for m in self.metrics)  # 总耗时
        total_tokens = sum(m["tokens"] for m in self.metrics)     # 总Token
        print(f"\n📊 性能报告（总耗时 {total_time}ms，总Token {total_tokens}）")
        print(f"{'步骤':<20} {'耗时':>8} {'占比':>8} {'Token':>8}")
        print("-" * 50)
        for m in sorted(self.metrics, key=lambda x: -x["duration_ms"]):
            pct = (m["duration_ms"] / total_time * 100) if total_time > 0 else 0
            print(f"{m['step']:<20} {m['duration_ms']:>5}ms {pct:>6.0f}% {m['tokens']:>6}")

# 试用剖析器
profiler = AgentProfiler()
profiler.record("LLM推理：意图识别", 120, 50)     # 120ms, 50 tokens
profiler.record("工具调用：weather_api", 350, 0)   # 350ms（网络IO），0 tokens
profiler.record("工具调用：order_query", 280, 0)   # 280ms（网络IO），0 tokens
profiler.record("LLM综合：生成回答", 500, 120)     # 500ms，120 tokens
profiler.report()
# 预期输出：
# 📊 性能报告（总耗时 1250ms，总Token 170）
# 步骤                 耗时    占比    Token
# --------------------------------------------------
# LLM综合：生成回答      500ms    40%    120
# 工具调用：weather_api  350ms    28%      0
# 工具调用：order_query  280ms    22%      0
# LLM推理：意图识别      120ms    10%     50
# （可据此定位瓶颈：LLM生成占总耗时40%，工具调用合计占50%）
```

### ⚠️ 常见坑

- **坑 1：盲目并行化** — 有些工具调用之间有依赖关系（比如先查城市代码、再用代码查天气），强行并行会失败。正确做法：用有向无环图（DAG）建模步骤依赖——无依赖的步骤才能并行；把并行化方案画成图，确认每对并行的步骤确实无数据依赖。
- **坑 2：缓存过度导致数据过期** — LLM 缓存中放了 1 小时的 TTL，用户看到的是 1 小时前的机票价格。正确做法：按数据时效性分层缓存——事实性数据（公司简介）TTL 可设数小时，实时数据（库存、价格）TTL 应设秒级或不缓存。
- **坑 3：用小模型做复杂推理** — 为省钱把需要多步推理的环节也换成 mini 模型，结果输出质量崩塌，修复成本远超省下的 Token 费。正确做法：性能优化不牺牲准确率——简单环节（分类、格式化）用小模型，复杂推理环节保留强模型；用评估数据验证切换模型后的效果。

### 📖 知识扩展：异步 Agent 架构与流式输出

**异步架构**：在 Web 服务中，Agent 调用应使用异步（`async/await`）而非同步阻塞模式，避免一个请求阻塞整个事件循环。工具调用同样应使用异步 HTTP 客户端（如 `aiohttp`）发请求。

**流式输出（Streaming）**：让 LLM 边生成边返回结果（而非等全部生成完再返回），用户在 0.5 秒内就能看到第一个词，感知延迟大幅降低。大多数 LLM API 的 `stream=True` 参数可开启。

**模型组合策略对照表**：
| 任务复杂度 | 推荐模型 | 成本 | 延迟 |
|------------|----------|------|------|
| 简单分类/格式化 | GPT-4o-mini / Claude Haiku | 极低 | 快（~200ms） |
| 常规对话/信息提取 | GPT-4o / Claude Sonnet | 中等 | 中（~500ms） |
| 复杂推理/代码生成 | GPT-4 / Claude Opus | 高 | 慢（~2s） |

策略：在 Agent pipeline 中根据不同环节的需要动态选择模型，而非全程使用同一个模型。

---

## ✅ 你已经学会了什么

用这份清单逐项自我检验，确认每个知识点都已掌握：

- [ ] 我能从 print() → logging → 结构化日志三层递进，为 Agent 搭建生产级日志系统
- [ ] 我理解 DEBUG / INFO / WARNING / ERROR 四级日志的使用场景，知道生产环境该设哪一档
- [ ] 我知道日志轮转的重要性，能设置按大小或按时间的日志轮转策略
- [ ] 我能通过 verbose 模式和自定义回调实现 Agent 中间步骤的可视化
- [ ] 我理解调用树（Trace Tree）的概念，能看懂 LangSmith / LangFuse 中的执行轨迹
- [ ] 我能识别 Agent 的四种常见失败模式：死循环、工具误用、幻觉参数、上下文漂移
- [ ] 我能用模式识别法和最小复现法定位 Agent 错误的根因
- [ ] 我理解评估驱动调试（Eval-driven Debugging）的工作流，知道为什么"修一个 Bug 要跑全部 Case"
- [ ] 我能用 asyncio.gather() 并行化无依赖的工具调用
- [ ] 我能实现基于 Prompt Hash 的 LLM 响应缓存，理解按数据时效性分层设置 TTL
- [ ] 我能用性能剖析器（Profiler）找到 Agent 的性能瓶颈
- [ ] 我理解模型组合策略：简单环节用小模型省钱，复杂环节用大模型保质量
- [ ] 我知道 LangSmith / LangFuse / OpenTelemetry 三大追踪工具的定位和选型差异

---

## 📚 延伸阅读

- 想实现生产级追踪：搜索 "OpenTelemetry GenAI Semantic Conventions"、"LangSmith Tracing"
- 想深入了解错误复现：搜索 "Agent Replay"、"Trace Replay 最佳实践"
- 想建立评估体系：搜索 "promptfoo"、"Ragas 评估框架"、"LLM-as-Judge"
- 想学习高级性能优化：搜索 "Agent Token 优化"、"LLM 推理加速"、"Speculative Decoding"
- 相关知识点：LLM API 调用（见对应文件）、Agent 架构设计（见对应文件）
- 实战方向：为你开发的 Agent 接入 LangFuse，搭建完整的 Trace → Error → Alert 闭环
