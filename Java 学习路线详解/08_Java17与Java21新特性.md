# Java17与Java21新特性（Java 17 and Java 21 Features）

> 📌 **适用版本**：Java 17 LTS、Java 21 LTS；字符串模板仅 Java 21/22 预览，JDK 23 起撤回，不能作为稳定特性。
> 🎯 **学习优先级**：常用：Record、模式匹配、虚拟线程已影响现代代码风格；预览或撤回特性需能识别风险。
> 📖 **前置要求**：建议先学习 07_Java8函数式编程与新日期时间.md，并在并发专题 42_Java并发编程.md 中继续深化 Virtual Threads。

---

## 1. Record（Record Class）

> 💡 **为什么需要 Record？**

很多类只是为了承载数据，却要手写字段、构造器、getter、`equals`、`hashCode`、`toString`。Record（Record Class）用极少代码声明不可变数据载体，适合 DTO、查询结果、配置项和函数返回值。

### 怎么用

Record 的基本写法是 `record User(String name, int age) {}`。编译器会自动生成私有 final 字段、公开访问器、全参数构造器、`equals`、`hashCode` 和 `toString`。访问字段时使用 `user.name()`，不是 JavaBean 风格的 `getName()`。

Record 适合“透明数据载体”，不适合需要复杂生命周期、可变状态、继承层次的领域对象。它可以定义紧凑构造器（Compact Constructor）做参数校验，也可以定义普通方法，但不能继承其他类。Record 本身是 final 的，它的组件也应被当作不可变契约处理；如果组件是 `List` 这类可变对象，需要防御性复制。

横向对比：普通类最灵活，适合领域模型；Record 最简洁，适合不可变数据；Lombok `@Data` 减少样板但依赖编译插件；JavaBean 兼容旧框架但样板多。新项目中，简单不可变传输对象优先考虑 Record。

### 试一试

```java
public class RecordDemo { // 定义可独立运行的示例类
    record User(String name, int age) { // 定义一个不可变数据载体
        User { // 定义紧凑构造器
            if (age < 0) { // 校验年龄不能为负数
                throw new IllegalArgumentException("age must be positive"); // 抛出参数异常
            } // 结束条件判断
        } // 结束紧凑构造器
    } // 结束 record 定义

    public static void main(String[] args) { // 定义程序入口
        User user = new User("Java", 17); // 创建 record 实例
        System.out.println(user.name()); // 输出 name 组件
        System.out.println(user); // 输出自动生成的 toString 结果
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
Java
User[name=Java, age=17]
```

### ⚠️ 常见坑

- **坑 1：把 Record 当可变实体类** — Record 的设计目标是不可变数据；需要频繁修改状态时用普通类。
- **坑 2：组件引用可变集合** — Record 只保证字段引用 final，不保证集合内容不可变；构造器里要复制集合。
- **坑 3：旧框架要求无参构造器或 setter** — 某些老 ORM、序列化工具不完全适配；使用前确认框架版本。

### 进阶说明

Record 常和模式匹配、序列化、API 响应对象一起使用。它让“数据形状”更清晰，但不替代领域建模；真正有业务行为和不变量的对象仍应使用普通类。

---

## 2. Sealed Classes（Sealed Classes）

> 💡 **为什么需要 Sealed Classes？**

有些父类型只允许固定几个子类型，例如支付结果只能是成功、失败、处理中。Sealed Classes（密封类）让父类显式限制谁能继承它，既保留多态，又避免外部随意扩展破坏穷尽判断。

### 怎么用

使用 `sealed` 修饰父类或接口，并用 `permits` 列出允许的直接子类。每个直接子类必须声明自己是 `final`、`sealed` 或 `non-sealed`：`final` 表示到此结束；`sealed` 表示继续限制子类；`non-sealed` 表示重新开放继承。

密封类适合封闭领域模型，例如表达式 AST、状态结果、协议消息类型。它不适合开放插件机制，因为插件希望第三方自由扩展。和枚举（Enum）相比，枚举适合固定常量且每个常量结构相同；密封类适合固定种类但每种携带不同数据。

横向对比：枚举简单稳定；密封类适合带数据的有限层级；普通接口适合开放扩展点；抽象类适合共享状态和实现。

### 试一试

```java
public class SealedDemo { // 定义可独立运行的示例类
    sealed interface Result permits Success, Failure { } // 定义只允许两个实现的密封接口
    record Success(String value) implements Result { } // 定义成功结果并携带值
    record Failure(String reason) implements Result { } // 定义失败结果并携带原因

    public static void main(String[] args) { // 定义程序入口
        Result result = new Success("ok"); // 创建一个成功结果
        System.out.println(result instanceof Success); // 判断结果是否为成功类型
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
true
```

### ⚠️ 常见坑

- **坑 1：忘记子类必须声明继承策略** — 直接子类必须写 `final`、`sealed` 或 `non-sealed`，否则编译失败。
- **坑 2：把需要开放扩展的接口写成 sealed** — 这会阻止第三方实现；插件 SPI 不适合密封。
- **坑 3：跨模块使用时未理解可见性** — 密封层级和 Java 模块、包可见性有关；公共 API 设计前要规划包和模块。

### 进阶说明

密封类和模式匹配结合后，可以让 `switch` 对有限类型做穷尽检查，减少漏处理分支。该能力在 Java 21 中随模式匹配 `switch` 稳定后更实用。

---

## 3. 模式匹配增强（Pattern Matching）

> 💡 **为什么需要模式匹配增强？**

传统代码经常先 `instanceof` 判断类型，再强制类型转换，重复且容易写错。模式匹配（Pattern Matching）把“判断类型”和“绑定变量”合并，让类型分支更简洁、更安全。

### 怎么用

Java 16 已稳定 `instanceof` 模式匹配，写法是 `if (obj instanceof String s)`，条件成立后即可直接使用 `s`。Java 21 稳定了 `switch` 模式匹配，可以对类型进行分支处理，并结合 `case null`、`when` 守卫条件表达更复杂判断。

模式匹配的价值不只是少写强转，而是让分支表达更贴近数据结构。与密封类配合时，编译器能帮助检查是否覆盖所有允许子类型。初学阶段先掌握 `instanceof` 模式，再学习 `switch` 模式；涉及预览特性时要确认目标 JDK。

横向对比：普通 `if-else` 简单通用；`instanceof` 模式适合单个类型判断；`switch` 模式适合多个类型分派；多态方法适合行为稳定地归属于对象本身。

### 试一试

```java
public class PatternDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        Object value = "Java17"; // 用 Object 保存一个字符串
        if (value instanceof String text) { // 判断类型并绑定字符串变量
            System.out.println(text.toUpperCase()); // 直接使用绑定变量输出大写
        } // 结束条件判断
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
JAVA17
```

### ⚠️ 常见坑

- **坑 1：变量作用域理解错误** — 模式变量只在编译器确认条件成立的范围内可用；离开条件分支不能随意使用。
- **坑 2：把模式匹配当替代多态** — 如果行为天然属于对象，优先放进对象方法；模式分支适合外部解释或转换。
- **坑 3：使用了目标 JDK 未稳定的语法** — `switch` 模式在 Java 21 稳定，旧版本需要预览或不可用；编译参数要匹配版本。

### 进阶说明

Record 模式和数组、集合解构等能力仍随 JDK 演进。学习时要分清“已稳定”“预览”“撤回”三种状态，避免把博客中的预览语法复制进生产项目。

---

## 4. Virtual Threads（Virtual Threads）

> 💡 **为什么需要 Virtual Threads？**

传统平台线程（Platform Thread）和操作系统线程一一映射，数量多时内存和调度成本高，阻塞式 IO 服务很难为每个请求保留一个线程。Virtual Threads（虚拟线程）由 JVM 调度，创建成本低，让阻塞式代码也能承载大量并发请求。

### 怎么用

Java 21 将虚拟线程稳定化。最简单写法是 `Thread.startVirtualThread(() -> task())`，更常见的是通过 `Executors.newVirtualThreadPerTaskExecutor()` 为每个任务创建一个虚拟线程。虚拟线程适合大量等待 IO 的任务，例如 HTTP 调用、数据库查询、文件读取；不适合 CPU 密集计算，因为 CPU 核心数量仍然有限。

虚拟线程不是“让慢代码变快”的魔法。它提升的是等待型并发的伸缩性，减少线程池调参压力。遇到 `synchronized` 长时间阻塞、JNI、某些本地调用时，虚拟线程可能被固定（Pinning）到平台线程，影响吞吐。学习并发专题时还要继续理解线程安全、锁、线程池、JUC、AQS、CAS 和结构化并发（Structured Concurrency）。

横向对比：平台线程适合少量长期任务和底层控制；传统线程池适合限制资源并发；虚拟线程适合大量独立、阻塞、短生命周期任务；响应式编程适合端到端非阻塞但学习成本更高。

### 试一试

```java
public class VirtualThreadDemo { // 定义可独立运行的示例类
    public static void main(String[] args) throws Exception { // 定义入口并声明中断异常
        Thread thread = Thread.startVirtualThread(() -> { // 启动一个虚拟线程执行任务
            System.out.println(Thread.currentThread().isVirtual()); // 输出当前线程是否为虚拟线程
        }); // 结束虚拟线程创建
        thread.join(); // 等待虚拟线程执行完成
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
true
```

### ⚠️ 常见坑

- **坑 1：把虚拟线程用于 CPU 密集任务** — CPU 不会因为线程变轻而增加；计算密集任务仍按核心数控制并行度。
- **坑 2：继续套用大型固定线程池思路** — 虚拟线程通常按任务创建，不需要把池大小调成很小的固定值。
- **坑 3：忽略线程安全问题** — 虚拟线程仍然并发执行，共享变量、锁、事务边界都要按并发规则处理。

### 进阶说明

本节与后续并发专题强相关。Virtual Threads 解决“线程承载量”问题，不解决“共享状态正确性”问题；学习它之前懂基本线程模型，学习它之后还要补锁、线程池、JUC 和结构化并发。

---

## 5. 序列集合（Sequenced Collections）

> 💡 **为什么需要序列集合？**

很多集合有明确的首尾顺序，例如列表、有序集合、插入顺序 Map，但旧 API 对“取第一个、取最后一个、反向视图”的表达不统一。序列集合（Sequenced Collections）为这些集合补上统一的顺序访问接口。

### 怎么用

Java 21 新增 `SequencedCollection`、`SequencedSet`、`SequencedMap`。常用方法包括 `getFirst()`、`getLast()`、`addFirst()`、`addLast()`、`reversed()`；Map 还提供 `firstEntry()`、`lastEntry()`、`pollFirstEntry()` 等方法。`List`、`LinkedHashSet`、`SortedSet`、`LinkedHashMap` 等都能受益。

学习时要注意，并非所有集合都有稳定顺序。`HashSet`、`HashMap` 的迭代顺序不应被业务依赖；需要插入顺序用 `LinkedHashMap`，需要排序顺序用 `TreeMap`，需要索引用 `List`。

横向对比：数组和 `List` 适合按索引访问；`Deque` 适合队头队尾操作；`SequencedCollection` 提供统一首尾语义；`Map` 的序列化接口适合有序键值对。

### 试一试

```java
import java.util.ArrayList; // 导入数组列表类型
import java.util.List; // 导入列表接口

public class SequencedDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        List<String> list = new ArrayList<>(); // 创建有序列表
        list.add("A"); // 添加第一个元素
        list.add("B"); // 添加第二个元素
        System.out.println(list.get(0)); // Java 17 写法输出首元素
        System.out.println(list.get(list.size() - 1)); // Java 17 写法输出尾元素
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
A
B
```

> 补充说明：Java 21 中可写 `list.getFirst()` 和 `list.getLast()`，本机仅有 JDK 17 编译器，因此示例使用 Java 17 可运行等价写法说明首尾访问。

### ⚠️ 常见坑

- **坑 1：以为所有集合都有可靠顺序** — `HashMap`、`HashSet` 不承诺业务顺序；需要顺序时选择有序实现。
- **坑 2：把反向视图当复制集合** — `reversed()` 返回视图，原集合变化可能影响视图；需要快照时显式复制。
- **坑 3：忽略空集合首尾访问异常** — 取首尾前先确认集合非空，或使用业务默认值。

### 进阶说明

序列集合属于 API 一致性增强，不是全新的数据结构。它让旧代码中 `list.get(0)`、`list.get(list.size()-1)` 的意图更清晰，也让有序 Map 的首尾操作更统一。

---

## 6. 字符串模板（String Templates）

> 💡 **为什么需要字符串模板？**

拼接 SQL、JSON、日志文本和多行字符串时，传统 `+` 拼接可读性差，`String.format` 又容易让占位符和参数错位。字符串模板（String Templates）曾尝试提供更安全、可处理的字符串插值机制。

### 怎么用

版本状态必须先讲清楚：字符串模板在 Java 21 以 JEP 430 作为预览特性出现，在 Java 22 以 JEP 459 第二次预览；JDK 23 原计划继续预览的 JEP 465 已撤回，JDK 23 起不包含该特性。也就是说，它不是 Java 21 LTS 的稳定语法，生产项目不应依赖它，学习时只需知道它的目标和状态。

Java 21/22 预览语法大致形如 `STR."Hello \{name}"`，需要启用预览特性编译运行。当前实践中，稳定可用的替代方案包括 `String.format`、`formatted`、文本块（Text Blocks）、日志框架占位符、JSON 库、SQL 参数绑定。尤其是 SQL，不要用字符串插值拼接用户输入，应使用 `PreparedStatement` 或 ORM 参数绑定。

横向对比：`+` 拼接适合极短字符串；`formatted` 适合少量格式化输出；文本块适合多行文本；日志占位符适合日志；SQL/JSON 应使用专门 API 以避免注入和转义错误；字符串模板目前仅作为历史预览了解。

### 试一试

```java
public class StringTemplateStatusDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        String name = "Java"; // 准备要插入的变量
        String message = "Hello, %s".formatted(name); // 使用 Java 15+ 稳定 formatted 替代预览模板
        System.out.println(message); // 输出格式化后的字符串
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
Hello, Java
```

> 来源/补充说明：根据 OpenJDK JEP 459 与 Oracle JDK 23 迁移说明，字符串模板属于 Java 21/22 预览特性，后续在 JDK 23 中撤回；此处使用稳定替代写法。

### ⚠️ 常见坑

- **坑 1：把预览特性当长期稳定 API** — 预览特性可能修改或撤回；生产代码应避免依赖。
- **坑 2：用字符串拼接构造 SQL** — 无论是否有模板，都不能直接拼接用户输入；使用参数绑定防注入。
- **坑 3：复制博客语法无法编译** — JDK 23+ 已无该预览特性；需要确认文章对应 JDK 版本。

### 进阶说明

字符串模板的撤回是预览机制的正常结果：语言团队在反馈后重新设计，而不是把不成熟语法强行稳定。学习新特性时应养成查看 JEP 状态的习惯。

---

## ✅ 你已经学会了什么

- [ ] 我能用 Record 声明不可变数据载体，并知道它不等于普通实体类。
- [ ] 我能区分 Record、普通类、JavaBean 和 Lombok 数据类的适用场景。
- [ ] 我能用 Sealed Classes 限制继承范围，并理解 `final`、`sealed`、`non-sealed`。
- [ ] 我能用 `instanceof` 模式匹配减少强制类型转换。
- [ ] 我知道 `switch` 模式匹配与 Java 21 的关系，以及预览语法风险。
- [ ] 我能说明 Virtual Threads 适合大量阻塞 IO 任务，不适合 CPU 密集任务。
- [ ] 我知道 Virtual Threads 仍需遵守线程安全规则，并应在并发专题继续学习。
- [ ] 我能解释序列集合统一首尾访问的价值，并区分有序集合和无序集合。
- [ ] 我知道字符串模板在 Java 21/22 是预览特性，JDK 23 起撤回，不能作为稳定语法使用。
- [ ] 我能为字符串拼接、格式化、日志、SQL、JSON 选择稳定替代方案。

## 📚 延伸阅读

- 想深入了解：搜索 "JEP 395 Records"
- 想深入了解：搜索 "JEP 409 Sealed Classes"
- 想深入了解：搜索 "JEP 441 Pattern Matching for switch"
- 想深入了解：搜索 "JEP 444 Virtual Threads"
- 想深入了解：搜索 "JEP 431 Sequenced Collections"
- 想深入了解：搜索 "JEP 430 String Templates"、"JDK 23 string templates withdrawn"
- 相关知识点：并发编程、线程池、JUC、结构化并发、集合框架、API 版本管理
