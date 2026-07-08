# MySQL索引、事务、锁与性能优化（Indexes, Transactions, Locks and Performance）

> 📌 **适用版本**：MySQL 8.0/8.4 LTS，默认存储引擎为 InnoDB。
> 🎯 **学习优先级**：必学：它决定 SQL 是否快、数据是否一致、并发是否可靠。
> 📖 **前置要求**：建议先看 13_MySQL基础、SQL与表设计.md，理解 SQL、约束和表关系。

---

## 索引类型（Index Types）

> 💡 **为什么需要索引类型？**

同一张订单表，按主键查一条、按用户查列表、按订单号查唯一记录，适合的索引不同。认识索引类型，才能知道该建主键索引、唯一索引、普通索引、联合索引还是全文索引。

### 怎么用

索引（Index）是帮助数据库快速定位数据的数据结构。MySQL 常见索引类型包括主键索引（Primary Index）、唯一索引（Unique Index）、普通索引（Normal Index）、联合索引（Composite Index）、前缀索引（Prefix Index）、全文索引（Fulltext Index）。业务表通常必须有主键；需要防重复的字段建唯一索引；高频过滤、排序、关联字段可建普通或联合索引。不要看到慢查询就随手加索引，要先看查询条件和数据分布。

### 试一试

```sql
CREATE TABLE idx_user ( -- 创建用户表
  id BIGINT PRIMARY KEY, -- 主键索引
  email VARCHAR(100) NOT NULL, -- 邮箱字段
  name VARCHAR(50) NOT NULL, -- 姓名字段
  UNIQUE KEY uk_email (email), -- 唯一索引
  KEY idx_name (name) -- 普通索引
); -- 表结束
```

预期效果：表创建成功，`email` 唯一，`name` 可用于过滤查询。

### ⚠️ 常见坑

- **坑 1：索引越多越好** — 索引会占空间，并增加写入、更新和删除成本。
- **坑 2：给低区分度字段单独建索引** — 性别、状态这类字段单独索引价值有限，要结合查询组合判断。
- **坑 3：唯一索引和普通索引混用** — 业务唯一性必须用唯一索引兜底，普通索引不能防重复。

### 进阶说明

补充说明：对照 MySQL 官方手册和常见入门大纲，覆盖索引（Covering Index）、最左前缀、选择性（Selectivity）是索引学习的必要补充。

## 索引原理（Index Principles）

> 💡 **为什么需要索引原理？**

只知道“加索引会快”不够。你需要理解为什么 B+ 树适合范围查询，为什么主键太随机会影响写入，为什么二级索引查询可能回表。

### 怎么用

InnoDB 常用 B+ 树（B+ Tree）组织索引。聚簇索引（Clustered Index）按主键存放完整行数据，二级索引（Secondary Index）叶子节点保存索引列和主键值。通过二级索引查到主键后，再去聚簇索引取完整行，这叫回表（Back to Table）。如果查询列都在索引里，不需要回表，就是覆盖索引。B+ 树适合等值、范围、排序，但不适合前导模糊匹配。

### 试一试

```sql
EXPLAIN SELECT id, email FROM idx_user WHERE email = 'a@example.com'; -- 查看执行计划
SHOW INDEX FROM idx_user; -- 查看表索引
```

预期效果：执行计划可能使用 `uk_email`，索引列表展示主键、唯一索引和普通索引。

### ⚠️ 常见坑

- **坑 1：以为索引保存完整行** — 二级索引通常只保存索引列和主键；查其他列可能回表。
- **坑 2：忽略联合索引顺序** — `(a,b,c)` 不能等价替代 `(b,a,c)`；最左前缀很关键。
- **坑 3：主键设计随机** — 随机 UUID 做聚簇主键可能导致页分裂和缓存局部性变差。

### 进阶说明

索引页大小、页分裂、缓冲池命中率会影响性能。入门阶段先掌握 B+ 树、聚簇索引、二级索引、回表和覆盖索引。

## 索引优化（Index Optimization）

> 💡 **为什么需要索引优化？**

很多慢 SQL 不是没有索引，而是索引用不上或用错了。索引优化帮助你让查询条件、排序和返回列与索引结构配合。

### 怎么用

先用 `EXPLAIN` 看执行计划，关注 `type`、`key`、`rows`、`Extra`。优化顺序通常是：明确查询目标，减少返回列，设计合适联合索引，避免索引列函数计算，避免前导 `%LIKE`，让排序字段和过滤字段配合索引。联合索引设计常遵循等值条件在前、范围条件其后、排序和覆盖列结合业务查询。

### 试一试

```sql
CREATE INDEX idx_name_email ON idx_user(name, email); -- 创建联合索引
EXPLAIN SELECT email FROM idx_user WHERE name = 'alice'; -- 查看是否使用联合索引
```

预期效果：执行计划的 `key` 可能显示 `idx_name_email`。

### ⚠️ 常见坑

- **坑 1：在字段上做函数** — `DATE(created_at)=...` 可能无法有效用索引；应改成范围条件。
- **坑 2：联合索引不符合查询顺序** — 缺少最左列时，后续列通常无法独立充分使用。
- **坑 3：只看是否使用索引** — 使用了索引但扫描行数很大，仍然可能慢。

### 进阶说明

MySQL 8 有直方图、不可见索引、降序索引等能力。初学者先把常见执行计划读明白，再逐步学习高级特性。

## ACID（Atomicity, Consistency, Isolation, Durability）

> 💡 **为什么需要 ACID？**

转账场景中，扣 A 账户和加 B 账户必须一起成功或一起失败。ACID 描述事务（Transaction）应具备的四个基本特性，是可靠数据修改的基础。

### 怎么用

ACID 分别是原子性（Atomicity）、一致性（Consistency）、隔离性（Isolation）、持久性（Durability）。原子性保证事务内操作整体提交或回滚；一致性保证数据从一个合法状态到另一个合法状态；隔离性处理并发事务互相影响；持久性保证提交后数据不会因普通故障丢失。Java 中通常由 Spring 事务注解或手动 JDBC 事务控制。

### 试一试

```sql
START TRANSACTION; -- 开启事务
INSERT INTO product(id, name) VALUES (100, 'pen'); -- 写入数据
ROLLBACK; -- 回滚事务
SELECT * FROM product WHERE id = 100; -- 验证数据不存在
```

预期效果：最后查询返回空结果。

### ⚠️ 常见坑

- **坑 1：以为每条 SQL 都在同一事务** — 默认自动提交时，每条语句独立提交；需要显式事务或框架事务。
- **坑 2：事务范围过大** — 长事务会持有锁和 undo 版本，影响并发和清理。
- **坑 3：只依赖数据库一致性** — 业务规则也要由约束、代码和事务共同保证。

### 进阶说明

InnoDB 通过 redo log、undo log、锁和 MVCC（Multi-Version Concurrency Control）共同支撑 ACID。

## 隔离级别（Isolation Levels）

> 💡 **为什么需要隔离级别？**

多个事务同时读写同一批数据时，可能出现脏读、不可重复读、幻读。隔离级别决定数据库为了减少并发异常愿意付出多少性能和锁成本。

### 怎么用

SQL 标准隔离级别包括读未提交（Read Uncommitted）、读已提交（Read Committed）、可重复读（Repeatable Read）、串行化（Serializable）。MySQL InnoDB 默认通常是可重复读。读已提交能避免脏读，但同一事务两次读取可能看到不同已提交数据；可重复读通过 MVCC 让一致性读更稳定；串行化最严格但并发最低。业务选型要看一致性要求，不是越高越好。

### 试一试

```sql
SELECT @@transaction_isolation; -- 查看当前隔离级别
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED; -- 设置会话隔离级别
SELECT @@transaction_isolation; -- 再次查看
```

预期效果：第二次查询显示 `READ-COMMITTED`。

### ⚠️ 常见坑

- **坑 1：背概念不做实验** — 隔离异常必须用两个会话模拟才真正理解。
- **坑 2：忽略数据库差异** — MySQL 与 PostgreSQL 在实现细节和默认级别上不同。
- **坑 3：把可重复读当绝对无幻读** — InnoDB 在特定锁定读下用 next-key lock 处理幻读，但普通快照读语义要分清。

### 进阶说明

快照读（Consistent Read）和当前读（Current Read）是理解 InnoDB 隔离行为的关键：普通 `SELECT` 多为快照读，`SELECT ... FOR UPDATE` 是当前读。

## 行锁（Row Lock）

> 💡 **为什么需要行锁？**

两个用户同时抢最后一件库存时，数据库必须防止库存被扣成负数。行锁（Row Lock）把并发控制限制在具体记录上，比锁整张表更适合高并发业务。

### 怎么用

InnoDB 支持行级锁，常见有记录锁（Record Lock）、间隙锁（Gap Lock）、临键锁（Next-Key Lock）。行锁通常在事务中由更新语句或 `SELECT ... FOR UPDATE` 触发。要让行锁精确，查询条件应命中索引；如果条件无法用索引，可能扫描并锁住更多记录，甚至表现得像锁表。

### 试一试

```sql
START TRANSACTION; -- 开启事务
SELECT * FROM product WHERE id = 1 FOR UPDATE; -- 锁定主键对应行
UPDATE product SET name = 'book2' WHERE id = 1; -- 修改被锁定行
COMMIT; -- 提交并释放锁
```

预期效果：事务提交后名称更新，其他事务在提交前可能等待同一行。

### ⚠️ 常见坑

- **坑 1：没有索引导致锁范围扩大** — `WHERE` 条件无法用索引时，锁竞争会明显增加。
- **坑 2：事务不提交** — 行锁会一直持有到事务结束；应用异常要确保回滚。
- **坑 3：锁定顺序不一致** — 多事务以不同顺序锁多行，容易死锁。

### 进阶说明

行锁不是锁“Java 对象”，而是数据库内部记录或范围；业务代码中的 synchronized 不能替代数据库锁。

## 表锁（Table Lock）

> 💡 **为什么需要表锁？**

某些结构变更、批量维护或非 InnoDB 场景会涉及整表锁。理解表锁能解释为什么一个 DDL 或批处理会让整张表读写变慢。

### 怎么用

表锁（Table Lock）锁住整张表，粒度粗，并发能力差，但管理简单。MySQL 中显式 `LOCK TABLES` 较少在业务代码中使用，更多见于备份、维护或特殊引擎。DDL 也可能获得元数据锁（Metadata Lock, MDL），导致其他语句等待。线上执行表结构变更前，应评估表大小、事务、执行时机和回滚方案。

### 试一试

```sql
LOCK TABLES product READ; -- 加读表锁
SELECT COUNT(*) FROM product; -- 读取数据
UNLOCK TABLES; -- 释放表锁
```

预期效果：当前会话可读表；释放后恢复正常。

### ⚠️ 常见坑

- **坑 1：业务代码手动表锁** — 容易阻塞大量请求；通常应避免。
- **坑 2：忽略 MDL** — 长事务未结束时，DDL 可能等待元数据锁并阻塞后续访问。
- **坑 3：大表直接变更** — 大表 DDL 要评估 Online DDL 或使用在线变更工具。

### 进阶说明

表锁适合维护，不适合作为高并发业务一致性的常规手段；业务并发优先考虑行锁、唯一约束或乐观锁。

## 乐观锁（Optimistic Lock）

> 💡 **为什么需要乐观锁？**

有些业务冲突概率低，例如编辑个人资料或更新文章标题。乐观锁不提前加数据库锁，而是在提交时检查版本，减少锁等待。

### 怎么用

乐观锁（Optimistic Lock）常用版本号 `version` 或更新时间 `updated_at` 实现。更新时带上旧版本条件：`WHERE id=? AND version=?`，如果影响行数为 0，说明数据被别人改过，需要重试或提示用户。它适合读多写少、冲突较低的场景。

### 试一试

```sql
CREATE TABLE stock_item (id BIGINT PRIMARY KEY, qty INT NOT NULL, version INT NOT NULL); -- 建表
INSERT INTO stock_item VALUES (1, 10, 1); -- 初始库存
UPDATE stock_item SET qty = qty - 1, version = version + 1 WHERE id = 1 AND version = 1; -- 按版本更新
```

预期效果：第一次更新影响 1 行；再次用 `version=1` 更新影响 0 行。

### ⚠️ 常见坑

- **坑 1：不检查影响行数** — 乐观锁是否成功要看更新行数，不是 SQL 不报错就成功。
- **坑 2：高冲突场景盲目重试** — 大量重试会放大压力；热点库存更适合队列、行锁或原子扣减。
- **坑 3：版本字段没有参与条件** — 只更新版本不校验旧版本，等于没有乐观锁。

### 进阶说明

乐观锁是应用层并发控制模式，不是 MySQL 专属功能；很多 ORM 都提供版本字段支持。

## 悲观锁（Pessimistic Lock）

> 💡 **为什么需要悲观锁？**

库存扣减、账户余额变更等场景冲突概率高，必须先锁住关键数据再修改。悲观锁假设冲突会发生，因此提前阻止别人并发修改。

### 怎么用

悲观锁（Pessimistic Lock）在 MySQL 中常通过事务内 `SELECT ... FOR UPDATE` 或更新语句实现。使用时要保证条件命中索引、事务尽快提交、所有业务统一锁顺序。它适合强一致、高冲突、不能轻易失败重试的核心数据。

### 试一试

```sql
START TRANSACTION; -- 开启事务
SELECT qty FROM stock_item WHERE id = 1 FOR UPDATE; -- 锁定库存行
UPDATE stock_item SET qty = qty - 1 WHERE id = 1 AND qty > 0; -- 扣减库存
COMMIT; -- 提交事务释放锁
```

预期效果：库存大于 0 时扣减成功，同一行并发事务需要等待。

### ⚠️ 常见坑

- **坑 1：锁内做慢操作** — 调远程接口、发消息、复杂计算都应尽量放到锁外。
- **坑 2：没有余额/库存条件** — 只加锁不校验业务条件仍可能扣成负数。
- **坑 3：死锁后不处理异常** — 数据库可能回滚其中一个事务，应用要捕获并重试或提示。

### 进阶说明

悲观锁与乐观锁不是谁替代谁：低冲突用乐观锁，高冲突强一致用悲观锁，热点极高时还要考虑队列化或缓存预扣。

## 性能优化（Performance Optimization）

> 💡 **为什么需要性能优化？**

数据库常是后端系统瓶颈。慢 SQL、错误索引、长事务、连接池不当和大表设计问题都会让接口变慢甚至拖垮服务。

### 怎么用

性能优化（Performance Optimization）按层次推进：先定位慢 SQL，再看执行计划和索引；再看事务长度、锁等待和连接池；最后看表结构、分区、归档、读写分离、缓存和硬件。不要一上来就分库分表。MySQL 常用工具包括慢查询日志、`EXPLAIN`、`SHOW PROCESSLIST`、Performance Schema、`SHOW ENGINE INNODB STATUS`。

### 试一试

```sql
EXPLAIN SELECT id, email FROM idx_user WHERE name = 'alice'; -- 分析查询计划
SHOW PROCESSLIST; -- 查看当前连接和执行状态
SHOW VARIABLES LIKE 'slow_query_log'; -- 查看慢查询日志开关
```

预期效果：看到查询计划、连接状态和慢查询配置。

### ⚠️ 常见坑

- **坑 1：没有指标就优化** — 先定位慢点，再调整；否则容易引入新问题。
- **坑 2：把缓存当万能解法** — 缓存会带来一致性、穿透、雪崩等问题；数据库 SQL 仍要合理。
- **坑 3：过早分库分表** — 分库分表会增加事务、查询、运维复杂度；先做索引、SQL、归档和读写分离评估。

### 进阶说明

选型指南：单条 SQL 慢先查执行计划；并发等待多先查锁和事务；连接打满看连接池和慢查询；数据量过大再考虑归档、分区或拆分。

## ✅ 你已经学会了什么

- [ ] 我能区分主键索引、唯一索引、普通索引、联合索引、前缀索引和全文索引。
- [ ] 我理解 B+ 树、聚簇索引、二级索引、回表和覆盖索引。
- [ ] 我能用 EXPLAIN 初步判断索引是否被使用。
- [ ] 我能解释 ACID 四个特性及其在事务中的作用。
- [ ] 我能区分读未提交、读已提交、可重复读、串行化隔离级别。
- [ ] 我理解行锁、间隙锁、临键锁和条件命中索引的重要性。
- [ ] 我知道表锁和元数据锁可能阻塞业务访问。
- [ ] 我能用版本号实现乐观锁，并检查影响行数。
- [ ] 我能用 `SELECT ... FOR UPDATE` 理解悲观锁适用场景。
- [ ] 我能按慢 SQL、索引、事务、锁、连接池和架构层次进行性能优化。

## 📚 延伸阅读

- 想深入了解：搜索 "MySQL 8.4 InnoDB indexes"
- 想深入了解：搜索 "MySQL transaction isolation levels"
- 想深入了解：搜索 "MySQL EXPLAIN output format"
- 相关知识点：Redis 缓存、分库分表、JVM 性能调优
