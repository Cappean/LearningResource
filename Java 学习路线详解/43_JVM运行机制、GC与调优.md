# JVM运行机制、GC与调优（Java Virtual Machine）

> 📌 **适用版本**：Java 8+ 通用；ZGC 在 Java 15 正式，JDK 24 起移除非分代 ZGC 模式。
> 🎯 **学习优先级**：必学：JVM 决定 Java 程序如何运行、分配内存、回收对象和处理线上故障。
> 📖 **前置要求**：建议先看 06_Java异常处理、IO流与反射.md、42_Java并发编程体系.md。

---

## JVM 内存结构（Runtime Data Areas）

> 💡 **为什么需要 JVM 内存结构？**

线上出现 `OutOfMemoryError`、栈溢出或 GC 频繁时，第一步要知道问题发生在哪块内存。JVM 内存结构（Runtime Data Areas）把运行时数据分成堆、栈、方法区、程序计数器和本地方法栈，帮助你定位对象、局部变量、类元数据和线程执行位置。

### 怎么用

Java 堆（Heap）存放大多数对象，是 GC 的主要工作区。虚拟机栈（Java Virtual Machine Stack）存放每个方法调用的栈帧，包括局部变量表、操作数栈和返回信息。方法区在 HotSpot 中由元空间（Metaspace）承载，主要放类元数据。程序计数器记录当前线程执行位置，本地方法栈服务 native 调用。排查时要把错误和区域对应起来：堆 OOM 看对象增长，栈溢出看递归和栈深度，元空间 OOM 看类加载数量。

### 试一试

```java
public class MemoryAreaDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        long max = Runtime.getRuntime().maxMemory(); // 获取最大堆内存
        long total = Runtime.getRuntime().totalMemory(); // 获取当前堆大小
        System.out.println("maxMB=" + max / 1024 / 1024); // 输出最大堆 MB
        System.out.println("totalMB=" + total / 1024 / 1024); // 输出当前堆 MB
    } // 结束入口
} // 结束类
// 预期效果：输出当前 JVM 的最大堆和已分配堆大小。
```

### ⚠️ 常见坑

- **坑 1：把 JVM 内存都叫堆** — 线程栈、元空间、直接内存不在普通 Java 堆里，排查命令和参数不同。
- **坑 2：只调大堆不找原因** — 堆变大可能延迟 OOM，但对象泄漏仍会继续增长。

---

## JVM 生命周期（JVM Lifecycle）

> 💡 **为什么需要 JVM 生命周期？**

服务启动慢、关闭不释放资源或容器里进程异常退出，都和 JVM 生命周期有关。理解启动、类加载、运行、关闭钩子和进程退出，才能写出可靠的服务启动与优雅停机逻辑。

### 怎么用

JVM 从执行 `main` 方法开始运行，所有非守护线程结束或调用 `System.exit` 后退出。关闭钩子（Shutdown Hook）可用于释放资源，但不能做耗时不确定的复杂逻辑。Spring Boot 服务通常通过容器信号触发优雅停机，JVM 收到 SIGTERM 后框架关闭线程池、连接池和 Web 容器。

### 试一试

```java
public class LifecycleDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        Runtime.getRuntime().addShutdownHook(new Thread(() -> System.out.println("bye"))); // 注册关闭钩子
        System.out.println("running"); // 输出运行中
    } // main 结束后 JVM 退出
} // 结束类
// 预期效果：先输出 running，JVM 退出前输出 bye。
```

### ⚠️ 常见坑

- **坑 1：守护线程保存关键数据** — JVM 退出时不会等待守护线程完成，关键刷盘任务不要依赖守护线程。
- **坑 2：关闭钩子里阻塞太久** — 容器有终止超时，超时后会强杀进程。

---

## 主流虚拟机（Mainstream JVM Implementations）

> 💡 **为什么需要了解主流虚拟机？**

不同 JVM 的 GC、JIT、诊断工具和商业支持有差异。大多数 Java 服务运行在 HotSpot，但企业也可能选择 OpenJ9、GraalVM 或云厂商发行版。

### 怎么用

HotSpot 是 OpenJDK 主流实现，生态和资料最丰富。Eclipse OpenJ9 更强调内存占用和启动表现。GraalVM 支持高级 JIT 和 Native Image，但 Native Image 与普通 JVM 的反射、动态代理和类加载行为不同。实际选型先看兼容性、长期支持、容器表现、工具链和团队经验。

### 试一试

```bash
# 查看当前 JVM 发行版和版本
java -version # 输出 JVM 版本、发行版和运行时信息
# 预期效果：看到 OpenJDK、HotSpot、Temurin、Oracle 或其他发行版信息。
```

### ⚠️ 常见坑

- **坑 1：把 JDK 发行版等同 JVM 实现** — Temurin、Oracle JDK、Corretto 常基于 HotSpot，OpenJ9 才是不同实现。
- **坑 2：盲目切换 GraalVM Native Image** — 原生镜像不是“更快 JVM”，它有构建约束和运行时特性差异。

---

## Java 代码执行流程（Java Execution Flow）

> 💡 **为什么需要 Java 代码执行流程？**

从 `.java` 到运行结果，中间经历编译、类加载、字节码解释、JIT 编译和运行时优化。理解这个流程，才能解释为什么第一次请求慢、为什么热点代码会被优化、为什么反射和动态生成类会影响启动。

### 怎么用

`javac` 把源代码编译成 `.class` 字节码，类加载器把字节码加载进 JVM，解释器先执行字节码，热点代码由即时编译器（Just-In-Time Compiler, JIT）编译成本地机器码。JIT 会根据运行画像做内联、逃逸分析和锁消除等优化，但优化依赖真实运行行为。

### 试一试

```bash
# 编译并运行最小 Java 程序
javac Hello.java # 把 Hello.java 编译成 Hello.class
java Hello # 启动 JVM 并执行 main 方法
# 预期效果：如果 Hello.java 中打印 hello，则控制台输出 hello。
```

### ⚠️ 常见坑

- **坑 1：以为 Java 只解释执行** — 现代 JVM 会对热点代码做 JIT 编译。
- **坑 2：只看源码不看运行期** — 反射、代理、泛型擦除和 JIT 优化都发生在源码之后的阶段。

---

## 类加载器（ClassLoader）

> 💡 **为什么需要类加载器？**

同名类在不同类加载器下可以被视为不同类型，插件系统、应用服务器、热部署和 SPI 都依赖类加载器。类冲突、`ClassNotFoundException` 和 `ClassCastException` 经常与类加载器有关。

### 怎么用

JDK 9+ 常见加载器包括 Bootstrap、Platform 和 Application ClassLoader。应用代码通常由 AppClassLoader 加载，JDK 平台类由更上层加载器加载。排查类冲突时看类来自哪个 JAR、由哪个加载器加载，以及是否存在多个版本。

### 试一试

```java
public class ClassLoaderDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        ClassLoader loader = ClassLoaderDemo.class.getClassLoader(); // 获取当前类加载器
        System.out.println(loader.getClass().getName()); // 输出加载器类名
        System.out.println(String.class.getClassLoader()); // Bootstrap 通常显示 null
    } // 结束入口
} // 结束类
// 预期效果：输出应用类加载器名称，并看到 String 的加载器为 null。
```

### ⚠️ 常见坑

- **坑 1：只看类名判断相同类型** — JVM 判断类型还包含类加载器，类名相同也可能不能强转。
- **坑 2：把所有 ClassNotFound 都归因依赖缺失** — 也可能是模块路径、类加载隔离或打包方式问题。

---

## 加载过程与双亲委派（Class Loading Process / Parent Delegation）

> 💡 **为什么需要加载过程与双亲委派？**

类什么时候初始化、静态代码块何时执行、为什么不能轻易覆盖 `java.lang.String`，都由类加载过程和双亲委派机制决定。理解它能避免启动副作用和类冲突。

### 怎么用

类生命周期包括加载、验证、准备、解析、初始化、使用和卸载。双亲委派（Parent Delegation）指类加载器先委托父加载器尝试加载，父加载器找不到才自己加载。这样能保证 JDK 核心类优先由上层加载器加载，避免基础类被应用 JAR 覆盖。框架可能为了插件隔离打破部分委派规则，但这是有边界的设计。

### 试一试

```java
public class InitDemo { // 定义演示类
    static { System.out.println("init"); } // 类初始化时执行
    public static void main(String[] args) throws Exception { // 程序入口
        Class.forName("InitDemo"); // 主动触发类加载和初始化
        System.out.println("done"); // 输出 done
    } // 结束入口
} // 结束类
// 预期效果：输出 init，然后输出 done。
```

### ⚠️ 常见坑

- **坑 1：把加载和初始化混为一谈** — 加载不一定立刻执行静态初始化。
- **坑 2：随意自定义类加载器** — 破坏委派会带来安全和兼容性风险，必须明确隔离目标。

---

## 字节码（Bytecode）

> 💡 **为什么需要字节码？**

字节码（Bytecode）是 JVM 真正执行和验证的中间形式。理解字节码能帮助你看懂 lambda、泛型擦除、动态代理、AOP 增强和性能工具如何工作。

### 怎么用

用 `javap -c` 可以查看 `.class` 文件中的指令。字节码基于操作数栈，常见指令包括加载局部变量、调用方法、跳转和返回。入门阶段不需要背所有指令，但要知道源代码结构不等于运行结构，例如字符串拼接、switch、lambda 都可能被编译器转换。

### 试一试

```bash
# 反汇编一个已编译类
javap -c Hello # 查看 Hello.class 的字节码指令
# 预期效果：看到 main 方法中的 getstatic、ldc、invokevirtual 等指令。
```

### ⚠️ 常见坑

- **坑 1：只用源码推断性能** — 编译器和 JIT 会改变执行形态，热点问题要结合字节码和运行数据。
- **坑 2：手改字节码无验证** — 非法字节码会导致 VerifyError 或运行时崩溃。

---

## 垃圾回收器、策略与算法（Garbage Collector / Strategy / Algorithm）

> 💡 **为什么需要 GC 体系？**

Java 自动回收对象，但 GC 停顿、吞吐下降和堆占用异常仍然会影响接口延迟。理解回收器、策略和算法，才能选择合适参数并读懂 GC 日志。

### 怎么用

垃圾回收（Garbage Collection, GC）首先判断对象是否可达，主流 JVM 采用可达性分析（Reachability Analysis）。常见算法包括标记-清除、标记-整理、复制和分代收集。回收器是这些策略的工程实现：Serial 简单，Parallel 重吞吐，G1 平衡停顿和吞吐，ZGC 追求低延迟。Java 9 之后 G1 成为默认 GC；低延迟服务可评估 ZGC，批处理可评估 Parallel。

### 试一试

```bash
# 启用 G1 并打印 GC 日志
java -Xms256m -Xmx256m -XX:+UseG1GC -Xlog:gc* Hello # 固定堆并输出 GC 日志
# 预期效果：程序运行时控制台出现 GC 初始化和回收信息。
```

### ⚠️ 常见坑

- **坑 1：只问哪个 GC 最好** — 不同服务目标不同，低延迟、吞吐和内存占用不可同时最优。
- **坑 2：不看 GC 日志就调参数** — 没有证据的参数调整可能掩盖真正的对象分配问题。

### 进阶说明

补充说明（来源：标准 JVM 入门大纲）：还应理解 Minor GC、Major GC、Full GC、Region、Remembered Set 和对象晋升，因为它们是阅读 GC 日志的基本词汇。

---

## Stop-The-World（Stop-The-World）

> 💡 **为什么需要 Stop-The-World？**

接口偶发延迟飙升时，业务线程可能不是在执行慢 SQL，而是在 GC 或安全点暂停。Stop-The-World（STW）表示 JVM 暂停所有或大部分应用线程，以完成某些需要一致视图的工作。

### 怎么用

STW 不只来自 Full GC，类重定义、偏向锁撤销、线程 dump、安全点操作也可能触发。分析时结合 GC 日志、JFR、APM 延迟曲线和系统时间线，判断停顿发生的时刻和持续时间。降低 STW 不是单纯“调小堆”，还要减少分配速率、优化对象生命周期、选择合适回收器。

### 试一试

```bash
# 观察安全点和 GC 信息
java -Xlog:safepoint,gc Hello # 输出安全点和 GC 相关日志
# 预期效果：程序运行时显示安全点统计或 GC 事件。
```

### ⚠️ 常见坑

- **坑 1：把所有停顿都怪 GC** — 线程池耗尽、系统调用、锁竞争也会造成请求停顿。
- **坑 2：只看平均延迟** — STW 影响的是尾延迟，必须看 P95、P99 和最大值。

---

## 内存分配和回收（Memory Allocation and Reclamation）

> 💡 **为什么需要内存分配和回收？**

高 QPS 服务如果每个请求创建大量临时对象，GC 压力会迅速上升。理解对象如何分配、何时晋升、何时回收，可以指导代码减少无谓分配和保留。

### 怎么用

对象通常在堆上分配，短命对象很快被年轻代回收，存活较久的对象会晋升到老年代。逃逸分析可能让某些对象标量替换或栈上分配，但不要把它当成可依赖的语义保证。开发中重点关注大对象、缓存集合、ThreadLocal、静态 Map 和未关闭资源，它们最容易造成对象长期可达。

### 试一试

```java
import java.util.*; // 引入集合
public class AllocationDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        List<byte[]> list = new ArrayList<>(); // 创建列表保存对象引用
        list.add(new byte[1024]); // 分配 1KB 数组并保持可达
        System.out.println(list.size()); // 输出 1
    } // 结束入口
} // 结束类
// 预期效果：输出 1；数组因被列表引用而暂时不能回收。
```

### ⚠️ 常见坑

- **坑 1：缓存没有上限** — 静态 Map 或本地缓存无限增长会造成堆泄漏。
- **坑 2：ThreadLocal 不清理** — 在线程池中值会随线程长期存活，应在 finally 中 remove。

---

## JVM 调优分析方法（Performance Tuning Methodology）

> 💡 **为什么需要调优分析方法？**

JVM 调优不是背参数，而是用证据定位瓶颈。没有分析方法，容易把堆、线程数和 GC 参数越调越乱，最后既没有解决延迟，也降低了吞吐。

### 怎么用

先明确目标：降低 P99 延迟、减少 Full GC、降低 CPU、提高吞吐还是缩短启动。再收集证据：GC 日志、堆 dump、线程 dump、JFR、指标曲线和压测数据。然后提出单个假设并做小步验证，例如“分配速率过高导致年轻代 GC 频繁”，对应验证对象分配热点，而不是直接换 GC。

### 试一试

```bash
# 对正在运行的 Java 进程抓取一次线程栈
jcmd <pid> Thread.print # 将 <pid> 替换为真实 Java 进程号
# 预期效果：输出线程名称、状态和堆栈，用于定位锁等待或阻塞。
```

### ⚠️ 常见坑

- **坑 1：一次改多个参数** — 无法知道哪个参数起作用，调优应一次只验证一个主要假设。
- **坑 2：只在本地小数据验证** — JVM 行为与堆大小、并发量和对象生命周期强相关，必须贴近生产。

---

## 常用工具与参数设置（JVM Tools and Options）

> 💡 **为什么需要工具与参数？**

线上问题需要快速、低风险地观察 JVM 状态。`jcmd`、`jstack`、`jmap`、JFR、VisualVM 和 GC 日志参数能把“感觉慢”变成可分析的数据。

### 怎么用

Java 9+ 统一日志推荐使用 `-Xlog`，例如 `-Xlog:gc*:file=gc.log:time,uptime,level,tags`。`jcmd` 是综合诊断入口，可以打印 VM 参数、线程、类直方图、启动 JFR。生产抓堆 dump 风险较高，可能暂停进程或生成大文件，应在容量和窗口允许时执行。

### 试一试

```bash
# 查看 Java 进程列表
jcmd # 列出当前用户可见的 Java 进程
jcmd <pid> VM.flags # 查看目标 JVM 的启动参数
# 预期效果：看到进程号、主类和 JVM flags。
```

### ⚠️ 常见坑

- **坑 1：生产随手 jmap dump** — 大堆 dump 可能导致明显停顿和磁盘爆满。
- **坑 2：日志没带时间** — GC 日志没有时间戳很难和监控曲线对齐。

---

## 线上故障分析（Production Incident Analysis）

> 💡 **为什么需要线上故障分析？**

真实故障通常同时出现 CPU 高、线程积压、GC 增多和接口超时。线上故障分析要在不扩大影响的前提下快速保留现场、定位主因并恢复服务。

### 怎么用

先判断影响面：单实例还是全链路，CPU、内存、线程、磁盘、网络哪个先异常。然后保留轻量证据：指标截图、GC 日志、线程 dump、慢查询、错误日志。高 CPU 看热点线程和火焰图，内存增长看对象直方图和堆 dump，线程耗尽看线程池、连接池和锁等待。恢复优先级高于完美根因，必要时先限流、扩容、回滚或重启，再做离线分析。

### 试一试

```bash
# Linux 上找到 CPU 高的线程并映射到 Java 线程
top -H -p <pid> # 查看目标进程内线程 CPU
printf '%x\n' <tid> # 将线程 id 转为十六进制 nid
jcmd <pid> Thread.print # 在线程栈中查找对应 nid
# 预期效果：定位高 CPU 线程的 Java 方法栈。
```

### ⚠️ 常见坑

- **坑 1：没有保留现场就重启** — 重启可能恢复服务，但根因证据丢失。
- **坑 2：把 OOM 都当堆泄漏** — 也可能是直接内存、元空间、线程栈或容器内存限制。

---

## ZGC（Z Garbage Collector）

> 💡 **为什么需要 ZGC？**

低延迟服务希望在大堆下仍保持毫秒级停顿，例如交易、推荐和实时接口。ZGC（Z Garbage Collector）通过并发标记、并发整理和负载屏障等机制减少 STW 时间。

### 怎么用

ZGC 在 JDK 15 正式可用；分代 ZGC（Generational ZGC）在 JDK 21 引入，JDK 24 起非分代 ZGC 被移除，来源：https://openjdk.org/jeps/490 。在现代 JDK 中使用 `-XX:+UseZGC` 即可启用当前 ZGC 模式。选择 ZGC 前要确认目标是低延迟而不是最高吞吐，并观察内存占用、CPU 成本和对象分配速率。

### 试一试

```bash
# 使用 ZGC 运行程序
java -XX:+UseZGC -Xms1g -Xmx1g -Xlog:gc* Hello # 固定 1GB 堆并启用 ZGC
# 预期效果：GC 日志中显示使用 ZGC，停顿阶段通常很短。
```

### ⚠️ 常见坑

- **坑 1：认为 ZGC 永远更快** — ZGC 主要优化停顿时间，不一定提高吞吐。
- **坑 2：使用旧资料配置非分代 ZGC** — JDK 24 起非分代模式已移除，旧参数和旧结论要重新验证。

### 进阶说明

横向对比：G1 是通用默认选择，适合大多数服务；Parallel 适合吞吐优先批处理；ZGC 适合低延迟大堆服务。选型要用压测和生产指标验证，而不是只看名称。

---

## JIT 编译与运行时优化（Just-In-Time Compilation）

> 💡 **为什么需要 JIT 编译与运行时优化？**

同一段 Java 代码运行一段时间后可能变快，因为 JVM 会识别热点方法并编译成本地机器码。理解即时编译（Just-In-Time Compilation, JIT）能解释预热、内联、逃逸分析和线上性能抖动。

### 怎么用

JVM 先解释执行字节码，同时收集方法调用次数、分支概率和类型信息。达到阈值后，JIT 把热点代码编译成本地机器码，并做方法内联、锁消除、标量替换和分支优化。压测时要考虑预热阶段，否则第一次请求、刚扩容实例或刚重启服务的性能不能代表稳定状态。

JIT 优化依赖运行画像，因此过度反射、频繁生成类、类型分布剧烈变化会影响优化效果。调优时不要只看源码复杂度，还要看热点路径是否稳定、对象是否逃逸、锁是否真的竞争。需要观察时可以用 JFR、JITWatch 或 `-XX:+PrintCompilation` 等手段，但生产开启详细编译日志要控制成本。

### 试一试

```bash
# 打印方法编译信息
java -XX:+PrintCompilation Hello # 运行时输出部分 JIT 编译事件
# 预期效果：控制台出现方法名和编译层级信息，短程序可能输出较少。
```

### ⚠️ 常见坑

- **坑 1：压测不预热** — 冷启动阶段 JIT 尚未充分优化，数据会低估稳定性能。
- **坑 2：把微基准写成普通循环** — JIT 可能把无用计算消除，应使用 JMH 这类基准工具。
- **坑 3：认为 JIT 一定只会优化** — 去优化、类加载变化和代码缓存压力也可能造成性能波动。

### 进阶说明

补充说明（来源：标准 JVM 性能入门大纲）：JIT 与解释器、分层编译、代码缓存和逃逸分析共同决定运行期性能，排查低延迟服务时要把预热和重启纳入容量评估。

---

## GC 日志阅读（GC Log Analysis）

> 💡 **为什么需要 GC 日志阅读？**

GC 日志是判断内存问题的第一手证据。没有日志，只能猜测是对象分配太快、老年代增长、Full GC、元空间膨胀还是回收器选择不合适。

### 怎么用

Java 9+ 推荐统一日志格式，常用参数是 `-Xlog:gc*:file=gc.log:time,uptime,level,tags`。阅读日志时先看回收器名称、堆大小、每次 GC 前后占用、停顿时间、触发原因和 Full GC 次数。年轻代 GC 频繁通常意味着分配速率高；老年代持续上升要警惕长生命周期对象；Full GC 频繁要结合堆 dump 分析保留对象。

GC 日志必须和业务监控对齐。单看一次停顿无法判断影响，要把 GC 时间点和接口 P99、CPU、内存、线程池、数据库连接池放到同一时间线上。日志文件要设置滚动策略，避免长时间运行后写满磁盘。

### 试一试

```bash
# 输出带时间戳的 GC 日志到文件
java -Xlog:gc*:file=gc.log:time,uptime,level,tags Hello # 运行程序并写 gc.log
tail -n 5 gc.log # 查看最后几行 GC 日志
# 预期效果：gc.log 中包含 GC 初始化、堆信息或回收事件。
```

### ⚠️ 常见坑

- **坑 1：只看停顿时间不看频率** — 单次停顿短但每秒多次 GC，同样会吞掉大量 CPU。
- **坑 2：忽略触发原因** — Allocation Failure、Metadata GC Threshold、System.gc 的处理方向不同。
- **坑 3：没有日志滚动** — 高流量服务的 GC 日志可能持续增长，影响磁盘稳定性。

### 进阶说明

横向对比：GC 日志适合低成本长期观察，JFR 适合关联分配热点和运行事件，堆 dump 适合分析对象保留关系。三者结合比单一工具可靠。

---

## 容器内存与 JVM 参数（Container Memory and JVM Options）

> 💡 **为什么需要容器内存与 JVM 参数？**

Java 服务在 Docker 或 Kubernetes 中运行时，容器限制的内存不等于物理机内存。JVM 如果没有正确感知容器限制，或者堆、直接内存、线程栈总和超过限制，就可能被容器 OOMKill。

### 怎么用

现代 JDK 已支持容器感知，但仍要显式规划内存。总内存大致包括 Java 堆、元空间、线程栈、直接内存、代码缓存、GC 结构和 native 内存。常见做法是用 `-XX:MaxRAMPercentage` 按容器内存比例设置堆，或者直接用 `-Xms`、`-Xmx` 固定堆；同时为非堆内存留余量。线程数越多，线程栈总量越大；Netty、NIO 和压缩库可能使用直接内存。

Kubernetes 中还要区分 request 和 limit。request 影响调度，limit 决定容器可用上限。Java 进程被 OOMKill 时，应用日志可能没有 `OutOfMemoryError`，需要查看 Pod 事件和容器退出码。调参时要同时观察 JVM 内存指标和容器内存指标。

### 试一试

```bash
# 按容器内存比例设置最大堆
java -XX:MaxRAMPercentage=70 -XshowSettings:vm -version # 显示 JVM 计算出的堆大小
# 预期效果：输出 Max. Heap Size，便于确认容器内堆上限。
```

### ⚠️ 常见坑

- **坑 1：Xmx 等于容器 limit** — 非堆内存没有空间，容易被 OOMKill。
- **坑 2：只看 JVM 堆指标** — 直接内存、线程栈和 native 内存也会占用容器内存。
- **坑 3：本地 JDK 版本太旧** — 老版本容器感知能力不足，容器内行为可能和预期不同。

### 进阶说明

补充说明（来源：云原生 Java 运维入门大纲）：容器化 Java 调优要把 JVM 参数、Kubernetes 资源限制、探针超时和滚动发布策略一起考虑，否则扩容和重启会带来新的抖动。

---

## 堆 Dump 与对象保留分析（Heap Dump / Retained Objects）

> 💡 **为什么需要堆 Dump 与对象保留分析？**

内存持续增长时，只看 GC 日志只能知道“回收不掉”，不能直接知道谁持有对象。堆 Dump（Heap Dump）记录某一时刻堆中对象和引用关系，是分析内存泄漏、缓存膨胀和大对象保留的重要证据。

### 怎么用

生成堆 Dump 前先评估风险：大堆导出会占用磁盘并可能暂停应用，生产环境应选择故障副本、低峰期或自动 OOM dump。常用参数包括 `-XX:+HeapDumpOnOutOfMemoryError` 和 `-XX:HeapDumpPath=/path`。分析工具可以使用 Eclipse MAT、VisualVM 或商业 APM，重点看 Dominator Tree、Retained Size、GC Roots 和重复大对象。

对象泄漏的关键不是“对象多”，而是“为什么仍然可达”。常见根源包括静态集合、未清理 ThreadLocal、监听器未注销、缓存无上限、线程未结束和类加载器泄漏。分析时从最大保留对象开始，沿引用链找到业务代码入口，再决定是加过期策略、清理引用还是缩短对象生命周期。

### 试一试

```bash
# OOM 时自动生成堆 Dump
java -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=./heap.hprof Hello # 配置 OOM dump
# 预期效果：若发生 OOM，当前目录生成 heap.hprof 供离线分析。
```

### ⚠️ 常见坑

- **坑 1：线上随意 dump 大堆** — 可能造成长暂停和磁盘写满，应评估影响。
- **坑 2：只看 Shallow Size** — 真正影响回收的是 Retained Size 和引用链。
- **坑 3：发现大对象就删除代码** — 大对象可能是正常缓存，先确认增长趋势和生命周期。

### 进阶说明

补充说明（来源：JVM 故障分析入门大纲）：堆 Dump 应与 GC 日志和业务时间线一起看。一次快照只能说明当时状态，连续快照才能判断增长趋势。

---

## 元空间与类加载泄漏（Metaspace and ClassLoader Leak）

> 💡 **为什么需要元空间与类加载泄漏？**

有些 OOM 不是堆满，而是元空间（Metaspace）耗尽。动态代理、脚本引擎、热部署、频繁创建类加载器和字节码增强都可能导致类元数据持续增长。

### 怎么用

元空间存放类元数据，默认使用本地内存。可以通过 `-XX:MaxMetaspaceSize` 设置上限，通过 `jcmd <pid> VM.metaspace`、类加载数量指标和 GC 日志观察变化。类卸载要求类本身、类加载器和实例都不可达；如果某个静态引用、线程上下文类加载器或缓存持有旧类加载器，就会导致整批类无法卸载。

Web 容器热部署时最容易出现类加载器泄漏。应用停止后，后台线程、Timer、ThreadLocal、JDBC 驱动、日志框架或全局缓存仍引用应用类，旧类加载器就无法回收。生产服务通常不依赖频繁热部署，动态生成类也要有缓存和上限。

### 试一试

```bash
# 查看目标 JVM 元空间概要
jcmd <pid> VM.metaspace # 输出 Metaspace 使用和保留信息
# 预期效果：看到 committed、used、reserved 等元空间数据。
```

### ⚠️ 常见坑

- **坑 1：堆不高就排除 OOM** — 元空间、直接内存和线程栈都可能 OOM。
- **坑 2：动态生成类无上限** — 每次请求生成新类会让元空间持续增长。
- **坑 3：热部署后线程不停止** — 旧线程持有旧类加载器，导致应用无法完全卸载。

### 进阶说明

横向对比：堆泄漏多是对象引用问题，元空间泄漏多与类加载器和动态类有关。两者都要看可达链，但根对象类型不同。

---

## JFR 事件分析（Java Flight Recorder）

> 💡 **为什么需要 JFR 事件分析？**

线程 dump 是瞬时快照，GC 日志只覆盖回收事件，很多性能问题需要连续时间线。Java Flight Recorder（JFR）能以较低开销记录 CPU、分配、锁、IO、异常、GC 和线程事件，是现代 JVM 线上分析的重要工具。

### 怎么用

JFR 可以在启动时开启，也可以用 `jcmd` 对运行中进程启动录制。分析时关注事件时间线：CPU 热点是否和接口高峰重合，分配热点来自哪些方法，锁等待集中在哪些类，异常是否被频繁创建但吞掉。JFR 文件可用 JDK Mission Control 打开，也可被部分监控平台采集。

JFR 适合低风险持续观察，但仍要控制录制时间、事件级别和文件大小。短时间故障可以开几十秒到几分钟，高频事件不要全部开启。与堆 dump 相比，JFR 更适合回答“这段时间发生了什么”；与线程 dump 相比，JFR 更适合回答“问题如何随时间发展”。

### 试一试

```bash
# 对运行中 JVM 启动 60 秒 JFR 录制
jcmd <pid> JFR.start duration=60s filename=recording.jfr # 录制运行事件
# 预期效果：60 秒后生成 recording.jfr，可用 JDK Mission Control 打开。
```

### ⚠️ 常见坑

- **坑 1：故障后才想起没有录制** — 对核心服务可保留低开销持续录制或按需触发。
- **坑 2：事件开得太细** — 文件膨胀和额外开销会影响生产稳定性。
- **坑 3：只看热点不看时间线** — 热点方法要和 GC、锁、IO、业务请求时间对齐。

### 进阶说明

补充说明（来源：JDK Mission Control/JFR 入门资料）：JFR 与 GC 日志、堆 Dump、线程 Dump 不是替代关系，而是互补证据链。
在事故复盘中，JFR 还可以帮助区分“代码突然变慢”和“外部环境变慢”。如果 CPU 热点稳定但 socket 读取、文件 IO 或锁等待事件上升，优化方向就不应只盯业务算法，而要继续检查下游、磁盘、网络或同步边界。
因此记录 JFR 时应同步保存发布版本、实例编号和压测流量信息，方便把运行事件还原到具体变更。
证据越完整，调优结论越不容易偏离事实。

---

### ✅ 你已经学会了什么

- [ ] 我能说明 JVM 堆、栈、元空间、程序计数器和本地方法栈的作用。
- [ ] 我能解释 JVM 生命周期、关闭钩子和容器优雅停机的关系。
- [ ] 我知道 HotSpot、OpenJ9、GraalVM 等主流虚拟机的差异。
- [ ] 我能描述 Java 从源码到字节码、类加载、解释执行和 JIT 的流程。
- [ ] 我能识别类加载器和类加载冲突问题。
- [ ] 我理解加载、验证、准备、解析、初始化和双亲委派机制。
- [ ] 我能用 javap 查看字节码并理解字节码的用途。
- [ ] 我知道 GC 可达性分析、常见算法和常见回收器。
- [ ] 我能解释 Stop-The-World 对接口尾延迟的影响。
- [ ] 我能分析对象分配、晋升、回收和常见内存泄漏来源。
- [ ] 我能按目标、证据、假设、验证的方式做 JVM 调优。
- [ ] 我能使用 jcmd、GC 日志、JFR、线程 dump 等工具收集证据。
- [ ] 我能处理线上 CPU 高、内存增长、线程阻塞等 JVM 相关故障。
- [ ] 我知道 ZGC 的适用场景和 JDK 24 后非分代 ZGC 移除的版本状态。
- [ ] 我能解释 JIT 编译、预热和运行时优化对性能的影响。
- [ ] 我能阅读 GC 日志中的回收器、停顿、触发原因和堆变化。
- [ ] 我能为容器中的 JVM 预留堆外、线程栈和 native 内存空间。
- [ ] 我能用堆 Dump 分析对象保留关系和内存泄漏来源。
- [ ] 我能识别元空间增长和类加载器泄漏的常见原因。
- [ ] 我能使用 JFR 观察 CPU、分配、锁、IO 和 GC 的连续事件。

### 📚 延伸阅读

- 想深入了解：搜索 "Java Virtual Machine Specification"
- 想深入了解：搜索 "OpenJDK JEP 490 ZGC"
- 想深入了解：搜索 "JDK Mission Control JFR"
- 相关知识点：Java 探针、字节码增强、并发线程 dump、容器内存限制。
