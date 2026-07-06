# AI 大模型应用开发知识路线

## 阶段 1：大模型基础

### 1.1 大模型的基本信息

- 人工智能的演变
  - 什么是 AI
  - AI 1.0
  - AI 2.0
- 大模型和通用人工智能
  - 大模型的定义
  - 人工智能的定义
  - 大模型和人工智能的产品
- 国外大模型
  - GPT
  - Claude
  - Gemini (Bard)
  - Llama
  - Gemma
  - Mistral Large
  - Grok
- 国产人工智能
  - DeepSeek
  - 通义千问
  - 豆包
  - Kimi
  - 文心一言
  - 讯飞星火
  - ChatGLM 系列
  - 百川 Baichuan
  - 腾讯元宝

### 1.2 大模型的原理

- 生成式模型和大语言模型
  - 生成式模型的定义
  - 大语言模型的定义
  - 两者的区别
- 大模型技术
  - OpenAI 系列：GPT1 / GPT2 / GPT3 / InstructGPT / GPT4
  - LLaMA 系列：LLaMA / Alpaca / Vicuna / BaiChuan / LLaMA2 / BaiChuan2
  - BLOOM 系列：BLOOM / BLOOMZ
  - ChatGLM 系列：ChatGLM / ChatGLM2
- Transformer 架构
  - 什么是 Transformer
  - 为什么使用 Transformer
  - Transformer 架构解析
- NLP 基础
  - 数学基础：线性代数 / 概率统计 / 微积分 / 最优化
  - 机器学习：TF-IDF / 朴素贝叶斯 / SVM 在文本分类中的应用 / 线性回归 / 梯度下降 / 逻辑回归 / Softmax
  - 神经网络基础：RNN/LSTM（时序建模）/ CNN（文本分类）/ Optimizer 优化器 / PyTorch 深度学习框架 / CNN 卷积神经网络
  - 基本概念：分词 / 文本预处理 / 特征提取 / 语义角色标注 / 命名实体识别
  - 算法和技术：TF-IDF / Word2Vec（词向量）/ BERT（双向编码器表示）/ GloVe（全局向量词嵌入）/ ELMo（深度上下文化词表示）
  - NLP 模型：RNN / LSTM / 注意力机制
  - NLP 任务：文本分类 / 情感分析 / 机器翻译 / 文本摘要
- 预训练
  - 分词器
    - BPE
    - WordPiece
    - Unigram
    - SentencePiece
  - 分布式训练
    - 分布式训练概述
    - 分布式训练并行策略
    - 分布式训练的集群架构
- 推理规划
  - 思维链提示（Chain-of-Thought Prompting）
  - 由少至多提示（Least-to-Most Prompting）
- LLM 加速
  - 注意力优化：FlashAttention（闪电注意力）/ PagedAttention（分页注意力）
  - CPU 推理加速
  - 推理优化框架
- 强化学习
  - 强化学习概述
  - 强化学习环境
  - 强化学习算法：Q-learning / DQN / Policy Gradient / Actor-Critic
- SFT（监督微调）
- PPO（近端策略优化算法）
  - PPO 介绍
  - 广义优势估计
  - PPO 算法原理
  - PPO 算法对比
  - 基于 PPO 的正向情感倾向性
- RLHF（基于人类反馈的强化学习）
  - InstructGPT 模型分析
  - RLHF 流程
  - RLHF 内部剖析
  - 数据收集和模型训练
  - 数据预处理
  - 模型训练 / 生成 / 评估
  - MOSS-RLHF
  - 奖励模型训练
  - PPO 微调

### 1.3 Prompt

- AI 开发环境
  - Python 快速入门
  - IDE 环境搭建
  - pip 工具的安装和使用
- 提示词工程
  - 提示词（Prompt）和提示工程
  - Prompt 的典型构成要素
  - Prompt 的类型：零样本提示 / 少样本提示 / 上下文学习
- 提示词工程进阶
  - Prompt 调优技巧：思维链（Chain-of-thought）/ 自洽性（Self-Consistency）/ 思维树（Tree-of-thought）
  - 提示词攻击和防范：提示词注入 / 提示词防范
  - 提示词的未来展望：Prompt 与 RAG / Agent / 微调的关系

### 1.4 大模型 API

- 概念介绍
- 专业术语：Endpoints / Token / Prompt / APIKey
- 提示词（Prompt）优化
- 流式输出（WebSocket / SSE）
- Token 计算

---

## 阶段 2：RAG 应用开发工程

### 2.1 RAG

- 检索增强生成
  - LLM 的缺陷
  - RAG 的定义
  - RAG 的应用场景
  - RAG 的三大范式：Naive RAG / Advanced RAG / Modular RAG
  - RAG 的三大部件：检索器 Retriever / 生成器 Generator / 增强方法 Augmentation Method
- Naive RAG Pipeline
  - 知识库构建
    - 文档加载和分块
    - 分块方案
  - Embeddings 向量化
    - 向量化的意义
    - 向量化实践：OpenAI Embedding / 百度文心 Embedding-V1 / GLM Embedding / bge-large-zh-v1.5
    - 向量相似度算法：余弦距离 Cosine / 点积 IP / 欧式距离 L2
  - 向量数据库
    - 向量数据库的作用
    - 向量数据库类型
    - 主流向量数据库对比
  - Prompt 上下文增强设计

### 2.2 RAG 的三大范式和优化

- 三大范式
  - Naive RAG：索引 → 检索 → 生成
  - Advanced RAG：预检索 → 检索增强 → 后检索
  - Modular RAG：混合检索 / 智能编排 / 技术融合
- RAG 技术变体
  - T-RAG（时序感知 RAG）
  - CRAG（纠错增强 RAG）
  - Self-RAG（自反思 RAG）
  - RAG-Fusion（多查询融合 RAG）
  - Rewrite-Retrieve-Read RAG（查询重写 RAG）
- RAG 分析
  - 文档加载准确性和效率
  - 文档切分粒度
  - 错过排名靠前的文档
  - 提取上下文与答案无关
  - 格式错误
  - 答案不完整
  - 未提取到答案
  - 答案太具体或太笼统
  - 幻觉问题
- 索引优化
  - 改善数据细节度
  - 优化索引结构
  - 元数据索引
  - 摘要索引
  - 父子索引
  - 假设性问题索引
- 检索前优化
  - 微调 Embedding 模型
  - 混合检索
  - 问题转换
- 检索后优化
  - 召回重排
  - 信息压缩
  - 知识融合

### 2.3 RAG 项目评估

- RAG 效果评估
  - 质量指标：上下文相关性 / 答案忠实度 / 答案相关性
  - 能力指标：对噪声的鲁棒性 / 负面信息的排除能力 / 信息整合能力
  - 评估工具：RAGAS / ARES / Trulens

### 2.4 RAG 开源项目

- RAGFlow
- FastGPT
- QAnything
- LangChain-chatchat
- GraphRAG

---

## 阶段 3：大模型 Agent 应用架构

### 3.1 LangChain

- 概述
  - LangChain 的定义
  - LangGraph：提示词管理 / 监控 / 链定义和管理
  - LangChain 与 Tavily 检索
- 核心组件
  - Chat models VS LLMs：流式输出 / Token 追踪 / 结构性输出
  - 模型 I/O 封装：Prompts 模版 / 自定义 Prompts 模版 / 序列化模版
  - 数据连接：文本向量化实现 / 向量数据库（Chroma / ES / FAISS / Milvus）/ 文档转换切割
  - Memory 记忆封装：内置链 / Memory 工具使用 / 为链增加 Memory / 多轮对话历史记录
  - 链（Chain）：LCEL 表达式 / LCEL Runnable 协议设计和使用 / LCEL 整合复杂逻辑的多链 / LCEL 添加记忆 / LCEL 中 Chain 与 Prompt 结合

### 3.2 LlamaIndex

- LlamaIndex 的定义
- LlamaIndex 的优势和劣势
- LlamaIndex 与 RAG 检索增强联合应用
- LlamaIndex 与 LangChain 对比

### 3.3 Agent

- Agents 关键技术
  - Agents 介绍
  - Agents 流程与决策图
  - 规划（Planning）：子任务拆解 / 反思和改进
  - 记忆（Memory）
  - 工具使用（Tools）：预制工具 / 预制工具集 / 自定义工具
  - 执行（Action）
- Function Calling
  - 诞生背景
  - 理解 Function Calling
  - 实现过程
  - 远程 Function Calling
  - 支持 Function Calling 的国产模型
- Agent 认知框架
  - ReAct（思考-行动-观察）
  - Plan-and-Execute
  - Self-Ask
  - Thinking and Self-Reflection
- 多 Agent 系统
  - AutoGPT
  - CAMEL 策略
  - AutoGen
  - MetaGPT

### 3.4 可视化开发框架 / Agent IDE

- GPTs
  - GPTs 概述
  - Assistants API：应用场景 / Thread 和 Messages
  - 原生 API
  - 开源大模型
- Coze 扣子
  - Coze 基础：概述 / AI Agent 人设 / 插件系统 / 工作流 / 知识库与变量（Agent 记忆）/ 发布
  - 构建知识库
- Dify
  - Dify 基础架构
  - Dify 实操

---

## 阶段 4：大模型微调和私有化部署

### 4.1 Transformer

- Transformer 结构理解
- Transformer 总体架构
- Self-Attention
- Encoder 和 Decoder
- Multi-head Attention
- 不同 Decoding 方法

### 4.2 开源模型

- 国外开源模型和框架：Llama / Falcon / vLLM / OpenLLM / Ollama / Mistral
- 国内开源模型：ChatGLM / Qwen / Deepseek / Baichuan / Moss / InternLM

### 4.3 Fine-Tuning（模型微调）

- 模型微调介绍
- 选择合适的基座模型
- 数据集的收集和预处理：数据增强 / 数据清洗 / 数据去重
- 微调训练框架：Hugging Face Transformers / PyTorch / DeepSpeed

### 4.4 PEFT（参数高效微调）

- PEFT 介绍
- 主流技术：Adapter Tuning / Prompt Tuning / Prefix Tuning
- LoRA 低秩适配微调：算法原理 / 性能效果
- LoRA 的改进和扩展
  - AdaLoRA（自适应权重矩阵微调）
  - QLoRA（量化低秩适配微调）
  - LongLoRA（长上下文低秩适配微调）
  - SLoRA
- P-Tuning V2 原理

### 4.5 Quantization（量化）

- 模型显存占用和量化技术
  - GPU 算力测算
  - GPU 芯片性能分析
  - 模型运行算力要求
- Transformers 原生量化算法
  - PTQ（训练后量化）
  - QAT（量化感知训练）
- AWQ（激活感知权重量化）
- GPTQ（专为 GPT 设计的量化算法）

### 4.6 语言模型训练数据

- 数据来源：通用数据 / 专业数据
- 数据处理：低质过滤 / 冗余去除 / 隐私消除
- 数据影响：数据规模 / 数据质量 / 数据多样性
- 开源数据集合：Pile / ROOTS / RefinedWeb / SlimPajama

### 4.7 大语言模型评估

- 评估体系
  - 知识和能力
  - 伦理和安全
  - 垂直领域评估
- 评估方法：评估指标 / 评估方法
- 评估实践：基础模型评估 / SFT 与 RL 模型评估

### 4.8 Multimodal（多模态）

- 多模态模型的定义
- 多模态的应用场景
- AIGC 的定义和应用场景
- 图像生成算法
- 基于扩散模型的算法
- DALLE-3 与 Midjourney
- Stable Diffusion 与 ControlNet
- 语音生成技术
- 主流 TTS 技术
