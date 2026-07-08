# CI/CD 持续集成学习路线

## 阶段 1：CI/CD 基础

### 1.1 基础概念

- 持续集成（CI）/ 持续交付（CD）/ 持续部署
- CI/CD 的流程

### 1.2 CI/CD 的组成

- 代码仓库（Git）/ 构建工具（Maven / Gradle / npm）
- 测试工具 / 部署工具

### 1.3 最佳实践

- 频繁集成 / 自动化测试 / 快速反馈 / 小步快跑

## 阶段 2：GitHub Actions

### 2.1 基础

- Workflow 概念 / .github/workflows 目录
- YAML 配置文件 / Events / Jobs / Steps

### 2.2 Actions 市场

- 使用第三方 Actions
- 常用 Actions：checkout / setup-node / upload-artifact

### 2.3 高级特性

- Matrix 策略：多版本测试
- 缓存（Cache）/ Secrets（密钥管理）
- 环境（Environments）

### 2.4 自托管 Runner

- 配置 / 与 GitHub 托管 Runner 的区别

## 阶段 3：GitLab CI/CD

### 3.1 基础

- .gitlab-ci.yml 配置
- Pipeline / Stage / Job
- GitLab Runner

### 3.2 常用配置

- script / before_script / after_script
- variables（变量）/ cache 和 artifacts
- only 和 except（触发条件）

### 3.3 Runner

- Shared Runner / Specific Runner
- Runner 的安装和注册

## 阶段 4：Jenkins

### 4.1 基础

- 安装和配置 / Pipeline 流水线 / Jenkinsfile

### 4.2 插件系统

- 常用插件 / 安装和配置

### 4.3 高级特性

- 参数化构建 / 多分支流水线 / Blue Ocean

## 阶段 5：项目实战

- 传统部署场景
  - 前端项目 CI/CD：构建 / 测试 / 部署到 CDN
  - 后端项目 CI/CD：构建 / 测试 / 部署到服务器
  - Docker 镜像 CI/CD：构建镜像 / 推送到镜像仓库
  - Kubernetes 应用 CI/CD：部署到 K8s 集群
- Serverless 部署场景
  - 微信云托管 / 阿里云 Serverless / 腾讯云 Serverless

## 求职备战

- 核心问题
  - CI/CD 定义和优势
  - GitHub Actions / GitLab CI / Jenkins 区别
  - CI/CD 流水线搭建方法
  - CI/CD 中集成自动化测试
  - 流水线性能优化
