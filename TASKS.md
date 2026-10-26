# 任务清单

状态仅用：待办 / 进行中 / 待用户 / 阻塞 / 完成。任务首次执行时填实际分支和设备；完成后补证据，不以聊天口头完成代替文件。

| ID | 状态 | 执行者/设备 | 任务与完成条件 | 分支/证据 |
|---|---|---|---|---|
| T017 | 完成 | Codex / Windows | 本轮硬件方案与精度补充已发布，R2含16页PDF；小电流量程方向已采纳，具体电路仍待设计；未合并main | task/T017-win-reviewed-hardware-plan；PR #9；内容提交bb1f8cf及T017交接 |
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

## T017：复核硬件方案与测量精度发布

- 任务授权：2026-10-26（Asia/Hong_Kong），用户明确要求“把这一整套硬件电路方案上传github”。本授权覆盖本轮文档整理、提交、推送和PR，不包含合并main。
- 基准：origin/main `087c18e9573cf332a0be2c34a27a4a3e421e2629`；分支 `task/T017-win-reviewed-hardware-plan`。
- 范围：electronics/architecture/T017-v1/、电子/根入口、PROJECT_STATE/TASKS/DECISIONS及交接；保留机械、旧参考代码和本地原始数据。
- 完成条件：完整方案与电流精度补充可读；PDF与Markdown一致；小电流量程方向与未冻结项区分；算术/链接/来源哈希/原V3检查；任务分支推送及远端核验；创建并附加PR。
- 验证边界：文档与名义计算，不含仿真、原理图ERC、PCB DRC、制造、固件或实物验证。
- 其他任务：T013/PR #5为旧电气和数据摘要，T014/PR #6及T016/PR #8为独立机械工作；本轮不合并或覆盖这些分支。
- 完成证据：12项方案/入口/状态/交接文件已随bb1f8cf推送；GitHub分支ref与本地内容提交相同，方案入口已由连接器读回；草稿PR https://github.com/alexzandada/hydrogel-electrode-platform/pull/9 已创建并附加当前聊天。49项V3及263项来源核验通过，466项本地数据未上传，16页PDF和误差/噪声计算、相对链接及暂存哈希检查通过。收尾状态记录由后续提交补充，不自引用最终SHA。

## 新任务卡（复制后填写）

- ID / 标题：T018 / …（开工前核对远端任务占用）
- 状态、执行者、设备：…
- 目标与完成条件：…
- 输入（文件/提交/用户确认）：…
- 分支、可修改文件、二进制编辑设备：…
- 依赖和未决问题：…
- 产物路径和验证方法：…
- 完成证据（提交/报告/测量）：…
- 接续交接文件：…
