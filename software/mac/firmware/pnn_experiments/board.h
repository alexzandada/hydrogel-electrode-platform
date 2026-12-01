#pragma once
#include <Arduino.h>
#include "logic.h"

#if !defined(SEEED_XIAO_M0_PLUS) || !defined(__SAMD21G18A__) || defined(USE_TINYUSB)
#error "Use XIAO M0 Plus with the Arduino USB stack (Seeed SAMD 1.8.6)."
#endif
static_assert(F_CPU == 48000000L && PINS_COUNT == 33, "Unexpected Plus core");
static_assert(PIN_SPI_SCK == 8 && PIN_SPI_MISO == 9 && PIN_SPI_MOSI == 10, "SPI pin mismatch");
static_assert(PIN_WIRE_SDA == 4 && PIN_WIRE_SCL == 5, "I2C pin mismatch");
// PAD编号与DOPO编码不能混用；固定板包在编译时再次核对实际字段。
static_assert(PAD_SPI_TX == SPI_PAD_2_SCK_3 && int(PAD_SPI_TX) == 1 &&
              PAD_SPI_RX == SERCOM_RX_PAD_1, "SPI pad encoding mismatch");

namespace pnn {
constexpr uint8_t kExcEnable=2, kAdcCs=12, kAdcSync=15, kDrdy=17;
// 主板状态灯均为低电平点亮。XIAO 模块上的 RGB 彩虹灯另行控制。
constexpr uint8_t kLed1 = 16; // 蓝色
constexpr uint8_t kLed2 = 22; // 黄色
// 原理图 KEY1/KEY2/KEY3 网络，三个输入均为低有效。
constexpr uint8_t kKey1 = 18, kKey2 = 19, kKey3 = 21;
constexpr uint8_t kKeys[3] = {kKey1, kKey2, kKey3};
// 实板丝印 1/2/3 对应原理图 KEY3/KEY1/KEY2。丝印 1 单独，2 和 3 相邻。
constexpr uint8_t kPanelKey1 = kKey3, kPanelKey2 = kKey1, kPanelKey3 = kKey2;
constexpr uint8_t kDirect[3] = {24,25,27};
// These physical operations deliberately do not depend on a correct Arduino variant.

inline void disableExcitation() {
  PORT->Group[0].OUTCLR.reg = 1ul << 10;
  PORT->Group[0].PINCFG[10].reg = 0; // no PMUX, no pull-up
  PORT->Group[0].DIRSET.reg = 1ul << 10;
}
inline void directAllOff() {
  PORT->Group[0].OUTCLR.reg = (1ul << 23) | (1ul << 18);
  PORT->Group[1].OUTCLR.reg = 1ul << 23;
  PORT->Group[0].PINCFG[23].reg = 0; PORT->Group[0].PINCFG[18].reg = 0;
  PORT->Group[1].PINCFG[23].reg = 0;
  PORT->Group[0].DIRSET.reg = (1ul << 23) | (1ul << 18);
  PORT->Group[1].DIRSET.reg = 1ul << 23;
}
bool pinmapMatches();
void safePins();
bool startAdcClock();
bool startCaptureClock();
inline uint32_t captureMicros() { return TC4->COUNT32.COUNT.reg; }
bool initAnalog();
bool setDisabledDacCode(uint16_t code);
bool readVexc(uint16_t &raw);
bool resetAdc();
void synchronizeAdc();
size_t tryUsbWrite(const uint8_t *data, size_t length, size_t packetLimit = 32);

class BoundedI2c {
 public:
  bool begin();
  bool writeReg(uint8_t reg, uint8_t value);
  bool readReg(uint8_t reg, uint8_t &value);
  // 屏幕写入走同一个 SERCOM2，单次最多发送 9 字节（含控制字节）。
  bool writeBytes(uint8_t address, const uint8_t *bytes, size_t count);
  // 可选协作回调，只允许处理独立外设，不可再次操作本 I²C 实例。
  void (*onWait)() = nullptr;
  uint32_t timeouts = 0;
  // 首次失败保留现场：1 写地址、2 寄存器号、3 写数据、4 读地址/数据、5 STOP、
  // 6 等待总线释放、7 外设时钟/同步/空闲状态异常。
  uint8_t failedPhase = 0, failedReg = 0, failedFlags = 0, failedLines = 0;
  uint16_t failedStatus = 0;
 private:
  void failure(uint8_t phase, uint8_t reg);
  bool wait(uint8_t flag);
  bool stop();
  bool send(uint8_t value);
};
class BoundedSpi {
 public:
  bool begin();
  bool frame(const uint8_t *tx, uint8_t *rx);
  uint32_t timeouts = 0;
};
}
