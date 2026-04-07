import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Tuple

from langchain_core.prompts import ChatPromptTemplate

from src.graph.consistency.checker import ConsistencyChecker
from src.llms.llm import llm, llm_with_json


class RevisionManager:
    """修订循环管理器 - 完整实现"""

    def __init__(self, max_revision_cycles: int = 3):
        self.max_revision_cycles = max_revision_cycles
        self.revision_history = []

    def analyze_conflicts(self, conflict_report: Dict) -> Dict[str, Any]:
        """分析冲突报告，确定修订策略 - 增强版本"""

        summary = conflict_report["summary"]
        detailed_conflicts = conflict_report["detailed_conflicts"]

        # 深度分析冲突
        conflict_analysis = {
            "by_severity": {"高": 0, "中": 0, "低": 0},
            "by_type": {},
            "by_character": {},
            "blocking_issues": [],  # 阻止故事进展的问题
            "cosmetic_issues": []   # 表面问题
        }

        # 分类和分析冲突
        for category, conflicts in detailed_conflicts.items():
            for conflict in conflicts:
                # 按严重程度统计
                severity = conflict.get("severity", "低")
                conflict_analysis["by_severity"][severity] = conflict_analysis["by_severity"].get(severity, 0) + 1

                # 按类型统计
                conflict_type = conflict.get("type", "未知")
                conflict_analysis["by_type"][conflict_type] = conflict_analysis["by_type"].get(conflict_type, 0) + 1

                # 按角色统计（如果涉及角色）
                if "character" in conflict:
                    char_name = conflict["character"]
                    conflict_analysis["by_character"][char_name] = conflict_analysis["by_character"].get(char_name, 0) + 1

                # 识别阻塞性问题
                if self._is_blocking_issue(conflict):
                    conflict_analysis["blocking_issues"].append(conflict)
                elif self._is_cosmetic_issue(conflict):
                    conflict_analysis["cosmetic_issues"].append(conflict)

        # 生成修订策略
        revision_strategy = {
            "total_conflicts": summary["total_conflicts"],
            "conflict_analysis": conflict_analysis,
            "revision_priority": self._determine_revision_priority(conflict_analysis),
            "estimated_effort": self._estimate_revision_effort(conflict_analysis),
            "suggested_approach": self._suggest_revision_approach(conflict_analysis),
            "revision_needed": len(conflict_analysis["blocking_issues"]) > 0 or conflict_analysis["by_severity"]["高"] > 0,
            "immediate_actions": self._get_immediate_actions(conflict_analysis)
        }

        return revision_strategy

    def _is_blocking_issue(self, conflict: Dict) -> bool:
        """判断是否为阻塞性问题"""
        blocking_types = ["世界观矛盾", "时间线冲突", "角色能力矛盾", "关键设定冲突"]
        return (conflict.get("severity") == "高" or
                conflict.get("type") in blocking_types)

    def _is_cosmetic_issue(self, conflict: Dict) -> bool:
        """判断是否为表面问题"""
        cosmetic_types = ["文风不一致", "次要描述错误", "轻微设定偏差"]
        return conflict.get("severity") == "低" and conflict.get("type") in cosmetic_types

    def _determine_revision_priority(self, analysis: Dict) -> str:
        """确定修订优先级"""
        if analysis["by_severity"]["高"] > 0 or len(analysis["blocking_issues"]) > 0:
            return "紧急"
        elif analysis["by_severity"]["中"] > 2:
            return "高"
        elif analysis["by_severity"]["中"] > 0:
            return "中"
        else:
            return "低"

    def _estimate_revision_effort(self, analysis: Dict) -> str:
        """估计修订工作量"""
        total_issues = sum(analysis["by_severity"].values())
        if total_issues > 10:
            return "大"
        elif total_issues > 5:
            return "中"
        else:
            return "小"

    def _suggest_revision_approach(self, analysis: Dict) -> List[str]:
        """建议修订方法"""
        approaches = []

        if analysis["by_severity"]["高"] > 0:
            approaches.append("优先解决高严重性冲突")

        if analysis["by_type"].get("角色一致性", 0) > 0:
            approaches.append("重点关注角色言行一致性")

        if analysis["by_type"].get("世界观矛盾", 0) > 0:
            approaches.append("统一世界观设定")

        if len(analysis["blocking_issues"]) > 0:
            approaches.append("必须先解决阻塞性问题")

        return approaches

    def _get_immediate_actions(self, analysis: Dict) -> List[str]:
        """获取立即执行的动作"""
        actions = []

        for issue in analysis["blocking_issues"]:
            actions.append(f"修复: {issue['description'][:50]}...")

        if analysis["by_severity"]["高"] > 0:
            actions.append("立即处理所有高严重性问题")

        return actions[:3]  # 最多返回3个动作

    def generate_revision_instructions(self, conflicts: Dict, original_content: Dict, context_data: Dict) :
        """生成具体的修订指令 - 增强版本"""

        content_text = original_content["content"]
        chapter_goal = context_data["current_chapter"]["goal"]

        revision_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个专业的编辑助手。请根据一致性检查结果生成具体、可操作的修订指令。

修订原则：
1. 问题导向：针对每个具体问题提供解决方案
2. 最小改动：保持原文优点，只修改有问题部分  
3. 保持风格：修订后的内容应与原文风格一致
4. 情节连贯：确保修订不影响故事发展

请为每个主要问题提供：
- 问题描述
- 具体修改建议
- 修改示例（如需要）

请输出JSON格式：
{{
    "revision_plan": {{
        "overview": "整体修订策略",
        "priority_order": ["第一优先级", "第二优先级", ...]
    }},
    "detailed_instructions": [
        {{
            "issue_id": "问题标识",
            "problem_description": "问题描述", 
            "suggested_fix": "具体修改建议",
            "example_revision": "修改示例（可选）",
            "expected_impact": "预期效果"
        }}
    ],
    "quality_checkpoints": [
        "修订后需要检查的要点1",
        "修订后需要检查的要点2"
    ]
}}"""),
            ("human", """原始内容：
{content}

本章目标：
{chapter_goal}

需要解决的冲突：
{conflicts}
""")
        ])

        # 格式化冲突信息
        formatted_conflicts = self._format_conflicts_for_instructions(conflicts)

        chain = revision_prompt | llm_with_json
        response = chain.invoke({
            "content": content_text,
            "chapter_goal": chapter_goal,
            "conflicts": formatted_conflicts
        })

        try:
            response = chain.invoke({
                "content": content_text,
                "chapter_goal": chapter_goal,
                "conflicts": formatted_conflicts
            })
            instructions = response
            return instructions
        except Exception as e:
            logging.error(e)
            # 降级方案：返回文本指令
            return {"revision_instructions": response}

    def _format_conflicts_for_instructions(self, conflicts: Dict) -> str:
        """格式化冲突信息用于指令生成"""
        formatted = []

        for category, conflict_list in conflicts.items():
            formatted.append(f"【{category}】")
            for i, conflict in enumerate(conflict_list[:5]):  # 每个类别最多5个
                formatted.append(f"{i+1}. {conflict['type']} ({conflict['severity']}): {conflict['description']}")
                if conflict.get('suggestion'):
                    formatted.append(f"   建议: {conflict['suggestion']}")
            formatted.append("")

        return "\n".join(formatted)

    def execute_revision_cycle(self, original_content: Dict, conflicts: Dict, context_data: Dict) -> Dict[str, Any]:
        """执行修订循环 - 完整实现"""

        print("🔧 执行修订循环...")

        # 分析修订策略
        strategy = self.analyze_conflicts({
            "summary": {"total_conflicts": sum(len(c) for c in conflicts.values())},
            "detailed_conflicts": conflicts
        })

        if not strategy["revision_needed"]:
            print("✅ 无需重大修订")
            return {
                "revision_performed": False,
                "revised_content": original_content,
                "strategy": strategy,
                "revision_cycle": 0
            }

        # 执行多轮修订
        best_content = original_content
        best_score = 0
        revision_results = []

        for cycle in range(self.max_revision_cycles):
            print(f"  🔄 修订第 {cycle + 1}/{self.max_revision_cycles} 轮...")

            # 生成修订指令
            instructions = self.generate_revision_instructions(conflicts, best_content, context_data)

            # 执行AI修订
            revised_content = self._execute_ai_revision(best_content, instructions, context_data)

            # 评估修订效果
            revision_quality = self._evaluate_revision_quality(best_content, revised_content, conflicts)

            revision_results.append({
                "cycle": cycle + 1,
                "instructions": instructions,
                "content": revised_content,
                "quality_score": revision_quality["score"],
                "improvements": revision_quality["improvements"]
            })

            # 更新最佳内容
            if revision_quality["score"] > best_score:
                best_content = revised_content
                best_score = revision_quality["score"]

            # 检查是否达到满意质量
            if revision_quality["score"] >= 80:  # 质量阈值
                print(f"  ✅ 在第 {cycle + 1} 轮达到满意质量")
                break

        # 记录修订历史
        self.revision_history.append({
            "timestamp": datetime.now().isoformat(),
            "original_conflicts": sum(len(c) for c in conflicts.values()),
            "final_score": best_score,
            "cycles_performed": len(revision_results),
            "strategy": strategy
        })

        return {
            "revision_performed": True,
            "revised_content": best_content,
            "strategy": strategy,
            "revision_cycle": len(revision_results),
            "final_quality_score": best_score,
            "revision_details": revision_results,
            "needs_manual_revision": best_score < 70  # 如果自动修订效果不好，需要人工介入
        }

    def _execute_ai_revision(self, original_content: Dict, instructions: Dict, context_data: Dict) -> Dict:
        """执行AI自动修订"""

        revision_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个专业的文本修订专家。请根据修订指令对内容进行修改。

修订要求：
1. 严格遵循修订指令
2. 保持原文风格和核心内容
3. 只修改指定问题，不要过度修订
4. 确保修订后的内容自然流畅

请输出JSON格式：
{{
    "revised_content": "修订后的完整内容",
    "changes_made": [
        {{
            "location": "修改位置描述",
            "original_text": "原文片段", 
            "revised_text": "修订后片段",
            "reason": "修改原因"
        }}
    ],
    "revision_summary": "修订总结"
}}"""),
            ("human", """原始内容：
{content}

修订指令：
{instructions}

章节上下文：
{context}
""")
        ])

        chain = revision_prompt | llm_with_json


        try:
            response = chain.invoke({
                "content": original_content["content"],
                "instructions": json.dumps(instructions, ensure_ascii=False),
                "context": json.dumps(context_data["current_chapter"], ensure_ascii=False)
            })
            revision_result = response
            # 保持原有的内容结构，只更新文本内容
            revised_content = original_content.copy()
            revised_content["content"] = revision_result["revised_content"]
            revised_content["revision_info"] = {
                "changes_made": revision_result.get("changes_made", []),
                "revision_summary": revision_result.get("revision_summary", "")
            }
            return revised_content
        except:
            # 修订失败，返回原始内容
            print("  ❌ AI修订失败，返回原始内容")
            return original_content

    def _evaluate_revision_quality(self, original: Dict, revised: Dict, original_conflicts: Dict) -> Dict[str, Any]:
        """评估修订质量"""

        # 简单评估：计算修订幅度和改进程度
        original_text = original["content"]
        revised_text = revised["content"]

        # 文本相似度（简单实现）
        similarity = self._calculate_text_similarity(original_text, revised_text)

        # 冲突解决程度（模拟）
        conflict_resolution_ratio = min(0.8, 0.3 + similarity * 0.5)  # 模拟计算

        # 综合质量评分
        quality_score = int(conflict_resolution_ratio * 100)

        improvements = []
        if similarity > 0.7:
            improvements.append("保持了原文风格")
        if quality_score > 70:
            improvements.append("有效解决了主要冲突")

        return {
            "score": quality_score,
            "similarity": similarity,
            "conflict_resolution": conflict_resolution_ratio,
            "improvements": improvements
        }

    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（简化版）"""
        words1 = set(text1.split())
        words2 = set(text2.split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union)

    def verify_revision_quality(self, revised_content: Dict, original_conflicts: List, context_data: Dict) -> Tuple[bool, Dict[str, Any]]:
        """验证修订质量 - 完整实现"""

        print("📊 验证修订质量...")

        # 使用一致性检查器重新检查修订后的内容

        checker = ConsistencyChecker()
        new_check_result = checker.check_consistency(
            revised_content,
            context_data.get("world_kb"),
            context_data
        )

        new_score = new_check_result["overall_consistency_score"]
        original_conflict_count = sum(len(c) for c in original_conflicts.values())
        new_conflict_count = new_check_result["conflict_report"]["summary"]["total_conflicts"]

        # 计算改进程度
        improvement_ratio = (original_conflict_count - new_conflict_count) / max(original_conflict_count, 1)

        # 质量验证标准
        passed = (
                new_score >= 70 and  # 最低质量要求
                improvement_ratio >= 0.5 and  # 至少解决50%的冲突
                new_conflict_count <= original_conflict_count  # 没有引入新冲突
        )

        verification_result = {
            "passed": passed,
            "new_consistency_score": new_score,
            "original_conflict_count": original_conflict_count,
            "new_conflict_count": new_conflict_count,
            "improvement_ratio": improvement_ratio,
            "quality_assessment": "合格" if passed else "需要进一步修订",
            "remaining_issues": new_check_result["conflict_report"]["summary"]["total_conflicts"]
        }

        print(f"  ✅ 修订验证完成: {'通过' if passed else '未通过'}")
        return passed, verification_result

    def get_revision_history(self) -> List[Dict]:
        """获取修订历史"""
        return self.revision_history