from typing import TypedDict, Sequence, Dict, Any, Annotated
from langchain_core.messages import BaseMessage
import operator


def merge_dicts(d1: Dict[str, Any], d2: Dict[str, Any]) -> Dict[str, Any]:
    """Merge two dictionaries, d2 values overwrite d1."""
    return {**d1, **d2}

# 定义智能体状态字典
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]  # 消息序列，使用 operator.add 合并
    data: Annotated[Dict[str, Any], merge_dicts]  # 数据字典，使用 merge_dicts 合并
    metadata: Annotated[Dict[str, Any], merge_dicts]  # 元数据字典，使用 merge_dicts 合并
    # Potentially add a field for the initial user query if it needs to be passed around
    # user_query: str
