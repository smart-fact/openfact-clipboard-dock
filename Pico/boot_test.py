# Exercise actual code.py under the Unix CircuitPython port with simulated time.
import sys
sys.path.insert(0,'sim')
sys.path.insert(0,'pico/lib')
import busio
class Stop(Exception): pass
class Clock:
    now=0
    def monotonic(self):return self.now
    def sleep(self,dt):
        self.now+=dt
        if self.now>39:
            raise Stop()
clock=Clock()
sys.modules['time']=clock
class Feed(busio.I2C):
    def writeto(self,a,b):
        if a==112 and b[0]==1 and 1<clock.now<12:
            self.tags[0]=[([38],[4,0]),([147,32],[1,2,3,4,4]),([147,112],[8,182,221])]
        super().writeto(a,b)
busio.I2C=Feed
try:
    exec(open('pico/code.py').read(),{})
except Stop:
    frames=[p[1] for p in busio.packets if p[0]==36]
    import screens
    rows=[('14282','READY'),('-----','EMPTY'),('-----','EMPTY')]
    assert screens.render(rows,0) in frames
    assert screens.render(rows,-1) in frames
    assert frames[0]==frames[-1] and busio.packets[-1][0]==16
    print('PASS code.py boot, insertion, job detail, overview, removal, sleep')
