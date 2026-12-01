# T033 · 四项独立交付合入main

- 基准main：`a1be7a6ace75eabc17e2ff11e4f72d985a251ac9`；任务分支：`task/T033-mac-unify-project`。
- 用户明确授权：“全部合并吧，然后告诉我github的结构”；范围为前一回复列明的四项及必要目录导航、状态、决策与交接，包含提交/推送/PR/合并main。
- 输入：T021 `39a2cb50424e25fe174d1258e9306cd4c5fb5389`；T027 `e0a56c5a4367d73efab9a192ced8132d24d0685c`；T028 `8f6f8299e8194ad9a1e0e1d1ea4138eb3c1718b3`；T029 `ab7b7d3ce9c59ad63e1a2fe1ad3a4a061202c24e`。
- 方案：保留来源父提交，通过整合PR合入main。共享状态文件保留main较新Mac记录，再补对应任务；软件和机械/硬件交付在各自目录完整保留。
- 边界：不修改模型、EDA、软件实现或固件镜像；不烧录、不删除分支、不改本机数据及旧脏工作区。合并不增加硬件/机械/Windows实机验证结论。
- 冲突处理：仅PROJECT_STATE.md、TASKS.md、DECISIONS.md及software/README.md共享文档发生冲突；保留较新的main记录，追加来源分支特有任务和状态，重建软件导航。没有软件、固件、模型或EDA二进制冲突。来源CSV的CRLF与历史源码尾空格保留原字节。
- 验证：Mac52、Windows EPX1 21、FXT1 19项Python通过（共92项）；CRC/1000档阈值及FXT1原生DAC/范围/启动/死区测试通过。Windows.cmd/.ps1未在Windows实机执行，本轮未新做硬件或机械实物测试。
- 完整性：211个新增交付文件的Git blob/权限与来源树完全一致；Mac53文件与合并前main一致；原V3的49项基线通过。Mac52项、EPX1固件1项、FXT1固件2项、V2.7的59项、测试板清单61项SHA256通过；5份原生工程/ZIP CRC通过。见[机器可读结果](20261202-T033-verification.json)。
- 导航：根README、software/README、mechanical/README、electronics/README、outputs/README及docs/PROJECT_LAYOUT已包含所有新增入口；V2.6保留现有机械入口，V2.7为新增可选交付。
- 发布完成：[PR #22](https://github.com/alexzandada/hydrogel-electrode-platform/pull/22)经GitHub读回为MERGED，合并提交`49fe45b98034f3a4d2e9cb929e61ccf91944f3f6`。整合源码/导航提交`5664ed85babbb0526ef5e42da4fc21757117f2ce`上传后，GitHub全树764个文件的blob/权限与本地一致。
- 原PR #17和#18自动标记MERGED，对应整合父提交分别为`11ce0581639263451fcd2e26936609064b4ed7fe`、`4d6624c35fc4dd287eadc85fe029c5b4849d2dfb`；Windows EPX1和FXT1的来源头提交保留为main祖先。
- 完成条件已达成；本任务必要收尾记录另行快进同步main，不改变交付内容。后续从main及docs/PROJECT_LAYOUT开始；Windows实机、机械/电气实物和生产验收按各交付原有边界继续。
