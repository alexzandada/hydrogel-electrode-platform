#pragma once
#include <stdint.h>
#include <stddef.h>
#include <math.h>

namespace pnn {
constexpr uint32_t kClockHz = 8000000;
#ifndef PNN_ADC_OSR
#define PNN_ADC_OSR 4096
#endif
constexpr uint16_t kOsr = PNN_ADC_OSR;
static_assert(kOsr == 4096 || kOsr == 2048 || kOsr == 1024 || kOsr == 512, "Unsupported OSR");
constexpr uint32_t kSampleIntervalUs = kOsr / 4; // 8 MHz CLKIN, HR modulator / 2.
constexpr uint16_t kMode = 0x0110; // CCITT, input CRC off, 24 bits, reset flag clear.
constexpr uint16_t kOsrBits = kOsr == 4096 ? 5 : kOsr == 2048 ? 4 : kOsr == 1024 ? 3 : 2;
constexpr uint16_t kClock = 0x1F00 | 0x0080 | (kOsrBits << 2) | 2;
inline uint16_t clockForOsr(uint16_t osr) {
  return 0x1F00 | 0x0080 | ((osr == 8192 ? 6 : osr == 4096 ? 5 : osr == 2048 ? 4 : osr == 1024 ? 3 : 2) << 2) | 2;
}
constexpr size_t kFrameBytes = 30;
struct RouteBytes { uint8_t direct, a, b; };

inline bool packRoutes(uint16_t upper, uint8_t lower, RouteBytes &out) {
  if ((upper & ~0x3FFFu) || (lower & ~0x1Fu)) return false;
  out = {uint8_t(upper & 7), uint8_t((upper >> 3) & 255),
         uint8_t(((upper >> 11) & 7) | (lower << 3))};
  return true;
}
inline uint16_t crc16(const uint8_t *bytes, size_t n) {
  static const uint16_t table[16] = {0x0000,0x1021,0x2042,0x3063,0x4084,0x50A5,0x60C6,0x70E7,
    0x8108,0x9129,0xA14A,0xB16B,0xC18C,0xD1AD,0xE1CE,0xF1EF};
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < n; ++i) {
    crc ^= uint16_t(bytes[i]) << 8;
    crc = uint16_t((crc << 4) ^ table[crc >> 12]);
    crc = uint16_t((crc << 4) ^ table[crc >> 12]);
  }
  return crc;
}
inline int32_t signed24(const uint8_t *p) {
  const uint32_t u = (uint32_t(p[0]) << 16) | (uint32_t(p[1]) << 8) | p[2];
  return u & 0x800000 ? int32_t(u) - 0x1000000 : int32_t(u);
}
inline uint16_t word16(const uint8_t *p) { return uint16_t(p[0]) << 8 | p[1]; }
inline void put16(uint8_t *p, uint16_t v) { p[0] = v >> 8; p[1] = uint8_t(v); p[2] = 0; }
inline bool validFrame(const uint8_t *p) {
  return crc16(p, 27) == word16(p + 27) && p[29] == 0;
}
inline float currentAmps(int32_t code, uint8_t pga = 1) {
  return float(code) * (1.2f / (8388608.0f * 0.05f * pga));
}
inline float voltageForCode(uint16_t code, float vdda = 3.3f) {
  return 1.221f * (1.0f + 31.6f / 5.6f + 31.6f / 10.0f)
      - 3.16f * float(code) * vdda / 1024.0f;
}
// Calculation only. This API does not write the DAC or enable excitation.
inline bool codeForVoltage(float volts, uint16_t &code, float vdda = 3.3f) {
  if (!isfinite(volts) || !isfinite(vdda) || vdda <= 0 ||
      volts < voltageForCode(1023, vdda) || volts > voltageForCode(0, vdda)) return false;
  const float raw = (voltageForCode(0, vdda) - volts) * 1024.0f / (3.16f * vdda);
  code = uint16_t(lroundf(raw));
  return code <= 1023;
}

// Bus contract: each single-register operation must be bounded by the HAL.
template<class Bus> class Mcp23017 {
 public:
  explicit Mcp23017(Bus &bus) : bus_(bus) {}
  bool confirmedOff = false;
  bool initializeOff() {
    confirmedOff = false;
    // BANK=1: 0x05 is IOCON; BANK=0: 0x05 is GPINTENB.
    if (!bus_.writeReg(0x05, 0) || !bus_.writeReg(0x0A, 0)) return false;
    // Clear both latches BEFORE changing direction, including warm MCU resets.
    const uint8_t regs[] = {0x14,0x15,0x02,0x03,0x04,0x05,0x0C,0x0D,0x00,0x01};
    for (uint8_t reg : regs) if (!bus_.writeReg(reg, 0)) return false;
    const uint8_t verify[] = {0x0A,0x0B,0x00,0x01,0x02,0x03,0x04,0x05,0x0C,0x0D,0x14,0x15,0x12,0x13};
    for (uint8_t reg : verify) {
      uint8_t value;
      if (!bus_.readReg(reg, value) || value != 0) return false;
    }
    confirmedOff = true;
    return true;
  }
 private:
  Bus &bus_;
};

enum class AdcError : uint8_t { None, Transport, Crc, Id, Ack, Readback, Status };
// SPI contract: one full 30-byte frame, CS held low throughout, bounded timeout.
template<class Spi> class Ads131m08 {
 public:
  explicit Ads131m08(Spi &spi) : spi_(spi) {}
  AdcError error = AdcError::None;
  uint16_t id = 0;
  uint8_t lastRegister = 0;
  uint16_t lastExpected = 0, lastObserved = 0;
  uint32_t crcErrors = 0;
  bool exchange(uint16_t command, uint16_t data, uint8_t *rx) {
    uint8_t tx[kFrameBytes] = {};
    put16(tx, command); put16(tx + 3, data);
    if (!spi_.frame(tx, rx)) { error = AdcError::Transport; return false; }
    if (!validFrame(rx)) { ++crcErrors; error = AdcError::Crc; return false; }
    return true;
  }
  bool readReg(uint8_t reg, uint16_t &value) {
    uint8_t rx[kFrameBytes];
    if (!exchange(0xA000 | (uint16_t(reg) << 7), 0, rx) || !exchange(0, 0, rx)) return false;
    value = word16(rx); return true;
  }
  bool writeChecked(uint8_t reg, uint16_t value) {
    lastRegister = reg; lastExpected = value;
    uint8_t rx[kFrameBytes];
    if (!exchange(0x6000 | (uint16_t(reg) << 7), value, rx) || !exchange(0, 0, rx)) return false;
    lastObserved = word16(rx);
    if (lastObserved != (0x4000 | (uint16_t(reg) << 7))) { error = AdcError::Ack; return false; }
    if (!readReg(reg, lastObserved)) return false;
    if (lastObserved != value) { error = AdcError::Readback; return false; }
    return true;
  }
  bool configure(uint16_t osr = kOsr) {
    error = AdcError::None;
    // Called only after hardware reset: default framing/CRC are known.
    if (!readReg(0, id)) return false;
    if ((id & 0xFF00) != 0x2800) { error = AdcError::Id; return false; }
    if (!writeChecked(2, kMode) || !writeChecked(3, clockForOsr(osr)) ||
        !writeChecked(4, 0) || !writeChecked(5, 0) ||
        !writeChecked(6, 0x0600) || !writeChecked(8, 0)) return false;
    for (uint8_t ch = 0; ch < 8; ++ch) {
      const uint8_t base = 9 + 5 * ch;
      // Phase=0, DCBLK_DIS=1, physical input MUX=0. Never zero-calibrate by assumption.
      if (!writeChecked(base, 0x0004)) return false;
      const uint16_t defaults[] = {0, 0, 0x8000, 0};
      for (uint8_t j = 0; j < 4; ++j) {
        lastRegister = base + 1 + j; lastExpected = defaults[j];
        if (!readReg(lastRegister, lastObserved)) return false;
        if (lastObserved != lastExpected) { error = AdcError::Readback; return false; }
      }
    }
    return true;
  }
  bool sample(int32_t *codes, uint16_t &status) {
    uint8_t rx[kFrameBytes];
    if (!exchange(0, 0, rx)) return false;
    status = word16(rx);
    // STATUS after NULL: no reset, lock, register CRC or input CRC fault;
    // CCITT and 24-bit word-length must remain unchanged.
    // Caller checks F_RESYNC after the explicitly synchronized settling frames.
    if ((status & 0xBF00) != 0x0100 || (status & 0x1F) != 0x1F) {
      error = AdcError::Status; return false;
    }
    for (uint8_t ch = 0; ch < 5; ++ch) codes[ch] = signed24(rx + 3 + ch * 3);
    return true;
  }
 private:
  Spi &spi_;
};
}
