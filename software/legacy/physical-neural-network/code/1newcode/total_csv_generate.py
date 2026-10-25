import pandas as pd
import os
import glob
from pathlib import Path

def merge_csv_files(directory_path, output_file=None, sort_by='name', ascending=True, parse_dates_first_col=False, delete_source=False):
    """
    将目录下查找到的所有 CSV 文件按指定顺序合并为一个 CSV 文件。

    参数:
    - directory_path: 要查找 CSV 的目录路径
    - output_file: 合并后输出的文件路径，若为 None 则使用目录下的 `merged.csv`
    - sort_by: 排序方式，'name' 按文件名排序，'mtime' 按修改时间排序，其他值保持 glob 返回的顺序
    - ascending: 排序顺序，True 为升序，False 为降序
    - parse_dates_first_col: 如果为 True，则在读取每个 CSV 时把第 0 列解析为日期（用于时间序列对齐）
    - delete_source: 如果为 True，合并成功后删除所有源 CSV 文件，False 则保留

    返回合并后生成的文件路径，失败返回 None。
    """
    csv_pattern = os.path.join(directory_path, '*.csv')
    csv_files = glob.glob(csv_pattern)
    if not csv_files:
        print(f"在目录 {directory_path} 中未找到CSV文件")
        return None

    # 根据用户选择排序
    if sort_by == 'name':
        csv_files.sort(reverse=not ascending)
    elif sort_by == 'mtime':
        csv_files.sort(key=os.path.getmtime, reverse=not ascending)

    dfs = []
    for f in csv_files:
        try:
            if parse_dates_first_col:
                df = pd.read_csv(f, parse_dates=[0])
            else:
                df = pd.read_csv(f)
            dfs.append(df)
        except Exception as e:
            print(f"读取文件 {f} 时出错: {e}，已跳过此文件。")

    if not dfs:
        print("没有可合并的数据帧。")
        return None

    # 按行合并（垂直拼接），忽略原始索引并保留所有不同列（如有）
    merged = pd.concat(dfs, axis=0, ignore_index=True, sort=False)

    if output_file is None: # 如果未指定输出文件，则使用目录下的 merged.csv
        output_file = str(Path(directory_path) / 'merged.csv')

    try:
        merged.to_csv(output_file, index=False)
        print(f"已生成合并后的CSV文件: {output_file}")
        
        # 如果设置了删除源文件，则删除所有已合并的 CSV
        if delete_source:
            deleted_count = 0
            for f in csv_files:
                try:
                    os.remove(f)
                    print(f"已删除源文件: {f}")
                    deleted_count += 1
                except Exception as e:
                    print(f"删除文件 {f} 时出错: {e}")
            print(f"共删除了 {deleted_count} 个源 CSV 文件")
        
        return output_file
    except Exception as e:
        print(f"写入合并文件时出错: {e}")
        return None

if __name__ == "__main__":
    # 设置目标目录
    target_directory = Path(__file__).parent
    op_file =  str(Path(target_directory) / f'train—pulse负正15V2A500ms15R_带测试集.csv')
    print(f"开始处理目录: {target_directory}")
    merge_csv_files(target_directory, op_file, delete_source=True)  # 改为 True 以删除源文件
    print("\n所有文件处理完成！")