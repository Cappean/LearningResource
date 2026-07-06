# SQL 多表连接查询（Multi-Table JOIN Queries）

> 📌 **适用版本**：通用（MySQL 8.0+ / PostgreSQL 10+ / SQL Server 2012+ / Oracle 12c+ 均支持）
> 📖 **前置要求**：建议先阅读 `01-数据库基础概念.md` 和 `02-数据库核心对象.md`，了解表、主键、外键的基本概念，以及 SELECT 基本查询语法

---

## JOIN 总览

在关系型数据库中，数据通常分散在多个表中——用户信息在用户表、订单在订单表、商品在商品表，三者通过外键建立关联。但业务需求往往是"查张三最近买的商品名称"，这就需要把多个表的数据**连接（JOIN）**起来查询。JOIN 是 SQL 中最强大也是最常用的特性之一，掌握了它，你才能发挥关系型数据库的真正能力。

六种 JOIN 的本质：**连接条件决定了哪些行进入结果集。**

| JOIN 类型 | 保留左表所有行 | 保留右表所有行 | 只保留匹配行 | 生成笛卡尔积 |
|-----------|:---:|:---:|:---:|:---:|
| INNER JOIN | | | ✓ | |
| LEFT JOIN | ✓ | | | |
| RIGHT JOIN | | ✓ | | |
| FULL OUTER JOIN | ✓ | ✓ | | |
| CROSS JOIN | | | | ✓ |
| Self JOIN | (特殊：用表与自身连接) | | | |

这里用一个可视化的记忆方法：

- **INNER JOIN**：两个圆的交集部分（两个表中都匹配的数据）
- **LEFT JOIN**：左圆全部 + 两圆交集（左表全保留，右表匹配不上的位置填 NULL）
- **RIGHT JOIN**：右圆全部 + 两圆交集（右表全保留，左表匹配不上的位置填 NULL）
- **FULL OUTER JOIN**：两个圆的全部（两个表的所有数据，不匹配的位置填 NULL）
- **CROSS JOIN**：两个表的笛卡尔积（左表每一行 × 右表每一行）

JOIN 的通用语法：
```sql
SELECT 列名列表
FROM 左表
[INNER / LEFT / RIGHT / FULL OUTER / CROSS] JOIN 右表
    ON 连接条件;
```

本章所有示例基于以下这套表结构，请在阅读每个知识点前确认你理解了这些表之间的关系：

```
users（用户表）                       orders（订单表）
┌────┬──────┐                      ┌────┬─────────┬──────┬────────┐
│ id │ name │                      │ id │ user_id │ amount│ status │
├────┼──────┤                      ├────┼─────────┼──────┼────────┤
│ 1  │ 张三 │─────────────┐        │ 101│    1    │ 500  │ 已完成 │
│ 2  │ 李四 │             └───────→│ 102│    1    │ 300  │ 已完成 │
│ 3  │ 王五 │──────────┐    ┌─────→│ 103│    3    │ 800  │ 待支付 │
│ 4  │ 赵六 │          │    │      │ 104│  NULL   │ 150  │ 已完成 │
└────┴──────┘          │    │      └────┴─────────┴──────┴────────┘
                       │    │
products（商品表）      │    │      order_items（订单明细表）
┌────┬──────────┬───┐  │    │      ┌────┬──────────┬──────┬──┐
│ id │ name     │价格│  │    │      │ id │ order_id │ prod  │数量│
├────┼──────────┼───┤  │    │      ├────┼──────────┼──────┼──┤
│ 201│ 键盘     │ 100│  │    │      │ 301│   101    │ 201  │ 1│
│ 202│ 鼠标     │  50│  │    │      │ 302│   101    │ 202  │ 2│
│ 203│ 显示器   │ 800│  │    │      │ 303│   102    │ 201  │ 1│
└────┴──────────┴───┘  │    │      │ 304│   103    │ 203  │ 1│
                       │    │      └────┴──────────┴──────┴──┘
                       │    │
            users.id ──┘    │
            users.id ───────┘
            products.id ───────────── order_items.product_id
            orders.id ─────────────── order_items.order_id
```

---

## 1. INNER JOIN（内连接）

### 「为什么需要它」

> 💡 **为什么需要 INNER JOIN？**

你想查"每个用户的所有订单金额"——但用户和订单在两张不同的表里。INNER JOIN 能把 `users` 表和 `orders` 表通过 `users.id = orders.user_id` 这个关系连起来，让两边的行一一对应。**INNER JOIN 只返回两边都能匹配上的行**——如果某个用户没有订单，或者某笔订单没有关联用户，这些行都不会出现在结果中。

### 「怎么用」

INNER JOIN 最基本的形式是：

```sql
SELECT 表A.列, 表B.列
FROM 表A
INNER JOIN 表B ON 表A.某列 = 表B.某列;
```

关键要点：
- `ON` 后面写连接条件，通常是主键 = 外键。条件不一定要用 `=`，也可以是 `>`、`<`、`BETWEEN` 等，但等值连接是最常见的。
- `INNER` 关键字可以省略，直接写 `JOIN` 效果一样。
- 多表连接时，一个 JOIN 接一个 JOIN，依次用 ON 声明条件。

### 「试一试」

创建示例表：

```sql
CREATE TABLE users (
    id INT PRIMARY KEY,
    name VARCHAR(20)
);
INSERT INTO users VALUES
(1, '张三'), (2, '李四'), (3, '王五'), (4, '赵六');

CREATE TABLE orders (
    id INT PRIMARY KEY,
    user_id INT,
    amount DECIMAL(10, 2),
    status VARCHAR(20)
);
INSERT INTO orders VALUES
(101, 1, 500.00, '已完成'),
(102, 1, 300.00, '已完成'),
(103, 3, 800.00, '待支付'),
(104, NULL, 150.00, '已完成');
```

```sql
-- 示例1：查询有订单的用户及其订单（INNER JOIN）
SELECT u.name, o.id AS order_id, o.amount, o.status  -- 列出用户名和订单信息
FROM users u
INNER JOIN orders o ON u.id = o.user_id;  -- 用 u.id = o.user_id 配对
-- 输出：
-- | name | order_id | amount | status |
-- |------|----------|--------|--------|
-- | 张三 | 101      | 500.00 | 已完成 |
-- | 张三 | 102      | 300.00 | 已完成 |
-- | 王五 | 103      | 800.00 | 待支付 |
-- 注意：李四（id=2，无订单）和赵六（id=4，无订单）没有出现
--      订单 104（user_id=NULL）也没有出现
```

```sql
-- 示例2：三表 INNER JOIN——查用户、订单、商品
CREATE TABLE order_items (
    id INT PRIMARY KEY,
    order_id INT,
    product_id INT,
    quantity INT
);
INSERT INTO order_items VALUES
(301, 101, 201, 1),
(302, 101, 202, 2),
(303, 102, 201, 1),
(304, 103, 203, 1);

CREATE TABLE products (
    id INT PRIMARY KEY,
    name VARCHAR(20),
    price DECIMAL(10, 2)
);
INSERT INTO products VALUES
(201, '键盘', 100.00), (202, '鼠标', 50.00), (203, '显示器', 800.00);

SELECT u.name, o.id AS order_id, p.name AS product, oi.quantity  -- 从四个表中取出需要的列
FROM users u
INNER JOIN orders o ON u.id = o.user_id          -- 用户 → 订单
INNER JOIN order_items oi ON o.id = oi.order_id  -- 订单 → 订单明细
INNER JOIN products p ON oi.product_id = p.id;   -- 订单明细 → 商品
-- 输出：
-- | name | order_id | product | quantity |
-- |------|----------|---------|----------|
-- | 张三 | 101      | 键盘    | 1        |
-- | 张三 | 101      | 鼠标    | 2        |
-- | 张三 | 102      | 键盘    | 1        |
-- | 王五 | 103      | 显示器  | 1        |
```

### 「⚠️ 常见坑」

- **坑 1：忘记 ON 条件导致笛卡尔积** — 如果写了 `FROM users INNER JOIN orders` 而忘记加 `ON` 子句，MySQL 会把 users 的每一行和 orders 的每一行两两组合（笛卡尔积），产生 users行数 × orders行数 的结果，数据量暴增。**正确做法**：写 JOIN 时立刻把 ON 条件也写完，养成习惯。
- **坑 2：多表 JOIN 用逗号分隔** — 有人习惯写 `FROM a, b, c WHERE a.id = b.a_id AND b.id = c.b_id`，这是旧式 SQL 语法。虽然结果与 INNER JOIN 相同，但可读性差、容易遗漏 WHERE 条件。**正确做法**：使用显式的 `JOIN ... ON ...` 语法。

---

## 2. LEFT JOIN（左外连接）

### 「为什么需要它」

> 💡 **为什么需要 LEFT JOIN？**

你想查"所有用户"以及"他们各自的订单"——包括那些没有订单的用户也要显示出来（此时订单信息显示为 NULL）。INNER JOIN 会把没有订单的用户直接过滤掉，无法满足这个需求。LEFT JOIN 的核心就是**保留左表（FROM 后面的表）的每一行**，对于右表中匹配不上的行，用 NULL 填充。

真实业务场景：列出所有注册用户，并显示他们的最近一笔订单——注册但从未下单的用户必须显示（方便运营人员做新用户激活触达）。

### 「怎么用」

LEFT JOIN 语法与 INNER JOIN 相似：

```sql
SELECT ...
FROM 左表
LEFT JOIN 右表 ON 连接条件;
```

结果行数 ≥ 左表行数。如果右表有多行匹配，左表的行会被复制（类似 INNER JOIN）。如果右表有 0 行匹配，该左表行只出现一次，右表列均为 NULL。

### 「试一试」

```sql
-- 示例1：所有用户 + 他们的订单（包括无订单的用户）
SELECT u.id, u.name, o.id AS order_id, o.amount  -- u 是左表，o 是右表
FROM users u
LEFT JOIN orders o ON u.id = o.user_id;
-- 输出：
-- | id | name | order_id | amount |
-- |----|------|----------|--------|
-- | 1  | 张三 | 101      | 500.00 |
-- | 1  | 张三 | 102      | 300.00 |
-- | 2  | 李四 | NULL     | NULL   |  ← 李四没有订单，右表列全 NULL
-- | 3  | 王五 | 103      | 800.00 |
-- | 4  | 赵六 | NULL     | NULL   |  ← 赵六没有订单，右表列全 NULL
```

```sql
-- 示例2：找出没有订单的用户（常用技巧）
SELECT u.id, u.name
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
WHERE o.id IS NULL;  -- 只保留右表匹配不上的行
-- 输出：
-- | id | name |
-- |----|------|
-- | 2  | 李四 |
-- | 4  | 赵六 |
-- 应用场景：找出沉默用户，做激活推送
```

```sql
-- 示例3：LEFT JOIN 后按左表聚合——统计每个用户的总消费
SELECT
    u.id,
    u.name,
    COALESCE(SUM(o.amount), 0) AS total_spent  -- COALESCE 将 NULL 转为 0
FROM users u
LEFT JOIN orders o ON u.id = o.user_id
GROUP BY u.id, u.name;
-- 输出：
-- | id | name | total_spent |
-- |----|------|-------------|
-- | 1  | 张三 | 800.00      |
-- | 2  | 李四 | 0.00        |  ← 无订单用户消费为 0
-- | 3  | 王五 | 800.00      |
-- | 4  | 赵六 | 0.00        |
```

### 「⚠️ 常见坑」

- **坑 1：WHERE 条件把 LEFT JOIN 变成了 INNER JOIN** — 这是一个经典错误。如果你在 WHERE 子句中对右表的列加条件（如 `WHERE o.status = '已完成'`），那些右表全 NULL 的行（因为没有匹配）会被 WHERE 过滤掉，LEFT JOIN 的效果等同于 INNER JOIN。**正确做法**：把对右表的筛选条件移到 ON 子句中（`LEFT JOIN orders o ON u.id = o.user_id AND o.status = '已完成'`）。
- **坑 2：COUNT 误用** — `COUNT(o.id)` 只统计非 NULL 值，能正确返回有订单的用户数；但 `COUNT(*)` 会把 NULL 行也计入，返回所有用户数。在 LEFT JOIN 统计场景中要分清这两个的语义。
- **坑 3：多 LEFT JOIN 时选错主表** — 当一个 FROM 后面跟多个 LEFT JOIN 时，所有 LEFT JOIN 的"左表"都是前一个结果集。如果中间的 JOIN 造成了 NULL 蔓延，后续 JOIN 可能也匹配不上。

---

## 3. RIGHT JOIN（右外连接）

### 「为什么需要它」

> 💡 **为什么需要 RIGHT JOIN？**

RIGHT JOIN 和 LEFT JOIN 是对称的，只是保留下来的表变成了"右表"（JOIN 后面的表）。比如查"所有订单"以及"订单对应的用户"——即使订单的 user_id 为 NULL（如匿名订单），订单行也要保留。虽然在实际开发中，绝大多数人会用"调换表顺序 + LEFT JOIN"来代替 RIGHT JOIN（因为阅读习惯从左到右），但理解 RIGHT JOIN 对你读懂别人写的 SQL 仍然必要。

### 「怎么用」

```sql
SELECT ...
FROM 左表
RIGHT JOIN 右表 ON 连接条件;
```

结果中保留右表的所有行，左表匹配不上的列用 NULL 填充。

### 「试一试」

```sql
-- 示例1：查看所有订单（包括 user_id 为 NULL 的匿名订单）
SELECT u.name, o.id AS order_id, o.amount, o.status
FROM users u
RIGHT JOIN orders o ON u.id = o.user_id;
-- 输出：
-- | name | order_id | amount | status |
-- |------|----------|--------|--------|
-- | 张三 | 101      | 500.00 | 已完成 |
-- | 张三 | 102      | 300.00 | 已完成 |
-- | 王五 | 103      | 800.00 | 待支付 |
-- | NULL | 104      | 150.00 | 已完成 |  ← user_id 为 NULL 的订单也出现了
```

```sql
-- 等价写法：调换表顺序用 LEFT JOIN（推荐写法）
SELECT u.name, o.id AS order_id, o.amount
FROM orders o                           -- 把 orders 放到左边
LEFT JOIN users u ON u.id = o.user_id;  -- LEFT JOIN users
-- 结果同上，但阅读顺序是从"主表"到"附表"，更符合直觉
```

### 「⚠️ 常见坑」

- **坑 1：左右颠倒的困惑** — 同一条查询用 LEFT JOIN 或 RIGHT JOIN 可以得到相同结果，只是表顺序不同。为了代码可读性，绝大多数团队约定只使用 LEFT JOIN，需要 RIGHT JOIN 时调换表的书写顺序。如果你看到别人写的 RIGHT JOIN，试着在脑中把两表位置互换，当成 LEFT JOIN 理解。
- **坑 2：混淆"谁是主表"** — RIGHT JOIN 的结果行数取决于右表的行数，而不是 FROM 后面的表。在不熟悉的代码中，先找到 JOIN 关键字，RIGHT JOIN 右侧的表才是结果集的"主表"。

---

## 4. FULL OUTER JOIN（全外连接）

### 「为什么需要它」

> 💡 **为什么需要 FULL OUTER JOIN？**

你想做一个完整的对账——既看到所有用户（包括无订单的），也看到所有订单（包括匿名订单）。LEFT JOIN 只能保一边，RIGHT JOIN 也只能保一边。FULL OUTER JOIN 同时保留两边全部行，不匹配的位置都填 NULL。它本质上就是 LEFT JOIN 和 RIGHT JOIN 的结果取并集去重。

> ⚠️ **重要提示**：MySQL 不直接支持 FULL OUTER JOIN 语法，但可以通过 `LEFT JOIN UNION RIGHT JOIN` 手动模拟。PostgreSQL、SQL Server、Oracle 原生支持。

### 「怎么用」

PostgreSQL / SQL Server / Oracle 中的直接写法：

```sql
SELECT ...
FROM 表A
FULL OUTER JOIN 表B ON 连接条件;
```

MySQL 中的等价模拟：

```sql
SELECT * FROM 表A LEFT JOIN 表B ON 连接条件
UNION
SELECT * FROM 表A RIGHT JOIN 表B ON 连接条件;
```

注意这里用 `UNION`（去重），不是 `UNION ALL`（不去重）。因为 LEFT JOIN 和 RIGHT JOIN 产生的结果集中，两边都能匹配上的行是重复的，需要用 UNION 去重。

### 「试一试」

```sql
-- MySQL 中模拟 FULL OUTER JOIN：所有用户 + 所有订单
SELECT u.id, u.name, o.id AS order_id, o.amount
FROM users u
LEFT JOIN orders o ON u.id = o.user_id

UNION   -- UNION 自动去重

SELECT u.id, u.name, o.id AS order_id, o.amount
FROM users u
RIGHT JOIN orders o ON u.id = o.user_id;
-- 输出：
-- | id   | name | order_id | amount |
-- |------|------|----------|--------|
-- | 1    | 张三 | 101      | 500.00 |
-- | 1    | 张三 | 102      | 300.00 |
-- | 2    | 李四 | NULL     | NULL   |  ← 有用户无订单
-- | 3    | 王五 | 103      | 800.00 |
-- | 4    | 赵六 | NULL     | NULL   |  ← 有用户无订单
-- | NULL | NULL | 104      | 150.00 |  ← 有订单无用户（匿名订单）
```

### 「⚠️ 常见坑」

- **坑 1：MySQL 中报语法错误** — 在 MySQL 中写 `FULL OUTER JOIN` 会直接报错。必须用 LEFT JOIN UNION RIGHT JOIN 替代。
- **坑 2：UNION ALL 导致重复行** — 如果用 `UNION ALL` 替代 `UNION`，匹配上的行会出现两次（LEFT JOIN 产生一次，RIGHT JOIN 产生一次）。FULL OUTER JOIN 语义是不重复的，必须用 UNION。

---

## 5. CROSS JOIN（交叉连接）

### 「为什么需要它」

> 💡 **为什么需要 CROSS JOIN？**

需要生成所有可能的组合——比如服装电商需要生成"所有颜色 × 所有尺码"的 SKU（库存单位）表。CROSS JOIN 会把左表的每一行和右表的每一行两两组合，生成 左表行数 × 右表行数 的结果。这种无条件的全组合就叫**笛卡尔积（Cartesian Product）**。

### 「怎么用」

```sql
SELECT ...
FROM 表A
CROSS JOIN 表B;
```

CROSS JOIN 不需要 ON 条件（也不应该有）。写 ON 条件的话 MySQL 会报错（除非你把 ON 改成 WHERE）。

### 「试一试」

```sql
-- 示例：生成所有颜色与尺码的组合（服装 SKU）
CREATE TABLE colors (color VARCHAR(10));
INSERT INTO colors VALUES ('红色'), ('蓝色'), ('黑色');

CREATE TABLE sizes (size VARCHAR(5));
INSERT INTO sizes VALUES ('S'), ('M'), ('L'), ('XL');

SELECT c.color, s.size, CONCAT(c.color, '-', s.size) AS sku  -- 生成 SKU 编号
FROM colors c
CROSS JOIN sizes s;
-- 输出（3 × 4 = 12 行）：
-- | color | size | sku      |
-- |-------|------|----------|
-- | 红色  | S    | 红色-S   |
-- | 红色  | M    | 红色-M   |
-- | 红色  | L    | 红色-L   |
-- | 红色  | XL   | 红色-XL  |
-- | 蓝色  | S    | 蓝色-S   |
-- | 蓝色  | M    | 蓝色-M   |
-- | 蓝色  | L    | 蓝色-L   |
-- | 蓝色  | XL   | 蓝色-XL  |
-- | 黑色  | S    | 黑色-S   |
-- | 黑色  | M    | 黑色-M   |
-- | 黑色  | L    | 黑色-L   |
-- | 黑色  | XL   | 黑色-XL  |
```

```sql
-- 另一种等价写法（隐式 CROSS JOIN）
SELECT c.color, s.size FROM colors c, sizes s;
-- 结果同上。逗号分隔 + 无条件 = CROSS JOIN
```

### 「⚠️ 常见坑」

- **坑 1：无意中产生笛卡尔积** — 多表查询时忘记写连接条件（如 `FROM a JOIN b` 不写 ON），结果会变成 CROSS JOIN。如果是百万级表，结果会爆炸。一定要在写完 JOIN 后立即写 ON。
- **坑 2：大表 CROSS JOIN 导致性能灾难** — 100 万行 × 100 万行 = 1 万亿行，足以把任何数据库打崩溃。通常情况下 CROSS JOIN 只用于小维度表的组合生成（如颜色、尺码），不应对大表使用。
- **坑 3：把 CROSS JOIN 用于替代 INNER JOIN** — 有人写 `FROM a CROSS JOIN b WHERE a.id = b.a_id`，这在逻辑上等价于 INNER JOIN，但大多数数据库优化器会将这种写法当作 JOIN 处理，所以实际性能相同。问题在于可读性差——后续维护者可能看不出你是无意忘写 ON 还是故意用 CROSS JOIN + WHERE。**建议用 INNER JOIN 显式声明**。

---

## 6. Self JOIN（自连接）

### 「为什么需要它」

> 💡 **为什么需要 Self JOIN？**

你想查询"每个员工和他的直属上级"，但员工和上级都在同一张 `employees` 表中（每行有一个 `manager_id` 字段指向同一表的另一行）。这时你需要把一张表当成两张表来用——拿员工表当"员工"，再拿同一张表当"上级"，让它们 JOIN 在一起。这就是自连接（Self JOIN）的核心思想。

自连接不是一种新的 JOIN 语法，而是对已有 JOIN 类型（通常是 INNER JOIN 或 LEFT JOIN）的一种特殊用法：表的两个"角色"通过别名区分。

其他经典场景：
- 员工表：员工 ↔ 上级
- 商品表：推荐商品 ↔ 原商品
- 地区表：子地区 ↔ 父地区（省、市、区三级联动）
- 社交网络：用户 ↔ 好友

### 「怎么用」

```sql
SELECT ...
FROM 表名 AS t1        -- t1 是第一个"角色"
JOIN 表名 AS t2        -- t2 是第二个"角色"（同一张表）
    ON t1.某列 = t2.某列;
```

关键在于必须给同一张表起不同的别名（alias），否则数据库无法区分你引用的是哪个"角色"的列。

### 「试一试」

```sql
-- 创建员工表（包含 manager_id，指向自己的上级）
CREATE TABLE employees (
    id INT PRIMARY KEY,
    name VARCHAR(20),
    manager_id INT  -- 上级的 id，指向本表的另一行
);

INSERT INTO employees VALUES
(1, '张总', NULL),    -- 老板，没有上级
(2, '李经理', 1),     -- 李经理的上级是张总
(3, '王组长', 2),     -- 王组长的上级是李经理
(4, '赵员工', 3),     -- 赵员工的上级是王组长
(5, '钱员工', 3);     -- 钱员工的上级是王组长
```

```sql
-- 示例1：查询每个员工及其直属上级姓名
SELECT
    e.id AS emp_id, 
    e.name AS employee,          -- e 扮演"员工"角色
    m.id AS manager_id, 
    m.name AS manager            -- m 扮演"上级"角色
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.id;  -- 自连接：员工的 manager_id = 上级的 id
-- 输出：
-- | emp_id | employee | manager_id | manager |
-- |--------|----------|------------|---------|
-- | 1      | 张总     | NULL       | NULL    |  ← 张总没有上级
-- | 2      | 李经理   | 1          | 张总    |
-- | 3      | 王组长   | 2          | 李经理  |
-- | 4      | 赵员工   | 3          | 王组长  |
-- | 5      | 钱员工   | 3          | 王组长  |
```

```sql
-- 示例2：查询组织层级——每个人的上级的上级
SELECT
    e.name AS employee,
    m.name AS manager,
    mm.name AS senior_manager  -- 上级的上级
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.id
LEFT JOIN employees mm ON m.manager_id = mm.id;
-- 输出：
-- | employee | manager | senior_manager |
-- |----------|---------|----------------|
-- | 张总     | NULL    | NULL           |
-- | 李经理   | 张总    | NULL           |  ← 李经理的上级（张总）没有上级
-- | 王组长   | 李经理  | 张总           |  ← 王组长 → 李经理 → 张总
-- | 赵员工   | 王组长  | 李经理         |
-- | 钱员工   | 王组长  | 李经理         |
```

```sql
-- 示例3：查找互为好友的用户关系
CREATE TABLE friendships (
    user_id INT,
    friend_id INT,
    PRIMARY KEY (user_id, friend_id)
);
INSERT INTO friendships VALUES (1, 2), (2, 1), (1, 3), (3, 1), (2, 3);

CREATE TABLE user_names (
    id INT PRIMARY KEY, 
    name VARCHAR(20)
);
INSERT INTO user_names VALUES (1, '小明'), (2, '小红'), (3, '小刚');

SELECT 
    u1.name AS user_name, 
    u2.name AS friend_name
FROM friendships f
JOIN user_names u1 ON f.user_id = u1.id
JOIN user_names u2 ON f.friend_id = u2.id;
-- 输出：
-- | user_name | friend_name |
-- |-----------|-------------|
-- | 小明      | 小红        |
-- | 小红      | 小明        |
-- | 小明      | 小刚        |
-- | 小刚      | 小明        |
-- | 小红      | 小刚        |
```

### 「⚠️ 常见坑」

- **坑 1：忘记给同一张表起不同别名** — 这是最常见的错误。如果写 `FROM employees JOIN employees ON ...`，数据库不知道你指的是哪边。必须起别名：`FROM employees AS e JOIN employees AS m`。
- **坑 2：用 INNER JOIN 导致"顶端"员工丢失** — 员工表的最上级（manager_id 是 NULL）在 INNER JOIN 自连接中会被过滤掉。如果需要保留所有员工（包括没有上级的），用 LEFT JOIN。
- **坑 3：多级自连接出现 NULL 蔓延** — 在"上上级"查询中，如果某一层找不到上级，后续层级也会是 NULL。记得用 COALESCE 或者在业务代码中处理这些 NULL 值。

---

### 进阶说明：JOIN 的查询优化思路

有经验的开发者在写 JOIN 查询时，关注的不仅是结果对不对，而是性能好不好。以下三条核心优化思路上帮助你拉开与初学者的差距：

1. **JOIN 的顺序**：数据库通常选择较小的表作为驱动表（第一个被扫描的表）。在多表 JOIN 时，如果知道哪个表的过滤条件最严格（结果行数最少），就把那个表写在 JOIN 链的最前面，帮助优化器做出更好的计划。

2. **索引**：JOIN 条件中的列（通常是外键）如果没有索引，数据库只能对每一行做全表扫描。给 `ON a.fk = b.id` 中的 `a.fk` 和 `b.id` 都加索引是 JOIN 优化的第一步。

3. **EXISTS vs IN vs JOIN**：当你只需要判断"是否存在匹配行"而不需要右表的具体列时，`WHERE EXISTS (SELECT 1 FROM b WHERE ...)` 通常比 JOIN 更快，因为数据库找到第一条匹配就停止扫描。

📖 **知识扩展**：MySQL 8.0 之后的 JOIN 算法有 Nested-Loop Join（嵌套循环连接）和 Hash Join（哈希连接）两种。Hash Join 从 MySQL 8.0.18 开始用于等值连接场景，性能显著优于传统 Nested-Loop。了解 EXPLAIN 命令的输出可以帮你识别数据库实际使用的 JOIN 算法。

---

## 「✅ 你已经学会了什么」

- [ ] 我能用 **INNER JOIN** 连接两个或多个表，只获取匹配的行
- [ ] 我能用 **LEFT JOIN** 保留左表全部行，不匹配时右表列显示 NULL
- [ ] 我能用 **RIGHT JOIN** 保留右表全部行，理解它与 LEFT JOIN 的对称关系
- [ ] 我能用 **FULL OUTER JOIN**（或 UNION 模拟）同时保留两个表的所有行
- [ ] 我能用 **CROSS JOIN** 生成两张表的笛卡尔积（所有组合）
- [ ] 我能用 **Self JOIN**（自连接）在同一张表内建立关系（如员工 ↔ 上级）
- [ ] 我理解六种 JOIN 的区别，能根据业务需求选择正确的 JOIN 类型
- [ ] 我知道 LEFT JOIN 中 WHERE 对右表列过滤会导致结果变成 INNER JOIN，知道正确做法是把条件移到 ON 中
- [ ] 我了解 JOIN 优化的基本思路（索引、驱动表选择、EXISTS 替代）

---

## 「📚 延伸阅读」

- 想深入了解：搜索 "MySQL 8 JOIN 官方文档" 和 "MySQL EXPLAIN 执行计划"
- 相关知识点：`11-SQL开窗函数.md`（开窗函数与聚合统计）、子查询与 CTE（Common Table Expression，公用表表达式）
- 实战方向：电商系统中的多表关联报表（用户 → 订单 → 商品 → 物流）、权限系统（用户 ↔ 角色 ↔ 权限）
- 进阶话题：Hash Join vs Nested-Loop Join 的内部原理、JOIN 优化器提示（Optimizer Hints）、分布式数据库中的 JOIN 策略
