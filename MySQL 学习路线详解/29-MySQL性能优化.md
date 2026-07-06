# MySQL 性能优化（Performance Tuning）

> 📌 **适用版本**：MySQL 5.7 / 8.0+
> 📖 **前置要求**：建议先学习《SQL 查询优化》和《MySQL 索引详解》

---

## 1. 性能优化总纲

### 「为什么需要它」

> 💡 **为什么需要优化？**

数据库上线跑着跑着就慢了——CPU 100%、慢查询堆积、连接池打满。性能优化不是"加索引"一个动作，而是一套从定位到验证的系统工程。如果不对优化方法论有全局认知，很容易东改一下参数、西加一个索引，问题反复出现，找不到根源。

### 「怎么用」

MySQL 性能优化遵循一个经典的排查链条：

```
发现症状 → 定位瓶颈 → 分析根因 → 制定方案 → 验证效果 → 持续监控
```

**三个核心优化层面**：

| 层面 | 优化对象 | 典型手段 |
|------|---------|---------|
| SQL 层 | 慢查询、索引缺失、全表扫描 | 加索引、改写 SQL、消除子查询 |
| 配置层 | 缓冲池、日志、连接数 | 调整 my.cnf 参数 |
| 硬件/OS 层 | CPU、内存、磁盘 I/O | 升级 SSD、增加内存、内核参数调优 |

优化的黄金法则：**先定位再动手，先 SQL 再配置**。90% 的性能问题出在 SQL 层，盲目调配置参数往往是瞎折腾。

📖 **知识扩展：性能优化的定量衡量**

优化前必须建立基线（baseline），无法衡量的优化等于没有优化：

- **QPS（Queries Per Second）**：每秒查询数，衡量吞吐量
- **TPS（Transactions Per Second）**：每秒事务数，衡量写入能力
- **95th/99th 延迟**：95% 和 99% 的请求在多少毫秒内完成，衡量响应速度
- **资源利用率**：CPU / 内存 / 磁盘 I/O 的占用率

举例：优化前 QPS=800、P99 延迟=2s；加索引后 QPS=3000、P99=200ms，这才是可量化的优化效果。

### 「试一试」

本节为总纲，无独立试例。后续每节有对应的实操示例。

### 「⚠️ 常见坑」

- **坑 1：不看监控直接动手改参数** — 没定位瓶颈就调 `innodb_buffer_pool_size`，可能把问题搞得更糟。正确做法：先用 `SHOW ENGINE INNODB STATUS`（G 参数查看）或监控系统找出真正的瓶颈。
- **坑 2：只优化不建立基线** — 改完后不知道提升多少，老板也没法汇报。正确做法：优化前后分别跑性能压测，用 QPS/TPS/P99 延迟量化对比。
- **坑 3：头痛医头脚痛医脚** — CPU 高了就升级 CPU，I/O 高了就换 SSD，从来不查慢查询日志。正确做法：永远从慢查询日志入手，90% 的问题本质上是 SQL 问题。

---

## 2. 配置优化：innodb_buffer_pool_size 等核心参数

### 「为什么需要它」

> 💡 **为什么需要配置优化？**

MySQL 的默认配置是为 1990 年代的 512MB 内存服务器设计的，直接用在现代硬件上是巨大的性能浪费。innodb_buffer_pool_size 默认只有 128MB，而生产服器通常是 64GB+ 内存——相当于用一瓶水的容量跑一个泳池的数据量。

### 「怎么用」

以下是 InnoDB 场景下最关键的几个配置参数，按重要性排序：

#### ① innodb_buffer_pool_size — 最重要的参数，没有之一

InnoDB 通过缓冲池（Buffer Pool）缓存数据和索引。SQL 读数据时先查缓冲池，命中就不需要读磁盘。这个值越大，磁盘 I/O 越少。

```ini
# 建议设置为物理内存的 50%-70%（独立 MySQL 服务器可达 80%）
# 8GB 内存 → 4-5GB
# 64GB 内存 → 40-50GB
innodb_buffer_pool_size = 40G

# MySQL 8.0 支持在线动态调整
# SET GLOBAL innodb_buffer_pool_size = 42949672960;  # 40GB
```

**多个缓冲池实例**（减少并发争用）：

```ini
# 当 buffer_pool_size > 1GB 时建议设置多个实例
innodb_buffer_pool_instances = 8   # 一般为 CPU 核数
```

#### ② innodb_log_file_size — redo log 文件大小

redo log 是 InnoDB 的写缓冲区。更大的 redo log 让 InnoDB 合并更多随机写为顺序写，减少 checkpoint 频率，提升写入性能。

```ini
# 建议大小：业务高峰期 1 小时产生的日志量
# 太小 → 频繁 checkpoint → I/O 抖动
# 太大 → 崩溃恢复时间长
innodb_log_file_size = 2G

# 缓冲区大小（默认 16MB 太小）
innodb_log_buffer_size = 64M
```

#### ③ innodb_flush_log_at_trx_commit — 刷盘策略

控制 redo log 的刷盘频率，影响写入性能和数据安全性：

```ini
# 设为 1（默认）：每次提交都刷盘，最安全，性能最低
# 设为 2：每秒刷一次，宕机最多丢 1 秒数据，性能好
# 设为 0：每秒刷一次（由后台线程），性能最好，最不安全

innodb_flush_log_at_trx_commit = 2   # 高并发写入场景建议
```

**对比**：

| 值 | 刷盘时机 | 崩溃丢数据 | 写入性能 |
|----|---------|-----------|---------|
| 1 | 每次提交 | 不丢 | 最低 |
| 2 | 每秒 | 最多 1 秒 | 中等 |
| 0 | 每秒（异步） | 最多 1 秒 | 最高 |

金融、支付等场景必须设为 1；日志、分析等场景可以设为 2。

#### ④ sync_binlog — binlog 刷盘策略

```ini
sync_binlog = 1     # 每次事务都同步 binlog 到磁盘，最安全
# sync_binlog = 0  # 由操作系统决定刷盘时机，性能最高
```

innodb_flush_log_at_trx_commit 和 sync_binlog 组合使用决定"双 1"安全级别：

| 配置 | 安全性 | 性能 | 场景 |
|------|-------|------|------|
| 双 1（flush=1, sync=1） | 最安全 | 最低 | 金融 |
| 1+0（flush=1, sync=0） | 安全 | 中 | 一般业务 |
| 2+0（flush=2, sync=0） | 较低 | 高 | 日志/缓存 |

#### ⑤ 其他常用参数

```ini
# 连接数（根据实际并发量设置，不要过大）
max_connections = 500

# 每个连接的内存缓冲区（影响排序和 JOIN 性能）
sort_buffer_size = 4M
join_buffer_size = 4M

# InnoDB 打开文件数
innodb_open_files = 4000
innodb_file_per_table = ON   # 每表一个表空间（推荐）

# 查询缓存（MySQL 8.0 已移除，5.7 建议关闭）
query_cache_type = 0
query_cache_size = 0

# 临时表内存大小
tmp_table_size = 64M
max_heap_table_size = 64M
```

### 「试一试」

```bash
# 查看当前配置
mysql -u root -p -e "
SHOW VARIABLES LIKE 'innodb_buffer_pool_size';
SHOW VARIABLES LIKE 'innodb_log_file_size';
SHOW VARIABLES LIKE 'innodb_flush_log_at_trx_commit';
"
# 输出示例：
# innodb_buffer_pool_size: 137438953472  (128GB，通常默认值较小)

# 查看 buffer pool 命中率（越高越好，目标 > 99%）
mysql -u root -p -e "
SHOW STATUS LIKE 'Innodb_buffer_pool_read%';
"
# Innodb_buffer_pool_read_requests：缓冲池读请求总数
# Innodb_buffer_pool_reads：从磁盘读取的次数
# 命中率 = 1 - reads / read_requests
# 如果 reads / read_requests > 0.01（命中率 < 99%），说明 buffer pool 小了

# 在线调整 buffer pool（MySQL 8.0 支持）
mysql -u root -p -e "
SET GLOBAL innodb_buffer_pool_size = 8589934592;
"  # 调整为 8GB
```

### 「⚠️ 常见坑」

- **坑 1：buffer_pool_size 设太大导致系统 OOM** — 虚拟内存 + buffer pool 超过物理内存，操作系统触发 OOM Killer 杀掉 MySQL。正确做法：buffer_pool 不超过物理内存的 70%（独立 MySQL），40% 以下（和其他服务共存）。
- **坑 2：** 一次性调整太多参数，出了问题是哪个导致的都不知道。正确做法：一次只改一个关键参数，改完压测验证，确认有效再改下一个。
- **坑 3：innodb_log_file_size 改完没删除旧 redo log** — MySQL 重启时发现旧的日志文件大小和配置不符，会拒绝启动。正确做法：改这个参数前先干净关闭 MySQL（非 kill），删除旧的 ib_logfile0/ib_logfile1，再启动。

---

## 3. SQL 优化回顾

> 📖 本节的目的是将分散在各模块中的 SQL 优化知识串联为一条完整的排查和优化链路。如果对某个环节不熟，请回顾对应的专项学习文件。

### 「为什么需要它」

> 💡 **为什么需要回顾？**

性能优化的排查顺序是固定的：先查连接、再看慢查询、分析执行计划、然后动手优化。如果跳过其中某一步直接改 SQL，很可能改错了方向。本节把这条优化链路串起来，帮助你在排查时按正确顺序走完。

### 「怎么用」

**优化链路四步走**：

```
连接层检查 → 慢查询定位 → EXPLAIN 分析 → 优化执行
```

#### 第一步：连接层检查

先排除连接层面的问题——如果连接数已经打满，查慢查询也没有意义。

```sql
-- 查看当前连接数
SHOW STATUS LIKE 'Threads_connected';

-- 查看历史最大连接数
SHOW STATUS LIKE 'Max_used_connections';

-- 查看连接上限
SHOW VARIABLES LIKE 'max_connections';

-- 如果使用率超过 80%，考虑增大 max_connections 或优化应用连接池
```

```sql
-- 查看当前所有连接，排查是否有长时间阻塞的线程
SHOW PROCESSLIST;
```

关注 `Time` 列：大量长时间运行的查询是性能问题的直接证据。

#### 第二步：慢查询定位

```sql
-- 查看慢查询是否开启
SHOW VARIABLES LIKE 'slow_query_log';

-- 查看慢查询时间阈值（超过此值的查询会被记录）
SHOW VARIABLES LIKE 'long_query_time';

-- 查看慢查询日志文件路径
SHOW VARIABLES LIKE 'slow_query_log_file';
```

**启用慢查询日志**：

```ini
[mysqld]
slow_query_log = ON
slow_query_log_file = /var/log/mysql/mysql-slow.log
long_query_time = 1              # 超过 1 秒的查询记为慢查询
log_queries_not_using_indexes = ON  # 记录未使用索引的查询
```

**使用 pt-query-digest 分析慢查询**（Percona Toolkit 工具）：

```bash
# 分析慢查询日志，找出最耗时的 TOP 10 查询
pt-query-digest /var/log/mysql/mysql-slow.log --limit=10

# 输出会按总耗时排序，列出最需要优化的查询及其指纹（去参数化的 SQL 模板）
```

#### 第三步：EXPLAIN 分析

拿到慢查询的 SQL 后，用 EXPLAIN 看它为什么慢：

```sql
EXPLAIN SELECT * FROM orders WHERE user_id = 123 AND status = 'paid';
```

**EXPLAIN 输出关键字段解读**：

| 字段 | 含义 | 好信号 | 坏信号 |
|------|------|--------|--------|
| type | 访问类型 | const、eq_ref、ref | ALL（全表扫描）、index |
| rows | 预估扫描行数 | 越少越好 | 百万级 |
| Extra | 额外信息 | Using index（覆盖索引） | Using filesort、Using temporary |
| key | 使用的索引 | 有值 | NULL |
| filtered | 过滤比例 | 接近 100 | 很小 |

**EXPLAIN 格式扩展（MySQL 8.0+）**：

```sql
-- 查看实际执行计划（而不是预估）
EXPLAIN ANALYZE SELECT * FROM orders WHERE user_id = 123;
-- 输出包含实际行数、实际时间和循环次数

-- 树形执行计划（更易读）
EXPLAIN FORMAT=TREE SELECT * FROM orders WHERE user_id = 123;
```

#### 第四步：优化执行

根据 EXPLAIN 结果采取对应措施：

| 问题类型 | type | Extra | 解决手段 |
|---------|------|-------|---------|
| 全表扫描 | ALL | - | 加索引 |
| 文件排序 | index 或 range | Using filesort | 优化排序字段的索引 |
| 临时表 | - | Using temporary | 优化 GROUP BY 字段，加索引 |
| 回表查询 | ref | - | 建立覆盖索引 |
| 索引失效 | ALL | - | 检查 WHERE 条件是否导致索引失效 |

**索引失效的常见原因**（排查时逐项检查）：

```sql
-- 1. 函数/运算在索引列上 → 索引失效
SELECT * FROM t WHERE YEAR(created_at) = 2026;  -- 错误
SELECT * FROM t WHERE created_at >= '2026-01-01' AND created_at < '2027-01-01';  -- 正确

-- 2. 隐式类型转换 → 索引失效
SELECT * FROM t WHERE phone = 13800138000;  -- phone 是 VARCHAR，但比较的是数字

-- 3. LIKE 前导模糊 → 索引失效
SELECT * FROM t WHERE name LIKE '%smith';  -- 无效
SELECT * FROM t WHERE name LIKE 'smith%';  -- 有效（范围扫描）

-- 4. OR 条件中某列没有索引 → 全表扫描
SELECT * FROM t WHERE name='Alice' OR age=25;
-- age 没有索引 → 全表扫描。改为 UNION：
SELECT * FROM t WHERE name='Alice' UNION SELECT * FROM t WHERE age=25;

-- 5. 联合索引不满足最左前缀
CREATE INDEX idx_abc ON t(a, b, c);
-- WHERE a=1 AND b=2 → 使用索引
-- WHERE b=2 AND c=3 → 不能使用索引（跳过了 a）
-- WHERE a=1 AND c=3 → 只用 a 列，c 无法走索引
```

**SQL 层面还应当避免的问题**：

```sql
-- ✗ 避免 SELECT *，只查需要的列
SELECT id, name FROM users WHERE id = 10;

-- ✗ 避免大偏移量分页（OFFSET 1000000 扫描 100 万行再丢弃）
-- ✓ 改为基于游标的分页：
SELECT id, name FROM users WHERE id > 1000000 LIMIT 20;

-- ✗ 在大数据量上COUNT(*)
SELECT COUNT(*) FROM orders;  -- 走主键索引也慢
-- ✓ 改用近似值（对于非精确统计）：
SELECT TABLE_ROWS FROM information_schema.TABLES WHERE TABLE_NAME = 'orders';
```

### 「试一试」

```bash
# 1. 开启慢查询日志（如果未开启）
mysql -u root -p -e "
SET GLOBAL slow_query_log = ON;
SET GLOBAL long_query_time = 0.1;    -- 100ms 以上就记录
"

# 2. 执行一条故意很慢的查询（跳过索引的全表扫描）
mysql -u root -p -e "
SELECT COUNT(*) FROM information_schema.COLUMNS, information_schema.TABLES;
"  # 这是一个笛卡尔积，会非常慢

# 3. 查看 slow log 中是否记录了上述查询
# tail -5 /var/log/mysql/mysql-slow.log
# 输出示例：Time: 2026-07-04T...  Query_time: 3.451234  ...

# 4. 对实际问题用 EXPLAIN 分析
mysql -u root -p -e "
EXPLAIN SELECT sql_text FROM slow_log ORDER BY query_time DESC LIMIT 5;
"  # 分析慢查询表中最慢的几个查询
```

### 「⚠️ 常见坑」

- **坑 1：只看慢查询数量不看执行频率** — 一条执行 0.1 秒但每秒跑 1000 次的查询比一条 10 秒但每天只跑一次的查询更值得优化。正确做法：用 `pt-query-digest` 按 `总耗时 = 次数 × 平均耗时` 排序。
- **坑 2：加了索引但 EXPLAIN 显示没用到** — 加了索引不代表 MySQL 一定会选它。可能原因：优化器评估不准、统计信息过期、查询条件包含 NULL。正确做法：先 `ANALYZE TABLE` 更新统计信息，再检查索引失效的原因。
- **坑 3：PHP/Jakdon 开发中常见的 SQL 循环查询（N+1 问题）** — 先查 1000 个用户的 ID，然后在循环里每个 ID 查一次 orders，产生 1001 次查询。正确做法：用 JOIN 或 `SELECT * FROM orders WHERE user_id IN (...)` 把 N+1 变成 2 次查询。

---

## 4. 硬件与操作系统层优化

### 「为什么需要它」

> 💡 **为什么优化完 SQL 还要管硬件？**

SQL 优化到了极限，索引也加了，buffer pool 也调了，QPS 还是上不去——这时候瓶颈就到了硬件和操作系统层。选择合适的硬件、调整内核参数，能让已经 SQL 优化的 MySQL 再往上走一个档次。

### 「怎么用」

**硬件选型和优化**：

| 硬件 | 推荐 | 说明 |
|------|------|------|
| CPU | 高主频 > 多核心 | MySQL 单查询用单核，高主频提升大 |
| 内存 | 越大越好，至少能装下 buffer pool | buffer_pool + 操作系统 = 全量内存预算 |
| 磁盘 | SSD（NVMe > SATA SSD > HDD） | 随机读写 SSD 比 HDD 快 100+ 倍 |
| 网络 | 万兆网卡 | 高并发从库读取场景需要 |

**操作系统参数调整（Linux）**：

```bash
# 文件系统：推荐 XFS 或 ext4，mount 时加 noatime
# /etc/fstab
/dev/sdb  /var/lib/mysql  xfs  defaults,noatime  0  0

# I/O 调度器：MySQL 建议使用 deadline 或 noop（NVMe 直接 noop）
echo deadline > /sys/block/sda/queue/scheduler

# Swappiness：降低交换倾向，避免 buffer pool 被 swap 出去
echo 1 > /proc/sys/vm/swappiness
# 或永久生效：
echo "vm.swappiness = 1" >> /etc/sysctl.conf
```

**MySQL 放置策略**：

```
推荐：
/var/lib/mysql → 独立 SSD（数据文件）
/var/log/mysql → 独立 SSD（binlog、redo log、slow log）

不推荐：
所有东西放在同一个机械硬盘上
数据和日志放在同一块盘（日志的连续写会干扰数据的随机读）
```

### 「试一试」

```bash
# 检查当前磁盘是什么类型
cat /sys/block/sda/queue/rotational
# 输出 0 → SSD，输出 1 → HDD

# 检查当前 swappiness
cat /proc/sys/vm/swappiness
# 建议值 1-10（对于数据库服务器）

# 检查 I/O 调度器
cat /sys/block/sda/queue/scheduler
# 输出：[mq-deadline] kyber none → deadline 是当前调度器
```

### 「⚠️ 常见坑」

- **坑 1：使用 HDD 跑生产数据库** — MySQL 的随机读很吃磁盘性能，HDD 的随机 IOPS 可能只有 100-200，单条全表扫描就能占满。正确做法：生产环境 MySQL 必须用 SSD。
- **坑 2：swap 没有降下来** — 操作系统把 buffer pool 的页 swap 出去了，MySQL 读数据触发 page fault，内存级别的随机读变成了磁盘级别的随机读，慢几个数量级。正确做法：`vm.swappiness = 1` 或更激进地关闭 swap。
- **坑 3：数据和日志同盘** — binlog 的连续写、redo log 的频繁写、数据文件的随机读同时发生，磁盘 I/O 严重争抢。正确做法：分离数据和日志到不同磁盘。

---

## 5. 性能压测：Sysbench / MySQL Benchmark

### 「为什么需要它」

> 💡 **为什么需要压测？**

优化做好了，但不压测你怎么知道到底提升了多少？靠听用户说"好像快了点"吗？性能压测是用可量化的指标（QPS、TPS、延迟分布）来验证优化效果的唯一手段。而且压测本身也需要讲究方法——乱压会把数据库压崩，也测不出真实极限。

### 「怎么用」

#### Sysbench — 最常用的 MySQL 压测工具

**安装**：

```bash
# CentOS/RHEL
yum install -y sysbench

# Ubuntu/Debian
apt-get install -y sysbench

# 验证安装
sysbench --version
```

**标准压测流程四步走**：

```bash
# 1. 准备测试数据
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-port=3306 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=10 \
    --table-size=1000000 \
    prepare
# 创建 sbtest 数据库，10 张表，每张 100 万行（共 1000 万行）

# 2. 预热（让数据载入 buffer pool）
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=10 \
    --table-size=1000000 \
    --time=60 \
    --threads=16 \
    run > /dev/null

# 3. 正式压测（记录结果）
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=10 \
    --table-size=1000000 \
    --time=120 \
    --threads=16 \
    run > sysbench_result.txt

# 4. 清理测试数据
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=10 \
    cleanup
```

**Sysbench 关键参数说明**：

| 参数 | 含义 | 建议 |
|------|------|------|
| --tables | 测试表数量 | 10-50 张（模拟多表场景） |
| --table-size | 每张表行数 | 10万-100万（根据内存大小调） |
| --threads | 并发线程数 | 逐步增大：16 → 64 → 128 → 256 |
| --time | 压测时长 | 至少 120 秒，让结果有统计意义 |
| --report-interval | 报告间隔 | 10 秒（观察加压过程中的性能变化） |

**压测脚本变体**：

```bash
# 纯读压测（测试 SELECT 性能）
sysbench oltp_read_only.lua ...

# 纯写压测（测试 INSERT/UPDATE/DELETE 性能）
sysbench oltp_write_only.lua ...

# 只读 Point Select（测试主键查询性能，衡量 buffer pool 效率）
sysbench oltp_point_select.lua ...
```

**如何解读压测结果**：

```
SQL statistics:
    queries performed:
        read:                            140000
        write:                           40000
        other:                           20000
        total:                           200000
    transactions:                        10000  (1000.00 per sec.)
    queries:                             200000 (20000.00 per sec.)   ← QPS
    ignored errors:                      0

Latency (ms):
    min:                                  1.23
    avg:                                 15.67
    max:                                345.21
    95th percentile:                     28.45   ← P95 延迟
    99th percentile:                     52.31   ← P99 延迟
```

优化前后对比这些核心指标：TPS/QPS、平均延迟、P95/P99 延迟、max 延迟。

📖 **知识扩展：MySQL Benchmark 与 Sysbench 对比**

| 工具 | 用途 | 优势 | 劣势 |
|------|------|------|------|
| sysbench | 模拟 OLTP 业务压力 | 标准化、结果可横向对比、灵活 | 测试场景有限 |
| mysqlslap | MySQL 自带 | 无需安装、简单 | 功能弱、结果精度低 |

常规压测以 sysbench 为准，mysqlslap 适合快速验证。

### 「试一试」

```bash
# 安装 sysbench
sysbench --version
# 输出：sysbench 1.0.20（或类似版本，确认安装成功）

# 快速测试（不依赖实际数据，测试单表的简单读写）
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS sbtest;"

# 准备 1 张 1 万行的小表
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=1 \
    --table-size=10000 \
    prepare

# 快速跑 10 秒测试
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=1 \
    --table-size=10000 \
    --time=10 \
    --threads=4 \
    run
# 输出 QPS、TPS、延迟分位数

# 清理
sysbench /usr/share/sysbench/oltp_read_write.lua \
    --mysql-host=127.0.0.1 \
    --mysql-user=root \
    --mysql-password=你的密码 \
    --mysql-db=sbtest \
    --tables=1 \
    cleanup

# 注：正式压测建议使用 16-256 线程，压测时长 2-5 分钟，结果才有参考意义
```

### 「⚠️ 常见坑」

- **坑 1：压测数据和并发设置不合理** — 数据量太小（全在内存里）测不出磁盘瓶颈，并发太小测不出锁争用。正确做法：数据量 ≥ buffer_pool_size，线程数从 16 逐步增加到瓶颈出现。
- **坑 2：直接在线上数据库压测** — 压测产生的负载会直接影响线上用户，而且压测数据会污染业务库。正确做法：在独立的测试环境或离线从库上做压测。
- **坑 3：压测结果不进行多轮一致性验证** — 只跑一轮就得出结论，可能是第一次跑数据刚好没进 buffer pool，第二次跑就快了。正确做法：至少跑 3 轮，预热后取稳定值。

---

## 6. 常见性能问题排查思路

### 「为什么需要它」

> 💡 **为什么需要排查思路？**

出问题时不是在查一本完整的手册，而是有人在微信群里说"数据库卡了"。你需要一个条件反射式的排查流程，能快速从 CPU 高 / I/O 高 / 锁等待三种典型症状中锁定根因。

### 「怎么用」

#### 场景一：CPU 使用率异常高

CPU 高通常意味着 MySQL 在做大量计算——多半是糟糕的 SQL。

**排查四步**：

```sql
-- 1. 查看当前正在执行的查询，找 Time 最长的
SHOW PROCESSLIST;

-- 2. 查看哪些 SQL 占用 CPU 时间最多
SELECT * FROM sys.statement_analysis ORDER BY avg_latency DESC LIMIT 10;

-- 3. 排查是否有大量并发连接
SHOW STATUS LIKE 'Threads_running';

-- 4. 分析具体 SQL：对嫌疑 SQL 跑 EXPLAIN
EXPLAIN SELECT ...;
```

**CPU 高的常见原因和解决**：

| 原因 | 发现方式 | 解决 |
|------|---------|------|
| 全表扫描（缺索引） | EXPLAIN type=ALL | 加索引 |
| 大量排序操作 | EXPLAIN Extra=Using filesort | 优化 ORDER BY 字段索引 |
| 复杂 JOIN | SHOW PROCESSLIST 看到长时间 JOIN 查询 | 拆分或优化 JOIN 顺序 |
| 高并发连接 | Threads_running > CPU 核数 × 2 | 应用层限流 |

#### 场景二：磁盘 I/O 使用率异常高

I/O 高通常是两种可能：内存不够导致大量磁盘读、写入量过大。

**排查步骤**：

```sql
-- 1. 查看 InnoDB 的 I/O 统计
SHOW ENGINE INNODB STATUS\G
-- 关注 "FILE I/O" 段，看 pending reads / writes 的数量
-- 以及 "BUFFER POOL AND MEMORY" 段中 "Pages read" 的频率

-- 2. 查看 buffer pool 命中率
SHOW STATUS LIKE 'Innodb_buffer_pool_read%';
-- 低命中率 → buffer pool 太小

-- 3. 查看磁盘层面的 I/O 负载（在 shell 中）
-- iostat -x 1
-- 关注 %util 和 await，如果 %util 接近 100%，磁盘是瓶颈

-- 4. 检查是否有全表扫描（所有行都需要从磁盘读）
SELECT * FROM sys.schema_tables_with_full_table_scans;
```

**I/O 高的常见原因和解决**：

| 原因 | 发现方式 | 解决 |
|------|---------|------|
| buffer pool 太小 | 命中率 < 95% | 增大 innodb_buffer_pool_size |
| 大量全表扫描 | EXPLAIN type=ALL | 加索引 |
| redo log 太小频繁刷盘 | SHOW ENGINE INNODB STATUS 中大量 checkpoint | 增大 innodb_log_file_size |
| 磁盘是 HDD | 使用 `cat /sys/block/sda/queue/rotational` 确认为 1 | 换 SSD |

#### 场景三：锁等待

锁等待表现为连接迟迟不返回，事务卡住。

**排查步骤**：

```sql
-- MySQL 8.0 用 performance_schema 查看锁等待
SELECT
    r.trx_id AS waiting_trx_id,
    r.trx_mysql_thread_id AS waiting_thread,
    r.trx_query AS waiting_query,
    b.trx_id AS blocking_trx_id,
    b.trx_mysql_thread_id AS blocking_thread,
    b.trx_query AS blocking_query
FROM information_schema.innodb_lock_waits w
JOIN information_schema.innodb_trx b
    ON b.trx_id = w.blocking_trx_id
JOIN information_schema.innodb_trx r
    ON r.trx_id = w.requesting_trx_id;

-- 查看当前活跃的所有事务（按持续时间排序）
SELECT trx_id, trx_state, trx_started, trx_mysql_thread_id, trx_query,
       TIMESTAMPDIFF(SECOND, trx_started, NOW()) AS duration_sec
FROM information_schema.innodb_trx
ORDER BY trx_started;
```

**MySQL 5.7 备选方式**：

```sql
-- 查看 InnoDB 整体状态，找 "LATEST DETECTED DEADLOCK" 段
SHOW ENGINE INNODB STATUS\G

-- 查看元数据锁（MDL）等待（DDL 操作导致）
SELECT * FROM performance_schema.metadata_locks
WHERE OBJECT_TYPE = 'TABLE' AND LOCK_STATUS = 'PENDING';
```

**排查锁等待的命令快捷参考**：

```sql
-- MySQL 8.0 用 sys 库查看当前锁等待
SELECT * FROM sys.innodb_lock_waits;

-- 显示最长的未提交事务
SELECT * FROM information_schema.innodb_trx
ORDER BY trx_started LIMIT 10;
```

**锁等待的常见原因和解决**：

| 原因 | 发现方式 | 解决 |
|------|---------|------|
| 长事务未提交 | innodb_trx 中某事务运行了几百秒 | 杀掉该连接的查询或回滚事务 |
| DDL 操作阻塞了全表访问 | 观察到 MDL（metadata lock）等待 | 使用 pt-online-schema-change 在线 DDL |
| 死锁 | SHOW ENGINE INNODB STATUS 中有 "LATEST DETECTED DEADLOCK" | 调整事务中加锁顺序 |
| 行锁竞争严重 | 大量请求等待同一行 | 减少热点行，或降低隔离级别 |

### 「试一试」

```bash
# 模拟一个长事务并观察锁等待

# 1. 连接 1：开启事务，更新一行但不提交
mysql -u root -p -e "
CREATE TABLE IF NOT EXISTS test_lock (id INT PRIMARY KEY, val INT);
INSERT INTO test_lock VALUES (1, 100) ON DUPLICATE KEY UPDATE val=100;
START TRANSACTION;
UPDATE test_lock SET val = 200 WHERE id = 1;
SELECT SLEEP(60);  -- 阻塞 60 秒模拟长事务
"
# 注意：在实际操作中，应在两个不同的连接中执行以下操作
# 连接 1：START TRANSACTION; UPDATE test_lock SET val = 200 WHERE id = 1;
# （不提交，保持事务打开）

# 2. 连接 2：尝试更新同一行（会被阻塞）
mysql -u root -p -e "
UPDATE test_lock SET val = 300 WHERE id = 1;
"  # 这条语句会等待连接 1 释放锁

# 3. 连接 3：排查锁等待
mysql -u root -p -e "
SELECT * FROM sys.innodb_lock_waits\G
"  # 输出：显示 waiting_query 和 blocking_query 以及对应线程 ID

# 4. 杀掉阻塞的查询
mysql -u root -p -e "KILL <blocking_thread_id>;"
```

### 「⚠️ 常见坑」

- **坑 1：CPU 高直接重启数据库** — 这只是暂时解决，没有找到根因，等业务高峰一到又会卡。正确做法：用 SHOW PROCESSLIST + EXPLAIN 找到慢查询并优化。
- **坑 2：排查锁等待时不找"阻塞源头"，只杀"被阻塞的"** — 被杀掉的连接很快又被新的请求阻塞，问题没解决。正确做法：找到 `blocking_trx_id` 对应的连接（始作俑者），评估是否能安全杀掉或回滚。
- **坑 3：看到 I/O 高就换 SSD** — 换了 SSD 还是高，因为根本原因是 SQL 全表扫描，SSD 只是让扫描跑得更快但不会消除扫描。正确做法：先查 buffer pool 命中率和慢查询，从 SQL 层切断 I/O 来源。

---

## ✅ 你已经学会了什么

- [ ] 我理解 MySQL 性能优化的三个层面（SQL 层 / 配置层 / 硬件 OS 层）以及"先 SQL 再配置"的优化顺序
- [ ] 我理解性能优化的黄金法则：先定位再动手，优化前后必须量化对比
- [ ] 我知道 innodb_buffer_pool_size 是 InnoDB 最重要的参数，知道如何计算合理值
- [ ] 我理解 innodb_flush_log_at_trx_commit 三种值的区别（1/2/0）及安全性和性能的权衡
- [ ] 我知道"双 1 配置"（flush=1, sync_binlog=1）的含义和适用场景
- [ ] 我能用 SHOW PROCESSLIST 排查当前连接和长查询
- [ ] 我能用慢查询日志 + pt-query-digest 定位最耗时的 SQL
- [ ] 我掌握 EXPLAIN 各字段（type / rows / Extra / key）的含义，能量目标判断是否全表扫描
- [ ] 我知道 5 种索引失效的常见情况并会避免
- [ ] 我理解 W 问题的本J质——使用 IN/N 查询替代循环查询
- [ ] 我知道 N+1 问题无法解决的性能差本质上是在浪费数据库的 CPU 和 I/O——每次单独查询的实际代价是一整个 TCP 建连和数据库获取操作的重复
- [ ] 我知道生产环境 MySQL 必须用 SSD，swappiness 要设为 1
- [ ] 我能用 sysbench 完成 OLTP 压测（prepare → warmup → run → cleanup）
- [ ] 我能读懂 sysbench 压测报告（QPS / TPS / P95 / P99 延迟）
- [ ] 我有 CPU 高、I/O 高、锁等待三种场景的标准化排查思路
- [ ] 我能通过 innodb_lock_waits 和 information_schema.innodb_trx 定位锁等待的阻塞源

## 📚 延伸阅读

- 官方性能优化文档：搜索 "MySQL Performance Tuning Best Practices"
- InnoDB 架构深入：搜索 "MySQL InnoDB Architecture Buffer Pool"
- 慢查询分析工具：搜索 "pt-query-digest 使用指南"
- 操作系统调优：搜索 "Linux MySQL Kernel Tuning"
- 监控工具推荐：搜索 "PMM (Percona Monitoring and Management)" 和 "MySQL Exporter + Prometheus"
- 云上定位手段：搜索 "RDS 性能洞察" 和 "CloudDBA"
