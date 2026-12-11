# 两台设备快速开始

所有方案、设计、代码与文件改动先在 ChatGPT 详细说明内容、理由、备选方案、影响、拟改文件和验证方法。以下提交、上传、推送、创建/更新PR或合并步骤，均须取得用户对具体内容、目标分支及操作的明确确认；换机、WIP与交接不例外。未确认只做只读检查、本地草案和必要验证。以 [AGENTS.md](../AGENTS.md) 和 [GIT_WORKFLOW.md](GIT_WORKFLOW.md) 为准。

## Mac当前工程

本地目录为 `/Users/alexander/Documents/Codex/2026-10-23/xia/outputs/hydrogel_pogo_v3`。这是原V3工程，已添加协作文件。以后让Codex直接打开此目录；不要只打开某个STL子目录。

私有远端与本地Git已建立，首次发布由GitHub连接器完成。不要重复新建仓库、git init或remote add。Mac已于2026-10-25完成本机Git登录和个人署名（T008）：账户alexzandada，GitHub CLI v2.103.2，凭据存放macOS钥匙串；读取、fetch及任务分支push已通过。默认署名使用alexzandada和GitHub隐私邮箱。以后可直接按任务流程同步。GitHub Desktop可添加现有仓库并登录；若Python脚本调用独立Git时仍提示认证，按官方GitHub CLI或Git Credential Manager的浏览器登录流程配置该Git。安装GitHub CLI后可运行 gh auth login 并选择HTTPS与浏览器登录；需要时 gh auth setup-git。不要将密码或token粘贴到项目文件或聊天。

仅当接入另一个尚无origin的新本地仓库时，下面是首次关联示例（当前Mac已经完成，不要再执行）：

```text
git remote add origin https://github.com/alexzandada/hydrogel-electrode-platform.git
git push -u origin main
```

仅在 `git remote -v` 显示没有origin时执行add；已有origin先核对，不覆盖。若远端已有提交，先fetch和检查，不能强推覆盖。

本地Git没有用户署名时，可通过GitHub Desktop完成身份设置，或在本仓库设置自己的真实署名与GitHub隐私邮箱：`git config user.name "你的署名"`、`git config user.email "你的GitHub邮箱"`。不要把账户密码或token写入文件/聊天。初始化如使用自动化署名，将在交接中如实注明。

## Windows首次使用

1. 安装GitHub Desktop并登录alexzandada（或获得仓库访问权限的账户）；选择File → Clone repository，URL为 `https://github.com/alexzandada/hydrogel-electrode-platform.git`。本地放 `C:/Projects/hydrogel-electrode-platform` 等普通目录，避开OneDrive；目录已有内容时另选空目录。
2. 安装Git与Python 3.9+，确认 `git --version`、`py -3 --version`；模型编辑另装Blender 5.x。Python/Git用于协作，不能据此声称建模环境已复现。
3. 确认命令行Git也可认证：在仓库目录运行 git ls-remote origin。若只有Desktop已登录而该命令失败，用GitHub CLI的 gh auth login / gh auth setup-git 或Git Credential Manager完成命令行Git登录。然后在Codex选择打开克隆目录。打开终端，运行 `py -3 scripts/project.py status` 和 `py -3 scripts/project.py verify`，核对远端与交接SHA。根目录“检查项目_Windows.ps1”也可显示状态；若系统阻止脚本，使用上述Python命令，不调整系统安全策略。
4. 把当前任务从Mac交接到Windows；按GIT_WORKFLOW的resume接续。第一次必须测试一次真实往返后，才标记T003完成。

## 日常操作（GitHub Desktop）

开工Fetch origin，核对任务分支，再Pull origin（有本地更改先本地保存并报告，获明确确认后才提交，不能直接Discard）。新任务从最新main选择New branch；接续任务选择交接中的原分支。完成后Changes检查文件 → 在ChatGPT展示具体差异、影响和验证 → 用户明确确认提交/推送/PR范围 → 在获准范围内Commit到任务分支、Push origin、提PR；合并另按明确确认范围执行。换机时核对推送结果，未获确认则报告仅本地。

脚本只辅助开工、接续、状态、交接与上下文，不代替审阅和提交。详细规范见GIT_WORKFLOW。Mac双击“检查项目_Mac.command”可查看状态。

## 给Codex的一句话

> 先读根目录AGENTS.md、PROJECT_STATE.md、TASKS.md、DECISIONS.md和最新交接，核对分支和改动。接续任务Txxx，先在ChatGPT详细解释方案、理由、备选方案、影响、拟改文件与验证方法；未确认只准备本地草案与验证。用户明确确认具体内容、目标分支及操作后，才可提交、上传、推送或创建/更新PR；合并须获明确授权。更新状态后生成交接。遇到未保存工作或分叉先保留现场。

## 第一次往返验收（T003）

Mac在任务分支新增一条真实交接并推送 → Windows fetch/resume核对同一SHA → Windows在同一分支新增接收记录并提交推送 → Mac resume核对该SHA。两端verify通过、文件可打开、没有未保存改动，再把T003完成证据写入TASKS。只生成zip或只登录ChatGPT不能算完成往返。

原CSV保留原始CRLF字节（.gitattributes中*.csv -text），保证两台设备的原始文件校验一致。其他新协作文本统一LF。工程快照zip不含.git历史，适合离线查看；长期双机工作请克隆GitHub仓库。
