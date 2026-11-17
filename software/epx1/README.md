# EPX1 四实验工作台

工作台适配 XIAO SAMD21 Plus 三板平台。设备连接页负责串口和模拟模式，四个子页面共用 EPX1 串口协议。此目录交付网页、电脑端软件和 EPX1 主控程序。
硬件工程、原理图、PCB 源码、网表和 BOM 见 [SAMD21 三板硬件定稿](../../electronics/releases/2026-11-10-samd21-three-board-final/README.md)。

## 在 Windows 启动

安装含 Tcl/Tk 的 Python 3.12，在本目录运行以下命令，再双击「打开四实验工作台.cmd」。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r host/requirements.txt
```

网页地址为 [http://127.0.0.1:8766/](http://127.0.0.1:8766/)。可先连接模拟设备。实板选择 USB 串口后，主控应显示 EPX1。
每轮激励从网页发起，首段还需按住模块 USER/BOOT 按钮至少 0.25 秒。查看和导出记录不需要连接实板。

## 管理实验记录

实验记录页支持按样品、批次、日期搜索，也可按实验种类和数据来源筛选。

- 用每行复选框选择记录，或用「全选筛选结果」选中所有匹配页。切换筛选时，选中的其他记录仍计入已选数量。
- 「批量下载 CSV」支持用系统文件夹选择窗口或输入已有目录的完整路径，将所选记录的全部 CSV 平铺写入目标目录。文件名为 `实验类型目录__运行目录__原CSV名.csv`。嵌套 CSV 的相对路径用 `__` 拼接。同名文件保留，重复导出的文件追加 `__2`、`__3` 等序号。
- 「批量删除」在确认后删除所选运行目录及里面的所有文件。正在运行的实验不可删除或批量导出。

## 固件编译和烧录

固件为 COM10 上已烧录并通过闪存校验的 EPX1 版本。它接受 2–12 V 设定，保留原来的 12/255 板载 RGB 亮度和约 16 秒渐变周期。

- [固件源码和板端协议](firmware/pnn_experiments/README.md)
- [可直接烧录的固件](firmware/prebuilt/pnn_experiments.ino.bin)与 [SHA-256 校验值](firmware/prebuilt/SHA256SUMS.txt)

在具备 Arduino CLI 的电脑上安装板卡和 NeoPixel 库。关闭网页的串口连接，将下例 COM10 换成实际端口再烧录。

```powershell
$index = 'https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json'
arduino-cli core update-index --additional-urls $index
arduino-cli core install Seeeduino:samd@1.8.6 --additional-urls $index
arduino-cli lib install 'Adafruit NeoPixel@1.15.5'
$fqbn = 'Seeeduino:samd:seeed_XIAO_m0_plus:usbstack=arduino,debug=off,sercom4=include,txrxled=off'
arduino-cli upload --fqbn $fqbn --port COM10 --input-file firmware/prebuilt/pnn_experiments.ino.bin --verify
```

重新编译可运行 `arduino-cli compile --fqbn $fqbn firmware/pnn_experiments`。已读回主控就绪和路由关断状态，带负载的 2 V 与 12 V 端点仍需实测。

## 验证

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_experiments.py -v
```

测试使用临时模拟目录。正常实验文件位于 `outputs/experiment_runs/`。
