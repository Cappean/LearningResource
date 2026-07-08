# 开发规范、CheckStyle与提交规范（Development Standard, Checkstyle and Commit Convention）

> 📌 **适用版本**：通用；Java 8+ 项目均适用，Checkstyle 以 10.x 思路讲解，团队规则以仓库实际配置为准。
> 🎯 **学习优先级**：必学：开发规范会直接影响代码评审、协作成本、缺陷率和自动化流水线结果，进入团队项目前必须掌握。
> 📖 **前置要求**：建议先看 20_构建工具、依赖管理与私服.md；需要理解 Java 基础语法、包、类、方法和 Maven/Gradle 基本概念。

---

## 1. 代码风格（Code Style）

> 💡 **为什么需要代码风格？**

多人维护同一套 Java 代码时，如果缩进、换行、空格和 import 顺序都凭个人习惯，代码评审会把大量时间浪费在“看起来不一致”上，而不是业务逻辑是否正确。统一的代码风格（Code Style）让每个文件像同一个团队写出来的，也让格式化工具、静态检查和持续集成（Continuous Integration, CI）更容易自动执行。

### 怎么用

初学者先掌握四类规则：缩进、换行、空格、导入。Java 项目常见缩进是 4 个空格，不使用 Tab；单行过长时在参数、链式调用或运算符附近换行；关键字后加空格，例如 `if (ok)`；二元运算符两侧加空格，例如 `a + b`；import 按 `java`、`javax`、第三方库、项目包分组，删除未使用 import。

团队里不要只靠“肉眼自觉”。推荐把格式化规则放进 IDE 配置、`.editorconfig`、Checkstyle 配置和 CI 任务里。这样本地保存时可以自动格式化，提交后也能由流水线兜底。补充来源：对照 Checkstyle 官方文档、Google Java Style Guide 和常见 Java 入门规范大纲后补充了 `.editorconfig` 这一理解断层，因为没有它时 IDE 之间容易出现换行符、缩进和文件编码差异。

### 试一试

```java
// 示例：统一缩进和空格
public class StyleDemo { // 定义一个可运行的类
    public static void main(String[] args) { // 程序入口方法
        int count = 2 + 3; // 运算符两侧保留空格
        if (count > 3) { // if 后保留空格并使用大括号
            System.out.println("pass"); // 输出：pass
        } // 结束 if 代码块
    } // 结束 main 方法
} // 结束类
```

预期效果：编译并运行后输出 `pass`，代码结构清晰，缩进层级一眼可见。

### ⚠️ 常见坑

- **坑 1：只在新代码里保持风格** — 旧文件被局部修改后风格混杂，评审难以定位真正变更；正确做法是小范围修改时只格式化改动块，大范围整理时单独提交格式化。
- **坑 2：把格式争论留到评审现场** — 每个评审者偏好不同会拖慢合并；正确做法是把规则写入自动化工具，由工具给出确定结论。
- **坑 3：盲目全文件格式化** — 会制造大量无关 diff；正确做法是团队约定格式化时机，最好用 IDE 的 changed lines 格式化能力。

### 进阶说明

代码风格不是越严越好。公共开源项目适合严格统一，快速验证的内部实验项目可以先保留基础规则，等进入多人维护阶段再提高严格度。

## 2. 命名（Naming）

> 💡 **为什么需要命名？**

命名是代码中最便宜也最持久的文档。一个名为 `calculateMonthlyInterest` 的方法能让维护者立刻知道它在算月利息，而 `doIt`、`process`、`handleData` 会迫使读者进入实现细节才能判断含义。

### 怎么用

Java 命名通常遵循几条核心约定：类名使用大驼峰（UpperCamelCase），例如 `OrderService`；方法和变量使用小驼峰（lowerCamelCase），例如 `createOrder`；常量使用全大写蛇形命名（UPPER_SNAKE_CASE），例如 `MAX_RETRY_COUNT`；包名使用小写域名反转，例如 `com.example.order`。

命名应表达业务概念，而不是表达数据类型。`userList` 可以接受，但 `list1`、`mapData` 信息不足；布尔变量优先使用 `is`、`has`、`can`、`should`，例如 `isDeleted`；集合变量最好体现元素含义，例如 `paidOrders`。缩写要谨慎，团队熟知的 `id`、`url`、`http` 可以使用，业务内部缩写应在文档或术语表中统一。

### 试一试

```java
// 示例：使用清晰命名表达业务含义
public class NamingDemo { // 定义演示类
    private static final int MAX_RETRY_COUNT = 3; // 定义重试次数常量

    public static void main(String[] args) { // 程序入口
        boolean hasStock = true; // 表示商品是否有库存
        String orderStatus = hasStock ? "CREATED" : "FAILED"; // 根据库存生成状态
        System.out.println(orderStatus + ":" + MAX_RETRY_COUNT); // 输出：CREATED:3
    } // 结束 main
} // 结束类
```

预期效果：运行后输出 `CREATED:3`；读者能通过名字判断变量和常量含义。

### ⚠️ 常见坑

- **坑 1：使用拼音或中英混写** — `dingDanService` 对不熟悉拼音的人不友好；正确做法是使用稳定英文业务词，例如 `OrderService`。
- **坑 2：方法名只写技术动作** — `saveData` 不说明保存什么；正确做法是写成 `saveOrderDraft` 或 `savePaymentRecord`。
- **坑 3：变量名和类型重复** — `String userNameString` 冗余；正确做法是 `userName`，类型由 IDE 和编译器提供。

### 进阶说明

命名还要考虑边界。领域层（Domain Layer）更重视业务语言，基础设施层（Infrastructure Layer）更重视技术对象，例如 `OrderRepository`、`RedisLockClient`。

## 3. 其他规则（Other Rules）

> 💡 **为什么需要其他规则？**

代码风格和命名只能保证“看起来一致”，不能保证“维护起来稳定”。其他规则通常覆盖异常处理、日志、空值、防御式编程、注释、资源关闭、魔法值和分层边界，这些规则会直接影响线上排障和后续扩展。

### 怎么用

先把规则分成“必须遵守”和“建议遵守”。必须遵守的规则包括：不要吞掉异常；日志不要打印密码、Token 等敏感信息；外部资源要关闭；公共方法要明确空值策略；金额不要用 `double`；集合返回值优先返回空集合而不是 `null`；不要在循环里反复访问远程服务；不要把控制器（Controller）写成全部业务逻辑入口。

注释规则也要明确。注释应该解释为什么这样做，而不是重复代码做了什么。复杂业务分支、兼容历史数据、临时绕过方案和安全边界适合写注释；简单 getter、setter 或显而易见的赋值不需要注释。补充来源：对照阿里 Java 开发手册、Oracle Java 教程和常见企业规范大纲后补充了日志、安全与分层规则，原因是原路线的“其他规则”过于宽泛，缺少这些会导致后续框架学习时难以判断代码边界。

### 试一试

```java
// 示例：返回空集合而不是 null
import java.util.Collections; // 引入空集合工具
import java.util.List; // 引入列表接口

public class OtherRulesDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        List<String> names = findNames(false); // 获取查询结果
        System.out.println(names.size()); // 输出：0
    } // 结束 main

    static List<String> findNames(boolean found) { // 定义查询方法
        if (!found) { // 判断是否没有数据
            return Collections.emptyList(); // 返回空列表避免空指针
        } // 结束判断
        return List.of("Tom"); // 返回只读结果列表
    } // 结束方法
} // 结束类
```

预期效果：运行后输出 `0`，调用方不需要先判断返回值是否为 `null`。

### ⚠️ 常见坑

- **坑 1：把异常 catch 后只打印一句话** — 调用方无法知道失败；正确做法是记录上下文并按业务需要抛出或转换异常。
- **坑 2：日志里打印完整请求对象** — 可能泄露手机号、身份证、访问令牌；正确做法是脱敏或只打印必要字段。
- **坑 3：把常量散落在代码里** — 魔法值让修改风险增大；正确做法是提取为有意义的常量或配置。

### 进阶说明

规则要能落地。团队可以把“异常、日志、安全、分层、注释、空值、资源关闭”做成评审清单，再把可自动检查的部分交给 Checkstyle、SpotBugs、PMD 或 SonarQube。

## 4. CheckStyle（Checkstyle）

> 💡 **为什么需要 Checkstyle？**

只靠人工评审代码规范，成本高且结果不稳定。Checkstyle 是 Java 静态检查工具（Static Analysis Tool），可以在本地或 CI 中检查命名、缩进、import、行长、大括号、Javadoc 等规则，把“是否符合规范”变成可重复执行的自动判断。

### 怎么用

Checkstyle 通常由一个 XML 配置文件控制规则。Maven 项目可以使用 `maven-checkstyle-plugin`，Gradle 项目可以使用 `checkstyle` 插件。初学者不要一开始打开所有规则，先启用团队最关心的规则，例如 `LineLength`、`NeedBraces`、`UnusedImports`、`MethodName`、`TypeName`，再逐步提高严格度。

Checkstyle 与格式化工具不同。格式化工具负责“改代码形状”，Checkstyle 负责“检查是否违规”。它也不同于 SpotBugs、PMD、SonarQube：Checkstyle 更偏代码规范，SpotBugs 更偏潜在缺陷，PMD 覆盖坏味道，SonarQube 更像质量平台。选型上，小项目用 Checkstyle + IDE 格式化足够；中大型项目建议再引入 SpotBugs 或 SonarQube。

### 试一试

```xml
<!-- 示例：最小 Checkstyle 配置，保存为 checkstyle.xml -->
<!DOCTYPE module PUBLIC "-//Checkstyle//DTD Checkstyle Configuration 1.3//EN"
        "https://checkstyle.org/dtds/configuration_1_3.dtd"> <!-- 声明配置格式 -->
<module name="Checker"> <!-- 定义检查器根节点 -->
    <module name="TreeWalker"> <!-- 检查 Java 语法树 -->
        <module name="NeedBraces"/> <!-- 要求 if 等语句使用大括号 -->
        <module name="UnusedImports"/> <!-- 检查未使用的 import -->
    </module> <!-- 结束语法树检查 -->
</module> <!-- 结束配置 -->
```

配合 Maven 的最小配置：

```xml
<!-- 示例：pom.xml 中加入 Checkstyle 插件 -->
<plugin> <!-- 定义 Maven 插件 -->
    <groupId>org.apache.maven.plugins</groupId> <!-- 插件组织 ID -->
    <artifactId>maven-checkstyle-plugin</artifactId> <!-- 插件名称 -->
    <version>3.3.1</version> <!-- 使用稳定插件版本 -->
    <configuration> <!-- 插件配置开始 -->
        <configLocation>checkstyle.xml</configLocation> <!-- 指向规则文件 -->
        <failsOnError>true</failsOnError> <!-- 违规时构建失败 -->
    </configuration> <!-- 插件配置结束 -->
</plugin> <!-- 插件定义结束 -->
```

预期效果：运行 `mvn checkstyle:check` 时，如果代码中 `if` 不写大括号或存在未使用 import，构建会失败并输出违规位置。

### ⚠️ 常见坑

- **坑 1：直接套用最严规则** — 老项目会一次出现几千个问题；正确做法是先对新增代码启用，历史问题分批清理。
- **坑 2：把 Checkstyle 当格式化器** — 它多数情况下只报错不自动修复；正确做法是配合 IDE formatter 或 Spotless。
- **坑 3：只在 CI 执行** — 开发者提交后才发现失败会浪费时间；正确做法是在本地 Maven/Gradle 命令和 IDE 插件中都配置。

### 进阶说明

Checkstyle 可以和 Git Hook（提交钩子）结合，在提交前执行检查；也可以在 CI 中对 Pull Request（PR）进行强制校验。规则文件建议放在仓库中，避免每个人使用本地不同版本。

## 5. 提交规范（Commit Convention）

> 💡 **为什么需要提交规范？**

Git 提交记录是团队排查问题、生成版本说明和回滚变更的重要依据。如果提交信息都是 `fix`、`update`、`改一下`，半年后很难判断某次提交影响了哪个模块。提交规范（Commit Convention）让每次提交都有稳定结构，便于代码评审、自动生成 Changelog 和定位故障。

### 怎么用

常见写法是约定式提交（Conventional Commits）：`type(scope): subject`。`type` 表示变更类型，例如 `feat` 新功能、`fix` 修复、`docs` 文档、`style` 格式、`refactor` 重构、`test` 测试、`chore` 构建或杂务；`scope` 表示影响范围，例如 `order`、`login`、`build`；`subject` 用简短祈使句描述变化。

一次提交应尽量只做一件事。格式化、重命名、业务逻辑修改最好拆开提交，这样回滚时不会误伤无关变更。提交前要运行测试和规范检查；提交后如果发现信息写错，可以在未推送前使用 `git commit --amend` 修改。团队还可以用 Commitlint、Husky 或 CI 检查提交信息。补充来源：对照 Conventional Commits 官方规范和 Git 官方文档补充提交类型、scope 与自动化校验。

### 试一试

```bash
# 示例：创建符合约定式提交的记录
git add src/main/java/com/example/OrderService.java # 暂存订单服务变更
git commit -m "feat(order): add order creation check" # 提交新功能说明
git log --oneline -1 # 查看最近一次提交
# 预期输出：<提交哈希> feat(order): add order creation check
```

预期效果：最近一次提交能直接看出类型是新功能，影响范围是订单模块，内容是新增下单校验。

### ⚠️ 常见坑

- **坑 1：一个提交塞入多个目标** — 回滚或审查时难以拆分；正确做法是按功能、修复、格式化分别提交。
- **坑 2：提交信息只写结果不写范围** — `fix bug` 无法定位模块；正确做法是写 `fix(login): handle expired token`。
- **坑 3：把敏感信息提交进历史** — 即使后续删除也会留在历史中；正确做法是使用 `.gitignore`、密钥扫描和环境变量管理敏感配置。

### 进阶说明

提交规范与分支策略有关。个人学习仓库可以简单使用清晰标题；多人项目建议把提交规范、分支命名、PR 模板、Issue 编号关联起来，例如 `fix(auth): reject expired token (#123)`。

## 6. EditorConfig 与 IDE 统一配置（EditorConfig and IDE Formatter）

> 💡 **为什么需要 EditorConfig 与 IDE 统一配置？**

同一个 Java 项目可能有人用 IntelliJ IDEA，有人用 VS Code，有人用 Eclipse。即使大家都同意“四个空格缩进”，不同编辑器仍可能写出不同换行符、文件编码、文件末尾空行和尾随空格，导致没有业务意义的 diff。EditorConfig 是跨编辑器的基础格式约定文件，IDE Formatter 则负责更细的 Java 排版规则。

### 怎么用

把 `.editorconfig` 放在仓库根目录，声明常见文本规则，例如字符集使用 UTF-8、缩进使用空格、行尾使用 LF、保存时删除尾随空格、文件末尾保留换行。IDE Formatter 则放入团队约定的 IntelliJ code style XML、Eclipse formatter XML 或使用 Maven/Gradle 插件统一执行。补充来源：对照 EditorConfig 官方文档、IntelliJ IDEA Code Style 文档和常见企业 Java 规范大纲补充本节，因为原路线只写“代码风格”，没有说明跨编辑器如何统一落地。

EditorConfig 解决的是通用文本问题，Checkstyle 解决的是规则检查，Formatter 解决的是自动排版。三者不要互相替代：`.editorconfig` 保证基础一致，Formatter 自动修改格式，Checkstyle 在本地和 CI 中判断是否违规。

### 试一试

```ini
# 示例：最小 .editorconfig
root = true # 声明这是项目根配置

[*.java] # 匹配所有 Java 文件
charset = utf-8 # 使用 UTF-8 编码
indent_style = space # 使用空格缩进
indent_size = 4 # 缩进宽度为 4
end_of_line = lf # 使用 LF 换行符
insert_final_newline = true # 文件末尾保留换行
trim_trailing_whitespace = true # 保存时删除行尾空格
```

预期效果：支持 EditorConfig 的编辑器打开项目后，会按这些规则保存 Java 文件，减少无关格式差异。

### ⚠️ 常见坑

- **坑 1：只配置 IDEA 不提交配置文件** — 其他编辑器仍不一致；正确做法是把通用规则提交到仓库。
- **坑 2：EditorConfig 和 Formatter 冲突** — 保存时反复改动；正确做法是让两套配置在缩进、换行和行宽上保持一致。
- **坑 3：忽略行尾换行和换行符** — Windows 与 Linux 协作时 diff 变大；正确做法是统一 `end_of_line = lf`。

### 进阶说明

团队可以在 Pull Request 模板中要求“已执行格式化和 Checkstyle”。如果项目使用 Spotless、google-java-format 或 Maven formatter 插件，可以把格式化命令写进 README，让新人不用手动导入复杂 IDE 配置。

## 7. 静态分析与 CI 质量门禁（Static Analysis and CI Quality Gate）

> 💡 **为什么需要静态分析与 CI 质量门禁？**

Checkstyle 主要检查代码规范，但团队还需要发现潜在空指针、资源泄漏、重复代码、测试覆盖率不足和复杂度过高等问题。静态分析（Static Analysis）和 CI 质量门禁（Quality Gate）能把“代码是否可合并”变成自动化结果，避免问题在人工评审中漏掉。

### 怎么用

常见工具有 Checkstyle、SpotBugs、PMD、JaCoCo、SonarQube。Checkstyle 偏格式和命名，SpotBugs 偏字节码层面的潜在缺陷，PMD 偏坏味道和复杂度，JaCoCo 统计测试覆盖率，SonarQube 聚合质量指标并展示趋势。补充来源：对照 SonarQube、SpotBugs、PMD、JaCoCo 官方文档和 Java 入门工程化大纲补充本节，用来连接“规范”与“持续集成”的实践断层。

质量门禁要循序渐进。新项目可以要求新增代码没有 Blocker/Critical 问题、单元测试通过、覆盖率不下降、Checkstyle 无违规。老项目不适合一次性要求历史问题全清零，可以采用“新代码更干净”的策略。

### 试一试

```yaml
# 示例：GitHub Actions 中运行 Maven 校验
name: java-check # 定义流水线名称
on: [push, pull_request] # 推送和 PR 时触发
jobs: # 定义任务集合
  build: # 定义构建任务
    runs-on: ubuntu-latest # 使用 Ubuntu 运行环境
    steps: # 定义执行步骤
      - uses: actions/checkout@v4 # 拉取仓库代码
      - uses: actions/setup-java@v4 # 安装 JDK
        with: { distribution: temurin, java-version: '17' } # 使用 Java 17
      - run: mvn -q test checkstyle:check # 运行测试和规范检查
```

预期效果：每次 push 或 Pull Request 都会自动执行测试和 Checkstyle，失败时阻止问题继续流入主分支。

### ⚠️ 常见坑

- **坑 1：门禁只看覆盖率数字** — 高覆盖率不代表断言有效；正确做法是同时关注关键路径测试质量。
- **坑 2：把所有静态分析警告都当必须修复** — 误报和历史问题会淹没重点；正确做法是分级处理。
- **坑 3：CI 失败后直接绕过** — 门禁失去意义；正确做法是修复问题或由负责人明确记录豁免原因。

### 进阶说明

成熟团队会把质量门禁和分支保护结合：主分支必须通过构建、测试、规范检查和至少一人评审才能合并。这样规范不再依赖个人记忆，而成为协作流程的一部分。

## 8. 代码评审规范（Code Review Convention）

> 💡 **为什么需要代码评审规范？**

代码评审（Code Review）不是找茬，也不是只看格式。它的目标是在代码进入主分支前，让另一个人确认需求理解、边界处理、可读性、测试和风险是否合理。没有评审规范时，评审会变成个人偏好争论，或者只留下“LGTM”却没有真正发现问题。

### 怎么用

一个实用的评审规范要说明三件事：提交者提交什么，评审者看什么，争议如何处理。提交者应提供变更背景、影响范围、测试结果、截图或接口示例；评审者应优先看需求是否满足、代码是否清晰、异常和边界是否处理、测试是否覆盖、是否有安全和性能风险。格式、命名、换行等能自动检查的内容交给工具，不要让人工评审被低价值问题淹没。

评审意见要具体、可执行、区分严重程度。可以使用 `must` 表示必须修改，`suggestion` 表示建议，`question` 表示疑问。提出问题时最好给出原因，例如“这里直接吞掉异常会让调用方误以为保存成功，建议记录上下文后抛出业务异常”。提交者回应时不要只写“已改”，应说明改在哪里或为什么不改。

代码评审也要控制大小。一次 PR 修改 200 行以内通常更容易认真评审；超过 800 行且混合重构、格式化和功能变更，评审质量会明显下降。补充来源：对照 Google Engineering Practices、GitHub code review 指南和企业 Pull Request 模板补充本节，因为开发规范最终需要通过评审流程落地。

### 试一试

```markdown
<!-- 示例：最小 Pull Request 模板 -->
## 变更说明
- 新增订单创建前的库存校验

## 验证方式
- 执行 `mvn test`
- 手动调用 `POST /orders`

## 风险范围
- 影响订单创建流程
```

预期效果：提交 PR 时，评审者能快速知道变更内容、验证方式和风险范围，不必从代码 diff 中猜背景。

### ⚠️ 常见坑

- **坑 1：评审只挑个人风格** — 会消耗协作信任；正确做法是把风格交给工具，人工关注行为和设计。
- **坑 2：PR 过大且无说明** — 评审者只能粗略浏览；正确做法是拆小提交并写清背景。
- **坑 3：评审意见没有分级** — 提交者不知道哪些必须改；正确做法是标注 must、suggestion 或 question。

### 进阶说明

高质量评审不是越慢越好。团队可以约定响应时间、阻塞级别和紧急修复流程。线上 hotfix 可以先走快速评审和自动化验证，事后再补充复盘和结构性改进。

## 9. 文档与注释规范（Documentation and Comment Convention）

> 💡 **为什么需要文档与注释规范？**

代码会告诉机器“怎么做”，但不一定告诉后来者“为什么这样做”。当接口存在兼容历史、业务规则来自合同、某个判断是为了规避线上故障时，如果没有文档和注释，维护者很容易把关键逻辑当成冗余代码删掉。

### 怎么用

注释应解释意图、约束和例外，而不是重复语法。好注释会说明“为什么不能删除这个分支”“为什么这里必须先查缓存再查数据库”“为什么超时时间设置为 3 秒”。坏注释只是把 `i++` 写成“i 自增”。公共 API、复杂算法、非显然业务规则、临时兼容逻辑和外部系统假设都适合写注释。

文档分层也要清楚。README 说明项目如何启动、测试、构建和部署；接口文档说明请求、响应、错误码和认证；设计文档说明关键方案和取舍；运维手册说明发布、回滚、监控和故障处理。补充来源：对照 Oracle Javadoc、Google developer documentation style guide 和常见工程化入门大纲补充本节，因为“其他规则”中常包含注释和文档，但原路线没有展开。

Java 项目还要理解 Javadoc。公共类、公共方法、复杂参数和返回值可以用 Javadoc 描述契约。不要给所有私有方法机械生成 Javadoc，那会制造噪声；优先给跨模块、跨团队、跨服务边界的 API 写清楚。

### 试一试

```java
// 示例：用注释说明业务原因
public class CommentDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        int retry = retryCount(true); // 获取重试次数
        System.out.println(retry); // 输出：3
    } // 结束 main

    static int retryCount(boolean paymentCallback) { // 根据场景返回重试次数
        // 支付回调可能因网络抖动重复到达，最多重试 3 次避免长时间阻塞线程。
        return paymentCallback ? 3 : 1; // 返回对应重试次数
    } // 结束方法
} // 结束类
```

预期效果：运行后输出 `3`；注释解释了业务约束，而不是重复 `return` 语法。

### ⚠️ 常见坑

- **坑 1：注释和代码不同步** — 比没有注释更误导；正确做法是修改逻辑时同步修改或删除注释。
- **坑 2：README 只写项目名称** — 新人无法启动项目；正确做法是写清环境、启动、测试和常见问题。
- **坑 3：把临时方案写成永久事实** — 后续没人敢改；正确做法是标注原因、负责人和清理条件。

### 进阶说明

重要设计决策可以写 ADR（Architecture Decision Record，架构决策记录）：记录背景、候选方案、决策、后果和日期。ADR 不需要很长，但能帮助团队在半年后理解当初为什么这样设计。

## 10. 安全编码规范（Secure Coding Convention）

> 💡 **为什么需要安全编码规范？**

开发规范如果只关注缩进和命名，会漏掉更严重的问题：SQL 注入、越权访问、敏感信息泄露、日志暴露 Token、反序列化风险和路径遍历。安全编码规范（Secure Coding Convention）把这些高风险行为提前写成规则，让开发者在编码阶段就避免常见漏洞。

### 怎么用

Java 项目最基本的安全规则包括：所有外部输入都不可信；权限判断必须在后端执行；SQL 使用预编译或 ORM 参数绑定，不拼接用户输入；日志不打印密码、验证码、Token、身份证号和完整银行卡；文件上传要检查类型、大小和保存路径；接口返回不要暴露堆栈和内部表结构；重要操作要有审计日志。

安全规则要进入代码评审和自动化扫描。人工评审看业务越权、数据范围和敏感字段；工具扫描依赖漏洞、硬编码密钥和常见危险 API。补充来源：对照 OWASP Top 10、CERT Oracle Secure Coding Standard for Java 和常见企业安全规范补充本节。

### 试一试

```java
// 示例：用参数占位表达安全查询思路
public class SecureCodingDemo { // 定义演示类
    public static void main(String[] args) { // 程序入口
        String sql = "select * from user where id = ?"; // 使用占位符
        int userId = 1001; // 模拟用户输入
        System.out.println(sql + " ; param=" + userId); // 输出安全查询模板
    } // 结束 main
} // 结束类
```

预期效果：运行后输出带 `?` 的 SQL 模板和参数值，表达不要把用户输入直接拼进 SQL 字符串。

### ⚠️ 常见坑

- **坑 1：前端隐藏按钮就认为无权限** — 用户可以直接请求接口；正确做法是后端按用户身份和资源范围鉴权。
- **坑 2：日志打印完整请求对象** — 敏感字段泄露；正确做法是脱敏并限制日志字段。
- **坑 3：依赖版本长期不升级** — 已知漏洞被利用；正确做法是定期扫描依赖并评估升级。

### 进阶说明

安全编码不是安全团队单独负责。开发者应在需求、设计、编码、评审、测试和上线各阶段都考虑安全边界；高风险接口应配合安全测试和灰度监控。

## 11. 配置与环境规范（Configuration and Environment Convention）

> 💡 **为什么需要配置与环境规范？**

同一套 Java 代码通常会运行在开发、测试、预发和生产环境。数据库地址、Redis 地址、日志级别、第三方密钥和开关参数如果散落在代码里，部署时很容易改错环境，甚至把生产密钥提交到仓库。

### 怎么用

配置规范要求代码和配置分离。代码里只读取配置项，不硬编码环境差异；不同环境使用不同配置文件、环境变量或配置中心。配置项命名要稳定，例如 `app.payment.timeout-seconds` 比 `time1` 更可维护。敏感配置不进入 Git，使用环境变量、密钥管理服务或部署平台注入。

Spring Boot 项目常见做法是把通用配置放在 `application.yml`，环境差异放在 `application-dev.yml`、`application-prod.yml`，通过 profile 切换。补充来源：对照 Spring Boot Externalized Configuration、十二要素应用（Twelve-Factor App）和企业配置管理规范补充本节。

配置还要有变更流程。生产配置的修改应当有申请、评审、灰度和回滚记录，不能在服务器上临时手改后不留痕。配置项删除也要谨慎，先确认代码中没有读取，再确认旧版本应用不会回滚使用。对于开关类配置，要写清默认值、影响范围和关闭条件，避免临时开关长期存在却无人知道用途。配置评审还要关注“谁能改”和“何时生效”。立即生效的配置风险更高，应限制权限，并在变更记录中写明观察指标，方便故障时快速关联最近变更。

### 试一试

```yaml
# 示例：最小 Spring Boot 配置片段
spring:
  profiles:
    active: dev # 指定当前环境
app:
  payment:
    timeout-seconds: 3 # 设置支付超时时间
```

预期效果：应用启动后可以读取 `app.payment.timeout-seconds=3`，不同环境可用不同 profile 覆盖该值。

### ⚠️ 常见坑

- **坑 1：把生产密码写进配置并提交** — 泄露后必须轮换；正确做法是敏感值通过密钥系统注入。
- **坑 2：环境命名混乱** — dev、test、prod 配错会造成事故；正确做法是统一环境名和启动参数。
- **坑 3：配置项没有默认值和说明** — 新人不知道怎么启动；正确做法是在 README 或配置模板中解释必填项。

### 进阶说明

大型系统会使用 Nacos、Apollo、Spring Cloud Config 等配置中心。配置中心能动态下发配置，但也要控制权限、审计变更和灰度发布。新人接手项目时，应先阅读配置模板和环境说明，再启动服务，避免把本地临时配置误当成团队标准，并记录自己的本地差异，提交前再次核对，确保一致。

---

### ✅ 你已经学会了什么

- [ ] 我能说明代码风格（Code Style）如何降低评审和协作成本。
- [ ] 我能用缩进、换行、空格和 import 顺序写出统一 Java 代码。
- [ ] 我理解命名（Naming）中类名、方法名、变量名、常量名和包名的基本规则。
- [ ] 我能避免拼音命名、空泛方法名和类型重复命名。
- [ ] 我能说出异常、日志、空值、资源关闭、魔法值和分层边界等其他规则的意义。
- [ ] 我能用返回空集合代替返回 `null`，降低调用方空指针风险。
- [ ] 我能解释 Checkstyle 与格式化工具、SpotBugs、PMD、SonarQube 的区别。
- [ ] 我能编写最小 `checkstyle.xml` 并在 Maven 中启用检查。
- [ ] 我能写出 `type(scope): subject` 形式的提交信息。
- [ ] 我能按提交规范拆分功能、修复、格式化和测试变更。
- [ ] 我能用 `.editorconfig` 统一编码、缩进、换行符和文件末尾换行。
- [ ] 我能区分 EditorConfig、IDE Formatter 和 Checkstyle 的职责。
- [ ] 我能说明 Checkstyle、SpotBugs、PMD、JaCoCo、SonarQube 的不同侧重点。
- [ ] 我能把静态分析和 CI 质量门禁接入 Pull Request 流程。
- [ ] 我能按代码评审规范提交 PR，并区分必须修改、建议和疑问类评审意见。
- [ ] 我能区分有价值注释、噪声注释、README、接口文档、设计文档和运维手册。
- [ ] 我能按安全编码规范避免 SQL 注入、越权、敏感日志和依赖漏洞等常见风险。
- [ ] 我能按配置与环境规范区分代码、普通配置和敏感配置。

### 📚 延伸阅读

- 想深入了解：搜索 "Checkstyle 官方文档 Checks"
- 想深入了解：搜索 "Google Java Style Guide"
- 想深入了解：搜索 "Conventional Commits official specification"
- 想深入了解：搜索 "EditorConfig official"
- 想深入了解：搜索 "SonarQube quality gate"
- 想深入了解：搜索 "Google code review developer guide"
- 想深入了解：搜索 "Oracle Javadoc guide"
- 想深入了解：搜索 "Architecture Decision Record"
- 想深入了解：搜索 "OWASP Top 10"
- 想深入了解：搜索 "CERT Oracle Secure Coding Standard for Java"
- 想深入了解：搜索 "Spring Boot externalized configuration"
- 想深入了解：搜索 "Twelve-Factor App config"
- 相关知识点：Git 版本控制与协作流程（见 22_Git版本控制与协作流程.md）
- 相关知识点：Maven / Gradle 构建检查（见 20_构建工具、依赖管理与私服.md）
