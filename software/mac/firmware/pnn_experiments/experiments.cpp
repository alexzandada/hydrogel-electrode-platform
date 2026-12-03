#include "board.h"
#include "protocol.h"
#include "rainbow_heartbeat.h"
#include "segment.h"
#include "device_settings.h"
#include "voltage_control.h"
#include "voltage_trim.h"
#ifndef PNN_FIXTURE_TEST
#include <FlashStorage.h>
FlashStorage(epxSettings, experiment::SavedSettings);
#endif

// USB/ADC routines are based on pnn_usb_bench; this sketch owns the configurable sequencer.
namespace {
using namespace pnn;
using namespace runtime;

constexpr uint16_t kOffMaxMv = 1000;
constexpr uint32_t kEna = 1ul << 10;
constexpr uint32_t kHostTimeoutUs = 800000, kAdcTimeoutUs = 12000;
constexpr uint64_t kArmTimeoutUs = 30000000, kLeaseTimeoutUs = 900000000;
constexpr uint64_t kBlankUs = 10000;
constexpr size_t kTxCapacity = 96;
constexpr uint8_t kUsbPacketsPerBurst = 8;
// The experiment rail uses the same bounded trim and verified sampling window
// as the fixture. EPX1 protects each measured channel independently.
constexpr uint16_t kFixtureTargetToleranceMv = 75;
experiment::VoltageTrim voltageTrim;
// PGA=1、50 mΩ 分流器的名义换算。保护不依赖上位机继续运行。
#ifdef PNN_FIXTURE_TEST
constexpr int32_t kRawDeltaLimit = 192000; // 总码差约 549 mA。
constexpr int32_t kChannelRawDeltaLimit = 43700; // 单路约 125 mA。
constexpr uint16_t kMinimumExcitationDacCode = 1023;
constexpr uint64_t kRampDownUs = 500000;
// Check actual voltage rather than shortening this guard to match one measured
// discharge curve. Added bleeders and connected loads can change its duration.
constexpr uint64_t kOffDischargeTimeoutUs = 20000000;
#else
// 每个采样通道独立保护，首次上电默认名义500mA。
constexpr int32_t kRawDeltaLimit = experiment::rawLimitForMa(experiment::DefaultCurrentLimitMa);
constexpr uint64_t kOffDischargeTimeoutUs = 5000000;
#endif

uint32_t currentLimitMa = experiment::DefaultCurrentLimitMa;
int32_t rawDeltaLimit = kRawDeltaLimit;
uint8_t tripChannel = 0;
uint32_t tripRaw = 0;

BoundedI2c bus;
Mcp23017<BoundedI2c> mcp(bus);
BoundedSpi spi;
Ads131m08<BoundedSpi> ads(spi);
RainbowHeartbeat heartbeat;
Clock64 clock64;
Timeline timeline;
Context context;
struct PacketBuffer { uint8_t bytes[88]; uint8_t size; };
Ring<PacketBuffer, kTxCapacity> tx;
PacketBuffer sending{};
size_t sent = 0;
uint8_t usbChunk[64];
size_t usbUsed = 0;
uint8_t fullUsbPackets = 0;
uint32_t usbPartialSince = 0;

experiment::Segment segment;
wire::Decoder decoder;
uint32_t session = 0, packetSequence = 0, sampleSequence = 0, lease = 0;
uint16_t nextIndex = 0, pulse = 0;
uint64_t leaseUntil = 0, configuredAt = 0, armUntil = 0;
uint64_t lastHost = 0, deadline = 0, powerSince = 0, goodSince = 0, pulseEnd = 0;
uint64_t lastVexc = 0, captureSince = 0, offSince = 0;
uint16_t vexcMv = 0, captureDacCode = 0;
Reason fault = Reason::None, stopReason = Reason::None;
EventKind terminal = EventKind::Stopped;
bool pinsOk = false, busReady = false, adcRunning = false, ready = false;
bool streaming = false, armed = false, enaReleased = false, configured = false;
bool keyDown = false, keyReleased = false, clearOk = true, wasConnected = false;
uint32_t keyChange = 0;
enum class RouteAction : uint8_t { Idle, SetA, SetB, ReadA, ReadB, CloseA, CloseB, VerifyA, VerifyB };
RouteAction routeAction = RouteAction::Idle;
enum class AfterRoute : uint8_t { Lower, On, Off, RampDown };
AfterRoute afterRoute = AfterRoute::Lower;
uint16_t pendingUpper = 0;
uint8_t pendingLower = 0, routeA = 0, routeB = 0, direct = 0;
volatile uint32_t drdyCount = 0, drdyTime = 0;
uint32_t consumed = 0, lastFrame = 0, lostEdges = 0;
uint64_t zeroStart = 0;
uint8_t warmup = 8, zeros = 0;
uint32_t maxReadUs = 0, maxEncodeUs = 0;
uint32_t sampleIntervalUs = kSampleIntervalUs;
int32_t zeroSum[5]{}, zeroCode[5]{};

uint64_t nowUs() { return clock64.extend(captureMicros()); }
bool hostOpen() { return USBDevice.configured() && Serial.dtr(); }

void onDrdy() { ++drdyCount; drdyTime = captureMicros(); }

uint64_t publish(Stage stage, uint16_t upper, uint8_t lower, bool confirmed) {
  context.stage = stage;
  context.upper = upper;
  context.lower = lower;
  context.routesConfirmed = confirmed;
  ++context.version;
  const uint64_t at = nowUs();
  timeline.push(at, context);
  return at;
}

bool queuePacket(uint8_t type, const uint8_t *payload, size_t size) {
  PacketBuffer p{};
  p.size = uint8_t(wire::packet(type, session, packetSequence, payload, size, p.bytes, sizeof(p.bytes)));
  if (!p.size || !tx.push(p)) return false;
  ++packetSequence;
  return true;
}

bool event(EventKind kind, Reason reason = Reason::None, uint32_t arg0 = 0, uint32_t arg1 = 0) {
  Event e;
  e.timeUs = nowUs();
  e.kind = kind;
  e.reason = reason;
  e.context = context;
  e.arg0 = arg0;
  e.arg1 = arg1;
  uint8_t payload[40];
  return queuePacket(wire::EventPacket, payload, wire::encodeEvent(e, payload, sizeof(payload)));
}

void clearTx() {
  tx.clear();
  sending.size = 0;
  sent = 0;
  usbUsed = 0;
  fullUsbPackets = 0;
}

void pumpTx() {
  // PNN2 帧跨 USB 包连续发送。定期发短包，让电脑及时收到已累积的数据。
  if (!usbUsed) usbPartialSince = micros();
  while (usbUsed < sizeof(usbChunk)) {
    if (!sending.size && !tx.pop(sending)) break;
    const size_t count = min(sizeof(usbChunk) - usbUsed, size_t(sending.size) - sent);
    memcpy(usbChunk + usbUsed, sending.bytes + sent, count);
    usbUsed += count;
    sent += count;
    if (sent == sending.size) { sending.size = 0; sent = 0; }
  }
  const bool endBurst = fullUsbPackets >= kUsbPacketsPerBurst;
  if (!usbUsed || (usbUsed < sizeof(usbChunk) && streaming && !endBurst &&
                   uint32_t(micros() - usbPartialSince) < 3000)) return;
  const size_t limit = endBurst ? sizeof(usbChunk) - 1 : sizeof(usbChunk);
  const size_t count = tryUsbWrite(usbChunk, usbUsed, limit);
  if (!count) return;
  fullUsbPackets = count == sizeof(usbChunk) ? uint8_t(fullUsbPackets + 1) : 0;
  usbUsed -= count;
  if (usbUsed) {
    memmove(usbChunk, usbChunk + count, usbUsed);
    usbPartialSince = micros();
  }
}

void setEnaLow() {
  disableExcitation();
  PORT->Group[0].PINCFG[10].bit.INEN = 1;
  enaReleased = false;
}

bool enaLow() {
  const auto &pa = PORT->Group[0];
  return (pa.DIR.reg & kEna) && !(pa.OUT.reg & kEna) && !(pa.IN.reg & kEna) &&
         pa.PINCFG[10].bit.INEN && !pa.PINCFG[10].bit.PMUXEN && !pa.PINCFG[10].bit.PULLEN;
}

bool closing() { return routeAction >= RouteAction::CloseA; }
bool quiet() { return !streaming && !closing() && !sending.size && !tx.size() && !usbUsed; }
void revoke() { lease = 0; nextIndex = 0; configured = false; }

void setDirect(uint8_t bits) {
  directAllOff();
  for (uint8_t i = 0; i < 3; ++i) {
    const auto &pin = g_APinDescription[kDirect[i]];
    auto &port = PORT->Group[pin.ulPort];
    const uint32_t mask = 1ul << pin.ulPin;
    port.PINCFG[pin.ulPin].bit.INEN = 1;
    if (bits & (1u << i)) port.OUTSET.reg = mask;
  }
}

bool verifyDirect(uint8_t bits) {
  for (uint8_t i = 0; i < 3; ++i) {
    const auto &pin = g_APinDescription[kDirect[i]];
    const auto &port = PORT->Group[pin.ulPort];
    const uint32_t mask = 1ul << pin.ulPin;
    const bool level = bits & (1u << i);
    if (!(port.DIR.reg & mask) || bool(port.OUT.reg & mask) != level ||
        (port.PINCFG[pin.ulPin].bit.INEN && bool(port.IN.reg & mask) != level)) return false;
  }
  return true;
}

void finishCapture(bool routeOff) {
  const bool off = routeOff && enaLow();
  if (!off && fault == Reason::None) fault = Reason::Route;
  ready = ready && off;
  if (fault != Reason::None || terminal != EventKind::Completed || segment.last) revoke();
  else { nextIndex = segment.index + 1; leaseUntil = nowUs() + kLeaseTimeoutUs; }
  publish(fault != Reason::None ? Stage::Fault :
          terminal == EventKind::Completed ? Stage::Complete : Stage::Idle, 0, 0, off);
  if (streaming && hostOpen()) {
    event(fault != Reason::None ? EventKind::Fault : terminal, fault != Reason::None ? fault : stopReason,
          fault == Reason::Overcurrent ? tripChannel : lostEdges,
          fault == Reason::Overcurrent ? tripRaw : ads.crcErrors);
  } else if (!hostOpen()) clearTx();
  streaming = false;
  routeAction = RouteAction::Idle;
}

void stopCapture(EventKind kind, Reason reason = Reason::None) {
  // GPIO shutdown always precedes attempts to use the I2C bus.
  setEnaLow();
  if (pinsOk) setDirect(0); else directAllOff();
  armed = false;
  if (fault == Reason::None && kind == EventKind::Fault) fault = reason;
  if (kind != EventKind::Completed || reason != Reason::None) revoke();
  if (closing()) {
    if (kind != EventKind::Completed) { terminal = kind; stopReason = reason; }
    return;
  }
  terminal = kind;
  stopReason = reason;
  publish(fault != Reason::None ? Stage::Fault : Stage::Idle, 0, 0, false);
  clearOk = pinsOk && verifyDirect(0);
  if (busReady) routeAction = RouteAction::CloseA;
  else finishCapture(false);
}

void fail(Reason reason) {
  if (fault == Reason::None) stopCapture(EventKind::Fault, reason);
}

bool writeDacCode(uint16_t code) {
  if (code > 1023 || !DAC->CTRLA.bit.ENABLE || DAC->STATUS.bit.SYNCBUSY) return false;
  DAC->DATA.reg = code;
  const uint32_t start = micros();
  while (DAC->STATUS.bit.SYNCBUSY)
    if (uint32_t(micros() - start) >= 2000) return false;
  return DAC->DATA.reg == code;
}

bool setDacAtIdle(uint16_t code) {
  return enaLow() && writeDacCode(code);
}

void finishInitializationFault(Reason why) {
  fail(why);
  if (pinsOk) digitalWrite(kLed2, LOW);
}

void initHardware() {
  if (!pinmapMatches() || g_APinDescription[PIN_BUTTON].ulPort != PORTB ||
      g_APinDescription[PIN_BUTTON].ulPin != 22) {
    finishInitializationFault(Reason::NotReady);
    return;
  }
  pinsOk = true;
  safePins();
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  if (!(busReady = bus.begin()) || !mcp.initializeOff()) {
    finishInitializationFault(Reason::Route);
    return;
  }
  if (!initAnalog()) {
    finishInitializationFault(Reason::Voltage);
    return;
  }
  setEnaLow();
  if (!startAdcClock() || !startCaptureClock() || !spi.begin() || !resetAdc() || !ads.configure(uint16_t(sampleIntervalUs * 4))) {
    finishInitializationFault(Reason::Transport);
    return;
  }

  attachInterrupt(digitalPinToInterrupt(kDrdy), onDrdy, FALLING);
  // Capture DRDY before the longer USB service routine; both default to priority 0.
  NVIC_SetPriority(EIC_IRQn, 0);
  NVIC_SetPriority(USB_IRQn, 2);
  const uint32_t mask = __get_PRIMASK();
  __disable_irq();
  synchronizeAdc();
  EIC->INTFLAG.reg = 1ul << 13;
  drdyTime = drdyCount = 0;
  if (!mask) __enable_irq();
  lastFrame = captureMicros();
  adcRunning = true;
  setDirect(0);
  publish(Stage::Idle, 0, 0, true);
}

bool readSample(RawFrame &frame) {
  if (!adcRunning) return false;
  const uint32_t mask = __get_PRIMASK();
  __disable_irq();
  const uint32_t count = drdyCount, at = drdyTime, now = captureMicros();
  if (!mask) __enable_irq();
  const uint64_t extended = clock64.extend(now);
  const uint32_t pending = count - consumed;
  if (!pending) {
    if (uint32_t(now - lastFrame) > kAdcTimeoutUs) fail(Reason::DrdyTimeout);
    return false;
  }
  if (pending != 1) {
    lostEdges += pending - 1;
    consumed = count;
    fail(Reason::Sequence);
    return false;
  }
  consumed = count;
  if (!ads.sample(frame.raw, frame.adcStatus)) {
    fail(ads.error == AdcError::Crc ? Reason::Crc : Reason::Transport);
    return false;
  }
  lastFrame = now;
  if (warmup) { --warmup; return false; }
  if (frame.adcStatus & 0x4000) { fail(Reason::Resync); return false; }
  for (int32_t code : frame.raw) {
    if (code == -8388608 || code == 8388607) { fail(Reason::Saturation); return false; }
  }
  frame.drdy = count;
  frame.timeUs = extended - uint32_t(now - at);
  return true;
}

void serviceAdc() {
  const uint32_t profileStart = captureMicros();
  RawFrame frame;
  if (fault != Reason::None || !readSample(frame)) return;
  const uint32_t readUs = captureMicros() - profileStart;
  if (readUs > maxReadUs) maxReadUs = readUs;
  if (zeros < 32) {
    if (!zeros) zeroStart = frame.timeUs;
    for (uint8_t ch = 0; ch < 5; ++ch) zeroSum[ch] += frame.raw[ch];
    if (++zeros == 32) {
      const uint64_t elapsed = frame.timeUs - zeroStart;
      const uint32_t expected = 31 * sampleIntervalUs;
      if (elapsed < expected * 95 / 100 || elapsed > expected * 105 / 100) {
        fail(Reason::Sequence);
        return;
      }
      for (uint8_t ch = 0; ch < 5; ++ch) zeroCode[ch] = zeroSum[ch] / 32;
      ready = true;
    }
  }
  if (enaReleased) {
#ifdef PNN_FIXTURE_TEST
    int32_t total = 0;
    for (uint8_t ch = 0; ch < 5; ++ch) {
      const int32_t delta = frame.raw[ch] - zeroCode[ch];
      if (delta > kChannelRawDeltaLimit || delta < -kChannelRawDeltaLimit) {
        fail(Reason::Overcurrent); return;
      }
      total += delta < 0 ? -delta : delta;
    }
    if (total > rawDeltaLimit) { fail(Reason::Overcurrent); return; }
#else
    const uint8_t channel = experiment::overcurrentChannel(frame.raw, zeroCode, rawDeltaLimit);
    if (channel) {
      const int32_t delta = frame.raw[channel - 1] - zeroCode[channel - 1];
      tripChannel = channel;
      tripRaw = delta < 0 ? -delta : delta;
      fail(Reason::Overcurrent);
      return;
    }
#endif
  }
  if (!streaming || closing()) return;

  Sample s;
  if (!timeline.at(frame.timeUs, s.context)) {
    // 建立采集时忽略早于 CONFIGURED 的那一帧。
    if (frame.timeUs < captureSince) return;
    fail(Reason::Timestamp);
    return;
  }
  s.timeUs = frame.timeUs;
  s.sequence = sampleSequence;
  s.drdy = frame.drdy;
  s.flags = Uncalibrated;
  if (!s.context.routesConfirmed) s.flags |= RoutesUnknown;
  if (s.context.stage == Stage::Pulse) s.flags |= ValidWindow;
  s.voltageMv = vexcMv; // D1 最近读数，仅供诊断，时间基准不同于五路 ADC。
  s.adcStatus = frame.adcStatus;
  memcpy(s.raw, frame.raw, sizeof(s.raw));
  uint8_t payload[68];
  if (tx.size() >= kTxCapacity - 2 || !queuePacket(wire::SamplePacket, payload,
                                        wire::encodeSample(s, payload, sizeof(payload)))) {
    fail(Reason::SampleOverflow);
    return;
  }
  ++sampleSequence;
  const uint32_t encodeUs = captureMicros() - profileStart - readUs;
  if (encodeUs > maxEncodeUs) maxEncodeUs = encodeUs;
}

void serviceAdcDuringI2c() {
  // I²C 仍由当前事务持有。回调只能读 ADC，故障仅标记后续的清路由动作。
  if (drdyCount != consumed) serviceAdc();
}

void transition(Stage stage, uint16_t upper, uint8_t lower, bool confirmed = true) {
  publish(stage, upper, lower, confirmed);
  if (streaming && !event(EventKind::Transition)) fail(Reason::EventOverflow);
}

void requestRoutes(uint16_t upper, uint8_t lower, AfterRoute next, bool powerOff = false) {
  pendingUpper = upper;
  pendingLower = lower;
  afterRoute = next;
  routeBytes(upper, lower, direct, routeA, routeB);
  routeAction = RouteAction::SetA;
  transition(next == AfterRoute::Lower ? Stage::LowerSettle :
             next == AfterRoute::On ? Stage::Settling :
             next == AfterRoute::RampDown ? Stage::OpenRoutes : Stage::Rest, 0, 0, false);
  if (powerOff) setEnaLow();
  if (!upper && !closing()) setDirect(0);
}

bool finalRest = false;

void routeApplied() {
  routeAction = RouteAction::Idle;
  const uint64_t now = nowUs();
  if (afterRoute == AfterRoute::Lower) {
    deadline = now + 10000;
    transition(Stage::LowerSettle, 0, pendingLower);
  } else if (afterRoute == AfterRoute::On) {
    deadline = now + kBlankUs;
    goodSince = 0;
    if (deadline >= pulseEnd) { fail(Reason::Timestamp); return; }
    transition(Stage::Settling, pendingUpper, pendingLower);
  } else if (afterRoute == AfterRoute::RampDown) {
    deadline = now + kBlankUs;
    transition(Stage::OpenRoutes, 0, 0);
  } else {
    deadline = now + uint64_t(segment.offMs + (finalRest ? segment.restMs : 0)) * 1000;
    transition(Stage::Rest, 0, pendingLower);
  }
}

void serviceRoutes() {
  uint8_t pins = 0;
  bool ok = true;
  // One bounded bus operation per state. ADC may initiate a shutdown inside onWait.
  const auto action = routeAction;
  switch (action) {
    case RouteAction::SetA: ok = bus.writeReg(0x14, routeA); break;
    case RouteAction::SetB: ok = bus.writeReg(0x15, routeB); break;
    case RouteAction::ReadA: ok = bus.readReg(0x12, pins) && pins == routeA; break;
    case RouteAction::ReadB: ok = bus.readReg(0x13, pins) && pins == routeB; break;
    case RouteAction::CloseA:
      clearOk = bus.writeReg(0x14, 0) && clearOk;
      routeAction = RouteAction::CloseB;
      return;
    case RouteAction::CloseB:
      clearOk = bus.writeReg(0x15, 0) && clearOk;
      routeAction = RouteAction::VerifyA;
      return;
    case RouteAction::VerifyA:
      clearOk = bus.readReg(0x12, pins) && pins == 0 && clearOk;
      routeAction = RouteAction::VerifyB;
      return;
    case RouteAction::VerifyB:
      finishCapture(bus.readReg(0x13, pins) && pins == 0 && clearOk);
      return;
    default: return;
  }
  if (action != routeAction) return;
  if (!ok) { fail(Reason::Route); return; }
  if (action == RouteAction::SetB) setDirect(direct);
  if (action == RouteAction::ReadB) {
    if (!verifyDirect(direct)) fail(Reason::Route);
    else routeApplied();
  } else routeAction = RouteAction(uint8_t(action) + 1);
}

void beginSegment() {
  armed = false;
  pulse = 0;
  offSince = nowUs();
  deadline = offSince + 10000;
  context.sample = 0;
  transition(Stage::OffGuard, 0, 0);
  if (!closing() && !event(EventKind::Started)) fail(Reason::EventOverflow);
}

void pulseOn(uint64_t now) {
  context.sample = ++pulse;
  pulseEnd = now + uint64_t(segment.onMs) * 1000;
  requestRoutes(segment.upper, segment.lower, AfterRoute::On);
}

void beginRest() {
  finalRest = true;
  requestRoutes(0, 0, AfterRoute::Off, true);
}

#ifdef PNN_FIXTURE_TEST
void requestRampDown() {
  if (!enaReleased || !context.routesConfirmed ||
      context.upper != segment.upper || context.lower != segment.lower) {
    fail(Reason::Route); return;
  }
  requestRoutes(0, 0, AfterRoute::RampDown);
}

void beginRampDown() {
  if (!enaReleased || !context.routesConfirmed || context.upper || context.lower) {
    fail(Reason::Route); return;
  }
  // This feedback network is inverted: DAC 1023 gives the LOWEST VEXC.
  // All routes have been read back OFF and given 10 ms to settle before DAC.
  captureDacCode = kMinimumExcitationDacCode;
  if (!writeDacCode(captureDacCode)) { fail(Reason::Voltage); return; }
  deadline = nowUs() + kRampDownUs;
  transition(Stage::RampDown, 0, 0);
}
#endif

void servicePulse(uint64_t now) {
  if (!streaming || armed || routeAction != RouteAction::Idle) return;
  const auto &pa = PORT->Group[0];
  if (enaReleased && ((pa.DIR.reg & kEna) || pa.PINCFG[10].bit.PMUXEN ||
                      pa.PINCFG[10].bit.PULLEN || !DAC->CTRLA.bit.ENABLE ||
                      DAC->DATA.reg != captureDacCode)) { fail(Reason::Voltage); return; }
  switch (context.stage) {
    case Stage::OffGuard:
      if (now - offSince > kOffDischargeTimeoutUs || !enaLow()) { fail(Reason::Voltage); return; }
      if (now < deadline || !lastVexc || now - lastVexc > 20000 || vexcMv > kOffMaxMv) return;
      // Start conservatively, then verify feedback before any upper closes.
      captureDacCode = experiment::fixtureInitialDacCode(segment.mv, estimatedDacCode(segment.mv));
      if (!setDacAtIdle(captureDacCode)) {
        fail(Reason::Voltage); return;
      }
      voltageTrim.reset(captureDacCode);
      requestRoutes(0, segment.lower, AfterRoute::Lower);
      break;
    case Stage::LowerSettle:
      if (now < deadline) return;
      if (!enaLow()) { fail(Reason::Voltage); return; }
      // Closing the return can perturb the residual voltage around the off
      // boundary. Keep ENA low and wait for a fresh in-range reading instead
      // of turning a single ADC excursion into a latched fault.
      if (!lastVexc || now-lastVexc > 20000 || vexcMv > kOffMaxMv) {
        if (now-deadline > 5000000) fail(Reason::Voltage);
        return;
      }
      PORT->Group[0].DIRCLR.reg = kEna;
      enaReleased = true;
      powerSince = now; goodSince = 0;
      transition(Stage::PowerSettle, 0, segment.lower);
      break;
    case Stage::PowerSettle:
      if (now - powerSince > 600000) { fail(Reason::Voltage); return; }
      if (vexcMv < segment.mv - kFixtureTargetToleranceMv ||
          vexcMv > segment.mv + kFixtureTargetToleranceMv ||
          !voltageTrim.within(segment.mv, 25)) goodSince = 0;
      else if (!goodSince) goodSince = now;
      else if (now - goodSince >= 50000) pulseOn(now);
      break;
    case Stage::Settling:
      if (now >= pulseEnd) { fail(Reason::Timestamp); return; }
      if (now < deadline) return;
      // A load step can briefly pull the rail below the normal 4.4 V window.
      // Keep current/overvoltage protection active and withhold valid samples
      // until fresh readings stay in range for 10 ms, within a 100 ms bound.
      if (!lastVexc || now-lastVexc > 20000 ||
          vexcMv < segment.mv-kFixtureTargetToleranceMv ||
          vexcMv > segment.mv+kFixtureTargetToleranceMv)
        goodSince = 0;
      else if (!goodSince) goodSince = now;
      else if (now-goodSince >= 10000) {
        transition(Stage::Pulse, segment.upper, segment.lower);
        return;
      }
      if (now-deadline > 90000) fail(Reason::Voltage);
      break;
    case Stage::Pulse:
      if (now < pulseEnd) return;
      if (pulse == segment.count) {
#ifdef PNN_FIXTURE_TEST
        requestRampDown();
#else
        beginRest();
#endif
      }
      else requestRoutes(0, segment.lower, AfterRoute::Off);
      break;
#ifdef PNN_FIXTURE_TEST
    case Stage::OpenRoutes:
      if (now >= deadline) beginRampDown();
      break;
    case Stage::RampDown:
      if (now >= deadline) beginRest();
      break;
#endif
    case Stage::Rest:
      if (now < deadline) return;
      if (finalRest) {
        if (!enaLow()) fail(Reason::Voltage);
        else if (lastVexc && now - lastVexc <= 20000 && vexcMv <= kOffMaxMv)
          stopCapture(EventKind::Completed);
        else if (now - deadline > kOffDischargeTimeoutUs) fail(Reason::Voltage);
      }
      else pulseOn(now);
      break;
    default: break;
  }
}

void serviceKey(uint32_t now) {
  if (!pinsOk || !streaming || closing()) return;
  const bool down = !digitalRead(PIN_BUTTON);
  if (down != keyDown) { keyDown = down; keyChange = now; }
  if (!down && uint32_t(now - keyChange) >= 40) keyReleased = true;
  if (!down || !keyReleased) return;
  if (uint32_t(now - keyChange) >= 30) {
    keyReleased = false;
    stopCapture(EventKind::Stopped);
  }
}

void monitorVexc(uint64_t now) {
  if (!ready || fault != Reason::None || closing() || now - lastVexc < 5000) return;
  lastVexc = now;
  uint16_t raw;
  if (!readVexc(raw)) { fail(Reason::Voltage); return; }
  vexcMv = uint32_t(raw) * 19767u / 4096u;
  bool settlingVoltage = context.stage == Stage::PowerSettle;
  settlingVoltage = settlingVoltage || context.stage == Stage::Settling || context.stage == Stage::RampDown;
  const uint16_t highLimit = experiment::fixtureHighLimitMv(segment.mv);
  if (enaReleased && (vexcMv > highLimit ||
      (!settlingVoltage && vexcMv < segment.mv - kBenchLowMarginMv)))
    fail(Reason::Voltage);
  // Adjust only while the rail or selected load is settling. Once the valid
  // window starts, hold the DAC constant throughout the measurement.
  if (fault == Reason::None && enaReleased &&
      ((context.stage == Stage::PowerSettle && now - powerSince >= 50000) ||
       context.stage == Stage::Settling)) {
    uint16_t code = captureDacCode;
    if (voltageTrim.update(now, vexcMv, segment.mv, code)) {
      captureDacCode = code;
      if (!writeDacCode(code)) fail(Reason::Voltage);
    }
  }
}

void sendInfo(uint32_t id) {
  if (!quiet() || configured) return;
  session = id; packetSequence = 0;
  uint8_t payload[48];
  wire::Writer w(payload, sizeof(payload));
  w.u32(experiment::Signature); w.u16(uint16_t(fault));
  w.u8(ready && fault == Reason::None); w.u8(enaLow() && context.routesConfirmed);
  w.u16(vexcMv); w.u16(experiment::MinMv); w.u16(experiment::MaxMv);
  w.u16(experiment::StepMv); w.u32(rawDeltaLimit);
  w.u32(sampleIntervalUs);
  w.u32(maxReadUs); w.u32(maxEncodeUs);
#ifdef PNN_FIXTURE_TEST
  w.u32(7);
#else
  w.u32(7 | 256 | 512 | 1024); // Combined settings, per-channel limit, persistent settings.
  w.u32(currentLimitMa);
  w.u32(experiment::MinCurrentLimitMa); w.u32(experiment::MaxCurrentLimitMa);
#endif
  queuePacket(wire::InfoPacket, payload, w.size);
}

void setSampleRate(const wire::View &msg) {
  // Never change clocks inside a run, between its leased steps, or with routes on.
  if (!quiet() || configured || lease || fault != Reason::None || !enaLow() ||
      !context.routesConfirmed || context.upper || context.lower ||
      (msg.length != 4 && msg.length != 8)) return;
  wire::Reader r(msg.payload, msg.length);
  const uint32_t interval = r.u32();
  const uint32_t limit = msg.type == 22 && msg.length == 8 ? r.u32() : currentLimitMa;
  if (!r.end() || !experiment::validDeviceSettings(interval, limit)) {
    sendInfo(msg.session);
    return;
  }
  bool changed = interval != sampleIntervalUs || limit != currentLimitMa;
#ifndef PNN_FIXTURE_TEST
  changed = changed || !experiment::validSavedSettings(epxSettings.read());
#endif
  if (changed) {
    ready = false; adcRunning = false;
    NVIC_DisableIRQ(EIC_IRQn);
    const bool ok = resetAdc() && ads.configure(uint16_t(interval * 4));
    if (!ok) {
      NVIC_EnableIRQ(EIC_IRQn);
      fail(Reason::Transport);
      return;
    }
#ifndef PNN_FIXTURE_TEST
    // Flash writes only occur with all routes and ENA off. Pause acquisition,
    // then synchronize and acquire fresh zeros before reporting ready.
    const auto saved = experiment::savedSettings(interval, limit);
    const uint32_t mask = __get_PRIMASK();
    __disable_irq();
    epxSettings.write(saved);
    if (!mask) __enable_irq();
    const auto readback = epxSettings.read();
    if (!experiment::validSavedSettings(readback) ||
        readback.interval != interval || readback.currentMa != limit) {
      NVIC_EnableIRQ(EIC_IRQn);
      fail(Reason::SettingsStorage);
      sendInfo(msg.session);
      return;
    }
#endif
    sampleIntervalUs = interval;
    warmup = 8; zeros = 0; zeroStart = 0;
    memset(zeroSum, 0, sizeof(zeroSum)); memset(zeroCode, 0, sizeof(zeroCode));
    maxReadUs = maxEncodeUs = lostEdges = consumed = 0;
    synchronizeAdc();
    EIC->INTFLAG.reg = 1ul << 13;
    drdyTime = drdyCount = 0;
    lastFrame = captureMicros();
    adcRunning = true;
    NVIC_EnableIRQ(EIC_IRQn);
  }
#ifndef PNN_FIXTURE_TEST
  // Update only after every field and the ADC reconfiguration have succeeded.
  currentLimitMa = limit;
  rawDeltaLimit = experiment::rawLimitForMa(limit);
#endif
  sendInfo(msg.session);
}

void configure(const wire::View &msg) {
  if (!quiet() || configured) return;
  experiment::Segment draft;
  const uint64_t now = nowUs();
  Reason reason = Reason::None;
  if (fault != Reason::None) reason = fault;
  else if (!ready || !enaLow() || !context.routesConfirmed) reason = Reason::NotReady;
  else if (!experiment::decode(msg.payload, msg.length, draft) ||
      (draft.index == 1 ? lease != 0 :
       !lease || lease != draft.run || draft.index != nextIndex || now > leaseUntil)) reason = Reason::Config;
  session = msg.session;
  packetSequence = sampleSequence = 0;
  if (reason == Reason::None) {
    segment = draft;
    context.round = draft.index;
    context.pattern = draft.pattern;
    context.phase = Phase(draft.phase);
    context.sample = 0;
    configuredAt = now;
    configured = true;
  }
  event(EventKind::Configured, reason, experiment::Signature, wire::crc32(msg.payload, msg.length));
}

void startSegment() {
  if (!configured || !quiet() || fault != Reason::None || !ready || !enaLow()) return;
  const uint64_t now = nowUs();
  if (now - configuredAt > 3000000 || (segment.index > 1 && now > leaseUntil)) {
    revoke(); return;
  }
  configured = false; finalRest = false;
  timeline.clear();
  // Use the first timeline entry itself as the acquisition boundary. A DRDY
  // between two separate clock reads must not fall into an unlabelled gap.
  captureSince = lastHost = publish(Stage::Idle, 0, 0, true);
  streaming = true;
  keyDown = !digitalRead(PIN_BUTTON); keyChange = millis(); keyReleased = false;
  // 本地电阻板验证版：已确认的网页 START 直接建立会话并开始。
  // 后续步骤继续校验 run ID 和连续步骤号；板上按键仍可停止。
  armed = false;
  lease = segment.run;
  beginSegment();
}

void serviceCommands() {
  wire::View msg;
  for (uint8_t n = 0; n < 64 && Serial.available(); ++n) {
    // USB command handling shares the main loop with the selected-rate ADC.
    // Drain a pending frame before parsing another byte or encoding its reply.
    if (drdyCount != consumed) serviceAdc();
    if (!decoder.feed(uint8_t(Serial.read()), msg) || msg.sequence || !msg.session) continue;
    if (msg.type == wire::ConfigPacket) { configure(msg); continue; }
    if (msg.type == 21) { setSampleRate(msg); continue; }
#ifndef PNN_FIXTURE_TEST
    if (msg.type == 22 && msg.length == 8) { setSampleRate(msg); continue; }
#endif
    if (msg.length) continue;
    if (msg.type == wire::InfoRequest) sendInfo(msg.session);
    else if (msg.type == wire::StopPacket && msg.session == session) {
      revoke();
      if (streaming) stopCapture(EventKind::Stopped);
    } else if (msg.session == session) {
      if (msg.type == wire::StartPacket) {
        // A fault between CONFIG and START must reach the waiting host even
        // though capture has not started and there is no streaming mailbox.
        if (fault != Reason::None && quiet())
          event(EventKind::Fault, fault, lostEdges, ads.crcErrors);
        else startSegment();
      }
      else if (msg.type == wire::HeartbeatPacket && streaming) lastHost = nowUs();
    }
  }
}
}

void setupExperiments() {
  setEnaLow(); directAllOff();
#ifndef PNN_FIXTURE_TEST
  const auto saved = epxSettings.read();
  if (experiment::validSavedSettings(saved)) {
    sampleIntervalUs = saved.interval;
    currentLimitMa = saved.currentMa;
    rawDeltaLimit = experiment::rawLimitForMa(currentLimitMa);
  }
#endif
  Serial.begin(115200);
  heartbeat.begin(millis());
  initHardware();
  bus.onWait = serviceAdcDuringI2c;
}

void loopExperiments() {
  const bool connected = hostOpen();
  if (!connected && wasConnected) {
    revoke();
    if (streaming) stopCapture(EventKind::Stopped, enaReleased ? Reason::HostTimeout : Reason::None);
    decoder.clear();
    clearTx();
  }
  wasConnected = connected;
  const uint32_t previouslyConsumed = consumed;
  serviceAdc();
  // The LED blocks interrupts briefly. Refresh just after a DRDY frame is read,
  // or keep the heartbeat running when an ADC fault has already stopped capture.
  if (consumed != previouslyConsumed || fault != Reason::None) heartbeat.tick(millis());
  if (connected) serviceCommands();
  const uint64_t now = nowUs();
  if (configured && now - configuredAt > 3000000) revoke();
  if (!streaming && !configured && lease && now > leaseUntil) revoke();
  if (streaming && !closing()) {
    if (now - lastHost > kHostTimeoutUs) fail(Reason::HostTimeout);
    else if (armed && now > armUntil) stopCapture(EventKind::Stopped, Reason::Aborted);
  }
  monitorVexc(now);
  serviceKey(millis());
  servicePulse(nowUs());
  if (routeAction != RouteAction::Idle) serviceRoutes();
  if (connected) pumpTx();
  if (pinsOk) {
    digitalWrite(kLed1, armed || enaReleased ? LOW : HIGH);
    digitalWrite(kLed2, armed || (fault != Reason::None && (millis() / 250) % 2) ? LOW : HIGH);
  }
}
