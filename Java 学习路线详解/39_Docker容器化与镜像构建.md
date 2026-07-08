# Docker 容器化与镜像构建（Docker Containerization and Image Build）

> 📌 **适用版本**：Docker Engine 24+、Docker Compose v2、BuildKit；Docker Machine 和 Docker Swarm 作为历史与维护知识了解。
> 🎯 **学习优先级**：必学：Docker 是 Java 应用部署、Kubernetes 学习和 CI/CD 镜像交付的前置能力，必须掌握镜像、容器、网络、卷和构建。
> 📖 **前置要求**：建议先学习 23_Linux系统管理、Shell与VIM.md，理解进程、端口、文件权限、环境变量和基本命令行操作。

---

## 容器概念（Container）

> 💡 **为什么需要容器？**

同一个 Spring Boot 应用在开发机能跑，上测试服务器却因为 JDK、时区、字体、环境变量或系统库不同而失败。容器（Container）把应用进程和它需要的运行环境打包到隔离空间里，让交付物从“代码包”升级为“可运行环境”。

### 怎么用

容器不是轻量虚拟机。虚拟机包含完整 Guest OS，容器共享宿主机内核，通过命名空间（Namespace）隔离进程、网络、挂载点，通过控制组（cgroups）限制 CPU、内存和 IO。Docker 负责镜像构建、容器运行、网络、卷、日志和镜像仓库交互。

学习 Docker 的第一条主线是“镜像是模板，容器是实例”。镜像不可变，描述文件系统和启动命令；容器从镜像创建，可以启动、停止、删除。第二条主线是“容器内只跑一个主要前台进程”，日志写标准输出，配置从环境变量或挂载文件进入，这样才能被编排系统接管。

补充说明（来源：Docker 官方文档和标准容器入门大纲）：入门 Docker 还需要理解镜像分层、容器网络、数据卷、镜像仓库和构建缓存。缺少这些知识会导致只能运行 demo，无法排查真实部署问题。

### 试一试

```powershell
docker run --rm hello-world # 拉取并运行官方测试镜像，结束后自动删除容器
```

预期效果：Docker 输出欢迎信息，说明客户端可以连接 Docker Engine，并成功创建了测试容器。

### ⚠️ 常见坑

- **坑 1：把容器当虚拟机登录维护** — 手动进容器改文件会在重建后丢失；正确做法是修改镜像、配置或挂载卷。
- **坑 2：一个容器跑多个无关进程** — 进程生命周期和日志难管理；正确做法是一个容器一个主要职责。
- **坑 3：忽略宿主机内核差异** — Linux 容器依赖 Linux 内核；正确做法是在 Windows/macOS 上理解 Docker Desktop 的虚拟化层。

### 进阶说明

容器镜像解决交付一致性，不自动解决高可用、自动扩缩容和服务发现。后续 Kubernetes 会在容器之上提供工作负载、Service、Ingress 和集群调度。

---

## 镜像（Image）

> 💡 **为什么需要镜像？**

如果只把 jar 包交给运维，还要额外说明 JDK 版本、启动命令、工作目录、字体包和系统依赖，部署过程容易出错。镜像（Image）把运行应用所需的文件系统、元数据和默认命令固化下来，成为可重复分发的制品。

### 怎么用

镜像由多层只读层组成，每条 Dockerfile 指令通常会生成一层。容器启动时在镜像之上添加一层可写层，进程写入的临时文件默认留在这一层。镜像通过仓库（Registry）分发，例如 Docker Hub、Harbor、阿里云镜像仓库或 GitLab Container Registry。

Java 应用镜像应优先使用小而明确的基础镜像，例如 Eclipse Temurin JRE、Amazon Corretto 或公司统一基础镜像。镜像标签要可追溯，避免生产只用 `latest`。常见标签可以包含应用版本、Git commit、构建时间或基础镜像版本。

### 试一试

```powershell
docker image ls # 查看本机镜像列表
docker pull eclipse-temurin:21-jre # 拉取 Java 21 JRE 基础镜像
docker image inspect eclipse-temurin:21-jre # 查看镜像元数据和层信息
```

预期效果：本机出现 `eclipse-temurin:21-jre` 镜像，`inspect` 输出镜像 ID、架构、环境变量和层信息。

### ⚠️ 常见坑

- **坑 1：生产使用 latest** — 镜像内容会随时间变化，回滚困难；正确做法是使用不可变版本标签。
- **坑 2：镜像里包含密钥** — 镜像一旦推送就很难彻底删除泄露信息；正确做法是运行时注入 Secret。
- **坑 3：基础镜像过大** — 拉取慢、漏洞面大；正确做法是使用 JRE、distroless 或公司安全基线镜像。

### 进阶说明

镜像安全扫描是生产必备动作。常见工具包括 Trivy、Grype、Docker Scout 和仓库内置扫描。扫描发现漏洞后要判断是否可利用，而不是机械升级所有依赖。

---

## 部署服务（Run and Deploy Service）

> 💡 **为什么需要掌握部署服务？**

会构建镜像不等于会运行服务。真实 Java 服务需要端口映射、环境变量、日志、数据卷、健康检查和资源限制，否则容器启动了也可能无法访问、无法排查或抢占宿主机资源。

### 怎么用

最小运行命令是 `docker run IMAGE`，部署 Web 服务通常还要加 `-p` 映射端口、`-e` 注入环境变量、`-v` 挂载数据、`--name` 命名容器和 `--restart` 设置重启策略。容器日志默认写到标准输出，可以用 `docker logs` 查看。

Java 服务部署时要注意 JVM 容器感知。现代 JDK 能识别 cgroup 限制，但仍建议设置合理的最大堆、直接内存和 GC 日志。不要让 JVM 默认吃满容器内存，否则容器可能被 OOMKilled。

### 试一试

```powershell
docker run --name web-demo -d -p 8080:80 nginx:alpine # 后台运行 Nginx 并映射端口
docker ps --filter name=web-demo # 查看名为 web-demo 的运行容器
docker logs web-demo # 查看容器标准输出日志
docker rm -f web-demo # 强制删除演示容器
```

预期效果：访问 `http://localhost:8080` 可以看到 Nginx 默认页面；最后一行会删除容器。

### ⚠️ 常见坑

- **坑 1：端口映射方向写反** — `8080:80` 表示宿主机 8080 到容器 80；正确做法是记住左宿主、右容器。
- **坑 2：容器内写本地文件保存业务数据** — 删除容器数据丢失；正确做法是使用卷或外部存储。
- **坑 3：不限制资源** — 单个容器可能吃光宿主机资源；正确做法是设置 CPU、内存和 JVM 参数。

### 进阶说明

生产部署不建议长期手写 `docker run`。单机多容器用 Compose，集群编排用 Kubernetes，CI/CD 负责构建、扫描、推送和发布。

---

## Dockerfile（Dockerfile）

> 💡 **为什么需要 Dockerfile？**

手工进入容器安装 JDK、复制 jar、写启动脚本不可重复，也无法审计。Dockerfile 是镜像构建说明书，用文本声明基础镜像、复制文件、安装依赖、暴露端口和启动命令。

### 怎么用

常见指令包括 `FROM` 选择基础镜像，`WORKDIR` 设置工作目录，`COPY` 复制文件，`RUN` 构建期执行命令，`ENV` 设置环境变量，`EXPOSE` 声明端口，`ENTRYPOINT` 或 `CMD` 定义启动命令。Java jar 镜像通常只需要 JRE、工作目录、jar 文件和启动命令。

要区分构建期和运行期。`RUN` 在构建镜像时执行，结果写入镜像层；`CMD`/`ENTRYPOINT` 在容器启动时执行。不要把运行期配置写死在 Dockerfile 里，数据库地址、密码、profile 应由环境变量或配置中心提供。

### 试一试

```dockerfile
FROM eclipse-temurin:21-jre # 使用 Java 21 JRE 基础镜像
WORKDIR /app # 设置容器内工作目录
COPY target/app.jar /app/app.jar # 复制构建好的 jar
EXPOSE 8080 # 声明应用监听端口
ENTRYPOINT ["java","-jar","/app/app.jar"] # 输出：容器启动时运行 jar
```

预期效果：执行 `docker build -t demo-app:1.0 .` 后会生成 `demo-app:1.0` 镜像；运行镜像会执行 jar。需要当前目录存在 `target/app.jar`。

### ⚠️ 常见坑

- **坑 1：COPY 了整个项目目录** — 镜像包含源码、target 缓存和敏感文件；正确做法是使用 `.dockerignore`。
- **坑 2：把密码写进 ENV** — 镜像历史可见；正确做法是运行时注入 Secret。
- **坑 3：ENTRYPOINT 写成 shell 字符串** — 信号处理可能不正确；正确做法是优先 JSON 数组形式。

### 进阶说明

`.dockerignore` 与 `.gitignore` 类似，但作用于构建上下文。常排除 `.git`、`target` 中无关文件、日志、临时文件和本地配置，减少上传上下文和泄露风险。

---

## Docker Compose（Docker Compose）

> 💡 **为什么需要 Docker Compose？**

一个 Java 应用通常依赖 MySQL、Redis、Nacos、消息队列等多个容器，手写多条 `docker run` 命令容易漏网络、卷和环境变量。Docker Compose 用一个 YAML 文件描述多容器应用，适合本地开发、测试环境和简单单机部署。

### 怎么用

Compose 文件的核心是 `services`、`networks` 和 `volumes`。每个 service 描述一个容器，包括镜像、端口、环境变量、依赖和健康检查；network 让服务之间用服务名互相访问；volume 保存持久化数据。Compose v2 使用 `docker compose` 命令，而不是旧的独立 `docker-compose`。

Compose 不是完整集群编排器。它适合单机开发和小规模环境，不负责跨主机调度、自动扩缩容和声明式滚动发布。上生产集群时，应迁移到 Kubernetes 或云厂商容器平台。

### 试一试

```yaml
# 示例：一个应用加 Redis 的 Compose 文件
services: # 服务列表
  app: # Java 应用服务
    image: demo-app:1.0 # 使用本地应用镜像
    ports: # 端口映射
      - "8080:8080" # 输出：宿主机 8080 访问应用
    environment: # 环境变量
      REDIS_HOST: redis # 应用通过服务名访问 Redis
  redis: # Redis 服务
    image: redis:7-alpine # 使用轻量 Redis 镜像
```

预期效果：保存为 `compose.yaml` 后执行 `docker compose up -d`，会启动 `app` 和 `redis` 两个服务；`app` 可通过主机名 `redis` 访问 Redis。

### ⚠️ 常见坑

- **坑 1：把 depends_on 当健康检查** — 它只保证启动顺序，不保证服务可用；正确做法是加 healthcheck 或应用重试。
- **坑 2：容器之间用 localhost 互访** — localhost 指容器自己；正确做法是用 Compose 服务名。
- **坑 3：把生产编排全压给 Compose** — 缺少集群调度和自愈；正确做法是生产使用 Kubernetes 等平台。

### 进阶说明

Compose 支持 profiles、override 文件和环境变量替换，适合区分本地、测试和 CI 场景。团队应提交模板和默认开发配置，但不要提交个人密钥。

---

## Docker Machine（Docker Machine）

> 💡 **为什么需要了解 Docker Machine？**

旧教程会要求使用 Docker Machine 创建虚拟机并安装 Docker，尤其是在早期 Windows/macOS 环境或云主机管理场景。了解它能帮助你识别历史资料，但不应把它当作当前首选安装方式。

### 怎么用

Docker Machine 的作用是创建和管理安装了 Docker Engine 的远程主机，并配置本地 Docker 客户端连接过去。现状必须标注：Docker Machine 已经停止活跃维护，Docker 官方文档也把现代桌面开发引导到 Docker Desktop，云端主机通常用云镜像、脚本、Terraform、Ansible 或托管 Kubernetes 节点管理。

所以学习策略是“看得懂，不新用”。如果老项目文档里出现 `docker-machine create`、`docker-machine env`，你需要知道它是在创建 Docker Host；新环境安装 Docker 应按 Docker Engine 或 Docker Desktop 官方文档进行。

### 试一试

```text
# 示例：Docker Machine 旧命令识别，不建议新项目执行
docker-machine create dev-host       # 旧方式：创建 Docker 主机
docker-machine env dev-host          # 旧方式：输出连接环境变量
docker context ls                    # 当前方式：查看 Docker 上下文
```

预期效果：前两行用于识别旧资料；当前更应学习 `docker context`、Docker Desktop 或云平台节点管理。

### ⚠️ 常见坑

- **坑 1：跟旧教程强行安装 Docker Machine** — 可能遇到驱动、证书和系统兼容问题；正确做法是用当前官方安装方式。
- **坑 2：不知道客户端连到哪台 Docker 主机** — 误删远程容器；正确做法是查看 `docker context ls`。
- **坑 3：把 Machine 当编排工具** — 它只管理主机，不编排应用；正确做法是用 Compose 或 Kubernetes。

### 进阶说明

Docker Machine 保留在本文是为了覆盖原路线。实际开发中，Docker Desktop、Docker Engine、云服务器初始化脚本和 Kubernetes 节点池已经替代它的大部分场景。

---

## Docker Swarm（Docker Swarm Mode）

> 💡 **为什么需要了解 Docker Swarm？**

Docker Swarm 是 Docker 原生集群编排能力，曾用于多主机部署服务、滚动更新和副本管理。虽然现在新项目更多选择 Kubernetes，但很多旧资料和小型环境仍可能出现 Swarm。

### 怎么用

Swarm 模式包含 manager 和 worker 节点，使用 service 描述期望副本数，用 overlay network 实现跨主机容器网络。它比手写多台机器的 `docker run` 更规范，支持副本、滚动更新、服务发现和负载均衡。

现状与替代方案：Docker Swarm 仍在 Docker Engine 中存在，但行业主流容器编排已经转向 Kubernetes，生态、云服务和社区教程也以 Kubernetes 为中心。新项目如果需要集群编排、弹性伸缩、Ingress、声明式部署和生态插件，优先 Kubernetes；Swarm 可作为简单集群或遗留系统维护知识。

### 试一试

```powershell
docker swarm init # 初始化单节点 Swarm，输出 manager 加入信息
docker service create --name web --replicas 2 -p 8080:80 nginx:alpine # 创建两副本服务
docker service ls # 查看 Swarm 服务列表
docker swarm leave --force # 退出单节点 Swarm 演示环境
```

预期效果：本机初始化为 Swarm manager，创建名为 `web` 的两副本服务，最后退出 Swarm。执行前需确认没有现有 Swarm 集群。

### ⚠️ 常见坑

- **坑 1：在已有生产 Swarm 上执行 leave** — 会影响集群；正确做法是只在演示环境运行。
- **坑 2：认为 Swarm 等同 Kubernetes** — 二者生态和对象模型差异很大；正确做法是新集群优先评估 Kubernetes。
- **坑 3：忽略 overlay 网络前提** — 多主机网络需要端口和防火墙配置；正确做法是按官方端口要求配置节点通信。

### 进阶说明

Swarm 的学习价值在于理解编排器的基本概念：期望状态、副本、滚动更新、服务发现和跨主机网络。掌握这些概念后迁移 Kubernetes 会更容易。

---

## 多阶段构建（Multi-stage Build）

> 💡 **为什么需要多阶段构建？**

如果在最终镜像里安装 Maven、源码、测试缓存和编译工具，镜像会很大且漏洞面增加。多阶段构建（Multi-stage Build）把“编译环境”和“运行环境”拆开，最终镜像只保留运行所需文件。

### 怎么用

多阶段 Dockerfile 使用多个 `FROM`。第一阶段用 Maven 或 Gradle 镜像构建 jar；第二阶段用 JRE 镜像复制 jar 并运行。这样构建工具、源码和本地仓库不会进入最终镜像。BuildKit 还支持缓存 Maven 依赖，加速 CI 构建。

Java 项目还可以结合 Spring Boot 分层 jar。把依赖层、快照依赖层、资源层和应用类层分开，代码小改时只重建最后几层，镜像推送和拉取更快。

### 试一试

```dockerfile
FROM maven:3.9-eclipse-temurin-21 AS build # 第一阶段：使用 Maven 编译
WORKDIR /src # 设置源码目录
COPY pom.xml . # 复制 Maven 配置
COPY src ./src # 复制源码
RUN mvn -q -DskipTests package # 输出：生成 target/*.jar

FROM eclipse-temurin:21-jre # 第二阶段：只保留 JRE
WORKDIR /app # 设置运行目录
COPY --from=build /src/target/*.jar /app/app.jar # 复制构建产物
ENTRYPOINT ["java","-jar","/app/app.jar"] # 输出：启动应用
```

预期效果：执行 `docker build -t demo-app:multi .` 后，最终镜像只包含 JRE 和 jar，不包含 Maven 与源码。

### ⚠️ 常见坑

- **坑 1：第二阶段仍复制整个源码目录** — 多阶段优势消失；正确做法是只复制构建产物。
- **坑 2：每次都重新下载依赖** — CI 构建很慢；正确做法是利用 BuildKit 缓存或先复制 pom 再复制 src。
- **坑 3：跳过测试后直接生产发布** — 镜像能构建不代表功能正确；正确做法是在 CI 前置阶段运行测试。

### 进阶说明

多阶段构建适合 Go、Node、Java、前端静态资源等几乎所有需要编译的应用。Java 镜像还可以配合 jlink、distroless 和非 root 用户进一步缩小体积和降低权限。

---

### ✅ 你已经学会了什么

- [ ] 我理解容器和虚拟机的区别，知道容器共享宿主机内核。
- [ ] 我能说明镜像、容器、仓库、标签和镜像分层的关系。
- [ ] 我能用 `docker run` 部署简单服务并理解端口映射方向。
- [ ] 我能编写 Java 应用的最小 Dockerfile。
- [ ] 我知道 `.dockerignore`、环境变量、Secret 和日志输出的基本原则。
- [ ] 我能用 Docker Compose 描述多容器开发环境。
- [ ] 我知道 Docker Machine 已过时，不应作为新项目安装方案。
- [ ] 我能说明 Docker Swarm 的历史定位和 Kubernetes 替代方向。
- [ ] 我能用多阶段构建减少最终镜像体积和漏洞面。

### 📚 延伸阅读

- 想深入了解：搜索 “Docker official Dockerfile reference”
- 想深入了解：搜索 “Docker Compose specification”
- 想深入了解：搜索 “Docker BuildKit cache mount Java Maven”
- 想深入了解：搜索 “container image security scanning Trivy Docker Scout”
- 相关知识点：Kubernetes 工作负载与 Ingress（见 40）、CI/CD 镜像流水线（见后续文件）
