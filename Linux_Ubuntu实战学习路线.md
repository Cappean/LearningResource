# Linux Ubuntu 实战学习路线（Linux Ubuntu Practical Roadmap）

> 📌 **适用版本**：Ubuntu 20.04/22.04/24.04 LTS，Bash 5.x，普通桌面、虚拟机、云服务器均适用。
> 🎯 **学习优先级**：必学：Linux 是开发、部署、排障和云服务器操作的基础能力。
> 📖 **前置要求**：会打开终端；建议在 Ubuntu 虚拟机或测试云主机练习，避免直接操作生产服务器。

---

## 1. Linux 入门与 Windows 对比

> 💡 **为什么需要 Linux 基础？**

真实项目上线后，大多数后端服务、数据库、AI 推理服务、日志采集服务都运行在 Linux 服务器上。即使你平时用 Windows 写代码，也经常需要通过终端登录云服务器、查看日志、安装依赖、排查端口和权限问题。

### 怎么用

Linux 是开源类 Unix 操作系统（Unix-like Operating System）。Linux 内核由 Linus Torvalds 在 1991 年首次发布，后来由全球开源社区持续维护。它支持多用户（Multi-user）、多任务（Multitasking）和跨平台运行，常见于服务器、嵌入式设备、开发工作站、桌面系统、超级计算机和工控设备。

发行版（Distribution）是在 Linux 内核基础上打包系统工具、软件仓库、桌面环境和管理工具形成的完整系统。常见发行版包括 Ubuntu、Red Hat、CentOS、Debian。Ubuntu 源自 Debian，软件包管理使用 APT，适合初学者、开发环境和云服务器；Red Hat Enterprise Linux 偏企业商业支持；CentOS 曾常用于服务器，但传统 CentOS Linux 已停止按旧模式维护，生产环境现在常见替代有 Rocky Linux、AlmaLinux 或 RHEL；Debian 稳定、社区历史长，常用于服务器和基础镜像。

Linux 与 Windows 的差异要放在使用场景里理解：

| 维度 | Windows | Linux |
| --- | --- | --- |
| 是否收费 | 商业闭源系统，主流版本通常需要授权 | 内核开源，多数发行版免费，企业版可能购买服务 |
| 软件与支持 | 桌面软件和游戏生态强，官方支持清晰 | 开源软件丰富，社区支持强，企业发行版有商业支持 |
| 安全性 | 用户基数大，恶意软件目标多 | 权限机制严格，服务端安全实践成熟，但仍需及时更新 |
| 使用习惯 | 图形界面为主 | 命令行和配置文件为主，适合自动化 |
| 可定制性 | 系统组件可定制程度有限 | 内核、服务、桌面、软件源都可深度定制 |
| 应用场景 | 办公、娱乐、桌面消费级应用 | 服务器、嵌入式、开发运维、云计算、AI 部署 |

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/intro  # 创建临时练习目录，不影响系统目录
cd /tmp/linux-roadmap/intro        # 进入练习目录
cat /etc/os-release                # 查看当前发行版信息，预期看到 Ubuntu、VERSION 等字段
uname -a                           # 查看内核与硬件架构，预期看到 Linux、内核版本、x86_64 或 aarch64
pwd                                # 输出当前目录，预期为 /tmp/linux-roadmap/intro
```

### 常见坑

- **坑 1：把 Linux 当成“没有图形界面的 Windows”** — Linux 的核心能力在命令行、权限、服务和文件系统，学习时要把它当服务器操作系统理解。
- **坑 2：认为开源等于没有支持** — Ubuntu、Red Hat 等发行版都有社区或商业支持，生产环境更看重生命周期、补丁和生态。
- **坑 3：混淆内核和发行版** — Linux 严格说是内核，Ubuntu/Debian/Red Hat/CentOS 是发行版。

### 进阶说明

初学者优先选 Ubuntu LTS。LTS（Long Term Support）版本支持周期长，教程多，云厂商镜像完整，遇到问题更容易搜索到答案。

---

## 2. 文件与目录结构：一切皆文件、路径和家目录

> 💡 **为什么需要理解目录结构？**

服务器上没有“此电脑”和盘符概念，日志、配置、程序、用户文件都分布在固定目录里。排查问题时，你要知道 `/etc` 多是配置，`/var/log` 多是日志，`/home` 是普通用户家目录，`/` 是根目录，否则很容易找错文件或误删系统内容。

### 怎么用

Linux 系统中“一切皆文件”（Everything is a file）：普通文本是文件，目录是特殊文件，设备也通过 `/dev` 下的文件表示，软链接也是文件。根目录（Root Directory）是 `/`，所有路径都从根目录展开；家目录（Home Directory）通常是 `/home/用户名`，当前用户的家目录可用 `~` 表示。

路径分两类：

- 绝对路径（Absolute Path）：从 `/` 开始，例如 `/etc/passwd`。
- 相对路径（Relative Path）：从当前目录开始，例如 `./logs/app.log` 或 `../backup`。

常见目录建议先记住这些：

| 目录 | 场景 |
| --- | --- |
| `/bin`、`/usr/bin` | 常用命令所在位置 |
| `/etc` | 系统和服务配置 |
| `/home` | 普通用户家目录 |
| `/root` | root 用户家目录 |
| `/var/log` | 系统和服务日志 |
| `/tmp` | 临时文件，适合练习 |
| `/opt` | 第三方软件或手动部署目录 |
| `/dev` | 设备文件 |

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/path/project/logs  # 创建多层练习目录
cd /tmp/linux-roadmap/path/project             # 进入项目目录
pwd                                            # 预期输出 /tmp/linux-roadmap/path/project
echo "$HOME"                                   # 查看当前用户家目录，预期类似 /home/ubuntu
ls /                                           # 查看根目录，预期看到 etc、home、tmp、usr、var 等
touch logs/app.log                             # 创建一个空日志文件
ls -l logs/app.log                             # 查看文件属性，预期首位为 -，表示普通文件
```

### 常见坑

- **坑 1：把 `/` 当成 Windows 的某个盘** — Linux 没有 C/D 盘概念，所有挂载点都在同一棵目录树下。
- **坑 2：在系统目录随意练习** — 初学练习放在 `/tmp/linux-roadmap`，不要在 `/etc`、`/usr`、`/var` 下随意创建或删除。
- **坑 3：不知道软链接路径会影响 `pwd`** — 进入软链接目录后，`pwd` 可能显示逻辑路径；用 `cd -P` 可以进入真实物理路径。

### 进阶说明

部署系统常用“软链接发布目录”：实际版本放在 `/opt/app/releases/版本号`，线上入口是 `/opt/app/current` 软链接。切换版本时改软链接即可，比复制覆盖目录更容易回滚。

---

## 3. 远程登录：SSH、工具和操作风险

> 💡 **为什么需要远程登录？**

真实服务器和云服务器通常放在机房或云厂商环境里，开发者不会坐在服务器前操作。你需要通过远程登录进入服务器，完成部署、查看日志、重启服务等动作。

### 怎么用

远程登录常用 SSH（Secure Shell）。原教程保留的工具有 Xshell、SSH Secure Shell、SecureCRT、FinalShell，它们本质上都是帮助你建立 SSH 会话的客户端。命令行也可以直接使用 `ssh 用户名@服务器IP` 登录。

SSH 常见认证方式：

- 密码登录：输入服务器用户密码，简单但容易被暴力破解，生产环境通常限制来源 IP 或关闭密码登录。
- 密钥登录：本地保存私钥（Private Key），服务器保存公钥（Public Key）。公钥可以放到服务器，私钥不能发给别人、不能上传到仓库。

远程操作风险很高：你敲的 `rm`、`chmod`、`kill` 作用在远端服务器，不是本地电脑。执行前要确认主机名、当前路径、当前用户和命令对象。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/ssh       # 创建 SSH 认知练习目录
cd /tmp/linux-roadmap/ssh             # 进入练习目录
hostname                              # 查看当前主机名，预期输出本机主机名
whoami                                # 查看当前用户，预期输出当前登录用户
pwd                                   # 确认当前路径，预期输出 /tmp/linux-roadmap/ssh
echo "ssh user@server_ip" > login.txt # 记录登录命令模板，不真正连接服务器
cat login.txt                         # 预期输出 ssh user@server_ip
```

真正登录时的命令形态如下：

```bash
ssh ubuntu@192.0.2.10                 # 使用密码或默认密钥登录，192.0.2.10 是文档示例地址
ssh -i ~/.ssh/id_ed25519 ubuntu@host  # 指定私钥登录，私钥文件必须只给自己读写
```

### 常见坑

- **坑 1：把私钥发给同事或提交到 Git** — 私钥等同于登录身份，泄露后应立即更换密钥并清理服务器授权。
- **坑 2：不知道自己连的是哪台机器** — 登录后先执行 `hostname`、`whoami`、`pwd`，避免在生产机上做测试操作。
- **坑 3：复制网上命令直接执行** — 带有 `sudo`、`rm`、`chmod -R`、`curl | sh` 的命令必须先看懂再执行。

### 进阶说明

生产环境建议禁用 root 直接 SSH 登录，使用普通用户登录后通过 `sudo` 执行必要命令，并结合防火墙、安全组、密钥轮换和审计日志管理风险。

---

## 4. APT 软件包管理与 net-tools

> 💡 **为什么需要 APT？**

在 Ubuntu 上安装 Vim、net-tools、OpenSSH、构建工具时，不应该到处下载安装包。APT（Advanced Packaging Tools）会从软件源解析依赖、下载、安装、升级和卸载软件包，是 Ubuntu 软件管理的标准入口。

### 怎么用

APT 常见流程是：`update -> search/show -> install -> verify -> remove/autoremove`。

- `apt list`：按名称列出软件包。
- `apt search`：搜索软件包描述。
- `apt show`：查看软件包详情。
- `apt install`：安装软件包。
- `apt reinstall`：重新安装软件包。
- `apt remove`：卸载软件包。
- `apt autoremove`：清理自动安装且不再需要的依赖。
- `apt update`：更新本地可用软件包列表，安装前建议先执行。
- `apt upgrade`：升级已安装软件包，不主动删除包。
- `apt full-upgrade`：允许为完成升级而安装或删除包，系统升级时更激进。
- `apt edit-sources`：编辑软件源配置。
- `apt satisfy`：按依赖表达式让系统满足依赖关系。

`net-tools` 是传统网络工具包，提供 `ifconfig` 和 `netstat`。现代 Ubuntu 更常用 `ip addr`、`ip route`、`ss` 替代，但原命令仍常见于旧教程和旧服务器，应该认识。

`-y` 会自动确认安装或卸载，适合脚本，但有风险：你可能没看清将被安装、升级或删除的包。初学手动操作时不要默认加 `-y`。

### 试一试

```bash
sudo apt update                       # 更新软件包列表，预期看到 Hit/Get/Fetched 等信息
apt search net-tools                  # 搜索 net-tools，预期看到 net-tools 包描述
apt show net-tools                    # 查看包详情，预期看到 Version、Depends、Description
sudo apt install net-tools            # 安装传统网络工具包，预期安装或提示已是最新版
ifconfig --version                    # 验证 ifconfig 可用，预期输出 net-tools 版本信息
sudo apt remove net-tools             # 卸载 net-tools，预期提示将移除该包
sudo apt autoremove                   # 清理不再需要的依赖，预期可能无包可清理
```

### 常见坑

- **坑 1：安装失败就重复执行 `install`** — 先 `sudo apt update` 更新索引，再 `apt show` 看包是否存在。
- **坑 2：滥用 `full-upgrade`** — 它可能删除包，生产服务器升级前要看变更列表并准备回滚窗口。
- **坑 3：脚本里随手加 `-y`** — 自动确认会跳过人工检查，卸载命令尤其危险。

### 进阶说明

如果需要补齐手册页，可安装 `manpages` 和 `manpages-dev`。如果修改软件源，优先使用发行版官方源或可信镜像源，避免把不可信 PPA 加到服务器。

---

## 5. 帮助系统与终端快捷键

> 💡 **为什么需要会查帮助？**

Linux 命令参数很多，靠背诵很快会混乱。会用 `man`、`help` 和快捷键，才能在没有教程时自己确认参数含义，减少误操作。

### 怎么用

`man`（Manual Page）查看外部命令、系统调用、库函数和配置文件格式。常见章节：

- 1：用户级日常命令，如 `ls`、`cp`。
- 2：系统调用，如 `write`。
- 3：程序库函数。
- 5：文件格式，如 `/etc/passwd`。
- 8：系统管理员命令，如 `fdisk`。

常用形式：

- `man 命令`：查看默认手册。
- `man 章节 名称`：指定章节，例如 `man 2 write`。
- `man -f 名称`：相当于 `whatis`，查看名称对应哪些章节。
- `man -k 关键词`：相当于 `apropos`，按关键词搜索。
- `sudo apt install manpages manpages-dev`：补齐更多手册页。

`help` 用于 Bash 内建命令（Shell Builtin），例如 `cd` 没有独立可执行文件，应该用 `help cd`。

常用快捷键：

| 快捷键 | 用途 |
| --- | --- |
| `Ctrl+L` | 清屏 |
| `Ctrl+C` | 中断当前前台命令 |
| `Ctrl+Q` | 恢复被 `Ctrl+S` 暂停的终端输出 |
| `Tab` | 命令或路径补全，连续按可显示候选 |
| `↑/↓` | 浏览历史命令 |
| `Ctrl+U` | 清除当前行光标前内容 |

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/help     # 创建练习目录
cd /tmp/linux-roadmap/help           # 进入练习目录
man -f ls                            # 查看 ls 的手册条目，预期看到 ls (1)
man -k "copy files" | head           # 按关键词搜索，预期看到 cp 等相关条目
help cd | head                       # 查看 cd 内建命令帮助，预期显示 cd 的用法
printf '按 Tab 可补全路径，按 Ctrl+L 可清屏\n' # 输出快捷键提示
```

### 常见坑

- **坑 1：用 `man cd` 找不到想要的内容** — `cd` 是 Shell 内建命令，优先用 `help cd`。
- **坑 2：不知道 `write` 有多个含义** — 用 `man -f write` 看章节，再用 `man 2 write` 指定系统调用版本。
- **坑 3：把 `Ctrl+C` 当成复制** — Linux 终端里 `Ctrl+C` 是中断命令，复制通常用终端菜单或 `Ctrl+Shift+C`。

### 进阶说明

排障时优先查本机手册，因为不同发行版和版本的命令参数可能不同。本机 `man` 比随机博客更贴近当前环境。

---

## 6. 文件目录命令：从项目目录到日志文件

> 💡 **为什么需要文件目录命令？**

开发和运维最常见的动作就是进入目录、创建配置、复制备份、移动文件、查看日志和删除临时文件。掌握这些命令后，你才能在没有图形界面的服务器上完成日常工作。

### 怎么用

常用命令按场景理解：

- 定位：`pwd` 显示当前绝对路径。
- 查看：`ls -a` 看隐藏文件，`ls -l` 看权限和大小，`ls -R` 递归查看，Ubuntu 中 `ll` 通常是 `ls -al` 别名。
- 跳转：`cd /绝对路径`、`cd 相对路径`、`cd` 或 `cd ~` 回家目录、`cd -` 回上次目录、`cd ..` 回上级、`cd -P` 进入软链接真实物理路径。
- 创建：`mkdir -p` 创建多级目录，`touch` 创建空文件或更新时间戳。
- 复制移动：`cp` 复制文件，`cp -r` 复制目录，`mv` 移动或重命名。
- 删除：`rm -r` 递归删除目录，`rm -f` 强制删除，`rm -v` 显示删除过程。
- 查看内容：`cat -n` 显示小文件并带行号，`tail -n` 看尾部，`tail -F` 持续跟踪追加内容。
- 输出：`echo -e` 支持 `\n` 换行、`\t` 制表符、`\\` 反斜线。
- 重定向：`>` 覆盖写入，`>>` 追加写入。
- 链接：`ln -s` 创建软链接，`unlink` 删除链接。
- 历史：`history` 查看执行过的命令。

`rm -r`、`rm -f`、`rm -rf` 都有不可恢复风险。示例只放在 `/tmp/linux-roadmap`，禁止对 `/`、`~`、`/etc`、`/usr`、`/var` 等系统或个人目录演示。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/files/app/logs      # 创建项目日志目录
cd /tmp/linux-roadmap/files/app                 # 进入项目目录
pwd                                             # 预期输出 /tmp/linux-roadmap/files/app
touch logs/app.log                              # 创建日志文件
echo -e "INFO\tstart\nERROR\tport busy" > logs/app.log  # 覆盖写入两行日志
echo -e "INFO\tretry" >> logs/app.log           # 追加一行日志
cat -n logs/app.log                             # 带行号查看，预期 3 行
tail -n 2 logs/app.log                          # 查看最后 2 行，预期看到 ERROR 和 retry
cp logs/app.log logs/app.log.bak                # 复制日志备份
mv logs/app.log.bak logs/app-2026.log           # 重命名备份文件
ls -al logs                                     # 查看日志目录详情，预期看到两个文件
find . -name "*.log"                            # 查找 .log 文件，预期列出日志文件
history | tail -n 5                             # 查看最近 5 条历史命令
rm -v logs/app-2026.log                         # 删除临时备份，预期显示 removed
```

### 常见坑

- **坑 1：`>` 和 `>>` 混用** — `>` 会清空原文件再写入，追加日志必须用 `>>`。
- **坑 2：用 `cat` 看超大日志** — 大文件会刷屏，日志场景优先用 `tail -n`、`tail -F`、`grep -n`。
- **坑 3：`rm -rf` 路径写错** — 删除不可恢复，执行前先 `pwd` 和 `ls` 确认，只在临时目录练习。

### 进阶说明

日志查看的典型组合是 `tail -F app.log` 持续观察新日志，再用 `grep -n "ERROR" app.log` 定位错误行。`tail -F` 比 `tail -f` 更适合日志轮转场景，因为文件被重建后仍会继续跟踪文件名。

---

## 7. 软链接发布目录：ln -s、unlink 和 cd -P

> 💡 **为什么需要软链接？**

发布应用时，如果每次都覆盖线上目录，一旦失败很难回滚。把不同版本放到独立目录，再用软链接指向当前版本，可以快速切换发布版本。

### 怎么用

软链接（Symbolic Link）类似 Windows 快捷方式，链接文件保存的是目标路径。`ln -s 原文件或目录 链接名` 创建软链接；`unlink 链接名` 删除软链接本身；`rm 链接名` 也能删除链接，但删除目录软链接时要避免在链接名后面加 `/`，否则可能作用到目标目录内容。

通过 `ls -l` 或 `ll` 查看时，软链接首位是 `l`，并显示 `链接名 -> 目标`。进入软链接目录后，用 `cd -P` 可以切到真实物理路径。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/releases/app-v1      # 创建版本 v1
mkdir -p /tmp/linux-roadmap/releases/app-v2      # 创建版本 v2
echo "version=1" > /tmp/linux-roadmap/releases/app-v1/config.txt  # 写入 v1 配置
echo "version=2" > /tmp/linux-roadmap/releases/app-v2/config.txt  # 写入 v2 配置
ln -sfn /tmp/linux-roadmap/releases/app-v1 /tmp/linux-roadmap/current # current 指向 v1
cat /tmp/linux-roadmap/current/config.txt        # 预期输出 version=1
ln -sfn /tmp/linux-roadmap/releases/app-v2 /tmp/linux-roadmap/current # 切换到 v2
cat /tmp/linux-roadmap/current/config.txt        # 预期输出 version=2
ls -l /tmp/linux-roadmap/current                 # 预期显示 current -> app-v2
unlink /tmp/linux-roadmap/current                # 删除软链接，不删除 app-v2 目标目录
ls /tmp/linux-roadmap/releases                   # 预期 app-v1 和 app-v2 仍存在
```

### 常见坑

- **坑 1：以为删除软链接会删除目标** — `unlink current` 只删链接，目标目录还在。
- **坑 2：删除目录软链接时加斜杠** — `rm current/` 可能进入目标目录语义，删除前先 `ls -l current`。
- **坑 3：相对软链接迁移后失效** — 发布目录中常用绝对路径软链接，减少工作目录变化带来的问题。

### 进阶说明

`ln -sfn` 常用于发布切换：`-s` 创建软链接，`-f` 覆盖已有目标，`-n` 把已有链接当作普通链接处理。生产环境执行前要先确认目标版本目录完整。

---

## 8. Vim 编辑器：三种模式和常用操作

> 💡 **为什么需要 Vim？**

很多服务器没有图形编辑器，修改配置、查看脚本、临时调整环境变量时经常只能使用终端编辑器。Vim 是 Vi 的增强版本，和 Vi 兼容，几乎所有 Linux 服务器都能安装或找到类似工具。

### 怎么用

安装 Vim：

```bash
sudo apt install vim                  # 安装 vim，预期安装成功或提示已是最新版
```

练习前可复制系统配置作为样本，不直接编辑原文件：

```bash
mkdir -p /tmp/linux-roadmap/vim       # 创建 Vim 练习目录
cd /tmp/linux-roadmap/vim             # 进入练习目录
cp /etc/profile ./profile.practice    # 复制样本文件，预期生成 profile.practice
```

Vim 有三种核心模式：

- 一般模式（Normal Mode）：打开文件默认进入，用于移动、复制、删除、撤销。
- 编辑模式（Insert Mode）：按 `i/a/o/I/A/O` 进入，用于输入文本，按 `Esc` 返回一般模式。
- 命令模式（Command-line Mode）：在一般模式输入 `:`、`/` 进入，用于保存、退出、搜索、替换、设置行号。

一般模式常用键：

| 操作 | 用途 |
| --- | --- |
| `yy` | 复制当前行 |
| `y数字y` | 从当前行开始复制多行 |
| `p` | 粘贴 |
| `u` | 撤销 |
| `dd` | 删除当前行 |
| `d数字d` | 删除多行 |
| `x` | 删除当前光标字符，相当于 Del |
| `X` | 删除光标前字符，相当于 Backspace |
| `yw` | 复制一个词 |
| `dw` | 删除一个词 |
| `^` | 到行首 |
| `$` | 到行尾 |
| `gg` 或 `1G` | 到文件开头 |
| `G` | 到文件末尾 |
| `数字G` | 到指定行 |

编辑模式入口：

| 操作 | 用途 |
| --- | --- |
| `i` | 在光标前插入 |
| `a` | 在光标后插入 |
| `o` | 在下一行新开一行 |
| `I` | 到行首插入 |
| `A` | 到行尾插入 |
| `O` | 在上一行新开一行 |
| `Esc` | 返回一般模式 |

命令模式：

| 命令 | 用途 |
| --- | --- |
| `:w` | 保存 |
| `:q` | 退出 |
| `:!` | 强制执行，例如 `:q!` |
| `/关键词` | 搜索 |
| `n` / `N` | 下一个 / 上一个匹配 |
| `:noh` | 取消搜索高亮 |
| `:set nu` | 显示行号 |
| `:set nonu` | 关闭行号 |
| `:%s/old/new/g` | 全文替换 |
| `:wq` | 保存退出 |
| `:q!` | 不保存强制退出 |
| `:wq!` | 强制保存退出，通常需要权限支持 |

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/vim              # 创建练习目录
cd /tmp/linux-roadmap/vim                    # 进入练习目录
printf 'server_port=8080\nlog_level=info\n' > app.conf # 准备配置文件
vim app.conf                                 # 打开文件后练习 i、Esc、:set nu、/log、:%s/info/debug/g、:wq
cat app.conf                                 # 退出后查看结果，预期 log_level 可能被改为 debug
```

### 常见坑

- **坑 1：进入编辑模式后不知道怎么退出** — 按 `Esc` 回到一般模式，再输入 `:q` 或 `:wq`。
- **坑 2：没权限保存系统文件** — 普通用户编辑 `/etc` 文件可能无法保存，应该用 `sudoedit` 或提前用 `sudo vim`，但要确认变更。
- **坑 3：把 `:q!` 当保存退出** — `:q!` 会丢弃修改，保存退出是 `:wq`。

### 进阶说明

生产修改配置前先复制备份，例如 `sudo cp /etc/nginx/nginx.conf /etc/nginx/nginx.conf.bak`。Vim 只是编辑器，配置是否正确还要用服务自带的检查命令验证。

---

## 9. 用户、root、sudo 与用户组

> 💡 **为什么需要用户和用户组？**

服务器上不同人、不同服务不能都用 root。普通用户降低误操作风险，用户组便于集中授权，`sudo` 让用户只在需要时临时获得高权限。

### 怎么用

root 是超级用户，拥有系统最高权限。Ubuntu 默认锁定 root，不设置默认密码，这是安全设计：日常用普通用户登录，需要高权限时用 `sudo` 执行单条命令。确实需要 root 密码时可用 `sudo passwd root` 设置；可用 `sudo passwd -l root` 再次锁定，用 `sudo passwd -u root` 解锁。长期启用 root 登录风险高，优先使用 `sudo`。

`su 用户名` 只切换执行身份，不完整加载目标用户环境；`su - 用户名` 会进入目标用户登录环境。退出切换用户用 `exit`。

用户命令：

- `useradd -m 用户名`：创建用户并创建家目录。
- `useradd -g 组名 用户名`：创建用户并指定主组。
- `passwd 用户名`：设置密码。
- `id 用户名`：查看 UID、GID 和组。
- `cat /etc/passwd`：查看用户数据库。
- `userdel 用户名`：删除用户但保留家目录。
- `userdel -r 用户名`：删除用户和家目录。
- `usermod -l 新用户名 老用户名`：改用户名。
- `usermod -d /home/新目录 -m 用户名`：移动家目录。

用户组命令：

- `groupadd 组名`：新增组。
- `groupdel 组名`：删除组。
- `groupmod -n 新组名 老组名`：改组名。
- `usermod -g 组名 用户名`：修改用户主组。
- `cat /etc/group`：查看组数据库。

Ubuntu/Debian 中 `adduser` 与 `useradd` 不同：`useradd` 更底层，默认行为更少；`adduser` 是更友好的交互式封装，会引导设置密码和用户信息。脚本自动化常用 `useradd`，人工创建普通用户常用 `adduser`。

创建普通用户并授权的推荐思路是：创建普通用户，按职责加入必要组；如果确实需要管理权限，再加入 `sudo` 组，而不是长期使用 root。

### 试一试

以下只建议在测试虚拟机运行，用户名使用 `linuxlearn`，结束后会删除。

```bash
sudo groupadd linuxlearn                 # 创建测试组，预期无输出表示成功
sudo useradd -m -g linuxlearn linuxlearn # 创建测试用户并指定主组
sudo passwd linuxlearn                   # 设置测试用户密码，预期提示输入两次新密码
id linuxlearn                            # 查看用户信息，预期看到 uid、gid、linuxlearn
grep '^linuxlearn:' /etc/passwd          # 查看用户记录，预期输出 linuxlearn 开头的行
grep '^linuxlearn:' /etc/group           # 查看组记录，预期输出 linuxlearn 组
sudo usermod -d /home/linuxlearn2 -m linuxlearn # 移动家目录
sudo usermod -l linuxlearn2 linuxlearn   # 修改用户名
id linuxlearn2                           # 预期能看到新用户名信息
sudo userdel -r linuxlearn2              # 删除测试用户和家目录
sudo groupdel linuxlearn                 # 删除测试组
```

root 与 sudo 认知命令：

```bash
whoami                                  # 查看当前用户，预期不是 root
sudo whoami                             # 临时以 root 执行，预期输出 root
su - root                               # 切换到 root 登录环境，需要 root 密码，不建议长期使用
exit                                    # 退出 root 或当前切换用户
```

### 常见坑

- **坑 1：长期用 root 登录** — root 误删、误改影响全系统；Ubuntu 默认锁定 root 有安全原因，优先 `sudo`。
- **坑 2：`userdel` 和 `userdel -r` 混淆** — `-r` 会删除用户家目录和相关文件，删除前必须确认是否要保留数据。
- **坑 3：以为改用户名会自动处理所有文件归属** — 修改用户后要检查家目录、计划任务、服务配置和文件所有者。

### 进阶说明

若要授权某用户使用 sudo，Ubuntu 常见方式是 `sudo usermod -aG sudo 用户名`。注意这里要用 `-aG` 追加附加组，少了 `-a` 可能覆盖用户原有附加组。

---

## 10. 权限：ls -l、chmod、chown、chgrp 联动排查

> 💡 **为什么需要权限排查？**

服务启动失败、脚本无法执行、日志写不进去，很多时候不是代码问题，而是文件属主、属组或权限不对。会看 `ls -l`，再配合 `chmod`、`chown`、`chgrp`，才能定位这类问题。

### 怎么用

`ls -l` 第一列 10 位字符表示文件属性。第 0 位是类型：`-` 普通文件，`d` 目录，`l` 软链接。后 9 位分三组：User（属主）、Group（属组）、Other（其他人），每组三位分别是 `r` 读、`w` 写、`x` 执行。

`r/w/x` 对文件和目录含义不同：

| 权限 | 作用于文件 | 作用于目录 |
| --- | --- | --- |
| `r` | 读取文件内容 | `ls` 查看目录内容 |
| `w` | 修改文件内容 | 在目录内创建、删除、重命名 |
| `x` | 执行脚本或程序 | 进入目录、访问目录下路径 |

`chmod` 改权限：

- 符号方式：`chmod u+x file`、`chmod g+x file`、`chmod u-x,o+x file`。
- 数字方式：`r=4`、`w=2`、`x=1`，例如 `chmod 765 file`。
- 递归方式：`chmod -R 777 dir`。

`chmod -R 777` 高危，只能用于临时实验目录。生产环境应最小权限，例如配置文件 640、脚本 750、目录按属主和服务组授权。

`chown` 改所有者，`chown -R root:root dir` 递归改属主和属组。`chgrp` 只改属组。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/perm/bin        # 创建权限练习目录
cd /tmp/linux-roadmap/perm                  # 进入练习目录
printf '#!/usr/bin/env bash\necho ok\n' > bin/run.sh # 创建脚本文件
ls -l bin/run.sh                            # 预期首位 -，权限中还没有 x
chmod u+x bin/run.sh                        # 给属主增加执行权限
./bin/run.sh                                # 预期输出 ok
chmod g+x bin/run.sh                        # 给属组增加执行权限
chmod u-x,o+x bin/run.sh                    # 去掉属主执行权限，给其他人执行权限
chmod 765 bin/run.sh                        # 设置为 rwxrw-r-x
ls -l bin/run.sh                            # 预期权限类似 -rwxrw-r-x
sudo chown root bin/run.sh                  # 改属主为 root，需要 sudo
sudo chgrp root bin/run.sh                  # 改属组为 root，需要 sudo
sudo chown -R "$USER:$USER" /tmp/linux-roadmap/perm # 改回当前用户，便于清理
```

### 常见坑

- **坑 1：目录没有 `x` 权限** — 即使有 `r`，没有 `x` 也无法进入目录或访问内部文件。
- **坑 2：文件删除看文件权限** — 删除文件取决于所在目录是否有写权限，不只看文件本身。
- **坑 3：用 777 解决一切权限问题** — 777 会让所有用户可读写执行，生产环境可能导致数据泄露或被篡改。

### 进阶说明

权限排查顺序：先 `ls -l` 看文件，再 `ls -ld 目录` 看目录本身；再确认运行服务的用户是谁，最后决定是 `chmod` 调权限，还是 `chown/chgrp` 调归属。不要在没确认服务用户前直接递归改权限。

---

## 11. 搜索、管道与日志定位

> 💡 **为什么需要搜索和管道？**

日志文件、配置目录、用户列表通常很长。你需要用 `find` 找文件，用 `grep -n` 定位关键词，用管道 `|` 把前一个命令的输出交给后一个命令过滤。

### 怎么用

`find [搜索范围] [选项]` 从指定目录递归查找：

- `find ./ -name "*.txt"`：按文件名匹配。
- `find ./ -user "用户名"`：按属主查找。
- `find ./ -size "+200c"`：按大小查找，`+n` 大于，`-n` 小于，`n` 等于；单位可用 `c` 字节、`k` KB、`M` MB、`G` GB。

`grep -n 关键词 文件` 输出匹配行和行号。管道 `|` 表示把前一个命令输出交给后一个命令，例如 `ll | grep -n zx`、`cat passwd | grep -n wu`。实际使用中可直接 `grep -n wu passwd`，少一次 `cat`，但原教程写法需要认识。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/search/logs       # 创建日志目录
cd /tmp/linux-roadmap/search                  # 进入练习目录
printf 'INFO start\nWARN slow query\nERROR port busy\n' > logs/app.log # 创建日志
printf 'user:x:1001:1001::/home/user:/bin/bash\n' > passwd             # 创建模拟 passwd
find ./ -name "*.log"                         # 预期找到 ./logs/app.log
find ./ -size "+20c"                          # 预期找到大于 20 字节的文件
grep -n "ERROR" logs/app.log                  # 预期输出 3:ERROR port busy
find ./ -size "-200c" | grep "app"            # 管道过滤，预期包含 app.log
ls -l | grep -n "passwd"                      # 预期输出 passwd 所在行号
cat passwd | grep -n "user"                   # 原教程写法，预期输出 1:user...
```

### 常见坑

- **坑 1：通配符没加引号** — `find . -name *.log` 可能先被 Shell 展开，建议写 `find . -name "*.log"`。
- **坑 2：在根目录无脑 find** — `find /` 会很慢且权限报错多，先缩小范围。
- **坑 3：日志轮转时只盯旧文件** — 运行服务日志建议用 `tail -F`，定位历史错误用 `grep -n`。

### 进阶说明

日志实战常用组合：

```bash
tail -n 100 /var/log/syslog | grep -n "error" # 查看最近 100 行并定位 error，预期输出匹配行
tail -F logs/app.log                          # 实时跟踪日志，另开终端追加内容可看到变化
```

---

## 12. tar 压缩备份与恢复

> 💡 **为什么需要 tar？**

发布前备份配置、迁移项目目录、打包日志给同事分析，都需要压缩归档。`tar` 是 Linux 服务器上最常见的打包工具，`.tar.gz` 表示先打包再 gzip 压缩。

### 怎么用

常用命令：

- `tar -zcvf backup.tar.gz file1 file2`：压缩多个文件。
- `tar -zcvf project.tar.gz project/`：压缩目录。
- `tar -zxvf backup.tar.gz`：解压到当前目录。
- `tar -zxvf backup.tar.gz -C /target`：解压到指定目录。

参数含义：

- `-c`：创建 tar 包。
- `-v`：显示详细过程。
- `-f`：指定文件名，通常紧跟包名。
- `-z`：通过 gzip 压缩或解压。
- `-x`：解包。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/tar/project/conf  # 创建项目目录
cd /tmp/linux-roadmap/tar                     # 进入练习目录
echo "port=8080" > project/conf/app.conf      # 创建配置文件
echo "readme" > project/README.txt            # 创建说明文件
tar -zcvf project-backup.tar.gz project/      # 压缩目录，预期显示被打包文件
mkdir -p restore                              # 创建恢复目录
tar -zxvf project-backup.tar.gz -C restore    # 解压到指定目录
cat restore/project/conf/app.conf             # 预期输出 port=8080
touch tt.txt tt2.txt                          # 创建两个普通文件
tar -zcvf tt.tar.gz tt.txt tt2.txt            # 压缩多个文件，预期生成 tt.tar.gz
tar -zxvf tt.tar.gz                           # 解压到当前目录，预期显示 tt.txt、tt2.txt
```

### 常见坑

- **坑 1：忘记 `-f` 后面必须是包名** — `tar -zcvf project/ backup.tar.gz` 顺序错会导致结果不符合预期。
- **坑 2：解压覆盖现有文件** — 恢复前先解压到临时目录检查内容，再覆盖正式目录。
- **坑 3：备份用了相对路径但恢复时找不到** — 打包前用 `tar -tzf 包名` 可查看包内路径结构。

### 进阶说明

生产备份建议把时间放进文件名，例如 `app-$(date +%F-%H%M).tar.gz`。恢复前校验包是否完整，避免把损坏备份覆盖到线上。

---

## 13. 磁盘占用排查：df 与 du

> 💡 **为什么需要磁盘排查？**

磁盘满会导致服务写日志失败、数据库异常、部署失败。你需要先用 `df -h` 判断哪个分区满，再用 `du` 定位哪个目录占用空间。

### 怎么用

`df -h`（disk free）查看文件系统整体使用量，`-h` 用人类易读单位显示。重点看 `已用%` 和 `挂载点`。如果 `/` 满了，影响范围很大；如果 `/boot` 满了，可能影响内核更新。

`du -a 目录` 查看目录和文件占用。原教程要求掌握 `du -a`，实际排查中还常搭配 `sort -h`、`tail` 找大文件。

磁盘占用排查路径：先 `df -h` 找满的挂载点，再进入该挂载点下的可疑目录，例如 `/var/log`、应用部署目录、数据目录，用 `du` 逐层定位。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/disk/logs        # 创建磁盘练习目录
cd /tmp/linux-roadmap/disk                   # 进入练习目录
dd if=/dev/zero of=logs/big.log bs=1K count=100 2>/dev/null # 创建约 100KB 文件
df -h .                                      # 查看当前目录所在分区，预期显示容量和挂载点
du -a .                                      # 查看当前目录所有文件目录占用，预期看到 big.log
du -a . | sort -n | tail                     # 找较大的条目，预期 big.log 靠后
rm -v logs/big.log                           # 删除临时大文件，预期显示 removed
```

### 常见坑

- **坑 1：只看 `du` 不看 `df`** — `du` 定位目录，`df` 判断分区；两者解决的问题不同。
- **坑 2：删除日志后空间没释放** — 进程仍打开已删除文件时空间可能不释放，需要定位进程并重启服务。
- **坑 3：在生产环境直接删大目录** — 先确认目录用途、备份策略和服务影响，日志也优先轮转或压缩。

### 进阶说明

更常用的排查命令是 `du -h --max-depth=1 /var | sort -h`，但原教程只要求 `du -a`。初学先理解 `df` 判断分区、`du` 定位目录这条主线。

---

## 14. 网络基础：ifconfig、ip、ping、hostname、端口占用

> 💡 **为什么需要网络命令？**

部署服务后，最常见问题是“访问不了”。你需要确认本机 IP、路由、主机名、网络连通性，以及端口是否已经被进程占用。

### 怎么用

`ifconfig` 来自 `net-tools`，可显示网络接口配置。它是旧命令，很多旧教程和服务器仍有；现代 Ubuntu 更推荐：

- `ip addr`：查看 IP 地址。
- `ip route`：查看路由。

`ping 目的主机` 测试网络连通性。`hostname` 查看当前主机名。

端口占用排查中，原教程保留 `netstat`：

- `netstat -anp | grep 进程号`：按进程号看网络连接。
- `netstat -nlp | grep 端口号`：查看监听端口。

`netstat` 也来自 `net-tools`，现代替代是 `ss -lntp`。选型建议：维护旧环境时认识 `ifconfig/netstat`；新 Ubuntu 和脚本中优先使用 `ip/ss`。

### 试一试

```bash
hostname                                  # 查看主机名，预期输出当前主机名
ip addr                                   # 现代方式查看 IP，预期看到 lo 和网卡地址
ip route                                  # 查看路由，预期看到 default 路由
ifconfig                                  # 传统方式查看 IP，若未安装会提示 command not found
ping -c 3 127.0.0.1                       # 测试本机连通性，预期 3 packets transmitted/received
ss -lntp                                  # 现代方式查看监听端口，预期列出 LISTEN 项
sudo netstat -nlp | grep 22               # 传统方式查 22 端口，需 net-tools，可能看到 sshd
```

端口占用最小练习：

```bash
cd /tmp/linux-roadmap                     # 进入临时目录
python3 -m http.server 18080 >/tmp/linux-roadmap/http.log 2>&1 & # 后台启动临时 HTTP 服务
echo $! > /tmp/linux-roadmap/http.pid     # 保存进程号
ss -lntp | grep 18080                     # 预期看到 18080 LISTEN
sudo netstat -nlp | grep 18080            # net-tools 可用时，预期看到 18080 和 python3
kill "$(cat /tmp/linux-roadmap/http.pid)" # 普通终止临时服务
```

### 常见坑

- **坑 1：新系统没有 `ifconfig/netstat`** — 安装 `net-tools` 或改用 `ip addr`、`ss -lntp`。
- **坑 2：`ping` 通不代表业务端口通** — ICMP 通只能说明部分网络连通，服务还要看端口监听、防火墙和应用日志。
- **坑 3：不知道端口被谁占用** — 用 `ss -lntp` 或 `netstat -nlp` 找 PID，再用 `ps -fp PID` 看命令。

### 进阶说明

云服务器还要检查安全组和系统防火墙。Ubuntu 默认防火墙工具常见为 `ufw`，但开放端口前要确认服务确实需要暴露给外部。

---

## 15. 进程与系统状态：ps、kill、free、top、netstat

> 💡 **为什么需要进程排查？**

服务卡住、CPU 飙高、内存不足、端口占用，本质上都要回到进程。你需要知道进程是谁启动的、PID 是多少、占用多少资源、是否要终止。

### 怎么用

进程（Process）是正在执行的程序或命令，有自己的地址空间并占用 CPU、内存、文件句柄和网络连接。

`ps -aux` 查看资源占用，字段包括：

- `USER`：进程用户。
- `PID`：进程 ID。
- `%CPU`、`%MEM`：CPU 和内存占比。
- `VSZ`：虚拟内存大小，KB。
- `RSS`：实际物理内存，KB。
- `TTY`：运行终端，`pts/0` 常见于 SSH 会话。
- `STAT`：状态，`R` 运行、`S` 睡眠、`T` 停止、`s` 包含子进程、`+` 前台进程组、`I<` 低 CPU 内核线程等。
- `START`：启动时间。
- `TIME`：累计 CPU 时间。
- `COMMAND`：启动命令。

`ps -ef` 查看父子关系，字段包括 `UID/PID/PPID/C/STIME/TTY/TIME/CMD`。想看资源用 `ps -aux`，想看父进程用 `ps -ef`。

终止进程：

- `kill PID`：发送默认终止信号，优先使用。
- `killall 进程名`：按名称终止，可能影响多个进程。
- `kill -9 PID`：强制终止。高危：可能导致数据未落盘、锁文件残留、事务中断；优先普通 `kill`，无响应再考虑 `kill -9`。

状态命令：

- `free -m`：按 MB 查看内存和 Swap。
- `top -d 秒数`：指定刷新间隔。
- `top -i`：不显示闲置或僵死进程。
- `top -p PID`：只监控指定 PID。
- top 内按 `P` CPU 排序、`M` 内存排序、`N` PID 排序、`q` 退出。

top 关键字段：

- `load average`：1/5/15 分钟平均负载。
- `Tasks`：进程总数、运行、睡眠、停止、僵尸进程。
- `CPU`：用户态、系统态、空闲、I/O wait 等。
- `Mem`：物理内存总量、已用、空闲、缓存。
- `Swap`：交换分区使用情况。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/process       # 创建进程练习目录
cd /tmp/linux-roadmap/process             # 进入练习目录
tail -F demo.log >/tmp/linux-roadmap/process/tail.out 2>&1 & # 后台启动 tail 进程
echo $! > tail.pid                        # 保存 PID
ps -aux | grep tail | grep -v grep        # 查看 tail 资源信息，预期看到 tail -F
ps -ef | grep "$(cat tail.pid)" | grep -v grep # 查看父子关系，预期看到 PID/PPID
free -m                                   # 查看内存，预期显示 Mem 和 Swap
top -b -n 1 | head -n 5                   # 非交互查看 top 前 5 行，预期有 load average/Tasks
kill "$(cat tail.pid)"                    # 优先普通 kill 终止进程
```

端口和进程关联：

```bash
python3 -m http.server 18081 >/tmp/linux-roadmap/process/http.log 2>&1 & # 启动临时服务
echo $! > http.pid                         # 保存 PID
ss -lntp | grep 18081                      # 现代方式查看端口占用
netstat -anp 2>/dev/null | grep "$(cat http.pid)" # 传统方式按 PID 查看网络信息
netstat -nlp 2>/dev/null | grep 18081      # 传统方式按端口查看占用
kill "$(cat http.pid)"                     # 普通终止临时服务
```

### 常见坑

- **坑 1：见到进程就 `kill -9`** — 强杀可能导致数据未写完或锁文件残留，先普通 `kill`，再观察日志。
- **坑 2：`killall` 误伤同名进程** — 多个 `python`、`java`、`tail` 进程可能一起被杀，生产环境优先按 PID。
- **坑 3：只看 CPU 不看负载和 I/O** — `load average` 高不一定全是 CPU，也可能是 I/O 等待。

### 进阶说明

排查服务异常的常见顺序是：`systemctl status 服务` 看状态，`ps` 找进程，`ss/netstat` 看端口，`tail -F` 看日志，必要时再决定是否重启或终止。

---

## 16. 路径处理：basename 与 dirname

> 💡 **为什么需要路径处理命令？**

写脚本时经常需要从完整路径里取文件名、目录名。例如备份 `/opt/app/conf/app.conf` 时，要生成备份名或定位所在目录。

### 怎么用

`basename pathname [suffix]` 删除路径前缀，只保留最后的文件名；如果给出 `suffix`，会把后缀也去掉。

`dirname 绝对路径` 删除文件名部分，返回目录路径。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/path-tools/conf # 创建路径处理练习目录
touch /tmp/linux-roadmap/path-tools/conf/app.conf # 创建配置文件
basename /tmp/linux-roadmap/path-tools/conf/app.conf # 预期输出 app.conf
basename /tmp/linux-roadmap/path-tools/conf/app.conf .conf # 预期输出 app
dirname /tmp/linux-roadmap/path-tools/conf/app.conf # 预期输出 /tmp/linux-roadmap/path-tools/conf
```

### 常见坑

- **坑 1：`dirname` 不检查文件是否存在** — 它只是处理字符串，路径不存在也会返回目录部分。
- **坑 2：后缀不匹配时 `basename` 不会强行删除** — `basename a.txt .log` 仍输出 `a.txt`。
- **坑 3：相对路径结果仍是相对路径** — 输入 `conf/app.conf`，`dirname` 输出 `conf`，不是绝对路径。

### 进阶说明

脚本中常见写法是 `script_dir="$(cd "$(dirname "$0")" && pwd)"`，用于得到脚本所在目录。路径中可能有空格时，变量引用必须加双引号。

---

## 17. crontab 定时任务

> 💡 **为什么需要 crontab？**

定时备份、定时清理临时文件、定时写入心跳日志，都需要计划任务。`cron` 是 Linux 上经典的定时任务服务，`crontab` 用来管理当前用户的任务列表。

### 怎么用

服务管理：

- `sudo systemctl restart cron`：重启 cron 服务。
- `systemctl status cron`：查看 cron 服务状态。

任务管理：

- `crontab -e`：编辑当前用户定时任务。
- `crontab -l`：查看当前用户任务。
- `crontab -r`：删除当前用户所有任务。高危：它不是删除某一条，而是清空当前用户 crontab，执行前必须备份。

时间字段有 5 段：

| 字段 | 含义 | 范围 |
| --- | --- | --- |
| 第 1 段 | 分钟 | 0-59 |
| 第 2 段 | 小时 | 0-23 |
| 第 3 段 | 日 | 1-31 |
| 第 4 段 | 月 | 1-12 |
| 第 5 段 | 星期 | 0-7，0 和 7 都是周日 |

特殊符号：

- `*`：任意时间。
- `,`：不连续时间，例如 `8,12,16`。
- `-`：连续范围，例如 `1-5`。
- `*/n`：每隔 n 个单位。

示例表达式：

| 表达式 | 含义 |
| --- | --- |
| `45 22 * * * 命令` | 每天 22:45 执行 |
| `0 17 * * 1 命令` | 每周一 17:00 执行 |
| `0 5 1,15 * * 命令` | 每月 1 号和 15 号 05:00 执行 |
| `40 4 * * 1-5 命令` | 周一到周五 04:40 执行 |
| `*/10 4 * * * 命令` | 每天 4 点期间每 10 分钟执行 |
| `0 0 1,15 * 1 命令` | 月日和星期同时出现，语义容易混乱，应谨慎使用 |

### 试一试

最小可验证任务：每分钟向临时文件追加一行。为避免覆盖你已有的 crontab，先备份。

```bash
mkdir -p /tmp/linux-roadmap/cron               # 创建 cron 练习目录
crontab -l > /tmp/linux-roadmap/cron/crontab.bak 2>/dev/null || true # 备份当前任务，可能原本为空
(crontab -l 2>/dev/null; echo '* * * * * /bin/echo "cron-ok" >> /tmp/linux-roadmap/cron/heartbeat.log') | crontab - # 追加任务
crontab -l                                     # 查看任务，预期看到 heartbeat.log 那一行
sleep 65                                       # 等待至少 1 分钟，预期 cron 有机会执行
tail -n 3 /tmp/linux-roadmap/cron/heartbeat.log # 预期看到 cron-ok
crontab /tmp/linux-roadmap/cron/crontab.bak    # 恢复原任务，避免遗留练习任务
```

原教程示例的形式也要认识：

```bash
*/1 * * * * /bin/echo "11" >> /opt/module/bailongma.txt # 每分钟向指定文件追加 11
```

### 常见坑

- **坑 1：`crontab -r` 误删所有任务** — 删除前先 `crontab -l > backup`，不要把 `-r` 当作删除单条。
- **坑 2：cron 中命令找不到** — cron 环境变量很少，命令尽量写绝对路径，如 `/bin/echo`。
- **坑 3：把复杂输出写到无权限目录** — 当前用户的 cron 没有 root 权限，写 `/opt` 可能失败，先在 `/tmp` 验证。

### 进阶说明

生产定时任务要把标准输出和错误输出写入日志，例如 `>> /var/log/job.log 2>&1`。任务脚本内部应能重复执行，避免上一次未完成时下一次又启动造成并发问题。

---

## 18. 综合实战：从安装工具到排查服务

> 💡 **为什么需要综合练习？**

实际工作不会单独考一个命令，而是多个命令连续使用：安装工具、启动服务、查端口、看日志、备份配置、检查权限、设置定时任务。综合练习能把前面的知识串起来。

### 怎么用

你可以按下面的场景练习一个“临时 Web 服务”的完整排查链路：

1. 用 APT 确认工具。
2. 在临时目录创建项目。
3. 启动临时服务并写日志。
4. 用 `ss/netstat` 查端口。
5. 用 `ps/top/free` 看进程与资源。
6. 用 `tail -F/grep -n` 看日志。
7. 用 `tar` 备份。
8. 用权限命令修正脚本执行权限。

### 试一试

```bash
mkdir -p /tmp/linux-roadmap/practice/app/logs          # 创建综合练习目录
cd /tmp/linux-roadmap/practice/app                     # 进入项目目录
printf '#!/usr/bin/env bash\necho service-start\n' > start.sh # 创建启动脚本
chmod u+x start.sh                                     # 给属主执行权限
./start.sh | tee logs/app.log                          # 运行脚本并写日志，预期输出 service-start
python3 -m http.server 18082 >> logs/app.log 2>&1 &    # 后台启动临时 HTTP 服务
echo $! > app.pid                                      # 保存进程号
ss -lntp | grep 18082                                  # 查端口，预期看到 LISTEN
ps -fp "$(cat app.pid)"                                # 查进程，预期看到 python3 -m http.server
grep -n "Serving" logs/app.log || true                 # 按关键词定位日志，可能因缓冲暂无输出
tar -zcvf app-backup.tar.gz start.sh logs              # 压缩备份脚本和日志
mkdir -p restore                                       # 创建恢复目录
tar -zxvf app-backup.tar.gz -C restore                 # 恢复备份到 restore
kill "$(cat app.pid)"                                  # 普通终止临时服务
```

### 常见坑

- **坑 1：服务访问不了只看代码** — 先确认进程是否存在、端口是否监听、日志是否报错。
- **坑 2：权限问题只改 chmod** — 还要看属主和属组，服务用户没有目录写权限时日志仍会失败。
- **坑 3：备份没有恢复演练** — 只会压缩不等于会恢复，备份后必须至少解压到临时目录检查。

### 进阶说明

综合排障时不要跳步。先确认“机器对不对、用户对不对、路径对不对”，再看“进程、端口、日志、权限、磁盘”。这不是单独的口诀，而是为了避免把简单环境问题误判成复杂代码问题。

---

## ✅ 你已经学会了什么

- [ ] 我能说明 Linux 是开源类 Unix 操作系统，并知道 1991 年 Linus Torvalds 发布 Linux 内核。
- [ ] 我理解 Linux 的多用户、多任务、跨平台特点，以及服务器、嵌入式、桌面等使用场景。
- [ ] 我能区分 Ubuntu、Red Hat、CentOS、Debian 等发行版的定位。
- [ ] 我能从收费、软件与支持、安全性、使用习惯、可定制性、应用场景对比 Linux 与 Windows。
- [ ] 我理解“一切皆文件”、根目录、家目录、绝对路径、相对路径和软链接物理路径。
- [ ] 我知道真实服务器通常通过 SSH 远程登录，并认识 Xshell、SSH Secure Shell、SecureCRT、FinalShell 等工具。
- [ ] 我理解 SSH 密码登录、密钥登录、公钥和私钥边界，并知道远程操作风险。
- [ ] 我能按 `update -> search/show -> install -> verify -> remove/autoremove` 使用 APT。
- [ ] 我能解释 `apt list/search/show/install/reinstall/remove/autoremove/update/upgrade/full-upgrade/edit-sources/satisfy` 的用途。
- [ ] 我知道 `net-tools` 提供 `ifconfig/netstat`，并知道现代替代是 `ip/ss`。
- [ ] 我知道 `-y` 自动确认的风险，不会在卸载和升级命令中随手使用。
- [ ] 我能用 `man`、`man 章节 名称`、`man -f`、`man -k`、`help cd` 查帮助。
- [ ] 我知道 man 手册 1/2/3/5/8 章节含义，并知道可安装 `manpages manpages-dev` 补齐手册。
- [ ] 我能使用 `Ctrl+L`、`Ctrl+C`、`Ctrl+Q`、`Tab`、上下键、`Ctrl+U` 提升终端效率。
- [ ] 我能在临时目录使用 `pwd`、`ls -a/-l/-R`、`ll`、`cd`、`mkdir -p`、`touch`。
- [ ] 我能使用 `cp -r`、`rm -r/-f/-v`、`mv`，并知道 `rm -rf` 删除不可恢复。
- [ ] 我能使用 `cat -n`、`tail -n`、`tail -F`、`echo -e`、`\n`、`\t`、`\\`、`>`、`>>` 查看和写入文件。
- [ ] 我能用 `ln -s` 创建软链接，用 `unlink` 删除链接，并解释删除链接和删除目标的区别。
- [ ] 我能使用 `history` 查看历史命令。
- [ ] 我能安装 Vim，复制 `/etc/profile` 做练习，并理解一般模式、编辑模式、命令模式。
- [ ] 我能使用 `yy/y数字y/p/u/dd/d数字d/x/X/yw/dw/^/$/gg/1G/G/数字G`。
- [ ] 我能使用 `i/a/o/I/A/O/Esc` 进入和退出编辑模式。
- [ ] 我能使用 `:w`、`:q`、`:!`、`/关键词`、`n/N`、`:noh`、`:set nu`、`:set nonu`、`:%s/old/new/g`、`:wq`、`:q!`、`:wq!`。
- [ ] 我理解 root 权限、Ubuntu 默认锁定 root 的原因，以及 `sudo passwd root`、`sudo passwd -l root`、`sudo passwd -u root` 的影响。
- [ ] 我能区分 `su` 与 `su -`，并知道用 `exit` 退出切换用户。
- [ ] 我能用 `useradd -m`、`useradd -g`、`passwd`、`id`、`cat /etc/passwd`、`userdel`、`userdel -r`、`usermod -l`、`usermod -d /home/新目录 -m` 管理用户。
- [ ] 我能解释 `useradd` 与 `adduser` 的差异，并知道优先用 sudo 授权思路创建普通用户。
- [ ] 我能用 `groupadd`、`groupdel`、`groupmod -n`、`usermod -g`、`cat /etc/group` 管理用户组。
- [ ] 我能读懂 `ls -l` 文件属性 10 位，区分 `-`、`d`、`l` 和 User/Group/Other。
- [ ] 我理解 `r/w/x` 对文件和目录的含义差异。
- [ ] 我能使用 `chmod u+x/g+x/u-x,o+x/765/-R 777`，并知道 `chmod -R 777` 高危。
- [ ] 我能使用 `chown`、`chown -R root:root`、`chgrp` 排查权限问题。
- [ ] 我能用 `find -name/-user/-size` 查找文件，并理解 `+n/-n/n` 大小条件。
- [ ] 我能用 `grep -n` 和管道 `|` 过滤输出，完成 `find ... | grep ...`、`ll | grep -n`、`cat passwd | grep -n`。
- [ ] 我能用 `tail -F`、`grep -n` 按关键词定位错误日志。
- [ ] 我能用 `tar -zcvf` 压缩多个文件或目录，用 `tar -zxvf` 和 `-C` 恢复。
- [ ] 我能用 `df -h` 判断分区空间，用 `du -a` 定位目录和文件占用。
- [ ] 我能用 `ifconfig`、`ping`、`hostname`，并知道 `ifconfig` 来自 `net-tools`。
- [ ] 我能用 `ss -lntp` 和 `netstat -nlp/-anp` 排查端口占用和进程网络信息。
- [ ] 我理解进程概念，能用 `ps -aux`、`ps -ef` 查看进程和父子关系。
- [ ] 我能解释 `ps -aux` 的 `USER/PID/%CPU/%MEM/VSZ/RSS/TTY/STAT/START/TIME/COMMAND` 字段。
- [ ] 我能解释 `ps -ef` 的 `UID/PID/PPID/C/STIME/TTY/TIME/CMD` 字段。
- [ ] 我能使用 `kill`、`killall`、`kill -9`，并知道 `kill -9` 的数据风险。
- [ ] 我能用 `free -m`、`top -d/-i/-p` 查看系统状态，并用 `P/M/N/q` 操作 top。
- [ ] 我能解释 top 中 `load average`、`Tasks`、`CPU`、`Mem`、`Swap` 字段。
- [ ] 我能用 `basename pathname [suffix]` 和 `dirname 绝对路径` 处理路径。
- [ ] 我能管理 cron 服务，使用 `systemctl restart/status cron`、`crontab -e/-l/-r`。
- [ ] 我理解 crontab 五段时间字段和 `*`、`,`、`-`、`*/n` 特殊符号。
- [ ] 我能写出每分钟追加内容的 cron 示例，并知道 `crontab -r` 删除所有任务的风险。

## 📚 延伸阅读

- Ubuntu 官方教程：搜索 "Ubuntu The Linux command line for beginners"
- Ubuntu Server 文档：搜索 "Ubuntu Server user management sudo"
- OpenSSH 文档：搜索 "Ubuntu OpenSSH server key authentication"
- 软件包管理：搜索 "Ubuntu apt command apt update install remove"
- Linux 手册页：搜索 "man7 Linux man-pages"
- Shell 脚本基础：搜索 "Bash quoting variables shellcheck"
- 现代网络命令：搜索 "iproute2 ip addr ss lntp"
- 日志与服务管理：搜索 "journalctl systemctl Ubuntu logs"
- 权限进阶：搜索 "Linux file permissions chmod chown setgid sticky bit"
- 定时任务进阶：搜索 "crontab environment PATH Ubuntu"
