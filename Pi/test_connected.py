"""Runs display.py --server as it runs on a bench, with D1 messages, against a small server here.

Needs dock.so and the package cryptography. PICTURES names a folder to keep pictures of the display in.
"""
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
import connected
from connect import cut
from display import font
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent


def moment(seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


class Server(ThreadingHTTPServer):
    """answers is {tag: (answer, words)}. down cuts every connection."""

    def __init__(self):
        super().__init__(('127.0.0.1', 0), Calls)
        self.state, self.answers, self.events, self.refuse, self.down, self.lasts = 'waiting', {}, {}, False, False, 6
        self.url = f'http://127.0.0.1:{self.server_port}'
        threading.Thread(target=self.serve_forever, daemon=True).start()


class Calls(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        s, what = self.server, self.path.removeprefix('/api/stations/v1')
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or 'null')
        if s.down:
            return self.connection.shutdown(socket.SHUT_RDWR)
        status = 200
        if what == '/enrol':
            import base64
            id = hashlib.sha256(base64.b64decode(body['public_key'])).hexdigest()[:16]
            status, answer = 202, {'state': 'waiting', 'fingerprint': ' '.join(id[i:i + 4] for i in (0, 4, 8, 12)), 'station': {'id': 'st-1', 'name': body['name']}}
        elif what == '/me':
            answer = {'state': s.state, 'station': {'id': 'st-1', 'name': 'Dock'}, 'place': {'site': 'Unit 4', 'bench': 'CUT-01'}, 'heartbeat_seconds': 5,
                      'offers': ['status'], 'send_again_after': None, 'server_time': moment()}
        elif what == '/events':
            s.events.update({e['id']: e for e in body['events']})
            result = ('refused', 'job_unknown', 'No job has this tag.') if s.refuse else ('accepted', None, None)
            answer = {'results': [{'id': e['id'], 'result': result[0], 'code': result[1], 'words': result[2]} for e in body['events']], 'server_time': moment()}
        else:
            value, words = s.answers.get(body['code']['value'], ('unknown', 'No job has this code.'))
            answer = {'id': 'an-1', 'answer': value, 'words': words, 'job': None if value == 'unknown' else {'label': 'Job 1428' + str(int(body['code']['value'][-1]) - 2), 'lines': []},
                      'as_of': moment(), 'valid_until': moment(s.lasts), 'ask_again_seconds': 5}
        answer = json.dumps(answer).encode()
        self.send_response(status)
        self.send_header('Content-Length', str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    do_POST = do_GET


class Dock:
    """The program as its own process, and the readers beside it."""

    def __init__(self, folder, server, *more):
        self.folder, self.lines, self.rack = folder, [], {}
        self.process = subprocess.Popen([sys.executable, HERE / 'display.py', '--bays', '3', '--server', server, '--store', folder / 'store', *more],
                                        cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.output = threading.Thread(target=lambda: self.lines.extend(map(json.loads, self.process.stdout)), daemon=True)
        self.output.start()
        threading.Thread(target=self.readers, daemon=True).start()

    def readers(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            while self.process.poll() is None:
                for bay, value in list(self.rack.items()):
                    sock.sendto(f'D1 {bay} {value}'.encode(), ('127.0.0.1', 47832))
                time.sleep(.25)

    @property
    def views(self):
        return [line for line in list(self.lines) if 'bays' in line]

    @property
    def recorded(self):
        return [(line['recorded']['type'], line['recorded']['bay'], (line['recorded']['code'] or {}).get('value')) for line in list(self.lines) if 'recorded' in line]

    def statuses(self):
        return [bay['status'] for bay in self.views[-1]['bays']] if self.views else []

    def end(self, how=signal.SIGTERM):
        self.process.send_signal(how)
        self.process.wait(20)
        self.output.join(timeout=2)
        self.process.stdout.close()
        self.process.stderr.close()


class ConnectedDock(unittest.TestCase):
    def test_no_lan_input_for_connected_stations(self):
        result = subprocess.run([sys.executable, HERE / 'display.py', '--server', self.server.url, '--isolated-lan'],
                                cwd=self.folder, timeout=5, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('local reader input only', result.stderr)

    def setUp(self):
        self.folder, self.server = Path(tempfile.mkdtemp(prefix='of-dock-')), Server()
        self.server.answers = {'01020305': ('held', 'Inspection hold'), '01020306': ('ready', 'Cut the frame rails'), '01020307': ('elsewhere', 'Next at ASM-02')}
        self.docks = []
        self.addCleanup(shutil.rmtree, self.folder)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(lambda: [d.end(signal.SIGKILL) for d in self.docks if d.process.poll() is None])

    def dock(self, *more):
        self.docks.append(Dock(self.folder, self.server.url, *more))
        return self.docks[-1]

    def until(self, test, words, seconds=20):
        end = time.monotonic() + seconds
        while not test():
            self.assertLess(time.monotonic(), end, words)
            time.sleep(.05)

    def joined(self):
        self.server.state = 'active'
        dock = self.dock('--code', '7K3M-Q2X9-RT4V')
        self.until(lambda: dock.views and dock.views[-1]['state'] == 'active', 'the dock did not become active')
        return dock

    def picture(self, name):
        time.sleep(1.2)
        if os.environ.get('PICTURES'):
            shutil.copy(self.folder / 'dock.png', Path(os.environ['PICTURES']) / f'dock-display-{name}.png')

    def test_from_the_code_to_a_lost_connection(self):
        dock = self.dock('--code', '7K3M-Q2X9-RT4V')
        self.until(lambda: dock.views and dock.views[-1]['state'] == 'waiting', 'the dock does not wait for approval')
        dock.rack = {1: '01020305', 2: '01020306', 3: 'NONE'}
        self.picture('waiting')
        self.assertEqual(dock.recorded, [])  # nothing before it was approved
        self.server.state = 'active'
        self.until(lambda: dock.statuses() == ['HOLD', 'READY', 'NO TAG'], 'the two answers are not shown')
        self.assertEqual([b['name'] for b in dock.views[-1]['bays']], ['Job 14283', 'Job 14284', ''])
        self.assertEqual(dock.views[-1]['name'], 'CUT-01  Unit 4')
        self.until(lambda: len(self.server.events) == 2, 'the two tags were not recorded')
        self.picture('held-and-ready')
        self.server.answers['01020306'] = ('held', 'Stopped by the planner')
        self.until(lambda: dock.statuses()[1] == 'HOLD', 'a new hold does not come')
        self.server.answers['01020306'] = ('ready', 'Cut the frame rails')
        self.until(lambda: dock.statuses()[1] == 'READY', 'the hold does not go')
        self.server.down = True
        self.until(lambda: dock.statuses()[:2] == ['HOLD', 'NOT CONFIRMED'] and not dock.views[-1]['bays'][0]['confirmed'], 'answers that ran out still look confirmed')
        self.assertRegex(dock.views[-1]['bays'][0]['words'], r'^Inspection hold\. Last answer at \d\d:\d\d\.$')  # still a hold
        self.assertRegex(dock.views[-1]['bays'][1]['words'], r'^Last answer at \d\d:\d\d: ready\. ')
        self.until(lambda: dock.views[-1]['connection'].startswith('NO ANSWER'), 'the lost connection is not shown')
        dock.rack[3] = '01020307'
        self.until(lambda: dock.views[-1]['connection'] == 'NO ANSWER  1 TO SEND', 'the event that waits is not shown')
        self.picture('no-answer')
        dock.end()
        # The picture that stays says nothing that nobody knows any more.
        self.assertIsNone(ImageChops.difference(Image.open(self.folder / 'dock.png').convert('L'), connected.render(connected.blank(3, 'STOPPED'), font).convert('L')).getbbox())

        # A new start without the server: never READY, nothing presented twice, and what waited is sent when it is back.
        again = self.dock()
        again.rack = dict(dock.rack)
        self.until(lambda: again.statuses() == ['NOT CONFIRMED'] * 3, 'the bays are not shown as not confirmed')
        time.sleep(1.5)
        self.assertFalse([v for v in again.views if any(b['status'] == 'READY' or b['confirmed'] for b in v['bays'])])
        self.server.down = False
        self.until(lambda: again.statuses() == ['HOLD', 'READY', 'ELSEWHERE'], 'the answers do not come back', 40)
        self.until(lambda: len(self.server.events) == 3, 'the event that waited was not sent', 40)
        self.assertEqual(again.recorded, [])
        self.assertEqual([e['number'] for e in self.server.events.values()], [1, 2, 3])
        again.rack = {1: '01020306', 2: '01020306'}
        self.until(lambda: again.statuses() == ['CHECK BOTH', 'CHECK BOTH', 'OFFLINE'], 'bays without a server look different')
        self.picture('one-tag-in-two-bays')
        self.assertEqual(again.recorded, [])

    def test_a_killed_program_starts_again_without_ready(self):
        dock = self.joined()
        dock.rack = {2: '01020306'}
        self.until(lambda: dock.statuses()[1:2] == ['READY'], 'READY is not shown')
        dock.end(signal.SIGKILL)
        self.server.down = True
        again = self.dock()
        self.until(lambda: again.views, 'the dock does not start')
        time.sleep(1)
        self.assertEqual(again.statuses(), ['OFFLINE'] * 3)

    def test_a_fault_and_a_recovery(self):
        dock = self.joined()
        dock.rack = {1: 'FAULT'}
        self.until(lambda: dock.recorded == [('station.fault', 1, None)] and dock.statuses()[0] == 'READER FAULT', 'the fault was not recorded')
        dock.rack = {1: 'NONE'}
        self.until(lambda: dock.recorded == [('station.fault', 1, None), ('station.cleared', 1, None)], 'the recovery was not recorded')

    def test_refused_events_are_listed_and_cleared(self):
        self.server.refuse = True
        dock = self.joined()
        dock.rack = {1: '01020306'}
        self.until(lambda: dock.views[-1]['connection'] == 'CONNECTED  1 REFUSED', 'the refused event is not shown')

        def run(*more):
            return subprocess.run([sys.executable, HERE / 'display.py', '--server', self.server.url, '--store', self.folder / 'store', *more], cwd=self.folder, capture_output=True, text=True)
        held = run('--refused')
        self.assertEqual((held.returncode, held.stderr), (1, 'This station is already open in another program.\n'))
        dock.end()
        self.assertRegex(run('--clear-refused').stdout, r'job\.presented  01020306  .*No job has this tag\.')
        self.assertEqual(run('--refused').stdout, '')

    def test_without_a_code_the_program_says_what_it_needs(self):
        dock = self.dock()
        dock.process.wait(20)
        self.assertIn('add --code', dock.process.stderr.read())
        dock.end()

    def test_a_revoked_dock_says_so(self):
        dock = self.joined()
        dock.rack = {1: '01020306'}
        self.until(lambda: dock.statuses()[:1] == ['READY'], 'READY is not shown')
        self.server.state = 'revoked'
        self.until(lambda: dock.views[-1]['connection'] == 'REVOKED' and dock.statuses()[0] == 'NOT CONFIRMED', 'the revocation is not shown')

    def test_long_words_never_reach_the_status(self):
        def drawn(bays, confirmed, name, words):
            return connected.render({'name': 'CUT-01', 'connection': 'CONNECTED', 'state': 'active', 'fingerprint': '', 'bays': [
                {'bay': b + 1, 'status': ('HOLD', 'NOT CONFIRMED', 'READY')[b % 3], 'confirmed': confirmed, 'name': name, 'words': words} for b in range(bays)]}, font)
        for bays, confirmed in ((3, True), (3, False), (5, True), (5, False)):
            for i, status in enumerate(('HOLD', 'NOT CONFIRMED', 'READY')):
                size = (28 if bays == 5 else 34) if i == 1 else 38 if bays == 5 else 46
                h, left = 375 // bays, 770 - int(font(size).getlength(status)) - 10
                if i == 0 and not confirmed:  # NOT CONFIRMED stands beside it
                    left -= int(font(16 if bays == 5 else 20).getlength('NOT CONFIRMED')) + 28
                box = (left, 70 + i * h, 800, 70 + i * h + h)
                short, long = (drawn(bays, confirmed, *words).crop(box).convert('L') for words in (('Job', 'x'), ('W' * 200, 'Cut the frame rails and check. ' * 7)))
                self.assertIsNone(ImageChops.difference(short, long).getbbox(), (bays, confirmed, status))

    def test_cut(self):
        self.assertEqual([cut('Cut the frame rails', n) for n in (40, 16, 14, 0)], ['Cut the frame rails', 'Cut the frame…', 'Cut the frame…', ''])
        self.assertEqual(cut('ready. Cut the frame rails', 8), 'ready…')
        self.assertEqual(cut('Last answer at 21:24: ready. Cut the frame rails', 29), 'Last answer at 21:24: ready…')  # the room ends at a space


if __name__ == '__main__':
    unittest.main(warnings='ignore')
