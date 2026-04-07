import os
from datetime import datetime
from typing import Dict, Any

from src.manager.flow import NarrativeFlowManager


class ChroniclerCompleteSystem:
    """Chronicler 完整系统 - 集成所有模块"""

    def __init__(self, output_dir: str = "chronicler_output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

        # 初始化叙事流管理器（总控制器）
        self.narrative_manager = NarrativeFlowManager()

        self.workflow_history = []

    def create_new_novel(self, user_idea: str, total_chapters: int = 5,db_path = "") -> Dict[str, Any]:
        """创建新小说 - 端到端的完整流程"""

        print("📖 启动 Chronicler 完整小说创作系统...")
        print("=" * 60)

        # 1. 系统初始化
        init_result = self.narrative_manager.initialize_system(user_idea,db_path)
        if init_result["status"] == "error":
            return {"status": "error", "message": init_result["message"]}

        # 2. 批量创作章节
        print(f"\n🎬 开始批量创作 {total_chapters} 章...")
        chapter_results = self.narrative_manager.batch_execute_chapters(1, total_chapters)

        # 3. 生成综合报告
        final_report = self._generate_comprehensive_report(chapter_results, user_idea, total_chapters)

        print("\n🎉 小说创作流程完成！")
        print(f"📁 输出目录: {self.output_dir}")

        return {
            "status": "success",
            "chapter_results": chapter_results,
            "final_report": final_report,
            "system_status": self.narrative_manager.get_system_status()
        }
    def continue_creation(self, start_chapter: int, end_chapter: int,db_path = "") -> Dict[str, Any]:
        """继续创作更多章节"""
        print("📖 启动 Chronicler 完整小说创作系统...")
        print("=" * 60)

        # 1. 系统初始化
        init_result = self.narrative_manager.initialize_system(db_path=db_path)
        if init_result["status"] == "error":
            return {"status": "error", "message": init_result["message"]}
            # 2. 批量创作章节
        print(f"\n🎬 开始继续从创作 {start_chapter} 章...")
        chapter_results = self.narrative_manager.batch_execute_chapters(start_chapter, end_chapter)
        # 3. 生成综合报告
        final_report = self._generate_comprehensive_report(chapter_results, "", end_chapter)

        print("\n🎉 小说创作流程完成！")
        print(f"📁 输出目录: {self.output_dir}")
        return {
            "status": "success",
            "chapter_results": chapter_results,
            "final_report": final_report,
            "system_status": self.narrative_manager.get_system_status()
        }



    def _generate_comprehensive_report(self, chapter_results: Dict, user_idea: str, total_chapters: int) -> str:
            """生成综合报告"""

            successful_chapters = [k for k, v in chapter_results.items() if v.get("status") != "error"]
            consistency_scores = [v.get("final_consistency_score", 0) for v in chapter_results.values() if v.get("status") != "error"]

            if consistency_scores:
                avg_consistency = sum(consistency_scores) / len(consistency_scores)
            else:
                avg_consistency = 0

            report_content = f"""
    # Chronicler AI 小说创作系统 - 完整报告
    
    **创作想法**: {user_idea}
    **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    **目标章节**: {total_chapters}
    **完成章节**: {len(successful_chapters)}
    **平均一致性评分**: {avg_consistency:.1f}/100
    
    ## 系统概览
    
    这是一个基于 LangGraph 的智能小说创作系统，包含：
    
    ### ✅ 已实现功能
    - 🧠 故事大脑 - 宏观故事规划
    - ✍️ 创作引擎 - 智能章节生成  
    - 🔍 一致性检查器 - 内容质量保障
    - 🗃️ 世界知识库 - 结构化数据管理
    - 🔄 叙事流管理器 - 系统总控制
    
    ### 🚧 待开发功能
    - 完整的知识库动态更新
    - 自动修订循环执行
    - 复杂的人工反馈处理
    - 高级错误恢复机制
    
    ## 章节创作详情
    
    | 章节 | 状态 | 一致性评分 | 是否需要修订 | 备注 |
    |------|------|------------|--------------|------|
    """

            for chap_num in range(1, total_chapters + 1):
                result = chapter_results.get(chap_num, {})

                if result.get("status") == "error":
                    status = "❌ 失败"
                    score = "N/A"
                    revision = "N/A"
                    note = result.get("error", "未知错误")
                else:
                    status = "✅ 完成"
                    score = f"{result.get('final_consistency_score', 'N/A')}/100"
                    revision = "是" if result.get("needed_revision") else "否"
                    note = "需要人工修订" if result.get("revision_result", {}).get("needs_manual_revision") else "自动完成"

                report_content += f"| 第{chap_num}章 | {status} | {score} | {revision} | {note} |\n"

            # 保存报告
            report_path = f"{self.output_dir}/完整创作报告.md"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report_content)

            print(f"📊 完整报告已保存: {report_path}")
            return report_path

