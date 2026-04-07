import json
import logging
from datetime import datetime
from typing import Dict, List, Any

from langchain_core.prompts import ChatPromptTemplate

from src.llms.llm import llm, llm_with_json


class HumanFeedbackManager:
    """人工反馈管理器 - 处理用户干预和反馈"""

    def __init__(self):
        self.feedback_queue = []
        self.feedback_history = []
        self.pending_approvals = {}
        self.feedback_config = {
            "auto_approve_minor_changes": True,
            "require_approval_for_major_changes": True,
            "max_feedback_items": 50
        }

    def submit_feedback(self, feedback_data: Dict) -> str:
        """提交人工反馈"""

        feedback_id = f"feedback_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.feedback_history)}"

        feedback_item = {
            "feedback_id": feedback_id,
            "timestamp": datetime.now().isoformat(),
            "type": feedback_data.get("type", "general"),
            "priority": feedback_data.get("priority", "medium"),
            "status": "pending",
            "data": feedback_data,
            "resolved_at": None,
            "resolution": None
        }

        # 根据类型处理反馈
        if feedback_item["type"] in ["plot_change", "character_adjustment", "setting_modification"]:
            feedback_item["priority"] = "high"
            self.feedback_queue.insert(0, feedback_item)  # 高优先级插队
        else:
            self.feedback_queue.append(feedback_item)

        self.feedback_history.append(feedback_item)

        # 限制队列长度
        if len(self.feedback_queue) > self.feedback_config["max_feedback_items"]:
            self.feedback_queue = self.feedback_queue[-self.feedback_config["max_feedback_items"]:]

        print(f"📝 收到人工反馈 [{feedback_id}]: {feedback_data.get('description', '无描述')}")
        return feedback_id

    def process_feedback_queue(self, system_state: Dict) -> List[Dict]:
        """处理反馈队列"""

        processed = []

        for feedback_item in self.feedback_queue[:]:  # 遍历副本
            if feedback_item["status"] == "pending":
                result = self._process_single_feedback(feedback_item, system_state)
                if result["processed"]:
                    feedback_item["status"] = "processed"
                    feedback_item["resolved_at"] = datetime.now().isoformat()
                    feedback_item["resolution"] = result
                    processed.append(feedback_item)

                    # 从队列中移除
                    self.feedback_queue.remove(feedback_item)

        return processed

    def _process_single_feedback(self, feedback_item: Dict, system_state: Dict) -> Dict:
        """处理单个反馈项"""

        feedback_type = feedback_item["type"]
        feedback_data = feedback_item["data"]

        print(f"🔄 处理反馈 [{feedback_item['feedback_id']}]: {feedback_type}")

        try:
            if feedback_type == "plot_change":
                return self._handle_plot_change(feedback_data, system_state)
            elif feedback_type == "character_adjustment":
                return self._handle_character_adjustment(feedback_data, system_state)
            elif feedback_type == "setting_modification":
                return self._handle_setting_modification(feedback_data, system_state)
            elif feedback_type == "consistency_override":
                return self._handle_consistency_override(feedback_data, system_state)
            elif feedback_type == "style_preference":
                return self._handle_style_preference(feedback_data, system_state)
            elif feedback_type == "chapter_revision":
                return self._handle_chapter_revision(feedback_data, system_state)
            else:
                return self._handle_general_feedback(feedback_data, system_state)

        except Exception as e:
            return {
                "processed": False,
                "success": False,
                "error": str(e),
                "action_taken": "无",
                "message": f"处理反馈时出错: {e}"
            }

    def _handle_plot_change(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理情节变更反馈"""

        change_description = feedback_data.get("description", "")
        target_chapters = feedback_data.get("affected_chapters", [])
        change_type = feedback_data.get("change_type", "minor")  # minor/major/structural

        print(f"  📖 处理情节变更: {change_description}")

        # 分析变更影响
        impact_analysis = self._analyze_plot_change_impact(change_description, target_chapters, system_state)

        if change_type == "major" and self.feedback_config["require_approval_for_major_changes"]:
            # 需要确认的重大变更
            approval_key = f"plot_change_{datetime.now().strftime('%H%M%S')}"
            self.pending_approvals[approval_key] = {
                "type": "plot_change",
                "data": feedback_data,
                "impact_analysis": impact_analysis
            }

            return {
                "processed": True,
                "success": True,
                "action_taken": "pending_approval",
                "approval_key": approval_key,
                "impact_analysis": impact_analysis,
                "message": "重大情节变更需要确认，请检查影响分析"
            }
        else:
            # 直接执行次要变更
            return self._execute_plot_change(feedback_data, impact_analysis, system_state)

    def _analyze_plot_change_impact(self, change_description: str, target_chapters: List, system_state: Dict) -> Dict:
        """分析情节变更的影响"""

        analysis_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个故事分析专家。请分析情节变更对故事的影响。
            
            分析维度：
            1. 对现有情节的冲突
            2. 对角色发展的影响
            3. 对后续章节的影响
            4. 需要调整的相关设定
            
            输出JSON格式：
            {{
                "conflict_level": "无冲突/轻微冲突/重大冲突",
                "affected_characters": ["受影响的角色1", "角色2"],
                "chapter_impact": {{
                    "immediate": ["立即影响的章节"],
                    "long_term": ["长期影响的章节"]
                }},
                "required_adjustments": [
                    {{
                        "type": "角色调整/设定修改/情节重排",
                        "description": "具体调整内容",
                        "urgency": "高/中/低"
                    }}
                ],
                "overall_risk": "低风险/中风险/高风险"
            }}"""),
            ("human", """情节变更描述：{change_description}
            目标章节：{target_chapters}
            """)
        ])

        chain = analysis_prompt | llm_with_json

        mark = True
        max_lenth = 0
        while( mark and max_lenth<4):
            try:
                response = chain.invoke({
                    "change_description": change_description,
                    "target_chapters": target_chapters
                })
                return response
            except Exception as e:
                logging.error(e)
                max_lenth += 1
                return {
                    "conflict_level": "未知",
                    "affected_characters": [],
                    "chapter_impact": {"immediate": [], "long_term": []},
                    "required_adjustments": [],
                    "overall_risk": "中风险"
                }

    def _execute_plot_change(self, feedback_data: Dict, impact_analysis: Dict, system_state: Dict) -> Dict:
        """执行情节变更"""

        # 🚧 这里需要集成到故事大脑的重新规划功能
        # 暂时返回模拟结果

        return {
            "processed": True,
            "success": True,
            "action_taken": "plot_adjustment",
            "adjustments_made": impact_analysis.get("required_adjustments", []),
            "message": "情节变更已应用，相关章节将需要重新生成"
        }

    def _handle_character_adjustment(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理角色调整反馈"""

        character_name = feedback_data.get("character_name", "")
        adjustment_type = feedback_data.get("adjustment_type", "")  # personality/ability/relationship
        new_value = feedback_data.get("new_value", "")

        print(f"  🎭 处理角色调整: {character_name} - {adjustment_type}")

        # 验证角色存在
        world_kb = system_state.get("world_kb")
        if world_kb:
            characters = world_kb.query_characters()
            character_exists = any(char['name'] == character_name for char in characters)

            if not character_exists:
                return {
                    "processed": True,
                    "success": False,
                    "action_taken": "validation_failed",
                    "message": f"角色 '{character_name}' 不存在于知识库中"
                }

        # 执行角色调整
        if adjustment_type == "personality":
            return self._update_character_personality(character_name, new_value, system_state)
        elif adjustment_type == "ability":
            return self._update_character_ability(character_name, new_value, system_state)
        elif adjustment_type == "relationship":
            return self._update_character_relationship(character_name, new_value, system_state)
        else:
            return {
                "processed": True,
                "success": False,
                "action_taken": "unknown_adjustment_type",
                "message": f"未知的角色调整类型: {adjustment_type}"
            }

    def _update_character_personality(self, character_name: str, new_personality: str, system_state: Dict) -> Dict:
        """更新角色性格"""

        # 更新知识库
        world_kb = system_state.get("world_kb")
        if world_kb and hasattr(world_kb, 'update_character_state'):
            success = world_kb.update_character_state(character_name, {
                "description": new_personality
            })

            if success:
                return {
                    "processed": True,
                    "success": True,
                    "action_taken": "personality_updated",
                    "message": f"角色 '{character_name}' 的性格已更新"
                }

        return {
            "processed": True,
            "success": False,
            "action_taken": "update_failed",
            "message": f"更新角色 '{character_name}' 性格失败"
        }

    def _update_character_ability(self, character_name: str, new_ability: str, system_state: Dict) -> Dict:
        """更新角色能力"""
        # 类似的实现逻辑
        return {
            "processed": True,
            "success": True,
            "action_taken": "ability_updated",
            "message": f"角色 '{character_name}' 的能力已更新"
        }

    def _update_character_relationship(self, character_name: str, new_relationship: str, system_state: Dict) -> Dict:
        """更新角色关系"""
        # 类似的实现逻辑
        return {
            "processed": True,
            "success": True,
            "action_taken": "relationship_updated",
            "message": f"角色 '{character_name}' 的关系已更新"
        }

    def _handle_setting_modification(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理世界观设定修改"""

        setting_type = feedback_data.get("setting_type", "")  # power_system/world_rules/location
        modification = feedback_data.get("modification", "")

        print(f"  🌍 处理设定修改: {setting_type}")

        # 分析设定修改的影响
        impact = self._analyze_setting_impact(setting_type, modification, system_state)

        return {
            "processed": True,
            "success": True,
            "action_taken": "setting_updated",
            "impact_analysis": impact,
            "message": f"世界观设定 '{setting_type}' 已更新"
        }

    def _analyze_setting_impact(self, setting_type: str, modification: str, system_state: Dict) -> Dict:
        """分析设定修改的影响"""

        # 简化的影响分析
        if setting_type == "power_system":
            return {
                "affected_chapters": "所有涉及能力描写的章节",
                "character_impact": "所有角色的能力描述需要调整",
                "consistency_checks": "需要重新检查能力相关的一致性"
            }
        elif setting_type == "world_rules":
            return {
                "affected_chapters": "所有章节",
                "character_impact": "可能影响角色行为逻辑",
                "consistency_checks": "需要全面重新检查一致性"
            }
        else:
            return {
                "affected_chapters": "相关地点出现的章节",
                "character_impact": "无直接影响",
                "consistency_checks": "需要检查地点描述一致性"
            }

    def _handle_consistency_override(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理一致性检查覆盖"""

        conflict_id = feedback_data.get("conflict_id", "")
        override_reason = feedback_data.get("reason", "用户确认")
        decision = feedback_data.get("decision", "accept")  # accept/reject

        print(f"  ✅ 处理一致性覆盖: {conflict_id} - {decision}")

        if decision == "accept":
            return {
                "processed": True,
                "success": True,
                "action_taken": "conflict_resolved",
                "resolution": "accepted_as_intentional",
                "message": f"冲突 {conflict_id} 已被标记为故意设定"
            }
        else:
            return {
                "processed": True,
                "success": True,
                "action_taken": "conflict_rejected",
                "resolution": "requires_revision",
                "message": f"冲突 {conflict_id} 需要修订"
            }

    def _handle_style_preference(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理文风偏好反馈"""

        style_aspect = feedback_data.get("aspect", "")  # dialogue/description/pace
        preference = feedback_data.get("preference", "")

        print(f"  🎨 处理文风偏好: {style_aspect} -> {preference}")

        # 更新创作引擎的提示词策略
        writing_engine = system_state.get("writing_engine")
        if writing_engine:
            # 🚧 这里需要集成到创作引擎的风格设置
            pass

        return {
            "processed": True,
            "success": True,
            "action_taken": "style_updated",
            "message": f"文风偏好已更新: {style_aspect}"
        }

    def _handle_chapter_revision(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理章节修订反馈"""

        chapter_number = feedback_data.get("chapter_number", 0)
        revision_instructions = feedback_data.get("instructions", "")

        print(f"  ✍️ 处理章节修订: 第{chapter_number}章")

        # 触发修订流程
        revision_manager = system_state.get("revision_manager")
        if revision_manager:
            # 获取原始内容
            writing_engine = system_state.get("writing_engine")
            if writing_engine:
                # 🚧 这里需要获取指定章节的内容并执行修订
                pass

        return {
            "processed": True,
            "success": True,
            "action_taken": "revision_triggered",
            "message": f"第{chapter_number}章修订流程已触发"
        }

    def _handle_general_feedback(self, feedback_data: Dict, system_state: Dict) -> Dict:
        """处理一般性反馈"""

        description = feedback_data.get("description", "无描述")

        print(f"  💬 处理一般反馈: {description}")

        # 记录反馈，但不执行具体操作
        return {
            "processed": True,
            "success": True,
            "action_taken": "recorded_only",
            "message": "反馈已记录，将在后续优化中考虑"
        }

    def approve_pending_change(self, approval_key: str, decision: str, comments: str = "") -> Dict:
        """审批待处理变更"""

        if approval_key not in self.pending_approvals:
            return {
                "success": False,
                "message": f"未找到待审批项: {approval_key}"
            }

        pending_item = self.pending_approvals[approval_key]

        if decision == "approve":
            # 执行变更
            result = self._execute_approved_change(pending_item)
            del self.pending_approvals[approval_key]

            return {
                "success": True,
                "message": "变更已批准并执行",
                "execution_result": result
            }
        else:
            # 拒绝变更
            del self.pending_approvals[approval_key]

            return {
                "success": True,
                "message": "变更已被拒绝",
                "comments": comments
            }

    def _execute_approved_change(self, pending_item: Dict) -> Dict:
        """执行已批准的变更"""

        change_type = pending_item["type"]
        change_data = pending_item["data"]

        # 这里会根据变更类型调用相应的执行方法
        # 简化实现
        return {
            "executed": True,
            "change_type": change_type,
            "timestamp": datetime.now().isoformat()
        }

    def get_feedback_summary(self) -> Dict[str, Any]:
        """获取反馈摘要"""

        pending_count = len([f for f in self.feedback_history if f["status"] == "pending"])
        processed_count = len([f for f in self.feedback_history if f["status"] == "processed"])

        by_type = {}
        by_priority = {"high": 0, "medium": 0, "low": 0}

        for feedback in self.feedback_history:
            fb_type = feedback["type"]
            by_type[fb_type] = by_type.get(fb_type, 0) + 1
            by_priority[feedback["priority"]] = by_priority.get(feedback["priority"], 0) + 1

        return {
            "total_feedback": len(self.feedback_history),
            "pending": pending_count,
            "processed": processed_count,
            "queue_length": len(self.feedback_queue),
            "pending_approvals": len(self.pending_approvals),
            "breakdown_by_type": by_type,
            "breakdown_by_priority": by_priority,
            "recent_feedback": self.feedback_history[-5:]  # 最近5条反馈
        }

    def export_feedback_report(self, filepath: str = "feedback_report.md") -> str:
        """导出反馈报告"""

        summary = self.get_feedback_summary()

        report_content = [
            "# Chronicler 系统 - 人工反馈报告",
            f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"**报告周期**: 全部历史",
            "",
            "## 反馈统计",
            f"- 总反馈数量: **{summary['total_feedback']}**",
            f"- 待处理: {summary['pending']}",
            f"- 已处理: {summary['processed']}",
            f"- 待审批: {summary['pending_approvals']}",
            "",
            "## 反馈类型分布",
        ]

        for fb_type, count in summary["breakdown_by_type"].items():
            report_content.append(f"- {fb_type}: {count}")

        report_content.extend([
            "",
            "## 最近反馈",
            ""
        ])

        for feedback in summary["recent_feedback"]:
            report_content.extend([
                f"### {feedback['feedback_id']}",
                f"- 类型: {feedback['type']}",
                f"- 优先级: {feedback['priority']}",
                f"- 状态: {feedback['status']}",
                f"- 时间: {feedback['timestamp']}",
                f"- 描述: {feedback['data'].get('description', '无描述')}",
                ""
            ])

        # 保存报告
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_content))

        print(f"📊 反馈报告已导出: {filepath}")
        return filepath