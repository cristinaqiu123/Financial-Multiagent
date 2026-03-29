# Phase 5: 数据源与金融数据

> 学习目标：理解数据源抽象接口（Ports & Adapters）、Baostock 实现细节、上下文管理器的登录模式、复权价格的业务含义

---

## 5.1 数据源接口抽象（Ports & Adapters 模式）

### 接口定义

**文件**: `a-share-mcp-is-just-i-need/src/data_source_interface.py`

```python
from abc import ABC, abstractmethod

class DataSourceError(Exception):
    """数据源错误基类"""
    pass

class LoginError(DataSourceError):
    """登录失败"""
    pass

class NoDataFoundError(DataSourceError):
    """查无数据"""
    pass

class FinancialDataSource(ABC):
    """金融数据源抽象接口"""

    @abstractmethod
    def get_historical_k_data(self, code, start_date, end_date, frequency="d",
                               adjust_flag="3", fields=None) -> pd.DataFrame:
        """获取历史K线数据"""
        pass

    @abstractmethod
    def get_stock_basic_info(self, code) -> pd.DataFrame:
        """获取股票基本信息"""
        pass

    @abstractmethod
    def get_trade_dates(self, start_date=None, end_date=None) -> pd.DataFrame:
        """获取交易日历"""
        pass

    @abstractmethod
    def get_all_stock(self, date=None) -> pd.DataFrame:
        """获取所有股票列表"""
        pass

    # 宏观经济数据方法
    @abstractmethod
    def get_deposit_rate_data(self, ...) -> pd.DataFrame: ...
    @abstractmethod
    def get_loan_rate_data(self, ...) -> pd.DataFrame: ...
    @abstractmethod
    def get_required_reserve_ratio_data(self, ...) -> pd.DataFrame: ...
    @abstractmethod
    def get_money_supply_data_month(self, ...) -> pd.DataFrame: ...
    @abstractmethod
    def get_money_supply_data_year(self, ...) -> pd.DataFrame: ...
```

### 异常层次设计

```
Exception
  └── DataSourceError          ← 所有数据源错误的基类
        ├── LoginError         ← Baostock 连接/认证失败
        └── NoDataFoundError   ← 股票不存在 / 日期无数据 / 季度未公布
```

**设计好处**: 工具层只需 `except DataSourceError` 即可捕获所有数据层异常，无需关心底层 API 的具体错误类型。

### Ports & Adapters 架构

```
┌─────────────────────────────────────────────────────────────┐
│  MCP 工具层 (Port)                                           │
│  只依赖 FinancialDataSource 接口                             │
│  register_stock_market_tools(app, active_data_source)       │
└─────────────────────────┬───────────────────────────────────┘
                          │  调用抽象方法
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  FinancialDataSource (ABC)  ← 端口（Port）                   │
│  定义所有数据操作的接口契约                                    │
└─────────────────────────┬───────────────────────────────────┘
                          │  实现
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  BaostockDataSource     ← 适配器（Adapter）                  │
│  封装 baostock 库的具体 API 调用                             │
│                                                              │
│  （未来可替换为）                                              │
│  AkshareDataSource / TushareDataSource / ...                │
└─────────────────────────────────────────────────────────────┘
```

---

## 5.2 Baostock 实现

**文件**: `a-share-mcp-is-just-i-need/src/baostock_data_source.py`

### 默认字段定义

```python
DEFAULT_K_FIELDS = [
    "date", "code", "open", "high", "low", "close", "preclose",
    "volume", "amount", "adjustflag", "turn", "tradestatus",
    "pctChg", "peTTM", "pbMRQ", "psTTM", "pcfNcfTTM", "isST"
]
```

K线数据不仅包含 OHLCV，还包含估值指标（peTTM/pbMRQ），Agent 可以直接从K线数据中获取估值信息。

### 财务数据方法（代理模式）

```python
class BaostockDataSource(FinancialDataSource):

    def get_profit_data(self, code, year, quarter):
        """季度盈利能力数据"""
        return fetch_financial_data(bs.query_profit_data, "Profitability", code, year, quarter)

    def get_operation_data(self, code, year, quarter):
        """季度运营能力数据"""
        return fetch_financial_data(bs.query_operation_data, "Operation", code, year, quarter)

    def get_growth_data(self, code, year, quarter):
        """季度成长能力数据"""
        return fetch_financial_data(bs.query_growth_data, "Growth", code, year, quarter)

    def get_balance_data(self, code, year, quarter):
        """季度资产负债表"""
        return fetch_financial_data(bs.query_balance_data, "Balance Sheet", code, year, quarter)

    def get_cash_flow_data(self, code, year, quarter):
        """季度现金流量"""
        return fetch_financial_data(bs.query_cash_flow_data, "Cash Flow", code, year, quarter)
```

所有财务方法都委托给 `fetch_financial_data` 通用函数，只传入不同的 baostock 查询函数。这是**代理模式**的应用，避免了重复的登录/查询/格式化代码。

### Baostock 登录上下文管理器

**文件**: `a-share-mcp-is-just-i-need/src/utils.py`

```python
from contextlib import contextmanager

@contextmanager
def baostock_login_context():
    """Baostock 登录/登出上下文管理器"""
    lg = bs.login()
    if lg.error_code != '0':
        raise LoginError(f"Baostock login failed: {lg.error_msg}")
    try:
        yield  # 在此执行查询
    finally:
        bs.logout()  # 无论成功失败都登出
```

使用方式：

```python
with baostock_login_context():
    rs = bs.query_profit_data(code=code, year=year, quarter=quarter)
    # ... 处理结果
```

**设计好处**: 确保 `bs.logout()` 一定被调用，避免连接泄漏。

---

## 5.3 数据获取通用函数

### fetch_financial_data

```python
def fetch_financial_data(query_func, data_type, code, year, quarter):
    """通用财务数据获取函数"""
    with baostock_login_context():
        rs = query_func(code=code, year=year, quarter=quarter)
        if rs.error_code != '0':
            raise DataSourceError(f"Query failed: {rs.error_msg}")

        data_list = []
        while rs.next():
            data_list.append(rs.get_row_data())

        if not data_list:
            raise NoDataFoundError(f"No {data_type} data for {code} {year}Q{quarter}")

        df = pd.DataFrame(data_list, columns=rs.fields)
        return df
```

### Baostock 的结果集遍历模式

Baostock 的所有查询返回一个结果集对象 `rs`，需要用 `while rs.next()` 逐行读取：

```python
data_list = []
while (rs.error_code == '0') & rs.next():
    data_list.append(rs.get_row_data())
df = pd.DataFrame(data_list, columns=rs.fields)
```

这是因为 Baostock 使用了**游标模式**返回数据，而非直接返回 DataFrame。

---

## 5.4 复权价格详解

### 什么是复权？

| adjust_flag | 含义（与 `data_source_interface.py` 注释一致） | 用途 |
|-------------|------|------|
| `'1'` | 前复权（forward adjusted） | 以最新价为基准向前调整历史价，序列更连续 |
| `'2'` | 后复权（backward adjusted） | 以上市日为基准向后调整，便于看长期累计涨跌 |
| `'3'` | 不复权（non-adjusted） | 真实成交/展示价格；本项目技术分析 Prompt 要求用 `'3'` |

### 为什么技术分析 Agent 必须用不复权价格？

**technical_agent.py Prompt 约束**:
```
获取K线数据时必须使用不复权价格（adjust_flag='3'）
不复权价格才是实际的交易价格
```

1. 用户看到的报告中显示 "收盘价 15.80 元"，这必须是真实交易价格
2. 前复权价格会因为最新交易日不同而变化（同一天的历史价格可能每天不一样）
3. 后复权价格数值可能非常大，不直观

### 示例对比

假设某股票在 2024-06-01 实施了 10 转 10（1 股变 2 股）：

| 日期 | 不复权价 | 前复权价 | 后复权价 |
|------|---------|---------|---------|
| 2024-05-31 | 30.00 | 15.00 | 30.00 |
| 2024-06-03 | 15.00 | 15.00 | 30.00 |
| 2024-06-04 | 16.00 | 16.00 | 32.00 |

- 不复权：真实价格，除权日有"断崖"
- 前复权：以最新价为基准向前调整，连续但数值可能每天变
- 后复权：以上市日为基准向后调整，数值可能很大

---

## 关键收获

| 内容 | 收获 |
|------|------|
| 接口抽象 | `FinancialDataSource(ABC)` 定义数据契约，实现解耦 |
| 异常层次 | `DataSourceError` → `LoginError` / `NoDataFoundError` |
| 登录管理 | `baostock_login_context` 上下文管理器确保资源释放 |
| 通用函数 | `fetch_financial_data` 避免重复的查询/格式化代码 |
| 复权价格 | 技术分析用不复权（adjust_flag='3'）展示真实交易价格 |

## 思考题

1. 如果要新增一个 `TushareDataSource`，需要实现哪些方法？能否只实现部分方法？
2. `baostock_login_context` 在并行场景下安全吗？4 个 Agent 同时调用 MCP 工具，会不会同时登录/登出？
3. `fetch_financial_data` 查无数据时抛出 `NoDataFoundError`，而 `safe_data_source_call` 将其转为 "Error: ..." 字符串返回给 LLM。LLM 收到错误字符串后，通常会怎么反应？
