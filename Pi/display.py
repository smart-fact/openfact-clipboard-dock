"""Raspberry Pi OS receiver. Only --panel touches SPI hardware."""
import argparse
import atexit
import ctypes as c
from pathlib import Path
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
import connect

core = c.CDLL(str(Path(__file__).resolve().with_name('dock.so')))
core.status_at.restype = c.c_char_p
core.status_at.argtypes = [c.c_int, c.c_uint32]
core.ingest.argtypes = [c.c_char_p, c.c_int, c.c_uint32]
core.start.restype = None

def snapshot(n, now):
    return tuple(core.status_at(i, now).decode() for i in range(n))

def font(size):
    path = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    if not Path(path).exists():
        path = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    return ImageFont.truetype(path,size)

def render(rows):
    img = Image.new('1', (800,480), 1)
    pen = ImageDraw.Draw(img)
    def label(x,y,s,size,colour=0,anchor='lm'):
        pen.text((x,y),s,font=font(size),fill=colour,anchor=anchor)
    label(22,35,'Clipboard dock',36)
    label(778,35,'OpenFACT  /  BENCH',20,anchor='rm')
    h = 375 // len(rows)
    for i,s in enumerate(rows):
        y = 70 + i*h
        alert = s.startswith(('HOLD','CHECK','READER'))
        ink = int(alert)
        pen.rectangle((0,y,799,y+h-1),fill=1-ink,outline=0)
        label(24,y+h//2,f'BAY  {i+1:02}',24,ink)
        label(770,y+h//2,s,38 if len(rows)==5 else 46,ink,'rm')
    label(22,462,'Test data only     /     No tag does not confirm an empty bay',17)
    return img

class Panel:
    def __init__(self, epd):
        self.epd = epd
        self.updates = 0
        atexit.register(self.close)

    def close(self):
        if self.updates:
            self.epd.sleep()
            self.updates = 0

    def show(self, img):
        e = self.epd
        if self.updates >= 10:
            self.close()
        if not self.updates:
            if e.init() != 0:
                raise RuntimeError('Display initialisation failed')
            self.updates = 1
            e.display(e.getbuffer(img))
        else:
            if self.updates == 1 and e.init_part() != 0:
                raise RuntimeError('Partial refresh unavailable')
            e.display_Partial(e.getbuffer(img),0,0,e.width,e.height)
            self.updates += 1

def paint(rows,panel):
    img = render(rows)
    img.save('dock.png')
    if panel:
        panel.show(img)

def main(given=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--bays',type=int,choices=(3,5),default=3)
    ap.add_argument('--isolated-lan', action='store_true',
                    help='Listen on all interfaces for unsigned D1 demo data on an isolated test LAN')
    group = ap.add_mutually_exclusive_group()
    group.add_argument('--demo',action='store_true')
    group.add_argument('--panel',action='store_true')
    connect.options(ap,'clipboard-dock')
    args = ap.parse_args(given)
    if args.server and args.isolated_lan:
        ap.error('Connected stations accept local reader input only. Run the isolated LAN demo without --server.')
    if args.demo and args.server:
        ap.error('--demo has no server')
    core.start(args.bays)
    if args.demo:
        for message in (b'D1 1 01020304',b'D1 2 01020305',b'D1 3 01020306',b'D1 4 NONE'):
            core.ingest(message,len(message),0)
        paint(snapshot(args.bays,0),None)
        return
    panel = None
    if args.panel:
        from waveshare_epd import epd7in5_V2
        panel = Panel(epd7in5_V2.EPD())
    if args.server:
        import connected
        return connected.main(args,core,snapshot,font,panel)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock, ThreadPoolExecutor(1) as pool:
        sock.bind(('' if args.isolated_lan else '127.0.0.1',47832))
        sock.settimeout(.2)
        previous = future = None
        due = 0
        while True:
            try:
                data = sock.recv(64)
                core.ingest(data,len(data),int(time.monotonic()*1000))
            except socket.timeout:
                pass
            now = time.monotonic()
            rows = snapshot(args.bays,int(now*1000))
            if future and future.done():
                future.result()
                future = None
                due = now + (2 if panel else .5)
            if rows != previous and not future and now >= due:
                print(rows,flush=True)
                future = pool.submit(paint,rows,panel)
                previous = rows

if __name__ == '__main__':
    main()
