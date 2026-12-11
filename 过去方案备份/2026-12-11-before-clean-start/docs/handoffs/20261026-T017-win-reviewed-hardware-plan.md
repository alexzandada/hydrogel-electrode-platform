# T017：硬件方案、精度补充与GitHub发布交接

日期：2026-10-26（Asia/Hong_Kong）；设备：Windows。

## 授权与范围

用户在本聊天明确要求“可以，帮我把这一整套硬件电路方案上传github”。本轮将已讨论并复核的方案、电流精度分析及小电流量程后续设计方向整理成文档，提交、推送独立分支并创建PR；不合并main。

- 仓库：alexzandada/hydrogel-electrode-platform，私有。
- 分支：task/T017-win-reviewed-hardware-plan。
- 基准：origin/main 087c18e9573cf332a0be2c34a27a4a3e421e2629。
- 开始时原工作区为干净的T014分支，32e7948；原分支保留，不包含到本轮改动。

## 交付

入口：electronics/architecture/T017-v1/README.md。

完整方案提供R2 Markdown和PDF，涵盖上14/下5＋主控三板、STM32F407、公共正电压最高15V、正常总电流低于1A、标称1.5/1.8A硬件跳闸、2A通路核算。保留实体总使能，取消负辅助电源、外部TPS3431和NTC。

最新精度讨论已整合：50mΩ功率档不能保证亚毫安精密读取，小电流量程方向已采纳，具体电阻、切换器件、互锁、分档保护和精度验收未冻结。不能将文档发布等同于完成双量程电路。

同步更新根README、electronics入口、PROJECT_STATE、TASKS和DECISIONS。原始数据、参考代码、机械源和其他任务分支不修改。

## 检查与限制

名义计算、静态误差/典型噪声、文件哈希、Markdown/PDF内容及排版、相对链接、原V3与已归档来源完整性均按本轮工具输出复核。具体结果见方案目录review_checks.json及后续远端记录。

未运行原参考采集程序，未进行电路仿真、原理图ERC、PCB DRC、固件编译刷写或实物电气/电化学测试。未上传原始6.56GiB数据。没有给出库存或制造性能保证。

## 远端状态

内容提交：`bb1f8cfd5d71fb0488a135eeeb2efa5d7a7fa8ac`。已成功推送至 `origin/task/T017-win-reviewed-hardware-plan`，`git ls-remote`读回远端分支SHA与本地内容提交一致。GitHub连接器已读回方案目录README，文件可访问。

已创建并附加[草稿PR #9](https://github.com/alexzandada/hydrogel-electrode-platform/pull/9)，目标main，未合并。仓库私有状态已通过连接器核实。

本轮12项改动包含R2完整Markdown、16页PDF、独立精度补充、来源和验证记录、入口及项目状态/任务/决策与交接。49项原V3和263项已归档来源一致；466项本地数据排除；相对链接、PDF排版、误差/噪声、源文件与Git暂存对象字节/哈希及差异格式检查通过。

本交接的发布结果通过收尾提交追加，不自引用该收尾提交的SHA；最终HEAD以本地和PR实际值为准。

## 接续

下一步先确定最低读取电流、精度、采样时间和允许电极抬升，完成小电流量程及分档保护；再进行单通道原型验证。机械方案从T014/PR #6及T016/PR #8独立接续，合并时保留各任务状态；T013/PR #5的旧电气方向不与本版混用，数据摘要仍保留价值。
