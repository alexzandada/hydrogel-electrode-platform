#pragma once
#include <stdint.h>

namespace experiment {
inline uint16_t fixtureHighLimitMv(uint16_t target) {
  const uint32_t limit = uint32_t(target) + 500;
  return limit > 9500 ? 9500 : uint16_t(limit);
}
// Start the fixture conservatively below the old high-voltage fit. The USB
// audit found its error grows from about +0.10 V at 5 V to +0.30 V at 9 V.
// Feedback must still verify the requested rail before any upper route closes.
inline uint16_t fixtureInitialDacCode(uint16_t target, int32_t estimate) {
  const int32_t bias = target > 3000 ? (target - 3000) / 250 : 0;
  const int32_t code = estimate + bias;
  return code < 0 ? 0 : code > 1023 ? 1023 : uint16_t(code);
}
// Slow correction around the existing feed-forward value. Output verification
// and protection remain the caller's responsibility.
class VoltageTrim {
 public:
  void reset(uint16_t code) {
    initial_ = code;
    filtered_ = 0;
    count_ = 0;
    changedAt_ = 0;
  }

  bool update(uint64_t now, uint16_t measured, uint16_t target, uint16_t &code) {
    if (!count_) filtered_ = int32_t(measured) * 4;
    else filtered_ += int32_t(measured) - filtered_ / 4;
    if (count_ < 8) ++count_;
    if (count_ < 8 || now - changedAt_ < 20000) return false;
    const int32_t error = filtered_ / 4 - target;
    if (error >= -15 && error <= 15) return false;
    // The DAC direction is inverted: increasing code reduces VEXC.
    const int32_t next = int32_t(code) + (error > 0 ? 1 : -1);
    if (next < 0 || next > 1023 || next < int32_t(initial_) - 32 ||
        next > int32_t(initial_) + 32) return false;
    code = uint16_t(next);
    changedAt_ = now;
    return true;
  }

  bool within(uint16_t target, uint16_t tolerance) const {
    const int32_t error = filtered_ / 4 - target;
    return count_ >= 8 && error >= -int32_t(tolerance) && error <= tolerance;
  }

 private:
  uint16_t initial_ = 0;
  uint8_t count_ = 0;
  int32_t filtered_ = 0;
  uint64_t changedAt_ = 0;
};
}
