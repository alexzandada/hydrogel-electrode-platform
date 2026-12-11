# 硬件｜电路、EDA 与 PCB

**当前复用：SAMD21 主控板。** [V3.3 原型](../mechanical/open-top-graphite/README.md)接续冠簧转接板，原上下极板用于过去的夹持方案。

**原三板工程基线。** 嘉立创工程包于 2026-11-18 更新，内含主控、上下极板和测试板。主控为 XIAO SAMD21 Plus，支持 14 路上电极和 5 路下电极。引脚与通道映射继续沿用已核对的正式资料。

| 要做什么 | 从这里开始 |
|---|---|
| 打开或继续编辑电路 | [当前硬件状态与验证边界](CURRENT.md) · [下载嘉立创 .epro2 工程](releases/2026-11-10-samd21-three-board-final/eda/hardware-final-20261110.epro2) |
| 查原理图、PCB、网表、BOM | [硬件归档索引](releases/README.md) · [完整归档说明](releases/2026-11-10-samd21-three-board-final/README.md) |
| 查上位机、固件用的引脚 | [SAMD21 软件交接与映射](releases/2026-11-10-samd21-three-board-final/firmware-handoff/) |
| 仿水凝胶通断和测量测试 | **[仿水凝胶测试板子](releases/2026-11-22-hydrogel-simulator-test-board/README.md)** · 75×25 mm，0603 并联电阻，可编辑工程和完整下载包 |
| 查板形、安装孔、接头净空 | [机械入口与装配尺寸](../mechanical/README.md)。机械模型仅提供接口尺寸，电气定义以 EDA 为准。 |

11 月 18 日的原生工程是当前接续源。归档里的 11 月 10 日 PDF、网表、文本快照有自己的日期，不能当作新一次 EDA 导出。当前归档未附 Gerber，实板及生产验证以各自记录为准。

旧 T017 STM32、T013 六板已退出当前方案，保留历史 [PR #9](https://github.com/alexzandada/hydrogel-electrode-platform/pull/9) 和 [PR #5](https://github.com/alexzandada/hydrogel-electrode-platform/pull/5)。原 V3 的 [PCB 机械图](../PCB_mechanical_only/)不作为电路接续依据。

[回项目首页](../README.md) · [目录与文件归属](../docs/PROJECT_LAYOUT.md)

[历史硬件候选索引](architecture/README.md)提供 T017 STM32 三板、T013 六板及相关资料。
