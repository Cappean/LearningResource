# Python email / smtplib 模块学习笔记

## 一、概述

Python 处理邮件的标准库分两大块：

| 模块 | 用途 |
|------|------|
| `smtplib` | **发邮件**——通过 SMTP 协议发送 |
| `email` | **构造/解析邮件**——MIME 编码、附件、HTML 等 |
| `imaplib` | **收邮件**——通过 IMAP 协议拉取 |
| `poplib` | **收邮件**——通过 POP3 协议拉取 |

本文重点讲最常用的 **smtplib + email**（发邮件），顺带介绍接收。

---

## 二、发邮件三步走

### 2.1 申请授权码（不是密码）

**关键认知**：第三方客户端登录邮箱不能用你的登录密码，必须用**授权码**。

| 邮箱 | 获取方式 |
|------|----------|
| QQ 邮箱 | 设置 → 账户 → POP3/SMTP 服务 → 开启 → 获取授权码 |
| 163 邮箱 | 设置 → POP3/SMTP/IMAP → 开启 → 新增授权码 |
| Gmail | 账户 → 安全性 → 两步验证 → 应用专用密码 |

### 2.2 最简单案例：发送纯文本

```python
import smtplib
from email.mime.text import MIMEText

# 1. 构造邮件
msg = MIMEText('这是一封测试邮件', 'plain', 'utf-8')   # 正文、类型、编码
msg['Subject'] = '测试主题'
msg['From'] = 'sender@qq.com'
msg['To'] = 'receiver@qq.com'

# 2. 发送
server = smtplib.SMTP_SSL('smtp.qq.com', 465)          # QQ邮箱用 465 端口 SSL
server.login('sender@qq.com', '你的授权码')
server.sendmail('sender@qq.com', 'receiver@qq.com', msg.as_string())
server.quit()
```

**各邮箱 SMTP 服务器**：

| 邮箱 | 服务器 | SSL 端口 |
|------|--------|----------|
| QQ | `smtp.qq.com` | 465 |
| 163 | `smtp.163.com` | 465 |
| Gmail | `smtp.gmail.com` | 465 |
| Outlook | `smtp.office365.com` | 587 (STARTTLS) |

### 2.3 流程详解

```
MIMEText() → 填 Subject/From/To → SMTP_SSL() → login() → sendmail() → quit()
  (构造)         (填表头)          (建连接)    (登录)      (发送)      (断开)
```

- `SMTP_SSL(host, port)`：直接建 SSL 加密连接，一步到位
- `SMTP(host, 25/587)`：明文连接 + `starttls()` 升级加密（Outlook 常用）
- `msg.as_string()`：把邮件对象转成字符串，sendmail 需要这个格式

---

## 三、发送 HTML 邮件

```python
from email.mime.text import MIMEText

html = """
<h2>月报通知</h2>
<p>本月营收同比增长 <b style="color:red">20%</b></p>
"""

msg = MIMEText(html, 'html', 'utf-8')         # 类型改成 'html'
msg['Subject'] = '2024年6月月报'
msg['From'] = 'sender@qq.com'
msg['To'] = 'receiver@qq.com'
# ... send 同上
```

---

## 四、发送带附件的邮件

附件邮件本质是**混合类型邮件**（`MIMEMultipart`），各部分拼在一起：

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

# 1. 创建混合容器
msg = MIMEMultipart()
msg['Subject'] = '带附件的测试'
msg['From'] = 'sender@qq.com'
msg['To'] = 'receiver@qq.com'

# 2. 添加正文（attach 进容器）
body = MIMEText('请查收附件中的报告', 'plain', 'utf-8')
msg.attach(body)

# 3. 添加附件
with open('report.pdf', 'rb') as f:
    attachment = MIMEBase('application', 'octet-stream')   # 通用二进制类型
    attachment.set_payload(f.read())
    encoders.encode_base64(attachment)                      # Base64 编码
    attachment.add_header(
        'Content-Disposition', 'attachment',
        filename='=utf-8?B?' + '报告.pdf'.encode('utf-8').hex() + '?='  # 中文文件名
    )
    msg.attach(attachment)

# 4. 发送（同前）
server = smtplib.SMTP_SSL('smtp.qq.com', 465)
server.login('sender@qq.com', '授权码')
server.sendmail('sender@qq.com', 'receiver@qq.com', msg.as_string())
server.quit()
```

**更优雅的中文文件名写法**，用 `email.header`：

```python
from email.header import Header

attachment.add_header(
    'Content-Disposition', 'attachment',
    filename=str(Header('报告.pdf', 'utf-8'))
)
```

---

## 五、群发与抄送

```python
# 收件人列表可以直接拼
msg['To'] = 'a@qq.com, b@qq.com, c@qq.com'

# 抄送和密送
msg['Cc'] = 'cc@qq.com'      # 抄送（收件人可见）
msg['Bcc'] = 'bcc@qq.com'    # 密送（收件人不可见）
```

---

## 六、接收邮件（IMAP 简单示例）

```python
import imaplib
import email

server = imaplib.IMAP4_SSL('imap.qq.com', 993)
server.login('user@qq.com', '授权码')
server.select('INBOX')                                 # 选收件箱

# 搜索未读邮件
status, messages = server.search(None, 'UNSEEN')
for mail_id in messages[0].split():
    status, data = server.fetch(mail_id, '(RFC822)')
    raw_email = data[0][1]
    msg = email.message_from_bytes(raw_email)

    print('主题:', msg['Subject'])
    print('发件人:', msg['From'])

server.logout()
```

| 邮箱 | IMAP 服务器 | SSL 端口 |
|------|-------------|----------|
| QQ | `imap.qq.com` | 993 |
| 163 | `imap.163.com` | 993 |
| Gmail | `imap.gmail.com` | 993 |

---

## 七、核心 MIME 类型速查

| 类 | 用途 |
|----|------|
| `MIMEText(text, 'plain', 'utf-8')` | 纯文本正文 |
| `MIMEText(html, 'html', 'utf-8')` | HTML 正文 |
| `MIMEMultipart()` | 混合容器（正文 + 附件） |
| `MIMEBase('image', 'png')` | 图片附件 |
| `MIMEBase('application', 'pdf')` | PDF 附件 |
| `MIMEBase('application', 'octet-stream')` | 通用附件（兜底） |

---

## 八、注意事项

| 问题 | 解决方案 |
|------|----------|
| 邮件进垃圾箱 | 主题避免纯营销词；加入退订链接；`From` 用真实发件地址 |
| 中文乱码 | `MIMEText(..., 'utf-8')`；文件名用 `Header()` |
| 附件发不出去 | `set_payload()` 后记得 `encoders.encode_base64()` |
| 密码报错 535 | 不是你登录密码，要用**授权码** |
| QQ 邮箱连不上 | 确认 POP3/SMTP 服务已开启，且在账户安全设置里 |
| 邮件被拒 554 | 可能内容或 IP 命中反垃圾规则，检查文案和发信频率 |

---

## 九、完整实战：发一封带 HTML + 附件的通知邮件

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from email.header import Header

def send_report(to_addr, subject, html_body, attach_path=None):
    msg = MIMEMultipart()
    msg['Subject'] = Header(subject, 'utf-8')
    msg['From'] = 'your_account@qq.com'
    msg['To'] = to_addr

    msg.attach(MIMEText(html_body, 'html', 'utf-8'))

    if attach_path:
        with open(attach_path, 'rb') as f:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', 'attachment',
                            filename=Header(attach_path.split('/')[-1], 'utf-8'))
            msg.attach(part)

    server = smtplib.SMTP_SSL('smtp.qq.com', 465)
    server.login('your_account@qq.com', '你的授权码')
    server.sendmail('your_account@qq.com', to_addr, msg.as_string())
    server.quit()
    print(f'已发送至 {to_addr}')
```

---

## 十、速查卡片

```python
# 发纯文本
from email.mime.text import MIMEText
msg = MIMEText('正文', 'plain', 'utf-8')

# 发 HTML
msg = MIMEText('<h1>标题</h1>', 'html', 'utf-8')

# 发附件
from email.mime.multipart import MIMEMultipart
msg = MIMEMultipart()

# SSL 连接 + 发
import smtplib
s = smtplib.SMTP_SSL('smtp.qq.com', 465)
s.login('账号', '授权码')
s.sendmail('发', '收', msg.as_string())
s.quit()

# 读邮件
import imaplib
s = imaplib.IMAP4_SSL('imap.qq.com', 993)
s.login('账号', '授权码')
```
