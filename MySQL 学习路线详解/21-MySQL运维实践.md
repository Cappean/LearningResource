# MySQL 运维实践（Operation & Maintenance）

> 📌 **适用版本**：MySQL 5.7+ / 8.0+（本文说明以 MySQL 8.0 为准，部分命令在 5.7 中有差异时会特别注明）
> 📖 **前置要求**：需已掌握 MySQL 核心功能（SQL 查询、索引、事务、备份与恢复等基本概念）。若无，建议先学习 MySQL 基础与进阶篇章。

---

## 1. 日常巡检清单（Daily Inspection Checklist）

### 1.1 为什么需要日常巡检

> 💡 **为什么需要日常巡检？**

数据库不是装上就可以不管的。慢查询会悄无声息地拖垮系统性能，磁盘空间用完会导致数据库直接宕机无法写入，连接数耗尽则让所有新请求报错。这些问题都有一个共同特点：**出问题之前有征兆，但没人看就没人知道**。日常巡检就是定期检查这些关键指标，在问题还小时就发现并处理，避免半夜被报警电话吵醒。

### 1.2 怎么用 —— 核心巡检项

#### 慢查询（Slow Query）

```sql
-- 查看慢查询日志是否开启
SHOW VARIABLES LIKE 'slow_query_log%';

-- 查看慢查询阈值（单位：秒，默认 10 秒太久，生产建议设为 1 秒）
SHOW VARIABLES LIKE 'long_query_time';

-- 查看当前慢查询数量
SHOW GLOBAL STATUS LIKE 'Slow_queries';

-- 开启慢查询日志（运行时设置，重启失效；永久生效需改 my.cnf）
SET GLOBAL slow_query_log = ON;
SET GLOBAL long_query_time = 1;
```

#### 错误日志（Error Log）

```sql
-- 查看错误日志位置
SHOW VARIABLES LIKE 'log_error';

-- 常用命令（在操作系统终端执行，非 SQL）
-- 查看最近 50 条错误（Linux）
-- tail -n 50 /var/log/mysql/error.log

-- 查看包含 "ERROR" 的行
-- grep "ERROR" /var/log/mysql/error.log
```

#### 连接数与线程状态

```sql
-- 查看当前连接数和最大允许连接数
SHOW GLOBAL STATUS LIKE 'Threads_connected';
SHOW VARIABLES LIKE 'max_connections';

-- 计算连接使用率（如果超过 80% 需要关注）
-- 使用率 = Threads_connected / max_connections

-- 查看当前所有连接的状态
SHOW PROCESSLIST;

-- 杀掉某个连接（慎用）
-- KILL 连接ID;
```

#### 磁盘空间

```sql
-- 查看数据文件总大小（在操作系统终端执行）
-- du -sh /var/lib/mysql/

-- 在 MySQL 内查看各数据库大小
SELECT
    table_schema AS '数据库',
    ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS '大小(MB)'
FROM information_schema.tables
GROUP BY table_schema
ORDER BY SUM(data_length + index_length) DESC;
```

#### Buffer Pool 命中率（InnoDB 核心性能指标）

```sql
-- Buffer Pool 读命中率 = 1 - (从磁盘读取的页数 / 总读取页数)
-- 生产环境应 > 99%
SELECT
    ROUND(
        (1 - SUM(GLOBAL_STATUS.value) / 
         (SELECT SUM(value) FROM performance_schema.global_status WHERE variable_name = 'Innodb_buffer_pool_reads' +
          SELECT SUM(value) FROM performance_schema.global_status WHERE variable_name = 'Innodb_buffer_pool_read_requests')
        ) * 100, 2
    ) AS 'Buffer_Pool_Hit_Rate_%'
FROM performance_schema.global_status
WHERE variable_name = 'Innodb_buffer_pool_reads';
```

> ⚠️ 以上 SQL 仅为示意，实际生产中通常用监控系统（Prometheus + Grafana、Zabbix 等）自动采集这些指标。

### 1.3 常见坑

- **坑 1：慢查询阈值设为 0** — `long_query_time = 0` 会记录所有查询，日志文件迅速膨胀到几十 GB，拖垮磁盘 IO。生产环境一般设为 1~2 秒。
- **坑 2：只看连接数不看连接状态** — 连接数 100 不一定有问题（可能都是 Sleep），连接数 10 但全部在执行慢查询反而是大问题。要结合 `SHOW PROCESSLIST` 的状态（Sending data / Locked）判断。
- **坑 3：Buffer Pool 命中率 100%** — 命中率持续 100% 不一定好。有可能是内存配置过大，或者很久没有新数据写入，导致命中率虚高。关键要看趋势而非绝对值。

---

## 2. 备份与恢复流程（Backup & Recovery）

### 2.1 为什么需要备份

> 💡 **为什么需要备份？**

硬盘会坏、运维会误删、程序会有 Bug 导致数据损坏——备份是你最后的防线。没有备份的数据库，一旦出问题就是事故；有备份且能快速恢复，最多算一个事件。

### 2.2 备份方案对比

> 📖 **知识扩展**

| 方案 | 类型 | 优点 | 缺点 | 适用场景 |
|------|------|------|------|----------|
| mysqldump | 逻辑备份 | 简单易用，跨版本兼容好 | 大数据库速度慢，备份期间锁表 | 小库、开发环境 |
| XtraBackup | 物理热备份 | 不锁表，速度快，支持增量备份 | 安装配置稍复杂 | 中大库、生产环境 |
| 快照备份 | 存储层快照 | 极快，几乎无性能影响 | 需要存储支持（如 LVM、云盘） | 云环境、虚拟化环境 |

### 2.3 mysqldump 使用

```bash
# 全量备份单个数据库（在操作系统终端执行）
mysqldump -u root -p 数据库名 > backup.sql

# 全量备份所有数据库
mysqldump -u root -p --all-databases > all_backup.sql

# 只备份表结构（不备份数据）
mysqldump -u root -p --no-data 数据库名 > schema.sql

# 只备份数据（不含建表语句）
mysqldump -u root -p --no-create-info 数据库名 > data.sql

# 备份时加上 GTID 信息（主从恢复必备）
mysqldump -u root -p --single-transaction --master-data=2 \
  --databases 数据库名 > backup.sql
```

```bash
# 恢复（在操作系统终端执行）
mysql -u root -p 数据库名 < backup.sql
```

### 2.4 试一试

```bash
# 创建测试数据库与表
mysql -u root -p -e "
CREATE DATABASE IF NOT EXISTS test_backup;
USE test_backup;
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50)
);
INSERT INTO users VALUES (1,'张三'),(2,'李四');
"

# 备份
mysqldump -u root -p test_backup > test_backup.sql

# 模拟灾难：删除表
mysql -u root -p -e "DROP TABLE test_backup.users;"

# 恢复
mysql -u root -p test_backup < test_backup.sql

# 验证数据已恢复
mysql -u root -p -e "SELECT * FROM test_backup.users;"
```

### 2.5 常见坑

- **坑 1：mysqldump 不加 --single-transaction** — 在 InnoDB 表上备份时，如果不加此参数，备份期间其他连接的写操作可能被阻塞。正确做法是对 InnoDB 表始终加 `--single-transaction`。
- **坑 2：备份文件未做异地存储** — 备份文件和数据库放在同一台机器上，磁盘一坏全都没了。备份文件至少要在不同物理机器/云存储上保留一份。
- **坑 3：只备份不验证** — 备份文件可能因磁盘错误、网络中断等原因损坏。定期在测试环境做一次完整的恢复演练，确保备份真正可用。

---

## 3. 主从复制监控与故障切换（Replication Monitor & Failover）

### 3.1 主从复制的意义

主从复制将一台 MySQL 服务器的数据实时同步到一台或多台从库，主要目的有三：**读写分离**（主库写、从库读，分摊压力）、**数据冗余**（一份数据多份副本，防止单机数据丢失）、**高可用基础**（主库故障时切换到从库继续服务）。

### 3.2 主从状态监控

```sql
-- 在从库上执行：查看复制状态
SHOW SLAVE STATUS\G

-- 重点关注以下字段：
-- Slave_IO_Running：必须为 Yes（IO 线程从主库拉取 binlog）
-- Slave_SQL_Running：必须为 Yes（SQL 线程在从库回放 binlog）
-- Seconds_Behind_Master：主从延迟（秒），越小越好，理想值 0~2
-- Last_IO_Error / Last_SQL_Error：最近的错误信息（用于排错）
```

### 3.3 日常监控要点

- **IO/SQL 线程状态**：任一为 No 说明复制中断，立即排查
- **主从延迟**：Seconds_Behind_Master 持续增长说明从库处理速度跟不上，可能因从库性能不足或有大事务
- **GTID 一致性**：基于 GTID 的复制可通过对比 GTID 集合判断数据一致性

### 3.4 故障切换流程

```sql
-- 场景：主库宕机，需要把一个从库提升为新主库

-- 1) 在目标从库上停止复制
STOP SLAVE;
RESET SLAVE ALL;

-- 2) 确保该从库的 relay log 已全部回放
SHOW SLAVE STATUS;  -- 确认 Slave_SQL_Running_State 无残留

-- 3) 启用 binlog（如果该从库之前没开启）
--    my.cnf 中添加：log_bin = mysql-bin

-- 4) 重新配置其他从库指向新主库
-- CHANGE MASTER TO MASTER_HOST='新主库IP', MASTER_AUTO_POSITION=1;
-- START SLAVE;
```

### 3.5 常见坑

- **坑 1：Seconds_Behind_Master 为 NULL** — 表示复制没有在运行（IO 或 SQL 线程已停止），而不是延迟为 0。新手常误判。
- **坑 2：故障切换后数据不一致** — 如果主库宕机前还有未同步到从库的事务，直接切换会导致数据丢失。生产环境使用半同步复制或 MGR（MySQL Group Replication）减少这种风险。
- **坑 3：从库写入脏数据** — 从库设了 read_only=ON 但没设 super_read_only=ON，有 SUPER 权限的用户仍可写入。务必同时设置 `SET GLOBAL super_read_only = ON`。

---

## 4. 账号与权限审计（Account & Privilege Audit）

### 4.1 为什么需要权限审计

> 💡 **为什么需要权限审计？**

数据库账号管理松散是安全事件的高发源头——个别员工离职后账号未回收、某个应用的账号权限过大能删全库，都是常见的定时炸弹。定期审计让不该存在的账号被清理，不该拥有的权限被收回。

### 4.2 怎么用

```sql
-- 查看所有账号
SELECT user, host FROM mysql.user;

-- 查看某账号的所有权限
SHOW GRANTS FOR '用户名'@'主机';

-- 查看某库的所有授权（精确到库级别）
SELECT * FROM mysql.db WHERE db = '数据库名';

-- 回收权限
REVOKE SELECT, INSERT ON 数据库名.* FROM '用户名'@'主机';

-- 删除账号
DROP USER '用户名'@'主机';
```

### 4.3 审计检查清单

定期检查以下项目：

- [ ] 是否存在无密码的账号
- [ ] 是否存在 `%` 通配符主机的账号（允许从任意 IP 连接）
- [ ] 是否存在非 root 但拥有 ALL PRIVILEGES 的账号
- [ ] 是否有不活跃的旧账号（前同事、废弃的应用账号）
- [ ] 应用账号是否有不必要的 DDL/DROP 权限
- [ ] 是否使用了 `*.*`（全局权限）而非精确到具体数据库

### 4.4 常见坑

- **坑 1：以为 DROP USER 就能删除干净** — 某些情况下 MySQL 中仍残留该用户在 mysql.db 等权限表中的记录。建议删除后用 `SELECT * FROM mysql.db WHERE user = '旧用户'` 二次确认。
- **坑 2：用 GRANT ALL ON *.* 偷懒** — 为图方便给应用账号全局所有权限，一旦应用被 SQL 注入就是灾难。按最小权限原则，精确到具体数据库和具体操作。

---

## 5. 日志清理与归档（Log Cleanup & Archive）

### 5.1 为什么需要管理日志

MySQL 会产生多种日志：错误日志、慢查询日志、通用查询日志、二进制日志（binlog）。这些日志会持续增长，如果不加以管理，迟早把磁盘塞满。

### 5.2 各类日志的处理策略

#### 二进制日志（Binlog）—— 最重要

Binlog 用于主从复制和时间点恢复（PITR），不能随便删除。

```sql
-- 查看当前 binlog 文件列表
SHOW BINARY LOGS;

-- 删除指定文件之前的所有 binlog（慎用：确认从库已同步且不需要时间点恢复）
PURGE BINARY LOGS TO 'mysql-bin.000100';

-- 保留 7 天内的 binlog（写入 my.cnf 永久设置）
-- expire_logs_days = 7
```

#### 错误日志

```bash
# 日志轮转（Linux 环境，在操作系统终端执行）
mv /var/log/mysql/error.log /var/log/mysql/error.log.$(date +%Y%m%d)
mysqladmin -u root -p flush-logs  # 刷新日志，生成新文件
```

#### 慢查询日志

```bash
# 定期归档（Linux 环境，在操作系统终端执行）
# 配合 logrotate 配置：
# /var/log/mysql/slow.log {
#     daily
#     rotate 30
#     compress
#     missingok
#     notifempty
#     postrotate
#         mysqladmin -u root -p flush-logs
#     endscript
# }
```

### 5.3 常见坑

- **坑 1：直接 rm 删除 binlog 文件** — 不能在操作系统中直接删除 binlog 文件，MySQL 内部的 binlog 索引文件不会同步更新，会导致复制异常。必须用 `PURGE BINARY LOGS` 命令。
- **坑 2：PURGE 之前未确认从库同步状态** — 主库删了 binlog，从库却还没同步，结果从库需要这个文件时发现没了，复制直接断掉。Purge 前先在从库执行 `SHOW SLAVE STATUS` 确认无延迟。

---

## 6. 版本升级方案（Version Upgrade）

### 6.1 为什么版本升级需要谨慎

MySQL 大版本升级（如 5.7 → 8.0）可能带来大量变化：SQL 语法兼容性、系统变量默认值改动、废弃功能移除等。直接原地升级可能导致应用报错甚至服务中断。

### 6.2 两种升级方案对比

#### 方案 A：原地升级（In-Place Upgrade）

**步骤：**

1. 全量备份当前数据库（无论如何先备份）
2. 停止 MySQL 服务
3. 安装新版 MySQL 二进制包
4. 启动 MySQL，自动执行 mysql_upgrade（升级数据字典）
5. 验证应用是否正常运行

**优点：** 数据无需迁移，操作简单
**缺点：** 如果升级失败，回滚需要从备份恢复（停机时间长）
**适用场景：** 有窗口期的小型实例、测试环境

#### 方案 B：逻辑备份还原（Logical Backup & Restore）

**步骤：**

1. 用 mysqldump 导出旧版本数据
2. 安装新版 MySQL（新端口/新机器）
3. 导入数据到新实例
4. 在新实例上运行 mysql_upgrade
5. 验证数据完整性后切换应用连接

**优点：** 升级失败可回退到旧实例（零风险），升级与业务可并行
**缺点：** 大数据库导入耗时长，切换瞬间需要短暂停服
**适用场景：** 对可用性要求高的大中型实例

### 6.3 升级前检查清单

- [ ] 完成一次全量备份并验证可用
- [ ] 阅读目标版本的 Release Notes，了解 Breaking Changes
- [ ] 在测试环境完成升级演练
- [ ] 检查应用使用的 SQL 语法与新版本兼容性（如 8.0 中 `GROUP BY` 更严格）
- [ ] 确认升级方案的回滚计划，预估回滚耗时
- [ ] 安排业务低峰期执行，并提前通知相关人员

### 6.4 常见坑

- **坑 1：跨多个大版本直接升级** — MySQL 不支持从 5.6 直接升级到 8.0，必须先升级到 5.7 再到 8.0。升级前查官方文档确认支持的升级路径。
- **坑 2：升级后字符集和排序规则变化** — MySQL 8.0 默认字符集改为 utf8mb4，排序规则改为 utf8mb4_0900_ai_ci。如果应用依赖旧的 utf8_general_ci 行为，可能出现排序结果不一致。
- **坑 3：忘记检查废弃功能** — MySQL 8.0 废弃了 query cache、`PASSWORD()` 函数等，如果应用中使用了这些功能，升级后会直接报错。

---

## 7. 运维自动化（Ops Automation）

### 7.1 为什么需要自动化

> 💡 **为什么需要自动化？**

当你有 1 台 MySQL 时，手工敲命令没问题。当你有 10 台、50 台时，手工操作不仅效率低，还容易因疏忽而犯错（比如备份脚本漏了一台）。运维自动化的核心原则是：**凡是重复的、需要标准化执行的操作，都应该自动化。** 人工只做决策和异常处理。

### 7.2 自动化工具选型

> 📖 **知识扩展**

| 工具 | 定位 | 适用场景 |
|------|------|----------|
| Ansible | 配置管理 + 任务编排 | MySQL 集群批量部署、配置统一管理、定时巡检 |
| 自写 Shell 脚本 + Cron | 轻量级定时任务 | 每日备份、日志清理、简单健康检查 |
| Prometheus + Grafana | 监控可视化 | 指标采集、告警规则、可视化仪表盘 |
| Orchestrator | 主从拓扑管理 | 自动故障检测、主从切换编排 |

### 7.3 脚本化运维示例

#### 每日巡检脚本（简化版，Linux 环境）

```bash
#!/bin/bash
# daily_check.sh - MySQL 每日巡检脚本

MYSQL_USER="monitor"
MYSQL_PASS="your_password"
HOST="127.0.0.1"
ALERT_EMAIL="dba@example.com"

REPORT="/tmp/mysql_daily_check_$(date +%Y%m%d).log"

echo "=== MySQL 每日巡检报告 $(date) ===" > $REPORT

# 1) 连接数检查
MAX_CONN=$(mysql -u$MYSQL_USER -p$MYSQL_PASS -h$HOST -e "SHOW VARIABLES LIKE 'max_connections'" | tail -1 | awk '{print $2}')
CURR_CONN=$(mysql -u$MYSQL_USER -p$MYSQL_PASS -h$HOST -e "SHOW GLOBAL STATUS LIKE 'Threads_connected'" | tail -1 | awk '{print $2}')
USAGE=$(echo "scale=1; $CURR_CONN / $MAX_CONN * 100" | bc)
echo "连接使用率: ${USAGE}% (${CURR_CONN}/${MAX_CONN})" >> $REPORT
if [ $(echo "$USAGE > 80" | bc) -eq 1 ]; then
    echo "⚠️  告警：连接使用率超过 80%！" >> $REPORT
fi

# 2) 慢查询检查
SLOW_COUNT=$(mysql -u$MYSQL_USER -p$MYSQL_PASS -h$HOST -e "SHOW GLOBAL STATUS LIKE 'Slow_queries'" | tail -1 | awk '{print $2}')
echo "慢查询数: ${SLOW_COUNT}" >> $REPORT

# 3) 主从延迟检查（在从库执行）
SBM=$(mysql -u$MYSQL_USER -p$MYSQL_PASS -h$HOST -e "SHOW SLAVE STATUS\G" 2>/dev/null | grep "Seconds_Behind_Master" | awk '{print $2}')
if [ -n "$SBM" ] && [ "$SBM" != "NULL" ]; then
    echo "主从延迟: ${SBM}s" >> $REPORT
    if [ $SBM -gt 10 ]; then
        echo "⚠️  告警：主从延迟超过 10 秒！" >> $REPORT
    fi
fi

# 4) 发送报告
# mail -s "MySQL 巡检报告" $ALERT_EMAIL < $REPORT
```

#### 配合 Cron 定时执行

```bash
# 每天 8:00 执行（加入 crontab）
# 0 8 * * * /usr/local/scripts/daily_check.sh
```

### 7.4 Ansible 示例

```yaml
# ansible playbook 示例：批量部署 MySQL 监控用户
# 文件名：deploy_monitor_user.yml

- name: 创建 MySQL 监控账号
  hosts: mysql_servers
  tasks:
    - name: 确保监控用户存在
      mysql_user:
        name: monitor
        host: "{{ item }}"
        password: "{{ monitor_password }}"
        priv: "*.*:PROCESS,REPLICATION CLIENT,SELECT"
        state: present
      loop:
        - "127.0.0.1"
        - "{{ ansible_default_ipv4.address }}"
```

### 7.5 常见坑

- **坑 1：脚本中硬编码密码** — 把密码写在 Shell 脚本里，Git 提交后密码全暴露了。使用 `.my.cnf` 配置文件（权限 600）或环境变量来管理密码。
- **坑 2：自动化脚本不做错误处理** — 备份脚本不加错误检查，备份失败了也不报警，直到灾难发生才发现最近一周的备份都是空的。脚本中每个关键操作后都加 `if [ $? -ne 0 ]` 判断。
- **坑 3：Ansible playbook 直接跑在所有线上节点** — 即使剧本是你写的，也可能因为环境差异产生意外。首次部署永远先在 1 台测试机验证，再逐步扩到全部节点。

---

## ✅ 你已经学会了什么

- [ ] 我知道慢查询日志的作用，能配置 long_query_time 和开启慢查询记录
- [ ] 我能通过 Threads_connected 和 max_connections 监控连接使用率
- [ ] 我理解 Buffer Pool 命中率是 InnoDB 的核心性能指标，生产环境应 > 99%
- [ ] 我能用 mysqldump 完成逻辑备份，并知道 --single-transaction 对 InnoDB 表的意义
- [ ] 我了解 XtraBackup 作为物理热备份方案的优势和不锁表特性
- [ ] 我知道备份文件必须做异地存储，并定期做恢复验证
- [ ] 我能用 SHOW SLAVE STATUS 监控主从复制状态（IO/SQL 线程、延迟）
- [ ] 我了解故障切换的基本流程：停复制 → 提升从库 → 重定向其他从库
- [ ] 我知道从库必须同时设置 read_only 和 super_read_only 防止脏数据写入
- [ ] 我了解权限审计的检查清单，能识别风险账号（无密码、% 主机、ALL PRIVILEGES）
- [ ] 我知道清理 binlog 必须用 PURGE BINARY LOGS，不能直接 rm
- [ ] 我了解 MySQL 版本升级的两种方案（原地升级 vs 逻辑备份还原）及其适用场景
- [ ] 我知道跨多个大版本不能直接升级（如 5.6 → 8.0），需要逐个大版本过渡
- [ ] 我理解运维自动化的核心原则：重复的、标准化的操作都应自动化
- [ ] 我能编写简单的 Shell 脚本实现每日巡检，并通过 Cron 定时执行
- [ ] 我知道 Ansible 适合批量部署和配置管理场景
- [ ] 我理解运维脚本中处理密码安全和错误检查的重要性

---

## 📚 延伸阅读

- 想深入了解备份工具：搜索 "XtraBackup 增量备份原理与实践" 或 "mydumper 多线程逻辑备份"
- 想学习主从复制进阶：搜索 "MySQL GTID 复制原理" 和 "半同步复制 vs 异步复制"
- 想搭建高可用架构：搜索 "MySQL MGR (Group Replication) 部署" 和 "Orchestrator 自动故障转移"
- 想加强监控体系：搜索 "Prometheus mysqld_exporter + Grafana 监控 MySQL" 或 "PMM (Percona Monitoring and Management)"
- 实战方向：在新安装的 MySQL 实例上，编写完整的每日巡检脚本并在 Cron 中部署运行
