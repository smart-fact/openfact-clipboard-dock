from display import core, snapshot, render, Panel
from unittest.mock import Mock

for size in (3,5):
    core.start(size)
    def send(bay,value,t=0):
        data = f'D1 {bay} {value}'.encode()
        return core.ingest(data,len(data),t)
    def rows(t=0):
        return snapshot(size,t)
    assert rows()==('OFFLINE',)*size
    assert not send(size+1,'NONE') and not send(0,'NONE')
    for bad in ['','bad','01234','01020304\0','0102030Z','NONE ']:
        assert not send(1,bad)
    assert send(1,'01020305') and rows()[0]=='HOLD 14283'
    assert send(size,'01020305') and rows()[-1]==rows()[0]=='CHECK BOTH'
    assert send(1,'NONE') and rows()[0]=='NO TAG' and rows()[-1]=='HOLD 14283'
    assert send(2,'FAULT') and rows()[1]=='READER FAULT'
    assert send(2,'CHECK') and rows()[1]=='CHECK TAG'
    assert send(2,'F1234567') and rows()[1]=='UNPAIRED'
    assert rows(4999)[-1]=='HOLD 14283' and rows(5000)==('OFFLINE',)*size
    assert send(1,'01020305',0xfffffff0) and rows(12)[0]=='HOLD 14283'
    assert rows(5010)[0]=='OFFLINE'
    img=render(rows(5010))
    assert img.size==(800,480)
    epd=Mock(width=800,height=480)
    epd.init.return_value=epd.init_part.return_value=0
    panel=Panel(epd)
    for _ in range(11): panel.show(img)
    panel.close()
    assert epd.display.call_count==2 and epd.display_Partial.call_count==9
    assert epd.sleep.call_count==2
    print(size,'bays passed')
