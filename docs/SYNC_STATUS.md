# Mac与云端同步入口

更新：2026-10-25，Asia/Shanghai。T012已按用户说明移除LM317个人学习资料；T010汇总历史保留。最终发布提交以GitHub `main`及本机`git rev-parse HEAD`核对；本文件不自引用最终提交。

## 本轮已核对的内容

| 来源 | 接收与校验 | 同步范围 |
|---|---|---|
| Mac配置T008 | `5b0b02a6ae64a05f6b862659540d7c7e26c5e011` | Mac Git登录、隐私署名和工作流状态；凭据仅在本机 |
| Windows资料T009 | `9d5900accfff5d9145f817d656cb334c75282fa4` | 最初159份均已核对；T012移出22份LM317来源后，当前保留137份参考代码与说明 |
| Mac历史机械 | 本轮复制126份，共32,270,258字节 | 三套独立快照进入`mechanical/archive/`；原目录不动 |
| 当前V3 | 原49份逐项SHA256一致 | 根目录源、模型、参数、STL及原报告保持原样 |

首次Mac基准66b83ed→Windows接收/校验并推回T009→Mac接收/校验的往返已完成。T008/T009均已做来源和差异审阅，T010保留双方历史并经汇总PR纳入main。没有CI检查或第三方评审结论；本轮验证由当前执行者完成。

本轮手工合并PROJECT_STATE与TASKS两份冲突记录，保留双方有效事实；不把各分支旧的“另一设备未完成”继续当成当前状态。原交接文件保留为历史证据。

## 两台设备的位置

- Mac：`/Users/alexander/Documents/Codex/2026-10-23/xia/outputs/hydrogel_pogo_v3`
- Windows：`G:/codex_project/hydrogel-electrode-platform`
- 云端：[私有仓库](https://github.com/alexzandada/hydrogel-electrode-platform)

Windows已有本地数据、凭据和仓库代理配置，不需要重新克隆。不要用ZIP覆盖已有仓库。

## Windows接收本轮汇总

先关闭正在写工程文件的应用，在上述Windows目录打开终端，执行`git status --short --branch`。若有未提交改动或有进行中的Git操作，先在原任务保存并交接，保留现场，不执行下面切换命令。

工作区干净后，按顺序执行；任一步失败即停止并让Codex检查，不继续后面的命令：

```text
git fetch origin
git switch main
git pull --ff-only origin main
py -3 scripts/project.py verify
py -3 scripts/verify_imports.py
git status --short --branch
git rev-parse HEAD
git rev-parse origin/main
```

两个SHA相同且工作区干净才表示Windows也接收了本轮main。原T009分支保留，不继续在已汇总的旧分支新增工作。新任务从最新main建立独立分支，例如（开工前核对ID是否占用）：

```text
py -3 scripts/project.py start --task T013 --device win --slug next-task
```

Mac相同流程将`py -3`换为`python3`。本机main已由本轮执行者核对；未来开工仍需fetch。服务器分支保护尚未设置，继续执行任务分支、差异审阅、PR合并及只快进接收规则。

## 没有随Git同步的内容

Windows的`data/local/physical-neural-network/`有466项CSV、HTML和历史ZIP，共7,047,674,238字节（约6.56 GiB），尚未传到Mac，也没有本轮建立的独立备份。GitHub只有大小/哈希清单，克隆无法获得这些数据。

T011应先选择传输及独立备份位置，按相对路径复制所需数据，原件保留。只复制部分时记录具体子集；全部复制后运行：

```text
python3 scripts/verify_imports.py --include-local-data
```

Windows使用`py -3`。该模式要求清单内全部603项当前Windows来源文件及126项Mac来源文件存在并匹配；缺文件会失败，不会因为缺少数据而通过。默认模式核验263项已同步来源文件，并明确排除466项本地数据。两种模式均只读文件，不执行参考代码、不修改数据，也不建立备份。

ChatGPT Project设置及附件没有随Git改变。请将本轮生成的上下文快照上传到最终选定项目，并使用`docs/CHATGPT_PROJECT_INSTRUCTIONS.md`内指令；最终项目选择仍待用户。GitHub连接器的可访问权限取决于其账户授权，本机Git登录不会自动授予ChatGPT连接器权限。

## 验证边界

本轮检查文件来源、内容哈希、Git提交与交接；未重跑CAD，未执行前人采集/批处理程序，未安装设备驱动或刷写固件，未进行实物实验或重新审定电路。历史参考工程与当前V3的适配、额定参数及原《实验流程.docx》仍待T005/T006。

## T013 Windows 接续与新交付

Windows本轮已实际fetch并从origin/main 087c18e建立task/T013-win-data-summary-pcb-architecture，接收T010/T012内容；运行49项V3及729项来源/本地数据严格校验通过。新增约3.34MB数据摘要和电路框架提案，均在任务分支；是否已合并以PR/当前main为准。Mac可接续该分支查看，无需取得原6.56GiB即可阅读摘要；重跑分析仍需原数据。

## T013 V2续订入口

同一任务分支及PR #5已续订±12V可调框架，最新文件为electronics/architecture/T013-v2/，T013-v1保留历史。原《实验流程(1).docx》已从历史附件取回并附来源/哈希，位于docs/requirements/；此前“原流程尚缺”的记录保留为当时状态。数据摘要仍为data/summaries/T013-v1/。是否已推送及最终提交见本轮交接和远端分支，是否合并以PR为准。
