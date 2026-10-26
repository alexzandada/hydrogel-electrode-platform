# Git 同步、分支与交接规范

## 基本约定

- Mac/Windows各自一份本地克隆，远端为私有仓库。不要把同一个.git目录放入iCloud、OneDrive等自动同步目录。新设备通过Git克隆，不覆盖已有工程目录。
- main保存审阅过的基线；每个任务从最新origin/main开独立分支，例如task/T005-mac-baseline-review。未完成工作也须先解释并取得用户对具体内容及提交/推送操作的明确确认，才可提交WIP并推送任务分支；不得自动合入main。
- 同一任务跨设备串行接续同一分支；TASKS记清当前编辑设备。不同任务并行用不同分支和文件范围，避免同时改状态文件/模型。
- 交接同时保存源文件、参数、导出和报告；只传STL无法继续参数化建模。临时生成包、环境和原始实验数据不自动纳入Git。

## 提交与发布前的用户确认

以根目录 [AGENTS.md](../AGENTS.md) 的“先解释、经明确确认后提交与发布”为准。所有方案、设计、代码和文件改动先在 ChatGPT 对话中详细说明内容、理由、备选方案与取舍、影响、拟改文件和验证方法，再取得用户对具体版本、文件范围、目标分支和操作的明确确认。未确认仅可只读检查、本地草案与必要验证，不得提交、上传、推送或创建/更新PR；WIP、换机和交接也不例外。批准方案不等于批准发布，提交/推送/PR授权不包含合并；可一次确认明确列出的多项操作，范围变化需重新确认。

确认依据与范围简要记入任务、决策或交接；保持“本地草案 / 已确认 / 已提交 / 已推送 / 已合并”的状态准确。以下命令是操作示例，不构成用户确认。

## 开始新任务

确认工作区干净，在根目录运行（Mac的python3，Windows的py -3）：

```text
python3 scripts/project.py status
python3 scripts/project.py start --task T005 --device mac --slug baseline-review
```

脚本先fetch，再从origin/main建立新任务分支。无远端或未初始化则停止；有脏工作区则停止。此命令不改变main、不合并旧任务。每台机器可在本仓库设置 `git config pull.ff only`，脚本已经显式只允许快进。

## 保存与发送交接

1. 在Blender/EDA等编辑器保存可编辑文件并结束占用；完成必要检查。
2. 更新PROJECT_STATE、TASKS和必要的DECISIONS。运行：

```text
python3 scripts/project.py handoff --task T005 --device mac --summary "已完成的具体改动与验证证据" --next-step "接手后第一个明确动作"
git status --short
git diff --stat
```

脚本新建docs/handoffs/唯一文件，不提交、不推送，记录生成时的基准SHA与工作区状态。交接无法包含它自己的最终提交SHA；完成提交后把实际HEAD发给接手者即可。

3. 先在 ChatGPT 中展示本次拟提交的具体差异、文件清单、验证结果和影响，取得用户对目标分支、提交、推送及创建/更新PR等拟执行操作的明确确认，并记录确认范围。随后只暂存本次核对过且已确认的具体文件，可在GitHub Desktop Changes逐项勾选，或使用 `git add <明确文件路径>`。审阅文本差异及二进制预览，确认无凭据、个人文件和意外删除。
4. `git diff --cached --stat`，`git diff --cached`，随后 `git commit -m "T005: 具体成果及交接"`。
5. `git push -u origin HEAD`。若拒绝，保留现场，先核对远端，不强推。推送后 `git status -sb`；`git fetch origin` 后核对 `git rev-parse HEAD` 与 `git rev-parse @{upstream}` 相同。工作区应干净。
6. 提供仓库、任务、分支、提交SHA、交接文件、下一步。文件未提交/未推送就写“仅本地，不能跨机接续”。

## 另一台设备接续

先保证本地没有未保存工作，再运行（示例分支必须替换为交接中实际存在的分支）：

```text
py -3 scripts/project.py resume --branch task/T005-mac-baseline-review
py -3 scripts/project.py status
py -3 scripts/project.py verify
```

resume先fetch；本地没有该分支则创建跟踪分支，已有则只快进到同名origin分支。若本地领先/分叉或工作区脏则停止；不自动推送、stash、丢弃或重写历史。核对SHA与交接相同后继续同一分支，任务记录编辑设备改为Windows。

## 完成与合并

在用户已明确确认创建PR的范围内，在GitHub创建Pull Request对main，写清问题、结果、验证、限制。合并前向用户说明最终差异、验证与影响，取得对该PR合并操作的明确确认；由用户合并，或在用户明确授权后代为合并。内容或范围变化需重新确认；审阅或自动检查通过不代替用户确认。不要并行往main直接写。另一台设备fetch并更新main后开启新任务。仓库是否启用服务器端保护另行设置和核验，本说明不等于已启用保护。

## 冲突与恢复

- `git pull --ff-only`拒绝表示需要人工处理，不表示文件丢失。先保留分支、复制未提交文件到仓库外安全位置，记录状态；对比差异后再决定merge，勿使用reset --hard、clean -fd或push --force清场。
- 文本冲突逐段合并，检查状态、任务和决策互相一致。已开始merge需取消时，仅在确认是本次merge后用git merge --abort。
- .blend、STL、PDF等不能可靠文本合并。保存双方到新的不同文件名，人工确定可编辑源，重新导出并验证；不要直接选择整边后宣称合并成功。
- 误提交用新提交或git revert撤销；删除分支/大文件清理/改写历史单独确认。凭据若误提交应先撤销凭据再清理历史，不只删除文件。
- 当前模型文件较小，未启用Git LFS。新增大型二进制前核对托管限制并制定LFS或外部资产索引，勿事后假定LFS已接入。原始实验数据按实验ID、采集版本、单位、校准、哈希记录并另行备份。

官方登录参考：[GitHub Desktop认证](https://docs.github.com/en/desktop/installing-and-authenticating-to-github-desktop/authenticating-to-github-in-github-desktop)、[GitHub CLI认证](https://docs.github.com/en/github-cli/github-cli/authenticating-with-github-cli)。GitHub连接器可访问仓库不代表两台设备命令行已经登录。
