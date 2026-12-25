import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js'
import {connected,cut} from './connected.js'
const $=id=>document.getElementById(id)
const jobs=['14283','14284','14285','14286','14282'],tags=['01020305','01020306','01020307','01020308','01020304']
let slots,readers,last,since,values,states,display=()=>{},load=()=>{},duplicate=false
const size=()=>Number($('size').value)
// A server is something a person chooses. Then connected.js reads the bays and decides what is shown.
const server=connected({redraw:()=>display(),idle(){reset()}})
function reset(){
 slots=jobs.slice(0,size()).map((_,i)=>i)
 readers=slots.map(()=>'Normal');last=[];since=[];duplicate=false
 build();refresh();load()
}
function select(row,title,list,index,change){
 const el=document.createElement('select')
 el.setAttribute('aria-label',title)
 list.forEach((name,i)=>el.add(new Option(name,i)))
 el.selectedIndex=index
 el.onchange=()=>{change(el.selectedIndex);build();refresh();document.querySelector('[aria-label="'+title+'"]').focus()}
 row.append(el)
}
function swap(i,next){
 const other=slots.indexOf(next)
 if(other>=0&&next>=0)slots[other]=slots[i]
 slots[i]=next;duplicate=false
}
function build(){
 $('rows').replaceChildren()
 slots.forEach((job,i)=>{
  const row=document.createElement('div'),label='Bay '+(i+1)
  row.innerHTML='<b>'+label+'</b>'
  select(row,label+' board',['No board',...jobs.slice(0,size())],job+1,j=>swap(i,j-1))
  const modes=['Normal','Silent','Fault','Unstable','Unknown tag','No read']
  select(row,label+' reader',modes,modes.indexOf(readers[i]),j=>{
   readers[i]=modes[j];since[i]=performance.now();duplicate=false
  })
  row.append(document.createElement('output'));$('rows').append(row)
 })
}
function refresh(){
 const now=performance.now()
 values=slots.map((j,i)=>{
  if(readers[i]==='Silent')return now-since[i]>=5000?'':last[i]
  return last[i]=({Fault:'FAULT',Unstable:'CHECK','Unknown tag':'AABBCCDD','No read':'NONE'})[readers[i]]||(duplicate&&i===1?tags[slots[0]]:tags[j])||'NONE'
 })
 states=values.map((v,i)=>{
  if(!v)return 'OFFLINE'
  if(v==='NONE')return 'NO TAG'
  if(v==='FAULT')return 'READER FAULT'
  if(v==='CHECK')return 'CHECK TAG'
  if(values.indexOf(v)!==values.lastIndexOf(v))return 'CHECK BOTH'
  const j=tags.indexOf(v)
  return j<0?'UNPAIRED':(j===0?'HOLD ':'JOB ')+jobs[j]
 })
 document.querySelectorAll('output').forEach((el,i)=>{
  const waiting=readers[i]==='Silent'&&values[i]
  el.textContent=states[i]+(waiting?' · quiet '+Math.floor((now-since[i])/1000)+'s':'')
  el.className=states[i].startsWith('JOB')?'':'warn'
 })
 const pos=states.indexOf('HOLD 14283')
 $('message').textContent=states.includes('CHECK BOTH')?'Two bays report the same tag. Check both positions.':pos<0?'No unique report for the held job. Check the rack.':'Job 14283 is on hold in bay '+(pos+1)+'. Its hold follows the tag.'
 $('copy').textContent=duplicate?'Clear duplicate':'Duplicate read'
 display()
}
$('move').onclick=()=>{swap(slots.indexOf(0)===size()-1?0:size()-1,0);build();refresh()}
$('copy').onclick=()=>{
 if(!duplicate){
  if(slots[0]<0)swap(0,0)
  readers[0]=readers[1]='Normal'
 }
 duplicate=!duplicate;build();refresh()
}
$('reset').onclick=reset
$('size').onchange=()=>{if(server.on){server.resize();load()}else reset()}
setInterval(()=>{if(!server.on&&readers.includes('Silent'))refresh()},250)
$('save').onclick=()=>{
 refresh()
 const csv=['bay,board,reader,last_tag_or_state,display',...states.map((s,i)=>[i+1,jobs[slots[i]]||'',readers[i],values[i],s].join(','))].join('\r\n')
 const a=document.createElement('a');a.download='dock-simulation.csv'
 a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
if(server.on)server.start();else reset()
async function start(){
 const viewer=document.querySelector('main'),renderer=new T.WebGLRenderer({alpha:true,antialias:true})
 viewer.append(renderer.domElement);renderer.setPixelRatio(Math.min(devicePixelRatio,2))
 const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,10)
 const controls=new OrbitControls(camera,renderer.domElement)
 scene.environment=new T.PMREMGenerator(renderer).fromScene(new RoomEnvironment()).texture
 scene.environmentIntensity=.65
 const light=new T.DirectionalLight(0xffffff,1.75);light.position.set(1,3,2);scene.add(light,new T.HemisphereLight(0xffffff,0xaabbbb,.7))
 let n,model,groups,screen,revision=0
 const sheets=[]
 const draw=()=>renderer.render(scene,camera)
 function resize(){
  const a=viewer.clientWidth/viewer.clientHeight,h=Math.max(n===5?.76:.62,(n===5?.55:.43)/a)/2
  Object.assign(camera,{left:-h*a,right:h*a,top:h,bottom:-h});camera.updateProjectionMatrix()
  renderer.setSize(viewer.clientWidth,viewer.clientHeight);draw()
 }
 function home(){
  const y=n===5?.31:.26
  camera.position.set(.55,y+.42,1.18);controls.target.set(0,y,0);camera.zoom=1;controls.update();resize()
 }
 $('home').onclick=home;controls.addEventListener('change',draw)
 new ResizeObserver(resize).observe(viewer)
 const canvas=document.createElement('canvas');canvas.width=900;canvas.height=310
 const ctx=canvas.getContext('2d'),tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace
 screen=new T.Mesh(new T.PlaneGeometry(.139,.04774),new T.MeshBasicMaterial({map:tex}));scene.add(screen)
 display=()=>{
  if(!model||size()!==n)return
  sheets.forEach(o=>o.visible=!server.on) // the sheets on the model are the sample jobs'
  if(server.on)return served(server.scene())
  groups.forEach((group,j)=>{
   const i=slots.indexOf(j);group.visible=i>=0;group.position.set(0,(i-j)*.051,(j-i)*.065)
  })
  const h=310/n
  states.forEach((s,i)=>{
   const warn=!s.startsWith('JOB')&&s!=='NO TAG'
   ctx.fillStyle=warn?'#17222b':'#f5f4ed';ctx.fillRect(0,i*h,900,h)
   ctx.fillStyle=warn?'white':'#17222b';ctx.font='bold '+Math.round(h*.68)+'px monospace';ctx.fillText('0'+(i+1)+'   '+s,26,(i+.74)*h)
  })
  tex.needsUpdate=true;draw()
 }
 /* The display while a server decides, as Pi/connected.py draws it: under the name stand the words, why a job is held for
    one. Both are cut to the room beside the status. */
 function served({boards,waiting,rows}){
  groups.forEach((group,j)=>{group.visible=Boolean(boards[j+1]);group.position.set(0,0,0)})
  const h=310/n,width=t=>ctx.measureText(t).width
  ctx.fillStyle='#f5f4ed';ctx.fillRect(0,0,900,310)
  ctx.font='bold 50px Arial';ctx.fillStyle='#17222b'
  if(waiting){ctx.fillText('Waiting for approval',26,130);ctx.fillText(waiting,26,215)}
  rows.forEach((r,i)=>{
   const dark=r.tone==='held'||r.tone==='warn',y=i*h
   ctx.fillStyle=dark?'#17222b':'#f5f4ed';ctx.fillRect(0,y,900,h)
   if(r.tone==='unsure'){ // hatched, where HOLD is dark
    ctx.save();ctx.beginPath();ctx.rect(0,y,900,h);ctx.clip();ctx.strokeStyle='#17222b';ctx.lineWidth=4;ctx.beginPath()
    for(let x=-h;x<900;x+=22){ctx.moveTo(x,y+h);ctx.lineTo(x+h,y)}
    ctx.stroke();ctx.restore()
   }
   ctx.font='bold '+Math.round(h*(r.tone==='unsure'?.41:.55))+'px Arial'
   const status=width(r.status),beside=r.tone==='held'&&r.unsure?h*2.4:0,room=874-status-beside-40-110
   const put=(text,x,line,top,tall)=>{
    if(r.tone==='unsure'&&text){ctx.fillStyle='#f5f4ed';ctx.fillRect(x-10,y+h*top,width(text)+20,h*tall)}
    ctx.fillStyle=dark?'white':'#17222b';ctx.fillText(text,x,y+h*line)
   }
   put('0'+r.bay,26,.68,.18,.64)
   const large=ctx.font,two=r.name&&r.words
   if(two)ctx.font='bold '+Math.round(h*.4)+'px Arial'
   put(cut(r.name,room,width),110,...two?[.48,.1,.46]:[.68,.18,.64])
   ctx.font=large;put(r.status,874-status,.68,.18,.64)
   if(two){ctx.font=Math.round(h*.25)+'px Arial';put(cut(r.words,room,width),110,.84,.56,.36)}
   if(beside){ // a hold that could not be confirmed since
    ctx.fillStyle='#f5f4ed';ctx.fillRect(874-status-beside,y+h*.25,beside-h*.25,h*.5)
    ctx.font='bold '+Math.round(h*.27)+'px Arial';ctx.fillStyle='#17222b';ctx.fillText('NOT CONFIRMED',874-status-beside+h*.12,y+h*.62,beside-h*.49)
   }
  })
  tex.needsUpdate=true;draw()
 }
 const cache={}
 load=async()=>{
  const id=++revision,count=size()
  if(model)scene.remove(model)
  model=null;screen.visible=false;draw()
  try{
   if(!cache[count]){
    const bytes=Uint8Array.from(atob(models[count]),c=>c.charCodeAt(0))
    const data=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
    const g=(await new GLTFLoader().parseAsync(data,'')).scene
    const list=Array.from({length:count},()=>new T.Group())
    for(const o of [...g.children]){
     const m=o.name.match(/^Card(\d)_/)
     if(m)list[+m[1]].add(o)
     if(/^Card\d_(Text|Rule|Lead)/.test(o.name))sheets.push(o)
     if(o.name.startsWith('Readout_'))o.visible=false
    }
    g.add(...list);cache[count]={g,list}
   }
   if(id!==revision)return
   n=count;model=cache[n].g;groups=cache[n].list
   screen.position.set(-.029,.056,n===3?.116:.181);screen.visible=true
   scene.add(model);home();display()
  }catch(e){fallback()}
 }
 await load()
}
function fallback(){document.querySelector('main').hidden=true;$('home').hidden=true;$('hint').textContent='3D unavailable. Use the bay controls to run the simulation.'}
start().catch(fallback)
