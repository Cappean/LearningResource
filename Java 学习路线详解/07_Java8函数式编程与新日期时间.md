# Java8函数式编程与新日期时间（Functional Programming and Date-Time API）

> 📌 **适用版本**：Java 8+；Stream、Lambda、Optional、接口默认方法和 java.time 均从 Java 8 开始可用。
> 🎯 **学习优先级**：必学：这些特性改变了集合处理、空值表达、接口演进和日期时间编程方式，是现代 Java 代码的日常语法。
> 📖 **前置要求**：建议先学习 04_Java常用类与集合.md、05_Java泛型与注解.md，理解集合、接口、泛型和基本面向对象设计。

---

## 1. Lambda表达式（Lambda Expression）

> 💡 **为什么需要 Lambda 表达式？**

按钮回调、线程任务、集合排序和过滤都需要“把一段行为传给方法”。Lambda 表达式（Lambda Expression）让行为可以像数据一样传递，避免为一次性逻辑写大量匿名内部类，让代码更接近“做什么”而不是“创建什么对象”。

### 怎么用

Lambda 的基本形式是 `(参数) -> 表达式或代码块`。它只能赋值给函数式接口（Functional Interface），也就是只有一个抽象方法的接口，例如 `Runnable`、`Comparator`、`Predicate`、`Function`。编译器会根据目标接口推断参数类型，所以 `Comparator<String> c = (a, b) -> a.length() - b.length();` 是合法的。

如果 Lambda 只有一个表达式，可以省略 `return` 和花括号；如果有多行逻辑，就使用代码块并显式 `return`。方法引用（Method Reference）是 Lambda 的简写，例如 `System.out::println` 等价于 `x -> System.out.println(x)`。不要为了追求简短把复杂业务全部塞进一行 Lambda；可读性比形式新颖更重要。

横向对比：匿名内部类可以定义字段、多个方法和复杂状态，适合特殊对象；Lambda 适合短小的行为参数；方法引用适合已有方法刚好匹配函数式接口的情况。

### 试一试

```java
import java.util.Arrays; // 导入数组工具类
import java.util.List; // 导入列表接口

public class LambdaDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        List<String> names = Arrays.asList("Tom", "Alex", "Li"); // 创建待排序姓名列表
        names.sort((a, b) -> a.length() - b.length()); // 使用 Lambda 按字符串长度排序
        names.forEach(name -> System.out.println(name)); // 使用 Lambda 逐个输出元素
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
Li
Tom
Alex
```

### ⚠️ 常见坑

- **坑 1：不知道 Lambda 必须依附函数式接口** — Lambda 不是独立类型；先确认目标接口只有一个抽象方法。
- **坑 2：在 Lambda 中修改外部局部变量** — Java 要求捕获的局部变量是 final 或事实 final；需要累计时优先使用 Stream 归约或局部对象字段。
- **坑 3：把复杂业务写成一长串箭头表达式** — 过度压缩会降低可读性；复杂逻辑提取成具名方法，再用方法引用。

### 进阶说明

标准入门大纲补充说明：Java 8 还内置了常用函数式接口，例如 `Consumer<T>` 表示消费值、`Supplier<T>` 表示提供值、`Predicate<T>` 表示判断、`Function<T,R>` 表示转换。掌握这四类接口后，很多 Stream 和框架回调都能读懂。

---

## 2. Stream API（Stream API）

> 💡 **为什么需要 Stream API？**

集合处理经常要过滤、转换、排序、分组和统计。Stream API 把这些步骤串成管道，让代码表达数据处理流程，减少临时变量和手写循环，也更容易看出每一步的目的。

### 怎么用

Stream 不是集合本身，而是对数据源的一次流水线处理。常见步骤分三类：创建流，例如 `list.stream()`；中间操作，例如 `filter`、`map`、`sorted`；终端操作，例如 `collect`、`count`、`forEach`。中间操作是惰性求值（Lazy Evaluation），没有终端操作时不会真正执行。

`filter` 用于筛选，`map` 用于转换，`flatMap` 用于把多层结构摊平，`collect` 用于收集结果。需要修改原集合时不要在 Stream 中偷偷做副作用，优先返回新集合。并行流（Parallel Stream）看起来简单，但只适合无共享状态、数据量较大、计算密集的场景；涉及数据库、网络、锁或顺序要求时要谨慎。

横向对比：普通 `for` 循环适合需要索引、提前退出、复杂状态控制的场景；Stream 适合声明式批量转换；SQL 适合数据库侧过滤聚合。不要把所有循环机械改成 Stream。

### 试一试

```java
import java.util.Arrays; // 导入数组工具类
import java.util.List; // 导入列表接口
import java.util.stream.Collectors; // 导入收集器工具

public class StreamDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        List<Integer> numbers = Arrays.asList(1, 2, 3, 4, 5); // 创建数字列表
        List<Integer> result = numbers.stream() // 从列表创建顺序流
                .filter(n -> n % 2 == 1) // 保留奇数
                .map(n -> n * n) // 把每个奇数转换为平方
                .collect(Collectors.toList()); // 把结果收集为新列表
        System.out.println(result); // 输出处理后的列表
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
[1, 9, 25]
```

### ⚠️ 常见坑

- **坑 1：忘记终端操作** — 只有 `filter`、`map` 不会执行；必须接 `collect`、`count`、`forEach` 等终端操作。
- **坑 2：重复使用同一个 Stream** — Stream 消费一次后就关闭；需要再次处理时从数据源重新创建流。
- **坑 3：在 Stream 中修改外部集合** — 副作用会让并行和调试变复杂；用 `collect` 生成结果集合。

### 进阶说明

分组统计常用 `Collectors.groupingBy`、`counting`、`mapping`。数据量大时要关注装箱拆箱成本，数值计算可用 `IntStream`、`LongStream`、`DoubleStream`。后续学习数据库和消息处理时，Stream 的“管道”思路也能帮助理解数据流转。

---

## 3. Optional类（Optional）

> 💡 **为什么需要 Optional？**

空指针异常经常来自“这个方法可能没有结果，但调用者没注意”。Optional 类（Optional）把“可能为空”显式写进返回值类型，让调用者必须面对有值和无值两种情况。

### 怎么用

创建 Optional 有三种常见方式：`Optional.of(value)` 要求 value 不能为 null；`Optional.ofNullable(value)` 允许 value 为 null；`Optional.empty()` 表示没有值。读取时不要直接 `get()`，应该使用 `orElse`、`orElseGet`、`orElseThrow`、`ifPresent`、`map` 等方法。

Optional 最适合作为方法返回值，不适合作为字段、方法参数或集合元素。它表达的是“查找结果可能不存在”，不是替代所有 null。业务上如果必须区分“未提供”“提供了 null”“值为空字符串”，仍需要明确建模。

横向对比：返回 null 简短但调用者容易漏判；Optional 更啰嗦但语义清楚；异常适合表达失败，不适合表达“正常地没有结果”；空集合适合表达“没有多个结果”。

### 试一试

```java
import java.util.Optional; // 导入 Optional 类型

public class OptionalDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        String name = null; // 准备一个可能为空的值
        Optional<String> optional = Optional.ofNullable(name); // 把可能为空的值包装为 Optional
        String result = optional.orElse("unknown"); // 没有值时使用默认值
        System.out.println(result); // 输出最终结果
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
unknown
```

### ⚠️ 常见坑

- **坑 1：`Optional.of(null)`** — `of` 会立刻抛出空指针异常；不确定是否为空时用 `ofNullable`。
- **坑 2：滥用 `get()`** — `get()` 在无值时抛异常；优先使用 `orElseThrow` 表达明确错误。
- **坑 3：把 Optional 用作实体字段** — 很多序列化框架、ORM 和 JavaBean 工具不适配；实体字段仍使用普通类型并做好校验。

### 进阶说明

`orElse` 和 `orElseGet` 有区别：`orElse` 的默认值会先被计算，`orElseGet` 的 Supplier 只有无值时才执行。默认值构造成本高或有副作用时，应使用 `orElseGet`。

---

## 4. 接口默认方法（Default Method）

> 💡 **为什么需要接口默认方法？**

接口发布后，如果直接新增抽象方法，所有实现类都会编译失败。接口默认方法（Default Method）允许接口新增带默认实现的方法，从而在不破坏旧实现类的情况下演进 API。

### 怎么用

在接口方法前加 `default` 并提供方法体，就是默认方法。实现类可以直接继承默认实现，也可以重写它。接口还可以定义静态方法（Static Method），用于放和接口强相关的工具逻辑，例如 `Comparator.comparing`。

默认方法解决的是“接口演进”，不是鼓励把业务实现都写进接口。接口仍应表达能力和契约，默认方法只放通用、稳定、可被多数实现复用的逻辑。如果一个类实现两个接口，而两个接口提供同签名默认方法，类必须显式重写以消除冲突。

横向对比：抽象类可以有字段、构造器和状态，适合共享实现骨架；接口默认方法不能保存实例状态，更适合能力组合和 API 兼容演进。

### 试一试

```java
public class DefaultMethodDemo { // 定义可独立运行的示例类
    interface Named { // 定义带默认方法的接口
        String name(); // 定义必须由实现类提供的抽象方法
        default String displayName() { // 定义接口默认方法
            return "Name: " + name(); // 复用抽象方法生成展示文本
        } // 结束默认方法
    } // 结束接口

    static class User implements Named { // 定义实现接口的用户类
        public String name() { // 实现抽象方法
            return "Java"; // 返回用户名称
        } // 结束 name 方法
    } // 结束 User 类

    public static void main(String[] args) { // 定义程序入口
        Named user = new User(); // 用接口类型接收实现对象
        System.out.println(user.displayName()); // 调用继承来的默认方法
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
Name: Java
```

### ⚠️ 常见坑

- **坑 1：把默认方法当多继承状态使用** — 接口没有实例字段，不能替代抽象类的状态复用。
- **坑 2：多个接口默认方法冲突** — 实现类必须重写冲突方法并选择调用哪个接口的默认实现。
- **坑 3：默认方法中依赖不稳定抽象方法** — 子类实现不一致会让默认行为不可预测；默认方法应保持简单。

### 进阶说明

Java 集合框架在 Java 8 中通过默认方法新增了 `forEach`、`removeIf`、`replaceAll` 等能力，这正是默认方法的典型用途：让老实现类自动获得新 API。

---

## 5. 新日期时间API（Date-Time API）

> 💡 **为什么需要新日期时间 API？**

旧的 `Date` 和 `Calendar` 可变、月份从 0 开始、线程安全差，写业务日期非常容易出错。新日期时间 API（Date-Time API，`java.time`）提供不可变、类型清晰、线程安全的日期时间模型。

### 怎么用

只表示日期用 `LocalDate`，只表示时间用 `LocalTime`，表示本地日期时间用 `LocalDateTime`，表示带时区的瞬间用 `Instant` 或 `ZonedDateTime`。业务系统里要先分清“墙上时间”和“时间线上的瞬间”：用户预约 2026-07-06 09:00 通常是本地日期时间；日志事件发生点更适合 `Instant`。

格式化和解析使用 `DateTimeFormatter`。日期加减使用 `plusDays`、`minusMonths` 等方法；计算间隔可以用 `Duration`（时间量）和 `Period`（日期量）。`java.time` 类型不可变，每次加减都会返回新对象，原对象不会改变。

横向对比：新项目优先使用 `java.time`；必须和老 API 交互时再转换 `Date`、`Calendar`；数据库中时间字段要统一约定时区，避免服务器、数据库、用户所在地不一致。

### 试一试

```java
import java.time.LocalDate; // 导入本地日期类型
import java.time.format.DateTimeFormatter; // 导入日期格式化器

public class DateTimeDemo { // 定义可独立运行的示例类
    public static void main(String[] args) { // 定义程序入口
        LocalDate date = LocalDate.of(2026, 7, 6); // 创建指定年月日的日期
        LocalDate nextWeek = date.plusDays(7); // 计算七天后的日期
        DateTimeFormatter formatter = DateTimeFormatter.ofPattern("yyyy-MM-dd"); // 创建日期格式
        System.out.println(nextWeek.format(formatter)); // 按指定格式输出日期
    } // 结束 main 方法
} // 结束示例类
```

预期输出：

```text
2026-07-13
```

### ⚠️ 常见坑

- **坑 1：混用 `Date`、`Calendar` 和 `java.time`** — 模型混乱会导致时区和格式问题；新代码统一使用 `java.time`。
- **坑 2：把 `LocalDateTime` 当绝对时间存储** — 它没有时区信息；跨地区日志和事件时间优先用 `Instant`。
- **坑 3：忘记不可变特性** — `date.plusDays(1)` 不会修改原对象；必须接收返回值。

### 进阶说明

标准入门大纲补充说明：日期时间学习还应覆盖时区（ZoneId）、时间戳（Timestamp）、格式化线程安全和数据库映射。`DateTimeFormatter` 是不可变且线程安全的，明显优于旧的 `SimpleDateFormat`。

---

## ✅ 你已经学会了什么

- [ ] 我能用 Lambda 表达式传递短小行为，并知道它依附函数式接口。
- [ ] 我能区分 Lambda、匿名内部类和方法引用的适用场景。
- [ ] 我能用 Stream API 完成过滤、转换和收集。
- [ ] 我理解 Stream 的中间操作、终端操作和惰性求值。
- [ ] 我知道并行流不能随意用于有共享状态或 IO 的场景。
- [ ] 我能用 Optional 表达可能没有结果，并避免直接 `get()`。
- [ ] 我理解 Optional、null、异常和空集合的语义差异。
- [ ] 我能用接口默认方法演进接口，并处理默认方法冲突。
- [ ] 我能用 `LocalDate`、`LocalDateTime`、`Instant` 和 `DateTimeFormatter` 处理常见日期时间问题。
- [ ] 我知道 `java.time` 不可变、线程安全，并能避免旧日期 API 的常见问题。

## 📚 延伸阅读

- 想深入了解：搜索 "Oracle Java Lambda Expressions"
- 想深入了解：搜索 "Oracle Java Stream API"
- 想深入了解：搜索 "Oracle Java Optional"
- 想深入了解：搜索 "Oracle java.time tutorial"
- 相关知识点：集合、泛型、接口、数据库时间字段、并发线程安全
