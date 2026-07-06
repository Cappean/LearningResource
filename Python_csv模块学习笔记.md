# Python csv 模块学习笔记

## 一、概述

`csv` 是 Python 标准库模块，专门处理 CSV（Comma-Separated Values）文件。无需安装，直接 `import csv` 即可。

**核心设计思想**：把 CSV 文件的每一行解析成列表或字典，让你像操作 Python 数据结构一样操作表格数据。

---

## 二、读取 CSV 文件

### 2.1 csv.reader —— 返回列表

```python
import csv

with open('data.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.reader(f)
    for row in reader:
        print(row)          # row 是列表，如 ['张三', '25', '北京']
```

**⚠️ 关键参数 `newline=''`**：Windows 下打开 CSV 必须加 `newline=''`，否则会多出空行。这是 csv 模块官方要求——它自己处理换行符，不要让 `open()` 再插手。

### 2.2 csv.DictReader —— 返回字典（推荐）

第一行自动当表头，每行变成 `{列名: 值}` 的字典。

```python
with open('data.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        print(row['姓名'])          # 用列名访问，代码可读性极高
        print(row)                  # {'姓名': '张三', '年龄': '25', '城市': '北京'}
```

**手动指定表头**：如果 CSV 没有表头行，传入 `fieldnames` 参数：

```python
reader = csv.DictReader(f, fieldnames=['姓名', '年龄', '城市'])
```

---

## 三、写入 CSV 文件

### 3.1 csv.writer —— 写入列表

```python
data = [
    ['姓名', '年龄', '城市'],
    ['张三', '25', '北京'],
    ['李四', '30', '上海'],
]

with open('output.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerows(data)            # 批量写入多行
    writer.writerow(['王五', '28', '广州'])  # 单行写入
```

### 3.2 csv.DictWriter —— 写入字典

```python
data = [
    {'姓名': '张三', '年龄': '25', '城市': '北京'},
    {'姓名': '李四', '年龄': '30', '城市': '上海'},
]

with open('output.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['姓名', '年龄', '城市'])
    writer.writeheader()              # 写入表头行
    writer.writerows(data)            # 写入数据行
```

---

## 四、格式化参数（Dialect）

csv 模块通过一组参数控制输出格式，核心参数如下：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `delimiter` | `,` | 字段分隔符 |
| `quotechar` | `"` | 引号字符 |
| `quoting` | `QUOTE_MINIMAL` | 引号策略 |
| `lineterminator` | `\r\n` | 行终止符 |

### 4.1 quoting 引号策略

`csv` 模块提供四种引号策略，用 `csv.QUOTE_XXX` 常量控制：

| 常量 | 含义 |
|------|------|
| `QUOTE_MINIMAL` | **默认**。仅含特殊字符（分隔符、引号、换行）的字段才加引号 |
| `QUOTE_ALL` | 所有字段都加引号 |
| `QUOTE_NONNUMERIC` | 非数字字段加引号 |
| `QUOTE_NONE` | 不加引号（若字段含分隔符会报错，需配合 `escapechar`） |

**实际演示**：

```python
import csv

with open('test.csv', 'w', newline='') as f:
    writer = csv.writer(f, quoting=csv.QUOTE_ALL)
    writer.writerow(['产品', '说明', '价格'])
    writer.writerow(['手机', '支持5G,快充', 2999])
# 输出：每一列都被双引号包裹
```

### 4.2 TSV 文件（制表符分隔）

改 `delimiter` 为 `\t` 即可处理 TSV：

```python
reader = csv.reader(f, delimiter='\t')
writer = csv.writer(f, delimiter='\t')
```

---

## 五、注册自定义 Dialect

如果反复用同一套格式参数，注册成 Dialect 避免重复写：

```python
csv.register_dialect('my_format', delimiter='|', quoting=csv.QUOTE_ALL)

with open('output.csv', 'w', newline='') as f:
    writer = csv.writer(f, dialect='my_format')   # 直接用，不用逐个写参数
    writer.writerow(['A', 'B', 'C'])
```

---

## 六、Sniffer —— 自动探测 CSV 格式

`Sniffer` 能自动推断分隔符、是否有表头：

```python
with open('unknown.csv', 'r', newline='') as f:
    sample = f.read(1024)                          # 读前 1024 字节
    dialect = csv.Sniffer().sniff(sample)          # 自动探测格式
    has_header = csv.Sniffer().has_header(sample)  # 是否含表头

    f.seek(0)
    reader = csv.reader(f, dialect=dialect)        # 用探测出的格式读取
```

---

## 七、注意事项

| 问题 | 解决方案 |
|------|----------|
| 打开文件多出空行 | 加 `newline=''`（Windows 必加） |
| 中文乱码 | 加 `encoding='utf-8'` 或 `'gbk'` |
| 字段内含逗号/换行 | csv 模块自动用引号包裹，无需手动处理 |
| 忘记关文件 | 用 `with open(...)` 上下文管理器 |
| 读取大文件内存不够 | 逐行迭代 `for row in reader`，不要 `list(reader)` 一把全读进来 |

---

## 八、完整实战示例

```python
import csv

# ---------- 读取 ----------
with open('students.csv', 'r', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    students = []
    for row in reader:
        row['成绩'] = int(row['成绩'])            # csv 读出来全是字符串，手动转类型
        students.append(row)

# ---------- 处理 ----------
pass_students = [s for s in students if s['成绩'] >= 60]

# ---------- 写入 ----------
with open('pass_students.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['姓名', '成绩'])
    writer.writeheader()
    writer.writerows(pass_students)

print(f'共 {len(pass_students)} 人及格，已写入 pass_students.csv')
```

---

## 九、速查卡片

```python
# 读
reader = csv.reader(f)                          # 返回列表
reader = csv.DictReader(f)                      # 返回字典（自动用首行做表头）

# 写
writer = csv.writer(f)
writer.writerow(['a', 'b'])                     # 写入一行
writer.writerows([['a','b'], ['c','d']])         # 批量写入

writer = csv.DictWriter(f, fieldnames=['col1', 'col2'])
writer.writeheader()                            # 写表头
writer.writerow({'col1': 'a', 'col2': 'b'})     # 写入数据行
```

---

## 十、与其他方案对比

| 方案 | 适用场景 |
|------|----------|
| `csv` 模块 | 简单的 CSV 读写，标准库无需安装 |
| `pandas` | 数据分析、复杂清洗、大文件，需要额外安装 |
| 手动 `split(',')` | **不推荐**——处理不了字段内含逗号/引号/换行的情况 |

> **学习建议**：先从 `csv` 模块开始，理解 CSV 格式的边界情况（逗号转义、引号嵌套）。等你做数据分析项目时再自然过渡到 pandas。
