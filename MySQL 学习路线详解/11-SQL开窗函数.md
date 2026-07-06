# SQL 开窗函数（Window Functions）

> 📌 **适用版本**：MySQL 8.0+ / PostgreSQL 10+ / SQL Server 2012+ / Oracle 12c+
> 📖 **前置要求**：建议先阅读 `02-数据库核心对象.md`，熟悉 SELECT、GROUP BY、ORDER BY 基本查询语法

---

## 开窗函数总览

在实际开发中，你经常需要同时查看"明细数据"和"汇总数据"。比如：列出每个员工的薪资，同时显示他所在部门的平均薪资——这一行是明细，另一行是汇总，两者在同一行展示。传统的 GROUP BY 做不到这一点，因为 GROUP BY 会把明细行折叠成一行汇总行。开窗函数（Window Function）的核心能力正是**在不折叠明细行的情况下，为每一行附加聚合或排名信息**，让你同时看到"树"和"森林"。

开窗函数在 SQL 中属于运算时间最靠后的阶段：`FROM → WHERE → GROUP BY → HAVING → SELECT（含开窗计算）→ ORDER BY → LIMIT`。理解这一执行顺序是避免常见错误的关。

开窗函数的通用语法为：
```sql
函数名() OVER (
    PARTITION BY 列名1, 列名2   -- 可选：按指定列分组计算
    ORDER BY 列名3              -- 可选：定义组内排序
)
```

- **PARTITION BY**：将数据分成若干"窗口"（分组），每个窗口内独立计算。省略时整张表视为一个窗口。
- **ORDER BY**：定义窗口内的排序方式，对排名函数是必须的，对聚合开窗则可选。
- 框架子句（Frame Clause）：使用 `ROWS BETWEEN` 或 `RANGE BETWEEN` 可以进一步限定窗口中参与计算的行范围，默认为从窗口起始到当前行。

📖 **知识扩展**：标准 SQL 中的开窗函数远比 MySQL 实现的多，包括专门用于统计的 CUME_DIST、PERCENT_RANK、NTILE 等。但在真实业务中，90% 的场景被 ROW_NUMBER、RANK、DENSE_RANK、LAG/LEAD 和聚合开窗这五种函数覆盖。本文聚焦实战高频用法。

---

## 1. ROW_NUMBER() 排名函数

### 「为什么需要它」

> 💡 **为什么需要 ROW_NUMBER()？**

假设你有一个订单表，需要给每个用户的最新 N 笔订单编上序号，以便只取前 3 笔。如果不用 ROW_NUMBER()，你只能用复杂的自连接加子查询来手工编号，代码长且容易出错。ROW_NUMBER() 可以轻松地为每一行分配一个从 1 开始的唯一整数序号，无论是否存在并列值，序号都不会重复（即使两行 ORDER BY 列的值相同，序号也必然不同）。

### 「怎么用」

ROW_NUMBER() 最简单的用法是按某列排序后编号：

```sql
ROW_NUMBER() OVER (ORDER BY 排序列)
```

配合 PARTITION BY 可以实现分组内独立编号（最常见的实际用法）：

```sql
ROW_NUMBER() OVER (PARTITION BY 分组列 ORDER BY 排序列)
```

真实场景示例——找到每个用户的最近 3 笔订单：

```sql
SELECT *
FROM (
    SELECT
        user_id,
        order_id,
        order_amount,
        order_date,
        ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY order_date DESC) AS rn
    FROM orders
) AS t
WHERE rn <= 3;
```

这里的逻辑是：先把每个用户的订单按日期倒序排列，给最新的第 1、次新的第 2……然后用外层 WHERE 过滤出前 3 行。这是电商系统中"我的最近订单"功能的经典实现方式。

### 「试一试」

以下示例基于一张员工薪资表：

```sql
-- 创建示例表
CREATE TABLE employee_salary (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(20),
    department VARCHAR(20),
    salary DECIMAL(10, 2)
);

INSERT INTO employee_salary (name, department, salary) VALUES
('张三', '技术部', 15000.00),
('李四', '技术部', 18000.00),
('王五', '技术部', 18000.00),
('赵六', '市场部', 12000.00),
('孙七', '市场部', 9000.00),
('周八', '市场部', 12000.00),
('吴九', '运营部', 11000.00),
('郑十', '运营部', 13000.00);
```

```sql
-- 示例1：全公司薪资排名（无分组）
SELECT
    name,
    department,
    salary,
    ROW_NUMBER() OVER (ORDER BY salary DESC) AS salary_rank
FROM employee_salary;
-- 输出：
-- | name | department | salary  | salary_rank |
-- |------|-----------|---------|-------------|
-- | 李四 | 技术部    | 18000   | 1           |
-- | 王五 | 技术部    | 18000   | 2           |  ← 薪资相同但序号不同！
-- | 张三 | 技术部    | 15000   | 3           |
-- | 郑十 | 运营部    | 13000   | 4           |
-- | 赵六 | 市场部    | 12000   | 5           |
-- | 周八 | 市场部    | 12000   | 6           |
-- | 吴九 | 运营部    | 11000   | 7           |
-- | 孙七 | 市场部    | 9000    | 8           |
```

```sql
-- 示例2：各部门内部薪资排名（有分组）
SELECT
    name,
    department,
    salary,
    ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) AS dept_rank
FROM employee_salary;
-- 输出：
-- | name | department | salary  | dept_rank |
-- |------|-----------|---------|-----------|
-- | 李四 | 技术部    | 18000   | 1         |
-- | 王五 | 技术部    | 18000   | 2         |
-- | 张三 | 技术部    | 15000   | 3         |
-- | 赵六 | 市场部    | 12000   | 1         |
-- | 周八 | 市场部    | 12000   | 2         |
-- | 孙七 | 市场部    | 9000    | 3         |
-- | 郑十 | 运营部    | 13000   | 1         |
-- | 吴九 | 运营部    | 11000   | 2         |
```

```sql
-- 示例3：取每个部门薪资最高的 2 个人
SELECT *
FROM (
    SELECT
        name,
        department,
        salary,
        ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) AS rn
    FROM employee_salary
) AS ranked
WHERE rn <= 2;
-- 输出：
-- | name | department | salary  | rn |
-- |------|-----------|---------|----|
-- | 李四 | 技术部    | 18000   | 1  |
-- | 王五 | 技术部    | 18000   | 2  |
-- | 赵六 | 市场部    | 12000   | 1  |
-- | 周八 | 市场部    | 12000   | 2  |
-- | 郑十 | 运营部    | 13000   | 1  |
-- | 吴九 | 运营部    | 11000   | 2  |
```

### 「⚠️ 常见坑」

- **坑 1：WHERE 和开窗函数的执行顺序混淆** — 初学者经常写出 `SELECT ROW_NUMBER() OVER (...) AS rn FROM t WHERE rn <= 3`，这是报错的。因为 WHERE 在 SELECT 之前执行，此时 rn 这个别名还不存在。正确做法：把开窗查询放到子查询里，外层用 WHERE 过滤。
- **坑 2：忽略 ORDER BY 导致结果不确定** — ROW_NUMBER() 的编号取决于 OVER 子句中的 ORDER BY。如果 ORDER BY 的列存在重复值，多次执行可能给出不同的编号（因为数据库不保证相同值之间的顺序）。如果需要稳定的排序，ORDER BY 后面要加一个唯一列做第二排序键。
- **坑 3：将 ROW_NUMBER 当作物理行号** — ROW_NUMBER() 返回的是查询结果集的行号，不是表中数据的物理存储行号。每次查询的结果集不同，序号也会变化。

---

## 2. RANK() 与 DENSE_RANK() 排名函数

### 「为什么需要它」

> 💡 **为什么需要 RANK() 和 DENSE_RANK()？**

ROW_NUMBER() 有个缺点：薪资同为 18000 的两个员工，一个被排到第 1，另一个被排到第 2——这在业务上不够合理，因为薪资一样的人应该并列同一名次。RANK() 和 DENSE_RANK() 正是为解决这种"并列排名"需求而生的。考试排名、竞赛排名、业绩排名这些真实场景中，并列是常态，用 ROW_NUMBER() 反而不对。

### 「怎么用」

三种排名函数的区别用一个例子就能说清——假设分数为 100、100、90、80 的 4 人排名：

| 分数 | ROW_NUMBER | RANK | DENSE_RANK |
|------|-----------|------|------------|
| 100  | 1         | 1    | 1          |
| 100  | 2         | 1    | 1          |
| 90   | 3         | 3    | 2          |
| 80   | 4         | 4    | 3          |

关键差异：
- **RANK()**：并列者同号，但下一个排名会跳跃——两个第 1 名之后直接是第 3 名（跳过第 2 名）。
- **DENSE_RANK()**：并列者同号，且排名连续不跳跃——两个第 1 名之后是第 2 名。
- **ROW_NUMBER()**：永远不会并列，即使值相同也分配不同序号。

语法与 ROW_NUMBER() 完全一致，仅函数名不同：

```sql
RANK() OVER (PARTITION BY 分组列 ORDER BY 排序列)
DENSE_RANK() OVER (PARTITION BY 分组列 ORDER BY 排序列)
```

### 「试一试」

```sql
-- 三种排名函数对比，基于前面创建的 employee_salary 表
SELECT
    name,
    department,
    salary,
    ROW_NUMBER() OVER (ORDER BY salary DESC) AS row_num,
    RANK() OVER (ORDER BY salary DESC) AS rank_num,
    DENSE_RANK() OVER (ORDER BY salary DESC) AS dense_rank_num
FROM employee_salary;
-- 输出：
-- | name | department | salary  | row_num | rank_num | dense_rank_num |
-- |------|-----------|---------|---------|----------|----------------|
-- | 李四 | 技术部    | 18000   | 1       | 1        | 1              |
-- | 王五 | 技术部    | 18000   | 2       | 1        | 1              | ← 并列第一
-- | 张三 | 技术部    | 15000   | 3       | 3        | 2              | ← RANK 跳到 3，DENSE_RANK 连续
-- | 郑十 | 运营部    | 13000   | 4       | 4        | 3              |
-- | 赵六 | 市场部    | 12000   | 5       | 5        | 4              | ← 赵六和周八并列
-- | 周八 | 市场部    | 12000   | 6       | 5        | 4              |
-- | 吴九 | 运营部    | 11000   | 7       | 7        | 5              |
-- | 孙七 | 市场部    | 9000    | 8       | 8        | 6              |
```

```sql
-- 分组排名：各部门内部排名
SELECT
    name,
    department,
    salary,
    RANK() OVER (PARTITION BY department ORDER BY salary DESC) AS dept_rank,
    DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) AS dept_dense_rank
FROM employee_salary;
-- 输出（技术部）：
-- | name | department | salary  | dept_rank | dept_dense_rank |
-- |------|-----------|---------|-----------|-----------------|
-- | 李四 | 技术部    | 18000   | 1         | 1               |
-- | 王五 | 技术部    | 18000   | 1         | 1               |
-- | 张三 | 技术部    | 15000   | 3         | 2               |
```

```sql
-- 实战场景：查询每个部门薪资排名前 2（考虑并列）
SELECT *
FROM (
    SELECT
        name,
        department,
        salary,
        DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) AS dr
    FROM employee_salary
) AS ranked
WHERE dr <= 2;
-- 如果技术部前两名薪资都是 18000，下面一名是 15000，
-- 使用 DENSE_RANK 可以确保两个 18000 的员工都入选（dr 都为 1），
-- 而接下来的 15000 的 dr 为 2，也会入选。
```

### 「⚠️ 常见坑」

- **坑 1：不知何时用哪个排名函数** — 产品需求说"取前 3 名"，有一个问题是：如果第 3 名有 5 个人并列怎么办？用 RANK() 会漏掉后面的人（因为跳过号），用 DENSE_RANK() 可能超过 3 个名次但人数多，用 ROW_NUMBER() 则不会并列。理解三种函数的排名规则后根据业务需求选择，而非随手写一个。
- **坑 2：RANK 的排名编号不是连续整数** — 写 `WHERE rank_num <= 3` 想取前 3 名时，如果存在并列，实际结果行数可能少于预期（因为第 2 名被跳过）。如果是要"取排名前 3 行"，应该用 DENSE_RANK 或 ROW_NUMBER。
- **坑 3：PARTITION BY 和 ORDER BY 位置写反** — 一些人习惯写 `OVER (ORDER BY salary DESC PARTITION BY department)`，这是语法错误。PARTITION BY 必须在 ORDER BY 前面。

---

## 3. SUM OVER() / AVG OVER() 聚合开窗

### 「为什么需要它」

> 💡 **为什么需要聚合开窗？**

老板想知道每个员工的薪资占部门总薪资的比例。用传统的 GROUP BY + JOIN 需要两步：先 GROUP BY department 算部门总薪资，再 JOIN 回原表。聚合开窗函数（SUM OVER / AVG OVER）让你在一个查询中同时得到明细和汇总——直接在 SELECT 中写出"每个人的薪资"和"他所在部门的薪资总和"，代码简洁且执行更快。

### 「怎么用」

聚合开窗就是把普通的聚合函数（SUM、AVG、COUNT、MAX、MIN）放到 OVER() 里用，使其从"分组聚合"变成"窗口聚合"：

```sql
-- 普通聚合（折叠明细）
SELECT department, AVG(salary) FROM employee_salary GROUP BY department;

-- 窗口聚合（保留明细）
SELECT name, department, salary,
       AVG(salary) OVER (PARTITION BY department) AS dept_avg
FROM employee_salary;
```

区别在于：GROUP BY 把 8 行折叠成 3 行（每个部门一行），窗口聚合保持 8 行不变，为每行附加一个部门平均值。

带 ORDER BY 的聚合开窗会产生**累计效果**（也叫 Running Total / 滚动聚合）。默认框架为 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`，即从窗口起始累加到当前行：

```sql
-- 累计薪资（按日期排序）
SELECT order_date, amount,
       SUM(amount) OVER (ORDER BY order_date) AS cumulative_total
FROM orders;
```

如果不需要累计效果，只想看每行和部门均值的差异，就不要加 ORDER BY，或显式指定框架 `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`。

### 「试一试」

```sql
-- 示例1：每行同时显示个人薪资、部门平均薪资、全公司平均薪资
SELECT
    name,
    department,
    salary,
    ROUND(AVG(salary) OVER (PARTITION BY department), 2) AS dept_avg,  -- 部门平均
    ROUND(AVG(salary) OVER (), 2) AS company_avg                       -- 全公司平均
FROM employee_salary;
-- 输出：
-- | name | department | salary  | dept_avg  | company_avg |
-- |------|-----------|---------|-----------|-------------|
-- | 张三 | 技术部    | 15000   | 17000.00  | 13375.00    |
-- | 李四 | 技术部    | 18000   | 17000.00  | 13375.00    |
-- | 王五 | 技术部    | 18000   | 17000.00  | 13375.00    |
-- | 赵六 | 市场部    | 12000   | 11000.00  | 13375.00    |
-- ...（其余行同理）
```

```sql
-- 示例2：计算薪资占部门总薪资的百分比
SELECT
    name,
    department,
    salary,
    SUM(salary) OVER (PARTITION BY department) AS dept_total,          -- 部门总薪资
    ROUND(salary / SUM(salary) OVER (PARTITION BY department) * 100, 2) AS pct
FROM employee_salary;
-- 输出：
-- | name | department | salary  | dept_total | pct    |
-- |------|-----------|---------|------------|--------|
-- | 张三 | 技术部    | 15000   | 51000.00   | 29.41  |  ← 15000 / 51000
-- | 李四 | 技术部    | 18000   | 51000.00   | 35.29  |
-- | 王五 | 技术部    | 18000   | 51000.00   | 35.29  |
-- ...（其余行同理）
```

```sql
-- 示例3：带排序的累计聚合——模拟余额变动
CREATE TABLE balance_log (
    id INT PRIMARY KEY AUTO_INCREMENT,
    change_date DATE,
    amount DECIMAL(10, 2)
);

INSERT INTO balance_log (change_date, amount) VALUES
('2024-01-01', 1000),
('2024-01-03', -200),
('2024-01-05', 500),
('2024-01-06', -100),
('2024-01-10', 300);

SELECT
    change_date,
    amount,
    SUM(amount) OVER (ORDER BY change_date) AS running_balance  -- 滚动余额
FROM balance_log;
-- 输出：
-- | change_date | amount | running_balance |
-- |-------------|--------|-----------------|
-- | 2024-01-01  | 1000   | 1000            |  ← 1000
-- | 2024-01-03  | -200   | 800             |  ← 1000 + (-200)
-- | 2024-01-05  | 500    | 1300            |  ← 800 + 500
-- | 2024-01-06  | -100   | 1200            |  ← 1300 + (-100)
-- | 2024-01-10  | 300    | 1500            |  ← 1200 + 300
```

### 「⚠️ 常见坑」

- **坑 1：ORDER BY 的隐性累计效果** — 很多人以为 `SUM(salary) OVER (PARTITION BY dept ORDER BY hire_date)` 会返回部门总薪资，但实际它返回的是"从部门第一个入职员工累加到当前员工的累计值"。这不是 bug，是默认框架规则。如果不想要累计效果，要么去掉 ORDER BY，要么显式写出完整框架：`ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`。
- **坑 2：RANGE 和 ROWS 框架的区别** — `RANGE BETWEEN` 按值范围计算（相同 ORDER BY 值的行看作一组），`ROWS BETWEEN` 按行号计算。在 ORDER BY 列存在重复值时两者结果不同。大多数业务场景建议默认为 `ROWS BETWEEN`，因为它按物理行号计算，结果更直观可控。
- **坑 3：聚合开窗不能替代 GROUP BY 做去重** — 窗口函数不会合并行。如果你的查询需要每行都独一无二（比如统计每个部门的唯一人数），聚合开窗后多个行仍然具有相同的值，可能影响后续逻辑。

---

## 4. LAG() / LEAD() 前后行取值

### 「为什么需要它」

> 💡 **为什么需要 LAG() 和 LEAD()？**

分析数据时，常见需求是"对比当前行和上一行"——比如计算股票每日涨跌额（今日收盘价 - 昨日收盘价）、用户连续登录天数、相邻两笔订单的间隔时间。不使用 LAG/LEAD 时，你需要用自连接把表和自己 JOIN 起来（`t1 JOIN t2 ON t1.id = t2.id - 1`），代码难写且依赖连续的物理 id。LAG() 和 LEAD() 直接在窗口内"看前面"或"看后面"指定行，是处理相邻行数据对比的最优雅方式。

- **LAG(列, N, 默认值)**：向上看 N 行（看之前的行），获得上一行的值。N 默认为 1。
- **LEAD(列, N, 默认值)**：向下看 N 行（看之后的行），获得下一行的值。N 默认为 1。

### 「怎么用」

基本语法：

```sql
LAG(列名, N, 默认值) OVER (PARTITION BY 分组列 ORDER BY 排序列)
LEAD(列名, N, 默认值) OVER (PARTITION BY 分组列 ORDER BY 排序列)
```

参数说明：
- **列名**：你要取哪一列的值
- **N**：向前/向后看多少行，默认为 1
- **默认值**：当不存在"前一行"或"后一行"时（即第一行的 LAG 或最后一行的 LEAD）返回什么，默认为 NULL

经典实战：计算用户连续登录天数。思路是——按用户分组、按日期排序，用 LAG 取上一次登录日期，日期差为 1 表示连续。

### 「试一试」

```sql
-- 创建股票价格表用于演示
CREATE TABLE stock_price (
    id INT PRIMARY KEY AUTO_INCREMENT,
    trade_date DATE,
    close_price DECIMAL(10, 2)
);

INSERT INTO stock_price (trade_date, close_price) VALUES
('2024-01-02', 100.00),
('2024-01-03', 102.50),
('2024-01-04', 101.00),
('2024-01-05', 103.00),
('2024-01-08', 105.00),
('2024-01-09', 104.50),
('2024-01-10', 107.00);
```

```sql
-- 示例1：计算每日涨跌额（当日收盘价 - 前一日收盘价）
SELECT
    trade_date,
    close_price,
    LAG(close_price, 1) OVER (ORDER BY trade_date) AS prev_close,  -- 取前一交易日的收盘价
    close_price - LAG(close_price, 1) OVER (ORDER BY trade_date) AS daily_change  -- 涨跌额
FROM stock_price;
-- 输出：
-- | trade_date | close_price | prev_close | daily_change |
-- |------------|-------------|------------|--------------|
-- | 2024-01-02 | 100.00      | NULL       | NULL         |  ← 第一行没有前一行
-- | 2024-01-03 | 102.50      | 100.00     | 2.50         |
-- | 2024-01-04 | 101.00      | 102.50     | -1.50        |
-- | 2024-01-05 | 103.00      | 101.00     | 2.00         |
-- | 2024-01-08 | 105.00      | 103.00     | 2.00         |
-- | 2024-01-09 | 104.50      | 105.00     | -0.50        |
-- | 2024-01-10 | 107.00      | 104.50     | 2.50         |
```

```sql
-- 示例2：LAG 带默认值——第一行不存在前一天时显示 0
SELECT
    trade_date,
    close_price,
    LAG(close_price, 1, close_price) OVER (ORDER BY trade_date) AS prev_close  -- 默认值设为当天收盘价
FROM stock_price;
-- 第一行的 prev_close 不再是 NULL，而是 100.00（用默认值填充）
```

```sql
-- 示例3：LEAD——查看明天的收盘价
SELECT
    trade_date,
    close_price,
    LEAD(close_price, 1) OVER (ORDER BY trade_date) AS next_close  -- 取下一交易日的收盘价
FROM stock_price;
-- 输出：
-- | trade_date | close_price | next_close |
-- |------------|-------------|------------|
-- | 2024-01-02 | 100.00      | 102.50     |
-- | 2024-01-03 | 102.50      | 101.00     |
-- ...（中间行同理）
-- | 2024-01-10 | 107.00      | NULL       |  ← 最后一行没有下一行
```

```sql
-- 示例4：分组 + LAG——按用户分组取上次登录日期
CREATE TABLE login_log (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    login_date DATE
);

INSERT INTO login_log (user_id, login_date) VALUES
(1, '2024-01-01'),
(1, '2024-01-02'),
(1, '2024-01-04'),  -- 注意：1月3日断开了
(2, '2024-01-01'),
(2, '2024-01-02'),
(2, '2024-01-03');

SELECT
    user_id,
    login_date,
    LAG(login_date, 1) OVER (PARTITION BY user_id ORDER BY login_date) AS prev_login,  -- 该用户的上次登录
    DATEDIFF(login_date, LAG(login_date, 1) OVER (PARTITION BY user_id ORDER BY login_date)) AS days_gap  -- 间隔天数
FROM login_log;
-- 输出：
-- | user_id | login_date | prev_login | days_gap |
-- |---------|------------|------------|----------|
-- | 1       | 2024-01-01 | NULL       | NULL     |  ← 用户 1 首次
-- | 1       | 2024-01-02 | 2024-01-01 | 1        |  ← 连续登录
-- | 1       | 2024-01-04 | 2024-01-02 | 2        |  ← 断开！间隔 2 天
-- | 2       | 2024-01-01 | NULL       | NULL     |
-- | 2       | 2024-01-02 | 2024-01-01 | 1        |
-- | 2       | 2024-01-03 | 2024-01-02 | 1        |
```

### 「⚠️ 常见坑」

- **坑 1：忘记 PARTITION BY 导致跨组取值** — 不加 PARTITION BY 时，LAG/LEAD 会在整个结果集中向前/向后看，可能把用户 A 的数据和用户 B 的数据混在一起。绝大多数业务场景需要按用户或按类别加 PARTITION BY。
- **坑 2：第一行/最后一行的 NULL 未处理** — LAG 在第一行返回 NULL，LEAD 在最后一行返回 NULL。如果不通过设置默认值或 COALESCE 处理，后续计算（如加减运算）会产生 NULL 结果。建议总是为 LAG/LEAD 的第三个参数设置业务上合理的默认值。
- **坑 3：将 LAG/LEAD 的结果直接用于 WHERE 条件** — 同样地，窗口函数的计算结果不能在 WHERE 中使用，必须嵌套子查询。

---

### 进阶说明：窗口框架（Frame Clause）

**窗口框架**用于在聚合开窗中精确控制计算范围，是开窗函数进阶用法的核心。框架在 `ORDER BY` 之后声明：

```sql
ROWS BETWEEN 下边界 AND 上边界
```

下边界常用值：
- `UNBOUNDED PRECEDING`：从窗口的第一行开始
- `N PRECEDING`：从当前行往前 N 行开始
- `CURRENT ROW`：从当前行开始

上边界常用值：
- `CURRENT ROW`：到当前行结束
- `N FOLLOWING`：到当前行往后 N 行结束
- `UNBOUNDED FOLLOWING`：到窗口的最后一行结束

```sql
-- 移动平均：取当前行及前后各 1 行的平均值（共 3 行）
SELECT
    trade_date,
    close_price,
    ROUND(AVG(close_price) OVER (ORDER BY trade_date ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING), 2) AS moving_avg_3
FROM stock_price;
-- 输出：
-- | trade_date | close_price | moving_avg_3 |
-- |------------|-------------|--------------|
-- | 2024-01-02 | 100.00      | 101.25       |  ← (100+102.50)/2，前面无行
-- | 2024-01-03 | 102.50      | 101.17       |  ← (100+102.50+101)/3
-- | 2024-01-04 | 101.00      | 102.17       |
-- | 2024-01-05 | 103.00      | 103.00       |
-- | 2024-01-08 | 105.00      | 104.17       |
-- | 2024-01-09 | 104.50      | 105.50       |
-- | 2024-01-10 | 107.00      | 105.75       |  ← (104.50+107)/2，后面无行
```

📖 **知识扩展**：除了 `ROWS` 框架，还有 `RANGE` 框架。`RANGE` 按值范围划窗口、`ROWS` 按行号划窗口。绝大多数业务场景（累计、移动平均、相邻对比）用 `ROWS` 就足够，`RANGE` 更多用于学术统计场景。另有函数 FIRST_VALUE（窗口内第一条）、LAST_VALUE（窗口内最后一条）、NTH_VALUE（窗口内第 N 条）可用于取指定位置的值，它们与 LAG/LEAD 形成互补。

---

## 「✅ 你已经学会了什么」

- [ ] 我能用 **ROW_NUMBER()** 给数据行分配唯一序号，理解它在有/无 PARTITION BY 时的行为差异
- [ ] 我能区分 **ROW_NUMBER、RANK、DENSE_RANK** 三种排名函数的并列规则，能在业务中选择正确的排名方式
- [ ] 我能用 **SUM OVER() / AVG OVER()** 在不折叠明细行的前提下为每行附加聚合信息
- [ ] 我理解聚合开窗中 ORDER BY 带来的**累计效果**，以及什么时候该避免它
- [ ] 我能用 **LAG() / LEAD()** 获取前一行的值和后一行的值，用它计算涨跌额、时间间隔等
- [ ] 我知道 LAG/LEAD 中**默认值参数**的作用，能处理首行/末行的 NULL 情况
- [ ] 我理解开窗函数的**执行顺序**（在 WHERE 之后、SELECT 阶段），知道为什么不能在 WHERE 中直接使用窗口函数的别名
- [ ] 我了解**窗口框架（Frame Clause）** 的 ROWS BETWEEN 用法，能写出移动平均查询

---

## 「📚 延伸阅读」

- 想深入了解：搜索 "MySQL 8.0 Window Functions 官方文档"
- 相关知识点：12-SQL多表连接查询.md（JOIN 与窗口函数结合使用的高级数据分析）
- 实战方向：在报表系统中用窗口函数生成排行榜、计算同比环比、检测连续事件序列
- 其他窗口函数：FIRST_VALUE、LAST_VALUE、NTH_VALUE、NTILE、PERCENT_RANK、CUME_DIST（在高级统计场景中使用）
