#pragma once
#include "protocol.h"

namespace experiment {
#ifdef PNN_FIXTURE_TEST
constexpr uint32_t Signature = 0x31545846; // "FXT1"，电阻测试板专用。
constexpr uint16_t MinMv = 3000, MaxMv = 9000, StepMv = 1;
#else
constexpr uint32_t Signature = 0x31585045; // "EPX1" little endian
constexpr uint16_t MinMv = 2000, MaxMv = 12000, StepMv = 1;
#endif
constexpr uint32_t MinEdgeMs = 100, MaxOnMs = 5000, MaxWaveMs = 60000, MaxRestMs = 60000;
constexpr uint16_t MaxPulses = 100, MaxSteps = 1024;

struct Segment {
  uint32_t run = 0, onMs = 0, offMs = 0, restMs = 0;
  uint16_t index = 0, pattern = 0, upper = 0, mv = 0, count = 0;
  uint8_t lower = 0, phase = 0, last = 0;
};

inline bool fixtureLoadAllowed(const Segment &s) {
#ifdef PNN_FIXTURE_TEST
  const uint8_t counts[14] = {2,1,3,4,3,7,6,7,6,6,10,10,9,9};
  uint32_t groupCounts[5] = {}, total = 0;
  for (uint8_t i = 0; i < 14; ++i)
    if ((s.upper & (1u << i)) && (s.lower & (1u << (i % 5))))
      groupCounts[i % 5] += counts[i];
  for (uint32_t count : groupCounts) {
    // Current in microamperes through nominal 1 kohm parallel loads.
    const uint32_t ua = count * s.mv;
    if (ua > 100000) return false;
    total += ua;
  }
  return total <= 450000;
#else
  (void)s;
  return true;
#endif
}

inline bool decode(const uint8_t *data, size_t size, Segment &s) {
  runtime::wire::Reader r(data, size);
  s.run = r.u32(); s.index = r.u16(); s.pattern = r.u16();
  s.upper = r.u16(); s.lower = r.u8(); s.phase = r.u8();
  s.mv = r.u16(); s.count = r.u16();
  s.onMs = r.u32(); s.offMs = r.u32(); s.restMs = r.u32(); s.last = r.u8();
  return r.end() && s.run && s.index && s.index <= MaxSteps && s.pattern &&
    s.upper && s.lower && runtime::routesValid(s.upper, s.lower) &&
    s.phase >= 1 && s.phase <= 3 && s.last <= 1 &&
    s.mv >= MinMv && s.mv <= MaxMv && fixtureLoadAllowed(s) &&
    s.count && s.count <= MaxPulses && s.onMs >= MinEdgeMs &&
    s.onMs <= MaxOnMs && s.offMs <= MaxWaveMs && s.restMs <= MaxRestMs &&
    (s.offMs ? s.offMs >= MinEdgeMs : s.count == 1) &&
    s.count * s.onMs <= MaxOnMs && s.count * (s.onMs + s.offMs) <= MaxWaveMs;
}
}
