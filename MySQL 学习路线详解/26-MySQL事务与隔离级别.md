# MySQL 事务与隔离级别（MySQL Transaction & Isolation Levels）

> 📌 **适用版本**：MySQL 8.0+（InnoDB 引擎，核心概念适用于所有关系型数据库）
> 📖 **前置要求**：建议已了解 InnoDB 存储引擎的基本特性（参见 `23-MySQL存储引擎详解.md`），以及基本的 SQL 操作（INSERT、UPDATE、DELETE、SELECT）

---

## 1. 事务（Transaction）的定义与 ACID 特性

### 「为什么需要它」

> 💡 **为什么数据库需要"事务"这个概念？**

你在手机银行上给朋友转账 500 元。这个操作在数据库层面分为两步：

```
① UPDATE accounts SET balance = balance - 500 WHERE id = 1;   -- 你的账户减 500
② UPDATE accounts SET balance = balance + 500 WHERE id = 2;   -- 朋友的账户加 500
```

现在假设第 ① 步执行后，数据库服务器断电了——你的钱少了 500，但朋友没收到。从银行的角度，这 500 元凭空消失了。这就是没有事务保护的后果。

**事务（Transaction）是一组数据库操作，它们被视为一个不可分割的工作单元**——要么全部执行成功，要么全部回滚（Rollback）到执行前的状态，不允许出现"执行了一半"的中间状态。

### 「怎么用」— ACID 逐特性拆解

| 特性 | 英文全称 | 通俗解释 | 数据库如何保证 |
|------|----------|----------|---------------|
| **A — 原子性** | Atomicity | "要么全做，要么全不做" | Undo Log（回滚日志）记录修改前的值，失败时回滚 |
| **C — 一致性** | Consistency | "事务前后数据都符合业务规则" | 约束（约束）+ 触发器（Trigger）+ 应用逻辑共同保证 |
| **I — 隔离性** | Isolation | "多个事务同时操作互不干扰" | 锁（Lock）+ MVCC（多版本并发控制），见本章后续 |
| **D — 持久性** | Durability | "事务提交后数据永久保存，即使断电" | Redo Log（重做日志）先写日志再异步刷盘，崩溃后重放 |

**ACID 的实现机制**（InnoDB 引擎）：

```
原子性（Atomicity）
    └── Undo Log：记录事务修改前的旧值，ROLLBACK 时将数据恢复为旧值

一致性（Consistency）
    ├── 约束（PRIMARY KEY / FOREIGN KEY / CHECK / NOT NULL / UNIQUE）→ 拒绝非法数据
    ├── Undo Log → 回滚非法事务
    └── Redo Log → 崩溃恢复时保证一致性

隔离性（Isolation）
    ├── 锁（行锁、间隙锁、临键锁）→ 阻止冲突写
    └── MVCC（多版本并发控制）→ 实现快照读，读不阻塞写

持久性（Durability）
    └── Redo Log + Doublewrite Buffer → 先写日志（WAL），崩溃后重放已提交的事务
```

### 「试一试」

```sql
-- 模拟转账事务，验证 ACID 的原子性和持久性

-- 步骤1：创建账户表
CREATE TABLE accounts (
    id INT PRIMARY KEY AUTO_INCREMENT,
    owner VARCHAR(20) NOT NULL,
    balance DECIMAL(10, 2) NOT NULL DEFAULT 0.00
) ENGINE=InnoDB;   -- 必须是 InnoDB！MyISAM 不支持事务

INSERT INTO accounts (owner, balance) VALUES ('张三', 1000.00), ('李四', 500.00);

-- 步骤2：执行转账事务（正常流程：提交）
START TRANSACTION;
UPDATE accounts SET balance = balance - 300 WHERE id = 1;   -- 张三 -300
UPDATE accounts SET balance = balance + 300 WHERE id = 2;   -- 李四 +300
COMMIT;   -- 提交，修改永久生效

SELECT * FROM accounts;
-- 输出：1 张三 700.00 | 2 李四 800.00

-- 步骤3：模拟转账失败（回滚）
START TRANSACTION;
UPDATE accounts SET balance = balance - 500 WHERE id = 1;   -- 张三 -500
-- 此时发现李四账户被冻结，放弃转账
ROLLBACK;   -- 回滚，张三的扣款被撤销

SELECT * FROM accounts;
-- 输出：1 张三 700.00（回滚后恢复到步骤2之后的值）
--      2 李四 800.00
-- ↑ 原子性验证：步骤3的两步中没有"只扣款未到账"的中间状态

-- 步骤4：验证持久性
-- COMMIT 后即使立即重启 MySQL，已提交的数据也不会丢失
-- （无法直接在 SQL 中演示，但理解：Redo Log 在 COMMIT 时已写入磁盘）
```

### 「⚠️ 常见坑」

- **坑 1：MyISAM 表忽略事务指令** — `START TRANSACTION` + `UPDATE` + `ROLLBACK` 在 MyISAM 表上，ROLLBACK 无效，UPDATE 直接永久生效。所有需要事务的表必须使用 InnoDB 引擎。
- **坑 2：MySQL 默认自动提交（Auto-Commit）** — `SHOW VARIABLES LIKE 'autocommit';` 默认为 ON，即每条 SQL 语句都是一个独立的事务、执行后自动 COMMIT。如果没有显式 `START TRANSACTION`，`UPDATE` 执行后就无法回滚了。用 `SET autocommit = 0;` 可以关闭自动提交，但生产环境应谨慎使用。
- **坑 3：依赖 UNDO 日志存储"足够"的回滚信息** — InnoDB 的 Undo Log 占用表空间，且依赖 `innodb_undo_log_truncate` 配置回收。长事务会阻止 Undo Log 清理，导致 Undo 表空间不断膨胀，占用大量磁盘空间。

---

## 2. 并发事务带来的三大问题

### 「为什么需要它」

> 💡 **两个事务同时执行时，可能会发生什么？**

没有隔离性保护时，两个并发事务会互相看到对方的中间状态，导致三种数据异常：

| 问题 | 英文 | 场景描述 | 类比 |
|------|------|----------|------|
| **脏读** | Dirty Read | 事务 A 读到了事务 B **未提交的修改** | 看到别人草稿箱里还没发出的邮件 |
| **不可重复读** | Non-Repeatable Read | 事务 A 内两次读同一行，结果不同（事务 B 在两次读之间**修改并提交**了该行） | 看同一本书的第一页，翻了几页再回来，那一页被换成了修订版 |
| **幻读** | Phantom Read | 事务 A 内两次查同一范围，行数不同（事务 B 在两次查之间**插入**了新行） | 点名时点了两次，第二次多了一个人（有人中途进来了） |

### 「怎么用」— 逐一演示

**脏读（Dirty Read）**：

| 步骤 | 会话 A | 会话 B |
|------|--------|--------|
| 1 | `START TRANSACTION;` | `START TRANSACTION;` |
| 2 | `SELECT balance FROM accounts WHERE id=1;` → 700 | |
| 3 | | `UPDATE accounts SET balance=1000 WHERE id=1;`（未提交） |
| 4 | `SELECT balance FROM accounts WHERE id=1;` → **1000**（脏读！） | |
| 5 | | `ROLLBACK;`（撤销修改） |
| 6 | 会话 A 读到的 1000 是"脏数据"，从未真正存在过 | |

**不可重复读（Non-Repeatable Read）**：

| 步骤 | 会话 A | 会话 B |
|------|--------|--------|
| 1 | `START TRANSACTION;` | |
| 2 | `SELECT balance FROM accounts WHERE id=1;` → 700 | |
| 3 | | `START TRANSACTION;` |
| 4 | | `UPDATE accounts SET balance=900 WHERE id=1;` |
| 5 | | `COMMIT;` |
| 6 | `SELECT balance FROM accounts WHERE id=1;` → **900**（不可重复读！） | |
| 7 | 会话 A 在同一事务内两次读同一行，得到不同结果 | |

**幻读（Phantom Read）**：

| 步骤 | 会话 A | 会话 B |
|------|--------|--------|
| 1 | `START TRANSACTION;` | |
| 2 | `SELECT COUNT(*) FROM accounts WHERE balance>500;` → 2 | |
| 3 | | `START TRANSACTION;` |
| 4 | | `INSERT INTO accounts (owner, balance) VALUES ('王五', 800);` |
| 5 | | `COMMIT;` |
| 6 | `SELECT COUNT(*) FROM accounts WHERE balance>500;` → **3**（幻读！） | |
| 7 | 会话 A 在同一事务内两次查同一范围，多了一行 | |

### 「试一试」

```sql
-- 创建测试环境（需要同时打开两个 MySQL 客户端窗口/连接）

-- 会话 A 和 会话 B 同时执行：
CREATE TABLE bank (
    id INT PRIMARY KEY,
    holder VARCHAR(20),
    balance DECIMAL(10, 2)
) ENGINE=InnoDB;

INSERT INTO bank VALUES (1, 'Alice', 1000.00), (2, 'Bob', 2000.00), (3, 'Charlie', 1500.00);

-- ========== 演示 1：脏读（READ UNCOMMITTED 隔离级别下发生） ==========
-- 会话 A：设置最低隔离级别
SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;
-- 会话 B：同样设置
SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;

-- 会话 A：
START TRANSACTION;
SELECT id, balance FROM bank WHERE id = 1;
-- 输出：1 | 1000.00

-- 会话 B（同时）：
START TRANSACTION;
UPDATE bank SET balance = 500.00 WHERE id = 1;
-- 注意：尚未提交！

-- 会话 A（此时查询）：
SELECT id, balance FROM bank WHERE id = 1;
-- 输出：1 | 500.00   ← 脏读！读到了会话 B 未提交的修改

-- 会话 B：
ROLLBACK;  -- B 撤销了修改

-- 会话 A 读到的 500.00 从未真正存在于数据库中
-- 演示结束，恢复隔离级别：
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;

-- ========== 演示 2：不可重复读（READ COMMITTED 隔离级��下发生） ==========
-- 会话 A：
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
START TRANSACTION;
SELECT balance FROM bank WHERE id = 1;
-- 第一次读：1000.00

-- 会话 B：
START TRANSACTION;
UPDATE bank SET balance = 800.00 WHERE id = 1;
COMMIT;

-- 会话 A（此时再次查询）：
SELECT balance FROM bank WHERE id = 1;
-- 第二次读：800.00 ← 不可重复读！同一事务内两次读取不同

-- ========== 演示 3：幻读（REPEATABLE READ 下部分场景仍可能发生） ==========
-- 会话 A：
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT COUNT(*) FROM bank WHERE balance > 800;
-- 第一次查：假设 2 行

-- 会话 B：
START TRANSACTION;
INSERT INTO bank VALUES (4, 'David', 1200.00);
COMMIT;

-- 会话 A（此时再次查询）：
SELECT COUNT(*) FROM bank WHERE balance > 800;
-- MySQL REPEATABLE READ 下通常仍为 2（当前读避免了幻读）
-- 但如果执行 SELECT ... FOR UPDATE（当前读），可能为 3

-- 恢复默认隔离级别：
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
```

### 「⚠️ 常见坑」

- **坑 1：混淆"不可重复读"和"脏读"** — 脏读是读到了"未提交的修改"，不可重复读是读到了"已提交的修改"。前者涉及未提交的事务，后者涉及已提交的事务。区分这一点的关键是数据修改是否已经被 COMMIT。
- **坑 2：混淆"幻读"和"不可重复读"** — 不可重复读是同一行数据被**修改**了，幻读是**多了一行或少了一行**（INSERT/DELETE 导致的集合变化）。前者针对已存在的行，后者针对行的存在性。
- **坑 3：在生产环境随意降低隔离级别来"提高性能"** — READ UNCOMMITTED 几乎不应该用于任何生产环境（脏读带来的数据错误远比性能提升严重）。READ COMMITTED 在某些高并发场景下可以作为 REPEATABLE READ 的替代，但要评估不可重复读对业务逻辑的影响。

---

## 3. 四种隔离级别详解

### 「为什么需要它」

> 💡 **事务隔离级别就是"我可以接受什么程度的数据不一致"的声明。**

完全串行执行所有事务当然没有并发问题，但性能差到不可接受。完全不隔离虽然快，但数据可能乱到无法使用。**隔离级别（Isolation Level）就是在这两个极端之间取平衡**——你声明一个级别，数据库保证在该级别下不会出现特定类型的并发问题，并可能在该级别下产生特定的性能开销。

### 「怎么用」

四种隔离级别从低到高排列，以及它们能防止的问题：

| 隔离级别 | 脏读 | 不可重复读 | 幻读 | 并发性能 | MySQL InnoDB 实现 |
|----------|------|------------|------|----------|-------------------|
| **READ UNCOMMITTED** | ❌ 可能 | ❌ 可能 | ❌ 可能 | 最高 | 基本不用 |
| **READ COMMITTED** | ✅ 防止 | ❌ 可能 | ❌ 可能 | 高 | 每次查询创建新快照 |
| **REPEATABLE READ**（MysQL 默认） | ✅ 防止 | ✅ 防止 | ✅ 部分防止 | 中 | 事务内第一次查询创建快照 + 间隙锁 |
| **SERIALIZABLE** | ✅ 防止 | ✅ 防止 | ✅ 防止 | 最低 | 所有 SELECT 自动转为 SELECT ... FOR SHARE |

**各���别的内部实现关键区别**：

```
READ UNCOMMITTED
    └── 不加锁，不创建快照，直接读最新数据（即使未提交）
        读取最快，但数据可能从未真正存在

READ COMMITTED
    └── 每次 SELECT 创建新的读取视图（Read View）
        同一事务内两次 SELECT 可能看到不同结果（不可重复读的根源）
        但每次读到的都是已提交的数据（无脏读）

REPEATABLE READ（InnoDB 默认）
    └── 事务第一次 SELECT 时创建读取视图，后续 SELECT 复用同一视图
        同一事务内两次 SELECT 看到相同结果（防止不可重复读）
        加上间隙锁（Gap Lock）防止幻读（SELECT ... FOR UPDATE 时生效）

SERIALIZABLE
    └── 所有普通 SELECT 自动转为 SELECT ... FOR SHARE（读加共享锁）
        所有读写都串行化，并发度最低但一致性最高
```

### 「试一试」

```sql
-- 快速验证各隔离级别的核心行为

-- 查看当前隔离级别
SELECT @@transaction_isolation;
-- MySQL 8.0 默认输出：REPEATABLE-READ
-- MySQL 5.7 使用 @@tx_isolation（此变量在 8.0 中已废弃）

-- 查看全局和会话级别的隔离级别
SELECT 
    @@global.transaction_isolation AS 全局隔离级别,
    @@session.transaction_isolation AS 本连接隔离级别;

-- 设置隔离级别的语法
-- 方式1：修改当前会话的隔离级别（只影响当前连接）
SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE;

-- 方式2：修改全局默认隔离级别（影响所有新连接，需 SUPER 权限）
SET GLOBAL TRANSACTION ISOLATION LEVEL READ COMMITTED;

-- 方式3：在配置文件中永久设置（my.cnf）
-- [mysqld]
-- transaction_isolation = READ-COMMITTED
```

### 「⚠️ 常见坑」

- **坑 1：修改全局隔离级别后当前连接不受影响** — `SET GLOBAL` 只影响**新建立的连接**。当前连接需要 `SET SESSION` 单独修改。务必在调试时确认 `SELECT @@transaction_isolation` 显示的值是你期望的。
- **坑 2：主从复制架构中各节点的隔离级别不一致** — 主库（Master）可能设为 READ COMMITTED 追求写入性能，从库（Slave）设为 REPEATABLE READ 保证读一致性。如果读写分离的路由没配好，同一个用户请求可能在主库和从库读到不同的隔离级别结果。
- **坑 3：隔离级别设为 SERIALIZABLE 导致死锁暴增** — SERIALIZABLE 会将所有普通 SELECT 转成加锁读，这意味着两个事务同时对同一范围执行 SELECT 就可能彼此阻塞。这在业务高峰时极易导致大量死锁，需要搭配完善的死锁检测和重试机制。

---

## 4. MySQL 默认为 REPEATABLE READ 的原因

### 「为什么需要它」

> 💡 **为什么 MySQL 选择了"非标准"的默认隔离级别？**

SQL 标准规定 READ COMMITTED 为默认隔离级别——PostgreSQL、Oracle 和 SQL Server 都遵循这个标准。唯独 MySQL（InnoDB）选择了 REPEATABLE READ。这个历史决定源于 InnoDB 特有的 **Binlog 同步需求**和 **MVCC 实现**。

### 核心原因

**1. 基于语句的 Binlog 复制（Statement-Based Replication）**

MySQL 早期主从复制依赖 binlog 文件中记录的 SQL 语句（而非行的变更前后值）。如果默认级别是 READ COMMITTED，在从库重放 SQL 时，可能因为执行顺序不同而产生与主库不同的结果。REPEATABLE READ 保证了同一个事务内的查询快照不变，使得 binlog 中的 SQL 在主从两端的执行结果一致。

**2. InnoDB 的 MVCC 实现天然适合 REPEATABLE READ**

InnoDB 的 MVCC 在 REPEATABLE READ 级别下，整个事务复用同一个 Read View（读取视图）。这个实现天然保证了不可重复读不会发生——事务内的快照在一个事务的过程中始终不变。READ COMMITTED 则需要在每次 SELECT 时创建新的 Read View，实现更复杂但对"同一事务内一致性"的保证更弱。

**3. 间隙锁（Gap Lock）配合 REPEATABLE READ 防止幻读**

InnoDB 在 REPEATABLE READ 级别下对 `SELECT ... FOR UPDATE` 等当前读操作增加了间隙锁，在相当程度上防止了幻读。而 READ COMMITTED 级别不启用间隙锁，无法防止幻读，数据一致性保障更弱。

**简单总结**：

| 方面 | REPEATABLE READ 的优势 |
|------|------------------------|
| Binlog 兼容 | 保证基于语句的复制在主从结果一致 |
| MVCC 实现 | 一个事务一个快照，实现简洁高效 |
| 并发问题 | 防止脏读 + 不可重复读，通过间隙锁防大部分幻读 |

### 「⚠️ 常见坑」

- **坑 1：认为 REPEATABLE READ 下完全没有幻读** — MySQL InnoDB 的 REPEATABLE READ 通过间隙锁防止了幻读的部分场景，但不是全部。如果事务 A 使用快照读（普通 SELECT），事务 B 插入了新行，快照读确实看不到新行。但如果事务 A 先做了快照读再执行 `SELECT ... FOR UPDATE`（当前读），可能会看到新插入的行。如果需要绝对的幻读防护，需要 SERIALIZABLE。
- **坑 2：基于 ROW 格式的 binlog 时代不需要局限于 REPEATABLE READ** — 如果你的 MySQL 主从复制使用的 binlog 格式是 ROW（MySQL 5.7+ 默认），那么 READ COMMITTED 级别也能保证主从一致性。在使用 ROW 格式的 binlog 后，国外互联网公司很多都将默认隔离级别改为 READ COMMITTED（如 Uber、GitHub）。
- **坑 3：用 Oracle/PostgreSQL 的默认行为来推测 MySQL** — Oracle 和 PostgreSQL 默认 READ COMMITTED，并不意味着 MySQL 也应该这样做。两者的 MVCC 实现、锁机制、复制协议完全不同，默认隔离级别的差异是底层架构差异的结果，不是哪个更好。理解原因比争论哪种更好更有价值。

> 📖 **知识扩展**：随着 MySQL 8.0 的 ROW 格式 binlog 成为默认，越来越多的企业开始将隔离级别从 REPEATABLE READ 改为 READ COMMITTED。理由：① READ COMMITTED 不使用间隙锁，大量减少了锁冲突和死锁几率；② 在基于 ROW 格式的复制中，主从一致性不再依赖 REPEATABLE READ 的语句可重复性。GitHub 的 MySQL 高可用团队就公开分享了他们切换到 READ COMMITTED 后死锁率大幅下降的经验。但要注意：改隔离级别前务必确认所有依赖"事务内一致性快照"的业务逻辑不会受影响。

---

## 5. 隔离级别演示（多 SESSION 并发验证）

### 「为什么需要它」

> 💡 **只看理论记不住——必须亲手在两个窗口中跑一遍"**

理解并发事务行为的最好方式就是在两个 MySQL 连接中同时执行 SQL，亲眼观察数据在不同隔离级别下的差异。本节提供一个可直接执行的并发演示脚本。

### 「怎么用」

**👥 演示前置准备**（在所有会话中同时执行以下建表+插入）：

```sql
-- 所有会话 A 和 B 中都要连接到同一个数据库
CREATE TABLE iso_test (
    id INT PRIMARY KEY,
    value INT NOT NULL
) ENGINE=InnoDB;

INSERT INTO iso_test VALUES (1, 100);
INSERT INTO iso_test VALUES (2, 200);
```

#### 👥 演示 1：READ UNCOMMITTED（脏读发生）

| 步骤 | 会话 A | 会话 B |
|:----:|--------|--------|
| 1 | `SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;` | `SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;` |
| 2 | `START TRANSACTION;` | |
| 3 | `SELECT value FROM iso_test WHERE id=1;` → **100** | |
| 4 | | `START TRANSACTION;` |
| 5 | | `UPDATE iso_test SET value=500 WHERE id=1;` |
| 6 | `SELECT value FROM iso_test WHERE id=1;` → **500** ← 脏读！ | |
| 7 | | `ROLLBACK;` |
| 8 | `COMMIT;` | |

**现象**：会话 A 在步骤 6 读到了 500——但这个值从未被 COMMIT，随后被回滚了。这是脏读。

#### 👥 演示 2：READ COMMITTED（不可重复读发生，无脏读）

| 步骤 | 会话 A | 会话 B |
|:----:|--------|--------|
| 1 | `SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;` | |
| 2 | `START TRANSACTION;` | |
| 3 | `SELECT value FROM iso_test WHERE id=1;` → **100** | |
| 4 | | `START TRANSACTION;` |
| 5 | | `UPDATE iso_test SET value=700 WHERE id=1;` |
| 6 | | `COMMIT;` |
| 7 | `SELECT value FROM iso_test WHERE id=1;` → **700** ← 不可重复读！ | |
| 8 | `COMMIT;` | |

**现象**：会话 A 两次读同一行得到不同结果（100 vs 700）。注意步骤 5 中会话 B 未提交时，会话 A 不会读到 500（无脏读）。但当 B 提交后，A 就读到了新值（不可重复读）。

#### 👥 演示 3：REPEATABLE READ（不可重复读被防止）

| 步骤 | 会话 A | 会话 B |
|:----:|--------|--------|
| 1 | `SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;` | |
| 2 | `START TRANSACTION;` | |
| 3 | `SELECT value FROM iso_test WHERE id=1;` → **当前值** | |
| 4 | | `START TRANSACTION;` |
| 5 | | `UPDATE iso_test SET value=999 WHERE id=1;` |
| 6 | | `COMMIT;` |
| 7 | `SELECT value FROM iso_test WHERE id=1;` → **仍是步骤3的值** | |
| 8 | `COMMIT;` | |

**现象**：即使在步骤 6 中会话 B 已经 COMMIT，会话 A 在步骤 7 读到的仍是步骤 3 时的旧值——**同一事务内的快照不变**。

#### 👥 演示 4：SERIALIZABLE（最高隔离，但面临锁等待）

| 步骤 | 会话 A | 会话 B |
|:----:|--------|--------|
| 1 | `SET SESSION TRANSACTION ISOLATION LEVEL SERIALIZABLE;` | |
| 2 | `START TRANSACTION;` | |
| 3 | `SELECT * FROM iso_test WHERE id=1;` → 正常返回 | |
| 4 | | `START TRANSACTION;` |
| 5 | | `INSERT INTO iso_test VALUES (3, 300);` |
| 6 | | → 操作挂起（等待会话 A 的锁释放） |
| 7 | `COMMIT;` | → 会话 A 提交释放锁 |
| 8 | | 会话 B 的 INSERT 立即执行（或在超时后报错） |

**现象**：SERIALIZABLE 将所有普通 SELECT 转为 SELECT ... FOR SHARE（加共享锁），阻止其他事务修改这些范围内的数据。

### 「试一试」

```sql
-- 在同一个数据库连接中，一条隔离级别下的行为验证

-- 准备工作（如已创建可跳过）
CREATE TABLE iso_demo (id INT PRIMARY KEY, val INT);
INSERT INTO iso_demo VALUES (1, 10), (2, 20);

-- 验证 REPEATABLE READ 的快照行为
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT val FROM iso_demo WHERE id = 1;
-- 输出：10

-- 在另一个会话中执行：UPDATE iso_demo SET val = 99 WHERE id = 1; COMMIT;
-- 然后回到当前会话继续：

SELECT val FROM iso_demo WHERE id = 1;
-- 仍输出：10（快照读，看不到另一会话的已提交修改）
-- 原因：事务的快照在第一次 SELECT 时创建，之后不变

COMMIT;

-- 提交后再查，就可以看到最新的值了
SELECT val FROM iso_demo WHERE id = 1;
-- 输出：99（其他会话的修改已经可见）
```

### 「⚠️ 常见坑」

- **坑 1：多会话演示中忘记在两个窗口分别 SET 隔离级别** — 每个连接的隔离级别是独立的。会话 A 设置了 READ UNCOMMITTED，不等于会话 B 也用了同样的级别。演示前需确保两个连接都执行了 `SET SESSION TRANSACTION ISOLATION LEVEL`。
- **坑 2：演示时用了同一个数据库连接/工具的两个 Tab** — 很多 IDE（如 Navicat、DBeaver）的不同 Tab 可能共享同一个连接，导致隔离级别设置互相覆盖。演示并发行为必须用**完全独立的两个连接**——推荐用 MySQL 命令行客户端开两个单独的终端窗口。
- **坑 3：演示 SERIALIZABLE 时 INSERT 不阻塞** — SERIALIZABLE 的锁范围是基于查询条件的。如果 `WHERE` 条件精确命中了行（如 `WHERE id=1`），锁的是单行。`INSERT` 可能因为插入的行不在已锁定的行范围内而不阻塞。正确演示需要用范围查询触发间隙锁。

---

## 6. 事务控制语句详解

### 「为什么需要它」

> 💡 **事务不只 COMMIT 和 ROLLBACK——SAVEPOINT 让你在大事务中"部分回滚"**

一个包含 10 步的大事务中，如果第 8 步失败了，你不需要把前面 7 步全回滚——可以用 `SAVEPOINT` 创建检查点，只回滚到检查点位置。这对于复杂业务逻辑（如批量数据迁移、多步订单处理）非常实用。

### 「怎么用」

**全套事务控制语句**：

| 语句 | 作用 | 执行后事务状态 |
|------|------|---------------|
| `START TRANSACTION` 或 `BEGIN` | 开启一个新事务 | 活跃（Active） |
| `COMMIT` | 提交当前事务，所有修改永久生效 | 结束 |
| `ROLLBACK` | 回滚当前事务，撤销所有未提交的修改 | 结束 |
| `SAVEPOINT 名称` | 在当前事务内创建一个保存点 | 活跃（可回滚到此处） |
| `ROLLBACK TO SAVEPOINT 名称` | 回滚到指定保存点，保留保存点之前的修改 | 活跃（继续） |
| `RELEASE SAVEPOINT 名称` | 删除一个保存点（释放资源） | 活跃 |

**自动提交行为**：

```sql
-- 查看当前自动提交状态
SHOW VARIABLES LIKE 'autocommit';
-- MySQL 默认：autocommit = ON

-- autocommit=ON 时：
--   每条 INSERT/UPDATE/DELETE 自动成为一个事务并自动 COMMIT
--   无法 ROLLBACK 一条刚刚执行的 UPDATE

-- autocommit=OFF 时：
--   所有 SQL 都在一个隐式事务中，直到显式 COMMIT 或 ROLLBACK
--   注意：长期运行的不提交事务会持有锁，影响其他连接
SET autocommit = 0;
-- 使用完后要恢复：
SET autocommit = 1;
```

### 「试一试」

```sql
-- 完整演示事务控制语句

-- 准备工作
CREATE TABLE inventory (
    id INT PRIMARY KEY,
    product VARCHAR(50),
    stock INT
) ENGINE=InnoDB;

INSERT INTO inventory VALUES 
    (1, '机械键盘', 100),
    (2, '无线鼠标', 50),
    (3, '显示器', 30);

-- ===== 场景：批量扣库存，部分步骤出错时部分回滚 =====

START TRANSACTION;

-- 步骤1：扣键盘库存 10（成功）
UPDATE inventory SET stock = stock - 10 WHERE id = 1;
SAVEPOINT after_keyboard;   -- 保存点1：键盘扣完
SELECT id, product, stock FROM inventory WHERE id = 1;
-- 输出：1 机械键盘 90

-- 步骤2：扣鼠标库存 5（成功）
UPDATE inventory SET stock = stock - 5 WHERE id = 2;
SAVEPOINT after_mouse;      -- 保存点2：鼠标扣完
SELECT id, product, stock FROM inventory WHERE id = 2;
-- 输出：2 无线鼠标 45

-- 步骤3：扣显示器库存 40（失败！——库存只有 30，不够扣）
-- 业务规则要求 stock 不能为负，用 CHECK 约束
-- 但假设我们发现库存不足，决定只回滚显示器这一步
ROLLBACK TO SAVEPOINT after_mouse;   -- 回滚到扣完鼠标的状态

-- 检查：键盘和鼠标的扣减保留了，显示器未动
SELECT id, product, stock FROM inventory;
-- 输出：
-- 1 机械键盘 90    ← 保留
-- 2 无线鼠标 45    ← 保留
-- 3 显示器   30    ← 未扣（回滚了）

-- 释放不用的保存点
RELEASE SAVEPOINT after_mouse;
RELEASE SAVEPOINT after_keyboard;

-- 提交最终结果
COMMIT;

-- ===== 验证 SAVEPOINT 在 ROLLBACK 后被清除 =====
START TRANSACTION;
UPDATE inventory SET stock = 100 WHERE id = 3;
SAVEPOINT sp1;
ROLLBACK;    -- 完全回滚，sp1 也被清除

-- SAVEPOINT sp1 在 ROLLBACK 之后不存在：
-- ROLLBACK TO SAVEPOINT sp1;  -- 错误：SAVEPOINT sp1 does not exist

-- ===== 演示 autocommit = OFF 的行为 =====
SET autocommit = 0;

INSERT INTO inventory VALUES (4, '耳机', 200);
-- 注意：此时没有 COMMIT，但 autocommit=OFF 时数据在当前连接可见
-- 其他连接看不到这个 INSERT
SELECT * FROM inventory WHERE id = 4;
-- 输出：4 耳机 200

-- 其他连接查询：
-- SELECT * FROM inventory WHERE id = 4;
-- 输出：空（看不到未提交的 INSERT）

ROLLBACK;   -- 回滚（因为 autocommit=OFF）
SET autocommit = 1;   -- 恢复默认

SELECT * FROM inventory WHERE id = 4;
-- 输出：空（回滚后数据消失）
```

### 「⚠️ 常见坑」

- **坑 1：SAVEPOINT 名称在事务结束后不再存在** — COMMIT 或 ROLLBACK 后，所有 SAVEPOINT 自动被清除。不要在事务结束后还尝试 `ROLLBACK TO SAVEPOINT`。
- **坑 2：过多 SAVEPOINT 增加事务开销** — 每个 SAVEPOINT 都需要额外记录回滚段信息。在大批量更新的事务中不要每 100 行就创建一个 SAVEPOINT，只在关键的"可能失败"的步骤前后设保存点。
- **坑 3：autocommit=OFF 后忘记 COMMIT** — 一个 autocommit=OFF 的连接如果开启了一个事务但从未 COMMIT，事务会一直持有锁。尤其在应用代码中，`SET autocommit=0` 后如果出现异常退出 COMMIT 关闭，锁会持续直到超时或被 DBA 手动 KILL。

---

## 7. 查看和设置隔离级别

### 「为什么需要它」

> 💡 **排查数据一致性问题时，第一步永远是确认隔离级别。**

一个应用的开发环境用 REPEATABLE READ 测试通过，上线到生产环境后却出现了"偶尔读到脏数据"的问题——排查到最后发现生产环境被前任 DBA 改成了 READ COMMITTED。本节汇总所有查看、修改和持久化隔离级别的方法。

### 「怎么用」

```sql
-- ========== 查看 ==========

-- 方法1：查看当前连接的隔离级别
SELECT @@transaction_isolation;
-- MySQL 8.0 推荐

-- 方法2：查看全局 + 会话隔离级别
SELECT 
    @@global.transaction_isolation AS global_level,
    @@session.transaction_isolation AS session_level;

-- 方法3：通过 SHOW VARIABLES 查看
SHOW VARIABLES LIKE 'transaction_isolation';
-- 输出：transaction_isolation | REPEATABLE-READ
-- 注意：SHOW 显示的是会话级别

-- ========== 设置（优先级从高到低） ==========

-- ① 会话级别（仅当前连接生效，断开后恢复全局默认值）
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;

-- ② 全局级别（影响之后新建的所有连接，当前连接不受影响，重启后失效）
SET GLOBAL TRANSACTION ISOLATION LEVEL READ COMMITTED;

-- ③ 配置文件永久生效（my.cnf 或 my.ini）
-- [mysqld]
-- transaction_isolation = READ-COMMITTED
-- 修改后需重启 MySQL

-- ④ 启动参数（启动时指定）
-- mysqld --transaction-isolation=READ-COMMITTED
```

**设置后验证**：

```sql
-- 修改会话级别后立即验证
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
SELECT @@session.transaction_isolation;
-- 期望输出：READ-COMMITTED

-- 打开一个新连接，验证全局设置不影响当前连接
-- 新連接中执行：
SELECT @@transaction_isolation;
-- 如果只执行了 SET SESSION，新连接仍为全局默认值
```

### 「试一试」

```sql
-- 完整操作流程

-- 步骤1：记录当前状态
SELECT 
    @@global.transaction_isolation AS '全局',
    @@session.transaction_isolation AS '会话';

-- 步骤2：仅修改当前会话的隔离级别
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;

-- 步骤3：验证当前会话已改变
SELECT @@session.transaction_isolation;
-- 输出：READ-COMMITTED

-- 步骤4：验证全局级别未变
SELECT @@global.transaction_isolation;
-- 输出：REPEATABLE-READ（或其他全局默认值）

-- 步骤5：恢复会话级别
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
-- 或直接关闭当前连接，重连后自动恢复全局默认级别
```

### 「⚠️ 常见坑」

- **坑 1：SHOW VARIABLES 和 SELECT @@ 可能展示不同结果** — `SHOW VARIABLES LIKE 'transaction_isolation';` 展示的是会话级别。为了准确，使用 `SELECT @@global.transaction_isolation` 和 `@@session.transaction_isolation` 区分。
- **坑 2：配置文件中的值带了空格或大小写错误** — MySQL 对隔离级别的关键字对大小写不敏感，但带空格会导致配置无效。配置文件中应写：`transaction_isolation=READ-COMMITTED`（等号前后无空格，用连字符连接）。
- **坑 3：MySQL 5.7 使用 @@tx_isolation 变量** — MySQL 8.0 将 `@@tx_isolation` 更名为 `@@transaction_isolation`。在 5.7 中旧名称仍可用，在 8.0 中旧名称已弃用但兼容。为兼容性，检查 MySQL 版本或用两者之一。

---

## ✅ 你已经学会了什么

- [ ] 我理解事务的定义：一组不可分割的数据库操作，要么全成功要么全回滚
- [ ] 我能背诵并解释 ACID 四大特性（原子性、一致性、隔离性、持久性）
- [ ] 我知道 InnoDB 用 Undo Log 保证原子性，用 Redo Log 保证持久性
- [ ] 我能区分三种并发问题：脏读（读到未提交修改）、不可重复读（同一行被修改并提交）、幻读（多了一行或少了一行）
- [ ] 我知道 SQL 标准定义的四种隔离级别从低到高排列
- [ ] 我能说出每种隔离级别能防止哪些并发问题（对照表）
- [ ] 我理解 MySQL 默认 REPEATABLE READ 的原因：基于语句的 binlog 复制和 InnoDB MVCC 实现
- [ ] 我能自己开两个 MySQL 窗口演示不同隔离级别下的并发行为
- [ ] 我能用 START TRANSACTION、COMMIT、ROLLBACK 控制事务生命周期
- [ ] 我能用 SAVEPOINT 在大事务中创建检查点并部分回滚
- [ ] 我理解 SAVEPOINT 在 COMMIT/ROLLBACK 后会被清除
- [ ] 我理解 autocommit=ON/OFF 的区别，并知道默认开启
- [ ] 我能通过 SELECT @@transaction_isolation 查看当前隔离级别
- [ ] 我能区分全局（GLOBAL）和会话（SESSION）级别的隔离级别设置
- [ ] 我知道如何在配置文件中永久修改隔离级别
- [ ] 我能解释为什么在 ROW 格式 binlog 时代，可以将隔离级别降为 READ COMMITTED 来减少死锁

---

## 📚 延伸阅读

- 想深入 InnoDB 的事务实现：搜索 "MySQL InnoDB Undo Log 详解" 和 "Redo Log WAL 机制"
- 想理解 MVCC 的实现细节：搜索 "InnoDB MVCC Read View 与回滚段原理"
- 想学习锁机制与隔离级别的交互：搜索 "InnoDB 行锁 / 间隙锁 / 临键锁 详解"
- 想了解死锁的原因和排查：搜索 "MySQL InnoDB 死锁排查" 和 "SHOW ENGINE INNODB STATUS 解读"
- 想了解大厂对隔离级别的选择：搜索 "GitHub MySQL READ COMMITTED 实践" 或 "Uber MySQL 隔离级别"
- 相关知识点：InnoDB 存储引擎核心特性（参见 `23-MySQL存储引擎详解.md`）
- 相关知识点：索引原理与锁定范围（InnoDB 的间隙锁基于索引实现）
- 实战方向：在测试环境中手动测试四个隔离级别，用 SHOW ENGINE INNODB STATUS 观察锁信息
