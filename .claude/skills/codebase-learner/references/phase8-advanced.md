# Phase 8: 高级主题与动手练习

> 学习目标：掌握系统扩展方法，通过实际练习巩固所学知识

---

## 8.1 添加新的分析 Agent

### 场景：添加"行业对比 Agent"

**步骤一：创建 Agent 文件**

新建 `Financial-MCP-Agent/src/agents/industry_agent.py`:

```python
"""行业对比分析 Agent"""
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage
from src.utils.state_definition import AgentState
from src.tools.mcp_client import get_mcp_tools
from src.utils.execution_logger import get_execution_logger

async def industry_agent(state: AgentState) -> AgentState:
    # 遵循统一的 7 步骨架
    current_data = state.get("data", {})
    current_messages = state.get("messages", [])
    current_metadata = state.get("metadata", {})

    # ... LLM 创建、MCP 工具获取、ReAct Agent 创建 ...

    agent_input = f"""请对{company_name}进行行业对比分析...
    1. 获取同行业公司列表
    2. 对比关键财务指标
    3. 评估行业地位
    """

    # ... 执行并提取结果 ...

    current_data["industry_analysis"] = final_output
    return {"data": current_data, "messages": updated_messages, "metadata": current_metadata}
```

**步骤二：修改 main.py 工作流**

```python
# 导入新 Agent
from src.agents.industry_agent import industry_agent

# 添加节点
workflow.add_node("industry_analyst", industry_agent)

# 添加并行边 (Fan-out)
workflow.add_edge("start_node", "industry_analyst")

# 添加汇聚边 (Fan-in)
workflow.add_edge("industry_analyst", "summarizer")
```

**步骤三：更新 Summary Agent Prompt**

在 `summary_agent.py` 中添加:
```python
industry_analysis = current_data.get("industry_analysis", "Not available")

# 在 system_prompt 中添加
# 5. 行业对比分析 - 关注同行业公司对比和行业地位

# 在 user_prompt 中添加
# INDUSTRY ANALYSIS: {industry_analysis}
```

### 总结：添加一个新 Agent 需要改 3 个文件

| 文件 | 修改内容 |
|------|----------|
| 新建 `agents/industry_agent.py` | 实现 Agent 逻辑 |
| `main.py` | 添加节点 + 边 |
| `summary_agent.py` | 读取新 Agent 的结果 |

---

## 8.2 添加新的 MCP 工具

### 场景：添加"股票对比"工具

**步骤一：在 Server 端创建工具模块**

新建 `a-share-mcp-is-just-i-need/src/tools/comparison.py`:

```python
from mcp.server.fastmcp import FastMCP
from src.data_source_interface import FinancialDataSource
from src.tools.base import safe_data_source_call

def register_comparison_tools(app: FastMCP, active_data_source: FinancialDataSource):

    @app.tool()
    def compare_stocks(
        codes: str,
        metric: str = "pe",
        period: str = "2024Q3"
    ) -> str:
        """对比多只股票的指定指标。
        
        Args:
            codes: 逗号分隔的股票代码列表，如 "sz.002594,sh.600519"
            metric: 对比指标（pe/pb/roe/growth）
            period: 对比周期
        
        Returns:
            Markdown格式的对比表格
        """
        code_list = [c.strip() for c in codes.split(",")]
        results = []
        for code in code_list:
            # 获取各股票的指标数据
            data = active_data_source.get_profit_data(code, year, quarter)
            results.append(...)

        # 格式化为对比表格
        return format_comparison_table(results)
```

**步骤二：在 mcp_server.py 注册**

```python
from src.tools.comparison import register_comparison_tools

register_comparison_tools(app, active_data_source)
```

**步骤三：无需修改 Client 端**

由于 MCP 的发现式集成，`get_mcp_tools()` 下次启动时会自动获取新工具。Agent 的 ReAct 循环会根据工具描述自动决定是否使用。

---

## 8.3 切换数据源

### 场景：从 Baostock 切换到 Akshare

**步骤一：实现新的数据源**

```python
# a-share-mcp-is-just-i-need/src/akshare_data_source.py
import akshare as ak
from .data_source_interface import FinancialDataSource

class AkshareDataSource(FinancialDataSource):

    def get_historical_k_data(self, code, start_date, end_date, **kwargs):
        # Akshare 的代码格式不同，需要转换
        ak_code = code.replace("sh.", "").replace("sz.", "")
        df = ak.stock_zh_a_hist(symbol=ak_code, start_date=start_date, end_date=end_date)
        # 列名映射到标准格式
        df = df.rename(columns={"日期": "date", "开盘": "open", ...})
        return df

    def get_stock_basic_info(self, code):
        # ...
        pass

    # 实现所有抽象方法...
```

**步骤二：替换注入（仅改一行）**

```python
# mcp_server.py
# 原来: active_data_source = BaostockDataSource()
active_data_source = AkshareDataSource()
```

**Client 端完全不需要修改！**

---

## 8.4 动手练习

### 练习 1：追踪一次完整执行

**目标**: 理解数据流的每一步

1. 阅读 `main.py` 的执行入口，追踪一个查询的完整生命周期
2. 查看 `logs/` 目录下最近一次执行的日志结构
3. 阅读 `EXECUTION_SUMMARY.md` 理解执行统计
4. 打开 `agents/fundamental_agent_execution.json` 查看单个 Agent 的输入输出

### 练习 2：添加新的正则模式

**目标**: 理解 NLP 模式匹配设计

在 `extract_stock_info` 中添加新模式：
- 支持"XX怎么样"句式（如"宁德时代怎么样"）
- 考虑优先级：应该放在哪个位置？
- 测试：用多种句式验证

```python
# 提示：新模式可以放在模式 12 附近
pattern_new = r'([^0-9（）()\s]+)\s*怎么样'
```

### 练习 3：实现 MCP 工具缓存刷新

**目标**: 解决工具缓存问题

当前 `get_mcp_tools()` 一旦缓存就永不刷新。实现一个刷新机制：

```python
async def refresh_mcp_tools():
    """强制刷新 MCP 工具缓存"""
    global _mcp_tools, _mcp_client_instance
    with _tools_lock:
        _mcp_tools = None
        if _mcp_client_instance:
            # 关闭旧客户端
            _mcp_client_instance = None
    # 重新获取
    return await get_mcp_tools()
```

### 练习 4：为 AgentState 添加新字段

**目标**: 理解状态设计和 Reducer

在 `state_definition.py` 中添加 `errors` 字段，收集所有 Agent 的错误信息:

```python
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    data: Annotated[Dict[str, Any], merge_dicts]
    metadata: Annotated[Dict[str, Any], merge_dicts]
    errors: Annotated[List[str], operator.add]  # 新增：错误列表
```

然后修改各 Agent，在异常时将错误信息追加到 `errors` 列表。

---

## 8.5 性能优化方向

### 当前瓶颈

| 瓶颈 | 原因 | 优化方向 |
|------|------|----------|
| Agent 执行慢 | 每个 Agent 多次 LLM 调用（ReAct 循环） | 限制 recursion_limit |
| MCP 工具启动慢 | 每次启动 fork Server 进程 | 持久化 Server 进程 |
| Baostock 查询慢 | 每次查询都 login/logout | 连接池 / 缓存 |
| LLM API 不稳定 | 网络波动、API 限流 | backoff 重试 + 降级策略 |

### 可优化的代码

1. **MCP Client 持久化**: 修改 `mcp_config.py`，使用长连接而非每次 fork
2. **数据缓存**: 在 `BaostockDataSource` 中添加 `@lru_cache` 缓存热门股票数据
3. **并行度控制**: 如果 Agent 数量增多，考虑使用信号量限制并发数
4. **流式输出**: Summary Agent 支持 streaming，用户可以看到报告逐步生成

---

## 关键收获

| 内容 | 收获 |
|------|------|
| 扩展 Agent | 新建文件 + main.py 加节点/边 + Summary 读结果 |
| 扩展工具 | Server 端加模块 + mcp_server.py 注册，Client 自动发现 |
| 换数据源 | 实现接口 + mcp_server.py 改一行注入 |
| 性能瓶颈 | LLM 调用次数 > MCP 启动 > 数据查询 |

## 进阶学习方向

1. **LangGraph 高级特性**: 条件边、人机交互节点、检查点持久化
2. **MCP 高级特性**: Resources、Prompts（不只是 Tools）
3. **评估系统**: 如何评估 Agent 分析质量？
4. **部署**: 从 CLI 到 Web API / Streamlit Dashboard
