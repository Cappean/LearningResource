# MySQL 存储引擎、视图与事务入门（Storage Engine, View, Transaction）

> 📌 **适用版本**：MySQL 5.7+ / 8.0+（本文示例均可在 MySQL 8.0 中运行）
> 📖 **前置要求**：需要已掌握 MySQL 基本使用，如连接数据库、建库建表等。若无，建议先学习 MySQL 基本操作。

---

## 一、MySQL 存储引擎（Storage Engine）

### 1.1 为什么需要了解存储引擎

> 💡 **为什么需要了解存储引擎？**

在实际开发中，你可能会遇到这样的场景：电商系统中的订单表需要保证数据不丢失，即使服务器突然断电；而日志表数据量极大但偶尔丢几条无所谓，只要能快速写入就行。这两种需求截然不同——前者要求"安全可靠"，后者要求"速度优先"。MySQL 通过**存储引擎（Storage Engine）**机制来满足这种差异化需求：不同的表可以使用不同的存储引擎，每种引擎在事务支持、锁机制、性能等方面有不同侧重。不了解存储引擎的区别，你就无法为不同的业务场景做出正确的技术选型。

简单理解：存储引擎就是"数据以什么方式存储"的底层实现。你可以把它想象成文件存储格式——同样的内容，存成 Word 文档和存成纯文本文件，用途和特性完全不同。

### 1.2 怎么用

查看当前 MySQL 支持的所有存储引擎：

```sql
SHOW ENGINES;
```

查看某张表使用的存储引擎：

```sql
SHOW TABLE STATUS LIKE '表名';
```

在建表时指定存储引擎：

```sql
CREATE TABLE 表名 (
  列名 数据类型
) ENGINE = InnoDB;
```

修改已有表的存储引擎：

```sql
ALTER TABLE 表名 ENGINE = MyISAM;
```

### 1.3 InnoDB 与 MyISAM —— 两大核心引擎对比

这是 MySQL 中最常用的两个存储引擎，几乎所有日常开发中的二选一都发生在这两者之间。

#### InnoDB（MySQL 5.5 起为默认引擎）

**特点：**

- **支持事务（Transaction）**：这是 InnoDB 最核心的优势。可以执行 START TRANSACTION、COMMIT、ROLLBACK 操作，保证多个 SQL 操作要么全部成功要么全部失败。
- **支持行级锁（Row-level Locking）**：多用户并发操作同一张表的不同行时互不阻塞，适合高并发读写场景。
- **支持外键（Foreign Key）**：可以定义表之间的引用关系，保证数据完整性。
- **支持崩溃恢复（Crash Recovery）**：InnoDB 通过 redo log 机制，即使数据库异常崩溃，重启后也能自动恢复到崩溃前的状态。
- **聚簇索引**：数据按主键顺序物理存储，按主键查询速度极快。

**适用场景：** 电商订单、用户系统、金融交易等对数据一致性和事务有严格要求的业务。

#### MyISAM（旧版默认，现已较少使用）

**特点：**

- **不支持事务**：提交即生效，无法回滚。
- **只支持表级锁（Table-level Locking）**：任何写操作都会锁住整张表，并发写入性能差。
- **不支持外键**。
- **读取速度较快**：在纯查询场景下，MyISAM 的查询性能通常优于 InnoDB。
- **支持全文索引**：内置全文检索能力（MySQL 5.6 起 InnoDB 也支持了）。

**适用场景：** 日志归档、只读数据仓库等几乎只有查询没有写入/更新的场景。但在 MySQL 8.0 中，InnoDB 几乎在所有方面都优于 MyISAM，**新项目默认使用 InnoDB 即可。**

### 1.4 试一试

```sql
-- 创建两张不同存储引擎的表，直观对比
CREATE TABLE test_innodb (
    id INT PRIMARY KEY AUTO_INCREMENT,  -- 主键自增
    name VARCHAR(50),                    -- 商品名称
    price DECIMAL(10,2)                  -- 商品价格
) ENGINE = InnoDB;                      -- 使用 InnoDB 引擎

CREATE TABLE test_myisam (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),
    price DECIMAL(10,2)
) ENGINE = MyISAM;                      -- 使用 MyISAM 引擎

-- 查看两张表的存储引擎
SHOW TABLE STATUS LIKE 'test_%';       -- 查看以 test_ 开头的所有表状态
-- 输出：test_innodb 的 Engine 列显示 InnoDB
--       test_myisam 的 Engine 列显示 MyISAM
```

### 1.5 其他存储引擎简介

> 📖 **知识扩展**

除了 InnoDB 和 MyISAM，MySQL 还内置了其他存储引擎，这里做简要介绍：

- **MEMORY（HEAP）**：数据存储在内存中，速度极快但重启后数据丢失。适合临时缓存表。
- **CSV**：以逗号分隔文本文件存储，可以直接用文本编辑器打开。适合数据交换场景。
- **ARCHIVE**：高压缩比，只支持 INSERT 和 SELECT，不支持 UPDATE/DELETE。适合归档历史数据。
- **BLACKHOLE**：写入的数据直接丢弃，不存储。适合复制的中间环节等特殊场景。
- **FEDERATED**：远程访问其他 MySQL 服务器上的表，类似"代理"。

### 1.6 常见坑

- **坑 1：从 MyISAM 换成 InnoDB 后忘了检查事务** — 有的旧项目代码里写了大量隐式依赖 MyISAM 非事务特性的逻辑（如"插入了就一定有"的假设），换成 InnoDB 后如果没有正确管理事务，可能出现数据不一致。正确做法是先梳理所有 SQL 操作的业务逻辑再迁移。
- **坑 2：误以为 InnoDB 永远是最好选择** — 对于纯日志写入场景（如操作日志表，只有 INSERT 和 SELECT），MyISAM 的写入性能仍小幅优于 InnoDB。但如果日志数据也很重要，还是选 InnoDB。
- **坑 3：跨引擎表 JOIN 查询性能问题** — 如果一张表是 InnoDB、另一张是 MyISAM，JOIN 查询时 MySQL 可能会使用临时表，性能大打折扣。同一业务流程的表尽量使用同一种存储引擎。

---

## 二、视图（View）

### 2.1 为什么需要视图

> 💡 **为什么需要视图？**

假设你有一个包含用户手机号、身份证号等敏感信息的 users 表。现在你需要让数据分析同事查询用户统计信息，但又不能让他们看到隐私字段。直接给他们查原表？绝对不行。重新建一张"干净"的表？数据会重复且需要维护同步。这时候**视图（View）**就派上用场了——它就像一个"虚拟表"，只暴露你允许看到的列，而底层数据仍然存在原表中。

视图本质上是一条被保存的 SELECT 查询语句。每次查询视图时，MySQL 会实时执行这条 SELECT 语句并返回结果。视图不存储实际数据（除非是物化视图，但 MySQL 不支持），数据始终来自基表。

### 2.2 怎么用

#### 创建视图

```sql
CREATE VIEW 视图名称 AS
SELECT 列1, 列2, ...
FROM 表名
WHERE 条件;
```

#### 查询视图——和查普通表一样

```sql
SELECT * FROM 视图名称;
```

#### 修改视图

```sql
CREATE OR REPLACE VIEW 视图名称 AS
SELECT 列1, 列2, ...
FROM 表名
WHERE 新条件;
```

#### 删除视图

```sql
DROP VIEW IF EXISTS 视图名称;
```

#### 查看视图定义

```sql
SHOW CREATE VIEW 视图名称;
```

### 2.3 试一试

```sql
-- 假设有一张员工表
CREATE TABLE employees (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),            -- 员工姓名
    salary DECIMAL(10,2),        -- 薪资（敏感信息）
    phone VARCHAR(20),           -- 手机号（敏感信息）
    department VARCHAR(50),      -- 部门
    hire_date DATE               -- 入职日期
) ENGINE = InnoDB;               -- 使用 InnoDB 引擎

INSERT INTO employees VALUES
(1, '张三', 15000.00, '13800001111', '技术部', '2022-01-15'),  -- 插入测试数据
(2, '李四', 12000.00, '13800002222', '市场部', '2022-03-20'),  -- 插入测试数据
(3, '王五', 18000.00, '13800003333', '技术部', '2021-06-01');  -- 插入测试数据

-- 创建视图：只暴露非敏感字段
CREATE VIEW v_employee_public AS
SELECT id, name, department, hire_date  -- 只选公开字段
FROM employees;

-- 通过视图查询——看不到 salary 和 phone
SELECT * FROM v_employee_public;
-- 输出：
-- id | name | department | hire_date
--  1 | 张三 | 技术部     | 2022-01-15
--  2 | 李四 | 市场部     | 2022-03-20
--  3 | 王五 | 技术部     | 2021-06-01

-- 但直接查原表可以看到所有字段
SELECT * FROM employees;
-- 输出包含 salary 和 phone 列
```

### 2.4 视图的更新限制

> 📖 **知识扩展**

视图不一定能更新（INSERT / UPDATE / DELETE）。以下情况的视图是**不可更新**的：
- 使用了聚合函数（SUM、COUNT、AVG 等）
- 使用了 DISTINCT、GROUP BY、HAVING
- 使用了 UNION 或 UNION ALL
- 子查询引用了 FROM 子句中的表
- 涉及多张表的 JOIN

如果需要通过视图更新数据，确保视图定义足够简单（只包含单表的简单查询）。

### 2.5 常见坑

- **坑 1：滥建视图，视图套视图** — 有些开发者喜欢 A 视图基于 B 视图、B 视图基于 C 表……层层嵌套。这不仅让查询性能断崖式下降，还会让后来者完全看不懂数据来源。正确做法是视图最多嵌套一层，超过就考虑重建。
- **坑 2：改了基表结构忘了改视图** — 如果你 ALTER TABLE 删除了视图中引用的列，查询视图时会直接报错。正确做法是在改表前先用 SHOW CREATE VIEW 确认哪些视图引用了该表。
- **坑 3：通过视图更新了不该更新的数据** — 在可更新视图上执行 UPDATE 时，实际上是在修改基表数据。需要配合 WITH CHECK OPTION 来限制更新范围，确保通过视图更新的行仍然符合视图的 WHERE 条件。

---

## 三、事务基础（Transaction）

### 3.1 为什么需要事务

> 💡 **为什么需要事务？**

想象一个银行转账场景：张三给李四转 1000 元。这需要两步操作——首先从张三账户扣 1000 元，然后给李四账户加 1000 元。如果第一步成功但第二步因系统故障失败了，结果就是张三的钱被扣了但李四没收到——这是绝对不能接受的。**事务（Transaction）**就是解决这类问题的：它把多个 SQL 操作打包成一个不可分割的整体，要么全部成功（COMMIT），要么全部撤销（ROLLBACK）。

### 3.2 事务的四大特性（ACID）

> 📖 **知识扩展**

事务有四个核心特性，简称 ACID：

- **原子性（Atomicity）**：事务中的所有操作要么全部完成，要么全部不完成。就像转账——扣款和加款必须同时成功，不存在只完成一半。
- **一致性（Consistency）**：事务执行前后，数据库从一个一致性状态转换到另一个一致性状态。比如转账前后两个账户的总金额不变。
- **隔离性（Isolation）**：多个事务并发执行时互不干扰。一个事务在提交之前对其他事务不可见。
- **持久性（Durability）**：事务一旦提交，数据就永久保存，即使数据库崩溃也不丢失。

### 3.3 怎么用

#### 自动提交与手动事务

MySQL 默认是**自动提交模式**——每条 SQL 语句都是一个独立的事务，执行后自动提交。要开启手动事务，使用以下命令：

```sql
-- 方式一：显式开启事务
START TRANSACTION;
-- 或简写
BEGIN;

-- 提交事务（永久保存所有修改）
COMMIT;

-- 回滚事务（撤销所有修改）
ROLLBACK;
```

```sql
-- 方式二：关闭自动提交
SET autocommit = 0;
-- 此时每条 SQL 不会自动提交，需要手动 COMMIT 或 ROLLBACK

-- 恢复自动提交
SET autocommit = 1;
```

#### 保存点（SAVEPOINT）

```sql
-- 创建一个保存点，可以部分回滚到这里
SAVEPOINT 保存点名称;

-- 回滚到指定保存点（之后的修改撤销，之前的保留）
ROLLBACK TO SAVEPOINT 保存点名称;

-- 删除保存点
RELEASE SAVEPOINT 保存点名称;
```

### 3.4 试一试

```sql
-- 创建测试表
CREATE TABLE accounts (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50),             -- 账户名
    balance DECIMAL(10,2)         -- 余额
) ENGINE = InnoDB;                -- 必须用 InnoDB，MyISAM 不支持事务

INSERT INTO accounts VALUES
(1, '张三', 5000.00),            -- 插入测试数据
(2, '李四', 3000.00);            -- 插入测试数据

-- 开始事务：模拟转账
START TRANSACTION;                -- 开启事务

UPDATE accounts SET balance = balance - 1000 WHERE id = 1;  -- 张三扣款 1000
UPDATE accounts SET balance = balance + 1000 WHERE id = 2;  -- 李四收款 1000

-- 如果一切正常，提交事务
COMMIT;                           -- 确认所有修改，数据永久生效

-- 查看结果
SELECT * FROM accounts;
-- 输出：张三余额 4000，李四余额 4000
```

```sql
-- 模拟失败场景：使用 ROLLBACK 回滚
START TRANSACTION;                -- 开启事务

UPDATE accounts SET balance = balance - 500 WHERE id = 1;   -- 张三扣款 500
UPDATE accounts SET balance = balance + 500 WHERE id = 999; -- 故意写错：李四的 id 是 2

-- 发现操作有误，回滚
ROLLBACK;                         -- 撤销事务中所有操作

-- 查看结果——数据未变化
SELECT * FROM accounts;
-- 输出：依然 张三余额 4000，李四余额 4000
```

```sql
-- 使用 SAVEPOINT 部分回滚
START TRANSACTION;                -- 开启事务

UPDATE accounts SET balance = balance - 300 WHERE id = 1;   -- 操作1：扣款
SAVEPOINT after_deduct;           -- 设置保存点

UPDATE accounts SET balance = balance + 200 WHERE id = 2;   -- 操作2：收款 200（给多了）
-- 发现金额不对，回滚到保存点
ROLLBACK TO SAVEPOINT after_deduct; -- 撤销操作2，但保留操作1

UPDATE accounts SET balance = balance + 300 WHERE id = 2;   -- 操作3：正确收款 300
COMMIT;                           -- 提交事务

SELECT * FROM accounts;
-- 输出：张三 3700，李四 4300（300 换成了 300，因为回滚后重新设置了正确的金额）
```

### 3.5 常见坑

- **坑 1：在 MyISAM 表上使用事务** — MyISAM 不支持事务。如果你对 MyISAM 表执行 START TRANSACTION 然后 ROLLBACK，ROLLBACK 不会产生任何效果，数据已经被实际写入了。始终确保事务相关表使用 InnoDB 引擎。
- **坑 2：忘记提交或回滚长事务** — 开启事务后长时间不 COMMIT 也不 ROLLBACK，会导致锁一直被占用，其他连接的操作被阻塞。尤其是在应用代码中手动管理事务时，务必用 try-catch-finally 确保 COMMIT 或 ROLLBACK 一定被执行。
- **坑 3：隐式提交导致"意外提交"** — 某些 DDL 语句（如 ALTER TABLE、CREATE TABLE、TRUNCATE）在执行前会自动提交当前事务。也就是说，如果事务中混入了 DDL 语句，之前的所有修改会被自动提交，之后即使报错你也无法 ROLLBACK 了。正确做法是 DDL 和执行数据操作的事务分开进行。
- **坑 4：事务隔离级别选择不当** — MySQL 默认隔离级别是 REPEATABLE READ，大多数场景够用。但有些场景（如高并发抢购）可能需要 READ COMMITTED 来减少锁冲突。反之，对一致性要求极高的场景可能需要 SERIALIZABLE。不理解隔离级别就乱调，不是出现脏读/幻读就是性能极差。

---

## ✅ 你已经学会了什么

- [ ] 我能说出 MySQL 存储引擎的作用，理解不同引擎之间的差异
- [ ] 我能区分 InnoDB 和 MyISAM 的核心区别（事务、锁、外键支持）
- [ ] 我能根据业务场景（事务需求 / 高并发 / 只读日志）选择合适的存储引擎
- [ ] 我能使用 CREATE VIEW 创建视图，实现数据安全和查询简化
- [ ] 我理解视图的本质是保存的 SELECT 查询语句，不存储实际数据
- [ ] 我知道什么样的视图可以更新、什么样的不能更新
- [ ] 我能用 START TRANSACTION / COMMIT / ROLLBACK 实现转账等需要原子性的业务
- [ ] 我能用 SAVEPOINT 实现事务内部分回滚
- [ ] 我知道在 MyISAM 表上使用事务无效
- [ ] 我理解为什么长事务不提交会造成锁阻塞问题
- [ ] 我知道哪些操作会触发隐式提交，并避免在事务中混用 DDL

---

## 📚 延伸阅读

- 想深入了解 InnoDB 架构：搜索 "InnoDB 存储引擎架构" 或 "MySQL InnoDB 官方文档"
- 想了解事务隔离级别详解：搜索 "MySQL 事务隔离级别 READ UNCOMMITTED / READ COMMITTED / REPEATABLE READ / SERIALIZABLE"
- 想了解 MVCC 多版本并发控制：搜索 "MySQL MVCC 原理"
- 相关知识点：索引基础（见对应文件）
- 实战方向：在电商下单流程中组合使用事务 + 视图，实现安全的数据操作层
