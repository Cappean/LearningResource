# Java并发编程体系（Java Concurrency）

> 📌 **适用版本**：Java 8+ 通用；Virtual Threads 在 Java 21 正式，Structured Concurrency 到 JDK 26 仍为预览 API。
> 🎯 **学习优先级**：必学：并发直接影响接口吞吐、数据一致性和线上稳定性，是 Java 高级阶段的核心能力。
> 📖 **前置要求**：建议先看 03_Java面向对象基础.md、11_操作系统基础.md。

---

## 线程和进程（Thread and Process）

> 💡 **为什么需要线程和进程？**

一个后端服务进程（Process）承载整个 JVM，而多个线程（Thread）同时处理 HTTP 请求、定时任务和数据库回调。理解它们的边界，才能判断问题是应用整体崩溃、单个请求阻塞，还是线程资源耗尽。

### 怎么用

进程是操作系统分配资源的基本单位，线程是 CPU 调度的基本单位。Java 程序启动后是一个 JVM 进程，`main` 线程、GC 线程、JIT 线程和业务线程都在其中运行。开发时通常不直接管理进程，而是通过线程池、虚拟线程或容器副本管理并发能力。

### 试一试

```java
public class ThreadProcessDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        long pid = ProcessHandle.current().pid(); // 获取当前 JVM 进程号
        String thread = Thread.currentThread().getName(); // 获取当前线程名
        System.out.println("pid=" + pid); // 输出当前进程号
        System.out.println("thread=" + thread); // 输出 main 线程名
    } // 结束入口
} // 结束类
// 预期效果：输出当前 Java 进程号和 thread=main。
```

### ⚠️ 常见坑

- **坑 1：把线程当成无限资源** — 平台线程会占用系统线程和栈空间，线程过多会导致上下文切换和内存压力。
- **坑 2：混淆进程隔离和线程共享** — 同一进程内线程共享堆内存，所以并发读写对象必须考虑线程安全。

### 进阶说明

容器化部署时，一个 Pod 或容器里通常运行一个 JVM 进程；水平扩容解决进程级容量，线程模型解决单进程内的并发处理能力。

---

## 线程状态（Thread State）

> 💡 **为什么需要线程状态？**

线上接口卡住时，线程 dump 里会出现 `RUNNABLE`、`WAITING`、`BLOCKED` 等状态。只有看懂状态，才能判断线程是在消耗 CPU、等待锁、等待 IO，还是正常休眠。

### 怎么用

Java 线程状态由 `Thread.State` 表示：`NEW` 未启动，`RUNNABLE` 可运行或正在运行，`BLOCKED` 等待进入 synchronized 临界区，`WAITING` 无限期等待，`TIMED_WAITING` 限时等待，`TERMINATED` 已结束。排查时不要只看状态名，要结合堆栈：`RUNNABLE` 可能是 CPU 计算，也可能是阻塞式 socket IO。

### 试一试

```java
public class ThreadStateDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        Thread t = new Thread(() -> { // 创建一个新线程
            try { Thread.sleep(100); } catch (InterruptedException ignored) {} // 进入限时等待
        }); // 结束线程定义
        System.out.println(t.getState()); // 输出 NEW
        t.start(); // 启动线程
        Thread.sleep(10); // 让子线程先运行
        System.out.println(t.getState()); // 通常输出 TIMED_WAITING
        t.join(); // 等待子线程结束
        System.out.println(t.getState()); // 输出 TERMINATED
    } // 结束入口
} // 结束类
// 预期效果：依次看到 NEW、TIMED_WAITING、TERMINATED。
```

### ⚠️ 常见坑

- **坑 1：认为 RUNNABLE 一定在跑 CPU** — Java 层 RUNNABLE 包含可运行和部分阻塞 IO，要看堆栈和 CPU 采样。
- **坑 2：忽略 BLOCKED** — 大量 BLOCKED 往往说明锁粒度过大或临界区过慢。

---

## 并行和并发（Parallelism and Concurrency）

> 💡 **为什么需要并行和并发？**

一个接口同时处理 1000 个请求是并发（Concurrency），多核 CPU 同时执行多个计算任务是并行（Parallelism）。Web 服务通常先追求高并发等待 IO，批量计算才重点追求并行利用 CPU。

### 怎么用

并发是任务重叠推进，并行是任务同时执行。数据库查询、远程 RPC、文件 IO 这类等待型任务适合更多并发；图像处理、压缩、排序这类 CPU 密集任务适合按核心数控制并行度。线程池大小不能简单写成越大越好，应根据任务类型、CPU 核数、响应时间和下游限流综合决定。

### 试一试

```java
import java.util.concurrent.*; // 引入并发工具
public class ConcurrencyDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        ExecutorService pool = Executors.newFixedThreadPool(2); // 创建两个工作线程
        Future<String> a = pool.submit(() -> "A"); // 提交第一个任务
        Future<String> b = pool.submit(() -> "B"); // 提交第二个任务
        System.out.println(a.get() + b.get()); // 输出两个任务结果
        pool.shutdown(); // 关闭线程池
    } // 结束入口
} // 结束类
// 预期效果：输出 AB，两个任务可以重叠执行。
```

### ⚠️ 常见坑

- **坑 1：用并发解决 CPU 饱和** — CPU 已经满载时加线程只会增加切换成本，应优化算法或扩容核心。
- **坑 2：用并行压垮下游** — 并发请求数据库过多会耗尽连接池，应给下游设置限流和超时。

---

## 同步和异步（Synchronous and Asynchronous）

> 💡 **为什么需要同步和异步？**

同步调用让当前线程等待结果，写法简单但可能占住线程；异步调用把等待交给回调、Future 或事件循环，能减少阻塞但增加流程复杂度。接口聚合多个远程服务时，这个选择会直接影响响应时间和排错难度。

### 怎么用

同步适合步骤少、延迟短、必须按顺序执行的逻辑。异步适合任务可并行、等待时间长、结果可以稍后汇总的逻辑。Java 中常见异步工具有 `CompletableFuture`、消息队列和响应式框架。不要为了“高级”而异步化所有代码，异步链路需要更严格的超时、异常处理和上下文传递。

### 试一试

```java
import java.util.concurrent.*; // 引入 CompletableFuture
public class AsyncDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        CompletableFuture<String> f = CompletableFuture.supplyAsync(() -> "data"); // 异步计算
        String result = f.thenApply(s -> s.toUpperCase()).join(); // 转换并等待结果
        System.out.println(result); // 输出 DATA
    } // 结束入口
} // 结束类
// 预期效果：输出 DATA。
```

### ⚠️ 常见坑

- **坑 1：异步后不处理异常** — 异常会藏在 Future 中，必须用 `exceptionally`、`handle` 或统一监控处理。
- **坑 2：异步仍使用同一个小线程池** — 所有任务挤在公共池里可能互相拖垮，应按业务隔离线程池。

---

## Synchronized（Intrinsic Lock）

> 💡 **为什么需要 Synchronized？**

多个线程同时修改同一个计数器、库存或缓存对象时，会发生覆盖写和读到中间状态。`synchronized` 提供内置锁（Intrinsic Lock），保证同一时刻只有一个线程进入临界区，并建立可见性边界。

### 怎么用

可以修饰实例方法、静态方法，也可以锁住某个对象。锁实例方法等价于锁 `this`，锁静态方法等价于锁 `Class` 对象。临界区要尽量短，只包含必须互斥的共享状态修改，不要把网络调用、数据库慢查询放进锁里。

### 试一试

```java
public class SynchronizedDemo { // 定义演示类
    private int count = 0; // 共享计数器
    public synchronized void inc() { count++; } // 加锁递增
    public static void main(String[] args) throws Exception { // 程序入口
        SynchronizedDemo demo = new SynchronizedDemo(); // 创建对象
        Thread a = new Thread(demo::inc); // 创建线程 A
        Thread b = new Thread(demo::inc); // 创建线程 B
        a.start(); b.start(); // 启动两个线程
        a.join(); b.join(); // 等待两个线程结束
        System.out.println(demo.count); // 输出 2
    } // 结束入口
} // 结束类
// 预期效果：稳定输出 2。
```

### ⚠️ 常见坑

- **坑 1：锁对象变化** — 锁住可变引用会导致不同线程拿到不同锁，锁对象应稳定且私有。
- **坑 2：临界区过大** — 把慢 IO 放进锁里会放大 BLOCKED，正确做法是先计算、后短暂更新共享状态。

### 进阶说明

JDK 25 的 JEP 491 改善了虚拟线程遇到 synchronized 时的固定平台线程问题，但仍不意味着可以随意扩大锁范围。来源：https://openjdk.org/jeps/491 。

---

## Volatile（Volatile Variable）

> 💡 **为什么需要 Volatile？**

一个线程修改开关变量，另一个线程如果一直读不到变化，就可能无法停止循环。`volatile` 保证变量读写对线程可见，并限制相关指令重排序，适合状态标记和发布不可变引用。

### 怎么用

`volatile` 只保证单次读写可见，不保证复合操作原子性。布尔开关、配置引用、单例双重检查中的实例引用可以使用它；计数器递增不能只靠 `volatile`，应使用锁、`AtomicInteger` 或 `LongAdder`。

### 试一试

```java
public class VolatileDemo { // 定义演示类
    private static volatile boolean running = true; // 可见的停止标记
    public static void main(String[] args) throws Exception { // 程序入口
        Thread t = new Thread(() -> { while (running) {} }); // 子线程轮询标记
        t.start(); // 启动子线程
        Thread.sleep(50); // 主线程等待一会
        running = false; // 修改标记通知停止
        t.join(); // 等待子线程退出
        System.out.println("stopped"); // 输出 stopped
    } // 结束入口
} // 结束类
// 预期效果：子线程能看到 running=false 并退出。
```

### ⚠️ 常见坑

- **坑 1：用 volatile 做自增** — `count++` 包含读、加、写三步，会丢更新。
- **坑 2：以为 volatile 能保护对象内部字段** — volatile 引用可见，不等于引用对象里的所有可变字段都线程安全。

---

## Lock 与可重入锁（Lock / ReentrantLock）

> 💡 **为什么需要 Lock？**

`synchronized` 简洁，但不能灵活尝试获取锁、超时等待或公平排队。`Lock` 接口和可重入锁（ReentrantLock）提供更明确的加锁、释放、条件队列和中断能力。

### 怎么用

使用 `lock()` 后必须在 `finally` 中 `unlock()`，否则异常会导致锁永远不释放。可重入表示同一线程拿到锁后可以再次进入同一把锁保护的代码。需要等待条件时，用 `Condition` 替代 `Object.wait/notify`，可读性更好。

### 试一试

```java
import java.util.concurrent.locks.*; // 引入锁接口
public class LockDemo { // 定义演示类
    private final Lock lock = new ReentrantLock(); // 创建可重入锁
    private int value = 0; // 共享变量
    public void inc() { // 递增方法
        lock.lock(); // 获取锁
        try { value++; } finally { lock.unlock(); } // 修改后释放锁
    } // 结束方法
    public static void main(String[] args) { // 程序入口
        LockDemo demo = new LockDemo(); // 创建对象
        demo.inc(); // 调用加锁方法
        System.out.println(demo.value); // 输出 1
    } // 结束入口
} // 结束类
// 预期效果：输出 1。
```

### ⚠️ 常见坑

- **坑 1：忘记 finally 解锁** — 任何异常都会造成后续线程永久等待。
- **坑 2：默认公平锁误解** — `new ReentrantLock()` 默认非公平，吞吐更高但不保证先来先得。

---

## 死锁（Deadlock）

> 💡 **为什么需要理解死锁？**

两个线程各拿一把锁，又等待对方释放另一把锁，系统就会卡住。库存扣减、账户转账和多资源更新都可能触发死锁，线上表现通常是请求一直不返回。

### 怎么用

预防死锁的常用办法是固定加锁顺序、减少锁数量、使用超时尝试锁和避免持锁调用外部服务。排查时用 `jstack`、JFR 或监控平台查看线程互相等待的锁对象。

### 试一试

```java
public class DeadlockAvoidDemo { // 定义演示类
    static final Object A = new Object(); // 第一把锁
    static final Object B = new Object(); // 第二把锁
    public static void main(String[] args) { // 程序入口
        synchronized (A) { // 先锁 A
            synchronized (B) { // 再锁 B
                System.out.println("ordered locks"); // 输出有序加锁
            } // 释放 B
        } // 释放 A
    } // 结束入口
} // 结束类
// 预期效果：输出 ordered locks，演示固定顺序避免死锁。
```

### ⚠️ 常见坑

- **坑 1：演示代码制造死锁后忘记中止** — 学习时更推荐写“避免死锁”的例子。
- **坑 2：只关注 Java 锁** — 数据库行锁、Redis 分布式锁和 JVM 锁也可能组合成跨系统死锁。

---

## 线程安全（Thread Safety）

> 💡 **为什么需要线程安全？**

Controller、Service、缓存对象通常是单例，多请求会同时访问同一对象。线程安全（Thread Safety）保证并发执行时结果仍然正确，不出现脏读、丢写或对象状态损坏。

### 怎么用

优先使用无状态对象、局部变量和不可变对象；必须共享可变状态时，再选择锁、原子类、并发容器或线程封闭。Spring Bean 中不要把用户请求数据放到成员变量里，成员变量默认被所有请求共享。

### 试一试

```java
import java.util.concurrent.atomic.AtomicInteger; // 引入原子整数
public class ThreadSafeDemo { // 定义演示类
    private final AtomicInteger count = new AtomicInteger(); // 线程安全计数器
    public static void main(String[] args) { // 程序入口
        ThreadSafeDemo demo = new ThreadSafeDemo(); // 创建对象
        System.out.println(demo.count.incrementAndGet()); // 输出 1
    } // 结束入口
} // 结束类
// 预期效果：输出 1，递增操作是原子的。
```

### ⚠️ 常见坑

- **坑 1：误以为 final 对象一定安全** — `final List` 只是引用不可变，列表内容仍可被并发修改。
- **坑 2：把 ThreadLocal 当万能隔离** — 线程池复用线程时必须清理 ThreadLocal，否则会串数据或泄漏内存。

---

## 线程池（Thread Pool）

> 💡 **为什么需要线程池？**

每个请求都新建线程会带来创建成本和资源失控。线程池（Thread Pool）复用工作线程，并通过队列、拒绝策略和线程数限制控制并发压力。

### 怎么用

生产中优先显式使用 `ThreadPoolExecutor`，理解核心线程数、最大线程数、队列、保活时间和拒绝策略。不要直接用 `Executors.newFixedThreadPool` 等快捷工厂隐藏队列选择，因为无界队列可能导致内存积压。IO 密集任务线程数可适当大于 CPU 核数，CPU 密集任务通常接近核心数。

### 试一试

```java
import java.util.concurrent.*; // 引入线程池工具
public class PoolDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        ExecutorService pool = new ThreadPoolExecutor(1, 2, 30, TimeUnit.SECONDS,
            new ArrayBlockingQueue<>(10)); // 创建有界队列线程池
        Future<Integer> f = pool.submit(() -> 42); // 提交任务
        System.out.println(f.get()); // 输出 42
        pool.shutdown(); // 关闭线程池
    } // 结束入口
} // 结束类
// 预期效果：输出 42。
```

### ⚠️ 常见坑

- **坑 1：无界队列积压** — 请求高峰时内存先涨后 OOM，正确做法是有界队列加拒绝策略。
- **坑 2：不关闭线程池** — 临时线程池不关闭会导致进程无法退出或资源泄漏。

---

## JUC 并发工具包（java.util.concurrent）

> 💡 **为什么需要 JUC？**

手写 wait/notify、数组加锁和自制队列很容易出错。JUC 提供并发容器、同步器、原子类和执行器，让常见并发场景有成熟实现。

### 怎么用

常用 JUC 类型包括 `ConcurrentHashMap`、`CountDownLatch`、`Semaphore`、`BlockingQueue`、`CompletableFuture` 和原子类。选择时先问需求：共享映射用并发容器，等待多个任务完成用 CountDownLatch，限制并发数用 Semaphore，生产消费用 BlockingQueue。

### 试一试

```java
import java.util.concurrent.*; // 引入 JUC
public class JucDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        CountDownLatch latch = new CountDownLatch(1); // 创建倒计时门闩
        new Thread(latch::countDown).start(); // 子线程完成后减一
        latch.await(); // 主线程等待计数归零
        System.out.println("ready"); // 输出 ready
    } // 结束入口
} // 结束类
// 预期效果：等待子线程后输出 ready。
```

### ⚠️ 常见坑

- **坑 1：ConcurrentHashMap 复合操作不原子** — `get` 后再 `put` 仍可能竞态，应使用 `computeIfAbsent`。
- **坑 2：CountDownLatch 无法重置** — 需要重复栅栏时使用 `CyclicBarrier` 或 `Phaser`。

---

## AQS（AbstractQueuedSynchronizer）

> 💡 **为什么需要 AQS？**

ReentrantLock、Semaphore、CountDownLatch 底层都需要管理等待队列和状态变更。AQS（AbstractQueuedSynchronizer）提供统一框架，理解它能帮助你读懂很多 JUC 工具的行为。

### 怎么用

初学阶段不要求自己实现复杂同步器，但要知道 AQS 用一个 `state` 整数表示同步状态，用 FIFO 队列管理等待线程。独占模式适合锁，共享模式适合信号量和门闩。阅读源码时从 `tryAcquire`、`tryRelease`、`acquire` 和 `release` 这些方法入手。

### 试一试

```java
import java.util.concurrent.Semaphore; // 引入信号量
public class AqsLikeDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        Semaphore semaphore = new Semaphore(1); // 底层基于 AQS 的同步器
        semaphore.acquire(); // 获取一个许可
        System.out.println("acquired"); // 输出 acquired
        semaphore.release(); // 释放许可
    } // 结束入口
} // 结束类
// 预期效果：输出 acquired。
```

### ⚠️ 常见坑

- **坑 1：过早手写 AQS** — 自定义同步器难度高，业务代码应优先使用现成 JUC 工具。
- **坑 2：只背源码名词** — 真正要理解 state 如何变化、线程何时入队和何时唤醒。

---

## Fork Join（Fork/Join Framework）

> 💡 **为什么需要 Fork Join？**

大任务可以拆成多个小任务并行计算，例如大数组求和、递归遍历和分治算法。Fork/Join 框架通过工作窃取（Work Stealing）提高 CPU 密集型任务的利用率。

### 怎么用

将任务拆分到足够小的阈值，继承 `RecursiveTask` 返回结果，或继承 `RecursiveAction` 不返回结果。不要把阻塞 IO 放进 ForkJoinPool，否则工作线程会被等待占住，影响其他计算任务。

### 试一试

```java
import java.util.concurrent.*; // 引入 ForkJoin
public class ForkJoinDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        int sum = ForkJoinPool.commonPool().invoke(new RecursiveTask<Integer>() { // 提交任务
            protected Integer compute() { return 1 + 2 + 3; } // 返回计算结果
        }); // 获取结果
        System.out.println(sum); // 输出 6
    } // 结束入口
} // 结束类
// 预期效果：输出 6。
```

### ⚠️ 常见坑

- **坑 1：任务拆得太细** — 调度开销超过计算收益，应设置合理阈值。
- **坑 2：在公共池里跑阻塞任务** — 会影响 parallelStream 和其他公共池用户。

---

## CAS（Compare-And-Swap）

> 💡 **为什么需要 CAS？**

很多高并发计数和状态切换不一定需要重量级锁。CAS（Compare-And-Swap）通过“比较旧值再交换新值”实现无锁原子更新，是原子类和很多并发结构的基础。

### 怎么用

`AtomicInteger.compareAndSet(expect, update)` 表示当前值等于 expect 时才更新为 update。CAS 失败通常说明有其他线程先修改了值，可以重试或放弃。高冲突场景下大量重试会浪费 CPU，计数热点可选 `LongAdder`。

### 试一试

```java
import java.util.concurrent.atomic.AtomicInteger; // 引入原子整数
public class CasDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        AtomicInteger value = new AtomicInteger(1); // 初始值为 1
        boolean ok = value.compareAndSet(1, 2); // 旧值是 1 才改为 2
        System.out.println(ok + ":" + value.get()); // 输出 true:2
    } // 结束入口
} // 结束类
// 预期效果：输出 true:2。
```

### ⚠️ 常见坑

- **坑 1：忽略 ABA 问题** — 值从 A 到 B 再回 A，CAS 看不出中间变化，可用版本号或 `AtomicStampedReference`。
- **坑 2：高竞争下盲目自旋** — 自旋重试会消耗 CPU，应评估锁、分段计数或队列方案。

---

## Virtual Threads（Virtual Threads）

> 💡 **为什么需要 Virtual Threads？**

传统阻塞式 Java Web 服务里，一个请求常占一个平台线程，线程多了会耗尽系统资源。虚拟线程（Virtual Threads）让大量阻塞式任务以更低成本并发运行，适合 IO 密集型服务保持简单同步代码风格。

### 怎么用

Virtual Threads 是 JEP 444 在 Java 21 正式发布的特性，来源：https://openjdk.org/jeps/444 。使用 `Thread.startVirtualThread` 或 `Executors.newVirtualThreadPerTaskExecutor()` 创建。它不是提升 CPU 计算速度的魔法，适合等待数据库、HTTP、文件 IO 的任务；CPU 密集任务仍受核心数限制。

### 试一试

```java
public class VirtualThreadDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        Thread t = Thread.startVirtualThread(() -> System.out.println("vt")); // 启动虚拟线程
        t.join(); // 等待虚拟线程完成
        System.out.println(t.isVirtual()); // 输出 true
    } // 结束入口
} // 结束类
// 预期效果：输出 vt 和 true，需要 Java 21+。
```

### ⚠️ 常见坑

- **坑 1：用虚拟线程跑 CPU 密集任务** — CPU 核数没有变，计算任务不会因虚拟线程变快。
- **坑 2：忽略阻塞库兼容性** — 大部分 JDK 阻塞 IO 已适配，但第三方 native 调用或长时间持锁仍要验证。

### 进阶说明

JDK 25 的 JEP 491 减轻 synchronized 对虚拟线程的 pinning 问题，但数据库连接池、下游限流和超时仍要照常设计。虚拟线程降低线程成本，不降低外部资源成本。

---

## Structured Concurrency（Structured Concurrency）

> 💡 **为什么需要 Structured Concurrency？**

一个接口同时查用户、订单和优惠券，如果其中一个失败，其他异步任务也应被取消并统一收敛结果。结构化并发（Structured Concurrency）把一组并发任务当成一个有生命周期的作用域，减少“任务泄漏”和异常分散。

### 怎么用

Structured Concurrency 到 JDK 26 仍是预览 API（JEP 525），JDK 25 对应 JEP 505，来源：https://openjdk.org/jeps/525 和 https://openjdk.org/jeps/505 。学习时理解思想即可：父作用域创建子任务，等待全部成功或任一失败，结束时清理未完成任务。生产使用要看项目 JDK 版本和预览特性准入策略。

### 试一试

```java
import java.util.concurrent.*; // 引入 CompletableFuture 替代演示
public class StructuredIdeaDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        CompletableFuture<String> a = CompletableFuture.supplyAsync(() -> "user"); // 子任务 A
        CompletableFuture<String> b = CompletableFuture.supplyAsync(() -> "order"); // 子任务 B
        String result = a.join() + ":" + b.join(); // 汇总两个结果
        System.out.println(result); // 输出 user:order
    } // 结束入口
} // 结束类
// 预期效果：输出 user:order；正式 StructuredTaskScope 仍需预览 API。
```

### ⚠️ 常见坑

- **坑 1：把预览 API 当长期稳定 API** — 预览 API 可能在后续 JDK 改名或调整，生产要谨慎。
- **坑 2：只启动不收敛** — 异步任务必须有统一等待、取消和异常处理，否则会形成后台泄漏。

### 进阶说明

补充说明（来源：OpenJDK JEP）：Structured Concurrency 与 Virtual Threads 常一起讨论，因为大量轻量子任务更适合放进结构化作用域统一管理。

---

## Java 内存模型与 Happens-Before（Java Memory Model）

> 💡 **为什么需要 Java 内存模型？**

多个线程读写共享变量时，问题不只是谁先执行，还包括一个线程写入的值什么时候对另一个线程可见。Java 内存模型（Java Memory Model, JMM）定义了可见性、原子性和有序性的基本规则，是理解 `volatile`、`synchronized`、锁和原子类的底层前提。

### 怎么用

入门阶段先记住 Happens-Before 规则：如果操作 A happens-before 操作 B，那么 A 的结果对 B 可见，并且 A 的执行顺序在内存语义上排在 B 之前。常见规则包括：同一线程内前面的操作 happens-before 后面的操作；解锁 happens-before 后续对同一把锁的加锁；对 volatile 变量的写 happens-before 后续读；线程 `start` happens-before 子线程内动作；线程内动作 happens-before 其他线程 `join` 成功返回。

这些规则告诉你为什么加锁不仅能互斥，还能保证可见性；为什么 volatile 适合状态标记；为什么 `join` 后能看到子线程写入结果。写并发代码时，不要依赖“看起来先后执行”的偶然顺序，而要依赖 JMM 明确承诺的同步边界。

### 试一试

```java
public class HappensBeforeDemo { // 定义演示类
    static int value = 0; // 共享变量
    public static void main(String[] args) throws Exception { // 程序入口
        Thread t = new Thread(() -> value = 7); // 子线程写入变量
        t.start(); // start 建立线程启动关系
        t.join(); // join 保证看到子线程结束前动作
        System.out.println(value); // 输出 7
    } // 结束入口
} // 结束类
// 预期效果：输出 7，因为 join 后能看到子线程写入。
```

### ⚠️ 常见坑

- **坑 1：把 JMM 当硬件缓存细节** — JMM 是 Java 层语义模型，不等同某一种 CPU 缓存实现。
- **坑 2：认为 sleep 能保证可见性** — `Thread.sleep` 不建立 happens-before，不能替代锁、volatile 或 join。
- **坑 3：只关注互斥不关注可见性** — 锁同时提供互斥和可见性，错误混用锁会破坏可见性。

### 进阶说明

JMM 是并发面试和源码阅读的高频基础。初学者不需要立刻研究所有内存屏障指令，但要能用 Happens-Before 解释常见同步工具为什么有效。

---

## ThreadLocal（Thread-Local Variable）

> 💡 **为什么需要 ThreadLocal？**

一次请求的用户信息、traceId、事务上下文可能需要在同一线程调用链中传递，但不适合放到全局变量。ThreadLocal（线程本地变量）让每个线程拥有变量副本，避免不同请求直接共享同一个值。

### 怎么用

使用 `ThreadLocal<T>` 的基本流程是 `set`、`get`、`remove`。在 Web 服务中，过滤器或拦截器可以在请求进入时写入上下文，在请求结束的 finally 中清理。线程池会复用线程，因此 `remove` 不是可选动作；如果不清理，下一个请求可能读到上一个请求的数据。

ThreadLocal 不是线程安全容器，也不是跨线程传递上下文的自动方案。异步任务、线程池切换和虚拟线程场景都要重新审视上下文传播方式。需要跨线程传递时，可显式传参，或使用框架提供的上下文传播能力。

### 试一试

```java
public class ThreadLocalDemo { // 定义演示类
    static final ThreadLocal<String> TL = new ThreadLocal<>(); // 创建线程本地变量
    public static void main(String[] args) { // 程序入口
        TL.set("trace-1"); // 写入当前线程上下文
        System.out.println(TL.get()); // 输出 trace-1
        TL.remove(); // 清理当前线程上下文
    } // 结束入口
} // 结束类
// 预期效果：输出 trace-1，然后清理 ThreadLocal。
```

### ⚠️ 常见坑

- **坑 1：线程池中不 remove** — 线程复用会导致数据串扰和内存泄漏，必须在 finally 中清理。
- **坑 2：以为子线程能自动读取父线程值** — 普通 ThreadLocal 不会自动传给新线程。
- **坑 3：存放大对象** — 大对象随线程长期存活会放大内存压力。

### 进阶说明

补充说明（来源：标准 Java Web 并发入门大纲）：MDC 日志 traceId、Spring 事务上下文和安全上下文都常见 ThreadLocal 思路，但框架通常封装了清理和传播逻辑。

---

## 并发容器（Concurrent Collections）

> 💡 **为什么需要并发容器？**

多个线程同时修改 `HashMap`、`ArrayList` 这类普通集合会出现数据覆盖、结构损坏或异常。并发容器（Concurrent Collections）为高频共享集合场景提供更合适的数据结构。

### 怎么用

常用并发容器包括 `ConcurrentHashMap`、`CopyOnWriteArrayList`、`ConcurrentLinkedQueue` 和 `BlockingQueue`。读多写少的监听器列表可以用 CopyOnWriteArrayList；高并发映射表用 ConcurrentHashMap；生产消费模型用 BlockingQueue。选择并发容器不等于所有复合逻辑都安全，例如“先判断不存在再插入”应使用 `putIfAbsent` 或 `computeIfAbsent`。

并发容器与锁的关系是替代部分手写锁，而不是消灭所有同步需求。如果一次操作涉及多个容器或多个字段，仍然需要事务、锁或更高层状态机保证一致性。

### 试一试

```java
import java.util.concurrent.*; // 引入并发容器
public class ConcurrentMapDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        ConcurrentHashMap<String, Integer> map = new ConcurrentHashMap<>(); // 创建并发 Map
        map.computeIfAbsent("java", k -> 21); // 不存在时原子计算并写入
        System.out.println(map.get("java")); // 输出 21
    } // 结束入口
} // 结束类
// 预期效果：输出 21。
```

### ⚠️ 常见坑

- **坑 1：get 后 put 仍有竞态** — 两步之间其他线程可能修改，应使用原子复合方法。
- **坑 2：CopyOnWrite 用在高频写** — 每次写都复制数组，写多场景成本很高。
- **坑 3：遍历结果当强一致快照** — 很多并发容器迭代是弱一致视图，不保证看到所有最新修改。

### 进阶说明

横向对比：普通集合加锁简单但吞吐受限；并发容器针对特定访问模式优化；不可变集合适合发布后不再修改的数据。选型要看读写比例和一致性需求。

---

## 中断、取消与超时（Interruption / Cancellation / Timeout）

> 💡 **为什么需要中断、取消与超时？**

并发任务不能只考虑启动，也要考虑如何停止。接口超时、用户取消、应用关闭和线程池回收时，如果任务不响应取消，就会继续占用线程、连接和锁，最终拖垮服务。

### 怎么用

Java 线程中断（Interruption）是一种协作式取消信号。调用 `interrupt()` 不会强制杀死线程，而是设置中断标记；阻塞方法如 `sleep`、`wait`、`join` 可能抛出 `InterruptedException`。业务代码捕获该异常后应恢复中断状态或尽快退出，不要静默吞掉。异步任务要配合超时，例如 `Future.get(timeout)`、`CompletableFuture.orTimeout`、HTTP 客户端超时和数据库查询超时。

设计取消时要把资源释放放在 finally 中。任务被取消后，连接、文件句柄、锁和临时数据都要清理。线程池关闭时，先 `shutdown` 停止接收新任务，再等待已有任务结束，超时后才考虑 `shutdownNow` 发送中断。

### 试一试

```java
public class InterruptDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        Thread t = new Thread(() -> { // 创建工作线程
            while (!Thread.currentThread().isInterrupted()) {} // 轮询中断标记
        }); // 结束线程定义
        t.start(); // 启动线程
        t.interrupt(); // 发送取消信号
        t.join(); // 等待线程退出
        System.out.println("cancelled"); // 输出 cancelled
    } // 结束入口
} // 结束类
// 预期效果：线程收到中断后退出，输出 cancelled。
```

### ⚠️ 常见坑

- **坑 1：吞掉 InterruptedException** — 中断信号被清除后上层不知道任务应取消，应恢复中断或返回。
- **坑 2：只有客户端超时没有服务端取消** — 调用方不等了，服务端任务仍可能继续占资源。
- **坑 3：用 stop 强杀线程** — `Thread.stop` 已过时且危险，会破坏对象状态。

### 进阶说明

补充说明（来源：标准并发入门大纲）：取消、超时和资源释放应一起设计。没有取消策略的异步系统，最终会在故障时积压大量无意义任务。

---

## 背压与限流（Backpressure and Rate Limiting）

> 💡 **为什么需要背压与限流？**

并发能力不是无限的。上游请求太快、下游数据库太慢、队列持续增长时，如果系统不反馈压力，就会把内存、线程池和连接池全部耗尽。

### 怎么用

背压（Backpressure）表示下游处理不过来时，向上游传递“慢一点”的信号。限流（Rate Limiting）则主动限制进入系统的请求量。Java 服务中常见手段包括有界队列、线程池拒绝策略、Semaphore、令牌桶、连接池上限和消息队列消费速率控制。有界队列非常重要，因为无界队列会把压力变成内存问题。

设计时先保护最稀缺资源：数据库连接、外部接口配额、CPU 或内存。拒绝请求并不一定是失败，明确返回限流错误比让所有请求超时更可控。对核心业务可以排队更久，对非核心业务应快速失败或降级。

### 试一试

```java
import java.util.concurrent.*; // 引入信号量
public class LimitDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        Semaphore limit = new Semaphore(1); // 只允许一个并发
        boolean ok = limit.tryAcquire(1, TimeUnit.SECONDS); // 尝试获取许可
        System.out.println(ok); // 输出 true
        limit.release(); // 释放许可
    } // 结束入口
} // 结束类
// 预期效果：输出 true，表示请求获得并发许可。
```

### ⚠️ 常见坑

- **坑 1：队列无限大** — 短期看不丢请求，长期会造成 OOM 和超长延迟。
- **坑 2：只限流入口不管下游** — 数据库和第三方接口仍可能被内部并发打爆。
- **坑 3：限流没有监控** — 不知道被拒绝多少请求，就无法判断容量是否充足。

### 进阶说明

横向对比：限流控制进入速度，背压传递处理压力，降级减少非核心工作，熔断避免持续调用故障下游。它们常一起使用，但解决的问题不同。

---

## 并发可观测性（Concurrency Observability）

> 💡 **为什么需要并发可观测性？**

并发问题往往不是稳定复现的单元测试失败，而是高峰期偶发超时、线程池打满或锁竞争。并发可观测性把线程数、队列长度、拒绝次数、锁等待和任务耗时暴露出来，让问题能被定位。

### 怎么用

线程池应监控核心指标：活跃线程数、队列长度、已完成任务数、拒绝次数和任务耗时。锁竞争可以通过线程 dump、JFR 事件和监控平台观察。异步任务要记录 traceId，否则跨线程后日志断裂。虚拟线程场景也要观察下游连接池和阻塞点，因为线程变轻并不代表数据库连接变多。

排查时先看宏观指标，再抓现场。队列持续增长说明生产速度大于消费速度；拒绝次数增加说明限流或容量不足；大量线程 BLOCKED 说明锁竞争；大量 WAITING 可能是连接池、队列或条件等待。没有这些指标，并发调优只能凭感觉。

### 试一试

```java
import java.util.concurrent.*; // 引入线程池
public class PoolMetricDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        ThreadPoolExecutor pool = (ThreadPoolExecutor) Executors.newFixedThreadPool(1); // 创建线程池
        System.out.println(pool.getActiveCount()); // 输出活跃线程数
        pool.shutdown(); // 关闭线程池
    } // 结束入口
} // 结束类
// 预期效果：通常输出 0，演示可以读取线程池指标。
```

### ⚠️ 常见坑

- **坑 1：只监控接口耗时** — 看不到队列和锁等待，无法定位并发瓶颈。
- **坑 2：异步日志丢 traceId** — 跨线程后链路断开，排查只能靠时间猜测。
- **坑 3：虚拟线程不监控** — 虚拟线程数量多也要观察阻塞点和下游容量。

### 进阶说明

补充说明（来源：标准线上稳定性入门大纲）：并发设计必须配合指标、日志和线程 dump，否则上线后很难判断瓶颈来自 CPU、锁、队列还是下游。

---

### ✅ 你已经学会了什么

- [ ] 我能区分线程和进程，并知道 JVM 进程内有多个线程。
- [ ] 我能识别 Java 线程状态并用于线程 dump 排查。
- [ ] 我能区分并发和并行，按 IO 密集或 CPU 密集选择策略。
- [ ] 我能区分同步和异步，并知道异步必须处理异常和超时。
- [ ] 我能使用 synchronized 保护临界区。
- [ ] 我能说明 volatile 的可见性边界和不能保证自增原子性。
- [ ] 我能使用 Lock 和 ReentrantLock，并在 finally 中释放锁。
- [ ] 我知道死锁的形成条件和固定加锁顺序的预防方法。
- [ ] 我能用无状态、不可变、原子类或锁保证线程安全。
- [ ] 我能读懂线程池核心参数和有界队列的重要性。
- [ ] 我知道 JUC 常用工具的适用场景。
- [ ] 我理解 AQS 是许多同步器的底层框架。
- [ ] 我知道 Fork Join 适合分治型 CPU 任务。
- [ ] 我能使用 CAS 做原子状态更新，并知道 ABA 风险。
- [ ] 我知道 Virtual Threads 在 Java 21 正式发布，适合 IO 密集任务。
- [ ] 我知道 Structured Concurrency 到 JDK 26 仍为预览 API，生产要谨慎。
- [ ] 我能用 Java 内存模型和 Happens-Before 解释可见性。
- [ ] 我能正确使用 ThreadLocal，并在线程池中清理。
- [ ] 我能按读写模式选择 ConcurrentHashMap、CopyOnWriteArrayList 或 BlockingQueue。
- [ ] 我能用中断、取消和超时让任务及时释放资源。
- [ ] 我能用背压和限流保护线程池、队列和下游服务。
- [ ] 我能通过线程池指标、线程 dump 和 JFR 观察并发问题。

### 📚 延伸阅读

- 想深入了解：搜索 "Java Concurrency in Practice"
- 想深入了解：搜索 "OpenJDK JEP 444 Virtual Threads"
- 想深入了解：搜索 "OpenJDK JEP 525 Structured Concurrency"
- 相关知识点：操作系统线程调度、JVM 线程 dump、Spring Web 并发模型、数据库连接池。
