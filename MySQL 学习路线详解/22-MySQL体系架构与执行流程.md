# MySQL 体系架构与执行流程（MySQL Architecture & Execution Flow）

> 📌 **适用版本**：MySQL 5.7 / 8.0（本文件以 MySQL 8.0 为演示环境；查询缓存相关需注意 8.0 已废弃）
> 📖 **前置要求**：建议先掌握 SELECT、WHERE、JOIN 等基本查询语法，对数据库有初步使用经验

---

## 1. MySQL 体系架构总览

> 💡 **为什么需要了解 MySQL 的架构？**

当你写了一条 `SELECT * FROM users WHERE id = 1`，按下回车后 0.01 秒就有了结果。在这 0.01 秒内，MySQL 到底做了什么？它怎么找到这一行数据的？为什么有时候同样的查询快有时候慢？这些问题如果不了解 MySQL 的内部结构，你只能靠猜测。MySQL 的体系架构分为三个核心层：连接层（Connection Layer）、SQL 层（SQL Layer）和存储引擎层（Storage Engine Layer）。每一层的职责不同，了解它们的分工，你才能理解查询慢是因为网络延迟、SQL 解析代价大，还是磁盘 I/O 瓶颈。

### 怎么用

从宏观角度看，MySQL 的三层架构可以用以下流程图表示：

```
客户端请求
    │
    ▼
┌──────────────────────────────────────────┐
│  连接层（Connection Layer）              │
│  - 连接管理 / 线程池 / 认证 / 权限验证    │
└──────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────────────────────┐
│  SQL 层（SQL Layer）                     │
│  - 查询缓存（8.0 废弃）                  │
│  - 解析器（Parser）→ 语法树              │
│  - 优化器（Optimizer）→ 执行计划         │
│  - 执行器（Executor）→ 调用存储引擎      │
└──────────────────────────────────────────┘
    │
    ▼
┌──────────────────────────────────────────┐
│  存储引擎层（Storage Engine Layer）      │
│  - InnoDB / MyISAM / Memory              │
│  - 负责数据在磁盘/内存中的读写            │
└──────────────────────────────────────────┘
```

每一层的核心职责：

- **连接层**：负责与客户端建立网络连接、校验用户名和密码、分配线程资源处理请求。连接层不接触 SQL 内容本身，它只做"门口接待"的工作。
- **SQL 层**：这是 MySQL 的"大脑"。它接收 SQL 文本，经过词法/语法解析构建抽象语法树（AST），再由优化器决定最优执行路径，最后交给执行器驱动存储引擎完成实际数据操作。权限检查、查询改写、结果集组装也在此层完成。
- **存储引擎层**：这是数据的"存储管家"。它不管 SQL 语法，只管数据在磁盘和内存中如何组织、如何读写。不同引擎（如 InnoDB、MyISAM）有不同的实现方式，但都向上提供统一的接口。

这三层是典型的"插件式架构"：SQL 层和存储引擎层通过统一的 API 接口通信，所以你可以在同一数据库中使用不同的存储引擎，甚至一个表用 InnoDB、另一个表用 Memory——SQL 层完全无感。

### 试一试

虽然架构本身是概念性的，但你可以通过以下方式直观感受各层的存在：

```sql
-- 1. 查看当前 MySQL 版本，确认架构版本
SELECT VERSION();
-- 输出示例：8.0.35

-- 2. 查看当前连接的线程 ID（每个连接对应一个线程，体现连接层）
SELECT CONNECTION_ID();
-- 输出：8（即当前客户端连接被分配的线程 ID）

-- 3. 查看表使用的存储引擎（体现存储引擎层的插件式设计）
SELECT TABLE_NAME, ENGINE
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = 'mysql'
LIMIT 5;
-- 输出示例：
-- +--------------+--------+
-- | TABLE_NAME   | ENGINE |
-- +--------------+--------+
-- | user         | InnoDB |
-- | db           | InnoDB |
-- | tables_priv  | InnoDB |
-- +--------------+--------+

-- 4. 创建不同引擎的表，直观对比插件化存储
CREATE TABLE test_innodb (id INT) ENGINE = InnoDB;    -- 事务、行锁、崩溃恢复
CREATE TABLE test_memory (id INT) ENGINE = Memory;     -- 数据存内存，重启丢失
SHOW TABLE STATUS WHERE Name IN ('test_innodb', 'test_memory');
-- 可看到两张表的 Engine 字段不同，但 SQL 操作方式完全一致
```

- **坑 1：以为 MySQL 是一个整体** — 很多初学者看到 `mysql.exe` 或 `mysqld` 进程就以为是一个单体。实际上 MySQL 是典型的分层架构，其中存储引擎层是完全可插拔的。同样一句 `SELECT`，InnoDB 扫描的是 B+ 树索引，Memory 引擎扫描的是哈希表——它们在磁盘 I/O、锁机制、事务支持上完全不同。

- **坑 2：分不清"MySQL"和"InnoDB"的职责边界** — 事务（Transaction）是 InnoDB 提供的功能，不是 MySQL 本身的。如果你用了 MyISAM 引擎的表，即使写 `BEGIN` 和 `COMMIT` 也不会产生事务效果，MyISAM 只会把它们当作普通语句忽略。理解分层架构能帮你避免这类误解。

- **坑 3：忽略连接层的资源消耗** — 每一个客户端连接在 MySQL 内部都会创建一个独立线程（one-thread-per-connection 模型）。线程本身占用内存、CPU 时间片和文件描述符。在短连接（Short Connection）场景下频繁创建销毁线程开销较大，这是为什么连接池在应用层如此重要的原因。

---

## 2. 连接管理（Connection Management）

> 💡 **为什么需要了解连接管理？**

你的 Web 应用可能有 100 个并发用户同时访问，但 MySQL 真的能同时处理 100 个连接吗？如果有 1000 个连接打进来会怎样？MySQL 默认最大连接数是多少？如果连接数满了，后面的请求会发生什么？这些问题都归连接管理层负责。了解连接管理的机制，你才能正确配置应用端的连接池大小，避免"连接打满"导致生产事故。

### 怎么用

MySQL 的连接管理层负责三件事：**接收连接 → 身份验证 → 分配线程**。

```
客户端: TCP 连接请求 (host:port)
    │
    ├──► MySQL 主线程 accept() 接收连接
    │
    ├──► 认证模块（Authentication）检查用户名/密码
    │       └── 失败 → 返回 "Access denied" + 断开连接
    │       └── 成功 → 继续
    │
    └──► 线程分配
            ├── one-thread-per-connection（每连接一个线程，MySQL 默认模式）
            └── Thread Pool（线程池，企业版/Percona/MariaDB 支持）
```

核心配置参数：

| 参数 | 含义 | 默认值 |
|------|------|--------|
| `max_connections` | 最大并发连接数 | 151 |
| `wait_timeout` | 非交互连接的空闲超时秒数 | 28800（8小时） |
| `thread_cache_size` | 线程缓存大小（复用线程） | -1（自动，8.0默认） |
| `connect_timeout` | 连接握手超时秒数 | 10 |

线程缓存（Thread Cache）是一个重要的性能优化机制：当一个客户端断开连接后，为其服务的线程不会被立即销毁，而是放入缓存池中等待复用。下一个新连接到来时，MySQL 直接从缓存池取出线程分配给它，避免重复创建/销毁的系统开销。

### 试一试

```sql
-- 1. 查看当前连接数和使用情况
SHOW STATUS LIKE 'Threads%';
-- 输出示例：
-- +-------------------+-------+
-- | Variable_name     | Value |
-- +-------------------+-------+
-- | Threads_cached    | 2     |  -- 缓存中待复用的线程数
-- | Threads_connected | 5     |  -- 当前打开的连接数
-- | Threads_created   | 128   |  -- 自启动以来创建的线程总数
-- | Threads_running   | 1     |  -- 当前正在执行查询的线程数
-- +-------------------+-------+

-- 2. 查看最大连接数
SHOW VARIABLES LIKE 'max_connections';
-- 输出示例：151

-- 3. 查看当前所有连接的信息
SHOW PROCESSLIST;
-- 输出示例：
-- +----+------+-----------------+------+---------+------+----------+------------------+
-- | Id | User | Host            | db   | Command | Time | State    | Info             |
-- +----+------+-----------------+------+---------+------+----------+------------------+
-- |  8 | root | localhost:57632 | test | Query   |    0 | starting | SHOW PROCESSLIST |
-- |  9 | root | localhost:57633 | test | Sleep   |   12 |          | NULL             |
-- +----+------+-----------------+------+---------+------+----------+------------------+

-- 4. 手动终止某个连接（模拟连接管理中的强制断开）
KILL 9;  -- 终止 ID 为 9 的连接线程
```

- **坑 1：忘记调整 max_connections 默认值** — MySQL 默认只允许 151 个并发连接。一台 Web 服务器如果有 50 个工作进程/线程，每个进程持有自己的数据库连接，3 台服务器就是 150 个连接——刚好打满。在实际生产环境中，中小型应用通常设置为 300-500，大型应用设置为 500-2000。设置过高会有内存风险：每个连接约消耗 256KB 到几 MB 内存，1000 个连接就是 256MB 起跳。

- **坑 2：连接没有及时释放** — 如果你在应用代码中忘了关闭数据库连接（尤其在 Python/Java 中不写 `finally` 块关闭），连接会一直处于 Sleep 状态直到 `wait_timeout` 超时。在短连接高并发场景下，连接池会很快被 Sleep 连接塞满，新请求获取不到连接直接报 `Too many connections` 错误。

- **坑 3：Connection Pool 和 Thread Pool 的混淆** — 连接池（Connection Pool）是应用端的工具（如 HikariCP、Druid），用于复用数据库连接以降低 TCP 建立/断开的开销。线程池（Thread Pool）是 MySQL 服务端的机制，用于限制同时执行查询的线程数以避免 CPU 过载。两者名字相似但作用层面完全不同。

---

## 3. SQL 语句执行全流程

> 💡 **为什么需要了解执行流程？**

你写了一条 SQL，它不会"凭空生效"。MySQL 必须读懂你的意思、找出最优的执行方式，然后真正去磁盘上把数据取回来。如果你不理解这个流程，面对一条慢查询时你就只能祈祷——因为你不知道究竟是 SQL 本身写得烂（解析没问题但优化器选了糟糕的计划），还是存储引擎的磁盘 I/O 太慢。了解执行全流程，你就有了"逐环节排查"的能力。

### 怎么用

SQL 在 MySQL 内部的完整旅程，可以拆解为四个阶段：

```
1. 解析阶段（Parse）
   词法分析（Lexer）：SELECT → 关键字, users → 表名, id → 字段名
   语法分析（Parser）：构建 AST（抽象语法树），验证语法正确性
       └── 语法错误在此阶段报 "You have an error in your SQL syntax"

2. 预处理阶段（Preprocess / Resolve）
   检查表名是否存在、字段名是否存在于表中
   检查用户是否对该表有 SELECT 权限
   展开 SELECT * 为实际字段列表

3. 优化阶段（Optimize）
   查询优化器分析多种可能的执行方案，估算代价（Cost）
   方案包括：用哪个索引、表之间的 JOIN 顺序、是否用临时表
   选择代价最低的方案作为最终执行计划

4. 执行阶段（Execute）
   执行器按优化器制定的计划，逐步骤调用存储引擎的 API
   存储引擎从磁盘/内存中读取数据并返回
   执行器对结果集进行排序、分组、去重等后处理
   将结果集返回给客户端
```

### 试一试

MySQL 提供了 `SHOW PROFILE`（已弃用但仍可用）和 `EXPLAIN` 来窥探执行流程。一个更直观的方式是通过 `optimizer_trace`（优化器追踪）看到优化器的决策过程：

```sql
-- 开启优化器追踪（仅在当前会话生效）
SET optimizer_trace = 'enabled=on';

-- 执行一条相对复杂的查询（让优化器有多个选择）
SELECT o.id, u.name, o.amount
FROM orders o
JOIN users u ON o.user_id = u.id
WHERE o.amount > 100
ORDER BY o.amount DESC;

-- 查看优化器追踪结果
SELECT * FROM INFORMATION_SCHEMA.OPTIMIZER_TRACE\G

-- 输出包含 JSON 格式的优化过程（仅展示关键字段）：
-- "join_optimization": {
--   "condition_processing": {...},      -- 条件化简处理
--   "ref_optimizer_key_uses": [...],    -- 可用索引分析
--   "considered_execution_plans": [     -- 评估的执行方案列表
--     {
--       "plan_prefix": ["o"],
--       "table": "u",
--       "best_access_path": {...},       -- 最佳访问路径
--       "cost_for_plan": 10.5,           -- 该方案的估算代价
--       "chosen": true                   -- 是否被选中
--     }
--   ]
-- }

-- 关闭追踪
SET optimizer_trace = 'enabled=off';
```

- **坑 1：以为 SQL 是逐字执行的** — 新手常以为 SQL 的书写顺序就是执行顺序。实际上 SQL 的标准执行顺序是：FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT。最典型的表现是：你在 WHERE 中写了一个在 SELECT 中定义的别名（如 `WHERE total > 100`，而 total 是 `SELECT SUM(amount) AS total`），却被告知字段不存在——因为 WHERE 执行时 SELECT 尚未执行，total 这个别名还未产生。

- **坑 2：忽略预处理阶段的权限检查** — 如果你对一个没有权限的表执行 `SELECT`，错误不会发生在解析阶段（SQL 语法是正确的），而是发生在预处理阶段。了解这一点能帮你区分"语法错误"和"权限错误"的报错来源。

- **坑 3：优化阶段依赖统计信息** — 优化器不是"推理"出最优方案，而是根据表的数据统计信息（如行数、索引分布）"估算"代价。如果统计信息过期（例如大量数据插入后未执行 `ANALYZE TABLE`），优化器可能选错执行计划。这就是为什么生产环境定期维护统计信息很重要。

---

## 4. 查询优化器（Query Optimizer）工作原理

> 💡 **为什么需要了解优化器？**

同样是查 `user_id = 1`，走主键索引可能 0.001 秒，全表扫描可能 3 秒——巨大差距的背后是优化器的决策。优化器决定了每个查询的实际执行路径，但它的决策不总是正确的。理解优化器的工作原理，你才能通过索引设计、SQL 改写、Hint 提示来"引导"它做出更优选择。

### 怎么用

MySQL 使用基于代价的优化器（Cost-Based Optimizer, CBO）。它的核心逻辑是：**估算每条可能执行路径的"代价"（Cost），选择代价最低的那条**。

代价模型涉及三个主要因素：
- **CPU 代价**：比较、排序、聚合等计算操作的估算耗时
- **IO 代价**：从磁盘读取数据页数的估算
- **内存代价**：临时表、排序缓冲区等内存使用的估算

优化器的决策过程大致分为两步：

```
第一步：查询重写（Query Rewrite）
  - 移除不必要的括号
  - 简化常量表达式（如 WHERE 1=1 AND id=5 简化为 WHERE id=5）
  - 子查询物化/转换为 JOIN（如 IN 子查询 → semi-join）

第二步：访问路径选择（Access Path Selection）
  - 对每个涉表，分析可用的索引
  - 估算全表扫描的代价 vs 使用各个索引的代价
  - 对联表查询，对每种 JOIN 顺序和 JOIN 算法（NLJ/BNL/Hash Join）估算代价
  - 选择总体代价最低的组合
```

### 试一试

```sql
-- 准备演示数据
CREATE TABLE demo (id INT PRIMARY KEY, value INT, INDEX idx_value(value));
INSERT INTO demo VALUES (1,10), (2,20), (3,30), (4,40), (5,50), (6,60);

-- 查看优化器对该查询的选择
EXPLAIN SELECT * FROM demo WHERE value = 30;
-- 输出示例：
-- +----+-------------+-------+------+---------------+-----------+---------+-------+------+-------------+
-- | id | select_type | table | type | possible_keys | key       | key_len | ref   | rows | Extra       |
-- +----+-------------+-------+------+---------------+-----------+---------+-------+------+-------------+
-- |  1 | SIMPLE      | demo  | ref  | idx_value     | idx_value | 5       | const |    1 | NULL        |
-- +----+-------------+-------+------+---------------+-----------+---------+-------+------+-------------+
-- 优化器选择了 idx_value 索引（key=idx_value），rows=1 表示预估只扫描 1 行

-- 当数据量足够时，优化器可能选择全表扫描而非索引
EXPLAIN SELECT * FROM demo WHERE value > 0;
-- 输出示例（type=ALL 表示全表扫描）：
-- 优化器判断当需要回表取 > 30% 的行时，全表扫描比走索引再回表更经济
```

**优化器选择索引的基本原则**：
- 筛选性高的条件优先使用（如 `id = 100` 比 `status = 'active'` 更有筛选性）
- 覆盖索引（Covering Index）不需要回表，代价最低
- 当索引筛选后仍需回表读取大量数据行时，优化器倾向于全表扫描

- **坑 1：优化器可能选错索引** — 当索引的统计信息不够准确（如表中数据偏斜严重），优化器可能错误地选择全表扫描或使用了错误的索引。此时可以用 `FORCE INDEX(index_name)` 强制指定索引，或用 `ANALYZE TABLE` 更新统计信息。

- **坑 2：优化器不负责判断 SQL 逻辑是否正确** — 优化器只负责"如何在保证正确性的前提下最快地得到结果"，它不会告诉你 SQL 写得有问题。例如 `SELECT * FROM a JOIN b ON a.id = b.id WHERE b.name = 'test' GROUP BY a.name`——优化器会想办法高效执行它，但如果 GROUP BY 中的 a.name 和 SELECT 中的 * 冲突，那是 SQL 层的责任去报错或给出非确定性结果。

- **坑 3：EXPLAIN 显示的 rows 只是估算值** — 优化器用统计信息估算需要扫描的行数，实际执行时扫描的行数可能相差甚远。当 EXPLAIN 显示 rows=1000 但查询实际需要 5 秒时，很可能是统计信息严重过期。定期执行 `ANALYZE TABLE` 更新统计信息是维护习惯。

---

## 📖 知识扩展：查询缓存（Query Cache）与 MySQL 8.0 的废弃

查询缓存（Query Cache）是 MySQL 5.7 及之前版本中的一个功能，它在 SQL 层缓存 SELECT 语句的完整文本和对应的结果集。当下次执行完全相同的 SQL 时（必须完全一致，包括空格和大小写），MySQL 直接从缓存返回结果，跳过解析、优化和执行阶段。

听起来很棒，为什么 MySQL 8.0 彻底删除了它？

**废弃原因**：
1. **命中条件苛刻**：SQL 必须逐字符一致。`SELECT * FROM t WHERE id=1` 和 `SELECT * FROM t WHERE id = 1`（多一个空格）被视为不同查询，缓存失效。
2. **失效范围过大**：只要表有任何写入操作（INSERT/UPDATE/DELETE），该表的所有缓存条目全部失效。在高并发写入场景下，缓存被不断清空又填充，反而成为性能瓶颈。
3. **锁竞争严重**：查询缓存是一个全局互斥锁保护的共享资源。高并发下，多个线程同时读写缓存时因锁竞争导致真正的查询被阻塞。
4. **替代方案更优**：应用层缓存（Redis、Memcached）提供更灵活的控制粒度、更高的命中率和无锁竞争。

MySQL 8.0 中，`query_cache_size` 等参数已被移除。如果查看官方文档，相关页面会标注 "Removed in MySQL 8.0"。在现代 MySQL 环境中，性能优化应该把精力放在索引设计、SQL 改写和应用层缓存上，而不是怀念查询缓存。

---

## 5. EXPLAIN 输出与执行流程的关联

> 💡 **为什么需要 EXPLAIN？**

上面讲了这么多架构和流程，你可能会问：我怎么知道我的 SQL 实际走了哪条路？优化器选了哪个索引？扫描了多少行？EXPLAIN 就是 MySQL 提供的"透视镜"——它把优化器制定的执行计划以表格形式呈现出来，让你看到 SQL 在数据库内部的实际执行路径。

### 怎么用

在任意 SELECT、DELETE、INSERT、UPDATE 语句前加上 `EXPLAIN` 关键字即可。MySQL 8.0 还支持 `EXPLAIN FORMAT=JSON` 输出更详细的 JSON 格式执行计划，以及 `EXPLAIN ANALYZE`（MySQL 8.0.18+）输出实际运行时间而非估算值。

EXPLAIN 输出中的关键字段及其含义：

| 字段 | 含义 | 关键值 |
|------|------|--------|
| `id` | 查询的序号，标识执行的先后顺序 | 数字越大越先执行 |
| `select_type` | 查询类型 | SIMPLE（简单查询）、PRIMARY（主查询）、SUBQUERY（子查询）、DERIVED（派生表） |
| `table` | 当前步骤访问的表名 | - |
| `type` | 访问类型（越靠前越好） | **性能从好到差**：system > const > eq_ref > ref > range > index > ALL |
| `possible_keys` | 可能使用的索引 | 候选索引列表 |
| `key` | 实际使用的索引 | 优化器最终选定的索引，NULL 表示未用索引 |
| `rows` | 估算扫描的行数 | 这是优化器的估算值，不是实际值 |
| `filtered` | 经过 WHERE 过滤后剩余行数百分比 | 100 表示无过滤 |
| `Extra` | 额外信息 | Using index（覆盖索引）、Using temporary（临时表）、Using filesort（文件排序）、Using where（WHERE 过滤） |

### 试一试

```sql
-- 创建测试表和数据
CREATE TABLE employees (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),
    dept_id INT,
    salary DECIMAL(10,2),
    INDEX idx_dept (dept_id),
    INDEX idx_salary (salary)
);

INSERT INTO employees (name, dept_id, salary) VALUES
('张三', 1, 5000), ('李四', 1, 6000), ('王五', 2, 5500),
('赵六', 2, 7000), ('孙七', 3, 4500), ('周八', 3, 8000);

-- 示例 1：简单的主键查询（最优访问类型 const）
EXPLAIN SELECT * FROM employees WHERE id = 3;
-- 预期输出（type=const，rows=1）：
-- +----+-------------+-----------+-------+---------+-------+------+-------+
-- | id | select_type | table     | type  | key     | ref   | rows | Extra |
-- +----+-------------+-----------+-------+---------+-------+------+-------+
-- |  1 | SIMPLE      | employees | const | PRIMARY | const |    1 | NULL  |
-- +----+-------------+-----------+-------+---------+-------+------+-------+

-- 示例 2：使用普通索引查询（type=ref）
EXPLAIN SELECT * FROM employees WHERE dept_id = 1;
-- 预期输出（type=ref，可能有多行）：
-- | type | key      | rows | Extra  |
-- | ref  | idx_dept |    4 | NULL   |

-- 示例 3：用 EXPLAIN ANALYZE 查看实际执行时间（MySQL 8.0.18+）
EXPLAIN ANALYZE SELECT e.name, e.salary
FROM employees e
WHERE e.dept_id = 1 AND e.salary > 5000;
-- 输出包含实际耗时和行数（非估算），例如：
-- -> Filter: (e.salary > 5000)  (actual time=0.032..0.038 rows=2 loops=1)
--     -> Index lookup on e using idx_dept (dept_id=1)  (actual time=0.018..0.025 rows=4 loops=1)

-- 示例 4：多表 JOIN 的 EXPLAIN（注意 id 列的递增关系）
CREATE TABLE departments (id INT PRIMARY KEY, name VARCHAR(20));
INSERT INTO departments VALUES (1, '技术部'), (2, '市场部');

EXPLAIN SELECT e.name, d.name
FROM employees e
JOIN departments d ON e.dept_id = d.id
WHERE e.salary > 5500;
-- id 相同的行从上到下执行（同一层级），id 不同的行先大后小执行（嵌套子查询）
```

- **坑 1：EXPLAIN 不执行查询（EXPLAIN ANALYZE 除外）** — 普通的 `EXPLAIN` 只展示估算的执行计划，不会真正执行 SQL。这意味着 `EXPLAIN SELECT ...` 不会产生任何副作用，但也不会反映实际的数据量影响。需要真实耗时数据时用 `EXPLAIN ANALYZE`（MySQL 8.0.18+），它会实际执行查询并统计每一步的真实耗时。

- **坑 2：rows 是估算值，不是精确值** — 前面多次提到，这里再强调一次：EXPLAIN 的 `rows` 基于 `INFORMATION_SCHEMA` 的统计信息，可能与实际扫描行数相差几倍甚至几十倍。如果怀疑统计信息不准确，先执行 `ANALYZE TABLE 表名` 刷新统计。

- **坑 3：Extra 中 Using filesort 和 Using temporary 是性能预警信号** — `Using filesort` 表示查询需要额外排序操作（通常因为 ORDER BY 没有走有序索引），`Using temporary` 表示需要创建临时表（通常因为 GROUP BY / DISTINCT 无法利用索引去重）。这两个标记出现时，说明查询的这部分操作不能在存储引擎层完成，需要在 SQL 层做额外工作，通常意味着性能可优化空间较大。

---

## ✅ 你已经学会了什么

- [ ] 我能画出 MySQL 的三层架构图，并说出连接层、SQL 层、存储引擎层各自的职责
- [ ] 我理解连接线程的"一连接一线程"模型，知道如何查看和管理连接数
- [ ] 我知道 Connection Pool（应用端）和 Thread Pool（服务端）的区别
- [ ] 我能描述一条 SQL 从解析到执行经历的四个阶段（Parse → Preprocess → Optimize → Execute）
- [ ] 我理解查询优化器基于代价选择执行方案的工作原理
- [ ] 我知道为什么 MySQL 8.0 废弃了查询缓存（命中条件苛刻、失效范围大、锁竞争、替代方案更优）
- [ ] 我能用 EXPLAIN 分析 SQL 的执行计划，读懂 type、key、rows、Extra 等核心字段
- [ ] 我知道 EXPLAIN 的 rows 是估算值，以及 Using filesort / Using temporary 的含义
- [ ] 我能结合 EXPLAIN 的输出回溯优化器的决策，判断是否该加索引或改写 SQL

---

## 📚 延伸阅读

- 想深入了解：MySQL 8.0 引入了 Hash Join 算法优化多表关联查询——搜索 "MySQL 8.0 Hash Join" 了解其与 Nested Loop Join 的区别
- 相关知识点：索引底层结构（B+ 树）决定了存储引擎层如何快速定位数据（见 `MySQL-索引原理.md`）
- 实战方向：可通过 `performance_schema` 和 `sys schema` 监控 SQL 各阶段的真实耗时——搜索 "MySQL performance_schema 查询分析" 以了解生产级性能诊断
