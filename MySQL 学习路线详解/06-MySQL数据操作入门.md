# MySQL 数据操作入门（MySQL Data Manipulation Basics）

> 📌 **适用版本**：MySQL 8.0+
> 📖 **前置要求**：`05-MySQL安装与基本操作.md`

---

## 1. CRUD 操作——INSERT / DELETE / UPDATE / SELECT 入门

### 「为什么需要它」

> 💡 **为什么需要 CRUD 操作？**

数据库的核心价值在于对数据的操作。CRUD 是 Create（增）、Read（查）、Update（改）、Delete（删）四个单词的缩写，覆盖了所有数据操作场景。每个与数据库交互的应用（从博客到电商系统）底层都是由这四种操作组成的。

想象一个用户注册登录的场景：注册 = INSERT（插入用户数据），登录 = SELECT（查询用户），修改昵称 = UPDATE（更新），注销账号 = DELETE（删除）。没有这四项基本能力，任何数据驱动应用都无法运行。

### 「怎么用」

#### 1.1 INSERT——插入数据

从最简单到完整写法：

```sql
-- 最简形式：插入一行，给所有列赋值（顺序和表结构一致）
INSERT INTO 表名 VALUES (值1, 值2, ...);

-- 指定列插入：只给部分列赋值，其余列使用默认值或 NULL
INSERT INTO 表名 (列1, 列2) VALUES (值1, 值2);

-- 批量插入：一次插入多行数据
INSERT INTO 表名 (列1, 列2) VALUES (值1, 值2), (值3, 值4);
```

#### 1.2 SELECT——查询数据

```sql
-- 查询所有列
SELECT * FROM 表名;

-- 查询指定列
SELECT 列1, 列2 FROM 表名;

-- 条件查询
SELECT * FROM 表名 WHERE 条件;

-- 排序查询
SELECT * FROM 表名 ORDER BY 列名 ASC;   -- 升序
SELECT * FROM 表名 ORDER BY 列名 DESC;  -- 降序

-- 限制返回条数
SELECT * FROM 表名 LIMIT 5;
```

#### 1.3 UPDATE——更新数据

```sql
-- 更新满足条件的行的指定列
UPDATE 表名 SET 列1 = 新值1, 列2 = 新值2 WHERE 条件;
```

⚠️ **必须加 WHERE 条件**，否则会更新表中所有行。

#### 1.4 DELETE——删除数据

```sql
-- 删除满足条件的行
DELETE FROM 表名 WHERE 条件;
```

⚠️ **必须加 WHERE 条件**，否则会删除表中所有数据。

### 「试一试」

```sql
-- 准备工作：创建测试数据库和表
CREATE DATABASE IF NOT EXISTS crud_demo CHARACTER SET utf8mb4;
USE crud_demo;

CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,     -- 主键，自增 ID
    username VARCHAR(50) NOT NULL,          -- 用户名，不能为空
    age INT,                                -- 年龄
    email VARCHAR(100)                      -- 邮箱
);

-- 【INSERT】插入数据
INSERT INTO users (username, age, email) VALUES ('Alice', 25, 'alice@example.com');
INSERT INTO users (username, age, email) VALUES ('Bob', 30, 'bob@example.com');
INSERT INTO users (username, age, email) VALUES ('Charlie', 22, 'charlie@example.com');
-- 输出：Query OK, 1 row affected（每次插入一条）

-- 批量插入
INSERT INTO users (username, age) VALUES ('David', 28), ('Eve', 26);
-- 输出：Query OK, 2 rows affected

-- 【SELECT】查询全部数据
SELECT * FROM users;
-- 输出：
-- +----+----------+------+---------------------+
-- | id | username | age  | email               |
-- +----+----------+------+---------------------+
-- |  1 | Alice    |   25 | alice@example.com   |
-- |  2 | Bob      |   30 | bob@example.com     |
-- |  3 | Charlie  |   22 | charlie@example.com |
-- |  4 | David    |   28 | NULL                |
-- |  5 | Eve      |   26 | NULL                |
-- +----+----------+------+---------------------+

-- 条件查询：年龄大于 25 的用户
SELECT username, age FROM users WHERE age > 25;
-- 输出：
-- +----------+------+
-- | username | age  |
-- +----------+------+
-- | Bob      |   30 |
-- | David    |   28 |
-- | Eve      |   26 |
-- +----------+------+

-- 排序查询：按年龄降序排列
SELECT username, age FROM users ORDER BY age DESC;
-- 输出：Bob(30), David(28), Eve(26), Alice(25), Charlie(22)

-- 限制条数：只取前 3 条
SELECT * FROM users LIMIT 3;
-- 输出：前 3 条记录

-- 【UPDATE】将 Alice 的年龄改为 26
UPDATE users SET age = 26 WHERE username = 'Alice';
-- 输出：Query OK, 1 row affected

SELECT * FROM users WHERE username = 'Alice';
-- 输出：Alice 的 age 已变为 26

-- 【DELETE】删除没有邮箱的用户
DELETE FROM users WHERE email IS NULL;
-- 输出：Query OK, 2 rows affected（David 和 Eve 被删除）

SELECT * FROM users;
-- 输出：只剩下 Alice, Bob, Charlie 三条记录

-- 清理
DROP DATABASE IF EXISTS crud_demo;
```

### 「⚠️ 常见坑」

- **坑 1：UPDATE 和 DELETE 忘记加 WHERE 条件** — 不加 WHERE 会更新或删除全部数据。务必先写好 WHERE 条件再执行，或者先用 SELECT 验证 WHERE 条件是否正确
- **坑 2：INSERT INTO 列顺序和值顺序不匹配** — 不指定列名时，VALUES 的值必须和表结构列的顺序完全一致，容易出错。建议始终显式指定列名
- **坑 3：字符串值忘记加引号导致语法错误** — 字符串必须用单引号或双引号包裹，数字不需要。写成 `WHERE username = Alice` 会报错，正确是 `WHERE username = 'Alice'`
- **坑 4：NULL 判断不能用等号** — `WHERE email = NULL` 永远返回 false。正确写法是 `WHERE email IS NULL` 或 `WHERE email IS NOT NULL`

### 进阶说明

- `INSERT INTO ... ON DUPLICATE KEY UPDATE`：插入时如果主键/唯一键冲突则执行更新，适合"有则更新、无则插入"的场景
- `SELECT DISTINCT`：去重查询，返回不重复的结果
- WHERE 子句支持逻辑运算符：`AND`、`OR`、`NOT`，如 `WHERE age > 20 AND age < 30`

---

## 2. 常用关键字和函数

### 「为什么需要它」

> 💡 **为什么需要常用关键字和函数？**

SQL 不仅仅是单表的简单查询。真实场景中，你需要跨多表查找、分组汇总、筛选聚合结果、模糊搜索等。SQL 的常用关键字（也称为子句 Clauses）和内置函数是实现这些高级查询的基础工具。

比如：产品经理要你统计每个分类的商品数量 → 需要 GROUP BY；要在搜索框支持模糊匹配 → 需要 LIKE；要生成月度报表 → 需要聚合函数。

### 「怎么用」

#### 2.1 聚合函数（Aggregate Functions）

| 函数 | 作用 | 示例 |
|------|------|------|
| COUNT() | 统计行数 | `SELECT COUNT(*) FROM orders` |
| SUM() | 求和 | `SELECT SUM(price) FROM orders` |
| AVG() | 求平均 | `SELECT AVG(score) FROM students` |
| MAX() | 求最大值 | `SELECT MAX(salary) FROM employees` |
| MIN() | 求最小值 | `SELECT MIN(age) FROM users` |

#### 2.2 GROUP BY 和 HAVING 关键字

```sql
-- 按某列分组，对每组做聚合计算
SELECT 列名, 聚合函数 FROM 表名 GROUP BY 列名;

-- HAVING：对分组后的结果做过滤（类似 WHERE，但 WHERE 在分组前筛选）
SELECT 列名, 聚合函数 FROM 表名 GROUP BY 列名 HAVING 条件;
```

**WHERE vs HAVING 关键区别**：
- `WHERE`：在数据分组 **之前** 过滤行，不能使用聚合函数
- `HAVING`：在数据分组 **之后** 过滤分组结果，可以使用聚合函数

#### 2.3 LIKE 关键字——模糊查询

```sql
SELECT * FROM 表名 WHERE 列名 LIKE '模式';
```

通配符：
- `%`：匹配零个或多个任意字符
- `_`：匹配单个任意字符

```sql
-- 匹配以 "张" 开头的名字
WHERE name LIKE '张%'

-- 匹配包含 "test" 的邮箱
WHERE email LIKE '%test%'

-- 匹配第二个字是 "伟" 的三字名
WHERE name LIKE '_伟_'
```

#### 2.4 BETWEEN 和 IN 关键字

```sql
-- BETWEEN：范围查询（闭区间）
SELECT * FROM users WHERE age BETWEEN 20 AND 30;

-- IN：匹配多个离散值
SELECT * FROM users WHERE city IN ('北京', '上海', '广州');
```

#### 2.5 JOIN 关键字——联表查询

连接（JOIN）用于把来自两个或多个表的数据按某种关系组合在一起查询。这是关系型数据库最核心的能力之一。

📖 **知识扩展**：JOIN 虽然通常放在数据库设计进阶教程中，但 INNER JOIN 和 LEFT JOIN 在实际开发中极其常用，是标准入门教程中不可遗漏的知识点。

```sql
-- INNER JOIN：只返回两表中匹配的行（交集）
SELECT * FROM 表A INNER JOIN 表B ON 表A.列 = 表B.列;

-- LEFT JOIN：返回左表所有行 + 右表匹配的行（不匹配的右表列填 NULL）
SELECT * FROM 表A LEFT JOIN 表B ON 表A.列 = 表B.列;

-- RIGHT JOIN：返回右表所有行 + 左表匹配的行
SELECT * FROM 表A RIGHT JOIN 表B ON 表A.列 = 表B.列;
```

选型指南：
- 只要两表都有对应数据就把它们拼在一起 → INNER JOIN
- 左表为主，右表可选（如用户和订单：所有用户都要列出，没订单也显示） → LEFT JOIN
- 日常开发中最常用的是 INNER JOIN 和 LEFT JOIN

#### 2.6 字符串函数

| 函数 | 作用 | 示例 |
|------|------|------|
| CONCAT(str1, str2, ...) | 拼接字符串 | `CONCAT('Hello', ' World')` → `Hello World` |
| LENGTH(str) | 字节长度 | `LENGTH('你好')` → 6（utf8mb4 下每个中文 3 字节） |
| CHAR_LENGTH(str) | 字符个数 | `CHAR_LENGTH('你好')` → 2 |
| UPPER(str) / LOWER(str) | 转大小写 | `UPPER('hello')` → `HELLO` |
| SUBSTRING(str, start, len) | 截取子串 | `SUBSTRING('hello', 2, 3)` → `ell` |
| TRIM(str) | 去除首尾空格 | `TRIM(' hello ')` → `hello` |
| REPLACE(str, old, new) | 替换 | `REPLACE('abca', 'a', 'x')` → `xbcx` |

#### 2.7 数值和日期函数

```sql
-- 常用数值函数
SELECT ROUND(3.14159, 2);    -- 3.14（四舍五入）
SELECT CEIL(3.2);            -- 4（向上取整）
SELECT FLOOR(3.9);           -- 3（向下取整）
SELECT ABS(-10);             -- 10（绝对值）

-- 常用日期函数
SELECT NOW();                -- 当前日期时间：2025-07-04 10:30:00
SELECT CURDATE();            -- 当前日期：2025-07-04
SELECT YEAR('2025-07-04');   -- 提取年份：2025
SELECT DATEDIFF('2025-07-10', '2025-07-04');  -- 日期差：6 天
```

### 「试一试」

```sql
-- 准备工作
CREATE DATABASE IF NOT EXISTS func_demo CHARACTER SET utf8mb4;
USE func_demo;

-- 创建订单表
CREATE TABLE orders (
    id INT PRIMARY KEY AUTO_INCREMENT,
    customer VARCHAR(50) NOT NULL,
    product VARCHAR(100) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    order_date DATE NOT NULL
);

INSERT INTO orders (customer, product, price, quantity, order_date) VALUES
    ('Alice', '笔记本电脑', 5999.00, 1, '2025-06-01'),
    ('Bob', '鼠标', 99.00, 2, '2025-06-05'),
    ('Alice', '键盘', 299.00, 1, '2025-06-10'),
    ('Charlie', '显示器', 1999.00, 1, '2025-06-15'),
    ('Bob', '耳机', 399.00, 1, '2025-06-20'),
    ('Alice', '鼠标垫', 29.00, 3, '2025-07-01'),
    ('David', '笔记本电脑', 5999.00, 1, '2025-07-02');

-- 【聚合函数 + GROUP BY】统计每个客户的消费总额
SELECT customer, SUM(price * quantity) AS total_spent FROM orders GROUP BY customer;
-- 输出：
-- +----------+-------------+
-- | customer | total_spent |
-- +----------+-------------+
-- | Alice    |     6385.00 |
-- | Bob      |      597.00 |
-- | Charlie  |     1999.00 |
-- | David    |     5999.00 |
-- +----------+-------------+

-- 【HAVING】筛选消费总额超过 1000 的客户
SELECT customer, SUM(price * quantity) AS total_spent
FROM orders
GROUP BY customer
HAVING total_spent > 1000;
-- 输出：Alice, Charlie, David

-- 【LIKE 模糊查询】查找产品名包含 "鼠" 的记录
SELECT product, price FROM orders WHERE product LIKE '%鼠%';
-- 输出：鼠标(99.00)、鼠标垫(29.00)

-- 【BETWEEN】查询 6 月份的订单
SELECT customer, product, order_date
FROM orders
WHERE order_date BETWEEN '2025-06-01' AND '2025-06-30';
-- 输出：6 月份的所有订单记录

-- 【IN】查询指定客户的订单
SELECT product, price FROM orders WHERE customer IN ('Alice', 'Bob');
-- 输出：Alice 和 Bob 的所有产品

-- 【字符串函数】拼接客户和产品信息
SELECT CONCAT(customer, ' 购买了 ', product) AS info FROM orders LIMIT 3;
-- 输出：
-- +-------------------------------------------+
-- | info                                      |
-- +-------------------------------------------+
-- | Alice 购买了 笔记本电脑                    |
-- | Bob 购买了 鼠标                            |
-- | Alice 购买了 键盘                          |
-- +-------------------------------------------+

-- 【日期函数】统计订单距今天数
SELECT product, order_date, DATEDIFF(CURDATE(), order_date) AS days_ago FROM orders;
-- 输出：每条记录显示多少天前的订单

-- 清理
DROP DATABASE IF EXISTS func_demo;
```

### 「⚠️ 常见坑」

- **坑 1：SELECT 中出现了不在 GROUP BY 中的非聚合列** — MySQL 8.0 默认启用 `ONLY_FULL_GROUP_BY` 模式，`SELECT 列A, COUNT(*) FROM t GROUP BY 列B` 中列A 不在 GROUP BY 中时会报错。解决办法：要么把列A 也加入 GROUP BY，要么改用 `ANY_VALUE(列A)`
- **坑 2：WHERE 中使用了聚合函数** — `SELECT * FROM orders WHERE COUNT(*) > 3` 是错的。聚合函数只能用在 HAVING 或 SELECT 中
- **坑 3：LIKE 模糊查询性能差** — 前缀通配符 `%keyword` 无法使用索引，大表中慎用。尽量使用 `keyword%` 这样能够利用索引前缀匹配
- **坑 4：JOIN 后忘记 ON 条件** — 不加 ON 或使用 `CROSS JOIN` 会产生笛卡尔积，两个表数据量相乘，可能造成性能灾难

### 进阶说明

- `EXISTS` 子句比 `IN` 在某些场景下性能更好（尤其是子查询结果集大时），可作为替代方案了解
- `UNION` 和 `UNION ALL`：将多个 SELECT 结果合并。UNION 自动去重，UNION ALL 不去重但更快
- `CASE WHEN`：SQL 中的条件判断，可以实现简单逻辑：`SELECT CASE WHEN score >= 60 THEN '及格' ELSE '不及格' END FROM students`

---

## 3. 约束——NOT NULL / UNIQUE / DEFAULT / CHECK

### 「为什么需要它」

> 💡 **为什么需要约束？**

约束（Constraints）是数据库层面的数据完整性保障机制。它们确保只有合法、有效的数据被写入数据库，防止脏数据污染系统。

比如：用户名不能为空（NOT NULL）、邮箱不能重复（UNIQUE）、未指定订单状态时默认"待支付"（DEFAULT）、年龄必须是正值（CHECK）。把约束逻辑放在数据库层面，比在应用代码中校验更可靠——无论数据从哪个通道进来（应用程序、直接 SQL、数据导入），约束都会生效。

### 「怎么用」

#### 3.1 NOT NULL——非空约束

确保某列必须包含值，不能留空（NULL）：

```sql
CREATE TABLE users (
    id INT,
    username VARCHAR(50) NOT NULL  -- username 必须填写
);
```

NULL 表示"未知"或"不存在"，和空字符串 `''` 是不同的概念。

#### 3.2 UNIQUE——唯一约束

保证某列或某几列的值在整个表中唯一：

```sql
-- 单列唯一
CREATE TABLE users (
    id INT,
    email VARCHAR(100) UNIQUE   -- 邮箱不能重复
);

-- 多列组合唯一（一个用户不能对同一商品多次收藏）
CREATE TABLE favorites (
    user_id INT,
    product_id INT,
    UNIQUE (user_id, product_id)  -- 组合唯一约束
);
```

#### 3.3 DEFAULT——默认值

插入数据时如果未指定该列的值，自动使用预设的默认值：

```sql
CREATE TABLE orders (
    id INT,
    status VARCHAR(20) DEFAULT 'pending',  -- 默认状态为 pending
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP  -- 默认当前时间
);
```

#### 3.4 CHECK——检查约束

限制列值必须满足某个条件（MySQL 8.0.16+ 正式支持）：

```sql
CREATE TABLE employees (
    id INT,
    name VARCHAR(50),
    age INT CHECK (age >= 18 AND age <= 65),     -- 年龄在 18~65
    salary DECIMAL(10,2) CHECK (salary > 0)       -- 工资必须大于 0
);
```

#### 3.5 PRIMARY KEY 和 FOREIGN KEY——主键和外键约束

📖 **知识扩展**：PRIMARY KEY（主键）和 FOREIGN KEY（外键）是关系型数据库最核心的约束类型，在标准 SQL 入门教程中与上述四种约束并列为必学内容。

```sql
-- 主键（PRIMARY KEY）：唯一标识表中每一行，自动包含 NOT NULL + UNIQUE
CREATE TABLE students (
    id INT PRIMARY KEY,          -- 简单主键
    name VARCHAR(50)
);

-- 外键（FOREIGN KEY）：建立表与表之间的关联，确保引用的数据存在
CREATE TABLE orders (
    id INT PRIMARY KEY,
    user_id INT,
    FOREIGN KEY (user_id) REFERENCES users(id)  -- user_id 必须在 users 表中存在
);
```

选型指南：主键 vs UNIQUE
| 维度 | PRIMARY KEY | UNIQUE |
|------|------------|--------|
| NULL | 不允许 | 允许（且多个 NULL 视为不等） |
| 数量 | 一个表只能有一个 | 一个表可以有多个 |
| 自动索引 | 聚簇索引（InnoDB） | 非聚簇索引 |

### 「试一试」

```sql
-- 准备工作
CREATE DATABASE IF NOT EXISTS constraint_demo CHARACTER SET utf8mb4;
USE constraint_demo;

-- 创建带多种约束的表
CREATE TABLE products (
    id INT PRIMARY KEY AUTO_INCREMENT,                    -- 主键约束，自增
    name VARCHAR(100) NOT NULL,                           -- 非空约束
    sku VARCHAR(50) UNIQUE,                               -- 唯一约束（商品编码）
    price DECIMAL(10,2) NOT NULL CHECK (price > 0),       -- 非空 + 检查约束（价格必须大于 0）
    stock INT DEFAULT 0,                                  -- 默认值约束（默认库存为 0）
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP         -- 默认当前时间
);

-- 正确插入：所有约束都满足
INSERT INTO products (name, sku, price, stock) VALUES ('机械键盘', 'KB-001', 299.00, 50);
-- 输出：Query OK, 1 row affected

-- 尝试插入 NULL 到 NOT NULL 列
INSERT INTO products (name, price) VALUES (NULL, 199.00);
-- 错误：Column 'name' cannot be null

-- 尝试插入负数价格（CHECK 约束）
INSERT INTO products (name, sku, price) VALUES ('鼠标', 'MS-001', -10.00);
-- 错误：Check constraint 'products_chk_1' is violated

-- 尝试插入重复 SKU（UNIQUE 约束）
INSERT INTO products (name, sku, price) VALUES ('另一款键盘', 'KB-001', 399.00);
-- 错误：Duplicate entry 'KB-001' for key 'products.sku'

-- 使用默认值：不指定 stock 和 created_at
INSERT INTO products (name, sku, price) VALUES ('耳机', 'HP-001', 599.00);
-- 输出：Query OK, 1 row affected

-- 查看 DEFAULT 效果
SELECT id, name, stock, created_at FROM products WHERE sku = 'HP-001';
-- 输出：stock 为 0，created_at 为当前时间

-- 验证当前数据
SELECT * FROM products;
-- 输出：
-- +----+--------------+--------+--------+-------+---------------------+
-- | id | name         | sku    | price  | stock | created_at          |
-- +----+--------------+--------+--------+-------+---------------------+
-- |  1 | 机械键盘     | KB-001 | 299.00 |    50 | 2025-07-04 xx:xx:xx |
-- |  2 | 耳机         | HP-001 | 599.00 |     0 | 2025-07-04 xx:xx:xx |
-- +----+--------------+--------+--------+-------+---------------------+

-- 清理
DROP DATABASE IF EXISTS constraint_demo;
```

### 「⚠️ 常见坑」

- **坑 1：NULL 和空字符串混用** — `NULL` 表示"没有值"，`''` 是"值为空字符串"，两者在比较、聚合中行为不同。建议有意义的字段都加 NOT NULL，用 DEFAULT 代替 NULL
- **坑 2：UNIQUE 约束对 NULL 的特殊处理** — 多个 NULL 值不会违反 UNIQUE 约束（NULL 被认为互不相等）。如果需要"有值则唯一"可接受多个 NULL，UNIQUE 没问题；如果需要"有值则唯一且不能为空"，应组合使用 UNIQUE + NOT NULL
- **坑 3：CHECK 约束在旧版 MySQL 中的兼容性** — MySQL 8.0.16 之前的版本虽然接受 CHECK 语法但不实际执行检查（静默忽略）。检查你的 MySQL 版本是否 >= 8.0.16
- **坑 4：外键约束可能导致删除和更新操作失败** — 如果外键引用了某个用户的 ID，你就不能直接删除那个用户（除非先删除关联订单或设置级联操作）

### 进阶说明

- 外键支持级联操作：`ON DELETE CASCADE`（父记录删除时自动删除子记录）、`ON UPDATE CASCADE`（父键更新时自动更新外键）
- 可以通过 `ALTER TABLE` 为已有表添加约束，但需确保现有数据满足约束条件
- 约束对性能有轻微影响（需要校验），但相比数据错误造成的损失可以忽略

---

## 4. MySQL 客户端操作

### 「为什么需要它」

> 💡 **为什么需要了解 MySQL 客户端操作？**

在实际工作中，你不仅要写 SQL 语句，还需要知道如何高效使用 MySQL 客户端工具。常见的场景包括：导入导出数据、查看执行计划排查慢查询、配置客户端连接等。掌握客户端操作能显著提升工作效率。

### 「怎么用」

#### 4.1 导入和导出数据

**导出数据（备份/迁移）**：

```bash
# 导出整个数据库
mysqldump -u root -p 数据库名 > backup.sql

# 只导出表结构（不导出数据）
mysqldump -u root -p --no-data 数据库名 > schema.sql

# 只导出数据（不导出建表语句）
mysqldump -u root -p --no-create-info 数据库名 > data.sql

# 导出指定表
mysqldump -u root -p 数据库名 表名1 表名2 > tables.sql
```

**导入数据**：

```bash
# 从 SQL 文件导入
mysql -u root -p 数据库名 < backup.sql

# 或在 MySQL 命令行内执行
source /path/to/backup.sql;
```

#### 4.2 查看数据库和表信息

```sql
-- 查看当前所有数据库
SHOW DATABASES;

-- 查看当前库中的所有表
SHOW TABLES;

-- 查看表结构
DESC 表名;
-- 或
SHOW COLUMNS FROM 表名;

-- 查看建表语句（包含完整约束、索引、引擎等信息）
SHOW CREATE TABLE 表名;
```

#### 4.3 查看执行计划——EXPLAIN

当查询变慢时，需要用 EXPLAIN 分析查询是如何执行的：

```sql
EXPLAIN SELECT * FROM orders WHERE customer = 'Alice';
```

输出中各字段含义（重点关注的）：
- `type`：连接类型，从好到差依次是 system > const > eq_ref > ref > range > index > ALL。出现 ALL（全表扫描）通常需要优化
- `rows`：预估扫描的行数，越大越慢
- `key`：实际使用的索引，NULL 说明没有用索引
- `Extra`：额外信息，`Using filesort` 或 `Using temporary` 通常暗示需要优化

#### 4.4 客户端常用快捷键和技巧

在 MySQL 命令行中（mysql CLI）：

| 操作 | 方式 |
|------|------|
| 清屏 | `Ctrl + L`（Windows/Linux） |
| 查看历史 | 上下箭头键 |
| 退出 | `exit` 或 `\q` |
| 取消当前输入 | `\c` |
| 查看帮助 | `help` 或 `\h` |
| 查看当前状态 | `\s` |
| 切换输出格式 | `\G`（垂直格式输出，适合列多的情况） |

#### 4.5 配置文件优化

MySQL 的主要配置文件：

| 系统 | 文件位置 |
|------|----------|
| Windows | `C:\ProgramData\MySQL\MySQL Server 8.0\my.ini` |
| Linux | `/etc/mysql/my.cnf` 或 `/etc/my.cnf` |
| macOS (Homebrew) | `/usr/local/etc/my.cnf` |

常见新手配置项：
```ini
[client]
default-character-set=utf8mb4       # 客户端默认字符集

[mysql]
default-character-set=utf8mb4       # 命令行默认字符集
prompt="mysql(\\u@\\h) [\\d]> "     # 自定义提示符（显示用户名、主机、当前数据库）

[mysqld]
character-set-server=utf8mb4        # 服务端字符集
collation-server=utf8mb4_unicode_ci # 排序规则
```

### 「试一试」

```sql
-- 【在终端执行】导出前先连入 MySQL 创建一个测试库
CREATE DATABASE IF NOT EXISTS export_demo CHARACTER SET utf8mb4;
USE export_demo;

CREATE TABLE demo (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50)
);

INSERT INTO demo (name) VALUES ('测试数据1'), ('测试数据2');

-- 【退出 MySQL 到终端，执行导出命令】
-- mysqldump -u root -p export_demo > demo_backup.sql

-- 【删除数据库，测试导入恢复】
-- DROP DATABASE export_demo;

-- 【重新导入】
-- mysql -u root -p < demo_backup.sql

-- 【验证恢复结果】重新连入数据库
-- USE export_demo;
-- SELECT * FROM demo;  -- 输出：两条测试数据

-- 清理
DROP DATABASE IF EXISTS export_demo;
```

在 MySQL 命令行中执行 EXPLAIN：

```sql
-- 准备测试数据后分析查询
EXPLAIN SELECT * FROM orders WHERE customer = 'Alice';
-- 输出（关键列）：
-- +----+-------------+--------+------+---------------+------+---------+------+------+-------------+
-- | id | select_type | table  | type | possible_keys | key  | key_len | ref  | rows | Extra       |
-- +----+-------------+--------+------+---------------+------+---------+------+------+-------------+

-- 使用垂直格式（列过多时更易读）
EXPLAIN SELECT * FROM orders WHERE customer = 'Alice'\G
-- 输出：以键值对形式展示每个字段
```

### 「⚠️ 常见坑」

- **坑 1：mysqldump 导出时不加字符集参数导致乱码** — 导出含中文数据时，务必加 `--default-character-set=utf8mb4` 参数
- **坑 2：生产环境直接导入大 SQL 文件导致锁表** — 导入时会逐条执行 SQL，大文件可能运行很久。可考虑使用 `source` 命令配合事务，或分批导入
- **坑 3：忘记备份直接做危险操作** — 在进行 DROP、TRUNCATE、大规模 UPDATE/DELETE 前，务必先用 mysqldump 或图形化工具备份
- **坑 4：EXPLAIN 输出看不懂就盲目优化** — 先理解 type 列的含义（从 system 到 ALL 依次变差），重点消除 ALL 和 index 类型的查询

### 进阶说明

- `mysqldump --single-transaction` 参数可以在导出时不锁表（对 InnoDB 引擎）
- MySQL Workbench 和 DBeaver 等图形化工具提供可视化的数据导入导出和 EXPLAIN 分析，适合初学者
- `mysql_config_editor` 可以安全保存密码，避免每次输入（`mysql_config_editor set --login-path=local --host=localhost --user=root --password`）

---

## ✅ 你已经学会了什么

- [ ] 我能用 INSERT 向表中插入数据（单行和批量）
- [ ] 我能用 SELECT 查询数据，并配合 WHERE、ORDER BY、LIMIT 条件
- [ ] 我能用 UPDATE 修改数据，并理解必须加 WHERE 的重要性
- [ ] 我能用 DELETE 删除数据，并理解必须加 WHERE 的重要性
- [ ] 我理解 NULL 的判断必须用 IS NULL/IS NOT NULL 而非等号
- [ ] 我能使用 COUNT、SUM、AVG、MAX、MIN 聚合函数进行数据统计
- [ ] 我能使用 GROUP BY 对数据分组，配合 HAVING 对分组结果做过滤
- [ ] 我理解 WHERE 和 HAVING 的区别和使用场景
- [ ] 我能用 LIKE 进行模糊查询（% 和 _ 通配符）
- [ ] 我能使用 BETWEEN 和 IN 进行范围查询和多值匹配
- [ ] 我理解 INNER JOIN 和 LEFT JOIN 的区别，并能写简单的联表查询
- [ ] 我掌握 CONCAT、SUBSTRING、TRIM 等常用字符串函数
- [ ] 我能使用 NOW、CURDATE、DATEDIFF 等日期函数
- [ ] 我理解 NOT NULL 约束的作用和 NULL 与空字符串的区别
- [ ] 我能创建 UNIQUE 约束防止数据重复
- [ ] 我能使用 DEFAULT 为列设置默认值
- [ ] 我能使用 CHECK 约束限制列的取值范围
- [ ] 我理解 PRIMARY KEY 和 FOREIGN KEY 的作用
- [ ] 我知道主键（PRIMARY KEY）和唯一键（UNIQUE）的区别
- [ ] 我能使用 mysqldump 导出和导入数据
- [ ] 我能用 SHOW TABLES、DESC、SHOW CREATE TABLE 查看数据库元信息
- [ ] 我能使用 EXPLAIN 分析查询执行计划，识别慢查询
- [ ] 我了解 MySQL 客户端的基本配置和常用快捷键

---

## 📚 延伸阅读

- 想深入了解：搜索 "MySQL 8.0 Reference Manual - SQL Statements"
- 相关知识点：
  - 数据库表设计与范式（见后续文件）
  - 索引与查询优化（见后续文件）
  - 事务与锁（见后续文件）
- 实战方向：为个人博客系统设计用户表和文章表，并用 CRUD 操作实现基本功能
- 工具推荐：安装 MySQL Workbench 或 DBeaver，可视化练习 SQL 语句和 EXPLAIN 分析
