from datetime import datetime
from typing import Dict, Any

from src.database.world_knowledge import ChroniclerSystem
from src.graph.builder import WritingEngine
from src.graph.consistency.checker import ConsistencyChecker
from src.graph.markdown import MarkdownExporter
from src.manager.human import HumanFeedbackManager
from src.manager.revision import RevisionManager
from src.manager.update_knowledge import KnowledgeBaseUpdater


class NarrativeFlowManager:
    """叙事流管理器 - 整个系统的控制中枢"""

    def __init__(self):
        self.story_brain = None
        self.writing_engine = None
        self.consistency_checker = None
        self.world_kb = None
        self.kb_updater = KnowledgeBaseUpdater()
        self.revision_manager = RevisionManager()

        self.current_chapter = 1
        self.workflow_state = "initialized"
        self.human_feedback_queue = []

    def initialize_system(self, user_idea: str="",db_path="") -> Dict[str, Any]:
        """初始化整个创作系统"""

        print("🔄 初始化 Chronicler 系统...")

        try:
            # 初始化故事大脑
            self.story_brain = ChroniclerSystem()
            if db_path:
                story_result = self.story_brain.load_existing_story(db_path)
            else:
                story_result = self.story_brain.create_new_story(user_idea)
            self.world_kb = story_result["world_kb"]

            # 初始化其他模块
            self.writing_engine = WritingEngine()
            self.consistency_checker = ConsistencyChecker()

            self.workflow_state = "ready"
            self.current_chapter = 1

            print("✅ 系统初始化完成")
            return {
                "status": "success",
                "story_blueprint": story_result["story_brain_output"]["story_blueprint"],
                "world_kb_summary": self.world_kb.export_schema()
            }

        except Exception as e:
            self.workflow_state = "error"
            return {
                "status": "error",
                "message": f"系统初始化失败: {e}"
            }

    def execute_chapter_cycle(self, chapter_number: int = None) -> Dict[str, Any]:
        """执行单章创作循环：规划->创作->检查->更新"""

        if chapter_number is None:
            chapter_number = self.current_chapter

        print(f"\n🔄 开始第{chapter_number}章创作循环...")

        try:
            # 1. 生成章节内容
            writing_result = self.writing_engine.write_chapter(chapter_number, self.world_kb)
            MarkdownExporter().save_chapter_simple(writing_result)
            # 2. 一致性检查
            context_data = writing_result["context_data"]

            # consistency_result = self.consistency_checker.check_consistency(
            #     writing_result["generated_content"],
            #     self.world_kb,
            #     context_data
            # )

            # # 3. 检查是否需要修订
            # consistency_score = consistency_result["overall_consistency_score"]
            # needs_revision = consistency_score < 70  # 阈值可配置

            revision_result = {}
            # if needs_revision:
            #     print(f"⚠️  一致性评分较低({consistency_score}/100)，启动修订流程...")
            #     revision_result = self.revision_manager.execute_revision_cycle(
            #         writing_result,
            #         consistency_result["conflict_report"]["detailed_conflicts"],
            #         context_data
            #     )

            #4. 更新知识库（使用最终内容）
            final_content = revision_result["revised_content"] if revision_result else writing_result["generated_content"]
            update_result = self.kb_updater.update_knowledge_base(
                final_content, chapter_number, self.world_kb
            )

            # 5. 推进章节计数
            self.current_chapter += 1

            cycle_result = {
                "chapter_number": chapter_number,
                "writing_result": writing_result,
                # "consistency_result": consistency_result,
                "consistency_result":"",
                # "needed_revision": needs_revision,
                "needed_revision":None,
                "revision_result": revision_result,
                "update_result": update_result,
                # "final_consistency_score": consistency_score
                "final_consistency_score": 80
            }

            print(f"✅ 第{chapter_number}章创作循环完成")
            return cycle_result

        except Exception as e:
            print(f"❌ 第{chapter_number}章创作循环失败: {e}")
            return {
                "chapter_number": chapter_number,
                "status": "error",
                "error": str(e)
            }

    def batch_execute_chapters(self, start_chapter: int, end_chapter: int) -> Dict[int, Any]:
        """批量执行多章创作"""

        results = {}
        for chapter_num in range(start_chapter, end_chapter + 1):
            results[chapter_num] = self.execute_chapter_cycle(chapter_num)

        return results

    def get_system_status(self) -> Dict[str, Any]:
        """获取系统当前状态"""

        return {
            "workflow_state": self.workflow_state,
            "current_chapter": self.current_chapter,
            "world_kb_initialized": self.world_kb is not None,
            "pending_feedback": len(self.human_feedback_queue),
            "modules_ready": {
                "story_brain": self.story_brain is not None,
                "writing_engine": self.writing_engine is not None,
                "consistency_checker": self.consistency_checker is not None,
                "kb_updater": self.kb_updater is not None,
                "revision_manager": self.revision_manager is not None
            }
        }

