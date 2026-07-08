# Redis数据结构、Java操作与集群持久化（Redis Data Structures, Java Client, Replication, Sentinel and Persistence）

> 📌 **适用版本**：Redis 7.x 通用；Java 示例以 Spring Boot 3.x、Spring Data Redis、Redisson 3.x 为参照。
> 🎯 **学习优先级**：必学：Redis 是 Java 后端高频中间件，缓存、计数、限流、锁和排行榜都依赖这些基础。
> 📖 **前置要求**：建议先看 13_MySQL基础、SQL与表设计.md、19_SpringBoot与安全框架.md。

---

## Redis 基础（Redis Basics）

> 💡 **为什么需要 Redis 基础？**
Redis（Remote Dictionary Server）是基于内存的数据结构存储系统，常用作缓存、计数器、排行榜、分布式锁和轻量消息组件。Java 项目访问 MySQL 如果每次都查数据库，高并发下会把连接池和磁盘 IO 打满；Redis 用内存读写承担热点访问，可以显著降低延迟。

### 怎么用
先理解 Redis 是单线程执行命令模型加多路复用网络 IO，而不是所有工作都单线程。学习顺序建议为：连接和认证、库和键、过期时间、基本数据类型、事务和 Lua、持久化、高可用。开发环境可用 Docker 启动 Redis，生产环境要配置密码、网络隔离、持久化、监控和备份。

横向对比：Redis 支持丰富数据结构和持久化，适合复杂缓存和原子操作；Memcached 更简单，主要做 KV 缓存；本地缓存如 Caffeine 延迟更低但不能跨节点共享。选型时，进程内热点读用本地缓存，跨节点共享或需要原子计数用 Redis。

### 试一试
```bash
redis-cli PING                 # 检查 Redis 是否可用，预期输出 PONG
redis-cli SET app:name demo    # 写入字符串键，预期输出 OK
redis-cli GET app:name         # 读取字符串键，预期输出 "demo"
redis-cli DEL app:name         # 删除测试键，预期输出 1
```
预期效果：Redis 正常响应，键能写入、读取和删除。

### ⚠️ 常见坑
- **坑 1：把 Redis 当数据库主存储** — Redis 可持久化但不等同关系数据库，关键业务数据仍要有主库。
- **坑 2：忽略 key 命名规范** — 建议使用 `业务:对象:标识`，例如 `user:profile:1001`，便于排查和批量管理。
- **坑 3：生产环境使用 KEYS** — `KEYS *` 会阻塞主线程；排查大键时优先用 `SCAN` 渐进遍历。

### 进阶说明
补充来源：Redis 官方文档把 Redis 定义为数据结构服务器，入门路径通常从命令、数据类型、持久化和高可用开始。

## 缓存概念（Caching Concepts）

> 💡 **为什么需要缓存概念？**
缓存（Cache）用较快、较近的存储保存热点数据，减少慢存储访问。比如商品详情页读多写少，每次都查 MySQL 会浪费资源；把商品详情缓存到 Redis，可以让大多数请求走内存。

### 怎么用
常见模式是旁路缓存（Cache Aside）：读请求先查 Redis，未命中再查数据库并回填；写请求先更新数据库，再删除或更新缓存。缓存必须设置过期时间（TTL，Time To Live），并考虑一致性、穿透、击穿和雪崩。读多写少、可容忍短暂不一致的数据最适合缓存。

横向对比：Cache Aside 简单通用，但一致性要靠业务控制；Read Through/Write Through 由缓存层代理读写，Java 业务较少直接使用；Write Behind 延迟写入吞吐高但丢数据风险更大。大多数 Spring Boot 业务先掌握 Cache Aside。

### 试一试
```bash
redis-cli SET product:1 '{"name":"book"}' EX 60  # 写入商品缓存并设置 60 秒过期，预期 OK
redis-cli TTL product:1                          # 查看剩余过期时间，预期为 0 到 60 的整数
redis-cli GET product:1                          # 读取缓存内容，预期返回 JSON 字符串
redis-cli DEL product:1                          # 清理测试键，预期输出 1
```
预期效果：缓存键带有过期时间，到期后自动删除。

### ⚠️ 常见坑
- **坑 1：缓存永不过期** — 热点旧数据可能长期存在；要设置 TTL 或主动失效策略。
- **坑 2：写库后直接更新复杂缓存** — 并发写容易覆盖新值；多数场景优先删除缓存，让下次读回填。
- **坑 3：所有数据都缓存** — 低频数据缓存收益低，还会浪费内存。

### 进阶说明
缓存命中率、平均响应时间、热点 key、内存淘汰和数据库回源量是缓存系统的核心观测指标。

## 数据类型（Data Types）

> 💡 **为什么需要 Redis 数据类型？**
Redis 数据类型不是简单的字符串集合，而是面向业务场景的结构。用对数据类型可以让计数、去重、队列、排行榜、时间线等操作变成原子命令，避免 Java 代码读出来再改回去造成并发错误。

### 怎么用
String 适合缓存对象 JSON、计数器和分布式锁值；Hash 适合对象字段缓存；List 适合简单队列和最新列表；Set 适合去重、集合交并差；Sorted Set（ZSet）适合排行榜；Stream 适合消息流；Bitmap、HyperLogLog、Geo 分别适合签到、基数统计和地理位置。入门时先掌握 String、Hash、List、Set、ZSet。

横向对比：对象整体读写用 String JSON 简单；字段频繁局部更新用 Hash 更合适。排行榜不要用 List 排序，应用 ZSet 的 score。简单消息队列可用 List，但需要消费组和消息确认时，Stream 更完整。

### 试一试
```bash
redis-cli SET counter 1                 # String 写入计数器，预期 OK
redis-cli INCR counter                  # 原子自增，预期 2
redis-cli HSET user:1 name Alice age 20 # Hash 写入用户字段，预期新增字段数
redis-cli ZADD rank 99 Alice 80 Bob     # ZSet 写入排行榜分数，预期新增成员数
redis-cli ZREVRANGE rank 0 0 WITHSCORES # 查询第一名，预期 Alice 和 99
redis-cli DEL counter user:1 rank       # 清理测试键，预期删除数量
```
预期效果：不同数据结构完成计数、对象字段和排行榜操作。

### ⚠️ 常见坑
- **坑 1：大对象都塞 String** — 单个 value 太大影响网络和内存；字段更新频繁可用 Hash。
- **坑 2：List 当可靠队列** — List 缺少消费组语义，可靠消息更适合 Stream 或专业 MQ。
- **坑 3：ZSet 分数设计随意** — 排行榜 score 要明确排序方向、并列策略和时间衰减规则。

### 进阶说明
补充来源：Redis 官方数据类型文档还包括 Streams、Geospatial、Bitmaps、Bitfields、Probabilistic 等类型；本文只把常见入门类型作为正文重点。

## 常用操作（Common Operations）

> 💡 **为什么需要常用操作？**
Redis 的威力来自原子命令和组合命令。比如限流用 `INCR` 加 `EXPIRE`，分布式锁用 `SET NX EX`，分页排行榜用 `ZREVRANGE`，这些操作如果拆到 Java 内存中做，会引入并发问题。

### 怎么用
掌握键操作：`EXISTS`、`EXPIRE`、`TTL`、`DEL`、`SCAN`；字符串操作：`GET`、`SET`、`INCR`；集合操作：`SADD`、`SISMEMBER`；排序集合操作：`ZADD`、`ZRANGE`、`ZREVRANGE`；事务可用 `MULTI/EXEC`，复杂原子逻辑可用 Lua 脚本。线上排查避免使用会阻塞的大范围命令。

横向对比：Redis 事务保证命令队列按顺序执行，但没有关系数据库那种回滚；Lua 脚本能保证脚本内命令原子执行，但脚本不能太慢；Pipeline 减少网络往返但不保证事务语义。

### 试一试
```bash
redis-cli SET login:fail:7 1 EX 60 NX # 首次写入失败次数并设置过期，预期 OK
redis-cli INCR login:fail:7           # 失败次数加一，预期 2
redis-cli TTL login:fail:7            # 查看窗口剩余时间，预期小于等于 60
redis-cli DEL login:fail:7            # 删除测试键，预期 1
```
预期效果：一个带过期窗口的失败次数计数器。

### ⚠️ 常见坑
- **坑 1：INCR 后忘记 EXPIRE** — 计数键可能永久留存；首次创建时要设置过期。
- **坑 2：DEL 大 key** — 删除超大键可能阻塞；生产可考虑 `UNLINK` 异步释放。
- **坑 3：Pipeline 当事务** — Pipeline 只是批量发送命令，不能自动回滚或隔离。

### 进阶说明
Lua 脚本适合“检查并修改”的短逻辑，例如释放锁时比较 value 再删除；长耗时逻辑不应放在 Redis 主线程执行。

## Spring Boot Redis Template（Spring Data Redis RedisTemplate）

> 💡 **为什么需要 RedisTemplate？**
RedisTemplate 是 Spring Data Redis 提供的高级客户端模板，封装连接、序列化和常用命令。Java 项目如果直接拼接 Redis 命令，容易出现连接管理混乱、序列化不一致和类型转换错误。

### 怎么用
在 Spring Boot 中引入 `spring-boot-starter-data-redis`，配置连接地址，再注入 `StringRedisTemplate` 或 `RedisTemplate`。字符串键值优先用 `StringRedisTemplate`；对象缓存要明确 key 和 value 的序列化方式，例如 key 用字符串，value 用 JSON。不要混用多种序列化格式写同一个 key。

横向对比：`StringRedisTemplate` 简单安全，适合字符串和 JSON；`RedisTemplate<Object,Object>` 灵活但默认 JDK 序列化可读性差；Lettuce 是默认底层客户端，线程安全且支持异步；Jedis API 简单但连接管理要注意。

### 试一试
```java
import java.util.HashMap; // 引入哈希表
import java.util.Map; // 引入 Map 接口
public class RedisTemplateIdea { // 定义无框架演示类
    public static void main(String[] args) { // 程序入口
        Map<String, String> redis = new HashMap<>(); // 模拟 RedisTemplate 操作的存储
        redis.put("user:1", "{\"name\":\"Alice\"}"); // 模拟 opsForValue().set
        String value = redis.get("user:1"); // 模拟 opsForValue().get
        System.out.println(value); // 输出：{"name":"Alice"}
    } // 结束入口
} // 结束类
```
预期输出：`{"name":"Alice"}`。实际项目中对应 `stringRedisTemplate.opsForValue().set("user:1", json)` 与 `get("user:1")`。

### ⚠️ 常见坑
- **坑 1：默认 JDK 序列化不可读** — 线上排查困难，跨语言也不友好；常用 String 或 JSON 序列化。
- **坑 2：没有设置超时时间** — 缓存键可能长期占用内存；写缓存时尽量指定 TTL。
- **坑 3：把 RedisTemplate 当 ORM** — Redis 没有关系约束和复杂查询，数据模型要按访问模式设计。

### 进阶说明
补充来源：Spring Data Redis 官方文档把连接工厂、模板、序列化、Repository 和消息监听作为核心入门内容。学习初期优先掌握模板和序列化。

## Redisson（Redisson Java Client）

> 💡 **为什么需要 Redisson？**
Redisson 是 Redis 的 Java 客户端，提供分布式锁、集合、队列、限流器等更接近 Java 对象的 API。比如多实例 Spring Boot 应用同时处理同一订单时，本地 `synchronized` 只能锁住单 JVM，Redisson 的锁可以跨实例协调。

### 怎么用
先配置 RedissonClient，再使用 `RLock` 获取锁。分布式锁必须设置合理等待时间和租约时间，并在 `finally` 中释放。锁保护的代码要短，不能包含长时间外部调用。对于可重入锁、公平锁、读写锁、信号量、限流器，要按业务语义选择。

横向对比：自己用 `SET NX EX` 能实现基础锁，但续期、可重入、异常释放和主从故障细节复杂；Redisson 封装了看门狗续期和高级对象，开发效率高。强一致要求极高的核心金融场景，要谨慎评估 Redis 锁在故障切换下的语义。

### 试一试
```java
import java.util.concurrent.locks.Lock; // 引入锁接口
import java.util.concurrent.locks.ReentrantLock; // 引入本地可重入锁
public class RedissonIdea { // 定义无外部依赖演示类
    public static void main(String[] args) { // 程序入口
        Lock lock = new ReentrantLock(); // 模拟 Redisson RLock 的使用方式
        lock.lock(); // 获取锁
        try { // 使用 try 保证释放
            System.out.println("处理订单"); // 输出：处理订单
        } finally { // 最终释放
            lock.unlock(); // 释放锁
        } // 结束 finally
    } // 结束入口
} // 结束类
```
预期输出：`处理订单`。实际 Redisson 写法是 `RLock lock = redisson.getLock("order:1"); lock.tryLock(...);`。

### ⚠️ 常见坑
- **坑 1：忘记 finally 解锁** — 业务异常会导致锁占用直到过期。
- **坑 2：锁粒度过大** — 用全局锁保护订单处理会严重降低吞吐，应按业务 ID 加锁。
- **坑 3：锁内做慢调用** — 慢接口会延长持锁时间，造成排队和超时。

### 进阶说明
补充来源：Redisson 官方文档将分布式对象、锁和同步器列为 Java 客户端重要能力。入门阶段先理解 `RLock` 的正确使用边界。

## 主从模型搭建（Replication）

> 💡 **为什么需要主从模型？**
Redis 主从复制（Replication）让从节点复制主节点数据，用于读扩展、备份和高可用基础。单节点 Redis 一旦宕机，缓存会整体不可用；主从结构至少能保留副本，并为哨兵故障转移做准备。

### 怎么用
一个主节点负责写入，从节点通过 `replicaof` 复制主节点。读写分离时要接受复制延迟：刚写入主节点的数据，从节点可能短时间读不到。生产环境要配置 `replica-read-only yes`、密码、磁盘、网络和监控。

横向对比：主从复制提供副本但不自动故障转移；哨兵提供监控和自动选主；Cluster 提供分片和更大容量。只需要高可用不分片，可用主从 + 哨兵；数据量超过单机内存或吞吐瓶颈明显，再考虑 Cluster。

### 试一试
```bash
redis-cli -p 6380 REPLICAOF 127.0.0.1 6379 # 把 6380 节点设为 6379 的从节点，预期 OK
redis-cli -p 6379 SET repl:test ok         # 在主节点写入测试键，预期 OK
redis-cli -p 6380 GET repl:test            # 在从节点读取测试键，预期 "ok"
redis-cli -p 6380 REPLICAOF NO ONE         # 取消测试复制关系，预期 OK
```
预期效果：从节点能读取主节点写入的数据。执行前需要本机已有两个 Redis 实例。

### ⚠️ 常见坑
- **坑 1：从节点读到旧数据** — 复制是异步的，强一致读应走主节点。
- **坑 2：认为主从等于高可用** — 没有哨兵或外部切换机制，主挂了不会自动恢复写入。
- **坑 3：复制链路没监控** — 复制延迟、断连和 backlog 大小都要监控。

### 进阶说明
Redis 7 仍使用 replica 术语；旧文档中的 slave 配置逐步被 replica 替代，学习旧资料时要注意名称变化。

## 哨兵集群搭建（Sentinel）

> 💡 **为什么需要哨兵集群？**
Redis 哨兵（Sentinel）负责监控主从节点、发现主节点故障、自动选举新主并通知客户端。没有哨兵时，主节点宕机后需要人工切换，恢复时间长且容易误操作。

### 怎么用
至少部署 3 个哨兵实例，避免单点和误判。哨兵配置 `sentinel monitor` 指定主节点名称、地址、端口和法定票数（quorum）。客户端连接哨兵而不是固定主节点地址，由客户端发现当前主节点。Spring Boot 和 Redisson 都支持 Sentinel 模式配置。

横向对比：哨兵解决自动故障转移，但不解决单主容量上限；Cluster 解决分片和高可用，但客户端、运维和 key 设计更复杂。中小规模缓存通常先用哨兵，容量增长后再评估 Cluster。

### 试一试
```bash
redis-sentinel sentinel.conf                         # 启动哨兵进程，预期进入监控日志
redis-cli -p 26379 SENTINEL masters                  # 查看被监控主节点，预期返回主节点信息
redis-cli -p 26379 SENTINEL get-master-addr-by-name mymaster # 查询当前主节点地址
```
预期效果：哨兵能返回 `mymaster` 当前主节点地址。执行前需要准备有效 `sentinel.conf`。

### ⚠️ 常见坑
- **坑 1：只部署一个哨兵** — 哨兵自身会成为单点，也无法可靠投票。
- **坑 2：客户端仍写死主节点** — 故障转移后地址会变，客户端必须支持 Sentinel。
- **坑 3：quorum 配置随意** — 法定票数过低易误切，过高可能无法切换。

### 进阶说明
Sentinel 故障转移期间可能出现短暂不可写，业务要有重试、超时和熔断策略。

## 日志持久化（Persistence: AOF and RDB）

> 💡 **为什么需要日志持久化？**
Redis 主要在内存中工作，持久化用于进程重启或机器故障后恢复数据。日志持久化通常指 AOF（Append Only File），它记录写命令；Redis 还支持 RDB（Redis Database）快照，按时间点保存内存数据。

### 怎么用
AOF 通过 `appendonly yes` 开启，常见刷盘策略是 `appendfsync everysec`，在性能和最多丢 1 秒数据之间折中。RDB 通过 `save` 规则定期生成快照，恢复快但可能丢失最近变更。生产通常使用 AOF + RDB 混合持久化，并定期测试备份恢复。

横向对比：RDB 文件紧凑、恢复快，适合备份和灾难恢复；AOF 数据更完整、文件更大，重写机制会压缩日志；无持久化性能最好但重启数据丢失。缓存场景可接受丢失时可弱化持久化，分布式锁和热点缓存通常也不能把 Redis 当唯一真相。

### 试一试
```bash
redis-cli CONFIG SET appendonly yes       # 临时开启 AOF，预期 OK
redis-cli CONFIG SET appendfsync everysec # 设置每秒刷盘，预期 OK
redis-cli SET persist:test ok             # 写入测试数据，预期 OK
redis-cli BGSAVE                          # 触发 RDB 后台快照，预期 Background saving started
redis-cli DEL persist:test                # 清理测试键，预期 1
```
预期效果：Redis 开启 AOF，并能触发 RDB 快照。生产配置应写入配置文件，不只用临时 CONFIG。

### ⚠️ 常见坑
- **坑 1：开启持久化就以为不丢数据** — `everysec` 仍可能丢 1 秒左右数据，磁盘故障也需要备份。
- **坑 2：不测试恢复** — 没演练过的备份等于未知风险。
- **坑 3：AOF 文件无限增长** — 要关注 AOF rewrite，避免磁盘被写满。

### 进阶说明
补充来源：Redis 官方运维文档将 RDB、AOF、复制、哨兵作为可靠性基础。学习时要把持久化和高可用分开理解：持久化负责重启恢复，高可用负责故障切换。

## Key 设计与过期策略（Key Design and Expiration，补充知识点）

> 💡 **为什么需要 Key 设计与过期策略？**
Redis 的 key 是数据模型的一部分，不只是字符串名字。比如同样缓存用户资料，`user:1001`、`profile_1001`、`u:1001:p` 混着用，会让排查、删除、统计和权限隔离变得困难；没有过期策略，则会慢慢堆满内存。

### 怎么用
推荐使用冒号分层：`业务:对象:标识:字段`，例如 `mall:product:1001:detail`。key 要稳定、可读、长度适中，避免包含空格和随机长 JSON。缓存 key 应设置 TTL，并为大量同类 key 增加随机抖动，避免同一时刻集中失效。删除批量 key 时使用 `SCAN` 分批查找，再 `UNLINK` 或小批量 `DEL`。

横向对比：短 key 节省内存但可读性差；长 key 排查方便但占内存更多。业务缓存优先可读和规范，极高规模场景再做长度优化。固定 TTL 简单但容易雪崩，随机 TTL 能打散过期时间。

### 试一试
```bash
redis-cli SET mall:product:1001:detail '{"name":"book"}' EX 300 # 写入规范 key 并设置 TTL，预期 OK
redis-cli TTL mall:product:1001:detail                         # 查看过期时间，预期小于等于 300
redis-cli SCAN 0 MATCH mall:product:* COUNT 10                  # 渐进扫描商品 key，预期返回游标和键列表
redis-cli DEL mall:product:1001:detail                          # 清理测试 key，预期 1
```
预期效果：key 命名可读、可扫描，并带有明确过期时间。

### ⚠️ 常见坑
- **坑 1：使用业务名称不统一** — 同一对象出现多套前缀会导致清理和监控困难。
- **坑 2：把用户输入直接拼 key** — 可能产生超长 key、特殊字符和安全风险，要做规范化。
- **坑 3：大量 key 同时过期** — 固定 TTL 会造成瞬时回源压力，应增加随机偏移。

### 进阶说明
补充来源：Redis 官方和运维实践都会强调 key 空间治理，因为 Redis 没有关系数据库的表结构，命名规范就是重要的结构约束。

## 内存淘汰与大 Key（Eviction and Big Key，补充知识点）

> 💡 **为什么需要内存淘汰与大 Key 管理？**
Redis 基于内存，内存达到上限后会按淘汰策略处理写入；大 key 则会造成网络传输慢、删除阻塞、复制延迟和故障恢复变慢。比如一个 Hash 里塞几十万个字段，单次读取或删除都可能影响主线程响应。

### 怎么用
通过 `maxmemory` 设置内存上限，通过 `maxmemory-policy` 设置淘汰策略。缓存场景常用 `allkeys-lru` 或 `volatile-lru`，但要理解它们的差异：前者所有 key 都可能被淘汰，后者只淘汰设置了过期时间的 key。排查大 key 可使用 `redis-cli --bigkeys`、`MEMORY USAGE`、慢日志和监控指标。

横向对比：LRU（Least Recently Used）偏向淘汰最近少用数据，LFU（Least Frequently Used）偏向淘汰低频数据；`noeviction` 会在内存满时拒绝写入，适合不允许丢缓存数据的谨慎场景。业务缓存通常要允许淘汰，并保证回源数据库可承受。

### 试一试
```bash
redis-cli CONFIG SET maxmemory-policy allkeys-lru # 临时设置 LRU 淘汰策略，预期 OK
redis-cli SET big:test value                      # 写入测试 key，预期 OK
redis-cli MEMORY USAGE big:test                   # 查看 key 内存占用，预期返回字节数
redis-cli UNLINK big:test                         # 异步删除测试 key，预期 1
```
预期效果：能查看 key 内存占用，并使用异步删除降低阻塞风险。生产配置应写入配置文件并谨慎变更。

### ⚠️ 常见坑
- **坑 1：内存上限不配置** — Redis 可能占满机器内存，引发系统级风险。
- **坑 2：大 key 一次性删除** — `DEL` 大 key 可能阻塞，生产优先考虑 `UNLINK` 或拆分结构。
- **坑 3：淘汰策略和业务不匹配** — `allkeys` 可能淘汰没有 TTL 的关键缓存，策略要和数据分级配合。

### 进阶说明
大 key 治理通常要从建模开始：排行榜分片、列表截断、Hash 分桶、对象压缩和冷热拆分都比事后清理更可靠。

## 安全、监控与客户端超时（Security, Monitoring and Timeout，补充知识点）

> 💡 **为什么需要安全、监控与客户端超时？**
Redis 常位于核心链路，如果没有密码、网络隔离、慢命令监控和客户端超时，一个误操作或网络抖动就可能拖垮 Java 服务。比如 Redis 卡顿时，线程池里的请求都阻塞等待，最终表现为整个应用响应变慢。

### 怎么用
安全方面要启用 ACL（Access Control List）或密码，限制监听地址，禁止公网暴露，必要时启用 TLS。监控方面关注内存、连接数、命令耗时、命中率、慢日志、复制延迟、持久化状态和 keyspace。Java 客户端要设置连接超时、命令超时、连接池大小、重试策略和熔断降级。

横向对比：服务端慢日志能发现 Redis 执行慢命令，客户端超时能保护 Java 线程不无限等待，应用监控能发现业务命中率和回源压力。三者缺一不可。只看 Redis 存活状态，无法判断缓存系统是否健康。

### 试一试
```bash
redis-cli CONFIG SET slowlog-log-slower-than 10000 # 设置慢日志阈值为 10ms，预期 OK
redis-cli SLOWLOG GET 5                            # 查看最近慢日志，预期返回慢命令列表或空列表
redis-cli INFO stats                               # 查看统计信息，预期返回命中、连接等指标
redis-cli INFO replication                         # 查看复制状态，预期返回主从相关指标
```
预期效果：可以获取慢日志、统计和复制状态，用于排查性能和高可用问题。

### ⚠️ 常见坑
- **坑 1：Redis 暴露公网** — 未授权访问会造成数据泄露和被恶意写入，必须网络隔离。
- **坑 2：客户端无超时** — Redis 或网络异常会拖住业务线程，必须配置命令超时。
- **坑 3：只监控 CPU** — Redis 问题常体现为慢命令、内存、连接、复制和持久化异常。

### 进阶说明
补充来源：Redis 官方安全和运维文档强调 ACL、网络暴露、慢日志、INFO 指标和复制状态。Java 项目还要结合 Micrometer、Prometheus 或云监控观察客户端侧指标。

## 📖 知识扩展：缓存问题与本文件边界

补充来源：Java 后端 Redis 标准入门大纲通常还会覆盖缓存雪崩、击穿、穿透、更新一致性、Caffeine、多级缓存、限流、点赞、排行榜和分布式锁。根据 worker-06 指定范围，本文只展开 Redis 基础、数据结构、Java 操作、主从、哨兵和持久化；缓存问题和应用场景应在后续专门文件中继续展开。

## ✅ 你已经学会了什么

- [ ] 我能说明 Redis 的定位，并区分 Redis、Memcached 和本地缓存。
- [ ] 我能用 Cache Aside 理解读缓存、回源数据库和设置 TTL。
- [ ] 我能根据场景选择 String、Hash、List、Set、ZSet、Stream 等数据类型。
- [ ] 我能使用常用 Redis 命令完成键管理、计数、排行榜和限流雏形。
- [ ] 我理解 Redis 事务、Lua、Pipeline 的差异和适用边界。
- [ ] 我能说明 Spring Boot RedisTemplate 的连接、序列化和 TTL 注意点。
- [ ] 我能说明 Redisson 分布式锁的使用边界和常见风险。
- [ ] 我能描述 Redis 主从复制的作用、异步复制延迟和读写分离限制。
- [ ] 我能描述哨兵集群如何监控、选主和通知客户端。
- [ ] 我能区分 AOF 日志持久化和 RDB 快照，并知道生产要演练恢复。
- [ ] 我能设计规范 Redis key，并为缓存设置合理 TTL 和随机过期。
- [ ] 我能说明内存淘汰策略、大 key 风险和异步删除的使用场景。
- [ ] 我能从安全、监控和客户端超时角度检查 Redis 是否适合上线。

## 📚 延伸阅读

- 想深入了解：搜索 "Redis official docs data types"
- 想深入了解：搜索 "Redis persistence AOF RDB official docs"
- 想深入了解：搜索 "Spring Data Redis RedisTemplate reference"
- 想深入了解：搜索 "Redisson reference guide locks"
- 相关知识点：MySQL 基础见 13；Spring Boot 见 19；高并发缓存问题可继续学习架构设计缓存章节。
