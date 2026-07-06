# Python 正则表达式入门教程

> 正则表达式（Regular Expression）是一种用来描述字符串匹配模式的语言。Python 通过内置的 `re` 模块提供完整的正则支持。

---

## 一、工作流程

```
正则模式串  →  re.compile()（可选）  →  匹配方法  →  结果
 r"\d+"        预编译提升性能          search()     Match 对象
                                       findall()    字符串列表
                                       sub()        替换后字符串
```

---

## 二、基础元字符速查表

| 元字符 | 含义 | 示例 | 匹配结果 |
|--------|------|------|----------|
| `.` | 任意单个字符（换行除外） | `a.c` | `abc`, `a1c`, `a@c` |
| `\d` | 数字 `[0-9]` | `a\d` | `a1`, `a9` |
| `\D` | 非数字 | `a\D` | `ab`, `a_` |
| `\w` | 字母/数字/下划线 `[a-zA-Z0-9_]` | `\w+` | `hello_123` |
| `\W` | 非单词字符 | `\W` | `@`, ` `, `!` |
| `\s` | 空白字符（空格/制表/换行） | `a\sb` | `a b` |
| `\S` | 非空白字符 | `\S+` | `hello` |
| `*` | 前一个字符出现 0 次或多次 | `ab*c` | `ac`, `abc`, `abbc` |
| `+` | 前一个字符出现 1 次或多次 | `ab+c` | `abc`, `abbc` |
| `?` | 前一个字符出现 0 次或 1 次 | `ab?c` | `ac`, `abc` |
| `{n}` | 恰好 n 次 | `\d{3}` | `123` |
| `{n,m}` | n 到 m 次 | `\d{2,4}` | `12`, `123`, `1234` |
| `^` | 字符串开头 | `^abc` | 以 `abc` 开头 |
| `$` | 字符串结尾 | `xyz$` | 以 `xyz` 结尾 |
| `[abc]` | a 或 b 或 c 中的任意一个 | `[aeiou]` | `a`, `e` |
| `[^abc]` | 不是 a、b、c 的任意字符 | `[^0-9]` | 非数字 |
| `|` | 或（分支） | `cat|dog` | `cat` 或 `dog` |
| `\` | 转义 | `\.` | 字面意义的 `.` |

---

## 三、`re` 模块核心函数

### 3.1 直接调用函数（适合一次性匹配）

```python
import re

# search —— 扫描整个字符串，返回第一个匹配的 Match 对象
match = re.search(r"\d{3}", "电话: 123-4567")
print(match.group())   # 123
print(match.start())   # 4（匹配的起始位置）
print(match.end())     # 7（匹配的结束位置）
print(match.span())    # (4, 7)

# match —— 只从字符串开头尝试匹配（不是搜索全串！）
match = re.match(r"\d+", "123abc")
print(match.group())   # 123
match = re.match(r"\d+", "abc123")
print(match)           # None

# findall —— 返回所有匹配项的列表
nums = re.findall(r"\d+", "a1 b22 c333")
print(nums)            # ['1', '22', '333']

# finditer —— 返回迭代器（省内存，适合大量匹配）
for m in re.finditer(r"\d+", "a1 b22 c333"):
    print(m.group(), m.span())
# 1 (1, 2)
# 22 (4, 6)
# 333 (7, 10)

# sub —— 替换所有匹配项
text = re.sub(r"\d+", "X", "a1 b22 c333")
print(text)            # aX bX cX

# split —— 按模式分割字符串
parts = re.split(r"[,;]\s*", "a, b; c, d")
print(parts)           # ['a', 'b', 'c', 'd']
```

### 3.2 预编译 Pattern（适合多次使用同一模式）

```python
pattern = re.compile(r"\d{3}-\d{4}")
result = pattern.search("电话: 010-1234")
print(result.group())  # 010-1234

# 循环中预编译的好处：正则只解析一次
phone_pattern = re.compile(r"1[3-9]\d{9}")
for text in large_list:
    match = phone_pattern.search(text)
```

### 3.3 `search` vs `match` 对比

```
字符串 "abc123" 用 r"\d+" 匹配：
  re.search  → 找到 "123"（扫描全串）
  re.match   → None（开头不是数字）
```

可以这样记：**`match` 等价于在模式前面自动加了 `^`**。

---

## 四、分组（Groups）

### 4.1 基本分组

用括号 `()` 把想提取的子内容包起来：

```python
text = "姓名: 张三, 年龄: 25"
match = re.search(r"姓名: (\w+), 年龄: (\d+)", text)

print(match.group(0))    # 姓名: 张三, 年龄: 25  （完整匹配）
print(match.group(1))    # 张三                  （第 1 个括号）
print(match.group(2))    # 25                    （第 2 个括号）
print(match.groups())    # ('张三', '25')        （所有分组）
```

### 4.2 命名分组

```python
match = re.search(r"姓名: (?P<name>\w+), 年龄: (?P<age>\d+)", text)
print(match.group("name"))  # 张三
print(match.group("age"))   # 25
print(match.groupdict())    # {'name': '张三', 'age': '25'}
```

### 4.3 非捕获分组 `(?:...)`

只想用括号做逻辑分组但不提取内容时使用：

```python
text = "hahaha hehe"
matches = re.findall(r"(?:ha)+", text)
print(matches)  # ['hahaha']

# 对比普通捕获分组
matches = re.findall(r"(ha)+", text)
print(matches)  # ['ha']  ← 只保留了最后一次重复
```

### 4.4 反向引用

在模式内部引用前面的分组：

```python
# 匹配重复单词
text = "hello hello world"
match = re.search(r"(\w+)\s+\1", text)
print(match.group())  # hello hello（\1 引用第一个分组的内容）
```

---

## 五、前后查找（Lookaround）

### 5.1 正向前瞻 `(?=...)`

匹配后面跟着 `...` 的内容，但不消费 `...`：

```python
# 匹配后面跟着 "元" 的数字
text = "苹果5元，香蕉3元，西瓜12元"
prices = re.findall(r"\d+(?=元)", text)
print(prices)  # ['5', '3', '12']  ← 只返回数字，不含 "元"
```

### 5.2 负向前瞻 `(?!...)`

匹配后面不跟着 `...` 的内容：

```python
# 匹配后面不是 "元" 的数字
text = "编号123，价格456元"
nums = re.findall(r"\d+(?!元)", text)
print(nums)  # ['12', '45']  ← 123 分成了 12 和 3（因为 3 后面跟着 "元"）
```

### 5.3 正向后顾 `(?<=...)`

匹配前面是 `...` 的内容：

```python
# 匹配 ¥ 后面的金额
text = "¥128 ¥256"
amounts = re.findall(r"(?<=¥)\d+", text)
print(amounts)  # ['128', '256']
```

### 5.4 负向后顾 `(?<!...)`

匹配前面不是 `...` 的内容：

```python
# 匹配不在 ¥ 后面的数字
text = "编号123，¥456"
nums = re.findall(r"(?<!¥)\d+", text)
print(nums)  # ['123', '56']  ← 456 的最前面是 ¥，只匹配了 56
```

---

## 六、常用 Flags（标志位）

```python
re.search(pattern, text, flags)
```

| Flag | 简写 | 含义 |
|------|------|------|
| `re.IGNORECASE` | `re.I` | 忽略大小写，`[a-z]` 也能匹配大写 |
| `re.MULTILINE` | `re.M` | `^` 和 `$` 匹配每行开头/结尾，而非整个字符串 |
| `re.DOTALL` | `re.S` | `.` 也能匹配换行符 `\n` |
| `re.VERBOSE` | `re.X` | 允许在模式中写注释和空白，提升可读性 |
| `re.ASCII` | `re.A` | `\w` `\d` `\s` 只匹配 ASCII，不匹配中文/全角字符 |

### 使用示例

```python
# IGNORECASE：忽略大小写
re.findall(r"python", "Python PYTHON python", re.I)
# ['Python', 'PYTHON', 'python']

# DOTALL：让 . 跨行匹配
text = "第一行\n第二行\n第三行"
re.search(r"第一行.*第三行", text, re.S)  # 能跨行匹配

# MULTILINE：^ $ 逐行生效
text = "abc\ndef\nghi"
re.findall(r"^[a-z]{3}$", text, re.M)
# ['abc', 'def', 'ghi']

# VERBOSE：复杂模式拆行写
pattern = re.compile(r"""
    \d{4}         # 年
    -             # 分隔符
    \d{2}         # 月
    -             # 分隔符
    \d{2}         # 日
""", re.VERBOSE)
```

### 组合多个 Flag

```python
re.search(pattern, text, re.I | re.S | re.M)
```

---

## 七、贪婪 vs 非贪婪

正则默认是**贪婪匹配**——尽可能多地匹配：

```python
text = "<div>内容1</div><div>内容2</div>"

# 贪婪（默认）
print(re.findall(r"<div>.*</div>", text))
# ['<div>内容1</div><div>内容2</div>']  ← 一把全吞了

# 非贪婪（量词后面加 ?）
print(re.findall(r"<div>.*?</div>", text))
# ['<div>内容1</div>', '<div>内容2</div>']  ← 各自独立
```

| 贪婪 | 非贪婪 | 含义 |
|------|--------|------|
| `*` | `*?` | 0次以上，尽可能少 |
| `+` | `+?` | 1次以上，尽可能少 |
| `?` | `??` | 0或1次，优先0 |
| `{n,m}` | `{n,m}?` | n到m次，尽可能少 |

---

## 八、实战案例

### 8.1 提取邮箱

```python
import re

text = "联系: alice@example.com 和 bob@company.org"
pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
emails = re.findall(pattern, text)
print(emails)  # ['alice@example.com', 'bob@company.org']
```

### 8.2 验证手机号

```python
def is_valid_phone(phone):
    """验证中国大陆手机号"""
    return bool(re.fullmatch(r"1[3-9]\d{9}", phone))

print(is_valid_phone("13812345678"))  # True
print(is_valid_phone("12345678901"))  # False（第二位不能是 2）
print(is_valid_phone("1381234567"))   # False（少一位）
```

### 8.3 日志解析

```python
log = "2025-06-26 11:44:41 ERROR: 数据库连接超时"
match = re.search(
    r"(?P<date>\d{4}-\d{2}-\d{2}) "
    r"(?P<time>\d{2}:\d{2}:\d{2}) "
    r"(?P<level>\w+): "
    r"(?P<msg>.+)",
    log
)
if match:
    print(match.group("date"))   # 2025-06-26
    print(match.group("time"))   # 11:44:41
    print(match.group("level"))  # ERROR
    print(match.group("msg"))    # 数据库连接超时
```

### 8.4 提取 URL 中的域名

```python
urls = [
    "https://www.example.com/path?q=1",
    "http://blog.site.org/article",
    "ftp://files.server.net/data",
]

pattern = r"https?://([^/]+)"
for url in urls:
    match = re.search(pattern, url)
    if match:
        print(match.group(1))

# www.example.com
# blog.site.org
# files.server.net
```

### 8.5 敏感信息脱敏

```python
def mask_phone(text):
    """手机号中间四位替换为 ****"""
    return re.sub(r"(1[3-9]\d)\d{4}(\d{4})", r"\1****\2", text)

def mask_email(text):
    """邮箱用户名部分脱敏"""
    return re.sub(r"(\w{2})\w*(@\w+\.\w+)", r"\1***\2", text)

print(mask_phone("请联系 13812345678"))  # 请联系 138****5678
print(mask_email("admin@example.com"))   # ad***@example.com
```

### 8.6 解析 CSV 行（处理引号内逗号）

```python
def parse_csv_line(line):
    """正确解析含引号的 CSV 行"""
    pattern = re.compile(r'(?:^|,)(?:"([^"]*)"|([^,]*))')
    fields = []
    for m in pattern.finditer(line):
        fields.append(m.group(1) if m.group(1) is not None else m.group(2))
    return fields

print(parse_csv_line('张三,25,"北京,朝阳区",工程师'))
# ['张三', '25', '北京,朝阳区', '工程师']
```

---

## 九、常用正则速查

| 场景 | 模式 |
|------|------|
| 中国大陆手机号 | `1[3-9]\d{9}` |
| 身份证号（18 位） | `\d{17}[\dXx]` |
| 邮箱地址 | `[\w.%+-]+@[\w.-]+\.[a-zA-Z]{2,}` |
| IPv4 地址 | `\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}` |
| 日期（YYYY-MM-DD） | `\d{4}-\d{2}-\d{2}` |
| 中文 | `[\u4e00-\u9fa5]+` |
| URL | `https?://[^\s]+` |
| 空白行 | `^\s*$` |

---

## 十、常见陷阱 & 建议

1. **用 `r"..."`（raw string）写模式**——避免 `\` 被 Python 字符串转义。写 `r"\d"`，不要写 `"\d"`
2. **`search` 搜全串，`match` 只盯开头**——99% 的情况你需要的都是 `search`
3. **默认贪婪，加 `?` 变非贪婪**——`.*` 是大杀器，但常不是你想要的
4. **反复用的模式先 `re.compile()`**——循环中预编译性能提升明显
5. **`findall` 遇到分组行为会变**——有括号时只返回分组内容，而非完整匹配
6. **`.` 不匹配 `\n`**——需要跨行时加 `re.S`
7. **用 `finditer` 代替 `findall + for`**——处理大文本时更省内存
8. **复杂正则用 `re.VERBOSE` + 注释**——一周后你还能看懂自己的模式

---

## 十一、学习路径

```
阶段 1 ████████░░  元字符 + 基本函数（search / findall / sub / split）
阶段 2 ██████████  分组进阶（命名分组 / 非捕获 / 反向引用 / 前后查找）
阶段 3 ██████████  性能优化（compile / finditer / 避免灾难性回溯）
阶段 4 ██████████  实战应用（日志解析 / 数据清洗 / 爬虫提取）
```

---

## 推荐工具

- **[regex101.com](https://regex101.com)**：在线正则调试神器，记得切换到 Python 模式
- **[regexr.com](https://regexr.com)**：另一个好用的可视化正则工具
- **Python 交互环境**：直接 `python` → `import re` → 开试

---

> 正则不是用来背的，是用来查的。把这份速查表存好，遇到需求翻一翻，写着写着就熟了。
