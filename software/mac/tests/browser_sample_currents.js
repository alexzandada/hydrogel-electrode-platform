async (page) => {
  const base=new URL(page.url()).origin;
  const check=(ok,message)=>{if(!ok)throw Error(message);};
  await page.goto(base+"/#records");
  await page.locator(".record-entry").first().getByRole("button",{name:"查看结果",exact:true}).click();
  const link=page.locator("#downloads").getByRole("link",{name:"采样明细（含 mA）CSV",exact:true});
  await link.waitFor({state:"visible"});
  const url=await link.getAttribute("href");
  const response=await page.request.get(base+url);
  check(response.ok(),"mA download failed");
  const header=(await response.text()).split(/\r?\n/,1)[0];
  for(const name of ["B01_mA","B02_mA","B03_mA","B04_mA","B05_mA","current_kind","zero_samples","valid_current"])
    check(header.includes(name),"missing column "+name);
  const original=page.locator("#downloads").getByRole("link",{name:"采样文件（原样）CSV",exact:true});
  check(await original.isVisible(),"no original-file download");
  const pending=page.waitForEvent("download");
  await link.click();
  const download=await pending;
  check(await download.failure()===null,"browser rejected download");
  await download.saveAs("output/playwright/t034-samples-ma.csv");
  check(await page.getByText("采样明细含五路 mA 电流；每步自动校零。",{exact:false}).isVisible(),"no current-method explanation");
  return {passed:4,checks:["record page labels enriched mA detail","all five current columns and quality flags present","original file remains downloadable","browser CSV download succeeds"],hardware_commands:0};
}
