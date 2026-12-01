# 软件｜上位机、固件与测试

| 需要什么 | 位置与状态 |
|---|---|
| 本项目 EPX1 四实验工作台 | [EPX1 文档、Windows 上位机、固件和测试](https://github.com/alexzandada/hydrogel-electrode-platform/tree/task/T021-win-experiment-workbench/software/epx1)在独立分支；未合入 main。可先按分支说明使用模拟模式。 |
| FXT1 电阻测试板 | [FXT1 网页、软件、固件和测试](fxt1/README.md)，配套 14 路电阻负载板。 |
| 引脚、通道与硬件前提 | [SAMD21 硬件交接与映射](../electronics/releases/2026-11-10-samd21-three-board-final/firmware-handoff/)，电气定义统一由硬件目录维护。 |
| 前人项目参考 | [legacy 参考索引](legacy/README.md)。这里保留早期 Arduino、采集和分析程序，未适配当前平台。 |
| 实验记录和原始数据 | [数据目录说明](../data/README.md)。原始记录不进入普通 Git 同步。 |

新软件按项目放进 software/ 下独立目录；建议把 host/、firmware/、tests/ 与 README 放在同一项目根内，以 README 写明平台、依赖、启动方式、数据和验证状态。

[回项目首页](../README.md) · [目录与文件归属](../docs/PROJECT_LAYOUT.md)
