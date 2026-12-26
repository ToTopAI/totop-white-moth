/* Offline regression checks for the local screening page. No external URLs or browser profiles. */
const path=require("path"), fs=require("fs"), fsp=fs.promises;
const {pathToFileURL}=require("url");
const {chromium}=require(process.env.PLAYWRIGHT_PATH||'playwright-core');
const root=path.resolve(__dirname,'..'), proof=process.argv.includes("--proof");
const selected=process.argv.find(v=>/^[ABC]+$/.test(v))||'ABC';
const target=path.join(root,proof?'试片放映.html':'白蛾_新旧对照.html');
const out=path.join(root,'工作','test','play');
const address=pathToFileURL(target).href+(proof?'?proof':'');
const report={proof,files:[],events:[],errors:[]};
const assert=(v,msg)=>{if(!v)throw new Error(msg)};
const view=async(page,t)=>{const h=await page.evaluate(()=>({
 src:document.querySelector('#new').currentSrc,status:document.querySelector('.warn').textContent,
 error:!document.querySelector('.warn').hidden,
 metrics:['old','new'].map(id=>{const v=document.getElementById(id);return {frame:Math.floor(v.currentTime*24+.0001),w:v.videoWidth,h:v.videoHeight,duration:v.duration,muted:v.muted,playing:!v.paused,rate:v.playbackRate,time:v.currentTime}}),
 phase:document.querySelector('#toggle').textContent,mode:document.querySelector('.viewer').dataset.mode,
 width:document.documentElement.scrollWidth,client:innerWidth
}));assert(!h.error,'Page reported '+h.status);assert(h.width<=h.client+2,'Overflow in '+t);return h};
const waitVideo=page=>page.waitForFunction(()=>['old','new'].every(id=>{const v=document.getElementById(id);return v.readyState>=2&&!v.seeking&&v.videoWidth>0}),{},{timeout:18000});
const waitPause=page=>page.waitForFunction(()=>['old','new'].every(id=>{const v=document.getElementById(id);return v.paused&&!v.seeking}));
async function check(browser){
 const ctx=await browser.newContext({viewport:{width:1440,height:940},locale:'zh-CN'});
 const page=await ctx.newPage();
 page.on('pageerror',e=>report.errors.push(String(e)));
 page.on('request',r=>{if(!r.url().startsWith('file:'))report.errors.push('Not local')});
 await page.goto(address+'#'+selected[0],{waitUntil:'load'});
 const run=async c=>{
  await page.click('[data-film='+c+']');
  await waitVideo(page);
  const name={A:'六月雪',B:'对视',C:'离塔'}[c];
  const duration=c==='B'?18:24;
  let m=await view(page,c);
  assert(m.metrics.every(u=>u.duration===duration&&u.h/u.w===16/9),'duration '+c);
  assert(m.metrics[0].muted&&!m.metrics[1].muted,'mix '+c);
  assert(decodeURIComponent(m.src).includes((proof?'预演':name+'_1080p')+'.mp4'),'source '+c);
  assert(m.metrics[1].w===(proof?324:1080)&&m.metrics[0].w===1080,'video size '+c);
  await page.locator('.key button').nth(3).click(); await waitVideo(page);
  m=await view(page,c+' chapter');
  const start=m.metrics[1].frame;
  assert(m.metrics[0].frame===start&&start>8*24,'chapter '+c);
  await page.locator('#next').click();await waitVideo(page);
  m=await view(page,c+' frame');assert(m.metrics.every(a=>a.frame===start+1),'single step forward '+c);
  await page.locator('#prev').click();await waitVideo(page);m=await view(page,'reversed');
  assert(m.metrics.every(a=>a.frame===start),'step backward '+c);
  await page.screenshot({path:path.join(out,(proof?'preview':'new')+c+'.jpg'),quality:85});
  await page.click('#toggle');
  await page.waitForFunction(n=>document.querySelector('#new').currentTime>n,(start+13)/24);
  let running=await view(page,'playing');
  const drift=Math.abs(running.metrics[0].time-running.metrics[1].time);
  assert(running.metrics.every(a=>a.playing)&&drift<.145,'sync drift '+c+' '+drift);
  await page.click('#rate');await page.waitForFunction(()=>document.querySelector('#new').playbackRate===.5);
  await page.click('#muted');m=await view(page,'muted');assert(m.metrics.every(u=>u.muted),'mute');
  await page.click('#toggle');await waitPause(page);await waitVideo(page);
  m=await view(page,c+' pause sync');assert(m.metrics[0].frame===m.metrics[1].frame,'sync after pause '+c);
  await page.click('#rate');await page.click('#muted');
  await page.click('[data-view=only]');assert(!await page.isVisible('#old'),'single view');
  await page.click('[data-view=wipe]');
  const b=await page.locator('.wipe').boundingBox();
  if(!b)throw Error('Missing wipe');
  await page.mouse.move(b.x+b.width*.51,b.y+85);await page.mouse.down();await page.mouse.move(b.x+b.width*.277,b.y+83,{steps:4});await page.mouse.up();
  const boundary=Number(await page.locator('.wipe').getAttribute('aria-valuenow'));
  assert(boundary>25&&boundary<30,'wipe');
  await page.click('[data-view=side]');
  await page.locator('#pos').focus();await page.keyboard.press("End");await waitVideo(page);
  m=await view(page,c+' end');assert(m.metrics.every(a=>a.frame===24*duration-1),'last frame '+c);
  await page.click('#toggle');await page.waitForFunction(()=>document.querySelector('#new').currentTime<1.5);await page.click('#toggle');await waitPause(page);
  if(c==='A'){
    await page.locator('.key button').nth(2).click();
    await waitVideo(page);
    await page.click('#repeat');
    await page.waitForFunction(()=>document.querySelector('#new').currentTime>8.15,{}, {timeout:11000});
    await page.waitForFunction(()=>{const v=document.querySelector('#new');return v.currentTime<7.8&&v.currentTime>6.5&&!v.paused},{},{timeout:9000});
    await page.click('#toggle');await waitPause(page);await waitVideo(page);
    m=await view(page,'grip loop');
    assert(m.metrics.every(a=>a.time>=6.57&&a.time<8.89)&&m.metrics[0].frame===m.metrics[1].frame,'loop range');
    await page.click('#repeat');
    report.gripLoop=true;
    if(!proof){
      const where=m.metrics[1].frame;
      await page.click('#holiday');await waitVideo(page);
      m=await view(page,'Christmas edition');
      assert(decodeURIComponent(m.src).endsWith('六月雪_圣诞版_1080p.mp4')&&m.metrics.every(v=>v.frame===where&&v.duration===24),'holiday time change');
      assert(m.metrics[0].muted&&!m.metrics[1].muted&&await page.locator('#holiday').getAttribute('aria-pressed')==='true','holiday sound');
      assert((await page.locator('a.source').getAttribute('href')).includes('圣诞版_1080p.mp4'),'holiday link');
      await page.click('#toggle');
      await page.waitForFunction(t=>document.querySelector('#new').currentTime>t,(where+4)/24);
      const t0=(await view(page,'music on')).metrics[1].time;
      await page.click('#holiday');await waitVideo(page);
      await page.waitForFunction(t=>document.querySelector('#new').currentTime>=t,t0);
      m=await view(page,'running music off');
      assert(m.metrics.every(x=>x.playing)&&decodeURIComponent(m.src).endsWith('六月雪_1080p.mp4')&&m.metrics[1].time-t0<2,'running toggle');
      await page.click('#toggle');await waitPause(page);
      report.music={file:'六月雪_圣诞版_1080p.mp4',frame:where,mixSwitch:true};
    }
  }
  report.files.push({name,duration,frame:start,driftDuringPlayback:drift,dividingLine:boundary,relaunch:true});
 };
 for(const c of selected)await run(c);
 await page.setViewportSize({width:390,height:844});
 await page.reload({waitUntil:'load'});await waitVideo(page);
 await page.locator('.key button').nth(3).click();await waitVideo(page);
 for(const mode of ['wipe','side','only']){
  await page.click('[data-view='+mode+']');
  const m=await view(page,'mobile '+mode);
  const bb=await page.locator('#new').boundingBox();assert(bb.width>=148&&bb.height>220,'mobile picture');
  report.events.push({mode,viewport:m.client,video:bb});
  await page.screenshot({path:path.join(out,(proof?'preview':'new')+'_'+mode+'.jpg'),quality:78,fullPage:true});
 }
 if(!proof&&selected[0]==='A'){
   await page.goto(address+'#christmas',{waitUntil:'load'});await page.reload({waitUntil:'load'});await waitVideo(page);
   for(const width of [390,360,320]){
    await page.setViewportSize({width,height:780});
    const m=await view(page,'phone music '+width);
    assert(decodeURIComponent(m.src).endsWith('六月雪_圣诞版_1080p.mp4'),'Christmas shortcut');
    const hd=await page.locator('#holiday').boundingBox(),modes=await page.locator('.tools .modes').boundingBox();
    assert(hd&&modes&&hd.x+hd.width<modes.x+1,'narrow overlap');
    if(width===390)await page.screenshot({path:path.join(out,'holiday.jpg'),quality:88,fullPage:true});
   }
 }
 await ctx.close();
}
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.SCREENING_BROWSER||'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',args:['--disable-gpu','--disable-background-networking','--mute-audio','--disable-features=MediaRouter','--no-first-run']});
 try{await check(browser)}catch(e){report.errors.push(e.stack)}
 finally{await browser.close()}
 console.log(JSON.stringify(report));
 if(report.errors.length){process.exitCode=1;return}
 await fsp.writeFile(path.join(root,'制作记录',proof?'试片放映检查.json':'放映页检查.json'),JSON.stringify(report,null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
