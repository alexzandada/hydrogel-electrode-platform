import pandas as pd
import numpy as np
from tqdm import tqdm
from pathlib import Path
import os

def data_smooth_and_truncated(input_file, output_file=None):
    # input_file = r"C:\Users\86134\Desktop\物理神经网络\code\1newcode\train—pulse负正15V2A500ms15R_带测试集5轮2.csv"

    print("开始对CSV文件进行平滑处理...")
    print(f"输入文件: {input_file}")
    print(f"文件大小: {os.path.getsize(input_file) / (1024 * 1024):.2f} MB")

    # 1. 读取CSV文件为DataFrame
    print("\n1. 读取CSV文件...")
    df = pd.read_csv(input_file)

    print(f"数据形状: {df.shape}")
    print(f"列名: {df.columns.tolist()}")
    print(f"数据类型:\n{df.dtypes}")

    print("\n2. 按列处理数据...")

    # 按列遍历处理
    for col in tqdm(df.columns, desc="列处理进度"):
        # 对较小的数据统一平滑处理为0
        mask_zero = (df[col] >= -0.5) & (df[col] <= 0.02)
        df.loc[mask_zero, col] = 0.0
        
        # 对大于0.1的数据统一四舍五入保留到小数点后三位
        mask_round = df[col] > 0.02
        df.loc[mask_round, col] = df.loc[mask_round, col].round(3)

    print("\n3. 按行处理连续零行...")

    max_rows = 5000
    count1 = 0
    count2 = 0
    for i, (index, row) in enumerate(df.iterrows()): 
        # print(f"行数：{index+1}\n行内容：\n{df.loc[index, :].values}")
        if sum(df.iloc[index, :].values) == 0 :
            count1 += 1
            print(f"连续零行计数: {count1}")
        else:
            if i > 400 and count1 >= 300:
                print(f"连续零行计数超过300，截断数据从索引{index}行开始")
                df=df.iloc[index:]
                count1 = 0
            elif count1 < 400:
                count1 = 0

        if i >= max_rows:
            break

    # 从最后一行开始遍历到第一行
    total_rows = len(df)
    for i in range(total_rows - 1, -1, -1):
        # 使用iloc按索引访问，不修改DataFrame
        if sum(df.iloc[i,:].values) == 0 :
            count2 += 1
            print(f"从末尾开始，连续零行计数: {count2}, 当前索引: {i}")
        else:
            if count2 >= 1500:
                print(f"从末尾开始，连续零行计数超过300，截断数据到索引{i+1}行结束")
                df=df.iloc[:i+1]
                count2 = 0
                break
            elif count2 < 1500:
                count2 = 0

    df = df.reset_index(drop=True)

    # 仅保留每行的最大值，其他值设为0
    df = df.apply(lambda row: row.where(row == row.max(), 0.0), axis=1)

    # 按列处理数据,将数据取中值后替换
    vec=[]
    vec2=[]
    for col in df.columns:
        for i in df.index.values:
            if df[col].values[i] != 0.0:
                vec=vec+[i]
                vec2=vec2+[df[col].values[i]]
            if df[col].values[i] == 0.0 and vec != []:
                median_value = np.median(vec2)
                for j,v in enumerate(vec):
                    df[col].values[vec[j]] = median_value
                vec=[]
                vec2=[]

    if output_file is None: # 如果未指定输出文件，则使用目录下的 merged.csv
        output_file = str(Path(__file__).parent / 'smooth_and_truncated.csv')

    df.to_csv(output_file, index=False)
    # with pd.option_context('display.max_rows', None,    # 显示所有行
    #                     'display.max_columns', None, # 显示所有列
    #                     'display.width', None,       # 不限制宽度
    #                     'display.max_colwidth', None): # 不限制列宽
    #     print(df)
    return output_file
# df.loc利用索引,左闭右闭，df.iloc直接使用位置，左闭右开
# 使用iloc后索引会变成从0开始，而使用loc则保持原索引
# dataframe统一使用iloc进行位置索引，避免KeyError




