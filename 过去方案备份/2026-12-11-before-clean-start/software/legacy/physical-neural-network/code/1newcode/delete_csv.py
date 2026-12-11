import os
from pathlib import Path

if __name__ == "__main__":
    current_dir = Path(__file__).parent
    csv_files = list(current_dir.glob('*.csv'))
    deleted_count = 0
    for csv_file in csv_files:
        try:
            os.remove(csv_file)
            print(f"已删除源文件: {csv_file}")
            deleted_count += 1
        except Exception as e:
            print(f"删除文件 {csv_file} 时出错: {e}")
    print(f"共删除了 {deleted_count} 个源 CSV 文件")