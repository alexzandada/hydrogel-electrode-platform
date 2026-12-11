// 通过 tools/build.ps1 编译；共用已验证的板级驱动与步骤执行器。
void setupExperiments();
void loopExperiments();
void setup() { setupExperiments(); }
void loop() { loopExperiments(); }
