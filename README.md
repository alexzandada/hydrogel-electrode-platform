# 水凝胶多电极实验平台

## 最新硬件更新（2026-11-18）

**[HW-2026-11-18 完整工程](electronics/releases/2026-11-18-current-project/README.md)**已按用户指定文件归档，覆盖主控、上下极板与测试板的原理图和 PCB。下载入口及版本指针见 [当前硬件](electronics/CURRENT.md)。本更新通过 T023 分支提交，主分支入口以 PR 合并结果为准。


## 最新机械方案（2026-11-18）

**[V2.6 四脚杯机械方案](outputs/T022/four-post-v2-6/README_先读.md)**面向 2 mm 电极。P04 导向孔由 V2.5 的 4.60 mm 加深到 5.20 mm，中央托面仍为 1.60 mm。已装 V2.4 的用户可成对重打 P01、P04，沿用 PCB 和五金。详见 [V2.6 下载](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t022-four-post-v2.6)。下方 V2.4 与 5 mm 电极 T016 V4 资料按原版本保留。

## 机械更新（2026-11-15）

**[V2.4 四脚杯机械方案](outputs/T020/four-post-v2-4/README_先读.md)**适配 2×2 mm 工作面电极、M6 带橡胶脚杯与错孔 M3 普通直通孔 PCB。配套可编辑 Blender、毫米 STL、装配与采购说明；是首件试装版。完整包和仅打印包见 [V2.4 预发布下载](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t020-four-post-v2.4)。5×5×5 mm 电极的 [T016 V4 暂用方案](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t016-v4-provisional-20261026) 继续单独保留，两套机械件和 PCB 接口不能混用。

## 历史硬件定稿更新（2026-11-10）

用户已将当前实际EDA三板方案确定为硬件设计定稿：**[HW-FINAL-2026-11-10 / XIAO SAMD21 Plus三板](electronics/CURRENT.md)**。归档含可导入工程、原理图PDF、PCB源码、器件表、完整引脚映射及软件开发指引。

本版本的14路上电极/5路下电极方案替代旧T017 STM32 R2与T013六板的当前硬件地位。旧硬件PR/提交保留历史，T013/T017旧硬件分支已删除；机械T016/V4的状态不变。设计定稿不代表实板或生产验证通过，后续编码以此版本和它列出的待确认项为准。

**[PR #10](https://github.com/alexzandada/hydrogel-electrode-platform/pull/10)已按用户确认合入main，合并提交`6ae959f71042587995af986607af183a5e9fc582`。PR #9已关闭，T013/T017旧硬件分支已删除。****下方2026-10-26导航为历史状态，不再用于选择当前硬件方案。**


## 历史导航（2026-10-26）

**先区分“已合并主分支的基线”和“仍在开发分支的新版”。**

| 模块 | `main` 已审核基线 | 当前最新候选（尚未合并 main） |
|---|---|---|
| 机械 | 根目录 `hydrogel_pogo_V3.blend`、`STL_mm/`，原 5×5×2 mm 电极方案 | [T016 / PR #8：完整 V4 机械交付](https://github.com/alexzandada/hydrogel-electrode-platform/pull/8)，适配 5×5×5 mm 电极，含 Blender、STL、打印/采购、PCB 机械接口与检查记录 |
| 电路 | 仅有 V3 PCB 机械接口与通道映射；无经过验证的可生产电路 | [T017 / PR #9：三板 STM32 硬件 R2](https://github.com/alexzandada/hydrogel-electrode-platform/pull/9)：14 路上电极开关、5 路下电极测量、公共正电压最高 15V；小电流量程、保护和 PCB 尚待落实 |
| 数据/软件 | 旧实验资料索引、历史参考代码 | T013 实验数据摘要、原始流程附件和摘要工具已转入 T017，仅为参考数据，不是本机实测或新固件 |

- **当时的 5 mm 电极机械候选是 T016 V4**。[V4 暂用版 Release](https://github.com/alexzandada/hydrogel-electrode-platform/releases/tag/t016-v4-provisional-20261026) 保留原始交付 ZIP 与校验值。T014 的尺寸链、示意图及原提交历史已并入 T016；[原 PR #6](https://github.com/alexzandada/hydrogel-electrode-platform/pull/6) 已关闭，仅作历史论证。
- **电路唯一最新候选是 T017 R2**。旧 T013 双极性六板方案被取代；其数据摘要、需求附件和历史电路资料已归入 T017，明确标记旧版本不得用于新电路实施。[原 PR #5](https://github.com/alexzandada/hydrogel-electrode-platform/pull/5) 已关闭。
- **T015 协作审批规范已合入 main**（合并提交 `c5c9bdc`）。设计确认不等于提交、推送或合并确认；各操作按 [AGENTS.md](AGENTS.md) 和 [Git 工作流](docs/GIT_WORKFLOW.md) 执行。
- **所有机械、电气验证仍处于设计与文档阶段**：未验证实际样品接触平整度、装配受力、板上净空、过流切换、测量精度、原理图/PCB/固件或实物实验。不得据此直接上电。
- **数据边界**：约 6.56 GiB 前人实验原始资料仍仅在 Windows 的 Git 忽略目录，尚需异盘备份；其轻量摘要进入 T017 不等于已备份原件。

**下一步建议：**先校核/首件试装 V4 的 5 mm 电极、背面顶针和间隙；与此同时冻结 T017 小电流量程、保护真值表与精度验收指标，再开展单通道低压限流验证，最后进入原理图、PCB 与固件。各项经审阅再分别合并。

详尽现状与跨机接续参见 [PROJECT_STATE.md](PROJECT_STATE.md)。下面保留项目原有跨设备工作流说明。

这里是在原有 **hydrogel_pogo_v3** 工程上接入的 ChatGPT + Codex + GitHub 跨 Mac/Windows 工作流。原有源文件、模型、打印资料和校验报告保留原路径，未被重建或改写。工程状态见 [PROJECT_STATE.md](PROJECT_STATE.md)。

Windows 已接入并导入参考资料。**导入代码来自前人的参考项目，与当前项目不完全相同，尚未适配或验证为本项目软件。** 来源与适用范围见 [参考代码说明](software/legacy/physical-neural-network/README.md)。

LM317已按用户说明划为个人学习资料，并从当前项目移除。

本轮两端汇总、Windows更新命令与数据边界见[同步状态](docs/SYNC_STATUS.md)。Mac历史机械方案见[归档入口](mechanical/archive/README.md)。

## 每次只记住三件事

1. 开工：打开本地项目目录，先同步，再让 Codex 读 AGENTS.md、PROJECT_STATE.md、TASKS.md、DECISIONS.md 与最新交接。
2. 做事：每个明确交付对应一个任务 ID 和一个分支；所有方案、设计、代码和文件改动先在 ChatGPT 详细解释内容、理由、备选方案、影响及拟改文件，再按用户明确确认的范围落实。完整确认规则见 [AGENTS.md](AGENTS.md)。
3. 换电脑：保存本地源文件、更新状态、生成交接；取得用户对具体内容及提交、推送等操作的明确确认后才发布，合并须在明确确认范围内。另一台电脑拉取相同分支再继续；未确认仅保留本地草案，未推送文件不会通过 GitHub 到另一台电脑。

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
