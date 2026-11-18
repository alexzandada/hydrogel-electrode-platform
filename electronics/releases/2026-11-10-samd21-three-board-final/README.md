# 当前硬件设计定稿：SAMD21三板方案

版本：`HW-FINAL-2026-11-10`；用户指定当前硬件方案为定稿，作为后续固件与硬件接续的依据。

## 工程包更新（2026-11-18）

当前 [嘉立创工程包](eda/hardware-final-20261110.epro2)已更新为用户提供的 `ProPrj_物理神经网络_2026-11-18.epro2`，保留原下载路径。工程包含主控、上极板、下极板和测试板的当前原理图及 PCB。

与原三板工程逐项比较，主控 531 个、上极板 32 个、下极板 14 个 PCB 引脚的网络名称和连接分组全部一致，三板 142/20/10 个器件的制造商型号、供应商料号及阻值属性一致。原有引脚映射、通道表、软件交接文档继续沿用。

本目录的 PDF、文本快照、网表和交接来源保留 11 月 10 日记录。原生工程包承载此次布局与测试板更新，版本记录见 [archive-validation.json](archive-validation.json)，最新文件大小和 SHA256 见 [manifest.sha256.json](manifest.sha256.json)。

## 定稿内容

- 主板Board1：XIAO SAMD21 Plus / ATSAMD21G18A；ADS131M08IPBS；MCP23017T-E/SS；ULN2803A；GAQW212G2EH；TPS5430DDAR。
- 上极板：E01～E14，共14路，U28/U29连接主板。
- 下极板：E15～E19，共5路，U30连接主板，各支路经SSR和50mΩ分流器回地。
- 单一公共可调正激励，14路上电极开关和5路回流开关；ADS通道0～4测五路电流。两块极板均为被动板，无独立固件。
- 原理图、PCB和当前连接以本目录的原生工程与源码快照为准。未改动用户EDA设计。

本版本替代旧T017 STM32三板方案和更早T013六板方案的“当前硬件方案”地位；旧分支/PR保留作历史，不将其STM32引脚、±12V/15V目标、额外保护功能自动带入本版。机械T016/V4及旧V3的设计/审核状态独立，本次未重定稿机械方案。

## 文件入口

| 文件/目录 | 用途 |
| --- | --- |
| [eda/hardware-final-20261110.epro2](eda/hardware-final-20261110.epro2) | 嘉立创EDA专业版可导入工程，包含三板原理图、PCB与复用块/库依赖；首选接续源 |
| [exports/main-schematic.pdf](exports/main-schematic.pdf) | 主板原理图PDF，5页（含复用块展开） |
| [exports/upper-schematic.pdf](exports/upper-schematic.pdf) | 上极板原理图PDF，1页 |
| [exports/lower-schematic.pdf](exports/lower-schematic.pdf) | 下极板原理图PDF，1页 |
| [exports/buck-cbb-schematic.pdf](exports/buck-cbb-schematic.pdf) | TPS5430复用块原理图，1页 |
| [snapshots/](snapshots/) | 主板P1/P2/P3、上下极板原理图和三块PCB的只读文本快照；用于差异追踪 |
| [netlists/](netlists/) | 当前三板网表，142/20/10个器件 |
| [components.csv](components.csv) | 从网表整理的172项器件/封装/型号清单；含是否进入BOM字段，采购前核对实物 |
| [firmware-handoff/三板硬件与软件开发指引.md](firmware-handoff/三板硬件与软件开发指引.md) | 18节软件开发指引：完整引脚、映射、驱动、启动/故障处理、标定与协议建议 |
| [firmware-handoff/给编码agent的任务说明.md](firmware-handoff/给编码agent的任务说明.md) | 给后续编码agent的入口任务说明 |
| [firmware-handoff/hardware_map.json](firmware-handoff/hardware_map.json) | 可机读全器件网络、41焊盘、19路开关链和5路采样映射 |
| [manifest.sha256.json](manifest.sha256.json) | 本目录每个归档文件的大小与SHA256（清单自身除外） |
| [archive-validation.json](archive-validation.json) | 工程ZIP、PDF页数、三板网表与软件指引映射一致性核验 |

`firmware-handoff/source/`是此前16:16～16:28的软件交接快照；根目录`netlists/`与`snapshots/`是本次16:44～16:45归档快照。两批三板网表逐项比较一致；PCB快照仅存在本次归档中。文档里的G:/路径属于来源说明，不是跨机可用路径；请使用本仓库相对文件位置接续。

## 后续开发的关键约束

1. 必须用XIAO M0 Plus的variant；ADC CS为D12/PA28，禁止使用核心默认SS。三个直接控制上电极用D24/D25/D27。
2. MCP地址0x20；全部19路控制HIGH闭合、LOW断开。MCU复位不会同步清MCP输出。
3. 五路ADC顺序对应E15～E19，分流器为RS1、RS4、RS2、RS5、RS3，各0.05Ω。
4. PA20/D20提供连续硬件ADC时钟；建议8MHz配置，不能误记为8.192MHz。具体采样率按CLKIN/OSR算。
5. DAC码增大使VEXC降低，码0接近最高输出；D2/ENA只低拉禁用或高阻释放。关闭ENA不等于输出残压为零。
6. 旧参考固件是双MEGA/16输入，不能直接用于本14输入/单SAMD21方案；屏幕型号、图案空间定义与实验阈值仍需确认。

## 定稿与验证边界

“定稿”指用户冻结当前硬件设计版本，不是已制造、已通过电气/热/精度测试或已完成固件。没有新增或改写任何设计连接，也没有重新做全面DRC/ERC；此前用户说明DRC无明显问题不等于本次重新检测通过。

本次核验：原生epro2是可完整读取且CRC通过的归档；含三板源数据；三个新网表与软件交接完全一致；PDF可解析且页数如上；器件计数172项；文件SHA256清单完整。没有进行实板上电、固件编译、导入新工程回环或生产验收。未附Gerber，不能将这些PDF/文本快照当作生产文件下单。

继续保留的硬件条件：SSR LED驱动电流/实际切换时序、USB/外部供电路径、PMOS与机械开关默认状态、上电/复位窗口、模拟布局与校准均需按实板验证。用户要求保留的电路未被修改。软件建议默认值不是已实测额定参数。

本方案的主控引脚和三板电气映射按上方比对结果沿用。后续出现电气连接或器件参数变化时，应同步核对引脚映射与软件交接。
