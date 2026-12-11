#pragma once
#include <stdint.h>

namespace experiment {
constexpr uint32_t MinCurrentLimitMa = 1, MaxCurrentLimitMa = 1000;
constexpr uint32_t DefaultCurrentLimitMa = 200;
constexpr uint32_t rawLimitForMa(uint32_t ma) {
  // ceil(mA * 2^23 * 0.05 / 1200), PGA=1 and 1.2 V reference.
  return uint32_t((uint64_t(ma) * 131072 + 374) / 375);
}
constexpr bool validDeviceSettings(uint32_t interval, uint32_t ma) {
  return (interval == 512 || interval == 1024 || interval == 2048) &&
      ma >= MinCurrentLimitMa && ma <= MaxCurrentLimitMa;
}
}
