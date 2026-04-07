from typing import Optional, Dict, Any, List

from typing_extensions import TypedDict

from src.database.data import WorldKnowledgeBase


class StoryBrainState(TypedDict):
    # 输入
    user_idea: str
    # 每个节点的输出
    creative_brief: Optional[Dict[str, Any]]
    story_blueprint: Optional[Dict[str, Any]]
    character_arcs: Optional[Dict[str, Any]]
    tension_curve: Optional[List[Dict[str, Any]]]
    # 世界知识库
    world_kb: Optional[WorldKnowledgeBase]
    world_initialized: bool
    # 控制流
    next_step: str


# 定义创作引擎状态
class WritingEngineState(TypedDict):
    # 输入
    target_chapter: int
    world_kb: Any
    # 节点输出
    context_data: Optional[Dict[str, Any]]
    prompt_strategy: Optional[Dict[str, Any]]
    generated_content: Optional[Dict[str, Any]]
    quality_score: Optional[float]
    quality_evaluation: Optional[Dict[str, Any]]
    revision_feedback: Optional[str]
    user_idea: Optional[str]
    # 控制流
    next_step: str
    iteration_count: int
