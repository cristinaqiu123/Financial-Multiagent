# Phase 7: LLM 客户端与工程化

> 学习目标：理解 LLM 抽象工厂、API 重试机制、执行日志系统、日志配置和环境管理

---

## 7.1 LLM 抽象工厂

**文件**: `Financial-MCP-Agent/src/utils/llm_clients.py`（316 行）

### 类层次结构

```
LLMClient (ABC)                    ← 抽象基类
  ├── GeminiClient                 ← Google Gemini 实现
  └── OpenAICompatibleClient       ← OpenAI 兼容接口实现

LLMClientFactory                   ← 工厂类，自动选择客户端
```

### 抽象基类

```python
class LLMClient(ABC):
    @abstractmethod
    def get_completion(self, messages, **kwargs):
        """获取模型回答"""
        pass
```

统一接口：所有 LLM 客户端都接受 `messages` 列表，返回文本。

### OpenAICompatibleClient

```python
class OpenAICompatibleClient(LLMClient):
    def __init__(self, api_key=None, base_url=None, model=None):
        self.api_key = api_key or os.getenv("OPENAI_COMPATIBLE_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_COMPATIBLE_BASE_URL")
        self.model = model or os.getenv("OPENAI_COMPATIBLE_MODEL")
        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)
```

支持任何 OpenAI 兼容的 API（如 DeepSeek、通义千问、本地 Ollama 等）。

### GeminiClient

```python
class GeminiClient(LLMClient):
    def __init__(self, api_key=None, model=None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.client = genai.Client(api_key=self.api_key)
```

使用 Google 的 `genai` 库，需要将 messages 格式转换为 Gemini 的 prompt 格式。

### 工厂自动选择

```python
class LLMClientFactory:
    @staticmethod
    def create_client(client_type="auto", **kwargs):
        if client_type == "auto":
            # 优先选择 OpenAI Compatible（如果环境变量齐全）
            if os.getenv("OPENAI_COMPATIBLE_API_KEY") and \
               os.getenv("OPENAI_COMPATIBLE_BASE_URL") and \
               os.getenv("OPENAI_COMPATIBLE_MODEL"):
                client_type = "openai_compatible"
            else:
                client_type = "gemini"

        if client_type == "openai_compatible":
            return OpenAICompatibleClient(**kwargs)
        elif client_type == "gemini":
            return GeminiClient(**kwargs)
```

**注意**: Agent 代码中实际使用 `ChatOpenAI`（LangChain）而非此工厂。此模块是项目早期的独立 LLM 客户端，用于非 Agent 场景（如独立测试）。

---

## 7.2 API 重试机制

### backoff 指数退避

```python
@backoff.on_exception(
    backoff.expo,          # 指数退避策略
    (Exception),           # 捕获所有异常
    max_tries=5,           # 最多重试 5 次
    max_time=300           # 最长等待 300 秒
)
def call_api_with_retry(self, messages, stream=False):
    response = self.client.chat.completions.create(
        model=self.model, messages=messages, stream=stream
    )
    return response
```

**指数退避**: 第 1 次失败等 1s，第 2 次等 2s，第 3 次等 4s，第 4 次等 8s...

### Gemini 的特殊处理

```python
@backoff.on_exception(
    backoff.expo,
    (Exception),
    max_tries=5,
    max_time=300,
    giveup=lambda e: "AFC is enabled" not in str(e)  # 只对 AFC 限制重试
)
```

`giveup` 参数：如果错误不是 "AFC is enabled"（API 频率限制），直接放弃不重试。

### Agent 中的超时设置

```python
llm = ChatOpenAI(
    model=model_name,
    api_key=api_key,
    base_url=base_url,
    temperature=0.1,
    timeout=120,            # HTTP 连接超时 120 秒
    request_timeout=120     # 请求超时 120 秒
)
```

---

## 7.3 执行日志系统

**文件**: `Financial-MCP-Agent/src/utils/execution_logger.py`（351 行）

### ExecutionLogger 类

```python
class ExecutionLogger:
    def __init__(self, base_log_dir="logs"):
        self.execution_id = self._generate_execution_id()  # "20260329_143000_a1b2c3d4"
        self.execution_dir = self._create_execution_dir()
        self.start_time = time.time()
```

### 每次运行的目录结构

```
logs/
└── 20260329_143000_a1b2c3d4/         ← execution_id（时间戳+UUID）
    ├── execution_info.json            ← 执行元信息（环境变量、开始/结束时间）
    ├── EXECUTION_SUMMARY.md           ← 可读的执行摘要报告
    ├── agents/                        ← Agent 执行日志
    │   ├── fundamental_agent_execution.json
    │   ├── technical_agent_execution.json
    │   ├── value_agent_execution.json
    │   ├── news_agent_execution.json
    │   └── summary_agent_execution.json
    ├── llm_interactions/              ← LLM 交互详情
    │   ├── fundamental_agent_react_agent_xxxxx.json
    │   ├── fundamental_agent_react_agent_xxxxx.txt    ← 纯文本版
    │   └── ...
    ├── tools/                         ← 工具使用日志
    │   └── xxx_agent_tools.jsonl      ← JSONL 格式（一行一条）
    └── reports/                       ← 最终报告副本
        ├── final_report_info.json
        └── final_report.md
```

### 关键方法

| 方法 | 用途 | 调用时机 |
|------|------|----------|
| `log_agent_start(name, input)` | 记录 Agent 开始 | Agent 函数开头 |
| `log_agent_complete(name, output, time, success)` | 记录 Agent 完成 | Agent 函数结尾 |
| `log_llm_interaction(agent, type, input, output, config, time)` | 记录 LLM 调用 | ReAct/Summary 调用后 |
| `log_tool_usage(agent, tool, input, output, time)` | 记录工具使用 | 工具调用后 |
| `log_final_report(content, path)` | 记录最终报告 | Summary Agent 后 |
| `finalize_execution(success, error)` | 完成记录 | main.py 结尾 |

### 全局单例管理

```python
_execution_logger: Optional[ExecutionLogger] = None

def initialize_execution_logger(base_log_dir="logs"):
    global _execution_logger
    _execution_logger = ExecutionLogger(base_log_dir)
    return _execution_logger

def get_execution_logger():
    global _execution_logger
    if _execution_logger is None:
        _execution_logger = ExecutionLogger()
    return _execution_logger
```

- `main.py` 开头调用 `initialize_execution_logger()`
- 各 Agent 中调用 `get_execution_logger()` 获取同一个实例
- 所有日志写入同一个 execution_id 目录

### EXECUTION_SUMMARY.md 模板

```markdown
# 执行摘要报告

## 基本信息
- 执行ID: 20260329_143000_a1b2c3d4
- 总执行时间: 120.50 秒
- 执行状态: 成功

## Agent执行详情
- fundamental_agent: ✅ 成功 (耗时: 45.20s)
- technical_agent: ✅ 成功 (耗时: 38.10s)
- value_agent: ✅ 成功 (耗时: 42.30s)
- news_agent: ✅ 成功 (耗时: 55.80s)
- summary_agent: ✅ 成功 (耗时: 15.40s)
```

---

## 7.4 日志配置

**文件**: `Financial-MCP-Agent/src/utils/logging_config.py`

```python
def setup_logger(name):
    """设置模块级日志器"""
    logger = logging.getLogger(name)
    # 控制台处理器 + 格式化
    # 抑制第三方库噪音
    return logger
```

**main.py 中的噪音抑制** (第 37-44 行):
```python
logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("accelerate").setLevel(logging.ERROR)
logging.getLogger("torch").setLevel(logging.ERROR)
logging.getLogger("huggingface_hub").setLevel(logging.ERROR)
logging.getLogger("requests").setLevel(logging.ERROR)
logging.getLogger("urllib3").setLevel(logging.ERROR)
```

### 日志图标

```python
SUCCESS_ICON = "✅"
ERROR_ICON = "❌"
WAIT_ICON = "⏳"
```

用于控制台输出，视觉区分不同状态。

---

## 7.5 环境与依赖管理

### .env 配置

```
OPENAI_COMPATIBLE_API_KEY=sk-xxx
OPENAI_COMPATIBLE_BASE_URL=https://api.openai.com/v1
OPENAI_COMPATIBLE_MODEL=gpt-4
USE_LOCAL_MODEL=api
```

### .env 加载优先级

`main.py` 中两次加载 .env:
```python
# 第一次：在所有导入之前
load_dotenv(dotenv_path=os.path.join(..., "../.env"), override=True)

# 第二次：在配置区域
load_dotenv(override=True)
```

`override=True` 确保 .env 文件中的值覆盖系统环境变量。

### 依赖管理

**文件**: `requirements.txt`（根目录，统一管理两个模块）

关键依赖分类:
- **工作流**: `langgraph`, `langchain`, `langchain-openai`
- **MCP**: `langchain-mcp-adapters`, `mcp`
- **数据**: `baostock`, `pandas`
- **LLM**: `openai`, `google-genai`
- **工程**: `backoff`, `python-dotenv`

---

## 关键收获

| 内容 | 收获 |
|------|------|
| LLM 工厂 | ABC 基类 + 双实现 + 自动选择工厂 |
| 重试机制 | `@backoff.on_exception` 指数退避 |
| 执行日志 | 每次运行独立目录，JSON 结构化 + Markdown 摘要 |
| 全局单例 | `initialize_execution_logger` + `get_execution_logger` |
| 噪音抑制 | 第三方库日志级别设为 ERROR |

## 思考题

1. `LLMClientFactory` 和 Agent 中直接使用 `ChatOpenAI` 有什么关系？是否存在冗余？
2. `ExecutionLogger` 用文件系统存储日志。如果系统部署为 Web 服务，需要处理并发请求，这个设计还合适吗？
3. 每次运行创建一个新目录，长时间运行后 `logs/` 会积累大量目录。有什么管理策略？
