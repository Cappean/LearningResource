# 魔法函数与上下文管理器（Magic Methods & Context Manager）

> 📌 **适用版本**：Python 3.10+ / 通用
> 📖 **前置要求**：建议先看 `python_decorator.md`（`@contextmanager` 是装饰器）、面向对象基础（类、实例、self）

---

## 一、魔法函数总览：Python 对象模型的"暗号"

> 💡 **为什么需要魔法函数？** 因为你写 `len(obj)`、`obj[0]`、`for x in obj`、`print(obj)`、`a + b` 时，Python 不是凭空知道怎么做的——它在背后调用对象上的"双下划线方法"（dunder methods，如 `__len__`、`__getitem__`、`__iter__`、`__str__`、`__add__`）。这些方法就是对象和 Python 语法之间的"接口"。给自定义类实现这些方法，你的类就能像内置类型一样被 `len()`、被 `for` 遍历、被 `+` 相加——这就是"Pythonic"的核心。

### 怎么理解：魔法函数 = 协议 = 鸭子类型

Python 不靠"继承某个基类"来获得能力，而靠"实现了什么魔法方法"——这叫**鸭子类型**（"看起来像鸭子，就叫鸭子"）。实现了 `__iter__` 就是可迭代的，实现了 `__len__` 就是支持 `len()` 的，不必继承任何类。

| 你写的代码 | Python 实际调用的方法 | 方法名 |
|-----------|---------------------|--------|
| `len(obj)` | `obj.__len__()` | 长度 |
| `obj[0]` | `obj.__getitem__(0)` | 取元素 |
| `obj[0] = x` | `obj.__setitem__(0, x)` | 设元素 |
| `for x in obj` | `obj.__iter__()` 或 `obj.__getitem__()` | 迭代 |
| `a + b` | `a.__add__(b)` | 加法 |
| `a == b` | `a.__eq__(b)` | 等于 |
| `print(obj)` | `obj.__str__()` | 字符串表示 |
| `repr(obj)` | `obj.__repr__()` | 调试表示 |
| `with obj as x` | `obj.__enter__()` / `obj.__exit__()` | 上下文管理 |
| `bool(obj)` | `obj.__bool__()` | 真值测试 |

### 横向对比：魔法函数 vs 普通方法 vs 继承

| 方案 | 何时用 |
|------|--------|
| 普通方法 `def get_size(self)` | 自定义功能，没有语法糖对应 |
| 魔法函数 `def __len__(self)` | 想让你的对象支持内置语法（`len()`/`[]`/`+`） |
| 继承 `class MyList(list)` | 想直接复用内置类型全部能力 |

**结论**：要"融入 Python 语法"就实现魔法函数；要"复用内置类型实现"才继承。优先魔法函数，组合优于继承。

### ⚠️ 常见坑

- **坑：自己调用 `obj.__len__()` 而非 `len(obj)`**。原因：Python 约定魔法函数由解释器调用，你调普通函数即可。正确做法：永远用 `len(obj)`，让解释器去调 `__len__`。
- **坑：魔法函数名拼错（如 `__lens__`）**。原因：拼错就不被识别，没报错也没效果。正确做法：用 IDE 自动补全，或查官方文档。
- **坑：滥用魔法函数实现业务逻辑**。原因：魔法函数是协议，语义固定。正确做法：业务方法用普通命名，别让 `__add__` 干"加好友"这种非数学语义的事。

---

## 二、对象表示：`__str__` 与 `__repr__`

> 💡 **为什么需要这两个？** 因为默认 `print(对象)` 输出 `<__main__.Student object at 0x7f...>` 一串乱码，调试和日志里全是这种垃圾。实现 `__str__` 让用户看友好信息、`__repr__` 让开发者看精确信息。

### 怎么用：两者分工

- `__str__`：给**终端用户**看，`print(obj)` / `str(obj)` 调用，要求可读
- `__repr__`：给**开发者**看，`repr(obj)` / 交互式直接输 obj 调用，要求精确（理想是"能复制粘贴重建对象"的代码）

只实现一个时：`__repr__` 会作为 `__str__` 的后备，所以**至少实现 `__repr__`**。

### 试一试：完整示例

```python
class Student:
    def __init__(self, name, score):
        self.name = name
        self.score = score

    def __repr__(self):
        # 开发者视角：精确到能重建
        return f'Student(name={self.name!r}, score={self.score!r})'

    def __str__(self):
        # 用户视角：友好可读
        return f'学生 {self.name}（分数 {self.score}）'

s = Student('张三', 88)
print(s)        # 预期输出: 学生 张三（分数 88）  —— 走 __str__
print(repr(s))  # 预期输出: Student(name='张三', score=88)  —— 走 __repr__
print(f'{s!r}') # 预期输出: Student(name='张三', score=88)  —— !r 强制 repr
print([s])      # 预期输出: [Student(name='张三', score=88)]  —— 列表里元素走 __repr__
```

一点一例：本例演示"str vs repr 区别"。注意 `print([s])` 列表里的元素走 `__repr__` 不是 `__str__`——这是常见困惑点：`print(容器)` 总用 repr。

> 📖 **知识扩展**：`{self.name!r}` 里的 `!r` 是 format spec，等价于 `repr(self.name)`，会带引号：`'张三'` 而非 `张三`。对应的还有 `!s`（str）、`!a`（ascii）。repr 里用 `!r` 能让字符串带引号，重建时更准确。

### ⚠️ 常见坑

- **坑：只实现 `__str__`，列表里打印还是乱码**。原因：容器内元素走 `__repr__`。正确做法：至少实现 `__repr__`，它作 `__str__` 后备。
- **坑：`__repr__` 返回非字符串**。原因：协议要求返回 str。正确做法：永远 `return f'...'`，别 return 对象。

---

## 三、比较与运算：`__eq__` / `__lt__` / `__add__` 等

> 💡 **为什么需要这些？** 因为你想让自定义对象能 `==`、能 `>`、能 `+`。比如 `Money(10) + Money(20)` 自动等于 `Money(30)`、`Student('张三') == Student('张三')` 按名字判等。不实现这些方法，`==` 默认比内存地址，两个内容相同的对象也不相等。

### 怎么用：常见运算魔法函数

| 运算 | 方法 | 示例 |
|------|------|------|
| `==` | `__eq__` | `a == b` → `a.__eq__(b)` |
| `!=` | `__ne__`（默认走 `__eq__` 取反） | `a != b` |
| `<` | `__lt__` | `a < b` |
| `<=` | `__le__` | `a <= b` |
| `>` | `__gt__` | `a > b` |
| `>=` | `__ge__` | `a >= b` |
| `+` | `__add__` | `a + b` |
| `-` | `__sub__` | `a - b` |
| `len()` | `__len__` | `len(a)` |
| `[]` | `__getitem__` | `a[0]` |
| `in` | `__contains__`（默认走 `__iter__`） | `x in a` |

### 试一试：Money 类支持运算与比较

```python
from functools import total_ordering

@total_ordering  # 只实现 __eq__ 和 __lt__，自动补全 __le__/__gt__/__ge__
class Money:
    def __init__(self, amount):
        self.amount = amount

    def __repr__(self):
        return f'Money({self.amount})'

    def __eq__(self, other):
        if not isinstance(other, Money):
            return NotImplemented  # 让对方去处理，别强行比
        return self.amount == other.amount

    def __lt__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        return self.amount < other.amount

    def __add__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.amount + other.amount)

    def __len__(self):
        return abs(self.amount)  # 演示用，语义略牵强

a = Money(10)
b = Money(20)
c = Money(10)

print(a == c)       # 预期输出: True（按 amount 判等，不是比地址）
print(a < b)        # 预期输出: True
print(a <= c)       # 预期输出: True（total_ordering 自动补）
print(a + b)        # 预期输出: Money(30)
print(len(a))       # 预期输出: 10
print(sorted([b, a, c]))  # 预期输出: [Money(10), Money(10), Money(20)]
```

一点一例：本例演示"运算符重载 + total_ordering"。`@total_ordering` 是装饰器实用技巧——只要实现 `__eq__` 和任一比较（`__lt__`），其余三个自动派生，省去写 4 个相同逻辑的方法。

> 📖 **知识扩展**：`NotImplemented`（不是 `NotImplementedError`！）是返回值，告诉 Python"我不处理这个类型，让对方试试"。返回 `NotImplemented` 后 Python 会尝试反运算 `b.__radd__(a)`，都不行才报 `TypeError`。比直接 `raise TypeError` 更灵活，支持混合类型运算。

### ⚠️ 常见坑

- **坑：`__eq__` 里 `return NotImplemented` 写成 `raise TypeError`**。原因：剥夺了对方类型处理机会。正确做法：类型不匹配返回 `NotImplemented`。
- **坑：只实现 `__eq__` 不实现 `__hash__`**。原因：实现 `__eq__` 后对象默认不可哈希（不能当 dict key、不能进 set）。正确做法：可变对象保持默认（不哈希），不可变对象实现 `__hash__`。
- **坑：`__add__` 修改 self 而非返回新对象**。原因：`+` 应产生新值，不该改原对象。正确做法：`return Money(self.amount + other.amount)`，原对象不动。

---

## 四、容器协议：`__len__` / `__getitem__` / `__setitem__` / `__contains__`

> 💡 **为什么需要容器协议？** 因为你写了个自定义集合类（如学生列表、购物车），希望它能像 list 一样 `len(cart)`、`cart[0]`、`cart[0] = x`、`'张三' in cart`。实现这几个方法，你的类就和 list 一样好用，使用者零学习成本。

### 试一试：自定义购物车

```python
class ShoppingCart:
    def __init__(self):
        self._items = []  # 内部用 list 存储

    def __len__(self):
        """支持 len(cart)"""
        return len(self._items)

    def __getitem__(self, index):
        """支持 cart[0]、cart[-1]、切片 cart[1:3]"""
        return self._items[index]

    def __setitem__(self, index, value):
        """支持 cart[0] = item"""
        self._items[index] = value

    def __delitem__(self, index):
        """支持 del cart[0]"""
        del self._items[index]

    def __contains__(self, item):
        """支持 'x' in cart，比默认遍历更快"""
        return item in self._items

    def __repr__(self):
        return f'ShoppingCart({self._items})'

    def add(self, item):
        self._items.append(item)

cart = ShoppingCart()
cart.add('苹果')
cart.add('香蕉')
print(len(cart))       # 预期输出: 2
print(cart[0])         # 预期输出: 苹果
print('苹果' in cart)  # 预期输出: True
cart[1] = '橘子'
print(cart)            # 预期输出: ShoppingCart(['苹果', '橘子'])
del cart[0]
print(cart)            # 预期输出: ShoppingCart(['橘子'])
print(cart[-1])        # 预期输出: 橘子（负索引自动支持，因为转给 list）
```

一点一例：本例演示"完整容器协议"。注意 `__getitem__` 把索引透传给内部 list，所以负索引、切片都自动支持——这是"组合优于继承"的典范。

### ⚠️ 常见坑

- **坑：`__getitem__` 不支持切片**。原因：直接 `self._items[int(index)]`，切片会报错。正确做法：透传给支持切片的对象，或用 `isinstance(index, slice)` 分支处理。
- **坑：忘了 `__contains__` 导致 `in` 慢**。原因：没 `__contains__` 时 Python 退回 `__iter__` 逐个遍历。正确做法：内部有 list/set 就实现 `__contains__` 走 O(1) 查找。

---

## 五、可迭代与迭代器：`__iter__` / `__next__`

> 💡 **为什么需要这两个？** 因为你想让自己的对象能 `for x in obj` 遍历。Python 的 for 循环背后是迭代器协议：`for` 先调 `__iter__()` 拿迭代器，再反复调迭代器的 `__next__()` 直到 `StopIteration`。理解这套机制才能写自定义遍历逻辑（如懒加载大文件、生成斐波那契数列）。

### 怎么区分：可迭代 vs 迭代器

- **可迭代对象（Iterable）**：实现 `__iter__`，能 `for` 遍历。如 list、dict、str。
- **迭代器（Iterator）**：实现 `__iter__` + `__next__`，是"遍历的执行者"。迭代器自身也是可迭代的。
- 关系：`for x in obj` → `iter(obj)` 调 `obj.__iter__()` 返回迭代器 → 反复 `next()` 调迭代器 `__next__()`。

### 试一试：自定义可迭代范围

```python
class NumberRange:
    """自定义数字范围，演示可迭代协议"""
    def __init__(self, start, end, step=1):
        self.start = start
        self.end = end
        self.step = step

    def __iter__(self):
        # 每次迭代返回一个新的迭代器实例（这样能重复遍历）
        return NumberRangeIterator(self.start, self.end, self.step)

class NumberRangeIterator:
    def __init__(self, start, end, step):
        self.current = start
        self.end = end
        self.step = step

    def __iter__(self):  # 迭代器自身也可迭代，返回自己
        return self

    def __next__(self):
        if self.current >= self.end:
            raise StopIteration  # 遍历结束必须抛这个
        value = self.current
        self.current += self.step
        return value

# 使用
r = NumberRange(1, 5)
for x in r:
    print(x, end=' ')   # 预期输出: 1 2 3 4
print()
for x in r:             # 可重复遍历（因为 __iter__ 每次返回新迭代器）
    print(x, end=' ')   # 预期输出: 1 2 3 4
```

一点一例：本例演示"可迭代对象 + 迭代器分离"。这是标准模式——可迭代对象"能多次遍历"，迭代器"一次性耗尽"。list 之所以能反复 for，就是每次 `iter(list)` 返回新迭代器。

### 进阶：用生成器简化（推荐）

```python
class NumberRange:
    def __init__(self, start, end, step=1):
        self.start, self.end, self.step = start, end, step

    def __iter__(self):
        # 生成器函数自动返回迭代器，省去写 Iterator 类
        current = self.start
        while current < self.end:
            yield current
            current += self.step

for x in NumberRange(1, 5):
    print(x, end=' ')  # 预期输出: 1 2 3 4
```

> 📖 **知识扩展**：`yield` 让函数变生成器，调用时返回 generator 对象，generator 自动实现 `__iter__` 和 `__next__`。99% 场景用生成器实现 `__iter__`，比手写迭代器类简洁得多。生成器细节属进阶话题，这里只需知道"yield 替代手写迭代器"。

### ⚠️ 常见坑

- **坑：`__next__` 忘了 `raise StopIteration`**。原因：for 循环不知道何时停，变死循环。正确做法：结束必须抛 `StopIteration`。
- **坑：可迭代对象和迭代器合一导致只能遍历一次**。原因：`__iter__` 里 `return self` 而非新迭代器。正确做法：可迭代对象的 `__iter__` 应返回**新**迭代器（或生成器），别 return self。
- **坑：在 `__next__` 里改 `self.start` 污染对象状态**。原因：共享状态导致重复遍历出错。正确做法：迭代器内部用独立变量 `current`。

---

## 六、上下文管理器：`__enter__` / `__exit__`

> 💡 **为什么需要上下文管理器？** 因为你经常要"申请资源-用-释放资源"——打开文件、连数据库、加锁、开网络会话。手写 `open`+`close` 一旦中间抛异常，`close` 就漏了，资源泄漏。`with` 语句保证**无论是否异常，资源必释放**——靠的就是 `__enter__` 和 `__exit__` 两个魔法方法。

### 怎么用：with 语句原理

```python
with obj as x:
    # 用 x
    pass
```

等价于：

```python
manager = obj
x = manager.__enter__()   # 进入时调用
try:
    # 用 x
    pass
finally:
    manager.__exit__(...)  # 退出时必调用（无论是否异常）
```

### 试一试：自定义文件管理器

```python
class MyFile:
    def __init__(self, filename, mode):
        self.filename = filename
        self.mode = mode
        self.file = None

    def __enter__(self):
        print(f'打开文件 {self.filename}')
        self.file = open(self.filename, self.mode)
        return self.file  # 返回值赋给 as 后的变量

    def __exit__(self, exc_type, exc_val, exc_tb):
        print(f'关闭文件 {self.filename}')
        self.file.close()
        return False  # False 表示不吞异常，继续向上抛

# 使用
with MyFile('test.txt', 'w') as f:
    f.write('hello')
    # 哪怕这里 raise，__exit__ 也会被调用
# 预期输出:
# 打开文件 test.txt
# 关闭文件 test.txt
```

一点一例：本例演示"自定义上下文管理器全流程"。三个细节：①`__enter__` 的返回值赋给 `as f`；②`__exit__` 三个参数接异常信息；③`__exit__` 返回 False 让异常继续传播。

### `__exit__` 三个参数详解

`__exit__(self, exc_type, exc_val, exc_tb)`：
- `exc_type`：异常类（如 `ValueError`），无异常时为 `None`
- `exc_val`：异常实例（如 `ValueError('x')`），无异常时为 `None`
- `exc_tb`：traceback 对象，无异常时为 `None`
- **返回值**：返回 True 表示"吞掉异常不再传播"，返回 False/None 表示"异常继续抛"。生产环境**几乎永远返回 False**——吞异常会掩盖 bug。

### 试一试：异常时也保证清理

```python
class Timer:
    def __enter__(self):
        import time
        self.start = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        elapsed = time.time() - self.start
        print(f'耗时 {elapsed:.3f}s')
        if exc_type is not None:
            print(f'发生了异常: {exc_val}')
        return False  # 不吞异常

with Timer():
    print('开始任务')
    raise ValueError('故意出错')
    # 预期输出:
    # 开始任务
    # 耗时 0.000s
    # 发生了异常: 故意出错
    # 然后 ValueError 继续向上抛
```

一点一例：本例演示"with 块内抛异常时 `__exit__` 仍被调用"。这就是上下文管理器的核心价值——**异常安全**。

### ⚠️ 常见坑

- **坑：`__enter__` 忘了 return**。原因：返回 None，`as x` 的 x 变 None。正确做法：`__enter__` 必须 return 你想暴露的对象。
- **坑：`__exit__` 返回 True 吞掉所有异常**。原因：bug 被静默掩盖，难调试。正确做法：除非有明确理由（如重试装饰器吞特定异常），永远返回 False。
- **坑：`__exit__` 里抛新异常**。原因：原异常被新异常覆盖。正确做法：`__exit__` 内部用 try/except，别让它抛。

---

## 七、`contextlib`：用生成器写上下文管理器

> 💡 **为什么需要 contextlib？** 因为用类写上下文管理器要写 `__enter__`/`__exit__` 两个方法，简单场景太重。`@contextmanager` 装饰器让你用生成器函数一行搞定——`yield` 之前是 `__enter__`、之后是 `__exit__`。90% 简单场景用这个。

### 怎么用：`@contextmanager` 模板

```python
from contextlib import contextmanager

@contextmanager
def my_context():
    # setup 代码（相当于 __enter__）
    print('进入')
    resource = '资源'
    try:
        yield resource  # yield 的值赋给 as 变量
        # yield 之后是正常退出（无异常）
    finally:
        # teardown 代码（相当于 __exit__），无论是否异常都执行
        print('退出')
```

### 试一试：用 contextmanager 实现计时器

```python
from contextlib import contextmanager
import time

@contextmanager
def timer(name='任务'):
    start = time.time()
    try:
        yield  # 不 yield 值，只是占位
    finally:
        print(f'{name} 耗时 {time.time() - start:.3f}s')

with timer('数据处理'):
    total = sum(range(10_000_000))
    print(f'结果 {total}')
# 预期输出:
# 结果 49999995000000
# 数据处理 耗时 0.3xx s
```

一点一例：本例演示"用 @contextmanager 写计时器"。对比上面用类写的 Timer，生成器版本代码量减半，可读性更高。

### 试一试：处理异常（拿到异常对象）

```python
from contextlib import contextmanager

@contextmanager
def ignore_error(exc_type):
    try:
        yield
    except exc_type as e:
        print(f'忽略异常: {e}')

with ignore_error(ValueError):
    print('执行')
    raise ValueError('一个错')
    raise TypeError('不会被忽略')
# 预期输出:
# 执行
# 忽略异常: 一个错
# TypeError 继续向上抛（因为只忽略 ValueError）
```

一点一例：本例演示"contextmanager 捕获特定异常"。`try/except` 包住 `yield`，能拿到 `with` 块内抛的异常并选择性吞掉——等价于 `__exit__` 返回 True 的语义。

> 📖 **知识扩展**：`contextlib` 还有 `suppress(exc)` 直接忽略指定异常、`closing(thing)` 给只有 `close()` 方法但没 `__enter__` 的对象加 with 支持、`ExitStack` 动态管理多个上下文。生产代码优先用标准库，别重复造轮子。

### ⚠️ 常见坑

- **坑：`@contextmanager` 函数忘了 `yield`**。原因：不是生成器，装饰器报错。正确做法：必须有且仅有一个 `yield`。
- **坑：yield 前后逻辑写反**。原因：yield 前是 setup、yield 后是 teardown。正确做法：牢记"前 setup、后 teardown"。
- **坑：finally 块里访问 yield 出去的资源**。原因：资源可能已被使用者关闭。正确做法：teardown 只做自己的清理，别碰暴露出去的资源内部状态。

---

## 八、实战场景：上下文管理器都用在哪

> 💡 **为什么汇总实战？** 因为初学者学了语法却不知道哪些场景该用 with。下面 4 个场景是高频生产用法，记住这些模式直接套项目。

### 试一试：数据库连接（异常安全）

```python
from contextlib import contextmanager

@contextmanager
def db_connection(conn_str):
    conn = None
    try:
        # 模拟连接数据库
        conn = {'conn_str': conn_str, 'closed': False}
        print('数据库已连接')
        yield conn
    finally:
        if conn:
            conn['closed'] = True
            print('数据库已关闭')

with db_connection('mysql://localhost') as conn:
    print(f'使用 {conn["conn_str"]}')
    # 哪怕这里 SQL 报错，连接也会被关闭
# 预期输出:
# 数据库已连接
# 使用 mysql://localhost
# 数据库已关闭
```

### 试一试：线程锁（标准库版）

```python
import threading

lock = threading.Lock()
# threading.Lock 本身就是上下文管理器，开箱即用
with lock:
    print('临界区，同一时刻只有一个线程能进')
# 离开 with 自动释放锁，哪怕异常也不死锁
```

### 试一试：临时切换工作目录

```python
from contextlib import contextmanager
import os

@contextmanager
def cd(path):
    old = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)  # 离开 with 自动切回原目录

with cd('/tmp'):
    print(os.getcwd())  # 预期输出: /tmp
print(os.getcwd())      # 预期输出: 原目录（自动切回）
```

一点一例：本例演示"with 管理环境状态"。这种"临时改全局、用完恢复"的模式，用 with 比手动 try/finally 安全得多——这是装饰器、上下文管理器共同的"资源即用即释放"哲学。

### 试一试：临时重定向标准输出

```python
from contextlib import contextmanager
import sys
import io

@contextmanager
def capture_stdout():
    """临时把 print 输出捕获到字符串，离开 with 恢复"""
    old = sys.stdout
    buf = io.StringIO()
    sys.stdout = buf
    try:
        yield buf
    finally:
        sys.stdout = old  # 必须恢复，否则后续 print 全废

with capture_stdout() as out:
    print('这行不会显示在屏幕')
    print('而是进缓冲区')
print('捕获到:', out.getvalue().strip())
# 预期输出: 捕获到: 这行不会显示在屏幕 \n 而是进缓冲区
```

一点一例：本例演示"with 管理 sys.stdout 重定向"。测试框架常这么干——捕获被测函数的 print 输出做断言。finally 里恢复 stdout 是命脉，漏了整个程序就"失声"了。这类"借全局、用完还"的场景正是上下文管理器的拿手好戏。

### ⚠️ 常见坑

- **坑：在 with 块外用资源**。原因：with 退出资源已释放。正确做法：所有资源使用都在 with 块内。
- **坑：嵌套 with 时顺序错乱**。原因：后开的先关。正确做法：牢记"栈式"——先开的最后关，数据库连接先开、游标后开。
  ```python
  with db_connection() as conn, conn.cursor() as cur:  # Python 3.10+ 多 with 语法
      cur.execute('SELECT 1')
  ```
- **坑：`@contextmanager` 函数里提前 return**。原因：没到 yield 就退出，teardown 没跑。正确做法：确保 yield 一定被执行，别在 yield 前加条件 return。

---

## ✅ 你已经学会了什么

- [ ] 魔法函数（dunder methods）概念与鸭子类型
- [ ] `__str__` vs `__repr__` 的分工与容器走 repr
- [ ] 比较与运算符重载 `__eq__`/`__lt__`/`__add__` + `@total_ordering`
- [ ] `NotImplemented` 的正确用法
- [ ] 容器协议 `__len__`/`__getitem__`/`__setitem__`/`__contains__`
- [ ] 可迭代对象 vs 迭代器、`__iter__`/`__next__`/`StopIteration`
- [ ] 用生成器简化 `__iter__`
- [ ] 上下文管理器 `__enter__`/`__exit__` 与异常安全
- [ ] `__exit__` 三参数与返回值语义
- [ ] `@contextmanager` 装饰器写法
- [ ] 实战：文件、数据库、锁、临时环境、输出重定向

## 📝 学习建议与心智模型

魔法函数和上下文管理器是理解 Python 对象模型的钥匙。核心心智模型只有一句话：**你定义的方法名决定了 Python 语法如何对待你的对象**。实现 `__len__`，`len()` 就能用；实现 `__iter__`，`for` 就能遍历；实现 `__enter__`/`__exit__`，`with` 就能管理。这种"协议驱动"的设计让自定义类无缝融入 Python 语法，是 Python 优雅的根源。

初学者最容易犯的错是"记住语法却不知道何时用"。给你三条判断标准：第一，当你希望自定义对象像内置类型一样被 `len()`、`[]`、`+`、`for` 操作时，去实现对应魔法函数；第二，当你需要"无论是否异常都保证清理"时，写上下文管理器；第三，当资源获取和释放成对出现（打开/关闭、加锁/解锁、连接/断开）时，第一个念头就应是 `with`。

关于魔法函数不要过度实现——只实现你真正需要的。每个魔法函数都有明确语义，强行实现用不到的只会增加维护负担和出错概率。生产代码里，优先用标准库的 `contextlib` 和 `dataclasses`，它们已经把常见魔法函数封装好，比自己手写更稳健。

## 📚 延伸阅读

- `collections.abc` 模块：抽象基类明确协议契约
- `dataclasses` + `__eq__`/`__repr__` 自动生成
- 异步上下文管理器 `__aenter__`/`__aexit__` + `async with`
- `contextlib.ExitStack`：动态管理多个资源
- 全部魔法方法见 Python 文档「Data model」章节
