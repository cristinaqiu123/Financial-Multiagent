# 项目复习题库 — 金融分析智能体系统

> 按模块分章节，每道题标注难度（⭐基础 / ⭐⭐进阶 / ⭐⭐⭐深挖）。
> 老师按章节顺序出题，确保知识体系完整建立。

---

## 第 1 章：系统架构与设计理念

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 1-01 | 这个项目叫什么名字，整体要解决什么问题？ | ⭐ | 项目定位 | 金融分析智能体系统，对A股市场进行全面分析，多Agent并行工作，提供综合投资分析报告 |
| 1-02 | 系统的核心功能有哪几个？分别分析什么？ | ⭐ | 核心功能 | 基本面分析(财务/盈利/行业)、技术面分析(价格/交易量/指标)、估值分析(PE/PB)、新闻分析(情感/风险)、智能总结 |
| 1-03 | 系统的整体架构分哪几层？从上到下是什么？ | ⭐⭐ | 分层设计 | 用户交互层(CLI/API) → LangGraph工作流引擎 → MCP工具层 → 数据源层(Baostock) |
| 1-04 | 为什么采用多Agent并行架构而不是单Agent串行？ | ⭐⭐ | 架构决策 | 4个分析Agent互不依赖，并行可减少50%+等待时间；各Agent专注单一分析领域，Prompt更精准 |
| 1-05 | 项目有哪两个核心子模块？各自的职责是什么？ | ⭐⭐ | 项目结构 | Financial-MCP-Agent(LangGraph客户端,Agent编排) + a-share-mcp-is-just-i-need(MCP Server,数据工具提供) |
| 1-06 | 项目使用的核心技术栈有哪些？各自用途？ | ⭐ | 技术栈 | Python(开发语言)、LangChain(LLM框架)、LangGraph(工作流编排)、MCP(工具协议)、OpenAI API(LLM接口)、Baostock(A股数据) |
| 1-07 | 用户从输入查询到拿到分析报告，整个链路经过哪些步骤？ | ⭐⭐ | 端到端流程 | 用户输入→extract_stock_info提取代码/名称→search_stock_code补全→start_node→4个Agent并行→summarizer汇总→生成报告 |
| 1-08 | 为什么选择MCP协议而不是直接在Agent内部调用Baostock？ | ⭐⭐⭐ | 协议选型 | 解耦工具实现与Agent逻辑；MCP标准化接口可复用于Copilot/Claude等AI助手；独立进程安全隔离；工具可独立升级 |

---

## 第 2 章：Agent 设计与实现

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 2-01 | 项目中每个Agent的统一函数签名是什么？输入输出是什么类型？ | ⭐ | Agent模式 | `async def xxx_agent(state: AgentState) -> AgentState`；输入是包含query/stock_code的State，输出是更新了分析结果的State |
| 2-02 | Agent内部创建ReAct Agent的步骤是什么？ | ⭐⭐ | ReAct创建 | ①get_mcp_tools获取工具 ②ChatOpenAI创建LLM ③create_react_agent(llm,tools)组合 ④agent.ainvoke执行 |
| 2-03 | 基本面分析Agent的Prompt包含哪些分析维度？ | ⭐ | Prompt设计 | 财务状况分析、盈利能力评估、行业地位分析；提供stock_code和user_query作为上下文 |
| 2-04 | 技术分析Agent的Prompt中为什么要强制指定"不复权价格"？ | ⭐⭐ | 数据准确性 | 前复权价格经过分红送股调整，与实际交易价格不同（如厦门港务不复权13.79 vs 前复权32.03）；报告必须展示真实交易价格 |
| 2-05 | 估值分析Agent主要评估哪些指标？ | ⭐ | 估值维度 | 市盈率(PE)、市净率(PB)等估值水平；结合行业对比和历史估值区间进行评估 |
| 2-06 | 新闻分析Agent的分析目标是什么？ | ⭐ | 新闻分析 | 新闻情感分析(正面/负面/中性)和投资风险评估；对近期新闻进行综合研判 |
| 2-07 | 总结Agent和其他4个Agent的关键区别是什么？ | ⭐⭐ | 汇总逻辑 | 总结Agent不直接调用MCP工具获取数据，而是整合4个Agent的分析结果，生成综合投资建议和最终报告 |
| 2-08 | 每个Agent如何把分析结果写回State？不同Agent的结果会冲突吗？ | ⭐⭐ | 状态更新 | 返回`{"data": {"xxx_analysis": result}}`；各Agent写不同key，merge_dicts自动合并，不会冲突 |
| 2-09 | 如果某个Agent执行失败，会影响其他Agent吗？系统如何处理？ | ⭐⭐⭐ | 容错设计 | 并行Agent独立执行，单个失败不阻塞其他；总结Agent需处理缺失分析结果的情况；recursion_limit防止无限循环 |
| 2-10 | 如果要新增一个"风险分析Agent"，需要修改哪些地方？ | ⭐⭐⭐ | 扩展性 | ①新建agents/risk_agent.py ②在main.py add_node添加节点 ③add_edge连接start_node和summarizer ④总结Agent的Prompt加入风险分析整合 |

---

## 第 3 章：LangGraph 工作流编排

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 3-01 | LangGraph是什么？和LangChain有什么区别？ | ⭐ | 框架定位 | LangGraph是工作流编排框架，用图结构协调多Agent执行流程；LangChain是LLM应用开发框架，提供模型/工具/链式调用等基础组件 |
| 3-02 | StateGraph的构建过程分哪几步？ | ⭐⭐ | 构建流程 | ①StateGraph(AgentState)创建图 ②add_node添加节点 ③set_entry_point设入口 ④add_edge定义边 ⑤compile()编译为可执行App |
| 3-03 | 本项目的工作流图结构是什么？画出节点和边的关系 | ⭐ | 图结构 | start_node → [fundamental/technical/value/news]_analyst(并行) → summarizer → END |
| 3-04 | AgentState的定义中，Annotated和merge_dicts的作用是什么？ | ⭐⭐ | 状态合并 | Annotated为类型添加合并策略；messages用operator.add合并(列表拼接)；data用merge_dicts合并(字典合并,后者覆盖) |
| 3-05 | 什么是Fan-out/Fan-in模式？在本项目中如何实现？ | ⭐⭐ | 并行模式 | Fan-out: start_node同时连接4个Agent(add_edge分叉)；Fan-in: 4个Agent都连接到summarizer(LangGraph自动等待全部完成后执行) |
| 3-06 | recursion_limit是什么？为什么需要调大？ | ⭐⭐ | 递归限制 | LangGraph ReAct Agent的推理-行动循环次数上限，默认25；金融分析需多次调用工具，可能超限，建议设为50 |
| 3-07 | 如果想让某些Agent串行执行（比如先基本面再估值），怎么改图结构？ | ⭐⭐⭐ | 图重构 | 移除fundamental→summarizer边，改为fundamental→value_analyst→summarizer；这样估值Agent可以利用基本面数据 |
| 3-08 | app.ainvoke(initial_state)的initial_state需要包含哪些字段？ | ⭐ | 初始状态 | `{"data": {"query": "用户查询", "stock_code": "sz.000001", "company_name": "平安银行"}, "messages": [], "metadata": {}}` |

---

## 第 4 章：MCP 协议与工具层

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 4-01 | MCP是什么协议？核心解决什么问题？ | ⭐ | MCP基础 | Model Context Protocol，标准化LLM与外部工具的交互；让不同AI助手(Copilot/Claude)复用相同工具 |
| 4-02 | MCP的通信协议是什么？请求和响应的格式？ | ⭐⭐ | JSON-RPC | 使用JSON-RPC 2.0；请求含method/params，响应含result/content数组 |
| 4-03 | 本项目为什么选择stdio传输而不是HTTP？ | ⭐⭐ | 传输选型 | Client以子进程启动Server，通过stdin/stdout交换JSON-RPC；零配置、隐私安全、无需端口管理 |
| 4-04 | MCP Server是用什么库创建的？注册工具的方式是什么？ | ⭐ | Server实现 | 使用FastMCP；通过`@app.tool()`装饰器注册工具函数；模块化注册：各工具文件提供register_xxx_tools函数 |
| 4-05 | MCP Client是如何获取Server提供的工具的？ | ⭐⭐ | Client集成 | MultiServerMCPClient(SERVER_CONFIGS)初始化 → get_tools()获取LangChain兼容工具列表 → 全局缓存避免重复初始化 |
| 4-06 | stdio传输有什么严格约束？为什么日志不能写stdout？ | ⭐⭐ | 传输约束 | stdout仅输出合法MCP消息(JSON-RPC)；日志/调试信息必须写stderr；否则Client无法解析混入的非JSON内容 |
| 4-07 | 工具开发中safe_data_fetch函数的设计目的是什么？ | ⭐⭐ | 错误处理 | 统一捕获NoDataFoundError/LoginError/DataSourceError/ValueError/Exception；返回格式化错误消息而非堆栈，避免Agent混淆 |
| 4-08 | MCP Server提供了哪些工具类别？举出几个具体工具名 | ⭐ | 工具清单 | stock_market(get_historical_k_data/get_stock_basic_info)、financial_reports(get_profit_data/get_operation_data)、news_crawler(crawl_news) |
| 4-09 | 工具的docstring为什么对LLM Agent很重要？ | ⭐⭐⭐ | 工具描述 | LLM通过docstring理解工具功能和参数含义来决定何时调用；描述不清则Agent可能错误调用或漏用工具 |
| 4-10 | 如果要添加一个新的MCP工具（如宏观经济数据），需要哪些步骤？ | ⭐⭐ | 扩展工具 | ①在src/tools/新建文件 ②定义register_xxx_tools函数 ③在mcp_server.py中导入并调用注册函数 ④在data_source中实现数据获取方法 |

---

## 第 5 章：数据源与金融数据处理

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 5-01 | Baostock是什么？为什么选择它作为数据源？ | ⭐ | 数据源选型 | 免费开源的A股数据接口，提供行情/财报/指数等数据；pip install即用，无需注册API Key |
| 5-02 | BaostockDataSource中login/logout是怎么管理的？ | ⭐⭐ | 会话管理 | 使用contextmanager的_login_context()方法；每次数据获取自动login，finally确保logout，避免会话泄漏 |
| 5-03 | FinancialDataSource接口定义了哪些核心方法？ | ⭐⭐ | 接口设计 | get_historical_k_data(K线数据)、get_stock_basic_info(基本信息)、get_profit_data(盈利数据)等抽象方法 |
| 5-04 | adjust_flag参数的三个值分别代表什么？哪种最常用？ | ⭐⭐ | 复权处理 | '1'前复权(调整历史价)、'2'后复权(调整当前价)、'3'不复权(实际交易价)；报告展示用不复权，技术分析趋势用前复权 |
| 5-05 | 数据格式化为什么统一使用Markdown表格？ | ⭐ | 数据格式 | LLM更容易解析结构化Markdown；支持截断大数据集(MAX_MARKDOWN_ROWS=250)；MCP返回文本格式天然兼容 |
| 5-06 | 异常层次设计中，DataSourceError/LoginError/NoDataFoundError的关系？ | ⭐⭐⭐ | 异常设计 | DataSourceError是基类；LoginError(登录失败)和NoDataFoundError(数据未找到)继承自它；上层safe_data_fetch按类型分级处理 |
| 5-07 | 如果要替换Baostock为另一个数据源（如Akshare），需要改什么？不需要改什么？ | ⭐⭐⭐ | 数据源替换 | 新建类继承FinancialDataSource，实现所有抽象方法；在mcp_server.py替换实例化；MCP工具定义和Agent代码不需要修改 |

---

## 第 6 章：自然语言理解与股票识别

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 6-01 | extract_stock_info函数的职责是什么？ | ⭐ | 信息提取 | 从用户自然语言查询中提取公司名称和股票代码；支持多种中文表述格式 |
| 6-02 | 为什么正则匹配的模式顺序很重要？举例说明 | ⭐⭐ | 模式优先级 | 更具体的模式必须先匹配："请分析一下"必须在"请分"之前，否则"请分析一下厦门港务"会被"请分"错误捕获为"析一下厦门港务" |
| 6-03 | 系统支持哪些常见的查询格式？至少说出3种 | ⭐ | 查询格式 | "请帮我分析一下嘉友国际(603871)" / "分析平安银行" / "嘉友国际这只股票怎么样" / "帮我看看000001" |
| 6-04 | 当只提取到公司名称没有代码时，系统怎么处理？ | ⭐⭐ | 代码补全 | 调用search_stock_code_by_name → Baostock login → query_all_stock获取全量列表 → 模糊匹配公司名 → 返回代码 |
| 6-05 | 股票代码的交易所前缀规则是什么？ | ⭐ | 前缀规则 | 6开头→sh.(上交所)，0/3开头→sz.(深交所)；Baostock要求带前缀格式如"sh.600000"/"sz.000001" |
| 6-06 | 如果用户输入的查询完全无法识别股票信息，系统应如何处理？ | ⭐⭐ | 异常处理 | company_name和stock_code都为None时，应提示用户重新输入或提供更明确的股票信息 |
| 6-07 | 如果要支持港股或美股识别，需要改哪些地方？ | ⭐⭐⭐ | 扩展设计 | 新增正则模式匹配港股(00xxx.HK)/美股(AAPL)格式；add_exchange_prefix添加新市场前缀；MCP Server接入对应数据源 |

---

## 第 7 章：LLM集成与工程化

| # | 题目 | 难度 | 考察要点 | 参考答案要点 |
|---|------|------|---------|------------|
| 7-01 | 项目如何支持不同的LLM Provider？通过什么机制切换？ | ⭐⭐ | LLM切换 | .env配置OPENAI_COMPATIBLE_BASE_URL/API_KEY/MODEL；ChatOpenAI支持所有OpenAI兼容接口(OpenAI/DeepSeek/本地模型) |
| 7-02 | ExecutionLogger记录了哪些信息？日志存储在哪里？ | ⭐⭐ | 日志系统 | 记录每个Agent的start_time/end_time/duration/success/input/output；存储在logs/下时间戳命名的目录中 |
| 7-03 | ReAct Agent的Thought-Action-Observation循环是什么意思？ | ⭐ | ReAct原理 | Thought:推理需要什么数据→Action:调用MCP工具获取→Observation:观察工具返回结果→重复或给出最终答案 |
| 7-04 | 为什么要在main.py中抑制transformers/torch等库的日志？ | ⭐⭐ | 日志管理 | 这些库默认输出大量WARNING/INFO日志，干扰用户交互和Agent输出；设置日志级别为ERROR只保留关键错误 |
| 7-05 | API请求超时时如何处理？backoff重试机制是什么？ | ⭐⭐⭐ | 容错机制 | ChatOpenAI配置timeout/request_timeout；backoff.on_exception装饰器实现指数退避重试(第1次等1s,第2次2s,第3次4s)，max_tries=3 |

---

## 题库统计

| 章节 | 题数 | ⭐基础 | ⭐⭐进阶 | ⭐⭐⭐深挖 |
|------|------|--------|----------|----------|
| 第1章：系统架构 | 8 | 2 | 4 | 2 |
| 第2章：Agent实现 | 10 | 3 | 4 | 3 |
| 第3章：LangGraph | 8 | 2 | 4 | 2 |
| 第4章：MCP协议 | 10 | 3 | 5 | 2 |
| 第5章：数据源 | 7 | 2 | 3 | 2 |
| 第6章：股票识别 | 7 | 3 | 2 | 2 |
| 第7章：LLM与工程化 | 5 | 1 | 3 | 1 |
| **合计** | **55** | **16** | **25** | **14** |
