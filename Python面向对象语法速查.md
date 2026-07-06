# Python 面向对象语法速查

---

## 一、`self` 是什么

`self` 不是关键字，是**约定俗成的第一个参数名**。它代表调用该方法的那个实例本身。

```python
class Demo:
    def show(self):
        print(f"self 就是实例本身：{self}")
        print(f"self 的类型：{type(self)}")

d = Demo()
d.show()
```

两行等价的事实：

```python
d.bark()              # 你写的
Dog.bark(d)           # Python 实际干的 —— 把实例作为第一个参数传进去
```

---

## 二、实例属性 vs 类属性

```python
class Counter:
    total = 0                    # 类属性 —— 定义在方法外面，类名.属性 访问

    def __init__(self):
        self.id = Counter.total  # 实例属性 —— 定义在 __init__ 里，self. 开头
        Counter.total += 1

c1 = Counter()   # c1.id=0, Counter.total=1
c2 = Counter()   # c2.id=1, Counter.total=2
c3 = Counter()   # c3.id=2, Counter.total=3

print(c1.id, c2.id, c3.id)       # 0 1 2
print(Counter.total)             # 3 — 类属性是所有实例共享的
```

### 隐蔽的坑

```python
class Bad:
    items = []                   # 可变类属性 —— 大坑！

b1 = Bad()
b2 = Bad()
b1.items.append(1)               # 改的是类属性
print(b2.items)                  # [1]  —— b2 也被影响了！
```

**语法规则**：可变对象（list/dict/set）永远别放类属性里，放 `__init__` 里用 `self.xxx = []`。

这个可变对象放类属性感觉还可以，可变对象放在默认参数才恶心。。。。



### 更隐蔽的坑。

``` python
class ShoppingCart:
    def __init__(self, items=[]):   # ← 这个 [] 只创建一次
        self.items = items
     
    #你以为每次 ShoppingCart() 都会拿到一个空列表，实际上所有没传 items 的购物车共享同一个：
    
cart1 = ShoppingCart()
cart2 = ShoppingCart()
cart1.add_item("苹果", 10)
print(cart1.items)   # [Goods("苹果", 10)]
print(cart2.items)   # [Goods("苹果", 10)]  ← 怎么 cart2 也有？！
```

怎么解决？

```python
# 1. 不要使用可变类型作为默认参数
# 2. 使用 None 作为默认参数，并在函数内部进行初始化

def __init__(self, items=None, total_price=0):
    self.items = items if items is not None else []  # 每次调用都新建

# None、0、""、True 这些都是不可变的，当默认值没问题。只有 []、{}、set() 这种可变对象才会中招。
```





---

## 三、三种方法的语法

```python
class ToolBox:

    # 1. 实例方法 —— 第一个参数是 self，操作实例数据
    def instance_method(self, x):
        return x

    # 2. 类方法 —— 第一个参数是 cls（类本身），用 @classmethod 装饰
    @classmethod
    def class_method(cls, x):
        return x

    # 3. 静态方法 —— 没有 self/cls，就是个普通函数放进类里
    @staticmethod
    def static_method(x):
        return x
```

| 类型 | 装饰器 | 第一个参数 | 调用方式 | 能访问实例属性？ | 能访问类属性？ |
|------|--------|-----------|---------|:---:|:---:|
| 实例方法 | 无 | `self` | `obj.method()` | 能 | 能 |
| 类方法 | `@classmethod` | `cls` | `类名.method()` 或 `obj.method()` | 否 | 能 |
| 静态方法 | `@staticmethod` | 无 | `类名.method()` 或 `obj.method()` | 否 | 否 |

---

## 四、`_` 和 `__` 命名规则(约定俗成, 无强制要求)

```python
class Demo:
    def __init__(self):
        self.public    = 1    # 公开，随便访问
        self._internal = 2    # 单下划线：约定为"内部使用"，IDE 会有提示
        self.__secret   = 3   # 双下划线：触发名字改写

d = Demo()
print(d.public)               # 1
print(d._internal)            # 2  — 能访问，但按约定你不要这样做
# print(d.__secret)           # AttributeError,因为此时python默默的把__secre属性改成了_Class__secret。
print(d._Demo__secret)        # 3  — 被改写成了 _类名__属性名，硬访问你也能访问。
print(dir(d))                 # 能看到所有属性名的真面目
```

**纯语法规则**：

- `_var`：没有任何语法效果，纯约定
- `__var`：Python 解释器自动把 `__var` 改名为 `_类名__var`
- `__var__`：双下划线包裹 = 系统保留（如 `__init__`、`__str__`），不要自己造

---

## 五、`@property` 完整语法

```python
class Circle:
    def __init__(self, radius):
        self._radius = radius

    @property                          # 读
    def radius(self):
        return self._radius

    @radius.setter                     # 写
    def radius(self, value):
        if value < 0:
            raise ValueError("半径不能为负")
        self._radius = value

    @radius.deleter                    # 删
    def radius(self):
        del self._radius
```

使用语法：

```python
c = Circle(5)
print(c.radius)      # 5     — 像属性一样读取，实际调了 @property 方法
c.radius = 10        # 赋值 — 实际调了 @radius.setter
del c.radius         # 删除 — 实际调了 @radius.deleter
```

只读属性（不给 setter）：

```python
class Student:
    def __init__(self, name):
        self._name = name

    @property
    def name(self):
        return self._name

s = Student("张三")
print(s.name)        # 张三
# s.name = "李四"    # AttributeError: can't set attribute
```

---

## 六、继承语法

```python
# 单继承
class Child(Parent):
    pass

# 多继承
class Child(ParentA, ParentB):
    pass
```

`super()` 的三种写法和区别：

```python
class Child(Parent):
    def __init__(self, x, y):
        # 写法一：Python 3 推荐（最常用）
        super().__init__(x)

        # 写法二：显式指定类（Python 2 遗留）
        super(Child, self).__init__(x)

        # 写法三：直接调父类（多继承时不推荐）
        Parent.__init__(self, x)

        self.y = y
```

**查看继承链和 MRO**：

```python
print(Child.__bases__)    # 直接父类元组： (<class '__main__.Parent'>,)
print(Child.__mro__)      # 完整解析顺序
print(Child.mro())        # 同上，方法形式
```

类型判断语法：

```python
isinstance(obj, Class)      # obj 是不是 Class 的实例（或其子类）
issubclass(Child, Parent)   # Child 是不是 Parent 的子类
```

---

## 七、方法重写语法

```python
class Parent:
    def greet(self):
        return "Hello"

class Child(Parent):
    def greet(self):                       # 方法名相同 = 重写
        return super().greet() + " World"  # 调父类的同名方法
```

**什么时候必须调 `super()`？**

- `__init__`：**必须调**，否则父类的初始化代码不执行
- 普通方法：**看需求**，想追加逻辑就调，想完全替换就不调

---

## 八、`abc` 抽象类语法

```python
from abc import ABC, abstractmethod

class Shape(ABC):                    # 继承 ABC

    @abstractmethod                  # 抽象方法：子类不实现就报错
    def area(self):
        ...

    @abstractmethod
    def perimeter(self):
        ...

    def describe(self):              # 普通方法：子类可以不重写，直接继承
        return f"面积：{self.area()}"
```

语法要点：

- 类必须继承 `ABC`
- 抽象方法用 `@abstractmethod` 装饰
- 抽象方法体里写 `...` 或 `pass` 都行（`...` 是 Python 风格惯例）
- 子类必须实现**所有**抽象方法才能实例化

---

## 九、常用魔术方法速查

```python
class Vector:
    def __init__(self, x, y):     # 构造
        self.x = x
        self.y = y

    def __str__(self):             # print() / str() 调用
        return f"Vector({self.x}, {self.y})"

    def __repr__(self):            # 交互环境直接输入变量名时调用
        return f"Vector({self.x!r}, {self.y!r})"

    def __len__(self):             # len() 调用
        return 2

    def __eq__(self, other):       # == 比较
        return self.x == other.x and self.y == other.y

    def __add__(self, other):      # + 运算符
        return Vector(self.x + other.x, self.y + other.y)

    def __getitem__(self, index):  # obj[0] 索引访问
        return [self.x, self.y][index]

    def __call__(self):            # 让实例像函数一样被调用
        return self.x + self.y

    def __enter__(self):           # with ... as ...: 进入时
        return self

    def __exit__(self, *args):     # with ... as ...: 退出时
        pass
```

| 魔术方法 | 触发场景 |
|----------|----------|
| `__init__` | `obj = Class()` |
| `__str__` | `print(obj)`, `str(obj)` |
| `__repr__` | 交互环境裸输变量名, `repr(obj)` |
| `__len__` | `len(obj)` |
| `__eq__` | `obj1 == obj2` |
| `__lt__` | `obj1 < obj2`（排序用） |
| `__add__` | `obj1 + obj2` |
| `__getitem__` | `obj[0]` |
| `__setitem__` | `obj[0] = val` |
| `__iter__` | `for x in obj:` |
| `__next__` | `next(obj)` |
| `__contains__` | `x in obj` |
| `__call__` | `obj()` |
| `__enter__/__exit__` | `with obj as x:` |
| `__hash__` | `hash(obj)`, 放入 set/dict 键 |

---

## 十、综合语法样板

```python
from abc import ABC, abstractmethod

class Animal(ABC):
    """动物基类 —— 抽象，不能直接实例化"""
    kingdom = "动物界"                    # 类属性

    def __init__(self, name):
        self._name = name                 # 受保护实例属性

    @property
    def name(self):                       # 只读属性
        return self._name

    @abstractmethod
    def speak(self):                      # 抽象方法
        ...

    def __str__(self):                    # 魔术方法
        return f"{self.kingdom} - {self.name}"


class Dog(Animal):
    """狗 —— 继承 Animal"""

    def __init__(self, name, breed):
        super().__init__(name)            # 调父类构造
        self.breed = breed                # 子类自己的属性

    def speak(self):                      # 实现抽象方法
        return f"{self.name}（{self.breed}）：汪汪！"


class Cat(Animal):
    """猫 —— 继承 Animal"""

    def speak(self):
        return f"{self.name}：喵喵~"
```
