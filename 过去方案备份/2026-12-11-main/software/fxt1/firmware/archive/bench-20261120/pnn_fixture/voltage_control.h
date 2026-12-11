#pragma once
#include <stdint.h>

namespace pnn {
constexpr uint16_t kBenchMinTargetMv = 3000;
constexpr uint16_t kBenchDefaultMv = 5000;
constexpr uint16_t kBenchMaxTargetMv = 9000;
constexpr uint16_t kBenchStepMv = 100;
constexpr uint16_t kBenchLowMarginMv = 600;
constexpr uint16_t kBenchHighMarginMv = 400;

inline int32_t estimatedDacCode(uint16_t targetMv) {
  // 本板拟合：DAC 1023→3.267 V，896→2.871 V。VEXC 随 VDAC 反向变化。
  // 0.396 V / 127 码 × 3.16 ≈ 9.854 mV/码，保留已实测的 5 V 对应 683 码。
  constexpr int32_t kUvPerCode = 9854;
  const int32_t deltaUv = (int32_t(kBenchDefaultMv) - targetMv) * 1000;
  const int32_t rounding = deltaUv < 0 ? -kUvPerCode / 2 : kUvPerCode / 2;
  return 683 + (deltaUv + rounding) / kUvPerCode;
}

inline bool benchDacCode(uint16_t targetMv, uint16_t &code) {
  if (targetMv < kBenchMinTargetMv || targetMv > kBenchMaxTargetMv ||
      targetMv % kBenchStepMv) return false;
  const int32_t estimate = estimatedDacCode(targetMv);
  if (estimate < 0 || estimate > 1023) return false;
  code = uint16_t(estimate);
  return true;
}

class PanelButton {
 public:
  enum class Event : uint8_t { None, Press, ShortRelease, Hold, Repeat };

  Event update(bool down, uint32_t now, uint32_t repeatMs = 0) {
    if (down != raw_) {
      raw_ = down;
      changed_ = now;
    }
    if (uint32_t(now - changed_) < 20) return Event::None;

    if (!raw_) {
      // 开机先确认松开，才承认一次按下。长按松开时不再触发短按。
      const bool shortPress = tracking_ && !held_;
      released_ = true;
      stableDown_ = tracking_ = false;
      return shortPress ? Event::ShortRelease : Event::None;
    }
    if (!stableDown_) {
      stableDown_ = true;
      if (!released_) return Event::None;
      tracking_ = true;
      held_ = false;
      actionAt_ = now;
      return Event::Press;
    }
    if (!tracking_) return Event::None;

    const uint32_t elapsed = now - actionAt_;
    if (!held_ && elapsed >= 600) {
      held_ = true;
      actionAt_ = now;
      return Event::Hold;
    }
    if (held_ && repeatMs && elapsed >= repeatMs) {
      actionAt_ = now;
      return Event::Repeat;
    }
    return Event::None;
  }

  bool down() const { return stableDown_; }
  void cancelPress() { tracking_ = false; }

 private:
  uint32_t changed_ = 0, actionAt_ = 0;
  bool raw_ = false, released_ = false, stableDown_ = false;
  bool tracking_ = false, held_ = false;
};

class TripleTap {
 public:
  bool update(PanelButton::Event action, uint32_t now) {
    using KeyEvent = PanelButton::Event;
    // 只数消抖后完成的短按。三次必须在第一次松手后的 1.2 秒内完成。
    if (action == KeyEvent::Hold || (count_ && uint32_t(now - firstTap_) > 1200))
      reset();
    if (action != KeyEvent::ShortRelease) return false;
    if (!count_) firstTap_ = now;
    if (++count_ != 3) return false;
    reset();
    return true;
  }

  void reset() { count_ = 0; }

 private:
  uint32_t firstTap_ = 0;
  uint8_t count_ = 0;
};
}
