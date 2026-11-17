#pragma once
#include "protocol.h"

namespace experiment {
constexpr uint32_t Signature = 0x31585045; // "EPX1" little endian
constexpr uint16_t MinMv = 2000, MaxMv = 12000, StepMv = 1;
constexpr uint32_t MinEdgeMs = 100, MaxOnMs = 5000, MaxWaveMs = 60000, MaxRestMs = 60000;
constexpr uint16_t MaxPulses = 100, MaxSteps = 1024;

struct Segment {
  uint32_t run = 0, onMs = 0, offMs = 0, restMs = 0;
  uint16_t index = 0, pattern = 0, upper = 0, mv = 0, count = 0;
  uint8_t lower = 0, phase = 0, last = 0;
};

inline bool decode(const uint8_t *data, size_t size, Segment &s) {
  runtime::wire::Reader r(data, size);
  s.run = r.u32(); s.index = r.u16(); s.pattern = r.u16();
  s.upper = r.u16(); s.lower = r.u8(); s.phase = r.u8();
  s.mv = r.u16(); s.count = r.u16();
  s.onMs = r.u32(); s.offMs = r.u32(); s.restMs = r.u32(); s.last = r.u8();
  return r.end() && s.run && s.index && s.index <= MaxSteps && s.pattern &&
    s.upper && s.lower && runtime::routesValid(s.upper, s.lower) &&
    s.phase >= 1 && s.phase <= 3 && s.last <= 1 &&
    s.mv >= MinMv && s.mv <= MaxMv &&
    s.count && s.count <= MaxPulses && s.onMs >= MinEdgeMs &&
    s.onMs <= MaxOnMs && s.offMs <= MaxWaveMs && s.restMs <= MaxRestMs &&
    (s.offMs ? s.offMs >= MinEdgeMs : s.count == 1) &&
    s.count * s.onMs <= MaxOnMs && s.count * (s.onMs + s.offMs) <= MaxWaveMs;
}
}
