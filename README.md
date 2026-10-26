# 水凝胶多电极实验平台

这里是在原有 **hydrogel_pogo_v3** 工程上接入的 ChatGPT + Codex + GitHub 跨 Mac/Windows 工作流。原有源文件、模型、打印资料和校验报告保留原路径，未被重建或改写。工程状态见 [PROJECT_STATE.md](PROJECT_STATE.md)。

Windows 已接入并导入参考资料。**导入代码来自前人的参考项目，与当前项目不完全相同，尚未适配或验证为本项目软件。** 来源与适用范围见 [参考代码说明](software/legacy/physical-neural-network/README.md)。

LM317已按用户说明划为个人学习资料，并从当前项目移除。

本轮两端汇总、Windows更新命令与数据边界见[同步状态](docs/SYNC_STATUS.md)。Mac历史机械方案见[归档入口](mechanical/archive/README.md)。

## V4机械暂用方案（2026-10-26）

按用户明确要求整理并上传最新独立交付。入口：[先读与总清单](outputs/T016/水凝胶平台_最新完整交付_V4_20261026/00_先读与总清单.md)，包括完整Blender、打印10种12件、试配片及选配限位、采购16类、PCB机械接口、示意图、源工程和验证。PCB背面筋退让3mm，按突出≤2mm留1mm名义余量；PCB位置不变。

本分支是暂用机械方案，仍需首件实测；材料、PCB电气/Gerber、连接器/针表和胶种待定。未合并main，也未把T013电气提案当成已选电路。原根目录旧2mm V3保留，制作本5mm方案使用上述独立文件夹。

## 每次只记住三件事

1. 开工：打开本地项目目录，先同步，再让 Codex 读 AGENTS.md、PROJECT_STATE.md、TASKS.md、DECISIONS.md 与最新交接。
2. 做事：每个明确交付对应一个任务 ID 和一个分支；ChatGPT 讨论形成任务与决策，Codex 在工程中落实并检查。
3. 换电脑：保存源文件、更新状态、生成交接、提交并推送；另一台电脑拉取相同分支，再继续。未推送的文件不会通过 GitHub 到另一台电脑。

## 入口

| 文件/目录 | 作用 |
|---|---|
| [PROJECT_STATE.md](PROJECT_STATE.md) | 当前事实、缺口、下一步 |
| [TASKS.md](TASKS.md) | 任务、负责人/设备、状态和完成条件 |
| [DECISIONS.md](DECISIONS.md) | 已批准决策、提议与依据 |
| [docs/QUICKSTART.md](docs/QUICKSTART.md) | 两台设备首次配置与每日操作 |
| [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md) | 分支、同步、冲突和二进制规范 |
| [docs/CHATGPT_PROJECT_SETUP.md](docs/CHATGPT_PROJECT_SETUP.md) | ChatGPT Project 手动设置指南 |
| [docs/CHATGPT_PROJECT_INSTRUCTIONS.md](docs/CHATGPT_PROJECT_INSTRUCTIONS.md) | 可直接粘贴的项目指令 |
| [docs/handoffs/](docs/handoffs/) | 按任务和时间保存的交接记录 |
| [docs/ASSET_INDEX.md](docs/ASSET_INDEX.md) | 现有文件及历史版本位置 |
| [README_先读.md](README_先读.md) | 原 V3 设计、打印、采购和重建说明 |
| [mechanical/](mechanical/README.md) | 机械工程入口，指向现有文件 |
| [electronics/](electronics/README.md) | 电路与PCB工作入口 |
| [software/](software/README.md) | 控制、采集、分析软件工作入口 |
| [Windows 接入](docs/WINDOWS_SETUP.md) | 本机统一目录、旧资料导入与 Mac 接续 |
| [旧实验资料导入](docs/imports/T009-WINDOWS_IMPORT.md) | 文件位置、数据边界与逐文件校验清单 |
| [outputs/](outputs/README.md) | 新生成交付与上下文包 |

GitHub 目标：`alexzandada/hydrogel-electrode-platform`（私有；实际接通状态见 PROJECT_STATE.md）。本地工程和 GitHub 是工程文件的版本来源；ChatGPT 中的附件是上传时的快照。已有 ChatGPT Project“物理神经网络”可由用户选择复用；本次没有建立或更改 ChatGPT Project。

首次配置与具体命令从 [QUICKSTART](docs/QUICKSTART.md) 开始。日常可在项目根目录运行：

```text
python3 scripts/project.py status
python3 scripts/project.py verify
python3 scripts/project.py context
```

Windows 将 `python3` 换为 `py -3`。模型重建使用 Blender 5.x 内置 Python，协作脚本仅需标准 Python 库。原模型的 CAD 检查结果不等于实物已制造、已通电或实验已完成。
