"""OpenFACT concept assemblies. All source coordinates in mm."""
import cadquery as cq, json, math, sys, os
from pathlib import Path

from math import sin,cos,pi
base=Path(__file__).resolve().parents[1]
os.chdir(base)
for d in ['work','renders','models']:Path(d).mkdir(exist_ok=True)
palette=dict(ink='17202A',case='303C48',steel='B5C1CA',dark='0D141A',red='E43736',amber='FFB900',orange='FF671F',white='F8F8F3',paper='F9F8EE',blue='0096CD',gray='81909B',light='DCE1E5',green='279674',black='090E12',gold='C9944E',pcb='17695F',tote='576977',rubber='212631')
def start(name,span,eye,look):
 global ass,items,project
 project=name
 ass=cq.Assembly(name=name)
 items=dict(span=span,eye=eye,look=look,palette=palette,objects=[])
def item(kind,mat,**kw):
 items['objects'].append(dict(kind=kind,mat=mat,**kw))
def save():
 ass.save('models/'+project+'.step')
 Path('work/'+project+'.json').write_text(json.dumps(items))
 print(project,len(items['objects']),flush=True)
def solid(n,s,m,proxy=False):
 k=n+'_'+str(len(ass.objects))
 color=bytes.fromhex(palette[m])
 assert s.val().isValid(),k
 ass.add(s,name=k,color=cq.Color(*[c/255 for c in color]))
 if not proxy:
  file='work/'+project+k+'.stl'
  s.val().exportStl(file,tolerance=.025,angularTolerance=.12)
  item('mesh',m,file=file,name=k)
def brick(w,d,h,r):
 a=cq.Workplane('XY').box(w,d,h)
 if r:a=a.edges('|Z').fillet(r)
 return a
def b(n,x,y,z,w,d,h,r,m,rot=0,proxy=False):
 a=brick(w,d,h,r)
 if rot:a=a.rotate((0,0,0),(1,0,0),rot)
 solid(n,a.translate((x,y,z)),m,proxy)
def c(n,x,y,z,r,h,m):
 solid(n,cq.Workplane('XY').circle(r).extrude(h).translate((x,y,z-h/2)),m)
def txt(s,x,y,z,size,m='white',rot=0,align='CENTER',bold=True):
 item('text',m,s=s,p=[x,y,z],size=size,rot=rot,align=align,bold=bold)
def wire(coords,r,m,curved=True):
 item('wire',m,points=coords,r=r,curved=curved)
def screen(x,y,z,w,h,rows):
 def plate(n,u,v,a,h0,m,q=0):
  b(n,x+u,y-q,z+v,a,h0,.65,min(1,a/4,h0/4),m,90)
 plate('Glass',0,0,w+9,h+9,'dark')
 plate('EPD',0,0,w,h,'paper',.6)
 for i,(s,m) in enumerate(rows):
  rh=h/len(rows);v=h/2-rh*(i+.5)
  if m:plate('Status',0,v,w-1,rh-.5,m,1)
  txt(s,x-w*.45,y-1.5,z+v,min(rh*.78,w*.084),'black',90,'LEFT')
def port(x,y,z,w,h):
 b('Metal',x,y,z,w,h,1,min(h*.35,1.8),'steel',90)
 b('Recess',x,y-.7,z,w-1.5,h-1.5,1,min((h-1.5)*.35,1.2),'black',90)
 b('Tongue',x,y-1.28,z,w*.59,1,.25,.24,'gray',90)
def clipboard(i,y,z):
 x=0
 b('A4_board',x,y,z+165,230,330,4,7,'case',90)
 b('A4_sheet',x,y-2.7,z+158,210,297,1.3,1,'paper',90)
 def printat(s,u,v,size=6,bold=False,align='LEFT'):
  txt(s,u,y-3.46,z+v,size,'black',90,align,bold)
 def line(u,v,w,h=.42,m='ink'):
  b('Rule',u,y-3.4,z+v,w,h,.075,min(.1,h*.2),m,90)
 printat('FactorySpec',-95,292,6.6,True)
 printat('MBOM   /   REV B',93,292,5.5,True,'RIGHT')
 line(0,281,190)
 printat('JOB  '+str([14283,14284,14285,14286,14282][i]),-95,264,13,True)
 printat('Pivot rail kits',-95,248,8)
 printat(str([12,8,6,4,10][i])+' KITS',95,246,7,True,'RIGHT')
 if i in range(5):
  # Code 128 B for the five printed digits, including the checksum and stop.
  from reportlab.graphics.barcode.code128 import Code128
  code=Code128(str([14283,14284,14285,14286,14282][i]));code.validate();code.encode();s=code.decompose()
  startx=24
  for char in s:
   w=(ord(char.lower())-96)*.55
   if char.isupper():line(startx+w/2,265,w,15)
   startx+=w

  line(0,235,190)
  printat('COMPONENTS PER KIT',-95,222,5.7,True)
  for k,s in enumerate(['1    Cut rail, 40 × 40 mm','2    Pivot brackets','4    M6 × 16 screws','4    M6 T-nuts']):printat(s,-95,207-k*12,6)
  for path in [[(40,176),(40,216),(47,220),(47,186),(84,186),(84,179),(74,174),(40,176)],[(40,216),(29,210),(29,170),(63,168),(74,174),(40,176),(29,170)],[(47,220),(36,214),(29,210)],[(47,186),(40,182),(40,176)],[(84,186),(74,180),(40,182)]]:
   wire([(u,y-3.52,z+v) for u,v in path],.48,'ink',False)
  for j in range(6):line(0,154-j*16,190)
  counts=[(6,4,2),(4,3,1),(3,2,1),(2,1,1),(5,3,2)][i]
  lengths=(650,900,1200)
  rows=[['PRODUCT','CUT / mm','KITS','BRACKETS']]
  rows.extend([f'PR-{length}',str(length),str(count),str(2*count)] for length,count in zip(lengths,counts))
  rows.append(['TOTAL',format(sum(a*b for a,b in zip(lengths,counts)),','),str(sum(counts)),str(sum(counts)*2)])
  for j,row in enumerate(rows):
   for a,s in zip([-94,-40,8,45],row):printat(s,a,146-j*16,5.9,j in [0,4])
 return_clip(i,y,z)
def return_clip(i,y,z):
 b('Clip_shadow',0,y-5,z+313,88,23,3,4,'dark',90)
 b('Clip',0,y-7,z+315,83,19,3,3,'steel',90)
 b('Grip',0,y-10,z+306,87,5,5,1.9,'rubber',90)
 wire([(-29,y-9,z+318),(-28,y-9,z+330),(-22,y-9,z+335),(22,y-9,z+335),(28,y-9,z+330),(29,y-9,z+318)],1.7,'steel')
 for xx in [-33,33]:b('Hinge',xx,y-10,z+319,9,6,7,2,'gray',90)
def rack(n):
 start('dock-'+str(n),832+87*(n-3),(.75,-1.45,.59),(0,0,257+25*(n-3)))
 depth=228+(n-3)*65
 front=-depth/2
 for x in [-108,108]:
  for y in [front+23,-front-23]:c('Foot',x,y,3,10,6,'rubber')
 b('Plinth',0,0,12,269,depth,12,12,'ink')
 b('Trim',0,0,19,268,depth-1,2,11,'orange')
 s=brick(270,depth,74,12).cut(brick(261,depth-10,74,9).translate((0,0,-5)))
 solid('Housing',s.translate((0,0,57)),'case')
 for i in range(n):
  y=front+49+65*i;z=96+i*51
  if i:b('Stair',0,y+19,94+25.5*i,254,64,51*i,6,'case')
  for d in [-1,1]:
   if d==1:
    a=brick(252,10,30,3).cut(brick(26,15,34,0).translate((68,0,0)))
    solid('ReceiverChannel',a.translate((0,y+9,z+13)),'ink')
   else:b('Guide',0,y+d*9,z+13,252,10,30,3,'ink')
   if d==-1:b('Lip',0,y+d*9,z+28.6,251,9,1.2,3,'gray')
  b('Rest',0,y,z-1,245,8,2,.5,'rubber')
  first=len(items['objects'])
  clipboard(i,y,z)
  for obj in items['objects'][first:]:obj['card']=i
  b('RFID2',68,y+9,z+25,24,8,48,1,'white')
  b('NanoC6',-58,y+33,z+5,12,23.5,9.5,1,'blue')
  txt('0'+str(i+1),119,y-9,z+29.4,4,'white')
 first=len(items['objects'])
 screen(-29,front-.5,56,139,47.74,[(f'0{j+1}    '+v,None) for j,v in enumerate(['HOLD 14283','JOB 14284','JOB 14285','JOB 14286','JOB 14282'][:n])])
 for obj in items['objects'][first+2:]:obj['display']=True
 txt('OpenFACT',83,front-.7,68,9,'white',90)
 port(68,front-.6,45,15,7.6);port(94,front-.6,45,10,4.8)
 b('LED',109,front-1,45,3,3,1,1,'amber',90)
 save()

for n in [3,5]:rack(n)
