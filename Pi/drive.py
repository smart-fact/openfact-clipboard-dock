"""The dock program as the station in the connection tests of openfact-core.

check.cjs starts this with the server's address and an empty folder; README.md has the whole command. It runs
display.py as it is, gives it D1 messages as the readers do, and reads what it prints. A board that is
presented again is put into another bay, because a tag that stays where it is is not presented twice.
"""
import json
import os
import queue
import socket
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
import display

server, folder = sys.argv[1], Path(sys.argv[2])
os.chdir(folder)
rack = json.loads(Path('rack.json').read_text()) if Path('rack.json').exists() else {}  # the boards stay when the program ends
here = rack.pop('here', None)
view, recorded, start, answers = {}, [], queue.Queue(), sys.stdout


class Printed:
    """What display.py prints, line by line."""
    rest = ''

    def write(self, text):
        global view
        *lines, self.rest = (self.rest + text).split('\n')
        for line in map(json.loads, filter(None, lines)):
            if 'recorded' in line:
                recorded.append(line['recorded'])
            else:
                view = line

    def flush(self):
        pass


def readers():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        while True:
            for bay in range(1, 6):
                sock.sendto(f'D1 {bay} {rack.get(str(bay), "NONE")}'.encode(), ('127.0.0.1', 47832))
            time.sleep(.2)


def until(test):
    for _ in range(100):
        if test():
            return {}
        time.sleep(.1)
    return {'error': 'the dock did not do it'}


def enrol(code):
    start.put(['--code', code])
    return until(lambda: view.get('state') == 'waiting')


def present(code, bay):
    global here, rack
    tag, before = code['value'], len(recorded)
    if bay is None:
        bay = here = here % 5 + 1 if here and here >= 3 and here < 5 else 3  # bays 3, 4 and 5 in turn
    rack = {**{b: t for b, t in rack.items() if t != tag}, str(bay): tag}
    Path('rack.json').write_text(json.dumps({**rack, 'here': here}))
    return until(lambda: any(e['code'] == code and e['bay'] == bay for e in recorded[before:]))


def look(bay):
    shown = (view.get('bays') or [{}] * 5)[(bay or here or 3) - 1]
    return {**{k: view.get(k) for k in ('state', 'fingerprint', 'waiting', 'refused')}, 'person': None,
            **{k: shown.get(k) for k in ('answer', 'job', 'confirmed', 'status')}}


def obey():
    for line in sys.stdin:
        asked = json.loads(line)
        do = asked.pop('do')
        can = {'enrol': enrol, 'present': present, 'look': look}.get(do)
        print(json.dumps(can(**asked) if can else {'cannot': 'this station cannot ' + do}), file=answers, flush=True)
    os._exit(0)


sys.stdout = Printed()
threading.Thread(target=readers, daemon=True).start()
threading.Thread(target=obey, daemon=True).start()
display.main(['--bays', '5', '--server', server, '--store', 'store', *([] if Path('store').exists() else start.get())])
