# Spring核心：IOC、AOP与事务（Spring Core IOC, AOP and Transaction）

> 📌 **适用版本**：Spring Framework 5.3.x 为主，兼顾 Spring 6/7 迁移；Spring 5 属于 Java EE `javax` 时代。
> 🎯 **学习优先级**：必学：这是理解 SpringMVC、SpringBoot、MyBatis 整合和事务一致性的基础。
> 📖 **前置要求**：建议先看 15_JavaWeb与Servlet基础.md，理解 Servlet、Filter、请求生命周期和 XML/注解配置。

---

## 1. Spring 5 与 Spring 6 的关系

> 💡 **为什么需要理解 Spring 5 与 Spring 6？**

很多公司仍有 Spring 5 或 Spring Boot 2 项目，它们依赖 `javax.servlet`、`javax.persistence` 等 Java EE 命名空间。新项目更多选择 Spring 6 或更高版本，它们基于 Java 17 和 Jakarta EE 的 `jakarta.*` 命名空间；如果不先理解差异，复制依赖、升级容器或迁移代码时会出现类找不到、注解包名不匹配、Servlet API 不兼容等问题。

#### 怎么用

Spring 5 可以看作现代 Spring 编程模型的稳定基础：控制反转（Inversion of Control, IOC）、面向切面编程（Aspect Oriented Programming, AOP）、声明式事务（Declarative Transaction）都在 Spring 5 中非常成熟。Spring 6 不是推翻 Spring 5，而是在保留核心模型的基础上提高运行基线，主要变化是 Java 最低版本、Jakarta 命名空间、AOT（Ahead-of-Time）和原生镜像支持。学习时应先掌握 Spring 5 的核心概念，再知道哪些 API 在 Spring 6 迁移时会变。

官方状态说明：Spring Framework 官方版本说明显示，5.3.x 是第五代最终特性分支，开源支持已在 2024 年 8 月结束，商业长期支持仍可用；6.2.x 是第六代最终特性分支，7.x 已成为新一代生产线。补充来源：Spring Framework 官方版本页和参考文档。

#### 试一试

```java
import org.springframework.context.annotation.AnnotationConfigApplicationContext; // 创建注解容器
import org.springframework.context.annotation.Bean; // 声明 Bean 工厂方法
import org.springframework.context.annotation.Configuration; // 声明配置类

public class SpringVersionDemo { // 定义演示类
  @Configuration // 标记这是 Spring 配置类
  static class AppConfig { // 内部配置类便于单文件阅读
    @Bean // 把返回值注册为 Bean
    String message() { // Bean 名默认是方法名 message
      return "Spring core model is stable"; // 返回可注入对象
    } // 结束 Bean 方法
  } // 结束配置类

  public static void main(String[] args) { // 程序入口
    var context = new AnnotationConfigApplicationContext(AppConfig.class); // 启动 IOC 容器
    System.out.println(context.getBean(String.class)); // 输出 Bean 内容
    context.close(); // 关闭容器释放资源
  } // 结束入口
} // 结束类
```

预期效果：控制台输出 `Spring core model is stable`。如果换成 Spring 6，以上核心容器代码仍然成立；变化更多发生在 Web、JPA、Servlet 等 Jakarta 相关包。

#### ⚠️ 常见坑

- **坑 1：把 Spring 5 和 Spring 6 依赖混用** — Spring 5 生态常见 `javax.*`，Spring 6 生态常见 `jakarta.*`，混用会导致运行期 `ClassNotFoundException`；升级时要整体升级 Spring、Spring MVC、Spring Security、Servlet 容器和三方库。
- **坑 2：只改版本号不改 JDK** — Spring 6 要求更高 JDK 基线，旧项目若仍在 Java 8 或 11，不能直接升到 Spring 6；应先完成 JDK 与构建工具升级。
- **坑 3：认为 Spring 5 已无学习价值** — 旧项目维护、面试基础和 Spring Boot 2 生态仍大量使用 Spring 5；学习它是理解后续版本的低成本路径。

#### 进阶说明

选型上，维护旧系统按 Spring 5.3.x 或商业支持线处理；新系统优先 Spring 6/7 与 Spring Boot 3/4。学习材料如果使用 Spring 5，看到 `javax` 包名要主动标注迁移到 `jakarta` 的成本。

## 2. IOC 容器与依赖注入

> 💡 **为什么需要 IOC？**

在没有 Spring 时，订单服务自己 `new` 支付服务、库存服务和日志组件，代码会和具体实现绑死，测试时也难替换。控制反转（Inversion of Control, IOC）把对象创建、依赖装配和生命周期交给容器，业务类只声明自己需要什么，项目更容易测试、替换实现和统一管理配置。

#### 怎么用

最基本的用法是把类交给容器，再通过构造器注入（Constructor Injection）声明依赖。常见注解包括组件（Component）、服务（Service）、仓储（Repository）、控制器（Controller）和自动装配（Autowired）。入门阶段推荐优先使用构造器注入，因为依赖不可变、测试方便，也能在对象创建时暴露缺失依赖；字段注入虽然写得少，但会隐藏依赖关系。

Bean（Spring Bean）是由 Spring 容器管理的对象。BeanDefinition 是 Bean 的元数据，包含类名、作用域、初始化方式和依赖关系。ApplicationContext 是常用容器入口，负责加载配置、创建 Bean、发布事件和管理资源。作用域（Scope）常见有 singleton 和 prototype；Web 环境还有 request、session 等。

#### 试一试

```java
import org.springframework.stereotype.Service; // 声明服务组件
import org.springframework.context.annotation.ComponentScan; // 开启组件扫描
import org.springframework.context.annotation.AnnotationConfigApplicationContext; // 注解容器
import org.springframework.context.annotation.Configuration; // 配置类注解

interface PayClient { // 定义支付接口
  String pay(int cents); // 声明支付方法
} // 结束接口

@Service // 注册为 Bean
class MockPayClient implements PayClient { // 模拟支付实现
  public String pay(int cents) { // 实现支付
    return "paid " + cents; // 返回支付结果
  } // 结束方法
} // 结束类

@Service // 注册订单服务
class OrderService { // 订单服务
  private final PayClient payClient; // 保存依赖
  OrderService(PayClient payClient) { // 构造器注入
    this.payClient = payClient; // 保存注入对象
  } // 结束构造器
  String create() { // 创建订单
    return payClient.pay(100); // 调用支付
  } // 结束方法
} // 结束类

@Configuration // 配置类
@ComponentScan // 扫描当前包
class AppConfig { // 空配置类
} // 结束配置类

public class IocDemo { // 演示入口
  public static void main(String[] args) { // 主方法
    var ctx = new AnnotationConfigApplicationContext(AppConfig.class); // 创建容器
    System.out.println(ctx.getBean(OrderService.class).create()); // 输出订单结果
    ctx.close(); // 关闭容器
  } // 结束主方法
} // 结束类
```

预期效果：输出 `paid 100`。在真实项目中，`MockPayClient` 可以替换为支付宝、微信或内部网关实现，`OrderService` 不需要改业务代码。

#### ⚠️ 常见坑

- **坑 1：组件扫描范围不对** — `@ComponentScan` 默认扫描配置类所在包及子包；配置类放错位置会导致 Bean 找不到。
- **坑 2：同一接口多个实现没有指定名称** — 容器不知道注入哪个 Bean 时会报错；可用 `@Primary` 或 `@Qualifier` 明确选择。
- **坑 3：在 Bean 内手动 new 依赖** — 这样绕开容器，事务、AOP、配置属性和测试替换都会失效；应通过构造器注入。

#### 进阶说明

IOC 还包括生命周期回调、BeanPostProcessor、FactoryBean、条件装配和事件发布。初学者先掌握“对象交给容器、依赖由构造器声明、实现可替换”即可；后续学习 SpringBoot 自动配置时，本质仍是在批量注册和条件选择 Bean。

## 3. AOP 面向切面编程

> 💡 **为什么需要 AOP？**

日志、鉴权、性能计时、事务开启和异常转换经常散落在许多业务方法前后。面向切面编程（Aspect Oriented Programming, AOP）把这些横切逻辑从业务代码中抽出来，在指定连接点（Join Point）统一执行，让业务方法只表达业务意图。

#### 怎么用

Spring AOP 默认基于代理（Proxy）实现。切面（Aspect）是一组横切逻辑，通知（Advice）表示“什么时候执行”，切点（Pointcut）表示“拦截哪些方法”。常用通知有前置通知（Before）、返回通知（AfterReturning）、异常通知（AfterThrowing）、后置通知（After）和环绕通知（Around）。入门时优先理解环绕通知，因为它能在方法执行前后计时、捕获异常并决定是否继续调用。

Spring AOP 只拦截 Spring Bean 的方法调用，且通常拦截 public 方法。类内部 `this.method()` 自调用不会经过代理，这是很多事务和日志不生效的根源。

#### 试一试

```java
import org.aspectj.lang.ProceedingJoinPoint; // 环绕通知参数
import org.aspectj.lang.annotation.Around; // 环绕通知注解
import org.aspectj.lang.annotation.Aspect; // 切面注解
import org.springframework.stereotype.Component; // 注册组件

@Aspect // 声明切面
@Component // 交给 Spring 容器
class CostAspect { // 统计耗时切面
  @Around("execution(* *..OrderService.*(..))") // 匹配 OrderService 方法
  public Object logCost(ProceedingJoinPoint pjp) throws Throwable { // 环绕通知
    long start = System.currentTimeMillis(); // 记录开始时间
    Object result = pjp.proceed(); // 执行业务方法
    long cost = System.currentTimeMillis() - start; // 计算耗时
    System.out.println("cost=" + cost); // 输出耗时
    return result; // 返回业务结果
  } // 结束通知
} // 结束切面
```

预期效果：调用 `OrderService` 的方法后，业务结果正常返回，同时控制台多输出类似 `cost=3` 的耗时日志。实际运行还需要引入 `spring-aop` 和 `aspectjweaver`，并开启 `@EnableAspectJAutoProxy` 或使用 SpringBoot AOP 自动配置。

#### ⚠️ 常见坑

- **坑 1：切点表达式过宽** — `execution(* *(..))` 会拦截过多方法，排查困难；应按包名、注解或服务层命名精确匹配。
- **坑 2：自调用导致切面不执行** — 同一个 Bean 内部 `this.save()` 不经过代理；可拆到另一个 Bean，或通过代理对象调用。
- **坑 3：忘记返回 `proceed()` 结果** — 环绕通知不返回业务结果会让调用方拿到 `null`；应保持返回值一致。

#### 进阶说明

AOP 的代理分 JDK 动态代理和 CGLIB 代理。接口代理适合面向接口编程，CGLIB 可代理普通类但对 final 类和 final 方法有限制。事务管理、缓存、异步调用等 Spring 功能都大量依赖代理思想。

## 4. 声明式事务

> 💡 **为什么需要事务？**

一次下单可能同时写订单表、扣库存、记录流水，只成功一半会造成脏数据。事务（Transaction）把多个数据库操作放入一个原子单元中，要么全部提交，要么全部回滚；Spring 声明式事务用注解表达边界，避免在每个方法里手写提交和回滚代码。

#### 怎么用

最常见写法是在服务层 public 方法上加 `@Transactional`。Spring 会通过事务管理器（PlatformTransactionManager）开启、提交或回滚事务。默认情况下，运行时异常（RuntimeException）和 Error 会触发回滚，受检异常（Checked Exception）不会自动回滚；需要时用 `rollbackFor = Exception.class` 明确配置。

事务传播行为（Propagation）决定已有事务和新方法之间的关系。`REQUIRED` 是默认值，表示有事务就加入，没有就新建；`REQUIRES_NEW` 表示挂起外层事务并创建新事务；`SUPPORTS` 表示有则加入、没有也可运行。隔离级别（Isolation）用于处理脏读、不可重复读和幻读，通常由数据库默认级别决定。

#### 试一试

```java
import org.springframework.stereotype.Service; // 服务注解
import org.springframework.transaction.annotation.Transactional; // 事务注解

@Service // 注册服务 Bean
class AccountService { // 账户服务
  private final AccountMapper mapper; // 数据访问依赖
  AccountService(AccountMapper mapper) { // 构造器注入
    this.mapper = mapper; // 保存依赖
  } // 结束构造器

  @Transactional(rollbackFor = Exception.class) // 声明事务边界
  public void transfer(long from, long to, int money) throws Exception { // 转账方法
    mapper.decrease(from, money); // 扣出账账户
    mapper.increase(to, money); // 增收入账账户
    if (money <= 0) { // 校验金额
      throw new Exception("bad money"); // 触发受检异常
    } // 结束判断
  } // 结束方法
} // 结束类
```

预期效果：`decrease` 和 `increase` 在同一个事务中执行；当金额非法抛出异常时，因为设置了 `rollbackFor = Exception.class`，两条更新都会回滚。

#### ⚠️ 常见坑

- **坑 1：把事务加在 private 方法上** — Spring 代理通常拦截 public 方法；private 方法不会形成事务边界。
- **坑 2：捕获异常后不再抛出** — Spring 看不到异常就会提交事务；如果要吞掉异常，需要手动标记回滚或重新抛出。
- **坑 3：数据库引擎不支持事务** — MySQL MyISAM 不支持事务；业务表应使用 InnoDB，并确认连接池未开启错误的自动提交策略。

#### 进阶说明

事务不是越大越好。事务中包含远程调用、文件上传或长时间计算，会占用连接和锁，降低并发能力。实际开发中应把事务边界放在服务层，尽量只包住数据库写操作，并用唯一约束、乐观锁或幂等表配合处理并发。

## 5. 配置方式、资源与容器扩展

> 💡 **为什么需要掌握配置方式？**

真实项目会混合 XML、注解、Java 配置和外部配置文件。只会一种写法时，维护老项目会看不懂 XML，写新项目又可能滥用注解；理解配置方式能帮助你在 SpringMVC、MyBatis 和 SpringBoot 中快速定位 Bean 来源。

#### 怎么用

Spring 5 支持 XML 配置、注解扫描和 Java 配置。XML 适合老项目和集中声明；注解适合业务类；Java 配置适合第三方库对象、条件判断和显式装配。常见资源抽象（Resource）可以读取 classpath、文件系统和 URL；环境抽象（Environment）可以读取 profile 和属性。补充来源：Spring 官方 Core Technologies 大纲包含 IOC 容器、资源、校验、数据绑定、类型转换、SpEL 和 AOP。

#### 试一试

```xml
<beans xmlns="http://www.springframework.org/schema/beans"> <!-- 声明 Bean 根节点 -->
  <bean id="clock" class="java.time.Clock" factory-method="systemUTC"/> <!-- 注册 UTC 时钟 -->
</beans> <!-- 结束配置 -->
```

```java
import java.time.Clock; // 导入时钟类
import org.springframework.context.support.ClassPathXmlApplicationContext; // XML 容器

public class XmlConfigDemo { // XML 配置演示
  public static void main(String[] args) { // 程序入口
    var ctx = new ClassPathXmlApplicationContext("beans.xml"); // 读取 classpath 配置
    System.out.println(ctx.getBean("clock", Clock.class).getZone()); // 输出时区
    ctx.close(); // 关闭容器
  } // 结束入口
} // 结束类
```

预期效果：输出 `Z` 或 `UTC` 相关时区信息，说明 XML 中定义的 Bean 被容器加载。

#### ⚠️ 常见坑

- **坑 1：XML 和注解重复注册同名 Bean** — 会覆盖或冲突；应统一命名策略，并在配置中明确是否允许覆盖。
- **坑 2：配置类没有被扫描** — `@Configuration` 本身也要成为 Bean；它不在扫描范围内时，内部 `@Bean` 不会生效。
- **坑 3：把业务参数写死在代码里** — 环境差异会导致改包重发；应放入 properties、YAML、环境变量或配置中心。

#### 进阶说明

配置方式没有绝对优劣。老系统保留 XML 是合理的；新业务用注解和 Java 配置更自然；SpringBoot 自动配置则是在条件注解基础上批量注册默认 Bean。学习时要能追踪“这个 Bean 从哪里来、什么时候创建、为什么被选中”。

## 6. Bean 生命周期

> 💡 **为什么需要 Bean 生命周期？**

数据库连接池、线程池、消息客户端和本地缓存都需要在应用启动时初始化，在应用关闭时释放资源。如果不知道 Bean 生命周期（Bean Lifecycle），就容易把初始化逻辑写在构造器里、把清理逻辑遗忘在角落，最终出现启动顺序混乱、资源泄漏或测试环境无法关闭的问题。

#### 怎么用

Spring 创建 Bean 的大致顺序是：读取 BeanDefinition，实例化对象，填充依赖，执行 Aware 回调，执行 BeanPostProcessor 前置处理，执行初始化方法，再执行 BeanPostProcessor 后置处理，最后进入可用状态。销毁时会调用 `@PreDestroy`、`DisposableBean` 或配置的 destroy 方法。入门阶段不用背每个扩展点，但要知道“构造器只负责建立对象，初始化方法负责依赖就绪后的准备，销毁方法负责释放外部资源”。

常用做法是使用 `@PostConstruct` 和 `@PreDestroy`。如果是 Spring 5，注解通常来自 `javax.annotation`；如果是 Spring 6，注解来自 `jakarta.annotation`。这正好体现了 Spring 5 到 Spring 6 的命名空间迁移成本。对第三方类，无法修改源码时可以在 `@Bean(initMethod = "...", destroyMethod = "...")` 中声明初始化和销毁方法。

#### 试一试

```java
import jakarta.annotation.PostConstruct; // 初始化回调注解
import jakarta.annotation.PreDestroy; // 销毁回调注解
import org.springframework.stereotype.Component; // 注册组件

@Component // 交给容器管理
class LocalCacheHolder { // 本地缓存持有者
  @PostConstruct // 依赖注入完成后执行
  void init() { // 初始化方法
    System.out.println("cache warm up"); // 输出初始化提示
  } // 结束初始化

  @PreDestroy // 容器关闭前执行
  void close() { // 销毁方法
    System.out.println("cache closed"); // 输出关闭提示
  } // 结束销毁
} // 结束类
```

预期效果：容器启动时输出 `cache warm up`，容器关闭时输出 `cache closed`。Spring 5 项目若使用 Java 8/11，常见导入为 `javax.annotation.PostConstruct`。

#### ⚠️ 常见坑

- **坑 1：在构造器里访问尚未注入的依赖** — 字段注入发生在构造器之后，构造器里访问可能为空；推荐构造器注入或把依赖就绪后的逻辑放入初始化方法。
- **坑 2：初始化方法做慢操作** — 容器启动会被阻塞；耗时预热要评估是否异步、是否可失败、是否影响健康检查。
- **坑 3：销毁方法依赖外部顺序** — 多个资源关闭顺序不清会报错；对强顺序资源可拆分 Bean 或用 SmartLifecycle 控制阶段。

#### 进阶说明

BeanPostProcessor 是 Spring 扩展能力的关键，AOP 代理、`@Autowired` 处理、配置绑定都与它有关。初学者不需要马上编写复杂后处理器，但要知道“最终注入到业务类的对象可能已经被后处理器包装成代理对象”。

## 7. Bean 作用域与环境配置

> 💡 **为什么需要作用域和环境配置？**

用户请求对象、单例服务、临时计算对象和会话数据的生命周期不同，不能都按同一种方式管理。环境配置（Profile and Properties）则解决开发、测试、生产连接不同数据库和外部服务的问题，避免把环境差异写死在代码里。

#### 怎么用

默认作用域是单例（singleton），整个容器只有一个实例，适合无状态服务、配置类和客户端对象。原型（prototype）每次获取创建新实例，适合短生命周期、有状态对象，但容器不负责完整销毁。Web 环境还有 request、session、application 等作用域。选择作用域时要问两个问题：这个对象是否保存请求级状态，是否线程安全。大多数 Service 应保持无状态单例。

环境配置通常由 `@Value`、`Environment`、`@ConfigurationProperties` 和 `@Profile` 完成。简单单值可用 `@Value`，成组配置更推荐 `@ConfigurationProperties`。`@Profile("dev")` 可让某个 Bean 只在开发环境注册。不要在业务代码里写 `if (env.equals("prod"))` 到处判断，应该把差异封装到不同 Bean 或配置项中。

#### 试一试

```java
import org.springframework.context.annotation.Bean; // Bean 注解
import org.springframework.context.annotation.Configuration; // 配置类注解
import org.springframework.context.annotation.Profile; // 环境注解

@Configuration // 声明配置类
class MailConfig { // 邮件配置
  @Bean // 注册开发环境 Bean
  @Profile("dev") // 仅 dev 环境生效
  String devMailServer() { // 开发邮件服务器
    return "smtp.dev.local"; // 返回开发地址
  } // 结束方法
} // 结束类
```

预期效果：激活 `dev` profile 时，容器中存在值为 `smtp.dev.local` 的字符串 Bean；未激活时不会注册该 Bean。

#### ⚠️ 常见坑

- **坑 1：单例 Bean 保存用户状态** — 多线程请求会互相覆盖字段；请求数据应放方法参数、局部变量或 request scope。
- **坑 2：prototype 注入 singleton 后以为每次都新建** — 注入动作只发生一次；需要每次新建可使用 ObjectProvider。
- **坑 3：生产环境 profile 配错** — 可能连接测试库或暴露调试端点；部署脚本应显式设置 profile 并记录启动参数。

#### 进阶说明

作用域、生命周期和代理经常一起出现。request scope Bean 注入 singleton Bean 时，Spring 会注入一个作用域代理，运行时再按当前请求找到真实对象。这也是理解“注入对象不一定是原始类实例”的重要例子。

## 8. 编程式事务与声明式事务对比

> 💡 **为什么需要对比两种事务写法？**

大多数业务用 `@Transactional` 足够，但有些场景需要在一个方法中精确控制事务边界，例如先记录审计日志，再开启短事务更新库存，最后调用外部系统。理解编程式事务（Programmatic Transaction）能帮助你判断什么时候声明式事务不够用。

#### 怎么用

声明式事务把边界放在方法级别，代码简洁，适合绝大多数服务层写操作。编程式事务使用 TransactionTemplate 或 PlatformTransactionManager，在代码块中显式执行事务逻辑，适合需要非常细粒度控制的场景。选型原则是：能用声明式就不用编程式；只有当同一个方法里需要多个不同事务边界、需要捕获异常后继续执行、或需要把事务范围缩到很小代码块时，才使用编程式。

#### 试一试

```java
import org.springframework.transaction.support.TransactionTemplate; // 事务模板

class StockService { // 库存服务
  private final TransactionTemplate tx; // 注入事务模板
  private final StockMapper mapper; // 注入 Mapper
  StockService(TransactionTemplate tx, StockMapper mapper) { // 构造器注入
    this.tx = tx; // 保存事务模板
    this.mapper = mapper; // 保存 Mapper
  } // 结束构造器
  void deduct(long skuId) { // 扣库存
    tx.executeWithoutResult(status -> { // 开启事务代码块
      int rows = mapper.deduct(skuId); // 执行扣减 SQL
      if (rows == 0) { status.setRollbackOnly(); } // 无库存时标记回滚
    }); // 结束事务代码块
  } // 结束方法
} // 结束类
```

预期效果：`deduct` 在事务代码块内执行；当影响行数为 0 时，事务被标记回滚。相比 `@Transactional`，这里的事务边界只覆盖 lambda 内部。

#### ⚠️ 常见坑

- **坑 1：为了“高级”滥用编程式事务** — 会让业务代码充满事务细节；普通服务方法仍用声明式事务。
- **坑 2：在事务中调用慢外部接口** — 无论声明式还是编程式都会持有连接和锁；外部调用应尽量放到事务外。
- **坑 3：误解 `REQUIRES_NEW`** — 它会挂起外层事务，新事务提交后即使外层回滚也不会撤销；审计日志可用，核心一致性要谨慎。

#### 进阶说明

事务与数据库隔离级别、锁、连接池和异常传播紧密相关。出现“事务没回滚”时，应同时检查代理是否生效、异常是否被吞、方法可见性、数据库引擎、传播行为和测试是否真的提交。

## 9. 循环依赖与代理边界

> 💡 **为什么需要理解循环依赖？**

项目变大后，订单服务依赖库存服务，库存服务又依赖订单服务，这类循环依赖会让启动失败或让设计边界混乱。Spring 曾能解决部分 setter 注入的单例循环依赖，但构造器循环依赖无法可靠解决；理解它能帮助你从设计上拆开职责，而不是依赖容器“魔法”。

#### 怎么用

循环依赖（Circular Dependency）本质是两个或多个 Bean 创建时互相等待。正确处理方式通常不是打开某个允许循环依赖的开关，而是重新审视模块边界：抽出共同依赖的领域服务、引入事件发布、把查询和命令分离，或把互相调用改成上层编排。构造器注入会更早暴露循环依赖，这是优点，因为它让设计问题在启动期失败。字段注入和 setter 注入可能隐藏问题，直到运行时才暴露。

代理边界也与循环依赖有关。AOP、事务、缓存通常通过代理对象增强 Bean，如果你在初始化阶段过早拿到原始对象，可能导致增强不完整。业务层不要在构造器里启动线程调用自身方法，也不要把 `this` 传给外部组件长期保存。需要跨 Bean 调用增强方法时，应通过容器注入的 Bean 进行协作。

#### 试一试

```java
import org.springframework.context.ApplicationEventPublisher; // 事件发布器
import org.springframework.stereotype.Service; // 服务注解

@Service // 注册订单服务
class OrderCreatedPublisher { // 订单事件发布服务
  private final ApplicationEventPublisher publisher; // 注入事件发布器
  OrderCreatedPublisher(ApplicationEventPublisher publisher) { // 构造器注入
    this.publisher = publisher; // 保存发布器
  } // 结束构造器
  void publish(long orderId) { // 发布订单事件
    publisher.publishEvent(new OrderCreatedEvent(orderId)); // 发送领域事件
  } // 结束方法
} // 结束类

record OrderCreatedEvent(long orderId) { } // 订单创建事件
```

预期效果：订单服务无需直接依赖库存服务，而是发布事件；库存监听器可独立处理扣减或预占逻辑，从而降低循环依赖概率。

#### ⚠️ 常见坑

- **坑 1：用 `@Lazy` 掩盖所有循环依赖** — 它只是延迟创建，并没有改善边界；只有临时兼容旧系统时谨慎使用。
- **坑 2：构造器循环依赖强行改字段注入** — 启动可能通过，但设计问题仍在；应拆分职责或引入事件。
- **坑 3：初始化阶段调用代理方法** — Bean 尚未完全增强，事务或 AOP 可能不生效；初始化只做资源准备，不做业务编排。

#### 进阶说明

循环依赖常常是领域边界不清的信号。与其让服务互相调用，不如区分应用服务、领域服务、基础设施服务，并让高层编排低层，避免低层反向依赖高层。

## 10. Spring 测试支持

> 💡 **为什么需要 Spring 测试支持？**

只靠启动应用手工点接口，无法稳定验证 IOC 装配、事务回滚和 AOP 行为。Spring 测试（Spring Test）能在测试中启动轻量容器，注入真实 Bean，并在测试结束后回滚数据库修改。

#### 怎么用

Spring Framework 提供 TestContext Framework，SpringBoot 提供更方便的 `@SpringBootTest`、`@WebMvcTest`、`@DataJdbcTest` 等测试切片。核心原则是：单元测试不启动容器，集成测试才启动容器；Web 层测试用 MockMvc，持久层测试用测试数据库或 Testcontainers；事务测试默认回滚，避免污染数据库。

#### 试一试

```java
import org.junit.jupiter.api.Test; // 测试注解
import org.springframework.beans.factory.annotation.Autowired; // 注入注解
import org.springframework.boot.test.context.SpringBootTest; // Boot 集成测试

@SpringBootTest // 启动 Spring 测试上下文
class OrderServiceTest { // 订单服务测试
  @Autowired OrderService orderService; // 注入真实服务
  @Test void createOrder() { // 测试创建订单
    System.out.println(orderService.create()); // 输出调用结果
  } // 结束测试
} // 结束类
```

预期效果：测试启动 Spring 容器并注入 `OrderService`；如果 Bean 缺失或依赖装配错误，测试会失败。

#### ⚠️ 常见坑

- **坑 1：所有测试都用 `@SpringBootTest`** — 启动慢且定位不清；能用普通单元测试就不用容器。
- **坑 2：测试依赖真实外部服务** — 不稳定且污染环境；应使用 mock、内存实现或测试容器。
- **坑 3：不知道测试事务会回滚** — 验证数据库结果时可能和手工观察不一致；需要提交时显式调整测试事务。

#### 进阶说明

测试也是学习 Spring 的好方式。通过测试验证“事务何时回滚”“AOP 是否生效”“Bean 是否被替换”，比只看概念更可靠。

## 11. 事件机制与模块解耦

> 💡 **为什么需要事件机制？**

下单成功后可能要扣库存、发优惠券、写审计、发送站内信，如果订单服务直接调用所有后续服务，任何一个服务变慢都会拖慢下单主流程，服务之间也会互相依赖。Spring 事件机制（Application Event）提供一种轻量级的发布订阅方式，让“主业务已经发生”和“后续响应动作”分离，尤其适合学习微服务消息队列之前先理解解耦思想。

#### 怎么用

Spring 容器内置事件发布器，业务代码可以注入 `ApplicationEventPublisher` 发布事件，监听方用 `@EventListener` 接收事件。同步事件默认在同一线程执行，适合同进程内的简单解耦；如果监听动作很慢，可以配合 `@Async` 和线程池异步执行。事件对象应表达已经发生的事实，例如“订单已创建”，而不是命令式地表达“请发短信”。事务场景下，如果只希望数据库提交成功后再执行监听逻辑，可以使用事务事件监听器（Transactional Event Listener），避免事务回滚后仍发送通知。

事件机制和消息队列不同。Spring 事件只在当前 JVM 内传播，应用重启后事件不会保留，也不能跨服务可靠投递；消息队列可以跨进程、可持久化、可重试。选择时看可靠性要求：同应用内扩展点可用 Spring 事件，跨服务或必须最终送达则使用消息队列。

#### 试一试

```java
import org.springframework.context.event.EventListener; // 事件监听注解
import org.springframework.stereotype.Component; // 注册组件

record UserRegisteredEvent(long userId) { } // 定义用户注册事件

@Component // 注册监听器
class CouponListener { // 优惠券监听器
  @EventListener // 监听容器事件
  void onUserRegistered(UserRegisteredEvent event) { // 接收注册事件
    System.out.println("send coupon to " + event.userId()); // 输出发券动作
  } // 结束监听方法
} // 结束类
```

预期效果：当业务代码发布 `new UserRegisteredEvent(7L)` 时，监听器输出 `send coupon to 7`。真实项目中监听器可调用发券服务，但要控制异常和耗时。

#### ⚠️ 常见坑

- **坑 1：把事件当可靠消息队列** — Spring 事件默认不持久化，监听失败不会自动跨进程重试；核心通知应使用 MQ 或本地消息表。
- **坑 2：事件命名像命令** — `SendCouponEvent` 会让发布方知道消费方意图；应改成 `UserRegisteredEvent` 这类事实事件。
- **坑 3：事务未提交就发送外部通知** — 数据回滚后通知已经发出会造成不一致；需要提交后处理时使用事务事件监听。

#### 进阶说明

事件是从单体走向模块化的重要工具。它能降低模块之间的直接依赖，但也会让调用链不再直观，所以关键事件要有日志、监控和失败处理策略。

## 12. 国际化、校验与数据绑定支撑

> 💡 **为什么需要这些支撑能力？**

业务系统不仅要创建对象和执行事务，还要处理参数校验错误、中文英文提示、表单数据绑定和类型转换。Spring Core 提供校验（Validation）、数据绑定（Data Binding）、消息源（MessageSource）和类型转换服务（Conversion Service），这些能力会在 SpringMVC 和 SpringBoot 中反复出现。

#### 怎么用

消息源用于根据语言环境读取不同提示文案，例如中文用户看到“用户名不能为空”，英文用户看到“username must not be blank”。校验通常配合 Bean Validation，在对象字段上声明约束，再由 MVC 或服务层触发。数据绑定负责把外部输入填充到对象属性，类型转换服务负责把字符串转成日期、枚举、数字等类型。初学者要把这些能力理解为“进入业务层之前的输入整理层”，不要在业务方法里到处手写字符串解析和错误文案拼接。

在 SpringBoot 中，很多配置已经自动完成；在纯 Spring 5 项目中，你可能需要显式配置 `LocalValidatorFactoryBean`、`MessageSource` 和转换器。补充来源：Spring 官方 Core Technologies 中的 validation、data binding、type conversion 和 SpEL 大纲。

#### 试一试

```java
import org.springframework.context.MessageSource; // 消息源接口
import java.util.Locale; // 语言环境

class MessageDemo { // 消息源演示
  private final MessageSource source; // 注入消息源
  MessageDemo(MessageSource source) { // 构造器注入
    this.source = source; // 保存消息源
  } // 结束构造器
  String requiredName() { // 获取提示文案
    return source.getMessage("user.name.required", null, Locale.CHINA); // 读取中文消息
  } // 结束方法
} // 结束类
```

预期效果：如果消息文件中配置 `user.name.required=用户名不能为空`，调用 `requiredName()` 返回中文提示。英文环境可读取另一套 messages 文件。

#### ⚠️ 常见坑

- **坑 1：校验错误直接返回英文默认消息** — 用户体验差且不稳定；应通过消息源维护业务可读文案。
- **坑 2：类型转换写在 Controller 里** — 每个接口重复解析日期和枚举；应注册统一转换器或格式化规则。
- **坑 3：业务异常和参数校验混在一起** — 参数非法是输入问题，余额不足是业务问题；错误码和处理位置应区分。

#### 进阶说明

SpringMVC 的参数绑定、SpringBoot 的配置属性绑定、Bean Validation 的错误消息都依赖这些基础能力。先理解它们，后续学习接口开发和配置管理时会少很多“框架自动做了什么”的疑问。

## ✅ 你已经学会了什么

- [ ] 我能说明 Spring 5、Spring 6 在 JDK 与 `javax`/`jakarta` 命名空间上的关系。
- [ ] 我能用 IOC 容器注册 Bean，并通过构造器注入替代手动 `new`。
- [ ] 我理解 Bean、ApplicationContext、作用域和组件扫描的基本意义。
- [ ] 我能用 AOP 抽出日志、耗时统计等横切逻辑，并知道代理和自调用问题。
- [ ] 我能用 `@Transactional` 声明事务边界，并解释传播行为、隔离级别和回滚规则。
- [ ] 我能区分 XML、注解、Java 配置和 SpringBoot 自动配置的适用场景。
- [ ] 我能描述 Bean 生命周期、初始化回调和销毁回调的使用场景。
- [ ] 我能按 singleton、prototype、request 等作用域判断 Bean 是否适合保存状态。
- [ ] 我能在声明式事务和编程式事务之间做基本选型。
- [ ] 我能识别循环依赖和代理边界问题，并用事件或重构降低耦合。
- [ ] 我能使用 Spring 测试支持验证容器装配、事务和 Web 层行为。
- [ ] 我能使用 Spring 事件机制在单体应用内解耦后续动作。
- [ ] 我能理解消息源、校验、数据绑定和类型转换对 SpringMVC/SpringBoot 的支撑作用。

## 📚 延伸阅读

- Spring Framework Reference: https://docs.spring.io/spring-framework/reference/
- Spring Framework Versions: https://github.com/spring-projects/spring-framework/wiki/Spring-Framework-Versions
- 相关知识点：SpringMVC 与 REST 接口开发（见 17），SpringBoot 与安全框架（见 19）
