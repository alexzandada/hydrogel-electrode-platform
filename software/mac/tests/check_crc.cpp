#include <cassert>
#include <cstring>
#include <random>
#include "../firmware/pnn_experiments/logic.h"
#include "../firmware/pnn_experiments/protocol.h"
#include "../firmware/pnn_experiments/device_settings.h"

int main() {
  static_assert(experiment::DefaultCurrentLimitMa == 500, "per-channel default must be 500 mA");
  static_assert(pnn::kSampleIntervalUs == 1024, "migrate the last applied sampling speed");
  static_assert(experiment::rawLimitForMa(500) == 174763, "500 mA threshold rounding");
  const int32_t zeros[] = {100, -100, 200, -200, 300};
  int32_t raw[] = {100100, 99900, 100200, 99800, 100300};
  // About 286mA on each channel: sum >500mA, but no individual channel trips.
  assert(experiment::overcurrentChannel(raw, zeros, 174763) == 0);
  for (int ch = 0; ch < 5; ++ch) {
    for (int sign : {-1, 1}) {
      raw[ch] = zeros[ch] + sign * 174763;
      assert(experiment::overcurrentChannel(raw, zeros, 174763) == 0);
      raw[ch] += sign;
      assert(experiment::overcurrentChannel(raw, zeros, 174763) == ch + 1);
      raw[ch] = zeros[ch] + 100000;
    }
  }
  for (uint32_t interval : {512u, 1024u, 2048u}) {
    const auto saved = experiment::savedSettings(interval, 650);
    assert(experiment::validSavedSettings(saved));
    // Blank, torn and stale-version records must not become boot defaults.
    assert(!experiment::validSavedSettings({}));
    for (int field = 0; field < 5; ++field) {
      auto damaged = saved;
      uint32_t words[5]; memcpy(words, &damaged, sizeof(words));
      words[field] ^= 1; memcpy(&damaged, words, sizeof(words));
      assert(!experiment::validSavedSettings(damaged));
    }
  }
  assert(!experiment::validSavedSettings(experiment::savedSettings(256, 650)));
  assert(!experiment::validSavedSettings(experiment::savedSettings(512, 1001)));
  for (uint32_t ma = 1; ma <= 1000; ++ma) {
    const uint64_t codes = experiment::rawLimitForMa(ma);
    assert(codes * 375 >= uint64_t(ma) * 131072);
    assert((codes - 1) * 375 < uint64_t(ma) * 131072);
    assert(experiment::validDeviceSettings(512, ma));
  }
  assert(!experiment::validDeviceSettings(512, 0));
  assert(!experiment::validDeviceSettings(512, 1001));
  assert(!experiment::validDeviceSettings(256, 200));
  const auto *known = reinterpret_cast<const uint8_t *>("123456789");
  assert(pnn::crc16(known, 9) == 0x29B1);
  assert(runtime::wire::crc32(known, 9) == 0xCBF43926);
  std::mt19937 random(42);
  uint8_t bytes[2048];
  for (int trial=0; trial<3000; ++trial) {
    const size_t n = random() % sizeof(bytes);
    for (size_t i=0; i<n; ++i) bytes[i] = random();
    uint16_t crc16=0xFFFF;
    uint32_t crc32=0xFFFFFFFF;
    for (size_t i=0; i<n; ++i) {
      crc16 ^= uint16_t(bytes[i]) << 8;
      crc32 ^= bytes[i];
      for (int bit=0; bit<8; ++bit) {
        crc16=(crc16 & 0x8000) ? uint16_t((crc16 << 1)^0x1021) : uint16_t(crc16 << 1);
        crc32=(crc32 >> 1)^((crc32 & 1) ? 0xEDB88320u : 0);
      }
    }
    assert(pnn::crc16(bytes,n)==crc16);
    assert(runtime::wire::crc32(bytes,n)==(crc32^0xFFFFFFFF));
  }
}
