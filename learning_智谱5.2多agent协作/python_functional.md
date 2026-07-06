# 函数式编程（Functional Programming）

> 📌 **适用版本**：Python 3.10+ / 通用
> 📖 **前置要求**：建议先看 Python 函数、列表/字典/元组基础、推导式

---

## 一、函数式编程思想：换一种思维方式

> 💡 **为什么需要函数式编程？** 因为传统"命令式"写法是"一步步告诉计算机怎么做"，代码里全是循环、临时变量、状态修改，逻辑一长就难读。而函数式编程把"计算"当作"函数的复合"——你要的是"把列表每个元素乘 2"，那就直接写 `map(double, lst)`，不必关心循环细节。它让数据处理代码更短、更声明式、更易测试。

### 怎么理解：两种范式对比

把 `[1, 2, 3, 4]` 每个元素平方，再过滤出偶数：

```python
# 命令式：一步步操作
nums = [1, 2, 3, 4]
squared = []
for n in nums:
    squared.append(n * n)
result = []
for n in squared:
    if n % 2 == 0:
        result.append(n)
print(result)  # 预期输出: [4, 16]
```

```python
# 函数式：声明"做什么"，链式组合
result = list(filter(lambda n: n % 2 == 0, map(lambda n: n * n, [1, 2, 3, 4])))
print(result)  # 预期输出: [4, 16]
```

函数式的核心三件套就是 **`map`（映射）、`filter`（过滤）、`reduce`（归约）**，加上 **`lambda`（匿名函数）** 配合使用。Python 不是纯函数式语言（Haskell 才是），但吸收了函数式精华。

### 横向对比：函数式 vs 推导式 vs for 循环

| 对比项 | `for` 循环 | 列表推导式 `[x for x in ...]` | `map/filter/reduce` |
|--------|-----------|-------------------------------|---------------------|
| 可读性 | 步骤清晰但冗长 | Pythonic、最推荐 | 链式时偏函数式，新手略陌生 |
| 性能 | 略慢 | 快（C 层优化） | map/filter 接近推导式 |
| 复杂逻辑 | 适合 | 简单变换适合 | 适合多步链式 + 复用函数 |
| 惰性求值 | 否 | 否 | 是（返回迭代器） |

**结论**：Python 里**简单变换优先用推导式**，需要链式多步、或函数复用、或处理惰性大数据流时用 `map/filter/reduce`。两者不是对立，而是互补。

### ⚠️ 常见坑

- **坑：以为函数式一定比循环快**。原因：简单场景推导式更快。正确做法：按可读性选，性能敏感再测。
- **坑：把所有循环都强行改成 map/filter**。原因：有副作用（写文件、改全局）的逻辑用函数式反而不清晰。正确做法：纯计算用函数式，有副作用用 for。

---

## 二、lambda 表达式：一次性的匿名函数

> 💡 **为什么需要 lambda？** 因为很多函数只用一次、逻辑就一行，专门 `def` 一个命名函数太啰嗦。比如排序时指定 `key`，你只想说"按第二个元素排"，写个 `lambda x: x[1]` 比定义 `def get_second(x): return x[1]` 简洁得多。

### 怎么用

语法：`lambda 参数1, 参数2: 表达式`

- 只能是**单个表达式**，不能有 `for`/`while`/多语句
- 自动 return 表达式结果
- 本质就是个函数对象，可赋值、可传参

```python
# 等价的两段代码
def add(x, y):
    return x + y

add_lambda = lambda x, y: x + y

print(add(3, 5))         # 预期输出: 8
print(add_lambda(3, 5))  # 预期输出: 8
print(type(add_lambda))  # 预期输出: <class 'function'>
```

### 试一试：lambda 在排序中的经典用法

```python
students = [
    {'name': '张三', 'score': 88},
    {'name': '李四', 'score': 95},
    {'name': '王五', 'score': 72},
]

# 按分数升序
sorted_asc = sorted(students, key=lambda s: s['score'])
print([s['name'] for s in sorted_asc])  # 预期输出: ['王五', '张三', '李四']

# 按分数降序
sorted_desc = sorted(students, key=lambda s: s['score'], reverse=True)
print([s['name'] for s in sorted_desc])  # 预期输出: ['李四', '张三', '王五']

# 按名字长度排
sorted_by_len = sorted(students, key=lambda s: len(s['name']))
print([s['name'] for s in sorted_by_len])  # 预期输出: ['张三', '李四', '王五']（都是两字，原顺序）
```

一点一例：本例演示"lambda 作为排序 key"。这是 lambda 最高频场景——`sorted`/`max`/`min` 的 `key` 参数。

### ⚠️ 常见坑

- **坑：lambda 里写多行逻辑**。原因：语法不允许。正确做法：复杂逻辑用 `def`，别硬塞 lambda。
- **坑：在循环里用 lambda 捕获循环变量**。原因：闭包延迟绑定，所有 lambda 都拿到最后一次的值。
  ```python
  funcs = [lambda: i for i in range(3)]
  print([f() for f in funcs])  # 预期输出: [2, 2, 2] 不是 [0, 1, 2]！
  ```
  正确做法：用默认参数固定 `lambda i=i: i`。
- **坑：给 lambda 赋名（`f = lambda x: x`）当普通函数用**。原因：PEP 8 建议此时用 `def`。正确做法：要命名就 `def`，lambda 只用于当场传参。

---

## 三、map()：批量映射

> 💡 **为什么需要 map？** 因为你有一堆数据要"挨个做同样的变换"，比如把字符串列表全转大写、把价格列表全打 8 折。写 for 循环要新建列表、append 三行，`map` 一行搞定且**惰性求值**（处理大数据流不占内存）。

### 怎么用

语法：`map(函数, 可迭代对象)` → 返回**迭代器**（Python 3），要用 `list()` 包一下才看到结果。

```python
nums = [1, 2, 3, 4]
result = map(lambda x: x * 2, nums)
print(result)        # 预期输出: <map object at 0x...>（迭代器）
print(list(result))  # 预期输出: [2, 4, 6, 8]
```

### 试一试：三个典型场景

```python
# 例1：批量类型转换
str_nums = ['1', '2', '3']
int_nums = list(map(int, str_nums))
print(int_nums)  # 预期输出: [1, 2, 3]

# 例2：多可迭代对象并行处理（map 接受多个）
list1 = [1, 2, 3]
list2 = [10, 20, 30]
sums = list(map(lambda a, b: a + b, list1, list2))
print(sums)  # 预期输出: [11, 22, 33]

# 例3：处理字典列表的某字段
users = [{'name': 'Tom', 'age': 20}, {'name': 'Jerry', 'age': 22}]
names = list(map(lambda u: u['name'], users))
print(names)  # 预期输出: ['Tom', 'Jerry']
```

一点一例：本例演示"map 三种用法"。注意例2 `map` 传了两个可迭代对象，函数也接收两个参数——这是 `map` 进阶用法，对应 Python 内置 `zip` 也能实现但 map 更直观。

### 进阶：map 与推导式对比

```python
# map 版
list(map(lambda x: x ** 2, range(5)))        # [0, 1, 4, 9, 16]
# 推导式版（更 Pythonic）
[x ** 2 for x in range(5)]                   # [0, 1, 4, 9, 16]
```

### ⚠️ 常见坑

- **坑：直接打印 `map(...)` 看不到结果**。原因：返回迭代器。正确做法：`list(map(...))`。
- **坑：迭代器只能遍历一次**。原因：迭代器耗尽即空。
  ```python
  m = map(str, [1, 2, 3])
  print(list(m))  # ['1', '2', '3']
  print(list(m))  # [] —— 已耗尽
  ```
  正确做法：要多次用就先转 list 存起来。
- **坑：函数和可迭代对象长度不匹配（多参数 map）**。原因：map 以**最短**为准。正确做法：确认长度或用 `itertools.zip_longest`。

---

## 四、filter()：按条件筛选

> 💡 **为什么需要 filter？** 因为你经常要"从一堆数据里挑出符合条件的"，比如删掉空字符串、选出及格分数。for + if 三行，filter 一行。和 map 一样惰性求值。

### 怎么用

语法：`filter(函数, 可迭代对象)` → 返回迭代器。函数返回 `True` 的元素被保留，`False` 被丢弃。

**关键**：filter 的函数接收**元素本身**，返回**布尔值**。

```python
nums = [1, 2, 3, 4, 5, 6]
evens = filter(lambda x: x % 2 == 0, nums)
print(list(evens))  # 预期输出: [2, 4, 6]
```

### 试一试：三个实用场景

```python
# 例1：过滤掉空字符串/None/0（filter(None, ...) 自动去掉 falsy 值）
data = ['hello', '', None, 'world', 0, 42]
clean = list(filter(None, data))
print(clean)  # 预期输出: ['hello', 'world', 42]

# 例2：筛选字典列表
students = [
    {'name': '张三', 'score': 55},
    {'name': '李四', 'score': 90},
    {'name': '王五', 'score': 78},
]
passed = list(filter(lambda s: s['score'] >= 60, students))
print([s['name'] for s in passed])  # 预期输出: ['李四', '王五']

# 例3：过滤字符串中的元音
def is_consonant(c):
    return c.isalpha() and c.lower() not in 'aeiou'
word = 'Hello World'
consonants = ''.join(filter(is_consonant, word))
print(consonants)  # 预期输出: HllWrld
```

一点一例：本例演示"filter 三种用法"。特别注意例1的 `filter(None, ...)` 是常用技巧——`None` 当函数表示"保留真值"，一行去空。

### ⚠️ 常见坑

- **坑：filter 函数写成"返回元素"而非"返回布尔"**。原因：filter 期望布尔返回值，非布尔会被真值测试。正确做法：函数里显式 `return x > 0` 而非 `return x`。
- **坑：filter 传 None 时以为过滤 None**。原因：`filter(None, ...)` 是过滤**所有假值**（空串、0、空列表、None 都会被删）。正确做法：只想删 None 用 `filter(lambda x: x is not None, ...)`。

---

## 五、reduce()：把多个值归约成一个

> 💡 **为什么需要 reduce？** 因为你经常要"把一列数据压缩成一个值"，比如求和、求积、找最大、把列表拼成树。map/filter 不改变元素数量，reduce 会把 n 个元素逐步合并成 1 个。它是函数式里最"高阶"的一个。

### 怎么用

**注意**：Python 3 把 `reduce` 移到了 `functools` 模块，要 `from functools import reduce`。

语法：`reduce(函数, 可迭代对象[, 初始值])`

函数接收两个参数：**累加器（accumulator）** 和 **当前元素**，返回新的累加器。

```python
from functools import reduce

# 求和：reduce 一步步合并
nums = [1, 2, 3, 4]
total = reduce(lambda acc, x: acc + x, nums)
print(total)  # 预期输出: 10  过程: ((((1)+2)+3)+4)
```

### 试一试：三个经典场景

```python
from functools import reduce

# 例1：求阶乘
factorial = reduce(lambda acc, x: acc * x, range(1, 6))
print(factorial)  # 预期输出: 120 (= 1*2*3*4*5)

# 例2：带初始值（避免空序列报错）
total = reduce(lambda acc, x: acc + x, [], 0)
print(total)  # 预期输出: 0（空列表 + 初始值 0，不报错）

# 例3：找最大值（演示 reduce 灵活性）
nums = [3, 1, 4, 1, 5, 9, 2, 6]
maximum = reduce(lambda a, b: a if a > b else b, nums)
print(maximum)  # 预期输出: 9

# 例4：嵌套字典展开（实战）
pairs = [('a', 1), ('b', 2), ('c', 3)]
d = reduce(lambda acc, kv: {**acc, kv[0]: kv[1]}, pairs, {})
print(d)  # 预期输出: {'a': 1, 'b': 2, 'c': 3}
```

一点一例：本例演示"reduce 四种场景"。注意例2的初始值——空序列无初始值会 `TypeError`，加初始值是稳健写法。

### ⚠️ 常见坑

- **坑：reduce 空序列不传初始值报错**。原因：reduce 至少需要一个值或初始值。正确做法：永远传初始值，更安全。
- **坑：reduce 写得太炫导致难读**。原因：reduce 本就抽象，嵌套逻辑更难懂。正确做法：简单求和/求积用 `sum()`/`math.prod()`，别用 reduce；只有真正需要"逐步合并"时才用。
- **坑：函数参数顺序写反**。原因：第一个参数是累加器、第二个是当前元素，写反逻辑就错。正确做法：记住 `lambda 累加器, 当前元素: ...`。

> 📖 **知识扩展**：Python 内置已有 `sum()`、`max()`、`min()`、`any()`、`all()`、`math.prod()`，覆盖了 reduce 90% 的简单场景。优先用内置，可读性远超 reduce。reduce 的真正价值在"自定义合并逻辑"（如例4 构建嵌套结构）。

---

## 六、组合使用：map + filter + reduce 链式处理

> 💡 **为什么需要组合？** 因为真实数据处理很少一步到位——先过滤、再变换、最后汇总，是典型三段式。函数式的魅力就在于这些操作可以像水管一样接起来，每段职责清晰。

### 试一试：完整数据处理流水线

```python
from functools import reduce

# 场景：从订单列表算"所有已付款订单的金额总和（打9折后）"
orders = [
    {'id': 1, 'amount': 100, 'paid': True},
    {'id': 2, 'amount': 200, 'paid': False},
    {'id': 3, 'amount': 300, 'paid': True},
    {'id': 4, 'amount': 50,  'paid': True},
]

# 步骤1: filter 筛已付款
paid = filter(lambda o: o['paid'], orders)
# 步骤2: map 取金额并打9折
discounted = map(lambda o: o['amount'] * 0.9, paid)
# 步骤3: reduce 求和
total = reduce(lambda acc, x: acc + x, discounted, 0)
print(total)  # 预期输出: 405.0  (100+300+50)*0.9 = 405
```

一点一例：本例演示"filter→map→reduce 三段链"。注意每一步的输出是下一步的输入，且全程惰性求值，大数据流也不爆内存。

### 横向对比：链式 map/filter vs 推导式

同样的事用推导式写：

```python
total = sum(o['amount'] * 0.9 for o in orders if o['paid'])
print(total)  # 预期输出: 405.0
```

**结论**：简单场景推导式 + `sum()` 更 Pythonic；函数式链式在需要"函数复用"或"显式流水线分步"时更清晰。

### ⚠️ 常见坑

- **坑：链式顺序写错**。原因：filter 在 map 后会多算一些被丢弃的元素。正确做法：先 filter 后 map，少做无用功。
- **坑：中途 `list()` 强制求值**。原因：破坏惰性，大数据爆内存。正确做法：只在最终需要结果时 `list()` 或 `sum()`。

---

## 七、生成器表达式：惰性求值的利器

> 💡 **为什么需要生成器表达式？** 因为 `map`/`filter` 返回迭代器（惰性），但列表推导式 `[x for x in ...]` 返回完整列表（急切求值）——处理百万级数据时一次性全进内存会爆。把方括号换圆括号变成生成器表达式 `(x for x in ...)`，就能像 map/filter 一样惰性求值，按需产出元素，内存占用恒定。它兼具推导式的可读性和函数式的惰性优势，是函数式编程的日常武器。

### 横向对比：列表推导式 vs 生成器表达式 vs map/filter

| 写法 | 返回类型 | 求值时机 | 内存占用 |
|------|---------|---------|---------|
| `[x*2 for x in range(n)]` | list | 立即全部算出 | O(n) |
| `(x*2 for x in range(n))` | generator | 按需算 | O(1) |
| `map(lambda x: x*2, range(n))` | map 迭代器 | 按需算 | O(1) |

### 试一试：三种写法等价对比

```python
# 列表推导式（急切，占内存）
squares_list = [x ** 2 for x in range(10)]
print(type(squares_list), squares_list)
# 预期输出: <class 'list'> [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]

# 生成器表达式（惰性，省内存）
squares_gen = (x ** 2 for x in range(10))
print(type(squares_gen))
# 预期输出: <class 'generator'>
print(list(squares_gen))  # 用 list() 触发求值
# 预期输出: [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]

# map（等价的函数式写法）
squares_map = map(lambda x: x ** 2, range(10))
print(list(squares_map))
# 预期输出: [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
```

一点一例：本例演示"三种写法等价但内存行为不同"。生成器表达式和 map 一样惰性，只在被消费（`list()`/`sum()`/`for`）时才计算。

### 试一试：生成器表达式 + sum 求和（最经典用法）

```python
# 场景：求 1 到 1000 万的平方和
# 错误：先建大列表，内存爆炸
# total = sum([x ** 2 for x in range(10_000_000)])  # 占几百 MB

# 正确：生成器表达式，按需算，内存 O(1)
total = sum(x ** 2 for x in range(10_000_000))
print(total)  # 预期输出: 333333283333335000000（瞬间，内存恒定）

# 注意：sum() 的参数不用额外括号，sum(x**2 for x in ...) 即可
```

一点一例：本例演示"生成器表达式配合 sum 省内存"。这是 Python 里最推荐的"大数据求和"写法——`sum(生成器表达式)` 既简洁又高效，比 `reduce` 简洁太多。

### 进阶：生成器表达式也能带条件

```python
# 求偶数的平方和
total = sum(x ** 2 for x in range(100) if x % 2 == 0)
print(total)  # 预期输出: 816650  (= 0²+2²+...+98²)

# 等价于 filter + map + sum 的组合
total2 = sum(map(lambda x: x ** 2, filter(lambda x: x % 2 == 0, range(100))))
print(total == total2)  # 预期输出: True
```

对比可见：生成器表达式 `sum(x ** 2 for x in range(100) if x % 2 == 0)` 比 `sum(map(...filter(...)))` 可读性强太多。这就是为什么实际项目里**简单变换优先用生成器表达式**，map/filter 留给需要函数复用的场景。

### ⚠️ 常见坑

- **坑：生成器只能消费一次**。原因：和 map 一样耗尽即空。正确做法：要多次用就先 `list()` 存起来，或重新创建生成器。
  ```python
  g = (x for x in range(3))
  print(list(g))  # [0, 1, 2]
  print(list(g))  # [] —— 已耗尽
  ```
- **坑：生成器表达式传给需要 len() 的函数**。原因：生成器没有 `__len__`。正确做法：先转 list，或用 `len(list(g))`（会消费生成器）。
- **坑：嵌套生成器表达式可读性骤降**。原因：多层嵌套比推导式还难读。正确做法：超过两层就拆成显式 for 循环或函数链。

> 📖 **知识扩展**：生成器表达式是"生成器函数"的语法糖。生成器函数用 `yield` 关键字，能写更复杂的惰性逻辑（如读大文件按行处理、无限序列）。生成器表达式只能做简单变换，复杂场景要用 `yield` 函数。两者底层都是 generator 对象，共享惰性求值特性。

---

## 八、进阶：偏函数 partial 与 sorted 高级用法

> 💡 **为什么需要偏函数？** 因为你有一个通用函数，但经常只用其中几个固定参数。比如 `int(x, base)` 把字符串转数字，base=2 是转二进制，你想要个"专门转二进制"的函数。`functools.partial` 把参数"冻结"，生成专用函数，比 lambda 更适合多参数场景。

### 试一试：partial 固定参数

```python
from functools import partial

# int 函数第二个参数是 base
int('1010', 2)  # 10（二进制 1010 = 十进制 10）

# 用 partial 固定 base=2，生成专用函数
bin2dec = partial(int, base=2)
print(bin2dec('1010'))    # 预期输出: 10
print(bin2dec('11111111'))  # 预期输出: 255

# 同理做十六进制转十进制
hex2dec = partial(int, base=16)
print(hex2dec('FF'))      # 预期输出: 255
```

一点一例：本例演示"partial 固定参数生成专用函数"。对比 `lambda s: int(s, 2)`，partial 能保留原函数的元信息（`__name__`、签名），调试更友好。

### 试一试：sorted 的 key 进阶

```python
# 多关键字排序：先按分数降序，分数相同按名字升序
students = [
    {'name': '张三', 'score': 88},
    {'name': '李四', 'score': 95},
    {'name': '王五', 'score': 88},
    {'name': '赵六', 'score': 95},
]
result = sorted(students, key=lambda s: (-s['score'], s['name']))
for s in result:
    print(s['name'], s['score'])
# 预期输出:
# 李四 95
# 赵六 95
# 张三 88
# 王五 88
```

> 📖 **知识扩展**：多字段排序用 `(-score, name)` 的元组技巧，比写 `cmp` 函数简洁得多。但负号技巧只对数字有效，字符串要排序得用 `operator.itemgetter` 或多次 `sorted`。

### 试一试：用 operator 替代 lambda

`operator` 模块提供常见运算的函数形式，比 lambda 更快更可读，是函数式编程的好搭档：

```python
from operator import itemgetter, attrgetter

students = [
    {'name': '张三', 'score': 88},
    {'name': '李四', 'score': 95},
]

# lambda 写法
sorted(students, key=lambda s: s['score'])
# itemgetter 写法（更快、更清晰）
sorted(students, key=itemgetter('score'))

# 多字段一起取
sorted(students, key=itemgetter('score', 'name'))

# attrgetter 取对象属性（替代 lambda o: o.name）
class Stu:
    def __init__(self, name, score):
        self.name, self.score = name, score
objs = [Stu('张三', 88), Stu('李四', 95)]
sorted(objs, key=attrgetter('score'))
```

一点一例：本例演示"operator 替代 lambda"。`itemgetter('score')` 等价于 `lambda s: s['score']`，但底层是 C 实现、运行更快，且语义更明确——这是函数式代码进阶的标志。

### ⚠️ 常见坑

- **坑：partial 和 lambda 混用搞不清**。原因：两者功能重叠。正确做法：单参数简单变换用 lambda，固定多参数用 partial。
- **坑：sorted 的 key 返回元组但混用升降序**。原因：元组排序默认全升序。正确做法：数字用负号、字符串用多次排序（先排次要、再排主要）。

---

## ✅ 你已经学会了什么

- [ ] 函数式编程思想与命令式对比
- [ ] map/filter/reduce vs 推导式 vs for 循环的选型
- [ ] lambda 匿名函数的语法与排序场景
- [ ] lambda 闭包延迟绑定陷阱
- [ ] map 批量映射、多可迭代对象并行
- [ ] filter 条件筛选、`filter(None, ...)` 去假值
- [ ] reduce 归约、初始值、与内置 sum/max 的取舍
- [ ] map + filter + reduce 链式流水线
- [ ] 偏函数 partial 固定参数
- [ ] operator 模块替代 lambda
- [ ] sorted 多关键字排序
- [ ] 生成器表达式与惰性求值

## 📝 学习建议与心智模型

函数式编程的精髓不在于"用 map 替代所有循环"，而在于**用"做什么"取代"怎么做"的思维方式**。当你写代码时先问自己"我要得到什么结果"，而不是"我要怎么一步步算"，你就摸到了函数式的门道。Python 不是纯函数式语言，它吸收了函数式最实用的部分——map/filter/reduce、lambda、生成器、闭包——其余的留给命令式。

选型时记住这条优先级：简单变换用列表推导式或生成器表达式（最 Pythonic）；需要函数复用或显式流水线用 map/filter；需要逐步合并成单值用 reduce（但先看内置 sum/max/any/all 能否替代）；固定参数生成专用函数用 partial。不要为了"函数式"而函数式，可读性永远是第一位的。

最容易踩的坑是 lambda 闭包的延迟绑定——循环里创建 lambda 捕获循环变量时，所有 lambda 都拿到最终值。遇到这类问题用默认参数 `lambda i=i: i` 固定值即可。另外，生成器和迭代器只能消费一次，要重复使用务必先转 list，这是函数式数据流处理的常识。

## 📚 延伸阅读

- `itertools` 模块：`chain`/`groupby`/`accumulate`/`zip_longest`，函数式数据流神器
- 生成器函数 `yield`：比生成器表达式更强，能写复杂惰性逻辑
- `functools.singledispatch`：基于类型的分派，函数式替代继承
- 装饰器（见 `python_decorator.md`）：函数式的高阶应用
