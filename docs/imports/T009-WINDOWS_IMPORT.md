# T009：Windows 旧实验资料导入

> T012范围更正：用户说明LM317仅为个人学习资料，已从当前仓库移除。下文625/159等为首次导入历史；当前清单为603项，其中137项由Git同步、466项仅本地。

日期：2026-10-25，Asia/Hong_Kong。分支：`task/T009-win-import-legacy-experiments`。基准：`66b83ed43ae787383ab6121926386c85240c3b5d`。

## 目标与范围

用户要求查看 Windows 需要完成的项目接入，并把“物理神经网络”的文件放入现有统一仓库。本次完成 Windows 本地接入、旧文件分类复制、来源登记、逐文件校验及交接；推送结果以 Git 远端和 PR 为准。V3 原始模型与参数保持原路径和内容。

## 导入结果

| 分类 | 文件数 | 字节数 |
|---|---:|---:|
| experiment_documents | 4 | 450,535 |
| legacy_software | 133 | 1,702,996 |
| local_experiment_data | 466 | 7,047,674,238 |
| pcb_reference | 22 | 729,111 |

共 625 个源文件，159 个纳入版本管理，466 个数据/图表/压缩文件保存在 Git 忽略的本地目录，约 6.56 GiB。所有源文件与副本 SHA256 一致。

- [实验说明及记录](../legacy/physical-neural-network/)：PNN_Readme.md、调整思路.doc、实验记录与分析.docx、实验条件表_物理神经网络.xlsx，保留原始格式。
- [历史代码](../../software/legacy/physical-neural-network/)：保留 arduino_code、arduino_code_standardized 和 code 的原有代码层级，包含两份既有 artdaq 包；没有复制虚拟环境与缓存。
- LM317个人学习工程：T009曾导入，T012已按用户说明移出当前仓库，本机另存独立副本。
- `data/local/physical-neural-network/`：保留原相对路径的 CSV、HTML、experiment.zip、code/1newcode.zip。此目录不会随克隆或推送传到 Mac。
- [逐文件清单](T009-windows-import-manifest.json)：相对来源路径、仓库位置、大小、SHA256、是否提交；包括本地数据，便于后续传输核对。

排除的环境及缓存目录记在清单中；原目录未移动、未删除、未修改。同一块磁盘上的两份文件不是独立备份；本轮没有建立外部数据备份。未解压两个历史 ZIP，所以清单核验压缩文件本身，不代表已经盘点其内部内容。

## 适用范围与已知缺口

1. 历史实验采用 Arduino MEGA2560/继电器与五路采集，不能直接视为 V3 的 14+5 独立通道驱动或固件。未运行采集程序、未刷写 Arduino、未连接硬件。
   用户已明确说明：这批代码是前人的参考代码，原项目与当前项目不完全相同；导入只为参考，不代表本项目已实现这些功能。配套文件中的原实验描述也不作为当前项目已完成实验的证据。
2. `code/1newcode/voltage_measure.py` 的实际代码配置为 Dev1/ai0–ai4、2500 Hz、每次读取5点并求均值；脚本注释与文件名存在历史不一致。此处只记录代码内容，不批准这些数值作为新平台额定参数。
3. 本地 `artdaq` 包在 Windows 通过 Art_DAQ 动态库访问设备；驱动/设备安装与采集有效性未验证。分析代码依赖 pandas、numpy、plotly、tqdm 等，具体版本和环境复现另立任务；未导入原 .venv。
4. LM317 是独立参考电源板，不是 V3 的电极切换、驱动或采集板。随附历史 README/DRC/连通性报告是原有结果；本次只核对文件保存，没有重新审定电气设计或进行实物上电验证。
5. 已补旧实验概述、记录与条件表，但原 V3 说明所指的《实验流程.docx》未在这批文件中找到；不能宣称它已补齐。V3 的真实器件参数与电气需求仍待 T005/T006。

## 验证与接续

- 逐文件复制后，流式计算源文件和副本的 SHA256；全量一致。原始导入目录使用局部 `.gitattributes` 保留字节，供另一设备读回核验。
- Windows Git 2.44.0、Python 3.10.11；私有仓库 clone、fetch、任务分支建立与 `scripts/project.py verify` 已实际执行，49 个 V3 原始文件完整。
- T003 保持“进行中”：Windows 接入和接收 Mac 基线已完成；Mac 尚未接收本次分支并快进验证，不能记双机往返完成。
- Mac 下一步参照 [Windows 接入与跨机接续](../WINDOWS_SETUP.md)，接收本分支、运行 verify，并记录接收 SHA。大数据另行从 Windows 复制，按清单核验后再认为可分析。
