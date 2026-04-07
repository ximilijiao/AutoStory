from typing import Dict, Any, List, Optional, Tuple, TypedDict
from langgraph.graph import StateGraph, END
import json
import re

# 定义一致性检查器状态
class ConsistencyCheckState(TypedDict):
    # 输入
    generated_content: Dict[str, Any]
    world_kb: Any
    context_data: Dict[str, Any]
    # 节点输出
    extracted_facts: Optional[List[Dict[str, Any]]]
    knowledge_base_conflicts: Optional[List[Dict[str, Any]]]
    character_consistency_issues: Optional[List[Dict[str, Any]]]
    setting_conflicts: Optional[List[Dict[str, Any]]]
    overall_consistency_score: Optional[float]
    conflict_report: Optional[Dict[str, Any]]
    # 控制流
    next_step: str