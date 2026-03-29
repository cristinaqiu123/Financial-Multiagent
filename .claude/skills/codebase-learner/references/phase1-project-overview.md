# Phase 1: 项目概览与目录结构

> 学习目标：理解项目的业务定位、核心功能、技术栈选型和双模块目录结构

---

## 1.1 项目是什么？

**金融分析智能体系统**（Financial Analysis AI Agent System）是一个面向 A 股市场的智能投研分析系统。

### 核心业务价值

用户输入一句自然语言（如"帮我分析一下比亚迪"），系统自动完成：
1. 识别股票代码和公司名称（NLP）
2. 4 个专业 Agent 并行分析（基本面/技术面/估值/新闻）
3. 1 个总结 Agent 整合所有分析结果
4. 生成 Markdown 综合投资报告

### 核心功能一览

| 功能模块 | 职责 | 数据来源 |
|----------|------|----------|
| 基本面分析 | 财务状况、盈利能力、行业地位 | Baostock 财务报表 API |
| 技术面分析 | 价格趋势、技术指标（MA/MACD/RSI） | Baostock K 线数据 |
| 估值分析 | 市盈率、市净率评估 | Baostock 估值指标 |
| 新闻分析 | 新闻情感分析、风险评估 | 新闻爬虫 |
| 智能总结 | 多维度整合，生成投资建议报告 | 以上 4 路分析结果 |

---

## 1.2 技术栈选型与理由

### 核心技术栈

| 技术 | 用途 | 选型理由 |
|------|------|----------|
| **Python 3.9+** | 开发语言 | AI/数据分析生态最丰富 |
| **LangGraph** | 工作流编排 | 原生支持并行节点、状态合并、有向图 |
| **LangChain** | LLM 应用框架 | 提供 `ChatOpenAI`、消息类型、工具抽象 |
| **MCP (Model Context Protocol)** | AI 工具调用协议 | 标准化 LLM↔工具 通信，解耦 Agent 和数据层 |
| **Baostock** | A 股数据源 | 免费、无需注册、覆盖 K 线/财报/宏观数据 |
| **OpenAI 兼容 API** | LLM 接口 | 兼容多 Provider（OpenAI/Claude/本地模型） |

### 为什么选 LangGraph 而不是其他方案？

| 方案 | 并行支持 | 状态管理 | 缺点 |
|------|----------|----------|------|
| **LangGraph** ✅ | 原生 Fan-out/Fan-in | TypedDict + Reducer | — |
| 顺序链 (LangChain) | 不支持 | 手动传递 | 4 Agent 串行太慢 |
| asyncio.gather | 支持 | 需自己实现 | 无图可视化、无状态合并 |
| Celery/Ray | 支持 | 分布式复杂 | 过度工程化 |

**关键代码**: `Financial-MCP-Agent/src/main.py` 第 59 行 `from langgraph.graph import StateGraph, END`

---

## 1.3 双模块项目结构

系统分为两个独立进程，通过 MCP 协议（JSON-RPC 2.0 over stdio）通信：

```
Finance/                              ← 项目根目录
│
├── Financial-MCP-Agent/              ← 模块一：客户端（Agent 进程）
│   ├── .env                          ← API 密钥配置（不提交到 Git）
│   ├── .env.example                  ← 环境变量模板
│   └── src/
│       ├── main.py                   ← ⭐ 系统入口：LangGraph 工作流 + CLI + NLP
│       ├── __init__.py
│       │
│       ├── agents/                   ← 5 个 Agent 实现
│       │   ├── fundamental_agent.py  ← 基本面分析（ReAct + MCP）
│       │   ├── technical_agent.py    ← 技术分析（ReAct + MCP，不复权价格）
│       │   ├── value_agent.py        ← 估值分析（ReAct + MCP）
│       │   ├── news_agent.py         ← 新闻分析（ReAct + MCP 爬虫）
│       │   └── summary_agent.py      ← 总结 Agent（直接 LLM 调用，非 ReAct）
│       │
│       ├── tools/                    ← MCP 客户端连接
│       │   ├── __init__.py
│       │   ├── mcp_client.py         ← MultiServerMCPClient 单例 + 工具缓存
│       │   ├── mcp_config.py         ← Server 进程的 stdio 配置
│       │   └── openrouter_config.py  ← OpenRouter 可选配置
│       │
│       └── utils/                    ← 工具类
│           ├── state_definition.py   ← ⭐ AgentState（TypedDict + Reducer）
│           ├── llm_clients.py        ← LLM 抽象工厂（OpenAI/Gemini）
│           ├── execution_logger.py   ← 执行日志系统
│           ├── logging_config.py     ← 控制台日志配置
│           └── log_viewer.py         ← 日志查看器
│
├── a-share-mcp-is-just-i-need/      ← 模块二：服务端（MCP Server 进程）
│   ├── mcp_server.py                ← ⭐ FastMCP 入口 + 工具注册 + 依赖注入
│   └── src/
│       ├── __init__.py
│       ├── data_source_interface.py  ← ⭐ FinancialDataSource ABC 接口
│       ├── baostock_data_source.py   ← Baostock 具体实现
│       ├── utils.py                  ← 共享工具（login_context 等）
│       ├── utils_new.py              ← 新版工具函数
│       │
│       ├── formatting/               ← 输出格式化
│       │   ├── __init__.py
│       │   └── markdown_formatter.py ← DataFrame → Markdown 表格
│       │
│       └── tools/                    ← MCP 工具模块（按业务领域划分）
│           ├── __init__.py
│           ├── base.py               ← ⭐ safe_data_source_call 安全封装
│           ├── stock_market.py       ← K 线数据、行情查询
│           ├── financial_reports.py  ← 财务报表（利润/资产负债/现金流）
│           ├── indices.py            ← 指数数据（沪深 300/上证 50 等）
│           ├── market_overview.py    ← 市场概览
│           ├── macroeconomic.py      ← 宏观经济（利率/货币供应）
│           ├── date_utils.py         ← 交易日期工具
│           ├── analysis.py           ← 分析工具
│           └── news_crawler.py       ← 新闻爬虫
│
├── 开发文档.md                        ← 项目开发文档
├── MCP开发文档.md                     ← MCP 协议详解文档
├── requirements.txt                   ← 统一依赖管理
├── reports/                           ← 生成的分析报告
└── logs/                              ← 执行日志目录
```

### 双模块设计的好处

1. **解耦**：Agent 逻辑和数据获取互不依赖，可独立开发/测试
2. **协议标准化**：MCP 让 Agent 不需要知道数据从哪里来
3. **数据源可替换**：Server 端换数据源（如从 Baostock 换到 Akshare），Client 端零改动
4. **进程隔离**：Server 崩溃不影响 Agent 进程主循环

---

## 1.4 关键入口点详解

### 入口一：main.py（Agent 进程）

**文件**: `Financial-MCP-Agent/src/main.py`（约 614 行）

**职责**:
1. 构建 LangGraph 工作流（节点/边/编译）
2. CLI 交互界面（ASCII Banner + 用户输入）
3. NLP 股票信息提取（21 种正则模式）
4. Baostock 名称查询
5. 交易所前缀处理（sh./sz.）
6. 初始化 AgentState 并执行工作流
7. 报告保存和日志记录

**核心代码段** (`main.py` 第 117-149 行):
```python
workflow = StateGraph(AgentState)
workflow.add_node("start_node", lambda state: state)
workflow.add_node("fundamental_analyst", fundamental_agent)
workflow.add_node("technical_analyst", technical_agent)
workflow.add_node("value_analyst", value_agent)
workflow.add_node("news_analyst", news_agent)
workflow.add_node("summarizer", summary_agent)
workflow.set_entry_point("start_node")

# Fan-out: start → 4 个分析 Agent 并行
workflow.add_edge("start_node", "fundamental_analyst")
workflow.add_edge("start_node", "technical_analyst")
workflow.add_edge("start_node", "value_analyst")
workflow.add_edge("start_node", "news_analyst")

# Fan-in: 4 个 Agent → summarizer
workflow.add_edge("fundamental_analyst", "summarizer")
workflow.add_edge("technical_analyst", "summarizer")
workflow.add_edge("value_analyst", "summarizer")
workflow.add_edge("news_analyst", "summarizer")
workflow.add_edge("summarizer", END)

app = workflow.compile()
```

### 入口二：mcp_server.py（MCP Server 进程）

**文件**: `a-share-mcp-is-just-i-need/mcp_server.py`（约 67 行）

**职责**:
1. 创建 FastMCP 实例
2. 依赖注入数据源 `BaostockDataSource()`
3. 按模块注册工具（8 个 `register_*_tools` 调用）
4. 启动 stdio 传输

**核心代码段**:
```python
active_data_source: FinancialDataSource = BaostockDataSource()
app = FastMCP(...)
register_stock_market_tools(app, active_data_source)
register_financial_report_tools(app, active_data_source)
# ... 共 8 个模块
app.run(transport='stdio')
```

---

## 1.5 环境配置

### .env.example

```
OPENAI_COMPATIBLE_API_KEY=your_openai_compatible_api_key
OPENAI_COMPATIBLE_BASE_URL=your_base_url
OPENAI_COMPATIBLE_MODEL=your_model_name
USE_LOCAL_MODEL=api
```

三个关键变量定义了 LLM 的 API 地址和密钥，支持任何 OpenAI 兼容的 Provider。

### requirements.txt

统一管理两个模块的依赖，关键依赖包括:
- `langgraph` / `langchain` / `langchain-openai` — 工作流和 LLM
- `langchain-mcp-adapters` — MCP Client
- `mcp` — MCP Server
- `baostock` — A 股数据
- `backoff` — API 重试
- `python-dotenv` — 环境变量

---

## 关键收获

| 内容 | 收获 |
|------|------|
| 项目定位 | A 股智能投研，4 并行 Agent + 1 总结 Agent |
| 技术栈 | LangGraph 编排 + MCP 工具协议 + Baostock 数据 |
| 双模块架构 | Client（Agent）+ Server（MCP），stdio 通信，解耦 |
| 入口文件 | `main.py` 构建工作流，`mcp_server.py` 注册工具 |
| 环境配置 | `.env` 管理 API 密钥，`requirements.txt` 统一依赖 |

## 思考题

1. 为什么要把 Agent 进程和 MCP Server 分成两个独立模块，而不是放在一个项目里？
2. 如果要把数据源从 Baostock 换成 Tushare，需要修改哪些文件？Client 端需要改吗？
3. `requirements.txt` 为什么放在根目录而不是各模块下？这样做有什么优缺点？
