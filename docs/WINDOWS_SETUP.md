# Windows 已接入：以后从这里继续

更新：2026-10-25，Asia/Hong_Kong。

## 本机位置

- 统一项目：`G:/codex_project/hydrogel-electrode-platform`。以后在 Codex 打开这个目录。
- 原始资料：`G:/codex_project/物理神经网络`，本次保留未动。
- 当前导入分支：`task/T009-win-import-legacy-experiments`；PR 审阅并合并前，Mac 需接续此分支才能取得本次文件。
- 本地数据：统一项目的 `data/local/physical-neural-network/`，约 6.56 GiB，未上传到 GitHub。

## 已完成

Windows 已实际克隆私有仓库、读取 Mac 发布的基准提交、通过 49 个原始 V3 文件校验，并整理旧实验文件。[导入报告](imports/T009-WINDOWS_IMPORT.md) 和 [文件清单](imports/T009-windows-import-manifest.json) 提供范围和位置。

Git 的全局旧代理指向失效的 6478 端口；本仓库单独配置为本机已验证可用的 `http://127.0.0.1:7892`，没有改全局设置。若以后该代理停止或端口改变，先核对本机代理，再修改本仓库 `.git/config` 的 http/https proxy。代理设置不进入 Git 提交，也不传到 Mac。Git 使用本机既有凭据；本轮没有读取或保存 token。

## Windows 每次开工

在统一项目目录让 Codex 先读 AGENTS.md、PROJECT_STATE.md、TASKS.md、DECISIONS.md 和最新交接；工作区干净后按任务分支同步。日常检查：

```text
py -3 scripts/project.py status
py -3 scripts/project.py verify
```

旧实验数据采集和批处理程序包含实际设备访问、移动或删除 CSV 的功能；本次已保留原文件，不把它们当作新平台可直接启动的入口。进行分析前复制选定数据到任务输出目录，先核对参数和格式。

## Mac 接收这次整理

先保存 Mac 已有工作，再在原 V3 仓库执行：

```text
python3 scripts/project.py resume --branch task/T009-win-import-legacy-experiments
python3 scripts/project.py verify
python3 scripts/project.py status
```

将 HEAD 与 GitHub 上本分支的最新提交核对。然后记录一次 Mac 接收交接并推送，补齐 T003 的双机往返证据。不要把 Windows 路径复制成 Mac 路径。

GitHub 同步代码、文档和参考电路。分析大数据前，从 Windows 的 `data/local/physical-neural-network/` 另行复制所需文件到 Mac 同名相对目录，按清单的大小和 SHA256 核对；只克隆仓库无法取得这些数据。本轮未传输至 Mac、未建立外部备份。

## 当前下一步

1. 审阅本次导入 PR，按既有流程合并；或先在 Mac 接续同一任务分支完成往返检查。
2. 确认 V3 继续作为候选机械基线，补真实器件参数和原《实验流程.docx》（T005）。
3. 依据历史实验资料形成 V3 电气需求表，确认后再设计驱动/采集（T006）。
