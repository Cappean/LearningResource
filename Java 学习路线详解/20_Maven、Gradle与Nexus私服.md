# Maven、Gradle与Nexus私服（Maven, Gradle and Nexus Repository）

> 📌 **适用版本**：Maven 3.9+/4.x、Gradle 8.x/9.x、Sonatype Nexus Repository 3；概念长期通用。
> 🎯 **学习优先级**：必学：构建、依赖、插件、多模块和私服决定项目能否稳定交付。
> 📖 **前置要求**：建议先看 01_Java编程基础.md，了解 JDK、包名、编译运行和基本项目结构。

---

## 1. Maven 基础与构建生命周期

> 💡 **为什么需要 Maven？**

手动下载 jar、设置 classpath、编译、测试、打包，很快会在团队协作中失控。Maven 用项目对象模型（Project Object Model, POM）描述项目、依赖和构建流程，让任何人都能用同一命令复现构建。

#### 怎么用

Maven 项目核心文件是 `pom.xml`。标准目录是 `src/main/java`、`src/main/resources`、`src/test/java`。常用生命周期阶段包括 `validate`、`compile`、`test`、`package`、`verify`、`install`、`deploy`。执行后面的阶段会自动执行前面的阶段，例如 `mvn package` 会先编译和测试。

Maven 的优势是约定稳定、生态成熟、企业使用广。它适合绝大多数 Java 后端项目，尤其是多模块、依赖治理和私服发布。补充来源：Apache Maven 官方 Getting Started、POM Reference、Lifecycle Guide。

#### 试一试

```xml
<project> <!-- Maven 项目根节点 -->
  <modelVersion>4.0.0</modelVersion> <!-- POM 模型版本 -->
  <groupId>com.example</groupId> <!-- 组织或公司标识 -->
  <artifactId>demo</artifactId> <!-- 项目标识 -->
  <version>1.0.0</version> <!-- 项目版本 -->
  <properties> <!-- 项目属性 -->
    <maven.compiler.release>17</maven.compiler.release> <!-- 编译目标 JDK -->
  </properties> <!-- 结束属性 -->
</project> <!-- 结束项目 -->
```

预期效果：执行 `mvn package` 时，Maven 按标准目录编译并在 `target` 目录生成构建产物。

#### ⚠️ 常见坑

- **坑 1：本机能跑但别人不能跑** — 依赖未写入 POM 或使用本地 jar；应把依赖声明到 POM，并通过仓库解析。
- **坑 2：跳过测试成为习惯** — `-DskipTests` 会降低交付质量；只在明确场景临时使用。
- **坑 3：版本号随意改** — SNAPSHOT 和 Release 含义不同；团队要约定发布版本和快照版本策略。

#### 进阶说明

Maven 4 改进了构建和模型能力，但 Maven 3.9 仍大量使用。学习重点放在生命周期、依赖解析、插件和多模块，它们跨版本稳定。

## 2. Maven 依赖管理、插件与配置

> 💡 **为什么需要依赖管理和插件？**

项目依赖上百个库时，版本冲突、传递依赖和重复 jar 会导致运行期错误。插件（Plugin）负责把编译、测试、打包、代码检查和发布接入生命周期，依赖管理则让版本可控。

#### 怎么用

依赖坐标由 `groupId`、`artifactId`、`version` 组成。`scope` 控制依赖作用范围，常见有 compile、provided、runtime、test。`dependencyManagement` 只管理版本，不会自动引入依赖；子模块仍要声明依赖本身。插件配置放在 `build.plugins` 或 `pluginManagement` 中。公司项目还会配置镜像、仓库、代理和认证，通常写在 `settings.xml`。

#### 试一试

```xml
<dependencies> <!-- 依赖列表 -->
  <dependency> <!-- 声明 JUnit 依赖 -->
    <groupId>org.junit.jupiter</groupId> <!-- 组织 ID -->
    <artifactId>junit-jupiter</artifactId> <!-- 构件 ID -->
    <version>5.10.2</version> <!-- 依赖版本 -->
    <scope>test</scope> <!-- 仅测试使用 -->
  </dependency> <!-- 结束依赖 -->
</dependencies> <!-- 结束依赖列表 -->
```

预期效果：测试代码可以使用 JUnit 5，主代码不会把它作为运行时依赖发布。

#### ⚠️ 常见坑

- **坑 1：不知道依赖从哪里来** — 传递依赖可能引入旧版本；用 `mvn dependency:tree` 查看来源。
- **坑 2：`dependencyManagement` 当依赖列表** — 它只锁版本，不引入 jar；模块仍需在 `dependencies` 中声明。
- **坑 3：把私服账号写进 POM** — POM 会提交仓库；认证应放 `settings.xml` 或 CI 密钥。

#### 进阶说明

BOM（Bill of Materials）适合统一一组依赖版本，例如 Spring Boot dependency management。它能减少版本冲突，但不代表可以忽略兼容性说明。

## 3. Maven 子父工程与多模块打包

> 💡 **为什么需要子父工程和多模块？**

一个企业项目通常有接口模块、领域模块、服务模块、Web 模块和基础设施模块。多模块构建让它们共享版本、插件和依赖约束，同时按依赖顺序一次性构建。

#### 怎么用

父工程通常使用 `packaging` 为 `pom`，在 `modules` 中列出子模块，在 `dependencyManagement` 和 `pluginManagement` 中统一版本。子模块通过 `parent` 继承父工程配置。模块拆分要按职责，而不是按人数或随意命名；常见拆分有 `api`、`domain`、`service`、`web`、`infra`。

#### 试一试

```xml
<project> <!-- 父工程 POM -->
  <modelVersion>4.0.0</modelVersion> <!-- POM 模型版本 -->
  <groupId>com.example</groupId> <!-- 组织 ID -->
  <artifactId>shop-parent</artifactId> <!-- 父工程 ID -->
  <version>1.0.0</version> <!-- 统一版本 -->
  <packaging>pom</packaging> <!-- 父工程不产出 jar -->
  <modules> <!-- 子模块列表 -->
    <module>shop-api</module> <!-- API 模块 -->
    <module>shop-web</module> <!-- Web 模块 -->
  </modules> <!-- 结束模块列表 -->
</project> <!-- 结束父工程 -->
```

预期效果：在父工程执行 `mvn package`，Maven 会按模块依赖顺序构建 `shop-api` 和 `shop-web`。

#### ⚠️ 常见坑

- **坑 1：模块循环依赖** — `web` 依赖 `service`，`service` 又依赖 `web` 会构建失败；应抽出公共接口或重划边界。
- **坑 2：父工程和聚合工程混淆** — 父工程负责继承配置，聚合工程负责一起构建；它们常合一，但概念不同。
- **坑 3：所有模块互相依赖** — 多模块失去边界；应控制依赖方向，底层模块不依赖上层模块。

#### 进阶说明

多模块不是越细越好。拆分粒度要服务编译速度、职责边界和复用能力；过度拆分会带来依赖治理和发布复杂度。

## 4. Gradle 基础、构建与依赖管理

> 💡 **为什么需要 Gradle？**

Gradle 用声明式构建脚本和增量构建提升灵活性，Android、Kotlin、多语言和大型构建中很常见。学习 Gradle 能帮助你维护现代项目，也能理解 Maven 之外的构建模型。

#### 怎么用

Gradle 常用 Kotlin DSL 的 `build.gradle.kts`，也支持 Groovy DSL。插件通过 `plugins` 块启用，依赖通过 `dependencies` 声明，仓库通过 `repositories` 配置。常用任务有 `build`、`test`、`clean`、`bootJar`。Gradle Wrapper（`gradlew`）用于固定团队构建版本，项目应提交 wrapper 文件。

#### 试一试

```kotlin
plugins { // 插件声明
    java // 启用 Java 插件
} // 结束插件

repositories { // 仓库配置
    mavenCentral() // 使用 Maven Central
} // 结束仓库

dependencies { // 依赖配置
    testImplementation("org.junit.jupiter:junit-jupiter:5.10.2") // 测试依赖
} // 结束依赖

tasks.test { // 测试任务配置
    useJUnitPlatform() // 使用 JUnit 5 平台
} // 结束测试配置
```

预期效果：执行 `./gradlew test` 会下载 JUnit 5 并运行测试。Windows 可使用 `gradlew.bat test`。

#### ⚠️ 常见坑

- **坑 1：不用 Wrapper** — 团队成员 Gradle 版本不同会导致构建差异；项目应统一使用 `gradlew`。
- **坑 2：随意写复杂脚本逻辑** — 构建脚本太灵活会难维护；公共逻辑应抽成约定插件或版本目录。
- **坑 3：Maven scope 直接套用** — Gradle 使用 `implementation`、`api`、`runtimeOnly`、`testImplementation` 等配置，语义不同。

#### 进阶说明

Maven 与 Gradle 横向选择：Maven 规则稳定、学习成本低、企业存量多；Gradle 灵活、增量构建强、适合复杂构建和 Android。普通 Java 后端二者都可用，团队熟悉度和现有生态往往比工具特性更关键。

## 5. Gradle 多项目、插件与配置

> 💡 **为什么需要 Gradle 多项目？**

大型项目也需要共享版本、统一插件和按依赖顺序构建。Gradle 多项目构建（Multi-project Build）通过 `settings.gradle.kts` 包含子项目，并在根构建中统一公共配置。

#### 怎么用

`settings.gradle.kts` 用 `include` 声明子项目。根项目可使用 `subprojects` 或 convention plugin 统一 Java 版本、仓库和测试配置。依赖子项目时使用 `implementation(project(":module-name"))`。更现代的做法是使用版本目录（Version Catalog）管理依赖坐标，减少版本散落。

#### 试一试

```kotlin
// settings.gradle.kts // 文件名说明
pluginManagement { repositories { gradlePluginPortal() } } // 配置插件仓库
dependencyResolutionManagement { repositories { mavenCentral() } } // 配置依赖仓库
rootProject.name = "shop" // 设置根项目名
include("shop-api", "shop-web") // 包含两个子项目
```

预期效果：执行 `./gradlew projects` 能看到 `shop-api` 和 `shop-web` 两个子项目。

#### ⚠️ 常见坑

- **坑 1：根项目配置过重** — 所有子项目都被强行套同一配置；应按 Java、Web、发布等场景拆约定插件。
- **坑 2：子项目路径和目录不一致** — `include` 名称要和目录对应，或显式配置 projectDir。
- **坑 3：版本散落在各模块** — 升级成本高；用版本目录或平台依赖统一版本。

#### 进阶说明

Gradle 的配置缓存、构建缓存和增量编译能显著提升大型项目速度，但要求构建脚本遵循可缓存规则。初学者先保证脚本简单可读，再逐步优化性能。

## 6. Nexus 私服搭建与发布

> 💡 **为什么需要 Nexus 私服？**

公司项目不能完全依赖公网仓库，也需要发布内部 jar、缓存第三方依赖、统一审计开源组件。Nexus Repository 是常见制品仓库（Artifact Repository），可以代理 Maven Central、托管内部 Release 和 Snapshot，并给 CI/CD 提供稳定依赖源。

#### 怎么用

Nexus 通常创建三类 Maven 仓库：proxy 代理公网仓库，hosted 托管内部制品，group 聚合多个仓库给开发者使用。Maven 发布需要在 POM 中配置 `distributionManagement`，账号写在 `settings.xml` 的 server 中。Gradle 发布使用 `maven-publish` 插件配置仓库地址和凭据。搭建时要配置存储、备份、权限、HTTPS、匿名访问策略和清理策略。

#### 试一试

```xml
<distributionManagement> <!-- 发布仓库配置 -->
  <repository> <!-- Release 仓库 -->
    <id>nexus-releases</id> <!-- 对应 settings.xml 的 server id -->
    <url>https://nexus.example.com/repository/maven-releases/</url> <!-- Release 地址 -->
  </repository> <!-- 结束 Release -->
  <snapshotRepository> <!-- Snapshot 仓库 -->
    <id>nexus-snapshots</id> <!-- 对应 settings.xml 的 server id -->
    <url>https://nexus.example.com/repository/maven-snapshots/</url> <!-- Snapshot 地址 -->
  </snapshotRepository> <!-- 结束 Snapshot -->
</distributionManagement> <!-- 结束发布配置 -->
```

预期效果：执行 `mvn deploy` 时，Release 版本发布到 releases 仓库，`-SNAPSHOT` 版本发布到 snapshots 仓库。

#### ⚠️ 常见坑

- **坑 1：Release 版本重复发布** — Release 应不可变；需要修复时提升版本号，不覆盖旧版本。
- **坑 2：把所有人设为管理员** — 私服会承载内部制品和凭据；应按发布、读取、管理分权限。
- **坑 3：没有清理 Snapshot** — 快照版本会快速占满磁盘；配置清理策略和存储监控。

#### 进阶说明

私服不只是“下载更快”。它还承担供应链治理：依赖来源控制、漏洞扫描、许可证审查、制品留档和构建可复现。企业项目应把私服、CI、版本策略和发布审批放在同一流程中设计。

## 7. 构建工具选型与依赖治理

> 💡 **为什么需要选型和治理？**

构建工具一旦确定，会影响项目结构、CI 脚本、发布流程和团队习惯。依赖治理不到位，项目会出现冲突、漏洞、重复工具和不可复现构建。

#### 怎么用

选型时看四点：团队熟悉度、现有项目生态、构建复杂度、CI/CD 支持。Maven 更适合规则明确、追求稳定和存量企业项目；Gradle 更适合构建逻辑复杂、模块多、需要增量构建优化或 Kotlin/Android 生态。无论选谁，都要锁定 JDK、构建工具版本、依赖版本、仓库来源和发布流程。

#### 试一试

```powershell
mvn -version # 查看 Maven 与 JDK 版本
gradle -version # 查看 Gradle 与 JDK 版本
java -version # 查看 Java 运行时版本
```

预期效果：三条命令输出的 JDK 版本应满足项目要求；CI 环境和本地环境应保持一致。

#### ⚠️ 常见坑

- **坑 1：本地和 CI 使用不同 JDK** — 编译成功但线上失败；用 toolchain、镜像或构建脚本固定版本。
- **坑 2：依赖版本随手升级** — 可能引入不兼容变更；升级要看 release notes 并跑测试。
- **坑 3：忽略安全漏洞** — 依赖库也需要持续治理；接入漏洞扫描和私服审计。

#### 进阶说明

成熟团队会建立依赖升级窗口、BOM、版本目录、私服代理、构建缓存和制品签名。初学者先做到“任何人拉代码后一条命令能构建”，这是工程化的底线。

## 8. JDK Toolchains 与可复现构建

> 💡 **为什么需要 Toolchains 和可复现构建？**

同一项目在开发者电脑用 Java 21 编译，在 CI 用 Java 17 编译，可能产生不同字节码或直接失败。工具链（Toolchains）和可复现构建（Reproducible Build）让项目明确使用哪个 JDK、哪个构建工具、哪些依赖版本，从而减少“我这里可以”的问题。

#### 怎么用

Maven 可用 `maven-toolchains-plugin` 指定 JDK，Gradle 可用 Java Toolchains 指定语言版本。构建工具本身也要固定：Maven 可使用 Maven Wrapper，Gradle 使用 Gradle Wrapper。依赖版本要锁定，插件版本要声明，仓库源要固定。发布产物时还应避免把本地路径、时间戳和随机顺序写入包中。

#### 试一试

```kotlin
java { // Java 插件配置
    toolchain { // 工具链配置
        languageVersion.set(JavaLanguageVersion.of(17)) // 指定 Java 17
    } // 结束工具链
} // 结束 Java 配置
```

预期效果：Gradle 会使用 Java 17 工具链编译项目，即使本机默认 `java` 命令指向其他版本，也能保持构建一致。

#### ⚠️ 常见坑

- **坑 1：只固定源码级别不固定运行 JDK** — `sourceCompatibility` 不能完全替代工具链；CI 仍可能用错 JDK。
- **坑 2：插件版本不写** — 插件升级会改变构建行为；生产项目应显式管理插件版本。
- **坑 3：构建依赖公网临时可用性** — 公网仓库抖动会影响交付；企业应通过 Nexus 代理并缓存依赖。

#### 进阶说明

可复现构建还包括制品校验、依赖锁、容器镜像固定 digest、构建环境镜像化。初学者先做到 wrapper、JDK 版本、依赖版本和仓库地址一致。

## 9. 版本冲突排查与依赖安全

> 💡 **为什么需要排查版本冲突？**

Java 项目经常因传递依赖引入多个版本的同一库，编译期正常，运行期却出现 `NoSuchMethodError` 或 `ClassNotFoundException`。依赖安全则关系到漏洞修复和合规审计，不能等线上出问题才处理。

#### 怎么用

Maven 用 `mvn dependency:tree` 查看依赖树，用 `exclusions` 排除错误传递依赖，用 `dependencyManagement` 锁定版本。Gradle 用 `./gradlew dependencies` 或 `dependencyInsight` 查看冲突来源，用 constraints、platform 或 version catalog 管理版本。安全方面，应关注 CVE、许可证、废弃库和未维护库，并通过私服或扫描工具建立报告。

#### 试一试

```powershell
mvn dependency:tree -Dincludes=org.slf4j # 查看 Maven 中 slf4j 来源
./gradlew dependencyInsight --dependency slf4j-api # 查看 Gradle 中 slf4j 冲突
```

预期效果：命令输出依赖从哪个库传递而来，以及最终选中的版本，便于决定排除或升级。

#### ⚠️ 常见坑

- **坑 1：看到冲突就强行升到最新版** — 可能与框架管理版本不兼容；先看 BOM 和官方兼容矩阵。
- **坑 2：排除依赖后不跑回归测试** — 运行时可能缺类；排除必须配合测试和启动验证。
- **坑 3：只扫描直接依赖** — 漏洞常在传递依赖中；扫描工具要覆盖完整依赖树。

#### 进阶说明

依赖治理是持续工作。建议定期升级小版本、集中处理安全公告、记录破坏性变更，并为核心依赖建立回滚方案。

## 10. CI/CD 中的构建与发布流程

> 💡 **为什么需要把构建接入 CI/CD？**

本地构建成功不代表团队交付可靠。持续集成（Continuous Integration, CI）和持续交付（Continuous Delivery, CD）把编译、测试、打包、制品上传和部署串成自动流程，减少人工操作和环境差异。

#### 怎么用

典型流程是：拉取代码，设置 JDK 和构建工具，恢复依赖缓存，执行测试和静态检查，打包，上传 jar 或镜像到制品仓库，再部署到测试或生产环境。Maven 项目常执行 `mvn verify deploy`，Gradle 项目常执行 `./gradlew build publish`。Nexus 负责保存 jar，镜像仓库负责保存容器镜像，CI 系统负责记录构建日志和版本号。

#### 试一试

```yaml
steps: # CI 步骤
  - run: java -version # 检查 JDK 版本
  - run: ./mvnw -B verify # 执行 Maven 验证构建
  - run: ./mvnw -B deploy # 发布制品到仓库
```

预期效果：CI 环境先验证代码和测试，再把通过验证的制品发布到配置好的仓库。真实流水线还应注入 Nexus 凭据。

#### ⚠️ 常见坑

- **坑 1：本地手工上传制品** — 无审计、不可复现；发布应由 CI 使用固定流程完成。
- **坑 2：测试失败仍发布** — 会污染私服和下游环境；发布步骤必须依赖验证成功。
- **坑 3：CI 缓存不清理** — 旧依赖或旧构建产物可能影响结果；缓存要可控并能失效。

#### 进阶说明

成熟流水线会区分快照发布、候选发布和正式发布，并把 Git 标签、提交号、制品版本、镜像 digest 和部署记录关联起来，方便追踪和回滚。

## 11. Maven settings、镜像与仓库认证

> 💡 **为什么需要 settings.xml？**

POM 描述项目本身，但仓库镜像、代理、账号密码和本机环境不应该提交到代码仓库。Maven 的 `settings.xml` 负责保存用户或 CI 环境配置，让项目 POM 保持可公开、可复用。

#### 怎么用

常见配置包括 `mirrors`、`servers`、`profiles`、`proxies`。`mirrors` 可把 Maven Central 请求转到公司 Nexus group 仓库；`servers` 保存发布仓库账号，`id` 要和 POM 的 repository id 对应；`profiles` 可配置额外仓库或属性。CI 中不要把明文密码写入文件模板，应通过环境变量、凭据管理或临时 settings 注入。

#### 试一试

```xml
<settings> <!-- Maven 用户配置 -->
  <mirrors> <!-- 镜像列表 -->
    <mirror> <!-- 公司私服镜像 -->
      <id>nexus</id> <!-- 镜像 ID -->
      <mirrorOf>*</mirrorOf> <!-- 镜像所有仓库 -->
      <url>https://nexus.example.com/repository/maven-public/</url> <!-- 私服地址 -->
    </mirror> <!-- 结束镜像 -->
  </mirrors> <!-- 结束镜像列表 -->
</settings> <!-- 结束配置 -->
```

预期效果：Maven 下载依赖时优先访问公司 Nexus group 仓库，而不是直接访问公网仓库。

#### ⚠️ 常见坑

- **坑 1：把账号密码放进 POM** — POM 会进 Git；凭据必须放 settings 或 CI 密钥。
- **坑 2：`mirrorOf` 配置过宽却私服缺少仓库** — 所有下载都被转发到不可用仓库；确认 group 仓库包含所需代理。
- **坑 3：开发和 CI settings 不一致** — 本地能构建，CI 失败；应提供标准 settings 模板和文档。

#### 进阶说明

仓库治理要与网络策略配合。企业可以禁止构建机直连公网，只允许访问私服，这样依赖来源、缓存和审计都更可控。

## 12. 语义化版本、Snapshot 与 Release

> 💡 **为什么需要版本策略？**

没有版本策略时，下游无法判断升级风险，私服里也会堆满含义不明的 jar。语义化版本（Semantic Versioning）、Snapshot 和 Release 约定能让开发、测试和发布流程更清楚。

#### 怎么用

常见版本格式是 `主版本.次版本.修订版本`。主版本表示破坏性变更，次版本表示向后兼容功能，修订版本表示 bug 修复。`-SNAPSHOT` 表示开发中的快照版本，可以被重复发布和覆盖；Release 表示正式不可变版本，不应覆盖。内部库发布时，下游依赖 Release 更稳定，联调阶段可短期使用 Snapshot。

#### 试一试

```xml
<version>1.2.0-SNAPSHOT</version> <!-- 开发中的快照版本 -->
```

```xml
<version>1.2.0</version> <!-- 正式发布版本 -->
```

预期效果：`1.2.0-SNAPSHOT` 发布到 snapshots 仓库，可被更新；`1.2.0` 发布到 releases 仓库，应保持不可变。

#### ⚠️ 常见坑

- **坑 1：长期依赖 Snapshot** — 构建不可复现，同一版本每天内容不同；测试和生产应尽量依赖 Release。
- **坑 2：覆盖 Release** — 下游缓存和审计会混乱；修复问题应发布新版本。
- **坑 3：版本号不表达兼容性** — 破坏性变更只升修订号会坑下游；团队要遵守升级语义。

#### 进阶说明

正式发布最好绑定 Git Tag、变更日志、构建号和制品校验和。这样出现问题时可以准确知道某个 jar 来自哪次提交。

## 13. Gradle 发布与版本目录

> 💡 **为什么需要 Gradle 发布和版本目录？**

使用 Gradle 的团队同样需要把内部库发布到 Nexus，并统一管理依赖版本。版本目录（Version Catalog）把依赖坐标集中到 `libs.versions.toml`，比在多个 build 脚本里散写版本更易维护。

#### 怎么用

Gradle 发布常用 `maven-publish` 插件，配置 publication 和 repository。版本目录通常放在 `gradle/libs.versions.toml`，在构建脚本中通过 `libs.junit.jupiter` 这类具体别名引用。它适合多项目统一版本，也便于审查依赖升级。

#### 试一试

```kotlin
plugins { // 插件声明
    `maven-publish` // 启用 Maven 发布插件
} // 结束插件

publishing { // 发布配置
    repositories { // 仓库配置
        maven("https://nexus.example.com/repository/maven-releases/") // 发布到 Nexus
    } // 结束仓库
} // 结束发布配置
```

预期效果：执行 `./gradlew publish` 时，Gradle 会尝试把制品发布到配置的 Nexus 仓库。真实项目还要配置凭据和 publication。

#### ⚠️ 常见坑

- **坑 1：发布任务没有产物** — 未配置 Java 组件或 publication；检查 `publishing.publications`。
- **坑 2：凭据硬编码在脚本中** — 构建脚本会进仓库；凭据应来自环境变量或 Gradle properties。
- **坑 3：版本目录只增不删** — 旧依赖长期存在会误用；升级时同步清理未使用别名。

#### 进阶说明

Gradle 的灵活性很强，团队更需要约定。发布插件、版本目录、仓库凭据和多项目结构应形成模板，避免每个项目各写一套。

## 14. Maven 插件执行与构建定制

> 💡 **为什么需要理解插件执行？**

Maven 的生命周期只是阶段名称，真正做事的是插件目标（Plugin Goal）。如果不知道插件如何绑定到阶段，就很难解释为什么 `mvn package` 会生成 jar、为什么测试会执行、为什么代码检查失败会阻断构建。

#### 怎么用

插件由 groupId、artifactId、version 和目标组成。Maven 会把常用插件默认绑定到生命周期，例如 compiler 插件负责编译，surefire 插件负责单元测试，jar 插件负责打包。自定义时可以在 `executions` 中指定执行 id、phase 和 goals。团队项目必须显式管理关键插件版本，避免 Maven 默认版本变化或环境差异影响构建。

#### 试一试

```xml
<plugin> <!-- 声明插件 -->
  <groupId>org.apache.maven.plugins</groupId> <!-- Maven 插件组织 -->
  <artifactId>maven-surefire-plugin</artifactId> <!-- 单元测试插件 -->
  <version>3.2.5</version> <!-- 插件版本 -->
  <configuration> <!-- 插件配置 -->
    <useModulePath>false</useModulePath> <!-- 关闭模块路径示例 -->
  </configuration> <!-- 结束配置 -->
</plugin> <!-- 结束插件 -->
```

预期效果：执行 `mvn test` 时 Surefire 插件按该配置运行单元测试。若测试失败，构建失败。

#### ⚠️ 常见坑

- **坑 1：插件版本不锁定** — 不同 Maven 环境可能解析到不同默认行为；关键插件应写版本。
- **坑 2：把集成测试放进 Surefire** — 单元测试和集成测试生命周期不同；集成测试可用 Failsafe 插件。
- **坑 3：跳过插件失败** — 为了过构建长期跳过测试或检查，会让质量问题进入发布包。

#### 进阶说明

插件定制要适度。能通过标准插件配置完成的，不要写复杂脚本；多个项目重复的构建逻辑应沉淀到父 POM 或公司构建规范。

## 15. Gradle 任务图与增量构建

> 💡 **为什么需要理解任务图？**

Gradle 构建速度快的关键在于任务图、增量构建和缓存。如果脚本写法破坏输入输出声明，Gradle 就无法判断任务是否需要重跑，大型项目会越来越慢。

#### 怎么用

Gradle 构建由任务（Task）组成，任务有依赖关系、输入和输出。执行 `gradle build` 时，Gradle 先计算任务图，再按依赖顺序执行。任务输入输出未变化时，可以标记为 up-to-date；启用构建缓存后，还可以复用其他机器或上次构建的结果。自定义任务时，应明确声明输入文件、输出目录和参数，不要在配置阶段做耗时操作。

#### 试一试

```kotlin
tasks.register("printVersion") { // 注册自定义任务
    inputs.property("version", project.version) // 声明任务输入
    doLast { // 执行阶段动作
        println(project.version) // 输出项目版本
    } // 结束动作
} // 结束任务注册
```

预期效果：执行 `./gradlew printVersion` 时输出项目版本。声明输入后，Gradle 能更准确地判断任务是否受版本变化影响。

#### ⚠️ 常见坑

- **坑 1：在配置阶段读取网络或大文件** — 每次构建都会变慢；耗时操作应放执行阶段。
- **坑 2：自定义任务不声明输入输出** — Gradle 无法增量判断；任务可能每次都执行。
- **坑 3：任务依赖写成隐式文件顺序** — 构建顺序不稳定；应使用 dependsOn 或任务输入输出建立关系。

#### 进阶说明

Gradle 性能优化不是只加缓存。脚本结构、插件质量、任务输入输出、依赖解析和测试拆分都会影响速度。先保证构建正确，再逐步开启配置缓存和远程缓存。

## 16. 私服权限、清理策略与供应链安全

> 💡 **为什么需要私服治理？**

Nexus 私服一旦投入使用，就会保存公司内部 jar、第三方依赖缓存、发布账号和制品历史。如果权限、清理和审计不到位，可能出现制品被覆盖、磁盘耗尽、漏洞依赖长期传播等问题。

#### 怎么用

私服应按角色授权：普通开发只读公共 group 仓库，CI 发布账号可写 snapshots 或 releases，管理员负责仓库配置。Release 仓库应禁止覆盖，Snapshot 仓库配置保留数量和清理周期。代理公网仓库时要考虑允许来源、缓存策略和漏洞扫描。关键制品发布应记录提交号、构建号、发布人和校验和。

供应链安全（Software Supply Chain Security）要求你知道依赖从哪里来、是否被篡改、许可证是否允许使用、是否有已知漏洞。Nexus 可以作为依赖入口，但还需要结合扫描工具、CI 策略和升级流程。

#### 试一试

```text
仓库策略示例：releases 禁止 redeploy；snapshots 保留最近 30 天；public group 只读访问。
```

预期效果：正式制品不可被覆盖，快照制品不会无限增长，开发者通过统一 group 仓库下载依赖。

#### ⚠️ 常见坑

- **坑 1：所有账号共用管理员** — 无法审计也容易误删；应按用途创建最小权限账号。
- **坑 2：Snapshot 永久保留** — 磁盘增长很快；需要清理策略和告警。
- **坑 3：私服只做缓存不做治理** — 仍可能引入漏洞依赖；应接入安全扫描和许可证检查。

#### 进阶说明

构建工具和私服共同决定交付可信度。稳定团队会把依赖准入、版本升级、制品发布、漏洞修复和下线策略写成流程，而不是靠个人经验临时处理。

## 17. 离线构建、依赖预热与仓库故障预案

> 💡 **为什么需要离线构建和故障预案？**

企业构建不能完全依赖公网网络和第三方仓库可用性。公网仓库抖动、私服磁盘满、代理证书过期、DNS 故障都会让项目无法编译；离线构建（Offline Build）和依赖预热能让关键项目在网络异常时仍有基本交付能力。

#### 怎么用

Maven 可以用 `mvn dependency:go-offline` 预下载依赖和插件，Gradle 可以通过执行一次完整构建预热依赖缓存。CI 镜像可以预装常用 JDK、Maven、Gradle Wrapper 缓存和公司根证书。私服层面，应为 Nexus 配置备份、磁盘告警、代理仓库健康检查和灾难恢复方案。真正的离线构建要求依赖、插件、父 POM、BOM、构建扩展都已经缓存，不能只缓存业务依赖。

故障预案要明确：私服不可用时是否允许临时切换只读备份仓库，Snapshot 发布是否暂停，Release 制品如何恢复，构建机缓存是否可信。不要让开发在故障时随意改 settings 指向未知公网镜像，否则供应链安全和构建一致性都会失控。

#### 试一试

```powershell
./mvnw -B dependency:go-offline # 预下载 Maven 项目依赖和插件
./mvnw -o test # 使用离线模式运行测试
```

预期效果：第一条命令尽量把构建所需依赖拉到本地仓库；第二条命令在离线模式下运行测试，如果仍缺依赖会立即失败。

#### ⚠️ 常见坑

- **坑 1：只缓存依赖不缓存插件** — Maven 插件也是构建依赖，缺插件同样无法构建；预热要覆盖插件。
- **坑 2：构建机缓存长期不清理** — 旧依赖可能掩盖私服问题；缓存要可重建、可审计。
- **坑 3：故障时改用未知镜像** — 可能引入被篡改依赖；临时仓库也应经过公司准入。

#### 进阶说明

离线能力不是为了永远断网构建，而是提升供应链韧性。关键项目可以定期做离线演练，验证新成员机器、CI 镜像和私服备份是否真的能支撑构建。

## 18. 测试分层与构建质量门禁

> 💡 **为什么需要质量门禁？**

构建不仅是把代码打成 jar，还要判断这个版本是否值得发布。没有质量门禁时，编译通过但测试失败、覆盖率下降、依赖有高危漏洞、代码格式不统一的版本都可能进入测试或生产环境。

#### 怎么用

Maven 和 Gradle 都可以把单元测试、集成测试、代码格式、静态分析、覆盖率和漏洞扫描接入构建。单元测试应快速执行，集成测试可放到 `verify` 或单独任务中，静态检查可在 PR 阶段运行。门禁规则要明确：哪些失败阻断合并，哪些只告警，哪些只在发布分支执行。不要一次设置过多无法维护的规则，应从编译、测试、依赖漏洞和格式开始。

#### 试一试

```powershell
./mvnw -B verify # 执行 Maven 验证阶段
./gradlew check # 执行 Gradle 检查任务
```

预期效果：Maven 会执行到 verify 阶段，Gradle 会执行测试和检查相关任务；任一关键检查失败时构建失败。

#### ⚠️ 常见坑

- **坑 1：门禁只在本地执行** — 开发者可以跳过；关键门禁必须在 CI 中执行。
- **坑 2：规则过严但无人维护** — 大量误报会让团队习惯性跳过；规则要逐步收紧。
- **坑 3：发布任务不依赖验证任务** — 未验证制品可能被发布；发布步骤必须依赖测试和检查成功。

#### 进阶说明

质量门禁要和团队节奏匹配。核心库和安全模块门禁应更严格，实验项目可先轻量；但任何进入生产的制品都应能追溯测试结果和构建日志。

## ✅ 你已经学会了什么

- [ ] 我能解释 Maven POM、标准目录和生命周期阶段。
- [ ] 我能声明 Maven 依赖、scope、插件和 settings 配置，并排查传递依赖。
- [ ] 我能设计 Maven 父子工程和多模块构建，并避免循环依赖。
- [ ] 我能使用 Gradle 插件、仓库、依赖和 Wrapper 构建 Java 项目。
- [ ] 我能配置 Gradle 多项目构建、子项目依赖和版本管理。
- [ ] 我能说明 Nexus proxy、hosted、group 仓库的区别，并配置 Maven 发布。
- [ ] 我能根据团队、生态和构建复杂度选择 Maven 或 Gradle。
- [ ] 我能理解依赖治理、私服、CI 和可复现构建之间的关系。
- [ ] 我能用 Toolchains 或 Wrapper 固定 JDK 与构建工具版本。
- [ ] 我能用 Maven/Gradle 命令排查版本冲突和传递依赖来源。
- [ ] 我能描述 CI/CD 中验证、打包、发布到 Nexus 的基本流程。
- [ ] 我能配置 Maven settings 镜像、认证和公司私服访问。
- [ ] 我能区分 Snapshot 与 Release，并制定基本语义化版本策略。
- [ ] 我能使用 Gradle maven-publish 和版本目录治理发布与依赖。
- [ ] 我能理解 Maven 插件目标如何绑定生命周期，并管理关键插件版本。
- [ ] 我能解释 Gradle 任务图、输入输出和增量构建的基本关系。
- [ ] 我能为 Nexus 私服设计基本权限、清理和供应链安全策略。
- [ ] 我能为 Maven/Gradle 构建设计离线预热、私服故障预案和安全仓库策略。
- [ ] 我能把测试、静态检查和依赖安全接入构建质量门禁。

## 📚 延伸阅读

- Maven 官方指南: https://maven.apache.org/guides/
- Gradle User Manual: https://docs.gradle.org/current/userguide/userguide.html
- Sonatype Nexus Repository Help: https://help.sonatype.com/en/sonatype-nexus-repository.html
- 相关知识点：SpringBoot 项目打包（见 19），CI/CD 平台使用（见后续文件）
