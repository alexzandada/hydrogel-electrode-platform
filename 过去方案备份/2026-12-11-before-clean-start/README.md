# 水凝胶多电极实验平台

| 要找什么 | 从这里开始 |
|---|---|
| 当前机械方向 | [V3.3 开放式石墨棒电极](mechanical/open-top-graphite/README.md) · 原型方案 |
| 主控板、原理图和引脚 | [SAMD21 主控板复用](electronics/CURRENT.md) · [EDA 与 PCB 入口](electronics/README.md) |
| 上位机和固件 | [软件入口](software/README.md) · [Mac 完整版](software/mac/README.md) · [Windows EPX1](software/epx1/README.md) · [FXT1 电阻测试](software/fxt1/README.md) |
| 过去方案 | [项目完整快照、旧版索引和 Release 附件](过去方案备份/README.md) |

## 开放式石墨棒电极

将水凝胶与石墨棒装入可整体取出的 PETG 湿侧托架。棒端从胶面约露出 3 mm，下端插入干侧冠簧母座，胶面敞开供俯拍枝晶。维持 14 路激励、5 路采样的兼容目标，首件也可按 9 路激励、5 路采样验证。

现有 **XIAO SAMD21 Plus 主控板继续使用**。新夹具和冠簧转接板按原主控接口验证，装配尺寸、材料相容性与枝晶生长仍待首件试验。原上下极板和仿水凝胶测试板的工程见[硬件入口](electronics/README.md)。

## 项目资料

- [目录与文件归属](docs/PROJECT_LAYOUT.md) · [交付索引](outputs/README.md) · [实验数据位置](data/README.md)
- [项目现状](PROJECT_STATE.md) · [任务清单](TASKS.md) · [设计决策](DECISIONS.md) · [交接记录](docs/handoffs/)
- [跨设备快速开始](docs/QUICKSTART.md) · [Windows 接入](docs/WINDOWS_SETUP.md) · [项目约定](AGENTS.md) · [Git 工作流](docs/GIT_WORKFLOW.md)
- [ChatGPT 项目接续说明](docs/CHATGPT_PROJECT_SETUP.md) · [项目指令模板](docs/CHATGPT_PROJECT_INSTRUCTIONS.md)
