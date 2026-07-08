# Kubernetes 基础、工作负载与 Ingress（Kubernetes Basics, Workloads and Ingress）

> 📌 **适用版本**：Kubernetes 1.29+ 通用概念；PodSecurityPolicy 已移除，Mesos/Mesosphere 作为历史技术了解。
> 🎯 **学习优先级**：必学：Kubernetes 是容器编排事实标准，掌握对象、Pod、Deployment、Service、Ingress 和 kubectl 才能部署 Java 微服务。
> 📖 **前置要求**：建议先学习 39_Docker容器化与镜像构建.md，理解镜像、容器、端口、环境变量、卷和多容器部署。

---

## Kubernetes 架构（Kubernetes Architecture）

> 💡 **为什么需要 Kubernetes 架构？**

Docker 能在单机运行容器，但生产环境需要多台机器、自动调度、失败自愈、滚动发布、服务发现和配置管理。Kubernetes（常简称 K8S）提供容器编排（Container Orchestration）能力，让你声明“期望状态”，由集群持续把实际状态修正到目标状态。

### 怎么用

Kubernetes 集群分为控制平面（Control Plane）和工作节点（Worker Node）。控制平面负责接收 API、保存状态、调度 Pod、驱动控制器；工作节点负责真正运行容器。用户通常不直接操作容器，而是提交 YAML 对象给 API Server，由控制器和 kubelet 执行。

理解 Kubernetes 的关键是声明式模型。你写下“我要 3 个 nginx 副本”，Kubernetes 会创建并维持 3 个 Pod；某个节点故障或 Pod 崩溃时，控制器会重新调度。它不是简单命令执行器，而是持续对账系统。

补充说明（来源：Kubernetes 官方文档与标准入门大纲）：入门 Kubernetes 除架构图外，还必须理解对象、控制器、标签选择器、命名空间、Service、Ingress、ConfigMap、Secret、存储卷和安全上下文。缺少这些概念会导致只能套模板，无法排查问题。

### 试一试

```yaml
# 示例：声明一个 Namespace 作为学习空间
apiVersion: v1 # 使用核心 API 版本
kind: Namespace # 对象类型是命名空间
metadata: # 元数据
  name: java-demo # 输出：创建名为 java-demo 的空间
```

预期效果：保存为 `ns.yaml` 后执行 `kubectl apply -f ns.yaml`，集群会创建 `java-demo` 命名空间。

### ⚠️ 常见坑

- **坑 1：把 Kubernetes 当 Docker 命令集合** — K8S 操作的是对象和期望状态；正确做法是用声明式 YAML 管理。
- **坑 2：不了解控制平面和节点职责** — 排障时不知道看哪里；正确做法是区分 API、调度、控制器和 kubelet。
- **坑 3：所有资源放 default 命名空间** — 权限和清理混乱；正确做法是按环境或业务划分 namespace。

### 进阶说明

生产集群通常由云厂商托管或平台团队维护。应用开发者不一定要搭建控制平面，但必须理解对象模型、资源限制、发布和排障。

---

## Kubernetes 组件（Components）

> 💡 **为什么需要理解组件？**

当 Pod 一直 Pending、Service 无法访问或节点 NotReady 时，只会执行 `kubectl get pods` 不够。理解 API Server、etcd、Scheduler、Controller Manager、kubelet、kube-proxy 和容器运行时，才能定位问题发生在哪一层。

### 怎么用

API Server 是集群入口，所有对象读写都经过它；etcd 保存集群状态；Scheduler 负责把未调度 Pod 分配到节点；Controller Manager 运行各种控制器，例如 Deployment 控制器；kubelet 在每个节点上管理 Pod 生命周期；kube-proxy 维护 Service 网络转发；容器运行时（Container Runtime）实际拉镜像并启动容器。

排障时按链路看：YAML 是否被 API Server 接收；对象是否写入 etcd；调度器是否找到合适节点；kubelet 是否能拉镜像和挂载卷；运行时是否启动容器；Service 和 Ingress 是否转发到正确端点。

### 试一试

```powershell
kubectl get nodes # 查看工作节点状态，输出 Ready 或 NotReady
kubectl get pods -A # 查看所有命名空间的 Pod
kubectl get componentstatuses # 旧命令：部分新集群可能不可用
```

预期效果：前两条能看到节点和 Pod 状态；第三条在新版本可能不推荐或不可用，应以托管平台监控和组件 Pod 状态为准。

### ⚠️ 常见坑

- **坑 1：etcd 当普通数据库使用** — 直接写 etcd 风险极高；正确做法是通过 API Server 操作对象。
- **坑 2：忽略节点 kubelet 日志** — Pod 启动失败常在节点侧；正确做法是结合 `describe pod` 和节点日志。
- **坑 3：把 kube-proxy 当网关** — 它负责集群 Service 转发，不是外部入口；正确做法是用 Ingress 或 LoadBalancer 暴露服务。

### 进阶说明

不同发行版组件部署方式不同。kubeadm 集群可能把控制平面组件跑成静态 Pod，托管 Kubernetes 会隐藏控制平面细节，但对象模型保持一致。

---

## Kubernetes 对象（Kubernetes Objects）

> 💡 **为什么需要 Kubernetes 对象？**

Kubernetes 不是直接运行“某个容器”，而是通过对象描述期望状态。对象（Object）让应用部署、服务暴露、配置、密钥、存储和权限都有统一 API，便于版本管理和自动化。

### 怎么用

每个对象通常包含 `apiVersion`、`kind`、`metadata`、`spec` 和 `status`。`spec` 是用户声明的期望状态，`status` 是系统观察到的实际状态。常见对象包括 Pod、Deployment、ReplicaSet、Service、Ingress、ConfigMap、Secret、PersistentVolumeClaim、Job、CronJob 和 Namespace。

标签（Label）和选择器（Selector）是对象之间关联的核心。Deployment 通过 selector 找到它管理的 Pod；Service 通过 selector 找到后端 Pod；运维也用 label 按应用、版本、环境筛选资源。没有稳定标签，Kubernetes 对象之间就难以协作。

### 试一试

```yaml
# 示例：ConfigMap 保存非敏感配置
apiVersion: v1 # 核心 API
kind: ConfigMap # 对象类型
metadata: # 元数据
  name: app-config # 配置名
data: # 配置内容
  profile: dev # 输出：profile 配置为 dev
  logLevel: info # 输出：日志级别为 info
```

预期效果：执行 `kubectl apply -f config.yaml` 后，集群中出现 `app-config`，Pod 可以通过环境变量或挂载文件读取。

### ⚠️ 常见坑

- **坑 1：把 status 写进 YAML 管理** — status 由系统维护；正确做法是只管理 spec 和 metadata。
- **坑 2：标签随意命名** — Service 选不到 Pod；正确做法是统一 `app`、`component`、`version` 等标签。
- **坑 3：Secret 当绝对安全存储** — 默认只是 Base64 编码；正确做法是启用加密、RBAC 和外部密钥系统。

### 进阶说明

自定义资源（Custom Resource Definition，CRD）允许扩展 Kubernetes API。Operator 通常用 CRD 表达数据库、中间件或复杂应用的期望状态。

---

## Pod 与 Pod 生命周期（Pod and Pod Lifecycle）

> 💡 **为什么需要 Pod？**

Kubernetes 中最小调度单位不是容器，而是 Pod。Pod 封装一个或多个紧密协作的容器，它们共享网络命名空间、IP、端口空间和部分卷，适合表达“必须部署在一起”的运行单元。

### 怎么用

一个普通 Java 服务 Pod 通常只有一个应用容器；如果需要日志代理、服务网格代理或初始化脚本，可能加入 sidecar 或 init container。Pod 生命周期包含 Pending、Running、Succeeded、Failed、Unknown 等阶段；容器内部还有 Waiting、Running、Terminated 状态。探针（Probe）决定 Kubernetes 如何判断容器是否存活和是否可接流量。

生命周期里最重要的是启动、就绪和终止。startupProbe 保护慢启动应用；livenessProbe 判断是否需要重启；readinessProbe 判断是否加入 Service 后端；preStop 和 terminationGracePeriodSeconds 给应用优雅下线时间。Java 服务要处理 SIGTERM，停止接新请求并完成正在处理的请求。

### 试一试

```yaml
# 示例：带就绪探针的 Pod
apiVersion: v1 # 核心 API
kind: Pod # 对象类型
metadata: # 元数据
  name: nginx-pod # Pod 名称
  labels: # 标签
    app: nginx # 输出：Service 可按该标签选择
spec: # 期望状态
  containers: # 容器列表
    - name: nginx # 容器名
      image: nginx:alpine # 使用 Nginx 镜像
      ports: # 容器端口
        - containerPort: 80 # 容器监听 80
      readinessProbe: # 就绪探针
        httpGet: # HTTP 检查
          path: / # 检查根路径
          port: 80 # 检查 80 端口
```

预期效果：Pod 启动后，只有探针访问 `/` 成功时才会被认为 Ready，并可接收 Service 流量。

### ⚠️ 常见坑

- **坑 1：直接管理裸 Pod** — Pod 崩溃后不会自动维持副本；正确做法是用 Deployment 管理无状态服务。
- **坑 2：livenessProbe 配太激进** — 慢启动应用被反复杀死；正确做法是加 startupProbe 或延长初始延迟。
- **坑 3：优雅停机缺失** — 滚动发布时请求被中断；正确做法是处理 SIGTERM、readiness 先摘流量、再退出。

### 进阶说明

Pod 内多个容器适合日志采集、代理和辅助进程，不适合把数据库、缓存、业务应用全部塞进一个 Pod。不同生命周期的组件应拆成不同工作负载。

---

## Pod 安全策略与替代方案（Pod Security Policy and Alternatives）

> 💡 **为什么需要 Pod 安全？**

容器如果以 root 用户运行、挂载宿主机路径或开启特权模式，攻击者突破应用后可能进一步影响节点。Pod 安全策略要限制容器权限、文件系统、Linux capabilities 和宿主机访问范围。

### 怎么用

PodSecurityPolicy（PSP）曾是 Kubernetes 中限制 Pod 安全上下文的内置对象。现状必须标注：PSP 在 Kubernetes 1.21 被弃用，并在 1.25 移除。当前替代方案是 Pod Security Admission（PSA）与 Pod Security Standards（Privileged、Baseline、Restricted），或使用 Kyverno、OPA Gatekeeper 等策略引擎做更细控制。

对应用开发者来说，最基本做法是在 Pod 或容器上设置 `securityContext`：不要以 root 运行，禁用特权模式，只读根文件系统，丢弃不必要 capability，限制宿主机网络和路径挂载。平台团队则通过 namespace 标签启用 PSA 级别。

### 试一试

```yaml
# 示例：为容器设置安全上下文
apiVersion: v1 # 核心 API
kind: Pod # 对象类型
metadata: # 元数据
  name: secure-demo # Pod 名称
spec: # 期望状态
  containers: # 容器列表
    - name: app # 容器名
      image: nginx:alpine # 使用 Nginx 镜像
      securityContext: # 安全上下文
        runAsNonRoot: true # 输出：要求非 root 用户运行
        allowPrivilegeEscalation: false # 禁止提权
        readOnlyRootFilesystem: true # 根文件系统只读
```

预期效果：如果镜像无法以非 root 用户运行，Pod 可能启动失败；这能暴露镜像权限问题。

### ⚠️ 常见坑

- **坑 1：继续学习 PSP 当新方案** — PSP 已移除；正确做法是学习 PSA、PSS、Kyverno 或 Gatekeeper。
- **坑 2：所有容器用 root 运行** — 漏洞影响扩大；正确做法是构建支持非 root 的镜像。
- **坑 3：为了省事开 privileged** — 等同给容器很高节点权限；正确做法是只在明确场景最小授权。

### 进阶说明

安全是多层组合：镜像扫描、非 root、只读文件系统、NetworkPolicy、RBAC、Secret 加密、Admission 策略和运行时监控缺一不可。

---

## 部署应用与工作负载（Deploy Applications and Workloads）

> 💡 **为什么需要工作负载对象？**

裸 Pod 无法保证副本数、滚动更新和失败重建。工作负载（Workload）对象让 Kubernetes 按期望状态管理 Pod，常见包括 Deployment、StatefulSet、DaemonSet、Job 和 CronJob。

### 怎么用

无状态 Java Web 服务优先用 Deployment。Deployment 管理 ReplicaSet，ReplicaSet 维持指定数量的 Pod。更新镜像时，Deployment 会创建新 ReplicaSet 并逐步替换旧 Pod，实现滚动发布。StatefulSet 适合有稳定网络标识和存储的服务；DaemonSet 适合每个节点一个代理；Job/CronJob 适合一次性或定时任务。

部署 Java 应用时要同时配置镜像、端口、环境变量、资源 requests/limits、探针、滚动更新策略和 Secret/ConfigMap。没有 requests，调度器无法合理安排资源；没有 limits，异常进程可能抢占节点。

### 试一试

```yaml
# 示例：最小 Deployment
apiVersion: apps/v1 # 使用 apps API
kind: Deployment # 工作负载类型
metadata: # 元数据
  name: web # Deployment 名称
spec: # 期望状态
  replicas: 2 # 输出：维持两个副本
  selector: # 选择器
    matchLabels: # 匹配标签
      app: web # 管理 app=web 的 Pod
  template: # Pod 模板
    metadata: # Pod 元数据
      labels: # Pod 标签
        app: web # 供 selector 和 Service 使用
    spec: # Pod 规格
      containers: # 容器列表
        - name: web # 容器名
          image: nginx:alpine # 容器镜像
          ports: # 端口
            - containerPort: 80 # 暴露容器 80
```

预期效果：执行后 Kubernetes 会创建并维持 2 个 `app=web` 的 Pod。

### ⚠️ 常见坑

- **坑 1：selector 和 template label 不一致** — Deployment 无法管理 Pod；正确做法是创建前仔细匹配。
- **坑 2：不设置 requests/limits** — 调度和资源隔离失真；正确做法是按压测结果设置。
- **坑 3：数据库也直接用 Deployment** — 缺少稳定身份和存储语义；正确做法是评估 StatefulSet 或托管数据库。

### 进阶说明

滚动发布要结合 readinessProbe。新 Pod 未就绪前不应接流量，旧 Pod 下线前要完成已有请求，这样用户才不会感知发布过程。

---

## Service 与 Ingress（Service and Ingress）

> 💡 **为什么需要 Service 和 Ingress？**

Pod IP 会随重建变化，客户端不能直接依赖 Pod 地址。Service 提供稳定的集群内访问入口，Ingress 提供基于域名和路径的 HTTP/HTTPS 外部入口。

### 怎么用

Service 通过 selector 找到后端 Pod，常见类型包括 ClusterIP、NodePort、LoadBalancer 和 ExternalName。ClusterIP 用于集群内部访问；NodePort 在每个节点开端口；LoadBalancer 依赖云厂商创建外部负载均衡；ExternalName 映射外部 DNS。

Ingress 不是内置网关进程，而是一类规则对象；真正处理流量的是 Ingress Controller，例如 NGINX Ingress Controller、Traefik、HAProxy、云厂商 ALB Controller。Ingress 规则通常按 Host 和 Path 把请求转发到 Service。

### 试一试

```yaml
# 示例：Service 暴露 Deployment 后端
apiVersion: v1 # 核心 API
kind: Service # 对象类型
metadata: # 元数据
  name: web-svc # Service 名称
spec: # 期望状态
  type: ClusterIP # 集群内部访问
  selector: # 后端选择器
    app: web # 输出：选择 app=web 的 Pod
  ports: # 端口列表
    - port: 80 # Service 端口
      targetPort: 80 # Pod 容器端口
---
apiVersion: networking.k8s.io/v1 # Ingress API
kind: Ingress # 对象类型
metadata: # 元数据
  name: web-ingress # Ingress 名称
spec: # 规则
  rules: # 路由规则
    - host: demo.local # 访问域名
      http: # HTTP 路由
        paths: # 路径列表
          - path: / # 匹配根路径
            pathType: Prefix # 前缀匹配
            backend: # 后端服务
              service: # 指向 Service
                name: web-svc # 输出：转发到 web-svc
                port: # 后端端口
                  number: 80 # 使用 80 端口
```

预期效果：Service 提供集群内稳定访问；安装 Ingress Controller 并配置域名解析后，`demo.local` 可转发到后端服务。

### ⚠️ 常见坑

- **坑 1：创建 Ingress 但没安装 Controller** — 规则没人执行；正确做法是先部署 Ingress Controller。
- **坑 2：Service selector 选不到 Pod** — Endpoints 为空；正确做法是检查 label 和 selector。
- **坑 3：把 Ingress 当四层 TCP 网关** — 标准 Ingress 主要处理 HTTP/HTTPS；正确做法是用 LoadBalancer、Gateway API 或控制器扩展。

### 进阶说明

Gateway API 是 Kubernetes 新一代流量入口 API，表达能力比 Ingress 更强。新平台建设可以关注 Gateway API，但入门仍应先掌握 Service 和 Ingress。

---

## kubectl 命令行（kubectl CLI）

> 💡 **为什么需要 kubectl？**

kubectl 是 Kubernetes 的主要命令行工具，用于提交 YAML、查看对象、读取日志、进入容器、端口转发和排查事件。不会 kubectl，就很难独立完成部署和故障定位。

### 怎么用

常用命令分为六类：`apply` 创建或更新对象；`get` 查看列表；`describe` 查看详情和事件；`logs` 查看日志；`exec` 进入容器执行命令；`delete` 删除对象。`-n` 指定命名空间，`-o yaml/json/wide` 控制输出格式。

推荐使用声明式 `kubectl apply -f` 管理资源，而不是长期使用 `kubectl run` 手工创建。排障顺序通常是：`get pod` 看状态，`describe pod` 看事件，`logs` 看应用日志，`get svc/endpoints` 看服务后端，必要时 `exec` 或临时调试容器检查网络。

### 试一试

```powershell
kubectl apply -f deployment.yaml # 创建或更新 YAML 中的对象
kubectl get pods -n java-demo -o wide # 查看 Pod 及节点信息
kubectl describe pod nginx-pod -n java-demo # 查看事件和详细状态
kubectl logs nginx-pod -n java-demo # 查看容器日志
```

预期效果：能看到对象创建结果、Pod IP、所在节点、事件和日志。若 namespace 或对象不存在，会返回 NotFound。

### ⚠️ 常见坑

- **坑 1：忘记命名空间** — 查不到对象或误操作 default；正确做法是显式加 `-n` 或设置当前上下文。
- **坑 2：直接 delete 生产资源** — 控制器可能重建，也可能造成中断；正确做法是理解 ownerReferences 和发布流程。
- **坑 3：只看 logs 不看 events** — 镜像拉取、调度失败常在 events；正确做法是结合 describe。

### 进阶说明

kubectl 插件、krew、stern、kubectx、kubens 能提升效率，但初学阶段先掌握原生命令。生产集群操作应纳入 RBAC、审计和变更流程。

---

## 集群管理（Cluster Management）

> 💡 **为什么需要集群管理？**

部署应用只是 Kubernetes 的一部分，集群还要管理节点、版本、证书、网络、存储、权限、监控和备份。不了解集群管理，应用问题和平台问题会混在一起，排障边界不清。

### 怎么用

集群管理包括节点管理、升级、网络插件（CNI）、存储插件（CSI）、权限控制（RBAC）、命名空间配额、监控告警、日志采集、备份恢复和安全策略。开发者至少要知道自己的应用运行在哪些节点、申请了多少资源、有什么权限、依赖什么存储和入口。

新手可用 kind、minikube、Docker Desktop Kubernetes 或云厂商托管集群学习。生产环境优先托管 Kubernetes 或由平台团队用 kubeadm、Rancher、Kubespray 等工具维护。etcd 备份、证书过期、版本升级和 CNI 故障属于高风险操作，不能在不了解后果时随意执行。

### 试一试

```powershell
kubectl config get-contexts # 查看可用集群上下文
kubectl config current-context # 输出：当前正在操作的集群
kubectl top nodes # 查看节点资源，需要 metrics-server
kubectl get resourcequota -A # 查看命名空间资源配额
```

预期效果：前两条显示当前连接的集群；后两条依赖集群组件，若未安装 metrics-server 或未配置配额，可能无数据。

### ⚠️ 常见坑

- **坑 1：操作前不看 current-context** — 可能误操作生产；正确做法是每次危险操作前确认上下文。
- **坑 2：无资源配额共享集群** — 某个应用可能吃光资源；正确做法是 namespace 配 ResourceQuota 和 LimitRange。
- **坑 3：忽略版本升级策略** — API 废弃会导致 YAML 失效；正确做法是读 release notes 并提前迁移。

### 进阶说明

集群管理成熟后会引入 GitOps、策略即代码、镜像准入、服务网格和统一可观测平台。应用开发者不必一次掌握全部，但要知道这些能力解决什么问题。

---

## Apache Mesos 与 Mesosphere（Apache Mesos and Mesosphere）

> 💡 **为什么需要了解 Mesos 和 Mesosphere？**

早期大规模集群资源管理领域，Apache Mesos 和 Mesosphere DC/OS 曾与 Kubernetes、YARN 等方案共同出现。学习路线保留它们，有助于理解容器编排历史和遗留平台，但不应把它们当作新项目首选。

### 怎么用

Apache Mesos 是数据中心资源管理内核，能把多台机器的 CPU、内存等资源抽象成资源池，由 Marathon 等框架运行长服务。Mesosphere 是围绕 Mesos 商业化的平台公司，DC/OS 曾提供基于 Mesos 的数据中心操作系统体验。

现状必须标注：Apache Mesos 已进入 Apache Attic（退役项目）范围，意味着项目不再由 Apache 正常孵化和维护；Mesosphere 品牌后来演进为 D2iQ，行业主流容器编排已明显转向 Kubernetes。当前实际开发中，新项目应优先 Kubernetes、云厂商容器服务或特定大数据平台；Mesos/Mesosphere 主要用于识别和维护历史系统。

### 试一试

```text
# 示例：历史平台识别关键词
Mesos Master              # 旧集群控制节点
Mesos Agent               # 旧集群工作节点
Marathon                  # 旧长服务编排框架
DC/OS                     # Mesosphere 平台关键词
Replacement: Kubernetes   # 输出：新项目优先 Kubernetes
```

预期效果：在旧文档或服务器命名中看到这些词时，应识别为 Mesos/Mesosphere 体系，并评估迁移或维护风险。

### ⚠️ 常见坑

- **坑 1：按旧教程搭建 Mesos 新平台** — 生态和维护都不适合作为新项目默认选择；正确做法是优先 Kubernetes。
- **坑 2：把 Mesos 和 Kubernetes 对象混用** — 二者调度模型和 API 完全不同；正确做法是按平台分别学习。
- **坑 3：迁移时只搬容器镜像** — 网络、存储、配置和发布策略都要改；正确做法是逐项映射到 Kubernetes 对象。

### 进阶说明

Mesos 的历史价值在于理解“统一资源池”和“多框架调度”思想。对于 Java 后端学习路线，了解即可，深入精力应投入 Kubernetes、云原生安全和可观测性。

---

### ✅ 你已经学会了什么

- [ ] 我能解释 Kubernetes 控制平面、工作节点和声明式期望状态。
- [ ] 我知道 API Server、etcd、Scheduler、Controller Manager、kubelet、kube-proxy 和容器运行时的职责。
- [ ] 我能说明 Kubernetes 对象的 apiVersion、kind、metadata、spec、status 结构。
- [ ] 我理解标签和选择器如何连接 Deployment、Pod 和 Service。
- [ ] 我能解释 Pod、容器、init container、sidecar 和 Pod 生命周期。
- [ ] 我能为 Pod 配置 startupProbe、livenessProbe、readinessProbe 和优雅终止思路。
- [ ] 我知道 PodSecurityPolicy 已移除，并能说出 PSA、PSS、Kyverno、Gatekeeper 等替代方向。
- [ ] 我能用 Deployment 部署无状态应用，并理解 ReplicaSet 和滚动更新。
- [ ] 我能区分 Service 的 ClusterIP、NodePort、LoadBalancer 和 Ingress 的职责。
- [ ] 我能使用 kubectl apply/get/describe/logs/exec/delete 进行基本操作和排障。
- [ ] 我理解集群管理涉及节点、网络、存储、RBAC、配额、监控、备份和升级。
- [ ] 我知道 Mesos/Mesosphere 的历史定位、退役现状和 Kubernetes 替代方向。

### 📚 延伸阅读

- 想深入了解：搜索 “Kubernetes official concepts overview”
- 想深入了解：搜索 “Kubernetes Pod lifecycle probes official”
- 想深入了解：搜索 “Kubernetes Ingress Gateway API official”
- 想深入了解：搜索 “Kubernetes Pod Security Admission Standards”
- 相关知识点：Docker 容器化与镜像构建（见 39）、微服务网关与链路治理（见 37）
