# 当前硬件方案

**HW-FINAL-2026-11-10：SAMD21三板硬件设计定稿。**

当前实现与固件开发依据：[完整定稿归档](releases/2026-11-10-samd21-three-board-final/README.md)。包括嘉立创EDA可导入工程、三板原理图PDF、PCB源码、器件表和完整软件交接。

当前硬件：XIAO SAMD21 Plus＋ADS131M08＋MCP23017＋ULN2803A＋GAQW212G2EH，14路上电极/5路下电极。机器可读入口：[CURRENT.json](CURRENT.json)。

此条目替代T017 STM32 R2和T013旧六板的“当前硬件”地位，旧硬件候选PR #9已关闭，PR #5原已关闭；T013/T017远端分支已删除，原PR与提交只作历史。当前机械版本/待验收项保持原状态。设计定稿不等于已制造、已实板验证或固件已完成；详见归档中的验证边界。

用户已明确授权合并及淘汰旧硬件。[PR #10](https://github.com/alexzandada/hydrogel-electrode-platform/pull/10)于2026-11-10合入`main`，合并提交`6ae959f71042587995af986607af183a5e9fc582`，此版本现为主分支默认硬件依据。机械PR #8及T014/T016机械分支保持不变。
