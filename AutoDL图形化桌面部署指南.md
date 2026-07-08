# AutoDL 图形化桌面部署指南

> 在 GPU 云实例上装远程桌面，让你像操作本地电脑一样操作远程服务器。

---

## 一、原理简说

```
你的电脑                     AutoDL 实例
┌──────────┐                ┌──────────────┐
│ 浏览器    │ ──https────→  │  noVNC 6080  │
│          │                │     ↓        │
│          │                │ websockify   │
│          │                │     ↓        │
│          │                │  VNC :5901   │
│          │                │     ↓        │
│          │                │   XFCE 桌面   │
└──────────┘                └──────────────┘
```

- **VNC**：远程桌面协议，在实例上跑一个虚拟显示器。
- **websockify**：把 VNC 协议转成 WebSocket，让浏览器能懂。
- **noVNC**：浏览器端的 VNC 客户端，不用装任何软件。
- **XFCE**：轻量桌面环境，几百 MB，不抢 GPU 显存。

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

---

## 四、常见问题（全部踩过的坑）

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

### 🕳️ 坑 6：不用时记得关机（省 GPU 卡时）

桌面环境占用内存和 CPU，长时间开着就是在烧卡时。不用的时候：

- **短期不用（几小时）**：AutoDL 控制台点 **关机**（非释放）——存储费还在算但便宜。
- **完全不用了**：**释放实例**——记得数据存在 `/root/autodl-fs`（持久化盘）里才不会丢。

---

## 五、快速重启命令（收藏用）

每次 SSH 登上去或实例重启后，一条条跑：

```bash
# 清理可能的锁文件
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1

# 起 VNC
vncserver :1 -geometry 1280x800 -depth 24

# 起 websockify（前台，占住终端）
websockify --web=/usr/share/novnc/ 6008 localhost:5901
```

然后浏览器访问 `https://你的地址:8443/vnc.html`，输密码进桌面。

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
