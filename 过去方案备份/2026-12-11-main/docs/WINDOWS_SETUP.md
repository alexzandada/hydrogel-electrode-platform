# Windows 已接入：以后从这里继续

更新：2026-10-25。T010已在Mac接收并核对本次Windows资料；当前接续以[同步入口](SYNC_STATUS.md)为准。下列T009分支信息保留导入时背景。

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

## 接收T010汇总后的main

Mac已接收Windows提交9d5900a，159项来源文件及V3原49项均核验一致。首次双机往返已补齐。Windows接下来应在干净工作区切回main并只快进拉取，具体命令、两种校验、最终SHA核对见[同步入口](SYNC_STATUS.md)。不要覆盖已有仓库或删除data/local/。

大数据仍需另行传输及独立备份；本轮没有远程操作Windows，也未改变本机代理或凭据。T005/T006仍待工程参数与用户确认。
