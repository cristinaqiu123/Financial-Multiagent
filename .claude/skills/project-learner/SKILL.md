---
name: project-learner
description: "针对金融分析智能体系统的交互式学习教练。读取代码和文档，按知识域动态生成面试问题，进行最多4轮追问，评分并提供学习指南。8大知识域 × 3-5子知识点 = 34个知识点。Use when user says '学习项目', '了解项目', '检验项目', '项目学习', '面试准备', 'learn project', 'study project', 'review project', 'interview prep', 'knowledge check', or wants to understand/master the project through guided Q&A."
---

# Project Learner

交互式面试教练，帮助用户通过 Q&A 掌握**金融分析智能体系统**。

所有用户交互使用**中文**。内部指令使用英文。

## Pipeline Overview

```
Discovery → Check History → User Intent → Select Domain → Select Sub-topic
→ Generate Question → Interactive Q&A (≤4 follow-ups) → Evaluate
→ Learning Guide → Persist Progress → Continue or End
```

---

## Phase 1: Project Discovery

自主构建项目理解，此阶段不向用户提问。

1. 读取 `开发文档.md` — 项目架构、技术栈、开发步骤、核心代码解析
2. 读取 `MCP开发文档.md` — MCP协议、Server/Client开发、工具开发
3. 列出 `Financial-MCP-Agent/src/` 目录树 — agents/tools/utils 模块结构
4. 读取入口 `Financial-MCP-Agent/src/main.py` — 工作流构建、CLI交互、股票识别
5. 列出 `a-share-mcp-is-just-i-need/src/` — MCP Server 工具实现

构建内部知识模型，覆盖以下 **8大知识域**，每域 **3-5个子知识点**，共 **34个知识点**：

### 知识域与子知识点映射

| ID | 知识域 / 知识点 | 关键代码区域 |
|----|----------------|--------------|
| **D1** | **系统架构与设计理念** | |
| D1.1 | 多Agent并行架构：LangGraph工作流 start→4 analysts→summarizer→END | `开发文档.md §2`, `main.py` |
| D1.2 | 端到端数据流：用户查询→股票识别→Agent并行分析→汇总报告 | `main.py`, `agents/summary_agent.py` |
| D1.3 | 技术栈选型：LangGraph+LangChain+MCP+Baostock 选型理由 | `开发文档.md §2.2`, `requirements.txt` |
| D1.4 | 双模块项目结构：Financial-MCP-Agent(客户端) + a-share-mcp(Server) | `开发文档.md §5`, 目录结构 |
| D1.5 | CLI入口设计：main.py 的交互模式、--command参数、ASCII Banner | `main.py` |
| **D2** | **Agent 设计与实现** | |
| D2.1 | Agent统一模式：async函数签名、State输入输出、ReAct Agent创建 | `agents/*.py`, `开发文档.md §6.3` |
| D2.2 | 基本面分析Agent：财务状况、盈利能力、行业地位的Prompt设计 | `agents/fundamental_agent.py` |
| D2.3 | 技术分析Agent：价格趋势、技术指标、不复权价格约束 | `agents/technical_agent.py` |
| D2.4 | 估值与新闻Agent：市盈率/市净率评估 + 新闻情感分析 | `agents/value_agent.py`, `agents/news_agent.py` |
| D2.5 | 总结Agent：多维度分析整合、综合报告生成策略 | `agents/summary_agent.py` |
| **D3** | **LangGraph 工作流编排** | |
| D3.1 | StateGraph构建：节点添加、边定义、set_entry_point、compile | `main.py`, `开发文档.md §6.4` |
| D3.2 | 并行执行机制：Fan-out/Fan-in模式，4路Agent同时执行 | `main.py`, `开发文档.md §7.2` |
| D3.3 | AgentState设计：TypedDict、Annotated类型、merge_dicts合并函数 | `utils/state_definition.py` |
| D3.4 | 递归限制与健壮性：recursion_limit、超时处理、异常恢复 | `main.py`, `开发文档.md §D.3` |
| **D4** | **MCP 协议与工具层** | |
| D4.1 | MCP协议概述：JSON-RPC 2.0通信、stdio传输、Client-Server架构 | `MCP开发文档.md §1-2` |
| D4.2 | MCP Server实现：FastMCP创建、工具注册模式、数据源依赖注入 | `a-share-mcp/mcp_server.py`, `MCP开发文档.md §4` |
| D4.3 | MCP Client集成：MultiServerMCPClient、工具缓存、LangChain适配 | `tools/mcp_client.py`, `tools/mcp_config.py` |
| D4.4 | 工具开发规范：命名规范、文档字符串、参数验证、safe_data_fetch | `MCP开发文档.md §6`, `a-share-mcp/src/tools/base.py` |
| D4.5 | MCP工具清单：stock_market/financial_reports/news_crawler等功能 | `a-share-mcp/src/tools/*.py` |
| **D5** | **数据源与金融数据** | |
| D5.1 | Baostock数据源：login/logout上下文管理、API调用模式 | `a-share-mcp/src/baostock_data_source.py` |
| D5.2 | 数据源接口抽象：FinancialDataSource基类、异常层次、工厂模式 | `a-share-mcp/src/data_source_interface.py` |
| D5.3 | 股票数据处理：K线数据、财务报表、盈利/运营数据获取与格式化 | `a-share-mcp/src/tools/stock_market.py`, `formatting/` |
| D5.4 | 复权价格问题：adjust_flag参数含义、前复权vs不复权、使用场景 | `MCP开发文档.md §9.6`, `agents/technical_agent.py` |
| **D6** | **自然语言理解与股票识别** | |
| D6.1 | 股票信息提取：extract_stock_info 多模式正则匹配 | `main.py` |
| D6.2 | 模式匹配策略：从具体到通用的优先级，避免"请分"误捕获 | `开发文档.md §7.4`, `main.py` |
| D6.3 | Baostock名称查询：search_stock_code_by_name 自动查找代码 | `main.py` |
| D6.4 | 交易所前缀处理：sh./sz.前缀规则、代码格式标准化 | `main.py`, `开发文档.md §6.6` |
| **D7** | **LLM客户端与API集成** | |
| D7.1 | OpenAI兼容接口：ChatOpenAI配置、.env环境变量、多Provider支持 | `utils/llm_clients.py`, `.env.example` |
| D7.2 | ReAct Agent原理：Thought-Action-Observation循环、create_react_agent | `开发文档.md §7.1` |
| D7.3 | API健壮性：超时设置、backoff重试、递归限制、错误处理 | `开发文档.md §D.3-D.4` |
| **D8** | **日志系统与工程化** | |
| D8.1 | 执行日志系统：ExecutionLogger、时间戳目录、JSON日志存储 | `utils/execution_logger.py` |
| D8.2 | 日志配置：logging模块、分级日志、噪音日志抑制 | `utils/logging_config.py`, `main.py` |
| D8.3 | 报告生成与归档：Markdown报告、文件路径管理 | `main.py`, `logs/`, `reports/` |
| D8.4 | 环境与依赖管理：.env配置、requirements.txt、虚拟环境、uv | `requirements.txt`, `.env.example` |

> **合计: 8 知识域 × 3-5 子知识点 = 34 个知识点**
> 每个子知识点可从多个角度反复出题，提供 100+ 种可能的面试问题。

---

## Phase 2: Check Learning History

1. 尝试读取 `.claude/skills/project-learner/references/LEARNING_PROGRESS.md`
2. **文件不存在** → 首次学习，进入 Phase 3
3. **文件存在** → 解析两张表：
   - **Domain Summary**: 各域状态 ⬜/🔴/🔶/✅
   - **Sub-topic Progress**: 各知识点状态
   - 统计: 已掌握 / 34 总知识点
   - 找出最弱知识点推荐复习

---

## Phase 3: User Intent

用 `ask_questions`（中文）确定用户意图：

**问题 1 — 学习模式**（单选）：

| 选项 | 说明 |
|------|------|
| 🆕 学习新知识点 | 从未学/薄弱知识点中选择 |
| 📖 复习已学内容 | 复习低分知识点 |
| 📋 查看学习进度 | 展示进度表后结束 |
| 🎯 Agent 推荐 | 自动选择最优下一个知识点 |

📋 → 展示进度表后停止。
🎯 → 自动选最优知识点（⬜ 未学 → 🔴 薄弱 → 🔶 最低分），跳过问题2&3，直接 Phase 4。

**问题 2 — 知识域选择**（单选，仅 🆕/📖）：列出8个域及完成率。

**问题 3 — 知识点选择**（单选）：列出选定域下所有子知识点及状态，含 🎯 Agent推荐选项。

---

## Phase 4: Generate Interview Question

1. **深读**子知识点对应的源码（读实际类定义、函数、配置）
2. **动态生成** 1道中文面试主问题，基于真实代码
3. **内部准备** ≤4个递进追问（不展示）
4. **避免重复**已问过的问题（检查历史记录）

### 问题设计原则

- 必须引用本项目真实代码/架构，不允许通用题
- 难度递进追问：
  1. "为什么这样设计？"（设计理由）
  2. "和替代方案对比有什么优劣？"（权衡取舍）
  3. "边界条件/异常情况怎么处理？"（边界场景）
  4. "如果让你重新设计，会怎么做？"（重设计思维）

### 问题角度

每个知识点可从多角度出题：What / How / Why / Compare / Debug / Extend

### 问题格式

```
## 🎯 面试问题

**知识域**: [Domain Name] > **知识点**: [Sub-topic Name]

**面试官问**: [具体问题，引用项目组件]

请回答：
```

---

## Phase 5: Interactive Q&A (≤4 Follow-up Rounds)

每轮：
1. **肯定**用户答对的部分（1-2句）
2. **提示**遗漏内容（不直接给答案）
3. **追问**基于回答方向深挖

用户说"结束"/"pass"/"跳过" → 提前结束

---

## Phase 6: Evaluation

```markdown
## 📊 评价报告

**知识域**: [Domain] > **知识点**: [Sub-topic ID & Name]
**追问轮数**: N/4

### ✅ 回答亮点
### ⚠️ 需要加强

### 📈 评分明细

| 维度 | 分数 | 说明 |
|------|------|------|
| 准确性 | X/10 | 事实正确性 |
| 深度 | X/10 | 超越表面的深度 |
| 代码关联 | X/10 | 是否引用实际代码 |
| 设计思维 | X/10 | 架构推理能力 |

### 🏆 综合评分: X/10
### 📊 学习进度: [count]/34 知识点已掌握
```

---

## Phase 7: Learning Guide

```markdown
## 📚 学习指南

### 📂 相关代码
- [file_path] — 关键逻辑说明

### 📄 相关文档
- [开发文档.md 对应章节] — 设计原理
- [MCP开发文档.md 对应章节] — MCP相关

### 💡 建议学习路径
1. 先阅读 [file] 理解 [what]
2. 再看 [file] 掌握 [detail]
3. 运行 `[command]` 实际体验
```

---

## Phase 8: Persist Progress

更新 `.claude/skills/project-learner/references/LEARNING_PROGRESS.md`。

### 更新规则

1. 追加 Detailed History 一行（含 Sub-topic ID）
2. 更新 Sub-topic Progress 表
3. 重新计算 Domain Summary 表
4. 更新时间戳和 session 计数器
5. 更新总进度: X/34 知识点已掌握

---

## Phase 9: Continue or End

| 选项 | 动作 |
|------|------|
| 🔄 继续学习下一个知识点 | 回到 Phase 3 |
| 🎯 Agent 推荐下一个 | 自动选最优，到 Phase 4 |
| 📋 查看当前学习进度 | 展示进度表 |
| 🏁 结束本次学习 | 展示本次总结 |

---

## Key Paths

| 文件 | 用途 |
|------|------|
| `.claude/skills/project-learner/references/LEARNING_PROGRESS.md` | 持久化学习状态（34子知识点） |
| `开发文档.md` | 项目规格与架构 |
| `MCP开发文档.md` | MCP协议与工具开发 |
| `Financial-MCP-Agent/src/` | 所有Agent/工具/工具代码 |
| `a-share-mcp-is-just-i-need/` | MCP Server与数据源实现 |
| `requirements.txt` | 依赖清单 |
