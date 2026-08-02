# 异步 IO 与协程（asyncio & Aiohttp）

> 📌 **适用版本**：Python 3.10+（async/await 自 3.5 起，`asyncio.run` 自 3.7 起）
> 📖 **前置要求**：建议先看 python_concurrency.md（理解线程/进程与 GIL）、python_decorator.md（理解 `@` 语法）、python_generator.md（理解生成器与 `yield`）。

---

## 一、为什么需要它

> 💡 **为什么需要协程（Coroutine）？**
> 假设你要爬 1000 个网页。用多线程：开 1000 个线程不现实（系统撑不住），开 50 个线程池要 20 批，加上线程切换开销，未必快。用协程：**单线程内**通过事件循环（Event Loop）在 1000 个任务间快速切换，IO 等待时不阻塞，能轻松并发上万路 IO。协程是"用同步的写法写异步"，没有回调地狱，没有线程切换开销，是现代 Python 高并发 IO 的首选方案。

### 1.1 协程 vs 线程 vs 进程：定位对比（全局要求 #10）

| 维度 | 协程（asyncio） | 多线程 | 多进程 |
|------|----------------|--------|--------|
| **并发模型** | 单线程事件循环 | 多线程抢占式 | 多进程独立 GIL |
| **适用场景** | 海量 IO 并发（爬虫、聊天服务器、API 网关） | 中等量 IO（几十到几百） | CPU 密集 |
| **切换成本** | 极低（用户态，纳秒级） | 中等（内核态，微秒级） | 高（进程切换，毫秒级） |
| **内存占用** | 极小（KB 级/协程） | 中（MB 级/线程） | 大（数十 MB/进程） |
| **最大并发数** | 上万 | 几百到一千 | 几十 |
| **GIL 影响** | 单线程无 GIL 问题，但也不能用多核 | 受 GIL 限制 | 不受 GIL 限制 |
| **数据安全** | 默认安全（单线程，无竞态） | 需加锁 | 默认安全 |
| **写法** | async/await（需要全链路异步） | 普通函数 | 普通函数 |
| **生态限制** | 必须用异步库（aiohttp、aiomysql…） | 同步库即可 | 同步库即可 |
| **调试难度** | 较高（报错栈在协程间跳跃） | 中等 | 较高 |

**关键权衡**：协程的代价是"传染性"——一旦用 async，整个调用链都要 async，否则会阻塞事件循环。这是协程最大的工程负担。

---

## 二、演进史：从生成器到 async/await

理解协程的最佳路径是顺着它的演进史走一遍。现代 `async/await` 不是凭空出现的，它经历了三个阶段。

### 2.1 阶段一：生成器（yield）做协程

Python 2.2 引入生成器，原本只是用来"惰性产出数据"。但人们发现 `yield` 能**暂停函数执行**，这正好是协程的核心特性。

```python
# 一点一例：用生成器模拟协程
def simple_coroutine():
    print("[协程] 启动")
    x = yield         # 暂停，等待外部 send 值
    print(f"[协程] 收到: {x}")
    y = yield x * 2   # 再暂停
    print(f"[协程] 收到: {y}")

c = simple_coroutine()
next(c)               # 预激，运行到第一个 yield，预期输出: [协程] 启动
result = c.send(10)   # 把 10 喂给 x，运行到第二个 yield
print(f"返回: {result}")  # 预期输出: 返回: 20
c.send(20)            # 把 20 喂给 y，运行到底
# 预期输出: [协程] 收到: 10
# 返回: 20
# [协程] 收到: 20
# StopIteration
```

**洞察**：`yield` 不仅能"吐出"值，还能"接收"值——这就是协程的雏形。但写起来很别扭，需要手动 `next()` 预激。

### 2.2 阶段二：yield from（Python 3.3）

`yield from` 让生成器能委托给另一个生成器，是协程组合的基础：

```python
# 一点一例：yield from 委托
def sub_gen():
    yield "A"
    yield "B"

def main_gen():
    yield "开始"
    yield from sub_gen()    # 委托给 sub_gen
    yield "结束"

for item in main_gen():
    print(item)
# 预期输出:
# 开始
# A
# B
# 结束
```

`yield from` 还会自动处理 `send()`、`throw()` 的传递，是 `await` 的直接前身。事实上，在 Python 3.5 之前，`asyncio` 就是基于 `yield from` 写的。

### 2.3 阶段三：async/await（Python 3.5+）

`async/await` 是 `yield from` 的语法糖，但语义更明确——一眼能看出这是协程：

```python
# 一点一例：第一个 async 函数
import asyncio

async def hello():              # async def 定义协程函数
    print("hello")
    await asyncio.sleep(1)      # await 挂起，等异步操作完成
    print("world")

# 调用协程函数返回协程对象，不会立即执行
print(hello())   # 预期输出: <coroutine object hello at 0x...>

# 必须由事件循环调度执行
asyncio.run(hello())
# 预期输出:
# hello
# （停顿 1 秒）
# world
```

**关键认知**：
- `async def` 定义的是**协程函数**，调用它返回**协程对象**（不执行）
- `await` 只能在 `async def` 函数内使用
- 协程必须由事件循环（`asyncio.run`）调度才会执行

---

## 三、事件循环：协程的发动机

事件循环（Event Loop）是 asyncio 的心脏。它的工作很简单：不断检查"哪些协程可以跑了"，跑到它们再次 await，然后切下一个。

### 3.1 手动理解事件循环

```python
# 一点一例：理解事件循环的调度
import asyncio
import time

async def task(name, delay):
    print(f"[{name}] 开始，等 {delay}s")
    await asyncio.sleep(delay)    # 非阻塞等待，把控制权还给事件循环
    print(f"[{name}] 完成")
    return name

async def main():
    start = time.time()
    # 三个任务并发执行
    results = await asyncio.gather(
        task("A", 1),
        task("B", 2),
        task("C", 1),
    )
    print(f"结果: {results}, 耗时: {time.time()-start:.2f}s")

asyncio.run(main())
# 预期输出：
# [A] 开始，等 1s
# [B] 开始，等 2s
# [C] 开始，等 1s
# [A] 完成
# [C] 完成
# [B] 完成
# 结果: ['A', 'B', 'C'], 耗时: 2.00s    ← 总耗时等于最长任务，不是总和 4s
```

**为什么总耗时是 2s 而不是 4s？** 因为 `await asyncio.sleep` 不阻塞线程，只是告诉事件循环"我等会儿再来"，事件循环立刻去调度别的任务。这就是并发的本质。

### 3.2 asyncio.gather vs create_task

```python
# 一点一例：create_task 显式调度
import asyncio

async def work(n):
    await asyncio.sleep(0.5)
    return n * n

async def main():
    # 方式一：gather（最常用）
    results = await asyncio.gather(work(1), work(2), work(3))
    print(f"gather: {results}")   # 预期输出: gather: [1, 4, 9]

    # 方式二：create_task + await
    t1 = asyncio.create_task(work(10))
    t2 = asyncio.create_task(work(20))
    # 这两个任务已经开始并发跑了
    r1, r2 = await t1, await t2
    print(f"create_task: {r1}, {r2}")   # 预期输出: create_task: 100, 400

asyncio.run(main())
```

**区别**：
- `gather`：简单批量，按顺序返回结果
- `create_task`：任务立即开始调度，可单独 await、cancel

---

## 四、试一试：协程基础实战

### 实战 1：并发计时器

```python
# 一点一例：3 个定时器并发
import asyncio

async def ticker(name, interval, count):
    for i in range(count):
        await asyncio.sleep(interval)
        print(f"[{name}] tick {i+1}")

async def main():
    await asyncio.gather(
        ticker("Fast", 0.5, 4),
        ticker("Slow", 1.0, 2),
    )
    print("全部完成")

asyncio.run(main())
# 预期输出（交错出现）：
# [Fast] tick 1
# [Fast] tick 2
# [Slow] tick 1
# [Fast] tick 3
# [Fast] tick 4
# [Slow] tick 2
# 全部完成
# 总耗时约 2s
```

### 实战 2：超时控制

```python
# 一点一例：用 asyncio.wait_for 设置超时
import asyncio

async def slow_operation():
    await asyncio.sleep(10)
    return "完成"

async def main():
    try:
        # 等 1 秒，超时就抛 TimeoutError
        result = await asyncio.wait_for(slow_operation(), timeout=1.0)
        print(result)
    except asyncio.TimeoutError:
        print("超时了！")   # 预期输出: 超时了！

asyncio.run(main())
```

### 实战 3：取消任务

```python
# 一点一例：取消正在运行的协程
import asyncio

async def long_running():
    try:
        await asyncio.sleep(10)
        return "完成"
    except asyncio.CancelledError:
        print("被取消了，清理资源...")
        raise   # 取消异常要继续抛出，不要吞掉

async def main():
    task = asyncio.create_task(long_running())
    await asyncio.sleep(0.5)
    task.cancel()              # 发起取消
    try:
        await task
    except asyncio.CancelledError:
        print("主协程感知到取消")   # 预期输出: 被取消了，清理资源...
                                       # 主协程感知到取消

asyncio.run(main())
```

---

## 五、Aiohttp：协程实战——异步爬虫

### 5.1 为什么用 Aiohttp

`requests` 是同步库，调用时会阻塞整个线程。在协程里用 `requests`，**会阻塞事件循环**，等于自废武功。`aiohttp` 是异步版的 requests，能和 asyncio 完美配合。

> 💡 **为什么需要 aiohttp？**
> 同步库（requests、urllib）在协程里是"毒药"——它们会阻塞事件循环，让所有协程一起卡住。一旦你用了 asyncio，整个 IO 调用链都必须是异步的：HTTP 用 aiohttp、数据库用 aiomysql/aiopg、Redis 用 aioredis。

### 5.2 最简异步爬虫

```python
# 一点一例：aiohttp 抓取单个页面
import asyncio
import aiohttp

async def fetch(session, url):
    async with session.get(url) as resp:        # 异步 GET
        return await resp.text()                 # 异步读响应体

async def main():
    async with aiohttp.ClientSession() as session:   # 复用 session
        html = await fetch(session, "https://www.example.com")
        print(f"抓到 {len(html)} 字符")

asyncio.run(main())
# 预期输出: 抓到 1256 字符（具体长度随网站）
```

**注意**：`aiohttp.ClientSession` 是昂贵对象，一个程序里通常只创建一次并复用，不要每次请求都新建。

### 5.3 并发爬取多个 URL

```python
# 一点一例：并发爬取 5 个 URL
import asyncio
import aiohttp
import time

urls = [
    "https://www.example.com",
    "https://www.python.org",
    "https://www.github.com",
    "https://www.google.com",
    "https://www.wikipedia.org",
]

async def fetch(session, url):
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
        return url, resp.status, len(await resp.text())

async def main():
    start = time.time()
    async with aiohttp.ClientSession() as session:
        tasks = [fetch(session, url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
    for r in results:
        if isinstance(r, Exception):
            print(f"失败: {r}")
        else:
            print(f"{r[0]}: status={r[1]}, {r[2]} 字符")
    print(f"总耗时: {time.time()-start:.2f}s")

asyncio.run(main())
# 预期输出（5 个 URL 并发，总耗时约 1-2s 而非 5-10s）：
# https://www.example.com: status=200, 1256 字符
# https://www.python.org: status=200, 50000 字符
# ...
# 总耗时: 1.23s
```

### 5.4 限制并发数：Semaphore

爬 1000 个 URL 不能一次性全发出去（服务器会封你、本机 socket 会耗尽）。用 `asyncio.Semaphore` 限流：

```python
# 一点一例：Semaphore 限制并发到 10
import asyncio
import aiohttp

async def fetch(session, url, sem):
    async with sem:    # 超过并发数就等待
        async with session.get(url) as resp:
            return await resp.text()

async def main():
    sem = asyncio.Semaphore(10)    # 最多 10 个并发
    urls = [f"https://www.example.com/?p={i}" for i in range(100)]
    async with aiohttp.ClientSession() as session:
        tasks = [fetch(session, url, sem) for url in urls]
        results = await asyncio.gather(*tasks)
    print(f"完成 {len(results)} 个请求")

asyncio.run(main())
```

### 5.5 完整实战：异步爬虫对比同步爬虫

```python
# 一点一例：同步 vs 异步爬虫性能对比
import asyncio
import time
import aiohttp
import urllib.request

URLS = ["https://www.example.com"] * 20

# 同步版
def sync_crawl():
    start = time.time()
    for url in URLS:
        with urllib.request.urlopen(url, timeout=10) as r:
            _ = r.read()
    return time.time() - start

# 异步版
async def fetch(session, url):
    async with session.get(url) as r:
        return await r.read()

async def async_crawl():
    start = time.time()
    async with aiohttp.ClientSession() as session:
        await asyncio.gather(*[fetch(session, u) for u in URLS])
    return time.time() - start

if __name__ == "__main__":
    t1 = sync_crawl()
    t2 = asyncio.run(async_crawl())
    print(f"同步: {t1:.2f}s")
    print(f"异步: {t2:.2f}s")
    print(f"加速比: {t1/t2:.1f}x")
# 预期输出（20 个请求）：
# 同步: 4.20s
# 异步: 0.35s
# 加速比: 12.0x
```

**这就是协程的威力**：单线程，无锁，加速 10 倍以上。

---

## 六、⚠️ 常见坑

### 坑 1：在协程里调用同步阻塞函数

**反例**：

```python
# 错误：在协程里用 requests，会阻塞事件循环
import requests
import asyncio

async def bad_crawl():
    resp = requests.get("https://www.example.com")   # 阻塞！
    return resp.text

async def main():
    await asyncio.gather(bad_crawl(), bad_crawl(), bad_crawl())
    # 三个请求会串行执行，毫无并发效果

asyncio.run(main())
```

**原因**：`requests.get` 是同步阻塞调用，它跑的时候事件循环被冻住，其他协程动不了。

**正确做法**：用 `aiohttp` 等异步库。如果非要用同步库，用 `asyncio.to_thread`（Python 3.9+）把它丢到线程池：

```python
# 正确：用 to_thread 包装同步函数
import requests
import asyncio

async def good_crawl(url):
    return await asyncio.to_thread(requests.get, url)

async def main():
    results = await asyncio.gather(
        good_crawl("https://www.example.com"),
        good_crawl("https://www.python.org"),
    )

asyncio.run(main())
```

### 坑 2：忘记 await，协程没执行

**现象**：

```python
async def work():
    await asyncio.sleep(1)
    print("done")

async def main():
    work()    # 没加 await！返回协程对象但不执行
    print("main 结束")

asyncio.run(main())
# 预期输出: main 结束
# RuntimeWarning: coroutine 'work' was never awaited
```

**原因**：调用 `async def` 函数只产生协程对象，必须 `await` 或 `create_task` 才会执行。

**正确做法**：`await work()` 或 `asyncio.create_task(work())`。Python 3.11+ 会给出更明确的错误提示。

### 坑 3：在 async 函数外用 await

```python
# 错误：await 只能在 async 函数内
async def foo():
    return 1

result = await foo()    # SyntaxError: 'await' outside async function
```

**正确做法**：把代码包进 `async def main()`，然后用 `asyncio.run(main())`。

### 坑 4：直接 await 协程而非 create_task 导致串行

**反例**：

```python
# 错误：顺序 await，没有并发
async def main():
    start = time.time()
    r1 = await fetch(session, url1)   # 等 1s
    r2 = await fetch(session, url2)   # 再等 1s
    r3 = await fetch(session, url3)   # 再等 1s
    # 总耗时 3s，毫无并发！
```

**正确做法**：用 `gather` 或 `create_task`：

```python
# 正确：gather 并发
async def main():
    r1, r2, r3 = await asyncio.gather(
        fetch(session, url1),
        fetch(session, url2),
        fetch(session, url3),
    )
    # 总耗时 1s
```

### 坑 5：@asyncio.coroutine 已废弃

**过时写法**：

```python
# Python 3.4 写法（已废弃）
@asyncio.coroutine
def old_coroutine():
    yield from asyncio.sleep(1)
```

> ⚠️ **过时标注**：`@asyncio.coroutine` 装饰器自 Python 3.8 起废弃，3.11 起移除。看到老代码用这种写法，知道是协程即可，新代码必须用 `async def`。

### 坑 6：异常被 gather 吞掉

默认情况下，`gather` 里某个任务抛异常会向上传播，但其他任务的结果会丢失。要拿到所有结果（包括异常）：

```python
# 正确：return_exceptions=True
results = await asyncio.gather(*tasks, return_exceptions=True)
for r in results:
    if isinstance(r, Exception):
        print(f"任务失败: {r}")
    else:
        print(f"任务成功: {r}")
```

### 坑 7：事件循环嵌套

```python
# 错误：在已有事件循环里再 run
async def main():
    asyncio.run(some_coroutine())   # RuntimeError: asyncio.run() cannot be called from a running event loop

# 正确：直接 await
async def main():
    await some_coroutine()
```

### 坑 8：Jupyter / IPython 中的事件循环冲突

Jupyter 已经在跑一个事件循环，`asyncio.run()` 会报错。在 notebook 里直接 `await coroutine()` 即可，或用 `nest_asyncio` 补丁。

---

## 七、📖 知识扩展

### 7.1 asyncio.TaskGroup（Python 3.11+，推荐）

更现代的任务管理方式，异常处理更干净：

```python
# 一点一例：TaskGroup
import asyncio

async def work(n):
    await asyncio.sleep(0.5)
    return n * 2

async def main():
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(work(1))
        t2 = tg.create_task(work(2))
        t3 = tg.create_task(work(3))
    # 退出 with 块时所有任务已完成
    print(t1.result(), t2.result(), t3.result())   # 预期输出: 2 4 6

asyncio.run(main())
```

TaskGroup 的优势：任何任务出错会自动取消其他任务，比 gather 更安全。

### 7.2 异步迭代器（async for）

```python
# 一点一例：异步生成器
import asyncio

async def async_range(n):
    for i in range(n):
        await asyncio.sleep(0.1)
        yield i

async def main():
    async for x in async_range(3):
        print(x)
# 预期输出（每 0.1s 一个）:
# 0
# 1
# 2
```

### 7.3 asyncio.Queue：协程间通信

```python
# 一点一例：异步生产者-消费者
import asyncio

async def producer(q):
    for i in range(5):
        await asyncio.sleep(0.1)
        await q.put(f"商品{i}")
    await q.put(None)   # 哨兵

async def consumer(q):
    while True:
        item = await q.get()
        if item is None:
            break
        print(f"消费: {item}")

async def main():
    q = asyncio.Queue()
    await asyncio.gather(producer(q), consumer(q))

asyncio.run(main())
# 预期输出:
# 消费: 商品0
# 消费: 商品1
# 消费: 商品2
# 消费: 商品3
# 消费: 商品4
```

### 7.4 协程 vs 线程的本质区别

| 本质 | 协程 | 线程 |
|------|------|------|
| 调度者 | 用户态（事件循环） | 内核 |
| 切换时机 | 只在 await 点（协作式） | 任意时刻（抢占式） |
| 是否需要锁 | 默认不需要（单线程） | 需要 |
| 阻塞影响 | 一个阻塞全盘卡死 | 只卡一个线程 |

**关键差异**：协程是**协作式**的——它只在 `await` 时让出 CPU。如果你在协程里写了个 `while True: pass`，整个事件循环会被卡死，所有协程都动不了。线程是**抢占式**的，操作系统会强制切换。

这一点衍生出一个重要的工程结论：**协程对"CPU 友好度"要求极高**。即使你不写死循环，只要在协程里做了一点点纯计算（比如解析一个超大 JSON、跑了一个复杂正则），事件循环也会被卡住，其他协程的响应延迟会飙升。解决办法是用 `asyncio.to_thread` 把重计算丢到线程池，或者干脆用进程池。

另一个常被忽略的差异是**调试体验**。线程崩溃时栈跟踪很清晰，协程崩溃时栈跟踪会在事件循环和协程之间跳跃，初学者很难定位。Python 3.8+ 提供了 `asyncio.get_event_loop().set_debug(True)` 或环境变量 `PYTHONASYNCIODEBUG=1` 来开启调试模式，会打印慢回调警告、未关闭的协程等。生产环境排查协程问题前，先开调试模式能省一半时间。

### 7.5 为什么协程能"同时"处理上万连接

这是一个初学者最常困惑的问题：单线程怎么同时处理上万连接？答案藏在"同时"这个词的歧义里。

对操作系统而言，一个 socket 连接在"等待数据"时是不占 CPU 的，它只是占了一个文件描述符（File Descriptor）和一点内核缓冲区。事件循环做的事是：用 `select`/`epoll`/`kqueue` 这样的系统调用，**一次性问操作系统"我这几千个 socket 里哪些有数据了"**，然后只对有数据的那些跑对应的协程代码。没有数据的连接完全不消耗 CPU。

所以"同时处理上万连接"的真相是：**上万连接同时在等待，但同一时刻只有少数在跑代码**。CPU 处理那些"刚好有数据"的连接，处理完就立刻切到下一个。这就是为什么协程能扛住 C10k 甚至 C100k——瓶颈是内存和文件描述符上限，不是 CPU。

---

## 八、📖 知识扩展：异步生态全景

| 用途 | 同步库（勿在协程用） | 异步库（推荐） |
|------|---------------------|----------------|
| HTTP | requests | aiohttp / httpx |
| 数据库 MySQL | pymysql | aiomysql |
| 数据库 PostgreSQL | psycopg2 | asyncpg |
| Redis | redis-py | redis.asyncio（官方） |
| 文件 IO | open | aiofiles |
| Shell 命令 | subprocess | asyncio.create_subprocess_exec |
| WebSocket | websocket-client | websockets |

> 💡 **工程建议**：如果你的项目以 CPU 密集为主，别强行上 asyncio——协程解决的是 IO 并发，CPU 并发用多进程。混合场景可以"进程池 + 协程"组合：每个进程跑一个事件循环。

---

## 九、总结：什么时候用什么

```
任务类型？
├─ CPU 密集 → multiprocessing（见 python_concurrency.md）
├─ IO 密集
│   ├─ 并发量 < 100 → threading（见 python_concurrency.md）
│   ├─ 并发量 100~10000 → asyncio + aiohttp
│   └─ 并发量 > 10000 → asyncio + 限流（Semaphore）+ 连接池
└─ CPU + IO 混合 → 进程池跑 CPU，每个进程内 asyncio 跑 IO
```

---

## ✅ 你已经学会了什么

- [ ] 理解协程的演进：生成器 → yield from → async/await
- [ ] 能解释事件循环（Event Loop）的工作原理
- [ ] 会用 `async def`、`await`、`asyncio.run`
- [ ] 会用 `asyncio.gather` 并发多个协程
- [ ] 会用 `asyncio.create_task` 显式调度任务
- [ ] 会用 `asyncio.wait_for` 做超时控制
- [ ] 会用 `asyncio.Semaphore` 限制并发数
- [ ] 能用 aiohttp 写异步爬虫
- [ ] 知道在协程里不能用同步阻塞库（如 requests）
- [ ] 知道 `@asyncio.coroutine` 已废弃
- [ ] 能横向对比协程 vs 线程的优缺点
- [ ] 知道 TaskGroup（Python 3.11+）是更现代的任务管理方式

---

## 📚 延伸阅读

- Python 官方文档「asyncio」
- PEP 492：「Coroutines with async and await syntax」
- PEP 525 / 530：「Asynchronous Generators / await in async comprehensions」
- PEP 654：「Task Groups and Exception Groups」（Python 3.11）
- aiohttp 官方文档
- 《Using Asyncio in Python》—— Yeray Diaz
- httpx：同时支持同步和异步的现代 HTTP 客户端
- FastAPI / Starlette：基于 asyncio 的现代 Web 框架
