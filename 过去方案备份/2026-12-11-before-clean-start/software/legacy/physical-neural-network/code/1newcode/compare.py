import pandas as pd
import numpy as np
from tqdm import tqdm
from pathlib import Path
import os
from datetime import datetime
import shutil
import natsort
import math

def cosine_similarity_pure(vector_a, vector_b):
    """
    计算两个向量的余弦相似度（纯Python实现）
    
    参数:
        vector_a: 向量A，列表或元组
        vector_b: 向量B，列表或元组
    
    返回:
        余弦相似度值
    """
    if len(vector_a) != len(vector_b):
        raise ValueError("两个向量必须有相同的维度")
    
    # 计算点积
    dot_product = sum(a * b for a, b in zip(vector_a, vector_b))
    
    # 计算模长
    magnitude_a = math.sqrt(sum(a**2 for a in vector_a))
    magnitude_b = math.sqrt(sum(b**2 for b in vector_b))
    
    if magnitude_a == 0 or magnitude_b == 0:
        return 0  # 如果任一向量为零向量，相似度为0
    
    return dot_product / (magnitude_a * magnitude_b)

# # 使用示例
# vec1 = [1, 2, 3]
# vec2 = [4, 5, 6]
# similarity = cosine_similarity_pure(vec1, vec2)
# print(f"向量 {vec1} 和 {vec2} 的余弦相似度: {similarity:.4f}")




# 挑出三部分数据：1.测试集的数据（按样本分类）2.测试集的前一个训练集的数据3.所有训练集的数据
# 读取测试集CSV文件
path = f'C:/Users/86134/Desktop/物理神经网络/code/20251222_1948_extracted_csv_files'

inum = 0
num_of_singele_sample = 20
num_of_all_samples = 200
files = []
test_files = [] # 存放测试集文件
train_files = [] # 存放所有训练集文件
train_former_files = [] # 存放测试集前一个训练集文件
test_data = [] # 存放测试集数据
train_data = [] # 存放训练集数据
train_former_data = [] # 存放测试集前一个训练集数据
test_index = [7,15,23,26,29,32,40,48,56,59,62,65,73,81,89,92,95,98]

for file in Path(path).rglob("*.csv"):
    files.append(file)
files = natsort.natsorted(files) # 自然排序文件名

for i in range(len(files)):
    if i+1 in test_index:
        test_files.append(files[i])
        train_former_files.append(files[i-1])
    else:
        train_files.append(files[i])

# 1.先比较测试集和前一个训练集
# 2.再比较测试集和所有训练集

# 每个测试集只取后10个数据
for csv_file_test in test_files:
    df_test = pd.read_csv(csv_file_test)
    df_test = df_test.drop(range(0,10))
    df_test = df_test.reset_index(drop=True)
    test_data.append(df_test)

# 每个训练集取所有顺序，按样本分类顺序存储
for csv_file in train_former_files:
    df = pd.read_csv(csv_file)
    # 使用 iloc 进行位置索引，避免直接用 df[:,0] 导致 KeyError
    r0 = df[(df.iloc[:, 0] != 0) & (df.iloc[:, 1] != 0)]
    r1 = df[(df.iloc[:, 0] != 0) & (df.iloc[:, 2] != 0)]
    r2 = df[(df.iloc[:, 0] != 0) & (df.iloc[:, 3] != 0)]
    r3 = df[(df.iloc[:, 0] != 0) & (df.iloc[:, 4] != 0)]
    r4 = df[(df.iloc[:, 1] != 0) & (df.iloc[:, 2] != 0)]
    r5 = df[(df.iloc[:, 1] != 0) & (df.iloc[:, 3] != 0)]
    r6 = df[(df.iloc[:, 1] != 0) & (df.iloc[:, 4] != 0)]
    r7 = df[(df.iloc[:, 2] != 0) & (df.iloc[:, 3] != 0)]
    r8 = df[(df.iloc[:, 2] != 0) & (df.iloc[:, 4] != 0)]
    r9 = df[(df.iloc[:, 3] != 0) & (df.iloc[:, 4] != 0)]
    df_sort = pd.concat([r0, r1, r2, r3, r4, r5, r6, r7, r8, r9], axis=0, ignore_index=True, sort=False)
    inum += 1

    # 保存排序后的训练集数据
    op_file_trainsort = f'sorted_train_data{inum}.csv'
    df_sort.to_csv(op_file_trainsort, index=False)
    train_former_data.append(df_sort)

# 每次比较一个测试集与对应的训练集
# train_former_data是一个2*200*5的数组，test_data是一个2*10*5的数组
# 测试集是未排序的，测试集的数据为0735682149

for i in range(len(test_data)): # 这里len(test_data)=2
    delta1 = np.zeros((2000, 5),dtype=float) # 存放每个测试集样本与训练集样本的差值矩阵，10个样本，每个样本200个数据，共2000行
    delta2 = np.zeros((2000,1),dtype=float) # 存放每个测试集样本与训练集样本的余弦相似度矩阵，10个样本，每个样本200个数据，共2000行
    delta1_sum = np.zeros((100,1),dtype=float) # 存放每个测试集样本与训练集样本的差值和，10个样本，每个样本10个类别，共100行
    delta2_sum = np.zeros((100,1),dtype=float) # 存放每个测试集样本与训练集样本的余弦相似度和，10个样本，每个样本10个类别，共100行
    sort = np.zeros(10,dtype=int)
    test_df = test_data[i]
    train_former_df = train_former_data[i]
    op_file1 = f'compare1_{i+1}_delta.csv'
    op_file2 = f'compare1_{i+1}_cosinedelta.csv'
    for j in range(0,10,1): # 10个样本
       
        temp1 = np.zeros((num_of_all_samples, 5)) # 初始化 (200,5) 的矩阵用于存放差值
        temp2 = np.zeros((num_of_all_samples, 1)) # 初始化 (200,1) 的矩阵用于存放余弦相似度
        count1 = 0
        delta_sum = np.zeros((10,1)) # 存放每个样本的差值和，一个样本要与10类样本比较
        cos_sum = np.zeros((10,1)) # 存放每个样本的余弦相似度和，一个样本要与10类样本比较
        compare_sum = np.zeros((10,1)) # 存放每个样本的最终比较结果，一个样本要与10类样本比较
        for k in range(0, len(train_former_df), 1): # 每个样本要与所有训练集样本比较，每20个数据为同一个样本,这里len(train_former_df)=200
            if k % num_of_singele_sample == 0:
                # 每20个要把测试集的对应通道也设置为0
                temp_test = test_df.iloc[j, :].values.copy() # 使用copy防止修改原始数据
                arr = train_former_df.iloc[count1, :].values
                zero_indices = np.where(arr == 0)[0]  # 找到为0的索引
                if zero_indices.size > 0:
                    temp_test[zero_indices] = 0 # 将测试集对应通道设为0
                count1 += num_of_singele_sample
            # 使用 numpy array 的值进行计算，确保形状匹配

            # 1.计算绝对差值，temp1保存每个测试集样本与所有训练集样本的差值
            temp1[k, :] = np.abs(temp_test - train_former_df.iloc[k, :].values)

            # 2.计算余弦相似度 
            # 取出两个向量中不为0的部分进行计算
            t1 = temp_test[temp_test != 0]
            t2 = train_former_df.iloc[k, :].values
            t2 = t2[t2 != 0]
            temp2[k] = (1-cosine_similarity_pure(t1, t2))*100000  # 余弦相似度越接近1表示越相似，所以这里用1-相似度作为差值
            # 若计算完20个样本，求和计算差值总和与余弦相似度总和
            if (k+1) % num_of_singele_sample == 0:
                index=int((k+1)/20-1)
                delta_sum[index]=np.sum(temp1[k-num_of_singele_sample+1:k,:])
                cos_sum[index]=np.sum(temp2[k-num_of_singele_sample+1:k])
        
        # 这时得到单个测试集样本与所有训练集样本比较得到的差值和与余弦相似度和（用1减去后），大小均为(10,1)
        # 取差值和与余弦相似度和的加权和作为最终的比较结果

        for num in range(0,10,1):
            compare_sum[num]=0.5*delta_sum[num]+0.5*cos_sum[num]
        min_index = np.argmin(compare_sum)
        sort[j] = min_index
        print(f"测试集{i+1}的样本{j}的预测类别为：",min_index)
        # 每一轮执行完是一个测试集样本与所有训练集样本比较得到的差值矩阵200*5，得到的delta是一个10个样本的列表，每个元素是200*5的矩阵
        # print(f"测试集{i+1}的样本{j}的差值矩阵：",temp)
        delta1[j*num_of_all_samples:(j+1)*num_of_all_samples, :] = temp1
        delta2[j*num_of_all_samples:(j+1)*num_of_all_samples] = temp2
        delta1_sum[j*len(delta_sum):(j+1)*len(delta_sum)] = delta_sum
        delta2_sum[j*len(cos_sum):(j+1)*len(cos_sum)] = cos_sum



    print(f"测试集{i+1}的样本预测类别：",sort)
    # 得到的delta是一个2000*5的三维数组
    # 保存delta矩阵为CSV文件
    delta1 = pd.DataFrame(delta1)
    delta2 = pd.DataFrame(delta2)
    delta1_sum = pd.DataFrame(delta1_sum)
    delta2_sum = pd.DataFrame(delta2_sum)
    delta1_sum.to_csv(f'compare1_{i+1}_delta_sum.csv', index=False) 
    delta2_sum.to_csv(f'compare1_{i+1}_cosinedelta_sum.csv', index=False)
    delta1.to_csv(op_file1, index=False) # 保存提取后的数据
    delta2.to_csv(op_file2, index=False) # 保存提取后的数据

            


    
