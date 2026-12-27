# Five columns, low bit at the top.
ABC='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ- '
GLYPHS=[bytes.fromhex(s) for s in '''
3e5149453e 00427f4000 4261514946 2141454b31 1814127f10 2745454539 3c4a494930 0171090503 3649494936 064949291e
7e1111117e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901 3e41415172 7f0808087f 00417f4100 2040413f01
7f08142241 7f40404040 7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946 4649494931 01017f0101
3f4040403f 1f2040201f 7f2018207f 6314081463 0304780403 6151494543 0808080808 0000000000
'''.split()]

def render(rows,focus):
    buf=bytearray(b'\xff'*4736)
    def rect(x,y,w,h):
        for col in range(x,x+w):
            p=(295-col)*16
            for bit in range(y,y+h):
                buf[p+bit//8]&=~(128>>(bit%8))
    def text(x,y,s,size):
        for letter in s:
            for i,b in enumerate(GLYPHS[ABC.index(letter)]):
                for j in range(7):
                    if b&(1<<j):
                        rect(x+i*size,y+j*size,size,size)
            x+=6*size
    if focus<0:
        for i,(job,status) in enumerate(rows):
            y=i*43
            if i:
                rect(0,y-1,296,1)
            text(7,y+10,str(i+1),3)
            rect(31,y+4,2,33)
            text(42,y+10,job,3)
            text(292-12*len(status),y+14,status,2)
    else:
        job,status=rows[focus]
        text(7,6,'BAY 0'+str(focus+1),2)
        text(129,6,'CLIPBOARD DOCK',2)
        rect(0,26,296,2)
        text(7,39,'JOB '+job if job!='-----' else 'NO JOB',5)
        text(7,91,status,4)
    return buf

COLOURS={'READY':0x07e0,'CHECK':0xfca0,'HOLD':0xf800,'FAULT':0xf800,
         'EMPTY':0,'UNPAIRED':0xfca0,'OFFLINE':0x045f,'LOOKUP':0x045f}

def matrix(rows,focus,phase):
    pixels=[0]*64
    for j,(_,s) in enumerate(rows):
        c=COLOURS[s]
        for k in range(16):
            if s!='LOOKUP' or (k-phase)%8<2:
                pixels[24*j+k]=c
    if focus>=0:
        s=rows[focus][1]
        for i in range(64):
            x,y=i%8,i//8
            if s=='READY':
                on=(x<=2 and y==4+x) or (x>=2 and y==8-x)
            elif s in ('HOLD','FAULT'):
                on=x==y or x+y==7
            else:
                on=x in (3,4) and y in (0,1,2,3,4,6)
            pixels[i]=COLOURS[s] if on else 0
    return pixels
