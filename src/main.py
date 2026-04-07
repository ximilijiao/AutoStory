#!/usr/bin/env python3
"""
Chronicler AI 小说创作系统 - 主入口
一个功能完整的智能小说创作平台
"""

import os
import sys
from datetime import datetime

from src.chronicler import ChroniclerCompleteSystem


class Chronicler:
    """Chronicler 系统主类 - 简化使用接口"""

    def __init__(self, workspace: str = None):
        """
        初始化系统

        Args:
            workspace: 工作目录路径，默认为 chronicler_workspace
        """
        if workspace is None:
            workspace = f"chronicler_workspace_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self.workspace = workspace
        self.system = None
        # 只有当目录不存在时才创建
        if not os.path.exists(workspace):
            os.makedirs(workspace, exist_ok=True)
            print(f"📁 创建工作目录: {os.path.abspath(workspace)}")
        else:
            print(f"📁 使用现有工作目录: {os.path.abspath(workspace)}")

    def create_novel(self, idea: str, chapters: int = 10, auto_start: bool = True):
        """
        创建新小说

        Args:
            idea: 小说核心想法
            chapters: 章节数量
            auto_start: 是否立即开始创作

        Returns:
            创作结果
        """
        print("🚀 启动 Chronicler 小说创作系统...")
        print("=" * 60)

        try:
            # 延迟导入，避免初始化时加载所有模块

            # 初始化系统
            self.system = ChroniclerCompleteSystem(self.workspace)

            if auto_start:
                return self.system.create_new_novel(idea, chapters)
            else:
                print("✅ 系统初始化完成，等待启动指令")
                return {"status": "initialized", "workspace": self.workspace}

        except Exception as e:
            print(f"❌ 系统初始化失败: {e}")
            return {"status": "error", "message": str(e)}

    def continue_creation(self, start_chapter: int, end_chapter: int):
        """
        继续创作更多章节

        Args:
            start_chapter: 开始章节
            end_chapter: 结束章节
        """
        self.system = ChroniclerCompleteSystem(self.workspace)
        print(f"📖 继续创作第 {start_chapter} 到 {end_chapter} 章...")
        return self.system.continue_creation(start_chapter, end_chapter,"story_20251120_205820.db")

    def submit_feedback(self, feedback_data: dict):
        """
        提交人工反馈

        Args:
            feedback_data: 反馈数据
        """
        if not self.system:
            print("❌ 请先初始化系统")
            return

        return self.system.narrative_manager.submit_human_feedback(feedback_data)

    def get_status(self):
        """获取系统状态"""
        if not self.system:
            return {"status": "未初始化", "workspace": self.workspace}

        system_status = self.system.narrative_manager.get_system_status()
        feedback_status = self.system.narrative_manager.get_feedback_status()

        return {
            "system_status": system_status,
            "feedback_status": feedback_status,
            "workspace": self.workspace
        }

    def list_output_files(self):
        """列出生成的文件"""
        if not os.path.exists(self.workspace):
            return {"error": "工作目录不存在"}

        files = {}
        for root, dirs, filenames in os.walk(self.workspace):
            for filename in filenames:
                if filename.endswith(('.md', '.txt', '.json')):
                    rel_path = os.path.relpath(os.path.join(root, filename), self.workspace)
                    files[rel_path] = os.path.join(root, filename)

        return files

# 简化使用函数
def quick_start(idea: str, chapters: int = 5, workspace: str = None):
    """
    快速启动函数 - 一键创作小说

    Args:
        idea: 小说想法
        chapters: 章节数
        workspace: 工作目录

    Returns:
        Chronicler 实例
    """
    chronicler = Chronicler(workspace)
    result = chronicler.create_novel(idea, chapters)

    if result.get("status") == "success":
        print("\n🎉 小说创作完成！")
        print(f"📁 查看生成文件: {chronicler.workspace}")
    else:
        print(f"\n❌ 创作失败: {result.get('message', '未知错误')}")

    return chronicler

# 命令行接口
def main():
    """命令行主函数"""
    print("=" * 60)
    print("       Chronicler AI 小说创作系统")
    print("=" * 60)

    if len(sys.argv) > 1:
        # 命令行模式
        if sys.argv[1] == "create":
            idea = sys.argv[2] if len(sys.argv) > 2 else "一个有趣的修真故事"
            chapters = int(sys.argv[3]) if len(sys.argv) > 3 else 5
            quick_start(idea, chapters)
        else:
            print("用法:")
            print("  python chronicler.py create [想法] [章节数]")
            print("示例:")
            print('  python chronicler.py create "程序员穿越修真世界" 5')
    else:
        # 交互式模式
        run_interactive()
def run_interactive():
    """交互式运行模式"""
    print("\n请选择操作:")
    print("1. 创建新小说")
    print("2. 继续未完成的小说")
    print("3. 查看系统信息")
    print("4. 退出")

    choice = input("\n请输入选择 (1-4): ").strip()

    if choice == "1":
        idea = input("请输入小说核心想法: ").strip()
        if not idea:
            idea = "一个修真科学家用现代思维解构修仙世界"

        try:
            chapters = int(input("请输入章节数 (默认5): ") or "5")
        except:
            chapters = 5

        chronicler = quick_start(idea, chapters)

        # 显示生成的文件
        files = chronicler.list_output_files()
        if files:
            print("\n📄 生成的文件:")
            for rel_path in files.keys():
                print(f"  - {rel_path}")

    elif choice == "2":
        # 继续未完成的小说
        workspace = input("请输入工作目录路径: ").strip()
        if not workspace or not os.path.exists(workspace):
            print("❌ 工作目录不存在，请确认路径正确")
            return

        try:
            chronicler = Chronicler(workspace)
            # 重新初始化系统
            chronicler.system = ChroniclerCompleteSystem(workspace)

            print(f"已加载工作目录: {workspace}")

            # 获取当前状态

            start_chapter = int(input("请输入开始章节号: "))
            end_chapter = int(input("请输入结束章节号: "))

            if start_chapter <= end_chapter:
                result = chronicler.continue_creation(start_chapter, end_chapter)
                print("✅ 续写完成!")
            else:
                print("❌ 开始章节必须小于等于结束章节")

        except Exception as e:
            print(f"❌ 加载失败: {e}")

    elif choice == "3":
        print("\n📋 系统信息:")
        print("Chronicler AI 小说创作系统")
        print("功能:")
        print("  ✅ 智能故事规划")
        print("  ✅ 自动章节生成")
        print("  ✅ 一致性检查")
        print("  ✅ 质量评估")
        print("  ✅ 人工反馈支持")
        print("  ✅ 多格式输出")

    elif choice == "4":
        print("再见！")
        return

    else:
        print("无效选择")
if __name__ == '__main__':
    main()