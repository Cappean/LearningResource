# SQL 语言概述与分类（SQL Language Overview and Classification）

> 📌 **适用版本**：通用（所有关系型数据库的 SQL 基础，示例以 MySQL 8.0+ 为主）
> 📖 **前置要求**：建议先阅读 01-数据库基础概念.md，了解数据库、表、字段、记录等基础概念

---

## 1. SQL 的定义与作用（What is SQL and Why）

### 「为什么需要它」

> 💡 **为什么需要 SQL？**

假设你要在一家公司的客户管理系统中找出 "过去 3 个月消费超过 5000 元的所有北京客户"。如果没有 SQL，你会怎么做？可能要去翻 Excel 表、看日志文件、甚至看纸质单据。而有了 SQL，一行语句就能完成这个任务。SQL 的价值在于让你用最简洁的方式向数据库描述 "我要什么"，而不是 "怎么去拿"——数据库引擎会自动选择最优的执行方式。

### 「怎么用」

**SQL** 全称 **Structured Query Language**（结构化查询语言），是关系型数据库的标准语言。它由 IBM 在 1970 年代开发，1986 年成为 ANSI（美国国家标准协会）和 ISO（国际标准化组织）标准。

SQL 的核心特征：
- **声明式语言**（Declarative）：你告诉数据库 "要什么结果"，不需要写 "怎么循环遍历、怎么比较、怎么合并"——这些由数据库优化器（Optimizer）自动完成
- **非过程化**（Non-procedural）：不需要定义变量、循环、条件分支等过程控制（虽然现代 SQL 也有一些过程化扩展）
- **通用性**：几乎所有关系型数据库（MySQL、PostgreSQL、Oracle、SQL Server、SQLite）都支持 SQL，掌握了 SQL 就等于掌握了操作所有主流关系型数据库的能力
- **集合操作**：SQL 操作的对象是 "集合"（一组行），而非逐行处理。一条 `UPDATE` 可以同时修改上千条记录

SQL 在开发流程中的位置：

```
用户界面（浏览器/App）
       ↓
后端应用（Python/Java/Go）
       ↓
  SQL 语句  ← 你在这里
       ↓
数据库引擎（MySQL/PostgreSQL等）
       ↓
磁盘存储
```

每个后端开发者每周都会写大量 SQL。即使使用了 ORM（Object-Relational Mapping，对象关系映射）框架，理解底层 SQL 也是调试性能问题、优化慢查询的必备技能。

### 「试一试」

```sql
-- 场景：找出过去 3 个月消费超过 5000 元的北京客户
-- 只需要描述"我要什么"，不需要关心数据库怎么找

SELECT customer_name, city, SUM(amount) AS total_spent
FROM orders
WHERE city = '北京'
  AND order_date >= '2024-04-01'   -- 过去 3 个月
GROUP BY customer_name, city
HAVING total_spent > 5000
ORDER BY total_spent DESC;

-- 这条 SQL 做了什么：
-- 1. 从 orders 表中选数据
-- 2. 只保留北京的、最近 3 个月的订单
-- 3. 按客户分组计算总消费
-- 4. 只展示总消费 > 5000 的
-- 5. 按消费金额从高到低排序
-- 这一切数据库引擎自动完成，不需要你写循环和判断
```

```sql
-- SQL 的集合操作特性：一条 UPDATE 同时修改多条记录
-- 将所有"待发货"状态的订单批量更新为"已发货"
UPDATE orders
SET status = '已发货'
WHERE status = '待发货';
-- 输出：Query OK, 156 rows affected
-- 一行 SQL 就能批量修改 156 条记录，这就是集合操作的力量
```

### 「⚠️ 常见坑」

- **坑 1：把 SQL 当成编程语言来学** — SQL 不是 Python 也不是 Java。它有自己独特的思维方式（集合操作、声明式描述）。把编程语言的循环思维带进来会让你写出的 SQL 又慢又难懂。正确做法：用 "我要哪些数据、满足什么条件" 的思维来写。
- **坑 2：只依赖 ORM，不学 SQL** — ORM（如 Python 的 SQLAlchemy、Java 的 Hibernate）在简单场景下确实方便，但遇到复杂报表查询、性能优化时，ORM 生成的 SQL 往往效率低下。必须能看懂和手写 SQL。
- **坑 3：在 SQL 中拼接用户输入** — 这种写法 `"SELECT * FROM users WHERE name = '" + userName + "'"` 是 SQL 注入漏洞的根源。攻击者输入 `' OR '1'='1` 就能绕过认证。永远用参数化查询（Prepared Statement）。

---

## 2. DDL —— 数据定义语言（Data Definition Language）

### 「为什么需要它」

> 💡 **为什么需要 DDL？**

数据库不能凭空想象出你的需求。表有哪些列？每列存什么类型的数据？哪些列不能为空？这些"建筑蓝图"必须先画好，才能往里填材料。DDL 就是用来画这张蓝图的——它定义一切和数据存储结构相关的东西：建表、改表、删表。没有 DDL，数据库连一格数据都不知道该放哪里。

### 「怎么用」

DDL 的三大核心操作：

| 操作 | 关键词 | 做什么 |
|------|--------|--------|
| 创建 | CREATE | 新建数据库、表、索引等对象 |
| 修改 | ALTER | 修改已有对象的结构（加列、改类型等） |
| 删除 | DROP | 彻底删除对象（连结构带数据全清） |

还有一个相对少用的操作：
| 清空 | TRUNCATE | 删除表内所有数据但保留表结构 |

DDL 命令一旦执行就**自动提交**（隐式提交），无法回滚。这意味着 `DROP TABLE` 执行后数据立即消失，没有 "后悔药"。在生产环境（线上运行的系统）执行 DDL 之前，必须三思。

### 「试一试」

```sql
-- 1. CREATE：创建数据库和表
CREATE DATABASE library;
-- 输出：Query OK, 1 row affected

USE library;
-- 输出：Database changed

CREATE TABLE books (
    id INT PRIMARY KEY AUTO_INCREMENT,     -- 图书编号，主键，自动递增
    title VARCHAR(200) NOT NULL,           -- 书名，最长 200 字符
    author VARCHAR(100),                   -- 作者
    price DECIMAL(8,2) DEFAULT 0.00,       -- 价格，默认 0
    publish_date DATE,                     -- 出版日期
    category VARCHAR(30)                   -- 分类
);
-- 输出：Query OK, 0 rows affected

-- 2. ALTER：修改表结构——新增一列"库存数量"
ALTER TABLE books ADD COLUMN stock INT DEFAULT 0;
-- 输出：Query OK, 0 rows affected

-- 验证新增的列
DESC books;
-- 输出（末尾新增了 stock 列）：
-- +---------------+--------------+------+-----+---------+----------------+
-- | Field         | Type         | Null | Key | Default | Extra          |
-- +---------------+--------------+------+-----+---------+----------------+
-- | id            | int          | NO   | PRI | NULL    | auto_increment |
-- | title         | varchar(200) | NO   |     | NULL    |                |
-- | author        | varchar(100) | YES  |     | NULL    |                |
-- | price         | decimal(8,2) | YES  |     | 0.00    |                |
-- | publish_date  | date         | YES  |     | NULL    |                |
-- | category      | varchar(30)  | YES  |     | NULL    |                |
-- | stock         | int          | YES  |     | 0       |                |
-- +---------------+--------------+------+-----+---------+----------------+

-- 修改列的数据类型——把 title 的最大长度从 200 改为 300
ALTER TABLE books MODIFY COLUMN title VARCHAR(300) NOT NULL;
-- 输出：Query OK, 0 rows affected

-- 3. TRUNCATE：快速清空表数据（保留表结构）
-- TRUNCATE TABLE books;  -- 谨慎执行！会删除所有记录

-- 4. DROP：彻底删除表
-- DROP TABLE books;  -- 更谨慎！表结构和数据一起消失
```

### 「⚠️ 常见坑」

- **坑 1：在线上数据库直接运行 DROP/TRUNCATE** — 生产和测试环境一定要严格区分。`DROP TABLE users` 在生产环境执行意味着整个用户表消失。建议先在测试数据库验证所有 DDL，再对生产环境执行。
- **坑 2：ALTER TABLE 时表被锁住** — 在 MySQL 中，某些 ALTER 操作（如修改列类型）会锁住整张表，期间所有读写都被阻塞。对大表做结构变更应在业务低峰期进行，或使用 pt-online-schema-change 等工具无锁变更。
- **坑 3：TRUNCATE 和 DELETE 的区别混淆** — `TRUNCATE` 相当于 "把整张表的页直接释放掉"，无法回滚且不触发 DELETE 触发器；`DELETE` 逐行删除，可以回滚（在事务中），可以带 WHERE 条件。清空表通常用 TRUNCATE（快），需要条件删除用 DELETE。

---

## 3. DML —— 数据操作语言（Data Manipulation Language）

### 「为什么需要它」

> 💡 **为什么需要 DML？**

表结构建好了（靠 DDL），现在是往里填数据、改数据、删数据的时候了。DML 就是用来处理表里实际数据的工具——没有 DML，你的数据库就像一个完美设计的仓库但里面永远空荡荡。增删改是应用程序最基础的功能：用户注册（INSERT）、修改密码（UPDATE）、注销账号（DELETE），全都靠 DML。

### 「怎么用」

DML 包含三大操作：

| 操作 | 关键词 | 做什么 |
|------|--------|--------|
| 插入 | INSERT | 向表中添加新记录 |
| 更新 | UPDATE | 修改表中已有记录 |
| 删除 | DELETE | 从表中移除记录 |

与 DDL 不同，DML 操作在事务中执行时是**可以回滚**的。也就是说，在一个事务中执行了 `DELETE` 后，如果发现删错了，可以 `ROLLBACK`（回滚）恢复数据——这是数据库区别于文件系统的重要特性之一。

### 「试一试」

```sql
-- 准备工作：沿用上一节的 library 数据库和 books 表

-- 1. INSERT：插入数据
-- 单行插入
INSERT INTO books (title, author, price, publish_date, category, stock)
VALUES ('数据库系统概论', '王珊', 59.00, '2014-09-01', '计算机', 20);
-- 输出：Query OK, 1 row affected

-- 多行批量插入（效率远高于循环单条插入）
INSERT INTO books (title, author, price, publish_date, category, stock) VALUES
    ('Python编程：从入门到实践', 'Eric Matthes', 89.00, '2016-07-01', '编程', 15),
    ('算法导论', 'Thomas Cormen', 128.00, '2013-01-01', '计算机', 10),
    ('深入浅出MySQL', '姜承尧', 79.00, '2019-05-01', '数据库', 8),
    ('设计模式', 'GoF', 89.00, '2004-10-01', '软件工程', 5);
-- 输出：Query OK, 4 rows affected

-- 查看插入结果
SELECT id, title, price, stock FROM books;
-- 输出：
-- +----+-----------------------------+--------+-------+
-- | id | title                       | price  | stock |
-- +----+-----------------------------+--------+-------+
-- |  1 | 数据库系统概论              |  59.00 |    20 |
-- |  2 | Python编程：从入门到实践    |  89.00 |    15 |
-- |  3 | 算法导论                    | 128.00 |    10 |
-- |  4 | 深入浅出MySQL              |  79.00 |     8 |
-- |  5 | 设计模式                    |  89.00 |     5 |
-- +----+-----------------------------+--------+-------+

-- 2. UPDATE：更新数据——计算机类图书打 8 折
UPDATE books
SET price = price * 0.8
WHERE category = '计算机';
-- 输出：Query OK, 2 rows affected

-- 验证价格变更
SELECT title, price FROM books WHERE category = '计算机';
-- 输出：
-- +----------------------+-------+
-- | title                | price |
-- +----------------------+-------+
-- | 数据库系统概论       | 47.20 |
-- | 算法导论             | 102.40 |
-- +----------------------+-------+

-- 3. DELETE：删除数据——移除库存为 0 的书
-- 假设某本书卖完了
DELETE FROM books WHERE stock = 0;
-- 输出：Query OK, 0 rows affected（本例中没有库存为 0 的书）

-- 删除特定记录
DELETE FROM books WHERE title = '设计模式';
-- 输出：Query OK, 1 row affected

-- 验证删除结果
SELECT COUNT(*) AS 剩余图书数量 FROM books;
-- 输出：
-- +--------------------+
-- | 剩余图书数量       |
-- +--------------------+
-- |                  4 |
-- +--------------------+
```

### 「⚠️ 常见坑」

- **坑 1：不带 WHERE 的 UPDATE 和 DELETE** — 这是 DELETE 操作中最经典的灾难。`DELETE FROM users;` 会清空整张用户表。写 UPDATE/DELETE 前，先用相同条件的 SELECT 确认影响范围。养成先 SELECT 验证再修改的习惯。
- **坑 2：INSERT 时列名和值数量不匹配** — `INSERT INTO books (title, price) VALUES ('MySQL入门', 59, 3);` 会报错，因为列名只指定了 2 列，但值给了 3 个。指定的列数和值的数量必须一一对应。
- **坑 3：单条 INSERT 循环执行** — 需要插入 1000 条记录时，写一个 for 循环每圈执行一条 INSERT，性能极差（1000 次网络往返）。MySQL 支持批量插入：`INSERT INTO t VALUES (v1), (v2), ... (v1000);` 一次网络往返全部完成。

### 进阶说明

MySQL 还支持 `INSERT ... ON DUPLICATE KEY UPDATE`（插入或更新），即如果主键/唯一键冲突则进行更新，常称为 "upsert"（update + insert）。`REPLACE INTO` 也能实现类似效果，但它会先删除旧记录再插入新记录——这意味着自增 ID 会变化，需谨慎使用。

---

## 4. DQL —— 数据查询语言（Data Query Language）

### 「为什么需要它」

> 💡 **为什么需要 DQL？**

数据存进去了，但如果不查询，它只是一堆沉默的字节。DQL 是你与数据库对话最重要的部分——查看订单、统计销量、生成报表，每一步都用 DQL。在一个典型应用中，查询操作通常占全部数据库操作的 80% 以上。可以说，学好 DQL 就等于学好了数据库使用的八成。

### 「怎么用」

虽然 SQL 标准把 `SELECT` 归入 DML，但在教学和实践中通常把它单独列为 DQL，因为它太重要了。DQL 的核心是 `SELECT` 语句，配合多种子句实现灵活的数据检索。

`SELECT` 语句的完整执行顺序（注意：不是书写顺序）：

```
书写顺序：SELECT → FROM → WHERE → GROUP BY → HAVING → ORDER BY → LIMIT
执行顺序：FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY → LIMIT
```

理解执行顺序非常重要——它解释了为什么 `WHERE` 中不能用 `SELECT` 中定义的别名（WHERE 执行时 SELECT 还没执行）。

常用查询模式：

| 模式 | 关键词 | 应用场景 |
|------|--------|----------|
| 基础查询 | SELECT ... FROM | 浏览数据 |
| 条件过滤 | WHERE | 筛选符合条件的记录 |
| 排序 | ORDER BY | 按某列降序或升序排列 |
| 分页 | LIMIT ... OFFSET | 只取第 N 到 M 条 |
| 去重 | DISTINCT | 去除重复行 |
| 分组统计 | GROUP BY + 聚合函数 | 按类别统计 |
| 连接查询 | JOIN | 跨表关联查询 |

### 「试一试」

```sql
-- 准备数据（复用上一节的 books 表，补一些数据）
INSERT INTO books (title, author, price, publish_date, category, stock) VALUES
    ('高性能MySQL', 'Baron Schwartz', 99.00, '2018-01-01', '数据库', 12),
    ('Redis实战', 'Josiah Carlson', 69.00, '2013-01-01', '数据库', 6);
-- 输出：Query OK, 2 rows affected

-- 1. 基础查询 + 条件过滤 + 排序
SELECT title, price, category
FROM books
WHERE price > 50
ORDER BY price DESC;
-- 输出：价格 > 50 的书按价格降序排列
-- +-----------------------------+--------+----------+
-- | title                       | price  | category |
-- +-----------------------------+--------+----------+
-- | 算法导论                    | 102.40 | 计算机   |
-- | 高性能MySQL                 |  99.00 | 数据库   |
-- | 深入浅出MySQL              |  79.00 | 数据库   |
-- | Redis实战                   |  69.00 | 数据库   |
-- +-----------------------------+--------+----------+

-- 2. 分组统计：每个分类有几本书，平均价格多少
SELECT category, COUNT(*) AS 数量, AVG(price) AS 平均价格
FROM books
GROUP BY category
ORDER BY 数量 DESC;
-- 输出：
-- +----------+------+-----------+
-- | category | 数量 | 平均价格  |
-- +----------+------+-----------+
-- | 数据库   |    3 | 82.333333 |
-- | 计算机   |    2 | 74.800000 |
-- | 编程     |    1 | 89.000000 |
-- +----------+------+-----------+

-- 3. 带分组后过滤：平均价格超过 80 的分类
SELECT category, COUNT(*) AS 数量, ROUND(AVG(price), 2) AS 平均价格
FROM books
GROUP BY category
HAVING 平均价格 > 80;
-- 输出：
-- +----------+------+----------+
-- | category | 数量 | 平均价格 |
-- +----------+------+----------+
-- | 数据库   |    3 |    82.33 |
-- | 编程     |    1 |    89.00 |
-- +----------+------+----------+

-- 4. 分页查询——只取第 2 和第 3 本书
SELECT id, title FROM books LIMIT 2 OFFSET 1;
-- 输出（跳过第 1 条，取 2 条）：
-- +----+----------------------+
-- | id | title                |
-- +----+----------------------+
-- |  2 | Python编程：从入门到实践 |
-- |  3 | 算法导论             |
-- +----+----------------------+
```

### 「⚠️ 常见坑」

- **坑 1：WHERE 中使用了 SELECT 中定义的别名** — `SELECT price * 0.8 AS discounted_price FROM books WHERE discounted_price > 50;` 会报错，因为 WHERE 执行在 SELECT 之前，别名还不存在。正确做法：在 WHERE 中写原始表达式 `WHERE price * 0.8 > 50` 或用子查询延迟计算。
- **坑 2：GROUP BY 后 SELECT 中放了非聚合列** — `SELECT title, category, COUNT(*) FROM books GROUP BY category;` 这里的 `title` 既不在 GROUP BY 中也不是聚合函数，数据库不知道该显示哪本书的 title，结果不可预测。
- **坑 3：用 SELECT * 取所有列** — `SELECT *` 在测试时方便，但在生产代码中应明确列出需要的列。原因有三：表结构变化后代码可能出错、返回多余列增加网络传输负担、无法利用覆盖索引优化。

### 进阶说明

DQL 中还有更深层的概念：子查询（一条查询的结果作为另一条查询的输入）、CTE 公共表表达式（Common Table Expression，用 `WITH ... AS` 定义临时结果集）、窗口函数（如 `ROW_NUMBER()`、`RANK()`，在分组内排名而不会合并行）。这些属于中级 SQL 范畴，掌握基础查询后再逐步接触。

---

## 5. DCL —— 数据控制语言（Data Control Language）

### 「为什么需要它」

> 💡 **为什么需要 DCL？**

数据库里不只有数据，还有 "谁能看什么数据、谁能改什么数据" 的安全问题。总不能让实习生随手删除全公司的财务记录吧？DCL 解决了这个权限控制的难题——它决定谁（哪个用户/角色）可以对哪些数据对象做什么操作。没有 DCL，数据库就是一个敞开大门的保险库。

### 「怎么用」

DCL 主要有两个操作：

| 操作 | 关键词 | 做什么 |
|------|--------|--------|
| 授权 | GRANT | 给用户赋予操作权限 |
| 回收 | REVOKE | 收回用户的操作权限 |

MySQL 的权限体系非常精细，从全局级别（对整个 DBMS 的操作权限）到数据库级别、表级别、甚至列级别，都能细致控制。

常用权限包括：

| 权限 | 含义 |
|------|------|
| ALL PRIVILEGES | 所有权限 |
| SELECT | 查询数据 |
| INSERT | 插入数据 |
| UPDATE | 更新数据 |
| DELETE | 删除数据 |
| CREATE | 创建数据库/表 |
| DROP | 删除数据库/表 |
| GRANT OPTION | 可以将自己的权限授予他人 |

### 「试一试」

```sql
-- 以下操作需要具有管理员权限（通常是 root 用户）

-- 1. 创建一个新用户
CREATE USER 'app_user'@'localhost' IDENTIFIED BY 'StrongPassword123!';
-- 创建了一个名为 app_user 的用户，只能从本机（localhost）连接
-- 输出：Query OK, 0 rows affected

-- 2. GRANT：授予权限——只给 app_user 对 library 数据库的查询和插入权限
GRANT SELECT, INSERT ON library.* TO 'app_user'@'localhost';
-- 语法：GRANT 权限 ON 数据库.表 TO 用户@主机
-- library.* 表示 library 数据库的所有表
-- 输出：Query OK, 0 rows affected

-- 查看用户拥有的权限
SHOW GRANTS FOR 'app_user'@'localhost';
-- 输出：
-- +------------------------------------------------------------------+
-- | Grants for app_user@localhost                                    |
-- +------------------------------------------------------------------+
-- | GRANT USAGE ON *.* TO `app_user`@`localhost`                     |
-- | GRANT SELECT, INSERT ON `library`.* TO `app_user`@`localhost`   |
-- +------------------------------------------------------------------+
-- USAGE 表示"可以登录但没权限"，下面的行是实际拥有的权限

-- 3. REVOKE：收回权限——收回 app_user 的 INSERT 权限
REVOKE INSERT ON library.* FROM 'app_user'@'localhost';
-- 输出：Query OK, 0 rows affected

-- 验证权限变更
SHOW GRANTS FOR 'app_user'@'localhost';
-- 现在只剩 SELECT 权限了

-- 4. 删除用户
-- DROP USER 'app_user'@'localhost';
```

### 「⚠️ 常见坑」

- **坑 1：开发环境给所有用户 ALL PRIVILEGES** — 开发时图方便给所有账户最大权限，上线后忘记修改，导致数据库暴露在安全隐患中。应该在环境分离的配置中管理不同权限，生产和开发使用不同的数据库用户。生产环境遵循最小权限原则（Principle of Least Privilege）。
- **坑 2：GRANT 后忘记 FLUSH PRIVILEGES** — 在 MySQL 5.x 中，直接用 INSERT 修改 mysql.user 表后不会立即生效，需要 `FLUSH PRIVILEGES;`。但通过 `GRANT`/`REVOKE` 命令修改权限会自动生效，不需要手动刷新。注意区分这两种情况。
- **坑 3：授予权限时用了 '%' 通配主机** — `'app_user'@'%'` 表示该用户可以从任意主机连接。如果你的数据库暴露在公网上，这等于向全世界开放。应该明确指定允许连接的主机 IP 或主机名。

---

## 6. 不同数据库的 SQL 差异（SQL Dialect Variations）

### 「为什么需要它」

> 💡 **为什么需要了解 SQL 差异？**

你学的是 MySQL，但面试官问你会不会 PostgreSQL、上班后公司用的是 Oracle——怎么办？虽然各数据库都遵循 SQL 标准，但就像不同地区的人都说 "中文" 却有方言差异一样，每个数据库都有自己的 "方言"。了解差异的核心价值在于：1）换数据库时不会被语法差异困惑；2）写跨数据库的代码时避开不兼容写法；3）做技术选型时知道各数据库的独特优势。

### 「怎么用」

主流关系型数据库的 SQL 差异体现在以下几个维度：

**字符串处理：**

| 功能 | MySQL | PostgreSQL | Oracle | SQL Server |
|------|-------|------------|--------|------------|
| 字符串连接 | `CONCAT(a, b)` | `\|\|` 或 `CONCAT(a, b)` | `\|\|` 或 `CONCAT(a, b)` | `+` 或 `CONCAT(a, b)` |
| 子串截取 | `SUBSTRING(s, pos, len)` | `SUBSTRING(s FROM pos FOR len)` | `SUBSTR(s, pos, len)` | `SUBSTRING(s, pos, len)` |
| 转大写 | `UPPER(s)` | `UPPER(s)` | `UPPER(s)` | `UPPER(s)` |

**日期时间处理：**

| 功能 | MySQL | PostgreSQL | Oracle |
|------|-------|------------|--------|
| 当前日期时间 | `NOW()` | `NOW()` | `SYSDATE` |
| 日期差（天数） | `DATEDIFF(d1, d2)` | `d1 - d2` | `d1 - d2` |

**分页查询：**

| 数据库 | 语法 |
|--------|------|
| MySQL / PostgreSQL | `LIMIT 10 OFFSET 20` |
| Oracle（旧版） | 子查询 + `ROWNUM` |
| SQL Server | `OFFSET 20 ROWS FETCH NEXT 10 ROWS ONLY` |

**自增主键：**

| 数据库 | 实现方式 |
|--------|----------|
| MySQL | `AUTO_INCREMENT` |
| PostgreSQL | `SERIAL` 或 `GENERATED AS IDENTITY` |
| Oracle | `SEQUENCE` + 触发器 |
| SQLite | `INTEGER PRIMARY KEY` 自动实现 |

### 「试一试」

```sql
-- 同一种需求在不同数据库中的写法对比

-- 需求：查询员工表中第 11 到 20 条记录（分页）

-- MySQL 的写法：
SELECT * FROM employees ORDER BY id LIMIT 10 OFFSET 10;

-- PostgreSQL 的写法（等同）：
-- SELECT * FROM employees ORDER BY id LIMIT 10 OFFSET 10;

-- Oracle 的写法：
-- SELECT * FROM (
--     SELECT e.*, ROWNUM rn FROM employees e ORDER BY id
-- ) WHERE rn BETWEEN 11 AND 20;

-- SQL Server 的写法：
-- SELECT * FROM employees ORDER BY id OFFSET 10 ROWS FETCH NEXT 10 ROWS ONLY;
```

```sql
-- 需求：字符串拼接

-- MySQL：
SELECT CONCAT('Hello', ' ', 'World') AS greeting;
-- 输出：
-- +---------------+
-- | greeting      |
-- +---------------+
-- | Hello World   |
-- +---------------+

-- PostgreSQL / Oracle：
-- SELECT 'Hello' || ' ' || 'World' AS greeting;

-- SQL Server：
-- SELECT 'Hello' + ' ' + 'World' AS greeting;
```

### 「⚠️ 常见坑」

- **坑 1：认为学到了 SQL 语法在所有数据库都能跑** — 比如在 MySQL 中习惯用 `LIMIT ... OFFSET`，但去 Oracle 环境发现完全不存在这个语法。切换数据库时，至少要过一遍目标数据库的 SQL 语法差异文档。
- **坑 2：用数据库专有功能导致锁定供应商（Vendor Lock-in）** — 如大量使用 Oracle 的 `CONNECT BY` 做层级查询，切换数据库时迁移成本极高。如果对跨数据库迁移有预期，尽量用 SQL 标准语法，把专有功能限制在非核心模块。但也要注意：过度迁就标准语法可能损失特定数据库的性能优势，需要在标准化和高效之间权衡。
- **坑 3：在 MySQL 中用双引号引用字符串** — `SELECT "张三";` 在 MySQL 默认配置下是合法的（但在严格模式下可能被视为列名），而在 PostgreSQL 中双引号表示标识符（列名/表名），单引号才表示字符串。统一的良好习惯：字符串始终用单引号。

### 进阶说明

不同数据库在高级功能上的差异更大，比如：
- **窗口函数**：MySQL 8.0 才引入，PostgreSQL 和 Oracle 很早就支持
- **JSON 支持**：PostgreSQL 的 JSONB 类型支持索引，MySQL 的 JSON 列也支持但功能略弱
- **全文搜索**：PostgreSQL 内置强大全文搜索，MySQL 需要借助 InnoDB FULLTEXT 索引
- **地理空间数据**：PostgreSQL + PostGIS 是空间数据的事实标准，MySQL 有 GEOMETRY 类型但生态弱很多

在选型时，先明确核心需求，再根据各数据库的强项做决策。MySQL 是 Web 开发的默认选择，PostgreSQL 在处理复杂业务逻辑时优势明显。

---

## ✅ 你已经学会了什么

- [ ] 我能解释 SQL 是什么，以及它为什么是"声明式语言"
- [ ] 我理解 DDL 的作用，能使用 CREATE、ALTER、DROP 操作表和数据库
- [ ] 我知道 TRUNCATE 和 DELETE 的区别：TRUNCATE 快速清空不可回滚，DELETE 可按条件删除
- [ ] 我理解 DML 的作用，能执行 INSERT、UPDATE、DELETE 操作
- [ ] 我知道批量 INSERT 比循环单条 INSERT 高效得多
- [ ] 我理解 DQL 的作用，能写出 SELECT + WHERE + GROUP BY + HAVING + ORDER BY + LIMIT 的查询
- [ ] 我知道 SQL 语句的实际执行顺序和书写顺序不同，这对理解 WHERE 不能使用别名很重要
- [ ] 我理解 DCL 的作用，能用 GRANT 授权、REVOKE 回收权限
- [ ] 我知道最小权限原则在生产环境中的重要性
- [ ] 我了解不同数据库（MySQL、PostgreSQL、Oracle、SQL Server）之间 SQL 的主要差异
- [ ] 我知道字符串用单引号、跨数据库时注意分页和字符串连接等语法的差异
- [ ] 我知道为什么不能拼接用户输入到 SQL 中，以及参数化查询的重要性

---

## 📚 延伸阅读

- 想深入了解 SQL 标准：搜索 "SQL ANSI 标准演进" 了解 SQL-92、SQL:1999 到 SQL:2023 的版本变化
- 想对比数据库差异：搜索 "MySQL vs PostgreSQL comparison" 查看更详细的特性对比表
- 想系统学 DDL/DML：继续学习 MySQL 的数据定义和数据操作章节
- 想了解查询优化：搜索 "MySQL 执行计划（EXPLAIN）" 学习如何分析 SQL 性能
- 权限管理进阶：搜索 "MySQL 角色管理（Role）" 了解如何通过角色批量管理权限
- 数据库选型指南：搜索 "如何选择数据库" 了解在 MySQL、PostgreSQL、MongoDB 等之间如何做技术选型
