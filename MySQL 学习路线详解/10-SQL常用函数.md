# SQL 常用函数（SQL Built-in Functions）

> 📌 **适用版本**：通用（本文件以 MySQL 8.0 为演示环境，函数名和核心行为在各主流数据库中高度一致）
> 📖 **前置要求**：建议先掌握 SELECT、WHERE 等基础查询语法；了解字符串、日期、数值等基本数据类型

---

在 SQL 的日常使用中，纯查询和分组聚合只能解决一部分问题。当你需要对字段值做转换、拼接、计算、格式化时，就需要用到 SQL 内置函数（Built-in Functions）。本文件覆盖三类最常用的内置函数：字符串函数、时间日期函数和数学函数。

理解内置函数的使用原则对写出高效 SQL 至关重要。一个常见的误区是：把所有数据转换逻辑都放在应用层（如 Python、Java 代码），而在 SQL 中只做最原始的数据读取。实际上，把适合在数据库层完成的计算（如格式化、拼接、取整）留在 SQL 中，不仅能减少网络传输的数据量，还能利用数据库引擎的优化能力提升整体效率。当然，也不是所有逻辑都适合放在 SQL 中——过于复杂的文本解析或业务规则计算，写进 SQL 会让查询语句变得难以维护。好的实践是：**轻量级格式转换和数值计算放在 SQL 层，复杂业务逻辑放在应用层**。

---

## 1. 字符串函数（String Functions）

> 💡 **为什么需要字符串函数？**

数据库中存储的文本往往是"原始数据"——全名、完整地址、未分割的编码。业务需求几乎总要求你对这些文本做处理：把姓和名拼成一条短信称呼、从完整的身份证号中提取出生年月、把旧域名批量替换为新域名。字符串函数让你在 SQL 层面直接完成这些操作，无需再写一层应用代码来处理。

字符串函数在实际开发中的使用频率极高，尤其是在数据清洗（Data Cleansing）和报表生成中。例如，导入的 CSV 数据可能带有前后空格、邮箱地址中的域名需要从旧域名批量改为新域名、用户输入的手机号缺少区号需要统一补全——这些需求如果不使用字符串函数，就需要把数据拉到应用端逐条处理，效率极低。掌握好这四种核心函数（CONCAT、SUBSTRING、REPLACE、TRIM），可以覆盖八成以上的字符串处理场景。

### CONCAT — 拼接字符串

CONCAT（Concatenate）用于将多个字符串或字段的值拼接成一个字符串。它是最常用的字符串函数。

```sql
-- 将姓和名拼接为全名，中间用空格分隔
SELECT CONCAT('张', '三') AS full_name;          -- 输出：张三

-- 拼接字段值
SELECT CONCAT(first_name, ' ', last_name) AS full_name
FROM users;

-- 拼接多个字段和常量文本
SELECT CONCAT('用户', id, '：', name) AS display
FROM users;
-- 输出示例：用户1：张三
```

> ⚠️ 注意：MySQL 的 CONCAT 如果传入 NULL，整个结果会变成 NULL。如果你想要安全的拼接（忽略 NULL 继续拼接），使用 `CONCAT_WS(separator, str1, str2, ...)` ——它会自动跳过 NULL 值。

### SUBSTRING — 截取子串

SUBSTRING（也称为 SUBSTR）用于从字符串中截取指定位置和长度的子串。典型场景：从身份证号中提取出生日期、从 URL 中提取域名。

```sql
-- 语法：SUBSTRING(str, start_position, length)
-- 注意：SQL 中字符串的起始位置是 1，不是 0

SELECT SUBSTRING('Hello World', 1, 5);    -- 输出：Hello（从第1个字符开始取5个）
SELECT SUBSTRING('Hello World', 7);       -- 输出：World（从第7个字符取到末尾）
SELECT SUBSTRING('Hello World', -5);      -- 输出：World（负值表示从末尾倒数）

-- 实际场景：从身份证号提取出生日期（假设第7到第14位为日期）
SELECT SUBSTRING('110101199001011234', 7, 8) AS birth_date;
-- 输出：19900101
```

### REPLACE — 替换字符串

REPLACE 将字符串中的指定子串替换为新子串。常用于数据清洗和批量修正。

```sql
-- 语法：REPLACE(str, from_str, to_str)

SELECT REPLACE('www.oldsite.com', 'oldsite', 'newsite');  -- 输出：www.newsite.com

-- 实际场景：修正地址中的旧地名
SELECT REPLACE(address, '海淀区', '朝阳区') FROM stores;
```

### TRIM / LTRIM / RTRIM — 去除空格

TRIM 用于删除字符串首尾的空白字符，在数据清洗中必不可少。用户输入或外部导入的数据常常在首尾携带多余空格，这些空格会导致匹配失败或显示异常。

```sql
-- 去除两端空格
SELECT TRIM('   hello   ') AS result;      -- 输出：hello

-- 只去除左侧空格
SELECT LTRIM('   hello') AS result;        -- 输出：hello

-- 只去除右侧空格
SELECT RTRIM('hello   ') AS result;        -- 输出：hello

-- 实际场景：清洗用户输入的用户名
SELECT TRIM(username) FROM registrations WHERE LENGTH(TRIM(username)) != LENGTH(username);
```

### 试一试：字符串函数综合练习

```sql
-- 创建用户表并插入演示数据
CREATE TABLE users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(20) NOT NULL,
    last_name VARCHAR(20) NOT NULL,
    email VARCHAR(50)
);

INSERT INTO users (first_name, last_name, email) VALUES
('明', '李', 'liming@oldsite.com'),
('华', '张', 'zhanghua@oldsite.com'),
('强', '王', NULL);                        -- 注意：email 为 NULL

-- 1. CONCAT：拼接全名
SELECT CONCAT(last_name, first_name) AS 全名 FROM users;
-- 输出：李明、张华、王强

-- 2. SUBSTRING：取邮箱 @ 前的用户名部分
SELECT email,
       SUBSTRING(email, 1, 5) AS 前5位
FROM users
WHERE email IS NOT NULL;
-- liming@oldsite.com → limit
-- zhanghua@oldsite.com → zhang

-- 3. REPLACE：将旧域名替换为新域名
SELECT email,
       REPLACE(email, 'oldsite.com', 'newsite.com') AS 新邮箱
FROM users
WHERE email IS NOT NULL;
-- liming@oldsite.com → liming@newsite.com
-- zhanghua@oldsite.com → zhanghua@newsite.com

-- 4. TRIM：插入带空格的数据并演示清洗
INSERT INTO users (first_name, last_name, email) VALUES
('  小明', '王  ', '  wangxiao@test.com  ');
-- 清洗后查询
SELECT TRIM(first_name) AS 清洗后名,
       TRIM(last_name) AS 清洗后姓,
       TRIM(email) AS 清洗后邮箱
FROM users
WHERE id = 4;
-- 输出：小明 | 王 | wangxiao@test.com
```

### 📖 知识扩展：更多常用字符串函数

除了上述四种，以下函数在日常开发中也频繁出现：

| 函数 | 含义 | 示例 |
|------|------|------|
| `UPPER(str)` / `LOWER(str)` | 大小写转换 | `UPPER('hello')` → `HELLO` |
| `LENGTH(str)` | 返回字节长度 | `LENGTH('abc')` → 3 |
| `CHAR_LENGTH(str)` | 返回字符数 | `CHAR_LENGTH('你好')` → 2 |
| `LEFT(str, n)` / `RIGHT(str, n)` | 取左/右 N 个字符 | `LEFT('hello', 2)` → `he` |
| `LOCATE(sub, str)` | 查找子串首次出现位置 | `LOCATE('lo', 'hello')` → 4 |

- **坑 1：SQL 字符串下标从 1 开始，不是 0** — 这与其他编程语言（Python、Java、C）截然不同。`SUBSTRING('abc', 1, 1)` 返回 `'a'` 而不是 `'b'`。从其他语言转过来的开发者常在这里踩坑。

- **坑 2：CONCAT 遇到 NULL 整体变 NULL** — 这是 MySQL 特有的行为。假设你拼接 `CONCAT(first_name, ' ', last_name)`，如果 `last_name` 是 NULL，整个结果变成 NULL。用 `CONCAT_WS(' ', first_name, last_name)` 可以自动跳过 NULL 值，更安全。

- **坑 3：LENGTH 和 CHAR_LENGTH 在中文字符上的差异** — 在 UTF-8 编码下，一个中文字符占 3 个字节。`LENGTH('你好')` 返回 6（字节数），`CHAR_LENGTH('你好')` 返回 2（字符数）。统计字数用 CHAR_LENGTH，计算存储空间用 LENGTH。

理解这些差异后，在做数据校验（如判断用户名长度是否合法）时一定要确认业务要求的是"字节数限制"还是"字符数限制"。中文用户名如果按字节限制 10 字节，最多只能放 3 个汉字（3×3=9）或 10 个英文字母，这对中文用户极不友好。通常应该按字符数来限制，使用 CHAR_LENGTH 判断。

此外，TRIM 系列函数只能去除首尾空格，不能去除中间的空白字符。如果需要规范化字段中的连续空格（如"张三   丰"变成"张三丰"），需要使用 REPLACE 函数配合循环逻辑，或者在应用层预处理。

---

## 2. 时间日期函数（Date & Time Functions）

> 💡 **为什么需要时间日期函数？**

几乎所有业务系统都离不开时间维度：注册时间、下单时间、到期时间。而数据库中存储的时间往往是原始格式（如 `2024-03-15 09:30:00`），业务需求的却是"本周新增用户""下月到期的合同""两个日期相差多少天"。时间日期函数让你在 SQL 层面就能完成这些时间维度的计算和格式化，避免在应用代码里反复做日期运算。

时间处理在 SQL 中是一个容易出错的领域，因为不同的业务场景对时间的粒度和格式要求差异很大。有的系统需要精确到秒来计算交易间隔，有的只需要按天统计用户活跃度。本文件聚焦四种最常用的日期函数——NOW（获取当前时间）、DATE_FORMAT（格式化输出）、DATEDIFF（计算天数差）、DATE_ADD（日期加减）——它们覆盖了大部分日常需求。其他如时区转换、周粒度计算等高级用法，可以参考"延伸阅读"中的方向。

### NOW / CURDATE / CURTIME — 获取当前时间

这三者用于获取系统当前时间，是时间计算的基础：

```sql
SELECT NOW();        -- 2024-03-15 09:30:45（当前日期和时间）
SELECT CURDATE();    -- 2024-03-15（仅日期）
SELECT CURTIME();    -- 09:30:45（仅时间）
```

### DATE_FORMAT — 格式化日期输出

DATE_FORMAT 将日期按指定格式模板转换为字符串，是展示层的核心函数。"按年月显示销售量""生成账单标题带日期"都依赖它。

```sql
-- 语法：DATE_FORMAT(date, format_string)
-- 常用格式符：%Y=四位年  %m=两位月  %d=两位日  %H=24小时  %i=分钟

SELECT DATE_FORMAT(NOW(), '%Y-%m-%d');                 -- 2024-03-15
SELECT DATE_FORMAT(NOW(), '%Y年%m月%d日');              -- 2024年03月15日
SELECT DATE_FORMAT(NOW(), '%Y-%m-%d %H:%i:%s');        -- 2024-03-15 09:30:45

-- 实际场景：按月汇总订单，月份显示为"2024年03月"
SELECT DATE_FORMAT(created_at, '%Y年%m月') AS 月份,
       COUNT(*) AS 订单数
FROM orders
GROUP BY DATE_FORMAT(created_at, '%Y年%m月');
```

### DATEDIFF — 计算日期差

DATEDIFF 返回两个日期之间相差的天数，常用于计算会员剩余天数、逾期判断等。

```sql
-- 语法：DATEDIFF(end_date, start_date)  返回整数天数

SELECT DATEDIFF('2024-03-15', '2024-03-10');   -- 输出：5
SELECT DATEDIFF('2024-03-10', '2024-03-15');   -- 输出：-5（后减前为负）

-- 实际场景：计算订单从下单到今天的间隔天数
SELECT id, created_at,
       DATEDIFF(CURDATE(), created_at) AS 距今几天
FROM orders;
```

### DATE_ADD / DATE_SUB — 日期加减

DATE_ADD 在给定日期上增加指定时间间隔，DATE_SUB 则是减去。时间间隔的单位可以是 YEAR、MONTH、DAY、HOUR、MINUTE、SECOND。

```sql
-- 语法：DATE_ADD(date, INTERVAL value unit)
-- 语法：DATE_SUB(date, INTERVAL value unit)

SELECT DATE_ADD('2024-03-15', INTERVAL 7 DAY);     -- 2024-03-22（加7天）
SELECT DATE_ADD('2024-03-15', INTERVAL 1 MONTH);   -- 2024-04-15（加1个月）
SELECT DATE_SUB('2024-03-15', INTERVAL 3 MONTH);   -- 2023-12-15（减3个月）

-- 实际场景：查询 7 天内过期的会员
SELECT user_id, expire_date
FROM memberships
WHERE expire_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY);
```

### 试一试：时间日期函数综合练习

```sql
-- 利用前面 orders 表的 created_at 字段做练习

-- 1. 格式化订单日期为中文格式
SELECT id, created_at,
       DATE_FORMAT(created_at, '%Y年%m月%d日') AS 中文日期
FROM orders;
-- 输出示例：1 | 2024-01-15 | 2024年01月15日

-- 2. 计算每条订单距今多少天
SELECT id, created_at,
       DATEDIFF(CURDATE(), created_at) AS 距今几天
FROM orders;

-- 3. 推算出每条订单的后 30 天作为预期收款日
SELECT id, created_at,
       DATE_ADD(created_at, INTERVAL 30 DAY) AS 预期收款日
FROM orders;
-- 2024-01-15 → 2024-02-14

-- 4. 按月汇总：每月订单数和总金额
SELECT DATE_FORMAT(created_at, '%Y-%m') AS 月份,
       COUNT(*) AS 订单数,
       SUM(amount) AS 月销售额
FROM orders
GROUP BY DATE_FORMAT(created_at, '%Y-%m');
-- 预期输出：
-- +---------+-----------+--------------+
-- | 月份    | 订单数    | 月销售额     |
-- +---------+-----------+--------------+
-- | 2024-01 |         2 |       450.00 |
-- | 2024-02 |         2 |       320.00 |
-- | 2024-03 |         2 |       130.00 |
-- +---------+-----------+--------------+
```

### 📖 知识扩展：更多时间日期函数

| 函数 | 含义 | 示例 |
|------|------|------|
| `YEAR(d)` / `MONTH(d)` / `DAY(d)` | 提取年月日 | `YEAR('2024-03-15')` → 2024 |
| `DAYOFWEEK(d)` | 返回星期几（1=周日） | `DAYOFWEEK('2024-03-15')` → 6 |
| `TIMESTAMPDIFF(unit, d1, d2)` | 更精确的差值（可选小时、分钟等） | `TIMESTAMPDIFF(HOUR, d1, d2)` |
| `LAST_DAY(d)` | 返回当月最后一天 | `LAST_DAY('2024-02-15')` → 2024-02-29 |
| `UNIX_TIMESTAMP(d)` | 转为 Unix 时间戳 | 秒数 |

- **坑 1：DATE_FORMAT 中的格式符是大小写敏感的** — `%Y`（四位年）和 `%y`（两位年）完全不同；`%m`（月）和 `%M`（英文月名）也不同。很多初学者搞混，导致输出结果意外。

- **坑 2：DATEDIFF 只能算到天，不能算到小时/分钟** — 如果你需要精确到小时的差值，用 `TIMESTAMPDIFF(HOUR, start, end)` 代替。DATEDIFF 的返回结果是整数天数，两个日期即使只差 1 小时也会返回 1 天或 0 天。

- **坑 3：跨月的 DATE_ADD 存在"月末对齐"问题** — `DATE_ADD('2024-01-31', INTERVAL 1 MONTH)` 的结果是什么？在 MySQL 中是 `2024-02-29`（润年）或 `2024-02-28`（非润年），而不是你直觉上的 2 月 31 日。这是因为 2 月没有 31 日，数据库做了月末对齐处理。在涉及跨月计算（如订阅续费）时务必注意这一点。

大多数主流数据库（MySQL、PostgreSQL、SQL Server）都采用相似的月末对齐策略，但具体行为在边缘情况下可能略有差异。在跨数据库迁移时建议用具体的日期值进行测试验证。

---

## 3. 数学函数（Math Functions）

> 💡 **为什么需要数学函数？**

SQL 不仅是查询工具，也是数据处理工具。折扣计算、数据归一化、报表取整、绝对值比较——这些场景都需要在 SQL 中完成数值运算。虽然你可以在应用层做这些计算，但在数据库层完成意味着数据无需往返传输，更高效。数学函数就是 SQL 内置的计算工具箱。

数学函数相对字符串和日期函数来说语法更直观，因为它们的入参和出参几乎永远是数值。ROUND（四舍五入）、CEIL（向上取整）、FLOOR（向下取整）、ABS（绝对值）这四种构成了日常开发中最频繁使用的数学操作集。此外还有取模（MOD）、幂运算（POWER）、随机数（RAND）等，在特定场景（如分库分表的哈希取模、随机抽样）中也会用到。

### ROUND — 四舍五入

ROUND 对数值按指定位数进行四舍五入，是财务和报表计算中最常用的函数。

```sql
-- 语法：ROUND(number, decimal_places)
-- decimal_places 可为负数（向整数位四舍五入）

SELECT ROUND(3.14159, 2);     -- 3.14（保留两位小数）
SELECT ROUND(3.14159, 0);     -- 3（保留整数）
SELECT ROUND(3.14159);        -- 3（不写默认0）
SELECT ROUND(1234, -2);       -- 1200（向百位四舍五入）
```

### CEIL / CEILING — 向上取整

CEIL（或 CEILING，两者等价）将数值向上取整，永远返回大于等于原值的最小整数。

```sql
SELECT CEIL(3.1);     -- 4
SELECT CEIL(3.9);     -- 4
SELECT CEIL(-3.1);    -- -3（向上取整，不是绝对值）
```

### FLOOR — 向下取整

FLOOR 将数值向下取整，永远返回小于等于原值的最大整数。

```sql
SELECT FLOOR(3.1);    -- 3
SELECT FLOOR(3.9);    -- 3
SELECT FLOOR(-3.1);   -- -4（向下取整，绝对值更大）
```

### ABS — 绝对值

ABS（Absolute）返回数值的绝对值，常用于计算差值、偏差。

```sql
SELECT ABS(10);       -- 10
SELECT ABS(-10);      -- 10
SELECT ABS(5 - 8);    -- 3

-- 实际场景：计算实际销售额与目标的偏差（忽略正负）
SELECT store_id,
       ABS(actual_sales - target_sales) AS deviation
FROM sales_report;
```

### 试一试：数学函数综合练习

```sql
-- 使用简单数值演示
SELECT
    ROUND(3.14159, 2) AS 四舍五入保留两位,        -- 3.14
    CEIL(3.14) AS 向上取整,                        -- 4
    FLOOR(3.14) AS 向下取整,                        -- 3
    ABS(-25) AS 绝对值,                             -- 25
    ROUND(1567, -2) AS 进位到百;                    -- 1600

-- 结合订单表：计算每笔订单含8%税后的价格，保留两位小数
SELECT
    id,
    amount AS 原价,
    ROUND(amount * 1.08, 2) AS 含税价,
    CEIL(amount * 1.08) AS 向上取整含税价
FROM orders;

-- 预期输出示例：
-- +----+--------+-----------+---------------------+
-- | id | 原价   | 含税价    | 向上取整含税价      |
-- +----+--------+-----------+---------------------+
-- |  1 | 150.00 |    162.00 |                 162 |
-- |  2 | 200.00 |    216.00 |                 216 |
-- |  3 |  80.00 |     86.40 |                  87 |
-- +----+--------+-----------+---------------------+
```

### 📖 知识扩展：更多常用数学函数

| 函数 | 含义 | 示例 |
|------|------|------|
| `MOD(n, m)` | 取余数（模运算） | `MOD(10, 3)` → 1 |
| `POWER(x, y)` / `POW(x, y)` | x 的 y 次幂 | `POWER(2, 3)` → 8 |
| `SQRT(x)` | 平方根 | `SQRT(16)` → 4 |
| `RAND()` | 随机数（0~1） | `RAND()` → 0.7345... |
| `TRUNCATE(x, n)` | 直接截断（非四舍五入） | `TRUNCATE(3.149, 2)` → 3.14 |
| `SIGN(x)` | 符号（1/0/-1） | `SIGN(-5)` → -1 |

- **坑 1：ROUND 在不同数据库的行为可能不同** — MySQL 的 ROUND 对 `.5` 边界采用"四舍五入"，但少数数据库（如 Oracle 在某些模式下）使用"银行家舍入"（奇进偶不进）。在跨数据库迁移时务必验证具体行为。MySQL 中 `ROUND(2.5, 0)` 结果是 3。

- **坑 2：CEIL/FLOOR 对负数的行为与直觉偏离** — `CEIL(-3.1)` 返回 -3（不是 -4），因为 -3 > -3.1。而 `FLOOR(-3.1)` 返回 -4（不是 -3），因为 -4 < -3.1。如果你想要"向零取整"（即直接丢弃小数部分），应该用 `TRUNCATE(x, 0)`，它等效于 `CAST(x AS SIGNED INTEGER)`。

- **坑 3：整数除法默认取整** — `SELECT 5 / 2` 在 MySQL 中返回 2.5000（包含小数），但在某些数据库（如 PostgreSQL）中返回 2（整数除法）。在生产代码中显式用 `ROUND(5 / 2, 2)` 或业务层处理，避免隐式行为带来的跨环境问题。

---

## 📖 知识扩展：SQL 函数的性能考量

在使用 SQL 函数时，有一个非常重要的性能陷阱值得注意：**在 WHERE 条件中对字段使用函数会阻止索引的使用**。例如：

```sql
-- 不推荐：函数包裹索引列，索引失效
SELECT * FROM orders WHERE DATE_FORMAT(created_at, '%Y-%m') = '2024-03';

-- 推荐：用范围查询代替函数包裹
SELECT * FROM orders
WHERE created_at >= '2024-03-01' AND created_at < '2024-04-01';
```

原因很简单：索引存储的是原始字段值（如 `created_at` 本身的日期值），而非 `DATE_FORMAT()` 转换后的结果。当函数包裹字段后，数据库无法在索引中查找，只能逐行扫描全表然后对每一行执行函数计算，性能会下降一到两个数量级。

这个原则不仅适用于日期函数，也适用于字符串函数（`WHERE UPPER(name) = 'ABC'` 会让索引失效）和数学函数。**优化思路**：尽量把函数移到等号右边操作常量，而不是包裹左边的字段名。

---

## ✅ 你已经学会了什么

- [ ] 我能用 CONCAT 拼接字符串，SUBSTRING 截取子串，REPLACE 替换文本，TRIM 清洗空格
- [ ] 我知道 CONCAT 遇到 NULL 时整体变 NULL，会用 CONCAT_WS 来安全拼接
- [ ] 我理解 SQL 字符串下标从 1 开始，以及 LENGTH 和 CHAR_LENGTH 在中文字符上的差异
- [ ] 我能用 NOW/CURDATE/CURTIME 获取当前时间
- [ ] 我能用 DATE_FORMAT 将日期格式化为任意自定义格式
- [ ] 我能用 DATEDIFF 计算两个日期相差的天数，知道精确到时分秒用 TIMESTAMPDIFF
- [ ] 我能用 DATE_ADD/DATE_SUB 做日期的加减运算，并知道跨月对齐的行为
- [ ] 我能用 ROUND/CEIL/FLOOR/ABS 进行四舍五入、上下取整和绝对值计算
- [ ] 我知道 CEIL/FLOOR 对负数的行为，并能区分 ROUND 和 TRUNCATE 在取整逻辑上的不同

---

## 📚 延伸阅读

- 想深入了解：MySQL 8.0 新增的窗口函数（如 ROW_NUMBER、RANK）在处理复杂排名和累积计算时比基础聚合函数更灵活
- 相关知识点：日期函数与 GROUP BY 配合可实现按年/月/日的报表汇总（见 `09-SQL分组聚合.md`）
- 实战方向：在实际项目中，日期格式化和时区处理是常见的踩坑点——搜索 "MySQL 时区设置" 和 "DATE_FORMAT 性能影响" 以了解更多
