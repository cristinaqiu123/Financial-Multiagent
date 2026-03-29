# Phase 2: 系统架构与工作流

> 学习目标：深入理解 LangGraph 工作流的构建、Fan-out/Fan-in 并行模式、AgentState 状态合并机制、端到端数据流

---

## 2.1 系统架构全局视图

```
用户输入: "帮我分析一下比亚迪"
         │
         ▼
┌─────────────────────────────────────────────────────────────┐
│  main.py — CLI 层                                           │
│  1. extract_stock_info() → NLP 正则提取公司名/代码          │
│  2. search_stock_code_by_name() → Baostock 查找代码         │
│  3. 交易所前缀: 6开头→sh., 0/3开头→sz.                      │
│  4. 初始化 AgentState → 传入工作流                           │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  LangGraph 工作流引擎                                        │
│                                                              │
│  start_node (pass-through)                                  │
│       │                                                      │
│       ├──→ fundamental_analyst ──┐                          │
│       ├──→ technical_analyst  ───┤  (4路并行 Fan-out)        │
│       ├──→ value_analyst     ───┤                            │
│       └──→ news_analyst      ───┘                            │
│                                  │                           │
│                                  ▼  (汇聚 Fan-in)            │
│                            summarizer                        │
│                                  │                           │
│                                  ▼                           │
│                                END                           │
└─────────────────────────┬───────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  每个 Agent 内部（以 fundamental_agent 为例）                │
│                                                              │
│  1. 从 state["data"] 取出股票代码/公司名                     │
│  2. get_mcp_tools() 获取工具列表                             │
│  3. create_react_agent(llm, tools) 创建 ReAct Agent          │
│  4. agent.ainvoke(messages) 执行分析                         │
│     ┌──────────────────────────────────┐                    │
│     │  ReAct 循环:                      │                    │
│     │  Thought → Action → Observation  │                    │
│     │  （自动决定调用哪些MCP工具）       │                    │
│     └──────────────────────────────────┘                    │
│  5. 结果写入 state["data"]["fundamental_analysis"]          │
└─────────────────────────┬───────────────────────────────────┘
                          │
                 MCP 协议 (JSON-RPC 2.0, stdio)
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  MCP Server (a-share-mcp-is-just-i-need)                    │
│                                                              │
│  FastMCP + BaostockDataSource                               │
│  接收工具调用 → 查询 Baostock API → 返回 Markdown 表格     │
└─────────────────────────────────────────────────────────────┘
```

---

## 2.2 Fan-out/Fan-in 并行模式

### 什么是 Fan-out/Fan-in？

- **Fan-out（扇出）**: 一个节点的输出同时发送到多个下游节点，实现并行执行
- **Fan-in（扇入）**: 多个节点的输出汇聚到一个节点，该节点等待所有前驱完成

### 代码实现

**文件**: `Financial-MCP-Agent/src/main.py` 第 117-149 行

```python
# 创建工作流图
workflow = StateGraph(AgentState)

# 添加节点
workflow.add_node("start_node", lambda state: state)  # pass-through 节点
workflow.add_node("fundamental_analyst", fundamental_agent)
workflow.add_node("technical_analyst", technical_agent)
workflow.add_node("value_analyst", value_agent)
workflow.add_node("news_analyst", news_agent)
workflow.add_node("summarizer", summary_agent)

# 设置入口
workflow.set_entry_point("start_node")

# Fan-out: start_node → 4个 Agent（LangGraph 检测到同一节点有多条出边，自动并行调度）
workflow.add_edge("start_node", "fundamental_analyst")
workflow.add_edge("start_node", "technical_analyst")
workflow.add_edge("start_node", "value_analyst")
workflow.add_edge("start_node", "news_analyst")

# Fan-in: 4个 Agent → summarizer（LangGraph 自动等待所有前驱完成）
workflow.add_edge("fundamental_analyst", "summarizer")
workflow.add_edge("technical_analyst", "summarizer")
workflow.add_edge("value_analyst", "summarizer")
workflow.add_edge("news_analyst", "summarizer")

# 结束
workflow.add_edge("summarizer", END)

# 编译为可执行的应用
app = workflow.compile()
```

### LangGraph 并行执行原理

1. `add_edge("start_node", "fundamental_analyst")` 等 4 条边定义了 start_node 的 4 个后继
2. LangGraph 运行时检测到同一节点有多条出边 → **并行调度**所有后继节点
3. 每个后继节点接收到 **相同的** State 副本
4. `summarizer` 有 4 个前驱节点 → LangGraph 维护**依赖计数器**，等待 4 个前驱全部完成
5. 4 个 Agent 返回的 State 通过 **Reducer 函数** 合并后，传递给 `summarizer`

### start_node 的作用

```python
workflow.add_node("start_node", lambda state: state)
```

`start_node` 是一个 pass-through 节点，不做任何处理。它的作用是提供一个**清晰的并行分支起点**。如果直接从 `set_entry_point` 并行到 4 个 Agent，代码可读性较差。

---

## 2.3 AgentState —— 并行状态合并的核心

### 代码解析

**文件**: `Financial-MCP-Agent/src/utils/state_definition.py`（15 行，极其精炼）

```python
from typing import TypedDict, Sequence, Dict, Any, Annotated
from langchain_core.messages import BaseMessage
import operator

def merge_dicts(d1: Dict[str, Any], d2: Dict[str, Any]) -> Dict[str, Any]:
    """合并两个字典，d2 的值覆盖 d1"""
    return {**d1, **d2}

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    data: Annotated[Dict[str, Any], merge_dicts]
    metadata: Annotated[Dict[str, Any], merge_dicts]
```

### 三个字段及其 Reducer

| 字段 | 类型 | Reducer 函数 | 合并行为 |
|------|------|-------------|----------|
| `messages` | `Sequence[BaseMessage]` | `operator.add` | 列表拼接 |
| `data` | `Dict[str, Any]` | `merge_dicts` | 字典合并（后覆盖前） |
| `metadata` | `Dict[str, Any]` | `merge_dicts` | 字典合并（后覆盖前） |

### 什么是 Reducer？

`Annotated[Type, reducer_func]` 告诉 LangGraph：当多个并行分支返回同一字段时，用 `reducer_func` 合并。

**并行合并过程示例**：

```
                     fundamental_agent 返回:
                     data = {"fundamental_analysis": "...分析结果..."}

start_node ──→      technical_agent 返回:
data = {            data = {"technical_analysis": "...分析结果..."}
  "query": "...",
  "stock_code":     value_agent 返回:
    "sh.002594"     data = {"value_analysis": "...分析结果..."}
}
                     news_agent 返回:
                     data = {"news_analysis": "...分析结果..."}


                     ↓ merge_dicts 合并 ↓

                     summarizer 接收到:
                     data = {
                       "query": "...",
                       "stock_code": "sh.002594",
                       "fundamental_analysis": "...分析结果...",
                       "technical_analysis": "...分析结果...",
                       "value_analysis": "...分析结果...",
                       "news_analysis": "...分析结果..."
                     }
```

### 为什么 merge_dicts 用 `{**d1, **d2}` 而不是 `d1.update(d2)`？

- `{**d1, **d2}` 创建**新字典**，不修改原字典（不可变语义）
- `d1.update(d2)` 会就地修改 d1（可变语义），可能导致并行分支之间的副作用
- LangGraph 的 Reducer 要求**纯函数**，不应有副作用

---

## 2.4 端到端数据流详解

### 阶段一：用户输入处理（main.py 第 166-529 行）

```
用户输入: "帮我看看比亚迪这只股票怎么样"
    │
    ▼
extract_stock_info(query)
    │ 尝试 21 种正则模式（从具体到通用）
    │ 模式 12 匹配: r'([^...]+)\s*(?:这只|这个|的)?\s*股票'
    │ 提取 company_name = "比亚迪"
    ▼
search_stock_code_by_name("比亚迪")
    │ 调用 Baostock bs.query_all_stock() 获取全部 A 股
    │ 模糊匹配 code_name.contains("比亚迪")
    │ 找到: code="sz.002594", code_name="比亚迪"
    ▼
交易所前缀处理
    │ stock_code = "002594" → 以 0 开头 → "sz.002594"
    ▼
初始化 AgentState
```

### 阶段二：AgentState 初始化（main.py 第 507-536 行）

```python
initial_data = {
    "query": "帮我看看比亚迪这只股票怎么样",
    "current_date": "2026-03-29",
    "current_date_cn": "2026年03月29日",
    "current_time": "14:30:00",
    "current_weekday_cn": "星期日",
    "current_time_info": "2026年03月29日 (2026-03-29) 星期日 14:30:00",
    "company_name": "比亚迪",
    "stock_code": "sz.002594"
}

initial_state = AgentState(
    messages=[],
    data=initial_data,
    metadata={}
)
```

### 阶段三：并行执行（LangGraph 运行时）

```
initial_state
      │
      ▼ start_node (pass-through)
      │
      ├──→ fundamental_agent(state) → data["fundamental_analysis"] = "..."
      ├──→ technical_agent(state)   → data["technical_analysis"] = "..."
      ├──→ value_agent(state)       → data["value_analysis"] = "..."
      └──→ news_agent(state)        → data["news_analysis"] = "..."
              │
              ▼ Reducer 合并
              │
              ▼ summarizer(state) → data["final_report"] = "...(Markdown报告)"
                                  → data["report_path"] = "reports/report_比亚迪_002594_20260329.md"
```

### 阶段四：工作流调用（main.py 第 559 行）

```python
final_state = await app.ainvoke(initial_state)
```

- `ainvoke` 是异步调用，会等待整个工作流执行完毕
- `final_state` 包含所有 Agent 的分析结果和最终报告
- 每个 Agent 的执行过程由 `ExecutionLogger` 记录到 `logs/` 目录

### 阶段五：报告输出

```python
if final_state and final_state.get("data") and "final_report" in final_state["data"]:
    # 报告已在 summary_agent 中保存到文件
    print(f"报告已保存到: {final_state['data']['report_path']}")
```

---

## 2.5 工作流编译与 recursion_limit

```python
app = workflow.compile()
```

- `compile()` 将图定义转换为可执行的应用
- 执行时可传入 `config={"recursion_limit": 50}` 限制 ReAct Agent 的最大循环次数
- 默认递归限制防止 Agent 陷入无限循环

**各 Agent 中的递归限制设置** (`fundamental_agent.py` 第 177 行):
```python
response = await agent.ainvoke(input_data, config={"recursion_limit": 50})
```

---

## 关键收获

| 内容 | 收获 |
|------|------|
| 并行模式 | Fan-out/Fan-in，LangGraph 通过多条出边自动并行 |
| 状态合并 | `Annotated[Type, reducer]`，`merge_dicts` 合并字典 |
| 不可变语义 | Reducer 用 `{**d1, **d2}` 创建新字典，避免副作用 |
| 数据流 | 用户输入→NLP→AgentState→并行Agent→Reducer合并→Summarizer→报告 |
| 依赖等待 | LangGraph 的 summarizer 自动等待 4 个前驱完成 |

## 思考题

1. 如果 `merge_dicts` 改成 `d1.update(d2); return d1`，在并行场景下会出什么问题？
2. 如果某个 Agent（比如 news_agent）执行时间特别长，其他 3 个 Agent 已经完成，`summarizer` 会怎样？
3. `messages` 字段使用 `operator.add` 合并，4 个 Agent 同时追加消息，最终顺序是确定的吗？
4. 如果你想添加第 5 个分析 Agent（如"行业对比Agent"），需要修改 `main.py` 的哪些行？
