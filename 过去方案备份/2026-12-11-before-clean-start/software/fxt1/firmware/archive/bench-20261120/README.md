# 2026-11-20 已上板验证的 FXT1

这里保存当时供 Arduino CLI 编译的源码快照。配套镜像为 [pnn_fixture-bench-20261120.ino.bin](../../prebuilt/pnn_fixture-bench-20261120.ino.bin)，校验值见 [SHA256SUMS.txt](../../prebuilt/SHA256SUMS.txt)。

工具链为 Seeeduino SAMD 1.8.6、Adafruit NeoPixel 1.15.5。板卡为 `Seeeduino:samd:seeed_XIAO_m0_plus:usbstack=arduino,debug=off,sercom4=include,txrxled=off`，C++ 编译参数需含 `-DPNN_FIXTURE_TEST=1`。当前入口见 [主 README](../../../README.md)。

历史镜像曾通过烧录校验，并用于原 83 只 1 kΩ 负载的电压和通断检查。复现时需核对实际接线、负载及供电。
