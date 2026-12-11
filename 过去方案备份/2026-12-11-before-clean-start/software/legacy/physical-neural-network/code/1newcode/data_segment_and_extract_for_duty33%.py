import pandas as pd
import numpy as np
from tqdm import tqdm
from pathlib import Path
import os
from datetime import datetime
import shutil

def data_segment_and_extract(input_file,parent_path=None, property=None):
    # 1. 读取CSV文件为DataFrame
    print("\n1. 读取CSV文件...")
    df = pd.read_csv(input_file)
    ts1 = datetime.now().strftime("%Y%m%d_%H%M")
    # 2. 区分训练集和测试集存储到列表中

    # 从第一行开始遍历到最后一行
    data_num = 0 # 记录样本量，训练集200，测试集36
    count1 = 0 # 记录连续零行的计数
    count2 = 0 # 记录总轮次的计数，从1开始
    count3 = 0 # 记录反向遍历时的连续零行计数
    train_num = [] # 存储训练集的轮次
    test_num = [] # 存储测试集的轮次
    start=0
    end=0
    df_segment = []
    total_rows = len(df)
    for i in range(0, total_rows, 1):
        # 使用iloc按索引访问，不修改df
        if sum(df.iloc[i,:].values) == 0 :
            count1 += 1
        else:
            # 若出现大于300的连续零行，则认为是一个段落的结束，分割后存储到三维数组中，并重置连续零行计数器
            if count1 >= 300:
                end = i-1
                count2 += 1
                temp=df.iloc[start:end+1, :]
                # 反向遍历temp去除全0行数据
                temp_rows = len(temp)
                for j in range(temp_rows - 1, -1, -1):
                    if sum(temp.iloc[j,:].values) == 0 :
                        count3 += 1
                    else:
                        if count3 >= 300:
                            temp = temp.iloc[:j+21]
                            count3 = 0 # 重置反向遍历零行计数器
                            break
                        elif count3 < 300:
                            count3 = 0

                # 重置索引,得到不包含末尾全零间隔的数据段落
                temp = temp.reset_index(drop=True)

                # 用列表存储每个段落的数据
                df_segment.append(temp)

                # 判断该段落是训练集还是测试集
                if end-start > 30000:
                    train_num=train_num + [count2]
                    print(f"第{count2}轮为训练集")
                else:
                    test_num=test_num + [count2]
                    print(f"第{count2}轮为测试集")
                start = i # 更新下一个段落的起始索引
                count1 = 0 # 重置连续零行计数器     
            elif count1 < 300:
                count1 = 0
    # map和str对数组的每个元素转为字符串，join将多个字符串连接成一个字符串，中间用逗号分隔
    print(f"总共分割出 {count2} 轮数据,其中训练集为第{','.join(map(str, train_num))}轮，测试集为第 {','.join(map(str, test_num))} 轮")

    # 将分割后的每个段落数据进行提取，保存分割后的每个段落数据为单独的CSV文件
    for i in range(len(df_segment)):
        # print(df_segment[i])
        if i+1 in train_num:
            op_segment_file=ts1 + f'_segment_round_{i+1}_train.csv'
            op_extracted_file=ts1 + f'_segment_round_{i+1}_train_extracted.csv'
            df_segment[i].to_csv(op_segment_file, index=False)
            temp_df = df_segment[i]
            data_num = 200 # 训练集样本量200
            index = 0 # 记录行索引 
            temp = np.zeros((data_num, len(df_segment[i].columns))) # 存储将要提取的数据
            for num in range(0, data_num, 1):
                if num == 100:
                    temp_df = temp_df.drop(range(index,index+30))
                    temp_df = temp_df.reset_index(drop=True)
                for col in df_segment[i].columns.values:
                    if index+30 > len(temp_df):
                        print(f"样本：",num)
                        print(f"索引：",index)
                        break
                    col = int(col)
                    t_df = temp_df.iloc[index:index+30, col]
                    max_value = np.max(t_df)
                    temp[num, col] = max_value
                    index += 30
            temp = pd.DataFrame(temp)
            temp.to_csv(op_extracted_file, index=False) # 保存提取后的数据
            print(f"已提取第{i+1}轮数据")

        elif i+1 in test_num:
            op_segment_file=ts1 + f'_segment_round_{i+1}_test.csv'
            op_extracted_file=ts1 + f'_segment_round_{i+1}_test_extracted.csv'
            df_segment[i].to_csv(op_segment_file, index=False)
            temp_df = df_segment[i]
            data_num = 20 # 测试集样本量20
            index = 0 # 记录行索引
            temp = np.zeros((data_num, len(df_segment[i].columns)))
            for num in range(0, data_num, 1):
                for col in df_segment[i].columns.values:
                    col = int(col)
                    t_df = temp_df.iloc[index:index+30, col]
                    max_value = np.max(t_df) 
                    temp[num, col] = max_value
                    index += 30
            temp = pd.DataFrame(temp)
            temp.to_csv(op_extracted_file, index=False) # 保存提取后的数据
            print(f"已提取第{i+1}轮数据")
            
    # 创建新文件夹，查找目录中所有已提取的csv文件移到新文件夹中
    # property用于区分实验数据的性质和条件

    # 记录上级目录
    parent_path = str(Path(__file__).parent) if parent_path is None else parent_path
    extracted_csv_files = []  # 用于存储已提取的CSV文件路径
    
    # 创建目标文件夹
    target_filefold = ts1+f"_extracted_csv_files_{property}" if property else ts1+"_extracted_csv_files"
    target_dir = Path(Path(parent_path).parent) / target_filefold
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        print(f"✓ 成功创建文件夹: {target_dir}")
    except Exception as e:
        print(f"✗ 创建文件夹失败: {e}")

    # 查找上级目录中所有已提取的CSV文件
    for file in Path(parent_path).rglob("*.csv"):
        if "extracted" in file.stem.lower():  # 检查文件名（不含扩展名）是否包含extracted
                extracted_csv_files.append(file)
    
    # 遍历已提取的CSV文件并移动到新文件夹中
    for csv_file in extracted_csv_files:
        try:
            # 生成目标路径
            target_file = target_dir / csv_file.name
            # # 如果目标文件已存在，添加时间戳
            # if target_file.exists():
            #     stem = csv_file.stem
            #     suffix = csv_file.suffix
            #     timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            #     target_file = target_dir / f"{stem}_{timestamp}{suffix}"
            #     print(f"  目标文件已存在，重命名为: {target_file.name}")
            
            # 移动文件
            shutil.move(str(csv_file), str(target_file))
            print(f"✓ 已移动: {csv_file.name} → {target_dir.name}/")
            
        except Exception as e:
            print(f"✗ 移动失败: {csv_file.name} - {e}")

    # if output_file is None: # 如果未指定输出文件，则使用目录下的 merged.csv
    #     output_file = str(Path(__file__).parent / 'segment_and_extract.csv')
    # 3.对分割后的每个段落数据进行每10行提取一个数据的操作
    # 如果第11行仍然等于第10行，则对应第10行不为0的列数在第11行置为0，而第11行该列的下一列置为第12列该列的下一列的值
    return df_segment, train_num, test_num


if __name__ == "__main__":
    input_file = str(Path(__file__).parent / 'train—pulse负正15V2A500ms15R_number_33%占空比_输入输出均有_smooth_and_truncated.csv')
    data_segment_and_extract(input_file)