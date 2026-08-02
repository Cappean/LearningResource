# AutoDL 图形化桌面部署指南

> 在 GPU 云实例上装远程桌面，让你像操作本地电脑一样操作远程服务器。

---

## 一、原理简说

### 直接访问（不稳定，不推荐）

```
你的电脑                      AutoDL 代理               AutoDL 实例
┌──────────┐              ┌──────────────┐          ┌──────────────┐
│ 浏览器    │ ─https────→ │ 公网代理      │ ─?──→   │ websockify   │
│          │              │ 可能吞        │          │     ↓        │
│          │              │ WebSocket     │          │  VNC :5901   │
└──────────┘              └──────────────┘          └──────────────┘
```

> AutoDL 的公网代理主要为 HTTP（Jupyter/TensorBoard）设计，WebSocket 升级请求**偶尔被吞**——昨天能连今天不行是常态。

### SSH 端口转发（推荐，稳如狗）

```
你的电脑                                                    AutoDL 实例
┌────────────┐           SSH 加密隧道                  ┌──────────────┐
│ 浏览器      │ ───→ localhost:6080 ─── (-L) ───→     │ websockify   │
│            │                                        │     ↓        │
│            │         全程加密、无代理拦截              │  VNC :5901   │
└────────────┘                                        └──────────────┘
```

> 用 `ssh -L` 把远程 6008 端口搬到本地 6080，浏览器访问 `localhost:6080`，**完全绕过 AutoDL 公网代理，又快又稳**。

- **VNC**：远程桌面协议，在实例上跑一个虚拟显示器。
- **websockify**：把 VNC 协议转成 WebSocket，让浏览器能懂。
- **noVNC**：浏览器端的 VNC 客户端，不用装任何软件。
- **XFCE**：轻量桌面环境，几百 MB，不抢 GPU 显存。
- **SSH 端口转发 (`-L`)**：把你本地端口的数据，通过 SSH 加密隧道送到远程端口。

---

## 二、前提条件

- AutoDL 实例已开机，镜像选 **Ubuntu**（本指南基于 Ubuntu 22.04）
- 已通过 SSH 或网页终端登录到实例
- 已执行 `sudo apt update && sudo apt upgrade -y`
- 已确认 AutoDL 暴露的公网端口（一般是 6006 和 6008）

---

## 三、安装步骤

### 第 1 步：装 XFCE 桌面

```bash
export DEBIAN_FRONTEND=noninteractive
sudo apt install -y xfce4 xfce4-goodies
```

> **解释**：`DEBIAN_FRONTEND=noninteractive` 禁止弹交互窗口（安装中不会问你"选哪个显示管理器"）。`xfce4-goodies` 是可选的配套小工具。这里会装几百个包，得等几分钟。

### 第 2 步：装 TigerVNC 服务端

```bash
sudo apt install -y tigervnc-standalone-server tigervnc-common
```

> **解释**：TigerVNC 负责创建一个虚拟显示器，把桌面画面跑在上面。

### 第 3 步：设置 VNC 密码

```bash
vncpasswd
```

> 输两次密码（6-8 位）。问 `view-only password` 时输 `n`，否则连上只能看不能操作。

### 第 4 步：配置 VNC 启动脚本

```bash
mkdir -p ~/.vnc
cat > ~/.vnc/xstartup << 'EOF'
#!/bin/bash
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
export XKL_XMODMAP_DISABLE=1
xset s off
xset -dpms
xset s noblank
exec startxfce4
EOF
chmod +x ~/.vnc/xstartup
```

> **解释**：
> - 前两行 `unset` 清理容器环境残留变量，避免 dbus 报错。
> - 三行 `xset` 是**禁用屏保和息屏**——不然一段时间不操作桌面就黑了，容易误以为挂了。
> - `exec startxfce4` 让 VNC 启动时直接拉起 XFCE 桌面。

### 第 5 步：启动 VNC

```bash
vncserver :1 -geometry 1280x800 -depth 24
```

> - `:1` = 1 号虚拟显示器，对应端口 **5901**
> - `1280x800` = 分辨率，根据自己屏幕调。越大越吃带宽。
> - `-depth 24` = 24 位真彩色

看到 `New 'X' desktop is ...` 就成功了。

### 第 6 步：装 noVNC 和 websockify

```bash
sudo apt install -y novnc websockify
```

### 第 7 步：启动 websockify（注意端口！）

**关键**：AutoDL 只暴露 6006 和 6008 端口，不能随便选。用 6008 跑 noVNC（6006 留给 TensorBoard）。

```bash
websockify --web=/usr/share/novnc/ 6008 localhost:5901
```

> 这条命令会**占住当前终端**（前台运行），别关。如果后续需要在这个终端做其他事，另开一个 SSH 窗口。

### 第 8 步：浏览器访问

1. 打开 AutoDL 控制台 → 你的实例 → 查看 **6008 端口映射的公网地址**，形如：
   ```
   https://uu1036187-xxx.seetacloud.com:8443
   ```
2. 在浏览器打开这个地址，**注意要加上 `/vnc.html`**：
   ```
   https://uu1036187-xxx.seetacloud.com:8443/vnc.html
   ```
3. 点连接按钮 → 输第 3 步设的 VNC 密码 → 看到桌面。

> ⚠️ 如果公网地址连不上（最常见情况），请用下面的 SSH 端口转发方案。

---

### 第 9 步（强烈推荐）：用 SSH 端口转发代替公网地址

AutoDL 的公网代理不稳定（WebSocket 经常被拦），**推荐在本地电脑上**用 SSH 端口转发直达，又快又稳。

```bash
# 在你本地 Windows 的 PowerShell/CMD 里跑（不是远程实例里跑！）
ssh -L 6080:localhost:6008 -p 你的SSH端口 root@你的AutoDL地址
```

> - `6080` 是本地任意空闲端口，`6008` 是远程 websockify 实际绑的端口。
> - 这条命令同时也是一个正常的 SSH 连接，保持终端开着别关。

然后浏览器访问：

```
http://localhost:6080/vnc.html
```

**为什么要这样？** 流量走 SSH 加密隧道，绕过了 AutoDL 公网代理。代理不一定每次都正确处理 WebSocket 升级请求——昨天能连、今天不能连就是代理的锅，SSH 端口转发一劳永逸。

> 如果本地端口被占（`bind: Permission denied`），换一个本地端口，比如 `-L 6081:localhost:6008`，浏览器对应访问 `localhost:6081/vnc.html`。

---

## 四、常见问题（全部踩过的坑，共 10 个）

### 🕳️ 坑 1：noVNC 打开只看到文件目录列表

**现象**：地址打开显示 `vnc.html`、`vendor/` 等文件目录。

**原因**：没加 `/vnc.html` 后缀，进了 noVNC 的根目录索引。

**解决**：地址栏末尾加 `/vnc.html`。

---

### 🕳️ 坑 2：websockify 日志显示 `Failed to connect to localhost:5901`

**现象**：
```
127.0.0.1: Failed to connect to localhost:5901
```

**原因**：websockify 跑着，但 VNC 没起（5901 端口无人监听）。

**解决**：
```bash
vncserver :1 -geometry 1280x800 -depth 24
```
> 不需重启 websockify，VNC 起好后浏览器刷新就行。

---

### 🕳️ 坑 3：VNC 报 `:1 is taken because of /tmp/.X1-lock`

**现象**：
```
Warning: xxx:1 is taken because of /tmp/.X1-lock
```

**原因**：VNC 异常退出后留下的锁文件，进程已死但文件还在。

**解决**：
```bash
vncserver -kill :1
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
vncserver :1 -geometry 1280x800 -depth 24
```

---

### 🕳️ 坑 4：桌面黑屏（两种可能）

#### A. 屏保/息屏

**现象**：之前能看到桌面，放了一会儿黑了，连不上或连上只有黑屏。

**原因**：XFCE 的电源管理和屏保，类似手机自动熄屏。

**解决**：
- 在 noVNC 窗口点鼠标 / 按键盘 → 唤醒
- 永久关闭（已在第 4 步的 `xstartup` 里加了，如果之前没加就手动执行）：

```bash
xset s off
xset -dpms
xset s noblank
```

#### B. XFCE 没有加载

**现象**：VNC 能连上但始终黑屏（不是屏保）。

**原因**：最常见是 `xstartup` 没配好或者 XFCE 没装上。

**排查**：
```bash
# 检查 XFCE 装了没
which startxfce4

# 检查 xstartup 内容
cat ~/.vnc/xstartup

# 看 VNC 日志
cat ~/.vnc/*.log
```

**修复**：确保 `xstartup` 内容正确（第 4 步），然后重装 XFCE：
```bash
sudo apt install -y xfce4 xfce4-goodies
```

---

### 🕳️ 坑 5：实例重启后桌面没了

**现象**：AutoDL 关机/重启后，VNC 和 websockify 都没了。

**原因**：`vncserver` 和 `websockify` 都是前台/临时进程，重启就消失——AutoDL 容器化实例不像物理机有 systemd 管理。

**解决**：每次重启后手动重新执行第 5 步 + 第 7 步：
```bash
vncserver :1 -geometry 1280x800 -depth 24
websockify --web=/usr/share/novnc/ 6008 localhost:5901
```

> 可以写一个一行脚本省事：`echo "vncserver :1 -geometry 1280x800 -depth 24 && websockify --web=/usr/share/novnc/ 6008 localhost:5901" > ~/start_vnc.sh && chmod +x ~/start_vnc.sh`，以后每次重启后运行 `~/start_vnc.sh` 就行。

---

### 🕳️ 坑 6：AutoDL 公网代理吞 WebSocket（最大坑）

**现象**：昨天能正常通过公网地址连桌面，今天同样的地址连不上。websockify 日志正常，`curl localhost:6008/vnc.html` 也能返回页面。

**原因**：AutoDL 的公网反代主要为 HTTP（Jupyter/TensorBoard）设计，偶尔不转发 WebSocket 升级请求。实例重建/重新分配后，后端路由变化可能导致代理行为不一致。

**解决**：**不要走公网代理**，改用 SSH 端口转发（第 9 步）。本地浏览器访问 `http://localhost:6080/vnc.html`，流量走 SSH 加密隧道，彻底绕过代理。

---

### 🕳️ 坑 7：`ssh -L` 跑错了机器

**现象**：在 AutoDL 实例的 SSH 终端里跑了 `ssh -L 6008:localhost:6008 -p 26947 root@connect.weste.seetacloud.com`，等于 SSH 自己连自己（套娃）。

**原因**：`ssh -L` 的作用是"把本地端口映射到远程"，所以必须在**本地电脑（Windows）**上执行，不是在远程实例里执行。

**解决**：关掉套娃终端，在 Windows 的 PowerShell / CMD 里跑端口转发命令。

> 一句话记死：**本地跑 `ssh -L`，远程跑 `websockify`。**

---

### 🕳️ 坑 8：本地端口被占用

**现象**：在 Windows 跑 `ssh -L 6008:localhost:6008` 时输出 `bind [127.0.0.1]:6008: Permission denied`。

**原因**：6008 已经被占（可能是上次的 SSH 转发没关，或者有别的程序在监听）。

**解决**：换一个本地空闲端口，比如：
```bash
ssh -L 6080:localhost:6008 -p 26947 root@connect.weste.seetacloud.com
```
然后浏览器访问 `http://localhost:6080/vnc.html`。注意 `-L` 的格式是 `本地端口:远程地址:远程端口`，只改左边那个数字。

---

### 🕳️ 坑 9：精简 Ubuntu 缺少常用命令

**现象**：`ss -tlnp` 报 `command not found`，`netstat` 也没有。

**原因**：AutoDL 的镜像是精简过的 Ubuntu，砍掉了很多非必需包。`ss` 来自 `iproute2`，`netstat` 来自 `net-tools`。

**解决**：用 `lsof` 替代（通常自带）：
```bash
lsof -i :5901    # 查 VNC 在不在
lsof -i :6008    # 查 websockify 在不在
```
或者直接看进程：
```bash
ps aux | grep -E "vnc|websockify"
```

---

### 🕳️ 坑 10：不用时记得关机（省 GPU 卡时）

桌面环境占用内存和 CPU，长时间开着就是在烧卡时。不用的时候：

- **短期不用（几小时）**：AutoDL 控制台点 **关机**（非释放）——存储费还在算但便宜。
- **完全不用了**：**释放实例**——记得数据存在 `/root/autodl-tmp`（数据盘，关机不丢）里才不会丢。

---

## 五、快速重启命令（收藏用）

### 远程端（SSH 进入实例后跑）

```bash
# 清理可能的锁文件
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1

# 起 VNC
vncserver :1 -geometry 1280x800 -depth 24

# 起 websockify（前台，占住终端）
websockify --web=/usr/share/novnc/ 6008 localhost:5901
```

### 本地端（你的 Windows 上新开一个终端跑）

```bash
ssh -L 6080:localhost:6008 -p 你的SSH端口 root@你的AutoDL地址
```

### 浏览器

```
http://localhost:6080/vnc.html
```

> 三句话记死：**远程跑 VNC + websockify，本地跑 `ssh -L`，浏览器打 `localhost`。**

---

## 六、相关 SSH 工具速查

| 工具 | 用途 | 适合场景 |
|------|------|----------|
| `ssh` 命令 | 终端连接 | 敲命令、启动服务 |
| `scp` 命令 | 加密传文件 | 脚本上传下载 |
| Xshell | 图形化终端 | 多标签管理服务器 |
| WinSCP | 拖拽传文件 | 大文件断点续传 |
| VS Code Remote-SSH | 远程写代码 | 开发主力（编辑+终端+文件三合一） |

全部基于同一套 SSH 协议，可共用密钥和 `~/.ssh/config` 配置。

---

## 七、延伸：别为简单任务开桌面

大多数 ML 开发场景用不着完整桌面：

| 需求 | 更好方案 |
|------|----------|
| 看图、看训练曲线 | JupyterLab + matplotlib / TensorBoard |
| 写代码 | VS Code Remote-SSH |
| 传文件 | WinSCP 或 `scp` |
| 跑标注工具 GUI | VNC 桌面（唯一需要桌面的场景） |

开桌面 = 吃内存 + 费流量 + 延迟高。能不上桌面的就别上。
