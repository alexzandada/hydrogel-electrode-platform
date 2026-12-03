# 项目当前状态

## T034 / 每通道保护、设置记忆与逐步中文报错（2026-12-03）

本轮用户明确要求“把软硬件一起上传吧github吧”，授权将本次Mac工作台、主控固件源码/镜像及必要测试和说明提交、推送到`task/T034-mac-channel-protection`并建立审阅PR；未授权合并main。原始实验数据、导出ZIP、本机环境和旧工程不纳入上传，PCB/机械设计没有本次改动。上传结果以本节后续回读记录为准。

已上传[草稿PR #23](https://github.com/alexzandada/hydrogel-electrode-platform/pull/23)，源码提交`284655f534936dd8be265a3354519cd71619b416`。GitHub读回确认该提交全树773个文件的blob SHA/权限均与本地一致，其中Mac软件及配套固件60个文件。68项Python、原生保护/保存/CRC检查及包清单通过；实板烧录仍待接USB，PR未合并main。证据见[上传核验](docs/handoffs/20261203-T034-upload-verification.json)。

追加完成：采样明细自动包含五路mA；每步关断自动校零并检查零点完整性，单次下载与批量导出兼容旧记录，保留原样下载。68项Python及新增4项浏览器下载检查通过。今天48组245069帧已另导出mA副本，原有458个文件保持哈希不变。详见[采样明细追加交接](docs/handoffs/20261203-T034-sample-current-csv.md)。本次不改固件镜像，T034烧录待用户接USB的状态不变。

用户要求每一步报错简短可读，保护首次默认500mA且逐通道判断，采样速度与电流应用后成为下次默认。分支`task/T034-mac-channel-protection`，基准`7f9078ce449ed233cbfc36971f3d97edeb790eea`。Mac源码、网页及预编译固件已更新并安装到本机日常目录；60项Python、原生保护/保存/CRC检查、12+13项浏览器回归及模拟设备设置验证通过，458个原始实验文件哈希不变。首次速率沿用本机最后设置1024μs，之后从Flash载入最后应用的两项设置。

用户已选择“稍后再接”主控，目前无USB设备，**新固件尚未烧录或完成实板掉电/保护验证**；旧版总电流固件连接时会提示升级并禁止开始。源码发布按本节上传授权执行，实板验证仍待续。实现及接续见[T034交接](docs/handoffs/20261203-T034-channel-protection-feedback.md)。

## T033 / 合并四项独立交付（2026-12-02）

用户在列明Windows EPX1、FXT1、仿水凝胶测试板和V2.7后明确要求“全部合并吧，然后告诉我github的结构”。任务分支`task/T033-mac-unify-project`，基准main `a1be7a6ace75eabc17e2ff11e4f72d985a251ac9`。按此授权整合四项历史、解决共享文档冲突并更新导航，测试及GitHub合并读回已完成；不改变Mac运行软件和已烧录固件。

- 本地整合与验证完成：Windows EPX1 35、FXT1 47、测试板64、V2.7交付65个文件均与来源分支Git blob/权限一致；Mac53文件和原V3的49文件保持不变。52+21+19项Python及原生测试、固件/交付SHA256与5份ZIP/工程CRC通过。已通过[PR #22](https://github.com/alexzandada/hydrogel-electrode-platform/pull/22)合入main，合并提交`49fe45b98034f3a4d2e9cb929e61ccf91944f3f6`；原PR #17/#18已自动标记MERGED。
- 共享文档采用当前main记录并补齐各任务；完整结构见[目录说明](docs/PROJECT_LAYOUT.md)，验证证据见[T033交接](docs/handoffs/20261202-T033-unify-project.md)。

## FXT1 电阻测试工作台（2026-12-01 / T029）

- [FXT1 完整软件包](software/fxt1/README.md)包含网页、Python、两套接线配置、Windows 工具、测试、当前固件和历史台架镜像。
- [T029 交接](docs/handoffs/20261201-T029-fxt1-fixture.md)说明验证范围和实板接续步骤。



## T021 工作台更新（2026-11-28）

- 新版桌面界面、个人配置、实验四独立前测与最终后测轮数和指定轮后读出，见 [工作台说明](software/epx1/README.md)。新版 EPX1 的 2–9 V 镜像和校验值随软件交付。
- [拿到样品后的四实验计划](software/epx1/拿到样品后_四实验完整计划.md) 记录台架验收、收样、对照、四实验执行和数据归档。交付范围和验证见 [2026-11-28 交接](docs/handoffs/20261128-T021-workbench-and-sample-plan.md)。

## T021 EPX1 四实验工作台（2026-11-17）

- [工作台源码与烧录说明](software/epx1/README.md) 已整理到 `task/T021-win-experiment-workbench`，包括网页、Python 服务、Windows 启动器、测试和 EPX1 主控固件。
- 实验记录页支持跨页全选、批量导出到自选目录，以及确认后永久删除所选实验目录。
- 网页、电脑端软件与主控程序已推送至任务分支，交付提交 c577ddea。远端核验和接续步骤见 [T021 交接](docs/handoffs/20261117-T021-win-experiment-workbench.md)。


## T032 / Mac 连接页设备设置（2026-12-02）

- 用户要求把可调电流保护和速率放在连接页，完成后上传GitHub，并创建桌面启动替身；明确选择1～1000mA，默认保留200mA。
- 分支 `task/T032-mac-device-settings`：网页、主机和固件配套更新，设置由MCU确认并执行；运行/暂停锁定，配方不能覆盖，记录保存生效值。
- 52项Python、12项浏览器及CRC/阈值取整检查通过；5次实板采样7677帧零完整性异常，低阈值过流关断、越界组合拒绝、复位默认值均验证。固件Flash读回通过，本机桌面替身已创建。见 [T032交接](docs/handoffs/20261202-T032-mac-device-settings.md)。
- 已上传 [PR #21](https://github.com/alexzandada/hydrogel-electrode-platform/pull/21)，源码提交 `a8af51ddf0ad15a2d766d90a527264a6ae90feb1`；GitHub API读回确认Mac目录全部53个文件的Git blob SHA一致。用户后续明确授权后，PR已合并main，合并提交`5b8682a9f39c9d56efc7a1234a1fc970711c43af`（GitHub读回MERGED）。
- 2026-12-02用户进一步明确要求“合并到主分支，并且告诉我当前github项目有什么”，据此授权将PR #21及本次必要状态/任务/决策/交接更新合入main；仅合并本PR，不自动合并其他实验分支。合并结果以下方交接及GitHub读回为准。

## T031 / Mac 合并后本地整理（2026-12-02）

PR #19 已按用户明确授权合入 main，合并提交 `4ca36296d1adf939b34abf1ea7aa2b6865a8ec87`。本机工作台、独立数据、Arduino 工具链和历史归档已分类；82 个数据/备份文件校验一致，旧未提交工程保留，旧副本及可重建缓存移入废纸篓。迁移发现链接默认数据目录不能重复打开，补齐路径解析及启动回归；43 项 Python 与 CRC 检查通过。见 [T031 交接](docs/handoffs/20261202-T031-mac-local-cleanup.md)。

## Mac 完整版软件与固件（2026-12-02 / T030）

- 已上传 [PR #19](https://github.com/alexzandada/hydrogel-electrode-platform/pull/19)，源码提交 `8fce9aa7b45076cf5e5968e0a1b983a7c23eb57e`；GitHub API 读回核对 `software/mac/` 全部 49 个文件的 Git blob SHA 一致。用户于 2026-12-02 进一步明确授权“合并进去”；本 PR 按此授权合入 main，最终以 GitHub 合并状态及提交读回为准。

- 用户明确要求先查 bug，再将完整固件/软件上传 GitHub，独立建立 Mac 软件目录。本任务在 `task/T030-mac-complete-workbench`，不覆盖 Windows 分支；用户本轮已明确授权合并 main。
- 入口：[Mac 四实验工作台](software/mac/README.md)，包含网页、Python 端、板端源码、可烧录镜像、独立启动和编译/烧录脚本。
- 修复独立启动依赖旧目录和批量导出漏电流 CSV、启动误开旧版本；Mac 选择目录改用原生窗口。保留 mA、电阻板名义 200 mA 保护、网页直接开始、三档采样率、上七下七端子排列。
- 42 项 Python、10 项网页回归、CRC 对照通过；固件重建与已烧录镜像一致。5 次实板采样切换完成 7685 帧，零完整性异常。详情及边界见 [审查报告](software/mac/AUDIT.md) 与 [T030 交接](docs/handoffs/20261202-T030-mac-complete-workbench.md)。
- 原始实验数据、缓存、环境和旧 T016 本地未提交内容保留本机，没有纳入本次上传。当前软件结果不代表水凝胶训练效果或独立电流标定。


## 硬件工程包更新（2026-11-18 / T023）

- 用户已确认“只替换工程，原引脚映射沿用”，随后明确要求“合并，看看有什么必要的一起上传合并了”。本轮包含工程包、校验说明、入口日期和必要交接文档，授权合并 PR #14。
- 现有 [SAMD21 三板方案](electronics/CURRENT.md)的原生工程更新为 11 月 18 日文件，另含测试板。比较旧归档和新工程，三块 PCB 的 577 个引脚网络全部一致，172 个器件的制造商型号、供应商料号和数值属性一致。
- 现有 24 份软件交接与映射文件逐字节沿用，PDF、旧网表和文本快照仍按 11 月 10 日记录接续。当前布局与测试板以更新后的原生工程为准。
- 归档 SHA256、器件/网络比较结果见 [核验记录](electronics/releases/2026-11-10-samd21-three-board-final/archive-validation.json)。本轮没有新增 DRC/ERC、实板性能或固件适配结论。
- 发布和合并见 [PR #14](https://github.com/alexzandada/hydrogel-electrode-platform/pull/14)，交接见 [T023](docs/handoffs/20261118-T023-win-hardware-project-update.md)。


## 当前硬件定稿（2026-11-10 / Asia/Hong_Kong）

- 用户本轮明确要求：“把当前的硬件方案放入github这个项目里面去，当作目前硬件项目的定稿”。本轮执行范围为当前嘉立创EDA三板设计及刚完成的软件交接的归档与发布；不修改EDA、机械模型或旧代码。
- 当前设计版本：**HW-FINAL-2026-11-10**，入口[ electronics/CURRENT.md](electronics/CURRENT.md)，完整归档[electronics/releases/2026-11-10-samd21-three-board-final/](electronics/releases/2026-11-10-samd21-three-board-final/README.md)。主控XIAO SAMD21 Plus；上14路/下5路；ADS131M08、MCP23017、ULN2803A、GAQW212G2EH。
- 当前硬件依据取代T017 STM32 R2/T013六板候选；旧候选不再保留远端分支或开放的电路PR，原PR/提交供追溯。不得按STM32/双MEGA旧脚表开发当前固件。
- 交付范围：可导入epro2、三板原理图/PCB文本快照、8页PDF（主板5页、上下板各1页、Buck复用块1页）、172项器件表、三板网表和完整软件交接。
- 已核验：工程ZIP CRC、PDF可解析、142/20/10器件计数、三板网表与软件指引一致、文件SHA256。无实板测试、固件编译、生产放行或新的DRC/ERC结论。
- 仓库发布：[PR #10](https://github.com/alexzandada/hydrogel-electrode-platform/pull/10)已按用户授权合入main，合并提交`6ae959f71042587995af986607af183a5e9fc582`。当前硬件定稿现已在主分支；关闭PR #9并删除T013/T017旧硬件远端分支，PR #5原已关闭。机械PR #8、T014/T016分支及旧提交记录保留。
- 下一步：按18节软件指引实现BSP/驱动与上位机，先正确Plus引脚和禁用激励，再逐路、ADC、调压与标定；补屏幕型号/图案坐标/实验阈值。机械T016/V4与原始数据备份待办仍按历史约定继续，不因本次归档自动完成。

## 以下为2026-10-26及更早历史快照

下方“硬件最新候选”“下一步”仅为当时记录；当前硬件以本页顶部和electronics/CURRENT.md为准。保留历史不表示继续批准旧额定目标/保护功能。


更新：2026-10-26（Asia/Shanghai）。本节是当前可信的远端仓库快照；下方保留 2026-10-25 的历史记录，不要将历史“下一步”误当最新计划。

## 当前项目状态（2026-10-26）

| 项目 | 已确认事实与入口 |
|---|---|
| 主分支 `main` | V3 原始机械基线与协作框架；T015 审批流程 PR #7 已合并，合并提交 `c5c9bdc`。**V4 与 T017 方案尚未合入 main** |
| 机械最新候选 | `task/T016-mac-v4-provisional-delivery`，PR #8 仍为草稿。保留完整 V4 的 Blender、STL、5 mm 电极相关机械资料、PCB 机械接口与独立 Release `t016-v4-provisional-20261026`，尚未通过制造/实物验收 |
| 机械归档 | T014 原 PR #6 已关闭；其 11 份独有资料和整个提交祖先链并入 T016（整合提交 `a5c1bb0`），归档入口 `mechanical/architecture/README.md`，不得用早期参数覆盖 V4 |
| 硬件最新候选 | `task/T017-win-reviewed-hardware-plan`，PR #9 仍为草稿。三板/STM32F407、公共正电压最高 15 V，上14路开关、下5路采样并在主控板经各路分流电阻后共地；候选正常总电流低于1 A、硬件跳闸标称1.5/1.8 A。**这些是尚待验证的设计目标，不是安全性能保证** |
| 硬件归档及数据 | T013 原 PR #5 已关闭；全部 T013 原提交和 39 个独有文件并入 T017（整合提交 `1be1c5c`），旧六板 ±12 V 仅作历史，数据摘要/原始流程/分析工具保留。原始约 6.56 GiB 不在 GitHub |
| 软件 | `software/legacy/physical-neural-network/` 仅为前人参考代码，未适配新平台；没有已验证的 STM32 固件、闭环测控或当前水凝胶实验结果 |
| Mac / Windows | Mac、Windows 曾完成 Git 连接和来源文件校验，但**本次远端更新不等于本地设备已同步**；切换电脑前先核对本地脏文件、fetch、远端分支及提交 |
| 协作安全 | T015 规定先审阅方案，分别批准修改、提交、推送、PR 和合并；服务器 `main` 分支保护尚未配置，文档规则不等于强制保护 |
| 旧分支清理 | T008/T009/T010/T012/T015 及已整合 T013/T014 的远端引用仍需按工具权限单独确认删除；不需要重写历史或删除仓库文件 |

## 实施边界与下一步（最新）

1. **机械（T016）**：检查 V4 5×5×5 mm 金属/石墨电极、载板槽深和共面；核对 19 路弹簧顶针、PCB 背面避空、导向/三点限位、装配干涉和材料/胶/电解质相容性。实际制造前先试配片、做首件公差及实物校准，不能仅信名义 CAD 数值。
2. **硬件（T017）**：明确公共激励与 14 路上开关、5 路回路采样；冻结高低电流档量程电阻、切换互锁、过流分档、接线误差和热预算，确定精度/噪声验收指标，再开展原理图/ERC、PCB/DRC、低压限流单通道原型和固件。
3. **数据备份**：为 Windows `data/local/physical-neural-network/` 中 466 项本地数据建立独立备份，并核对来源清单 SHA256；T013 的轻量摘要不能替代原件。原始数据未被删除、移动或上传。
4. **同步与评审**：按最新主分支与目标任务分支分别 fetch、验证；审阅 T016 和 T017 的可制造性与需求冲突后再决定是否合并 main。谨慎处理它们与主分支共享的 README/状态文件，不使用强制推送。
5. **其他**：在用户选择的 ChatGPT Project 中更新实际项目指令与上下文快照；完善仓库分支保护，降低多人/多设备误操作风险。

## 历史快照（以下为 2026-10-25 的旧状态，保留供追溯）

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

## 历史计划（2026-10-25，当时的下一步；已由上方最新计划取代）

1. Windows工作区干净时切到main并执行`git pull --ff-only origin main`，运行两种校验；命令和接续提示见 docs/SYNC_STATUS.md。
2. T004：在已选ChatGPT Project粘贴项目指令、上传本轮上下文快照，记录快照提交。Project尚未操作，附件不会自动跟随Git更新。
3. T011：从Windows另行传输所需实验数据到Mac并建立独立备份；按当前603项Windows清单中466项本地数据的SHA256核验。数据目前仍仅在Windows。
4. T005：复核V3候选基线、真实器件参数与原《实验流程.docx》；T006随后整理电气需求，T007落实实物验收。

## 历史缺口记录（2026-10-25，最新情况见上方）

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

## T020：四脚杯机械 V2.4（2026-11-15）

[试装交付](outputs/T020/four-post-v2-4/README_先读.md)按 M6 带橡胶脚杯及两块错孔 M3 直通孔 PCB 制作，名义 1 mm 间隙，电极凸高按 2 mm 建模。设计与独立网格检查已经完成，尚未验证实物共面、脚杯有效牙长或湿样接触。与 5 mm 电极 T016 V4 为两套方案；不更新当前硬件或既有机械原件。发布范围及复核见 [T020 交接](docs/handoffs/20261115-T020-four-post-v24.md)。

## T022：V2.6 加深导向孔（2026-11-18）

[首件试装交付](outputs/T022/four-post-v2-6/README_先读.md)将 P04 导向孔沿柱轴加深至 5.20 mm，并同步加高 P01 导柱。中央 1.60 mm 托面、原 PCB 孔位和五金不变。换样开口 9 mm，垂直抬 7.0 mm 后再向前取出；已通过 124 个离散位姿的几何核对，实物试装和湿膜接触待验证。见 [交接](docs/handoffs/20261118-T022-v26-deeper-guide-holes.md)。

## T025：统一机械导航（2026-11-18）

以 V2.6 为[现行机械入口](mechanical/README.md)，展示四张新版图，集中连接 7 张 PNG、3 张 SVG 和全部交付。V2.4 保留原目录、模型、STL、下载及校验值，通过[历史索引](mechanical/archive/README.md)访问。已下架的 5 mm V4 从当前导航撤下，历史 PR 可追溯。Windows PR #14 更新的 SAMD21 工程保持原位。本任务不改变尺寸、材料、装配或实物验证边界。

## T026：项目分区规范（2026-11-18）

机械、硬件和软件从独立目录进入，明确当前源码、历史记录和验证状态；另附[目录规范](docs/PROJECT_LAYOUT.md)。保留已发布模型和原 V3 基线路径，EPX1 仍在独立分支，当前 SAMD21 EDA 及映射保持原样。

- 2026-12-02 后续授权：用户要求“合并进去，并且我的本地文件夹版本有点混乱和多，整理一下不要的删掉”。PR #19 纳入合并；本机以当前 Mac 软件、独立实验数据和分类历史归档整理，重复副本与可重建缓存移入废纸篓，保留独有内容和未提交工程。具体本机路径与逐项迁移/清理证据记录在本机整理报告，不上传个人路径或原始实验数据。

## T027：仿水凝胶测试板子（2026-11-22）

[配套测试板归档](electronics/releases/2026-11-22-hydrogel-simulator-test-board/README.md)包含 75×25 mm 双层 PCB、39 只 0603 并联电阻、清晰原理图和扩大接触区工程。已上传 `task/T027-mac-hydrogel-test-board` 并逐项读回，见 [PR #17](https://github.com/alexzandada/hydrogel-electrode-platform/pull/17)；本次T033整合后已合入main（PR #17/#22均MERGED）。原生 DRC 0 违规，独立几何审计保留 17 项 WARN，实物与生产数据验证待完成。

## T028：V2.7 两种托片共用旧电极板（2026-11-25，最小改动版归档）

用户最新要求仅75×25与75×50两种，尽量复用旧件和旧电极板。独立本地分支`task/T028-mac-v27-modular-trays`基于main `aef66dd148b0b22a782912632c43af58c02df400`，交付见[V2.7最小改动版](outputs/T028/four-post-v2-7-modular/README_先读.md)。本版保留旧阵列和上板76×46孔距，区别于云端方案B；75×50电极集中中间。

P01/P02/P03/P05/P06及75×25 P04共6种STL与V2.6字节一致；新增宽P04，另有条件使用的0.4垫片。8种STL、48个静态工况、四组连续Minkowski换样扫掠通过；2.0板与1.6+0.4垫片场景分开核验。PDF和图片完成视觉检查。源代码重建记录见checks/rebuild_check.json，打包清单见SHA256SUMS.txt。

用户已确认本方案先保留，作为最小改动版提交上传并建立审阅PR；交付提交63b4794已上传，547个仓库Git blob及权限逐项匹配，70个变更路径已核实；[PR #18](https://github.com/alexzandada/hydrogel-electrode-platform/pull/18)已随T033整合合入main。螺孔保持上76×46、下84×58，后续仍有改孔优化空间，并未最终冻结；当前机械入口仍为V2.6。旧上P06对宽样品仅0.30名义高度余量、托面低0.40、刚度/湿态接触需首件验证。不得据CAD通过宣称制造或电气放行。交接见[上传记录](docs/handoffs/20261125-T028-v27-legacy-compatible.md)。
