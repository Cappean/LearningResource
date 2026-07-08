# MyBatis与MyBatisPlus持久层开发（MyBatis and MyBatis-Plus Persistence）

> 📌 **适用版本**：MyBatis 3.5.x、MyBatis-Plus 3.5.x；Spring 5/6 均可整合，注意 `javax`/`jakarta` 生态差异。
> 🎯 **学习优先级**：必学：企业 Java 项目常用它连接业务对象与关系型数据库，是 CRUD、动态查询和分页的基础。
> 📖 **前置要求**：建议先看 13_MySQL数据库基础.md 与 16_Spring核心IOC、AOP与事务.md。

---

## 1. MyBatis 增删改查

> 💡 **为什么需要 MyBatis CRUD？**

业务系统最终要把用户、订单、库存等对象写入数据库。MyBatis 让你保留 SQL 控制权，同时把结果映射为 Java 对象，适合需要清楚掌握 SQL、索引和性能的项目。

#### 怎么用

MyBatis 的核心是 Mapper 接口和 SQL 映射。简单 SQL 可以写注解，复杂 SQL 推荐写 XML 映射文件。CRUD 指创建（Create）、读取（Read）、更新（Update）、删除（Delete）。入门时先掌握参数绑定、结果映射、主键返回和影响行数判断。Mapper 方法应表达一次数据库操作，事务边界放在 Service 层，而不是 Mapper 层。

MyBatis 不等于不用 SQL。它解决的是 JDBC 样板代码、参数设置、结果集映射和动态 SQL 组织；SQL 是否高效仍由开发者负责。补充来源：MyBatis 官方 Getting Started、XML Mapper 和 Java API 文档。

#### 试一试

```java
import org.apache.ibatis.annotations.Insert; // 插入注解
import org.apache.ibatis.annotations.Options; // 主键回填注解
import org.apache.ibatis.annotations.Select; // 查询注解

class User { // 用户实体
  public Long id; // 用户主键
  public String name; // 用户姓名
} // 结束实体

interface UserMapper { // 用户 Mapper
  @Insert("insert into user(name) values(#{name})") // 插入 SQL
  @Options(useGeneratedKeys = true, keyProperty = "id") // 回填自增主键
  int insert(User user); // 返回影响行数

  @Select("select id,name from user where id=#{id}") // 查询 SQL
  User findById(Long id); // 返回用户对象
} // 结束 Mapper
```

预期效果：调用 `insert` 后数据库新增一行，`user.id` 被回填；调用 `findById(1L)` 返回 id 为 1 的用户。实际运行需准备 MyBatis 会话工厂、数据源和 `user` 表。

#### ⚠️ 常见坑

- **坑 1：用 `${}` 拼接用户输入** — 它是字符串替换，容易 SQL 注入；普通参数必须用 `#{}` 预编译绑定。
- **坑 2：忽略影响行数** — 更新或删除返回 0 可能表示数据不存在或并发冲突；业务层应判断。
- **坑 3：实体字段和列名不匹配** — `user_name` 与 `userName` 需要开启驼峰映射或写 resultMap。

#### 进阶说明

复杂映射建议使用 resultMap，尤其是一对一、一对多、枚举类型和自定义类型处理器。高并发更新应结合版本号或唯一约束，不要只依赖“先查后改”。

## 2. 全局配置

> 💡 **为什么需要全局配置？**

项目里几十个 Mapper 如果各自处理命名、缓存、日志和类型转换，行为会不一致。MyBatis 全局配置（Configuration）集中定义下划线转驼峰、日志实现、懒加载、别名、插件和类型处理器，让持久层行为可预期。

#### 怎么用

常用配置包括 `mapUnderscoreToCamelCase`、`logImpl`、`typeAliasesPackage`、`mapperLocations`、`cacheEnabled`。Spring 项目通常在 XML 或 SpringBoot YAML 中配置。配置不要一次开满，先满足项目约定：字段命名、Mapper 扫描、SQL 日志、分页插件和类型处理。

#### 试一试

```yaml
mybatis: # MyBatis 配置根节点
  mapper-locations: classpath:/mapper/*.xml # 扫描 XML 映射文件
  type-aliases-package: com.example.demo.entity # 注册实体别名
  configuration: # 原生 Configuration 设置
    map-underscore-to-camel-case: true # user_name 映射为 userName
    log-impl: org.apache.ibatis.logging.stdout.StdOutImpl # 控制台输出 SQL
```

预期效果：Mapper XML 被加载，`user_name` 可自动映射为 `userName`，开发环境控制台能看到 SQL。

#### ⚠️ 常见坑

- **坑 1：生产环境开启详细 SQL 日志** — 大量日志会影响性能并暴露敏感数据；生产应接入审计和脱敏日志。
- **坑 2：Mapper XML 路径写错** — 编译后资源不在 classpath 会导致 `Invalid bound statement`；检查 `target/classes`。
- **坑 3：配置写在错误前缀下** — MyBatis 与 MyBatis-Plus 的 starter 前缀略有差异；按实际依赖查官方配置。

#### 进阶说明

全局配置要纳入团队约定。字段命名、逻辑删除、分页插件、乐观锁和审计字段一旦在项目中确定，就不要让每个模块随意改。

## 3. 动态 SQL

> 💡 **为什么需要动态 SQL？**

查询列表时，用户名、状态、时间范围、排序条件都可能为空。如果手写字符串拼接，代码容易注入、空格错误和条件重复；动态 SQL（Dynamic SQL）用 XML 标签安全地按条件生成 SQL。

#### 怎么用

常用标签有 `if`、`where`、`set`、`foreach`、`choose`。`where` 会自动处理多余的 `and`，`set` 会自动处理多余逗号，`foreach` 适合 `in` 查询和批量插入。动态 SQL 的目标不是炫技，而是让 SQL 在各种参数组合下都合法、可读、可解释。

#### 试一试

```xml
<select id="list" resultType="User"> <!-- 定义查询语句 -->
  select id,name,status from user <!-- 查询基础字段 -->
  <where> <!-- 自动生成 where 并清理 and -->
    <if test="name != null and name != ''"> <!-- 判断姓名条件 -->
      and name like concat('%', #{name}, '%') <!-- 模糊查询姓名 -->
    </if> <!-- 结束姓名判断 -->
    <if test="status != null"> <!-- 判断状态条件 -->
      and status = #{status} <!-- 精确匹配状态 -->
    </if> <!-- 结束状态判断 -->
  </where> <!-- 结束 where -->
</select> <!-- 结束查询 -->
```

预期效果：`name` 为空时不拼姓名条件，`status` 为空时不拼状态条件；两个都为空时不会生成错误的 `where and`。

#### ⚠️ 常见坑

- **坑 1：`if` 中判断字符串只写 `name != null`** — 空字符串仍会进入条件；应同时判断 `name != ''`。
- **坑 2：`foreach` 处理空集合** — `in ()` 是非法 SQL；业务层应提前判断或在 XML 中处理。
- **坑 3：动态排序使用 `#{}`** — 列名不能用预编译参数；若必须动态排序，要使用白名单后再 `${}` 拼接。

#### 进阶说明

MyBatis 还有独立的 MyBatis Dynamic SQL 库，适合喜欢 Java DSL 的团队。传统 XML 更直观，尤其便于 DBA 和开发共同审查 SQL。

## 4. 缓存

> 💡 **为什么需要理解 MyBatis 缓存？**

缓存可以减少重复查询，但错误使用会返回旧数据或隐藏事务问题。MyBatis 有一级缓存和二级缓存，了解它们的作用域，能避免“同一事务里查到旧对象”“跨会话缓存脏数据”等问题。

#### 怎么用

一级缓存默认开启，作用域通常是 SqlSession，同一个会话内相同查询可能复用结果。二级缓存作用于 Mapper 命名空间，需要显式开启并配置，跨 SqlSession 生效。企业项目中，二级缓存很少作为主缓存方案；更常见的是在 Service 层使用 Redis、Caffeine 等，并明确失效策略。

#### 试一试

```xml
<mapper namespace="com.example.UserMapper"> <!-- Mapper 命名空间 -->
  <cache/> <!-- 开启该命名空间二级缓存 -->
  <select id="findById" resultType="User" useCache="true"> <!-- 使用缓存 -->
    select id,name from user where id=#{id} <!-- 查询用户 -->
  </select> <!-- 结束查询 -->
</mapper> <!-- 结束 Mapper -->
```

预期效果：同一命名空间下可复用查询缓存；插入、更新、删除默认会清空该命名空间缓存。真实项目上线前必须评估一致性。

#### ⚠️ 常见坑

- **坑 1：把二级缓存当分布式缓存** — 默认缓存不跨应用实例；集群下容易不一致，应使用专门缓存组件。
- **坑 2：实体不可序列化** — 部分缓存实现需要序列化对象；实体应实现要求或改用合适缓存。
- **坑 3：更新其他表导致缓存未失效** — 关联查询可能依赖多个表；命名空间缓存不懂业务关系。

#### 进阶说明

缓存策略应贴近业务读写比例。强一致写多场景少用缓存，读多写少可缓存 DTO 或聚合结果，并设计 TTL、主动失效和防击穿方案。

## 5. 框架整合与逆向工程

> 💡 **为什么需要框架整合与逆向工程？**

MyBatis 单独运行需要手动管理 SqlSession，Spring 项目则希望 Mapper 像普通 Bean 一样注入，并加入 Spring 事务。逆向工程（Reverse Engineering）可以从数据库表生成实体、Mapper 和 XML，减少重复代码，但也容易生成低质量代码。

#### 怎么用

Spring 整合 MyBatis 依赖 `SqlSessionFactoryBean`、`MapperScannerConfigurer` 或 SpringBoot starter。事务由 Spring 的事务管理器控制，Mapper 只负责 SQL。逆向工程常用 MyBatis Generator（MBG）或 MyBatis-Plus 代码生成器。生成代码只适合初始骨架，不应反复覆盖手写业务查询。

#### 试一试

```java
import org.mybatis.spring.annotation.MapperScan; // 扫描 Mapper 接口
import org.springframework.boot.autoconfigure.SpringBootApplication; // Boot 应用注解

@MapperScan("com.example.demo.mapper") // 注册 Mapper 为 Spring Bean
@SpringBootApplication // 启动 SpringBoot 自动配置
class DemoApplication { // 应用入口类
  public static void main(String[] args) { // 主方法
    org.springframework.boot.SpringApplication.run(DemoApplication.class, args); // 启动应用
  } // 结束主方法
} // 结束类
```

预期效果：`com.example.demo.mapper` 包下的 Mapper 接口可被 Service 构造器注入，事务注解能控制 Mapper 执行。

#### ⚠️ 常见坑

- **坑 1：生成器覆盖手写 XML** — 会丢失复杂 SQL；生成目录和手写目录应分开。
- **坑 2：Mapper 没被 Spring 扫描** — 注入时报找不到 Bean；检查 `@MapperScan` 包路径。
- **坑 3：事务注解加在 Mapper 上** — Mapper 是数据访问接口，事务边界应放 Service，便于组合多个 Mapper 操作。

#### 进阶说明

代码生成要服务规范，而不是替代建模。生成实体前先确认表命名、主键、逻辑删除、乐观锁、时间字段和索引策略。

## 6. MyBatis-Plus 通用 CRUD

> 💡 **为什么需要 MyBatis-Plus？**

很多单表增删改查非常重复，手写 XML 会浪费时间。MyBatis-Plus 在 MyBatis 上提供通用 CRUD、分页、逻辑删除、乐观锁等能力，让简单表操作更快，同时保留自定义 SQL 能力。

#### 怎么用

实体继承不是必须的，常见方式是 Mapper 继承 `BaseMapper<T>`，Service 可继承 `IService<T>` 和 `ServiceImpl`。`insert`、`selectById`、`updateById`、`deleteById` 能覆盖大量单表场景。复杂关联、多表聚合和性能敏感 SQL 仍建议写自定义 Mapper。

#### 试一试

```java
import com.baomidou.mybatisplus.core.mapper.BaseMapper; // 通用 Mapper
import com.baomidou.mybatisplus.annotation.TableId; // 主键注解
import com.baomidou.mybatisplus.annotation.TableName; // 表名注解

@TableName("user") // 指定数据库表
class UserEntity { // 用户实体
  @TableId // 标记主键
  private Long id; // 用户 ID
  private String name; // 用户姓名
} // 结束实体

interface UserMpMapper extends BaseMapper<UserEntity> { // 继承通用 CRUD
} // 不写方法也有基础操作
```

预期效果：`UserMpMapper` 自动拥有 `insert`、`selectById`、`updateById`、`deleteById` 等方法。

#### ⚠️ 常见坑

- **坑 1：把 MP 当作不需要 SQL 的框架** — 复杂查询仍要理解 SQL 和索引；Wrapper 生成的 SQL 也要审查。
- **坑 2：实体注解和表结构不一致** — 主键策略、字段名、逻辑删除字段不一致会导致操作异常。
- **坑 3：Service 层直接暴露通用方法给外部** — 可能绕过业务校验；对外接口应封装业务语义。

#### 进阶说明

MyBatis-Plus 与 Spring Data JPA 都能减少 CRUD。MP 更贴近 SQL 和 MyBatis 生态，JPA 更强调对象关系映射和领域模型。已有 MyBatis 项目通常选 MP 增强；全新复杂领域模型可评估 JPA。

## 7. 条件构造器

> 💡 **为什么需要条件构造器？**

列表查询经常按多个可选条件组合，XML 动态 SQL 写多了会重复。条件构造器（Wrapper）用 Java 链式 API 拼接条件，适合单表或简单条件查询。

#### 怎么用

常用类有 `QueryWrapper`、`LambdaQueryWrapper`、`UpdateWrapper`。推荐使用 Lambda 版本，字段引用来自实体 getter，重构字段名时更安全。条件方法一般都有 `condition` 参数，可在值为空时不拼条件。

#### 试一试

```java
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper; // Lambda 条件构造器
import java.util.List; // 列表类型

class UserQueryService { // 查询服务
  private final UserMpMapper mapper; // 注入 Mapper
  UserQueryService(UserMpMapper mapper) { this.mapper = mapper; } // 构造器注入
  List<UserEntity> list(String name) { // 按姓名查询
    var qw = new LambdaQueryWrapper<UserEntity>(); // 创建条件对象
    qw.like(name != null && !name.isBlank(), UserEntity::getName, name); // 有姓名才拼 like
    qw.orderByDesc(UserEntity::getId); // 按 ID 倒序
    return mapper.selectList(qw); // 执行查询
  } // 结束方法
} // 结束类
```

预期效果：`name` 非空时 SQL 包含 `name like ?`，为空时不拼该条件，并按 ID 倒序返回。

#### ⚠️ 常见坑

- **坑 1：Wrapper 复用** — 条件对象是可变的，复用会残留条件；每次查询创建新对象。
- **坑 2：滥用 `last` 拼接 SQL** — 它会直接追加片段，可能注入；只对受控常量使用。
- **坑 3：用字符串列名 Wrapper** — 字段改名后不会编译报错；优先 LambdaWrapper。

#### 进阶说明

Wrapper 适合简单查询，不适合复杂多表报表。多表查询可用 XML、自定义 SQL、视图或专门查询模型，避免把 Wrapper 链写成难读的“代码 SQL”。

## 8. 代码生成器、插件扩展与自定义全局操作

> 💡 **为什么需要生成器和插件？**

统一实体、Mapper、Service、Controller 骨架能减少重复劳动；分页、乐观锁、租户、数据权限等横切能力也不适合在每条 SQL 中手写。MyBatis-Plus 通过代码生成器（Code Generator）和插件（Interceptor）提供统一扩展点。

#### 怎么用

代码生成器应按项目模板输出到独立目录，人工检查后再合并。插件常见有分页插件、乐观锁插件、租户插件、防全表更新删除插件。自定义全局操作可以通过注入自定义方法或扩展 SQL 注入器实现，但这是进阶能力，只有团队确实需要统一批量方法时再使用。

#### 试一试

```java
import com.baomidou.mybatisplus.extension.plugins.MybatisPlusInterceptor; // MP 拦截器容器
import com.baomidou.mybatisplus.extension.plugins.inner.PaginationInnerInterceptor; // 分页插件
import org.springframework.context.annotation.Bean; // Bean 注解

class MpConfig { // MP 配置类
  @Bean // 注册为 Spring Bean
  MybatisPlusInterceptor mybatisPlusInterceptor() { // 创建拦截器
    var interceptor = new MybatisPlusInterceptor(); // 创建插件容器
    interceptor.addInnerInterceptor(new PaginationInnerInterceptor()); // 添加分页插件
    return interceptor; // 返回插件容器
  } // 结束方法
} // 结束类
```

预期效果：使用 MyBatis-Plus 分页查询时，插件会自动改写 SQL 并生成分页语句。不同数据库可指定 DbType 以减少识别成本。

#### ⚠️ 常见坑

- **坑 1：分页插件没注册** — `Page` 参数存在但 SQL 不分页；确认拦截器 Bean 生效。
- **坑 2：乐观锁字段没有版本注解** — 更新不会带版本条件；实体字段要加 `@Version` 并检查影响行数。
- **坑 3：自定义全局方法过度封装** — 团队成员看不到真实 SQL；只有高频、稳定、可审计的模式才抽全局操作。

#### 进阶说明

插件本质是拦截 MyBatis 执行流程。分页、租户和数据权限都会改写 SQL，必须配合 SQL 日志和测试覆盖，尤其要检查复杂子查询和关联查询是否被错误改写。

## 9. 结果映射与类型处理器

> 💡 **为什么需要结果映射和类型处理器？**

数据库表结构和 Java 对象结构经常不完全一致，例如列名是 `user_name`，对象字段是 `userName`；数据库存的是 `TINYINT`，Java 希望用枚举；一张订单表还可能需要映射用户、明细和状态对象。结果映射（Result Mapping）和类型处理器（TypeHandler）让这些差异在持久层被明确处理，避免业务层到处做手工转换。

#### 怎么用

简单字段可以依赖驼峰映射，复杂场景用 `resultMap`。`id` 标签标识主键，`result` 标签映射普通字段，`association` 表示一对一对象，`collection` 表示一对多集合。类型处理器负责 Java 类型和 JDBC 类型之间的转换，例如枚举、JSON 字段、加密字段。使用 resultMap 时要保持字段列表清晰，不要写 `select *`，否则表结构变化会影响对象映射。

#### 试一试

```xml
<resultMap id="userMap" type="User"> <!-- 定义用户映射 -->
  <id column="id" property="id"/> <!-- 映射主键 -->
  <result column="user_name" property="userName"/> <!-- 映射姓名 -->
  <result column="status" property="status"/> <!-- 映射状态 -->
</resultMap> <!-- 结束映射 -->

<select id="find" resultMap="userMap"> <!-- 使用结果映射 -->
  select id,user_name,status from user where id=#{id} <!-- 查询明确字段 -->
</select> <!-- 结束查询 -->
```

预期效果：`user_name` 列会写入 `User.userName` 属性，`status` 会写入对应属性。若使用枚举，可再配置 TypeHandler。

#### ⚠️ 常见坑

- **坑 1：一对多映射导致重复对象** — 关联查询结果是扁平行，映射集合时要正确设置主键，否则对象去重失败。
- **坑 2：`select *` 配合 resultMap** — 新增列或同名列会导致映射混乱；生产 SQL 应列出字段。
- **坑 3：TypeHandler 未注册** — 枚举或 JSON 转换不生效；要在全局配置或字段上明确处理器。

#### 进阶说明

复杂聚合查询不一定要映射成完整领域对象。很多列表页只需要查询 DTO，直接用 resultType 或 resultMap 映射到查询模型更清晰，也能减少无用字段。

## 10. 分页、批量操作与性能边界

> 💡 **为什么需要关注分页和批量性能？**

后台列表、导出、批量导入和批量状态更新是高频功能。如果分页写错，会全表扫描；如果批量操作逐条提交，会拖垮数据库；如果一次导出全部数据，会耗尽内存。

#### 怎么用

分页要明确排序字段，避免同一页数据跳动。MyBatis-Plus 可用分页插件，MyBatis 可写 `limit` 或使用插件。批量插入可以使用 MyBatis `foreach` 拼接多值插入，也可以在 JDBC 层启用批处理；超大批量要分片提交。导出数据应使用游标、流式查询或分页拉取，并控制最大导出行数。

#### 试一试

```xml
<insert id="batchInsert"> <!-- 批量插入语句 -->
  insert into user(name,status) values <!-- 插入列 -->
  <foreach collection="list" item="u" separator=","> <!-- 遍历用户列表 -->
    (#{u.name}, #{u.status}) <!-- 绑定单个用户 -->
  </foreach> <!-- 结束遍历 -->
</insert> <!-- 结束插入 -->
```

预期效果：传入多个用户时生成一条多 values 插入语句，减少数据库往返次数。列表过大时应拆批，例如每 500 或 1000 条一批。

#### ⚠️ 常见坑

- **坑 1：分页没有稳定排序** — 数据新增或更新时翻页结果重复或遗漏；应使用唯一或联合排序。
- **坑 2：一次批量过大** — SQL 太长或锁持有太久；按数据库和业务压力拆批。
- **坑 3：导出时加载全部结果到内存** — 大结果集会 OOM；使用分页、游标或异步任务。

#### 进阶说明

性能优化要看执行计划。MyBatis 或 MP 只是生成 SQL 的工具，最终仍要用数据库索引、慢查询日志、`explain` 和压测数据判断是否可上线。

## 11. 逻辑删除、乐观锁与审计字段

> 💡 **为什么需要这些通用字段能力？**

企业系统很少真正删除关键数据，通常要保留审计记录；并发修改同一行时，也需要避免后写覆盖先写。逻辑删除（Logical Delete）、乐观锁（Optimistic Lock）和审计字段能把这些横切规则统一起来。

#### 怎么用

MyBatis-Plus 提供 `@TableLogic` 标注逻辑删除字段，删除操作会变成更新删除标记，查询自动追加未删除条件。`@Version` 标注版本字段，更新时带上版本条件并自动递增。创建时间、更新时间、创建人、更新人可以用自动填充处理器统一写入。是否使用这些能力要和数据库约束、唯一索引和业务恢复流程一起设计。

#### 试一试

```java
import com.baomidou.mybatisplus.annotation.TableLogic; // 逻辑删除注解
import com.baomidou.mybatisplus.annotation.Version; // 乐观锁注解

class ProductEntity { // 商品实体
  private Long id; // 商品 ID
  @Version // 标记版本字段
  private Integer version; // 并发版本号
  @TableLogic // 标记逻辑删除字段
  private Integer deleted; // 0 未删 1 已删
} // 结束实体
```

预期效果：配置插件后，删除会更新 `deleted` 字段；更新会带上 `version` 条件，版本不匹配时影响行数为 0。

#### ⚠️ 常见坑

- **坑 1：逻辑删除字段未加入唯一索引设计** — 删除后重建同名数据可能被唯一约束挡住；要按业务设计组合唯一键。
- **坑 2：乐观锁失败不处理** — 影响行数为 0 表示并发冲突；业务应提示重试或重新加载。
- **坑 3：审计字段由前端传入** — 创建人和更新时间不能信任客户端；应在后端上下文统一填充。

#### 进阶说明

逻辑删除不是回收站的完整方案。恢复数据时还要考虑关联表、唯一键、审计日志和权限。核心财务数据通常使用状态流转和冲正记录，而不是简单逻辑删除。

## 12. MyBatis 执行流程与插件原理

> 💡 **为什么需要执行流程？**

当分页插件不生效、SQL 日志看不到、参数类型错误或缓存结果异常时，只看 Mapper 接口很难定位。理解 MyBatis 执行流程能帮助你知道拦截器在哪个环节工作、SQL 何时生成、参数何时绑定。

#### 怎么用

一次 Mapper 调用大致经过 Mapper 代理、MappedStatement、Executor、StatementHandler、ParameterHandler、ResultSetHandler。Executor 负责执行和缓存，StatementHandler 负责准备 SQL，ParameterHandler 负责设置参数，ResultSetHandler 负责处理结果集。插件通过拦截这些核心对象的方法实现扩展，例如分页插件常在 StatementHandler 阶段改写 SQL。

#### 试一试

```java
import org.apache.ibatis.plugin.Intercepts; // 拦截器注解
import org.apache.ibatis.plugin.Signature; // 方法签名
import org.apache.ibatis.executor.Executor; // 执行器

@Intercepts(@Signature(type = Executor.class, method = "update", args = {org.apache.ibatis.mapping.MappedStatement.class, Object.class})) // 拦截更新
class AuditInterceptor { // 审计拦截器示例
} // 实际项目需实现 Interceptor 接口
```

预期效果：这是插件签名的最小形态，表示准备拦截 Executor 的 update 方法。真实插件还要实现 `intercept`、`plugin` 和 `setProperties`。

#### ⚠️ 常见坑

- **坑 1：多个插件顺序不清** — 分页、租户、数据权限都改 SQL，顺序会影响结果；要统一配置并测试。
- **坑 2：插件改写 SQL 后不看执行计划** — 改写可能破坏索引；上线前仍要检查慢查询。
- **坑 3：在插件中写业务逻辑** — 插件是基础设施扩展，不应依赖具体业务服务。

#### 进阶说明

MyBatis-Plus 的很多能力也是基于 MyBatis 插件和增强 Mapper 实现。理解原生流程后，使用 MP 时更容易判断问题属于 MyBatis、MP 还是 SQL 本身。

## 13. 持久层测试与 SQL 可维护性

> 💡 **为什么需要持久层测试？**

SQL 错误常常在运行时才暴露，例如字段写错、动态条件漏空格、数据库方言不兼容、分页插件改写异常。持久层测试能在提交前验证 Mapper 与真实数据库结构匹配。

#### 怎么用

简单项目可用测试数据库和 `@MybatisTest` 或 SpringBoot 测试切片。复杂项目建议用 Testcontainers 启动真实 MySQL、PostgreSQL 等数据库，避免 H2 与生产数据库方言差异。SQL 可维护性方面，Mapper XML 应按业务聚合组织，复杂 SQL 加必要注释，核心查询写明索引假设。

#### 试一试

```java
import org.junit.jupiter.api.Test; // 测试注解
import org.mybatis.spring.boot.test.autoconfigure.MybatisTest; // MyBatis 测试切片
import org.springframework.beans.factory.annotation.Autowired; // 注入注解

@MybatisTest // 只加载 MyBatis 相关组件
class UserMapperTest { // Mapper 测试
  @Autowired UserMapper mapper; // 注入 Mapper
  @Test void findById() { // 测试查询
    System.out.println(mapper.findById(1L)); // 输出查询结果
  } // 结束测试
} // 结束类
```

预期效果：测试会加载 Mapper 并执行查询；如果 XML 语句 id 不匹配或 SQL 错误，测试失败。

#### ⚠️ 常见坑

- **坑 1：只 mock Mapper** — mock 无法发现 SQL 错误；核心 Mapper 必须有真实数据库测试。
- **坑 2：测试库结构和生产不一致** — 测试通过但上线失败；表结构应由迁移脚本统一管理。
- **坑 3：SQL 无命名规范** — XML 越写越乱；查询、更新、统计、批量操作要有清晰命名。

#### 进阶说明

SQL 是系统契约的一部分。对核心 SQL，应把执行计划、索引依赖、分页策略和边界条件纳入评审，而不是只看 Java 代码。

## 14. 事务边界、连接池与会话管理

> 💡 **为什么需要理解事务边界和会话？**

MyBatis 操作数据库时背后依赖连接、SqlSession 和 Spring 事务。如果不知道这些对象的边界，就容易在 Service 外随意调用 Mapper、在循环里频繁打开连接，或者以为每条 SQL 都自动处在同一个事务中。

#### 怎么用

在 Spring 项目中，Mapper 通常由 MyBatis-Spring 代理创建，SqlSession 会和当前事务绑定。事务边界应放在 Service 方法上，由 `@Transactional` 管理；一个服务方法里调用多个 Mapper，它们会复用同一个事务上下文。连接池负责复用物理数据库连接，常见实现有 HikariCP。连接池配置要关注最大连接数、连接超时、空闲时间和慢 SQL；连接数不是越大越好，超过数据库承载能力只会放大排队和锁竞争。

如果没有 Spring 事务，每次 Mapper 调用可能在自动提交模式下执行，多个写操作不能保证原子性。批量导入、转账、库存扣减这类场景必须明确事务边界，并结合数据库约束判断影响行数。不要在 Controller 层开启大事务，也不要让事务包住文件上传、远程 HTTP 调用或大批量计算。

#### 试一试

```java
import org.springframework.stereotype.Service; // 服务注解
import org.springframework.transaction.annotation.Transactional; // 事务注解

@Service // 注册服务
class UserRegisterService { // 用户注册服务
  private final UserMapper userMapper; // 用户 Mapper
  private final UserProfileMapper profileMapper; // 资料 Mapper
  UserRegisterService(UserMapper userMapper, UserProfileMapper profileMapper) { // 构造器注入
    this.userMapper = userMapper; // 保存用户 Mapper
    this.profileMapper = profileMapper; // 保存资料 Mapper
  } // 结束构造器
  @Transactional // 两次写入处于同一事务
  void register(User user) { // 注册用户
    userMapper.insert(user); // 插入用户主表
    profileMapper.insertDefault(user.id); // 插入默认资料
  } // 结束方法
} // 结束类
```

预期效果：用户主表和资料表要么都插入成功，要么在异常时一起回滚，避免只存在半个用户。

#### ⚠️ 常见坑

- **坑 1：事务边界放在 Mapper** — Mapper 只代表单条或一组 SQL，业务原子性应由 Service 组合控制。
- **坑 2：连接池开得过大** — 数据库线程和锁资源有限，连接过多会让故障扩散；要结合压测设置。
- **坑 3：事务中执行远程调用** — 远程调用慢或失败会长时间占用数据库连接和锁；应放到事务外或使用事件补偿。

#### 进阶说明

MyBatis 本身不替你设计事务。事务正确性来自 Service 边界、数据库隔离级别、唯一约束、锁策略和异常传播共同配合。排查问题时要同时看 Spring 事务日志、连接池指标和数据库锁等待。

## 15. 数据库迁移脚本与实体同步

> 💡 **为什么需要迁移脚本？**

只在本地手工改表，团队其他人和测试环境就不知道表结构变化。持久层代码、Mapper XML 和数据库结构必须同步演进，否则会出现字段不存在、类型不匹配、索引缺失等运行时错误。

#### 怎么用

常见工具有 Flyway 和 Liquibase。它们把建表、加列、加索引、数据修复写成版本化脚本，应用启动或流水线执行时按顺序迁移数据库。MyBatis 实体和 Mapper 应随着迁移脚本一起提交，不能先发代码后补表，也不能先改生产表再让代码“以后适配”。脚本命名要稳定，已经执行过的脚本不要修改内容，修复应新增下一个版本脚本。

#### 试一试

```sql
-- V2__add_user_status.sql -- Flyway 版本脚本
alter table user add column status tinyint not null default 1; -- 添加状态列
create index idx_user_status on user(status); -- 为状态查询添加索引
```

预期效果：迁移工具执行后，`user` 表新增 `status` 列和状态索引；对应实体和 Mapper 可以安全使用该字段。

#### ⚠️ 常见坑

- **坑 1：修改已执行脚本** — 其他环境校验会失败；已发布脚本应视为不可变。
- **坑 2：代码和脚本分开发布** — 代码访问新列但数据库未迁移会失败；发布流程要保证顺序。
- **坑 3：忽略回滚和大表变更成本** — 大表加列或建索引可能锁表；生产变更要评估窗口和回滚方案。

#### 进阶说明

数据库迁移是持久层工程化的一部分。成熟团队会在 CI 中启动临时数据库，执行全量迁移脚本，再运行 Mapper 测试，确保脚本和代码始终匹配。

## 16. 多数据源、读写分离与分库分表边界

> 💡 **为什么需要了解多数据源？**

随着系统变大，一个应用可能同时访问业务库、报表库和审计库，也可能把读请求发到从库、写请求发到主库。多数据源和读写分离能提升隔离性和吞吐量，但也会引入事务、延迟和路由复杂度。

#### 怎么用

简单多数据源通常为不同数据源创建不同 SqlSessionFactory、事务管理器和 Mapper 扫描路径。读写分离可以在数据源路由层根据只读事务或注解选择主从。分库分表更复杂，通常交给 ShardingSphere 等中间件处理。初学者要先掌握单数据源事务和 SQL 优化，再学习多数据源；不要因为“架构高级”而提前引入。

#### 试一试

```java
import org.springframework.jdbc.datasource.lookup.AbstractRoutingDataSource; // 路由数据源基类

class RoutingDataSource extends AbstractRoutingDataSource { // 自定义路由数据源
  protected Object determineCurrentLookupKey() { // 决定当前数据源 key
    return "master"; // 示例固定走主库
  } // 结束方法
} // 结束类
```

预期效果：真实项目中可根据上下文返回 `master` 或 `slave`，从而把请求路由到不同数据源。示例固定返回主库，仅说明扩展点。

#### ⚠️ 常见坑

- **坑 1：写后立刻读从库** — 主从复制有延迟，可能读不到刚写的数据；关键读应走主库。
- **坑 2：跨数据源事务随意组合** — 本地事务无法保证多个数据库原子提交；需要分布式事务或业务补偿。
- **坑 3：Mapper 扫描路径混乱** — Mapper 绑定错 SqlSessionFactory 会访问错库；包路径要清晰隔离。

#### 进阶说明

多数据源是复杂度交换，不是免费性能提升。引入前要确认瓶颈来自数据库读写压力，而不是 SQL、索引、缓存或连接池配置问题。

## 17. SQL 注入防护与数据访问权限

> 💡 **为什么需要防护 SQL 注入和越权访问？**

持久层直接接触数据库，一旦 SQL 拼接不当，攻击者可能绕过条件读取或修改数据。即使没有注入漏洞，如果查询条件缺少租户、部门或归属人限制，用户也可能通过改 ID 访问别人的数据。

#### 怎么用

普通值绑定必须使用 `#{}` 或 MyBatis-Plus 参数绑定，让数据库使用预编译参数。动态表名、动态列名和排序字段不能直接接收前端字符串，应使用白名单映射。数据权限要尽量靠近查询层：例如在 Service 计算当前用户可访问的租户集合，再传给 Mapper 作为条件；不要只在前端隐藏按钮。对管理端批量导出、删除、更新接口，还要记录审计日志并限制最大范围。

#### 试一试

```java
import java.util.Map; // 使用映射表

class SortFieldGuard { // 排序字段白名单
  private static final Map<String, String> FIELDS = Map.of("name", "name", "id", "id"); // 允许字段
  String column(String field) { // 转换前端字段
    return FIELDS.getOrDefault(field, "id"); // 未命中则使用安全默认值
  } // 结束方法
} // 结束类
```

预期效果：前端只能选择 `name` 或 `id` 排序，不能传入任意 SQL 片段。最终拼接列名前仍要保证字段来自白名单。

#### ⚠️ 常见坑

- **坑 1：排序字段直接 `${sort}`** — 用户可注入 SQL 片段；必须使用白名单。
- **坑 2：只按主键查询不校验归属** — `/orders/2` 可能读取他人订单；查询条件应带用户或租户范围。
- **坑 3：批量操作无范围限制** — 一个错误条件可能更新全表；应启用防全表更新插件并在业务层限制数量。

#### 进阶说明

安全不是安全框架独有职责。认证授权决定用户身份和权限，持久层查询条件决定数据边界；两者缺一不可。

## ✅ 你已经学会了什么

- [ ] 我能使用 MyBatis Mapper 完成增删改查，并区分 `#{}` 和 `${}`。
- [ ] 我能配置 MyBatis 全局选项、Mapper XML 路径、驼峰映射和 SQL 日志。
- [ ] 我能用动态 SQL 处理可选条件、批量参数和安全排序。
- [ ] 我理解 MyBatis 一级缓存和二级缓存的作用域与风险。
- [ ] 我能把 MyBatis 整合进 Spring，并知道逆向工程不能覆盖手写业务 SQL。
- [ ] 我能用 MyBatis-Plus BaseMapper 完成通用 CRUD。
- [ ] 我能用 Lambda 条件构造器写简单查询，并知道 Wrapper 的边界。
- [ ] 我能配置分页等插件，并理解代码生成器和自定义全局操作的适用范围。
- [ ] 我能使用 resultMap 和 TypeHandler 处理字段、枚举和复杂对象映射。
- [ ] 我能为分页、批量插入和大数据导出设计基本性能边界。
- [ ] 我能理解逻辑删除、乐观锁和审计字段的适用场景与常见风险。
- [ ] 我能说出 MyBatis Mapper 调用到 Executor、StatementHandler、ResultSetHandler 的基本流程。
- [ ] 我能为核心 Mapper 编写持久层测试，并维护 SQL 的可读性和可审计性。
- [ ] 我能把 MyBatis Mapper 调用放入正确 Service 事务边界，并理解连接池和 SqlSession 的关系。
- [ ] 我能使用数据库迁移脚本保持表结构、实体和 Mapper 同步演进。
- [ ] 我能说明多数据源、读写分离和分库分表的边界与风险。
- [ ] 我能在持久层防止 SQL 注入，并把数据访问权限落实到查询条件。

## 📚 延伸阅读

- MyBatis 官方文档: https://mybatis.org/mybatis-3/
- MyBatis Generator 文档: https://mybatis.org/generator/
- MyBatis-Plus 指南: https://baomidou.com/
- 相关知识点：MySQL 数据库基础（见 13），Spring 核心 IOC、AOP 与事务（见 16）
