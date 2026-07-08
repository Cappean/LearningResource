# Java 基础语法、流程控制与数组（Java Syntax, Control Flow and Arrays）

> 📌 **适用版本**：推荐 JDK 17/21/25；本文示例使用 Java 8 兼容语法，适合所有主流课程环境。
> 🎯 **学习优先级**：必学：变量、分支、循环和数组是后续方法、对象、集合与算法的共同基础。
> 📖 **前置要求**：建议先看 `01_Java环境搭建与IDEA开发工具.md`，确保能编译运行 Java 程序。

---

## 变量、字面量与运算符（补充说明：标准 Java 入门大纲通常在数据类型前讲解）

> 💡 **为什么需要变量、字面量与运算符？**

程序本质上是在保存数据、计算数据、根据结果做决定。没有变量（Variable）、字面量（Literal）和运算符（Operator），你只能输出固定文本，无法表达价格计算、成绩判断、库存扣减这类真实逻辑。

### 怎么用

变量是有名字的存储位置，声明时要写类型和变量名，例如 `int age = 18;`。字面量是直接写在代码里的值，例如 `18`、`3.14`、`'A'`、`"Java"`、`true`。运算符分为算术运算、比较运算、逻辑运算和赋值运算：`+ - * / %` 做数学计算，`> < == !=` 得到布尔结果，`&& || !` 组合条件。

命名上，变量和方法使用小驼峰命名（lowerCamelCase），例如 `studentAge`；类名使用大驼峰命名，例如 `StudentScoreDemo`。变量要先声明再使用，同一作用域内不能重复声明同名变量。初学阶段建议每个变量只表达一个含义，不要用 `a`、`b`、`x` 代表业务数据。

运算时要特别注意整数除法。`5 / 2` 的结果是 `2`，因为两个操作数都是整数；如果需要小数结果，要写成 `5.0 / 2` 或把其中一个变量转成 `double`。字符串和 `+` 结合时会触发拼接，例如 `"score=" + 90`。

### 试一试

```java
public class VariableOperatorDemo { // 定义变量和运算符演示类
    public static void main(String[] args) { // 定义程序入口方法
        int price = 20; // 定义单价变量
        int count = 3; // 定义数量变量
        int total = price * count; // 使用乘法计算总价
        boolean enough = total <= 100; // 使用比较运算判断预算是否足够
        System.out.println("total=" + total); // 输出总价
        System.out.println("enough=" + enough); // 输出预算判断
    } // 结束 main 方法
} // 结束 VariableOperatorDemo 类
```

预期输出：

```text
total=60
enough=true
```

### ⚠️ 常见坑

- **坑 1：用 `==` 比较字符串内容** — `==` 比较对象引用；正确做法是在学到 String 后使用 `equals`。
- **坑 2：整数除法丢小数** — 两个整数相除仍是整数；正确做法是让至少一个操作数为 `double`。
- **坑 3：变量名没有业务含义** — 后续代码难读；正确做法是使用 `price`、`count`、`total` 这类清晰命名。

### 进阶说明

自增 `++` 和自减 `--` 在单独一行使用最清楚。不要在复杂表达式里混用 `i++`、`++i`，否则很容易出现读者和作者理解不一致。

## 数据类型（Data Types）

> 💡 **为什么需要数据类型？**

不同数据需要不同存储方式：年龄是整数，价格可能是小数，是否登录是布尔值，姓名是字符串。Java 用数据类型（Data Type）提前约束变量能保存什么值，从而在编译阶段发现很多错误。

### 怎么用

Java 基本数据类型（Primitive Type）有八种：`byte`、`short`、`int`、`long` 表示整数；`float`、`double` 表示小数；`char` 表示单个字符；`boolean` 表示真假。日常业务中整数优先用 `int`，大整数用 `long`；小数优先用 `double`，金额计算后续应学习 `BigDecimal`；真假判断用 `boolean`。

引用数据类型（Reference Type）保存对象引用，例如 `String`、数组、集合和自定义类。基本类型变量直接保存值，引用类型变量保存对象位置的引用。初学阶段不用深究内存模型，但要知道 `int a = 10;` 和 `String name = "Tom";` 的行为不同。

类型转换分为自动类型转换和强制类型转换。小范围到大范围通常自动转换，例如 `int` 到 `long`；大范围到小范围需要强转，例如 `(int) 3.14`，但会丢失小数。`char` 本质上可参与数字运算，但业务代码里不要滥用。

### 试一试

```java
public class DataTypeDemo { // 定义数据类型演示类
    public static void main(String[] args) { // 定义程序入口方法
        int age = 20; // 使用 int 保存年龄
        double price = 19.9; // 使用 double 保存小数价格
        char level = 'A'; // 使用 char 保存单个等级字符
        boolean active = true; // 使用 boolean 保存状态
        System.out.println(age); // 输出年龄
        System.out.println(price); // 输出价格
        System.out.println(level); // 输出等级
        System.out.println(active); // 输出状态
    } // 结束 main 方法
} // 结束 DataTypeDemo 类
```

预期输出：

```text
20
19.9
A
true
```

### ⚠️ 常见坑

- **坑 1：金额直接用 `double` 做精确计算** — 二进制小数会有精度误差；正确做法是业务金额使用 `BigDecimal`。
- **坑 2：`long` 字面量忘记加 `L`** — 超出 `int` 范围会编译失败；正确做法是写 `3000000000L`。
- **坑 3：把 `char` 当字符串** — `char` 只能保存一个字符；正确做法是多字符文本使用 `String`。

### 进阶说明

基本类型有对应包装类（Wrapper Class），例如 `int` 对应 `Integer`。集合不能直接存基本类型，后续学习泛型和集合时会接触自动装箱（Autoboxing）。

## 流程控制：条件分支（Conditional Statements）

> 💡 **为什么需要条件分支？**

程序不能只从上到下执行固定步骤，真实业务会根据条件选择不同路径。比如登录成功进入首页，失败提示错误；成绩达到 60 分算及格，否则需要补考。

### 怎么用

Java 常用条件分支包括 `if`、`if-else`、`else if` 和 `switch`。当条件是范围判断时，优先使用 `if`，例如分数区间、价格区间；当条件是有限个明确值时，可以使用 `switch`，例如星期、状态码、菜单选项。

`if` 后面的条件必须是 `boolean`，不能像某些语言一样用 `1` 表示真。多个条件组合时使用 `&&` 表示并且，使用 `||` 表示或者。为了可读性，复杂条件可以拆成有含义的布尔变量，例如 `boolean pass = score >= 60;`。

`switch` 在旧语法中要注意 `break`，否则会继续执行后面的 case。新版本 Java 增强了 switch 表达式，但基础阶段先掌握传统写法，因为很多老项目仍然存在。

### 试一试

```java
public class ConditionDemo { // 定义条件分支演示类
    public static void main(String[] args) { // 定义程序入口方法
        int score = 85; // 定义考试分数
        if (score >= 90) { // 判断是否达到优秀
            System.out.println("excellent"); // 输出优秀
        } else if (score >= 60) { // 判断是否达到及格
            System.out.println("pass"); // 输出及格
        } else { // 处理不及格情况
            System.out.println("fail"); // 输出不及格
        } // 结束条件分支
    } // 结束 main 方法
} // 结束 ConditionDemo 类
```

预期输出：

```text
pass
```

### ⚠️ 常见坑

- **坑 1：把 `=` 写成 `==` 或反过来** — `=` 是赋值，`==` 是比较；正确做法是在条件中使用比较表达式。
- **坑 2：多个区间顺序写错** — 先判断 `score >= 60` 会吞掉优秀分支；正确做法是从更严格条件开始。
- **坑 3：`switch` 忘记 `break`** — 会发生穿透；正确做法是每个分支结束时写 `break`，除非明确需要穿透。

### 进阶说明

条件表达式（三元运算符）`condition ? a : b` 适合非常短的二选一赋值，不适合承载复杂业务逻辑。复杂逻辑应使用 `if-else` 保持可读。

## 流程控制：循环（Loops）

> 💡 **为什么需要循环？**

当你要处理 100 个订单、打印 10 行数据、遍历数组元素时，不可能手写 100 次相同代码。循环（Loop）让一段逻辑按条件重复执行，是数组、集合和算法的基础。

### 怎么用

Java 常用循环有 `for`、`while`、`do-while` 和增强 `for`。次数明确时优先用 `for`，例如从 1 加到 100；次数不确定但由条件控制时用 `while`，例如一直读取输入直到用户退出；至少执行一次时用 `do-while`。遍历数组或集合时可以用增强 `for`，语法更简洁。

循环通常包含三件事：初始化、继续条件和更新步骤。以 `for (int i = 0; i < 5; i++)` 为例，`i = 0` 是起点，`i < 5` 决定是否继续，`i++` 每轮结束后更新。循环里可以使用 `break` 提前结束，也可以用 `continue` 跳过本轮剩余代码。

判断选型时，如果你需要索引位置，使用普通 `for`；如果只需要元素值，使用增强 `for`；如果循环依赖外部状态变化，使用 `while`。不要为了炫技嵌套过多循环，先保证边界清楚。

### 试一试

```java
public class LoopDemo { // 定义循环演示类
    public static void main(String[] args) { // 定义程序入口方法
        int sum = 0; // 定义累加结果
        for (int i = 1; i <= 5; i++) { // 从 1 循环到 5
            sum = sum + i; // 把当前数字累加到 sum
        } // 结束 for 循环
        System.out.println(sum); // 输出累加结果
    } // 结束 main 方法
} // 结束 LoopDemo 类
```

预期输出：

```text
15
```

### ⚠️ 常见坑

- **坑 1：边界条件差一位** — `i <= length` 常导致数组越界；正确做法是数组索引使用 `i < length`。
- **坑 2：忘记更新循环变量** — `while` 容易变成死循环；正确做法是确保循环条件最终会变成 false。
- **坑 3：滥用 `break` 和 `continue`** — 逻辑跳转太多会难读；正确做法是只在明确提前结束或跳过时使用。

### 进阶说明

嵌套循环常用于二维数组、乘法表和简单矩阵处理。分析嵌套循环时先看外层执行几次，再看内层每次执行几次。

## 数组（Array）

> 💡 **为什么需要数组？**

当你要保存一组同类型数据，例如一班学生成绩、七天温度、多个商品价格，单独声明很多变量会很难管理。数组（Array）把固定长度的同类型数据按顺序放在一起，并通过索引访问。

### 怎么用

数组声明方式常见为 `int[] scores = new int[3];`，表示创建长度为 3 的整数数组。索引（Index）从 0 开始，所以长度为 3 的数组有效索引是 0、1、2。也可以使用静态初始化：`int[] scores = {90, 80, 70};`。

访问数组元素使用 `数组名[索引]`，数组长度使用 `数组名.length`。遍历数组时最常见写法是 `for (int i = 0; i < scores.length; i++)`，这样不容易写死长度。如果只读取每个元素，不需要修改或索引，可以使用增强 `for`：`for (int score : scores)`。

数组长度创建后不能改变，这一点和后续集合类不同。如果需要动态增删元素，应该学习 `ArrayList`。数组适合长度明确、类型统一、追求简单和性能的场景；集合适合长度变化和业务操作更丰富的场景。

### 试一试

```java
public class ArrayDemo { // 定义数组演示类
    public static void main(String[] args) { // 定义程序入口方法
        int[] scores = {90, 80, 70}; // 创建并初始化成绩数组
        int sum = 0; // 定义总分变量
        for (int i = 0; i < scores.length; i++) { // 使用索引遍历数组
            sum = sum + scores[i]; // 累加当前索引对应的成绩
        } // 结束 for 循环
        System.out.println("sum=" + sum); // 输出总分
        System.out.println("count=" + scores.length); // 输出数组长度
    } // 结束 main 方法
} // 结束 ArrayDemo 类
```

预期输出：

```text
sum=240
count=3
```

### ⚠️ 常见坑

- **坑 1：访问 `scores[scores.length]`** — 最大索引是 `length - 1`；正确做法是循环条件写 `i < scores.length`。
- **坑 2：以为数组能自动扩容** — Java 数组长度固定；正确做法是长度变化时使用集合或创建新数组。
- **坑 3：打印数组直接得到地址样式文本** — `System.out.println(scores)` 不会打印元素；正确做法是循环打印或使用 `Arrays.toString`。

### 进阶说明

数组是引用类型，作为方法参数传递时，方法内部可以修改数组元素。后续学习方法和对象时，要特别注意“引用指向同一个数组”的影响。

## 多维数组（补充说明：标准 Java 入门大纲通常在数组后补充）

> 💡 **为什么需要多维数组？**

表格、棋盘、座位图、矩阵这类数据不是一条直线，而是行列结构。多维数组（Multidimensional Array）可以用“数组里的数组”表达这些二维数据。

### 怎么用

二维数组声明方式为 `int[][] matrix = new int[2][3];`，表示 2 行 3 列。访问时使用两个索引：`matrix[行索引][列索引]`。静态初始化可以写成 `int[][] matrix = {{1, 2, 3}, {4, 5, 6}};`。

遍历二维数组通常使用嵌套循环。外层循环遍历行，内层循环遍历列。每一行本身也是一个数组，所以列数可以用 `matrix[row].length` 获取，不要所有地方都写死固定列数。

Java 的二维数组不要求每一行长度相同，这叫不规则数组（Jagged Array）。入门阶段先使用规则矩阵，理解后再处理不规则结构。

### 试一试

```java
public class TwoDimensionalArrayDemo { // 定义二维数组演示类
    public static void main(String[] args) { // 定义程序入口方法
        int[][] matrix = {{1, 2}, {3, 4}}; // 创建 2 行 2 列的二维数组
        int total = 0; // 定义总和变量
        for (int row = 0; row < matrix.length; row++) { // 遍历每一行
            for (int col = 0; col < matrix[row].length; col++) { // 遍历当前行的每一列
                total = total + matrix[row][col]; // 累加当前元素
            } // 结束内层循环
        } // 结束外层循环
        System.out.println(total); // 输出二维数组元素总和
    } // 结束 main 方法
} // 结束 TwoDimensionalArrayDemo 类
```

预期输出：

```text
10
```

### ⚠️ 常见坑

- **坑 1：把二维数组想成真正的表格对象** — Java 二维数组本质是数组的数组；正确做法是分别理解行数组和列元素。
- **坑 2：内层循环使用 `matrix.length`** — 行数不等于列数；正确做法是使用 `matrix[row].length`。
- **坑 3：复杂业务滥用多维数组** — 可读性会变差；正确做法是有明确字段含义时改用对象集合。

### 进阶说明

算法题里多维数组很常见，业务系统里更常见的是对象列表。学习路线后续进入集合和面向对象后，应优先用对象表达有业务含义的数据。

## 控制台输入 Scanner（补充说明：标准入门练习常用输入方式）

> 💡 **为什么需要 Scanner？**

只写固定值的程序无法练习“用户输入不同，程序输出不同”的逻辑。Scanner（Scanner）能从控制台读取文本、数字和整行内容，适合做基础语法、分支和循环练习。

### 怎么用

使用 Scanner 需要导入 `java.util.Scanner`，再用 `new Scanner(System.in)` 创建对象。常用方法包括 `nextInt()` 读取整数，`nextDouble()` 读取小数，`next()` 读取一个以空白分隔的词，`nextLine()` 读取整行。读完后可以调用 `close()` 关闭资源，但关闭 `System.in` 后本程序后续不能再从控制台读取。

初学时最容易混淆 `next()` 和 `nextLine()`：前者遇到空格就结束，后者读取整行。另一个常见问题是先 `nextInt()` 再 `nextLine()` 时，换行符会被后者读走，导致看起来“跳过输入”。解决方式是读取数字后额外调用一次 `nextLine()` 消耗换行，或统一用 `nextLine()` 读取后手动转换。

Scanner 适合学习和简单工具，不适合高性能输入。算法竞赛或大文件读取会使用 `BufferedReader`，但基础阶段先把 Scanner 用清楚。

### 试一试

```java
import java.util.Scanner; // 导入 Scanner 类

public class ScannerDemo { // 定义控制台输入演示类
    public static void main(String[] args) { // 定义程序入口方法
        String input = "18 Tom"; // 准备用来模拟控制台输入的文本
        Scanner scanner = new Scanner(input); // 创建从字符串读取的 Scanner
        int age = scanner.nextInt(); // 读取整数年龄
        String name = scanner.next(); // 读取姓名单词
        System.out.println(name + ":" + age); // 输出读取结果
        scanner.close(); // 关闭 Scanner
    } // 结束 main 方法
} // 结束 ScannerDemo 类
```

预期输出：

```text
Tom:18
```

### ⚠️ 常见坑

- **坑 1：`nextInt` 后直接 `nextLine`** — 换行符残留会被读取；正确做法是额外消费换行或统一按行读取。
- **坑 2：输入类型不匹配** — 输入字母却调用 `nextInt` 会异常；正确做法是先校验或提示用户输入格式。
- **坑 3：把 Scanner 当生产级高性能读取器** — 大量数据会慢；正确做法是性能敏感时改用缓冲输入。

### 进阶说明

真实后端服务通常不直接使用控制台输入，而是从 HTTP 请求、消息队列或数据库读取数据。Scanner 的价值主要是帮助初学者练习基础控制逻辑。

## 作用域与代码块（Scope and Block）

> 💡 **为什么需要作用域？**

变量不是声明后在任何地方都能用。作用域（Scope）决定变量在哪一段代码里有效，理解它可以避免“找不到变量”“变量重复定义”和循环外访问临时变量等错误。

### 怎么用

Java 用大括号 `{}` 形成代码块（Block）。在代码块内部声明的变量，只能在该代码块及其内部子块中使用。方法参数的作用域是整个方法体，for 循环初始化部分声明的变量通常只在循环内有效。

变量作用域越小越好，因为可见范围小，误用概率低。例如循环计数器 `i` 就应该声明在 `for` 里，而不是声明成类字段。不同作用域可以有同名变量，但过度使用同名会让代码难读，初学阶段尽量避免。

作用域也影响对象生命周期的可达性。变量超出作用域后，你不能再通过该变量访问对象；如果没有其他引用指向对象，它就可能被垃圾回收。

### 试一试

```java
public class ScopeDemo { // 定义作用域演示类
    public static void main(String[] args) { // 定义程序入口方法
        int outer = 10; // 定义外层变量
        if (outer > 0) { // 创建 if 代码块
            int inner = 5; // 定义内层变量
            System.out.println(outer + inner); // 在内层同时访问两个变量
        } // 结束 if 代码块
        System.out.println(outer); // 在外层访问外层变量
    } // 结束 main 方法
} // 结束 ScopeDemo 类
```

预期输出：

```text
15
10
```

### ⚠️ 常见坑

- **坑 1：在代码块外访问内部变量** — 变量已经超出作用域；正确做法是把变量声明在需要使用的共同外层。
- **坑 2：把临时变量声明得太靠外** — 后续代码可能误用；正确做法是尽量缩小作用域。
- **坑 3：同名变量过多** — 阅读者难以判断用的是哪个；正确做法是使用清晰命名并避免遮蔽。

### 进阶说明

后续学习成员变量、局部变量、静态变量时，作用域和生命周期会同时出现。先掌握代码块作用域，能减少很多面向对象阶段的困惑。

## Arrays 工具类（补充说明：数组学习的常用标准库）

> 💡 **为什么需要 Arrays 工具类？**

数组本身只提供长度和索引访问，打印、排序、查找、复制等操作如果全部手写会重复且容易错。`Arrays` 是 Java 标准库提供的数组工具类，能让基础数组操作更可靠。

### 怎么用

`Arrays.toString(array)` 可以把一维数组转成可读文本，适合调试输出。`Arrays.sort(array)` 可以对数组排序，基本类型按自然顺序排序。`Arrays.copyOf(array, newLength)` 可以复制并改变长度。`Arrays.equals(a, b)` 可以比较两个数组内容是否相同。

需要注意，`Arrays.sort` 会直接修改原数组，而不是返回新数组；`Arrays.toString` 只适合一维数组，二维数组应使用 `Arrays.deepToString`。如果数组保存的是对象，排序需要对象可比较或传入比较器，这部分会在集合和泛型后更容易理解。

数组工具类和集合工具类 `Collections` 不同，前者处理数组，后者处理集合。选错工具类会导致方法找不到。

### 试一试

```java
import java.util.Arrays; // 导入 Arrays 工具类

public class ArraysDemo { // 定义 Arrays 演示类
    public static void main(String[] args) { // 定义程序入口方法
        int[] numbers = {3, 1, 2}; // 创建整数数组
        Arrays.sort(numbers); // 对数组进行升序排序
        System.out.println(Arrays.toString(numbers)); // 输出排序后的数组内容
    } // 结束 main 方法
} // 结束 ArraysDemo 类
```

预期输出：

```text
[1, 2, 3]
```

### ⚠️ 常见坑

- **坑 1：以为 `sort` 返回新数组** — 它会原地修改数组；正确做法是需要保留原数组时先复制。
- **坑 2：直接打印数组变量** — 输出不是元素列表；正确做法是使用 `Arrays.toString`。
- **坑 3：二维数组使用 `toString`** — 只能看到内层数组地址；正确做法是使用 `Arrays.deepToString`。

### 进阶说明

`Arrays.asList` 可以把数组转成固定大小列表，但这个列表不能增删元素。后续学习集合时要特别注意它和 `new ArrayList<>(...)` 的区别。

## ✅ 你已经学会了什么

- [ ] 我能声明变量，并区分变量、字面量和运算符。
- [ ] 我能使用算术、比较、逻辑和赋值运算表达基础计算。
- [ ] 我理解 Java 基本数据类型和引用数据类型的区别。
- [ ] 我能选择 `int`、`long`、`double`、`boolean`、`char` 等常见类型。
- [ ] 我知道整数除法、金额精度和类型转换的常见坑。
- [ ] 我能使用 `if`、`else if`、`else` 编写条件分支。
- [ ] 我能判断何时使用 `switch`，并知道传统 `switch` 要注意 `break`。
- [ ] 我能使用 `for`、`while`、增强 `for` 编写循环。
- [ ] 我能用 `break` 和 `continue` 处理提前结束或跳过本轮。
- [ ] 我能创建、访问、遍历一维数组，并避免数组越界。
- [ ] 我理解数组长度固定，知道何时应改用集合。
- [ ] 我能用二维数组表达简单行列数据，并用嵌套循环遍历。
- [ ] 我能使用 Scanner 读取基础输入，并知道 `nextInt` 与 `nextLine` 的常见冲突。
- [ ] 我能解释局部变量的作用域，并让变量声明尽量靠近使用位置。
- [ ] 我能使用 `Arrays` 工具类打印、排序和复制数组。

## 📚 延伸阅读

- 想深入了解：搜索 "Oracle Java tutorial language basics"
- 想深入了解：搜索 "Dev.java Java language basics"
- 相关知识点：Java 面向对象基础（见 `03_Java面向对象基础.md`）
- 相关知识点：Java 集合、泛型与注解（见 `05_Java集合、泛型与注解.md`）
