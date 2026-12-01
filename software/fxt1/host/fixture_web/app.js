"use strict";
const $ = id => document.getElementById(id);
const owner = crypto.randomUUID();
const API_REVISION = "fixture-20261120-6";
const settingKey = "pnn-fixture:settings-v2";
const colors = ["#367f65", "#b99c50", "#688bb2", "#b57889", "#8879ae"];
let upper = 1, lower = 31, mode = "single", state = null, busy = false;
let counts = [2, 1, 3, 4, 3, 7, 6, 7, 6, 6, 10, 10, 9, 9];
let returnChannels = Array.from({length:14}, (_, i) => i % 5);
let generation = null, resultSignature = "";
let plotPointer = null, plotBounds = null;
let startedHere = false;
let versionReady = false;
let pollError = false;

function voltageSequence() {
  const parts = $("voltage-list").value.trim().split(/[,，;；\s]+/).filter(Boolean);
  const values = parts.map(Number);
  if (!values.length || values.length > 12 || values.some(v => !Number.isFinite(v) || v < 3 || v > 9 || +v.toFixed(3) !== v))
    throw Error("填写 1～12 个 3～9 V 电压，用逗号或空格分隔，最多三位小数");
  return values.map(v => Math.round(v*1000));
}
function saveSettings() {
  if (state?.active) return;
  try { localStorage.setItem(settingKey, JSON.stringify({upper,lower,mode,voltage:$("voltage").value,sequence:$("voltage-list").value})); } catch {}
}
function restoreSettings() {
  try {
    const data=JSON.parse(localStorage.getItem(settingKey));
    if (!data || typeof data !== "object") return;
    if (Number.isInteger(data.upper) && data.upper>=0 && data.upper<=0x3fff) upper=data.upper;
    if (Number.isInteger(data.lower) && data.lower>=0 && data.lower<=31) lower=data.lower;
    if (["single","scan","voltages","groups","pattern"].includes(data.mode)) mode=data.mode;
    if (Number(data.voltage)>=3 && Number(data.voltage)<=9) $("voltage").value=data.voltage;
    if (typeof data.sequence === "string" && data.sequence.length<=160) $("voltage-list").value=data.sequence;
    if (["groups","pattern"].includes(mode)) $("extra-tests").open=true;
  } catch {}
}

function currentText(value, digits = 1) {
  if (!Number.isFinite(value)) return "—";
  return (Math.abs(value) < .5 * 10 ** -digits ? 0 : value).toFixed(digits);
}

function error(text) { $("error").textContent = text || ""; $("error").hidden = !text; }
async function request(path, body) {
  let response;
  try {response = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
  });} catch {throw Error("无法连接本地服务，请重新打开测试板启动器");}
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "本地服务应答失败");
  return result;
}
async function action(fn) {
  if (busy) return;
  busy = true;
  error("");
  renderControls();
  try { await fn(); await poll(); } catch (e) { error(e.message); }
  finally { busy = false; renderControls(); }
}
function theory(up, lo) {
  const values = [0, 0, 0, 0, 0];
  const voltage = $("voltage").valueAsNumber;
  counts.forEach((n, i) => { const ch=returnChannels[i]; if ((up & (1 << i)) && (lo & (1 << ch))) values[ch] += n * voltage; });
  return values;
}
function createPorts() {
  $("upper").replaceChildren();
  counts.forEach((n, i) => {
    const b = document.createElement("button"); b.className = "port"; b.dataset.index = i;
    b.innerHTML = `<span>T${String(i + 1).padStart(2, "0")}</span><span class="small">${n} × 1 kΩ · CH${returnChannels[i]}</span>`;
    b.addEventListener("click", () => { upper ^= 1 << i; saveSettings(); renderControls(); });
    $("upper").append(b);
  });
  $("lower").replaceChildren();
  for (let i = 0; i < 5; i++) {
    const b = document.createElement("button"); b.className = "port"; b.dataset.index = i;
    b.innerHTML = `<span>T${15 + i}</span><span class="small">CH${i}</span>`;
    b.addEventListener("click", () => { lower ^= 1 << i; saveSettings(); renderControls(); });
    $("lower").append(b);
  }
  $("channels").replaceChildren();
  for (let i = 0; i < 5; i++) {
    const row = document.createElement("div"); row.className = "channel-row";
    row.innerHTML = `<div class="channel-name"><i class="dot"></i><span>T${15 + i}<small>CH${i}</small></span></div><div class="measurement"><span id="actual-${i}">—</span><small>mA</small></div><div class="theory"><span id="target-${i}">0</span><small>mA</small></div>`;
    row.querySelector(".dot").style.background = colors[i];
    $("channels").append(row);
  }
}
function renderControls() {
  const active = Boolean(state?.active);
  const formMode = active ? state.mode || mode : mode;
  $("route-controls").hidden = formMode !== "single";
  $("voltage-setting").hidden = formMode === "voltages";
  $("sequence-setting").hidden = formMode !== "voltages";
  $("voltage-list").disabled = active || busy;
  document.querySelectorAll("#modes button").forEach(b => {
    b.classList.toggle("selected", b.dataset.mode === formMode); b.setAttribute("aria-pressed", b.dataset.mode === formMode); b.disabled = active || busy;
  });
  for (const [id, bits, observed] of [["upper", upper, state?.upper || 0], ["lower", lower, state?.lower || 0]]) {
    const displayed = mode === "single" ? bits : active ? observed : mode === "voltages" ? (id === "upper" ? 1 : 31) : 0;
    document.querySelectorAll(`#${id} button`).forEach((b, i) => {
      b.classList.toggle("selected", Boolean(displayed & (1 << i)));
      b.classList.toggle("active", active && Boolean(observed & (1 << i)));
      b.setAttribute("aria-pressed", Boolean(displayed & (1 << i))); b.disabled = active || busy || mode !== "single";
    });
  }
  $("all").disabled = $("clear").disabled = active || busy || mode !== "single";
  $("voltage").disabled = active || busy || mode === "voltages";
  $("voltage-setting").hidden = formMode === "voltages";
  $("sequence-setting").hidden = formMode !== "voltages";
  $("route-controls").hidden = formMode !== "single";
  for (const id of ["voltage-list","random-voltages","standard-voltages"]) $(id).disabled = active || busy;
  const volts = active ? (state.target_voltage_mv || 5000)/1000 : $("voltage").valueAsNumber;
  $("theory-heading").textContent = active || mode === "single" ? `理论值 @ ${volts} V` : "理论值（按当前步骤）";
  const loads = theory(upper, lower);
  const planned = mode === "single" ? loads : mode === "voltages" ? [18] :
    mode === "scan" ? [Math.max(...counts)*volts] : theory(0x3fff,31);
  const invalidVoltage = mode !== "voltages" && (!Number.isFinite(volts) || volts < 3 || volts > 9 || +volts.toFixed(3)!==volts);
  const overload = Math.max(...planned)>100 || (mode !== "groups" && planned.reduce((a,b)=>a+b,0)>450);
  let sequenceError = "", sequence = [];
  try {sequence=voltageSequence();} catch(e) {sequenceError=e.message;}
  $("load-note").textContent = active ? `${state.name || "本步"} · ${state.target_voltage_mv/1000} V` : mode === "voltages" ?
    sequenceError || `${sequence.length} 档 · T01 → CH0 小负载 · 每档 1 秒` :
    invalidVoltage ? "请输入 3～9 V" : overload ? "预计负载超限，请减少端口或降低电压" :
    mode === "single" ? `名义总电流 ${currentText(loads.reduce((a,b)=>a+b,0))} mA` :
    mode === "scan" ? "自动扫描 T01～T14 · 每路 1 秒" : "自动执行预设端口顺序 · 每步 1 秒";
  $("start").disabled = !versionReady || !state?.device?.ready || active || busy || invalidVoltage || overload ||
    (mode === "voltages" && Boolean(sequenceError)) || (mode === "single" && (!upper || !lower));
  $("stop").disabled = !active;
  $("connect").disabled = active || busy;
  $("demo").disabled = active || busy;
  $("refresh").disabled = active || busy;
  $("port").disabled = active || busy;
  $("connect").textContent = state?.device && state.source === "usb" ? "断开主控" : "连接主控";
  const targets = active ? state.expected : mode === "single" ? loads : null;
  for (let i = 0; i < 5; i++) $("target-" + i).textContent = targets ? (targets[i] || 0).toFixed(1) : "—";
}
function render() {
  if (!state) return;
  if (!state.active) startedHere = false;
  $("connection").classList.toggle("on", Boolean(state.device));
  $("connection").textContent = state.device ? (state.source === "simulation" ? "模拟预览 · 非实测" : "主控已连接 · FXT1") : "等待连接";
  $("device-note").textContent = state.device ? (state.source === "simulation" ? "模拟数据按测试板负载生成" : (state.device.fault === "none" ? `主控已就绪 · ${state.device.min_mv/1000}–${state.device.max_mv/1000} V` : "主控故障 · " + state.device.fault)) : "烧录 FXT1 专用固件后连接";
  const names = { idle: "等待开始", running: "正在测试", stopping: "正在关断", completed: "测试完成", attention:"响应待核对", stopped: "已停止", error: "测试中止", fault: "主控故障" };
  $("device-note").textContent += ` · ${state.wiring_name || "默认接线"}`;
  const phases = { idle: "准备中", off_guard: "检查关断电压", lower_settle: "接通回流", power_settle: "等待激励稳定", settling: "等待采样稳定", pulse: "正在采样", open_routes: "断开通道", ramp_down: "降压关断", rest: "等待放电" };
  $("stage").textContent = state.active ? phases[state.stage] || "准备中" : names[state.status] || state.status;
  $("vexc-label").textContent = state.active ? `目标 ${((state.target_voltage_mv||0)/1000).toFixed(3)} V / 实测` : state.samples ? "结束时 VEXC" : "VEXC 读数";
  $("vexc").innerHTML = state.voltage_mv ? (state.voltage_mv / 1000).toFixed(2) + " <small>V</small>" : "— <small>V</small>";
  $("progress").textContent = state.total ? `${state.step || 0} / ${state.total}` : "—";
  $("step-name").textContent = state.name || "";
  $("source-label").textContent = state.source === "simulation" ? "模拟数据" : state.points?.length ? "USB 采样" : "等待数据";
  $("detail").textContent = state.active && state.stage === "ramp_down" && state.status !== "stopping"
    ? `${state.name || "本步"} · 通道已断开，DAC 已调至最低激励电压，0.5 秒后关闭激励`
    : state.active && state.stage === "rest" && state.status !== "stopping"
    ? `${state.name || "本步"} · 激励已关闭，等待 VEXC 降至 1 V 以下（最长 20 秒）`
    : state.detail || "";
  if (["error","fault","attention"].includes(state.status)) error(state.detail);
  for (let i = 0; i < 5; i++) $("actual-" + i).textContent = Number.isFinite(state.nominal?.[i]) ? state.nominal[i].toFixed(1) : "—";
  $("plot-empty").hidden = Boolean(state.points?.length);
  $("result").hidden = !state.folder || state.active;
  if (!$("result").hidden) {
    $("result-detail").textContent = `${state.source === "simulation" ? "模拟结果" : "USB 实测"} · ${state.results?.length || 0} 步 · ${state.samples || 0} 组采样`;
    $("directory").textContent = "记录目录  " + state.folder;
    $("download").download = state.folder.split(/[\\/]/).at(-1) + "_samples.csv";
    const voltageResults = state.mode === "voltages";
    const signature = JSON.stringify([state.mode,state.results]);
    if (signature !== resultSignature) {
      resultSignature = signature; $("results").replaceChildren();
      $("result-head").replaceChildren(...(voltageResults ? ["目标 V","实测均值 V","偏差 mV","采样范围 V","CH0 mA","核对"] : ["步骤","CH0","CH1","CH2","CH3","CH4"]).map(text=>{
        const th=document.createElement("th");th.textContent=text;return th;
      }));
      for (const row of state.results || []) {
        if (voltageResults) {
          const tr=document.createElement("tr"), delta=row.mean_vexc_mv-row.target_voltage_mv;
          for (const text of [(row.target_voltage_mv/1000).toFixed(3),(row.mean_vexc_mv/1000).toFixed(3),
              `${delta>=0?"+":""}${delta.toFixed(1)}`,`${(row.min_vexc_mv/1000).toFixed(3)}–${(row.max_vexc_mv/1000).toFixed(3)}`,
              row.nominal[0].toFixed(2),row.response_ok ? "通过" : "待核对"]) {
            const td=document.createElement("td");td.textContent=text;tr.append(td);
          }
          if (!row.response_ok) {tr.classList.add("result-issue");tr.title=row.issues.join("；");}
          $("results").append(tr);continue;
        }
        const tr = document.createElement("tr"); const name = document.createElement("td"); name.textContent = row.name;
        if (Number.isFinite(row.mean_vexc_mv)) {
          const note = document.createElement("span");
          note.textContent = `VEXC ${(row.mean_vexc_mv/1000).toFixed(3)} V`;
          name.append(note);
          const range = document.createElement("span");
          const delta = row.mean_vexc_mv-row.target_voltage_mv;
          range.textContent = `${(row.min_vexc_mv/1000).toFixed(3)}–${(row.max_vexc_mv/1000).toFixed(3)} V · 均值偏差 ${delta>=0?"+":""}${delta.toFixed(1)} mV`;
          name.append(range);
          if (Number.isFinite(row.discharge_to_1v_ms) && Number.isFinite(row.ramp_down_ms)) {
            const discharge=document.createElement("span");
            discharge.textContent=`降压至 <1 V 共 ${((row.ramp_down_ms+row.discharge_to_1v_ms)/1000).toFixed(3)} s`;
            name.append(discharge);
          }
        }
        if (row.response_ok === false) {
          const note = document.createElement("span");
          note.textContent = row.issues.join("；");
          name.append(note);
        }
        tr.append(name);
        row.nominal.forEach((v, i) => { const td = document.createElement("td"); td.textContent = v.toFixed(2); const sub = document.createElement("span"); sub.textContent = "理论 " + row.expected[i].toFixed(1); td.append(sub); tr.append(td); });
        $("results").append(tr);
      }
    }
  }
  renderControls(); draw();
}
function draw() {
  const canvas = $("plot"), w = canvas.clientWidth, h = canvas.clientHeight;
  const ratio = window.devicePixelRatio || 1;
  if (!w || !h) return;
  canvas.width = w * ratio; canvas.height = h * ratio;
  const ctx = canvas.getContext("2d"); ctx.scale(ratio, ratio);
  const pad = { l: 34, r: w < 500 ? 100 : 114, t: 13, b: 24 }, pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const all = state?.points || [], end = Math.max(5, all.at(-1)?.[0] || 0), begin = Math.max(0, end - 15);
  const points = all.filter(p => p[0] >= begin);
  const max = Math.max(10, ...points.flatMap(p => p.slice(1).filter(Number.isFinite).map(Math.abs)));
  const increment = max <= 20 ? 5 : max <= 100 ? 25 : 50;
  const ceiling = Math.ceil(max / increment) * increment;
  const y = value => pad.t + ph - (value + 5) / (ceiling + 5) * ph;
  const x = time => pad.l + (time - begin) / (end - begin) * pw;
  plotBounds = { left: pad.l, top: pad.t, width: pw, height: ph, begin, end, points };
  ctx.font = "10px Inter, sans-serif"; ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const value = ceiling * i / 4, py = y(value);
    ctx.strokeStyle = "#edf0eb"; ctx.beginPath(); ctx.moveTo(pad.l, py); ctx.lineTo(w - pad.r, py); ctx.stroke();
    ctx.fillStyle = "#a4aca2"; ctx.textAlign = "right"; ctx.fillText(Math.round(value), pad.l - 7, py + 3);
  }
  ctx.textAlign = "center";
  for (let i = 0; i <= 5; i++) { const t = begin + (end - begin) * i / 5; ctx.fillText(t.toFixed(1) + " s", pad.l + pw * i / 5, h - 4); }
  ctx.save(); ctx.beginPath(); ctx.rect(pad.l, pad.t, pw, ph); ctx.clip();
  for (let ch = 0; ch < 5; ch++) {
    for (const predicted of [true, false]) {
      ctx.strokeStyle = colors[ch]; ctx.globalAlpha = predicted ? .42 : .9; ctx.lineWidth = predicted ? 1 : 1.8;
      ctx.setLineDash(predicted ? [4, 4] : []); ctx.beginPath(); let started = false;
      for (const p of points) {
        const value = p[(predicted ? 6 : 1) + ch];
        if (!Number.isFinite(value)) { started = false; continue; }
        const px = x(p[0]), py = y(value);
        if (started) ctx.lineTo(px, py); else ctx.moveTo(px, py); started = true;
      }
      ctx.stroke();
    }
  }
  ctx.restore();
  ctx.globalAlpha = 1; ctx.setLineDash([]);
  const labels = $("plot-labels"), tooltip = $("plot-tooltip");
  labels.hidden = !points.length;
  tooltip.hidden = !points.length || plotPointer === null;
  if (!points.length) return;
  const selectedTime = plotPointer === null ? points.at(-1)[0] : begin + plotPointer * (end - begin);
  const selected = points.reduce((best, point) => Math.abs(point[0] - selectedTime) < Math.abs(best[0] - selectedTime) ? point : best);
  const px = x(selected[0]);
  if (plotPointer !== null) {
    ctx.strokeStyle = "#a1afa4"; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(px, pad.t); ctx.lineTo(px, pad.t + ph); ctx.stroke(); ctx.setLineDash([]);
  }
  const markers = colors.map((color, ch) => ({ ch, color, value: selected[ch + 1], py: y(selected[ch + 1]) }))
    .filter(marker => Number.isFinite(marker.value)).sort((a, b) => Math.round(b.value) - Math.round(a.value) || a.ch - b.ch);
  let edge = pad.t + 9;
  for (const marker of markers) { marker.labelY = Math.max(marker.py, edge); edge = marker.labelY + 21; }
  edge = pad.t + ph - 9;
  for (const marker of [...markers].reverse()) { marker.labelY = Math.min(marker.labelY, edge); edge = marker.labelY - 21; }
  for (const label of labels.children) label.hidden = true;
  for (const marker of markers) {
    const { ch, color, value, py, labelY } = marker;
    ctx.strokeStyle = color; ctx.lineWidth = 1; ctx.globalAlpha = .55;
    ctx.beginPath(); ctx.moveTo(pad.l + pw + 4, py);
    ctx.lineTo(pad.l + pw + 10, labelY); ctx.stroke(); ctx.globalAlpha = 1;
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(px, py, 3.5, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.2; ctx.stroke();
    const label = labels.children[ch];
    label.hidden = false; label.style.left = `${pad.l + pw + 10}px`; label.style.top = `${labelY - 9}px`;
    label.textContent = `CH${ch}  ${currentText(value)} mA`;
  }
  if (plotPointer !== null) {
    $("probe-time").textContent = `${selected[0].toFixed(3)} s · 五路电流`;
    colors.forEach((_, ch) => { $("probe-value-" + ch).textContent = currentText(selected[ch + 1], 2) + " mA"; });
    const tipWidth = tooltip.offsetWidth, tipHeight = tooltip.offsetHeight;
    const tipLeft = px > pad.l + pw / 2 ? px - tipWidth - 12 : px + 12;
    const tipMaxLeft = Math.min(w - tipWidth - 4, pad.l + pw + 4 - tipWidth);
    tooltip.style.left = `${Math.max(4, Math.min(tipMaxLeft, tipLeft))}px`;
    tooltip.style.top = `${Math.max(3, Math.min(h - tipHeight - 3, pad.t + 4))}px`;
  }
}
async function poll() {
  state = await request("/api/state?owner=" + encodeURIComponent(owner));
  if (!state.api_revision && location.port !== "8769") {
    if (state.active) await request("/api/stop", {});
    location.replace("http://127.0.0.1:8769/");
    return;
  }
  versionReady = state.api_revision === API_REVISION;
  if (!versionReady) {renderControls(); throw Error("页面与本地服务版本不一致，请重新打开测试板启动器");}
  if (pollError) {error("");pollError=false;}
  if (!Array.isArray(state.return_channels) || state.return_channels.length!==14 || state.return_channels.some(ch=>!Number.isInteger(ch)||ch<0||ch>4)) {
    versionReady=false;renderControls();throw Error("接线映射无效，已禁止启动");
  }
  if (counts.join() !== state.counts.join() || returnChannels.join() !== state.return_channels.join()) {
    counts = state.counts;returnChannels=state.return_channels;createPorts();
  }
  if (generation !== state.generation) {
    generation = state.generation; resultSignature = ""; plotPointer = null;
    if (state.mode && (state.active || state.folder)) mode=state.mode;
    if (state.voltages_mv?.length) $("voltage-list").value=state.voltages_mv.map(v=>v/1000).join(", ");
  }
  render();
}
async function ports() {
  const previous = $("port").value, rows = await request("/api/ports");
  $("port").replaceChildren();
  if (!rows.length) $("port").append(new Option("未发现主控串口", ""));
  rows.forEach(r => $("port").append(new Option(r.label, r.port)));
  if (rows.some(r => r.port === previous)) $("port").value = previous;
}
$("connect").addEventListener("click", () => action(() => state?.device && state.source === "usb" ? request("/api/disconnect", {}) : request("/api/connect", { source: "usb", port: $("port").value })));
$("demo").addEventListener("click", () => action(() => request("/api/connect", { source: "simulation" })));
$("refresh").addEventListener("click", () => action(ports));
$("all").addEventListener("click", () => { upper = 0x3fff; saveSettings();renderControls(); });
$("clear").addEventListener("click", () => { upper = 0; saveSettings();renderControls(); });
document.querySelectorAll("#modes button").forEach(b => b.addEventListener("click", () => { mode = b.dataset.mode; saveSettings();renderControls(); }));
$("start").addEventListener("click", () => action(async () => {
  if (!versionReady) throw Error("请等待本地服务版本核对完成");
  const data={owner,mode,upper,lower};
  if (mode === "voltages") data.voltages_mv=voltageSequence();
  else {
  const value = $("voltage").valueAsNumber;
  if (!Number.isFinite(value) || value < 3 || value > 9 || +value.toFixed(3) !== value)
    throw Error("请输入 3～9 V 的目标电压，最多三位小数");
    data.voltage_mv=Math.round(value*1000);
  }
  saveSettings(); await request("/api/start", data);
  startedHere = true;
}));
for (const id of ["voltage","voltage-list"]) $(id).addEventListener("input",()=>{saveSettings();renderControls();});
$("random-voltages").addEventListener("click",()=>{
  const values=new Set();
  while(values.size<6) {const n=new Uint32Array(1);crypto.getRandomValues(n);values.add(3000+(n[0]%601)*10);}
  $("voltage-list").value=[...values].map(v=>v/1000).join(", ");saveSettings();renderControls();
});
$("standard-voltages").addEventListener("click",()=>{$("voltage-list").value="3, 5, 7, 9";saveSettings();renderControls();});
$("stop").addEventListener("click", async () => { try { await request("/api/stop", {}); await poll(); } catch (e) { error(e.message); } });
window.addEventListener("pagehide", () => { if (state?.active && startedHere) navigator.sendBeacon("/api/stop", new Blob(["{}"], { type: "application/json" })); });
window.addEventListener("resize", draw);
const plot = $("plot");
$("plot-tooltip").innerHTML = '<strong id="probe-time"></strong>' + colors.map((color, ch) =>
  `<div class="probe-row"><span><i class="dot"></i>CH${ch} / T${ch + 15} </span><span id="probe-value-${ch}">—</span></div>`).join("");
$("plot-tooltip").querySelectorAll(".dot").forEach((dot, ch) => { dot.style.background = colors[ch]; });
colors.forEach((color, ch) => {
  const label = document.createElement("span"); label.className = "plot-label";
  label.style.color = label.style.borderColor = color; label.title = `CH${ch} / T${ch + 15}`;
  $("plot-labels").append(label);
});
function inspectPlot(event) {
  if (!plotBounds?.points.length) return;
  const rect = plot.getBoundingClientRect(), px = event.clientX - rect.left;
  plotPointer = Math.max(0, Math.min(1, (px - plotBounds.left) / plotBounds.width));
  draw();
}
plot.addEventListener("pointermove", inspectPlot);
plot.addEventListener("pointerdown", inspectPlot);
plot.addEventListener("pointerleave", event => { if (event.pointerType !== "touch") { plotPointer = null; draw(); } });
plot.addEventListener("pointercancel", () => { plotPointer = null; draw(); });
plot.addEventListener("keydown", event => {
  if (!plotBounds?.points.length) return;
  const { points, begin, end } = plotBounds;
  let index = plotPointer === null ? points.length - 1 : points.reduce((best, point, i) =>
    Math.abs(point[0] - (begin + plotPointer * (end - begin))) < Math.abs(points[best][0] - (begin + plotPointer * (end - begin))) ? i : best, 0);
  if (event.key === "Escape") plotPointer = null;
  else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    index = Math.max(0, Math.min(points.length - 1, index + (event.key === "ArrowLeft" ? -1 : 1)));
    plotPointer = (points[index][0] - begin) / (end - begin);
  } else return;
  event.preventDefault(); draw();
});
restoreSettings();createPorts();renderControls();
(async () => { try { await ports(); await poll(); } catch (e) { error(e.message); } })();
let polling = false;
setInterval(async () => {
  if (polling) return; polling = true;
  try { await poll(); } catch(e) {pollError=true;versionReady=false;renderControls();error(e.message || "本地服务连接中断，请重新打开启动器。"); }
  finally { polling = false; }
}, 300);
