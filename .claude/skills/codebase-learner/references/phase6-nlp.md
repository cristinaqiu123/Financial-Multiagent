# Phase 6: NLP 股票识别

> 学习目标：理解 extract_stock_info 的 21 种正则模式设计、从具体到通用的优先级策略、Baostock 名称查询和交易所前缀推断

---

## 6.1 extract_stock_info 全解

**文件**: `Financial-MCP-Agent/src/main.py` 第 297-463 行

### 函数签名

```python
def extract_stock_info(query: str) -> tuple[str, str]:
    """精确提取股票代码和公司名称
    
    Returns: (company_name, stock_code) — 都可能为 None
    """
```

### 21 种正则模式分类

#### 第一类：带括号的精确格式（模式 1-8，优先级最高）

同时提取公司名和股票代码，匹配 "公司名(代码)" 格式：

| 模式 | 正则 | 匹配示例 |
|------|------|----------|
| 1 | `请帮我分析一下\s*X\s*[（(]\d{5,6}[)）]` | "请帮我分析一下嘉友国际(603871)这只股票" |
| 2 | `分析一下\s*X\s*[（(]\d{5,6}[)）]` | "分析一下嘉友国际(603871)的财务状况" |
| 3 | `分析\s*X\s*[（(]\d{5,6}[)）]` | "分析嘉友国际(603871)" |
| 4 | `分析\s*[（(]\d{5,6}[)）]\s*X` | "分析(603871)嘉友国际" |
| 5 | `帮我看看\s*[（(]\d{5,6}[)）]\s*X...股票` | "帮我看看(000001)平安银行这只股票" |
| 6 | `我想了解一下\s*X\s*[（(]\d{5,6}[)）]` | "我想了解一下比亚迪(002594)" |
| 7 | `帮我看看\s*X\s*[（(]\d{5,6}[)）]` | "帮我看看茅台(600519)" |
| 8 | `^X\s*[（(]\d{5,6}[)）]` | "平安银行(000001)值得买吗" |

**设计原则**: 每个模式匹配一种常见的自然语言句式，先匹配包含括号+代码的精确格式。

#### 第二类：纯公司名提取（模式 9-18）

仅提取公司名，没有股票代码：

| 模式 | 匹配句式 |
|------|----------|
| 9 | "请分析一下厦门港务这只股票怎么样" |
| 9.5 | "请分厦门港务这只股票怎么样"（缩写） |
| 10 | "分析一下宁德时代的财务状况" |
| 11 | "分析嘉友国际" |
| 12 | "嘉友国际这只股票怎么样" |
| 13 | "了解一下腾讯的投资价值" |
| 14 | "给我分析一下宁德时代的财务状况" |
| 15 | "嘉友国际的财务表现如何" |
| 16 | "比亚迪在新能源汽车行业的表现" |
| 17 | "嘉友国际在行业中的地位" |
| 18 | "比亚迪面临的主要风险" |

#### 第三类：纯数字代码（模式 19-21，兜底）

| 模式 | 匹配句式 |
|------|----------|
| 19 | 任何 5-6 位数字: `\b(\d{5,6})\b` |
| 20 | "603871这个股票值得买吗" |
| 21 | "603871这个股票最近表现怎么样" |

---

## 6.2 从具体到通用的优先级策略

### 为什么顺序很重要？

```python
# 模式1（最具体）
pattern1 = r'请帮我分析一下\s*([^（(]+?)\s*[（(](\d{5,6})[)）]'

# 模式11（最通用）
pattern11 = r'分析\s*([^0-9（）()\s]+)'
```

如果先用模式 11 匹配 "请帮我分析一下嘉友国际(603871)":
- 会匹配到 "一下嘉友国际" → 公司名不正确
- 而且丢失了括号中的股票代码

先用模式 1 匹配同一句话:
- 正确提取 company_name="嘉友国际", stock_code="603871"

### 独占匹配 vs 累积匹配

注意代码中两种不同的匹配策略：

**独占匹配**（模式 1-9.5）：匹配成功立即 `return`
```python
match1 = re.search(pattern1, query)
if match1:
    company_name = match1.group(1).strip()
    stock_code = match1.group(2)
    return company_name, stock_code  # 立即返回
```

**累积匹配**（模式 10-21）：匹配成功但不立即返回，继续尝试后续模式
```python
match10 = re.search(pattern10, query)
if match10:
    company_name = match10.group(1).strip()
    # 不 return，继续尝试提取 stock_code
```

这样设计是因为模式 10-18 只提取公司名，模式 19-21 只提取代码。它们可能需要组合使用。

---

## 6.3 Stop Words 清理

```python
if company_name:
    stop_words = ['的', '这个', '这只', '一下', '看看', '了解', '分析',
                  '帮我', '我想', '给我', '财务状况', '投资价值', ...]
    for word in stop_words:
        company_name = company_name.replace(word, '').strip()

    # 太短（<2字符）可能是误匹配
    if len(company_name) < 2:
        company_name = None
```

**为什么需要 stop words？** 通用正则可能捕获多余的词。例如模式 11 匹配"分析一下比亚迪"会得到 "一下比亚迪"，stop words 清理后变成 "比亚迪"。

---

## 6.4 Baostock 名称查询

**文件**: `main.py` 第 253-294 行

当只有公司名没有代码时，调用 Baostock 模糊匹配：

```python
def search_stock_code_by_name(company_name):
    lg = bs.login()
    rs = bs.query_all_stock()

    data_list = []
    while (rs.error_code == '0') & rs.next():
        data_list.append(rs.get_row_data())
    bs.logout()

    df = pd.DataFrame(data_list, columns=rs.fields)

    # 过滤 A 股（排除指数、基金）
    df_a_stock = df[df['code'].str.match(r'^(sh\.6|sz\.0|sz\.3)', na=False)]

    # 模糊匹配
    matches = df_a_stock[df_a_stock['code_name'].str.contains(company_name, case=False)]

    if not matches.empty:
        first_match = matches.iloc[0]
        return first_match['code'], first_match['code_name']

    return None, None
```

### 过滤规则

```python
df_a_stock = df[df['code'].str.match(r'^(sh\.6|sz\.0|sz\.3)', na=False)]
```

- `sh.6*`: 上海主板（600/601/603...）
- `sz.0*`: 深圳主板（000/001...）
- `sz.3*`: 创业板（300/301...）
- 排除了指数（如 sh.000001 上证指数）、ETF、可转债等

---

## 6.5 交易所前缀处理

**文件**: `main.py` 第 522-529 行

```python
if stock_code:
    if stock_code.startswith('6'):
        initial_data["stock_code"] = f"sh.{stock_code}"  # 上海证券交易所
    elif stock_code.startswith('0') or stock_code.startswith('3'):
        initial_data["stock_code"] = f"sz.{stock_code}"  # 深圳证券交易所
    else:
        initial_data["stock_code"] = stock_code
```

| 代码首位 | 交易所 | 前缀 | 示例 |
|---------|--------|------|------|
| 6 | 上海证券交易所 | `sh.` | 600519 → `sh.600519` |
| 0 | 深圳证券交易所 | `sz.` | 000001 → `sz.000001` |
| 3 | 深圳证券交易所（创业板） | `sz.` | 300750 → `sz.300750` |

Baostock API 要求股票代码必须带交易所前缀。

---

## 6.6 完整的 NLP 处理流程

```
用户输入: "给我分析一下宁德时代的财务状况"
    │
    ▼ extract_stock_info(query)
    │
    │ 模式 1-8: 不匹配（没有括号+代码）
    │ 模式 9-9.5: 不匹配
    │ 模式 10: 匹配! r'分析一下\s*([^...]+?)(?:\s*的|\s|$)'
    │   → company_name = "宁德时代"
    │ 模式 11-18: company_name 已有值，跳过
    │ 模式 19-21: 不匹配（无数字）
    │ stop words 清理: "宁德时代" → 保持不变
    │
    ▼ return ("宁德时代", None)
    │
    │ stock_code 为 None → 自动查找
    ▼ search_stock_code_by_name("宁德时代")
    │
    │ Baostock 查询全部 A 股
    │ 模糊匹配 code_name.contains("宁德时代")
    │ 找到: code="sz.300750", code_name="宁德时代"
    │
    ▼ stock_code = "300750"
    │
    ▼ 交易所前缀: 3 开头 → "sz.300750"
    │
    ▼ 初始化 AgentState → 传入 LangGraph 工作流
```

---

## 关键收获

| 内容 | 收获 |
|------|------|
| 模式优先级 | 从具体到通用，避免贪婪匹配导致误提取 |
| 独占 vs 累积 | 带代码的模式立即 return，纯名称/纯代码模式累积 |
| stop words | 清理正则捕获的冗余词汇 |
| 名称查询 | Baostock 全量遍历 + 模糊匹配 |
| 前缀推断 | 6→sh, 0/3→sz |

## 思考题

1. `search_stock_code_by_name` 每次都查询全部 A 股（约 5000+），有什么性能优化方案？
2. 如果用户输入"分析平安"，可能匹配到"平安银行"或"中国平安"。当前代码取 `iloc[0]`（第一个匹配），这合理吗？
3. 模式 9.5 专门处理"请分"（"请分析"的缩写）。这是为什么？如果不加这个模式会怎样？
