# 装饰器详解（Decorator）

> 📌 **适用版本**：Python 3.10+ / 通用
> 📖 **前置要求**：建议先看 `python_functional.md`（函数是一等公民）、闭包基础、`*args/**kwargs`

---

## 一、为什么需要装饰器：从"重复代码"说起

> 💡 **为什么需要装饰器？** 因为你在多个函数里反复写同样的"周边逻辑"——计时、打日志、权限校验、缓存结果、异常重试。这些逻辑和业务无关却到处复制粘贴，改一处要改十处。装饰器让你"在不改原函数代码的前提下，给它套一层外壳"，业务函数保持纯净，横切逻辑统一管理。这是 Python 标志性语法，面试必考。

### 怎么理解：装饰器本质是"函数变换器"

装饰器是一个**接收函数、返回新函数**的函数。语法糖 `@decorator` 等价于 `func = decorator(func)`。

```python
# 手动版：理解原理
def my_decorator(func):
    def wrapper():
        print('函数执行前')
        func()
        print('函数执行后')
    return wrapper

def hello():
    print('hello')

hello = my_decorator(hello)  # 手动装饰
hello()
# 预期输出:
# 函数执行前
# hello
# 函数执行后
```

```python
# 语法糖版：@ 等价于上面手动赋值
@my_decorator
def hello():
    print('hello')

hello()  # 输出同上
```

`@my_decorator` 放在 `def hello` 上面，Python 会在定义完 `hello` 后**立即**执行 `hello = my_decorator(hello)`。所以装饰器是"定义时"生效，不是"调用时"。

### 横向对比：装饰器 vs 继承 vs 切面

| 横切逻辑方案 | 优点 | 缺点 |
|--------------|------|------|
| 复制粘贴 | 简单 | 改一处要改十处，易漏 |
| 继承（父类方法） | OOP 标准做法 | 强耦合类层级，函数场景不适用 |
| 装饰器 | 函数级复用、解耦、可叠加 | 多层嵌套调试稍难 |
| AOP 框架（如 spring） | 企业级 | Python 生态不流行 |

**结论**：Python 里函数级横切逻辑**首选装饰器**，类级共享用继承/mixin。

### ⚠️ 常见坑

- **坑：以为 `@decorator` 是"调用时"才装饰**。原因：装饰在定义时就完成了。正确做法：理解"导入即装饰"，模块一加载装饰器就跑了。
- **坑：装饰器忘了 `return wrapper`**。原因：返回 None 后原函数变 None。正确做法：装饰器内部定义 wrapper 后必须 return 它。

---

## 二、前置知识：闭包与 `*args/**kwargs`

> 💡 **为什么先讲闭包？** 因为装饰器的 wrapper 函数就是一个闭包——它在装饰器内部定义、却能"记住"被装饰的 func。不懂闭包就写不出能传参的装饰器。

### 怎么用：闭包三要素

闭包 = 内层函数 + 引用的外层变量。三要素：
1. 嵌套函数
2. 内层函数引用外层变量
3. 外层函数返回内层函数

```python
def make_counter():
    count = 0            # 外层变量
    def inner():         # 内层函数
        nonlocal count   # 声明引用外层 count
        count += 1
        return count
    return inner         # 返回内层函数

c = make_counter()
print(c())  # 预期输出: 1
print(c())  # 预期输出: 2
print(c())  # 预期输出: 3
```

`c` 持有 `count` 的"私有"副本，外部无法直接访问。这就是闭包的"数据封装"能力。

### `*args/**kwargs`：让 wrapper 兼容任意签名

被装饰的函数签名千差万别——有的无参、有的多参、有的带默认值。wrapper 必须能接收**任意参数**透传给原函数，这就靠 `*args, **kwargs`：

```python
def log(func):
    def wrapper(*args, **kwargs):       # 接收任意位置参数 + 关键字参数
        print(f'调用 {func.__name__}, args={args}, kwargs={kwargs}')
        return func(*args, **kwargs)    # 透传给原函数
    return wrapper

@log
def add(a, b):
    return a + b

@log
def greet(name, greeting='Hello'):
    return f'{greeting}, {name}'

print(add(1, 2))              # 预期输出: 调用 add, args=(1, 2), kwargs={} \n 3
print(greet('Tom', greeting='Hi'))  # 预期输出: 调用 greet, args=('Tom',), kwargs={'greeting': 'Hi'} \n Hi, Tom
```

一点一例：本例演示"`*args/**kwargs` 透传任意参数"。这是写通用装饰器的**铁律**——wrapper 永远用 `*args, **kwargs`，别写死参数。

### ⚠️ 常见坑

- **坑：wrapper 签名写死，装饰带不同签名的函数报错**。原因：参数对不上。正确做法：永远 `def wrapper(*args, **kwargs)`。
- **坑：闭包改外层变量不加 `nonlocal`**。原因：Python 默认把赋值当局部变量。正确做法：修改外层变量必须 `nonlocal x`。

---

## 三、无参装饰器：最基础的形式

> 💡 **为什么从无参开始？** 因为它是装饰器的最小形态，理解了它，带参装饰器只是"多套一层"。90% 的入门场景（计时、日志）无参就够了。

### 怎么用：两层结构

无参装饰器 = 外层接收 func + 内层 wrapper 执行逻辑。固定两层。

### 试一试：计时装饰器

```python
import time

def timer(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)  # 执行原函数
        elapsed = time.time() - start
        print(f'{func.__name__} 耗时 {elapsed:.4f}s')
        return result  # 别忘了返回原函数结果
    return wrapper

@timer
def slow_sum(n):
    """计算 1+2+...+n"""
    time.sleep(0.5)
    return sum(range(n + 1))

print(slow_sum(100))
# 预期输出:
# slow_sum 耗时 0.5xxx s
# 5050
```

一点一例：本例演示"无参装饰器给函数加计时"。注意三处细节：①`wrapper(*args, **kwargs)` 透传；②`result = func(...)` 接住返回值；③`return result` 一定要返回，否则原函数返回值丢了。

### 试一试：装饰器叠加

```python
def bold(func):
    def wrapper(*args, **kwargs):
        return f'<b>{func(*args, **kwargs)}</b>'
    return wrapper

def italic(func):
    def wrapper(*args, **kwargs):
        return f'<i>{func(*args, **kwargs)}</i>'
    return wrapper

@bold
@italic
def greet(name):
    return f'Hello, {name}'

print(greet('Tom'))
# 预期输出: <b><i>Hello, Tom</i></b>
```

一点一例：本例演示"装饰器叠加顺序"。`@bold` 在上 `@italic` 在下，等价于 `greet = bold(italic(greet))`——**从下往上装饰，从外往里执行**。记住口诀：**下先装饰，外先执行**。

### ⚠️ 常见坑

- **坑：wrapper 忘了 `return func(...)`**。原因：原函数返回值被吞。正确做法：永远 `return func(*args, **kwargs)`（除非你故意要改返回值）。
- **坑：装饰器叠加顺序搞反**。原因：顺序影响结果。正确做法：记住"下先装饰"，想要 `<b><i>` 就 `@bold` 在上。

---

## 四、functools.wraps：保留原函数元信息

> 💡 **为什么需要 wraps？** 因为装饰后 `func.__name__` 变成了 `'wrapper'`、`func.__doc__` 也丢了。这会让文档工具、调试器、`help()` 全失效——你看到一堆 `wrapper` 不知道是哪个函数。`functools.wraps` 把原函数的元信息"复制"到 wrapper，修复这个问题。

### 怎么用：对比有无 wraps

```python
import functools

# 不用 wraps
def bad_timer(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

# 用 wraps
def good_timer(func):
    @functools.wraps(func)   # 关键这一行
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)
    return wrapper

@bad_timer
def f1():
    """f1 的文档"""
    pass

@good_timer
def f2():
    """f2 的文档"""
    pass

print(f1.__name__)  # 预期输出: wrapper（丢了）
print(f2.__name__)  # 预期输出: f2（保留）
print(f1.__doc__)   # 预期输出: None（丢了）
print(f2.__doc__)   # 预期输出: f2 的文档（保留）
```

### 试一试：实战中的影响

```python
import functools

def log(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f'[LOG] {func.__name__} called')
        return func(*args, **kwargs)
    return wrapper

@log
def calculate(x, y):
    """两数相加"""
    return x + y

help(calculate)
# 预期输出:
# Help on function calculate in module __main__:
# calculate(x, y)
#     两数相加
```

一点一例：本例演示"`help()` 在有 wraps 时正常显示"。没 wraps 时 `help` 会显示 `wrapper(*args, **kwargs)` 且无 docstring，文档工具全废。

> 📖 **知识扩展**：`functools.wraps` 内部用的是 `update_wrapper`，它复制 `__name__`、`__doc__`、`__module__`、`__qualname__`、`__dict__`、`__wrapped__`。其中 `__wrapped__` 属性指向原函数，可用 `inspect.signature` 自动"穿透"装饰器拿到真实签名。

### ⚠️ 常见坑

- **坑：以为加了 wraps 就万事大吉**。原因：wraps 只复制元信息，**不修复签名**——`inspect.signature(wrapper)` 仍显示 `(*args, **kwargs)`。正确做法：要签名准确可用第三方库 `wrapt`，或手动 `functools.update_wrapper` + 显式签名。
- **坑：wraps 的 `@` 写在 wrapper 定义处而非装饰器外层**。原因：常误把 `@functools.wraps(func)` 写在 `def wrapper` 上一行——其实位置就在那里，但要确保 `func` 是被装饰的原函数。正确做法：照模板写，`@functools.wraps(func)` 紧贴 `def wrapper` 上方。

---

## 五、带参装饰器：三层嵌套

> 💡 **为什么需要带参装饰器？** 因为无参装饰器只能"一刀切"，但你想让计时器输出单位可选（秒/毫秒）、日志器能指定级别（INFO/DEBUG）、重试器能配置次数。参数化让装饰器更通用。代价是多一层嵌套——从两层变三层。

### 怎么用：三层结构解析

带参装饰器 = 最外层接收**装饰器参数**、中层接收**被装饰函数**、最内层 wrapper 执行。三层各司其职：

```python
def decorator_factory(装饰器参数):       # 第1层：收参数
    def decorator(func):                 # 第2层：收函数
        def wrapper(*args, **kwargs):    # 第3层：收调用参数
            # 用到 装器参数 + func
            return func(*args, **kwargs)
        return wrapper
    return decorator
```

`@decorator_factory(arg)` 这种"带括号"的写法，Python 会先调用 `decorator_factory(arg)` 拿到真正的 decorator，再装饰函数。

### 试一试：可配置重试装饰器

```python
import functools
import time

def retry(times=3, delay=1):
    """带参数的重试装饰器"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exc = None
            for i in range(times):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exc = e
                    print(f'{func.__name__} 第 {i+1} 次失败: {e}')
                    if i < times - 1:
                        time.sleep(delay)
            raise last_exc  # 全失败才抛
        return wrapper
    return decorator

@retry(times=3, delay=1)
def fetch_data(url):
    print(f'请求 {url}')
    raise ConnectionError('网络炸了')

# fetch_data()
# 预期输出:
# 请求 http://x
# fetch_data 第 1 次失败: 网络炸了
# 请求 http://x
# fetch_data 第 2 次失败: 网络炸了
# 请求 http://x
# fetch_data 第 3 次失败: 网络炸了
# 然后抛 ConnectionError
```

一点一例：本例演示"带参装饰器配置重试次数和间隔"。对比 `python_crawler.md` 里手写的重试函数，装饰器版让任意函数一行就获得重试能力，业务函数零侵入。

### 试一试：带参日志装饰器

```python
import functools

def log(level='INFO'):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            print(f'[{level}] {func.__name__}({args}, {kwargs})')
            result = func(*args, **kwargs)
            print(f'[{level}] {func.__name__} -> {result}')
            return result
        return wrapper
    return decorator

@log(level='DEBUG')
def add(a, b):
    return a + b

print(add(2, 3))
# 预期输出:
# [DEBUG] add((2, 3), {})
# [DEBUG] add -> 5
# 5
```

一点一例：本例演示"参数控制日志级别"。同一装饰器 `@log()` 默认 INFO、`@log(level='DEBUG')` 切 DEBUG，灵活复用。

### ⚠️ 常见坑

- **坑：带参装饰器少写一层**。原因：写成两层后 `@retry(times=3)` 会把 `times=3` 当 func 传进去。正确做法：带参必须三层，最外层收参数、中层收函数。
- **坑：`@retry` vs `@retry()` 混用**。原因：`@retry` 把函数当参数传（func=被装饰函数）；`@retry()` 才是调用 factory。正确做法：带参装饰器**永远带括号** `@retry()`，即便无参也写 `@retry()` 配合默认值。
- **坑：三层嵌套搞不清 return 谁**。原因：每层 return 不同对象。正确做法：第1层 return decorator、第2层 return wrapper、第3层 return 结果。

---

## 六、类装饰器：用 `__call__` 实现

> 💡 **为什么需要类装饰器？** 因为有些装饰器需要"维护状态"——比如计数器要存调用次数、缓存器要存字典。函数装饰器靠闭包存状态，但状态多了闭包难管理。类装饰器用实例属性存状态，结构更清晰，还能继承扩展。

### 怎么用：`__call__` 让实例变可调用对象

类装饰器让"类的实例"表现得像函数——靠 `__call__` 魔法方法。被装饰的函数会变成类的一个实例。

### 试一试：调用计数器

```python
class CountCalls:
    def __init__(self, func):
        functools.update_wrapper(self, func)  # 保留元信息
        self.func = func
        self.count = 0

    def __call__(self, *args, **kwargs):
        self.count += 1
        print(f'{self.func.__name__} 第 {self.count} 次调用')
        return self.func(*args, **kwargs)

@CountCalls
def say_hi():
    print('hi')

say_hi()  # 预期输出: say_hi 第 1 次调用 \n hi
say_hi()  # 预期输出: say_hi 第 2 次调用 \n hi
say_hi()  # 预期输出: say_hi 第 3 次调用 \n hi
print(say_hi.count)  # 预期输出: 3
```

一点一例：本例演示"类装饰器维护调用次数"。`self.count` 是实例属性，多次调用累积。对比函数装饰器用 `nonlocal`，类写法状态管理更直观。

> 📖 **知识扩展**：上面用了 `functools.update_wrapper(self, func)` 而非 `@functools.wraps`——因为类装饰器没有 wrapper 函数，要手动把元信息"贴"到实例上。

### 试一试：带缓存的类装饰器（简易 lru_cache）

```python
class Memoize:
    def __init__(self, func):
        self.func = func
        self.cache = {}

    def __call__(self, *args):
        if args not in self.cache:
            self.cache[args] = self.func(*args)
        return self.cache[args]

@Memoize
def fib(n):
    """递归斐波那契，无缓存会爆炸"""
    if n < 2:
        return n
    return fib(n-1) + fib(n-2)

print(fib(50))  # 预期输出: 12586269025（瞬间返回，有缓存）
print(fib.cache)  # 预期输出: {(0,): 0, (1,): 1, ..., (50,): 12586269025}
```

一点一例：本例演示"类装饰器实现缓存"。递归 fib(50) 无缓存要算几百年、有缓存瞬间完成。生产环境直接用标准库 `@functools.lru_cache` 或 `@functools.cache`，这里演示原理。

### ⚠️ 常见坑

- **坑：类装饰器忘了 `__call__`**。原因：实例不可调用，调用时报 `TypeError`。正确做法：必须实现 `__call__(self, *args, **kwargs)`。
- **坑：类装饰器不保留元信息**。原因：`func.__name__` 在实例上找不到。正确做法：`__init__` 里 `functools.update_wrapper(self, func)`。
- **坑：可变默认参数当缓存键**。原因：列表不能做 dict 的 key。正确做法：缓存键用 args 元组（天然不可变）。

---

## 七、装饰类的方法：`@staticmethod`/`@classmethod`/`@property`

> 💡 **为什么讲这几个内置装饰器？** 因为它们是 Python 类里**最常用**的内置装饰器，面试常问"三者区别"。它们装饰的是类的方法，不是普通函数，理解它们能让你写出更地道的面向对象代码。

### 三者对比

| 装饰器 | 第一个参数 | 调用方式 | 用途 |
|--------|-----------|----------|------|
| 普通方法 | `self`（实例） | `obj.method()` | 操作实例状态 |
| `@staticmethod` | 无 | `obj.method()` 或 `ClassName.method()` | 工具函数，与类/实例无关 |
| `@classmethod` | `cls`（类） | `obj.method()` 或 `ClassName.method()` | 操作类状态、替代构造 |
| `@property` | `self` | `obj.attr`（像属性访问） | 把方法当属性读、控制读写 |

### 试一试：完整示例

```python
class Student:
    school = '一中'  # 类属性

    def __init__(self, name, score):
        self.name = name
        self._score = score  # 私有约定

    # @property：把方法变属性，控制读
    @property
    def score(self):
        return self._score

    # @score.setter：控制写
    @score.setter
    def score(self, value):
        if not 0 <= value <= 100:
            raise ValueError('分数必须 0-100')
        self._score = value

    # @classmethod：替代构造函数
    @classmethod
    def from_string(cls, s):
        """从 '张三,90' 字符串构造 Student"""
        name, score = s.split(',')
        return cls(name, int(score))  # cls 即 Student

    # @staticmethod：工具函数，无需 self/cls
    @staticmethod
    def is_pass(score):
        return score >= 60

# @property 用法：像属性一样访问
s = Student('张三', 88)
print(s.score)      # 预期输出: 88（像属性，不加括号）
s.score = 95        # 走 setter，校验通过
print(s.score)      # 预期输出: 95
# s.score = 150     # 抛 ValueError: 分数必须 0-100

# @classmethod 用法：替代构造
s2 = Student.from_string('李四,78')
print(s2.name, s2.score)  # 预期输出: 李四 78

# @staticmethod 用法：工具调用
print(Student.is_pass(88))  # 预期输出: True
print(Student.is_pass(50))  # 预期输出: False
```

一点一例：本例演示"三种内置装饰器同台"。`@property` 让 score 既能读又能校验写、`@classmethod` 提供 `from_string` 工厂方法、`@staticmethod` 提供 `is_pass` 工具函数——三者各司其职。

> 📖 **知识扩展**：`@classmethod` 最经典的用途是"替代构造函数"（alternative constructor），如 `dict.fromkeys()`、`datetime.fromtimestamp()`。Python 不支持方法重载，靠 classmethod 提供多种构造方式是惯用法。

### ⚠️ 常见坑

- **坑：`@property` 只读没写就赋值**。原因：没定义 setter 时赋值抛 `AttributeError`。正确做法：要可写就配 `@xxx.setter`。
- **坑：staticmethod 里访问 self/cls**。原因：staticmethod 不接收 self/cls。正确做法：要访问实例用普通方法、要访问类用 classmethod。
- **坑：property 滥用导致性能差**。原因：每次访问都执行方法体。正确做法：纯计算简单值用 property、复杂计算用方法（明示有开销）。

---

## 八、实战场景：装饰器能做什么

> 💡 **为什么汇总实战？** 因为初学者学了语法却不知道哪用得上。下面 4 个场景覆盖了装饰器 80% 的真实用途，背下来直接套项目。

### 试一试：权限校验装饰器

```python
import functools

def require_login(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # 假设从某处拿到当前用户（Flask 用 g.user、Django 用 request.user）
        current_user = kwargs.get('user')
        if not current_user:
            raise PermissionError('请先登录')
        return func(*args, **kwargs)
    return wrapper

@require_login
def view_profile(user=None):
    return f'{user} 的个人主页'

print(view_profile(user='张三'))  # 预期输出: 张三 的个人主页
# view_profile()  # 抛 PermissionError: 请先登录
```

### 试一试：缓存装饰器（标准库版）

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def expensive_query(user_id):
    print(f'查询数据库 user_id={user_id}')
    return f'用户{user_id}的数据'

print(expensive_query(1))  # 预期输出: 查询数据库 user_id=1 \n 用户1的数据
print(expensive_query(1))  # 预期输出: 用户1的数据（命中缓存，不打印查询）
print(expensive_query(2))  # 预期输出: 查询数据库 user_id=2 \n 用户2的数据
```

一点一例：本例演示"标准库 lru_cache 开箱即用"。参数必须可哈希（list 不行），maxsize 限制缓存条数 LRU 淘汰。

### 试一试：日志装饰器（实战常用）

```python
import functools
import logging

logging.basicConfig(level=logging.INFO)

def log_call(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logging.info(f'调用 {func.__name__} args={args} kwargs={kwargs}')
        try:
            result = func(*args, **kwargs)
            logging.info(f'{func.__name__} 返回 {result!r}')
            return result
        except Exception as e:
            logging.error(f'{func.__name__} 抛异常 {e!r}')
            raise  # 记录后继续抛
    return wrapper

@log_call
def divide(a, b):
    return a / b

print(divide(10, 2))
# 预期输出（日志）:
# INFO:调用 divide args=(10, 2) kwargs={}
# INFO:divide 返回 5.0
# 5.0

# divide(10, 0)  # 会记 ERROR 日志后抛 ZeroDivisionError
```

一点一例：本例演示"日志装饰器记录调用全链路"。`try/except + raise` 是关键——记录日志但不吞异常，业务层照常感知错误。这是生产代码调试利器，配合 logging 模块能输出到文件、按级别过滤。

### ⚠️ 常见坑

- **坑：lru_cache 缓存带可变参数的函数**。原因：list/dict/set 不可哈希，报错。正确做法：参数转 tuple/frozenset。
- **坑：装饰器有副作用却不返回**。原因：权限校验、缓存装饰器忘了 return 原函数结果。正确做法：所有装饰器 wrapper 都 `return func(...)`，除非明确要改返回值。

---

## ✅ 你已经学会了什么

- [ ] 装饰器本质：接收函数返回函数、`@` 语法糖等价于赋值
- [ ] 闭包三要素与 `*args/**kwargs` 透传
- [ ] 无参装饰器两层结构与计时/日志实战
- [ ] 装饰器叠加顺序（下先装饰、外先执行）
- [ ] `functools.wraps` 保留元信息
- [ ] 带参装饰器三层嵌套与可配置重试/日志
- [ ] 类装饰器用 `__call__` 实现状态维护
- [ ] `@staticmethod` / `@classmethod` / `@property` 区别与用法
- [ ] 实战：权限校验、缓存、计时、重试、日志
- [ ] lru_cache 的使用与可哈希限制

## 📝 学习建议与心智模型

装饰器是 Python 进阶的"分水岭"——会写装饰器说明你真正理解了"函数是一等公民"。初学时常被层数绕晕，这里给一个判断口诀：

- **两层（无参）**：装饰器不接收额外配置参数，只要 `func`。用于一刀切的计时、日志。
- **三层（带参）**：装饰器要配置（次数、级别、前缀），多一层收参数。用于可定制行为。
- **类装饰器**：需要跨调用维护状态（计数、缓存），用 `__call__` 替代内层函数。

调试装饰器时，善用 `functools.wraps` 保留的 `__wrapped__` 属性——它能让你"穿透"装饰器拿到原函数，对单元测试和签名检查非常有用。另外，生产代码里若发现装饰器层数过多导致难调试，考虑用 `wrapt` 第三方库，它能更好地保留签名、支持跨装饰器追踪。

记住一条铁律：装饰器是"横切关注点"（cross-cutting concern）的解决方案，只用于计时、日志、缓存、权限这类与业务无关的周边逻辑。如果装饰器里写了大量业务判断，说明你把业务逻辑塞错了地方——此时应重构而非加装饰器。

## 📚 延伸阅读

- `functools` 模块全貌：`lru_cache`/`cache`/`singledispatch`/`partial`/`wraps`
- 第三方 `wrapt`：解决签名保留、跨装饰器调试
- Flask/Django 中装饰器用于路由、权限、中间件
- 类装饰器装饰类（而非方法）：给整个类加功能
