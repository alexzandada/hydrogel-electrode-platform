from total_csv_generate import merge_csv_files
from csv_to_html_plotter import process_all_csv_files
from move_csv_files import move_csv_all_files_to_parent
from data_smooth_and_truncated import data_smooth_and_truncated
from pathlib import Path

if __name__ == "__main__":
    # 设置目标目录
    target_directory = Path(__file__).parent
    op_file =  str(Path(target_directory) / f'train—pulse负正9V2A500ms1R_number_50%占空比_5_2samples_interval_1.22g60ml_40ml.csv')
    s_and_t_file = str(Path(target_directory) / f'train—pulse负正9V2A500ms1R_number_50%占空比_5_2samples_interval_1.22g60ml_40ml_smooth_and_truncated.csv')
    # 将当前目录下的所有 CSV 文件合并为一个 CSV 文件
    print("准备生成合并的CSV文件...")
    print(f"开始处理目录: {target_directory}")
    merge_csv_files(target_directory, op_file, delete_source=True)  # 改为 True 以删除源文件
    print("\n所有文件处理完成！")

    # 对合并后的 CSV 文件进行平滑处理和截断对齐
    print("\n准备进行数据平滑处理和截断对齐...")
    data_smooth_and_truncated(op_file, s_and_t_file)
    print("\n所有文件处理完成！")   
    
    # 针对当前目录下的合并后的 CSV 文件生成 HTML 可视化文件
    print("\n准备生成HTML可视化文件...")
    print(f"开始处理目录: {target_directory}")
    process_all_csv_files(target_directory)
    print("\n所有文件处理完成！")

    # 将所有生成的 CSV 和 HTML 文件移动到父目录
    print("\n准备移动CSV和HTML文件...")
    move_csv_all_files_to_parent()
    print("\n" + "=" * 60)
    print("所有操作完成！")
    print("=" * 60)