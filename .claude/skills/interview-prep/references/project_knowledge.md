# 金融分析智能体系统 — 项目知识库

## 1. 系统架构

### 1.1 整体架构
- 四层设计：用户交互层(CLI) → LangGraph工作流引擎 → MCP工具层 → 数据源层(Baostock)
- 多Agent并行：start_node → [fundamental/technical/value/news]_analyst → summarizer → END

### 1.2 核心技术栈
- Python 3.9+, LangChain, LangGraph, MCP协议, OpenAI API(兼容接口), Baostock

### 1.3 双模块结构
- `Financial-MCP-Agent/`: LangGraph客户端，Agent编排与执行
- `a-share-mcp-is-just-i-need/`: MCP Server，金融数据工具提供

## 2. Agent 实现

### 2.1 统一模式
- 签名: `async def xxx_agent(state: AgentState) -> AgentState`
- 流程: 从State取信息 → get_mcp_tools() → ChatOpenAI + create_react_agent → ainvoke → 返回更新State

### 2.2 五个Agent
| Agent | 文件 | 输出Key | 分析内容 |
|-------|------|---------|---------|
| fundamental | fundamental_agent.py | fundamental_analysis | 财务状况、盈利能力、行业地位 |
| technical | technical_agent.py | technical_analysis | 价格趋势、技术指标(必须用不复权价格) |
| value | value_agent.py | value_analysis | PE/PB等估值水平 |
| news | news_agent.py | news_analysis | 新闻情感分析、风险评估 |
| summary | summary_agent.py | final_report | 整合4个Agent结果，生成综合报告 |

### 2.3 关键设计决策
- 技术分析Agent强制指定adjust_flag='3'(不复权)避免价格失真
- 总结Agent不调用MCP工具，只整合其他Agent的分析结果
- 各Agent写不同的State key，merge_dicts自动合并无冲突

## 3. LangGraph 工作流

### 3.1 核心概念
- StateGraph: 有状态图结构
- AgentState(TypedDict): messages(Annotated+operator.add) + data(Annotated+merge_dicts) + metadata
- merge_dicts: `{**d1, **d2}` 字典合并，后者覆盖

### 3.2 图构建流程
1. `StateGraph(AgentState)` 创建
2. `add_node()` 添加6个节点
3. `set_entry_point("start_node")` 设入口
4. `add_edge()` 定义Fan-out(start→4 agents)和Fan-in(4 agents→summarizer)
5. `compile()` 编译
6. `ainvoke(initial_state)` 执行

### 3.3 并行执行
- Fan-out: start_node同时向4个Agent发边
- Fan-in: 4个Agent都连接到summarizer，LangGraph自动等待全部完成
- recursion_limit默认25，建议设50（Agent可能需多次工具调用）

## 4. MCP 协议

### 4.1 架构
- JSON-RPC 2.0通信格式
- stdio传输：Client以子进程启动Server，stdin/stdout交换消息
- 约束：stdout仅输出MCP消息，日志写stderr

### 4.2 Server (FastMCP)
- `mcp_server.py`: 创建FastMCP实例，注册工具，app.run(transport='stdio')
- 模块化注册: register_stock_market_tools / register_financial_report_tools / register_news_crawler_tools
- 依赖注入: BaostockDataSource实例传入各注册函数

### 4.3 Client (MultiServerMCPClient)
- `mcp_client.py`: 全局缓存_mcp_tools，避免重复初始化
- `mcp_config.py`: SERVER_CONFIGS配置Server启动命令和传输方式

### 4.4 工具清单
| 工具 | 功能 |
|------|------|
| get_historical_k_data | K线数据(日/周/月/分钟) |
| get_stock_basic_info | 股票基本信息 |
| get_profit_data | 盈利能力数据 |
| get_operation_data | 运营能力数据 |
| crawl_news | 新闻爬取 |

## 5. 数据源

### 5.1 Baostock
- 免费A股数据API，pip install即用
- login/logout上下文管理(contextmanager)
- 返回DataFrame，统一格式化为Markdown表格

### 5.2 接口抽象
- FinancialDataSource(ABC): 定义标准接口
- 异常层次: DataSourceError → LoginError / NoDataFoundError
- safe_data_fetch: 统一异常捕获和错误消息格式化

### 5.3 复权处理
- adjust_flag='1': 前复权（技术分析趋势）
- adjust_flag='3': 不复权（实际交易价格，报告展示）
- 经典案例：厦门港务 不复权13.79 vs 前复权32.03

## 6. 自然语言理解

### 6.1 extract_stock_info
- 多模式正则匹配，从具体到通用排列
- 支持格式："嘉友国际(603871)"/"分析平安银行"/"000001"等

### 6.2 代码补全
- search_stock_code_by_name: Baostock全量股票列表模糊匹配
- add_exchange_prefix: 6开头→sh., 0/3开头→sz.

## 7. 工程化

### 7.1 日志系统
- ExecutionLogger: 时间戳目录，JSON格式记录Agent执行信息
- logging_config: 分级日志，抑制第三方库噪音

### 7.2 LLM配置
- .env: OPENAI_COMPATIBLE_API_KEY/BASE_URL/MODEL
- 支持任何OpenAI兼容接口（OpenAI/DeepSeek/Ollama等）
- ChatOpenAI: temperature/max_tokens/timeout/request_timeout

### 7.3 容错
- backoff重试: 指数退避，max_tries=3
- recursion_limit: 防ReAct无限循环
- 超时设置: 连接超时+请求超时

## 评估标准

### 面试评分维度
| 维度 | 权重 | 9-10分标准 |
|------|------|-----------|
| 技术深度 | 25% | 能解释设计决策背后的权衡 |
| 架构思维 | 25% | 理解分层/解耦/扩展性设计 |
| 代码熟悉度 | 20% | 能说出文件名/函数名/关键参数 |
| 表达清晰度 | 15% | 逻辑连贯，能由浅入深讲解 |
| 抗压能力 | 15% | 面对质疑能有理有据地辩护 |
