# DDD领域驱动设计（Domain-Driven Design）

> 📌 **适用版本**：通用；适用于 Java 企业应用、微服务拆分、复杂业务建模和长期演进系统。
> 🎯 **学习优先级**：常用：不是所有项目都要完整落地，但理解 DDD 能显著提升复杂业务拆分、命名和边界设计能力。
> 📖 **前置要求**：建议先看 25_软件工程、开发原则与过程模型.md、26_需求设计、测试与项目质量管理.md。

---

## 1. DDD 的优势

> 💡 **为什么需要 DDD 的优势认知？**

很多团队一听到领域驱动设计（Domain-Driven Design, DDD）就直接创建一堆 `domain`、`repository`、`assembler` 包，却不知道为什么这么做。先理解优势，才能判断它是在解决业务复杂度，还是只是在增加目录复杂度。

**怎么用**

DDD 的核心优势不是某个代码分层，而是让业务专家、产品、开发围绕同一套领域语言工作。它能帮助团队把核心业务规则放在模型中，把边界划清，把跨系统协作显式化。对于订单、支付、风控、定价、库存这类规则多且变化频繁的系统，它能降低需求变化时的误解和连锁修改。

补充说明（来源：Eric Evans DDD 参考资料与 Microsoft 微服务 DDD 指南）：标准入门大纲通常会强调统一语言（Ubiquitous Language），因为没有统一语言，实体、聚合、上下文都会变成空洞术语。

**试一试**

```java
public class DddBenefitDemo { // 演示统一语言的价值
    record OrderId(String value) {} // 用领域名表达订单编号
    record PaymentId(String value) {} // 用领域名表达支付编号
    public static void main(String[] args) { // 程序入口
        var orderId = new OrderId("O1001"); // 创建订单编号
        var paymentId = new PaymentId("P9001"); // 创建支付编号
        System.out.println(orderId.value() + " paid by " + paymentId.value()); // 输出：O1001 paid by P9001
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：把 DDD 当成固定包结构** — 目录不是目的，模型表达业务才是目的；正确做法是先梳理语言和边界。
- **坑 2：简单 CRUD 也强行 DDD** — 纯数据维护系统使用 DDD 可能增加成本；正确做法是只在业务规则复杂处重点使用。
- **坑 3：只让开发参与建模** — 缺少业务专家会导致模型只是数据库表翻译；正确做法是把需求讨论和建模一起做。

进阶说明：DDD 与整洁架构、六边形架构可以组合，但 DDD 更关注业务模型，架构风格更关注依赖方向。

## 2. 适用场景

> 💡 **为什么需要判断适用场景？**

DDD 有学习成本、沟通成本和设计成本，不适合所有系统。如果一个后台只做表单增删改查，强行引入聚合和领域事件会让代码更难读。

**怎么用**

适合 DDD 的场景通常具备三个特征：业务规则多、概念边界容易混淆、系统生命周期长。例如电商订单的取消、退款、拆单、履约状态，支付系统的记账、清结算、风控冻结，都需要清晰模型。相反，配置管理、简单报表、一次性活动页更适合事务脚本或普通分层架构。

**试一试**

```java
public class DddFitDemo { // 演示是否适合 DDD 的简单判断
    static String fit(int rules, boolean longLife) { // 根据规则数和生命周期判断
        if (rules >= 5 && longLife) return "use-ddd"; // 规则多且长期演进适合 DDD
        return "simple-layered"; // 否则普通分层更直接
    } // 结束判断方法
    public static void main(String[] args) { // 程序入口
        System.out.println(fit(8, true)); // 输出：use-ddd
        System.out.println(fit(2, false)); // 输出：simple-layered
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：因为微服务就必须 DDD** — 微服务只是部署和组织边界，DDD 是建模方法；正确做法是先看业务复杂度。
- **坑 2：只按数据表数量判断复杂度** — 表少也可能规则复杂；正确做法是看状态变化、规则组合和协作成本。
- **坑 3：忽略团队能力** — DDD 需要共同语言和评审机制；正确做法是从核心场景试点。

进阶说明：可以局部 DDD。核心域用领域模型，支撑域和通用域使用普通 CRUD，是更务实的组合。

## 3. 领域模型分类

> 💡 **为什么需要领域模型分类？**

同一个系统里，用户、订单、库存、优惠券看起来都是“对象”，但它们承担的业务职责不同。领域模型分类能帮助你区分哪些对象有身份、哪些只是描述值、哪些负责业务服务。

**怎么用**

常见领域模型包括实体（Entity）、值对象（Value Object）、聚合（Aggregate）、领域服务（Domain Service）、领域事件（Domain Event）、仓储（Repository）。实体强调身份和值的变化，值对象强调不可变和相等性，领域服务承载不自然属于单个实体的业务动作。

**试一试**

```java
public class ModelTypeDemo { // 演示模型分类
    record Money(int cents) {} // 值对象只表达金额值
    static class Order { // 实体拥有稳定身份
        final String id; // 订单身份
        Money amount; // 订单金额
        Order(String id, Money amount) { this.id = id; this.amount = amount; } // 构造订单
    } // 结束实体
    public static void main(String[] args) { // 程序入口
        var order = new Order("O1", new Money(1000)); // 创建订单实体
        System.out.println(order.id + ":" + order.amount.cents()); // 输出：O1:1000
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：所有类都叫 Entity** — 这会让值对象和领域服务职责模糊；正确做法是按身份、不可变性和行为归类。
- **坑 2：领域服务变成万能工具类** — 领域服务只放跨实体业务规则；正确做法是能放实体里的行为优先放实体。
- **坑 3：仓储暴露数据库细节** — 领域层不应依赖 SQL 和 ORM 细节；正确做法是仓储接口表达领域集合语义。

进阶说明：贫血模型把业务逻辑放在 service，充血模型把行为放进领域对象。DDD 更鼓励后者，但不要求极端。

## 4. 子域划分

> 💡 **为什么需要子域划分？**

一个大型电商系统里，商品、交易、支付、履约、售后、营销都叫“业务”，但它们的变化频率和竞争价值不同。子域划分（Subdomain）帮助团队识别核心投入位置。

**怎么用**

子域通常分为核心域（Core Domain）、支撑域（Supporting Domain）和通用域（Generic Domain）。核心域决定业务竞争力，应投入最好的建模和代码质量；支撑域服务核心流程，可适度定制；通用域可购买、复用或用成熟方案。

**试一试**

```java
import java.util.Map; // 引入 Map
public class SubdomainDemo { // 演示子域分类
    public static void main(String[] args) { // 程序入口
        var domains = Map.of("pricing", "core", "cms", "generic", "invoice", "supporting"); // 定义分类
        System.out.println(domains.get("pricing")); // 输出：core
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：把所有子域都当核心域** — 资源会被摊薄；正确做法是明确哪些能力产生差异化价值。
- **坑 2：按部门直接划子域** — 组织结构可能和业务边界不一致；正确做法是按业务能力和语言边界划分。
- **坑 3：通用域过度自研** — 登录、CMS、基础权限常可复用；正确做法是把工程能力留给核心域。

进阶说明：子域划分常与业务能力地图、事件风暴（Event Storming）一起使用，帮助团队从流程中发现边界。

## 5. 限界上下文

> 💡 **为什么需要限界上下文？**

“账户”在用户中心可能表示登录账号，在支付系统可能表示资金账户，在财务系统可能表示会计科目。限界上下文（Bounded Context）规定一个模型和语言在哪个边界内成立，避免同名概念互相污染。

**怎么用**

画限界上下文时，要明确上下文名称、内部模型、对外接口、上下游关系和防腐层（Anti-Corruption Layer）。不同上下文可以使用不同模型，不需要强行共享同一个 `User` 类。上下文之间通过 API、消息或事件协作。

**试一试**

```java
public class BoundedContextDemo { // 演示同名概念在不同上下文中含义不同
    record LoginAccount(String username) {} // 用户上下文的账号
    record FundAccount(String accountNo) {} // 支付上下文的资金账户
    public static void main(String[] args) { // 程序入口
        System.out.println(new LoginAccount("tom").username()); // 输出：tom
        System.out.println(new FundAccount("FA100").accountNo()); // 输出：FA100
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：跨上下文复用实体类** — 一处字段变化会影响多个模型；正确做法是用 DTO 或防腐层转换。
- **坑 2：上下文边界等同数据库边界** — 一个上下文可有多个表，一个库也可能包含多个上下文；正确做法是按语言和规则划边界。
- **坑 3：接口没有表达边界语义** — 通用 `saveUser` 容易混淆；正确做法是接口命名体现上下文职责。

进阶说明：上下文映射包括合作关系、客户/供应商、共享内核、防腐层等模式，初学先掌握防腐层即可。

## 6. 实体和值对象

> 💡 **为什么需要实体和值对象？**

订单地址、金额、手机号如果都用字符串和数字散落在代码里，校验、比较和变更会到处重复。实体和值对象让模型更接近业务语言，并把规则放到正确位置。

**怎么用**

实体有稳定身份，即使属性变化也还是同一个业务对象；值对象没有身份，通常不可变，按值相等。Java 中值对象可以用 `record` 表达，实体则通常用类保存身份和状态变化方法。值对象适合放校验，例如金额不能为负、手机号格式必须正确。

**试一试**

```java
public class EntityValueObjectDemo { // 演示实体和值对象
    record Address(String city, String street) {} // 地址是值对象
    static class Customer { // 客户是实体
        final String id; // 客户身份
        Address address; // 客户地址可变化
        Customer(String id, Address address) { this.id = id; this.address = address; } // 构造客户
        void moveTo(Address newAddress) { this.address = newAddress; } // 修改地址
    } // 结束实体
    public static void main(String[] args) { // 程序入口
        var c = new Customer("C1", new Address("上海", "人民路")); // 创建客户
        c.moveTo(new Address("杭州", "文一路")); // 修改值对象
        System.out.println(c.id + ":" + c.address.city()); // 输出：C1:杭州
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：值对象可变** — 可变值对象会让比较和缓存出错；正确做法是设计成不可变。
- **坑 2：实体只剩 getter/setter** — 业务规则外泄到 service；正确做法是把状态变化封装成业务方法。
- **坑 3：用数据库主键决定一切** — 业务身份和技术主键可能不同；正确做法是区分业务 ID 和持久化 ID。

进阶说明：值对象可以嵌套值对象，例如地址中包含省市区，金额中包含币种和数量。

## 7. 聚合设计

> 💡 **为什么需要聚合设计？**

一个订单可能包含订单行、优惠、收货地址、支付状态等多个对象，如果任意对象都能被外部直接修改，业务一致性会失控。聚合（Aggregate）定义一致性边界，要求外部通过聚合根修改内部对象。

**怎么用**

设计聚合时先找不变量，例如“订单已支付后不能再改价”“订单行总价必须等于订单金额”。能在同一个事务内强一致维护的对象适合放进一个聚合，跨聚合一致性通常用领域事件或最终一致。聚合要尽量小，避免把整个业务流程塞成一个巨型对象。

**试一试**

```java
import java.util.ArrayList; // 引入列表
public class AggregateDemo { // 演示聚合根
    static class Order { // 订单是聚合根
        private final ArrayList<Integer> lines = new ArrayList<>(); // 订单行价格
        void addLine(int cents) { if (cents > 0) lines.add(cents); } // 聚合根控制修改
        int total() { return lines.stream().mapToInt(i -> i).sum(); } // 计算总价
    } // 结束聚合根
    public static void main(String[] args) { // 程序入口
        var order = new Order(); // 创建订单
        order.addLine(100); // 添加订单行
        order.addLine(200); // 添加订单行
        System.out.println(order.total()); // 输出：300
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：聚合过大** — 一个事务锁住过多对象会降低并发；正确做法是只放必须强一致的对象。
- **坑 2：绕过聚合根修改内部对象** — 不变量会被破坏；正确做法是隐藏内部集合并提供业务方法。
- **坑 3：跨聚合强行单事务** — 分布式事务复杂度高；正确做法是用事件实现最终一致。

进阶说明：聚合设计要结合事务边界、并发冲突概率和业务不变量，而不是照着页面字段分组。

## 8. 领域事件

> 💡 **为什么需要领域事件？**

订单支付成功后，可能要通知库存、积分、发票、物流。如果订单聚合直接调用所有下游服务，会形成强耦合和长事务。领域事件（Domain Event）把“已经发生的业务事实”发布出去，让其他上下文独立响应。

**怎么用**

领域事件命名通常使用过去式，例如 `OrderPaid`、`StockReserved`。事件应包含订阅方需要的最小事实，不要暴露聚合内部全部状态。领域事件可以先在单体内同步分发，之后再通过消息队列实现跨服务异步。

**试一试**

```java
public class DomainEventDemo { // 演示领域事件
    record OrderPaid(String orderId, int cents) {} // 定义订单已支付事件
    static void on(OrderPaid event) { // 处理领域事件
        System.out.println("grant points for " + event.orderId()); // 输出积分处理提示
    } // 结束处理方法
    public static void main(String[] args) { // 程序入口
        var event = new OrderPaid("O1001", 5000); // 创建业务事实
        on(event); // 输出：grant points for O1001
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：把命令当事件** — `PayOrder` 是命令，`OrderPaid` 才是事实；正确做法是事件命名用过去式。
- **坑 2：事件携带过多字段** — 下游依赖内部结构后难以演进；正确做法是只放稳定事实和必要标识。
- **坑 3：忽略重复消费** — 消息可能重复投递；正确做法是订阅方使用幂等键和处理记录。

进阶说明：事件风暴可以帮助团队发现领域事件、命令、聚合和上下文，是 DDD 建模的常用协作方式。

## 9. DDD 实践

> 💡 **为什么需要 DDD 实践方法？**

DDD 很容易停留在概念层，如果没有落地步骤，最后只会得到几个漂亮名词。实践方法让团队从业务语言进入代码结构，并持续验证模型是否能承载变化。

**怎么用**

务实步骤可以是：先选核心业务流程，和业务专家做事件风暴；再提炼统一语言、子域和限界上下文；然后选择一个核心聚合试点；最后通过应用层编排、领域层表达规则、基础设施层适配数据库和消息。不要一次性改造全系统，优先选择痛点明显、边界清晰的模块。

补充说明（来源：Microsoft DDD 微服务指南与常见整洁架构实践）：入门实现常见分层是用户接口层、应用层、领域层、基础设施层。它是帮助依赖方向清晰的手段，不是 DDD 的唯一形态。

**试一试**

```java
public class DddPracticeDemo { // 演示应用层调用领域对象
    static class Order { // 领域对象
        boolean paid; // 支付状态
        void pay() { paid = true; } // 领域行为
    } // 结束领域对象
    static class PayOrderUseCase { // 应用层用例
        void execute(Order order) { order.pay(); } // 编排领域行为
    } // 结束用例
    public static void main(String[] args) { // 程序入口
        var order = new Order(); // 创建订单
        new PayOrderUseCase().execute(order); // 执行支付用例
        System.out.println(order.paid); // 输出：true
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：应用层写满业务规则** — 领域层会变成空壳；正确做法是应用层编排流程，领域层表达规则。
- **坑 2：基础设施层反向污染领域层** — ORM 注解、SQL 细节绑死模型；正确做法是把持久化细节隔离在适配器中。
- **坑 3：模型一次设计后不再更新** — 业务语言变化后模型会失真；正确做法是把模型评审纳入迭代。

进阶说明：DDD 与微服务拆分关系密切，但不要把一个限界上下文机械等同一个服务。部署边界可以晚于模型边界确定。

## 10. 统一语言（补充说明）

> 💡 **为什么需要统一语言？**

如果产品说“冻结”，财务说“挂起”，开发说“状态 3”，测试说“不可支付”，同一件事会被不同词汇描述，需求理解必然偏差。统一语言（Ubiquitous Language）要求业务和技术在同一上下文内使用同一套词汇。

**怎么用**

统一语言不是写一份词汇表就结束，而是要进入需求文档、接口命名、类名、方法名、测试用例和日志。建模时发现同一个词有多个含义，就应检查是否存在不同限界上下文；发现多个词表达同一含义，就应统一命名。

**试一试**

```java
public class UbiquitousLanguageDemo { // 演示统一语言进入代码
    enum OrderStatus { CREATED, PAID, CANCELLED } // 使用业务认可的订单状态
    static boolean canCancel(OrderStatus status) { // 方法名表达业务规则
        return status == OrderStatus.CREATED; // 只有已创建订单可取消
    } // 结束规则方法
    public static void main(String[] args) { // 程序入口
        System.out.println(canCancel(OrderStatus.CREATED)); // 输出：true
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：词汇表和代码不一致** — 文档会很快失效；正确做法是让领域词汇直接进入代码命名。
- **坑 2：跨上下文强行统一所有词** — 不同上下文可能有不同含义；正确做法是在上下文内统一。
- **坑 3：使用技术词替代业务词** — `flag`、`type`、`status3` 难以沟通；正确做法是命名表达业务含义。

进阶说明：统一语言是 DDD 的地基。没有它，聚合、事件和上下文都会退化成技术包装。

## 11. 事件风暴（补充说明）

> 💡 **为什么需要事件风暴？**

复杂业务很难靠一张静态类图讲清楚，因为真实业务是按时间流动的。事件风暴（Event Storming）通过“发生了什么”梳理流程，帮助团队发现命令、事件、聚合、外部系统和业务规则。

**怎么用**

实践时先让业务专家列出领域事件，例如“订单已创建”“支付已成功”“库存已锁定”；再向前追问是什么命令触发事件，谁发起命令，哪个聚合处理命令，哪些策略会响应事件。它适合在白板或协作工具中完成，不要求一开始就画正式 UML。

**试一试**

```text
command: submit-order             # 用户提交订单命令
aggregate: order                  # 订单聚合处理命令
event: order-created              # 产生订单已创建事件
policy: lock-stock                # 策略响应事件锁定库存
event: stock-locked               # 产生库存已锁定事件
# 预期效果：从事件流中发现聚合和上下文边界
```

**⚠️ 常见坑**

- **坑 1：一开始就讨论数据库表** — 会把建模拉回数据结构；正确做法是先讨论业务事件。
- **坑 2：只有开发参加** — 缺少业务知识会漏掉关键规则；正确做法是邀请产品、运营、测试和业务专家。
- **坑 3：把所有事件都实现成消息** — 建模事件不一定都要技术发布；正确做法是区分分析事件和集成事件。

进阶说明：事件风暴输出不是最终设计，而是发现边界和规则的协作过程，后续仍要精炼模型。

## 12. 仓储（补充说明）

> 💡 **为什么需要仓储？**

领域对象需要被保存和重新加载，但领域层不应直接依赖 SQL、ORM 或缓存细节。仓储（Repository）把持久化抽象成类似集合的接口，让领域层关注“取出某个聚合并保存它”。

**怎么用**

仓储接口通常放在领域层或应用层可见位置，实现放在基础设施层。接口命名应表达领域意图，例如 `findByOrderId`、`save`，不要暴露 `selectBySql` 这种数据库细节。仓储以聚合根为单位，不建议为聚合内部每个对象都建仓储。

**试一试**

```java
public class RepositoryDemo { // 演示仓储接口
    record OrderId(String value) {} // 订单编号值对象
    static class Order { OrderId id; Order(OrderId id) { this.id = id; } } // 订单聚合根
    interface OrderRepository { Order find(OrderId id); void save(Order order); } // 仓储接口
    public static void main(String[] args) { // 程序入口
        System.out.println("repository hides database details"); // 输出：repository hides database details
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：仓储接口返回数据库 DTO** — 领域层被持久化结构污染；正确做法是返回聚合根。
- **坑 2：为每张表建仓储** — 聚合边界被打散；正确做法是按聚合根设计仓储。
- **坑 3：仓储里写业务规则** — 规则位置不清；正确做法是仓储只负责加载和保存。

进阶说明：使用 MyBatis 时，Mapper 更偏持久化实现，Repository 可在其上封装领域语义。

## 13. 防腐层（补充说明）

> 💡 **为什么需要防腐层？**

当新系统要调用老系统或第三方接口时，对方模型可能命名混乱、字段含义不同、错误码不稳定。防腐层（Anti-Corruption Layer）负责隔离外部模型，避免外部概念污染本领域模型。

**怎么用**

防腐层通常包含客户端、DTO、转换器和异常映射。应用层调用防腐层得到本领域对象或结果，不直接把第三方 DTO 传入领域层。对于支付、物流、风控这类外部依赖，防腐层还能统一超时、重试、降级和审计。

**试一试**

```java
public class AntiCorruptionDemo { // 演示防腐层转换
    record LegacyUserDTO(String user_no) {} // 外部老系统 DTO
    record CustomerId(String value) {} // 本领域客户编号
    static CustomerId map(LegacyUserDTO dto) { return new CustomerId(dto.user_no()); } // 转换模型
    public static void main(String[] args) { // 程序入口
        System.out.println(map(new LegacyUserDTO("U1")).value()); // 输出：U1
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：第三方 DTO 进入领域层** — 外部字段变化会影响核心模型；正确做法是进入系统边界时立即转换。
- **坑 2：防腐层只做字段复制** — 错误码、单位、状态也要转换；正确做法是映射语义而不只是映射字段。
- **坑 3：所有上下文都共享一个防腐层** — 不同上下文需求不同；正确做法是按调用方语义封装。

进阶说明：防腐层常与限界上下文映射一起使用，是遗留系统改造中最实用的 DDD 模式之一。

## 14. DDD 与普通分层架构对比（补充说明）

> 💡 **为什么需要横向对比？**

学习 DDD 后容易产生“所有项目都应该 DDD”的误解。和普通分层架构对比，能让你知道何时投入建模成本，何时保持简单。

**怎么用**

普通分层架构适合流程清晰、规则简单、以数据维护为主的系统，开发快、学习成本低。DDD 适合规则复杂、语言混乱、长期演进、多人协作的核心业务。选型时先看业务复杂度，再看团队是否愿意持续维护模型，而不是只看技术流行度。

**试一试**

```text
case: admin-crud                  # 简单后台管理
rules: few                        # 业务规则很少
change: low                       # 变化频率低
choice: layered                   # 预期选择普通分层
case2: payment-risk               # 支付风控
rules2: complex                   # 规则复杂
choice2: ddd-core-domain          # 预期选择 DDD 核心域建模
```

**⚠️ 常见坑**

- **坑 1：用包结构冒充 DDD** — 没有模型和语言就不是 DDD；正确做法是先建模再定结构。
- **坑 2：为了简单完全拒绝 DDD** — 核心复杂业务会越写越乱；正确做法是局部引入。
- **坑 3：把 DDD 和 ORM 绑定** — DDD 不是某个持久化框架；正确做法是让领域模型独立于存储技术。

进阶说明：最务实的路线是核心域 DDD、通用域复用成熟系统、支撑域采用轻量建模。

## 15. 应用服务（补充说明）

> 💡 **为什么需要应用服务？**

领域对象负责表达业务规则，但一次用户请求往往还要处理权限、事务、仓储加载、调用外部系统和发布事件。应用服务（Application Service）负责用例编排，让领域层保持纯粹，让接口层不直接操纵多个聚合。

**怎么用**

应用服务方法通常对应一个业务用例，例如支付订单、取消订单、提交审批。它先做身份和参数校验，再加载聚合，调用领域行为，保存结果，最后发布事件或调用防腐层。应用服务不应写复杂业务判断，复杂规则应进入实体、值对象、聚合或领域服务。

**试一试**

```java
public class ApplicationServiceDemo { // 演示应用服务编排
    static class Order { boolean paid; void pay() { paid = true; } } // 订单聚合
    static class OrderAppService { // 应用服务
        void pay(Order order) { order.pay(); } // 编排支付用例
    } // 结束应用服务
    public static void main(String[] args) { // 程序入口
        var order = new Order(); // 创建订单
        new OrderAppService().pay(order); // 执行支付用例
        System.out.println(order.paid); // 输出：true
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：应用服务写满 if/else 规则** — 领域模型会贫血；正确做法是把业务规则推回领域对象。
- **坑 2：Controller 直接操作仓储和聚合** — 用例逻辑分散；正确做法是入口层调用应用服务。
- **坑 3：应用服务之间互相乱调** — 用例边界混乱；正确做法是通过领域事件或明确的应用协作处理。

进阶说明：应用服务是事务边界常见位置，但事务提交前后发布事件要结合一致性方案设计。

## 16. 领域服务（补充说明）

> 💡 **为什么需要领域服务？**

有些业务规则不自然属于某个单一实体，例如“两个账户之间转账”“根据订单和优惠券计算最终价”。领域服务（Domain Service）用于表达跨实体但仍属于领域层的业务规则。

**怎么用**

判断是否需要领域服务时，先尝试把行为放到实体或值对象；如果规则需要多个聚合或外部策略共同参与，且不是简单流程编排，再提取领域服务。领域服务不保存状态，方法名应使用业务语言。不要把所有工具方法都叫领域服务。

**试一试**

```java
public class DomainServiceDemo { // 演示领域服务
    record Money(int cents) {} // 金额值对象
    static class PricingService { // 定价领域服务
        Money discount(Money origin, int off) { return new Money(origin.cents() - off); } // 计算优惠
    } // 结束领域服务
    public static void main(String[] args) { // 程序入口
        var price = new PricingService().discount(new Money(1000), 100); // 计算折扣
        System.out.println(price.cents()); // 输出：900
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：领域服务变成万能 Service** — 贫血模型会回潮；正确做法是只放跨对象领域规则。
- **坑 2：领域服务调用数据库细节** — 领域层被基础设施污染；正确做法是通过仓储接口获取聚合。
- **坑 3：把应用编排当领域规则** — 发送短信、写日志不是领域规则；正确做法是放在应用层或基础设施层。

进阶说明：领域服务和应用服务的区别在于前者表达业务规则，后者编排业务用例。

## 17. CQRS 与读写模型（补充说明）

> 💡 **为什么需要 CQRS 与读写模型？**

复杂业务系统里，写入侧关心规则正确、状态一致和事务边界，读取侧关心查询方便、响应快和字段完整。如果强行用同一套模型同时服务写入和复杂查询，领域模型会被报表字段、页面字段和关联查询污染。

**怎么用**

命令查询职责分离（Command Query Responsibility Segregation, CQRS）把写模型和读模型分开。写模型用聚合维护不变量，例如订单支付、取消、退款；读模型面向页面和查询，例如订单列表、统计报表、搜索索引。入门不需要立刻拆成两个服务，可以先在同一个应用内分离写入用例和查询 DTO，只有当读写压力、模型差异或团队边界明显时再拆物理架构。

**试一试**

```java
public class CqrsDemo { // 演示读写模型分离
    record PayOrderCommand(String orderId) {} // 写入侧命令
    record OrderView(String orderId, String statusText) {} // 读取侧视图
    static void handle(PayOrderCommand command) { System.out.println("pay " + command.orderId()); } // 处理命令
    static OrderView query(String id) { return new OrderView(id, "已支付"); } // 查询视图
    public static void main(String[] args) { // 程序入口
        handle(new PayOrderCommand("O1")); // 输出：pay O1
        System.out.println(query("O1").statusText()); // 输出：已支付
    } // 结束入口
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：简单系统过早引入 CQRS** — 两套模型会增加同步成本；正确做法是模型差异明显时再拆。
- **坑 2：读模型反向修改写模型** — 一致性边界会混乱；正确做法是读模型只服务查询。
- **坑 3：忽略读模型延迟** — 事件同步读模型会有短暂不一致；正确做法是向用户表达处理中或刷新状态。

进阶说明：CQRS 常和领域事件、事件溯源、搜索索引结合，但 DDD 入门阶段先掌握读写职责分离即可。

## 18. 领域事件的一致性边界（补充说明）

> 💡 **为什么需要领域事件的一致性边界？**

领域事件能降低耦合，但事件发布和数据库事务如果处理不好，会出现“订单已支付但事件没发出”或“事件发出但订单回滚”的不一致。理解一致性边界能避免把事件机制变成新的故障源。

**怎么用**

常见做法是在同一个本地事务内保存聚合状态和待发布事件，即本地消息表（Outbox Pattern）。事务提交后，由后台任务或消息中继把事件投递到消息队列。订阅方按事件 ID 或业务版本做幂等消费。对于同进程内的领域事件，可以同步分发，但跨服务事件应考虑持久化、重试、死信和补偿。

**试一试**

```text
transaction: save-order-paid      # 本地事务保存订单已支付
outbox: append-order-paid-event   # 同事务写入待发布事件
relay: publish-to-mq              # 中继任务投递消息队列
consumer: idempotent-handle       # 消费方幂等处理事件
confirm: mark-event-sent          # 投递成功后标记已发送
# 预期效果：状态变更和事件发布不再互相丢失
```

**⚠️ 常见坑**

- **坑 1：事务未提交就发消息** — 回滚后下游收到不存在的事实；正确做法是提交后可靠发布。
- **坑 2：消费方不幂等** — 重试会重复发券或重复记账；正确做法是记录事件处理结果。
- **坑 3：事件顺序绝对化** — 分布式系统难保证全局顺序；正确做法是按聚合 ID 或业务版本处理局部顺序。

进阶说明：事件一致性属于分布式系统设计，DDD 只负责表达业务事实，可靠投递还需要消息和事务方案支撑。

## 19. 模块化单体（补充说明）

> 💡 **为什么需要模块化单体？**

很多团队刚理解限界上下文就急着拆微服务，结果网络调用、分布式事务、部署协作和故障定位成本同时上升。模块化单体（Modular Monolith）用清晰模块边界承载 DDD 模型，但仍保持一个进程和一个部署单元，是复杂业务早期更稳妥的形态。

**怎么用**

模块化单体可以按限界上下文划分包和 Maven 模块，例如订单、库存、支付、营销。模块之间只通过应用服务接口、领域事件或明确的防腐层交互，禁止直接访问彼此数据库表和内部类。等某个模块在团队、流量、数据或发布节奏上独立性足够强时，再考虑拆成微服务。

**试一试**

```text
module: order                     # 订单模块
module: stock                     # 库存模块
rule: no-internal-class-access    # 禁止访问对方内部类
api: stock-application-service    # 通过应用服务接口协作
event: order-created              # 通过事件通知库存锁定
decision: split-later-if-needed   # 达到独立条件后再拆服务
# 预期效果：先获得清晰边界，再承担微服务成本
```

**⚠️ 常见坑**

- **坑 1：目录分开但依赖乱连** — 只是表面模块化；正确做法是用依赖检查限制访问边界。
- **坑 2：所有模块共享大 Service** — 边界被公共类破坏；正确做法是公共能力只放技术基础设施或真正通用语言。
- **坑 3：迟迟不拆高独立模块** — 单体发布可能拖慢团队；正确做法是用流量、团队和变更频率判断拆分时机。

进阶说明：模块化单体不是微服务的反面，而是从领域边界走向服务边界的中间阶段。

## ✅ 你已经学会了什么

- [ ] 我能说明 DDD 的优势是降低复杂业务沟通和演进成本。
- [ ] 我能判断哪些场景适合 DDD，哪些场景适合普通分层。
- [ ] 我知道实体、值对象、聚合、领域服务、仓储和领域事件的区别。
- [ ] 我能按核心域、支撑域、通用域理解子域划分。
- [ ] 我能解释限界上下文为什么能避免同名概念污染。
- [ ] 我能设计简单实体和值对象，并知道不可变值对象的价值。
- [ ] 我能用聚合根维护一致性边界。
- [ ] 我能用领域事件表达已经发生的业务事实。
- [ ] 我知道 DDD 实践要从统一语言、事件风暴和核心聚合试点开始。
- [ ] 我能把统一语言落实到代码、测试和日志命名中。
- [ ] 我能用事件风暴发现命令、事件、聚合和策略。
- [ ] 我知道仓储用于隔离领域层和持久化细节。
- [ ] 我能用防腐层隔离外部系统模型。
- [ ] 我能对比 DDD 与普通分层架构并做初步选型。
- [ ] 我能用应用服务组织一次业务用例的事务和编排。
- [ ] 我能判断何时需要领域服务承载跨对象业务规则。
- [ ] 我能用 CQRS 区分写模型和读模型的职责。
- [ ] 我知道领域事件跨服务发布要考虑 Outbox、幂等和补偿。
- [ ] 我能用模块化单体先建立领域边界，再判断是否拆微服务。

## 📚 延伸阅读

- 想深入了解：搜索 "Domain-Driven Design Reference Eric Evans"
- 想深入了解：搜索 "Microsoft domain-driven design microservices"
- 想深入了解：搜索 "Event Storming Alberto Brandolini"
- 相关知识点：软件工程、UML、设计模式、微服务拆分
