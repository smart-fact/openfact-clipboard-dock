/* The dock page while a server decides. The boards and the readers are simulated here, as on the page alone; every
   job and every answer is the server's. bays.cjs decides what is recorded. */
import {connection,shown,holds,cut} from './connect.cjs'
import {bays} from './bays.cjs'
const $=id=>document.getElementById(id)
const READERS={Normal:null,Silent:'OFFLINE',Fault:'FAULT',Unstable:'CHECK','No read':'NONE'}
const STATUS={OFFLINE:'OFFLINE',NONE:'NO TAG',FAULT:'READER FAULT',CHECK:'CHECK TAG',BOTH:'CHECK BOTH'}
const WORDS={'station.fault':'The reader of this bay reports a fault','station.cleared':'The reader of this bay works again'}
const seconds=()=>performance.now()/1000

/* A tag as a person writes it, or null when it is not one. The lengths are those that dock.h takes. */
function tag_of(text){
 const tag=text.toUpperCase().replace(/^TAG:/,'').replace(/[ :\-]/g,'')
 return /^[0-9A-F]+$/.test(tag)&&[8,14,20].includes(tag.length)?tag:null
}

export function connected({redraw,idle}){
 let kept={},memory=null,rules=null,saving=Promise.resolve(),drawn='',trouble=''
 let boards={},readers={},quiet={},heard={}
 const asking=new Map(),holding={},size=()=>Number($('size').value)
 const link=connection({kind:'clipboard-dock',name:'Clipboard dock',changed:draw,async opened(station,m){
  memory=m;kept=await m.get()||{}
  boards=kept.boards||{};readers=kept.readers||{};quiet={};heard={};asking.clear()
  if(kept.size)$('size').value=kept.size
  make(station)
 }})
 function save(more){
  kept={...kept,...more,boards,readers,size:size()}
  const value=structuredClone(kept);saving=saving.then(()=>memory.put(value)).catch(e=>{trouble=e.message})
 }
 function make(station){
  rules=bays(size(),{kept,save,clear(bay){delete holding[bay];station.clear(bay)},
   record:(type,bay,tag)=>station.record(type,{code:tag&&{kind:'tag',value:tag},bay,data:WORDS[type]?{words:WORDS[type]}:{}}).then(()=>true,()=>false), // the page says why, and it is tried again
   ask(value,bay){
    const key=bay+' '+value
    asking.set(key,(asking.get(key)||0)+1)
    station.ask({kind:'tag',value},bay).catch(()=>{}).finally(()=>{asking.set(key,asking.get(key)-1);draw()})
   }})
 }
 /* What each reader says now. One that falls silent is believed for five seconds, as in dock.h. */
 function readings(){
  const now=seconds(),said={}
  for(let bay=1;bay<=size();bay++){
   const reader=readers[bay]||'Normal'
   if(reader==='Silent')said[bay]=now-(quiet[bay]??=-9)<5?heard[bay]||'OFFLINE':'OFFLINE'
   else said[bay]=heard[bay]=READERS[reader]||boards[bay]||'NONE'
  }
  const tags=Object.values(said)
  for(const bay in said)if(!STATUS[said[bay]]&&tags.filter(t=>t===said[bay]).length>1)said[bay]='BOTH'
  return said
 }
 function read(){
  const station=link.station
  return Object.entries(readings()).map(([bay,said])=>{
   const row={bay:+bay,status:STATUS[said],tone:said==='NONE'||said==='OFFLINE'?'plain':'warn',name:'',words:'',answer:null,confirmed:false,job:null}
   if(row.status)return row
   const answer=station.answer(+bay),code={kind:'tag',value:said},view=answer?.code.value===said?answer:{code,answer:null}
   return {...row,...shown(view,asking.get(bay+' '+said)>0,(holding[bay]??=holds()).see(code,view))}
  })
 }

 function build(){
  $('rows').replaceChildren(...Array.from({length:size()},(_,i)=>{
   const bay=i+1,row=document.createElement('div'),input=document.createElement('input'),select=document.createElement('select')
   row.append(Object.assign(document.createElement('b'),{textContent:'Bay '+bay}),input,select,document.createElement('output'))
   Object.assign(input,{value:boards[bay]||'',placeholder:'Tag on the board',autocomplete:'off',spellcheck:false})
   input.setAttribute('aria-label','Tag in bay '+bay);select.setAttribute('aria-label','Reader of bay '+bay)
   for(const name in READERS)select.add(new Option(name))
   select.value=readers[bay]||'Normal'
   input.onchange=()=>{trouble='';try{put(bay,input.value)}catch(e){trouble=e.message;draw()}}
   select.onchange=()=>reader(bay,select.value)
   return row
  }))
 }
 function put(bay,text){
  const tag=text&&tag_of(text)
  if(text&&!tag)throw Error('A tag has 8, 14 or 20 digits from 0 to 9 and A to F.')
  if(tag)boards[bay]=tag;else delete boards[bay]
  save();build();see();draw() // asked about before it is drawn, or it would say that nobody answers
 }
 function reader(bay,name){
  if(!(name in READERS))throw Error('There is no reader condition '+name)
  readers[bay]=name;quiet[bay]=seconds();save();build();draw()
 }
 function draw(){
  document.body.classList.toggle('server',link.on)
  if(!link.on){rules=null;drawn='';return idle()}
  const station=link.station,s=station?.state()
  if(!s||s.state==='waiting'){
   $('rows').replaceChildren();drawn=''
   $('message').textContent=s?'Waiting for approval at the server. Fingerprint '+s.fingerprint:link.trouble||'Opening.'
   return redraw()
  }
  if($('rows').childElementCount!==size())build()
  const rows=read(),held=rows.filter(r=>r.status==='HOLD')
  $('place').textContent=s.place?s.place.bench+' · '+s.place.site:'This dock has no place yet'
  $('message').textContent=trouble||(s.state==='revoked'?'The server revoked this station.':rows.some(r=>r.status==='CHECK BOTH')?'Two bays report the same tag. Check both positions.':
   held.length?'On hold: '+held.map(r=>cut(r.name,40)+' in bay '+r.bay).join(', ')+'.':Object.keys(boards).length?'':'Put a board into a bay: enter its tag.')
  document.querySelectorAll('#rows output').forEach((el,i)=>{
   const r=rows[i],text=[r.status,r.status==='HOLD'&&r.unsure&&'NOT CONFIRMED',r.name,r.words].filter(Boolean).join(' · ')
   if(el.textContent!==text)el.textContent=text
   el.className=r.tone
  })
  const now=JSON.stringify([rows,boards]);if(now!==drawn){drawn=now;redraw()}
 }
 const see=()=>{if(link.station.state().state==='active')rules.see(readings(),seconds())}
 setInterval(()=>{if(link.on&&link.station){see();draw()}},250)

 const look=bay=>{
  const s=link.station?.state()
  if(!s)return {state:null,trouble:link.trouble||(link.on?'Opening.':null)}
  const rows=s.state==='waiting'?[]:read(),{state,fingerprint,waiting,refused,sent}=s
  return {state,fingerprint,waiting,refused,sent,person:null,message:$('message').textContent,...(bay?rows[bay-1]:{bays:rows})}
 }
 const then=fn=>async(...given)=>{if(!link.station)throw Error(link.trouble||'No server is set.');fn(...given);return look()}
 window.openfact={...link.hands,look,boards:()=>({...boards}),put:then(put),lift:then(bay=>put(bay,'')),reader:then(reader)}
 return {get on(){return link.on},start(){draw();link.resume()},resize(){if(link.station){make(link.station);save();build()}drawn='';draw()},
  /* For the model: which boards are there, and the rows of the display. */
  scene:()=>{const s=link.station?.state();return {boards,waiting:s?.state==='waiting'?s.fingerprint:null,rows:s&&s.state!=='waiting'?read():[]}}}
}
export {cut}
