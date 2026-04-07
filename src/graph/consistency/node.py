import json
import logging
import re
from typing import List, Dict, Any

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langgraph.constants import END
from langgraph.graph import StateGraph

from src.graph.consistency.state import ConsistencyCheckState
from src.llms.llm import llm, llm_with_json


def fact_extractor_node(state: ConsistencyCheckState):
    """节点1：从生成内容中提取关键事实"""

    print("🔍 执行节点: 事实提取")

    content = state["generated_content"]["content"]
    context = state["context_data"]

    extraction_prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的事实提取器。请从小说章节内容中提取所有关键事实。
        
        需要提取的事实类型：
        1. 角色相关：角色行动、对话、状态变化
        2. 事件相关：发生的事件、情节发展
        3. 设定相关：新出现的设定、地点、物品
        4. 关系变化：角色间关系的改变
        
        请输出JSON格式：
        {{
            "extracted_facts": [
                {{
                    "fact_type": "角色行动/事件/设定/关系",
                    "subject": "主体（角色名/物品名）",
                    "action": "具体行为或变化",
                    "object": "客体（受影响的对象）",
                    "location": "发生地点（如果提及）",
                    "timestamp": "时间信息（如果提及）",
                    "confidence": "提取置信度(0-1)"
                }}
            ]
        }}"""),
        ("human", "章节内容：{content}")
    ])

    chain = extraction_prompt | llm_with_json
    response = chain.invoke({"content": content})
    mark = True
    max_lenth = 0
    while( mark and max_lenth<4):
        try:
            extraction_result = response
            extracted_facts = extraction_result.get("extracted_facts", [])
            mark = False
        except Exception as e:
            logging.error(e)
            extracted_facts = _basic_fact_extraction(content)
            max_lenth += 1
    print(f"  提取到 {len(extracted_facts)} 个关键事实")

    return {
        "extracted_facts": extracted_facts,
        "next_step": "knowledge_base_validator"
    }

def _basic_fact_extraction(content: str) -> List[Dict[str, Any]]:
    """基础事实提取（降级方案）"""
    facts = []

    # 简单的角色名提取（中文名模式）
    name_pattern = r'[李王张刘陈杨赵黄周吴]+[伟强洋秀明建平华文军杰婷静鹏宇峰斌超鑫浩亮楠宁琳伟敏洁旭阳雪飞娜芳刚勇艳霞兰金涛明玉红宝林成建]'
    mentioned_names = re.findall(name_pattern, content)

    for name in set(mentioned_names):
        facts.append({
            "fact_type": "角色提及",
            "subject": name,
            "action": "在章节中出现",
            "object": "",
            "location": "",
            "timestamp": "",
            "confidence": 0.7
        })

    return facts

def knowledge_base_validator_node(state: ConsistencyCheckState):
    """节点2：验证事实与世界知识库的一致性"""

    print("📚 执行节点: 知识库验证")

    extracted_facts = state["extracted_facts"]
    world_kb = state["world_kb"]

    conflicts = []

    # 获取知识库中的角色信息
    kb_characters = world_kb.query_characters()
    character_names = [char['name'] for char in kb_characters]

    for fact in extracted_facts:
        subject = fact.get("subject", "")

        # 检查未知角色
        if (fact["fact_type"] in ["角色行动", "角色提及"] and
                subject and subject not in character_names and
                len(subject) >= 2):  # 避免单个字的误识别

            conflicts.append({
                "type": "未知角色",
                "fact": fact,
                "severity": "中等",
                "description": f"内容中出现了未知角色 '{subject}'，但该角色未在世界知识库中注册",
                "suggestion": f"确认是否为新角色，如果是请添加到知识库；否则可能是拼写错误"
            })

        # 检查角色能力一致性（简化版）
        elif fact["fact_type"] == "角色行动" and "施展" in fact["action"]:
            # 这里可以扩展为检查角色是否具备该能力
            conflicts.append({
                "type": "能力验证需求",
                "fact": fact,
                "severity": "低",
                "description": f"需要验证角色 '{subject}' 是否具备 '{fact['action']}' 的能力",
                "suggestion": "检查角色的技能设定"
            })
    print(conflicts)
    print(f"  发现 {len(conflicts)} 个知识库冲突")

    return {
        "knowledge_base_conflicts": conflicts,
        "next_step": "character_consistency_checker"
    }

def character_consistency_checker_node(state: ConsistencyCheckState):
    """节点3：检查角色行为和对话的一致性"""

    print("🎭 执行节点: 角色一致性检查")

    content = state["generated_content"]["content"]
    context = state["context_data"]
    world_kb = state["world_kb"]

    # 获取角色信息
    characters = world_kb.query_characters()

    consistency_issues = []

    for character in characters:
        char_name = character['name']
        char_personality = character.get('description', '')
        char_belief = character.get('current_belief', '')

        # 检查角色对话和行为是否符合设定
        check_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个角色一致性检查专家。请分析内容中特定角色的表现是否符合其设定。
            
            角色设定：
            - 姓名: {char_name}
            - 性格: {char_personality}
            - 当前信念: {char_belief}
            
            检查要点：
            1. 对话风格是否符合角色性格
            2. 行为动机是否符合角色信念
            3. 是否有不符合角色设定的言行
            
            请输出JSON格式：
            {{
                "consistency_issues": [
                    {{
                        "type": "对话不一致/行为不一致/动机矛盾",
                        "description": "具体的不一致描述",
                        "severity": "高/中/低",
                        "evidence": "原文证据",
                        "suggestion": "修正建议"
                    }}
                ],
                "overall_consistency": "一致/基本一致/不一致"
            }}"""),
            ("human", "章节内容：{content}")
        ])

        chain = check_prompt | llm_with_json
        mark = True
        max_length = 0
        while( mark and max_length<4):
            try:
                response = chain.invoke({
                    "char_name": char_name,
                    "char_personality": char_personality,
                    "char_belief": char_belief,
                    "content": content
                })
                analysis = response
                issues = analysis.get("consistency_issues", [])
                mark = False
                for issue in issues:
                    issue["character"] = char_name
                    consistency_issues.append(issue)

            except Exception as e:
                logging.error(e)
                # 如果解析失败，跳过这个角色
                max_length += 1
                continue
    print(consistency_issues)
    print(f"  发现 {len(consistency_issues)} 个角色一致性issue")

    return {
        "character_consistency_issues": consistency_issues,
        "next_step": "setting_conflict_detector"
    }

def setting_conflict_detector_node(state: ConsistencyCheckState):
    """节点4：检测世界观和设定的冲突"""

    print("🌍 执行节点: 设定冲突检测")

    content = state["generated_content"]["content"]
    context = state["context_data"]

    # 从上下文获取核心设定
    core_conflict = context["current_chapter"]["core_conflict"]
    chapter_goal = context["current_chapter"]["goal"]

    detection_prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个世界观设定专家。请检查内容中是否存在设定冲突。
        
        核心设定上下文：
        - 本章核心冲突: {core_conflict}
        - 本章情节目标: {chapter_goal}
        
        需要检查的冲突类型：
        1. 世界观内部矛盾（如力量体系矛盾）
        2. 时间线冲突
        3. 地理设定矛盾
        4. 新设定与已有设定的冲突
        
        请输出JSON格式：
        {{
            "setting_conflicts": [
                {{
                    "type": "世界观矛盾/时间线冲突/地理矛盾/设定冲突",
                    "description": "冲突的具体描述",
                    "severity": "高/中/低", 
                    "evidence": "原文证据",
                    "suggestion": "解决方案建议"
                }}
            ],
            "new_settings_introduced": [
                {{
                    "setting_type": "新物品/新地点/新能力/新组织",
                    "description": "新设定的描述",
                    "needs_registration": true/false
                }}
            ]
        }}"""),
        ("human", "章节内容：{content}")
    ])

    chain = detection_prompt | llm_with_json

    mark = True
    max_lenth = 0
    while( mark and max_lenth<4):
        try:
            response = chain.invoke({
                "core_conflict": core_conflict,
                "chapter_goal": chapter_goal,
                "content": content
            })
            detection_result = response
            setting_conflicts = detection_result.get("setting_conflicts", [])
            new_settings = detection_result.get("new_settings_introduced", [])
            mark = False
        except Exception as e:
            logging.error(e)
            max_lenth += 1
            setting_conflicts = []
            new_settings = []

    # 检查新设定是否需要注册
    for new_setting in new_settings:
        if new_setting.get("needs_registration", False):
            setting_conflicts.append({
                "type": "未注册新设定",
                "description": f"发现了新{new_setting['setting_type']}，但未在世界知识库中注册",
                "severity": "中",
                "evidence": new_setting["description"],
                "suggestion": "将此新设定添加到世界知识库中"
            })

    print(f"  发现 {len(setting_conflicts)} 个设定冲突")

    return {
        "setting_conflicts": setting_conflicts,
        "new_settings_introduced": new_settings,
        "next_step": "conflict_report_generator"
    }

def conflict_report_generator_node(state: ConsistencyCheckState):
    """节点5：生成综合冲突报告"""

    print("📊 执行节点: 冲突报告生成")

    # 收集所有类型的冲突
    kb_conflicts = state.get("knowledge_base_conflicts", [])
    character_issues = state.get("character_consistency_issues", [])
    setting_conflicts = state.get("setting_conflicts", [])

    all_conflicts = kb_conflicts + character_issues + setting_conflicts

    # 计算总体一致性评分
    total_issues = len(all_conflicts)

    # 根据严重程度加权计算分数
    severity_weights = {"高": 3, "中": 2, "低": 1}
    weighted_score = 0
    max_possible_score = 0

    for conflict in all_conflicts:
        weight = severity_weights.get(conflict.get("severity", "低"), 1)
        weighted_score += weight
        max_possible_score += 3  # 假设最高严重程度

    if max_possible_score > 0:
        consistency_score = max(0, 100 - (weighted_score / max_possible_score) * 100)
    else:
        consistency_score = 100

    # 生成详细报告
    report = {
        "summary": {
            "total_conflicts": total_issues,
            "knowledge_base_conflicts": len(kb_conflicts),
            "character_consistency_issues": len(character_issues),
            "setting_conflicts": len(setting_conflicts),
            "overall_consistency_score": round(consistency_score, 1),
            "consistency_level": _get_consistency_level(consistency_score)
        },
        "detailed_conflicts": {
            "knowledge_base": kb_conflicts,
            "character_consistency": character_issues,
            "setting_conflicts": setting_conflicts
        },
        "recommendations": _generate_recommendations(all_conflicts)
    }

    print(f"  总体一致性评分: {consistency_score:.1f}/100")
    print(f"  冲突总数: {total_issues}")

    return {
        "conflict_report": report,
        "overall_consistency_score": consistency_score,
        "next_step": END
    }

def _get_consistency_level(score: float) -> str:
    """根据评分获取一致性等级"""
    if score >= 90:
        return "优秀"
    elif score >= 80:
        return "良好"
    elif score >= 70:
        return "一般"
    elif score >= 60:
        return "需要改进"
    else:
        return "严重问题"

def _generate_recommendations(conflicts: List[Dict]) -> List[str]:
    """生成修复建议"""
    recommendations = []

    high_severity_count = sum(1 for c in conflicts if c.get("severity") == "高")
    medium_severity_count = sum(1 for c in conflicts if c.get("severity") == "中")

    if high_severity_count > 0:
        recommendations.append(f"有 {high_severity_count} 个高严重性冲突需要立即修复")

    if medium_severity_count > 0:
        recommendations.append(f"建议修复 {medium_severity_count} 个中等严重性冲突")

    # 按类型给出建议
    conflict_types = set(c.get("type", "") for c in conflicts)
    for conflict_type in conflict_types:
        if conflict_type:
            count = sum(1 for c in conflicts if c.get("type") == conflict_type)
            recommendations.append(f"发现 {count} 个{conflict_type}问题")

    if not recommendations:
        recommendations.append("内容一致性良好，无需重大修改")

    return recommendations


def build_consistency_checker_graph():
    """构建一致性检查器的 LangGraph 工作流"""

    builder = StateGraph(ConsistencyCheckState)

    # 添加所有节点
    builder.add_node("fact_extractor", fact_extractor_node)
    builder.add_node("knowledge_base_validator", knowledge_base_validator_node)
    builder.add_node("character_consistency_checker", character_consistency_checker_node)
    builder.add_node("setting_conflict_detector", setting_conflict_detector_node)
    builder.add_node("conflict_report_generator", conflict_report_generator_node)

    builder.set_entry_point("fact_extractor")

    # 线性工作流
    builder.add_edge("fact_extractor", "knowledge_base_validator")
    builder.add_edge("knowledge_base_validator", "character_consistency_checker")
    builder.add_edge("character_consistency_checker", "setting_conflict_detector")
    builder.add_edge("setting_conflict_detector", "conflict_report_generator")
    builder.add_edge("conflict_report_generator", END)

    return builder.compile()