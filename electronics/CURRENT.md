# 当前硬件状态

开放式石墨棒原型继续使用 **XIAO SAMD21 Plus 主控板**。手头主控对应的接口以原始工程、网表和引脚映射交叉核对。新冠簧转接板的针序、接地和量程仍待验证。

| 资料 | 入口 |
|---|---|
| 11 月 18 日嘉立创原生工程 | [SAMD21 工程包](releases/2026-11-10-samd21-three-board-final/eda/hardware-final-20261110.epro2) |
| PCB、原理图、BOM | [主控硬件归档](releases/2026-11-10-samd21-three-board-final/README.md) |
| 引脚映射和固件移交 | [三板软件交接](releases/2026-11-10-samd21-three-board-final/firmware-handoff/) |
| 工程版本和校验 | [CURRENT.json](CURRENT.json) |

原生工程包含主控、原上下极板和测试板。原上下极板服务于旧夹具，首件按新转接板核对激励通道与各独立采样回路。机械前提见 [V3.3 原型](../mechanical/open-top-graphite/README.md)。
