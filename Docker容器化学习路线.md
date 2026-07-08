# Docker 容器化学习路线

## 阶段 1：Docker 基础

### 1.1 基础概念

- 容器化定义：容器 vs 虚拟机
- Docker 架构：Docker Engine / Docker Client / Docker Daemon
- 核心概念：镜像（Image）/ 容器（Container）/ 仓库（Registry）
- Docker 的优势和应用场景

### 1.2 环境搭建

- Docker 安装：Linux / Windows / macOS
- 国内镜像加速配置
- 验证安装：docker version / docker info

### 1.3 基础命令

- 镜像管理：docker pull / docker images / docker rmi
- 容器管理：docker run / docker ps / docker stop / docker rm
- 容器交互：docker exec / docker logs / docker inspect
- 容器资源限制：--memory / --cpus

### 1.4 第一个 Docker 容器

- Hello World 容器 / Nginx 容器 / MySQL 容器

## 阶段 2：Docker 镜像和容器深入

### 2.1 镜像原理

- 镜像分层结构：UnionFS / 写时复制（Copy-on-Write）
- 镜像标签（Tag）：版本管理
- 镜像仓库：Docker Hub / 私有仓库
- 镜像导入导出：docker save / docker load

### 2.2 容器生命周期

- 容器状态：Created / Running / Paused / Stopped / Exited
- 启动 / 停止 / 重启 / 删除
- 日志查看和调试
- 资源监控：docker stats

### 2.3 容器和宿主机交互

- 端口映射：-p / -P
- 文件拷贝：docker cp
- 进入容器：docker exec -it
- 容器网络模式：bridge / host / none

## 阶段 3：Docker 网络和数据卷

### 3.1 Docker 网络

- 网络模式：bridge / host / none / container
- 自定义网络：docker network create
- 容器互联：同一网络内容器通信
- 网络驱动：bridge / overlay / macvlan
- 端口映射和防火墙

### 3.2 Docker 数据卷

- 数据卷（Volume）定义和作用
- 数据卷管理：docker volume create / ls / rm
- 挂载数据卷：-v / --mount
- 绑定挂载（Bind Mount）：挂载宿主机目录
- 数据卷容器（Data Volume Container）

### 3.3 数据持久化实战

- MySQL 数据持久化 / Nginx 配置文件持久化
- 数据备份和恢复

## 阶段 4：Dockerfile 最佳实践

### 4.1 Dockerfile 基础

- Dockerfile 定义
- 基础指令：FROM / RUN / COPY / ADD / WORKDIR / EXPOSE / CMD / ENTRYPOINT
- 构建镜像：docker build / 镜像标签：-t

### 4.2 Dockerfile 进阶

- ENV：环境变量 / ARG：构建参数
- VOLUME：声明数据卷
- HEALTHCHECK：健康检查 / ONBUILD：触发器
- 多阶段构建（Multi-stage Build）

### 4.3 Dockerfile 最佳实践

- 减少镜像层数：合并 RUN 指令
- 利用构建缓存：合理排列指令顺序
- .dockerignore：忽略不需要的文件
- 选择合适的基础镜像：alpine vs debian
- 使用非 root 用户运行容器
- 清理临时文件：减小镜像体积

### 4.4 镜像优化

- 镜像体积优化 / 镜像安全扫描：docker scan / Trivy
- 镜像分层优化

## 阶段 5：Docker Compose

### 5.1 Compose 基础

- Docker Compose 定义和作用
- 安装 / docker-compose.yml 文件结构
- 基础命令：docker-compose up / down / ps

### 5.2 docker-compose.yml 配置

- services / image / build / ports / volumes
- environment / depends_on
- networks：自定义网络 / restart：重启策略

### 5.3 Compose 实战

- LNMP 环境（Nginx + MySQL + PHP）
- WordPress 应用 / 微服务应用

### 5.4 Compose 进阶

- 环境变量文件：.env
- 扩展配置：extends / override
- 服务扩缩容：docker-compose scale

## 阶段 6：Kubernetes 入门

### 6.1 K8s 基础

- Kubernetes 定义和架构
- 核心概念：Pod / Service / Deployment / Namespace
- 集群搭建：Minikube / Kind / 云服务（EKS/AKS/GKE）
- kubectl 命令行工具

### 6.2 K8s 核心组件

- Pod：最小调度单元
- Deployment：管理 Pod 副本数
- Service：服务发现和负载均衡
- ConfigMap / Secret：配置管理
- Ingress：HTTP/HTTPS 路由
- StatefulSet / DaemonSet / Job / CronJob

### 6.3 K8s 实战

- 部署第一个应用到 K8s
- 使用 Deployment 管理应用版本
- 使用 Service 暴露应用

## 阶段 7：CI/CD 实战

### 7.1 CI/CD 基础

- CI/CD 概念
- 常用工具：Jenkins / GitLab CI / GitHub Actions
- Docker 在 CI/CD 中的作用

### 7.2 CI/CD 实战

- GitHub Actions 自动构建 Docker 镜像
- GitLab CI 部署 Docker 应用
- Jenkins + Docker 持续集成

### 7.3 自动化部署

- Docker 镜像自动推送到 Docker Hub
- Webhook 自动部署
- 蓝绿部署 / 金丝雀发布

## 阶段 8：求职备战

- Docker 基础
  - 镜像/容器/仓库概念和区别 / Docker vs 虚拟机
- Dockerfile
  - 常用指令 / 最佳实践 / 多阶段构建 / CMD vs ENTRYPOINT / 镜像体积优化
- 网络
  - 网络模式 / 容器互联 / 端口映射
- 数据卷
  - 数据持久化 / 数据卷管理 / 数据卷 vs 绑定挂载
- Docker Compose
  - docker-compose.yml 配置 / 多容器管理 / depends_on 能否保证启动顺序
- 容器编排：Kubernetes 基础概念
- CI/CD：Docker 在 CI/CD 中的应用
- 实战经验：Docker 项目应用 / 遇到的问题和解决方案
