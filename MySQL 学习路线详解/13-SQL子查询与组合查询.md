# SQL 子查询与组合查询（Subquery & Compound Query）

> 📌 **适用版本**：MySQL 8.0+（核心语法适用于所有关系型数据库）
> 📖 **前置要求**：建议先阅读基础查询相关文件（SELECT、WHERE、GROUP BY 等基本用法），以及多表连接（JOIN）相关文件

---

## 1. WHERE 子查询（Subquery in WHERE Clause）— 标量子查询 / 行子查询

### 「为什么需要它」

> 💡 **为什么需要 WHERE 子查询？**

假设你想查询「工资高于全公司平均工资的员工名单」。平均工资是一个动态值——你先要知道平均工资是多少，再去查谁高于它。如果分两步做：先 `SELECT AVG(salary) FROM employees` 得到 8000，再手动把 8000 写进 `WHERE salary > 8000`，不但麻烦，而且数据一变动就失效了。WHERE 子查询让你在一条 SQL 中完成这件事——把第二步的查询结果当作第一步的过滤条件，数据库自动帮你完成两步的衔接。

根据子查询返回的数据形态，可分为三类：

| 类型 | 返回值 | 常用运算符 |
|------|--------|-----------|
| 标量子查询（Scalar Subquery） | 单行单列（一个值） | `=`、`>`、`<`、`>=`、`<=`、`<>` |
| 行子查询（Row Subquery） | 单行多列 | `=`、`<>` |
| 列子查询（Column Subquery） | 多行单列 | `IN`、`NOT IN`、`ANY`、`ALL` |
| 表子查询（Table Subquery） | 多行多列 | `IN`、`EXISTS` |

### 「怎么用」

**标量子查询**是最常见的 WHERE 子查询形式，它返回一个具体的值：

```sql
-- 语法：WHERE 列名 运算符 (SELECT 聚合函数/列 FROM 表 WHERE ...)
SELECT name, salary
FROM employees
WHERE salary > (SELECT AVG(salary) FROM employees);
-- 子查询先算出平均工资，外层查询再用它做过滤条件
```

**列子查询**配合 `IN` 使用，适合"属于某个集合"的场景：

```sql
-- 查询在「技术部」或「市场部」的员工
SELECT name, dept_id
FROM employees
WHERE dept_id IN (SELECT id FROM departments WHERE name IN ('技术部', '市场部'));
```

**`ANY` / `ALL` 修饰符**用于将单个值与子查询返回的多行结果进行比较：

- `ANY`：只要大于结果集中的一个值就为真（等价于大于最小值）
- `ALL`：必须大于结果集中的所有值（等价于大于最大值）
- `SOME` 是 `ANY` 的同义词

```sql
-- 查询工资高于「所有市场部员工」的员工
SELECT name, salary FROM employees
WHERE salary > ALL (SELECT salary FROM employees WHERE dept_id = 2);
-- ALL 要求大于子查询返回的每一个值，即大于市场部的最高工资

-- 查询工资高于「任意一个市场部员工」的员工
SELECT name, salary FROM employees
WHERE salary > ANY (SELECT salary FROM employees WHERE dept_id = 2);
-- ANY 要求大于子查询中的任意一个值，即大于市场部的最低工资即可
```

**行子查询**同时比较多个列：

```sql
-- 查询和「张三」同部门且同职级的员工
SELECT name FROM employees
WHERE (dept_id, level) = (SELECT dept_id, level FROM employees WHERE name = '张三');
-- 子查询返回一行中的两列，外层 WHERE 同时用这两个值做等值匹配
```

### 「试一试」

```sql
-- 准备工作：创建部门和员工表
CREATE TABLE departments (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(30)
);

INSERT INTO departments (name) VALUES ('技术部'), ('市场部'), ('财务部');

CREATE TABLE employees (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(20) NOT NULL,
    dept_id INT,
    salary DECIMAL(10,2),
    level VARCHAR(10),
    FOREIGN KEY (dept_id) REFERENCES departments(id)
);

INSERT INTO employees (name, dept_id, salary, level) VALUES
    ('张三', 1, 15000.00, 'P2'),
    ('李四', 1, 28000.00, 'P4'),
    ('王五', 1, 22000.00, 'P3'),
    ('赵六', 1, 18000.00, 'P2'),
    ('孙七', 2, 12000.00, 'P1'),
    ('周八', 2, 16000.00, 'P2'),
    ('吴九', 3, 20000.00, 'P3'),
    ('郑十', 3, 25000.00, 'P4');

-- 例1：标量子查询 —— 查询工资高于公司平均工资的员工
SELECT name, salary
FROM employees
WHERE salary > (SELECT AVG(salary) FROM employees);
-- 子查询先计算出平均工资 (15000+28000+22000+18000+12000+16000+20000+25000)/8 = 19500
-- 输出：
-- +------+----------+
-- | name | salary   |
-- +------+----------+
-- | 李四 | 28000.00 |
-- | 王五 | 22000.00 |
-- | 吴九 | 20000.00 |
-- | 郑十 | 25000.00 |
-- +------+----------+

-- 例2：列子查询（IN）—— 查询在非技术部门工作的员工
SELECT e.name, d.name AS dept_name
FROM employees e
JOIN departments d ON e.dept_id = d.id
WHERE e.dept_id IN (
    SELECT id FROM departments WHERE name <> '技术部'
);
-- 子查询返回市场部(id=2)和财务部(id=3)
-- 输出：孙七 | 市场部 | 周八 | 市场部 | 吴九 | 财务部 | 郑十 | 财务部

-- 例3：ALL 修饰符 —— 查询工资高于所有 P2 级别员工的员工
SELECT name, salary, level
FROM employees
WHERE salary > ALL (
    SELECT salary FROM employees WHERE level = 'P2'
);
-- P2 级别员工工资为 15000、18000、16000，ALL 要求大于最大值 18000
-- 输出：李四(28000) | 王五(22000) | 吴九(20000) | 郑十(25000)

-- 例4：行子查询 —— 查询和张三同部门且同级别的员工
SELECT name, dept_id, level
FROM employees
WHERE (dept_id, level) = (
    SELECT dept_id, level FROM employees WHERE name = '张三'
);
-- 子查询返回 (1, 'P2')
-- 输出：张三 | 1 | P2 和 赵六 | 1 | P2
```

### 「⚠️ 常见坑」

- **坑 1：标量子查询返回多行导致语法错误** — `WHERE salary > (SELECT salary FROM employees WHERE dept_id = 1)` 如果技术部不止一人，子查询会返回多行，数据库报错 `Subquery returns more than 1 row`。标量子查询必须确保只返回一行，必要时加 `LIMIT 1` 或改用 `ANY`/`IN`。
- **坑 2：NOT IN 遇到 NULL 导致结果为空** — `WHERE dept_id NOT IN (SELECT dept_id FROM ...)` 如果子查询结果集中包含 NULL 值，整个 `NOT IN` 的结果将永远为空。因为任何值与 NULL 的比较结果都是 UNKNOWN，而 WHERE 只保留 TRUE 的行。应确保子查询列有 NOT NULL 约束，或使用 `NOT EXISTS` 替代。
- **坑 3：滥用子查询替代 JOIN 导致性能问题** — 有些场景下子查询和 JOIN 可以互相转换，但执行计划可能天差地别。在 MySQL 中，`WHERE ... IN (SELECT ...)` 在某些版本（5.5 之前）的执行效率极差。现代 MySQL（8.0+）优化器已大幅改善，但遇到性能问题时仍需用 EXPLAIN 对比两种写法。

### 进阶说明

**子查询 vs JOIN 的横向对比**：子查询的语义更直观——「查询 A 在 B 中的结果」，读起来和人脑的思维方式一致。但一条 SQL 的执行效率取决于优化器是否能把子查询转换为半连接（Semi-Join）或物化策略（Materialization），无法转换时可能退化为逐行相关执行，效率极差。写 SQL 时优先选择可读性更高的写法，再通过 EXPLAIN 实测来验证性能；如果子查询执行计划不理想，用 JOIN 改写试试。

---

## 2. FROM 子查询 — 派生表（Derived Table）

### 「为什么需要它」

> 💡 **为什么需要派生表？**

你拿到了各部门的薪资数据，现在想统计「平均工资最高」的部门和「平均工资最低」的部门来对比。这个需求需要先算出各部门平均工资（分组聚合），再对分组结果进一步排序和筛选。问题是——你没法在同一个 `SELECT` 中既做聚合运算又对聚合结果做二次过滤（因为 WHERE 在 GROUP BY 之前执行，而 HAVING 又不支持 ORDER BY 取极值）。派生表（Derived Table）就是解决办法：把第一次查询的结果当作一张临时表放在 FROM 子句中，外层再对这张"虚拟表"做二次查询。

派生表本质上是一个**出现在 FROM 子句中的子查询**，它必须有别名（Alias），否则数据库无法引用它。

### 「怎么用」

```sql
-- 语法：SELECT ... FROM (子查询) AS 别名 WHERE/ORDER BY ...
SELECT dept_name, avg_salary
FROM (
    -- 内层查询：计算每个部门的平均工资
    SELECT d.name AS dept_name, AVG(e.salary) AS avg_salary
    FROM employees e
    JOIN departments d ON e.dept_id = d.id
    GROUP BY d.name
) AS dept_avg               -- 派生表必须指定别名！
ORDER BY avg_salary DESC;
-- 外层对派生表的结果再做排序——这在单层查询中无法实现（因为 ORDER BY 在聚合之后）
```

派生表还可以与自身或其他表做 JOIN：

```sql
-- 派生表参与 JOIN：找到工资高于本部门平均工资的员工
SELECT e.name, e.salary, avg_tbl.avg_salary
FROM employees e
JOIN (
    SELECT dept_id, AVG(salary) AS avg_salary
    FROM employees
    GROUP BY dept_id
) AS avg_tbl ON e.dept_id = avg_tbl.dept_id
WHERE e.salary > avg_tbl.avg_salary;
```

### 「试一试」

```sql
-- 复用上节创建的 employees 和 departments 表

-- 例1：基础派生表 —— 查询部门平均工资，取最高和最低
SELECT dept_name, avg_salary, 
       CASE WHEN avg_salary = (SELECT MAX(avg_salary) FROM (
           SELECT dept_id, AVG(salary) AS avg_salary FROM employees GROUP BY dept_id
       ) tmp) THEN '最高' ELSE '' END AS 备注
FROM (
    SELECT d.name AS dept_name, AVG(e.salary) AS avg_salary
    FROM employees e
    JOIN departments d ON e.dept_id = d.id
    GROUP BY d.name
) AS dept_avg
ORDER BY avg_salary DESC;
-- 输出：（以实际计算结果为准）
-- +----------+------------+------+
-- | dept_name | avg_salary | 备注 |
-- +----------+------------+------+
-- | 技术部    | 20750.00   | 最高 |
-- | 财务部    | 22500.00   | （财务部2人平均更高，视实际数据）|
-- | 市场部    | 14000.00   |      |
-- +----------+------------+------+

-- 例2：派生表 + JOIN —— 找到工资高于本部门平均值的员工
SELECT e.name, e.salary, ROUND(d_avg.avg_sal, 2) AS 部门平均
FROM employees e
JOIN (
    SELECT dept_id, AVG(salary) AS avg_sal
    FROM employees
    GROUP BY dept_id
) AS d_avg ON e.dept_id = d_avg.dept_id
WHERE e.salary > d_avg.avg_sal;
-- 输出：每个部门中工资高于平均值的那部分员工

-- 例3：多层派生表 —— 先算部门平均，再从中找最高的
SELECT dept_name, avg_salary
FROM (
    SELECT d.name AS dept_name, AVG(e.salary) AS avg_salary
    FROM employees e
    JOIN departments d ON e.dept_id = d.id
    GROUP BY d.name
) AS dept_avg
WHERE avg_salary = (
    SELECT MAX(avg_salary) FROM (
        SELECT AVG(salary) AS avg_salary FROM employees GROUP BY dept_id
    ) AS inner_avg
);
-- 输出：平均工资最高的那个部门
```

### 「⚠️ 常见坑」

- **坑 1：忘记给派生表起别名** — `FROM (SELECT ...)` 缺少别名会直接报错 `Every derived table must have its own alias`。这是 MySQL 的硬性要求，每个派生表后面必须跟 `AS 别名`（AS 关键字可省略）。
- **坑 2：派生表数据被临时写入磁盘导致性能下降** — MySQL 早期版本（5.6 之前）总是将派生表物化到磁盘临时表，速度很慢。MySQL 5.7+ 开始支持派生表合并优化（Derived Table Merge），能将一些简单派生表展开到外层查询中执行以提升性能。但如果派生表过于复杂（含聚合、DISTINCT、LIMIT 等），仍可能触发磁盘临时表。
- **坑 3：用派生表替代所有中间计算** — 在 MySQL 8.0 之前，CTE（Common Table Expression，公共表表达式）尚未支持，派生表是唯一的"查询套查询"方式。现在有了 CTE（`WITH ... AS`），复杂多层查询的可读性远超嵌套派生表。遇到需要两三层嵌套的场景时，CTE 是更清晰的写法。

### 进阶说明

**派生表 vs CTE vs 临时表**：三者都能实现"多步查询的中间结果复用"：
- 派生表（Derived Table）属于即写即用，生命周期只存在于当前 SQL 语句内。
- CTE（`WITH ... AS`）也是语句级，但语法结构更扁平、支持递归，适用于需要引用多次或自引用的复杂查询。
- 临时表（`CREATE TEMPORARY TABLE`）在整个会话（Session）内可重复使用，适合需要多次引用且数据量较大的场景。需要显式 `DROP` 或会话结束时自动销毁。

选型建议：能在一条 SQL 完成的用派生表或 CTE；如果中间结果需要被多次引用，且数据量不大，用 CTE；如果数据量较大且需要多次复用（如在存储过程中），用临时表。

---

## 3. SELECT 子查询 — 标量子查询列

### 「为什么需要它」

> 💡 **为什么需要 SELECT 中的子查询？**

报表中经常出现"每行数据附带一个汇总值"的需求——比如列出所有员工的同时，每一行都要显示该员工所在部门的平均工资。这个"部门的平均工资"对于每一行员工来说都是一个从别处才算能得到的值。SELECT 子查询就是把你需要**逐行附加的计算值嵌在 SELECT 列列表中**，让数据库为每一行分别运行一次子查询。

### 「怎么用」

SELECT 子查询必须返回**标量值**（单行单列），因为它要占据输出结果集中的一个列位置：

```sql
SELECT 
    name,
    salary,
    (SELECT AVG(salary) FROM employees) AS 公司平均工资,
    salary - (SELECT AVG(salary) FROM employees) AS 与平均差额
FROM employees;
```

如果子查询不相关（不引用外层表的列），MySQL 会优化为只执行一次子查询，然后将结果缓存，不会逐行重新计算。可以把不相关的 SELECT 子查询看作一个"常量计算列"。

**相关子查询（Correlated Subquery）**在 SELECT 中也常见——子查询引用了外层查询的列，每处理一行外层数据就执行一次内层子查询：

```sql
SELECT 
    e.name,
    e.salary,
    (SELECT AVG(salary) FROM employees WHERE dept_id = e.dept_id) AS 部门平均工资
FROM employees e;
```

### 「试一试」

```sql
-- 复用 employees 和 departments 表

-- 例1：不相关 SELECT 子查询 —— 每行显示公司平均工资
SELECT 
    name,
    salary,
    (SELECT ROUND(AVG(salary), 2) FROM employees) AS 公司平均,
    salary - (SELECT AVG(salary) FROM employees) AS 差额
FROM employees
ORDER BY 差额 DESC;
-- 公司平均约为 19500
-- 输出：每行附带一个不变的公司平均工资值，以及与它的差额

-- 例2：相关 SELECT 子查询 —— 每行显示本部门平均工资
SELECT 
    e.name,
    e.salary,
    d.name AS 部门,
    (SELECT ROUND(AVG(salary), 2) 
     FROM employees 
     WHERE dept_id = e.dept_id) AS 部门平均  -- 引用了外层 e.dept_id
FROM employees e
JOIN departments d ON e.dept_id = d.id
ORDER BY d.name, e.salary;
-- 输出：每个员工的部门平均工资各不相同
-- 例：
-- +------+----------+--------+----------+
-- | name | salary   | 部门   | 部门平均 |
-- +------+----------+--------+----------+
-- | 张三 | 15000.00 | 技术部 | 20750.00 |
-- | 赵六 | 18000.00 | 技术部 | 20750.00 |
-- | 王五 | 22000.00 | 技术部 | 20750.00 |
-- | 李四 | 28000.00 | 技术部 | 20750.00 |
-- | 孙七 | 12000.00 | 市场部 | 14000.00 |
-- +------+----------+--------+----------+

-- 例3：SELECT 子查询 + 条件关联 —— 员工工资在本部门的排名
SELECT 
    name,
    salary,
    (SELECT COUNT(*) FROM employees e2 
     WHERE e2.dept_id = e1.dept_id AND e2.salary > e1.salary) + 1 AS 部门内排名
FROM employees e1
ORDER BY dept_id, 部门内排名;
-- 子查询统计同部门中工资比自己高的人数，+1 得到自己的排名
-- 输出：每个员工在本部门中按工资从高到低的排名
```

### 「⚠️ 常见坑」

- **坑 1：SELECT 子查询返回多行导致报错** — `SELECT (SELECT name FROM employees WHERE dept_id = 1) FROM ...` 如果技术部有多人，子查询返回多行，报错 `Subquery returns more than 1 row`。SELECT 子查询必须是标量的，必要时用聚合函数（`MAX`/`MIN`）或 `LIMIT 1`。
- **坑 2：相关子查询在大数据量下的性能灾难** — 相关子查询在外层查询的每一行上都要执行一次。如果外层返回 10000 行，内层就要执行 10000 次，时间复杂度是 O(n×m)。对于百万级的表，这可能导致查询超时。遇到这种场景，用派生表 + JOIN 往往快几个数量级。
- **坑 3：把 SELECT 子查询返回值作 NULL 比较时出错** — 如果子查询没有匹配行，它返回 NULL，不返回 0。`salary - NULL = NULL`，导致整行的计算结果为 NULL。如果期望"没匹配时视为 0"，应该用 `COALESCE((SELECT ...), 0)` 包裹。

---

## 4. EXISTS 子查询 — 相关子查询（Correlated Subquery）

### 「为什么需要它」

> 💡 **为什么需要 EXISTS？**

如果你需要查询「下过订单的客户」，用 `IN` 可以写成：`WHERE customer_id IN (SELECT customer_id FROM orders)`。这没问题。但如果 orders 表有几千万行，子查询先要把几千万个 customer_id 全部查出来，再让外层匹配——子查询的结果集完全加载到内存，内存压力巨大。

`EXISTS` 的解决思路完全不同：它**不关心子查询返回什么数据**，只问一个问题——「子查询有没有返回行？」。而且它逐行执行——拿到一个客户 ID，钻进 orders 表看有没有它的订单，有就直接返回该客户，不再继续扫描。`EXISTS` 在找到第一行匹配后就立即停止子查询，这称为**短路机制**。

### 「怎么用」

`EXISTS` 返回布尔值：子查询有结果返回 TRUE，否则返回 FALSE。其语法简洁：

```sql
SELECT 列名
FROM 外表
WHERE EXISTS (
    SELECT *           -- SELECT 后面写什么不重要，写 * 或写 1 都行
    FROM 内表
    WHERE 内表.外键 = 外表.主键   -- 关联条件，这就是"相关"的来源
);
```

`NOT EXISTS` 用于反向判断——查询在子表中没有关联记录的行：

```sql
-- 查询从未下过订单的客户
SELECT name FROM customers c
WHERE NOT EXISTS (
    SELECT * FROM orders o WHERE o.customer_id = c.id
);
```

`EXISTS` vs `IN` 的选择逻辑：

| 维度 | EXISTS | IN |
|------|--------|-----|
| 语义 | "是否存在匹配行" | "是否属于某个集合" |
| 子查询是否相关 | 通常是（引用外层列） | 通常否（独立子查询） |
| 遇到 NULL | 不受影响 | `NOT IN` + NULL 结果为空 |
| 外层表大、子表小 | 可能更快 | 可能更快 |
| 外层表小、子表大 | 通常更快 | 子查询结果集可能很大 |

### 「试一试」

```sql
-- 创建客户和订单表
CREATE TABLE customers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(20) NOT NULL
);

CREATE TABLE orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT,
    product VARCHAR(50),
    amount DECIMAL(10,2),
    order_date DATE,
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

INSERT INTO customers (name) VALUES ('张三'), ('李四'), ('王五'), ('赵六');
INSERT INTO orders (customer_id, product, amount, order_date) VALUES
    (1, '笔记本电脑', 5999.00, '2024-06-01'),
    (1, '鼠标', 99.00, '2024-06-10'),
    (2, '显示器', 1999.00, '2024-06-05'),
    (2, '机械键盘', 399.00, '2024-06-15'),
    (1, '耳机', 499.00, '2024-06-20');
-- 王五和赵六没有订单

-- 例1：EXISTS —— 查询有订单的客户
SELECT id, name
FROM customers c
WHERE EXISTS (
    SELECT * FROM orders o WHERE o.customer_id = c.id
);
-- EXISTS 逐行检查每个客户在 orders 中是否有匹配行
-- 输出：张三(id=1)、李四(id=2)

-- 例2：NOT EXISTS —— 查询没有订单的客户
SELECT id, name
FROM customers c
WHERE NOT EXISTS (
    SELECT * FROM orders o WHERE o.customer_id = c.id
);
-- 输出：王五(id=3)、赵六(id=4)

-- 例3：EXISTS 与 IN 对比 —— 查询下过单的客户（两种写法结果相同）
-- EXISTS 写法：
SELECT name FROM customers c
WHERE EXISTS (SELECT * FROM orders o WHERE o.customer_id = c.id);

-- IN 写法：
SELECT name FROM customers
WHERE id IN (SELECT DISTINCT customer_id FROM orders);
-- 两者返回相同结果，但在大数据量下性能可能不同
```

### 「⚠️ 常见坑」

- **坑 1：EXISTS 子查询中忘记关联条件** — `EXISTS (SELECT * FROM orders)` 永远返回 TRUE（只要 orders 表里有数据），导致所有客户都被选出，失去了过滤意义。关联条件（如 `WHERE o.customer_id = c.id`）是 EXISTS 子查询的灵魂，必须写。
- **坑 2：用 NOT IN 替代 NOT EXISTS 遇到 NULL 陷阱** — `NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL)` 需要额外处理 NULL。`NOT EXISTS` 天然不受 NULL 影响，因为它判断的是关联匹配，NULL 无法匹配任何值，直接跳过。
- **坑 3：EXISTS 替代所有 IN 场景** — `EXISTS` 不是万能药。如果子查询是一个很小的固定值集合（如 `IN (1, 2, 3)`），IN 更直观且更高效。`EXISTS` 适用于子查询需要关联外层列的场景，提前优化不要盲目替代。

---

## 5. UNION 与 UNION ALL — 组合查询

### 「为什么需要它」

> 💡 **为什么需要组合查询？**

你在做年终汇总报表，需要在一张表里同时展示「今年的销售数据」和「去年的销售数据」。这两份数据可能来自同一张表（不同的 WHERE 条件），也可能来自不同的表（销售表 + 归档表）。你能写两条 `SELECT`，但老板要的是**一份结果集**。UNION 就是数据库提供的"上下拼接"操作——把两个 `SELECT` 的结果集纵向堆叠在一起，作为一份结果返回。

`UNION` 和 `UNION ALL` 的核心区别简单明了：

- `UNION` — 合并两个结果集后**去重**（相当于隐含了一个 `DISTINCT`）
- `UNION ALL` — 直接合并结果集，**不去重**，保留所有行

### 「怎么用」

```sql
-- 语法：
SELECT 列1, 列2 FROM 表1 WHERE ...
UNION [ALL]
SELECT 列1, 列2 FROM 表2 WHERE ...
[ORDER BY 列名];   -- ORDER BY 只能放在最后，对整个合并结果排序
```

使用 UNION 的规则：
1. 所有 `SELECT` 的**列数必须相同**
2. 对应列的**数据类型必须兼容**（名字可以不同，输出以第一个 SELECT 的列名为准）
3. `ORDER BY` 只能写在最后，对合并后的整个结果集排序
4. 想要对单个 SELECT 的结果排序，用括号包裹并加 `LIMIT`

### 「试一试」

```sql
-- 创建两张相关的表：当年销售表和去年销售表
CREATE TABLE sales_2024 (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product VARCHAR(50),
    amount DECIMAL(10,2),
    sale_date DATE
);

CREATE TABLE sales_2023 (
    id INT PRIMARY KEY AUTO_INCREMENT,
    product VARCHAR(50),
    amount DECIMAL(10,2),
    sale_date DATE
);

INSERT INTO sales_2024 (product, amount, sale_date) VALUES
    ('机械键盘', 399.00, '2024-03-15'),
    ('无线鼠标', 149.00, '2024-05-20'),
    ('显示器', 1299.00, '2024-07-10');

INSERT INTO sales_2023 (product, amount, sale_date) VALUES
    ('机械键盘', 359.00, '2023-06-15'),
    ('耳机', 299.00, '2023-08-20'),
    ('无线鼠标', 129.00, '2023-09-10');

-- 例1：UNION ALL —— 合并两年数据，保留所有行（不去重）
SELECT product, amount, sale_date, '2024' AS year FROM sales_2024
UNION ALL
SELECT product, amount, sale_date, '2023' AS year FROM sales_2023
ORDER BY year, sale_date;
-- 输出：6 行，2024 的 3 行 + 2023 的 3 行
-- 即使两表有相同产品名，UNION ALL 也全部保留

-- 例2：UNION —— 合并并去重（同一张表中）
SELECT product FROM sales_2024
UNION
SELECT product FROM sales_2023
ORDER BY product;
-- 输出：（去重后）耳机、机械键盘、无线鼠标、显示器
-- 注意：机械键盘和无线鼠标在两表中都出现了，UNION 去重后只保留一份

-- 例3：来自同一张表的 UNION —— 两个不同条件的查询
SELECT name, salary, '高薪' AS category
FROM employees
WHERE salary > 20000
UNION ALL
SELECT name, salary, '普通' AS category
FROM employees
WHERE salary <= 20000
ORDER BY salary DESC;
-- 把员工分为"高薪"和"普通"两组，再纵向合并展示
```

### 「⚠️ 常见坑」

- **坑 1：不知道 UNION 会去重，误用 UNION 替代 UNION ALL** — 这可能是 UNION 最常见的性能陷阱。`UNION` 隐含 `DISTINCT` 操作，数据库需要用临时表对结果集排序去重，如果两个 SELECT 的结果本身不可能重复（如不同年份的数据），应使用 `UNION ALL` 来避免不必要的去重开销。
- **坑 2：列顺序不同导致数据错乱** — `SELECT name, salary FROM t1 UNION SELECT salary, name FROM t2` 不会报错（如果类型兼容），但会得到「姓名列里混入薪资、薪资列里混入姓名」的垃圾数据。UNION 按位置匹配，不按列名匹配。确保每个 SELECT 的列顺序、含义完全对应。
- **坑 3：单个 SELECT 中使用 ORDER BY** — `SELECT ... ORDER BY ... UNION SELECT ...` 直接报错。如果想独立排序某一条 SELECT，需要用括号括起来并加 LIMIT：`(SELECT ... ORDER BY ... LIMIT 99999999) UNION SELECT ...`。这不是优雅方案——通常应该用子查询先排好序，或者外层统一 ORDER BY。

### 进阶说明

**UNION vs JOIN 的对比**：
- JOIN 是将数据**横向拼接**（增加列数），两表通过关联条件连接，列数 = 表A列数 + 表B列数。
- UNION 是将数据**纵向堆叠**（增加行数），两个结果集上下拼接，列数不变，行数 = 结果集A行数 + 结果集B行数。

选型口诀：需要把几个"长得一样"的结果接在一起往下排，用 UNION；需要把一份数据附带另一份数据的细节信息，用 JOIN。

另外还要注意 `UNION ALL` 不保证行的顺序。即使你看到第一个 SELECT 的行都在上面，那也只是 MySQL 的当前实现行为，不是 SQL 标准承诺的。需要特定顺序必须写 `ORDER BY`。

---

## ✅ 你已经学会了什么

- [ ] 我能写出标量子查询（返回单值），并知道它必须在运算符右侧
- [ ] 我理解列子查询配合 IN、ANY、ALL 的用法和语义差异
- [ ] 我能在 WHERE 中使用行子查询同时匹配多个列
- [ ] 我能创建派生表（FROM 子查询），并知道必须指定别名
- [ ] 我能用派生表实现"对聚合结果再查询"的需求
- [ ] 我能在 SELECT 列中使用标量子查询附加汇总信息
- [ ] 我理解 SELECT 子查询中"相关"与"不相关"的区别及其性能影响
- [ ] 我能用 EXISTS / NOT EXISTS 判断关联记录是否存在
- [ ] 我理解 EXISTS 和 IN 的区别，知道如何根据场景选择
- [ ] 我知道 NOT IN 遇到 NULL 的陷阱，以及为什么应该优先用 NOT EXISTS
- [ ] 我能用 UNION ALL 纵向合并多个查询结果
- [ ] 我理解 UNION（去重）和 UNION ALL（不去重）的性能差异和选择准则
- [ ] 我知道 UNION 的列数和类型必须一致，且 ORDER BY 只能写在整个语句末尾
- [ ] 我能区分 UNION（纵向拼接）和 JOIN（横向拼接）的使用场景

---

## 📚 延伸阅读

- 想系统学习高性能子查询：搜索 "MySQL Semi-Join Optimization"（半连接优化）了解优化器如何自动改写 IN 子查询
- 想了解 CTE（公共表表达式）：搜索 "MySQL WITH RECURSIVE"，学习比派生表更清晰的复杂查询写法
- 想深入 EXISTS 原理：搜索 "MySQL EXISTS vs IN performance benchmark" 查看性能对比测试
- 相关知识点：窗口函数（Window Functions）可以在一个查询中实现很多原本需要子查询或派生表的操作
- 实战方向：在订单报表系统中，用 UNION ALL 合并不同状态的订单数据，生成统一的数据汇总视图
- 相关知识点：慢查询分析（参见本系列下一文件 `14-慢查询分析与优化.md`），用 EXPLAIN 检查子查询和 UNION 的执行计划
