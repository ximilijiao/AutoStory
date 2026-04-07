from datetime import datetime
from typing import Dict, Any

from src.database.data import WorldKnowledgeBase
from src.graph.builder import build_story_brain_graph


class ChroniclerSystem:
    """Chronicler 完整系统"""

    def __init__(self):
        self.story_brain_graph = build_story_brain_graph()
        self.world_kb = None

    def create_new_story(self, user_idea: str) -> Dict[str, Any]:
        """创建新故事 - 完整的端到端流程"""

        print("🚀 启动 Chronicler 故事创作系统...")

        # 1. 运行故事大脑
        initial_state = {
            "user_idea": user_idea,
            "creative_brief": None,
            "story_blueprint": None,
            "character_arcs": None,
            "tension_curve": None,
            "next_step": "create_creative_brief"
        }

        story_brain_result = self.story_brain_graph.invoke(initial_state)

        # 2. 初始化世界知识库
        self.world_kb = WorldKnowledgeBase(f"story_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        self.world_kb.initialize_from_story_brain(story_brain_result)

        # 3. 返回完整结果
        return {
            "story_brain_output": story_brain_result,
            "world_kb_summary": self.world_kb.export_schema(),
            "world_kb": self.world_kb
        }

    def load_existing_story(self, db_path: str) -> Dict[str, Any]:
        """加载已有的故事知识库"""

        print(f"📂 正在加载知识库: {db_path}")

        try:
            # 1. 加载世界知识库
            self.world_kb = WorldKnowledgeBase(db_path)
            # 从数据库中查找故事大纲
            story_brain_result = self.world_kb.find_story_outline()
            # 2. 导出知识库概要
            kb_summary = self.world_kb.export_schema()

            # 3. 返回结果
            return {
                "story_brain_output":story_brain_result,
                "world_kb_summary": kb_summary,
                "world_kb": self.world_kb
            }

        except Exception as e:
            print(f"❌ 加载知识库失败: {str(e)}")
            raise

    def get_world_kb(self) -> WorldKnowledgeBase:
        """获取世界知识库实例"""
        return self.world_kb

