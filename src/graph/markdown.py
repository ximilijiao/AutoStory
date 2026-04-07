import os
from datetime import datetime
from typing import Dict, Any


class MarkdownExporter:
    """Markdown 导出器 - 简单直接的章节保存"""

    def __init__(self, output_dir: str = "./output/chapters"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def save_chapter_to_markdown(self,
                                 chapter_data: Dict[str, Any],
                                 writing_result: Dict[str, Any],
                                 story_metadata: Dict[str, Any] = None) -> str:
        """将章节保存为 Markdown 文件"""

        # 提取关键信息
        chapter_number = writing_result["context_data"]["current_chapter"]["chapter_number"]
        chapter_title = writing_result["context_data"]["current_chapter"]["chapter_title"]
        content = chapter_data["content"]
        quality_score = writing_result.get("quality_score", "N/A")

        # 生成文件名
        filename = f"第{chapter_number:02d}章_{chapter_title}.md"
        filepath = os.path.join(self.output_dir, filename)

        # 构建 Markdown 内容
        markdown_content = self._build_markdown_content(
            chapter_number, chapter_title, content, quality_score, story_metadata
        )

        # 保存文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)

        print(f"💾 章节已保存: {filepath}")
        return filepath

    def _build_markdown_content(self,
                                chapter_number: int,
                                chapter_title: str,
                                content: str,
                                quality_score: Any,
                                story_metadata: Dict[str, Any] = None) -> str:
        """构建 Markdown 内容"""

        # 基础元信息
        markdown_lines = [
            f"# 第{chapter_number}章 {chapter_title}",
            "",
            "---",
            "",
            f"**生成信息**",
            f"- 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"- 质量评分: {quality_score}/100",
        ]

        # 添加故事元数据（如果提供）
        if story_metadata:
            markdown_lines.extend([
                f"- 所属卷: {story_metadata.get('volume_title', 'N/A')}",
                f"- 章节组: {story_metadata.get('chapter_group', 'N/A')}",
            ])

        markdown_lines.extend([
            "",
            "---",
            "",
            "## 章节内容",
            "",
            content,
            "",
            "---",
            "",
            "*本章节由 Chronicler AI 创作系统生成*"
        ])

        return "\n".join(markdown_lines)

    def save_chapter_simple(self, writing_result: Dict[str, Any]) -> str:
        """简化版保存 - 直接从写作结果保存"""

        chapter_data = writing_result["generated_content"]
        context_data = writing_result["context_data"]

        # 提取故事元数据
        story_metadata = {
            "volume_title": context_data["story_meta"]["volume_title"],
            "chapter_group": context_data["story_meta"]["chapter_group"]
        }

        return self.save_chapter_to_markdown(
            chapter_data, writing_result, story_metadata
        )
