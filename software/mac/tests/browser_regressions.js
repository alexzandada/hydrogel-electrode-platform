async (page) => {
  const base = new URL(page.url()).origin;
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Open the local workbench first");
  const check = (condition, message) => { if (!condition) throw Error(message); };
  const checks = [];
  let dropState = false;
  let fakeRun = {status:"idle", run:null};
  const fakeDevice = {firmware:"EPX1",source:"usb",port:"BROWSER-REGRESSION-NO-HARDWARE",
    ready:true,routes_off:true,fault:"none",min_mv:2000,max_mv:9000,step_mv:1,raw_limit:69906,
    sample_interval_us:1024,sample_rate_hz:976.5625,device_settings_supported:true,
    current_limit_ma:200,min_current_limit_ma:1,max_current_limit_ma:1000,
    current_limit_scope:"channel",settings_persistent:true};
  let starts = 0, holdNext = false, received, release;
  await page.route("**/api/state?**", route => dropState ? route.abort() : route.fulfill({
    json:{device:fakeDevice,run:fakeRun,generation:0,points:[]}}));
  await page.route("**/api/start", route => {
    starts++;
    return route.fulfill({json:{ok:true,ref:"browser-regression-only"}});
  });
  await page.route("**/api/validate", async route => {
    const response = await route.fetch();
    if (holdNext) {
      holdNext = false;
      received();
      await new Promise(resolve => { release = resolve; });
    }
    await route.fulfill({response});
  });
  try {
    await page.goto(base+"/#01");
    await page.locator("#sample").fill("BROWSER-REGRESSION");
    await page.locator("#editor-panel > summary").click();
    const voltage = page.locator("#page-01").getByLabel("目标 VEXC（V）");
    await voltage.fill("3");
    const pending = new Promise(resolve => { received = resolve; });
    holdNext = true;
    await page.locator("#validate").click();
    await pending;
    await voltage.fill("9");
    check(await page.locator("#preview").isHidden(), "parameter edit did not invalidate preview");
    await page.locator("#validate").click();
    await page.waitForFunction(() => !document.getElementById("preview").hidden);
    const latest = await page.locator("#preview-content").innerText();
    check(latest.includes("9"), "new preview did not contain 9 V");
    release();
    await page.waitForTimeout(100);
    check(await page.locator("#preview-content").innerText() === latest, "old 3 V response overwrote 9 V preview");
    checks.push("out-of-order validation responses retain the current 9 V plan");

    const edits = [
      ["voltage", () => voltage.fill("3")],
      ["electrode", () => page.locator("#page-01").getByLabel("回流端 T15～T19").selectOption("2")],
      ["waveform", () => page.locator("#page-01").getByLabel("导通方式").selectOption("pulse")],
      ["sample", () => page.locator("#sample").fill("BROWSER-EDITED")],
      ["sampling-rate", async () => {
        await page.goto(base+"/#device");
        await page.locator("#sample-rate").selectOption("2048");
        await page.goto(base+"/#01");
      }],
      ["current-limit", async () => {
        await page.goto(base+"/#device");
        await page.locator("#current-limit-ma").fill("500");
        await page.goto(base+"/#01");
      }],
    ];
    for (const [name, edit] of edits) {
      await page.locator("#confirmed").check();
      await edit();
      check(!await page.locator("#confirmed").isChecked(), name + " retained stale USB confirmation");
      check(await page.locator("#preview").isHidden(), name + " retained stale preview");
      checks.push(name + " edit clears confirmation and preview");
    }
    check(await page.locator("#start").isDisabled(),"unapplied settings allowed START");
    checks.push("unapplied device settings block START");
    await page.goto(base+"/#device");
    await page.locator("#reset-device-settings").click();
    await page.goto(base+"/#01");
    await page.locator("#confirmed").evaluate(el => { el.checked = true; });
    await page.locator("#start").click();
    await page.waitForFunction(() => document.getElementById("notice").textContent.includes("重新检查"));
    check(starts === 0, "stale check allowed a START request");
    checks.push("START rejects a checked box not bound to the current configuration");
    await page.locator("#confirmed").uncheck();
    await page.locator("#confirmed").check();
    await page.locator("#start").click();
    await page.waitForTimeout(150);
    check(starts === 1, "fresh confirmation did not permit START");
    checks.push("fresh confirmation permits one intercepted START; no hardware commanded");

    fakeRun = {status:"running",run:"browser-regression-only",mode:"01",step:1,total:1,
      observed_upper:1,observed_lower:1,routes_confirmed:true,board_stage:"pulse",samples:20};
    await page.waitForFunction(() => document.getElementById("observed").textContent.includes("T01"));
    check(await page.locator("#sample-rate").isDisabled(), "sampling rate can change during a run");
    check(await page.locator("#current-limit-ma").isDisabled(), "current protection can change during a run");
    checks.push("sampling-rate control is locked while a run is active");
    dropState = true;
    await page.waitForFunction(() => document.getElementById("observed").textContent.includes("当前路由未知"));
    check(await page.locator("#connection").innerText() === "未连接", "lost polling retained device readiness");
    checks.push("lost status polling clears device readiness and marks observed routes unknown");
    return {passed:checks.length,checks,hardware_commands:0};
  } finally {
    dropState = false;
    await page.unrouteAll({behavior:"wait"});
    await page.goto(base+"/#01");
  }
}
