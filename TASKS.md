# 任务清单

## T036 / 合入 T016、T017 历史资料

- 用户确认删除重复的 T014 任务分支，并将 T016 V4 和 T017 STM32 两条备份分支直接合入 main。
- 两个方案的原始交付、来源提交与历史关系已归档。旧硬件、机械、实验数据入口见[过去方案备份](过去方案备份/README.md)。

## T035 / 过去方案备份与开放式石墨棒机械入口

- 范围：完整归档重构前的云端主分支、保留其他分支的代码出处与原 Release 附件；将项目入口切换为 [V3.3 原型](mechanical/open-top-graphite/README.md)。
- 基准 \`7f9078ce449ed233cbfc36971f3d97edeb790eea\`；任务分支 \`task/T035-win-open-top-restructure\`。用户确认提交、推送、创建 PR 及合入 main。
- 验收：[归档](过去方案备份/README.md)的 764 个 Git 文件和模式等同于基准树，七个 Release 附件符合原 SHA-256，活跃入口可访问。
- 后续原型工作：选实物母座、PETG 与胶层适配、定位导向、转接板针序及开路/通电观察，见 [T035 交接](docs/handoffs/20261211-T035-open-top-restructure.md)。

状态仅用：待办 / 进行中 / 待用户 / 阻塞 / 完成。任务首次执行时填实际分支和设备；完成后补证据，不以聊天口头完成代替文件。

| ID | 状态 | 执行者/设备 | 任务与完成条件 | 分支/证据 |
|---|---|---|---|---|
| T001 | 完成 | Codex / Mac | 接入现有V3，五个根文件、目录入口、双机说明及交接脚本可用；原文件哈希不变；隔离测试通过 | 当前初始化；docs/WORKFLOW_VALIDATION.md |
| T002 | 完成 | Codex / GitHub连接器 | 创建私有hydrogel-electrode-platform，完整初始基线上传并读回确认，记录SHA与可见性 | 基线ebf570b；远端72文件逐项哈希/权限核对，private已核实 |
| T003 | 完成 | Codex / Mac → Windows → Mac | Windows接收Mac基准66b83ed后推回T009；Mac接收9d5900a、核对159项及49个V3原件，并提交T010接收交接 | docs/SYNC_STATUS.md；不表示Windows已拉取T010最终main |
| T004 | 待用户 | 用户 / ChatGPT | 选择项目，粘贴项目指令，上传context快照并让ChatGPT复述当前版本与待办 | docs/CHATGPT_PROJECT_SETUP.md |
| T005 | 待用户 | 用户 + Codex | 确认V3是否继续作基线；补原实验流程与真实器件/材料参数，决策记录获确认 | task/T005-mac-baseline-review（拟用） |
| T006 | 待办 | Codex / 设备待定 | 先形成电气需求表：激励/采集/限流/保护/连接器/校准/安全边界；用户确认后再建电路 | 依赖T005 |
| T007 | 待办 | 用户 / 实物 | 依首件验收.md完成试配、平面/间隙、密封、粘接、材料相容性等验收并记录测量 | 不把CAD报告当实物结果 |
| T008 | 完成 | 用户授权 + Codex / Mac | GitHub CLI登录、钥匙串凭据、隐私署名、私有仓库fetch与任务分支push均通过 | task/T008-mac-git-login；5b0b02a；T008交接 |
| T009 | 完成 | Codex / Windows | 导入旧实验文档/代码/LM317参考工程，数据本地归档，逐文件SHA256一致，更新入口与交接；来源与范围已在Mac复核，随T010汇总纳入main | task/T009-win-import-legacy-experiments；docs/imports/T009-WINDOWS_IMPORT.md；docs/imports/T009-windows-import-manifest.json |
| T010 | 完成 | Codex / Mac | 汇总T008/T009有效信息；归档Mac三套历史机械方案；来源与V3原件校验；通过PR同步main及本机 | task/T010-mac-reconcile-cloud-history；docs/SYNC_STATUS.md；T010交接 |
| T012 | 完成 | Codex / Mac | 按用户说明将个人LM317资料移出当前项目；本机独立保留，修正范围与校验清单，PR同步云端main | task/T012-mac-remove-personal-lm317；D010及T012交接 |
| T011 | 待办 | 用户 + Codex / Windows → Mac | 选定传输与独立备份位置，复制所需实验数据，按清单核验大小/SHA256并登记覆盖范围 | 466项约6.56 GiB尚在Windows；不通过普通Git推送 |

## T009 范围与完成条件

- 输入：用户本轮要求、Mac现有main基准66b83ed、Windows“物理神经网络”原文件夹。
- 可修改：协作状态/入口文档、新增docs/legacy、docs/imports、software/legacy、electronics/reference及data/local。原V3源文件和参数不修改。
- 完成条件：所有非环境/缓存源文件均有归宿，逐文件校验；数据不进入Git；任务分支提交与远端核对，提供PR及交接。
- 二进制编辑设备：本轮只复制历史文档和EDA源，无模型/EDA编辑权占用。
- T012更正：LM317为用户个人学习资料，已从当前工程移除，T009导入描述保留为历史。
- 本任务原交接中的Mac接收与审阅由T010补齐；仍缺数据传输、独立备份、T005/T006工程确认。

## 新任务卡（复制后填写）

- ID / 标题：T013 / …（开工前核对远端任务占用）
- 状态、执行者、设备：…
- 目标与完成条件：…
- 输入（文件/提交/用户确认）：…
- 分支、可修改文件、二进制编辑设备：…
- 依赖和未决问题：…
- 产物路径和验证方法：…
- 完成证据（提交/报告/测量）：…
- 接续交接文件：…


## T018 / 当前SAMD21三板硬件定稿归档（2026-11-10）

- 状态：完成（硬件定稿归档已提交/上传，PR #10已按后续明确授权合入main）。
- 执行设备：Codex / Windows；仅只读导出EDA，未取得或占用二进制设计修改权。
- 用户授权：本轮明确要求将当前硬件方案放入本GitHub项目，作为当前硬件定稿。按此完成新目录、入口/状态文档、提交、任务分支上传及PR；不包含合并main、关闭旧PR、改硬件或机械。
- 分支：`task/T018-win-hardware-final-20261110`，基准main `bbb52bf05a616d5f778d41b897f18595f35be8eb`。
- 完成条件：导出当前三板原生工程/源码/PDF/网表，合并软件交接，校验SHA256与映射，发布到任务分支并创建可审阅PR，提供提交链接；不声称实板验证或生产放行。
- 文件范围：`electronics/releases/2026-11-10-samd21-three-board-final/**`、`electronics/CURRENT.md/json`、`electronics/README.md`、根README/PROJECT_STATE/TASKS/DECISIONS及本任务交接。
- 交接：[20261110-T018-win-hardware-final.md](docs/handoffs/20261110-T018-win-hardware-final.md)。

- 实际发布证据：归档提交485d772b3645e4f99ae4cc59f5c3a9c11a45b8c0；[PR #10](https://github.com/alexzandada/hydrogel-electrode-platform/pull/10)，已合入main，合并提交`6ae959f71042587995af986607af183a5e9fc582`。53项Git blob逐项一致，原有349个未涉及文件SHA保留。


## T019 / 合并当前硬件并淘汰旧硬件候选（2026-11-10）

- 状态：完成；执行设备：Codex / Windows。
- 授权：用户明确要求“将PR #10合并，并且删除之前没合并的硬件方案”。本轮覆盖PR #10合并、关闭旧硬件PR、删除对应旧硬件远端分支及同步状态记录；未改硬件或机械内容。
- 结果：PR #10已合并（`6ae959f71042587995af986607af183a5e9fc582`）；PR #9关闭；T013/T017两个旧硬件分支已删除，删除前逐项匹配最后提交，远端读回确认不存在。PR #5原已关闭，保留历史。
- 保护范围：T014/T016机械分支、PR #8、全部当前定稿源文件及历史提交保留；原始实验数据未动。
- 状态文档分支：`task/T019-win-retire-hardware-candidates`；基于PR #10合并提交，只有导航/状态/任务/决策/交接文字变化。
- 交接：[20261110-T019-win-hardware-merge-cleanup.md](docs/handoffs/20261110-T019-win-hardware-merge-cleanup.md)。

## T020：四脚杯机械 V2.4

- 设备：Codex / Mac；独立任务分支 `task/T020-mac-four-post-v24`。
- 交付：[V2.4](outputs/T020/four-post-v2-4/README_先读.md)，含 Blender、6 个 STL 文件、源脚本、参数、打印采购说明和 CAD 检查。
- 完成条件：核对远端分支提交、两个 ZIP 和 SHA256，并核对本 PR 合入 main 的提交，见 [交接](docs/handoffs/20261115-T020-four-post-v24.md)。实物首件试配另行完成。

## T022：V2.6 加深导向孔

- 文件：[V2.6 交付入口](outputs/T022/four-post-v2-6/README_先读.md)；独立任务分支 `task/T022-mac-gel-tray-v26`。
- 完成条件：GitHub 分支、发布资产（完整包、整套 STL、升级 STL）及 SHA256 均可回读。PR 合入后以 main 的机械入口为准；实物验证另行记录。
- 记录：[T022 交接](docs/handoffs/20261118-T022-v26-deeper-guide-holes.md)。

## T023 / 更新现有 SAMD21 工程包（2026-11-18）

- 状态为完成，记录随 PR #14 合入 main 生效。执行设备为 Codex / Windows，分支为 `task/t023-win-hardware-20261118`。
- 用户授权上传当前工程，随后明确要求在原三板方案内替换工程并沿用引脚映射，并确认“合并，看看有什么必要的一起上传合并了”。
- 工程包为用户提供的 `ProPrj_物理神经网络_2026-11-18.epro2`，使用原归档路径。补齐校验记录、工程更新日期、下载入口和交接说明。
- 验证覆盖原工程 CRC/SHA256、577 个 PCB 引脚网络、172 个器件型号/数值属性，以及远端 Git blob。全部比对一致，24 份软件交接与映射文件沿用。
- [PR #14](https://github.com/alexzandada/hydrogel-electrode-platform/pull/14)与 [T023 交接](docs/handoffs/20261118-T023-win-hardware-project-update.md)给出发布依据。DRC/ERC、实板和制造验证按独立记录判断。

## T025：机械目录与配图统一到 V2.6

- 状态：已核验本地文档，用户已明确授权提交、推送、创建 PR 和合并。任务分支 task/T025-mac-organize-mechanical。
- 完成条件：首页与机械入口只推荐 V2.6；机械页显示新版总装、爆炸、托片和换样图；V2.4 从历史索引仍能访问；V4 不出现在当前导航。
- 验证：相对链接、两版交付清单、8 份 Markdown 的变更范围；已发布模型、STL、图片、压缩包与当前硬件保持不变。见 [T025 交接](docs/handoffs/20261118-T025-organize-mechanical.md)。

## T026：将项目组织为机械、硬件、软件三个分区

- 状态：本地文档核验通过，用户已确认提交、推送、建 PR 和合并。任务分支 task/T026-mac-organize-project-layout。
- 完成条件：根首页直达三分区；硬件资料按 .epro2 当前源和历史导出分开；软件页区分 EPX1 分支及参考代码；目录规范标明新文件归属；所有交付路径和字节不变。
- 验证与接续：[T026 交接](docs/handoffs/20261118-T026-organize-project-layout.md)。

## T030 / Mac 完整版 EPX1 四实验软件与固件（2026-12-02）

- 状态：完成上传与远端校验；用户已授权将 PR #19 合入 main。
- 已上传 [PR #19](https://github.com/alexzandada/hydrogel-electrode-platform/pull/19)，源码提交 `8fce9aa7b45076cf5e5968e0a1b983a7c23eb57e`；GitHub API 读回核对 `software/mac/` 全部 49 个文件的 Git blob SHA 一致。用户于 2026-12-02 进一步明确授权“合并进去”；本 PR 按此授权合入 main，最终以 GitHub 合并状态及提交读回为准。

- 执行设备：Codex / Mac；分支 `task/T030-mac-complete-workbench`，基准 main `96eb6a1`。
- 用户此前授权先审查修复，再上传完整软件/固件到独立 Mac 文件夹；本轮进一步授权合并。文件范围 `software/mac/**` 和必要根索引、状态、任务、决策与交接；按本轮新增授权合并 main。
- 本地实现与验证完成：独立启动环境、补齐批量 mA 导出、原生目录选择；42 项 Python、10 项浏览器、CRC、固件重建一致、5 次实板采样切换及 CSV 导出检查通过。
- 完成条件：完整目录可独立启动，源码与发布镜像一致，验证证据齐全；GitHub 分支上传后读回提交与全部文件。见 [交接](docs/handoffs/20261202-T030-mac-complete-workbench.md) 和 [Mac 目录](software/mac/README.md)。

- 2026-12-02 后续授权：用户要求“合并进去，并且我的本地文件夹版本有点混乱和多，整理一下不要的删掉”。PR #19 纳入合并；本机以当前 Mac 软件、独立实验数据和分类历史归档整理，重复副本与可重建缓存移入废纸篓，保留独有内容和未提交工程。具体本机路径与逐项迁移/清理证据记录在本机整理报告，不上传个人路径或原始实验数据。

## T031 / Mac 本地整理与链接数据重复启动（2026-12-02）

- 用户明确授权合并并清理本机。PR #19 已合并；本地目录分类、唯一入口、数据逐文件校验和旧工作区保护已完成。
- 分支 `task/T031-mac-linked-data-startup` 基于 main `4ca3629`；完成条件为链接数据目录下正确复用当前工作台、回归通过、修复同步 main，且本机可连接/读取原记录/编译。43 项 Python 与 CRC 检查通过，固件镜像重建一致。
- 文件范围：一行服务路径修复、启动回归、Mac 审查与校验清单、项目状态/决策/交接。无固件修改、烧录、原始数据上传或旧 Git 分支删除。见 [T031 交接](docs/handoffs/20261202-T031-mac-local-cleanup.md)。

## T032 / Mac 连接页电流保护和速率设置（2026-12-02）

- 用户明确授权修改后上传GitHub，并创建桌面替身；另明确电流范围1～1000mA。分支 `task/T032-mac-device-settings`，基准main `d27dfa0`。
- 完成条件：设置由板端确认和执行、空闲应用、运行/暂停锁定、参数记录、配方不覆盖；配套固件/软件上传并回读；本机入口和桌面替身可用。
- 实现与验证完成：52项Python、12项浏览器、CRC、1～1000阈值取整、实板设置回读、5次采样、低阈值过流关断、非法组合和复位默认值。上传保留任务分支，不自动合并main；见 [T032交接](docs/handoffs/20261202-T032-mac-device-settings.md)。
- 已完成上传及读回：[PR #21](https://github.com/alexzandada/hydrogel-electrode-platform/pull/21)，源码 `a8af51ddf0ad15a2d766d90a527264a6ae90feb1`，53个Mac文件与GitHub一致。本机当前软件52项SHA256校验通过，桌面入口可复用服务；main合并未执行。
- 后续明确授权：用户要求“合并到主分支”，本轮执行PR #21合并并读回验证，随后报告仓库main内容及独立分支；完成条件是GitHub显示MERGED、主分支包含已验证Mac目录，保留其余分支和本机未提交工程。

- T032合并完成：PR #21经GitHub读回为MERGED，合并提交`5b8682a9f39c9d56efc7a1234a1fc970711c43af`；当前任务工作区已快进到合并基线。软件/固件内容不变，另补必要记录；其余功能分支未合并。

## T021：四实验网页、电脑端软件与 EPX1 固件

- 2026-11-28 更新交付包含新版网页与 Python 后端、EPX1 源码和预编译镜像、[四实验计划](software/epx1/拿到样品后_四实验完整计划.md)。详见 [本轮交接](docs/handoffs/20261128-T021-workbench-and-sample-plan.md)。

- 状态：完成。交付提交 c577ddea 已推送并读回核验。执行设备：Windows；目标分支 `task/T021-win-experiment-workbench`。
- 内容：[网页、Python 服务、本地启动器及主控程序](software/epx1/README.md)。
- 完成条件：验证跨页选择、批量 CSV 导出、整目录删除及固件校验，核对 GitHub 分支和提交。见 [T021 交接](docs/handoffs/20261117-T021-win-experiment-workbench.md)。

## T033 / 四项独立交付合入main（2026-12-02）

- 授权：用户明确要求“全部合并”，范围为刚列明的T021 Windows EPX1、T027测试板、T028 V2.7、T029 FXT1及必要导航/状态/交接；允许提交、推送、PR和合并main。
- 分支：`task/T033-mac-unify-project`；完成条件：四项提交均为main祖先、各交付字节保持、现有Mac53文件不变、适用测试和校验通过、GitHub读回并报告结构。
- 不包含其他旧候选分支自动合并，不删除分支、不烧录、不覆盖本机环境或原始数据。

## T029：交付 FXT1 电阻测试板工作台

- 任务分支 `task/T029-win-fxt1-fixture`，目录为 [software/fxt1/](software/fxt1/README.md)。
- 完成条件为独立软件包包含网页、Python、接线、烧录镜像和对应源码，通过模拟与固件构建校验，核对远端树。见 [T029 交接](docs/handoffs/20261201-T029-fxt1-fixture.md)。

## T027：仿水凝胶测试板子归档（2026-11-22）

- 状态：完成（上传已读回，PR 未合并）；执行：Codex / Mac；任务分支 `task/T027-mac-hydrogel-test-board`。
- 完成条件：最新版原生工程、导出、清单、设计源和检查记录上传到硬件归档，完整 ZIP 与文件校验通过，远端 Git blob 逐项读回。
- 授权：用户明确要求“把这一份工程完整上传到github硬件方案里面去，命名为仿水凝胶测试板子”；按此范围提交、推送任务分支并建 PR，合并 main 另行授权。
- 证据：[T027 交接](docs/handoffs/20261122-T027-hydrogel-test-board.md)。实物与制造验收不属于本次上传完成条件。

## T028 / V2.7 双尺寸兼容旧电极板

- 状态：完成（已上传任务分支并逐文件读回，PR #18开放，未合并main）。设备：Codex / Mac。
- 输入：main aef66dd及云端75×50建议；用户随后限定“只要75×25和75×50，尽量复用，适配以前电极板子”。
- 分支：task/T028-mac-v27-modular-trays；文件范围：outputs/T028/four-post-v2-7-modular、PROJECT_STATE/TASKS/DECISIONS与本任务交接。
- 完成条件：完整可编辑模型、两种P04、8种逐件STL、尺寸图/DXF、参数源代码、BOM、PDF、48工况及4组连续扫掠、重建与ZIP校验。本地证据随交付保存。
- 既有V2.6、现有EDA和固件不改。75×50沿用旧中部阵列，放弃方案B及改上板孔的路线；实物接触/刚度/材料验收另行完成。

- 上传证据：交付提交63b4794；[PR #18](https://github.com/alexzandada/hydrogel-electrode-platform/pull/18)开放；547个Git blob/权限逐项一致，见[T028交接](docs/handoffs/20261125-T028-v27-legacy-compatible.md)。

- T033本地验证：92项Python（Mac52/Windows EPX1 21/FXT1 19）、CRC与FXT1原生测试通过；211项新增交付、53项Mac现有文件均与来源树一致，49项V3基线不变。校验清单和压缩包完整性通过；已合并[PR #22](https://github.com/alexzandada/hydrogel-electrode-platform/pull/22)，合并提交`49fe45b98034f3a4d2e9cb929e61ccf91944f3f6`。原PR #17/#18均MERGED，四个来源头提交已进入main祖先链。
