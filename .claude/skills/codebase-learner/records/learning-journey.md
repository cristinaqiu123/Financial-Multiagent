# Codebase 学习记录

---

## 📊 学习进度追踪

> **项目**: 金融分析智能体系统 (Financial Analysis AI Agent System)
> **首次学习**: 2026-03-29
> **学习者水平**: 初学者

| Phase | 主题 | 状态 | 完成日期 |
|-------|------|------|----------|
| 1 | 项目概览与目录结构 | ✅ 已完成 | 2026-03-29 |
| 2 | 系统架构与工作流 | ✅ 已完成 | 2026-03-29 |
| 3 | Agent 设计与实现 | ✅ 已完成 | 2026-03-29 |
| 4 | MCP 协议与工具层 | ✅ 已完成 | 2026-03-29 |
| 5 | 数据源与金融数据 | ✅ 已完成 | 2026-03-29 |
| 6 | NLP 股票识别 | ✅ 已完成 | 2026-03-29 |
| 7 | LLM 客户端与工程化 | ✅ 已完成 | 2026-03-29 |
| 8 | 高级主题与动手练习 | ✅ 已完成 | 2026-03-29 |

**当前进度**: 8/8 全部完成
**下次学习建议**: 按 `phase8-advanced.md` 做动手练习；需要时用 `project-learner` / `codebase-learner` 复盘

---

## 📚 核心知识索引

> 随学习推进逐步填充

---

## 📝 详细学习笔记

> 各 Phase 的学习记录将追加在此处

### Phase 1: 项目概览与目录结构 (2026-03-29)

> 学习目标：理解项目的业务定位、核心功能、技术栈选型和双模块目录结构
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| 项目定位 | A 股智能投研，输入自然语言 → 输出投资报告 |
| 核心架构 | 4 个分析 Agent 并行 + 1 个总结 Agent |
| 双模块设计 | Client（Agent逻辑）+ Server（数据获取），MCP 协议通信 |
| 关键入口 | `main.py` 构建工作流，`mcp_server.py` 注册数据工具 |
| 环境配置 | `.env` 管理 API 密钥，统一 `requirements.txt` |

### Phase 2: 系统架构与工作流 (2026-03-29)

> 学习目标：理解 LangGraph 并行模式、AgentState 状态合并、端到端数据流
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| Fan-out/Fan-in | 同一节点多条出边=并行，多条入边=等待全部前驱 |
| AgentState | 3 个字段 + Reducer 函数，自动合并并行结果 |
| merge_dicts | `{**d1, **d2}` 创建新字典，保证并行安全（不可变语义） |
| 数据流 | 用户输入→NLP→AgentState→并行Agent→Reducer合并→Summarizer→报告 |
| recursion_limit | 防止 ReAct Agent 无限循环，最多 50 次 |

### Phase 3: Agent 设计与实现 (2026-03-29)

> 学习目标：理解 4 个分析 Agent 的统一模式、ReAct 框架原理、Summary Agent 的不同设计
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| 统一骨架 | 4 个 Agent 共享 7 步执行模式，差异仅在 Prompt 和 temperature |
| ReAct 原理 | Thought→Action→Observation 循环，LLM 自动选择工具 |
| Prompt 约束 | 工具集相同，行为由 Prompt 中的"重要限制"决定，实现职责分离 |
| Summary 不同 | 直接 LLM 调用（非 ReAct），System+User 两段式 Prompt，额外保存文件 |
| 错误隔离 | 双层 try/except，Agent 失败仍返回有效 State，不影响其他 Agent |

### Phase 4: MCP 协议与工具层 (2026-03-29)

> 学习目标：理解 MCP 架构、FastMCP 注册、Client 单例缓存、工具调用链与安全封装
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| MCP | JSON-RPC 2.0 + stdio，Client/Server 解耦，换数据源主要改 Server |
| Server | FastMCP + `register_*_tools`，依赖注入 `FinancialDataSource` |
| Client | `get_mcp_tools()` 单例 + 锁 + 缓存，避免并行 Agent 重复 fork Server |
| 工具发现 | `get_tools()` 拉取列表，Client 不硬编码工具名 |
| 安全封装 | `safe_data_source_call` 统一异常 → 错误字符串 + Markdown 表格返回 |

### Phase 5: 数据源与金融数据 (2026-03-29)

> 学习目标：理解 `FinancialDataSource` 抽象、Baostock 适配器、登录上下文与财务拉取模板、复权含义
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| Ports & Adapters | 工具只依赖接口；`BaostockDataSource` 可替换为其他实现 |
| 异常层次 | `DataSourceError` → `LoginError` / `NoDataFoundError`，工具层统一捕获 |
| 登录上下文 | `baostock_login_context` 保证 `logout`；每次工具调用内一次 login/logout |
| 财务数据 | `fetch_financial_data` + `while rs.next()` 游标模式，避免重复样板代码 |
| 复权 | 接口约定 `'1'` 前复权、`'2'` 后复权、`'3'` 不复权；技术面分析要求 `'3'` |

### Phase 6: NLP 股票识别 (2026-03-29)

> 学习目标：`extract_stock_info` 多模式优先级、`search_stock_code_by_name` 与交易所前缀
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| 优先级 | 「公司名+括号代码」等具体句式先匹配并立即 `return`，避免被宽泛的「分析\s*…」吃掉 |
| 累积分支 | 模式 10 起只填 `company_name`；后续模式在 `not company_name` 时才补位；19–21 补 `stock_code` |
| stop_words | 去掉「一下」「帮我」等噪声，过短名称置 `None` |
| 名称反查 | `query_all_stock` + A 股过滤 + `str.contains`；取第一条匹配 |
| 前缀 | 纯数字代码：`6`→`sh.`，`0`/`3`→`sz.`；Baostock 需要带前缀 |

### Phase 7: LLM 客户端与工程化 (2026-03-29)

> 学习目标：`llm_clients` 工厂与重试、`ExecutionLogger` 目录结构、`logging_config` 与 `.env`
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| LLM 工厂 | `LLMClient` ABC + `OpenAICompatibleClient` / `GeminiClient` + `LLMClientFactory.create_client(auto)` |
| 与 Agent 关系 | 主流程用 LangChain `ChatOpenAI`；`llm_clients` 更偏独立调用/测试场景，存在能力重叠 |
| 重试 | `backoff` 装饰器指数退避；Gemini 的 `giveup` 对非 AFC 类错误快速放弃 |
| ExecutionLogger | 每次运行 `execution_id` 子目录：agents / llm_interactions / tools / reports |
| 工程细节 | `setup_logger` 降噪 + 文件日志；`main` 中 `load_dotenv` + `initialize_execution_logger` |

### Phase 8: 高级主题与动手练习 (2026-03-29)

> 学习目标：扩展 Agent / MCP 工具 / 数据源的路径，性能与练习清单
> 学习者水平：初学者

#### 关键收获

| 内容 | 收获 |
|------|------|
| 新 Agent | `agents/*.py` + `main.py` 的 `add_node` / Fan-out & Fan-in 边 + `summary_agent` 注入新字段 |
| 新 MCP 工具 | Server 模块 `@app.tool()` + `mcp_server.py` 注册；Client 冷启动可发现；热更新需刷新缓存或重启 |
| 换数据源 | 实现 `FinancialDataSource` + `mcp_server.py` 改注入一行 |
| 性能 | 瓶颈多在 ReAct 轮次与 LLM；其次 MCP/Baostock；可缓存、限并发、流式等 |
| 练习 | 跟日志目录、改 NLP 正则、`refresh_mcp_tools`、扩展 `AgentState` 等 |

---

## 🎯 学习总结与下一步

**Codebase 学习路径（8 Phase）已于 2026-03-29 全部完成。**

建议巩固方式：任选 Phase 8 中的练习 1～4 动手做一遍；面试/复盘可配合 `project-learner`、`interview-prep` 技能。
