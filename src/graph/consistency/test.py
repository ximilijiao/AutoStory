from src.graph.consistency.checker import ConsistencyChecker


def test_consistency_checker():
    """测试一致性检查器"""

    # 创建测试数据
    test_content = {
        "content": """李维博士在实验室爆炸后醒来，发现自己身处一个陌生的世界。他遇到一个名叫张无忌的剑客，对方教他御剑飞行。
        
        "这不符合空气动力学原理！"李维惊讶地说道。
        
        张无忌大笑："在这里，科学要让位于修仙之道！"
        
        李维决定用他的科学知识来解析这个世界的奥秘。""",
        "word_count": 120,
        "key_events": ["穿越", "遇到张无忌", "学习御剑飞行"],
        "character_development": {"李维": "开始接受修仙世界"},
        "conflict_resolution": "科学思维与修仙文明的初次碰撞"
    }

    test_context = {
        "current_chapter": {
            "number": 1,
            "title": "实验室爆炸",
            "goal": "主角穿越到修真世界，开始适应新环境",
            "tension_level": 4,
            "core_conflict": "现代科学思维与修真世界的碰撞"
        },
        "story_meta": {
            "volume_title": "科学修仙的崛起",
            "chapter_group": "初临异世"
        }
    }

    # 创建简单知识库
    class TestWorldKB:
        def query_characters(self):
            return [{
                'name': '李维',
                'description': '理性、逻辑至上的科学家',
                'current_belief': '坚信科学可以解释一切',
                'current_goal': '理解这个世界的规则'
            }]

    # 运行一致性检查
    checker = ConsistencyChecker()
    test_kb = TestWorldKB()

    result = checker.check_consistency(test_content, test_kb, test_context)

    # 生成报告
    report_path = checker.generate_markdown_report(result, "test_consistency_report.md")

    # 输出关键信息
    report = result["conflict_report"]
    print(f"\n📊 检查结果:")
    print(f"   评分: {report['summary']['overall_consistency_score']}/100")
    print(f"   等级: {report['summary']['consistency_level']}")
    print(f"   主要问题: {report['recommendations'][0] if report['recommendations'] else '无'}")

    return result

if __name__ == "__main__":
    test_consistency_checker()