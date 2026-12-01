# T032 · 连接页电流保护/速率设置与桌面替身

- 基准：main `d27dfa00587eba8f9c46a4593ffe3bf738891224`；分支 `task/T032-mac-device-settings`。
- 用户明确要求电流保护上限可修改，和速率放到连接页，修改后上传GitHub，并在桌面创建启动程序替身；进一步明确选择范围“1～1000 mA”。默认继续200mA，未将设置上限宣称为硬件额定值。
- 文件范围：Mac网页、串口协议、主机控制/记录、板端可调保护、预编译固件、测试、校验清单和必要项目状态/交接。桌面替身及原始实测数据只保存在本机。授权提交/上传/建立PR，本轮未单独授权合并main。
- 实现：操作22组合下发周期与mA；48字节INFO回报能力、实际电流保护和范围，原raw_limit返回实际码阈值。MCU空闲、无租约、路由/ENA确认关断时允许改；输入/ADC配置失败不更新阈值。主机核对回读，不确定时断开并撤销路由确认；运行/暂停锁定。
- UI：设备连接页修改并应用；未应用时阻止启动，可恢复已生效值。实验页仅显示实际设置，配方不覆盖连接设置；启动再核对当前值。设置仅RAM保存，主控重启回到200mA和每路1953.125次/秒。
- 记录：experiment.json保存请求与设备阈值，summary.json新增mA和raw_limit；原始ADC和保护判断不依赖网页换算。
- 验证：52项Python、12项浏览器、CRC及1000档阈值取整通过；固件编译和两次Flash读回成功。网页回读1/200/500/1000mA，5次实际采样完成7677帧、完整性零异常；1mA低阈值触发overcurrent并确认关断。板端直接非法组合不改变任何设置，复位默认值验证通过。
- 本机：更新唯一日常运行目录和配套板端镜像；保留全部数据及历史归档。桌面「四实验工作台.command」是原生Finder替身，指向项目统一启动入口，目标回读验证通过。
- 交付入口：[Mac README](../../software/mac/README.md)、[审查报告](../../software/mac/AUDIT.md)、[精简验证](../../software/mac/device-settings-verification.json)、固件清单。上传以分支及GitHub文件SHA读回为准；main合并另行决定。
- 上传结果：[PR #21](https://github.com/alexzandada/hydrogel-electrode-platform/pull/21)开放待审阅；源码提交 `a8af51ddf0ad15a2d766d90a527264a6ae90feb1`。GitHub API递归树读回的53个Mac文件Git blob SHA与本地提交全部一致；未合并main。最终本机连接回读200mA、512µs、ready、无故障且路由关断，统一入口重复启动成功。
