# Java 面向对象基础（Java Object-Oriented Programming Basics）

> 📌 **适用版本**：推荐 JDK 17/21/25；本文使用 Java 8 兼容语法，便于和主流入门课程保持一致。
> 🎯 **学习优先级**：必学：方法、封装、继承和多态是理解 Java 类库、框架和设计模式的入口。
> 📖 **前置要求**：建议先看 `02_Java基础语法、流程控制与数组.md`，能熟练使用变量、分支、循环和数组。

---

## 类、对象与构造方法（补充说明：标准 OOP 入门大纲的必要前置）

> 💡 **为什么需要类、对象与构造方法？**

基础语法只能处理零散变量，真实业务需要把“学生的姓名、年龄、行为”组织成一个整体。类（Class）定义模板，对象（Object）是按模板创建出的具体实例，构造方法（Constructor）负责创建对象时初始化关键数据。

### 怎么用

类里可以包含字段（Field）和方法（Method）。字段描述对象有什么数据，方法描述对象能做什么。使用 `new 类名(...)` 创建对象，创建时会调用构造方法。如果你没有写任何构造方法，Java 会提供一个无参构造方法；一旦你写了有参构造方法，默认无参构造就不会自动提供。

类名使用大驼峰，例如 `Student`；对象变量名使用小驼峰，例如 `student`。初学阶段可以把一个演示程序写在一个文件里，但实际项目中通常一个公开类一个文件。字段不要随便公开，后面封装会说明为什么。

构造方法没有返回值类型，名字必须和类名完全一致。它适合放“对象出生时必须具备”的数据，例如学生姓名、账户编号、订单编号。普通业务动作不要写进构造方法，否则对象创建会带来隐藏副作用。

### 试一试

```java
public class ClassObjectDemo { // 定义演示类
    public static void main(String[] args) { // 定义程序入口方法
        Student student = new Student("Tom", 18); // 创建 Student 对象并初始化字段
        student.printInfo(); // 调用对象方法输出信息
    } // 结束 main 方法
} // 结束 ClassObjectDemo 类

class Student { // 定义学生类
    String name; // 定义姓名字段
    int age; // 定义年龄字段

    Student(String name, int age) { // 定义有参构造方法
        this.name = name; // 把参数 name 赋值给当前对象字段
        this.age = age; // 把参数 age 赋值给当前对象字段
    } // 结束构造方法

    void printInfo() { // 定义输出信息的方法
        System.out.println(name + ":" + age); // 输出学生姓名和年龄
    } // 结束 printInfo 方法
} // 结束 Student 类
```

预期输出：

```text
Tom:18
```

### ⚠️ 常见坑

- **坑 1：把类和对象混为一谈** — 类是模板，对象是具体实例；正确做法是用 `new` 创建对象后再访问实例数据。
- **坑 2：构造方法写返回值类型** — 写成 `void Student()` 就变成普通方法；正确做法是构造方法不写返回值。
- **坑 3：字段全部公开** — 外部代码可以随意改坏对象状态；正确做法是配合封装控制访问。

### 进阶说明

`this` 表示当前对象，常用于区分字段和同名参数。后续学习链式调用、构造方法重载和内部类时也会频繁遇到它。

## 方法（Method）

> 💡 **为什么需要方法？**

如果一段计算或业务动作要重复使用，把它复制多次会难维护。方法（Method）把一段逻辑命名并封装起来，让代码能复用、能测试、能分层表达意图。

### 怎么用

方法由返回值类型、方法名、参数列表和方法体组成。没有返回值时写 `void`；需要返回结果时使用 `return`。参数是调用者传进来的数据，返回值是方法处理后的结果。方法名应使用动词或动宾短语，例如 `calculateTotal`、`printName`。

设计方法时先问三个问题：这个方法负责什么动作，需要哪些输入，是否需要输出结果。方法不要太长，也不要同时做太多事。例如“计算总价”和“打印总价”可以分成两个方法，这样计算逻辑更容易复用。

静态方法（Static Method）属于类，可以直接用类名调用；实例方法属于对象，需要先创建对象。入门示例常用 `static` 是为了方便从 `main` 调用，但面向对象设计中，大量业务行为通常放在对象实例方法里。

### 试一试

```java
public class MethodDemo { // 定义方法演示类
    public static void main(String[] args) { // 定义程序入口方法
        int total = calculateTotal(20, 3); // 调用方法计算总价
        System.out.println(total); // 输出计算结果
    } // 结束 main 方法

    static int calculateTotal(int price, int count) { // 定义计算总价的静态方法
        int result = price * count; // 使用单价乘数量得到结果
        return result; // 返回计算结果
    } // 结束 calculateTotal 方法
} // 结束 MethodDemo 类
```

预期输出：

```text
60
```

### ⚠️ 常见坑

- **坑 1：方法只靠注释表达含义** — 名字不清晰会让调用者困惑；正确做法是用准确的方法名表达动作。
- **坑 2：忘记返回值** — 非 `void` 方法必须在所有路径返回结果；正确做法是检查每个分支都有 `return`。
- **坑 3：方法参数过多** — 调用容易写错顺序；正确做法是把相关数据封装成对象。

### 进阶说明

方法参数传递是值传递（Pass by Value）。基本类型传的是值的副本，引用类型传的是引用的副本；方法内部能修改对象内容，但不能让调用者变量改指向另一个对象。

## 重载（Overloading）

> 💡 **为什么需要重载？**

同一个动作可能支持不同输入，例如打印整数、打印字符串，计算两个数或三个数的和。重载（Overloading）允许同一个类中多个方法使用相同方法名，但参数列表不同，从而让 API 更自然。

### 怎么用

方法重载只看参数列表：参数个数不同、参数类型不同、参数顺序不同都可以构成重载。返回值类型不同不能单独构成重载，因为调用时编译器无法只靠返回值判断要调用哪个方法。

重载适合表达“同一语义的多种输入形式”。例如 `sum(int a, int b)` 和 `sum(int a, int b, int c)` 都是求和；如果两个方法行为含义不同，就不应该强行使用同名。Java 标准库里 `System.out.println` 就有很多重载版本，能打印不同类型。

设计重载时要避免让调用者产生歧义。比如同时有 `method(int, double)` 和 `method(double, int)`，传入两个整数时可能需要类型提升判断，读起来不直观。初学阶段保持参数差异清楚即可。

### 试一试

```java
public class OverloadDemo { // 定义重载演示类
    public static void main(String[] args) { // 定义程序入口方法
        System.out.println(sum(2, 3)); // 调用两个参数的 sum 方法
        System.out.println(sum(2, 3, 4)); // 调用三个参数的 sum 方法
    } // 结束 main 方法

    static int sum(int a, int b) { // 定义两个整数求和方法
        return a + b; // 返回两个数的和
    } // 结束两个参数的 sum 方法

    static int sum(int a, int b, int c) { // 定义三个整数求和方法
        return a + b + c; // 返回三个数的和
    } // 结束三个参数的 sum 方法
} // 结束 OverloadDemo 类
```

预期输出：

```text
5
9
```

### ⚠️ 常见坑

- **坑 1：以为返回值不同就是重载** — 编译器不按返回值选择方法；正确做法是改变参数列表。
- **坑 2：重载方法语义不一致** — 同名方法做完全不同的事会误导调用者；正确做法是同名只表达同一类动作。
- **坑 3：参数类型设计太接近** — 自动类型转换可能让调用不直观；正确做法是减少容易混淆的重载组合。

### 进阶说明

重载发生在编译期，编译器根据变量的声明类型和参数列表决定调用哪个方法。它和后面多态中的重写（Override）不同，重写发生在父子类之间。

## 封装（Encapsulation）

> 💡 **为什么需要封装？**

如果对象字段可以被任何地方随意修改，就很容易出现年龄为负数、库存为负数、订单状态乱跳等问题。封装（Encapsulation）把数据保护起来，只通过受控方法暴露操作入口。

### 怎么用

封装的基本做法是：字段使用 `private` 修饰，外部不能直接访问；提供公开方法读取或修改字段，例如 getter 和 setter；在 setter 或业务方法里加入校验逻辑。这样对象能维护自己的合法状态。

访问修饰符（Access Modifier）常见有 `private`、默认、`protected`、`public`。入门阶段先掌握 `private` 和 `public`：字段尽量 `private`，需要给外部使用的方法才 `public`。不要机械给所有字段生成 setter，如果某个字段创建后不应随意修改，就只提供 getter 或通过业务方法修改。

封装不是为了“多写代码”，而是为了控制变化。比如账户余额不能直接 `setBalance(-100)`，而应该通过 `deposit` 和 `withdraw` 方法修改，并在方法里检查金额是否合法。

### 试一试

```java
public class EncapsulationDemo { // 定义封装演示类
    public static void main(String[] args) { // 定义程序入口方法
        Account account = new Account(); // 创建账户对象
        account.deposit(100); // 调用存款方法修改余额
        System.out.println(account.getBalance()); // 通过 getter 读取余额
    } // 结束 main 方法
} // 结束 EncapsulationDemo 类

class Account { // 定义账户类
    private int balance; // 使用 private 保护余额字段

    public void deposit(int amount) { // 定义公开存款方法
        if (amount > 0) { // 判断存款金额是否合法
            balance = balance + amount; // 合法时增加余额
        } // 结束条件判断
    } // 结束 deposit 方法

    public int getBalance() { // 定义公开读取余额方法
        return balance; // 返回当前余额
    } // 结束 getBalance 方法
} // 结束 Account 类
```

预期输出：

```text
100
```

### ⚠️ 常见坑

- **坑 1：所有字段都 `public`** — 外部可以绕过校验；正确做法是字段私有化，通过方法控制访问。
- **坑 2：无脑生成所有 setter** — 对象状态仍然可能被随意修改；正确做法是只暴露业务需要的修改入口。
- **坑 3：把封装理解成隐藏所有东西** — 对象仍需提供必要能力；正确做法是隐藏数据细节，公开稳定行为。

### 进阶说明

JavaBean 规范常要求私有字段和 getter/setter，很多框架会依赖这种命名约定。但领域对象不一定要给每个字段开放 setter，应根据业务不变量设计。

## 继承（Inheritance）

> 💡 **为什么需要继承？**

多个类可能有共同属性和行为，例如猫和狗都有名字，都能吃东西。继承（Inheritance）把公共部分放到父类（Superclass），子类（Subclass）复用并扩展，减少重复代码。

### 怎么用

Java 使用 `extends` 表示继承。子类会继承父类的可访问字段和方法，可以新增自己的字段和方法，也可以重写父类方法。Java 只支持类的单继承，一个类只能直接继承一个父类；如果需要表达多种能力，后续应使用接口。

继承适合“is-a”关系，例如 `Dog` 是一种 `Animal`。如果只是“has-a”关系，例如汽车有发动机，就应该使用组合（Composition），把发动机作为字段放进汽车类，而不是让汽车继承发动机。实际开发中组合常常比继承更灵活。

父类构造方法不会被子类继承，但创建子类对象时一定会先调用父类构造方法。若父类没有无参构造，子类构造方法必须显式使用 `super(...)` 调用父类构造。

### 试一试

```java
public class InheritanceDemo { // 定义继承演示类
    public static void main(String[] args) { // 定义程序入口方法
        Dog dog = new Dog("Lucky"); // 创建 Dog 子类对象
        dog.eat(); // 调用从父类继承的方法
        dog.bark(); // 调用子类自己的方法
    } // 结束 main 方法
} // 结束 InheritanceDemo 类

class Animal { // 定义父类 Animal
    String name; // 定义动物名称字段

    Animal(String name) { // 定义父类构造方法
        this.name = name; // 初始化名称字段
    } // 结束父类构造方法

    void eat() { // 定义父类通用方法
        System.out.println(name + " eats"); // 输出吃东西行为
    } // 结束 eat 方法
} // 结束 Animal 类

class Dog extends Animal { // 定义 Dog 子类继承 Animal
    Dog(String name) { // 定义子类构造方法
        super(name); // 调用父类构造方法初始化名称
    } // 结束子类构造方法

    void bark() { // 定义狗叫方法
        System.out.println(name + " barks"); // 输出狗叫行为
    } // 结束 bark 方法
} // 结束 Dog 类
```

预期输出：

```text
Lucky eats
Lucky barks
```

### ⚠️ 常见坑

- **坑 1：为了复用代码滥用继承** — 关系不符合 `is-a` 会导致模型混乱；正确做法是优先判断能否用组合。
- **坑 2：以为 Java 支持多继承类** — Java 类只能单继承；正确做法是多能力场景使用接口。
- **坑 3：忽略父类构造方法** — 子类创建必须先初始化父类部分；正确做法是在需要时显式调用 `super(...)`。

### 进阶说明

`protected` 允许子类访问父类成员，但不要把大量字段设为 `protected`。更稳妥的方式是父类提供受控方法，让子类通过方法扩展行为。

## 多态（Polymorphism）

> 💡 **为什么需要多态？**

同一个动作在不同对象上可能有不同表现，例如支付可以是支付宝支付、银行卡支付、余额支付。多态（Polymorphism）允许用父类或接口类型接收子类对象，调用时执行子类自己的实现，从而让代码面向抽象而不是具体类。

### 怎么用

多态的基本条件是：有继承或接口关系，子类重写父类方法，父类引用指向子类对象。调用被重写的方法时，运行期根据真实对象类型决定执行哪个版本。这样新增子类时，调用方可以少改甚至不改。

重写（Override）发生在父子类之间，方法名、参数列表和返回类型规则要匹配。建议加上 `@Override` 注解，让编译器帮你检查是否真的重写成功。父类引用只能直接访问父类声明过的成员；如果要访问子类特有方法，需要强制类型转换，但应谨慎使用。

多态和重载不同：重载是同类中同名不同参，编译期决定；多态通常依赖重写，运行期决定。实际开发里，接口加多态是扩展系统的核心方式。

### 试一试

```java
public class PolymorphismDemo { // 定义多态演示类
    public static void main(String[] args) { // 定义程序入口方法
        AnimalBase animal = new Cat(); // 使用父类引用指向子类对象
        animal.speak(); // 调用方法时执行 Cat 的重写版本
    } // 结束 main 方法
} // 结束 PolymorphismDemo 类

class AnimalBase { // 定义父类
    void speak() { // 定义父类方法
        System.out.println("animal speaks"); // 输出通用声音
    } // 结束 speak 方法
} // 结束 AnimalBase 类

class Cat extends AnimalBase { // 定义 Cat 子类
    @Override // 标注重写父类方法
    void speak() { // 重写 speak 方法
        System.out.println("cat meows"); // 输出猫叫声
    } // 结束 speak 方法
} // 结束 Cat 类
```

预期输出：

```text
cat meows
```

### ⚠️ 常见坑

- **坑 1：把重载当成多态核心** — 重载不依赖父子类；正确做法是区分编译期重载和运行期重写。
- **坑 2：忘记 `@Override`** — 方法签名写错会变成新方法；正确做法是重写时总是加 `@Override`。
- **坑 3：到处强转子类** — 会破坏面向抽象的好处并可能抛异常；正确做法是把公共行为放到父类或接口中。

### 进阶说明

多态常和抽象类、接口、工厂方法一起使用。理解多态后，后续看集合、Spring IOC、设计模式会轻松很多。

## 访问修饰符与包可见性（补充说明：封装和继承的细化规则）

> 💡 **为什么需要访问修饰符？**

封装不是只有 `private` 和 `public` 两种选择。访问修饰符（Access Modifier）决定类、字段、方法能被哪些代码访问，关系到模块边界、继承扩展和团队协作。

### 怎么用

Java 常见访问级别从小到大是：`private` 仅当前类可见；默认访问级别（Package-Private）仅同包可见；`protected` 同包可见且子类可见；`public` 对外公开。类的顶层声明只能使用 `public` 或默认访问级别，不能直接写 `private`。

设计时先默认收紧访问范围，需要对外稳定调用时才放开。字段通常 `private`，构造方法可以根据创建规则选择公开或私有，工具方法如果只服务当前类就保持 `private`。继承时不要为了子类方便就把字段改成 `protected`，更推荐提供受控方法。

包可见性很适合模块内部协作。例如同一个包里的多个实现类可以互相使用内部方法，但包外只能看到公开接口。后续学习框架源码时，很多类不是 public，就是为了限制外部依赖。

### 试一试

```java
public class AccessModifierDemo { // 定义访问修饰符演示类
    public static void main(String[] args) { // 定义程序入口方法
        AccessAccount account = new AccessAccount(); // 创建账户对象
        account.deposit(50); // 调用公开方法存款
        System.out.println(account.getBalance()); // 调用公开方法读取余额
    } // 结束 main 方法
} // 结束 AccessModifierDemo 类

class AccessAccount { // 定义包可见账户类
    private int balance; // 定义私有余额字段

    public void deposit(int amount) { // 定义公开存款方法
        balance = balance + amount; // 在类内部修改私有字段
    } // 结束 deposit 方法

    public int getBalance() { // 定义公开查询方法
        return balance; // 返回余额
    } // 结束 getBalance 方法
} // 结束 AccessAccount 类
```

预期输出：

```text
50
```

### ⚠️ 常见坑

- **坑 1：所有类和方法都 public** — 外部代码会依赖内部细节；正确做法是只公开稳定 API。
- **坑 2：误解 protected 是“只给子类”** — 同包类也能访问；正确做法是记住 protected 包含同包可见性。
- **坑 3：为了测试放开字段权限** — 会破坏封装；正确做法是通过行为测试或必要访问方法验证。

### 进阶说明

模块化系统和框架设计会进一步限制可见性。入门阶段只要养成“能 private 就 private，需要公开再 public”的习惯，就已经能避免很多设计问题。

## static 静态成员（补充说明：理解 main 方法和工具类必需）

> 💡 **为什么需要 static？**

你已经写过 `public static void main`，但如果不理解 static，会分不清哪些成员属于类，哪些属于对象。静态成员（Static Member）适合表达全类共享的数据或无需对象状态的方法。

### 怎么用

用 `static` 修饰的字段属于类本身，所有对象共享同一份；静态方法也属于类，可以通过类名调用。普通实例字段属于每个对象，各对象互不影响。工具类方法常设计成静态方法，例如 `Math.max`，因为它不依赖某个对象状态。

静态方法不能直接访问实例字段，因为调用静态方法时可能还没有任何对象。如果确实需要对象数据，要先创建对象，再通过对象调用实例方法。不要把业务对象的所有方法都做成 static，否则对象状态和多态都会失去意义。

静态变量要谨慎使用，因为它是全局共享状态。计数器、常量可以静态化；用户登录状态、订单临时数据不应放静态变量，否则多用户场景会互相影响。

### 试一试

```java
public class StaticDemo { // 定义 static 演示类
    public static void main(String[] args) { // 定义程序入口方法
        Counter first = new Counter(); // 创建第一个计数器对象
        Counter second = new Counter(); // 创建第二个计数器对象
        System.out.println(Counter.createdCount); // 通过类名访问静态字段
    } // 结束 main 方法
} // 结束 StaticDemo 类

class Counter { // 定义计数器类
    static int createdCount = 0; // 定义所有对象共享的创建数量

    Counter() { // 定义构造方法
        createdCount++; // 每创建一个对象就增加共享计数
    } // 结束构造方法
} // 结束 Counter 类
```

预期输出：

```text
2
```

### ⚠️ 常见坑

- **坑 1：在 static 方法里直接访问实例字段** — 没有对象就没有实例字段；正确做法是创建对象或改为实例方法。
- **坑 2：滥用静态变量保存业务状态** — 多处共享会互相污染；正确做法是只保存常量或明确共享的数据。
- **坑 3：用对象访问静态成员** — 语法允许但含义不清；正确做法是使用类名访问静态成员。

### 进阶说明

静态代码块会在类加载时执行，常用于初始化静态资源。初学阶段不必频繁使用，但看源码时要知道它比对象构造更早发生。

## final 关键字（补充说明：不可变设计和继承边界的基础）

> 💡 **为什么需要 final？**

有些值创建后不应改变，有些方法不允许子类改写，有些类不希望被继承。`final` 用来表达“不能再改变”的边界，能让代码意图更明确。

### 怎么用

`final` 修饰变量表示变量只能赋值一次。对于基本类型，值不能再变；对于引用类型，引用不能再指向别的对象，但对象内部内容可能仍可变。`final` 修饰方法表示子类不能重写，修饰类表示不能被继承，例如 `String` 就是 final 类。

常量通常写成 `public static final`，变量名使用全大写加下划线，例如 `MAX_SIZE`。方法参数也可以用 final 修饰，表示方法内部不应重新给参数赋值。现代 Java 代码不一定强制给所有局部变量加 final，但关键常量和不应变化的引用值得使用。

final 和不可变对象不是同一回事。`final List<String> list` 不能换成另一个列表，但仍可 `list.add(...)`。真正不可变需要对象自身不提供修改方法，或使用不可变集合。

### 试一试

```java
public class FinalDemo { // 定义 final 演示类
    public static void main(String[] args) { // 定义程序入口方法
        final int maxScore = 100; // 定义只能赋值一次的变量
        int score = 95; // 定义实际分数
        System.out.println(score <= maxScore); // 判断分数是否不超过上限
    } // 结束 main 方法
} // 结束 FinalDemo 类
```

预期输出：

```text
true
```

### ⚠️ 常见坑

- **坑 1：以为 final 引用对象内容也不能变** — final 限制引用不变；正确做法是区分引用不变和对象不可变。
- **坑 2：常量不用 static** — 每个对象都保存一份没有必要；正确做法是类级常量使用 `static final`。
- **坑 3：随意把类设为 final** — 会阻止继承扩展；正确做法是在明确不允许扩展时才使用。

### 进阶说明

final 有助于线程安全和不可变对象设计，但它只是基础条件之一。后续学习并发时，会进一步区分可见性、原子性和不可变性。

## ✅ 你已经学会了什么

- [ ] 我能区分类、对象、字段、方法和构造方法。
- [ ] 我能用 `new` 创建对象，并通过构造方法初始化必要数据。
- [ ] 我能设计有参数、有返回值和无返回值的方法。
- [ ] 我理解静态方法和实例方法的基本区别。
- [ ] 我能使用方法重载表达同一动作的不同参数形式。
- [ ] 我知道重载不能只靠返回值类型区分。
- [ ] 我能用 `private` 字段和公开方法实现封装。
- [ ] 我知道 getter/setter 不应无脑生成，业务方法也能保护对象状态。
- [ ] 我能使用 `extends` 建立合理的继承关系。
- [ ] 我理解继承适合 `is-a`，组合适合 `has-a`。
- [ ] 我能使用 `super(...)` 初始化父类部分。
- [ ] 我能解释多态的条件：继承关系、方法重写、父类引用指向子类对象。
- [ ] 我能区分重载和重写，并知道 `@Override` 的价值。
- [ ] 我能使用访问修饰符控制类、字段和方法的可见范围。
- [ ] 我能区分静态成员和实例成员，并知道 static 的适用边界。
- [ ] 我能使用 final 表达变量、方法或类不可改变的约束。

## 📚 延伸阅读

- 想深入了解：搜索 "Oracle Java tutorial classes and objects"
- 想深入了解：搜索 "Dev.java object oriented programming"
- 相关知识点：抽象类、接口、枚举、String、日期时间（见 `04_Java抽象类型与常用类.md`）
- 相关知识点：集合、泛型与注解（见 `05_Java集合、泛型与注解.md`）
