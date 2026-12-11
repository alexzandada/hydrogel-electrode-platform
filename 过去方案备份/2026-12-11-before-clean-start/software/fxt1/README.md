# FXT1 电阻测试板工作台

适用 XIAO SAMD21 Plus 与 2026-11-18 工程中的 14 路、83 只 1 kΩ 并联电阻测试板。网页在本机运行，用 USB 串口连接主控，默认网址为 [http://127.0.0.1:8769/](http://127.0.0.1:8769/)。

| 内容 | 入口 |
| --- | --- |
| 桌面网页、Python 后端、串口与模拟 | [host/](host/) |
| 上次确认的交叉接线和默认跳帽配置 | [交叉接线](host/fixture_wiring.json) · [恢复默认跳帽配置](configs/fixture_wiring.default.json) |
| 当前 FXT1 固件源码和共享驱动 | [firmware/pnn_fixture/](firmware/pnn_fixture/) |
| 可烧录镜像和 SHA-256 | [firmware/prebuilt/](firmware/prebuilt/) |
| 11 月 20 日已上板镜像对应的源码 | [firmware/archive/bench-20261120/](firmware/archive/bench-20261120/) |
| Windows 启动、编译、烧录及测试 | [网页启动](打开测试板网页.cmd) · [烧录入口](烧录测试板固件.cmd) · [工具脚本](tools/) · [tests/](tests/) |

SAMD21 三板和原电阻测试板的设计、接线及生产资料见[硬件入口](../../electronics/README.md)。仿水凝胶的 200 Ω 方案需按其电阻功率和接线另行评估，本包的名义负载模型采用原 83 只 1 kΩ 电阻。

## Windows 启动

安装 Python 3.12。在本目录的 PowerShell 初始化一次：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r host/requirements.txt
```

双击「打开测试板网页.cmd」。可先在页面打开离线模拟，核对点测、扫描、电压列表与输出文件。连接实板时选择实际串口，检查设备显示 FXT1、已就绪且路由全关。

## 接线与运行

- T01～T14 为激励端，T15～T19 对应 CH0～CH4，五路回流独立。原板各激励端的并联电阻数量依次为 `2,1,3,4,3,7,6,7,6,6,10,10,9,9`，改板后应重新核对模型。
- 启动自动读取 [当前配置](host/fixture_wiring.json)。该配置记录 2026-11-20 确认的 T04/T09/T14 → T19（CH4）、T10 → T18（CH3）交叉接线。首次运行先对照实物，不按日期推断当前接法。
- 实物恢复默认跳帽后，将 [默认配置](configs/fixture_wiring.default.json) 复制到 `host/fixture_wiring.json`，然后重启网页服务。验证完单路再运行多路测试。网页用当前映射计算名义电流和计划负载，固件还会检查默认映射的计划边界和实测码差。
- 网页支持手动点测、14 路扫描、五组扫描、奇偶和全开组合、任意 1～12 档电压核对。目标 **3–9 V**，最高上冲保护 **9.5 V**。计划上限为每回流通道 **100 mA**、总计 **450 mA**。当页面拒绝负载计划时，调整电极或电压后重新校验。
- 下一段在关断确认后开始。普通步骤通电 1 s 后先清路由，再调低公共 VEXC 目标，等待约 0.5 s 后禁用激励，等待放电并确认完成。按网页停止或主控 USER 键可中止测试。电流显示为扣关断基线后的名义换算。

记录默认保存在 `outputs/fixture_tests/`。每轮生成 `plan.json`、`samples.csv`、`raw.pnn` 和 `summary.json`，以 `SIM`、`USB` 区分来源。摘要记录目标与实测电压、有效采样、五路响应和降压放电耗时。

## 编译和烧录

安装 Arduino CLI 并加入 PATH，使用 Seeeduino SAMD 1.8.6 和 Adafruit NeoPixel 1.15.5。已有配置的电脑也可以将可执行文件和配置分别传给 `-ArduinoCli`、`-ConfigFile`。

```powershell
$index = 'https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json'
arduino-cli core update-index --additional-urls $index
arduino-cli core install Seeeduino:samd@1.8.6 --additional-urls $index
arduino-cli lib install 'Adafruit NeoPixel@1.15.5'
powershell -NoProfile -ExecutionPolicy Bypass -File tools/fixture_firmware.ps1 -Action Build
```

编译脚本启用 `PNN_FIXTURE_TEST=1`，将结果输出到 `outputs/firmware_build/` 并打印 SHA-256。固件镜像用途如下：

| 镜像 | 验证状态 |
| --- | --- |
| `firmware/prebuilt/pnn_fixture.ino.bin` | 由本包当前源码重编校验，发布时通过模拟及原生检查。实板需按当前接线验证。 |
| `firmware/prebuilt/pnn_fixture-bench-20261120.ino.bin` | 保留 11 月 20 日经过烧录和电阻台架验证的镜像，适合复核当时的测试条件。 |

隔离激励电源、断开网页串口后，双击「烧录测试板固件.cmd」。脚本默认使用当前镜像，只在识别到唯一合适的 XIAO 时自动选串口，先校验 SHA-256 再烧录和读回验证。手动选择端口或历史镜像的写法：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/fixture_firmware.ps1 -Action Flash -Port COM10
powershell -NoProfile -ExecutionPolicy Bypass -File tools/fixture_firmware.ps1 -Action Flash -Port COM10 -Image Bench
```

烧录会取代主控上原有的应用程序。电阻测试工作台使用 FXT1；需要回到四实验工作台时，烧录对应的 EPX1 固件。

## 离线验证

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/test_fixture.ps1
```

需要 Python 虚拟环境和 PATH 中的 g++。测试覆盖网页服务接口和模拟执行、接线映射、负载预算、采样质量、电压回读和原生 DAC 算法。
