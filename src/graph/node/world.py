from typing import Dict

from src.database.data import Location, Character
from src.database.world_knowledge import WorldKnowledgeBase
from src.graph.types import StoryBrainState


def initialize_world_kb_node(state: StoryBrainState):
    """节点5：初始化世界知识库"""

    print("🌍 执行节点: 初始化世界知识库")

    creative_brief = state["creative_brief"]
    story_blueprint = state["story_blueprint"]
    character_arcs = state["character_arcs"]

    # 创建世界知识库实例
    world_kb = WorldKnowledgeBase()

    # 从故事蓝图初始化
    world_kb.initialize_from_blueprint(creative_brief, story_blueprint, character_arcs)

    # 基于故事蓝图添加更多世界元素
    _add_world_elements_from_blueprint(world_kb, story_blueprint)

    return {
        "world_kb": world_kb,
        "world_initialized": True,
        "next_step": "validate_world_consistency"
    }


def _add_world_elements_from_blueprint(world_kb: WorldKnowledgeBase, blueprint: Dict):
    """从故事蓝图提取更多世界元素"""

    # 分析第一卷的章节目标，提取潜在的世界元素
    volume_1 = blueprint.get("volume_1", {})
    for chapter_group in volume_1.get("chapter_groups", []):
        for chapter in chapter_group.get("chapters", []):
            goal = chapter.get("goal", "").lower()

            # 根据章节目标推断世界元素
            if "宗门" in goal or "考核" in goal:
                # 添加宗门相关角色
                world_kb.add_character(Character(
                    id="char_002",
                    name="云长老",
                    description="青云宗外门长老，负责弟子考核",
                    attributes={"intelligence": 80, "strength": 85, "wisdom": 90},
                    relationships={"char_001": "考核官"},
                    inventory=["考核令牌", "传讯玉简"],
                    skills=["修为鉴定", "阵法布置"],
                    current_state={"location": "loc_002", "health": "良好"},
                    background="青云宗资深长老"
                ))

                # 添加宗门地点
                world_kb.add_location(Location(
                    id="loc_002",
                    name="青云宗山门",
                    description="修仙宗门青云宗的山门，气势恢宏",
                    type="宗门",
                    connections=["loc_001"],
                    features={"灵气浓度": "浓郁", "安全等级": "高"}
                ))

            if "实验" in goal or "制造" in goal:
                # 添加初始物品
                world_kb.add_artifact(Artifact(
                    id="art_001",
                    name="基础炼丹炉",
                    description="普通的炼丹炉，适合初学者使用",
                    type="工具",
                    attributes={"品质": "普通", "耐久": 100},
                    owner="char_001",
                    location="loc_001"
                ))


def validate_world_consistency_node(state: StoryBrainState):
    """节点6：验证世界一致性"""

    print("🔍 执行节点: 验证世界一致性")

    world_kb = state["world_kb"]
    story_blueprint = state["story_blueprint"]
    character_arcs = state["character_arcs"]

    # 执行一致性检查
    issues = []

    # 检查1: 主角是否存在
    if "char_001" not in world_kb.characters:
        issues.append("❌ 主角未在知识库中创建")

    # 检查2: 起始地点是否存在
    if "loc_001" not in world_kb.locations:
        issues.append("❌ 起始地点未在知识库中创建")

    # 检查3: 验证角色弧光与知识库的一致性
    protagonist_arc = character_arcs["protagonist"]
    protagonist = world_kb.get_character("char_001")

    if protagonist:
        # 检查初始信念是否匹配
        initial_belief = protagonist_arc["initial_state"]["belief"]
        if "科学" in initial_belief and "科学思维" not in protagonist.skills:
            issues.append("⚠️ 主角技能与初始信念不匹配")

    # 输出检查结果
    if issues:
        print("发现一致性问题:")
        for issue in issues:
            print(f"  {issue}")
    else:
        print("✅ 世界知识库一致性验证通过")

    # 输出世界状态摘要
    world_state = world_kb.get_world_state()
    print(f"📊 世界状态: {world_state}")

    return {
        "next_step": "finalize_output"
    }
