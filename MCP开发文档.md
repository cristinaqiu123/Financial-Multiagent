# MCP (Model Context Protocol) 开发文档

## 目录

1. [MCP概述](#1-mcp概述)
2. [MCP架构原理](#2-mcp架构原理)
3. [环境准备](#3-环境准备)
4. [MCP Server开发](#4-mcp-server开发)
5. [MCP Client开发](#5-mcp-client开发)
6. [工具开发指南](#6-工具开发指南)
7. [数据源实现](#7-数据源实现)
8. [最佳实践](#8-最佳实践)
9. [常见问题](#9-常见问题)

---

## 1. MCP概述

### 1.1 什么是MCP？

MCP (Model Context Protocol) 是一个**标准化的工具调用协议**，让大语言模型（LLM）能够安全、高效地调用外部工具和数据源。

### 1.2 MCP的核心价值

| 特性 | 说明 |
|------|------|
| **标准化** | 统一的工具接口规范，不同LLM可以使用相同的工具 |
| **安全性** | 工具运行在独立进程中，通过标准输入输出通信 |
| **可扩展** | 易于添加新工具，无需修改LLM代码 |
| **解耦** | 工具开发和LLM应用开发完全分离 |

### 1.3 MCP vs 传统函数调用

```
传统方式：
┌─────────────┐
│   LLM应用   │
│             │
│  直接调用   │
│  工具函数   │
└─────────────┘

MCP方式：
┌─────────────┐         ┌─────────────┐         ┌─────────────┐
│   LLM应用   │ ◄─────► │  MCP Client │ ◄─────► │  MCP Server │
│             │  JSON   │             │  stdio  │             │
│   (Agent)   │         │  (适配器)   │         │  (工具提供者)│
└─────────────┘         └─────────────┘         └─────────────┘
```

---

## 2. MCP架构原理

### 2.1 整体架构

```
┌──────────────────────────────────────────────────────────────┐
│                      LLM Application                          │
│                    (LangChain Agent)                          │
└────────────────────────┬─────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│                      MCP Client                               │
│                                                               │
│  • 管理与Server的连接                                         │
│  • 发送工具调用请求                                           │
│  • 接收工具返回结果                                           │
│  • 将结果转换为LangChain工具格式                              │
└────────────────────────┬─────────────────────────────────────┘
                         │
                         │ stdio (标准输入输出)
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│                      MCP Server                               │
│                                                               │
│  • 注册工具列表                                               │
│  • 接收工具调用请求                                           │
│  • 执行工具逻辑                                               │
│  • 返回执行结果                                               │
└────────────────────────┬─────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│                      Data Source                              │
│                   (Baostock / API / Database)                 │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 通信协议

MCP使用**JSON-RPC 2.0**格式进行通信：

```json
// 请求示例
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "get_stock_data",
    "arguments": {
      "code": "sh.600000",
      "start_date": "2024-01-01"
    }
  }
}

// 响应示例
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "| date | open | close | volume |\n|------|------|-------|--------|\n..."
      }
    ]
  }
}
```

### 2.3 传输方式

MCP支持多种传输方式：

| 传输方式 | 适用场景 | 特点 |
|----------|----------|------|
| **stdio** | 本地开发、Claude Desktop | 最简单，进程间通信 |
| **HTTP** | 远程服务、分布式部署 | 支持网络访问 |
| **WebSocket** | 实时通信 | 双向通信 |

---

## 3. 环境准备

### 3.1 安装依赖

```bash
# 安装MCP SDK
pip install mcp

# 安装FastMCP（简化开发）
pip install fastmcp

# 安装LangChain MCP适配器
pip install langchain-mcp-adapters
```

### 3.2 项目结构

```
mcp-project/
├── mcp_server.py           # MCP服务器入口
├── src/
│   ├── data_source_interface.py  # 数据源接口
│   ├── baostock_data_source.py   # 数据源实现
│   ├── tools/                    # 工具模块
│   │   ├── __init__.py
│   │   ├── stock_market.py       # 股票行情工具
│   │   ├── financial_reports.py  # 财务报表工具
│   │   └── base.py               # 基础工具函数
│   ├── formatting/               # 格式化模块
│   │   └── markdown_formatter.py
│   └── utils.py                  # 工具函数
├── requirements.txt
└── README.md
```

---

## 4. MCP Server开发

### 4.1 创建MCP Server

使用FastMCP快速创建服务器：

```python
# mcp_server.py

from mcp.server.fastmcp import FastMCP

# 创建MCP应用
app = FastMCP(
    server_name="financial_data_provider",
    description="提供中国A股市场数据分析工具"
)

# 注册工具
@app.tool()
def get_stock_price(code: str) -> str:
    """
    获取股票价格
    
    Args:
        code: 股票代码（如'sh.600000'）
    
    Returns:
        股票价格信息
    """
    # 获取数据的逻辑
    price = fetch_price(code)
    return f"股票 {code} 当前价格: {price}"

# 启动服务器
if __name__ == "__main__":
    app.run(transport='stdio')
```

### 4.2 完整的MCP Server示例

```python
# mcp_server.py

import logging
from datetime import datetime
from mcp.server.fastmcp import FastMCP

# 导入数据源
from src.data_source_interface import FinancialDataSource
from src.baostock_data_source import BaostockDataSource
from src.utils import setup_logging

# 导入工具注册函数
from src.tools.stock_market import register_stock_market_tools
from src.tools.financial_reports import register_financial_report_tools
from src.tools.news_crawler import register_news_crawler_tools

# 设置日志
setup_logging(level=logging.INFO)
logger = logging.getLogger(__name__)

# 实例化数据源（依赖注入）
active_data_source: FinancialDataSource = BaostockDataSource()

# 获取当前日期
current_date = datetime.now().strftime("%Y-%m-%d")

# 创建FastMCP应用
app = FastMCP(
    server_name="a_share_data_provider",
    description=f"""
    今天是{current_date}。提供中国A股市场数据分析工具。
    
    功能包括：
    - 股票行情数据获取
    - 财务报表分析
    - 新闻爬取
    - 技术指标计算
    """
)

# 注册各模块工具
register_stock_market_tools(app, active_data_source)
register_financial_report_tools(app, active_data_source)
register_news_crawler_tools(app, active_data_source)

# 启动服务器
if __name__ == "__main__":
    logger.info(f"Starting MCP Server... Today is {current_date}")
    app.run(transport='stdio')
```

### 4.3 工具注册模式

采用模块化的工具注册方式：

```python
# src/tools/stock_market.py

from mcp.server.fastmcp import FastMCP
from src.data_source_interface import FinancialDataSource

def register_stock_market_tools(app: FastMCP, data_source: FinancialDataSource):
    """
    注册股票市场相关工具
    
    Args:
        app: FastMCP应用实例
        data_source: 数据源实例
    """
    
    @app.tool()
    def get_historical_k_data(
        code: str,
        start_date: str,
        end_date: str,
        frequency: str = "d"
    ) -> str:
        """
        获取股票历史K线数据
        
        Args:
            code: 股票代码（如'sh.600000'）
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）
            frequency: 数据频率（d=日线, w=周线, m=月线）
        
        Returns:
            Markdown格式的K线数据表
        """
        df = data_source.get_historical_k_data(
            code=code,
            start_date=start_date,
            end_date=end_date,
            frequency=frequency
        )
        return format_to_markdown(df)
    
    @app.tool()
    def get_stock_basic_info(code: str) -> str:
        """
        获取股票基本信息
        
        Args:
            code: 股票代码
        
        Returns:
            股票基本信息
        """
        df = data_source.get_stock_basic_info(code=code)
        return format_to_markdown(df)
```

---

## 5. MCP Client开发

### 5.1 配置MCP Client

```python
# src/tools/mcp_config.py

SERVER_CONFIGS = {
    "a_share_mcp_v2": {
        "command": "python",
        "args": ["/path/to/mcp_server.py"],
        "transport": "stdio"
    }
}
```

### 5.2 创建MCP Client

```python
# src/tools/mcp_client.py

from langchain_mcp_adapters.client import MultiServerMCPClient
from src.tools.mcp_config import SERVER_CONFIGS

_mcp_client_instance = None
_mcp_tools = None

async def get_mcp_tools():
    """
    获取MCP工具列表
    
    Returns:
        LangChain兼容的工具列表
    """
    global _mcp_client_instance, _mcp_tools
    
    # 使用缓存
    if _mcp_tools is not None:
        return _mcp_tools
    
    # 初始化客户端
    _mcp_client_instance = MultiServerMCPClient(SERVER_CONFIGS)
    
    # 获取工具
    _mcp_tools = await _mcp_client_instance.get_tools()
    
    return _mcp_tools
```

### 5.3 在Agent中使用MCP工具

```python
# src/agents/fundamental_agent.py

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from src.tools.mcp_client import get_mcp_tools

async def fundamental_agent(state: AgentState) -> AgentState:
    """基本面分析Agent"""
    
    # 1. 获取MCP工具
    tools = await get_mcp_tools()
    
    # 2. 创建LLM
    llm = ChatOpenAI(model="gpt-4", temperature=0.1)
    
    # 3. 创建ReAct Agent
    agent = create_react_agent(llm, tools)
    
    # 4. 执行分析
    result = await agent.ainvoke({
        "messages": [("user", "分析平安银行的财务状况")]
    })
    
    return {"data": {"fundamental_analysis": result}}
```

---

## 6. 工具开发指南

### 6.1 工具开发规范

#### 工具命名规范

```python
# 好的命名
@app.tool()
def get_stock_price(code: str) -> str:
    """获取股票价格"""
    pass

@app.tool()
def calculate_moving_average(prices: list, window: int) -> list:
    """计算移动平均线"""
    pass

# 不好的命名
@app.tool()
def stock(code):  # 不够明确
    pass

@app.tool()
def do_something(data):  # 不清楚功能
    pass
```

#### 文档字符串规范

```python
@app.tool()
def get_historical_k_data(
    code: str,
    start_date: str,
    end_date: str,
    frequency: str = "d",
    adjust_flag: str = "3"
) -> str:
    """
    获取中国A股股票的历史K线（OHLCV）数据
    
    Args:
        code: Baostock格式的股票代码（例如：'sh.600000', 'sz.000001'）
        start_date: 开始日期，格式为'YYYY-MM-DD'
        end_date: 结束日期，格式为'YYYY-MM-DD'
        frequency: 数据频率。有效选项：
                   'd': 日线
                   'w': 周线
                   'm': 月线
                   '5': 5分钟
                   默认为'd'
        adjust_flag: 复权标志。有效选项：
                     '1': 前复权
                     '2': 后复权
                     '3': 不复权
                     默认为'3'
    
    Returns:
        Markdown格式的K线数据表，包含日期、开盘价、最高价、
        最低价、收盘价、成交量等字段
    
    Raises:
        ValueError: 如果参数格式不正确
        NoDataFoundError: 如果没有找到数据
    
    Example:
        >>> get_historical_k_data("sh.600000", "2024-01-01", "2024-12-31")
        "| date | open | high | low | close | volume |\\n|------|------|------|-----|-------|--------|\\n..."
    """
    pass
```

### 6.2 错误处理

#### 统一错误处理函数

```python
# src/tools/base.py

from src.data_source_interface import NoDataFoundError, LoginError, DataSourceError

def safe_data_fetch(
    func_name: str,
    data_source_func: Callable,
    *args,
    **kwargs
) -> str:
    """
    安全的数据获取函数，统一处理所有异常
    
    Args:
        func_name: 函数名称（用于日志）
        data_source_func: 数据源函数
        *args: 位置参数
        **kwargs: 关键字参数
    
    Returns:
        Markdown格式的结果或错误消息
    """
    try:
        df = data_source_func(*args, **kwargs)
        return format_to_markdown(df)
        
    except NoDataFoundError as e:
        logger.warning(f"NoDataFoundError for {func_name}: {e}")
        return f"Error: {e}"
        
    except LoginError as e:
        logger.error(f"LoginError for {func_name}: {e}")
        return f"Error: Could not connect to data source. {e}"
        
    except DataSourceError as e:
        logger.error(f"DataSourceError for {func_name}: {e}")
        return f"Error: An error occurred while fetching data. {e}"
        
    except ValueError as e:
        logger.warning(f"ValueError for {func_name}: {e}")
        return f"Error: Invalid input parameter. {e}"
        
    except Exception as e:
        logger.exception(f"Unexpected Exception for {func_name}: {e}")
        return f"Error: An unexpected error occurred: {e}"
```

#### 使用示例

```python
@app.tool()
def get_stock_data(code: str, start_date: str) -> str:
    """获取股票数据"""
    return safe_data_fetch(
        "get_stock_data",
        data_source.get_stock_data,
        code=code,
        start_date=start_date
    )
```

### 6.3 参数验证

```python
@app.tool()
def get_historical_k_data(
    code: str,
    start_date: str,
    end_date: str,
    frequency: str = "d"
) -> str:
    """获取历史K线数据"""
    
    # 验证股票代码格式
    if not code.startswith(('sh.', 'sz.')):
        return "Error: 股票代码格式错误，应为'sh.XXXXXX'或'sz.XXXXXX'"
    
    # 验证日期格式
    try:
        datetime.strptime(start_date, "%Y-%m-%d")
        datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        return "Error: 日期格式错误，应为'YYYY-MM-DD'"
    
    # 验证频率参数
    valid_freqs = ['d', 'w', 'm', '5', '15', '30', '60']
    if frequency not in valid_freqs:
        return f"Error: 无效的频率参数，有效选项: {valid_freqs}"
    
    # 获取数据
    return safe_data_fetch(...)
```

### 6.4 数据格式化

#### Markdown格式化

```python
# src/formatting/markdown_formatter.py

import pandas as pd

MAX_MARKDOWN_ROWS = 250

def format_df_to_markdown(df: pd.DataFrame, max_rows: int = None) -> str:
    """
    将DataFrame格式化为Markdown表格
    
    Args:
        df: 数据框
        max_rows: 最大行数
    
    Returns:
        Markdown格式的表格字符串
    """
    if df.empty:
        return "(No data available)"
    
    if max_rows is None:
        max_rows = MAX_MARKDOWN_ROWS
    
    original_rows = df.shape[0]
    
    # 截断数据
    if original_rows > max_rows:
        df_display = df.head(max_rows)
        note = f"Note: Data truncated to {max_rows} rows (from {original_rows})"
    else:
        df_display = df
        note = None
    
    # 转换为Markdown
    markdown_table = df_display.to_markdown(index=False)
    
    if note:
        return f"{note}\n\n{markdown_table}"
    return markdown_table
```

---

## 7. 数据源实现

### 7.1 定义数据源接口

```python
# src/data_source_interface.py

from abc import ABC, abstractmethod
import pandas as pd
from typing import Optional, List

class DataSourceError(Exception):
    """数据源基础异常"""
    pass

class LoginError(DataSourceError):
    """登录失败异常"""
    pass

class NoDataFoundError(DataSourceError):
    """数据未找到异常"""
    pass

class FinancialDataSource(ABC):
    """
    金融数据源抽象基类
    定义所有数据源必须实现的接口
    """
    
    @abstractmethod
    def get_historical_k_data(
        self,
        code: str,
        start_date: str,
        end_date: str,
        frequency: str = "d",
        adjust_flag: str = "3"
    ) -> pd.DataFrame:
        """
        获取历史K线数据
        
        Args:
            code: 股票代码
            start_date: 开始日期
            end_date: 结束日期
            frequency: 数据频率
            adjust_flag: 复权标志
        
        Returns:
            K线数据DataFrame
        """
        pass
    
    @abstractmethod
    def get_stock_basic_info(self, code: str) -> pd.DataFrame:
        """获取股票基本信息"""
        pass
    
    @abstractmethod
    def get_profit_data(self, code: str, year: str, quarter: int) -> pd.DataFrame:
        """获取盈利能力数据"""
        pass
```

### 7.2 实现数据源

```python
# src/baostock_data_source.py

import baostock as bs
import pandas as pd
from contextlib import contextmanager
from .data_source_interface import FinancialDataSource, LoginError, NoDataFoundError

class BaostockDataSource(FinancialDataSource):
    """
    使用Baostock实现金融数据源
    """
    
    @contextmanager
    def _login_context(self):
        """登录上下文管理器"""
        lg = bs.login()
        if lg.error_code != '0':
            raise LoginError(f"Baostock login failed: {lg.error_msg}")
        try:
            yield
        finally:
            bs.logout()
    
    def get_historical_k_data(
        self,
        code: str,
        start_date: str,
        end_date: str,
        frequency: str = "d",
        adjust_flag: str = "3"
    ) -> pd.DataFrame:
        """获取历史K线数据"""
        with self._login_context():
            rs = bs.query_history_k_data_plus(
                code,
                "date,code,open,high,low,close,volume,amount",
                start_date=start_date,
                end_date=end_date,
                frequency=frequency,
                adjustflag=adjust_flag
            )
            
            if rs.error_code != '0':
                raise NoDataFoundError(f"No data found: {rs.error_msg}")
            
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())
            
            df = pd.DataFrame(data_list, columns=rs.fields)
            return df
    
    def get_stock_basic_info(self, code: str) -> pd.DataFrame:
        """获取股票基本信息"""
        with self._login_context():
            rs = bs.query_stock_basic_by_code(code=code)
            
            if rs.error_code != '0':
                raise NoDataFoundError(f"No data found: {rs.error_msg}")
            
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())
            
            df = pd.DataFrame(data_list, columns=rs.fields)
            return df
```

### 7.3 数据源工厂模式

```python
# src/data_source_factory.py

from typing import Optional
from .data_source_interface import FinancialDataSource
from .baostock_data_source import BaostockDataSource

class DataSourceFactory:
    """数据源工厂类"""
    
    @staticmethod
    def create_data_source(source_type: str = "baostock") -> FinancialDataSource:
        """
        创建数据源实例
        
        Args:
            source_type: 数据源类型
        
        Returns:
            数据源实例
        """
        if source_type == "baostock":
            return BaostockDataSource()
        # 可以添加更多数据源
        # elif source_type == "akshare":
        #     return AkshareDataSource()
        else:
            raise ValueError(f"Unknown data source type: {source_type}")
```

---

## 8. 最佳实践

### 8.1 工具设计原则

#### 单一职责原则

```python
# 好的设计：每个工具只做一件事
@app.tool()
def get_stock_price(code: str) -> str:
    """获取股票价格"""
    pass

@app.tool()
def calculate_ma(prices: list, window: int) -> list:
    """计算移动平均"""
    pass

# 不好的设计：一个工具做太多事
@app.tool()
def get_stock_data_and_analyze(code: str) -> str:
    """获取数据并分析"""
    pass
```

#### 参数设计原则

```python
# 好的设计：参数清晰，有默认值
@app.tool()
def get_historical_data(
    code: str,
    start_date: str,
    end_date: str,
    frequency: str = "d",  # 有默认值
    adjust_flag: str = "3"  # 有默认值
) -> str:
    pass

# 不好的设计：参数过多，无默认值
@app.tool()
def get_data(code, start, end, freq, adj, fields, limit, offset):
    pass
```

### 8.2 性能优化

#### 数据缓存

```python
from functools import lru_cache
import hashlib

# 缓存工具结果
@lru_cache(maxsize=100)
def cached_get_stock_data(code: str, date: str):
    """缓存股票数据"""
    return data_source.get_stock_data(code, date)

@app.tool()
def get_stock_data(code: str, date: str) -> str:
    """获取股票数据（带缓存）"""
    return cached_get_stock_data(code, date)
```

#### 批量查询

```python
@app.tool()
def get_multiple_stocks_data(codes: list, date: str) -> str:
    """
    批量获取多只股票数据
    
    Args:
        codes: 股票代码列表
        date: 查询日期
    
    Returns:
        所有股票的数据
    """
    results = []
    for code in codes:
        data = data_source.get_stock_data(code, date)
        results.append(data)
    return format_to_markdown(pd.concat(results))
```

### 8.3 安全性考虑

#### 输入验证

```python
import re

@app.tool()
def get_stock_data(code: str, date: str) -> str:
    """获取股票数据"""
    
    # 验证股票代码格式
    if not re.match(r'^(sh|sz)\.\d{6}$', code):
        return "Error: 无效的股票代码格式"
    
    # 验证日期格式
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', date):
        return "Error: 无效的日期格式"
    
    # 验证日期范围
    query_date = datetime.strptime(date, "%Y-%m-%d")
    if query_date > datetime.now():
        return "Error: 查询日期不能晚于当前日期"
    
    # 获取数据
    return safe_data_fetch(...)
```

#### 敏感信息保护

```python
import os

@app.tool()
def get_api_data(endpoint: str) -> str:
    """获取API数据"""
    
    # 从环境变量获取API密钥
    api_key = os.getenv("API_KEY")
    if not api_key:
        return "Error: API密钥未配置"
    
    # 不要在返回结果中暴露API密钥
    data = call_api(endpoint, api_key)
    return format_to_markdown(data)
```

### 8.4 日志记录

```python
import logging

logger = logging.getLogger(__name__)

@app.tool()
def get_stock_data(code: str) -> str:
    """获取股票数据"""
    
    # 记录工具调用
    logger.info(f"Tool 'get_stock_data' called with code={code}")
    
    try:
        result = data_source.get_stock_data(code)
        
        # 记录成功
        logger.info(f"Successfully retrieved data for {code}")
        return format_to_markdown(result)
        
    except Exception as e:
        # 记录错误
        logger.error(f"Error retrieving data for {code}: {e}")
        return f"Error: {e}"
```

---

## 9. 常见问题

### 9.1 MCP Server无法启动

**问题**：运行`python mcp_server.py`后没有响应

**解决方案**：

```python
# 确保使用正确的启动方式
if __name__ == "__main__":
    # 必须使用app.run()启动
    app.run(transport='stdio')
    
    # 不要使用其他方式
    # app.run()  # 错误
    # app.start()  # 错误
```

### 9.2 工具调用失败

**问题**：Agent调用工具时返回错误

**排查步骤**：

1. 检查MCP Server是否正常运行
2. 检查工具参数是否正确
3. 查看MCP Server日志

```python
# 启用详细日志
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 9.3 数据源连接问题

**问题**：无法连接到数据源

**解决方案**：

```python
# 添加重试机制
import backoff

@backoff.on_exception(backoff.expo, Exception, max_tries=3)
def fetch_data_with_retry(code: str):
    """带重试的数据获取"""
    return data_source.get_stock_data(code)
```

### 9.4 中文编码问题

**问题**：返回的中文显示乱码

**解决方案**：

```python
# 确保使用UTF-8编码
import sys
sys.stdout.reconfigure(encoding='utf-8')

# 在返回结果时确保编码正确
def format_to_markdown(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False).encode('utf-8').decode('utf-8')
```

### 9.5 性能问题

**问题**：工具响应速度慢

**解决方案**：

1. 使用缓存
2. 限制返回数据量
3. 异步处理

```python
# 限制返回行数
MAX_ROWS = 100

@app.tool()
def get_large_dataset(code: str) -> str:
    """获取大数据集"""
    df = data_source.get_data(code)
    
    # 只返回前100行
    if len(df) > MAX_ROWS:
        df = df.head(MAX_ROWS)
        note = f"(显示前{MAX_ROWS}行，共{len(df)}行)"
        return f"{note}\n\n{format_to_markdown(df)}"
    
    return format_to_markdown(df)
```

### 9.6 股票价格数据不一致问题

**问题**：技术分析报告中的股价与实际交易价格不符（如报告显示32.03元，实际股价为13.79元）

**原因分析**：

这是因为使用了**前复权价格**而不是**不复权价格**。Baostock的`adjust_flag`参数含义：

| 参数值 | 类型 | 说明 | 使用场景 |
|--------|------|------|----------|
| `'1'` | 前复权 | 保持当前价格不变，调整历史价格 | 技术分析、历史走势对比 |
| `'2'` | 后复权 | 保持上市价格不变，调整当前价格 | 不常用 |
| `'3'` | 不复权 | 实际交易价格，无任何调整 | **实际交易、估值分析** |

**示例对比**：

```python
# 厦门港务 (sz.000905) 2026-03-03 数据对比

# 不复权价格 (adjust_flag='3') - 实际交易价格
收盘价: 13.79元  ← 这是真实的交易价格

# 前复权价格 (adjust_flag='1') - 历史调整价格
收盘价: 32.03元  ← 这是经过分红送股调整后的价格
```

**解决方案**：

在Agent的prompt中明确指定使用不复权价格：

```python
# src/agents/technical_agent.py

agent_input = f"""请分析{company_name}（股票代码：{stock_code}）的技术指标。

重要限制：
- **获取K线数据时必须使用不复权价格（adjust_flag='3'）**
- 不要使用前复权或后复权价格
- 不复权价格才是实际的交易价格
- 报告中必须使用不复权的实际交易价格，不能使用复权价格
"""
```

**最佳实践**：

1. **技术分析**：可以使用前复权价格（`adjust_flag='1'`），因为需要看到完整的历史走势
2. **估值分析**：必须使用不复权价格（`adjust_flag='3'`），因为需要实际的交易价格
3. **报告展示**：统一使用不复权价格，避免混淆

**工具调用示例**：

```python
# 正确：获取不复权价格
df = data_source.get_historical_k_data(
    code='sz.000905',
    start_date='2024-01-01',
    end_date='2024-12-31',
    adjust_flag='3'  # 不复权
)

# 错误：使用前复权价格进行估值分析
df = data_source.get_historical_k_data(
    code='sz.000905',
    start_date='2024-01-01',
    end_date='2024-12-31',
    adjust_flag='1'  # 前复权 - 不适合估值分析
)
```

---

## 附录

### A. MCP工具清单示例

| 工具名称 | 功能描述 | 参数 |
|---------|---------|------|
| `get_historical_k_data` | 获取历史K线数据 | code, start_date, end_date, frequency |
| `get_stock_basic_info` | 获取股票基本信息 | code |
| `get_profit_data` | 获取盈利能力数据 | code, year, quarter |
| `get_operation_data` | 获取运营能力数据 | code, year, quarter |
| `crawl_news` | 爬取相关新闻 | query, top_k |

### B. 参考资源

- [MCP官方文档](https://modelcontextprotocol.io/)
- [FastMCP GitHub](https://github.com/anthropics/mcp)
- [Baostock文档](http://baostock.com/)
- [LangChain MCP适配器](https://github.com/langchain-ai/langchain-mcp-adapters)

### C. 依赖清单

```txt
# requirements.txt
mcp>=1.0.0
fastmcp>=0.1.0
langchain-mcp-adapters>=0.1.0
baostock>=0.8.8
pandas>=2.0.0
python-dotenv>=1.0.0
```

---

## 总结

本文档详细介绍了MCP的开发过程，包括：

1. **MCP原理**：架构、通信协议、传输方式
2. **Server开发**：创建服务器、注册工具、模块化设计
3. **Client开发**：配置连接、获取工具、集成到Agent
4. **工具开发**：命名规范、错误处理、参数验证、数据格式化
5. **数据源实现**：接口定义、具体实现、工厂模式
6. **最佳实践**：设计原则、性能优化、安全性、日志记录
7. **数据使用规范**：复权价格、实际交易价格的使用场景

通过学习本文档，开发者可以：
- 理解MCP的工作原理
- 开发自己的MCP Server
- 集成MCP工具到LLM应用
- 遵循最佳实践开发高质量工具
- 正确处理股票价格数据，避免复权价格导致的分析错误

祝开发顺利！
