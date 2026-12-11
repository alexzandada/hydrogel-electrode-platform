#include "board.h"
#include "wiring_private.h"
#include "USB/SAMD21_USBDevice.h"
#include "USB/USBDesc.h"
#include <string.h>
extern USBDevice_SAMD21G18x usbd;

namespace pnn {
namespace {
constexpr uint32_t kTimeoutUs = 2000;

template<class Predicate> bool until(Predicate done, uint32_t us = kTimeoutUs) {
  const uint32_t start = micros();
  while (!done()) if (uint32_t(micros() - start) >= us) return false;
  return true;
}//每个 lambda 都有自己独特的类型，使用模板就能让同一个 until() 接收不同的判断函数。

bool gclkSync() { return until([] { return !GCLK->STATUS.bit.SYNCBUSY; }); }//匿名函数就是没有名字、可以直接写在使用位置的小函数
bool adcSync() { return until([] { return !ADC->STATUS.bit.SYNCBUSY; }); }
bool dacSync() { return until([] { return !DAC->STATUS.bit.SYNCBUSY; }); }

bool peripheralClock(uint8_t id) {
  if (!gclkSync()) return false;
  GCLK->CLKCTRL.reg = GCLK_CLKCTRL_ID(id) | GCLK_CLKCTRL_GEN_GCLK0 | GCLK_CLKCTRL_CLKEN;
  return gclkSync();
}


bool releaseI2cBus() {
  if (until([] { return digitalRead(4) && digitalRead(5); }, 10000)) return true;
  if (!digitalRead(5)) return false; // SCL 被拉低时不能强行驱动高电平。
  // 主控热复位后，从设备可能仍等待时钟。最多给 9 拍开漏时钟，SDA 始终释放。
  auto &port = PORT->Group[0];
  constexpr uint32_t sda = 1ul << 8, scl = 1ul << 9;
  port.OUTCLR.reg = sda | scl;
  for (uint8_t i = 0; i < 9 && !digitalRead(4); ++i) {
    port.DIRSET.reg = scl; delayMicroseconds(10);
    const bool clockLow = !digitalRead(5);
    port.DIRCLR.reg = scl;
    if (!clockLow || !until([] { return digitalRead(5); })) return false;
    delayMicroseconds(10);
  }
  if (!digitalRead(4)) return false;
  // 发 STOP，让仍在等待的从设备结束事务；失败也释放两根线。
  port.DIRSET.reg = scl; delayMicroseconds(10);
  if (digitalRead(5)) { port.DIRCLR.reg = scl; return false; }
  port.DIRSET.reg = sda; delayMicroseconds(10);
  port.DIRCLR.reg = scl;
  const bool high = until([] { return digitalRead(5); });
  delayMicroseconds(10);
  port.DIRCLR.reg = sda;
  return high && until([] { return digitalRead(4) && digitalRead(5); });
}
}

bool pinmapMatches() {
  struct Pin { uint8_t d, port, bit; };
  const Pin pins[] = {
    {0,0,2},{1,0,4},{2,0,10},{4,0,8},{5,0,9},{6,1,8},{7,1,9},
    {8,0,7},{9,0,5},{10,0,6},{12,0,28},{15,0,15},{16,0,14},
    {17,0,13},{18,0,12},{19,0,19},{20,0,20},{21,0,21},{22,1,10},
    {24,1,23},{25,0,23},{27,0,18}
  };
  for (const Pin &p : pins)
    if (g_APinDescription[p.d].ulPort != p.port || g_APinDescription[p.d].ulPin != p.bit) return false;
  return true;
}

void safePins() {
  disableExcitation(); directAllOff();
  digitalWrite(kAdcCs, HIGH); pinMode(kAdcCs, OUTPUT);
  digitalWrite(kAdcSync, HIGH); pinMode(kAdcSync, OUTPUT);
  digitalWrite(kLed1, HIGH); pinMode(kLed1, OUTPUT);
  digitalWrite(kLed2, HIGH); pinMode(kLed2, OUTPUT);
  pinMode(kDrdy, INPUT);
  for (uint8_t pin : kKeys) pinMode(pin, INPUT); // External pull-ups already on PCB.
  const uint8_t unused[] = {3,13,14,23,26};
  for (uint8_t pin : unused) pinMode(pin, INPUT);
}
bool startAdcClock() {
  // Indirect GCLK register selection uses byte writes to ID only; never RMW
  // another generator's configuration. Generator 0 (CPU/USB) is untouched.
  if (!gclkSync()) return false;
  *reinterpret_cast<volatile uint8_t *>(&GCLK->GENCTRL.reg) = 4;
  if (!gclkSync()) return false;
  const uint32_t expected = GCLK_GENCTRL_ID(4) | GCLK_GENCTRL_SRC_DFLL48M |
      GCLK_GENCTRL_IDC | GCLK_GENCTRL_OE | GCLK_GENCTRL_GENEN;
  if (GCLK->GENCTRL.bit.GENEN) {
    // Reinitialization may reuse only our exact configuration.
    if (GCLK->GENCTRL.reg != expected) return false;
    *reinterpret_cast<volatile uint8_t *>(&GCLK->GENDIV.reg) = 4;
    if (!gclkSync() || GCLK->GENDIV.bit.DIV != 6) return false;
  } else {
    // Reject another peripheral already assigned to GCLK4, even if inactive.
    for (uint8_t ch = 0; ch <= GCLK_CLKCTRL_ID_I2S_1_Val; ++ch) {
      *reinterpret_cast<volatile uint8_t *>(&GCLK->CLKCTRL.reg) = ch;
      if (!gclkSync()) return false;
      if (GCLK->CLKCTRL.bit.CLKEN && GCLK->CLKCTRL.bit.GEN == 4) return false;
    }
    GCLK->GENDIV.reg = GCLK_GENDIV_ID(4) | GCLK_GENDIV_DIV(6);
    if (!gclkSync()) return false;
    GCLK->GENCTRL.reg = expected;
    if (!gclkSync()) return false;
  }
  // PA20, PMUX H => GCLK_IO[4]. Continuous hardware output, not timer PWM.
  PORT->Group[0].DIRSET.reg = 1ul << 20;
  PORT->Group[0].PMUX[10].bit.PMUXE = 7;
  PORT->Group[0].PINCFG[20].reg = PORT_PINCFG_PMUXEN;
  *reinterpret_cast<volatile uint8_t *>(&GCLK->GENCTRL.reg) = 4;
  return gclkSync() && GCLK->GENCTRL.reg == expected &&
         PORT->Group[0].PMUX[10].bit.PMUXE == 7;
}
bool startCaptureClock() {
  // TC4/TC5 are unused by this sketch. The verified 8 MHz ADC clock / 8
  // gives an independent 1 MHz, 32-bit timebase for DRDY and route timestamps.
  PM->APBCMASK.reg |= PM_APBCMASK_TC4 | PM_APBCMASK_TC5;
  if (TC4->COUNT32.CTRLA.bit.ENABLE || TC5->COUNT16.CTRLA.bit.ENABLE) return false;
  if (!gclkSync()) return false;
  GCLK->CLKCTRL.reg = GCLK_CLKCTRL_ID(GCM_TC4_TC5) |
      GCLK_CLKCTRL_GEN_GCLK4 | GCLK_CLKCTRL_CLKEN;
  if (!gclkSync()) return false;
  NVIC_DisableIRQ(TC4_IRQn);
  NVIC_DisableIRQ(TC5_IRQn);
  TC4->COUNT32.CTRLA.reg = TC_CTRLA_SWRST;
  if (!until([] { return !TC4->COUNT32.STATUS.bit.SYNCBUSY &&
                          !TC4->COUNT32.CTRLA.bit.SWRST; })) return false;
  TC4->COUNT32.CTRLA.reg = TC_CTRLA_MODE_COUNT32 | TC_CTRLA_PRESCALER_DIV8;
  if (!until([] { return !TC4->COUNT32.STATUS.bit.SYNCBUSY; })) return false;
  TC4->COUNT32.CTRLA.bit.ENABLE = 1;
  if (!until([] { return !TC4->COUNT32.STATUS.bit.SYNCBUSY; })) return false;
  // Continuously synchronize COUNT into the APB read register; ISR reads do
  // not wait for a software-triggered clock synchronization.
  TC4->COUNT32.READREQ.reg = TC_READREQ_ADDR(0x10) | TC_READREQ_RCONT | TC_READREQ_RREQ;
  if (!until([] { return !TC4->COUNT32.STATUS.bit.SYNCBUSY; })) return false;
  const uint32_t before = captureMicros();
  delayMicroseconds(10);
  return uint32_t(captureMicros() - before) >= 5;
}
bool initAnalog() {
  disableExcitation();
  if (!dacSync()) return false;
  DAC->CTRLA.bit.ENABLE = 0;
  if (!dacSync()) return false;
  DAC->CTRLB.reg = DAC_CTRLB_REFSEL_AVCC | DAC_CTRLB_EOEN;
  DAC->DATA.reg = 1023; // High code -> LOW target voltage; never use zero as OFF.
  if (!dacSync()) return false;
  pinPeripheral(0, PIO_ANALOG);
  DAC->CTRLA.bit.ENABLE = 1;
  if (!dacSync()) return false;
  DAC->DATA.reg = 1023;
  if (!dacSync() || DAC->DATA.reg != 1023) return false;
  // Preserve factory CALIB loaded by Arduino startup.c; no invented calibration.
  if (!adcSync()) return false;
  ADC->CTRLA.bit.ENABLE = 0;
  if (!adcSync()) return false;
  ADC->REFCTRL.reg = ADC_REFCTRL_REFSEL_INTVCC1; // 0.5*VDDA reference
  if (!adcSync()) return false;
  ADC->CTRLB.reg = ADC_CTRLB_PRESCALER_DIV32 | ADC_CTRLB_RESSEL_12BIT;
  if (!adcSync()) return false;
  ADC->SAMPCTRL.reg = 31; // Longer acquisition for the 8.33k divider impedance.
  if (!adcSync()) return false;
  ADC->AVGCTRL.reg = 0;
  if (!adcSync()) return false;
  ADC->INPUTCTRL.reg = ADC_INPUTCTRL_GAIN_DIV2 | ADC_INPUTCTRL_MUXNEG_GND | ADC_INPUTCTRL_MUXPOS_PIN4;
  if (!adcSync()) return false;
  pinPeripheral(1, PIO_ANALOG);
  ADC->CTRLA.bit.ENABLE = 1;
  if (!adcSync()) return false;
  if (ADC->REFCTRL.reg != ADC_REFCTRL_REFSEL_INTVCC1 ||
      ADC->CTRLB.reg != (ADC_CTRLB_PRESCALER_DIV32 | ADC_CTRLB_RESSEL_12BIT) ||
      ADC->INPUTCTRL.reg != (ADC_INPUTCTRL_GAIN_DIV2 | ADC_INPUTCTRL_MUXNEG_GND | ADC_INPUTCTRL_MUXPOS_PIN4) ||
      ADC->SAMPCTRL.reg != 31 || ADC->AVGCTRL.reg != 0 ||
      DAC->CTRLB.reg != (DAC_CTRLB_REFSEL_AVCC | DAC_CTRLB_EOEN)) return false;
  uint16_t discard;
  return readVexc(discard); // Discard the first conversion after mux/reference setup.
}

bool setDisabledDacCode(uint16_t code) {
  // 只允许台架对照用的两档。先拉低并读回 ENA，再写 DAC，不提供使能接口。
  if (code != 1023 && code != 896) return false;
  disableExcitation();
  PORT->Group[0].PINCFG[10].bit.INEN = 1;
  if (PORT->Group[0].IN.reg & (1ul << 10)) return false;
  if (!dacSync() || !DAC->CTRLA.bit.ENABLE) return false;
  DAC->DATA.reg = code;
  return dacSync() && DAC->DATA.reg == code;
}
bool readVexc(uint16_t &raw) {
  if (!adcSync()) return false;
  ADC->INTFLAG.reg = ADC_INTFLAG_RESRDY;
  ADC->SWTRIG.reg = ADC_SWTRIG_START;
  if (!until([] { return ADC->INTFLAG.bit.RESRDY; })) return false;
  raw = ADC->RESULT.reg;
  return raw < 4095; // Full-scale voltage monitoring is not a trustworthy reading.
}
bool resetAdc() {
  // Caller has established the 8MHz generator first. Hold >=2048 cycles.
  digitalWrite(kAdcSync, LOW); delayMicroseconds(1000);
  digitalWrite(kAdcSync, HIGH); delayMicroseconds(1000);
  return true;
}
void synchronizeAdc() {
  const uint32_t mask = __get_PRIMASK(); __disable_irq();
  PORT->Group[0].OUTCLR.reg = 1ul << 15;
  delayMicroseconds(4); // ~32 cycles; interrupts cannot stretch SYNC into RESET.
  PORT->Group[0].OUTSET.reg = 1ul << 15;
  if (!mask) __enable_irq();
}
size_t tryUsbWrite(const uint8_t *data, size_t length, size_t packetLimit) {
  // Seeed 1.8.6 Serial bool delays 10ms; availableForWrite() always returns 63.
  // Own one persistent IN packet, submit only to an idle hardware bank; never
  // enter USBDevice.send()'s host-dependent wait loop. Arduino CDC stack only.
  alignas(4) static uint8_t packet[64];
  if (!USBDevice.configured() || !Serial.dtr() || !length) return 0;
  const uint32_t mask = __get_PRIMASK(); __disable_irq();
  if (usbd.epBank1IsReady(CDC_ENDPOINT_IN) && !usbd.epBank1IsTransferComplete(CDC_ENDPOINT_IN)) {
    if (!mask) __enable_irq();
    return 0;
  }
  const size_t n = min(length, min(packetLimit, sizeof(packet)));
  memcpy(packet, data, n);
  usbd.epBank1SetAddress(CDC_ENDPOINT_IN, packet);
  usbd.epBank1SetByteCount(CDC_ENDPOINT_IN, n);
  usbd.epBank1AckTransferComplete(CDC_ENDPOINT_IN);
  usbd.epBank1SetReady(CDC_ENDPOINT_IN);
  if (!mask) __enable_irq();
  return n;
}

bool BoundedI2c::begin() {
  // SERCOM2 exclusively owns D4/D5. Do not also call Wire/Wire1 in this phase.
  PM->APBCMASK.reg |= PM_APBCMASK_SERCOM2;
  if (!peripheralClock(GCM_SERCOM2_CORE)) { failure(7, 0); return false; }
  NVIC_DisableIRQ(SERCOM2_IRQn);
  SERCOM2->I2CM.CTRLA.bit.ENABLE = 0;
  if (!until([] { return !SERCOM2->I2CM.SYNCBUSY.reg; })) { failure(7, 0); return false; }
  SERCOM2->I2CM.CTRLA.bit.SWRST = 1;
  if (!until([] { return !SERCOM2->I2CM.SYNCBUSY.bit.SWRST && !SERCOM2->I2CM.CTRLA.bit.SWRST; })) { failure(7, 0); return false; }
  pinMode(4, INPUT); pinMode(5, INPUT);
  // A stuck-low bus is a fault, not permission to force a fictitious IDLE state.
  if (!releaseI2cBus()) { failure(6, 0); return false; }
  pinPeripheral(4, PIO_SERCOM_ALT); pinPeripheral(5, PIO_SERCOM_ALT);
  SERCOM2->I2CM.CTRLA.reg = SERCOM_I2CM_CTRLA_MODE_I2C_MASTER;
  SERCOM2->I2CM.BAUD.reg = 232; // <=100kHz at 48MHz, allow external pull-up rise time.
  SERCOM2->I2CM.INTENCLR.reg = 0xFF;
  SERCOM2->I2CM.CTRLA.bit.ENABLE = 1;
  if (!until([] { return !SERCOM2->I2CM.SYNCBUSY.reg; })) { failure(7, 0); return false; }
  SERCOM2->I2CM.STATUS.bit.BUSSTATE = 1;
  const bool idle = until([] { return !SERCOM2->I2CM.SYNCBUSY.reg && SERCOM2->I2CM.STATUS.bit.BUSSTATE == 1; });
  if (!idle) failure(7, 0);
  return idle;
}
void BoundedI2c::failure(uint8_t phase, uint8_t reg) {
  if (failedPhase) return;
  failedPhase = phase; failedReg = reg;
  failedFlags = SERCOM2->I2CM.INTFLAG.reg;
  failedStatus = SERCOM2->I2CM.STATUS.reg;
  failedLines = (PORT->Group[0].IN.reg >> 8) & 3; // bit0 SDA, bit1 SCL
}
bool BoundedI2c::wait(uint8_t flag) {
  if (!until([this, flag] {
        if (onWait) onWait();
        return (SERCOM2->I2CM.INTFLAG.reg & (flag | SERCOM_I2CM_INTFLAG_ERROR)) != 0;
      })) {
    ++timeouts; disableExcitation(); return false;
  }
  return !(SERCOM2->I2CM.INTFLAG.bit.ERROR || SERCOM2->I2CM.STATUS.bit.BUSERR || SERCOM2->I2CM.STATUS.bit.ARBLOST);
}
bool BoundedI2c::stop() {
  auto &i2c = SERCOM2->I2CM;
  if (i2c.STATUS.bit.BUSSTATE == 2 && (i2c.INTFLAG.bit.MB || i2c.INTFLAG.bit.SB)) i2c.CTRLB.bit.CMD = 3;
  // STOP 命令只在 MB/SB 就绪时有效。失败时释放主控对总线的占用，再由 REINIT 重建。
  if (until([&] {
        if (onWait) onWait();
        return !i2c.SYNCBUSY.reg && i2c.STATUS.bit.BUSSTATE == 1;
      })) return true;
  ++timeouts; disableExcitation();
  if (!i2c.SYNCBUSY.reg) {
    i2c.CTRLA.bit.ENABLE = 0;
    until([&] { return !i2c.SYNCBUSY.reg; });
  }
  pinMode(4, INPUT); pinMode(5, INPUT);
  return false;
}
bool BoundedI2c::send(uint8_t value) {
  SERCOM2->I2CM.DATA.reg = value;
  return wait(SERCOM_I2CM_INTFLAG_MB) && !SERCOM2->I2CM.STATUS.bit.RXNACK;
}
bool BoundedI2c::writeReg(uint8_t reg, uint8_t value) {
  SERCOM2->I2CM.CTRLB.bit.ACKACT = 0;
  SERCOM2->I2CM.ADDR.reg = 0x20 << 1;
  uint8_t phase = 0;
  if (!wait(SERCOM_I2CM_INTFLAG_MB) || SERCOM2->I2CM.STATUS.bit.RXNACK) phase = 1;
  else if (!send(reg)) phase = 2;
  else if (!send(value)) phase = 3;
  if (phase) failure(phase, reg);
  const bool stopped = stop();
  if (!stopped) failure(5, reg);
  return !phase && stopped;
}
bool BoundedI2c::writeBytes(uint8_t address, const uint8_t *bytes, size_t count) {
  if (!count || count > 9 || (address != 0x3C && address != 0x3D)) return false;
  auto &i2c = SERCOM2->I2CM;
  i2c.CTRLB.bit.ACKACT = 0;
  i2c.ADDR.reg = uint8_t(address << 1);
  bool ok = wait(SERCOM_I2CM_INTFLAG_MB) && !i2c.STATUS.bit.RXNACK;
  for (size_t i = 0; i < count && ok; ++i) ok = send(bytes[i]);
  const bool stopped = stop();
  return ok && stopped;
}
bool BoundedI2c::readReg(uint8_t reg, uint8_t &value) {
  SERCOM2->I2CM.CTRLB.bit.ACKACT = 0;
  SERCOM2->I2CM.ADDR.reg = 0x20 << 1;
  if (!wait(SERCOM_I2CM_INTFLAG_MB) || SERCOM2->I2CM.STATUS.bit.RXNACK) { failure(1, reg); stop(); return false; }
  if (!send(reg)) { failure(2, reg); stop(); return false; }
  SERCOM2->I2CM.ADDR.reg = (0x20 << 1) | 1;
  // 读地址若被 NACK，外设置 MB 而非 SB。立即报告，不误判为等待超时。
  if (!wait(SERCOM_I2CM_INTFLAG_SB | SERCOM_I2CM_INTFLAG_MB) || !SERCOM2->I2CM.INTFLAG.bit.SB) {
    failure(4, reg); stop(); return false;
  }
  value = SERCOM2->I2CM.DATA.reg;
  SERCOM2->I2CM.CTRLB.bit.ACKACT = 1;
  const bool stopped = stop();
  if (!stopped) failure(5, reg);
  return stopped;
}
bool BoundedSpi::begin() {
  PM->APBCMASK.reg |= PM_APBCMASK_SERCOM0;
  if (!peripheralClock(GCM_SERCOM0_CORE)) return false;
  NVIC_DisableIRQ(SERCOM0_IRQn);
  SERCOM0->SPI.CTRLA.bit.ENABLE = 0;
  if (!until([] { return !SERCOM0->SPI.SYNCBUSY.reg; })) return false;
  SERCOM0->SPI.CTRLA.bit.SWRST = 1;
  if (!until([] { return !SERCOM0->SPI.SYNCBUSY.bit.SWRST && !SERCOM0->SPI.CTRLA.bit.SWRST; })) return false;
  pinPeripheral(8, PIO_SERCOM_ALT); pinPeripheral(9, PIO_SERCOM_ALT); pinPeripheral(10, PIO_SERCOM_ALT);
  // DOPO是引脚组合编码，不是MOSI的PAD编号：MOSI=PAD2/SCK=PAD3对应编码1。
  // 直接使用板包的映射枚举，避免把PAD2误填为DOPO=2；实板同焊盘回环已验证。
  SERCOM0->SPI.CTRLA.reg = SERCOM_SPI_CTRLA_MODE_SPI_MASTER | SERCOM_SPI_CTRLA_DOPO(PAD_SPI_TX) |
      SERCOM_SPI_CTRLA_DIPO(PAD_SPI_RX) | SERCOM_SPI_CTRLA_CPHA; // Mode 1, MSB first.
  SERCOM0->SPI.CTRLB.reg = SERCOM_SPI_CTRLB_RXEN;
  if (!until([] { return !SERCOM0->SPI.SYNCBUSY.reg; })) return false;
  SERCOM0->SPI.BAUD.reg = 5; // 48MHz / (2*(5+1)) = 4MHz; retain full-frame CRC/readback.
  SERCOM0->SPI.INTENCLR.reg = 0xFF;
  SERCOM0->SPI.CTRLA.bit.ENABLE = 1;
  return until([] { return !SERCOM0->SPI.SYNCBUSY.reg; });
}
bool BoundedSpi::frame(const uint8_t *tx, uint8_t *rx) {
  const uint32_t start = captureMicros();
  PORT->Group[0].OUTCLR.reg = 1ul << 28; // Explicit D12/PA28, NEVER default SS.
  bool ok = true;
  for (size_t i = 0; i < kFrameBytes && ok; ++i) {
    while (!SERCOM0->SPI.INTFLAG.bit.DRE)
      if (uint32_t(captureMicros() - start) >= kTimeoutUs) { ok = false; break; }
    if (!ok) break;
    SERCOM0->SPI.DATA.reg = tx[i];
    while (!SERCOM0->SPI.INTFLAG.bit.RXC)
      if (uint32_t(captureMicros() - start) >= kTimeoutUs) { ok = false; break; }
    if (!ok) break;
    rx[i] = SERCOM0->SPI.DATA.reg;
    ok = uint32_t(captureMicros() - start) < kTimeoutUs && !SERCOM0->SPI.STATUS.bit.BUFOVF;
  }
  PORT->Group[0].OUTSET.reg = 1ul << 28;
  if (!ok) { ++timeouts; disableExcitation(); }
  return ok;
}
}
