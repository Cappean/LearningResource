# Kubernetes 学习路线

## 阶段 1：Kubernetes 基础

### 1.1 基础概念

- Kubernetes 特点和优势 / 容器编排概念
- Kubernetes vs Docker Swarm / 云原生概念

### 1.2 Kubernetes 架构

- Master 节点（控制平面）
  - API Server：集群入口
  - Controller Manager：控制器管理器
  - Scheduler：调度器
  - etcd：分布式键值存储
- Worker 节点（工作节点）
  - Kubelet：节点代理
  - Kube-proxy：网络代理
  - Container Runtime：容器运行时（Docker / containerd）

### 1.3 本地开发环境集群搭建

- Minikube：本地单节点集群
- Kind：Docker 中的 Kubernetes，轻量快速
- k3s：轻量级 Kubernetes，资源占用低
- MicroK8s：Canonical 出品，适合边缘设备

### 1.4 生产级部署

- Kubeadm：官方推荐的集群部署工具
- Rancher：企业级 Kubernetes 管理平台

### 1.5 云 K8S 平台

- 阿里云 ACK / 腾讯云 TKE / 华为云 CCE / 百度智能云 CCE

### 1.6 kubectl 命令

- 安装和配置 / 常用命令：get / describe / create / delete / apply
- 查看日志：logs / 进入容器：exec

## 阶段 2：核心对象

### 2.1 Pod

- Pod 概念：Kubernetes 最小调度单元
- Pod 创建和管理 / Pod 生命周期
- 多容器 Pod / Init 容器

### 2.2 Deployment

- 概念和作用 / 创建 Deployment
- 滚动更新和回滚 / 副本数管理

### 2.3 Service

- 概念和作用 / 服务发现 / Endpoints
- Service 类型：ClusterIP / NodePort / LoadBalancer

### 2.4 Namespace

- 概念和作用 / 创建和管理 / 资源隔离

### 2.5 Label 和 Selector

- Label 概念和使用 / Selector 使用

## 阶段 3：服务发现和负载均衡

### 3.1 Ingress

- Ingress 概念和作用
- Ingress Controller：Nginx Ingress Controller
- Ingress 规则配置 / 域名路由和路径路由

### 3.2 网络

- Kubernetes 网络模型
- CNI（Container Network Interface）
- Service Mesh：Istio

## 阶段 4：存储和配置

### 4.1 ConfigMap 和 Secret

- ConfigMap：配置管理
- Secret：敏感信息管理
- 环境变量和配置文件

### 4.2 存储

- Volume：卷
- PersistentVolume / PersistentVolumeClaim
- StorageClass

## 阶段 5：求职备战

- 基础概念
  - Kubernetes 定义和作用 / K8s vs Docker 区别
  - 架构组成 / Master vs Worker 节点区别
- 核心对象
  - Pod 定义 / Deployment vs Pod 区别
  - Service 定义和类型（ClusterIP/NodePort/LoadBalancer）
  - Ingress 定义 / Ingress vs Service 区别
- 其他
  - 自动扩缩容 / 服务发现机制
  - ConfigMap vs Secret 区别
