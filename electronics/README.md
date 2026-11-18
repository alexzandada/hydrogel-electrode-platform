# 电子工程入口

嘉立创工程包于 **2026-11-18** 更新，当前下载见 [原路径](releases/2026-11-10-samd21-three-board-final/eda/hardware-final-20261110.epro2)。文件内包含测试板，三板原有引脚映射及软件交接沿用。更新记录见 [归档说明](releases/2026-11-10-samd21-three-board-final/README.md)。


**当前硬件设计定稿：[HW-FINAL-2026-11-10 / SAMD21三板方案](CURRENT.md)。**

从[完整归档](releases/2026-11-10-samd21-three-board-final/README.md)取得可导入工程、原理图PDF、PCB源码、器件清单和软件指引。14路上电极、5路下电极，主控XIAO SAMD21 Plus；上/下极板为被动板。

旧T017 STM32三板R2与T013六板属于历史硬件候选，不再作为当前实现依据；PR #9已关闭、T013/T017旧硬件远端分支已删除；保留原PR和历史提交，不再作为活动方案。V3的[PCB机械接口](../PCB_mechanical_only/)与[逻辑通道表](../electrode_channels.csv)是历史机械资料，不得覆盖当前EDA网表的引脚/网络定义。

机械T016/V4的审核/实物状态独立，未因电路定稿自动改变。当前设计冻结不等于已制造、通过电气/热/精度验证或软件已完成，下一步按软件指引分阶段编译与限流台架验证。

用户已明确LM317是个人学习资料，不属于本项目，旧资料不得重新导入。

[PR #10](https://github.com/alexzandada/hydrogel-electrode-platform/pull/10)已按用户授权合入main（`6ae959f71042587995af986607af183a5e9fc582`）；本入口指向主分支当前定稿，不再处于待合并状态。
