# Linux系统管理、Shell与VIM（Linux System Administration, Shell and Vim）

> 📌 **适用版本**：Linux 通用；命令以 Ubuntu 22.04+/CentOS 7+/Rocky Linux 9+ 常见环境为参考，发行版差异会标注。
> 🎯 **学习优先级**：必学：Java 服务部署、日志排查、进程诊断、网络连通性和自动化脚本都离不开 Linux 基础。
> 📖 **前置要求**：建议先看 10_操作系统进程线程与内存基础.md；需要理解进程、文件、端口、内存和网络的基础概念。

---

## 1. 系统安装（System Installation）

> 💡 **为什么需要系统安装？**

Java 开发者不一定每天装系统，但必须理解服务器从操作系统到运行环境的基础结构。线上服务出现“本地正常、服务器异常”时，发行版、CPU 架构、磁盘分区、用户权限和软件源都会影响排查方向。

### 怎么用

入门时建议用虚拟机或云服务器，不要直接折腾生产机器。常见发行版（Distribution）包括 Ubuntu、Debian、CentOS、Rocky Linux、AlmaLinux。Ubuntu 软件包新，资料多；Rocky/Alma 更接近传统企业 CentOS 生态；CentOS 7 已接近维护尾声，新环境不建议作为首选。

安装时重点关注五件事：CPU 架构是否为 x86_64 或 arm64；磁盘是否有足够空间；网络是否能访问软件源；是否创建普通用户；是否开启 SSH。补充来源：对照 Ubuntu Server Guide、Red Hat Enterprise Linux 文档和常见 Linux 入门大纲补充发行版选择、SSH 和虚拟机实践。

### 试一试

```bash
# 示例：查看当前系统基本信息
uname -m # 查看 CPU 架构，预期如 x86_64
cat /etc/os-release # 查看发行版信息
hostnamectl # 查看主机名和系统摘要
# 预期效果：能看到发行版名称、版本号和内核版本
```

### ⚠️ 常见坑

- **坑 1：把发行版差异当 Linux 差异** — `apt` 和 `dnf` 不同不代表命令全不同；正确做法是区分内核、发行版和包管理器。
- **坑 2：直接用 root 日常操作** — 误操作影响范围大；正确做法是创建普通用户，必要时使用 `sudo`。
- **坑 3：忽略系统架构** — arm64 服务器上下载 x86_64 软件会运行失败；正确做法是先确认 `uname -m`。

## 2. 环境变量（Environment Variable）

> 💡 **为什么需要环境变量？**

Java、Maven、数据库客户端和应用配置经常依赖环境变量（Environment Variable）。例如 `JAVA_HOME` 指向 JDK 目录，`PATH` 决定输入 `java` 时系统去哪里找可执行文件。

### 怎么用

临时变量只在当前 Shell 会话有效：`export APP_ENV=dev`。用户级变量通常写入 `~/.bashrc` 或 `~/.profile`；系统级变量可写入 `/etc/profile` 或 `/etc/environment`，但要谨慎，因为会影响所有用户。

查看变量用 `echo $PATH`，查找命令位置用 `which java` 或 `command -v java`。修改 `PATH` 时要追加，不要覆盖：`export PATH="$JAVA_HOME/bin:$PATH"`。

### 试一试

```bash
# 示例：创建临时环境变量
export APP_ENV=dev # 设置当前会话变量
echo "$APP_ENV" # 输出：dev
command -v java # 查看 java 命令路径
echo "$PATH" # 输出包含多个命令搜索目录
```

### ⚠️ 常见坑

- **坑 1：修改配置后不重新加载** — 当前终端不生效；正确做法是 `source ~/.bashrc` 或重新登录。
- **坑 2：覆盖 PATH** — 基础命令可能找不到；正确做法是追加已有 `$PATH`。
- **坑 3：把敏感配置写进仓库** — 密钥泄露风险高；正确做法是用环境变量、密钥管理或部署平台配置。

## 3. 文件管理与常用命令（File Management and Common Commands）

> 💡 **为什么需要文件管理？**

部署 Java 服务时要上传 jar 包、查看配置、检索日志、修改权限和清理临时文件。不会文件管理命令，就无法高效定位“文件在哪里、内容是什么、谁能访问”。

### 怎么用

常用命令按场景记：定位位置用 `pwd`、`ls`、`find`；查看内容用 `cat`、`less`、`head`、`tail`；复制移动用 `cp`、`mv`；权限用 `chmod`、`chown`；压缩用 `tar`、`gzip`；检索文本优先 `grep`，大项目可安装 `ripgrep` 的 `rg`。

Linux 文件权限由读（read）、写（write）、执行（execute）构成，分别作用于所有者、所属组和其他用户。`chmod 640 app.log` 表示所有者可读写，组可读，其他人无权限。

### 试一试

```bash
# 示例：创建并查看文件
mkdir -p demo/logs # 创建多级目录
printf "hello\nerror\n" > demo/logs/app.log # 写入两行日志
tail -n 1 demo/logs/app.log # 输出：error
grep "error" demo/logs/app.log # 输出包含 error 的行
ls -l demo/logs/app.log # 查看文件权限和大小
```

### ⚠️ 常见坑

- **坑 1：用 `rm -rf` 清理不确认路径** — 可能删除重要目录；正确做法是先 `pwd`、`ls`、必要时用绝对路径确认。
- **坑 2：给所有文件 `chmod 777`** — 权限过大带来安全风险；正确做法是按最小权限设置。
- **坑 3：用 `cat` 打开巨大日志** — 终端卡住；正确做法是用 `less`、`tail` 或按关键字过滤。

## 4. 用户管理（User Management）

> 💡 **为什么需要用户管理？**

生产服务器通常不允许所有人共用 root。用户、用户组和 sudo 权限能把部署、查看日志、重启服务等操作限制在合适范围，降低误操作和越权风险。

### 怎么用

查看当前用户用 `whoami`，查看用户身份和组用 `id`。创建用户通常用 `useradd` 或 `adduser`，修改密码用 `passwd`。服务运行账号建议单独创建，例如 `appuser`，只授予读取配置、写日志和运行程序的权限。

`sudo` 允许普通用户以更高权限执行部分命令。修改 sudo 权限要用 `visudo`，它会检查语法，避免配置错误导致无法提权。

### 试一试

```bash
# 示例：查看当前用户身份
whoami # 输出当前用户名
id # 输出 uid、gid 和所属组
groups # 输出当前用户所属用户组
# 预期效果：能确认当前操作身份和权限范围
```

### ⚠️ 常见坑

- **坑 1：服务用 root 运行** — 应用漏洞会扩大为系统权限；正确做法是使用专用低权限用户。
- **坑 2：多人共用同一账号** — 无法审计责任；正确做法是每人独立账号或使用堡垒机。
- **坑 3：直接编辑 sudoers** — 语法错会锁死提权；正确做法是使用 `visudo`。

## 5. 内存管理与磁盘管理（Memory and Disk Management）

> 💡 **为什么需要内存和磁盘管理？**

Java 服务经常因为堆内存不足、系统内存紧张、日志写满磁盘或 inode 耗尽而异常。掌握内存和磁盘命令，能快速判断问题在 JVM、操作系统还是文件系统。

### 怎么用

内存查看常用 `free -h`、`top`、`vmstat`；磁盘容量看 `df -h`，目录占用看 `du -sh *`，块设备看 `lsblk`。Linux 会把空闲内存用于缓存，`free` 中的 `available` 比 `free` 更能反映可用内存。

磁盘问题不只看容量，还要看 inode。小文件太多时，`df -h` 可能没满，但 `df -i` 已满，导致无法创建新文件。日志目录要配置轮转（Log Rotation），避免单个日志无限增长。

### 试一试

```bash
# 示例：查看内存和磁盘
free -h # 查看内存使用，重点看 available
df -h . # 查看当前目录所在磁盘容量
df -i . # 查看当前目录 inode 使用
du -sh . # 查看当前目录总占用
# 预期效果：能判断当前机器内存和磁盘是否紧张
```

### ⚠️ 常见坑

- **坑 1：看到 free 低就以为内存不足** — Linux 会用内存做缓存；正确做法是看 available 和 swap。
- **坑 2：只清理大文件不看 inode** — 小文件过多仍会失败；正确做法是同时检查 `df -h` 和 `df -i`。
- **坑 3：线上随意清空日志** — 排障证据丢失；正确做法是压缩归档或配置 logrotate。

## 6. 进程管理与服务管理（Process and Service Management）

> 💡 **为什么需要进程和服务管理？**

Java 应用上线后就是 Linux 上的一个进程。你需要知道它是否还活着、占多少 CPU、监听哪个端口、如何优雅停止、如何开机自启，这些属于进程管理（Process Management）和服务管理（Service Management）。

### 怎么用

查看进程用 `ps aux`、`top`、`jps`；查端口占用用 `ss -lntp`；终止进程优先发送 `TERM` 信号，例如 `kill <pid>`，不要直接 `kill -9`，因为后者不给应用清理资源机会。

现代 Linux 常用 systemd 管理服务。服务文件通常放在 `/etc/systemd/system/xxx.service`，用 `systemctl start|stop|restart|status` 管理，用 `systemctl enable` 设置开机自启。补充来源：对照 systemd 官方手册和 Linux Foundation 入门材料补充 systemd，因为原路线有“服务管理”但未说明现代服务器主流方式。

### 试一试

```bash
# 示例：查看当前 Shell 进程
echo $$ # 输出当前 Shell 的进程 ID
ps -p $$ -o pid,ppid,comm # 查看当前进程摘要
ss -lnt # 查看 TCP 监听端口
systemctl --version # 查看 systemd 版本
# 预期效果：能看到当前进程、端口列表和 systemd 信息
```

### ⚠️ 常见坑

- **坑 1：端口不通就重启应用** — 可能是防火墙、监听地址或进程未启动；正确做法是先查 `systemctl status` 和 `ss -lntp`。
- **坑 2：滥用 `kill -9`** — 数据可能未刷盘；正确做法是先正常停止服务。
- **坑 3：手工后台运行替代服务管理** — 进程退出无人拉起；正确做法是配置 systemd 或容器编排。

## 7. 网络管理（Network Management）

> 💡 **为什么需要网络管理？**

后端服务依赖数据库、Redis、消息队列和外部接口。请求超时、连接拒绝、DNS 解析失败、端口未监听都需要用 Linux 网络命令定位。

### 怎么用

查看 IP 用 `ip addr`，查看路由用 `ip route`，测试连通用 `ping`，测试端口用 `nc -vz host port` 或 `telnet`，查看 DNS 用 `dig` 或 `nslookup`，查看监听端口用 `ss -lntp`。抓包可以用 `tcpdump`，但生产环境要控制范围和权限。

端口问题按顺序判断：应用是否监听；监听地址是 `127.0.0.1` 还是 `0.0.0.0`；本机防火墙是否放行；云安全组是否放行；对端服务是否可达；DNS 是否解析正确。

### 试一试

```bash
# 示例：检查网络和 DNS
ip addr # 查看本机网卡和 IP
ip route # 查看默认路由
ping -c 2 8.8.8.8 # 测试公网连通
getent hosts example.com # 查询域名解析结果
# 预期效果：能看到 IP、路由、ping 结果和域名对应地址
```

### ⚠️ 常见坑

- **坑 1：只在本机 curl 成功就认为外部可访问** — 服务可能只监听本地地址；正确做法是检查监听地址和防火墙。
- **坑 2：忽略云安全组** — 服务器内防火墙放行但云平台阻断；正确做法是同时检查系统和云网络策略。
- **坑 3：DNS 问题当接口问题排查** — 域名解析失败会表现为连接失败；正确做法是先查解析再查端口。

## 8. 软件包管理与常用环境搭建（Package Management and Environment Setup）

> 💡 **为什么需要软件包管理？**

安装 JDK、Maven、Nginx、MySQL 客户端和诊断工具时，不能每次都手动下载压缩包。软件包管理器（Package Manager）负责安装、升级、卸载和查询软件来源。

### 怎么用

Debian/Ubuntu 使用 `apt`，RHEL/CentOS/Rocky 使用 `yum` 或 `dnf`。安装前先更新索引，安装后确认版本。生产环境要注意软件源、版本锁定和安全更新，不要随便从未知脚本一键安装。

Java 环境搭建常见步骤：安装 JDK，确认 `java -version`；配置 `JAVA_HOME`；安装 Maven；确认 `mvn -version`；创建应用目录和日志目录；使用 systemd 或容器运行服务。

### 试一试

```bash
# 示例：查询软件和 Java 环境
java -version # 查看 JDK 版本
mvn -version # 查看 Maven 版本
apt --version # Ubuntu/Debian 查看 apt 版本
dnf --version # Rocky/RHEL 查看 dnf 版本
# 预期效果：已安装的软件输出版本，未安装则提示命令不存在
```

### ⚠️ 常见坑

- **坑 1：复制网上一键安装脚本直接执行** — 脚本可能改系统配置；正确做法是先阅读脚本内容和来源。
- **坑 2：混用多个 JDK** — `JAVA_HOME` 和 `java` 命令指向不同版本；正确做法是统一 PATH 和版本管理。
- **坑 3：生产环境随意升级包** — 可能引入兼容问题；正确做法是测试环境验证后再升级。

## 9. 日志管理（Log Management）

> 💡 **为什么需要日志管理？**

线上问题往往只能从日志还原现场。Linux 日志包括系统日志、服务日志和应用日志，掌握查看、过滤、跟踪和轮转才能快速定位错误。

### 怎么用

systemd 管理的服务可用 `journalctl -u 服务名` 查看日志，应用文件日志常用 `tail -f` 实时跟踪，用 `grep` 按关键字过滤，用 `awk`、`sed` 做简单抽取。日志文件要按大小或日期轮转，常见工具是 `logrotate`。

排查 Java 服务时，先看应用启动日志，再看系统服务状态，再看最近错误关键字。不要只搜索 `Exception`，还要关注 `ERROR`、`WARN`、超时、拒绝连接和 OOM 等关键词。

### 试一试

```bash
# 示例：创建并过滤日志
printf "INFO started\nERROR failed\n" > app.log # 写入模拟日志
grep "ERROR" app.log # 输出：ERROR failed
tail -n 2 app.log # 查看最后两行
journalctl -n 5 --no-pager # 查看最近 5 条系统日志
# 预期效果：能过滤错误并查看系统最近日志
```

### ⚠️ 常见坑

- **坑 1：日志没有时间和请求 ID** — 无法串联一次请求；正确做法是在应用日志格式中加入时间、线程、traceId。
- **坑 2：日志无限增长** — 磁盘写满导致服务异常；正确做法是配置轮转和保留天数。
- **坑 3：把敏感数据写日志** — 合规和安全风险高；正确做法是脱敏密码、Token、身份证号等字段。

## 10. Linux 内核（Linux Kernel）

> 💡 **为什么需要了解 Linux 内核？**

Java 开发者不需要一开始研究内核源码，但需要知道内核（Kernel）负责进程调度、内存管理、文件系统、网络协议栈和系统调用。很多性能问题最终会落到“应用如何使用操作系统资源”。

### 怎么用

查看内核版本用 `uname -r`。应用通过系统调用（System Call）请求内核服务，例如读文件、创建进程、打开网络连接。容器技术也依赖内核能力，如命名空间（Namespace）和控制组（cgroup）。

理解内核有助于解释常见现象：CPU 高可能是用户态计算，也可能是内核态网络或 IO；文件句柄耗尽会导致无法建立连接；cgroup 限制会让容器里的 Java 进程看到不同资源上限。

### 试一试

```bash
# 示例：查看内核和资源限制
uname -r # 输出内核版本
ulimit -n # 查看当前进程最大打开文件数
cat /proc/cpuinfo | head -n 5 # 查看 CPU 信息前几行
cat /proc/meminfo | head -n 5 # 查看内存信息前几行
# 预期效果：能看到内核版本、文件句柄限制和硬件摘要
```

### ⚠️ 常见坑

- **坑 1：把内核参数当万能优化** — 盲调参数可能更糟；正确做法是先定位瓶颈再调整。
- **坑 2：忽略文件句柄限制** — 高并发连接会失败；正确做法是检查 `ulimit -n` 和服务配置。
- **坑 3：容器里按物理机资源估算 JVM** — 容器有 cgroup 限制；正确做法是确认容器资源上限。

## 11. Shell 脚本编程（Shell Scripting）

> 💡 **为什么需要 Shell？**

重复部署、批量查看日志、健康检查和临时数据处理都适合用 Shell 脚本（Shell Script）自动化。不会 Shell，就会把大量时间花在重复手敲命令上。

### 怎么用

Shell 脚本通常以 shebang 开头，例如 `#!/usr/bin/env bash`。变量赋值不能在等号两侧加空格；引用变量建议加双引号；条件判断用 `if`；循环用 `for` 或 `while`；脚本开头可加 `set -euo pipefail` 提高失败可见性。

Bash 适合胶水脚本，不适合写复杂业务。超过几十行、需要复杂数据结构或跨平台时，可以考虑 Python、Go 或 Java 工具程序。

### 试一试

```bash
# 示例：最小健康检查脚本，保存为 check.sh
#!/usr/bin/env bash # 使用环境中的 bash
set -euo pipefail # 遇到错误、未定义变量或管道失败就退出
url="http://example.com" # 定义待检查地址
code=$(curl -o /dev/null -s -w "%{http_code}" "$url") # 获取 HTTP 状态码
echo "status=$code" # 输出：status=200
```

预期效果：执行 `bash check.sh` 后输出 `status=200` 或实际 HTTP 状态码。

### ⚠️ 常见坑

- **坑 1：变量不加引号** — 路径有空格或为空时脚本异常；正确做法是写 `"$name"`。
- **坑 2：忽略命令失败** — 后续步骤继续执行造成更大问题；正确做法是使用 `set -e` 并显式处理可接受失败。
- **坑 3：把复杂业务塞进 Shell** — 可读性和测试性差；正确做法是 Shell 做编排，复杂逻辑交给更合适语言。

## 12. VIM 的使用（Vim）

> 💡 **为什么需要 VIM？**

服务器上不一定有图形界面或 IDE，但通常有 Vim（Vi Improved）或 vi。会用 Vim 能在 SSH 环境中快速查看和修改配置文件，尤其是临时修复 systemd、Nginx、环境变量和脚本时。

### 怎么用

Vim 最重要的是模式（Mode）。普通模式用于移动和命令，按 `i` 进入插入模式编辑，按 `Esc` 回到普通模式，输入 `:wq` 保存退出，`:q!` 放弃退出。搜索用 `/keyword`，下一处按 `n`，删除一行按 `dd`，复制一行按 `yy`，粘贴按 `p`。

初学者先记住安全退出：不知道怎么处理时按 `Esc`，再输入 `:q!`。修改配置前最好复制备份，避免误改后无法恢复。

### 试一试

```bash
# 示例：用 Vim 打开临时文件
printf "server.port=8080\n" > app.conf # 创建配置文件
vim app.conf # 打开文件后按 i 编辑，Esc 后输入 :wq 保存
cat app.conf # 查看修改后的内容
# 预期效果：文件内容按你在 Vim 中的编辑结果变化
```

### ⚠️ 常见坑

- **坑 1：不知道当前模式** — 输入的字符变成命令或命令变成文本；正确做法是按 `Esc` 回普通模式再操作。
- **坑 2：不会退出 Vim** — 卡在编辑器里；正确做法是 `Esc` 后使用 `:wq` 或 `:q!`。
- **坑 3：直接改生产配置无备份** — 回滚困难；正确做法是先复制文件或用配置管理工具。

### 进阶说明

Vim 可配置语法高亮、行号、搜索高亮和插件，但服务器应保持轻量。复杂开发仍建议在本地 IDE 完成，服务器上只做必要查看和小修改。

## 13. SSH 远程登录与文件传输（Secure Shell）

> 💡 **为什么需要 SSH？**

绝大多数 Java 服务运行在远程 Linux 服务器或云主机上，开发者需要通过 SSH（Secure Shell，安全外壳协议）登录、上传配置、查看日志和执行部署命令。不会 SSH，就无法安全地进入服务器，也容易把密码、私钥和主机指纹处理错。

### 怎么用

SSH 登录基本格式是 `ssh user@host`。首次连接时客户端会提示确认主机指纹（Host Key），用于防止连接到伪造服务器。推荐使用密钥登录：本地生成密钥对，把公钥放到服务器 `~/.ssh/authorized_keys`，私钥保存在本机并设置权限。文件传输可以用 `scp`，大量同步可以用 `rsync`。

生产环境不要共享同一个私钥，也不要把私钥提交到 Git 仓库。服务器应关闭 root 密码登录，限制允许登录的用户，必要时使用堡垒机、MFA 和审计。补充来源：对照 OpenSSH 官方手册、Ubuntu Server Guide 和常见 Linux 运维入门大纲补充本节，因为原路线写了系统安装和网络管理，但没有说明远程登录这一必经入口。

### 试一试

```bash
# 示例：生成并查看 SSH 公钥
ssh-keygen -t ed25519 -C "dev@example.com" # 生成 ed25519 密钥
ls -l ~/.ssh # 查看 SSH 目录文件
cat ~/.ssh/id_ed25519.pub # 输出公钥内容
ssh -V # 查看 OpenSSH 客户端版本
# 预期效果：生成私钥 id_ed25519 和公钥 id_ed25519.pub
```

### ⚠️ 常见坑

- **坑 1：把私钥发给别人或提交仓库** — 等同交出服务器入口；正确做法是只分发公钥，私钥本地保存。
- **坑 2：忽略主机指纹变化** — 可能遭遇中间人攻击，也可能是服务器重装；正确做法是向管理员确认后再更新 known_hosts。
- **坑 3：私钥权限过宽** — SSH 客户端会拒绝使用；正确做法是 `chmod 600 ~/.ssh/id_ed25519`。

### 进阶说明

SSH 配置可以写入 `~/.ssh/config`，为常用服务器设置别名、用户名、端口和密钥路径。团队环境中，更推荐通过堡垒机或云厂商会话管理进入生产服务器。

## 14. 防火墙与端口暴露（Firewall and Port Exposure）

> 💡 **为什么需要防火墙与端口暴露？**

Java 应用启动成功不等于外部能访问。端口可能只监听本地地址，也可能被 Linux 防火墙、云安全组、公司网络策略或容器端口映射阻断。理解防火墙（Firewall）和端口暴露能让你按层排查网络问题。

### 怎么用

先确认应用监听：`ss -lntp` 看端口和监听地址。`127.0.0.1:8080` 只允许本机访问，`0.0.0.0:8080` 表示所有网卡可接收。再检查本机防火墙：Ubuntu 常见 `ufw`，RHEL/Rocky 常见 `firewalld`。云服务器还要检查安全组入站规则。

开放端口要遵循最小暴露原则。管理端口、数据库端口、Redis 端口不应直接暴露公网；Web 服务通常只开放 80/443，由 Nginx 反向代理到内部应用端口。补充来源：对照 firewalld、UFW 文档和云服务器安全组入门说明补充本节。

### 试一试

```bash
# 示例：检查端口和防火墙状态
ss -lnt # 查看 TCP 监听端口
ip addr | head -n 10 # 查看本机 IP 信息
sudo ufw status # Ubuntu 查看 UFW 状态
sudo firewall-cmd --state # RHEL/Rocky 查看 firewalld 状态
# 预期效果：能判断端口是否监听以及常见防火墙是否启用
```

### ⚠️ 常见坑

- **坑 1：只检查 Java 日志不查监听地址** — 应用可能只绑定 localhost；正确做法是查看 `server.address` 和 `ss` 输出。
- **坑 2：直接暴露数据库端口到公网** — 风险极高；正确做法是内网访问、白名单或 VPN。
- **坑 3：忘记云安全组** — 本机放行仍无法访问；正确做法是同时检查云平台入站规则。

### 进阶说明

容器环境还要检查端口映射，例如 Docker 的 `-p 8080:8080`。Kubernetes 环境则通过 Service、Ingress 和 NetworkPolicy 控制暴露方式。

## 15. 定时任务（Cron Job）

> 💡 **为什么需要定时任务？**

服务器上经常需要定期清理临时文件、轮转备份、拉取报表、检查服务健康或触发轻量脚本。Cron 是 Linux 常见定时任务工具，适合简单、稳定、单机级别的周期任务。

### 怎么用

用户级定时任务用 `crontab -e` 编辑，`crontab -l` 查看。表达式通常是 `分 时 日 月 周 命令`。例如 `0 2 * * * /opt/app/backup.sh` 表示每天凌晨 2 点执行备份脚本。脚本中要写绝对路径，因为 cron 的环境变量比交互式 Shell 少很多。

Cron 适合简单任务，不适合复杂分布式调度。多实例 Java 系统要避免每台机器同时执行同一任务；这时应使用数据库锁、分布式锁、XXL-JOB、Quartz 集群或 Kubernetes CronJob。补充来源：对照 Linux crontab 手册和常见任务调度入门大纲补充本节。

### 试一试

```bash
# 示例：查看当前用户定时任务
crontab -l # 查看当前用户 cron 列表
date "+%Y-%m-%d %H:%M:%S" # 输出当前时间
printf 'echo hello\n' > job.sh # 创建简单脚本
chmod +x job.sh # 给脚本增加执行权限
# 预期效果：能查看定时任务并创建可执行脚本
```

### ⚠️ 常见坑

- **坑 1：cron 中命令找不到** — 环境变量不同；正确做法是使用绝对路径或在脚本中设置 PATH。
- **坑 2：没有记录输出日志** — 失败后无从排查；正确做法是把 stdout/stderr 重定向到日志文件。
- **坑 3：多台机器重复执行** — 数据重复处理；正确做法是设计任务互斥或使用集中调度平台。

### 进阶说明

systemd timer 也能做定时任务，并且与 systemd 日志和服务管理集成更好。传统 cron 简单通用，systemd timer 更适合现代 Linux 服务化管理。

## 16. 归档、压缩与备份（Archive, Compression and Backup）

> 💡 **为什么需要归档、压缩与备份？**

部署 Java 服务时，经常要打包日志、备份配置、传输构建产物或保留发布前版本。归档（Archive）把多个文件合成一个文件，压缩（Compression）减少体积，备份（Backup）保证误删、误改或发布失败时可以恢复。

### 怎么用

Linux 常用 `tar` 做归档，配合 gzip 或 xz 压缩。`tar -czf app-log.tar.gz logs/` 表示把 `logs/` 目录归档并 gzip 压缩；`tar -xzf app-log.tar.gz` 表示解压。备份配置文件时建议把时间写进文件名，例如 `app.yml.20260706.bak`，并记录来源路径。

备份要关注可恢复性，而不是只关注“有文件”。重要配置备份后要能找到、能解压、权限正确、版本对应。数据库备份、对象存储备份和跨机房容灾属于更大的主题，但单机 Linux 入门必须先会安全备份文件、日志和部署包。补充来源：对照 GNU tar 手册、Linux 文件系统入门和常见运维备份大纲补充本节。

### 试一试

```bash
# 示例：归档并解压一个日志目录
mkdir -p backup-demo/logs # 创建日志目录
printf "started\n" > backup-demo/logs/app.log # 写入模拟日志
tar -czf app-log.tar.gz backup-demo/logs # 创建 gzip 压缩包
mkdir restore-demo # 创建恢复目录
tar -xzf app-log.tar.gz -C restore-demo # 解压到恢复目录
cat restore-demo/backup-demo/logs/app.log # 输出：started
```

### ⚠️ 常见坑

- **坑 1：只备份不验证恢复** — 真出事时发现压缩包损坏；正确做法是定期抽样解压验证。
- **坑 2：备份文件名无时间和来源** — 无法判断版本；正确做法是包含日期、服务名和环境。
- **坑 3：把备份放在同一块快满磁盘** — 磁盘故障或写满时一起失效；正确做法是重要备份放到独立存储。

### 进阶说明

生产备份应有保留策略，例如保留最近 7 天每日备份、最近 4 周每周备份。涉及数据库时，备份还要考虑一致性、binlog、恢复点目标和演练。

## 17. 文本处理命令（Text Processing Commands）

> 💡 **为什么需要文本处理命令？**

Linux 排障经常面对大日志、配置文件和命令输出。只会打开文件逐行看，效率很低；掌握 `grep`、`sed`、`awk`、`sort`、`uniq`、`wc` 等文本处理命令，可以快速统计错误、提取字段和定位异常。

### 怎么用

`grep` 用于按关键字过滤，`sed` 适合按行替换和截取，`awk` 适合按列处理，`sort` 排序，`uniq -c` 统计相邻重复行，`wc -l` 统计行数。处理日志时常用管道（Pipeline）把多个命令串起来，例如先过滤 ERROR，再提取接口路径，再统计出现次数。

补充来源：对照 GNU grep、sed、awk 文档和 Linux 命令行入门大纲补充本节。原路线写了“常用命令”，但没有单独说明文本处理；对 Java 后端来说，这正是线上日志分析最常用的一组能力。

### 试一试

```bash
# 示例：统计错误接口次数
printf "ERROR /pay\nINFO /home\nERROR /pay\nERROR /order\n" > access.log # 写入模拟日志
grep "ERROR" access.log # 过滤错误行
awk '{print $2}' access.log # 提取第二列接口路径
grep "ERROR" access.log | awk '{print $2}' | sort | uniq -c # 统计错误接口次数
# 预期输出：/pay 出现 2 次，/order 出现 1 次
```

### ⚠️ 常见坑

- **坑 1：直接在原文件上 sed 替换** — 误改难恢复；正确做法是先输出到新文件或备份。
- **坑 2：awk 字段分隔理解错误** — 默认按空白分隔，CSV 不一定适用；正确做法是用 `-F` 指定分隔符。
- **坑 3：uniq 前不 sort** — 只能统计相邻重复项；正确做法是先排序再 `uniq -c`。

### 进阶说明

文本处理命令适合一次性分析和轻量脚本。复杂日志检索应使用 Elastic Stack、Loki、云日志服务或可观测平台，避免在生产机器上长时间跑高消耗命令。

## 18. ACL 权限补充（Access Control List）

> 💡 **为什么需要 ACL？**

传统 Linux 权限只区分所有者、所属组和其他用户，很多场景够用。但如果一个日志目录需要额外授权给审计用户读取，同时又不想改变所属组，就需要 ACL（Access Control List，访问控制列表）提供更细粒度的权限。

### 怎么用

常用命令是 `getfacl` 和 `setfacl`。`getfacl file` 查看 ACL；`setfacl -m u:alice:r file` 给用户 alice 增加读权限；`setfacl -x u:alice file` 删除该用户的 ACL。补充来源：对照 Linux man-pages 和常见系统管理大纲补充本节，作为文件权限的进阶理解断层。

ACL 适合少量特殊授权，不适合替代清晰的用户组设计。如果大量用户都需要类似权限，优先创建用户组并设置目录组权限。

### 试一试

```bash
# 示例：查看文件 ACL
touch acl-demo.txt # 创建演示文件
getfacl acl-demo.txt # 查看访问控制列表
ls -l acl-demo.txt # 查看传统权限位
# 预期效果：能看到 owner、group 和 other 的权限信息
```

### ⚠️ 常见坑

- **坑 1：只看 `ls -l` 忽略 ACL** — 真实权限可能更复杂；正确做法是权限异常时用 `getfacl`。
- **坑 2：用 ACL 掩盖混乱分组** — 后续难维护；正确做法是优先设计清晰用户组。
- **坑 3：迁移文件时丢 ACL** — 备份恢复后权限变化；正确做法是选择保留 ACL 的归档和同步参数。

### 进阶说明

并非所有文件系统和传输方式都默认完整保留 ACL。做备份和迁移时，要验证权限是否随文件一起恢复。

---

### ✅ 你已经学会了什么

- [ ] 我能识别 Linux 发行版、系统版本、CPU 架构和主机信息。
- [ ] 我能配置和查看环境变量，理解 `JAVA_HOME` 与 `PATH` 的关系。
- [ ] 我能使用文件管理和常用命令查看、检索、复制、移动和授权文件。
- [ ] 我能理解 Linux 用户、用户组、root 和 sudo 的权限边界。
- [ ] 我能用 `free`、`df`、`du` 判断内存和磁盘问题。
- [ ] 我能查看进程、端口和 systemd 服务状态。
- [ ] 我能用网络命令排查 IP、路由、DNS 和端口连通性。
- [ ] 我能区分 `apt`、`dnf/yum` 并搭建常用 Java 运行环境。
- [ ] 我能查看系统日志、应用日志并理解日志轮转的重要性。
- [ ] 我能说明 Linux 内核负责的核心能力和对 Java 服务的影响。
- [ ] 我能编写最小 Shell 脚本完成健康检查。
- [ ] 我能用 Vim 打开、编辑、搜索、保存和退出文件。
- [ ] 我能使用 SSH 密钥安全登录服务器并理解主机指纹。
- [ ] 我能检查端口监听、防火墙状态和云安全组排查访问问题。
- [ ] 我能编写简单 cron 定时任务并避免环境变量和重复执行问题。
- [ ] 我能用 tar 归档压缩日志和配置，并理解备份必须验证恢复。
- [ ] 我能用 grep、sed、awk、sort、uniq、wc 处理日志和命令输出。
- [ ] 我能理解 ACL 与传统用户/组/其他权限的区别。

### 📚 延伸阅读

- 想深入了解：搜索 "Linux Foundation Introduction to Linux"
- 想深入了解：搜索 "Ubuntu Server Guide official"
- 想深入了解：搜索 "systemd manual journalctl systemctl"
- 想深入了解：搜索 "GNU Bash manual"
- 想深入了解：搜索 "Vim user manual"
- 想深入了解：搜索 "OpenSSH manual"
- 想深入了解：搜索 "crontab manual"
- 想深入了解：搜索 "GNU tar manual"
- 想深入了解：搜索 "GNU awk sed grep manual"
- 想深入了解：搜索 "Linux getfacl setfacl manual"
- 相关知识点：操作系统进程、线程、内存管理（见 10_操作系统进程线程与内存基础.md）
