# MySQL 锁机制（Lock Mechanism）

> 📌 **适用版本**：MySQL 8.0+ InnoDB 引擎（MyISAM 锁策略仅作对比说明）
> 📖 **前置要求**：建议先阅读 `02-数据库核心对象.md`，了解表、索引、事务的基本概念；事务相关建议阅读 `26-MySQL事务与隔离级别.md`（如存在）

---

## 为什么需要锁

数据库中，多个客户端可能同时读写同一行数据。如果没有任何保护机制，就会出现经典的"丢失更新"问题：用户 A 和用户 B 同时读到库存为 10，A 扣减 3 后写回 7，B 扣减 2 后也写回 8（因为 B 读到的也是 10）。最终库存变成了 8，而实际应该是 5——A 的更新被 B 覆盖了。锁（Lock）就是数据库用来协调并发访问的机制，它通过限制谁在什么时候可以读或写，保证数据的一致性。

MySQL 的锁机制因存储引擎不同而差异巨大。本文以 InnoDB（MySQL 5.5 之后的默认引擎，也是生产环境的事实标准）为主线，MyISAM 仅作对比参考。

---

## 1. 锁的分类总览

在深入学习具体锁类型之前，先建立一个全局的认知框架。MySQL 的锁可以从三个维度分类：

> 💡 **为什么要先看分类？** 锁这个概念庞大而容易混淆——有人说"行锁好"，有人说"表锁快"，还有人说"间隙锁导致死锁"。不建立分类框架就一头扎进细节，容易把不同维度的概念混在一起。先看全景图，再逐个攻破。

### 按粒度分类（锁住多大范围的数据）

| 粒度 | 锁定范围 | 冲突概率 | 并发度 | 典型场景 |
|------|---------|:---:|:---:|------|
| 表级锁 | 整张表 | 高 | 低 | MyISAM 默认、DDL 操作、全局备份 |
| 行级锁 | 单行或多行 | 低 | 高 | InnoDB 默认、OLTP 高并发写入 |
| 页级锁 | 数据页（通常 16KB） | 中 | 中 | BDB 引擎（已淘汰），现实中极少使用 |

InnoDB 的锁粒度是"行级"，但并不意味着它只使用行锁。在某些情况下 InnoDB 会自动升级为表锁（如无索引的 WHERE 条件会导致全表扫描加锁），理解这一点是避免性能灾难的关键。

### 按模式分类（持有锁之后能做什么）

| 锁模式 | 简称 | 持有后是否能读 | 持有后是否能写 | 其他事务能读吗 | 其他事务能写吗 |
|--------|:---:|:---:|:---:|:---:|:---:|
| 共享锁 | S Lock | ✓ | ✗ | ✓（需要也拿 S 锁） | ✗ |
| 排他锁 | X Lock | ✓ | ✓ | ✓（不加锁读 / 快照读） | ✗ |
| 意向共享锁 | IS Lock | — | — | — | — |
| 意向排他锁 | IX Lock | — | — | — | — |

（意向锁是表级别的标记锁，详见第 4 节）

### 按实现方式分类（谁来实现锁逻辑）

| 实现方式 | 机制 | 适用场景 |
|---------|------|------|
| 悲观锁 | 数据库层面加锁（`SELECT ... FOR UPDATE`） | 写冲突频繁、事务较短 |
| 乐观锁 | 应用层通过版本号或时间戳校验 | 读多写少、冲突概率低 |

三张表格构成了"锁的坐标系"——当你看到一个锁的概念时，先定位它在哪个维度上，就不会混淆。例如"行级排他锁"：粒度 = 行级，模式 = 排他，实现 = 悲观。

### 「试一试」

用以下 SQL 快速查看当前锁情况：

```sql
-- 查看当前所有锁的信息（MySQL 8.0+）
SELECT
    r.trx_id AS wait_trx_id,          -- 等待中的事务 ID
    r.trx_mysql_thread_id AS wait_thread,  -- 等待的线程 ID
    r.trx_query AS wait_query,        -- 等待中的 SQL 语句
    b.trx_id AS block_trx_id,         -- 阻塞者的事务 ID
    b.trx_mysql_thread_id AS block_thread,  -- 阻塞者的线程 ID
    b.trx_query AS block_query        -- 阻塞者正在执行的 SQL
FROM information_schema.innodb_lock_waits w
JOIN information_schema.innodb_trx r ON w.requesting_trx_id = r.trx_id
JOIN information_schema.innodb_trx b ON w.blocking_trx_id = b.trx_id;
-- 此查询显示谁在等待谁释放锁
```

---

## 2. 共享锁与排他锁

> 💡 **为什么需要 S 锁和 X 锁？**

这是最基础的两种锁模式，所有其他锁类型都可以归结到 S（读锁）和 X（写锁）的范畴。核心规则只有一条：**S 锁之间兼容（多个读不冲突），X 锁与任何锁都不兼容（写的时候别人不能读也不能写）。** 这是数据库并发控制的基石——允许多个会话同时读取，但写入时独占资源。

### 怎么用

InnoDB 在普通 SELECT 时**不加锁**（使用 MVCC 快照读），只有在显式加锁或者执行 UPDATE / DELETE / INSERT 时才加行锁。

显式加锁语法：

```sql
-- 加共享锁（S 锁）：我读这行的时候，别人也能读，但不能写
SELECT * FROM accounts WHERE id = 1 LOCK IN SHARE MODE;     -- MySQL 8.0 之前
SELECT * FROM accounts WHERE id = 1 FOR SHARE;              -- MySQL 8.0+ 推荐

-- 加排他锁（X 锁）：我读这行的时候，别人不能读也不能写
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;
```

关键原则：**自动加的锁在事务结束时释放，显式加的锁同样在事务结束时释放。** 所以加锁操作必须放在一个显式事务中（BEGIN ... COMMIT），否则每条语句自动提交，锁立即释放，等于没加。

### 「试一试」

以下需要两个 MySQL 客户端窗口（会话 A 和会话 B），按顺序执行：

```sql
-- ===== 准备数据 =====
CREATE TABLE accounts (
    id INT PRIMARY KEY,
    name VARCHAR(20),
    balance DECIMAL(10, 2)
) ENGINE=InnoDB;

INSERT INTO accounts VALUES
(1, '张三', 1000.00),
(2, '李四', 500.00);
```

```sql
-- ===== 演示 S 锁兼容 =====
-- 会话 A：
BEGIN;                                          -- 开启事务
SELECT * FROM accounts WHERE id = 1 FOR SHARE;  -- 给 id=1 加 S 锁

-- 会话 B（同时执行，不阻塞）：
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR SHARE;  -- S 锁与 S 锁兼容，立即返回
-- 输出：1 | 张三 | 1000.00（正常返回）

COMMIT;  -- 释放 S 锁
```

```sql
-- ===== 演示 S 锁与 X 锁冲突 =====
-- 会话 A（先执行）：
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR SHARE;  -- 获取 S 锁

-- 会话 B（再执行）：
BEGIN;
UPDATE accounts SET balance = 900 WHERE id = 1;  -- 需要 X 锁，阻塞等待...
-- 此时会话 B 处于等待状态，直到会话 A 提交或超时

-- 会话 A：
COMMIT;  -- 释放 S 锁，会话 B 的 UPDATE 立即执行
```

```sql
-- ===== 演示 X 锁与 X 锁冲突 =====
-- 会话 A：
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;  -- 获取 X 锁

-- 会话 B：
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;  -- 被阻塞，等待会话 A 释放 X 锁
-- 如果不提交或回滚会话 A，会话 B 会一直等待直到 innodb_lock_wait_timeout 超时
```

### 「⚠️ 常见坑」

- **坑 1：忘记开启事务** — 直接执行 `SELECT ... FOR UPDATE` 而不包裹在 `BEGIN ... COMMIT` 中，autocommit 模式下语句执行完立即提交，锁立刻释放。**正确做法**：先在会话中 `SET autocommit = 0` 或显式 `BEGIN`，再执行加锁查询。
- **坑 2：以为普通 SELECT 和 FOR UPDATE 的查询结果一致** — `SELECT * FROM t WHERE id = 1 FOR UPDATE` 读取的是"当前读"（读取最新已提交数据），而普通 `SELECT * FROM t WHERE id = 1` 是"快照读"（读取事务开始时的数据版本）。在并发场景中两者的值可能不同，这是 MVCC 与锁机制的交互，不是 bug。
- **坑 3：S 锁和 X 锁的兼容矩阵记反** — 常见误解是"排他锁排斥一切，共享锁也排斥排他锁"。正确的是：X 锁排斥一切，S 锁排斥 X 但不排斥 S。简单记忆：读读不冲突，写写冲突，读写冲突。

---

## 3. 行级锁的三种形态

> 💡 **为什么需要区分三种行锁？**

MySQL InnoDB 的"行级锁"不是一个单一概念。当你说"给 id=5 这一行加锁"，InnoDB 实际加的是什么？答案取决于隔离级别和索引情况。在 REPEATABLE READ（默认隔离级别）下，InnoDB 可能锁住的不止是 id=5 的那一行，还有它周围的"间隙"——这是为了阻止幻读（Phantom Read）。三种行锁形态的区分是排查死锁和理解锁行为的核心。

InnoDB 的行级锁实际上加在**索引记录**上，不是加在数据行本身。如果你的 WHERE 条件列没有索引，InnoDB 只能锁全表（走聚簇索引全扫描）。

### 记录锁（Record Lock）

锁住索引中的**一条具体记录**，阻止其他事务修改或删除该行。

```sql
-- 条件为精确匹配某行
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;  -- 锁住 id=1 这一行
```

记录锁是最直觉的锁：锁住哪行，哪行就不能被其他人改动。

### 间隙锁（Gap Lock）

锁住索引记录之间的**空隙**（开区间），不锁住任何具体行，只锁住"之间"的区域。它的作用是阻止其他事务在这个间隙中 INSERT 新记录，从而防止幻读。

```sql
-- 假设表中 id 有 1, 5, 10 三行
SELECT * FROM accounts WHERE id BETWEEN 5 AND 10 FOR UPDATE;
-- 在 REPEATABLE READ 下，不仅锁住 id=5 和 id=10 的记录，
-- 还会锁住 (5, 10) 这个间隙，阻止其他事务插入 id=6, 7, 8, 9
```

间隙锁只在 REPEATABLE READ 隔离级别下生效。READ COMMITTED 下间隙锁被禁用。

### 临键锁（Next-Key Lock）

**记录锁 + 间隙锁 = 临键锁。** 它锁住一条索引记录和该记录之前的间隙（左开右闭区间）。这是 InnoDB 在 REPEATABLE READ 下的默认行锁算法。

假设索引值有 10、20、30 三条记录，临键锁的覆盖范围是：
- `(-∞, 10]`：锁住 10 及它前面的所有间隙
- `(10, 20]`：锁住 20 及 10 到 20 之间
- `(20, 30]`：锁住 30 及 20 到 30 之间
- `(30, +∞)`：锁住 30 之后的间隙（上确界伪记录 supremum）

```sql
-- 对 id=20 加排他锁
SELECT * FROM accounts WHERE id = 20 FOR UPDATE;
-- 实际锁住的范围是 (10, 20] —— 即 id=20 这一行 + (10, 20) 之间的间隙
-- 你可以 UPDATE 或 DELETE id=20，但不能在 (10, 20) 之间 INSERT
```

### 「试一试」

```sql
-- 创建示例表并插入数据
CREATE TABLE test_lock (
    id INT PRIMARY KEY,
    value INT
) ENGINE=InnoDB;

INSERT INTO test_lock VALUES (10, 100), (20, 200), (30, 300);
```

```sql
-- 演示间隙锁：阻止插入
-- 会话 A：
BEGIN;
SELECT * FROM test_lock WHERE id = 20 FOR UPDATE;  -- 临键锁 (10, 20]

-- 会话 B：
INSERT INTO test_lock VALUES (15, 150);  -- 阻塞！15 在 (10, 20) 间隙中
INSERT INTO test_lock VALUES (25, 250);  -- 成功！25 不在被锁的间隙中
-- 输出：第二条 INSERT 返回 Query OK，第一条等待或超时
```

```sql
-- 演示唯一索引等值查询退化为记录锁
-- 会话 A：
BEGIN;
SELECT * FROM test_lock WHERE id = 20 FOR UPDATE;  -- id 是主键，精确匹配
-- 由于 id 是唯一索引，InnoDB 知道不会有重复的 id=20，
-- 临键锁 (10, 20] 退化为记录锁（只锁 id=20）

-- 会话 B：
INSERT INTO test_lock VALUES (15, 150);  -- 成功！间隙锁已退化
```

### 「⚠️ 常见坑」

- **坑 1：忽略索引导致行锁升级为表锁** — `SELECT * FROM accounts WHERE name = '张三' FOR UPDATE`，如果 `name` 列没有索引，InnoDB 会对聚簇索引全扫描，每一行都被加锁，效果等同于表锁。**正确做法**：加锁查询的 WHERE 条件列必须有索引。
- **坑 2：间隙锁导致意料之外的插入阻塞** — 在 REPEATABLE READ 下，即便你只锁了 id=20，[10, 20) 和 [20, 30) 两个区间也可能被锁住，导致其他事务无法在"附近"插入。如果你的业务不关心幻读，可以设置隔离级别为 READ COMMITTED（同时 binlog_format 需设为 ROW）。
- **坑 3：唯一索引等值查询的退化规则记混** — 规则是：唯一索引 + 等值查询 + 记录存在 → 退化为记录锁；唯一索引 + 等值查询 + 记录不存在 → 退化为间隙锁；普通索引 + 等值查询 → 临键锁（不会退化）。

---

## 4. 意向锁

> 💡 **为什么需要意向锁？**

表级锁和行级锁并存时会出现一个问题：事务 A 锁住了表中的一行（行级 X 锁），此时事务 B 想锁住整张表（表级 X 锁，如 `ALTER TABLE`）。B 怎么知道表中有行被锁了？如果逐行扫描检查——那代价太高了。意向锁（Intention Lock）就是为了解决这个"表中是否有行被锁"的快速判断问题而设计的。

意向锁是一种**表级锁**，放在表上作为标记，声明"我即将（或已经）对表中的某些行加 S 锁或 X 锁"：

- **意向共享锁（IS）**：`SELECT ... FOR SHARE` 时自动在表上加 IS 锁
- **意向排他锁（IX）**：`SELECT ... FOR UPDATE` / UPDATE / DELETE / INSERT 时自动在表上加 IX 锁

意向锁之间相互兼容（IS 与 IS、IS 与 IX、IX 与 IX 都兼容），但意向锁与表级 S/X 锁互斥。其兼容矩阵如下：

|  | IS | IX | S | X |
|--|:--:|:--:|:--:|:--:|
| IS | ✓ | ✓ | ✓ | ✗ |
| IX | ✓ | ✓ | ✗ | ✗ |
| S | ✓ | ✗ | ✓ | ✗ |
| X | ✗ | ✗ | ✗ | ✗ |

关键结论：**没有一个意向锁会阻塞任何行级操作。** 意向锁只与表级 S/X 锁产生冲突。平时你感觉不到它的存在，但它保证了你执行 `LOCK TABLES ... WRITE` 或 DDL 时不会闯进已有行锁的事务中。

### 「试一试」

```sql
-- 查看表的意向锁情况（通过 innodb_locks 相关表）
-- 会话 A：
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;  -- 行 X 锁 + 表 IX 锁

-- 在另一个会话中查看锁信息：
SELECT
    object_name AS table_name,
    lock_type,
    lock_mode,
    lock_status
FROM performance_schema.data_locks
WHERE object_name = 'accounts';
-- 输出会显示：表级 IX 锁 + 行级 X 锁
-- 意向锁是 InnoDB 自动加的，无需也不应手动操作
```

### 「⚠️ 常见坑」

- **坑 1：试图手动操作意向锁** — 意向锁由 InnoDB 自动管理，`LOCK IN SHARE MODE` 和 `FOR UPDATE` 会自动触发对应的意向锁。没有任何 SQL 语法可以直接创建或释放意向锁。不要尝试干涉它。
- **坑 2：把意向锁和行锁的冲突搞混** — 看到 `data_locks` 表中有 IX 锁就以为会有冲突。IX 和 IX 之间是完全兼容的，多个事务可以同时持有 IX 锁，真正冲突的是底层的行级 X 锁。

---

## 5. 全局锁

> 💡 **为什么需要全局锁？**

你需要对整个数据库做逻辑备份。备份过程中如果有其他事务在写入，备份出来的数据可能不一致——比如 A 表备份完后 B 表被修改了，备份中 A 和 B 之间的关联关系就乱了。全局锁让整个数据库进入"只读"状态，所有写操作全部阻塞，确保备份的一致性。

### 怎么用

```sql
FLUSH TABLES WITH READ LOCK;   -- 加全局读锁
UNLOCK TABLES;                  -- 释放全局锁
```

执行 `FLUSH TABLES WITH READ LOCK`（FTWRL）后：
- 所有表的写操作（INSERT、UPDATE、DELETE、ALTER、CREATE、DROP）全部阻塞
- 所有表的读操作正常执行
- 当前会话可以读任何表，但不能写任何表

InnoDB 备用方案：如果你使用 InnoDB 引擎，`mysqldump` 的 `--single-transaction` 参数可以基于 MVCC 快照实现一致性备份，**不阻塞写入**，比 FTWRL 好得多。但如果你的数据库中混用了不支持事务的 MyISAM 表，FTWRL 是唯一选择。

```bash
# 生产环境推荐：不阻塞写入的一致性备份
mysqldump --single-transaction -u root -p my_database > backup.sql

# 混用 MyISAM 引擎时被迫使用：
mysqldump --lock-all-tables -u root -p my_database > backup.sql
```

### 「试一试」

```sql
-- 会话 A：加全局锁后测试
FLUSH TABLES WITH READ LOCK;

SELECT * FROM accounts WHERE id = 1;  -- 读取正常

-- 会话 B：尝试写入
INSERT INTO accounts VALUES (3, '王五', 800);  -- 阻塞等待
-- 直到会话 A 执行 UNLOCK TABLES 或断开连接
```

### 「⚠️ 常见坑」

- **坑 1：忘记释放全局锁** — 加锁后如果忘记执行 `UNLOCK TABLES`，整个数据库将长期处于只读状态，所有写入操作全部阻塞，这可能是典型的生产事故。**正确做法**：加上全局锁后立刻执行备份，备份完成后立即解锁，或用脚本和超时保护。
- **坑 2：在主库上执行 FTWRL 不必要** — 全局锁通常应在从库或专门的备份实例上执行，避免影响线上写入。如果使用 InnoDB，优先考虑 `--single-transaction` 方案。

---

## 6. 死锁

> 💡 **为什么需要理解死锁？**

两个事务各自持有对方需要的锁，形成循环等待——这就是死锁。比如事务 A 锁了 id=1 要更新 id=2，事务 B 锁了 id=2 要更新 id=1，两个都在等对方释放，谁也等不到。死锁不是 MySQL 的 bug，而是并发系统中必然存在的一类问题。理解死锁的产生条件和排查方法，是后端开发者从"会写 SQL"走向"会处理并发"的分水岭。

### 死锁产生的四个必要条件

| 条件 | 说明 | 是否可以打破 |
|------|------|:---:|
| 互斥 | 资源一次只能被一个事务持有 | 否（锁的本质） |
| 请求与保持 | 持有锁的同时等待新锁 | 是 |
| 不可剥夺 | 已获得的锁不能被强制收回 | 否（InnoDB 不强制夺锁） |
| 循环等待 | 事务间形成环形等待链 | 是 |

从工程角度，最有效的死锁预防是打破"请求与保持"（一次性获取所有需要的锁）和"循环等待"（规定加锁顺序）。

### 怎么排查死锁

**1. 查看最近的死锁日志：**

```sql
SHOW ENGINE INNODB STATUS\G
-- 在输出中搜索 "LATEST DETECTED DEADLOCK" 部分
-- 会显示死锁涉及的事务、持有的锁、等待的锁、被回滚的事务
```

**2. 启用死锁日志到错误日志：**

```sql
SET GLOBAL innodb_print_all_deadlocks = ON;
-- 之后每次死锁都会记录到 MySQL 错误日志中
```

**3. 查看当前锁等待（尚未成为死锁）：**

```sql
SELECT
    r.trx_id AS waiting_trx,
    r.trx_mysql_thread_id AS waiting_thread,
    r.trx_query AS waiting_query,
    b.trx_id AS blocking_trx,
    b.trx_mysql_thread_id AS blocking_thread,
    b.trx_query AS blocking_query
FROM information_schema.innodb_lock_waits w
JOIN information_schema.innodb_trx r ON w.requesting_trx_id = r.trx_id
JOIN information_schema.innodb_trx b ON w.blocking_trx_id = b.trx_id;
```

### InnoDB 如何处理死锁

InnoDB 检测到死锁后，**自动选择回滚代价最小的事务**（即 undo log 最少的事务），并向客户端返回错误：

```
ERROR 1213 (40001): Deadlock found when trying to get lock; try restarting transaction
```

这个错误不是致命的——你的应用应该捕获 Error 1213，然后**重试整个事务**。

### 「试一试」

```sql
-- 在两个会话中复现经典死锁
-- 会话 A：
BEGIN;
UPDATE accounts SET balance = 900 WHERE id = 1;  -- 持有 id=1 的 X 锁

-- 会话 B：
BEGIN;
UPDATE accounts SET balance = 400 WHERE id = 2;  -- 持有 id=2 的 X 锁

-- 会话 A（继续）：
UPDATE accounts SET balance = 800 WHERE id = 2;  -- 等待 id=2 的锁（被 B 持有）

-- 会话 B（继续）：
UPDATE accounts SET balance = 300 WHERE id = 1;  -- 死锁！等待 id=1（被 A 持有），而 A 在等 B 的 id=2
-- InnoDB 检测到死锁，回滚其中一个事务：
-- ERROR 1213 (40001): Deadlock found when trying to get lock; try restarting transaction
```

### 死锁预防策略

1. **固定加锁顺序**：所有事务以相同的顺序访问资源（如都先更新 id=1 再更新 id=2），打破循环等待。
2. **缩短事务**：事务中只放必要的 SQL，不掺杂业务逻辑和网络 I/O。
3. **使用合适的索引**：避免无索引导致的锁升级（行锁变表锁，锁范围变大，死锁概率升高）。
4. **监控死锁频率**：如果死锁频繁发生（如每分钟几次），说明加锁顺序或事务设计有根本问题。
5. **应用层重试**：捕获 Error 1213，随机等待一段时间后自动重试。

### 「⚠️ 常见坑」

- **坑 1：把死锁当 bug 试图"修复"** — 死锁是正常的并发现象，InnoDB 已经帮你自动处理了（回滚一个事务）。应用层要做的是捕获 1213 错误并重试，而不是试图让死锁"永不发生"（在复杂业务中做不到）。
- **坑 2：事务中混入业务逻辑** — `BEGIN → SELECT ... FOR UPDATE → 在代码中做复杂计算（100ms）→ UPDATE → COMMIT`。这 100ms 的计算时间也持有锁，大大增加了死锁概率。**正确做法**：把计算逻辑放在事务前面，事务只包住最短的数据操作。
- **坑 3：死锁和锁等待分不清** — 死锁是循环等待（InnoDB 检测并自动打破），锁等待是单向阻塞（等待者一直等到持有者释放或超时）。两者表现不同：死锁立即返回错误 1213，锁等待表现为 SQL 执行卡住直到超时。

---

## 7. 锁等待超时

> 💡 **为什么需要关注锁等待超时？**

一个事务持有锁不释放，另一个事务排队等待——等多久？等到天荒地老吗？`innodb_lock_wait_timeout` 就是这个"耐心值"。默认 50 秒，到达超时后等待者收到超时错误，回滚当前语句（不是整个事务）。

### 怎么用

```sql
-- 查看当前锁等待超时设置
SHOW VARIABLES LIKE 'innodb_lock_wait_timeout';
-- 默认输出：50（秒）

-- 会话级别修改（当前连接有效）
SET innodb_lock_wait_timeout = 10;  -- 改为 10 秒

-- 全局修改（所有新连接生效，重启后失效）
SET GLOBAL innodb_lock_wait_timeout = 10;

-- 永久修改需写入配置文件 my.cnf：
-- [mysqld]
-- innodb_lock_wait_timeout = 10
```

### 超时后的表现

```sql
-- 会话 A 持有锁不释放
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;

-- 会话 B 尝试获取同一把锁
BEGIN;
SELECT * FROM accounts WHERE id = 1 FOR UPDATE;
-- 等待 50 秒后...
-- ERROR 1205 (HY000): Lock wait timeout exceeded; try restarting transaction
-- 注意：只回滚当前语句，会话 B 的事务仍然存在（未提交）
```

### 「⚠️ 常见坑」

- **坑 1：超时后事务未回滚** — `Lock wait timeout` 只回滚超时的那条语句，不回滚整个事务。`ROLLBACK` 需要显式执行或连接断开时自动触发。这意味着事务中的其他语句可能已经修改了数据，但在超时这条语句被跳过——这是个半完成的事务状态。**正确做法**：捕获 1205 错误后主动 ROLLBACK。
- **坑 2：全局值设置过小** — 把 `innodb_lock_wait_timeout` 设为 1 秒看似"快速失败"，但正常的写操作可能因为瞬间并发而被误杀。建议根据业务容忍度设置为 5-20 秒。在线交易系统短一些（5 秒），报表系统可以长一些（30 秒）。
- **坑 3：和 lock_wait_timeout 混淆** — `innodb_lock_wait_timeout` 是 InnoDB 行锁的等待超时，`lock_wait_timeout` 是元数据锁（MDL）的等待超时。这是两个不同的参数，后者控制的是 ALTER TABLE 等在获取 DDL 锁时的等待时间。

---

## 8. 乐观锁与悲观锁在应用层的实现

> 💡 **为什么需要区分乐观锁和悲观锁？**

不是所有并发控制都依赖于数据库层面的 `FOR UPDATE`。在许多业务场景中——尤其是读多写少的互联网应用——在应用代码中通过版本号实现的"乐观锁"更高效、更灵活。"乐观"的意思是你乐观地假设冲突很少发生，只在提交时做一次冲突检测；"悲观"则是你悲观地认为冲突随时发生，提前加锁独占资源。

两种策略没有优劣之分，只有场景适配之别。

### 悲观锁（Pessimistic Lock）

在操作数据之前就加锁，确保操作期间数据不被他人修改。

适用场景：写冲突频繁、数据一致性要求极高（如金融账户余额扣减），操作时间短。

**数据库层实现（MySQL）：**

```sql
BEGIN;
SELECT balance FROM accounts WHERE id = 1 FOR UPDATE;  -- 加悲观锁
-- 检查余额是否足够
UPDATE accounts SET balance = balance - 100 WHERE id = 1;
COMMIT;
```

原理：`FOR UPDATE` 确保从读到写之间，没有其他事务能修改或读取（当前读）这行数据。代价是降低了并发度——其他事务在提交之前只能等待。

### 乐观锁（Optimistic Lock）

操作时不加锁，只在提交更新时检查数据是否被其他人修改过——如果被改了，操作失败并重试。

适用场景：读多写少、冲突概率低（如用户编辑个人资料、商品信息修改），不希望在读阶段就持有锁。

**版本号实现：**

```sql
-- 表结构增加 version 字段
ALTER TABLE accounts ADD COLUMN version INT NOT NULL DEFAULT 0;

-- 更新时带上版本号条件
UPDATE accounts
SET balance = balance - 100, version = version + 1
WHERE id = 1 AND version = 1;  -- version 不匹配时影响行数为 0

-- 应用层检查 affected_rows：为 0 表示冲突，需要重试
```

**时间戳实现（备选方案）：**

```sql
ALTER TABLE accounts ADD COLUMN updated_at TIMESTAMP;

UPDATE accounts
SET balance = balance - 100, updated_at = NOW()
WHERE id = 1 AND updated_at = '2024-01-15 10:00:00';  -- 用旧时间戳做条件
```

版本号比时间戳更可靠（时间戳可能有精度问题），是工程中的首选。

### 「试一试」

```python
# 乐观锁的完整应用层实现（Python 伪代码）
import mysql.connector

def deduct_balance(conn, account_id, amount, max_retries=3):
    """
    通过乐观锁扣减余额，冲突时自动重试。
    参数：
        conn: 数据库连接
        account_id: 账户 ID
        amount: 扣减金额
        max_retries: 最大重试次数（默认 3 次）
    """
    for attempt in range(max_retries):
        # 步骤1：读取当前余额和版本号（不加锁）
        cursor = conn.cursor()
        cursor.execute(
            'SELECT balance, version FROM accounts WHERE id = %s',
            (account_id,)
        )
        row = cursor.fetchone()
        if row is None:
            raise Exception('账户不存在')
        balance, version = row

        # 步骤2：检查余额是否充足
        if balance < amount:
            raise Exception('余额不足')

        # 步骤3：带版本号更新（原子操作）
        cursor.execute(
            'UPDATE accounts SET balance = balance - %s, version = version + 1 '
            'WHERE id = %s AND version = %s',
            (amount, account_id, version)
        )
        conn.commit()

        # 步骤4：检查是否更新成功
        if cursor.rowcount > 0:
            return balance - amount  # 成功，返回新余额

        # 步骤5：冲突，准备重试
        print(f'版本冲突，第 {attempt + 1} 次重试...')

    raise Exception(f'乐观锁冲突，{max_retries} 次重试后仍失败')
```

### 悲观锁 vs 乐观锁：选型指南

| 维度 | 悲观锁 | 乐观锁 |
|------|--------|--------|
| 原理 | 先加锁再操作 | 操作后检查冲突 |
| 冲突概率 | 高冲突场景适合 | 低冲突场景适合 |
| 并发度 | 低（阻塞其他事务） | 高（不阻塞读取） |
| 事务长度 | 要求短事务 | 事务可较长 |
| 实现复杂度 | 简单（一条 FOR UPDATE） | 需版本号 + 重试逻辑 |
| 典型场景 | 库存扣减、转账、秒杀 | 用户资料修改、文章编辑 |
| MySQL支持 | 原生支持 | 应用层实现 |
| 死锁风险 | 存在 | 无（不持有数据库锁） |

如果有疑问，一个简单的判断规则：**如果两个用户同时操作同一条数据的概率超过 10%，用悲观锁；否则用乐观锁。**

### 「⚠️ 常见坑」

- **坑 1：乐观锁忘记处理冲突** — 只写了版本号条件但不检查 `affected_rows`，冲突时更新静默失败（影响行数为 0，代码以为成功了）。**正确做法**：每次乐观更新后必须检查受影响行数，为 0 时触发重试或报错。
- **坑 2：乐观锁 + 长事务** — 读取数据（`SELECT balance, version`）到执行更新之间间隔很长（如中间有用户交互），版本号大概率已经变了。乐观锁假设冲突概率低，但如果延迟太长，这个假设就不成立了。**正确做法**：读和写之间的间隔应尽可能短。
- **坑 3：悲观锁在 MySQL 中误用** — `SELECT ... FOR UPDATE` 在 READ COMMITTED 下只锁匹配行，在 REPEATABLE READ 下会额外加间隙锁。如果你不需要防幻读，可以给事务设置 `SET TRANSACTION ISOLATION LEVEL READ COMMITTED`，减少不必要的锁范围。

---

## 「✅ 你已经学会了什么」

- [ ] 我能从**粒度、模式、实现方式**三个维度对 MySQL 锁进行分类
- [ ] 我理解 **S 锁（共享锁）和 X 锁（排他锁）** 的兼容规则，会用 `FOR SHARE` 和 `FOR UPDATE` 显式加锁
- [ ] 我能区分 **记录锁（Record Lock）、间隙锁（Gap Lock）、临键锁（Next-Key Lock）** 三种行锁形态及其适用场景
- [ ] 我理解什么是**幻读**，知道间隙锁和临键锁如何防止幻读
- [ ] 我知道**意向锁**的作用——在表级别标记"有行被锁了"，以及它只在表锁场景下产生冲突
- [ ] 我知道**全局锁**（FTWRL）的用途和风险，以及 InnoDB 的 `--single-transaction` 替代方案
- [ ] 我能列出**死锁的四个必要条件**，会用 `SHOW ENGINE INNODB STATUS` 排查死锁，知道加锁顺序是预防死锁的关键
- [ ] 我理解 `innodb_lock_wait_timeout` 的含义，知道超时后只回滚当前语句而非整个事务
- [ ] 我能区分**乐观锁和悲观锁**，知道版本号实现的乐观锁代码写法，能根据场景做选型

---

## 「📚 延伸阅读」

- 想深入了解：搜索 "MySQL 8.0 InnoDB Locking 官方文档" 和 "InnoDB 行锁算法源码分析"
- 相关知识点：事务与隔离级别（MVCC 如何减少锁的使用）、索引原理（锁加在索引上而非数据行上）
- 实战方向：秒杀系统中的库存扣减锁设计、分布式锁（Redis / ZooKeeper）与数据库锁的配合
- 进阶话题：多版本并发控制（MVCC）的内部机制、元数据锁（MDL）与 DDL 操作、死锁检测算法的实现细节、InnoDB 锁的内存结构
