# Redis 与 Python 实战（Redis & redis-py）

> 📌 **适用版本**：Python 3.10+ / Redis 7.0+ / redis-py 5.0+（旧版 redis-py 4.x 接口有差异，pip install redis 即装最新版）
> 📖 **前置要求**：建议先掌握 Python 基础语法、字典/列表/集合等数据结构；了解 JSON 与序列化概念；本机需启动 Redis 服务（Windows 可用 Memurai 或 WSL，macOS 用 `brew install redis && redis-server`，Linux 用 `apt install redis-server`）。

---

## 一、Redis 基础认知：为什么它这么快

### 1.1 为什么需要它

> 💡 **为什么需要 Redis？**

你的网站首页查询每次都打数据库 200ms，高并发时数据库直接被拖垮。你想要一个"临时存放热点数据、读取极快"的中间层——这就是 Redis。Redis 是开源的**基于内存的键值数据库**，单机读写性能可达 10 万次/秒，常被用作缓存、计数器、消息队列、排行榜存储，是后端系统的"性能保险丝"。

### 1.2 怎么用：先理解为什么快

Redis 之所以快，有三个关键设计：

- **基于内存**：数据全部存在内存里，避开磁盘 IO（内存访问纳秒级，磁盘毫秒级，相差 10 万倍）。
- **单线程 + IO 多路复用**：核心命令处理是单线程的，避免多线程切换与锁竞争；同时用 epoll/kqueue 在一个线程内监听 thousands 个连接，谁有数据就处理谁，不阻塞等待。
- **简单数据结构**：内置 String/List/Hash/Set/ZSet 等紧凑结构，操作复杂度多为 O(1) 或 O(log N)。

单线程为什么不慢？因为瓶颈不在 CPU，而在网络与内存。Redis 单线程已能把 10Gbps 网卡打满，多线程反而引入锁开销。

### 1.3 试一试：连通性测试

```python
# 前置：本机需启动 Redis 服务
# 启动方式：终端执行 redis-server（默认监听 127.0.0.1:6379）

import redis                                  # pip install redis

r = redis.Redis(                              # 创建 Redis 客户端
    host='127.0.0.1',                          # Redis 服务地址
    port=6379,                                 # 默认端口
    db=0,                                      # 使用 0 号数据库（Redis 默认有 16 个 db）
    decode_responses=True                      # 自动把字节解码成字符串，否则返回 b'...'
)

print(r.ping())                               # PING 命令，测试连通性
# 预期输出：True（服务在线返回 PONG，redis-py 转 True）
```

### 1.4 常见坑

- **坑 1：以为 Redis 单线程就一定慢** — 实测单机 10 万 QPS。慢的是误用命令（如 `KEYS *` 全表扫描），不是单线程本身。
- **坑 2：把 Redis 当持久数据库用** — 内存有限且断电会丢数据（即便有持久化，也有窗口期）。Redis 定位是缓存/临时数据，核心业务数据仍要落 MySQL。
- **坑 3：生产环境不设密码** — 默认无密码，公网暴露的 Redis 是黑客最爱（勒索、挖矿、SSH 公钥注入）。务必 `requirepass` 或用 ACL。

### 1.5 进阶

Redis 6.0 引入多线程 IO（命令执行仍单线程，仅网络读写多线程），进一步榨干带宽；Redis Cluster 提供分片集群；Sentinel 哨兵模式做主从自动故障转移。

---

## 二、redis-py 客户端：连接池与连接管理

### 2.1 为什么需要它

> 💡 **为什么需要 ConnectionPool？**

每次操作都新建 TCP 连接（三次握手 + AUTH 认证）开销很大。高并发场景下你写了 100 个请求，结果 80% 时间花在建立连接上。`ConnectionPool`（连接池）预先建好一批连接复用，把连接建立成本摊薄到一次。

### 2.2 怎么用

```python
import redis

# 方式 1：Redis() 内部自动维护连接池（推荐日常使用）
r = redis.Redis(
    host='127.0.0.1',
    port=6379,
    decode_responses=True,                     # 自动解码字节为 str
    socket_timeout=5,                          # 读写超时 5 秒，避免网络挂起卡死
    socket_connect_timeout=5,                  # 连接建立超时
    retry_on_timeout=True                      # 超时自动重试一次
)

# 方式 2：显式连接池（需要对池做精细控制时）
pool = redis.ConnectionPool(
    host='127.0.0.1',
    port=6379,
    max_connections=50,                        # 池最大连接数，防止连接泄露拖垮服务
    decode_responses=True
)
r2 = redis.Redis(connection_pool=pool)

# 方式 3：从 URL 创建（配置文件常用）
r3 = redis.from_url('redis://:password@127.0.0.1:6379/0')

print(r.ping())                                # True
print(r2.ping())                               # True
print(r3.ping())                               # True
# 预期输出：三个 True
```

### 2.3 常见坑

- **坑 1：`decode_responses=False`（默认）导致到处 `b'...'`** — 字节串拼接、JSON 解析都报错。Web 项目一律 `decode_responses=True`。
- **坑 2：每个请求 new 一个 Redis 客户端** — 这样连接池形同虚设。正确做法：全局建一个 `r = redis.Redis(...)`，整个进程复用（线程安全）。
- **坑 3：`max_connections` 设得过大** — 池太大占满 Redis 服务端连接数（默认 max-clients 10000），影响其他服务。50~200 通常够用。

### 2.4 进阶

`BlockingConnectionPool` 在池满时阻塞等待而非抛异常，适合后台任务；`Sentinel` 客户端自动发现主节点；`ClusterClient` 用于 Redis Cluster 分片集群。

---

## 三、5 大基础数据类型

Redis 的强大在于"不仅存字符串，还能存结构化数据"。5 大类型各有所长，选对类型能让操作复杂度从 O(N) 降到 O(1)。

### 3.1 String（字符串）

> 💡 **为什么需要 String？**

最基础也最常用。缓存用户信息、计数器、限流标记、分布式锁值——本质上"一个键对应一个值"的场景都用 String。String 的"值"不仅可以是文本，还能是数字（直接支持自增）、甚至二进制（存图片、序列化对象）。

**怎么用**：`set` / `get` / `incr` / `decr` / `setex`（带过期）/ `setnx`（不存在才设）。

```python
import redis
import json

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景 1：缓存用户信息（JSON 序列化）
user = {'id': 1, 'name': '张三', 'age': 28}
r.set('user:1', json.dumps(user, ensure_ascii=False))   # set 写入，键 user:1
cached = r.get('user:1')                                 # get 读取
print(json.loads(cached))                                # 反序列化回字典
# 预期输出：{'id': 1, 'name': '张三', 'age': 28}

# 场景 2：计数器（文章阅读量）
r.set('article:100:views', 0)                            # 初始化阅读量 0
r.incr('article:100:views')                              # +1，返回新值
r.incr('article:100:views')                              # +1
r.incrby('article:100:views', 10)                        # +10
print(r.get('article:100:views'))                        # 读当前值
# 预期输出：12

# 场景 3：带过期的验证码
r.setex('sms:code:13800000000', 300, '123456')           # 300 秒后自动删除
print(r.ttl('sms:code:13800000000'))                     # 剩余生存时间（秒）
# 预期输出：300（或略小，例如 299）
```

**常见坑**：
- **坑 1：存大对象未压缩** — 单个 String 上限 512MB，但存 1MB 以上 JSON 会拖慢网络。建议 >100KB 就压缩或拆分。
- **坑 2：用 `incr` 操作非数字字符串** — 会报错 `value is not an integer`。incr 只对能解析为整数的值有效。
- **坑 3：键命名随意** — 推荐冒号分隔的命名空间 `业务:实体:属性`（如 `user:1:profile`），方便 `SCAN` 与监控。

---

### 3.2 List（列表）

> 💡 **为什么需要 List？**

List 是有序、可重复的字符串链表，两端插入弹出都是 O(1)。它是天然的**队列**：LPUSH 入队、RPOP 出队即先进先出；也能做**最新 N 条记录**：LPUSH + LTRIM 保留前 100 条。

**怎么用**：`lpush` / `rpush` / `lpop` / `rpop` / `lrange` / `llen` / `ltrim`。

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景 1：简单消息队列
r.delete('queue:tasks')                                  # 清空旧数据，便于复现
r.rpush('queue:tasks', 'task1')                          # 右侧入队
r.rpush('queue:tasks', 'task2', 'task3')                 # 批量入队
task = r.lpop('queue:tasks')                             # 左侧出队（FIFO）
print(task)                                              # 取出第一个
print(r.lrange('queue:tasks', 0, -1))                    # 查看剩余全部（0 到 -1 表示全范围）
# 预期输出：task1  /  ['task2', 'task3']

# 场景 2：最新 5 条浏览历史
r.delete('history:user:1')
for pid in ['p100', 'p101', 'p102', 'p103', 'p104', 'p105']:
    r.lpush('history:user:1', pid)                       # 每次浏览插到队头
    r.ltrim('history:user:1', 0, 4)                      # 只保留前 5 条
print(r.lrange('history:user:1', 0, -1))
# 预期输出：['p105', 'p104', 'p103', 'p102', 'p101']（最新在前，p100 被裁掉）
```

**常见坑**：
- **坑 1：用 List 当持久队列** — List 没有消费确认机制，消费者取走后崩溃就丢数据。可靠性场景用 Stream（Redis 5.0+）。
- **坑 2：`LINDEX` 取中间元素慢** — List 是链表，按索引访问是 O(N)。频繁随机访问改用 Hash 或 Sorted Set。
- **坑 3：队列积压不报警** — LPUSH 一直进、RPOP 处理不过来，List 越来越大占内存。监控 `LLEN` 上限。

---

### 3.3 Hash（哈希表）

> 💡 **为什么需要 Hash？**

存一个用户对象，如果用 String+JSON，改一个字段都要把整个对象读出、改、写回。Hash 让每个字段独立存取，`HSET user:1 age 29` 只改年龄不动其他字段——**适合存对象的结构化属性**。

**怎么用**：`hset` / `hget` / `hgetall` / `hincrby` / `hdel` / `hexists`。

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景：用户资料存储（字段级更新）
r.delete('user:1')
r.hset('user:1', mapping={                               # 一次性设置多个字段
    'name': '李四',
    'age': 25,
    'city': '北京',
    'email': 'lisi@example.com'
})
r.hset('user:1', 'age', 26)                              # 仅更新 age 字段
r.hincrby('user:1', 'age', 1)                            # age 自增 1
print(r.hget('user:1', 'age'))                           # 读单个字段
print(r.hgetall('user:1'))                               # 读全部字段（返回 dict）
print(r.hexists('user:1', 'email'))                      # 字段是否存在
# 预期输出：27  /  {'name':'李四','age':'27','city':'北京','email':'lisi@example.com'}  /  True
```

**常见坑**：
- **坑 1：每个 Hash 超大** — 单 Hash 2^32-1 个字段，但实际 >1000 字段时 `HGETALL` 会卡。大对象拆分或用 `HSCAN` 增量遍历。
- **坑 2：把 ID 当字段名** — `hset('user:1', '1', 'value')` 字段名是数字字符串没问题，但语义混乱。字段名要可读。
- **坑 3：Hash 与 String+JSON 选错** — 频繁改单字段用 Hash；几乎不改、整体读写用 String+JSON（更省内存）。

---

### 3.4 Set（集合）

> 💡 **为什么需要 Set？**

Set 是无序、不重复的字符串集合，支持交集/并集/差集运算。它是"标签系统"和"去重容器"的天然选择：用户标签、点赞用户、共同好友、独立访客统计。

**怎么用**：`sadd` / `smembers` / `sismember` / `srem` / `sinter` / `sunion` / `sdiff` / `scard`。

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景：共同好友（集合交集）
r.delete('friends:u1', 'friends:u2')
r.sadd('friends:u1', 'A', 'B', 'C', 'D')                 # 用户1的好友
r.sadd('friends:u2', 'C', 'D', 'E', 'F')                 # 用户2的好友
common = r.sinter('friends:u1', 'friends:u2')            # 交集
print('共同好友:', common)
print('u1 独有好友:', r.sdiff('friends:u1', 'friends:u2'))   # 差集
print('所有好友:', r.sunion('friends:u1', 'friends:u2'))      # 并集
print('u1 好友数:', r.scard('friends:u1'))                   # 集合大小
# 预期输出：共同好友: {'C','D'}  /  u1 独有: {'A','B'}  /  所有: {'A','B','C','D','E','F'}  /  u1 好友数: 4
```

**常见坑**：
- **坑 1：用 Set 存大量数据后 `SMEMBERS` 拉全量** — 几百万元素一次性返回会阻塞 Redis。改用 `SSCAN` 增量遍历，或只 `SISMEMBER` 判断存在性。
- **坑 2：需要排序时用 Set** — Set 无序。排行榜场景必须用 Sorted Set。
- **坑 3：误以为 Set 有序** — 返回顺序不固定，依赖顺序会踩坑。

---

### 3.5 Sorted Set（有序集合，ZSet）

> 💡 **为什么需要 Sorted Set？**

排行榜是高频需求：游戏积分榜、热搜榜、销量榜。Set 做不到排序，List 做不到按分数查。Sorted Set（简称 ZSet）每个元素带一个 score，自动按 score 排序，且支持范围查询——**排行榜的不二之选**。

**怎么用**：`zadd` / `zrange` / `zrevrange` / `zscore` / `zrank` / `zincrby` / `zrangebyscore`。

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景：游戏积分排行榜
r.delete('rank:game')
r.zadd('rank:game', {'玩家A': 1500, '玩家B': 2000, '玩家C': 1800, '玩家D': 2000})
r.zincrby('rank:game', 100, '玩家A')                     # 玩家A 加 100 分
print('Top 3（降序）:', r.zrevrange('rank:game', 0, 2, withscores=True))   # withscores 带分数
print('玩家A 排名:', r.zrevrank('rank:game', '玩家A'))                    # 0 表示第 1 名
print('玩家A 分数:', r.zscore('rank:game', '玩家A'))
print('分数 >=1800 的玩家:', r.zrangebyscore('rank:game', 1800, '+inf'))   # 范围查询
# 预期输出：
# Top 3: [('玩家B', 2000.0), ('玩家D', 2000.0), ('玩家A', 1600.0)]  （B、D 同分按字典序）
# 玩家A 排名: 2
# 玩家A 分数: 1600.0
# 分数 >=1800 的玩家: ['玩家C', '玩家D', '玩家B']
```

**常见坑**：
- **坑 1：同分时排序"乱"** — 同 score 元素按字典序排，可能与预期不符。需要严格区分名次时，score 用"主分*1e6+时间戳"等编码方式。
- **坑 2：`ZRANGE` 默认升序** — 排行榜要降序得用 `ZREVRANGE` 或加 `rev=True`（redis-py 5.0+）。
- **坑 3：超大 ZSet 的 `ZRANGE 0 -1`** — 全量返回慢。用 `ZRANGEBYSCORE` 分页。

---

## 四、键操作与过期时间

### 4.1 为什么需要它

> 💡 **为什么需要过期时间？**

缓存不能无限增长。验证码 5 分钟后失效、Session 30 分钟过期、热点数据 1 小时刷新——`expire` 让键自动过期删除，是 Redis 内存管理的核心机制。

### 4.2 怎么用

```python
import redis
import time

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 设置与读取过期
r.set('temp:key', 'hello')
r.expire('temp:key', 60)                                  # 60 秒后过期
print(r.ttl('temp:key'))                                  # 剩余秒数；-1 表示永不过期，-2 表示键不存在
r.persist('temp:key')                                     # 移除过期，变永久
print(r.ttl('temp:key'))                                  # -1
# 预期输出：60（或略小）  /  -1

# 创建时直接带过期
r.setex('code:1', 10, '123456')                           # 10 秒过期
r.set('code:2', '654321', ex=10)                          # ex 参数同样效果

# 键存在性检查
print(r.exists('temp:key'))                               # 1 存在，0 不存在
print(r.exists('not:exist'))                              # 0

# 键查找：KEYS vs SCAN
r.mset({f'k:{i}': i for i in range(5)})                  # 批量写入 k:0~k:4
print(r.keys('k:*'))                                      # 模式匹配（生产禁用！会阻塞）
# 推荐用法：SCAN 增量遍历
cursor = 0
all_keys = []
while True:
    cursor, batch = r.scan(cursor=cursor, match='k:*', count=2)   # count 是提示数，非精确
    all_keys.extend(batch)
    if cursor == 0:
        break
print('SCAN 结果:', all_keys)
# 预期输出：['k:0','k:1','k:2','k:3','k:4']（顺序可能不同）

# 删除
r.delete('temp:key')                                      # 删除单个
r.delete(*['k:0','k:1'])                                  # 删除多个
```

### 4.3 常见坑

- **坑 1：生产环境用 `KEYS *`** — 全表扫描阻塞 Redis 数秒，所有请求堆积。永远用 `SCAN`，它游标式遍历不阻塞。
- **坑 2：忘设过期导致内存爆炸** — 缓存键永不过期，几个月后 Redis 撑爆。养成"写缓存必带 ex"的习惯。
- **坑 3：以为 `expire` 会"暂停"键的访问** — 过期不影响读写，到期那一刻才被惰性删除或定期删除。
- **坑 4：DEL 大 key 阻塞** — 删除几十万元素的 List/Hash 会卡几百毫秒。Redis 4.0+ 用 `UNLINK` 异步删除。

### 4.4 进阶

过期策略：惰性删除（访问时检查）+ 定期删除（每秒扫一批）。内存满时按 `maxmemory-policy` 淘汰，常用 `allkeys-lru`（淘汰最久未用）。`OBJECT IDLETIME` 查键空闲时间，用于排查冷数据。

---

## 五、发布订阅（Pub/Sub）

### 5.1 为什么需要它

> 💡 **为什么需要 Pub/Sub？**

实时聊天、实时通知、直播弹幕——这些场景需要"消息一发出，所有在线的人立刻收到"。轮询数据库既慢又费资源。Pub/Sub（Publish/Subscribe）模式让发送方不关心谁在收，接收方订阅频道即可——解耦且实时。

### 5.2 怎么用

```python
import redis
import threading
import time

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 订阅端：必须用独立的客户端连接（订阅状态下不能发其他命令）
def subscriber():
    sub = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)
    pubsub = sub.pubsub()
    pubsub.subscribe('news:tech')                         # 订阅 news:tech 频道
    print('订阅者就绪')
    for msg in pubsub.listen():                           # 阻塞监听
        if msg['type'] == 'message':                      # 过滤掉订阅确认消息
            print(f'收到: {msg["data"]}')
            break

threading.Thread(target=subscriber, daemon=True).start()
time.sleep(0.5)                                           # 等订阅者就绪

# 发布端
r.publish('news:tech', 'Redis 8.0 发布了！')               # 向频道发消息
# 预期输出：
# 订阅者就绪
# 收到: Redis 8.0 发布了！
```

### 5.3 常见坑

- **坑 1：消息不持久** — Pub/Sub 是"发即弃"，订阅者不在线就丢消息。需要可靠投递用 Stream（Redis 5.0+）或专业 MQ（Kafka/RabbitMQ）。
- **坑 2：慢订阅者拖慢 Redis** — Redis 输出缓冲区满会强制断开订阅者。慢消费者要异步处理。
- **坑 3：一个连接既订阅又发布** — 订阅模式下该连接只能执行 SUBSCRIBE/UNSUBSCRIBE/PSUBSCRIBE/PUNSUBSCRIBE/PING。务必用独立连接。

### 5.4 进阶

`PSUBSCRIBE` 按模式订阅（如 `news:*`）；Stream 是 Pub/Sub 的"持久版"，支持消费组与 ACK；高吞吐场景仍推荐 Kafka。

---

## 六、管道 Pipeline 批量操作

### 6.1 为什么需要它

> 💡 **为什么需要 Pipeline？**

逐条 `r.set()` 每次都要走一次网络往返（RTT）。本地 1ms RTT 看 1000 条命令要 1 秒。Pipeline 把 1000 条命令打包一次发送、一次接收，省 999 次网络往返——**批量场景的提速利器**。

### 6.2 怎么用

```python
import redis
import time

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 对比：逐条 vs Pipeline
N = 1000

# 逐条（慢）
start = time.time()
for i in range(N):
    r.set(f'slow:{i}', i)
print(f'逐条 {N} 次: {time.time()-start:.3f}s')

# Pipeline（快）
start = time.time()
pipe = r.pipeline()                                       # 开启管道
for i in range(N):
    pipe.set(f'fast:{i}', i)                              # 命令进队列，未发送
pipe.execute()                                            # 一次性发送并执行
print(f'Pipeline {N} 次: {time.time()-start:.3f}s')
# 预期输出：逐条耗时显著大于 Pipeline（本地差距 5~20 倍，远程网络差距 50~100 倍）

# 事务式 Pipeline（配合 MULTI/EXEC，下节细讲）
pipe = r.pipeline(transaction=True)
pipe.set('a', 1)
pipe.incr('a')
pipe.get('a')
print(pipe.execute())                                     # 返回每条命令的结果列表
# 预期输出：[True, 2, '2']
```

### 6.3 常见坑

- **坑 1：Pipeline 命令太多撑爆内存** — 一次塞 100 万条命令，Redis 服务端缓冲区爆。分批每 1000~10000 条 execute 一次。
- **坑 2：以为 Pipeline 是原子的** — 默认 Pipeline 只是"打包发送"，中间可能插入其他客户端命令。需要原子性用事务或 Lua。
- **坑 3：把 Pipeline 当事务用却出错不回滚** — 普通 Pipeline 某条失败后续仍执行。要原子性用 MULTI/EXEC。

### 6.4 进阶

`pipe.transaction(func, *keys)` 把 WATCH+MULTI+EXEC 封装成乐观锁；集群模式下 Pipeline 自动路由到对应节点。

---

## 七、事务（MULTI/EXEC）与 Lua 脚本

### 7.1 为什么需要它

> 💡 **为什么需要事务？**

转账场景：A 扣 100、B 加 100，必须同时成功或同时失败。如果中间被其他命令插入（比如 B 此时被查询余额），数据可能不一致。`MULTI/EXEC` 把多条命令打包成原子执行序列；Lua 脚本更进一步，整个脚本在 Redis 内原子执行，还能做条件判断。

### 7.2 怎么用

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景 1：MULTI/EXEC 事务
r.set('balance:A', '500')
r.set('balance:B', '300')

pipe = r.pipeline(transaction=True)                       # transaction=True 即 MULTI/EXEC
pipe.decrby('balance:A', 100)                             # A 扣 100（命令入队，未执行）
pipe.incrby('balance:B', 100)                             # B 加 100
results = pipe.execute()                                  # EXEC：原子执行
print('事务结果:', results)
print('A 余额:', r.get('balance:A'))
print('B 余额:', r.get('balance:B'))
# 预期输出：事务结果: [400, 400]  /  A 余额: 400  /  B 余额: 400

# 场景 2：WATCH 乐观锁（防止并发修改）
def transfer(from_key, to_key, amount):
    with r.pipeline() as pipe:
        while True:
            try:
                pipe.watch(from_key)                      # 监视 from_key
                from_val = int(pipe.get(from_key))
                if from_val < amount:
                    pipe.unwatch()
                    return False                          # 余额不足
                pipe.multi()                              # 开启事务
                pipe.decrby(from_key, amount)
                pipe.incrby(to_key, amount)
                pipe.execute()                            # 如果 from_key 被改过，抛 WatchError
                return True
            except redis.WatchError:
                continue                                  # 重试

r.set('balance:A', '500')
r.set('balance:B', '300')
print('转账结果:', transfer('balance:A', 'balance:B', 100))
# 预期输出：转账结果: True

# 场景 3：Lua 脚本（原子条件操作）
# 用途：仅当键值等于预期时才删除（CAS 操作，分布式锁释放常用）
lua_script = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('del', KEYS[1])
else
    return 0
end
"""
r.set('lock:resource1', 'owner_token_abc')
# 正确 token 删除
print(r.eval(lua_script, 1, 'lock:resource1', 'owner_token_abc'))   # 1 表示删除成功
# 错误 token 不删
r.set('lock:resource1', 'owner_token_abc')
print(r.eval(lua_script, 1, 'lock:resource1', 'wrong_token'))        # 0 表示未删
# 预期输出：1  /  0
```

### 7.3 常见坑

- **坑 1：以为 Redis 事务支持回滚** — Redis 事务中某条命令语法错误会跳过继续执行，不回滚。这是与 MySQL 事务最大的不同。设计上要保证命令正确性。
- **坑 2：WATCH 后忘记重新 `multi()`** — WATCH 后必须先 multi 再 execute；直接 execute 不会进事务模式。
- **坑 3：Lua 脚本执行过久阻塞 Redis** — Lua 是原子执行，期间整个 Redis 卡住。脚本要短小，禁止循环大集合、禁止调用慢命令。

### 7.4 进阶

`EVALSHA` 用脚本 SHA1 缓存避免重复传输脚本；Redis 7.0 引入 Functions 替代 EVAL；Lua 内不能访问系统时间与随机数（保证主从一致）。

---

## 八、持久化基础认知（RDB / AOF）

### 8.1 为什么需要它

> 💡 **为什么需要持久化？**

Redis 数据在内存里，重启就丢。但缓存重启重建即可，而某些场景（如订单状态、计数器）希望重启后能恢复。RDB（Redis DataBase）与 AOF（Append Only File）两种持久化机制，分别对应"快照"与"日志"，权衡性能与数据安全。

### 8.2 怎么用（认知层面，配置在 redis.conf）

**RDB（快照）**：周期性把内存全量数据写到 dump.rdb 文件。触发条件如"300 秒内 10 次写操作"。优点：文件小、恢复快；缺点：宕机会丢最后一次快照后的数据。

**AOF（日志）**：把每条写命令追加到 appendonly.aof。优点：最多丢 1 秒（`appendfsync everysec`）；缺点：文件大、恢复慢。

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 手动触发 RDB（生产慎用，会 fork 子进程占内存）
print(r.bgsave())                                        # 后台异步保存
# 预期输出：True

# 查看持久化状态
info = r.info('persistence')                              # 持久化相关信息
print('RDB 最近一次保存:', info.get('rdb_last_save_time'))
print('AOF 是否启用:', info.get('aof_enabled', 0))         # 0 未启用，1 已启用
# 预期输出：rdb_last_save_time 是 Unix 时间戳；aof_enabled 取决于配置
```

### 8.3 常见坑

- **坑 1：以为开了持久化就万无一失** — RDB 有窗口期、AOF 也有 fsync 间隔。极致安全用 RDB+AOF 混合 + 主从复制。
- **坑 2：AOF 文件越来越大** — AOF 是追加写，重复命令也记。定期 `BGREWRITEAOF` 压缩，或开 `auto-aof-rewrite-percentage`。
- **坑 3：fork 慢导致主线程卡** — 大内存实例 fork 子进程耗几百毫秒。控制单实例内存 <10GB 或用支持无 fork 的存储。

### 8.4 进阶

Redis 4.0+ 支持 RDB+AOF 混合持久化（AOF 文件头是 RDB 快照，尾部是增量命令），兼顾恢复速度与数据安全；生产推荐此模式。

---

## 九、实战场景

### 9.1 缓存（Cache）

```python
import redis
import json
import time

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

def get_user(user_id):
    cache_key = f'user:{user_id}'
    cached = r.get(cache_key)
    if cached:
        print('命中缓存')
        return json.loads(cached)
    print('未命中，查数据库')
    user = {'id': user_id, 'name': '王五', 'age': 30}    # 模拟 DB 查询
    r.setex(cache_key, 3600, json.dumps(user))           # 缓存 1 小时
    return user

print(get_user(1))                                        # 第一次未命中
print(get_user(1))                                        # 第二次命中
# 预期输出：未命中，查数据库 / {'id':1,...}  ；命中缓存 / {'id':1,...}
```

**缓存三大坑**：
- **缓存穿透**：查不存在的 key，每次都打 DB。用空值缓存或布隆过滤器。
- **缓存击穿**：热点 key 过期瞬间大量请求打 DB。用互斥锁或永不过期+后台刷新。
- **缓存雪崩**：大量 key 同时过期。过期时间加随机抖动 `ex = 3600 + random.randint(0,300)`。

---

### 9.2 计数器（Counter）

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景：API 限流（每分钟最多 100 次）
def api_rate_limit(user_id, limit=100, window=60):
    key = f'rate:{user_id}'
    current = r.incr(key)                                 # 计数 +1
    if current == 1:
        r.expire(key, window)                             # 第一次访问设过期
    if current > limit:
        return False                                      # 超限拒绝
    return True

for i in range(105):
    allowed = api_rate_limit('user_001')
    if not allowed:
        print(f'第 {i+1} 次请求被限流')
        break
# 预期输出：第 101 次请求被限流（精确限流，原子操作）
```

---

### 9.3 排行榜（Leaderboard）

```python
import redis

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

# 场景：电商商品销量榜
r.delete('rank:sales')
r.zadd('rank:sales', {'商品A': 156, '商品B': 320, '商品C': 89, '商品D': 410})

# 每次下单更新销量
r.zincrby('rank:sales', 1, '商品A')
r.zincrby('rank:sales', 5, '商品C')

# 取 Top 3
top3 = r.zrevrange('rank:sales', 0, 2, withscores=True)
print('销量 Top 3:')
for i, (name, score) in enumerate(top3, 1):
    print(f'  {i}. {name} - {int(score)} 件')
# 预期输出：
#   1. 商品D - 410 件
#   2. 商品B - 320 件
#   3. 商品A - 157 件
```

---

### 9.4 分布式锁（Distributed Lock）

> 💡 **为什么需要分布式锁？**

多台服务器同时跑定时任务，希望同一时刻只有一个执行。单机用 `threading.Lock` 即可，跨机器就要靠 Redis——所有节点都来抢同一个 key，抢到的才能执行。

**最简实现（SETNX 思路）**：

```python
import redis
import time
import uuid

r = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)

def acquire_lock(lock_name, timeout=10, acquire_timeout=5):
    """尝试获取锁，成功返回 token，失败返回 None"""
    token = str(uuid.uuid4())                             # 唯一标识，防止误删别人的锁
    end = time.time() + acquire_timeout
    while time.time() < end:
        # SET key value NX EX seconds：不存在才设 + 自动过期（原子）
        if r.set(lock_name, token, nx=True, ex=timeout):
            return token
        time.sleep(0.1)
    return None

def release_lock(lock_name, token):
    """释放锁：必须用 Lua 脚本保证"检查+删除"原子性"""
    lua = """
    if redis.call('get', KEYS[1]) == ARGV[1] then
        return redis.call('del', KEYS[1])
    else
        return 0
    end
    """
    return r.eval(lua, 1, lock_name, token)

# 使用
lock = acquire_lock('job:cleanup', timeout=30)
if lock:
    try:
        print('获得锁，执行任务...')
        time.sleep(1)
    finally:
        release_lock('job:cleanup', lock)                 # 必须在 finally 释放
else:
    print('获取锁失败，已有其他实例在执行')
# 预期输出：获得锁，执行任务...
```

**⚠️ SETNX 的坑（必须避开）**：

- **坑 1：SETNX + EXPIRE 两步非原子** — 旧写法 `setnx` 成功后 `expire`，若两步之间崩溃，锁永不过期导致死锁。正确做法：用 `SET key value NX EX seconds` 一条命令搞定（Redis 2.6.12+）。
- **坑 2：业务执行超时锁被自动释放，又被别人拿到** — A 持锁 10 秒，业务跑了 15 秒，第 11 秒 B 拿到锁，此时 A、B 都以为自己是锁主。需要"看门狗"机制（如 Redisson 的 watchdog）定时续期。
- **坑 3：释放锁时直接 DEL** — A 业务超时，锁被 B 拿到，A 执行完直接 `del` 把 B 的锁删了。必须用 token + Lua 脚本"检查值再删"。

**Redlock 思路（多节点容错）**：

单 Redis 实例的锁在主从故障切换时可能丢失（主节点宕机，从节点升主但锁未同步）。Redlock 由 Redis 作者提出：在 N（通常 5）个独立 Redis 实例上同时申请锁，超过半数（N/2+1）成功才算获锁。它牺牲少量性能换取更高的可用性，但仍有争议（网络分区、时钟漂移问题）。生产环境推荐用 Redlock 的成熟实现（如 Redisson），而非自己手写。

---

## 十、横向对比：Redis vs Memcached

### 10.1 为什么对比

> 💡 **为什么对比 Redis 和 Memcached？**

两者都是主流内存缓存，定位相似但能力差异大。选错会让简单需求复杂化（用 Memcached 存复杂结构要自己序列化），或让简单场景变重（小项目用 Redis 集群过于杀鸡用牛刀）。

### 10.2 核心差异对比

| 维度 | Redis | Memcached |
|------|-------|-----------|
| **数据结构** | String/List/Hash/Set/ZSet/Stream 等 | 仅 String（KV） |
| **持久化** | RDB + AOF，可重启恢复 | 无，重启全丢 |
| **单机性能** | ~10 万 QPS | ~10 万 QPS（略快，因更简单） |
| **集群** | Redis Cluster 原生分片 | 客户端分片，无内置集群 |
| **内存效率** | 中等（结构有开销） | 高（仅 KV，更紧凑） |
| **过期策略** | 惰性+定期，支持 LRU/LFU | 惰性删除 + LRU |
| **事务** | MULTI/EXEC + Lua | 无 |
| **发布订阅** | 内置 Pub/Sub | 无 |
| **线程模型** | 单线程（6.0+ 多线程 IO） | 多线程 |
| **最大 Value** | 512MB | 1MB |
| **生态** | 丰富（Stack/JSON/Search 模块） | 简洁，专注缓存 |

### 10.3 选型指南

- **选 Memcached**：
  - 纯 KV 缓存，不需要复杂数据结构
  - 多线程场景下 memcached 利用率更高
  - 极致简单、极致稳定，不需要持久化

- **选 Redis**：
  - 需要复杂数据结构（排行榜、队列、集合运算）
  - 需要持久化或主从复制
  - 需要事务、Lua、Pub/Sub
  - 99% 的现代项目首选

- **实战建议**：新项目无脑 Redis。Memcached 仅在"已有大量 Memcached 沉淀、且只需纯缓存"的存量系统维护。

---

## 十一、⚠️ 法律与道德提示

Redis 常被用作"快取"，但便利不等于可以为所欲为。请务必遵守以下底线：

- **不要存储敏感隐私数据**：身份证号、银行卡号、密码、生物特征等不应直接存 Redis。即便加密，缓存层也是攻击面。需要时用脱敏值或不可逆哈希。
- **生产环境必须设密码**：`requirepass` 或 ACL 用户体系，禁止 `127.0.0.1` 直连无密码暴露公网。历年因无密码 Redis 被黑的案例无数。
- **避免未授权访问**：Redis 端口（6379）不应对公网开放，用防火墙/安全组限制来源 IP；云上用 VPC 隔离。
- **遵守数据合规**：存用户数据要符合《个人信息保护法》《GDPR》等法规，提供删除接口；缓存也要能"被遗忘"。
- **不要用 Redis 做违法用途**：如存储盗版内容索引、规避版权、灰产数据等。
- **生产操作留痕**：`CONFIG SET`、`FLUSHALL`、`FLUSHDB` 等高危命令在 redis.conf 用 `rename-command` 改名或禁用，避免误操作或恶意调用。

---

## 十二、📖 知识扩展：常被忽略但重要的知识点

对照主流 Redis 入门教程大纲，补充以下高频但易遗漏点：

- **Bitmap 与 HyperLogLog**：Bitmap 用 String 实现"位图"，适合签到打卡（1 亿用户只占 12MB）；HyperLogLog 是基数估计算法，统计 UV 误差 0.81%、固定 12KB 内存。
- **Geo 地理位置**：`GEOADD`/`GEORADIUS` 基于 Sorted Set 实现，可查"附近的人/店"，精度有限但够用。
- **Stream 消息流**：Redis 5.0+ 引入，支持消费组与 ACK，是 Pub/Sub 的"持久可靠版"，可轻量替代 Kafka。
- **过期键的内存回收**：惰性删除（访问时检查）+ 定期删除（每 100ms 抽样），加上 `maxmemory-policy` 淘汰策略（allkeys-lru、volatile-lfu 等）。
- **主从复制与读写分离**：主节点写、从节点读，分担读压力；复制是异步的，存在延迟；从节点默认禁止写。
- **哨兵 Sentinel**：监控主节点健康，自动故障转移，客户端通过 Sentinel 拿主节点地址。
- **Cluster 集群**：16384 个槽位分片，每个节点负责一部分，客户端用 CRC16 路由；跨槽位操作需 hash tag。

---

## ✅ 你已经学会了什么

请逐项自检，能勾选才算掌握：

### 基础认知
- [ ] 我能解释 Redis 为什么快（内存 + 单线程 + IO 多路复用）
- [ ] 我知道 Redis 定位是缓存而非持久数据库
- [ ] 我会用 `ping` 测试连通性

### 客户端与连接
- [ ] 我会用 `redis.Redis` 连接，理解 `decode_responses` 的作用
- [ ] 我知道 `ConnectionPool` 的作用，并能在全局复用客户端
- [ ] 我会从 URL 创建客户端

### 5 大数据类型
- [ ] 我能用 String 做缓存、计数器、带过期验证码
- [ ] 我能用 List 做队列和"最新 N 条"历史
- [ ] 我能用 Hash 存对象并做字段级更新
- [ ] 我能用 Set 做标签、共同好友（交集/并集/差集）
- [ ] 我能用 Sorted Set 做排行榜（zadd/zincrby/zrevrange）
- [ ] 我能根据场景选对数据类型

### 键操作与过期
- [ ] 我会用 `expire`/`ttl`/`persist` 管理过期
- [ ] 我知道 `KEYS` 在生产禁用，会用 `SCAN` 增量遍历
- [ ] 我会用 `exists`/`delete`/`unlink`

### 高级功能
- [ ] 我能用 Pub/Sub 收发消息，并知道它不持久化
- [ ] 我能用 Pipeline 批量操作提速
- [ ] 我能用 MULTI/EXEC 做事务，并知道 Redis 事务不回滚
- [ ] 我能用 WATCH 做乐观锁
- [ ] 我能用 Lua 脚本做原子条件操作

### 持久化
- [ ] 我能区分 RDB（快照）和 AOF（日志）的优劣
- [ ] 我知道生产推荐 RDB+AOF 混合持久化

### 实战场景
- [ ] 我能实现缓存并避开穿透/击穿/雪崩
- [ ] 我能用 String 实现限流计数器
- [ ] 我能用 ZSet 实现排行榜
- [ ] 我能用 `SET NX EX` + Lua 实现安全的分布式锁
- [ ] 我知道 SETNX 两步非原子的坑，以及 Redlock 的多节点思路

### 选型与合规
- [ ] 我能区分 Redis 与 Memcached 并正确选型
- [ ] 我知道不在 Redis 存敏感隐私数据
- [ ] 我知道生产环境必须设密码、限制端口暴露

---

## 📚 延伸阅读

- **官方文档**：搜索 "Redis 官方命令手册"，重点看数据类型命令与配置项
- **redis-py 文档**：搜索 "redis-py readthedocs"，看 ConnectionPool/Lua/Cluster 章节
- **分布式锁**：搜索 "Redlock algorithm"，阅读 Redis 作者 Antirez 原文与 Martin Kleppmann 的争议讨论
- **缓存模式**：搜索 "Cache-Aside / Read-Through / Write-Through 区别"
- **相关库**：RedisOM（对象映射，类似 ORM）、RedisStack（Search/JSON/TimeSeries 模块）
- **运维方向**：Redis Sentinel 高可用、Redis Cluster 分片、慢查询日志、内存优化
- **实战项目**：在 Web 后端缓存层、限流中间件、实时排行榜、消息队列场景中应用
