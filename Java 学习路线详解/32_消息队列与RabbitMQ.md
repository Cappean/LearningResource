# 消息队列与 RabbitMQ（Message Queue and RabbitMQ）

> 📌 **适用版本**：Java 17+，Spring Boot 3.x，RabbitMQ 3.13/4.x；示例以 AMQP 0-9-1 常见模型为主。
> 🎯 **学习优先级**：必学：消息队列是解耦、削峰和异步处理的基础，中大型 Java 系统几乎都会遇到。
> 📖 **前置要求**：建议先看 12_计算机网络基础.md、19_SpringBoot与安全框架.md；需要理解 TCP、JSON 和 Spring Boot 配置。

---

## 消息队列的作用

> 💡 **为什么需要消息队列（Message Queue, MQ）？**

在下单、发券、发短信、生成报表这类链路中，如果所有步骤都同步执行，用户请求会被最慢的步骤拖住。消息队列把“必须立刻完成”和“可以稍后完成”的工作拆开，让主流程更短，也让下游服务可以按自己的能力消费。

### 怎么用

入门先记住三个作用：异步、解耦、削峰。异步是把非核心动作丢到队列；解耦是生产者不直接调用消费者接口；削峰是流量高峰先堆在队列里，消费者按固定速率处理。RabbitMQ（Rabbit Message Queue）基于 AMQP（Advanced Message Queuing Protocol）模型，生产者把消息发到交换机，交换机根据规则路由到队列，消费者从队列取消息。

```java
import java.util.ArrayDeque; // 引入双端队列
import java.util.Queue; // 引入队列接口

public class QueueValueDemo { // 定义消息队列作用演示
    public static void main(String[] args) { // 程序入口
        Queue<String> queue = new ArrayDeque<>(); // 模拟消息队列
        queue.offer("order-created"); // 生产者发送订单创建事件
        String event = queue.poll(); // 消费者取出事件
        System.out.println(event); // 输出：order-created
    } // 结束入口
} // 结束类
```

预期效果：生产者和消费者不需要直接调用彼此。

### ⚠️ 常见坑

- **坑 1：把 MQ 当万能加速器** — 消息队列只把处理延后，不会让总工作量消失。
- **坑 2：所有步骤都异步** — 支付扣款、库存确认等强一致步骤通常仍要同步确认。
- **坑 3：没有失败补偿** — 消费失败、消息堆积、重复投递都要有监控和补偿机制。

### 进阶说明

横向对比：同步 RPC 适合需要立即返回结果的查询和校验；MQ 适合事件通知、异步任务和流量削峰。选型指南：调用方必须知道结果时先用 RPC；只需要通知“发生过某事”时优先 MQ。

## 生产消费模型

> 💡 **为什么需要理解生产消费模型（Producer-Consumer Model）？**

RabbitMQ 的很多可靠性问题都围绕生产者、队列和消费者展开。只有分清消息从哪里来、存在哪里、由谁确认，才能定位“消息丢了”“重复消费”“消费太慢”等问题。

### 怎么用

生产者（Producer）负责发送消息，队列（Queue）负责暂存消息，消费者（Consumer）负责处理消息。消费者处理成功后发送确认（Acknowledgement, Ack），RabbitMQ 才会删除消息；如果消费者断开且没有确认，消息会重新入队。

```java
import java.util.ArrayDeque; // 引入队列实现
import java.util.Queue; // 引入队列接口

public class ProducerConsumerDemo { // 定义生产消费演示
    public static void main(String[] args) { // 程序入口
        Queue<String> queue = new ArrayDeque<>(); // 创建任务队列
        queue.offer("send-email:1001"); // 生产者发送任务
        String msg = queue.poll(); // 消费者拉取任务
        boolean ack = msg != null; // 模拟处理成功后确认
        System.out.println(ack); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：消费者成功处理后确认消息。

### ⚠️ 常见坑

- **坑 1：自动确认导致丢消息** — 消费者刚拿到消息就确认，处理失败后消息不会重投；关键任务应手动确认。
- **坑 2：消费者无限并发** — 消费能力不足时会拖垮数据库，应设置预取数（Prefetch Count）。
- **坑 3：消息体过大** — 队列适合传事件和引用，不适合传大文件；大对象应存对象存储或数据库。

## 交换机模型

> 💡 **为什么需要交换机模型（Exchange Model）？**

如果生产者直接指定队列，新增消费者或调整路由时会改动生产者代码。交换机（Exchange）让生产者只关心“发什么事件”，由交换机根据绑定关系把消息路由到一个或多个队列。

### 怎么用

RabbitMQ 常见交换机有直连交换机（Direct Exchange）、扇出交换机（Fanout Exchange）、主题交换机（Topic Exchange）和头交换机（Headers Exchange）。Direct 按 routing key 精确匹配，Fanout 广播到所有绑定队列，Topic 支持通配符，Headers 按消息头匹配。

```java
import java.util.List; // 引入列表

public class ExchangeDemo { // 定义交换机路由演示
    public static void main(String[] args) { // 程序入口
        String exchangeType = "topic"; // 选择主题交换机
        String routingKey = "order.created"; // 设置路由键
        boolean match = routingKey.startsWith("order."); // 模拟 order.* 匹配
        System.out.println(exchangeType); // 输出：topic
        System.out.println(List.of(match)); // 输出：[true]
    } // 结束入口
} // 结束类
```

预期效果：`order.created` 能被 `order.*` 风格的订阅匹配。

### ⚠️ 常见坑

- **坑 1：交换机类型乱选** — 单一任务队列用 Direct，广播通知用 Fanout，按业务主题订阅用 Topic。
- **坑 2：routing key 命名无规范** — 建议用 `领域.事件.版本`，例如 `order.created.v1`。
- **坑 3：认为交换机会存消息** — 普通交换机不存储消息，未路由到队列的消息可能被丢弃或退回。

### 进阶说明

选型指南：一个事件只给固定队列处理，用 Direct；同一事件多个系统都要处理，用 Fanout；不同消费者按模式订阅事件，用 Topic。Headers 使用较少，除非路由规则确实来自消息头。

## 死信队列

> 💡 **为什么需要死信队列（Dead Letter Queue, DLQ）？**

消费者处理失败的消息如果一直重试，会阻塞正常消息；如果直接丢弃，又无法排查。死信队列把无法正常消费的消息隔离出来，供人工检查、补偿或延迟重试。

### 怎么用

消息变成死信的常见原因有：被消费者拒绝且不重新入队、消息过期、队列长度超过上限。队列可以绑定死信交换机（Dead Letter Exchange, DLX），死信会被路由到专门的死信队列。

```java
import java.util.ArrayList; // 引入 ArrayList
import java.util.List; // 引入 List

public class DeadLetterDemo { // 定义死信演示
    public static void main(String[] args) { // 程序入口
        List<String> normal = new ArrayList<>(); // 模拟正常队列
        List<String> dead = new ArrayList<>(); // 模拟死信队列
        normal.add("bad-message"); // 放入异常消息
        String msg = normal.remove(0); // 消费者取出消息
        dead.add(msg); // 处理失败后转入死信队列
        System.out.println(dead.size()); // 输出：1
    } // 结束入口
} // 结束类
```

预期效果：失败消息被放到独立队列中，正常队列不再被阻塞。

### ⚠️ 常见坑

- **坑 1：死信队列无人处理** — 只是换个队列堆积，必须有告警、查看和补偿流程。
- **坑 2：无限重试没有上限** — 重试次数应写入消息头或业务表，超过上限进入死信。
- **坑 3：死信原因不记录** — 消费日志应包含消息 ID、异常类型和重试次数。

## 延迟队列

> 💡 **为什么需要延迟队列（Delayed Queue）？**

订单 30 分钟未支付自动关闭、优惠券到期提醒、任务稍后执行，都需要“未来某个时间再消费”。如果用定时任务不停扫描数据库，低效且延迟不稳定；延迟队列能把任务自然推迟到可消费时间。

### 怎么用

RabbitMQ 常见延迟方案有两类：TTL（Time To Live）加死信队列，或使用延迟消息插件。TTL+DLQ 适合固定或少量延迟档位；插件适合每条消息不同延迟。生产环境要确认插件是否纳入运维标准。

```java
import java.time.Instant; // 引入时间戳

public class DelayQueueIdeaDemo { // 定义延迟队列思路演示
    public static void main(String[] args) { // 程序入口
        long delayMillis = 30 * 60 * 1000L; // 设置 30 分钟延迟
        long executeAt = Instant.now().toEpochMilli() + delayMillis; // 计算执行时间
        System.out.println(executeAt > Instant.now().toEpochMilli()); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：消息被设计为未来时间再处理。

### ⚠️ 常见坑

- **坑 1：单队列混合不同 TTL** — RabbitMQ 队头阻塞可能导致后面的短延迟消息不能及时投递。
- **坑 2：延迟任务没有幂等** — 订单可能已支付，关闭任务消费时必须再次查询状态。
- **坑 3：依赖插件却不纳入部署** — 集群所有节点都要安装并验证插件兼容性。

### 进阶说明

横向对比：TTL+DLQ 不依赖插件但灵活性较弱；延迟插件灵活但增加运维依赖；定时任务简单但扫描压力大。选型指南：少量固定延迟用 TTL+DLQ；大量不同延迟用插件或专业调度系统；强业务状态任务必须消费前二次校验。

## 消息持久化

> 💡 **为什么需要消息持久化（Message Persistence）？**

RabbitMQ 节点重启、进程崩溃或磁盘故障时，如果消息只在内存中，未消费消息可能丢失。持久化让队列、交换机和消息在重启后尽量恢复，是可靠投递的基础。

### 怎么用

持久化不是一个开关，而是一组配置：交换机持久化、队列持久化、消息投递模式为 persistent。还要开启生产者确认（Publisher Confirms），否则生产者不知道消息是否真正到达 broker。

```java
public class PersistenceConfigDemo { // 定义持久化配置演示
    public static void main(String[] args) { // 程序入口
        boolean durableQueue = true; // 队列持久化
        boolean persistentMessage = true; // 消息持久化
        boolean publisherConfirm = true; // 开启生产者确认
        System.out.println(durableQueue && persistentMessage && publisherConfirm); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：可靠投递至少同时考虑队列、消息和确认。

### ⚠️ 常见坑

- **坑 1：只持久化队列不持久化消息** — 队列能恢复，消息仍可能丢失。
- **坑 2：不开生产者确认** — 发送失败时业务方无感知，必须记录失败并重试。
- **坑 3：误以为持久化等于绝不丢** — 磁盘损坏、镜像不足、确认前宕机仍有风险，关键业务要有业务表兜底。

## Java 操作 RabbitMQ

> 💡 **为什么需要掌握 Java 操作 RabbitMQ？**

Java 后端通常通过 Spring AMQP 或 RabbitMQ Java Client 发送和消费消息。会写最小生产者和消费者，才能理解配置项、确认模式和异常处理到底在哪里生效。

### 怎么用

Spring Boot 项目常用 `spring-boot-starter-amqp`。配置连接地址后，用 `RabbitTemplate` 发送消息，用 `@RabbitListener` 消费消息。关键业务建议给消息设置唯一 ID，并在消费者侧做幂等。

```java
import java.util.UUID; // 引入 UUID

public class RabbitJavaIdeaDemo { // 定义 Java 操作思路演示
    public static void main(String[] args) { // 程序入口
        String exchange = "order.exchange"; // 定义交换机名称
        String routingKey = "order.created"; // 定义路由键
        String messageId = UUID.randomUUID().toString(); // 生成消息唯一 ID
        System.out.println(exchange + "|" + routingKey); // 输出：order.exchange|order.created
        System.out.println(messageId.length() > 0); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：发送消息前准备交换机、路由键和消息 ID。

### ⚠️ 常见坑

- **坑 1：消费者没有幂等** — RabbitMQ 至少一次投递下可能重复消费，业务要用消息 ID 或业务唯一键去重。
- **坑 2：异常被吞掉** — 消费失败要明确重试、拒绝、进入死信或告警，不能只打印日志。
- **坑 3：配置散落在代码里** — 交换机、队列、绑定应由配置或声明类集中管理。

### 进阶说明

最小 Spring 配置示意：

```yaml
spring: # Spring Boot 根配置
  rabbitmq: # RabbitMQ 配置段
    host: localhost # RabbitMQ 主机
    port: 5672 # AMQP 默认端口
    username: guest # 登录用户名
    password: guest # 登录密码
    publisher-confirm-type: correlated # 开启关联确认
    listener: # 监听器配置
      simple: # 简单监听容器
        acknowledge-mode: manual # 手动确认消息
```

预期效果：应用连接本地 RabbitMQ，并使用生产者确认和手动消费确认。

## 集群搭建

> 💡 **为什么需要 RabbitMQ 集群（Cluster）？**

单节点 RabbitMQ 宕机会导致消息生产和消费中断。集群可以提高管理、路由和队列服务的可用性；配合仲裁队列（Quorum Queue）或镜像策略，可以让关键队列具备副本能力。

### 怎么用

学习阶段要先区分普通集群和队列副本。普通集群共享元数据，但队列内容默认在声明队列的节点上；要让队列数据复制，需要使用 Quorum Queue。生产环境还需要负载均衡、磁盘监控、网络分区策略和备份。

```bash
rabbitmqctl cluster_status # 查看当前集群状态
rabbitmqctl stop_app # 停止当前节点应用
rabbitmqctl join_cluster rabbit@node1 # 加入 node1 所在集群
rabbitmqctl start_app # 启动当前节点应用
rabbitmq-plugins enable rabbitmq_management # 启用管理控制台插件
```

预期效果：节点加入集群，并能通过管理插件查看状态。

### ⚠️ 常见坑

- **坑 1：以为集群自动复制所有消息** — 普通队列不会天然多副本，关键队列应使用 Quorum Queue。
- **坑 2：忽略 Erlang Cookie** — 节点 Cookie 不一致会导致无法组集群。
- **坑 3：没有容量规划** — 消息堆积会吃掉磁盘，磁盘水位触发后生产者可能被阻塞。

### 进阶说明

横向对比：Classic Queue 简单但高可用能力依赖策略；Quorum Queue 基于 Raft，适合可靠队列；Stream Queue 适合日志型、大吞吐、可回放场景。选型指南：普通任务用 Classic 或 Quorum；关键业务默认考虑 Quorum；需要消息回放和更大吞吐时评估 Stream 或 Kafka。

## 📖 知识扩展：可靠消息的端到端链路

补充说明来源：对照 RabbitMQ 官方教程和 Java 消息队列入门大纲，可靠消息通常还包括生产者确认、消费者手动确认、死信、重试、幂等和监控。不要只看“消息已发送”，要从业务表、发送确认、队列落盘、消费确认、业务落库五个位置判断链路是否闭环。

## 生产者确认

> 💡 **为什么需要生产者确认（Publisher Confirm）？**

生产者调用发送 API 成功，并不等于消息已经被 RabbitMQ 可靠接收。如果网络抖动、交换机不存在、broker 写盘失败，业务方必须知道这条消息没有进入队列，否则后续消费者永远没有机会处理。

### 怎么用

RabbitMQ 推荐使用 Publisher Confirm，让 broker 在消息处理后给生产者确认。配合 Return Callback，可以发现消息到达交换机但没有路由到任何队列的情况。业务上还要把待发送消息记录到本地表，确认成功后标记成功，失败则重试。

```java
import java.util.HashMap; // 引入 HashMap
import java.util.Map; // 引入 Map

public class PublisherConfirmIdeaDemo { // 定义生产者确认演示
    public static void main(String[] args) { // 程序入口
        Map<String, String> outbox = new HashMap<>(); // 模拟本地消息表
        outbox.put("msg-1", "SENDING"); // 发送前记录状态
        boolean brokerAck = true; // 模拟 broker 确认
        outbox.put("msg-1", brokerAck ? "SENT" : "FAILED"); // 根据确认更新状态
        System.out.println(outbox.get("msg-1")); // 输出：SENT
    } // 结束入口
} // 结束类
```

预期效果：业务能知道消息是否被 broker 确认接收。

### ⚠️ 常见坑

- **坑 1：只靠 try-catch 判断发送成功** — 异步确认场景下异常不一定在发送调用处抛出。
- **坑 2：未路由消息无人感知** — mandatory 和 return callback 能帮助发现 routing key 或绑定错误。
- **坑 3：重试没有去重** — 生产者重试可能发送重复消息，消费者必须按消息 ID 幂等。

### 进阶说明

生产者确认解决“消息有没有到 broker”，消费者确认解决“消息有没有被处理”。两者都需要，不能互相替代。

## 消费者幂等

> 💡 **为什么需要消费者幂等（Idempotency）？**

RabbitMQ 常见投递语义是至少一次。消费者处理完成但确认消息前宕机，消息会重新投递；生产者失败重试也可能产生重复消息。没有幂等设计，重复扣库存、重复发券、重复发短信会直接造成业务错误。

### 怎么用

幂等的核心是给每条业务消息一个唯一标识，例如订单号加事件类型，或全局 messageId。消费者处理前先检查是否处理过；处理成功后记录处理结果。记录可以放数据库唯一键、Redis set 或业务状态机中，关键业务更推荐数据库唯一约束。

```java
import java.util.HashSet; // 引入 HashSet
import java.util.Set; // 引入 Set

public class IdempotentConsumerDemo { // 定义幂等消费演示
    public static void main(String[] args) { // 程序入口
        Set<String> consumed = new HashSet<>(); // 保存已处理消息 ID
        String messageId = "order-1001-created"; // 构造业务唯一 ID
        boolean first = consumed.add(messageId); // 第一次处理成功登记
        boolean second = consumed.add(messageId); // 重复消息登记失败
        System.out.println(first); // 输出：true
        System.out.println(second); // 输出：false
    } // 结束入口
} // 结束类
```

预期效果：同一消息重复到达时不会重复执行业务动作。

### ⚠️ 常见坑

- **坑 1：用自增消息 ID 做幂等** — 不同生产者或重建环境可能冲突，最好使用业务唯一键。
- **坑 2：先执行业务再记录幂等** — 中间宕机会导致重复执行业务，应结合事务或唯一约束。
- **坑 3：幂等记录永不过期** — 非核心历史消息可以按业务周期清理，避免幂等表无限增长。

## 消息顺序

> 💡 **为什么需要消息顺序（Message Ordering）？**

订单先创建再支付再发货，如果消费者先看到发货消息，就会出现状态机错误。消息队列中的顺序通常不是全局顺序，而是某个业务维度内的局部顺序，例如同一订单、同一用户或同一设备。

### 怎么用

RabbitMQ 要保证局部顺序，常见做法是同一业务 key 路由到同一个队列，并让该队列在同一时刻只被一个消费者串行处理。这样会牺牲并发能力，所以只应对确实需要顺序的业务使用。

```java
import java.util.ArrayDeque; // 引入队列
import java.util.Queue; // 引入队列接口

public class OrderedMessageDemo { // 定义顺序消息演示
    public static void main(String[] args) { // 程序入口
        Queue<String> orderQueue = new ArrayDeque<>(); // 模拟同一订单队列
        orderQueue.offer("created"); // 先写入创建事件
        orderQueue.offer("paid"); // 再写入支付事件
        System.out.println(orderQueue.poll()); // 输出：created
        System.out.println(orderQueue.poll()); // 输出：paid
    } // 结束入口
} // 结束类
```

预期效果：同一队列中消息按进入顺序被处理。

### ⚠️ 常见坑

- **坑 1：追求全局顺序** — 全局顺序会严重限制吞吐，大多数业务只需要局部顺序。
- **坑 2：多个消费者并发处理同一队列** — 并发会破坏处理完成顺序，需要限制并发或按 key 分队列。
- **坑 3：失败重试阻塞后续消息** — 顺序队列中坏消息会卡住后续事件，要有死信和人工补偿策略。

### 进阶说明

横向对比：RabbitMQ 做顺序要靠队列和消费者并发控制；Kafka/RocketMQ 通过分区或队列维度提供局部顺序。选型指南：顺序要求很强且吞吐高，评估 RocketMQ 或 Kafka 分区模型；普通业务事件用 RabbitMQ 即可。

## 消息堆积

> 💡 **为什么需要处理消息堆积（Message Backlog）？**

消费者处理速度低于生产速度时，队列长度会持续上涨。堆积会带来延迟变大、磁盘占用上涨、重启恢复变慢，最终可能触发 broker 流控。

### 怎么用

处理堆积先判断原因：消费者异常、下游数据库慢、生产突增、预取数过大或单条消息处理太慢。治理方式包括扩容消费者、优化下游、临时限流生产者、拆分队列、批量消费和把失败消息转死信。

```java
public class BacklogDemo { // 定义堆积判断演示
    public static void main(String[] args) { // 程序入口
        int producePerSecond = 1000; // 每秒生产 1000 条
        int consumePerSecond = 600; // 每秒消费 600 条
        int backlogGrowth = producePerSecond - consumePerSecond; // 计算每秒增长
        System.out.println(backlogGrowth); // 输出：400
    } // 结束入口
} // 结束类
```

预期效果：当生产速度大于消费速度，队列每秒新增堆积 400 条。

### ⚠️ 常见坑

- **坑 1：只扩消费者不看下游** — 数据库已经慢时，扩消费者会让下游更慢。
- **坑 2：预取数过大** — 单个消费者拿走大量消息后失败，会造成重投延迟和负载不均。
- **坑 3：没有队列长度告警** — 堆积要在趋势阶段发现，不能等磁盘满了才处理。

## 重试策略

> 💡 **为什么需要重试策略（Retry Strategy）？**

网络抖动、第三方接口短暂不可用、数据库锁等待都可能导致消费失败。没有重试会丢业务；无限立即重试又会把临时故障放大成持续压力。

### 怎么用

常见做法是有限次数加退避延迟。第一次失败可以短延迟重试，连续失败逐步拉长间隔，超过次数后进入死信队列。重试时要区分可恢复异常和不可恢复异常，例如参数格式错误不应反复重试。

```java
public class RetryStrategyDemo { // 定义重试策略演示
    public static void main(String[] args) { // 程序入口
        int retry = 3; // 当前第 3 次重试
        int delaySeconds = retry * retry * 10; // 使用平方退避计算延迟
        boolean goDeadLetter = retry >= 5; // 超过 5 次进入死信
        System.out.println(delaySeconds); // 输出：90
        System.out.println(goDeadLetter); // 输出：false
    } // 结束入口
} // 结束类
```

预期效果：重试次数越多，下一次重试越晚。

### ⚠️ 常见坑

- **坑 1：所有异常都重试** — 数据格式错误、业务校验失败应直接死信或人工处理。
- **坑 2：立即重试风暴** — 下游故障时立即重试会扩大压力，应退避。
- **坑 3：重试消息不保留上下文** — 消息头应记录重试次数和最后失败原因。

## 消息设计规范

> 💡 **为什么需要消息设计规范（Message Schema）？**

消息一旦发出，生产者和消费者就通过消息结构形成契约。字段随意改名、缺少版本、消息体过大，会让消费者在发布后突然解析失败，造成跨服务事故。

### 怎么用

业务消息至少包含消息 ID、事件类型、业务键、发生时间、版本号和数据体。事件命名建议表达“已经发生的事实”，例如 `OrderCreated`，不要命名成命令式的 `CreateOrder`。字段增加要兼容旧消费者，字段删除要经过灰度周期。

```java
import java.time.Instant; // 引入时间

public class MessageSchemaDemo { // 定义消息结构演示
    public static void main(String[] args) { // 程序入口
        String eventType = "OrderCreated"; // 使用事实型事件名
        String version = "v1"; // 设置消息版本
        String occurredAt = Instant.now().toString(); // 记录事件发生时间
        System.out.println(eventType + ":" + version); // 输出：OrderCreated:v1
        System.out.println(occurredAt.length() > 0); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：消息具备可追踪、可演进的基本字段。

### ⚠️ 常见坑

- **坑 1：消息只放数据库主键** — 消费者还要回查数据库，高峰时会把异步压力转回数据库。
- **坑 2：消息放完整大对象** — 字段越多越难兼容，敏感字段也更容易泄露。
- **坑 3：没有版本号** — 生产者升级后旧消费者无法判断结构差异。

## 队列隔离

> 💡 **为什么需要队列隔离（Queue Isolation）？**

不同业务的重要性和消费速度不同。如果短信通知、订单状态、积分发放共用一个队列，低优先级消息堆积可能拖慢核心业务消息。

### 怎么用

按领域、优先级和处理耗时拆分队列。核心交易事件使用独立队列和消费者组，低优先级通知单独队列，慢任务可以再拆成专门队列。隔离后要分别设置告警阈值和死信队列。

```java
public class QueueIsolationDemo { // 定义队列隔离演示
    public static void main(String[] args) { // 程序入口
        String event = "payment-success"; // 准备事件类型
        String queue = event.startsWith("payment") ? "core.queue" : "notice.queue"; // 核心事件进核心队列
        System.out.println(queue); // 输出：core.queue
    } // 结束入口
} // 结束类
```

预期效果：核心消息不会被普通通知消息阻塞。

### ⚠️ 常见坑

- **坑 1：队列拆得过细** — 过多队列增加运维和监控成本，应按风险拆分。
- **坑 2：只隔离队列不隔离消费者资源** — 消费者线程池和数据库连接也可能互相抢占。
- **坑 3：死信仍共用一个队列** — 死信也要能按业务来源排查。

## 监控告警

> 💡 **为什么需要 RabbitMQ 监控告警（Monitoring and Alerting）？**

消息系统的问题往往先表现为堆积、消费延迟、磁盘水位或连接异常。如果没有监控，业务方通常要等用户投诉“短信没发”“订单状态没变”才发现。

### 怎么用

关键指标包括队列长度、入队速率、出队速率、未确认消息数、消费者数量、磁盘水位、内存水位、连接数和死信数量。告警不能只看瞬时值，还要看持续时间和增长趋势。

```java
public class MqMonitorDemo { // 定义 MQ 监控演示
    public static void main(String[] args) { // 程序入口
        int ready = 5000; // 模拟待消费消息数
        int consumers = 0; // 模拟消费者数量
        boolean alert = ready > 1000 && consumers == 0; // 有堆积且无消费者则告警
        System.out.println(alert); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：队列无人消费且堆积时触发告警。

### ⚠️ 常见坑

- **坑 1：只监控 broker 存活** — broker 活着不代表消息被消费。
- **坑 2：告警阈值所有队列一样** — 核心队列和低优先级队列阈值应不同。
- **坑 3：没有消费延迟指标** — 队列长度不高也可能有旧消息长期未处理。

## 本地消息表

> 💡 **为什么需要本地消息表（Transactional Outbox）？**

下单成功后要发消息通知库存、积分和物流，但数据库事务和 MQ 发送不是同一个原子操作。如果数据库提交成功后应用崩溃，消息可能没有发出；如果先发消息再提交数据库，下游可能读到不存在的订单。本地消息表把业务数据和待发送消息放在同一个数据库事务里，解决“本地事务与发消息一致”的核心问题。

### 怎么用

业务事务中同时写订单表和消息表，消息表状态为 `NEW`。后台任务扫描 `NEW` 消息发送到 RabbitMQ，收到生产者确认后改为 `SENT`；失败则增加重试次数，超过上限进入人工处理。消费者仍然要幂等，因为发送任务失败重试可能造成重复消息。

```java
import java.util.ArrayList; // 引入 ArrayList
import java.util.List; // 引入 List

public class OutboxPatternDemo { // 定义本地消息表演示
    public static void main(String[] args) { // 程序入口
        List<String> orders = new ArrayList<>(); // 模拟订单表
        List<String> outbox = new ArrayList<>(); // 模拟本地消息表
        orders.add("order-1001"); // 在事务中写订单
        outbox.add("OrderCreated:order-1001"); // 在同一事务中写消息
        System.out.println(orders.size() + outbox.size()); // 输出：2
    } // 结束入口
} // 结束类
```

预期效果：业务记录和待发送消息一起落库，后续可以可靠补发。

### ⚠️ 常见坑

- **坑 1：消息表扫描无分片** — 消息量大时单任务扫描会慢，应按 ID、时间或状态分片。
- **坑 2：发送成功但状态更新失败** — 后台任务会再次发送，消费者必须幂等。
- **坑 3：消息表永久膨胀** — 已发送消息要归档或按审计周期清理。

### 进阶说明

横向对比：本地消息表通用、可排查，但有扫描延迟；RocketMQ 事务消息封装更强，但绑定特定中间件；分布式事务框架更重，通常不为普通事件通知引入。选型指南：RabbitMQ 项目优先本地消息表加生产者确认。

## 消费确认与拒绝

> 💡 **为什么需要消费确认与拒绝（Consumer Ack and Reject）？**

消费者拿到消息并不代表业务处理成功。只有在数据库写入、第三方调用或状态变更完成后确认，RabbitMQ 才能安全删除消息；处理失败时要决定重新入队、进入死信还是直接丢弃。

### 怎么用

手动确认模式下，成功后发送 ack；可恢复异常可以 nack 并重新入队或投递到重试队列；不可恢复异常应 reject 且不重新入队，让消息进入死信队列。批量确认可以提升性能，但失败定位更复杂，初学阶段先掌握单条确认。

```java
public class ConsumerAckDecisionDemo { // 定义消费确认决策演示
    public static void main(String[] args) { // 程序入口
        boolean businessOk = false; // 模拟业务处理失败
        boolean recoverable = true; // 模拟异常可恢复
        String action = businessOk ? "ack" : (recoverable ? "retry" : "dead-letter"); // 决定动作
        System.out.println(action); // 输出：retry
    } // 结束入口
} // 结束类
```

预期效果：不同处理结果对应确认、重试或死信。

### ⚠️ 常见坑

- **坑 1：消费前就 ack** — 后续业务失败时消息已删除，造成丢消息。
- **坑 2：所有失败都重新入队** — 毒消息会无限循环，拖垮消费者。
- **坑 3：批量 ack 范围过大** — 中间某条失败时，很难精确恢复。

## 预取数与消费并发

> 💡 **为什么需要预取数（Prefetch Count）与消费并发？**

RabbitMQ 会把消息推给消费者，如果单个消费者一次拿太多消息，其他消费者可能空闲，而这个消费者手里堆满未确认消息。合理的预取数可以让负载更均匀，也能限制单个消费者故障时的影响范围。

### 怎么用

预取数表示消费者最多同时持有多少条未确认消息。处理很快且幂等的任务可以适当提高预取数；处理慢、占数据库连接或调用第三方的任务应降低预取数。消费并发要结合下游能力，不是越大越好。

```java
public class PrefetchDemo { // 定义预取数演示
    public static void main(String[] args) { // 程序入口
        int consumerThreads = 4; // 消费线程数
        int prefetchPerThread = 10; // 每线程预取 10 条
        int maxUnacked = consumerThreads * prefetchPerThread; // 计算最多未确认消息
        System.out.println(maxUnacked); // 输出：40
    } // 结束入口
} // 结束类
```

预期效果：可以估算消费者最多积压多少未确认消息。

### ⚠️ 常见坑

- **坑 1：预取数太大** — 消息分配不均，失败重投慢，内存占用高。
- **坑 2：并发超过数据库能力** — 消费者变多后，下游连接池可能先被打满。
- **坑 3：所有队列同一预取数** — 快任务和慢任务应使用不同配置。

## 消息优先级

> 💡 **为什么需要消息优先级（Message Priority）？**

同一队列中可能同时有普通通知和紧急通知。如果所有消息严格按进入顺序处理，紧急消息会被大量普通消息挡在后面。优先级队列允许高优先级消息更早被投递。

### 怎么用

RabbitMQ 支持声明优先级队列，并在消息属性中设置 priority。优先级数量不宜过多，常见做法是 0 到 5 或 0 到 10。更强的隔离通常不是靠优先级，而是把核心业务拆成独立队列。

```java
public class PriorityDemo { // 定义消息优先级演示
    public static void main(String[] args) { // 程序入口
        int normal = 1; // 普通消息优先级
        int urgent = 5; // 紧急消息优先级
        boolean urgentFirst = urgent > normal; // 判断紧急消息更优先
        System.out.println(urgentFirst); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：优先级高的消息具备更早被消费的机会。

### ⚠️ 常见坑

- **坑 1：用优先级替代队列隔离** — 核心业务最好独立队列，不要和低优先级任务混在一起。
- **坑 2：优先级等级过多** — broker 维护成本增加，业务也难判断。
- **坑 3：期待绝对实时** — 优先级只影响排队顺序，不保证立即处理。

### 进阶说明

选型指南：少量紧急消息可用优先级；核心链路与普通链路资源隔离时优先拆队列；实时性要求极高时要结合专门消费者和限流。

## 削峰填谷

> 💡 **为什么需要削峰填谷（Traffic Peak Shaving）？**

秒杀、活动报名、批量导入开始时，请求会在短时间内集中到来。后端数据库和第三方接口不能按峰值无限扩容，消息队列可以先接住请求，把瞬时高峰变成消费者可承受的稳定处理速度。

### 怎么用

削峰的关键不是“把请求都丢进 MQ”，而是先判断哪些动作可以异步。用户提交后可以立即返回“已受理”，后续由消费者慢慢处理；但库存校验、资格校验等必须立刻决定的步骤不能盲目异步。消费者处理速度要小于下游安全容量，并通过队列长度估算用户等待时间。

```java
public class PeakShavingDemo { // 定义削峰演示
    public static void main(String[] args) { // 程序入口
        int incomingPerSecond = 5000; // 高峰每秒进入 5000 个请求
        int consumerPerSecond = 800; // 消费者每秒安全处理 800 个
        int queued = incomingPerSecond - consumerPerSecond; // 计算每秒进入队列的数量
        System.out.println(queued); // 输出：4200
    } // 结束入口
} // 结束类
```

预期效果：高峰流量被队列暂存，消费者按安全速度处理。

### ⚠️ 常见坑

- **坑 1：削峰后不给用户状态** — 用户不知道任务是否完成，应提供查询或通知。
- **坑 2：队列无限堆积** — 超过业务可等待时间时要限流、拒绝或降级。
- **坑 3：异步后仍同步查结果** — 前端立即轮询会把压力转移到查询接口。

## 异步边界设计

> 💡 **为什么需要异步边界设计（Asynchronous Boundary）？**

并不是所有业务步骤都适合放进 MQ。边界设计错误会让用户过早看到成功，实际后续失败；也可能把一个本来简单的同步流程拆成难排查的多段链路。

### 怎么用

判断异步边界时看三个问题：用户是否必须立即知道结果，失败后是否能补偿，重复执行是否安全。发短信、写操作日志、生成报表适合异步；扣款、创建唯一订单、权限校验通常要同步或有强补偿。

```java
public class AsyncBoundaryDemo { // 定义异步边界演示
    public static void main(String[] args) { // 程序入口
        boolean needImmediateResult = false; // 是否需要立即知道结果
        boolean canRetry = true; // 是否可以失败重试
        boolean async = !needImmediateResult && canRetry; // 满足条件才异步
        System.out.println(async); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：只有不要求即时结果且可补偿的步骤才适合异步化。

### ⚠️ 常见坑

- **坑 1：主流程过早返回成功** — 后续异步失败会让用户感知和真实状态不一致。
- **坑 2：失败补偿没人负责** — 异步链路必须定义重试、死信和人工处理。
- **坑 3：链路拆得太碎** — 过多消息跳转会增加延迟和排查成本。

## ✅ 你已经学会了什么

- [ ] 我能说明消息队列用于异步、解耦和削峰的具体场景。
- [ ] 我理解生产者、交换机、队列、消费者和确认机制的职责。
- [ ] 我能区分 Direct、Fanout、Topic、Headers 交换机。
- [ ] 我能解释死信队列和延迟队列的使用方式与常见坑。
- [ ] 我知道消息持久化需要队列、消息和生产者确认共同配合。
- [ ] 我能用 Java/Spring Boot 的思路发送和消费 RabbitMQ 消息。
- [ ] 我能说明 RabbitMQ 集群、Classic Queue、Quorum Queue 的边界。
- [ ] 我能解释生产者确认和消费者确认分别解决什么问题。
- [ ] 我能为消费者设计幂等处理，避免重复消费造成业务错误。
- [ ] 我能判断什么时候需要局部顺序消息，并知道它会牺牲并发。
- [ ] 我能通过生产消费速率判断消息堆积，并制定扩容或限流方案。
- [ ] 我能设计有限次数、退避延迟和死信兜底的重试策略。
- [ ] 我能为消息设计 ID、事件类型、业务键、时间和版本字段。
- [ ] 我能按业务优先级做队列隔离。
- [ ] 我能为 RabbitMQ 设计队列长度、消费延迟和死信告警。
- [ ] 我能用本地消息表保证业务事务和消息发送可补偿。
- [ ] 我能根据业务成功、可恢复失败和不可恢复失败选择 ack、retry 或 dead-letter。
- [ ] 我能设置预取数和消费并发，避免未确认消息失控。
- [ ] 我能判断何时使用消息优先级，何时拆分独立队列。
- [ ] 我能用队列削峰，并估算堆积与处理速度。
- [ ] 我能判断业务步骤是否适合作为异步边界。

## 📚 延伸阅读

- 想深入了解：搜索 "RabbitMQ official tutorials Java"
- 想深入了解：搜索 "RabbitMQ quorum queues"
- 想深入了解：搜索 "Spring AMQP reference manual"
- 相关知识点：消息队列生态对比（见 33）
