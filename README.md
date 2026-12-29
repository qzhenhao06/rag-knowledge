# rag-knowledge · 企业知识库 RAG 智能问答系统

> 面向企业 HR 场景的 RAG 问答系统：Chroma 向量检索 + BM25 混合召回 + RRF 融合 + BGE Reranker 精排，FastAPI 提供 SSE 流式回答，Vue 3 前端支持多轮会话与来源展示。

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.138+-009688?logo=fastapi&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-LCEL-1C3C3C)
![Chroma](https://img.shields.io/badge/ChromaDB-cosine-FF6B6B)
![Vue 3](https://img.shields.io/badge/Vue-3-42B883?logo=vue.js&logoColor=white)

## 效果预览

| 登录 / 注册 | 欢迎页与快捷入口 |
| --- | --- |
| ![登录页](images/demo/01-login.png) | ![欢迎页](images/demo/02-home.png) |

| 制度问答与来源追溯 | 多轮追问与拒答 |
| --- | --- |
| ![制度问答](images/demo/03-answer.png) | ![多轮追问](images/demo/04-multiturn.png) |

## 项目介绍

企业制度、考勤休假、招聘流程和劳动法规分散在员工手册、SOP、法规文件里，员工问一句「忘记打卡怎么办」，往往要翻好几份文档，还容易拿到过期或不相关的条款。

本项目以虚构企业「启程科技」的模拟制度资料（员工手册、招聘入职与人事管理 SOP、HR 劳动法规参考等）为例，构建一套完整的 RAG 问答系统：

- 把 PDF / Word / Markdown 与结构化知识表整理成带来源、章节、核验状态的 Chunk，写入 Chroma；
- 查询时同时走向量检索和 BM25 关键词检索，用 RRF 融合后再由 BGE Reranker 精排，取最相关的 Top 3 作为上下文；
- 生成时用 LCEL 串联 Prompt 与千问模型，要求只依据资料回答、区分企业制度与国家法规、资料不足时明确拒答，并在末尾列出实际使用的来源；
- 云端模型在首次有效输出前不可用时，自动降级到本地 Ollama 模型；
- FastAPI 通过 SSE 逐段返回回答，MySQL 保存用户与会话历史，JWT 校验登录身份和会话归属。

> 说明：仓库中的企业制度为模拟数据，法规内容仅作为知识库构建与检索方案演示，不构成法律意见。

## 核心功能

- **知识库构建与数据治理**：支持 CSV 知识表与 PDF / Word / Markdown 原始文档解析；只纳入 `include_in_rag=是` 且正文不为空的知识；表格行、国家法规条款、≤300 字的短知识不拆块，长正文按 300 字 / 50 字重叠递归切分；用固定 `chunk_id`（`知识ID-序号`）管理 Chunk，写入 cosine 距离的 Chroma 集合。
- **Metadata 与知识溯源**：每个 Chunk 保留来源文件、类别、章节、法条引用、官方来源、核验状态等元信息，检索命中后可回溯到具体文件与章节，生成时一并注入 Prompt 并在回答末尾列出来源。
- **混合检索**：Chroma 向量检索 Top 10 与 jieba 分词 + BM25 关键词检索 Top 10 并行召回，统一停用词与标点过滤，用 RRF（k=60）按 `chunk_id` 融合去重，输出 Top 10 候选。
- **交叉编码器精排**：使用 `bge-reranker-large` 对 Top 10 候选逐对打分，取 Top 3 构建上下文，提升对制度条款类精确问题的相关性。
- **受控生成与拒答**：LCEL 链路串联检索、精排、Prompt、模型；Prompt 约束只依据参考资料回答、不编造制度与数值、区分企业制度与国家法规、涉及法规时按「结论、法规条款、核验提示、来源」组织回答，资料不足时明确说明无法确认。
- **模型降级**：云端 Qwen 在首次有效输出前出现额度不足 / 限流 / 连接失败 / 服务异常 / 空回复时，沿用同一份 Prompt 切换到本地 Ollama 模型；认证错误、参数错误不触发降级。
- **SSE 流式问答**：`GET /chat/chat` 通过 `StreamingResponse` 返回 `text/event-stream`，前端用原生 `EventSource` 增量渲染回答，输出结束后返回 `[DONE]` 与会话 ID。
- **多轮会话与鉴权**：bcrypt 加盐存储密码，JWT（HS256，60 分钟）登录；`history` 表用 `parent_id` 把同一会话的多轮问答挂在根会话下；历史菜单、会话内容与继续提问都会校验会话归属。

## 技术栈

| 模块 | 技术选型 |
| --- | --- |
| 后端服务 | Python、FastAPI、Uvicorn、Pydantic |
| 大模型应用框架 | LangChain（LCEL、PromptTemplate、RunnableParallel、with_fallbacks） |
| 大语言模型 | 通义千问（百炼 OpenAI 兼容接口）、Ollama 本地模型（降级） |
| Embedding | `thenlper/gte-small-zh`（HuggingFaceEmbeddings 本地加载） |
| 向量数据库 | ChromaDB（HNSW、cosine 距离） |
| 关键词检索 | jieba、rank-bm25（BM25Okapi） |
| 融合与精排 | RRF（k=60）、FlagEmbedding、`bge-reranker-large` |
| 文档处理 | pypdf、python-docx、langchain-text-splitters |
| 数据存储 | MySQL（PyMySQL）、Chroma 本地持久化目录 |
| 用户认证 | bcrypt、python-jose（JWT HS256） |
| 前端 | Vue 3、Vite、Vue Router、Element Plus、Axios、EventSource、marked + DOMPurify |

## 系统架构

系统按「前端 → 接口与鉴权 → 离线建库 / 在线问答 → 数据存储」分层。离线侧把原始资料整理为知识 CSV，经切块、向量化写入 Chroma；在线侧由 FastAPI 校验 JWT 与会话归属后，ChatService 用 LCEL 串联混合检索、精排、Prompt 与模型，SSE 逐段返回回答，完整输出后才保存到 MySQL。

```mermaid
flowchart TB
    subgraph Frontend["① 前端层 · Vue 3 + Element Plus"]
        UI["Login.vue / Chat.vue<br/>注册 · 登录 · 提问 · 历史会话"]
    end

    subgraph FastAPI["② 接口与鉴权层 · FastAPI"]
        API["main.py<br/>/users · /chat · /history 路由"]
        AUTH["AuthUtil + JWTUtil<br/>校验 Token 与会话归属"]
        USER["UsersService + UsersDao<br/>注册 · bcrypt · 登录"]
        HISTORY["HistoryService + HistoryDao<br/>读取当前用户会话"]
        API -->|校验 Token| AUTH
        API -->|注册 / 登录| USER
        API -->|按 historyId 读取历史| HISTORY
    end

    subgraph Offline["③ 离线知识库构建"]
        RAW["HR 原始资料<br/>PDF + DOCX + Markdown"] -.->|Loader 读取、人工核对整理| CSV["正式知识 CSV<br/>整理后的知识条目"]
        CSV --> BUILD["TextSplit + Embedding<br/>HRDataBuild"]
    end

    subgraph RAG["④ 在线问答链路 · ChatService（LCEL）"]
        CHAT["问答编排"]
        HYBRID["混合检索 · HybridRetriever<br/>向量 Top 10 + BM25 Top 10 + RRF"]
        RERANK["精排 · BGE Reranker<br/>Top 3"]
        PROMPT["HR Prompt<br/>当前问题 + 历史对话 + 检索资料"]
        QWEN["云端 Qwen · 正常使用"]:::model
        OLLAMA["本地 Ollama qwen3:1.7b · 故障兜底"]:::fallback
        SSE["流式回答 · ChatController · SSE"]:::done
        CHAT -->|当前问题| HYBRID
        HYBRID -->|RRF Top 10| RERANK
        RERANK -->|Top 3 Document| PROMPT
        CHAT -->|格式化历史| PROMPT
        PROMPT --> QWEN
        QWEN -.->|首次有效输出前发生指定故障| OLLAMA
        QWEN -->|正常生成| SSE
        OLLAMA -->|兜底生成| SSE
    end

    subgraph Storage["⑤ 数据存储"]
        MYSQL[("MySQL<br/>users + history")]:::memory
        CHROMA[("ChromaDB<br/>hr_rag · 知识片段向量索引")]:::memory
    end

    UI -->|注册 / 登录 / 提问| API
    API -->|当前问题 + 历史| CHAT
    USER --> MYSQL
    HISTORY --> MYSQL
    BUILD --> CHROMA
    CHROMA -->|同一批 Chunk 供两路检索| HYBRID
    SSE -->|逐段显示回答| UI
    SSE -->|回答完整成功后| SAVE["保存完整问答 · ChatDao"]:::done
    SAVE --> MYSQL
    SAVE -->|发送 DONE 和根 historyId| UI

    classDef layer fill:#eef2ff,stroke:#4f46e5,color:#172554,stroke-width:2px
    classDef model fill:#ecfdf5,stroke:#059669,color:#064e3b,stroke-width:2px
    classDef data fill:#effcf6,stroke:#059669,color:#064e3b,stroke-width:2px
    classDef source fill:#f8fafc,stroke:#64748b,color:#334155
    classDef done fill:#d4edda,stroke:#28a745,color:#155724
    classDef memory fill:#cce5ff,stroke:#004085,color:#004085
    classDef fallback fill:#fff3cd,stroke:#ffc107,stroke-dasharray:5 5,color:#856404

    class UI,API,AUTH,USER,HISTORY,CHAT,HYBRID,RERANK,PROMPT,SAVE,BUILD layer
    class QWEN model
    class MYSQL,CHROMA memory
    class RAW,CSV source
```

图例说明：

- 蓝色：接口层与业务编排模块
- 绿色：大模型服务
- 浅蓝：数据存储模块
- 黄色虚线：异常时的本地降级链路
- 灰白色：离线资料与知识表

> 检索与生成链路在 `RAG_Hr/chat/service/ChatService.py`；离线建库脚本位于 `RAG_Hr/create_data/`。

## 核心实现细节

### 1. 双路召回 + RRF 融合

- `hybrid_search(question, vector_k=10, bm25_k=10, top_k=10)`：Chroma 向量检索取 Top 10；BM25 索引首次使用时从 Chroma 全量 Chunk 构建并缓存，查询和正文使用同一套 jieba 分词与停用词过滤规则，只保留得分 > 0 的前 10 条。
- RRF 不比较两路分数量纲，只比较排名：

  ```text
  score(chunk) = Σ 1 / (k + rank),  k = 60
  ```

  按 `chunk_id` 去重累加，避免同一 Chunk 被重复喂给模型。
- 加载 BM25 索引时会校验 Chroma 的 `ids / documents / metadatas` 数量一致，且每条 Metadata 的 `chunk_id` 与 ID 一致，防止索引错位。

### 2. 精排与上下文构建

- `rerank(question, docs, top_k=3)` 把问题和每条 Chunk 正文组成 pair，交由 `FlagReranker` 打分后排序取前 3。
- `format_context()` 在每条资料前拼接类型、来源、章节、法规名称 / 法条 / 官方来源、核验状态，再拼接正文，让模型知道每条依据是什么、属于企业制度还是国家法规参考。

### 3. 降级边界：只在「首次有效输出前」切换

```python
llm = RunnableLambda(cloud_stream).with_fallbacks(
    [RunnableLambda(local_stream)],
    exceptions_to_handle=(
        CloudModelUnavailable,
        openai.APIConnectionError,
        openai.RateLimitError,
        openai.InternalServerError,
    ),
)
```

- `cloud_stream` 在拿到第一个非空内容块之前，遇到额度不足 / 限流 / 连接失败 / 服务异常 / 空回复会抛出 `CloudModelUnavailable`（或原始异常），触发本地 Ollama 用同一份 Prompt 继续回答。
- 认证或权限错误、普通参数错误不会降级，直接暴露配置问题。
- 降级只包住模型调用：检索、精排、数据库异常不会误触发备用模型。
- 当前 LangChain 行为下，一旦云端已经输出第一段内容，后续中断不会切换模型，避免回答前后拼接两个模型的内容。

### 4. SSE 流式与「完整后才保存」

- `ChatController.chat` 在生成器里用 `asyncio.to_thread(next, stream, None)` 取同步 RAG 生成器的下一段，再包装成 `data: {"content": "..."}\n\n`；这样客户端断开时异步任务可以及时取消。
- 只有完整拿到所有片段且回答非空后才写 `history` 表，并推送 `{"content": "[DONE]", "historyId": ...}`；中途异常只推送错误事件，不保存半截回答。
- 多轮会话：`historyId=0` 表示新会话，保存后返回新的根会话 ID；后续提问传根会话 ID，新记录以 `parent_id=根ID` 入库，读取时把根记录和所有子记录按 `history_id` 升序还原成对话。
- 原生 `EventSource` 不能自定义请求头，所以后端同时支持 `?token=` 查询参数与 `Authorization: Bearer`；`main.py` 启动 Uvicorn 时关闭 `access_log`，避免把带 Token 的查询串打进日志。

## 接口说明

| 方法 | 路径 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| POST | `/users/register` | 无 | 注册：用户名、密码（bcrypt 哈希）、邮箱 |
| POST | `/users/login` | 无 | 登录：返回 JWT（`SECRET_KEY`、HS256、默认 60 分钟） |
| GET | `/chat/chat?question=&historyId=&token=` | JWT | SSE 流式问答；`historyId` 为 0 开新会话，非 0 需校验会话归属 |
| GET | `/history/queryHistoryMenu` | JWT | 当前用户的根会话列表（标题、时间） |
| GET | `/history/conversationLog?historyId=` | JWT | 指定会话的全部问答消息（校验归属） |

SSE 事件格式：

```text
data: {"content": "根据《员工手册》"}        # 增量文本
data: {"content": "[DONE]", "historyId": 12}  # 结束，返回根会话 ID
data: {"error": "聊天生成失败，请稍后重试"}     # 异常
```

## 项目结构

```text
rag-knowledge
├── README.md
├── images/demo/                     # 功能演示截图
├── RAG_Hr/                          # FastAPI 后端
│   ├── main.py                      # 入口：CORS、路由注册、启动建库
│   ├── ai/
│   │   ├── LoadModel.py             # 云端 Qwen / 本地 Ollama 加载
│   │   ├── LoadEmbeddingModel.py    # gte-small-zh 加载
│   │   ├── LoadRerankerModel.py     # bge-reranker-large 加载（进程内单例）
│   │   ├── LoadChroma.py            # 读取 Chroma 集合 hr_rag
│   │   ├── HybridRetriever.py       # 向量 + BM25 + RRF 融合
│   │   └── Reranker.py              # 交叉编码器精排 Top 3
│   ├── chat/
│   │   ├── controller/              # /chat/chat（SSE）与历史接口
│   │   ├── service/ChatService.py   # LCEL 链路、Prompt、模型降级
│   │   ├── service/HistoryService.py
│   │   └── dao/                     # history 表读写
│   ├── users/                       # 注册 / 登录，bcrypt + JWT
│   ├── common/                      # MySQLUtil、JWTUtil、AuthUtil、PasswordEncryptionUtil
│   ├── create_data/
│   │   ├── load_documents.py        # PDF / Word / Markdown 加载
│   │   ├── TextSplit.py             # CSV 知识表读取、清洗、切块
│   │   ├── ExpandHRData.py          # 模拟补充资料合并进 CSV
│   │   └── HRDataBuild.py           # 向量化并写入 Chroma
│   ├── sql/init.sql                 # users / history 建表语句
│   └── requirements.txt
└── RAG_Hr_vue/                      # Vue 3 + Vite 前端（端口 8080）
    ├── src/components/Login.vue     # 登录 / 注册
    ├── src/components/Chat.vue      # 对话、来源展示、历史会话
    ├── src/api/index.js             # Axios 与 EventSource 封装
    └── vite.config.js               # host localhost，端口 8080
```

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 20+、npm
- MySQL 8.x
- 本地模型文件：`gte-small-zh`、`bge-reranker-large`
- 百炼 API Key；可选：本机 Ollama（降级用）

### 1. 安装依赖

```bash
# 后端
cd RAG_Hr
pip install -r requirements.txt

# 前端
cd ../RAG_Hr_vue
npm install
```

### 2. 准备知识库数据与模型

仓库未包含知识数据集、原始文档和 `chroma_db/` 索引目录（体积较大，且按个人资料整理），需要自行准备：

1. 将知识表放到 `RAG_Hr/datasets/HR知识数据集.csv`。每行一条知识，主要字段：

   | 字段 | 说明 |
   | --- | --- |
   | `id` | 知识编号，作为固定 Chunk ID 前缀 |
   | `source` / `category` / `chapter` / `section` | 来源文件、类别、章、节 |
   | `table_id` / `table_fields` | 表格行标识与字段名（表格行整块保留） |
   | `record_type` | 记录类型，如「章节正文」 |
   | `law_names` / `article_refs` / `official_sources` | 法规名称、法条、官方来源 |
   | `verification` | 核验状态 |
   | `include_in_rag` | 是否入知识库（`是` / 否） |
   | `text` | 知识正文 |

2. 如需从 PDF / Word / Markdown 生成知识表，可参考 `create_data/load_documents.py`、`create_data/ExpandHRData.py` 的格式说明。
3. 下载 `thenlper/gte-small-zh` 与 `bge-reranker-large` 到本机，并修改两个加载文件中写死的本机路径（`LoadEmbeddingModel.py` 的 `MODEL_PATH`、`LoadRerankerModel.py` 的 `MODEL_PATH`）。默认配置为 CPU、非 FP16。

### 3. 构建知识库

```bash
cd RAG_Hr
python create_data/TextSplit.py     # 可选：检查切块数量与示例
python create_data/HRDataBuild.py   # 向量化并写入 chroma_db/
```

### 4. 配置环境变量

在 `RAG_Hr/` 下新建 `.env`：

```dotenv
# 云端模型（百炼 OpenAI 兼容接口）
DASHSCOPE_API_KEY=你的百炼API_Key
DASHSCOPE_BASE_URL=https://你的业务空间.cn-beijing.maas.aliyuncs.com/compatible-mode/v1
LLM_MODEL_NAME=填写控制台中的模型名称

# 本地降级模型（Ollama）
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL_NAME=qwen3:1.7b

# MySQL
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=你的密码
MYSQL_DATABASE=hr_rag

# JWT
SECRET_KEY=替换为足够长的随机字符串
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 5. 初始化数据库

服务启动时会自动创建不存在的库和表（`users`、`history`）；也可以手动执行：

```bash
mysql -u root -p < sql/init.sql
```

### 6. 启动后端

```bash
# 在 RAG_Hr 目录下
python main.py
```

后端运行在 <http://127.0.0.1:8000>（关闭了访问日志，避免记录查询串中的 Token）。

### 7. 启动前端

```bash
# 在 RAG_Hr_vue 目录下
npm run dev
```

打开 <http://localhost:8080>，先注册账号再登录。前端端口固定为 8080，与后端 CORS 白名单一致。

## 业务功能演示

> 截图位于 `images/demo/`，与下面各小节一一对应。

### 1. 注册与登录

注册成功后登录获取 JWT，进入对话页；左侧只加载当前用户自己的历史会话。

![登录页](images/demo/01-login.png)

### 2. 欢迎页与快捷入口

首页展示知识库覆盖范围，并提供「员工手册 / 招聘入职 / 考勤休假 / 劳动合规」四个快捷问题，降低首次使用门槛。

![欢迎页](images/demo/02-home.png)

### 3. 制度问答与来源追溯

以「讲一讲已发 Offer 后公司取消岗位怎么处理？」为例：

1. 后端用 jieba 分词做 BM25 检索，同时做 Chroma 向量检索，RRF 融合取 10 条，Reranker 精排取 3 条；
2. 组装历史对话、3 条资料（含来源 / 章节 / 核验状态）与问题；
3. 云端千问流式生成，前端逐段渲染；
4. 回答明确标注为模拟企业制度、不构成法律结论，并在末尾列出实际使用的来源文件和章节。

![制度问答](images/demo/03-answer.png)

### 4. 多轮追问、拒答与法规边界

连续追问「员工忘记打卡怎么办 → 一个月忘记打卡两次呢 → 实际的工作时间是怎样的」：

- 每轮都携带根会话 `historyId`，后端校验归属后把历史对话带入 Prompt；
- 企业制度口径与劳动法规分开说明，并附核验提示；
- 知识库没有直接依据时明确回复「知识库中没有足够信息，无法确认」，不编造数值或结论。

![多轮追问](images/demo/04-multiturn.png)

### 5. 模型降级演示

将 `DASHSCOPE_API_KEY` 设为无效额度或断开云端连接后提问：在云端首次输出有效内容前失败时，控制台打印「云端模型额度或限流，尝试本地模型」，回答改由本地 Ollama 生成。

## Roadmap

- [ ] 模型路径与设备、FP16 开关改为 `.env` 配置，补充 `.env.example`
- [ ] 为检索、RRF、Prompt 组装、会话归属校验补充单元测试
- [ ] 知识块级权限过滤：用户角色与 Metadata `role` / `level` 结合，在检索阶段过滤
- [ ] 知识版本与冲突管理：Metadata 维护生效时间、失效时间、版本号与优先级
- [ ] 检索效果评估：Recall@K、Precision@K、MRR、NDCG
- [ ] Embedding 与 Reranker 的 GPU 推理、FP16 与批量精排
- [ ] 高频问题缓存与检索结果缓存
- [ ] Docker Compose 一键启动（MySQL + 后端 + 前端）
