# MySQL 主从复制（Master-Slave Replication）

> 📌 **适用版本**：MySQL 5.7 / 8.0+
> 📖 **前置要求**：建议先学习《15-数据备份与恢复.md》（理解 binlog），以及 MySQL 基础操作

---

## 一、主从复制原理（binlog 同步机制）

### 「为什么需要它」

> 💡 **为什么需要主从复制？**

一台 MySQL 顶不住流量了怎么办？读写分离是最常见的扩展方案：主库负责写入，从库负责查询，把读流量分摊到多台服务器上。而这套架构的底层技术就是主从复制。除此之外，主从复制还承担着"准实时备份"的角色——主库是真身，从库是影子，主库挂了可以从从库切过去，避免完全停服。

### 「怎么用」

主从复制的核心流程分三步：

```
步骤 1：主库上所有数据变更（INSERT / UPDATE / DELETE / DDL）写入 binlog
步骤 2：从库的 I/O 线程连接到主库，把主库的 binlog 拷贝到本地，存为中继日志（Relay Log）
步骤 3：从库的 SQL 线程读取中继日志，在本地重放 SQL，实现数据同步
```

用图来表示就是这个链条：

```
[客户端写入] → [主库：执行 SQL + 写 binlog]
                    ↓  (从库 I/O 线程拉取)
               [从库：写 Relay Log]
                    ↓  (从库 SQL 线程回放)
               [从库：执行 SQL，数据同步完成]
```

**三个关键线程**：

| 线程 | 所在位置 | 作用 |
|------|---------|------|
| Binlog Dump 线程 | 主库 | 主库为每个从库连接创建一个线程，负责把 binlog 内容发送给从库 |
| I/O 线程 | 从库 | 连接主库，接收 binlog，写入本地 Relay Log |
| SQL 线程 | 从库 | 读取 Relay Log，在本地数据库执行 SQL 语句 |

**两种日志文件对比**：

| 日志类型 | 位置 | 说明 |
|---------|------|------|
| Binary Log（binlog） | 主库 | 记录所有数据变更事件 |
| Relay Log（中继日志） | 从库 | binlog 的"副本"，SQL 线程从这里回放 |

**binlog 的三种格式已经在《数据备份与恢复》中详细说明**，这里不再重复。主从复制中 ROW 格式是最推荐的选择，因为它保证主从数据严格一致。

📖 **知识扩展：异步复制的位置追踪机制**

从库通过三个核心信息追踪同步进度：

```sql
-- 在从库上执行
SHOW SLAVE STATUS\G
```

关键字段：
- `Master_Log_File` / `Read_Master_Log_Pos`：I/O 线程读到了主库 binlog 的哪个位置
- `Relay_Log_File` / `Relay_Log_Pos`：SQL 线程回放到了 relay log 的哪个位置
- `Seconds_Behind_Master`：从库比主库慢了多少秒（延迟指标）

### 「试一试」

```bash
# 在主库上查看当前的 binlog 位置（记下来，配置从库时要用）
mysql -u root -p -e "SHOW MASTER STATUS;"
# 输出示例：File: mysql-bin.000001 | Position: 1234
# File 是 binlog 文件名，Position 是字节偏移量

# 确认主库的 server-id（每个 MySQL 实例必须不同）
mysql -u root -p -e "SHOW VARIABLES LIKE 'server_id';"
# 输出：Variable_name: server_id  Value: 1
```

### 「⚠️ 常见坑」

- **坑 1：误以为复制是"立刻同步"** — 默认是异步复制，主库提交事务后立即返回客户端，不等待从库确认，所以从库可能落后主库几秒甚至几分钟。正确做法：理解异步、半同步的区别，根据业务 RPO 选择方案。
- **坑 2：忘记给主库和从库设置不同的 server-id** — 如果两个 MySQL 实例的 server-id 相同，复制会失败（MySQL 用 server-id 区分各个实例，重复会导致 binlog 循环复制）。正确做法：配置文件里明确给每个实例分配唯一的 server-id。
- **坑 3：SQL 线程是单线程的（MySQL 5.6 之前）** — 主库可以并行写入，但从库单线程回放，高并发写入场景下延迟会越来越大。正确做法：MySQL 5.7+ 使用 `slave_parallel_type=LOGICAL_CLOCK` 开启并行回放。

---

## 二、主从配置步骤

### 「为什么需要它」

> 💡 **为什么需要手把手配置？**

原理听懂了，不动手配置一遍还是不会。主从配置涉及修改配置文件、创建复制账号、锁定和导出数据、启动复制等多个步骤，漏一步复制就起不来。本节给出从零开始的完整配置流程。

### 「怎么用」

假设有两台服务器：
- 主库：192.168.1.100
- 从库：192.168.1.101

#### 第一步：修改主库配置（my.cnf / my.ini）

```ini
[mysqld]
server-id = 1                     # 主库 ID，必须唯一
log-bin = mysql-bin               # 开启 binlog
binlog_format = ROW               # 使用 ROW 格式
expire_logs_days = 7              # binlog 保留天数
```

重启主库 MySQL 使配置生效：
```bash
systemctl restart mysql
```

#### 第二步：修改从库配置（my.cnf / my.ini）

```ini
[mysqld]
server-id = 2                               # 从库 ID，不能和主库重复
relay-log = mysql-relay-bin                  # 中继日志文件名前缀
read_only = ON                              # 设置为只读（防止误写从库）
log_bin = mysql-bin                          # 建议从库也开启 binlog（方便后续切换）
binlog_format = ROW
```

重启从库 MySQL 使配置生效：
```bash
systemctl restart mysql
```

#### 第三步：在主库上创建复制专用账号

```sql
-- 在主库执行
CREATE USER 'repl'@'192.168.1.101' IDENTIFIED BY 'ReplPass123!';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'192.168.1.101';
FLUSH PRIVILEGES;
```

#### 第四步：获取主库的一致性快照

```bash
# 在主库上，先锁表获取一致性 binlog 位置，然后导出
mysqldump -u root -p \
    --all-databases \
    --single-transaction \
    --master-data=2 \
    --routines --triggers --events \
    > /tmp/master_dump.sql
```

`--master-data=2` 会在 SQL 文件中以注释方式写入当前的 binlog 文件位置，恢复从库后就不用手动 `CHANGE MASTER TO` 指定位置。

#### 第五步：将备份导入从库

```bash
# 把备份文件传到从库服务器
scp /tmp/master_dump.sql root@192.168.1.101:/tmp/

# 在从库上导入
mysql -u root -p < /tmp/master_dump.sql
```

#### 第六步：在从库上配置主库连接信息

```sql
-- 在从库执行
CHANGE MASTER TO
    MASTER_HOST='192.168.1.100',
    MASTER_USER='repl',
    MASTER_PASSWORD='ReplPass123!',
    MASTER_PORT=3306,
    MASTER_LOG_FILE='mysql-bin.000001',   -- 从 SHOW MASTER STATUS 获得
    MASTER_LOG_POS=1234;                   -- 从 SHOW MASTER STATUS 获得
```

如果第五步用了 `--master-data=2`，这些信息已经隐含在备份 SQL 文件开头的注释中，会优先使用，`MASTER_LOG_FILE` 和 `MASTER_LOG_POS` 可以省略。

#### 第七步：启动复制并验证

```sql
-- 在从库执行
START SLAVE;

-- 查看复制状态
SHOW SLAVE STATUS\G
```

关注这两个值：
```
Slave_IO_Running: Yes     -- I/O 线程正常运行
Slave_SQL_Running: Yes    -- SQL 线程正常运行
```

两者都是 `Yes` 表示复制正常运行。

#### 📖 知识扩展：CHANGE MASTER TO vs CHANGE REPLICATION SOURCE TO

从 MySQL 8.0.23 开始，官方推荐使用 `CHANGE REPLICATION SOURCE TO` 替代 `CHANGE MASTER TO`（去 Master/Slave 化命名），参数名也相应变化：

```sql
-- MySQL 8.0.23+ 推荐写法（与上面的指令功能等效）
CHANGE REPLICATION SOURCE TO
    SOURCE_HOST='192.168.1.100',
    SOURCE_USER='repl',
    SOURCE_PASSWORD='ReplPass123!',
    SOURCE_PORT=3306,
    SOURCE_LOG_FILE='mysql-bin.000001',
    SOURCE_LOG_POS=1234;
```

同理，`SHOW SLAVE STATUS` → `SHOW REPLICA STATUS`，`START SLAVE` → `START REPLICA`。旧命令仍然兼容，但新项目建议用新命名。

### 「试一试」

```bash
# 快速验证主从是否同步

# 1. 在主库创建一条测试数据
mysql -u root -p -e "
CREATE DATABASE IF NOT EXISTS test_repl;
USE test_repl;
CREATE TABLE sync_test (id INT PRIMARY KEY, msg VARCHAR(100));
INSERT INTO sync_test VALUES (1, 'hello from master');
"
# 输出（在从库上查询确认）：
# 主库上插入了 (1, 'hello from master')

# 2. 立即在从库查询（正常配置下应该几秒内同步过来）
mysql -u root -p -e "SELECT * FROM test_repl.sync_test;"
# 输出：1  hello from master  （数据已同步）
```

### 「⚠️ 常见坑」

- **坑 1：主库已有大量数据时从库接入忘记锁表** — 直接用 `--master-data=2` 导出时，如果不加 `--single-transaction`（且用了 MyISAM 表）或不用 mysqldump，数据导出和 binlog 位置之间会产生不一致。正确做法：mysqldump 加上 `--single-transaction`，或先执行 `FLUSH TABLES WITH READ LOCK` 再导出。
- **坑 2：从库已经有数据直接 CHANGE MASTER** — 从库上如果已有数据库且不是来自主库备份，直接启动复制会导致主键冲突和数据不一致。正确做法：从库必须从主库的全量备份开始克隆。
- **坑 3：网络抖动后 I/O 线程断开，`Seconds_Behind_Master` 飙升** — 默认复制没有自动重连机制。正确做法：配置从库参数 `slave_net_timeout=60`（超时后自动重连），并在监控系统中对 `Slave_IO_Running`、`Slave_SQL_Running`、`Seconds_Behind_Master` 三个指标设置告警。

---

## 三、一主多从架构

### 「为什么需要它」

> 💡 **为什么需要一主多从？**

单个从库只能分流一部分读请求。当读流量继续增长，一台从库也撑不住时，就需要接入更多从库：3 台、5 台甚至更多，把读请求分散到所有从库上，实现读能力的水平扩展。

### 「怎么用」

一主多从的架构原理和一主一从完全一样，只是多接了几个从库。每个从库独立从主库拉取 binlog，互不影响。

**拓扑结构**：

```
                  ┌──────────┐
                  │   主库    │  ← 处理所有写请求
                  │ (Master) │
                  └────┬─────┘
          ┌────────────┼────────────┐
          │            │            │
     ┌────┴────┐  ┌────┴────┐  ┌────┴────┐
     │  从库1  │  │  从库2  │  │  从库3  │  ← 处理读请求
     │ Slave-1 │  │ Slave-2 │  │ Slave-3 │
     └─────────┘  └─────────┘  └─────────┘
```

每个从库的配置过程与第二节完全一致，只需注意：
1. 每个从库必须有唯一的 `server-id`
2. 都需要从主库全量备份克隆
3. 最好都设置 `read_only=ON` 防止误写

**从库数量和大限制**：

理论上 MySQL 没有硬性限制从库数量，但实际上受三个因素约束：
- 主库的网络带宽：每个从库都要拉一份 binlog，从库越多主库出站流量越大
- 主库的 CPU 和 I/O：主库需要为每个从库开一个 Binlog Dump 线程
- 从库之间的延迟容纳度：从库越多，极端情况下部分从库延迟更大的可能性也增加

一般实践经验：**10 台以内的从库**是多数场景的上限，超过 10 台考虑引入中间层（如 ProxySQL、MySQL Router）或者分库分表。

### 「试一试」

无独立可运行示例。一主多从配置过程就是把第二节的"从库配置"在多台机器上重复执行，确保每个从库 `server-id` 不同即可。

### 「⚠️ 常见坑」

- **坑 1：从库太多把主库网络带宽打满** — 每个从库都全量拉取 binlog，10 个从库意味着主库要发送 10 份 binlog。正确做法：监控主库网络出站流量，从库过多时评估级联复制（从库再接从库）。
- **坑 2：应用层不做读写分离就直接接多从库** — 所有请求仍然全打到主库，加了从库也没用。正确做法：应用层或中间件按业务场景做读/写分流，主库只处理写请求。
- **坑 3：以为加从库能无限提升性能** — 主库的写入能力是有上限的，从库再多也无法分担主库的写入压力。正确做法：当写入成为瓶颈时应考虑分库分表而非继续加从库。

---

## 四、复制延迟问题

### 「为什么需要它」

> 💡 **为什么复制延迟是个大问题？**

主从复制默认是异步的，主库写完数据后不等从库确认就返回。这意味着：用户刚下了单，刷新页面去查订单列表（查询打到了从库），发现订单不翼而飞——因为从库还没来得及同步。这就是复制延迟造成的一致性问题，也是读写分离架构下面临的最大挑战之一。

### 「怎么用」

**监控延迟**：

```sql
-- 在从库执行
SHOW SLAVE STATUS\G
```

核心指标 `Seconds_Behind_Master`：从库比主库慢了多少秒。0 表示无延迟，越大说明落后越多。

查看更精确的延迟信息（MySQL 8.0）：

```sql
SELECT
    MASTER_LOG_FILE,
    READ_MASTER_LOG_POS,
    RELAY_LOG_FILE,
    RELAY_LOG_POS,
    SECONDS_BEHIND_MASTER
FROM performance_schema.replication_applier_status;
```

**延迟产生的原因和解决方案**：

| 原因 | 说明 | 解决方案 |
|------|------|---------|
| 从库硬件差 | 主库 SSD，从库 HDD | 从库硬件不低于主库 |
| 大量并发写入 | 主库多线程写，从库单线程回放 | 开启并行复制 |
| 大事务 | 一个事务花了 10s，从库也要花 10s 回放 | 拆分大事务，批量操作拆小 |
| 主库无主键表 | 无主键表 DELETE/UPDATE 需要在从库做全表扫描 | 所有表必须有主键 |
| 从库上有慢查询 | 从库上的分析查询拖慢了 SQL 线程 | 慢查询分流到专用分析从库 |

**并行复制配置**（MySQL 5.7+）：

```ini
[mysqld]
# 开启基于逻辑时钟的并行复制
slave_parallel_type = LOGICAL_CLOCK
slave_parallel_workers = 4     # 并行回放线程数
slave_preserve_commit_order = ON  # 保证并行回放下的提交顺序
```

> 并行复制可以让从库的多个 worker 线程同时回放不同事务，大幅降低延迟。worker 数量一般设为 CPU 核数的 50%-100%。

📖 **知识扩展：基于 WRITESET 的并行复制（MySQL 8.0）**

MySQL 8.0 支持更先进的 WRITESET 并行复制，它分析事务修改了哪些行，把互不冲突的事务（修改不同行的事务）分配给不同的 worker 并行回放，比 LOGICAL_CLOCK 的并发度更高：

```sql
-- MySQL 8.0 中启用基于 WRITESET 的并行复制
SET GLOBAL binlog_transaction_dependency_tracking = WRITESET;
SET GLOBAL transaction_write_set_extraction = XXHASH64;
```

这对高并发 insert-update 场景的延迟改善效果尤其明显。

### 「试一试」

```bash
# 在主库执行一个大事务，然后在从库观察 Seconds_Behind_Master 的变化

# 1. 主库：创建一个 10 万行的事务（模拟批量写入）
mysql -u root -p -e "
USE test_repl;
DROP TABLE IF EXISTS delay_test;
CREATE TABLE delay_test (id INT PRIMARY KEY, data TEXT);
"
# 先创建表

# 2. 往表里插大量数据（产生一个大事务）
mysql -u root -p -e "
USE test_repl;
INSERT INTO delay_test (id, data)
SELECT seq, REPEAT('x', 1000)
FROM (SELECT @row := @row + 1 AS seq FROM 
      (SELECT 0 UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4) t1,
      (SELECT 0 UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4) t2,
      (SELECT 0 UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4) t3,
      (SELECT @row := 0) r
) nums LIMIT 10000;
"
# 创建 1 万行数据（每行约 1KB），观察从库延迟

# 3. 立即在从库查看延迟
mysql -u root -p -e "SHOW SLAVE STATUS\G" | grep Seconds_Behind_Master
# 输出：Seconds_Behind_Master: 2  （暂时落后 2 秒，回放完后恢复 0）
```

### 「⚠️ 常见坑」

- **坑 1：只监控 `Seconds_Behind_Master` 但不理解其含义** — 这个值只是一个粗略估计，不代表真实的延迟秒数。网络抖动或从库负载变化时这个值会不准，甚至可能为 0 但实际上已经追不上了（因为 SQL 线程报错停掉了）。正确做法：除 `Seconds_Behind_Master` 外，还要监控 `Slave_IO_Running` 和 `Slave_SQL_Running`。
- **坑 2：并行复制配置了但没生效** — 并行复制要求 binlog_format=ROW（STATEMENT 格式禁用它），而且 `slave_preserve_commit_order=ON` 在某些场景下会降低并行度。正确做法：确认 binlog_format 为 ROW，观察 `performance_schema.replication_applier_status_by_worker` 表中的 worker 活跃情况。
- **坑 3：忽略慢查询对从库复制的影响** — 从库上跑了报表查询（`SELECT COUNT(*) FROM 亿级表`），占用大量 I/O，拖慢 SQL 线程回放速度。正确做法：分析型查询应分流到专用从库，不与在线服务的从库混用。

---

## 五、半同步复制（Semi-Sync Replication）

### 「为什么需要它」

> 💡 **为什么需要半同步复制？**

异步复制最大的问题：主库提交了事务，从库还没收到就宕机了，这个已提交的事务就丢了。银行转账、订单扣库存等场景零容忍丢数据。半同步复制就是为接近"数据零丢失"目标设计的：主库提交事务后必须等待至少一个从库确认收到 binlog，才返回客户端成功。

### 「怎么用」

**半同步复制的工作流程**：

```
异步复制：
[主库执行SQL] → [写binlog] → [返回客户端成功] → [从库异步拉取]

半同步复制：
[主库执行SQL] → [写binlog] → [等待从库ACK] → [从库收到binlog，回复ACK]
                                      ↓ (不等从库回放完，只要收到即可)
                                [返回客户端成功]
```

> 注意：半同步只保证从库"收到"了 binlog，不保证从库已经"执行"完。可以理解为"至少有一个副本收到了日志"，而非"至少有一个副本已同步完数据"。

**安装和启用半同步复制**：

```sql
-- 在主库和从库都执行（安装插件）
INSTALL PLUGIN rpl_semi_sync_master SONAME 'semisync_master.so';
INSTALL PLUGIN rpl_semi_sync_slave  SONAME 'semisync_slave.so';

-- 主库：开启半同步
SET GLOBAL rpl_semi_sync_master_enabled = 1;
SET GLOBAL rpl_semi_sync_master_timeout = 10000;  -- 超时 10 秒后降级为异步

-- 从库：开启半同步
SET GLOBAL rpl_semi_sync_slave_enabled = 1;

-- 从库重启 I/O 线程使配置生效
STOP SLAVE IO_THREAD;
START SLAVE IO_THREAD;
```

**查看半同步状态**：

```sql
-- 主库
SHOW STATUS LIKE 'Rpl_semi_sync_master_status';
-- 输出：ON 表示半同步当前生效

SHOW STATUS LIKE 'Rpl_semi_sync_master_clients';
-- 输出：半同步从库的数量
```

**半同步复制 vs 异步复制对比**：

| 维度 | 异步复制 | 半同步复制 |
|------|---------|-----------|
| 数据安全 | 可能丢已提交事务 | 不丢（前提：至少有一个半同步从库在线） |
| 写入延迟 | 低 | 中等（增加一次网络 RTT） |
| 从库故障影响 | 无 | 超时后自动降级为异步 |
| 吞吐量 | 高 | 略低 |

📖 **知识扩展：增强半同步（AFTER_SYNC vs AFTER_COMMIT）**

MySQL 5.7 引入了增强半同步（`rpl_semi_sync_master_wait_point = AFTER_SYNC`），默认为 AFTER_SYNC。它与旧版 AFTER_COMMIT 的区别：

- **AFTER_COMMIT（旧）**：主库先提交事务到存储引擎 → 再等从库 ACK → 返回客户端。问题：如果主库在等 ACK 时宕机，事务已提交但客户端没收到成功，切换后可能读到"半提交"的数据。
- **AFTER_SYNC（新，默认）**：主库写 binlog → 等从库 ACK → 再提交到存储引擎 → 返回客户端。好处：无论如何都不会出现主库有但从库没有的数据，切换后数据一致。

```sql
-- 查看当前设置（MySQL 5.7+ 默认 AFTER_SYNC）
SHOW VARIABLES LIKE 'rpl_semi_sync_master_wait_point';
```

### 「试一试」

```bash
# 查看主库上半同步复制的统计信息
mysql -u root -p -e "
SHOW STATUS LIKE 'Rpl_semi_sync_master_status';
SHOW STATUS LIKE 'Rpl_semi_sync_master_yes_tx';     -- 半同步模式完成的事务数
SHOW STATUS LIKE 'Rpl_semi_sync_master_no_tx';      -- 降级为异步的事务数
"
# 如果 no_tx 持续增长，说明从库响应慢或超时，半同步在频繁降级
```

### 「⚠️ 常见坑」

- **坑 1：以为半同步复制 = 数据完全不丢** — 半同步只保证至少一个从库"收到"了 binlog，但如果所有从库都挂了（超时后自动降级），后面写的数据照样可能丢。正确做法：半同步是"减少"丢失概率，不是"消除"。
- **坑 2：半同步超时后忘记监控降级** — `rpl_semi_sync_master_timeout` 到期后变为异步，如果不监控，可能长期在异步模式运行而不自知。正确做法：监控 `Rpl_semi_sync_master_status` 是否为 ON，对从异步 → 半同步的切换设置告警。
- **坑 3：单半同步从库场景下从库故障导致主库写入卡住** — 只有一个从库启用了半同步，它断连后主库要等 `timeout`（默认 10s）才能转为异步。正确做法：至少配置 2 个半同步从库（`rpl_semi_sync_master_wait_for_slave_count`），或合理设置超时时间。

---

## 六、GTID 复制

### 「为什么需要它」

> 💡 **为什么需要 GTID 复制？**

传统的主从复制靠的是 binlog 文件 + 位置偏移（`mysql-bin.000001:1234`）来定位同步起点。这个方式有两个严重问题：

1. **切换麻烦**：从库要切到另一个主库时，需要手动在新主库上 `SHOW MASTER STATUS` 找到正确的位置，容易算错。
2. **无法自动跳过已执行事务**：把一个从库提升为主库后，其他从库重新指向新主库，可能重复执行某些事务。

GTID（Global Transaction Identifier，全局事务标识符）给每个事务分配一个全局唯一的 ID。从库通过 GTID 判断哪些事务已经执行过、哪些没执行过，不再依赖二进制位置，从而实现自动化的故障切换和简化的复制管理。

### 「怎么用」

**GTID 的格式**：

```
3E11FA47-71CA-11E1-9E33-C80AA9429562:1-5
│                                       │
└─ server_uuid（每个 MySQL 实例的唯一标识）  └─ 事务编号范围
```

每个事务在主库上产生时就被分配一个唯一的 GTID，格式为 `server_uuid:transaction_id`。

**开启 GTID**（主库和从库都需要）：

```ini
[mysqld]
server-id = 1

# GTID 相关配置
gtid_mode = ON
enforce_gtid_consistency = ON
log-bin = mysql-bin
log-slave-updates = ON    # 从库也要把收到的更新记入自己的 binlog

# 复制相关
binlog_format = ROW
```

重启 MySQL 生效。

**使用 GTID 配置从库连接**：

```sql
-- 在从库执行（注意：不再需要 MASTER_LOG_FILE 和 MASTER_LOG_POS）
CHANGE MASTER TO
    MASTER_HOST = '192.168.1.100',
    MASTER_USER = 'repl',
    MASTER_PASSWORD = 'ReplPass123!',
    MASTER_AUTO_POSITION = 1;    -- 启用 GTID 自动定位
```

`MASTER_AUTO_POSITION=1` 告诉 MySQL："用 GTID 来判断从哪开始复制，不用我手动指定 binlog 位置。"

**查看 GTID 执行情况**：

```sql
-- 主库：查看所有已执行的 GTID
SHOW MASTER STATUS\G

-- 从库：查看已接收和已执行的 GTID
SELECT @@GLOBAL.gtid_executed;
SELECT @@GLOBAL.gtid_purged;

-- 查看复制状态
SHOW SLAVE STATUS\G
```

关键字段：
- `Retrieved_Gtid_Set`：从库从主库 IP 收到了哪些 GTID
- `Executed_Gtid_Set`：从库本地已经执行了哪些 GTID

**故障切换示例**（GTID 的最大价值）：

```
场景：主库 A 宕机，从库 B 提升为新主库，从库 C 需要重新指向 B

传统方式：
1. 在 B 上 SHOW MASTER STATUS，记录 File + Position
2. 在 C 上执行 CHANGE MASTER TO（手动指定位置）
3. 容易出错：位置稍有偏差就会丢事务或重复执行

GTID 方式：
1. 在 C 上执行：
   CHANGE MASTER TO MASTER_HOST='B', MASTER_AUTO_POSITION=1;
2. 自动定位：C 比对本地已执行的 GTID 和 B 上的 GTID，自动从断点继续
```

### GTID 复制 vs 传统复制对比

| 维度 | 传统（File + Position） | GTID |
|------|----------------------|------|
| 配置复杂度 | 需要知道 binlog 文件和位置 | 只需 MASTER_AUTO_POSITION=1 |
| 故障切换 | 手动计算位置，容易出错 | 自动定位，简化运维 |
| 跳过事务 | 手动用 sql_slave_skip_counter | 可以指定 GTID 跳过空事务 |
| 从库重新指向 | 复杂，容易丢/重复 | 简单可靠 |
| 限制 | 无特殊限制 | 不支持 CREATE TABLE ... SELECT 等语句 |
| 使用场景 | 旧系统兼容 | 所有新项目必须用 |

### 📖 知识扩展：GTID 模式下跳过错误事务

当 GTID 复制中断（比如某个事务执行失败），需要跳过它：

错误做法（传统方式，GTID 下无效）：
```sql
SET GLOBAL SQL_SLAVE_SKIP_COUNTER = 1;  -- GTID 模式下没有用！
START SLAVE;
```

正确做法（GTID 模式）：
```sql
-- 先查看当前卡在哪个 GTID
SHOW SLAVE STATUS\G  -- 看 Executed_Gtid_Set

-- 注入一个空事务（跳过这个 GTID）
SET GTID_NEXT='aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee:123';
BEGIN; COMMIT;
SET GTID_NEXT='AUTOMATIC';

-- 恢复复制
START SLAVE;
```

### 「试一试」

```bash
# 确认 GTID 是否已开启
mysql -u root -p -e "SHOW VARIABLES LIKE 'gtid_mode';"
# 输出：Variable_name: gtid_mode  Value: ON

# 查看当前已执行的 GTID
mysql -u root -p -e "SELECT @@GLOBAL.gtid_executed;"
# 输出样例：3e11fa47-71ca-11e1-9e33-c80aa9429562:1-8
# 说明 server_uuid 为 3e11fa47... 的这个实例执行了 1 到 8 号事务

# 在主库执行一个事务，观察 GTID 增长
mysql -u root -p -e "
USE test_repl;
INSERT INTO sync_test VALUES (2, 'gtid test');
SELECT @@GLOBAL.gtid_executed;
"
# 输出：...:1-9  （GTID 范围变成了 1-9，事务编号 +1）

# 在从库确认已同步
mysql -u root -p -e "SELECT * FROM test_repl.sync_test WHERE id = 2;"
# 输出：2  gtid test
```

### 「⚠️ 常见坑」

- **坑 1：降级场景下 GTID 已执行但 binlog 未持久化** — 从库开启 GTID 时如果 `sync_binlog != 1`，异常宕机后 GTID 集合显示某事务已执行，但 binlog 里却没有该事务，从库重新连接时 GTID 空洞导致复制中断。正确做法：从库也设置 `sync_binlog=1` 或 `gtid_executed_compression_period=0`。
- **坑 2：直接从非 GTID 模式切换为 GTID 模式** — 直接写 my.cnf 改 `gtid_mode=ON` 重启不会生效，因为需要逐步升级。正确做法：分步骤将 `gtid_mode` 从 `OFF` → `OFF_PERMISSIVE` → `ON_PERMISSIVE` → `ON`，每一步都需确认状态。
- **坑 3：GTID 模式下限制了某些 SQL 语句** — `CREATE TABLE ... SELECT`、在事务中同时更新事务表和非事务表等语句在 `enforce_gtid_consistency=ON` 下会报错。正确做法：将这类语句拆分，如先 `CREATE TABLE` 再 `INSERT ... SELECT`。

---

## ✅ 你已经学会了什么

- [ ] 我理解主从复制的三步流程：主库写 binlog → 从库拉取到 Relay Log → 从库回放
- [ ] 我理解 I/O 线程和 SQL 线程的分工，知道 `Slave_IO_Running` 和 `Slave_SQL_Running` 的含义
- [ ] 我能独立完成 MySQL 主从复制的 7 步配置，从修改 my.cnf 到启动 SLAVE
- [ ] 我理解一主多从架构的原理和适用场景，知道 10 台以内是比较合理的上限
- [ ] 我知道什么是复制延迟，了解 5 个导致延迟的常见原因和解决方案
- [ ] 我能配置并行复制（LOGICAL_CLOCK + workers）来降低延迟
- [ ] 我理解半同步复制和异步复制的核心区别，知道 AFTER_SYNC 比 AFTER_COMMIT 更安全
- [ ] 我能安装和配置半同步复制插件
- [ ] 我理解 GTID 的概念（全局事务标识符），知道 GTID 的格式
- [ ] 我能使用 GTID 模式配置主从复制（MASTER_AUTO_POSITION=1）
- [ ] 我知道 GTID 模式下如何跳过错误事务（与传统的 sql_slave_skip_counter 不同）
- [ ] 我知道传统复制和 GTID 复制的切换方法
- [ ] 我理解主从复制中的三个监控关键点：运行状态、延迟、半同

## 📚 延伸阅读

- 官方主从复制文档：搜索 "MySQL Replication"
- 深入了解并行复制的实现原理：搜索 "MySQL slave_parallel_workers 原理"
- 高可用架构进阶：搜索 "MHA (MySQL Master High Availability)" 和 "Orchestrator"
- MySQL 8.0 的新复制特性：搜索 "MySQL 8.0 Group Replication"
- 在主从架构上实现读写分离：搜索 "ProxySQL 读写分离配置"
- GTID 深度解析：搜索 "MySQL GTID 原理与实践"
