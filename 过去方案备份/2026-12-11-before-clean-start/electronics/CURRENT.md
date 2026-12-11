# 当前硬件方案

**开放式石墨棒方案继续复用现有 XIAO SAMD21 Plus 主控板。** 新夹具使用干侧冠簧母座与转接板，转接板针序和接线应依据本页关联的原生工程、网表和通道表核对。原三板工程内的上下极板为旧夹具配套件。机械范围见 [V3.3 原型](../mechanical/open-top-graphite/README.md)，旧方案见[完整备份](../过去方案备份/README.md)。

## 工程包更新（2026-11-18）

[当前嘉立创工程](releases/2026-11-10-samd21-three-board-final/eda/hardware-final-20261110.epro2)已更新为 11 月 18 日文件，含主控、上下极板和测试板。原 SAMD21 三板方案继续作为硬件依据。已逐项核对 577 个 PCB 引脚网络和 172 个器件的型号/数值属性，全部一致，原有引脚映射、通道表及软件交接继续沿用。

工程文件的日期、SHA256 和核验记录见 [CURRENT.json](CURRENT.json) 及 [归档说明](releases/2026-11-10-samd21-three-board-final/README.md)。本轮 [PR #14](https://github.com/alexzandada/hydrogel-electrode-platform/pull/14)已获用户合并授权，合并后的工程更新按本节接续。


**HW-FINAL-2026-11-10：SAMD21三板硬件设计定稿。**

当前实现与固件开发依据：[完整定稿归档](releases/2026-11-10-samd21-three-board-final/README.md)。包括嘉立创EDA可导入工程、三板原理图PDF、PCB源码、器件表和完整软件交接。

当前硬件：XIAO SAMD21 Plus＋ADS131M08＋MCP23017＋ULN2803A＋GAQW212G2EH，14路上电极/5路下电极。机器可读入口：[CURRENT.json](CURRENT.json)。

此条目替代T017 STM32 R2和T013旧六板的“当前硬件”地位，旧硬件候选PR #9已关闭，PR #5原已关闭；T013/T017远端分支已删除，原PR与提交只作历史。当前机械版本/待验收项保持原状态。设计定稿不等于已制造、已实板验证或固件已完成；详见归档中的验证边界。

用户已明确授权合并及淘汰旧硬件。[PR #10](https://github.com/alexzandada/hydrogel-electrode-platform/pull/10)于2026-11-10合入`main`，合并提交`6ae959f71042587995af986607af183a5e9fc582`，此版本现为主分支默认硬件依据。机械交付及历史记录见 [机械入口](../mechanical/README.md)。
