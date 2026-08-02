
# MetaGPT框架详解（MetaGPT Framework Deep Dive）

> 📌 **适用版本**：MetaGPT 0.8+ (2025-2026 主线版本)，Python 3.10+，建议配合 OpenAI GPT-4o / DeepSeek-V3 等模型使用
> 📖 **前置要求**：建议先阅读「Agent核心概念」「LangChain/LangGraph 基础」「Prompt Engineering 基础」；需了解 Python 异步编程（async/await）基本用法

---

## 一、MetaGPT 架构（MetaGPT Architecture）

> 💡 **为什么需要理解 MetaGPT 架构？**

假设你要用 Agent 自动开发一个"库存管理系统"。如果用 LangChain 从头搭建，你需要手动设计每个 Agent 的角色定义、消息传递协议、任务依赖关系、输出格式校验——工作量巨大且容易出错。MetaGPT 把软件开发行业的 SOP（Standard Operating Procedure，标准作业流程）固化为框架设计：定义好产品经理、架构师、工程师等角色后，它们会自动像真实团队一样协作——PRD（产品需求文档）→ 架构设计 → 任务拆分 → 代码实现 → 质量审查，每一步的输入输出格式都是预设的。不先理解这个架构，你写了代码都不知道为什么 Agent 在某个环节卡住了。

> 💡 **怎么用**

MetaGPT 的架构包含四个核心抽象概念和三层设计：

**四个核心抽象概念：**

1. **Environment（环境）**：所有 Agent 共享的工作空间。它维护一个全局消息总线（Message Bus），所有角色通过 Environment 发布和订阅消息。这是多 Agent 之间唯一的通信通道。

2. **Role（角色）**：每个 Agent 是一个 Role 实例。Role 定义了四个要素：
   - `name`：角色标识（如 "Alice"）
   - `profile`：角色描述和职责（如"初级 Python 开发者"）
   - `goal`：角色目标（如"编写高质量、可维护的代码"）
   - `constraints`：行为约束（如"只能使用标准库"）

3. **Action（行动）**：Role 能执行的具体操作，封装为一个 Action 类。每个 Action 内部包含一个 Prompt 模板，调用 LLM 后返回结果。例如 `WritePRD`（写需求文档）、`WriteCode`（写代码）、`RunTests`（跑测试）。

4. **Message（消息）**：Role 之间通信的数据载体，包含 `content`（内容）、`role`（发送者）、`cause_by`（由哪个 Action 触发）。通过 `cause_by` 可以串联多步 SOP 流程。

**三层架构设计：**

```
┌──────────────────────────────────────────────────────┐
│                   角色层（Role Layer）                 │
│  ProductManager │ Architect │ Engineer │ QA Engineer  │
│      每个角色定义 name / profile / goal / constraints  │
├──────────────────────────────────────────────────────┤
│                   任务层（Task Layer）                  │
│  Action 1（WritePRD）→ Action 2（DesignArch）          │
│  → Action 3（WriteCode）→ Action 4（RunTests）         │
│      层级通过 Workflow 类编排，支持 DAG 有向无环图        │
├──────────────────────────────────────────────────────┤
│                   执行层（Execution Layer）             │
│  LLM 调用管理 │ 记忆存储 │ 消息路由 │ 配置管理           │
│      提供模型适配、Token 统计、日志记录等基础设施         │
└──────────────────────────────────────────────────────┘
```

📖 **知识扩展：MetaGPT 与其他 Agent 框架的架构对比**

| 特性 | MetaGPT | LangChain Agent | CrewAI |
|------|---------|-----------------|--------|
| **设计哲学** | SOP 驱动、软件开发全流程 | 通用 Agent 工具链 | 轻量多 Agent 协作 |
| **角色定义** | 四要素（name/profile/goal/constraints），面向 SDLC（Software Development Lifecycle，软件开发生命周期） | 自由定义，无预设模板 | 角色 + 目标 + 背景故事 |
| **消息通信** | 全局消息总线 + `cause_by` 链 | 无内置消息总线，需手动管理 | 顺序执行 + 委托 |
| **工作流编排** | DAG 有向无环图 + SOP 硬编码 | LangGraph 状态图 | 线性流水线 |
| **适用场景** | 自动化软件开发、需求到代码 | 通用 Agent 应用 | 角色扮演、简单协作 |

**选型指南**：如果你的场景是"从需求文本自动生成完整软件项目"，MetaGPT 是最佳选择；如果你需要灵活自定义 Agent 流程，优先 LangChain + LangGraph；如果只需要 3-5 个 Agent 的轻量协作，CrewAI 更简单。

> 💡 **试一试**

下面用一个简化的 MetaGPT 架构模拟代码，展示四个核心抽象概念如何协同工作：

```python
# 示例：MetaGPT 核心抽象概念 —— Environment / Role / Action / Message 的模拟实现
# 本示例展示了消息如何在角色之间通过环境传递

import time
from dataclasses import dataclass, field
from typing import List

# === 1. Message（消息）—— 角色间通信的数据载体 ===
@dataclass
class Message:
    """消息类：Role 之间传递信息的标准格式"""
    content: str         # 消息内容
    role: str            # 发送者名称
    cause_by: str = ""   # 由哪个 Action 触发，用于串联 SOP 流程


# === 2. Action（行动）—— 封装一次 LLM 调用或工具操作 ===
class Action:
    """行动类：定义 Role 可执行的具体操作"""
    def __init__(self, name: str, prompt_template: str):
        self.name = name                # 行动名称：如 "WritePRD"
        self.prompt = prompt_template   # Prompt 模板，调用 LLM 时填充

    async def run(self, context: str):
        """执行行动 —— 模拟 LLM 调用，实际开发中使用 self.llm.aask(prompt)"""
        # 实际：result = await self.llm.aask(filled_prompt)
        result = f"[模拟 {self.name}] 基于上下文 "{context[:30]}..." 生成结果"
        print(f"  🎬 Action [{self.name}] 执行完成")
        return result


# === 3. Environment（环境）—— 全局消息总线 ===
class Environment:
    """环境类：管理所有 Role，提供消息发布/订阅/路由"""
    def __init__(self):
        self.roles = {}           # 注册的所有角色 {name: Role}
        self.history: List[Message] = []  # 全局消息历史

    def add_role(self, role):
        """向环境中注册一个角色"""
        self.roles[role.name] = role
        role.env = self  # 将环境引用注入角色
        print(f"  ✅ 角色 [{role.name}] 已注册到环境")

    def publish_message(self, msg: Message):
        """发布消息到全局总线，所有角色都能监听到"""
        self.history.append(msg)
        print(f"  📨 [{msg.role}] 发布消息：{msg.content[:50]}...")


# === 4. Role（角色）—— Agent 本体 ===
class Role:
    """角色类：定义 Agent 的职责、目标、约束和行为"""
    def __init__(self, name: str, profile: str, goal: str, constraints: str):
        self.name = name                        # 角色名
        self.profile = profile                  # 角色描述
        self.goal = goal                        # 角色目标
        self.constraints = constraints          # 行为约束
        self.actions = []                       # 角色可执行的 Action 列表
        self.env: Environment = None            # 所属环境引用
        self._watch_list = []                   # 订阅的消息类型

    def set_actions(self, actions: List[Action]):
        """配置角色可执行的行动列表"""
        self.actions = actions
        print(f"  🔧 [{self.name}] 已绑定 {len(actions)} 个 Action")

    def _watch(self, action_names: List[str]):
        """订阅特定 Action 产生的消息 —— 实现角色间松耦合协作"""
        self._watch_list = action_names

    async def run(self, input_msg: Message = None):
        """角色主循环：收到消息 → 选择行动 → 执行 → 发布结果"""
        print(f"\n🔹 [{self.name}] 开始工作（{self.profile}）")
        print(f"   目标：{self.goal}")

        # 遍历自己绑定的所有 Action
        last_result = ""
        for action in self.actions:
            # 检查是否应该响应当前消息类型
            if input_msg and self._watch_list:
                if input_msg.cause_by not in self._watch_list:
                    continue  # 不是本角色关注的消息，跳过

            # 执行 Action
            last_result = await action.run(input_msg.content if input_msg else "")
            # 发布结果消息
            result_msg = Message(
                content=last_result,
                role=self.name,
                cause_by=action.name,
            )
            self.env.publish_message(result_msg)

        print(f"  ✅ [{self.name}] 工作完成\n")
        return last_result


# === 使用示例：模拟一个简单的开发团队 ===
async def main():
    # 创建共享环境
    env = Environment()

    # 创建产品经理角色
    pm = Role(
        name="Alice",
        profile="资深产品经理，擅长需求分析",
        goal="写出清晰完整的产品需求文档",
        constraints="聚焦功能需求，避免过度设计",
    )
    pm.set_actions([
        Action("WritePRD", "根据需求：{context}，编写产品需求文档"),
    ])

    # 创建工程师角色
    dev = Role(
        name="Bob",
        profile="全栈开发工程师",
        goal="根据 PRD 编写高质量 Python 代码",
        constraints="使用 Python 标准库，代码需包含注释",
    )
    dev.set_actions([
        Action("WriteCode", "根据 PRD：{context}，编写完整的代码实现"),
    ])

    # 注册角色到环境
    env.add_role(pm)
    env.add_role(dev)

    # 启动流程：用户需求 → 产品经理 → 工程师
    print("=" * 60)
    print("  MetaGPT 团队启动：开发一个命令行计算器")
    print("=" * 60)

    user_req = Message(
        content="开发一个命令行计算器，支持加减乘除四则运算，能处理除零错误",
        role="User",
        cause_by="UserInput",
    )

    # 产品经理先执行
    await pm.run(user_req)
    # 工程师根据环境中的消息执行
    await dev.run(env.history[-1])

# 运行模拟（注释掉因为需要 asyncio.run）
# import asyncio
# asyncio.run(main())
print("代码演示完成：请在实际环境中运行 asyncio.run(main()) 查看效果")
print("预期输出：Alice 生成 PRD → Bob 根据 PRD 生成代码")
```

> ⚠️ **常见坑**

- **坑 1：混淆 Role 和 Action 的职责边界** — 初学者常把"写代码"的逻辑直接写在 Role 的 `run()` 方法里，而不是封装为 Action。正确做法是：Role 只定义"谁来做"（身份、目标），Action 定义"怎么做"（具体步骤）。这样 Action 可以跨角色复用（如"写单元测试"这个 Action 可以同时绑给 QA 和 Engineer）。

- **坑 2：忘记在 `_watch()` 中订阅消息类型** — 如果不设置 `_watch()`，角色会响应所有消息，导致分工混乱。正确做法是：每个角色明确声明自己关注哪些 Action 的输出，比如 Engineer 应 `_watch(["WritePRD", "DesignArch"])` 只关注需求文档和架构设计，不关注测试报告。

- **坑 3：Environment 未注入到 Role** — 如果手动创建 Role 后忘记调用 `env.add_role()`，角色的 `self.env` 为 None，发布消息时会报错。正确做法是：始终通过 `env.add_role(role)` 注册角色，框架会自动注入环境引用。

> 💡 **进阶说明：MetaGPT 的配置系统**

MetaGPT 通过 `config.yaml` 或代码中的 `Config` 对象统一管理所有配置项，包括模型选择、API 密钥、角色开关、Token 限制等。实际开发中的标准配置流程如下：

```python
# MetaGPT 配置示例（实际开发用）
# from metagpt.config import Config
# config = Config.default()
# config.llm.api_key = "sk-xxx"        # API 密钥
# config.llm.model = "gpt-4o"          # 模型选择
# config.max_tokens = 4000             # 最大 Token
# config.include_roles = ["Engineer"]  # 只启用特定角色，加速执行
```

---

## 二、软件开发 Agent（Software Development Agents）

> 💡 **为什么需要软件开发 Agent？**

传统软件开发流程是"产品经理写 PRD → 架构师画设计图 → 工程师写代码 → 测试工程师写用例"，每个环节都需要不同专业的人参与。MetaGPT 将这个流程中的每个角色都实现为一个 Agent，实现了"一人提需求、全流程自动执行"。当你说"开发一个支持多用户的待办事项应用"，MetaGPT 能自动产出完整的需求文档、系统设计、任务拆分和可运行代码——这不仅是代码生成，而是工程化的软件交付。

> 💡 **怎么用**

MetaGPT 内置了五个核心软件开发 Agent，对应软件工程标准角色：

**1. ProductManager（产品经理）**

接收用户原始需求，编写结构化的 PRD（Product Requirements Document，产品需求文档）。PRD 包含功能列表、用户故事、验收标准等。这是整个流程的起点。

从简单到复杂：
- 标准 PRD：根据一句话需求生成完整需求文档
- 竞品分析：自动分析同类产品，识别差异化机会
- 需求澄清：当需求模糊时主动向用户追问

**2. Architect（架构师）**

读取 PRD，设计技术架构方案。输出包含系统架构图（mermaid）、技术选型、数据库设计、API 接口定义等。

从简单到复杂：
- 单服务架构：简单的单体应用设计
- 微服务架构：拆分为多个独立服务的复杂系统
- 技术栈推荐：根据需求自动推荐最优技术方案

**3. ProjectManager（项目经理）**

读取架构设计文档，将开发任务拆分为可执行的子任务列表（Task List）。每个子任务包含工作量估算、优先级、前置依赖。

从简单到复杂：
- 简单任务拆分：3-5 个子任务
- 复杂任务编排：包含并行任务识别和依赖关系管理
- 甘特图生成：可视化项目排期（通过 mermaid 图表）

**4. Engineer（开发工程师）**

根据分配的任务执行具体的代码编写。核心能力：
- 读取架构文档和任务描述
- 生成符合规范的代码文件
- 处理跨文件依赖（如数据库模型 + API 路由 + 前端页面）

从简单到复杂：
- 单文件代码：生成独立的 Python/JavaScript 文件
- 多文件项目：生成包含 `main.py`、`models.py`、`utils.py` 的完整项目
- 增量开发：在同一项目上迭代，识别已有代码并做增量修改

**5. QA Engineer（质量工程师 / 测试工程师）**

读取 PRD 和代码，编写测试用例和测试代码。输出包含单元测试、集成测试建议、代码审查意见。

从简单到复杂：
- 基础测试：为关键函数生成单元测试
- 边界测试：补充边界条件和异常处理测试
- 回归测试：检查修改是否引入新 Bug

📖 **知识扩展：MetaGPT 内置 Agent 的完整能力矩阵**

除了五个核心 Agent，MetaGPT 还支持以下扩展角色（通过社区插件或自定义实现）：

| Agent 类型 | 输入 | 输出 | 典型使用命令 |
|-----------|------|------|------------|
| DataAnalyst | 数据文件路径 | 数据洞察报告 | `metagpt "分析 data/sales.csv"` |
| Searcher | 搜索关键词 | 搜索结果摘要 | 结合工具调用实现 |
| Reviewer | 代码文件 | 代码审查意见 | 在 Workflow 中配置 |
| TechnicalWriter | 代码库 | 技术文档/README | `metagpt "为项目生成文档"` |

这些扩展角色证明 MetaGPT 不限于软件开发，任何有 SOP 的多步骤任务都可以用角色抽象实现。

> 💡 **试一试**

下面演示如何在 MetaGPT 中定义和使用软件开发 Agent（模拟运行）：

```python
# 示例：自定义 MetaGPT 软件开发 Agent 的完整流程演示
# 本代码模拟了从需求 → PRD → 设计 → 代码的完整链路

class SoftwareTeam:
    """简化的软件开发团队，模拟 MetaGPT 的角色协作流程"""

    def __init__(self, user_requirement: str):
        self.requirement = user_requirement
        self.outputs = {}  # 存储每个阶段的输出

    def run_product_manager(self):
        """步骤1：产品经理生成 PRD（模拟 LLM 调用）"""
        print("=" * 50)
        print("  📋 [ProductManager] 开始工作：分析需求，生成 PRD")
        print("=" * 50)
        prd = f"""
## 产品需求文档（PRD）
### 项目名称
基于输入需求：{self.requirement}

### 功能需求
1. 用户注册与登录（支持邮箱 + 密码 + JWT 认证）
2. 待办事项 CRUD（创建/查看/编辑/删除）
3. 事项分类与标签（支持自定义标签）
4. 事项状态管理（待办/进行中/已完成）
5. 数据持久化（SQLite 本地存储）

### 非功能需求
- 响应时间 ≤ 200ms
- 支持 1000 条记录的流畅操作
- CLI 命令行交互界面
"""
        self.outputs["prd"] = prd
        print(prd[:200] + "...\n")
        return prd

    def run_architect(self):
        """步骤2：架构师基于 PRD 生成系统设计"""
        print("=" * 50)
        print("  🏗️  [Architect] 开始工作：设计系统架构")
        print("=" * 50)
        design = f"""
## 系统架构设计
### 技术选型
- 语言：Python 3.10+
- 数据库：SQLite（轻量级，零配置）
- 架构模式：MVC（Model-View-Controller）
- 认证方案：JWT（JSON Web Token）

### 数据库设计（ER 图）
users 表：id, email, password_hash, created_at
todos 表：id, user_id, title, description, status, category, created_at, updated_at

### API 设计（命令行命令）
- register <email> <password>  → 用户注册
- login <email> <password>     → 用户登录
- add "任务描述"                → 添加待办
- list [status]                 → 列出待办
- done <id>                     → 标记完成
- delete <id>                   → 删除待办
- exit                          → 退出程序
"""
        self.outputs["design"] = design
        print(design[:200] + "...\n")
        return design

    def run_engineer(self):
        """步骤3：工程师根据设计生成代码"""
        print("=" * 50)
        print("  💻 [Engineer] 开始工作：编写代码实现")
        print("=" * 50)
        code = '''
# 文件：todo_cli.py —— CLI 待办事项应用（简化版核心逻辑演示）
import sqlite3
import hashlib
import getpass
from datetime import datetime

DB_PATH = "todos.db"  # SQLite 数据库文件路径

def get_db():
    """获取数据库连接，启用外键约束"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """初始化数据库：创建 users 和 todos 两张表"""
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            title TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()

def register(email, password):
    """用户注册：密码哈希存储，不存明文"""
    conn = get_db()
    hashed = hashlib.sha256(password.encode()).hexdigest()  # SHA256 哈希
    try:
        conn.execute("INSERT INTO users(email, password_hash) VALUES(?, ?)",
                     (email, hashed))
        conn.commit()
        print(f"✅ 注册成功：{email}")
        return True
    except sqlite3.IntegrityError:
        print(f"❌ 该邮箱已注册：{email}")
        return False
    finally:
        conn.close()

def login(email, password):
    """用户登录：验证密码哈希，返回 user_id"""
    conn = get_db()
    hashed = hashlib.sha256(password.encode()).hexdigest()
    row = conn.execute(
        "SELECT id FROM users WHERE email=? AND password_hash=?",
        (email, hashed)
    ).fetchone()
    conn.close()
    if row:
        print(f"✅ 登录成功：{email}")
        return row[0]  # 返回 user_id
    else:
        print(f"❌ 邮箱或密码错误")
        return None

def add_todo(user_id, title):
    """添加待办事项"""
    conn = get_db()
    conn.execute("INSERT INTO todos(user_id, title) VALUES(?, ?)",
                 (user_id, title))
    conn.commit()
    conn.close()
    print(f"✅ 已添加：{title}")

def list_todos(user_id):
    """列出当前用户的待办事项"""
    conn = get_db()
    rows = conn.execute(
        "SELECT id, title, status FROM todos WHERE user_id=?",
        (user_id,)
    ).fetchall()
    conn.close()
    if not rows:
        print("📭 暂无待办事项")
        return
    print(f"\n📋 待办列表（共 {len(rows)} 项）：")
    for row in rows:
        status_icon = "✅" if row[2] == "done" else "⏳"
        print(f"  [{row[0]}] {status_icon} {row[1]}")

# 使用示例（在 Python 交互环境中运行）
if __name__ == "__main__":
    init_db()
    # 注册测试用户
    register("test@example.com", "123456")
    # 登录
    uid = login("test@example.com", "123456")
    if uid:
        add_todo(uid, "完成 MetaGPT 学习笔记")
        add_todo(uid, "搭建第一个 Agent Demo")
        list_todos(uid)
# 预期输出：
# ✅ 注册成功：test@example.com
# ✅ 登录成功：test@example.com
# ✅ 已添加：完成 MetaGPT 学习笔记
# ✅ 已添加：搭建第一个 Agent Demo
# 📋 待办列表（共 2 项）：
#   [1] ⏳ 完成 MetaGPT 学习笔记
#   [2] ⏳ 搭建第一个 Agent Demo
'''
        self.outputs["code"] = code
        print("  ✅ 代码文件 todo_cli.py 已生成\n")
        return code

    def run_qa(self):
        """步骤4（可选）：QA 测试工程师审查"""
        print("=" * 50)
        print("  🧪 [QA Engineer] 开始工作：代码审查与测试建议")
        print("=" * 50)
        review = """## QA 审查报告
### 已检查项
✅ 数据库表设计合理，外键约束正确
✅ 密码使用 SHA256 哈希，未存储明文
✅ 注册逻辑包含唯一性校验

### 建议补充的测试用例
1. 测试重复注册同一邮箱是否返回错误
2. 测试错误密码登录是否返回 None
3. 测试删除不存在的 todo 是否静默处理
4. 测试空标题的 todo 是否应该被拒绝
"""
        self.outputs["qa"] = review
        print(review)
        return review

    def run_full_pipeline(self):
        """执行完整的软件开发管道"""
        self.run_product_manager()   # 1. PRD
        self.run_architect()         # 2. 架构设计
        self.run_engineer()          # 3. 代码编写
        self.run_qa()                # 4. 质量审查
        print("\n" + "=" * 50)
        print("  🎉 软件开发管道执行完成！")
        print("=" * 50)
        return self.outputs

# 使用示例
team = SoftwareTeam("开发一个CLI待办事项管理应用，支持多用户")
outputs = team.run_full_pipeline()
print(f"\n最终产出：PRD({len(outputs['prd'])}字) + 设计({len(outputs['design'])}字) + 代码 + QA审查")
```

> ⚠️ **常见坑**

- **坑 1：需求描述太模糊导致 Agent 输出质量差** — "做一个电商网站"这种一句话需求会让 ProductManager Agent 输出空洞的 PRD，后续所有阶段都会受影响。正确做法是：需求描述至少应包含"核心功能列表 + 目标用户 + 技术偏好"，如"为小型商家做一个库存管理 Web 应用，支持入库/出库/盘点，用 Flask + SQLite 实现"。

- **坑 2：期望 Agent 一次输出完美代码** — MetaGPT 生成的代码是"起点"而非"终点"。直接部署可能会有边界情况处理不完整、缺少错误处理等问题。正确做法是：将 Agent 的输出视为初稿，手动审查关键逻辑、补充错误处理后才能上线。

- **坑 3：全角色启用导致 Token 消耗巨大** — 在 `config.yaml` 中如果启用所有角色（ProductManager + Architect + ProjectManager + Engineer + QA），一次完整执行可能消耗数十万 Token（费用可观）。正确做法是：简单项目只用 Engineer 角色；中等项目用 ProductManager + Engineer；复杂项目才启用全部角色。通过 `config.include_roles` 精确控制。

> 💡 **进阶说明：自定义 Agent 角色**

当内置角色不够用时，可以创建自定义角色。核心步骤：
1. 继承 `Role` 基类
2. 在 `__init__` 中定义 `profile`、`goal`、`constraints`
3. 创建自定义 `Action` 类并绑定
4. 实现角色特定的 `_react()` 或 `_think()` 逻辑——这是角色从消息到行动的决策过程
5. 通过 `_watch()` 订阅关注的消息类型

例如，创建一个"安全审计员"角色来审查生成代码中的安全漏洞，这在企业级应用中是常见需求。

---

## 三、多角色协作（Multi-role Collaboration）

> 💡 **为什么需要多角色协作？**

单个 Agent 的能力有上限——就像一个全栈工程师很难同时精通产品设计、架构规划、编码和测试。MetaGPT 的核心创新在于把复杂的软件开发过程拆解为不同专业角色的协作——产品经理专注需求澄清、架构师专注技术选型、工程师专注代码实现、QA 专注质量保障。这和真实世界的软件开发团队结构完全一致，因此产出的文档和代码天然符合工程标准，而非"大模型一拍脑袋写出来的代码"。

> 💡 **怎么用**

MetaGPT 的多角色协作依赖三个核心机制：

**1. 消息传递（Message Passing）**

角色之间不直接调用对方，而是通过 Environment 的消息总线进行松耦合通信。每个角色：
- 发布消息时标注 `cause_by`（由哪个 Action 触发）
- 接收消息时通过 `_watch()` 声明关注的 Action 类型

这实现了"谁产生、谁关心"的消息路由，避免角色被无关信息干扰。

**2. 订阅-发布机制（Publish-Subscribe）**

`_watch()` 方法让角色声明"我只关心某些 Action 的输出"。例如：
- Engineer 应 `_watch(["WritePRD", "DesignArch"])`，只响应产品需求和架构设计
- QA 应 `_watch(["WriteCode"])`，只关注代码生成结果

这种机制保证了分工的清晰性——架构师不需要理会 QA 的测试报告，测试工程师不需要理会产品经理的竞品分析。

**3. DAG 任务依赖图（DAG-based Task Graph）**

MetaGPT 内部将 SOP 流程表示为有向无环图（DAG，Directed Acyclic Graph）。每个节点是一个 Action，边表示"前置任务完成后才能执行后续任务"。例如：

```
UserInput → WritePRD → DesignArch → WriteCode → RunTests → 交付
                ↘           ↗
              竞品分析 (可选/并行)
```

这种 DAG 结构支持"有条件的分支"（如需求清晰时可跳过竞品分析）和"并行执行"（如多个 Engineer 同时写不同模块的代码）。

📖 **知识扩展：真实软件开发 SOP vs MetaGPT 实现对照**

| SOP 阶段 | 真实团队 | MetaGPT Agent | 产出物 |
|---------|---------|---------------|--------|
| 需求分析 | 产品经理 | ProductManager | PRD.md |
| 系统设计 | 架构师 | Architect | system_design.md |
| 任务拆分 | 项目经理 | ProjectManager | task_list.md |
| 编码实现 | 开发工程师 | Engineer (x N) | src/*.py |
| 质量保障 | 测试工程师 | QA Engineer | tests/*.py |
| 代码审查 | 高级工程师 | Reviewer (可选) | review_report.md |

关键洞察：MetaGPT 不是照搬所有角色，而是根据 SOP 中最重要的环节做了"有选择的自动化"。这种设计使其在实际工程场景中比其他通用 Agent 框架产出质量更高。

> 💡 **试一试**

下面用一个多角色消息协作的完整示例，展示 ProductManager → Architect → Engineer 的串行协作流程：

```python
# 示例：多角色协作 —— 展示 MetaGPT 的消息传递和订阅机制
# 模拟从需求到代码的完整协作链路

from typing import List, Dict

class CollaborationSimulator:
    """多角色协作模拟器：管理消息流转和角色调度"""

    def __init__(self):
        self.messages: List[Dict] = []        # 全局消息历史
        self.subscribers: Dict[str, List] = {}  # 订阅关系 {role_name: [action_names]}

    def subscribe(self, role_name: str, action_names: List[str]):
        """角色声明关注哪些 Action 的输出"""
        self.subscribers[role_name] = action_names

    def publish(self, sender: str, action_name: str, content: str):
        """发布消息：通知所有订阅了该 Action 的角色"""
        msg = {"sender": sender, "action": action_name, "content": content}
        self.messages.append(msg)
        notified = []
        for role, watched_actions in self.subscribers.items():
            if action_name in watched_actions and role != sender:
                notified.append(role)
        print(f"  📨 [{sender}] 发布 [{action_name}] → 通知了 {notified if notified else '无订阅者'}")
        return notified

    def get_messages_for(self, role_name: str) -> List[Dict]:
        """获取特定角色关心的所有消息"""
        watched = self.subscribers.get(role_name, [])
        return [m for m in self.messages if m["action"] in watched]


# --- 角色行为定义 ---

class ProductManagerAgent:
    """产品经理：接收需求 → 输出 PRD"""
    def __init__(self, name: str, bus: CollaborationSimulator):
        self.name = name
        self.bus = bus

    def run(self, requirement: str):
        """执行需求分析"""
        print(f"\n🔹 [{self.name}] ProductManager 启动")
        print(f"   需求：{requirement[:80]}...")
        # 模拟 LLM 生成 PRD
        prd_content = f"PRD：为用户管理系统实现注册、登录、权限管理三大模块"
        # 发布到消息总线，标注 caused by WritePRD
        self.bus.publish(self.name, "WritePRD", prd_content)
        return prd_content


class ArchitectAgent:
    """架构师：接收 PRD → 输出架构设计"""
    def __init__(self, name: str, bus: CollaborationSimulator):
        self.name = name
        self.bus = bus

    def run(self):
        """读取关注的 PRD 消息，生成架构设计"""
        print(f"\n🔹 [{self.name}] Architect 启动")
        # 只读取 ProductManager 发布的 PRD 消息
        prd_msgs = self.bus.get_messages_for(self.name)
        if not prd_msgs:
            print("   无 PRD 输入，跳过架构设计")
            return
        print(f"   收到 {len(prd_msgs)} 条 PRD 消息")
        prd_summary = prd_msgs[-1]["content"][:60] + "..."
        # 生成架构设计
        design = f"架构设计：采用分层 MVC 架构，数据库使用 SQLite，API 使用 FastAPI"
        self.bus.publish(self.name, "DesignArch", design)
        return design


class EngineerAgent:
    """工程师：接收架构设计 → 输出代码"""
    def __init__(self, name: str, bus: CollaborationSimulator):
        self.name = name
        self.bus = bus

    def run(self):
        """读取架构设计消息，生成代码"""
        print(f"\n🔹 [{self.name}] Engineer 启动")
        design_msgs = self.bus.get_messages_for(self.name)
        if not design_msgs:
            print("   无设计文档输入，跳过编码")
            return
        print(f"   收到 {len(design_msgs)} 条设计消息")
        # 生成代码
        code = "# generated by Engineer: FastAPI app with SQLite backend\n"
        code += "from fastapi import FastAPI\napp = FastAPI()\n..."
        self.bus.publish(self.name, "WriteCode", code)
        return code


# === 协作演示 ===
print("=" * 60)
print("  MetaGPT 多角色协作演示")
print("=" * 60)

# 创建消息总线
bus = CollaborationSimulator()

# 设置订阅关系（关键！决定了谁接收谁的消息）
bus.subscribe("Architect", ["WritePRD"])     # 架构师只关注 PRD
bus.subscribe("Engineer",  ["DesignArch"])   # 工程师只关注架构设计

# 创建角色并绑定消息总线
pm  = ProductManagerAgent("Alice_PM", bus)
arch = ArchitectAgent("Bob_Arch", bus)
dev  = EngineerAgent("Charlie_Dev", bus)

# 启动协作流程
pm.run("开发一个用户管理系统，包含注册、登录、角色权限管理")
arch.run()  # 会自动从消息总线读取 PRD
dev.run()   # 会自动从消息总线读取架构设计

# 查看最终消息历史
print(f"\n📊 消息总线总计：{len(bus.messages)} 条消息")
for i, msg in enumerate(bus.messages):
    print(f"  [{i+1}] {msg['sender']} → [{msg['action']}]")

# 预期输出：
# ============================================================
#   MetaGPT 多角色协作演示
# ============================================================
# 🔹 [Alice_PM] ProductManager 启动
#    需求：开发一个用户管理系统，包含注册、登录、角色权限管理...
#   📨 [Alice_PM] 发布 [WritePRD] → 通知了 ['Architect']
# 🔹 [Bob_Arch] Architect 启动
#    收到 1 条 PRD 消息
#   📨 [Bob_Arch] 发布 [DesignArch] → 通知了 ['Engineer']
# 🔹 [Charlie_Dev] Engineer 启动
#    收到 1 条设计消息
#   📨 [Charlie_Dev] 发布 [WriteCode] → 通知了 无订阅者
# 📊 消息总线总计：3 条消息
#   [1] Alice_PM → [WritePRD]
#   [2] Bob_Arch → [DesignArch]
#   [3] Charlie_Dev → [WriteCode]
```

> ⚠️ **常见坑**

- **坑 1：订阅配置错误导致角色收不到消息** — 如果 Engineer 配置了 `_watch(["WritePRD"])`（关注了 PRD），但架构师发布的是 `DesignArch`，则 Engineer 会"饿死"——永远等不到输入。正确做法是：绘制一张消息流向图，确认每个 Action 的 `cause_by` 值与下游角色的 `_watch()` 配置精确匹配。

- **坑 2：一个角色订阅了过多消息导致决策混乱** — 如果让所有角色都 `_watch(["*"])`（关注所有消息），角色会收到大量不相关的消息，干扰 LLM 推理。正确做法是：严格控制订阅范围，每个角色只关注自己工作输入依赖的 1-2 种消息类型。

- **坑 3：忽略消息历史截断导致 Token 溢出** — 随着流程推进，消息历史越来越长。如果不加控制全部传给每个角色，Token 成本会呈线性增长。正确做法是：在真实 MetaGPT 中使用 `memory_window` 参数限制每条消息链的上下文长度，只保留最近 5-10 条相关消息。

---

## 四、工作流编排（Workflow Orchestration）

> 💡 **为什么需要工作流编排？**

MetaGPT 中的角色不会自行决定"谁先做什么、谁后做什么"——如果没有编排机制，所有角色会同时启动、各自为战，产出的 PRD 还没写完就开始写代码。工作流编排解决的就是"多角色协作的执行顺序和条件调度"问题：确保产品经理先写完 PRD，架构师才能开始设计，工程师才能开始编码。这和 CI/CD 流水线中的 stage（阶段）概念完全一致。

> 💡 **怎么用**

MetaGPT 提供了三种层次的工作流编排方式：

**1. 串行 Action 链（Sequential Action Chain）**

最简单的编排方式：一个 Role 内部绑定多个 Action，按列表顺序依次执行。每个 Action 的输出成为下一个 Action 的上下文。

```python
# 串行链示例
engineer.set_actions([ReadDesign(), WriteCode(), RunTests()])
# 执行顺序：读取设计 → 写代码 → 跑测试
```

**2. 基于 `cause_by` 的 SOP 流**

利用 Message 的 `cause_by` 字段串联不同 Role 之间的 Action。当 Role A 执行了 `WritePRD` Action，发布的消息 `cause_by="WritePRD"` 会被 Role B 通过 `_watch(["WritePRD"])` 捕获，从而触发 Role B 的执行。

这是 MetaGPT 中最核心的编排模式，模拟了真实 SOP 中的"上一环节完成后自动流转到下一环节"。

**3. Workflow 类 + DAG 编排（高级编排）**

对于复杂项目，MetaGPT 支持用 `Workflow` 类定义 DAG 任务图。通过有向无环图显式声明任务依赖关系，支持：
- 串行依赖（A → B → C）
- 并行分支（A → B 和 A → C 同时执行）
- 条件分支（根据 A 的结果决定走 B 还是 C）
- 汇合节点（B 和 C 都完成后触发 D）

📖 **知识扩展：Workflow 编排 vs 传统 Pipeline 编排**

| 对比维度 | MetaGPT Workflow | 传统 Pipeline（如 Jenkins/GitHub Actions） |
|---------|-----------------|--------------------------------------|
| **任务定义** | Action 类 + Prompt 模板 | Shell 脚本 / 容器镜像 |
| **依赖管理** | DAG + `cause_by` 语义化消息 | YAML 声明式依赖 |
| **动态决策** | LLM 运行时可调整分支路径 | 规则写死，运行时不可变 |
| **适用场景** | 需要理解与推理的智能编排（如"如果 PRD 不清晰则先澄清"） | 确定性操作编排（如"构建 → 测试 → 部署"） |

工作流编排的本质区别在于"谁是决策者"——传统 Pipeline 由配置决定每个节点的切换逻辑；MetaGPT Workflow 可以由 LLM 运行时动态决策，这种灵活性在需求不明确的早期开发阶段尤为重要。

> 💡 **试一试**

下面演示三种工作流编排方式的完整代码：

```python
# 示例：MetaGPT 工作流编排的三种方式对比演示
# 从简单到复杂：串行链 → SOP 流 → DAG 编排

from typing import Dict, Any, Callable
from collections import deque


# ======== 方式一：串行 Action 链 ========
class SequentialWorkflow:
    """串行工作流：Role 内部按顺序执行 Action"""

    def __init__(self, name: str):
        self.name = name
        self.steps = []         # 步骤列表：[Action1, Action2, ...]
        self.context = {}       # 上下文数据（步骤间传递）

    def add_step(self, action_name: str, action_fn: Callable):
        """添加一个执行步骤：给定名称和执行函数"""
        self.steps.append((action_name, action_fn))

    def run(self, initial_input: str):
        """按顺序执行所有步骤，上一步输出作为下一步输入"""
        print(f"\n====== 方式一：串行 Action 链 [{self.name}] ======")
        current_input = initial_input
        for i, (name, fn) in enumerate(self.steps, 1):
            print(f"  步骤{i}/{len(self.steps)} [{name}] 开始...")
            current_input = fn(current_input)  # 上一步的输出 → 下一步的输入
            print(f"  步骤{i} [{name}] 完成 → {current_input[:50]}...")
        return current_input

# 示例使用
def step_read_design(prev):
    return f"已读取设计文档：{prev}"

def step_write_code(prev):
    return f"已生成代码（基于 {prev[:30]}）"

def step_run_tests(prev):
    return f"测试通过（对 {prev[:30]} 的验证）"

wf1 = SequentialWorkflow("简单开发流程")
wf1.add_step("ReadDesign", step_read_design)
wf1.add_step("WriteCode", step_write_code)
wf1.add_step("RunTests", step_run_tests)
wf1.run("FastAPI 用户管理系统")

# 预期输出：
# ====== 方式一：串行 Action 链 [简单开发流程] ======
#   步骤1/3 [ReadDesign] 开始...
#   步骤1 [ReadDesign] 完成 → 已读取设计文档：FastAPI 用户管理系统...
#   步骤2/3 [WriteCode] 开始...
#   步骤2 [WriteCode] 完成 → 已生成代码（基于 已读取设计文档：FastAPI 用户管理系统）...
#   步骤3/3 [RunTests] 开始...
#   步骤3 [RunTests] 完成 → 测试通过（对 已生成代码（基于 已读取设计文档：FastAPI）...


# ======== 方式二：SOP 流（基于 cause_by 的跨角色串联） ========
class SOPWorkflow:
    """SOP 工作流：通过 cause_by 和 _watch 实现跨角色自动流转"""

    def __init__(self):
        self.roles = {}          # 注册的角色 {name: {actions, watches}}
        self.history = []        # 全局消息历史

    def add_role(self, name: str, actions: Dict[str, Callable], watches: list):
        """注册角色：定义角色可执行的 Action 和关注的触发器"""
        self.roles[name] = {
            "actions": actions,    # {"WritePRD": fn, ...}
            "watches": watches,    # ["UserInput", "DesignArch"]
        }

    def trigger(self, role_name: str, action_name: str, context: str):
        """触发一个 Action 执行，并自动通知下游订阅者"""
        role = self.roles[role_name]
        if action_name not in role["actions"]:
            return

        # 执行 Action
        result = role["actions"][action_name](context)
        self.history.append({role_name: action_name, "result": result})
        print(f"  🎬 [{role_name}] {action_name} → {result[:50]}...")

        # 找出所有关注此 Action 的下游角色
        downstream = []
        for name, cfg in self.roles.items():
            if action_name in cfg["watches"] and name != role_name:
                downstream.append(name)

        # 自动触发下游角色
        for ds_name in downstream:
            ds_actions = list(self.roles[ds_name]["actions"].keys())
            if ds_actions:
                first_action = ds_actions[0]  # 取第一个 Action
                self.trigger(ds_name, first_action, result)

    def run(self, entry_role: str, entry_action: str, initial_input: str):
        """从入口角色启动 SOP 流"""
        print(f"\n====== 方式二：SOP 流 ======")
        print(f"  入口：{entry_role}.{entry_action}")
        self.trigger(entry_role, entry_action, initial_input)

# 示例使用
def pm_write_prd(ctx):
    return f"PRD: 用户管理系统需求文档（含登录/注册/权限）"

def arch_design(ctx):
    return f"架构设计: 三层架构 + FastAPI + SQLite（参考 {ctx[:30]}）"

def dev_write_code(ctx):
    return f"代码: FastAPI 应用骨架 + 数据库模型（基于 {ctx[:30]}）"

sop = SOPWorkflow()
sop.add_role("PM",  {"WritePRD": pm_write_prd},    watches=[])
sop.add_role("Arch",{"DesignArch": arch_design},   watches=["WritePRD"])
sop.add_role("Dev", {"WriteCode": dev_write_code}, watches=["DesignArch"])

sop.run("PM", "WritePRD", "需要一个用户管理系统")

# 预期输出：
# ====== 方式二：SOP 流 ======
#   入口：PM.WritePRD
#   🎬 [PM] WritePRD → PRD: 用户管理系统需求文档（含登录/注册/权限）...
#   🎬 [Arch] DesignArch → 架构设计: 三层架构 + FastAPI + SQLite（参考 PRD: 用户管理系统...
#   🎬 [Dev] WriteCode → 代码: FastAPI 应用骨架 + 数据库模型（基于 架构设计: 三层架构...


# ======== 方式三：DAG 工作流编排 ========
class DAGWorkflow:
    """DAG 工作流：支持并行分支和条件执行的编排器"""

    def __init__(self):
        self.nodes = {}       # 节点定义 {name: {"fn": fn, "deps": [parents]}}
        self.completed = set()  # 已完成节点集合

    def add_node(self, name: str, fn: Callable, depends_on: list = None):
        """添加一个节点：名称、执行函数、依赖的父节点列表"""
        self.nodes[name] = {"fn": fn, "deps": depends_on or []}

    def _can_execute(self, node_name: str) -> bool:
        """检查节点的所有依赖是否都已完成"""
        if node_name in self.completed:
            return False
        deps = self.nodes[node_name]["deps"]
        return all(dep in self.completed for dep in deps)

    def run(self):
        """执行 DAG：每次找出可执行的节点，直到全部完成"""
        print(f"\n====== 方式三：DAG 工作流编排 ======")
        step = 0
        while len(self.completed) < len(self.nodes):
            step += 1
            ready = [name for name in self.nodes if self._can_execute(name)]
            if not ready:
                break  # 没有可执行节点（可能存在循环依赖）
            print(f"  批次 {step}：可并行执行 {ready}")
            for name in ready:
                print(f"    执行 [{name}] ...")
                self.nodes[name]["fn"]()
                self.completed.add(name)

# 示例：定义 DAG 节点
dag = DAGWorkflow()

# 根节点（无依赖）
dag.add_node("analyze_req", lambda: print("      分析用户需求完成"), depends_on=[])
# 两个并行分支（都依赖 analyze_req）
dag.add_node("design_db",   lambda: print("      数据库设计完成"), depends_on=["analyze_req"])
dag.add_node("design_api",  lambda: print("      API 设计完成"), depends_on=["analyze_req"])
# 汇合节点（依赖两个设计分支）
dag.add_node("write_code",  lambda: print("      代码编写完成"), depends_on=["design_db", "design_api"])
# 最终节点
dag.add_node("run_tests",   lambda: print("      测试全部通过"), depends_on=["write_code"])

dag.run()

# 预期输出：
# ====== 方式三：DAG 工作流编排 ======
#   批次 1：可并行执行 ['analyze_req']
#     执行 [analyze_req] ...
#       分析用户需求完成
#   批次 2：可并行执行 ['design_db', 'design_api']
#     执行 [design_db] ...
#       数据库设计完成
#     执行 [design_api] ...
#       API 设计完成
#   批次 3：可并行执行 ['write_code']
#     执行 [write_code] ...
#       代码编写完成
#   批次 4：可并行执行 ['run_tests']
#     执行 [run_tests] ...
#       测试全部通过
```

> ⚠️ **常见坑**

- **坑 1：串行链中未处理上一步失败的情况** — 如果 `ReadDesign()` 执行失败（如 LLM 返回了不合法的 JSON），`WriteCode()` 会拿到一个垃圾输入继续执行，导致最终产出完全不可用。正确做法是：每个 Action 加入输入校验步骤，如果输入不合法则立即中断并报告错误，而不是硬着头皮继续。

- **坑 2：DAG 中引入循环依赖** — 如果不小心让 A 依赖 B、B 依赖 C、C 又依赖 A，DAG 将永远无法推进（所有节点都在等别人完成）。正确做法是：使用可视化工具检查 DAG 拓扑（如 `networkx` 库的 `is_directed_acyclic_graph()` 函数），确保图中没有环。

- **坑 3：SOP 流中"一步卡全程"** — 如果 SOP 中的某个环节因为 LLM 返回空或格式错误而卡住，整个流程会停滞。正确做法是：为每个 Action 设置超时重试机制（如最多重试 3 次），并在重试仍失败时触发降级策略（如跳过非关键环节）。

> 💡 **进阶说明：DAG vs 串行 vs SOP —— 什么时候用哪种**

| 场景特征 | 推荐方式 | 原因 |
|---------|---------|------|
| 简单线性流程（3-5 步），无分支 | 串行 Action 链 | 实现简单，调试方便 |
| 跨角色协作，有明确的上下游关系 | SOP 流（`cause_by`） | 语义清晰，贴近真实团队分工 |
| 复杂项目，有并行分支或条件执行 | DAG 工作流 | 显式管理依赖，支持并行加速 |
| 混合场景（大部分串行 + 少量并行） | DAG 为主 + 串行链为辅 | 最大灵活性，按需选择 |

---

## ✅ 你已经学会了什么

检查清单——逐项自我检验：

- [ ] 我理解 MetaGPT 的三个核心设计目标：SOP 驱动、角色专业化、全流程自动化
- [ ] 我能说清 MetaGPT 的四个核心抽象概念（Environment / Role / Action / Message）及其职责
- [ ] 我能画出 MetaGPT 的三层架构（角色层 → 任务层 → 执行层）并解释每层的作用
- [ ] 我理解 Role 的四要素（name / profile / goal / constraints）对引导 LLM 行为的意义
- [ ] 我能写出一个简单的自定义 Role 类（继承 Role 基类，定义 profile/goal/constraints）
- [ ] 我理解 Message 中 `cause_by` 字段的作用——它是 SOP 流串联的核心纽带
- [ ] 我知道 MetaGPT 内置的五个核心软件开发 Agent 及其职责（PM / Architect / PMgr / Engineer / QA）
- [ ] 我能描述软件开发 SOP 的完整流程：需求 → PRD → 系统设计 → 任务拆分 → 编码 → 测试
- [ ] 我理解 `_watch()` 订阅机制的作用，能正确配置角色间的消息订阅关系
- [ ] 我能说明 DAG 任务依赖图在 MetaGPT 中的作用和优势
- [ ] 我知道 MetaGPT 与 LangChain Agent、CrewAI 的核心区别和选型建议
- [ ] 我理解 MetaGPT 的三种工作流编排方式（串行链 / SOP 流 / DAG）及各自适用场景
- [ ] 我能在代码中区分"串行链"和"SOP 流"：前者是 Role 内部的线性执行，后者是跨 Role 的消息驱动
- [ ] 我理解 MetaGPT 的配置系统（config.yaml / Config 对象），知道如何切换模型和控制角色
- [ ] 我知道 MetaGPT 实际开发中常见的坑：需求太模糊、Token 成本过高、订阅配置错误、循环依赖等
- [ ] 我能根据自己的项目需求判断该启用哪些 Agent 角色（简单项目只用 Engineer，复杂项目全角色）

---

## 📚 延伸阅读

- **MetaGPT 官方文档**：搜索 "MetaGPT documentation" 查看最新 API 参考和示例代码
- **论文精读**：搜索 "MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework"（arXiv 论文），深入理解设计原理
- **实战项目**：搜索 "MetaGPT GitHub examples"，查看官方仓库中的完整项目案例
- **多 Agent 对比**：搜索 "MetaGPT vs CrewAI vs AutoGen comparison 2025"，了解各框架的最新进展和社区生态
- **自定义开发**：搜索 "MetaGPT custom role tutorial" 学习如何创建行业特定 Agent（如金融分析师 Agent）
- **成本优化**：搜索 "MetaGPT token cost" 了解大规模运行时如何控制 API 费用
- **DAG 编排深入**：搜索 "LangGraph vs MetaGPT Workflow" 对比两种状态管理方案
- **企业集成**：搜索 "MetaGPT CI/CD integration" 了解如何将 MetaGPT 嵌入自动开发流水线
