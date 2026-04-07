from datetime import datetime
from typing import Dict, Any

from src.graph.consistency.node import build_consistency_checker_graph


class ConsistencyChecker:
    """一致性检查器 - 确保内容与世界知识库保持一致"""

    def __init__(self):
        self.graph = build_consistency_checker_graph()

    def check_consistency(self,
                          generated_content: Dict[str, Any],
                          world_kb: Any,
                          context_data: Dict[str, Any]) -> Dict[str, Any]:
        """检查生成内容的一致性"""

        print("🔄 启动一致性检查...")

        initial_state = {
            "generated_content": generated_content,
            "world_kb": world_kb,
            "context_data": context_data,
            "extracted_facts": None,
            "knowledge_base_conflicts": None,
            "character_consistency_issues": None,
            "setting_conflicts": None,
            "overall_consistency_score": None,
            "conflict_report": None,
            "next_step": "fact_extractor"
        }

        # 执行检查流程
        final_state = self.graph.invoke(initial_state)

        report = final_state["conflict_report"]
        score = final_state["overall_consistency_score"]

        print(f"✅ 一致性检查完成!")
        print(f"   总体评分: {score}/100 - {report['summary']['consistency_level']}")
        print(f"   冲突总数: {report['summary']['total_conflicts']}")

        return final_state

    def generate_markdown_report(self, check_result: Dict[str, Any], output_path: str = "consistency_report.md"):
        """生成Markdown格式的检查报告"""

        report = check_result["conflict_report"]

        markdown_content = [
            "# 一致性检查报告",
            "",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 检查摘要",
            f"- 总体一致性评分: **{report['summary']['overall_consistency_score']}/100**",
            f"- 一致性等级: **{report['summary']['consistency_level']}**",
            f"- 总冲突数量: **{report['summary']['total_conflicts']}**",
            "",
            f"- 知识库冲突: {report['summary']['knowledge_base_conflicts']}",
            f"- 角色一致性issue: {report['summary']['character_consistency_issues']}",
            f"- 设定冲突: {report['summary']['setting_conflicts']}",
            "",
            "## 修复建议",
        ]

        for recommendation in report['recommendations']:
            markdown_content.append(f"- {recommendation}")

        # 添加详细冲突（如果存在）
        if report['summary']['total_conflicts'] > 0:
            markdown_content.extend([
                "",
                "## 详细冲突列表",
                ""
            ])

            # 知识库冲突
            if report['detailed_conflicts']['knowledge_base']:
                markdown_content.extend([
                    "### 知识库冲突",
                    ""
                ])
                for conflict in report['detailed_conflicts']['knowledge_base']:
                    markdown_content.extend([
                        f"**{conflict['type']}** ({conflict['severity']})",
                        f"- 描述: {conflict['description']}",
                        f"- 建议: {conflict['suggestion']}",
                        ""
                    ])

            # 角色一致性issue
            if report['detailed_conflicts']['character_consistency']:
                markdown_content.extend([
                    "### 角色一致性issue",
                    ""
                ])
                for issue in report['detailed_conflicts']['character_consistency']:
                    markdown_content.extend([
                        f"**角色: {issue['character']} - {issue['type']}** ({issue['severity']})",
                        f"- 描述: {issue['description']}",
                        f"- 证据: {issue['evidence']}",
                        f"- 建议: {issue['suggestion']}",
                        ""
                    ])

        # 保存文件
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(markdown_content))

        print(f"📄 检查报告已保存: {output_path}")
        return output_path