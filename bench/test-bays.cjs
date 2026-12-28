'use strict'
/* The cases of bays.json on bays.cjs. */
const assert=require('node:assert/strict'),{bays}=require('./bays.cjs')
async function main(){
 for(const {about,steps,end,recorded} of require('../bays.json')){
  const got=[];let kept,full=false,said={}
  const record=async(...event)=>{if(!full)got.push(event);return !full}
  const make=()=>bays(3,{record,ask(){},clear(){},kept,save:k=>{kept=structuredClone(k)}})
  let b=make(),left=[...steps]
  for(let now=0;now<=end;now+=.25){
   for(;left.length&&left[0][0]<=now;left.shift()){
    const step=left[0][1]
    if(step==='restart')b=make();else if(typeof step==='string')full=step==='full';else said={...said,...step}
   }
   b.see(said,now);await null;await null;await null
  }
  assert.deepEqual(got,recorded,about);console.log('passed '+about)
 }
}
main()
