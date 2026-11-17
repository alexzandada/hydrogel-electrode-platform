# 软件工程入口

当前 SAMD21 三板平台使用 [EPX1 四实验工作台](epx1/README.md)，含本地网页、Python 服务、批量实验记录管理和 EPX1 固件。

**用户确认：以下代码是前人项目的参考代码，原项目与当前项目不完全相同。尚未适配当前项目，不作为本项目已实现或已验证功能的证据。**

已导入 [前人项目参考代码](legacy/physical-neural-network/README.md)，包括 Arduino 固件、采集/分析脚本和随附 artdaq 包；目录层级与文件字节原样保留。原参考代码的主要入口为 `legacy/physical-neural-network/code/1newcode/dataprocess.py` 与 `voltage_measure.py`，标准化 Arduino 代码在 `arduino_code_standardized/`。

这些代码对应既有实验设备，尚未适配 V3 的 14+5 独立通道，也未完成驱动或依赖环境验证。本次没有运行采集、刷写固件或处理原始数据。原始 CSV、HTML 和历史压缩包位于 Git 忽略的 `data/local/physical-neural-network/`，另见 [导入报告](../docs/imports/T009-WINDOWS_IMPORT.md)。

协作脚本在 scripts/，机械生成与检查脚本在 source/。新平台后续软件按 firmware/、acquisition/、analysis/ 分区，记录平台、依赖版本、启动方式、数据格式、单位与校准版本。实验参数确认后再形成运行配置。
