# SpringMVC与REST接口开发（Spring MVC and REST API Development）

> 📌 **适用版本**：Spring MVC 5.3.x 为主，概念适用于 Spring 6/7；Servlet 版本随 Spring 版本变化。
> 🎯 **学习优先级**：必学：Java Web 项目对外提供接口时，控制器、请求响应和拦截器是日常开发核心。
> 📖 **前置要求**：建议先看 16_Spring核心IOC、AOP与事务.md，理解 Bean、依赖注入和代理思想。

---

## 1. MVC 概念

> 💡 **为什么需要 MVC？**

一个 Web 请求同时包含参数解析、业务调用、页面或 JSON 返回，如果全部写在 Servlet 中，代码会越来越难维护。模型-视图-控制器（Model View Controller, MVC）把入口控制、业务数据和展示结果分开，让接口层只负责接收请求、校验参数、调用服务和组织响应。

#### 怎么用

SpringMVC 中，控制器（Controller）负责声明 URL 和请求方法；模型（Model）承载页面数据；视图（View）负责渲染页面。做 REST 接口时，视图通常不是 JSP，而是响应体（Response Body）中的 JSON。`@Controller` 常用于返回页面，`@RestController` 等价于 `@Controller` 加 `@ResponseBody`，更适合前后端分离。

MVC 不等于把所有逻辑写到 Controller。Controller 应保持薄层：参数校验、权限上下文、调用 Service、返回 DTO。事务、业务规则和数据一致性放在 Service；SQL 和映射放在 Mapper 或 Repository。这样测试和复用成本最低。

#### 试一试

```java
import org.springframework.web.bind.annotation.GetMapping; // 声明 GET 路由
import org.springframework.web.bind.annotation.RestController; // 声明 REST 控制器

@RestController // 返回值直接写入响应体
class HelloController { // 控制器类
  @GetMapping("/hello") // 映射 GET /hello
  public String hello() { // 处理请求
    return "hello mvc"; // 返回文本响应
  } // 结束方法
} // 结束类
```

预期效果：访问 `/hello` 返回响应体 `hello mvc`。在 SpringBoot 中加入 `spring-boot-starter-web` 后即可运行；传统 SpringMVC 需要配置 DispatcherServlet 和组件扫描。

#### ⚠️ 常见坑

- **坑 1：Controller 写业务细节** — 会导致接口层膨胀，难测试；应把业务放入 Service。
- **坑 2：把 MVC 只理解成页面技术** — REST 接口同样使用 MVC，只是 View 变成 JSON 序列化结果。
- **坑 3：返回实体对象过多字段** — 直接返回数据库实体可能泄漏内部字段；应定义响应 DTO。

#### 进阶说明

SpringMVC 与 WebFlux 都能写 Web 接口。SpringMVC 基于 Servlet 阻塞模型，生态成熟，适合多数业务系统；WebFlux 基于响应式模型，适合高并发 I/O 且团队熟悉响应式编程的场景。普通管理系统优先 SpringMVC。

## 2. 请求和响应

> 💡 **为什么需要掌握请求和响应？**

接口开发的多数问题都发生在参数绑定、编码、Content-Type、状态码和 JSON 序列化上。理解请求（Request）和响应（Response）的绑定规则，能快速定位“参数为什么是 null”“前端为什么解析失败”“下载文件为什么乱码”。

#### 怎么用

请求参数常见来源有路径变量（Path Variable）、查询参数（Query Parameter）、请求体（Request Body）、请求头（Header）和 Cookie。SpringMVC 分别用 `@PathVariable`、`@RequestParam`、`@RequestBody`、`@RequestHeader` 等注解绑定。响应可以返回普通对象、`ResponseEntity`、文件流或页面名。REST 接口推荐用 `ResponseEntity` 明确状态码、响应头和响应体。

JSON 转换通常由 HttpMessageConverter 完成，SpringBoot 默认集成 Jackson。`Content-Type: application/json` 表示请求体是 JSON；`Accept` 表示客户端希望收到的格式。接口调试时要同时检查 URL、方法、请求头、请求体和响应状态码。

#### 试一试

```java
import org.springframework.http.ResponseEntity; // 构造 HTTP 响应
import org.springframework.web.bind.annotation.*; // 导入 Web 注解

record UserRequest(String name, int age) { } // 请求体 DTO
record UserResponse(long id, String name) { } // 响应体 DTO

@RestController // 声明 REST 控制器
@RequestMapping("/users") // 统一路径前缀
class UserController { // 用户控制器
  @PostMapping // 映射 POST /users
  public ResponseEntity<UserResponse> create(@RequestBody UserRequest req) { // 绑定 JSON 请求体
    var body = new UserResponse(1L, req.name()); // 构造响应对象
    return ResponseEntity.status(201).body(body); // 返回 201 和 JSON
  } // 结束方法
} // 结束类
```

预期效果：POST `/users`，请求体 `{"name":"Tom","age":18}`，返回状态码 201，响应体类似 `{"id":1,"name":"Tom"}`。

#### ⚠️ 常见坑

- **坑 1：GET 请求使用 `@RequestBody`** — 很多客户端和网关不推荐 GET body；查询条件简单时用 query 参数，复杂查询可用 POST。
- **坑 2：缺少无参构造或访问器** — Jackson 无法反序列化普通 Java 类；可用 record、标准 getter/setter 或显式构造配置。
- **坑 3：状态码全部返回 200** — 前端和调用方无法区分创建、校验失败、未授权和服务器错误；应使用合适 HTTP 状态码。

#### 进阶说明

生产接口通常需要统一响应格式、统一异常处理和参数校验。统一格式不要吞掉 HTTP 语义：业务码可以存在，但 401、403、404、409、422、500 等状态码仍应准确。

## 3. Restful API 设计

> 💡 **为什么需要 Restful API？**

团队接口如果随意命名，例如 `/getUser`、`/doDelete`、`/user/updateName` 混在一起，前端和其他服务很难猜测规则。表述性状态转移（Representational State Transfer, REST）用资源和 HTTP 方法表达操作，让接口更稳定、更容易文档化和自动测试。

#### 怎么用

REST 设计先找资源，再选 HTTP 方法。`GET /users/1` 查询用户，`POST /users` 创建用户，`PUT /users/1` 整体替换，`PATCH /users/1` 局部修改，`DELETE /users/1` 删除用户。URL 使用名词复数，不把动作塞进路径。分页、筛选、排序用 query 参数，例如 `/users?page=1&size=20&sort=id,desc`。

REST 不要求所有接口都绝对纯粹。登录、导出、审批等动作型场景可以建模为资源变化，例如 `POST /sessions` 表示创建登录会话，`POST /orders/1/cancel-requests` 表示创建取消请求。关键是保持一致、可解释、可测试。

#### 试一试

```java
import java.util.Map; // 使用 Map 简化示例
import org.springframework.web.bind.annotation.*; // 导入 Web 注解

@RestController // REST 控制器
@RequestMapping("/orders") // 订单资源路径
class OrderController { // 订单控制器
  @GetMapping("/{id}") // 查询单个订单
  public Map<String, Object> get(@PathVariable long id) { // 绑定路径变量
    return Map.of("id", id, "status", "CREATED"); // 返回订单摘要
  } // 结束查询

  @DeleteMapping("/{id}") // 删除订单
  public Map<String, Object> delete(@PathVariable long id) { // 绑定路径变量
    return Map.of("deleted", id); // 返回删除结果
  } // 结束删除
} // 结束类
```

预期效果：GET `/orders/7` 返回 `{"id":7,"status":"CREATED"}`；DELETE `/orders/7` 返回 `{"deleted":7}`。

#### ⚠️ 常见坑

- **坑 1：路径中混入动词** — `/deleteOrder` 不利于统一规则；优先用 `DELETE /orders/{id}`。
- **坑 2：忽略幂等性** — `GET` 不应修改数据，`PUT` 和 `DELETE` 应尽量幂等；否则重试会产生重复副作用。
- **坑 3：错误信息不可读** — 只返回“失败”无法定位；应包含错误码、字段、原因和请求追踪信息。

#### 进阶说明

REST 与 RPC（Remote Procedure Call）不是谁替代谁。内部高性能服务调用可用 RPC；对外开放、前后端协作和资源型管理接口更适合 REST。选择时看调用方、文档成本、缓存需求和网关支持。

## 4. 拦截器

> 💡 **为什么需要拦截器？**

登录态检查、接口耗时、灰度标记、租户上下文等逻辑需要在 Controller 前后执行，但它们不属于具体业务方法。拦截器（HandlerInterceptor）位于 SpringMVC 处理链中，可以在进入 Controller 前、Controller 后、请求完成后执行统一逻辑。

#### 怎么用

实现 `HandlerInterceptor`，常用方法是 `preHandle`、`postHandle` 和 `afterCompletion`。`preHandle` 返回 `false` 会中断请求，适合鉴权失败；`postHandle` 在 Controller 返回后、视图渲染前执行；`afterCompletion` 在请求完成后执行，适合清理 ThreadLocal。注册拦截器时通过 `WebMvcConfigurer` 指定路径和排除路径。

拦截器和过滤器（Filter）位置不同。Filter 属于 Servlet 规范，进入 SpringMVC 之前就执行，适合编码、跨域、请求包装；Interceptor 属于 SpringMVC，能拿到 Handler 信息，适合和 Controller 映射相关的逻辑。

#### 试一试

```java
import jakarta.servlet.http.HttpServletRequest; // 请求对象
import jakarta.servlet.http.HttpServletResponse; // 响应对象
import org.springframework.web.servlet.HandlerInterceptor; // 拦截器接口

class TraceInterceptor implements HandlerInterceptor { // 定义追踪拦截器
  public boolean preHandle(HttpServletRequest req, HttpServletResponse res, Object handler) { // 前置处理
    req.setAttribute("start", System.currentTimeMillis()); // 保存开始时间
    return true; // 放行请求
  } // 结束前置

  public void afterCompletion(HttpServletRequest req, HttpServletResponse res, Object h, Exception ex) { // 完成处理
    long start = (long) req.getAttribute("start"); // 读取开始时间
    System.out.println("uri=" + req.getRequestURI() + ",cost=" + (System.currentTimeMillis() - start)); // 输出耗时
  } // 结束完成处理
} // 结束类
```

预期效果：每次请求结束后控制台输出 URI 和耗时。若使用 Spring 5，把 `jakarta.servlet.*` 替换为 `javax.servlet.*`。

#### ⚠️ 常见坑

- **坑 1：ThreadLocal 不清理** — 线程池复用会污染下一个请求；应在 `afterCompletion` 中清理。
- **坑 2：拦截静态资源和登录接口** — 会导致页面资源加载失败或无法登录；注册时配置排除路径。
- **坑 3：在拦截器里写复杂业务** — 拦截器应只做横切逻辑；业务判断仍放服务层。

#### 进阶说明

拦截器、过滤器和 AOP 都能做横切逻辑。Filter 更靠近容器，Interceptor 更懂 MVC，AOP 更靠近方法调用。选择时看你需要的是原始 HTTP 能力、Handler 信息还是业务方法上下文。

## 5. 配置与执行过程

> 💡 **为什么需要理解配置和执行过程？**

当接口返回 404、参数绑定失败、异常没有被处理或拦截器顺序不对时，只会写 Controller 不够。理解 DispatcherServlet、HandlerMapping、HandlerAdapter、MessageConverter 和 ViewResolver 的执行过程，可以按链路定位问题。

#### 怎么用

SpringMVC 的前端控制器（Front Controller）是 DispatcherServlet。请求进入后，DispatcherServlet 查找 HandlerMapping 确定由哪个 Controller 方法处理，再交给 HandlerAdapter 调用方法，期间完成参数绑定、类型转换、校验和消息转换。方法返回后，如果是 `@ResponseBody`，通过 HttpMessageConverter 写入响应体；如果返回视图名，则交给 ViewResolver 找页面。

传统项目需要在 `web.xml` 或 Java 初始化器中注册 DispatcherServlet，并加载 SpringMVC 配置。SpringBoot 自动注册这些组件，但理解底层过程仍然重要。补充来源：Spring MVC 官方参考文档中的 DispatcherServlet、Annotated Controllers、Handler Mapping、View Resolution 和 Message Converters 大纲。

#### 试一试

```java
import org.springframework.context.annotation.Configuration; // 配置类注解
import org.springframework.web.servlet.config.annotation.InterceptorRegistry; // 拦截器注册表
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer; // MVC 配置接口

@Configuration // 声明配置类
class WebConfig implements WebMvcConfigurer { // 扩展 MVC 配置
  public void addInterceptors(InterceptorRegistry registry) { // 注册拦截器
    registry.addInterceptor(new TraceInterceptor()) // 添加自定义拦截器
      .addPathPatterns("/**") // 拦截全部请求
      .excludePathPatterns("/login", "/error"); // 排除登录和错误路径
  } // 结束注册
} // 结束类
```

预期效果：除 `/login` 和 `/error` 外的请求都会经过 `TraceInterceptor`。

#### ⚠️ 常见坑

- **坑 1：使用 `@EnableWebMvc` 后默认配置丢失** — 在 SpringBoot 中它会接管 MVC 配置，可能导致静态资源和转换器异常；一般实现 `WebMvcConfigurer` 即可。
- **坑 2：消息转换器不支持媒体类型** — 请求头 `Content-Type` 和后端 converter 不匹配会出现 415；响应 `Accept` 不匹配会出现 406。
- **坑 3：异常处理分散** — 每个 Controller try-catch 会重复；应使用 `@ControllerAdvice` 和 `@ExceptionHandler`。

#### 进阶说明

执行链路可以简化记忆为：请求进入 DispatcherServlet，找处理器，适配调用，绑定参数，执行拦截器，写响应或渲染视图。掌握这条线后，Spring Security 过滤器链、SpringBoot 自动配置和网关转发也更容易理解。

## 6. 参数校验与统一异常处理

> 💡 **为什么需要参数校验和统一异常处理？**

没有校验时，非法参数会进入业务层甚至数据库，错误位置更深、回滚成本更高。统一异常处理能让所有接口返回一致的错误格式，避免有的接口抛堆栈、有的接口返回字符串、有的接口返回 HTML 错误页。

#### 怎么用

参数校验（Validation）通常使用 Bean Validation。请求 DTO 上写 `@NotBlank`、`@Min` 等约束，Controller 参数上加 `@Valid` 或 `@Validated`。统一异常处理使用 `@RestControllerAdvice` 和 `@ExceptionHandler`，集中处理校验异常、业务异常和未知异常。

#### 试一试

```java
import jakarta.validation.Valid; // 启用参数校验
import jakarta.validation.constraints.NotBlank; // 非空字符串约束
import org.springframework.web.bind.annotation.*; // Web 注解

record LoginRequest(@NotBlank String username) { } // 登录请求 DTO

@RestController // REST 控制器
class LoginController { // 登录控制器
  @PostMapping("/login") // 映射登录请求
  String login(@Valid @RequestBody LoginRequest req) { // 校验请求体
    return "ok:" + req.username(); // 返回登录结果
  } // 结束方法
} // 结束类
```

预期效果：请求体 `{"username":"tom"}` 返回 `ok:tom`；请求体 `{"username":""}` 会触发校验异常。Spring 5 项目通常使用 `javax.validation.*`，Spring 6 项目使用 `jakarta.validation.*`。

#### ⚠️ 常见坑

- **坑 1：DTO 写了注解但参数没加 `@Valid`** — 校验不会触发；Controller 参数必须显式启用。
- **坑 2：直接把异常消息暴露给外部** — 可能泄漏表名、SQL 或内部类名；对外返回可读业务错误，对内记录详细日志。
- **坑 3：校验分组滥用** — 分组太多会让 DTO 难维护；简单场景可拆创建和更新 DTO。

#### 进阶说明

统一异常处理要配合日志追踪 ID。对用户返回稳定错误码，对日志记录异常堆栈、请求路径和 traceId，这样既能保护内部信息，也能支持线上排查。

## 7. 数据绑定、类型转换与格式化

> 💡 **为什么需要数据绑定和类型转换？**

前端传来的所有内容本质上都是字符串或字节流，后端方法却希望拿到 `Long`、`LocalDateTime`、枚举和复杂对象。数据绑定（Data Binding）与类型转换（Type Conversion）负责把 HTTP 输入转成 Java 参数；理解它们能解决日期解析失败、枚举大小写不匹配、集合参数绑定异常等问题。

#### 怎么用

SpringMVC 会根据参数注解、目标类型和转换器自动绑定。简单类型来自 query 或 path，复杂对象可由表单字段绑定，JSON 由消息转换器处理。日期时间格式可用 `@DateTimeFormat` 处理请求参数，用 `@JsonFormat` 或 Jackson 配置处理 JSON。自定义类型可以注册 Converter 或 Formatter。入门时要记住：query 参数走转换服务，JSON 请求体走 HttpMessageConverter，它们不是同一条链。

#### 试一试

```java
import java.time.LocalDate; // 日期类型
import org.springframework.format.annotation.DateTimeFormat; // 日期格式注解
import org.springframework.web.bind.annotation.GetMapping; // GET 映射
import org.springframework.web.bind.annotation.RequestParam; // 查询参数
import org.springframework.web.bind.annotation.RestController; // REST 控制器

@RestController // 声明控制器
class ReportController { // 报表控制器
  @GetMapping("/reports") // 映射报表查询
  String report(@RequestParam @DateTimeFormat(pattern = "yyyy-MM-dd") LocalDate day) { // 绑定日期
    return "report:" + day; // 返回日期文本
  } // 结束方法
} // 结束类
```

预期效果：访问 `/reports?day=2026-07-06` 返回 `report:2026-07-06`；日期格式不匹配时返回参数绑定错误。

#### ⚠️ 常见坑

- **坑 1：JSON 日期和 query 日期使用同一套注解** — `@DateTimeFormat` 常用于请求参数，JSON 需要 Jackson 配置或 `@JsonFormat`。
- **坑 2：枚举直接暴露给外部** — 前端大小写或中文值变化会导致绑定失败；可定义稳定 code 并自定义转换。
- **坑 3：绑定失败返回 HTML 错误页** — REST 项目应统一处理绑定异常，返回 JSON 错误。

#### 进阶说明

类型转换是接口契约的一部分。对外接口不要频繁改变日期格式、枚举值和数值精度；内部转换器要有测试，避免升级框架后行为改变。

## 8. 跨域、静态资源与文件上传

> 💡 **为什么需要这些 Web 配套能力？**

前后端分离项目经常遇到浏览器跨域（Cross-Origin Resource Sharing, CORS）、头像上传、Excel 导入、静态资源访问等需求。它们看似边缘，实际是接口能否被前端正常调用、文件能否安全处理的关键。

#### 怎么用

CORS 可以在 Controller 方法、全局 WebMvcConfigurer 或网关层配置。简单项目可用 `@CrossOrigin`，团队项目更推荐统一配置允许来源、方法、请求头和凭证。静态资源默认可从 classpath 的 `/static`、`/public` 等目录提供，复杂项目可映射到对象存储或 CDN。文件上传使用 `MultipartFile`，要限制大小、类型和保存位置，并避免使用原始文件名直接落盘。

#### 试一试

```java
import org.springframework.web.bind.annotation.PostMapping; // POST 映射
import org.springframework.web.bind.annotation.RequestParam; // 表单参数
import org.springframework.web.bind.annotation.RestController; // REST 控制器
import org.springframework.web.multipart.MultipartFile; // 上传文件类型

@RestController // 声明控制器
class UploadController { // 上传控制器
  @PostMapping("/upload") // 映射上传接口
  String upload(@RequestParam MultipartFile file) { // 接收文件字段
    return file.getOriginalFilename() + ":" + file.getSize(); // 返回文件名和大小
  } // 结束方法
} // 结束类
```

预期效果：使用表单字段 `file` 上传文件后，接口返回原始文件名和字节大小。生产环境应改为生成安全文件名并保存到受控存储。

#### ⚠️ 常见坑

- **坑 1：CORS 允许所有来源且允许凭证** — 浏览器和安全策略都不推荐；生产应配置明确域名。
- **坑 2：信任上传文件名** — 原始文件名可能包含路径或特殊字符；应生成服务器端文件名。
- **坑 3：上传大小无限制** — 大文件会压垮内存或磁盘；应配置单文件和总请求大小限制。

#### 进阶说明

跨域最好在统一入口处理，例如网关或统一 MVC 配置。文件上传最好和异步处理、病毒扫描、对象存储、访问权限结合设计，不要把大文件长期存放在应用服务器临时目录。

## 9. 内容协商与接口版本

> 💡 **为什么需要内容协商和版本管理？**

同一个资源可能被浏览器、移动端、内部服务和第三方系统调用，它们需要的格式、字段和兼容周期不同。内容协商（Content Negotiation）根据请求头选择响应格式，接口版本管理则保证老客户端不因后端升级立刻失效。

#### 怎么用

最常见的内容协商由 `Accept` 请求头和 `produces` 控制，例如只返回 JSON。接口版本可以放在路径、请求头或媒体类型中。路径版本如 `/api/v1/users` 直观，适合外部 API；请求头版本更干净，但调试成本略高。版本管理不是每次改字段都加新版本，只有破坏性变化才需要新版本。

#### 试一试

```java
import java.util.Map; // Map 响应
import org.springframework.http.MediaType; // 媒体类型
import org.springframework.web.bind.annotation.GetMapping; // GET 映射
import org.springframework.web.bind.annotation.RestController; // REST 控制器

@RestController // REST 控制器
class VersionedUserController { // 版本化用户接口
  @GetMapping(value = "/api/v1/users/1", produces = MediaType.APPLICATION_JSON_VALUE) // 指定 JSON
  Map<String, Object> user() { // 查询用户
    return Map.of("id", 1, "name", "Tom"); // 返回用户数据
  } // 结束方法
} // 结束类
```

预期效果：客户端请求 JSON 时返回 `{"id":1,"name":"Tom"}`。如果客户端要求 XML 而项目没有 XML 转换器，可能返回 406。

#### ⚠️ 常见坑

- **坑 1：随意删除响应字段** — 老客户端可能依赖字段；删除或改语义属于破坏性变更。
- **坑 2：版本号过多** — 每个小需求都建新版本会维护困难；优先做向后兼容扩展。
- **坑 3：忽略 `Content-Type` 和 `Accept`** — 请求体格式和响应格式不明确，会导致 415 或 406。

#### 进阶说明

成熟接口会配合 OpenAPI 文档、契约测试、弃用公告和版本下线时间。版本管理的目标不是永远保留旧接口，而是让调用方有明确迁移窗口。

## 10. MockMvc 与接口测试

> 💡 **为什么需要 MockMvc？**

接口写完后只用浏览器或 Postman 手工测，无法保证后续改动不破坏参数绑定、状态码、异常格式和拦截器规则。MockMvc 可以在不启动真实服务器端口的情况下测试 SpringMVC 处理链，适合验证 Controller、过滤器、拦截器和消息转换。

#### 怎么用

SpringBoot 中可用 `@WebMvcTest` 只加载 Web 层，配合 MockBean 替换 Service；也可用 `@SpringBootTest` 加 `@AutoConfigureMockMvc` 做更完整的集成测试。接口测试应检查状态码、响应 JSON、错误字段和必要响应头。测试越靠近接口契约，越能保护前后端协作。

#### 试一试

```java
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get; // 构造 GET
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status; // 断言状态
import org.junit.jupiter.api.Test; // 测试注解
import org.springframework.beans.factory.annotation.Autowired; // 注入注解
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest; // Web 层测试
import org.springframework.test.web.servlet.MockMvc; // MockMvc 类型

@WebMvcTest(HelloController.class) // 只测试 HelloController
class HelloControllerTest { // 测试类
  @Autowired MockMvc mvc; // 注入 MockMvc
  @Test void helloOk() throws Exception { // 测试 hello
    mvc.perform(get("/hello")) // 模拟 GET 请求
      .andExpect(status().isOk()); // 断言 200
  } // 结束测试
} // 结束类
```

预期效果：如果 `/hello` 能被正确映射并返回 200，测试通过；路径改错或控制器未加载会失败。

#### ⚠️ 常见坑

- **坑 1：只断言 200** — 可能响应体已经错了；关键接口还要断言 JSON 字段。
- **坑 2：Web 层测试加载真实数据库** — 测试慢且不稳定；Web 切片应 mock 服务层。
- **坑 3：忽略异常路径** — 成功路径测试不够；参数错误、未登录、无权限、资源不存在都应覆盖。

#### 进阶说明

接口测试可与 OpenAPI 契约结合。对外 API 变更前先更新契约，再用测试保证实现与契约一致，减少联调成本。

## 11. 异步请求与流式响应

> 💡 **为什么需要异步和流式能力？**

有些请求需要等待外部系统、生成大文件或持续推送进度，如果一直占用 Servlet 线程，会降低吞吐量。SpringMVC 支持异步请求（Async Request）和流式响应（Streaming Response），让长任务更可控。

#### 怎么用

简单异步可以返回 `Callable`、`DeferredResult` 或 `WebAsyncTask`。文件下载可以返回 `ResponseEntity<Resource>`，大文件可用 `StreamingResponseBody` 边写边传。异步不是让业务变快，而是释放请求线程；任务线程池、超时、取消、异常处理和限流仍要设计。

#### 试一试

```java
import java.util.concurrent.Callable; // 异步返回类型
import org.springframework.web.bind.annotation.GetMapping; // GET 映射
import org.springframework.web.bind.annotation.RestController; // REST 控制器

@RestController // 声明控制器
class AsyncController { // 异步控制器
  @GetMapping("/slow") // 映射慢接口
  Callable<String> slow() { // 返回异步任务
    return () -> "done"; // 在线程池中返回结果
  } // 结束方法
} // 结束类
```

预期效果：SpringMVC 接收请求后释放原请求线程，异步任务完成后返回 `done`。真实慢任务要配置异步线程池和超时时间。

#### ⚠️ 常见坑

- **坑 1：异步任务使用默认线程池** — 默认配置可能不适合生产；应设置核心线程数、队列和拒绝策略。
- **坑 2：异步中丢失安全上下文** — 用户信息存在线程上下文中，换线程后可能丢失；需要上下文传播。
- **坑 3：大文件一次性读入内存** — 会导致内存压力；应使用流式读取和限速策略。

#### 进阶说明

如果系统大量依赖长连接、响应式流和高并发 I/O，可以评估 WebFlux。但普通 MVC 项目只需少量异步或流式下载时，SpringMVC 已能满足需求。

## 12. 视图解析与传统页面渲染

> 💡 **为什么需要视图解析？**

虽然现在很多项目采用前后端分离，但不少后台管理、老系统和内部工具仍然使用 JSP、Thymeleaf 或 FreeMarker 直接渲染页面。理解视图解析（View Resolution）能帮助你维护传统 SpringMVC 项目，也能解释为什么 `@Controller` 返回字符串时有时表示页面名，有时表示响应体。

#### 怎么用

传统 MVC 中，Controller 方法返回逻辑视图名，ViewResolver 根据前缀、后缀或模板引擎规则找到实际页面，再把 Model 中的数据渲染进去。`@Controller` 默认走视图解析，`@ResponseBody` 或 `@RestController` 才会把返回值写入响应体。页面渲染适合服务器端控制完整 HTML 的场景；前后端分离适合多端复用 API、前端独立部署和复杂交互。

维护老项目时要特别注意 JSP 与 Servlet 容器、视图路径和静态资源路径。Spring 5 项目常见 JSP/JSTL 组合，SpringBoot 新项目更常见 Thymeleaf；如果系统已经前后端分离，就不应再引入页面模板增加复杂度。

#### 试一试

```java
import org.springframework.stereotype.Controller; // 页面控制器注解
import org.springframework.ui.Model; // 模型对象
import org.springframework.web.bind.annotation.GetMapping; // GET 映射

@Controller // 返回页面视图
class PageController { // 页面控制器
  @GetMapping("/profile") // 映射个人页
  String profile(Model model) { // 接收模型对象
    model.addAttribute("name", "Tom"); // 放入页面变量
    return "profile"; // 返回逻辑视图名
  } // 结束方法
} // 结束类
```

预期效果：视图解析器把 `profile` 解析为具体模板，例如 `/templates/profile.html`，页面可读取 `name` 变量显示 `Tom`。

#### ⚠️ 常见坑

- **坑 1：`@Controller` 忘记加 `@ResponseBody`** — 本来想返回字符串数据，结果被当作页面名解析；REST 接口优先用 `@RestController`。
- **坑 2：页面模板和静态资源路径混乱** — 模板由视图解析器处理，静态资源由资源处理器处理；两者路径规则不同。
- **坑 3：页面渲染和 REST API 混在同一控制器** — 返回语义容易混乱；页面控制器和 API 控制器应分开。

#### 进阶说明

服务端页面和 REST API 没有绝对优劣。内部简单后台可用模板快速交付；多端应用、复杂前端工程和开放接口更适合 REST。关键是团队要统一架构风格。

## 13. 全局返回包装与错误响应规范

> 💡 **为什么需要返回规范？**

前端调用接口时需要稳定判断成功、失败、错误码和错误字段。如果每个接口返回结构不同，前端会写大量兼容逻辑，联调也会反复争论“这次失败到底是什么原因”。

#### 怎么用

常见做法是定义统一响应对象，例如包含 `code`、`message`、`data`、`traceId`。成功响应返回业务数据，失败响应返回稳定错误码和可读提示。参数校验错误可以返回字段级错误列表，业务错误返回业务码，系统错误返回通用提示并在日志中记录详细堆栈。注意统一包装不应抹掉 HTTP 状态码：未登录仍应是 401，无权限仍应是 403，资源不存在仍应是 404。

可以使用 `ResponseBodyAdvice` 做统一包装，也可以在团队规范中要求 Controller 显式返回统一对象。显式返回更直观，自动包装更省代码但要处理文件下载、流式响应和已有响应对象的例外。

#### 试一试

```java
record ApiResult<T>(String code, String message, T data) { // 统一响应对象
  static <T> ApiResult<T> ok(T data) { // 成功工厂方法
    return new ApiResult<>("0", "success", data); // 返回成功结构
  } // 结束方法
} // 结束记录类

class ApiDemo { // 响应示例
  ApiResult<String> hello() { // 模拟接口方法
    return ApiResult.ok("hello"); // 返回统一结构
  } // 结束方法
} // 结束类
```

预期效果：序列化后得到类似 `{"code":"0","message":"success","data":"hello"}` 的 JSON。

#### ⚠️ 常见坑

- **坑 1：所有 HTTP 状态都返回 200** — 网关、监控和调用方难以判断真实错误；业务码不能替代 HTTP 语义。
- **坑 2：错误码没有归属和文档** — 后期会重复定义；应按模块维护错误码表。
- **坑 3：文件下载也被包装** — 二进制流不应套 JSON；统一包装要排除下载和流式响应。

#### 进阶说明

返回规范应和日志 traceId、异常处理、接口文档一起设计。调用方拿到错误码后能查文档，服务端能用 traceId 查日志，这才形成可维护的接口契约。

## 14. OpenAPI 文档与接口调试

> 💡 **为什么需要接口文档？**

接口只靠口头说明或聊天记录传递，很容易出现字段含义、必填规则和错误码不一致。OpenAPI（OpenAPI Specification）把路径、参数、请求体、响应体和认证方式结构化，便于前端、测试和调用方协作。

#### 怎么用

SpringMVC 项目常用 springdoc-openapi 或 Swagger 生态生成接口文档。文档应描述资源路径、HTTP 方法、参数约束、响应示例、错误码和认证要求。Postman 适合手工调试和集合测试，OpenAPI 更适合长期契约和生成客户端。不要把接口文档当成事后补充，新增接口时就应同步更新。

#### 试一试

```java
import io.swagger.v3.oas.annotations.Operation; // OpenAPI 操作注解
import org.springframework.web.bind.annotation.GetMapping; // GET 映射
import org.springframework.web.bind.annotation.RestController; // REST 控制器

@RestController // 声明接口控制器
class DocController { // 文档示例控制器
  @Operation(summary = "查询当前用户") // 描述接口用途
  @GetMapping("/me") // 映射当前用户接口
  String me() { // 查询当前用户
    return "Tom"; // 返回示例用户
  } // 结束方法
} // 结束类
```

预期效果：接入 OpenAPI 组件后，文档页面能显示“查询当前用户”接口及其路径 `/me`。

#### ⚠️ 常见坑

- **坑 1：文档和代码不一致** — 调用方按文档开发会失败；应尽量从代码注解和类型自动生成。
- **坑 2：只写成功响应** — 联调时失败场景更多；认证失败、参数错误、业务错误都要记录。
- **坑 3：生产环境暴露调试文档** — 可能泄露接口结构；生产应加认证或关闭外部访问。

#### 进阶说明

接口文档的最终目标是减少协作成本。配合 Mock 服务、契约测试和版本管理，可以让前端在后端未完成时先开发，也能让接口变更更可控。

## 15. Filter、Interceptor 与 ControllerAdvice 的协作顺序

> 💡 **为什么需要理解协作顺序？**

一个请求进入系统后，可能先经过网关，再经过 Servlet 过滤器、Spring Security、安全上下文、SpringMVC 拦截器、参数绑定、Controller、异常处理和响应写出。如果不知道这些环节的顺序，就会把鉴权写到错误位置，把异常处理放到接不住异常的地方，或者在拦截器里拿不到已经绑定好的参数对象。

#### 怎么用

过滤器（Filter）属于 Servlet 规范，位置最靠前，适合处理编码、跨域、请求包装、日志 traceId、安全过滤链等与原始 HTTP 强相关的逻辑。拦截器（HandlerInterceptor）属于 SpringMVC，已经知道将要执行哪个 Handler，适合登录态补充、接口耗时、租户上下文、灰度标记等与控制器映射相关的逻辑。控制器增强（ControllerAdvice）主要处理 Controller 抛出的异常、绑定全局数据或定制响应体，适合统一异常和统一返回。三者不是替代关系，而是分层协作。

实际项目中可以这样分工：CORS 和安全过滤链放 Filter；租户、traceId 补充和接口耗时放 Interceptor；业务异常、参数校验异常和响应格式放 ControllerAdvice。不要把数据库查询写进 Filter，因为它太靠前，容易影响所有请求；也不要指望 ControllerAdvice 处理 Filter 中抛出的所有异常，因为异常可能还没进入 SpringMVC。

#### 试一试

```java
import org.springframework.web.bind.annotation.ExceptionHandler; // 异常处理注解
import org.springframework.web.bind.annotation.RestControllerAdvice; // REST 控制器增强

@RestControllerAdvice // 统一处理 Controller 异常
class GlobalErrorAdvice { // 全局异常处理类
  @ExceptionHandler(IllegalArgumentException.class) // 捕获参数异常
  ApiResult<String> badRequest(IllegalArgumentException ex) { // 返回统一错误
    return new ApiResult<>("40001", ex.getMessage(), null); // 构造错误响应
  } // 结束方法
} // 结束类
```

预期效果：Controller 抛出 `IllegalArgumentException` 时，返回统一 JSON 结构，而不是默认错误页。Filter 中直接抛出的异常不一定由它处理。

#### ⚠️ 常见坑

- **坑 1：把所有横切逻辑都塞进 Filter** — Filter 覆盖范围太大，缺少 Handler 信息；和控制器相关的逻辑更适合 Interceptor。
- **坑 2：以为 ControllerAdvice 能兜住一切异常** — 进入 MVC 之前的异常可能不会被它捕获；安全过滤器和容器异常要单独处理。
- **坑 3：顺序配置不可见** — 多个 Filter 或 Interceptor 顺序混乱会导致上下文未准备好；应显式设置 order 并写测试验证。

#### 进阶说明

理解顺序后，排查问题会更有方向：跨域失败先看 Filter 或网关，Controller 未命中先看 HandlerMapping，业务异常格式不对看 ControllerAdvice，登录后仍无权限看 Security 过滤链和方法安全。

## ✅ 你已经学会了什么

- [ ] 我能解释 MVC 中 Controller、Model、View 在 REST 接口中的职责。
- [ ] 我能用 `@PathVariable`、`@RequestParam`、`@RequestBody` 和 `ResponseEntity` 处理请求响应。
- [ ] 我能按资源和 HTTP 方法设计 Restful API，并理解幂等性。
- [ ] 我能实现和注册 SpringMVC 拦截器，并区分 Filter、Interceptor、AOP。
- [ ] 我能说清 DispatcherServlet 到 HandlerAdapter 再到 MessageConverter 的执行过程。
- [ ] 我能使用参数校验和统一异常处理提升接口稳定性。
- [ ] 我能区分 query 参数转换和 JSON 消息转换，并处理日期、枚举等绑定问题。
- [ ] 我能配置跨域、处理文件上传，并知道静态资源和上传安全边界。
- [ ] 我能理解内容协商和接口版本管理对长期兼容的重要性。
- [ ] 我能用 MockMvc 为 Controller 编写可重复的接口测试。
- [ ] 我能判断何时使用异步请求或流式响应，并知道线程池和上下文风险。
- [ ] 我能维护传统页面渲染项目，并区分视图返回和响应体返回。
- [ ] 我能设计统一响应结构，同时保留正确 HTTP 状态码。
- [ ] 我能使用 OpenAPI/Swagger 思路维护接口文档和调试契约。
- [ ] 我能区分 Filter、Interceptor、ControllerAdvice 的执行位置和适用职责。

## 📚 延伸阅读

- Spring MVC Reference: https://docs.spring.io/spring-framework/reference/web/webmvc.html
- Spring Guides RESTful Web Service: https://spring.io/guides/gs/rest-service/
- 相关知识点：Spring 核心 IOC、AOP 与事务（见 16），SpringBoot 与安全框架（见 19）
