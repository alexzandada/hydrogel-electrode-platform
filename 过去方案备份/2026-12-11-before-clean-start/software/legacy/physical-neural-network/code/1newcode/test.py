import pandas as pd
import numpy as np
from tqdm import tqdm
from pathlib import Path
import os


# a=[1,2,3,4,5]
# print(f"数组值: {','.join(map(str, a))}")

# 创建包含不同形状二维数组的列表
arrays_list = [
    np.array([[1, 2, 3], [4, 5, 6]]),           # (2, 3)
    np.array([[7, 8], [9, 10], [11, 12]]),      # (3, 2)
    np.array([[13, 14, 15, 16]]),               # (1, 4)
    np.random.rand(2, 2)                        # (2, 2)
]

print("=== 直接遍历 ===")
for i, arr in enumerate(arrays_list):
    print(f"第{i}个数组 - 形状: {arr.shape}")
    print(f"内容:\n{arr}\n")