"""
将当前目录下的所有 CSV,HTML,MP4 文件移动到父目录下的新文件夹中

功能说明：
1. 获取当前脚本所在目录
2. 在父目录下创建一个新文件夹（名称为 csv_files 或可自定义）
3. 将当前目录下的所有 CSV,HTML,MP4 文件移动到该新文件夹中
4. 输出详细的操作日志
"""

import os
import shutil
from pathlib import Path
from datetime import datetime

def move_csv_all_files_to_parent(folder_name='data'):
    """
    将当前目录下的所有 CSV,HTML,MP4 文件移动到父目录下的新文件夹中。
    
    参数:
    - folder_name: 在父目录下创建的文件夹名称（默认为 'data'）
    
    返回:
    - 移动成功的文件数量
    """
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent
    print(f"当前脚本目录: {current_dir}")
    
    # 获取父目录
    parent_dir = current_dir.parent
    print(f"父目录: {parent_dir}")
    
    # 在父目录下创建新文件夹
    timestamp = datetime.now().strftime("%Y年%m月%d日_%H%M%S")
    target_dir = parent_dir / f"{folder_name}_{timestamp}"
    
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        print(f"✓ 成功创建文件夹: {target_dir}")
    except Exception as e:
        print(f"✗ 创建文件夹失败: {e}")
        return 0
    
    # 查找当前目录下的所有 CSV， HTML 文件
    csv_files = list(current_dir.glob('*.csv'))
    html_files = list(current_dir.glob('*.html'))

    if not html_files:
        print(f"\n在目录 {current_dir} 中未找到 HTML 文件")
        return 0
    
    if not csv_files:
        print(f"\n在目录 {current_dir} 中未找到 CSV 文件")
        return 0
    
    print(f"\n找到 {len(csv_files)} 个 CSV 文件, {len(html_files)} 个 HTML 文件")
    print("-" * 60)
    
    # 移动每个 CSV 文件， HTML 文件
    moved_count_csv = 0
    moved_count_html = 0
    failed_count_csv = 0
    failed_count_html = 0
    
    for csv_file in csv_files:
        try:
            # 生成目标路径
            target_file = target_dir / csv_file.name
            
            # 如果目标文件已存在，添加时间戳
            if target_file.exists():
                stem = csv_file.stem
                suffix = csv_file.suffix
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_file = target_dir / f"{stem}_{timestamp}{suffix}"
                print(f"  目标文件已存在，重命名为: {target_file.name}")
            
            # 移动文件
            shutil.move(str(csv_file), str(target_file))
            print(f"✓ 已移动: {csv_file.name} → {target_dir.name}/")
            moved_count_csv += 1
            
        except Exception as e:
            print(f"✗ 移动失败: {csv_file.name} - {e}")
            failed_count_csv += 1
    
    for html_file in html_files:
        try:
            # 生成目标路径
            target_file = target_dir / html_file.name
            
            # 如果目标文件已存在，添加时间戳
            if target_file.exists():
                stem = html_file.stem
                suffix = html_file.suffix
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_file = target_dir / f"{stem}_{timestamp}{suffix}"
                print(f"  目标文件已存在，重命名为: {target_file.name}")
            
            # 移动文件
            shutil.move(str(html_file), str(target_file))
            print(f"✓ 已移动: {html_file.name} → {target_dir.name}/")
            moved_count_html += 1
            
        except Exception as e:
            print(f"✗ 移动失败: {html_file.name} - {e}")
            failed_count_html += 1
    
    print("-" * 60)
    print(f"\n操作完成!")
    print(f"  成功移动: {moved_count_csv} 个csv文件, {moved_count_html} 个html文件")
    print(f"  失败: {failed_count_csv} 个csv文件, {failed_count_html} 个html文件")
    print(f"  目标位置: {target_dir}")
    
    return moved_count_csv + moved_count_html

def copy_csv_files_to_parent(folder_name='data', delete_source=False):
    """
    将当前目录下的所有 CSV 文件复制到父目录下的新文件夹中（可选删除源文件）。
    
    参数:
    - folder_name: 在父目录下创建的文件夹名称（默认为 'csv_files'）
    - delete_source: 是否删除源文件（默认为 False，仅复制不删除）
    
    返回:
    - 复制成功的文件数量
    """
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent
    print(f"当前脚本目录: {current_dir}")
    
    # 获取父目录
    parent_dir = current_dir.parent
    print(f"父目录: {parent_dir}")
    
    # 在父目录下创建新文件夹
    target_dir = parent_dir / folder_name
    
    # 如果文件夹已存在，添加时间戳以避免覆盖
    if target_dir.exists():
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target_dir = parent_dir / f"{folder_name}_{timestamp}"
        print(f"文件夹已存在，使用新名称: {target_dir.name}")
    
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        print(f"✓ 成功创建文件夹: {target_dir}")
    except Exception as e:
        print(f"✗ 创建文件夹失败: {e}")
        return 0
    
    # 查找当前目录下的所有 CSV 文件
    csv_files = list(current_dir.glob('*.csv'))
    
    if not csv_files:
        print(f"\n在目录 {current_dir} 中未找到 CSV 文件")
        return 0
    
    print(f"\n找到 {len(csv_files)} 个 CSV 文件")
    print("-" * 60)
    
    # 复制（并可选删除）每个 CSV 文件
    processed_count = 0
    failed_count = 0
    
    for csv_file in csv_files:
        try:
            # 生成目标路径
            target_file = target_dir / csv_file.name
            
            # 如果目标文件已存在，添加时间戳
            if target_file.exists():
                stem = csv_file.stem
                suffix = csv_file.suffix
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_file = target_dir / f"{stem}_{timestamp}{suffix}"
                print(f"  目标文件已存在，重命名为: {target_file.name}")
            
            # 复制文件
            shutil.copy2(str(csv_file), str(target_file))
            print(f"✓ 已复制: {csv_file.name} → {target_dir.name}/")
            
            # 如果指定删除源文件
            if delete_source:
                os.remove(str(csv_file))
                print(f"  已删除源文件: {csv_file.name}")
            
            processed_count += 1
            
        except Exception as e:
            print(f"✗ 处理失败: {csv_file.name} - {e}")
            failed_count += 1
    
    print("-" * 60)
    operation = "移动" if delete_source else "复制"
    print(f"\n操作完成!")
    print(f"  成功{operation}: {processed_count} 个文件")
    print(f"  失败: {failed_count} 个文件")
    print(f"  目标位置: {target_dir}")
    
    return processed_count

if __name__ == "__main__":
    print("=" * 60)
    print("文件移动工具")
    print("=" * 60)
    print()
    
    # 选项1：移动文件（原位置不保留）
    # 取消注释下一行以使用
    # move_csv_files_to_parent(folder_name='csv_files')
    
    # 选项2：复制文件（原位置保留）
    # 第一个参数：父目录中新建的文件夹名称
    # 第二个参数：是否删除源文件（True=移动，False=复制）
    move_csv_all_files_to_parent()
    
    print("\n" + "=" * 60)
    print("所有操作完成！")
    print("=" * 60)
