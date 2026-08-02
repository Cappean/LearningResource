# Flask 框架基础（Flask Routing, Jinja2 & Request/Response）

> 📌 **适用版本**：Python 3.10+ / Flask 3.x
> 📖 **前置要求**：建议先看 Python 基础语法、函数与装饰器、HTTP 协议基础（GET/POST、状态码、Header）。

---

## 一、为什么需要 Web 框架

> 💡 **为什么需要 Flask？**
> 想象你要做一个网站，让用户在浏览器里看到"Hello"。不用框架的话，你得自己写一段程序：监听 80 端口、解析 HTTP 请求行、解析 Header、解析 Body、分发到对应处理函数、构造 HTTP 响应……光这些"非业务"代码就几百行。Web 框架把这些公共活全包了，让你只关心业务逻辑——**框架就是帮你处理 HTTP 协议细节的工具箱**。

### 1.1 Web 框架做什么

一个 Web 框架至少帮你做这 5 件事：

1. **监听端口**：启动服务器，接收浏览器请求
2. **路由分发**：根据 URL 把请求送给对应的 Python 函数
3. **请求解析**：把 HTTP 请求封装成 Python 对象，方便取参数
4. **响应构造**：把 Python 返回值封装成 HTTP 响应
5. **中间件/钩子**：统一处理鉴权、日志、异常等横切逻辑

### 1.2 Flask 是什么

Flask 是 Python 的**轻量级 Web 框架（Microframework，微框架）**，由 Armin Ronacher 在 2010 年开源。它的核心哲学是"**只给骨架，不替你做决定**"：

- 核心只有路由 + 请求/响应对象，约 2000 行代码
- 模板引擎（Jinja2）、数据库、表单、认证等都可插拔
- 你想用什么库就用什么库，自由度极高

与之相对的是 Django（"全家桶"，自带 ORM/Admin/表单/认证），FastAPI（"异步优先"，类型驱动）。

### 1.3 Flask vs Django vs FastAPI 横向对比

这是新手最常问的问题：**到底学哪个？** 我们从 7 个维度对比：

| 维度 | Flask | Django | FastAPI |
|------|-------|--------|---------|
| **定位** | 微框架，灵活自由 | 全家桶，开箱即用 | 异步优先，类型驱动 |
| **代码量起步** | 5 行起 | 100+ 行（脚手架） | 10 行起 |
| **模板引擎** | Jinja2（内置） | DTL（自有）+ Jinja2 可选 | 无（主打 API，可配 Jinja2） |
| **ORM** | 无（常配 SQLAlchemy） | Django ORM（自带） | 无（常配 SQLAlchemy/Tortoise） |
| **Admin 后台** | 无（需自己写或用扩展） | 自带，开箱即用 | 无 |
| **异步支持** | 2.0+ 支持，但生态偏同步 | 3.1+ 支持，仍在演进 | 原生 async，性能最强 |
| **性能** | 中（同步 WSGI） | 中 | 高（ASGI，Starlette 内核） |
| **学习曲线** | 平缓，适合入门 | 中等（概念多但文档好） | 中等（要懂类型注解） |
| **适用场景** | 中小型 Web、API、原型 | 大型全栈 Web、CMS、电商 | 高并发 API、微服务、AI 推理服务 |
| **生态扩展** | 大量 Flask-XXX 扩展 | 海量内置 + 第三方包 | 增长最快，Pydantic 加持 |
| **典型用户** | Pinterest、LinkedIn（早期） | Instagram、Disqus | Uber、Netflix |

**怎么选**：

- **新手入门 Web** → **Flask**（最简单，理解框架本质）
- **企业级全栈 Web**（带后台管理） → **Django**（少写代码）
- **高并发 API / AI 服务** → **FastAPI**（性能 + 类型安全）
- **老旧项目维护** → 用项目原有框架

> 📖 **知识扩展**：还有 Bottle（比 Flask 更小，单文件）、Tornado（老牌异步，性能强）、Sanic（类 Flask 语法但异步）等小众框架，按需了解。**学完 Flask 再学 FastAPI 几乎无门槛**，两者语法高度相似。

### 1.4 WSGI 与 ASGI 的区别

这是 Web 框架的底层协议，理解了能更好选型：

- **WSGI（Web Server Gateway Interface）**：同步协议，一个请求占一个线程/进程，Flask/Django 传统模式
- **ASGI（Asynchronous Server Gateway Interface）**：异步协议，单线程可处理大量并发，FastAPI/Django 新模式

> 💡 **比喻**：WSGI 像餐厅服务员——一个服务员一次只服务一桌；ASGI 像自助餐厅——一个服务员同时照看多桌，谁有需求就响应谁。IO 密集型（等数据库、等下游 API）用 ASGI 收益最大。

---

## 二、安装与第一个程序

### 2.1 安装

```bash
pip install flask
```

### 2.2 Hello World：5 行代码

```python
# 文件: app.py
from flask import Flask

app = Flask(__name__)          # 创建 Flask 应用实例

@app.route("/")                # 路由：访问 / 时执行下面的函数
def hello():
    return "Hello, Flask!"     # 返回值就是响应体

if __name__ == "__main__":
    app.run(debug=True)        # 启动开发服务器，debug 模式自动重载
```

运行：

```bash
python app.py
```

控制台显示：

```
* Running on http://127.0.0.1:5000
```

浏览器访问 `http://127.0.0.1:5000/`，看到 `Hello, Flask!`。

> 💡 **要点**：`@app.route("/")` 是装饰器（Decorator），把 `hello` 函数注册到 URL `/` 上。这就是 Flask 路由的核心机制。

### 2.3 常见坑

> ⚠️ **坑1：用 app.run 上生产**
> **原因**：`app.run()` 启动的是单线程开发服务器，性能差且无容错。
> **正确做法**：生产用 `gunicorn`（Linux/Mac）或 `waitress`（Windows）：
> ```bash
> pip install gunicorn
> gunicorn -w 4 -b 0.0.0.0:8000 app:app
> ```
> 其中 `-w 4` 表示 4 个 worker 进程，`app:app` 表示 `app.py` 文件里的 `app` 对象。

> ⚠️ **坑2：debug=True 上生产**
> **原因**：debug 模式暴露 Werkzeug 调试器，可远程执行任意 Python 代码，极危险。
> **正确做法**：生产环境用环境变量控制，`app.run(debug=os.getenv("FLASK_DEBUG")=="1")`。

---

## 三、路由：URL 到函数的映射

### 3.1 基础路由

```python
@app.route("/")
def index():
    return "首页"

@app.route("/about")
def about():
    return "关于我们"

@app.route("/contact")
def contact():
    return "联系我们"
```

### 3.2 动态路由：从 URL 取参数

```python
# <name> 是变量，会作为参数传给函数
@app.route("/user/<name>")
def user_profile(name):
    return f"用户: {name}"

# 指定类型转换器
@app.route("/post/<int:post_id>")      # int: 只匹配整数
def post(post_id):
    return f"文章 ID: {post_id}（类型: {type(post_id).__name__}）"

@app.route("/path/<path:subpath>")     # path: 匹配含 / 的路径
def subpath(subpath):
    return f"子路径: {subpath}"

@app.route("/price/<float:amount>")    # float: 匹配浮点数
def price(amount):
    return f"价格: {amount}"
```

访问示例：

| URL | 响应 |
|-----|------|
| `/user/alice` | 用户: alice |
| `/post/42` | 文章 ID: 42（类型: int） |
| `/path/a/b/c` | 子路径: a/b/c |
| `/price/9.9` | 价格: 9.9 |

### 3.3 HTTP 方法

```python
from flask import request

# 默认只处理 GET
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        return "处理登录表单"
    return "显示登录页面"
```

HTTP 方法语义（**RESTful 设计的核心**，下一个文件详细讲）：

| 方法 | 语义 | 幂等 | 典型场景 |
|------|------|------|----------|
| GET | 读取 | 是 | 查看文章 |
| POST | 创建 | 否 | 提交新文章 |
| PUT | 全量更新 | 是 | 替换文章 |
| PATCH | 部分更新 | 否 | 改标题 |
| DELETE | 删除 | 是 | 删文章 |

> 💡 **幂等（Idempotent）**：同一请求执行多次效果相同。GET 请求一次和十次结果一样，所以幂等；POST 每次都新建数据，不幂等。

### 3.4 URL 反向生成：url_for

不要硬编码 URL，用 `url_for` 根据函数名反向生成，改路由时自动更新：

```python
from flask import url_for

@app.route("/user/<name>")
def user_profile(name):
    return f"用户: {name}"

@app.route("/")
def index():
    # url_for("函数名", 参数)
    url = url_for("user_profile", name="alice")
    return f'访问 <a href="{url}">Alice</a>'
    # 生成: /user/alice
```

### 3.5 常见坑

> ⚠️ **坑1：路由函数重名**
> **原因**：两个函数都叫 `index`，Flask 报 `AssertionError: View function mapping is overwriting`。
> **正确做法**：函数名唯一；或用 `endpoint` 参数显式指定，`@app.route("/x", endpoint="x_index")`。

> ⚠️ **坑2：动态路由末尾斜杠不一致**
> **原因**：访问 `/user`（定义是 `/user/`）会 308 重定向，浏览器多一次请求。
> **正确做法**：定义时不加末尾斜杠（`/user`），除非是目录型资源。

---

## 四、请求对象：拿用户发来的数据

Flask 用全局对象 `request` 封装当前请求。注意它叫"全局"其实是**线程局部变量（Thread Local）**，多线程下每个请求看到的 `request` 是各自的。

### 4.1 取 URL 参数（Query String）

```python
# 访问 /search?q=flask&page=2
@app.route("/search")
def search():
    keyword = request.args.get("q")              # 单个值
    page = request.args.get("page", 1, type=int) # 带默认值和类型转换
    all_args = request.args.to_dict()            # 全部参数
    return f"搜索 {keyword}，第 {page} 页"
```

### 4.2 取表单数据（POST）

```python
@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")
    password = request.form.get("password")
    return f"登录: {username}"
```

### 4.3 取 JSON 数据

```python
from flask import jsonify

@app.route("/api/user", methods=["POST"])
def create_user():
    data = request.get_json()     # 解析 JSON body
    name = data["name"]
    age = data["age"]
    return jsonify({"id": 1, "name": name, "age": age})
```

### 4.4 取 Header、Cookie、文件

```python
@app.route("/upload", methods=["POST"])
def upload():
    # Header
    token = request.headers.get("Authorization")
    # Cookie
    session_id = request.cookies.get("session_id")
    # 文件上传
    file = request.files.get("avatar")
    if file:
        file.save(f"./uploads/{file.filename}")
    return "上传成功"
```

### 4.5 常见坑

> ⚠️ **坑1：request.get_json() 报错**
> **原因**：客户端没设 `Content-Type: application/json`，Flask 拒绝解析。
> **正确做法**：客户端设 Header；或服务端 `request.get_json(force=True)` 强制解析（不推荐，绕过校验）。

> ⚠️ **坑2：直接用 request.json**
> **原因**：`request.json` 在无 JSON 时抛异常，而 `get_json()` 返回 None 更安全。
> **正确做法**：用 `request.get_json(silent=True)` 静默失败。

---

## 五、响应对象：控制返回内容

### 5.1 返回字符串/字典

```python
@app.route("/text")
def text():
    return "纯文本"                    # Content-Type: text/html

@app.route("/json")
def json_resp():
    return {"code": 0, "data": "ok"}   # Flask 自动转 JSON
```

### 5.2 自定义状态码与 Header

```python
from flask import Response

@app.route("/created")
def created():
    return "Created", 201, {"X-Custom": "hello"}
    # 201 状态码，自定义 Header
```

### 5.3 用 jsonify 确保中文不乱码

```python
from flask import jsonify

@app.route("/api/cn")
def cn():
    return jsonify({"msg": "你好，世界"})
    # Content-Type: application/json; charset=utf-8
```

> ⚠️ **坑：直接返回 dict 中文乱码**
> **原因**：Flask 2.x 默认 `JSON_AS_ASCII=True`，中文被转义成 `\uXXXX`。
> **正确做法**：`app.json.ensure_ascii = False`（Flask 2.2+）；或统一用 `jsonify`。

---

## 六、模板：Jinja2 渲染 HTML

### 6.1 为什么需要模板

直接拼字符串生成 HTML 太痛苦：

```python
# 反面教材
@app.route("/user/<name>")
def user(name):
    return f"<html><body><h1>欢迎, {name}</h1></body></html>"
```

页面一复杂就乱。模板引擎（Template Engine）让你在 HTML 里写逻辑，逻辑与展示分离。Flask 内置 Jinja2（Flask 作者亲自操刀的模板引擎）。

### 6.2 目录结构

```
项目根/
├── app.py
└── templates/        # 模板目录（Flask 默认找这里）
    └── user.html
```

### 6.3 第一个模板

`templates/user.html`：

```html
<!DOCTYPE html>
<html>
<body>
    <h1>欢迎, {{ name }}！</h1>
    <p>你的年龄是 {{ age }}</p>
</body>
</html>
```

`app.py`：

```python
from flask import render_template

@app.route("/user/<name>")
def user(name):
    return render_template("user.html", name=name, age=20)
```

访问 `/user/alice`，渲染出：

```html
<h1>欢迎, alice！</h1>
<p>你的年龄是 20</p>
```

### 6.4 Jinja2 语法

```html
{# 注释 #}

{# 变量 #}
{{ user.name }}
{{ user["name"] }}
{{ 1 + 2 }}
{{ name | upper }}              {# 过滤器：转大写 #}
{{ name | default("匿名") }}    {# 默认值 #}

{# 控制结构 #}
{% if age >= 18 %}
    <p>成年人</p>
{% else %}
    <p>未成年</p>
{% endif %}

{% for item in items %}
    <li>{{ loop.index }}: {{ item }}</li>
    {# loop.index 是 1 开始的下标，loop.index0 是 0 开始 #}
{% endfor %}

{# 宏（类似函数） #}
{% macro greet(name) %}
    <p>Hello, {{ name }}</p>
{% endmacro %}
{{ greet("Alice") }}

{# 模板继承 #}
{# base.html #}
<html>
<body>
    {% block content %}{% endblock %}
</body>
</html>

{# child.html #}
{% extends "base.html" %}
{% block content %}
    <h1>子页面内容</h1>
{% endblock %}
```

### 6.5 试一试：博客列表页

`templates/posts.html`：

```html
<!DOCTYPE html>
<html>
<head><title>博客</title></head>
<body>
    <h1>文章列表</h1>
    <ul>
    {% for post in posts %}
        <li>
            <strong>{{ post.title }}</strong>
            - 作者: {{ post.author }}
            {% if post.published %}
                <span style="color:green">已发布</span>
            {% else %}
                <span style="color:gray">草稿</span>
            {% endif %}
        </li>
    {% endfor %}
    </ul>
    <p>共 {{ posts | length }} 篇</p>
</body>
</html>
```

`app.py`：

```python
from flask import Flask, render_template

app = Flask(__name__)

@app.route("/posts")
def posts():
    posts_data = [
        {"title": "学 Flask", "author": "Alice", "published": True},
        {"title": "学 Redis", "author": "Bob", "published": False},
        {"title": "学 SQLAlchemy", "author": "Carol", "published": True},
    ]
    return render_template("posts.html", posts=posts_data)

if __name__ == "__main__":
    app.run(debug=True)
```

### 6.6 常见坑

> ⚠️ **坑1：模板文件找不到**
> **原因**：模板没放 `templates/` 目录，或目录名拼错。
> **正确做法**：Flask 默认在 `app.root_path/templates/` 找；可用 `app = Flask(__name__, template_folder="views")` 自定义。

> ⚠️ **坑2：XSS 漏洞**
> **原因**：用户输入直接渲染到 HTML，`<script>alert(1)</script>` 会被执行。
> **正确做法**：Jinja2 默认自动转义（autoescape），别用 `{{ name | safe }}` 关闭转义，除非确认数据可信。

---

## 七、完整示例：迷你博客

把路由、请求、模板串起来：

```python
# 文件: mini_blog.py
from flask import Flask, render_template_string, request, redirect, url_for

app = Flask(__name__)

# 内存存储（演示用，实际用数据库）
POSTS = []
NEXT_ID = 1

# 模板（为了单文件演示，用 render_template_string；实际项目用独立 .html 文件）
LIST_TPL = """
<!DOCTYPE html>
<html><body>
<h1>迷你博客</h1>
<a href="{{ url_for('new_post') }}">写新文章</a>
<ul>
{% for p in posts %}
    <li><strong>{{ p.title }}</strong> - {{ p.content }}
        <a href="{{ url_for('delete_post', post_id=p.id) }}">删除</a></li>
{% endfor %}
</ul>
</body></html>
"""

FORM_TPL = """
<!DOCTYPE html>
<html><body>
<h1>写新文章</h1>
<form method="POST" action="{{ url_for('new_post') }}">
    <input name="title" placeholder="标题"><br>
    <textarea name="content" placeholder="内容"></textarea><br>
    <button type="submit">发布</button>
</form>
</body></html>
"""

@app.route("/")
def list_posts():
    return render_template_string(LIST_TPL, posts=POSTS)

@app.route("/new", methods=["GET", "POST"])
def new_post():
    if request.method == "POST":
        global NEXT_ID
        POSTS.append({
            "id": NEXT_ID,
            "title": request.form.get("title"),
            "content": request.form.get("content"),
        })
        NEXT_ID += 1
        return redirect(url_for("list_posts"))
    return render_template_string(FORM_TPL)

@app.route("/delete/<int:post_id>")
def delete_post(post_id):
    global POSTS
    POSTS = [p for p in POSTS if p["id"] != post_id]
    return redirect(url_for("list_posts"))

if __name__ == "__main__":
    app.run(debug=True)
```

运行后访问 `http://127.0.0.1:5000/`，可以发文章、删文章。

---

## 八、进阶：蓝图、钩子、配置

### 8.1 Blueprint（蓝图）：模块化

项目一大，全写一个 `app.py` 会爆炸。Blueprint 把相关路由分组：

```python
# user_bp.py
from flask import Blueprint

user_bp = Blueprint("user", __name__, url_prefix="/user")

@user_bp.route("/<name>")
def profile(name):
    return f"用户: {name}"

# app.py
from flask import Flask
from user_bp import user_bp

app = Flask(__name__)
app.register_blueprint(user_bp)        # 注册蓝图
```

访问 `/user/alice` 即可。大型项目按功能拆蓝图：`user_bp`、`order_bp`、`api_bp`。

### 8.2 请求钩子

4 个钩子，覆盖请求生命周期：

```python
@app.before_request          # 每个请求前执行
def check_auth():
    if request.path.startswith("/admin"):
        if not is_logged_in():
            return "未登录", 401

@app.after_request           # 每个请求后执行（必须返回 response）
def add_header(resp):
    resp.headers["X-Powered-By"] = "Flask"
    return resp

@app.teardown_request        # 请求结束（即使出错）
def cleanup(exc):
    # 关闭数据库连接等
    pass

@app.before_first_request    # 第一个请求前（仅一次）—— Flask 2.3 已移除，改用 init_app
def init():
    pass
```

> 📖 **知识扩展**：`before_first_request` 在 Flask 2.3 被移除（过时），现代写法用 `with app.app_context(): init()` 在启动时初始化。

### 8.3 配置管理

```python
app.config["DEBUG"] = True
app.config["SECRET_KEY"] = "your-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///test.db"

# 或从文件加载
app.config.from_pyfile("config.py")
# 或从环境变量
app.config.from_envvar("APP_CONFIG")
```

### 8.4 错误处理

```python
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404

@app.errorhandler(500)
def server_error(e):
    return "服务器内部错误", 500
```

---

## 九、进阶：与数据库集成

Flask 不绑 ORM，最常配 SQLAlchemy。用 Flask-SQLAlchemy 扩展更省事：

```bash
pip install flask-sqlalchemy
```

```python
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///test.db"
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))

with app.app_context():
    db.create_all()

@app.route("/users")
def users():
    all_users = User.query.all()
    return {"users": [{"id": u.id, "name": u.name} for u in all_users]}
```

> 💡 **要点**：Flask-SQLAlchemy 自动管理 Session 生命周期（请求结束自动 close），比裸用 SQLAlchemy 省心。详细的 SQLAlchemy 请看 `python_sqlalchemy.md`。

---

## 十、进阶：异步与 ASGI

Flask 2.0+ 支持异步视图：

```python
import asyncio

@app.route("/async")
async def async_view():
    await asyncio.sleep(1)       # 模拟异步 IO
    return "异步响应"
```

但 Flask 生态仍以同步为主，性能不如 FastAPI。**高并发 API 场景仍推荐 FastAPI**。Flask 的异步主要用于在同步代码里调用异步库（如 `httpx.AsyncClient`）。

> 📖 **知识扩展**：Flask 用 ASGI 服务器（如 Hypercorn）跑可获部分异步收益，但与原生 ASGI 框架（FastAPI/Starlette）仍有差距。生产选型看团队技术栈。

---

## 十一、进阶：上下文机制详解

Flask 有两个"魔法对象"——`request` 和 `g`，它们看起来是全局的，但每个请求看到的值不同。这背后的机制叫**上下文（Context）**，是 Flask 最容易让新手困惑、也最容易踩坑的地方。

### 11.1 两种上下文

| 上下文 | 作用域 | 包含对象 | 何时创建 |
|--------|--------|----------|----------|
| 请求上下文（Request Context） | 单个请求 | `request`、`session` | 请求进来时 |
| 应用上下文（App Context） | 单个请求（通常） | `g`、`current_app` | 请求进来时 |

### 11.2 g 对象：请求内的"临时口袋"

`g` 是一个全局命名空间，**同一个请求内**可往里塞东西，请求结束自动清空。常用于缓存数据库连接、当前用户：

```python
from flask import g

def get_db():
    if "db" not in g:
        g.db = create_connection()
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()

@app.route("/")
def index():
    db = get_db()
    # 同一请求内多次调用 get_db() 只会建一次连接
    return "ok"
```

### 11.3 常见坑

> ⚠️ **坑1：在请求外用 request/g**
> **原因**：在普通 Python 脚本或后台任务里 `from flask import request; request.args`，报 `RuntimeError: Working outside of request context`。
> **正确做法**：后台任务不依赖 request；测试时手动推上下文：
> ```python
> with app.test_request_context("/?q=hello"):
>     print(request.args.get("q"))  # hello
> ```

> ⚠️ **坑2：用全局变量存当前用户**
> **原因**：新手用模块级 `current_user = None` 存登录用户，多请求并发会串号。
> **正确做法**：存到 `g.current_user` 或用 `flask-login` 的 `current_user` 代理对象（线程隔离）。

---

## 十二、进阶：测试与调试

### 12.1 用 test_client 测接口

Flask 内置测试客户端，不用真启服务器：

```python
# test_app.py
import pytest
from app import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_hello(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Hello" in resp.data

def test_create_article(client):
    resp = client.post("/api/articles",
                       json={"title": "测试文章"},
                       headers={"Authorization": "Bearer xxx"})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["code"] == 0
```

> 💡 **要点**：测试要覆盖成功路径 + 边界值 + 错误路径。如登录接口至少测：正确密码、错误密码、不存在的用户、缺字段。

### 12.2 调试模式技巧

`debug=True` 时，出错页面会显示交互式 Python shell（Werkzeug Debugger），可在浏览器里执行任意代码查变量。学习时极有用，生产必须关。

常用调试技巧：

```python
# 1. 打印请求信息
@app.before_request
def log_request():
    print(f"{request.method} {request.url} args={request.args.to_dict()}")

# 2. 用 pdb 断点
@app.route("/debug")
def debug():
    import pdb; pdb.set_trace()    # 运行到这里暂停，进终端调试
    return "ok"

# 3. 用 flask shell 进入应用上下文
# flask shell
# >>> User.query.all()   # 直接操作
```

---

## 十三、进阶：部署与生产实践

### 13.1 生产部署架构

开发用 `app.run()`，生产典型架构：

```
浏览器
   ↓
Nginx（反向代理，处理 HTTPS、静态文件、负载均衡）
   ↓
Gunicorn / uWSGI（WSGI 服务器，多 worker 进程）
   ↓
Flask App（你的业务代码）
   ↓
MySQL / Redis（数据存储）
```

### 13.2 Gunicorn 启动参数

```bash
# -w 4: 4 个 worker 进程（建议 CPU 核数 * 2 + 1）
# -b: 监听地址
# --timeout: 请求超时秒数
# --access-logfile: 访问日志
gunicorn -w 4 -b 0.0.0.0:8000 --timeout 60 --access-logfile - app:app
```

### 13.3 生产配置清单

| 项 | 开发 | 生产 |
|----|------|------|
| `DEBUG` | True | False（务必） |
| `SECRET_KEY` | 任意 | 32+ 字符随机串，从环境变量读 |
| `SESSION_COOKIE_SECURE` | False | True（仅 HTTPS 传 Cookie） |
| `SESSION_COOKIE_HTTPONLY` | True | True（JS 读不到 Cookie） |
| `PERMANENT_SESSION_LIFETIME` | 31 天 | 按业务调整 |
| 日志 | print | 写文件 + 日志服务 |
| 错误处理 | 显示堆栈 | 捕获 + 发邮件/告警 |

### 13.4 常见坑

> ⚠️ **坑1：静态文件用 Flask 服务**
> **原因**：`app.static_folder` 让 Flask 处理 JS/CSS/图片，每个请求都占 worker，性能差。
> **正确做法**：Nginx 直接服务静态文件，或用 CDN；Flask 只处理动态接口。

> ⚠️ **坑2：日志用 print**
> **原因**：Gunicorn 多 worker 下 print 输出混乱，且不写文件。
> **正确做法**：用 `app.logger` 或标准 `logging`，配置文件 handler 与轮转。

---

## 十四、进阶：会话、Cookie 与文件上传

### 14.1 Cookie 与 Session

HTTP 无状态，要让服务器"记住"用户，靠 Cookie（客户端存储）和 Session（服务端存储）配合：

- **Cookie**：浏览器存的小字符串，每次请求自动带上
- **Session**：服务端存的数据，用 Cookie 里的 session_id 标识

Flask 内置 Session，用 `SECRET_KEY` 签名后存 Cookie（默认不加密，只防篡改）：

```python
from flask import session

app.config["SECRET_KEY"] = "change-me"

@app.route("/login", methods=["POST"])
def login():
    user = authenticate(request.form)
    if user:
        session["user_id"] = user["id"]     # 写 session
        session["name"] = user["name"]
        return "登录成功"
    return "登录失败", 401

@app.route("/profile")
def profile():
    if "user_id" not in session:            # 读 session
        return "未登录", 401
    return f"你好, {session['name']}"

@app.route("/logout")
def logout():
    session.clear()                          # 清 session
    return "已退出"
```

> ⚠️ **坑：session 当数据库用**
> **原因**：把大对象（购物车明细、文章列表）塞 session，Cookie 体积超限（4KB）被截断。
> **正确做法**：session 只存用户 ID 等少量标识，业务数据存数据库或 Redis。

### 14.2 文件上传

```python
import os
from werkzeug.utils import secure_filename

app.config["UPLOAD_FOLDER"] = "./uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("avatar")
    if not file or file.filename == "":
        return "未选择文件", 400

    # secure_filename 防路径穿越攻击（如 ../../etc/passwd）
    filename = secure_filename(file.filename)
    # 限制扩展名
    if not filename.lower().endswith((".jpg", ".png", ".gif")):
        return "仅支持 jpg/png/gif", 400

    file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    return "上传成功", 201
```

> ⚠️ **坑：用原文件名保存**
> **原因**：用户上传 `../../../etc/passwd`，可能覆盖系统文件。
> **正确做法**：`secure_filename` 清洗文件名；或直接用 UUID 重命名；限制扩展名白名单。

---

## 十五、进阶：常见扩展生态

Flask 核心"小而美"，复杂功能靠扩展（Extension）。下面列出生产项目最常用的扩展，按用途分组：

| 用途 | 扩展 | 说明 |
|------|------|------|
| 数据库 ORM | Flask-SQLAlchemy | SQLAlchemy 封装，自动管理 Session |
| 数据库迁移 | Flask-Migrate | Alembic 封装，命令行迁移 |
| 登录认证 | Flask-Login | 会话登录、remember me、current_user |
| 表单处理 | Flask-WTF | WTForms 封装，CSRF 防护 |
| REST API | Flask-RESTX | 路由类化、自动 Swagger 文档 |
| 限流 | Flask-Limiter | 按 IP/用户限流 |
| 跨域 | Flask-CORS | CORS 配置 |
| 缓存 | Flask-Caching | Redis/Memcached 缓存装饰器 |
| 邮件 | Flask-Mail | SMTP 发信 |
| 任务队列 | Flask-Celery / Celery | 异步任务、定时任务 |
| Admin 后台 | Flask-Admin | 自动生成 CRUD 后台 |
| REST 认证 | Flask-JWT-Extended | JWT 完整方案 |

典型项目结构（大型应用）：

```
myapp/
├── app/
│   ├── __init__.py        # create_app 工厂
│   ├── extensions.py      # db = SQLAlchemy() 等扩展实例
│   ├── models/            # 数据模型
│   ├── auth/              # 蓝图: 登录注册
│   │   ├── __init__.py
│   │   ├── views.py
│   │   └── forms.py
│   ├── article/           # 蓝图: 文章
│   │   ├── __init__.py
│   │   ├── views.py
│   │   └── models.py
│   ├── templates/         # Jinja2 模板
│   └── static/            # 静态资源
├── migrations/            # 数据库迁移
├── tests/                 # 测试
├── config.py              # 配置
└── run.py                 # 入口
```

> 💡 **工厂模式**：生产项目用 `create_app()` 函数返回 app，便于按环境（dev/test/prod）加载不同配置、注册不同扩展。

```python
# app/__init__.py
from flask import Flask
from .extensions import db, login_manager

def create_app(config_name="dev"):
    app = Flask(__name__)
    app.config.from_object(f"config.{config_name}")

    db.init_app(app)
    login_manager.init_app(app)

    from .auth import auth_bp
    from .article import article_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(article_bp, url_prefix="/articles")
    return app
```

这种结构是大中型 Flask 项目的标准布局，学完基础后过渡到工厂模式是必经之路。

---

## ✅ 你已经学会了什么

学完本文件，你应该能：

- [ ] 理解 Web 框架的作用：监听、路由、请求、响应、钩子
- [ ] 知道 Flask / Django / FastAPI 的差异并能选型
- [ ] 会用 `@app.route` 定义路由，掌握动态路由与类型转换
- [ ] 理解 HTTP 方法语义与幂等性
- [ ] 会用 `url_for` 反向生成 URL
- [ ] 会从 `request` 取 Query / Form / JSON / Header / Cookie / 文件
- [ ] 会用 `jsonify` / `Response` 控制响应内容、状态码、Header
- [ ] 会用 Jinja2 渲染模板，掌握变量、过滤器、控制结构、继承
- [ ] 知道 XSS 风险与自动转义机制
- [ ] 会用 Blueprint 模块化大型项目
- [ ] 会用 4 种请求钩子做鉴权、日志、清理
- [ ] 会用 Flask-SQLAlchemy 集成数据库
- [ ] 了解 WSGI/ASGI 区别与 Flask 异步现状

---

## 📚 延伸阅读

- **官方文档**：Flask 官方 Tutorial（必读，做一个完整博客）
- **Flask-SQLAlchemy**：Flask 下 SQLAlchemy 封装
- **Flask-Login**：用户登录与会话管理
- **Flask-WTF**：表单处理 + CSRF 防护
- **Flask-RESTful** / **Flask-RESTX**：构建 RESTful API 的扩展
- **Jinja2 官方文档**：模板进阶（过滤器、测试器、扩展）
- **FastAPI 官方文档**：学完 Flask 后迁移最快，类型驱动 API
- **Django 官方文档**：对比学习全栈框架
- **Werkzeug**：Flask 底层 WSGI 工具库，调试与工具函数来源
