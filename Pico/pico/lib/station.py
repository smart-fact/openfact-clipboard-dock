import reader
from jobs import JOBS

def visit(bus,i,init):
    if not bus.try_lock():
        raise OSError('I2C busy')
    try:
        bus.writeto(112,bytes([1<<i]))
        if init:
            reader.initialise(bus)
        return reader.identify(bus)
    finally:
        try:
            bus.writeto(112,b'\0')
        finally:
            bus.unlock()

class Readers:
    def __init__(self,bus):
        self.bus=bus
        self.ready=[False]*3

    def sample(self,i):
        try:
            result=visit(self.bus,i,not self.ready[i])
            self.ready[i]=True
            return result
        except OSError:
            self.ready[i]=False
            return 'FAULT'
        except ValueError:
            return 'CHECK'

class Dock:
    def __init__(self,net=None):
        self.net=net
        self.last=['EMPTY']*3
        self.tags=['EMPTY']*3
        self.seen=[0]*3
        self.keys=[None]*3
        self.rows=[('-----','EMPTY')]*3
        self.pending=[None]*3
        self.recheck=[None]*3
        self.until=0
        self.focus=-1
        self.seq=0

    def update(self,i,raw,t):
        if raw=='EMPTY':
            if t-self.seen[i]>=1.2:
                self.tags[i]='EMPTY'
        else:
            self.seen[i]=t
            if raw in ('FAULT','CHECK') or raw==self.last[i]:
                self.tags[i]=raw
            elif raw!=self.tags[i] and self.tags[i]!='EMPTY':
                self.tags[i]='CHECK'
        self.last[i]=raw

    def reconcile(self,t):
        for i,uid in enumerate(self.tags):
            key=uid
            if uid not in ('FAULT','EMPTY','CHECK') and self.tags.count(uid)>1:
                key='CHECK'
            if self.keys[i]==key:
                continue
            print('Bay',i+1,key if key in ('FAULT','EMPTY','CHECK') else 'PRESENT')
            self.keys[i]=key
            self.recheck[i]=None
            self.pending[i]=None
            self.focus=-1
            if key in ('FAULT','EMPTY','CHECK'):
                self.rows[i]=('-----',key)
            else:
                self.lookup(i,t)

    def lookup(self,i,t,refresh=False):
        self.seq+=1
        token=str(self.seq)
        if not refresh:
            self.rows[i]=('-----','LOOKUP')
        self.pending[i]=(token,t)
        if self.net:
            self.net.query(token,self.keys[i])

    def finish(self,i,row,t):
        self.pending[i]=None
        if self.net:
            self.recheck[i]=t+10
        if self.rows[i]==row:
            return
        self.rows[i]=row
        self.focus=i
        self.until=t+7
        print('Bay',i+1,row[1])

    def poll(self,t):
        if t>=self.until:
            self.focus=-1
        reply=self.net.receive() if self.net else None
        for i,p in enumerate(self.pending):
            if not p:
                if self.net and self.recheck[i] is not None and t>=self.recheck[i]:
                    # The answer is too old after a pause even if no query ran.
                    if t>=self.recheck[i]+3:
                        if self.rows[i][1]=='READY':
                            self.rows[i]=('-----','OFFLINE')
                        self.recheck[i]=None
                    self.lookup(i,t,True)
                continue
            token,started=p
            if self.net:
                expired=self.recheck[i] is not None and t>=self.recheck[i]+3
                if t-started>=3 or expired:
                    old=self.rows[i]
                    self.finish(i,old if old[1]=='HOLD' else ('-----','OFFLINE'),t)
                elif reply and reply[0]==token:
                    self.finish(i,reply[1],t)
            elif t-started>=0.65:
                self.finish(i,JOBS.get(self.keys[i],('-----','UNPAIRED')),t)
        if any(row[1]=='LOOKUP' for row in self.rows) or any(k in ('CHECK','FAULT') for k in self.keys):
            self.focus=-1

    def reports(self):
        return [('D1 %d %s'%(i+1,'NONE' if v=='EMPTY' else v)).encode()
                for i,v in enumerate(self.keys)]
