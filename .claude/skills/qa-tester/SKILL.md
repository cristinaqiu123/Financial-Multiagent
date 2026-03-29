---
name: qa-tester
description: "金融分析智能体系统的自主QA测试Agent。读取测试计划，自动执行CLI命令、MCP协议测试、Agent执行验证、股票识别测试等，诊断故障并修复，记录结果。Use when user says 'run QA', 'QA test', 'QA 测试', '执行测试', '跑测试', 'test and fix', or wants to execute QA test plan."
---

# QA Tester

所有测试类型（CLI / MCP Server / Agent / NLP）**全自动执行**——零人工干预。

可选修饰符：追加测试组字母（`run QA B`）或测试 ID（`run QA B-01`）。

---

> ## ⛔ 铁律
>
> ### 规则 1: 严格串行
> 选一个测试 → 执行一条命令 → 等待输出 → 记录一行到 `QA_TEST_PROGRESS.md` → 再选下一个。
> 绝不并行执行、绝不一次记录多行。
>
> ### 规则 2: PASS = 终端输出证据
> ✅ 表示在**本次会话**中运行了命令，Note 包含从输出中**复制的具体值**。
> 无终端输出 → 标记 ⬜，绝不标 ✅。
>
> ### 规则 3: 零交叉引用
> 绝不写"已在X-YZ验证""同C-02"。每个测试独立执行并粘贴自己的输出。
>
> ### 规则 4: 零推断
> **禁止的 Note 模式**：
> "代码中使用…" / "应该能…" / "预期行为…" / "参数已接受" — 读代码 ≠ 测试。
>
> ### 规则 5: 对抗思维
> 找 Bug，不是找确认。10+ 个 Pass 零 Bug → 重新审视严谨性。

---

## 测试流水线（严格串行）

```
1. 选一个待测试项（按 ID 顺序）
2. 必要时设置系统状态
3. 执行一条命令 — 等待输出
4. 对照期望结果验证实际输出
5. 必要时修复（≤3轮）
6. ⛔ 关卡：编辑 QA_TEST_PROGRESS.md（一行 + 计数器）
7. 回到步骤 1
```

---

## Step 1: 确定目标

1. 读取 `QA_TEST_PLAN.md` 获取测试步骤和期望结果
2. 读取 `QA_TEST_PROGRESS.md` 获取当前状态
3. 用户指定了组/ID → 限定范围；否则 → 第一个 ⬜ 待测项
4. 有 🔧 待重测的优先执行
5. 按组顺序执行（A→G），组内按 ID 顺序

### 测试分类

| 组别 | 类型 | 执行方式 |
|------|------|---------|
| A | 环境与依赖 | 检查Python版本、依赖安装、.env配置 |
| B | 股票识别 (NLP) | 运行extract_stock_info测试用例，验证正则匹配 |
| C | MCP Server | 启动Server、验证工具注册、工具调用测试 |
| D | Agent 单元 | 逐个Agent执行并验证输出格式和内容 |
| E | 工作流集成 | 完整工作流执行：从查询到报告生成 |
| F | 错误处理 | 无效输入、API超时、数据源异常等边界场景 |
| G | 日志与报告 | 验证ExecutionLogger输出、报告文件生成 |

---

## Step 2: 设置系统状态

```bash
# 激活虚拟环境
source venv/bin/activate

# 确认环境
python --version
pip list | grep -E "langgraph|langchain|baostock|mcp"

# 检查.env配置
cat Financial-MCP-Agent/.env.example
```

---

## Step 3: 执行与验证

### 环境测试 (A)

1. 读取 `QA_TEST_PLAN.md` 中的 A 组测试步骤
2. 验证 Python 版本 ≥ 3.9
3. 验证 requirements.txt 中所有依赖已安装
4. 验证 .env 文件存在且包含必需变量

### 股票识别测试 (B)

验证 `extract_stock_info()` 的各种输入模式：
- 带代码的完整格式："请帮我分析一下嘉友国际(603871)"
- 纯公司名称："分析平安银行"
- 带前缀的代码："sh.600000"
- 边界情况：空字符串、纯数字、无法识别的文本

### MCP Server 测试 (C)

1. 启动 MCP Server 子进程
2. 验证工具注册（tool列表包含预期工具）
3. 发送 JSON-RPC 请求，验证响应格式
4. 测试错误参数的工具调用返回

### Agent 测试 (D)

逐个验证每个Agent：
- fundamental_agent: 返回包含 `fundamental_analysis` 的 State
- technical_agent: 返回包含 `technical_analysis` 的 State
- value_agent: 返回包含 `value_analysis` 的 State
- news_agent: 返回包含 `news_analysis` 的 State
- summary_agent: 整合所有分析结果

### 工作流集成测试 (E)

```bash
cd Financial-MCP-Agent
python src/main.py --command "分析平安银行"
```

验证：退出码=0，输出包含分析报告，logs/下生成执行日志

### 错误处理测试 (F)

- 无效股票代码
- 不存在的公司名称
- API Key 无效/缺失
- MCP Server 未启动时的处理

### 日志与报告测试 (G)

- ExecutionLogger 创建时间戳目录
- 各Agent日志正确记录start_time/end_time/success
- 报告文件生成到 reports/ 目录

---

## Step 4: 修复与重试（≤3轮）

1. **诊断**：代码 Bug / 配置问题 / 数据缺失 / 测试计划错误？
2. **修复**：最小改动，在 Note 中记录修改的文件/行
3. **重试**：重新执行相同命令
4. 3 轮失败后 → 标记 ❌ 附详细说明
5. 修复涉及共享代码 → 重新执行同组已通过的测试

---

## Step 5: 记录结果

**⛔ 关卡 — 选下一个测试之前必须完成。**

编辑 `QA_TEST_PROGRESS.md`：更新一行测试 + 汇总计数器。

### ✅ PASS 要求

全部满足：
1. **本次会话**中执行了命令
2. 观察到**该命令的实际输出**
3. 验证了期望结果中的**所有**断言
4. Note 包含终端输出中的 **≥2 个具体值**

### Note 格式

```
<方式>: <值1>, <值2>[, ...]
```

- **CLI**: `exit=0, stdout: 'report_path=/path/to/report.md'`
- **NLP**: `input='分析平安银行', name='平安银行', code=None`
- **MCP**: `tools_count=5, tool_name='get_historical_k_data'`

### 状态图标

| 图标 | 含义 |
|------|------|
| ✅ | Pass — 所有断言已验证 |
| ❌ | Fail — 3轮修复后仍失败 |
| ⏭️ | Skip — 缺少API Key等外部依赖 |
| 🔧 | 已修复 — 需要重测 |
| ⬜ | Pending — 尚未测试 |

### 计数器

同次编辑更新：`✅ Pass: X | ❌ Fail: Y | ⏭️ Skip: Z | 🔧 Fix: W | ⬜ Pending: P`（总和=Total）。

---

## Key Paths

| 文件 | 用途 |
|------|------|
| `.claude/skills/qa-tester/QA_TEST_PLAN.md` | 测试步骤和期望结果 |
| `.claude/skills/qa-tester/QA_TEST_PROGRESS.md` | 执行状态和备注 |
| `Financial-MCP-Agent/src/main.py` | 主程序入口 |
| `Financial-MCP-Agent/src/agents/` | 5个分析Agent |
| `Financial-MCP-Agent/src/tools/mcp_client.py` | MCP客户端 |
| `a-share-mcp-is-just-i-need/mcp_server.py` | MCP Server |
| `Financial-MCP-Agent/.env` | 环境变量 |
| `requirements.txt` | 依赖清单 |
