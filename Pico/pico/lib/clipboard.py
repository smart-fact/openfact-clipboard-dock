"""OpenFACT three-bay USB bench dock for Pico 2 W."""
import board,busio,os,time
from station import Dock,Readers
from chainrgb import Chain
from screens import matrix,render
from panel import Panel

def main():
    server=os.getenv('DOCK_SERVER')
    receiver=os.getenv('D1_RECEIVER')
    link=None
    if server or receiver:
        from link import Link
        link=Link(server,receiver)
    dock=Dock(link if server else None)
    readers=Readers(busio.I2C(board.GP17,board.GP16,frequency=100000))
    chain=Chain(os.getenv("OPENFACT_CARRIER") or "breadboard")
    panel=Panel()
    print('OpenFACT bench dock',server or 'local sample jobs')
    next_read=next_led=next_report=heartbeat=0
    connected=False
    index=0

    def service():
        nonlocal next_read,next_led,next_report,heartbeat,connected,index
        t=time.monotonic()
        if t>=next_read:
            raw=readers.sample(index)
            dock.update(index,raw,t)
            index=(index+1)%3
            if not index:
                dock.reconcile(t)
            next_read=t+.06
        dock.poll(t)
        if receiver and t>=next_report and None not in dock.keys:
            for msg in dock.reports():
                link.send(msg,receiver,47832)
            next_report=t+.5
        if t>=next_led:
            try:
                if not connected:
                    chain.start()
                    connected=True
                    heartbeat=t+2
                if t>=heartbeat:
                    chain.ask(0xfd,b'',255)
                    heartbeat=t+2
                chain.draw(matrix(dock.rows,dock.focus,int(t*9)))
                next_led=t+.09
            except OSError as error:
                print('Matrix:',error)
                connected=False
                next_led=t+4

    last=None
    refresh=0
    changed=0
    while True:
        service()
        t=time.monotonic()
        key=(tuple(dock.rows),dock.focus)
        if panel and t>=refresh and None not in dock.keys and not any(r[1]=='LOOKUP' for r in dock.rows):
            try:
                if key!=last:
                    panel.show(render(*key),service)
                    last=key
                    changed=time.monotonic()
                    refresh=changed+1.5
                    if key[1]>=0 and key[1]==dock.focus:
                        dock.until=changed+6
                elif panel.count and t-changed>25:
                    panel.sleep()
                    refresh=t+2
            except (RuntimeError,OSError) as error:
                print('Panel disabled until restart:',error)
                panel=None
        time.sleep(.01)
