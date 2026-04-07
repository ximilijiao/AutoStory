import json
from typing import Dict, Any, List, Optional
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

from src.llms.llm import llm, llm_with_json
from src.logger import logger
from src.graph.types import WritingEngineState

logger = logger.getChild(__name__)

# ==================== 上下文组装器 ====================

def _get_summary_system_prompt() -> str:
    """获取总结前序章节的系统提示词"""
    return """你是一名小说创作助理。你的任务不是简单概括情节，而是对前20章内容进行一次"创作要素的专项整理"，为作者后续写作提供全面的参考。

请严格按照以下格式和类别进行整理，确保不丢失关键细节：

1. 核心故事线（主干梳理）
用一段话简述主角的主要目标和截至目前的主要进展。

2. 人物关系与变化（动态网络）
- 主角成长：他/她最重要的信念或能力发生了何种具体变化？（引用一个关键事件证明）
- 关系动态：列出与主角关系发生实质性转变的2-3个角色，并说明当前关系状态
- 主角技能：列出主角的所有技能
- 出场率高的配角技能：列出配角的技能
- 出场率高的配角描述：写出关于配角的描述，例如性格、背景、出身等

3. 已铺设的伏笔与悬念（未来的种子）
- 列出目前已明确出现但尚未解释的悬念
- 列出目前已出现但尚未发挥作用的关键物品、能力或设定

4. 重要的环境与世界设定（故事的舞台）
简述已展现的、对剧情有推动作用的世界规则或社会背景

5. 上一章结尾状态（连续性关键）
详细描述上一章结尾时的具体情境，包括：
- 角色的物理位置和环境状态
- 角色的心理状态和情绪
- 未解决的即时冲突或待处理事项
- 开启的新问题或下一步行动暗示"""

def _summarize_previous_chapters(world_kb, target_chapter: int) -> str:
    """总结前20章内容"""
    previous_chapters = world_kb.query_chapter_outline()
    relevant_previous = [
        c for c in previous_chapters
        if target_chapter > c['chapter_number'] >= target_chapter - 20
    ]

    if not relevant_previous:
        return "无前序章节内容"

    prompt = ChatPromptTemplate.from_messages([
        ("system", _get_summary_system_prompt()),
        ("human", "需要总结的内容如下: {chapter_info}")
    ])

    chain = prompt | llm
    response = chain.invoke({"chapter_info": str(relevant_previous)})
    return response.content

def _get_previous_chapter_preview(world_kb, target_chapter: int) -> List[Dict[str, Any]]:
    """获取前2章预览内容，特别关注上一章结尾"""
    previous_chapters = world_kb.query_chapter_outline()
    relevant_previous = [
        c for c in previous_chapters
        if target_chapter > c['chapter_number'] >= target_chapter - 2
    ]

    return [
        {
            "chapter": chap['chapter_number'],
            "title": chap['chapter_title'],
            "content_preview": chap['chapter_content'][:500] if chap['chapter_content'] else "",
            "ending_context": _extract_ending_context(chap['chapter_content']) if chap['chapter_content'] else ""
        }
        for chap in relevant_previous[-2:]  # 只取最近2章
    ]

def _extract_ending_context(chapter_content: str) -> str:
    """提取章节结尾的关键上下文"""
    if not chapter_content:
        return ""

    # 取最后一段作为结尾上下文
    return chapter_content[-500:] if len(chapter_content) > 500 else chapter_content

def context_assembler_node(state: WritingEngineState) -> Dict[str, Any]:
    """节点1：从世界知识库组装创作上下文"""
    logger.info(f"开始组装创作上下文，目标章节第{state['target_chapter']}章")

    world_kb = state['world_kb']
    target_chapter = state['target_chapter']

    # 1. 获取当前章节信息
    chapter_info = world_kb.query_chapter_outline(target_chapter)
    if not chapter_info:
        raise ValueError(f"未找到第{target_chapter}章的信息")
    current_chapter = chapter_info[0]

    # 2. 总结前20章内容
    previous_summary = _summarize_previous_chapters(world_kb, target_chapter)

    # 3. 获取角色信息
    characters = world_kb.query_characters()

    # 4. 获取前2章预览内容
    previous_preview = _get_previous_chapter_preview(world_kb, target_chapter)

    # 构建上下文数据
    context_data = {
        "current_chapter": current_chapter,
        "previous_chapters_summary": previous_summary,
        "character_info": characters,
        "story_meta": {
            "volume_title": current_chapter['volume_title'],
            "chapter_group": current_chapter['chapter_group_title']
        },
        "previous_content_preview": previous_preview
    }

    return {
        "context_data": context_data,
        "next_step": "prompt_optimizer"
    }

# ==================== 提示词策略优化器 ====================

def _initialize_strategy_templates() -> Dict[str, Dict[str, Any]]:
    """初始化策略模板，增强连续性要求"""
    base_continuity_requirement = """
    
连续性要求（必须遵守）：
1. 严格承接上一章结尾的情境，不能跳跃或忽略已建立的场景
2. 保持角色状态的一致性（位置、情绪、伤势、装备等）
3. 延续上一章未完成的对话或行动
4. 如上一章有悬念，本章必须有所回应或发展"""

    return {
        "high_tension_battle": {
            "name": "高张力战斗场景",
            "focus": "动作描写、节奏感、情绪张力",
            "techniques": ["短句增强节奏", "感官细节", "内心独白穿插"],
            "template": f"""你是一位擅长写作激烈战斗场景的网文作家。请创作一段{{scene_type}}场景。

写作要求：
1. 使用短句和动态动词增强节奏感
2. 详细描写角色的感官体验（疼痛、恐惧、兴奋）
3. 穿插角色的内心独白和战术思考
4. 保持紧张感直到场景结束
{base_continuity_requirement}

场景上下文：{{context}}
此外，必须得沿着上一章节续写，特别是要承接上一章结尾的战斗态势和角色状态"""
        },
        "character_dialogue": {
            "name": "深度对话场景",
            "focus": "角色性格、对话节奏、潜台词",
            "techniques": ["个性化语言", "动作穿插", "情绪层次"],
            "template": f"""你是一位擅长编写深度对话的作家。请创作一段角色对话。

写作要求：
1. 每个角色的对话必须符合其性格：{{character_traits}}
2. 通过对话展现角色关系和潜台词
3. 在对话中穿插适当的动作和表情描写
4. 对话要有明确的节奏和情绪变化
{base_continuity_requirement}

场景上下文：{{context}}
此外，必须得沿着上一章节续写，特别是要承接上一章结尾的对话氛围和未说完的话题"""
        },
        "world_building": {
            "name": "世界观展示",
            "focus": "环境描写、设定展示、氛围营造",
            "techniques": ["多感官描写", "设定自然融入", "读者引导"],
            "template": f"""你是一位擅长世界观构建的幻想作家。请基于以下上下文创作章节内容。

写作要求：
1. 通过角色的视角自然展示世界设定
2. 运用视觉、听觉、嗅觉等多感官描写
3. 在描写中体现世界的独特规则和氛围
4. 让读者产生探索欲望
5. 确保符合章节目标：{{chapter_goal}}
{base_continuity_requirement}

上下文信息：{{context}}
此外，必须得沿着上一章节续写，特别是要保持探索路径和发现逻辑的连贯性"""
        },
        "plot_advancement": {
            "name": "情节推进",
            "focus": "事件发展、悬念设置、节奏控制",
            "techniques": ["目标明确", "障碍设置", "悬念结尾"],
            "template": f"""你是一位擅长情节设计的网文作家。请推进故事发展。

写作要求：
1. 明确本章节目标：{{chapter_goal}}
2. 设置合理的障碍和冲突
3. 在章节结尾留下适当的悬念
4. 保持情节发展的逻辑性和吸引力
{base_continuity_requirement}

场景上下文：{{context}}
此外，必须得沿着上一章节续写，特别是要直接承接上一章结尾的情节线索和角色行动"""
        }
    }

def _get_classification_system_prompt() -> str:
    """获取策略分类系统提示词，增加连续性考量"""
    return """You are an expert fiction writing strategist. Based on the chapter information, classify the most appropriate writing strategy.
    
Available strategies:
1. high_tension_battle - For combat, action, or high-conflict scenarios
2. character_dialogue - For dialogue-heavy scenes focusing on character interaction  
3. world_building - For exploration, discovery, or setting introduction scenes
4. plot_advancement - For general story progression and narrative development

Consider these factors:
- Chapter goal and objectives
- Key events planned  
- Character development needs
- Narrative function in the story
- Continuity requirements from previous chapter

Output ONLY the strategy name as a string:
high_tension_battle OR character_dialogue OR world_building OR plot_advancement"""

def _select_base_strategy(context: Dict[str, Any]) -> Dict[str, Any]:
    """选择基础策略"""
    classification_prompt = ChatPromptTemplate.from_messages([
        ("system", _get_classification_system_prompt()),
        ("human", """Chapter Information:
Goal: {chapter_goal}
Title: {chapter_title} 
Volume: {volume_title}
Chapter Group: {chapter_group}

Please classify the most appropriate strategy.""")
    ])

    chain = classification_prompt | llm
    strategy_templates = _initialize_strategy_templates()

    try:
        response = chain.invoke({
            "chapter_goal": context["current_chapter"]["chapter_goal"],
            "chapter_title": context["current_chapter"]["chapter_title"],
            "volume_title": context["current_chapter"]["volume_title"],
            "chapter_group": context["current_chapter"]["chapter_group_title"]
        })

        strategy_name = response.content.strip().lower()
        strategy_mapping = {
            "high_tension_battle": "high_tension_battle",
            "character_dialogue": "character_dialogue",
            "world_building": "world_building",
            "plot_advancement": "plot_advancement"
        }

        selected_strategy_name = strategy_mapping.get(strategy_name, "plot_advancement")
        return strategy_templates[selected_strategy_name]

    except Exception as e:
        logger.error(f"策略分类失败: {e}")
        return strategy_templates["plot_advancement"]

def _get_enhancement_system_prompt() -> str:
    """获取策略增强系统提示词"""
    return """你是一位专业的写作教练。请根据章节信息优化写作策略。
    
基础策略：{base_strategy}
章节信息：{chapter_info}

请提供具体的写作建议：
1. 需要特别注意的写作要点
2. 建议描写的重点细节  
3. 需要避免的常见问题
4. 推荐的情感基调

以JSON格式输出：
{{
    "enhanced_advice": "具体的写作建议",
    "key_focus_points": ["要点1", "要点2", "要点3"],
    "emotional_tone": "建议的情感基调", 
    "common_pitfalls": ["需要避免的问题1", "问题2"]
}}"""

def _enhance_strategy(base_strategy: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    """增强策略"""
    enhancement_prompt = ChatPromptTemplate.from_messages([
        ("system", _get_enhancement_system_prompt()),
        ("human", "请优化这个写作策略")
    ])

    chain = enhancement_prompt | llm_with_json

    for attempt in range(3):
        try:
            response = chain.invoke({
                "base_strategy": json.dumps(base_strategy, ensure_ascii=False),
                "chapter_info": json.dumps(context["current_chapter"], ensure_ascii=False)
            })
            enhancement = response
            break
        except Exception as e:
            logger.error(f"策略增强失败，尝试 {attempt + 1}: {e}")
            enhancement = {
                "enhanced_advice": "专注于情节推进和角色发展",
                "key_focus_points": ["逻辑连贯性", "角色一致性", "节奏控制"],
                "emotional_tone": "适中",
                "common_pitfalls": ["偏离主线", "角色OOC", "节奏失衡"]
            }
    else:
        # 所有尝试都失败后的默认值
        enhancement = {
            "enhanced_advice": "专注于情节推进和角色发展",
            "key_focus_points": ["逻辑连贯性", "角色一致性", "节奏控制"],
            "emotional_tone": "适中",
            "common_pitfalls": ["偏离主线", "角色OOC", "节奏失衡"]
        }

    # 合并策略
    enhanced_strategy = base_strategy.copy()
    enhanced_strategy.update(enhancement)

    return enhanced_strategy

def _construct_final_prompt(strategy: Dict[str, Any], context: Dict[str, Any]) -> str:
    """构建最终提示词"""
    template_data = {
        "context": json.dumps(context, ensure_ascii=False)
    }

    if strategy["name"] == "高张力战斗场景":
        template_data["scene_type"] = "战斗"
        return strategy["template"].format(**template_data)
    elif strategy["name"] == "深度对话场景":
        character_traits = "; ".join([
            f"{char['name']}: {char['description']}"
            for char in context["character_info"]
        ])
        template_data["character_traits"] = character_traits
        return strategy["template"].format(**template_data)
    else:
        template_data["chapter_goal"] = context["current_chapter"]["chapter_goal"]
        return strategy["template"].format(**template_data)

def prompt_optimizer_node(state: WritingEngineState) -> Dict[str, Any]:
    """节点2：智能提示词优化"""
    logger.info("开始优化提示词策略")

    context = state["context_data"]
    user_idea = state.get("user_idea", {})

    # 1. 选择基础策略
    base_strategy = _select_base_strategy(context)

    # 2. 增强策略
    enhanced_strategy = _enhance_strategy(base_strategy, context)

    # 3. 构建最终提示词
    final_prompt = _construct_final_prompt(enhanced_strategy, context)
    enhanced_strategy["final_prompt"] = final_prompt

    # 4. 处理用户想法
    if user_idea:
        enhanced_strategy["enhanced_advice"] = (
            f"请根据用户的修改意见调整已生成的章节内容。用户意见: {user_idea}。"
            f"当前章节信息如下: {context['current_chapter']}"
        )

    logger.info(f"选择的策略: {enhanced_strategy['name']}")
    logger.info(f"关注要点: {', '.join(enhanced_strategy['key_focus_points'][:2])}")

    return {
        "prompt_strategy": enhanced_strategy,
        "next_step": "content_generator"
    }

# ==================== 内容生成器 ====================

def _get_previous_contents(world_kb, chapter_number: int) -> List[Dict[str, Any]]:
    """获取前几章内容"""
    previous_chapters = world_kb.query_chapter_outline()
    relevant_previous = [
        c for c in previous_chapters
        if chapter_number > c['chapter_number'] >= chapter_number - 2
    ]

    return [
        {
            "chapter_number": chapter['chapter_number'],
            "title": chapter['chapter_title'],
            "content": chapter["chapter_content"] or ""
        }
        for chapter in relevant_previous
    ]

# ==================== 内容生成器 ====================

def _get_first_half_system_prompt() -> str:
    """获取前半部分生成系统提示词，增强连续性"""
    return """你是一位专业的网络小说作家。请严格按照以下总体要求进行创作：
    
{writing_requirements}

前一章节内容为：
{previous_content}

当前任务：生成本章的前半部分内容

连续性要求（必须遵守）：
1. 开篇必须直接承接上一章结尾的情境
2. 保持角色状态、位置、情绪的连贯性
3. 延续上一章未完成的行动或对话
4. 如上一章有悬念，本章开篇必须有所回应

注意保持上下文一致性，推进故事发展，符合章节目标，必须得沿着上一章节接着往下进行续写，并同时要符合章节主线。

请输出JSON格式：
{{
    "content": "生成的章节前半部分内容，字数不少于1500字",
    "key_events": ["前半部分的关键事件列表"],
    "character_development": {{
        "角色名": "在本部分中的表现和发展"
    }},
    "plot_progress": "情节推进情况的描述", 
    "is_first_half": true,
    "continuity_check": "如何确保与上一章的连续性",
    "next_think": "粗略说明下半部分要进行的事情"
}}"""

def _get_second_half_system_prompt() -> str:
    """获取后半部分生成系统提示词，增强连续性"""
    return """你是一位专业的网络小说作家。请基于前半部分内容继续创作，并严格遵守总体要求：

前半部分内容摘要：
- 已发生的关键事件: {first_events}
- 角色发展情况: {character_dev}  
- 情节推进状态: {plot_progress}
- 具体内容预览: {content_preview}

基于写作要求和前半部分内容，续写后半部分内容，写作要求如下：
{writing_requirements}

当前任务：生成本章的后半部分内容

下半部分规划：
{next_think}

连续性要求（必须遵守）：
1. 与前半部分自然衔接，不能出现跳跃
2. 保持角色状态和情节逻辑的一致性
3. 处理好前半部分建立的冲突和悬念
4. 为下一章做好适当的铺垫

必须满足：
不能与前半部分内容重合，只能输出下半部分内容

请专注于：
1. 情节的深入发展和高潮构建
2. 冲突的解决或升级
3. 角色成长和关系变化  
4. 章节收尾和后续铺垫

确保与前半部分自然衔接，保持风格一致。

请输出JSON格式：
{{
    "content": "生成的章节后半部分内容，字数不少于1500字",
    "key_events": ["后半部分的关键事件列表"],
    "character_development": {{
        "角色名": "在本部分中的成长或变化"
    }},
    "conflict_resolution": "冲突处理情况",
    "continuity_maintained": "如何保持与前文连续性",
    "is_second_half": true
}}"""

def _generate_first_half(prompt_strategy: Dict[str, Any],
                         context: Dict[str, Any],
                         previous_contents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """生成前半部分内容"""
    logger.info("开始生成前半部分内容")

    # 基础提示词模板
    base_prompt = ChatPromptTemplate.from_messages([
        ("system", _get_first_half_system_prompt()),
        ("human", "章节创作要求：{final_prompt}")
    ])

    # 带上下文的提示词模板（用于重试时）
    context_prompt = ChatPromptTemplate.from_messages([
        ("system", _get_first_half_system_prompt() + "\n\n请注意：以下提供了之前生成的内容作为参考，请确保新生成的内容在风格和情节上有所不同，避免重复。"),
        ("human", "章节创作要求：{final_prompt}\n\n参考内容（请避免重复）：\n{previous_content_summary}")
    ])

    chain = base_prompt | llm_with_json
    context_chain = context_prompt | llm_with_json

    for attempt in range(3):
        if attempt == 0:
            # 第一次尝试使用基础提示词
            response = chain.invoke({
                "writing_requirements": prompt_strategy["enhanced_advice"],
                "final_prompt": prompt_strategy["final_prompt"],
                "previous_content": previous_contents[-1] if previous_contents else ""
            })
        else:
            # 后续尝试使用带上下文的提示词
            previous_content_summary = _summarize_previous_contents(previous_contents)
            response = context_chain.invoke({
                "writing_requirements": prompt_strategy["enhanced_advice"],
                "final_prompt": prompt_strategy["final_prompt"],
                "previous_content_summary": previous_content_summary,
                "previous_content": previous_contents[-1] if previous_contents else ""
            })

        content = _parse_generation_response(response)

        # 检查内容重合
        if not previous_contents or not _check_content_overlap(
                content["content"], previous_contents
        ):
            break

        logger.warning(f"检测到内容重合，重新生成前半部分，尝试 {attempt + 1}")

        # 如果是最后一次尝试仍然重合，可以添加更严格的提示
        if attempt == 2:
            logger.warning("最后一次尝试，使用更严格的去重提示")
            previous_content_summary = _summarize_previous_contents(previous_contents)
            strict_prompt = ChatPromptTemplate.from_messages([
                ("system", _get_first_half_system_prompt() + "\n\n重要提示：之前生成的内容与现有内容过于相似，请务必创作出完全不同情节和表达方式的内容。参考以下内容但避免重复："),
                ("human", "章节创作要求：{final_prompt}\n\n请避免重复以下内容：\n{previous_content_summary}\n\n请确保生成全新的内容。")
            ])
            strict_chain = strict_prompt | llm_with_json
            response = strict_chain.invoke({
                "writing_requirements": prompt_strategy["enhanced_advice"],
                "final_prompt": prompt_strategy["final_prompt"],
                "previous_content_summary": previous_content_summary
            })
            content = _parse_generation_response(response)

    else:
        logger.error("前半部分生成达到最大重试次数")

    return content
def _summarize_previous_contents(previous_contents: List[Dict[str, Any]]) -> str:
    """总结之前的内容，用于提供给大模型作为参考"""
    if not previous_contents:
        return ""

    summaries = []
    for i, content_item in enumerate(previous_contents[-3:], 1):  # 只取最近3个内容
        summary = f"内容{i}: {content_item.get('content', '')[:200]}..."  # 截取前200字符
        summaries.append(summary)

    return "\n".join(summaries)


def _generate_second_half(prompt_strategy: Dict[str, Any],
                          context: Dict[str, Any],
                          first_half: Dict[str, Any]) -> Dict[str, Any]:
    """生成后半部分内容"""
    logger.info("开始生成后半部分内容")

    prompt = ChatPromptTemplate.from_messages([
        ("system", _get_second_half_system_prompt()),
        ("human", "章节创作要求：{final_prompt}")
    ])

    chain = prompt | llm_with_json

    response = chain.invoke({
        "writing_requirements": prompt_strategy["enhanced_advice"],
        "final_prompt": prompt_strategy["final_prompt"],
        "first_events": ", ".join(first_half["key_events"]),
        "character_dev": str(first_half["character_development"]),
        "plot_progress": first_half.get("plot_progress", ""),
        "content_preview": first_half["content"],
        "next_think": first_half.get("next_think", "")
    })

    return _parse_generation_response(response)

def _parse_generation_response(response) -> Dict[str, Any]:
    """解析生成响应"""
    try:
        return response
    except Exception as e:
        logger.error(f"生成响应解析错误: {e}")
        return {
            "content": str(response),
            "key_events": ["内容生成完成"],
            "character_development": {},
            "plot_progress": "情节推进",
            "conflict_resolution": "待分析"
        }

def _merge_character_development(first_dev: Dict[str, str],
                                 second_dev: Dict[str, str]) -> Dict[str, str]:
    """合并角色发展信息"""
    merged = {}

    for char, dev in first_dev.items():
        merged[char] = f"前半部分: {dev}"

    for char, dev in second_dev.items():
        if char in merged:
            merged[char] += f" | 后半部分: {dev}"
        else:
            merged[char] = f"后半部分: {dev}"

    return merged

def _get_overlap_check_system_prompt() -> str:
    """获取重合检查系统提示词"""
    return """你是一位专业的内容审核员。你的任务是判断新内容是否与之前的章节内容存在显著重合或重复。

判断标准：
1. 是否有相同的情节或事件描述
2. 是否有相同的对话内容  
3. 是否有相似的场景描写
4. 是否有重复的角色行为模式

请仔细对比新内容和之前的章节内容，如果发现明显的重合或重复，请回答"YES"，否则回答"NO"。

请严格按照以下JSON格式输出：
{{
    "overlap_detected": "YES" or "NO",
    "reason": "重合原因说明"
}}"""

def _check_content_overlap(new_content: str, previous_contents: List[Dict[str, Any]]) -> bool:
    """检查内容是否重合"""
    if not previous_contents:
        return False

    prompt = ChatPromptTemplate.from_messages([
        ("system", _get_overlap_check_system_prompt()),
        ("human", """新内容：
{new_content}

之前章节内容：
{previous_contents}""")
    ])

    chain = prompt | llm_with_json

    previous_content_str = "\n\n".join([
        f"第{pc['chapter_number']}章 {pc['title']}:\n{pc['content'][:1000]}"
        for pc in previous_contents
    ])

    try:
        response = chain.invoke({
            "new_content": new_content[:2000],
            "previous_contents": previous_content_str
        })

        if response.get("overlap_detected") == "YES":
            logger.warning(f"检测到内容重合: {response.get('reason', '')}")
            return True
        return False

    except Exception as e:
        logger.error(f"重合检查失败: {e}")
        return False

def _get_model_filter(previous_contents: List[Dict[str, Any]],
                      current_content: str) :
    """获取模型过滤器，用于优化当前内容与前序内容的衔接"""
    if not previous_contents or not current_content:
        return ""

    # 获取最近的章节内容作为参考
    recent_content = previous_contents[-1] if previous_contents else {}

    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的小说内容优化器。你的任务是优化当前章节内容，使其与前一章节更好地衔接。
        
优化要求：
1. 保持故事逻辑连贯性
2. 确保角色状态一致性
3. 平滑过渡场景转换
4. 保持文风统一
5. 不改变核心情节走向"""),
        ("human", """前一章节内容：
{previous_content}

当前章节内容：
{current_content}

请优化当前章节内容，使其与前一章节更好地衔接，并指出主要修改点。
直接输出修改后的内容，不要解释
""")
    ])

    chain = prompt | llm

    try:
        response = chain.invoke({
            "previous_content": recent_content.get("content", ""),  # 限制长度
            "current_content": current_content
        })

        return response.content
    except Exception as e:
        logger.error(f"模型过滤器执行失败: {e}")
        return ""

def content_generator_node(state: WritingEngineState) -> Dict[str, Any]:
    """节点3：内容生成"""
    logger.info("开始生成章节内容")

    prompt_strategy = state["prompt_strategy"]
    context = state["context_data"]
    world_kb = state["world_kb"]
    chapter_number = context["current_chapter"]['chapter_number']

    # 获取前几章内容用于重合检查
    previous_contents = _get_previous_contents(world_kb, chapter_number)

    # 第一次生成：前半部分
    first_half = _generate_first_half(prompt_strategy, context, previous_contents)

    # 第二次生成：后半部分
    second_half = _generate_second_half(prompt_strategy, context, first_half)

    # 合并内容
    combined_content = first_half["content"] + "\n\n" + second_half["content"]
    # 构建模型过滤器，使得当前生成的内容与上一张更具备连续性

    # 保存到知识库
    try:
        world_kb.add_chapter_content(chapter_number, combined_content)
    except Exception as e:
        logger.error(f"保存章节内容错误: {e}")

    # 构建返回结果
    generated_content = {
        "content": combined_content,
        "key_events": first_half["key_events"] + second_half["key_events"],
        "character_development": _merge_character_development(
            first_half["character_development"],
            second_half["character_development"]
        ),
        "conflict_resolution": second_half.get("conflict_resolution", ""),
        "plot_progress": first_half.get("plot_progress", ""),
        "total_estimated_words": len(combined_content),
        "generation_stages": {
            "first_half": first_half["key_events"],
            "second_half": second_half["key_events"]
        }
    }

    logger.info(f"内容生成完成，估计总字数: {len(combined_content)}")

    return {
        "generated_content": generated_content,
        "next_step": "quality_evaluator"
    }

# ==================== 质量评估器 ====================

def _get_evaluation_system_prompt() -> str:
    """获取质量评估系统提示词"""
    return """你是一位资深编辑。请评估以下内容的写作质量。
    
评估维度：
1. 内容一致性（与章节目标的匹配度）
2. 角色一致性（是否符合角色设定）
3. 写作技巧（文笔、节奏、张力）  
4. 情节推进（是否有效推进故事）

请输出JSON格式：
{{
    "overall_score": 0-100的总体评分,
    "consistency_score": 一致性评分,
    "character_score": 角色一致性评分, 
    "writing_technique_score": 写作技巧评分,
    "plot_advancement_score": 情节推进评分,
    "strengths": ["优点1", "优点2"],
    "improvement_suggestions": ["改进建议1", "建议2"],
    "revision_needed": true/false
}}"""

def _get_default_evaluation() -> Dict[str, Any]:
    """获取默认评估结果"""
    return {
        "overall_score": 70,
        "consistency_score": 75,
        "character_score": 70,
        "writing_technique_score": 65,
        "plot_advancement_score": 80,
        "strengths": ["内容完整", "基本符合目标"],
        "improvement_suggestions": ["可以加强细节描写", "角色对话可以更个性化"],
        "revision_needed": False
    }

def quality_evaluator_node(state: WritingEngineState) -> Dict[str, Any]:
    """节点4：生成质量评估"""
    logger.info("开始评估内容质量")

    generated_content = state["generated_content"]
    context = state["context_data"]
    prompt_strategy = state["prompt_strategy"]

    prompt = ChatPromptTemplate.from_messages([
        ("system", _get_evaluation_system_prompt()),
        ("human", """章节目标：{chapter_goal}
生成内容：{content}
写作策略：{strategy}""")
    ])

    chain = prompt | llm_with_json

    for attempt in range(3):
        try:
            response = chain.invoke({
                "chapter_goal": context["current_chapter"]["chapter_goal"],
                "content": generated_content["content"],
                "strategy": prompt_strategy["name"]
            })
            evaluation_data = response
            break
        except Exception as e:
            logger.error(f"质量评估失败，尝试 {attempt + 1}: {e}")
            evaluation_data = _get_default_evaluation()
    else:
        evaluation_data = _get_default_evaluation()

    logger.info(f"质量评分: {evaluation_data['overall_score']}/100")

    return {
        "quality_score": evaluation_data["overall_score"],
        "quality_evaluation": evaluation_data,
        "next_step": "revision_decider"
    }

# ==================== 修订决策器 ====================

def revision_decider_node(state: WritingEngineState) -> Dict[str, Any]:
    """节点5：修订决策"""
    quality_score = state["quality_score"]
    iteration_count = state.get("iteration_count", 0)

    if quality_score >= 80:  # 高质量，直接通过
        next_step = "finalize_output"
    elif iteration_count >= 3:  # 达到最大迭代次数
        next_step = "finalize_output"
    else:  # 中等质量，小修小改
        next_step = "content_generator"

    logger.info(f"迭代次数: {iteration_count}, 决策: {next_step}")

    return {
        "next_step": next_step,
        "iteration_count": iteration_count + 1
    }

# ==================== 迭代优化器 ====================

def _get_optimization_system_prompt() -> str:
    """获取迭代优化系统提示词"""
    return """根据质量评估反馈优化写作策略。
    
原策略：{current_strategy}
质量反馈：{feedback}

请提供优化后的策略建议，重点关注改进领域。
输出JSON格式：
{{
    "optimized_approach": "优化后的写作方法",
    "focus_improvements": ["需要重点改进的领域1", "领域2"],
    "adjusted_techniques": ["调整后的写作技巧1", "技巧2"]
}}"""

def iterative_optimizer_node(state: WritingEngineState) -> Dict[str, Any]:
    """节点6：迭代优化器"""
    logger.info("开始执行迭代优化")

    quality_evaluation = state["quality_evaluation"]
    current_strategy = state["prompt_strategy"]

    prompt = ChatPromptTemplate.from_messages([
        ("system", _get_optimization_system_prompt()),
        ("human", "请优化写作策略")
    ])

    chain = prompt | llm_with_json

    try:
        response = chain.invoke({
            "current_strategy": json.dumps(current_strategy, ensure_ascii=False),
            "feedback": json.dumps(quality_evaluation, ensure_ascii=False)
        })
        optimization = response
    except Exception as e:
        logger.error(f"迭代优化失败: {e}")
        optimization = {
            "optimized_approach": "加强细节描写和角色一致性",
            "focus_improvements": ["角色对话", "情节连贯性"],
            "adjusted_techniques": ["更细致的角色心理描写", "加强场景氛围营造"]
        }

    # 更新策略
    optimized_strategy = current_strategy.copy()
    optimized_strategy.update(optimization)

    logger.info(f"优化重点: {', '.join(optimized_strategy['focus_improvements'])}")

    return {
        "prompt_strategy": optimized_strategy,
        "next_step": "content_generator"
    }