"use strict";
// Recipes contain experiment parameters only; sample identity belongs to each run.
window.PNN_PRESETS = (() => {
  const continuous = (mv, duration_ms = 300, rest_ms = 1000) =>
    ({mv, wave:"continuous", duration_ms, rest_ms});
  const pulse = (mv = 5000) =>
    ({mv, wave:"pulse", period_ms:400, duty:50, count:5, rest_ms:1000});
  const pair = {upper:[1], lower:[1]};
  const sequence = volts => ({...pair, steps:volts.map(v =>
    ({kind:"segment", repeat:3, ...continuous(v * 1000)}))});
  const scan = (matrix_state, repeat = 1) => ({scan:true, scan_order:"random",
    random_seed:20261126, repeat, matrix_state, stimulus:continuous(2000, 200, 1000)});
  const training = (group, target = 1) => ({group, cycles:3, read_repeat:3,
    wait_s:group === "untrained" ? 39 : 30,
    read_wave:continuous(2000, 200, 1000),
    readouts:[{name:"A", upper:[1], lower:[1,2,3,4,5]},
      {name:"B", upper:[2], lower:[1,2,3,4,5]}],
    training:[{name:target === 1 ? "训练 A" : "对照刺激 B",
      upper:[target], lower:[1,2,3,4,5], repeat:1, ...pulse()}]});
  return {
    "01":[
      {id:"brief", name:"短时试测", detail:"T01 / B01 · 3 V · 持续 300 ms · 休息 1 s", parameters:{...pair, stimulus:continuous(3000)}},
      {id:"pulse", name:"标准脉冲", detail:"T01 / B01 · 5 V · 周期 400 ms · 50% · 5 次", parameters:{...pair, stimulus:pulse()}},
      {id:"hold", name:"持续刺激", detail:"T01 / B01 · 5 V · 持续 1 s · 休息 1 s", parameters:{...pair, stimulus:continuous(5000,1000)}}
    ],
    "02":[
      {id:"three", name:"三档电压", detail:"T01 / B01 · 3 → 5 → 7 V · 每档 300 ms × 3 · 段间 1 s", parameters:sequence([3,5,7])},
      {id:"fine", name:"五档电压", detail:"T01 / B01 · 3 → 4 → 5 → 6 → 7 V · 每档 300 ms × 3", parameters:sequence([3,4,5,6,7])},
      {id:"return", name:"升降压对比", detail:"T01 / B01 · 3 → 5 → 7 → 5 → 3 V · 每档 300 ms × 3", parameters:sequence([3,5,7,5,3])}
    ],
    "03":[
      {id:"before", name:"训练前扫描", detail:"全部 70 对 · 2 V / 200 ms · 每对 1 次 · 固定随机顺序", parameters:scan("训练前")},
      {id:"after", name:"训练后扫描", detail:"与训练前相同的电压、读出和随机顺序 · 状态标为训练后", parameters:scan("训练后")},
      {id:"repeat", name:"重复性扫描", detail:"全部 70 对 · 2 V / 200 ms · 每对连续读 3 次 · 段间 1 s", parameters:scan("重复性检查",3)}
    ],
    "04":[
      {id:"train", name:"训练 A，比较 A / B", detail:"A=T01，B=T02；五路回流 · 2 V 前后各读 3 次 · 5 V 训练 A，3 轮 · 静置 30 s", parameters:training("trained")},
      {id:"sham", name:"对照刺激 B", detail:"读出保持相同 · 改为刺激 B · 电压、脉冲和轮数与训练 A 相同", parameters:training("sham",2)},
      {id:"control", name:"未训练对照", detail:"只做相同前后读出 · 静置 39 s（按名义训练时长补齐，须按实测耗时调整）", parameters:training("untrained")}
    ]
  };
})();
