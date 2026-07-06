# MySQL 索引优化实践（MySQL Index Optimization in Practice）

> 📌 **适用版本**：MySQL 8.0+（Performance Schema 及在线 DDL 在不同版本中有差异）
> 📖 **前置要求**：建议先阅读 `24-MySQL索引原理.md`（深入理解 B+Tree、回表、ICP、最左前缀、索引失效），以及 `14-慢查询分析与优化.md`（理解 EXPLAIN 输出和慢查询日志）

---

## 1. 索引创建策略

### 「为什么需要它」

> 💡 **知道索引原理后，第一个实际问题就是"怎么建"**

上一份文件讲了 B+Tree、回表、最左前缀——这些都是"为什么"的知识。到了这一步，你需要的是"怎么做的清单。面对一张新表或一条慢查询，索引不是随便在 WHERE 列的每个字段上加一个索引就完事——那叫"索引乱建"，不仅浪费空间，还会拖慢写入。本节整理三种核心策略：前缀索引、覆盖索引、联合索引 vs 单列索引的选择逻辑。

### 「怎么用」

#### 策略 1：前缀索引（Prefix Index）

**适用场景**：VARCHAR/TEXT 列很长，完整字段建索引太大导致每页存放行数太少，B+Tree 高度增加。

前缀索引只取列值的前 N 个字符建索引，以空间换去"够用"的选择性：

```sql
-- 评估前缀的选择性
SELECT 
    COUNT(DISTINCT LEFT(email, 5)) / COUNT(*) AS prefix5_selectivity,
    COUNT(DISTINCT LEFT(email, 10)) / COUNT(*) AS prefix10_selectivity,
    COUNT(DISTINCT email) / COUNT(*) AS full_selectivity
FROM users;
-- 如果 prefix10_selectivity 已经接近 full_selectivity，取 10 即可

-- 创建前缀索引
CREATE INDEX idx_email_prefix ON users(email(10));
-- 只取 email 的前 10 个字符建索引，索引体积大幅缩小
```

**前缀索引不能用于覆盖索引和 ORDER BY**：索引中只存了前 10 个字符，无法覆盖完整的列值。

#### 策略 2：覆盖索引（Covering Index）

**适用场景**：查询仅需要少数列，可将这些列全部纳入一个联合索引，消除回表。

```sql
-- 查询模式：SELECT user_id, status, amount FROM orders WHERE user_id = ? AND status = ?
-- 为覆盖此查询，将 SELECT 中的所有列纳入索引
CREATE INDEX idx_cover_query ON orders(user_id, status, amount);
-- EXPLAIN 输出 Extra: Using index（覆盖索引，无回表）
```

联合索引列顺序原则：**等值条件 → 范围条件 → 需要排序的列 → SELECT 中需要覆盖的列**。

#### 策略 3：联合索引 vs 单列索引

| 场景 | 推荐 | 原因 |
|------|------|------|
| `WHERE A=1 AND B=2 AND C=3`（全是等值） | 联合索引 `(A, B, C)` 或 `(B, A, C)` 等 | 一个索引覆盖所有条件 |
| `WHERE A=1` 或 `WHERE B=2`（OR / 分散查询） | 两个单列索引 | 联合索引只有 A 在最左时才能用 |
| `WHERE A=1 ORDER BY B` | 联合索引 `(A, B)` | 索引覆盖了过滤 + 排序，避免 filesort |
| `WHERE A=1 AND B>10 AND C=5` | 联合索引 `(A, B, C)` 或 `(A, C, B)` | C 虽然无法精确匹配（B 是范围），但 ICP 可辅助过滤 |
| 写入远多于读取 | 严格控制索引数量 | 每个索引都是写入瓶颈 |

**核心决策流程**：

```
查询中有多个条件？
    ├── 全都是等值 → 联合索引（列顺序：选择性高的放前面）
    ├── 有范围条件 → 联合索引（等值在前，范围在后）
    ├── OR 连接不同列 → 单列索引（或改用 UNION）
    └── 不确定 → 创建联合索引，EXPLAIN 实测验证
```

### 「试一试」

```sql
-- 准备测试表
CREATE TABLE index_strategy_demo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    email VARCHAR(100),
    nickname VARCHAR(50),
    status VARCHAR(20),
    amount DECIMAL(10, 2),
    created_at DATETIME,
    comment TEXT
);

INSERT INTO index_strategy_demo (user_id, email, nickname, status, amount, created_at, comment)
VALUES
    (1, 'zhangsan@example.com', '张三', '活跃', 100.00, '2024-01-15 10:00:00', '第一条评论内容'),
    (2, 'lisi@example.com', '李四', '活跃', 200.00, '2024-02-20 11:00:00', '第二条'),
    (1, 'wangwu@test.com', '王五', '休眠', 150.00, '2024-03-10 09:00:00', '第三条评论'),
    (3, 'zhaoliu@example.com', '赵六', '停用', 300.00, '2024-03-25 14:00:00', '第四条');

-- 实验1：前缀索引 —— 对长列 email 建前缀索引
-- 先评估不同前缀长度的选择性
SELECT 
    COUNT(DISTINCT LEFT(email, 5)) / COUNT(*) AS pf5,
    COUNT(DISTINCT LEFT(email, 8)) / COUNT(*) AS pf8,
    COUNT(DISTINCT LEFT(email, 15)) / COUNT(*) AS pf15,
    COUNT(DISTINCT email) / COUNT(*) AS full_all
FROM index_strategy_demo;
-- 选择选择性接近 1.0 的最短前缀长度

CREATE INDEX idx_email_prefix ON index_strategy_demo(email(8));
EXPLAIN SELECT * FROM index_strategy_demo WHERE email = 'zhangsan@example.com';
-- key: idx_email_prefix, type: ref —— 前缀索引生效

-- 实验2：覆盖索引 —— 为高频查询量身定制
-- 假设高频查询：SELECT user_id, status, amount FROM ... WHERE user_id = ? AND status = ?
CREATE INDEX idx_cover ON index_strategy_demo(user_id, status, amount);

EXPLAIN SELECT user_id, status, amount FROM index_strategy_demo
WHERE user_id = 1 AND status = '活跃';
-- Extra: Using index —— 覆盖索引，零回表

-- 对比 SELECT *（同样查询条件）：
EXPLAIN SELECT * FROM index_strategy_demo WHERE user_id = 1 AND status = '活跃';
-- Extra: (空) —— 需要回表获取 comment / email 等不在索引中的列

-- 实验3：联合索引 vs 单列索引对比
-- 场景：WHERE user_id = ? ORDER BY created_at
-- 方案A：单列索引（需要额外排序）
CREATE INDEX idx_user_single ON index_strategy_demo(user_id);
EXPLAIN SELECT * FROM index_strategy_demo WHERE user_id = 1 ORDER BY created_at;
-- Extra: Using filesort —— 索引只过滤了 user_id，排序需要额外操作

-- 方案B：联合索引（覆盖过滤+排序）
CREATE INDEX idx_user_time ON index_strategy_demo(user_id, created_at);
EXPLAIN SELECT * FROM index_strategy_demo WHERE user_id = 1 ORDER BY created_at;
-- Extra: (无 filesort) —— 索引同时完成了过滤和排序
```

### 「⚠️ 常见坑」

- **坑 1：前缀索引设得太短导致选择性崩溃** — `LEFT(email, 3)` 可能大量重复，丢失了索引的过滤能力。务必通过 `COUNT(DISTINCT LEFT(col, n)) / COUNT(*)` 验证前缀长度。
- **坑 2：覆盖索引列太多导致写入瘫痪** — 一个包含 6 列的覆盖索引看似覆盖了多种查询，但每次 INSERT 都要写这个巨大的索引。覆盖索引要为目标查询精准设计，不是放得越多越好。
- **坑 3：忘了前缀索引不能做覆盖索引** — 前缀索引只存储了前 N 个字符，无法覆盖完整列值。如果查询需要完整的 email 列，前缀索引无法触发 `Using index`。

---

## 2. 索引监控（慢查询日志 + EXPLAIN + Performance Schema）

### 「为什么需要它」

> 💡 **索引创建不是一劳永逸的——你需要持续监控**。

上线时创建的索引，三个月后可能因为数据分布变化而不再高效。原来走索引的查询，现在优化器选择了全表扫描。索引监控（Index Monitoring）就是持续追踪三件事：哪些查询在变慢、哪些索引从未被使用、当前执行计划是否与预期一致。

### 「怎么用」

**工具一：慢查询日志**——捕获超时 SQL（详见 `14-慢查询分析与优化.md`）：

```sql
-- 确认慢查询日志已开启
SHOW VARIABLES LIKE 'slow_query_log';

-- 查看累计慢查询数量
SHOW GLOBAL STATUS LIKE 'Slow_queries';
-- 结合时间点对比，可评估慢查询的增长率
```

**工具二：EXPLAIN**——分析单条查询的执行计划：

```sql
-- 基本分析
EXPLAIN SELECT * FROM orders WHERE user_id = 5 AND status = 'pending';

-- JSON 格式（更详细，包含查询成本 cost_info）
EXPLAIN FORMAT=JSON SELECT * FROM orders WHERE user_id = 5;

-- 实测分析（MySQL 8.0.18+，实际执行并统计耗时）
EXPLAIN ANALYZE SELECT * FROM orders WHERE user_id = 5;
-- 输出包含每一步的实际执行时间和行数，比预估更可靠
```

**工具三：Performance Schema（性能模式）**——索引使用情况的系统级监控：

```sql
-- 确认 Performance Schema 已启用
SHOW VARIABLES LIKE 'performance_schema';
-- 应为 ON

-- 查看哪些索引从未被使用（MySQL 8.0+）
SELECT 
    object_schema AS '数据库',
    object_name AS '表名',
    index_name AS '索引名'
FROM performance_schema.table_io_waits_summary_by_index_usage
WHERE index_name IS NOT NULL
  AND count_star = 0       -- 从未被读取
  AND index_name <> 'PRIMARY'  -- 排除主键
ORDER BY object_schema, object_name;
-- 输出中 count_star = 0 的索引 → 完全没有被使用 → 可以考虑删除

-- 查看哪些索引被频繁使用
SELECT 
    object_schema,
    object_name,
    index_name,
    count_star AS 使用次数,
    count_read AS 读次数,
    count_write AS 写次数
FROM performance_schema.table_io_waits_summary_by_index_usage
WHERE index_name IS NOT NULL
  AND count_star > 0
ORDER BY count_star DESC
LIMIT 20;

-- 使用 sys 库的简便视图（MySQL 8.0 内置）
SELECT * FROM sys.schema_unused_indexes;
-- 直接列出所有未使用的索引（schema 和表名、索引名）
```

**监控体系总结**：

| 监控维度 | 工具 | 关注指标 |
|----------|------|----------|
| 查询变慢 | 慢查询日志 + mysqldumpslow | 慢查询数量、单条查询耗时、锁等待时间 |
| 执行计划异常 | EXPLAIN / EXPLAIN ANALYZE | type=ALL、Using filesort、Using temporary、rows 估算偏差 |
| 索引使用率 | Performance Schema + sys 库 | count_star = 0 的索引、读写比例、索引写入开销 |
| 数据分布变化 | `SHOW INDEX` + `ANALYZE TABLE` | Cardinality 变化、选择性下降趋势 |

### 「试一试」

```sql
-- 全面索引监控的操作流程

-- 步骤1：确认 Performance Schema 数据采集已启用
SELECT * FROM performance_schema.setup_consumers 
WHERE name LIKE '%waits%';  -- events_waits_current 应为 YES

-- 步骤2：创建测试表并模拟使用
CREATE TABLE monitor_test (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    product_name VARCHAR(100),
    INDEX idx_user (user_id),
    INDEX idx_product (product_name)   -- 这个索引故意不使用
);

INSERT INTO monitor_test (user_id, product_name) VALUES 
    (1, '机械键盘'), (2, '显示器'), (1, '鼠标');

-- 模拟对 idx_user 的查询（不查询 idx_product）
SELECT * FROM monitor_test WHERE user_id = 1;
SELECT * FROM monitor_test WHERE user_id = 2;

-- 步骤3：检查索引使用情况（等 Performance Schema 统计更新后）
-- 注意：Performance Schema 的数据需要一定时间才能反映最新统计
SELECT 
    object_name AS 表名,
    index_name AS 索引名,
    count_star AS 使用次数,
    count_read AS 读操作次数
FROM performance_schema.table_io_waits_summary_by_index_usage
WHERE object_schema = DATABASE()
  AND object_name = 'monitor_test';
-- 预期输出：idx_user 有使用次数；idx_product 的 count_star 为 0

-- 步骤4：使用 sys 库快速查看
SELECT * FROM sys.schema_redundant_indexes
WHERE table_schema = DATABASE();
-- 如果存在冗余索引（如已有 (A,B) 又建了 (A)），会在此处列出
```

### 「⚠️ 常见坑」

- **坑 1：Performance Schema 消耗额外资源，但默认采样足够** — Performance Schema 在 MySQL 8.0 默认启用，对性能的影响通常在 5% 以内。但如果你在生产环境中全量开启所有 instrument（监控项），开销可能显著提升。只开启你真正需要的监控指标。
- **坑 2：重启后 Performance Schema 统计归零** — Performance Schema 的数据在 MySQL 重启后会重置（因为存在内存中）。不要基于刚重启后的零统计来删除索引。应积累至少一周的生产流量数据再做判断。
- **坑 3：sys.schema_unused_indexes 不是绝对可靠的** — 该视图基于 `table_io_waits_summary_by_index_usage`，只统计打开的表和索引。如果某张表自重启后从未被访问，其索引也会被标记为"未使用"——但这不代表它真的不需要。结合业务知识，确认该表是否还有期被查询。

> 📖 **知识扩展**：MySQL 8.0.3+ 支持不可见索引（Invisible Index），这是索引删除前的"安全测试"。将索引设为不可见（`ALTER TABLE t ALTER INDEX idx_name INVISIBLE`）后，优化器对该索引视而不见，但索引的实际维护仍在进行。如果不可见后查询性能没有明显下降，再决定删除——这比直接删除后性能崩了再重建要安全得多。使用 `sys.schema_unused_indexes` 找到候选索引后，先用不可见做验证，一个也没变慢再删除。

---

## 3. 冗余索引与未使用索引检测

### 「为什么需要它」

> 💡 **多余的索引是默默消耗资源的寄生虫**

每多一个索引：
- INSERT 多写一次索引的 B+Tree
- UPDATE 如果涉及索引列，要更新索引树中的记录（先删除旧记录、再插入新记录）
- 磁盘空间被占用
- Buffer Pool 争抢内存（索引页挤占数据页的缓存空间）

这些开销是持续的，每天每时每刻都在发生——而业务开发中大家只关心"能不能走索引"，极少有人主动删除索引。定期清理冗余和未使用索引能直接提升写入性能，回收磁盘和内存。

### 「怎么用」

**冗余索引（Redundant Index）** 是指一个索引已经被另一个索引完全覆盖。MySQL 8.0 的 `sys.schema_redundant_indexes` 视图可以自动检测：

```sql
-- 查看所有冗余索引
SELECT * FROM sys.schema_redundant_indexes;
-- 输出示例：
-- table_schema | table_name | redundant_index_name | redundant_index_columns | dominant_index_name | dominant_index_columns
-- mydb         | orders     | idx_user             | user_id                 | idx_user_status     | user_id, status
-- ↑ 含义：idx_user(user_id) 是冗余的，因为它被 idx_user_status(user_id, status) 覆盖了
```

**常见冗余模式**：

| 已有索引 | 冗余索引 | 冗余原因 |
|----------|----------|----------|
| `PRIMARY KEY (id)` | `UNIQUE INDEX (id)` | 主键已经是唯一的 |
| `INDEX (A, B)` | `INDEX (A)` | `(A, B)` 的左前缀已经覆盖了 `(A)` |
| `UNIQUE (A, B)` | `INDEX (A)` | 同上 |
| `INDEX (A, B)` | `INDEX (A, B)`（同名重复） | 重复建索引 |

**未使用索引**的检测方法（见第 2 节 Performance Schema 部分）：`sys.schema_unused_indexes`。

### 「试一试」

```sql
-- 创建包含冗余索引的测试表
CREATE TABLE redundant_test (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    status VARCHAR(20),
    create_time DATETIME,
    -- 以下索引存在冗余
    INDEX idx_user (user_id),                        -- 冗余！被 idx_user_status 覆盖
    INDEX idx_user_status (user_id, status),         -- 主索引
    INDEX idx_status (status),                       -- 不冗余
    INDEX idx_user_dup (user_id)                     -- 冗余！与 idx_user 完全重复
);

-- 使用 sys 库检测冗余索引
SELECT 
    redundant_index_name AS '冗余索引',
    redundant_index_columns AS '冗余列',
    dominant_index_name AS '被主索引覆盖',
    sql_drop_index AS '删除语句'
FROM sys.schema_redundant_indexes
WHERE table_schema = DATABASE()
  AND table_name = 'redundant_test';
-- 输出：idx_user 和 idx_user_dup 列为冗余

-- 使用 sys 库检测未使用索引（需要积累查询流量后才有意义）
SELECT * FROM sys.schema_unused_indexes
WHERE object_schema = DATABASE()
  AND object_name = 'redundant_test';
-- 如果某索引的 count_star = 0，且表确实在被使用，说明该索引从未被用到

-- 安全删除索引（先设为不可见再删除）
ALTER TABLE redundant_test ALTER INDEX idx_user INVISIBLE;
-- 观察一段时间后再决定是否删除
ALTER TABLE redundant_test DROP INDEX idx_user;
```

### 「⚠️ 常见坑」

- **坑 1：只看 sys.schema_redundant_indexes 就删除索引** — sys 库的冗余检测基于最左前缀规则，但并不是所有"冗余"都该删。例如 `INDEX(A, B)` 和 `INDEX(B)` 不是冗余关系，但如果你依赖 `INDEX(A)` 来强制某个查询选索引（优化器提示），删除后可能影响执行计划。删除前确认该索引确实没有业务用途。
- **坑 2：在写入高峰期删除索引** — `DROP INDEX` 在大表上是锁表操作（在 MySQL 8.0 中部分场景支持在线删除），但仍有性能开销。应在业务低峰期操作。
- **坑 3：消除冗余索引后写入性能没有肉眼可见提升** — 如果只有两三个冗余索引，删除的收益很小。冗余索引的清理是"健康习惯"而非"性能急救"——真正的大收益来自清理大表上的宽联合索引或其他低效索引。

---

## 4. 索引碎片化（Index Fragmentation）与定期重建

### 「为什么需要它」

> 💡 **索引用久了会"长歪"——碎片化是隐性的性能杀手**。

InnoDB 的 B+Tree 索引在频繁的 INSERT、UPDATE、DELETE 操作后，会产生两种碎片：

- **逻辑碎片**：页分裂后产生的半满页——数据逻辑上有 100 行，但物理上分布在 200 个半满的页中，扫描时读取的页数翻倍
- **物理碎片**：数据文件和索引文件在磁盘上不连续，导致随机 I/O 消耗更多磁盘寻道时间

定期检查和重建碎片化严重的索引，能把扫描的页数拉回正常水平，提升范围查询和大批量扫描的速度。

### 「怎么用」

**判断碎片化程度**：

```sql
-- 查看表的碎片情况
SELECT 
    TABLE_NAME,
    ROUND(DATA_LENGTH / 1024 / 1024, 2) AS data_mb,
    ROUND(INDEX_LENGTH / 1024 / 1024, 2) AS index_mb,
    ROUND(DATA_FREE / 1024 / 1024, 2) AS free_mb,
    -- DATA_FREE 越大说明碎片越多
    ROUND(DATA_FREE / (DATA_LENGTH + INDEX_LENGTH) * 100, 2) AS fragmentation_pct
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE()
  AND DATA_FREE > 0
ORDER BY DATA_FREE DESC;
-- 碎片率 fragmentation_pct > 20% 且 DATA_FREE > 100MB 时建议考虑重建
```

**重建索引的方式**：

```sql
-- 方式1：OPTIMIZE TABLE（重建表 + 所有索引，但会锁表）
OPTIMIZE TABLE large_table;
-- MySQL 内部实际是 ALTER TABLE ... ENGINE=InnoDB 的快捷方式
-- 缺点：锁表，大表执行期间无法写入

-- 方式2：ALTER TABLE ... ENGINE=InnoDB（效果同 OPTIMIZE）
ALTER TABLE large_table ENGINE=InnoDB;
-- 同上，也是锁表操作

-- 方式3：pt-online-schema-change（在线重建，不锁表）—— 详见第5节
-- 适合大表在生产环境执行
```

**OPTIMIZE TABLE 的实际效果**：
- 重新组织 InnoDB 表空间，合并碎片化的页
- 重建所有索引，消除索引碎片
- 重新计算统计信息（Cardinality）
- 释放已删除数据占用的空间

### 「试一试」

```sql
-- 模拟碎片化并观察重建效果

-- 步骤1：创建表并大量插入/删除制造碎片
CREATE TABLE frag_test (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100),
    val INT,
    INDEX idx_val (val)
) ENGINE=InnoDB;

-- 用存储过程插入 10000 行（简化演示，实际执行需写完整过程）
-- 删除部分行制造碎片
DELETE FROM frag_test WHERE id % 3 = 0;  -- 删除三分之一的行

-- 步骤2：查看当前碎片率
SELECT 
    TABLE_NAME,
    ROUND(DATA_LENGTH / 1024, 0) AS data_kb,
    ROUND(INDEX_LENGTH / 1024, 0) AS index_kb,
    ROUND(DATA_FREE / 1024, 0) AS free_kb,
    ROUND(DATA_FREE / (DATA_LENGTH + INDEX_LENGTH + 1) * 100, 1) AS frag_pct
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE()
  AND TABLE_NAME = 'frag_test';
-- 输出示例：
-- TABLE_NAME | data_kb | index_kb | free_kb | frag_pct
-- frag_test  | 450     | 220      | 380     | 56.5%
-- ↑ 56.5% 碎片率较高，存在大量未回收空间

-- 步骤3：重建索引
OPTIMIZE TABLE frag_test;
-- 输出：
-- Table          | Op       | Msg_type | Msg_text
-- mydb.frag_test | optimize | status   | OK

-- 步骤4：再次查看碎片率
SELECT 
    TABLE_NAME,
    ROUND(DATA_LENGTH / 1024, 0) AS data_kb,
    ROUND(INDEX_LENGTH / 1024, 0) AS index_kb,
    ROUND(DATA_FREE / 1024, 0) AS free_kb,
    ROUND(DATA_FREE / (DATA_LENGTH + INDEX_LENGTH + 1) * 100, 1) AS frag_pct
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE()
  AND TABLE_NAME = 'frag_test';
-- DATA_FREE 显著下降，碎片率回归正常（接近 0%）
```

### 「⚠️ 常见坑」

- **坑 1：在生产高峰期执行 OPTIMIZE TABLE** — OPTIMIZE TABLE 会重建整张表 + 所有索引，执行期间锁表。对于几 GB 的大表，锁表时间可能长达几分钟到几十分钟。务必在业务低峰期执行，或使用 pt-online-schema-change 在线重建。
- **坑 2：频繁 OPTIMIZE TABLE 比碎片本身的危害更大** — 碎片率 5% 或 50MB 以内的碎片，无需操心。碎片化对性能的影响通常只在大量顺序扫描（range、全表扫）时才显著，对点查（`WHERE id = 5`）的影响可以忽略不计。
- **坑 3：误认为 DATA_FREE 等于所有可回收空间** — InnoDB 的 DATA_FREE 只表示表空间文件中的空闲空间，不能精确映射到"碎片化程度"。例如某些 InnoDB 配置下，表空间大小只增不减，但内部的页利用率可能是满的。需要结合 `innodb_file_per_table` 配置和实际查询性能变化来判断是否需要重建。

---

## 5. 大表添加索引的在线 DDL（pt-online-schema-change）

### 「为什么需要它」

> 💡 **给千万级大表加索引 = 锁表好几分钟 = 业务中断**

在 MySQL 5.5 及之前，`ALTER TABLE ... ADD INDEX` 是全程锁表操作——执行期间所有写入操作排队等待，用户看到的页面卡住、订单提交超时。虽然 MySQL 5.6+ 引入了原生的在线 DDL（Online DDL）能力，但在大表上直接执行 ALTER TABLE 仍然存在主从延迟、回滚代价高等风险。更重要的是——万一执行过程出问题，没有断点续传能力。

社区工具 **pt-online-schema-change**（Percona Toolkit 的一部分）解决了这些问题：
- 不锁表，业务读写不受影响
- 支持暂停和恢复
- 控制主从延迟
- 提供实时进度

### 「怎么用」

**pt-online-schema-change 的工作原理**（四步曲）：

```
原始表 orders ────→ pt-osc 创建一张影子表 _orders_new ────→ 批量复制数据
                                                                    │
                            ┌───────────────────────────────────────┘
                            ▼
                    通过触发器同步增量数据（原始表的 INSERT/UPDATE/DELETE 同步到影子表）
                            │
                            ▼
                    数据同步完成后 ────→ RENAME TABLE orders TO _orders_old, _orders_new TO orders
                            │
                            ▼
                    清理旧表 _orders_old（可选）
```

**基本用法**：

```bash
# 语法格式
pt-online-schema-change \
    --host=127.0.0.1 \
    --port=3306 \
    --user=root \
    --password=your_password \
    --alter "ADD INDEX idx_user_status (user_id, status)" \
    D=mydb,t=orders \
    --execute   # 去掉 --execute 则为 dry-run 预览模式
```

**常用参数说明**：

| 参数 | 说明 |
|------|------|
| `--alter` | DDL 语句（要执行的表结构变更） |
| `--dry-run` | 预览模式，不实际执行 |
| `--max-load` | 当服务器负载超过阈值时自动暂停 |
| `--critical-load` | 当负载达到危险级别时终止操作 |
| `--chunk-size` | 批量复制的行数（默认 1000） |
| `--max-lag` | 允许的最大从库延迟秒数 |
| `--execute` | 确认执行（不加此参数只做检查） |
| `--charset` | 字符集（中文推荐 utf8mb4） |
| `--recursion-method` | 检测从库的方式（dsn 或 processlist） |

**安全措施**（生产环境必须了解）：

```bash
# 示例：给大表安全加索引
pt-online-schema-change \
    --host=127.0.0.1 \
    --user=root \
    --password=yourpass \
    --alter "ADD INDEX idx_user_status (user_id, status)" \
    D=mydb,t=orders \
    --max-load="Threads_running=50" \       # 活跃线程超过 50 则暂停
    --critical-load="Threads_running=100" \  # 活跃线程超过 100 则终止
    --max-lag=5 \                            # 从库延迟超过 5 秒则暂停
    --chunk-size=500 \                       # 每批 500 行
    --chunk-time=0.5 \                       # 每批不超过 0.5 秒
    --no-drop-old-table \                    # 保留旧表（便于回滚）
    --execute                                # 开始执行
```

### 「试一试」

```sql
-- 模拟场景：了解 pt-osc 的行为

-- 步骤1：创建一张模拟"大表"
CREATE TABLE large_orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    product_id INT,
    amount DECIMAL(10, 2),
    status VARCHAR(20),
    created_at DATETIME,
    INDEX idx_user (user_id)
) ENGINE=InnoDB;

-- 步骤2：假设表在持续写入，我们需要在线添加索引
-- 直接在 MySQL 中执行（MySQL 5.6+ 原生在线 DDL）：
ALTER TABLE large_orders ADD INDEX idx_status (status), ALGORITHM=INPLACE, LOCK=NONE;
-- ALGORITHM=INPLACE → 在原表空间内操作（不复制整张表）
-- LOCK=NONE        → 不锁定，允许并发读写
-- 但！大表上即使 ALGORITHM=INPLACE，仍可能导致主从延迟

-- 步骤3：对比：使用 pt-osc 的命令（在终端中执行，这里以注释展示）
-- pt-online-schema-change \
--     --alter "ADD INDEX idx_status (status)" \
--     D=mydb,t=large_orders \
--     --execute
-- pt-osc 的优势：可中断、可限速、主从延迟可控

-- 步骤4：验证索引添加成功
SHOW INDEX FROM large_orders;
-- 查看 idx_status 是否出现在列表中
```

### 「⚠️ 常见坑」

- **坑 1：大表直接 ALTER TABLE 而不使用 pt-osc** — MySQL 8.0 原生在线 DDL 比早期版本好很多，但仍有两个风险：(1) 无法限速，全力以赴可能跑满磁盘 I/O；(2) 如果 ALTER 失败，回滚数据代价巨大，而 pt-osc 失败后影子表直接删除，原始表不受影响。
- **坑 2：pt-osc 需要足够磁盘空间** — pt-osc 创建了原始表的副本（影子表），需要额外的磁盘空间。磁盘使用率达到 90% 的表，需要先清理足够空间。
- **坑 3：忘记外键和触发器对 pt-osc 的影响** — 如果原始表有外键，需要加 `--alter-foreign-keys-method` 参数指定外键处理方式。如果表上已有触发器，pt-osc 无法再创建自己的触发器来同步增量数据，需要提前处理已有触发器。
- **坑 4：pt-osc 运行期间不宜频繁重启或手动中断** — 中断后影子表数据不同步，需要清理 _new 和 _old 表后重新执行。如果数据量极大（>10GB），建议预留充足时间窗口一次性完成。

> 📖 **知识扩展**：MySQL 8.0 的原生在线 DDL 实际上已经非常成熟——`ALGORITHM=INSTANT` 可以在瞬间完成添加普通列（MySQL 8.0.12+），`ALGORITHM=INPLACE` 在不锁表的情况下原地修改。为什么还需要 pt-osc？主要是为了**限速控制**（一口气跑完可能导致主从延迟）和**恢复能力**（失败后无残留）。如果你的 MySQL 是单机且业务可以接受短暂中断，原生在线 DDL 够用；如果是主从架构且对 SLA 要求严格，pt-osc 仍是更安全的选择。

---

## 6. 实战案例：电商场景下的索引优化全流程

### 「为什么需要它」

> 💡 **单独学完所有工具和概念后，需要一个"端到端的训练"把知识串联起来**

前面每一节都是知识点，这一节把它们串成一个完整案例。从一个真实场景中的慢查询出发，走完"发现问题 → 诊断分析 → 优化重建 → 验证效果"的全流程。

### 案例背景

**业务场景**：中型电商平台的订单查询系统，`orders` 表约 500 万行，`order_items` 表约 1200 万行。运营后台最近出现严重超时——以下三组查询都在高峰期频繁触发 5 秒以上的慢查询日志告警。

### 「怎么用」— 全流程拆解

#### 步骤 1：发现——是谁在变慢？

```sql
-- 通过慢查询日志定位问题 SQL
-- mysqldumpslow -s t -t 5 /var/log/mysql/slow-query.log
-- 发现最慢的三条查询：

-- 慢查询 A：按用户和时间范围查订单（5.2s）
SELECT * FROM orders 
WHERE user_id = 8823 
  AND created_at >= '2024-06-01' 
  AND created_at < '2024-07-01'
ORDER BY created_at DESC;

-- 慢查询 B：订单详情 JOIN 商品（4.8s）
SELECT o.id, o.status, oi.product_id, oi.quantity, oi.price
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
WHERE o.user_id = 8823 
  AND o.status IN ('已支付', '已发货');

-- 慢���询 C：商品销量排行（8.1s）
SELECT oi.product_id, SUM(oi.quantity) AS total_qty
FROM order_items oi
JOIN orders o ON oi.order_id = o.id
WHERE o.created_at >= '2024-01-01'
GROUP BY oi.product_id
ORDER BY total_qty DESC
LIMIT 20;
```

#### 步骤 2：分析——每条慢查询的 EXPLAIN 诊断

```sql
-- 诊断慢查询 A：
EXPLAIN SELECT * FROM orders 
WHERE user_id = 8823 
  AND created_at >= '2024-06-01' 
  AND created_at < '2024-07-01'
ORDER BY created_at DESC;
-- 分析结果：
-- key: idx_user (单列索引)
-- type: ref（用 user_id 等值定位 → 约 300 行）
-- Extra: Using where; Using filesort
-- 问题：created_at 条件被 Using where 过滤，filesort 对 300 行排序开销不大但可消除
-- 优化方向：创建联合索引 idx_user_created(user_id, created_at) 覆盖过滤 + 排序

-- 诊断慢查询 B：
EXPLAIN SELECT o.id, o.status, oi.product_id, oi.quantity, oi.price
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
WHERE o.user_id = 8823 
  AND o.status IN ('已支付', '已发货');
-- 分析结果：
-- orders 表: key: idx_user, type: ref
-- order_items 表: key: NULL, type: ALL（全表扫描！）
-- 问题：order_items 的 order_id 列没有索引，导致 JOIN 时对被驱动表逐行全表扫描
-- 优化方向：为 order_items.order_id 创建索引

-- 诊断慢查询 C：
EXPLAIN SELECT oi.product_id, SUM(oi.quantity) AS total_qty
FROM order_items oi
JOIN orders o ON oi.order_id = o.id
WHERE o.created_at >= '2024-01-01'
GROUP BY oi.product_id
ORDER BY total_qty DESC
LIMIT 20;
-- 分析结果：
-- orders 表: key: idx_created, type: range（约 120 万行）
-- order_items 表: key: NULL, type: ALL（120 万次全表扫描 × JOIN）
-- Extra: Using temporary; Using filesort
-- 问题：order_items 的 order_id 缺索引导致 JOIN 级联全表扫描
--       GROUP BY + ORDER BY 产生临时表和文件排序（1200 万行数据量）
-- 优化方向：1) order_items 加 order_id 索引 2) 考虑覆盖索引或分区表
```

#### 步骤 3：优化——创建缺失索引

```sql
-- 优化慢查询 A：联合索引覆盖过滤 + 排序
CREATE INDEX idx_user_created ON orders(user_id, created_at);
-- 再次 EXPLAIN：
-- key: idx_user_created
-- Extra: (无 filesort) —— created_at 条件直接索引范围扫描，排序利用索引顺序

-- 优化慢查询 B + C 的公共瓶颈：order_items 缺少 order_id 索引
ALTER TABLE order_items ADD INDEX idx_order_id (order_id);
-- 生产环境大表使用 pt-osc 替代：
-- pt-online-schema-change \
--     --alter "ADD INDEX idx_order_id (order_id)" \
--     D=mydb,t=order_items \
--     --execute

-- 额外优化：为慢查询 C 创建覆盖索引避免回表
CREATE INDEX idx_orderitem_product_qty ON order_items(order_id, product_id, quantity);
-- 覆盖了 JOIN 条件 (order_id) + SELECT (product_id) + SUM (quantity)
-- 消除 1200 万行级别的回表操作
```

#### 步骤 4：验证——优化后对比

```sql
-- 验证慢查询 A（优化后）
EXPLAIN SELECT * FROM orders 
WHERE user_id = 8823 
  AND created_at >= '2024-06-01' 
  AND created_at < '2024-07-01'
ORDER BY created_at DESC;
-- 预期结果：
-- key: idx_user_created
-- Extra: Using index condition（ICP 生效）
-- 无 Using filesort
-- 预估耗时：5.2s → < 0.05s

-- 验证慢查询 B（优化后）
EXPLAIN SELECT o.id, o.status, oi.product_id, oi.quantity, oi.price
FROM orders o
JOIN order_items oi ON o.id = oi.order_id
WHERE o.user_id = 8823 
  AND o.status IN ('已支付', '已发货');
-- 预期结果：
-- order_items 表: key: idx_order_id, type: ref（不再全表扫描）
-- 预估耗时：4.8s → < 0.1s

-- 验证慢查询 C（优化后）
EXPLAIN SELECT oi.product_id, SUM(oi.quantity) AS total_qty
FROM order_items oi
JOIN orders o ON oi.order_id = o.id
WHERE o.created_at >= '2024-01-01'
GROUP BY oi.product_id
ORDER BY total_qty DESC
LIMIT 20;
-- 预期结果：
-- order_items 表: key: idx_orderitem_product_qty
-- Extra: Using index（覆盖索引，无回表）
-- 预估耗时：8.1s → < 0.5s
```

### 「试一试」— 精简版复现

```sql
-- 在测试环境中复现并验证完整的优化流程

-- 1. 创建模拟的电商表结构
CREATE TABLE ecom_orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    status VARCHAR(20),
    total DECIMAL(10, 2),
    created_at DATE,
    INDEX idx_user (user_id),        -- 原始单列索引
    INDEX idx_status (status),
    INDEX idx_created (created_at)
) ENGINE=InnoDB;

CREATE TABLE ecom_order_items (
    id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT,
    price DECIMAL(10, 2)
    -- 故意不建 order_id 索引，复现慢查询 B 的问题
) ENGINE=InnoDB;

-- 2. 插入测试数据
INSERT INTO ecom_orders (user_id, status, total, created_at) VALUES
    (1, '已支付', 299.00, '2024-06-10'),
    (1, '已发货', 599.00, '2024-06-15'),
    (2, '已支付', 199.00, '2024-03-01'),
    (2, '已取消', 99.00, '2024-02-20');

INSERT INTO ecom_order_items (order_id, product_id, quantity, price) VALUES
    (1, 101, 2, 149.50),
    (2, 102, 1, 599.00),
    (3, 101, 1, 199.00),
    (4, 103, 3, 33.00);

-- 3. 优化前：慢查询 B 的 EXPLAIN
EXPLAIN SELECT o.id, o.status, oi.product_id, oi.quantity, oi.price
FROM ecom_orders o
JOIN ecom_order_items oi ON o.id = oi.order_id
WHERE o.user_id = 1 AND o.status IN ('已支付', '已发货');
-- order_items: type=ALL（全表扫描！）

-- 4. 添加缺失索引
ALTER TABLE ecom_order_items ADD INDEX idx_order_id (order_id);

-- 5. 优化后：再次 EXPLAIN
EXPLAIN SELECT o.id, o.status, oi.product_id, oi.quantity, oi.price
FROM ecom_orders o
JOIN ecom_order_items oi ON o.id = oi.order_id
WHERE o.user_id = 1 AND o.status IN ('已支付', '已发货');
-- order_items: type=ref, key=idx_order_id（索引生效！）
```

### 案例总结 — 优化清单

| 阶段 | 操作 | 工具 |
|------|------|------|
| 发现 | 从慢查询日志中捕获超时 SQL | `mysqldumpslow`、慢查询日志 |
| 分析 | 用 EXPLAIN 逐条查看执行计划，定位 type=ALL、filesort、temporary | EXPLAIN / EXPLAIN ANALYZE |
| 优化 | 创建缺失索引（联合索引 / 覆盖索引）；改写 SQL（消除 SELECT * / 函数包裹索引列） | CREATE INDEX + pt-osc |
| 验证 | 优化后再次 EXPLAIN 确认执行计划达标，实际执行计时对比 | EXPLAIN + 计时 |

### 「⚠️ 常见坑」

- **坑 1：只优化了第一条慢查询就以为问题解决了** — 慢查询日志里的三条 SQL 可能共享同一个缺失的索引。比如案例中慢查询 B 和 C 都在 order_items 表的 order_id 缺索引——加一个索引同时解决两条慢查询。诊断时要关注不同慢查询之间的公共瓶颈。
- **坑 2：优化后不看实际执行时间只看 EXPLAIN** — EXPLAIN 显示 type=ref 不代表实际就快——可能还需要回表数万行。务必用 `SELECT SQL_NO_CACHE ...` 计时实测（或多次执行取平均值），确保优化后的实际耗时在可接受范围内。
- **坑 3：在业务高峰期一次性加完所有索引** — 对大表依次执行三个 `CREATE INDEX` 会让磁盘 I/O 连续跑满很长时间。优化方案应分批次执行，每加一个索引后观察主从延迟和业务 SLA 变化，确认稳定后再加下一个。
- **坑 4：索引优化是下限手段，不是上限** — 当单表 5000 万行以上，再多索引也只能缓解问题而不能根本解决。此时需要考虑分库分表、读写分离、引入 Elasticsearch 做搜索等架构层面的方案。索引优化能让查询快 100 倍，但不会让查询从 10 秒变 1 毫秒。

---

## ✅ 你已经学会了什么

- [ ] 我能为长 VARCHAR 列创建前缀索引，并通过选择性计算确定合适的前缀长度
- [ ] 我能为高频查询设计覆盖索引，消除回表操作
- [ ] 我能根据查询模式判断用联合索引还是单列索引，并正确排列联合索引的列顺序
- [ ] 我能通过慢查询日志捕获超时 SQL，并用 mysqldumpslow 快速定位最慢 / 最频繁的查询
- [ ] 我能用 EXPLAIN（含 FORMAT=JSON 和 ANALYZE）诊断单条查询的执行计划
- [ ] 我能通过 Performance Schema 的 `table_io_waits_summary_by_index_usage` 查看索引使用情况
- [ ] 我能通过 `sys.schema_unused_indexes` 找到从未被使用的索引
- [ ] 我能通过 `sys.schema_redundant_indexes` 发现并清理冗余索引
- [ ] 我知道在删除冗余索引前先将其设为 INVISIBLE 做安全验证
- [ ] 我能通过 `information_schema.TABLES.DATA_FREE` 评估表的碎片化程度
- [ ] 我能用 OPTIMIZE TABLE 重建碎片化严重的索引，并知道其在大表上的锁表风险
- [ ] 我理解 pt-online-schema-change 的四步工作原理（影子表→同步→RENAME→清理）
- [ ] 我能使用 pt-osc 安全地给大表在线添加索引，而不阻塞业务读写
- [ ] 我能从慢查询清单中诊断问题、识别公共瓶颈、设计优化方案并验证效果
- [ ] 我掌握了索引优化的完整四步流程：发现→分析→优化→验证
- [ ] 我理解索引优化是"下限手段"——单表过大时仍需考虑分库分表等架构方案

---

## 📚 延伸阅读

- 想学习 pt-online-schema-change 的更多高级用法：搜索 "pt-online-schema-change 最佳实践" 或阅读 Percona 官方文档
- 想了解 MySQL 8.0 原生在线 DDL 的全部能力：搜索 "MySQL 8.0 Online DDL ALGORITHM=INSTANT"
- 想系统化监控索引和查询性能：搜索 "MySQL Performance Schema 完全指南" 和 "sys schema 视图使用技巧"
- 想学习生产级慢查询分析：搜索 "Percona Toolkit pt-query-digest"——比 mysqldumpslow 更强大的日志分析工具
- 想了解索引在分布式场景的演进：搜索 "分库分表后索引设计" 和 "ShardingSphere 与分布式索引"
- 相关知识点：索引原理（参见 `24-MySQL索引原理.md`）
- 相关知识点：慢查询分析与 EXPLAIN（参见 `14-慢查询分析与优化.md`）
- 相关知识点：存储引擎 InnoDB 特性（参见 `23-MySQL存储引擎详解.md`）
- 实战方向：在自己数据库中找到一条慢查询，走完"发现→分析→优化→验证"全流程，并对比优化前后的 EXPLAIN 输出和实测耗时
