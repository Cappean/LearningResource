# MySQL 事务底层原理（MySQL Transaction Internals）

> 📌 **适用版本**：MySQL 8.0 + InnoDB 引擎（核心原理自 MySQL 5.6 以来保持稳定）
> 📖 **前置要求**：建议已阅读 `26-MySQL事务与隔离级别.md`（理解事务 ACID 和四种隔离级别的行为表现），以及 `23-MySQL存储引擎详解.md`（了解 InnoDB 的架构定位）

---

## 1. Undo Log（回滚日志）原理与作用

### 「为什么需要它」

> 💡 **Undo Log 同时服务两个完全不同的目的：回滚和 MVCC。**

在 `26-MySQL事务与隔离级别.md` 中，你看到了事务可以 `ROLLBACK` 撤销所有修改。但你有没有想过这个根本问题——数据库是怎么"记住"修改前的旧值的？这就是 Undo Log 的第一个职能：**记录每行数据被修改前的旧版本**，事务回滚时按 Undo Log 的记录逐条恢复。

但 Undo Log 还有第二个更微妙的功能：**支撑 MVCC（多版本并发控制）**。当一个事务在执行 `SELECT` 时，如果该行有未提交的修改，它通过 Undo Log 中的旧版本构造出当前事务"应该看到"的版本——这就是快照读的实现基础。

### 「怎么用」

**Undo Log 的存储位置**：

Undo Log 本身也存储在 InnoDB 的表空间中（`innodb_undo_tablespaces` 控制独立 Undo 表空间的数量）。它不写入 binlog，也不是用户可直接查询的结构——它是 InnoDB 引擎内部的物理记录。

**Undo Log 记录的内容**：
- 对于 INSERT：记录插入行的主键（回滚时 DELETE）
- 对于 DELETE：记录被删除行的全部字段（回滚时 INSERT 回去）
- 对于 UPDATE：记录被修改列之前的值（回滚时覆盖回去）

```
事务 A 执行 UPDATE bank SET balance=700 WHERE id=1

数据页上的行 (id=1) 记录：
┌──────────────────────────────────────────────────────────┐
│ DB_TRX_ID: 事务A的ID       ← 最后修改此行的���务         │
│ DB_ROLL_PTR: ──────────────→  指向 Undo Log 中的旧版本    │
│ id: 1, holder: 'Alice', balance: 700   ← 当前值           │
└──────────────────────┬───────────────────────────────────┘
                       │
                       ▼
              Undo Log 记录：
              ┌──────────────────────────────────────┐
              │ 记录类型: UPDATE_UNDO                │
              │ 旧值: balance = 1000                 │
              │ 旧事务ID: (上一条记录的DB_TRX_ID)     │
              │ 回滚指针: → 更早的历史版本(如果存在)   │
              └──────────────────────────────────────┘
```

**版本链（Version Chain）**：Undo Log 的记录通过 `DB_ROLL_PTR` 串联起来，形成一个从当前行指向上一个版本、再上上一个版本的**单链表**。这条链就是 MVCC 快照读的数据来源。

### 「试一试」

```sql
-- 通过查看 InnoDB 内部信息来理解 Undo Log

-- 步骤1：查看 Undo Log 的表空间配置
SHOW VARIABLES LIKE 'innodb_undo%';
-- 关键参数：
-- innodb_undo_tablespaces     → Undo 表空间文件数量（默认 2）
-- innodb_undo_directory       → Undo 表空间的存放目录
-- innodb_undo_log_truncate    → 是否启用 Undo 表空间自动截断（8.0 默认 ON）
-- innodb_max_undo_log_size    → Undo 表空间最大大小

-- 步骤2：查看 Undo Log 相关状态
SHOW GLOBAL STATUS LIKE 'Innodb_undo%';
-- 示例输出：Innodb_undo_tablespaces_total | 2
-- 含义：当前活跃的 Undo 表空间数量

-- 步骤3：观察 Undo Log 在事务中的行为（通过查看事务状态）
-- 窗口中执行：
START TRANSACTION;
UPDATE accounts SET balance = balance - 100 WHERE id = 1;  -- 此修改在 Undo Log 中产生旧值记录

-- 在另一个窗口查看事务状态：
SELECT * FROM information_schema.INNODB_TRX\G
-- 关注 trx_state、trx_rows_modified 等字段
-- trx_rows_modified = 1 表示本事务修改了一行 → Undo Log 中有一条 UPDATE_UNDO 记录

-- 回滚后 Undo Log 记录变为可清理状态
ROLLBACK;
-- 回滚后，此条 Undo 记录在 Purge 线程运行后被清理
```

### 「⚠️ 常见坑」

- **坑 1：Undo Log 不是"回滚了就立刻消失"** — 即使事务已经 ROLLBACK 或 COMMIT，Undo Log 中对应的记录并不会立即被物理删除，而是标记为可清理状态，等待 InnoDB 的 **Purge 线程**（后台清理线程）在适当的时候回收。这就是为什么长事务会阻止 Undo Log 清理的根源。
- **坑 2：混淆 Undo Log 和 binlog** — Undo Log 是 InnoDB 存储引擎内部的物理日志，用于事务回滚和 MVCC。Binlog 是 MySQL Server 层的逻辑日志，用于主从复制和时间点恢复。两者的作用域、格式和生命周期完全不同。
- **坑 3：以为 Undo Log 占用的空间可以无限增长** — Undo Log 在 Purge 之前占用磁盘空间。如果事务长期不提交（长事务），对应的 Undo 记录持续无法被 Purge，会导致 Undo 表空间膨胀，甚至撑满磁盘。设置 `innodb_undo_log_truncate = ON` 可以在 Undo 表空间超过 `innodb_max_undo_log_size` 时自动截断。

> 📖 **知识扩展**：在 MySQL 5.7 之前，Undo Log 存储在共享表空间（ibdata1）中，即使数据被清理，ibdata1 文件不会缩小，只能通过导出-重建数据库来回收空间。MySQL 5.7+ 支持独立的 Undo 表空间（`innodb_undo_tablespaces`），MySQL 8.0 默认启用并支持自动截断。如果你还在用 MySQL 5.6 或更早版本，遇到 ibdata1 持续增长的问题，需要手动 `mysqldump` 导出 → `DROP DATABASE` → 重新导入来回收 Undo 空间。

---

## 2. Redo Log（重做日志）原理与 WAL

### 「为什么需要它」

> 💡 **D in ACID 是怎么保证的？——答案就是 Redo Log + WAL。**

事务 `COMMIT` 时，修改的数据必须持久化到磁盘。但如果每次 COMMIT 都把修改的数据页（16KB）写回磁盘——耗时巨大（磁盘随机写 10ms/次），100 个并发事务每秒只能完成 100 次 COMMIT，性能完全不可接受。

**WAL（Write-Ahead Logging，预写日志）** 就是解决方案：事务修改数据时，不立即写数据页，而是把"修改了什么"记录到 Redo Log（一个顺序写的日志文件），COMMIT 时只需确保 Redo Log 已写入磁盘，数据页的写入可以在后台异步进行。这是几乎所有现代数据库的核心性能保证：**将随机写变为顺序写**。

### 「怎么用」

**Redo Log 的结构**：

Redo Log 是一组固定大小的环状文件（类似一个循环缓冲区）。默认通过两个参数控制：

```sql
-- 查看 Redo Log 配置
SHOW VARIABLES LIKE 'innodb_log_file%';
-- innodb_log_file_size   → 单个 Redo Log 文件大小（默认 48MB，生产建议 1GB+）
-- innodb_log_files_in_group → Redo Log 文件个数（默认 2）

-- 查看 Redo Log 刷新策略
SHOW VARIABLES LIKE 'innodb_flush_log_at_trx_commit';
-- 0: 每秒刷一次 Redo Log 到磁盘（性能最好，但崩溃可能丢 1 秒数据）
-- 1: 每次 COMMIT 都刷 Redo Log 到磁盘（安全性最高，默认值）
-- 2: 每次 COMMIT 写 Redo Log 到 OS 缓存（MySQL 崩溃不丢，系统崩溃可能丢）
```

**Redo Log 的工作流程**：

```
客户端执行 UPDATE 语句：

① 从磁盘读取数据页到 Buffer Pool（如果已缓存则跳过）
② 修改 Buffer Pool 中的数据页（内存中的修改，称为脏页）
③ 将修改记录写入 Redo Log Buffer（内存中的日志缓冲区）
④ 修改 Undo Log（记录旧值用于回滚）
⑤ COMMIT 时：将 Redo Log Buffer 刷入磁盘的 Redo Log 文件（顺序写）
⑥ 后台线程在适当的时候将脏页刷入磁盘（异步，称为 Checkpoint）
```

```
Redo Log 循环写入示意图：

┌─────────────────────────────────────────────────┐
│   Redo Log 文件组（2个文件，各 48MB）              │
│                                                  │
│  ┌──────────────┐  ┌──────────────┐              │
│  │  ib_logfile0  │  │  ib_logfile1  │              │
│  │  48MB         │  │  48MB         │              │
│  └──────────────┘  └──────────────┘              │
│         ↑ write_pos（写入位置）                      │
│         ↑ checkpoint_lsn（已刷盘的数据对应LSN）       │
│                                                  │
│  两个位置之间的 Redo Log = 未刷盘的脏页修改         │
│  崩溃恢复时：从 checkpoint_lsn 重放到 write_pos    │
└─────────────────────────────────────────────────┘
```

**LSN（Log Sequence Number，日志序列号）** 是 Redo Log 的核心概念——每条 Redo Log 记录有一个递增的 LSN 编号，Checkpoint 记录了一个 LSN 值表示"此 LSN 之前的修改都已刷入数据页"，崩溃恢复时从此位置开始重放。

### 「试一试」

```sql
-- 查看 Redo Log 的关键状态信息

-- 1. Redo Log 配置
SHOW VARIABLES LIKE 'innodb_log%';

-- 2. Redo Log 刷新策略
SELECT @@innodb_flush_log_at_trx_commit AS '刷盘策略';
-- 输出：1 → 最安全，每次 COMMIT 刷盘
--       0 → 最快，每秒刷一次，可能丢 1 秒数据
--       2 → 折中，写入 OS 缓存

-- 3. Redo Log 写入量统计
SHOW GLOBAL STATUS LIKE 'Innodb_os_log_written';
-- 含义：自 MySQL 启动以来写入 Redo Log 的总字节数
-- 可用于估算每秒 Redo Log 写入速率

-- 4. 查看 InnoDB 引擎状态中的 Redo Log 信息
SHOW ENGINE INNODB STATUS\G
-- 搜索 "LOG" 部分：
-- Log sequence number          → 当前 LSN
-- Log flushed up to            → 已经刷入磁盘的 LSN
-- Pages flushed up to          → 数据页已刷盘的 LSN
-- Last checkpoint at           → 最后检查点 LSN
-- 三者关系：Last checkpoint ≤ Pages flushed ≤ Log flushed ≤ Log sequence
```

### 「⚠️ 常见坑」

- **坑 1：Redo Log 文件太小导致频繁 Checkpoint** — Redo Log 是循环缓冲区，写入位置如果追上了最早的有效记录位置（Checkpoint 位置），数据库必须暂停所有写入、等待 Checkpoint 将脏页刷盘以推进可覆盖位置。如果日志太小，这个"等待"频繁发生，写入性能急剧下降。生产环境建议总和设为 2GB~8GB。
- **坑 2：把 innodb_flush_log_at_trx_commit 设为 0 追求性能** — 设为 0 时，如果 MySQL 崩溃（非 OS 崩溃），可能丢失最近 1 秒内的所有已提交事务。除非业务可以接受数据丢失（如日志记录、临时统计数据），否则不要改这个值。
- **坑 3：混淆 Redo Log 和 Binlog** — Redo Log 是 InnoDB 引擎层面的物理日志（记录"哪个页的哪个偏移量改成了什么"），Binlog 是 Server 层的逻辑日志（记录 SQL 或行变更内容）。Redo Log 保证事务持久性，Binlog 用于主从复制。两者在 `innodb_flush_log_at_trx_commit=1` 且 `sync_binlog=1` 时都能保证崩溃不丢数据。

> 📖 **知识扩展**：MySQL 的"两阶段提交（Two-Phase Commit）"机制协调了 Redo Log 和 Binlog 的写入顺序，保证主从一致性。流程：① Prepare 阶段（写 Redo Log 并标记为 prepare）→ ② 写 Binlog → ③ Commit 阶段（Redo Log 标记为 commit）。即使步骤 ② 之后崩溃，恢复时发现 Redo Log 是 prepare 但 binlog 存在，就提交；如果 binlog 不存在，就回滚。这就是为什么开启 Binlog 时事务提交的完整流程比单纯写 Redo Log 要复杂。

---

## 3. MVCC（多版本并发控制）实现机制

### 「为什么需要它」

> 💡 **MVCC 是"读不阻塞写、写不阻塞读"的根本原因**

在 `26-MySQL事务与隔离级别.md` 中，你看到了不同隔离级别下并发事务的行为差异。这些差异的底层实现就是 MVCC。它通过保存每一行数据的多个"版本"，让读操作可以直接读取历史版本而无需等待当前写操作释放锁，也让写操作不必担心被读操作阻塞。

### 「怎么用」— MVCC 的两大组件

**组��� 1：行记录中的隐藏列** — InnoDB 为每一行数据存储了三个隐藏字段：

| 隐藏列 | 大小 | 含义 |
|--------|------|------|
| `DB_TRX_ID` | 6 字节 | 最后一次修改该行的事务 ID |
| `DB_ROLL_PTR` | 7 字节 | 回滚指针，指向 Undo Log 中的上一版本 |
| `DB_ROW_ID` | 6 字节 | 行 ID（仅在没有主键时存在，作为聚集索引键） |

**组件 2：Read View（读取视图）** — 一个事务在执行快照读（普通 SELECT）时会创建一个 Read View，用于判断哪些数据版本对该事务可见。Read View 记录了三个关键值：

```
Read View 的内容：
┌─────────────────────────────────────────┐
│ m_low_limit_id:  创建时"最大活跃事务ID+1" │  ← 大于等于此 ID 的修改不可见
│ m_up_limit_id:   创建时"最小活跃事务ID"   │  ← 小于此 ID 的修改可见
│ m_ids:           创建时所有活跃事务ID列表   │  ← 在此列表中的事务的修改不可见
│ m_creator_trx_id: 创建此 Read View 的事务ID │
└─────────────────────────────────────────┘
```

**MVCC 可见性判断规则**：

```
对于一行数据的 DB_TRX_ID（修改该行的事务 ID），判断是否对当前 Read View 可见：

① DB_TRX_ID < m_up_limit_id → ✅ 可见（修改在快照创建之前已提交）
② DB_TRX_ID >= m_low_limit_id → ❌ 不可见（修改在快照创建之后发生）
③ m_up_limit_id ≤ DB_TRX_ID < m_low_limit_id：
   ├── DB_TRX_ID 在 m_ids 列表中 → ❌ 不可见（修改的事务在快照创建时仍活跃）
   └── DB_TRX_ID 不在 m_ids 列表中 → ✅ 可见（事务在快照创建之前已提交）

如果当前版本不可见 → 通过 DB_ROLL_PTR 沿 Undo 版本链找到上一个版本 → 重新判断
```

### 「试一试」

```sql
-- 通过实验观察 MVCC 的行为（需要两个会话窗口）

-- 准备工作
CREATE TABLE mvcc_test (
    id INT PRIMARY KEY,
    value INT
) ENGINE=InnoDB;

INSERT INTO mvcc_test VALUES (1, 100);

-- ===== 会话 A（观察者） =====
START TRANSACTION;
SELECT value FROM mvcc_test WHERE id = 1;
-- 第一次快照读：value = 100
-- 此时创建 Read View：m_up_limit_id = 当前最小活跃事务ID

-- ===== 会话 B（修改者） =====
START TRANSACTION;
UPDATE mvcc_test SET value = 200 WHERE id = 1;
COMMIT;
-- 此行的 DB_TRX_ID 更新为新事务 ID（快照创建之后）
-- Undo Log 中保存了旧值 100

-- ===== 回到会话 A =====
SELECT value FROM mvcc_test WHERE id = 1;
-- 快照读：value = 100（依然是旧值！）
-- 原因：Read View 判断修改行的 DB_TRX_ID ≥ m_low_limit_id → 不可见
--       → 顺着 DB_ROLL_PTR 找到 Undo 版本链中上一个版本（value=100）
--       → 上一个版本的 DB_TRX_ID < m_up_limit_id → 可见

COMMIT;

SELECT value FROM mvcc_test WHERE id = 1;
-- 新事务：value = 200（新 Read View 可以看到已提交的修改）
```

### 「⚠️ 常见坑」

- **坑 1：把快照读和当前读搞混** — 快照读（普通 SELECT + REPEATABLE READ）看到的是事务开始时的快照，基于 MVCC 实现。当前读（`SELECT ... FOR UPDATE`、`UPDATE`、`DELETE`）看到的是最新的已提交数据，MVCC 不参与。这就是为什么同一事务内先 `SELECT`（快照读），再 `SELECT ... FOR UPDATE`（当前读）可能看到不同结果。
- **坑 2：Read View 的创建时机在不同隔离级别下不同** — REPEATABLE READ 下，Read View 在事务**第一次快照读时**创建，整个事务内复用。READ COMMITTED 下，**每次快照读**都创建新的 Read View。这就是为什么同一事务内两次 SELECT 在 READ COMMITTED 下结果可能不同。
- **坑 3：MVCC ≠ 没有锁** — MVCC 消除了读和写之间的锁冲突，但写操作之间（两个 UPDATE 同时修改同一行）仍然需要通过行锁来串行化。不要误以为有了 MVCC 就不需要锁机制了。

---

## 4. Undo Log 与 Redo Log 的配合流程

### 「为什么需要它」

> 💡 **Undo 和 Redo 不是两条独立的流水线，它们在一次 UPDATE 中精密配合。**

单看 Undo Log 和 Redo Log 各自的作用并不难理解，但当一条 UPDATE 语句执行时，两者必须协调写入，保证**原子性**（回滚时 Undo 能恢复旧值）和**持久性**（崩溃时 Redo 能重放修改）。理解这层配合，你才能真正读懂事务的完整生命周期。

### 「怎么用」— 一条 UPDATE 的完整日志流程

```
执行：UPDATE accounts SET balance = balance - 500 WHERE id = 1

┌─ Step 1 ─────────────────────────────────────────────────┐
│ 从磁盘/缓存读取 id=1 的数据页到 Buffer Pool                │
│ 此行来自 Buffer Pool 中的页                                  │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ Step 2 ─────────────────────────────────────────────────┐
│ 写 Undo Log：记录 balance 的旧值（如 1000）                │
│ Undo Log 写入 Undo Log Buffer → 异步刷入 Undo 表空间       │
│ 此行现在有了"回滚到旧值"的能力                                │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ Step 3 ─────────────────────────────────────────────────┐
│ 更新 Buffer Pool 中该行的 balance = 500                    │
│ 此时该行变为"脏页"（Dirty Page），内存与磁盘不一致          │
│ 更新 DB_TRX_ID、DB_ROLL_PTR → 指向 Step 2 的 Undo 记录    │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ Step 4 ─────────────────────────────────────────────────┐
│ 写 Redo Log：记录"id=1 的 balance 从 1000 改成 500"        │
│ Redo Log 写入 Redo Log Buffer（内存中的日志缓冲区）         │
│ 此时系统崩溃 → 数据丢失                                    │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ Step 5 ─────────────────────────────────────────────────┐
│ COMMIT 时：将 Redo Log Buffer 刷入磁盘（顺序写）            │
│ innodb_flush_log_at_trx_commit = 1 → 同步刷盘             │
│ Redo Log 已持久化 → 此事务被认定为"已提交"                  │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ Step 6 ─────────────────────────────────────────────────┐
│ 后台异步：Checkpoint 线程在适当的时候将脏页刷入数据文件     │
│ 刷盘顺序：先刷 Undo 页 → 再刷数据页                        │
│ 脏页刷盘后，Checkpoint 推进 → Redo Log 空间被释放           │
└──────────────────────────────────────────────────────────┘
```

**Force Log at Commit 原则**：事务 COMMIT 时，强制将 Redo Log 刷入磁盘——但只要 Redo Log 落盘，数据页不要求立刻落盘。这是 WAL 的核心设计。

### 「试一试」

```sql
-- 验证 Undo Log 和 Redo Log 的协同行为

-- 创建测试表
CREATE TABLE log_test (
    id INT PRIMARY KEY,
    balance DECIMAL(10, 2)
) ENGINE=InnoDB;

INSERT INTO log_test VALUES (1, 1000.00), (2, 500.00);

-- 查看事务前 InnoDB 的日志状态
SHOW ENGINE INNODB STATUS\G
-- 记录当前的 Log sequence number（LSN）

-- 开启事务并修改
START TRANSACTION;
UPDATE log_test SET balance = 500.00 WHERE id = 1;
-- 此时：
--   Undo Log Buffer 中有旧值 1000.00 的记录
--   Redo Log Buffer 中有 balance 1000 → 500 的变更记录
--   数据页在 Buffer Pool 中是脏页

-- 提交
COMMIT;
-- Redo Log Buffer 刷入磁盘（顺序写完成）
-- Undo Log 中该条记录标记为可清理（不再需要回滚）
-- 后台 Checkpoint 异步将脏页刷入数据文件

-- 再次查看 InnoDB 状态，对比 LSN 的变化
SHOW ENGINE INNODB STATUS\G
-- Log sequence number 增加了（Redo Log 被写入）
```

### 「⚠️ 常见坑」

- **坑 1：认为 COMMIT 后所有数据立刻写入磁盘** — COMMIT 只是确保 Redo Log 写入磁盘，数据页（脏页）可能在 COMMIT 后几秒、几分钟甚至更长才刷盘。但数据不会丢——崩溃恢复时通过 Redo Log 重放可以恢复所有修改。
- **坑 2：混淆 Undo 页和 Redo 页的刷盘顺序** — Checkpoint 时脏页的刷盘顺序必须是"先刷 Undo 页，再刷数据页"。因为崩溃恢复时先通过 Redo Log 重放已提交的事务，回滚未提交的事务时需要 Undo 页中的数据——如果 Undo 页先于数据页丢失，回滚就找不到旧值了。
- **坑 3：innodb_flush_log_at_trx_commit=0 时，事务"提交"了但没有写入 Redo Log** — 此配置下，Redo Log Buffer 只在后台每秒刷一次。如果在这 1 秒内 MySQL 崩溃，这 1 秒内提交的所有事务都会丢失——即使在应用程序看来已经 COMMIT 了。

---

## 5. Doublewrite Buffer（双写缓冲区）与崩溃恢复

### 「为什么需要它」

> 💡 **InnoDB 数据页是 16KB，操作系统写磁盘的最小单位是 4KB——中间出问题怎么办？**

InnoDB 的数据页大小为 16KB，但操作系统的磁盘写入通常以 4KB 为单位进行。当 InnoDB 将一个脏页的 16KB 数据写到磁盘上时，实际上分 4 次（4×4KB）写入。如果在这 4 次写入的中间——比如写完了前 8KB，后 8KB 还没写入——服务器断电了，磁盘上这一页就变成了**部分写（Torn Page）**：前半是新数据，后半是旧数据。这种半损坏的页 Redo Log 无法修复——因为 Redo Log 重放的前提是页本身是完整可读的。

**Doublewrite Buffer 就是解决"部分写"问题**——先将 16KB 脏页作为一个整体**顺序写入** Doublewrite Buffer，再分散写入各个数据文件。如果中途崩溃，恢复时可以从 Doublewrite Buffer 获得完整页。

### 「怎么用」

**Doublewrite Buffer 的工作流程**：

```
脏页刷盘时的双重路径：

                    ① 顺序写入（批量，一次性写多个页）
Buffer Pool 脏页 ─────────→ Doublewrite Buffer（磁盘上 2MB 的连续空间）
    │                              │
    │                              │ 写入成功，Doublewrite 区域有完整副本
    │                              ▼
    └──────────────────→ ② 离散写入（逐页写入各数据文件的实际位置）
                                │
                                │ 如果在此过程中崩溃：
                                ▼
                          崩溃恢复时：
                          ① 检查数据页的校验和（Checksum）
                          ② 如果页损坏 → 从 Doublewrite Buffer 中复制完整页
                          ③ 再通过 Redo Log 重放该页之后的所有修改
```

**崩溃恢复的完整流程**：

```
MySQL 意外崩溃后重启：

┌─ 阶段 1：检查数据页完整性 ──────────────────────────────────┐
│ 扫描所有数据页的 Checksum，发现损坏的页                      │
│ → 从 Doublewrite Buffer 恢复完整页（如果有副本）             │
│ → 如果没有 Doublewrite 副本 → 数据丢失，只能从备份恢复        │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ 阶段 2：Redo Log 前滚 ────────────────────────────────────┐
│ 从 Last Checkpoint LSN 开始，重放 Redo Log 中的每条记录      │
│ 所有在 Redo Log 中标记为已提交的事务 → 重新应用到数据页       │
│（此时数据页中既有已提交也有未提交的数据）                     │
└──────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─ 阶段 3：Undo Log 回滚 ────────────────────────────────────┐
│ 通过 Undo Log 找到所有崩溃时未提交的事务                      │
│ 将这些事务的修改通过 Undo 记录的旧值恢复原状                   │
│ → 最终状态：所有已提交事务的修改都在，所有未提交的都不在       │
└──────────────────────────────────────────────────────────┘
```

### 「试一试」

```sql
-- 查看 Doublewrite Buffer 的状态

-- 1. 是否启用 Doublewrite Buffer（默认启用）
SHOW VARIABLES LIKE 'innodb_doublewrite';
-- 输出：ON — 强烈建议保持开启
-- 关闭的代价：数据文件页可能因部分写而损坏，只能从备份恢复

-- 2. Doublewrite Buffer 的使用统计
SHOW GLOBAL STATUS LIKE 'Innodb_dblwr%';
-- 输出示例：
-- Innodb_dblwr_pages_written      → 通过 Doublewrite 写入的总页数
-- Innodb_dblwr_writes              → 执行 Doublewrite 的次数
-- Innodb_dblwr_pages_written / Innodb_dblwr_writes 
--   → 每次 Doublewrite 写入的页数（越多效率越高）

-- 3. 查看 InnoDB 引擎状态中的 Doublewrite 信息
SHOW ENGINE INNODB STATUS\G
-- 搜索 "DOUBLE WRITE" 部分
-- 显示 Doublewrite buffer 的写入次数和页数
```

### 「⚠️ 常见坑」

- **坑 1：为了性能关闭 doublewrite** — 关闭 doublewrite 可以节省约 5%~10% 的写入时间（因为每个脏页少了一次连续写），但代价是部分写发生时的数据页不可恢复。除非你的磁盘存储或文件系统（如 ZFS）提供了页级原子写入保证，否则绝对不要关闭 doublewrite。
- **坑 2：误解 Doublewrite 的性能开销** — Doublewrite 对性能的影响比想象中小得多，因为第一次写入是批量顺序写（多个脏页一次性写入连续 2MB 空间），不是每页一次独立磁盘 I/O。在大量脏页需要刷盘时，Doublewrite 可能有 5%~10% 的额外开销；在轻度写入负载下几乎无影响。
- **坑 3：使用了 SSD 就认为不需要 Doublewrite** — SSD 本身不会"部分写"——但 SSD 的 FTL（闪存转译层）可能在内部碎片整理时导致逻辑页和物理页的不一致。主流服务器 SSD 厂商保证页级原子性，但在某些消费级 SSD 上仍存在部分页写入的风险。建议 SSD 上依然保持 doublewrite 开启。

> 📖 **知识扩展**：MySQL 8.0.20+ 引入了"**Atomic Write**"优化——如果底层文件系统（如 ext4 + O_DIRECT）和存储设备（如支持 16KB 原子写的 NVMe SSD）都支持，MySQL 可以跳过 Doublewrite Buffer，直接将脏页作为原子操作写入。这需要同时满足多个条件（文件系统 + 内核版本 + 硬件），大多数生产环境暂时不会触发。除非你使用了明确支持原子写的存储方案，否则保持 Doublewrite = ON。

---

## 6. 长事务（Long Transaction）的影响与监控

### 「为什么需要它」

> 💡 **一条执行了 30 分钟的查询，可能拖垮整个数据库**

长事务（Long Transaction）是指运行时间远超正常范围的事务。它可能因为：开发者忘记提交、批处理逻辑在一个事务中处理了太多行、应用层在事务中间调用了耗时的外部 API。长事务的危害是连锁性的：

- 阻止 Undo Log 清理 → Undo 表空间膨胀
- 持有行锁长时间不释放 → 其他事务等待超时
- 阻止 Purge 线程工作 → 整个数据库的 MVCC 版本链不断增长
- 主从复制延迟（基于语句的复制）

### 「怎么用」

**监控当前运行中的长事务**：

```sql
-- 方法1：通过 information_schema 查看事务信息
SELECT 
    trx_id,
    trx_state,
    trx_started,
    TIMESTAMPDIFF(SECOND, trx_started, NOW()) AS duration_sec,
    trx_mysql_thread_id AS connection_id,
    trx_query AS current_sql,
    trx_rows_locked,
    trx_rows_modified
FROM information_schema.INNODB_TRX
WHERE TIMESTAMPDIFF(SECOND, trx_started, NOW()) > 60  -- 运行超过 60 秒
ORDER BY duration_sec DESC;

-- 方法2：通过 sys 库查看活跃连接的事务时长
SELECT 
    conn_id,
    user,
    db,
    state,
    time_secs,
    current_statement
FROM sys.session
WHERE trx_state = 'ACTIVE'
  AND time_secs > 60;

-- 方法3：通过 processlist 发现未提交的事务
SELECT 
    id,
    user,
    host,
    db,
    command,
    time,
    state,
    info
FROM information_schema.PROCESSLIST
WHERE command = 'Sleep' 
  AND time > 60;
-- Sleep 状态 + 长时间 = 可能是 autocommit=OFF 但忘记 COMMIT 的连接
```

**长事务的监控指标和告警阈值**：

| 监控指标 | 来源 | 告警阈值建议 |
|----------|------|-------------|
| 事务持续时间 | `information_schema.INNODB_TRX` | > 60 秒 |
| Undo Log 表空间增长率 | `SHOW GLOBAL STATUS` | > 100MB/小时 |
| 持有行锁的行数 | `trx_rows_locked` | > 1000 行 |
| 脏页比例 | `Innodb_buffer_pool_pages_dirty / Innodb_buffer_pool_pages_total` | > 75% |
| 等待锁的事务数 | `INNODB_TRX` 中 trx_state='LOCK WAIT' | > 5 |
| Purge 延迟 LSN 差距 | `SHOW ENGINE INNODB STATUS` 中的 `history list length` | > 100000 |

### 「试一试」

```sql
-- 模拟长事务并观察其影响

-- 步骤1：开启一个长事务（会话 A）
START TRANSACTION;
UPDATE accounts SET balance = balance - 50 WHERE id = 1;
-- 注意：不提交！从现在开始，其他会话对 id=1 的写操作会被阻塞

-- 步骤2：在另一个会话（B）中查看事务信息
SELECT 
    trx_id,
    TIMESTAMPDIFF(SECOND, trx_started, NOW()) AS 持续秒数,
    trx_rows_locked,
    trx_rows_modified,
    trx_isolation_level,
    trx_query
FROM information_schema.INNODB_TRX;
-- 输出会显示会话 A 的未提交事务，持续秒数在增长

-- 步骤3：在会话 B 中尝试更新同一行（会被阻塞）
START TRANSACTION;
UPDATE accounts SET balance = balance + 50 WHERE id = 1;
-- 此语句挂起！因为会话 A 持有 id=1 的行锁
-- （等待 innodb_lock_wait_timeout 秒后超时报错，默认 50 秒）

-- 步骤4：在会话 C 中查看锁等待情况
SELECT * FROM sys.innodb_lock_waits;
-- 显示谁在等锁、被谁阻塞

-- 步骤5：查看 InnoDB 整体状态中的事务信息
SHOW ENGINE INNODB STATUS\G
-- 搜索 "TRANSACTIONS" 部分：
-- ---TRANSACTION 1234567, ACTIVE 180 sec     ← 活跃 180 秒
-- 1 lock struct(s), heap size 1136, 1 row lock(s) ← 持有 1 个行锁

-- 步骤6：如果确认长事务可以安全杀死
-- KILL <connection_id>;  -- 谨慎操作！
-- 或在会话 A 中：ROLLBACK;（释放锁并结束事务）
```

**预防长事务的措施**：

```sql
-- 1. 设置事务超时（MySQL 8.0+）
SET SESSION innodb_lock_wait_timeout = 10;   -- 锁等待超时 10 秒
SET GLOBAL innodb_lock_wait_timeout = 10;

-- 2. 设置语句执行超时（MySQL 8.0+）
SET SESSION max_execution_time = 30000;       -- SELECT 超过 30 秒自动终止

-- 3. 监控配置
-- 开启 Performance Schema 的事务事件记录
UPDATE performance_schema.setup_instruments 
SET ENABLED = 'YES', TIMED = 'YES' 
WHERE NAME = 'transaction';
-- 然后查询 sys.schema_table_lock_waits 了解锁等待时间
```

### 「⚠️ 常见坑」

- **坑 1：KILL 长事务后应用端不处理异常导致数据不一致** — 直接被 KILL 的事务相当于 ROLLBACK，但应用程序如果不捕获超时异常并重试，可能导致业务数据中断。长事务的治理应首先从应用层代码入手（减少事务内耗时操作），KILL 是兜底手段。
- **坑 2：把长事务的"长时间"等同于执行时间** — `trx_started` 记录的是事务开始时间，如果事务中最后一条 SQL 执行了 5 分钟，之前都是空闲状态（command=Sleep），说明是代码在事务中做了非数据库操作（如调用第三方 API）。修复方法是把对外部系统的调用移到事务之外。
- **坑 3：忽视 Undo 膨胀对查询性能的影响** — 长事务导致 Undo 日志无法清理。当 Purge 延迟严重时，即使简单的 SELECT 也需要沿着越来越长的 Undo 版本链逐条判断可见性——MVCC 的性能优势反而变成了性能负担。
- **坑 4：在主库 KILL 长事务后不检查从库** — 如果基于语句的复制（STATEMENT 格式 binlog），主库的事务被 KILL 后，从库在重放 binlog 时仍然会执行完整的事务。长事务的治理需要从主库、从库和应用代码三个层面同时进行。

> 📖 **知识扩展**：Percona Toolkit 中的 `pt-kill` 工具可以按规则自动 KILL 符合条件的长时间运行查询——比如 KILL 所有运行超过 300 秒且来自特定用户的连接。它完全基于 `SHOW PROCESSLIST` 规则引擎，支持 preview 模式（只打印将要 KILL 的查询而不实际执行）。在无法立即修复代码的生产环境中，pt-kill 可以作为临时保护手段。命令示例：`pt-kill --busy-time 300 --kill --print`（KILL 运行超过 300 秒的查询并打印日志）。

---

## ✅ 你已经学会了什么

- [ ] 我理解 Undo Log 的双重职能：事务回滚 + 支撑 MVCC 快照读
- [ ] 我能解释 Undo 版本链的结构——Undo Log 记录通过 DB_ROLL_PTR 串联成单链表
- [ ] 我知道 Undo Log 不会在 COMMIT/ROLLBACK 后立即被清理，而是等待 Purge 线程
- [ ] 我理解 Redo Log 是环状固定大小的日志文件，顺序写入，用于崩溃恢复
- [ ] 我理解 WAL 的核心思想：先写日志（顺序写），再异步刷数据页（避免随机写）
- [ ] 我能说出 innodb_flush_log_at_trx_commit 三个值（0/1/2）的含义和安全等级
- [ ] 我理解 LSN（Log Sequence Number）和 Checkpoint 的关系及其在崩溃恢复中的作用
- [ ] 我能解释 MVCC 的两大组件：行记录隐藏列（DB_TRX_ID / DB_ROLL_PTR）+ Read View
- [ ] 我能描述 MVCC 的可见性判断规则（三个 m_ 值与 DB_TRX_ID 的比较逻辑）
- [ ] 我理解 Read View 在 REPEATABLE READ（事务开始）和 READ COMMITTED（每次 SELECT）的不同创建时机
- [ ] 我能画出"一条 UPDATE 的完整日志流程"：读页 → Undo → 改 Buffer Pool → Redo → COMMIT 刷盘 → Checkpoint
- [ ] 我理解 Force Log at Commit 原则：COMMIT 时强刷 Redo Log，数据页允许异步刷盘
- [ ] 我能解释 Doublewrite Buffer 解决"部分写（Torn Page）"问题的原理
- [ ] 我能描述崩溃恢复的三阶段流程：Doublewrite 修复 → Redo 前滚 → Undo 回滚
- [ ] 我能通过 information_schema.INNODB_TRX 和 sys.session 发现长事务
- [ ] 我理解长事务的连锁危害：阻止 Undo 清理、持有锁、主从延迟
- [ ] 我知道如何设置事务超时（innodb_lock_wait_timeout / max_execution_time）
- [ ] 我理解长事务治理需要从应用代码、主库配置、从库监控三个层面同时进行

---

## 📚 延伸阅读

- 想深入 InnoDB 日志系统实现：搜索 "MySQL InnoDB Redo Log 源码分析" 或阅读《MySQL 技术内幕：InnoDB 存储引擎》
- 想理解两阶段提交（2PC）与 Binlog 的协调：搜索 "MySQL 两阶段提交原理" 和 "sync_binlog 与 innodb_flush_log_at_trx_commit 的双一配置"
- 想学习 MVCC 在源码层的实现：搜索 "InnoDB Read View 创建时机源码" 和 "InnoDB row_search_mvcc 函数解析"
- 想了解 Purge 线程的调度机制：搜索 "InnoDB Purge 线程原理" 和 "InnoDB history list length 解读"
- 想学习生产级崩溃恢复实战：搜索 "MySQL 崩溃恢复故障处理" 和 "Percona Data Recovery Tool for InnoDB"
- 相关知识点：事务与隔离级别的行为表现（参见 `26-MySQL事务与隔离级别.md`）
- 相关知识点：InnoDB 存储引擎整体架构（参见 `23-MySQL存储引擎详解.md`）
- 实战方向：在测试环境中用 `SHOW ENGINE INNODB STATUS` 观察 Redo Log 的 LSN 变化，对比不同事务负载下的写入模式
- 实战方向：用本文的监控 SQL 在生产环境中检查是否有隐藏的长事务，评估 Undo Log 膨胀风险
