"use strict";
const $ = (id) => document.getElementById(id);
const modes = {
  "01": ["单对电极激励", "选一对上下电极，设置持续通电或脉冲。独立电表与形变记录可在本轮记录补录。"],
  "02": ["单对电极变压序列", "保持同一对电极，按顺序变更公共 VEXC。每段先断开，再设定和核对下一档电压。"],
  "03": ["多电极与电流响应矩阵", "固定同一电压，逐对扫描 14 × 5，或按计划执行多个电极组合。矩阵显示响应，组合读数是各回流的合成响应。"],
  "04": ["编码刺激与训练验证", "执行训练前读出 → 编码刺激或对照 → 静置 → 同条件训练后读出。前后差值需与独立对照组比较。"],
};
const statuses = {idle:"待运行", starting:"准备中", configuring:"下发计划", awaiting_button:"等待主控按钮",
  running:"运行中", stopping:"正在停止", manual:"等待换阻", waiting:"关断静置", completed:"已完成",
  stopped:"已停止", fault:"主控故障", error:"记录或连接异常", incomplete:"未完成"};
const stages = {idle:"空闲", off_guard:"检查关断", lower_settle:"回流稳定", power_settle:"VEXC 建立",
  settling:"开关稳定", pulse:"有效采样", rest:"休息", complete:"已关断", fault:"故障"};
const stageNames = {before:"前测", training:"训练", after:"后测", excitation:"激励", scan:"逐对扫描", combination:"组合"};
const activeStates = new Set(["starting","configuring","awaiting_button","running","stopping","manual","waiting"]);
const colors = ["#007887","#2762b2","#ad6110","#8050aa","#a83755"];
const enabledChannels = colors.map(() => true);
const owner = crypto.randomUUID();
let page, device, run = {}, generation = 0, pointId = 0, points = [], busy = false, reference = null, portsLoaded = false;
let recordLoad = 0;
let recordEntries = [], recordPage = 0, recordMode = "", recordSource = "", activeRecordRequest = 0;
const selectedRecords = new Set();
let pendingDelete = [], bulkBusy = false;
const RECORDS_PER_PAGE = 15;
const fileLabels = {
  "experiment.json":"实验配置", "summary.json":"结果摘要", "steps.csv":"步骤统计 CSV",
  "samples.csv":"采样明细 CSV", "scan.csv":"扫描矩阵 CSV", "training.csv":"训练对比 CSV",
  "manual.csv":"换阻记录 CSV", "readout.csv":"独立测量 CSV", "events.jsonl":"事件日志",
  "commands.pnn":"发送指令", "raw.pnn":"原始采样包"
};

function elem(tag, props = {}, children = []) {
  const n = document.createElement(tag);
  Object.assign(n, props);
  n.append(...children);
  return n;
}
function labeled(title, field) { return elem("label", {}, [title, field]); }
function option(text, value) { return elem("option", {textContent:text, value}); }
function select(values) { return elem("select", {}, values.map(([value,text]) => option(text,value))); }
function input(value, attrs = {}) { return elem("input", {value, ...attrs}); }
function integer(value, min, max) { return input(value, {type:"number", min, max, step:1}); }
function buttons(title, fn, css = "") {
  const b = elem("button", {type:"button", textContent:title, className:css});
  b.addEventListener("click", fn);
  return b;
}
function compact(n) { return n == null ? "—" : Number(n.toPrecision(5)).toString(); }
function electrode(upper, id) { return (upper ? "T" : "B") + String(id).padStart(2,"0"); }
function masks(n, upper) {
  return Array.from({length:upper ? 14 : 5}, (_, i) => (n & (1 << i)) ? electrode(upper,i+1) : null).filter(Boolean).join(" ") || "—";
}
function pairEditor(multiple = false, defaultUpper = [1], defaultLower = [1]) {
  const make = (upper, values) => {
    const title = upper ? "上电极 T" : "下电极 B";
    const count = upper ? 14 : 5;
    if (!multiple) {
      const field = select(Array.from({length:count}, (_, i) => [i+1,electrode(upper,i+1)]));
      field.value = values[0];
      return [labeled(title, field), () => [+field.value]];
    }
    const chips = elem("div",{className:"chips"});
    const controls = Array.from({length:count}, (_, i) => {
      const check = input(i+1,{type:"checkbox",checked:values.includes(i+1)});
      chips.append(labeled(electrode(upper,i+1),check));
      return check;
    });
    return [elem("fieldset",{},[elem("legend",{textContent:title}),chips]),
      () => controls.filter(e => e.checked).map(e => +e.value)];
  };
  const [t, readT] = make(true,defaultUpper);
  const [b, readB] = make(false,defaultLower);
  return {node:elem("div",{className:multiple?"electrodes":"row"},[t,b]),
          read:() => ({upper:readT(),lower:readB()})};
}
function waveform(time = 300) {
  const v = input(5, {type:"number", min:2, max:12, step:.5, inputMode:"decimal", required:true});
  const millivolts = () => {
    const volts = v.valueAsNumber;
    // The spinner uses half-volt steps. A typed value may have millivolt precision.
    return volts >= 2 && volts <= 12 && Number(volts.toFixed(3)) === volts
      ? Math.round(volts * 1000) : null;
  };
  const wave = select([["continuous","持续通电"],["pulse","脉冲通电"]]);
  const duration = integer(time,100,5000), period = integer(400,200,60000);
  const duty = integer(50,1,99), count = integer(5,1,100), rest = integer(0,0,60000);
  const d = labeled("持续时间 ms",duration);
  const p = [labeled("周期 ms",period),labeled("占空比 %",duty),labeled("次数",count)];
  const update = () => { d.hidden = wave.value === "pulse"; p.forEach(el => el.hidden = !d.hidden); };
  wave.addEventListener("change",update); update();
  return {node:elem("div",{className:"row waveform"},[labeled("目标 VEXC（V）",v),labeled("导通方式",wave),
    d,...p,labeled("段后休息 ms",rest)]),
    read:() => ({mv:millivolts(),
      wave:wave.value,duration_ms:duration.valueAsNumber,period_ms:period.valueAsNumber,
      duty:duty.valueAsNumber,count:count.valueAsNumber,rest_ms:rest.valueAsNumber})};
}
function stack(initial = []) {
  const container = elem("div",{className:"stack"});
  const rows = [];
  function refresh() {
    rows.forEach((x,i) => { x.index.textContent = String(i+1).padStart(2,"0");
      x.up.disabled = i === 0; x.down.disabled = i === rows.length - 1; container.append(x.shell); });
  }
  function add(row) {
    const index = elem("span",{className:"step-number"});
    const delta = step => {
      const i = rows.indexOf(entry), j = i + step;
      if (j < 0 || j >= rows.length) return;
      [rows[i], rows[j]] = [rows[j], rows[i]];
      refresh();
      invalidate();
    };
    const up = buttons("上移", () => delta(-1)), down = buttons("下移", () => delta(1));
    const remove = buttons("删除", () => {rows.splice(rows.indexOf(entry),1); entry.shell.remove(); refresh(); invalidate();});
    const header = elem("div",{className:"row step-header"},[index,elem("strong",{textContent:row.title}),up,down,remove]);
    const entry = {index,up,down,row,shell:elem("div",{className:"step"},[header,row.node])};
    rows.push(entry); refresh(); invalidate();
  }
  initial.forEach(add);
  return {node:container,add,read:() => rows.map(x => x.row.read())};
}
function sequenceRow(manual = false) {
  if (manual) {
    const message = input("",{maxLength:240,placeholder:"断电更换外接电阻"});
    return {title:"人工换阻",node:labeled("操作提示",message),read:() => ({kind:"manual",message:message.value})};
  }
  const s = waveform(), repeat = integer(1,1,200);
  return {title:"电压档位",node:elem("div",{},[s.node,labeled("步骤重复次数",repeat)]),
    read:() => ({kind:"segment",repeat:repeat.valueAsNumber,...s.read()})};
}
function patternRow(name, training, t = [1,3], b = [1,2]) {
  const id = input(name,{maxLength:48});
  const route = pairEditor(true,t,b);
  const w = training ? waveform() : null;
  const repeat = training ? integer(1,1,200) : null;
  return {title:training?"训练图案":"读出图案",node:elem("div",{},[labeled("图案名称",id),route.node,
    ...(training?[w.node,labeled("图案重复次数",repeat)]:[])]), read:() => ({
      name:id.value,...route.read(),...(training?{...w.read(),repeat:repeat.valueAsNumber}:{})
    })};
}
function comboRow(t = [1], b = [1,2,3,4,5]) {
  const route = pairEditor(true,t,b);
  return {title:"通断组合",node:route.node,read:route.read};
}
const editors = {};
function editor(mode, make) {
  const [title,info] = modes[mode];
  const form = make();
  const section = elem("section",{id:"page-"+mode,hidden:true},[
    elem("div",{className:"heading"},[elem("div",{className:"eyebrow",textContent:"EXPERIMENT / "+mode}),
      elem("h2",{textContent:title}),elem("p",{textContent:info})]),
    elem("div",{className:"card"},form.components)]);
  $("editors").append(section);
  editors[mode] = {section,read:form.read};
}

editor("01",() => {
  const p = pairEditor(), w = waveform();
  return {components:[elem("h3",{textContent:"电极与激励参数"}),p.node,w.node],
    read:() => ({...p.read(),stimulus:w.read()})};
});
editor("02",() => {
  const p = pairEditor();
  const steps = stack([sequenceRow(),sequenceRow()]);
  return {components:[elem("h3",{textContent:"固定电极对"}),p.node,steps.node,
    elem("div",{className:"row"},[buttons("＋ 电压步骤",() => steps.add(sequenceRow())),
        buttons("＋ 人工换阻",() => steps.add(sequenceRow(true)))])],
    read:() => ({...p.read(),steps:steps.read()})};
});
editor("03",() => {
  const type = select([["scan","自动扫描全部 70 对"],["combo","按组合顺序激励"]]);
  const w = waveform(200), repeat = integer(1,1,20);
  const state = input("",{maxLength:120,placeholder:"例如 生长后 / 去除电解质后"});
  const combos = stack([comboRow()]);
  const controls = elem("div",{hidden:true},[combos.node,buttons("＋ 电极组合",() => combos.add(comboRow()))]);
  type.addEventListener("change",() => { controls.hidden = type.value !== "combo"; });
  return {components:[elem("h3",{textContent:"扫描 / 组合设置"}),
    elem("div",{className:"row"},[labeled("运行方式",type),labeled("每组重复次数",repeat),labeled("样品测量状态",state)]),
    w.node,controls],read:() => ({scan:type.value==="scan",stimulus:w.read(),repeat:repeat.valueAsNumber,
      matrix_state:state.value,routes:combos.read()})};
});
editor("04",() => {
  const group = select([["trained","训练组"],["untrained","未训练对照"],["sham","刺激对照（自行设定匹配图案）"]]);
  const cycles = integer(1,1,200), wait = integer(0,0,600), reads = integer(1,1,20);
  const w = waveform(200), rp = stack([patternRow("A",false),patternRow("B",false,[2,4],[1,2])]);
  const train = stack([patternRow("训练 A",true),patternRow("训练 B",true,[2,4],[1,2])]);
  const training = elem("div",{},[elem("h3",{textContent:"训练 / 对照刺激"}),labeled("训练序列轮数",cycles),train.node,
    buttons("＋ 训练图案",() => train.add(patternRow("图案 "+(train.read().length+1),true)))]);
  group.addEventListener("change",() => { training.hidden = group.value === "untrained"; });
  return {components:[elem("div",{className:"row"},[labeled("实验组别",group),labeled("后测前静置 s",wait)]),
    elem("h3",{textContent:"前 / 后测共用读出配置"}),labeled("各图案读出重复次数",reads),
    w.node,rp.node,buttons("＋ 读出图案",() => rp.add(patternRow("图案 "+(rp.read().length+1),false))),training],
    read:() => ({group:group.value,cycles:cycles.valueAsNumber,wait_s:wait.valueAsNumber,read_repeat:reads.valueAsNumber,
      read_wave:w.read(),readouts:rp.read(),training:train.read()})};
});

function active() { return activeStates.has(run.status); }
function invalidate() { $("preview").hidden = true; }
function notice(message="", error=false) {
  const n = $("notice");
  n.textContent = message; n.hidden = !message; n.classList.toggle("error", error);
}
async function api(path, data) {
  const result = await fetch(path, data === undefined ? {} : {method:"POST",
    headers:{"Content-Type":"application/json","X-PNN-Console":"1"},body:JSON.stringify(data)});
  const body = await result.json();
  if (!result.ok) throw Error(body.error || "本地请求失败");
  return body;
}
function go() {
  const next = location.hash.slice(1);
  page = next in editors || next === "records" ? next : "device";
  for (const elem of document.querySelectorAll("[data-page]")) elem.hidden = elem.id !== page;
  for (const [key,value] of Object.entries(editors)) value.section.hidden = key !== page;
  for (const link of document.querySelectorAll("nav a")) {
    const on = link.hash === "#"+page;
    link.classList.toggle("selected",on);
    if (on) link.setAttribute("aria-current","page"); else link.removeAttribute("aria-current");
  }
  $("edit").hidden = !(page in editors);
  invalidate(); notice(); drawState();
  if (page === "device" && !portsLoaded) loadPorts().catch(e => notice(e.message,true));
  if (page === "records") {
    const wanted = requestedRecord;
    requestedRecord = null;
    loadRuns(wanted).catch(e => notice(e.message,true));
  }
}
function config() {
  const batch = $("batch").valueAsNumber;
  if (!validBatch(batch)) throw Error("实验批次需要填写正整数");
  return {mode:page,sample_id:$("sample").value,material:$("material").value,batch:String(batch),
    notes:$("notes").value,...editors[page].read()};
}
function validBatch(value) {
  return Number.isSafeInteger(value) && value > 0 && value < Number.MAX_SAFE_INTEGER;
}
function preference(id, value) {
  const key = "pnn-workbench:" + id;
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch {
    // The fields remain usable when browser storage is unavailable.
  }
  return null;
}
function restoreFields() {
  const sample = $("sample"), batch = $("batch");
  const savedSample = preference("sample"), savedBatch = preference("batch");
  if (savedSample !== null) sample.value = savedSample;
  if (validBatch(Number(savedBatch))) batch.value = savedBatch;
  let batchSample = sample.value.trim();
  sample.addEventListener("input", () => {
    const current = sample.value.trim();
    preference("sample", sample.value);
    if (current && current !== batchSample) {
      batchSample = current;
      batch.value = 1;
      preference("batch", 1);
    }
  });
  batch.addEventListener("input", () => {
    if (validBatch(batch.valueAsNumber)) preference("batch", batch.valueAsNumber);
  });
  window.addEventListener("storage", e => {
    if (e.key === "pnn-workbench:sample" && e.newValue !== null) {
      sample.value = e.newValue;
      if (e.newValue.trim()) batchSample = e.newValue.trim();
      invalidate();
    }
    if (e.key === "pnn-workbench:batch" && validBatch(Number(e.newValue))) {
      batch.value = e.newValue;
      invalidate();
    }
  });
  if (savedSample !== null && savedBatch !== null) return;
  api("/api/runs").then(([last]) => {
    if (!last) return;
    if (savedSample === null && preference("sample") === null && !sample.value) {
      sample.value = last.sample;
      batchSample = last.sample.trim();
    }
    const previous = Number(last.batch);
    if (savedBatch === null && preference("batch") === null && batch.value === "1"
        && sample.value.trim() === last.sample.trim() && validBatch(previous + 1))
      batch.value = previous + 1;
  }).catch(() => {});
}
function table(header, data) {
  const t = elem("table");
  t.append(elem("thead",{},[elem("tr",{},header.map(text => elem("th",{textContent:text})))]));
  t.append(elem("tbody",{},data.map(row => elem("tr",{},row.map(text => elem("td",{textContent:text}))))));
  return elem("div",{className:"table-scroll"},[t]);
}
function preview(plan) {
  const p = $("preview"), lines = plan.actions;
  const rows = lines.slice(0,20).map(x => x.kind === "segment"
    ? [x.index,x.name,stageNames[x.stage],masks(x.upper,true)+" / "+masks(x.lower,false),
      x.mv/1000,x.off_ms ? `${x.on_ms} / ${x.off_ms} × ${x.count}` : x.on_ms,x.rest_ms]
    : ["—",x.message,x.kind==="manual"?"人工暂停":"静置","—","—","—",x.duration_ms || "—"]);
  p.replaceChildren(elem("p",{textContent:`${plan.segments} 个电气步骤 · 波形与计划休息合计 ${plan.nominal_ms/1000} s（另有设压与人工等待）`}),
    table(["步骤","名称","阶段","电极","VEXC / V","ON / OFF ms × 次","休息 ms"],rows));
  if (lines.length > rows.length) p.append(elem("p",{className:"muted",textContent:"预览前 20 项；完整计划将写入 experiment.json。"}));
  p.hidden = false;
}
async function loadPorts() {
  const previous = $("port").value, ports = await api("/api/ports");
  $("port").replaceChildren(option(ports.length ? "选择串口" : "未发现串口",""),
    ...ports.map(p => option(p.port + " · "+p.description,p.port)));
  if (ports.some(p => p.port === previous)) $("port").value = previous;
  portsLoaded = true;
}
function drawState() {
  $("connection").textContent = !device ? "未连接" : device.source === "simulation" ? "SIM · 模拟" :
    device.port + (device.ready ? " · USB 已连接" : " · 主控未就绪");
  $("connection").className = "status "+(device?.source === "simulation" ? "sim" : device ? "usb" : "");
  $("device-detail").textContent = device ? `${device.firmware} · ${device.ready ? "已就绪" : "未就绪："+device.fault}
    · ${device.routes_off ? "连接检查时路由已关断" : "请检查路由"} · 可设 ${device.min_mv/1000}–${device.max_mv/1000} V` : "";
  $("stop").disabled = !active();
  $("start").disabled = !device?.ready || !device.routes_off || active() || busy;
  $("confirmed-wrap").hidden = device?.source !== "usb";
  $("connect").disabled = !!device || busy;
  $("simulate").disabled = !!device || busy;
  $("refresh").disabled = !device || active() || busy;
  $("disconnect").disabled = !device || busy;
  $("live").hidden = !run.run || (page === "records" || (!active() && page !== run.mode));
  $("view-run").disabled = !run.run;
  $("progress").textContent = `${run.source==="simulation" ? "SIM · ":""}${statuses[run.status] || "等待开始"} ·
    ${run.step || 0} / ${run.total || 0}${run.name ? " · "+run.name : ""}`;
  $("stage").textContent = stages[run.board_stage] || "—";
  $("vexc").textContent = (run.target_mv != null ? (run.target_mv/1000)+" V" : "—") +
    " / " + (run.voltage_mv != null ? (run.voltage_mv/1000).toFixed(3)+" V" : "—");
  $("routes").textContent = masks(run.upper,true)+" / "+masks(run.lower,false);
  $("observed").textContent = masks(run.observed_upper,true)+" / "+masks(run.observed_lower,false)+" · "+(run.samples||0)+" 帧";
  $("run-detail").textContent = run.status === "awaiting_button" ? "请先松开，再按住 XIAO USER/BOOT 按钮 0.25 秒，30 秒内有效。" :
    (run.detail || (active() && run.pulses ? `波形 ${run.pulse || 0} / ${run.pulses} · ${stageNames[run.stage] || ""}` : "")) +
    (["manual","waiting"].includes(run.status) ? ` · 剩余 ${run.remaining_s ?? 0} s` : "");
  $("manual").hidden = run.status !== "manual";
}
async function poll() {
  try {
    const data = await api(`/api/state?owner=${owner}&since=${pointId}&generation=${generation}`);
    if (data.generation !== generation) {points = []; pointId = 0; generation = data.generation;}
    const was = run.status;
    device = data.device; run = data.run;
    if (was !== "manual" && run.status === "manual") { $("manual").reset(); $("manual").querySelector("button").disabled=false; }
    if (data.points.length) {
      points.push(...data.points); points = points.slice(-720);
      pointId = points.at(-1)[0];
    }
    drawState(); drawPlot();
    if (was !== run.status && page === "records" && !active()) await loadRuns();
  } catch (e) {
    if (active()) notice("工作台连接丢失，板端将按心跳超时停机。",true);
  } finally {
    window.setTimeout(poll,230);
  }
}
function drawPlot() {
  if ($("live").hidden) return;
  const c = $("scope"), {width,height} = c.getBoundingClientRect(), ratio = devicePixelRatio || 1;
  if (!width || !height) return;
  c.width = Math.round(width*ratio); c.height = Math.round(height*ratio);
  const x = c.getContext("2d"); x.scale(ratio,ratio); x.font = "11px Segoe UI, sans-serif";
  const left=56, right=width-12, top=18, bottom=height-28;
  const values = points.flatMap(p => p.slice(4).filter((_,i) => enabledChannels[i]));
  let lo=values.length ? Math.min(...values) : 0, hi=values.length ? Math.max(...values) : 1;
  if (hi <= lo) {hi += 1; lo -= 1;}
  const begin = points[0]?.[2] ?? 0, end = points.at(-1)?.[2] ?? 1;
  x.fillStyle="#596b7a"; x.fillText(run.units==="A"?"A":"ADC 码",5,12);
  x.fillText("设备时间（窗口内 s）", left, height-4);
  for (let i=0;i<=4;i++) {
    const y = top+(bottom-top)*i/4;
    x.strokeStyle="#dce5eb"; x.beginPath(); x.moveTo(left,y); x.lineTo(right,y); x.stroke();
    x.fillText(compact(hi-(hi-lo)*i/4),4,y+3);
  }
  for (let i=0;i<5;i++) if (enabledChannels[i]) {
    x.beginPath(); x.strokeStyle=colors[i]; x.lineWidth=1.5;
    let lastStep = null;
    for (const p of points) {
      const xx=left+(right-left)*(p[2]-begin)/Math.max(1,end-begin);
      const yy=bottom-(bottom-top)*(p[4+i]-lo)/(hi-lo);
      if(lastStep === p[1]) x.lineTo(xx,yy); else x.moveTo(xx,yy);
      lastStep=p[1];
    }
    x.stroke();
  }
  x.fillText(((end-begin)/1e6).toFixed(2),right-32,height-4);
}
colors.forEach((color,i) => {
  const b = buttons(electrode(false,i+1),() => {enabledChannels[i]=!enabledChannels[i];
    b.setAttribute("aria-pressed",String(enabledChannels[i])); drawPlot();},"channel channel-"+i);
  b.setAttribute("aria-pressed","true"); $("channels").append(b);
});

function matchingRuns() {
  const words = $("record-search").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return recordEntries.filter(r => {
    if ((recordMode && r.mode !== recordMode) || (recordSource && r.source !== recordSource)) return false;
    const index = [r.sample, r.batch, r.time, r.ref].join(" ").toLowerCase();
    return words.every(word => index.includes(word));
  });
}
function selectableRecord(r) {
  return !(r.ref === run.run && active());
}
function bulkControls(matches = matchingRuns()) {
  const selectable = matches.filter(selectableRecord);
  const within = selectable.reduce((total, r) => total + Number(selectedRecords.has(r.ref)), 0);
  const outside = selectedRecords.size - within;
  const all = $("record-all");
  all.checked = selectable.length > 0 && within === selectable.length;
  all.indeterminate = within > 0 && within < selectable.length;
  all.disabled = bulkBusy || selectable.length === 0;
  $("record-selected").textContent = `已选 ${selectedRecords.size} 条` +
    (outside ? ` · ${outside} 条在当前筛选之外` : "");
  for (const id of ["record-clear", "record-export", "record-delete"])
    $(id).disabled = bulkBusy || selectedRecords.size === 0;
  for (const pick of $("record-list").querySelectorAll(".record-pick")) {
    pick.checked = selectedRecords.has(pick.value);
    pick.disabled = bulkBusy || pick.dataset.running === "true";
  }
}
function bulkFeedback(message, path = null, items = []) {
  const target = $("bulk-feedback");
  target.replaceChildren(elem("p", {textContent:message}));
  if (path) {
    const field = elem("input", {value:path, readOnly:true});
    field.setAttribute("aria-label","导出目录");
    target.append(elem("div", {className:"folder-path"},[field,buttons("复制路径",async () => {
      try { await navigator.clipboard.writeText(path); }
      catch { field.focus(); field.select(); }
    })]));
  }
  if (items.length) target.append(elem("ul",{},items.map(value => elem("li",{textContent:value}))));
  target.hidden = false;
}
async function exportSelected(folder) {
  const refs = [...selectedRecords];
  if (folder === "") {
    $("export-folder").focus();
    return;
  }
  $("export-confirm").close();
  bulkBusy = true;
  bulkControls();
  bulkFeedback(folder ? "正在导出 CSV…" : "请在本机弹出的窗口中选择 CSV 导出文件夹。");
  try {
    const r = await api("/api/records/export-csv", folder ? {refs,folder} : {refs});
    if (r.cancelled) {
      bulkFeedback("已取消导出。");
      return;
    }
    const counts = [`导出 ${r.files.length} 个 CSV`];
    if (r.skipped.length) counts.push(`${r.skipped.length} 条记录没有 CSV`);
    if (r.failed.length) counts.push(`${r.failed.length} 个文件导出失败`);
    bulkFeedback(counts.join(" · "), r.path, r.failed.map(f => `${f.file}：${f.error}`));
  } catch (error) {
    bulkFeedback(error.message);
  } finally {
    bulkBusy = false;
    bulkControls();
  }
}
function confirmDelete() {
  pendingDelete = recordEntries.filter(r => selectedRecords.has(r.ref));
  if (!pendingDelete.length) return;
  $("delete-summary").textContent = `将永久删除以下 ${pendingDelete.length} 条记录的整个文件夹，包含 CSV、原始数据和其他文件。`;
  $("delete-records").replaceChildren(...pendingDelete.map(r => elem("li",{textContent:
    `${r.sample} · ${modes[r.mode]?.[0] || r.mode}${r.batch ? " · 批次 "+r.batch : ""} · ${r.time.slice(0,19).replace("T"," ")}`})));
  $("delete-submit").textContent = `永久删除 ${pendingDelete.length} 条`;
  $("delete-confirm").showModal();
}
async function deleteSelected() {
  const refs = pendingDelete.map(r => r.ref);
  $("delete-confirm").close();
  bulkBusy = true;
  bulkControls();
  bulkFeedback("正在删除所选实验文件夹…");
  try {
    const r = await api("/api/records/delete", {refs, confirmed:true});
    for (const ref of r.removed) selectedRecords.delete(ref);
    await loadRuns();
    const message = `已删除 ${r.deleted.length} 条记录` +
      (r.failed.length ? `，${r.failed.length} 条未完全删除` : "。");
    bulkFeedback(message, null, r.failed.map(f => `${f.path}：${f.error}`));
  } catch (error) {
    bulkFeedback(error.message);
  } finally {
    bulkBusy = false;
    bulkControls();
  }
}
async function showFolder(feedback, ref) {
  feedback.hidden = false;
  feedback.textContent = "正在打开文件夹…";
  try {
    const result = await api("/api/open-folder", ref ? {ref} : {});
    const path = elem("input", {type:"text", value:result.path, readOnly:true});
    path.setAttribute("aria-label", "文件夹路径");
    const copy = buttons("复制路径", async () => {
      try {
        await navigator.clipboard.writeText(path.value);
        copy.textContent = "已复制";
      } catch {
        path.focus();
        path.select();
        copy.textContent = "路径已选中";
      }
    });
    let message = "已请求资源管理器打开此路径，可从任务栏切换到文件夹。";
    if (result.open_error) message = "资源管理器启动失败。可复制路径到资源管理器地址栏。";
    if (result.shown) message = "已将文件夹显示到前台。";
    feedback.replaceChildren(elem("p", {className:"muted",textContent:message}),
      elem("div", {className:"folder-path"},[path,copy]));
  } catch (error) {
    feedback.textContent = error.message;
  }
}
function setRecordFilter(group, value) {
  for (const button of $(group).querySelectorAll("button"))
    button.setAttribute("aria-pressed", String(button.value === value));
}
function renderRuns() {
  const matches = matchingRuns();
  const pages = Math.max(1, Math.ceil(matches.length / RECORDS_PER_PAGE));
  recordPage = Math.min(recordPage, pages - 1);
  const begin = recordPage * RECORDS_PER_PAGE;
  const details = $("run-view"), list = $("record-list"), content = document.createDocumentFragment();
  $("records").append(details);
  const visibleRuns = matches.slice(begin, begin + RECORDS_PER_PAGE);
  if (!visibleRuns.some(r => r.ref === reference)) {
    if (reference) activeRecordRequest++;
    reference = null;
    details.hidden = true;
    $("readout").reset();
  }
  let date = "";
  for (const r of visibleRuns) {
    const day = r.time.slice(0, 10);
    if (day !== date) {
      content.append(elem("h3", {className:"record-date", textContent:day}));
      date = day;
    }
    const state = r.ref === run.run && active() ? run.status : r.status;
    const source = r.source === "simulation" ? "模拟" : "实板";
    const selected = r.ref === reference;
    const heading = elem("h4", {textContent:r.sample});
    const chips = elem("div", {className:"record-tags"},[
      elem("span", {className:"record-tag", textContent:source}),
      elem("span", {className:"record-tag record-"+state, textContent:statuses[state] || state})
    ]);
    const meta = [modes[r.mode]?.[0] || r.mode, r.time.slice(11,19)];
    if (r.batch) meta.push("批次 "+r.batch);
    if (r.segments_done != null) meta.push(r.segments_done+"/"+r.segments_total+" 段");
    if (r.samples != null) meta.push(r.samples.toLocaleString()+" 帧");
    const result = buttons(selected ? "收起结果" : "查看结果", () => {
      showRecord(selected ? null : r.ref).catch(e => notice(e.message,true));
    }, selected ? "" : "primary");
    result.setAttribute("aria-expanded", String(selected));
    result.dataset.record = r.ref;
    const folderFeedback = elem("div", {className:"folder-feedback", hidden:true});
    folderFeedback.setAttribute("aria-live","polite");
    const folder = buttons("打开文件夹", () => showFolder(folderFeedback,r.ref));
    const pick = elem("input",{className:"record-pick",type:"checkbox", value:r.ref});
    pick.setAttribute("aria-label", `选择 ${r.sample} ${r.time.slice(0,19).replace("T"," ")} 的记录`);
    pick.dataset.running = String(!selectableRecord(r));
    pick.addEventListener("change", () => {
      if (pick.checked) selectedRecords.add(r.ref);
      else selectedRecords.delete(r.ref);
      bulkControls();
    });
    const row = elem("article", {className:"record-entry"+(selected?" selected":"")}, [
      elem("div", {className:"record-line"}, [
        pick,
        elem("div", {className:"record-description"}, [
          elem("div",{className:"record-name"},[heading,chips]),
          elem("p",{className:"muted",textContent:meta.join(" · ")})
        ]),
        elem("div", {className:"record-actions"}, [result,folder])
      ]), folderFeedback
    ]);
    if (selected) row.append(details);
    content.append(row);
  }
  if (!matches.length)
    content.append(elem("p", {className:"card muted", textContent:recordEntries.length ? "没有符合条件的记录。" : "还没有实验记录。"}));
  list.replaceChildren(content);
  $("record-count").textContent = matches.length
    ? `显示 ${begin + 1}～${Math.min(begin + RECORDS_PER_PAGE, matches.length)} 条，共 ${matches.length} 条`
    : "共 0 条";
  $("record-count").hidden = false;
  $("record-pages").hidden = pages <= 1;
  $("record-prev").disabled = recordPage === 0;
  $("record-next").disabled = recordPage + 1 === pages;
  $("record-page").textContent = `${recordPage + 1} / ${pages}`;
  setRecordFilter("record-modes", recordMode);
  setRecordFilter("record-sources", recordSource);
  bulkControls(matches);
}

let requestedRecord = null;
async function loadRuns(wanted = null) {
  const load = ++recordLoad, entries = await api("/api/runs");
  if (load !== recordLoad) return;
  recordEntries = entries;
  const available = new Set(entries.filter(selectableRecord).map(r => r.ref));
  for (const ref of selectedRecords) if (!available.has(ref)) selectedRecords.delete(ref);
  if (wanted) {
    $("record-search").value = "";
    recordMode = recordSource = "";
    const index = entries.findIndex(r => r.ref === wanted);
    if (index !== -1) {
      recordPage = Math.floor(index / RECORDS_PER_PAGE);
      await showRecord(wanted);
      return;
    }
  }
  if (reference) await showRecord(reference);
  else renderRuns();
}

async function showRecord(ref) {
  const request = ++activeRecordRequest;
  const hadFocus = document.activeElement?.dataset?.record;
  if (reference !== ref) $("readout").reset();
  reference = ref;
  $("run-view").hidden = true;
  renderRuns();
  if (hadFocus)
    [...$("record-list").querySelectorAll("[data-record]")].find(b => b.dataset.record === hadFocus)?.focus();
  if (!ref || reference !== ref) return;
  const q = encodeURIComponent(ref), rec = await api("/api/run?ref="+q);
  if (request !== activeRecordRequest || reference !== ref) return;
  $("run-view").hidden = false;
  $("record-path").textContent = rec.path;
  $("record-summary").textContent = rec.summary ? rec.summary.detail :
    "运行尚未生成结果。";
  $("downloads").replaceChildren(...rec.files.map(file => elem("a",{
    href:`/api/file?ref=${q}&name=${encodeURIComponent(file)}`,
    textContent:fileLabels[file] || file, title:file
  })));
  $("readout").hidden = !rec.summary || ref.split("/")[1].includes("_SIM_");
  const analysis = $("analysis"); analysis.replaceChildren();
  if (!rec.summary) return;
  const {scan,training} = rec.summary.analysis || {};
  const unit = rec.summary.units === "A" ? "A" : "ADC 码";
  if (rec.steps?.length) {
    const number = (value, divisor = 1) => value ? compact(Number(value) / divisor) : "—";
    analysis.append(elem("h4",{textContent:`各步骤稳定窗口 · ${unit}`}), table(
      ["步骤","电极","目标 V","平均实测 V",...colors.map((_,i)=>electrode(false,i+1))],
      rec.steps.map(s => [
        s.step, masks(Number(s.upper_mask),true)+" / "+masks(Number(s.lower_mask),false),
        number(s.target_mv,1000), number(s.mean_vexc_mv,1000),
        ...colors.map((_,i)=>number(s[electrode(false,i+1)+"_mean_"+rec.summary.units]))
      ])
    ));
    if (rec.summary.segments_total > rec.steps.length)
      analysis.append(elem("p",{className:"muted",textContent:"显示前 16 步，完整结果见步骤统计 CSV。"}));
  }
  if (scan) {
    analysis.append(elem("h3",{textContent:"14 × 5 响应矩阵 · "+unit}),
      elem("p",{className:"muted",textContent:"每对只统计稳定窗口；同一对先算各次均值再求平均。空格表示未取得可用读数。"}));
    const grid = table(["上 / 下",...colors.map((_,i)=>electrode(false,i+1))],
      scan.map((row,i)=>[electrode(true,i+1),...row.map(compact)]));
    const max = Math.max(1e-12,...scan.flat().filter(x=>x!=null).map(Math.abs));
    grid.classList.add("heatmap");
    grid.querySelectorAll("tbody tr").forEach((tr,i) => Array.from(tr.cells).slice(1).forEach((td,j) => {
      if (scan[i][j] != null) {td.classList.add("heat-"+Math.round(Math.abs(scan[i][j])/max*5));}
    }));
    analysis.append(grid);
  }
  if (training) {
    analysis.append(elem("h3",{textContent:"同条件读出 · 后测 − 前测 · "+unit}),
      table(["图案","前测 n","后测 n",...colors.map((_,i)=>electrode(false,i+1))],
        training.map(r=>[r.pattern,r.n_before,r.n_after,...(r.delta||Array(5).fill(null)).map(compact)])));
  }
}
async function currentRun() {
  if (!run.run) return;
  if (page !== "records") {
    requestedRecord = run.run;
    location.hash = "#records";
  } else {
    await loadRuns(run.run);
  }
}
function action(id, fn) {
  $(id).addEventListener("click", async () => {
    try { await fn(); } catch (e) { notice(e.message,true); }
  });
}
function deviceAction(url, body) {
  return async () => {
    if (busy) return;
    busy = true; drawState();
    try {
      const result = await api(url,body());
      if (url === "/api/connect" || url === "/api/refresh") device=result;
      if (url === "/api/disconnect") device=null;
      $("confirmed").checked=false;
      notice(url==="/api/disconnect"?"已请求断开。":"设备状态已更新。");
    } finally { busy=false; drawState(); }
  };
}
action("ports",loadPorts);
action("connect",deviceAction("/api/connect",()=>({source:"usb",port:$("port").value})));
action("simulate",deviceAction("/api/connect",()=>({source:"simulation"})));
action("refresh",deviceAction("/api/refresh",()=>({})));
action("disconnect",deviceAction("/api/disconnect",()=>({})));
action("validate",async () => { const p = await api("/api/validate",config()); preview(p); notice("计划通过校验。"); });
action("start",async () => {
  if (busy) return;
  busy = true; drawState();
  try {
    const configuration = config();
    await api("/api/start",{configuration,owner,confirmed:$("confirmed").checked});
    if ($("sample").value === configuration.sample_id) preference("sample", configuration.sample_id);
    if ($("sample").value.trim() === configuration.sample_id.trim()
        && $("batch").valueAsNumber === Number(configuration.batch)) {
      $("batch").value = Number(configuration.batch) + 1;
      preference("batch", $("batch").value);
      invalidate();
    }
    $("confirmed").checked=false; notice(); run.status="starting";
  } finally { busy=false; drawState(); }
});
action("stop",async () => {await api("/api/stop",{}); notice("停止请求已发送，等待关断确认。");});
action("view-run",currentRun);
action("live-record",currentRun);
action("reload-runs",() => loadRuns());
action("root-folder",() => showFolder($("root-folder-feedback")));
action("record-export",() => $("export-confirm").showModal());
action("export-cancel",() => $("export-confirm").close());
action("export-picker",() => exportSelected());
action("export-to-path",() => exportSelected($("export-folder").value.trim()));
action("record-delete",confirmDelete);
action("delete-cancel",() => $("delete-confirm").close());
action("delete-submit",deleteSelected);
action("record-clear",() => { selectedRecords.clear(); bulkControls(); });
$("record-all").addEventListener("change", e => {
  for (const r of matchingRuns().filter(selectableRecord)) {
    if (e.target.checked) selectedRecords.add(r.ref);
    else selectedRecords.delete(r.ref);
  }
  bulkControls();
});
action("record-prev",() => { if (recordPage > 0) { recordPage--; renderRuns(); } });
action("record-next",() => { recordPage++; renderRuns(); });
$("record-search").addEventListener("input",() => { recordPage=0; renderRuns(); });
for (const [id, choices, change] of [
  ["record-modes", [["","所有实验"],...Object.entries(modes).map(([key, value]) => [key,value[0]])],
    value => { recordMode=value; }],
  ["record-sources", [["","所有来源"],["usb","实板"],["simulation","模拟"]],
    value => { recordSource=value; }]
]) {
  for (const [value, label] of choices) {
    const button = buttons(label,() => {
      if (button.getAttribute("aria-pressed") === "true") return;
      change(value);
      recordPage = 0;
      showRecord(null);
    });
    button.value = value;
    button.setAttribute("aria-pressed", String(value === ""));
    $(id).append(button);
  }
}
$("manual").addEventListener("submit",async e => {
  e.preventDefault();
  const b = $("manual").querySelector("button"); b.disabled=true;
  try {
    await api("/api/continue",{owner,ohm:$("manual-ohm").valueAsNumber,wiring:$("manual-wiring").value,note:$("manual-note").value});
    notice("已记录换阻信息，继续序列。");
  } catch(err) {b.disabled=false; notice(err.message,true);}
});
$("readout").addEventListener("submit",async e => {
  e.preventDefault();
  try {
    const data = {ref:reference,state:$("read-state").value};
    for (const k of ["top","bottom","step","ohm","v","a"]) data[k]=$("read-"+k).valueAsNumber;
    for (const k of ["deformation","photo","notes"]) data[k]=$("read-"+k).value;
    if (!["ohm","v","a"].some(k=>Number.isFinite(data[k])) && !data.notes && !data.photo && !data.deformation)
      throw Error("请填写独立读数或观察备注。");
    await api("/api/readout",data);
    if (reference === data.ref) await showRecord(data.ref);
    notice("已追加到 readout.csv。");
  } catch(err) {notice(err.message,true);}
});
$("edit").addEventListener("input",invalidate);
window.addEventListener("hashchange",go);
window.addEventListener("resize",drawPlot);
restoreFields();
go();
poll();
