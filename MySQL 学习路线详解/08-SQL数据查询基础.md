# SQL 数据查询基础（SELECT, WHERE, ORDER BY 等）

> 📌 **适用版本**：MySQL 5.7+ / 8.0+（本文示例均可在 MySQL 8.0 中运行）
> 📖 **前置要求**：需已掌握 MySQL 基本操作：连接数据库、建库建表、插入数据。若无，建议先学习 MySQL 基础入门。

---

## 一、SELECT 语句与别名（Alias）

### 1.1 为什么需要 SELECT

> 💡 **为什么需要 SELECT？**

数据库中存了成千上万条数据，但我们通常只需要其中一小部分。比如电商后台要导出"上个月下单金额超过 500 元的 VIP 用户"。SELECT 就是让你精确地从表中筛选出想要的数据。

### 1.2 怎么用

#### 最基本的 SELECT

```sql
-- 查询所有列
SELECT * FROM 表名;

-- 查询指定列
SELECT 列1, 列2 FROM 表名;
```

#### 使用别名（Alias）

别名给列或表起一个临时的、"更友好"的名字，主要用于两个场景：计算列需要可读名称、多表 JOIN 时简化书写。

```sql
-- 列别名（AS 可省略但建议保留）
SELECT 列1 AS 别名1, 列2 AS 别名2 FROM 表名;

-- 表别名
SELECT t.列1, t.列2 FROM 表名 AS t;
```

### 1.3 试一试

```sql
-- 假设有一张商品表
CREATE TABLE products (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100),            -- 商品名称
    category VARCHAR(50),         -- 分类
    price DECIMAL(10,2),          -- 单价
    stock INT,                    -- 库存数量
    create_time DATE              -- 上架日期
) ENGINE = InnoDB;

INSERT INTO products VALUES
(1, '机械键盘', '数码', 399.00, 100, '2024-01-10'),      -- 插入测试数据
(2, '无线鼠标', '数码', 89.00, 200, '2024-01-15'),       -- 插入测试数据
(3, 'Python编程书', '图书', 59.00, 50, '2024-02-01'),    -- 插入测试数据
(4, '不锈钢保温杯', '生活', 129.00, 80, '2024-03-01'),    -- 插入测试数据
(5, '蓝牙耳机', '数码', 259.00, 0, '2024-03-10');        -- 插入测试数据

-- 查询所有列
SELECT * FROM products;
-- 输出：所有 5 行数据

-- 只查询名称和价格
SELECT name, price FROM products;
-- 输出：
-- name       | price
-- 机械键盘    | 399.00
-- 无线鼠标    | 89.00
-- ...

-- 使用别名：把 price 显示为"价格"
SELECT name AS 商品名称, price AS 价格 FROM products;
-- 输出列名为"商品名称"和"价格"
```

---

## 二、WHERE 子句 —— 精确筛选数据

### 2.1 为什么需要 WHERE

> 💡 **为什么需要 WHERE？**

SELECT * 会返回整张表的所有数据——如果表有上百万行，这就成了灾难。WHERE 让你像用筛子一样，只留下符合条件的数据。

### 2.2 比较运算符

| 运算符 | 含义 | 示例 |
|-------|------|------|
| `=` | 等于 | `WHERE price = 100` |
| `<>` 或 `!=` | 不等于 | `WHERE price <> 100` |
| `>` | 大于 | `WHERE price > 100` |
| `<` | 小于 | `WHERE price < 100` |
| `>=` | 大于等于 | `WHERE price >= 100` |
| `<=` | 小于等于 | `WHERE price <= 100` |

```sql
-- 查询价格大于 100 的商品
SELECT name, price FROM products WHERE price > 100;
-- 输出：机械键盘(399)、保温杯(129)、蓝牙耳机(259)
```

### 2.3 AND / OR / NOT —— 组合逻辑条件

```sql
-- AND：同时满足多个条件
SELECT * FROM products WHERE category = '数码' AND price > 200;
-- 输出：机械键盘(数码,399)、蓝牙耳机(数码,259)

-- OR：满足任一条件
SELECT * FROM products WHERE category = '数码' OR category = '图书';
-- 输出：机械键盘、无线鼠标、Python编程书、蓝牙耳机（所有数码和图书类商品）

-- NOT：取反
SELECT * FROM products WHERE NOT category = '数码';
-- 输出：Python编程书(图书)、不锈钢保温杯(生活)
```

**运算符优先级注意：** AND 优先级高于 OR，和数学里"先乘除后加减"类似。复杂条件建议用括号明确意图。

```sql
-- 没有括号：先执行 AND 再执行 OR（可能与你的意图不符）
SELECT * FROM products
WHERE category = '数码' AND price > 100 OR stock > 50;
-- 实际执行：(category='数码' AND price>100) OR stock>50

-- 有括号：意图清晰
SELECT * FROM products
WHERE category = '数码' AND (price > 100 OR stock > 50);
-- 明确：category='数码' AND (price>100 OR stock>50)
```

### 2.4 LIKE —— 模糊匹配

```sql
-- % 匹配任意多个字符
SELECT * FROM products WHERE name LIKE '%键盘%';
-- 输出：机械键盘（name 中包含"键盘"的行）

-- _ 匹配恰好一个字符
-- 例如 LIKE 'A_B' 匹配 "ACB"、"A1B"，但不匹配 "A12B"
```

### 2.5 IN —— 在集合中

```sql
-- 等价于多个 OR 的简化写法
SELECT * FROM products WHERE category IN ('数码', '图书');
-- 等价于：WHERE category = '数码' OR category = '图书'
```

### 2.6 BETWEEN —— 范围查询

```sql
-- 查询价格在 50 到 300 之间的商品（包含边界）
SELECT name, price FROM products WHERE price BETWEEN 50 AND 300;
-- 等价于：WHERE price >= 50 AND price <= 300
-- 输出：无线鼠标(89)、Python编程书(59)、保温杯(129)、蓝牙耳机(259)
```

### 2.7 IS NULL —— 判空

```sql
-- 查询库存为 NULL 的记录（注意：NULL 和 0 不同）
SELECT * FROM products WHERE stock IS NULL;

-- 查询库存不为 NULL 的记录
SELECT * FROM products WHERE stock IS NOT NULL;
```

> ⚠️ **NULL 与任何值比较结果都是 NULL（未知），不是 TRUE 也不是 FALSE。** 不能用 `WHERE stock = NULL` 或 `WHERE stock <> NULL`，必须用 `IS NULL` / `IS NOT NULL`。

### 2.8 试一试

```sql
-- 综合使用：查询"数码类商品中，价格在 100 到 500 之间且有库存"的商品
SELECT name, price, stock
FROM products
WHERE category = '数码'              -- 限定分类
  AND price BETWEEN 100 AND 500      -- 价格范围
  AND stock > 0;                     -- 有库存
-- 输出：机械键盘 | 399.00 | 100
```

---

## 三、ORDER BY —— 数据排序

### 3.1 为什么需要排序

> 💡 **为什么需要排序？**

用户打开购物网站时看到"按价格从低到高"排列的商品列表，或者后台系统需要导出"最近注册的前 100 个用户"——这些场景都需要排序。

### 3.2 怎么用

```sql
-- ASC：升序（默认，从小到大）
SELECT * FROM products ORDER BY price ASC;

-- DESC：降序（从大到小）
SELECT * FROM products ORDER BY price DESC;

-- 多列排序：先按分类升序，同一分类内按价格降序
SELECT * FROM products ORDER BY category ASC, price DESC;
```

### 3.3 试一试

```sql
-- 按价格降序排列
SELECT name, price FROM products ORDER BY price DESC;
-- 输出：
-- 机械键盘   | 399.00
-- 蓝牙耳机   | 259.00
-- 不锈钢保温杯 | 129.00
-- 无线鼠标   | 89.00
-- Python编程书 | 59.00

-- 多列排序：先分类升序，再价格降序
SELECT category, name, price
FROM products
ORDER BY category ASC, price DESC;
-- 输出：
-- 图书 → Python编程书(59)
-- 生活 → 保温杯(129)
-- 数码 → 机械键盘(399) → 蓝牙耳机(259) → 无线鼠标(89)
```

---

## 四、DISTINCT —— 去重查询

### 4.1 为什么需要 DISTINCT

> 💡 **为什么需要 DISTINCT？**

如果你想知道 products 表中一共有哪些商品分类，直接 `SELECT category FROM products` 会返回"数码、数码、图书、生活、数码"——每行都输出但有很多重复。DISTINCT 能让你得到去重后的唯一值列表。

### 4.2 怎么用

```sql
-- 查询不重复的分类
SELECT DISTINCT category FROM products;
```

DISTINCT 作用于所有选择的列的组合。如果 SELECT 多列，DISTINCT 会去掉所有列组合都相同的行。

```sql
-- 对多列去重（只有 category 和 price 的组合值完全相同才会被去重）
SELECT DISTINCT category, price FROM products;
```

### 4.3 试一试

```sql
-- 查询所有不重复的商品分类
SELECT DISTINCT category FROM products;
-- 输出：
-- category
-- 数码
-- 图书
-- 生活

-- 对比：不使用 DISTINCT
SELECT category FROM products;
-- 输出：数码、数码、图书、生活、数码（有重复）
```

---

## 五、LIMIT 与 OFFSET —— 分页查询

### 5.1 为什么需要分页

> 💡 **为什么需要分页？**

数据量大的时候，一次返回所有结果会拖垮数据库和应用。分页查询让你每次只取一小部分数据，就像翻书一样一页页看。

### 5.2 怎么用

```sql
-- 只返回前 N 条
SELECT * FROM products LIMIT 3;

-- 跳过 M 条后取 N 条（分页）
-- LIMIT 偏移量, 条数
SELECT * FROM products LIMIT 0, 3;  -- 第 1 页：取前 3 条
SELECT * FROM products LIMIT 3, 3;  -- 第 2 页：跳过 3 条后取 3 条

-- 推荐写法（MySQL 8.0+，语义更清晰）
SELECT * FROM products LIMIT 3 OFFSET 0;  -- 第 1 页
SELECT * FROM products LIMIT 3 OFFSET 3;  -- 第 2 页
```

### 5.3 试一试

```sql
-- 模拟分页：每页显示 2 条
SELECT name, price FROM products ORDER BY id LIMIT 2 OFFSET 0;
-- 第 1 页：机械键盘(399)、无线鼠标(89)

SELECT name, price FROM products ORDER BY id LIMIT 2 OFFSET 2;
-- 第 2 页：Python编程书(59)、保温杯(129)

SELECT name, price FROM products ORDER BY id LIMIT 2 OFFSET 4;
-- 第 3 页：蓝牙耳机(259)

-- 查询价格最高的前 3 个商品
SELECT name, price FROM products ORDER BY price DESC LIMIT 3;
-- 输出：机械键盘(399)、蓝牙耳机(259)、保温杯(129)
```

### 5.4 常见坑

- **坑 1：分页不用 ORDER BY** — 没有 ORDER BY 的 LIMIT 返回结果是不可预测的，可能每次查询顺序不同导致分页重复或遗漏数据。正确的分页公式：`SELECT * FROM 表 ORDER BY 排序列 LIMIT 页大小 OFFSET (页码-1) * 页大小`。
- **坑 2：大偏移量性能差** — `LIMIT 100000, 10` 会让 MySQL 扫描并丢弃前 100000 行，非常慢。解决方法是使用"基于游标的分页"：记住上一页最后一条的 ID，用 `WHERE id > 上一页最大id LIMIT 10` 实现高效翻页。

---

## 六、CASE WHEN —— 条件表达式

### 6.1 为什么需要 CASE WHEN

> 💡 **为什么需要 CASE WHEN？**

你需要在查询结果中根据数据动态生成标签。比如商品价格大于 100 显示"高端"，50 到 100 显示"平价"，小于 50 显示"低价"。CASE WHEN 让你在 SQL 查询中实现类似编程语言中 if-else 的分支逻辑。

### 6.2 怎么用

CASE WHEN 有两种写法：

**写法一：搜索式（更灵活，推荐）**

```sql
SELECT 列1, 列2,
    CASE
        WHEN 条件1 THEN 结果1          -- 满足条件1则返回结果1
        WHEN 条件2 THEN 结果2          -- 满足条件2则返回结果2
        ELSE 默认结果                  -- 都不满足则返回默认结果
    END AS 别名
FROM 表名;
```

**写法二：简单式（只判断等值，类似 switch-case）**

```sql
SELECT 列1,
    CASE 列1
        WHEN 值1 THEN 结果1            -- 列1 = 值1 时返回结果1
        WHEN 值2 THEN 结果2            -- 列1 = 值2 时返回结果2
        ELSE 默认结果
    END AS 别名
FROM 表名;
```

### 6.3 试一试

```sql
-- 根据价格给商品分档（搜索式写法）
SELECT name, price,
    CASE
        WHEN price > 200 THEN '高端'           -- 大于 200 为高端
        WHEN price BETWEEN 50 AND 200 THEN '平价' -- 50-200 为平价
        ELSE '低价'                             -- 其余为低价
    END AS 价格档位
FROM products;
-- 输出：
-- 机械键盘     | 399 | 高端
-- 无线鼠标     | 89  | 平价
-- Python编程书 | 59  | 平价
-- 不锈钢保温杯  | 129 | 平价
-- 蓝牙耳机     | 259 | 高端
```

```sql
-- 对分类进行归类（简单式写法）
SELECT name, category,
    CASE category
        WHEN '数码' THEN '电子产品'     -- 数码归类为电子产品
        WHEN '图书' THEN '文化用品'     -- 图书归类为文化用品
        ELSE '其他'                     -- 其余为其他
    END AS 大类
FROM products;
-- 输出：
-- 机械键盘     | 数码 | 电子产品
-- 无线鼠标     | 数码 | 电子产品
-- Python编程书 | 图书 | 文化用品
-- 不锈钢保温杯  | 生活 | 其他
-- 蓝牙耳机     | 数码 | 电子产品
```

```sql
-- CASE WHEN 在 GROUP BY 中的用法：按档位统计数量
SELECT
    CASE
        WHEN price > 200 THEN '高端'
        WHEN price BETWEEN 50 AND 200 THEN '平价'
        ELSE '低价'
    END AS 档位,
    COUNT(*) AS 数量           -- 统计每个档位的商品数
FROM products
GROUP BY 档位;                 -- 按计算出的档位分组
-- 输出：
-- 高端 | 2
-- 平价 | 3
```

### 6.4 常见坑

- **坑 1：CASE WHEN 只返回第一个匹配的分支** — 一旦某个 WHEN 条件满足，后面的 WHEN 就被跳过了。这和编程语言中的 if-else if 一致，但初学者有时会以为所有匹配的分支都会执行。确保条件按优先级从高到低排列。
- **坑 2：忘记 ELSE** — 如果所有 WHEN 都不满足且没有 ELSE，CASE 表达式返回 NULL。虽然不会报错，但可能导致后续计算异常（因为 NULL 参与运算结果还是 NULL）。养成加 ELSE 的习惯。
- **坑 3：THEN 后面数据类型不一致** — 不同 WHEN 分支返回的值如果类型不同（比如一个返回字符串，一个返回数字），MySQL 会进行隐式类型转换，可能导致意外结果。确保所有 THEN 返回同一类型。

---

## ✅ 你已经学会了什么

- [ ] 我能够用 SELECT 从表中查询指定列，并给列和表起别名
- [ ] 我理解 `SELECT *` 的适用场景及其在大表上的性能问题
- [ ] 我能用 WHERE + 比较运算符（=、<>、>、<、>=、<=）筛选数据
- [ ] 我能用 AND / OR / NOT 组合多个条件，并理解它们的优先级关系
- [ ] 我能用 LIKE 进行模糊匹配（`%` 匹配任意多字符、`_` 匹配单个字符）
- [ ] 我能用 IN 简化多个 OR 条件的写法
- [ ] 我能用 BETWEEN 进行范围查询（包含边界值）
- [ ] 我知道 NULL 的比较必须用 IS NULL / IS NOT NULL，不能用 = 或 <>
- [ ] 我能用 ORDER BY ASC / DESC 对结果排序，并支持多列排序
- [ ] 我知道 ASC 是默认排序方式，不加就按升序
- [ ] 我能用 DISTINCT 去除查询结果中的重复行
- [ ] 我理解 DISTINCT 作用于所有 SELECT 列的组合
- [ ] 我能用 LIMIT 和 OFFSET 实现数据分页查询
- [ ] 我知道分页时必须加 ORDER BY 确保结果稳定
- [ ] 我知道大偏移量分页的性能问题和基于游标分页的优化思路
- [ ] 我能用 CASE WHEN 在查询中实现条件分支逻辑
- [ ] 我能区分 CASE WHEN 的两种写法（搜索式和简单式）并知道各自适用场景
- [ ] 我知道 CASE WHEN 没有 ELSE 时默认返回 NULL
- [ ] 我能将以上所有知识点组合使用，完成实际的数据查询任务

---

## 📚 延伸阅读

- 想深入 WHERE 高级用法：搜索 "MySQL 正则表达式查询 REGEXP"
- 想了解更大数据量下的查询优化：搜索 "MySQL 索引与查询优化 EXPLAIN"
- 想学习更复杂的分类统计：搜索 "MySQL GROUP BY 与聚合函数 COUNT / SUM / AVG / MAX / MIN"
- 想了解多个 CASE WHEN 嵌套：搜索 "SQL CASE WHEN 嵌套用法"
- 实战方向：结合多表 JOIN 查询，构建电商后台的商品统计报表
