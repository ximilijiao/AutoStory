# Copyright (c) 2025 Bytedance Ltd. and/or its affiliates
# SPDX-License-Identifier: MIT
from typing import Any, Dict

from langgraph.constants import END
from langgraph.graph import StateGraph

from src.graph.node.context_node import context_assembler_node, prompt_optimizer_node, content_generator_node, \
    quality_evaluator_node, revision_decider_node, iterative_optimizer_node
from src.graph.node.nodes import create_creative_brief_node, generate_story_blueprint_node, generate_character_arcs_node, \
    generate_tension_curve_node
from src.graph.types import StoryBrainState, WritingEngineState


# def _build_base_graph():
#
#     # 创建流程图
#
#     # 编译图
#     return workflow
#
#
# def build_graph_with_memory():
#     """Build and return the agent workflow graph with memory."""
#     # use persistent memory to save conversation history
#     # build state graph
#     builder = _build_base_graph()
#     return builder.compile(checkpointer=memory)


# def build_graph():
#     """Build and return the agent workflow graph without memory."""
#     # build state graph
#     builder = _build_base_graph()
#     return builder.compile()


# graph = build_graph()
# graph.invoke({'messages':[HumanMessage('帮我预约一个会议')]})
def build_story_brain_graph():
    """构建故事大脑的 LangGraph 工作流"""

    # 创建图 builder
    builder = StateGraph(StoryBrainState)

    # 添加节点
    builder.add_node("create_creative_brief", create_creative_brief_node)
    builder.add_node("generate_story_blueprint", generate_story_blueprint_node)
    builder.add_node("generate_character_arcs", generate_character_arcs_node)
    builder.add_node("generate_tension_curve", generate_tension_curve_node)

    # 设置入口点
    builder.set_entry_point("create_creative_brief")

    # 添加边（根据 next_step 动态路由）
    def route_next_step(state: StoryBrainState):
        return state["next_step"]

    builder.add_conditional_edges(
        "create_creative_brief",
        route_next_step,
        {
            "generate_story_blueprint": "generate_story_blueprint",
            END: END
        }
    )

    builder.add_conditional_edges(
        "generate_story_blueprint",
        route_next_step,
        {
            "generate_character_arcs": "generate_character_arcs",
            END: END
        }
    )

    builder.add_conditional_edges(
        "generate_character_arcs",
        route_next_step,
        {
            "generate_tension_curve": "generate_tension_curve",
            END: END
        }
    )

    builder.add_conditional_edges(
        "generate_tension_curve",
        route_next_step,
        {
            "finalize_output": END,
            END: END
        }
    )

    # 编译图
    graph = builder.compile()
    return graph

def build_writing_engine_graph():
    """构建创作引擎的 LangGraph 工作流"""

    builder = StateGraph(WritingEngineState)

    # 添加所有节点
    builder.add_node("context_assembler", context_assembler_node)
    builder.add_node("prompt_optimizer", prompt_optimizer_node)
    builder.add_node("content_generator", content_generator_node)
    builder.add_node("quality_evaluator", quality_evaluator_node)
    builder.add_node("revision_decider", revision_decider_node)
    builder.add_node("iterative_optimizer", iterative_optimizer_node)

    builder.set_entry_point("context_assembler")

    # 定义条件路由
    def route_by_next_step(state: WritingEngineState):
        return state["next_step"]

    # 主要工作流
    builder.add_edge("context_assembler", "prompt_optimizer")
    builder.add_edge("prompt_optimizer", "content_generator")
    builder.add_edge("content_generator", "quality_evaluator")
    builder.add_edge("quality_evaluator", "revision_decider")

    # 条件分支
    builder.add_conditional_edges(
        "revision_decider",
        route_by_next_step,
        {
            "finalize_output": END,
            "prompt_optimizer": "iterative_optimizer",
            "content_generator": "content_generator"
        }
    )

    builder.add_edge("iterative_optimizer", "content_generator")

    return builder.compile()

# 创作引擎封装类
class WritingEngine:
    """创作引擎 - 自动提示词优化的智能写作系统"""

    def __init__(self):
        self.graph = build_writing_engine_graph()

    def write_chapter(self, chapter_number: int, world_kb: Any) -> Dict[str, Any]:
        """生成指定章节的内容"""

        print(f"\n🎬 开始创作第{chapter_number}章...")

        initial_state = {
            "target_chapter": chapter_number,
            "world_kb": world_kb,
            "context_data": None,
            "prompt_strategy": None,
            "generated_content": None,
            "quality_score": None,
            "revision_feedback": None,
            "next_step": "context_assembler",
            "iteration_count": 0
        }

        # 执行创作流程
        final_state = self.graph.invoke(initial_state)

        print(f"✅ 第{chapter_number}章创作完成!")
        print(f"   最终质量评分: {final_state.get('quality_score', 'N/A')}/100")
        print(f"   迭代次数: {final_state.get('iteration_count', 0)}")

        return final_state

