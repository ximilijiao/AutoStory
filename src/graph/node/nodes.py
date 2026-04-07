import json
import os.path
from pathlib import Path

from langgraph.constants import END
from langgraph.graph import StateGraph

from src.graph.agent import GeneralJsonAgent
from src.graph.types import StoryBrainState

from src.logger import logger
from src.utils.output_process import OutputProcessor

logger = logger.getChild(__name__)
from langchain_core.prompts import ChatPromptTemplate


def create_creative_brief_node(state: StoryBrainState):
    """节点1：将用户想法转化为创作简报"""
    logger.info("执行节点: 主题与风格锚定")

    # response = GeneralJsonAgent("creative_brief", {"idea": state["user_idea"]}).execute([])
    # 加载json文件
    response = ""
    try:
        # creative_brief =  {
        #     "core_concept": "社畜江不凡携带游戏面板穿越修仙界，必须完成规模与难度层层加码的公开晋升仪式，在万众瞩目下打破常规、震撼世人，走出一条装逼与变强相辅相成的另类仙途",
        #     "central_theme": ["规则重构与认知颠覆", "公众认可与个人实力", "高调装逼与险中求胜"],
        #     "protagonist_profile": "前职场老好人江不凡穿越后彻底解放天性，成为追求刺激的表演型冒险家，凭借游戏面板的战局解析能力，精于设计震撼全场的华丽破局方式",
        #     "tone": "高燃热血与爽快装逼并存，在传统修仙背景下上演一场场精心策划的“奇迹秀”，紧张中充满期待感",
        #     "style_reference": "《轮回乐园》的仪式感与《诡秘之主》的晋升体系碰撞，结合《全职高手》的炫技操作与《大王饶命》的装逼艺术，形成独特的表演式修仙风格"
        # }
        creative_brief = {
            "project_title": "《面板之外：我在异界主持飞升仪式》",
            "elevator_pitch": "当别人的修仙靠闭关，他的修仙靠‘直播’——杀怪攒经验只是开始，真正突破时，他得在众目睽睽下完成一场让天地失色的‘飞升秀’。",
            "core_concept": {
                "logline": "地球游戏策划穿越到玄天大陆，自带唯一玩家面板，杀怪就能攒经验，却必须亲手设计并公开完成一场比一场炸裂的‘境界仪式’才能升级，否则等级锁死。",
                "unique_selling_point": "全网唯一把‘升级仪式’做成大型真人秀的修仙文：每阶突破=一次全民围观的高概念秀，主角既是修士又是总导演，爽点=战力＋流量双爆炸。",
                "target_audience": "18-35岁轻玄幻读者，爱游戏数值、爱看‘人前显圣’、对境界压制与反杀桥段毫无抵抗力的男频核心用户。"
            },
            "protagonist_profile": {
                "persona": "前地球手游策划·数据控·仪式感疯子·人前显圣重度爱好者",
                "motivation": "最初只想回地球，后来发现自己设计的仪式在改写世界规则，于是野心膨胀：要把整片大陆升级成自己的‘大型资料片’，最终成为‘版本之神’。",
                "fatal_flaw": "对完美仪式的偏执：宁可延后升级，也要把仪式效果拉到100分，导致多次陷入‘等级封印’的死局。",
                "core_ability": "玩家面板（仅他可见）＋仪式编辑权限（可自定义突破仪式内容与奖励倍数）。限制：1.仪式一旦发布必须公开完成，失败永久失去该境界；2.观众‘震撼值’直接决定经验倍率，若观众判定‘套路老套’收益归零。"
            },
            "worldview_conflict": {
                "worldview": "玄天大陆原生修士靠‘感悟天地’突破，天道奖励私下发放；穿越者却强制公开‘天幕直播’，把原本私密的神迹做成广场秀，逐渐撬动天道权限。",
                "central_conflict": "土著高阶修士恐惧‘仪式泄密’会瓦解自身神圣性，联手封杀主角；主角必须让每一场仪式更炸、更不可复制，才能既升级又活下去。",
                "power_system": "传统筑基-金丹-元婴-化神-合体-大乘，每阶10级小成。穿越者需额外完成‘仪式任务’：①收集特定‘观众情绪值’②制造天地异象③击败同阶‘守旧者’投影。仪式完成度越高，面板奖励额外词条（如暴击率＋稀有法则碎片）。"
            },
            "execution_guide": {
                "opening_hook": "第一章3000字内：主角刚攒满筑基经验，却被宗门当众判为‘伪灵根’逐出山门；夜间他开启面板，发布第一个公开仪式——‘百丈飞剑，悬顶筑基’，并故意把地点选在宗门广场，引来全宗围观。",
                "tonal_reference": "《全球高武》的爽利节奏＋《这游戏太真实了》的第四天灾幽默，再注入《儒道至圣》的‘文斗装×’味，确保每章都有‘数据跳字’＋‘群众惊呼’的双重爽点。",
                "theme_tags": ["境界仪式真人秀", "第四天灾", "数据修仙", "人前显圣", "版本更新流"]
            },
            "commercial_assessment": {
                "market_viability": "升级仪式＝天然‘副本’与高潮点，可无缝复制‘地图－拉仇恨－公演－反杀’模板，节奏高度可控；同时契合短视频二创（每阶仪式都可剪成1分钟高燃预告），具备出圈潜力。",
                "potential_risks": [
                    "1. 仪式创意枯竭：高阶重复低阶套路会导致爽感衰减，需提前埋设‘世界规则升级’与‘多文明仪式库’。",
                    "2. 战力通胀与观众阈值同步飙升：后期若仪式规模跟不上主角等级，会出现‘震撼值’喂不饱的崩盘，需设置‘观众群体迭代’（从人类到天魔到天道本身）。",
                    "3. 土著势力工具人化：高阶修士若只负责‘被打脸’，将弱化世界观厚度，建议为每阶守旧者设计独立信念与仪式对抗，形成‘理念之争’而非单纯战力之争。"
                ]
            }
        }
    except:
        # 如果LLM没有返回纯JSON，尝试提取
        creative_brief = {
            "core_concept": "科学修仙的探索",
            "central_theme": ["科学与玄学的碰撞", "知识就是力量"],
            "protagonist_profile": "理性、逻辑至上的科学家",
            "tone": "轻松幽默、脑洞大开",
            "style_reference": "他用化学方程式分析丹药成分，用物理定律优化飞剑遁速..."
        }

    return {
        "creative_brief": creative_brief,
        "next_step": "generate_story_blueprint"
    }


def generate_story_blueprint_node(state: StoryBrainState):
    """节点2：生成三层故事蓝图"""

    logger.info("执行节点: 故事蓝图生成")

    creative_brief = state["creative_brief"]

    # response = GeneralJsonAgent("generate_story_blueprint", {"brief": creative_brief}).execute([])

    with open(os.path.abspath("./")+os.sep+"creative_brief.json", "r", encoding="utf-8") as file:
        response = json.load(file)
    try:
        story_blueprint = response
    except:
        # 降级方案
        logger.error("执行节点: 故事蓝图生成 json解析失败")
        return {
            "next_step": END
        }

    return {
        "story_blueprint": story_blueprint,
        "next_step": "generate_character_arcs"
    }


def generate_character_arcs_node(state: StoryBrainState):
    """节点3：生成角色成长弧光"""

    logger.info("执行节点: 角色弧光规划")

    creative_brief = state["creative_brief"]
    story_blueprint = state["story_blueprint"]
    response = GeneralJsonAgent("generate_character",
                                {"brief": creative_brief, "blueprint": story_blueprint}).execute([])

    try:
        character_arcs = response
    except:
        character_arcs = {
            "protagonist": {
                "name": "李维",
                "initial_state": {
                    "belief": "万物皆可由科学解释",
                    "flaw": "过于理性，忽视情感",
                    "goal": "回到原世界"
                },
                "final_state": {
                    "belief": "科学与玄学是不同认知路径",
                    "flaw_overcome": "学会共情与信任",
                    "goal": "建立新文明"
                },
                "milestones": [
                    {
                        "at_plot_point": "第一卷结束",
                        "change": "开始承认有无法解释的现象"
                    }
                ]
            }
        }

    return {
        "character_arcs": character_arcs,
        "next_step": END
    }


def generate_tension_curve_node(state: StoryBrainState):
    """节点4：生成叙事张力曲线"""

    print("📊 执行节点: 张力规划")

    story_blueprint = state["story_blueprint"]

    # 提取所有章节信息
    response = {"tension_curve": []}
    chapters_list = []
    for volume_key, volume_data in story_blueprint.items():

        if volume_key.startswith("volume_") and isinstance(volume_data, dict):
            for group in volume_data.get("chapter_groups", []):
                chapters = []
                for chapter in group.get("chapters", []):
                    chapters.append({
                        "volume": volume_key,  # 添加卷信息
                        "chapter_number": chapter["chapter_number"],
                        "title": chapter["title"],
                        "goal": chapter["goal"]
                    })
                    chapters_list.append({
                        "volume": volume_key,  # 添加卷信息
                        "chapter_number": chapter["chapter_number"],
                        "title": chapter["title"],
                        "goal": chapter["goal"]
                    })
                # 为每个卷生成张力曲线，添加重试机制
                max_retries = 3
                retry_count = 0
                tension_curve = None

                while retry_count < max_retries:
                    try:
                        tension_curve = GeneralJsonAgent("generate_tension_curve", {"chapters": chapters}).execute([])['tension_curve']
                        break  # 成功获取结果，跳出重试循环
                    except Exception as e:
                        retry_count += 1
                        logger.warning(f"生成张力曲线失败 (尝试 {retry_count}/{max_retries}): {str(e)}")
                        if retry_count >= max_retries:
                            logger.error(f"生成张力曲线失败，已达到最大重试次数 ({max_retries})")
                            # 使用降级方案
                            tension_curve = []
                            for i, chapter in enumerate(chapters):
                                level = (i % 3) + 2  # 在2-4级之间循环
                                tension_curve.append({
                                    "chapter_number": chapter["chapter_number"],
                                    "title": chapter["title"],
                                    "tension_level": level,
                                    "reason": "自动分配（降级方案）"
                                })
                            break
                        else:
                            # 等待一段时间再重试
                            import time
                            time.sleep(1)

                response["tension_curve"].extend(tension_curve)


    try:
        tension_data = response
    except:
        # 简单的降级方案：交替分配张力
        tension_data = {"tension_curve": []}
        for i, chapter in enumerate(chapters_list):
            level = (i % 3) + 2  # 在2-4级之间循环
            tension_data["tension_curve"].append({
                "chapter_number": chapter["chapter_number"],
                "title": chapter["title"],
                "tension_level": level,
                "reason": "自动分配"
            })
    processor = OutputProcessor()
    state["tension_curve"] = tension_data["tension_curve"]

    # 1. 生成所有输出文件（原有逻辑）
    # files = processor.save_structured_data(state)

    # 2. 生成人类可读摘要（原有逻辑）
    report = processor.generate_human_readable_report(state)

    # 3. 把摘要写进 Markdown 文件
    md_path = Path("story_summary.md")
    with md_path.open("w", encoding="utf-8") as f:
        f.write(report)
    return {
        "tension_curve": tension_data["tension_curve"],
        "next_step": "finalize_output"
    }

