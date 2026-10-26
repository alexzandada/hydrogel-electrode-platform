# 项目当前状态

更新：2026-10-25（Asia/Shanghai）。维护者：当前任务执行者；开始下一任务前核对 Git 分支、提交和最新交接。

## 当前事实

- 已接入本机现有 hydrogel_pogo_v3 工程；没有迁移或覆盖其文件。历史 V1/V2 及另一套 STEP 夹具已按来源复制到 mechanical/archive/，原目录保留，见 docs/ASSET_INDEX.md。
- 机械候选基线：V3 双导向柱、中央M6、三点等高限位、上下独立PCB与背面顶针；依据是原 README_先读.md 的“最新确认方案”，本次未重新审定工程设计。
- 现有文件覆盖：可编辑 Blender 总装、20种STL、生成脚本、参数、通道、BOM、PDF和CAD检查报告；本次只校验文件保留与协作流程，没有重跑CAD或审阅PDF布局。
- 上14/下5独立通道；样品75×25mm、厚1–10mm等为原资料设计输入，具体约束见原说明与参数。实际电极厚度、材料、器件和实物公差仍须核对。
- V3 PCB目前只有机械DXF/SVG、孔位、禁布区和逻辑通道；尚无经确认的 V3 驱动/切换/采集电路或固件。Windows 已补前人参考代码、记录和条件表，尚未适配V3。LM317为用户个人学习资料，已按T012从当前仓库移除。
- 用户明确说明：导入代码是前人的参考代码，原项目与当前项目不完全相同；不作为本项目已实现/已验证软件的证据。来源备注见 software/legacy/physical-neural-network/README.md。
- T009 已分类复制 Windows 旧实验资料并逐文件核对；代码/文档纳入仓库；T009曾导入的22份LM317来源文件已于T012移出，数 GB 数据保留 data/local/ 且不随 Git 同步。详见 docs/imports/T009-WINDOWS_IMPORT.md。
- 已建立根目录协作文件、分区入口、交接模板、跨平台脚本和Git规则。脚本验证证据见 docs/WORKFLOW_VALIDATION.md。

## 连接与设备

| 项目 | 状态 |
|---|---|
| GitHub连接 | 已读取 alexzandada 账户及可访问仓库；连接器登录与本机Git登录是两回事 |
| 现有可访问仓库 | ielts-vocab-trainer / GPT_Robot；后者README为RoboDojo工程，未接入或改写 |
| 本项目远端 | 用户已选择新建私有 alexzandada/hydrogel-electrode-platform；已创建且核实private；完整工程已由连接器发布并逐文件核对，本机已对齐同一Git提交 |
| Mac | T008已完成：GitHub CLI登录alexzandada、钥匙串保存凭据、隐私署名及真实fetch/push通过；T010接收Windows提交9d5900a并核对159份来源文件 |
| Windows | 已克隆到 G:/codex_project/hydrogel-electrode-platform；Git 2.44.0、Python 3.10.11、远端读取/fetch及49文件verify通过；T009提交9d5900a已由Mac接收并核验，首次Mac→Windows→Mac交接完成；Windows尚需按docs/SYNC_STATUS.md拉取本轮汇总main，不能视为已远程操作Windows |
| ChatGPT Project | 未创建或修改；发现已有“物理神经网络”，可手动选择复用 |

## 下一步（按顺序）

1. Windows工作区干净时切到main并执行`git pull --ff-only origin main`，运行两种校验；命令和接续提示见 docs/SYNC_STATUS.md。
2. T004：在已选ChatGPT Project粘贴项目指令、上传本轮上下文快照，记录快照提交。Project尚未操作，附件不会自动跟随Git更新。
3. T011：从Windows另行传输所需实验数据到Mac并建立独立备份；按当前603项Windows清单中466项本地数据的SHA256核验。数据目前仍仅在Windows。
4. T005：复核V3候选基线、真实器件参数与原《实验流程.docx》；T006随后整理电气需求，T007落实实物验收。

## 尚缺的信息或操作

Windows拉取本轮汇总提交；约6.56 GiB数据传输及独立备份；ChatGPT项目最终选择及设置；原《实验流程.docx》；样品/电极材料及实测厚度、连接器型号、激励/采集/保护/校准指标。旧实验记录已归档，不能替代当前项目实测或批准规格。

## T012 范围更正（2026-10-25）

用户说明LM317仅为个人学习用途，不属于水凝胶项目。当前工程已移除整个LM317目录（23份受版本管理文件，其中22份来源文件及1份Git属性文件），本机独立副本逐项哈希一致。当前来源校验为263份（Windows137＋Mac126），466项实验数据仍不随Git同步。T009/T010的原计数仅代表当时的导入与验证；Git历史保留。

## 更新约定

任务结果写入 TASKS.md，工程选择写入 DECISIONS.md，接续入口写入 docs/handoffs/。本文件只保留最新事实；长历史随Git和交接保留。标记“完成”须附文件、提交或验证证据；推送失败记“仅本地”。

## 发布验证证据

私有仓库：https://github.com/alexzandada/hydrogel-electrode-platform 。完整V3及协作基线提交 ebf570bb6a8269ebfc2d27e8478f089d1cb49733，远端树 bf8306a85fb018a0f4eb3b046fc3f2e7dbc67100 的72个文件逐个匹配本地Git内容哈希与权限。49个原始文件SHA256未变。初始化收尾提交增加交接并修正CSV换行保留规则，最终提交以实际main HEAD及最新交接为准。

本轮为空仓库首次导入，直接建立main基线；后续工程任务按独立分支＋PR执行。服务器分支保护未设置；本机pull.ff=only已配置。连接器发布成功不意味着命令行Git已登录。

## T010 两端资料汇总（2026-10-25）

已审阅并纳入Mac登录分支5b0b02a与Windows资料分支9d5900a，手工合并两份状态/任务记录，保留双方提交历史。159份Windows来源文件哈希一致；Mac新增历史机械来源文件126份，约32.27 MB，逐项清单见docs/imports/T010-mac-history-manifest.json。V3原49份文件未改；没有执行参考程序或重跑CAD。验证与同步边界见docs/SYNC_STATUS.md及T010交接；最终云端提交以实际main HEAD为准。

## T016 V4独立完整交付 / 2026-10-26 / 暂用方案

用户已明确授权“把最新整理的上传到github，作为暂用方案”。独立发布分支task/T016-mac-v4-provisional-delivery从origin/main 087c18e建立，只包含最新整理文件夹和本任务入口/交接，不顺带合并开放T013/T014/T015。原本地T016未提交版本保留在原工作区。

交付：outputs/T016/水凝胶平台_最新完整交付_V4_20261026/，先读与总清单在其最外层。分为完整模型、打印、采购/定制、PCB机械接口、装配示意、参数验证、完整源工程七区。主打印10种12件＋试配片1件；另9档限位只按需选一档，每档3件；采购B01–B16，数量及待定状态均标明。

本轮整理不改制造几何，主模型和20种STL与已验证V4字节一致，完整可重建工程102项原校验内容一致。整理检查169项、主链接和文件索引通过。继承V4的214项背面专项/2228点射线、6336配对、456可达性和131交付检查；2mm焊点上限及PCB挠度仍需实测，未实物/电气验收。源工程内历史“未上传”按生成当时解释。

发布以该分支草稿PR及预发布为准；未合并main。交接：docs/handoffs/20261026-T016-v4-provisional-publish.md。
