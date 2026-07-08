# Java异常处理、IO流与反射（Exception Handling, I/O Streams and Reflection）

> 📌 **适用版本**：Java 8+ 通用；try-with-resources 需 Java 7+，NIO.2 需 Java 7+，示例按 Java 8 可运行能力编写。
> 🎯 **学习优先级**：必学：异常、文件读写和反射是后续框架、日志、序列化、配置加载、注解驱动开发的共同基础。
> 📖 **前置要求**：建议先学习 02_Java基础语法.md、03_Java面向对象编程.md，理解类、对象、方法、接口和基本流程控制。

---

## 1. 异常处理（Exception Handling）

> 💡 **为什么需要异常处理？**

程序读取文件、调用网络接口、解析用户输入时，经常会遇到“正常代码路径无法继续”的情况。异常处理（Exception Handling）让失败从业务代码中分离出来：正常逻辑写在 `try` 中，失败修复或提示写在 `catch` 中，资源关闭写在 `finally` 或 try-with-resources 中。没有异常机制时，方法只能靠返回特殊值表达失败，调用者很容易漏判。

### 怎么用

Java 异常体系以 `Throwable` 为根，常见分支是错误（Error）和异常（Exception）。业务代码一般处理 `Exception`，不要主动捕获 `Error`，因为它通常代表 JVM 或运行环境级问题。异常又分为受检异常（Checked Exception）和运行时异常（Runtime Exception）：受检异常必须捕获或声明抛出，例如 `IOException`；运行时异常通常代表调用方式错误，例如 `NullPointerException`、`IllegalArgumentException`。

最基本的写法是 `try-catch`。当一段代码可能失败时，把它放进 `try`；针对可恢复的失败写 `catch`；必须执行的清理动作放进 `finally`。如果方法自己无法处理失败，可以用 `throws` 把责任交给调用者。自定义异常（Custom Exception）适合表达业务规则，例如“余额不足”“订单状态不允许取消”，比返回 `false` 更能保留失败原因。

横向对比：`try-catch` 适合本层能恢复的错误；`throws` 适合本层只负责转交；运行时异常适合表示编程错误或参数非法；受检异常适合调用者必须显式面对的外部失败。入门阶段不要把所有异常都写成 `RuntimeException`，否则调用者不知道哪些失败需要提前处理。

### 试一试

```java
public class ExceptionDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口方法
        String input = "abc"; // 准备一个无法转换为数字的字符串
        try { // 开始保护可能失败的代码
            int number = Integer.parseInt(input); // 尝试把字符串转换为整数
            System.out.println(number); // 如果转换成功就输出数字
        } catch (NumberFormatException e) { // 捕获数字格式异常
            System.out.println("输入不是整数"); // 输出可理解的失败提示
        } finally { // 无论成功还是失败都会执行
            System.out.println("解析结束"); // 输出清理或收尾提示
        } // 结束 try-catch-finally 结构
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
输入不是整数
解析结束
```

### ⚠️ 常见坑

- **坑 1：直接 `catch (Exception e)` 后什么都不做** — 这会吞掉真实故障，线上只看到结果异常看不到原因；至少要记录日志、返回明确错误或重新抛出。
- **坑 2：把异常当流程控制** — 用异常处理正常分支会降低可读性和性能；可预判的情况先用 `if` 判断，例如空字符串、集合为空。
- **坑 3：捕获顺序写反** — 父类异常要放在子类异常后面，否则子类 `catch` 永远执行不到；例如先捕获 `FileNotFoundException`，再捕获 `IOException`。

### 进阶说明

try-with-resources 会自动关闭实现了 `AutoCloseable` 的资源，是文件、网络连接、数据库连接的首选写法。业务异常建议保留 cause，即 `new BizException("保存失败", e)`，否则排查时会丢失底层原因。

---

## 2. IO流（Input/Output Streams）

> 💡 **为什么需要 IO 流？**

程序不能只在内存里运行，真实业务要读取配置文件、上传下载图片、导出报表、写日志。IO 流（Input/Output Streams）把外部数据抽象成连续的数据通道，让 Java 可以统一处理文件、网络、内存字节数组等来源。

### 怎么用

IO 的第一组分类是输入（Input）和输出（Output）：从外部读进程序叫输入，写出到外部叫输出。第二组分类是字节流（Byte Stream）和字符流（Character Stream）：图片、压缩包等二进制数据用字节流；文本用字符流，因为字符需要编码（Encoding）和解码（Decoding）。第三组分类是节点流和处理流：`FileInputStream` 直接连文件，属于节点流；`BufferedInputStream` 给已有流加缓冲，属于处理流。

文本读写优先用 `Reader`、`Writer` 或 `Files` 工具类，并明确字符集，例如 `StandardCharsets.UTF_8`。二进制复制优先用 `InputStream`、`OutputStream`，按缓冲区循环读写，不要一次性把大文件读入内存。Java 7 引入的 NIO.2（New I/O 2）提供 `Path`、`Files`，比传统 `File` API 更适合现代文件操作。

横向对比：小文本文件可以用 `Files.readString`（Java 11+）或 `Files.readAllLines`；大文件要用 `BufferedReader` 逐行读；二进制文件用字节流；对象持久化不建议首选 Java 原生序列化，企业开发更常用 JSON、Protobuf 或数据库。

### 试一试

```java
import java.nio.charset.StandardCharsets; // 导入 UTF-8 字符集常量
import java.nio.file.Files; // 导入文件工具类
import java.nio.file.Path; // 导入路径类型
import java.nio.file.Paths; // 导入路径创建工具
import java.util.List; // 导入列表类型

public class IoDemo { // 定义可独立运行的示例类
    public static void main(String[] args) throws Exception { // 定义入口并声明可能的 IO 异常
        Path path = Paths.get("io-demo.txt"); // 创建当前目录下的文件路径
        Files.write(path, "hello\njava".getBytes(StandardCharsets.UTF_8)); // 写入 UTF-8 文本字节
        List<String> lines = Files.readAllLines(path, StandardCharsets.UTF_8); // 按行读取文本
        System.out.println(lines.get(0)); // 输出第一行内容
        System.out.println(lines.get(1)); // 输出第二行内容
        Files.deleteIfExists(path); // 删除示例文件避免污染目录
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
hello
java
```

### ⚠️ 常见坑

- **坑 1：不关闭流** — 文件句柄会被占用，Windows 下尤其容易出现文件无法删除；优先使用 try-with-resources 或 `Files` 工具方法。
- **坑 2：文本读写不指定字符集** — 默认字符集依赖操作系统，中文可能在不同机器上乱码；写示例和项目代码都应明确 `UTF-8`。
- **坑 3：把大文件一次性读入内存** — `readAllBytes` 对大文件会造成内存压力；大文件使用缓冲区或逐行流式处理。

### 进阶说明

标准入门大纲补充说明：IO 学习通常还会覆盖缓冲流、转换流、对象流和 NIO。缓冲流通过减少系统调用提升性能；转换流负责字节和字符之间的编码转换；NIO 的 `Channel`、`Buffer`、`Selector` 在高并发网络编程中很重要，但可以放到 Netty 和操作系统专题再深入。

---

## 3. 资源关闭与try-with-resources（Resource Management）

> 💡 **为什么需要资源关闭与 try-with-resources？**

文件流、网络连接、数据库连接都不是普通内存对象，它们背后占用操作系统资源。资源关闭与 try-with-resources（Resource Management）能保证成功、失败、提前返回时都释放资源，避免文件被占用、连接耗尽和线上服务逐渐变慢。

### 怎么用

Java 7 开始支持 try-with-resources，语法是在 `try (...)` 的括号中声明资源。只要资源实现了 `AutoCloseable` 或 `Closeable`，离开 `try` 代码块时就会自动调用 `close()`。多个资源可以写在同一个括号中，关闭顺序与声明顺序相反，这和“先打开外层，再打开内层，最后先关内层”的直觉一致。

`finally` 也能关闭资源，但手写关闭容易出现空指针、关闭异常覆盖原始异常、多个资源遗漏关闭等问题。try-with-resources 会把关闭时出现的异常作为受抑制异常（Suppressed Exception）保留下来，不会简单覆盖主异常。日常文件、网络、数据库代码应优先使用它。

横向对比：`finally` 适合普通收尾动作，例如恢复标记位；try-with-resources 适合关闭资源；框架托管资源时不要手动关闭，例如 Spring 管理的连接通常由事务和连接池处理。

### 试一试

```java
import java.io.BufferedReader; // 导入缓冲字符输入流
import java.io.StringReader; // 导入字符串读取器

public class ResourceDemo { // 定义可独立运行的示例类
    public static void main(String[] args) throws Exception { // 定义入口并声明可能异常
        try (BufferedReader reader = new BufferedReader(new StringReader("java"))) { // 创建会自动关闭的读取器
            String line = reader.readLine(); // 读取第一行文本
            System.out.println(line); // 输出读取到的内容
        } // 离开 try 块后自动关闭 reader
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
java
```

### ⚠️ 常见坑

- **坑 1：资源不是在 try 括号中创建** — 只有写在 `try (...)` 中的资源会自动关闭；外部创建的资源要明确管理生命周期。
- **坑 2：关闭框架托管资源** — 连接池、事务框架可能负责归还连接；业务代码随意关闭会破坏框架约定。
- **坑 3：忽略关闭异常** — 自动关闭不代表关闭一定成功；排查复杂 IO 问题时要查看 suppressed exception。

### 进阶说明

补充说明：这个知识点来自标准 Java 入门大纲对异常和 IO 的交叉要求。真实项目中，资源泄漏往往不是立刻报错，而是请求量上来后才暴露，因此要在编码习惯上默认使用自动关闭。

---

## 4. 反射（Reflection）

> 💡 **为什么需要反射？**

很多框架不能提前知道你会写哪些类、字段和方法，却要在运行时创建对象、读取注解、调用 setter、注入依赖。反射（Reflection）允许程序在运行时检查类结构并操作对象，是 Spring、JUnit、ORM 框架和插件机制的基础。

### 怎么用

反射的入口是 `Class` 对象。获取 `Class` 的常见方式有三种：`User.class`、`obj.getClass()`、`Class.forName("完整类名")`。拿到 `Class` 后，可以读取构造方法（Constructor）、字段（Field）、方法（Method）和注解（Annotation）。调用私有成员时需要 `setAccessible(true)`，但这会破坏封装，模块化环境下还可能被限制。

最简单的使用路径是：获取 `Class`，通过无参构造器创建对象，查找方法，传入参数调用方法。反射常用于通用代码，而不是日常业务代码；如果编译期已经知道类型，直接调用方法更快、更安全。反射和接口的选型也要分清：接口适合稳定扩展点，反射适合运行时动态发现。

横向对比：直接调用有编译期检查、性能最好；接口和多态适合业务扩展；反射适合框架层、工具层和少数动态场景；方法句柄（MethodHandle）是更底层的动态调用工具，入门阶段了解即可。

### 试一试

```java
import java.lang.reflect.Method; // 导入反射方法类型

public class ReflectionDemo { // 定义可独立运行的示例类
    public static class User { // 定义一个内部静态用户类
        public String hello(String name) { // 定义可被反射调用的方法
            return "Hello, " + name; // 返回拼接后的问候语
        } // 结束 hello 方法
    } // 结束 User 类

    public static void main(String[] args) throws Exception { // 定义入口并声明反射异常
        Class<?> clazz = User.class; // 获取 User 类的 Class 对象
        Object user = clazz.getDeclaredConstructor().newInstance(); // 通过无参构造器创建对象
        Method method = clazz.getMethod("hello", String.class); // 获取名为 hello 的公开方法
        Object result = method.invoke(user, "Java"); // 通过反射调用方法并传参
        System.out.println(result); // 输出调用结果
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
Hello, Java
```

### ⚠️ 常见坑

- **坑 1：类名写错才在运行时报错** — `Class.forName` 使用字符串，编译器无法检查；能用 `SomeClass.class` 时优先使用。
- **坑 2：滥用 `setAccessible(true)`** — 它绕过封装，容易破坏对象不变量；除框架、测试、兼容代码外不要随意访问私有成员。
- **坑 3：忽略反射异常包装** — `Method.invoke` 会把目标方法抛出的异常包进 `InvocationTargetException`；排查时要看 `getCause()`。

### 进阶说明

标准入门大纲补充说明：反射通常和注解（Annotation）一起出现。注解提供元数据，反射读取元数据并执行动作，例如扫描带 `@Controller` 的类、读取字段上的校验规则。后续学习 Spring IOC、AOP、MyBatis 映射时，要把“注解声明意图，反射读取结构，框架执行动作”连起来理解。

---

## ✅ 你已经学会了什么

- [ ] 我能区分 Error、Exception、受检异常和运行时异常。
- [ ] 我能用 try-catch-finally 处理可恢复失败，并知道何时使用 throws。
- [ ] 我能解释 try-with-resources 为什么适合关闭文件、网络和数据库资源。
- [ ] 我能区分输入流、输出流、字节流、字符流、节点流和处理流。
- [ ] 我能使用 `Files`、`Path` 和 UTF-8 完成简单文本读写。
- [ ] 我知道大文件不能随意一次性读入内存。
- [ ] 我能用 try-with-resources 自动关闭实现 `AutoCloseable` 的资源。
- [ ] 我知道资源关闭异常可能作为 suppressed exception 保留。
- [ ] 我能获取 `Class` 对象，并用反射创建对象、查找方法、调用方法。
- [ ] 我理解反射、接口、多态、直接调用的适用场景差异。
- [ ] 我知道反射常见风险：性能、封装破坏、运行时报错和异常包装。

## 📚 延伸阅读

- 想深入了解：搜索 "Oracle Java Tutorials Exceptions"
- 想深入了解：搜索 "Oracle Java Tutorials Basic I/O"
- 想深入了解：搜索 "Oracle Java Reflection API"
- 相关知识点：注解、泛型、Spring IOC、MyBatis 映射、Netty NIO
