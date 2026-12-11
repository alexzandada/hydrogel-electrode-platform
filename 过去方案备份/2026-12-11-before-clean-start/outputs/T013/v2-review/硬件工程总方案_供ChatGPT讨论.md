# 水凝胶物理神经网络平台：硬件工程总方案（供ChatGPT讨论）

日期：2026-10-25。任务T013；机械候选V3，电气提案T013-v2。
整理前仓库提交：`2fe7c7300fac682af01fa379e5aea0a0d71e777f`。这是本轮讨论快照，后续仓库修改不会自动更新已上传附件。

**用途：将整套硬件思路交给另一段ChatGPT对话审阅。前半部分是整体说明和待确认问题，后半部分附上现有完整方案、器件和通道表，单独上传本文件即可阅读全文，不要求对方访问私有仓库。** 框图PNG可另附，正文同时给出文字连接关系。

## 1. 项目要做什么

建立一个可重复装夹、逐电极施加电压、同步测电学响应并留存实验条件的水凝胶多电极平台。原实验流程包括单电极固定电压、单电极变电压/序列信号及外部电阻、多电极固定激励、多电极编码/训练与验证，以及形变前后、去电解质后的电阻变化。

当前上14个电极T01–T14为2×7阵列，下5个电极B01–B05为1×5阵列；19路各自接线。前人参考系统是另一项目，其16+5、9/15V条件、代码和数据不能直接当作当前项目的实现或验证结果。LM317是个人学习资料，已从工程移除。

## 2. 从样品到电脑的整条链

```text
PC配置实验序列
  ↓ USB
STM32本地定时控制
  ↓ DAC控制/同步更新
上14路独立DAC → 电压移位/驱动 → 固定限流+可换实验电阻 → 接入继电器
  ↓ 独立线束/上顶针PCB/顶针/电极
水凝胶样品：空间导电与枝晶网络
  ↓ 下5电极/顶针/独立下PCB/线束/接入继电器
5路各自TIA电流接收 → 3片同步ADC（另测19路端口电压）
  ↓ 24路原始ADC码+事件/慢巡检
STM32 → USB到PC保存，同时microSD记录
```

电源、急停、模拟越窗和外部看门狗另成硬件故障链。电压波形由DAC产生，继电器仅用于选择通道及故障断开；不让机械继电器跟着每个脉冲动作。

## 3. 机械夹具与顶针怎样配合

| 部分 | 当前V3候选结构/约束 |
|---|---|
| 样品及电极 | 样品75×25mm、厚1–10mm；电极接触面5×5mm；电极暂按厚2.00mm建模，真实材料厚度需测 |
| 夹紧和平行 | 两根Ø8导向柱、中央M6球头螺杆及摆动压脚、三只实测等高限位；螺杆施轻压到限位贴合，不作为已标定的压缩试验机 |
| 间隙 | 默认接触间隙6mm；1–10mm按整组三只限位更换，不能混高或叠放 |
| 电极固定与密封 | 电极背面由硬槽底支承，侧边结构粘接防脱、非腐蚀中性RTV封边；不是无胶快换卡扣，需真实电解质相容性试验 |
| 顶针 | 19只Harwin P70-2100045R参考接口；PCB针面到电极背面目标4.60mm，验收4.50–4.70mm；顶针只电连接、不承担压胶功能 |
| 两块顶针板 | L形，最大外形90×64mm，1.6mm厚；上板针面BOTTOM、下板TOP；孔位/支承禁布区沿用V3 |
| 外部空间 | 底座170×112mm；精密模拟/电源另放干燥机箱，不能认为所有电路已能塞进底座 |
| 线束和连接器 | 上下分束、干侧应力释放并留移动余量；配合插头整体包络≤33.5×9×18mm；型号/针号尚未冻结 |

现有CAD几何检查不能替代实物共面、受力挠曲、漏液、腐蚀或电化学验证。上面的“现有”指资料已经建模，不表示完成实物制造与验收。

## 4. 六块PCB的工程分工

| 板 | 任务 | 为什么这样放 |
|---|---|---|
| P1 上顶针板 | 14路接线、顶针与标识，2层1.6mm | 留在夹具，只转接，不放功放和开关电源 |
| P2 下顶针板 | 5路独立接线、顶针与标识，2层1.6mm | 下5路不在PCB/线束短接 |
| P3 激励板 | 2片DAC、14路驱动、限流/实验电阻、14个端口继电器 | 外置4层候选，给供电、热和隔离布线留空间 |
| P4 接收采集板 | 5路TIA、5端口+15反馈继电器、19路测压、ADC及窗口保护 | 外置4层候选，靠近下端线束入口，减少高阻节点长度 |
| P5 控制记录板 | STM32、USB、SDIO/microSD、触发、故障锁存和看门狗 | 执行本地时序，电脑只下配置/收数据 |
| P6 电源板 | 24V入口保护、±15V/±12V、模拟5V/数字5V/3.3V及电源监测 | 远离湿区和精密TIA；电源与线圈回流不穿过测量区 |

P3/P4/P5/P6尺寸只是空间预算，未完成器件布局可制造性验证。2.0mm双排带锁扣连接器是类型候选，非已确认封装。

## 5. 电压“可变”的准确含义

主方案14路源设定约−12～+12V各自可调，支持固定、阶梯、正负脉冲和带标签的READ/WRITE/REST序列。±1/±5/±12V是软件幅度限制，默认低压；不是三个固定输出值，也不提高低压档DAC分辨率。

外部供电24V DC；驱动/测压缓冲和慢巡检用±15V；5路TIA/保护缩放用±12V。**±12V激励目标、±12V接收运放供电和±15V驱动供电是不同位置的电压。** 历史±12V完整原文尚未取到，当前按用户本次要求作为暂定能力，不能写成原材料已获准承受。

每上端固定1kΩ≥3W，再串离线可换的0/100Ω/1kΩ/10kΩ等实验电阻。固定限流不能被旁路。材料端电压会因电流和接触压降低于设定值：例如12V源、固定1kΩ、1kΩ等效材料，约6mA、材料侧端口约6V。当前没有远端恒压闭环或高速逐路源电流合规控制。

初始保守上端电流预算20mA，覆盖已连接上端之间的正负/0V回流。它可能拒绝某些高压组合，不能把14路独立可设理解成14路都能同时满12V/12mA；更高能力要单独研究材料、限流与功率。

## 6. 主芯片及选择目的

| 功能 | 当前选择 |
|---|---|
| 控制 | STM32F407VGT6，LQFP-100；硬件定时、SPI/DMA、USB、SDIO |
| DAC | DAC8568IAPW×2，A档，外参考2.5V、内部增益1；另缓冲1.25V用于移位 |
| 输出/测压 | OPA4197；驱动比例9.6，±15V供电；端口先高阻缓冲后采集 |
| 电流接收 | OPA551×5，各自TIA，接近0V接收；反馈100/1k/10k/100kΩ四档 |
| 同步ADC | AD7606B×3，共24个16位同步通道；共同CONVST，独立BUSY/片选 |
| 慢巡检 | MUX506+OPA2197+ADS1115，逐点记录驱动电压，不冒充14路同步电流 |
| 电平/端口 | SN74LVC8T245用于3.3V→5V DAC接口；34个非自保持G6K继电器；SN74HC595+TPL7407L控制 |
| 保护/电源 | LM339B×5、TPS3431、DKE15B-15、L7812/L7912、TPS5430、TLV761系列 |

完整27类器件表附后。选择成熟系列和常规封装；库存、成本、后缀、焊盘、热设计仍需出图前核实。芯片标称能力不能当作整机保证。

## 7. 测到什么、保存什么

- 24路同步原码：5路TIA输出、14路上端口电压、5路下端口电压。上端缓冲后2:1衰减，ADC默认±10V，折算端口名义±20V量程；整链校准。
- B端工作范围建议±20mA/±2mA/±200µA/±20µA。每个B端独立TIA但目标都接近0V，**不能任意调5路B端偏置**。
- 默认每通道1kS/s，短时5kS/s待验证；72字节固定帧，正常原码约259.2MB/h，另加事件/元数据。设备时间戳，不使用USB到达时间。
- 实验元数据包括材料/电极/电解质批次、厚度、装夹与接触状态、温度、固件/架构/通道版本、校准ID。事件保留14路实际DAC码、使能掩码、限幅、电阻ID、5路反馈档位和故障。
- PC与microSD双路记录；故障、饱和、换档、缺帧留标志，原码不静默删除。图表按需生成；摘要与压缩不覆盖原码。
- 单根线/单只顶针不能消除接触电阻；端口电压不是电极表面或相对参考电极的电位。5路电流不是70条内部支路电流；慢巡检也不足以得到所有快速脉冲源电流或精确总能量。

## 8. 默认状态与验证路线

上电/掉电/急停时19端口断开；反馈永久电阻链保留，去电回100Ω最低增益。A档DAC上电零码经移位会接近−12V，必须在断开状态下写中点码、检查电源及实际输出后才允许接入。过量程、电源异常、停心跳等走硬件锁存/线圈供电禁能链；继电器存在毫秒释放时间，不能称微秒级限流或任意单故障安全。

推进顺序：冻结关键实验需求→单路已知电阻/RC假样品原型→环路/噪声/故障/热验证→5路→14+5整机与连续记录→确认低压读取不改材料→再研究训练幅度。当前完成的是架构、计算和文件完整性检查，未画原理图、布线、烧固件、制造、通电或验证材料效果。

## 9. 希望在ChatGPT里集中确认的事项

1. **实验方法是否匹配**：下5路各自接近0V的TIA模式，能否覆盖研究，还是需要可变B偏置、三电极参考或不同接收方式？
2. **电压与电阻是否合适**：约±12V是否必要；固定1kΩ对低阻材料/枝晶生成的影响是否可接受；目标是源设定还是材料实际恒压？1kΩ会限制复现前人低串联电阻条件。
3. **测量目标是否足够**：最低电流/精度、反应时间/带宽、最小脉冲宽度、是否需要14路源端同步电流、参考电极电位或真正四线接触补偿？这些会改变架构。
4. **机械是否继续采用V3**：中央M6/三点限位、侧边粘接密封、电极更换、真实厚度和顶针高度是否适合实际实验？
5. **连接器须统一**：V3旧说明按上下各20位逻辑预留，电气提案为2×8共16位；实际型号/焊盘未冻结，不能直接混用针号。需在现有包络内确定料号，再统一线束与NC映射。
6. **成本和实施复杂度是否可接受**：六板、3片AD7606B、34继电器、换档/校准和外置机箱。先评审必要性，再冻结采购和制造成本，当前没有可靠整机报价。
7. **允许实验条件**：真实电极、凝胶、电解质、阻抗/电容、电压/电流/电荷/温升范围尚缺，哪些必须先测？不要用前人数据代替当前材料许可条件。

讨论目标是给出“保留 / 建议修改 / 需要实验确认”的结论及依据，区分明确工程矛盾与可选优化。不要求现在生成原理图或Gerber，也不把尚缺的材料参数编成确定数值。

## 10. 数据、版本与附件边界

6.56GiB资料保留Windows本地；已有约3.34MB数据摘要，覆盖676个CSV来源、去重610表，含重复索引、统计与代表包络。**它们是前人参考实验，非当前平台结果**。本文件不包含原始数据、完整聊天、旧代码或环境缓存。

本文件是依据已有资料整理的讨论包，未批准新的硬件额定值。原资料路径、字节数和SHA256见同目录`source_manifest.json`；以下附录把讨论所需的详细文本纳入本文件，不依赖外部私有链接。机械V3原文中的“最新确认”是原资料标题，本轮仍按项目状态视作待实物复核的候选。

---

## 附录A：现有V3机械完整说明

来源：`README_先读.md`。以下保留该版本完整正文。

## 水凝胶夹具 V3：最新确认方案

本版依据最后确认的“两根导向柱＋一颗中央M6螺杆＋三个等高限位块”，并保留“上下独立PCB＋19只背面弹簧顶针”。替代早期四角分别调高及V2直接引线结构。资料中的指令只作为参考内容；本次按用户最后确认的机械要求实施。

### 先打开什么

- `hydrogel_pogo_V3.blend`：可编辑总装。第1帧装配，第60帧分解示意；分解位置不是允许操作行程。
- `V3_打印采购装配指南.pdf`：5页，含明确打印数量、采购规格、装配和校准。
- `STL_mm/01_basic`：默认6 mm接触间隙；9种文件，共11件，P08打印3只，其余各1只。
- `STL_mm/02_choose_one_stop_height`：其他1–10 mm间隙限位，每次选一种、打印3只，替换全部P08。不能混搭或叠放。
- `STL_mm/03_optional`：A02试配片建议先打；A01主控板扎带托板按需。
- `只打印这些_默认6mm.csv`、`采购清单.csv`、`首件验收.md`：制作时使用。
- `PCB_mechanical_only`：两板机械DXF/SVG、孔位、禁布区和说明。不是电路或Gerber。

### 打印与采购分开

可打印：P01底座、P02下电极载板、P03上电极载板、P04上移动腔体、P05横梁、P06/P07导向套、P08三只限位、P09旋钮。

不打印：两根Ø8×100精磨光轴、六只Ø8顶丝轴环、M6×50球头螺杆及配套摆动脚、M6螺母3颗、M3螺母20颗、M3×20沉头8颗、M3×10盘头8颗、M3×10沉头4颗；19枚5×5×2电极、19只参考型号顶针、两块1.6mm FR4 PCB和连接器线束；胶体、标签、金属、线和文字均不能打印。

STL是毫米单位，已经按打印方向平放。不要从总装一次导出打印。PETG为当前建议；打印公差、翘曲及湿态蠕变须通过首件验证。

### 已核算的关键尺寸

- 样品75×25 mm，厚1–10 mm。上阵列2×7，下阵列1×5，电极5×5 mm，中心距10 mm；上阵列65×15 mm，下阵列45×5 mm。
- 电极暂按实测厚2.00 mm制作：座深1.95 mm，名义凸出0.05 mm。不同材料厚度必须先测、补偿并分别校共面。
- 下湿面为Z30.00，限位基座为Z24.00。接触间隙g时，上湿面Z=30+g+0.10。限位物理高度H=g+6.10 mm。默认g6用12.10 mm三只。
- 三点坐标(-53,-32)、(53,-32)、(0,40) mm；中央压力点在三角形内。真正决定平行的是基准面、三只实测等高限位和板刚度，不是导向杆本身。
- 底座170×112 mm。上下电极载板160×100 mm；上移动承压壳底板8 mm厚；横梁170×40×16 mm，Z76–92。
- 左圆孔导向套，右沿X放松；孔是打印间隙设计，实物需试配，不声称是精密轴承。
- 底轴环从上方放入Z16–24槽，顶丝朝外侧窗；杆端在Z1，底座保留1mm底地板。下载板封住轴环上方。每杆另用两个轴环夹住横梁。
- 球头螺杆按GN632.1-M6-50＋GN631-15-4,5组合包络；压脚Ø15、高7.6，组合总长约53.6。普通M6平头螺杆不能直接替代球头接口。横梁M6螺母座Z77–82；装配前先将螺杆穿入螺母以留住它。
- 螺杆回退后需手抬上模块，最大装料接触间隙约14 mm；不会自动回升。仅轻压到三点贴合，不继续拧紧，也不能当作带力标定的压缩试验机。

### 电极、防脱与顶针

电极背面直接坐在硬槽底。为保留整块5×5接触面，本版采用侧边结构粘接防推出，并以非腐蚀中性RTV单独封边。不是无胶机械卡扣；更换单块电极需去胶重封，也可以更换整块载板。结构胶和RTV要先做金属/石墨、打印料及实际电解质相容性试验。胶不能进入针孔或接触面。PCB移开后粘接，完全固化后才安装顶针。

顶针接口为Harwin P70-2100045R。PCB安装面到电极背面目标4.60 mm，装配验收4.50–4.70 mm。厂家允许工作高度4.20–4.70 mm，4.50 mm正常位置弹力0.68±0.24 N。不能把0.92 N当作所有压缩位置的最大弹力，更换针型需重算。名义PCB针面到湿面6.55mm，板厚1.60mm；定位尾从针面到尾端2.00mm，穿板后约露出0.40mm。

顶针只电连接，不定位电极、不压水凝胶。PCB四柱和背面支承条承担顶针反力；支承区不得布器件/焊点。上PCB固定螺母从承压壳外侧孔装入，翻面时可用胶带临时留住。PCB三个圆孔和一个长槽须先试配；不得强扳板材，需要修孔时仅修非基准孔并复核针位。

### PCB与导线安排

上PCB后左连接翼、下PCB后右连接翼互补。最大板外形90×64mm、1.60mm厚，实际是L形。针面上板为BOTTOM，下板为TOP；所有交付图统一按装配世界XY俯视，不可直接镜像焊接侧。孔位与19路通道见CSV。连接器包含插头的包络≤33.5×9×18 mm；连接器型号、焊盘和物理针号尚未选定。

上板逻辑通道1–14对应T01–T14，余6位NC；下板1–5对应B01–B05，余15位NC。不要把下5路自动短接成公共地。上下两束线由后方出，留上板移动余量，设干侧应力释放。主控板可放在后方≥50mm并离开溢液路径，A01只示意65×40mm板的扎带支承。模型线束为包络参考，不是已设计的电缆装配图。

**本包不含原理图、驱动/采集电路、PCB布线或制造Gerber，机械装配后不能直接上电使用。**

### 检查范围

`validation_report.json`检查所有20个STL的闭合流形、单一连通实体和正体积；其中9种为基础件，9种为其他间隙限位，2种为选配。`assembly_geometry_check.json`为独立脚本读取最终Blender文件所得的装配检查，覆盖1/6/10mm间隙下打印件、PCB、19电极、19顶针、金属件、连接器包络及定位尺寸。检查是名义CAD几何，不代替制造公差、载荷挠曲、密封、粘接或电化学验证。

共面/平行0.05–0.10mm仅为首件初始目标，尤其1mm薄胶需要按实验误差再定；不是FDM打印精度承诺。使用目标厚度前测量实际凝胶，不能强制把明显较厚样品压入小档位。

### 重建

`source/build_v3.py`用Blender5.x内置Python生成此默认6mm版本，无外部建模依赖：

    blender -b --python source/build_v3.py -- /absolute/output_folder

所有输入尺寸为mm，场景内部为m。脚本是本次模型的重建源，不是保证任意修改尺寸都自动成立的通用参数化产品。默认另附所有1–10mm限位STL；若改电极厚度、针型、PCB厚度、柱径或框架尺寸，需要同步重算尺寸链并重跑检查。PDF和PCB机械图的生成脚本也在source中。

### 依据与厂家接口

《实验流程.docx》给出样品、接触面等尺寸，用户最后粘贴的定稿确定中央M6＋双导向＋三点限位。已有讨论确定上14/下5与背面顶针独立PCB；参考zip仅作类似项目架构参考，没有执行其代码，也不照搬其驱动电压。

- Harwin产品：https://www.harwin.com/products/P70-2100045R
- Harwin尺寸图：https://content.harwin.com/asset/b01de6db-fc49-44cc-a1c6-da4fa66d21c9/DRG-02623-Technical-Drawing-Datasheet-P70-210-pdf.pdf
- Ganter GN631：https://www.ganternorm.com/en/products/3.2-Mounting-Positioning-Leveling-with-Retaining-Cables-Screws-Clamping-and-Supporting-Elements/Thrust-pads/GN-631-Thrust-Pads-Plastic-for-Standard-Parts-with-Ball-Point
- Ganter GN632.1：https://www.ganternorm.com/de/produkte/3.2-Befestigen-Positionieren-Nivellieren-mit-Halteseilen-Schraub-Klemm-und-Auflageelementen/Druckstuecke/GN-632.1-Gewindestifte-Stahl-mit-Kugelzapfen-fuer-Druckstuecke


---

## 附录B：V2电气与PCB完整框架

来源：`electronics/architecture/T013-v2/README.md`。以下保留该版本完整正文。

## V3 多电极电路与 PCB 框架 V2：±12V连续可调

2026-10-25，T013续订。用户要求回看旧方案、暂按±12V且可变设计；本版替代V1的±5V激励建议，V1作为历史版本保留。依据当前顶针夹具及用户授权选型；这是可供下一步原理图设计使用的架构提案。本文明确选择主方案，电压、电流、脉冲和精度均为待台架验证的工程目标，不代表材料已经允许这些条件。未绘制原理图、PCB 或制造文件。

### 先看结论

采用 **14 路独立双极性 DAC 激励 + 5 路独立跨阻电流接收 + 24 路同步测量 + STM32 本地定时与双份记录**。上下两块夹具板只做顶针接线；精密模拟电路、控制和电源放在干燥外置机箱，避免挤入夹具或把开关电源放到湿区。

主器件选 STM32F407VGT6、DAC8568、OPA4197、OPA551、AD7606B。均选有厂家公开资料、常规引脚封装的成熟系列；优先 LQFP/TSSOP/SOIC/TO-220，避开 BGA。厂家页面的在产状态已经核对；本文件没有核实本地现货、单价或伪劣风险，不以网店模块替代原厂性能。

**前人代码只作参考。** 原参考系统是16输入/5输出，其9V、15V、保护电阻和采集配置不是本项目规格。LM317已由T012移出，本方案不引用它。

本版入口：[电压可选方案与参数表](SELECTABLE_VOLTAGE.md)、[原实验流程与来源核对](../../../docs/requirements/T013-SOURCE_REVIEW.md)。已找到原《实验流程(1).docx》，其中明确固定电压、序列变电压及外部电阻试验；未找到明确写出±12V激励的旧原文。因此±12V记为本次用户要求下的暂定设计目标，不能写成已复核的历史批准额定值。

（系统框架：PNG可另附；本包前文已给出完整连接关系。）

### 1. 明确的能力与建议范围

| 项目 | 本版选择 | 使用含义 |
|---|---|---|
| 激励端 | T01–T14，逐路设定正/负电压或断开 | 14路同步更新，可任意组合 |
| 接收端 | B01–B05，5路独立TIA，可逐路断开 | 每路有自己的电流反馈回路；PCB和线束不把B端短接 |
| B端电位 | 各自闭环保持接近模拟0V | 电位目标相同不等于电流通道短接；不支持5路任意独立偏置 |
| 驱动设定能力 | 每路约−12至+12V连续可调，两个T端最大设定差24V | 这是驱动器的设定值；材料端实际电压另测 |
| 初次读取候选 | 50–200mV，10–100ms | 仅用于材料验证起点；须验证读取是否改变材料状态 |
| 写入/训练候选 | 从0.2–1V、10–100ms逐步研究 | ±12V是硬件目标上限，不建议直接从上限开始 |
| 上端串联阻抗 | 每路固定1kΩ、0.1%、≥3W；另设可换实验电阻，记录两者实测值 | 构成已知源阻抗；本版不是零输出阻抗的理想恒压源 |
| 正常电流预算 | 保守电流预算先设20mA；单路12V接0V负载时约12mA | 高阻材料实际电流会更小；源端和材料两端电压不同 |
| B端工作量程 | 约±20mA、±2mA、±200µA、±20µA四档 | 是留裕量的建议工作上限；档位实际值需校准 |
| 默认采集 | 24通道，每通道1kS/s，同一CONVST触发 | 不以PC发送时间作为激励时间 |
| 短时高速 | 目标每通道5kS/s，须验证存储与滤波 | V2不承诺芯片800kS/s满速整机采集 |
| 脉冲/频带 | 初版脉冲≥10ms；分析带宽先约100Hz | 500ms脉冲充分覆盖；微秒脉冲、高频EIS另行设计 |
| 高阻状态 | 端口继电器去电，驱动和电压监测均断开 | 记录为无效/断开，不以零电压冒充已测值 |

软件可选±1V、±5V、±12V幅度限制，默认±1V；档内任意设定、正负脉冲、阶梯和静置0V由DAC实现。它们不切换硬件增益，不提高低压档的DAC分辨率，也不是独立硬件限压。详见可选方案表。

1kΩ限流电阻是一个有意的折中：降低故障和未知样品造成的电流，同时能用测到的端口电压解释压降。例如设定1V、样品等效1kΩ时，串联1kΩ使样品端约0.5V、电流约0.5mA；必须记录0.5V，不能把设定1V当作材料实际承受电压。若后续确实需要低阻大电流或严格恒定端口电压，应另做带电流合规控制的输出模块，不通过短接限流电阻升级。

V2修正V1的简化电流预检：有正负或0V上端同时接入时，上端之间也会流电流，`Σ|Vdrive|/Rs`不能约束每路回流或全部上端电流绝对值和。对每一步，取所有已接通T端设定与B端0V的最小/最大值Vlo/Vhi，逐路计算 `Ibound_i=max(|Vi−Vlo|, |Vi−Vhi|)/Rs_i`，要求 `ΣIbound_i≤20mA`；未接通上端不计。该保守规则仅在被动、准静态、B端正常虚地且无外部供能条件下成立，不覆盖样品电容释放、化学自发电势、瞬态或故障，不能代替硬件保护。

实际固件预检须使用校准电压的误差包络、B端允许虚地偏移和串联阻值的低限来留容差裕量；下述算例是理想标称值，不能把恰好20mA的计算点作为实测保证。14路源端没有高速逐路电子限流，尤其上端之间的电流不一定经过B端TIA；固定电阻、慢巡检和停机策略的边界须在原型验证中覆盖。

例如仅接通一个+12V上端和所需B端时，预算约12mA可通过；两个上端+12V/−12V各有1kΩ，保守预算48mA会拒绝，尽管理想两端直连时实际约12mA。需要这样的高压正反组合，应先增大实验串联电阻并重新校验，而非直接解除预算。14路都有电压设定能力，不代表允许同时以12V/12mA运行14路。一个B端可能汇集多路电流，不能把20mA再乘14作为TIA能力。

### 2. 六块 PCB 的职责

| PCB | 本版内容 | 布局与接口 |
|---|---|---|
| P1 上顶针转接板 | 14只顶针、14根独立信号、连接器、标签/测试点 | 完全沿用现有上板外形、孔和禁布区；2层1.6mm；没有DAC、功放或稳压器 |
| P2 下顶针转接板 | 5只顶针、5根独立信号、连接器、标签/测试点 | 沿用下板轮廓；2层1.6mm；B01–B05没有共地铜短接 |
| P3 14路激励板 | DAC×2、14路差分移位/缓冲、固定限流及可换实验电阻、14只断开继电器 | 4层；初步外置空间预算约140×100mm，实际出图前再定 |
| P4 接收与采集板 | 5路TIA、5只端口继电器、15只换档继电器、19路电压缓冲、ADC×3、慢监测和保护 | 4层；初步外置空间预算约180×120mm；优先靠近P2线束入口 |
| P5 控制记录板 | STM32、USB、microSD、SWD、状态灯、触发、看门狗/故障锁存 | 4层或经评审的2层；初步约100×80mm |
| P6 电源板 | 24V入口保护、双极模拟电源、数字/继电器电源、滤波与电源良好检测 | 2层或4层；约110×90mm预算；与P4分隔，不装在湿区 |

外置板尺寸是空间预算，不是已核实能装入170×112mm夹具底座的声明。固定底座仅承载两块既有接口板及线束；模拟机箱另行放置。首版可把P5做成常见F407开发板载板，但ADC/DAC与保护电路仍按本框架独立设计，开发板自带ADC不替代24路同步采集。

### 3. 上14路：DAC到顶针的完整路径

每路路径：`DAC → OPA4197移位/缓冲 → Rlimit=1kΩ → Rexp可换实验电阻 → K_T常开触点 → 线束 → 顶针 → 电极`。Rlimit不可被跳线或实验电阻模块旁路；Rexp主选离线可换模块，0Ω/100Ω/1kΩ/10kΩ四个常见起点，实际按实验需要另配。Rs_cal为两电阻、通路触点及相关导线的实测总值；换模块必须停机断开、登记编号与阻值。详细功率与误差限制见可选方案表。

两片DAC8568提供16个输出，前14路分配T01–T14，另外2路预留自检；只通过同一LDAC边沿更新所有已写入的DAC缓存，脉冲由STM32定时器控制。[DAC8568厂家资料](https://www.ti.com/lit/gpn/DAC8568)

采用共享REF5025 2.5V基准，精密分压并缓冲得到1.25V。V2主选DAC8568IAPW（A档、内部输出增益1、TSSOP-16），禁用内部基准，直接用共享2.5V外部基准使DAC输出约0–2.5V；1.25V缓冲只用于输出移位；差分移位级按 `Vdrive=9.6×(Vdac−1.25V)` 实现约±12V。V1的C档内部增益2，不能保持本版2.5V外参考直接替换A档；器件型号、参考电压及增益必须成组校对。选外部基准后，不以A档内参考温漂代替共享REF5025的实际误差预算。这样DAC输出本身不需要贴近5V电源上轨。差分电阻网络优先0.05%匹配、低温漂，逐路校准零点与增益。A档复位为DAC零码，对本版移位输出意味着接近−12V；所以端口继电器始终先断开，初始化实际中点码32768并巡检正常后才允许接入，不能把DAC上电零码当作电极零激励。

MCU与DAC之间明确加入1片SN74LVC8T245PWR（TSSOP-24）单向电平转换，A域3.3V_D、B域5V_A、方向固定A→B。覆盖共享SCLK/DIN/LDAC、两片SYNC及两片CLR等最多7根控制线；OE默认禁能，DAC侧各控制线设确定的安全偏置，PGOOD及MCU初始化完成后才使能。DAC在5V供电时数字高门限随AVDD变化，不能只凭“3.3V通常能用”省去接口裕量；转换器带部分掉电保护，仍须验证两域上电顺序和欠压。ADC逻辑域则通过VDRIVE=3.3V接MCU，不混入这组5V DAC线。[电平转换器厂家资料](https://www.ti.com/product/SN74LVC8T245)

驱动OPA4197改用经过滤波的±15V供电，给±12V输出留约3V标称余量；不能用±12V供电后保证带载输出达到±12V。14路驱动加基准缓冲约用4片四运放。9.6比例可由10kΩ/96kΩ等匹配网络实现（96kΩ可由47kΩ+47kΩ+2kΩ串联），按实际网络校准；输出电流、温度、滤波压降和电源低限下的摆幅仍须台架验证。其典型短路电流不能当作每路保证的安全限流；负载电流主要由串联电阻、实际端口测量、TIA过载检测与全局断开共同约束。[OPA4197厂家资料](https://www.ti.com/product/OPA4197)

K_T使用非自保持DPDT信号继电器：一极连接激励，另一极接入该端口的高输入阻抗电压缓冲。去电时两极都断开。电压采样点位于串联电阻和继电器之后、仪器的线束端口处；它不是电极表面的四线Kelvin测量。1根线/1只顶针仍包含线束、接触和电极界面压降。继电器不按每个脉冲开合：先选好通道，训练/读取波形由DAC产生，减少机械抖动和磨损。

### 4. 下5路：独立电流接收与保护

每路路径：`电极/顶针 → 独立B线 → K_B常开 → OPA551反相端`；同相端接独立布线的模拟0V参考，反馈电阻把电流转换为电压。五个反相输入节点分开布线，五路输出分开测量，不共享反馈电阻。可同时读取五路，也可按实验掩码只接通部分接收端。

选OPA551作为首版TIA，原因是下端可能汇集多个上端的电流，需比普通微电流运放更大的承受能力；它是单位增益稳定器件，有SOIC/功率封装。200mA级器件能力不等于整机允许200mA，更不能据此省去散热、稳定性或过载检查。[OPA551厂家资料](https://www.ti.com/lit/gpn/OPA551)

每路反馈为永久串联的100Ω+900Ω+9kΩ+90kΩ；900Ω用两只1.8kΩ并联、9kΩ用两只18kΩ并联、90kΩ用两只180kΩ并联，可用常见阻值实现。3只继电器的常闭触点分别旁路后三段。去电时三段均旁路，默认最低增益100Ω；按累计插入得到四档，反馈直流通路始终存在。这样故障去电不会意外跳到最高增益：

| 档位 | 反馈电阻标称和Rf | 建议工作电流上限 | 固定±2.5V输出窗口对应的近似跳闸电流 |
|---|---:|---:|---:|
| R0：后三段全旁路 | 100Ω | ±20mA | ±25mA |
| R1：插入900Ω | 1kΩ | ±2mA | ±2.5mA |
| R2：再插入9kΩ | 10kΩ | ±200µA | ±250µA |
| R3：再插入90kΩ | 100kΩ | ±20µA | ±25µA |

上表不是把标称电阻当精密实测值：旁路接触电阻、容差和温漂均进入逐档校准。高电流反馈电阻至少0.5W，优先低温漂；每档配补偿电容Cf网络，可使用继电器另一极选择，永久电阻链不依赖触点导通才有反馈。Cf按样品/线束电容、反馈电阻及运放带宽设计并实测阶跃，不能只选一个电容后声明全量程稳定。

采样的是TIA输出电压；实际电流计算用 `I_B=(V_Bport−V_TIA)/Rf_cal`，正方向定义为材料流入仪器B端。这里Rf_cal须包含从B端口测点经闭合K_B、板内连线及反馈电阻到TIA输出的校准等效电阻；不能只填标称反馈电阻而忽略触点。同步测量B端电压能暴露虚地偏移或饱和。不可只记录TIA输出后把虚地永远假设为精确0V。

比较器改为5片LM339B，共20个比较单元：10个用于5路TIA双向窗口，8个用于±15V与±12V四条模拟轨的上下窗口，余2个保留。比较器供电5V_D、输出上拉3.3V；TIA电压先缩放为 `Vcmp=1.65+0.08×V_TIA`，比较1.45/1.85V即对应±2.5V输出窗口。±12.6V故障映射约0.642–2.658V，给5V比较器输入共模范围留余量；偏置/阈值由保持工作的保护参考产生，不能依赖已丢失的模拟轨。缩放约增加2片OPA4197，精确容差及单轨故障行为在原理图评审验证。双极电压不直接送到3.3V逻辑。

模拟±15V轨的电源良好窗口先建议绝对值14.5–16.5V，±12V轨先建议11.4–12.6V，均须按模块交叉调整、启动、稳压精度与温度复核。负电源检测先做正电压映射；5V/3.3V欠压由独立PGOOD/复位/默认禁能链覆盖，不能以MCU ADC轮询替代故障链。越窗后的继电器动作有延迟，不把这些阈值当作器件瞬态绝对最大值钳位。

故障输出有线汇入硬件锁存FAULT，不经过USB或PC。任一路越窗、过温或电源失常，直接禁止继电器供电并记录故障。继电器释放有毫秒延迟，首版断开目标≤10ms须实测；这不是微秒级电子限流器。[LM339B厂家资料](https://www.ti.com/product/LM339B)

低电流档的可靠性还受接点、板面污染、保护器件漏电影响。G6K手册的10µA/10mV低负载指标不是亚微安保证；因此本版不承诺nA精度。后续确需低于约10µA的可重复测量，应单独验证接点或改为经认证的低电平继电器/前端。

### 5. 同步采集：测什么、为什么选这些ADC

使用3片AD7606B，共24个16位同步输入，所有CONVST接同一硬件定时事件，各BUSY独立监视，SPI片选分开。AD7606B支持双极性范围及片内缓冲，封装为常规LQFP；本版选择它来降低±电压前端与同步实现的复杂度，不追求24位标称数字。[AD7606B厂家资料](https://www.analog.com/en/products/ad7606b.html)

| ADC | 8个通道的固定分配 |
|---|---|
| A0 | B01–B05的5路TIA输出；T01–T03端口电压 |
| A1 | T04–T11端口电压 |
| A2 | T12–T14端口电压；B01–B05端口电压 |

具体映射见 [channel_map.csv](channel_map.csv)。上端14路先经高阻缓冲，再用固定2:1精密衰减和抗混叠滤波进入ADC；默认ADC±10V量程对应仪器端口约±20V，±12V端口在ADC引脚约±6V。AD7606B只有±10/±5/±2.5V量程，不能把±12V信号直接输入后仍声称完整测得。下端端口电压可用±2.5V，TIA输出默认±5V。使用单一共享外部2.5V基准及厂家要求的去耦/驱动；不能把3片ADC的内部基准输出直接相连。

19路端口电压都先经OPA4197高阻缓冲（约5片四运放），统一用±15V供电，防止ADC或衰减网络改变弱导电样品的负载。上端2:1衰减采用10kΩ/10kΩ匹配网络，放在缓冲器之后；ADC约5MΩ输入阻抗使名义0.5比例略偏，必须把负载、滤波和器件误差纳入整条链校准，不能仅乘2当作高精度结果。14路满±12V时每条分压约0.6mA，电源预算包含该负载。各通道的输入滤波保持可比，初版分析有效带宽约100Hz；抗混叠滤波、同步孔径差和TIA换档后的相位差须用台架信号验证。滤波不会在软件中消除未采到的高频信息。

16位只是编码位数。例如±5V量程的理论码宽约152.6µV；经100Ω反馈换算约1.53µA/码。更高增益档码宽更细，但噪声、漏电和校准才决定实际准确度。

另设 **MUX506 + ADS1115** 慢监测：轮询14路串联电阻之前的实际驱动电压，另2路接0V/校验点；经缓冲与电平缩放后进入3.3V供电ADS1115。建议转换关系 `Vmon=1.65+0.08×Vdrive`，±12V正常输出对应约0.69–2.61V；±16.5V预算故障对应约0.33–2.97V；MUX506和OPA2197供电改为±15V；实际容差、3.3V供电低限、钳位与上电顺序需出图核对。[MUX506](https://www.ti.com/product/MUX506)、[ADS1115](https://www.ti.com/product/ADS1115)

慢监测每路目标约20次/s，逐点有自己的时间戳；不能把它插值成同步快采样。静态时可计算 `I_T≈(Vdrive_meas−V_Tport)/Rs_cal`，核查电流路径；它不足以给出快速脉冲下14路同步电流或精确总能量。五路B电流是实测同步量，14×5材料内部支路电流不是直接可观测量。

### 6. 电源、地和默认断开

外接稳压24V DC、建议2A容量的成品电源；PCB不引入市电。入口依次为保险丝、反接MOSFET、浪涌/TVS、滤波和可复位使能。

| 电源支路 | 主方案 |
|---|---|
| 驱动/电压缓冲/慢巡检 | Mean Well DKE15B-15（24V输入档，±15V输出）→分区LC/阻尼/本地去耦→±15V_A |
| TIA及其保护缩放 | 同一±15V源→L7812CV/L7912CV→±12V_TIA，独立分支布线 |
| ADC/DAC模拟5V | TPS5430先降至约6.5–7V，再由TLV76150得到5V_A |
| 数字/继电器5V | 第二路TPS5430得到5V_D/COIL，和模拟5V分开滤波布线 |
| MCU/逻辑3.3V | TLV76133等常规LDO，由5V_D转换，保留散热铜 |

DKE15B-15须核对最低负载、交叉调整率和温度降额，P6预留假负载；L78/L79均核对散热和各自引脚顺序，不能因都是TO-220便共用焊盘。按封装分配保守计：9片OPA4197（驱动/电压缓冲，36路）和1片OPA2197（2路）用±15V，2片OPA4197（8路保护缩放）及5片OPA551用±12V。典型静态折算原始每条±15V轨约81mA（38mA直供+43mA经稳压），再加上端分压最高8.4mA/加载电源轨以及先设20mA的试验电流预算，约110mA/轨作为初步运行预算。双轨按各≥200mA持续能力留裕量；这不是最大故障电流或精度保证，计入最大静态参数、继电器切换/启动、环境温度与LDO热后再定实值。±12V稳压器以43mA量级估算每只约0.13W压降热，实测仍必要。原厂依据：[DKE15](https://www.meanwell.com/Upload/PDF/DKE15/DKE15-SPEC.PDF)、[L78](https://www.st.com/resource/en/datasheet/l78.pdf)、[L79](https://www.st.com/resource/en/datasheet/l79.pdf)、[TPS5430](https://www.ti.com/product/TPS5430)、[TLV761](https://www.ti.com/product/TLV761)。

继电器用5V非自保持G6K-2F-Y系列，端口19只、反馈换档15只，共34只；具体5V后缀与焊盘在正式BOM核实。约105mW/线圈作预算，全开约3.57W，不装到夹具薄腔里。控制为5片SN74HC595（3.3V）加5片TPL7407L（7路NMOS阵列）提供40个控制位/35个线圈输出。选低压降MOS阵列，避免低压线圈的吸合裕量被Darlington压降吃掉；这两个驱动系列不是可不看引脚直接互换。[G6K资料](https://components.omron.com/us-en/products/relays/G6K)、[SN74HC595](https://www.ti.com/product/SN74HC595)、[TPL7407L](https://www.ti.com/product/TPL7407L)

硬件急停、TPS3431外部看门狗（先按约200ms失联超时）及FAULT锁存共同控制5V_COIL高边开关；急停/越窗后的继电器释放目标与200ms心跳检测超时是两项不同指标。默认关断、OE上拉、数据输入下拉，任何MCU复位都回到继电器断开。5V高边开关可采用分立P沟道MOSFET+驱动，作为本版主方案，按≥2A及散热核对；不是靠GPIO关闭数据线程。感性续流回5V_COIL并处理母线残余电压，实测它对释放时间的影响。模拟电源保持到端口断开完成，避免接收运放先掉电、样品仍连接；继电器焊死属于需检修的单点故障，V2不宣称安全认证或任意单故障安全。

AGND用连续参考面；数字回流、线圈回流和DC/DC大电流在各自区域走回电源入口，避免穿过TIA。跨板提供明确AGND参考及屏蔽端，屏蔽不作电极电流回路。USB直连时模拟地与PC地连通；双极DC/DC本身的隔离不等于整机与PC隔离。先单点接地、使用绝缘成品电源并避免第二个接地测量仪形成回路；若确需隔离USB，应重新核对高速传输和隔离电源，不在本版暗示已隔离。

### 7. 顶针板、连接器和走线

既有接口依据 `PCB_mechanical_only/interfaces.json` 和 `electrode_channels.csv`：上板14点为2×7、10mm间距，下板5点为1×5；板厚1.6mm。顶针参考Harwin P70-2100045R；厂家4.5mm名义工作高度，当前机械模型装配目标4.6mm并验收4.5–4.7mm。继续保留原尺寸链，不因电路架构改针高或板厚。[Harwin原厂页面](https://www.harwin.com/products/P70-2100045R)

上板顶针位于BOTTOM、下板顶针位于TOP；PCB坐标已经是统一世界坐标，不二次手动镜像。安装孔/长圆槽、后方支承禁布区保持原值；干侧普通元件高度限制3mm，连接器及配合插头需在33.5×9mm包络和18mm高度内重新核对。

接口类型选 **2.0mm间距、双排2×8、有极性键位/锁扣的信号连接器**：上板16位分配14路独立信号+2路屏蔽/机箱参考；下板相同外形，5路独立信号+2路屏蔽，其余NC。不得为“方便”把NC连到B端。该类型便于买成品线束，但具体料号、配合件和键位尺寸必须对照厂家图后冻结，当前不把通用IDC描述视为可生产封装。



接口尚有一项必须统一：原V3说明按上/下各20位记录逻辑预留，本电气提案提出2×8共16位。两者都未冻结实际连接器型号/焊盘，不能宣称已经兼容。这里的16位仅为候选；出图前须在不改变既有板形、孔位及包络的前提下选定真实连接器，再统一物理针号、线束及逻辑NC映射。不能直接把旧20位编号用于16位插头。

首版线束尽量≤20cm，离数字时钟/线圈回路远；上、下独立线束，P1/P2丝印通道和方向。顶针/电极开孔附近不铺接地铜，不把阻焊当防液密封；传感区优先清洁和可检查性。输入保护用限流、电源域适配的低漏电钳位及干侧屏蔽，选件需核对高温漏电；普通大TVS不直接挂在最高增益TIA节点。

GND针不会接到样品电极，单只顶针的2A厂家额定值也不是样品允许电流。现有1针/电极不能真正四线消除接触电阻，需通过清洁、装配压力/高度复核、短路夹具和已知电阻校准登记接触状态。

### 8. 时序、数据和软件边界

MCU选STM32F407VGT6：USB FS、SDIO、SPI、DMA、定时器和SWD即可满足本版速率；无须FPGA或双Arduino协调。192KiB SRAM中包括64KiB CCM，不能把CCM当DMA缓冲；布局按DMA可访问SRAM预算。[ST厂家资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f407vg.html)

先下发带校验的完整实验序列，再由MCU定时器执行DAC更新、ADC触发和事件编号；PC负责配置、显示、存储及分析。每个脉冲之前确认幅度限制、可换电阻ID/实测值、保守电流预检、继电器掩码、反馈档位、零点、电源和文件均就绪。换档必须先归零激励、断开端口、保持反馈保底、等待稳定后重连；每次变更留事件和原始数据，不静默删除尖峰。

记录细节见 [DATA_AND_FIRMWARE.md](DATA_AND_FIRMWARE.md)：快数据保留24路原始ADC码，事件记录14路实际下发码、掩码和档位，慢数据记录监测时间戳。PC与microSD可同时记录；掉线、溢出、CRC错误或SD写入失败按已选策略中止激励并保存故障，不继续默默丢数据。

首版不把前人采集脚本作为控制入口，不把其采样率和轮次编码自动迁移；它只帮助理解历史表格。也不宣称本版提供三电极恒电位控制、参考电极电位、完整EIS或19路任意源/汇互换。

### 9. 出原理图前与首板的检查

完整清单见 [VALIDATION.md](VALIDATION.md)。目前已给出模块职责、数据通道、主器件系列和功能接口的明确候选；以下留作明确出图输入：真实电极材料/厚度、样品电阻及电容范围、材料允许电压/电荷/温升、目标最小可辨电流、连接器料号/线长及预算。未取得这些实测值不阻止评审本框架，但不能以此文档直接下单整机通电。

本次完成范围为框架、选型、计算和记录规范。模拟环路稳定性、保护时间、热、噪声、接口方向及样品效果均没有实物验证；后续按单通道原型→5路→14+5整机验证推进。


---

## 附录C：可选电压及详细参数

来源：`electronics/architecture/T013-v2/SELECTABLE_VOLTAGE.md`。以下保留该版本完整正文。

## 可调电压、可选方案与暂定参数

本次用户要求“按照之前做过的暂时先设计，甚至可以变成可变的”。下面选定一个可实施的主框架，同时保留清楚的扩展边界。均为待原型验证的工程建议，非材料许可条件。

### 主方案与选项

| 选择 | 本版处理 | 原因和边界 |
|---|---|---|
| 只用继电器选择固定电源 | 留作历史对照 | 无法逐路连续改变电压，不能完整覆盖原流程的编码/序列激励 |
| **14路独立DAC，约−12～+12V连续可调** | **本版主方案** | 可固定、阶梯、正负脉冲；同一LDAC同步更新；继电器只选择接入/断开 |
| ±1/±5/±12V可选幅度限制 | 主方案内的软件配置 | 每路可设不同限制，默认±1V；不是只输出三个固定数，也不是硬件增益档 |
| 0～+12V单极性操作 | 主方案内的码值限制 | 禁止负请求并校验实际下发码；不改变双极供电，也不是独立硬件防反向电压 |
| 外接实验电阻 | 主方案内的停机可换模块 | 固定1kΩ限流始终保留，额外Rexp改变实验源阻抗；更换记录实测阻值/模块ID |
| 低压硬件增益切换 | 首版不装，作为精度扩展 | 若366µV/码的源设定粒度不够，再设计可切换放大倍率或更高分辨率DAC；需增加接点、校准和故障验证 |
| 5路B端也任意可调偏置 | 后续独立模块 | 本版5个TIA各自维持接近0V，不具备19路任意源/汇能力 |
| 输出高于±12V或低阻大电流 | 后续独立输出模块 | 不能仅改软件上限；必须重审运放电源、摆幅、功率、限流、采集及材料条件 |

可以给操作者提供0.1、0.2、0.5、1、3、6、9、12V快捷值及自定义输入，均受当前通道幅度限制约束。读取先从50–200mV候选起步，训练从0.2–1V候选起步；“硬件有±12V能力”不等于应从12V开始实验。

### 三种电压分别是什么

| 名称 | 暂定值 | 位置/含义 |
|---|---|---|
| 外部电源 | +24V DC，建议2A成品电源 | 进入P6，非直接加到材料 |
| 上端驱动/电压缓冲供电 | ±15V | 给OPA4197留输出摆幅余量；经分区滤波去耦 |
| 下端TIA/保护缩放供电 | ±12V | 由±15V经L7812/L7912取得；不是直接选择的激励幅度 |
| 驱动设定Vdrive | 约−12～+12V | 位于固定及实验串联电阻之前，可逐路变化 |
| 实测端口电压Vport | 随负载变化 | 位于电阻和接通继电器之后；仍包含线束/顶针/电极界面影响 |
| ADC输入 | 上端约Vport/2 | ±12V端口对应约±6V，默认用ADC±10V量程 |

例如Vdrive=12V、固定限流1kΩ、Rexp=0Ω、等效材料1kΩ且接收端约0V时，电流约6mA、材料侧端口约6V。不能把12V设定值作为材料实际承受电压；V2没有远端电压闭环补偿。

### 可直接用于后续出图的参数表

| 参数 | 暂定设计 |
|---|---|
| 驱动路径 | DAC8568IAPW×2，禁用内参考；共享外部2.5V参考、内部增益1，DAC约0～2.5V；1.25V仅作移位 |
| DAC数字接口 | SN74LVC8T245PWR，3.3V_D→5V_A，固定单向，OE默认禁能；ADC仍用3.3V逻辑域 |
| 输出移位比例 | OPA4197，Vdrive=9.6×(Vdac−1.25V)，±15V供电；14路独立 |
| DAC理想编码 | Vdrive=24×code/65536−12；零点32768；最高码约+11.999634V |
| 源设定码宽 | 约366.2µV/码；三个软件限幅档均相同，不宣称绝对精度 |
| 固定限流 | 每上端1kΩ，0.1%，低温漂，≥3W，不能被Rexp模块或跳线旁路 |
| 额外实验电阻 | 每上端停机可换0/100Ω/1kΩ/10kΩ起点；0Ω也保留固定1kΩ；模块功率按下述包络计算 |
| 14路上端电压采集 | OPA4197高阻缓冲→10k/10k匹配衰减→滤波→AD7606B；整链校准 |
| ADC上端默认量程 | ADC±10V，折算端口约±20V；端口理论码宽约610.4µV/码 |
| ADC上端低压量程选项 | ADC±2.5V折算端口约±5V，仅在幅度与过冲保证不超过此值时切换；不能在12V激励时使用 |
| B端5路工作量程 | ±20mA / ±2mA / ±200µA / ±20µA；反馈100/1k/10k/100kΩ；始终保留反馈 |
| B端故障窗口 | 各TIA输出±2.5V；新缩放1.65+0.08×Vtia，比较阈值1.45/1.85V |
| 总电流预检 | 保守上端电流界之和≤20mA，详见正文；含正负上端之间可能的电流 |
| 慢巡检 | MUX506+OPA2197供±15V，Vmon=1.65+0.08×Vdrive→3.3V ADS1115 |
| 默认采样/脉冲 | 24通道各1kS/s；短时5kS/s待实测；初版脉冲≥10ms |
| 默认失电状态 | 19个端口全部断开；TIA反馈回100Ω；无自动恢复继续实验 |

固定限流的故障热预算取33V跨单个1kΩ，P≈1.089W，选择≥3W留降额余量。这是一个明确计算包络，不是任意外部高压容错。Rexp在该模型下的功率为`33²×Rexp/(1000+Rexp)²`；Rexp=1kΩ时最大约0.2723W，可换电阻统一从≥1W、合适工作电压的器件起选，再检查环境温度和封装热。0Ω模块/接点按故障电流及耐压选，不按“1W零欧电阻”描述。实际故障持续时间、瞬态、器件电压等级及箱内热均须原型验证。

一个+12V上端与B端连接时，预检约12mA；两个+12V上端各1kΩ预算24mA，初始20mA策略拒绝。可以各加1kΩ实验电阻，使该组合的预算降到12mA。正负混合时采用Vlo/Vhi电流界预检，而不是简单把有正有负的电流相消。

### 序列配置应具有的可变项

每个步骤包含：通道掩码、每路目标电压、每路幅度限制/极性策略、持续时间、重复次数、B端接通掩码/反馈档位、稳定等待和READ/WRITE/REST标签。固定电压是一个持续步骤；可变电压是多个步骤或本地生成的有界波形。不得靠PC即时发USB包决定脉冲间隔。

更改幅度限制、极性策略、实验电阻或ADC量程时，先归零、断开，完成配置校验后重连。超限请求明确报错，不静默改值。所有实际DAC码、端口电压、电流、档位、事件时间和校准版本都保存，才能复查枝晶变化对应的实际条件。

厂家核对：[OPA4197供电/摆幅资料](https://www.ti.com/lit/ds/symlink/opa4197.pdf)、[DAC8568增益档](https://www.ti.com/lit/gpn/DAC8568)、[AD7606B量程/输入阻抗](https://www.analog.com/media/en/technical-documentation/data-sheets/ad7606b.pdf)、[MUX506双极供电](https://www.ti.com/product/MUX506)、[DKE15电源模块](https://www.meanwell.com/Upload/PDF/DKE15/DKE15-SPEC.PDF)。具体库存、所有无源件料号、器件后缀与封装图仍待出图BOM核实。


---

## 附录D：实验控制与记录规范

来源：`electronics/architecture/T013-v2/DATA_AND_FIRMWARE.md`。以下保留该版本完整正文。

## 实验控制与数据记录规范

### 1. 一次实验保留哪些文件

```text
<run_id>/
  metadata.json       实验、材料、器件、固件和校准信息
  sequence.json       已批准并实际下发的激励/读取/休息序列
  fast_000.bin        24路同步ADC原码；PC可另存无损压缩副本
  events.csv          脉冲、通道、档位、接触检查、故障与同步事件
  slow.csv            14路驱动电压巡检、温度、电源和缓存状态
  calibration.json    本次使用的增益、零点、反馈电阻及校准日期
  summary.csv         每个有效读取窗口的电流均值/波动/电荷等
  manifest.sha256     文件完成关闭后的大小与SHA256
```

原码是可追溯底层；换算值与摘要均标处理版本，不覆盖原码。图表仅按需生成，引用数据文件；不要每次生成含整段数据和重复JS库的巨大HTML。源数据压缩只用无损方法，不能把降采样曲线当原始记录。

### 2. 快采样固定帧（设计建议）

小端序、固定72字节：`seq:uint32`（4）+`tick_us:uint64`（8）+`event_id:uint32`（4）+`flags:uint32`（4）+`adc_code[24]:int16`（48）+`crc32:uint32`（4）。头部另记录版本、字节序、通道表SHA256、ADC量程、采样率和时间基准。

1k帧/s约72kB/s、259.2MB/h（十进制），5k帧/s约360kB/s、1.296GB/h；不是每通道再乘一次24。固件采用ADC共触发、分片选读取、DMA双缓冲及有界队列。3片ADC一次总384数据bit，在1kS/s时约0.384Mbit/s；加协议余量按≥2倍预算SPI带宽，不把ADC最高采样率当整机吞吐。

F407 DMA可访问SRAM最多按128KiB部分规划，CCM64KiB放控制状态/非DMA计算。快采样环形缓冲先预算96KiB，1k帧/s约1.37s、5k约0.27s；另须在剩余SRAM预算SPI/SDIO缓冲与栈。microSD必须预分配、块写、分卷（建议≤256MiB），实测最长写入延迟；超过缓存预算就安全中止激励、登记缺帧，不承诺任意卡永不丢帧。USB FS实际有效速率由固件和主机实测，不能只引用12Mbit/s总线值。

上述72字节帧定义：4+8+4+4+48+4=72。时间戳来自设备硬件计数器，定时器溢出扩展为64位；RTC/PC UTC仅用于跨文件对齐。记录设备计时频率、校时事件与时钟误差；不要按USB包到达时间估算脉冲宽度。

### 3. events 的必需字段

`run_id,event_id,tick_us,event_type,sequence_step,phase,top_enable_mask,bottom_enable_mask,dac_code_T01..T14,requested_drive_V_T01..T14,Rf_range_B01..B05,settle_blank_us,trigger_id,flags,reason`。

phase至少区分`CONTACT_CHECK/BASELINE/READ/WRITE/REST/CALIBRATION/FAULT`。开始、每次DAC更新、每次换档/端口变更、外部视频触发、停止都留记录。训练与读取的区别是序列参数和分析标签，不是猜测轮次编号。未接通通道标无效，不输出伪造0。软件复位、硬件跳闸、ADC越量程、参考电源异常、SD/USB/CRC错误均有独立标志。

若有摄像头，输出3.3V逻辑TRIG到相机/LED并登记编号；不把3.3V接口称为已兼容5V TTL或外部电压输入，必要时加缓冲/隔离。视频文件名、哈希、帧率与触发映射单独写metadata。

### 4. slow 的必需字段

`run_id,tick_us,source_id,channel,value,unit,raw_code,validity,range,calibration_id`。每个MUX读数使用本次转换完成/采样对应的时间戳，记录开关切换及稳定等待。1.65V偏置和0.08慢巡检缩放比经校准，不能把ADS1115的双极性数字编码当作引脚允许负电压。

Vdrive巡检目标每路约20S/s；电源、板温和样品附近NTC可用MCU ADC低速读，给出其精度等级。MUX后的ADS1115并不是14路同步ADC；从它推算的上端电流只用于稳态诊断，不用来积分快速脉冲总能量。

### 5. 物理量与分析边界

- `I_Bj=(V_Bj−V_TIAj)/Rf_cal_j`，使用同步测得电压与本次档位校准。
- 每个B端的`Q_Bj=∫I_Bj dt`，用真实时间间隔和有效性掩码；换档、缺帧、饱和区间单独登记，不跨缺口插值后称为精确电荷。
- 单上端激励、其他状态明确且回路已核对时，可用端口压差与对应B电流计算有效两端响应。多端同时驱动时，5个B电流通常是网络叠加响应，不等于70条内部支路电流。
- 本版没有14路高速源端电流；不能仅用5个B电流、DAC设定值就声称得到所有源的精确功率、总能量或KCL闭合。稳态慢巡检可以辅助检查明显的电流路径问题。
- 读窗口保留均值、标准差、分位数、基线差、峰值、有效样本数、时间、档位及标志；尖峰保留在原码中，摘要另设blank掩码并说明原因。
- 不把前人数据的效果或材料记忆性当作当前项目验证结果。分类/预测任务按独立实验或样品划分训练/验证，避免从同一连续记录切窗后随机拆分造成泄漏。

### 6. 状态机

`BOOT_SAFE → SELF_TEST → READY → ARMED → BASELINE → RUNNING → FINALIZE → READY`；任一状态都可进入`FAULT_LATCHED`，需显式人工复位且故障条件消除。外部心跳停、急停、电源故障直接硬件断开，不等待状态机。

ARMED前：文件可写、校准ID有效、V2衰减/驱动比例与幅度限制一致、实验电阻ID及实测值匹配、通道映射一致、所有B端先选最低增益、激励归零、反馈路径正常、掩码/电流预算检查通过。运行中增益调整先停激励并断开端口，不让ADC或PC临时决定未记录的量程。

初版上位机选Python 3 + pyserial（二进制USB CDC）+ numpy；原始存储由PC完成，microSD作可验证的第二记录。大数据分析可用HDF5或Parquet；选哪一种按采样数据模型再实现，不在此文档声称已部署数据库或采集软件。

### 7. V2可调电压必须额外记录的内容

- metadata：`architecture_version=T013-v2`、驱动±15V/接收±12V电源配置、固定驱动比例9.6、软件幅度限制（±1/±5/±12V）、是否允许负码/两极性、源固定限流及实验电阻的ID/实测值/额定功率、20mA预检阈值和预检算法版本。软件限幅不是独立硬件限压。
- calibration：逐路DAC码→驱动电压的斜率/零点/可用端点、19路端口电压的零点/增益、上14路缓冲后2:1衰减实测比例及其ADC负载、慢监测0.08比例/1.65V偏置、每路总Rs_cal、每档Rf_cal、电源测量与温度。不同架构版本不混用校准。
- events：`excitation_limit_V,polarity_policy,resistor_module_ids,preflight_current_bound_A,preflight_algorithm,adc_range_ids`，以及原有14路实际DAC码、请求电压、端口掩码与5路TIA档位。限幅/电阻/ADC量程改变均先归零并断开、再重做自检和文件事件；不得悄悄夹紧超限请求然后继续。
- fast帧依然72字节，不把配置重复塞入每帧；`event_id`链接当时生效的完整配置。上端ADC码先按当时ADC量程及校准衰减换算成端口电压，不能沿用V1未经衰减的比例。
- DAC目标编码：理想关系`Vdrive=24*code/65536−12`；零点码32768，满正码65535名义为11.999633789V。取码后重新检查实效电压在选定幅度限制内；真实校准关系取代理想式。上电默认±1V策略，须显式设置才可进入±5/±12V；这不等于材料已获准使用该幅度。
- 固定电压、阶梯、正负脉冲与训练/读取均以本地定时序列执行。序列JSON示例仅描述配置，不是已可运行固件，也不能绕过材料条件复核及原型验证。

- V2 DAC型号固定DAC8568IAPW，外参考2.5V、内部增益1；不沿用V1的C档/1.25V外参考配置。A档上电零码经移位后接近−12V，BOOT_SAFE须保持端口断开，完成电平转换OE/两片DAC配置，实际写中点码并巡检后才能ARMED。


---

## 附录E：电路/实物验证计划

来源：`electronics/architecture/T013-v2/VALIDATION.md`。以下保留该版本完整正文。

## 从框架到可用仪器的验证顺序

本次只完成文档、器件资料核对、通道/数据量/电阻数学检查；以下台架与实物项目均待执行，不把清单视为通过。

### 出原理图前

1. 复核样品/电极材质和厚度、接触压力/阻抗、允许的电压/电荷/温升及读写目标；取得大致阻抗和电容范围。
2. 冻结连接器厂家料号、配合件方向、线序、线长和体积；对照33.5×9mm、18mm净空及禁布区。
3. 对照订货后缀确认DAC复位状态、ADC基准接法/数字模式、OPA551稳定性/封装散热、继电器5V线圈与低负载能力，完成实际可购料清单。系列名不能代替已验证的焊盘。
4. 仿真/计算TIA各档Cf、线缆与样品等效电容的相位裕量、阶跃超调和恢复；验证上端源阻抗对目标实验是否可接受。
5. 核对参考、容差、噪声、保护漏电、ADC码宽和校准预算；给出有效分辨率目标，避免宣称16位绝对精度。

### 先做单路桌面原型

使用已知电阻和RC假样品，不先接未知材料。

- DAC/驱动零点、正负输出、线性、负载压降和实际端口电压；验证两片DAC共同LDAC的时序。
- TIA正负电流、每档增益/偏置/频响/满量程、接触电阻对低阻反馈的误差；记录校准证书或可追溯参考表。
- 输入从开路、短路到RC负载切换，确认无持续振荡，给出各档允许电容及稳定时间。
- 故障注入：断PC、停心跳、MCU复位、欠压、单轨丢失、TIA过量程、SD卡拔出/写满/延迟；测量实际端口断开时间。继电器焊死必须被检修流程发现，不宣称软件可解焊死。
- 检查急停、比较器FAULT锁存和继电器供电开关独立于固件；断开后样品不经电压监测回路被钳位或反灌。

### 扩展到5路及14+5

- 五路同时采集同一台架信号，实测幅度与时序差；三片ADC同触发不等于未经测量即可宣称零相位差。
- 上14路同时加载、反向激励和多种掩码，验证总电流预算、B端汇流、串扰、未选端漏电、换档故障与过温。
- 完整PCB机械验收：上板BOTTOM/下板TOP、逐通道通断、无B端共地、顶针高度/支承/密封/线束弯曲半径；低压假样品确认接触复现性。
- 闭箱热运行≥1小时，记录运放、线圈、DC/DC/LDO和样品附近温度；条件允许的升温上限由器件/材料规格确定。
- 至少1小时连续记录，核对序号/CRC、ADC BUSY、两份记录哈希和时钟。先验证1k帧/s，再验证5k短时及microSD最坏延迟。任何缺帧都可定位，不能把文件存在当作采集正确。

### 再接材料

先证明小信号读取本身不显著改变材料，再研究训练幅度与脉冲宽度。同步保存空白、已知电阻、重复装夹、温度/材料批次、读写顺序及无激励对照；这些是判断电学变化是否来自材料状态的必要实验信息。

当前框架的±12V、20mA预算和候选脉冲仅为工程能力建议，未证明适合具体电解质、电极或化学过程。完整EIS、参考电极恒电位、任意19路源/汇、电流闭环或更高功率应另立规格与验证任务。

### V2新增、尚未执行的台架项目

1. ±15V低限/最大负载/温度时的±12V输出摆幅及过冲，14路单独与同时组合；软件限幅、DAC端点和真实校准的码值边界。
2. 上端缓冲后的2:1衰减：±12V端口、±16.5V故障预算及各ADC量程下无截顶；整链增益/零点、滤波稳定及ADC5MΩ负载误差。低压ADC量程切换不改变衰减硬件。
3. 分别断开/过压±15V、±12V及5V/3.3V轨，验证保护参考、负轨电平映射与默认禁能；只通过数学映射不能当作故障注入通过。
4. TIA窗口新映射1.65+0.08V、1.45/1.85V阈值；慢监测±16.5V映射0.33–2.97V，验证容差、上电顺序和3.3V低限。
5. Rlimit固定1kΩ≥3W，按33V跨单电阻的1.089W预算并核对实际器件热降额；Rexp独立不可旁路Rlimit，0Ω/100Ω/1kΩ/10kΩ模块识别、功率/爬距/电压等级及停机更换流程。
6. 预检覆盖一个+12V、多个同号、正负混合、已连接0V上端、已断开端口、回流到上端及没有B端等情况；报告保守性。化学自发电势、残余电荷和有源外设另行定义边界。

当前提交的validation_record.json只记文档/数学/通道/源文件完整性检查，不含以上任何台架通过结论。

7. DAC A档/外参考2.5V/增益1的成组检查；两域上电、OE默认禁能、复位零码对应−12V的接入前拦截；电平转换信号门限和5V_DAC/3.3V_MCU时序裕量，禁止使用I2C自动双向小板代替推挽SPI接口。


---

## 附录F：原流程来源核对

来源：`docs/requirements/T013-SOURCE_REVIEW.md`。以下保留该版本完整正文。

## T013 原方案核对及本轮设计依据

2026-10-25。本文件区分实际取到的原资料、本轮用户要求和工程建议，避免把旧项目参数误记成当前项目已批准条件。

### 已取到的原附件

从历史对话“搭建平台设计方案”取回[实验流程(1)-原始附件.docx](实验流程(1)-原始附件.docx)，字节原样复制。其SHA256、来源对话ID及原文段落见[T013-source-evidence.json](T013-source-evidence.json)。该文件属于用户项目的原实验流程，与前人参考代码/数据的来源身份分别记录。没有上传整段聊天或临时预览目录。

原附件明确包含：

1. 单电极、固定电压，观察枝晶生成并测形变前后电阻。
2. 单电极、可变电压/序列信号，比较电压变化和外部电阻变化的影响。
3. 多电极、固定电压，比较空间分布和连接方向。
4. 多电极、编码电压，研究训练/验证和去电解质后的电阻分布。

文本列出75×25mm、厚1–10mm样品，以及5×5mm电极与锌/铜/石墨候选；实际材料与尺寸仍需复核。附件中的示意图曾画成上下均2×7，属于早期图示，后续V3明确上14、下5独立；本轮不据旧图把下端改成14路。已查看可提取PNG/JPEG，图中没有可确认的±12V数值规格。

### ±12V及选项的证据边界

| 资料/要求 | 实际可核实内容 | 本轮采用方式 |
|---|---|---|
| 原实验流程附件 | 有固定电压、变电压、编码、外部电阻试验；未写明确±12V额定值 | 设计逐路DAC、序列执行、实际端口记录及可换实验电阻 |
| 历史可读取的复制前人方案 | 有16+5、6/9/15V固定电源、可换实验电阻等参考讨论 | 只用作功能参考，不照抄电压、通道或限流参数 |
| 原T013-v1提案 | 驱动设定±5V、模拟供电±12V | 保留历史版本；不能把其中±12V供电解释成已具备±12V激励 |
| 本轮用户原话 | “好像是+_12v什么的，还有可选的……暂时先设计，甚至可以变成可变的” | 在用户授权范围内暂定目标为−12～+12V连续可调，并保留软件幅度限制选项 |
| V3当前机械/通道文件 | 上14、下5独立及顶针接口 | 不改变通道、板厚、顶针和机械原件 |

历史ChatGPT回复部分仍只显示引用占位，未完整取得当时±12V和所有可选项的原文。因此不能宣称已完整恢复该旧方案；V2是基于已核实流程、本轮用户意图及现有V3重新明确的暂定架构。以后找到确切旧规格，应逐项比对并通过新决策替代，不能直接覆盖历史记录。

### 本轮具体修订

- 六板职责和主芯片系列保留，14路驱动改为固定9.6比例、±15V供电，目标输出约±12V；TIA及保护缩放保留±12V分支。
- 上端ADC增加缓冲后2:1衰减，慢巡检/比较器缩放改为0.08；电源窗口和限流电阻热预算随之复核。
- 软件可选±1/±5/±12V幅度限制，默认低压；附加实验电阻停机可换，固定限流不旁路。
- 19路电极仍分别控制，B端不是任意可变偏置；源设定不等于材料实测电压，也没有高压下解除20mA初始预算。
- 只是架构、数据接口与验证要求，尚无原理图、布线、固件、制造或通电验证。材料允许条件仍须实验确定。

当前提案见[完整V2框架](../../electronics/architecture/T013-v2/README.md)，关键参数见[可选方案表](../../electronics/architecture/T013-v2/SELECTABLE_VOLTAGE.md)。


---

## 附录G：完整器件选择表

来源：`electronics/architecture/T013-v2/component_selection.csv`。

```csv
function,selected_series_or_part,budget_quantity,preferred_package,selection_notes,manufacturer_source,status
MCU,STM32F407VGT6,1,LQFP-100,USB/SDIO/SPI/DMA/timers; no internal ADC substitution,https://www.st.com/en/microcontrollers-microprocessors/stm32f407vg.html,architecture_selection_not_production_BOM
DAC,DAC8568IAPW,2,TSSOP-16,A grade gain1;external2.5V;TSSOP16 LDAC;14 active+2 self-test;reset zero DAC code maps to-12V drive;ports stay off,https://www.ti.com/lit/gpn/DAC8568,architecture_selection_not_production_BOM
Reference,REF5025,1,SOIC-8,2.5V shared reference; buffer 1.25V for DAC/reference shift,https://www.ti.com/product/REF5025,architecture_selection_not_production_BOM
Drive/sense/protection op amps,OPA4197,11,SOIC-14,9 quad packages +/-15V drive/sense;2 quad +/-12V fault scaling;fixed drive gain9.6,https://www.ti.com/product/OPA4197,architecture_selection_not_production_BOM
Slow monitor op amp,OPA2197,1,SOIC-8,+/-15V; Vmon=1.65+0.08*Vdrive; buffer/level-shift;calibrate,https://www.ti.com/lit/ds/symlink/opa4197.pdf,architecture_selection_not_production_BOM
Bottom TIA,OPA551,5,SOIC-8 or TO-263,One per B port; heat/stability to be verified,https://www.ti.com/lit/gpn/OPA551,architecture_selection_not_production_BOM
Fast simultaneous ADC,AD7606B,3,LQFP-64,24 channels; common CONVST; separate BUSY/CS;top14 buffered then fixed2:1 attenuation;ADC range+/-10V,https://www.analog.com/en/products/ad7606b.html,architecture_selection_not_production_BOM
Slow monitor MUX,MUX506,1,TSSOP-28,16:1 buffered drive-monitor only; not pulse acquisition;+/-15V supply,https://www.ti.com/product/MUX506,architecture_selection_not_production_BOM
Slow ADC,ADS1115,1,VSSOP-10,3.3V supply; scaled nonnegative inputs; per-sample timestamps,https://www.ti.com/product/ADS1115,architecture_selection_not_production_BOM
Signal and feedback relay,G6K-2F-Y 5V non-latching,34,SMT relay,19 force+sense disconnect;15 NC feedback bypass; suffix/footprint pending,https://components.omron.com/us-en/products/relays/G6K,architecture_selection_not_production_BOM
Relay logic,SN74HC595,5,SOIC-16,3.3V supply; OE defaults disabled;40 control bits,https://www.ti.com/product/SN74HC595,architecture_selection_not_production_BOM
Relay driver,TPL7407L,5,SOIC-16,35 low-side outputs; return clamps to coil supply,https://www.ti.com/product/TPL7407L,architecture_selection_not_production_BOM
Protection comparator,LM339B,5,SOIC-14,20 comparators;10 TIA;8 analog rail windows;2 spare;5V_D supply;3.3V pullups,https://www.ti.com/product/LM339B,architecture_selection_not_production_BOM
External watchdog,TPS3431,1,VSON-8,Approximately200ms heartbeat timeout; reflow assembly exception,https://www.ti.com/product/TPS3431,architecture_selection_not_production_BOM
Bipolar DC/DC,DKE15B-15,1,Through-hole module,24V input class; +/-15V;minimum load/thermal derating;filtered +/-15V drive/sense;branch to +/-12V TIA,https://www.meanwell.com/Upload/PDF/DKE15/DKE15-SPEC.PDF,architecture_selection_not_production_BOM
Positive regulator,L7812CV,1,TO-220,+12V; heat and input margin;TIA/protection only;upper drivers use filtered raw+/-15V,https://www.st.com/resource/en/datasheet/l78.pdf,architecture_selection_not_production_BOM
Negative regulator,L7912CV,1,TO-220,-12V; pinout differs from positive regulator;TIA/protection only;upper drivers use filtered raw+/-15V,https://www.st.com/resource/en/datasheet/l79.pdf,architecture_selection_not_production_BOM
Buck regulator,TPS5430,2,SO PowerPAD,Separate analog pre-reg and digital/coil rails,https://www.ti.com/product/TPS5430,architecture_selection_not_production_BOM
Analog5V LDO,TLV76150,1,SOT-223,From6.5-7V pre-reg; not directly from24V,https://www.ti.com/product/TLV761,architecture_selection_not_production_BOM
Digital3.3V LDO,TLV76133,1,SOT-223,MCU/logic rail;heat review,https://www.ti.com/product/TLV761,architecture_selection_not_production_BOM
Pogo,P70-2100045R,19,SMT with peg,Mechanical reference retained;4.6mm assembly target,https://www.harwin.com/products/P70-2100045R,architecture_selection_not_production_BOM
Fixed source limiter,1k ohm 0.1% >=3W low-TCR resistor,14,Axial power resistor,Fixed cannot bypass;33V fault model1.089W;thermal derating and voltage rating pending,passive_specification_final_vendor_part_pending,architecture_selection_not_production_BOM
Experimental series resistor module,0/100/1k/10k ohm offline selectable,14,Keyed insulated module,One per top port;not a safety limiter replacement;record ID/calibrated resistance;no live switching,passive_specification_final_vendor_part_pending,architecture_selection_not_production_BOM
Top voltage attenuator,10k/10k matched resistor pair,14,0805/1206 or resistor network,After high-Z buffer;nominal1/2;include ADC5Mohm loading and filters in calibration,passive_specification_final_vendor_part_pending,architecture_selection_not_production_BOM
Drive gain network,10k/96k matched network,14,0805/1206 or resistor network,9.6 difference gain;96k may use47k+47k+2k;0.05% matching/low TCR;verify actual topology,passive_specification_final_vendor_part_pending,architecture_selection_not_production_BOM
NTC sensing,10k NTC characterized curve,3,0805 or insulated probe,Sample vicinity/drive board/TIA board;record temperature;derive trip thresholds from materials/thermal test,passive_specification_final_vendor_part_pending,architecture_selection_not_production_BOM
DAC digital level translator,SN74LVC8T245PWR,1,TSSOP-24,A=3.3V_D;B=5V_A;fixed AtoB;OE default disabled;7 control lines;partial power-down protection,https://www.ti.com/product/SN74LVC8T245,architecture_selection_not_production_BOM
```

## 附录H：完整24路通道表

来源：`electronics/architecture/T013-v2/channel_map.csv`。

```csv
adc,adc_channel_1based,frame_index_0based,signal,raw_unit,engineering_unit,default_range_V,buffer,derived_quantity,nominal_port_to_adc_gain,default_equivalent_port_fullscale_V
A0,1,0,VTIA_B01,ADC_code,V,5,OPA551_TIA,I_B=(VPORT_B-VTIA_B)/Rf_cal,1,5
A0,2,1,VTIA_B02,ADC_code,V,5,OPA551_TIA,I_B=(VPORT_B-VTIA_B)/Rf_cal,1,5
A0,3,2,VTIA_B03,ADC_code,V,5,OPA551_TIA,I_B=(VPORT_B-VTIA_B)/Rf_cal,1,5
A0,4,3,VTIA_B04,ADC_code,V,5,OPA551_TIA,I_B=(VPORT_B-VTIA_B)/Rf_cal,1,5
A0,5,4,VTIA_B05,ADC_code,V,5,OPA551_TIA,I_B=(VPORT_B-VTIA_B)/Rf_cal,1,5
A0,6,5,VPORT_T01,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A0,7,6,VPORT_T02,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A0,8,7,VPORT_T03,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,1,8,VPORT_T04,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,2,9,VPORT_T05,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,3,10,VPORT_T06,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,4,11,VPORT_T07,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,5,12,VPORT_T08,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,6,13,VPORT_T09,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,7,14,VPORT_T10,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A1,8,15,VPORT_T11,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A2,1,16,VPORT_T12,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A2,2,17,VPORT_T13,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A2,3,18,VPORT_T14,ADC_code,V,10,OPA4197_+/-15V_then_2to1_attenuator,VPORT=calibrated_inverse_buffer_divider_ADC_chain; not_electrode_surface_potential,0.5,20
A2,4,19,VPORT_B01,ADC_code,V,2.5,OPA4197_voltage_buffer,port_voltage_not_electrode_surface_potential,1,2.5
A2,5,20,VPORT_B02,ADC_code,V,2.5,OPA4197_voltage_buffer,port_voltage_not_electrode_surface_potential,1,2.5
A2,6,21,VPORT_B03,ADC_code,V,2.5,OPA4197_voltage_buffer,port_voltage_not_electrode_surface_potential,1,2.5
A2,7,22,VPORT_B04,ADC_code,V,2.5,OPA4197_voltage_buffer,port_voltage_not_electrode_surface_potential,1,2.5
A2,8,23,VPORT_B05,ADC_code,V,2.5,OPA4197_voltage_buffer,port_voltage_not_electrode_surface_potential,1,2.5
```

## 附录I：已执行的V2检查及未执行的实物验证

来源：`electronics/architecture/T013-v2/validation_record.json`。

```json
{
  "task": "T013",
  "architecture": "T013-v2",
  "result": "PASS_document_math_and_integrity_checks_only",
  "source_attachment_bytes": 764860,
  "source_attachment_sha256": "3c3d0b8271cf712ee39858528738bae26fc73f6929bab9a70cb0f0ea7ab56106",
  "electrical_checks": [
    "24 unique ADC channels;top14 gain0.5;B5voltages+5TIA",
    "27 component groups;34 relays<=35 outputs;18<=20 comparators",
    "DAC9.6 transfer;65536 codes exhaustively checked against each ideal limit",
    "top12V->6V ADC;16.5V fault budget->8.25V below10V nominal measurement range",
    "slow monitor fault0.33..2.97V;TIA threshold mapping+/-2.5V",
    "33V across1k=1.089W<3W;feedback chain100/1k/10k/100k",
    "72-byte frame;259.2MB/h normal;1.296GB/h burst"
  ],
  "ideal_software_limit_code_boundaries": [
    {
      "limit_abs_V": 1,
      "code_low": 30038,
      "code_high": 35498,
      "nominal_min_V": -0.999755859375,
      "nominal_max_V": 0.999755859375
    },
    {
      "limit_abs_V": 5,
      "code_low": 19115,
      "code_high": 46421,
      "nominal_min_V": -4.9998779296875,
      "nominal_max_V": 4.9998779296875
    },
    {
      "limit_abs_V": 12,
      "code_low": 0,
      "code_high": 65535,
      "nominal_min_V": -12.0,
      "nominal_max_V": 11.9996337890625
    }
  ],
  "preflight_math_examples": [
    {
      "case": "one+12",
      "current_bound_A": 0.012,
      "passes_initial_budget": true
    },
    {
      "case": "two+12",
      "current_bound_A": 0.024,
      "passes_initial_budget": false
    },
    {
      "case": "two+12_extra1k",
      "current_bound_A": 0.012,
      "passes_initial_budget": true
    },
    {
      "case": "opposite12",
      "current_bound_A": 0.048,
      "passes_initial_budget": false
    },
    {
      "case": "opposite12_extra10k",
      "current_bound_A": 0.004363636363636364,
      "passes_initial_budget": true
    },
    {
      "case": "+12_and_connected0",
      "current_bound_A": 0.024,
      "passes_initial_budget": false
    },
    {
      "case": "all_disconnected",
      "current_bound_A": 0,
      "passes_initial_budget": true
    },
    {
      "case": "14_same+1",
      "current_bound_A": 0.014,
      "passes_initial_budget": true
    },
    {
      "case": "14_same+12",
      "current_bound_A": 0.168,
      "passes_initial_budget": false
    }
  ],
  "integrity_commands": [
    {
      "command": "py -3 scripts/project.py verify",
      "result": "PASS: 49 original V3 files unchanged."
    },
    {
      "command": "py -3 scripts/verify_imports.py",
      "result": "PASS: 263 matched; 466 local-data entries excluded by default; 0 errors."
    }
  ],
  "preserved_paths": [
    "electronics/architecture/T013-v1",
    "data/summaries/T013-v1",
    "software/legacy",
    "software/analysis",
    "source",
    "STL_mm",
    "PCB_mechanical_only",
    "mechanical/archive"
  ],
  "prior_full_raw_data_integrity": "729 items passed in previous T013-v1 validation;not unnecessarily rehashed this revision",
  "visual_review": "V2 framework PNG inspected;source attachment readable figures inspected",
  "physical_validation": "NOT PERFORMED: no schematic,PCB,firmware,simulation,bench,thermal,or sample test"
}
```

## 附录J：现有上下顶针板机械接口

来源：`PCB_mechanical_only/interfaces.json`。

```json
[
  {
    "side": "BOTTOM",
    "outline_mm": [
      [
        -45,
        -22
      ],
      [
        45,
        -22
      ],
      [
        45,
        42
      ],
      [
        10,
        42
      ],
      [
        10,
        26
      ],
      [
        -45,
        26
      ]
    ],
    "thickness_mm": 1.6,
    "pogo_face": "TOP",
    "pogo_centres_mm": [
      [
        -20,
        0
      ],
      [
        -10,
        0
      ],
      [
        0,
        0
      ],
      [
        10,
        0
      ],
      [
        20,
        0
      ]
    ],
    "mount_holes_mm": [
      [
        -40,
        -17
      ],
      [
        -40,
        20
      ],
      [
        40,
        -17
      ],
      [
        40,
        20
      ]
    ],
    "round_hole_mm": 3.2,
    "slot_at_mm": [
      40,
      -17
    ],
    "slot_size_mm": [
      4.2,
      3.2
    ],
    "pin_hole_mm": 1.0,
    "pin_solder_pad_mm": 2.64,
    "connector_centre_mm": [
      27.5,
      34
    ],
    "connector_combined_height_limit_mm": 18,
    "backing_rail_keepouts": {
      "x_range_mm": [
        -35,
        35
      ],
      "centres_y_mm": [
        -8,
        8
      ],
      "strip_width_mm": 2.5
    },
    "dry_side_components_height_limit_mm": 3.0
  },
  {
    "side": "TOP",
    "outline_mm": [
      [
        -45,
        -22
      ],
      [
        45,
        -22
      ],
      [
        45,
        26
      ],
      [
        -10,
        26
      ],
      [
        -10,
        42
      ],
      [
        -45,
        42
      ]
    ],
    "thickness_mm": 1.6,
    "pogo_face": "BOTTOM",
    "pogo_centres_mm": [
      [
        -30,
        -5
      ],
      [
        -20,
        -5
      ],
      [
        -10,
        -5
      ],
      [
        0,
        -5
      ],
      [
        10,
        -5
      ],
      [
        20,
        -5
      ],
      [
        30,
        -5
      ],
      [
        -30,
        5
      ],
      [
        -20,
        5
      ],
      [
        -10,
        5
      ],
      [
        0,
        5
      ],
      [
        10,
        5
      ],
      [
        20,
        5
      ],
      [
        30,
        5
      ]
    ],
    "mount_holes_mm": [
      [
        -40,
        -17
      ],
      [
        -40,
        20
      ],
      [
        40,
        -17
      ],
      [
        40,
        20
      ]
    ],
    "round_hole_mm": 3.2,
    "slot_at_mm": [
      40,
      -17
    ],
    "slot_size_mm": [
      4.2,
      3.2
    ],
    "pin_hole_mm": 1.0,
    "pin_solder_pad_mm": 2.64,
    "connector_centre_mm": [
      -27.5,
      34
    ],
    "connector_combined_height_limit_mm": 18,
    "backing_rail_keepouts": {
      "x_range_mm": [
        -35,
        35
      ],
      "centres_y_mm": [
        -12,
        0,
        12
      ],
      "strip_width_mm": 2.5
    },
    "dry_side_components_height_limit_mm": 3.0
  }
]```
