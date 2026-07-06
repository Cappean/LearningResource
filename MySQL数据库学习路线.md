# MySQL 数据库学习路线

## 阶段 1：数据库理论和 MySQL 基础

### 1.1 数据库基本概念

- 数据库（Database）
  - 关系型数据库
  - 非关系型数据库
- 数据库管理系统（DBMS）
- 表（Table）
- 字段（Field）/ 列（Column）
- 记录（Record）/ 行（Row）
- 主键（Primary Key）
- 外键（Foreign Key）
- 视图（View）
- 约束（Constraint）
- SQL 语言
- 查询（Query）
- 索引（Index）
- 事务（Transaction）

### 1.2 SQL 语法分类

- DDL（数据定义语言）：CREATE / ALTER / DROP
- DML（数据操作语言）：INSERT / UPDATE / DELETE
- DQL（数据查询语言）：SELECT
- DCL（数据控制语言）：GRANT / REVOKE

### 1.3 数据库设计

- 数据库三大范式
- 表关联关系
  - 一对一（1:1）
  - 一对多（1:N）
  - 多对多（N:N）
- E-R 图（实体关系图）

### 1.4 MySQL 基础操作

- MySQL 安装和配置
- MySQL 常用命令
- 数据库操作（创建 / 删除 / 选择）
- 数据表操作（创建 / 修改 / 删除）
- 数据类型（整型 / 浮点型 / 字符串 / 日期时间等）
- 数据的增删改查（CRUD）：INSERT / DELETE / UPDATE / SELECT
- MySQL 关键字和函数
- MySQL 约束（主键 / 外键 / 唯一 / 非空 / 默认值等）
- MySQL 存储引擎（InnoDB / MyISAM）
- MySQL 视图（View）
- MySQL 事务基础
- 客户端操作（Navicat / MySQL Workbench 等）

## 阶段 2：SQL 实战和进阶

### 2.1 SQL 基础概念

- 什么是 SQL
- 不同数据库的 SQL 差异

### 2.2 SQL 基础语法

- 选择（SELECT）
  - SELECT *
  - SELECT field
  - SELECT field AS alias（别名）
- 排序（ORDER BY）
  - 升序（ASC）
  - 降序（DESC）
- 条件查询（WHERE）
  - 逻辑运算符（AND / OR / NOT）
  - 比较运算符（= / > / < / >= / <= / !=）
  - 模糊查询（LIKE）
  - 范围查询（IN / BETWEEN）
  - 空值查询（IS NULL / IS NOT NULL）
- 去重（DISTINCT）
- 限制结果数量（LIMIT）
- 分页（OFFSET）
- 条件分支（CASE WHEN）

### 2.3 分组聚合

- 分组（GROUP BY）
  - 单字段分组
  - 多字段分组
- 聚合函数
  - COUNT（计数）
  - SUM（求和）
  - AVG（平均值）
  - MAX（最大值）
  - MIN（最小值）
- 分组过滤（HAVING）

### 2.4 SQL 函数

- 字符串函数（CONCAT / SUBSTRING / LENGTH / UPPER / LOWER 等）
- 时间函数（NOW / DATE / YEAR / MONTH / DAY 等）
- 数学函数（ROUND / CEIL / FLOOR / ABS 等）
- 开窗函数（Window Functions）
  - ROW_NUMBER
  - RANK / DENSE_RANK
  - SUM OVER / AVG OVER
  - LAG / LEAD

### 2.5 多表查询

- 内连接（INNER JOIN）
- 左连接（LEFT JOIN）
- 右连接（RIGHT JOIN）
- 全外连接（FULL OUTER JOIN）
- 交叉连接（CROSS JOIN）
- 自连接（Self JOIN）

### 2.6 子查询

- WHERE 子查询
- FROM 子查询
- SELECT 子查询
- EXISTS 子查询

### 2.7 组合查询

- UNION（去重合并）
- UNION ALL（不去重合并）

## 阶段 3：MySQL 高可用和生产实践

### 3.1 慢查询分析

- 什么是慢查询
- 如何开启慢查询日志
- 使用 EXPLAIN 分析 SQL 执行计划
- 慢查询优化思路（加索引 / 优化 SQL / 调整表结构）

### 3.2 数据备份和恢复

- 为什么要备份数据
- 全量备份（mysqldump / 物理备份）
- 增量备份（binlog）
- 备份策略（定期备份 / 异地备份）
- 数据恢复流程
- 备份工具（Percona XtraBackup）

### 3.3 主从复制

- 主从复制的原理（binlog 同步）
- 主从复制的配置
- 一主多从架构
- 主从延迟问题及解决方案
- 半同步复制
- GTID 复制

### 3.4 读写分离

- 读写分离的原理和作用
- 读写分离的实现方式（应用层 / 中间件）
- 主从数据一致性问题
- 读写分离的常用中间件（MyCat / ShardingSphere）

### 3.5 高可用架构

- MySQL 高可用方案概述
- 主从切换和故障转移
- MHA（Master High Availability）架构
- MySQL Group Replication
- MySQL InnoDB Cluster
- Keepalived + 双主架构

### 3.6 分库分表

- 为什么要分库分表（数据量大 / 并发高）
- 垂直拆分 vs 水平拆分
- 分库分表策略（按范围 / 按哈希 / 按时间等）
- 分库分表带来的问题（跨库 JOIN / 分布式事务 / 全局 ID）
- 分库分表中间件（ShardingSphere / MyCat）

### 3.7 云数据库服务

- 云数据库的优势（高可用 / 自动备份 / 弹性扩展）
- 主流云数据库服务（阿里云 RDS / 腾讯云 CDB / AWS RDS）
- 云数据库 vs 自建数据库的选择
- 云数据库的使用和配置

### 3.8 MySQL 运维实践

- MySQL 权限控制和安全管理
- MySQL 监控和性能指标（QPS / TPS / 连接数等）
- 常见问题排查（连接数耗尽 / 慢查询 / 死锁等）
- 生产环境最佳实践

## 阶段 4：MySQL 底层原理和性能优化

### 4.1 MySQL 架构和执行原理

- MySQL 体系架构（连接层 / 服务层 / 引擎层 / 存储层）
- SQL 执行流程（连接器 / 查询缓存 / 分析器 / 优化器 / 执行器）
- MySQL 存储引擎
  - InnoDB
  - MyISAM
- MySQL 数据文件

### 4.2 索引原理和优化

- 索引的数据结构（B+ 树）
- 为什么使用 B+ 树而不是 B 树 / 红黑树 / 哈希表
- 索引的类型（主键索引 / 唯一索引 / 普通索引 / 全文索引 / 组合索引）
- 聚簇索引和非聚簇索引
- 索引的最左匹配原则
- 索引失效的场景
- 索引优化策略
- 回表和覆盖索引

### 4.3 事务和隔离级别

- 事务的 ACID 特性
- 事务的隔离级别（读未提交 / 读已提交 / 可重复读 / 串行化）
- 脏读 / 不可重复读 / 幻读
- MVCC（多版本并发控制）原理
- undo log 和 redo log 的作用
- binlog 和两阶段提交

### 4.4 锁机制

- 表锁和行锁
- 共享锁（S 锁）和排他锁（X 锁）
- 意向锁（意向共享锁 / 意向排他锁）
- 间隙锁（Gap Lock）
- 临键锁（Next-Key Lock）
- 死锁的产生原因及解决方案

### 4.5 MySQL 性能优化

- SQL 优化（避免全表扫描 / 优化 JOIN / 减少子查询等）
- 索引优化（合理建立索引 / 避免索引失效）
- 表结构设计优化（字段类型选择 / 范式和反范式）
- 配置优化（连接数 / 缓冲区大小等）
- 查询优化器的工作原理
- 硬件优化（CPU / 内存 / 磁盘）
