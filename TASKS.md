# 任务清单

状态仅用：待办 / 进行中 / 待用户 / 阻塞 / 完成。任务首次执行时填实际分支和设备；完成后补证据，不以聊天口头完成代替文件。

| ID | 状态 | 执行者/设备 | 任务与完成条件 | 分支/证据 |
|---|---|---|---|---|
| T001 | 完成 | Codex / Mac | 接入现有V3，五个根文件、目录入口、双机说明及交接脚本可用；原文件哈希不变；隔离测试通过 | 当前初始化；docs/WORKFLOW_VALIDATION.md |
| T002 | 完成 | Codex / GitHub连接器 | 创建私有hydrogel-electrode-platform，完整初始基线上传并读回确认，记录SHA与可见性 | 基线ebf570b；远端72文件逐项哈希/权限核对，private已核实 |
| T003 | 完成 | Codex / Mac → Windows → Mac | Windows接收Mac基准66b83ed后推回T009；Mac接收9d5900a、核对159项及49个V3原件，并提交T010接收交接 | docs/SYNC_STATUS.md；不表示Windows已拉取T010最终main |
| T004 | 待用户 | 用户 / ChatGPT | 选择项目，粘贴项目指令，上传context快照并让ChatGPT复述当前版本与待办 | docs/CHATGPT_PROJECT_SETUP.md |
| T005 | 待用户 | 用户 + Codex | 确认V3是否继续作基线；原流程已取回；补真实器件/材料参数，决策记录获确认 | task/T005-mac-baseline-review（拟用） |
| T006 | 待用户 | Codex / Windows，用户复核材料参数 | T013已给出电气架构与选型提案、建议范围、保护/记录规范；待真实材料/量程/连接器参数冻结后再出原理图PCB | electronics/architecture/T013-v2/；范围为提案，未进行实物验证 |
| T007 | 待办 | 用户 / 实物 | 依首件验收.md完成试配、平面/间隙、密封、粘接、材料相容性等验收并记录测量 | 不把CAD报告当实物结果 |
| T008 | 完成 | 用户授权 + Codex / Mac | GitHub CLI登录、钥匙串凭据、隐私署名、私有仓库fetch与任务分支push均通过 | task/T008-mac-git-login；5b0b02a；T008交接 |
| T009 | 完成 | Codex / Windows | 导入旧实验文档/代码/LM317参考工程，数据本地归档，逐文件SHA256一致，更新入口与交接；来源与范围已在Mac复核，随T010汇总纳入main | task/T009-win-import-legacy-experiments；docs/imports/T009-WINDOWS_IMPORT.md；docs/imports/T009-windows-import-manifest.json |
| T010 | 完成 | Codex / Mac | 汇总T008/T009有效信息；归档Mac三套历史机械方案；来源与V3原件校验；通过PR同步main及本机 | task/T010-mac-reconcile-cloud-history；docs/SYNC_STATUS.md；T010交接 |
| T012 | 完成 | Codex / Mac | 按用户说明将个人LM317资料移出当前项目；本机独立保留，修正范围与校验清单，PR同步云端main | task/T012-mac-remove-personal-lm317；D010及T012交接 |
| T011 | 待办 | 用户 + Codex / Windows → Mac | 选定传输与独立备份位置，复制所需实验数据，按清单核验大小/SHA256并登记覆盖范围 | 466项约6.56 GiB尚在Windows；不通过普通Git推送 |
| T013 | 完成 | Codex / Windows | 扫描目录及压缩包CSV，生成小体积摘要；提出并按本轮要求续订±12V可调14+5电路/PCB框架、主芯片、记录与验证规范；分支提交并提供PR | task/T013-win-data-summary-pcb-architecture；data/summaries/T013-v1/；electronics/architecture/T013-v2/ |

## T013 范围与完成条件

- 用户授权：总结数据后上传，基于暂定顶针方案设计清晰完整电路PCB框架，不画原理图；芯片由Codex选择。续订要求回看旧方案，暂按±12V并可变设计，形成V2并保留V1。
- 基准：origin/main 087c18e，已接收Mac的T010/T012合并；LM317不重新导入。
- 完成条件：目录和ZIP内CSV覆盖/去重有证据；统计可复查、体积小、原件不删；模块/通道/芯片/供电/保护/数据格式/边界明确，引用厂家资料；来源/原V3校验；独立分支PR。
- 修改范围：新增数据摘要与只读分析脚本、electronics/architecture/T013-v2以及协作入口/状态；不改V3机械源、前人代码或原始数据。
- 待续：材料允许条件、目标精度、具体连接器封装及预算复核；单路原型/台架/热测试；原理图、布板、生产、上电与固件实现均未开展。
- 讨论入口：outputs/T013/v2-review/硬件工程总方案_供ChatGPT讨论.md，约83KB；整合机械/电气/记录/验证和待确认问题，供用户自行上传ChatGPT；原V3的20位逻辑预留与V2的16位候选需在出图前统一。

## T009 范围与完成条件

- 输入：用户本轮要求、Mac现有main基准66b83ed、Windows“物理神经网络”原文件夹。
- 可修改：协作状态/入口文档、新增docs/legacy、docs/imports、software/legacy、electronics/reference及data/local。原V3源文件和参数不修改。
- 完成条件：所有非环境/缓存源文件均有归宿，逐文件校验；数据不进入Git；任务分支提交与远端核对，提供PR及交接。
- 二进制编辑设备：本轮只复制历史文档和EDA源，无模型/EDA编辑权占用。
- T012更正：LM317为用户个人学习资料，已从当前工程移除，T009导入描述保留为历史。
- 本任务原交接中的Mac接收与审阅由T010补齐；仍缺数据传输、独立备份、T005/T006工程确认。

## 新任务卡（复制后填写）

- ID / 标题：T014 / …（开工前核对远端任务占用）
- 状态、执行者、设备：…
- 目标与完成条件：…
- 输入（文件/提交/用户确认）：…
- 分支、可修改文件、二进制编辑设备：…
- 依赖和未决问题：…
- 产物路径和验证方法：…
- 完成证据（提交/报告/测量）：…
- 接续交接文件：…
