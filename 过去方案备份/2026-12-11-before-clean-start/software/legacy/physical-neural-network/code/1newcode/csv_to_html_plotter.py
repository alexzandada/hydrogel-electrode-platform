import pandas as pd
import plotly.graph_objects as go
import plotly.offline as pyo
import os
import glob
from pathlib import Path

def create_html_plot(csv_file_path):
    """
    读取CSV文件并创建HTML图表
    """
    try:
        # 读取CSV文件
        df = pd.read_csv(csv_file_path)
        
        # 获取文件名（不含扩展名）
        file_name = Path(csv_file_path).stem
        
        # 创建图表
        fig = go.Figure()
        
        # 为每一列添加线条
        for i, column in enumerate(df.columns):
            fig.add_trace(go.Scatter(
                x=df.index,      # 使用索引作为x轴
                y=df[column],    # 使用列数据作为y轴
                mode='lines',
                name=f'Channel {column}',
                line=dict(width=1)    # 设置线条宽度
            ))
        
        # 设置图表布局
        fig.update_layout(
            title=f'数据可视化 - {file_name}',
            xaxis_title='样本点',
            yaxis_title='电压值',
            hovermode='x unified',   # 鼠标悬停时显示所有通道数据
            width=1200,
            height=600,
            showlegend=True,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # 生成HTML文件路径
        html_file_path = csv_file_path.replace('.csv', '.html')
        
        # 保存为HTML文件
        pyo.plot(fig, filename=html_file_path, auto_open=False)
        
        print(f"已生成HTML文件: {html_file_path}")
        return html_file_path
        
    except Exception as e:
        print(f"处理文件 {csv_file_path} 时出错: {str(e)}")
        return None

def process_all_csv_files(directory_path):
    """
    处理指定目录下的所有CSV文件
    """
    # 查找所有CSV文件
    csv_pattern = os.path.join(directory_path, '*.csv')
    csv_files = glob.glob(csv_pattern)
    
    if not csv_files:
        print(f"在目录 {directory_path} 中未找到CSV文件")
        return
    
    print(f"找到 {len(csv_files)} 个CSV文件")
    
    generated_files = []
    
    # 处理每个CSV文件
    for csv_file in csv_files:
        print(f"\n正在处理: {csv_file}")
        html_file = create_html_plot(csv_file)
        if html_file:
            generated_files.append(html_file)
    
    print(f"\n处理完成！共生成 {len(generated_files)} 个HTML文件:")
    for html_file in generated_files:
        print(f"  - {html_file}")

if __name__ == "__main__":
    # 设置目标目录
    target_directory = f"C:/Users/86134/Desktop/物理神经网络/code/20251222_cos放大10万倍_55"
    print(f"开始处理目录: {target_directory}")
    process_all_csv_files(target_directory)
    print("\n所有文件处理完成！")