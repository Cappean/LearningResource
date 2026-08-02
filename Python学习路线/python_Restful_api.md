# RESTful API 设计与实践（RESTful API Design & Practice）

> 📌 **适用版本**：Python 3.10+ / Flask 3.0+
> 📖 **前置要求**：掌握 Python 基础、HTTP 协议常识、JSON 数据格式；建议先看 python_basic.md、python_error_handling.md、python_requests_crawler.md

---

## 〇、开篇：为什么需要 RESTful API？

设想你开发了一款手机 App，需要从服务器获取用户信息、提交订单、查询物流。手机和服务器是两台不同的机器，它们之间怎么通信？答案是：通过 HTTP 协议互相发送请求和响应。而 REST（Representational State Transfer，表述性状态转移）就是一套"如何用 HTTP 协议设计 Web API"的架构风格（Architectural Style），由 Roy Fielding 在 2000 年的博士论文中提出。

RESTful API 的核心思想是：**把一切数据抽象为"资源"（Resource），用 HTTP 动词（GET/POST/PUT/DELETE）对资源进行操作，用 URL 标识资源位置，用 HTTP 状态码表达操作结果**。这套约定让前后端分离、微服务通信、第三方集成都有统一规范，是当今 Web API 的事实标准。

### ⚠️ 法律与道德提示（API 设计者必读）

作为 API 设计者和开发者，你肩负安全责任：

1. **必须使用 HTTPS**：HTTP 明文传输，密码、Token 等敏感数据可被中间人窃听。生产环境强制 HTTPS（TLS 加密）
2. **防 SQL 注入**：用户输入永远不可信，必须用参数化查询，禁止字符串拼接 SQL
3. **防 XSS 与 CSRF**：对输出做转义，敏感操作加 CSRF Token
4. **限流防滥用**：对公开 API 必须限流（如每分钟 100 次），防止恶意刷接口或 DoS 攻击
5. **敏感数据脱敏**：日志中不要记录密码、Token、身份证号等敏感字段
6. **遵守数据保护法**：处理用户数据需遵守《个人信息保护法》《GDPR》等，最小化收集、明示授权
7. **接口鉴权不省略**：任何涉及用户数据的接口必须验证身份，不要"信任前端传来的 userId"

本文件用 Flask 演示最小 API 服务，Flask 自带开发服务器仅用于学习，**生产环境必须用 Gunicorn/uWSGI + Nginx**，且务必配置 HTTPS。

### 横向对比：REST vs GraphQL vs gRPC

| 维度 | REST | GraphQL | gRPC |
|------|------|---------|------|
| 风格 | 资源 + HTTP 动词 | 查询语言 + 类型系统 | RPC + Protobuf |
| 数据格式 | JSON（主流） | JSON | Protobuf（二进制） |
| 传输协议 | HTTP/1.1 或 HTTP/2 | HTTP | HTTP/2 |
| 端点数量 | 多个（每资源一个） | 单个（/graphql） | 多个（每方法一个） |
| 数据获取 | 服务端定义返回字段 | 客户端按需查询字段 | 服务端定义返回字段 |
| 过度获取 | 常见（返回多余字段） | 无（精确查询） | 无 |
| 欠获取 | 常见（需多次请求） | 无（一次查关联） | 一般 |
| 浏览器支持 | 原生 | 原生 | 需 gRPC-Web 转换 |
| 学习成本 | 低 | 中 | 高 |
| 性能 | 中 | 中 | 高（二进制+HTTP/2） |
| 流式传输 | 不原生支持 | 不支持 | 原生支持 |
| 适合场景 | 公开 API、移动端、第三方集成 | 复杂前端、多端数据聚合 | 微服务内部高性能通信 |
| 生态成熟度 | 极成熟 | 成熟 | 成熟 |
| 缓存 | HTTP 缓存原生支持 | 需自定义 | 需自定义 |
| 文档 | OpenAPI/Swagger | GraphQL Schema 自动生成 | Protobuf 自动生成 |

**选型指南**：
- 对外公开 API、第三方集成、移动端后端 → REST（最通用、生态最丰富）
- 前端数据聚合复杂、避免多次请求 → GraphQL（如 Facebook、GitHub v4 API）
- 微服务内部高性能通信、低延迟 → gRPC（如 Google 内部、Kubernetes 组件间）
- 需要流式数据（视频、实时日志）→ gRPC（双向流）
- 团队不熟悉新技术、快速上线 → REST（门槛最低）
- 已有 REST 想优化特定场景 → 可并存，REST 对外 + gRPC 对内

实际项目中三者常并存：对外用 REST，微服务内部用 gRPC，复杂前端用 GraphQL 网关聚合。

---

## 一、RESTful API 基础认知

### 1.1 为什么需要它

如果每个公司都按自己喜好设计 API（比如有的用 `/getUserInfo`，有的用 `/user/get`，有的用 `/api/v1/user`），前端和第三方集成会崩溃——每接一个 API 都要重学规则。REST 提供了一套约定：资源用名词复数、操作用 HTTP 动词、URL 表达资源位置、无状态。遵循 REST 约定，任何开发者看到你的 API 就能猜出怎么用，大幅降低沟通和集成成本。

### 1.2 怎么用

**REST 六大约束**（核心是前四个）：
1. **客户端-服务器分离**（Client-Server）：前端和后端独立演进
2. **无状态**（Stateless）：每个请求必须包含所有信息，服务器不保存会话状态
3. **可缓存**（Cacheable）：响应明确标记是否可缓存
4. **统一接口**（Uniform Interface）：资源 URI + HTTP 动词 + 自描述消息
5. 分层系统：客户端不知道是否经过代理
6. 按需代码（可选）：服务端可下发可执行代码

**HTTP 动词语义**：
- `GET /users`：获取用户列表（安全、幂等）
- `GET /users/123`：获取单个用户（安全、幂等）
- `POST /users`：创建用户（非幂等）
- `PUT /users/123`：完整更新用户（幂等）
- `PATCH /users/123`：部分更新用户（理论上幂等）
- `DELETE /users/123`：删除用户（幂等）

**资源 URI 设计原则**：
- 用名词复数：`/users` 不是 `/user` 或 `/getUsers`
- 层级表达从属：`/users/123/orders` 表示用户 123 的订单
- 用 HTTP 动词区分操作，不在 URL 里写动词：`/users/123` + DELETE，而不是 `/deleteUser/123`

### 1.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)  # 创建 Flask 应用

# 模拟数据库（内存列表）
users = [
    {'id': 1, 'name': 'Alice', 'age': 25},
    {'id': 2, 'name': 'Bob', 'age': 30},
]

# 1. GET /users：获取所有用户
@app.route('/users', methods=['GET'])  # 路由 /users，仅允许 GET
def get_users():
    return jsonify(users)  # 返回 JSON 格式的用户列表
# 访问 GET /users → 返回：[{"id":1,"name":"Alice","age":25},{"id":2,"name":"Bob","age":30}]

# 2. GET /users/<id>：获取单个用户
@app.route('/users/<int:user_id>', methods=['GET'])  # <int:user_id> 是动态参数
def get_user(user_id):
    user = next((u for u in users if u['id'] == user_id), None)  # 查找用户
    if user is None:
        return jsonify({'error': 'User not found'}), 404  # 不存在返回 404
    return jsonify(user)  # 返回单个用户 JSON
# 访问 GET /users/1 → 返回：{"id":1,"name":"Alice","age":25}
# 访问 GET /users/999 → 返回：{"error":"User not found"} 状态码 404

# 3. POST /users：创建用户
@app.route('/users', methods=['POST'])
def create_user():
    data = request.get_json()  # 解析请求体 JSON
    if not data or 'name' not in data:
        return jsonify({'error': 'name is required'}), 400  # 参数错误返回 400
    new_user = {
        'id': len(users) + 1,  # 自增 ID
        'name': data['name'],
        'age': data.get('age', 0)  # age 可选，默认 0
    }
    users.append(new_user)  # 加入"数据库"
    return jsonify(new_user), 201  # 201 表示创建成功
# 访问 POST /users，body: {"name":"Charlie","age":28}
# → 返回：{"id":3,"name":"Charlie","age":28} 状态码 201

# 4. PUT /users/<id>：完整更新用户
@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    data = request.get_json()  # 获取请求数据
    user = next((u for u in users if u['id'] == user_id), None)
    if user is None:
        return jsonify({'error': 'User not found'}), 404
    user['name'] = data.get('name', user['name'])  # 更新字段
    user['age'] = data.get('age', user['age'])
    return jsonify(user)  # 返回更新后的用户
# 访问 PUT /users/1，body: {"name":"Alice Updated","age":26}
# → 返回：{"id":1,"name":"Alice Updated","age":26}

# 5. DELETE /users/<id>：删除用户
@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    global users
    users = [u for u in users if u['id'] != user_id]  # 过滤掉目标用户
    return '', 204  # 204 表示成功无内容返回
# 访问 DELETE /users/2 → 返回空 body，状态码 204

if __name__ == '__main__':
    app.run(debug=True, port=5000)  # 启动开发服务器，端口 5000
```

**预期行为**：启动后访问 `http://127.0.0.1:5000/users` 得到用户列表；用 Postman 或 curl 测试各动词。

### 1.4 ⚠️ 常见坑

- **坑 1：URL 里写动词** — `/getUser/123`、`/deleteUser/123` 不符合 REST。正确做法：用 `/users/123` + GET/DELETE 动词区分。
- **坑 2：用单数命名资源** — `/user/123` 应为 `/users/123`（复数）。正确做法：统一用复数名词，集合和单个都用 `/users`、`/users/<id>`。
- **坑 3：把 GET 用于修改操作** — `GET /users/delete/123` 能跑但违反语义，且 GET 应可缓存、无副作用。正确做法：删除用 DELETE。
- **坑 4：把状态存在服务器内存** — 违反无状态约束。正确做法：每个请求自带认证 Token，服务器不保存会话。

### 1.5 进阶说明

- HATEOAS（Hypermedia As The Engine Of Application State）：响应中包含相关资源链接，让客户端无需硬编码 URL
- REST 成熟度模型（Richardson Maturity Model）：Level 0（HTTP）、Level 1（资源）、Level 2（动词）、Level 3（HATEOAS）
- 资源可嵌套但不超过 2 层：`/users/123/orders/456` 可以，`/users/123/orders/456/items/789/comments/...` 太深

---

## 二、HTTP 状态码体系

### 2.1 为什么需要它

API 返回数据的同时，必须告诉客户端"操作结果如何"：成功了？还是参数错误？还是没权限？还是服务器挂了？如果把所有错误都返回 200 然后在 body 里写 `{"success": false}`，客户端每次都要解析 body 才知道结果，无法用 HTTP 标准机制处理。HTTP 状态码（Status Code）是协议层面的统一约定，让客户端一眼判断结果类别，是 RESTful API 的核心规范。

### 2.2 怎么用

**五大类**（首位数字表示类别）：
- **1xx 信息**：很少用，如 100 Continue
- **2xx 成功**：200 OK、201 Created、204 No Content
- **3xx 重定向**：301 永久跳转、302 临时跳转、304 Not Modified（缓存）
- **4xx 客户端错误**：400 Bad Request、401 Unauthorized、403 Forbidden、404 Not Found、409 Conflict、422 Unprocessable Entity、429 Too Many Requests
- **5xx 服务器错误**：500 Internal Server Error、502 Bad Gateway、503 Service Unavailable

**API 常用状态码**：
- `200 OK`：GET/PUT 成功
- `201 Created`：POST 创建成功
- `204 No Content`：DELETE 成功（无返回体）
- `400 Bad Request`：参数错误、格式错误
- `401 Unauthorized`：未认证（没登录或 Token 无效）
- `403 Forbidden`：已认证但无权限
- `404 Not Found`：资源不存在
- `409 Conflict`：冲突（如重复创建）
- `422 Unprocessable Entity`：格式对但语义错（如字段值非法）
- `429 Too Many Requests`：限流
- `500 Internal Server Error`：服务器内部错误

### 2.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)
products = [{'id': 1, 'name': 'Widget', 'stock': 10}]

# 1. 200 OK：正常获取
@app.route('/products/<int:pid>', methods=['GET'])
def get_product(pid):
    product = next((p for p in products if p['id'] == pid), None)
    if product is None:
        return jsonify({'error': 'Product not found'}), 404  # 404 资源不存在
    return jsonify(product), 200  # 200 成功（可省略，Flask 默认 200）
# GET /products/1 → 200 {"id":1,"name":"Widget","stock":10}
# GET /products/999 → 404 {"error":"Product not found"}

# 2. 201 Created：创建成功
@app.route('/products', methods=['POST'])
def create_product():
    data = request.get_json()
    if not data or 'name' not in data:
        return jsonify({'error': 'name is required'}), 400  # 400 参数错误
    # 检查是否已存在（同名冲突）
    if any(p['name'] == data['name'] for p in products):
        return jsonify({'error': 'Product already exists'}), 409  # 409 冲突
    new_product = {'id': len(products) + 1, 'name': data['name'], 'stock': 0}
    products.append(new_product)
    return jsonify(new_product), 201  # 201 创建成功
# POST /products {"name":"Gadget"} → 201 {"id":2,"name":"Gadget","stock":0}
# POST /products {"name":"Widget"} → 409 {"error":"Product already exists"}
# POST /products {} → 400 {"error":"name is required"}

# 3. 204 No Content：删除成功
@app.route('/products/<int:pid>', methods=['DELETE'])
def delete_product(pid):
    global products
    before = len(products)
    products = [p for p in products if p['id'] != pid]
    if len(products) == before:
        return jsonify({'error': 'Not found'}), 404  # 不存在返回 404
    return '', 204  # 204 成功无内容
# DELETE /products/1 → 204 空响应
# DELETE /products/999 → 404 {"error":"Not found"}

# 4. 401 vs 403：认证与授权
@app.route('/admin', methods=['GET'])
def admin_panel():
    token = request.headers.get('Authorization')  # 从请求头取 Token
    if not token:
        return jsonify({'error': 'Authentication required'}), 401  # 401 未认证
    if token != 'Bearer admin-secret':  # 模拟权限检查
        return jsonify({'error': 'Insufficient permissions'}), 403  # 403 无权限
    return jsonify({'message': 'Welcome admin'}), 200
# GET /admin（无 Token）→ 401 {"error":"Authentication required"}
# GET /admin Authorization: Bearer wrong → 403 {"error":"Insufficient permissions"}
# GET /admin Authorization: Bearer admin-secret → 200 {"message":"Welcome admin"}

# 5. 500：服务器错误（模拟）
@app.route('/error', methods=['GET'])
def trigger_error():
    raise ValueError('Something went wrong')  # 故意抛异常
# Flask 默认捕获异常返回 500
# GET /error → 500 Internal Server Error

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：各端点返回对应状态码，可用 curl 或 Postman 验证。

### 2.4 ⚠️ 常见坑

- **坑 1：所有响应都返回 200，错误信息放 body** — 违反 HTTP 语义，客户端无法用状态码判断。正确做法：错误必须返回对应 4xx/5xx 状态码。
- **坑 2：混淆 401 和 403** — 401 是"你是谁？"（未认证），403 是"我知道你是谁，但你没权限"。正确做法：没 Token 或 Token 无效返回 401；Token 有效但权限不足返回 403。
- **坑 3：用 404 替代 401/403** — 出于"不暴露资源存在性"的安全考虑，部分敏感资源在无权限时返回 404 而非 403。这可以作为安全策略，但常规 API 应明确返回 401/403。
- **坑 4：500 错误暴露堆栈给客户端** — 生产环境不能把异常堆栈返回给前端，有安全风险。正确做法：全局异常处理器返回通用错误信息，堆栈只记日志。

### 2.5 进阶说明

- `422 Unprocessable Entity`：常用于"格式正确但语义错误"，如 age 为负数
- `429 Too Many Requests`：限流时返回，配合 `Retry-After` 头告知重试时间
- `451 Unavailable For Legal Reasons`：因法律原因不可用（如内容审查）
- 自定义业务错误码：在 body 中用 `error_code` 字段表达业务错误，HTTP 状态码表达协议层结果

---

## 三、请求与响应格式

### 3.1 为什么需要它

API 客户端和服务端必须就"数据用什么格式编码"达成一致，否则无法解析。JSON（JavaScript Object Notation）因轻量、可读、跨语言，已成为 RESTful API 的事实标准数据格式。但仅用 JSON 还不够——必须通过 `Content-Type` 和 `Accept` 等 HTTP 头明确声明格式，让中间件、缓存、客户端正确处理。理解这些头的语义是 API 调试的基础。

### 3.2 怎么用

**关键 HTTP 头**：
- `Content-Type: application/json`：请求体或响应体的数据格式
- `Accept: application/json`：客户端期望的响应格式
- `Authorization: Bearer <token>`：认证凭证
- `User-Agent`：客户端标识

**JSON 数据约定**：
- 用双引号（不是单引号）
- 字段名用 snake_case（Python 风格）或 camelCase（JS 风格），团队统一
- 时间用 ISO 8601 字符串：`"2026-07-02T10:30:00Z"`
- 布尔值用 `true`/`false`（小写）
- 空值用 `null`

### 3.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)

# 1. 响应 JSON（Flask 的 jsonify 自动设 Content-Type）
@app.route('/api/data', methods=['GET'])
def get_data():
    data = {
        'id': 1,
        'name': 'Alice',
        'is_active': True,  # Python True → JSON true
        'balance': None,  # Python None → JSON null
        'created_at': '2026-07-02T10:30:00Z'  # ISO 8601 时间
    }
    return jsonify(data)  # jsonify 自动转为 JSON 并设 Content-Type: application/json
# 响应头：Content-Type: application/json
# 响应体：{"id":1,"name":"Alice","is_active":true,"balance":null,"created_at":"2026-07-02T10:30:00Z"}

# 2. 检查请求的 Content-Type
@app.route('/api/submit', methods=['POST'])
def submit():
    # 检查 Content-Type 是否为 JSON
    if not request.is_json:  # 判断是否是 JSON 请求
        return jsonify({'error': 'Content-Type must be application/json'}), 415
    data = request.get_json()  # 解析 JSON 请求体
    return jsonify({'received': data, 'echo_name': data.get('name')})
# 正确请求：POST /api/submit，Header: Content-Type: application/json，Body: {"name":"Bob"}
# → 200 {"received":{"name":"Bob"},"echo_name":"Bob"}
# 错误请求：POST /api/submit，Header: Content-Type: text/plain
# → 415 Unsupported Media Type

# 3. 客户端调用示例（用 requests 演示）
import requests
# 假设 Flask 已启动在 5000 端口
# resp = requests.post(
#     'http://127.0.0.1:5000/api/submit',
#     json={'name': 'Charlie'},  # json= 参数自动设 Content-Type 并序列化
#     headers={'Accept': 'application/json'}  # 期望 JSON 响应
# )
# print(resp.status_code)  # 200
# print(resp.json())  # {'received': {'name': 'Charlie'}, 'echo_name': 'Charlie'}

# 4. 统一响应格式封装
def api_response(data=None, message='success', code=0, status=200):
    """统一响应格式：{code, message, data}"""
    return jsonify({
        'code': code,  # 业务码，0 表示成功
        'message': message,  # 提示信息
        'data': data  # 实际数据
    }), status

@app.route('/api/unified', methods=['GET'])
def unified_example():
    return api_response(data={'items': [1, 2, 3]}, message='查询成功')
# 响应：{"code":0,"message":"查询成功","data":{"items":[1,2,3]}}

# 5. 错误响应统一格式
def api_error(message, code, status):
    """统一错误格式"""
    return jsonify({
        'code': code,  # 业务错误码
        'message': message,
        'data': None
    }), status

@app.route('/api/error-demo', methods=['GET'])
def error_demo():
    return api_error('参数非法', 4001, 400)
# 响应：{"code":4001,"message":"参数非法","data":null} 状态码 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：各端点返回标准 JSON，统一格式封装让前端处理一致。

### 3.4 ⚠️ 常见坑

- **坑 1：返回 Python 字符串而非 jsonify** — `return str(data)` 的 Content-Type 是 `text/html`，前端按 JSON 解析失败。正确做法：用 `jsonify(data)` 或 `Response(json.dumps(data), content_type='application/json')`。
- **坑 2：JSON 字段名风格不统一** — 后端 Python 用 `snake_case`，前端 JS 习惯 `camelCase`，混用易错。正确做法：团队统一，或在序列化层转换。
- **坑 3：时间用时间戳数字而非 ISO 字符串** — `1640000000` 不直观且时区易错。正确做法：用 ISO 8601 字符串 `"2026-07-02T10:30:00Z"`，带时区。
- **坑 4：把 datetime 对象直接 jsonify 报错** — Flask 的 jsonify 不能直接序列化 datetime。正确做法：用 `datetime.isoformat()` 转字符串，或自定义 JSONEncoder。

### 3.5 进阶说明

- `Content-Type: application/json; charset=utf-8`：显式声明编码
- `application/vnd.api+json`：JSON:API 规范的 MIME 类型
- `application/ld+json`：JSON-LD（Linked Data，语义 Web）
- 分页响应格式：`{"data": [...], "pagination": {"page": 1, "total": 100}}`

---

## 四、URL 设计规范

### 4.1 为什么需要 it

资源定位是 REST 的核心。好的 URL 让人一看就懂：`/users/123/orders` 显然是"用户 123 的订单"。差的 URL 让人摸不着头脑：`/api?type=user&action=list_orders&uid=123`。URL 设计规范解决"如何用 URL 清晰表达资源层级、筛选、排序、分页"的问题，是 API 易用性的基础。

### 4.2 怎么用

**资源命名**：
- 用名词复数：`/users`、`/orders`、`/products`
- 用连字符分词：`/order-items` 而非 `/orderItems` 或 `/order_items`
- 层级表达从属：`/users/123/orders`（用户 123 的订单）

**查询参数**（Query Parameters）：
- 分页：`?page=1&per_page=20` 或 `?offset=0&limit=20`
- 过滤：`?status=active&role=admin`
- 排序：`?sort=created_at` 或 `?sort=-created_at`（减号表示降序）
- 字段筛选：`?fields=id,name,email`（只返回指定字段）
- 搜索：`?q=keyword`

**版本控制**（见第六节）：`/v1/users`、`/v2/users`

### 4.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)
orders = [
    {'id': 1, 'user_id': 1, 'amount': 100, 'status': 'paid', 'created_at': '2026-07-01'},
    {'id': 2, 'user_id': 1, 'amount': 200, 'status': 'pending', 'created_at': '2026-07-02'},
    {'id': 3, 'user_id': 2, 'amount': 50, 'status': 'paid', 'created_at': '2026-06-30'},
    {'id': 4, 'user_id': 2, 'amount': 300, 'status': 'cancelled', 'created_at': '2026-07-02'},
    {'id': 5, 'user_id': 3, 'amount': 150, 'status': 'paid', 'created_at': '2026-07-02'},
]

# 1. 嵌套资源：GET /users/<id>/orders
@app.route('/users/<int:user_id>/orders', methods=['GET'])
def get_user_orders(user_id):
    user_orders = [o for o in orders if o['user_id'] == user_id]  # 过滤该用户的订单
    return jsonify(user_orders)
# GET /users/1/orders → [{"id":1,...},{"id":2,...}]

# 2. 分页 + 过滤 + 排序
@app.route('/orders', methods=['GET'])
def list_orders():
    # 分页参数
    page = request.args.get('page', 1, type=int)  # 默认第 1 页
    per_page = request.args.get('per_page', 10, type=int)  # 默认每页 10 条

    # 过滤参数
    status = request.args.get('status')  # 如 ?status=paid
    user_id = request.args.get('user_id', type=int)

    # 排序参数
    sort = request.args.get('sort', 'id')  # 默认按 id 排序
    reverse = sort.startswith('-')  # 减号前缀表示降序
    sort_key = sort.lstrip('-')

    # 应用过滤
    filtered = orders
    if status:
        filtered = [o for o in filtered if o['status'] == status]
    if user_id:
        filtered = [o for o in filtered if o['user_id'] == user_id]

    # 应用排序
    filtered.sort(key=lambda x: x.get(sort_key, 0), reverse=reverse)

    # 应用分页
    start = (page - 1) * per_page
    end = start + per_page
    page_items = filtered[start:end]

    # 返回带分页元数据
    return jsonify({
        'data': page_items,  # 当前页数据
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': len(filtered),  # 总数
            'total_pages': (len(filtered) + per_page - 1) // per_page  # 总页数
        }
    })

# GET /orders → 第 1 页全部 10 条
# GET /orders?page=1&per_page=2 → 第 1 页 2 条 + 分页信息
# GET /orders?status=paid → 仅已支付的订单
# GET /orders?status=paid&user_id=1 → 用户 1 的已支付订单
# GET /orders?sort=-amount → 按金额降序
# GET /orders?sort=created_at&status=paid → 已支付订单按创建时间升序

# 3. 字段筛选
@app.route('/orders/<int:oid>', methods=['GET'])
def get_order(oid):
    order = next((o for o in orders if o['id'] == oid), None)
    if not order:
        return jsonify({'error': 'Not found'}), 404
    # 支持 ?fields=id,amount 只返回指定字段
    fields = request.args.get('fields')
    if fields:
        field_list = fields.split(',')
        order = {k: order[k] for k in field_list if k in order}
    return jsonify(order)
# GET /orders/1 → {"id":1,"user_id":1,"amount":100,"status":"paid","created_at":"2026-07-01"}
# GET /orders/1?fields=id,amount → {"id":1,"amount":100}

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：可组合使用分页、过滤、排序、字段筛选参数。

### 4.4 ⚠️ 常见坑

- **坑 1：分页参数无上限** — `per_page=100000` 一次返回太多拖垮数据库。正确做法：限制 `per_page` 最大值（如 100）。
- **坑 2：嵌套资源层级过深** — `/users/1/orders/2/items/3/...` 难维护。正确做法：不超过 2 层，更深层级用独立资源 + 过滤，如 `/orders?user_id=1`。
- **坑 3：过滤参数注入 SQL** — `?name=Alice' OR 1=1` 可能导致 SQL 注入。正确做法：用 ORM 参数化查询，永远不拼接 SQL 字符串。
- **坑 4：排序字段直接用用户输入** — `?sort=password` 可能泄露敏感字段排序。正确做法：维护允许排序的字段白名单。

### 4.5 进阶说明

- 游标分页（Cursor-based Pagination）：用 `?cursor=xxx` 代替 `?page=N`，大数据量更稳定
- 复杂查询：`?filter[status]=paid&filter[amount][gt]=100`（JSON:API 风格）
- `?include=user`：返回关联资源（如订单同时返回用户信息），减少请求次数
- HATEOAS：响应中带 `_links` 字段提供相关操作链接

---

## 五、认证与授权基础

### 5.1 为什么需要它

API 暴露在公网，任何人都能调用。如果没有认证（Authentication，验证"你是谁"），任何人都可冒充任何用户；如果没有授权（Authorization，验证"你能做什么"），普通用户能调管理员接口。认证授权是 API 安全的第一道防线，也是法律合规要求（个人信息保护法规定处理个人信息需验证身份）。

### 5.2 怎么用

**四种常见方案**：

1. **Basic Auth**（基础认证）：`Authorization: Basic base64(user:pass)`
   - 简单但不安全，必须配合 HTTPS
   - 适合内部工具或一次性脚本

2. **API Key**：`Authorization: Bearer <api-key>` 或 `?api_key=xxx`
   - 服务端为每个客户端发一个固定密钥
   - 适合服务器间调用或简单第三方集成

3. **Token 认证**：登录后服务端发 Token，后续请求带 Token
   - Token 可有过期时间，可吊销
   - 比 API Key 灵活

4. **JWT（JSON Web Token）**：自包含的 Token，内含用户信息和签名
   - 无状态，服务端无需查数据库验证
   - 由 Header、Payload、Signature 三部分组成
   - 适合微服务、分布式系统

### 5.3 试一试

```python
from flask import Flask, jsonify, request
import hashlib
import time
import base64
import json
import hmac

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'  # 实际应存环境变量

# 模拟用户库
users_db = {
    'alice': {'password_hash': hashlib.sha256('secret123'.encode()).hexdigest(),
              'role': 'admin'},
    'bob': {'password_hash': hashlib.sha256('password'.encode()).hexdigest(),
            'role': 'user'}
}

# 1. Basic Auth 认证
def check_basic_auth():
    """检查 Basic Auth"""
    auth = request.authorization  # Flask 自动解析 Authorization 头
    if not auth or auth.type != 'basic':
        return None
    username = auth.username
    password = auth.password
    user = users_db.get(username)
    if not user:
        return None
    # 验证密码（哈希对比，不可存明文）
    input_hash = hashlib.sha256(password.encode()).hexdigest()
    if input_hash != user['password_hash']:
        return None
    return username

@app.route('/api/basic-protected', methods=['GET'])
def basic_protected():
    user = check_basic_auth()
    if not user:
        return jsonify({'error': 'Invalid credentials'}), 401
    return jsonify({'message': f'Hello {user}', 'auth_method': 'Basic'})
# 请求：curl -u alice:secret123 http://127.0.0.1:5000/api/basic-protected
# → 200 {"message":"Hello alice","auth_method":"Basic"}

# 2. JWT 生成与验证
def create_jwt(payload, secret):
    """创建 JWT（演示用，生产用 PyJWT 库）"""
    header = {'alg': 'HS256', 'typ': 'JWT'}  # 头部
    # Base64URL 编码
    header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).rstrip(b'=').decode()
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b'=').decode()
    # 签名
    message = f"{header_b64}.{payload_b64}"
    signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return f"{message}.{signature}"

def verify_jwt(token, secret):
    """验证 JWT"""
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        message = f"{parts[0]}.{parts[1]}"
        expected_sig = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_sig, parts[2]):  # 防时序攻击
            return None
        # 解码 payload（补齐 Base64 填充）
        payload_b64 = parts[1] + '=' * (4 - len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        # 检查过期时间
        if payload.get('exp', 0) < time.time():
            return None
        return payload
    except Exception:
        return None

# 登录接口：验证密码后发 JWT
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    user = users_db.get(username)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    input_hash = hashlib.sha256(password.encode()).hexdigest()
    if input_hash != user['password_hash']:
        return jsonify({'error': 'Invalid password'}), 401
    # 生成 JWT
    payload = {
        'username': username,
        'role': user['role'],
        'exp': int(time.time()) + 3600  # 1 小后过期
    }
    token = create_jwt(payload, app.config['SECRET_KEY'])
    return jsonify({'token': token, 'expires_in': 3600})
# POST /api/login {"username":"alice","password":"secret123"}
# → 200 {"token":"eyJ...","expires_in":3600}

# JWT 保护的路由
@app.route('/api/jwt-protected', methods=['GET'])
def jwt_protected():
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return jsonify({'error': 'Missing token'}), 401
    token = auth_header[7:]  # 去掉 "Bearer " 前缀
    payload = verify_jwt(token, app.config['SECRET_KEY'])
    if not payload:
        return jsonify({'error': 'Invalid or expired token'}), 401
    return jsonify({'message': 'Access granted', 'user': payload['username']})
# 请求：GET /api/jwt-protected，Header: Authorization: Bearer <token>
# → 200 {"message":"Access granted","user":"alice"}

# 3. 授权检查（基于角色）
def require_role(role):
    """装饰器：检查用户角色"""
    def decorator(f):
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get('Authorization', '')
            if not auth_header.startswith('Bearer '):
                return jsonify({'error': 'Unauthorized'}), 401
            token = auth_header[7:]
            payload = verify_jwt(token, app.config['SECRET_KEY'])
            if not payload:
                return jsonify({'error': 'Invalid token'}), 401
            if payload.get('role') != role:  # 角色不匹配
                return jsonify({'error': 'Forbidden, insufficient role'}), 403
            return f(*args, **kwargs)
        wrapper.__name__ = f.__name__
        return wrapper
    return decorator

@app.route('/api/admin-only', methods=['DELETE'])
@require_role('admin')  # 仅管理员可访问
def admin_only():
    return jsonify({'message': 'Admin operation succeeded'})
# 普通用户 Bob 调用 → 403 Forbidden
# 管理员 Alice 调用 → 200 OK

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：Basic Auth 和 JWT 两套认证流程可独立测试，授权基于角色区分 401/403。

### 5.4 ⚠️ 常见坑

- **坑 1：密码明文存储** — 数据库泄露即全暴露。正确做法：用 bcrypt/argon2 哈希存储，永不可逆。
- **坑 2：JWT 存在 localStorage 遭 XSS 窃取** — 前端 JS 可读 localStorage。正确做法：敏感 Token 存 HttpOnly Cookie，或配合 CSP 防 XSS。
- **坑 3：JWT 无法主动吊销** — JWT 一旦签发在过期前一直有效。正确做法：维护黑名单（牺牲无状态），或用短有效期 + Refresh Token。
- **坑 4：SECRET_KEY 硬编码在代码里** — 代码泄露即密钥泄露。正确做法：存环境变量或密钥管理服务（如 Vault）。
- **坑 5：用 `==` 比较 Token/签名** — 可能遭时序攻击。正确做法：用 `hmac.compare_digest()` 恒定时间比较。

### 5.5 进阶说明

- OAuth 2.0：第三方授权框架（如"用微信登录"），适合开放平台
- OIDC（OpenID Connect）：基于 OAuth 2.0 的身份层
- Refresh Token：长效 Token 换取短效 Access Token，平衡安全与体验
- PyJWT 库：生产环境推荐用 `pip install PyJWT`，而非手写

---

## 六、版本控制

### 6.1 为什么需要 it

API 上线后有客户端在用，你无法强制所有客户端同时升级。当需要破坏性变更（如改字段名、改响应结构）时，必须提供新版本，让旧客户端继续用旧版本 API，新客户端用新版本。版本控制是 API 长期演进的基础设施，没有版本控制的 API 无法安全迭代。

### 6.2 怎么用

**三种主流方案**：

1. **URL 路径版本**（最常用）：`/v1/users`、`/v2/users`
   - 优点：直观、易调试、缓存友好
   - 缺点：URL 不再纯粹表达资源

2. **请求头版本**：`Accept: application/vnd.myapi.v2+json`
   - 优点：URL 干净
   - 缺点：不直观、调试麻烦

3. **查询参数版本**：`/users?version=2`
   - 不推荐：易被忽略、缓存不友好

### 6.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)

# v1 版本：返回简单字段
@app.route('/v1/users/<int:user_id>', methods=['GET'])
def get_user_v1(user_id):
    # v1 只返回基本字段
    return jsonify({
        'id': user_id,
        'name': 'Alice',
        'age': 25
    })
# GET /v1/users/1 → {"id":1,"name":"Alice","age":25}

# v2 版本：新增字段、改字段名
@app.route('/v2/users/<int:user_id>', methods=['GET'])
def get_user_v2(user_id):
    # v2 拆分为 first_name/last_name，新增 email
    return jsonify({
        'id': user_id,
        'first_name': 'Alice',  # 改字段（v1 是 name）
        'last_name': 'Smith',
        'email': 'alice@example.com',  # 新增字段
        'age': 25
    })
# GET /v2/users/1 → {"id":1,"first_name":"Alice","last_name":"Smith","email":"alice@example.com","age":25}

# Header 版本控制演示
@app.route('/users/<int:user_id>', methods=['GET'])
def get_user_header_version(user_id):
    # 通过 Accept 头判断版本
    accept = request.headers.get('Accept', '')
    if 'v2' in accept:
        return jsonify({'id': user_id, 'first_name': 'Alice', 'version': 'v2'})
    return jsonify({'id': user_id, 'name': 'Alice', 'version': 'v1'})
# GET /users/1，Accept: application/json → v1 格式
# GET /users/1，Accept: application/vnd.myapi.v2+json → v2 格式

# 版本废弃提示
@app.route('/v1/legacy', methods=['GET'])
def legacy_endpoint():
    resp = jsonify({'data': 'old format'})
    resp.headers['Deprecation'] = 'true'  # 提示该版本已废弃
    resp.headers['Sunset'] = 'Sun, 31 Dec 2026 23:59:59 GMT'  # 告知下线时间
    return resp
# 响应头：Deprecation: true，Sunset: Sun, 31 Dec 2026...

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：v1 和 v2 端点独立返回不同结构；Header 版本通过 Accept 切换；废弃接口返回提示头。

### 6.4 ⚠️ 常见坑

- **坑 1：版本号用日期或小数** — `/2026-07-01/users` 或 `/1.5/users` 不规范。正确做法：用简单整数 `v1`、`v2`。
- **坑 2：旧版本下线太突然** — 客户端没时间迁移。正确做法：提前 6 个月通过 `Deprecation` 和 `Sunset` 头告知，监控旧版调用量。
- **坑 3：版本间逻辑重复** — v1/v2 代码复制粘贴难维护。正确做法：共用核心逻辑层，仅序列化层不同。
- **坑 4：小改动也升大版本** — 加字段不破坏兼容，不必升版本。正确做法：破坏性变更才升版本，兼容性变更保持版本。

### 6.5 进阶说明

- 语义化版本（SemVer）：MAJOR.MINOR.PATCH，API 版本通常只用 MAJOR
- API 网关统一管理多版本路由
- 监控各版本调用量，数据驱动下线决策

---

## 七、错误处理与统一响应格式

### 7.1 为什么需要它

没有统一格式时，每个端点各返回各的结构，前端每接一个接口都要重新写解析逻辑。错误响应更是混乱：有的返回 `{"error": "msg"}`，有的返回 `{"message": "msg"}`，有的返回 `{"detail": "msg"}`。统一响应格式让前端用一套解析逻辑处理所有接口，统一错误结构让错误处理可标准化，大幅提升开发效率和可维护性。

### 7.2 怎么用

**统一成功响应**：
```json
{
  "code": 0,
  "message": "success",
  "data": {...}
}
```

**统一错误响应**：
```json
{
  "code": 4001,
  "message": "参数非法",
  "details": [
    {"field": "email", "issue": "格式不正确"}
  ]
}
```

**全局异常处理**：捕获所有未处理异常，返回统一 500 响应，避免堆栈泄露。

### 7.3 试一试

```python
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

# 1. 统一响应辅助函数
def success(data=None, message='success'):
    return jsonify({'code': 0, 'message': message, 'data': data})

def error(message, code, status, details=None):
    body = {'code': code, 'message': message, 'data': None}
    if details:
        body['details'] = details  # 额外的错误详情
    return jsonify(body), status

# 2. 全局异常处理（捕获所有 HTTPException）
@app.errorhandler(HTTPException)
def handle_http_error(e):
    return error(
        message=e.description,  # 异常描述
        code=e.code,  # HTTP 状态码作为业务码
        status=e.code
    )
# 任何 404、405 等都会被统一格式捕获

# 3. 全局异常处理（捕获所有其他异常）
@app.errorhandler(Exception)
def handle_unexpected_error(e):
    # 生产环境记日志，不暴露堆栈给客户端
    app.logger.error(f'Unexpected error: {e}')
    return error(
        message='服务器内部错误，请稍后重试',
        code=5000,
        status=500
    )
# 任何未捕获异常都返回统一 500 格式，不泄露堆栈

# 4. 字段校验与错误详情
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    errors = []  # 收集所有字段错误

    if 'username' not in data:
        errors.append({'field': 'username', 'issue': '必填'})
    elif len(data['username']) < 3:
        errors.append({'field': 'username', 'issue': '至少 3 个字符'})

    if 'email' not in data:
        errors.append({'field': 'email', 'issue': '必填'})
    elif '@' not in data['email']:
        errors.append({'field': 'email', 'issue': '格式不正确'})

    if 'password' not in data:
        errors.append({'field': 'password', 'issue': '必填'})
    elif len(data['password']) < 8:
        errors.append({'field': 'password', 'issue': '至少 8 位'})

    if errors:  # 有错误则返回 422
        return error(
            message='输入校验失败',
            code=4220,
            status=422,
            details=errors  # 详情告诉前端每个字段的问题
        )

    return success(data={'username': data['username']}, message='注册成功')
# POST /api/register {}
# → 422 {"code":4220,"message":"输入校验失败","data":null,
#        "details":[{"field":"username","issue":"必填"},...]}
# POST /api/register {"username":"ab","email":"bad","password":"123"}
# → 422 详情列出三个字段都不合格
# POST /api/register {"username":"alice","email":"a@b.com","password":"12345678"}
# → 200 {"code":0,"message":"注册成功","data":{"username":"alice"}}

# 5. 业务错误码示例
@app.route('/api/transfer', methods=['POST'])
def transfer():
    data = request.get_json()
    amount = data.get('amount', 0)
    if amount <= 0:
        return error('金额必须大于 0', 6001, 400)
    if amount > 10000:  # 模拟单笔限额
        return error('超出单笔限额', 6002, 400)
    # 模拟余额不足
    return error('余额不足', 6003, 400)
# 业务错误码 6xxx 表示转账业务相关错误

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：所有响应（成功/错误）格式统一，校验错误返回字段级详情，未捕获异常不泄露堆栈。

### 7.4 ⚠️ 常见坑

- **坑 1：错误消息暴露内部实现** — `"数据库连接失败: connection refused at 10.0.0.5:3306"` 泄露内网。正确做法：返回通用错误消息，详细信息记日志。
- **坑 2：不同端点错误格式不一致** — 有的 `{"error":"msg"}`，有的 `{"message":"msg"}`。正确做法：用统一的 `error()` 函数，全员强制使用。
- **坑 3：500 错误没全局捕获** — 未捕获异常导致 Flask 默认 HTML 错误页返回给前端。正确做法：`@app.errorhandler(Exception)` 兜底。
- **坑 4：业务码与 HTTP 状态码混淆** — 业务码是应用层概念（如 6001 余额不足），HTTP 状态码是协议层。正确做法：业务码放 body 的 `code` 字段，HTTP 状态码仍按 4xx/5xx 语义。

### 7.5 进阶说明

- RFC 7807（Problem Details for HTTP APIs）：标准化的错误响应格式
- 错误码体系设计：按业务模块分段（1xxx 用户、2xxx 订单、3xxx 支付）
- 错误追踪 ID：响应中返回 `trace_id`，便于客户端报错时后端定位日志

---

## 八、幂等性与安全性

### 8.1 为什么需要 it

网络不稳定，客户端可能重试：提交订单超时后重发一次，会不会创建两个订单？GET 请求被缓存代理重复转发，会不会有副作用？理解幂等性（Idempotent）和安全性（Safe）概念，才能设计出在网络故障下行为可预测的 API，避免重复扣款、重复创建等生产事故。

### 8.2 怎么用

**两个核心概念**：
- **安全性（Safe）**：不修改服务器状态。GET、HEAD、OPTIONS 是安全的
- **幂等性（Idempotent）**：多次执行与一次执行效果相同。GET、PUT、DELETE 是幂等的，POST 不是

**各动词属性**：

| 动词 | 安全 | 幂等 | 用途 |
|------|------|------|------|
| GET | 是 | 是 | 查询 |
| POST | 否 | 否 | 创建 |
| PUT | 否 | 是 | 完整更新 |
| PATCH | 否 | 理论上是 | 部分更新 |
| DELETE | 否 | 是 | 删除 |

**实现幂等性的方法**：
- 客户端生成唯一 `Idempotency-Key`，服务端记录已处理的 key
- 重复请求时返回首次的结果，不重复执行

### 8.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)
orders = []
processed_keys = {}  # 记录已处理的幂等键：{key: response}

# 1. 非幂等的 POST：重复请求会创建多个订单
@app.route('/api/orders', methods=['POST'])
def create_order():
    data = request.get_json()
    order = {'id': len(orders) + 1, 'item': data.get('item'), 'amount': data.get('amount')}
    orders.append(order)
    return jsonify(order), 201
# 客户端因网络超时重试 → 创建两个相同订单（问题！）

# 2. 幂等版 POST：用 Idempotency-Key 防重复
@app.route('/api/orders-idempotent', methods=['POST'])
def create_order_idempotent():
    # 客户端传唯一幂等键（如 UUID）
    idem_key = request.headers.get('Idempotency-Key')
    if not idem_key:
        return jsonify({'error': 'Idempotency-Key required'}), 400

    # 已处理过 → 直接返回上次结果
    if idem_key in processed_keys:
        return jsonify(processed_keys[idem_key]), 201  # 返回首次创建的订单

    # 首次请求 → 创建订单
    data = request.get_json()
    order = {'id': len(orders) + 1, 'item': data.get('item'), 'amount': data.get('amount')}
    orders.append(order)
    processed_keys[idem_key] = order  # 记录结果
    return jsonify(order), 201
# 第一次：POST /api/orders-idempotent，Header: Idempotency-Key: abc-123
# → 201 {"id":1,"item":"book","amount":50}
# 重试：POST 同样 key 和 body
# → 201 {"id":1,"item":"book","amount":50}（返回首次结果，不创建新订单）

# 3. PUT 天然幂等：完整替换
products = {1: {'name': 'Widget', 'price': 10}}
@app.route('/api/products/<int:pid>', methods=['PUT'])
def update_product(pid):
    data = request.get_json()
    # PUT 是完整替换，多次执行结果相同
    products[pid] = {'name': data['name'], 'price': data['price']}
    return jsonify(products[pid])
# 第一次 PUT → {"name":"Gadget","price":20}
# 重试 PUT 同样 body → 结果相同（幂等）

# 4. DELETE 幂等：删除已删除的返回 204
@app.route('/api/products/<int:pid>', methods=['DELETE'])
def delete_product(pid):
    if pid in products:
        del products[pid]
    # 即使不存在也返回 204（幂等：多次删除效果相同）
    return '', 204
# 第一次 DELETE /products/1 → 204（删除）
# 第二次 DELETE /products/1 → 204（已不存在，但仍成功）

# 5. PATCH 部分更新（理论幂等，但需小心实现）
@app.route('/api/products/<int:pid>/price', methods=['PATCH'])
def update_price(pid):
    data = request.get_json()
    if pid not in products:
        return jsonify({'error': 'Not found'}), 404
    # 幂等实现：直接设置为指定值
    products[pid]['price'] = data['price']
    return jsonify(products[pid])
# PATCH {"price":30} 多次执行 → 结果都是 30（幂等）

# 反例：非幂等的 PATCH（相对更新）
# products[pid]['price'] += data['delta']  # 每次加 delta，非幂等！

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：普通 POST 重复请求创建多份；带 Idempotency-Key 的 POST 重复请求只创建一份；PUT/DELETE 重复执行无副作用。

### 8.4 ⚠️ 常见坑

- **坑 1：POST 重试导致重复创建** — 网络超时客户端重试，创建两个订单。正确做法：关键 POST 接口要求客户端传 `Idempotency-Key`。
- **坑 2：PATCH 用相对更新破坏幂等** — `price += delta` 每次执行结果不同。正确做法：PATCH 用绝对值更新 `price = new_price`。
- **坑 3：DELETE 第二次返回 404** — 严格说 404 也不错，但破坏幂等性体验。正确做法：DELETE 已不存在的资源仍返回 204。
- **坑 4：GET 有副作用破坏安全性** — `GET /api/log?action=delete` 用 GET 做删除。正确做法：修改操作用 POST/PUT/DELETE，GET 永远只读。

### 8.5 进阶说明

- Stripe、AWS 等公开 API 都用 `Idempotency-Key` 头防重复
- 数据库唯一约束：业务唯一键（如订单号）加唯一索引，重复插入报错
- 分布式锁：在 Redis 加锁防止并发重复
- PATCH 的 JSON Patch 格式（RFC 6902）：`[{"op":"replace","path":"/price","value":30}]`

---

## 九、📖 知识扩展：CORS 与 OpenAPI 文档

### 9.1 为什么需要 it

两个高频痛点：(1) 前端浏览器调用你的 API 时报 `CORS policy` 错误，请求被浏览器拦截；(2) API 写完了没有文档，前端反复问"这个接口参数是什么？返回什么？"。CORS（Cross-Origin Resource Sharing，跨域资源共享）是浏览器的安全机制，OpenAPI 是 API 文档的标准化格式。掌握这两个扩展知识，能解决前后端联调的两个最常见障碍。

### 9.2 怎么用

**CORS 基础**：
- 浏览器同源策略（Same-Origin Policy）：JS 默认只能请求同源（同协议+域名+端口）的 API
- 跨域请求需服务端在响应头声明允许：`Access-Control-Allow-Origin: *`
- 预检请求（Preflight）：复杂请求（如 POST JSON）浏览器先发 OPTIONS 探测

**CORS 关键响应头**：
- `Access-Control-Allow-Origin: https://example.com`：允许的来源
- `Access-Control-Allow-Methods: GET, POST, PUT, DELETE`：允许的方法
- `Access-Control-Allow-Headers: Content-Type, Authorization`：允许的请求头
- `Access-Control-Allow-Credentials: true`：允许带 Cookie

**OpenAPI 基础**：
- OpenAPI Specification（OAS，原名 Swagger）是 API 描述规范
- YAML/JSON 格式描述每个端点的方法、参数、响应
- 工具：Swagger UI（交互文档）、Redoc（静态文档）、openapi-generator（生成 SDK）

### 9.3 试一试

```python
from flask import Flask, jsonify, request

app = Flask(__name__)

# 1. 手动处理 CORS（理解原理）
@app.after_request
def add_cors_headers(resp):
    # 允许所有来源（生产环境应限定具体域名）
    resp.headers['Access-Control-Allow-Origin'] = '*'
    resp.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    resp.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return resp

# 处理预检请求
@app.route('/api/data', methods=['OPTIONS'])
def preflight():
    return '', 204  # 预检请求返回 204
# 浏览器跨域 POST 前会先发 OPTIONS，服务端返回 CORS 头允许

@app.route('/api/data', methods=['GET', 'POST'])
def api_data():
    if request.method == 'POST':
        data = request.get_json()
        return jsonify({'received': data})
    return jsonify({'message': 'data', 'items': [1, 2, 3]})
# 前端 fetch('http://api.example.com/api/data') 不再报 CORS 错误

# 2. 用 flask-cors 库简化（生产推荐）
# pip install flask-cors
# from flask_cors import CORS
# app = Flask(__name__)
# CORS(app, origins=['https://your-frontend.com'],  # 限定允许的来源
#      supports_credentials=True)  # 允许带 Cookie

# 3. OpenAPI 文档示例（手动编写 YAML）
openapi_yaml = """
openapi: 3.0.0
info:
  title: 用户管理 API
  version: 1.0.0
paths:
  /users:
    get:
      summary: 获取用户列表
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/User'
    post:
      summary: 创建用户
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UserInput'
      responses:
        '201':
          description: 创建成功
components:
  schemas:
    User:
      type: object
      properties:
        id:
          type: integer
        name:
          type: string
        age:
          type: integer
    UserInput:
      type: object
      required: [name]
      properties:
        name:
          type: string
        age:
          type: integer
"""

# 4. 提供 OpenAPI 文档端点
@app.route('/openapi.yaml', methods=['GET'])
def get_openapi():
    return openapi_yaml, 200, {'Content-Type': 'text/yaml'}
# 访问 /openapi.yaml 获取规范文档
# 可粘贴到 https://editor.swagger.io 可视化查看

# 5. 用 flask-smorest 自动生成 OpenAPI（生产推荐）
# from flask_smorest import Api, Blueprint
# api = Api(app)
# blp = Blueprint('users', 'users', url_prefix='/users')
# @blp.route('/')
# class Users(MethodView):
#     @blp.arguments(UserSchema)  # 自动生成请求体文档
#     @blp.response(201, UserSchema)  # 自动生成响应文档
#     def post(self, data):
#         ...
# api.register_blueprint(blp)
# 访问 /api/swagger-ui 可得到交互文档

if __name__ == '__main__':
    app.run(debug=True, port=5000)
```

**预期行为**：跨域请求被允许；`/openapi.yaml` 返回 API 规范文档；可用 Swagger UI 可视化。

### 9.4 ⚠️ 常见坑

- **坑 1：`Access-Control-Allow-Origin: *` 配合 Cookie 失效** — 浏览器安全限制，带 Cookie 时不能通配符。正确做法：指定具体域名 `https://example.com`。
- **坑 2：忘记处理 OPTIONS 预检** — 复杂跨域请求被 OPTIONS 拦截。正确做法：用 `flask-cors` 自动处理，或手动注册 OPTIONS 路由。
- **坑 3：OpenAPI 文档与代码不同步** — 改了 API 忘改文档。正确做法：用 `flask-smorest`、`fastapi` 等从代码自动生成文档。
- **坑 4：CORS 是浏览器机制，不防后端攻击** — 后端 API 仍可被 curl/脚本调用，CORS 不替代认证。正确做法：CORS 只防浏览器跨域，安全仍需认证+授权。

### 9.5 进阶说明

- Postman、Insomnia：API 调试工具，支持导入 OpenAPI
- FastAPI：Python 现代 Web 框架，原生集成 OpenAPI 自动生成
- API GateWay：AWS API Gateway、Kong、Nginx 可统一管理 CORS、限流、认证
- OAuth 2.0 的 PKCE 扩展：前端公开客户端的认证安全增强

---

## ✅ 你已经学会了什么

- [ ] 我能说出 REST 的核心约束（无状态、统一接口、资源 + HTTP 动词），并理解 RESTful 的含义
- [ ] 我能用 GET/POST/PUT/DELETE/PATCH 正确表达资源操作，不在 URL 里写动词
- [ ] 我能用名词复数设计资源 URI，用嵌套表达从属关系（不超过 2 层）
- [ ] 我知道 HTTP 状态码五大类，能在 API 中正确使用 200/201/204/400/401/403/404/409/422/429/500
- [ ] 我能区分 401（未认证）和 403（无权限）的使用场景
- [ ] 我会用 `Content-Type: application/json` 和 `Accept` 头声明数据格式
- [ ] 我会用 jsonify 返回标准 JSON，知道时间用 ISO 8601 字符串
- [ ] 我能用查询参数实现分页（page/per_page）、过滤、排序、字段筛选
- [ ] 我知道分页要限制 per_page 上限，排序字段要白名单过滤
- [ ] 我能区分 Basic Auth、API Key、Token、JWT 四种认证方案
- [ ] 我会用 JWT 做无状态认证，知道用 hmac.compare_digest 防时序攻击
- [ ] 我知道密码必须哈希存储（bcrypt/argon2），不能明文
- [ ] 我理解认证（你是谁）和授权（你能做什么）的区别
- [ ] 我能用 URL 路径 `/v1/` 做版本控制，知道用 Deprecation/Sunset 头提示废弃
- [ ] 我能实现统一响应格式（code/message/data）和统一错误处理
- [ ] 我知道全局异常处理器捕获 500，且不向客户端暴露堆栈
- [ ] 我理解安全性（GET 不修改状态）和幂等性（多次执行结果相同）
- [ ] 我会用 Idempotency-Key 防止 POST 重复创建
- [ ] 我知道 PUT 幂等、DELETE 幂等、POST 非幂等、PATCH 需小心实现
- [ ] 我能用 CORS 头解决浏览器跨域，知道带 Cookie 时不能用通配符
- [ ] 我知道 OpenAPI/Swagger 是 API 文档标准，能用工具自动生成文档
- [ ] 我理解 REST vs GraphQL vs gRPC 的差异，能根据场景选型
- [ ] 我知道 API 安全责任：HTTPS、防 SQL 注入、限流、输入校验、敏感数据脱敏

---

## 📚 延伸阅读

- **想深入了解**：
  - REST 论文原文：Roy Fielding 的博士论文 "Architectural Styles and the Design of Network-based Software Architectures"
  - OpenAPI 规范：搜索 "OpenAPI Specification 3.1"
  - JSON:API 规范：搜索 "jsonapi.org"
- **进阶主题**：
  - FastAPI：Python 现代 API 框架，原生集成 OpenAPI、类型校验、async
  - Flask + flask-restful / flask-smorest：结构化 API 开发
  - Django REST Framework：Django 的 API 工具包
  - GraphQL：Apollo Server、Strawberry（Python）
  - gRPC：Protocol Buffers、双向流通信
  - OAuth 2.0 / OIDC：第三方授权与身份认证
  - API Gateway：Kong、AWS API Gateway、Nginx
- **相关知识点**：
  - HTTP 协议：请求方法、状态码、头字段
  - JSON Web Token：jwt.io 在线调试
  - SQL 注入防护：参数化查询、ORM
  - Web 安全：OWASP Top 10（XSS、CSRF、SQL 注入等）
- **实战方向**：
  - 为爬虫项目设计数据 API（结合 python_requests_crawler.md）
  - 博客/电商后台 API：用户、文章、订单、支付的完整 CRUD
  - 微服务架构：REST 对外 + gRPC 对内
  - 开放平台 API：OAuth 2.0 + 限流 + 计费
- **法律与安全参考**：
  - 《网络安全法》《数据安全法》《个人信息保护法》
  - OWASP API Security Top 10
  - HTTPS/TLS 配置最佳实践（Mozilla SSL Configuration Generator）
