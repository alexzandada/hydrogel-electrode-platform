async (page) => {
  const base=new URL(page.url()).origin;
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Open the local workbench first");
  const check=(ok,message)=>{if(!ok) throw Error(message);};
  const applied=[];
  const original=(await (await page.request.get(base+"/api/state")).json()).device;
  if (!original?.ready || original.current_limit_scope !== "channel") throw Error("Connect the new firmware or a simulator first");
  try {
  await page.goto(base+"/#device");
  check(await page.locator("#device #sample-rate").count()===1,"rate is not on connection page");
  check(await page.locator("#edit #sample-rate").count()===0,"experiment editor still owns rate");
  for (const invalid of ["0","1001","1.5"]) {
    await page.locator("#current-limit-ma").fill(invalid);
    check(await page.locator("#apply-device-settings").isDisabled(),"invalid current can be applied: "+invalid);
  }
  for (const [interval,limit] of [[512,1],[1024,1000],[2048,500],[original.sample_interval_us,original.current_limit_ma]]) {
    await page.locator("#sample-rate").selectOption(String(interval));
    await page.locator("#current-limit-ma").fill(String(limit));
    await page.locator("#apply-device-settings").click();
    await page.waitForFunction(({interval,limit})=>{
      const text=document.getElementById("device-settings-status").textContent;
      return text.includes((1e6/interval).toFixed(1)) && text.includes(limit+" mA") && !text.includes("尚未应用");
    },{interval,limit});
    const state=await (await page.request.get(base+"/api/state")).json();
    check(state.device.sample_interval_us===interval && state.device.current_limit_ma===limit,"board settings mismatch");
    check(state.device.raw_limit===Math.ceil(limit*131072/375),"board raw protection threshold mismatch");
    check(state.device.routes_off && state.device.ready,"setting unexpectedly energized or faulted the board");
    applied.push({sample_interval_us:interval,current_limit_ma:limit,raw_limit:state.device.raw_limit});
  }
  const bad=await page.request.post(base+"/api/device-settings",{data:{sample_interval_us:512,current_limit_ma:1001},
    headers:{Origin:base,"X-PNN-Console":"1"}});
  check(bad.status()===400,"server accepted out-of-range current");
  const final=await (await page.request.get(base+"/api/state")).json();
  check(final.device.current_limit_ma===original.current_limit_ma && final.device.sample_interval_us===original.sample_interval_us,"invalid request changed settings");
  return {applied,invalid_current_values_rejected:[0,1001,1.5],settings_page:"device",hardware_excitation_runs:0};
  } finally {
    const restored=await page.request.post(base+"/api/device-settings",{data:{sample_interval_us:original.sample_interval_us,current_limit_ma:original.current_limit_ma},
      headers:{Origin:base,"X-PNN-Console":"1"}});
    check(restored.ok(),"failed to restore original settings");
  }
}
