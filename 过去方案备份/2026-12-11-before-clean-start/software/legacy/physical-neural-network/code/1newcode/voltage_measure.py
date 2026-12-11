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
            rate=2500, sample_mode=AcquisitionType.CONTINUOUS, samps_per_chan=5)
        # 2500/5 = 500， 1500000/500 = 3000s = 50min
        task.start() # 启动DAQ任务，开始数据采集
        # 循环读取数据，共进行300000次读取操作 
        # 备注：50000次循环大约对应1分30秒的数据采集时间500000
        #num=300000 
        num=1500000
        for i in range(num):  # 循环读取数据
            # 从DAQ设备读取每个通道的2个样本数据

            # 可以考虑改为4个样本以提高稳定性，因为i%4其实是4个样本的均值
            data = task.read(number_of_samples_per_channel=5)
            # 对每个通道读取到的2个样本数据求平均值，以平滑数据
            data = [sum(vector) / len(vector) for vector in data]
            # 每隔20次读取，打印当前数据并将其添加到data_print列表中
            if i % 1 == 0: #原来是20 
                print(f'Task Data {i/num}% (Run {run_number}): ') # 打印提示信息
                pp.pprint(data) # 使用pprint美观地打印数据
                data_print.append(data) # 将处理后的数据添加到存储列表中
        # 将收集到的数据转换为NumPy数组，并进行转置操作，以便后续处理或保存
        data = np.array(data_print).T
        data = data.T # 再次转置，确保数据格式符合预期
        task.stop() # 停止DAQ任务，结束数据采集
        task.close() # 关闭DAQ任务，释放资源
    
    return data

# 主程序：重复执行三次测量
if __name__ == "__main__":
    # 获取今天的日期
    today = datetime.now()
    month = today.month
    day = today.day
    
    print(f"开始执行三次电压测量，日期：{month}_{day}")
    timestamp1 = datetime.now().strftime("%Y%m%d_%H:%M:%S")
    # 将所有采集一次性完成
    for run_num in range(1,2):  
        print(f"\n=== 开始第 {run_num} 次测量 ===")
        
        # 执行测量
        data = run_voltage_measurement(run_num)
        
        # 生成文件名
        filename = f'train—pulse_number_负正15V2A500ms1R_{month}_{day}_{run_num}.csv'
        
        # 保存数据
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False)
        
        print(f"第 {run_num} 次测量完成，数据已保存到 {filename}")
    timestamp2 = datetime.now().strftime("%Y%m%d_%H:%M:%S")
    print(f"开始测量时间戳: {timestamp1}")
    print(f"结束测量时间戳: {timestamp2}")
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