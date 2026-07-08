# 前端基础HTML、CSS、JavaScript与Vue（HTML, CSS, JavaScript and Vue）

> 📌 **适用版本**：HTML Living Standard、CSS3、现代 JavaScript ES6+、Vue 3、Quasar Framework 2.x；浏览器以现代 Chromium/Firefox/Safari 为参考。
> 🎯 **学习优先级**：常用：Java 后端开发需要能读懂页面、接口请求和前端构建边界，不要求一开始达到专业前端深度。
> 📖 **前置要求**：建议先看 12_HTTP、HTTPS与Web请求基础.md；需要理解 URL、请求、响应、JSON 和浏览器基本使用。

---

## 1. HTML（HyperText Markup Language）

> 💡 **为什么需要 HTML？**

HTML（HyperText Markup Language，超文本标记语言）描述网页结构。后端开发即使主要写 Java，也会遇到登录页、管理后台、接口文档页面、模板渲染和表单提交；读懂 HTML 才能判断字段从哪里来、按钮提交到哪里去。

### 怎么用

HTML 用标签表达结构，例如标题用 `h1`，段落用 `p`，链接用 `a`，图片用 `img`，表单用 `form`、`input`、`button`。现代 HTML 强调语义化（Semantic HTML），也就是用标签表达内容含义，而不是只用 `div` 堆布局。例如页面头部用 `header`，导航用 `nav`，主体用 `main`，文章用 `article`。

表单是后端最常接触的部分。`name` 决定提交字段名，`type` 决定输入类型，`required` 表示必填。无论前端是否校验，后端都必须再次校验，因为浏览器校验可以被绕过。补充来源：对照 MDN HTML 入门和 WHATWG HTML 标准补充语义化、可访问性与表单边界。

### 试一试

```html
<!-- 示例：最小 HTML 表单，保存为 index.html -->
<!doctype html> <!-- 声明 HTML5 文档 -->
<html lang="zh-CN"> <!-- 设置页面语言 -->
<head> <!-- 页面头部开始 -->
  <meta charset="utf-8"> <!-- 设置字符编码 -->
  <title>登录</title> <!-- 设置浏览器标题 -->
</head> <!-- 页面头部结束 -->
<body> <!-- 页面主体开始 -->
  <main> <!-- 标记主体内容 -->
    <h1>登录</h1> <!-- 页面主标题 -->
    <form action="/login" method="post"> <!-- 提交到后端登录接口 -->
      <input name="username" required> <!-- 输入用户名字段 -->
      <button type="submit">提交</button> <!-- 提交表单按钮 -->
    </form> <!-- 表单结束 -->
  </main> <!-- 主体内容结束 -->
</body> <!-- 页面主体结束 -->
</html> <!-- 文档结束 -->
```

预期效果：浏览器打开后显示一个登录标题、用户名输入框和提交按钮；点击按钮会向 `/login` 发起 POST 请求。

### ⚠️ 常见坑

- **坑 1：所有布局都用 `div`** — 语义和可访问性差；正确做法是优先使用 `header`、`main`、`nav`、`button` 等语义标签。
- **坑 2：表单字段没有 `name`** — 后端收不到字段；正确做法是为需要提交的控件设置稳定 `name`。
- **坑 3：只依赖前端 required** — 用户可绕过；正确做法是前后端都校验。

## 2. CSS（Cascading Style Sheets）

> 💡 **为什么需要 CSS？**

CSS（Cascading Style Sheets，层叠样式表）控制页面外观和布局。后端开发常需要调整管理后台页面、定位按钮错位、理解响应式布局，或者排查“接口没错但页面显示异常”的问题。

### 怎么用

CSS 由选择器、属性和值组成。选择器定位元素，属性描述样式。入门先掌握盒模型（Box Model）、层叠（Cascade）、选择器优先级、Flex 布局和响应式媒体查询。盒模型包括内容、内边距、边框和外边距；Flex 适合一维排列；Grid 适合二维网格。

样式组织要避免全局污染。小页面可以用普通 CSS；组件化项目可以用 scoped CSS、CSS Modules 或 BEM 命名。选型上，简单后台用框架组件和少量 CSS；复杂前端系统需要设计变量、组件规范和构建工具。

### 试一试

```html
<!-- 示例：HTML 内联 CSS 演示 Flex 布局 -->
<!doctype html> <!-- 声明文档类型 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<style> /* 编写页面样式 */
  .toolbar { display: flex; gap: 8px; } /* 横向排列按钮 */
  .primary { background: #2563eb; color: white; } /* 主按钮颜色 */
  button { padding: 8px 12px; border: 0; } /* 按钮基础样式 */
</style> <!-- 样式结束 -->
<div class="toolbar"> <!-- 定义工具栏容器 -->
  <button class="primary">保存</button> <!-- 主操作按钮 -->
  <button>取消</button> <!-- 次操作按钮 -->
</div> <!-- 容器结束 -->
```

预期效果：浏览器显示两个横向排列且间距为 8px 的按钮，“保存”为蓝底白字。

### ⚠️ 常见坑

- **坑 1：用大量 `!important`** — 后续覆盖困难；正确做法是调整选择器层级和样式组织。
- **坑 2：不了解盒模型** — 宽度计算错误导致溢出；正确做法是使用 `box-sizing: border-box` 并检查 padding/border。
- **坑 3：固定宽度写死** — 手机或窄屏错位；正确做法是使用百分比、Flex、Grid 和媒体查询。

## 3. JavaScript（JavaScript）

> 💡 **为什么需要 JavaScript？**

JavaScript 是浏览器中的编程语言，负责交互、数据处理、事件响应和调用后端接口。Java 后端开发需要读懂前端如何发请求、如何处理 JSON、如何把接口结果渲染到页面。

### 怎么用

现代 JavaScript 入门重点包括变量、函数、对象、数组、模块、事件、Promise 和异步函数（async/await）。变量优先用 `const`，需要重新赋值时用 `let`，避免使用旧式 `var`。函数可以处理数据，事件监听可以响应用户操作。

浏览器提供文档对象模型（Document Object Model, DOM），允许 JS 查询和修改页面元素。真实项目中不建议大量手写 DOM，而是使用 Vue、React 等框架管理界面状态；但理解 DOM 能帮助排查框架渲染结果。

### 试一试

```html
<!-- 示例：点击按钮修改文本 -->
<!doctype html> <!-- 声明 HTML 文档 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<p id="message">未保存</p> <!-- 显示状态文本 -->
<button id="save">保存</button> <!-- 定义按钮 -->
<script> /* 编写脚本 */
  const message = document.querySelector("#message"); // 获取文本元素
  const button = document.querySelector("#save"); // 获取按钮元素
  button.addEventListener("click", () => { // 监听点击事件
    message.textContent = "已保存"; // 修改页面文本
  }); // 结束事件监听
</script> <!-- 脚本结束 -->
```

预期效果：页面初始显示“未保存”，点击按钮后变成“已保存”。

### ⚠️ 常见坑

- **坑 1：把 `const` 理解为对象不可变** — `const` 只限制变量不能重新赋值；正确做法是理解对象属性仍可变。
- **坑 2：异步请求当同步结果使用** — 数据还没回来就渲染；正确做法是使用 Promise 或 async/await。
- **坑 3：直接信任前端数据** — 浏览器数据可被篡改；正确做法是后端永远重新校验权限和参数。

## 4. Ajax（Asynchronous JavaScript and XML）

> 💡 **为什么需要 Ajax？**

Ajax（Asynchronous JavaScript and XML，异步 JavaScript 和 XML）让页面不刷新就能和后端交换数据。虽然名字里有 XML，现代 Web 更多使用 JSON；登录校验、列表分页、搜索建议、保存表单都常用 Ajax 思路。

### 怎么用

现代浏览器推荐使用 `fetch` API 发起请求。GET 常用于查询，POST 常用于提交。请求 JSON 时需要设置 `Content-Type: application/json`，并用 `JSON.stringify` 序列化对象；响应 JSON 用 `response.json()` 解析。

Ajax 与普通表单提交的区别：表单提交通常刷新页面，Ajax 可以局部更新页面。后端接口要正确处理跨域资源共享（Cross-Origin Resource Sharing, CORS）、认证 Cookie 或 Token、错误状态码和幂等性。

### 试一试

```html
<!-- 示例：使用 fetch 获取公开 JSON -->
<!doctype html> <!-- 声明文档类型 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<pre id="out">加载中</pre> <!-- 显示请求结果 -->
<script> /* 编写脚本 */
  async function loadTodo() { // 定义异步函数
    const res = await fetch("https://jsonplaceholder.typicode.com/todos/1"); // 发起 GET 请求
    const data = await res.json(); // 解析 JSON 响应
    document.querySelector("#out").textContent = data.title; // 显示标题
  } // 结束函数
  loadTodo(); // 执行请求
</script> <!-- 脚本结束 -->
```

预期效果：联网打开页面后，`pre` 中显示一条 todo 标题，例如 `delectus aut autem`。

### ⚠️ 常见坑

- **坑 1：HTTP 500 仍尝试按成功处理** — 业务提示混乱；正确做法是检查 `res.ok` 和状态码。
- **坑 2：跨域错误当后端接口失败** — 浏览器安全策略拦截；正确做法是检查 CORS 响应头和请求来源。
- **坑 3：GET 请求携带敏感信息** — URL 会进入日志和历史；正确做法是敏感数据放在请求体或安全认证机制中。

### 进阶说明

实际项目常用 Axios、Vue Query 或封装的 request 工具处理拦截器、Token 刷新、统一错误提示和超时。原理仍然是浏览器发 HTTP 请求。

## 5. Vue（Vue.js）

> 💡 **为什么需要 Vue？**

Vue.js 是渐进式 JavaScript 框架（Progressive JavaScript Framework），用于构建交互式界面。Java 后端常见管理后台会用 Vue 编写，理解组件、响应式数据和路由后，才能看懂前端如何调用后端接口并展示数据。

### 怎么用

Vue 3 常用组合式 API（Composition API）。组件把模板、逻辑和样式放在一起；响应式状态用 `ref` 或 `reactive`；事件用 `@click`；属性绑定用 `:`；列表渲染用 `v-for`；条件渲染用 `v-if`。

Vue 与原生 JavaScript 的区别是：你不需要手动频繁操作 DOM，而是修改状态，Vue 根据状态更新页面。与 React 相比，Vue 模板更接近 HTML，入门成本较低；React 生态更广，函数式写法更强。选型上，国内后台管理和中小团队常选 Vue；跨端生态或大型前端团队也可能选 React。

### 试一试

```html
<!-- 示例：使用 Vue 3 CDN 创建计数器 -->
<!doctype html> <!-- 声明文档类型 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<div id="app"> <!-- Vue 挂载点 -->
  <button @click="count++">点击 {{ count }}</button> <!-- 点击后计数加一 -->
</div> <!-- 挂载点结束 -->
<script src="https://unpkg.com/vue@3/dist/vue.global.js"></script> <!-- 引入 Vue -->
<script> /* 编写 Vue 应用 */
  const { createApp, ref } = Vue; // 获取 Vue API
  createApp({ // 创建应用
    setup() { // 组合式入口
      const count = ref(0); // 定义响应式计数
      return { count }; // 暴露给模板
    } // 结束 setup
  }).mount("#app"); // 挂载到页面
</script> <!-- 脚本结束 -->
```

预期效果：页面显示按钮“点击 0”，每点击一次数字加 1。

### ⚠️ 常见坑

- **坑 1：直接修改 DOM 绕过 Vue 状态** — 页面状态和数据不一致；正确做法是修改响应式数据。
- **坑 2：`v-for` 不写稳定 key** — 列表更新时状态错乱；正确做法是使用业务唯一 ID 作为 `:key`。
- **坑 3：把所有逻辑写在一个组件** — 难维护；正确做法是按页面、表单、列表、弹窗拆分组件。

## 6. Quasar Framework（Quasar Framework）

> 💡 **为什么需要 Quasar Framework？**

原路线把 Quasar Framework 放在“云原生”下，这是需要纠偏的分类。Quasar Framework 实际是基于 Vue 的前端框架（Frontend Framework），用于构建 Web、移动端、桌面端和浏览器扩展界面；它不是 Kubernetes、容器、服务网格那类云原生基础设施。

### 怎么用

Quasar 提供大量 UI 组件、布局系统、主题、图标、构建 CLI 和多平台打包能力。使用它前应先理解 HTML、CSS、JavaScript 和 Vue，否则会把组件当黑盒，不知道如何处理状态、事件和接口请求。

Quasar 与 Element Plus、Ant Design Vue 的差异在于定位。Element Plus 更常用于中后台 Web；Ant Design Vue 适合企业级设计体系；Quasar 强在“一套 Vue 代码覆盖多端”和丰富内置能力。选型上，如果只是 Java 管理后台，Element Plus 或 Ant Design Vue 更常见；如果需要同时做 Web、移动端样式和桌面壳，Quasar 值得考虑。补充来源：对照 Quasar 官方文档、Vue 官方文档和前端框架入门大纲，明确 Quasar 的真实分类并补充选型对比。

### 试一试

```html
<!-- 示例：用 Quasar CDN 创建按钮 -->
<!doctype html> <!-- 声明文档类型 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<link href="https://cdn.jsdelivr.net/npm/quasar@2/dist/quasar.prod.css" rel="stylesheet"> <!-- 引入样式 -->
<div id="q-app"> <!-- Quasar 应用挂载点 -->
  <q-btn color="primary" label="保存" @click="saved = true"></q-btn> <!-- 定义按钮 -->
  <p>{{ saved ? "已保存" : "未保存" }}</p> <!-- 显示保存状态 -->
</div> <!-- 挂载点结束 -->
<script src="https://unpkg.com/vue@3/dist/vue.global.prod.js"></script> <!-- 引入 Vue -->
<script src="https://cdn.jsdelivr.net/npm/quasar@2/dist/quasar.umd.prod.js"></script> <!-- 引入 Quasar -->
<script> /* 创建应用 */
  const app = Vue.createApp({ // 创建 Vue 应用
    data: () => ({ saved: false }) // 定义页面状态
  }); // 应用定义结束
  app.use(Quasar); // 安装 Quasar 插件
  app.mount("#q-app"); // 挂载应用
</script> <!-- 脚本结束 -->
```

预期效果：页面显示一个 Quasar 样式按钮和“未保存”；点击按钮后文本变为“已保存”。

### ⚠️ 常见坑

- **坑 1：把 Quasar 当云原生技术** — 分类错误会影响学习路径；正确做法是把它放在 Vue 前端框架生态中学习。
- **坑 2：没学 Vue 就直接用 Quasar** — 组件事件和响应式状态看不懂；正确做法是先学 Vue 基础。
- **坑 3：为简单页面引入完整框架** — 构建复杂度增加；正确做法是按项目规模选择原生、轻量组件库或 Quasar。

### 进阶说明

Quasar 支持 SPA、SSR、PWA、移动端和 Electron 等模式。后端学习者只需先能读懂 Quasar 页面如何调用接口，深入多端构建可放到前端专项学习。

## 7. 浏览器开发者工具（Browser DevTools）

> 💡 **为什么需要浏览器开发者工具？**

前端问题不能只看代码猜。浏览器开发者工具（Browser DevTools）可以直接查看 DOM、CSS、网络请求、控制台错误、性能和存储状态，是定位“页面没显示”“接口没请求”“Cookie 没带上”“样式被覆盖”的第一工具。

### 怎么用

常用面板包括 Elements、Console、Network、Application。Elements 查看 HTML 结构和 CSS 优先级；Console 查看 JavaScript 报错和打印；Network 查看每个请求的 URL、方法、状态码、请求头、响应头、请求体和响应体；Application 查看 Cookie、LocalStorage、SessionStorage。

后端联调时，Network 最重要。接口失败不要只看页面提示，要点开请求确认：路径是否正确、方法是否正确、状态码是多少、请求体是否符合后端 DTO、响应是否是 JSON、Cookie 或 Authorization 是否发送。补充来源：对照 Chrome DevTools、MDN 调试入门和常见 Web 入门大纲补充本节，因为原路线只列技术名，没有说明如何排查前后端交互。

### 试一试

```html
<!-- 示例：在控制台观察按钮事件 -->
<!doctype html> <!-- 声明文档类型 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<button id="debug">调试</button> <!-- 定义按钮 -->
<script> /* 编写脚本 */
  document.querySelector("#debug").addEventListener("click", () => { // 监听点击
    console.log("clicked"); // 控制台输出 clicked
  }); // 结束监听
</script> <!-- 脚本结束 -->
```

预期效果：浏览器打开 DevTools 的 Console，点击按钮后看到 `clicked`；Elements 面板可查看按钮节点。

### ⚠️ 常见坑

- **坑 1：只看页面提示不看 Network** — 错误原因可能被前端统一提示隐藏；正确做法是查看真实请求和响应。
- **坑 2：控制台有红色报错却继续查后端** — JS 报错可能导致请求根本没发出；正确做法是先清理前端运行错误。
- **坑 3：忽略缓存** — 旧 JS 或旧接口响应影响判断；正确做法是在 DevTools 勾选 Disable cache 后刷新。

### 进阶说明

性能面板、Lighthouse 和 Coverage 可用于分析加载性能和未使用资源。后端学习者先掌握 Network、Console 和 Application 即可满足大多数联调场景。

## 8. npm、Vite 与前端构建（npm, Vite and Frontend Build）

> 💡 **为什么需要前端构建？**

现代 Vue 项目通常不是直接写一个 HTML 文件上线，而是通过 npm 安装依赖，用 Vite、Webpack 等构建工具把组件、模块、样式和静态资源打包成浏览器可运行的文件。Java 后端需要理解这条链路，才能处理前端项目启动、接口代理、构建产物和部署目录。

### 怎么用

npm 是 Node.js 生态的包管理工具，`package.json` 记录依赖和脚本，`node_modules` 保存安装包，`package-lock.json` 锁定依赖版本。Vite 是现代前端构建工具，开发时提供快速 dev server，生产时输出静态文件到 `dist`。

常见命令是 `npm install` 安装依赖，`npm run dev` 启动开发服务，`npm run build` 构建生产产物。后端项目集成前端时，可以把 `dist` 放到 Nginx，也可以由 Spring Boot 提供静态资源，但中大型项目通常前后端分离部署。补充来源：对照 npm、Vite、Vue 官方文档补充本节。

### 试一试

```json
{
  "scripts": { 
    "dev": "vite", 
    "build": "vite build" 
  },
  "dependencies": { 
    "vue": "^3.4.0" 
  },
  "devDependencies": { 
    "vite": "^5.0.0", 
    "@vitejs/plugin-vue": "^5.0.0" 
  }
}
```

预期效果：保存为 `package.json` 后，在完整 Vue/Vite 项目中执行 `npm run dev` 会启动开发服务器，执行 `npm run build` 会生成 `dist` 构建产物。

### ⚠️ 常见坑

- **坑 1：把 `node_modules` 提交到 Git** — 仓库巨大且依赖不可控；正确做法是提交 `package.json` 和锁文件。
- **坑 2：开发代理和生产地址混淆** — 本地 `/api` 可用，上线后 404；正确做法是区分 Vite dev proxy、Nginx 代理和后端地址。
- **坑 3：Node 版本不一致** — 依赖安装失败；正确做法是用 `.nvmrc`、Volta 或团队文档固定版本。

### 进阶说明

Webpack 仍存在于大量老项目中，Vite 是新 Vue 项目常见选择。后端同学不必深入 loader/plugin 原理，但要能执行安装、启动、构建和定位依赖问题。

## 9. 前后端接口联调（Frontend-Backend API Integration）

> 💡 **为什么需要前后端接口联调？**

HTML、CSS、JavaScript、Vue 学完后，真正的业务页面仍然要依赖后端接口。接口联调解决字段名称不一致、状态码约定不一致、跨域、认证、分页格式、错误提示和时间格式等问题，是 Java 后端与前端协作最频繁的场景。

### 怎么用

联调前先约定接口契约：URL、HTTP 方法、请求参数、请求体、响应结构、错误码、认证方式和示例。后端可用 OpenAPI/Swagger 输出文档，前端可用 Mock 数据并行开发。联调时优先用 Postman、curl 或浏览器 Network 验证接口，再判断是前端处理问题还是后端返回问题。

常见约定包括：列表接口返回 `items` 和 `total`；时间使用 ISO 8601 或统一时间戳；金额用整数分或字符串，避免浮点误差；错误响应包含 `code`、`message` 和可选 `details`。这些约定比“能请求成功”更重要，因为它们影响长期可维护性。补充来源：对照 MDN HTTP、OpenAPI 规范和 Vue 请求实践补充本节。

### 试一试

```js
// 示例：封装一个最小请求函数
async function getUsers() { // 定义获取用户函数
  const res = await fetch("/api/users?page=1"); // 请求用户列表
  if (!res.ok) throw new Error("request failed"); // 状态码异常时抛错
  return await res.json(); // 解析 JSON 响应
} // 结束函数

getUsers().then(data => console.log(data)); // 输出：接口返回的 JSON
```

预期效果：后端提供 `/api/users?page=1` 时，控制台输出用户列表 JSON；状态码非 2xx 时抛出错误。

### ⚠️ 常见坑

- **坑 1：字段命名临时口头约定** — 前后端实现不一致；正确做法是写入接口文档和示例。
- **坑 2：所有错误都返回 200** — 前端和监控难以区分失败；正确做法是合理使用 HTTP 状态码和业务错误码。
- **坑 3：跨域只在前端绕** — 生产仍可能失败；正确做法是在后端网关或服务端正确配置 CORS。

### 进阶说明

复杂团队会使用 OpenAPI 生成类型、Mock Server 和接口测试，减少手写 DTO 与前端类型不一致的问题。Java 后端可以把接口文档纳入 CI，避免文档和实现脱节。

## 10. 前端安全基础（Frontend Security Basics）

> 💡 **为什么需要前端安全基础？**

前端代码运行在用户浏览器里，用户可以查看、修改、重放请求。Java 后端如果不了解前端安全边界，容易把权限判断、价格计算、角色标识等关键逻辑放到浏览器，导致越权、篡改和数据泄露。

### 怎么用

先掌握三个常见风险：跨站脚本（Cross-Site Scripting, XSS）、跨站请求伪造（Cross-Site Request Forgery, CSRF）和敏感信息泄露。XSS 是攻击者把恶意脚本注入页面；CSRF 是诱导已登录用户浏览器带着 Cookie 发起非预期请求；敏感信息泄露包括把 Token、密码、内部接口地址或用户隐私暴露到页面、日志和本地存储。

前端可以做输入限制、输出转义、内容安全策略（Content Security Policy, CSP）和用户体验提示，但最终权限、金额、库存、角色和数据范围必须由后端校验。Cookie 认证要关注 `HttpOnly`、`Secure`、`SameSite`；Token 存储要权衡 XSS 风险和使用便利。补充来源：对照 MDN Web Security、OWASP Top 10 和 Vue 安全指南补充本节。

### 试一试

```html
<!-- 示例：使用 textContent 避免把用户输入当 HTML 执行 -->
<!doctype html> <!-- 声明文档类型 -->
<meta charset="utf-8"> <!-- 设置编码 -->
<div id="out"></div> <!-- 输出容器 -->
<script> /* 编写脚本 */
  const userInput = "<img src=x onerror=alert(1)>"; // 模拟恶意输入
  const out = document.querySelector("#out"); // 获取输出元素
  out.textContent = userInput; // 按文本输出而不是执行 HTML
</script> <!-- 脚本结束 -->
```

预期效果：页面显示原始字符串 `<img src=x onerror=alert(1)>`，不会弹窗执行脚本。

### ⚠️ 常见坑

- **坑 1：用 `innerHTML` 渲染用户输入** — 容易触发 XSS；正确做法是使用文本渲染或可信 HTML 白名单。
- **坑 2：把角色和价格只放在前端判断** — 用户可篡改请求；正确做法是后端重新计算和鉴权。
- **坑 3：长期 Token 放 LocalStorage 且无防护** — XSS 后可被读取；正确做法是结合 HttpOnly Cookie、短期令牌和刷新机制评估。

### 进阶说明

Vue 默认会转义模板插值，降低 XSS 风险，但 `v-html` 会渲染 HTML，需要非常谨慎。后端返回富文本时应做服务端清洗，并配合 CSP 限制脚本来源。

## 11. TypeScript 入门（TypeScript）

> 💡 **为什么需要 TypeScript？**

现代 Vue、Quasar 和大型前端项目越来越常用 TypeScript。TypeScript 是 JavaScript 的类型化超集（Typed Superset），可以在开发阶段发现字段名写错、参数类型不匹配、接口响应结构不一致等问题。Java 后端同学读前端代码时，如果完全不了解类型声明，会看不懂 `interface`、泛型和组件 props。

### 怎么用

TypeScript 给变量、函数参数、返回值和对象结构添加类型。例如接口返回用户列表，可以定义 `User` 类型，要求每个用户都有 `id` 和 `name`。类型只在编译或开发阶段检查，浏览器最终运行的仍是 JavaScript。

在 Vue 3 中，常见写法是 `<script setup lang="ts">`。组件 props、接口响应、表单模型都可以定义类型。后端接口文档如果使用 OpenAPI，也可以生成前端 TypeScript 类型，减少 Java DTO 和前端对象结构不一致。补充来源：对照 TypeScript 官方 Handbook、Vue TypeScript 指南和 Quasar TypeScript 文档补充本节。

TypeScript 与 Java 类型系统不同。它更偏结构类型（Structural Typing），对象只要结构匹配就可赋值；Java 更偏名义类型（Nominal Typing），类名和继承关系更重要。理解这个差异后，Java 开发者读 TS 时不会强行套用 Java 类继承思维。

### 试一试

```ts
// 示例：用 TypeScript 描述接口返回对象
type User = { id: number; name: string }; // 定义用户类型

function displayName(user: User): string { // 定义带类型的函数
  return `${user.id}:${user.name}`; // 返回格式化文本
} // 结束函数

const user: User = { id: 1, name: "Tom" }; // 创建符合类型的对象
console.log(displayName(user)); // 输出：1:Tom
```

预期效果：使用 TypeScript 编译运行后输出 `1:Tom`；如果把 `id` 写成字符串，编辑器会提前提示类型错误。

### ⚠️ 常见坑

- **坑 1：把 `any` 当万能解决方案** — 类型检查失效；正确做法是尽量定义明确类型，确实未知时用 `unknown` 并做判断。
- **坑 2：以为类型检查能替代后端校验** — 浏览器代码仍可被绕过；正确做法是后端继续校验 DTO 和权限。
- **坑 3：前后端类型手写两份长期不同步** — 联调频繁出错；正确做法是用 OpenAPI、代码生成或共享契约降低漂移。

### 进阶说明

TypeScript 的泛型、联合类型、类型缩小和工具类型很强，但初学者先掌握对象类型、函数类型、可选字段和接口响应类型即可。读懂项目后再深入类型体操。

## 12. Vue Router 与 Pinia（Vue Router and Pinia）

> 💡 **为什么需要 Vue Router 与 Pinia？**

真实后台应用不会只有一个按钮组件。它通常有登录页、用户列表、订单详情、权限菜单和多个页面状态。Vue Router 负责前端路由（Routing），Pinia 负责全局状态管理（State Management），二者是 Vue 生态中读懂中后台项目结构的关键。

### 怎么用

Vue Router 把 URL 路径映射到组件，例如 `/users` 显示用户列表，`/orders/1` 显示订单详情。后端同学要特别理解“前端路由”和“后端接口路由”的区别：前端路由决定浏览器里显示哪个组件，后端接口路由决定 HTTP 请求由哪个控制器处理。部署单页应用（Single Page Application, SPA）时，刷新 `/users` 需要 Nginx 或后端回退到 `index.html`，否则可能 404。

Pinia 用于保存跨组件共享状态，例如当前用户、权限菜单、主题、购物车和临时筛选条件。简单父子组件通信不需要全局状态；多个页面都需要且生命周期较长的数据，才适合放进 Pinia。补充来源：对照 Vue Router、Pinia 官方文档和 Vue 入门项目大纲补充本节。

### 试一试

```js
// 示例：最小路由配置片段
import { createRouter, createWebHistory } from "vue-router"; // 引入路由 API
import UserPage from "./UserPage.vue"; // 引入用户页面组件

const router = createRouter({ // 创建路由实例
  history: createWebHistory(), // 使用浏览器 history 模式
  routes: [{ path: "/users", component: UserPage }] // 配置路径和组件
}); // 路由实例结束

export default router; // 导出给 Vue 应用使用
```

预期效果：在完整 Vue 项目中访问 `/users` 时渲染 `UserPage` 组件；刷新该路径时需要服务端支持 SPA 回退。

### ⚠️ 常见坑

- **坑 1：把前端路由当后端接口** — `/users` 页面路径不等于 `/api/users` 接口；正确做法是区分页面路由和 API 路由。
- **坑 2：所有状态都放 Pinia** — 全局状态膨胀；正确做法是局部状态留在组件，跨页面共享再提升。
- **坑 3：history 模式部署后刷新 404** — 服务端不知道前端路径；正确做法是配置 Nginx 或后端回退到 `index.html`。

### 进阶说明

权限路由是中后台常见场景。前端可以按用户权限隐藏菜单，但后端仍必须校验接口权限；前端路由守卫只改善用户体验，不能作为安全边界。

## 13. Vue 组件通信（Vue Component Communication）

> 💡 **为什么需要 Vue 组件通信？**

Vue 页面通常由多个组件组成，例如搜索表单、表格、分页器、弹窗和按钮工具栏。组件通信（Component Communication）解决数据如何从父组件传给子组件、子组件如何通知父组件、兄弟组件如何共享状态的问题。

### 怎么用

最基本规则是：父传子用 props，子传父用事件。父组件把 `user` 传给子组件，子组件不应直接修改 props，而是通过 `emit` 通知父组件修改。跨多层组件的小范围共享可以用 provide/inject；跨页面或长期共享状态可以用 Pinia。补充来源：对照 Vue 官方组件基础、组件事件、provide/inject 和 Pinia 文档补充本节。

后端开发读 Vue 代码时，可以按数据流追踪问题：接口在哪里请求，结果传给哪个组件，用户操作触发哪个事件，事件最终是否调用后端接口。这样排查页面不刷新、弹窗不关闭、列表不更新会更有方向。

组件通信还影响接口设计。列表页常把分页、筛选条件保存在父组件，表格组件只负责展示和触发排序事件；弹窗组件通常通过 props 接收初始数据，通过 emit 返回保存动作。这样前端组件边界清晰，后端也更容易判断哪个接口为列表服务、哪个接口为详情服务、哪个接口为保存服务。如果组件之间绕过父组件互相修改数据，页面短期看似方便，长期会导致状态来源不明；接口联调时也很难判断究竟是请求没发、父组件没更新，还是子组件没有正确响应 props 变化。

### 试一试

```vue
<!-- 示例：子组件通过事件通知父组件 -->
<script setup> // 使用 Vue script setup
const emit = defineEmits(["save"]); // 声明 save 事件
function submit() { // 定义提交函数
  emit("save", "Tom"); // 向父组件发送数据
} // 结束函数
</script> <!-- 脚本结束 -->

<template> <!-- 模板开始 -->
  <button @click="submit">保存</button> <!-- 点击后触发事件 -->
</template> <!-- 模板结束 -->
```

预期效果：在完整 Vue 项目中，父组件监听 `@save` 后可以收到 `"Tom"`，再决定是否调用后端保存接口。

### ⚠️ 常见坑

- **坑 1：子组件直接修改 props** — 数据来源混乱；正确做法是 emit 事件让父组件修改。
- **坑 2：所有通信都上 Pinia** — 简单父子通信变复杂；正确做法是先用 props/emit。
- **坑 3：事件命名不表达业务** — `change`、`click1` 难理解；正确做法是用 `save`、`remove-user` 等业务名称。

### 进阶说明

组件通信的核心是单向数据流。数据向下传递，事件向上传递；当这种模式变得太绕，说明状态可能需要提升到 Pinia 或重新拆分组件边界。排查问题时可以沿着“接口响应、父组件状态、props 传递、子组件事件、父组件回调”这条链路逐步确认。这样既能定位前端显示问题，也能帮助后端判断接口是否真的被调用、参数是否来自正确的组件状态。多人协作时，还应在组件命名、事件命名和接口字段命名之间保持一致，减少联调沟通成本。评审时可以顺着数据流检查一次，确认没有隐藏的双向修改，也要确认失败状态、加载状态和空数据状态都能被正确传递和展示，避免用户只看到空白页面，并保证操作反馈清楚可见，便于开发、测试和产品共同确认问题，减少重复沟通，提升交付质量，确保质量稳定。

---

### ✅ 你已经学会了什么

- [ ] 我能用 HTML 描述页面结构、表单字段和提交目标。
- [ ] 我理解语义化 HTML、表单 `name` 和前后端双重校验的重要性。
- [ ] 我能用 CSS 设置基础样式、盒模型和 Flex 布局。
- [ ] 我能避免滥用 `!important`、固定宽度和错误盒模型。
- [ ] 我能用 JavaScript 处理 DOM、事件、变量和基础交互。
- [ ] 我理解异步请求不能按同步结果处理。
- [ ] 我能用 Ajax/fetch 调用后端接口并解析 JSON。
- [ ] 我能说明 CORS、状态码和请求体对后端接口联调的影响。
- [ ] 我能用 Vue 创建响应式计数器并理解组件状态。
- [ ] 我能说明 Vue 与原生 DOM 操作、React 的基本差异。
- [ ] 我能纠正 Quasar Framework 的分类：它是 Vue 前端框架，不是云原生基础设施。
- [ ] 我能根据后台管理、多端应用和团队生态选择 Vue 组件框架。
- [ ] 我能用浏览器开发者工具查看 DOM、Console、Network 和存储状态。
- [ ] 我能理解 npm、`package.json`、Vite 开发服务和生产构建产物。
- [ ] 我能按接口契约完成前后端联调并定位状态码、字段、跨域和认证问题。
- [ ] 我能说明 XSS、CSRF、Cookie 属性和前后端权限边界的基本要求。
- [ ] 我能读懂 TypeScript 的基础类型、对象类型和 Vue 项目中的类型声明。
- [ ] 我能区分 Vue Router 页面路由、后端 API 路由和 Pinia 全局状态。
- [ ] 我能用 props、emit、provide/inject 和 Pinia 判断 Vue 组件间数据流。

### 📚 延伸阅读

- 想深入了解：搜索 "MDN HTML basics"
- 想深入了解：搜索 "MDN CSS layout"
- 想深入了解：搜索 "MDN JavaScript guide"
- 想深入了解：搜索 "Vue 3 official guide"
- 想深入了解：搜索 "Quasar Framework official documentation"
- 想深入了解：搜索 "Chrome DevTools official documentation"
- 想深入了解：搜索 "Vite official guide"
- 想深入了解：搜索 "OpenAPI Specification"
- 想深入了解：搜索 "MDN Web security"
- 想深入了解：搜索 "OWASP Top 10"
- 想深入了解：搜索 "TypeScript handbook official"
- 想深入了解：搜索 "Vue TypeScript guide"
- 想深入了解：搜索 "Vue Router official guide"
- 想深入了解：搜索 "Pinia official guide"
- 想深入了解：搜索 "Vue component events props provide inject"
- 相关知识点：HTTP、HTTPS、JSON 与 Web 请求（见 12_HTTP、HTTPS与Web请求基础.md）
