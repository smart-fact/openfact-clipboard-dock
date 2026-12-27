import sys
sys.path.insert(0,'sim')
sys.path.insert(0,'pico/lib')
print(sys.implementation)
import busio,chainrgb,panel,screens,station
c=chainrgb.Chain()
c.start()
c.ask(253,b'',255)
c.port.bad=True
try:
    c.ask(251)
    raise AssertionError('bad checksum accepted')
except OSError:pass
c.port.bad=False
print('PASS UART fragmentation, unsolicited FC, enumeration, readback, heartbeat and bad checksum timeout')
bus=busio.I2C(17,16,100000)
r=station.Readers(bus)
d=station.Dock()
def four():
    return [([38],[4,0]),([147,32],[1,2,3,4,4]),([147,112],[8,182,221])]
def seven():
    return [([38],[68,0]),([147,32],[136,4,2,3,141]),([147,112],[4,218,23]),([149,32],[4,5,6,7,0]),([149,112],[0,254,81])]
def sweep(t,tags):
    bus.tags=tags
    for j in range(3):
        d.update(j,r.sample(j),t)
    d.reconcile(t)
    d.poll(t)
    assert not bus.lock and all(x[20]&3==0 for x in bus.reg)
def held():
    f=four()
    f[1][1][3:]=[5,5]
    return f
for t in (1,1.25):
    sweep(t,[four(),held(),seven()])
assert d.rows[0][1]=='LOOKUP'
c.draw(screens.matrix(d.rows,-1,2))
d.poll(2)
assert d.rows==[('14282','READY'),('14283','HOLD'),('-----','UNPAIRED')]
assert d.reports()[1]==b'D1 2 01020305'
base=screens.render(d.rows,-1)
focus=screens.render(d.rows,1)
assert len(base)==len(focus)==4736 and base!=focus
for j in (-1,0,1,2):
    c.draw(screens.matrix(d.rows,j,3))
assert c.port.frames[-4][:2]==b'\xe0\x07'
d.poll(10)
assert d.focus==-1
print('PASS three lanes, 4/7 byte UID, READY/HOLD/UNPAIRED, focus, return, D1')
sweep(11,[four(),four(),[]])
sweep(11.3,[four(),four(),[]])
assert d.keys==['CHECK','CHECK','EMPTY']
bus.missing=1
sweep(12,[four(),[],[]])
assert d.keys[1]=='FAULT'
bus.missing=-1
sweep(14,[[],[],[]])
assert d.keys==['EMPTY']*3
print('PASS duplicate, missing reader, recovery and removal')
class Net:
    reply=None
    def query(self,token,key):
        self.token=token
    def receive(self):
        return self.reply
d=station.Dock(Net())
sweep(15,[four(),[],[]])
sweep(16,[four(),[],[]])
d.poll(20)
assert d.rows[0][1]=='OFFLINE'
d.lookup(0,21)
d.net.reply=('1',('14282','READY'))
d.poll(22)
assert d.pending[0]
d.net.reply=('2',('14282','HOLD'))
d.poll(23)
assert d.rows[0][1]=='HOLD'
print('PASS network timeout, stale reply ignored and current reply applied')
d.net.reply=None
d.poll(33)
assert d.pending[0] and d.rows[0][1]=='HOLD'
d.poll(36)
assert not d.pending[0] and d.rows[0][1]=='HOLD'
d.poll(46)
d.net.reply=(d.net.token,('14282','READY'))
d.poll(47)
assert d.rows[0][1]=='READY'
d.poll(57)
assert d.pending[0] and d.rows[0][1]=='READY'
d.net.reply=(d.net.token,('14282','READY'))
d.poll(60)
assert d.rows[0][1]=='OFFLINE'
d.poll(70)
d.net.reply=(d.net.token,('14282','READY'))
d.poll(71)
d.poll(85)
assert d.rows[0][1]=='OFFLINE'
d.tags[0]='EMPTY'
d.reconcile(86)
d.poll(105)
assert d.rows[0][1]=='EMPTY' and not d.pending[0]
print('PASS held while offline, periodic lookup, late ready refused, expiry and removal')
p=panel.Panel()
for frame in (base,focus,base,focus,base,focus):
    p.show(frame,lambda:None)
assert sum(x[0]==38 for x in busio.packets)==2
p.sleep()
busio.respond=False
try:
    p.show(base,lambda:None)
    raise AssertionError('missing BUSY')
except RuntimeError:pass
print('PASS e-paper full, four partial, maintenance full, sleep and missing BUSY')
