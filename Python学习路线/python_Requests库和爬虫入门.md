# Requests 库与爬虫入门（Requests Library & Web Crawling）

> 📌 **适用版本**：Python 3.10+ / requests 2.31+ / beautifulsoup4 4.12+
> 📖 **前置要求**：掌握 Python 基础语法、文件读写、异常处理；了解 HTML 标签结构；建议先看 python_basic.md、python_error_handling.md

---

## 〇、开篇：为什么用 Requests 而不是浏览器？

设想一个场景：老板让你把公司官网上过去 3 年的 2000 篇新闻文章全部下载下来做成数据集，用于后续的文本分析。如果用浏览器一篇篇打开、另存为，你会崩溃。再比如，你想监控某个商品的价格变化，每半小时查一次，靠人工显然不现实。

爬虫（Crawler / Spider）就是解决这类"批量、自动化获取网页数据"需求的程序。它本质上是用代码模拟浏览器发 HTTP 请求（HTTP Request）、接收服务器返回的 HTTP 响应（HTTP Response）、再从响应内容里提取你要的数据。

Python 标准库自带了 `urllib`，可以发请求，但 API 笨重：发一个带参数的 POST 请求要拼 URL、编码数据、加 header，写一大堆。`requests` 库（Kenneth Reitz 开发）把这一切简化成一行 `requests.get(url)`，是 Python 社区事实标准，被誉为"HTTP for Humans"。

### ⚠️ 法律与道德提示（开始前必读）

写爬虫前请牢记以下底线，违反可能导致法律责任或被ban IP：

1. **遵守 robots.txt 协议**：网站根目录下的 `robots.txt` 声明了哪些页面允许爬、哪些禁止。爬取前应先查看，如 `https://example.com/robots.txt`
2. **仅爬取公开数据**：不绕过登录、不破解付费内容、不抓取个人隐私数据
3. **控制请求频率**：每次请求间隔至少 1 秒以上，避免给服务器造成压力（DoS 攻击嫌疑）
4. **不用于商业滥用**：抓取的数据若用于商业用途，需获得授权
5. **遵守《网络安全法》《数据安全法》《个人信息保护法》**：中国大陆有明确法律约束
6. **尊重网站 ToS（Terms of Service）**：部分网站服务条款明确禁止爬取

本文件示例均使用公开的测试网站（httpbin.org、quotes.toscrape.com），它们专为学习和测试爬虫而设，可以放心练习。

### 横向对比：Requests vs urllib（Python 内置）

| 维度 | urllib（标准库） | requests（第三方） |
|------|------------------|---------------------|
| 安装 | 无需安装，Python 自带 | 需 `pip install requests` |
| GET 请求 | `urllib.request.urlopen(url)` 多步操作 | `requests.get(url)` 一行搞定 |
| POST 数据 | 手动编码 + 拼装 Request 对象 | `requests.post(url, data=...)` 自动编码 |
| 请求头 | 手动加到 Request 对象 | `headers=dict` 参数即可 |
| Cookie 管理 | 需 `http.cookiejar`，繁琐 | `Session` 对象自动管理 |
| 超时 | 需自己处理 socket 超时 | `timeout=` 参数即可 |
| JSON 响应 | 手动 `json.loads(resp.read())` | `resp.json()` 直接返回 dict |
| 编码处理 | 经常遇到乱码，需手动处理 | 自动检测编码，基本无乱码 |
| 重定向 | 默认跟随但难以控制 | `allow_redirects=` 参数可控 |
| 会话保持 | 极繁琐 | `Session` 一行搞定 |
| 代码量 | 多 3-5 倍 | 简洁 |
| 学习成本 | 高 | 低 |

**选型指南**：
- 学习 HTTP 底层原理、零依赖环境（如某些受限服务器）→ 用 urllib
- 任何实际开发、爬虫、API 调用 → 用 requests（无脑选）
- 高并发异步爬虫 → 用 httpx 或 aiohttp（基于 asyncio）
- 大规模分布式爬虫 → 用 Scrapy 框架

---

## 一、Requests 库基础：发请求与读响应

### 1.1 为什么需要它

无论是调用第三方 API（如查天气、查股票）、还是爬取网页，第一步都是"发请求、拿响应"。HTTP 协议规定了两种最常用的请求方法：GET（获取数据，参数在 URL 里）和 POST（提交数据，参数在请求体里）。响应对象里包含状态码（成功/失败）、文本内容、JSON 数据、二进制内容等。掌握这些基础，你就能和 99% 的 Web 服务打交道。

### 1.2 怎么用

**安装**：`pip install requests`

**GET 请求**：`requests.get(url, params=None, headers=None, timeout=None)`
- `params`：字典，会自动拼接到 URL 的查询字符串
- `headers`：字典，自定义请求头

**POST 请求**：`requests.post(url, data=None, json=None, headers=None)`
- `data`：表单数据（dict），Content-Type 为 `application/x-www-form-urlencoded`
- `json`：JSON 数据（dict），自动序列化，Content-Type 为 `application/json`

**响应对象（Response）核心属性**：
- `status_code`：HTTP 状态码（200 成功，404 不存在，500 服务器错误）
- `text`：响应体字符串（自动解码）
- `content`：响应体二进制（用于图片、PDF 等）
- `json()`：把 JSON 响应解析成 dict
- `headers`：响应头字典
- `encoding`：响应编码

### 1.3 试一试

```python
import requests  # 导入 requests 库

# 1. 最简单的 GET 请求
resp = requests.get('https://httpbin.org/get')  # 向 httpbin 测试服务发 GET
print(resp.status_code)  # 输出：200  表示请求成功
print(resp.text[:80])  # 输出：响应文本前 80 字符（JSON 格式字符串）

# 2. GET 带查询参数（params 会自动拼到 URL 上）
params = {'q': 'python', 'page': 1}  # 查询参数字典
resp = requests.get('https://httpbin.org/get', params=params)  # 带参数请求
print(resp.url)  # 输出：https://httpbin.org/get?q=python&page=1
data = resp.json()  # 把 JSON 响应解析成字典
print(data['args'])  # 输出：{'q': 'python', 'page': '1'}  服务端回显的参数

# 3. 自定义请求头（如模拟浏览器）
headers = {'User-Agent': 'Mozilla/5.0 (MyCrawler/1.0)'}  # 自定义 UA
resp = requests.get('https://httpbin.org/headers', headers=headers)
print(resp.json()['headers']['User-Agent'])  # 输出：Mozilla/5.0 (MyCrawler/1.0)

# 4. POST 表单数据
form_data = {'username': 'alice', 'password': '123456'}  # 表单字段
resp = requests.post('https://httpbin.org/post', data=form_data)  # POST 表单
print(resp.json()['form'])  # 输出：{'username': 'alice', 'password': '123456'}

# 5. POST JSON 数据（调用 API 常用）
import json
payload = {'name': 'bob', 'age': 25}  # 要提交的 JSON 数据
resp = requests.post('https://httpbin.org/post', json=payload)  # 自动序列化 JSON
print(resp.json()['json'])  # 输出：{'name': 'bob', 'age': 25}

# 6. 获取二进制内容（下载图片场景）
resp = requests.get('https://httpbin.org/image/png')  # 请求一张 PNG 图片
print(type(resp.content))  # 输出：<class 'bytes'>  二进制内容
print(len(resp.content))  # 输出：图片字节数（约 8000-9000）
```

**预期输出**（部分值会随版本变化）：
```
200
{
  "args": {}, 
  "headers": {
    "Accept": "*/*",
...
https://httpbin.org/get?q=python&page=1
{'q': 'python', 'page': '1'}
Mozilla/5.0 (MyCrawler/1.0)
{'username': 'alice', 'password': '123456'}
{'name': 'bob', 'age': 25}
<class 'bytes'>
8192
```

### 1.4 ⚠️ 常见坑

- **坑 1：忘记检查 `status_code`** — 请求失败时 `resp.text` 可能是错误页面，但代码继续跑会得到错误数据。正确做法：`resp.raise_for_status()` 会在 4xx/5xx 时抛异常，或显式 `if resp.status_code == 200:`。
- **坑 2：`data=` 和 `json=` 混用** — `data=dict` 提交表单格式，`json=dict` 提交 JSON 格式，服务端解析方式不同。报错"参数缺失"多半是这个原因。正确做法：看 API 文档要求哪种 Content-Type，API 通常用 `json=`，传统网站表单用 `data=`。
- **坑 3：`resp.text` 中文乱码** — requests 根据 Content-Type 头猜测编码，偶尔猜错。正确做法：手动指定 `resp.encoding = 'utf-8'` 后再 `.text`，或用 `resp.content.decode('utf-8')`。

### 1.5 进阶说明

- `requests.request(method, url, **kwargs)`：通用方法，method 可为 PUT/DELETE/PATCH 等
- `resp.elapsed`：请求耗时（timedelta 对象）
- `resp.cookies`：响应中的 Cookie，可后续复用
- `resp.raw`：原始套接字响应（少用）

---

## 二、Session 会话保持

### 2.1 为什么需要它

很多网站需要登录后才能访问数据，比如爬取一个论坛的帖子内容。登录成功后服务器会返回一个 Cookie（小型文本凭证），后续请求带上这个 Cookie 服务器就知道你已登录。如果每次请求都手动管理 Cookie 极其繁琐。`requests.Session` 对象会自动保存 Cookie 并在后续请求中带上，还能复用 TCP 连接（HTTP Keep-Alive），大幅提升连续请求速度。

### 2.2 怎么用

```python
s = requests.Session()  # 创建会话对象
s.get(url)  # 用 s 代替 requests，Cookie 自动保存
s.post(url, data=...)  # 后续请求自动带上之前获得的 Cookie
```

Session 还可以预设全局 headers 和 cookies，对所有请求生效：
- `s.headers.update({'User-Agent': '...'})`：所有请求默认带这个 UA
- `s.auth = ('user', 'pass')`：HTTP 基础认证

### 2.3 试一试

```python
import requests

s = requests.Session()  # 创建会话对象，自动管理 Cookie

# 1. 预设全局请求头（所有请求都带）
s.headers.update({
    'User-Agent': 'MyCrawler/1.0',  # 自定义 UA
    'Accept-Language': 'zh-CN,zh;q=0.9'  # 接受中文
})

# 2. 第一次请求（服务器可能返回 Cookie）
resp1 = s.get('https://httpbin.org/cookies/set?session_id=abc123')  # 服务端设置 Cookie
print(resp1.status_code)  # 输出：200

# 3. 第二次请求（Session 自动带上前面的 Cookie）
resp2 = s.get('https://httpbin.org/cookies')  # 查询当前 Cookie
print(resp2.json())  # 输出：{'cookies': {'session_id': 'abc123'}}
# 说明上一步设置的 Cookie 被自动携带了

# 4. 模拟登录流程（伪代码，以 httpbin 演示）
login_data = {'username': 'alice', 'password': 'secret'}
# s.post('https://example.com/login', data=login_data)  # 登录，获得 Cookie
# s.get('https://example.com/protected_page')  # 自动带登录 Cookie，可访问受保护页面

# 5. 用完关闭（释放连接池）
s.close()  # 关闭会话，释放底层 TCP 连接
```

**预期输出**：
```
200
{'cookies': {'session_id': 'abc123'}}
```

### 2.4 ⚠️ 常见坑

- **坑 1：用 `requests.get()` 而非 `s.get()` 导致 Cookie 丢失** — 直接用 `requests` 模块函数不会共享 Cookie。正确做法：登录后的所有请求都用同一个 `Session` 对象发起。
- **坑 2：Session 不关闭导致连接泄漏** — 大量爬虫脚本不调用 `s.close()`，长期运行会耗尽文件描述符。正确做法：用 `with requests.Session() as s:` 上下文管理器，自动关闭。
- **坑 3：预设 headers 被单次请求覆盖** — `s.headers.update()` 设置的是默认值，单次请求传 `headers=` 会**合并**而非替换，但同名 key 以单次请求为准。

### 2.5 进阶说明

- `s.cookies.set(name, value)`：手动设置 Cookie
- `s.cookies.clear()`：清空所有 Cookie（模拟"退出登录"）
- `requests.Session().mount(prefix, adapter)`：挂载适配器，可配置重试策略、连接池大小

---

## 三、超时与异常处理

### 3.1 为什么需要它

爬虫最怕的不是请求失败，而是"卡住"——某个慢响应让程序挂起几分钟甚至几十分钟，整个爬虫瘫痪。生产环境爬虫必须给每个请求设超时，并捕获各类网络异常（连接失败、DNS 解析失败、服务器 5xx 错误等），保证单个请求失败不影响整体流程。这是从"能跑的脚本"到"可靠的爬虫"的分水岭。

### 3.2 怎么用

**超时**：`timeout` 参数
- `timeout=5`：连接+读取总共 5 秒
- `timeout=(3, 10)`：连接超时 3 秒，读取超时 10 秒（推荐）

**常见异常**（从基类到具体）：
- `requests.exceptions.RequestException`：所有异常的基类
- `requests.exceptions.ConnectionError`：网络连接错误（DNS 失败、拒绝连接）
- `requests.exceptions.Timeout`：请求超时
- `requests.exceptions.HTTPError`：HTTP 错误（4xx、5xx），需 `raise_for_status()` 触发
- `requests.exceptions.TooManyRedirects`：重定向过多

### 3.3 试一试

```python
import requests
from requests.exceptions import RequestException, ConnectionError, Timeout, HTTPError

url = 'https://httpbin.org/get'

try:
    # 设置连接超时 3 秒、读取超时 5 秒
    resp = requests.get(url, timeout=(3, 5))  # 推荐用元组分别设置
    resp.raise_for_status()  # 4xx/5xx 时主动抛 HTTPError
    data = resp.json()
    print(f'请求成功，状态码：{resp.status_code}')  # 输出：请求成功，状态码：200

except Timeout:
    # 超时分支
    print('请求超时，请检查网络或增大 timeout')  # 超时时执行
except ConnectionError:
    # 连接失败分支（DNS 解析失败、服务器拒绝等）
    print('连接失败，请检查 URL 或网络')
except HTTPError as e:
    # HTTP 错误分支（4xx、5xx）
    print(f'HTTP 错误：{e.response.status_code}')
except RequestException as e:
    # 其他所有 requests 异常的兜底
    print(f'请求异常：{e}')

# 实战：带重试的请求函数
def fetch_with_retry(url, max_retries=3, timeout=5):
    """带重试的请求封装"""
    for attempt in range(1, max_retries + 1):  # 最多重试 max_retries 次
        try:
            resp = requests.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp  # 成功则返回响应
        except RequestException as e:
            print(f'第 {attempt} 次失败：{e}')  # 打印失败原因
            if attempt == max_retries:
                return None  # 重试用尽返回 None
    return None

# 测试重试函数
result = fetch_with_retry('https://httpbin.org/get')  # 正常 URL
print(result is not None)  # 输出：True  表示请求成功
```

**预期输出**：
```
请求成功，状态码：200
True
```

### 3.4 ⚠️ 常见坑

- **坑 1：不设 timeout 导致永久挂起** — 默认无超时，遇到慢服务器会一直等。正确做法：每个请求必加 `timeout=`，生产环境推荐 `(3, 10)`。
- **坑 2：只捕获 `Exception` 无法区分错误类型** — `except Exception` 太宽泛，无法针对性处理。正确做法：按 `Timeout / ConnectionError / HTTPError` 分别捕获，做不同处理（重试/换 IP/跳过）。
- **坑 3：`raise_for_status()` 位置不对** — 必须在 `resp = requests.get()` 之后立刻调用，且放在 try 块内。放在 try 外则无法捕获 HTTPError。

### 3.5 进阶说明

- `urllib3.util.Retry`：配合 `HTTPAdapter` 实现自动重试，比手写循环更优雅
- 指数退避（Exponential Backoff）：每次重试间隔翻倍，如 1s、2s、4s，避免雪崩
- `requests.adapters.HTTPAdapter`：可配置连接池大小、最大重试次数

---

## 四、爬虫入门：HTML 基础与 robots.txt

### 4.1 为什么需要它

爬虫的目标是从网页中提取数据，而网页的内容由 HTML（HyperText Markup Language，超文本标记语言）描述。不懂 HTML 结构，就无法精准定位到你要的数据。同时，爬虫不是法外之地——`robots.txt`（Robots Exclusion Protocol，机器人排除协议）是网站管理员声明"哪些页面可爬、哪些不可爬"的约定，遵守它是爬虫工程师的基本职业道德。

### 4.2 怎么用

**HTML 基础结构**：
```html
<html>
  <head><title>页面标题</title></head>
  <body>
    <div class="container">
      <h1>文章标题</h1>
      <p class="content">正文段落</p>
      <a href="https://example.com" id="link1">链接文字</a>
      <ul>
        <li>列表项 1</li>
        <li>列表项 2</li>
      </ul>
    </div>
  </body>
</html>
```

关键概念：
- 标签（Tag）：`<div>`、`<p>`、`<a>` 等，成对出现
- 属性（Attribute）：`class="container"`、`href="..."`、`id="link1"`
- 文本：标签之间的内容，如"文章标题"

**robots.txt 查看**：访问 `https://目标域名/robots.txt`，例如：
```
User-agent: *          # 对所有爬虫
Disallow: /admin/      # 禁止爬 /admin/ 路径
Allow: /public/        # 允许爬 /public/ 路径
Crawl-delay: 2         # 建议每次请求间隔 2 秒
```

Python 中可用 `urllib.robotparser` 解析：
```python
from urllib.robotparser import RobotFileParser
rp = RobotFileParser()
rp.set_url('https://example.com/robots.txt')
rp.read()
rp.can_fetch('MyCrawler', 'https://example.com/some/page')  # 返回 True/False
```

### 4.3 试一试

```python
import requests
from urllib.robotparser import RobotFileParser

# 1. 查看 quotes.toscrape.com 的 robots.txt
resp = requests.get('https://quotes.toscrape.com/robots.txt', timeout=5)
print(resp.text)  # 输出：robots.txt 内容（通常允许爬取，这是爬虫练习专用站）

# 2. 用 robotparser 检查某 URL 是否可爬
rp = RobotFileParser()  # 创建解析器
rp.set_url('https://quotes.toscrape.com/robots.txt')  # 指定 robots.txt
rp.read()  # 读取并解析
can_crawl = rp.can_fetch('MyCrawler', 'https://quotes.toscrape.com/')  # 检查
print(can_crawl)  # 输出：True  表示允许爬取

# 3. 获取网页 HTML（后续会用 BeautifulSoup 解析）
resp = requests.get('https://quotes.toscrape.com/', timeout=5)
print(resp.status_code)  # 输出：200
print(len(resp.text))  # 输出：约 1100-3000  HTML 内容长度

# 4. 观察返回的 HTML 片段（看结构）
html_snippet = resp.text[:500]
print(html_snippet)  # 输出：HTML 前 500 字符，能看到 <div class="quote"> 等结构
```

**预期输出**（具体 robots.txt 内容可能调整）：
```
User-agent: *
Allow: /

True
200
1100
<!DOCTYPE html>
...
```

### 4.4 ⚠️ 常见坑

- **坑 1：无视 robots.txt 直接爬** — 法律和道德风险。正确做法：爬取前先 `rp.can_fetch()` 检查，被禁止的路径坚决不爬。
- **坑 2：把整个 HTML 当字符串用正则提取数据** — HTML 嵌套结构复杂，正则容易误匹配、脆弱。正确做法：用 BeautifulSoup 等解析库，见下一节。
- **坑 3：以为 robots.txt 是强制约束** — 它是"君子协定"，技术上无法阻止你爬，但违规可能导致 IP 被封或法律纠纷。正确做法：把它当作硬性纪律来遵守。

### 4.5 进阶说明

- sitemap.xml：网站地图，列出所有页面 URL，是发现爬取目标的捷径
- HTML5 语义化标签：`<article>`、`<section>`、`<nav>`、`<header>`、`<footer>` 等，更易定位
- 浏览器开发者工具（F12）：审查元素、查看网络请求，是爬虫开发的必备技能

---

## 五、网页解析：BeautifulSoup 基础

### 5.1 为什么需要它

拿到 HTML 后，你需要从中提取数据——所有引言、所有商品价格、所有文章标题。手写字符串查找或正则既慢又易错。BeautifulSoup（bs4）是 Python 最流行的 HTML 解析库，能用标签名、CSS 选择器、属性等方式精确定位元素，几行代码完成正则几十行的工作。

### 5.2 怎么用

**安装**：`pip install beautifulsoup4`

**核心 API**：
```python
from bs4 import BeautifulSoup
soup = BeautifulSoup(html, 'html.parser')  # 创建解析对象
```

**查找方法**：
- `soup.find('tag')`：找第一个匹配的标签，返回单个 Tag 对象
- `soup.find_all('tag')`：找所有匹配的标签，返回列表
- `soup.find('tag', class_='xxx')`：按 class 属性筛选（注意是 `class_` 不是 `class`，因为 class 是 Python 关键字）
- `soup.find('tag', id='xxx')`：按 id 筛选
- `soup.select('css_selector')`：CSS 选择器，更强大

**提取数据**：
- `tag.text`：标签内所有文本（含子标签文本）
- `tag.get('href')` 或 `tag['href']`：取属性值
- `tag.string`：仅直接文本（无子标签时）

### 5.3 试一试

```python
import requests
from bs4 import BeautifulSoup  # 导入 BeautifulSoup

# 1. 获取 quotes.toscrape.com 首页（爬虫练习专用站）
resp = requests.get('https://quotes.toscrape.com/', timeout=5)
soup = BeautifulSoup(resp.text, 'html.parser')  # 解析 HTML

# 2. find：找第一条引言
first_quote = soup.find('div', class_='quote')  # 第一个 class="quote" 的 div
text = first_quote.find('span', class_='text').text  # 取引言文本
author = first_quote.find('small', class_='author').text  # 取作者
print(text)  # 输出："The world as we have created it..."（带引号）
print(author)  # 输出：Albert Einstein

# 3. find_all：找所有引言
quotes = soup.find_all('div', class_='quote')  # 所有引言 div
print(f'共找到 {len(quotes)} 条引言')  # 输出：共找到 10 条引言

# 4. 遍历提取所有引言和作者
for q in quotes:  # 遍历每条引言
    t = q.find('span', class_='text').text  # 引言文本
    a = q.find('small', class_='author').text  # 作者
    print(f'{a}: {t[:30]}...')  # 打印作者和引言前 30 字

# 5. CSS 选择器（更简洁）：select
tags = soup.select('.tag-item .tag')  # CSS 选择器：class=tag-item 下的 class=tag
print([t.text for t in tags])  # 输出：['change', 'deep-thoughts', ...] 标签列表

# 6. 提取链接属性
link = soup.find('li', class_='next').find('a')  # 找"下一页"链接
print(link.get('href'))  # 输出：/page/2/  取 href 属性值
```

**预期输出**（引言顺序固定）：
```
"The world as we have created it is a process of our thinking. This process cannot be changed by changing our thinking, but can be stopped from becoming all that we can be."
Albert Einstein
共找到 10 条引言
Albert Einstein: "The world as we have created it ...
...
['change', 'deep-thoughts', 'thinking', 'world']
/page/2/
```

### 5.4 ⚠️ 常见坑

- **坑 1：`class=` 写成 `class`** — Python 关键字冲突。正确做法：用 `class_='xxx'`（带下划线）。
- **坑 2：`find` 找不到返回 `None`，继续 `.text` 报 AttributeError** — 网页结构变化时常见。正确做法：先判断 `if tag is not None:` 再取属性，或用 `tag.text if tag else ''`。
- **坑 3：`tag.text` 包含所有后代文本** — 嵌套深时取到一堆多余文本。正确做法：只想要直接文本用 `tag.string`（但子标签存在时返回 None），或用 `tag.find(text=True, recursive=False)`。
- **坑 4：解析器选错** — 默认 `html.parser`，但遇到复杂页面可能解析不准。正确做法：装 `lxml`（`pip install lxml`），用 `BeautifulSoup(html, 'lxml')`，更快更准。

### 5.5 进阶说明

- `tag.parent / .children / .next_sibling`：遍历 DOM 树关系
- `tag.decompose()`：从树中删除节点（用于清理广告等无关元素）
- `tag.get_text(separator=' ', strip=True)`：批量提取文本并清理空白
- lxml 直接用 XPath：比 CSS 选择器更强大，适合复杂定位

---

## 六、翻页爬取

### 6.1 为什么需要它

真实数据通常分页展示——电商商品列表、新闻列表、博客文章。只爬首页只能拿到 10-20 条，要拿全数据必须翻页。翻页爬取的核心是"循环请求每一页 + 解析 + 判断终止条件"，这是从"单页练习"到"完整爬虫"的关键一步。

### 6.2 怎么用

**翻页策略**（按网站结构选择）：
1. **URL 规律翻页**：URL 含页码参数，如 `?page=2`、`/page/2/`，直接循环构造 URL
2. **"下一页"链接翻页**：每页有"Next"按钮，解析其 href 递归请求，直到无 Next
3. **API 接口翻页**：现代网站多用 AJAX，可直接调 API（更稳定，需抓包分析）

**终止条件**：
- 解析不到"下一页"链接 → 到最后一页
- 页面内容为空 → 无更多数据
- 设定最大页数防止死循环（兜底）

**核心模板**：
```python
base_url = 'https://quotes.toscrape.com/page/{}/'
for page in range(1, 100):  # 兜底最大 100 页
    url = base_url.format(page)
    resp = requests.get(url)
    # 解析数据...
    if 无数据:
        break  # 终止
```

### 6.3 试一试

```python
import requests
from bs4 import BeautifulSoup
import time

all_quotes = []  # 收集所有页的引言
base_url = 'https://quotes.toscrape.com/page/{}/'  # URL 模板，{} 是页码占位符

for page in range(1, 11):  # 爬取前 10 页（兜底上限）
    url = base_url.format(page)  # 构造当前页 URL
    print(f'正在爬取第 {page} 页：{url}')

    resp = requests.get(url, timeout=5)  # 请求当前页
    soup = BeautifulSoup(resp.text, 'html.parser')  # 解析

    quotes = soup.find_all('div', class_='quote')  # 当前页所有引言

    # 终止条件 1：当前页无引言，说明到末尾
    if not quotes:
        print('已到最后一页，停止爬取')
        break  # 跳出循环

    # 提取每条引言
    for q in quotes:
        text = q.find('span', class_='text').text  # 引言文本
        author = q.find('small', class_='author').text  # 作者
        all_quotes.append({'text': text, 'author': author})  # 收集

    # 终止条件 2：检查是否有"下一页"
    next_btn = soup.find('li', class_='next')  # 找"下一页"按钮
    if not next_btn:
        print('没有"下一页"按钮，已是最后一页')
        break  # 跳出

    time.sleep(1)  # 礼貌等待 1 秒，避免给服务器压力

print(f'\n共爬取 {len(all_quotes)} 条引言')  # 输出：共爬取 100 条引言（10 页 x 10 条）
print('前 3 条：')
for q in all_quotes[:3]:
    print(f"  {q['author']}: {q['text'][:40]}...")
```

**预期输出**：
```
正在爬取第 1 页：https://quotes.toscrape.com/page/1/
正在爬取第 2 页：https://quotes.toscrape.com/page/2/
...
正在爬取第 10 页：https://quotes.toscrape.com/page/10/
没有"下一页"按钮，已是最后一页

共爬取 100 条引言
前 3 条：
  Albert Einstein: "The world as we have created it is a proc...
  Marilyn Monroe: "It is not a lack of love, but a lack of ...
  Albert Einstein: "There are only two ways to live your li...
```

### 6.4 ⚠️ 常见坑

- **坑 1：不设终止条件导致死循环** — 网站结构变化或 URL 规律失效时无限循环。正确做法：必须设"无数据 break"+"无下一页 break"+"最大页数兜底"三重保险。
- **坑 2：翻页太快被ban IP** — 连续高速请求会触发反爬。正确做法：每页 `time.sleep(1-3)`，高峰期更慢。
- **坑 3：页码跳跃或缺失** — 有些网站页码不连续（如删除了某些页）。正确做法：基于"下一页"链接翻页而非纯页码，更鲁棒。
- **坑 4：未处理请求失败** — 中途某页请求失败整个爬虫崩溃。正确做法：每页请求包 try/except，失败时重试或跳过并记录。

### 6.5 进阶说明

- 并发翻页：用 `concurrent.futures.ThreadPoolExecutor` 多线程翻页，速度快 3-5 倍
- 进度持久化：每爬一页就把数据写入文件，崩溃可断点续爬
- 增量爬取：记录已爬页码/数据 ID，下次只爬新的

---

## 七、数据存储：保存为 CSV/JSON

### 7.1 为什么需要它

爬下来的数据存在 `list` 里，程序一关就没了。要做后续分析、可视化、机器学习，必须持久化到文件。两种最常用格式：CSV（逗号分隔，Excel 能直接打开，适合表格数据）和 JSON（结构化，支持嵌套，适合 API 数据）。选对格式能让下游处理事半功倍。

### 7.2 怎么用

**JSON 存储**：
- `json.dump(obj, f, ensure_ascii=False, indent=2)`：写文件，`ensure_ascii=False` 保留中文
- `json.load(f)`：读文件

**CSV 存储**（用标准库 `csv`）：
- `csv.DictWriter(f, fieldnames=[...])`：按字典写，最方便
- `csv.writer(f)`：按行写

### 7.3 试一试

```python
import csv
import json

# 模拟爬取到的数据（实际从上一节的 all_quotes 来）
quotes_data = [
    {'text': 'Life is what happens when you are making other plans.',
     'author': 'John Lennon',
     'tags': ['life', 'planning']},
    {'text': 'The only limit to our realization of tomorrow is our doubt of today.',
     'author': 'Franklin D. Roosevelt',
     'tags': ['doubt', 'future']},
]

# 1. 存为 JSON（保留嵌套结构，如 tags 列表）
with open('quotes.json', 'w', encoding='utf-8') as f:  # 用 utf-8 编码
    json.dump(quotes_data, f, ensure_ascii=False, indent=2)
    # ensure_ascii=False 保留中文不转义
    # indent=2 美化缩进，便于阅读
print('已保存为 quotes.json')

# 读取 JSON 验证
with open('quotes.json', 'r', encoding='utf-8') as f:
    loaded = json.load(f)
print(f'读回 {len(loaded)} 条数据')  # 输出：读回 2 条数据
print(loaded[0]['author'])  # 输出：John Lennon

# 2. 存为 CSV（扁平结构，tags 用逗号连接）
csv_file = 'quotes.csv'
fieldnames = ['text', 'author', 'tags']  # CSV 列名

with open(csv_file, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)  # 创建字典写入器
    writer.writeheader()  # 写表头
    for q in quotes_data:
        # CSV 不支持嵌套，把 tags 列表转成逗号字符串
        row = {
            'text': q['text'],
            'author': q['author'],
            'tags': ','.join(q['tags'])  # ['life','planning'] -> 'life,planning'
        }
        writer.writerow(row)  # 写一行
print('已保存为 quotes.csv')

# 读取 CSV 验证
with open(csv_file, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)  # 字典读取器
    for row in reader:
        print(f"{row['author']}: {row['text'][:30]}...")
```

**预期输出**：
```
已保存为 quotes.json
读回 2 条数据
John Lennon
已保存为 quotes.csv
John Lennon: Life is what happens when you ar...
Franklin D. Roosevelt: The only limit to our r...
```

### 7.4 ⚠️ 常见坑

- **坑 1：JSON 中文乱码** — 默认 `ensure_ascii=True` 会把中文转成 `\uXXXX`。正确做法：`json.dump(..., ensure_ascii=False)`。
- **坑 2：CSV 写入多空行** — Windows 下不指定 `newline=''` 会每行多一个空行。正确做法：`open(..., newline='')`。
- **坑 3：CSV 编码问题导致 Excel 打开乱码** — Excel 默认用 GBK 识别 CSV，UTF-8 文件中文乱码。正确做法：保存为 `utf-8-sig`（带 BOM），Excel 能正确识别。
- **坑 4：CSV 嵌套字段处理不当** — tags 是列表，直接写会变成 `"['life', 'planning']"` 字符串。正确做法：用 `','.join()` 展平，或存 JSON。

### 7.5 进阶说明

- `pandas.DataFrame.to_csv()` / `to_json()`：更强大的存储接口，支持多种格式
- SQLite：轻量级数据库，单文件，适合中等规模爬虫数据（百万级以内）
- MongoDB：文档型数据库，适合存储结构不固定的爬虫数据

---

## 八、反爬应对基础

### 8.1 为什么需要它

网站为了保护数据和服务器，会部署各种反爬措施：检查 User-Agent（识别非浏览器请求）、检查 Referer（来源页）、限制单 IP 请求频率、用验证码、动态渲染（JS 加载数据）。理解这些基础反爬手段及应对方式，能让你的爬虫更稳定。但请注意：应对反爬的目的是"正常获取公开数据"，而非"绕过网站安全机制做恶意行为"。

### 8.2 怎么用

**基础反爬应对 4 件套**：

1. **User-Agent 伪装**：默认 `python-requests/2.x.x` 会被很多网站拦截，伪装成浏览器 UA
2. **Referer 设置**：模拟"从某页面点击过来"，部分网站检查 Referer 防盗链
3. **请求间隔**：`time.sleep()` 控制频率，礼貌爬取
4. **代理 IP**：用代理池轮换 IP，避免单 IP 被封（进阶，需谨慎）

### 8.3 试一试

```python
import requests
import time
import random

# 1. User-Agent 伪装
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://www.google.com/',  # 模拟从 Google 搜索过来
}

resp = requests.get('https://httpbin.org/headers', headers=HEADERS, timeout=5)
print(resp.json()['headers']['User-Agent'][:50])
# 输出：Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...

# 2. 多 UA 轮换（避免单一 UA 被识别）
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0',
]
ua = random.choice(USER_AGENTS)  # 随机选一个
resp = requests.get('https://httpbin.org/headers', headers={'User-Agent': ua})
print(resp.json()['headers']['User-Agent'][:30])  # 输出：随机选中的 UA 前 30 字

# 3. 请求间隔（礼貌爬取模板）
def polite_fetch(url, retries=3):
    """带随机间隔的礼貌请求"""
    for attempt in range(retries):
        try:
            headers = {'User-Agent': random.choice(USER_AGENTS)}  # 随机 UA
            resp = requests.get(url, headers=headers, timeout=5)
            resp.raise_for_status()
            time.sleep(random.uniform(1, 3))  # 随机等 1-3 秒，模拟人类
            return resp
        except Exception as e:
            print(f'第 {attempt+1} 次失败：{e}')
            time.sleep(2)
    return None

result = polite_fetch('https://httpbin.org/get')
print(result.status_code if result else '失败')  # 输出：200

# 4. 代理 IP（概念演示，实际代理需购买或自建）
proxies = {
    'http': 'http://your-proxy-ip:port',  # 替换为真实代理
    'https': 'http://your-proxy-ip:port',
}
# resp = requests.get('https://httpbin.org/ip', proxies=proxies, timeout=5)
# print(resp.json())  # 输出：{'origin': '代理IP'}（而非本机 IP）
print('代理 IP 概念演示，需配置真实代理才能运行')
```

**预期输出**：
```
Mozilla/5.0 (Windows NT 10.0; Win64; x64) 
Mozilla/5.0 (Windows NT 10.0;
200
代理 IP 概念演示，需配置真实代理才能运行
```

### 8.4 ⚠️ 常见坑

- **坑 1：UA 固定不变被识别** — 单一 UA 高频请求会被统计识别。正确做法：维护 UA 池随机选，或用 `fake_useragent` 库。
- **坑 2：间隔太短触发频率限制** — 0.1 秒一次必被ban。正确做法：至少 1-3 秒，加随机抖动 `random.uniform(1, 3)`。
- **坑 3：滥用代理 IP 做恶意行为** — 用免费代理池攻击网站是违法的。正确做法：仅用代理应对合理的反爬限制，控制频率，遵守 robots.txt。
- **坑 4：忽视 Cookie 反爬** — 有些网站要求带特定 Cookie 才返回真数据。正确做法：用 Session 自动积累 Cookie，或手动分析关键 Cookie。

### 8.5 进阶说明

- 验证码识别：`ddddocr`（开源 OCR）、打码平台（付费）
- 动态渲染页面：用 `selenium` 或 `playwright` 模拟真实浏览器，应对 JS 加载
- 分布式爬虫：Scrapy + Redis，多机协同，IP 轮换
- 注意：进阶反爬手段需在合法合规前提下使用

---

## ✅ 你已经学会了什么

- [ ] 我能说出 Requests 相比 urllib 的优势，并能根据场景选型
- [ ] 我知道爬虫的法律道德底线：遵守 robots.txt、仅爬公开数据、控制频率
- [ ] 我能用 `requests.get / post` 发起 GET/POST 请求，并正确传递 `params` 和 `data/json`
- [ ] 我能区分 Response 对象的 `status_code / text / json / content` 用途
- [ ] 我会用 `Session` 保持会话，自动管理 Cookie，并知道用 `with` 自动关闭
- [ ] 我能给请求设置 `timeout`，并能捕获 `Timeout / ConnectionError / HTTPError`
- [ ] 我会写带重试的请求封装函数
- [ ] 我了解 HTML 基本结构（标签、属性、文本），能读懂简单网页
- [ ] 我能用 `urllib.robotparser` 检查某 URL 是否可爬
- [ ] 我能用 BeautifulSoup 的 `find / find_all / select` 定位元素
- [ ] 我能提取标签的 `.text` 文本和 `.get('href')` 属性
- [ ] 我知道 `class_` 带下划线的原因，并会处理 `find` 返回 None 的情况
- [ ] 我能实现翻页爬取，知道三种终止条件，并会设最大页数兜底
- [ ] 我能把爬取数据存为 JSON（`ensure_ascii=False`）和 CSV（`newline=''`）
- [ ] 我知道 CSV 中文乱码要用 `utf-8-sig` 编码
- [ ] 我会设置 User-Agent 和 Referer 应对基础反爬
- [ ] 我会用 `time.sleep(random.uniform(1, 3))` 做礼貌请求间隔
- [ ] 我了解代理 IP 的概念，并知道其使用边界

---

## 📚 延伸阅读

- **想深入了解**：
  - Requests 官方文档：搜索 "requests docs"
  - BeautifulSoup 文档：搜索 "beautifulsoup crummy"
  - 爬虫综合教程：搜索 "Web Scraping with Python"（书）
- **进阶主题**：
  - Selenium / Playwright：应对 JS 动态渲染页面
  - Scrapy：成熟分布式爬虫框架
  - aiohttp / httpx：异步爬虫，高并发场景
  - pyquery / lxml + XPath：其他 HTML 解析方案
  - ddddocr：开源验证码识别
- **相关知识点**：
  - 正则表达式（re 模块）：文本提取的瑞士军刀
  - pandas：爬虫数据的下游分析
  - 数据库（SQLite/MongoDB）：大规模数据存储
- **实战方向**：
  - 价格监控爬虫（电商商品历史价格）
  - 新闻聚合爬虫（多源新闻汇总）
  - 招聘数据爬虫（岗位市场分析）
  - 学术论文爬虫（知网/Google Scholar 元数据，注意版权）
- **法律与道德参考**：
  - 中国《网络安全法》《数据安全法》《个人信息保护法》
  - 网站 Terms of Service（服务条款）
  - robots.txt 协议规范（RFC 9309）
