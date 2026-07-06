# MySQL 安装与基本操作（MySQL Installation and Basic Operations）

> 📌 **适用版本**：MySQL 8.0+
> 📖 **前置要求**：无

---

## 1. MySQL 安装与配置

### 「为什么需要它」

> 💡 **为什么需要 MySQL 安装与配置？**

任何涉及数据持久化存储的应用（如用户系统、电商平台、内容管理系统）都需要一个数据库来存储和管理数据。MySQL 是目前最流行的开源关系型数据库管理系统（RDBMS），安装并正确配置它是使用 MySQL 的第一步。

### 「怎么用」

#### 1.1 安装 MySQL

**Windows 安装**：
- 访问 MySQL 官网 https://dev.mysql.com/downloads/ 下载 MySQL Community Server
- 选择 MSI Installer 安装包
- 运行安装程序，选择 "Developer Default" 安装类型
- 设置 root 用户密码（务必牢记）
- 选择 "Use Legacy Authentication Method"（兼容旧客户端）
- 完成安装后，确保 MySQL 服务已启动

**macOS 安装**：
- 使用 Homebrew 安装：`brew install mysql`
- 安装后启动服务：`brew services start mysql`

**Linux（Ubuntu/Debian）安装**：
```bash
sudo apt update
sudo apt install mysql-server
sudo systemctl start mysql
```

#### 1.2 初始安全配置

安装完成后，建议运行安全配置脚本：
```bash
sudo mysql_secure_installation
```
根据提示设置密码强度、删除匿名用户、禁止远程 root 登录等。

### 「试一试」

```sql
-- 安装完成后，以 root 用户登录 MySQL
mysql -u root -p

-- 查看 MySQL 版本信息，确认安装成功
SELECT VERSION();
-- 输出：8.0.xx（具体版本号）
```

### 「⚠️ 常见坑」

- **坑 1：忘记 root 密码** — 可通过 `--skip-grant-tables` 模式重启 MySQL 重置密码，但建议安装后立刻将密码记录在安全位置
- **坑 2：MySQL 服务启动失败** — 通常是端口（默认 3306）被占用或配置文件错误。检查：`netstat -an | grep 3306`
- **坑 3：安装时选择 "Strong Password Encryption" 后旧客户端无法连接** — 建议初学者选择 "Legacy Authentication Method"

### 进阶说明

- MySQL 支持多种存储引擎（Storage Engine），默认使用 InnoDB。不同引擎在事务支持、锁机制上有差异，初学者用默认即可。
- 配置文件 `my.ini`（Windows）或 `my.cnf`（Linux/macOS）可以调整字符集、缓冲区大小等参数。

---

## 2. 常用命令——连接数据库、查看数据库列表、切换数据库

### 「为什么需要它」

> 💡 **为什么需要这些常用命令？**

安装好 MySQL 后，实际使用中的第一步就是连接数据库、查看有哪些库、然后进入目标数据库进行操作。这些是最基础的操作命令，类似于打开文件管理器浏览文件夹。

### 「怎么用」

#### 2.1 连接数据库

```bash
mysql -u 用户名 -p
```
输入密码后进入 MySQL 命令行交互界面。常用参数：
- `-h 主机地址`：连接远程服务器
- `-P 端口号`：指定端口（默认 3306）

#### 2.2 查看数据库列表

```sql
SHOW DATABASES;
```
列出当前 MySQL 实例中所有的数据库（包括 `mysql`、`information_schema` 等系统库）。

#### 2.3 切换数据库

```sql
USE 数据库名;
```
将当前会话的操作上下文切换到指定数据库。

### 「试一试」

```sql
-- 首先连接 MySQL（在终端执行）
-- mysql -u root -p

-- 查看当前有哪些数据库
SHOW DATABASES;
-- 输出示例：
-- +--------------------+
-- | Database           |
-- +--------------------+
-- | information_schema |
-- | mysql              |
-- | performance_schema |
-- | sys                |
-- +--------------------+

-- 切换到 mysql 系统数据库
USE mysql;

-- 查看当前选中的数据库
SELECT DATABASE();
-- 输出：mysql
```

### 「⚠️ 常见坑」

- **坑 1：连接时提示 "Access denied for user"** — 用户名或密码错误。检查是否输入正确，注意 MySQL 用户名区分大小写
- **坑 2：忘记 USE 切换到目标数据库后直接执行查询报错** — 没有选择数据库时，SQL 操作会报 "No database selected" 错误
- **坑 3：分号是 SQL 语句的结束符** — 忘记加分号时 MySQL 会认为语句未完成，一直等待输入

### 进阶说明

- 可以用 `\q` 或 `exit` 退出 MySQL 命令行
- `mysql -u root -p -e "SHOW DATABASES;"` 可以在不进入交互模式的情况下直接执行一条 SQL

---

## 3. 数据库操作——CREATE DATABASE / DROP DATABASE / USE

### 「为什么需要它」

> 💡 **为什么需要数据库操作？**

在实际项目中，你需要为每个独立的应用创建单独的数据库来隔离数据。创建后还要能删除不再使用的数据库释放空间。这些是数据库级别的基础管理操作。

### 「怎么用」

#### 3.1 创建数据库

```sql
CREATE DATABASE 数据库名;
```
最简形式。可添加选项：
```sql
CREATE DATABASE 数据库名 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
- `CHARACTER SET`：指定字符集
- `COLLATE`：指定排序规则

生产环境建议显式指定 `utf8mb4` 字符集以支持完整的 Unicode（包括 emoji）。

#### 3.2 删除数据库

```sql
DROP DATABASE 数据库名;
```
⚠️ **危险操作**，删除后数据无法恢复。建议先备份。

安全写法（避免误删不存在的数据库报错）：
```sql
DROP DATABASE IF EXISTS 数据库名;
```

#### 3.3 使用数据库

```sql
USE 数据库名;
```

### 「试一试」

```sql
-- 创建名为 my_shop 的数据库，使用 utf8mb4 字符集
CREATE DATABASE my_shop CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- 输出：Query OK, 1 row affected

-- 查看确认数据库已创建
SHOW DATABASES;
-- 输出列表中应包含 my_shop

-- 切换到 my_shop 数据库
USE my_shop;
-- 输出：Database changed

-- 查看当前数据库
SELECT DATABASE();
-- 输出：my_shop

-- 删除数据库（谨慎操作）
DROP DATABASE IF EXISTS my_shop;
-- 输出：Query OK, 0 rows affected
```

### 「⚠️ 常见坑」

- **坑 1：删除数据库后无法撤销** — DROP DATABASE 不会放入回收站，数据永久丢失。生产环境操作前务必备份
- **坑 2：数据库名大小写敏感问题** — 在 Linux 上 MySQL 数据库名区分大小写，Windows 上不区分。建议统一使用小写命名
- **坑 3：字符集未指定导致中文乱码** — 默认字符集可能是 `latin1`，存储中文会报错或乱码。创建数据库时务必指定 `utf8mb4`（比 `utf8` 更完整，`utf8` 在 MySQL 中实际只能存 3 字节 UTF-8）

### 进阶说明

- `CREATE SCHEMA` 和 `CREATE DATABASE` 在 MySQL 中是等价的
- 可以使用 `ALTER DATABASE` 修改已有数据库的字符集和排序规则

---

## 4. 数据表操作——CREATE TABLE / ALTER TABLE / DROP TABLE

### 「为什么需要它」

> 💡 **为什么需要数据表操作？**

数据库只是一个容器，真正的数据是存储在表（Table）里的。表由行和列组成，类似于 Excel 工作表。你需要会创建表来定义数据的结构、修改表以适应需求变化、删除不再需要的表。

### 「怎么用」

#### 4.1 创建表

```sql
CREATE TABLE 表名 (
    列名1 数据类型 约束,
    列名2 数据类型 约束,
    ...
);
```

最简单的示例：
```sql
CREATE TABLE students (
    id INT,
    name VARCHAR(50),
    age INT
);
```

#### 4.2 修改表

```sql
ALTER TABLE 表名 ADD 列名 数据类型;       -- 添加新列
ALTER TABLE 表名 MODIFY 列名 新数据类型;   -- 修改列的数据类型
ALTER TABLE 表名 DROP COLUMN 列名;        -- 删除列
ALTER TABLE 表名 RENAME TO 新表名;         -- 重命名表
```

#### 4.3 删除表

```sql
DROP TABLE 表名;
-- 或安全写法
DROP TABLE IF EXISTS 表名;
```

### 「试一试」

```sql
-- 先创建并使用一个练习数据库
CREATE DATABASE test_db CHARACTER SET utf8mb4;
USE test_db;

-- 创建 students 表
CREATE TABLE students (
    id INT,
    name VARCHAR(50),
    age INT,
    grade VARCHAR(10)
);
-- 输出：Query OK, 0 rows affected

-- 查看表结构
DESC students;
-- 输出：
-- +-------+-------------+------+-----+---------+-------+
-- | Field | Type        | Null | Key | Default | Extra |
-- +-------+-------------+------+-----+---------+-------+
-- | id    | int         | YES  |     | NULL    |       |
-- | name  | varchar(50) | YES  |     | NULL    |       |
-- | age   | int         | YES  |     | NULL    |       |
-- | grade | varchar(10) | YES  |     | NULL    |       |
-- +-------+-------------+------+-----+---------+-------+

-- 给表添加一个 email 列
ALTER TABLE students ADD email VARCHAR(100);
-- 输出：Query OK, 0 rows affected

-- 再次查看表结构，确认列已添加
DESC students;

-- 删除表
DROP TABLE IF EXISTS students;
-- 输出：Query OK, 0 rows affected

-- 清理：删除练习数据库
DROP DATABASE IF EXISTS test_db;
```

### 「⚠️ 常见坑」

- **坑 1：重复创建同名表报错** — 如果表已存在再执行 `CREATE TABLE` 会报错。可以用 `CREATE TABLE IF NOT EXISTS` 来避免
- **坑 2：DROP TABLE 删除整个表及其所有数据** — 和 DROP DATABASE 一样不可恢复。ALTER TABLE 误删列（DROP COLUMN）也会永久丢失该列数据
- **坑 3：表名和列名不建议使用 SQL 关键字** — 如 `order`、`group`、`select` 是保留字，如果必须使用，需要加反引号包裹：`` `order` ``

### 进阶说明

- `TRUNCATE TABLE 表名` 可以快速清空表中所有数据，但保留表结构。比 `DELETE FROM 表名`（逐行删除）快得多
- 可以用 `SHOW TABLES` 查看当前数据库中的所有表

---

## 5. MySQL 数据类型

### 「为什么需要它」

> 💡 **为什么需要了解数据类型？**

创建表时必须为每一列指定数据类型（Data Type），它决定了这一列能存什么格式的数据、占多少存储空间、能做哪些运算。选错数据类型会导致数据错误或存储浪费。例如用字符串类型存整数的列，排序时 "10" 会排在 "2" 前面。

### 「怎么用」

MySQL 常用数据类型分为以下几类：

#### 5.1 整数类型

| 类型 | 存储字节 | 取值范围（有符号） |
|------|----------|---------------------|
| TINYINT | 1 | -128 ~ 127 |
| SMALLINT | 2 | -32768 ~ 32767 |
| MEDIUMINT | 3 | -8388608 ~ 8388607 |
| INT 或 INTEGER | 4 | -2147483648 ~ 2147483647 |
| BIGINT | 8 | -9223372036854775808 ~ 9223372036854775807 |

实际开发中，用户 ID、订单号常用 `INT` 或 `BIGINT`；状态码、年龄可用 `TINYINT`。

如果需要无符号（禁止负值，正数范围翻倍），使用 `INT UNSIGNED`。

#### 5.2 浮点类型

| 类型 | 说明 |
|------|------|
| FLOAT(M, D) | 单精度浮点数，约 7 位有效数字 |
| DOUBLE(M, D) | 双精度浮点数，约 15 位有效数字 |
| DECIMAL(M, D) | 定点数，精确存储，M 是总位数，D 是小数位数 |

金额计算务必使用 **DECIMAL**，因为 FLOAT/DOUBLE 有精度误差：
```sql
-- 整数相加不会有精度问题，但浮点类型计算可能出现小数误差
price DECIMAL(10, 2)  -- 10 位总长度，其中 2 位小数，适合存储金额
```

#### 5.3 字符串类型

| 类型 | 说明 |
|------|------|
| CHAR(N) | 定长字符串，最多 255 字符，不够会补空格 |
| VARCHAR(N) | 变长字符串，最多 65535 字符，按实际长度存储 |
| TEXT | 长文本，最多 65535 字符 |
| MEDIUMTEXT | 中等长度文本，最多约 1600 万字符 |
| LONGTEXT | 超长文本，最多约 43 亿字符 |

对比：
- `CHAR(10)`：存 "hi" 占用 10 个字符空间（定长）
- `VARCHAR(10)`：存 "hi" 仅占用 2 个字符空间 + 1 字节长度记录（变长）
- 固定长度（如身份证号、手机号）用 CHAR；长度变化的（如用户名、邮箱）用 VARCHAR

#### 5.4 日期时间类型

| 类型 | 格式 | 范围 |
|------|------|------|
| DATE | YYYY-MM-DD | 1000-01-01 ~ 9999-12-31 |
| TIME | HH:MM:SS | -838:59:59 ~ 838:59:59 |
| DATETIME | YYYY-MM-DD HH:MM:SS | 1000-01-01 00:00:00 ~ 9999-12-31 23:59:59 |
| TIMESTAMP | YYYY-MM-DD HH:MM:SS | 1970-01-01 00:00:01 ~ 2038-01-19 03:14:07 |
| YEAR | YYYY | 1901 ~ 2155 |

对比：
- DATETIME 范围大，不受时区影响，适合记录固定时间（如用户生日）
- TIMESTAMP 存储时间戳，受时区影响，适合记录操作时间（如订单创建时间）

📖 **知识扩展：BOOLEAN 类型**

MySQL 没有真正的 BOOLEAN 类型，`BOOL` 和 `BOOLEAN` 实际上是 `TINYINT(1)` 的别名，存储时会转为 0（false）或 1（true）。

📖 **知识扩展：ENUM 和 SET 类型**

- ENUM：枚举类型，列值只能从预定义列表中选择一个，如 `gender ENUM('male', 'female')`
- SET：集合类型，列值可以从预定义列表中选择零个或多个，如 `hobbies SET('reading', 'sports', 'music')`
这两个类型在标准入门教程中经常出现，适合有限选项的场景。

### 「试一试」

```sql
-- 创建一个测试表，涵盖常用数据类型
CREATE TABLE data_type_demo (
    id INT UNSIGNED,                        -- 无符号整数
    username VARCHAR(50),                   -- 变长字符串，用户名
    score FLOAT,                            -- 浮点分数
    price DECIMAL(10, 2),                   -- 定点数，商品价格
    birth_date DATE,                        -- 日期，出生日期
    created_at DATETIME,                    -- 日期时间，创建时间
    description TEXT                        -- 长文本，描述
) CHARACTER SET utf8mb4;

-- 查看表结构
DESC data_type_demo;
-- 输出：显示所有列及其数据类型

-- 插入测试数据
INSERT INTO data_type_demo VALUES (
    1,
    '张三',
    95.5,
    199.99,
    '2000-01-15',
    '2025-07-04 10:30:00',
    '这是一段测试描述文本，用于演示 TEXT 类型的用法'
);
-- 输出：Query OK, 1 row affected

-- 查询验证
SELECT * FROM data_type_demo;
-- 输出：
-- +------+----------+-------+--------+------------+---------------------+--------------------------------------------------+
-- | id   | username | score | price  | birth_date | created_at          | description                                      |
-- +------+----------+-------+--------+------------+---------------------+--------------------------------------------------+
-- |    1 | 张三     |  95.5 | 199.99 | 2000-01-15 | 2025-07-04 10:30:00 | 这是一段测试描述文本，用于演示 TEXT 类型的用法   |
-- +------+----------+-------+--------+------------+---------------------+--------------------------------------------------+

-- 清理
DROP TABLE data_type_demo;
```

### 「⚠️ 常见坑」

- **坑 1：用 FLOAT/DOUBLE 存金额导致计算误差** — 0.1 + 0.2 在浮点数中不等于 0.3。金额字段务必使用 DECIMAL 类型
- **坑 2：VARCHAR 长度随意设很大** — VARCHAR 虽然有弹性，总行大小有限制（最大 65535 字节）。应根据业务合理设定长度
- **坑 3：TIMESTAMP 存在 2038 年问题** — 其范围只能到 2038-01-19。如果系统需要长期运行，建议使用 DATETIME 代替
- **坑 4：混用 utf8 和 utf8mb4** — MySQL 的 `utf8` 字符集实际上是阉割版（最多 3 字节），不能存储 emoji 和一些生僻汉字。务必使用 `utf8mb4`

### 进阶说明

- MySQL 8.0+ 引入了 `JSON` 原生类型，适合存储半结构化数据
- 选择数据类型时应遵循最小原则：能用 TINYINT 就不用 INT，能省存储空间并提升查询效率
- 在生产环境中，列类型变更（ALTER MODIFY）可能锁表和重建整个表，大数据量表要谨慎操作

---

## ✅ 你已经学会了什么

- [ ] 我能在自己的电脑上安装并启动 MySQL
- [ ] 我能使用 `mysql -u root -p` 连接数据库
- [ ] 我能用 `SHOW DATABASES` 查看数据库列表，用 `USE` 切换数据库
- [ ] 我能用 `CREATE DATABASE` 创建数据库并指定 utf8mb4 字符集
- [ ] 我能用 `DROP DATABASE` 删除数据库（并理解其危险性）
- [ ] 我能用 `CREATE TABLE` 创建数据表
- [ ] 我能用 `ALTER TABLE` 添加、修改、删除列
- [ ] 我能用 `DROP TABLE` 删除数据表
- [ ] 我理解整数类型（TINYINT、INT、BIGINT）的区别和使用场景
- [ ] 我知道为什么金额要用 DECIMAL 而非 FLOAT
- [ ] 我理解 CHAR 和 VARCHAR 的区别
- [ ] 我知道 DATETIME 和 TIMESTAMP 的使用区别
- [ ] 我知道创建数据库时应该指定 utf8mb4 字符集
- [ ] 我理解了 MySQL 常用数据类型的分类和选型原则

---

## 📚 延伸阅读

- 想深入了解：搜索 "MySQL 8.0 Reference Manual" 官方文档
- 相关知识点：MySQL 数据操作入门（CRUD）（见下一文件 `06-MySQL数据操作入门.md`）
- 实战方向：设计一个电商系统的数据库表结构（用户表、商品表、订单表）
- 学习建议：安装 MySQL Workbench 或使用 DBeaver 等图形化工具辅助学习
