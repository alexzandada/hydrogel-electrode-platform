# 水凝胶多电极实验平台

| 要找什么 | 从这里开始 |
|---|---|
| 模型、配图、STL、打印和装配 | **[当前机械方案：V2.6](mechanical/README.md)** · 2 mm 方电极四脚杯平台，首件试装版 |
| 电路、嘉立创 EDA、PCB 和引脚映射 | **[硬件：SAMD21 三板](electronics/README.md)** · EDA、PCB、器件和映射 |
| 上位机和固件 | **[软件：上位机和固件](software/README.md)** · [Mac 完整版](software/mac/README.md)、[Windows EPX1](software/epx1/README.md)、[FXT1 电阻测试](software/fxt1/README.md) |

## 当前机械：V2.6

[![V2.6 四脚杯平台总装预览](outputs/T022/four-post-v2-6/images/01_assembly.png)](mechanical/README.md)

[完整文件夹](outputs/T022/four-post-v2-6/) · [下载](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t022-four-post-v2.6) · [旧机械版本](mechanical/archive/README.md)

新增可选：[V2.7 双尺寸最小改动版](outputs/T028/four-post-v2-7-modular/README_先读.md)，支持 75×25 / 75×50 托片，保留旧螺孔与电极板接口；完整模型、STL、PDF、图纸与下载包已纳入主分支。V2.6 仍保留现有入口，实物验收按各版记录判断。

## 当前电路：SAMD21 三板

[当前 SAMD21 三板方案](electronics/CURRENT.md)中的嘉立创工程包更新为 11 月 18 日版本，包含测试板。三板引脚网络、器件型号与数值已比对一致，原有映射和软件交接继续沿用。工程下载与校验见 [硬件归档](electronics/releases/2026-11-10-samd21-three-board-final/README.md)。

配套测试板：**[仿水凝胶测试板子](electronics/releases/2026-11-22-hydrogel-simulator-test-board/README.md)**，0603、200Ω/1kΩ 并联网络，含可编辑工程、配图、清单和核验。

## 项目资料

**[目录与文件归属](docs/PROJECT_LAYOUT.md)** · 查看软件、硬件、机械、数据和交接分别放在哪里。

- [项目现状](PROJECT_STATE.md) · [任务清单](TASKS.md) · [设计决策](DECISIONS.md) · [交接记录](docs/handoffs/)
- [交付索引](outputs/README.md) · [原 V3 文件索引](docs/ASSET_INDEX.md) · [实验数据位置](data/README.md)
- [跨设备快速开始](docs/QUICKSTART.md) · [Windows 接入](docs/WINDOWS_SETUP.md) · [项目约定](AGENTS.md) · [Git 工作流](docs/GIT_WORKFLOW.md)
- [ChatGPT 项目接续说明](docs/CHATGPT_PROJECT_SETUP.md) · [项目指令模板](docs/CHATGPT_PROJECT_INSTRUCTIONS.md)

机械试装和电气、生产验证分别以各自的验收记录为准。
