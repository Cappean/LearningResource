# SQLAlchemy ORM 实战（SQLAlchemy Object-Relational Mapping）

> 📌 **适用版本**：Python 3.10+ / SQLAlchemy 2.0+（2.0 是大版本重构，API 与 1.4 有差异；文中代码基于 2.0 风格，1.4 部分兼容）
> 📖 **前置要求**：建议先掌握 Python 基础语法、面向对象（类与对象）、SQL 基础（SELECT/INSERT/UPDATE/DELETE/JOIN）；本机无需安装任何数据库，所有示例使用 Python 内置 SQLite。

---

## 一、SQLAlchemy 基础认知：为什么用 ORM

### 1.1 为什么需要它

> 💡 **为什么需要 SQLAlchemy？**

你写了一个用户模块，先 MySQL 写一套 SQL，再 PostgreSQL 又要改方言。每条查询都手写字符串，字段一改十处都要改，还容易拼错引号被 SQL 注入。SQLAlchemy 是 Python 生态最主流的 **ORM（Object-Relational Mapping，对象关系映射）** 库——把数据库表映射成 Python 类，把行映射成对象，把 SQL 操作映射成方法调用。你写 `session.query(User).filter_by(name='张三').first()`，它自动生成正确的 SQL，自动参数化防注入，自动适配不同数据库方言。

### 1.2 怎么用：先理解 ORM 的三层抽象

SQLAlchemy 提供三个层次的 API，从高到低：

- **ORM 层**（最高层）：声明式模型类，操作对象即操作数据库。开发效率最高，最常用。
- **Core 层**（中层）：SQL Expression Language，用 Python 表达式构建 SQL，不绑定类。
- **原生 SQL 层**（底层）：直接 `session.execute(text("SELECT ..."))`，灵活但失去 ORM 优势。

日常业务开发 90% 用 ORM 层；复杂报表、性能敏感场景下探 Core 或原生 SQL。

SQLAlchemy 在 Python 生态的地位：事实标准。Django ORM 仅限 Django 框架，SQLAlchemy 是框架无关的独立库，被 Flask-SQLAlchemy、FastAPI 教程、Pandas `to_sql` 等广泛集成。

### 1.3 试一试：最小可运行示例

```python
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

# 1. 创建 Engine（连接层）：SQLite 用 sqlite:///路径，内存库用 sqlite:///:memory:
engine = create_engine('sqlite:///:memory:', echo=False)   # echo=True 会打印生成的 SQL，便于调试

# 2. 声明式基类：所有模型类继承它
Base = declarative_base()

# 3. 定义模型类（对应一张表）
class User(Base):
    __tablename__ = 'users'                                # 表名
    id = Column(Integer, primary_key=True)                 # 主键
    name = Column(String(50))                              # 字符串字段
    age = Column(Integer)                                  # 整数字段

# 4. 创建表结构（建表）
Base.metadata.create_all(engine)

# 5. 创建 Session（会话，操作数据库的入口）
Session = sessionmaker(bind=engine)                        # 工厂类
session = Session()

# 6. 插入一条数据
user = User(name='张三', age=28)
session.add(user)                                          # 加入会话（尚未落库）
session.commit()                                           # 提交事务，真正写入
print('新增用户 ID:', user.id)                             # 提交后 id 自动回填
# 预期输出：新增用户 ID: 1

# 7. 查询
u = session.query(User).filter_by(name='张三').first()
print('查询结果:', u.name, u.age)
# 预期输出：查询结果: 张三 28

session.close()
```

### 1.4 常见坑

- **坑 1：以为 ORM 完全替代 SQL** — ORM 是抽象层不是替代品。复杂查询（多表 JOIN+窗口函数）用 ORM 写又长又慢，该下探 Core/原生 SQL 时不要硬撑。
- **坑 2：echo=True 上生产** — 调试时打印 SQL 很方便，生产环境会刷爆日志、泄露字段名。生产务必 `echo=False`。
- **坑 3：SQLAlchemy 1.x 与 2.0 API 混用** — 2.0 推荐 `session.execute(select(User))` 风格，1.x 的 `session.query(User)` 仍兼容但已不推荐。看教程注意版本。

### 1.5 进阶

SQLAlchemy 2.0 引入类型注解支持（`Mapped[int]` / `mapped_column`），与 Pydantic、dataclass 集成更紧密；异步版本 `AsyncSession` 配合 `asyncpg`/`aiomysql` 用于 FastAPI 等异步框架。

---

## 二、连接数据库：create_engine 与连接字符串

### 2.1 为什么需要它

> 💡 **为什么需要 Engine？**

Engine 是 SQLAlchemy 的"连接工厂"，所有数据库交互的起点。它管理底层连接池、方言（Dialect，不同数据库的 SQL 差异适配）、执行器。一个 Engine 对象贯穿整个应用生命周期，全局共享。

### 2.2 怎么用：连接字符串语法

连接字符串（Connection URL）格式：`方言+驱动://用户:密码@主机:端口/数据库名`。

```python
from sqlalchemy import create_engine, text

# SQLite 内存库（测试用，进程结束即丢）
engine_mem = create_engine('sqlite:///:memory:')

# SQLite 文件库（持久化）
engine_file = create_engine('sqlite:///./app.db')

# MySQL（需 pip install pymysql）
# engine_mysql = create_engine('mysql+pymysql://user:pwd@localhost:3306/mydb')

# PostgreSQL（需 pip install psycopg2-binary）
# engine_pg = create_engine('postgresql+psycopg2://user:pwd@localhost:5432/mydb')

# 关键参数
engine = create_engine(
    'sqlite:///./app.db',
    echo=False,                       # 是否打印 SQL 日志
    pool_size=5,                      # 连接池大小（SQLite 不适用，仅作演示）
    max_overflow=10,                  # 超出 pool_size 后最多再开 10 个连接
    pool_recycle=3600,                # 连接 1 小时后回收，防止数据库主动断开
    pool_pre_ping=True,               # 取连接前先 ping，避免拿到失效连接
    future=True                       # 启用 2.0 风格（SQLAlchemy 2.0 默认）
)

# 测试连接
with engine.connect() as conn:
    result = conn.execute(text("SELECT 1"))    # 原生 SQL 用 text 包裹
    print('连接测试:', result.scalar())        # scalar 取第一行第一列
# 预期输出：连接测试: 1
```

### 2.3 常见坑

- **坑 1：连接字符串密码含特殊字符** — 密码有 `@`/`:`/`/` 等会破坏 URL 解析。用 `urllib.parse.quote_plus(pwd)` 转义，或用 `URL.create()` 构造。
- **坑 2：SQLite 多线程报错** — SQLite 默认不允许跨线程使用连接。多线程场景加 `connect_args={'check_same_thread': False}`，并确保用连接池。
- **坑 3：连接泄露导致 "QueuePool limit reached"** — Session/Connection 用完没关，池耗尽。务必用 `with` 上下文或显式 `close()`。

### 2.4 进阶

`engine.dispose()` 关闭所有连接（用于测试隔离或重启）；`create_async_engine` 用于异步；只读副本可配多个 Engine 做读写分离。

---

## 三、声明式模型与类型映射

### 3.1 为什么需要它

> 💡 **为什么需要声明式模型？**

写原生 SQL 时，表结构散在 .sql 文件里，Python 代码访问结果靠字典下标，字段一改全局搜索字符串。声明式模型把"表结构"和"Python 类"绑定：改字段就是改类的属性，IDE 自动补全、类型检查、字段拼写错误编译期就暴露。

### 3.2 怎么用：Base、Column、类型映射

```python
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import declarative_base
from datetime import datetime

engine = create_engine('sqlite:///:memory:', echo=False)
Base = declarative_base()

class Article(Base):
    __tablename__ = 'articles'
    id = Column(Integer, primary_key=True)                  # 主键
    title = Column(String(100), nullable=False)             # 非空
    content = Column(Text)                                  # 长文本
    is_published = Column(Boolean, default=False)           # 默认值 False
    view_count = Column(Integer, default=0)                 # 默认值 0
    created_at = Column(DateTime, default=datetime.now)     # 默认当前时间
    tags = Column(String(200))                              # 标签（逗号分隔，简化演示）

Base.metadata.create_all(engine)                            # 建表

# 验证表结构
from sqlalchemy import inspect
insp = inspect(engine)
print('表名:', insp.get_table_names())
print('articles 字段:', [c['name'] for c in insp.get_columns('articles')])
# 预期输出：
# 表名: ['articles']
# articles 字段: ['id', 'title', 'content', 'is_published', 'view_count', 'created_at', 'tags']
```

常用类型映射表：

| Python 概念 | SQLAlchemy 类型 | SQLite 实际存储 | 说明 |
|------------|-----------------|----------------|------|
| 整数 | `Integer` | INTEGER | 32 位有符号 |
| 长整数 | `BigInteger` | INTEGER | 64 位 |
| 浮点数 | `Float` | REAL | 双精度 |
| 字符串 | `String(50)` | VARCHAR(50) | 必须指定长度 |
| 长文本 | `Text` | TEXT | 不限长度 |
| 布尔 | `Boolean` | INTEGER (0/1) | SQLite 无原生布尔 |
| 日期时间 | `DateTime` | TEXT/DATETIME | 存 datetime 对象 |
| JSON | `JSON` | TEXT | SQLAlchemy 1.1+ |

### 3.3 常见坑

- **坑 1：`String` 不指定长度** — `String` 不传长度在某些数据库（如 MySQL）会报错或退化为 TEXT。养成 `String(50)` 习惯。
- **坑 2：`default=datetime.now()` 加了括号** — 加括号在"类定义时"就求值，所有记录共用一个时间。正确：`default=datetime.now`（传函数对象，每行插入时调用）。
- **坑 3：Boolean 在 SQLite 看不出真假** — SQLite 用 0/1 存布尔，查询时 `Article.is_published == True` SQLAlchemy 自动转 `= 1`，直接看原生存储会困惑。

### 3.4 进阶

SQLAlchemy 2.0 推荐用 `Mapped[int]` + `mapped_column()` 配合类型注解，IDE 提示更好；`__table_args__` 可定义复合唯一约束、索引、表级参数。

---

## 四、主键与常用约束

### 4.1 为什么需要它

> 💡 **为什么需要约束？**

数据库不只是存数据，还要"防止存错数据"。邮箱重复注册、必填字段为空、订单金额为负——这些规则如果只靠应用层 if 判断，迟早被绕过。约束（Constraint）在数据库层兜底，确保数据完整性。

### 4.2 怎么用

```python
from sqlalchemy import create_engine, Column, Integer, String, UniqueConstraint, Index
from sqlalchemy.orm import declarative_base, sessionmaker

engine = create_engine('sqlite:///:memory:', echo=True)     # echo=True 观察 SQL
Base = declarative_base()

class Account(Base):
    __tablename__ = 'accounts'
    id = Column(Integer, primary_key=True, autoincrement=True)   # 主键自增
    username = Column(String(50), unique=True, nullable=False)    # 唯一 + 非空
    email = Column(String(100), unique=True, nullable=False)      # 唯一 + 非空
    nickname = Column(String(50), nullable=True)                  # 允许空
    status = Column(String(20), default='active', nullable=False) # 默认值 + 非空
    phone = Column(String(20), index=True)                        # 单独索引，加速查询

    __table_args__ = (
        UniqueConstraint('username', 'email', name='uix_user_email'),  # 复合唯一约束
        Index('ix_nick_status', 'nickname', 'status'),                 # 复合索引
    )

Base.metadata.create_all(engine)
# echo 输出会包含 CREATE TABLE 语句，能看到 UNIQUE/NOT NULL/INDEX 约束

Session = sessionmaker(bind=engine)
session = Session()

# 插入正常数据
session.add(Account(username='alice', email='alice@x.com'))
session.commit()

# 插入重复 username（违反唯一约束）
try:
    session.add(Account(username='alice', email='other@x.com'))
    session.commit()
except Exception as e:
    session.rollback()                                      # 出错必须回滚
    print('捕获异常:', type(e).__name__)
# 预期输出：捕获异常: IntegrityError（echo 还会打印失败的 INSERT SQL）
session.close()
```

常用约束速查：

- `primary_key=True`：主键，唯一且非空，一张表一个
- `unique=True`：唯一约束，列级
- `nullable=False`：非空
- `default=值`：插入时未指定则取此默认值
- `index=True`：建普通索引，加速等值/范围查询
- `server_default=text('CURRENT_TIMESTAMP')`：数据库端默认值（区别于 Python 端 default）

### 4.3 常见坑

- **坑 1：唯一约束违反后 Session 失效** — `IntegrityError` 后该 Session 不能再用，必须 `rollback()`，否则后续操作全报错。
- **坑 2：`default` 与 `server_default` 混淆** — `default` 是 Python 端求值（INSERT 时 ORM 填入），`server_default` 是数据库端 DEFAULT 子句。直接用 SQL 插入时后者才生效。
- **坑 3：滥用索引拖慢写入** — 每个索引都会让 INSERT/UPDATE 变慢。只为高频查询条件建索引。

### 4.4 进阶

`CheckConstraint` 自定义检查约束（如 `age >= 0`）；`ForeignKey` 外键约束（见关系映射）；`Composite Index` 复合索引顺序影响查询效率（高选择性字段在前）。

---

## 五、关系映射：relationship 与 ForeignKey

### 5.1 为什么需要它

> 💡 **为什么需要关系映射？**

一个作者有多篇文章（一对多），一篇文章属于一个作者（多对一）。原生 SQL 用 JOIN 查询，结果手动拼装。ORM 的 `relationship` 让你写 `author.articles` 直接拿到文章列表，写 `article.author` 直接拿到作者对象——JOIN 自动生成，对象自动组装。

### 5.2 怎么用：一对多与多对一

```python
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

engine = create_engine('sqlite:///:memory:', echo=False)
Base = declarative_base()

class Author(Base):
    __tablename__ = 'authors'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    # 一对多：一个作者有多篇文章
    # backref='author' 自动在 Article 上加 article.author 反向引用
    articles = relationship('Article', backref='author', cascade='all, delete-orphan')

class Article(Base):
    __tablename__ = 'articles'
    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    author_id = Column(Integer, ForeignKey('authors.id'))   # 外键指向 authors.id

Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# 一对多：作者 → 文章
author = Author(name='鲁迅')
author.articles = [                                          # 直接赋值列表，关系自动维护
    Article(title='狂人日记'),
    Article(title='阿Q正传'),
]
session.add(author)
session.commit()

# 多对一：文章 → 作者（通过 backref 自动生成）
art = session.query(Article).filter_by(title='狂人日记').first()
print(f'《{art.title}》的作者是 {art.author.name}')           # art.author 反向访问
# 预期输出：《狂人日记》的作者是 鲁迅

# 一对多：作者 → 文章列表
a = session.query(Author).filter_by(name='鲁迅').first()
print(f'{a.name} 的文章数: {len(a.articles)}')
for art in a.articles:
    print(' -', art.title)
# 预期输出：
# 鲁迅 的文章数: 2
#  - 狂人日记
#  - 阿Q正传

# cascade='all, delete-orphan'：删作者时自动删其文章
session.delete(a)
session.commit()
print('删除作者后文章数:', session.query(Article).count())   # 0，文章级联删除
# 预期输出：删除作者后文章数: 0
session.close()
```

`backref` 与 `back_populates` 的区别：

- `backref='author'`：一行代码同时定义双向关系，简单。
- `back_populates='articles'`（双向都要写）：显式声明，更清晰，适合复杂关系。

### 5.3 常见坑

- **坑 1：`N+1 查询问题`** — 循环里访问 `article.author.name`，每篇都触发一次查作者 SQL，100 篇文章 = 101 次查询。改用 `joinedload`/`selectinload` 预加载。
- **坑 2：`lazy='dynamic'` 误用** — `relationship(lazy='dynamic')` 返回的是 Query 对象而非列表，不能直接 `len()`，需 `.count()` 或 `.all()`。
- **坑 3：外键约束名写错** — `ForeignKey('authors.id')` 必须是 `表名.字段名`，不是类名。表名写错建表就报错。

### 5.4 进阶

多对多用 `relationship(secondary=关联表)`；自引用关系（如评论的父评论）用 `ForeignKey('comments.id')` 指向自身；`lazy` 参数控制加载策略：`select`（默认，访问时查）、`joined`（JOIN 一次查回）、`subquery`/`selectin`（IN 子查询批量加载）。

---

## 六、CRUD 基础操作

### 6.1 为什么需要它

> 💡 **为什么需要统一 CRUD 接口？**

增删改查是数据库操作的 90%。原生 SQL 每个 ORM 都要写 INSERT/UPDATE/DELETE 字符串，字段多了容易漏。SQLAlchemy 用 `add`/`commit`/`query`/`delete` 统一接口，对象属性改了自动生成 UPDATE，参数化天然防注入。

### 6.2 怎么用

```python
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker

engine = create_engine('sqlite:///:memory:', echo=False)
Base = declarative_base()

class Product(Base):
    __tablename__ = 'products'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    price = Column(Integer)
    stock = Column(Integer, default=0)

Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# === Create 新增 ===
p1 = Product(name='鼠标', price=80, stock=100)
p2 = Product(name='键盘', price=200, stock=50)
session.add(p1)                                            # 单条加入
session.add_all([p2])                                      # 批量加入
session.commit()                                           # 提交后主键回填
print(f'新增: {p1.id}-{p1.name}, {p2.id}-{p2.name}')
# 预期输出：新增: 1-鼠标, 2-键盘

# === Read 查询 ===
# by: 按等值条件
mouse = session.query(Product).filter_by(name='鼠标').first()
print('filter_by:', mouse.name, mouse.price)

# get: 按主键
kb = session.get(Product, 2)                              # 2.0 推荐 get 替代 query.get
print('get:', kb.name)

# all: 全部
print('全部:', [(p.id, p.name) for p in session.query(Product).all()])
# 预期输出：
# filter_by: 鼠标 80
# get: 键盘
# 全部: [(1, '鼠标'), (2, '键盘')]

# === Update 更新 ===
mouse.price = 90                                          # 改属性
session.commit()                                          # 提交后自动 UPDATE
print('更新后:', session.get(Product, 1).price)
# 预期输出：更新后: 90

# 批量更新（2.0 风格）
from sqlalchemy import update
session.execute(
    update(Product).where(Product.stock < 60).values(stock=60)
)
session.commit()
print('批量更新后键盘库存:', session.get(Product, 2).stock)
# 预期输出：批量更新后键盘库存: 60

# === Delete 删除 ===
session.delete(mouse)                                     # 单条删除
session.commit()
print('删除后剩余数:', session.query(Product).count())
# 预期输出：删除后剩余数: 1

session.close()
```

### 6.3 常见坑

- **坑 1：`add` 后未 `commit` 就关闭 Session** — 数据丢失。`add` 只加入会话，`commit` 才真正落库。
- **坑 2：改属性后忘了 `commit`** — SQLAlchemy 跟踪对象变化，但只在 `commit` 时生成 UPDATE。Web 请求结束没 commit 等于白改。
- **坑 3：`query.get(id)` 返回 None 当异常** — 主键不存在返回 None 而非报错。判断 `if obj is None` 后再访问属性。
- **坑 4：删除对象后又访问其属性** — 删除并 commit 后，对象处于 "detached" 状态，访问关系属性可能报错。需要 `expunge` 或重新查。

### 6.4 进阶

`session.flush()` 把变更刷到数据库但不提交（用于获取自增 ID）；`merge()` 把游离对象合并回会话；`bulk_insert_mappings`/`bulk_update_mappings` 批量操作绕过 ORM 开销提速 10 倍以上。

---

## 七、查询进阶：过滤、排序、分页、聚合

### 7.1 为什么需要它

> 💡 **为什么需要查询进阶？**

现实查询很少是 "查全部"。订单系统要按时间倒序分页、商品要按价格区间筛选、报表要统计销量总和——这些都要 `filter`/`order_by`/`limit`/`func` 组合完成。

### 7.2 怎么用

```python
from sqlalchemy import create_engine, Column, Integer, String, func, or_, and_
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

engine = create_engine('sqlite:///:memory:', echo=False)
Base = declarative_base()

class Order(Base):
    __tablename__ = 'orders'
    id = Column(Integer, primary_key=True)
    user = Column(String(50))
    amount = Column(Integer)
    status = Column(String(20))
    created = Column(String(20))                          # 简化用字符串存日期

Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

# 批量造数据
orders = [
    Order(user='alice', amount=100, status='paid',    created='2024-01-01'),
    Order(user='alice', amount=200, status='paid',    created='2024-01-05'),
    Order(user='bob',   amount=50,  status='pending', created='2024-01-03'),
    Order(user='bob',   amount=300, status='paid',    created='2024-01-07'),
    Order(user='carol', amount=150, status='shipped', created='2024-01-09'),
    Order(user='carol', amount=80,  status='cancelled', created='2024-01-11'),
]
session.add_all(orders)
session.commit()

# 1. filter 表达式（与 filter_by 区别：filter 用 Python 表达式，更灵活）
print('filter 金额>100 且 已支付:')
for o in session.query(Order).filter(Order.amount > 100, Order.status == 'paid'):
    print(f'  {o.user}: {o.amount}')
# 预期输出：
#   alice: 200
#   bob: 300

# 2. like / in_ / between
print('like 模糊:')
for o in session.query(Order).filter(Order.user.like('a%')):    # a 开头
    print(f'  {o.user}')
print('in_ 集合:')
for o in session.query(Order).filter(Order.status.in_(['paid', 'shipped'])):
    print(f'  {o.status}')
print('between 区间:')
for o in session.query(Order).filter(Order.amount.between(80, 150)):
    print(f'  {o.amount}')
# 预期输出：
# like 模糊: alice / alice
# in_ 集合: paid / paid / paid / shipped
# between 区间: 100 / 150 / 80

# 3. or_ / and_ 组合
print('or_ 组合:')
for o in session.query(Order).filter(
    or_(Order.status == 'pending', Order.amount > 200)
):
    print(f'  {o.user}-{o.status}-{o.amount}')
# 预期输出：
#   bob-pending-50
#   bob-paid-300

# 4. order_by 排序
print('order_by 金额降序:')
for o in session.query(Order).order_by(Order.amount.desc()).limit(3):
    print(f'  {o.user}: {o.amount}')
# 预期输出：bob: 300 / alice: 200 / carol: 150

# 5. limit/offset 分页
page, size = 1, 2
print(f'分页第 {page} 页:')
q = session.query(Order).order_by(Order.id).offset((page-1)*size).limit(size)
for o in q:
    print(f'  id={o.id} {o.user}')
# 预期输出：id=1 alice / id=2 alice

# 6. 聚合 func.count/sum/avg
print('按用户聚合:')
rows = session.query(
    Order.user,
    func.count(Order.id).label('order_cnt'),
    func.sum(Order.amount).label('total'),
    func.avg(Order.amount).label('avg'),
).group_by(Order.user)
for row in rows:
    print(f'  {row.user}: 单数={row.order_cnt} 总额={row.total} 均价={int(row.avg)}')
# 预期输出（顺序可能不同）：
#   alice: 单数=2 总额=300 均价=150
#   bob: 单数=2 总额=350 均价=175
#   carol: 单数=2 总额=230 均价=115

session.close()
```

`filter` 与 `filter_by` 对比：

- `filter_by(name='张三')`：关键字参数，只能等值，简洁。
- `filter(User.name == '张三')`：表达式，支持 `>`/`<`/`like`/`in_`，灵活。**推荐统一用 `filter`**。

### 7.3 常见坑

- **坑 1：`filter(User.name == None)` 写法过时** — 2.0 推荐 `User.name.is_(None)`，更明确避免 `==` 与 `is` 歧义。
- **坑 2：分页不排序导致结果不稳定** — 不排序时数据库返回顺序不保证，分页可能漏数据或重复。分页必须带 `order_by`。
- **坑 3：聚合查询忘记 `label`** — 不 `label` 时取值靠下标 `row[1]`，可读性差。养成 `.label('别名')` 习惯。

### 7.4 进阶

`having` 过滤聚合后结果；`join` 表连接（`query(A, B).join(B, A.id == B.a_id)`）；`subquery`/`cte` 子查询；窗口函数 `func.row_number().over(...)`。

---

## 八、Session 生命周期

### 8.1 为什么需要它

> 💡 **为什么需要理解 Session 生命周期？**

Session 不是"打开就一直用"。它在内存中跟踪所有对象变化，长期持有会内存泄漏；并发请求共享 Session 会数据错乱。Session 用完必须关闭——这是 Web 应用最容易出错的一环。

### 8.2 怎么用：sessionmaker 与 with 上下文

```python
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session

engine = create_engine('sqlite:///:memory:', echo=False)
Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    name = Column(String(50))

Base.metadata.create_all(engine)

# sessionmaker 是 Session 工厂（绑定到 engine）
Session = sessionmaker(bind=engine)

# 用法 1：手动管理（容易忘 close，不推荐）
session = Session()
try:
    session.add(User(name='A'))
    session.commit()
finally:
    session.close()                                        # 必须关

# 用法 2：with 上下文（推荐，自动 close）
with Session() as session:
    session.add(User(name='B'))
    session.commit()                                       # with 退出时自动 close
    # 注意：with 只保证 close，不保证 commit。异常时不会自动 rollback

# 用法 3：scoped_session（Web 框架常用，线程安全）
# 每个线程拿到独立的 Session，共享同一工厂
ScopedSession = scoped_session(Session)
ScopedSession.add(User(name='C'))
ScopedSession.commit()
ScopedSession.remove()                                     # 线程结束 remove，释放资源

print('用户数:', ScopedSession.execute(
    __import__('sqlalchemy').text('SELECT COUNT(*) FROM users')
).scalar())
# 预期输出：用户数: 3（A/B/C 各一条）
```

Session 的关键状态：

- **new**：刚 add 未 flush
- **dirty**：属性被改未 flush
- **deleted**：标记删除未 flush
- **detached**：close 后对象脱离 Session，访问关系属性会报错

### 8.3 常见坑

- **坑 1：Session 跨请求共享** — Web 应用中 Session 必须每请求新建、结束关闭。共享 Session 会导致 A 请求看到 B 请求的未提交数据。
- **坑 2：异常后不 rollback 直接复用** — 异常后 Session 内部状态损坏，必须 `rollback()` 或 `close()` 后新建。
- **坑 3：`scoped_session` 忘 `remove()`** — 线程池复用线程时，旧 Session 残留导致数据错乱。请求结束钩子里调 `remove()`。

### 8.4 进阶

`Session(bind=engine)` 可临时换绑定（读写分离）；`AsyncSession` 异步版本；`Session.expire_all()` 强制所有对象下次访问时重新查询（缓存失效）。

---

## 九、事务与回滚

### 9.1 为什么需要它

> 💡 **为什么需要事务？**

转账场景：A 扣 100、B 加 100。如果中间崩溃，A 扣了 B 没加，钱凭空消失。事务保证"要么都成功，要么都回滚"。SQLAlchemy 的 `commit`/`rollback` 是事务边界的控制点。

### 9.2 怎么用

```python
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import IntegrityError

engine = create_engine('sqlite:///:memory:', echo=False)
Base = declarative_base()

class Account(Base):
    __tablename__ = 'accounts'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)
    balance = Column(Integer, default=0)

Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)

def transfer(from_name, to_name, amount):
    """事务示例：A 向 B 转账"""
    session = Session()
    try:
        a = session.query(Account).filter_by(name=from_name).with_for_update().first()  # 行锁
        b = session.query(Account).filter_by(name=to_name).with_for_update().first()
        if a.balance < amount:
            raise ValueError('余额不足')
        a.balance -= amount
        b.balance += amount
        session.commit()                                   # 事务提交：转账生效
        print(f'{from_name}->{to_name} {amount} 成功')
    except Exception as e:
        session.rollback()                                 # 回滚：所有变更撤销
        print(f'转账失败: {e}')
    finally:
        session.close()

# 初始化
s = Session()
s.add(Account(name='A', balance=1000))
s.add(Account(name='B', balance=500))
s.commit()
s.close()

transfer('A', 'B', 200)                                    # 正常
transfer('A', 'B', 9999)                                   # 余额不足，回滚

# 验证
with Session() as s:
    a = s.query(Account).filter_by(name='A').first()
    b = s.query(Account).filter_by(name='B').first()
    print(f'A={a.balance}, B={b.balance}')
# 预期输出：
# A->B 200 成功
# 转账失败: 余额不足
# A=800, B=700

# 异常处理：唯一约束违反
with Session() as s:
    try:
        s.add(Account(name='A', balance=0))                # 名字重复
        s.commit()
    except IntegrityError as e:
        s.rollback()
        print('唯一约束违反，已回滚')
# 预期输出：唯一约束违反，已回滚
```

### 9.3 常见坑

- **坑 1：异常未 rollback 导致 Session 卡死** — `IntegrityError` 后 Session 进入失效状态，必须 `rollback()` 才能继续用。
- **坑 2：以为 `with Session()` 会自动 commit** — with 只保证 close，commit 要手动。异常时不会自动 rollback，需在 try/except 里处理。
- **坑 3：长事务锁表** — 一个事务里做了很多事，连接长时间不释放，其他请求阻塞。事务要短小，业务完成立即 commit。

### 9.4 进阶

`with engine.begin()` 自动提交或回滚的连接级事务；嵌套事务 `session.begin_nested()` 用 SAVEPOINT；`with_for_update()` 行锁防并发修改。

---

## 十、横向对比：SQLAlchemy ORM vs Core vs 原生 SQL

### 10.1 为什么对比

> 💡 **为什么需要知道三层 API 的区别？**

SQLAlchemy 不是非黑即白的"用 ORM 或不用"。三层 API 各有所长：ORM 开发快但性能有损耗，原生 SQL 灵活但失去防护，Core 居中。理解差异才能在不同场景选对工具，避免"拿 ORM 硬写复杂报表"或"拿原生 SQL 重复造轮子"。

### 10.2 三层 API 对比

| 维度 | ORM 层 | Core 层 | 原生 SQL |
|------|--------|---------|---------|
| **抽象级别** | 最高（操作对象） | 中（Python 表达式构 SQL） | 最低（写字符串） |
| **开发效率** | 高 | 中 | 低 |
| **性能** | 中（有 ORM 开销） | 高 | 最高 |
| **SQL 注入防护** | 天然参数化 | 参数化 | 需手动 `text` + 参数 |
| **数据库迁移** | 方言自动适配 | 方言自动适配 | 需手动改 SQL |
| **复杂查询** | 笨重 | 灵活 | 最灵活 |
| **学习曲线** | 陡峭 | 平缓 | 看你 SQL 基础 |
| **典型代码** | `session.query(User).all()` | `select(User.c.name)` | `text("SELECT name FROM users")` |

### 10.3 选型指南

- **选 ORM 层**：
  - 业务 CRUD 占主导（90% 的 Web 应用）
  - 团队希望用对象思维而非 SQL 思维
  - 需要跨数据库移植
  - 字段频繁变动，希望 IDE 重构支持

- **选 Core 层**：
  - 批量 ETL 操作（INSERT 大量数据）
  - 复杂报表查询，ORM 写起来太绕
  - 性能敏感，需要精确控制 SQL

- **选原生 SQL**：
  - 用到数据库特有语法（如 PostgreSQL 的 JSONB 操作符）
  - 极致性能（百万级批量写入）
  - 已有成熟 SQL 语句直接复用

### 10.4 混合策略（实战推荐）

实际项目三层混用：

- 业务 CRUD → ORM（开发快、防注入）
- 报表统计 → Core 或原生 SQL（性能好）
- 数据库迁移 → Alembic（基于 SQLAlchemy，自动生成迁移脚本）

```python
# 同一个 Session 内三层混用
from sqlalchemy import text, select

# ORM 风格
users = session.query(User).filter(User.age > 18).all()

# Core 风格（2.0 推荐）
stmt = select(User).where(User.age > 18)
users = session.execute(stmt).scalars().all()

# 原生 SQL
result = session.execute(text("SELECT * FROM users WHERE age > :age"), {'age': 18})
for row in result:
    print(row.name)
```

### 10.5 常见坑

- **坑 1：用 ORM 写百万级批量插入** — ORM 跟踪每个对象，百万条内存爆炸且慢。改用 `session.bulk_insert_mappings` 或 Core `insert()`。
- **坑 2：原生 SQL 字符串拼接** — `text(f"WHERE name = '{name}'")` 是 SQL 注入漏洞。必须用参数化 `text("WHERE name = :name")` + `{'name': name}`。
- **坑 3：ORM 与原生 SQL 混用导致 Session 状态不一致** — 用原生 SQL 改了数据，ORM 缓存的对象还停留旧值。改后 `session.expire_all()` 刷新缓存。

---

## 十一、⚠️ 法律与道德提示

SQLAlchemy 是工具，正确使用才能保障数据安全。请务必遵守：

- **SQL 注入防护**：SQLAlchemy 的 ORM 查询天然参数化，`filter(User.name == name)` 不会拼接字符串。但用 `text()` 写原生 SQL 时，**严禁字符串拼接**，必须用占位符 `:name` + 参数字典。任何拼接用户输入的 SQL 都是高危漏洞。
- **连接字符串密码管理**：
  - 不要把数据库密码硬编码进代码或提交到 Git。
  - 用环境变量 `os.getenv('DB_PASSWORD')` 或密钥管理服务（如 Vault）。
  - 配置文件加 `.gitignore`，避免误提交。
- **生产环境连接池配置**：
  - `pool_size` 根据数据库 max_connections 设，留余量给其他服务。
  - `pool_pre_ping=True` 防止拿到被数据库主动断开的失效连接。
  - `pool_recycle=3600` 定期回收，避免长连接被防火墙或数据库超时断开。
- **最小权限原则**：应用使用的数据库账号只授予必要权限（SELECT/INSERT/UPDATE/DELETE），不用 root/sa。误删表不会波及其他库。
- **敏感字段加密**：身份证、手机号等存库前加密或脱敏，不要明文。SQLAlchemy 的 `TypeDecorator` 可封装透明加解密。
- **审计日志**：关键表（如账户、订单）的增删改记录操作人、时间、变更前后值，便于事后追溯。
- **遵守数据合规**：GDPR/《个人信息保护法》要求"被遗忘权"，删除接口要能联动清理相关表，不能留残数据。

---

## 十二、📖 知识扩展：常被忽略但重要的知识点

对照主流 SQLAlchemy 入门教程，补充以下高频但易遗漏点：

- **Alembic 数据库迁移**：基于 SQLAlchemy 的迁移工具，类似 Django migrations。模型改了字段，Alembic 自动生成 ALTER TABLE 脚本，避免手动改库结构。
- **连接池事件**：`event.listens_for(Engine, 'connect')` 可在连接建立时注入 PRAGMA 或初始化 SQL。
- **混合属性 `hybrid_property`**：同一属性在 Python 端是方法、在 SQL 端是表达式，适合"年龄=当前年-出生年"这类派生字段。
- **`__repr__` 调试**：模型类加 `__repr__` 打印对象时显示关键字段，调试日志可读性大幅提升。
- **二级缓存**：SQLAlchemy 本身不做查询缓存，可配合 `dogpile.cache` 对热点查询结果缓存。
- **只读模型与视图**：`__table_args__ = {'info': {'is_view': True}}` 标记视图，配合 `__autoresolver__` 处理；也可 `Table('v_xxx', metadata, autoload_with=engine)` 直接反射。
- **批量操作 API（2.0）**：`session.execute(insert(User), [{'name': 'A'}, {'name': 'B'}])` 一次插入多行，比循环 add 快几十倍。

---

## ✅ 你已经学会了什么

请逐项自检，能勾选才算掌握：

### 基础认知
- [ ] 我能解释 ORM 的概念，理解表→类、行→对象、SQL→方法调用的映射
- [ ] 我知道 SQLAlchemy 在 Python 生态的地位，能区分 ORM/Core/原生 SQL 三层 API
- [ ] 我会用 `create_engine` 连接 SQLite/MySQL/PostgreSQL

### 模型与约束
- [ ] 我会定义声明式模型，掌握 Integer/String/DateTime/Boolean/Text 等类型映射
- [ ] 我会用 primary_key/unique/nullable/default/index 约束
- [ ] 我知道 `default`（Python 端）与 `server_default`（数据库端）的区别
- [ ] 我会用 `__table_args__` 定义复合唯一约束与复合索引

### 关系映射
- [ ] 我会用 `relationship` + `ForeignKey` 定义一对多关系
- [ ] 我会用 `backref` 或 `back_populates` 建立双向访问
- [ ] 我知道 N+1 查询问题，会用 `joinedload`/`selectinload` 预加载
- [ ] 我会配置 `cascade='all, delete-orphan'` 实现级联删除

### CRUD 与查询
- [ ] 我会 add/commit/query/get/delete 完成增删改查
- [ ] 我会用 `filter` 表达式（`==`/`>`/`like`/`in_`/`between`）
- [ ] 我会用 `or_`/`and_` 组合条件
- [ ] 我会用 `order_by`/`limit`/`offset` 排序分页
- [ ] 我会用 `func.count`/`func.sum`/`func.avg` 聚合 + `group_by`

### Session 与事务
- [ ] 我会用 `sessionmaker` 创建 Session 工厂
- [ ] 我会用 `with Session() as s` 上下文管理
- [ ] 我知道 `scoped_session` 的线程安全用途
- [ ] 我会在异常时 `rollback()`，理解事务的原子性
- [ ] 我知道 `with` 不自动 commit，需手动提交

### 选型与安全
- [ ] 我能区分 ORM/Core/原生 SQL 的适用场景并正确选型
- [ ] 我知道 ORM 天然参数化防注入，原生 SQL 必须用 `text` + 参数
- [ ] 我会用环境变量管理数据库密码，不硬编码
- [ ] 我会配置 `pool_size`/`pool_pre_ping`/`pool_recycle` 生产连接池
- [ ] 我知道最小权限原则，应用账号不授 root

---

## 📚 延伸阅读

- **官方文档**：搜索 "SQLAlchemy 2.0 Documentation"，重点看 ORM Tutorial 与 Session 基础
- **迁移工具**：搜索 "Alembic tutorial"，学习自动生成迁移脚本
- **性能优化**：搜索 "SQLAlchemy N+1 query"，理解 `lazy` 加载策略与 `joinedload`
- **异步支持**：搜索 "SQLAlchemy AsyncSession"，配合 FastAPI/asyncio 使用
- **相关库**：Django ORM（Django 内置）、Tortoise ORM（异步）、SQLModel（FastAPI 作者出品，Pydantic+SQLAlchemy）
- **实战方向**：在 Flask/FastAPI Web 后端、数据分析 ETL、报表系统中应用
- **进阶主题**：复合主键、多态映射（单表继承/联表继承）、自定义类型 `TypeDecorator`、事件系统 `event.listen`
