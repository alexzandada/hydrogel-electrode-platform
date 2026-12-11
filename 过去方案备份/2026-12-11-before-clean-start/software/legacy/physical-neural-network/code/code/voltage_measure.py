# use the data record card with five channels from ai0 to ai4 to measure the voltages of each channel
# the record length is 50000 and data sampling rate is 20
# a 10R resistance is series connected in the channel from the probes to the GND
# The data record card two ports connects in parallel to the resistance
# The data is recorded as 'data.csv'

import pprint
import artdaq
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from datetime import datetime

from artdaq.constants import AcquisitionType
pp = pprint.PrettyPrinter(indent=4)

def find_rows_above_threshold(array, upper_threshold,lower_threshold):  # 寻找每行中大于阈值的元素的列索引
    rows, cols = array.shape  # 获取数组的行数和列数
    max_indices = np.argmax(array, axis=1)  # 找到每行的最大值索引
    result = []  # 存储结果的列表
    for row in range(rows):  # 遍历每一行
        # row_result = [max_indices[row]]
        row_result = [row] 
        for col in range(cols):
            max_value = array[max_indices[col], col]
            value = array[row, col] - max_value
            if lower_threshold <= value <= upper_threshold:
                row_result.append(col)
            else:
                row_result.append(0)  # 或其他填充值
        result.append(row_result)
    return result  # 去重返回

def run_voltage_measurement(run_number):
    """执行电压测量并保存数据"""
    data_print = [] # 用于存储从DAQ设备读取到的电压数据的列表
    with artdaq.Task() as task:  # 创建一个DAQ任务，用于配置和控制测量操作
        # 添加模拟输入通道，指定DAQ设备上的ai0到ai4通道用于电压测量
        task.ai_channels.add_ai_voltage_chan("Dev1/ai0")
        task.ai_channels.add_ai_voltage_chan("Dev1/ai1")
        task.ai_channels.add_ai_voltage_chan("Dev1/ai2")
        task.ai_channels.add_ai_voltage_chan("Dev1/ai3")
        task.ai_channels.add_ai_voltage_chan("Dev1/ai4")
        # 配置采样时钟，设置采样率为1000 Hz，采样模式为连续采样，每个通道每次读取2个样本
        task.timing.cfg_samp_clk_timing(
            rate=1000, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=2)
        task.start() # 启动DAQ任务，开始数据采集
        # 循环读取数据，共进行300000次读取操作
        # 备注：50000次循环大约对应1分30秒的数据采集时间500000
        #num=300000
        num=300000
        for i in range(num):  # 循环读取数据
            # 从DAQ设备读取每个通道的2个样本数据
            data = task.read(number_of_samples_per_channel=2)
            # 对每个通道读取到的2个样本数据求平均值，以平滑数据
            data = [sum(vector) / len(vector) for vector in data]
            # 每隔20次读取，打印当前数据并将其添加到data_print列表中
            if i % 4 == 0:#原来是20 
                print(f'Task Data {i/num}% (Run {run_number}): ') # 打印提示信息
                pp.pprint(data) # 使用pprint美观地打印数据
                data_print.append(data) # 将处理后的数据添加到存储列表中
        # 将收集到的数据转换为NumPy数组，并进行转置操作，以便后续处理或保存
        data = np.array(data_print).T
        data = data.T # 再次转置，确保数据格式符合预期
        task.stop() # 停止DAQ任务，结束数据采集
        task.close() # 关闭DAQ任务，释放资源
    
    return data

# num_channels = data.shape[1]
# fig, axes = plt.subplots(num_channels, 1, figsize=(8, 10), sharex=True)

# for i, ax in enumerate(axes):
#     ax.plot(data[:, i], marker='o', label=f'Channel {i}')
#     ax.set_title(f'Channel {i}')
#     ax.set_ylabel('Value')
#     ax.grid(True)
#
#     ax.legend()
#
# plt.xlabel('Index')
# plt.show()



# # 创建包含 4 个子图的大图
# fig, axs = plt.subplots(5, 1, figsize=(10, 15), sharex=True)

# for i in range(5):
#     axs[i].plot(data[:, i], label=f'Column {i + 1}')
#     axs[i].set_ylim(-2, 5)
#     axs[i].set_ylabel("Value")
#     axs[i].legend()

# axs[-1].set_xlabel("Index")
# fig.suptitle("4 Subplots with y-axis [0, 5]")

# plt.tight_layout()
# plt.show()

# # 创建包含所有列数据的大图
# plt.figure(figsize=(10, 5))
# for i in range(5):
#     plt.plot(data[:, i], label=f'Column {i + 1}')



# plt.ylim(-2, 5)
# plt.xlabel("Index")
# plt.ylabel("Value")
# plt.title("Combined Plot with y-axis [0, 5]")
# plt.legend()
# plt.show()

# 主程序：重复执行三次测量
if __name__ == "__main__":
    # 获取今天的日期
    today = datetime.now()
    month = today.month
    day = today.day
    
    print(f"开始执行三次电压测量，日期：{month}_{day}")
    
for run_num in range(1,8):  # 执行三次，改为执行4次
    #run_num=2
    print(f"\n=== 开始第 {run_num} 次测量 ===")
    
    # 执行测量
    data = run_voltage_measurement(run_num)
    
    # 处理数据
    result = find_rows_above_threshold(data, 0.05, 0.01)
    
    # 生成文件名
    filename = f'train—pulse负正15V30%2A500ms15R_{month}_{day}_{run_num}.csv'
    
    # 保存数据
    df = pd.DataFrame(data)
    df.to_csv(filename, index=False)
    
    print(f"第 {run_num} 次测量完成，数据已保存到 {filename}")
        
        #可选：保存处理结果
        # result_filename = f'row_num_{month}_{day}_{run_num}.csv'
        # df_result = pd.DataFrame(result)
        # df_result.to_csv(result_filename, index=False)
    # run_num=2
    # print(f"\n=== 开始第 {run_num} 次测量 ===")
    
    # # 执行测量
    # data = run_voltage_measurement(run_num)
    
    # # 处理数据
    # result = find_rows_above_threshold(data, 0.05, 0.01)
    
    # # 生成文件名
    # filename = f'data_{month}_{day}_{run_num}.csv'
    
    # # 保存数据
    # df = pd.DataFrame(data)
    # df.to_csv(filename, index=False)
    
    # print(f"第 {run_num} 次测量完成，数据已保存到 {filename}")
    # print("\n所有测量完成！")