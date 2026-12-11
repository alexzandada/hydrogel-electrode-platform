#include "voltage_trim.h"
#include "segment.h"
#include <cassert>
#include <cstdio>

int main() {
  assert(experiment::fixtureHighLimitMv(3000) == 3500);
  assert(experiment::fixtureHighLimitMv(7000) == 7500);
  assert(experiment::fixtureHighLimitMv(9000) == 9500);
  assert(experiment::fixtureHighLimitMv(12000) == 9500);
  assert(experiment::fixtureInitialDacCode(3000, 886) == 886);
  assert(experiment::fixtureInitialDacCode(5000, 683) == 691);
  assert(experiment::fixtureInitialDacCode(9000, 277) == 301);
  assert(experiment::fixtureInitialDacCode(9000, 1010) == 1023);
  experiment::Segment s;
  s.upper = 0x3fff; s.lower = 31; s.mv = 5000;
  assert(experiment::fixtureLoadAllowed(s));
  s.mv = 9000;
  assert(!experiment::fixtureLoadAllowed(s));
  s.upper = 1;
  assert(experiment::fixtureLoadAllowed(s));
  experiment::VoltageTrim trim;
  uint16_t code = 683;
  trim.reset(code);
  for (uint64_t now = 5000; now <= 500000; now += 5000) {
    // Approximate the measured 5.10 V at code 683; test the real inverse sign.
    const uint16_t measured = uint16_t(5100 - (int32_t(code) - 683) * 10);
    trim.update(now, measured, 5000, code);
  }
  assert(code >= 691 && code <= 695);
  assert(trim.within(5000, 25));

  trim.reset(683);
  code = 683;
  for (uint64_t now = 5000; now <= 2000000; now += 5000)
    trim.update(now, 5500, 5000, code);
  assert(code == 715); // Correction must stay within 32 codes of feed-forward.

  trim.reset(0);
  code = 0;
  for (uint64_t now = 5000; now <= 500000; now += 5000)
    trim.update(now, 4500, 5000, code);
  assert(code == 0);
  trim.reset(1023);
  code = 1023;
  for (uint64_t now = 5000; now <= 500000; now += 5000)
    trim.update(now, 5500, 5000, code);
  assert(code == 1023);

  trim.reset(683);
  assert(!trim.within(5000, 25)); // Never trust an unobserved startup value.
  code = 683;
  for (uint64_t now = 5000; now <= 100000; now += 5000)
    assert(!trim.update(now, 5000, 5000, code));
  assert(trim.within(5000, 25));
  std::puts("Fixture inverse DAC trim, range, startup and deadband passed.");
}
