'use strict'
/* What a connected dock records of its bays, and which tag it asks the server about. Pi/bays.py is the same for the
   Raspberry Pi and says more; bays.json has the cases for both. Times are in seconds. */
const READ=1,GONE=10,WELL=5,RETRY=5
const MISSING=['NONE','CHECK','BOTH','FAULT','OFFLINE']

/* record(type, bay, tag) answers whether it was recorded, or a promise of it. */
function bays(count,{record,ask,clear,kept,save=()=>{}}){
 let last={...kept?.last}
 const faults=new Set(kept?.faults),asked={},said={},since={},well={},away={},busy=new Set()
 let retry=0
 for(let bay=1;bay<=count;bay++){said[bay]='OFFLINE';since[bay]=0}
 const keep=()=>save({last,faults:[...faults]})
 /* One event of a bay at a time. done is called when it was recorded. */
 function recorded(now,type,bay,tag,done){
  if(now<retry||busy.has(bay))return
  const heard=ok=>{busy.delete(bay);if(ok){done();keep()}else retry=now+RETRY},answer=record(type,bay,tag)
  if(!answer?.then)return heard(answer)
  busy.add(bay);answer.then(heard)
 }
 function tag(bay,value,now){
  if(!MISSING.includes(value)){
   delete away[bay]
   if(asked[bay]!==value){asked[bay]=value;ask(value,bay)}
   if(last[bay]!==value&&now-since[bay]>=READ)recorded(now,'job.presented',bay,value,()=>{
    last={...Object.fromEntries(Object.entries(last).filter(([,tag])=>tag!==value)),[bay]:value}
   })
   return
  }
  if(asked[bay]&&now-(away[bay]??=now)>=GONE){delete asked[bay];delete away[bay];clear(bay)}
  if(value==='NONE'&&last[bay]&&now-since[bay]>=GONE){delete last[bay];keep()}
 }
 function fault(bay,value,now){
  if(value==='FAULT'){delete well[bay];if(!faults.has(bay))recorded(now,'station.fault',bay,null,()=>faults.add(bay))}
  else if(value==='OFFLINE')delete well[bay]
  else if(faults.has(bay)&&now-(well[bay]??=now)>=WELL)recorded(now,'station.cleared',bay,null,()=>{faults.delete(bay);delete well[bay]})
 }
 return {see(values,now){
  for(const [bay,value] of Object.entries(values).map(([b,v])=>[+b,v])){
   if(value!==said[bay]){said[bay]=value;since[bay]=now}
   tag(bay,value,now);fault(bay,value,now)
  }
 }}
}
module.exports={bays}
