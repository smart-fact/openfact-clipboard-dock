'use strict'
/* The dock page as the station in the connection tests of openfact-core. README.md has the whole command. A board
   that is presented again is put into another bay, because a tag that stays where it is is not presented twice. */
const path=require('node:path')
const {browser,site,call,obey}=require('../browser.cjs')
const wait=ms=>new Promise(done=>setTimeout(done,ms))

async function main(server,folder){
 const web=await site(path.join(__dirname,'dist/index.html'),47836)
 const tab=await browser(path.join(folder,'profile')).tab(web.url)
 for(let i=0;i<100&&(await call(tab,'look')).trouble;i++)await wait(50)
 let here=null
 const events=async()=>{const v=await call(tab,'look');return v.sent+v.waiting+v.refused}
 await obey({
  async enrol({code}){
   await tab.run(`(e=>{e.value='5';e.onchange()})(document.querySelector('#size'))`) // bays 3, 4 and 5 take the boards in turn
   return call(tab,'connect',{server,code})
  },
  async present({code,bay}){
   if(code.kind!=='tag')return {cannot:'this station cannot read a barcode'}
   const at=Object.entries(await tab.run('openfact.boards()')).find(([,tag])=>tag===code.value)?.[0]
   if(bay===null)bay=here=Number(at)>=3?(at-3+1)%3+3:3
   const before=await events()
   if(at)await call(tab,'lift',+at)
   await call(tab,'put',bay,code.value)
   for(let i=0;i<100;i++,await wait(100))if(await events()>before)return {}
   return {error:'the dock did not record it'}
  },
  look:({bay})=>call(tab,'look',bay||here||3)
 })
}
main(...process.argv.slice(2))
