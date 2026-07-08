# MySQL基础、SQL与表设计（MySQL Basics, SQL and Schema Design）

> 📌 **适用版本**：MySQL 8.0/8.4 LTS 为主；兼顾 PostgreSQL 入门迁移视角。
> 🎯 **学习优先级**：必学：企业 Java 后端几乎一定会读写关系型数据库。
> 📖 **前置要求**：建议先看 02_Java编程基础.md，能理解变量、对象、集合和异常处理。

---

## 基本概念（Basic Concepts）

> 💡 **为什么需要基本概念？**

写业务代码前要知道数据库（Database）、表（Table）、行（Row）、列（Column）和 SQL 分别是什么。否则看到“用户表”“订单表”“字段类型”“主键冲突”时，只能跟着框架报错猜问题。

### 怎么用

关系型数据库管理系统（Relational Database Management System, RDBMS）用表保存结构化数据。一个数据库通常包含多张表，表由列定义结构，由行保存具体记录。MySQL 是常见 RDBMS，SQL（Structured Query Language）是操作关系型数据库的语言。Java 项目常通过 JDBC、MyBatis 或 JPA 发送 SQL 到数据库。

### 试一试

```sql
CREATE DATABASE demo; -- 创建名为 demo 的数据库
USE demo; -- 切换到 demo 数据库
SELECT DATABASE(); -- 查看当前数据库
```

预期效果：最后一行返回 `demo`。

### ⚠️ 常见坑

- **坑 1：把 MySQL 和 SQL 混用** — MySQL 是数据库软件，SQL 是语言；PostgreSQL、Oracle 也使用 SQL。
- **坑 2：表名字段名随意命名** — 命名应稳定、清晰、避免保留字；常用小写加下划线。
- **坑 3：忽略字符集** — 中文项目建议明确 `utf8mb4`，避免 emoji 或生僻字存储失败。

### 进阶说明

补充说明：对照 MySQL 官方教程和数据库系统入门大纲，初学者还应理解实例（Instance）、模式（Schema）和连接（Connection），这些概念会在权限、迁移和连接池中反复出现。

## MySQL 搭建（MySQL Installation）

> 💡 **为什么需要 MySQL 搭建？**

只有会本地搭建数据库，才能独立练 SQL、复现问题和连接 Java 程序。线上数据库通常由平台提供，但开发环境仍需要自己理解端口、账号、库和初始化脚本。

### 怎么用

学习阶段推荐用 Docker 或官方安装包。Docker 方式干净、可重复，适合练习；官方安装包更贴近传统服务器环境。搭建后要确认服务启动、端口 `3306` 监听、root 密码、字符集和时区。生产环境不应直接使用弱密码 root 账号给应用连接，而应创建最小权限用户。

### 试一试

```shell
docker run --name mysql-demo -e MYSQL_ROOT_PASSWORD=123456 -p 3306:3306 -d mysql:8.4  # 启动 MySQL
docker exec -it mysql-demo mysql -uroot -p123456 -e "SELECT VERSION();"              # 查询版本
```

预期效果：输出 MySQL 8.4 版本号。若本机已有 3306 占用，需要换端口。

### ⚠️ 常见坑

- **坑 1：端口被占用** — 本机已有 MySQL 时 Docker 映射会失败；可用 `-p 3307:3306`。
- **坑 2：应用连 root** — root 权限过大；应给应用单独建账号并限制数据库权限。
- **坑 3：忘记持久化数据卷** — 容器删除后数据可能丢失；练习可接受，长期环境要挂载卷。

### 进阶说明

Windows、macOS、Linux 的安装路径不同，但核心检查点一样：服务状态、端口、账号、字符集、时区、数据目录和备份方式。

## DDL（Data Definition Language）

> 💡 **为什么需要 DDL？**

业务需求变化时，经常要创建用户表、增加订单状态字段或修改索引。DDL 用来定义数据库结构，是表设计和迁移脚本的基础。

### 怎么用

DDL（Data Definition Language）包括 `CREATE`、`ALTER`、`DROP`、`TRUNCATE` 等。初学时先掌握创建表、增加列、修改列和删除表。生产环境执行 DDL 要谨慎，因为大表结构变更可能锁表、耗时长或导致应用不兼容。团队通常使用 Flyway、Liquibase 或平台工单管理 DDL。

### 试一试

```sql
CREATE TABLE user_account ( -- 创建用户账号表
  id BIGINT PRIMARY KEY, -- 主键
  username VARCHAR(50) NOT NULL, -- 用户名不能为空
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP -- 创建时间默认当前时间
); -- 表定义结束
DESC user_account; -- 查看表结构
```

预期效果：看到 `id`、`username`、`created_at` 三列。

### ⚠️ 常见坑

- **坑 1：生产直接 `DROP`** — 删除表不可轻易恢复；要先备份并走审核。
- **坑 2：字段类型过大或过小** — `VARCHAR(5000)` 会浪费并影响索引，过小又截断业务数据。
- **坑 3：忽略默认值和非空约束** — 新增非空列时，旧数据需要默认值或补数据。

### 进阶说明

MySQL 8 支持部分 Online DDL，但不是所有变更都无锁；执行前应查看版本、表大小和变更算法。

## DML（Data Manipulation Language）

> 💡 **为什么需要 DML？**

新增用户、修改库存、删除无效 token，本质上都是改变表中的行。DML 是业务写操作的直接表达。

### 怎么用

DML（Data Manipulation Language）主要包括 `INSERT`、`UPDATE`、`DELETE`。写 DML 时要明确目标表、字段、条件和影响行数。`UPDATE`、`DELETE` 必须带可靠 `WHERE` 条件，生产环境最好先用 `SELECT` 验证命中范围。批量写入要考虑事务、索引维护和锁影响。

### 试一试

```sql
INSERT INTO user_account(id, username) VALUES (1, 'alice'); -- 插入一行
UPDATE user_account SET username = 'alice01' WHERE id = 1; -- 按主键更新
DELETE FROM user_account WHERE id = 1; -- 按主键删除
```

预期效果：插入、更新、删除各影响 1 行。

### ⚠️ 常见坑

- **坑 1：忘记 `WHERE`** — `UPDATE` 或 `DELETE` 会影响全表；生产应开启安全更新或先预览。
- **坑 2：把物理删除当默认选择** — 重要业务常用逻辑删除字段保留审计。
- **坑 3：批量写入太大** — 单事务过大会占用 undo、锁和复制带宽；应分批。

### 进阶说明

MySQL 的 `INSERT ... ON DUPLICATE KEY UPDATE` 可做简单 upsert，但要理解唯一键冲突和影响行数语义。

## DQL（Data Query Language）

> 💡 **为什么需要 DQL？**

接口返回列表、后台导出报表、排查一条订单状态，都要从数据库查询数据。DQL 是后端最常写、也最容易影响性能的 SQL 类型。

### 怎么用

DQL（Data Query Language）主要是 `SELECT`。常用结构包括选择列、`WHERE` 过滤、`ORDER BY` 排序、`LIMIT` 分页、`GROUP BY` 聚合、`JOIN` 关联。初学者应先写清楚“要哪些列、从哪张表、条件是什么、排序是什么”，避免无意识 `SELECT *`。

### 试一试

```sql
INSERT INTO user_account(id, username) VALUES (2, 'bob'); -- 准备数据
SELECT id, username FROM user_account WHERE id = 2; -- 查询指定列
SELECT COUNT(*) AS total FROM user_account; -- 统计总行数
```

预期效果：第一条查询返回 `bob`，第二条返回当前表行数。

### ⚠️ 常见坑

- **坑 1：滥用 `SELECT *`** — 会增加网络传输和对象映射成本；应只查需要列。
- **坑 2：分页只写 `LIMIT` 不写稳定排序** — 结果顺序可能抖动；分页要有确定 `ORDER BY`。
- **坑 3：在索引列上套函数** — 可能导致索引失效；应改写条件或增加生成列。

### 进阶说明

复杂查询要会看执行计划（Execution Plan）。本文件先掌握语义，索引与优化在 14 文件深入。

## DCL（Data Control Language）

> 💡 **为什么需要 DCL？**

数据库账号不能都用 root。DCL 用于授权和回收权限，能把“应用只能访问自己的库”落到实际控制。

### 怎么用

DCL（Data Control Language）包括 `GRANT`、`REVOKE`。开发环境可用较宽权限，生产环境应最小权限：应用账号只拥有需要的 `SELECT`、`INSERT`、`UPDATE`、`DELETE`，迁移账号才拥有 DDL 权限。授权还要限制来源主机，例如只允许内网网段连接。

### 试一试

```sql
CREATE USER 'app_user'@'%' IDENTIFIED BY 'StrongPass123!'; -- 创建应用用户
GRANT SELECT, INSERT ON demo.* TO 'app_user'@'%'; -- 授予读写部分权限
SHOW GRANTS FOR 'app_user'@'%'; -- 查看授权结果
```

预期效果：能看到 `app_user` 对 `demo` 库的授权语句。

### ⚠️ 常见坑

- **坑 1：所有环境共用账号** — 测试账号泄漏可能影响生产；环境应隔离。
- **坑 2：授权过大** — 应用不应拥有 `DROP`、`GRANT OPTION` 等高危权限。
- **坑 3：忘记来源限制** — `'user'@'%'` 允许任意来源，生产应收紧到固定网段。

### 进阶说明

MySQL 8 的角色（Role）可集中管理权限；多人共用数据库时比给每个账号重复授权更清晰。

## 主键（Primary Key）

> 💡 **为什么需要主键？**

每条业务记录都需要稳定身份，比如用户 ID、订单 ID。主键（Primary Key）保证一行数据可被唯一定位，是关联、更新和删除的核心依据。

### 怎么用

主键必须唯一且非空。常见选择有自增 ID、雪花算法 ID、UUID 和业务自然键。后端业务表通常推荐使用无业务含义的代理主键（Surrogate Key），例如 `BIGINT`，因为手机号、邮箱等自然键可能变化。主键还会自动建立索引，影响查询和关联性能。

### 试一试

```sql
CREATE TABLE product ( -- 创建商品表
  id BIGINT PRIMARY KEY, -- 商品主键
  name VARCHAR(50) NOT NULL -- 商品名称
); -- 表结束
INSERT INTO product(id, name) VALUES (1, 'book'); -- 插入商品
```

预期效果：插入成功；再次插入 `id=1` 会主键冲突。

### ⚠️ 常见坑

- **坑 1：用可变业务字段做主键** — 手机号、邮箱可能变更；更适合唯一索引。
- **坑 2：UUID 字符串直接做聚簇主键** — 随机写入可能导致页分裂；可考虑有序 ID。
- **坑 3：没有主键** — 更新、删除、复制和 ORM 映射都会变麻烦。

### 进阶说明

InnoDB 表按主键组织数据，主键选择会影响二级索引大小和插入局部性。

## 外键（Foreign Key）

> 💡 **为什么需要外键？**

订单必须属于某个用户，订单明细必须属于某个订单。外键（Foreign Key）用于表达表之间的引用关系，防止出现孤儿数据。

### 怎么用

外键在数据库层保证引用完整性（Referential Integrity）。例如 `order.user_id` 引用 `user.id`，删除用户前要处理关联订单。互联网项目有时不用数据库外键，而在应用层维护关系，原因是高并发、大规模变更和分库分表会让外键约束难以管理；但学习阶段必须理解外键语义。

### 试一试

```sql
CREATE TABLE app_user (id BIGINT PRIMARY KEY); -- 创建用户表
CREATE TABLE app_order ( -- 创建订单表
  id BIGINT PRIMARY KEY, -- 订单主键
  user_id BIGINT NOT NULL, -- 关联用户
  FOREIGN KEY (user_id) REFERENCES app_user(id) -- 定义外键
); -- 表结束
```

预期效果：订单表创建成功；插入不存在的 `user_id` 会失败。

### ⚠️ 常见坑

- **坑 1：完全不知道关系存在** — 不建外键也要在设计文档和代码中明确关联关系。
- **坑 2：级联删除误伤数据** — `ON DELETE CASCADE` 方便但危险；要谨慎使用。
- **坑 3：分库分表后依赖外键** — 跨库外键通常不可行；需要应用层保证一致性。

### 进阶说明

外键适合强一致、规模可控的系统；高并发互联网系统常以应用约束、异步校验和数据治理替代数据库外键。

## 唯一约束（Unique Constraint）

> 💡 **为什么需要唯一约束？**

用户名、邮箱、订单号通常不能重复。唯一约束（Unique Constraint）让数据库兜底保证业务唯一性，避免并发请求绕过应用层检查。

### 怎么用

唯一约束可建在单列或多列上。应用层可以先查重提升用户体验，但最终必须依赖数据库唯一约束防止并发重复。常见设计是 `UNIQUE KEY uk_user_email(email)` 或组合唯一键 `tenant_id + code`。

### 试一试

```sql
CREATE TABLE tenant_user ( -- 创建租户用户表
  id BIGINT PRIMARY KEY, -- 主键
  tenant_id BIGINT NOT NULL, -- 租户 ID
  email VARCHAR(100) NOT NULL, -- 邮箱
  UNIQUE KEY uk_tenant_email (tenant_id, email) -- 租户内邮箱唯一
); -- 表结束
```

预期效果：同一租户不能插入重复邮箱，不同租户可使用同一邮箱。

### ⚠️ 常见坑

- **坑 1：只在代码里查重** — 并发下两个请求可能同时通过检查；数据库唯一约束必须兜底。
- **坑 2：忽略 NULL 语义** — MySQL 唯一索引允许多个 NULL；需要非空时加 `NOT NULL`。
- **坑 3：组合唯一键顺序随意** — 顺序会影响索引使用；要结合查询条件设计。

### 进阶说明

唯一约束在 MySQL 中通常通过唯一索引实现，因此既保证约束，也可能被查询优化器使用。

## 非空约束（Not Null Constraint）

> 💡 **为什么需要非空约束？**

如果订单金额、用户 ID、创建时间允许为空，业务代码就要到处判断 `null`，统计结果也容易错误。非空约束（NOT NULL）让关键字段必须有值。

### 怎么用

对业务必需字段使用 `NOT NULL`，并为可自动生成的字段设置默认值。例如创建时间可默认当前时间，状态可默认 `0`。不是所有字段都要非空，确实未知或可选的信息可以允许 NULL，但要明确语义。

### 试一试

```sql
CREATE TABLE pay_order ( -- 创建支付订单表
  id BIGINT PRIMARY KEY, -- 主键
  amount DECIMAL(10,2) NOT NULL, -- 金额不能为空
  status TINYINT NOT NULL DEFAULT 0 -- 状态默认待支付
); -- 表结束
```

预期效果：不传 `status` 时默认是 `0`，不传 `amount` 会失败。

### ⚠️ 常见坑

- **坑 1：用空字符串代替 NULL** — 空字符串和未知值语义不同；要统一规范。
- **坑 2：所有字段都允许 NULL** — 代码判断成本高，数据质量差。
- **坑 3：新增非空列无默认值** — 老数据无法满足约束；要先补数据或设置默认值。

### 进阶说明

数据库约束和 Java Bean Validation 可以配合：前者保证最终一致，后者提供更友好的请求校验错误。

## 三大范式（Three Normal Forms）

> 💡 **为什么需要三大范式？**

表设计不合理会导致一改多处、数据互相矛盾、删除一条记录丢失另一类信息。范式（Normal Form）帮助你减少冗余和更新异常。

### 怎么用

第一范式（1NF）要求字段原子，不在一个字段里塞多个值。第二范式（2NF）要求非主键字段完全依赖主键，常用于联合主键场景。第三范式（3NF）要求非主键字段不传递依赖主键，例如用户表不应冗余部门负责人电话。实际设计中先满足 3NF，再根据性能和查询需求做受控反范式。

### 试一试

```sql
CREATE TABLE department (id BIGINT PRIMARY KEY, name VARCHAR(50) NOT NULL); -- 部门表
CREATE TABLE employee ( -- 员工表
  id BIGINT PRIMARY KEY, -- 员工主键
  dept_id BIGINT NOT NULL, -- 关联部门
  name VARCHAR(50) NOT NULL -- 员工姓名
); -- 不把部门名重复存在员工表
```

预期效果：部门名只存一处，员工通过 `dept_id` 关联。

### ⚠️ 常见坑

- **坑 1：机械追求完全无冗余** — 查询频繁且稳定的字段可适度冗余，但要有同步策略。
- **坑 2：字段不原子** — 一个手机号字段塞多个号码会导致查询和校验困难。
- **坑 3：把范式当性能优化** — 范式主要解决一致性和结构问题，性能还要看索引和查询。

### 进阶说明

反范式（Denormalization）不是乱冗余，而是在读性能、报表、搜索等场景下有意识复制字段，并明确更新机制。

## 表关联设计（Relationship Design）

> 💡 **为什么需要表关联设计？**

用户和订单、学生和课程、文章和标签都有不同关系。如果关系建错，查询会复杂、数据会重复，后续扩展成本也会变高。

### 怎么用

常见关系有一对一（One-to-One）、一对多（One-to-Many）、多对多（Many-to-Many）。一对多用“多”的一方保存外键，如订单表保存 `user_id`。多对多需要中间表，如 `student_course` 保存 `student_id` 和 `course_id`。一对一通常用于拆分大表或敏感字段，如用户基础信息和用户实名信息。

### 试一试

```sql
CREATE TABLE student_course ( -- 学生课程中间表
  student_id BIGINT NOT NULL, -- 学生 ID
  course_id BIGINT NOT NULL, -- 课程 ID
  PRIMARY KEY (student_id, course_id) -- 防止重复选课
); -- 表结束
```

预期效果：同一学生不能重复选择同一课程。

### ⚠️ 常见坑

- **坑 1：多对多不用中间表** — 在一个字段存课程 ID 列表会破坏查询、索引和约束。
- **坑 2：关联表没有唯一约束** — 中间表可能重复插入，统计结果变大。
- **坑 3：过早拆表** — 一对一拆分应有明确原因，如冷热分离、安全隔离或字段过多。

### 进阶说明

表关联设计要同时考虑业务语义和查询路径。ORM 可以映射关系，但不能替代数据库结构设计。

## 持续学习中的 MySQL/PostgreSQL（MySQL and PostgreSQL）

> 💡 **为什么需要持续学习 MySQL/PostgreSQL？**

路线图后续持续学习列出 MySQL / PostgreSQL，说明你不能只会一个数据库的表面语法。企业会根据生态、事务能力、扩展、成本和历史系统选择不同 RDBMS。

### 怎么用

MySQL 适合大量 Web 业务场景，生态成熟，运维经验丰富；PostgreSQL 更强调 SQL 标准、复杂查询、扩展能力、JSONB、GIS 和高级类型。初学阶段先用 MySQL 建立关系型数据库基本功，再对比 PostgreSQL 的数据类型、索引、事务和扩展。不要把某个数据库的方言当成所有 SQL 都支持。

### 试一试

```sql
SELECT CURRENT_DATE; -- MySQL 和 PostgreSQL 都支持当前日期查询
SELECT 'mysql/postgresql' AS topic; -- 输出学习主题
```

预期效果：返回当前日期和字符串 `mysql/postgresql`。

### ⚠️ 常见坑

- **坑 1：复制 MySQL 方言到 PostgreSQL** — 例如自增、分页、JSON 函数可能不同；要查对应文档。
- **坑 2：只学图形工具** — Navicat、DBeaver 很方便，但核心仍是 SQL 和数据库原理。
- **坑 3：忽略迁移成本** — 字段类型、索引、存储过程、锁行为和大小写规则都可能影响迁移。

### 进阶说明

选型指南：简单 CRUD 和已有 MySQL 运维体系优先 MySQL；复杂 SQL、强扩展类型、GIS 或分析能力优先评估 PostgreSQL。

## ✅ 你已经学会了什么

- [ ] 我能解释数据库、表、行、列、SQL、RDBMS 的关系。
- [ ] 我能用 Docker 或安装包搭建 MySQL，并确认端口、账号和版本。
- [ ] 我能使用 DDL 创建和修改表结构。
- [ ] 我能使用 DML 插入、更新、删除数据，并避免无条件更新。
- [ ] 我能使用 DQL 查询、过滤、排序、分页和聚合数据。
- [ ] 我能用 DCL 创建账号并授予最小权限。
- [ ] 我理解主键、外键、唯一约束、非空约束各自解决的问题。
- [ ] 我能用三大范式检查表设计中的冗余和更新异常。
- [ ] 我能设计一对一、一对多、多对多表关系。
- [ ] 我知道持续学习中 MySQL 与 PostgreSQL 的主要差异和选型方向。

## 📚 延伸阅读

- 想深入了解：搜索 "MySQL 8.4 Reference Manual Tutorial"
- 想深入了解：搜索 "PostgreSQL official tutorial"
- 相关知识点：MySQL 索引、事务、锁与性能优化（见 14）
