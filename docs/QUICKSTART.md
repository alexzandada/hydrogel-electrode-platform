# 两台设备快速开始

## Mac当前工程

本地目录为 `/Users/alexander/Documents/Codex/2026-10-23/xia/outputs/hydrogel_pogo_v3`。这是原V3工程，已添加协作文件。以后让Codex直接打开此目录；不要只打开某个STL子目录。

当前GitHub远端是否建立以PROJECT_STATE为准。首次发布方案：用户已选择私有仓库hydrogel-electrode-platform。可在GitHub网页新建空私有仓库（不勾选初始化README、gitignore或License），随后用GitHub Desktop添加现有本地仓库并发布/关联；保持私有。不要再创建与本地无关的一套README历史。

若使用命令行（先在本机完成Git身份与GitHub登录）：

```text
git remote add origin https://github.com/alexzandada/hydrogel-electrode-platform.git
git push -u origin main
```

仅在 `git remote -v` 显示没有origin时执行add；已有origin先核对，不覆盖。若远端已有提交，先fetch和检查，不能强推覆盖。

本地Git没有用户署名时，可通过GitHub Desktop完成身份设置，或在本仓库设置自己的真实署名与GitHub隐私邮箱：`git config user.name "你的署名"`、`git config user.email "你的GitHub邮箱"`。不要把账户密码或token写入文件/聊天。初始化如使用自动化署名，将在交接中如实注明。

## Windows首次使用

1. 安装GitHub Desktop并登录alexzandada（或获得仓库访问权限的账户）；选择File → Clone repository，URL为 `https://github.com/alexzandada/hydrogel-electrode-platform.git`。本地放 `C:/Projects/hydrogel-electrode-platform` 等普通目录，避开OneDrive；目录已有内容时另选空目录。
2. 安装Git与Python 3.9+，确认 `git --version`、`py -3 --version`；模型编辑另装Blender 5.x。Python/Git用于协作，不能据此声称建模环境已复现。
3. 在Codex选择打开克隆目录。打开终端，运行 `py -3 scripts/project.py status` 和 `py -3 scripts/project.py verify`，核对远端与交接SHA。根目录“检查项目_Windows.ps1”也可显示状态；若系统阻止脚本，使用上述Python命令，不调整系统安全策略。
4. 把当前任务从Mac交接到Windows；按GIT_WORKFLOW的resume接续。第一次必须测试一次真实往返后，才标记T003完成。

## 日常操作（GitHub Desktop）

开工Fetch origin，核对任务分支，再Pull origin（有本地更改先保存提交，不能直接Discard）。新任务从最新main选择New branch；接续任务选择交接中的原分支。完成后Changes检查文件 → Commit到任务分支 → Push origin → 在GitHub提PR；换机时确认推送成功。

脚本只辅助开工、接续、状态、交接与上下文，不代替审阅和提交。详细规范见GIT_WORKFLOW。Mac双击“检查项目_Mac.command”可查看状态。

## 给Codex的一句话

> 先读根目录AGENTS.md、PROJECT_STATE.md、TASKS.md、DECISIONS.md和最新交接，核对分支和改动。接续任务Txxx，按任务完成条件实际修改并验证，更新状态后生成交接。遇到未保存工作或分叉先保留现场。

## 第一次往返验收（T003）

Mac在任务分支新增一条真实交接并推送 → Windows fetch/resume核对同一SHA → Windows在同一分支新增接收记录并提交推送 → Mac resume核对该SHA。两端verify通过、文件可打开、没有未保存改动，再把T003完成证据写入TASKS。只生成zip或只登录ChatGPT不能算完成往返。
