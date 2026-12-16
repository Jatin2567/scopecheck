// Optional end-to-end test. Run from the repository root with Playwright installed.
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url"),path=require("node:path"),fs=require("node:fs"),assert=require("node:assert/strict");
const url=file=>pathToFileURL(path.resolve(file)).href;
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
 const p=await browser.newPage({acceptDownloads:true});
 p.setDefaultTimeout(6000);
 const err=[];
 p.on("pageerror",e=>err.push(e.message));
 p.on("request",r=>{if(/^https?:/.test(r.url()))err.push(r.url())});
 await p.goto(url("docs/index.html"));
 const cases=['nonprofit','club','research','legal','business','press'];
 const counts={switches:0, handovers:0, scenarios:0,reviews:0};
 const layout=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Horizontal overflow '+p.url());
 const txt=id=>p.locator('#'+id).innerText();
 const act=async id=>p.locator('#'+id).click();
 const readfile=async id=>{
  const [down]=await Promise.all([p.waitForEvent('download'),act(id)]);
  return JSON.parse(fs.readFileSync(await down.path(),'utf8'));
 };
 for(const width of [1280,375,320,768]){
   await p.setViewportSize({width,height:855});
   await act('explore');await act('org-club');await act('resetLab');await layout();
   for (let k=0;k<8;k++){
    let key=k.toString(2).padStart(3,'0');
    for (const [i,channel] of ['direct','group','shared'].entries()){
      if(await p.locator('#grant-'+channel).isChecked()!==(key[i]==='1'))await p.locator('.knob').nth(i).click();
    }
    const status=k===1?'match':k===0?'inconclusive':'conflict';
    assert((await txt('labStatus')).toLowerCase().startsWith(status));
    assert.equal(await p.locator('#labRows tr').count(),3);
    await layout();counts.switches++;
    if(width===1280){const f=await readfile('labSave');assert.equal(f.configuration,key);assert.equal(f.status.toLowerCase(),status)}
   }
   await act('tryFix');assert((await txt('labStatus')).toLowerCase().startsWith('match'));
   await act('tryFix');await p.locator('#handover').waitFor({state:'visible'});assert((await txt('state')).toLowerCase().includes('match'));
   for(const org of cases){
     await act('compare');await act('org-'+org);
     for (const [i,flag] of ['baseline','conflict','match'].entries()){
       await act('step'+i);assert((await txt('state')).toLowerCase().includes(flag));await layout();counts.handovers++;
     }
     await act('example');
     for(const [k,x] of Object.entries({direct:'match',group:'conflict',repair:'match',private:'conflict',outage:'inconclusive',pending:'inconclusive',old:'inconclusive',hidden:'unsupported'})){
       await p.selectOption('#scenario',k); assert((await txt('flag')).toLowerCase().startsWith(x)); await layout();counts.scenarios++;
     }
   }
   await act('your');for(const id of ['seen','same','confirmed'])await p.check('#'+id);
   for(const [i,v] of ['original','denied','original','denied','denied','fresh'].entries())await p.selectOption('#'+(i<3?'before':'after')+(i%3),v);
   assert((await txt('flag')).toLowerCase().startsWith('match'));await layout();await act('reset');await act('compare');
   const e=await readfile('receipt');assert.equal(Object.keys(e.cases).length,3);assert(!('lab'in e));assert(e.comparison);
   for(const org of ['business','research','club']){
     await p.goto(url("docs/index.html")+'#review/'+org);
     await p.locator('#challenge').waitFor({state:'visible'});
     assert(!await p.locator('#lab').isVisible());
     assert(!await p.locator('#orgs').isVisible());
     for(let n=0;n<3;n++){
       await layout();assert(!await p.locator('#responseNote').isVisible());
       const state=await p.locator('#questionRows tr:first-child td:last-child').innerText();
       await act('choose-'+({'Denied':'continue','New copy':'pause','Earlier copy':'evidence'}[state]));
       assert((await txt('learn')).includes('matches'));await layout();await act('advance');
     }
     await layout();await p.selectOption('#q-manages','sometimes');await act('finish');await layout();
     const privateReview=await readfile('downloadReview');
     assert.equal(privateReview.aggregate_consent,false);
     assert.equal(privateReview.setting,org);
     assert.deepEqual(privateReview.answers,{group:'pause',repair:'continue',old:'evidence'});
     await act('backToFeedback');await p.check('#consent');await act('finish');
     const consented=await readfile('downloadReview');assert.equal(consented.aggregate_consent,true);
     assert(!JSON.stringify(consented).includes('marker'));await act('wipe');
     assert.equal(await p.locator('#q-manages').inputValue(),'skip');assert(!await p.locator('#consent').isChecked());
     await act('take');await p.locator('#lab').waitFor({state:'visible'});counts.reviews++;
   }
 }
 assert.deepEqual(err,[]);console.log(counts,'Exports, manual scoring, consent/reset, no HTTP requests or JS errors passed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
