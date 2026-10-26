# 软件工程入口

**用户确认：以下代码是前人项目的参考代码，原项目与当前项目不完全相同。尚未适配当前项目，不作为本项目已实现或已验证功能的证据。**

已导入 [前人项目参考代码](legacy/physical-neural-network/README.md)，包括 Arduino 固件、采集/分析脚本和随附 artdaq 包；目录层级与文件字节原样保留。原参考代码的主要入口为 `legacy/physical-neural-network/code/1newcode/dataprocess.py` 与 `voltage_measure.py`，标准化 Arduino 代码在 `arduino_code_standardized/`。

这些代码对应既有实验设备，尚未适配 V3 的 14+5 独立通道，也未完成驱动或依赖环境验证。本次没有运行采集、刷写固件或处理原始数据。原始 CSV、HTML 和历史压缩包位于 Git 忽略的 `data/local/physical-neural-network/`，另见 [导入报告](../docs/imports/T009-WINDOWS_IMPORT.md)。

协作脚本在 scripts/，机械生成与检查脚本在 source/。新平台后续软件按 firmware/、acquisition/、analysis/ 分区，记录平台、依赖版本、启动方式、数据格式、单位与校准版本。实验参数确认后再形成运行配置。

## 历史实验数据摘要工具

`analysis/summarize_reference_data.py` 与 `analysis/requirements-summary.txt` 源自 T013，用于历史参考数据整理，不是新三板 STM32 硬件的采集驱动或经过验证的固件。查看 `data/summaries/T013-v1/` 中来源和环境说明后再复用。
