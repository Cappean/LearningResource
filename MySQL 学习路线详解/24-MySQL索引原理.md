# MySQL 索引原理（MySQL Index Principles）

> 📌 **适用版本**：MySQL 8.0+（核心原理适用于所有使用 InnoDB 的 MySQL 版本）
> 📖 **前置要求**：建议已阅读索引概念入门文件（了解索引的基本作用和 `CREATE INDEX` 语法），以及 `23-MySQL存储引擎详解.md` 中关于 InnoDB 聚集索引的部分

---

## 1. 索引是什么（类比：书的目录）

### 「为什么需要它」

> 💡 **为什么需要深入理解索引原理？**

你已经知道索引能用 `CREATE INDEX` 创建，用 `EXPLAIN` 验证。但真正的分水岭在于：**能不能读懂 EXPLAIN 输出中"为什么这个查询走了索引、那个没有"的底层原因**。比如：

- 为什么 `WHERE A = 1 AND B > 100 ORDER BY C` 有时快有时慢？
- 为什么明明建了索引，`WHERE name LIKE '%keyword'` 还是全表扫描？
- 什么情况下"用了索引"反而比"不用索引"更慢？

这些问题的答案不在语法层面，在数据结构和算法层面。这一章的目的就是让你从"会用索引"升级到"理解索引如何工作"。

**核心类比**：一张表的索引就像一本书的目录——目录按拼音排序列出所有术语及其所在页码。你想查"B+Tree"这个词：
- 没有目录 → 翻遍整本书（全表扫描）
- 有目录 → 翻到字母 B 区域，按顺序找到"B+Tree"所在页码，翻过去（索引查找）

目录本身也占用书的前几页——这就是索引的"空间代价"——但换来了不用翻全书的查找速度。

### 「怎么用」— 基础知识回顾

```sql
-- 创建普通索引
CREATE INDEX idx_name ON users(name);

-- 创建唯一索引
CREATE UNIQUE INDEX idx_email ON users(email);

-- 创建联合索引
CREATE INDEX idx_dept_salary ON employees(dept_id, salary);

-- 查看表上的所有索引
SHOW INDEX FROM users;

-- 查看查询是否使用了索引
EXPLAIN SELECT * FROM users WHERE name = '张三';
```

### 索引的本质三层理解

| 层次 | 理解 | 关键点 |
|------|------|--------|
| 概念层 | 一种**有序的数据结构** | 按索引列的值排序，加速查找 |
| 物理层 | 独立的**存储空间** | B+Tree 节点存储在磁盘页中 |
| 算法层 | 将查找复杂度从 O(n) 降为 O(log n) | 树的高度就是磁盘 I/O 次数 |

---

## 2. B+Tree 数据结构详解

### 「为什么需要它」

> 💡 **为什么 MySQL 选择 B+Tree 而不是二叉树或 Hash 表？**

面对几百万行数据，数据库需要一种既能**快速等值查找**（`WHERE id = 500`）、又能**高效范围查找**（`WHERE id BETWEEN 100 AND 200`）、还能**顺序扫描**（`ORDER BY id`）的数据结构。

- **二叉树**在数据有序插入时会退化为链表，高度变成百万级，每次查找要访问百万个节点（磁盘 I/O 灾难）
- **Hash 表**等值查询 O(1) 很快，但无法做范围查询和排序
- **B+Tree** 是多路平衡树（每个节点可存多个键值），树的高度通常只有 2~4 层，兼顾了等值查找、范围查找和排序的全部需求

### 「怎么用」— B+Tree 结构逐层拆解

**整体结构**：B+Tree 是一种多层级的树形结构，从上到下分为根节点（Root）、内部节点（Internal Node / 非叶子节点）和叶子节点（Leaf Node）。所有叶子节点在同一层，通过双向链表连接。

```
        ┌──────────────┐
        │ [100] [200]  │ ← 根节点/内部节点（只存键值 + 子节点指针）
        └───┬────┬─────┘
    ┌───────┘    └──────────┐
    ▼                       ▼
┌─────────┐           ┌──────────┐
│[10][50] │           │[150][180]│ ← 内部节点（继续指向更下层）
└──┬──┬───┘           └──┬───┬───┘
   │  │              ┌───┘   └────┐
   ▼  ▼              ▼            ▼
┌──────┐ ┌──────┐ ┌───────┐ ┌────────┐
│10→30 │→│50→80 │→│100→120│→│150→200 │ ← 叶子节点（存全部数据/主键 + 双向链表）
└──────┘ └──────┘ └───────┘ └────────┘
```

**关键特征**：

| 特征 | 说明 | 意义 |
|------|------|------|
| 所有叶子节点在同一层 | 树是绝对平衡的 | 任何记录的查找路径长度相同 |
| 内部节点只存键值（不存数据） | 一个节点能容纳更多键值 | 树的扇出（Fan-out）更大，高度更低 |
| 叶子节点通过双向链表连接 | 形成有序链表 | 范围查询只需在叶子层遍历，无需回上层 |
| 所有记录按键值有序排列 | 叶子层从左到右递增 | ORDER BY 如果走索引则无需额外排序 |

**B+Tree 范围查询的优势**：查询 `WHERE id BETWEEN 150 AND 210` 的流程：
1. 从根节点向下查找到 id=150 所在的叶子节点（~3 次磁盘 I/O）
2. 在叶子链表中顺着向右遍历，直到 id > 210（顺序读取，极快）
3. 无需回上层节点，所有数据在叶子层顺序读取

### 「试一试」

```sql
-- 创建测试表并验证索引结构（通过系统表查看）
CREATE TABLE btree_demo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100),
    category VARCHAR(30),
    price DECIMAL(10,2),
    INDEX idx_category (category),
    INDEX idx_price (price)
);

-- 查看索引的基数（Cardinality，近似唯一值数量）
SHOW INDEX FROM btree_demo;
-- 输出中各列含义：
--   Table       → 表名
--   Key_name    → 索引名称（PRIMARY 是主键索引）
--   Seq_in_index → 列在联合索引中的位置
--   Cardinality → 索引中唯一值的估算数量

-- 验证范围查询走索引（InnoDB B+Tree 的优势）
EXPLAIN SELECT * FROM btree_demo WHERE id BETWEEN 10 AND 100;
-- type: range —— 范围扫描，利用 B+Tree 叶子层链表顺序读取
-- 如果是 Hash 索引，BETWEEN 条件完全无法使用索引

-- 查看 B+Tree 的物理存储信息
SHOW TABLE STATUS LIKE 'btree_demo';
-- Data_length: 数据文件大小
-- Index_length: 索引文件大小
-- 两者之和就是表 + 索引的总磁盘占用
```

### 「⚠️ 常见坑」

- **坑 1：误认为 B+Tree 中每个节点只存一行** — 实际上一个节点（InnoDB 默认 16KB 的页）能存几百到上千行记录。高度 4 的 B+Tree 能容纳数千万到数亿行数据。不要基于"树的高度等于磁盘 I/O 次数"就认为高度 4 很慢——3~4 次磁盘 I/O 对比全表扫描的百万次 I/O，已经是天壤之别。
- **坑 2：不了解页分裂（Page Split）造成写入抖动** — 当新插入的数据无法放入目标叶子页时，InnoDB 会将一个页拆成两个半满的页。频繁的页分裂会导致写入性能突然下降（同时更新父节点指针）。使用自增主键可以最大程度避免页分裂——新行总是追加到最后一页。
- **坑 3：用内存视角理解 B+Tree 的中间节点** — 在学习 B+Tree 时很多人会画一棵完整的树。但真实运行中，只有根节点和部分内部节点存在于 Buffer Pool 中（热数据），大多数中间节点和数据页在磁盘上。理解"哪些在内存、哪些在磁盘"才能真正评估查询的磁盘 I/O 成本。

> 📖 **知识扩展**：为什么不用 B-Tree（B 树）而用 B+Tree？B 树的数据分散在内部节点和叶子节点中，扫描所有数据需要在不同层级间跳跃访问磁盘。B+Tree 将全部数据统一放在叶子层，内部节点只存键值（能容纳更多键值→树更矮），叶子节点用链表串联（范围查询顺序读）。这三点让 B+Tree 在磁盘型数据库中的范围查询和全表扫描性能远优于 B 树。另一个常见问题是"为什么不用跳表（Skip List）？"——跳表是内存数据结构，节点随机分布在内存中，不支持磁盘页的批量加载，而 B+Tree 每一层的一个节点恰好对应磁盘的一页。

---

## 3. 聚集索引（Clustered Index）与二级索引（Secondary Index）

### 「为什么需要它」

> 💡 **为什么"数据即索引"是 InnoDB 最重要的设计？**

InnoDB 的表数据和主键索引不是分开的——主键索引的叶子节点直接存储完整的行数据，而不是指向数据的指针。这张表的"书"本身就是按主键目录编排的，**数据即索引、索引即数据**。这意味着：

- 通过主键查找一行 → 在 B+Tree 中搜索一次，叶子节点上直接就是数据行（最快）
- 通过非主键列查找一行 → 先在二级索引的 B+Tree 中找到主键值，再通过主键索引找到数据行（回表，多一次查找）

### 「怎么用」

**聚集索引（Clustered Index）**：
- InnoDB 表**必须有且仅有一个**聚集索引
- 以主键作为聚集索引的键值（没有显式主键则用第一个 UNIQUE NOT NULL 索引，都没有则用隐藏 ROW_ID）
- 叶子节点存储完整的行数据（所有列）

**二级索引（Secondary Index）**：
- 所有非主键索引都是二级索引
- 叶子节点存储的是**索引列的值 + 主键值**（不是完整行数据）
- 查找流程：二级索引 → 获取主键 → 聚集索引 → 获取完整数据行

```
聚集索引（主键索引）的结构：                    二级索引（idx_name）的结构：

        [主键: 10~50]                                  [name: C~M]
       /           \                                   /          \
  [1~5]          [10~50]                        [A~B]          [N~Z]
  /    \          /    \                        /    \          /    \
[1]..[5]      [10]..[50]                   [Andy] [Bob]  [Nina] [Zoe]
  ↓               ↓                           ↓       ↓      ↓      ↓
{全部列数据}   {全部列数据}                 {主键=3} {主键=1} {主键=4} {主键=2}
  ↑ 叶子节点存完整行                        ↑ 叶子节点只存主键值（需要回表）

聚集索引: 数据即索引                            二级索引: 只存索引列 + 主键
```

### 「试一试」

```sql
-- 创建表并观察聚集索引和二级索引的存储差异
CREATE TABLE products (
    id INT PRIMARY KEY AUTO_INCREMENT,   -- 聚集索引（数据按 id 排序存储）
    name VARCHAR(100),
    category VARCHAR(30),
    price DECIMAL(10, 2),
    INDEX idx_category (category),       -- 二级索引（叶子存 category + id）
    INDEX idx_price (price)              -- 二级索引（叶子存 price + id）
);

INSERT INTO products (name, category, price) VALUES
    ('机械键盘', '电脑外设', 399.00),
    ('无线鼠标', '电脑外设', 149.00),
    ('显示器', '电脑外设', 1299.00),
    ('Type-C数据线', '配件', 29.90);

-- 通过主键查询（最优，直接定位数据行）
EXPLAIN SELECT * FROM products WHERE id = 3;
-- type: const，key: PRIMARY，直接通过聚集索引获取全部数据

-- 通过二级索引查询（需要回表）
EXPLAIN SELECT * FROM products WHERE category = '电脑外设';
-- type: ref，key: idx_category —— 但查询的是 SELECT *，所以：
--   1. 先在 idx_category 的 B+Tree 中找 '电脑外设'，得到主键值 (1, 2, 3)
--   2. 再用主键值去聚集索引中回表，取出完整行

-- 验证：对比 EXPLAIN 中的 Extra 列
EXPLAIN SELECT * FROM products WHERE category = '电脑外设';
-- Extra: (空) 或 Using index condition → 需要回表

EXPLAIN SELECT id, category FROM products WHERE category = '电脑外设';
-- Extra: Using index → 覆盖索引，无需回表（id 和 category 都在二级索引中）
```

### 「⚠️ 常见坑」

- **坑 1：主键过长导致所有二级索引膨胀** — 二级索引叶子节点存储的是"索引列 + 主键"。如果主键是 `VARCHAR(255)` 的长字符串，每个二级索引都会携带这个 255 字节的主键。不仅二级索引占用更多磁盘，查询时加载的索引页也更多。这就是为什么推荐用短主键（如自增 INT）。
- **坑 2：随便选一个业务字段做主键** — 身份证号、手机号、URL 哈希都可能是业务上的"唯一标识"，但如果作为 InnoDB 主键，它们会让聚集索引的数据插入不按顺序排列，触发页分裂。同时这些值通常比整数主键长很多，导致二级索引膨胀。业务唯一标识可以设为 UNIQUE 索引，主键应该单独用自增 INT/BIGINT。
- **坑 3：认为"有索引就是快"而忽视了回表代价** — 二级索引查 10 行，回表 10 次，每次回表都可能是一次随机磁盘 I/O。如果查询返回的结果行数很多（比如几十万行），大量回表反而比全表扫描更慢。这就是为什么优化器有时选择 ALL（全表扫描）而不是走非覆盖的二级索引。

> 📖 **知识扩展**：PostgreSQL 和 Oracle 没有"聚集索引"这个概念——它们的表数据以堆（Heap）形式无序存储，所有索引（包括主键）都相当于 MySQL 的二级索引（叶子指向数据页）。InnoDB 聚集索引的优点是主键查询极快、点查时少一次寻址，缺点是二级索引必须回表。两种设计各有优劣，理解这个差异有助于在跨数据库迁移时正确处理索引策略。

---

## 4. 回表（Index Lookup / 回表查询）原理

### 「为什么需要它」

> 💡 **为什么"回表"是大多数 MySQL 查询的主要时间消耗？**

上节提到：通过二级索引查找，在二级索引的叶子节点只拿到主键值，要获取完整行数据必须再回到聚集索引中找一次——这就是**回表（Index Lookup）**。它之所以耗时，是因为**回表是一种随机磁盘 I/O**——二级索引提供的主键值不连续（如 3, 17, 99, 204...），每次回表都可能跳到磁盘的不同位置，磁盘磁头反复寻道的开销远大于连续扫描。

回表 vs 覆盖索引的 I/O 对比：

| 查询方式 | 索引操作 | 磁盘 I/O | 性能 |
|----------|----------|----------|------|
| 覆盖索引 | 只读二级索引，不访问聚集索引 | 1 次（可能更多，但集中在同一棵树上） | 极快 |
| 回表（1行） | 二级索引 + 1 次聚集索引查找 | 2 次（二级索引 + 随机回表） | 可接受 |
| 回表（1万行） | 二级索引 + 1万次聚集索引查找 | 1 + 1万次随机 I/O | 可能比全表扫描还慢 |

### 「怎么用」

回表的触发条件：查询需要的列**不全在**二级索引中。优化器会预估回表行数——如果回表行数超过总行数的某个比例（通常是 5%~20%，取决于表大小和配置），优化器可能主动放弃索引，改用全表扫描。

```sql
-- 能触发回表的查询模式
SELECT name, price, stock FROM products WHERE category = '电脑外设';
-- idx_category(category) 只有 category 和主键 id
-- 需要 name、price、stock → 索引中都没有 → 必须回表

-- 通过 EXPLAIN 判断是否发生了回表
EXPLAIN SELECT * FROM products WHERE category = '电脑外设';
-- key: idx_category
-- Extra: (不包含 "Using index")
-- → 使用了索引，但发生了回表

-- 消除回表 —— 覆盖索引
EXPLAIN SELECT id, category FROM products WHERE category = '电脑外设';
-- Extra: Using index → 覆盖索引！索引中包含了所有需要的列，无需回表
```

### 「试一试」

```sql
-- 创建测试表，观察回表与覆盖索引的执行计划差异
CREATE TABLE employees_detail (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),
    department VARCHAR(30),
    salary DECIMAL(10, 2),
    hire_date DATE,
    INDEX idx_dept (department),
    INDEX idx_dept_salary (department, salary)
);

INSERT INTO employees_detail (name, department, salary, hire_date) VALUES
    ('张三', '技术部', 15000.00, '2020-03-01'),
    ('李四', '技术部', 22000.00, '2019-07-15'),
    ('王五', '市场部', 12000.00, '2021-01-10'),
    ('赵六', '市场部', 16000.00, '2020-06-20');

-- 查询1：回表查询 —— SELECT * 需要全部列
EXPLAIN SELECT * FROM employees_detail WHERE department = '技术部';
-- key: idx_dept, Extra: (空) → 发起回表

-- 查询2：覆盖索引 —— 只查索引中已有的列
EXPLAIN SELECT id, department, salary FROM employees_detail 
WHERE department = '技术部' AND salary > 10000;
-- key: idx_dept_salary, Extra: Using index → 覆盖索引，无回表
-- 注意：SELECT 的列必须全部在 idx_dept_salary(department, salary) 中

-- 查询3：部分覆盖 —— SELECT 中有一列不在索引中
EXPLAIN SELECT id, department, salary, hire_date FROM employees_detail 
WHERE department = '技术部';
-- key: idx_dept_salary, Extra: (空) → hire_date 不在索引中，需要回表
-- 尽管 department 和 salary 在索引中，但只要有一列需要回表就要回表
```

### 「⚠️ 常见坑」

- **坑 1：为了消除回表把所有列都加入索引** — 索引不是越大越好。一个包含十列的宽索引（Wide Index）虽然能覆盖更多查询，但对 INSERT/UPDATE/DELETE 的维护代价极高，而且占用大量磁盘和内存空间。覆盖索引的目标是为**高频关键查询**量身定制，不要试图让一个索引覆盖所有查询场景。
- **坑 2：SELECT * 让所有索引都无法覆盖** — 当你不知道具体要哪些列而写了 `SELECT *`，就等于主动放弃了覆盖索引的可能性——因为任何索引都不可能包含全部 30 个列。这也是为什么避免 `SELECT *` 的核心原因之一。
- **坑 3：覆盖索引中列的顺序影响覆盖效果** — 联合索引 `(department, salary)` 能覆盖 `SELECT department, salary` 和 `SELECT department`，也能覆盖 `SELECT salary`（因为 MySQL 8.0+ 在最左前缀规则上更灵活，加上 ICP 可扫描整个索引），但索引列顺序仍然影响查询效率。最重要的列放在最前面。

---

## 5. 索引下推（Index Condition Pushdown, ICP）

### 「为什么需要它」

> 💡 **为什么 ICP 是 MySQL 5.6 以后最重要的查询优化之一？**

假设有联合索引 `idx_name_age(name, age)`，查询条件是 `WHERE name LIKE '张%' AND age = 25`。没有 ICP 的情况下：

1. 存储引擎通过索引找到所有 `name LIKE '张%'` 的行对应的主键
2. 把所有行回表取出完整数据
3. 在 MySQL 服务层（Server Layer）用 `age = 25` 过滤

问题在于：步骤 2 回表了大量 `age != 25` 的行，很多回表是浪费的。**索引下推（ICP）**就是让存储引擎**在索引层面直接过滤 `age = 25`**，只回表符合条件的行——既然索引里就有 age 列，为什么要把不符合的也回表？

### 「怎么用」

ICP 是 MySQL 5.6+ 的默认行为，无需手动开启。它在后台自动优化——但理解它的原理能帮你写出更好的 SQL。

```sql
-- ICP 生效的典型场景：联合索引 + 部分条件可提前过滤
-- 索引：idx_name_age(name, age)
SELECT * FROM users WHERE name LIKE '张%' AND age = 25;

-- 非 ICP 执行流程（5.6 之前）：
--   1. 索引扫描：找到所有 name LIKE '张%' 的行 → 假设 100 行
--   2. 回表 100 次，取出完整行
--   3. Server 层用 age = 25 过滤 → 只剩 10 行
--   → 90 次回表是无效的！

-- ICP 执行流程（5.6+）：
--   1. 索引扫描：找到所有 name LIKE '张%' 的行 → 100 行
--   2. 在索引层直接用 age = 25 过滤 → 只剩 10 行
--   3. 只回表 10 次
--   → 索引一层的条件被利用到极致，回表次数大幅降低
```

**ICP 的触发条件**：
- 查询使用了联合索引，且 WHERE 条件中的部分列在索引中
- 非索引中的条件无法下推（如引用其他表的列、子查询条件）
- 覆盖索引（Using index）场景下 ICP 无意义（因为根本不回表）

### 「试一试」

```sql
-- 创建测试表并观察 ICP 的执行计划
CREATE TABLE icp_demo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),
    age INT,
    city VARCHAR(30),
    INDEX idx_name_age (name, age)
);

-- 插入测试数据
INSERT INTO icp_demo (name, age, city) VALUES
    ('张三', 25, '北京'),
    ('张四', 30, '上海'),
    ('张五', 25, '广州'),
    ('李六', 28, '深圳');

-- 查询1：查看 ICP 是否生效
EXPLAIN SELECT * FROM icp_demo WHERE name LIKE '张%' AND age = 25;
-- key: idx_name_age
-- Extra: Using index condition  ← ICP 已生效！
-- 表示在索引层就完成了 age = 25 的过滤，只回表符合两个条件都满足的行

-- 查询2：覆盖索引 + ICP 同时生效
EXPLAIN SELECT name, age FROM icp_demo WHERE name LIKE '张%' AND age = 25;
-- Extra: Using where; Using index  ← 无需 ICP（覆盖索引已经不需要回表）
-- Using where 表示在索引扫描后 Server 层做了过滤（但也没有回表开销）

-- 查询3：条件不在索引中，无法使用 ICP
EXPLAIN SELECT * FROM icp_demo 
WHERE name LIKE '张%' AND city = '北京';  
-- city 不在 idx_name_age 索引中
-- Extra: 可能不显示 Using index condition
-- → city = '北京' 只能在回表后的 Server 层过滤
```

### 「⚠️ 常见坑」

- **坑 1：以为所有 WHERE 条件都能被 ICP 下推** — 只有索引中已有的列的条件才能被下推。`city = '北京'` 这种索引中不包含的列，还是得回表后才能判断。ICP 只减少"索引中已有但回表前未检查"的条件的回表次数。
- **坑 2：不了解 ICP 与覆盖索引的关系** — 如果查询已经是覆盖索引（Extra: Using index），根本不需要回表，ICP 也就没有用武之地。ICP 的目标是"减少回表次数"，不是替代回表。
- **坑 3：不检查 MySQL 版本和引擎** — ICP 是 MySQL 5.6+ 的 InnoDB 特性。MyISAM 不支持 ICP，旧版本 MySQL 也不支持。如果你的系统还在跑 MySQL 5.5 或使用 MyISAM 引擎，联合索引中的后列条件不会触发提前过滤。

---

## 6. 联合索引与最左前缀原则

### 「为什么需要它」

> 💡 **为什么单列索引不够？**

一个常见查询是 `WHERE department = '技术部' AND salary > 15000 AND hire_date > '2020-01-01'`。你可以分别在三个列上各自建单列索引，但数据库一次查询只能用其中一个索引（通常是最优的那一个），其他条件只能通过回表或 Server 层过滤。**联合索引（Composite Index）**就是把多列组合成一个索引，让一个索引同时加速多个条件的过滤。

联合索引的使用遵循**最左前缀原则（Leftmost Prefix）**：数据库只有在查询条件**从索引的最左列开始、连续匹配**时，才能使用该联合索引。

### 「怎么用」

**最左前缀原则的直观理解**：联合索引 `(A, B, C)` 相当于先按 A 排序，A 相同时按 B 排序，A 和 B 都相同时再按 C 排序。它相当于创建了三个"虚拟索引"：`(A)`、`(A, B)`、`(A, B, C)`——但没有单独的 `(B)` 或 `(C)` 索引。

```sql
-- 联合索引示例
CREATE INDEX idx_a_b_c ON demo_table(a, b, c);

-- ✅ 可以使用索引的情况：
WHERE a = 1                      -- 使用 idx_a_b_c 的 (a) 部分
WHERE a = 1 AND b = 2            -- 使用 idx_a_b_c 的 (a, b) 部分
WHERE a = 1 AND b = 2 AND c = 3  -- 使用 idx_a_b_c 全部三列
WHERE a = 1 AND c = 3            -- 使用 (a) 部分，c 部分只能用 ICP 辅助过滤
WHERE a = 1 AND b > 2            -- 使用 (a, b) 部分（范围后的 c 无法精确匹配）

-- ❌ 不能使用索引的情况：
WHERE b = 2                      -- 跳过了最左列 a
WHERE c = 3                      -- 跳过了最左列 a 和 b
WHERE b = 2 AND c = 3            -- 跳过了最左列 a
```

**范围查询与最左前缀的交互**：联合索引在遇到第一个范围查询（`>`、`<`、`BETWEEN`、`LIKE '前缀%'`）后，后续的列无法用于索引的精确匹配。因此联合索引应将等值查询的列放在前面，范围查询的列放在后面。

```sql
-- 索引：(status, created_at, user_id)
-- ✅ status = '已完成' AND created_at >= '2024-01-01' AND user_id = 100
--    → status 等值 → created_at 范围（后续 user_id 无法精确匹配）
--    → user_id = 100 可以 ICP 下推到索引层过滤

-- 如果改为：(user_id, status, created_at) 可能更适合三者都是等值条件的查询
```

### 「试一试」

```sql
-- 创建测试表，验证最左前缀原则
CREATE TABLE orders_test (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    status VARCHAR(20),
    amount DECIMAL(10, 2),
    created_at DATE,
    INDEX idx_user_status_time (user_id, status, created_at)
);

INSERT INTO orders_test (user_id, status, amount, created_at) VALUES
    (1, '已完成', 100.00, '2024-01-15'),
    (2, '待发货', 200.00, '2024-02-20'),
    (1, '已完成', 150.00, '2024-03-10'),
    (3, '已取消', 50.00, '2024-03-25');

-- 测试1：匹配最左列 → 使用索引
EXPLAIN SELECT * FROM orders_test WHERE user_id = 1;
-- key: idx_user_status_time, key_len: 5（只用到了 user_id 列）

-- 测试2：匹配最左两列 → 使用索引
EXPLAIN SELECT * FROM orders_test WHERE user_id = 1 AND status = '已完成';
-- key: idx_user_status_time, key_len: 更多字节（用到了 user_id + status）

-- 测试3：跳过最左列 → 全表扫描
EXPLAIN SELECT * FROM orders_test WHERE status = '已完成';
-- type: ALL, key: NULL → 无法使用联合索引

-- 测试4：范围查询后的列无法精确匹配但可通过 ICP 辅助
EXPLAIN SELECT * FROM orders_test 
WHERE user_id = 1 AND status LIKE '已%' AND created_at = '2024-01-15';
-- key: idx_user_status_time
-- 使用了 user_id + status（前缀范围），但 created_at 无法精确匹配
-- Extra: Using index condition（ICP 在索引层过滤 created_at）

-- 验证 key_len 的变化来判断使用了联合索引的多少列
EXPLAIN SELECT * FROM orders_test WHERE user_id = 1 AND status = '已完成';
-- key_len 越大 → 联合索引被利用的列越多 → 过滤越精准
```

### 「⚠️ 常见坑」

- **坑 1：把区分度最高的列放在联合索引最前面（盲目排序）** — 最左前缀原则要求查询必须从最左列开始匹配。如果 `gender`（性别）区分度极低但放在最左，后续的高区分度列只有在提供了 gender 条件时才能被使用。**索引列的顺序应优先考虑查询模式，而非单纯按区分度排列**。
- **坑 2：建立冗余联合索引** — 已经有了 `(A, B)` 索引，又建一个单独的 `(A)` 索引，这是完全冗余的——因为 `(A, B)` 已经可以覆盖 `(A)` 的查询。浪费磁盘空间和写入性能。
- **坑 3：联合索引列数过多** — 一个包含 5~6 列的联合索引，虽然能覆盖多个查询模式，但索引维护代价极高，且键值太长导致每个节点存的行数减少、树的高度增加。通常联合索引 2~3 列即可，复杂的多列条件通过 ICP 辅助。

---

## 7. 索引失效场景汇总表

### 「为什么需要它」

> 💡 **为什么需要一份系统化的索引失效清单？**

索引失效是一个高频问题，但在实际排查中很容易遗漏。你可能花一小时排查一条慢查询，最后发现是 `WHERE YEAR(created_at) = 2024` 对索引列用了函数。把常见失效场景汇总成一份速查表，遇到慢查询时逐项对照检查，能节省大量排查时间。

### 「索引失效场景汇总」

| 序号 | 失效场景 | 错误示例 | 修复方法 | 失效原理 |
|------|----------|----------|----------|----------|
| 1 | 对索引列使用函数 | `WHERE YEAR(create_time)=2024` | `WHERE create_time >= '2024-01-01' AND create_time < '2025-01-01'` | 函数改变了值的有序性，B+Tree 无法匹配 |
| 2 | 对索引列做运算 | `WHERE price + 10 > 100` | `WHERE price > 90` | 列值被修改后无法直接与索引结构匹配 |
| 3 | 隐式类型转换 | `WHERE phone = 13800138000`（phone 是 VARCHAR） | `WHERE phone = '13800138000'` | MySQL 将列值转为数字比较，触发全表扫描 |
| 4 | 前导模糊查询 | `WHERE name LIKE '%关键词'` | 改用全文索引或 Elasticsearch | B+Tree 无法用前缀模糊定位起始位置 |
| 5 | 联合索引不满足最左前缀 | 索引 `(A,B)`，查询 `WHERE B=1` | 添加 `A` 的条件，或为 `B` 单建索引 | 跳过最左列，索引树按 A 排序，无法直接定位 B |
| 6 | OR 连接非索引列 | `WHERE age=25 OR email='x@y.com'`（email 无索引） | 改为 UNION 两个独立查询 | OR 两侧只要有一侧无法用索引，整条查询退化为全表扫描 |
| 7 | 使用 != 或 <> 不等于 | `WHERE status <> '已删除'` | 评估是否可改为 IN 范围查询 | 不等于条件通常导致全表扫描（除非满足 ICP 或覆盖索引） |
| 8 | IS NULL / IS NOT NULL | `WHERE name IS NOT NULL` | 设计表时加 NOT NULL 约束 + 默认值 | NULL 不在 B+Tree 索引的键值中，单独处理效率低 |
| 9 | NOT IN / NOT EXISTS | `WHERE id NOT IN (SELECT ...)` | 改用 NOT EXISTS（尤其注意 NULL 陷阱） | 优化器难以有效利用索引 |
| 10 | 联合索引范围条件后的列 | 索引 `(A,B,C)`，查询 `A=1 AND B>5 AND C=3` | C 只能用 ICP 辅助，无法精确匹配 | 范围查询打破了 B 的有序性，后续 C 无法有序定位 |

### 「试一试」

```sql
-- 逐项验证索引失效场景

-- 准备测试表
CREATE TABLE idx_fail_demo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),
    phone VARCHAR(20),
    age INT,
    status VARCHAR(20),
    created_at DATE,
    INDEX idx_name (name),
    INDEX idx_phone (phone),
    INDEX idx_age_status (age, status),
    INDEX idx_created (created_at)
);

INSERT INTO idx_fail_demo (name, phone, age, status, created_at) VALUES
    ('张三', '13800001111', 25, '活跃', '2024-03-01'),
    ('李四', '13800002222', 30, '活跃', '2024-06-15'),
    ('王五', '13800003333', 25, '停用', '2023-12-20');

-- 场景1：对索引列使用函数（失效）
EXPLAIN SELECT * FROM idx_fail_demo WHERE YEAR(created_at) = 2024;
-- type: ALL, key: NULL → 索引失效！

-- 修复后：
EXPLAIN SELECT * FROM idx_fail_demo 
WHERE created_at >= '2024-01-01' AND created_at < '2025-01-01';
-- type: range, key: idx_created → 索引正常使用

-- 场景3：隐式类型转换（失效）
EXPLAIN SELECT * FROM idx_fail_demo WHERE phone = 13800001111;  -- 数字！
-- type: ALL → phone 是 VARCHAR，隐式转换导致全表扫描

-- 修复后：
EXPLAIN SELECT * FROM idx_fail_demo WHERE phone = '13800001111';
-- type: ref, key: idx_phone → 索引正常使用

-- 场景4：前导模糊查询（失效）
EXPLAIN SELECT * FROM idx_fail_demo WHERE name LIKE '%三';
-- type: ALL → 前缀模糊无法使用索引

-- 修复后（后缀模糊）：
EXPLAIN SELECT * FROM idx_fail_demo WHERE name LIKE '张%';
-- type: range, key: idx_name → 后缀模糊可以使用索引

-- 场景5：跳过最左前缀（失效）
EXPLAIN SELECT * FROM idx_fail_demo WHERE status = '活跃';  
-- type: ALL → 索引 (age, status) 跳过了最左列 age

-- 修复后：
EXPLAIN SELECT * FROM idx_fail_demo WHERE age = 25 AND status = '活跃';
-- type: ref, key: idx_age_status → 索引正常使用
```

### 「⚠️ 常见坑」

- **坑 1：OR 条件部分列有索引部分没有 —— 整条查询都不走索引** — 这是最容易被忽略的场景。`WHERE indexed_col = 1 OR unindexed_col = 2` 无法用索引，因为 unindexed_col 需要全表扫描，而 OR 结果需合并全集，整条查询变为全表扫描。解决方法是拆成两个查询用 UNION。
- **坑 2：索引失效不等于性能一定差，要结合数据量判断** — 如果表只有几百行，全表扫描比走索引更快（因为回表的开销大于直接全表扫描）。EXPLAIN 中的 ALL 不一定是问题，还要看 rows 值。
- **坑 3：MySQL 8.0 部分"失效"场景已优化** — 早期的"IS NULL 无法用索引"在 MySQL 8.0 中已经可以通过索引查找 NULL 值。遇到索引失效判定时，最终要以 EXPLAIN 的实际输出为准，而非死记规则。

---

## 8. 索引的选择性（Cardinality / 基数）与代价

### 「为什么需要它」

> 💡 **为什么在性别列上建索引没有意义？**

索引的选择性（Selectivity）就是列中**不重复值的比例**。性别列只有"男"和"女"两个值，如果表有 100 万行，选择 `gender = '男'` 大约返回 50 万行——占了全表的一半。对这 50 万行逐一回表，可能比直接全表扫描还慢。优化器正是通过基数（Cardinality，不重复值的估算数量）来判断一个索引是否值得使用。

**索引选择性的计算**：
```
选择性 = 不重复的索引值数量 / 表的总行数
```

- 选择性接近 1.0 → 高选择性 → 索引高效（如主键、唯一身份证号）
- 选择性接近 0 → 低选择性 → 索引低效或无效（如性别、布尔值）

### 「怎么用」

```sql
-- 查看索引的基数（Cardinality）
SHOW INDEX FROM employees_detail;
-- Cardinality 列表示该索引中不重复值的估算数量
-- Cardinality 越接近表的总行数 → 选择性越高 → 索引越有��值

-- 计算索引选择性
SELECT 
    COUNT(DISTINCT department) / COUNT(*) AS dept_selectivity,
    COUNT(DISTINCT id) / COUNT(*) AS id_selectivity
FROM employees_detail;
-- 输出示例：
-- dept_selectivity: 0.40  (4行只有2个部门，选择性0.5，尚可)
-- id_selectivity:   1.00  (主键，每种值唯一，选择性最高)
```

**索引的代价**：创建索引不是无成本的，需要在以下维度综合权衡：

| 代价维度 | 具体影响 | 如何衡量 |
|----------|----------|----------|
| 磁盘空间 | 每个索引额外占用存储 | `SHOW TABLE STATUS` 查看 Index_length |
| 写入性能 | INSERT/UPDATE/DELETE 需维护每个索引 | 写入密集型表的索引建议不超过 3~5 个 |
| 内存占用 | Buffer Pool 需要缓存索引页 | 索引越多，池中留给数据页的空间越少 |
| 优化器决策成本 | 索引太多增加执行计划生成时间 | 冗余索引会干扰优化器选择正确索引 |

### 「试一试」

```sql
-- 对比高低选择性索引的执行计划差异
CREATE TABLE selectivity_demo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    gender CHAR(1),            -- 低选择性（只有 'M' / 'F'）
    email VARCHAR(100) UNIQUE, -- 高选择性（唯一值）
    status VARCHAR(20),        -- 中低选择性（几个固定值）
    INDEX idx_gender (gender),
    INDEX idx_status (status)
);

-- 插入测试数据
INSERT INTO selectivity_demo (gender, email, status) VALUES
    ('M', 'user1@test.com', '活跃'),
    ('F', 'user2@test.com', '活跃'),
    ('M', 'user3@test.com', '活跃'),
    ('F', 'user4@test.com', '停用'),
    ('M', 'user5@test.com', '休眠'),
    ('M', 'user6@test.com', '活跃');

-- 测试1：低选择性索引（gender = 'M'）— 可能不走索引
EXPLAIN SELECT * FROM selectivity_demo WHERE gender = 'M';
-- 如果返回行数占总行数比例过高（如 4/6 = 67%）
-- type: ALL → 优化器判断回表代价大于全表扫描，放弃索引

-- 测试2：高选择性索引（email 唯一索引）
EXPLAIN SELECT * FROM selectivity_demo WHERE email = 'user1@test.com';
-- type: const → 唯一定位，最优

-- 测试3：中低选择性索引（status = '活跃'）
EXPLAIN SELECT * FROM selectivity_demo WHERE status = '活跃';
-- 取决于数据分布：如果 80% 都是"活跃"，大概率全表扫描
-- 如果只占 10%，优化器会选择走索引

-- 查看 Cardinality
ANALYZE TABLE selectivity_demo;  -- 更新统计信息
SHOW INDEX FROM selectivity_demo;
-- 对比各索引的 Cardinality 与表总行数的比例
```

### 「⚠️ 常见坑」

- **坑 1：Cardinality 只是估算值，可能严重失真** — MySQL 通过采样（默认采样 20 个随机页）来估算 Cardinality，而非精确计算。在大表上，这个估算可能严重偏离实际。可以用 `ANALYZE TABLE` 更新统计信息，或调整 `innodb_stats_persistent_sample_pages` 增加采样页数。
- **坑 2：为低选择性列建立索引仅为了走 EXPLAIN 的"ref"** — 技术上查询确实用了索引（type: ref），但代价是大量随机回表，实际执行时间反而比全表扫描更长。不要以"EXPLAIN 里有 key"为满足，还要看实际执行时间。
- **坑 3：索引选择性随时间变化被忽略** — 建表时 `status` 列 90% 是"新建"状态，选择性低。半年后有 30% "已完成"、20% "已取消"、50% "处理中"，选择性变高了，此时 index_status 才真正有价值。索引效果不是一成不变的——业务数据分布的变化会影响索引效用，需要定期重新评估。
- **坑 4：为"以后可能用到"的列提前建索引** — 每个索引都在拖慢当前的写入速度。等真正需要时再加索引（虽然 ALTER TABLE 对大表很慢，但可以用 pt-online-schema-change 在线执行），比提前建一堆空洞索引更经济。

> 📖 **知识扩展**：在某些场景下有比"选择性"更重要的指标——**查询频率（Query Frequency）**。即使一张表的某个索引每天只被 3 条查询使用，如果这 3 条查询每秒钟执行 1000 次、且每次执行如果不走索引就是 30 秒，那这个"低频索引"的收益依然巨大。不要在选择性这一棵树上吊死，综合考虑查询频率、响应时间要求和业务重要性。

---

## ✅ 你已经学会了什么

- [ ] 我能用"书的目录"来类比解释索引的作用：有序结构加速查找
- [ ] 我理解 B+Tree 的结构：内部节点存键值 + 指针，叶子节点存数据 + 双向链表
- [ ] 我知道 B+Tree 范围查询极快的原因：叶子层链表顺序遍历，不需要回上层节点
- [ ] 我能解释为什么 B+Tree 比二叉树（高度高）和 Hash 表（无法范围查询）更适合数据库
- [ ] 我理解页分裂的原因和后果，知道自增主键能最大程度避免页分裂
- [ ] 我理解聚集索引（Clustered Index）中数据即索引，叶子存完整数据行
- [ ] 我理解二级索引（Secondary Index）叶子只存索引列 + 主键，查全行必须回表
- [ ] 我能解释为什么主键长度影响所有二级索引的大小
- [ ] 我能判断一条查询是否会触回表操作
- [ ] 我知道覆盖索引（Extra: Using index）是消除回表的根本手段
- [ ] 我理解 ICP（Index Condition Pushdown）比普通回表少做了哪些无用功
- [ ] 我能在 EXPLAIN 中识别 ICP（Extra: Using index condition）
- [ ] 我理解最左前缀原则，能判断联合索引 `(A, B, C)` 对不同查询条件的可用性
- [ ] 我能解释为什么联合索引在遇到范围条件后的列无法精确匹配
- [ ] 我能背出 10 种索引失效场景并给出修复方案
- [ ] 我理解索引选择性 = 不重复值 / 总行数，低选择性列的索引可能被优化器忽略
- [ ] 我能通过 Cardinality 评估索引的质量，并知道它是估算值可能失真
- [ ] 我理解索引的三大代价：磁盘空间、写入性能、内存占用
- [ ] 我知道"不盲目建索引"和"不盲目消除回表"是两条同样重要的策略

---

## 📚 延伸阅读

- 想深入 B+Tree 实现细节：搜索 "MySQL InnoDB B+Tree 页结构详解" 和 "InnoDB 行格式 COMPACT 与 DYNAMIC"
- 想理解索引在 Buffer Pool 中的行为：搜索 "InnoDB Buffer Pool 原理与自适应哈希索引"
- 想了解更高级的索引类型：搜索 "MySQL 全文索引 FULLTEXT" 和 "空间索引 SPATIAL (GIS)"
- 想学习索引设计的工业实践：搜索 "美团 MySQL 索引优化实践" 或 "阿里巴巴索引规约"
- 相关知识点：慢查询分析与 EXPLAIN（参见 `14-慢查询分析与优化.md`）
- 相关知识点：存储引擎 InnoDB 的核心特性（参见 `23-MySQL存储引擎详解.md`）
- 实战方向：在自己的数据库中运行 EXPLAIN，逐条分析每个查询的 key_len 和 Extra，判断是否存在回表或索引失效
- 实战方向：设计一张有主键和 2~3 个联合索引的表，用不同查询条件测试最左前缀和 ICP 的生效情况
