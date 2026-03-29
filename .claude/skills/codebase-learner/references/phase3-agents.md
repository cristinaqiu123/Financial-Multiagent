# Phase 3: Agent 设计与实现

> 学习目标：理解 4 个分析 Agent 的统一模式、ReAct 框架原理、Summary Agent 的不同设计，掌握 Prompt Engineering 在 Agent 中的应用

---

## 3.1 Agent 统一模式（Template Method）

4 个分析 Agent（fundamental/technical/value/news）共享相同的执行骨架：

```python
async def xxx_agent(state: AgentState) -> AgentState:
    """接收 AgentState，返回更新后的 AgentState"""

    # ── 第一步：准备阶段 ──
    execution_logger = get_execution_logger()
    current_data = state.get("data", {})
    current_messages = state.get("messages", [])
    current_metadata = state.get("metadata", {})
    user_query = current_data.get("query")

    # 记录开始
    execution_logger.log_agent_start(agent_name, {...})

    # 验证输入
    if not user_query:
        current_data["xxx_analysis_error"] = "User query is missing."
        return {"data": current_data, "messages": current_messages, "metadata": current_metadata}

    # ── 第二步：创建 LLM 实例 ──
    api_key = os.getenv("OPENAI_COMPATIBLE_API_KEY")
    base_url = os.getenv("OPENAI_COMPATIBLE_BASE_URL")
    model_name = os.getenv("OPENAI_COMPATIBLE_MODEL")

    llm = ChatOpenAI(
        model=model_name, api_key=api_key, base_url=base_url,
        temperature=0.1~0.3, timeout=120, request_timeout=120
    )

    # ── 第三步：获取 MCP 工具 ──
    mcp_tools = await get_mcp_tools()  # 单例 + 缓存

    # ── 第四步：创建 ReAct Agent ──
    agent = create_react_agent(llm, mcp_tools)

    # ── 第五步：构建 Prompt 并执行 ──
    agent_input = f"请分析{company_name}（{stock_code}）的XXX..."
    input_data = {"messages": [HumanMessage(content=agent_input)]}
    response = await agent.ainvoke(input_data, config={"recursion_limit": 50})

    # ── 第六步：提取结果 ──
    ai_messages = [msg for msg in response["messages"] if isinstance(msg, AIMessage)]
    final_output = ai_messages[-1].content if ai_messages else "No analysis generated."

    # ── 第七步：更新状态并返回 ──
    current_data["xxx_analysis"] = final_output
    current_metadata["xxx_agent_executed"] = True
    return {"data": current_data, "messages": updated_messages, "metadata": current_metadata}
```

### 关键设计点

| 设计点 | 实现 | 原因 |
|--------|------|------|
| 函数签名 | `async def xxx(state: AgentState) -> AgentState` | LangGraph 节点要求 |
| 状态不可变 | 创建新 dict 返回，不修改原 state | 并行安全 |
| 错误处理 | 双层 try/except（MCP 异常 + 全局异常） | Agent 崩溃不影响其他 |
| 日志记录 | `execution_logger.log_agent_start/complete/log_llm_interaction` | 审计和调试 |

---

## 3.2 ReAct 框架原理

### Thought-Action-Observation 循环

```
┌──────────────────────────────────────────────────┐
│  ReAct Agent 内部循环                              │
│                                                    │
│  Input: "请分析比亚迪的基本面..."                   │
│                                                    │
│  Thought: 我需要先获取比亚迪的股票基本信息          │
│  Action: get_stock_basic_info(code="sz.002594")    │
│  Observation: [返回的 Markdown 表格数据]            │
│                                                    │
│  Thought: 接下来获取最近的财务报表数据               │
│  Action: get_profit_data(code="sz.002594",          │
│          year="2024", quarter=3)                    │
│  Observation: [盈利能力数据表格]                     │
│                                                    │
│  Thought: 数据已经足够，可以生成分析报告了           │
│  Action: [最终回答]                                  │
│  → 生成基本面分析报告                                │
└──────────────────────────────────────────────────┘
```

### create_react_agent 的工作方式

**来源**: `from langgraph.prebuilt import create_react_agent`

```python
agent = create_react_agent(llm, mcp_tools)
```

- `llm`: ChatOpenAI 实例，负责推理决策
- `mcp_tools`: MCP 工具列表，Agent 可调用的所有工具
- 内部自动构建了一个 LangGraph 子图，包含：
  - **推理节点**: LLM 决定下一步动作
  - **工具执行节点**: 调用选中的工具
  - **循环边**: Observation → 推理 → 下一步动作
- `recursion_limit=50`: 最多执行 50 次循环，防止无限循环

### Agent 的 Prompt 如何引导工具选择

Agent 不需要显式编程"调用哪个工具"。LLM 根据 Prompt 中的分析需求和工具的 **docstring 描述** 自动决定调用顺序。

例如 `fundamental_agent.py` 第 138-162 行的 Prompt:
```
请分析比亚迪（sz.002594）的基本面情况。

请进行以下基本面分析：
1. 获取公司基本信息和行业背景
2. 获取最新财务报表数据
3. 分析盈利能力指标（毛利率、净利率、ROE等）
...

重要限制：请专注于财务数据和基本面指标分析，不要使用crawl_news工具获取新闻信息。
```

最后一行的"重要限制"约束了 Agent 不去调用 `crawl_news` 工具，确保各 Agent 职责分离。

---

## 3.3 四个分析 Agent 的差异

虽然骨架相同，但各 Agent 的 Prompt 和 LLM 配置有细微差异：

### fundamental_agent.py

| 项目 | 值 |
|------|-----|
| temperature | 0.1（更确定性，财务数据要精确） |
| 分析维度 | 基本信息、财务报表、盈利能力、成长能力、运营效率、偿债能力、分红 |
| 数据时间约束 | 使用 2024 年 Q3/Q4，不获取 2025/2026 数据 |
| 工具限制 | 不使用 crawl_news |
| 结果写入 | `state["data"]["fundamental_analysis"]` |

### technical_agent.py

| 项目 | 值 |
|------|-----|
| temperature | 0.3 |
| 分析维度 | K 线数据、价格趋势、技术指标（MA/MACD/RSI）、支撑/阻力位 |
| **特殊约束** | **必须使用不复权价格（adjust_flag='3'）** |
| 工具限制 | 不使用 crawl_news |
| 结果写入 | `state["data"]["technical_analysis"]` |

**不复权价格约束**（`technical_agent.py` 第 136-137 行）:
```
获取K线数据时必须使用不复权价格（adjust_flag='3'），不要使用前复权或后复权价格。
不复权价格才是实际的交易价格。
```

### value_agent.py

| 项目 | 值 |
|------|-----|
| temperature | 0.3 |
| 分析维度 | 市盈率、市净率、PEG、股息率、行业对比 |
| 工具限制 | 不使用 crawl_news |
| 结果写入 | `state["data"]["value_analysis"]` |

### news_agent.py

| 项目 | 值 |
|------|-----|
| temperature | 0.3 |
| 分析维度 | 新闻爬取(≥5条)、情感评分(1-5)、风险评分(1-5)、股价影响 |
| **唯一使用 crawl_news 工具的 Agent** | |
| 结果写入 | `state["data"]["news_analysis"]` |

---

## 3.4 Summary Agent —— 完全不同的设计

**文件**: `Financial-MCP-Agent/src/agents/summary_agent.py`

### 与分析 Agent 的关键差异

| 维度 | 分析 Agent (4个) | Summary Agent |
|------|-----------------|---------------|
| 框架 | ReAct Agent (create_react_agent) | 直接 LLM 调用 (ChatOpenAI) |
| 工具 | 使用 MCP 工具 | 不使用任何工具 |
| 输入 | 用户查询 + 股票信息 | 4路分析结果文本 |
| Prompt | 单一 HumanMessage | System + User 两段 |
| 输出 | 单一分析文本 | 完整 Markdown 报告 + 文件保存 |

### Summary Agent 的执行流程

```python
async def summary_agent(state: AgentState) -> Dict[str, Any]:
    # 1. 从 state["data"] 获取 4 路分析结果
    fundamental_analysis = current_data.get("fundamental_analysis", "Not available")
    technical_analysis = current_data.get("technical_analysis", "Not available")
    value_analysis = current_data.get("value_analysis", "Not available")
    news_analysis = current_data.get("news_analysis", "Not available")

    # 2. 构建 System Prompt（定义角色 + 报告格式）
    system_prompt = """你是一个专业金融分析师，负责创建全面、深入的股票分析报告...
    严格遵循以下报告格式：
    # 综合分析报告
    ## 执行摘要
    ## 基本面分析
    ## 技术分析
    ## 估值分析
    ## 新闻分析
    ## 综合评估
    ## 风险因素
    ## 投资建议
    ## 附录
    """

    # 3. 构建 User Prompt（注入 4 路分析结果）
    user_prompt = f"""
    FUNDAMENTAL ANALYSIS: {fundamental_analysis}
    TECHNICAL ANALYSIS: {technical_analysis}
    VALUE ANALYSIS: {value_analysis}
    NEWS ANALYSIS: {news_analysis}
    """

    # 4. 直接调用 LLM（不是 ReAct）
    llm = ChatOpenAI(model=model_name, temperature=0.5, max_tokens=5000)
    llm_message = await llm.ainvoke([system_prompt, user_prompt])
    final_report = llm_message.content

    # 5. 清理格式 + 保存到文件
    final_report = final_report.replace("```markdown", "").replace("```", "").strip()
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(final_report)

    current_data["final_report"] = final_report
    current_data["report_path"] = report_path
    return {"data": current_data, "messages": messages}
```

### 为什么 Summary Agent 不用 ReAct？

1. **不需要工具调用**: Summary 只需整合已有文本，不需要获取新数据
2. **确定性更强**: 直接 LLM 调用比 ReAct 循环更可预测
3. **成本更低**: 一次 LLM 调用 vs ReAct 的多次循环调用
4. **输出格式可控**: System Prompt 精确定义了报告结构

### truncate_report_at_baseline_time 辅助函数

`summary_agent.py` 第 22-88 行定义了一个正则截断函数，用于在"分析基准时间"行处截断报告（当前已注释掉不使用）。它展示了如何用正则处理 LLM 输出中的格式问题。

---

## 3.5 Agent 的错误处理策略

每个 Agent 都采用 **双层 try/except** 结构：

```python
async def fundamental_agent(state):
    try:
        # 外层: 环境变量验证、LLM 创建
        try:
            # 内层: MCP 工具获取、ReAct Agent 执行
            mcp_tools = await get_mcp_tools()
            agent = create_react_agent(llm, mcp_tools)
            response = await agent.ainvoke(...)
        except Exception as e:
            # MCP 或 Agent 执行错误
            current_data["fundamental_analysis_error"] = f"Error in MCP: {e}"
            current_data["fundamental_analysis"] = f"分析过程中出现错误: {str(e)}"
    except Exception as e:
        # 全局错误（如环境变量缺失）
        current_data["fundamental_analysis_error"] = f"Error: {e}"
```

**关键设计**: 错误时仍返回有效的 AgentState。即使某个 Agent 失败，不会导致整个工作流崩溃。Summary Agent 会检查 `xxx_analysis_error` 字段，在报告中说明数据不完整。

---

## 3.6 结果提取逻辑

4 个分析 Agent 都用相同逻辑从 ReAct Agent 的响应中提取最终分析：

```python
final_output = "No analysis generated."

if "messages" in response and isinstance(response["messages"], list):
    messages = response["messages"]
    # 查找最后一条 AIMessage（通常是最终分析结果）
    ai_messages = [msg for msg in messages if isinstance(msg, AIMessage)]
    if ai_messages:
        final_output = ai_messages[-1].content
    else:
        # 备选: 拼接所有消息内容
        all_content = [str(msg.content) for msg in messages if hasattr(msg, 'content') and msg.content]
        if all_content:
            final_output = "\n".join(all_content)
```

**为什么取最后一条 AIMessage？** ReAct 循环中，Agent 会多次生成 AIMessage（中间推理 + 最终回答）。最后一条通常是完整的分析报告。

---

## 关键收获

| 内容 | 收获 |
|------|------|
| 统一骨架 | 4 个 Agent 共享 7 步执行模式，差异仅在 Prompt 和 temperature |
| ReAct 原理 | Thought→Action→Observation 循环，LLM 自动选择工具 |
| Prompt 约束 | "不要使用 crawl_news" 实现职责分离 |
| Summary 不同 | 直接 LLM 调用（非 ReAct），整合 4 路结果生成报告 |
| 错误隔离 | Agent 失败仍返回有效 State，不影响其他 Agent |

## 思考题

1. 如果某个 Agent 的 `recursion_limit` 设为 5，但分析需要 10 次工具调用，会发生什么？
2. 为什么 `fundamental_agent` 的 temperature 是 0.1，而其他 Agent 是 0.3？
3. ReAct Agent 的工具选择完全依赖 LLM 的推理。如果 LLM 选错了工具（比如基本面 Agent 去调用新闻工具），Prompt 中的"重要限制"能 100% 防止吗？有什么更可靠的方案？
4. Summary Agent 为什么用 `temperature=0.5` 而不是更低的值？
