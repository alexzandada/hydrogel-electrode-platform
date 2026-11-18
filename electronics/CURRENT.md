# 当前硬件方案

**HW-2026-11-18** 为本次用户指定的最新硬件设计，完整文件见 [11 月 18 日工程归档](releases/2026-11-18-current-project/README.md)。

工程含主控、上极板、下极板和测试板的原理图与 PCB，原始文件为 `ProPrj_物理神经网络_2026-11-18.epro2`。主控延续 XIAO SAMD21 Plus、14 路激励及 5 路回流架构。机器可读版本和文件校验信息见 [CURRENT.json](CURRENT.json)。

T023 已按用户要求准备本工程上传及最新硬件入口更新，目标分支为 `task/t023-win-hardware-20261118`。main 的入口在本次 PR 合并后切换。此次仅核验工程归档完整性，DRC/ERC、实板性能及固件适配仍需各自验证。

[11 月 10 日定稿](releases/2026-11-10-samd21-three-board-final/README.md)保留为历史设计与软件交接来源。
