# EPX1 四实验工作台

工作台适配 XIAO SAMD21 Plus 三板平台。设备连接页负责串口和模拟模式，四个子页面共用 EPX1 串口协议。此目录交付网页、电脑端软件和 EPX1 主控程序。
硬件工程、原理图、PCB 源码、网表和 BOM 见 [SAMD21 三板硬件定稿](../../electronics/releases/2026-11-10-samd21-three-board-final/README.md)。

拿到样品后，按 [四实验完整计划](拿到样品后_四实验完整计划.md) 完成收样、台架检查、统一读出、对照分组和四类实验。本文配套版本为 2026-11-28。

## 在 Windows 启动

安装含 Tcl/Tk 的 Python 3.12，在本目录运行以下命令，再双击「打开四实验工作台.cmd」。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r host/requirements.txt
```

网页地址为 [http://127.0.0.1:8766/](http://127.0.0.1:8766/)。可先连接模拟设备。实板选择 USB 串口后，主控应显示 EPX1。
每轮激励从网页发起，首段还需按住模块 USER/BOOT 按钮至少 0.25 秒。查看和导出记录不需要连接实板。

更新文件后先关闭旧启动窗口，再双击启动器加载新版 Python 服务。桌面端左侧是配置、实验参数和计划预览，右侧集中样品、批次与启动按钮。「管理配置与文件」支持导入、导出和命名管理，每个实验独立保存个人配置。

实验四可以分别设置前测、训练和最终后测轮数。以前测 `0`、训练 `3`、最终后测 `2` 为例，计划先训练三轮，再读出两轮。也可以在指定训练轮后插入读出。轮后读出按训练轮号记录，旧配方继续按原先的图案顺序执行。实验三支持固定随机种子的 70 对扫描。

## 管理实验记录

实验记录页支持按样品、批次、日期搜索，也可按实验种类和数据来源筛选。

- 用每行复选框选择记录，或用「全选筛选结果」选中所有匹配页。切换筛选时，选中的其他记录仍计入已选数量。
- 「批量下载 CSV」支持用系统文件夹选择窗口或输入已有目录的完整路径，将所选记录的全部 CSV 平铺写入目标目录。文件名为 `实验类型目录__运行目录__原CSV名.csv`。嵌套 CSV 的相对路径用 `__` 拼接。同名文件保留，重复导出的文件追加 `__2`、`__3` 等序号。
- 「批量删除」在确认后删除所选运行目录及里面的所有文件。正在运行的实验不可删除或批量导出。

## 固件编译和烧录

EPX1 接受 2–9 V 设定，采用有界调压，最高上冲保护为 9.5 V。板载 RGB 亮度上限仍为 12/255，渐变周期约 16 秒。此包的镜像通过编译、校验和软件模拟流程，实板验收应使用已知负载。

- [固件源码和板端协议](firmware/pnn_experiments/README.md)
- [可直接烧录的固件](firmware/prebuilt/pnn_experiments.ino.bin)、[SHA-256 校验值](firmware/prebuilt/SHA256SUMS.txt)和[构建信息](firmware/prebuilt/build.json)

在具备 Arduino CLI 的电脑上安装板卡和 NeoPixel 库。隔离激励电源，断开网页串口连接，将下例 COM10 换成主控实际端口。烧录会取代主控当前的应用程序。

```powershell
$index = 'https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json'
arduino-cli core update-index --additional-urls $index
arduino-cli core install Seeeduino:samd@1.8.6 --additional-urls $index
arduino-cli lib install 'Adafruit NeoPixel@1.15.5'
$fqbn = 'Seeeduino:samd:seeed_XIAO_m0_plus:usbstack=arduino,debug=off,sercom4=include,txrxled=off'
arduino-cli upload --fqbn $fqbn --port COM10 --input-file firmware/prebuilt/pnn_experiments.ino.bin --verify
```

重新编译可运行 `arduino-cli compile --fqbn $fqbn firmware/pnn_experiments`。烧录后先检查设备就绪和关断状态，随后核对拟用档位、通断和已知负载读数。旧版上报 12 V 上限的 EPX1 和 FXT1 测试板固件均需要换成配套 EPX1 后才能连接新版工作台。

## 验证

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_experiment*.py' -v
```

测试使用临时模拟目录。正常实验文件位于 `outputs/experiment_runs/`。
