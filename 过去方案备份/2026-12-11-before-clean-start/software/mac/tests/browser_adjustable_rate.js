async (page) => {
  const base = new URL(page.url()).origin;
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Open the local workbench first");
  const check = (ok, message) => {if (!ok) throw Error(message);};
  const results = [];
  await page.goto(base+"/#01");
  await page.locator("#sample").fill("RATE-WEB-RESISTOR");
  await page.locator("#batch").fill("1");
  if (await page.locator("#editor-panel").getAttribute("open") === null)
    await page.locator("#editor-panel > summary").click();
  const section = page.locator("#page-01");
  await section.getByLabel("激励端 T01～T14").selectOption("1");
  await section.getByLabel("回流端 T15～T19").selectOption("1");
  await section.getByLabel("目标 VEXC（V）").fill("2");
  await section.getByLabel("导通方式").selectOption("continuous");
  await section.getByLabel("持续时间 ms").fill("1000");
  await section.getByLabel("段后休息 ms").fill("100");
  for (const interval of [2048,1024,512,2048,512]) {
    await page.goto(base+"/#device");
    await page.locator("#sample-rate").selectOption(String(interval));
    await page.locator("#current-limit-ma").fill("200");
    await page.locator("#apply-device-settings").click();
    await page.waitForFunction(interval => document.getElementById("device-settings-status").textContent.includes((1e6/interval).toFixed(1)) &&
      !document.getElementById("device-settings-status").textContent.includes("尚未应用"),interval);
    await page.goto(base+"/#01");
    await page.locator("#validate").click();
    await page.waitForFunction(() => !document.querySelector("#preview").hidden);
    check((await page.locator("#preview-summary").innerText()).includes((1e6/interval).toFixed(1)),"preview rate mismatch");
    await page.locator("#confirmed").check();
    await page.locator("#start").click();
    await page.waitForFunction(() => !document.getElementById("stop").disabled);
    check(await page.locator("#sample-rate").isDisabled(),"rate selector was not locked");
    await page.waitForFunction(() => document.getElementById("progress").textContent.includes("已完成"),{timeout:15000});
    const state = await (await page.request.get(base+"/api/state")).json();
    check(state.device.sample_interval_us===interval,"board rate did not change");
    const record = await (await page.request.get(base+"/api/run?ref="+encodeURIComponent(state.run.run))).json();
    const meta = await (await page.request.get(base+"/api/file?ref="+encodeURIComponent(state.run.run)+"&name=experiment.json")).json();
    check(record.summary.status==="completed","hardware run did not complete");
    check(!Object.values(record.summary.integrity).some(Boolean),"sampling integrity error");
    check(record.summary.sample_interval_us===interval,"summary rate mismatch");
    check(meta.configuration.sample_interval_us===interval && meta.device.sample_interval_us===interval &&
      meta.compiled_plan.sample_interval_us===interval,"saved configuration rate mismatch");
    check(meta.configuration.current_limit_ma===200 && meta.device.current_limit_ma===200 && record.summary.current_limit_ma===200,
      "current protection was not recorded");
    results.push({ref:state.run.run,interval_us:interval,measured_rate_hz:state.run.measured_rate_hz,samples:record.summary.samples});
  }
  await page.setViewportSize({width:1440,height:1100});
  await page.goto(base+"/#04");
  if (await page.locator("#editor-panel").getAttribute("open") === null)
    await page.locator("#editor-panel > summary").click();
  const grid = page.locator("#page-04 .electrode-grid").first();
  const expected = Array.from({length:14},(_,i)=>"T"+String(i+1).padStart(2,"0"));
  async function layout() {
    return await grid.locator("label").evaluateAll(nodes=>nodes.map(n=>({text:n.textContent.trim(),y:Math.round(n.getBoundingClientRect().y)})));
  }
  const desktop = await layout();
  check(JSON.stringify(desktop.map(r=>r.text))===JSON.stringify(expected),"physical terminal order is incorrect");
  check(new Set(desktop.slice(0,7).map(r=>r.y)).size===1 && new Set(desktop.slice(7).map(r=>r.y)).size===1 &&
    desktop[0].y!==desktop[7].y,"desktop electrode selector is not two rows of seven");
  await grid.getByLabel("T14",{exact:true}).check();
  await page.locator("#validate").click();
  await page.waitForFunction(() => !document.getElementById("preview").hidden);
  check((await page.locator("#preview-content").innerText()).includes("T14"),"T14 selection is not retained in the plan");
  await grid.locator("..").screenshot({path:"output/playwright/two-row-electrodes.png"});
  await page.setViewportSize({width:390,height:900});
  const mobile = await layout();
  check(new Set(mobile.map(r=>r.y)).size===2,"narrow screen wrapped the physical order into more than two rows");
  await page.setViewportSize({width:1440,height:1100});
  await page.goto(base+"/#device");
  await page.locator("#device-settings").screenshot({path:"output/playwright/adjustable-rate-control.png"});
  return {hardware_runs:results,layout:"T01–T07 / T08–T14",desktop_rows:2,narrow_rows:2};
}
