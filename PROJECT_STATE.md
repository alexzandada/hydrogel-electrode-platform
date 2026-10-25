# 项目当前状态

更新：2026-10-25（Asia/Hong_Kong）。维护者：当前任务执行者；开始下一任务前核对 Git 分支、提交和最新交接。

## 当前事实

- 已接入本机现有 hydrogel_pogo_v3 工程；没有迁移或覆盖其文件。历史 V1/V2 仍在原位置，见 docs/ASSET_INDEX.md。
- 机械候选基线：V3 双导向柱、中央M6、三点等高限位、上下独立PCB与背面顶针；依据是原 README_先读.md 的“最新确认方案”，本次未重新审定工程设计。
- 现有文件覆盖：可编辑 Blender 总装、20种STL、生成脚本、参数、通道、BOM、PDF和CAD检查报告；本次只校验文件保留与协作流程，没有重跑CAD或审阅PDF布局。
- 上14/下5独立通道；样品75×25mm、厚1–10mm等为原资料设计输入，具体约束见原说明与参数。实际电极厚度、材料、器件和实物公差仍须核对。
- V3 PCB目前只有机械DXF/SVG、孔位、禁布区和逻辑通道；尚无经确认的 V3 驱动/切换/采集电路或固件。Windows 已补旧实验代码、记录、条件表和独立 LM317 参考工程；不代表它们已经适配 V3。
- 用户明确说明：导入代码是前人的参考代码，原项目与当前项目不完全相同；不作为本项目已实现/已验证软件的证据。来源备注见 software/legacy/physical-neural-network/README.md。
- T009 已分类复制 Windows 旧实验资料并逐文件核对；代码/文档/参考板纳入任务分支，数 GB 数据保留 data/local/ 且不随 Git 同步。详见 docs/imports/T009-WINDOWS_IMPORT.md。
- 已建立根目录协作文件、分区入口、交接模板、跨平台脚本和Git规则。脚本验证证据见 docs/WORKFLOW_VALIDATION.md。

## 连接与设备

| 项目 | 状态 |
|---|---|
| GitHub连接 | 已读取 alexzandada 账户及可访问仓库；连接器登录与本机Git登录是两回事 |
| 现有可访问仓库 | ielts-vocab-trainer / GPT_Robot；后者README为RoboDojo工程，未接入或改写 |
| 本项目远端 | 用户已选择新建私有 alexzandada/hydrogel-electrode-platform；已创建且核实private；完整工程已由连接器发布并逐文件核对，本机已对齐同一Git提交 |
| Mac | 当前V3目录已建立Git仓库并对齐远端；Git与Python可用；本机Git登录和个人署名仍待配置（T008） |
| Windows | 已克隆到 G:/codex_project/hydrogel-electrode-platform；Git 2.44.0、Python 3.10.11、远端读取/fetch及49文件verify通过；当前 T009 任务分支。Mac接收本次提交的往返验证仍待完成 |
| ChatGPT Project | 未创建或修改；发现已有“物理神经网络”，可手动选择复用 |

## 下一步（按顺序）

1. T008：Mac完成本机Git登录及个人署名，验证日常fetch/push；本轮首次发布已通过连接器完成。
2. T003：Windows已克隆且verify通过；Mac接续 task/T009-win-import-legacy-experiments 并核对提交/verify，记录接收交接后补齐实际往返。T009导入按PR审阅后合入main。
3. T004：在已选ChatGPT Project粘贴项目指令，并上传当前上下文快照；记录对应提交。
4. T005：用户复核V3基线、真实电极/顶针/连接器参数及缺少的原始实验流程资料。
5. T006：整理电气实验输入后再设计电路，T007落实机械首件验收。

## 尚缺的信息或操作

Mac本机Git登录和署名及T003往返；Windows大数据的外部备份与Mac传输；ChatGPT项目最终选择；完整原始实验流程文件（旧记录已补，原《实验流程.docx》仍缺）；样品/电极材料与实测厚度；连接器型号；激励、采集、保护与校准指标。未经用户确认不从参考工程推断电气额定值。

## 更新约定

任务结果写入 TASKS.md，工程选择写入 DECISIONS.md，接续入口写入 docs/handoffs/。本文件只保留最新事实；长历史随Git和交接保留。标记“完成”须附文件、提交或验证证据；推送失败记“仅本地”。

## 发布验证证据

私有仓库：https://github.com/alexzandada/hydrogel-electrode-platform 。完整V3及协作基线提交 ebf570bb6a8269ebfc2d27e8478f089d1cb49733，远端树 bf8306a85fb018a0f4eb3b046fc3f2e7dbc67100 的72个文件逐个匹配本地Git内容哈希与权限。49个原始文件SHA256未变。初始化收尾提交增加交接并修正CSV换行保留规则，最终提交以实际main HEAD及最新交接为准。

本轮为空仓库首次导入，直接建立main基线；后续工程任务按独立分支＋PR执行。服务器分支保护未设置；本机pull.ff=only已配置。连接器发布成功不意味着命令行Git已登录。
