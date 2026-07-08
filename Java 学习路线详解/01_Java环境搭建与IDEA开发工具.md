# Java 环境搭建与 IDEA 开发工具（Java Setup and IntelliJ IDEA）

> 📌 **适用版本**：推荐 JDK 25 LTS；课程或企业项目使用 JDK 17/21 也适用，本文示例只用 Java 8 兼容语法。
> 🎯 **学习优先级**：必学：环境能稳定运行，后面的语法、项目、调试和依赖管理才有落点。
> 📖 **前置要求**：无；只需要会使用操作系统的文件管理器、终端或命令提示符。

---

## Java 特点（Java Features）

> 💡 **为什么需要 Java 特点？**

学习 Java 之前先理解它适合解决什么问题，可以避免把它当成“只能写控制台程序”的语言。企业后端、Android 历史项目、大数据生态和很多中间件都长期使用 Java，核心原因是它强调跨平台、稳定生态、面向对象和工程化能力。

### 怎么用

Java 程序先由编译器（Compiler）把 `.java` 源文件编译成字节码（Bytecode）`.class` 文件，再由 Java 虚拟机（Java Virtual Machine, JVM）运行。这个流程让同一份字节码可以在 Windows、macOS、Linux 上运行，只要目标机器安装了兼容的 JVM。

初学阶段最该记住四个特点：第一，跨平台不是源代码自动适配所有系统，而是 JVM 屏蔽了大多数系统差异；第二，强类型（Strong Typing）要求变量类型明确，很多错误能在编译期发现；第三，面向对象（Object-Oriented Programming, OOP）用类和对象组织复杂业务；第四，标准库和生态成熟，字符串、集合、日期、并发、网络和数据库都有大量现成工具。

与 Python、JavaScript 这类脚本语言相比，Java 写起来更“啰嗦”，但大型项目更容易约束结构；与 C/C++ 相比，Java 不直接操作裸指针，内存主要由垃圾回收（Garbage Collection, GC）管理，开发效率更高。选型时，如果你要写长期维护的后端服务、接口系统或中间件，Java 很合适；如果只是短脚本或数据清洗，脚本语言可能更轻。

### 试一试

```java
public class JavaFeatureDemo { // 定义一个公开类，文件名需要与类名一致
    public static void main(String[] args) { // 定义程序入口方法
        String language = "Java"; // 定义字符串变量保存语言名称
        int year = 1995; // 定义整数变量保存 Java 首次发布年份
        System.out.println(language + " started in " + year); // 输出拼接后的文本
    } // 结束 main 方法
} // 结束 JavaFeatureDemo 类
```

预期输出：

```text
Java started in 1995
```

### ⚠️ 常见坑

- **坑 1：把跨平台理解成不需要安装环境** — Java 程序运行仍然需要 JVM；正确做法是在目标机器安装匹配版本的 JRE 或 JDK。
- **坑 2：以为 Java 只能写旧式系统** — Java 仍在云原生、微服务、大数据和金融系统里广泛使用；正确做法是把语言基础和现代框架分开看。
- **坑 3：忽视编译步骤** — Java 源码不是直接运行的脚本；正确做法是理解 `javac` 编译和 `java` 运行的两步流程。

### 进阶说明

Java 的长期支持版本（Long-Term Support, LTS）适合生产项目，非 LTS 版本适合体验新语法。学习基础语法时不要过早追新，先保证代码能在常见 LTS 版本上运行。

## JDK、JRE 与 JVM（补充说明：参考 Oracle Java 入门资料和 Dev.java 教程）

> 💡 **为什么需要 JDK、JRE 与 JVM？**

很多初学者安装了 Java 仍然无法编译代码，是因为只知道“装 Java”，却分不清开发工具和运行环境。后续学习 Maven、IDEA、Spring Boot 时也会频繁配置 JDK，所以这里必须先补齐。

### 怎么用

JVM 是运行字节码的虚拟机；JRE（Java Runtime Environment）是运行 Java 程序所需的环境，包含 JVM 和基础类库；JDK（Java Development Kit）是开发工具包，包含 JRE、编译器 `javac`、打包工具 `jar`、诊断工具等。初学和开发必须安装 JDK，而不是只安装 JRE。

安装后用两个命令验证：`java -version` 查看运行器版本，`javac -version` 查看编译器版本。两者最好来自同一个 JDK 目录，否则可能出现“编译能过、运行失败”的版本错配。Windows 上通常把 JDK 的 `bin` 目录加入 `Path`；`JAVA_HOME` 指向 JDK 根目录，例如 `C:\Program Files\Java\jdk-21`，不要指向 `bin`。

JDK 版本选择上，入门推荐使用当前 LTS 或课程指定版本。企业项目常见 JDK 8、11、17、21；新学习路线可优先用 21 或 25，但如果你的课程资料要求 17，就跟课程保持一致。

### 试一试

```java
public class RuntimeVersionDemo { // 定义用于查看运行环境的类
    public static void main(String[] args) { // 定义程序入口方法
        String version = System.getProperty("java.version"); // 读取当前 JVM 版本
        String home = System.getProperty("java.home"); // 读取当前 Java 运行目录
        System.out.println("version=" + version); // 输出运行版本
        System.out.println(home.length() > 0); // 输出运行目录是否存在
    } // 结束 main 方法
} // 结束 RuntimeVersionDemo 类
```

预期输出示例：

```text
version=17.0.2
true
```

### ⚠️ 常见坑

- **坑 1：`java` 和 `javac` 版本不一致** — Path 中可能残留旧版本；正确做法是检查 `where java` 和 `where javac`，统一到同一个 JDK。
- **坑 2：`JAVA_HOME` 配到 `bin` 目录** — 很多工具会自动拼接 `bin`；正确做法是让 `JAVA_HOME` 指向 JDK 根目录。
- **坑 3：只安装运行环境** — 没有 `javac` 就不能编译；正确做法是安装完整 JDK。

### 进阶说明

IDEA 可以为每个项目指定不同 JDK，这比全局环境变量更灵活。学习时保留一个稳定 LTS 版本即可，项目需要时再增加其他版本。

## Java 环境搭建（Java Environment Setup）

> 💡 **为什么需要环境搭建？**

环境搭建决定你的代码能否被编译、运行和调试。后续所有 Java 文件、IDEA 项目、Maven 构建、Spring Boot 启动都依赖正确的 JDK 路径和命令行环境。

### 怎么用

第一步，从 Oracle、OpenJDK 发行版或企业指定渠道下载 JDK。第二步，安装到路径清晰的位置，避免中文路径和过深目录。第三步，配置环境变量：`JAVA_HOME` 指向 JDK 根目录，`Path` 增加 `%JAVA_HOME%\bin`。第四步，重新打开终端，执行 `java -version` 与 `javac -version`。

如果你使用 macOS 或 Linux，常见做法是通过包管理器安装，例如 SDKMAN、Homebrew、系统软件源，或直接解压 JDK 后配置 shell 环境变量。无论系统如何，最终目标都一样：终端能找到 `java` 和 `javac`，IDEA 能选择同一个 JDK。

命令行验证通过后，再用最小程序验证编译运行：新建 `HelloJava.java`，执行 `javac HelloJava.java` 生成 `.class` 文件，再执行 `java HelloJava`。注意运行时写的是类名，不是文件名，也不要加 `.class` 后缀。

### 试一试

```java
public class HelloJava { // 定义 HelloJava 类，文件名应为 HelloJava.java
    public static void main(String[] args) { // 定义 Java 程序入口
        System.out.println("Java environment is ready"); // 输出环境验证信息
    } // 结束 main 方法
} // 结束 HelloJava 类
```

预期输出：

```text
Java environment is ready
```

### ⚠️ 常见坑

- **坑 1：运行 `java HelloJava.java`** — 传统编译流程运行的是类名；正确做法是先 `javac HelloJava.java`，再 `java HelloJava`。
- **坑 2：文件名和 public 类名不一致** — Java 要求公开类名与文件名一致；正确做法是让 `public class HelloJava` 放在 `HelloJava.java`。
- **坑 3：修改环境变量后不重开终端** — 旧终端不会自动读取新配置；正确做法是关闭并重新打开终端。

### 进阶说明

新版本 Java 支持单文件源码运行，例如 `java HelloJava.java`，但入门阶段仍建议掌握编译与运行分离的传统流程，因为后续理解字节码、包结构和构建工具都需要它。

## IDEA 新建项目（IntelliJ IDEA Project）

> 💡 **为什么需要 IDEA 新建项目？**

真实开发不会把所有 `.java` 文件散放在桌面上，而是用项目组织源码、依赖、测试和构建配置。IDEA 能自动识别 JDK、源码目录和运行配置，减少初学者在路径和命令上反复出错。

### 怎么用

打开 IntelliJ IDEA 后选择 New Project，语言选择 Java，JDK 选择已安装的版本。如果列表为空，手动 Add JDK 并定位到 JDK 根目录。入门阶段可以先创建普通 Java 项目，不急着选择 Maven 或 Gradle；等学到依赖管理后再使用构建工具。

项目创建后重点认识三个位置：`src` 是源码目录，`.idea` 是 IDEA 的项目配置目录，`out` 或 `target` 是编译输出目录。新建类时在 `src` 上右键创建 Java Class，类名使用大驼峰命名（UpperCamelCase），例如 `StudentDemo`。如果类里有 `main` 方法，IDEA 左侧会出现绿色运行按钮。

项目命名建议使用英文、数字和短横线，避免空格和特殊字符；包名（Package Name）使用小写反向域名风格，例如 `com.example.demo`。普通练习可以先不建包，但从第三个文件开始就应逐步习惯包结构。

### 试一试

```java
public class IdeaProjectDemo { // 定义 IDEA 项目中的演示类
    public static void main(String[] args) { // 定义可由 IDEA 运行的入口方法
        String projectName = "first-java-project"; // 保存项目名称
        System.out.println("Run project: " + projectName); // 输出项目运行信息
    } // 结束 main 方法
} // 结束 IdeaProjectDemo 类
```

预期输出：

```text
Run project: first-java-project
```

### ⚠️ 常见坑

- **坑 1：把文件建在项目根目录** — 根目录不是默认源码目录；正确做法是在 `src` 下创建 Java 类。
- **坑 2：JDK 选择成 JRE 或空路径** — IDEA 无法编译；正确做法是在 Project SDK 中选择完整 JDK。
- **坑 3：项目一开始就套太多框架** — Spring Boot、Maven、Gradle 会增加理解成本；正确做法是先用普通 Java 项目跑通基础。

### 进阶说明

IDEA 的 Project Structure 可以设置 Project SDK、Language Level 和 Modules。Language Level 不一定等于 JDK 版本，课程要求旧语法时可以把语言级别调低。

## IDEA 运行调试（Run and Debug）

> 💡 **为什么需要运行调试？**

只会点运行按钮还不够，真实开发要能定位变量为什么变成错误值、循环为什么多跑一次、条件分支为什么没进入。调试（Debugging）让程序暂停在指定行，逐步观察执行过程。

### 怎么用

运行（Run）用于直接执行程序，调试（Debug）用于带断点执行。断点（Breakpoint）是在代码左侧行号处点击设置的红点，程序调试时会停在这里。常用按钮包括 Step Over（执行下一行但不进入方法）、Step Into（进入方法内部）、Resume（继续运行到下一个断点）。

调试时重点看 Variables 面板，它显示当前作用域里变量的值。对于初学者，最有价值的场景是调试循环、条件判断和方法调用。不要一上来盯着所有窗口，只需掌握：打断点、Debug 启动、看变量、单步执行、继续运行。

Run Configuration 保存了运行配置，例如主类、工作目录和程序参数。如果绿色按钮不可用，通常是没有 `main` 方法，或者类没有被 IDEA 当作源码识别。

### 试一试

```java
public class DebugDemo { // 定义调试演示类
    public static void main(String[] args) { // 定义程序入口方法
        int total = 0; // 定义累加变量
        for (int i = 1; i <= 3; i++) { // 从 1 循环到 3
            total = total + i; // 把当前 i 加到 total
            System.out.println("i=" + i + ", total=" + total); // 输出当前循环状态
        } // 结束 for 循环
    } // 结束 main 方法
} // 结束 DebugDemo 类
```

预期输出：

```text
i=1, total=1
i=2, total=3
i=3, total=6
```

### ⚠️ 常见坑

- **坑 1：断点打在不会执行的行** — 例如条件分支未进入；正确做法是先确认程序路径，再移动断点。
- **坑 2：把 Step Into 当作下一步** — 它会进入标准库方法导致迷路；正确做法是默认用 Step Over，需要看自定义方法时再 Step Into。
- **坑 3：修改代码后没重新运行** — 旧进程不会自动体现所有变化；正确做法是停止后重新 Run 或 Debug。

### 进阶说明

条件断点（Conditional Breakpoint）可以只在变量满足条件时暂停，例如循环到第 100 次才停。入门阶段先掌握普通断点，排查复杂循环时再使用条件断点。

## IDEA 界面配置（IDE Settings）

> 💡 **为什么需要界面配置？**

合适的界面配置能降低学习阻力，例如字体太小、编码不统一、自动导包混乱都会让初学者误以为是 Java 本身难。配置的目标不是追求花哨，而是让代码显示、输入和保存都稳定。

### 怎么用

优先检查四类配置。第一，Editor Font 设置字体和字号，保证长时间阅读不疲劳。第二，File Encodings 统一为 UTF-8，避免中文注释乱码。第三，Code Style 设置缩进和换行，入门阶段使用默认 Java 风格即可。第四，Auto Import 可以自动导入常用类，但遇到同名类时要人工确认。

界面布局上，Project 面板看文件结构，Editor 区写代码，Run/Debug 面板看输出，Problems 面板看错误。不要关闭所有工具窗口，也不要同时打开太多插件面板。对于中文系统，乱码问题通常来自文件编码、控制台编码或旧项目编码不一致，先从 IDEA 的 File Encodings 查起。

如果多人协作，格式化规则应跟项目一致；个人练习可以使用 IDEA 默认格式。快捷键方案可以选择 Windows/Linux 默认或 macOS 默认，不建议刚开始就大量改快捷键。

### 试一试

```java
public class EncodingDemo { // 定义编码验证类
    public static void main(String[] args) { // 定义程序入口方法
        String message = "中文编码正常"; // 定义包含中文的字符串
        System.out.println(message); // 输出中文内容以检查控制台编码
    } // 结束 main 方法
} // 结束 EncodingDemo 类
```

预期输出：

```text
中文编码正常
```

### ⚠️ 常见坑

- **坑 1：看到乱码就重装 JDK** — 多数乱码不是 JDK 损坏；正确做法是检查文件编码和控制台编码。
- **坑 2：过度修改代码风格** — 后续看教程会和默认格式不一致；正确做法是先使用默认 Java Code Style。
- **坑 3：把自动导包全关掉** — 初学会频繁缺少 import；正确做法是开启辅助，但同名类要人工判断。

### 进阶说明

IDEA 的 Settings Sync 可以同步个人设置，但团队项目的格式化、检查规则应通过项目配置或构建工具约束，避免只在个人 IDE 里生效。

## IDEA 插件管理（Plugin Management）

> 💡 **为什么需要插件管理？**

插件可以增强 IDEA，但插件过多会拖慢启动、改变快捷键、制造不必要的错误提示。初学阶段需要知道哪些插件真正帮助 Java 学习，哪些应该暂时跳过。

### 怎么用

在 Settings 或 Preferences 的 Plugins 页面可以搜索、安装、禁用和卸载插件。入门阶段建议保留官方 Java 支持、Maven/Gradle 支持、Git 支持；可以安装中文语言包、翻译插件或代码规范插件。不要为了“看起来专业”安装大量框架插件，尤其是你还没有学习对应框架时。

插件选择要看三个标准：是否服务当前学习任务，是否维护活跃，是否与当前 IDEA 版本兼容。安装后如果 IDEA 变慢或报奇怪错误，先禁用最近安装的插件验证。企业项目中插件要遵守团队要求，例如 CheckStyle、Alibaba Java Coding Guidelines 等，它们会把规范问题提前暴露出来。

插件与依赖不同。插件是增强 IDE 的工具，依赖是项目运行需要的库。不要以为在 IDEA 安装了某个插件，项目里就自动拥有对应 Java 类库。

### 试一试

```java
public class PluginCheckDemo { // 定义插件管理认知演示类
    public static void main(String[] args) { // 定义程序入口方法
        boolean pluginIsDependency = false; // 表示插件不是项目依赖
        System.out.println("pluginIsDependency=" + pluginIsDependency); // 输出判断结果
    } // 结束 main 方法
} // 结束 PluginCheckDemo 类
```

预期输出：

```text
pluginIsDependency=false
```

### ⚠️ 常见坑

- **坑 1：插件装得越多越好** — 插件会占用资源并影响提示；正确做法是按学习阶段安装。
- **坑 2：把插件当项目依赖** — IDE 插件不会自动进入程序运行环境；正确做法是用 Maven/Gradle 管理项目依赖。
- **坑 3：插件报错就怀疑代码错** — 插件可能版本不兼容；正确做法是禁用插件复现问题。

### 进阶说明

插件也有版本兼容关系。升级 IDEA 前可以先检查关键插件是否支持新版，团队开发中尤其要避免因为个人插件升级影响提交质量。

## 源码文件、字节码与 classpath（补充说明：命令行运行 Java 的理解断层）

> 💡 **为什么需要源码文件、字节码与 classpath？**

IDEA 帮你隐藏了很多编译细节，但报错时经常会出现 “class not found”“找不到或无法加载主类”。理解源码文件、字节码和 classpath（Class Path）后，你就能判断问题是没有编译、类名写错，还是运行路径不对。

### 怎么用

`.java` 文件是人写的源代码，`.class` 文件是 `javac` 编译后的字节码。`java` 命令运行的不是源文件路径，而是类的全限定名（Fully Qualified Name）。如果类没有包名，运行 `java HelloJava`；如果类在 `com.example` 包下，运行 `java com.example.HelloJava`，并且当前 classpath 要指向包目录的上一级。

classpath 告诉 JVM 到哪里找 `.class` 文件和依赖包。命令行里可以用 `-cp` 或 `-classpath` 指定，例如 `java -cp out HelloJava`。IDEA 的运行配置也会生成自己的 classpath，所以命令行失败而 IDEA 成功时，不代表代码一定没问题，可能只是运行路径不同。

包名、目录和运行命令要配套。`package com.example;` 的源码通常放在 `src/com/example/Hello.java`，编译输出会形成 `out/com/example/Hello.class`。运行时 classpath 指向 `out`，类名写 `com.example.Hello`。

### 试一试

```java
public class ClassPathDemo { // 定义 classpath 演示类
    public static void main(String[] args) { // 定义程序入口方法
        String className = ClassPathDemo.class.getName(); // 获取当前类名
        System.out.println(className); // 输出当前类名
    } // 结束 main 方法
} // 结束 ClassPathDemo 类
```

预期输出：

```text
ClassPathDemo
```

### ⚠️ 常见坑

- **坑 1：运行命令带 `.class` 后缀** — `java` 接收类名不是文件名；正确做法是写 `java ClassPathDemo`。
- **坑 2：在包目录内部运行全限定类名** — classpath 层级错了；正确做法是在包根目录的上一级运行。
- **坑 3：IDEA 能跑就忽略命令行** — 构建和部署常靠命令行；正确做法是至少理解 classpath 的查找规则。

### 进阶说明

后续 Maven 和 Gradle 会自动管理编译输出与依赖 classpath。理解这里的基础概念后，再看构建工具的 `target/classes`、`build/classes` 会更直观。

## 包名与目录结构（Package and Directory）

> 💡 **为什么需要包名与目录结构？**

小练习可以只有一个类，大项目会有成百上千个类。包（Package）用来组织类名，避免同名冲突，也让代码按功能分层，例如 controller、service、repository。

### 怎么用

包声明写在 Java 文件第一行有效代码处，例如 `package com.example.demo;`。包名通常全小写，使用公司域名或项目名反写，避免与第三方库冲突。目录结构要与包名一致，`com.example.demo.User` 对应目录 `com/example/demo/User.java`。

同一个包里的类可以直接访问默认访问级别成员，不同包需要 `public` 或合适的访问控制。初学阶段不必过度拆包，但至少可以按 `model`、`service`、`demo` 分类。不要把所有类都放默认包，否则后续引入框架、测试、打包时会遇到限制。

IDEA 新建 Package 时会自动创建目录。移动类时应使用 Refactor Move，让 IDEA 同步修改 package 声明和引用，不要只在文件系统里拖动。

### 试一试

```java
public class PackageNameDemo { // 定义包名认知演示类
    public static void main(String[] args) { // 定义程序入口方法
        String packageName = PackageNameDemo.class.getPackage() == null ? "default" : "named"; // 判断是否在命名包中
        System.out.println(packageName); // 输出包判断结果
    } // 结束 main 方法
} // 结束 PackageNameDemo 类
```

预期输出：

```text
default
```

### ⚠️ 常见坑

- **坑 1：package 声明和目录不一致** — 编译或运行时找不到类；正确做法是让 IDE 自动维护包结构。
- **坑 2：长期使用默认包** — 默认包不适合正式项目；正确做法是从小项目开始练习命名包。
- **坑 3：包名使用大写或中文** — 不符合 Java 生态习惯；正确做法是使用小写英文和点分层。

### 进阶说明

包结构通常也反映架构分层。学习 Spring 后，你会看到组件扫描按包路径查找类，因此早期养成清晰包名习惯很重要。

## ✅ 你已经学会了什么

- [ ] 我能说清 Java 的跨平台、强类型、面向对象和生态优势。
- [ ] 我理解 JDK、JRE、JVM 的区别，并知道开发必须安装 JDK。
- [ ] 我能配置 `JAVA_HOME` 和 `Path`，并用 `java -version`、`javac -version` 验证环境。
- [ ] 我能用命令行编译并运行一个最小 Java 程序。
- [ ] 我能解释 `.java`、`.class` 和 classpath 的关系。
- [ ] 我能理解包名和目录结构为什么要保持一致。
- [ ] 我能在 IDEA 中新建普通 Java 项目并选择正确 JDK。
- [ ] 我能区分 `src` 源码目录、项目配置目录和编译输出目录。
- [ ] 我能使用 IDEA 的 Run 和 Debug，并通过断点观察变量。
- [ ] 我能配置 IDEA 的字体、编码、代码风格和自动导包。
- [ ] 我能判断插件和项目依赖的区别，并按需要管理插件。

## 📚 延伸阅读

- 想深入了解：搜索 "Dev.java getting started Java"
- 想深入了解：搜索 "Oracle Java SE Documentation"
- 想深入了解：搜索 "IntelliJ IDEA Help create run debug Java application"
- 相关知识点：基础语法、流程控制与数组（见 `02_Java基础语法、流程控制与数组.md`）
