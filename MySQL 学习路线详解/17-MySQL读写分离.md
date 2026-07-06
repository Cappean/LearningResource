# MySQL 读写分离（MySQL Read/Write Splitting）

> 📌 **适用版本**：通用（本文件以 MySQL 8.0 主从复制 + ShardingSphere-JDBC 5.x 为演示环境）
> 📖 **前置要求**：建议先了解 MySQL 主从复制基本原理、事务与 ACID 概念（见 `08-MySQL事务与锁机制.md` 和 `14-MySQL集群与主从复制.md`，如有）

---

## 1. 读写分离原理（Read/Write Splitting Principle）

> 💡 **为什么需要读写分离？**

一个典型的 Web 应用，90% 的数据库操作是读（查询商品详情、浏览列表页），只有 10% 是写（下单、评论）。当并发量增长时，单台 MySQL 读写混合的瓶颈往往最先出现在读请求上——连接数打满、CPU 飙升、查询变慢。但单纯升级单机配置（垂直扩展）有上限且成本指数级增长，这时候就需要横向扩展（Horizontal Scaling）：**用多台从库分担读压力，主库只负责写**，这就是读写分离的核心思想。

![读写分离架构示意](https://static001.geekbang.org/resource/image/e9/2f/e9c4e1e9c3c7e9f13d6a42c5e8a3d2f.png)

<!-- 架构说明：主库（Master）处理所有写操作（INSERT/UPDATE/DELETE），通过 Binlog 将变更同步到从库（Slave）。应用将读请求（SELECT）路由到从库，写请求路由到主库。-->

读写分离建立在 **MySQL 主从复制** 之上：
1. **主库（Master）**：接收所有写入操作（INSERT、UPDATE、DELETE）
2. **从库（Slave）**：从主库同步数据（通过 Binlog 重放），提供只读服务
3. **路由层**：识别 SQL 类型，将读操作分发到从库，写操作分发到主库

### 怎么用

一个简化的主从复制 + 读写分离架构搭建步骤如下：

```bash
# 1. 在主库上配置开启 Binlog（my.cnf）
[mysqld]
server-id = 1                     # 主库唯一 ID
log-bin = mysql-bin               # 开启二进制日志
binlog-format = ROW               # Binlog 格式为 ROW（推荐）

# 2. 在从库上配置（my.cnf）
[mysqld]
server-id = 2                     # 从库唯一 ID（不可与主库重复）
read_only = ON                    # 从库设为只读，避免误写入

# 3. 在主库创建复制用户
# CREATE USER 'repl'@'%' IDENTIFIED BY 'password';
# GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';

# 4. 从库执行 CHANGE MASTER TO 连接到主库
# CHANGE MASTER TO
#   MASTER_HOST = '主库IP',
#   MASTER_USER = 'repl',
#   MASTER_PASSWORD = 'password',
#   MASTER_LOG_FILE = 'mysql-bin.000001',  -- 从主库 SHOW MASTER STATUS 获取
#   MASTER_LOG_POS = 157;

# 5. 启动从库复制线程
# START SLAVE;
# SHOW SLAVE STATUS\G   -- 确认 Slave_IO_Running 和 Slave_SQL_Running 均为 Yes
```

主从复制建立后，主库上的所有数据变更都会自动同步到从库。应用层再通过路由逻辑将读请求导向从库、写请求导向主库，读写分离就运转起来了。

### ⚠️ 常见坑

- **坑 1：从库直接写入导致数据不一致**——从库如果被意外写入，主从数据会永久不一致且无法自动修复。必须配置 `read_only = ON`（对非 SUPER 权限用户生效）或 `super_read_only = ON`（MySQL 5.7.8+，连 SUPER 权限用户都无法写入）。
- **坑 2：读写分离前未评估业务读比例**——如果业务读写比例接近 1:1 甚至写更多，主库仍会是瓶颈，增加从库收益有限。读写分离只适合**读多写少**的场景。
- **坑 3：Binlog 格式选错**——`STATEMENT` 格式可能因函数（如 `NOW()`）导致主从数据不一致；`MIXED` 在边缘情况下仍可能出问题。生产环境强烈建议使用 `ROW` 格式。

> 📖 **知识扩展**：读写分离解决了读扩展问题，但当写操作也成为瓶颈时，就需要进一步引入分库分表（Sharding）。读写分离 + 分库分表是大型互联网应用中数据库架构演进的两个核心步骤——先用读写分离扛住读流量，数据量再增长则拆分表到多个分片。常见实践是先用读写分离（改动成本低），撑不住后再做分库分表（改动成本高）。

---

## 2. 实现方式 — 应用层 vs 中间件层

> 💡 **为什么需要了解两种实现方式？**

读写分离的核心难点不在于搭建主从，而在于**如何让应用知道该把 SQL 发到哪台机器**。这个问题有两种主流解决思路：在应用代码里自己处理路由（应用层），或者引入一个独立的代理服务统一路由（中间件层）。两种方式各有优劣，选择错误的方案会带来运维成本剧增或性能瓶颈。

### 怎么用

**方式一：应用层路由（代码控制）**

应用代码通过配置多数据源，根据 SQL 类型或注解动态切换数据源。以 Spring Boot + ShardingSphere-JDBC 为例：

```yaml
# 在 application.yml 中配置读写分离规则（ShardingSphere-JDBC 5.x）
spring:
  shardingsphere:
    datasource:
      names: master, slave0, slave1
      master:
        type: com.zaxxer.hikari.HikariDataSource
        driver-class-name: com.mysql.cj.jdbc.Driver
        url: jdbc:mysql://192.168.1.10:3306/app_db
        username: root
        password: root
      slave0:
        type: com.zaxxer.hikari.HikariDataSource
        driver-class-name: com.mysql.cj.jdbc.Driver
        url: jdbc:mysql://192.168.1.11:3306/app_db
        username: root
        password: root
      slave1:
        type: com.zaxxer.hikari.HikariDataSource
        driver-class-name: com.mysql.cj.jdbc.Driver
        url: jdbc:mysql://192.168.1.12:3306/app_db
        username: root
        password: root
    rules:
      readwrite-splitting:
        data-sources:
          app_db:
            type: Static
            props:
              write-data-source-name: master    # 写操作走 master
              read-data-source-names: slave0, slave1  # 读操作轮询 slave0 和 slave1
```

业务代码无需任何改动，ShardingSphere-JDBC 自动拦截 SQL，根据语句类型路由到对应数据源。

**方式二：中间件层代理（Proxy 路由）**

在应用和数据库之间部署一个中间件代理（如 MySQL Proxy、ShardingSphere-Proxy、MyCat），应用将所有 SQL 发给代理，代理内部进行路由决策：

```
┌─────────┐      ┌──────────────┐      ┌──────────┐
│  App    │ ───→ │ Proxy/中间件  │ ───→ │ Master   │ (写)
└─────────┘      │              │      ├──────────┤
                 │ 路由规则引擎  │ ───→ │ Slave 0  │ (读)
                 └──────────────┘      ├──────────┤
                                       │ Slave 1  │ (读)
                                       └──────────┘
```

### 应用层 vs 中间件层对比

| 维度 | 应用层（ShardingSphere-JDBC） | 中间件层（MyCat / ShardingSphere-Proxy） |
|------|------------------------------|------------------------------------------|
| 部署方式 | 以 jar 包形式嵌入应用 | 独立部署代理服务 |
| 性能 | 无额外网络跳转，性能高 | 多一跳网络转发，有轻微延迟 |
| 运维复杂度 | 配置随应用部署，散落在各服务 | 集中管理，修改配置无需重启应用 |
| 多语言支持 | 仅 Java（JDBC 生态） | 支持任意语言（标准 MySQL 协议） |
| 连接数控制 | 应用直连数据库，连接数不可控 | 代理统一管理连接池，大幅减少数据库连接数 |
| 适用场景 | Java 单体/微服务，团队 Java 技术栈统一 | 多语言异构系统、需要集中运维的大型集群 |

### ⚠️ 常见坑

- **坑 1：应用层路由忘记配置只读事务**——Spring 的 `@Transactional(readOnly = true)` 注解可以帮助数据源路由判断，但如果忘记标注，读操作可能意外被发到主库，导致读写分离失效。
- **坑 2：中间件成为单点故障**——中间件挂了，所有应用都无法连接数据库。生产环境中必须部署多个 Proxy 实例并通过负载均衡（如 HAProxy、LVS）做高可用。
- **坑 3：中间件版本和 MySQL 版本不兼容**——MyCat 对某些 MySQL 8.0 新特性（如 caching_sha2_password 认证插件）支持不完善，选型前需要充分测试。

> 📖 **知识扩展**：在实际选型中，业界趋势是**能走应用层就不加中间件**。中间件代理虽然能集中管控，但引入了额外的网络跳转、部署维护成本和潜在的故障点。ShardingSphere 社区在 5.x 版本中力推 JDBC 模式（去中心化），Proxy 模式更多用于非 Java 语言的场景。对于中小团队，ShardingSphere-JDBC 的应用层路由是最轻量的读写分离方案。

---

## 3. 读写分离中的一致性问题

> 💡 **为什么读写分离会引发一致性问题？**

写了一条数据后立刻去读，却发现数据还是旧值——这是读写分离最常见的"翻车"现场。根本原因在于 **主从复制存在延迟（Replication Lag）**。主库写入成功后，Binlog 通过网络传输到从库，从库的 IO 线程接收后再由 SQL 线程重放——这个过程通常耗时几十毫秒到几秒不等。在这个窗口期内从库读取到的数据是"过时的"。

### 怎么用

解决读写分离一致性问题的方案，按侵入性从小到大排列：

**方案一：关键操作强制走主库（最简单）**

对于"写完必须读到"的场景，读操作不路由到从库，直接读主库：

```java
// 示例：ShardingSphere-JDBC 中通过 Hint 强制走主库
@Transactional
public Order createOrder(Order order) {
    // 1. 写操作自动路由到主库
    orderMapper.insert(order);

    // 2. 强制走主库读取刚插入的数据（使用 ShardingSphere Hint）
    HintManager hintManager = HintManager.getInstance();
    hintManager.setWriteRouteOnly();  // 强制走主库
    try {
        return orderMapper.selectById(order.getId());
    } finally {
        hintManager.close();  // 必须关闭，否则影响后续 SQL
    }
}
```

**方案二：延迟阈值控制**

配置一个可接受的延迟阈值（如 5 秒），将延迟过高的从库暂时踢出读负载池：

```yaml
# ShardingSphere-JDBC 配置心跳检测
spring:
  shardingsphere:
    rules:
      readwrite-splitting:
        data-sources:
          app_db:
            type: Static
            props:
              write-data-source-name: master
              read-data-source-names: slave0, slave1
            load-balancer-name: round_robin
    masterslave:
      load-balance-algorithm-type: ROUND_ROBIN
      # 从库延迟超过 5 秒则暂时不路由读写请求到该从库（需自定义健康检查）
```

**方案三：半同步复制（Semi-Synchronous Replication）**

MySQL 5.5+ 支持半同步复制：主库写入后等待**至少一个**从库确认收到 Binlog 后才向客户端返回成功。这保证了写入事务提交时，数据已经到达从库的 Relay Log（虽然可能还没执行完），大幅缩短潜在不一致窗口。

```sql
-- 主库安装半同步插件并启用
INSTALL PLUGIN rpl_semi_sync_master SONAME 'semisync_master.so';
SET GLOBAL rpl_semi_sync_master_enabled = ON;

-- 从库安装半同步插件并启用
INSTALL PLUGIN rpl_semi_sync_slave SONAME 'semisync_slave.so';
SET GLOBAL rpl_semi_sync_slave_enabled = ON;
-- 从库 IO 线程重启以启用半同步
STOP SLAVE IO_THREAD; START SLAVE IO_THREAD;

-- 查看半同步状态
SHOW STATUS LIKE 'Rpl_semi_sync_master%';
```

### 试一试

```sql
-- 1. 检查从库延迟情况
SHOW SLAVE STATUS\G
-- 关注 Seconds_Behind_Master 字段，值为 0 表示无延迟

-- 2. 观察 Binlog 同步过程
SHOW MASTER STATUS;   -- 在主库执行，查看当前 Binlog 文件和位置
SHOW SLAVE STATUS\G   -- 在从库执行，对比 Master_Log_File 和 Read_Master_Log_Pos
```

### ⚠️ 常见坑

- **坑 1：将所有读操作都走主库**——如果为了"避免不一致"而把所有查询都设成走主库，等于放弃了读写分离的收益。只有存在"写后读"依赖的业务才需要特殊处理，大部分查询（如列表页、历史数据）可以安全地走从库。
- **坑 2：半同步复制降级为异步**——半同步复制有一个超时机制：如果从库在规定时间内未返回确认，主库会自动降级为异步复制以避免写入阻塞。降级后如果主库宕机，未同步的数据可能丢失。需要监控 `Rpl_semi_sync_master_status` 变量。
- **坑 3：ShardingSphere Hint 未释放**——`HintManager` 是 ThreadLocal 实现，如果在 `try` 块中抛异常导致 `finally` 未执行，Hint 会污染后续 SQL 的路由决策。务必将 `close()` 放在 `finally` 中，或使用 try-with-resources 。

> 📖 **知识扩展**：Google Spanner 等 NewSQL 数据库通过 TrueTime API（原子钟 + GPS 的全局时钟）实现了外部一致性（External Consistency），从根本上消除了读写分离的一致性问题——但代价是需要专用硬件和基础设施。在 MySQL 生态中，解决一致性问题的最高境界是 **Group Replication（MGR，MySQL 5.7.17+）**：基于 Paxos 协议的多主复制，成员之间通过共识协议保证强一致，但吞吐量低于异步复制，适合对一致性要求极高的核心业务。

---

## 4. 常见中间件 — MyCat 与 ShardingSphere

> 💡 **为什么需要了解这两个中间件？**

当你决定用中间件层做读写分离（而非应用层）时，MyCat 和 Apache ShardingSphere 是社区中最主流的两大选择。知道它们的定位、能力和局限，能帮你避免选型失误。

**MyCat**

国产开源数据库中间件，前身是阿里 Cobar，2013 年独立发展。核心功能是 SQL 路由和结果合并，支持读写分离、分库分表和全局序列。MyCat 以独立进程运行，对应用伪装成一台 MySQL 服务器（实现 MySQL 通信协议）。

**Apache ShardingSphere**

Apache 顶级项目，2018 年从当当网的 Sharding-JDBC 演变而来。提供两种部署模式：ShardingSphere-JDBC（应用内嵌 SDK）和 ShardingSphere-Proxy（独立代理）。除读写分离和分库分表外，还提供数据加密、影子库压测、分布式治理等高级功能。

### MyCat vs ShardingSphere 对比

| 维度 | MyCat | ShardingSphere-Proxy |
|------|-------|----------------------|
| 社区活跃度 | 社区相对沉寂，更新频率低 | Apache 顶级项目，活跃度高 |
| 协议兼容性 | 实现 MySQL 协议，部分语句有限制 | 实现 MySQL/PostgreSQL 协议，兼容性更好 |
| 跨语言支持 | 标准 MySQL 协议，任意语言可连接 | 同左 |
| 分布式事务 | 弱 XA（两阶段提交）支持 | 集成 Seata，支持 AT/TCC/XA 多种模式 |
| SQL 兼容度 | 部分复杂 SQL（子查询、跨库 JOIN）不支持 | 兼容性更好，但跨库 JOIN 同样有限制 |
| 配置方式 | XML 文件 + 管理命令 | YAML + DistSQL（类 SQL 语法动态配置） |
| 监控治理 | 基础监控 | 集成 Prometheus/Grafana，提供治理控制台 |

### 怎么用

以 ShardingSphere-Proxy 为例，配置读写分离只需编辑 `server.yaml` 和 `config-readwrite-splitting.yaml`：

```yaml
# server.yaml — 基础配置
authority:
  users:
    - user: root@%
      password: root
  privilege:
    type: ALL_PERMITTED

props:
  proxy-frontend-database-protocol-type: MySQL
```

```yaml
# config-readwrite-splitting.yaml — 读写分离规则
databaseName: readwrite_splitting_db

dataSources:
  write_ds:
    url: jdbc:mysql://192.168.1.10:3306/demo_db
    username: root
    password: root
  read_ds_0:
    url: jdbc:mysql://192.168.1.11:3306/demo_db
    username: root
    password: root
  read_ds_1:
    url: jdbc:mysql://192.168.1.12:3306/demo_db
    username: root
    password: root

rules:
  - !READWRITE_SPLITTING
    dataSources:
      rw_ds:
        writeDataSourceName: write_ds
        readDataSourceNames:
          - read_ds_0
          - read_ds_1
```

启动 Proxy 后，应用只需要把数据库连接地址改为 Proxy 的地址和端口，无需任何代码改动。

### ⚠️ 常见坑

- **坑 1：MyCat 项目维护停滞**——MyCat 的 GitHub 仓库更新频率较低，对 MySQL 8.0+ 和 Java 高版本的兼容性问题修复缓慢。**新项目建议优先选择 ShardingSphere**。
- **坑 2：Proxy 跨库 JOIN 性能极差**——无论是 MyCat 还是 ShardingSphere-Proxy，跨分片的 JOIN 都需要在中间件内存中进行二次计算，性能开销巨大。设计表结构时应尽量避免跨库关联查询。
- **坑 3：混淆 MyCat 和 MyCat2**——MyCat 和 MyCat2 是**不同的项目**（MyCat2 是重写版，不兼容 MyCat 1.x 配置），社区文档混杂容易误导。选型时必须明确版本。

> 📖 **知识扩展**：除了 MyCat 和 ShardingSphere，还有其他值得关注的方案：**ProxySQL**（轻量级 MySQL 代理，专注读写分离和查询缓存，C 语言编写性能极高）、**Vitess**（YouTube 开源的 MySQL 集群方案，支撑了 YouTube 的数据库扩展）、**MySQL Router**（官方出品，配合 InnoDB Cluster 使用）。不同场景选择不同工具——如果只需要读写分离不涉及分库分表，ProxySQL 是最轻量高效的选择；如果未来要演进到分库分表，ShardingSphere 的生态更完善。

---

## ✅ 你已经学会了什么

- [ ] 我能解释读写分离的核心原理：主库负责写、从库负责读、主从复制保证数据同步
- [ ] 我理解读写分离适合什么场景（读多写少），什么场景收益有限
- [ ] 我能区分应用层路由（ShardingSphere-JDBC）和中间件层代理（Proxy）的实现方式
- [ ] 我能说出两种实现方式的优劣对比：性能、运维复杂度、多语言支持
- [ ] 我了解主从延迟导致的一致性问题的根本原因
- [ ] 我掌握三种解决一致性问题的方案：强制走主库、延迟阈值、半同步复制
- [ ] 我知道半同步复制的降级风险，需要监控 `Rpl_semi_sync_master_status`
- [ ] 我能对比 MyCat 和 ShardingSphere 的核心差异，知道新项目优先选 ShardingSphere
- [ ] 我了解 ProxySQL 等其他可选方案的定位和适用场景
- [ ] 我能设计一个简单的读写分离架构方案，并考虑到一致性问题的处理策略

---

## 📚 延伸阅读

- 官方文档：Apache ShardingSphere 官方文档 — 搜索 "ShardingSphere readwrite-splitting"
- 官方文档：MySQL 8.0 Replication — 搜索 "MySQL 8.0 Reference Manual Replication"
- 选型参考：搜索 "MySQL 读写分离方案选型对比" 了解不同规模公司的实践
- 相关知识点：MySQL 主从复制（主从搭建、Binlog 格式、GTID）——见 `14-MySQL集群与主从复制.md`（如有）
- 相关知识点：分库分表（Sharding）——读写分离的下一步扩展策略
- 实战方向：在 Spring Boot 项目中通过 ShardingSphere-JDBC 实现读写分离，并处理一致性场景
- 进阶：MySQL Group Replication（MGR）— 强一致性多主复制的官方方案
