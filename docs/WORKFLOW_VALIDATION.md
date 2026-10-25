# 协作流程验证记录

日期：2026-10-24。环境：当前Mac、Python标准库、Git 2.39.3；在隔离临时目录建立两个克隆与一个裸远端，未对真实工程执行冲突或破坏测试。

- PASS: status and original-file verification
- PASS: new task starts from latest origin/main
- PASS: handoff records Unicode, base SHA, and next step
- PASS: dirty workspace rejected without losing files
- PASS: second clone resumes exactly the sent commit
- PASS: return handoff fast-forwards first clone
- PASS: context generated and ignored by Git
- PASS: mismatched handoff task rejected
- PASS: invalid branch input rejected
- PASS: divergent history rejected with HEAD preserved
- PASS: intentional or accidental original-model changes detected
- PASS: existing task branch rejected

12项通过。该测试模拟Mac/Windows接力语义，没有在真实Windows运行，也没有证明两台真实设备已同步。原V3的49个原文件由SHA256逐项确认未变；本次未重跑CAD检查、未修改设计、未验证实物。

复核：在任意新机器运行 `python3 scripts/project.py verify`（Windows用 `py -3`）；后续有意改动模型时旧基线可能不再一致，先审阅实际差异再另记新版本证据，不用更新哈希掩盖差异。

流程回归测试源：scripts/tests/test_workflow.py。运行 `python3 scripts/tests/test_workflow.py`，临时仓库位于项目work/，测试结束自动清理。

远端发布实证：私有仓库已创建，72文件基线树bf8306a85fb018a0f4eb3b046fc3f2e7dbc67100逐文件Git blob SHA及权限匹配。原CSV使用CRLF，已配置字节保留，避免跨平台检出后校验误报。真实Mac/Windows网络往返仍归T003/T008。

跨平台检出补充：在隔离仓库分别以core.autocrlf=false与true全新克隆，均通过49个原始文件SHA256校验且工作区干净。默认文本检出LF，原CSV禁用换行转换。此测试覆盖Git检出规则，仍不等于真实Windows已安装和登录。

## T010接续验证（2026-10-25）

实际Windows接入证据见T009导入报告；Mac接收9d5900a并核对159项原样来源文件、49项V3原件，补齐首次往返。Mac另归档126项历史来源并核对，默认导入校验共285项；466项本地数据明确排除，不计作同步。新增校验脚本6项隔离测试通过，测试源scripts/tests/test_verify_imports.py；故意缺失或改变测试文件均能报错，严格模式不会跳过缺少数据。

最终远端发布与跨平台检出验证见docs/imports/T010-sync-verification.json；不以本段代替GitHub最终提交证据。
