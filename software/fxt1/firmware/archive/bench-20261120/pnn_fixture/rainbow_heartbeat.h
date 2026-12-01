#pragma once
#include <Arduino.h>
#include <Adafruit_NeoPixel.h>

namespace pnn {
// XIAO 自带的 D11 RGB 灯。仅表示固件正在运行，和 USB 连接、外设自检结果无关。
static_assert(PIN_NEOPIXEL == 11, "Unexpected XIAO onboard RGB pin");
class RainbowHeartbeat {
 public:
  void begin(uint32_t now) {
    pixel_.begin();
    pixel_.setBrightness(kBrightness);
    lastMs_ = now;
    render();
  }
  void tick(uint32_t now) {
    const uint32_t elapsed = now - lastMs_; // millis() 回绕时仍可计算间隔。
    if (elapsed < kFrameMs) return;
    lastMs_ = now;
    phaseMs_ = (phaseMs_ + elapsed % kCycleMs) % kCycleMs;
    render();
  }
  uint32_t frames() const { return frames_; }

 private:
  static constexpr uint32_t kCycleMs = 16000, kFrameMs = 20;
  static constexpr uint8_t kBrightness = 12; // 0～255，限制伽马校正后的输出亮度。
  Adafruit_NeoPixel pixel_{1, PIN_NEOPIXEL, NEO_GRB + NEO_KHZ800};
  uint32_t lastMs_ = 0, phaseMs_ = 0, frames_ = 0;

  void render() {
    const uint16_t hue = uint16_t(phaseMs_ * 65536u / kCycleMs);
    pixel_.setPixelColor(0, pixel_.gamma32(pixel_.ColorHSV(hue)));
    // 单颗灯的数据发送会短暂屏蔽中断；采集时应在读完一帧后从主循环刷新。
    pixel_.show();
    ++frames_;
  }
};
}
