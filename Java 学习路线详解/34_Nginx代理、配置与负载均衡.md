# Nginx 代理、配置与负载均衡（Nginx Proxy and Load Balancing）

> 📌 **适用版本**：Nginx 1.24+/1.26+，Linux systemd 环境；示例覆盖常见 HTTP 反向代理和静态资源配置。
> 🎯 **学习优先级**：必学：Nginx 是 Java Web 服务入口，负责代理、负载均衡、静态资源和基础流量治理。
> 📖 **前置要求**：建议先看 12_计算机网络基础.md、23_Linux系统管理、Shell与VIM.md；需要理解 HTTP、端口、进程和服务管理。

---

## Nginx 的作用

> 💡 **为什么需要 Nginx（Engine X）？**

Java 服务通常运行在 8080、9000 等内部端口，不能直接暴露给公网。Nginx 位于用户和应用之间，统一处理 HTTP 入口、静态文件、代理转发、负载均衡、压缩、限流和 TLS 终止，让后端服务专注业务逻辑。

### 怎么用

最基础的使用方式是监听 80 端口，把请求转发给后端 Java 应用。生产环境还会把域名、证书、日志、超时、请求体大小和上游服务分开配置。

```nginx
server { # 定义一个虚拟主机
    listen 80; # 监听 HTTP 80 端口
    server_name example.com; # 指定域名
    location / { # 匹配所有请求
        proxy_pass http://127.0.0.1:8080; # 转发到本机 Java 服务
    } # 结束 location
} # 结束 server
```

预期效果：访问 `http://example.com` 时，请求被转发到 `127.0.0.1:8080`。

### ⚠️ 常见坑

- **坑 1：把 Nginx 当应用服务器** — Nginx 擅长代理和静态资源，不负责执行业务 Java 代码。
- **坑 2：配置改完不检查语法** — 每次 reload 前先执行 `nginx -t`，避免错误配置导致服务不可用。
- **坑 3：忽略真实客户端 IP** — 反向代理后后端看到的是 Nginx IP，需要传递 `X-Forwarded-For`。

### 进阶说明

补充说明来源：对照 Nginx 官方入门文档，初学者还应理解 master/worker 进程模型。master 负责管理配置和 worker，worker 负责处理连接；调优时会关注 `worker_processes`、`worker_connections` 和系统文件描述符限制。

## 正向代理

> 💡 **为什么需要正向代理（Forward Proxy）？**

正向代理代表客户端访问外部网络，例如公司内网统一出口、开发环境访问特定外部资源。客户端知道自己在使用代理，目标服务器通常只看到代理服务器地址。

### 怎么用

Nginx 本身更常用于反向代理，正向代理能力不是它的最主流用途；如果要做通用正向代理，经常会选择 Squid 或专门代理软件。学习正向代理的重点是分清它代表客户端，而不是代表服务端。

```bash
curl -x http://127.0.0.1:3128 http://example.com # 通过本地代理访问网站
echo $? # 输出：0 表示命令成功
```

预期效果：客户端请求先到代理，再由代理访问目标网站。

### ⚠️ 常见坑

- **坑 1：把正向代理和反向代理混淆** — 正向代理隐藏客户端，反向代理隐藏服务端。
- **坑 2：用 Nginx 强行做通用正向代理** — HTTPS CONNECT 等需求更适合专门代理软件。
- **坑 3：代理出口无权限控制** — 开放代理会被滥用，必须限制来源和认证。

### 进阶说明

选型指南：企业统一上网、缓存外部资源、审计出口流量，考虑 Squid 或安全网关；Java 服务入口、域名转发、负载均衡，选择 Nginx 反向代理。

## 反向代理

> 💡 **为什么需要反向代理（Reverse Proxy）？**

用户不需要知道后端有多少台 Java 服务，也不应该直接访问内部端口。反向代理代表服务端接收请求，再把请求转发给内部应用，实现隐藏后端、统一入口和便于扩容。

### 怎么用

反向代理最常见配置是 `proxy_pass`。同时要传递 `Host`、真实 IP 和协议头，后端才能正确生成回调地址、审计日志和安全判断。

```nginx
location /api/ { # 匹配 API 请求
    proxy_set_header Host $host; # 传递原始域名
    proxy_set_header X-Real-IP $remote_addr; # 传递客户端 IP
    proxy_set_header X-Forwarded-Proto $scheme; # 传递原始协议
    proxy_pass http://127.0.0.1:8080/; # 转发到后端服务
} # 结束 location
```

预期效果：`/api/` 请求进入 Java 服务，后端能读取原始域名和客户端 IP。

### ⚠️ 常见坑

- **坑 1：`proxy_pass` 斜杠语义不清** — 带斜杠和不带斜杠会影响 URI 拼接，要用测试确认。
- **坑 2：缺少超时配置** — 后端慢请求会占住连接，应设置连接、读取和发送超时。
- **坑 3：没有限制请求体大小** — 文件上传接口要设置 `client_max_body_size`。

## 负载均衡

> 💡 **为什么需要负载均衡（Load Balancing）？**

单台 Java 服务无法承受全部流量，也无法在发布或宕机时保持可用。负载均衡把请求分发到多台后端实例，提高吞吐和可用性。

### 怎么用

Nginx 使用 `upstream` 定义后端服务器组，默认轮询。常见策略包括轮询、权重、最少连接和 IP 哈希。轮询适合实例能力接近，权重适合机器配置不同，最少连接适合请求耗时差异大，IP 哈希可用于简单会话粘滞。

```nginx
upstream app_servers { # 定义后端服务组
    server 10.0.0.11:8080 weight=2; # 第一台服务权重为 2
    server 10.0.0.12:8080 weight=1; # 第二台服务权重为 1
} # 结束 upstream

server { # 定义入口虚拟主机
    listen 80; # 监听 80 端口
    location / { # 匹配所有请求
        proxy_pass http://app_servers; # 转发到服务组
    } # 结束 location
} # 结束 server
```

预期效果：大约三分之二请求转发到 `10.0.0.11`，三分之一转发到 `10.0.0.12`。

### ⚠️ 常见坑

- **坑 1：有状态会话依赖单机内存** — 负载均衡后请求可能到不同实例，应使用 Redis Session 或无状态 token。
- **坑 2：没有健康检查** — 开源 Nginx 被动失败检测有限，生产可结合 Nginx Plus、网关、K8S 或外部探活。
- **坑 3：权重长期不调整** — 发布、扩容、机器规格变化后，权重也要同步评估。

### 进阶说明

横向对比：Nginx 常用于 7 层 HTTP 负载均衡；LVS 偏 4 层高性能转发；HAProxy 同时擅长 4/7 层代理和健康检查；云负载均衡减少自运维。选型指南：普通 Web 入口用 Nginx；极致四层转发用 LVS/云 LB；复杂健康检查和 TCP 代理可评估 HAProxy。

## 常用命令

> 💡 **为什么需要掌握 Nginx 常用命令？**

Nginx 配置错误通常会直接影响线上入口。会检查、启动、重载、查看日志，才能在发布和故障排查时快速恢复。

### 怎么用

常用命令围绕服务生命周期和配置校验：`nginx -t` 检查配置，`systemctl reload nginx` 平滑加载，`systemctl status nginx` 查看状态，`tail -f` 查看访问和错误日志。

```bash
nginx -t # 检查配置语法和引用文件
systemctl status nginx # 查看 Nginx 服务状态
systemctl reload nginx # 平滑重载配置
tail -n 20 /var/log/nginx/error.log # 查看最近 20 行错误日志
```

预期效果：配置合法后平滑重载，不中断已有连接。

### ⚠️ 常见坑

- **坑 1：直接 restart** — 重启会中断连接，改配置优先 reload。
- **坑 2：只看 access.log** — 502、权限、路径错误通常要看 error.log。
- **坑 3：不知道配置入口** — 不同发行版可能在 `/etc/nginx/nginx.conf` 和 `conf.d`、`sites-enabled` 中组织配置。

## 配置结构

> 💡 **为什么需要理解 Nginx 配置（Configuration）结构？**

Nginx 配置有层级作用域，指令放错位置会不生效或报错。理解 main、events、http、server、location 的层级，是写出可维护配置的基础。

### 怎么用

`main` 是全局配置，`events` 配置连接处理，`http` 配置 HTTP 能力，`server` 表示虚拟主机，`location` 表示路径匹配。多个项目应拆分到独立文件，再由主配置 `include`。

```nginx
worker_processes auto; # worker 数量自动匹配 CPU

events { # 连接事件配置块
    worker_connections 1024; # 每个 worker 最大连接数
} # 结束 events

http { # HTTP 配置块
    include mime.types; # 引入 MIME 类型
    server { # 定义虚拟主机
        listen 80; # 监听端口
        location /health { return 200 "ok"; } # 健康检查返回 ok
    } # 结束 server
} # 结束 http
```

预期效果：访问 `/health` 返回 `ok`。

### ⚠️ 常见坑

- **坑 1：指令放错层级** — 例如 `server` 不能放在 `events` 中，必须理解上下文。
- **坑 2：location 匹配优先级不清** — 精确匹配、前缀匹配、正则匹配优先级不同。
- **坑 3：配置文件过大** — 多业务共用一个大文件会难维护，建议按站点拆分。

### 进阶说明

补充说明来源：标准 Nginx 入门大纲通常会补充日志格式、gzip、缓存头和 TLS。初学阶段至少要知道这些属于 HTTP 层能力，可以按业务逐步开启，不要一次堆满配置。

## 动静分离

> 💡 **为什么需要动静分离（Static-Dynamic Separation）？**

图片、CSS、JavaScript、下载文件不需要 Java 应用动态计算。如果都经过后端服务，会浪费线程和带宽；Nginx 直接返回静态资源，可以降低 Java 服务压力。

### 怎么用

把静态文件放到指定目录，用 `root` 或 `alias` 映射 URL。动态接口继续代理到后端。静态资源应设置缓存头，文件名带 hash 时可以设置较长缓存。

```nginx
server { # 定义虚拟主机
    listen 80; # 监听 80 端口
    location /static/ { # 匹配静态资源路径
        root /data/www; # 映射到 /data/www/static/
        expires 7d; # 浏览器缓存 7 天
    } # 结束静态 location
    location /api/ { # 匹配动态接口
        proxy_pass http://127.0.0.1:8080/; # 转发给 Java 服务
    } # 结束动态 location
} # 结束 server
```

预期效果：`/static/a.js` 由 Nginx 直接返回，`/api/users` 转发到后端。

### ⚠️ 常见坑

- **坑 1：`root` 和 `alias` 混用** — 两者路径拼接规则不同，改完要实际访问验证。
- **坑 2：缓存时间过长但文件名不变** — 用户会拿到旧文件，静态资源应使用 hash 文件名。
- **坑 3：静态目录权限错误** — Nginx worker 用户必须有读取权限。

## 集群搭建

> 💡 **为什么需要 Nginx 集群？**

单台 Nginx 虽然性能高，但仍是入口单点。线上系统通常会部署多台 Nginx，并在前面放云负载均衡、Keepalived 虚拟 IP 或硬件负载均衡。

### 怎么用

常见结构是：用户请求先到云 LB 或 VIP，再分发到多台 Nginx，Nginx 再转发到后端 Java 集群。配置文件要统一管理，证书要同步，日志要集中采集。

```bash
rsync -av /etc/nginx/conf.d/ nginx2:/etc/nginx/conf.d/ # 同步配置到第二台
ssh nginx2 'nginx -t' # 在第二台检查配置
ssh nginx2 'systemctl reload nginx' # 在第二台平滑重载
curl -I http://nginx2/health # 检查第二台健康状态
```

预期效果：第二台 Nginx 使用同样配置并能正常响应健康检查。

### ⚠️ 常见坑

- **坑 1：多台配置不一致** — 应使用 Git、Ansible、K8S ConfigMap 或镜像统一发布。
- **坑 2：证书只更新一台** — HTTPS 证书和私钥要纳入同步和到期监控。
- **坑 3：入口健康检查太浅** — 只检查 Nginx 进程不代表后端可用，应增加关键路径探活。

## HAProxy

> 💡 **为什么需要了解 HAProxy？**

HAProxy 是高性能代理和负载均衡软件，尤其擅长 TCP/HTTP 代理、健康检查和细粒度负载均衡策略。很多场景下它是 Nginx 的替代或补充。

### 怎么用

HAProxy 配置通常由 frontend 和 backend 组成。frontend 接收请求，backend 定义后端服务和健康检查。它在数据库代理、四层 TCP 转发、复杂健康检查方面很常见。

```haproxy
frontend http_in # 定义前端入口
    bind *:80 # 监听 80 端口
    default_backend app # 默认转发到 app 后端

backend app # 定义后端服务组
    balance roundrobin # 使用轮询算法
    server app1 10.0.0.11:8080 check # 后端 1 并开启健康检查
    server app2 10.0.0.12:8080 check # 后端 2 并开启健康检查
```

预期效果：HAProxy 监听 80 端口并轮询转发到两台应用。

### ⚠️ 常见坑

- **坑 1：只因熟悉 Nginx 就排除 HAProxy** — TCP 代理和健康检查复杂时，HAProxy 可能更合适。
- **坑 2：不了解配置语义** — HAProxy 的 frontend/backend 与 Nginx server/location 模型不同。
- **坑 3：监控缺失** — HAProxy stats、连接数、后端健康状态必须纳入监控。

### 进阶说明

选型指南：静态资源、反向代理、常见 Web 入口选 Nginx；复杂四层代理、强健康检查和高可观察负载均衡选 HAProxy；云环境优先评估云 LB 与 Ingress。

## Apache

> 💡 **为什么需要了解 Apache HTTP Server？**

Apache HTTP Server 是历史悠久的 Web 服务器，很多 PHP、传统企业站点仍在使用。Java 项目虽然更常见 Nginx，但维护老系统、迁移站点或配置反代时会遇到 Apache。

### 怎么用

Apache 通过模块提供能力，例如 `mod_proxy` 做反向代理，`mod_rewrite` 做重写。它功能成熟但模型和配置风格与 Nginx 不同。

```apache
<VirtualHost *:80> # 定义 80 端口虚拟主机
    ServerName example.com # 指定域名
    ProxyPass /api http://127.0.0.1:8080/api # 转发 API 请求
    ProxyPassReverse /api http://127.0.0.1:8080/api # 修正反向代理响应头
</VirtualHost> # 结束虚拟主机
```

预期效果：Apache 把 `/api` 请求代理到本机 Java 服务。

### ⚠️ 常见坑

- **坑 1：把 Apache 和 Tomcat 混淆** — Apache HTTP Server 是 Web 服务器，Tomcat 是 Servlet 容器。
- **坑 2：模块没启用** — 配置 `ProxyPass` 前要启用相关 proxy 模块。
- **坑 3：迁移到 Nginx 时照搬规则** — rewrite、location、proxy 语义不同，需要逐条验证。

### 进阶说明

横向对比：Apache 模块丰富、传统站点兼容好；Nginx 事件驱动模型轻量、反向代理和静态资源常用；HAProxy 在负载均衡和健康检查上强。新 Java Web 入口通常优先 Nginx 或云 LB，存量 Apache 站点按稳定性渐进迁移。

## location 匹配规则

> 💡 **为什么需要 location 匹配规则（Location Matching）？**

Nginx 一个站点里常同时存在静态资源、API、管理后台和健康检查。如果路径匹配顺序理解错，请求可能被错误代理、静态文件暴露，甚至绕过鉴权。

### 怎么用

常见匹配包括精确匹配 `=`、前缀匹配、优先前缀 `^~`、正则匹配 `~` 和 `~*`。一般把健康检查、静态资源、API 代理分开写；重要路径用精确或优先前缀，减少正则带来的不确定性。

```nginx
location = /health { # 精确匹配健康检查
    return 200 "ok"; # 直接返回 ok
} # 结束精确匹配

location ^~ /static/ { # 优先匹配静态资源前缀
    root /data/www; # 返回本地静态文件
} # 结束静态匹配

location /api/ { # 普通前缀匹配 API
    proxy_pass http://127.0.0.1:8080/; # 转发到 Java 后端
} # 结束 API 匹配
```

预期效果：`/health` 直接返回，`/static/` 读文件，`/api/` 进后端。

### ⚠️ 常见坑

- **坑 1：以为配置顺序决定一切** — Nginx location 有固定优先级，正则和前缀不是简单从上到下。
- **坑 2：正则匹配过宽** — 容易误拦截静态文件或管理路径，能不用正则就不用。
- **坑 3：`alias` 路径少斜杠** — `alias` 与 location 组合时斜杠错误会导致 404 或路径暴露。

## HTTPS 与 TLS 终止

> 💡 **为什么需要 HTTPS/TLS 终止（TLS Termination）？**

公网传输用户名、Cookie、Token 和支付信息时，明文 HTTP 很容易被窃听或篡改。Nginx 常作为 TLS 终止点，负责证书和加密连接，再把请求转发给内网后端。

### 怎么用

配置 HTTPS 需要证书、私钥、监听 443 和安全协议。生产环境还会把 80 重定向到 443，开启 HSTS 前要确认所有子域都支持 HTTPS。

```nginx
server { # 定义 HTTPS 虚拟主机
    listen 443 ssl; # 监听 443 并启用 SSL
    server_name example.com; # 指定域名
    ssl_certificate /etc/nginx/cert.pem; # 指定证书文件
    ssl_certificate_key /etc/nginx/key.pem; # 指定私钥文件
    location / { proxy_pass http://127.0.0.1:8080; } # 转发到后端
} # 结束 server
```

预期效果：用户通过 HTTPS 访问，Nginx 负责证书协商。

### ⚠️ 常见坑

- **坑 1：证书过期无告警** — 证书过期会直接影响用户访问，必须监控到期时间。
- **坑 2：私钥权限过宽** — 私钥只能让 Nginx 运行用户或管理员读取。
- **坑 3：后端不知道原始协议** — 反代时传递 `X-Forwarded-Proto`，否则后端可能生成 HTTP 链接。

### 进阶说明

选型指南：单机或少量服务可在 Nginx 终止 TLS；K8S 环境常在 Ingress 或云 LB 终止；内网零信任或高安全要求下，Nginx 到后端也可能继续使用 HTTPS。

## 访问日志与错误日志

> 💡 **为什么需要日志（Access Log and Error Log）？**

Nginx 位于入口层，是定位 404、502、慢请求和异常流量的第一现场。没有规范日志，后端只会看到部分请求，无法判断问题发生在客户端、代理还是应用服务。

### 怎么用

访问日志记录请求时间、状态码、响应大小、上游耗时和客户端 IP；错误日志记录配置错误、连接失败、权限不足和 upstream 异常。建议自定义 `log_format`，把 `$request_time`、`$upstream_response_time`、`$upstream_addr` 写进去。

```nginx
log_format main '$remote_addr $request $status ' # 记录客户端、请求和状态
                '$request_time $upstream_response_time'; # 记录总耗时和上游耗时

access_log /var/log/nginx/access.log main; # 使用 main 格式写访问日志
error_log /var/log/nginx/error.log warn; # 以 warn 级别写错误日志
```

预期效果：访问日志能区分 Nginx 总耗时和后端服务耗时。

### ⚠️ 常见坑

- **坑 1：日志不切割** — 高流量站点会很快写满磁盘，应配置 logrotate 或集中采集。
- **坑 2：缺少 upstream 字段** — 502 时不知道请求打到哪台后端，排查效率很低。
- **坑 3：记录敏感参数** — Token、密码、身份证等不要出现在 URL 或日志中。

## 压缩与缓存头

> 💡 **为什么需要压缩和缓存头（Compression and Cache-Control）？**

静态资源和 JSON 响应如果不压缩，会浪费带宽；浏览器缓存策略不合理，会让用户反复下载不变资源。Nginx 可以在入口层统一处理 gzip 和缓存头。

### 怎么用

文本资源可开启 gzip，图片、视频通常已经压缩不需要重复压缩。带 hash 的静态文件可以设置长期缓存，不带版本号的 HTML 应短缓存或不缓存。

```nginx
gzip on; # 开启 gzip 压缩
gzip_types text/plain application/json text/css application/javascript; # 指定压缩类型

location /assets/ { # 匹配带 hash 的静态资源
    root /data/www; # 指定静态目录
    add_header Cache-Control "public, max-age=31536000"; # 设置长期缓存
} # 结束静态资源配置
```

预期效果：文本资源传输体积变小，带版本文件被浏览器长期缓存。

### ⚠️ 常见坑

- **坑 1：HTML 长期缓存** — 首页 HTML 如果缓存太久，用户拿不到新资源引用。
- **坑 2：对所有类型 gzip** — 图片和压缩包重复压缩收益很低，还浪费 CPU。
- **坑 3：缓存头和文件名版本不配套** — 长缓存必须配合 hash 文件名。

## 入口限流

> 💡 **为什么需要入口限流（Rate Limiting）？**

登录、搜索、短信和下单接口容易被刷。后端 Java 服务和数据库在异常流量下恢复较慢，Nginx 在入口层先限制请求速率，可以把一部分压力挡在应用外。

### 怎么用

Nginx 常用 `limit_req_zone` 和 `limit_req` 做请求速率限制。限流 key 可以是客户端 IP、用户标识或接口维度；生产中要谨慎设置阈值，避免误伤正常用户。

```nginx
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/s; # 每个 IP 每秒 5 请求

server { # 定义虚拟主机
    location /login { # 匹配登录接口
        limit_req zone=login burst=10 nodelay; # 允许短时突发 10 个请求
        proxy_pass http://127.0.0.1:8080; # 转发到后端登录服务
    } # 结束 location
} # 结束 server
```

预期效果：同一 IP 高频访问登录接口时会被 Nginx 限制。

### ⚠️ 常见坑

- **坑 1：只按 IP 限流** — 公司出口或校园网会共享 IP，可能误伤，应结合用户或设备维度。
- **坑 2：阈值未经压测** — 阈值太低影响业务，太高挡不住攻击，需要结合日志调优。
- **坑 3：没有友好错误页** — 被限流时应返回明确状态码和可理解提示。

### 进阶说明

横向对比：Nginx 限流适合入口粗粒度保护；网关和 Sentinel 适合按接口、用户、熔断规则做细粒度治理；业务代码适合做最终权限和状态校验。选型指南：先入口挡异常流量，再在业务层做精确控制。

## upstream 超时与故障切换

> 💡 **为什么需要 upstream 超时与故障切换（Upstream Timeout and Failover）？**

后端 Java 服务可能因为 GC、数据库慢查询或发布重启而短暂不可用。Nginx 如果没有合理超时和失败切换，请求会长时间挂起，用户看到的就是接口一直转圈。

### 怎么用

常用配置包括连接超时、读取超时、发送超时、失败次数和失败窗口。对幂等 GET 请求，可以在上游失败时尝试下一个节点；对非幂等 POST 请求，要谨慎重试，避免重复下单或重复支付。

```nginx
upstream app { # 定义后端组
    server 10.0.0.11:8080 max_fails=3 fail_timeout=30s; # 30 秒内失败 3 次暂时摘除
    server 10.0.0.12:8080 max_fails=3 fail_timeout=30s; # 第二台同样配置
} # 结束 upstream

location /api/ { # 匹配 API 请求
    proxy_connect_timeout 2s; # 连接后端最多等待 2 秒
    proxy_read_timeout 10s; # 等待后端响应最多 10 秒
    proxy_pass http://app; # 转发到后端组
} # 结束 location
```

预期效果：后端异常时请求不会无限等待，失败节点会被短暂避开。

### ⚠️ 常见坑

- **坑 1：超时设置过长** — 用户线程和连接被占住，故障恢复更慢。
- **坑 2：POST 请求随意重试** — 非幂等接口重试可能产生重复业务。
- **坑 3：只靠被动失败检测** — 关键系统应结合主动健康检查或上层负载均衡。

## 访问控制

> 💡 **为什么需要访问控制（Access Control）？**

管理后台、内部接口、监控端点不应该暴露给所有公网用户。Nginx 可以在入口层做 IP 白名单、基础认证或路径限制，减少后端被扫描和攻击的机会。

### 怎么用

简单场景可以用 `allow` 和 `deny` 控制 IP；管理页面可以加 basic auth；更复杂的鉴权应交给网关或应用。入口访问控制不能替代业务权限，但能减少暴露面。

```nginx
location /admin/ { # 匹配管理后台
    allow 10.0.0.0/8; # 允许内网网段访问
    deny all; # 拒绝其他来源
    proxy_pass http://127.0.0.1:8080; # 转发到后台服务
} # 结束 location
```

预期效果：只有内网地址能访问 `/admin/`。

### ⚠️ 常见坑

- **坑 1：把 IP 白名单当最终权限** — 内网用户也要登录和授权。
- **坑 2：代理后真实 IP 不可信** — 多层代理时要明确可信代理链，避免伪造头。
- **坑 3：错误页泄露版本信息** — 生产环境减少 server token 和详细错误。

## 灰度发布

> 💡 **为什么需要灰度发布（Canary Release）？**

新版本后端服务可能存在未知问题。如果所有流量一次切到新版本，故障影响会很大。Nginx 可以按权重、路径、请求头或 Cookie 把少量流量导向新版本。

### 怎么用

最简单灰度是 upstream 权重。更细粒度可以使用 `map` 根据 Cookie 或 Header 选择不同 upstream。生产灰度要配合监控，发现错误率或延迟升高时快速回滚。

```nginx
upstream app_gray { # 定义灰度后端组
    server 10.0.0.11:8080 weight=9; # 老版本承接大部分流量
    server 10.0.0.21:8080 weight=1; # 新版本承接少量流量
} # 结束 upstream

location / { # 匹配所有请求
    proxy_pass http://app_gray; # 转发到灰度服务组
} # 结束 location
```

预期效果：约 10% 请求进入新版本，便于观察。

### ⚠️ 常见坑

- **坑 1：灰度用户状态不一致** — 有状态会话要共享或固定路由。
- **坑 2：没有回滚开关** — 灰度失败时必须能快速把权重调回旧版本。
- **坑 3：只看服务存活** — 灰度判断要看错误率、延迟和业务指标。

## 请求重写与跳转

> 💡 **为什么需要请求重写与跳转（Rewrite and Redirect）？**

网站改版、接口版本迁移、HTTP 到 HTTPS 跳转、旧路径兼容都需要在入口层处理 URL。Nginx 可以在不改 Java 代码的情况下完成路径重写和外部重定向，降低迁移成本。

### 怎么用

外部跳转使用 `return 301/302`，浏览器地址会变化；内部重写使用 `rewrite` 或 `try_files`，用户不一定感知。HTTPS 强制跳转常用 301，接口内部路径兼容更适合重写到后端新路径。

```nginx
server { # 定义 HTTP 入口
    listen 80; # 监听 80 端口
    server_name example.com; # 指定域名
    return 301 https://$host$request_uri; # 永久跳转到 HTTPS
} # 结束 server

location /v1/ { # 匹配旧版接口
    rewrite ^/v1/(.*)$ /api/v1/$1 break; # 内部重写到新路径
    proxy_pass http://127.0.0.1:8080; # 转发到后端
} # 结束 location
```

预期效果：HTTP 请求跳到 HTTPS，旧接口路径可兼容到新后端路径。

### ⚠️ 常见坑

- **坑 1：301 用错场景** — 浏览器会缓存永久跳转，临时灰度不要轻易用 301。
- **坑 2：rewrite 正则过宽** — 可能把静态资源或管理路径也改写掉。
- **坑 3：重写后后端鉴权缺失** — 路径变化不能绕过后端权限校验。

## try_files 与前端路由

> 💡 **为什么需要 try_files 与前端路由（SPA Routing）？**

Vue、React 这类单页应用使用浏览器历史路由时，用户刷新 `/users/1`，Nginx 会去磁盘找对应文件。如果没有 fallback 到 `index.html`，刷新就会 404。

### 怎么用

静态站点通常用 `try_files $uri $uri/ /index.html`。它先找真实文件，再找目录，最后回退到首页。API 路径要单独代理，不能也回退到前端首页，否则接口错误会被伪装成 HTML。

```nginx
location / { # 匹配前端页面
    root /data/www/app; # 指定前端构建目录
    try_files $uri $uri/ /index.html; # 找不到文件时回退首页
} # 结束前端路由

location /api/ { # 匹配后端 API
    proxy_pass http://127.0.0.1:8080/; # API 仍然转发后端
} # 结束 API 路由
```

预期效果：刷新前端路由不再 404，API 请求不会被前端首页吞掉。

### ⚠️ 常见坑

- **坑 1：API 也走 `index.html`** — 前端收到 HTML 后会报 JSON 解析错误。
- **坑 2：静态目录指错** — root 应指向构建产物目录，而不是源码目录。
- **坑 3：缓存首页过久** — `index.html` 应短缓存，避免引用旧资源。

## 大文件上传与下载

> 💡 **为什么需要配置大文件上传与下载（Large Upload and Download）？**

文件上传、报表下载、视频资源如果沿用默认配置，可能遇到 413 请求体过大、下载中断、代理超时或临时文件磁盘写满。Nginx 位于入口层，必须明确文件类接口的大小和超时边界。

### 怎么用

上传接口配置 `client_max_body_size`，必要时调整 `client_body_temp_path` 和代理超时。下载大文件可以让 Nginx 直接服务静态文件，或由后端返回受控下载地址，避免 Java 服务长期占用线程。

```nginx
location /upload/ { # 匹配上传接口
    client_max_body_size 50m; # 最大允许 50MB 请求体
    proxy_read_timeout 120s; # 后端处理最多等待 120 秒
    proxy_pass http://127.0.0.1:8080/; # 转发给后端上传服务
} # 结束上传配置
```

预期效果：50MB 以内上传请求可以通过 Nginx，并给后端足够处理时间。

### ⚠️ 常见坑

- **坑 1：全站放大上传限制** — 只给上传路径放大，避免普通接口被大请求攻击。
- **坑 2：大文件经 Java 中转** — 会占用应用线程和带宽，优先对象存储或 Nginx 静态下载。
- **坑 3：临时目录磁盘不足** — 大请求体可能写临时文件，要监控磁盘。

## WebSocket 代理

> 💡 **为什么需要 WebSocket 代理（WebSocket Proxy）？**

WebSocket 握手使用 HTTP Upgrade，连接建立后会长期保持。如果 Nginx 没有正确传递升级头或超时太短，聊天、推送和实时看板会频繁断线。

### 怎么用

代理 WebSocket 时要使用 HTTP/1.1，设置 `Upgrade` 和 `Connection` 头，并放宽读取超时。后端集群如果保存连接状态，还要考虑会话粘滞或独立连接网关。

```nginx
location /ws/ { # 匹配 WebSocket 路径
    proxy_http_version 1.1; # 使用 HTTP/1.1 支持 Upgrade
    proxy_set_header Upgrade $http_upgrade; # 传递升级头
    proxy_set_header Connection "upgrade"; # 声明连接升级
    proxy_read_timeout 3600s; # 长连接读取超时设置为 1 小时
    proxy_pass http://127.0.0.1:8080; # 转发到 WebSocket 服务
} # 结束 WebSocket 配置
```

预期效果：客户端可以通过 Nginx 建立稳定 WebSocket 连接。

### ⚠️ 常见坑

- **坑 1：漏掉 Upgrade 头** — 后端无法完成协议升级。
- **坑 2：超时沿用短接口配置** — 长连接会被 Nginx 定期断开。
- **坑 3：负载均衡后会话丢失** — 后端若本地保存连接，需要连接路由或共享状态。

## 代理缓存

> 💡 **为什么需要代理缓存（Proxy Cache）？**

有些后端响应生成成本高但变化不频繁，例如公开配置、文章详情、商品静态描述。Nginx 代理缓存可以在入口层缓存后端响应，减少 Java 服务和数据库压力，尤其适合匿名访问的公开内容。

### 怎么用

先定义缓存路径和缓存区，再在 location 中启用 `proxy_cache`。缓存 key 要包含协议、域名、URI 和必要查询参数。登录态接口、个性化接口和强一致接口不要随意缓存；后端可以通过 `Cache-Control` 控制是否缓存。

```nginx
proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=api_cache:10m max_size=1g; # 定义缓存区

location /public/ { # 匹配公开接口
    proxy_cache api_cache; # 启用代理缓存
    proxy_cache_valid 200 5m; # 200 响应缓存 5 分钟
    proxy_pass http://127.0.0.1:8080; # 转发到后端
} # 结束代理缓存配置
```

预期效果：公开接口在 5 分钟内重复访问可由 Nginx 缓存返回。

### ⚠️ 常见坑

- **坑 1：缓存个性化响应** — 带 Cookie 或用户信息的响应可能被其他用户看到。
- **坑 2：缓存 key 缺少查询参数** — 不同查询条件可能返回同一缓存结果。
- **坑 3：没有清理策略** — 缓存目录会增长，要设置大小上限和过期规则。

### 进阶说明

横向对比：Nginx 代理缓存适合入口 HTTP 响应；Redis 缓存适合业务对象和跨服务共享；CDN 适合离用户更近的静态内容。选型指南：公开静态或半静态内容优先 CDN/Nginx，业务计算结果优先 Redis。

## 安全响应头

> 💡 **为什么需要安全响应头（Security Headers）？**

浏览器安全不仅靠后端代码。缺少安全头时，页面更容易遭遇点击劫持、MIME 嗅探、跨站脚本利用和不安全资源加载。Nginx 可以统一为站点补充基础安全响应头。

### 怎么用

常见安全头包括 `X-Frame-Options`、`X-Content-Type-Options`、`Referrer-Policy` 和 `Content-Security-Policy`。CSP 配置要谨慎，过严会导致前端资源加载失败；上线前应在测试环境充分验证。

```nginx
add_header X-Frame-Options "SAMEORIGIN" always; # 限制被其他站点 iframe 嵌入
add_header X-Content-Type-Options "nosniff" always; # 禁止浏览器 MIME 嗅探
add_header Referrer-Policy "strict-origin-when-cross-origin" always; # 控制 Referer 发送
```

预期效果：浏览器获得基础安全策略，降低常见前端攻击风险。

### ⚠️ 常见坑

- **坑 1：CSP 一次配置过严** — 前端脚本、字体、图片可能被拦截，应逐步收敛。
- **坑 2：只在 200 响应加头** — 使用 `always` 确保错误响应也带安全头。
- **坑 3：以为安全头替代修漏洞** — 安全头是防线之一，不能替代输入校验和鉴权。

## CORS 跨域

> 💡 **为什么需要 CORS 跨域（Cross-Origin Resource Sharing）？**

前端页面和 API 不在同一域名、协议或端口时，浏览器会执行同源策略。Nginx 可以在入口层处理跨域响应头，让合法前端访问 API，同时阻止不可信来源。

### 怎么用

跨域配置应明确允许的 Origin、方法、请求头和是否允许凭证。带 Cookie 的请求不能使用 `Access-Control-Allow-Origin: *`。预检请求 `OPTIONS` 应快速返回，避免进入后端。

```nginx
location /api/ { # 匹配 API
    add_header Access-Control-Allow-Origin "https://app.example.com" always; # 允许指定前端域名
    add_header Access-Control-Allow-Methods "GET,POST,OPTIONS" always; # 允许方法
    if ($request_method = OPTIONS) { return 204; } # 预检请求直接返回
    proxy_pass http://127.0.0.1:8080; # 正常请求转发后端
} # 结束 CORS 配置
```

预期效果：指定前端域名可以调用 API，预检请求不进入 Java 服务。

### ⚠️ 常见坑

- **坑 1：带凭证还允许星号 Origin** — 浏览器会拒绝，安全上也不合理。
- **坑 2：所有域名都放开** — 等于降低浏览器同源保护，应使用白名单。
- **坑 3：后端和 Nginx 重复加头** — 重复响应头可能导致浏览器判断失败。

## HTTP/2

> 💡 **为什么需要 HTTP/2（Hypertext Transfer Protocol Version 2）？**

HTTP/1.1 在多个资源并发加载时容易受连接数和队头阻塞影响。HTTP/2 支持多路复用、头部压缩和二进制帧，可以改善浏览器访问体验，尤其适合 HTTPS 站点。

### 怎么用

Nginx 中通常在 TLS server 上启用 HTTP/2。后端 Java 服务可以仍使用 HTTP/1.1，Nginx 负责和浏览器使用 HTTP/2 通信。启用后要观察兼容性、证书配置和网关日志。

```nginx
server { # 定义 HTTPS 站点
    listen 443 ssl http2; # 在 443 上启用 SSL 和 HTTP/2
    server_name example.com; # 指定域名
    ssl_certificate /etc/nginx/cert.pem; # 配置证书
    ssl_certificate_key /etc/nginx/key.pem; # 配置私钥
} # 结束 server
```

预期效果：支持 HTTP/2 的浏览器会通过 HTTP/2 访问站点。

### ⚠️ 常见坑

- **坑 1：以为后端必须 HTTP/2** — 常见架构是客户端到 Nginx 用 HTTP/2，Nginx 到后端仍用 HTTP/1.1。
- **坑 2：忽略旧客户端兼容** — 老客户端可能只能使用 HTTP/1.1，要保留回退。
- **坑 3：启用后不看指标** — 需要观察握手、延迟和错误率是否改善。

## server_name 与多站点

> 💡 **为什么需要 server_name 与多站点（Virtual Host）？**

一台 Nginx 经常同时承载多个域名，例如官网、管理后台、API 网关和静态资源域名。`server_name` 决定请求按哪个虚拟主机配置处理，如果配置不清楚，用户可能访问到默认站点、错误证书或错误后端。

### 怎么用

每个域名使用独立 `server` 块，并明确 `listen`、`server_name`、证书、日志和后端。默认站点可以返回 444 或固定错误页，避免未知域名落到真实业务。HTTPS 多站点还要确保证书覆盖对应域名。

```nginx
server { # 定义 API 站点
    listen 80; # 监听 HTTP
    server_name api.example.com; # 匹配 API 域名
    location / { proxy_pass http://127.0.0.1:8080; } # 转发 API 后端
} # 结束 API 站点

server { # 定义默认站点
    listen 80 default_server; # 作为默认入口
    server_name _; # 匹配未知域名
    return 444; # 直接关闭连接
} # 结束默认站点
```

预期效果：API 域名进入业务后端，未知域名不会误入业务站点。

### ⚠️ 常见坑

- **坑 1：多个 server_name 重复** — 实际命中可能不符合预期，应检查配置合并结果。
- **坑 2：默认站点暴露业务** — 未绑定域名也能访问服务，会增加扫描风险。
- **坑 3：证书和域名不匹配** — 浏览器会报证书错误，自动化续期也可能失败。

### 进阶说明

选型指南：少量站点可以手写 server 块；大量租户站点应模板化生成配置并自动检查；K8S 环境通常用 Ingress Host 规则表达同样的多域名路由。

## ✅ 你已经学会了什么

- [ ] 我能说明 Nginx 在 Java Web 系统中的入口、代理和静态资源职责。
- [ ] 我能区分正向代理和反向代理。
- [ ] 我能写出最小反向代理配置并传递真实客户端信息。
- [ ] 我能配置 upstream 进行基础负载均衡，并理解轮询、权重和会话问题。
- [ ] 我掌握 `nginx -t`、`reload`、`status` 和日志查看命令。
- [ ] 我理解 main、events、http、server、location 的配置层级。
- [ ] 我能用 Nginx 做动静分离并避免缓存和路径错误。
- [ ] 我知道 Nginx 集群需要统一配置、证书同步和健康检查。
- [ ] 我能对比 HAProxy、Apache 和 Nginx 的适用场景。
- [ ] 我能解释 location 匹配优先级，避免路径误转发。
- [ ] 我能配置 HTTPS/TLS 终止，并知道证书和协议头的注意点。
- [ ] 我能通过访问日志和错误日志定位入口层问题。
- [ ] 我能为静态资源配置 gzip 和缓存头。
- [ ] 我能使用 Nginx 做入口粗粒度限流。
- [ ] 我能配置 upstream 超时和失败切换，并理解非幂等请求重试风险。
- [ ] 我能用 Nginx 做基础访问控制，减少内部接口暴露。
- [ ] 我能用权重或条件路由支持后端灰度发布。
- [ ] 我能配置请求跳转和内部重写，并区分 301、302 和 rewrite。
- [ ] 我能为前端单页应用配置 try_files，同时避免 API 被首页吞掉。
- [ ] 我能为上传下载接口设置大小、超时和静态文件策略。
- [ ] 我能正确代理 WebSocket 长连接。
- [ ] 我能判断哪些 HTTP 响应适合使用 Nginx 代理缓存。
- [ ] 我能添加基础安全响应头，并理解 CSP 的风险。
- [ ] 我能配置 CORS 白名单和预检请求。
- [ ] 我能说明 HTTP/2 在 Nginx 入口层的作用。
- [ ] 我能用 server_name 区分多域名站点，并配置安全默认站点。

## 📚 延伸阅读

- 想深入了解：搜索 "Nginx official beginner guide"
- 想深入了解：搜索 "Nginx reverse proxy documentation"
- 想深入了解：搜索 "HAProxy configuration manual"
- 相关知识点：Linux 服务管理（见 23）、计算机网络 HTTP（见 12）
