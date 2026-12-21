// Real browser, actual local API. No install or network calls are performed by the test itself.
// Set PHIEMERGENCE_ORIGIN and the path or name of an existing Playwright package.
import assert from 'node:assert/strict';
const origin=process.env.PHIEMERGENCE_ORIGIN;
if(!origin||!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(origin))throw Error('Set loopback PHIEMERGENCE_ORIGIN');
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE??'playwright');
const browser=await chromium.launch({headless:true,args:['--no-sandbox'],
 ...(process.env.CHROMIUM_EXECUTABLE?{executablePath:process.env.CHROMIUM_EXECUTABLE}:{})});
try{
 const page=await browser.newPage({viewport:{width:Number(process.env.PHIEMERGENCE_WIDTH||390),height:844},acceptDownloads:true});
 page.setDefaultTimeout(10000);
 const pageErrors=[], traffic=[];
 page.on('pageerror',error=>pageErrors.push(String(error)));
 page.on('request',request=>traffic.push(request));
 await page.goto(origin);
 await page.getByRole('heading',{name:/Infinite Becoming/}).waitFor();
 assert.equal(await page.getByRole('tab').count(),9);
 await page.getByRole('button',{name:'3 pillars'}).click();assert.equal(await page.getByRole('tab').count(),3);assert.match(await page.getByRole('tab').first().innerText(),/Continuum/);
 await page.getByRole('button',{name:'6 pillars'}).click();assert.equal(await page.getByRole('tab').count(),6);
 await page.getByRole('button',{name:'9 pillars'}).click();
 const first=page.getByRole('tab').first();
 await first.focus();await page.keyboard.press('ArrowRight');
 assert.match(await page.getByRole('tab',{selected:true}).innerText(),/Emergence/);
 await page.keyboard.press('End');assert.match(await page.getByRole('tab',{selected:true}).innerText(),/Wonder/);
 for(const item of await page.getByRole('tab').all()){
  await item.click();
  const response=page.waitForResponse(res=>res.url()===origin+'/api/experience'&&res.request().method()==='POST');
  await page.getByRole('button',{name:'Run station demonstration'}).click();
  assert.equal((await response).ok(),true);
  await page.getByTestId('station-evidence').waitFor();
 }
 await page.getByRole('tab').first().click();
 await page.getByText('Preview collaboration proposal',{exact:true}).click();
 await page.getByLabel('Simulated consent decision').selectOption('reject');
 const preview=page.waitForResponse(res=>res.url()===origin+'/api/experience'&&res.request().postDataJSON().op==='preview');
 await page.getByRole('button',{name:'Compute preview'}).click();
 const result=await preview;
 assert.equal(result.ok(),true);assert.deepEqual(result.request().postDataJSON().params,{choice:'reject'});
 await page.getByText('Computed local evidence received.').waitFor();
 const bytes=await result.body(),pending=page.waitForEvent('download');
 await page.getByRole('button',{name:'Export exact evidence JSON'}).click();
 const download=await pending, chunks=[];
 for await (const chunk of await download.createReadStream())chunks.push(chunk);
 assert.deepEqual(Buffer.concat(chunks),bytes);
 const before=traffic.filter(req=>req.method()==='POST').length;
 await page.getByLabel('Import result JSON').setInputFiles({name:'observatory.json',buffer:bytes,mimeType:'application/json'});
 await page.getByText('Receipt loaded locally. Replay has not run.').waitFor();
 assert.equal(traffic.filter(req=>req.method()==='POST').length,before);
 await page.getByRole('button',{name:'Verify imported receipt'}).click();
 await page.getByLabel('Replay result').waitFor();
 await page.getByRole('button',{name:'Nine-stage emergence cycle'}).click();
 await page.getByRole('button',{name:'Run reference cycle'}).click();
 await page.getByTestId('station-evidence').waitFor();
 assert.deepEqual(pageErrors,[]);
 assert.equal(await page.locator('body').evaluate(el=>el.scrollWidth<=window.innerWidth),true);
 assert.ok(traffic.every(req=>new URL(req.url()).origin===origin));
 if(process.env.PHIEMERGENCE_SCREENSHOT) await page.screenshot({path:process.env.PHIEMERGENCE_SCREENSHOT,fullPage:false});
 console.log('PASS: Chromium actual loopback server; responsive nine stations, 3–6–9 keyboard controls, preview/refusal-safe evidence, byte-exact export, explicit replay and cycle. No off-origin requests.');
}finally{await browser.close()}
