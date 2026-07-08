# Java字节码、动态代理与探针（Bytecode / Dynamic Proxy / Java Agent）

> 📌 **适用版本**：Java 8+ 通用；Unsafe 属内部敏感 API，协程/纤程在 Java 主线中主要由 Virtual Threads 承接。
> 🎯 **学习优先级**：常用：业务开发不必每天写字节码，但 AOP、监控、ORM、RPC 和诊断工具都依赖这些机制。
> 📖 **前置要求**：建议先看 43_JVM运行机制、GC与调优.md。

---

## 字节码（Java Bytecode）

> 💡 **为什么需要字节码？**

Spring AOP、Mockito、MyBatis Mapper、Lombok 和监控探针看起来像“自动生成能力”，底层往往都绕不开字节码（Bytecode）或编译期生成。理解字节码能让你知道源码、class 文件和 JVM 执行之间的差异，排查代理类、泛型擦除和线上增强问题时不会只停留在源码层。

### 怎么用

字节码是 `.class` 文件中的 JVM 指令，官方格式定义在 Java Virtual Machine Specification，来源：https://docs.oracle.com/javase/specs/ 。日常使用从两个工具开始：`javap -c` 查看指令，`javap -v` 查看常量池、方法描述符和属性。对于初学者，重点不是背指令表，而是看懂方法调用、字段访问、分支跳转和类型擦除带来的运行期形态。

字节码增强有两类常见入口：编译后改 class 文件，或类加载时通过探针修改字节码。ASM、Javassist、Byte Buddy 是常见库。ASM 最底层、性能强但门槛高；Javassist 接近源码字符串，易上手；Byte Buddy API 友好，常用于代理和 Java Agent。

### 试一试

```bash
# 查看一个类的字节码
javac Hello.java # 编译 Hello.java 为 Hello.class
javap -c Hello # 输出 Hello 的方法字节码
# 预期效果：看到 main 方法中的 getstatic、ldc、invokevirtual 等指令。
```

### ⚠️ 常见坑

- **坑 1：以源码行为推断代理行为** — 运行时可能执行的是生成类或增强类，必须确认真实 class。
- **坑 2：随意增强 JDK 核心类** — 核心类加载早、影响面大，错误增强会导致 JVM 启动失败。

### 进阶说明

补充说明（来源：标准 JVM 入门大纲）：学习字节码时应同时理解类文件结构、常量池、方法描述符、栈帧和验证器，否则只看几条指令很难解释框架行为。

---

## 动态代理（Dynamic Proxy）

> 💡 **为什么需要动态代理？**

业务代码常需要在方法前后统一加日志、事务、权限、重试和监控。如果每个方法都手写这些逻辑，代码会重复且难维护；动态代理（Dynamic Proxy）让框架在运行期生成代理对象，把横切逻辑插入调用链。

### 怎么用

JDK 动态代理基于接口，核心类是 `java.lang.reflect.Proxy` 和 `InvocationHandler`，官方 API 来源：https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/reflect/Proxy.html 。如果目标类没有接口，Spring 常用 CGLIB 或 Byte Buddy 这类基于子类的代理方式。选型时记住：JDK 代理简单、标准、适合接口；CGLIB/Byte Buddy 能代理类，但 final 类、final 方法、构造逻辑和模块访问都可能形成限制。

代理的关键是调用关系：客户端调用代理对象，代理对象在 `invoke` 中决定是否调用真实对象、是否包裹事务、是否捕获异常。不要在代理中吞掉异常，否则事务回滚和上层错误处理都会失真。

### 试一试

```java
import java.lang.reflect.*; // 引入反射代理类
interface Hello { String say(String name); } // 定义接口
class HelloImpl implements Hello { public String say(String name) { return "hi " + name; } } // 实现类
public class ProxyDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        Hello target = new HelloImpl(); // 创建真实对象
        Hello proxy = (Hello) Proxy.newProxyInstance(Hello.class.getClassLoader(), new Class[]{Hello.class},
            (p, m, a) -> "log:" + m.invoke(target, a)); // 创建代理并增加日志前缀
        System.out.println(proxy.say("java")); // 调用代理方法
    } // 结束入口
} // 结束类
// 预期效果：输出 log:hi java。
```

### ⚠️ 常见坑

- **坑 1：JDK 代理目标没有接口** — JDK 动态代理只能代理接口，类代理要用 CGLIB 或 Byte Buddy。
- **坑 2：自调用绕过代理** — 同一个类内部 `this.method()` 不经过代理对象，事务或 AOP 可能不生效。
- **坑 3：代理吞异常** — 事务框架依赖异常判断回滚，代理层必须保留异常语义。

### 进阶说明

Spring AOP 默认优先按接口代理，也可配置使用类代理。面试常问“JDK 动态代理和 CGLIB 区别”，实际开发更重要的是知道代理边界、final 限制和自调用问题。

---

## Java 探针（Java Agent / Instrumentation）

> 💡 **为什么需要 Java 探针？**

APM 监控、链路追踪、方法耗时统计和线上诊断经常要求“不改业务代码就增强方法”。Java 探针（Java Agent）通过 Instrumentation API 在 JVM 启动时或运行中挂载，对类加载过程进行观察或字节码转换。

### 怎么用

Java Agent 通常有两种入口：`premain` 随 `-javaagent` 在应用启动前加载，`agentmain` 通过 Attach API 在运行中挂载。`java.lang.instrument` 官方文档说明了类文件转换和 Instrumentation 能力，来源：https://docs.oracle.com/en/java/javase/21/docs/api/java.instrument/java/lang/instrument/package-summary.html 。初学者要先理解 Agent 权限很大，能影响所有类加载，因此必须控制增强范围、版本兼容和失败降级。

典型流程是：编写 agent JAR，清单文件声明 `Premain-Class`，在 `premain` 注册 `ClassFileTransformer`，当目标类加载时返回修改后的字节数组。真实项目通常用 Byte Buddy 简化转换逻辑，而不是直接拼 ASM 指令。

### 试一试

```java
import java.lang.instrument.Instrumentation; // 引入 Instrumentation
public class SimpleAgent { // 定义 Agent 类
    public static void premain(String args, Instrumentation inst) { // JVM 启动前调用
        System.out.println("agent loaded"); // 输出探针已加载
    } // 结束 premain
} // 结束类
// 预期效果：打成带 Premain-Class 的 JAR 后，用 -javaagent 启动会输出 agent loaded。
```

### ⚠️ 常见坑

- **坑 1：增强范围过宽** — 匹配所有类会拖慢启动甚至增强到探针自身，必须限定包名和类名。
- **坑 2：Agent 失败导致业务不可用** — 监控增强应尽量失败降级，不能让非核心监控拖垮服务。
- **坑 3：忽略类加载时机** — 已加载类是否能重新转换取决于 JVM 和 Agent 能力声明。

### 进阶说明

Java Agent 与普通库的区别在于加载时机和权限范围。普通依赖只能被业务显式调用，Agent 可以在业务类加载前修改字节码，因此更适合监控和诊断，也更需要安全审查。

---

## Unsafe 类（sun.misc.Unsafe / Unsafe APIs）

> 💡 **为什么需要 Unsafe？**

早期高性能框架需要直接操作内存、CAS、对象字段偏移和数组布局，标准 Java API 曾经无法完全覆盖这些能力。`Unsafe` 提供低层能力，但绕过了 Java 安全边界，错误使用会造成崩溃、数据损坏或跨版本不兼容。

### 怎么用

现代 Java 不建议业务直接使用 `sun.misc.Unsafe`。很多能力已有替代：原子更新用 `java.util.concurrent.atomic`，字段和数组的低层访问用 `VarHandle`，堆外内存可关注 Foreign Function & Memory API。OpenJDK 也持续限制或替换 Unsafe 中的内存访问方法，相关演进可关注 JEP 498，来源：https://openjdk.org/jeps/498 。

如果读源码遇到 Unsafe，不要先模仿，而要问它解决的是 CAS、内存屏障、对象实例化还是堆外内存。框架源码里使用 Unsafe 通常经过大量兼容性处理，业务代码很难承担同样成本。

### 试一试

```java
import java.lang.invoke.*; // 引入 VarHandle 替代方案
public class VarHandleDemo { // 定义演示类
    int value = 1; // 待访问字段
    public static void main(String[] args) throws Exception { // 程序入口
        VarHandle h = MethodHandles.lookup().findVarHandle(VarHandleDemo.class, "value", int.class); // 查找字段句柄
        VarHandleDemo demo = new VarHandleDemo(); // 创建对象
        h.set(demo, 2); // 通过 VarHandle 设置字段
        System.out.println(demo.value); // 输出 2
    } // 结束入口
} // 结束类
// 预期效果：输出 2，演示用 VarHandle 替代部分 Unsafe 字段访问。
```

### ⚠️ 常见坑

- **坑 1：业务代码反射获取 Unsafe** — 模块化和安全策略可能阻止访问，升级 JDK 时风险很高。
- **坑 2：把 Unsafe 当性能捷径** — 错误内存访问会破坏 JVM 安全，性能收益也未必超过 JIT 优化后的标准 API。

### 进阶说明

横向对比：Atomic 类适合原子计数和状态更新；VarHandle 适合受控的字段访问和内存语义；Unsafe 只应出现在底层框架和 JDK 内部风格代码中。

---

## 协程/纤程（Coroutine / Fiber）

> 💡 **为什么需要协程/纤程？**

传统平台线程成本高，服务在大量等待 IO 时会消耗很多系统线程。协程（Coroutine）或纤程（Fiber）的目标是用更轻量的执行单元承载并发任务，让同步风格代码也能处理大量等待。

### 怎么用

Java 主线没有像 Kotlin `suspend` 那样的语言级协程关键字，也没有把早期 Project Loom 中的 Fiber 作为公开最终 API 名称。Java 21 正式提供虚拟线程（Virtual Threads），成为 Java 平台上最重要的轻量并发方案。学习“协程/纤程”时要把它当作历史和横向概念：在 Java 里优先学习虚拟线程；在 Kotlin、Go、Python 等语言里再理解各自的 coroutine、goroutine 或 async/await。

与回调式异步相比，虚拟线程保留阻塞式写法，堆栈更容易读；与平台线程相比，它更轻量，但不减少数据库连接、锁和外部服务容量需求。对于 Java 后端，协程/纤程不应单独作为业务 API 目标，而应落到虚拟线程、结构化并发和响应式编程的选型比较上。

### 试一试

```java
public class FiberIdeaDemo { // 定义演示类
    public static void main(String[] args) throws Exception { // 程序入口
        Thread vt = Thread.startVirtualThread(() -> System.out.println("light task")); // 使用虚拟线程表达轻量任务
        vt.join(); // 等待任务完成
        System.out.println(vt.isVirtual()); // 输出 true
    } // 结束入口
} // 结束类
// 预期效果：输出 light task 和 true，需要 Java 21+。
```

### ⚠️ 常见坑

- **坑 1：把 Fiber 当成 Java 21 的正式类型名** — Java 21 正式名称是 Virtual Threads，不是 Fiber。
- **坑 2：把协程等同更快计算** — 轻量并发主要改善等待型任务的承载能力，CPU 密集计算仍受核心数限制。
- **坑 3：忽略生态差异** — Kotlin 协程、Go goroutine 和 Java 虚拟线程的调度、取消和上下文传播模型不同。

### 进阶说明

补充说明（来源：OpenJDK Project Loom 和 JEP 444）：Java 当前建议把轻量并发学习重点放在 Virtual Threads，并结合 Structured Concurrency 预览 API 理解任务生命周期管理。

---

## 类文件结构（Class File Format）

> 💡 **为什么需要类文件结构？**

字节码不是一段孤立指令，它被组织在 class 文件中。理解类文件结构（Class File Format）能帮助你看懂常量池、字段、方法、访问标志和属性，排查“源码里没有但运行时存在”的桥接方法、合成方法和注解信息。

### 怎么用

一个 `.class` 文件通常包含魔数、版本号、常量池、访问标志、类名、父类、接口、字段、方法和属性。常量池保存字符串、类引用、方法引用和字段引用，方法表中保存字节码、异常表、行号表和局部变量表。使用 `javap -v` 可以看到这些结构，不需要一开始手写解析器。

类文件版本与 JDK 版本相关。用高版本 JDK 编译出的 class 可能无法在低版本 JVM 上运行，错误通常表现为 `UnsupportedClassVersionError`。因此 CI/CD 中要明确编译目标版本，例如 Maven 的 `maven.compiler.release`，避免开发机 JDK 与生产 JRE 不一致。

### 试一试

```bash
# 查看 class 文件详细结构
javap -v Hello # 输出常量池、方法表、属性和 class 版本
# 预期效果：看到 major version、Constant pool、methods 等信息。
```

### ⚠️ 常见坑

- **坑 1：忽略 class 版本** — Java 21 编译的 class 不能直接放到 Java 8 运行时。
- **坑 2：看不到源码里的泛型** — 泛型大多通过擦除实现，运行期类型信息要看 Signature 属性是否保留。
- **坑 3：删掉调试信息影响排查** — 行号表缺失会让异常堆栈难以对应源码。

### 进阶说明

补充说明（来源：JVM 规范）：类文件结构是很多框架的共同基础，动态代理、Lambda、注解处理、覆盖率工具和探针都要读取或生成 class 相关信息。

---

## 字节码增强库（ASM / Javassist / Byte Buddy）

> 💡 **为什么需要字节码增强库？**

直接拼接字节码指令容易出错，方法栈帧、常量池和验证规则都很细。字节码增强库把底层 class 操作封装起来，让框架能生成代理类、插入计时代码、修改方法体或创建测试替身。

### 怎么用

ASM 是偏底层的访问者 API，适合需要极致控制和性能的框架。Javassist 可以用接近 Java 源码的字符串表达增强逻辑，易上手但复杂场景下可维护性一般。Byte Buddy 用声明式 API 生成或增强类，Mockito、部分 Agent 和监控工具都常见它的身影。初学者如果要写 Agent 或类代理，通常从 Byte Buddy 更容易建立正确模型。

选择增强库时看三点：增强发生在编译期、启动期还是运行期；是否要兼容不同 JDK 和模块系统；失败时是否允许跳过增强。业务项目不要为了少量日志就引入复杂字节码增强，优先用 AOP、拦截器或显式代码。

### 试一试

```java
public class EnhanceIdeaDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        String before = "call"; // 模拟原始方法调用
        String after = "time:" + before; // 模拟增强后增加耗时前缀
        System.out.println(after); // 输出 time:call
    } // 结束入口
} // 结束类
// 预期效果：输出 time:call；真实增强库会把类似逻辑插入字节码。
```

### ⚠️ 常见坑

- **坑 1：增强后栈帧不合法** — JVM 验证器会拒绝错误 class，表现为 VerifyError。
- **坑 2：版本兼容不足** — 新 JDK 字节码版本可能需要升级 ASM 或 Byte Buddy。
- **坑 3：增强业务热路径过重** — 每个方法都插入复杂逻辑会明显增加延迟和分配。

### 进阶说明

横向对比：ASM 适合框架作者，Javassist 适合简单代码生成，Byte Buddy 适合代理和 Agent 场景。学习路线中先会用工具观察，再理解库的抽象层级。

---

## AOP 代理边界（Aspect-Oriented Programming Proxy Boundary）

> 💡 **为什么需要 AOP 代理边界？**

Spring 事务、缓存、权限和日志经常通过 AOP 代理实现。很多“事务不生效”“缓存不生效”的问题，不是注解写错，而是调用没有经过代理对象。

### 怎么用

AOP（Aspect-Oriented Programming）把横切逻辑放在切面中，代理对象在方法调用前后执行增强。要让增强生效，调用方必须拿到代理对象，而不是目标对象本身。同类内部调用、private 方法、final 方法、构造方法和直接 new 出来的对象，都可能绕过代理。Spring 中应通过容器管理 Bean，通过接口或类代理暴露方法，避免在业务对象内部用 `this` 调用需要增强的方法。

事务传播也与代理边界有关。外部方法没有事务，内部自调用 `@Transactional` 方法，通常不会开启新事务；外部方法有事务，内部方法即使注解不同，也可能因为没经过代理而不生效。排查时先确认 Bean 是否被代理，再确认调用路径是否经过代理。

### 试一试

```java
public class AopBoundaryDemo { // 定义演示类
    public void outer() { // 外部方法
        inner(); // this 调用不会经过代理
    } // 结束外部方法
    public void inner() { // 需要增强的方法
        System.out.println("inner"); // 输出 inner
    } // 结束内部方法
    public static void main(String[] args) { // 程序入口
        new AopBoundaryDemo().outer(); // 直接调用目标对象
    } // 结束入口
} // 结束类
// 预期效果：输出 inner；演示 this 调用只是普通方法调用。
```

### ⚠️ 常见坑

- **坑 1：同类自调用期望事务生效** — this 调用不经过代理，正确做法是调整服务边界或通过代理调用。
- **坑 2：private 方法加 AOP 注解** — private 方法无法被常规代理拦截，应把增强放到可代理的公开方法。
- **坑 3：final 类或 final 方法代理失败** — 类代理依赖继承，final 会限制覆盖。

### 进阶说明

AOP 代理边界是动态代理知识在业务中的落点。理解它后，再看 Spring 事务源码、缓存注解和安全拦截器会更顺畅。

---

## Attach、模块访问与探针安全（Attach API / Module Access / Agent Safety）

> 💡 **为什么需要 Attach、模块访问与探针安全？**

运行中挂载探针看似方便，但它会改变目标 JVM 的类加载和字节码行为。JDK 模块系统、安全策略、容器权限和生产稳定性都会影响 Agent 能否挂载、能否访问目标类、失败后是否安全退出。

### 怎么用

Attach API 允许工具连接到正在运行的 JVM 并加载 Agent，但通常要求同一用户权限、目标进程允许 attach，并且运行环境没有禁用相关能力。Java 9 引入模块系统后，反射和深度访问可能需要 `--add-opens` 或框架适配。生产环境中应限制谁能 attach，记录操作审计，并在 Agent 中设置开关、白名单和超时。

探针安全包括三层。第一，匹配安全：只增强明确包名和方法，避免增强 JDK 核心路径。第二，性能安全：增强逻辑不能分配过多对象、阻塞或递归调用自身。第三，故障安全：增强失败要返回原始字节码或跳过，不应让业务类加载失败。

### 试一试

```bash
# 查看目标 JVM 是否可被本用户工具发现
jcmd # 列出可见 Java 进程
jcmd <pid> VM.command_line # 查看目标 JVM 启动命令
# 预期效果：能看到目标 Java 进程时，才可能进一步诊断或挂载工具。
```

### ⚠️ 常见坑

- **坑 1：生产随意 attach** — 挂载错误 Agent 可能导致类重转换、性能抖动或业务失败。
- **坑 2：忽略模块开放参数** — 强封装下反射访问可能失败，需要明确 `--add-opens` 或升级工具。
- **坑 3：探针递归调用自身** — 监控代码调用被监控方法会形成递归，必须排除探针包。

### 进阶说明

补充说明（来源：JDK 工具和 Instrumentation 文档）：现代可观测性工具会尽量通过稳定 API、JFR 事件和受控 Agent 降低侵入性。业务团队要把 Agent 当生产变更管理，而不是临时脚本。

---

## 注解处理器与编译期生成（Annotation Processor）

> 💡 **为什么需要注解处理器与编译期生成？**

很多 Java 工具并不在运行时改字节码，而是在编译期根据注解生成源码或检查代码。MapStruct、Lombok、部分配置校验和 Dagger 风格工具都与注解处理器（Annotation Processor）有关。

### 怎么用

注解处理器运行在 `javac` 编译阶段，读取源码中的注解和类型信息，生成新的源码、资源或编译诊断。它适合生成重复模板代码，例如 DTO 映射、Builder、元数据索引。相比运行期反射，编译期生成的代码更容易在启动前暴露错误，也更利于性能；缺点是构建链路更复杂，IDE 和 Maven/Gradle 配置要一致。

学习时要区分三种机制：注解处理器在编译期生成代码，动态代理在运行期生成代理对象，Java Agent 在类加载期或运行期改字节码。它们都能“自动加能力”，但时机、风险和排错方法完全不同。

### 试一试

```java
public @interface DemoAnno { // 定义一个注解
    String value(); // 声明注解属性
} // 结束注解
@DemoAnno("hello") class DemoType {} // 给类添加注解
// 预期效果：编译期工具可以读取 DemoAnno 并生成辅助代码。
```

### ⚠️ 常见坑

- **坑 1：IDE 能编译但命令行失败** — 注解处理器依赖没有配置到 Maven 或 Gradle。
- **坑 2：把 Lombok 生成代码当源码** — 调试和代码评审时要知道哪些方法是编译期生成的。
- **坑 3：注解保留策略误用** — 编译期处理通常不要求 RUNTIME，运行期反射才需要运行期保留。

### 进阶说明

横向对比：编译期生成适合稳定模板和早期报错；运行期代理适合动态横切逻辑；Agent 适合无侵入监控和诊断。选择时先看增强发生的最佳时机。

---

## 反射与方法句柄（Reflection / MethodHandle）

> 💡 **为什么需要反射与方法句柄？**

动态代理、序列化、ORM、依赖注入和测试框架都需要在编译期不知道具体类型的情况下调用方法或访问字段。反射（Reflection）和方法句柄（MethodHandle）提供了动态调用能力。

### 怎么用

反射 API 更直观，可以通过 `Class` 找字段、方法和构造器，再调用 `invoke`。方法句柄来自 `java.lang.invoke`，更接近 JVM 调用模型，适合框架在高性能动态调用中使用。Java 9 模块系统后，深度反射访问非公开成员可能受到限制，需要模块开放或使用公开 API。

动态代理常用反射调用真实对象，字节码框架可能用方法句柄或生成直接调用来降低成本。业务代码不应到处使用反射，因为它削弱类型检查，错误更晚暴露。框架代码使用反射时要缓存 Method、处理访问异常，并注意 JDK 升级后的封装限制。

### 试一试

```java
import java.lang.reflect.Method; // 引入 Method
public class ReflectDemo { // 定义演示类
    public String hi() { return "hi"; } // 被反射调用的方法
    public static void main(String[] args) throws Exception { // 程序入口
        Method m = ReflectDemo.class.getMethod("hi"); // 获取公开方法
        Object result = m.invoke(new ReflectDemo()); // 反射调用方法
        System.out.println(result); // 输出 hi
    } // 结束入口
} // 结束类
// 预期效果：输出 hi。
```

### ⚠️ 常见坑

- **坑 1：每次请求重复查 Method** — 反射元数据应缓存，避免额外开销。
- **坑 2：吞掉 InvocationTargetException** — 真实业务异常被包装在里面，需要解包处理。
- **坑 3：模块化后强行 setAccessible** — 可能在新 JDK 失败，应优先使用公开 API 或明确开放模块。

### 进阶说明

补充说明（来源：标准 Java 高级入门大纲）：反射、方法句柄、动态代理和字节码生成是同一组动态能力的不同层级，掌握边界比背 API 更重要。

---

## 覆盖率、Mock 与测试增强（Coverage / Mocking）

> 💡 **为什么需要覆盖率、Mock 与测试增强？**

单元测试工具也大量使用字节码和代理。覆盖率工具要统计每行是否执行，Mock 工具要替换对象行为，理解这些机制能帮助你排查测试与真实运行不一致的问题。

### 怎么用

JaCoCo 通过插桩记录代码执行路径，Mockito 通过代理或字节码生成创建替身对象。覆盖率数据能说明哪些代码被执行，但不能说明断言是否充分。Mock 适合隔离外部依赖，如远程服务、数据库网关和时间源；不适合把被测对象内部逻辑全部替换，否则测试只验证了 Mock 配置。

测试增强也会受到 final 类、静态方法、构造器、模块访问和类加载顺序影响。遇到 Mock 失败时，先确认依赖版本、JDK 版本和是否启用了 inline mock maker，再判断是否需要调整设计，让代码通过接口和依赖注入更容易测试。

### 试一试

```java
interface Clock { long now(); } // 定义时间接口
public class TestableDemo { // 定义演示类
    static String day(Clock clock) { return clock.now() > 0 ? "ok" : "bad"; } // 可替换依赖
    public static void main(String[] args) { // 程序入口
        System.out.println(day(() -> 1L)); // 用 lambda 模拟 Mock
    } // 结束入口
} // 结束类
// 预期效果：输出 ok，演示通过接口替换外部依赖。
```

### ⚠️ 常见坑

- **坑 1：只追求覆盖率百分比** — 覆盖到代码不代表验证了业务结果。
- **坑 2：过度 Mock 内部实现** — 测试会和实现强绑定，重构时大量无意义失败。
- **坑 3：忽略字节码工具版本** — 新 JDK 可能需要升级 JaCoCo、Mockito 或 Byte Buddy。

### 进阶说明

横向对比：覆盖率工具回答“执行了吗”，断言回答“结果对吗”，Mock 回答“依赖如何隔离”。三者一起使用，才能形成可靠测试反馈。

---

## 运行时生成类排查（Runtime Generated Classes）

> 💡 **为什么需要运行时生成类排查？**

线上堆栈里经常出现 `$Proxy12`、`EnhancerBySpringCGLIB`、`ByteBuddy`、`Lambda$` 这类名字。它们不是源码文件，而是运行时生成类。看懂这些名字，才能判断调用来自 JDK 动态代理、类代理、Lambda 还是测试/监控工具。

### 怎么用

排查时先从类名判断来源。`$Proxy` 多数是 JDK 动态代理；包含 `CGLIB` 或 `Enhancer` 往往是类代理；包含 `ByteBuddy` 可能来自 Mockito、Agent 或框架代理；`$$Lambda` 是 Lambda 相关生成类。接着看类加载器和调用栈，确认代理包裹的真实目标方法。必要时可以打开框架调试日志，或在本地复现时保存生成类。

Spring 应用里，代理类通常不是问题本身，问题在代理边界、增强顺序或异常传播。比如事务代理外层还有安全代理，调用栈会更长；监控探针也可能插在业务方法前后。排查时不要看到生成类就删除代理，要找清楚哪一层增强改变了行为。

### 试一试

```java
import java.lang.reflect.Proxy; // 引入代理类
public class ProxyNameDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        Runnable r = (Runnable) Proxy.newProxyInstance(Runnable.class.getClassLoader(),
            new Class[]{Runnable.class}, (p, m, a) -> null); // 创建 JDK 动态代理
        System.out.println(r.getClass().getName()); // 输出生成代理类名
    } // 结束入口
} // 结束类
// 预期效果：输出类似 com.sun.proxy.$Proxy0 或 jdk.proxy...$Proxy0。
```

### ⚠️ 常见坑

- **坑 1：把生成类当源码类搜索** — 仓库里找不到是正常的，要从代理来源排查。
- **坑 2：忽略增强顺序** — 多个代理嵌套时，事务、权限、监控的顺序会影响结果。
- **坑 3：生产保存所有生成类** — 可能泄露实现细节或占用磁盘，只应在受控环境调试。

### 进阶说明

补充说明（来源：Spring AOP、Byte Buddy 和 JVM 诊断入门经验）：运行时生成类是现代 Java 框架的正常现象，排查重点是来源、类加载器、增强顺序和真实目标。

---

## 字节码能力的选型边界（Choosing the Right Dynamic Mechanism）

> 💡 **为什么需要选型边界？**

同一个需求“在方法前后加逻辑”，可以用拦截器、AOP、动态代理、字节码增强、Agent 或编译期生成完成。选错机制会让简单需求变成高风险基础设施。

### 怎么用

如果只处理 Web 请求入口，优先用 Filter、Interceptor 或框架中间件。如果是业务 Bean 的横切逻辑，优先用 AOP。如果要生成接口实现，考虑 JDK 动态代理或 Byte Buddy。如果要无侵入监控第三方库，才考虑 Java Agent。如果逻辑在编译期就确定，优先注解处理器生成代码。越靠近 JVM 底层，能力越强，排查和兼容成本也越高。

团队选型时要问四个问题：是否必须无侵入，是否跨越所有调用入口，是否允许运行期失败降级，是否能承担 JDK 升级适配。大多数业务需求不需要直接改字节码；真正需要时，也应先在测试环境覆盖启动、热路径、异常和回滚场景。

### 试一试

```java
public class MechanismChoiceDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        String need = "web"; // 模拟需求类型
        String choice = need.equals("web") ? "interceptor" : "agent"; // 简化选择
        System.out.println(choice); // 输出 interceptor
    } // 结束入口
} // 结束类
// 预期效果：输出 interceptor，说明入口逻辑优先用框架拦截器。
```

### ⚠️ 常见坑

- **坑 1：简单日志也写 Agent** — 维护成本远高于收益，应先用框架能力。
- **坑 2：代理解决不了所有入口** — 直接 new、静态方法、构造器和内部调用都可能绕过代理。
- **坑 3：没有降级方案** — 动态增强失败时必须能回到普通业务逻辑。

### 进阶说明

横向对比：拦截器最容易维护，AOP 适合容器内 Bean，代理适合接口或类替身，Agent 适合 JVM 级无侵入增强，编译期生成适合模板代码。
生产准入时还要看回滚方式。拦截器和 AOP 通常随应用版本回滚；编译期生成需要重新构建；Agent 可能通过启动参数或运行时挂载独立变化。越能独立改变 JVM 行为的机制，越应该有灰度、开关、监控指标和快速关闭方案，避免增强逻辑本身成为故障源。
准入检查还应覆盖 JDK 升级、框架升级和容器启动参数变化。很多字节码问题不是首次上线暴露，而是在升级 ASM、Byte Buddy、Spring 或 JDK 后出现，因此测试矩阵要包含代理创建、反射访问、模块开放和异常路径。
对核心链路还应准备关闭开关和回归用例，确认增强关闭后业务仍能按普通路径运行。这样即使探针或代理逻辑异常，也可以先恢复服务，再离线分析增强问题。
如果增强涉及登录、支付、订单、库存等关键链路，还应在压测环境验证并发、异常、超时和回滚路径，避免只验证正常调用就直接发布。
这些验证能显著降低隐藏增强缺陷进入生产环境的概率。
可靠性更高。

---

### ✅ 你已经学会了什么

- [ ] 我能解释字节码在源码和 JVM 执行之间的作用。
- [ ] 我能使用 javap 查看 class 文件中的字节码指令。
- [ ] 我能说明 class 文件结构、常量池、方法表和 class 版本的作用。
- [ ] 我知道 ASM、Javassist、Byte Buddy 的定位差异。
- [ ] 我能比较 ASM、Javassist 和 Byte Buddy 的适用场景。
- [ ] 我能用 JDK 动态代理给接口方法增加横切逻辑。
- [ ] 我理解 JDK 代理、CGLIB/Byte Buddy 类代理的适用边界。
- [ ] 我知道 AOP 代理边界，并能解释自调用导致增强不生效。
- [ ] 我知道 Java Agent 的 premain、agentmain 和 Instrumentation 入口。
- [ ] 我能说明 Java 探针适合监控、链路追踪和诊断，但需要控制增强范围。
- [ ] 我知道 Attach、模块访问和探针安全对生产挂载的影响。
- [ ] 我能区分注解处理器、动态代理和 Java Agent 的发生时机。
- [ ] 我知道反射与方法句柄在动态调用中的作用和限制。
- [ ] 我能解释覆盖率和 Mock 工具为什么会依赖字节码或代理。
- [ ] 我能从运行时生成类名称判断代理、Lambda 或增强来源。
- [ ] 我能按需求选择拦截器、AOP、代理、Agent 或编译期生成。
- [ ] 我知道 Unsafe 的风险，并能优先选择 Atomic、VarHandle 或 FFM 等替代能力。
- [ ] 我能说明协程/纤程在 Java 主线中的现状，以及 Virtual Threads 的关系。

### 📚 延伸阅读

- 想深入了解：搜索 "Java Virtual Machine Specification class file format"
- 想深入了解：搜索 "java.lang.reflect.Proxy official documentation"
- 想深入了解：搜索 "java.lang.instrument official documentation"
- 想深入了解：搜索 "OpenJDK JEP 444 Virtual Threads"
- 相关知识点：JVM 类加载、AOP、Spring 事务代理、APM 链路追踪、JFR。
