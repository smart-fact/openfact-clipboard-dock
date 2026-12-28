"""The dock while a server decides. display.py starts this when it is given --server.

The bays are read as display.py reads them, from D1 messages. A bay with a tag shows its job and what the server
says about it. Every other bay shows what it shows without a server.
"""
import json
import os
import signal
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from bays import MISSING, Bays
from connect import Asker, connection, cut, join
from PIL import Image, ImageDraw

SAYS = {'OFFLINE': 'OFFLINE', 'NO TAG': 'NONE', 'READER FAULT': 'FAULT', 'CHECK TAG': 'CHECK', 'CHECK BOTH': 'BOTH'}
WORDS = {'station.fault': 'The reader of this bay reports a fault', 'station.cleared': 'The reader of this bay works again'}
FOOT = 'No tag does not confirm an empty bay    /    Without power this screen keeps its last picture'


def blank(count, words):
    """What the display shows before the program knows anything, and after it has ended."""
    return {'name': 'Clipboard dock', 'connection': words, 'state': None, 'fingerprint': None, 'waiting': 0, 'refused': 0,
            'bays': [{'bay': bay, 'status': 'NOT CONFIRMED', 'name': '', 'words': words.capitalize(), 'answer': None, 'confirmed': False, 'job': None}
                     for bay in range(1, count + 1)]}


def look(station, asker, count, rows, tags):
    state, place = station.state(), station.state()['place']
    bays = [{'bay': bay, 'status': rows[bay - 1], 'name': '', 'words': '', 'answer': None, 'confirmed': False, 'job': None} if rows[bay - 1] in SAYS
            else {'bay': bay, **asker.shown(tags[bay], bay)} for bay in range(1, count + 1)]
    return {'name': f'{place["bench"]}  {place["site"]}' if place else (state['station'] or {}).get('name', 'Clipboard dock'),
            'connection': connection(state), **{k: state[k] for k in ('state', 'fingerprint', 'waiting', 'refused')}, 'bays': bays}


def render(view, font):
    img = Image.new('1', (800, 480), 1)
    pen = ImageDraw.Draw(img)

    def label(x, y, text, size, room=None, colour=0, anchor='lm', behind=None):
        f = font(size)
        text = cut(text, room, f.getlength) if room is not None else text
        if behind is not None and text:
            a, b, c, d = pen.textbbox((x, y), text, font=f, anchor=anchor)
            pen.rectangle((a - 8, b - 6, c + 8, d + 6), fill=behind)
        pen.text((x, y), text, font=f, fill=colour, anchor=anchor)

    label(778, 35, view['connection'], 20, anchor='rm')
    label(22, 35, view['name'], 32, 778 - 22 - 24 - font(20).getlength(view['connection']))
    if view['state'] == 'waiting':
        label(400, 190, 'Waiting for approval', 44, anchor='mm')
        label(400, 270, view['fingerprint'], 56, anchor='mm')
        label(400, 345, 'Compare this with the fingerprint at the server,', 22, anchor='mm')
        label(400, 377, 'and approve this station there.', 22, anchor='mm')
        return img
    count = len(view['bays'])
    h, five = 375 // count, count == 5
    for i, bay in enumerate(view['bays']):
        y, status = 70 + i * h, bay['status']
        middle, unsure = y + h // 2, status == 'NOT CONFIRMED'
        ink = int(status.startswith(('HOLD', 'CHECK', 'READER')))
        pen.rectangle((0, y, 799, y + h - 1), fill=1 - ink, outline=0)
        if unsure:  # hatched, where HOLD is black
            for x in range(-h, 800, 14):
                pen.line((max(x, 0), y + h - 1 - max(-x, 0), min(x + h - 1, 799), y + max(x + h - 1 - 799, 0)), fill=0, width=2)
            pen.rectangle((0, y, 799, y + h - 1), outline=0)
        behind = 1 if unsure else None
        size = (28 if five else 34) if unsure else 38 if five else 46
        label(24, middle, f'BAY  {bay["bay"]:02}', 24, colour=ink, behind=behind)
        label(770, middle, status, size, colour=ink, anchor='rm', behind=behind)
        room = 770 - font(size).getlength(status) - 24 - 150
        if status == 'HOLD' and not bay['confirmed']:  # a hold that could not be confirmed since
            small, left = 16 if five else 20, 770 - font(size).getlength(status) - 28
            label(left, middle, 'NOT CONFIRMED', small, anchor='rm', behind=1)
            room = left - font(small).getlength('NOT CONFIRMED') - 32 - 150
        if bay['name']:
            up = 14 if five else 20
            label(150, middle - up, bay['name'], 24 if five else 32, room, ink, behind=behind)
            label(150, middle + up, bay['words'], 16 if five else 19, room, ink, behind=behind)
    label(22, 462, FOOT, 16)
    return img


def main(args, core, snapshot, font, panel):
    count, stop = args.bays, threading.Event()

    def paint(view):
        img = render(view, font)
        img.save('dock.new.png')
        os.replace('dock.new.png', 'dock.png')
        if panel:
            panel.show(img)

    if args.refused or args.clear_refused:
        join(args, 'clipboard-dock', 'Clipboard dock')
    def say(line):  # each change and each event, a line of JSON for whoever follows the program
        print(json.dumps(line, ensure_ascii=False), flush=True)

    paint(blank(count, 'STARTING'))  # whatever an earlier run left on the display is gone first
    try:
        station = join(args, 'clipboard-dock', 'Clipboard dock')
    except SystemExit:
        paint(blank(count, 'STOPPED'))
        raise
    asker, tags = Asker(station), {}
    where = args.store / 'bays.json'

    def record(type, bay, tag):
        from client import StationError
        try:
            event = station.record(type, code=tag and {'kind': 'tag', 'value': tag}, bay=bay, data={'words': WORDS[type]} if type in WORDS else None)
            say({'recorded': event})
            return True
        except StationError:
            return False  # the display says why, and it is tried again

    def save(kept):
        new = where.with_suffix('.new')
        with new.open('w') as f:
            json.dump(kept, f)
            f.flush()
            os.fsync(f.fileno())
        new.replace(where)

    try:
        kept = json.loads(where.read_text())
    except (OSError, ValueError):
        kept = None
    bays = Bays(count, record, lambda tag, bay: asker.ask({'kind': 'tag', 'value': tag}, bay), asker.clear, kept, save)
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: stop.set())
    station.start()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock, ThreadPoolExecutor(1) as pool:
        # A station signature authenticates this process, not a remote D1 reader.
        sock.bind(('127.0.0.1', 47832))
        sock.settimeout(.2)
        said = drawn = future = None
        due = 0
        try:
            while not stop.is_set():
                try:
                    data = sock.recv(64)
                    if core.ingest(data, len(data), int(time.monotonic() * 1000)):
                        bay, value = data.decode().split(' ')[1:]
                        tags[int(bay)] = value
                except socket.timeout:
                    pass
                now = time.monotonic()
                rows = snapshot(count, int(now * 1000))
                if station.state()['state'] == 'active':
                    bays.see({bay: SAYS.get(rows[bay - 1]) or tags[bay] for bay in range(1, count + 1)}, now)
                view = look(station, asker, count, rows, tags)
                if future and future.done():
                    future.result()
                    future = None
                    due = now + (2 if panel else .5)
                if view != said:
                    say(view)
                    said = view
                draw = {**view, 'waiting': None}  # the count is drawn only as part of `connection`
                if draw != drawn and not future and now >= due:
                    future = pool.submit(paint, view)
                    drawn = draw
        except KeyboardInterrupt:
            pass
        finally:  # an ended program knows nothing, and its last picture may stay for days
            if future:
                future.result()
            paint(blank(count, 'STOPPED'))
            station.close()
