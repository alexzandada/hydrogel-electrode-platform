# Mac 版 EPX1 四实验工作台

本目录可以单独复制使用，包含网页、Python 电脑端、完整板端源码、可烧录镜像、编译/烧录脚本和回归测试。适配当前 XIAO SAMD21 Plus 主控与原始接线电阻板。来源为 T021 `39a2cb50424e25fe174d1258e9306cd4c5fb5389`，加上 2026-12-01～02 在 Mac 完成的修改。Windows 原目录和硬件设计保持原样。

## 打开工作台

安装 Python **3.12 或更新版本**，双击本目录的 **打开四实验工作台.command**。首次启动自动建立本目录 `.venv` 并安装 `pyserial==3.5`，需要联网；后续启动不重复安装。支持 PATH 中的 Python、已安装的 uv Python，或用 `PNN_PYTHON` 指定 Python 路径。无需复制其他工作目录的环境，也无需 Tk。

网页地址：[http://127.0.0.1:8766/](http://127.0.0.1:8766/)。终端启动方法：

```sh
./打开四实验工作台.command
```

如下载解压后脚本没有执行权限，先执行 `chmod +x *.command scripts/*.command scripts/python-env.sh`。端口已有相同源码版本、源码目录和数据目录的工作台时，启动器会打开现有页面；若占用端口的是其他版本，启动器会提示关闭旧服务；更新源码后应关闭原服务窗口，再重新启动。

记录默认保存在本目录 `experiment_runs/`。可指定已有记录路径：

```sh
./打开四实验工作台.command --out "/完整路径/experiment_runs"
```

在「设备连接」选择 USB 的 `/dev/cu.usbmodem…` 串口并连接；只预览流程时可选模拟模式。关闭页面会触发运行心跳超时停止；退出服务用 Ctrl+C。服务仅监听本机。

## 操作与读数

| 页面 | 用途 |
|---|---|
| 01 单对激励 | 一组端口，连续或脉冲激励 |
| 02 变压序列 | 多电压、重复、休息以及换阻暂停/继续 |
| 03 多电极矩阵 | 自定义端口组合或 14×5 对顺序/固定随机种子扫描 |
| 04 编码训练 | 前测、训练、指定训练轮后读出、最终后测及对照组 |

每页都可修改「每路采样速率」：**488.28125 / 976.5625 / 1953.125 次/秒/路**，五路同步采样。速率在下一次开始时应用，运行中锁定，并保存到配置和实验记录。参数改变后需重新校验及确认。

激励端选择对应实际排列：上排 **T01～T07**，下排 **T08～T14**，均从左到右。电流通道 1～5 对应回流端 **T15～T19**；协议和原始 CSV 中的 B01～B05 是这五路的旧逻辑名，不是另一组端口。

实时曲线、步骤、矩阵与训练比较以 **mA** 显示。无独立标定时按 1.2 V 参考、PGA=1、50 mΩ 分流电阻换算，并扣除每步关断零点；缺少零点显示「—」。训练差值是后测电流减前测电流。原始 ADC 码保留在采样文件中。

实验记录可查看结果、下载「电流结果（mA）CSV」、批量导出和删除。批量导出同时包含原始 CSV 与派生的 mA 电流 CSV；重复导出追加序号，不覆盖现有文件。原始实验记录、环境和工具缓存不随本目录上传。

## 固件与烧录

硬件依据：[SAMD21 三板交接与映射](../../electronics/releases/2026-11-10-samd21-three-board-final/firmware-handoff/)。板端代码在 [firmware/pnn_experiments](firmware/pnn_experiments/README.md)，预编译镜像在 [firmware/prebuilt/epx1.bin](firmware/prebuilt/epx1.bin)，[构建清单](firmware/prebuilt/manifest.json)与 [SHA256](firmware/prebuilt/SHA256SUMS)对应。

当前固件接受 2～9 V 目标；总绝对码差保护 69906，名义约 **200.003 mA**。网页 START 直接运行，取消板上按键开始；板上停止功能保留。采样时间源为 TC4/TC5 1 MHz 硬件计数器，默认每路 1953.125 次/秒。3906 档此前实测出现完整性异常，没有开放。

安装 Arduino CLI（本次验证版本 1.6.0）后，执行：

```sh
./scripts/firmware.command setup
./scripts/firmware.command build
```

脚本将板卡固定为 `Seeeduino:samd@1.8.6`，库固定为 `Adafruit NeoPixel@1.15.5`，FQBN 为 `Seeeduino:samd:seeed_XIAO_m0_plus:usbstack=arduino,debug=off,sercom4=include,txrxled=off`，附加编译参数 `-DPNN_ADC_OSR=2048 -O2`。首次工具安装需要联网，工具数据仅放在 `.toolchain/`。已有工具可通过 `ARDUINO_CLI`、`PNN_ARDUINO_CONFIG` 指定。

先停止实验并在网页断开串口，再用实际端口烧录。本命令校验并上传本目录的已审查镜像，附带 Flash 读回验证：

```sh
./scripts/firmware.command upload /dev/cu.usbmodemXXXX
```

重新编译的镜像单独写入 `build/firmware/`，不会自动替换发布镜像。自行改固件后，应先完成验证，再明确选择使用新的编译结果。

## 验证与范围

执行 `./scripts/test.command` 运行 Python 回归和 C++ CRC 检查。浏览器脚本位于 `tests/browser_regressions.js` 和 `tests/browser_adjustable_rate.js`，通过 Playwright CLI 的 `run-code --filename` 执行；先打开目标本机工作台。后一个脚本会对已连接电阻板发起五次 2 V 实验，不属于只读页面检查。

本次检查及实测见 [AUDIT.md](AUDIT.md)。当前结果未发现阻断使用的问题；电流仍属名义换算，未独立标定，也未故意施加超过 200 mA 的负载测量动作点。电阻板功能测试不代表水凝胶训练效果或完全替代所有 Windows 专用工具。
