# 资产与来源

盘点日期：2026-10-24。文件存在及说明来自本机读取；未通过本轮几何重算或实物实验。

## 当前工程（仓库内相对路径，可跨设备）

| 路径 | 用途 |
|---|---|
| hydrogel_pogo_V3.blend | 可编辑装配与分解示意 |
| source/build_v3.py、design_parameters.json | 原模型生成源与交付参数；重建见原README |
| source/independent_geometry_qa_v3.py、source/independent_access_qa_v3.py | 原CAD检查源；依赖Blender及脚本实际要求 |
| STL_mm/ | 原20种打印导出，默认11件数量见CSV |
| PCB_mechanical_only/ | 两板机械接口与检查；无电路设计 |
| electrode_channels.csv | T01–T14、B01–B05逻辑通道 |
| 采购清单.csv、print_manifest.csv、只打印这些_默认6mm.csv | 原采购、打印清单 |
| 首件验收.md、V3_打印采购装配指南.pdf、README_先读.md | 原制作与验收说明 |
| validation_report.json、assembly_geometry_check.json、assembly_access_check.json | 原CAD检查报告，未经本轮重跑 |
| SHA256SUMS.txt | 原包校验；新增协作文件不在原列表 |
| docs/BASELINE_SHA256.json | 本轮接入前全部原文件的SHA256，脚本verify只校验这些原文件 |

## Mac历史版本（T010已复制归档，原位置保留）

原V3目录：`/Users/alexander/Documents/Codex/2026-10-23/xia/outputs/hydrogel_pogo_v3`。
同级 `hydrogel_platform` 为另一套V1，`hydrogel_simple_v2` 为V2简化版；另有 `2026-10-23/referenced-chatgpt-conversation-this-is-an/outputs/hydrogel_fixture_v1` 的STEP夹具方案。版本名相同不证明尺寸一致；后者与本V3不视为同一CAD生成链。

原历史文件留在原位置。T010将三套来源快照分别复制到`mechanical/archive/`，共126份约32.27 MB，Windows更新本轮main后可取得。详细版本关系见[归档入口](../mechanical/archive/README.md)，逐文件大小与SHA256见[Mac清单](imports/T010-mac-history-manifest.json)。外层重复ZIP未重复纳入；根目录V3与历史方案保持分开。

原说明提到《实验流程.docx》，本次未取得该原始文档；其参数仅按原说明记录，待T005补齐。上一轮参考聊天只能读取用户文字与助手占位引用，未作为完整方案依据。

## Windows 旧实验资料（T009，2026-10-25）

已从 Windows 的“物理神经网络”复制 625 个文件并逐个核对 SHA256；原目录保持不变。实验说明/记录/条件表在 `docs/legacy/physical-neural-network/`，历史代码在 `software/legacy/physical-neural-network/`。T009曾导入的LM317个人学习资料已按用户要求于T012移出当前项目；其22份来源文件不再计入当前导入清单。当前Windows清单603项，其中137项由Git同步、466项仍仅在本地。

466 个原始/处理 CSV、HTML 及历史 ZIP 仅保存于 `data/local/physical-neural-network/`（Git 忽略，约 6.56 GiB）；Mac 克隆不会获得这部分内容。[清单](imports/T009-windows-import-manifest.json) 记录每个文件的位置、大小、哈希与同步范围。未建立外部备份。详细验证边界见 [导入报告](imports/T009-WINDOWS_IMPORT.md)。

本批资料没有找到原《实验流程.docx》；前人参考代码尚未适配或验证为V3软件；LM317不属于本项目范围。
