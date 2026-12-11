// 通过 tools/fixture_firmware.ps1 编译；共用板级驱动与步骤执行器。
#ifndef PNN_FIXTURE_TEST
#error "Build FXT1 with compiler.cpp.extra_flags=-DPNN_FIXTURE_TEST=1"
#endif
void setupExperiments();
void loopExperiments();
void setup() { setupExperiments(); }
void loop() { loopExperiments(); }
