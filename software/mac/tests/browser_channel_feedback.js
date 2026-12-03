async (page) => {
  const base = new URL(page.url()).origin;
  const check = (ok, message) => { if (!ok) throw Error(message); };
  const checks = [];
  let device = {firmware:"EPX1",source:"usb",port:"TEST-NO-HARDWARE",ready:true,routes_off:true,fault:"none",
    min_mv:2000,max_mv:9000,step_mv:1,sample_interval_us:512,sample_rate_hz:1953.125,
    device_settings_supported:true,current_limit_scope:"channel",settings_persistent:true,current_limit_ma:500,
    min_current_limit_ma:1,max_current_limit_ma:1000};
  let run = {status:"idle",run:null};
  await page.route("**/api/state?**", route => route.fulfill({json:{device,run,generation:0,points:[]}}));
  await page.route("**/api/device-settings", async route => {
    const body = route.request().postDataJSON();
    device = {...device,...body,sample_rate_hz:1e6/body.sample_interval_us};
    await route.fulfill({json:device});
  });
  try {
    await page.goto(base+"/#device");
    await page.waitForFunction(() => document.getElementById("current-limit-ma").value === "500");
    check((await page.locator("#device-settings").innerText()).includes("每通道保护"),"missing channel label");
    check(!(await page.locator("#device-settings").innerText()).includes("五路绝对电流之和"),"old total current copy remains");
    await page.locator("#sample-rate").selectOption("2048");
    await page.locator("#current-limit-ma").fill("650");
    await page.locator("#apply-device-settings").click();
    await page.waitForFunction(() => document.getElementById("device-settings-status").textContent.includes("650 mA"));
    check((await page.locator("#device-settings-status").innerText()).includes("断电保留"),"missing persistence feedback");
    await page.reload();
    await page.waitForFunction(() => document.getElementById("current-limit-ma").value === "650");
    check(await page.locator("#sample-rate").inputValue() === "2048","reload reset sampling speed");
    checks.push("per-channel setting and last applied values survive page reload");
    for (const [mode,stage] of [["01","激励"],["02","变压"],["03","扫描"],["04","前测"],["04","训练"],["04","轮后读出"],["04","后测"],["04","静置"]]) {
      run = {status:"fault",run:"browser-fault",mode,step:7,total:20,action_label:`第7步·${stage} P0`,
        detail:`第7步·${stage} P0：T15过流（650.0>500mA），请减小电压或负载。已确认关断。`};
      await page.goto(base+"/#"+mode);
      await page.waitForFunction(stage => document.getElementById("run-alert").textContent.includes(stage),stage);
      check(await page.locator("#run-alert").isVisible(),"alert hidden: "+stage);
      check((await page.locator("#run-alert").innerText()).length < 100,"alert too verbose");
      check(await page.locator("#run-alert").getAttribute("role") === "alert","alert has no accessible role");
      checks.push(`${mode} ${stage}: short, visible, step-specific Chinese alert`);
    }
    // Every raw protocol fault must be readable even with older host records.
    for (const code of ["overcurrent","voltage","route","crc","sequence","timestamp","saturation","transport","sample_overflow","event_overflow","drdy_timeout","host_timeout","resync","not_ready","not_integrated","config","busy","aborted","settings_storage"]) {
      run = {...run,detail:code};
      await page.waitForFunction(code => {
        const text=document.getElementById("run-alert").textContent;
        return text === "第7步·静置 P0："+faultLabels[code];
      },code);
    }
    checks.push("all 19 protocol errors render in Chinese");
    run = {...run,mode:"04",detail:"第7步·前测 P0：T15过流（650.0>500mA），请减小电压或负载。已确认关断。"};
    await page.goto(base+"/#device");
    await page.waitForFunction(() => document.getElementById("run-alert").textContent.includes("T15过流"));
    check(await page.locator("#run-alert").isVisible(),"navigation lost fault alert");
    checks.push("failure remains visible on another page");
    await page.setViewportSize({width:390,height:844});
    await page.waitForFunction(() => document.getElementById("run-alert").getBoundingClientRect().top >= document.querySelector(".top").getBoundingClientRect().bottom);
    await page.screenshot({path:"output/playwright/t034-channel-alert-mobile.png"});
    check(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),"mobile layout overflows");
    await page.setViewportSize({width:1280,height:900});
    await page.screenshot({path:"output/playwright/t034-channel-alert-desktop.png"});
    device={...device,current_limit_scope:"total",settings_persistent:false};
    await page.waitForFunction(() => document.getElementById("device-settings-status").textContent.includes("旧固件"));
    await page.goto(base+"/#01");
    check(await page.locator("#start").isDisabled(),"old total-current firmware can start");
    checks.push("old total-current firmware is visibly blocked");
    run={status:"starting",run:"next-run",mode:"01"};
    await page.waitForFunction(() => document.getElementById("run-alert").hidden);
    checks.push("next run clears previous fault");
    return {passed:checks.length,checks,hardware_commands:0};
  } finally {
    await page.unrouteAll({behavior:"wait"});
    await page.goto(base+"/#device");
  }
}
