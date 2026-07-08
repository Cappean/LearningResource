# Java 集合、泛型与注解（Collections, Generics and Annotations）

> 📌 **适用版本**：推荐 JDK 17/21/25；示例使用 Java 8 兼容语法，覆盖现代 Java 项目的基础集合用法。
> 🎯 **学习优先级**：必学：集合承载业务数据，泛型保证类型安全，注解是框架配置和编译检查的入口。
> 📖 **前置要求**：建议先看 `03_Java面向对象基础.md`、`04_Java抽象类型与常用类.md`。

---

## 集合框架总览（Java Collections Framework）

> 💡 **为什么需要集合框架？**

数组长度固定，增删元素不方便，真实业务却经常需要动态保存用户列表、订单集合、商品映射关系。集合框架（Java Collections Framework）提供了 List、Set、Map、Queue 等现成结构，让你不用从零实现容器。

### 怎么用

集合主要分为两条线：`Collection` 表示一组元素，常见子接口有 `List`、`Set`、`Queue`；`Map` 表示键值对，不继承 `Collection`。`List` 有序可重复，适合列表；`Set` 不重复，适合去重；`Map` 用键查值，适合字典、索引、配置表；`Queue` 适合先进先出或任务排队。

编程时优先用接口类型声明变量，例如 `List<String> names = new ArrayList<>();`。这样后续可以把实现从 `ArrayList` 换成 `LinkedList`，调用方代码变化更小。创建集合时要写泛型类型，避免把不同类型混进同一个集合。

集合和数组的选型：长度固定、元素类型简单、性能敏感时数组合适；需要动态增删、查找、去重、键值映射时集合更合适。集合只能直接存引用类型，基本类型会通过包装类自动装箱，例如 `int` 进入 `List<Integer>`。

### 试一试

```java
import java.util.ArrayList; // 导入 ArrayList 实现类
import java.util.List; // 导入 List 接口

public class CollectionOverviewDemo { // 定义集合总览演示类
    public static void main(String[] args) { // 定义程序入口方法
        List<String> names = new ArrayList<String>(); // 使用接口声明并创建列表
        names.add("Tom"); // 添加第一个元素
        names.add("Jerry"); // 添加第二个元素
        System.out.println(names.size()); // 输出集合元素数量
        System.out.println(names.get(0)); // 输出索引 0 的元素
    } // 结束 main 方法
} // 结束 CollectionOverviewDemo 类
```

预期输出：

```text
2
Tom
```

### ⚠️ 常见坑

- **坑 1：所有场景都用 ArrayList** — 去重、键值查找、队列都有更合适结构；正确做法是按访问方式选择集合。
- **坑 2：使用原始类型集合** — `List list` 会失去类型检查；正确做法是写 `List<String>`。
- **坑 3：混淆 Collection 和 Map** — Map 是键值结构，不继承 Collection；正确做法是分别学习两套 API。

### 进阶说明

`Collections` 是工具类，`Collection` 是接口，二者名字相似但完全不同。`Collections.sort`、`Collections.unmodifiableList` 这类静态方法后续会经常遇到。

## List 列表（List）

> 💡 **为什么需要 List？**

当数据需要保持插入顺序，并且允许重复时，List 是最常用的集合。例如页面上的商品列表、用户搜索结果、日志记录都可以用 List 表达。

### 怎么用

`List` 常用实现有 `ArrayList` 和 `LinkedList`。`ArrayList` 底层基于动态数组，随机访问快，尾部添加快，是日常首选；`LinkedList` 基于链表，频繁在头尾操作时有价值，但随机访问慢，现代业务中不应盲目使用。

常用方法包括 `add` 添加元素，`get` 按索引读取，`set` 修改指定位置，`remove` 删除元素，`size` 获取数量，`contains` 判断是否包含。索引同样从 0 开始，越界会抛出 `IndexOutOfBoundsException`。

遍历 List 可以使用普通 `for`、增强 `for` 或迭代器（Iterator）。如果遍历时需要根据索引修改元素，用普通 `for`；如果只读取，用增强 `for`；如果遍历时要安全删除元素，用迭代器的 `remove`。

### 试一试

```java
import java.util.ArrayList; // 导入 ArrayList 类
import java.util.List; // 导入 List 接口

public class ListDemo { // 定义 List 演示类
    public static void main(String[] args) { // 定义程序入口方法
        List<String> cities = new ArrayList<String>(); // 创建城市列表
        cities.add("Beijing"); // 添加第一个城市
        cities.add("Shanghai"); // 添加第二个城市
        cities.set(1, "Shenzhen"); // 修改索引 1 的城市
        System.out.println(cities.get(0)); // 输出索引 0 的城市
        System.out.println(cities.get(1)); // 输出索引 1 的城市
    } // 结束 main 方法
} // 结束 ListDemo 类
```

预期输出：

```text
Beijing
Shenzhen
```

### ⚠️ 常见坑

- **坑 1：索引越界** — 最大索引是 `size() - 1`；正确做法是循环条件写 `i < list.size()`。
- **坑 2：遍历时直接 `list.remove`** — 可能触发并发修改异常；正确做法是用 Iterator 删除或收集后再删。
- **坑 3：盲目选择 LinkedList** — 链表不一定更快；正确做法是默认 ArrayList，除非明确需要链表特性。

### 进阶说明

`ArrayList` 扩容会复制内部数组。通常无需手动优化，但如果一开始知道大致数量，可以指定初始容量减少扩容次数。

## Set 集合（Set）

> 💡 **为什么需要 Set？**

很多场景只关心元素是否出现过，不希望重复。例如统计唯一用户 ID、过滤重复标签、判断权限编码是否存在。Set 表示不重复元素集合，能直接表达去重意图。

### 怎么用

`HashSet` 是最常见实现，基于哈希结构，查找和添加通常很快，但不保证顺序。`LinkedHashSet` 保留插入顺序，适合去重后还要按原顺序展示。`TreeSet` 会排序，要求元素可比较或提供比较器。

Set 判断重复依赖 `equals` 和 `hashCode`。对于 String、Integer 这类标准类，Java 已经实现好；对于自定义对象，如果希望按业务字段去重，必须正确重写这两个方法。否则两个字段相同的对象也可能被当成不同元素。

Set 没有按索引读取的 `get(index)`，因为它表达的不是位置序列。如果你既要去重又要按位置访问，可以先用 Set 去重，再转成 List。

### 试一试

```java
import java.util.HashSet; // 导入 HashSet 类
import java.util.Set; // 导入 Set 接口

public class SetDemo { // 定义 Set 演示类
    public static void main(String[] args) { // 定义程序入口方法
        Set<String> tags = new HashSet<String>(); // 创建标签集合
        tags.add("java"); // 添加 java 标签
        tags.add("backend"); // 添加 backend 标签
        tags.add("java"); // 再次添加重复标签
        System.out.println(tags.size()); // 输出去重后的数量
        System.out.println(tags.contains("java")); // 判断是否包含 java
    } // 结束 main 方法
} // 结束 SetDemo 类
```

预期输出：

```text
2
true
```

### ⚠️ 常见坑

- **坑 1：以为 HashSet 有固定顺序** — HashSet 不保证遍历顺序；正确做法是需要顺序时用 LinkedHashSet 或 TreeSet。
- **坑 2：自定义对象不重写 equals/hashCode** — 去重结果不符合业务预期；正确做法是按业务唯一字段重写。
- **坑 3：想用索引访问 Set** — Set 不是列表；正确做法是改用 List 或转换后访问。

### 进阶说明

HashSet 底层和 HashMap 密切相关。理解哈希、相等判断和扩容后，学习 HashMap 会更顺畅。

## Map 映射（Map）

> 💡 **为什么需要 Map？**

很多业务不是只保存一组值，而是要按键快速查找值，例如根据用户 ID 查用户对象，根据商品编码查库存，根据配置名查配置值。Map 表示键值对映射，适合建立索引。

### 怎么用

`Map<K, V>` 中 `K` 是键类型，`V` 是值类型。常用实现有 `HashMap`、`LinkedHashMap`、`TreeMap`。`HashMap` 是日常首选，不保证顺序；`LinkedHashMap` 保留插入顺序；`TreeMap` 按键排序。

常用方法包括 `put` 添加或覆盖键值对，`get` 按键取值，`containsKey` 判断键是否存在，`remove` 删除键值对，`keySet` 遍历键，`entrySet` 遍历键值对。注意 `get` 返回 `null` 可能表示键不存在，也可能表示键存在但值就是 `null`，需要时用 `containsKey` 区分。

Map 的键也依赖 `equals` 和 `hashCode`，所以自定义对象作为键时必须保证相等逻辑稳定。不要使用会频繁变化的对象字段作为哈希键，否则放进去后可能找不回来。

### 试一试

```java
import java.util.HashMap; // 导入 HashMap 类
import java.util.Map; // 导入 Map 接口

public class MapDemo { // 定义 Map 演示类
    public static void main(String[] args) { // 定义程序入口方法
        Map<String, Integer> stock = new HashMap<String, Integer>(); // 创建库存映射
        stock.put("apple", 10); // 保存 apple 的库存
        stock.put("banana", 5); // 保存 banana 的库存
        stock.put("apple", 12); // 覆盖 apple 的库存
        System.out.println(stock.get("apple")); // 输出 apple 当前库存
        System.out.println(stock.containsKey("banana")); // 判断是否存在 banana
    } // 结束 main 方法
} // 结束 MapDemo 类
```

预期输出：

```text
12
true
```

### ⚠️ 常见坑

- **坑 1：不知道 `put` 会覆盖旧值** — 相同键只能对应一个当前值；正确做法是覆盖前确认业务是否允许。
- **坑 2：把 `get` 的 null 当作一定不存在** — 值本身也可能是 null；正确做法是用 `containsKey` 判断键。
- **坑 3：用可变对象做键** — 字段变了会影响哈希定位；正确做法是键对象保持相等字段不可变。

### 进阶说明

多线程环境不要直接共享普通 `HashMap` 做并发写入。后续学习并发时应使用 `ConcurrentHashMap` 或通过同步机制保护。

## 遍历与迭代器（补充说明：集合入门必须掌握的操作方式）

> 💡 **为什么需要遍历与迭代器？**

集合保存数据只是第一步，业务通常要逐个处理元素，例如筛选无效订单、统计总价、输出报表。遍历（Iteration）和迭代器（Iterator）提供统一方式访问集合元素。

### 怎么用

List 可以用索引 `for` 循环，也可以用增强 `for`。Set 没有索引，通常使用增强 `for` 或 Iterator。Map 遍历键值对时优先使用 `entrySet`，因为它一次拿到键和值，比先遍历 key 再 get 更直接。

Iterator 的典型方法是 `hasNext()` 判断是否还有元素，`next()` 获取下一个元素，`remove()` 删除当前迭代到的元素。遍历集合时如果要删除元素，不要直接调用集合的 `remove`，应使用 Iterator 的 `remove`，否则可能抛出 `ConcurrentModificationException`。

增强 `for` 语法简洁，但它背后也是迭代器思想。选择规则很简单：需要索引用普通 for；只读元素用增强 for；遍历时删除用 Iterator；遍历 Map 键值对用 entrySet。

### 试一试

```java
import java.util.ArrayList; // 导入 ArrayList 类
import java.util.Iterator; // 导入 Iterator 接口
import java.util.List; // 导入 List 接口

public class IteratorDemo { // 定义迭代器演示类
    public static void main(String[] args) { // 定义程序入口方法
        List<String> names = new ArrayList<String>(); // 创建姓名列表
        names.add("Tom"); // 添加 Tom
        names.add(""); // 添加空字符串
        names.add("Jerry"); // 添加 Jerry
        Iterator<String> iterator = names.iterator(); // 获取列表迭代器
        while (iterator.hasNext()) { // 判断是否还有下一个元素
            String name = iterator.next(); // 取出当前元素
            if (name.length() == 0) { // 判断是否为空字符串
                iterator.remove(); // 使用迭代器删除当前元素
            } // 结束条件判断
        } // 结束 while 循环
        System.out.println(names.size()); // 输出删除后的元素数量
    } // 结束 main 方法
} // 结束 IteratorDemo 类
```

预期输出：

```text
2
```

### ⚠️ 常见坑

- **坑 1：增强 for 中直接删除集合元素** — 可能触发并发修改异常；正确做法是使用 Iterator 删除。
- **坑 2：遍历 Map 时只遍历 key 再 get** — 多一次查找且代码绕；正确做法是用 `entrySet`。
- **坑 3：调用 `next()` 前不判断** — 没有元素时会抛异常；正确做法是先 `hasNext()`。

### 进阶说明

Java 8 的 Stream API 提供了更声明式的遍历、筛选和聚合方式，但它不是集合的替代品。先掌握基础遍历，再学习 Stream 会更稳。

## 泛型（Generics）

> 💡 **为什么需要泛型？**

没有泛型时，一个集合可以混入字符串、数字、对象，取出时还要强制转换，错误往往运行时才暴露。泛型（Generics）把类型约束写进类、接口或方法，让编译器提前检查类型安全。

### 怎么用

最常见用法是集合泛型：`List<String>` 表示列表里只能放字符串，取出时直接得到 `String`，不需要强转。泛型也可以用在自定义类和方法上，例如 `Box<T>` 表示盒子里的值类型由使用者决定。

泛型命名常见约定：`T` 表示 Type，`E` 表示 Element，`K` 表示 Key，`V` 表示 Value。泛型只在编译期保证类型安全，运行时会发生类型擦除（Type Erasure），所以不能直接创建 `new T()`，也不能用基本类型作为泛型参数，必须写 `Integer`、`Long` 等包装类。

通配符（Wildcard）用 `?` 表示未知类型。`? extends Number` 表示读取 Number 或其子类，适合只读生产者；`? super Integer` 表示 Integer 或其父类，适合写入消费者。入门阶段先掌握普通泛型，通配符在读集合工具方法时再深入。

### 试一试

```java
public class GenericsDemo { // 定义泛型演示类
    public static void main(String[] args) { // 定义程序入口方法
        Box<String> box = new Box<String>(); // 创建保存字符串的盒子
        box.setValue("Java"); // 放入字符串值
        String value = box.getValue(); // 取出字符串值
        System.out.println(value); // 输出取出的值
    } // 结束 main 方法
} // 结束 GenericsDemo 类

class Box<T> { // 定义泛型类 Box
    private T value; // 定义泛型字段

    public void setValue(T value) { // 定义设置泛型值的方法
        this.value = value; // 保存传入的值
    } // 结束 setValue 方法

    public T getValue() { // 定义获取泛型值的方法
        return value; // 返回保存的值
    } // 结束 getValue 方法
} // 结束 Box 类
```

预期输出：

```text
Java
```

### ⚠️ 常见坑

- **坑 1：使用原始类型绕过泛型检查** — 编译器无法保护类型安全；正确做法是总是写清泛型参数。
- **坑 2：泛型参数写基本类型** — `List<int>` 不合法；正确做法是写 `List<Integer>`。
- **坑 3：误以为运行时能拿到完整泛型类型** — 类型擦除会移除大部分泛型信息；正确做法是在需要运行时类型时额外传入 `Class<T>`。

### 进阶说明

泛型的 PECS 原则是 Producer Extends, Consumer Super：只读取时用 `extends`，要写入时用 `super`。这是理解集合工具方法签名的重要钥匙。

## 注解（Annotation）

> 💡 **为什么需要注解？**

注解（Annotation）给代码附加元数据，让编译器、工具或框架读取。例如 `@Override` 帮你检查重写是否正确，Spring 的注解能声明组件和接口映射，测试框架用注解标记测试方法。

### 怎么用

注解以 `@` 开头，可以放在类、方法、字段、参数等位置。内置常见注解包括 `@Override`、`@Deprecated`、`@SuppressWarnings`。`@Override` 最常用，能让编译器检查方法是否真的重写了父类或接口方法。

自定义注解使用 `@interface`。元注解（Meta-Annotation）用于修饰注解本身，例如 `@Target` 指定注解能放在哪里，`@Retention` 指定注解保留到源码、字节码还是运行时。框架需要运行时反射读取注解时，通常使用 `RetentionPolicy.RUNTIME`。

注解本身不直接改变业务逻辑，真正产生效果的是读取注解的编译器、工具或框架。比如你自定义一个 `@Log` 注解，如果没有代码去扫描和处理它，它只是元数据。

### 试一试

```java
public class AnnotationDemo { // 定义注解演示类
    public static void main(String[] args) { // 定义程序入口方法
        Child child = new Child(); // 创建子类对象
        child.say(); // 调用被重写的方法
    } // 结束 main 方法
} // 结束 AnnotationDemo 类

class Parent { // 定义父类
    void say() { // 定义父类方法
        System.out.println("parent"); // 输出父类文本
    } // 结束 say 方法
} // 结束 Parent 类

class Child extends Parent { // 定义子类
    @Override // 使用注解标记重写父类方法
    void say() { // 重写父类 say 方法
        System.out.println("child"); // 输出子类文本
    } // 结束 say 方法
} // 结束 Child 类
```

预期输出：

```text
child
```

### ⚠️ 常见坑

- **坑 1：以为注解自己会执行业务** — 注解只是元数据；正确做法是理解是谁读取并处理注解。
- **坑 2：重写方法不写 `@Override`** — 签名写错不容易发现；正确做法是重写时总是加上。
- **坑 3：自定义注解忘记 Retention** — 默认只保留到 class，不一定能运行时读取；正确做法是按用途设置保留策略。

### 进阶说明

框架通过反射（Reflection）读取运行时注解，再完成对象创建、依赖注入、路由映射等工作。注解不是魔法，它需要约定和处理器配合。

## Collections 工具类（补充说明：集合常用标准库操作）

> 💡 **为什么需要 Collections 工具类？**

集合对象负责保存数据，但排序、反转、查找最大值、创建只读集合等通用操作不应该每次手写。`Collections` 是 Java 标准库提供的集合工具类，能减少重复代码并提升可靠性。

### 怎么用

`Collections.sort(list)` 可以对列表排序，`Collections.reverse(list)` 可以反转列表，`Collections.max(list)` 和 `Collections.min(list)` 可以找最大最小值，`Collections.emptyList()` 可以返回不可修改的空列表，`Collections.unmodifiableList(list)` 可以创建只读视图。

注意 `Collections.sort` 和 `reverse` 会直接修改原列表。如果你需要保留原顺序，应先复制一份新列表再操作。`emptyList` 返回的是不可修改集合，不能对它调用 `add`。`unmodifiableList` 是只读视图，原始列表变化时视图也会反映变化，并不是深拷贝。

`Collection` 和 `Collections` 的区别必须明确：前者是集合接口，后者是工具类。一个少了 s，一个多了 s，但含义完全不同。

### 试一试

```java
import java.util.ArrayList; // 导入 ArrayList 类
import java.util.Collections; // 导入 Collections 工具类
import java.util.List; // 导入 List 接口

public class CollectionsDemo { // 定义 Collections 演示类
    public static void main(String[] args) { // 定义程序入口方法
        List<Integer> numbers = new ArrayList<Integer>(); // 创建整数列表
        numbers.add(3); // 添加数字 3
        numbers.add(1); // 添加数字 1
        numbers.add(2); // 添加数字 2
        Collections.sort(numbers); // 对列表进行升序排序
        System.out.println(numbers); // 输出排序后的列表
    } // 结束 main 方法
} // 结束 CollectionsDemo 类
```

预期输出：

```text
[1, 2, 3]
```

### ⚠️ 常见坑

- **坑 1：混淆 Collection 和 Collections** — 一个是接口，一个是工具类；正确做法是看清是否有 s。
- **坑 2：以为 sort 返回新集合** — 它会原地修改列表；正确做法是需要原列表时先复制。
- **坑 3：修改 `emptyList` 返回值** — 空集合不可修改；正确做法是需要增删时创建 `new ArrayList<>()`。

### 进阶说明

Java 9 以后提供 `List.of`、`Set.of`、`Map.of` 创建不可变集合。它们适合常量数据，但不能添加 null，也不能后续修改。

## Comparable 与 Comparator 排序（补充说明：TreeSet、TreeMap 和排序集合必须理解）

> 💡 **为什么需要 Comparable 与 Comparator？**

数字和字符串有自然顺序，但自定义对象按什么排序并不 obvious：学生按年龄、分数还是姓名？Comparable 和 Comparator 用来告诉集合或工具类两个对象如何比较。

### 怎么用

`Comparable<T>` 由对象自己实现，定义自然顺序，方法是 `compareTo`。如果一个类天然只有一种主要排序方式，例如按学号排序，可以实现 Comparable。`Comparator<T>` 是外部比较器，适合临时排序或同一类有多种排序方式，例如按价格升序、销量降序。

比较方法返回负数表示当前对象排前面，返回 0 表示相等，返回正数表示排后面。写比较逻辑时不要简单用减法处理大整数，因为可能溢出；更稳妥的是使用 `Integer.compare(a, b)`。

`TreeSet` 和 `TreeMap` 会依赖排序结果判断位置和“是否相同”。如果比较器认为两个对象相等，即使它们的其他字段不同，也可能只能保留一个，所以比较规则要和业务唯一性匹配。

### 试一试

```java
import java.util.ArrayList; // 导入 ArrayList 类
import java.util.Collections; // 导入 Collections 工具类
import java.util.Comparator; // 导入 Comparator 接口
import java.util.List; // 导入 List 接口

public class ComparatorDemo { // 定义比较器演示类
    public static void main(String[] args) { // 定义程序入口方法
        List<Integer> scores = new ArrayList<Integer>(); // 创建分数列表
        scores.add(80); // 添加分数 80
        scores.add(95); // 添加分数 95
        scores.add(70); // 添加分数 70
        Collections.sort(scores, new DescComparator()); // 使用比较器降序排序
        System.out.println(scores); // 输出排序结果
    } // 结束 main 方法
} // 结束 ComparatorDemo 类

class DescComparator implements Comparator<Integer> { // 定义降序比较器
    public int compare(Integer left, Integer right) { // 实现比较方法
        return Integer.compare(right, left); // 让较大的数字排在前面
    } // 结束 compare 方法
} // 结束 DescComparator 类
```

预期输出：

```text
[95, 80, 70]
```

### ⚠️ 常见坑

- **坑 1：比较方法返回值方向写反** — 排序结果会相反；正确做法是用小样本验证比较器。
- **坑 2：用减法比较整数** — 大数可能溢出；正确做法是使用 `Integer.compare`。
- **坑 3：TreeSet 比较规则和 equals 不一致** — 去重表现可能奇怪；正确做法是让排序相等含义符合业务唯一性。

### 进阶说明

Java 8 以后可以使用 Lambda 和 `Comparator.comparing` 写更简洁的比较器。本文先用普通类实现，是为了让接口和泛型关系更清楚。

## 空集合、不可变集合与 null（补充说明：集合 API 设计常见边界）

> 💡 **为什么需要空集合、不可变集合与 null？**

方法没有数据时，返回 `null` 还是空集合，会直接影响调用方是否容易出错。理解空集合和不可变集合，可以让 API 更稳定，减少空指针异常和意外修改。

### 怎么用

如果一个方法返回一组结果，通常优先返回空集合，而不是 `null`。调用方可以直接遍历空集合，不需要每次判空。`Collections.emptyList()` 适合返回不可修改的空列表；如果调用方需要继续添加元素，就返回新的 `ArrayList`。

不可变集合适合表达只读数据，例如状态白名单、固定配置、测试样例。Java 9 以后可以使用 `List.of` 创建不可变列表；Java 8 中可以使用 `Collections.unmodifiableList` 包装。要注意不可变只限制集合结构修改，如果集合里放的是可变对象，对象内部字段仍可能变化。

集合中是否允许 null 取决于实现和团队规范。`ArrayList`、`HashSet`、`HashMap` 可以保存 null，但 `TreeSet` 在自然排序下处理 null 会有问题，`Map.of` 不允许 null。实际项目中通常建议避免集合元素为 null，用空集合或 Optional 表达缺失。

### 试一试

```java
import java.util.Collections; // 导入 Collections 工具类
import java.util.List; // 导入 List 接口

public class EmptyCollectionDemo { // 定义空集合演示类
    public static void main(String[] args) { // 定义程序入口方法
        List<String> names = Collections.emptyList(); // 获取不可修改的空列表
        System.out.println(names.size()); // 输出空列表大小
        System.out.println(names.isEmpty()); // 输出是否为空
    } // 结束 main 方法
} // 结束 EmptyCollectionDemo 类
```

预期输出：

```text
0
true
```

### ⚠️ 常见坑

- **坑 1：无数据时返回 null** — 调用方容易空指针；正确做法是优先返回空集合。
- **坑 2：修改不可变空集合** — 会抛出不支持操作异常；正确做法是需要修改时创建可变集合。
- **坑 3：集合中混入 null** — 后续遍历调用方法容易异常；正确做法是入口处过滤或拒绝 null。

### 进阶说明

API 设计中“返回空集合而不是 null”是常见约定。它不能替代错误处理；如果查询失败，应返回错误或抛异常，而不是用空集合掩盖问题。

## ✅ 你已经学会了什么

- [ ] 我能解释 Java 集合框架解决数组长度固定和操作不足的问题。
- [ ] 我能区分 `Collection`、`List`、`Set`、`Queue` 和 `Map`。
- [ ] 我能按场景选择数组、List、Set 或 Map。
- [ ] 我能使用 `ArrayList` 添加、读取、修改和统计元素。
- [ ] 我知道 `ArrayList` 和 `LinkedList` 的基本差异。
- [ ] 我能使用 `HashSet` 去重，并理解 Set 不保证索引访问。
- [ ] 我知道自定义对象放入 Set 时要关注 `equals` 和 `hashCode`。
- [ ] 我能使用 `HashMap` 保存键值对，并理解 `put` 覆盖和 `get` 返回 null 的含义。
- [ ] 我能使用普通 for、增强 for、Iterator 和 `entrySet` 遍历集合。
- [ ] 我知道遍历时删除元素应使用 Iterator 的 `remove`。
- [ ] 我能使用泛型集合避免强制类型转换和运行时类型错误。
- [ ] 我能定义简单泛型类，并理解类型擦除的基本影响。
- [ ] 我知道泛型不能直接使用基本类型参数。
- [ ] 我能使用 `@Override` 注解检查方法重写。
- [ ] 我理解注解是元数据，真正生效依赖编译器、工具或框架处理。
- [ ] 我知道自定义注解需要关注 `@Target` 和 `@Retention`。
- [ ] 我能使用 `Collections` 工具类排序、反转或创建空集合。
- [ ] 我能区分 `Comparable` 和 `Comparator`，并知道何时使用外部比较器。
- [ ] 我知道 API 返回空集合通常比返回 null 更易用。
- [ ] 我能识别不可变集合的修改限制和 null 元素风险。

## 📚 延伸阅读

- 想深入了解：搜索 "Oracle Java Collections Framework"
- 想深入了解：搜索 "Oracle Java Generics tutorial"
- 想深入了解：搜索 "Oracle Java annotations tutorial"
- 相关知识点：Java 8 Stream API、Lambda 表达式、Optional 类（见后续新版本特性文件）
- 相关知识点：反射与注解处理（见后续 Java 高级文件）
