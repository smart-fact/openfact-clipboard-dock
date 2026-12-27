"""Replay the upstream Waveshare driver's full refresh and compare wire packets."""
import sys,types,importlib
sys.path[:0]=['sim','pico/lib']
import time
time.sleep=lambda seconds:None
import panel,busio
p=panel.Panel()
base=bytes(4736)
other=bytes([170])*4736
p.show(base,lambda:None)
p.show(other,lambda:None)
p.sleep()
ref=types.ModuleType('vendor.epdconfig')
sys.modules['vendor.epdconfig']=ref
ref.RST_PIN,ref.DC_PIN,ref.BUSY_PIN,ref.CS_PIN=6,4,7,5
pins={}
packets=[]
def send(data):
    assert not pins[5]
    if pins[4]:
        packets[-1][1]+=bytes(data)
    else:
        packets.append([data[0],b''])
ref.module_init=lambda:0
ref.module_exit=lambda:None
ref.delay_ms=lambda ms:None
ref.digital_write=pins.__setitem__
ref.digital_read=lambda p:0
ref.spi_writebyte=ref.spi_writebyte2=send
driver=importlib.import_module('vendor.epd2in9_V2').EPD()
driver.init()
driver.display_Base(base)
driver.display_Partial(other)
driver.sleep()
assert packets==busio.packets
print('PASS all',len(packets),'command/data groups match Waveshare V2 init + base + partial + sleep. Timing and wiring untested.')
