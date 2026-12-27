# Bench driver for WS1850S, one ISO 14443-A tag per bay.
# Read only public identification frames. No card memory operations.
import time

def read(ch, reg):
    data=bytearray(1)
    ch.writeto_then_readfrom(0x28,bytes([reg]),data)
    return data[0]

def put(ch,reg,value):
    ch.writeto(0x28,bytes([reg,value]))

def probe(ch):
    for _ in range(3):
        try:
            if read(ch,0x37)==0x15:
                return
        except OSError:
            pass
        time.sleep(.001)
    raise OSError('No WS1850S version 15')

def field(ch,on):
    put(ch,20,(read(ch,20)&252) | (3 if on else 0))

def initialise(ch):
    probe(ch)
    put(ch,1,15)
    time.sleep(.05)
    field(ch,False)
    for reg,val in ((0x2a,128),(0x2b,169),(0x2c,3),(0x2d,232),
                    (0x11,61),(0x12,0),(0x13,0),(0x15,64)):
        put(ch,reg,val)

def exchange(ch,packet,bits=0):
    for r,v in ((1,0),(4,127),(10,128)):
        put(ch,r,v)
    for v in packet:
        put(ch,9,v)
    put(ch,13,bits)
    put(ch,1,12)
    put(ch,13,128|bits)
    for _ in range(100):
        flags=read(ch,4)
        if flags & 0x22:
            if read(ch,6)&0xdf or read(ch,12)&7:
                raise ValueError('RF error')
            size=read(ch,10)&127
            if size>16:
                raise ValueError('Bad length')
            return bytes([read(ch,9) for _ in range(size)])
        if flags&1:
            return b''
        time.sleep(.001)
    raise OSError('No timer response')

def crc_a(data):
    crc=0x6363
    for v in data:
        crc ^= v
        for _ in range(8):
            crc=(crc>>1) ^ (0x8408 if crc&1 else 0)
    return bytes([crc&255,crc>>8])

def identify(ch):
    probe(ch)
    try:
        field(ch,True)
        time.sleep(.008)
        reply=exchange(ch,[0x26],7)
        if not reply:
            return 'EMPTY'
        if len(reply)!=2:
            return 'CHECK'
        uid=''
        for level in (0x93,0x95,0x97):
            block=exchange(ch,[level,32])
            if len(block)!=5 or block[0]^block[1]^block[2]^block[3]^block[4]:
                return 'CHECK'
            select=bytes([level,112])+block
            sak=exchange(ch,select+crc_a(select))
            if len(sak)!=3 or crc_a(sak[:1])!=sak[1:]:
                return 'CHECK'
            more=bool(sak[0]&4)
            if (more and (level==0x97 or block[0]!=136)) or (level==0x93 and not more and block[0]==136):
                return 'CHECK'
            for octet in block[1 if more else 0:4]:
                uid+='%02X'%octet
            if not more:
                return uid
        return 'CHECK'
    finally:
        field(ch,False)

