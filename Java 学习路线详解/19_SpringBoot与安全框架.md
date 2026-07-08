# SpringBoot与安全框架（Spring Boot, Spring Security and Shiro）

> 📌 **适用版本**：Spring Boot 2.7.x 作为旧项目主线；新项目优先 Spring Boot 3/4 与 Java 17+。
> 🎯 **学习优先级**：必学：它决定企业项目如何启动、整合资源、暴露接口并保护认证授权。
> 📖 **前置要求**：建议先看 16_Spring核心IOC、AOP与事务.md 与 17_SpringMVC与REST接口开发.md。

---

## 1. SpringBoot 2 现状与适用范围

> 💡 **为什么需要标注 SpringBoot 2 现状？**

大量线上系统仍运行在 Spring Boot 2，它和 Spring Framework 5、Java 8/11、`javax.*` 生态绑定较深。新项目若继续选择 Boot 2，会面临依赖安全修复、三方库兼容和未来升级成本；维护旧项目则必须理解它的自动配置模型。

#### 怎么用

Spring Boot 2 的价值是“约定优于配置”：通过 starter 依赖、自动配置（Auto Configuration）、内嵌容器和外部化配置，把传统 SpringMVC 项目大量 XML 和样板配置收敛成少量约定。现状上，Spring Boot 2.7.x 已结束开源常规支持，适合维护存量系统、学习旧生态和做迁移评估；新项目通常应选择 Spring Boot 3 或更高版本，接受 Java 17 与 Jakarta 命名空间。

学习 Boot 2 不等于停留在旧版本。你应该掌握 starter、自动配置、配置属性、Actuator、Profile 和打包部署等通用模型，这些模型在 Boot 3/4 中仍延续。补充来源：Spring Boot 官方文档、支持策略和迁移指南。

#### 试一试

```java
import org.springframework.boot.SpringApplication; // Boot 启动器
import org.springframework.boot.autoconfigure.SpringBootApplication; // 组合注解
import org.springframework.web.bind.annotation.GetMapping; // GET 映射
import org.springframework.web.bind.annotation.RestController; // REST 控制器

@SpringBootApplication // 开启组件扫描和自动配置
@RestController // 当前类提供 REST 接口
public class Boot2DemoApplication { // 应用入口
  public static void main(String[] args) { // 主方法
    SpringApplication.run(Boot2DemoApplication.class, args); // 启动应用
  } // 结束主方法

  @GetMapping("/ping") // 映射健康测试
  String ping() { // 处理请求
    return "pong"; // 返回文本
  } // 结束方法
} // 结束类
```

预期效果：启动后访问 `/ping` 返回 `pong`。在 Boot 2 中 Servlet 相关包常见为 `javax.servlet`；Boot 3 迁移后变为 `jakarta.servlet`。

#### ⚠️ 常见坑

- **坑 1：新项目仍默认选 Boot 2** — Boot 2 适合存量维护；新项目优先 Boot 3/4，除非受 JDK、容器或三方库限制。
- **坑 2：升级只改 Boot 版本** — Boot 2 到 Boot 3 是生态迁移，要同步检查 Spring Security、Hibernate、Servlet 容器和 `javax` 包名。
- **坑 3：以为自动配置不可控** — 自动配置可通过条件注解、配置属性、排除项和自定义 Bean 调整。

#### 进阶说明

维护 Boot 2 项目时，应建立依赖清单和迁移路线：先升级到最新 2.7.x，再处理弃用 API、测试覆盖、JDK 基线，最后迁移到 Boot 3+。

## 2. 常用注解

> 💡 **为什么需要常用注解？**

SpringBoot 项目中，大部分功能通过注解表达入口、配置、依赖、接口和任务。理解注解含义，才能看懂一个类为什么会被加载、一个配置为什么生效、一个接口为什么能被访问。

#### 怎么用

`@SpringBootApplication` 是组合注解，包含自动配置、组件扫描和配置声明。`@RestController`、`@RequestMapping`、`@Service`、`@Repository`、`@Configuration`、`@Bean` 来自 Spring 核心和 MVC。Boot 常用注解还包括 `@ConfigurationProperties` 绑定配置、`@ConditionalOn...` 条件装配、`@EnableScheduling` 启用定时任务、`@Profile` 区分环境。

注解不是越多越好。类职责明确时，注解自然少而清楚；一个类同时承担配置、控制器、业务和数据访问，往往说明边界混乱。

#### 试一试

```java
import org.springframework.boot.context.properties.ConfigurationProperties; // 配置绑定
import org.springframework.stereotype.Component; // 注册组件

@Component // 注册为 Spring Bean
@ConfigurationProperties(prefix = "app.mail") // 绑定 app.mail 前缀
class MailProperties { // 邮件配置类
  private String host; // 邮件服务器地址
  public String getHost() { return host; } // 读取地址
  public void setHost(String host) { this.host = host; } // 设置地址
} // 结束配置类
```

```yaml
app: # 应用配置
  mail: # 邮件配置
    host: smtp.example.com # 邮件服务器地址
```

预期效果：容器启动后，`MailProperties.host` 的值为 `smtp.example.com`。

#### ⚠️ 常见坑

- **坑 1：配置类未注册为 Bean** — `@ConfigurationProperties` 不会凭空生效；要配合 `@Component` 或启用扫描。
- **坑 2：组件扫描范围太窄** — 启动类包路径放错会导致 Service 或 Controller 不加载。
- **坑 3：条件注解判断错误** — 自定义 Bean 可能覆盖自动配置；启动日志和条件报告能帮助定位。

#### 进阶说明

Boot 的自动配置大量使用条件注解。读懂 `@ConditionalOnClass`、`@ConditionalOnMissingBean` 和 `@ConditionalOnProperty` 后，就能解释为什么引入某个 starter 后功能自动出现。

## 3. 资源整合

> 💡 **为什么需要资源整合？**

业务应用不只处理 HTTP，还要连接数据库、Redis、消息队列、文件存储和外部接口。SpringBoot 用 starter 和自动配置把资源整合成统一 Bean，降低手工配置成本。

#### 怎么用

整合资源通常分三步：引入 starter，写配置属性，注入模板或客户端。数据库使用 `spring-boot-starter-jdbc`、MyBatis starter 或 JPA starter；缓存使用 Redis starter；Web 使用 `starter-web`；安全使用 `starter-security`。配置应按环境分离，开发、测试、生产使用不同 profile。

#### 试一试

```yaml
spring: # Spring 配置根节点
  datasource: # 数据源配置
    url: jdbc:mysql://localhost:3306/demo # 数据库连接地址
    username: root # 数据库用户名
    password: root # 数据库密码
  profiles: # 环境配置
    active: dev # 激活 dev 环境
```

预期效果：引入 JDBC 或 MyBatis starter 后，Boot 自动创建数据源 Bean；激活 `dev` 后会读取对应环境配置。

#### ⚠️ 常见坑

- **坑 1：配置写死在代码** — 环境切换需要重新编译；应使用 YAML、环境变量或配置中心。
- **坑 2：starter 版本手动乱配** — Boot 通过依赖管理统一版本；除非有明确原因，不要随意覆盖核心依赖版本。
- **坑 3：生产密码提交到仓库** — 敏感配置应通过密钥管理、环境变量或部署平台注入。

#### 进阶说明

资源整合要配合连接池、超时、重试、熔断和监控。能连接成功只是第一步，稳定运行还要看资源耗尽、慢查询、连接泄漏和故障降级。

## 4. 高级特性与本地热部署

> 💡 **为什么需要高级特性？**

项目上线后需要健康检查、指标、配置分环境、优雅停机、日志级别调整和快速开发反馈。SpringBoot 的高级特性让应用更易运维，也让本地开发更高效。

#### 怎么用

常用高级特性包括 Actuator、Profile、外部化配置、自动配置报告、任务调度、异步执行、应用事件和自定义 starter。本地热部署常用 Spring Boot DevTools，它会在 classpath 变更时触发快速重启；IDE 自动编译开启后效果更明显。DevTools 只适合开发环境，不应打进生产镜像。

#### 试一试

```xml
<dependency> <!-- 声明 Maven 依赖 -->
  <groupId>org.springframework.boot</groupId> <!-- Spring Boot 组织 -->
  <artifactId>spring-boot-devtools</artifactId> <!-- 热部署工具 -->
  <optional>true</optional> <!-- 不向下传递依赖 -->
</dependency> <!-- 结束依赖 -->
```

预期效果：本地修改类并重新编译后，应用自动快速重启。生产打包时不要依赖 DevTools。

#### ⚠️ 常见坑

- **坑 1：把 DevTools 带到生产** — 它面向开发体验，生产环境应禁用。
- **坑 2：Actuator 暴露过多端点** — `/env`、`/heapdump` 等可能泄露敏感信息；生产只开放必要端点并加认证。
- **坑 3：Profile 命名混乱** — `dev`、`test`、`prod` 要有明确配置边界，避免生产误用测试配置。

#### 进阶说明

高级特性要服务可观测性。健康检查、指标、日志、链路追踪和配置变更记录应形成统一运维视图，而不是散落在各模块。

## 5. Spring Security 用户认证

> 💡 **为什么需要 Spring Security 认证？**

接口需要确认“你是谁”。用户认证（Authentication）负责验证用户名密码、短信、Token 或第三方登录凭证，防止匿名或伪造身份访问受保护资源。

#### 怎么用

Spring Security 由过滤器链（Security Filter Chain）驱动。认证常见组件包括 `UserDetailsService`、`PasswordEncoder`、AuthenticationManager 和 SecurityContext。入门时先理解：请求进入过滤器链，提取凭证，调用认证逻辑，认证成功后把用户身份放入安全上下文。

密码必须使用单向哈希，如 BCrypt。不要明文存储密码，也不要自己设计加密算法。前后端分离项目常见 Session、JWT 或 OAuth2 方案；选择取决于是否需要服务端会话、单点登录和第三方授权。

#### 试一试

```java
import org.springframework.context.annotation.Bean; // Bean 注解
import org.springframework.security.core.userdetails.User; // 用户构造器
import org.springframework.security.core.userdetails.UserDetailsService; // 用户服务
import org.springframework.security.provisioning.InMemoryUserDetailsManager; // 内存用户实现

class SecurityUserConfig { // 安全配置类
  @Bean // 注册用户服务
  UserDetailsService users() { // 创建内存用户
    var user = User.withUsername("tom") // 设置用户名
      .password("{noop}123456") // 示例明文密码标识
      .roles("USER") // 设置角色
      .build(); // 构建用户
    return new InMemoryUserDetailsManager(user); // 返回内存用户管理器
  } // 结束方法
} // 结束类
```

预期效果：开发环境可用用户名 `tom`、密码 `123456` 登录。生产必须替换为数据库用户和 BCrypt 密码。

#### ⚠️ 常见坑

- **坑 1：生产使用 `{noop}`** — 它表示不加密，仅适合演示；生产必须使用 BCrypt 等哈希。
- **坑 2：认证和授权混淆** — 认证回答“你是谁”，授权回答“你能做什么”；代码和错误提示要区分。
- **坑 3：JWT 不设置过期和撤销策略** — Token 泄漏后风险很高；要设计过期、刷新、黑名单或版本号机制。

#### 进阶说明

Spring Security 5.7 后推荐使用组件化 `SecurityFilterChain` 配置，逐步减少继承旧的 `WebSecurityConfigurerAdapter`。Boot 2 老项目可能仍使用旧写法，维护时要能识别并规划迁移。

## 6. 权限管理

> 💡 **为什么需要权限管理？**

登录成功只能说明用户身份可信，不代表可以删除订单、审批退款或查看工资。权限管理（Authorization）按角色、权限、资源和数据范围控制访问，避免越权。

#### 怎么用

常见模型有基于角色的访问控制（Role-Based Access Control, RBAC）和基于属性的访问控制（Attribute-Based Access Control, ABAC）。Spring Security 可以在 URL 层配置访问规则，也可以用方法级注解如 `@PreAuthorize`。URL 层适合粗粒度保护，方法级适合业务语义权限，数据权限需要在查询条件或数据访问层补充。

#### 试一试

```java
import org.springframework.security.access.prepost.PreAuthorize; // 方法授权注解
import org.springframework.web.bind.annotation.DeleteMapping; // 删除映射
import org.springframework.web.bind.annotation.PathVariable; // 路径变量
import org.springframework.web.bind.annotation.RestController; // REST 控制器

@RestController // 声明控制器
class AdminOrderController { // 管理端订单控制器
  @DeleteMapping("/admin/orders/{id}") // 删除订单接口
  @PreAuthorize("hasRole('ADMIN')") // 仅管理员可访问
  String delete(@PathVariable long id) { // 删除方法
    return "deleted " + id; // 返回删除结果
  } // 结束方法
} // 结束类
```

预期效果：拥有 `ADMIN` 角色的用户可以访问删除接口，普通用户访问会被拒绝。实际项目需启用方法安全配置。

#### ⚠️ 常见坑

- **坑 1：只在前端隐藏按钮** — 前端控制不能替代后端授权；接口必须再次校验。
- **坑 2：角色粒度过粗** — 所有人都是 ADMIN 会失去控制；应拆分菜单、按钮、接口和数据范围。
- **坑 3：忽略数据权限** — 用户有“查看订单”权限，不代表能看所有订单；查询条件要限制租户、部门或归属人。

#### 进阶说明

复杂权限系统通常需要用户、角色、权限、资源、组织、租户和审计日志。Spring Security 提供执行框架，权限模型仍要根据业务设计。

## 7. Shiro 现状与适用范围

> 💡 **为什么需要了解 Shiro？**

Apache Shiro 曾经在许多传统 Java Web 项目中用于认证、授权、会话和加密。学习它有助于维护老系统，但新 SpringBoot 项目通常优先 Spring Security，因为后者与 Spring 生态、OAuth2、方法安全和现代配置集成更紧密。

#### 怎么用

Shiro 的核心概念包括 Subject、SecurityManager、Realm、SessionManager 和权限字符串。Subject 表示当前用户，Realm 负责从数据库等数据源读取身份和权限。适用范围上，Shiro 仍可用于轻量级、非 Spring 深度绑定或存量项目；若项目已全面使用 SpringBoot、OAuth2、资源服务器和方法授权，Spring Security 更合适。

现状说明：Shiro 仍是 Apache 项目并有维护版本，但在 SpringBoot 主流企业项目中热度和生态集成度低于 Spring Security。是否删除 Shiro 学习项应由学习路线维护者决定；本文件保留并标注适用边界。补充来源：Apache Shiro 官方文档。

#### 试一试

```java
import org.apache.shiro.SecurityUtils; // Shiro 安全工具
import org.apache.shiro.authc.UsernamePasswordToken; // 用户名密码令牌
import org.apache.shiro.subject.Subject; // 当前主体

class ShiroLoginDemo { // Shiro 登录示例
  void login(String username, String password) { // 登录方法
    Subject subject = SecurityUtils.getSubject(); // 获取当前用户主体
    var token = new UsernamePasswordToken(username, password); // 创建登录令牌
    subject.login(token); // 提交给 Realm 认证
    System.out.println(subject.isAuthenticated()); // 输出认证状态
  } // 结束方法
} // 结束类
```

预期效果：Realm 校验通过后，`subject.isAuthenticated()` 输出 `true`。实际运行需配置 Shiro SecurityManager 和 Realm。

#### ⚠️ 常见坑

- **坑 1：新 Boot 项目盲目选择 Shiro** — 如果需要 OAuth2、JWT 资源服务器、细粒度方法安全，Spring Security 生态更完整。
- **坑 2：权限字符串无规范** — `user:add`、`user:create` 混用会失控；团队要统一资源和动作命名。
- **坑 3：会话和前后端分离冲突** — Shiro 传统 Session 模型与无状态 API 需要额外设计。

#### 进阶说明

Shiro 和 Spring Security 的横向选择：存量 Shiro 系统继续维护即可；简单后台且团队熟悉 Shiro 可保留；新 SpringBoot 项目、安全合规要求高或需要 OAuth2/OIDC 时优先 Spring Security。

## 8. 自动配置原理

> 💡 **为什么需要自动配置原理？**

SpringBoot 的便利来自自动配置，但排查问题时你必须知道“为什么这个 Bean 出现了”“为什么我的配置没有生效”“为什么引入依赖后行为改变”。自动配置（Auto Configuration）原理能帮助你从黑盒使用进入可解释维护。

#### 怎么用

Boot 2 中，自动配置类主要通过 `spring.factories` 声明，由 `@EnableAutoConfiguration` 加载。自动配置类内部使用条件注解，例如类路径存在某个类才生效、容器缺少某个 Bean 才注册默认 Bean、某个配置属性开启才启用功能。你可以通过提供自己的 Bean 覆盖默认 Bean，也可以通过 `exclude` 排除某个自动配置。

排查自动配置时，优先看三件事：starter 是否引入了相关类，配置属性是否写对，容器中是否已有同类型 Bean。SpringBoot Actuator 或启动参数可以输出条件评估报告，帮助判断每个自动配置为什么匹配或不匹配。

#### 试一试

```java
import org.springframework.boot.autoconfigure.SpringBootApplication; // Boot 应用注解
import org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration; // 数据源自动配置

@SpringBootApplication(exclude = DataSourceAutoConfiguration.class) // 排除数据源自动配置
class NoDbApplication { // 无数据库应用
  public static void main(String[] args) { // 主方法
    org.springframework.boot.SpringApplication.run(NoDbApplication.class, args); // 启动应用
  } // 结束启动
} // 结束类
```

预期效果：即使 classpath 中存在部分 JDBC 依赖，也不会创建默认 DataSource。适用于确实不需要数据库的服务。

#### ⚠️ 常见坑

- **坑 1：为了解决报错随意 exclude** — 可能掩盖配置错误；应先确认为什么自动配置触发。
- **坑 2：自定义 Bean 名称或类型不匹配** — `@ConditionalOnMissingBean` 按类型判断居多；覆盖默认配置要提供正确类型。
- **坑 3：不了解 starter 带来的传递依赖** — 引入一个 starter 可能触发多组自动配置；用依赖树确认来源。

#### 进阶说明

Boot 3 自动配置声明机制改为新的 imports 文件，但“条件装配、默认 Bean、用户 Bean 优先”的思想不变。掌握 Boot 2 原理后迁移到 Boot 3 主要是适配声明文件、包名和弃用 API。

## 9. 外部化配置与配置优先级

> 💡 **为什么需要配置优先级？**

同一个配置项可能出现在 `application.yml`、环境变量、命令行参数、配置中心和测试配置中。不了解优先级时，线上实际值和你看到的文件值可能不同，导致连接错库、日志级别错误或安全配置失效。

#### 怎么用

SpringBoot 支持多种配置来源：默认配置文件、profile 配置、环境变量、系统属性、命令行参数等。一般来说，越靠近运行时的配置优先级越高。团队应约定哪些配置写入仓库，哪些通过部署环境注入，哪些由配置中心管理。敏感信息不要进入 Git，生产关键参数要在启动日志或配置审计中可追踪但需脱敏。

#### 试一试

```yaml
server: # Web 服务配置
  port: 8080 # 默认端口

spring: # Spring 配置
  profiles: # profile 配置
    active: dev # 激活开发环境
```

```powershell
java -jar app.jar --server.port=9090 # 命令行覆盖配置端口
```

预期效果：虽然 YAML 中端口是 8080，但命令行参数优先，应用最终监听 9090。

#### ⚠️ 常见坑

- **坑 1：配置散落无人治理** — 多个地方定义同一键，排查困难；应建立配置清单。
- **坑 2：把密钥写入 profile 文件** — 文件会进仓库或镜像；密钥应由安全系统注入。
- **坑 3：测试配置污染生产** — profile 激活方式必须由部署环境明确控制。

#### 进阶说明

配置治理要配合变更审计。对数据库地址、开关、限流阈值、安全策略等关键配置，建议记录谁在何时修改，并能快速回滚。

## 10. JWT、OAuth2 与会话选型

> 💡 **为什么需要认证方案选型？**

登录成功后，系统要在后续请求中识别用户。Session、JWT、OAuth2/OIDC 各有边界，选错会带来扩展性、安全性和运维成本问题。

#### 怎么用

Session 由服务端保存登录状态，适合传统后台和需要服务端强控制的系统；集群下要共享会话或使用粘性会话。JWT（JSON Web Token）把用户声明放在签名 Token 中，适合无状态 API，但撤销和泄漏处理更复杂。OAuth2 是授权框架，OIDC 在其上提供身份认证，适合第三方登录、统一身份中心和资源服务器。

Spring Security 对三者都有支持。简单后台可以 Session；移动端或前后端分离可用短期 Access Token 加 Refresh Token；企业单点登录优先接入 OAuth2/OIDC 身份提供方。不要把 JWT 当成“加密的 Session”，它通常只是签名，不应放敏感明文。

#### 试一试

```yaml
spring: # Spring 配置
  security: # 安全配置
    oauth2: # OAuth2 配置
      resourceserver: # 资源服务器
        jwt: # JWT 校验
          issuer-uri: https://id.example.com/realms/demo # 身份提供方地址
```

预期效果：资源服务器会根据 issuer 元数据校验 JWT。真实项目还要配置依赖、权限映射和异常处理。

#### ⚠️ 常见坑

- **坑 1：JWT 永不过期** — 一旦泄漏长期有效；应设置较短过期和刷新机制。
- **坑 2：Token 放 LocalStorage 且无防护** — XSS 风险高；前端存储策略要结合安全模型。
- **坑 3：OAuth2 概念混淆** — 授权码、客户端、资源服务器、授权服务器职责不同；不要把密码模式当默认方案。

#### 进阶说明

安全方案要从威胁模型出发。后台管理、开放 API、移动 App、内部服务调用的风险不同，认证方式、Token 生命周期、权限粒度和审计要求也不同。

## 11. Actuator 监控与健康检查

> 💡 **为什么需要 Actuator？**

应用能启动不代表可用，线上还需要知道数据库是否连通、磁盘是否足够、线程是否耗尽、接口是否变慢。Spring Boot Actuator 提供健康检查（Health Check）、指标（Metrics）、环境信息和管理端点，是服务接入监控和容器编排的基础。

#### 怎么用

引入 `spring-boot-starter-actuator` 后，常用端点有 `/actuator/health`、`/actuator/metrics`、`/actuator/info`。生产环境应只暴露必要端点，敏感端点必须加认证或只在内网访问。健康检查要区分存活（liveness）和就绪（readiness）：存活表示进程是否应该重启，就绪表示是否可以接收流量。把所有外部依赖都放进存活检查，可能导致短暂数据库抖动时应用被错误重启。

#### 试一试

```yaml
management: # Actuator 管理配置
  endpoints: # 端点配置
    web: # Web 暴露配置
      exposure: # 暴露范围
        include: health,info,metrics # 只暴露必要端点
  endpoint: # 单个端点配置
    health: # 健康端点
      show-details: never # 生产不显示详细信息
```

预期效果：访问 `/actuator/health` 可看到健康状态，访问未暴露端点会被拒绝或不存在。

#### ⚠️ 常见坑

- **坑 1：暴露全部端点** — `/env`、`/configprops` 可能泄露敏感配置；生产只暴露必要端点。
- **坑 2：健康检查过重** — 每次检查都查复杂 SQL 会增加压力；健康检查应轻量、快速、可控。
- **坑 3：把 readiness 和 liveness 混用** — 依赖短暂故障不一定要重启应用；就绪失败通常只是摘流量。

#### 进阶说明

Actuator 通常与 Prometheus、Grafana、日志平台和链路追踪结合使用。它不是完整监控系统，但提供了统一采集入口。

## 12. 方法安全、CSRF 与 CORS

> 💡 **为什么需要理解这些安全细节？**

很多安全问题不是登录失败，而是登录后越权、跨站请求伪造、跨域配置过宽。方法安全（Method Security）、跨站请求伪造防护（Cross-Site Request Forgery, CSRF）和跨域资源共享（CORS）是 Spring Security 项目中最常见的配置点。

#### 怎么用

方法安全用 `@PreAuthorize`、`@PostAuthorize` 等注解保护服务或控制器方法，适合表达业务权限。CSRF 主要防止浏览器自动携带 Cookie 时被恶意站点伪造请求；传统表单和 Session 登录通常应开启，纯 Token API 可根据威胁模型关闭。CORS 决定哪些前端域名可以调用接口，应在安全配置或 MVC 配置中统一声明。

#### 试一试

```java
import org.springframework.security.access.prepost.PreAuthorize; // 权限表达式
import org.springframework.stereotype.Service; // 服务注解

@Service // 注册服务
class SalaryService { // 薪资服务
  @PreAuthorize("hasAuthority('salary:read')") // 要求读取薪资权限
  String readSalary(long userId) { // 读取薪资
    return "salary of " + userId; // 返回示例结果
  } // 结束方法
} // 结束类
```

预期效果：只有拥有 `salary:read` 权限的认证用户才能调用该方法；没有权限时抛出访问拒绝异常。

#### ⚠️ 常见坑

- **坑 1：只在 Controller 加权限** — Service 被其他入口调用时可能绕过；核心业务权限建议在服务层再保护。
- **坑 2：无脑关闭 CSRF** — 如果使用 Cookie 会话，关闭 CSRF 可能引入风险；要根据认证方式判断。
- **坑 3：CORS 允许任意来源和凭证** — 会扩大攻击面；生产应列出明确域名。

#### 进阶说明

权限表达式适合入口控制，数据权限仍需在查询层约束。例如有 `order:read` 权限不代表能读取所有租户订单，查询条件必须加入租户、部门或归属人限制。

## 13. 安全测试与审计日志

> 💡 **为什么需要安全测试和审计？**

权限系统一旦出错，后果往往比普通业务 bug 更严重。安全测试能验证未登录、无权限、越权、Token 过期等场景；审计日志能在事后追踪谁在什么时间做了什么操作。

#### 怎么用

Spring Security Test 提供模拟用户、角色和 CSRF 的测试工具。接口测试应覆盖 401 未认证、403 无权限、正常访问和越权访问。审计日志应记录用户 ID、操作、资源 ID、结果、IP、时间和 traceId，但不要记录明文密码、完整 Token 或敏感个人信息。

#### 试一试

```java
import org.junit.jupiter.api.Test; // 测试注解
import org.springframework.security.test.context.support.WithMockUser; // 模拟用户

class SecurityTest { // 安全测试类
  @Test // 测试注解
  @WithMockUser(roles = "ADMIN") // 模拟管理员
  void adminCanDelete() { // 测试管理员权限
    System.out.println("admin allowed"); // 输出测试提示
  } // 结束测试
} // 结束类
```

预期效果：测试执行时安全上下文中存在一个 ADMIN 用户；结合 MockMvc 可验证受保护接口。

#### ⚠️ 常见坑

- **坑 1：只测成功登录** — 未登录、无权限、Token 过期更容易出问题；必须覆盖失败路径。
- **坑 2：审计日志记录敏感值** — 日志平台权限更广，敏感值泄露风险高；记录脱敏摘要。
- **坑 3：权限变更无审计** — 管理员给自己或他人加权必须可追踪；权限表变更也要记录。

#### 进阶说明

安全不是一次性配置。依赖升级、接口新增、角色调整、前端域名变化都会影响安全边界，安全测试应进入 CI 流程。

## 14. 日志体系与问题定位

> 💡 **为什么需要日志体系？**

线上接口失败时，用户通常只看到“系统繁忙”，开发需要靠日志定位请求路径、参数摘要、用户身份、异常堆栈和下游调用耗时。SpringBoot 默认集成日志体系，但如果没有规范，日志会出现级别混乱、敏感信息泄露和无法关联一次请求的问题。

#### 怎么用

SpringBoot 默认使用 Commons Logging 门面并通常接入 Logback。业务代码建议通过 SLF4J 记录日志，按 `debug`、`info`、`warn`、`error` 区分级别。请求入口应生成或接收 traceId，放入 MDC（Mapped Diagnostic Context）后贯穿同一线程日志。登录、权限变更、支付、退款等关键动作要记录审计日志；密码、Token、身份证、手机号等敏感字段要脱敏。

配置上，开发环境可以输出较详细日志，生产环境要控制 SQL、HTTP body 和第三方 SDK 日志级别。日志文件要有滚动策略，容器化环境更常输出到标准输出，由日志平台采集。

#### 试一试

```java
import org.slf4j.Logger; // 日志接口
import org.slf4j.LoggerFactory; // 日志工厂

class LoginService { // 登录服务
  private static final Logger log = LoggerFactory.getLogger(LoginService.class); // 创建日志对象
  void login(String username) { // 登录方法
    log.info("user login username={}", username); // 记录登录事件
  } // 结束方法
} // 结束类
```

预期效果：用户登录时输出一条结构稳定的 info 日志，便于按用户名或 traceId 检索。真实项目中用户名可能也需要脱敏。

#### ⚠️ 常见坑

- **坑 1：用字符串拼接日志** — 即使日志级别关闭也可能先执行拼接；应使用 `{}` 参数模板。
- **坑 2：错误日志没有异常对象** — 只打印错误消息会丢失堆栈；应把异常作为最后一个参数传入。
- **坑 3：记录完整 Token 或密码** — 日志平台扩散范围大；敏感字段必须脱敏或不记录。

#### 进阶说明

日志要和指标、链路追踪配合。日志告诉你发生了什么，指标告诉你频率和趋势，链路追踪告诉你请求经过哪些服务。

## 15. 打包部署与分层镜像

> 💡 **为什么需要理解打包部署？**

SpringBoot 的优势之一是能打成可执行 jar，但项目上线还涉及配置注入、启动参数、健康检查、容器镜像和回滚。不会部署的应用无法稳定交付，构建和运行之间的差异也会制造大量环境问题。

#### 怎么用

Boot 2 项目常用 Maven 或 Gradle 插件打包成 fat jar，运行命令是 `java -jar app.jar`。部署时通过环境变量、命令行参数或配置中心注入环境配置。容器化部署时，可以使用分层 jar 或构建镜像，把依赖层、快照依赖层、资源层和应用类分开，提高镜像缓存命中率。生产启动参数要关注堆大小、GC 日志、时区、编码和 profile。

部署流程应包含构建、测试、制品上传、镜像构建、环境发布、健康检查和回滚策略。不要在服务器上临时修改 jar 内配置，也不要让开发人员手工复制包到生产机器。

#### 试一试

```powershell
java -jar app.jar --spring.profiles.active=prod --server.port=8080 # 用生产环境启动应用
```

预期效果：应用以 `prod` profile 启动并监听 8080 端口；实际配置来源仍可能被环境变量或配置中心覆盖。

#### ⚠️ 常见坑

- **坑 1：把环境配置打进 jar** — 同一个制品不能跨环境复用；配置应在运行时注入。
- **坑 2：没有健康检查就切流量** — 应用端口打开不代表依赖就绪；发布平台应检查 readiness。
- **坑 3：生产手工替换文件** — 缺少审计和回滚；发布应通过流水线和制品版本完成。

#### 进阶说明

Boot 3/4 与云原生部署关系更紧密，但 Boot 2 也可以做好容器化、健康检查和外部化配置。迁移前先把部署流程标准化，版本升级会更稳。

## 16. 安全配置迁移与弃用 API

> 💡 **为什么需要关注弃用 API？**

Spring Security 和 SpringBoot 版本升级时，旧配置写法可能被弃用或移除。只会复制老教程会让新项目难以启动，也会让旧项目迁移成本失控。

#### 怎么用

Boot 2 旧项目中常见继承 `WebSecurityConfigurerAdapter` 的写法；后续版本推荐声明 `SecurityFilterChain` Bean。迁移时不要一次重写所有安全逻辑，应先列出现有规则：哪些路径匿名访问，哪些路径登录访问，哪些角色访问，CSRF 是否开启，Session 策略是什么，异常处理如何返回。再用新写法逐条迁移并编写测试。

#### 试一试

```java
import org.springframework.context.annotation.Bean; // Bean 注解
import org.springframework.security.config.annotation.web.builders.HttpSecurity; // HTTP 安全配置
import org.springframework.security.web.SecurityFilterChain; // 安全过滤器链

class NewSecurityConfig { // 新式安全配置
  @Bean // 注册过滤器链
  SecurityFilterChain filterChain(HttpSecurity http) throws Exception { // 配置 HTTP 安全
    http.authorizeHttpRequests(a -> a.anyRequest().authenticated()); // 所有请求需认证
    return http.build(); // 构建过滤器链
  } // 结束方法
} // 结束类
```

预期效果：所有请求默认需要认证。真实项目应继续配置登录方式、异常处理、CSRF、CORS 和白名单路径。

#### ⚠️ 常见坑

- **坑 1：迁移时遗漏白名单** — 登录、静态资源、健康检查可能被误拦截；迁移前先列清单。
- **坑 2：关闭 CSRF 后没有替代防护** — Token API 可关闭，但表单 Session 项目要谨慎。
- **坑 3：只看启动成功不测权限** — 安全配置启动成功不代表规则正确；必须用测试覆盖关键路径。

#### 进阶说明

弃用 API 不一定马上不能用，但它提示未来迁移方向。维护 Boot 2 项目时，应逐步减少旧写法，为 Boot 3+ 迁移降低风险。

## ✅ 你已经学会了什么

- [ ] 我能说明 SpringBoot 2 的现状、适用范围和向 Boot 3/4 迁移的关键差异。
- [ ] 我能使用 SpringBoot 常用注解理解启动类、组件、配置绑定和条件装配。
- [ ] 我能通过 starter、YAML 和 Profile 整合数据库等资源。
- [ ] 我能使用 DevTools、Actuator、Profile 等高级特性，并知道生产风险。
- [ ] 我能解释 Spring Security 认证流程、密码哈希和过滤器链。
- [ ] 我能区分认证和授权，并用角色或权限保护接口。
- [ ] 我能说明 Shiro 的核心概念、当前适用范围和与 Spring Security 的选型差异。
- [ ] 我能解释 SpringBoot 自动配置为什么生效或不生效。
- [ ] 我能判断外部化配置来源、优先级和敏感配置处理方式。
- [ ] 我能在 Session、JWT、OAuth2/OIDC 之间做初步选型。
- [ ] 我能使用 Actuator 暴露受控健康检查和指标端点。
- [ ] 我能解释方法安全、CSRF、CORS 的作用和常见误区。
- [ ] 我能为认证授权编写基础安全测试，并设计审计日志字段。
- [ ] 我能配置和使用日志体系定位 SpringBoot 线上问题，并避免敏感信息泄露。
- [ ] 我能说明 SpringBoot 可执行 jar、外部化配置和容器化部署的基本流程。
- [ ] 我能识别 Spring Security 旧配置写法，并按 `SecurityFilterChain` 思路规划迁移。

## 📚 延伸阅读

- Spring Boot Reference: https://docs.spring.io/spring-boot/
- Spring Security Reference: https://docs.spring.io/spring-security/reference/
- Apache Shiro Documentation: https://shiro.apache.org/documentation.html
- Spring Boot 迁移指南：搜索 "Spring Boot 3 migration guide"
