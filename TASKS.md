# 任务清单

状态仅用：待办 / 进行中 / 待用户 / 阻塞 / 完成。任务首次执行时填实际分支和设备；完成后补证据，不以聊天口头完成代替文件。

| ID | 状态 | 执行者/设备 | 任务与完成条件 | 分支/证据 |
|---|---|---|---|---|
| T001 | 完成 | Codex / Mac | 接入现有V3，五个根文件、目录入口、双机说明及交接脚本可用；原文件哈希不变；隔离测试通过 | 当前初始化；docs/WORKFLOW_VALIDATION.md |
| T002 | 完成 | Codex / GitHub连接器 | 创建私有hydrogel-electrode-platform，完整初始基线上传并读回确认，记录SHA与可见性 | 基线ebf570b；远端72文件逐项哈希/权限核对，private已核实 |
| T003 | 进行中 | Codex / Windows → Mac | Windows已克隆同一仓库、接收Mac基准并verify通过；尚待Mac接收本次提交并verify，完成实际往返 | task/T009-win-import-legacy-experiments；基准66b83ed；docs/WINDOWS_SETUP.md |
| T004 | 待用户 | 用户 / ChatGPT | 选择项目，粘贴项目指令，上传context快照并让ChatGPT复述当前版本与待办 | docs/CHATGPT_PROJECT_SETUP.md |
| T005 | 待用户 | 用户 + Codex | 确认V3是否继续作基线；补原实验流程与真实器件/材料参数，决策记录获确认 | task/T005-mac-baseline-review（拟用） |
| T006 | 待办 | Codex / 设备待定 | 先形成电气需求表：激励/采集/限流/保护/连接器/校准/安全边界；用户确认后再建电路 | 依赖T005 |
| T007 | 待办 | 用户 / 实物 | 依首件验收.md完成试配、平面/间隙、密封、粘接、材料相容性等验收并记录测量 | 不把CAD报告当实物结果 |
| T008 | 待用户 | 用户 / Mac | 本机Git完成登录和个人署名，git ls-remote origin成功；在独立任务分支做一次日常推送验证 | 首次发布用连接器完成，未读取或保存本机凭据 |
| T009 | 完成 | Codex / Windows | 导入旧实验文档/代码/LM317参考工程，数据本地归档，逐文件SHA256一致，更新入口与交接；分支审阅后合入main | task/T009-win-import-legacy-experiments；docs/imports/T009-WINDOWS_IMPORT.md；docs/imports/T009-windows-import-manifest.json |

## T009 范围与完成条件

- 输入：用户本轮要求、Mac现有main基准66b83ed、Windows“物理神经网络”原文件夹。
- 可修改：协作状态/入口文档、新增docs/legacy、docs/imports、software/legacy、electronics/reference及data/local。原V3源文件和参数不修改。
- 完成条件：所有非环境/缓存源文件均有归宿，逐文件校验；数据不进入Git；任务分支提交与远端核对，提供PR及交接。
- 二进制编辑设备：本轮只复制历史文档和EDA源，无模型/EDA编辑权占用。
- 外部未完成：Mac接收及数据传输、外部备份、PR合并、T005/T006的工程确认。

## 新任务卡（复制后填写）

- ID / 标题：T010 / …
- 状态、执行者、设备：…
- 目标与完成条件：…
- 输入（文件/提交/用户确认）：…
- 分支、可修改文件、二进制编辑设备：…
- 依赖和未决问题：…
- 产物路径和验证方法：…
- 完成证据（提交/报告/测量）：…
- 接续交接文件：…
