#!/usr/bin/env python3
"""
版本发布脚本

功能：
1. 自动检测 SKILL.md 变更
2. 提示用户输入版本号和变更说明
3. 调用 generate_changelog.py 更新文档
4. 创建 Git tag（如果在 Git 仓库中）

使用方法：
    python scripts/release.py
"""

import os
import subprocess
import sys
from datetime import datetime


def get_last_version(changelog_path: str) -> str:
    """从 CHANGELOG.md 获取最新版本号"""
    if not os.path.exists(changelog_path):
        return '0.0.0'
    
    with open(changelog_path, 'r', encoding='utf8') as f:
        content = f.read()
    
    # 查找第一个版本号
    import re
    match = re.search(r'## \[v?(\d+\.\d+\.\d+)\]', content)
    if match:
        return match.group(1)
    return '0.0.0'


def get_skill_hash(skill_path: str) -> str:
    """获取 SKILL.md 的哈希值"""
    import hashlib
    if not os.path.exists(skill_path):
        return ''
    with open(skill_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def check_git_repo() -> bool:
    """检查是否在 Git 仓库中"""
    try:
        subprocess.run(['git', 'rev-parse', '--git-dir'], 
                      capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def create_git_tag(version: str, message: str):
    """创建 Git tag"""
    try:
        tag_message = f"v{version}: {message}"
        subprocess.run(['git', 'tag', '-a', f'v{version}', '-m', tag_message],
                      check=True)
        print(f"✅ 已创建 Git tag: v{version}")
    except subprocess.CalledProcessError as e:
        print(f"⚠️  Git tag 创建失败：{e}")


def main():
    print("=" * 60)
    print("📦 文本处理工作流 - 版本发布工具")
    print("=" * 60)
    
    # 路径设置
    script_dir = os.path.dirname(os.path.abspath(__file__))
    skill_dir = os.path.dirname(script_dir)
    skill_path = os.path.join(skill_dir, 'SKILL.md')
    changelog_path = os.path.join(skill_dir, 'CHANGELOG.md')
    
    # 1. 获取当前版本信息
    last_version = get_last_version(changelog_path)
    current_hash = get_skill_hash(skill_path)
    
    print(f"\n📊 当前状态:")
    print(f"   最新版本：v{last_version}")
    print(f"   SKILL.md 哈希：{current_hash}")
    
    # 2. 提示用户输入新版本号
    print(f"\n📝 请输入新版本号 (语义化版本：主版本。次版本。修订版)")
    print(f"   示例：2.1.0 (修复 bug)、2.0.0 (重大变更)、2.1.1 (小修复)")
    
    while True:
        new_version = input(f"\n新版本号 [v{last_version} 的下一个修订版]: ").strip()
        if not new_version:
            # 自动递增修订版
            parts = last_version.split('.')
            parts[2] = str(int(parts[2]) + 1)
            new_version = '.'.join(parts)
            print(f"   自动选择：v{new_version}")
        
        # 验证版本号格式
        import re
        if re.match(r'^\d+\.\d+\.\d+$', new_version):
            break
        print("   ❌ 格式错误，请使用 X.Y.Z 格式（如 2.1.0）")
    
    # 3. 获取变更说明
    print(f"\n📝 请输入变更说明（一句话概括）")
    print(f"   示例：修复执行流程不一致问题")
    message = input("变更说明：").strip()
    
    if not message:
        print("   ❌ 变更说明不能为空")
        sys.exit(1)
    
    # 4. 获取详细变更列表（可选）
    print(f"\n📝 请输入详细变更列表（每行一条，空行结束）")
    print(f"   示例：")
    print(f"   - 新增执行前自检清单")
    print(f"   - 修复预览确认流程缺失")
    changes = []
    while True:
        change = input("   - ").strip()
        if not change:
            break
        changes.append(change)
    
    if not changes:
        changes = [message]
    
    # 5. 确认发布
    print(f"\n{'=' * 60}")
    print(f"📋 发布确认:")
    print(f"   新版本：v{new_version}")
    print(f"   变更说明：{message}")
    print(f"   详细变更：{len(changes)} 条")
    print(f"{'=' * 60}")
    
    confirm = input("\n确认发布？(y/n): ").strip().lower()
    if confirm != 'y':
        print("   ❌ 已取消发布")
        sys.exit(0)
    
    # 6. 执行发布
    print(f"\n🚀 开始发布 v{new_version}...")
    
    # 调用 generate_changelog.py
    changelog_script = os.path.join(script_dir, 'generate_changelog.py')
    cmd = [
        sys.executable, changelog_script,
        '--version', new_version,
        '--message', message,
        '--dir', skill_dir
    ]
    
    if changes:
        for change in changes:
            cmd.extend(['--changes', change])
    
    subprocess.run(cmd, check=True)
    
    # 7. 创建 Git tag（如果在 Git 仓库中）
    if check_git_repo():
        print(f"\n🏷️  检测到 Git 仓库，创建 tag...")
        create_git_tag(new_version, message)
    else:
        print(f"\n⚠️  不在 Git 仓库中，跳过 tag 创建")
    
    # 8. 完成
    print(f"\n{'=' * 60}")
    print(f"🎉 发布完成！")
    print(f"{'=' * 60}")
    print(f"\n下一步:")
    print(f"1. 查看 CHANGELOG.md 确认记录")
    print(f"2. 查看 README.md 确认版本历史")
    print(f"3. 提交 Git: git add . && git commit -m 'release: v{new_version}'")
    if check_git_repo():
        print(f"4. 推送 tag: git push origin v{new_version}")


if __name__ == '__main__':
    main()