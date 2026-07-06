# MySQL 高可用架构（MySQL High Availability Architecture）

> 📌 **适用版本**：MySQL 5.7 ~ 8.0+，MHA 0.58+，Keepalived 2.x
> 📖 **前置要求**：建议先阅读 MySQL 主从复制（Master-Slave Replication）相关内容，理解 binlog、relay log、GTID 等基础概念

---

## 1. 高可用概述（What is High Availability）

### 「为什么需要它」

> 💡 **为什么需要高可用？**

你的 MySQL 数据库承载着公司核心业务——订单、用户、支付。凌晨 3 点，运维报警：主库宕机了，所有写入全部中断。你从睡梦中惊醒，手忙脚乱地登录服务器，手动把一台从库提升为主库，改应用配置，重启服务……整个过程花了 30 分钟，期间用户看到 "系统繁忙" 或 "下单失败"。

这就是没有高可用架构的代价。**高可用（High Availability，HA）** 解决的核心问题只有一个：**当主库故障时，系统能在最短时间内自动恢复服务，不需要人工干预。**

MySQL 单点故障（Single Point of Failure，SPOF）是所有线上系统的头号敌人。高可用不是"保证永远不挂"（这不可能），而是"挂了之后能自动恢复，且用户几乎无感知"。

### 「怎么用」

衡量高可用的两个关键指标：

| 指标 | 全称 | 含义 | 目标 |
|------|------|------|------|
| **RTO** | Recovery Time Objective（恢复时间目标） | 故障后多长时间恢复服务 | 越小越好，通常目标是 < 30 秒 |
| **RPO** | Recovery Point Objective（恢复点目标） | 故障后最多丢失多少数据 | 越小越好，通常目标是 0（不丢数据） |

MySQL 高可用方案的演进路线：

```
时间线 ──────────────────────────────────────────→

早期：主从 + 手动切换
    ↓ RTO：30分钟，RPO：可能丢数据

中级：MHA（Master High Availability Manager）
    ↓ RTO：10~30秒，RPO：接近 0

进阶：Keepalived + 双主（VIP 漂移）
    ↓ RTO：3~10秒，RPO：0（但有一致性风险）

现代：Group Replication / InnoDB Cluster
    ↓ RTO：秒级，RPO：0（Paxos 协议保证强一致）

云时代：云厂商托管方案（RDS/Aurora/ PolarDB）
    ↓ RTO/RPO：由云厂商 SLA 保障
```

**核心选型思路：**

```
简单好用 ←────────────────────────→ 复杂度高
                                        │
Keepalived+双主                      InnoDB Cluster
MHA                                 Group Replication
     ↑                                    ↑
  中小规模                            大规模/云原生
  (几台服务器)                       (几十上百节点)
```

### 「试一试」

以一个典型的线上事故时间线说明高可用的价值：

```
【没有 HA 的情况】
01:00:00  主库宕机（硬件故障）
01:00:05  监控报警响起，运维被电话叫醒
01:02:00  运维登录服务器确认主库已死
01:05:00  手动选择一台从库，执行 STOP SLAVE; RESET SLAVE ALL;
01:08:00  修改应用配置指向新主库
01:10:00  重启应用，验证读写正常
01:13:00  通知其他从库 CHANGE MASTER TO 指向新主库
         ——从宕机到恢复共 13 分钟，RTO ≈ 13 分钟

【有 HA 的情况】
01:00:00  主库宕机
01:00:03  HA 组件检测到心跳超时
01:00:05  HA 组件自动执行故障转移：
            ① 选择最同步的从库
            ② 补全差异 relay log（如有）
            ③ 提升为新主库
            ④ 剩余从库自动切到新主库
            ⑤ VIP/IP 漂移到新主库
01:00:15  服务恢复正常
         ——从宕机到恢复共 15 秒，RTO ≈ 15 秒，全程无人干预
```

### 「⚠️ 常见坑」

- **坑 1：认为"有从库"就等于"高可用"** — 主从复制只是数据冗余，不是高可用。主库挂了，从库上的数据是安全的，但如果没有人（或工具）把从库提升为主库、修改应用指向，系统仍然不可用。从库 + 自动故障转移机制 = 高可用。
- **坑 2：迷信高可用架构能解决所有问题** — 高可用只解决"机器或 MySQL 进程挂了"的问题。如果是 SQL 写得烂导致的性能衰退、业务 bug 导致的脏数据、或网络分区导致的数据不一致，高可用架构无能为力。
- **坑 3：只关注切换速度而忽略数据一致性** — 主库故障时可能还有部分 binlog 没同步到从库。如果 HA 工具仓促切换，那些未同步的数据就丢了（RPO > 0）。选择 HA 方案时必须在 RTO 和 RPO 之间做权衡——你愿意接受最多丢多少数据？

---

## 2. 故障转移（Failover）

### 「为什么需要它」

> 💡 **为什么需要自动故障转移？**

手动切换主库不仅慢（影响 RTO），还容易出错。夜深人静的凌晨，运维半梦半醒之间，选错从库、漏补 relay log、忘记修改其他从库的指向……这类人为失误在紧急情况下非常常见。自动故障转移（Failover）让程序来做这些判断和操作，速度快、步骤全、不会漏操作。

### 「怎么用」

一个完整的故障转移流程包含以下步骤：

```
① 检测（Detection）
   HA 组件定期对主库发送心跳检测（如每 1~3 秒一次）
   连续 N 次心跳超时 → 判定主库故障

② 选主（Election）
   在多个从库中选择一个最佳候选
   选主策略：
     - 优先选数据最新（Relay Log 位点最靠前）的从库
     - 优先选延迟最小（Seconds_Behind_Master 最小）的从库
     - 优先选配置更好（硬件规格高）的从库

③ 补齐（Catch-up）
   如果候选从库还有未应用的 relay log，先应用完毕
   如果主库还活着（只是响应慢），尝试把剩余 binlog 拉过来（差异补全）

④ 提升（Promotion）
   候选从库停止复制，重置为独立的主库
   执行 STOP SLAVE; RESET SLAVE ALL;（清空从库身份）
   设置 read_only = OFF（允许写入）

⑤ 重定向（Redirect）
   修改其他从库：CHANGE MASTER TO 指向新主库
   VIP/IP 漂移到新主库（应用无需改配置）

⑥ 通知（Notification）
   发送告警通知运维人员
   可能需要修复原主库后将其重新加入集群（作为新从库）
```

**故障转移的三个关键设计问题：**

| 问题 | 说明 | 解决思路 |
|------|------|----------|
| **脑裂（Split-Brain）** | 网络分区导致两个节点都认为自己是主库，同时接受写入 | 需要法定人数（Quorum）机制，只有获得多数投票的才能成为主 |
| **数据差异** | 切换时原主库还有未同步的 binlog | 半同步复制 + 差异补全（MHA 的核心价值） |
| **切换判据** | 怎么判断主库是真的挂了而不是暂时慢？ | 连续多次心跳超时 + 多次重试，避免"假阳性" |

### 「试一试」

模拟一个简化的故障转移决策流程：

```
【故障转移决策流程——伪代码逻辑】

while True:
    for each 主库:
        发送心跳 SELECT 1;

    if 连续3次心跳超时:
        print("主库疑似故障，开始诊断...")

        # 尝试从其他节点访问主库（排除自身网络问题）
        if 仲裁节点 也能 ping 通主库:
            continue  # 可能只是本地网络问题，不切换

        # 确认主库真的挂了
        print("主库确认故障，启动故障转移")

        # 选择最佳从库
        best_slave = max(从库列表, key=lambda s: (
            s.relay_log_position,   # 第一优先级：数据最新
            -s.replication_lag,      # 第二优先级：延迟最小
        ))

        # 补全差异（如果原主库还能读取）
        if 原主库 还能连接（SSH）:
            把原主库未传输的 binlog 事件拷贝到 best_slave
            best_slave 应用这些差异事件

        # 提升为主库
        best_slave.STOP_SLAVE()
        best_slave.RESET_SLAVE_ALL()
        best_slave.SET read_only = OFF

        # 重定向其他从库
        for each 其他从库:
            other_slave.CHANGE_MASTER_TO(new_master=best_slave)
            other_slave.START_SLAVE()

        # VIP 漂移
        将 VIP 从原主库解绑，绑定到 best_slave

        # 通知
        send_alert("故障转移完成，新主库：" + best_slave.host)

        break
```

### 「⚠️ 常见坑」

- **坑 1：网络抖动导致误切换（False Positive）** — HA 组件和主库之间的网络短暂不通（比如交换机抖动 2 秒），HA 组件以为主库挂了，执行了切换。此时原主库其实还在正常运行，两个节点都可能接受写入——这就是脑裂。解决方案：A）增加心跳超时的重试次数和间隔；B）引入第三方仲裁节点（避免两个节点同时看不到对方）；C）切换前尝试通过 SSH 或备用网口连接原主库确认。
- **坑 2：切换过程中没有考虑应用连接池的刷新** — 故障转移完成后，某些应用连接池中可能还缓存在旧的数据库连接，仍然向已经变成从库的原主库写入（如果没设置 read_only 的话）。解决方案：切换完成后让原主库变为只读（read_only=ON），应用连接池配置连接验证机制。
- **坑 3：半同步复制退化后没有告警** — 配置了半同步复制（等待至少一个从库确认后再提交），但当从库全部挂掉或网络超时时，MySQL 自动退化为异步复制，此时 RPO > 0。必须监控半同步状态，退化时立即告警。

### 进阶说明

故障转移不是孤立的动作，还要考虑**故障恢复后的回切**：
- 原主库修复后，是作为新主库的从库加入（简单），还是执行一次回切把它再变回主库（复杂且有风险）？
- 大多数生产实践选择前者：修复后作为从库加入，保持现主库不变。回切只在计划内的主从切换时执行。

---

## 3. MHA 架构（Master High Availability）

### 「为什么需要它」

> 💡 **为什么选择 MHA？**

前面说到了故障转移的原理，但原理归原理，工程上需要一套成熟的工具来落地。MHA（Master High Availability）就是 MySQL 生态中最经典的高可用解决方案之一——它由日本 DeNA 公司开发，专注做好一件事：当 MySQL 主库故障时，自动完成故障转移，且**尽最大可能保证数据不丢失**。

MHA 的核心竞争力在于"差异补全"——即使主库突然断电完全不可访问，MHA 也能通过网络中继或 SSH 从主库服务器上抢救未同步的 binlog，填充到候选从库中后再提升，做到 RPO → 0。

### 「怎么用」

MHA 的架构由两个组件组成：

```
┌──────────────────────────────────────────┐
│              MHA Manager（管理节点）        │
│  - 监控主库心跳                            │
│  - 决策故障转移                            │
│  - 协调切换流程                            │
│  - 独立服务器部署（轻量级 Perl 脚本）       │
└──────┬──┬──┬───────────────────────────────┘
       │  │  │  SSH 免密登录
       ↓  ↓  ↓
┌──────────┐ ┌──────────┐ ┌──────────┐
│  Master  │ │ Slave 1  │ │ Slave 2  │
│ (主库)   │ │ (候选主)  │ │ (从库)   │
│          │ │          │ │          │
│ MHA Node │ │ MHA Node │ │ MHA Node │ ← 每个节点装 MHA Node
└──────────┘ └──────────┘ └──────────┘
```

| 组件 | 位置 | 作用 |
|------|------|------|
| **MHA Manager** | 独立管理服务器 | 监控主库、决策切换、协调流程 |
| **MHA Node** | 每台 MySQL 服务器 | 执行具体的切换操作、binlog 补全 |

**MHA 的核心切换流程——差异补全机制：**

```
Step 1：MHA Manager 发现主库心跳超时
Step 2：通过 SSH 连接原主库服务器，读取未发送的 binlog 文件
         （即使 MySQL 进程挂了，binlog 文件通常还在磁盘上）
Step 3：从所有从库中选出 relay log 位点最新（数据最新）的那个
Step 4：把从主库抢救出的 binlog 差异事件应用到候选从库
Step 5：候选从库提升为新主库
Step 6：其他从库切换复制源到新主库
Step 7：VIP 漂移到新主库
```

**MHA 的三种切换模式：**

| 模式 | 说明 | 数据丢失 |
|------|------|----------|
| **在线切换（Online Switch）** | 主库还活着，计划内切换 | 0 |
| **故障转移（Failover）** | 主库宕机，SSH 能通（可抢救 binlog） | 0 或极少（取决于 SSH 能否读到 binlog） |
| **硬故障转移（Hard Failover）** | 主库宕机且 SSH 也不通（整机断电） | 可能有少量丢失 |

### 「试一试」

MHA 的典型配置文件与部署检查清单：

```bash
# /etc/mha/app1.cnf — MHA Manager 配置文件示例

[server default]
# 管理节点 SSH 登录 MySQL 服务器的用户名
ssh_user=root

# MySQL 的用户名和密码（MHA 用它来执行切换操作）
user=mha_user
password=mha_password

# 复制用的用户名和密码
repl_user=repl
repl_password=repl_password

# 工作目录（存放 binlog 差异和状态文件）
manager_workdir=/var/log/mha/app1
master_binlog_dir=/var/lib/mysql   # 主库 binlog 存放目录

# 主库故障后是否尝试 SSH 抢救 binlog 差异
ping_interval=3          # 每 3 秒检测一次心跳
ping_type=SELECT         # 用 SELECT 检测（更接近真实查询）

# 切换脚本（自定义 VIP 漂移、告警通知等）
# master_ip_failover_script=/usr/local/bin/master_ip_failover
# report_script=/usr/local/bin/send_report

[server1]
hostname=192.168.1.10
candidate_master=1       # 可以作为候选主库

[server2]
hostname=192.168.1.11
candidate_master=1       # 也可以作为候选主库

[server3]
hostname=192.168.1.12
no_master=1              # 永远不作为主库（可能是低配只读机器）
```

```bash
# MHA 部署验证命令（在 Manager 节点上执行）

# 1. 检查 SSH 免密登录是否正常
masterha_check_ssh --conf=/etc/mha/app1.cnf
# 期望输出：All SSH connection tests passed successfully.

# 2. 检查复制配置是否满足 MHA 要求
masterha_check_repl --conf=/etc/mha/app1.cnf
# 期望输出：MySQL Replication Health is OK.

# 3. 启动 MHA Manager（后台运行，持续监控）
nohup masterha_manager --conf=/etc/mha/app1.cnf \
      --remove_dead_master_conf --ignore_last_failover < /dev/null > /var/log/mha/manager.log 2>&1 &

# 4. 查看 MHA 运行状态
masterha_check_status --conf=/etc/mha/app1.cnf
# 输出示例：app1 (pid:12345) is running(0:PING_OK), master:192.168.1.10
```

### 「⚠️ 常见坑」

- **坑 1：MHA Manager 自身没有高可用** — MHA 能保证 MySQL 高可用，但 Manager 节点本身是单点。如果 Manager 所在的机器挂了，整个 HA 能力就失效了。生产环境应对 MHA Manager 做监控，或将 Manager 部署在高可用虚拟机上。
- **坑 2：SSH 免密和网络连通性依赖** — MHA 的核心差异补全依赖 SSH 连接到原主库。如果 SSH 端口被封、密钥过期、网络隔离，差异补全就失败了（变成硬故障转移，可能丢数据）。务必日常巡检 SSH 连通行。
- **坑 3：一次切换后没有重新部署** — MHA 的故障转移是一次性的。主库切换后，MHA 会自动停止（目的是防止在原主库恢复后错误地再次切换）。切换后需要：A）修复/替换原主库；B）重新配置 MHA 并启动。

### 进阶说明

MHA 虽然经典，但近年已逐渐被更现代的方案（如 Orchestrator、InnoDB Cluster）取代。MHA 原作者已停止维护（最后更新在 2018 年左右），但因其成熟稳定，仍有大量生产环境使用 MySQL 5.7 + MHA 组合。如果你用的是 MySQL 8.0，建议优先考虑 Group Replication 或 InnoDB Cluster。

---

## 4. Group Replication（组复制）

### 「为什么需要它」

> 💡 **为什么需要 Group Replication？**

MHA 的故障转移本质上是"主从模型"的兜底方案——平时有一个主库多个从库，挂了再切换。但 Group Replication 带来了根本性的思路变化：**没有固定的主库**。所有节点平等，写入可以发生在任何一个节点上，通过 Paxos 协议在组内达成一致。这种 "多主" 架构天然没有单点故障，故障切换是节点组自主完成的，不需要外部 Manager。

Group Replication 是 MySQL 官方在 5.7.17 版本引入的插件，也是 InnoDB Cluster 的底层核心技术。它的出现标志着 MySQL 从"单主为中心"正式走向"分布式一致性"。

### 「怎么用」

Group Replication 的核心概念：

```
【传统主从复制：单主单点】
 [Master] ← 全部写入
    │ ↓ binlog
 [Slave1]  [Slave2]  [Slave3]
 问题：Master 挂了需要 MHA 切换

【Group Replication：多主共识组】
 [Node1] ←→ [Node2] ←→ [Node3]
    ↕         ↕         ↕
 任意节点接受写入 → Paxos 共识 → 全组提交
 特点：任一节点挂了，组内自动调整（多数存活即可继续服务）
```

**Group Replication 的两种模式：**

| 模式 | 写入节点 | 适用场景 |
|------|----------|----------|
| **单主模式（Single-Primary）** | 只有一个节点接受写入，其他只读 | 简化冲突处理，兼容传统应用 |
| **多主模式（Multi-Primary）** | 所有节点都能接受写入 | 写入分散到多节点，需处理冲突检测 |

绝大多数生产环境使用单主模式——简单、安全、与现有业务兼容。多主模式需要业务层处理写入冲突，复杂度高。

**Group Replication 的核心技术：Paxos 协议 + 冲突检测**

```
① 客户端发起写入请求到 Node1
② Node1 生成 Write-Set（写入事务的冲突检测集合）
③ Node1 广播事务到组内所有节点
④ 每个节点执行冲突检测（Certification）
⑤ 如果多数节点（Quorum）同意 → 提交事务
⑥ 如果有冲突（比如 Node2 同时修改了同一行） → 回滚
```

**关键术语：**

| 术语 | 含义 |
|------|------|
| **Write-Set** | 事务修改的行的唯一标识集合，用于冲突检测 |
| **Certification** | 冲突检测过程——检查是否有两个并发事务修改了相同行 |
| **Quorum** | 法定人数 = 节点总数 / 2 + 1（用于判断是否达到多数） |
| **Donor** | 新加入节点时，提供全量数据的已有节点 |

### 「试一试」

```sql
-- Group Replication 单主模式的配置示例（my.cnf 关键参数）

-- 所有节点共同的 Group Replication 参数
-- 编辑 /etc/my.cnf：

[mysqld]
# 基础复制配置
server-id=1                           # 每个节点不同（1, 2, 3）
gtid_mode=ON
enforce_gtid_consistency=ON
binlog_checksum=NONE                  # GR 要求关闭 binlog 校验和
log_slave_updates=ON

# Group Replication 配置
plugin-load-add=group_replication.so  # 加载 GR 插件
transaction_write_set_extraction=XXHASH64  # Write-Set 的哈希提取算法

# 组名（所有节点必须相同，用 UUID 表示）
loose-group_replication_group_name="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
loose-group_replication_start_on_boot=OFF  # 不随 MySQL 启动自动加入组
loose-group_replication_local_address="192.168.1.10:33061"  # 本节点内部通信地址
loose-group_replication_group_seeds="192.168.1.10:33061,192.168.1.11:33061,192.168.1.12:33061"
loose-group_replication_bootstrap_group=OFF  # 只有第一个启动的节点设为 ON

# 单主模式
loose-group_replication_single_primary_mode=ON
loose-group_replication_enforce_update_everywhere_checks=OFF
```

```sql
-- 在第一个节点上初始化 Group Replication

-- MySQL 命令行中执行：

-- 1. 创建复制用户
SET SQL_LOG_BIN=0;
CREATE USER 'repl'@'%' IDENTIFIED BY 'repl_password';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
FLUSH PRIVILEGES;
SET SQL_LOG_BIN=1;

-- 2. 配置恢复通道
CHANGE MASTER TO MASTER_USER='repl', MASTER_PASSWORD='repl_password'
    FOR CHANNEL 'group_replication_recovery';

-- 3. 在第一个节点上引导组
SET GLOBAL group_replication_bootstrap_group=ON;
START GROUP_REPLICATION;
SET GLOBAL group_replication_bootstrap_group=OFF;

-- 4. 查看组状态
SELECT * FROM performance_schema.replication_group_members;
-- 输出示例：
-- +---------------------------+--------------------------------------+-------------+-------------+--------------+
-- | CHANNEL_NAME              | MEMBER_ID                            | MEMBER_HOST | MEMBER_PORT | MEMBER_STATE |
-- +---------------------------+--------------------------------------+-------------+-------------+--------------+
-- | group_replication_applier | 3a1b2c3d-....                       | node1       |        3306 | ONLINE       |
-- +---------------------------+--------------------------------------+-------------+-------------+--------------+
```

```sql
-- 在其他节点上加入组

-- 在 node2、node3 上执行：
SET SQL_LOG_BIN=0;
CREATE USER 'repl'@'%' IDENTIFIED BY 'repl_password';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
FLUSH PRIVILEGES;
SET SQL_LOG_BIN=1;

CHANGE MASTER TO MASTER_USER='repl', MASTER_PASSWORD='repl_password'
    FOR CHANNEL 'group_replication_recovery';

START GROUP_REPLICATION;
-- 输出：Query OK, 0 rows affected

-- 再次查看组成员
SELECT * FROM performance_schema.replication_group_members;
-- 输出示例：
-- +---------------------------+--------------------------------------+-------------+-------------+--------------+
-- | CHANNEL_NAME              | MEMBER_ID                            | MEMBER_HOST | MEMBER_PORT | MEMBER_STATE |
-- +---------------------------+--------------------------------------+-------------+-------------+--------------+
-- | group_replication_applier | 3a1b2c3d-....                       | node1       |        3306 | ONLINE       |
-- | group_replication_applier | 4b2c3d4e-....                       | node2       |        3306 | ONLINE       |
-- | group_replication_applier | 5c3d4e5f-....                       | node3       |        3306 | ONLINE       |
-- +---------------------------+--------------------------------------+-------------+-------------+--------------+
-- 三个节点全部 ONLINE → 组正常运行
```

### 「⚠️ 常见坑」

- **坑 1：网络分区导致 Quorum 丢失** — 三节点组中一个节点网络隔离，剩下两个节点仍然满足 Quorum（2/3 > 1/2），组继续工作。但如果再挂一个，只剩一个节点不满足 Quorum，组会拒绝所有写入，变为只读。这就是 GR 的缺陷——奇数节点是强建议，三节点只允许挂一个。
- **坑 2：大事务在 GR 中特别慢** — 每个事务都要广播到全组、进行冲突检测、等待多数确认。一个 `UPDATE ... WHERE ...` 更新 100 万行，在单机上是几秒的事，在 GR 中是灾难——广播 100 万个 Write-Set、全组冲突检测的性能开销极大。GR 适合**小事务高频**的场景，大事务需要拆分或避免。
- **坑 3：网络延迟对性能影响** — GR 要求事务在多数节点确认后才算提交，这意味着每次写入的延迟 >= 最慢节点的网络延迟。如果节点分布在不同的数据中心（跨城），写入延迟会显著增加。GR 最适合同机房或同城双中心部署，不适合跨国跨洲部署。

---

## 5. InnoDB Cluster

### 「为什么需要它」

> 💡 **为什么需要 InnoDB Cluster？**

Group Replication 解决了数据一致性复制和自动故障转移，但单独使用 GR 仍然有痛点：怎么管理集群（添加/删除节点）？怎么处理故障转移后的应用路由？怎么监控集群状态？这些是 GR 本身不提供的，需要借助外部工具。

InnoDB Cluster 就是 MySQL 官方给 GR 包的"全家桶"——把 Group Replication + MySQL Shell（管理工具）+ MySQL Router（应用路由）组合在一起，提供一个完整的、开箱即用的高可用解决方案。你不再需要手动配置每个节点的 GR 参数，不再需要自己写 VIP 漂移脚本——InnoDB Cluster 帮你搞定。

### 「怎么用」

InnoDB Cluster 的三大组件：

```
┌─────────────────────────────────────────────┐
│                应用程序                       │
└──────────┬──────────────────────────────────┘
           │ MySQL 协议
           ↓
┌─────────────────────────────────────────────┐
│           MySQL Router（应用路由层）           │
│  - 自动检测主库位置                           │
│  - 读写分离：写→主库，读→从库                 │
│  - 节点故障时自动切换路由                      │
│  - 对应用透明（应用只连接 Router）            │
└──────┬──────┬──────┬────────────────────────┘
       │      │      │
       ↓      ↓      ↓
┌──────────┐ ┌──────────┐ ┌──────────┐
│  Node 1  │ │  Node 2  │ │  Node 3  │
│  (主库)  │ │  (从库)  │ │  (从库)  │
│ Group Replication (单主模式)          │
└──────────┘ └──────────┘ └──────────┘
       ↑                          ↑
       │     MySQL Shell          │
       └──────────────────────────┘
           集群管理工具
           - dba.createCluster()   创建集群
           - cluster.addInstance() 添加节点
           - cluster.status()      查看状态
           - cluster.switchToMultiPrimaryMode()
```

| 组件 | 作用 |
|------|------|
| **Group Replication** | 底层数据复制 + 自动故障转移（Paxos 协议） |
| **MySQL Shell** | 管理接口——用 JavaScript/Python 一行命令管理集群 |
| **MySQL Router** | 应用层路由——读写分离、自动切换，对应用透明 |

### 「试一试」

使用 MySQL Shell 创建和管理 InnoDB Cluster 的完整过程：

```javascript
// MySQL Shell — JavaScript 模式

// 1. 连接第一个节点（未来作为 Seed 节点）
shell.connect('root@192.168.1.10:3306')

// 2. 检查节点是否满足 InnoDB Cluster 要求
dba.checkInstanceConfiguration('root@192.168.1.10:3306')
// 输出：The instance '192.168.1.10:3306' is valid for InnoDB Cluster usage.

// 3. 如果配置不满足要求，自动修复
// dba.configureInstance('root@192.168.1.10:3306')

// 4. 创建集群（名字叫 myCluster）
var cluster = dba.createCluster('myCluster')
// 输出：A new InnoDB Cluster will be created on instance '192.168.1.10:3306'.
//       Cluster successfully created. Use cluster.addInstance() to add MySQL instances.

// 5. 添加第二个节点
cluster.addInstance('root@192.168.1.11:3306')
// 输出：Instance '192.168.1.11:3306' successfully added to the cluster.
//       内部自动执行：配置检查 → 全量复制 → 启动 GR → 加入组

// 6. 添加第三个节点
cluster.addInstance('root@192.168.1.12:3306')
// 输出：Instance '192.168.1.12:3306' successfully added to the cluster.

// 7. 查看集群状态
cluster.status()
// 输出示例（简化）：
// {
//     "clusterName": "myCluster",
//     "defaultReplicaSet": {
//         "status": "OK",
//         "topology": {
//             "192.168.1.10:3306": {
//                 "mode": "R/W",        ← 主库，可读写
//                 "status": "ONLINE"
//             },
//             "192.168.1.11:3306": {
//                 "mode": "R/O",        ← 从库，只读
//                 "status": "ONLINE"
//             },
//             "192.168.1.12:3306": {
//                 "mode": "R/O",
//                 "status": "ONLINE"
//             }
//         }
//     }
// }

// 8. 故障转移自动发生——如果主库 192.168.1.10 挂掉
// cluster.status() 再次查看：
// {
//     "192.168.1.10:3306": { "status": "(MISSING)" },
//     "192.168.1.11:3306": { "mode": "R/W", "status": "ONLINE" },  ← 自动提升为主库
//     "192.168.1.12:3306": { "mode": "R/O", "status": "ONLINE" }
// }
// MySQL Router 自动将写入流量切换到新主库——应用无感知
```

MySQL Router 启动后的效果：

```
# 启动 MySQL Router，应用连接 Router 而非直接连 MySQL
mysqlrouter --bootstrap root@192.168.1.10:3306 --user=mysqlrouter

# Router 会生成两个端口：
#   经典协议 6446 端口 → 读写（自动指向主库）
#   经典协议 6447 端口 → 只读（自动轮询从库）

# 应用配置中只需要：
#   写连接：mysql://192.168.1.10:6446/mydb
#   读连接：mysql://192.168.1.10:6447/mydb
# 主库变更时 Router 自动更新路由，应用无需修改配置
```

### 「⚠️ 常见坑」

- **坑 1：MySQL Router 自身是单点** — 应用只连 Router，Router 挂了整个服务就不可用。生产环境应该部署多个 Router 实例，应用前面再加一层负载均衡（如 HAProxy、LVS 或云平台的 SLB）来分发到多个 Router。
- **坑 2：Router 版本必须 >= MySQL 版本** — MySQL Router 的引导程序（bootstrap）在连接 MySQL 时如果版本不匹配会出现行为异常。始终使用与 MySQL 版本匹配或更新的 Router 版本。
- **坑 3：Router 的读写分离端口混用** — 应用开发人员不小心把写 SQL 发到了 6447（只读端口），导致 "The MySQL server is running with the --read-only option" 错误。应该在 Router 层面配置读写分离规则，或在应用代码中严格区分读写数据源。

---

## 6. Keepalived + 双主（Keepalived + Dual Master）

### 「为什么需要它」

> 💡 **为什么需要 Keepalived + 双主？**

InnoDB Cluster 虽然高可用，但需要三台服务器（至少三节点满足 Quorum）。对于一些小规模业务或创业团队，就两台服务器，怎么实现高可用？Keepalived + 双主就是一个"穷人版高可用"方案——两台服务器互为主从，Keepalived 用 VIP 漂移来决定哪台接收写入。部署简单、机器少、成本低。

### 「怎么用」

Keepalived + 双主的架构：

```
         应用层
           │
    连接到 VIP: 192.168.1.100
           │
    ┌──────┴──────┐
    │  Keepalived │  ← 管理 VIP 归属
    └──────┬──────┘
           │
    ┌──────┴──────────────────┐
    │                         │
    ↓                         ↓
┌─────────────┐         ┌─────────────┐
│  Master-A   │  ←互为主从→ │  Master-B   │
│ (主库，持有VIP) │  ←─────→ │ (备库，热备)  │
│ 192.168.1.10│         │ 192.168.1.11│
└─────────────┘         └─────────────┘

正常情况下：
  - VIP 绑定在 Master-A 上
  - 所有读写都走 Master-A
  - Master-A 的 binlog 同步到 Master-B
  - Keepalived 持续监控 Master-A 状态

Master-A 故障时：
  - Keepalived 检测到 Master-A 不可用
  - VIP 自动漂移到 Master-B
  - 应用无需改配置（继续连接同一个 VIP）
  - Master-B 接手全部读写
  - 故障恢复时间：3~10 秒
```

Keepalived 核心配置：

```
# /etc/keepalived/keepalived.conf — Master-A 配置

vrrp_script chk_mysql {
    script "/usr/local/bin/chk_mysql.sh"   # 检测 MySQL 是否存活
    interval 2                              # 每 2 秒检查一次
    weight -5                               # 失败时优先级减 5
}

vrrp_instance VI_1 {
    state BACKUP            # 注意：两台服务器都设为 BACKUP，用优先级决定
    interface eth0          # 绑定网卡
    virtual_router_id 51    # VRRP 组 ID（两台服务器必须相同）
    priority 100            # 优先级（Master-A 设高，Master-B 设低如 90）
    advert_int 1            # 广播间隔 1 秒

    authentication {
        auth_type PASS
        auth_pass 1234      # VRRP 认证密码
    }

    virtual_ipaddress {
        192.168.1.100/24    # VIP 地址
    }

    track_script {
        chk_mysql           # 关联 MySQL 存活检测脚本
    }
}
```

MySQL 存活检测脚本：

```bash
# /usr/local/bin/chk_mysql.sh
#!/bin/bash
# 检测 MySQL 是否存活——简单版本
MYSQL_USER="root"
MYSQL_PASSWORD="your_password"

mysql -u${MYSQL_USER} -p${MYSQL_PASSWORD} -e "SELECT 1;" 2>/dev/null
if [ $? -eq 0 ]; then
    exit 0    # MySQL 正常
else
    # 如果 MySQL 进程都不在了，直接停止 keepalived（触发 VIP 漂移）
    if ! pgrep mysqld > /dev/null; then
        exit 1  # 返回失败，keepalived 会降低优先级并转移 VIP
    fi
    exit 1
fi
```

### 「试一试」

Keepalived + 双主的完整部署步骤：

```
【部署步骤】

1. 在两台服务器上安装 MySQL 和 Keepalived
   yum install -y mysql-server keepalived

2. 配置互为主从（双主复制）
   Master-A（192.168.1.10）→ 复制到 → Master-B（192.168.1.11）
   Master-B（192.168.1.11）→ 复制到 → Master-A（192.168.1.10）

   -- 在 Master-A 上：
   CHANGE MASTER TO MASTER_HOST='192.168.1.11', MASTER_USER='repl',
       MASTER_PASSWORD='repl_password', MASTER_AUTO_POSITION=1;
   START SLAVE;

   -- 在 Master-B 上：
   CHANGE MASTER TO MASTER_HOST='192.168.1.10', MASTER_USER='repl',
       MASTER_PASSWORD='repl_password', MASTER_AUTO_POSITION=1;
   START SLAVE;

3. 配置 Keepalived（如上节配置）
   vim /etc/keepalived/keepalived.conf
   # Master-A: priority 100
   # Master-B: priority 90

4. 创建 chk_mysql.sh 检测脚本
   vim /usr/local/bin/chk_mysql.sh
   chmod +x /usr/local/bin/chk_mysql.sh

5. 在 Master-B 上设置 read_only = ON（防止双写）
   -- 在 Master-B 上执行：
   SET GLOBAL read_only = ON;
   # 这样即使 VIP 漂移过去，也要先 SET GLOBAL read_only = OFF 才能写入
   # Keepalived 的 notify_master 脚本负责这个操作

6. 启动 Keepalived
   systemctl start keepalived
   systemctl enable keepalived

7. 验证
   ip addr show eth0 | grep 192.168.1.100
   # 在 Master-A 上应该能看到 VIP
   # 在 Master-B 上看不到 VIP
```

```
【故障切换演示】

# 在 Master-A 上模拟故障
systemctl stop mysql

# 观察 Master-B 的日志
tail -f /var/log/keepalived.log
# 输出：
# Keepalived_vrrp: VRRP_Instance(VI_1) Transition to MASTER STATE
# Keepalived_vrrp: VRRP_Instance(VI_1) Entering MASTER STATE
# （几秒内 Master-B 接管 VIP）

# 在 Master-B 上验证
ip addr show eth0 | grep 192.168.1.100
# 现在 Master-B 上能看到 VIP 了

# 将 Master-B 设为可写
mysql -e "SET GLOBAL read_only = OFF;"

# 应用继续使用 192.168.1.100:3306 连接——完全无感知
```

### 「⚠️ 常见坑」

- **坑 1：双主模式下数据冲突——两条 INSERT 用了一样的自增 ID** — 双主意味着两边都能写入（如果没设 read_only 的话）。如果两边同时插入数据，自增 ID 可能冲突。解决方案：A）让一台始终设为 read_only，只有故障转移时才解除（常用方案）；B）设置双主自增偏移：一台 `auto_increment_offset=1, auto_increment_increment=2`（生成 1,3,5...），另一台 `auto_increment_offset=2, auto_increment_increment=2`（生成 2,4,6...），避免 ID 冲突。
- **坑 2：Keepalived 脑裂——两台服务器同时持有 VIP** — 网络抖动可能让两台服务器同时认为对方挂了，各自启动 MASTER 状态并绑定 VIP。后果：两台服务器同时接受写入，数据彻底矛盾。解决方案：A）增加独立的仲裁网络（心跳线）；B）在检测脚本中增加"向对方 send_arp 确定"的逻辑；C）使用云平台的 HA VIP（如阿里云 SLB、腾讯云 CLB），由云平台保证 VIP 唯一性。
- **坑 3：VIP 漂移后原主库恢复但没有自动变为只读** — 原主库宕机后重启，如果 read_only = OFF，应用通过 VIP 访问没问题——但如果有旧连接或监控工具直连原主库 IP，就可能向它写入数据，造成数据在旧主库和新主库之间不一致。务必在故障转移脚本中设置原主库恢复后 read_only = ON，并在 `notify_backup` 脚本中处理。

### 进阶说明

Keepalived + 双主方案最大的优点是**实施成本极低**，2 台服务器告别单点故障。但它也有明确的局限性：
- 只支持一台故障，不能线性扩展（不像 InnoDB Cluster 可以轻松加节点）
- 在脑裂防护、数据一致性方面不如 Group Replication
- 适合中小规模、能容忍秒级 RTO 的场景（如内部管理系统、中小电商）

如果业务持续增长，建议以此作为过渡方案，逐步迁移到 InnoDB Cluster。

---

## ✅ 你已经学会了什么

- [ ] 我理解高可用的核心目标：自动故障恢复，而非保证永远不挂
- [ ] 我知道 RTO（恢复时间目标）和 RPO（恢复点目标）的含义和衡量标准
- [ ] 我能解释为什么"有从库"不等于"高可用"——必须有自动故障转移机制
- [ ] 我了解 MySQL 高可用方案的演进路线：主从手动切换 → MHA → Keepalived → Group Replication → InnoDB Cluster
- [ ] 我理解故障转移的完整流程：检测 → 选主 → 补齐 → 提升 → 重定向 → 通知
- [ ] 我知道脑裂（Split-Brain）的含义：两个节点同时认为自己是主库
- [ ] 我理解 MHA 的核心价值：差异补全机制，通过 SSH 抢救 binlog 做到 RPO→0
- [ ] 我知道 MHA 由 Manager（管理节点）和 Node（每个 MySQL 节点的 Agent）组成
- [ ] 我知道 MHA 已停止维护，MySQL 8.0 优先考虑 Group Replication 或 InnoDB Cluster
- [ ] 我理解 Group Replication 的核心原理：Paxos 协议 + 冲突检测，所有节点平等
- [ ] 我知道 Group Replication 分单主模式和多主模式，生产环境以单主为主
- [ ] 我知道 GR 需要奇数节点（如 3 节点），允许挂 1 个，因为 Quorum 需要多数
- [ ] 我知道 InnoDB Cluster = Group Replication + MySQL Shell + MySQL Router 三合一
- [ ] 我能用 MySQL Shell 完成集群的创建、添加节点、查看状态等操作
- [ ] 我知道 MySQL Router 提供 6446（读写）/ 6447（只读）两个端口
- [ ] 我理解 Keepalived + 双主的原理：VIP 漂移 + 双主复制，两台服务器实现高可用
- [ ] 我知道 Keepalived 的双主冲突解决方案：一台 read_only + auto_increment 偏移
- [ ] 我知道 Keepalived 的单点脑裂风险及防护措施（独立心跳线、仲裁机制）
- [ ] 我能根据业务规模选择合适的高可用方案：小规模（Keepalived+双主）、中大规模（InnoDB Cluster）

---

## 📚 延伸阅读

- 想了解 MHA 详细部署：搜索 "MHA 完整部署教程" 查看从 SSH 免密到 VIP 脚本的完整过程
- 想深入 Group Replication：阅读 MySQL 官方文档 "Group Replication" 章节，重点理解 Write-Set 和冲突检测机制
- 想亲手实践 InnoDB Cluster：搜索 "MySQL InnoDB Cluster Sandbox Deployment" 使用 MySQL Shell 的 sandbox 模式在本地启动三节点集群
- 想了解故障转移监控：搜索 "Orchestrator MySQL" 了解 GitHub 开源的 MySQL 拓扑管理和自动故障转移工具
- 想了解云时代高可用：搜索 "Aurora Multi-AZ" 或 "PolarDB 高可用架构" 了解云厂商如何实现更高水平的 HA
- 想了解分布式共识协议：搜索 "Raft 协议动画演示" 通过可视化方式理解分布式一致性算法如何工作
