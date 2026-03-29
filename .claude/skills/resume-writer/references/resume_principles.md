# 简历编写原则

## 四段式结构

每个项目经历严格遵循四段式：

### 1. 背景（Why）
- 描述业务场景和痛点（2-3句）
- 公式：`在[业务场景]中，[角色]面临[痛点]，[现有方案]无法满足[需求]`
- 要求：让面试官 3 秒内明白你做了什么、为谁做的、为什么要做

### 2. 目标（What）
- 说明技术目标和预期效果（1-2句）
- 公式：`为解决[问题]，目标构建[系统]，实现[能力]，达成[效果]`

### 3. 过程（How）
- 4-6条bullet展示关键技术方案
- 每条公式：`[动词] + [技术方案/工具] + [量化效果]`
- 强动词：设计 / 实现 / 构建 / 优化 / 集成 / 主导
- 每条 ≤ 80 字

### 4. 结果（Result）
- 3-5个核心量化指标汇总
- 公式：`系统上线后，[指标1]，[指标2]，[指标3]`

## 技术标签策略

### 核心关键词（本项目）
Multi-Agent, LangGraph, LangChain, MCP Protocol, ReAct Agent, Python, Async, OpenAI API, Baostock, Financial Analysis, NLP, A-Share

### 按岗位加权
- **Agent 方向**：Multi-Agent, Agent Orchestration, Tool Calling, MCP 排前
- **后端方向**：Python, Async, API Design, Factory Pattern, MCP Protocol 排前
- **LLM 方向**：LangChain, Prompt Engineering, ReAct, OpenAI API 排前
- **量化方向**：Financial Data, Baostock, A-Share, Technical Analysis 排前

## 亮点挖掘策略

### 挖掘维度
1. **架构决策**：为什么选多Agent并行？为什么用LangGraph？为什么用MCP？
2. **工程难点**：复权价格处理、正则优先级设计、Agent容错
3. **量化效果**：并行效率提升、覆盖股票数量、工具数量
4. **技术深度**：StateGraph状态合并、MCP JSON-RPC、ReAct循环

### 挖掘公式
- "我做了X" → "我选择了X而不是Y，因为Z" → "结果是W（附数字）"

## 常见误区

| 误区 | 正确做法 |
|------|---------|
| "参与了AI项目开发" | "设计并实现了4Agent并行分析架构，端到端耗时降低60%" |
| "使用LangGraph" | "基于LangGraph StateGraph实现Fan-out/Fan-in多Agent编排，4路并行分析" |
| "负责数据处理" | "构建Baostock数据获取流水线，统一5类金融数据的Markdown格式化与异常处理" |
| 没有数字 | 每条bullet至少一个量化指标 |
| 被动语态 | 一律用主动动词开头 |

## 面试追问预判

简历中每个技术词汇都可能被追问，写之前确认能自圆其说：

| 简历写法 | 可能追问 |
|---------|---------|
| "多Agent并行" | "几个Agent？怎么并行的？状态怎么合并？" |
| "MCP协议" | "MCP和REST API区别？stdio传输怎么工作？" |
| "LangGraph编排" | "StateGraph怎么定义？compile之后是什么？" |
| "ReAct Agent" | "Thought-Action-Observation具体怎么循环？" |
| "不复权价格" | "什么是前复权？为什么不能用前复权做估值？" |
| "NLP股票识别" | "正则模式怎么设计的？优先级怎么排？" |
