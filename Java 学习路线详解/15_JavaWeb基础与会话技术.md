# JavaWeb基础与会话技术（Java Web Basics and Session Technologies）

> 📌 **适用版本**：Servlet 4/5/6 思路通用；注意 javax 到 jakarta 包名迁移。
> 🎯 **学习优先级**：必学：理解 Web 请求生命周期，是学习 SpringMVC 和 SpringBoot Web 的前置。
> 📖 **前置要求**：建议先看 02_Java编程基础.md、12_计算机网络基础.md、24_Maven与Gradle.md。

---

## 前端基础（Frontend Basics）

> 💡 **为什么需要前端基础？**

Java Web 服务最终要和浏览器或前端应用交互。即使你主要写后端，也要理解 HTML、CSS、JavaScript 和 Ajax 如何发请求、传参数、渲染结果，才能顺利联调接口。

### 怎么用

前端基础包括 HTML（HyperText Markup Language）描述结构，CSS（Cascading Style Sheets）控制样式，JavaScript 控制交互，Ajax（Asynchronous JavaScript and XML）在不刷新页面的情况下请求后端。后端开发重点不是成为前端专家，而是能读懂表单提交、请求方法、请求头、JSON 数据、跨域和浏览器控制台错误。

### 试一试

```html
<!doctype html> <!-- 声明 HTML5 文档 -->
<button onclick="load()">Load</button> <!-- 点击按钮调用函数 -->
<pre id="out"></pre> <!-- 显示返回结果 -->
<script> // 编写脚本
async function load(){ // 定义异步函数
  const r = await fetch('/api/hello'); // 请求后端接口
  document.getElementById('out').textContent = await r.text(); // 显示文本
} // 函数结束
</script> <!-- 脚本结束 -->
```

预期效果：点击按钮后，请求 `/api/hello` 并把响应文本显示在页面中。

### ⚠️ 常见坑

- **坑 1：后端只看接口不看浏览器请求** — 要会用 Network 面板查看方法、状态码、请求体和响应体。
- **坑 2：混淆表单和 JSON** — `application/x-www-form-urlencoded` 与 `application/json` 的解析方式不同。
- **坑 3：忽略跨域** — 浏览器跨域限制由同源策略触发，服务端接口正常也可能被浏览器拦截。

### 进阶说明

补充说明：对照 MDN Web 入门大纲，后端学习 Java Web 时至少要掌握 HTML 表单、HTTP 方法、JSON、Ajax 和浏览器调试。

## XML（Extensible Markup Language）

> 💡 **为什么需要 XML？**

早期 Java Web 大量使用 XML 配置 Servlet、Filter、Spring Bean 和 MyBatis 映射。即使现代项目更常用注解和 YAML，读懂 XML 仍能帮助你维护老项目和框架配置。

### 怎么用

XML（Extensible Markup Language）用标签描述结构化数据，要求标签正确嵌套、根元素唯一、属性加引号。Java Web 传统部署描述符 `web.xml` 就是 XML 文件，用于声明 Servlet、Filter、Listener 和映射路径。现代 Spring Boot 项目减少了 XML，但 MyBatis、Maven `pom.xml` 仍常见。

### 试一试

```xml
<web-app> <!-- Web 应用根元素 -->
  <display-name>demo</display-name> <!-- 应用显示名 -->
</web-app> <!-- 根元素结束 -->
```

预期效果：这是最小结构示意；真实 `web.xml` 还需要命名空间和版本声明。

### ⚠️ 常见坑

- **坑 1：标签不闭合** — XML 比 HTML 更严格，少一个闭合标签就解析失败。
- **坑 2：特殊字符不转义** — 文本中的 `&`、`<` 要写成实体或使用 CDATA。
- **坑 3：把 XML 当唯一配置方式** — 现代 Java Web 常用注解、Java Config、YAML 替代大量 XML。

### 进阶说明

XML 的替代不是完全删除，而是按场景选择：配置可用 YAML/Properties，数据交换多用 JSON，复杂文档和企业协议仍可能使用 XML。

## JSON（JavaScript Object Notation）

> 💡 **为什么需要 JSON？**

前后端分离项目中，浏览器、移动端和 Java 后端最常用 JSON 交换数据。不会 JSON，就很难设计 REST API、调试请求体或处理序列化问题。

### 怎么用

JSON（JavaScript Object Notation）由对象、数组、字符串、数字、布尔值和 `null` 组成。后端通常接收 `Content-Type: application/json` 的请求体，并返回 JSON 响应。Java 中常用 Jackson、Gson 或 Fastjson2 完成对象和 JSON 的互相转换。字段命名要统一，时间格式要约定，金额不要随意用浮点数。

### 试一试

```json
{
  "id": 1,
  "name": "alice",
  "roles": ["admin", "user"]
}
```

预期效果：表示一个用户对象，包含数字、字符串和数组。

### ⚠️ 常见坑

- **坑 1：JSON 注释** — 标准 JSON 不支持注释；配置文件别混用 JSON 和 JSON5。
- **坑 2：字段类型不稳定** — 同一字段一会儿数字一会儿字符串会让客户端解析困难。
- **坑 3：时间格式混乱** — 应统一 ISO-8601 字符串、时间戳或项目约定格式。

### 进阶说明

JSON 和 XML 对比：JSON 更轻量，适合 Web API；XML 支持命名空间和文档约束，适合部分企业协议和文档型数据。

## Servlet（Java Servlet）

> 💡 **为什么需要 Servlet？**

SpringMVC 控制器最终仍运行在 Servlet 容器模型之上。理解 Servlet，才能知道一个 HTTP 请求如何变成 Java 对象、如何写响应、为什么 Filter 能拦截请求。

### 怎么用

Servlet（Java Servlet）是 Java Web 的核心规范。容器（如 Tomcat、Jetty）接收 HTTP 请求，创建 `HttpServletRequest` 和 `HttpServletResponse`，再调用 Servlet 的 `doGet`、`doPost` 等方法。Servlet 3 以后可以用注解 `@WebServlet` 替代 `web.xml` 映射。注意包名：老项目是 `javax.servlet`，Jakarta EE 新版本迁移为 `jakarta.servlet`。

### 试一试

```java
import jakarta.servlet.annotation.WebServlet; // 引入映射注解
import jakarta.servlet.http.*; // 引入 HTTP Servlet 类
import java.io.IOException; // 引入异常
@WebServlet("/hello") // 映射访问路径
public class HelloServlet extends HttpServlet { // 继承 HttpServlet
  protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException { // 处理 GET
    resp.setContentType("text/plain;charset=UTF-8"); // 设置响应类型
    resp.getWriter().write("hello servlet"); // 写出响应体
  } // 方法结束
} // 类结束
```

预期效果：部署到支持 Jakarta Servlet 的容器后，访问 `/hello` 返回 `hello servlet`。

### ⚠️ 常见坑

- **坑 1：混用 javax 和 jakarta** — Spring Boot 2 多为 `javax`，Spring Boot 3/Jakarta EE 10 多为 `jakarta`；依赖要一致。
- **坑 2：在 Servlet 字段存请求数据** — Servlet 实例多线程共享，字段会造成并发串数据。
- **坑 3：忘记设置编码** — 中文响应应设置 `charset=UTF-8`。

### 进阶说明

Servlet 生命周期包括初始化、处理请求、销毁。真实开发更多通过 SpringMVC 控制器间接使用 Servlet。

## Filter（Servlet Filter）

> 💡 **为什么需要 Filter？**

登录校验、字符编码、日志 traceId、跨域响应头都需要在进入具体 Servlet 前统一处理。Filter 可以把这些横切逻辑集中起来，避免每个接口重复写。

### 怎么用

Filter（Servlet Filter）位于请求进入 Servlet 前后，可决定继续调用过滤链、直接返回响应或在响应后补充处理。常见用途：认证、鉴权、日志、压缩、编码、CORS。多个 Filter 有执行顺序，顺序错误会导致认证、跨域或异常处理行为不符合预期。

### 试一试

```java
import jakarta.servlet.*; // 引入过滤器接口
import java.io.IOException; // 引入异常
public class LogFilter implements Filter { // 定义过滤器
  public void doFilter(ServletRequest req, ServletResponse res, FilterChain chain) throws IOException, ServletException { // 过滤逻辑
    System.out.println("before"); // 请求前输出
    chain.doFilter(req, res); // 放行到下一个组件
    System.out.println("after"); // 响应后输出
  } // 方法结束
} // 类结束
```

预期效果：请求处理前输出 `before`，处理后输出 `after`。

### ⚠️ 常见坑

- **坑 1：忘记 `chain.doFilter`** — 请求不会继续到后续 Filter 或 Servlet。
- **坑 2：响应已提交后再改状态码** — 输出流提交后再修改响应可能无效。
- **坑 3：过滤器顺序不清楚** — 认证、异常、日志、CORS 的顺序要明确设计。

### 进阶说明

Spring MVC 中的 HandlerInterceptor 与 Filter 类似但层级不同：Filter 属于 Servlet 规范，Interceptor 属于 Spring MVC。

## Listener（Servlet Listener）

> 💡 **为什么需要 Listener？**

Web 应用启动、关闭、Session 创建销毁时，常需要初始化资源或记录事件。Listener 用于监听容器生命周期事件。

### 怎么用

Listener（Servlet Listener）常见类型包括 `ServletContextListener`、`HttpSessionListener`、`ServletRequestListener`。例如应用启动时加载配置，应用关闭时释放资源，Session 创建时统计在线人数。现代 Spring Boot 中很多初始化逻辑由 Spring 生命周期管理，但理解 Listener 有助于维护传统 Web 项目。

### 试一试

```java
import jakarta.servlet.*; // 引入 Servlet 事件接口
public class AppListener implements ServletContextListener { // 定义上下文监听器
  public void contextInitialized(ServletContextEvent e) { // 应用启动事件
    System.out.println("app started"); // 输出启动日志
  } // 方法结束
} // 类结束
```

预期效果：Web 应用启动时输出 `app started`。

### ⚠️ 常见坑

- **坑 1：在 Listener 做耗时阻塞** — 启动过程会变慢甚至失败；重任务应异步或延后。
- **坑 2：资源释放缺失** — 初始化线程池、连接等资源后，应在销毁事件中关闭。
- **坑 3：误把 Listener 当请求处理器** — Listener 监听事件，不直接处理 HTTP 路由。

### 进阶说明

Spring 的 `ApplicationListener`、`CommandLineRunner`、`ApplicationRunner` 在现代项目中更常见，但它们属于 Spring 生态，不等同于 Servlet Listener。

## Cookie（HTTP Cookie）

> 💡 **为什么需要 Cookie？**

HTTP 本身是无状态的，服务器无法天然知道两次请求是否来自同一用户。Cookie 让浏览器在后续请求中自动携带少量状态信息，常用于会话 ID、偏好设置和追踪标识。

### 怎么用

Cookie（HTTP Cookie）由服务端通过 `Set-Cookie` 响应头写入浏览器，浏览器后续按域名、路径、安全策略自动携带 `Cookie` 请求头。重要属性包括 `HttpOnly`、`Secure`、`SameSite`、`Path`、`Domain`、`Max-Age`。保存会话 ID 的 Cookie 应设置 `HttpOnly` 防止脚本读取，生产 HTTPS 下应设置 `Secure`。

### 试一试

```java
import jakarta.servlet.http.*; // 引入 Cookie 类
import java.io.IOException; // 引入 IO 异常
public class CookieDemoServlet extends HttpServlet { // 定义 Servlet
  protected void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException { // 处理 GET
    Cookie c = new Cookie("theme", "dark"); // 创建 Cookie
    c.setPath("/"); // 设置站点路径
    c.setHttpOnly(true); // 禁止 JS 读取
    response.addCookie(c); // 写入响应
    response.getWriter().write("cookie set"); // 输出结果
  } // 方法结束
} // 类结束
```

预期效果：浏览器收到 `Set-Cookie: theme=dark`，后续请求自动携带。

### ⚠️ 常见坑

- **坑 1：把敏感明文放 Cookie** — Cookie 可被用户看到；敏感数据应只放服务端或加密签名。
- **坑 2：忘记 SameSite** — 跨站请求和第三方嵌入场景会受影响；要按业务配置。
- **坑 3：Cookie 太大** — 浏览器大小有限，过大会增加每次请求流量。

### 进阶说明

JWT 放 Cookie 或 Authorization Header 都可行；Cookie 更适合浏览器自动携带，Header 更适合 API 客户端和移动端。

## Session（HTTP Session）

> 💡 **为什么需要 Session？**

登录后服务器需要记住用户身份和少量会话状态。Session 把状态保存在服务端，浏览器通常只保存一个 Session ID。

### 怎么用

Session（HTTP Session）在 Servlet 中通过 `HttpSession` 使用。服务端创建 Session 后，把 Session ID 写入 Cookie（常见名 `JSESSIONID`）。后续请求携带该 ID，服务器查到对应会话数据。单机项目可用内存 Session；集群项目要考虑粘性会话、共享 Session、Redis Session 或无状态 Token。

### 试一试

```java
import jakarta.servlet.http.*; // 引入 Session 相关类
import java.io.IOException; // 引入 IO 异常
public class SessionDemoServlet extends HttpServlet { // 定义 Servlet
  protected void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException { // 处理 GET
    HttpSession session = request.getSession(); // 获取或创建 Session
    session.setAttribute("userId", 1L); // 保存用户 ID
    Object userId = session.getAttribute("userId"); // 读取用户 ID
    response.getWriter().write(String.valueOf(userId)); // 输出用户 ID
  } // 方法结束
} // 类结束
```

预期效果：响应输出 `1`。

### ⚠️ 常见坑

- **坑 1：Session 存太多对象** — 内存占用高，序列化和复制成本大；只存必要身份信息。
- **坑 2：集群 Session 丢失** — 请求打到另一台机器时找不到内存 Session；要共享或无状态化。
- **坑 3：登录后不更新 Session ID** — 可能有会话固定攻击风险；认证成功后应刷新会话。

### 进阶说明

选型指南：传统后台管理可用 Session；开放 API、移动端、多端登录更常用 Token；高安全场景常结合短期访问令牌和刷新令牌。

## JSP（JavaServer Pages）

> 💡 **为什么需要 JSP？**

很多传统 Java Web 教材和老系统仍使用 JSP 生成 HTML。保留 JSP 学习能帮助你读懂历史项目、理解 Servlet 渲染模型，以及明白为什么现代项目转向前后端分离。

### 怎么用

JSP（JavaServer Pages）本质上会被容器翻译成 Servlet。它允许在 `.jsp` 文件中混合 HTML、表达式、标签库和少量脚本片段。学习阶段重点是理解请求转发到 JSP、JSP 读取 request/session 数据并渲染页面。过时原因：JSP 把视图、脚本和后端对象混在一起，不利于前后端分工、工程化构建、组件化和现代浏览器应用开发。当前替代方案：前后端分离中使用 Vue/React/Angular + REST API；服务端渲染可用 Thymeleaf、Freemarker 或模板引擎。适用范围：维护老系统、简单内部门户、教学理解 Servlet 视图转发。

### 试一试

```jsp
<%@ page contentType="text/html;charset=UTF-8" %> <%-- 设置响应编码 --%>
<p>Hello ${name}</p> <%-- 使用 EL 表达式输出 name --%>
```

预期效果：当请求域中有 `name=Alice` 时，页面显示 `Hello Alice`。

### ⚠️ 常见坑

- **坑 1：在 JSP 写大量 Java 代码** — Scriptlet 难维护；应使用 EL、JSTL 或后端控制器准备数据。
- **坑 2：把 JSP 当现代首选方案** — 新项目通常选择前后端分离或现代模板引擎。
- **坑 3：直接暴露 JSP 路径** — 推荐通过控制器转发，避免绕过权限逻辑。

### 进阶说明

JSP 不建议作为新项目核心技术，但它解释了 MVC 中 View 的早期实现方式。是否删除该知识点应由维护目标决定。

## JSTL（JavaServer Pages Standard Tag Library）

> 💡 **为什么需要 JSTL？**

如果维护 JSP 项目，页面里常见 `<c:if>`、`<c:forEach>` 等标签。JSTL 让 JSP 少写 Java 脚本，用标签完成条件、循环和格式化。

### 怎么用

JSTL（JavaServer Pages Standard Tag Library）是 JSP 标准标签库，常用核心标签库 `c` 处理条件和循环，格式化标签库处理日期、数字和国际化。过时原因：它依赖 JSP 页面渲染模型，无法满足现代前端组件化、状态管理、打包构建和 API 分离需求。当前替代方案：Vue/React 组件指令，或 Thymeleaf/Freemarker 服务端模板。适用范围：维护 JSP 老项目、理解传统 MVC 页面层、少量内网系统页面。

### 试一试

```jsp
<%@ taglib prefix="c" uri="jakarta.tags.core" %> <%-- 引入 JSTL 核心标签库 --%>
<c:forEach var="item" items="${items}"> <%-- 遍历 items 集合 --%>
  <p>${item}</p> <%-- 输出当前元素 --%>
</c:forEach> <%-- 循环结束 --%>
```

预期效果：当 `items` 是 `["a","b"]` 时，页面输出两行 `a` 和 `b`。

### ⚠️ 常见坑

- **坑 1：标签库 URI 与版本不匹配** — `javax` 与 `jakarta` 时代 URI 和依赖不同；要按容器版本选择。
- **坑 2：复杂业务写在页面标签里** — 页面只做展示逻辑，业务判断应在后端服务层完成。
- **坑 3：新项目继续堆 JSP/JSTL** — 会增加前端工程化和团队协作成本；应评估替代方案。

### 进阶说明

JSTL 与 EL 表达式通常搭配使用。学习它的目标是维护和理解，不是鼓励在现代新项目中优先采用。

## ✅ 你已经学会了什么

- [ ] 我能解释 HTML、CSS、JavaScript、Ajax 与 Java Web 接口联调的关系。
- [ ] 我能读懂 XML 基本结构，并知道它在 web.xml、Maven、MyBatis 中的作用。
- [ ] 我能编写和识别 JSON 对象、数组、字符串、数字和 null。
- [ ] 我理解 Servlet 容器如何把 HTTP 请求交给 Java 代码处理。
- [ ] 我能说明 Filter 适合处理认证、日志、编码和 CORS 等横切逻辑。
- [ ] 我能说明 Listener 监听应用、请求和 Session 生命周期事件。
- [ ] 我理解 Cookie 的写入、携带、安全属性和大小限制。
- [ ] 我理解 Session 的服务端状态、JSESSIONID、集群问题和 Token 替代方案。
- [ ] 我知道 JSP 的过时原因、当前替代方案和仍适用范围。
- [ ] 我知道 JSTL 的过时原因、当前替代方案和仍适用范围。

## 📚 延伸阅读

- 想深入了解：搜索 "Jakarta Servlet specification"
- 想深入了解：搜索 "MDN HTTP cookies"
- 想深入了解：搜索 "OWASP Session Management Cheat Sheet"
- 相关知识点：SpringMVC、SpringBoot Web、Spring Security、前端基础
