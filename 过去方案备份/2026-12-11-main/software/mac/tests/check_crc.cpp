#include <cassert>
#include <cstring>
#include <random>
#include "../firmware/pnn_experiments/logic.h"
#include "../firmware/pnn_experiments/protocol.h"
#include "../firmware/pnn_experiments/device_settings.h"

int main() {
  static_assert(experiment::rawLimitForMa(200) == 69906, "200 mA default changed");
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
