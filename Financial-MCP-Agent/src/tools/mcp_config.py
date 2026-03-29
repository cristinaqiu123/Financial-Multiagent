"""
MCP服务器配置模块 - 包含连接A股MCP服务器的配置信息
"""
from pathlib import Path

# 以本文件为锚点：Financial-MCP-Agent/src/tools/mcp_config.py → 项目根目录
_FINANCIAL_MCP_AGENT_ROOT = Path(__file__).resolve().parent.parent.parent
# 与 Financial-MCP-Agent 同级的 MCP 服务入口（同一工作区下的兄弟目录）
_MCP_SERVER_SCRIPT = (
    _FINANCIAL_MCP_AGENT_ROOT.parent
    / "a-share-mcp-is-just-i-need"
    / "mcp_server.py"
)

# mcp_config.py 正确配置（只保留必要参数，删掉多余嵌套）
SERVER_CONFIGS = {
    "a_share_mcp_v2": {
        "command": "python",
        "args": [str(_MCP_SERVER_SCRIPT.resolve())],
        "transport": "stdio"
    }
}
