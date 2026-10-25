# 电子工程入口

V3已有[PCB机械接口](../PCB_mechanical_only/)和[逻辑通道表](../electrode_channels.csv)，仅定义机械与逻辑接口。尚无经确认的V3电极驱动、切换或采集电路。

用户已明确：LM317是个人学习资料，不属于本项目。T012已移除原参考目录，本机独立保留；旧导入与交接中的相关描述只作历史，不应重新导入。

下一项仍为T006电气需求表：先确认电极材料、激励、采集、保护、连接器及校准指标，再设计。19路电极独立，下5路不默认短接。修改板厚、顶针或接口时共同复核机械尺寸链。

## T013 架构提案

[完整电路与六板框架](architecture/T013-v1/README.md)、[器件选择表](architecture/T013-v1/component_selection.csv)、[24路通道表](architecture/T013-v1/channel_map.csv)、[记录/固件规范](architecture/T013-v1/DATA_AND_FIRMWARE.md)已形成。主方案为14路独立DAC激励、5路独立TIA电流接收、同步记录5路电流及19路端口电压。建议范围与验证边界在正文中明确；当前没有绘制原理图或PCB。
