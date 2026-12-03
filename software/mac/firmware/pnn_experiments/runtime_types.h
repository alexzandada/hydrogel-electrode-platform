#pragma once
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string.h>

namespace runtime {
constexpr uint16_t MaxPatterns = 16, MaxSteps = 128;
enum class Phase : uint8_t { None=0, Train=1, Test=2, Calibration=3 };
enum class Stage : uint8_t { Idle=0, OffGuard=1, LowerSettle=2, PowerSettle=3,
                            Settling=4, Pulse=5, Rest=6, Complete=7, Fault=8,
                            RampDown=9, OpenRoutes=10 };
enum class Reason : uint16_t { None=0, NotIntegrated=1, NotReady=2, Config=3, Busy=4,
  Route=5, Voltage=6, Transport=7, Crc=8, Sequence=9, Timestamp=10, Saturation=11,
  Overcurrent=12, SampleOverflow=13, EventOverflow=14, DrdyTimeout=15, HostTimeout=16,
  Resync=17, Aborted=18, SettingsStorage=19 };
enum class EventKind : uint16_t { Configured=1, Started=2, Transition=3, Stopped=4,
                                 Completed=5, Fault=6, Gap=7 };
enum Flag : uint32_t { ValidWindow=1, CrcBad=2, Gap=4, Clipped=8, Uncalibrated=16,
                       Simulated=32, RoutesUnknown=64, StatusBad=128 };
struct Pattern { uint16_t id=0, upper=0; uint8_t lower=0; };
struct Step { uint16_t pattern=0; Phase phase=Phase::None; uint32_t round=0, sample=0; };
struct Calibration {
  uint32_t id=0;
  bool measured=false;
  int32_t offset[5]={};
  float ampsPerCode[5]={};
};
struct Config {
  // 电压、电流限值和校准系数必须由实验配置明确给出，零值不能作为实物默认值。
  uint32_t session=0, clockHz=8000000;
  uint16_t osr=4096;
  uint8_t pga=1;
  uint16_t voltageMv=0, voltageToleranceMv=0;
  uint32_t offGuardUs=5000, lowerSettleUs=10000, powerSettleUs=100000;
  uint32_t settleUs=10000, pulseUs=200000, restUs=1000000;
  uint32_t drdyTimeoutUs=12000, hostTimeoutUs=0;
  bool stopOnHostLoss=true;
  float channelLimitA=0, totalLimitA=0;
  Calibration calibration;
  uint16_t patternCount=0, stepCount=0;
  Pattern patterns[MaxPatterns]; Step steps[MaxSteps];
};
struct Ready { bool initialized=false, benchVerified=false, limitsConfirmed=false; };
struct Context {
  uint32_t version=0, round=0, sample=0;
  uint16_t pattern=0, upper=0; uint8_t lower=0;
  Phase phase=Phase::None; Stage stage=Stage::Idle;
  bool routesConfirmed=false;
};
// 按实际切换完成时刻保存上下文；延后处理的ADC帧仍按DRDY时间归属样本。
class Timeline {
 public:
  void clear() { used_=head_=0; }
  bool push(uint64_t time,const Context &context) {
    if (used_ && time<items_[(head_+used_-1)%32].time) return false;
    if (used_==32) { head_=(head_+1)%32; --used_; }
    items_[(head_+used_)%32]={time,context}; ++used_; return true;
  }
  bool at(uint64_t time,Context &context) const {
    for (size_t i=used_;i>0;--i) {
      const Entry &e=items_[(head_+i-1)%32];
      if (e.time<=time) { context=e.context; return true; }
    }
    return false; // 历史已被覆盖时拒绝猜测标签。
  }
 private:
  struct Entry { uint64_t time; Context context; };
  Entry items_[32]; size_t head_=0,used_=0;
};
struct RawFrame {
  // timeUs必须取自DRDY捕获时刻，而不是SPI读完或USB发送时刻。
  uint64_t timeUs=0; uint32_t drdy=0;
  uint16_t adcStatus=0x011F;
  bool transportOk=true, crcOk=true;
  int32_t raw[5]={};
};
struct Sample {
  uint64_t timeUs=0;
  uint32_t sequence=0, drdy=0, flags=0;
  Context context;
  uint32_t voltageMv=0; uint16_t adcStatus=0;
  int32_t raw[5]={};
};
struct Event {
  uint64_t timeUs=0; EventKind kind=EventKind::Transition; Reason reason=Reason::None;
  Context context; uint32_t arg0=0,arg1=0;
};
template<class T, size_t Capacity> class Ring {
 public:
  bool push(const T &v) {
    if (used_==Capacity) return false;
    items_[(head_+used_)%Capacity]=v; ++used_; if (used_>peak) peak=used_; return true;
  }
  bool pop(T &v) { if (!used_) return false; v=items_[head_]; head_=(head_+1)%Capacity; --used_; return true; }
  void clear() { head_=used_=peak=0; }
  size_t size() const { return used_; }
  size_t peak=0;
 private:
  T items_[Capacity]; size_t head_=0,used_=0;
};
inline bool routesValid(uint16_t upper,uint8_t lower) { return upper<=0x3FFF && lower<=0x1F; }
// 仅接受14+5位；旧图案的第15/16路不得通过截断掩码偷偷映射到新板。
inline void routeBytes(uint16_t upper,uint8_t lower,uint8_t &direct,uint8_t &a,uint8_t &b) {
  direct=upper&7; a=(upper>>3)&255; b=((upper>>11)&7)|(lower<<3);
}
inline bool dacCode(uint16_t mv,uint16_t &code) {
  const float maxV=1.221f*(1+31.6f/5.6f+3.16f);
  const float volts=mv/1000.0f;
  const float raw=(maxV-volts)*1024/(3.16f*3.3f);
  if (!isfinite(raw) || raw<0 || raw>1023) return false;
  code=uint16_t(lroundf(raw)); return true;
}
inline const Pattern *patternFor(const Config &c,uint16_t id) {
  for (uint16_t i=0;i<c.patternCount;++i) if (c.patterns[i].id==id) return &c.patterns[i];
  return nullptr;
}
inline bool validConfig(const Config &c) {
  // 这些是软件格式及最小保护间隔检查，不代表器件已经通过这些电压/电流的实测。
  uint16_t code;
  if (!c.session || c.clockHz!=8000000 || (c.osr!=4096 && c.osr!=1024) || c.pga!=1 ||
      !dacCode(c.voltageMv,code) || !c.voltageToleranceMv || c.voltageToleranceMv>c.voltageMv/4 ||
      !c.patternCount || c.patternCount>MaxPatterns || !c.stepCount || c.stepCount>MaxSteps ||
      c.offGuardUs<5000 || c.lowerSettleUs<10000 || c.powerSettleUs<1000 ||
      !c.pulseUs || c.drdyTimeoutUs<4096 || c.drdyTimeoutUs>1000000 ||
      (c.stopOnHostLoss && c.hostTimeoutUs<10000) ||
      !isfinite(c.channelLimitA) || c.channelLimitA<=0 ||
      !isfinite(c.totalLimitA) || c.totalLimitA<=0 || c.totalLimitA<c.channelLimitA ||
      !c.calibration.id) return false;
  const uint32_t durations[]={c.offGuardUs,c.lowerSettleUs,c.powerSettleUs,c.settleUs,c.pulseUs,c.restUs,c.hostTimeoutUs};
  for (uint32_t t:durations) if (t>3600000000ul) return false;
  for (uint8_t i=0;i<5;++i)
    if (!isfinite(c.calibration.ampsPerCode[i]) || c.calibration.ampsPerCode[i]<=0 ||
        c.calibration.offset[i]<-8388608 || c.calibration.offset[i]>8388607) return false;
  for (uint16_t i=0;i<c.patternCount;++i) {
    if (!routesValid(c.patterns[i].upper,c.patterns[i].lower) || !c.patterns[i].upper || !c.patterns[i].lower) return false;
    for (uint16_t j=0;j<i;++j) if (c.patterns[i].id==c.patterns[j].id) return false;
  }
  for (uint16_t i=0;i<c.stepCount;++i) {
    if (!patternFor(c,c.steps[i].pattern) || !c.steps[i].round || !c.steps[i].sample ||
        c.steps[i].phase<Phase::Train || c.steps[i].phase>Phase::Calibration) return false;
    for (uint16_t j=0;j<i;++j) if (c.steps[i].round==c.steps[j].round && c.steps[i].sample==c.steps[j].sample) return false;
  }
  return true;
}
// 主循环至少每71分钟调用一次，传入原子读取的micros()，把32位回绕扩展为64位。
class Clock64 {
 public:
  uint64_t extend(uint32_t low) {
    if (started_ && low<last_) high_+=uint64_t(1)<<32;
    last_=low; started_=true; return high_|low;
  }
 private: bool started_=false; uint32_t last_=0; uint64_t high_=0;
};
}
