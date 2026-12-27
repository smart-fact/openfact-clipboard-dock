"""OpenFACT dock test inserts. Dimensions in mm. Run with CadQuery 2.6.1."""
from pathlib import Path
import cadquery as cq
out=Path(__file__).resolve().parent
def box(w,l,h,x=0,y=0,z=0,r=0):
    b=cq.Workplane('XY').box(w,l,h,centered=(True,True,False))
    if r: b=b.edges('|Z').fillet(r)
    return b.translate((x,y,z))
def save(name,p):
    assert p.val().isValid() and len(p.solids().vals())==1
    for ext in ['step','stl']:
        cq.exporters.export(p,str(out/(name+'.'+ext)),tolerance=.03,angularTolerance=.1)
    bb=p.val().BoundingBox()
    print(name, *(round(a,2) for a in (bb.xlen,bb.ylen,bb.zlen)))
def reader(gap=.35,wall=1.6,skin=1.2,head=.5,lip=1.5):
    # Feed the closed tip along +Y. The Grove end remains exposed at -Y.
    w=24+2*gap
    length=48+wall
    base=skin+8+head
    top=base+lip+.8
    shell=box(w+2*wall,length,top,y=wall/2,r=1.4)
    section=[(-w/2,skin),(w/2,skin),(w/2,base),(w/2-lip,base+lip),
             (w/2-lip,top+1),(-w/2+lip,top+1),(-w/2+lip,base+lip),(-w/2,base)]
    slot=cq.Workplane('XZ',origin=(0,24,0)).polyline(section).close().extrude(50)
    return shell.cut(slot)
def phat(gap=.4,wall=1.8,face=1.6,depth=9.4,tabs=False):
    # Insert from rear. Only the ends of the board overlap the front lip.
    w,h=65+2*gap,30+2*gap
    W,H=w+2*wall,h+2*wall
    body=box(W,H,face+depth,r=2.5).cut(box(w,h,depth+1,z=face,r=.65))
    body=body.cut(box(61,h,face+2,z=-1,r=.6))
    if tabs:
        for sign in [-1,1]:
            a=sign*(W/2+4.5)
            ear=box(10,12,3.2,x=a,r=2)
            hole=cq.Workplane('XY').center(a,0).circle(1.75).extrude(5)
            body=body.union(ear.cut(hole))
    return body
if __name__=='__main__':
    save('RFID2-slide',reader())
    save('RFID2-loose',reader(gap=.55,head=.7))
    save('Inky-rear',phat())
    save('Inky-tabs',phat(tabs=True))
