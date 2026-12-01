# T030 · Mac 完整版 EPX1 软件与固件

- 基准：main `96eb6a1`；独立分支 `task/T030-mac-complete-workbench`。软件来源为 T021 `39a2cb50424e25fe174d1258e9306cd4c5fb5389` 及 12 月 1～2 日已授权 Mac 修改。
- 用户本轮明确要求：“看看现在还有bug吗，没有的话把一整个固件/软件都上传到github上，单独开一个mac版本软件文件夹”。据此先审查并修复，再提交和上传完整 Mac 目录及必要索引/状态文档；不合并 main。
- 文件范围：`software/mac/**`、软件及根 README、PROJECT_STATE、TASKS、DECISIONS、本交接。没有修改原有硬件、机械、Windows 源码，未上传原始实验数据或运行环境。原 T016 本地脏工作区保留，采用独立受管 worktree。
- 本轮修复：启动器依赖邻居环境、批量导出漏 mA CSV、启动误开旧版本；Mac 文件夹选择改为原生窗口，避免 Tk 依赖。
- 交付入口：[Mac README](../../software/mac/README.md)、[审查与验证](../../software/mac/AUDIT.md)、[精简实测](../../software/mac/verification.json)、固件源码、预编译镜像、环境/测试/编译/烧录脚本。
- 验证：42 项 Python、10 项网页回归、CRC 已知向量及 3000 组随机对照；固件重建与已烧录镜像逐字节一致。网页 5 次实板速率切换完成 7685 帧、完整性零异常；批量导出 20 个 CSV，含 5 个 mA 结果；宽/窄屏两行布局通过。
- 本轮未新增固件修改或重复烧录。名义 200 mA 保护、电流独立校准、材料效果与实物接触验证的边界见审查报告；不能据软件测试宣称完全无 bug。
- 本机原工作台的启动器和批量导出修复已同步，原记录目录保留。后续在 Mac 目录修改代码并先跑测试；若改板端源码，需重建、实测并更新镜像/清单。Windows 后续适配须单独串行核对，不直接用旧协议覆盖本版。
- 发布验收：以 GitHub 分支和提交 SHA 读回、上传后 Git blob 校验为准；若未合并，main 的软件入口仍不包含本分支变更。

## 发布读回

- 已上传 [PR #19](https://github.com/alexzandada/hydrogel-electrode-platform/pull/19)，源码提交 `8fce9aa7b45076cf5e5968e0a1b983a7c23eb57e`；GitHub API 读回核对 `software/mac/` 全部 49 个文件的 Git blob SHA 一致。PR 保持开放，未合并 main。
