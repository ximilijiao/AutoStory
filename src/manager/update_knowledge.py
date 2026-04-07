import json
import logging
import re
import sqlite3
from datetime import datetime
from typing import Dict, Any, List, Tuple

from langchain_core.prompts import ChatPromptTemplate

from src.llms.llm import llm, llm_with_json


class KnowledgeBaseUpdater:
    """知识库动态更新器 - 完整实现"""

    def __init__(self):
        self.update_history = []

    def extract_new_facts_from_chapter(self, chapter_content: Dict, chapter_number: int,world_kb) -> Dict[str, Any]:
        """从章节内容中提取新事实 - 增强版本"""

        content_text = chapter_content.get("content", "")
        key_events = chapter_content.get("key_events", [])
        character_development = chapter_content.get("character_development", {})
        characters = world_kb.query_characters()
        events = world_kb.query_events()
        locations = world_kb.query_locations()
        extraction_prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个专业的事实提取专家。请从小说章节中提取需要记录到知识库的新信息。
        
        当前已有角色信息和地点信息，以及事件信息
        {characters}
        {events}
        {locations}
        提取要求：
        1. 新角色：只提取有名字且可能再次出现的角色
        2. 角色发展：提取信念、目标、能力、关系的显著变化
        3. 新设定：提取可能影响后续故事的新地点、物品、组织
        4. 关键事件：提取推动情节发展的重要事件
        
        输出JSON格式：
        {{
            "new_characters": [
                {{
                    "name": "角色名",
                    "description": "角色描述和特点",
                    "role": "主角/配角/反派",
                    "first_appearance": 首次出现章节,
                    "significance": "重要性等级(1-5)",
                    "initial_belief": "初始信念",
                    "initial_flaw": "初始缺陷",
                    "initial_goal": "初始目标"
                }}
            ],
            "character_developments": [
                {{
                    "character_name": "角色名",
                    "attribute_changed": "belief/goal/ability/relationship",
                    "old_value": "原来的值",
                    "new_value": "新的值", 
                    "change_reason": "变化原因",
                    "confidence": "置信度(0-1)"
                }}
            ],
            "new_locations": [
                {{
                    "name": "地点名",
                    "description": "详细描述",
                    "type": "城市/宗门/秘境/森林等",
                    "notable_features": ["特征1", "特征2"],
                    "danger_level": 危险等级(1-5),
                    "accessibility": "public/protected/hidden/forbidden"
                }}
            ],
            "key_events": [
                {{
                    "event_id": "唯一事件ID",
                    "title": "事件标题",
                    "description": "事件描述",
                    "chapter": 章节号,
                    "involved_characters": ["角色1", "角色2"],
                    "location": "发生地点",
                    "event_type": "战斗/对话/发现/转折等",
                    "consequences": ["影响1", "影响2"],
                    "importance": "重要性等级(1-5)",
                    "timestamp": "事件时间戳"
                }}
            ],
            "relationship_changes": [
                {{
                    "character_a": "角色A",
                    "character_b": "角色B", 
                    "old_relationship": "原有关系",
                    "new_relationship": "新关系",
                    "change_cause": "关系变化原因"
                }}
            ]
        }}"""),
                ("human", "章节内容：{content}\n章节号：{chapter_num}")
            ])

        chain = extraction_prompt | llm_with_json
        mark = True
        max_length = 0
        while (mark and max_length < 4):
            try:
                response = chain.invoke({
                    "characters": characters,
                    "events": events,
                    "locations": locations,
                    "content": content_text,
                    "chapter_num": chapter_number
                })
                extracted_data = response
                mark = False
                # 验证提取的数据
                return self._validate_extracted_data(extracted_data, chapter_number)
            except Exception as e:
                max_length += 1
                logging.error(e)
        return self._fallback_extraction(content_text, chapter_number, key_events, character_development)

    def _validate_extracted_data(self, data: Dict, chapter_number: int) -> Dict:
        """验证提取的数据"""
        validated = {
            "new_characters": [],
            "character_developments": [],
            "new_locations": [],
            "key_events": [],
            "relationship_changes": []
        }

        # 验证新角色
        for char in data.get("new_characters", []):
            if char.get("name") and len(char["name"]) >= 2:
                char["first_appearance"] = chapter_number
                validated["new_characters"].append(char)

        # 验证角色发展
        for dev in data.get("character_developments", []):
            if (dev.get("character_name") and
                    dev.get("attribute_changed") in ["belief", "goal", "ability", "relationship"]):
                validated["character_developments"].append(dev)

        # 验证其他数据...
        validated["new_locations"] = data.get("new_locations", [])
        validated["key_events"] = data.get("key_events", [])
        validated["relationship_changes"] = data.get("relationship_changes", [])

        return validated

    def _fallback_extraction(self, content: str, chapter_number: int, key_events: List,
                             character_development: Dict) -> Dict:
        """降级事实提取方案"""
        print("⚠️  使用降级事实提取方案")

        # 简单的新角色识别（中文名字模式）
        name_pattern = r'[李王张刘陈杨赵黄周吴郑孙马朱胡郭何高林罗梁宋唐许韩冯邓曹彭曾萧董袁潘于蒋蔡余杜叶程苏魏吕丁沈任姚卢姜崔钟谭陆汪范金石廖熊金陆郝孔白康毛邱秦江史顾侯邵孟龙万段雷钱汤尹黎易常武乔贺赖龚文][\u4e00-\u9fa5]{1,2}'
        mentioned_names = list(set(re.findall(name_pattern, content)))

        new_chars = []
        for name in mentioned_names:
            new_chars.append({
                "name": name,
                "description": f"在第{chapter_number}章中新出现的角色",
                "role": "配角",
                "first_appearance": chapter_number,
                "significance": 2
            })

        return {
            "new_characters": new_chars,
            "character_developments": [],
            "new_locations": [],
            "key_events": [{"event_id": f"event_{chapter_number}", "description": event, "chapter": chapter_number,
                            "importance": 3}
                           for event in key_events],
            "relationship_changes": []
        }

    def update_knowledge_base(self, chapter_content: Dict, chapter_number: int, world_kb: Any) -> Dict[str, Any]:
        """更新知识库 - 完整实现"""

        print(f"🔄 更新知识库（第{chapter_number}章）...")

        # 提取新事实
        new_facts = self.extract_new_facts_from_chapter(chapter_content, chapter_number,world_kb)

        update_results = {
            "new_characters_added": [],
            "character_updates": [],
            "new_locations_added": [],
            "events_recorded": [],
            "relationship_updates": []
        }

        # 1. 添加新角色到数据库
        for new_char in new_facts.get("new_characters", []):
            if self._should_add_character(new_char):
                success = self._add_character_to_kb(new_char, world_kb)
                if success:
                    update_results["new_characters_added"].append(new_char["name"])

        # 2. 更新角色发展
        kb_characters = world_kb.query_characters()
        char_name_map = {char['name']: char for char in kb_characters}

        for development in new_facts.get("character_developments", []):
            char_name = development["character_name"]
            if char_name in char_name_map:
                success = self._update_character_development(char_name, development, world_kb)
                if success:
                    update_results["character_updates"].append(f"{char_name}.{development['attribute_changed']}")

        # 3. 添加新地点
        for location in new_facts.get("new_locations", []):
            success = self._add_location_to_kb(location, world_kb)
            if success:
                update_results["new_locations_added"].append(location["name"])

        # 4. 记录关键事件
        for event in new_facts.get("key_events", []):
            success = self._record_event_to_kb(event, world_kb)
            if success:
                update_results["events_recorded"].append(event["event_id"])

        # 5. 更新角色关系
        for rel_change in new_facts.get("relationship_changes", []):
            success = self._update_relationship(rel_change, world_kb)
            if success:
                update_results["relationship_updates"].append(
                    f"{rel_change['character_a']}-{rel_change['character_b']}")

        # 记录更新历史
        self.update_history.append({
            "chapter": chapter_number,
            "timestamp": datetime.now().isoformat(),
            "results": update_results
        })

        print(f"✅ 知识库更新完成: {sum(len(v) for v in update_results.values())} 项更新")
        return update_results

    def _should_add_character(self, character: Dict) -> bool:
        """判断是否应该添加新角色"""
        # 只添加重要性等级>=2的角色，避免添加路人角色
        return character.get("significance", 1) >= 2 and len(character.get("name", "")) >= 2

    def _add_character_to_kb(self, character: Dict, world_kb: Any) -> bool:
        """添加新角色到知识库 - 改进版"""
        try:
            # 创建 Character 对象
            from src.database.data import Character
            new_character = Character(
                id=f"char_{character['name']}",
                name=character["name"],
                description=character.get("description", ""),
                initial_belief=character.get("initial_belief", ""),
                initial_flaw=character.get("initial_flaw", ""),
                initial_goal=character.get("initial_goal", ""),
                current_state={
                    "belief": character.get("initial_belief", ""),
                    "goal": character.get("initial_goal", ""),
                    "skills": {},
                    "relationships": {}
                }
            )

            # 调用 world_kb 的 add_character 方法
            world_kb.add_character(new_character)
            print(f"  👤 添加新角色: {character['name']}")
            return True
        except Exception as e:
            print(f"  ❌ 添加角色失败: {character['name']} - {e}")
            return False

    def _update_character_development(self, char_name: str, development: Dict, world_kb: Any) -> bool:
        """更新角色发展 - 改进版"""
        try:
            attribute = development["attribute_changed"]
            new_value = development["new_value"]

            # 获取现有角色信息
            characters = world_kb.query_characters()
            target_character = None
            for char in characters:
                if char["name"] == char_name:
                    target_character = char
                    break

            if target_character:
                conn = sqlite3.connect(world_kb.db_path)
                cursor = conn.cursor()

                # 根据不同属性类型更新
                if attribute == "belief":
                    cursor.execute('''
                        UPDATE characters 
                        SET current_belief = ? 
                        WHERE name = ?
                    ''', (new_value, char_name))
                elif attribute == "goal":
                    cursor.execute('''
                        UPDATE characters 
                        SET current_goal = ? 
                        WHERE name = ?
                    ''', (new_value, char_name))
                elif attribute == "ability":
                    # 更新技能信息
                    current_skills = target_character.get("skills", "{}")
                    try:
                        skills_dict = json.loads(current_skills) if current_skills else {}
                    except:
                        skills_dict = {}

                    # 解析新技能信息（假设new_value是技能名称）
                    skills_dict[new_value] = skills_dict.get(new_value, 0) + 1  # 技能熟练度+1

                    cursor.execute('''
                        UPDATE characters 
                        SET skills = ? 
                        WHERE name = ?
                    ''', (str(skills_dict), char_name))
                elif attribute == "relationship":
                    # 更新关系信息
                    current_relationships = target_character.get("relationships", "{}")
                    try:
                        rel_dict = json.loads(current_relationships) if current_relationships else {}
                    except:
                        rel_dict = {}

                    # 解析关系变更（假设new_value是"角色名:关系类型"格式）
                    if ":" in new_value:
                        related_char, relation_type = new_value.split(":", 1)
                        rel_dict[related_char] = relation_type

                        cursor.execute('''
                            UPDATE characters 
                            SET relationships = ? 
                            WHERE name = ?
                        ''', (str(rel_dict), char_name))

                conn.commit()
                conn.close()

                print(f"  🔄 更新角色 {char_name} 的 {attribute}: {new_value}")
                return True
            else:
                print(f"  ⚠️  未找到角色: {char_name}")
                return False
        except Exception as e:
            print(f"  ❌ 更新角色发展失败: {char_name} - {e}")
            return False

    def _add_location_to_kb(self, location: Dict, world_kb: Any) -> bool:
        """添加新地点到知识库 - 改进版"""
        try:
            # 创建 Location 对象
            from src.database.data import Location

            # 准备properties字段
            properties = {
                "notable_features": location.get("notable_features", []),
                "danger_level": location.get("danger_level", 0),
                "accessibility": location.get("accessibility", "public")
            }

            # 动态添加其他属性
            for key, value in location.items():
                if key not in ["name", "description", "type", "notable_features", "danger_level", "accessibility"]:
                    properties[key] = value

            # 创建临时对象以传递额外属性
            new_location = Location(
                id=f"loc_{location['name']}",
                name=location["name"],
                description=location.get("description", ""),
                type=location.get("type", "未知")
            )

            # 手动设置properties属性
            setattr(new_location, 'properties', properties)

            # 调用 world_kb 的 add_location 方法
            world_kb.add_location(new_location)
            print(f"  🗺️ 添加新地点: {location['name']}")
            return True
        except Exception as e:
            print(f"  ❌ 添加地点失败: {location['name']} - {e}")
            return False

    def _record_event_to_kb(self, event: Dict, world_kb: Any) -> bool:
        """记录关键事件到知识库 - 改进版"""
        try:
            # 创建 Event 对象
            from src.database.data import Event
            new_event = Event(
                id=event["event_id"],
                title=event.get("title", event["description"][:20]),
                description=event["description"],
                chapter_number=event["chapter"],
                involved_characters=event.get("involved_characters", []),
                location=event.get("location", ""),
                timestamp=event.get("timestamp", datetime.now().isoformat())
            )

            # 设置额外属性
            setattr(new_event, 'event_type', event.get("event_type", "general"))
            setattr(new_event, 'significance_level', event.get("importance", event.get("significance_level", 3)))

            # 调用 world_kb 的 add_event 方法
            world_kb.add_event(new_event)
            print(f"  📅 记录事件: {event['description'][:50]}...")
            return True
        except Exception as e:
            print(f"  ❌ 记录事件失败: {event['event_id']} - {e}")
            return False

    def _update_relationship(self, rel_change: Dict, world_kb: Any) -> bool:
        """更新角色关系 - 改进版"""
        try:
            char_a, char_b = rel_change["character_a"], rel_change["character_b"]
            new_rel = rel_change["new_relationship"]

            # 分别更新两个角色的关系
            for char_name in [char_a, char_b]:
                other_char = char_b if char_name == char_a else char_a

                # 获取现有角色信息
                characters = world_kb.query_characters()
                target_character = None
                for char in characters:
                    if char["name"] == char_name:
                        target_character = char
                        break

                if target_character:
                    conn = sqlite3.connect(world_kb.db_path)
                    cursor = conn.cursor()

                    # 获取当前关系并更新
                    current_relationships = target_character.get("relationships", "{}")
                    try:
                        rel_dict = json.loads(current_relationships) if current_relationships else {}
                    except:
                        rel_dict = {}

                    # 更新关系
                    rel_dict[other_char] = new_rel

                    cursor.execute('''
                        UPDATE characters 
                        SET relationships = ? 
                        WHERE name = ?
                    ''', (str(rel_dict), char_name))

                    conn.commit()
                    conn.close()

            print(f"  🤝 更新关系: {char_a} 和 {char_b} -> {new_rel}")
            return True
        except Exception as e:
            print(f"  ❌ 更新关系失败: {rel_change} - {e}")
            return False

    def validate_updates(self, updates: Dict) -> Tuple[bool, List[str]]:
        """验证更新的合理性"""
        issues = []

        # 检查新角色名称是否合理
        for char_name in updates.get("new_characters_added", []):
            if len(char_name) < 2:
                issues.append(f"角色名称过短: {char_name}")

        # 检查事件重要性是否合理
        for event_id in updates.get("events_recorded", []):
            # 这里可以添加更多验证逻辑
            pass

        # 检查关系更新的合理性
        for rel_update in updates.get("relationship_updates", []):
            if "->" not in rel_update:
                issues.append(f"关系更新格式错误: {rel_update}")

        return len(issues) == 0, issues

    def get_update_history(self, last_n: int = 10) -> List[Dict]:
        """获取更新历史"""
        return self.update_history[-last_n:]
