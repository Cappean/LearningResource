# SQL 分组聚合（GROUP BY & Aggregate Functions）

> 📌 **适用版本**：通用（本文件以 MySQL 8.0 为演示环境，核心语法适用于所有关系型数据库）
> 📖 **前置要求**：建议先掌握 SELECT、WHERE、ORDER BY 等基础查询能力；了解表（Table）、字段（Column）、记录（Row）等基本概念

---

## 1. GROUP BY — 单字段分组

> 💡 **为什么需要 GROUP BY？**

假设你的电商数据库里有一张 `orders` 表，记录了 10 万条订单。老板问你："每个客户一共消费了多少钱？"你当然不会导出 Excel 逐条手工相加。你需要的是：**把所有订单按客户归类，然后对每个客户汇总金额**。这就是 GROUP BY（分组）做的事情——将数据按指定字段的相同值分成若干组，以便对每组进行统计计算。

GROUP BY 的本质是"先分类，后计算"。它把表中所有行中某个字段值相同的记录合并为一组，然后你可以在每组上应用聚合函数来获得汇总结果。

### 怎么用

从最简单的场景出发：查询每个用户有几条订单。

```sql
-- 假设 orders 表结构：id, user_id, amount, created_at
-- 按 user_id 分组，统计每个用户的订单数量
SELECT user_id, COUNT(*) AS order_count
FROM orders
GROUP BY user_id;
```

这条语句的执行逻辑是：
1. MySQL 扫描 `orders` 表的所有行
2. 把 `user_id` 相同的行归入同一组
3. 对每组执行 `COUNT(*)`，计算该组内的行数
4. 返回每个用户 ID 及其订单数

查询结果示例：

| user_id | order_count |
|---------|-------------|
| 1       | 5           |
| 2       | 3           |
| 3       | 8           |

### 试一试

创建一个示例表并尝试分组查询：

```sql
-- 创建订单表
CREATE TABLE orders (
    id INT PRIMARY KEY AUTO_INCREMENT,    -- 订单ID，主键
    user_id INT NOT NULL,                 -- 用户ID
    amount DECIMAL(10, 2) NOT NULL,       -- 订单金额
    created_at DATE NOT NULL              -- 下单日期
);

-- 插入测试数据
INSERT INTO orders (user_id, amount, created_at) VALUES
(1, 150.00, '2024-01-15'),               -- 用户1的第一笔订单
(1, 200.00, '2024-02-20'),               -- 用户1的第二笔订单
(1, 80.00, '2024-03-10'),                -- 用户1的第三笔订单
(2, 300.00, '2024-01-18'),               -- 用户2的第一笔订单
(2, 120.00, '2024-02-25'),               -- 用户2的第二笔订单
(3, 50.00, '2024-03-01');                -- 用户3的唯一一单

-- 单字段分组：每个用户的订单数量
SELECT user_id, COUNT(*) AS order_count
FROM orders
GROUP BY user_id;

-- 预期输出：
-- +---------+-------------+
-- | user_id | order_count |
-- +---------+-------------+
-- |       1 |           3 |
-- |       2 |           2 |
-- |       3 |           1 |
-- +---------+-------------+
```

- **坑 1：SELECT 中出现了非分组字段** — 假设你写了 `SELECT user_id, amount, COUNT(*) FROM orders GROUP BY user_id;`，MySQL 会报错或返回不可预测的 `amount` 值。因为在分组模式下，`amount` 列里有多行不同值，数据库不知道该选哪一个。**正确做法**：SELECT 中的非聚合列必须出现在 GROUP BY 中。

- **坑 2：误以为 GROUP BY 会自动排序** — 虽然 MySQL 8.0 之前版本有时会暗含排序，但从 8.0 开始不再保证分组结果的顺序。如果想排序，必须显式加 `ORDER BY`，例如 `GROUP BY user_id ORDER BY order_count DESC;`。

- **坑 3：NULL 值也会被分成一组** — 如果分组字段包含 NULL，所有 NULL 值会被归入同一组。这是 SQL 标准的定义，不要以为 NULL 会被忽略。如需排除空值，用 `WHERE 字段 IS NOT NULL` 在分组前过滤。

---

## 2. GROUP BY — 多字段分组

> 💡 **为什么需要多字段分组？**

单字段分组只能按一个维度归类。但现实场景往往更精细。例如：业务方想知道"每家店、每个月的销售额"，这就涉及两个分组维度：店铺（store）和月份（month）。多字段 GROUP BY 可以同时按多个字段分层归类，组别由字段值的组合唯一决定。

### 怎么用

多字段分组的语法与单字段一致，只需在 GROUP BY 后列出多个字段：

```sql
GROUP BY 字段1, 字段2, ...
```

每组由列表中各字段值的组合决定。例如 `GROUP BY city, category` 的结果：北京-电子产品是一组，北京-食品是另一组，上海-电子产品又是不同的一组。

### 试一试

在已有的 `orders` 表上增加分类字段来演示多字段分组：

```sql
-- 为 orders 表增加分类字段
ALTER TABLE orders ADD COLUMN category VARCHAR(20);

-- 为现有数据补充分类信息
UPDATE orders SET category = '电子产品' WHERE id IN (1, 4);
UPDATE orders SET category = '食品' WHERE id IN (2, 5, 6);
UPDATE orders SET category = '服装' WHERE id = 3;

-- 按用户和分类两个维度分组，统计每个用户在每个分类下的订单数
SELECT user_id, category, COUNT(*) AS order_count
FROM orders
GROUP BY user_id, category;

-- 预期输出：
-- +---------+--------------+-------------+
-- | user_id | category     | order_count |
-- +---------+--------------+-------------+
-- |       1 | 电子产品     |           1 |
-- |       1 | 食品         |           1 |
-- |       1 | 服装         |           1 |
-- |       2 | 电子产品     |           1 |
-- |       2 | 食品         |           1 |
-- |       3 | 食品         |           1 |
-- +---------+--------------+-------------+
```

多字段分组的结果中，每组由 `(user_id, category)` 的组合唯一确定。用户 1 在食品类别中有 1 条订单，用户 2 也有一条食品订单，它们是不同的组。

- **坑 1：字段顺序影响分组粒度，而非结果** — `GROUP BY A, B` 和 `GROUP BY B, A` 的分组结果相同（组合唯一性相同），但某些数据库在配合 ROLLUP 等功能时顺序会有影响。理解其含义即可，日常查询中无需纠结顺序。

- **坑 2：分组字段越多，组数可能爆炸增长** — 如果三个字段各自有 10 个不同值，理论上最多产生 1000 个组。在生产环境对大表做多字段分组时，先用 `WHERE` 缩小数据范围，避免全表扫描开销过大。

**理解多字段分组的本质**：多字段 GROUP BY 不是"先按 A 分组，再在每个 A 组内按 B 分组"的嵌套关系，而是一次性按所有字段的值组合确定组别。例如 `(user_id=1, category='食品')` 和 `(user_id=2, category='食品')` 是两个独立的组，它们之间没有层级关系。在实际业务中，多字段分组最常用于"按多个维度交叉统计"的场景，比如：每家门店每个商品品类的月销量、每个部门每个职级的平均薪资、每个城市每个年龄段的人口分布等。当你看到报表中的交叉表（Cross Tabulation）时，背后的 SQL 通常就是多字段 GROUP BY。理解这一点后，你在设计报表查询时就能自然地想到用多字段分组，而不是在应用层做二次汇总。

---

## 3. 聚合函数（Aggregate Functions）

> 💡 **为什么需要聚合函数？**

分组只是"归类"，归类后你需要对每组做计算。聚合函数（Aggregate Functions）就是用在分组后的每一组上，将一堆数据浓缩为一个汇总值。没有聚合函数，GROUP BY 就没有实际意义——就像把文件整理好了文件夹，却没有办法看每个文件夹的统计信息。

SQL 提供了五个最常用的聚合函数：

| 函数 | 含义 | 典型场景 |
|------|------|----------|
| `COUNT(*)` | 统计行数 | "这个月有多少笔订单？" |
| `SUM(列)` | 求某列总和 | "这个月的总销售额多少？" |
| `AVG(列)` | 求某列平均值 | "每笔订单的平均金额？" |
| `MAX(列)` | 求某列最大值 | "最大一笔订单多少钱？" |
| `MIN(列)` | 求某列最小值 | "最早的下单时间？" |

`COUNT` 有两个常见变体：`COUNT(*)` 统计所有行（包括 NULL）；`COUNT(列名)` 只统计该列非 NULL 的行数。两者在实战中要根据业务含义选择。

理解聚合函数的执行模型有助于你正确使用它们。每个聚合函数都接收"组内所有行中某个列的值"作为输入，输出单一结果。如果组内没有行（即空组），除了 COUNT 返回 0 外，其他聚合函数通常返回 NULL。这意味着在报表查询中，如果你对分组结果还有后续计算（例如按组汇总后再计算组的占比），必须用 `COALESCE` 或 `IFNULL` 处理可能的 NULL 输出，否则整个表达式会因 NULL 传播而变成 NULL。另外，聚合函数只能在 SELECT 子句、HAVING 子句和 ORDER BY 子句中使用，不能出现在 WHERE 子句中——这是由 SQL 的执行顺序决定的，因为 WHERE 执行时分组尚未发生，聚合函数没有可用的"组内数据"。

### 怎么用

聚合函数一般和 GROUP BY 搭配使用，也可以独立用于全表统计。下面从全表汇总开始，再到分组聚合：

```sql
-- 全表统计（没有 GROUP BY，整张表就是一组）
SELECT
    COUNT(*) AS total_orders,            -- 总订单数
    SUM(amount) AS total_amount,         -- 总金额
    AVG(amount) AS avg_amount,           -- 平均订单金额
    MAX(amount) AS max_amount,           -- 最大单笔金额
    MIN(amount) AS min_amount            -- 最小单笔金额
FROM orders;

-- 按用户分组，对每个用户做聚合统计
SELECT
    user_id,
    COUNT(*) AS order_count,             -- 该用户的订单数
    SUM(amount) AS total_spent,          -- 该用户的消费总额
    AVG(amount) AS avg_spent,            -- 该用户的平均每单消费
    MAX(amount) AS max_order,            -- 该用户最大一笔订单
    MIN(amount) AS min_order             -- 该用户最小一笔订单
FROM orders
GROUP BY user_id;
```

### 试一试

```sql
-- 假设 orders 表已有前面插入的 6 条测试数据

-- 全表聚合统计
SELECT
    COUNT(*) AS 总订单数,
    SUM(amount) AS 总金额,
    AVG(amount) AS 平均金额,
    MAX(amount) AS 最高金额,
    MIN(amount) AS 最低金额
FROM orders;

-- 预期输出：
-- +--------------+-----------+-------------+--------------+--------------+
-- | 总订单数     | 总金额     | 平均金额    | 最高金额     | 最低金额     |
-- +--------------+-----------+-------------+--------------+--------------+
-- |            6 |    900.00 |  150.000000 |       300.00 |        50.00 |
-- +--------------+-----------+-------------+--------------+--------------+

-- 按用户的分组聚合统计
SELECT
    user_id,
    COUNT(*) AS 订单数,
    SUM(amount) AS 消费总额,
    AVG(amount) AS 平均每单,
    MAX(amount) AS 最大单笔,
    MIN(amount) AS 最小单笔
FROM orders
GROUP BY user_id;

-- 预期输出：
-- +---------+-----------+-------------+--------------+--------------+--------------+
-- | user_id | 订单数    | 消费总额    | 平均每单     | 最大单笔     | 最小单笔     |
-- +---------+-----------+-------------+--------------+--------------+--------------+
-- |       1 |         3 |      430.00 |   143.333333 |       200.00 |        80.00 |
-- |       2 |         2 |      420.00 |   210.000000 |       300.00 |       120.00 |
-- |       3 |         1 |       50.00 |    50.000000 |        50.00 |        50.00 |
-- +---------+-----------+-------------+--------------+--------------+--------------+
```

- **坑 1：SUM/AVG 对 NULL 的处理** — `SUM(列)` 在遇到 NULL 时会忽略该行，继续累加非空值。如果整列全是 NULL，SUM 返回 NULL 而非 0。在需要保证非空输出时用 `COALESCE(SUM(列), 0)` 把 NULL 转为 0。

- **坑 2：AVG 自动跳过 NULL 可能导致计算错误** — 假设某字段 4 行记录中有 1 个 NULL 和 3 个有效值 10, 20, 30，`AVG(字段)` 返回 (10+20+30) / 3 = 20，而非 (10+20+30+0) / 4 = 15。如果业务上 NULL 应视为 0，需要手动转换。

- **坑 3：COUNT(*) 和 COUNT(列名) 的区别常被忽略** — `COUNT(*)` 统计行数，与列值无关；`COUNT(列名)` 只统计该列非 NULL 的行。在统计人数时如果列有 NULL，前者可能多算。务必根据业务含义选择正确的 COUNT 变体。

---

## 4. HAVING — 过滤分组结果

> 💡 **为什么需要 HAVING？**

你已经学会用 WHERE 在分组前过滤行，但能否在分组后对分组结果进行筛选呢？比如："找出总消费超过 300 元的用户"。WHERE 无法完成这个任务，因为它执行在 GROUP BY 之前，此时还没有组的概念。HAVING 正是为此而生——**在分组聚合之后对组进行过滤**。

WHERE 和 HAVING 的执行时机不同：WHERE 在数据进入分组之前过滤行，HAVING 在分组计算完成之后过滤组。两者可以共存于同一条 SQL 中。

### 怎么用

HAVING 语法与 WHERE 类似，但后面接的是对聚合结果的条件：

```sql
SELECT 分组字段, 聚合函数(...) AS 别名
FROM 表名
GROUP BY 分组字段
HAVING 条件表达式;
```

条件表达式中通常包含聚合函数，如 `SUM(amount) > 300`、`COUNT(*) >= 3` 等。

### 试一试

```sql
-- 找出订单数 ≥ 2 的用户（高活跃用户）
SELECT user_id, COUNT(*) AS order_count
FROM orders
GROUP BY user_id
HAVING order_count >= 2;

-- 预期输出：
-- +---------+-------------+
-- | user_id | order_count |
-- +---------+-------------+
-- |       1 |           3 |
-- |       2 |           2 |
-- +---------+-------------+

-- 找出消费总额超过 300 元的用户，并按消费额降序排列
SELECT
    user_id,
    SUM(amount) AS total_spent
FROM orders
GROUP BY user_id
HAVING total_spent > 300
ORDER BY total_spent DESC;

-- 预期输出：
-- +---------+-------------+
-- | user_id | total_spent |
-- +---------+-------------+
-- |       1 |      430.00 |
-- |       2 |      420.00 |
-- +---------+-------------+

-- WHERE 和 HAVING 联合使用：先过滤行，再过滤组
-- 场景：在 2024 年 2 月之后，消费总额超过 100 元的用户
SELECT
    user_id,
    SUM(amount) AS total_spent
FROM orders
WHERE created_at >= '2024-02-01'       -- 先过滤行：只保留2月及以后的订单
GROUP BY user_id
HAVING total_spent > 100;              -- 再过滤组：只保留消费总额>100的组

-- 预期输出：
-- +---------+-------------+
-- | user_id | total_spent |
-- +---------+-------------+
-- |       1 |      280.00 |
-- |       2 |      120.00 |
-- +---------+-------------+
-- 解释：用户3的唯一订单在3月，金额50.00 <= 100，被 HAVING 排除
```

- **坑 1：混淆 WHERE 和 HAVING 的执行时机** — 不少初学者用 WHERE 去过滤聚合结果，例如 `WHERE SUM(amount) > 300`，这会报语法错误。记住口诀：**过滤原始行用 WHERE，过滤分组结果用 HAVING**。一条 SQL 的执行顺序为：FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT。

- **坑 2：HAVING 条件中不能使用 SELECT 中不存在的别名（部分数据库）** — MySQL 支持在 HAVING 中使用 SELECT 里定义的别名（如 `HAVING order_count >= 2`），但部分数据库（如 Oracle、SQL Server）要求 HAVING 中必须重复聚合函数（如 `HAVING COUNT(*) >= 2`）。为跨数据库兼容，建议在 HAVING 中直接写聚合函数而非别名。

- **坑 3：HAVING 不能替代 WHERE 做行过滤** — 虽然 `HAVING user_id = 1` 在语法上可能不报错，但这会导致性能低下：数据库先对全表分组计算，再扔掉不需要的组。应该用 `WHERE user_id = 1` 在分组前过滤，能大幅减少计算量。

理解 WHERE 和 HAVING 的分工是写出高效查询的关键。一条完整的带分组查询通常同时使用这两个子句，WHERE 负责缩小数据范围从而减少分组计算量，HAVING 负责筛选有意义的组。你可以把 WHERE 想象为"在分类之前先把不需要的记录挑出来扔掉"，把 HAVING 想象为"分类统计完成后只看关心的几个类别"。在实际开发中，一个常见的优化思路是：如果某个条件可以用 WHERE 实现就不要放进 HAVING，因为越早过滤数据，后续分组和聚合的计算量越小。同样地，如果某个条件必须依赖聚合结果（例如"总金额大于 300"），那就只能放在 HAVING，没办法提前到 WHERE。

---

## 📖 知识扩展：DISTINCT 与 GROUP BY 的对比

在某些场景下，`SELECT DISTINCT 字段 FROM 表` 和 `SELECT 字段 FROM 表 GROUP BY 字段` 能达到相同的去重效果。但它们有本质区别：

| 对比维度 | DISTINCT | GROUP BY |
|----------|----------|----------|
| 用途 | 仅去重，返回所有不同值 | 去重的同时可附带聚合计算 |
| 性能 | 简单去重更快 | 附带聚合时不可替代 |
| 可读性 | 意图明确：我只想去重 | 意图模糊：是否还需要聚合？ |

**选型指南**：纯去重用 DISTINCT，需要同时统计分组内数据（如 COUNT、SUM）用 GROUP BY。不要把 GROUP BY 当 DISTINCT 用，这会让代码意图不清晰。

## 📖 知识扩展：聚合结果中的 NULL 值处理策略

在使用聚合函数时，NULL 值的处理是初学者容易忽视但又非常重要的细节。前面"常见坑"中提到了 SUM 和 AVG 对 NULL 的行为，这里做一个系统总结：

| 聚合函数 | NULL 行为 | 空组结果 |
|----------|-----------|----------|
| `COUNT(*)` | 包含 NULL 行 | 返回 0 |
| `COUNT(字段)` | 忽略该字段为 NULL 的行 | 返回 0 |
| `SUM(字段)` | 忽略 NULL 值 | 返回 NULL |
| `AVG(字段)` | 忽略 NULL 值（分母只算非 NULL 行） | 返回 NULL |
| `MAX(字段)` | 忽略 NULL 值 | 返回 NULL |
| `MIN(字段)` | 忽略 NULL 值 | 返回 NULL |

关键记忆：除了 COUNT，其他聚合函数遇到空组都返回 NULL（而非 0）。这就是为什么很多数据库中 `SUM(amount)` 在没有订单的月份可能显示 NULL 而不是 0。解决方案是使用 `COALESCE(SUM(amount), 0)` 或 MySQL 中的 `IFNULL(SUM(amount), 0)` 来确保一致性。

另一个常见场景：在需要统计"满足某条件的行数占总行数的比例"时，初学者常写 `COUNT(条件) / COUNT(*)`。但 `COUNT` 不接受布尔表达式，正确的写法是 `SUM(CASE WHEN 条件 THEN 1 ELSE 0 END) / COUNT(*)` 或 `COUNT(IF(条件, 1, NULL)) / COUNT(*)`。这些是用条件聚合（Conditional Aggregation）实现"计数中的计数"的典型模式。

---

## ✅ 你已经学会了什么

- [ ] 我能用 `GROUP BY 字段1, 字段2, ...` 对数据按单个或多个维度分组
- [ ] 我理解 GROUP BY 的执行逻辑：将相同值的行归为一组，再对每组做聚合计算
- [ ] 我能用 `COUNT(*)` 统计行数，用 `SUM` 求总和，用 `AVG` 求平均，用 `MAX` 和 `MIN` 求最大最小值
- [ ] 我知道 `COUNT(*)` 和 `COUNT(列名)` 在处理 NULL 值时的区别
- [ ] 我理解 HAVING 和 WHERE 的区别：WHERE 在分组前过滤行，HAVING 在分组后过滤组
- [ ] 我能写出同时包含 WHERE、GROUP BY、HAVING、ORDER BY 的完整查询
- [ ] 我知道 SUM/AVG 自动跳过 NULL 值，知道这一点可能引发计算偏差
- [ ] 我能在纯去重场景选 DISTINCT，在需要聚合统计时选 GROUP BY

---

## 📚 延伸阅读

- 想深入了解：搜索 "MySQL GROUP BY 官方文档"，了解 ROLLUP（多级汇总）和窗口函数
- 相关知识点：子查询会把分组逻辑嵌套到外层条件中（见 `SQL-子查询与联合查询.md`）；窗口函数（Window Functions）提供了更精细的分组内排名和累计计算能力
- 实战方向：在大数据量下，分组聚合的性能瓶颈通常出现在临时表溢写磁盘；了解 `tmp_table_size` 和 `SQL_BIG_RESULT` 等优化技巧
