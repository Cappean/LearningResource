# 元类（Metaclass）

> 📌 **适用版本**：Python 3.10+
> 📖 **前置要求**：建议先看 python_decorator.md（理解装饰器函数作为一等对象）、python_oop.md（理解类与继承）；至少熟悉 `type()` 内置函数的日常用法。

---

## 一、先建立一个直觉：类也是对象

在讲元类之前，必须先打破一个初学者常见的认知偏差：**类不是"模板"，类是对象**。

> 💡 **为什么需要先理解"类也是对象"？**
> 在 Python 中，`class` 关键字并不是一个声明式的语法糖，它是一条**可执行语句**。当你写下 `class Foo: pass` 时，Python 在运行时**真的创建了一个对象**，这个对象的名字叫 `Foo`，它的类型是 `type`。如果你不理解这一点，元类（Metaclass）就永远是天书——因为元类本质就是"用来创建类对象的类"。

### 1.1 验证：类是 type 的实例

```python
# 一点一例：验证类的类型是 type
class Foo:
    pass

# Foo 是一个对象，它的类型是 type
print(type(Foo))      # 预期输出: <class 'type'>

# Foo 的实例 f 的类型是 Foo
f = Foo()
print(type(f))        # 预期输出: <class '__main__.Foo'>

# 链条：f --是--> Foo --是--> type
# type 是"所有类的类"，也就是元类
```

### 1.2 type 本身也是一个对象

```python
# 一点一例：type 的类型是它自己
print(type(type))     # 预期输出: <class 'type'>
# type 是自举的（bootstrap），它的类型是它自己，这是解释器的硬编码
```

这就形成了一条链条：

```
实例 f  →  类 Foo  →  元类 type  →  元类 type（自举）
```

**关键认知**：
- 普通**实例**由**类**创建
- **类**由**元类**创建
- 默认的元类是 `type`

---

## 二、为什么需要它

> 💡 **为什么需要元类（Metaclass）？**
> 当你写一个普通的类时，`type` 默认帮你做了"创建类"这件事。但有些场景下，你希望**在类被创建的那一刻**就自动做点什么：比如自动给所有方法加上日志装饰器、自动注册类到某个注册表、自动校验类必须实现某些方法、自动把字段名收集起来供 ORM 使用。这些需求如果你用继承解决不了（继承是实例级别的复用），你就需要"干预类本身的创建过程"——这正是元类的用武之地。一句话：**元类是"创建类的钩子"**。

常见使用场景：

| 场景 | 例子 |
|------|------|
| ORM 字段收集 | Django Model、SQLAlchemy 用元类收集字段定义 |
| 自动注册 | 插件系统：定义一个类就自动注册到全局注册表 |
| 接口校验 | ABC（Abstract Base Class）用元类校验子类实现了抽象方法 |
| 方法增强 | 自动给所有方法打装饰器 |
| 单例模式 | 用元类实现单例，比 `__new__` 更干净 |

---

## 三、怎么用：从 type() 三参数用法开始

元类的学习必须从 `type()` 的**三参数形式**讲起，这是理解元类的地基。

### 3.1 type() 的两种用法

```python
# 用法一：单参数，返回对象的类型（你已经很熟了）
print(type(42))       # 预期输出: <class 'int'>

# 用法二：三参数，动态创建一个类！
# type(name, bases, attrs)
#   name:   类名（字符串）
#   bases:  父类元组
#   attrs:  类的属性字典
Dog = type('Dog', (object,), {'legs': 4, 'bark': lambda self: 'Woof!'})

d = Dog()
print(d.legs)         # 预期输出: 4
print(d.bark())       # 预期输出: Woof!
print(type(Dog))      # 预期输出: <class 'type'>
```

上面这段代码等价于：

```python
class Dog:
    legs = 4
    def bark(self):
        return 'Woof!'
```

**核心洞察**：`class` 关键字本质上就是调用了 `type(name, bases, attrs)`。也就是说，**类是 `type` 这个"函数"的产物**。

### 3.2 让类创建过程可干预：自定义元类

既然 `class` 实际上调用的是 `type(...)`，那么如果我们**用一个自定义的类替换 `type`**，就能在类创建时插入自己的逻辑。这个"自定义的类"就是**元类**。

一个元类必须继承自 `type`（因为元类本身也是一个类，它的"母体"还是 `type`）：

```python
# 一点一例：最简单的自定义元类
class MyMeta(type):
    # __new__ 在类对象被创建之前调用
    # 参数：元类本身、类名、父类元组、属性字典
    def __new__(mcs, name, bases, namespace, **kwargs):
        print(f"[MyMeta] 正在创建类: {name}")
        print(f"[MyMeta] 父类: {bases}")
        print(f"[MyMeta] 属性: {list(namespace.keys())}")
        # 调用父类（type）的 __new__ 真正创建类对象
        cls = super().__new__(mcs, name, bases, namespace, **kwargs)
        return cls

# 通过 metaclass=MyMeta 指定元类
class Animal(metaclass=MyMeta):
    legs = 4
    def speak(self):
        return '...'

# 预期输出（在类定义执行的那一刻就打印，不需要实例化）：
# [MyMeta] 正在创建类: Animal
# [MyMeta] 父类: ()
# [MyMeta] 属性: ['__module__', '__qualname__', 'legs', 'speak']

a = Animal()
print(a.speak())      # 预期输出: ...
```

注意几个关键点：
1. 元类的 `__new__` 接收的第一个参数习惯叫 `mcs`（而不是 `cls`），表示"元类自己"。
2. `metaclass=MyMeta` 是 Python 3 的写法，等价于 Python 2 的 `__metaclass__` 属性（已废弃，下面会讲）。
3. 元类逻辑在**类定义执行时**触发，不需要实例化。

### 3.3 __new__ vs __init__ vs __call__

元类可以重写三个方法，理解它们的执行顺序很重要：

```python
# 一点一例：元类三方法执行顺序
class TraceMeta(type):
    def __new__(mcs, name, bases, ns, **kwargs):
        print(f"  1. __new__: 创建类对象 {name}")
        return super().__new__(mcs, name, bases, ns, **kwargs)

    def __init__(cls, name, bases, ns, **kwargs):
        print(f"  2. __init__: 初始化类对象 {name}")
        super().__init__(name, bases, ns, **kwargs)

    def __call__(cls, *args, **kwargs):
        print(f"  3. __call__: 实例化 {cls.__name__}")
        return super().__call__(*args, **kwargs)

class Widget(metaclass=TraceMeta):
    def __init__(self, x):
        self.x = x

print("--- 类定义完成 ---")
w = Widget(10)
print(f"w.x = {w.x}")

# 预期输出：
#   1. __new__: 创建类对象 Widget
#   2. __init__: 初始化类对象 Widget
# --- 类定义完成 ---
#   3. __call__: 实例化 Widget
# w.x = 10
```

记忆方式：
- `__new__`：类**诞生**前（决定类的"基因"）
- `__init__`：类**诞生后**初始化（给类加额外属性）
- `__call__`：**实例化时**触发（可以控制实例怎么创建，常用于单例）

---

## 四、试一试：三个实战示例

### 示例 1：自动注册插件（最经典用法）

```python
# 一点一例：定义即注册的插件系统
_REGISTRY = {}

class PluginMeta(type):
    def __new__(mcs, name, bases, ns, **kwargs):
        cls = super().__new__(mcs, name, bases, ns, **kwargs)
        # 跳过基类本身（没有父类或父类是 object）
        if bases:  # 只注册有父类的子类
            _REGISTRY[name] = cls
        return cls

class Plugin(metaclass=PluginMeta):
    """所有插件的基类，不参与注册"""
    def run(self):
        raise NotImplementedError

class ImagePlugin(Plugin):
    def run(self):
        return "处理图片"

class TextPlugin(Plugin):
    def run(self):
        return "处理文本"

# 查看注册表——定义类时已经自动注册
print(list(_REGISTRY.keys()))
# 预期输出: ['ImagePlugin', 'TextPlugin']

# 按名字实例化并调用
for name, cls in _REGISTRY.items():
    print(f"{name}: {cls().run()}")
# 预期输出:
# ImagePlugin: 处理图片
# TextPlugin: 处理文本
```

### 示例 2：接口校验（仿 ABC）

```python
# 一点一例：元类强制子类实现指定方法
class ContractMeta(type):
    def __new__(mcs, name, bases, ns, **kwargs):
        cls = super().__new__(mcs, name, bases, ns, **kwargs)
        # 基类不校验，只校验子类
        if bases:
            required = getattr(cls, '_required_methods', [])
            for method in required:
                if method not in ns:
                    raise TypeError(
                        f"类 {name} 必须实现方法: {method}"
                    )
        return cls

class Storage(metaclass=ContractMeta):
    _required_methods = ['save', 'load']
    def save(self, data): pass
    def load(self, key): pass

class RedisStorage(Storage):
    def save(self, data):
        return f"存到 Redis: {data}"
    def load(self, key):
        return f"从 Redis 读: {key}"

# 这个会抛异常，因为没实现 save/load
try:
    class BadStorage(Storage):
        pass
except TypeError as e:
    print(f"捕获错误: {e}")
# 预期输出: 捕获错误: 类 BadStorage 必须实现方法: save
```

### 示例 3：用元类实现单例

```python
# 一点一例：元类单例
class SingletonMeta(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

class Database(metaclass=SingletonMeta):
    def __init__(self):
        print("初始化数据库连接（只执行一次）")
        self.connected = True

db1 = Database()
db2 = Database()
print(f"db1 is db2: {db1 is db2}")   # 预期输出: True
print(f"id 相同: {id(db1) == id(db2)}")  # 预期输出: True
```

为什么用元类做单例比 `__new__` 更干净？因为元类控制的是"类被调用时做什么"，不会污染实例自身的 `__new__`/`__init__` 逻辑。

---

## 五、⚠️ 常见坑

### 坑 1：以为元类会影响"实例的行为"

**错误认知**：定义了元类，实例的方法会被自动改写。

**真相**：元类影响的是**类对象本身**，不是类的实例。元类的 `__getattr__` 只在 `类.属性` 找不到时触发，**不会**在 `实例.属性` 找不到时触发。

```python
# 反例：元类的 __getattr__ 不影响实例
class MyMeta(type):
    def __getattr__(cls, name):
        return f"类属性 {name} 不存在"

class Foo(metaclass=MyMeta):
    pass

print(Foo.bar)        # 预期输出: 类属性 bar 不存在  ✓ 元类生效
f = Foo()
try:
    print(f.bar)      # 实例访问，元类 __getattr__ 不生效
except AttributeError as e:
    print(f"抛异常: {e}")
# 预期输出: 抛异常: 'Foo' object has no attribute 'bar'
```

**正确做法**：要影响实例行为，用普通的类继承 + `__getattr__` 在基类里实现，不要用元类。

### 坑 2：__new__ 和 __init__ 参数不一致

**错误写法**：

```python
class BadMeta(type):
    def __new__(mcs, name, bases, ns):
        # 忘了接收 **kwargs
        return super().__new__(mcs, name, bases, ns)
    def __init__(cls, name, bases, ns, **kwargs):
        # 这里又收了 kwargs
        super().__init__(name, bases, ns, **kwargs)

class Foo(metaclass=BadMeta):  # 会报错
    pass
```

**原因**：Python 3 中，`class Foo(metaclass=BadMeta, some_kwarg=True)` 会把 `some_kwarg` 作为关键字参数传给元类的 `__new__` 和 `__init__`。两者签名必须一致，否则 `__new__` 收不到但 `__init__` 收得到，会出问题。

**正确做法**：元类的 `__new__` 和 `__init__` 都应该接收 `**kwargs` 并传给 `super()`：

```python
class GoodMeta(type):
    def __new__(mcs, name, bases, ns, **kwargs):
        cls = super().__new__(mcs, name, bases, ns, **kwargs)
        return cls
    def __init__(cls, name, bases, ns, **kwargs):
        super().__init__(name, bases, ns, **kwargs)
```

### 坑 3：多重继承时元类冲突

```python
class MetaA(type): pass
class MetaB(type): pass

class A(metaclass=MetaA): pass
class B(metaclass=MetaB): pass

# 这个会报错：metaclass conflict
# class C(A, B): pass
# TypeError: metaclass conflict:
# the metaclass of a derived class must be a (non-strict) subclass of the metaclasses of all its bases
```

**原因**：C 的元类必须同时是 A 和 B 元类的子类，否则不知道用哪个。

**正确做法**：显式定义一个同时继承两个元类的"联合元类"：

```python
class MetaAB(MetaA, MetaB): pass

class C(A, B, metaclass=MetaAB): pass  # OK
```

### 坑 4：过度使用元类

**原因**：元类强大但晦涩，能用普通装饰器、`__init_subclass__` 解决的就不要用元类。

**正确做法**：优先级 `普通类方法` > `类装饰器` > `__init_subclass__` > `元类`。能用前三个解决的，就别用元类。

---

## 六、📖 知识扩展：__init_subclass__ —— 元类的轻量替代

Python 3.6 引入了 `__init_subclass__`，它能在子类创建时触发钩子，绝大多数"自动注册/校验"场景不再需要元类：

```python
# 一点一例：用 __init_subclass__ 替代元类做插件注册
_REGISTRY = {}

class Plugin:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        _REGISTRY[cls.__name__] = cls

class ImagePlugin(Plugin): pass
class TextPlugin(Plugin): pass

print(list(_REGISTRY.keys()))   # 预期输出: ['ImagePlugin', 'TextPlugin']
```

**何时仍需要真元类**？当你需要修改类的"基因"（比如改名、改属性字典、控制实例化过程 `__call__`），`__init_subclass__` 做不到，这时才用元类。

### __init_subclass__ 的局限

需要特别说明的是，`__init_subclass__` 只在子类被定义时触发，它拿到的是已经组装好的类，**无法修改类的属性字典本身**，也无法控制类对象的创建过程。换句话说，它是"事后通知"，而元类的 `__new__` 是"事中干预"。

举个具体例子：如果你想在类创建时把所有方法名转成大写，`__init_subclass__` 做不到（因为类已经创建好了，改起来很别扭），而元类的 `__new__` 可以在调用 `super().__new__` 之前直接修改 `namespace` 字典。

另外，`__init_subclass__` 不能控制"实例化"过程（也就是 `类()` 这个动作），而元类的 `__call__` 可以。所以单例模式、对象池模式这类需要控制实例化的场景，仍然只能用元类。

---

## 六、📖 知识扩展：__prepare__ 钩子——控制类的命名空间

元类还有一个鲜为人知但非常强大的钩子：`__prepare__`。它在 `__new__` 之前被调用，用来**决定类的属性字典用什么类型**。

默认情况下，类的命名空间是普通 `dict`，所以类属性的顺序在 Python 3.6 之前是不可靠的。Python 3.6 之后默认有序了，但 `__prepare__` 仍然能让你用更 exotic 的字典类型——比如支持属性访问的字典、记录顺序的字典、甚至自定义的映射。

```python
# 一点一例：用 __prepare__ 让类属性支持"按定义顺序"记录
from collections import OrderedDict

class OrderedMeta(type):
    @classmethod
    def __prepare__(mcs, name, bases, **kwargs):
        # 返回的字典会被用来收集类体里的赋值
        return OrderedDict()
    def __new__(mcs, name, bases, namespace, **kwargs):
        # 现在 namespace 是有序的
        cls = super().__new__(mcs, name, bases, dict(namespace))
        cls._field_order = list(namespace.keys())
        return cls

class Model(metaclass=OrderedMeta):
    name = str
    age = int
    email = str

print(Model._field_order)
# 预期输出: ['__module__', '__qualname__', 'name', 'age', 'email']
```

这个机制正是 Django ORM、SQLAlchemy 早期版本用来"记住字段定义顺序"的核心技巧。现代 Python（3.7+）的 `dict` 本身就有序，所以 `__prepare__` 的这个用途弱化了，但它仍能用于更花哨的需求——比如让类体支持通过属性引用给其他属性赋值。

---

## 七、📖 知识扩展：元类与描述符的协作

元类最常见的"生产级"用法是和**描述符（Descriptor）**协作，实现字段系统。Django 的 `Model`、SQLAlchemy 的 `Column`、dataclass 的字段，本质都是这个模式。

```python
# 一点一例：用元类 + 描述符实现简易字段收集
class Field:
    def __init__(self, primary_key=False):
        self.primary_key = primary_key
        self.name = None
    def __set_name__(self, owner, name):
        self.name = name
    def __get__(self, instance, owner):
        return instance.__dict__.get(self.name)
    def __set__(self, instance, value):
        instance.__dict__[self.name] = value

class ModelMeta(type):
    def __new__(mcs, name, bases, ns, **kwargs):
        cls = super().__new__(mcs, name, bases, ns, **kwargs)
        fields = {}
        for key, val in ns.items():
            if isinstance(val, Field):
                fields[key] = val
        cls._fields = fields
        return cls

class Model(metaclass=ModelMeta):
    pass

class User(Model):
    id = Field(primary_key=True)
    name = Field()

print(User._fields)        # 预期输出: {'id': <Field ...>, 'name': <Field ...>}
print(list(User._fields))  # 预期输出: ['id', 'name']

u = User()
u.id = 1; u.name = "Tom"
print(u.id, u.name)        # 预期输出: 1 Tom
```

**读懂这段代码，你就读懂了所有 ORM 框架的灵魂**：字段是描述符，元类负责在类创建时把描述符收集到 `_fields` 字典里。这只是个雏形，真实框架还会处理外键、关联、查询构建等，但骨架就是这样。

值得补充的一个细节是：`__set_name__` 这个钩子是 Python 3.6 才加入的，在此之前，描述符要拿到自己的字段名必须依赖元类在 `__new__` 里手动赋值（也就是 `for key, val in ns.items(): if isinstance(val, Field): val.name = key`）。有了 `__set_name__` 之后，描述符能自动拿到名字，元类的负担减轻了一半。但元类收集字段这件事仍然要做——因为业务层需要一份"所有字段的清单"才能自动生成 SQL、自动校验必填项。这种"描述符存值 + 元类存清单"的分工，是 Python 数据建模领域的标准范式。

---

## 七、📖 知识扩展：Python 2 的 __metaclass__（已废弃，了解即可）

在 Python 2 中，指定元类的方式是在类体内定义 `__metaclass__` 属性：

```python
# Python 2 写法（已废弃，不要在 Python 3 用）
class Foo:
    __metaclass__ = MyMeta
```

Python 3 统一改为 `class Foo(metaclass=MyMeta):`。Python 2 的 `__metaclass__` 机制在 Python 3 中**完全无效**，看到老代码里有这段不要照抄。

> ⚠️ **过时标注**：`__metaclass__` 属性是 Python 2 的写法，Python 3 已废弃，仅作历史了解。

---

## 八、📖 知识扩展：type 元类本身能被替换吗？

理论上可以——你可以写一个元类的元类（metametaclass），但实践中几乎没人这么做。`type` 是解释器硬编码的"万物之祖"，自己造一层通常只会让代码不可读。

```python
# 不推荐：元类的元类（仅作演示，别在生产代码用）
class SuperMeta(type):
    def __new__(mcs, name, bases, ns):
        print(f"创建元类: {name}")
        return super().__new__(mcs, name, bases, ns)

class MyMeta(metaclass=SuperMeta):
    pass
# 预期输出: 创建元类: MyMeta
```

---

## 九、总结：元类的心智模型

记住这张图，元类就不再神秘：

```
        实例化           实例化           实例化
type  ────────►  类  ────────►  实例
  ▲              ▲
  │   是 type    │  是某个元类
  │  的实例      │  的实例
  └──────────────┘
```

- `type` 是默认元类
- 自定义元类继承 `type`，重写 `__new__`/`__init__`/`__call__` 来干预类的创建
- 元类是"创建类的钩子"，用于框架级魔法
- 日常业务代码 99% 用不到，理解它是为了读懂框架源码（Django ORM、SQLAlchemy、ABC）

---

## ✅ 你已经学会了什么

- [ ] 理解"类也是对象"，类是 `type` 的实例
- [ ] 会用 `type(name, bases, attrs)` 三参数形式动态创建类
- [ ] 能写一个自定义元类（继承 `type`，重写 `__new__`）
- [ ] 区分元类的 `__new__`、`__init__`、`__call__` 的触发时机
- [ ] 能用元类实现自动注册、接口校验、单例三大经典场景
- [ ] 知道元类不影响实例的属性查找（坑 1）
- [ ] 能用 `__init_subclass__` 替代简单元类场景
- [ ] 知道 Python 2 的 `__metaclass__` 已废弃
- [ ] 理解元类冲突的原因和解决办法

---

## 📚 延伸阅读

- Python 官方文档「Data model → metaclasses」
- PEP 3115：「Metaclasses in Python 3000」（`__prepare__` 钩子）
- Django ORM 的 `ModelBase` 源码：看真实框架如何用元类收集字段
- `abc.ABCMeta` 源码：标准库的元类范例
- 《Python Cookbook》第 9 章：元编程章节
