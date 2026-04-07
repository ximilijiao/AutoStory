import json
from datetime import datetime
import matplotlib.pyplot as plt
import pandas as pd
from typing import Dict, Any, List


class OutputProcessor:
    """输出处理器：将状态数据转化为各种格式"""

    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    def generate_human_readable_report(self, state: Dict[str, Any]) -> str:
        """生成人类可读的详细报告"""

        brief = state["creative_brief"]
        blueprint = state["story_blueprint"]
        arcs = state["character_arcs"]
        tension = state["tension_curve"]
        print(tension)
        report = f"""
# 故事架构报告
生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## 1. 创作概要
**核心概念**: {brief['core_concept']}
**核心主题**: {', '.join(brief['central_theme'])}
**故事基调**: {brief['tone']}
**主角设定**: {brief['protagonist_profile']}

## 2. 故事蓝图
"""

        # 添加卷信息
        for vol_key, volume in blueprint.items():
            if vol_key.startswith('volume_'):
                report += f"\n### {volume['title']}\n"
                report += f"**核心冲突**: {volume['core_conflict']}\n"
                report += f"**情节目标**: {volume['plot_goal']}\n"

                for i, group in enumerate(volume.get('chapter_groups', []), 1):
                    report += f"\n#### 阶段{i}: {group['title']}\n"
                    report += f"- 冲突: {group['core_conflict']}\n"
                    report += f"- 目标: {group['plot_goal']}\n"

                    for chapter in group.get('chapters', []):
                        # 找到对应的张力数据
                        tension_info = next(
                            (t for t in tension if t['chapter_number'] == chapter['chapter_number']),
                            {}
                        )
                        tension_level = tension_info.get('tension_level', 'N/A')
                        report += f"  - 第{chapter['chapter_number']}章: {chapter['title']} (张力: {tension_level}/5)\n"
                        report += f"    - 目标: {chapter['goal']}\n"

        # 添加角色弧光
        report += f"\n## 3. 角色成长弧光\n"
        protagonist = arcs['protagonist']
        report += f"**主角**: {protagonist['name']}\n"
        report += f"**初始信念**: {protagonist['initial_state']['belief']}\n"
        report += f"**性格缺陷**: {protagonist['initial_state']['flaw']}\n"
        report += f"**最终信念**: {protagonist['final_state']['belief']}\n"

        report += f"\n**成长里程碑**:\n"
        for milestone in protagonist['milestones']:
            report += f"- {milestone['at_plot_point']}: {milestone['change']}\n"

        return report

    def generate_tension_chart(self, tension_curve: List[Dict]) -> str:
        """生成张力曲线图并保存"""

        if not tension_curve:
            return "无张力数据"

        chapters = [f"第{t['chapter_number']}章" for t in tension_curve]
        tension_levels = [t['tension_level'] for t in tension_curve]
        titles = [t['title'] for t in tension_curve]

        plt.figure(figsize=(12, 6))
        plt.plot(chapters, tension_levels, 'o-', linewidth=2, markersize=8, color='#ff6b6b')
        plt.fill_between(chapters, tension_levels, alpha=0.3, color='#ff6b6b')

        # 添加标题标注
        for i, (chapter, level, title) in enumerate(zip(chapters, tension_levels, titles)):
            plt.annotate(title, (chapter, level), textcoords="offset points",
                         xytext=(0, 10), ha='center', fontsize=8, rotation=45)

        plt.title('叙事张力曲线', fontsize=14, fontweight='bold')
        plt.xlabel('章节', fontsize=12)
        plt.ylabel('张力等级 (1-5)', fontsize=12)
        plt.ylim(0, 6)
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()

        # 保存图片
        filename = f"tension_curve_{self.timestamp}.png"
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()

        return filename

    def save_structured_data(self, state: Dict[str, Any]) -> Dict[str, str]:
        """保存结构化数据到文件"""

        timestamp = self.timestamp
        files = {}

        # 保存JSON格式的完整状态
        json_filename = f"story_brain_state_{timestamp}.json"
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        files['json'] = json_filename

        # 保存Markdown报告
        md_filename = f"story_report_{timestamp}.md"
        report = self.generate_human_readable_report(state)
        with open(md_filename, 'w', encoding='utf-8') as f:
            f.write(report)
        files['markdown'] = md_filename

        # 生成张力图表
        chart_filename = self.generate_tension_chart(state['tension_curve'])
        files['chart'] = chart_filename

        return files
