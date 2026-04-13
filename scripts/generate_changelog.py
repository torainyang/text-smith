#!/usr/bin/env python3
"""
Change Log 生成器

功能：
1. 对比 SKILL.md 的当前版本与备份版本
2. 自动生成 CHANGELOG.md
3. 更新 README.md 的版本历史记录

使用方法：
    python scripts/generate_changelog.py --version 2.1.0 --message "修复执行流程不一致问题"
"""

import argparse
import hashlib
import os
import re
import shutil
from datetime import datetime
from pathlib import Path


def get_file_hash(file_path: str) -> str:
    """计算文件 SHA256 哈希值"""
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def save_version_backup(version: str, skill_dir: str) -> list[str]:
    """保存当前版本的完整备份（SKILL.md + scripts + templates + modules）"""
    import shutil
    
    backup_dir = os.path.join(skill_dir, 'versions', f'v{version}')
    os.makedirs(backup_dir, exist_ok=True)
    
    backup_files = []
    
    # 备份 SKILL.md
    skill_path = os.path.join(skill_dir, 'SKILL.md')
    if os.path.exists(skill_path):
        backup_file = os.path.join(backup_dir, 'SKILL.md')
        shutil.copy2(skill_path, backup_file)
        backup_files.append(backup_file)
    
    # 备份 scripts 目录
    scripts_dir = os.path.join(skill_dir, 'scripts')
    if os.path.exists(scripts_dir):
        backup_scripts_dir = os.path.join(backup_dir, 'scripts')
        shutil.copytree(scripts_dir, backup_scripts_dir, dirs_exist_ok=True)
        backup_files.append(backup_scripts_dir)
    
    # 备份 templates 目录
    templates_dir = os.path.join(skill_dir, 'templates')
    if os.path.exists(templates_dir):
        backup_templates_dir = os.path.join(backup_dir, 'templates')
        shutil.copytree(templates_dir, backup_templates_dir, dirs_exist_ok=True)
        backup_files.append(backup_templates_dir)
    
    # 备份 modules 目录
    modules_dir = os.path.join(skill_dir, 'modules')
    if os.path.exists(modules_dir):
        backup_modules_dir = os.path.join(backup_dir, 'modules')
        shutil.copytree(modules_dir, backup_modules_dir, dirs_exist_ok=True)
        backup_files.append(backup_modules_dir)
    
    return backup_files


def read_changelog(changelog_path: str) -> tuple[str, str]:
    """读取现有 CHANGELOG.md，返回头部和现有内容"""
    if not os.path.exists(changelog_path):
        return '', ''
    
    with open(changelog_path, 'r', encoding='utf8') as f:
        content = f.read()
    
    # 分离头部和版本记录
    match = re.search(r'## \[', content)
    if match:
        header = content[:match.start()]
        versions = content[match.start():]
    else:
        header = content
        versions = ''
    
    return header, versions


def generate_changelog_entry(version: str, message: str, date: str = None) -> str:
    """生成单个版本条目"""
    if date is None:
        date = datetime.now().strftime('%Y-%m-%d')
    
    return f"""
## [v{version}] - {date}

### 变更
- {message}

"""


def update_changelog(changelog_path: str, version: str, message: str):
    """更新 CHANGELOG.md"""
    header, versions = read_changelog(changelog_path)
    
    # 如果没有头部，添加标准头部
    if not header:
        header = """# Change Log

本项目的所有重要变更都将记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

"""
    
    new_entry = generate_changelog_entry(version, message)
    
    # 新条目放在最前面
    with open(changelog_path, 'w', encoding='utf8') as f:
        f.write(header + new_entry + versions)
    
    print(f"✅ 已更新 CHANGELOG.md - v{version}")


def update_readme_version(readme_path: str, version: str, date: str, changes: list[str]):
    """更新 README.md 的版本历史记录"""
    if not os.path.exists(readme_path):
        print(f"⚠️  未找到 README.md，跳过更新")
        return
    
    with open(readme_path, 'r', encoding='utf8') as f:
        content = f.read()
    
    # 查找"更新记录"章节
    changelog_pattern = r'(## 更新记录\n\n)'
    match = re.search(changelog_pattern, content)
    
    if not match:
        print("⚠️  README.md 中没有找到'更新记录'章节，尝试在文件末尾添加")
        # 在文件末尾添加
        new_section = f"""
## 更新记录

### v{version} - {date}

"""
        for change in changes:
            new_section += f"- {change}\n"
        new_section += "\n"
        content = content.rstrip() + '\n\n' + new_section
    else:
        # 在"更新记录"标题后插入新版本
        insert_pos = match.end()
        new_entry = f"""
### v{version} - {date}

"""
        for change in changes:
            new_entry += f"- {change}\n"
        new_entry += "\n"
        content = content[:insert_pos] + new_entry + content[insert_pos:]
    
    with open(readme_path, 'w', encoding='utf8') as f:
        f.write(content)
    
    print(f"✅ 已更新 README.md - 添加 v{version} 版本记录")


def main():
    parser = argparse.ArgumentParser(description='生成 Change Log 并更新 README')
    parser.add_argument('--version', required=True, help='新版本号（如 2.1.0）')
    parser.add_argument('--message', required=True, help='变更说明')
    parser.add_argument('--dir', default='.', help='skill 目录路径')
    parser.add_argument('--changes', nargs='*', help='详细变更列表（可选）')
    
    args = parser.parse_args()
    
    skill_dir = args.dir
    version = args.version
    message = args.message
    changes = args.changes if args.changes else [message]
    date = datetime.now().strftime('%Y-%m-%d')
    
    # 文件路径
    changelog_path = os.path.join(skill_dir, 'CHANGELOG.md')
    readme_path = os.path.join(skill_dir, 'README.md')
    
    # 1. 保存版本备份
    backup_files = save_version_backup(version, skill_dir)
    print(f"💾 已保存版本备份到：versions/v{version}/")
    for f in backup_files:
        print(f"   - {os.path.basename(f)}")
    
    # 2. 更新 CHANGELOG.md
    update_changelog(changelog_path, version, message)
    
    # 3. 更新 README.md
    update_readme_version(readme_path, version, date, changes)
    
    # 4. 计算当前文件哈希（用于版本对比）
    skill_path = os.path.join(skill_dir, 'SKILL.md')
    current_hash = get_file_hash(skill_path)
    print(f"📝 当前 SKILL.md SHA256: {current_hash[:16]}...")
    
    print(f"\n🎉 版本 v{version} 记录完成！")


if __name__ == '__main__':
    main()