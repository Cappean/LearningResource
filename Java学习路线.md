# Java 学习路线

## 阶段 1：编程语言基础

### 1.1 Java 编程基础

- Java 特点 / 环境搭建
- IDEA 开发工具：新建项目 / 运行调试 / 界面配置 / 插件管理
- 基础语法：数据类型 / 流程控制
- 数组
- 面向对象：方法 / 重载 / 封装 / 继承 / 多态
- 抽象类 / 接口 / 枚举
- 常用类：String / 日期时间
- 集合类 / 泛型 / 注解
- 异常处理 / 多线程 / IO 流 / 反射

### 1.2 Java 8 及新版本特性

- Java 8 核心：Stream API / Lambda 表达式 / 新日期时间 API / 接口默认方法 / Optional 类
- Java 17：Record / Sealed Classes / 模式匹配增强
- Java 21（LTS）：Virtual Threads / 序列集合 / 字符串模板

## 阶段 2：巩固基础

### 2.1 数据结构和算法

### 2.2 计算机导论

- 发展历史 / 应用领域 / 发展方向 / 基本组成
- 二进制 / 编程语言发展

### 2.3 操作系统

- 组成 / 进程 / 线程
- 进程/线程间通讯方式 / 同步方式
- 进程调度算法 / 进程/线程状态
- 死锁 / 内存管理 / 局部性原理

### 2.4 计算机网络

- 网络分层模型 / 网络传输过程
- IP / 端口
- HTTP / HTTPS / UDP / TCP / ARP
- 网络安全 / DNS 域名解析

## 阶段 3：企业开发基础

### 3.1 MySQL 数据库

- 基本概念 / MySQL 搭建
- SQL 语句编写：DDL / DML / DQL / DCL
- 约束：主键 / 外键 / 唯一 / 非空
- 索引：类型 / 原理 / 优化
- 事务：ACID 特性 / 隔离级别
- 锁机制：行锁/表锁 / 乐观锁/悲观锁
- 数据库表设计：三大范式 / 表关联设计
- 性能优化

### 3.2 开发框架

- Java Web
  - 前端基础 / XML / JSON
  - Servlet / Filter / Listener / JSP / JSTL
  - Cookie / Session
- Spring 5：IOC / AOP / 事务
- SpringMVC
  - MVC 概念 / 请求和响应 / Restful API
  - 拦截器 / 配置 / 执行过程
- MyBatis
  - 增删改查 / 全局配置 / 动态 SQL / 缓存
  - 框架整合 / 逆向工程
- MyBatis Plus
  - 通用 CRUD / 条件构造器 / 代码生成器
  - 插件扩展 / 自定义全局操作
- SpringBoot 2
  - 常用注解 / 资源整合 / 高级特性 / 本地热部署
- Spring Security
  - 用户认证 / 权限管理
  - 相关技术：Shiro
- Maven / Gradle
  - 构建 / 依赖管理 / 插件 / 配置
  - 子父工程 / 多模块打包构建 / Nexus 私服搭建

### 3.3 开发规范

- 代码规范：代码风格 / 命名 / 其他规则
- 代码校验：CheckStyle
- 提交规范

### 3.4 Git

- Git 与 GitHub 区别 / 工作区 / 分支
- 代码提交 / 推送 / 拉取 / 回退 / 重置
- 分支操作 / 代码合并 / 解决冲突
- 标签 / cherry-pick / Git Flow
- 相关技术：SVN

### 3.5 Linux

- 系统安装 / 环境变量
- 文件管理 / 用户管理 / 内存管理 / 磁盘管理
- 进程管理 / 网络管理 / 软件包管理 / 服务管理 / 日志管理
- Linux 内核
- 常用命令 / 常用环境搭建
- Shell 脚本编程 / VIM 的使用

### 3.6 前端基础

- HTML / CSS / JavaScript（Ajax）/ Vue

## 阶段 4：企业开发进阶

### 4.1 软件工程

- 软件本质 / 软件特性 / 软件过程
- 开发原则：开闭 / 里氏替换 / 依赖倒置 / 单一职责 / 接口隔离 / 迪米特
- 软件过程模型 / 敏捷开发 / 软件开发模型
- 需求建模 / 软件设计 / UML / 体系结构设计 / 设计模式
- 软件质量管理 / 评审 / 软件质量保证
- 软件测试：单元测试 / 集成测试 / 系统测试 / 压力测试 / 部署测试
- 软件配置管理 / 软件项目管理 / 项目估算
- 项目进度安排 / 风险管理
- 软件过程改进：成熟度模型

### 4.2 设计模式

- 创建型：单例 / 工厂方法 / 抽象工厂 / 建造者 / 原型
- 结构型：适配器 / 组合 / 装饰器 / 代理 / 享元 / 外观 / 桥接
- 行为型：迭代器 / 模板方法 / 策略 / 命令 / 状态 / 责任链 / 备忘录 / 观察者 / 访问者 / 中介者 / 解释器

### 4.3 Redis

- Redis 基础 / 缓存概念
- 本地缓存：Caffeine
- 多级缓存
- Redis 分布式缓存
  - 数据类型 / 常用操作
  - Java 操作：Spring Boot Redis Template / Redisson
  - 主从模型搭建 / 哨兵集群搭建 / 日志持久化
- 缓存应用场景：数据共享 / 单点登录 / 计数器 / 限流 / 点赞 / 实时排行榜 / 分布式锁
- 缓存常见问题：缓存雪崩 / 缓存击穿 / 缓存穿透 / 缓存更新一致性
- 相关技术：Memcached / Ehcache

### 4.4 消息队列

- 消息队列的作用
- RabbitMQ：生产消费模型 / 交换机模型 / 死信队列 / 延迟队列 / 消息持久化 / Java 操作 / 集群搭建
- 相关技术：Kafka / ActiveMQ / TubeMQ / RocketMQ

### 4.5 Nginx

- 作用 / 正向代理 / 反向代理（负载均衡）
- 常用命令 / 配置 / 动静分离 / 集群搭建
- 相关技术：HAProxy / Apache

### 4.6 Netty 网络编程

- IO 模型：BIO / NIO
- Channel / Buffer / Selector
- Netty 模型 / WebSocket 编程
- 相关技术：Vertx

### 4.7 微服务

- Dubbo
  - 架构演进 / RPC / Zookeeper
  - 服务提供者 / 服务消费者 / 项目搭建
  - 相关技术：DubboX
- Spring Cloud
  - 子父工程 / 服务注册和发现
  - 注册中心：Eureka / Zookeeper / Consul
  - Ribbon 负载均衡 / Feign 服务调用
  - Hystrix 服务限流/降级/熔断 / Resilience4j 容错
  - Gateway（Zuul）微服务网关
  - Config 分布式配置中心 / 分布式服务总线
  - Sleuth + Zipkin 分布式链路追踪
- Spring Cloud Alibaba
  - Nacos 注册/配置中心 / OpenFeign 服务调用
  - Sentinel 流控 / Seata 分布式事务
- 接口管理
  - Swagger 接口文档 / Postman 接口测试
  - 相关技术：YApi / ShowDoc

### 4.8 容器

- Docker
  - 容器概念 / 镜像 / 部署服务 / Dockerfile
  - Docker Compose / Docker Machine / Docker Swarm / 多阶段构建
- K8S（Kubernetes）
  - 架构 / 组件 / 对象
  - 工作负载：Pod / Pod 生命周期 / Pod 安全策略
  - 部署应用 / 服务：Ingress
  - Kubectl 命令行 / 集群管理
  - 相关技术：Apache Mesos / Mesosphere

### 4.9 CI/CD

- CI/CD 概念 / CI/CD 平台使用
- 相关技术：Jenkins / GitLab / 微信云托管

## 阶段 5：项目实战

（无独立知识点列表）

## 阶段 6：Java 高级

### 6.1 并发编程

- 传统并发
  - 线程和进程 / 线程状态 / 并行和并发 / 同步和异步
  - Synchronized / Volatile / Lock / 死锁 / 可重入锁
  - 线程安全 / 线程池 / JUC / AQS / Fork Join / CAS
- 新特性：Virtual Threads / Structured Concurrency

### 6.2 JVM

- JVM 内存结构 / JVM 生命周期 / 主流虚拟机
- Java 代码执行流程
- 类加载：类加载器 / 加载过程 / 双亲委派机制
- 垃圾回收：回收器 / 回收策略 / 回收算法 / StopTheWorld
- 字节码 / 内存分配和回收
- JVM 性能调优：分析方法 / 常用工具 / 参数设置
- Java 探针 / 线上故障分析

### 6.3 Java 高级知识

- 动态代理 / Java 探针 / 字节码 / UnSafe 类 / 协程/纤程

### 6.4 架构设计

- 分布式
  - 分布式理论：CAP / BASE
  - 分布式缓存：Redis / Memcached / Etcd
  - 一致性算法：Raft / Paxos / 一致性哈希
  - 分布式事务
    - 解决方案：2PC / 3PC / TCC / 本地消息表 / MQ 事务消息 / 最大努力通知
    - LCN 框架
  - 分布式 ID 生成：Leaf
  - 分布式任务调度：XXL-JOB / elastic-job
  - 分布式服务调用：trpc
  - 分布式存储：HDFS / Ceph
  - 分布式数据库：TiDB / OceanBase
  - 分布式文件系统：HDFS
  - 分布式协调：Zookeeper
  - 分布式监控：Prometheus / Zabbix
  - 分布式消息队列：RabbitMQ / Kafka / Apache Pulsar
  - 分布式日志收集：Elastic Stack / Loki
  - 分布式搜索引擎：Elasticsearch
  - 分布式链路追踪：Apache SkyWalking
  - 分布式配置中心：Apollo / Nacos
- 高可用
  - 限流 / 降级熔断
  - 冷备 / 双机热备 / 同城双活 / 异地双活 / 异地多活 / 容灾备份
- 高并发
  - 数据库：分库分表（MyCat / ShardingSphere）/ 读写分离
  - 缓存：雪崩 / 击穿 / 穿透
  - 负载均衡：均衡算法 / 软硬件负载均衡（2/3/4/7 层）
- 服务网格：Istio（流量管理 / 安全性 / 可观测性）/ Envoy
- DDD 领域驱动设计
  - 优势 / 适用场景
  - 核心概念：领域模型分类 / 子域划分 / 限界上下文 / 实体和值对象 / 聚合设计 / 领域事件
  - DDD 实践
- 其他：Sidecar / Serverless / 云原生

### 6.5 其他技术

- 热数据探测：京东 HotKey
- 数据库流水订阅：阿里 Canal
- 监控告警 / 应用安全 / 故障演练 / 流量回放

## 阶段 7：Java 求职

（无独立知识点列表）

## 阶段 8：持续学习

### 8.1 框架源码

- Spring / SpringBoot / SpringMVC / MyBatis
- Netty / Dubbo / SpringCloud

### 8.2 计算机原理

- 《算法导论》/《现代操作系统》/《深入理解计算机系统》
- 《计算机网络：自顶向下方法》/《计算机程序的构造和解释》/《数据库系统概论》

### 8.3 数据库/中间件/分布式

- 数据库：MySQL / PostgreSQL
- 缓存：Redis
- 队列：Apache Kafka / Apache Pulsar
- 搜索引擎：Elasticsearch / logstash / kibana / beats
- 容器：Docker / K8S

### 8.4 解决方案

- 广告系统 / 电商系统 / 搜索系统 / 支付转账
- 游戏后台 / 即时通讯 / 社交系统
- CMS 系统 / ERP 系统 / OA 系统
- 代码生成 / 权限管理 / 秒杀活动

### 8.5 大数据

- 5V 特点 / Hadoop / HDFS / MapReduce
- Spark / Flink / Storm / Hive / HBase
- Druid / Kylin / Pig / Mahout

### 8.6 前沿技术

- 云原生：Quasar Framework
- 服务网格：Istio
- ZGC 垃圾回收器
