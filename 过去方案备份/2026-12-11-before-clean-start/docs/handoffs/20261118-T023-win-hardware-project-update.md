# T023 · 更新现有 SAMD21 工程包

日期为 2026-11-18，执行设备为 Windows。仓库为 `alexzandada/hydrogel-electrode-platform`，发布分支为 `task/t023-win-hardware-20261118`，PR 为 [#14](https://github.com/alexzandada/hydrogel-electrode-platform/pull/14)。本任务基准 main 为 `607aa5d7130c549c6554452be0475159e7e0f869`，工程包与核验记录提交为 `a39a15cde521b14d3bed631407df540dd5845f3a`。

## 用户授权与范围

用户先要求将当前嘉立创项目上传为最新硬件，随后要求在原 SAMD21 三板方案中替换工程并沿用引脚映射。最后明确授权“合并，看看有什么必要的一起上传合并了”。本轮补齐工程包、校验、入口日期和交接后合并 PR #14。

## 当前工程

工程源文件为 `ProPrj_物理神经网络_2026-11-18.epro2`，大小 2,462,859 字节，SHA256 为 `91cb0a149e534b4423efebc69131a2dd91c2779c5332b6d72a5b6f11fab16c1c`。下载继续使用 [原工程路径](../../electronics/releases/2026-11-10-samd21-three-board-final/eda/hardware-final-20261110.epro2)，原始文件字节核验一致。工程包含主控、上下极板和测试板。

## 核对结果

主控 531 个、上极板 32 个、下极板 14 个 PCB 引脚的网络名称与连接分组全部一致。三板 142/20/10 个器件的制造商型号、供应商料号及数值属性一致。现有 24 份软件交接与映射文件沿用，旧 PDF、网表和文本快照记录日期为 11 月 10 日。详细证据在归档目录 archive-validation.json 和 manifest.sha256.json。

此轮没有重新进行 DRC/ERC、实板或制造验收。仓库在此次合并时没有配置自动检查。Windows 已有 Git 工作区存在其他未提交修改，本轮通过 GitHub 连接器发布，工作区按原任务继续管理。

## 跨机接续

从 main 取得本次合并后，先读 electronics/CURRENT.md，再下载原路径工程。打开工程内的主控、上下极板和测试板，后续软件继续使用现有 firmware-handoff 中的引脚与通道表。实际合并 SHA 以 PR #14 的 GitHub 合并记录为准。
