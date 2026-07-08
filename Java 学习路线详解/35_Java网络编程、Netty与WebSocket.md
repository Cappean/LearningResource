# Java 网络编程、Netty 与 WebSocket（Java Network Programming）

> 📌 **适用版本**：Java 17+，Netty 4.1.x，Spring Boot 3.x；Vert.x 4.x 作为响应式网络框架对比。
> 🎯 **学习优先级**：常用：业务开发不一定手写 NIO，但理解它能看懂 Netty、网关、RPC 和长连接系统。
> 📖 **前置要求**：建议先看 06_Java异常处理、IO流与反射.md、11_操作系统基础.md、12_计算机网络基础.md。

---

## BIO

> 💡 **为什么需要 BIO（Blocking I/O）？**

BIO 是 Java 最直观的网络编程模型：一个线程阻塞等待一个连接或一次读写。它适合学习 Socket、请求响应和阻塞调用，但在大量连接时会因为线程数量暴涨而变慢。

### 怎么用

BIO 通常用 `ServerSocket` 接收连接，用 `Socket` 读写数据。每个连接如果都分配一个线程，几千个长连接就会消耗大量内存和上下文切换；因此生产中的高并发网络服务通常不用纯 BIO。

```java
import java.io.OutputStream; // 引入输出流
import java.net.ServerSocket; // 引入服务端 Socket
import java.net.Socket; // 引入客户端连接

public class BioServerDemo { // 定义 BIO 服务端演示
    public static void main(String[] args) throws Exception { // 程序入口并抛出异常
        try (ServerSocket server = new ServerSocket(9090)) { // 监听 9090 端口
            Socket socket = server.accept(); // 阻塞等待一个客户端连接
            OutputStream out = socket.getOutputStream(); // 获取输出流
            out.write("hello\n".getBytes()); // 向客户端写入响应
            socket.close(); // 关闭客户端连接
        } // 自动关闭服务端 Socket
    } // 结束入口
} // 结束类
```

预期效果：启动后用 `telnet 127.0.0.1 9090` 连接，会收到 `hello`。

### ⚠️ 常见坑

- **坑 1：把 `accept()` 卡住当程序死掉** — BIO 阻塞等待是正常行为，需要客户端连接才继续。
- **坑 2：每连接一线程无限创建** — 连接数高时会耗尽线程，至少使用线程池和连接超时。
- **坑 3：读写没有超时** — 客户端半开连接会长期占用线程，应设置 socket timeout。

### 进阶说明

BIO 适合低并发、管理命令、学习协议和简单内部工具。选型指南：连接少且逻辑简单可以用 BIO；面对长连接、高并发、网关和 RPC，应使用 NIO 或 Netty。

## NIO

> 💡 **为什么需要 NIO（Non-blocking I/O）？**

NIO 允许一个线程管理多个连接，线程不必一直阻塞在某个连接上。聊天室、网关、推送服务这类连接多但单连接流量不一定大的系统，适合用非阻塞模型。

### 怎么用

Java NIO 的核心是 Channel、Buffer 和 Selector。Channel 代表连接或文件通道，Buffer 代表读写缓冲区，Selector 监听多个 Channel 上的就绪事件。与 BIO 相比，NIO 代码复杂，但线程利用率更高。

```java
import java.nio.ByteBuffer; // 引入字节缓冲区

public class NioBufferSmallDemo { // 定义 NIO 小演示
    public static void main(String[] args) { // 程序入口
        ByteBuffer buffer = ByteBuffer.allocate(8); // 分配 8 字节缓冲区
        buffer.put((byte) 65); // 写入字符 A 的字节
        buffer.flip(); // 切换为读模式
        System.out.println((char) buffer.get()); // 输出：A
    } // 结束入口
} // 结束类
```

预期效果：缓冲区写入一个字节，切换后读出字符 `A`。

### ⚠️ 常见坑

- **坑 1：忘记 `flip()`** — 写完 Buffer 不切换读模式会读不到刚写的数据。
- **坑 2：以为非阻塞等于更快** — NIO 降低线程阻塞，但业务 CPU 和数据库瓶颈仍然存在。
- **坑 3：半包粘包不处理** — TCP 是字节流，应用层必须设计协议边界。

### 进阶说明

补充说明来源：对照 Java NIO 标准入门大纲，学习 NIO 还要理解直接内存（Direct Buffer）与堆内存缓冲区。直接内存减少一次拷贝，但分配释放成本更高，不能无限使用。

## Channel

> 💡 **为什么需要 Channel（通道）？**

传统流（Stream）强调单向读或写，Channel 更适合 NIO 中的双向、非阻塞和多路复用。网络连接、文件和服务端监听都可以抽象为 Channel。

### 怎么用

常见 Channel 包括 `SocketChannel`、`ServerSocketChannel`、`FileChannel` 和 `DatagramChannel`。网络服务端用 `ServerSocketChannel` 接收连接，客户端连接用 `SocketChannel` 表示。

```java
import java.nio.channels.ServerSocketChannel; // 引入服务端通道

public class ChannelDemo { // 定义 Channel 演示
    public static void main(String[] args) throws Exception { // 程序入口
        ServerSocketChannel channel = ServerSocketChannel.open(); // 打开服务端通道
        channel.configureBlocking(false); // 设置为非阻塞模式
        System.out.println(channel.isBlocking()); // 输出：false
        channel.close(); // 关闭通道
    } // 结束入口
} // 结束类
```

预期效果：服务端通道被设置为非阻塞。

### ⚠️ 常见坑

- **坑 1：Channel 没设置非阻塞就注册 Selector** — 注册到 Selector 的网络 Channel 通常要先配置非阻塞。
- **坑 2：忘记关闭 Channel** — 文件描述符泄漏会导致新连接失败。
- **坑 3：多个线程同时写同一 Channel** — 可能造成消息交错，应串行化写入或使用框架的事件循环。

## Buffer

> 💡 **为什么需要 Buffer（缓冲区）？**

NIO 不直接把数据读进普通变量，而是通过 Buffer 管理读写位置。理解 capacity、position、limit，才能知道为什么写完要 flip、读完要 clear 或 compact。

### 怎么用

Buffer 有写模式和读模式。新建后处于写模式，`put` 写入数据会移动 position；`flip` 把 limit 设置为当前位置并把 position 归零，进入读模式；读完后 `clear` 准备重新写入。

```java
import java.nio.ByteBuffer; // 引入 ByteBuffer

public class BufferDemo { // 定义 Buffer 演示
    public static void main(String[] args) { // 程序入口
        ByteBuffer b = ByteBuffer.allocate(4); // 创建容量为 4 的缓冲区
        b.put((byte) 1); // 写入第一个字节
        b.put((byte) 2); // 写入第二个字节
        b.flip(); // 切换为读模式
        System.out.println(b.get()); // 输出：1
        System.out.println(b.get()); // 输出：2
    } // 结束入口
} // 结束类
```

预期效果：按写入顺序读出 1 和 2。

### ⚠️ 常见坑

- **坑 1：`clear()` 以为会清零数据** — 它只是重置位置，旧数据可能仍在内存中。
- **坑 2：没有检查剩余空间** — 写入超过 limit 会抛异常，应检查 `hasRemaining()`。
- **坑 3：字符解码随便切块** — UTF-8 多字节字符可能跨 Buffer，需要正确解码器。

## Selector

> 💡 **为什么需要 Selector（选择器）？**

如果每个连接都用一个线程等待可读可写，长连接系统会消耗大量线程。Selector 可以让一个线程监听多个 Channel 的连接、读取、写入事件，实现 I/O 多路复用（I/O Multiplexing）。

### 怎么用

把非阻塞 Channel 注册到 Selector，声明感兴趣的事件，例如 OP_ACCEPT、OP_READ、OP_WRITE。事件就绪后，循环处理 selected keys。实际生产中这部分复杂度通常交给 Netty。

```java
import java.nio.channels.Selector; // 引入 Selector
import java.nio.channels.ServerSocketChannel; // 引入服务端 Channel
import java.nio.channels.SelectionKey; // 引入事件 key

public class SelectorDemo { // 定义 Selector 演示
    public static void main(String[] args) throws Exception { // 程序入口
        Selector selector = Selector.open(); // 打开选择器
        ServerSocketChannel server = ServerSocketChannel.open(); // 打开服务端通道
        server.configureBlocking(false); // 设置非阻塞
        server.register(selector, SelectionKey.OP_ACCEPT); // 注册接收连接事件
        System.out.println(selector.keys().size()); // 输出：1
        server.close(); // 关闭通道
        selector.close(); // 关闭选择器
    } // 结束入口
} // 结束类
```

预期效果：Selector 中注册了一个监听连接事件的 Channel。

### ⚠️ 常见坑

- **坑 1：忘记移除 selected key** — 事件可能被重复处理，循环中要移除已处理 key。
- **坑 2：长期注册 OP_WRITE** — 大多数连接总是可写，会导致空转，应只在有待写数据时关注写事件。
- **坑 3：业务逻辑阻塞 I/O 线程** — Selector 线程应快速处理 I/O，耗时业务放到业务线程池。

## Netty 模型

> 💡 **为什么需要 Netty（Netty Networking Framework）？**

手写 NIO 容易出错：半包粘包、线程模型、连接生命周期、内存管理和异常处理都很复杂。Netty 封装了高性能网络编程模型，是 RPC、网关、即时通信、游戏服务和中间件常用基础框架。

### 怎么用

Netty 的核心包括 EventLoop、Channel、ChannelPipeline、ChannelHandler、ByteBuf 和 Bootstrap。EventLoop 负责事件循环，Pipeline 串起编码器、解码器和业务处理器；ByteBuf 替代 Java NIO Buffer，读写指针更易用。

```java
import io.netty.buffer.ByteBuf; // 引入 Netty ByteBuf
import io.netty.buffer.Unpooled; // 引入非池化工具
import java.nio.charset.StandardCharsets; // 引入字符集

public class NettyByteBufDemo { // 定义 Netty ByteBuf 演示
    public static void main(String[] args) { // 程序入口
        ByteBuf buf = Unpooled.buffer(); // 创建 ByteBuf
        buf.writeBytes("hi".getBytes(StandardCharsets.UTF_8)); // 写入 UTF-8 字节
        String text = buf.toString(StandardCharsets.UTF_8); // 读取为字符串
        System.out.println(text); // 输出：hi
        buf.release(); // 释放缓冲区
    } // 结束入口
} // 结束类
```

预期效果：输出 `hi`。如果使用池化 ByteBuf，更要关注引用计数释放。

### ⚠️ 常见坑

- **坑 1：在 EventLoop 中执行阻塞操作** — 数据库、HTTP 调用、文件大读写会卡住所有绑定连接。
- **坑 2：ByteBuf 泄漏** — 引用计数对象未释放会造成直接内存泄漏，应开启泄漏检测并遵守释放规则。
- **坑 3：没有处理半包粘包** — 必须使用长度字段、分隔符或固定长度解码器等协议帧方案。

### 进阶说明

横向对比：原生 NIO 适合学习和极少量底层定制；Netty 适合生产级高性能 TCP/UDP/HTTP 网络服务；Spring WebFlux 适合响应式 Web 业务；Vert.x 适合事件驱动应用平台。选型指南：需要自定义协议、长连接、RPC 框架时优先 Netty；普通 REST 接口用 Spring MVC/WebFlux。

## WebSocket 编程

> 💡 **为什么需要 WebSocket（WebSocket Protocol）？**

HTTP 请求通常是客户端发起、服务端响应，服务端不能方便地主动推送。在线聊天、订单状态推送、协同编辑、实时看板需要长期双向通信，WebSocket 在一次 HTTP Upgrade 后建立全双工连接。

### 怎么用

WebSocket 客户端先发起握手请求，服务端返回升级协议，之后双方通过帧传输文本或二进制消息。Java 中可以用 Spring WebSocket、Netty WebSocket 编解码器或 Jakarta WebSocket API。

```java
import java.net.URI; // 引入 URI

public class WebSocketIdeaDemo { // 定义 WebSocket 思路演示
    public static void main(String[] args) throws Exception { // 程序入口
        URI uri = new URI("ws://localhost:8080/ws"); // 定义 WebSocket 地址
        System.out.println(uri.getScheme()); // 输出：ws
        System.out.println(uri.getPath()); // 输出：/ws
    } // 结束入口
} // 结束类
```

预期效果：能识别 WebSocket 地址的协议和路径。

### ⚠️ 常见坑

- **坑 1：不做心跳** — 中间网络设备可能断开空闲连接，应设计 ping/pong 或应用层心跳。
- **坑 2：连接状态只存在单机内存** — 集群推送要用 Redis、MQ 或连接网关路由用户连接。
- **坑 3：把 WebSocket 当大文件传输** — 长连接适合实时消息，大文件仍用对象存储或 HTTP 分片上传。

### 进阶说明

WebSocket 与 Server-Sent Events（SSE）对比：WebSocket 双向，适合聊天和协同；SSE 单向服务端推送，适合通知和看板且实现更简单。选型指南：需要客户端频繁发消息用 WebSocket；只要服务端推送可考虑 SSE。

## Vert.x

> 💡 **为什么需要了解 Vert.x（Eclipse Vert.x）？**

Vert.x 是 JVM 上的事件驱动工具包，支持异步、非阻塞和多语言。它适合构建轻量网关、实时应用和高并发 I/O 服务，也能帮助理解 Reactor、Event Loop 和响应式编程。

### 怎么用

Vert.x 的基本执行单元是 Verticle，运行在事件循环线程上。和 Netty 类似，事件循环线程不能执行阻塞任务；阻塞逻辑要放到 worker verticle 或专门线程池。

```java
import io.vertx.core.Vertx; // 引入 Vertx

public class VertxDemo { // 定义 Vert.x 演示
    public static void main(String[] args) { // 程序入口
        Vertx vertx = Vertx.vertx(); // 创建 Vertx 实例
        vertx.setTimer(10, id -> { // 设置 10 毫秒定时器
            System.out.println("tick"); // 输出：tick
            vertx.close(); // 关闭 Vertx
        }); // 结束定时器注册
    } // 结束入口
} // 结束类
```

预期效果：程序稍后输出 `tick` 并关闭。

### ⚠️ 常见坑

- **坑 1：在事件循环中阻塞** — `Thread.sleep`、阻塞 JDBC 会拖慢同一个 Event Loop 上的任务。
- **坑 2：用传统同步思维写回调** — 异步链路要处理成功、失败和超时。
- **坑 3：团队不熟响应式模型** — 代码可读性和排障方式与 Spring MVC 不同，引入前要评估学习成本。

### 进阶说明

横向对比：Netty 更底层，适合做协议和网络框架；Vert.x 更像应用工具包，提供 HTTP、Event Bus、异步组合等能力；Spring WebFlux 更贴近 Spring 生态。选型指南：需要自定义网络协议选 Netty；需要事件驱动应用平台可评估 Vert.x；团队以 Spring 为主且做响应式 HTTP，可评估 WebFlux。

## TCP 半包、粘包与协议设计

> 💡 **为什么需要理解 TCP 半包和粘包？**

TCP（Transmission Control Protocol）是字节流，不保留应用层消息边界。发送方写了两次，接收方可能一次读到；发送方写一次，接收方也可能分多次读到。自定义协议如果不处理边界，就会解析错消息。

### 怎么用

常见解决方式有固定长度、分隔符、长度字段和成熟协议。Netty 提供 `FixedLengthFrameDecoder`、`DelimiterBasedFrameDecoder`、`LengthFieldBasedFrameDecoder`。最常见的是长度字段：先读消息长度，再读完整消息体。

```java
import java.nio.ByteBuffer; // 引入 ByteBuffer

public class FrameDemo { // 定义协议帧演示
    public static void main(String[] args) { // 程序入口
        byte[] body = "ok".getBytes(); // 准备消息体
        ByteBuffer frame = ByteBuffer.allocate(4 + body.length); // 分配长度字段加消息体
        frame.putInt(body.length); // 写入消息体长度
        frame.put(body); // 写入消息体
        System.out.println(frame.position()); // 输出：6
    } // 结束入口
} // 结束类
```

预期效果：协议帧总长度为 4 字节长度字段加 2 字节消息体。

### ⚠️ 常见坑

- **坑 1：以为一次 read 就是一条消息** — TCP 不保证应用消息边界，必须自己拆帧。
- **坑 2：长度字段不校验上限** — 恶意长度可能导致内存分配过大，应设置最大帧长度。
- **坑 3：字符分隔符不处理转义** — 文本协议要考虑分隔符出现在正文中的情况。

## 线程模型与背压

> 💡 **为什么需要理解线程模型和背压（Backpressure）？**

高性能网络框架不是只靠少量线程接收连接，还要防止下游处理不过来。背压表示消费者能力不足时，生产或读取速度要降下来，否则内存队列会无限增长。

### 怎么用

Netty 中 I/O 线程负责快速读写，耗时业务放到业务线程池；当写缓冲区过高时，可以暂停读取或拒绝新请求。Vert.x、WebFlux 等响应式框架也强调不要阻塞事件循环，并通过异步结果传递压力。

```java
import java.util.concurrent.ArrayBlockingQueue; // 引入有界队列
import java.util.concurrent.BlockingQueue; // 引入阻塞队列接口

public class BackpressureDemo { // 定义背压演示
    public static void main(String[] args) { // 程序入口
        BlockingQueue<String> q = new ArrayBlockingQueue<>(1); // 创建容量为 1 的队列
        boolean first = q.offer("a"); // 第一次写入成功
        boolean second = q.offer("b"); // 队列满后写入失败
        System.out.println(first); // 输出：true
        System.out.println(second); // 输出：false
    } // 结束入口
} // 结束类
```

预期效果：有界队列在处理不过来时拒绝继续堆积。

### ⚠️ 常见坑

- **坑 1：无界队列堆任务** — 流量高峰会把内存撑爆，应使用有界队列和拒绝策略。
- **坑 2：I/O 线程跑业务** — 一个慢查询会拖累多个连接。
- **坑 3：只看 QPS 不看延迟** — 背压失效时吞吐可能暂时高，但 P99 延迟和内存会恶化。

## ByteBuf 内存管理

> 💡 **为什么需要 ByteBuf 内存管理（ByteBuf Memory Management）？**

Netty 为了性能大量使用直接内存和池化缓冲区。如果 ByteBuf 引用计数没有正确释放，堆内存看起来正常，直接内存却可能持续上涨，最终导致服务不可用。

### 怎么用

ByteBuf 有读指针和写指针，也可能有引用计数。入站消息如果由业务保存或异步使用，要理解谁负责释放；出站写入通常交给 Netty 管理。开发阶段可以开启资源泄漏检测，发现未释放的缓冲区。

```java
import java.nio.ByteBuffer; // 引入 JDK ByteBuffer

public class ByteBufIdeaDemo { // 定义 ByteBuf 管理思路演示
    public static void main(String[] args) { // 程序入口
        ByteBuffer buffer = ByteBuffer.allocateDirect(16); // 分配直接内存缓冲区
        buffer.put((byte) 7); // 写入一个字节
        buffer.flip(); // 切换到读模式
        System.out.println(buffer.get()); // 输出：7
    } // 结束入口
} // 结束类
```

预期效果：演示直接内存缓冲区的读写；真实 Netty ByteBuf 还要关注释放。

### ⚠️ 常见坑

- **坑 1：异步保存 ByteBuf 不 retain** — 原对象可能被释放，后续读取异常。
- **坑 2：异常路径忘记 release** — 解析失败也要释放资源。
- **坑 3：只监控堆内存** — 直接内存泄漏不会完全反映在 Java 堆图里，要监控 direct memory。

## 编码器与解码器

> 💡 **为什么需要编码器和解码器（Encoder and Decoder）？**

网络上传输的是字节，业务处理的是对象或文本。编码器把对象转成字节，解码器把字节还原成消息；如果没有清晰编解码层，业务代码会充满 byte 数组和边界判断。

### 怎么用

Netty 中通常在 Pipeline 前半段放解码器，把 ByteBuf 转成业务消息；后半段放业务 Handler；出站方向放编码器。常见解码器包括长度字段、分隔符、HTTP、WebSocket 等。

```java
import java.nio.charset.StandardCharsets; // 引入字符集

public class CodecIdeaDemo { // 定义编解码演示
    public static void main(String[] args) { // 程序入口
        byte[] bytes = "login".getBytes(StandardCharsets.UTF_8); // 编码为字节
        String message = new String(bytes, StandardCharsets.UTF_8); // 解码为字符串
        System.out.println(message); // 输出：login
    } // 结束入口
} // 结束类
```

预期效果：字符串可以稳定地编码成字节再解码回来。

### ⚠️ 常见坑

- **坑 1：默认字符集不明确** — 不同环境默认字符集可能不同，网络协议要显式使用 UTF-8。
- **坑 2：解码器和协议版本耦合混乱** — 协议升级要保留版本字段或兼容逻辑。
- **坑 3：业务 Handler 里手写拆包** — 应把拆包放到解码器层，保持职责清晰。

### 进阶说明

补充说明来源：Netty 入门大纲通常会把 Pipeline、Encoder、Decoder 一起讲。初学者应把编解码看成“协议层”，把业务 Handler 看成“应用层”，不要混写。

## 心跳与空闲检测

> 💡 **为什么需要心跳和空闲检测（Heartbeat and Idle Detection）？**

长连接可能因为客户端断网、NAT 超时、代理断开而变成半开状态。服务端如果不知道连接已经失效，就会继续保存会话和发送消息，浪费内存并造成推送失败。

### 怎么用

心跳可以由客户端定期发送 ping，也可以由服务端定期检测读写空闲。Netty 常用 `IdleStateHandler` 触发空闲事件，业务 Handler 在超时后发送心跳或关闭连接。

```java
public class HeartbeatIdeaDemo { // 定义心跳思路演示
    public static void main(String[] args) { // 程序入口
        long lastReadAt = System.currentTimeMillis() - 70_000; // 模拟 70 秒未读
        long now = System.currentTimeMillis(); // 获取当前时间
        boolean idle = now - lastReadAt > 60_000; // 判断是否超过 60 秒空闲
        System.out.println(idle); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：连接长时间没有读事件时被识别为空闲。

### ⚠️ 常见坑

- **坑 1：心跳间隔太短** — 大量连接会产生无意义流量，应结合移动网络和网关超时设置。
- **坑 2：只发心跳不处理超时** — 心跳失败要关闭连接并清理用户会话。
- **坑 3：所有客户端同一时刻心跳** — 会形成周期性尖峰，可加入随机抖动。

## 连接会话管理

> 💡 **为什么需要连接会话管理（Connection Session Management）？**

WebSocket、IM 和推送服务需要知道某个用户当前连接在哪台机器、哪个 Channel 上。没有会话管理，服务端无法定向推送，也无法在断线时清理状态。

### 怎么用

单机可以用 Map 保存 userId 到 Channel 的映射；集群中还要把用户到节点的关系写入 Redis 或注册中心。用户重连时要处理旧连接，避免同一账号多个无效连接长期存在。

```java
import java.util.HashMap; // 引入 HashMap
import java.util.Map; // 引入 Map

public class SessionMapDemo { // 定义连接会话演示
    public static void main(String[] args) { // 程序入口
        Map<String, String> sessions = new HashMap<>(); // 模拟用户连接表
        sessions.put("user:1", "channel-A"); // 记录用户所在连接
        sessions.put("user:1", "channel-B"); // 重连后覆盖旧连接
        System.out.println(sessions.get("user:1")); // 输出：channel-B
    } // 结束入口
} // 结束类
```

预期效果：系统能找到用户当前最新连接。

### ⚠️ 常见坑

- **坑 1：断线不清理映射** — 推送会打到无效连接，内存也会泄漏。
- **坑 2：集群只存在本地 Map** — 其他节点不知道用户在哪台机器，必须有路由层或共享注册。
- **坑 3：重连不踢旧连接** — 同一用户多连接策略要明确，是允许多端还是新连接覆盖旧连接。

## TLS 与网络安全

> 💡 **为什么需要 TLS 与网络安全（Transport Layer Security）？**

自定义 TCP、WebSocket 和 HTTP 服务如果在公网传输敏感信息，明文连接会暴露 Token、用户消息和业务数据。TLS 可以加密传输，并通过证书降低中间人攻击风险。

### 怎么用

WebSocket 明文地址是 `ws://`，加密地址是 `wss://`。在架构上可以由 Nginx/网关终止 TLS，再转发到内网 Netty 服务；也可以由 Netty 自己配置 SSL Handler。无论哪种方式，都要校验证书、限制协议版本，并保护私钥。

```java
import java.net.URI; // 引入 URI

public class WssDemo { // 定义 WSS 演示
    public static void main(String[] args) throws Exception { // 程序入口
        URI uri = new URI("wss://example.com/ws"); // 创建加密 WebSocket 地址
        boolean secure = "wss".equals(uri.getScheme()); // 判断是否加密协议
        System.out.println(secure); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：`wss://` 表示 WebSocket 通过 TLS 加密传输。

### ⚠️ 常见坑

- **坑 1：公网长连接使用 ws 明文** — 登录态和消息内容可能被窃听，应使用 wss。
- **坑 2：证书只在浏览器侧考虑** — 移动端、桌面端和服务端客户端也要处理证书信任。
- **坑 3：内外网协议头混乱** — 网关终止 TLS 后，要传递原始协议，后端生成链接才不会错。

### 进阶说明

横向对比：Nginx 终止 TLS 运维集中，适合 WebSocket 网关入口；Netty 内置 TLS 更灵活，适合自定义 TCP 协议或端到端加密要求。选型指南：普通互联网服务优先网关终止，强安全内部协议再评估服务端直接 TLS。

## RPC 协议基础

> 💡 **为什么需要 RPC 协议基础（Remote Procedure Call Protocol）？**

Netty 经常被用来实现 RPC 框架。RPC 看起来像本地方法调用，实际要解决序列化、方法标识、请求 ID、超时、连接复用和响应匹配等网络问题。

### 怎么用

一个最小 RPC 消息通常包含请求 ID、接口名、方法名、参数和超时时间。客户端发送请求后把请求 ID 放入等待表，服务端处理后带着同一个请求 ID 返回，客户端才能把响应交给正确调用方。

```java
import java.util.UUID; // 引入 UUID

public class RpcRequestDemo { // 定义 RPC 请求演示
    public static void main(String[] args) { // 程序入口
        String requestId = UUID.randomUUID().toString(); // 生成请求 ID
        String method = "UserService.findById"; // 定义远程方法
        System.out.println(method + ":" + requestId.length()); // 输出：UserService.findById:36
    } // 结束入口
} // 结束类
```

预期效果：每个远程调用都有唯一请求 ID，便于响应匹配。

### ⚠️ 常见坑

- **坑 1：没有超时控制** — 远程调用可能永远等不到响应，必须设置超时。
- **坑 2：请求 ID 不唯一** — 并发连接复用时响应会匹配错调用。
- **坑 3：异常语义不清** — 网络异常、业务异常、序列化异常要区分处理。

## 零拷贝

> 💡 **为什么需要了解零拷贝（Zero-Copy）？**

高吞吐文件传输、网关转发和日志发送中，数据在内核和用户空间之间反复复制会浪费 CPU。零拷贝技术减少复制次数，提高大文件或大流量传输效率。

### 怎么用

Java NIO 的 `FileChannel.transferTo` 可以利用操作系统能力把文件内容传到目标通道。Netty 也有 `FileRegion` 等能力。零拷贝适合文件传输，不代表业务对象序列化完全没有复制。

```java
public class ZeroCopyIdeaDemo { // 定义零拷贝思路演示
    public static void main(String[] args) { // 程序入口
        long fileBytes = 1024L * 1024L; // 假设文件大小为 1MB
        boolean useTransferTo = fileBytes > 64 * 1024; // 大文件更适合传输优化
        System.out.println(useTransferTo); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：较大文件场景优先考虑传输优化。

### ⚠️ 常见坑

- **坑 1：把零拷贝理解成没有任何复制** — 不同层面的零拷贝含义不同，要看具体 API。
- **坑 2：小消息过度优化** — 小业务消息瓶颈通常在协议和业务处理，不在文件传输复制。
- **坑 3：忽略 TLS 影响** — 加密传输可能改变零拷贝路径。

## 连接压测与调优

> 💡 **为什么需要连接压测与调优（Load Testing and Tuning）？**

长连接服务上线前，如果只测少量请求，很难发现文件描述符不足、端口耗尽、心跳风暴、直接内存泄漏和 P99 延迟问题。压测能提前暴露容量边界。

### 怎么用

压测要区分连接数、消息速率、消息大小和在线时长。系统参数要关注文件描述符、TCP backlog、端口范围和内存；应用指标要关注 EventLoop 延迟、堆内存、直接内存、GC 和丢包重连。

```java
public class CapacityDemo { // 定义容量估算演示
    public static void main(String[] args) { // 程序入口
        int connections = 100_000; // 目标连接数
        int bytesPerConnection = 512; // 假设每连接元数据 512 字节
        long memory = (long) connections * bytesPerConnection; // 估算连接元数据内存
        System.out.println(memory > 0); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：容量规划至少要估算连接元数据和缓冲区占用。

### ⚠️ 常见坑

- **坑 1：只压 QPS 不压连接数** — 长连接系统瓶颈经常来自连接数量。
- **坑 2：压测客户端先到瓶颈** — 客户端机器也要分布式压测，避免误判服务端能力。
- **坑 3：不测断线重连** — 网络抖动后的重连风暴比稳定在线更危险。

## ChannelPipeline 责任链

> 💡 **为什么需要 ChannelPipeline（通道流水线）？**

Netty 把一个连接上的处理逻辑拆成多个 Handler，例如日志、拆包、解码、鉴权、业务处理、编码和异常处理。这样每个 Handler 只做一件事，协议层和业务层不会混在一起。

### 怎么用

入站数据从 Pipeline 头部向后传播，经过解码器后变成业务对象；出站数据从业务 Handler 向前传播，经过编码器变成字节。顺序很重要：长度字段解码器要放在业务解码器之前，业务 Handler 要放在协议解码之后。

```java
import java.util.ArrayList; // 引入 ArrayList
import java.util.List; // 引入 List

public class PipelineOrderDemo { // 定义 Pipeline 顺序演示
    public static void main(String[] args) { // 程序入口
        List<String> pipeline = new ArrayList<>(); // 模拟处理链
        pipeline.add("frame-decoder"); // 先拆协议帧
        pipeline.add("json-decoder"); // 再解码业务对象
        pipeline.add("business-handler"); // 最后执行业务
        System.out.println(pipeline.get(0)); // 输出：frame-decoder
    } // 结束入口
} // 结束类
```

预期效果：Pipeline 顺序体现从字节到业务对象的处理流程。

### ⚠️ 常见坑

- **坑 1：Handler 顺序放反** — 业务 Handler 收到原始 ByteBuf，解析逻辑会混乱。
- **坑 2：一个 Handler 做所有事** — 日志、鉴权、编解码和业务耦合，后续难测试。
- **坑 3：异常不向后传播** — 异常被吞掉后连接状态不清晰，应统一处理。

## 异常处理与连接关闭

> 💡 **为什么需要异常处理与连接关闭（Exception Handling and Close）？**

网络连接随时可能断开，客户端也可能发送非法数据。如果异常处理不规范，轻则日志刷屏，重则连接泄漏、内存泄漏或服务线程被异常打断。

### 怎么用

Netty Handler 中通常重写 `exceptionCaught` 记录必要上下文并关闭异常连接；在 `channelInactive` 中清理会话映射；协议解析失败要返回错误或直接断开。业务异常和协议异常要分开记录，避免把恶意请求当系统故障。

```java
import java.util.HashMap; // 引入 HashMap
import java.util.Map; // 引入 Map

public class CloseCleanupDemo { // 定义连接关闭清理演示
    public static void main(String[] args) { // 程序入口
        Map<String, String> sessions = new HashMap<>(); // 模拟连接会话
        sessions.put("ch-1", "user-1"); // 记录连接
        sessions.remove("ch-1"); // 连接关闭时清理
        System.out.println(sessions.isEmpty()); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：连接关闭后，本地会话映射被清理。

### ⚠️ 常见坑

- **坑 1：异常只打印不关闭** — 非法连接继续占资源，可能反复触发异常。
- **坑 2：关闭连接不清理业务状态** — 用户仍被认为在线，推送会失败。
- **坑 3：日志记录完整消息体** — 可能泄露敏感数据，应记录摘要和请求 ID。

## 粘滞会话与连接路由

> 💡 **为什么需要粘滞会话与连接路由（Sticky Session and Connection Routing）？**

WebSocket 和 TCP 长连接建立后，用户连接只存在某一台服务实例上。集群中任意节点收到“给用户 1001 推送消息”的请求时，必须知道这个用户连接在哪台机器，否则消息无法送达。

### 怎么用

简单方案是负载均衡按 Cookie 或 IP 做粘滞，让同一用户更可能连接同一节点；更通用的方案是连接建立后把 `userId -> nodeId` 写入 Redis，业务服务先查路由，再把消息发给对应节点。大型系统会独立出连接网关层。

```java
import java.util.Map; // 引入 Map

public class RouteLookupDemo { // 定义连接路由演示
    public static void main(String[] args) { // 程序入口
        Map<String, String> route = Map.of("user:1001", "node-A"); // 模拟路由表
        String node = route.get("user:1001"); // 查询用户所在节点
        System.out.println(node); // 输出：node-A
    } // 结束入口
} // 结束类
```

预期效果：推送前能定位用户连接所在节点。

### ⚠️ 常见坑

- **坑 1：只靠 IP 粘滞** — 移动网络和代理会导致 IP 变化或大量用户共享 IP。
- **坑 2：路由表无过期** — 异常断线后旧路由长期存在，消息发往不存在节点。
- **坑 3：业务服务直接保存连接** — 服务职责混乱，扩容和发布都会影响在线连接。

## 协议版本兼容

> 💡 **为什么需要协议版本兼容（Protocol Version Compatibility）？**

客户端 App、桌面端、网页端升级节奏不同，服务端不能假设所有连接都使用最新协议。如果协议字段突然变更，旧客户端会解析失败，新客户端也可能无法连接旧服务。

### 怎么用

自定义协议应在消息头中包含版本号、消息类型和长度。新增字段要可选，删除字段要经过灰度期。服务端可以按版本选择不同解码逻辑，或者把老版本转换成内部统一对象。

```java
public class ProtocolVersionDemo { // 定义协议版本演示
    public static void main(String[] args) { // 程序入口
        int version = 1; // 客户端协议版本
        String decoder = version == 1 ? "v1-decoder" : "v2-decoder"; // 根据版本选择解码器
        System.out.println(decoder); // 输出：v1-decoder
    } // 结束入口
} // 结束类
```

预期效果：服务端能够根据协议版本选择兼容逻辑。

### ⚠️ 常见坑

- **坑 1：协议没有版本字段** — 后续升级只能靠猜字段，风险很高。
- **坑 2：服务端只支持最新版** — 旧客户端会大面积失败。
- **坑 3：字段语义复用** — 同一字段在不同版本表达不同含义，会制造隐蔽错误。

### 进阶说明

选型指南：内部短生命周期服务可以较快淘汰旧协议；面向用户终端的长连接协议必须长期兼容；重大变更优先新增消息类型，而不是改变旧消息语义。

## UDP 与 TCP 选择

> 💡 **为什么需要理解 UDP 与 TCP 选择（UDP and TCP Selection）？**

Java 网络编程不只有 TCP。TCP 提供可靠、有序、面向连接的字节流，适合大多数业务协议；UDP 无连接、开销低、可能丢包，适合实时音视频、游戏状态同步、DNS 这类更重视时效的场景。

### 怎么用

普通后台服务、RPC、WebSocket、数据库连接优先 TCP，因为业务通常需要可靠性。UDP 场景要自己处理丢包、乱序、重传或容忍丢失。Netty 同时支持 TCP 和 UDP，但应用协议设计完全不同，不能简单把 TCP Handler 搬到 UDP。

```java
public class UdpTcpChoiceDemo { // 定义 UDP/TCP 选择演示
    public static void main(String[] args) { // 程序入口
        boolean needReliableOrder = true; // 是否需要可靠有序传输
        String protocol = needReliableOrder ? "TCP" : "UDP"; // 根据需求选择协议
        System.out.println(protocol); // 输出：TCP
    } // 结束入口
} // 结束类
```

预期效果：需要可靠有序时选择 TCP。

### ⚠️ 常见坑

- **坑 1：为了性能盲目选 UDP** — 丢包重传和顺序恢复可能让业务复杂度大增。
- **坑 2：认为 TCP 不会粘包** — TCP 可靠但仍是字节流，应用层仍要拆帧。
- **坑 3：UDP 包过大** — 大包容易分片和丢失，应控制单包大小。

### 进阶说明

横向对比：TCP 适合可靠业务消息；UDP 适合可容忍丢失的实时数据；QUIC 基于 UDP 提供可靠传输和更快握手，但 Java 业务接入通常依赖成熟框架或网关。选型指南：默认 TCP，只有明确低延迟且能处理丢包时才选 UDP。

## HTTP/2 与长连接

> 💡 **为什么需要了解 HTTP/2 与长连接（HTTP/2 Long-Lived Connections）？**

现代网关、gRPC 和部分推送系统会使用 HTTP/2。它在一个 TCP 连接上复用多个流，减少连接数量，也让服务间通信更高效。理解它有助于看懂 gRPC、网关代理和连接池行为。

### 怎么用

HTTP/2 的基本单位是 Stream，不同请求可以在同一连接上并发传输。gRPC 常基于 HTTP/2，适合服务间强类型 RPC。WebSocket 和 HTTP/2 都能长连接，但语义不同：WebSocket 是双向消息通道，gRPC 更像方法调用。

```java
public class Http2StreamDemo { // 定义 HTTP/2 流演示
    public static void main(String[] args) { // 程序入口
        int connection = 1; // 一个底层连接
        int streams = 100; // 多个并发流
        boolean multiplex = streams > connection; // 判断是否多路复用
        System.out.println(multiplex); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：一个连接可以承载多个并发请求流。

### ⚠️ 常见坑

- **坑 1：把 HTTP/2 等同 WebSocket** — HTTP/2 多路复用请求流，WebSocket 提供双向消息通道。
- **坑 2：连接级故障影响多个流** — 单个连接断开会影响其上所有流。
- **坑 3：忽略代理支持** — 网关、负载均衡和客户端都要支持对应协议。

## 网络可观测性

> 💡 **为什么需要网络可观测性（Network Observability）？**

长连接或 Netty 服务出问题时，用户只会反馈“连接断了”“消息延迟”。如果没有连接数、读写速率、EventLoop 延迟、异常类型和远端地址统计，很难判断是客户端网络、网关、服务端还是下游业务导致。

### 怎么用

至少记录连接建立、认证成功、断开原因、协议错误、心跳超时和业务消息耗时。指标上关注在线连接数、每秒入站/出站消息数、写缓冲高水位、直接内存、EventLoop 执行延迟和异常关闭数量。

```java
import java.util.HashMap; // 引入 HashMap
import java.util.Map; // 引入 Map

public class NetworkMetricsDemo { // 定义网络指标演示
    public static void main(String[] args) { // 程序入口
        Map<String, Integer> metrics = new HashMap<>(); // 模拟指标集合
        metrics.put("connections", 1200); // 记录连接数
        metrics.put("heartbeatTimeout", 3); // 记录心跳超时次数
        System.out.println(metrics.get("connections")); // 输出：1200
    } // 结束入口
} // 结束类
```

预期效果：服务能暴露连接和异常指标，方便排查。

### ⚠️ 常见坑

- **坑 1：只记录业务日志** — 协议错误和连接关闭原因缺失，无法定位网络层问题。
- **坑 2：日志不带连接 ID** — 多条消息无法串成同一次连接生命周期。
- **坑 3：高频消息全量打日志** — 会拖垮服务，应采样或只记录摘要。

## 优雅停机

> 💡 **为什么需要优雅停机（Graceful Shutdown）？**

长连接服务发布时，如果进程直接退出，在线用户会全部断开，正在处理的消息也可能丢失。优雅停机让服务先停止接收新连接，再通知或等待旧连接迁移，最后释放资源。

### 怎么用

发布前先从负载均衡摘除节点，停止接收新连接；对已有连接发送服务即将关闭通知，等待短时间让客户端重连到其他节点；超时后关闭连接并清理会话。Netty 中还要优雅关闭 bossGroup 和 workerGroup。

```java
public class GracefulShutdownDemo { // 定义优雅停机演示
    public static void main(String[] args) { // 程序入口
        boolean acceptNewConnection = false; // 停止接收新连接
        int activeConnections = 10; // 当前仍有 10 个连接
        boolean waitDrain = !acceptNewConnection && activeConnections > 0; // 等待连接迁移
        System.out.println(waitDrain); // 输出：true
    } // 结束入口
} // 结束类
```

预期效果：服务停机前先进入排水状态，而不是立即退出。

### ⚠️ 常见坑

- **坑 1：负载均衡未摘除就停机** — 新连接仍会打到即将关闭的节点。
- **坑 2：等待无限长** — 优雅停机要有最大等待时间。
- **坑 3：只关线程池不清路由** — Redis 中的用户路由仍指向旧节点，推送会失败。

## ✅ 你已经学会了什么

- [ ] 我能说明 BIO 的阻塞模型和适用边界。
- [ ] 我理解 NIO 用 Channel、Buffer、Selector 支撑多路复用。
- [ ] 我能解释 Channel 的非阻塞设置和资源关闭要求。
- [ ] 我能说明 Buffer 的 position、limit、flip、clear 基本语义。
- [ ] 我能说明 Selector 如何监听多个 Channel 的就绪事件。
- [ ] 我理解 Netty 的 EventLoop、Pipeline、Handler、ByteBuf 模型。
- [ ] 我能说明 WebSocket 的握手、双向通信、心跳和集群连接状态问题。
- [ ] 我知道 Vert.x 的事件驱动模型和不能阻塞事件循环的原因。
- [ ] 我能识别 TCP 半包粘包问题，并知道长度字段协议的基本做法。
- [ ] 我能解释线程模型和背压为什么影响长连接系统稳定性。
- [ ] 我能说明 ByteBuf 和直接内存管理的风险。
- [ ] 我能把编码器、解码器和业务 Handler 分层设计。
- [ ] 我能设计心跳和空闲检测，清理失效连接。
- [ ] 我能管理用户到连接的会话映射，并理解集群路由问题。
- [ ] 我知道 WebSocket 和自定义网络服务为什么需要 TLS。
- [ ] 我能描述 RPC 协议中请求 ID、超时和响应匹配的作用。
- [ ] 我能说明零拷贝适合哪些大文件传输场景。
- [ ] 我能设计长连接服务的连接数、消息速率和重连压测。
- [ ] 我能按正确顺序组织 ChannelPipeline。
- [ ] 我能在连接异常和关闭时清理会话状态。
- [ ] 我能设计集群长连接的粘滞会话或路由表。
- [ ] 我能为自定义协议设计版本兼容策略。
- [ ] 我能根据可靠性和实时性选择 TCP 或 UDP。
- [ ] 我能解释 HTTP/2 多路复用和 WebSocket 的差异。
- [ ] 我能为长连接服务设计连接、心跳、异常和延迟指标。
- [ ] 我能设计长连接服务发布时的优雅停机流程。

## 📚 延伸阅读

- 想深入了解：搜索 "Java NIO Selector tutorial"
- 想深入了解：搜索 "Netty user guide ChannelPipeline ByteBuf"
- 想深入了解：搜索 "WebSocket RFC 6455"
- 想深入了解：搜索 "Eclipse Vert.x documentation"
- 相关知识点：Java IO 流（见 06）、操作系统线程模型（见 11）、TCP/HTTP（见 12）
