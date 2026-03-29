# Phase 4: MCP 协议与工具层

> 学习目标：理解 MCP 协议架构、FastMCP Server 的工具注册模式、MultiServerMCPClient 的单例缓存机制、工具如何从数据源获取数据并格式化返回

---

## 4.1 MCP 协议概述

### 什么是 MCP？

**Model Context Protocol (MCP)** 是一种标准化的 AI 工具调用协议：
- 通信格式: JSON-RPC 2.0
- 传输方式: stdio（标准输入/输出管道）
- 架构: Client-Server 模式

### 在本项目中的角色

```
┌──────────────────────────┐     JSON-RPC 2.0      ┌──────────────────────────┐
│  Agent 进程 (Client)      │ ←─── stdio ──────→    │  MCP Server 进程          │
│                          │                        │                          │
│  fundamental_agent       │   tool.call()          │  FastMCP                 │
│  technical_agent         │ ──────────────→         │    ├── get_historical_k  │
│  value_agent             │                        │    ├── get_profit_data   │
│  news_agent              │   返回 Markdown        │    ├── crawl_news        │
│                          │ ←──────────────         │    └── ...               │
│  MultiServerMCPClient    │                        │  BaostockDataSource      │
└──────────────────────────┘                        └──────────────────────────┘
```

### 为什么用 MCP 而不是直接函数调用？

| 方面 | 直接调用 | MCP |
|------|---------|-----|
| 耦合度 | Agent 直接依赖 Baostock API | Agent 只知道工具名和参数 |
| 进程隔离 | 同进程，崩溃影响全局 | 独立进程，Server 崩溃不影响 Client |
| 替换成本 | 换数据源需改每个 Agent | 换数据源只改 Server，Client 零改动 |
| 标准化 | 自定义接口 | 行业标准协议，可被任何 MCP Client 调用 |

---

## 4.2 MCP Server 实现

### 入口文件解析

**文件**: `a-share-mcp-is-just-i-need/mcp_server.py`（67 行）

```python
from mcp.server.fastmcp import FastMCP
from src.data_source_interface import FinancialDataSource
from src.baostock_data_source import BaostockDataSource

# 依赖注入：创建数据源实例
active_data_source: FinancialDataSource = BaostockDataSource()

# 创建 FastMCP 应用实例
app = FastMCP(...)

# 按模块注册工具（8 个模块）
register_stock_market_tools(app, active_data_source)
register_financial_report_tools(app, active_data_source)
register_index_tools(app, active_data_source)
register_market_overview_tools(app, active_data_source)
register_macroeconomic_tools(app, active_data_source)
register_date_utils_tools(app, active_data_source)
register_analysis_tools(app, active_data_source)
register_news_crawler_tools(app, active_data_source)

# 启动 Server（stdio 传输）
if __name__ == "__main__":
    app.run(transport='stdio')
```

### 依赖注入模式

```python
active_data_source: FinancialDataSource = BaostockDataSource()
```

- `FinancialDataSource` 是抽象接口（ABC）
- `BaostockDataSource` 是具体实现
- 所有工具模块通过 `register_*_tools(app, active_data_source)` 接收数据源
- **替换数据源只需改这一行**（如 `AkshareDataSource()`）

### 模块化工具注册

每个工具模块（如 `stock_market.py`）暴露一个注册函数：

```python
def register_stock_market_tools(app: FastMCP, active_data_source: FinancialDataSource):
    """向 MCP 应用注册股票市场数据工具"""

    @app.tool()
    def get_historical_k_data(
        code: str,
        start_date: str,
        end_date: str,
        frequency: str = "d",
        adjust_flag: str = "3",
        fields: Optional[List[str]] = None,
    ) -> str:
        """获取指定股票的历史K线数据..."""
        # 通过闭包访问 active_data_source
        df = active_data_source.get_historical_k_data(
            code=code, start_date=start_date, end_date=end_date,
            frequency=frequency, adjust_flag=adjust_flag, fields=fields
        )
        return format_df_to_markdown(df)
```

**设计要点**:
- `@app.tool()` 装饰器自动注册函数为 MCP 工具
- 函数的 **docstring** 自动成为工具描述（LLM 据此决定是否调用）
- 函数的 **参数类型注解** 自动成为工具的 input schema
- 通过**闭包**访问外部的 `active_data_source`，不需要全局变量
- 返回值是 **Markdown 格式字符串**（LLM 友好）

### 8 个工具模块清单

| 模块 | 文件 | 工具示例 |
|------|------|----------|
| 股票市场 | `stock_market.py` | `get_historical_k_data`, `get_stock_basic_info` |
| 财务报表 | `financial_reports.py` | `get_profit_data`, `get_balance_data`, `get_cash_flow_data` |
| 指数 | `indices.py` | `get_sz50_stocks`, `get_hs300_stocks` |
| 市场概览 | `market_overview.py` | `get_all_stock`, `get_trade_dates` |
| 宏观经济 | `macroeconomic.py` | `get_deposit_rate`, `get_money_supply` |
| 日期工具 | `date_utils.py` | `get_latest_trading_date`, `get_market_analysis_timeframe` |
| 分析 | `analysis.py` | 趋势分析、对比工具 |
| 新闻爬虫 | `news_crawler.py` | `crawl_news` |

---

## 4.3 MCP Client 集成

### 配置文件

**文件**: `Financial-MCP-Agent/src/tools/mcp_config.py`（11 行）

```python
SERVER_CONFIGS = {
    "a_share_mcp_v2": {
        "command": "python",
        "args": ["/Users/yannie/Downloads/Finance/a-share-mcp-is-just-i-need/mcp_server.py"],
        "transport": "stdio"
    }
}
```

- `command` + `args`: 指定如何启动 MCP Server 子进程
- `transport: "stdio"`: 通过标准输入/输出通信
- Client 启动时自动 fork Server 进程

### MultiServerMCPClient 单例实现

**文件**: `Financial-MCP-Agent/src/tools/mcp_client.py`

```python
_mcp_client_instance = None  # 单例
_mcp_tools = None            # 工具缓存
_tools_lock = threading.Lock()  # 线程锁
_initialization_in_progress = False  # 初始化标记

async def get_mcp_tools():
    global _mcp_client_instance, _mcp_tools, _initialization_in_progress

    with _tools_lock:
        # 已缓存 → 直接返回
        if _mcp_tools is not None:
            return _mcp_tools

        # 正在初始化 → 等待（最多 30 秒）
        if _initialization_in_progress:
            # ... 等待逻辑 ...
            pass

        _initialization_in_progress = True

    # 创建客户端并获取工具
    _mcp_client_instance = MultiServerMCPClient(SERVER_CONFIGS)
    loaded_tools = await _mcp_client_instance.get_tools()

    with _tools_lock:
        _mcp_tools = loaded_tools
        _initialization_in_progress = False

    return _mcp_tools
```

### 为什么需要单例 + 线程锁？

4 个 Agent **并行执行**，几乎同时调用 `get_mcp_tools()`。如果不加锁：
1. 可能同时创建 4 个 `MultiServerMCPClient` 实例
2. 每个实例会 fork 一个 MCP Server 子进程
3. 4 个 Server 进程争夺同一个 Baostock 连接 → 冲突

单例 + 锁确保只创建一个 Client，只 fork 一个 Server 进程。

### 工具发现机制

```python
loaded_tools = await _mcp_client_instance.get_tools()
```

- Client 通过 MCP 协议向 Server 发送 `tools/list` 请求
- Server 返回所有注册的工具列表（名称、描述、参数 schema）
- Client 将它们转换为 LangChain 兼容的 Tool 对象
- Agent 的 ReAct 循环可以直接使用这些 Tool

**这是发现式（discovery-based）集成**: Client 不需要硬编码任何工具名，Server 增删工具后 Client 自动感知。

---

## 4.4 安全调用封装

### base.py 的辅助函数

**文件**: `a-share-mcp-is-just-i-need/src/tools/base.py`

```python
def safe_data_source_call(tool_name, data_source_method, data_type_name, **kwargs) -> str:
    """统一的安全数据源调用函数"""
    try:
        df = data_source_method(**kwargs)
        return format_df_to_markdown(df)
    except NoDataFoundError as e:
        return f"Error: {e}"
    except LoginError as e:
        return f"Error: Could not connect to data source. {e}"
    except DataSourceError as e:
        return f"Error: An error occurred while fetching data. {e}"
    except ValueError as e:
        return f"Error: Invalid input parameter. {e}"
    except Exception as e:
        return f"Error: An unexpected error occurred: {e}"
```

### 异常层次

```
Exception
  └── DataSourceError         ← 所有数据源错误的基类
        ├── LoginError        ← 登录失败（Baostock 连接问题）
        └── NoDataFoundError  ← 查无数据（股票代码错误、日期范围无效等）
```

### 三种辅助函数

| 函数 | 用途 | 参数 |
|------|------|------|
| `call_financial_data_tool` | 财务报表数据 | code, year, quarter |
| `call_macro_data_tool` | 宏观经济数据 | start_date, end_date |
| `call_index_constituent_tool` | 指数成分股 | date |

它们都内部调用 `safe_data_source_call`，只是参数签名不同。

### 数据格式化

所有工具返回 **Markdown 表格字符串**（而非 DataFrame 或 JSON），因为 LLM 对 Markdown 表格的理解最好：

```python
from src.formatting.markdown_formatter import format_df_to_markdown

# DataFrame → Markdown 表格
# | date | open | high | low | close | volume |
# |------|------|------|-----|-------|--------|
# | 2024-01-02 | 15.50 | 16.00 | 15.30 | 15.80 | 1234567 |
```

---

## 4.5 完整的工具调用链路

以 `fundamental_agent` 调用 `get_profit_data` 为例：

```
1. fundamental_agent 的 ReAct 循环
   ├── LLM Thought: "我需要获取盈利能力数据"
   ├── LLM Action: get_profit_data(code="sz.002594", year="2024", quarter=3)
   │
2. LangChain Tool 抽象层
   ├── 将函数调用转为 JSON-RPC 请求
   ├── 通过 MultiServerMCPClient 发送到 Server
   │
3. MCP 协议层 (JSON-RPC 2.0 over stdio)
   ├── Client → Server: {"method": "tools/call", "params": {...}}
   │
4. MCP Server (FastMCP)
   ├── 路由到 stock_market 模块的 get_profit_data 函数
   │
5. 工具函数
   ├── call_financial_data_tool(...)
   │   ├── safe_data_source_call(...)
   │   │   ├── active_data_source.get_profit_data(code, year, quarter)
   │   │   │
6. BaostockDataSource
   │   │   ├── fetch_financial_data(bs.query_profit_data, ...)
   │   │   ├── baostock_login_context (login → 查询 → logout)
   │   │   ├── 返回 pd.DataFrame
   │   │   │
7. 格式化
   │   │   └── format_df_to_markdown(df)
   │   │       └── 返回 Markdown 表格字符串
   │
8. JSON-RPC 响应
   ├── Server → Client: {"result": "| date | ... |\n|------|...|\n|..."}
   │
9. ReAct Observation
   └── fundamental_agent 的 LLM 接收到 Markdown 表格
       └── 继续推理下一步...
```

---

## 关键收获

| 内容 | 收获 |
|------|------|
| MCP 协议 | JSON-RPC 2.0 + stdio，标准化 AI 工具调用 |
| Server 设计 | FastMCP + `@app.tool()` 注册，依赖注入数据源 |
| Client 设计 | 单例 + 线程锁 + 缓存，防止并行 Agent 重复初始化 |
| 工具发现 | Client 自动从 Server 获取工具列表，无需硬编码 |
| 安全封装 | 统一异常处理 + Markdown 格式化返回 |

## 思考题

1. `mcp_config.py` 中使用了硬编码的绝对路径。如果要在其他机器上运行，怎么改进？
2. `get_mcp_tools()` 的缓存机制有一个问题：如果 Server 端新增了工具，Client 重启前不会感知。如何解决？
3. 为什么工具返回 Markdown 字符串而不是 JSON？如果 Agent 需要对返回数据做数值计算（比如算均值），Markdown 会带来什么问题？
4. `safe_data_source_call` 捕获所有异常并返回 "Error: ..." 字符串。这意味着工具永远不会抛异常，而是返回错误文本。这个设计的优缺点是什么？
