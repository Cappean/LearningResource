# Java 抽象类型与常用类（Abstract Types and Common Classes）

> 📌 **适用版本**：推荐 JDK 17/21/25；日期时间以 Java 8 引入的 `java.time` 为主，兼容现代项目。
> 🎯 **学习优先级**：必学：抽象类、接口、枚举、String 和日期时间会贯穿集合、框架、接口设计和业务开发。
> 📖 **前置要求**：建议先看 `03_Java面向对象基础.md`，理解类、对象、继承、封装和多态。

---

## 抽象类（Abstract Class）

> 💡 **为什么需要抽象类？**

有些父类只想提供公共结构和部分实现，不应该被直接创建对象。例如“支付方式”可以规定 `pay` 方法，但具体支付要由银行卡、余额或第三方支付实现。抽象类（Abstract Class）就是为这种“半成品父类”准备的。

### 怎么用

使用 `abstract` 修饰类表示抽象类。抽象类可以有普通字段、普通方法、构造方法，也可以有抽象方法（Abstract Method）。抽象方法只有声明没有方法体，子类必须实现，除非子类自己也是抽象类。

抽象类适合表达同一类事物的公共基础。例如 `Shape` 提供颜色字段和通用打印方法，同时要求子类实现 `area()`。如果父类里既有可复用代码，又有必须由子类决定的行为，抽象类比普通父类更明确。

抽象类不能 `new`，但可以作为引用类型接收子类对象，这仍然体现多态。构造方法存在的意义是初始化父类字段，由子类创建时通过 `super(...)` 调用。

### 试一试

```java
public class AbstractClassDemo { // 定义抽象类演示类
    public static void main(String[] args) { // 定义程序入口方法
        Shape shape = new Rectangle(3, 4); // 使用抽象父类引用指向子类对象
        System.out.println(shape.area()); // 调用子类实现的面积方法
    } // 结束 main 方法
} // 结束 AbstractClassDemo 类

abstract class Shape { // 定义抽象类 Shape
    abstract int area(); // 定义抽象方法要求子类计算面积
} // 结束 Shape 类

class Rectangle extends Shape { // 定义矩形类继承 Shape
    private int width; // 定义宽度字段
    private int height; // 定义高度字段

    Rectangle(int width, int height) { // 定义矩形构造方法
        this.width = width; // 初始化宽度
        this.height = height; // 初始化高度
    } // 结束构造方法

    @Override // 标注重写抽象方法
    int area() { // 实现面积计算方法
        return width * height; // 返回宽乘高
    } // 结束 area 方法
} // 结束 Rectangle 类
```

预期输出：

```text
12
```

### ⚠️ 常见坑

- **坑 1：尝试 `new` 抽象类** — 抽象类是不完整模板；正确做法是创建具体子类对象。
- **坑 2：抽象方法写方法体** — 抽象方法只声明不实现；正确做法是把实现放到子类或改成普通方法。
- **坑 3：把抽象类当接口乱用** — Java 类只能单继承；正确做法是有共享状态和实现时用抽象类，多能力约束用接口。

### 进阶说明

模板方法模式常用抽象类：父类固定流程，子类补充某些步骤。不要把所有父类都做成抽象类，只有确实不应实例化时才使用。

## 接口（Interface）

> 💡 **为什么需要接口？**

很多时候你关心的是对象“能做什么”，而不是它“是什么”。接口（Interface）用来定义能力契约，例如可支付、可排序、可关闭，让不同类在没有共同父类的情况下遵守同一调用方式。

### 怎么用

使用 `interface` 定义接口，类使用 `implements` 实现接口。接口中的抽象方法默认是 `public abstract`，实现类必须提供具体实现。一个类可以实现多个接口，这是 Java 解决多能力建模的主要方式。

接口适合表达能力，例如 `Runnable` 表示可运行，`Comparable` 表示可比较。抽象类适合表达类别和共享实现，例如所有动物都有名字和年龄。选型时，若多个类只是共享能力，用接口；若它们有共同父类状态和复用逻辑，用抽象类。

Java 8 后接口可以有默认方法（Default Method）和静态方法，但默认方法应谨慎使用，主要用于给已有接口增加新能力而不破坏实现类。入门阶段先把接口理解为稳定契约。

### 试一试

```java
public class InterfaceDemo { // 定义接口演示类
    public static void main(String[] args) { // 定义程序入口方法
        Printer printer = new ConsolePrinter(); // 使用接口引用指向实现类对象
        printer.print("hello"); // 调用接口定义的打印能力
    } // 结束 main 方法
} // 结束 InterfaceDemo 类

interface Printer { // 定义打印接口
    void print(String text); // 声明打印方法
} // 结束 Printer 接口

class ConsolePrinter implements Printer { // 定义控制台打印实现类
    @Override // 标注实现接口方法
    public void print(String text) { // 实现打印方法
        System.out.println(text); // 输出传入文本
    } // 结束 print 方法
} // 结束 ConsolePrinter 类
```

预期输出：

```text
hello
```

### ⚠️ 常见坑

- **坑 1：接口方法实现时降低访问权限** — 接口方法是 public；正确做法是实现方法也写 `public`。
- **坑 2：接口设计过大** — 实现类被迫实现不需要的方法；正确做法是拆成小接口，遵守接口隔离思想。
- **坑 3：接口和抽象类选型混乱** — 接口表达能力，抽象类表达带共享实现的类别；正确做法是先判断关系和复用需求。

### 进阶说明

框架大量依赖接口编程，例如 Service 接口和实现类分离。接口让调用方依赖抽象，具体实现可以替换，测试时也更容易用模拟对象。

## 枚举（Enum）

> 💡 **为什么需要枚举？**

业务里常有固定取值，例如订单状态只能是待支付、已支付、已取消。如果直接用字符串或数字，容易写错、漏判断、含义不清。枚举（Enum）把有限取值定义成类型安全的常量集合。

### 怎么用

使用 `enum` 定义枚举，每个枚举值都是该枚举类型的实例。比较枚举值可以使用 `==`，因为枚举值是固定单例。枚举可以有字段、构造方法和普通方法，用来保存展示名称、编码等信息。

简单枚举适合直接列值，例如 `Status.PAID`。如果要和数据库或接口交互，通常给枚举增加 code 字段，并提供根据 code 查找枚举的方法。不要把用户可变输入直接当枚举名解析，解析前要做校验。

与常量类相比，枚举更安全：方法参数写成 `OrderStatus` 后，调用者只能传合法状态；常量字符串则可能传入任何字符串。与数字状态码相比，枚举可读性更好。

### 试一试

```java
public class EnumDemo { // 定义枚举演示类
    public static void main(String[] args) { // 定义程序入口方法
        OrderStatus status = OrderStatus.PAID; // 使用枚举值表示订单状态
        System.out.println(status.getText()); // 输出状态展示文本
    } // 结束 main 方法
} // 结束 EnumDemo 类

enum OrderStatus { // 定义订单状态枚举
    CREATED("待支付"), // 定义待支付状态
    PAID("已支付"); // 定义已支付状态

    private String text; // 定义展示文本字段

    OrderStatus(String text) { // 定义枚举构造方法
        this.text = text; // 初始化展示文本
    } // 结束构造方法

    public String getText() { // 定义读取展示文本的方法
        return text; // 返回展示文本
    } // 结束 getText 方法
} // 结束 OrderStatus 枚举
```

预期输出：

```text
已支付
```

### ⚠️ 常见坑

- **坑 1：用字符串代替固定状态** — 容易拼写错误；正确做法是使用枚举类型限制取值。
- **坑 2：枚举构造方法写成 public** — 枚举值只能在枚举内部创建；正确做法是省略或使用私有构造。
- **坑 3：把枚举名直接暴露给外部系统** — 重命名会影响兼容；正确做法是使用稳定 code 字段。

### 进阶说明

枚举可以实现接口，因此每个枚举值也可以有不同行为。但行为过多时要警惕枚举变成复杂业务类，必要时拆分策略类。

## String 字符串（String）

> 💡 **为什么需要 String？**

用户名、手机号、接口参数、日志文本、SQL 片段都离不开字符串。String 是 Java 最常用的类之一，理解它的不可变性和比较方式，可以避免大量隐藏错误。

### 怎么用

`String` 表示字符串对象。字符串内容不可变（Immutable），任何看似修改字符串的方法都会返回新字符串，而不是改变原对象。常用方法包括 `length()` 获取长度，`contains()` 判断包含，`substring()` 截取，`equals()` 比较内容，`trim()` 去掉首尾空白。

比较字符串内容必须使用 `equals`，不要使用 `==`。`==` 比较两个引用是否指向同一个对象，而不是内容是否相同。拼接少量字符串可以用 `+`，循环大量拼接应使用 `StringBuilder`，因为频繁创建新字符串会浪费内存。

`String`、`StringBuilder`、`StringBuffer` 的区别：`String` 不可变，适合普通文本；`StringBuilder` 可变且非线程安全，适合单线程大量拼接；`StringBuffer` 可变且线程安全，但性能开销更大，现代项目较少作为首选。

### 试一试

```java
public class StringDemo { // 定义字符串演示类
    public static void main(String[] args) { // 定义程序入口方法
        String name = "Java"; // 定义字符串变量
        String upper = name.toUpperCase(); // 调用方法得到新字符串
        System.out.println(name); // 输出原字符串
        System.out.println(upper); // 输出转换后的字符串
        System.out.println(name.equals("Java")); // 比较字符串内容
    } // 结束 main 方法
} // 结束 StringDemo 类
```

预期输出：

```text
Java
JAVA
true
```

### ⚠️ 常见坑

- **坑 1：用 `==` 比较字符串内容** — 引用相同不等于内容比较；正确做法是使用 `equals`。
- **坑 2：以为 `toUpperCase()` 会修改原字符串** — String 不可变；正确做法是接收返回的新字符串。
- **坑 3：循环里大量使用 `+` 拼接** — 会创建许多临时对象；正确做法是使用 `StringBuilder`。

### 进阶说明

字符串常量池（String Pool）会复用字面量字符串，这是 `==` 有时“看起来能用”的原因，但业务代码不能依赖这种偶然表现。

## Object、equals 与 hashCode（补充说明：后续集合类必须理解）

> 💡 **为什么需要 Object、equals 与 hashCode？**

所有 Java 类最终都继承自 Object。集合去重、哈希表查找、对象比较都会用到 `equals` 和 `hashCode`，如果不理解它们，后面学习 `HashSet`、`HashMap` 会经常出错。

### 怎么用

`Object` 是 Java 类层次的根类，常见方法包括 `toString()`、`equals()`、`hashCode()`。默认 `equals()` 比较对象引用，默认 `hashCode()` 通常和对象身份相关。如果你希望两个对象按业务字段判断相等，就需要重写 `equals`，并同步重写 `hashCode`。

规则是：如果两个对象 `equals` 为 true，它们的 `hashCode` 必须相同；如果 `hashCode` 相同，`equals` 不一定为 true。IDEA 可以生成这两个方法，初学阶段先知道它们必须成对出现。

`toString()` 用来提供对象的可读文本，调试和日志里很常用。没有重写时，打印对象通常会看到类名加哈希值，不利于排查。

### 试一试

```java
public class ObjectMethodDemo { // 定义 Object 方法演示类
    public static void main(String[] args) { // 定义程序入口方法
        User user = new User("Tom"); // 创建用户对象
        System.out.println(user.toString()); // 输出对象的可读文本
    } // 结束 main 方法
} // 结束 ObjectMethodDemo 类

class User { // 定义用户类
    private String name; // 定义姓名字段

    User(String name) { // 定义构造方法
        this.name = name; // 初始化姓名字段
    } // 结束构造方法

    @Override // 标注重写 Object 方法
    public String toString() { // 定义对象文本方法
        return "User{name='" + name + "'}"; // 返回可读文本
    } // 结束 toString 方法
} // 结束 User 类
```

预期输出：

```text
User{name='Tom'}
```

### ⚠️ 常见坑

- **坑 1：只重写 `equals` 不重写 `hashCode`** — 哈希集合会行为异常；正确做法是两者成对重写。
- **坑 2：用默认 `toString` 排查业务对象** — 输出信息不可读；正确做法是重写关键对象的 `toString`。
- **坑 3：把 `hashCode` 当唯一 ID** — 哈希值可能冲突；正确做法是只把它用于哈希结构定位。

### 进阶说明

Java 16 起正式引入 record，能自动生成构造、访问器、`equals`、`hashCode` 和 `toString`。但学习普通类的这些方法仍然必要，因为大量项目和框架还在使用普通类。

## 日期时间（Date and Time）

> 💡 **为什么需要日期时间？**

订单创建时间、会员到期时间、日志时间、定时任务都需要处理日期时间。Java 早期日期类容易混淆，现代项目应优先使用 Java 8 引入的新日期时间 API。

### 怎么用

现代日期时间 API 位于 `java.time` 包。`LocalDate` 表示不带时间的日期，`LocalTime` 表示不带日期的时间，`LocalDateTime` 表示日期加时间但不含时区，`ZonedDateTime` 表示带时区的日期时间，`Instant` 表示时间线上的瞬间。

常见操作包括获取当前时间、创建指定日期、加减时间、格式化和解析。格式化使用 `DateTimeFormatter`，不要使用旧的 `SimpleDateFormat` 处理新代码。旧类 `Date`、`Calendar` 在老项目里仍能见到，但可读性和线程安全都不如 `java.time`。

选型时：只关心生日用 `LocalDate`；只关心营业时间用 `LocalTime`；系统内部记录精确时刻用 `Instant`；给用户展示本地时间时结合 `ZoneId`。不要把无时区的 `LocalDateTime` 当全球统一时间存储。

### 试一试

```java
import java.time.LocalDate; // 导入 LocalDate 日期类
import java.time.format.DateTimeFormatter; // 导入日期格式化类

public class DateTimeDemo { // 定义日期时间演示类
    public static void main(String[] args) { // 定义程序入口方法
        LocalDate date = LocalDate.of(2026, 7, 6); // 创建指定日期
        LocalDate nextDay = date.plusDays(1); // 在日期上增加一天
        DateTimeFormatter formatter = DateTimeFormatter.ofPattern("yyyy-MM-dd"); // 创建格式化规则
        System.out.println(nextDay.format(formatter)); // 输出格式化后的日期
    } // 结束 main 方法
} // 结束 DateTimeDemo 类
```

预期输出：

```text
2026-07-07
```

### ⚠️ 常见坑

- **坑 1：新代码继续优先使用 `Date` 和 `Calendar`** — API 设计较旧且容易混淆；正确做法是优先使用 `java.time`。
- **坑 2：忽视时区** — 跨地区系统会出现时间偏差；正确做法是存储时刻用 `Instant`，展示时转换到用户时区。
- **坑 3：格式化模式写错大小写** — `MM` 是月份，`mm` 是分钟；正确做法是仔细区分格式符号。

### 进阶说明

日期时间对象大多不可变，`plusDays` 这类方法会返回新对象。处理时间段可以学习 `Duration` 和 `Period`，前者偏时间长度，后者偏日期周期。

## 包装类与自动装箱（补充说明：泛型和集合不支持基本类型）

> 💡 **为什么需要包装类与自动装箱？**

集合和泛型只能保存引用类型，不能直接写 `List<int>`。包装类（Wrapper Class）把基本类型包装成对象，例如 `Integer` 包装 `int`，这是后续学习集合、泛型、反射和框架绑定参数的基础。

### 怎么用

八种基本类型都有对应包装类：`byte` 对应 `Byte`，`short` 对应 `Short`，`int` 对应 `Integer`，`long` 对应 `Long`，`float` 对应 `Float`，`double` 对应 `Double`，`char` 对应 `Character`，`boolean` 对应 `Boolean`。Java 会在很多场景自动完成装箱（Autoboxing）和拆箱（Unboxing），例如把 `int` 放入 `Integer` 变量。

包装类常用在三类场景：集合元素类型，例如 `List<Integer>`；表示可能为空的数值，例如数据库里的可空年龄；使用工具方法，例如 `Integer.parseInt("123")` 把字符串转整数。基本类型有默认值，包装类变量默认是 `null`，这一点在对象字段里尤其重要。

比较包装类时要注意，`Integer a = 100; Integer b = 100;` 使用 `==` 可能为 true，但这来自缓存机制，不应依赖。比较数值内容应拆箱比较或使用 `equals`，处理可能为 null 的包装类前要先判空。

### 试一试

```java
public class WrapperDemo { // 定义包装类演示类
    public static void main(String[] args) { // 定义程序入口方法
        Integer count = Integer.valueOf(3); // 创建 Integer 包装对象
        int next = count + 1; // 自动拆箱后参与整数运算
        int parsed = Integer.parseInt("10"); // 把字符串解析为整数
        System.out.println(next); // 输出运算结果
        System.out.println(parsed); // 输出解析结果
    } // 结束 main 方法
} // 结束 WrapperDemo 类
```

预期输出：

```text
4
10
```

### ⚠️ 常见坑

- **坑 1：包装类变量为 null 时自动拆箱** — 会抛出空指针异常；正确做法是拆箱前判空或提供默认值。
- **坑 2：用 `==` 比较包装类对象** — 可能比较的是引用；正确做法是使用 `equals` 或拆成基本类型。
- **坑 3：泛型里写基本类型** — `List<int>` 不合法；正确做法是使用 `List<Integer>`。

### 进阶说明

包装类大多是不可变对象。频繁装箱拆箱会有性能成本，但普通业务代码优先保证类型正确，性能敏感场景再评估基本类型数组或专用集合。

## BigDecimal 精确小数（补充说明：数据类型章节提到金额精度后必须补齐）

> 💡 **为什么需要 BigDecimal？**

`double` 和 `float` 使用二进制浮点表示，很多十进制小数无法精确保存。金额、税率、积分兑换等业务需要可控精度，BigDecimal（Big Decimal）就是 Java 中处理精确十进制计算的常用类。

### 怎么用

创建 BigDecimal 时优先使用字符串构造或 `BigDecimal.valueOf`，不要直接使用 `new BigDecimal(0.1)`，因为传入的 `double` 本身已经不精确。加减乘除分别使用 `add`、`subtract`、`multiply`、`divide`，它们都会返回新对象。

除法可能出现无限小数，例如 `1 / 3`，必须指定保留位数和舍入模式（RoundingMode），否则会抛出异常。比较 BigDecimal 数值大小用 `compareTo`，不要直接用 `equals` 判断业务数值相等，因为 `equals` 会同时比较数值和小数位，例如 `1.0` 与 `1.00` 的 `equals` 为 false。

BigDecimal 适合精确计算，但写法比基本类型复杂。普通计数、数组索引、循环变量不需要 BigDecimal；金额和精确小数才需要。

### 试一试

```java
import java.math.BigDecimal; // 导入 BigDecimal 类

public class BigDecimalDemo { // 定义 BigDecimal 演示类
    public static void main(String[] args) { // 定义程序入口方法
        BigDecimal price = new BigDecimal("19.90"); // 使用字符串创建价格
        BigDecimal count = new BigDecimal("3"); // 使用字符串创建数量
        BigDecimal total = price.multiply(count); // 使用 multiply 计算总价
        System.out.println(total); // 输出精确总价
    } // 结束 main 方法
} // 结束 BigDecimalDemo 类
```

预期输出：

```text
59.70
```

### ⚠️ 常见坑

- **坑 1：使用 `new BigDecimal(0.1)`** — double 已经不精确；正确做法是用字符串或 `valueOf`。
- **坑 2：除法不指定舍入规则** — 无限小数会抛异常；正确做法是指定 scale 和 RoundingMode。
- **坑 3：用 `equals` 判断金额数值相等** — 小数位不同会影响结果；正确做法是业务比较使用 `compareTo`。

### 进阶说明

数据库金额字段通常使用 decimal 类型，Java 端对应 BigDecimal。接口传输金额时要统一单位和精度，避免前后端一个按元、一个按分处理。

## ✅ 你已经学会了什么

- [ ] 我能解释抽象类不能实例化，并知道它适合提供共享实现和抽象约束。
- [ ] 我能定义抽象方法，并让子类完成实现。
- [ ] 我能解释接口表示能力契约，并用 `implements` 实现接口。
- [ ] 我能区分接口和抽象类的常见选型场景。
- [ ] 我能使用枚举表达固定取值，并给枚举增加字段和方法。
- [ ] 我知道枚举比字符串常量更类型安全。
- [ ] 我能使用 String 常见方法处理文本。
- [ ] 我理解 String 不可变，并能正确使用 `equals` 比较内容。
- [ ] 我知道大量字符串拼接应使用 `StringBuilder`。
- [ ] 我能说明 Object 是所有类的根类。
- [ ] 我知道 `equals` 和 `hashCode` 要成对重写。
- [ ] 我能使用 `toString` 提升对象调试可读性。
- [ ] 我能使用 `LocalDate`、`LocalDateTime`、`DateTimeFormatter` 处理现代日期时间。
- [ ] 我知道新项目应优先使用 `java.time`，而不是旧的 `Date` 和 `Calendar`。
- [ ] 我能区分基本类型和包装类，并知道自动装箱、拆箱的风险。
- [ ] 我能使用 BigDecimal 处理金额等精确小数计算。

## 📚 延伸阅读

- 想深入了解：搜索 "Oracle Java tutorial interfaces and inheritance"
- 想深入了解：搜索 "Oracle java.time tutorial Date Time"
- 想深入了解：搜索 "Java enum official documentation"
- 相关知识点：集合、泛型与注解（见 `05_Java集合、泛型与注解.md`）
