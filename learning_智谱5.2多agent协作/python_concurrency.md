# 多线程与多进程（Threading & Multiprocessing）

> 📌 **适用版本**：Python 3.10+
> 📖 **前置要求**：建议先看 python_decorator.md、python_context_manager.md（理解 `with` 语句和锁的上下文管理）；熟悉函数作为一等对象。

---

## 一、为什么需要它

> 💡 **为什么需要多线程/多进程？**
> 假设你要爬 100 个网页：单线程一个个爬要 50 秒，因为 99% 的时间都在等网络响应（IO 等待），CPU 闲得发慌。这时如果能同时开 10 个任务，总时间能降到 5 秒。又假设你要对 1000 万个数做加密计算：单线程会把一个 CPU 核打满，其他 7 个核干看着——这时需要多进程把工作切给多个核。**并发的本质是"不让资源闲着"**，但线程和进程解决的是完全不同的两类问题。

### 1.1 先理清三个概念

| 术语 | 英文 | 含义 |
|------|------|------|
| 并发 | Concurrency | 多个任务"交替"推进（同一时刻可能只有一个在跑） |
| 并行 | Parallelism | 多个任务"同时"推进（同一时刻真有多个在跑，需要多核） |
| 异步 | Async | 一种实现并发的方式，单线程内通过事件循环切换任务 |

**关键比喻**：
- 并发 = 一个厨师同时做三道菜（炒菜时切肉，炖汤时拍蒜）
- 并行 = 三个厨师各做一道菜

---

## 二、GIL：理解 Python 并发的命门

在讲具体用法前，必须先讲 GIL（Global Interpreter Lock，全局解释器锁），否则你写的多线程会"看起来在并发，实际还是串行"。

> 💡 **为什么必须先理解 GIL？**
> CPython（最常用的 Python 实现）内部有一把全局锁，**同一时刻只允许一个线程执行 Python 字节码**。这意味着：哪怕你开了 10 个线程跑 CPU 密集任务，也只用得上 1 个核。GIL 是 Python 多线程"看起来没用"的根本原因，也是"为什么 CPU 密集型任务要用多进程"的根本原因。

### 2.1 GIL 的影响图解

```
CPU 密集型任务（纯计算）:
  线程1 ▓▓▓▓▓▓▓▓░░░░░░░░░░░░  ← 拿到 GIL 才能跑
  线程2 ░░░░░░░░▓▓▓▓▓▓▓▓░░░░  ← 等线程1释放
  线程3 ░░░░░░░░░░░░░░░░▓▓▓▓  ← 等线程2释放
  结果：总时间 ≈ 单线程，甚至更慢（切换开销）

IO 密集型任务（网络/磁盘等待）:
  线程1 ▓▓░░░░░░░░░░▓▓░░░░░░  ← 等IO时主动释放GIL
  线程2 ░░▓▓░░░░░░▓▓░░░░▓▓░░  ← 利用线程1的等待时间
  线程3 ░░░░▓▓░░▓▓░░░░░░░░▓▓  ← 利用其他线程的等待时间
  结果：总时间显著减少
```

**核心结论**：
- **IO 密集型** → 用多线程（线程在等 IO 时会释放 GIL，让别的线程跑）
- **CPU 密集型** → 用多进程（每个进程有独立的 GIL，能真并行）

### 2.2 GIL 什么时候释放？

- 遇到 IO 操作（网络、文件、sleep）→ 主动释放
- 每执行一定数量的字节码（默认 100 条，可配）→ 强制释放
- 调用 C 扩展且明确释放 GIL 时 → 释放

> 📖 **知识扩展**：GIL 是 CPython 实现的产物，不是 Python 语言的特性。Jython、IronPython 没有 GIL；PyPy 也有 GIL。PEP 703 提议在 CPython 中移除 GIL（Python 3.13+ 已有实验性无 GIL 版本），但短期内 GIL 仍是主流。

---

## 三、多线程（threading）怎么用

### 3.1 最简单的多线程

```python
# 一点一例：两个线程并行打印
import threading
import time

def worker(name, delay):
    for i in range(3):
        time.sleep(delay)
        print(f"[{name}] 第 {i+1} 次")

t1 = threading.Thread(target=worker, args=("A", 0.1))
t2 = threading.Thread(target=worker, args=("B", 0.1))

start = time.time()
t1.start()   # 启动线程1（不阻塞主线程）
t2.start()   # 启动线程2
t1.join()    # 等待线程1结束
t2.join()    # 等待线程2结束
print(f"总耗时: {time.time()-start:.2f}s")

# 预期输出（顺序可能不同，但总耗时约 0.3s 而非 0.6s）：
# [A] 第 1 次
# [B] 第 1 次
# [A] 第 2 次
# [B] 第 2 次
# [A] 第 3 次
# [B] 第 3 次
# 总耗时: 0.31s
```

如果串行（单线程）跑两个任务，总耗时应该是 0.6s；多线程后约 0.3s——这就是并发的收益。

### 3.2 用 ThreadPoolExecutor 管理线程池（推荐）

手动管理 `Thread` 对象容易出错，现代 Python 推荐用 `concurrent.futures`：

```python
# 一点一例：线程池并发爬取多个 URL
import urllib.request
import time
from concurrent.futures import ThreadPoolExecutor

def fetch(url):
    with urllib.request.urlopen(url, timeout=5) as resp:
        return url, len(resp.read())

urls = [
    "https://www.python.org",
    "https://www.github.com",
    "https://www.example.com",
] * 3   # 9 个 URL

start = time.time()
with ThreadPoolExecutor(max_workers=5) as executor:
    # executor.map 按顺序返回结果
    results = list(executor.map(fetch, urls))
print(f"线程池耗时: {time.time()-start:.2f}s")
for url, size in results[:3]:
    print(f"  {url}: {size} 字节")
# 预期输出（耗时随网络变化，约 1-3s；串行可能要 5-10s）
```

### 3.3 线程间通信：Queue 最安全

多线程共享变量容易出问题，推荐用 `queue.Queue` 做生产者-消费者：

```python
# 一点一例：生产者-消费者
import threading
import queue
import random

q = queue.Queue(maxsize=5)

def producer():
    for i in range(5):
        item = f"商品{i}"
        q.put(item)             # 队列满时会阻塞
        print(f"[生产] {item}")

def consumer():
    for _ in range(5):
        item = q.get()          # 队列空时会阻塞
        print(f"[消费] {item}")
        q.task_done()           # 标记任务完成

t1 = threading.Thread(target=producer)
t2 = threading.Thread(target=consumer)
t1.start(); t2.start()
t1.join(); t2.join()
print("全部完成")
```

---

## 四、多进程（multiprocessing）怎么用

### 4.1 最简单的多进程

```python
# 一点一例：多进程跑 CPU 密集任务
import multiprocessing as mp
import time
import os

def cpu_task(n):
    # 纯计算：累加
    total = 0
    for i in range(n):
        total += i * i
    print(f"[PID {os.getpid()}] 结果: {total}")
    return total

if __name__ == "__main__":   # Windows 必须加这行！
    start = time.time()
    processes = []
    for _ in range(4):
        p = mp.Process(target=cpu_task, args=(5_000_000,))
        processes.append(p)
        p.start()
    for p in processes:
        p.join()
    print(f"多进程耗时: {time.time()-start:.2f}s")
```

### 4.2 进程池：ProcessPoolExecutor

```python
# 一点一例：进程池并行计算平方和
import time
from concurrent.futures import ProcessPoolExecutor

def sum_squares(n):
    return sum(i*i for i in range(n))

if __name__ == "__main__":
    nums = [2_000_000, 2_000_000, 2_000_000, 2_000_000]

    # 串行
    start = time.time()
    serial = [sum_squares(n) for n in nums]
    print(f"串行: {time.time()-start:.2f}s")

    # 并行（4 进程）
    start = time.time()
    with ProcessPoolExecutor(max_workers=4) as ex:
        parallel = list(ex.map(sum_squares, nums))
    print(f"并行: {time.time()-start:.2f}s")
# 预期输出（4 核机器上并行约为串行的 1/3 ~ 1/4）
```

### 4.3 进程间通信

进程不共享内存，要用 `multiprocessing.Queue` 或 `Manager`：

```python
# 一点一例：进程间通过 Queue 通信
import multiprocessing as mp

def worker(q):
    q.put("来自子进程的问候")

if __name__ == "__main__":
    q = mp.Queue()
    p = mp.Process(target=worker, args=(q,))
    p.start()
    print(q.get())    # 预期输出: 来自子进程的问候
    p.join()
```

---

## 五、横向对比：线程 vs 进程（全局要求 #10）

这是本文件最重要的一个表，务必理解：

| 维度 | 多线程（Threading） | 多进程（Multiprocessing） |
|------|---------------------|---------------------------|
| **内存空间** | 共享内存（同一进程内） | 独立内存（各自一份） |
| **GIL 影响** | 受 GIL 限制，同一时刻只有 1 个线程跑 Python 代码 | 每个进程独立 GIL，能真并行 |
| **适用场景** | IO 密集型（网络、文件、数据库） | CPU 密集型（加密、数值计算、图像处理） |
| **启动开销** | 小（~KB 级，微秒） | 大（~MB 级，毫秒） |
| **通信成本** | 低（直接共享变量，但要加锁） | 高（要序列化通过 Queue/Pipe） |
| **稳定性** | 一个线程崩了可能拖垮整个进程 | 一个进程崩了不影响其他进程 |
| **数据安全** | 需要手动加锁（Lock/RLock） | 默认隔离，无需加锁 |
| **最大数量** | 可开几百上千 | 通常几十（受 CPU 和内存限制） |
| **跨平台** | 一致 | Windows 缺 fork，启动更慢，必须 `if __name__ == "__main__"` |
| **调试难度** | 中等 | 较高（pdb 对子进程不友好） |

### 决策树

```
你的任务主要在等什么？
├─ 等 IO（网络/磁盘/数据库）  → 多线程 或 协程
│   ├─ 任务量小（<100）       → ThreadPoolExecutor
│   └─ 任务量大（>1000）      → 协程（asyncio，见 python_async.md）
└─ 等 CPU（计算/加密/压缩）   → 多进程
    ├─ 任务量小              → ProcessPoolExecutor
    └─ 任务量大/需分布式      → 考虑 Celery / Ray / joblib
```

---

## 六、试一试：实战对比

### 实战 1：IO 密集型——多线程完胜

```python
# 一点一例：模拟 IO 密集任务，对比串行 vs 多线程 vs 多进程
import time
import threading
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

def io_task(n):
    import time
    time.sleep(0.5)   # 模拟网络等待
    return n * 2

def run_serial():
    return [io_task(i) for i in range(8)]

def run_threads():
    with ThreadPoolExecutor(max_workers=8) as ex:
        return list(ex.map(io_task, range(8)))

def run_processes():
    # 注意：进程池要求函数可 pickle
    with ProcessPoolExecutor(max_workers=4) as ex:
        return list(ex.map(io_task, range(8)))

if __name__ == "__main__":
    for name, fn in [("串行", run_serial), ("多线程", run_threads), ("多进程", run_processes)]:
        start = time.time()
        fn()
        print(f"{name}: {time.time()-start:.2f}s")
# 预期输出（4 核机器）：
# 串行: 4.00s
# 多线程: 0.51s    ← IO 场景下多线程最优
# 多进程: 1.20s    ← 进程启动开销大，IO 场景反而吃亏
```

### 实战 2：CPU 密集型——多进程完胜

```python
# 一点一例：模拟 CPU 密集任务，对比串行 vs 多线程 vs 多进程
import time
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

def cpu_task(n):
    total = 0
    for i in range(n):
        total += i * i
    return total

N = 5_000_000

def run_serial():
    return [cpu_task(N) for _ in range(4)]

def run_threads():
    with ThreadPoolExecutor(max_workers=4) as ex:
        return list(ex.map(cpu_task, [N]*4))

def run_processes():
    with ProcessPoolExecutor(max_workers=4) as ex:
        return list(ex.map(cpu_task, [N]*4))

if __name__ == "__main__":
    for name, fn in [("串行", run_serial), ("多线程", run_threads), ("多进程", run_processes)]:
        start = time.time()
        fn()
        print(f"{name}: {time.time()-start:.2f}s")
# 预期输出（4 核机器）：
# 串行: 2.80s
# 多线程: 2.90s    ← GIL 限制，比串行还慢（切换开销）
# 多进程: 0.85s    ← CPU 场景下多进程最优，接近 1/3 ~ 1/4
```

**这两个实战比任何文字都说明问题**：选错模型，性能可能不升反降。

---

## 七、⚠️ 常见坑

### 坑 1：多线程跑 CPU 任务"看起来没用"

**现象**：开 10 个线程算加密，总时间和单线程差不多甚至更慢。

**原因**：GIL。CPU 密集任务不会主动释放 GIL，10 个线程在抢 1 把锁。

**正确做法**：CPU 密集任务用 `multiprocessing` 或 `ProcessPoolExecutor`。

### 坑 2：Windows 上不加 `if __name__ == "__main__"` 导致无限递归

**现象**：多进程代码在 Linux 上正常，在 Windows 上卡死或爆炸式创建进程。

**原因**：Windows 没有 `fork`，启动子进程时会**重新导入主模块**。如果你的代码在模块顶层直接启动进程，子进程导入时又会执行同样的代码，导致无限递归创建子进程。

**正确做法**：所有多进程启动代码必须包在 `if __name__ == "__main__":` 里：

```python
# 正确写法
def main():
    p = mp.Process(target=foo)
    p.start()

if __name__ == "__main__":
    main()
```

### 坑 3：共享变量没加锁导致数据错乱

**反例**：

```python
# 错误：多线程累加，结果不对
import threading

counter = 0
def add():
    global counter
    for _ in range(100000):
        counter += 1    # 不是原子操作！

ts = [threading.Thread(target=add) for _ in range(5)]
for t in ts: t.start()
for t in ts: t.join()
print(counter)   # 预期 500000，实际可能 230000、410000 等随机值
```

**原因**：`counter += 1` 实际是三步：读、加、写。线程切换可能发生在任意两步之间。

**正确做法**：加锁，或用 `queue`/`threading.local`：

```python
# 正确：用 Lock
import threading
counter = 0
lock = threading.Lock()

def add():
    global counter
    for _ in range(100000):
        with lock:        # 上下文管理器自动加锁/解锁
            counter += 1

ts = [threading.Thread(target=add) for _ in range(5)]
for t in ts: t.start()
for t in ts: t.join()
print(counter)   # 预期输出: 500000
```

### 坑 4：进程池函数不能是 lambda 或闭包

**原因**：多进程靠 pickle 序列化传递函数，`lambda`、嵌套函数、闭包都不可 pickle。

**错误写法**：

```python
# 错误：lambda 不能 pickle
with ProcessPoolExecutor() as ex:
    ex.map(lambda x: x*2, [1,2,3])   # 报错
```

**正确做法**：函数定义在模块顶层：

```python
# 正确：模块级函数
def double(x):
    return x*2

if __name__ == "__main__":
    with ProcessPoolExecutor() as ex:
        print(list(ex.map(double, [1,2,3])))   # 预期输出: [2, 4, 6]
```

### 坑 5：daemon 线程在主进程退出时被强杀

**现象**：把线程设为 `daemon=True`，结果主程序退出时线程任务没做完就被杀了，日志丢失。

**正确做法**：需要确保完成的任务不要设为 daemon；daemon 只用于"无所谓是否完成"的后台任务（如心跳、监控）。

---

## 八、📖 知识扩展

### 8.0 锁家族速查：Lock / RLock / Semaphore / Condition / Event

并发编程里"锁"是一个家族，初学者常分不清。这里统一说明它们的差别和适用场景。

| 同步原语 | 作用 | 典型场景 |
|----------|------|----------|
| `Lock` | 互斥锁，同一时刻只允许 1 个线程进入临界区 | 保护共享变量（计数器、字典） |
| `RLock` | 可重入锁，同一线程可多次 acquire，需等量 release | 递归函数里加锁、避免死锁 |
| `Semaphore` | 允许 N 个线程同时进入 | 限流（如限制并发连接数） |
| `Condition` | 配合 wait/notify，等待某个条件成立 | 生产者-消费者模型 |
| `Event` | 一个线程等信号，另一个线程发信号 | 启动/停止开关、线程同步 |

**Lock 与 RLock 的核心区别**：`Lock` 如果被同一线程再次 acquire 会死锁；`RLock` 不会，因为它记录了"持有者"，同一线程多次加锁只需要等量解锁。所以在可能递归调用、或者一个方法调用另一个已加锁方法的场景，必须用 `RLock`。

### 8.1 threading.local：线程本地存储

每个线程独立一份变量，无需加锁：

```python
import threading
local_data = threading.local()

def worker():
    local_data.value = threading.current_thread().name
    print(f"{threading.current_thread().name}: {local_data.value}")

for i in range(3):
    threading.Thread(target=worker, name=f"T{i}").start()
# 预期输出：
# T0: T0
# T1: T1
# T2: T2
```

`threading.local` 的价值在于：在线程池场景下，每个线程处理不同的请求，但希望线程内有一个"全局"变量（如数据库连接、请求上下文），又不想加锁。`threading.local` 正好满足——每个线程看到的是自己的一份。Web 框架 Flask 的请求上下文底层就是用它实现的。

### 8.2 multiprocessing.shared_memory（Python 3.8+）

进程间共享大数组，避免序列化开销：

```python
# 一点一例：共享内存
from multiprocessing import shared_memory
import numpy as np

shm = shared_memory.SharedMemory(create=True, size=400)  # 100 个 int32
arr = np.ndarray((100,), dtype=np.int32, buffer=shm.buf)
arr[:] = range(100)
print(arr[:5])   # 预期输出: [0 1 2 3 4]
shm.close(); shm.unlink()   # 用完要清理
```

### 8.3 concurrent.futures 的 Future 对象

`submit` 返回 `Future`，可以异步获取结果、回调：

```python
from concurrent.futures import ThreadPoolExecutor
import time

def slow_task(x):
    time.sleep(0.5)
    return x * 10

with ThreadPoolExecutor(max_workers=2) as ex:
    future = ex.submit(slow_task, 5)
    print(future.done())     # 预期输出: False
    print(future.result())   # 预期输出: 50  （会阻塞直到完成）
```

`Future` 还支持回调：`future.add_done_callback(fn)`，当任务完成时自动调用 `fn(future)`，适合"完成即通知"的场景，避免主线程空等。不过回调写多了会和协程一样陷入"回调地狱"，所以现代代码更推荐直接 `await` 或 `as_completed` 迭代。

### 8.4 as_completed：先完成先处理

`as_completed` 返回一个迭代器，哪个 Future 先完成就先 yield 哪个，适合"谁快用谁"的场景：

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import random

def fetch(url):
    time.sleep(random.uniform(0.2, 1.0))   # 随机耗时
    return url, time.time()

urls = [f"url{i}" for i in range(5)]
with ThreadPoolExecutor(max_workers=5) as ex:
    futures = {ex.submit(fetch, u): u for u in urls}
    for fut in as_completed(futures):
        url, done_time = fut.result()
        print(f"完成: {url}")
# 预期输出（顺序随机，先完成的先打印）：
# 完成: url2
# 完成: url0
# 完成: url4
# ...
```

对比 `executor.map`（按提交顺序返回结果），`as_completed` 更适合"用户希望尽快看到任意可用结果"的交互式场景。

### 8.5 子进程 vs 子线程：什么时候用 subprocess

除了 threading 和 multiprocessing，Python 还有一个 `subprocess` 模块经常被和前两者混淆。需要明确它们的定位差别。

`subprocess` 用来启动**外部程序**（系统命令、其他可执行文件），它不在 Python 进程内跑代码，而是开一个新的操作系统进程执行外部命令。典型场景：调用 `ffmpeg` 转码、调用 `git` 拉代码、调用 `7z` 压缩文件。

`multiprocessing` 用来启动**子进程跑 Python 代码**，子进程跑的还是你自己写的 Python 函数，共享你的代码和依赖。

判断方法很简单：你要跑的是"外部命令行工具"还是"Python 函数"？前者用 `subprocess`，后者用 `multiprocessing`。如果你只是想"异步地跑一个外部命令不阻塞主线程"，正确做法是 `asyncio.create_subprocess_exec`（协程版）或把 `subprocess.run` 丢到线程池。

### 8.6 线程安全和可重入

"线程安全"（Thread Safety）是并发编程的高频词，但初学者常误解它。线程安全不是"加了锁就安全"，而是"在多线程环境下被调用时，行为仍然正确"。一个函数线程安全，意味着你可以放心地在多线程里同时调它，不需要额外加锁。

Python 标准库里，`queue.Queue`、`threading.local`、`logging` 模块是线程安全的；而 `list.append` 虽然因为 GIL 的存在在 CPython 里"恰好"原子，但这不是语言保证，依赖这个写代码是错的。判断原则：官方文档明确说"thread-safe"的才是，没说的就当作不安全。

---

## 九、总结：选型速查表

| 你的需求 | 推荐方案 |
|----------|----------|
| 爬 100 个网页 | ThreadPoolExecutor |
| 跑 1000 个网页 | asyncio + aiohttp（见 python_async.md） |
| 批量压缩图片 | ProcessPoolExecutor |
| 大量数据库查询 | ThreadPoolExecutor |
| 实时日志收集 | 多线程 + Queue |
| 训练 ML 模型 | 多进程 / Ray / joblib |
| 后台定时任务 | daemon 线程 |
| CPU + IO 混合 | 拆分：CPU 部分用进程池，IO 部分用线程池 |

---

## ✅ 你已经学会了什么

- [ ] 理解并发（Concurrency）与并行（Parallelism）的区别
- [ ] 能解释 GIL 是什么，以及它对多线程的影响
- [ ] 会用 `threading.Thread` 和 `ThreadPoolExecutor` 写多线程
- [ ] 会用 `multiprocessing.Process` 和 `ProcessPoolExecutor` 写多进程
- [ ] 能用 `queue.Queue` 做线程间通信
- [ ] 能用 `Lock` 解决共享变量竞态问题
- [ ] 会判断任务该用线程还是进程（横向对比表）
- [ ] 知道 Windows 多进程必须加 `if __name__ == "__main__"`
- [ ] 知道进程池函数必须是模块级（可 pickle）

---

## 📚 延伸阅读

- Python 官方文档「concurrent.futures」
- Python 官方文档「multiprocessing」
- PEP 371：「Addition of the multiprocessing module」
- PEP 703：「Making the GIL Optional in CPython」（未来方向）
- 《Python 并发编程实战》
- joblib / Ray / Celery：分布式任务队列
