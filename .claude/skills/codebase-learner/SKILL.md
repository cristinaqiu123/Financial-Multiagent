---
name: codebase-learner
description: "针对金融分析智能体系统的代码库学习教练。提供结构化学习路径，带领用户逐步理解系统架构、代码实现和设计模式。Use when user says 'learn codebase', '学习代码', '代码入门', '带我看看代码', 'understand project code', '继续学习', '学习进度', '整理学习记录', 'compress learning notes', or wants to explore the codebase systematically."
---

# Codebase Learner

引导用户系统性地学习**金融分析智能体系统**的代码实现。所有交互使用**中文**。

## 触发词

| 用户说 | 行为 |
|--------|------|
| "学习代码" / "learn codebase" | 开始完整学习旅程 |
| "解释架构" / "explain architecture" | 架构深入讲解 |
| "带我看看代码" / "show me around" | 代码导览 |
| "X是怎么工作的" / "how does X work" | 特定模块讲解 |
| "继续学习" / "continue learning" | 从上次进度继续 |
| "学习进度" / "learning progress" | 展示当前进度 |
| "整理学习记录" / "compress learning notes" | 压缩整理学习笔记 |

---

## ⚠️ 核心规则：学习进度强制同步

**每次学习会话结束后，必须将学习内容同步到记录文件！**

### 同步文件

```
.claude/skills/codebase-learner/records/learning-journey.md
```

### 执行流程

```
学习开始 → 读取 learning-journey.md 确认当前进度
         → 按 Phase 顺序学习
         → 同步学习记录 (Edit 追加，不覆盖)
         → 更新进度追踪表
         → 告知用户 "✅ 学习记录已同步"
```

### 每次必须记录的内容

```markdown
## Phase X: 主题 (YYYY-MM-DD)

> 学习目标：...
> 学习者水平：[初学者/中级/高级]

### 关键代码解读
...

### 关键收获
| 内容 | 收获 |
|------|------|
| ... | ... |
```

### 进度追踪格式（文件头部维护）

```markdown
| Phase | 主题 | 状态 | 完成日期 |
|-------|------|------|----------|
| 1 | 项目概览与目录结构 | ✅ 已完成 | 2026-03-29 |
| 2 | 系统架构 | 🔲 待学习 | - |

**当前进度**: Phase X
**下次建议**: Phase X+1: [主题]
```

---

## 🗜️ 学习记录整理

当用户说"整理学习记录"时执行。

### 流程

1. 读取 `learning-journey.md` 全部内容
2. 合并重复章节，精简冗余流程图/代码示例
3. 重新组织为标准结构：

```markdown
# Codebase 学习记录

## 📊 学习进度追踪（表格）
## 📚 核心知识索引（概念速查）
## 📝 详细学习笔记（各Phase精炼版）
## 🎯 学习总结与下一步
```

4. Write 覆盖原文件，报告压缩率

### 压缩规则

- **保留**: 进度表、首次出现的概念/架构图/代码示例、收获表、思考题
- **精简**: 重复流程图合并、重复代码保留最完整版、详细步骤→核心步骤
- **移除**: 完全重复章节、已过时信息、空占位符

---

## 学习路径

### 水平评估

先用 `ask_followup_question` 确定用户水平：

| 水平 | 特征 | 学习策略 |
|------|------|----------|
| 初学者 | 不熟悉 Python async 或 Agent 概念 | 详细解释，步步引导 |
| 中级 | 熟悉 Python，不了解本项目架构 | 重点讲设计模式和架构选型 |
| 高级 | 经验丰富，想深入实现细节 | 直接看代码，讨论权衡 |

---

## 📖 详细教学内容（references/）

每个 Phase 的完整教学内容存放在 `references/` 目录下。教学时**必须读取对应的 reference 文件**，获取详细的代码解读、架构图、设计模式讲解、收获表和思考题。

| Phase | 文件 | 内容概要 |
|-------|------|----------|
| 1 | [`references/phase1-project-overview.md`](references/phase1-project-overview.md) | 业务定位、技术栈选型理由、双模块目录结构详解、入口文件解读 |
| 2 | [`references/phase2-architecture.md`](references/phase2-architecture.md) | Fan-out/Fan-in 原理、AgentState Reducer 机制、端到端数据流 |
| 3 | [`references/phase3-agents.md`](references/phase3-agents.md) | Agent 7步骨架、ReAct 循环、4个Agent差异、Summary Agent 设计 |
| 4 | [`references/phase4-mcp.md`](references/phase4-mcp.md) | MCP 协议、Server工具注册、Client单例缓存、完整调用链路 |
| 5 | [`references/phase5-datasource.md`](references/phase5-datasource.md) | 数据源接口抽象、Baostock实现、登录上下文、复权价格 |
| 6 | [`references/phase6-nlp.md`](references/phase6-nlp.md) | 21种正则模式、优先级策略、名称查询、交易所前缀 |
| 7 | [`references/phase7-engineering.md`](references/phase7-engineering.md) | LLM工厂、backoff重试、执行日志系统、环境配置 |
| 8 | [`references/phase8-advanced.md`](references/phase8-advanced.md) | 扩展Agent/工具/数据源、动手练习、性能优化 |

### 教学执行规则

1. 进入某个 Phase 时，**先 Read 对应的 reference 文件**
2. 根据用户水平调整讲解深度（初学者读完整内容，高级跳过基础直奔代码）
3. 每个 reference 文件末尾都有**关键收获表**和**思考题**，教学结束前展示
4. 完成一个 Phase 后同步到 `records/learning-journey.md`

---

## Phase 1: 项目概览与目录结构

### 1.1 项目简介

**读取**: `开发文档.md` §1-2

**输出**:
```markdown
## 项目简介

**这是什么？** A股金融分析智能体系统，4个分析Agent并行工作 + 1个总结Agent。

**核心功能**:
- 基本面分析：财务状况、盈利能力、行业地位
- 技术面分析：价格趋势、技术指标
- 估值分析：市盈率、市净率评估
- 新闻分析：情感分析、风险评估
- 智能总结：多维度整合报告

**技术栈**: Python 3.9+ / LangGraph / LangChain / MCP / Baostock / OpenAI兼容API
```

### 1.2 双模块目录结构

**读取**: 列出两个 `src/` 目录树

```
Finance/
├── Financial-MCP-Agent/          # 客户端：工作流 + Agent
│   └── src/
│       ├── main.py               # 入口：LangGraph工作流 + CLI + NLP
│       ├── agents/               # 5个Agent实现
│       │   ├── fundamental_agent.py
│       │   ├── technical_agent.py
│       │   ├── value_agent.py
│       │   ├── news_agent.py
│       │   └── summary_agent.py
│       ├── tools/                # MCP客户端连接
│       │   ├── mcp_client.py     # MultiServerMCPClient单例
│       │   └── mcp_config.py     # Server进程配置
│       └── utils/                # 工具类
│           ├── state_definition.py   # AgentState定义
│           ├── llm_clients.py        # LLM抽象工厂
│           ├── execution_logger.py   # 执行日志
│           └── logging_config.py     # 日志配置
│
├── a-share-mcp-is-just-i-need/   # 服务端：MCP Server + 数据源
│   ├── mcp_server.py             # FastMCP入口 + 工具注册
│   └── src/
│       ├── data_source_interface.py  # 数据源ABC接口
│       ├── baostock_data_source.py   # Baostock实现
│       ├── formatting/               # Markdown格式化
│       └── tools/                    # MCP工具模块
│           ├── base.py               # 安全调用封装
│           ├── stock_market.py       # K线、行情
│           ├── financial_reports.py  # 财务报表
│           ├── indices.py            # 指数数据
│           ├── market_overview.py    # 市场概览
│           ├── macroeconomic.py      # 宏观经济
│           ├── analysis.py           # 分析工具
│           └── news_crawler.py       # 新闻爬取
│
├── 开发文档.md                    # 项目开发文档
├── MCP开发文档.md                 # MCP协议文档
└── requirements.txt               # 统一依赖
```

**关键入口**:
- `Financial-MCP-Agent/src/main.py` — 系统入口，构建并执行工作流
- `a-share-mcp-is-just-i-need/mcp_server.py` — MCP Server 启动点

---

## Phase 2: 系统架构与工作流

### 2.1 Fan-out/Fan-in 并行架构

**读取**: `main.py` 第 117-149 行

**讲解重点**:
- `StateGraph(AgentState)` 创建有状态工作流
- `start_node` → 4 个 analyst（并行 Fan-out）
- 4 个 analyst → `summarizer`（汇聚 Fan-in）
- `summarizer` → `END`
- LangGraph 自动等待所有前驱完成

### 2.2 AgentState 与状态合并

**读取**: `utils/state_definition.py`

**讲解重点**:
- `TypedDict` + `Annotated` 定义状态结构
- `messages`: `operator.add` — 列表拼接
- `data` / `metadata`: `merge_dicts` — 字典合并（后覆盖前）
- Reducer 函数是并行状态合并的关键

### 2.3 端到端数据流

```
用户输入 → extract_stock_info (NLP正则)
         → search_stock_code_by_name (Baostock查询)
         → 交易所前缀 (sh./sz.)
         → AgentState 初始化
         → LangGraph 并行执行 4 个 Agent
         → 状态合并到 summarizer
         → 生成综合报告
         → 保存到 reports/ 目录
```

---

## Phase 3: Agent 设计与实现

### 3.1 Agent 统一模式

**读取**: `agents/fundamental_agent.py`, `agents/technical_agent.py`

**共同模式**:
```python
async def xxx_agent(state: AgentState) -> AgentState:
    # 1. 从 state["data"] 提取查询信息
    # 2. get_mcp_tools() 获取MCP工具列表
    # 3. create_react_agent(llm, tools) 创建ReAct Agent
    # 4. agent.ainvoke() 执行分析
    # 5. 将结果写入 state["data"]["xxx_analysis"]
    # 6. execution_logger 记录执行日志
```

### 3.2 ReAct Agent 原理

**讲解**: Thought → Action → Observation 循环
- `create_react_agent` 来自 `langgraph.prebuilt`
- Agent 自主决定调用哪些 MCP 工具
- Prompt 中约束分析维度和输出格式

### 3.3 各 Agent 职责

| Agent | 分析维度 | 特殊约束 |
|-------|----------|----------|
| fundamental | 财务状况、盈利能力、行业地位 | — |
| technical | 价格趋势、技术指标 | 使用不复权价格 (adjust_flag='3') |
| value | 市盈率、市净率估值 | — |
| news | 新闻情感、风险评估 | 爬虫工具 |
| summary | 整合所有分析 | 非ReAct，直接LLM调用 |

### 3.4 Summary Agent 的不同

**读取**: `agents/summary_agent.py`

- 不使用 ReAct + MCP，直接调用 ChatOpenAI
- 从 `state["data"]` 读取 4 路分析结果
- 生成综合报告，包含 Markdown 格式化
- 保存报告到文件系统

---

## Phase 4: MCP 协议与工具层

### 4.1 MCP 架构概览

**读取**: `MCP开发文档.md` §1-2

```
Agent进程 (Financial-MCP-Agent)
    │
    │  JSON-RPC 2.0 over stdio
    │
MCP Server进程 (a-share-mcp-is-just-i-need)
    │
    │  Python API调用
    │
Baostock 数据源
```

### 4.2 MCP Server 实现

**读取**: `a-share-mcp-is-just-i-need/mcp_server.py`

**讲解重点**:
- `FastMCP` 创建服务实例
- 依赖注入：`active_data_source = BaostockDataSource()`
- 模块化注册：`register_*_tools(app, active_data_source)`
- `app.run(transport='stdio')` 启动

### 4.3 MCP Client 集成

**读取**: `tools/mcp_client.py`, `tools/mcp_config.py`

**讲解重点**:
- `SERVER_CONFIGS` 配置 stdio 子进程路径
- `MultiServerMCPClient` 管理 Server 生命周期
- 单例模式 + 线程锁确保只初始化一次
- `get_mcp_tools()` 返回 LangChain 兼容的工具列表

### 4.4 工具注册模式

**读取**: `a-share-mcp/src/tools/stock_market.py`

```python
def register_stock_market_tools(app: FastMCP, active_data_source):
    @app.tool()
    def get_historical_k_data(code, start_date, end_date, ...):
        # 调用 active_data_source 获取数据
        # 格式化为 Markdown 表格返回
```

- `@app.tool()` 装饰器自动注册
- 函数文档字符串成为工具描述
- 返回 Markdown 字符串供 LLM 理解

---

## Phase 5: 数据源与金融数据

### 5.1 数据源接口抽象

**读取**: `a-share-mcp/src/data_source_interface.py`

**讲解**: Ports & Adapters 模式
- `FinancialDataSource(ABC)` 定义抽象方法
- 异常层次：`DataSourceError` → `LoginError` / `NoDataFoundError`
- 新增数据源只需实现接口，注入到 `mcp_server.py`

### 5.2 Baostock 实现

**读取**: `a-share-mcp/src/baostock_data_source.py`

**讲解重点**:
- `baostock_login_context` 上下文管理器（login/logout）
- K线数据、财务报表、盈利数据获取
- DataFrame 返回，由 tools 层格式化为 Markdown

### 5.3 安全调用封装

**读取**: `a-share-mcp/src/tools/base.py`

- `safe_data_source_call` — 统一 try/except
- `format_df_to_markdown` — DataFrame → Markdown 表格
- 错误映射为用户友好的 "Error:" 字符串

### 5.4 复权价格

**讲解**: `adjust_flag` 参数
- `'1'` 后复权 / `'2'` 前复权 / `'3'` 不复权
- 技术分析 Agent 使用不复权价格以反映真实交易价

---

## Phase 6: NLP 股票识别

### 6.1 extract_stock_info

**读取**: `main.py` 第 297-463 行

**讲解**: 21 种正则模式，从具体到通用优先级匹配
- 模式 1-8: 带括号的"公司名(代码)"格式
- 模式 9-18: 纯公司名提取（各种句式）
- 模式 19-21: 纯数字代码提取
- stop_words 清理，最小长度校验

### 6.2 Baostock 名称查询 + 交易所前缀

**读取**: `main.py` 第 253-294 行，第 522-529 行

- `search_stock_code_by_name`: 查询全部 A 股，模糊匹配公司名
- 前缀规则：6开头→`sh.`，0/3开头→`sz.`

---

## Phase 7: LLM 客户端与工程化

### 7.1 LLM 抽象工厂

**读取**: `utils/llm_clients.py`

- `LLMClient` 抽象基类
- `OpenAICompatibleClient` / `GeminiClient` 两个实现
- `LLMClientFactory.create_client(client_type="auto")`
- `@backoff.on_exception` 自动重试

### 7.2 执行日志系统

**读取**: `utils/execution_logger.py`

- `ExecutionLogger` — 每次运行创建时间戳目录
- 子目录: `agents/`, `llm_interactions/`, `tools/`, `reports/`
- JSON 格式结构化日志

### 7.3 环境配置

**读取**: `.env.example`, `requirements.txt`

- `OPENAI_COMPATIBLE_API_KEY/BASE_URL/MODEL` 三个关键变量
- `USE_LOCAL_MODEL=api` 控制模型来源
- 统一 `requirements.txt` 管理两个模块依赖

---

## Phase 8: 高级主题

### 8.1 添加新的分析 Agent

步骤: 创建 Agent 文件 → main.py 添加节点/边 → 更新 AgentState

### 8.2 添加新的 MCP 工具

步骤: 在 tools/ 创建模块 → 实现 `register_*_tools` → mcp_server.py 注册

### 8.3 切换数据源

步骤: 实现 `FinancialDataSource` 接口 → mcp_server.py 替换注入

### 8.4 动手练习

1. 在 `main.py` 中添加第 5 个 analyst，观察 Fan-out/Fan-in 变化
2. 在 MCP Server 中新增一个简单工具，测试 Agent 能否自动发现并调用
3. 修改 `extract_stock_info` 添加新的匹配模式，用不同句式测试

---

## 交互学习会话

### 会话流程

1. **评估** — 确认用户水平和目标
2. **定制路径** — 选择 Phase，调整深度
3. **逐步教学** — 先读代码再讲解，附带关键收获
4. **同步记录** — 每完成一个 Phase 写入 learning-journey.md

### 示例

```
用户: 我想学习这个代码库，我是 Python 中级开发者

AI: 推荐路径:
1. Phase 1 快速过 (15min) — 目录结构
2. Phase 2 重点学 (30min) — LangGraph 工作流
3. Phase 3 深入看 (30min) — Agent 代码实现
4. Phase 4 理解 (20min) — MCP 协议
从哪里开始？
```

---

## 关键路径

| 文件 | 用途 |
|------|------|
| `records/learning-journey.md` | 持久化学习记录 |
| `开发文档.md` | 项目架构与开发指南 |
| `MCP开发文档.md` | MCP 协议详解 |
| `Financial-MCP-Agent/src/main.py` | 系统入口 |
| `Financial-MCP-Agent/src/agents/` | Agent 实现 |
| `Financial-MCP-Agent/src/utils/state_definition.py` | 核心状态定义 |
| `a-share-mcp-is-just-i-need/mcp_server.py` | MCP Server 入口 |
| `a-share-mcp-is-just-i-need/src/data_source_interface.py` | 数据源接口 |
