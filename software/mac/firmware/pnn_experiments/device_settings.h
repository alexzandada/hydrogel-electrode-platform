#pragma once
#include <stdint.h>

namespace experiment {
constexpr uint32_t MinCurrentLimitMa = 1, MaxCurrentLimitMa = 1000;
constexpr uint32_t DefaultCurrentLimitMa = 500;
constexpr uint32_t rawLimitForMa(uint32_t ma) {
  // ceil(mA * 2^23 * 0.05 / 1200), PGA=1 and 1.2 V reference.
  return uint32_t((uint64_t(ma) * 131072 + 374) / 375);
}
constexpr bool validDeviceSettings(uint32_t interval, uint32_t ma) {
  return (interval == 512 || interval == 1024 || interval == 2048) &&
      ma >= MinCurrentLimitMa && ma <= MaxCurrentLimitMa;
}

// Protect each channel independently; legal currents must not add up to a trip.
// Return the largest offending channel (1..5), or zero.
inline uint8_t overcurrentChannel(const int32_t *raw, const int32_t *zero, int32_t limit) {
  uint8_t channel = 0;
  int32_t largest = limit;
  for (uint8_t ch = 0; ch < 5; ++ch) {
    const int32_t delta = raw[ch] - zero[ch];
    const int32_t magnitude = delta < 0 ? -delta : delta;
    if (magnitude > largest) { largest = magnitude; channel = ch + 1; }
  }
  return channel;
}

struct SavedSettings {
  uint32_t magic, version, interval, currentMa, checksum;
};
inline uint32_t settingsChecksum(const SavedSettings &s) {
  uint32_t hash = 2166136261u;
  const uint32_t words[] = {s.magic, s.version, s.interval, s.currentMa};
  for (uint32_t word : words)
    for (uint8_t byte = 0; byte < 4; ++byte) { hash = (hash ^ (word & 255)) * 16777619u; word >>= 8; }
  return hash;
}
inline SavedSettings savedSettings(uint32_t interval, uint32_t current) {
  SavedSettings s{0x31535045, 1, interval, current, 0};
  s.checksum = settingsChecksum(s);
  return s;
}
inline bool validSavedSettings(const SavedSettings &s) {
  return s.magic == 0x31535045 && s.version == 1 &&
      validDeviceSettings(s.interval, s.currentMa) && s.checksum == settingsChecksum(s);
}
}
