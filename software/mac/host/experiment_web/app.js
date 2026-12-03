"use strict";
const $ = (id) => document.getElementById(id);
new ResizeObserver(([entry]) => document.documentElement.style.setProperty("--header-height",
  Math.ceil(entry.target.getBoundingClientRect().height)+"px")).observe(document.querySelector(".top"));
const modes = {
  "01": ["单对电极激励", "选一对电极，施加持续电压或脉冲。"],
  "02": ["单对电极变压序列", "固定电极对，依次关断、设定并核对下一档电压。"],
  "03": ["多电极响应矩阵", "逐对扫描 14 × 5，或按顺序激励多个电极组合。"],
  "04": ["编码刺激与训练验证", "设置训练轮数，以及前测、训练中和最终后测的读出轮次。"],
};
const statuses = {idle:"待运行", starting:"准备中", configuring:"下发计划", awaiting_button:"等待主控按钮",
  running:"运行中", stopping:"正在停止", manual:"等待换阻", waiting:"关断静置", completed:"已完成",
  stopped:"已停止", fault:"故障停机", error:"运行异常", incomplete:"未完成"};
const stages = {idle:"空闲", off_guard:"关断校零", lower_settle:"回流稳定", power_settle:"VEXC 建立",
  settling:"开关稳定", pulse:"有效采样", rest:"休息", ramp_down:"关闭激励", open_routes:"断开电极", complete:"已关断", fault:"故障"};
const faultLabels = {overcurrent:"电流超过保护值，请减小电压或负载", voltage:"激励电压异常，请检查供电与负载",
  route:"电极开关检查失败，请检查接线", transport:"采样芯片通信失败，请检查连接", crc:"数据校验失败，请检查USB与接线",
  sequence:"采样不连续，请降低采样速度", timestamp:"采样时间异常，请重新连接", saturation:"采样超量程，请减小电压或负载",
  sample_overflow:"采样缓存已满，请降低采样速度", event_overflow:"状态缓存已满，请降低采样速度",
  drdy_timeout:"采样芯片无应答，请检查连接", host_timeout:"电脑连接超时，请重新连接", resync:"采样芯片已复位，请重新连接",
  not_ready:"主控未就绪，请重新连接", not_integrated:"固件不匹配，请更新固件", config:"参数检查失败，请校验计划",
  busy:"主控忙，请先停止当前实验", aborted:"实验已取消", settings_storage:"设置保存失败，请重新应用"};
function readableMessage(message) {
  return faultLabels[message] || (/[\u3400-\u9fff]/.test(message || "") ? message : "连接或记录异常，请检查USB与保存目录");
}
const stageNames = {before:"前测", training:"训练", checkpoint:"轮后读出", after:"最终后测", excitation:"激励", scan:"逐对扫描", combination:"组合"};
const activeStates = new Set(["starting","configuring","awaiting_button","running","stopping","manual","waiting"]);
const colors = ["#007887","#2762b2","#ad6110","#8050aa","#a83755"];
const patternLibrary = [
  [[1,2,8,9],[1,5]], [[3,4,10,11],[2,5]], [[6,7,13,14],[3,5]],
  [[1,7,8,14],[4,5]], [[1,2,3,4],[1,4]], [[11,12,13,14],[2,4]],
  [[2,3,9,10],[3,4]], [[4,5,11,12],[1,3]], [[5,6,8,9],[2,3]], [[7,10,12,13],[1,2]]
];
const enabledChannels = colors.map(() => true);
const owner = crypto.randomUUID();
let page, device, run = {}, generation = 0, pointId = 0, points = [], busy = false, reference = null, portsLoaded = false;
let recordLoad = 0;
let manualKey = null;
let configRevision = 0, validationRequest = 0, confirmedConfiguration = null;
let settingsEdited = false, lastSettingsKey = null;
let monitorRef = null;
let recordEntries = [], recordPage = 0, recordMode = "", recordSource = "", activeRecordRequest = 0;
const selectedRecords = new Set();
let pendingDelete = [], bulkBusy = false;
const RECORDS_PER_PAGE = 15;
const fileLabels = {
  "current.csv":"电流结果（mA）CSV",
  "experiment.json":"实验配置", "summary.json":"结果摘要", "steps.csv":"步骤统计 CSV（原始单位）",
  "samples.csv":"采样明细（含 mA）CSV", "samples_original.csv":"采样文件（原样）CSV",
  "scan.csv":"扫描矩阵 CSV（原始单位）", "training.csv":"训练读出 CSV（原始单位）", "pulses.csv":"逐脉冲统计 CSV（原始单位）",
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
function electrode(upper, id) { return "T" + String(upper ? id : id + 14).padStart(2,"0"); }
function channelName(i) { return `电流${i+1}（T${i+15}）`; }
function masks(n, upper) {
  return Array.from({length:upper ? 14 : 5}, (_, i) => (n & (1 << i)) ? electrode(upper,i+1) : null).filter(Boolean).join(" ") || "—";
}
function pairEditor(multiple = false, defaultUpper = [1], defaultLower = [1]) {
  const make = (upper, values) => {
    const title = upper ? "激励端 T01～T14" : "回流端 T15～T19";
    const count = upper ? 14 : 5;
    if (!multiple) {
      const field = select(Array.from({length:count}, (_, i) => [i+1,electrode(upper,i+1)]));
      field.value = values[0];
      return [labeled(title, field), () => [+field.value], v => {field.value = v[0];}];
    }
    const chips = elem("div",{className:upper ? "chips electrode-grid" : "chips return-grid"});
    const controls = Array.from({length:count}, (_, i) => {
      const check = input(i+1,{type:"checkbox",checked:values.includes(i+1)});
      chips.append(labeled(electrode(upper,i+1),check));
      return check;
    });
    return [elem("fieldset",{},[elem("legend",{textContent:title}),chips]),
      () => controls.filter(e => e.checked).map(e => +e.value),
      v => controls.forEach(e => {e.checked = v.includes(+e.value);})];
  };
  const [t, readT, setT] = make(true,defaultUpper);
  const [b, readB, setB] = make(false,defaultLower);
  return {node:elem("div",{className:multiple?"electrodes":"row"},[t,b]),
          read:() => ({upper:readT(),lower:readB()}),
          write:d => {setT(d.upper); setB(d.lower);}};
}
function waveform(time = 300) {
  const v = input(5, {type:"number", min:2, max:9, step:.5, inputMode:"decimal", required:true});
  const millivolts = () => {
    const volts = v.valueAsNumber;
    // The spinner uses half-volt steps. A typed value may have millivolt precision.
    return volts >= 2 && volts <= 9 && Number(volts.toFixed(3)) === volts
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
      duty:duty.valueAsNumber,count:count.valueAsNumber,rest_ms:rest.valueAsNumber}),
    write:d => {
      v.value = d.mv == null ? "" : d.mv/1000; wave.value = d.wave;
      for (const [field,key,fallback] of [[duration,"duration_ms",time],[period,"period_ms",400],
          [duty,"duty",50],[count,"count",5],[rest,"rest_ms",0]]) field.value = d[key] ?? fallback;
      update();
    }};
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
  return {node:container,add,read:() => rows.map(x => x.row.read()),
    replace:items => {rows.splice(0); container.replaceChildren(); items.forEach(add);}};
}
function sequenceRow(manual = false) {
  if (manual) {
    const message = input("",{maxLength:240,placeholder:"断电更换外接电阻"});
    return {title:"人工换阻",node:labeled("操作提示",message),read:() => ({kind:"manual",message:message.value}),
      write:d => {message.value = d.message || "";}};
  }
  const s = waveform(), repeat = integer(1,1,200);
  return {title:"电压档位",node:elem("div",{},[s.node,labeled("步骤重复次数",repeat)]),
    read:() => ({kind:"segment",repeat:repeat.valueAsNumber,...s.read()}),
    write:d => {repeat.value = d.repeat ?? 1; s.write(d);}};
}
function patternRow(name, training, t = [1,3], b = [1,2]) {
  const id = input(name,{maxLength:48});
  const route = pairEditor(true,t,b);
  const w = training ? waveform() : null;
  const repeat = training ? integer(1,1,200) : null;
  const preset = select(patternLibrary.map((p,i) => [i,`P${i} · ${p[0].map(t=>electrode(true,t)).join(" ")}`]));
  const apply = buttons("套用图案",() => {
    const i = +preset.value, [upper,lower] = patternLibrary[i];
    id.value = "P"+i; route.write({upper,lower:training ? lower : [1,2,3,4,5]});
    invalidate();
  });
  return {title:training?"训练图案":"读出图案",node:elem("div",{},[
    elem("div",{className:"row"},[labeled("方案图案 P0–P9",preset),apply]),labeled("图案名称",id),route.node,
    ...(training?[w.node,labeled("图案重复次数",repeat)]:[])]), read:() => ({
      name:id.value,...route.read(),...(training?{...w.read(),repeat:repeat.valueAsNumber}:{})
    }), write:d => {id.value=d.name; route.write(d); if (training) {w.write(d); repeat.value=d.repeat ?? 1;}}};
}
function comboRow(t = [1], b = [1,2,3,4,5]) {
  const route = pairEditor(true,t,b);
  return {title:"通断组合",node:route.node,read:route.read,write:route.write};
}
const editors = {};
function editor(mode, make) {
  const form = make();
  const section = elem("div",{id:"page-"+mode,hidden:true},form.components);
  $("editors").append(section);
  editors[mode] = {section,read:form.read,write:form.write};
}

editor("01",() => {
  const p = pairEditor(), w = waveform();
  return {components:[p.node,w.node],
    read:() => ({...p.read(),stimulus:w.read()}),write:d => {p.write(d); w.write(d.stimulus);}};
});
editor("02",() => {
  const p = pairEditor();
  const steps = stack([sequenceRow(),sequenceRow()]);
  return {components:[elem("h3",{textContent:"固定电极对"}),p.node,steps.node,
    elem("div",{className:"row"},[buttons("＋ 电压步骤",() => steps.add(sequenceRow())),
        buttons("＋ 人工换阻",() => steps.add(sequenceRow(true)))])],
    read:() => ({...p.read(),steps:steps.read()}),write:d => {
      p.write(d); steps.replace(d.steps.map(s => {const r=sequenceRow(s.kind === "manual"); r.write(s); return r;}));
    }};
});
editor("03",() => {
  const type = select([["scan","自动扫描全部 70 对"],["combo","按组合顺序激励"]]);
  const order = select([["sequential","顺序扫描"],["random","随机扫描（保存顺序）"]]);
  const seed = integer(20261125,0,2147483647);
  const seedField = labeled("随机种子",seed);
  const orderField = elem("div",{className:"row"},[labeled("扫描顺序",order),seedField]);
  const updateOrder = () => {orderField.hidden=type.value!=="scan";seedField.hidden=order.value!=="random";};
  order.addEventListener("change",updateOrder);type.addEventListener("change",updateOrder);updateOrder();
  const w = waveform(200), repeat = integer(1,1,20);
  const state = input("",{maxLength:120,placeholder:"例如 生长后 / 去除电解质后"});
  const combos = stack([comboRow()]);
  const controls = elem("div",{hidden:true},[combos.node,buttons("＋ 电极组合",() => combos.add(comboRow()))]);
  type.addEventListener("change",() => { controls.hidden = type.value !== "combo"; });
  return {components:[elem("div",{className:"row"},[labeled("运行方式",type),labeled("每组重复次数",repeat),labeled("样品测量状态",state)]),
    orderField,w.node,controls],read:() => ({scan:type.value==="scan",stimulus:w.read(),repeat:repeat.valueAsNumber,
      scan_order:order.value,random_seed:seed.valueAsNumber,
      matrix_state:state.value,routes:combos.read()}),write:d => {
        type.value=d.scan ? "scan" : "combo"; type.dispatchEvent(new Event("change"));
        order.value=d.scan_order || "sequential"; seed.value=d.random_seed ?? 20261125;updateOrder();
        w.write(d.stimulus); repeat.value=d.repeat ?? 1; state.value=d.matrix_state || "";
        if (!d.scan) combos.replace(d.routes.map(s => {const r=comboRow(); r.write(s); return r;}));
      }};
});
function trainingReadoutSettings(config) {
  const modern = ["before_rounds", "after_rounds", "read_after_cycles", "checkpoint_rounds"].some(key => Object.hasOwn(config,key));
  const legacyCount = modern ? 1 : config.read_repeat ?? 1;
  return {
    before_rounds: config.before_rounds ?? legacyCount,
    after_rounds: config.after_rounds ?? legacyCount,
    read_after_cycles: config.read_after_cycles ?? [],
    checkpoint_rounds: config.checkpoint_rounds ?? 1,
    read_order: config.read_order ?? (modern ? "round" : "pattern")
  };
}
editor("04",() => {
  const group = select([["trained","训练组"],["untrained","未训练对照"],["sham","刺激对照（自行设定匹配图案）"]]);
  const cycles = integer(1,1,200), wait = integer(0,0,600);
  const before = integer(1,0,20), after = integer(1,0,20), checkpointRounds = integer(1,1,20);
  const checkpoints = input("",{maxLength:900,placeholder:"例如 1, 3, 5"});
  const order = select([["round","按整套图案逐轮读取"],["pattern","同一图案连续重复（旧配方）"]]);
  order.setAttribute("aria-label","重复读出顺序");
  const readAfterCycles = () => checkpoints.value.split(/[\s,，]+/).filter(Boolean)
    .map(value => /^\d+$/.test(value) ? Number(value) : value);
  const w = waveform(200), rp = stack([patternRow("A",false),patternRow("B",false,[2,4],[1,2])]);
  const train = stack([patternRow("训练 A",true),patternRow("训练 B",true,[2,4],[1,2])]);
  const cycleField = labeled("训练轮数",cycles);
  const waitField = labeled("最终后测前静置 s",wait);
  const checkpointsRow = elem("div",{className:"row"},[labeled("在哪些训练轮后读取",checkpoints),labeled("每个节点的读出轮数",checkpointRounds)]);
  const readout = elem("div",{},[elem("h3",{textContent:"各阶段共用的读出图案与波形"}),w.node,rp.node,
    buttons("＋ 读出图案",() => rp.add(patternRow("图案 "+(rp.read().length+1),false)))]);
  const scheduling = elem("details",{className:"disclosure training-schedule"},[elem("summary",{textContent:"训练中插入读出 / 读出顺序"}),
    checkpointsRow,elem("p",{className:"muted",textContent:"例如填 1, 3, 5，会在完成第 1、3、5 个训练轮后读出。其余训练轮照常执行。"}),
    labeled("重复读出顺序",order)]);
  const training = elem("div",{},[elem("h3",{textContent:"训练 / 对照刺激图案"}),train.node,
    buttons("＋ 训练图案",() => train.add(patternRow("图案 "+(train.read().length+1),true)))]);
  const sync = () => {
    const trained = group.value !== "untrained";
    const between = trained && readAfterCycles().length > 0;
    training.hidden = cycleField.hidden = checkpointsRow.hidden = !trained;
    checkpointRounds.disabled = !between;
    waitField.hidden = after.valueAsNumber === 0;
    readout.hidden = before.valueAsNumber === 0 && after.valueAsNumber === 0 && !between;
  };
  for (const field of [group,before,after,checkpoints]) field.addEventListener("input",sync);
  sync();
  return {
    components:[elem("div",{className:"row"},[labeled("实验组别",group)]),
      elem("div",{className:"row training-rounds"},[labeled("前测轮数",before),cycleField,labeled("最终后测轮数",after),waitField]),
      elem("p",{className:"muted",textContent:"前测或最终后测填 0 即跳过该阶段。读出轮数按下面的图案顺序执行。"}),
      scheduling,readout,training],
    read:() => ({group:group.value,cycles:cycles.valueAsNumber,wait_s:wait.valueAsNumber,
      before_rounds:before.valueAsNumber,after_rounds:after.valueAsNumber,
      read_after_cycles:group.value === "untrained" ? [] : readAfterCycles(),
      checkpoint_rounds:checkpointRounds.valueAsNumber,read_order:order.value,
      read_wave:w.read(),readouts:rp.read(),training:train.read()}),
    write:d => {
      const settings = trainingReadoutSettings(d);
      group.value=d.group; cycles.value=d.cycles ?? 1; wait.value=d.wait_s ?? 0;
      before.value=settings.before_rounds; after.value=settings.after_rounds;
      checkpoints.value=settings.read_after_cycles.join(", "); checkpointRounds.value=settings.checkpoint_rounds;
      order.value=settings.read_order;
      scheduling.open = settings.read_after_cycles.length > 0;
      if (d.read_wave) w.write(d.read_wave);
      if (d.readouts) rp.replace(d.readouts.map(s => {const r=patternRow(s.name,false); r.write(s); return r;}));
      if (d.group !== "untrained" && d.training) train.replace(d.training.map(s => {const r=patternRow(s.name,true); r.write(s); return r;}));
      sync();
    }
  };
});

function active() { return activeStates.has(run.status); }
function recipeConfig(mode, parameters) {
  return {...withRate(parameters),mode,sample_id:"配方校验",batch:"1",material:"",notes:""};
}
function withRate(parameters) {
  const {sample_interval_us, current_limit_ma, ...recipe} = parameters;
  return {...recipe,sample_interval_us:device?.sample_interval_us ?? +$("sample-rate").value,
    ...(device?.current_limit_ma != null ? {current_limit_ma:device.current_limit_ma} : {})};
}
function readParameters(mode) { return withRate(editors[mode].read()); }
const presetUndo = {};
const selectedPreset = {}, presetNames = {};
let renamingPreset = null;
function personalPresets(mode) {
  try {
    const rows = JSON.parse(localStorage.getItem("pnn-workbench:presets:"+mode) || "[]");
    return Array.isArray(rows) ? rows.filter(x => typeof x?.name === "string" && x.name.length <= 48 &&
      x.parameters && typeof x.parameters === "object" && !Array.isArray(x.parameters)).slice(0,20)
      .map(x => {
        let parameters = x.parameters;
        if (mode === "04" && !Object.hasOwn(parameters,"before_rounds")) {
          const {group,cycles,wait_s,read_wave,readouts,training} = parameters;
          parameters = {group,cycles,wait_s,...trainingReadoutSettings(parameters),read_wave,readouts,training};
        }
        return {...x,parameters:withRate(parameters),id:typeof x.id === "string" && x.id ? x.id : "legacy:"+x.name};
      }) : [];
  } catch { return []; }
}
function storePresets(mode, rows) {
  // A failed write must not be presented as a successful persistent save.
  localStorage.setItem("pnn-workbench:presets:"+mode,JSON.stringify(rows));
}
function writeRecipe(mode, parameters, plan, remember = true, selectedId = null, name = "") {
  const previous = structuredClone(readParameters(mode));
  try {
    editors[mode].write(structuredClone(parameters));
  }
  catch (e) { editors[mode].write(previous); throw e; }
  if (remember) presetUndo[mode] = {parameters:previous,selectedId:selectedPreset[mode],name:presetNames[mode] || ""};
  else delete presetUndo[mode];
  selectedPreset[mode]=selectedId;
  presetNames[mode]=name;
  $("confirmed").checked=false;
  history.replaceState(null,"","#"+mode);
  go();
  $("editor-panel").open = !plan;
  if (plan) preview(plan);
}
async function loadPreset(mode, parameters, name, selectedId = null) {
  if (active() || busy) return;
  busy=true; drawState();
  try {
    notice("正在校验配置…");
    const plan = await validatePlan(recipeConfig(mode,parameters));
    if (active()) throw Error("实验已开始，请等待结束后载入");
    writeRecipe(mode,parameters,plan,true,selectedId,selectedId?.startsWith("builtin:") ? "" : name);
    notice(`已载入「${name}」并通过校验。`);
  } catch (e) { notice(e.message,true); }
  finally {busy=false;drawState();}
}
function presetSummary(mode,p) {
  try {
    const voltage = mv => mv == null ? "电压待填写" : `${mv/1000} V`;
    const wave = w => `${voltage(w.mv)} · ${w.wave === "pulse" ? `${w.period_ms} ms / ${w.duty}% / ${w.count} 次` : `持续 ${w.duration_ms || "—"} ms`}`;
    const pair = `${p.upper?.map(i=>electrode(true,i)).join(" ") || "—"} / ${p.lower?.map(i=>electrode(false,i)).join(" ") || "—"}`;
    if (mode === "01") return `${pair} · ${wave(p.stimulus)}`;
    if (mode === "02") {
      const rows = p.steps.filter(r=>r.kind === "segment");
      const levels = rows.slice(0,5).map(r=>voltage(r.mv)).join(" → ");
      const pauses = p.steps.length - rows.length;
      return `${pair} · ${levels || "待添加电压"}${rows.length>5 ? " …" : ""}${pauses ? ` · ${pauses} 次换阻` : ""}`;
    }
    if (mode === "03") {
      const route = p.scan ? `70 对${p.scan_order === "random" ? "随机" : "顺序"}扫描` : `${p.routes.length} 个电极组合`;
      return `${route} · 每组 ${p.repeat || "—"} 次 · ${wave(p.stimulus)}`;
    }
    const group = {trained:"训练组",sham:"刺激对照",untrained:"未训练对照"}[p.group] || "读出";
    const read = trainingReadoutSettings(p);
    const stages = [`前测 ${read.before_rounds} 轮`];
    if (p.group !== "untrained") stages.push(`训练 ${p.cycles ?? "—"} 轮`);
    if (read.read_after_cycles.length) stages.push(`${read.read_after_cycles.length} 个轮后读出节点`);
    stages.push(`最终后测 ${read.after_rounds} 轮`);
    return `${group} · ${stages.join(" · ")}`;
  } catch { return "展开查看参数"; }
}
function drawPresetStatus() {
  if (!(page in editors)) return;
  const parameters = readParameters(page);
  const selected=personalPresets(page).find(p=>p.id === selectedPreset[page]);
  const dirty=!!selected && (JSON.stringify(parameters) !== JSON.stringify(selected.parameters) ||
    $("preset-name").value.trim() !== selected.name);
  $("parameter-summary").textContent = presetSummary(page,parameters);
  $("preset-current").textContent=selected ? `${selected.name}${dirty ? " · 有未保存修改" : " · 已保存"}` : "";
  $("preset-current").dataset.dirty=String(dirty);
  $("preset-update").hidden=!selected;
  $("preset-save").textContent=selected ? "另存为新配置" : "添加配置";
}
function openPresetRename(mode,id) {
  if (active() || busy) return;
  const p=personalPresets(mode).find(p=>p.id === id);
  if (!p) return;
  renamingPreset={mode,id};
  $("preset-rename-name").value=p.name;
  $("preset-rename-error").hidden=true;
  $("preset-rename-dialog").showModal();
  $("preset-rename-name").focus();$("preset-rename-name").select();
}
function renderPresets() {
  if (!(page in editors)) return;
  const mode=page;
  $("preset-builtins").replaceChildren(...window.PNN_PRESETS[mode].map(p => {
    const id = "builtin:"+p.id;
    const b=buttons("",() => loadPreset(mode,p.parameters,p.name,id),"preset-card");
    b.dataset.preset=p.id;
    b.setAttribute("aria-pressed",String(id === selectedPreset[mode]));
    b.append(elem("strong",{textContent:p.name}),elem("span",{textContent:p.detail}));
    return b;
  }));
  const hints={
    "01":"预设激励端 T01、回流端 T15（电流1），请按实际接线修改。短时试测是起始参数，不代表样品已验证可承受。",
    "02":"预设不插入人工换阻，自动完成各档。升降压结果同时受到刺激历史影响；各档默认段后休息 1 s。",
    "03":"训练前、后扫描采用相同种子和读出参数。2 V 读出也可能改变样品，应另做只读对照。",
    "04":"A / B 为入门示例，可更换电极。对照请使用独立样品或区域；未训练组 39 s 仅补齐名义时长，不含调压与关断等待，应按实际训练耗时调整。"
  };
  $("preset-hint").textContent=hints[mode];
  const personal=personalPresets(mode);
  $("personal-group").hidden=!personal.length;
  $("preset-personal").replaceChildren(...personal.map(p => {
    const selected=p.id === selectedPreset[mode];
    const load=buttons("",() => loadPreset(mode,p.parameters,p.name,p.id),"preset-card");
    load.setAttribute("aria-pressed",String(selected));
    load.append(elem("strong",{textContent:p.name}),elem("span",{textContent:presetSummary(mode,p.parameters)}));
    const card=elem("article",{className:"personal-preset"+(selected ? " selected" : "")},[
      load,elem("div",{className:"row personal-actions"},[
      buttons("重命名",() => openPresetRename(mode,p.id)),
      buttons("删除",() => {
        if (active() || busy) return;
        try {
          storePresets(mode,personalPresets(mode).filter(x => x.id !== p.id));
          if (selectedPreset[mode] === p.id) selectedPreset[mode]=null;
          renderPresets();drawState();notice(`已删除配置「${p.name}」，当前表单参数保留。`);
        } catch {notice("无法保存修改，请检查浏览器存储空间或权限。",true);}
      })
    ])]);
    card.dataset.presetId=p.id;
    return card;
  }));
  drawPresetStatus();
}
async function savePersonalPreset(update) {
  if (active() || busy || !(page in editors)) return;
  const mode=page, name=$("preset-name").value.trim();
  if (!name) {notice("请先给这份配置起个名称。",true);$("preset-name").focus();return;}
  if (name.length > 48) {notice("配置名称最多 48 字。",true);return;}
  const parameters=structuredClone(readParameters(mode));
  busy=true;drawState();
  try {
    await validatePlan(recipeConfig(mode,parameters));
    const rows=personalPresets(mode), existing=update ? rows.find(p=>p.id === selectedPreset[mode]) : null;
    if (update && !existing) throw Error("请先点击要修改的个人配置。");
    if (rows.some(p=>p.name === name && p.id !== existing?.id)) throw Error("这个名称已被使用，请填写不同名称；修改原配置请先载入，再点「保存修改」。");
    if (!update && rows.length >= 20) throw Error("每个实验最多保存 20 份个人配置，请先删除不用的配置。");
    const saved={id:existing?.id || crypto.randomUUID(),name,parameters};
    storePresets(mode,existing ? rows.map(p=>p.id === saved.id ? saved : p) : [...rows,saved]);
    selectedPreset[mode]=saved.id;presetNames[mode]=name;
    renderPresets();
    notice(`已${update ? "更新" : "添加"}配置「${name}」，重新打开网页仍可使用。`);
  } catch(e) {notice("配置未保存："+e.message,true);}
  finally {busy=false;drawState();}
}
$("preset-save").addEventListener("click",() => savePersonalPreset(false));
$("preset-update").addEventListener("click",() => savePersonalPreset(true));
$("preset-name").addEventListener("input",() => {presetNames[page]=$("preset-name").value;drawPresetStatus();});
$("preset-rename-cancel").addEventListener("click",() => $("preset-rename-dialog").close());
$("preset-rename-submit").addEventListener("click",() => {
  if (active() || busy || !renamingPreset) return;
  try {
    const {mode,id}=renamingPreset,name=$("preset-rename-name").value.trim(),rows=personalPresets(mode);
    if (!name || name.length > 48) throw Error("名称须为 1～48 字。");
    if (!rows.some(p=>p.id === id)) throw Error("配置已删除，请关闭后重新选择。");
    if (rows.some(p=>p.id !== id && p.name === name)) throw Error("这个名称已被使用，请换一个名称。");
    storePresets(mode,rows.map(p=>p.id === id ? {...p,name} : p));
    if (selectedPreset[mode] === id) {
      presetNames[mode]=name;
      if (page === mode) $("preset-name").value=name;
    }
    $("preset-rename-dialog").close();renderPresets();drawState();notice(`已重命名为「${name}」。`);
  } catch(e) {
    $("preset-rename-error").textContent=e.message;$("preset-rename-error").hidden=false;
  }
});
$("preset-rename-name").addEventListener("keydown",event => {
  if (event.key === "Enter") {event.preventDefault();$("preset-rename-submit").click();}
});
window.addEventListener("storage",event => {
  if (page in editors && (event.key === "pnn-workbench:presets:"+page || event.key === null)) {
    renderPresets();drawState();
  }
});
$("preset-undo").addEventListener("click",() => {
  if (active() || busy || !presetUndo[page]) return;
  try {
    const previous=presetUndo[page];
    const id=previous.selectedId?.startsWith("builtin:") || personalPresets(page).some(p=>p.id === previous.selectedId)
      ? previous.selectedId : null;
    writeRecipe(page,previous.parameters,null,false,id,previous.name);
    notice("已恢复载入前的参数，可继续编辑或校验。");
  } catch(e) {notice(e.message,true);}
});
$("recipe-save").addEventListener("click",async () => {
  try {
    const mode=page, parameters=readParameters(mode);
    await validatePlan(recipeConfig(mode,parameters));
    const url=URL.createObjectURL(new Blob([JSON.stringify({schema:"pnn-experiment-recipe-v1",mode,parameters},null,2)],{type:"application/json"}));
    const a=elem("a",{href:url,download:`PNN_E${mode}_recipe_${new Date().toISOString().replace(/[-:]/g,"").replace(/T/,"_").slice(0,15)}.json`});
    a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
    notice("实验配方已导出。包含电极、波形和序列参数，样品编号与批次由当前页面填写。");
  } catch(e) {notice(e.message,true);}
});
$("recipe-load").addEventListener("click",() => {if (!active()) $("recipe-file").click();});
$("recipe-file").addEventListener("change",async event => {
  let importing=false;
  try {
    if (active() || busy) throw Error("请等待当前实验或操作结束后导入配方");
    const file=event.target.files[0]; if (!file) return;
    if (file.size > 262144) throw Error("配方文件不能超过 256 KB");
    importing=true;busy=true;drawState();notice("正在校验配方…");
    const data=JSON.parse(await file.text());
    if (data.schema !== "pnn-experiment-recipe-v1" || !Object.hasOwn(editors,data.mode) ||
        !data.parameters || Array.isArray(data.parameters) || typeof data.parameters !== "object") throw Error("请选择四实验工作台导出的配方 JSON");
    const plan=await validatePlan(recipeConfig(data.mode,data.parameters));
    if (active()) throw Error("实验已开始，请等待结束后导入");
    writeRecipe(data.mode,data.parameters,plan);
    notice("已载入并校验配方。请填写当前样品信息，再开始实验。");
  } catch(e) {notice(e.message,true);}
  finally {event.target.value="";if(importing){busy=false;drawState();}}
});
function invalidate() {
  configRevision++;
  validationRequest++;
  confirmedConfiguration = null;
  $("confirmed").checked = false;
  $("preview").hidden = true;
  $("preview-content").replaceChildren();
  $("preview-summary").textContent = "参数已更改，请重新校验";
  notice();
  drawPresetStatus();
}
function configurationKey(value) { return JSON.stringify(value); }
function notice(message="", error=false) {
  const n = $("notice");
  n.textContent = error && message ? readableMessage(message) : message;
  n.hidden = !message; n.classList.toggle("error", error);
  n.setAttribute("role", error ? "alert" : "status");
  if (error && message) n.scrollIntoView({block:"nearest"});
}
async function api(path, data) {
  const result = await fetch(path, data === undefined ? {} : {method:"POST",
    headers:{"Content-Type":"application/json","X-PNN-Console":"1"},body:JSON.stringify(data)});
  const body = await result.json();
  if (!result.ok) throw Error(body.error || "本地请求失败");
  return body;
}
async function validatePlan(configuration) {
  const plan = await api("/api/validate",configuration);
  if (configuration.mode === "04" && !Object.hasOwn(plan.metadata || {},"read_order")) {
    throw Error("请关闭原工作台启动窗口，再双击「打开四实验工作台.cmd」载入新的读出计划功能。");
  }
  return plan;
}
function go() {
  const next = location.hash.slice(1);
  const previous = page;
  page = Object.hasOwn(editors,next) || next === "records" ? next : "device";
  for (const elem of document.querySelectorAll("[data-page]")) elem.hidden = elem.id !== page;
  for (const [key,value] of Object.entries(editors)) value.section.hidden = key !== page;
  for (const link of document.querySelectorAll("nav a")) {
    const on = link.hash === "#"+page;
    link.classList.toggle("selected",on);
    if (on) link.setAttribute("aria-current","page"); else link.removeAttribute("aria-current");
  }
  $("edit").hidden = !(page in editors);
  if (page in editors) {
    const [title,description] = modes[page];
    $("experiment-title").textContent = title;
    $("experiment-intro").textContent = description;
    if (previous !== page) {
      $("preset-tools").open = false;
      $("editor-panel").open = false;
    }
  }
  $("preset-name").value=presetNames[page] || "";
  renderPresets();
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
    notes:$("notes").value,...readParameters(page)};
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
function stepStage(step) {
  if (step.stage === "checkpoint") return `第 ${step.cycle} 训练轮后读出`;
  if (step.stage === "training" && step.cycle) return `训练第 ${step.cycle} 轮`;
  return stageNames[step.stage] || "";
}
function preview(plan, expanded = false) {
  const p = $("preview-content"), lines = plan.actions;
  const showEnd = plan.mode === "04" && lines.length > 20;
  const visible = showEnd ? [...lines.slice(0,14),null,...lines.slice(-6)] : lines.slice(0,20);
  const rows = visible.map(x => x === null ? ["…","中间步骤已折叠","—","—","—","—","—"] : x.kind === "segment"
    ? [x.index,x.name,stepStage(x),masks(x.upper,true)+" / "+masks(x.lower,false),
      x.mv/1000,x.off_ms ? `${x.on_ms} / ${x.off_ms} × ${x.count}` : x.on_ms,x.rest_ms]
    : ["—",x.message,x.kind==="manual"?"人工暂停":"静置","—","—","—",x.duration_ms || "—"]);
  $("preview-summary").textContent = `${plan.segments} 个电气步骤 · 计划 ${plan.nominal_ms/1000} s` +
    (plan.sample_interval_us ? ` · 每路 ${(1e6/plan.sample_interval_us).toFixed(1)} 次/秒` : "");
  p.replaceChildren(elem("p",{className:"muted",textContent:"计划时长包含波形与休息，另计设压与人工等待。"}));
  if (plan.mode === "04") {
    const m = plan.metadata;
    const trainingRounds = new Set(lines.filter(x=>x.stage === "training").map(x=>x.cycle)).size;
    const parts = [];
    if (m.before_rounds) parts.push(`前测 ${m.before_rounds} 轮`);
    if (trainingRounds) parts.push(`训练 ${trainingRounds} 轮`);
    if (m.read_after_cycles?.length) parts.push(`第 ${m.read_after_cycles.join("、")} 训练轮后各读 ${m.checkpoint_rounds} 轮`);
    if (m.after_rounds) parts.push(`最终后测 ${m.after_rounds} 轮`);
    p.append(elem("p",{className:"plan-sequence",textContent:parts.join(" · ")}));
  }
  p.append(table(["步骤","名称","阶段","电极","VEXC / V","ON / OFF ms × 次","休息 ms"],rows));
  if (lines.length > 20) p.append(elem("p",{className:"muted",textContent:showEnd ?
    "显示开头 14 项和最后 6 项，完整计划将写入 experiment.json。" : "预览前 20 项，完整计划将写入 experiment.json。"}));
  $("preview").open = expanded;
  $("preview").hidden = false;
}
async function loadPorts() {
  const previous = $("port").value, ports = await api("/api/ports");
  $("port").replaceChildren(option(ports.length ? "选择串口" : "未发现串口",""),
    ...ports.map(p => option(p.port + " · "+p.description,p.port)));
  if (ports.some(p => p.port === previous)) $("port").value = previous;
  portsLoaded = true;
}
function settingsPending() {
  return !!device?.device_settings_supported &&
    (+$("sample-rate").value !== device.sample_interval_us ||
     !$("current-limit-ma").validity.valid || +$("current-limit-ma").value !== device.current_limit_ma);
}
function settingsDescription() {
  if (!device) return "尚未连接主控";
  const scope = device.current_limit_scope === "channel" ? "每通道保护" : "旧版总电流保护";
  return `每路 ${(device.sample_rate_hz || 976.5625).toFixed(1)} 次/秒 · ${scope} ${device.current_limit_ma != null ? device.current_limit_ma+" mA" : "固定阈值"}`;
}
function syncDeviceSettings(force = false) {
  const key = device ? JSON.stringify([device.source,device.port,device.sample_interval_us,
    device.current_limit_ma,device.min_current_limit_ma,device.max_current_limit_ma]) : null;
  if (!force && key === lastSettingsKey) return;
  const previous = lastSettingsKey;
  lastSettingsKey = key;
  if (force) settingsEdited = false;
  if (device && !settingsEdited) {
    $("sample-rate").value = device.sample_interval_us || 1024;
    $("current-limit-ma").value = device.current_limit_ma ?? 500;
    $("current-limit-ma").min = device.min_current_limit_ma ?? 1;
    $("current-limit-ma").max = device.max_current_limit_ma ?? 1000;
  }
  if (previous !== null && previous !== key) invalidate();
}
function drawState() {
  syncDeviceSettings();
  const locked=active() || busy;
  const compatible = device?.current_limit_scope === "channel" && device.settings_persistent;
  const settingsReady = !!device?.device_settings_supported && compatible && device.ready && device.routes_off && !locked;
  for (const id of ["sample-rate","current-limit-ma"]) $(id).disabled=!settingsReady;
  $("apply-device-settings").disabled = !settingsReady || !settingsPending() || !$("current-limit-ma").validity.valid;
  $("reset-device-settings").disabled = locked || !device || !settingsEdited;
  $("device-settings-status").textContent = !device ? "请先连接主控。" :
    !device.device_settings_supported ? "当前固件不支持连接页设置，请烧录新版 Mac 固件。" :
    !compatible ? "旧固件仍按总电流保护，请更新固件后使用。" :
    `已生效：${settingsDescription()}。${settingsPending() ? " 有修改尚未应用，请应用或还原。" : device.source === "simulation" ? "模拟设备。" : "已记住，断电保留。"}`;
  $("run-device-settings").textContent = settingsDescription();
  for (const control of document.querySelectorAll("#preset-builtins button, #preset-personal button, #preset-save, #preset-update, #preset-name, #recipe-load")) control.disabled=locked;
  $("preset-undo").disabled=locked || !presetUndo[page];
  $("preset-undo").hidden=!presetUndo[page];
  $("connection").textContent = !device ? "未连接" : device.source === "simulation" ? "SIM · 模拟" :
    device.port + (device.ready ? " · USB 已连接" : " · 主控未就绪");
  $("connection").className = "status "+(device?.source === "simulation" ? "sim" : device ? "usb" : "");
  $("device-detail").textContent = device ? `${device.firmware} · ${device.ready ? "已就绪" : "未就绪："+readableMessage(device.fault)}
    · ${device.routes_off ? "连接检查时路由已关断" : "请检查路由"} · 可设 ${device.min_mv/1000}–${device.max_mv/1000} V · 每路采样 ${(device.sample_rate_hz || 976.5625).toFixed(1)} 次/秒` : "";
  $("stop").disabled = !active();
  $("start").disabled = !device?.ready || !device.routes_off || !compatible || active() || busy || settingsPending();
  const readiness = active() ? "实验进行中" : !device ? "" : !device.ready ? "主控未就绪" :
    !device.routes_off ? "请在设备页检查路由" : !compatible ? "请更新固件以启用每通道保护" : settingsPending() ? "设备设置尚未应用，请前往连接页" : device.source === "simulation" ? "已连接模拟设备" : "主控就绪";
  if ($("run-readiness-text").textContent !== readiness) $("run-readiness-text").textContent = readiness;
  $("run-readiness").firstElementChild.hidden = !!device && device.ready && device.routes_off && !settingsPending();
  $("confirmed-wrap").hidden = device?.source !== "usb";
  $("connect").disabled = !!device || busy;
  $("simulate").disabled = !!device || busy;
  $("refresh").disabled = !device || active() || busy;
  $("disconnect").disabled = !device || busy;
  $("live").hidden = !run.run || (page === "records" || (!active() && page !== run.mode));
  $("view-run").disabled = !run.run;
  $("view-run").hidden = !run.run || page !== run.mode;
  $("progress").textContent = `${run.source==="simulation" ? "SIM · ":""}${statuses[run.status] || "等待开始"} ·
    ${run.step || 0} / ${run.total || 0}${run.name ? " · "+run.name : ""}`;
  $("stage").textContent = stages[run.board_stage] || "—";
  $("vexc").textContent = (run.target_mv != null ? (run.target_mv/1000)+" V" : "—") +
    " / " + (run.voltage_mv != null ? (run.voltage_mv/1000).toFixed(3)+" V" : "—");
  $("routes").textContent = masks(run.upper,true)+" / "+masks(run.lower,false);
  $("observed").textContent = (run.routes_confirmed === true
    ? masks(run.observed_upper,true)+" / "+masks(run.observed_lower,false) : "当前路由未知")+" · "+(run.samples||0)+" 帧"+
    (run.measured_rate_hz ? ` · 实测每路 ${run.measured_rate_hz.toFixed(1)} 次/秒` : "");
  const failed = ["fault","error","stopped"].includes(run.status);
  const detail = run.detail ? readableMessage(run.detail) : "";
  const feedback = failed ? (run.action_label && !detail.startsWith("第") ? run.action_label+"：" : "")+detail : detail;
  $("run-alert").hidden = !failed || !run.run;
  $("run-alert").textContent = feedback;
  $("run-detail").classList.toggle("failure",failed);
  $("run-detail").textContent = run.status === "awaiting_button" ? "请检查主控固件是否为本地免按键版本。" :
    (feedback || (active() ? `${run.action_label || stepStage(run)} · ${stages[run.board_stage] || statuses[run.status]}${run.pulses ? ` · 脉冲 ${run.pulse || 0}/${run.pulses}` : ""}` : "")) +
    (["manual","waiting"].includes(run.status) ? ` · 剩余 ${run.remaining_s ?? 0} s` : "");
  $("manual").hidden = run.status !== "manual";
  if (run.status === "manual" && manualKey !== run.run+":"+run.step) {
    manualKey = run.run+":"+run.step;
    $("manual").reset();
    $("manual").querySelector("button").disabled=false;
  }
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
    if (monitorRef && run.run === monitorRef) {
      monitorRef = null;
      if (page === run.mode) $("live").scrollIntoView({block:"start"});
    }
    if (was !== run.status && page === "records" && !active()) await loadRuns();
  } catch (e) {
    device = null;
    run = {...run, observed_upper:null, observed_lower:null, routes_confirmed:null, board_stage:"unknown"};
    invalidate(); drawState();
    notice("工作台连接丢失，当前路由未知；运行中的板端将按心跳超时停机。",true);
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
  const values = points.flatMap(p => p.slice(4).filter((v,i) => enabledChannels[i] && Number.isFinite(v)));
  let lo=values.length ? Math.min(...values) : 0, hi=values.length ? Math.max(...values) : 1;
  if (hi <= lo) {hi += 1; lo -= 1;}
  const begin = points[0]?.[2] ?? 0, end = points.at(-1)?.[2] ?? 1;
  x.fillStyle="#596b7a"; x.fillText("mA",5,12);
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
      if (!Number.isFinite(p[4+i])) { lastStep = null; continue; }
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
  const b = buttons(channelName(i),() => {enabledChannels[i]=!enabledChannels[i];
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
    if (["fault","error","stopped"].includes(state) && r.detail)
      row.querySelector(".record-description").append(elem("p",{className:"record-reason",textContent:readableMessage(r.detail)}));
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
  $("record-summary").classList.toggle("failure",["fault","error","stopped"].includes(rec.summary?.status));
  $("record-summary").textContent = rec.summary ? rec.feedback || readableMessage(rec.summary.detail) :
    "运行尚未生成结果。";
  if (rec.summary?.sample_rate_hz)
    $("record-summary").textContent += ` · 每路采样 ${rec.summary.sample_rate_hz.toFixed(1)} 次/秒`;
  $("downloads").replaceChildren(...rec.files.map(file => elem("a",{
    href:`/api/file?ref=${q}&name=${encodeURIComponent(file)}`,
    textContent:fileLabels[file] || file, title:file
  })));
  $("readout").hidden = !rec.summary || ref.split("/")[1].includes("_SIM_");
  const analysis = $("analysis"); analysis.replaceChildren();
  if (!rec.summary) return;
  const {scan,training,training_checkpoints,scan_count,scan_expected_repeats} = rec.current?.analysis || {};
  const unit = "mA";
  if (!rec.current) {
    analysis.append(elem("p",{textContent:"该记录缺少电流换算所需的步骤数据，请查看原始采样文件。"}));
    return;
  }
  analysis.append(elem("p",{className:"muted",textContent:
    (ref.split("/")[1].includes("_SIM_") ? "SIM 模拟数据。" : "") +
    (rec.current.kind === "calibrated" ? "以下为已标定电流（mA）。" : "以下为扣除关断零点后的名义电流（mA），尚未独立仪表标定。") +
    " 接近0的小正负数可能是噪声；— 表示缺少有效数据。"}),
    elem("p",{className:"muted",textContent:"电流1～5分别对应板上 T15～T19。旧文件中的 B01～B05 是这五路的逻辑编号。"}));
  const currentSteps = (!scan && !training?.length && !training_checkpoints?.length) ? rec.current.steps.slice(0,16) : [];
  if (currentSteps.length) {
    const number = (value, divisor = 1) => value !== "" && value != null ? compact(Number(value) / divisor) : "—";
    analysis.append(elem("h4",{textContent:`各步骤稳定窗口 · ${unit}`}), table(
      ["步骤","激励端 / 回流端","目标 V","平均激励 V",...colors.map((_,i)=>channelName(i))],
      currentSteps.map(s => [
        s.step, masks(Number(s.upper_mask),true)+" / "+masks(Number(s.lower_mask),false),
        number(s.target_mv,1000), number(s.mean_vexc_mv,1000),
        ...s.currents_ma.map(v=>v == null ? "—" : v.toFixed(3))
      ])
    ));
    if (rec.summary.segments_total > currentSteps.length)
      analysis.append(elem("p",{className:"muted",textContent:"显示前 16 步，完整结果见电流结果（mA）CSV。"}));
  }
  if (scan) {
    analysis.append(elem("h3",{textContent:"14 × 5 响应矩阵 · "+unit}),
      elem("p",{className:"muted",textContent:"每对只统计稳定窗口；同一对先算各次均值再求平均。空格表示未取得可用读数。"}));
    const grid = table(["激励端",...colors.map((_,i)=>channelName(i))],
      scan.map((row,i)=>[electrode(true,i+1),...row.map(v=>v == null ? "—" : v.toFixed(3))]));
    const max = Math.max(1e-12,...scan.flat().filter(x=>x!=null).map(Math.abs));
    grid.classList.add("heatmap");
    grid.querySelectorAll("tbody tr").forEach((tr,i) => Array.from(tr.cells).slice(1).forEach((td,j) => {
      if (scan[i][j] != null) {td.classList.add("heat-"+Math.round(Math.abs(scan[i][j])/max*5));}
      if (scan_count) td.title=`已完成 ${scan_count[i][j]} / ${scan_expected_repeats} 次重复`;
    }));
    analysis.append(grid);
  }
  const channels = colors.map((_,i)=>channelName(i));
  const displayVoltage = mv => compact(mv == null ? null : mv/1000);
  const values = arr => (arr || Array(5).fill(null)).map(v=>v == null ? "—" : v.toFixed(3));
  if (training?.length) {
    const both = training.some(r=>r.expected_before > 0 && r.expected_after > 0 ||
      r.expected_before === undefined && r.expected_after === undefined);
    if (both) {
      analysis.append(elem("h3",{textContent:"前后电流对比 · "+unit}),
        elem("p",{className:"muted",textContent:"前测、后测是稳定窗口平均电流。变化量 = 后测 − 前测；正数表示电流增加，负数表示减少，不是通道的绝对电流。"}),
        table(["图案","读出阶段","读出次数","平均激励 V",...channels],
          training.flatMap(r=>[
            [r.pattern,"前测",`${r.n_before} / ${r.expected_before}`,displayVoltage(r.before_vexc_mv),...values(r.before)],
            [r.pattern,"后测",`${r.n_after} / ${r.expected_after}`,displayVoltage(r.after_vexc_mv),...values(r.after)],
            [r.pattern,"变化量（后−前）",r.comparison_complete ? "完整" : "读出不完整","—",...values(r.delta)]
          ])));
    } else {
      const stage = training.some(r=>r.expected_after > 0) ? "after" : "before";
      analysis.append(elem("h3",{textContent:stageNames[stage]+" · "+unit}),
        table(["图案","读出次数","平均 VEXC / V",...channels],training.map(r=>[
          r.pattern,`${r["n_"+stage]} / ${r["expected_"+stage]}`,displayVoltage(r[stage+"_vexc_mv"]),...values(r[stage])])));
    }
    analysis.append(elem("p",{className:"muted",textContent:"逐步电流见电流结果（mA）CSV；原始 ADC 数据仍保留在采样明细中。"}));
    analysis.querySelectorAll("tbody tr").forEach(row => {
      if (row.cells[1]?.textContent === "变化量（后−前）") row.classList.add("current-delta");
    });
  }
  if (training_checkpoints?.length) {
    const details = elem("details",{className:"disclosure training-schedule",open:!training?.length},[
      elem("summary",{textContent:"指定训练轮后的读出 · "+unit}),
      table(["训练轮","图案","读出次数","平均 VEXC / V",...channels],training_checkpoints.slice(0,80).map(r=>[
        r.cycle,r.pattern,`${r.n} / ${r.expected}`,displayVoltage(r.vexc_mv),...values(r.mean)]))]);
    if (training_checkpoints.length > 80) details.append(elem("p",{className:"muted",textContent:"显示前 80 项，完整明细见步骤统计 CSV。"}));
    analysis.append(details);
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
    try { await fn(); } catch (e) { notice($(id).textContent.trim()+"："+readableMessage(e.message),true); }
  });
}
function deviceAction(url, body) {
  return async () => {
    if (busy) return;
    busy = true; drawState();
    try {
      const result = await api(url,body());
      if (["/api/connect","/api/refresh","/api/device-settings"].includes(url)) device=result;
      if (url === "/api/disconnect") device=null;
      syncDeviceSettings(true); invalidate();
      notice(url==="/api/disconnect"?"已请求断开。":url==="/api/device-settings" ? "主控已确认："+settingsDescription() : "设备状态已更新。");
    } finally { busy=false; drawState(); }
  };
}
action("ports",loadPorts);
action("connect",deviceAction("/api/connect",()=>({source:"usb",port:$("port").value})));
action("simulate",deviceAction("/api/connect",()=>({source:"simulation"})));
action("refresh",deviceAction("/api/refresh",()=>({})));
action("disconnect",deviceAction("/api/disconnect",()=>({})));
action("apply-device-settings",deviceAction("/api/device-settings",()=>({
  sample_interval_us:+$("sample-rate").value,current_limit_ma:$("current-limit-ma").valueAsNumber})));
action("reset-device-settings",() => {syncDeviceSettings(true);invalidate();drawState();});
for (const id of ["sample-rate","current-limit-ma"]) {
  for (const event of ["input","change"]) $(id).addEventListener(event,() => {
    settingsEdited=true;invalidate();drawState();
  });
}
action("validate",async () => {
  const configuration = config(), revision = configRevision, request = ++validationRequest;
  const p = await validatePlan(configuration);
  if (revision !== configRevision || request !== validationRequest ||
      configurationKey(configuration) !== configurationKey(config())) return;
  preview(p,true);notice("计划通过校验。");
  $("preview").scrollIntoView({block:"nearest"});
});
action("start",async () => {
  if (busy) return;
  busy = true; drawState();
  try {
    const configuration = config();
    if (settingsPending()) throw Error("请先在设备连接页应用或还原设备设置。");
    const key = configurationKey(configuration), revision = configRevision;
    const confirmed = $("confirmed").checked && confirmedConfiguration === key;
    if (device?.source === "usb" && !confirmed) throw Error("请重新检查并确认当前参数、负载及接线。");
    await validatePlan(configuration);
    if (revision !== configRevision || key !== configurationKey(config()) ||
        (device?.source === "usb" && (!$("confirmed").checked || confirmedConfiguration !== key)))
      throw Error("参数或实板确认已更改，请重新校验并确认。");
    const result = await api("/api/start",{configuration,owner,confirmed});
    monitorRef = result.ref;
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
    await api("/api/continue",{owner,confirmed:$("manual-confirm").checked,ohm:$("manual-ohm").valueAsNumber,wiring:$("manual-wiring").value,note:$("manual-note").value});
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
for (const event of ["input", "change"]) $("edit").addEventListener(event, e => {
  if (e.target !== $("confirmed")) invalidate();
});
$("confirmed").addEventListener("change", () => {
  confirmedConfiguration = null;
  if ($("confirmed").checked) {
    try { confirmedConfiguration = configurationKey(config()); }
    catch (e) { $("confirmed").checked = false; notice(e.message,true); }
  }
});
window.addEventListener("hashchange",go);
window.addEventListener("resize",drawPlot);
restoreFields();
go();
poll();
