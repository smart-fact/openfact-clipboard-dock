'use strict'
/* Tests of the built page in a real browser: CHROME=/path/to/chrome node bench/test-page.cjs
   The server is the one of the connection tests in openfact-core: OPENFACT_CORE, or openfact-core beside this repository.
   PICTURES names a folder to keep pictures in. */
const {test}=require('node:test')
const assert=require('node:assert/strict')
const fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const {browser,site,call}=require('../browser.cjs')
const repos=process.env.OPENFACT_REPOS||path.join(__dirname,'../..')
const {serve}=require(path.join(process.env.OPENFACT_CORE||path.join(repos,'openfact-core'),'station/check.cjs'))
const wait=ms=>new Promise(done=>setTimeout(done,ms)),A='01020305',B='01020306'
async function until(test,words){for(let i=0;i<400;i++){if(await test())return;await wait(50)}assert.fail(words)}

async function set(t){
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'of-page-')),s=await serve(0).listening,web=await site(path.join(__dirname,'dist/index.html')),chrome=browser(profile)
 t.after(async()=>{await chrome.close();web.close();s.close();fs.rmSync(profile,{recursive:true,force:true,maxRetries:20,retryDelay:100})})
 const tab=await chrome.tab(web.url),go=(name,...given)=>call(tab,name,...given)
 await until(()=>tab.run(`Boolean(document.querySelector('main canvas'))`),'the model is not drawn');await wait(500)
 // What stands on the display of the model: the texts of its last drawing, which begins by clearing it.
 await tab.run(`((c,fill,rect)=>{let seen=[];window.display=()=>seen;c.fillRect=function(x,y,w,h){if(h===310)seen=[];return rect.call(this,x,y,w,h)};c.fillText=function(...a){seen.push(a[0]);return fill.apply(this,a)}})(CanvasRenderingContext2D.prototype,CanvasRenderingContext2D.prototype.fillText,CanvasRenderingContext2D.prototype.fillRect)`)
 const text=()=>tab.run('document.body.innerText'),display=()=>tab.run('window.display()'),statuses=async()=>((await go('look')).bays||[]).map(b=>b.status).join()
 return {s,tab,go,text,display,statuses,
  shows:words=>until(async()=>await statuses()===words,'the bays do not show '+words),
  join:async()=>{await go('connect',{server:s.url,code:s.code});s.state='active';await until(async()=>(await go('look')).state==='active','not active')},
  kinds:()=>[...s.events.values()].map(e=>[e.event.type,e.event.bay,e.event.code?.value||null]),
  async picture(name,size){
   if(!process.env.PICTURES)return
   if(size)await tab.size(...size)
   await wait(300);await tab.picture(path.join(process.env.PICTURES,name+'.png'))
   if(size)await tab.size(1280,900)
  }}
}
const PHONE=[390,844,2]

test('with no server the page is as it was, and nothing is on its display but the sample jobs',{timeout:60000},async t=>{
 const {tab,go,text}=await set(t)
 assert.equal((await go('look')).state,null)
 assert.match(await text(),/Job 14283 is on hold in bay 1/)
 assert.match(await text(),/Simulation only · Sample tags · No network connection/)
 assert.deepEqual(tab.errors,[])
})
test('a connected dock shows what the server says of each bay, and records each board once',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,kinds,picture}=await set(t)
 await go('connect',{server:s.url,code:s.code});await until(async()=>/Fingerprint/.test(await text()),'no fingerprint');await picture('dock-page-waiting')
 s.state='active';await until(async()=>(await go('look')).state==='active','not active')
 assert.doesNotMatch(await text(),/14283|14285|sample|demo|14286/i)
 s.held=A
 assert.equal((await go('put',1,'01 02 03')).error,'A tag has 8, 14 or 20 digits from 0 to 9 and A to F.')
 await tab.run(`(e=>{e.value='01:02:03:05';e.dispatchEvent(new Event('change'))})(document.querySelector('[aria-label="Tag in bay 1"]'))`)
 assert.deepEqual((await go('put',2,B)).bays[1].status,'ASKING') // from the moment it is in: nobody has failed to answer yet
 await shows('HOLD,READY,NO TAG')
 await until(()=>s.events.size===2,'the two boards were not recorded');await wait(3000)
 assert.deepEqual(kinds(),[['job.presented',1,A],['job.presented',2,B]])
 await picture('dock-page-held-and-ready');await picture('dock-page-held-and-ready-phone',PHONE)
 await go('reader',2,'Silent');await shows('HOLD,OFFLINE,NO TAG')
 await go('reader',2,'Unstable');await shows('HOLD,CHECK TAG,NO TAG')
 await go('reader',2,'Normal');await shows('HOLD,READY,NO TAG')
 await go('put',3,B);await shows('HOLD,CHECK BOTH,CHECK BOTH');await wait(1500)
 await go('lift',3)
 await go('reader',3,'Fault');await until(()=>s.events.size===3,'the fault was not recorded')
 await go('reader',3,'Normal');await until(()=>s.events.size===4,'the recovery was not recorded')
 assert.deepEqual(kinds().slice(2),[['station.fault',3,null],['station.cleared',3,null]])
 assert.deepEqual([s.wrong,tab.errors],[[],[]])
})
test('without the server no bay is ready, also after a reload, and nothing is lost or recorded twice',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,picture}=await set(t)
 await join();await go('put',1,A);await shows('READY,NO TAG,NO TAG');await until(()=>s.events.size===1,'not recorded')
 await go('network',false);await go('put',2,B)
 await shows('NOT CONFIRMED,NOT CONFIRMED,NO TAG')
 assert.match((await go('look',1)).words,/^Last answer at \d\d:\d\d: ready\./)
 await until(async()=>(await go('look')).waiting===1,'the second board was not kept')
 await picture('dock-page-not-confirmed');await picture('dock-page-not-confirmed-phone',PHONE)
 s.silent=true;s.batch=()=>s.refuse(503,'unavailable','Not now.')
 await tab.reload();await shows('NOT CONFIRMED,NOT CONFIRMED,NO TAG')
 assert.doesNotMatch(await text(),/READY/)
 s.silent=false;s.batch=null
 await shows('READY,READY,NO TAG');await until(()=>s.events.size===2,'what waited was not sent')
 await wait(2500);assert.equal(s.events.size,2)
 assert.deepEqual(tab.errors,[])
})
test('a hold that cannot be confirmed any more is still a hold, and NOT CONFIRMED stands beside it',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,picture}=await set(t)
 await join();s.held=A;await go('put',1,A);await go('put',2,B);await shows('HOLD,READY,NO TAG')
 await go('network',false);await until(async()=>(await go('look',1)).unsure,'the hold still looks confirmed');await shows('HOLD,NOT CONFIRMED,NO TAG')
 await until(async()=>/HOLD · NOT CONFIRMED · Job 14284 · Inspection hold\. Last answer at \d\d:\d\d\./.test(await text()),'the page does not say so')
 await picture('dock-page-hold-not-confirmed');await picture('dock-page-hold-not-confirmed-phone',PHONE)
 s.held=null;await go('network',true);await shows('READY,READY,NO TAG')
 assert.deepEqual(tab.errors,[])
})
test('the display on the model gives the words under each number, as the display of the Raspberry Pi does',{timeout:120000},async t=>{
 const {s,go,display,shows,join,picture}=await set(t)
 await join();s.held=A;await go('put',1,A);await go('put',2,B);await shows('HOLD,READY,NO TAG');await wait(300)
 assert.deepEqual(await display(),['01','Job 14284','HOLD','Inspection hold','02','Job 14284','READY','Cut the frame rails','03','','NO TAG'])
 await picture('dock-display-words')
 await go('network',false);await until(async()=>(await go('look',1)).unsure,'the hold still looks confirmed');await shows('HOLD,NOT CONFIRMED,NO TAG');await wait(300)
 const now=(await display()).join('|')
 assert.match(now,/^01\|Job 14284\|HOLD\|Inspection hold[^|]*\|NOT CONFIRMED\|/) // the room beside NOT CONFIRMED is short, and the reason comes first
 assert.match(now,/\|02\|Job 14284\|NOT CONFIRMED\|Last answer at \d\d:\d\d: ready/)
 await picture('dock-display-words-not-confirmed')
})
test('five bays, long labels, a revocation, and the page on its own again',{timeout:120000},async t=>{
 const {s,tab,go,text,shows,join,picture}=await set(t)
 await join()
 await tab.run(`(e=>{e.value='5';e.onchange()})(document.querySelector('#size'))`)
 await tab.run(`(window.kept=window.fetch,window.fetch=async(...a)=>{const r=await kept(...a);if(!String(a[0]).endsWith('/status'))return r
  const b=await r.json();b.job={label:'Job 14284 for the long workbench in the far corner of the second hall',lines:[]}
  b.words=('Cut the frame rails and check each against the drawing before the next one is cut. '.repeat(3)).slice(0,200);return new Response(JSON.stringify(b),r)},1)`)
 s.held='01020307'
 for(const [i,tag] of [A,B,'01020307'].entries())await go('put',i+1,tag)
 await go('reader',4,'Silent')
 await shows('READY,READY,HOLD,OFFLINE,NO TAG');await wait(800)
 await picture('dock-page-long');await picture('dock-page-long-phone',PHONE)
 await tab.size(...PHONE);await wait(200);assert.equal(await tab.run('document.documentElement.scrollWidth<=innerWidth'),true);await tab.size(1280,900)
 s.state='revoked';await shows('NOT CONFIRMED,NOT CONFIRMED,HOLD,OFFLINE,NO TAG');assert.equal((await go('look',3)).unsure,true)
 assert.match(await text(),/revoked this station/)
 await go('disconnect')
 assert.match(await text(),/Job 14283 is on hold in bay 1/)
 assert.deepEqual(tab.errors,[])
})
