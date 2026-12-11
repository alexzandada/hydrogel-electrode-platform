#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据处理脚本：将400行数据缩减为200行，保持数字分布均匀
"""

import os
from collections import Counter
import random

def read_files():
    """读取三个文件的内容"""
    base_path = r"e:\OneDrive - mail.scut.edu.cn\鹿老\experiment\October\mission1\生成均匀数据"
    
    def try_read_file(filename, is_numeric=False):
        """尝试用不同编码读取文件"""
        encodings = ['utf-8', 'gbk', 'utf-8-sig', 'latin1']
        for encoding in encodings:
            try:
                with open(os.path.join(base_path, filename), 'r', encoding=encoding) as f:
                    lines = f.readlines()
                    if is_numeric:
                        return [int(line.strip()) for line in lines if line.strip()]
                    else:
                        return [line.strip() for line in lines if line.strip()]
            except (UnicodeDecodeError, ValueError) as e:
                print(f"尝试编码 {encoding} 读取 {filename} 失败: {e}")
                continue
        raise Exception(f"无法读取文件 {filename}")
    
    # 读取real_num.txt
    real_nums = try_read_file("real_num.txt", is_numeric=True)
    
    # 读取input_400.txt
    input_lines = try_read_file("input_400.txt", is_numeric=False)
    
    # 读取output_400.txt
    output_lines = try_read_file("output_400.txt", is_numeric=False)
    
    print(f"读取文件行数: real_num={len(real_nums)}, input={len(input_lines)}, output={len(output_lines)}")
    
    # 确保三个文件行数一致
    min_lines = min(len(real_nums), len(input_lines), len(output_lines))
    if len(real_nums) != len(input_lines) or len(input_lines) != len(output_lines):
        print(f"警告：文件行数不一致，将使用最小行数 {min_lines}")
        real_nums = real_nums[:min_lines]
        input_lines = input_lines[:min_lines]
        output_lines = output_lines[:min_lines]
    
    return real_nums, input_lines, output_lines

def analyze_distribution(real_nums):
    """分析数字分布"""
    counter = Counter(real_nums)
    print("原始数据中各数字的分布情况：")
    for i in range(26):
        count = counter.get(i, 0)
        print(f"数字 {i:2d}: {count:2d} 次")
    
    print(f"\n总行数: {len(real_nums)}")
    print(f"平均每个数字应出现: {len(real_nums) / 26:.2f} 次")
    
    return counter

def select_balanced_subset(real_nums, input_lines, output_lines, target_size=200):
    """选择均匀分布的子集"""
    # 目标：每个数字出现 200/26 ≈ 7.69 次
    # 所以有些数字出现8次，有些出现7次
    target_per_number = target_size // 26  # 7
    remainder = target_size % 26  # 18
    
    # 创建目标分布：18个数字出现8次，8个数字出现7次
    target_counts = {}
    for i in range(26):
        if i < remainder:
            target_counts[i] = target_per_number + 1  # 8次
        else:
            target_counts[i] = target_per_number  # 7次
    
    print(f"\n目标分布（总共{target_size}行）：")
    for i in range(26):
        print(f"数字 {i:2d}: {target_counts[i]} 次")
    
    # 按数字分组所有行的索引
    number_indices = {}
    for idx, num in enumerate(real_nums):
        if num not in number_indices:
            number_indices[num] = []
        number_indices[num].append(idx)
    
    # 为每个数字随机选择指定数量的行
    selected_indices = []
    actual_counts = {}
    
    for num in range(26):
        if num in number_indices:
            available_indices = number_indices[num]
            needed_count = target_counts[num]
            
            if len(available_indices) >= needed_count:
                # 随机选择需要的数量
                selected = random.sample(available_indices, needed_count)
                selected_indices.extend(selected)
                actual_counts[num] = needed_count
            else:
                # 如果可用数量不足，全部选择
                selected_indices.extend(available_indices)
                actual_counts[num] = len(available_indices)
                print(f"警告：数字 {num} 只有 {len(available_indices)} 个实例，少于目标 {needed_count}")
        else:
            actual_counts[num] = 0
            print(f"警告：数字 {num} 在原数据中不存在")
    
    # 排序索引以保持某种顺序
    selected_indices.sort()
    
    print(f"\n实际选择了 {len(selected_indices)} 行")
    print("实际分布：")
    for i in range(26):
        print(f"数字 {i:2d}: {actual_counts.get(i, 0)} 次")
    
    # 提取对应的行
    selected_real_nums = [real_nums[i] for i in selected_indices]
    selected_input_lines = [input_lines[i] for i in selected_indices]
    selected_output_lines = [output_lines[i] for i in selected_indices]
    
    return selected_real_nums, selected_input_lines, selected_output_lines, actual_counts

def write_new_files(real_nums, input_lines, output_lines):
    """写入新的文件"""
    base_path = r"e:\OneDrive - mail.scut.edu.cn\鹿老\experiment\October\mission1\生成均匀数据"
    
    # 写入新的real_num文件
    with open(os.path.join(base_path, "real_num_200.txt"), 'w', encoding='utf-8') as f:
        for num in real_nums:
            f.write(f"{num}\n")
    
    # 写入新的input文件
    with open(os.path.join(base_path, "input_200.txt"), 'w', encoding='utf-8') as f:
        for line in input_lines:
            f.write(f"{line}\n")
    
    # 写入新的output文件
    with open(os.path.join(base_path, "output_200.txt"), 'w', encoding='utf-8') as f:
        for line in output_lines:
            f.write(f"{line}\n")
    
    print(f"\n新文件已生成：")
    print(f"- real_num_200.txt ({len(real_nums)} 行)")
    print(f"- input_200.txt ({len(input_lines)} 行)")
    print(f"- output_200.txt ({len(output_lines)} 行)")

def verify_distribution(real_nums):
    """验证最终分布"""
    counter = Counter(real_nums)
    print(f"\n最终验证 - 200行数据的分布：")
    
    counts = []
    for i in range(26):
        count = counter.get(i, 0)
        counts.append(count)
        print(f"数字 {i:2d}: {count} 次")
    
    min_count = min(counts)
    max_count = max(counts)
    print(f"\n分布统计：")
    print(f"最少出现次数: {min_count}")
    print(f"最多出现次数: {max_count}")
    print(f"差值: {max_count - min_count}")
    print(f"是否满足要求（差值≤1）: {'是' if max_count - min_count <= 1 else '否'}")

def main():
    """主函数"""
    print("开始处理数据...")
    
    # 设置随机种子以确保结果可重现
    random.seed(42)
    
    # 读取文件
    real_nums, input_lines, output_lines = read_files()
    print(f"成功读取 {len(real_nums)} 行数据")
    
    # 分析原始分布
    original_counter = analyze_distribution(real_nums)
    
    # 选择均匀分布的子集
    selected_real_nums, selected_input_lines, selected_output_lines, actual_counts = select_balanced_subset(
        real_nums, input_lines, output_lines, 200
    )
    
    # 写入新文件
    write_new_files(selected_real_nums, selected_input_lines, selected_output_lines)
    
    # 验证分布
    verify_distribution(selected_real_nums)
    
    print("\n处理完成！")

if __name__ == "__main__":
    main()