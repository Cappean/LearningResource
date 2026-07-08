# 服务网格、Sidecar、Serverless与云原生（Service Mesh, Sidecar, Serverless and Cloud Native）

> 📌 **适用版本**：通用；Istio 1.20+、Envoy 1.28+、Kubernetes 1.27+ 的概念仍适用。
> 🎯 **学习优先级**：了解即可：这是微服务进入平台化治理后的进阶主题，先理解边界和典型能力，再决定是否深入运维细节。
> 📖 **前置要求**：建议先看 40_Kubernetes基础、工作负载与Ingress.md、50_高可用、高并发与负载均衡.md。

---

## 1. 服务网格（Service Mesh）

> 💡 **为什么需要服务网格？**

当微服务数量从十几个增长到上百个时，调用超时、重试、限流、安全认证、链路追踪如果都写在业务代码里，会让每个团队重复造轮子。服务网格（Service Mesh）把这些横切能力下沉到基础设施层，让业务服务继续专注订单、库存、支付等领域逻辑。

**怎么用**

服务网格通常分为数据面（Data Plane）和控制面（Control Plane）。数据面负责真实转发流量，常见实现是 Envoy；控制面负责下发规则，Istio 就是最常见的控制面方案之一。初学时不要把它理解成“更复杂的网关”，网关主要处理南北向流量，服务网格重点处理服务之间的东西向流量。

补充说明（来源：Istio 官方文档的概念与任务分类）：入门大纲通常会先讲流量管理、安全、可观测性三类能力，因为它们对应服务网格解决的三个核心问题：流量怎么走、谁能访问谁、问题发生在哪里。

**试一试**

```yaml
# 示例：用注释表达服务网格的两层职责
controlPlane: istiod        # 控制面负责生成治理规则
dataPlane: envoy-sidecar    # 数据面负责代理真实请求
serviceA: order-service     # 调用方服务是订单服务
serviceB: stock-service     # 被调用方服务是库存服务
policy: retry-timeout-mtls  # 策略包含重试超时和双向认证
# 预期效果：业务代码不直接实现治理逻辑，由网格代理执行策略
```

**⚠️ 常见坑**

- **坑 1：把服务网格当成所有系统的标配** — 服务数量少、团队没有平台能力时，引入网格的学习和运维成本可能高于收益；正确做法是先评估服务规模、发布频率和治理痛点。
- **坑 2：只看功能，不看故障面** — Sidecar 注入、证书轮转、控制面升级都会影响调用链；正确做法是在灰度环境验证后逐步放量。
- **坑 3：忽略应用本身的超时语义** — 网格能配置超时，但业务仍要理解哪些操作可重试；正确做法是把幂等性和重试策略一起设计。

进阶说明：网格是否落地，常用判断标准是服务调用关系复杂度、合规安全要求、平台团队成熟度和观测体系是否完善。

## 2. Istio

> 💡 **为什么需要 Istio？**

Kubernetes 只负责调度容器、暴露服务和维持副本，默认不提供细粒度的服务间治理。Istio 提供虚拟服务、目标规则、授权策略、遥测等资源，让平台团队用声明式配置管理微服务流量与安全。

**怎么用**

Istio 的学习顺序建议是：先理解自动注入 Sidecar，再学习 VirtualService 控制路由，接着学习 DestinationRule 描述目标服务子集，最后再看 PeerAuthentication、AuthorizationPolicy 和 Telemetry。不要一开始就追求全量生产配置，先在一个命名空间里打开自动注入，观察 Pod 中是否多出 `istio-proxy` 容器。

**试一试**

```yaml
apiVersion: networking.istio.io/v1beta1 # 使用 Istio 网络资源版本
kind: VirtualService                    # 声明虚拟服务路由规则
metadata:                               # 资源元数据开始
  name: order-route                     # 路由规则名称
spec:                                   # 规则主体开始
  hosts:                                # 匹配目标主机列表
  - order-service                       # 目标服务名称
  http:                                 # HTTP 路由规则开始
  - route:                              # 后端转发目标开始
    - destination:                      # 单个目标服务开始
        host: order-service             # 转发到订单服务
        subset: v1                      # 选择 v1 子集
      weight: 90                        # 90% 流量进入 v1
    - destination:                      # 第二个目标开始
        host: order-service             # 仍是订单服务
        subset: v2                      # 选择 v2 子集
      weight: 10                        # 10% 流量进入 v2
# 预期效果：订单服务可按 90/10 比例灰度发布
```

**⚠️ 常见坑**

- **坑 1：只写 VirtualService 不写 DestinationRule** — subset 没有定义时路由无法按版本生效；正确做法是用 DestinationRule 绑定标签选择器。
- **坑 2：忽略命名空间注入状态** — 没有 Sidecar 的 Pod 不受大部分网格规则控制；正确做法是检查 namespace label 和 Pod 容器列表。
- **坑 3：把 Istio 配置当业务配置频繁修改** — 网格规则错误会影响全链路；正确做法是通过 GitOps、评审和灰度发布管理配置。

进阶说明：Istio 正在逐步支持 Ambient Mesh 等非 Sidecar 形态，但入门阶段仍应先掌握 Sidecar 模式，因为它是最常见的生产部署方式。

## 3. 流量管理（Traffic Management）

> 💡 **为什么需要流量管理？**

微服务发布新版本时，直接把全部请求切到新版本很容易放大缺陷。流量管理让团队用灰度、金丝雀、超时、重试、熔断、故障注入等方式控制请求路径，减少发布和依赖故障带来的影响。

**怎么用**

最常见的起点是按权重发布，然后是按请求头或用户分组路由。对外部调用要设置超时，对短暂网络抖动可以重试，对长期异常要熔断。流量治理要和业务语义配合：查询类接口通常更适合重试，扣款、下单、库存扣减必须先保证幂等。

**试一试**

```yaml
apiVersion: networking.istio.io/v1beta1 # 使用 Istio 网络配置版本
kind: VirtualService                    # 声明虚拟服务
metadata:                               # 元数据开始
  name: payment-timeout                 # 规则名称
spec:                                   # 规则主体开始
  hosts:                                # 匹配服务列表
  - payment-service                     # 支付服务
  http:                                 # HTTP 规则开始
  - timeout: 2s                         # 单次请求最多等待 2 秒
    retries:                            # 重试策略开始
      attempts: 2                       # 最多重试 2 次
      perTryTimeout: 1s                 # 每次重试最多 1 秒
    route:                              # 路由目标开始
    - destination:                      # 目标服务开始
        host: payment-service           # 转发到支付服务
# 预期效果：支付服务慢响应会被快速失败，避免调用方线程堆积
```

**⚠️ 常见坑**

- **坑 1：无脑重试写接口** — 写请求重复执行会产生重复扣款或重复发货；正确做法是配合幂等键、事务状态和去重表。
- **坑 2：超时层层放大** — 调用方、网关、服务网格、SDK 都有超时配置时可能互相冲突；正确做法是从入口到下游逐层递减。
- **坑 3：灰度只看流量比例** — 10% 流量可能集中到高价值用户；正确做法是结合用户标签、地域和监控指标判断。

进阶说明：流量管理与网关、负载均衡、服务注册发现有重叠。网关偏入口控制，负载均衡偏连接和请求分发，服务网格偏服务间治理。

## 4. 安全性（Security）

> 💡 **为什么需要服务网格安全？**

在传统内网模型里，服务之间常默认互信，一旦某个服务被攻破，攻击者可能横向访问更多服务。服务网格安全把身份、双向 TLS（Mutual TLS, mTLS）和授权策略放到服务间调用层，限制“谁可以访问谁”。

**怎么用**

Istio 中常见安全资源包括 PeerAuthentication 和 AuthorizationPolicy。前者控制服务间是否要求 mTLS，后者控制主体、路径、方法和命名空间等访问条件。安全策略要从宽到严逐步收敛，先开启观测，确认调用关系，再逐步启用严格模式。

**试一试**

```yaml
apiVersion: security.istio.io/v1beta1 # 使用 Istio 安全资源版本
kind: AuthorizationPolicy             # 声明授权策略
metadata:                             # 元数据开始
  name: allow-order-to-stock          # 策略名称
spec:                                 # 策略主体开始
  selector:                           # 选择被保护工作负载
    matchLabels:                      # 标签匹配开始
      app: stock                      # 保护库存服务
  action: ALLOW                       # 允许匹配请求
  rules:                              # 访问规则开始
  - from:                             # 来源条件开始
    - source:                         # 来源主体开始
        principals:                   # 调用方身份列表
        - cluster.local/ns/shop/sa/order-sa # 只允许订单服务账号
# 预期效果：只有订单服务账号可访问库存服务
```

**⚠️ 常见坑**

- **坑 1：一次性启用严格 mTLS** — 老服务、外部服务和未注入 Sidecar 的服务可能立刻不可用；正确做法是分命名空间灰度。
- **坑 2：只做传输加密，不做授权** — 加密只能防窃听，不能限制越权访问；正确做法是同时配置身份和授权策略。
- **坑 3：忽略证书生命周期** — 证书轮转异常会表现为随机调用失败；正确做法是监控控制面、代理证书和错误码。

进阶说明：服务网格安全不是替代应用安全，登录鉴权、业务权限、输入校验仍必须在应用层完成。

## 5. 可观测性（Observability）

> 💡 **为什么需要可观测性？**

服务拆分后，一个用户请求可能经过网关、订单、库存、支付、消息队列和缓存。可观测性（Observability）用指标、日志和链路追踪把请求路径还原出来，让团队能定位延迟、错误和容量瓶颈。

**怎么用**

在服务网格中，Envoy 代理天然知道请求来源、目标、状态码、延迟和重试次数，因此可以自动产生大量遥测数据。入门时先看 RED 指标：Rate 请求量、Errors 错误数、Duration 延迟；再结合分布式追踪定位慢在哪个服务边界。

**试一试**

```promql
sum(rate(istio_requests_total[5m])) by (destination_service) # 查看各服务请求速率
sum(rate(istio_requests_total{response_code=~"5.."}[5m])) by (destination_service) # 查看 5xx 错误
histogram_quantile(0.95, sum(rate(istio_request_duration_milliseconds_bucket[5m])) by (le,destination_service)) # 查看 P95 延迟
# 预期效果：发现哪个服务请求量高、错误多、延迟高
```

**⚠️ 常见坑**

- **坑 1：只看平均延迟** — 平均值会掩盖长尾请求；正确做法是看 P90、P95、P99。
- **坑 2：指标标签无限增长** — 把用户 ID、订单 ID 放进标签会压垮监控系统；正确做法是只使用低基数标签。
- **坑 3：链路追踪采样过低** — 问题请求可能没被采到；正确做法是在故障期临时提高采样，并关注成本。

进阶说明：服务网格提供的是服务边界的观测，业务内部耗时仍需要应用埋点、日志上下文和业务指标配合。

## 6. Envoy

> 💡 **为什么需要 Envoy？**

Envoy 是高性能代理（Proxy），常作为服务网格数据面。它负责真正接收、转发、重试、限流和统计请求，因此理解 Envoy 能帮助你判断“配置已经下发但请求为什么仍不符合预期”。

**怎么用**

在 Istio 中，业务 Pod 通常会多一个 `istio-proxy` 容器，它运行的就是 Envoy。请求会经过 iptables 或等价机制重定向到 Envoy，再由 Envoy 根据控制面下发的 xDS 配置转发。排查时可以查看 listener、route、cluster、endpoint 四类配置。

**试一试**

```bash
kubectl get pod order-0 -o jsonpath='{.spec.containers[*].name}' # 查看 Pod 内容器名
istioctl proxy-config route order-0.default                      # 查看 Envoy 路由
istioctl proxy-config cluster order-0.default                    # 查看 Envoy 集群
# 预期效果：能看到业务容器旁边的 istio-proxy 以及代理收到的路由配置
```

**⚠️ 常见坑**

- **坑 1：只看 Kubernetes Service** — Service 正常不代表 Envoy 路由正常；正确做法是同时看 Istio 配置和 Envoy 实际配置。
- **坑 2：把 Envoy 当黑盒** — 不理解 listener、route、cluster、endpoint 会很难排查；正确做法是按请求进入到离开的顺序检查。
- **坑 3：忽略代理资源消耗** — Sidecar 也需要 CPU 和内存；正确做法是为代理设置资源请求和限制。

进阶说明：Envoy 不只用于 Istio，也常用于 API 网关、边缘代理和自研服务治理平台。

## 7. Sidecar

> 💡 **为什么需要 Sidecar？**

Sidecar 是一种部署模式，把辅助能力放在业务容器旁边，例如代理、日志采集、配置刷新。这样业务服务不用改代码就能获得治理能力，但每个 Pod 也会多一个运行组件。

**怎么用**

在 Kubernetes 中，Sidecar 与业务容器共享网络命名空间，所以它能拦截本 Pod 的进出流量。服务网格最典型的做法是给每个工作负载注入 Envoy Sidecar。适合放进 Sidecar 的能力通常是通用、独立、可复用的基础设施能力，不适合放入强业务逻辑。

**试一试**

```yaml
apiVersion: v1                  # 使用 Pod 资源版本
kind: Pod                       # 声明一个 Pod
metadata:                       # 元数据开始
  name: sidecar-demo            # Pod 名称
spec:                           # Pod 规格开始
  containers:                   # 容器列表开始
  - name: app                   # 业务容器名称
    image: nginx:1.25           # 业务容器镜像
  - name: log-agent             # Sidecar 容器名称
    image: busybox:1.36         # 辅助容器镜像
    command: ["sh","-c","tail -f /dev/null"] # 保持辅助容器运行
# 预期效果：一个 Pod 内同时运行业务容器和辅助容器
```

**⚠️ 常见坑**

- **坑 1：把所有能力都塞进 Sidecar** — Sidecar 过多会增加资源占用和升级复杂度；正确做法是只放通用基础能力。
- **坑 2：忽略启动和退出顺序** — 辅助容器未就绪可能影响业务启动；正确做法是配置探针和启动依赖。
- **坑 3：不计算成本** — 每个 Pod 多一个代理，在大规模集群中成本明显；正确做法是容量规划时把 Sidecar 资源算进去。

进阶说明：Sidecar、DaemonSet 和库 SDK 都能承载基础能力。Sidecar 隔离好但成本高，SDK 性能直接但侵入代码，DaemonSet 适合节点级能力。

## 8. Serverless

> 💡 **为什么需要 Serverless？**

有些业务只在事件发生时运行，例如图片压缩、订单超时检查、报表触发。Serverless 让开发者少关心服务器和容量规划，按事件触发函数或服务，并按实际使用量计费。

**怎么用**

Serverless 常见形态包括函数即服务（Function as a Service, FaaS）和后端即服务（Backend as a Service, BaaS）。Java 业务使用 Serverless 时要关注冷启动、运行时限制、连接复用和可观测性。适合事件驱动、峰谷明显、任务短小的场景，不适合长连接、强状态、低延迟稳定要求极高的核心链路。

**试一试**

```java
public class OrderEventFunction { // 声明订单事件函数
    public String handle(String event) { // 处理传入事件
        String id = event.trim(); // 简化提取订单编号
        return "checked:" + id; // 返回处理结果
    } // 结束处理方法
    public static void main(String[] args) { // 本地测试入口
        var fn = new OrderEventFunction(); // 创建函数对象
        System.out.println(fn.handle("1001")); // 输出：checked:1001
    } // 结束主方法
} // 结束类
```

**⚠️ 常见坑**

- **坑 1：忽略冷启动** — Java 函数首次启动可能较慢；正确做法是控制依赖体积、预热或选择容器化 Serverless。
- **坑 2：把数据库连接每次都新建** — 函数频繁创建连接会压垮数据库；正确做法是在运行实例内复用客户端。
- **坑 3：把长任务塞进函数** — 超过平台时间限制会失败；正确做法是拆分任务或改用容器服务。

进阶说明：Serverless 与 Kubernetes 并不对立，Knative 等方案把事件驱动和按需伸缩带到 Kubernetes 生态。

## 9. 云原生（Cloud Native）

> 💡 **为什么需要云原生？**

云原生不是“把应用部署到云服务器”，而是围绕弹性、自动化、可观测、容错和快速交付设计系统。对于 Java 后端，云原生意味着应用要适配容器、配置外置、健康检查、水平扩缩容和不可变发布。

**怎么用**

学习云原生可以按四层理解：应用层要无状态和可配置，运行层用容器和编排，治理层用网关、服务网格、配置中心和可观测性，交付层用 CI/CD 和 GitOps。选择时不要追求技术名词齐全，而要先解决部署一致性、故障恢复和发布效率。

**试一试**

```yaml
apiVersion: apps/v1                 # 使用 Deployment 资源版本
kind: Deployment                    # 声明部署资源
metadata:                           # 元数据开始
  name: cloud-native-app            # 应用名称
spec:                               # 部署规格开始
  replicas: 2                       # 启动两个副本
  selector:                         # 选择器开始
    matchLabels:                    # 标签匹配开始
      app: cloud-native-app         # 匹配应用标签
  template:                         # Pod 模板开始
    metadata:                       # Pod 元数据开始
      labels:                       # 标签开始
        app: cloud-native-app       # 设置应用标签
    spec:                           # Pod 规格开始
      containers:                   # 容器列表开始
      - name: app                   # 容器名称
        image: demo/app:1.0.0       # 不可变镜像版本
        readinessProbe:             # 就绪探针开始
          httpGet:                  # HTTP 检查开始
            path: /actuator/health  # 健康检查路径
            port: 8080              # 应用端口
# 预期效果：应用用副本、镜像版本和健康检查表达云原生运行方式
```

**⚠️ 常见坑**

- **坑 1：容器化后仍依赖本地磁盘状态** — Pod 重建会丢数据；正确做法是状态外置到数据库、对象存储或持久卷。
- **坑 2：只做部署自动化，不做回滚设计** — 发布失败时恢复慢；正确做法是镜像不可变、配置可追溯、发布可回滚。
- **坑 3：把云原生等同于 Kubernetes** — Kubernetes 是重要基础，但云原生还包含交付、观测、安全和组织协作。

进阶说明：路线中“云原生：Quasar Framework”更像前端框架名称，和 CNCF 语境下的 Cloud Native 不是同一个概念；本文件保留云原生主线，并在延伸阅读中提示差异。

## 10. 控制面与数据面（补充说明）

> 💡 **为什么需要控制面与数据面？**

很多初学者看到 Istio、Envoy、Sidecar 会混在一起，不知道故障应该查配置还是查代理。控制面（Control Plane）和数据面（Data Plane）的划分能把“规则如何生成”和“请求如何转发”分清楚。

**怎么用**

控制面负责读取 Kubernetes、Istio 自定义资源和服务发现信息，生成代理可理解的配置；数据面负责在请求路径上执行这些配置。排查时先问两件事：控制面是否生成了正确规则，数据面是否收到了并执行。前者看 Istio 配置、控制面日志和分析工具，后者看 Envoy 配置、代理日志和请求指标。

**试一试**

```text
input: VirtualService             # 用户提交路由规则
control-plane: translate-to-xds   # 控制面转换成 xDS 配置
data-plane: envoy-apply-route     # 数据面应用路由规则
request: service-a-to-service-b   # 请求经过代理转发
observe: metrics-and-traces       # 观测执行结果
# 预期效果：能按生成规则和执行规则两层排查问题
```

**⚠️ 常见坑**

- **坑 1：配置写对就认为一定生效** — 代理可能没收到新配置；正确做法是检查控制面推送和 Envoy 实际配置。
- **坑 2：请求失败只查业务日志** — 失败可能发生在代理层；正确做法是同时看应用日志、代理日志和指标。
- **坑 3：控制面升级无灰度** — 升级会影响配置下发；正确做法是先在小命名空间验证。

进阶说明：Kubernetes 也有类似划分，API Server、Controller 属于控制逻辑，kube-proxy、CNI 和容器运行时更接近执行路径。

## 11. 网关、Ingress 与服务网格边界（补充说明）

> 💡 **为什么需要区分网关、Ingress 与服务网格？**

入口流量、服务间流量和边缘安全常被混在一个方案里，导致网关规则、Ingress 规则和 Mesh 规则重复甚至冲突。清楚边界后，才能避免把所有治理都压到一个组件。

**怎么用**

Ingress 主要把集群外 HTTP 流量路由到集群内服务，API 网关（API Gateway）通常承担认证、限流、协议转换和开放 API 管理，服务网格主要处理服务间调用治理。小系统可以只用网关和 Ingress；服务数量多、东西向流量复杂时再考虑服务网格。

**试一试**

```text
internet -> api-gateway           # 外部用户先进入 API 网关
api-gateway -> ingress            # 网关转入集群入口
ingress -> order-service          # Ingress 路由到订单服务
order-service -> mesh-proxy       # 服务间调用进入网格代理
mesh-proxy -> stock-service       # 网格治理订单到库存请求
# 预期效果：入口治理和服务间治理职责分开
```

**⚠️ 常见坑**

- **坑 1：入口限流和网格限流重复** — 用户请求可能被两处拒绝，难以解释；正确做法是定义限流归属。
- **坑 2：把内部服务直接暴露到入口** — 安全面扩大；正确做法是入口只暴露明确 API。
- **坑 3：认为 Ingress 就是完整网关** — Ingress 标准能力有限；正确做法是按认证、审计、插件能力选择 API 网关。

进阶说明：Kubernetes Gateway API 正在提供更标准的入口路由模型，但它仍不等于完整服务网格。

## 12. Serverless 与容器平台选型（补充说明）

> 💡 **为什么需要比较 Serverless 与容器？**

很多任务既可以部署成 Kubernetes 服务，也可以做成函数。选错形态会带来成本、延迟和运维复杂度问题。

**怎么用**

短时、事件驱动、峰谷明显、状态外置的任务适合 Serverless；持续运行、低延迟稳定、长连接、复杂依赖和可控运行环境要求高的服务适合容器平台。Java 应用还要考虑冷启动，轻量函数、GraalVM Native Image 或预热机制能缓解，但会带来构建和兼容成本。

**试一试**

```text
task: image-resize                # 图片压缩任务
duration: short                   # 执行时间短
trigger: object-created           # 对象上传触发
state: external-storage           # 状态放在外部存储
choice: serverless                # 预期选型：Serverless
# 预期效果：事件型短任务无需长期占用容器副本
```

**⚠️ 常见坑**

- **坑 1：核心低延迟接口函数化** — 冷启动会影响尾延迟；正确做法是对核心链路谨慎评估。
- **坑 2：函数里保存本地状态** — 实例可能随时销毁；正确做法是把状态放外部存储。
- **坑 3：忽略本地调试和观测** — 函数问题定位可能更分散；正确做法是统一日志、追踪和错误报告。

进阶说明：容器和 Serverless 可以混合使用，例如主交易链路用容器，图片处理、通知和报表触发用 Serverless。

## 13. 服务网格落地评估（补充说明）

> 💡 **为什么需要落地评估？**

服务网格能力很强，但会引入代理成本、配置复杂度和平台运维责任。没有评估就上线，容易让团队把业务故障和基础设施故障叠加在一起。

**怎么用**

评估时至少看五项：服务数量和调用复杂度、统一安全要求、发布治理需求、可观测体系成熟度、平台团队能力。如果只是几个服务，普通网关、SDK 和负载均衡已经足够；如果跨团队服务多、需要 mTLS、灰度和统一追踪，网格更有价值。

**试一试**

```text
services: 120                     # 服务数量较多
teams: 12                         # 多团队协作
need-mtls: true                   # 有服务间加密需求
need-canary: true                 # 有统一灰度需求
platform-team: ready              # 平台团队具备维护能力
decision: evaluate-service-mesh   # 预期效果：进入服务网格试点评估
```

**⚠️ 常见坑**

- **坑 1：没有平台 owner** — 网格问题没人负责；正确做法是明确平台团队和升级流程。
- **坑 2：先全量再治理** — 影响面过大；正确做法是命名空间或业务线试点。
- **坑 3：不度量收益** — 引入后只剩复杂度；正确做法是度量发布成功率、故障定位时间和安全覆盖率。

进阶说明：落地服务网格要有退出策略。如果试点收益不明显，应保留回退到网关、SDK 或基础 Kubernetes 能力的路径。

## 14. Ambient Mesh 与 eBPF 方向（补充说明）

> 💡 **为什么需要了解 Ambient Mesh 与 eBPF？**

传统 Sidecar 模式清晰但成本明显，每个 Pod 都要注入代理，升级和资源消耗都会放大。Ambient Mesh 与 eBPF（extended Berkeley Packet Filter）方向试图减少 Sidecar 侵入，让服务网格更轻量，因此是理解云原生治理演进的重要补充。

**怎么用**

Ambient Mesh 的核心思路是把一部分 L4 安全和转发能力下沉到节点级组件，再把需要 L7 治理的流量交给 waypoint 代理。eBPF 则常用于内核层观测、网络转发和安全策略执行。初学不需要深入内核实现，但要知道它们解决的是 Sidecar 模式的成本、注入和升级问题。选型时要看生态成熟度、团队排障能力和现有平台兼容性。

**试一试**

```text
sidecar-mode: per-pod-proxy       # 每个 Pod 一个代理
ambient-mode: node-plus-waypoint  # 节点组件加按需 L7 代理
ebpf-mode: kernel-hook            # 在内核钩子处观测或转发
tradeoff: maturity-vs-cost        # 在成熟度和成本间权衡
decision: start-with-sidecar      # 入门和稳态生产通常先从 Sidecar 学起
# 预期效果：理解服务网格不只有 Sidecar 一种演进形态
```

**⚠️ 常见坑**

- **坑 1：看到新形态就立即替换** — 新模式生态和排障经验可能不足；正确做法是先在非核心环境验证。
- **坑 2：认为 eBPF 能替代所有 L7 治理** — HTTP 路由、Header 规则等仍需要 L7 代理；正确做法是区分 L4 和 L7 能力。
- **坑 3：忽略团队可维护性** — 内核级问题排查门槛更高；正确做法是把运维能力纳入选型。

进阶说明：Sidecar、Ambient 和 eBPF 不是简单新旧关系，而是治理能力、性能成本和可操作性的不同组合。

## 15. 云原生成本与资源治理（补充说明）

> 💡 **为什么需要资源治理？**

云原生系统强调弹性，但弹性不等于无限资源。Sidecar、日志采集、指标采集、自动扩缩容、Serverless 调用次数都会产生真实成本，如果没有资源治理，平台会变得昂贵且不可预测。

**怎么用**

资源治理先从请求和限制开始：为业务容器、Sidecar、网关和批处理任务设置 CPU、内存请求与上限。再观察利用率、P95 延迟、重启次数和自动扩缩容行为。对于 Serverless，要关注调用次数、运行时长、外部依赖连接和冷启动成本。对于服务网格，要额外评估代理资源、遥测采样率和指标标签数量。

**试一试**

```yaml
resources:                         # 容器资源配置开始
  requests:                        # 调度所需资源
    cpu: "200m"                    # 请求 0.2 核 CPU
    memory: "256Mi"                # 请求 256Mi 内存
  limits:                          # 运行资源上限
    cpu: "1000m"                   # 最多使用 1 核 CPU
    memory: "512Mi"                # 最多使用 512Mi 内存
# 预期效果：Pod 调度和运行成本有明确边界
```

**⚠️ 常见坑**

- **坑 1：只给业务容器算资源** — Sidecar 和采集器也消耗资源；正确做法是按 Pod 总成本评估。
- **坑 2：指标标签过多** — 观测系统成本会快速上升；正确做法是限制高基数标签。
- **坑 3：自动扩容无上限** — 故障流量可能带来成本雪崩；正确做法是设置最大副本和降级策略。

进阶说明：资源治理不是单纯省钱，它还能避免 noisy neighbor、OOM、CPU throttling 等稳定性问题。

## 16. xDS 配置下发模型（补充说明）

> 💡 **为什么需要 xDS 配置下发模型？**

服务网格里很多问题不是业务代码导致的，而是代理没有拿到正确配置、拿到旧配置或配置互相覆盖。xDS（Discovery Service）是 Envoy 获取监听器、路由、集群和端点等动态配置的核心模型，理解它能把“规则写了为什么不生效”拆成可验证步骤。

**怎么用**

初学可以把一次请求经过的 Envoy 配置分成四层：监听器（Listener）决定代理在哪个端口接收请求，路由（Route）决定 HTTP 请求匹配到哪条规则，集群（Cluster）表示后端服务池，端点（Endpoint）表示真实实例地址。Istio 控制面根据 Kubernetes Service、Endpoint、VirtualService、DestinationRule 等资源生成这些配置，再通过 xDS 推送给 Envoy。排查时不要只看 YAML，要确认 Envoy 实际看到的 listener、route、cluster、endpoint 是否和预期一致。

**试一试**

```text
listener: inbound-8080            # Envoy 在 8080 接收流量
route: match-host-order           # 按主机名匹配订单路由
cluster: outbound-stock-v1        # 路由指向库存 v1 集群
endpoint: 10.1.2.3:8080           # 集群内真实实例地址
check: proxy-config-all           # 用代理配置命令核对四层
# 预期效果：把一次服务调用拆成可检查的四类代理配置
```

**⚠️ 常见坑**

- **坑 1：只看控制面资源，不看代理实际配置** — 控制面生成失败或推送延迟时，代理仍按旧规则转发；正确做法是用代理配置命令核对。
- **坑 2：路由和端点混查** — 路由正确但端点为空会导致请求失败；正确做法是按 listener、route、cluster、endpoint 顺序定位。
- **坑 3：忽略配置冲突** — 多个 VirtualService 匹配同一主机会互相影响；正确做法是约束资源归属并用分析工具检查冲突。

进阶说明：xDS 是 Envoy 生态的通用动态配置协议，不只用于 Istio，也可用于自研控制面和网关平台。

## 17. 零信任服务通信（补充说明）

> 💡 **为什么需要零信任服务通信？**

传统内网常默认“进了机房就是可信的”，但容器、云环境和多团队协作让内部边界变得模糊。零信任（Zero Trust）要求每次访问都验证身份、权限和上下文，服务网格的身份、mTLS 和授权策略正好能承载服务间零信任的一部分。

**怎么用**

落地时先为每个工作负载绑定清晰的服务账号，让调用身份可识别；再启用 mTLS，保证传输加密和双向身份校验；最后用授权策略限制来源、目标、方法和路径。不要把“开启加密”等同于零信任，零信任还要求最小权限、持续观测和策略审计。对于管理接口、支付接口、用户隐私接口，应优先收敛访问来源。

**试一试**

```text
identity: order-service-account   # 调用方身份是订单服务账号
encrypt: mtls-strict              # 服务间通信使用严格 mTLS
authorize: allow-order-to-stock   # 只允许订单访问库存
observe: denied-request-metric    # 观测被拒绝请求指标
audit: policy-change-record       # 记录策略变更审计
# 预期效果：服务间访问从默认信任变成显式授权
```

**⚠️ 常见坑**

- **坑 1：统一使用 default 服务账号** — 身份无法区分；正确做法是每类工作负载使用独立服务账号。
- **坑 2：只配置 ALLOW 不清理旧路径** — 旧服务仍可能绕过；正确做法是配合默认拒绝和灰度收敛。
- **坑 3：策略没有审计** — 误放开权限难以及时发现；正确做法是把授权策略纳入代码评审和变更记录。

进阶说明：服务网格零信任只覆盖服务间通信，用户登录、业务权限、数据权限仍需要应用层安全体系。

## 18. 渐进式交付（补充说明）

> 💡 **为什么需要渐进式交付？**

云原生系统发布频率高，单次发布如果直接全量切换，缺陷会迅速影响所有用户。渐进式交付（Progressive Delivery）通过金丝雀、蓝绿、A/B、自动回滚等方式逐步扩大影响面，让发布变成可观测、可暂停、可回退的过程。

**怎么用**

服务网格常用权重路由承接金丝雀发布，先把 1% 或内部用户流量导入新版本，观察错误率、延迟、业务指标和日志，再逐步扩大到 10%、50%、100%。如果指标恶化，立即把权重切回旧版本。渐进式交付要和 CI/CD、监控告警、变更审批配合，不能只靠人工盯图。

**试一试**

```text
version-old: order-v1             # 老版本承接大部分流量
version-new: order-v2             # 新版本先小流量验证
step-1: weight-1-percent          # 第一步导入 1% 流量
metric: error-rate-p95-business   # 观察错误率延迟和业务指标
rollback: weight-new-zero         # 指标异常时新版本权重归零
# 预期效果：新版本风险被限制在小流量范围内
```

**⚠️ 常见坑**

- **坑 1：只按技术指标放量** — 错误率正常但下单转化下降也可能是故障；正确做法是加入业务指标。
- **坑 2：没有自动停止条件** — 人工发现太慢；正确做法是设置错误率、延迟和核心业务阈值。
- **坑 3：数据库变更不可回退** — 流量回滚也无法恢复；正确做法是发布前设计兼容迁移和回滚脚本。

进阶说明：渐进式交付不是服务网格专属能力，网关、发布平台和特性开关也能实现；服务网格的优势是服务间流量控制更细。

## ✅ 你已经学会了什么

- [ ] 我能解释服务网格为何把治理能力从业务代码中剥离出来。
- [ ] 我知道 Istio 的控制面、数据面和常见资源职责。
- [ ] 我能用流量管理表达灰度、超时和重试。
- [ ] 我理解 mTLS、身份和授权策略在服务间安全中的作用。
- [ ] 我能用指标、日志、追踪理解服务网格可观测性。
- [ ] 我知道 Envoy 在 Istio 数据面中的位置。
- [ ] 我能区分 Sidecar、SDK 和 DaemonSet 的适用边界。
- [ ] 我理解 Serverless 的事件驱动优势和冷启动限制。
- [ ] 我能用容器、编排、健康检查和不可变发布解释云原生。
- [ ] 我能区分控制面生成规则和数据面执行规则。
- [ ] 我能说明 API 网关、Ingress 和服务网格的职责边界。
- [ ] 我能按任务特征在 Serverless 和容器平台之间做初步选型。
- [ ] 我能用服务数量、安全要求、平台能力评估服务网格是否值得落地。
- [ ] 我能说明 Ambient Mesh 和 eBPF 方向试图解决的成本与侵入问题。
- [ ] 我知道云原生系统要把 Sidecar、遥测、Serverless 和副本资源纳入成本治理。
- [ ] 我能用 xDS 的 listener、route、cluster、endpoint 拆解代理配置问题。
- [ ] 我理解零信任服务通信需要身份、mTLS、授权和审计共同配合。
- [ ] 我能用渐进式交付降低云原生发布风险。

## 📚 延伸阅读

- 想深入了解：搜索 "Istio traffic management official tasks"
- 想深入了解：搜索 "Envoy xDS listener route cluster endpoint"
- 想深入了解：搜索 "CNCF cloud native definition"
- 相关知识点：Kubernetes、Ingress、CI/CD、分布式链路追踪
