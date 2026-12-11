# T019：当前硬件合并及旧候选清理

日期：2026-11-10 / Asia/Hong_Kong；文档收尾分支`task/T019-win-retire-hardware-candidates`，基准`6ae959f71042587995af986607af183a5e9fc582`。

用户明确要求合并PR #10并删除此前未合并硬件方案。PR #10已合并，当前main硬件为HW-FINAL-2026-11-10（XIAO SAMD21 Plus三板）。旧硬件PR #9已关闭，PR #5原已关闭；两个远端分支已通过带提交匹配保护的原子删除完成，并以GitHub分支清单读回确认不存在。

| 删除的远端分支 | 删除前最后提交 | 历史PR |
| --- | --- | --- |
| task/T013-win-data-summary-pcb-architecture | 388586956e886094c5564ff972663bcd4b40e5b9 | [PR #5](https://github.com/alexzandada/hydrogel-electrode-platform/pull/5) |
| task/T017-win-reviewed-hardware-plan | 1be1c5c749575d1f624a6f788662860167444ecd | [PR #9](https://github.com/alexzandada/hydrogel-electrode-platform/pull/9) |

删除仅移除活动分支引用，不擦除Git历史或PR记录。T013实验摘要、来源及工具如需检索，从旧PR或明确提交读取，不将旧硬件方案重新当成当前实现。约6.56GiB原始数据未动。

机械PR #8仍开放、未合并；T014/T016机械分支SHA保持。当前冻结归档`electronics/releases/2026-11-10-samd21-three-board-final/`完全未变，未更改EDA/PCB、机械模型或旧代码。

本次仅同步README、CURRENT、PROJECT_STATE、TASKS、DECISIONS和交接，清理“合入main待确认”等过期当前状态。定稿包内部发布时快照保持不变。没有新的硬件、制造或固件验证结论。

GitHub连接器支持PR合并/关闭但无分支删除接口，删除使用本机Git；本轮仅用命令级代理参数，不修改全局Git代理配置。删除保护核对每个旧分支末端提交；发生并发变动将拒绝删除，未使用重写历史操作。

最终核验：main包含PR #10合并提交；PR #9与PR #5均关闭且未合并；T013/T017不在远端分支清单；机械PR/分支和定稿归档保持；状态文档不再把当前设计说成待合并。
