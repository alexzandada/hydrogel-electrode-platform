#pragma once
#include "runtime_types.h"

namespace runtime {
namespace wire {
// 固定小端序、显式字段编码；绝不直接发送C结构体内存。
constexpr size_t HeaderBytes=16, MaxPayload=2048, MaxPacket=MaxPayload+20;
constexpr uint8_t Version=1;
enum Type : uint8_t { SamplePacket=1, EventPacket=2, InfoPacket=3, AckPacket=4,
                     ConfigPacket=16, StartPacket=17, StopPacket=18, HeartbeatPacket=19, InfoRequest=20 };
inline uint32_t crc32(const uint8_t *p,size_t n) {
  static const uint32_t table[16] = {
    0x00000000,0x1DB71064,0x3B6E20C8,0x26D930AC,
    0x76DC4190,0x6B6B51F4,0x4DB26158,0x5005713C,
    0xEDB88320,0xF00F9344,0xD6D6A3E8,0xCB61B38C,
    0x9B64C2B0,0x86D3D2D4,0xA00AE278,0xBDBDF21C};
  uint32_t crc=0xFFFFFFFF;
  for (size_t i=0;i<n;++i) {
    crc^=p[i];
    crc=(crc>>4)^table[crc&15];
    crc=(crc>>4)^table[crc&15];
  }
  return crc^0xFFFFFFFF;
}
class Writer {
 public:
  Writer(uint8_t *data,size_t capacity):data_(data),capacity_(capacity) {}
  bool ok=true; size_t size=0;
  void u8(uint8_t v) { if (size>=capacity_) {ok=false;return;} data_[size++]=v; }
  void u16(uint16_t v) { u8(v);u8(v>>8); }
  void u32(uint32_t v) { for (uint8_t i=0;i<4;++i) u8(v>>(8*i)); }
  void u64(uint64_t v) { u32(uint32_t(v));u32(uint32_t(v>>32)); }
  void f32(float v) { static_assert(sizeof(float)==4,"Float must be 32 bits");uint32_t bits;memcpy(&bits,&v,4);u32(bits); }
 private: uint8_t *data_; size_t capacity_;
};
class Reader {
 public:
  Reader(const uint8_t *data,size_t length):data_(data),length_(length) {}
  bool ok=true; size_t used=0;
  uint8_t u8() { if (used>=length_) {ok=false;return 0;} return data_[used++]; }
  uint16_t u16() { uint16_t v=u8(); return v | uint16_t(u8())<<8; }
  uint32_t u32() { uint32_t v=0;for (uint8_t i=0;i<4;++i) v|=uint32_t(u8())<<(8*i);return v; }
  uint64_t u64() { uint64_t v=u32();return v | uint64_t(u32())<<32; }
  float f32() { uint32_t bits=u32();float v;memcpy(&v,&bits,4);return v; }
  bool end() const { return ok && used==length_; }
 private: const uint8_t *data_; size_t length_;
};
inline size_t packet(uint8_t type,uint32_t session,uint32_t sequence,const uint8_t *payload,
                     size_t length,uint8_t *output,size_t capacity) {
  if (length>MaxPayload || capacity<length+20) return 0;
  Writer w(output,capacity);
  w.u8('P');w.u8('N');w.u8('N');w.u8('2');w.u8(Version);w.u8(type);w.u16(length);
  w.u32(session);w.u32(sequence);
  for (size_t i=0;i<length;++i) w.u8(payload[i]);
  w.u32(crc32(output,w.size)); return w.ok?w.size:0;
}
struct View { uint8_t type; uint32_t session,sequence; const uint8_t *payload; uint16_t length; };
class Decoder {
 public:
  uint32_t crcErrors=0,discarded=0;
  void clear() { used_=0; }
  bool feed(uint8_t byte,View &view) {
    if (used_==sizeof(bytes_)) discard();
    bytes_[used_++]=byte;
    while (used_>=4) {
      if (memcmp(bytes_,"PNN2",4)) {discard();continue;}
      if (used_<HeaderBytes) return false;
      if (bytes_[4]!=Version) {discard();continue;}
      Reader h(bytes_+6,10); const uint16_t n=h.u16(); const uint32_t session=h.u32(),seq=h.u32();
      if (n>MaxPayload) {discard();continue;}
      if (used_<size_t(n)+20) return false;
      Reader crc(bytes_+16+n,4);
      if (crc.u32()!=crc32(bytes_,16+n)) {++crcErrors;discard();continue;}
      view={bytes_[5],session,seq,bytes_+16,n}; used_=0; return true;
    }
    return false;
  }
 private:
  uint8_t bytes_[MaxPacket]; size_t used_=0;
  void discard() { memmove(bytes_,bytes_+1,--used_);++discarded; }
};
inline void contextFields(Writer &w,const Context &c) {
  w.u32(c.version);w.u32(c.round);w.u32(c.sample);w.u16(c.pattern);
  w.u8(uint8_t(c.phase));w.u8(uint8_t(c.stage));w.u16(c.upper);w.u8(c.lower);w.u8(c.routesConfirmed?1:0);
}
inline size_t encodeSample(const Sample &s,uint8_t *out,size_t cap) {
  Writer w(out,cap);w.u64(s.timeUs);w.u32(s.sequence);contextFields(w,s.context);
  w.u32(s.flags);w.u32(s.voltageMv);w.u16(s.adcStatus);w.u16(0);
  for (int32_t code:s.raw) w.u32(uint32_t(code));
  w.u32(s.drdy); return w.ok?w.size:0; // 68字节载荷，含全部样本标签。
}
inline size_t encodeEvent(const Event &e,uint8_t *out,size_t cap) {
  Writer w(out,cap);w.u64(e.timeUs);w.u16(uint16_t(e.kind));w.u16(uint16_t(e.reason));
  contextFields(w,e.context);w.u32(e.arg0);w.u32(e.arg1);return w.ok?w.size:0; // 40字节。
}
inline size_t encodeConfig(const Config &c,uint8_t *out,size_t cap) {
  if (c.patternCount>MaxPatterns || c.stepCount>MaxSteps) return 0;
  Writer w(out,cap);w.u32(c.session);w.u32(c.clockHz);w.u16(c.osr);w.u8(c.pga);w.u8(c.stopOnHostLoss);
  w.u16(c.voltageMv);w.u16(c.voltageToleranceMv);
  const uint32_t times[]={c.offGuardUs,c.lowerSettleUs,c.powerSettleUs,c.settleUs,c.pulseUs,c.restUs,c.drdyTimeoutUs,c.hostTimeoutUs};
  for (uint32_t t:times) w.u32(t);
  w.f32(c.channelLimitA);w.f32(c.totalLimitA);w.u32(c.calibration.id);w.u8(c.calibration.measured);w.u8(0);w.u16(0);
  for (int32_t o:c.calibration.offset) w.u32(uint32_t(o));
  for (float g:c.calibration.ampsPerCode) w.f32(g);
  w.u16(c.patternCount);w.u16(c.stepCount);
  for (uint16_t i=0;i<c.patternCount;++i) {const Pattern &p=c.patterns[i];w.u16(p.id);w.u16(p.upper);w.u8(p.lower);w.u8(0);}
  for (uint16_t i=0;i<c.stepCount;++i) {const Step &s=c.steps[i];w.u16(s.pattern);w.u8(uint8_t(s.phase));w.u8(0);w.u32(s.round);w.u32(s.sample);}
  return w.ok?w.size:0;
}
inline bool decodeConfig(const uint8_t *data,size_t length,Config &c) {
  Reader r(data,length);c.session=r.u32();c.clockHz=r.u32();c.osr=r.u16();c.pga=r.u8();
  const uint8_t stop=r.u8(); if (stop>1) return false;c.stopOnHostLoss=stop;
  c.voltageMv=r.u16();c.voltageToleranceMv=r.u16();
  uint32_t *times[]={&c.offGuardUs,&c.lowerSettleUs,&c.powerSettleUs,&c.settleUs,&c.pulseUs,&c.restUs,&c.drdyTimeoutUs,&c.hostTimeoutUs};
  for (uint32_t *t:times) *t=r.u32();
  c.channelLimitA=r.f32();c.totalLimitA=r.f32();c.calibration.id=r.u32();
  const uint8_t measured=r.u8();if (measured>1) return false;c.calibration.measured=measured;
  if (r.u8()!=0 || r.u16()!=0) return false;
  for (int32_t &o:c.calibration.offset) o=int32_t(r.u32());
  for (float &g:c.calibration.ampsPerCode) g=r.f32();
  c.patternCount=r.u16();c.stepCount=r.u16();
  if (c.patternCount>MaxPatterns || c.stepCount>MaxSteps) return false;
  for (uint16_t i=0;i<c.patternCount;++i) {Pattern &p=c.patterns[i];p.id=r.u16();p.upper=r.u16();p.lower=r.u8();if(r.u8())return false;}
  for (uint16_t i=0;i<c.stepCount;++i) {Step &s=c.steps[i];s.pattern=r.u16();s.phase=Phase(r.u8());if(r.u8())return false;s.round=r.u32();s.sample=r.u32();}
  return r.end() && validConfig(c);
}
}
}
