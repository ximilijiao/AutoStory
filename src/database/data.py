import json
import sqlite3
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from langchain_core.prompts import ChatPromptTemplate

from src.llms.llm import llm


@dataclass
class Character:
    """角色实体"""
    id: str
    name: str
    description: str
    initial_belief: str
    initial_flaw: str
    initial_goal: str
    current_state: Dict[str, Any]


@dataclass
class Location:
    """地点实体"""
    id: str
    name: str
    description: str
    type: str  # 宗门、城市、秘境等


@dataclass
class Event:
    """事件实体"""
    id: str
    title: str
    description: str
    chapter_number: int
    involved_characters: List[str]
    location: str
    timestamp: str


class WorldKnowledgeBase:
    """世界知识库 - 使用SQLite作为后端"""

    def __init__(self, db_path: str = "world_knowledge.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 角色表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS characters (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                initial_belief TEXT,
                initial_flaw TEXT, 
                initial_goal TEXT,
                current_belief TEXT,
                current_goal TEXT,
                relationships TEXT,
                skills TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 地点表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS locations (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                type TEXT,
                properties TEXT
            )
        ''')

        # 事件时间线表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT,
                chapter_number INTEGER,
                involved_characters TEXT,
                location TEXT,
                event_type TEXT,
                significance_level INTEGER,
                timestamp TEXT
            )
        ''')

        # # 故事大纲表
        # cursor.execute('''
        #     CREATE TABLE IF NOT EXISTS story_outline (
        #         id TEXT PRIMARY KEY,
        #         volume_title TEXT,
        #         chapter_group_title TEXT,
        #         chapter_number INTEGER,
        #         chapter_title TEXT,
        #         chapter_goal TEXT,
        #         tension_level INTEGER,
        #         core_conflict TEXT,
        #         chapter_content TEXT
        #     )
        # ''')
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS story_outline (
    id TEXT PRIMARY KEY,
    -- 层级信息
    volume_number INTEGER,
    volume_title TEXT,
    volume_core_conflict TEXT,
    volume_plot_goal TEXT,
    
    chapter_group_number INTEGER,
    chapter_group_title TEXT,
    chapter_group_conflict TEXT,
    chapter_group_goal TEXT,
    
    chapter_number INTEGER,
    chapter_title TEXT,
    chapter_core_conflict TEXT,
    -- 章节详情
    chapter_goal TEXT,
    key_events TEXT, -- JSON字符串存储事件数组
    emotional_beat TEXT,
    conflict_climax TEXT,
    ending_hook TEXT,
    foreshadowing TEXT,
    
    -- 元数据
    tension_level INTEGER,
    narrative_function TEXT,
    system_unlock TEXT,
    character_development TEXT,
    
    chapter_content TEXT,
    created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
        ''')

        conn.commit()
        conn.close()

    def initialize_from_story_brain(self, story_brain_output: Dict[str, Any]):
        """从故事大脑输出初始化知识库"""

        print("🗃️ 初始化世界知识库...")

        # 提取角色信息
        character_arcs = story_brain_output["character_arcs"]
        protagonist = character_arcs["protagonist"]

        # 插入主角
        self.add_character(Character(
            id="protagonist",
            name=protagonist["name"],
            description=str(story_brain_output["creative_brief"]["protagonist_profile"]),
            initial_belief=protagonist["initial_state"]["belief"],
            initial_flaw=protagonist["initial_state"]["flaw"],
            initial_goal=protagonist["initial_state"]["goal"],
            current_state=protagonist["initial_state"]
        ))

        # 插入故事大纲
        blueprint = story_brain_output["story_blueprint"]

        for vol_key, volume in blueprint.items():
            if vol_key.startswith('volume_'):
                volume_number = int(vol_key.split('_')[1])  # 提取卷号

                for group_index, group in enumerate(volume.get('chapter_groups', []), 1):
                    for chapter in group.get('chapters', []):
                        # 生成唯一ID

                        # 插入到单表中
                        self.add_chapter_outline(
                            # 卷信息
                            volume_number=volume_number,
                            volume_title=volume["title"],
                            volume_core_conflict=volume.get("core_conflict", ""),
                            volume_plot_goal=volume.get("plot_goal", ""),

                            # 章组信息
                            chapter_group_number=group_index,
                            chapter_group_title=group["title"],
                            chapter_group_conflict=group.get("core_conflict", ""),
                            chapter_group_goal=group.get("plot_goal", ""),

                            # 章节基本信息
                            chapter_number=chapter["chapter_number"],
                            chapter_title=chapter["title"],
                            chapter_core_conflict=chapter.get("core_conflict", ""),

                            # 章节详情
                            chapter_goal=chapter.get("goal", ""),
                            key_events=json.dumps(chapter.get("key_events", []), ensure_ascii=False),
                            emotional_beat=chapter.get("emotional_beat", ""),
                            conflict_climax=chapter.get("conflict_climax", ""),
                            ending_hook=chapter.get("ending_hook", ""),
                            foreshadowing=chapter.get("foreshadowing", ""),

                            narrative_function=group.get("narrative_function", ""),
                            system_unlock=volume.get("system_unlock", ""),
                            character_development=volume.get("character_development", ""),
                            chapter_content=""  # 初始为空，后续生成,
                        )

        print(f"✅ 知识库初始化完成！")
        print(f"   - 角色数量: 1")
    def add_character(self, character: Character):
        """添加角色到知识库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO characters 
            (id, name, description, initial_belief, initial_flaw, initial_goal, current_belief, current_goal)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            character.id, character.name, character.description,
            character.initial_belief, character.initial_flaw, character.initial_goal,
            character.initial_belief, character.initial_goal  # 初始时当前状态与初始状态相同
        ))

        conn.commit()
        conn.close()

    def add_location(self, location: Location):
        """添加地点到知识库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO locations 
            (id, name, description, type, properties)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            location.id, location.name, location.description,
            location.type, json.dumps(getattr(location, 'properties', {}))
        ))

        conn.commit()
        conn.close()

    def add_event(self, event: Event):
        """添加事件到知识库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO events 
            (id, title, description, chapter_number, involved_characters, location, event_type, significance_level, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            event.id, event.title, event.description,
            event.chapter_number, str(event.involved_characters),
            event.location, getattr(event, 'event_type', ''),
            getattr(event, 'significance_level', 0), event.timestamp
        ))

        conn.commit()
        conn.close()

    def add_chapter_outline(self,
                            volume_title: str,
                            chapter_group_title: str,
                            chapter_number: int,
                            chapter_title: str,
                            chapter_goal: str,
                            chapter_core_conflict: str,
                            # 新增字段
                            volume_number: int = None,
                            volume_core_conflict: str = None,
                            volume_plot_goal: str = None,
                            chapter_group_number: int = None,
                            chapter_group_conflict: str = None,
                            chapter_group_goal: str = None,
                            key_events: str = None,
                            emotional_beat: str = None,
                            conflict_climax: str = None,
                            ending_hook: str = None,
                            foreshadowing: str = None,
                            narrative_function: str = None,
                            system_unlock: str = None,
                            character_development: str = None,
                            chapter_content: str = None):
        """添加章节大纲到单表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 生成唯一ID：卷号_组号_章节号
        outline_id = f"{volume_number or 1}_{chapter_group_number or 1}_{chapter_number:03d}"

        cursor.execute('''
            INSERT OR REPLACE INTO story_outline 
            (id,  volume_number, volume_title, volume_core_conflict, volume_plot_goal,
             chapter_group_number, chapter_group_title, chapter_group_conflict, chapter_group_goal,
             chapter_number, chapter_title, chapter_goal, key_events, emotional_beat,
             conflict_climax, ending_hook, foreshadowing, narrative_function,
             system_unlock, character_development, chapter_content,chapter_core_conflict)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            outline_id,
            volume_number,
            volume_title,
            volume_core_conflict,
            volume_plot_goal,
            chapter_group_number,
            chapter_group_title,
            chapter_group_conflict,
            chapter_group_goal,
            chapter_number,
            chapter_title,
            chapter_goal,
            key_events,
            emotional_beat,
            conflict_climax,
            ending_hook,
            foreshadowing,
            narrative_function,
            system_unlock,
            character_development,
            chapter_content,
            chapter_core_conflict
        ))

        conn.commit()
        conn.close()


    def add_chapter_content(self, chapter_number: int, content: str):
        """添加章节内容"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
        UPDATE story_outline 
        SET chapter_content = ?
        WHERE chapter_number = ?
    ''', (content, chapter_number))

        conn.commit()
        conn.close()

    def query_characters(self) -> List[Dict]:
        """查询所有角色"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM characters')
        columns = [desc[0] for desc in cursor.description]
        characters = [dict(zip(columns, row)) for row in cursor.fetchall()]

        conn.close()
        return characters
    def query_locations(self) -> List[Dict]:
        """查询所有地点"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM locations')
        columns = [desc[0] for desc in cursor.description]
        locations = [dict(zip(columns, row)) for row in cursor.fetchall()]

        conn.close()
        return locations
    def query_events(self) -> List[Dict]:
        """查询所有事件"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM events')
        columns = [desc[0] for desc in cursor.description]
        events = [dict(zip(columns, row)) for row in cursor.fetchall()]

        conn.close()
        return events
    def query_chapter_outline(self, chapter_number: int = None) -> List[Dict]:
        """查询章节大纲"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if chapter_number:
            cursor.execute('SELECT * FROM story_outline WHERE chapter_number = ?', (chapter_number,))
        else:
            cursor.execute('SELECT * FROM story_outline ORDER BY chapter_number')

        columns = [desc[0] for desc in cursor.description]
        chapters = [dict(zip(columns, row)) for row in cursor.fetchall()]

        conn.close()
        return chapters

    def export_schema(self) -> Dict[str, Any]:
        """导出知识库结构摘要"""
        return {
            "characters": self.query_characters(),
            "chapters": self.query_chapter_outline(),
            "total_chapters": len(self.query_chapter_outline()),
            "total_characters": len(self.query_characters())
        }

    def find_story_outline(self) -> Dict[str, Any]:
        """查找故事大纲，并返回符合原始story_blueprint格式的Dict"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 查询所有章节数据
        cursor.execute('SELECT * FROM story_outline ORDER BY chapter_number')
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        conn.close()

        # 将查询结果转换为字典列表
        chapters_data = [dict(zip(columns, row)) for row in rows]

        # 重构为story_blueprint格式
        story_blueprint = {}

        # 按卷分组章节数据
        volume_groups = {}
        for chapter in chapters_data:
            volume_title = chapter["volume_title"]
            if volume_title not in volume_groups:
                volume_groups[volume_title] = []
            volume_groups[volume_title].append(chapter)

        # 为每个卷生成一个唯一的键
        volume_keys = {}
        for i, volume_title in enumerate(sorted(volume_groups.keys())):
            volume_keys[volume_title] = f"volume_{i}"

        # 重构每个卷的数据结构
        for volume_title, chapters in volume_groups.items():
            volume_key = volume_keys[volume_title]

            # 按章节组分组
            group_dict = {}
            for chapter in chapters:
                group_title = chapter["chapter_group_title"]
                if group_title not in group_dict:
                    group_dict[group_title] = {
                        "title": group_title,
                        "core_conflict": chapter["chapter_core_conflict"],
                        "plot_goal": "",  # 数据库中没有直接存储此字段
                        "chapters": []
                    }
                group_dict[group_title]["chapters"].append({
                    "chapter_number": chapter["chapter_number"],
                    "title": chapter["chapter_title"],
                    "goal": chapter["chapter_goal"]
                })

            # 构建卷结构
            story_blueprint[volume_key] = {
                "title": volume_title,
                "core_conflict": chapters[0]["chapter_core_conflict"] if chapters else "",
                "plot_goal": "",  # 数据库中没有直接存储此字段
                "chapter_groups": list(group_dict.values())
            }

        return {"story_blueprint": story_blueprint}


