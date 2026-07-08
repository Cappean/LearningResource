# Spring Cloud Netflix 体系与链路治理（Spring Cloud Netflix and Trace Governance）

> 📌 **适用版本**：Spring Boot 3.x、Spring Cloud 2023/2024；Netflix 旧组件以维护和迁移认知为主，新增项目优先现代替代方案。
> 🎯 **学习优先级**：必学：Java 微服务面试和遗留系统大量涉及 Netflix 体系，但必须同时掌握当前替代组件和迁移方向。
> 📖 **前置要求**：建议先学习 20_Maven、Gradle与Nexus私服.md、36_Dubbo与RPC服务治理.md，理解多模块构建、服务注册发现和远程调用。

---

## 子父工程（Parent and Child Modules）

> 💡 **为什么需要子父工程？**

微服务项目通常包含网关、订单、库存、用户、配置和公共模块，如果每个服务单独维护依赖版本，很快会出现 Spring Boot、Spring Cloud、日志库版本不一致的问题。子父工程用父工程统一版本和插件，用子模块承载不同服务，能减少依赖冲突和重复配置。

### 怎么用

父工程只做依赖管理和模块聚合，不写业务代码；公共模块放 DTO、工具、异常码和通用配置；每个服务模块独立启动、独立打包。Spring Cloud 项目特别依赖版本匹配，必须让 Spring Boot、Spring Cloud BOM（Bill of Materials）和第三方组件版本保持兼容。

实际搭建时先创建 `cloud-parent`，再创建 `service-order`、`service-stock`、`service-gateway`、`common-api` 等子模块。父工程用 `dependencyManagement` 管理 Spring Cloud 版本，子模块按需引入 Eureka、OpenFeign、Gateway、Config 等依赖。不要把所有依赖塞进父工程的 `dependencies`，否则所有子服务都会被迫引入无关库。

### 试一试

```xml
<!-- 示例：Spring Cloud 父工程依赖管理片段 -->
<project> <!-- Maven 项目根节点 -->
  <modelVersion>4.0.0</modelVersion> <!-- Maven 模型版本 -->
  <groupId>demo.cloud</groupId> <!-- 组织标识 -->
  <artifactId>cloud-parent</artifactId> <!-- 父工程名 -->
  <version>1.0.0</version> <!-- 当前版本 -->
  <packaging>pom</packaging> <!-- 父工程不产出 jar -->
  <modules> <!-- 子模块声明 -->
    <module>service-order</module> <!-- 订单服务 -->
    <module>service-gateway</module> <!-- 网关服务 -->
  </modules> <!-- 输出：Maven 按模块聚合构建 -->
</project> <!-- 结束配置 -->
```

预期效果：执行 `mvn package` 时，Maven 识别父子模块并按顺序构建。真实项目还需补充 Spring Boot Parent 或 BOM。

### ⚠️ 常见坑

- **坑 1：父工程直接引入业务依赖** — 所有子模块都会污染依赖树；正确做法是父工程以版本管理为主。
- **坑 2：忽略 Spring Cloud 版本矩阵** — 版本不匹配会导致启动失败；正确做法是按官方 Release Train 选择组合。
- **坑 3：公共模块膨胀** — 把业务逻辑放入 common 会形成隐藏单体；正确做法是只放稳定契约和基础工具。

---

## 服务注册和发现（Service Registration and Discovery）

> 💡 **为什么需要服务注册和发现？**

微服务实例会动态扩缩容，订单服务不能把库存服务的 IP 写死。服务注册和发现让服务启动时自动登记地址，让调用方按服务名找到可用实例，是微服务运行时通信的基础。

### 怎么用

注册发现包含注册、续约、摘除、查询和本地缓存。服务提供者启动后注册自己的服务名、实例地址、端口和元数据；注册中心通过心跳判断实例是否存活；消费者从注册中心拉取或订阅实例列表，再由负载均衡组件选择目标实例。注册中心不是业务数据库，它保存的是运行时元数据。

常见注册中心包括 Eureka、Zookeeper、Consul、Nacos 和 Kubernetes Service。Eureka 更偏 AP（可用性优先）设计，适合 Netflix 旧体系；Zookeeper 更偏 CP（一致性优先）协调；Consul 兼具服务发现、健康检查和 KV；Nacos 在国内 Java 微服务中常把注册中心和配置中心合一；Kubernetes 环境下服务发现常由 Service 和 DNS 承担。

### 试一试

```yaml
# 示例：服务名是注册发现的调用入口
spring: # Spring 根配置
  application: # 应用配置
    name: order-service # 输出：注册中心看到 order-service
server: # Web 容器配置
  port: 8081 # 当前服务监听端口
```

预期效果：服务启动后会以 `order-service` 作为应用名；接入注册中心后，其他服务可按该名称发现实例。

### ⚠️ 常见坑

- **坑 1：服务名随意改** — 改名会让所有调用方找不到服务；正确做法是把服务名当作稳定契约。
- **坑 2：把健康检查写得太浅** — 只检查进程存活，数据库已经不可用仍接流量；正确做法是区分存活检查和就绪检查。
- **坑 3：注册中心短暂不可用就全站不可用** — 消费者通常有本地缓存；正确做法是理解缓存和失效策略。

### 进阶说明

云原生部署中，注册发现可能下沉到 Kubernetes。应用级注册中心仍适合跨集群、跨语言、配置治理和控制台运维；是否保留取决于组织基础设施，而不是框架流行度。

---

## Eureka 注册中心（Netflix Eureka）

> 💡 **为什么需要 Eureka？**

Eureka 是 Spring Cloud Netflix 早期最常见的注册中心，很多 Java 微服务遗留系统仍在使用。理解 Eureka 能帮助你读懂老项目的注册、续约、自我保护和客户端负载均衡配置。

### 怎么用

Eureka 分为 Server 和 Client。Server 保存服务实例注册表；Client 启动后向 Server 注册并定期续约，同时拉取注册表缓存。Eureka 的自我保护机制会在短时间内大量心跳丢失时保留实例，避免网络分区导致服务被错误剔除。

现状与替代方案：Spring Cloud Netflix 官方项目曾说明 Ribbon、Hystrix、Zuul 等模块进入维护模式，Eureka 仍可用于维护系统，但新项目一般优先 Nacos、Consul、Kubernetes Service 或 Spring Cloud 官方更活跃的组件组合。选择 Eureka 的主要理由是已有系统稳定运行和迁移成本较高，而不是新架构首选。

### 试一试

```yaml
# 示例：Eureka Client 基础配置
spring: # Spring 配置
  application: # 应用名配置
    name: stock-service # 注册到 Eureka 的服务名
eureka: # Eureka 客户端配置
  client: # 客户端配置
    service-url: # Eureka Server 地址
      defaultZone: http://localhost:8761/eureka/ # 输出：连接本机 Eureka
```

预期效果：应用启动后尝试向 `localhost:8761` 注册 `stock-service`；如果 Eureka Server 未启动，会出现连接失败日志。

### ⚠️ 常见坑

- **坑 1：关闭自我保护后误删实例** — 网络抖动时大量实例会被剔除；正确做法是理解阈值后谨慎调整。
- **坑 2：注册名大小写混乱** — 调用方服务名不一致会找不到实例；正确做法是统一小写短横线命名。
- **坑 3：把 Eureka 当配置中心** — Eureka 不适合存业务配置；正确做法是使用 Config、Nacos 或 Apollo。

---

## Zookeeper 与 Consul 注册中心（ZooKeeper and Consul Registry）

> 💡 **为什么需要对比 Zookeeper 和 Consul？**

不是所有微服务都使用 Eureka。老分布式系统常用 Zookeeper，基础设施团队也可能提供 Consul；理解差异能避免把注册中心选型变成“框架默认值”。

### 怎么用

Zookeeper 用临时节点和 Watch 机制表达实例存活，强调分布式协调和一致性；Consul 提供服务注册、健康检查、KV 存储、多数据中心和 DNS 查询，运维体验与服务发现结合更紧。Spring Cloud 曾提供 Consul Discovery 和 Zookeeper Discovery 集成，应用可以通过服务名获取实例列表。

选型时看四点：团队是否已有集群；是否需要配置 KV；是否跨数据中心；是否部署在 Kubernetes。Zookeeper 适合已有 Dubbo/协调场景；Consul 适合希望服务发现、健康检查和 KV 一体化的基础设施；Kubernetes 内部流量可优先 Service；国内 Spring Cloud Alibaba 体系多用 Nacos。

### 试一试

```yaml
# 示例：Consul 服务发现基础配置
spring: # Spring 配置
  application: # 应用配置
    name: user-service # 注册服务名
  cloud: # Spring Cloud 配置
    consul: # Consul 配置
      host: localhost # Consul 主机
      port: 8500 # Consul 默认端口
```

预期效果：应用会尝试连接本机 Consul，并以 `user-service` 注册。需要本机已有 Consul 进程。

### ⚠️ 常见坑

- **坑 1：只看 CAP 标签选型** — 实际还要看生态、运维和健康检查能力；正确做法是用业务场景评估。
- **坑 2：跨机房共用单注册中心** — 网络延迟和分区会放大故障；正确做法是按区域部署并设计就近访问。
- **坑 3：忽略 ACL 和权限** — 注册中心暴露会导致服务元数据泄露；正确做法是启用认证和网络隔离。

---

## Ribbon 负载均衡（Netflix Ribbon）

> 💡 **为什么需要 Ribbon？**

消费者拿到多个服务实例后，需要决定这次请求发给谁。Ribbon 是早期 Spring Cloud Netflix 中的客户端负载均衡（Client-side Load Balancing）组件，负责按轮询、随机、权重等策略选择实例。

### 怎么用

早期项目常通过 `RestTemplate` 加 `@LoadBalanced` 使用 Ribbon：调用 `http://stock-service/api` 时，拦截器把服务名解析为实例地址并选择一个节点。当前状态必须明确：Ribbon 已进入维护/停用生态，新 Spring Cloud 项目应使用 Spring Cloud LoadBalancer；如果用 OpenFeign，底层也会接入 Spring Cloud LoadBalancer。

Ribbon 与服务端负载均衡不同。Nginx 或网关是在请求进入服务集群前选节点；Ribbon 是消费者进程内自己选节点。客户端负载均衡更灵活，但每个消费者都要维护服务列表和策略。

### 试一试

```java
// 示例：模拟轮询选择服务实例
import java.util.List; // 引入列表

public class LoadBalanceDemo { // 启动类
    public static void main(String[] args) { // 程序入口
        List<String> nodes = List.of("10.0.0.1", "10.0.0.2"); // 两个实例
        for (int i = 0; i < 4; i++) { // 连续选择四次
            System.out.println(nodes.get(i % nodes.size())); // 输出：轮询地址
        }
    }
}
```

预期输出依次为 `10.0.0.1`、`10.0.0.2`、`10.0.0.1`、`10.0.0.2`。

### ⚠️ 常见坑

- **坑 1：新项目继续引入 Ribbon** — 生态已迁移；正确做法是使用 Spring Cloud LoadBalancer。
- **坑 2：把负载均衡等同高可用** — 只选节点不能处理下游慢和失败；正确做法是结合超时、重试、熔断。
- **坑 3：写接口自动重试** — 可能重复扣减；正确做法是写操作幂等或禁用重试。

---

## Feign 服务调用（OpenFeign）

> 💡 **为什么需要 Feign？**

使用 `RestTemplate` 手写 URL、参数和响应解析容易重复且不安全。Feign 是声明式 HTTP 客户端，开发者通过 Java 接口描述远程 HTTP API，让框架生成调用代理。

### 怎么用

在 Spring Cloud 中更常用的是 OpenFeign。你定义一个接口，标注服务名和路径，方法上写 HTTP 动词、参数和返回值，调用方像调用本地接口一样发起 HTTP 请求。OpenFeign 适合 REST 风格微服务调用，和 Dubbo 的接口级 RPC 不同，它底层仍是 HTTP。

当前建议：新项目使用 Spring Cloud OpenFeign + Spring Cloud LoadBalancer + Micrometer Observation；不要依赖 Ribbon。接口契约要配合 OpenAPI 或接口文档管理，避免提供者路径、字段和错误码变化时消费者无感知。

### 试一试

```java
// 示例：OpenFeign 接口形态示意
interface StockClient { // 声明库存远程客户端
    String getStock(String sku); // 查询库存，真实项目加 HTTP 注解
}

class MockStockClient implements StockClient { // 本地模拟 Feign 代理
    public String getStock(String sku) { // 处理查询
        return "sku=" + sku + ", stock=20"; // 输出：库存结果
    }
}

public class FeignDemo { // 启动类
    public static void main(String[] args) { // 程序入口
        StockClient client = new MockStockClient(); // 获取客户端代理
        System.out.println(client.getStock("book")); // 输出：sku=book, stock=20
    }
}
```

预期效果：输出 `sku=book, stock=20`。真实项目中接口会使用 `@FeignClient` 和 `@GetMapping`。

### ⚠️ 常见坑

- **坑 1：GET 请求传复杂对象** — 容易编码不一致；正确做法是明确 query 参数或改用 POST。
- **坑 2：Feign 接口散落各服务** — 契约重复且难维护；正确做法是抽取稳定 client/api 模块或用 OpenAPI 生成。
- **坑 3：不配置超时** — 默认超时不一定适合业务；正确做法是按接口级别配置连接和读取超时。

---

## Hystrix 与 Resilience4j（Circuit Breaker）

> 💡 **为什么需要熔断和容错？**

一个下游服务变慢时，上游线程会被大量占住，最终拖垮整个调用链。熔断器（Circuit Breaker）通过失败率、慢调用比例和并发限制快速阻断异常下游，给系统恢复时间。

### 怎么用

Hystrix 是 Netflix 早期容错组件，提供线程隔离、信号量隔离、熔断、降级和监控。现状必须标注：Hystrix 已停止活跃开发并处于维护状态，Spring Cloud 官方推荐迁移到 Spring Cloud CircuitBreaker 抽象和 Resilience4j。Resilience4j 是轻量函数式容错库，支持熔断、限流、隔舱、重试、超时限制等能力。

使用熔断时先配置超时，再配置失败率阈值和最小请求数，最后提供降级结果。降级不是吞异常，而是给用户一个可接受的替代结果，例如“优惠券暂不可用，但主流程继续下单”。写操作的降级要特别谨慎，不要伪造成功。

### 试一试

```java
// 示例：模拟熔断后的降级返回
public class CircuitBreakerDemo { // 启动类
    static String remoteCall(boolean ok) { // 模拟远程调用
        if (!ok) { // 判断下游是否失败
            return "fallback"; // 输出：降级结果
        }
        return "success"; // 输出：正常结果
    }

    public static void main(String[] args) { // 程序入口
        System.out.println(remoteCall(false)); // 输出：fallback
        System.out.println(remoteCall(true)); // 输出：success
    }
}
```

预期效果：先输出 `fallback`，再输出 `success`，表达失败时使用降级路径。

### ⚠️ 常见坑

- **坑 1：把限流、降级、熔断混为一谈** — 限流保护自己，熔断隔离下游，降级提供替代结果；正确做法是分别设计。
- **坑 2：所有异常都降级成功** — 会掩盖真实故障；正确做法是记录指标和日志，并区分业务异常与系统异常。
- **坑 3：新项目继续上 Hystrix** — 维护状态不适合新架构；正确做法是使用 Resilience4j 或 Sentinel。

---

## Gateway 与 Zuul 微服务网关（API Gateway）

> 💡 **为什么需要微服务网关？**

客户端直接访问几十个微服务会暴露内部拓扑，也难以统一鉴权、限流、跨域和路由。微服务网关（API Gateway）作为统一入口，负责把外部请求转发到内部服务，并集中处理横切能力。

### 怎么用

Zuul 是 Netflix 早期网关组件，Zuul 1 基于阻塞 Servlet 模型，曾在 Spring Cloud Netflix 中广泛使用。现状与替代方案：Spring Cloud Gateway 是当前 Spring Cloud 官方主推网关，基于 Spring WebFlux 和 Reactor，支持路由、谓词、过滤器、限流、熔断和可观测性；新项目应优先 Gateway，旧 Zuul 项目以维护和迁移为主。

Gateway 的核心概念是 Route、Predicate 和 Filter。Route 决定转发到哪里；Predicate 决定请求是否匹配；Filter 在转发前后修改请求或响应。网关适合处理入口级能力，不适合写复杂业务逻辑。

### 试一试

```yaml
# 示例：Spring Cloud Gateway 最小路由配置
spring: # Spring 配置
  cloud: # Spring Cloud 配置
    gateway: # 网关配置
      routes: # 路由列表
        - id: order-route # 路由标识
          uri: http://localhost:8081 # 输出：转发到订单服务
          predicates: # 匹配条件
            - Path=/orders/** # 只有 /orders 开头才匹配
```

预期效果：访问网关 `/orders/1` 时，请求会被转发到 `http://localhost:8081/orders/1`。

### ⚠️ 常见坑

- **坑 1：在网关写业务编排** — 网关会变成新单体；正确做法是只放通用入口逻辑。
- **坑 2：所有内部接口都暴露到网关** — 增加攻击面；正确做法是只暴露外部需要的 API。
- **坑 3：继续用 Zuul 做新项目** — 生态已转向 Gateway；正确做法是新项目选择 Spring Cloud Gateway 或 Kubernetes Ingress/API Gateway 产品。

---

## Config 配置中心与服务总线（Spring Cloud Config and Bus）

> 💡 **为什么需要配置中心和服务总线？**

微服务数量多后，数据库地址、开关、限流阈值和第三方密钥散落在每个服务里，改一次配置要重新打包发布。配置中心集中管理配置，服务总线（Bus）负责把配置刷新事件广播给多个实例。

### 怎么用

Spring Cloud Config 通常由 Config Server 从 Git、文件系统或其他后端读取配置，客户端启动时按应用名和环境拉取配置。Spring Cloud Bus 可以结合 RabbitMQ 或 Kafka，把 `/actuator/busrefresh` 触发的刷新事件传播给所有相关服务。

当前替代方案包括 Nacos Config、Apollo、Consul KV 和 Kubernetes ConfigMap/Secret。Config 的优势是与 Spring 生态简单集成，Git 审计清晰；Nacos/Apollo 控制台和动态配置体验更强；Kubernetes 原生配置适合容器平台内部应用。

### 试一试

```yaml
# 示例：Config Client 指向配置中心
spring: # Spring 配置
  application: # 应用名
    name: order-service # 用于匹配远程配置文件
  config: # 配置导入
    import: optional:configserver:http://localhost:8888 # 输出：从配置中心拉取
```

预期效果：应用启动时尝试从 `localhost:8888` 拉取 `order-service` 配置；`optional` 表示配置中心不可用时不立即失败。

### ⚠️ 常见坑

- **坑 1：把密钥明文提交 Git** — 配置仓库泄露会造成安全事故；正确做法是使用 Secret 管理和加密。
- **坑 2：动态刷新所有配置** — 不是所有 Bean 都能安全热更新；正确做法是区分启动配置和运行时开关。
- **坑 3：没有配置审计** — 线上问题难追溯；正确做法是保留变更记录、审批和回滚方案。

---

## Sleuth + Zipkin 分布式链路追踪（Distributed Tracing）

> 💡 **为什么需要链路追踪？**

一次下单可能经过网关、订单、库存、优惠券、支付和消息队列，单看某个服务日志很难知道慢在哪里。分布式链路追踪（Distributed Tracing）通过 TraceId、SpanId 和调用耗时，把跨服务请求串成一条链路。

### 怎么用

Sleuth 是 Spring Cloud 早期的链路追踪集成，Zipkin 是链路数据收集和展示系统。Sleuth 会在日志和远程调用中传播 trace 上下文，Zipkin 接收 span 数据并展示调用树。现状必须标注：Spring Cloud Sleuth 已在 Spring Boot 3 时代迁移到 Micrometer Tracing，现代项目应使用 Micrometer Observation/Tracing，并按需要接入 Zipkin、OpenTelemetry Collector、Tempo 或 Jaeger。

链路追踪不是日志替代品。日志记录业务事件，指标记录聚合趋势，追踪记录单次请求路径。三者要用同一个 traceId 关联，才能快速定位“哪个接口慢、哪个下游失败、错误是否集中在某个实例”。

### 试一试

```text
# 示例：一条带 traceId 的日志形态
time=10:00:01                         # 日志时间
traceId=abc123                         # 输出：同一次请求共享的链路 ID
spanId=def456                          # 当前服务内的调用片段 ID
service=order-service                  # 当前服务名
message=create order success           # 业务事件
```

预期效果：在多个服务日志中搜索 `abc123`，可以看到同一次请求经过的关键节点。真实项目由 Micrometer Tracing 自动注入上下文。

### ⚠️ 常见坑

- **坑 1：只接入追踪不采样策略** — 高流量下存储成本暴涨；正确做法是配置采样率并保留错误请求。
- **坑 2：异步线程丢失 traceId** — 手动线程池可能不传播上下文；正确做法是使用框架支持的上下文传播。
- **坑 3：新项目继续引入 Sleuth** — Boot 3 生态已迁移；正确做法是使用 Micrometer Tracing 和 OpenTelemetry。

### 进阶说明

Zipkin 仍可作为追踪后端使用，但采集侧建议走 Micrometer 或 OpenTelemetry。大型云原生系统常把追踪、指标和日志统一接入可观测性平台。

---

### ✅ 你已经学会了什么

- [ ] 我能用子父工程组织 Spring Cloud 多模块项目。
- [ ] 我理解服务注册发现的注册、续约、摘除、查询和缓存流程。
- [ ] 我能说明 Eureka 的工作方式、现状和 Nacos/Consul/Kubernetes 替代方向。
- [ ] 我理解 Zookeeper、Consul、Eureka、Nacos 在服务发现上的差异。
- [ ] 我知道 Ribbon 已不适合新项目，并能说出 Spring Cloud LoadBalancer 替代方案。
- [ ] 我能用 OpenFeign 描述声明式 HTTP 服务调用。
- [ ] 我能区分 Hystrix、Resilience4j、限流、降级和熔断。
- [ ] 我知道 Zuul 的历史定位，并能用 Spring Cloud Gateway 设计入口路由。
- [ ] 我能说明 Config 和服务总线解决配置集中管理与刷新问题。
- [ ] 我知道 Sleuth + Zipkin 的链路追踪原理，并了解 Micrometer Tracing 替代方向。

### 📚 延伸阅读

- 想深入了解：搜索 “Spring Cloud official release train compatibility”
- 想深入了解：搜索 “Spring Cloud LoadBalancer official documentation”
- 想深入了解：搜索 “Micrometer Tracing Zipkin OpenTelemetry”
- 相关知识点：Dubbo 与 RPC（见 36）、Spring Cloud Alibaba（见 38）、Docker 容器化部署（见 39）
