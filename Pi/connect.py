"""Connects a program on a Raspberry Pi to a server, and words what the server says for a small screen.

client.py speaks the protocol. The same file is in the clipboard dock and the box station. A program needs it
only when it is given --server.
"""
import re
import sys
import threading
import time
from pathlib import Path

ANSWERS = {'ready': 'READY', 'held': 'HOLD', 'elsewhere': 'ELSEWHERE', 'unknown': 'UNKNOWN', 'ambiguous': 'AMBIGUOUS'}


def options(parser, kind):
    group = parser.add_argument_group('connecting to a server')
    group.add_argument('--server', help='the address of the server, such as https://factory.example')
    group.add_argument('--code', help='the code made at the server for this station, needed once')
    group.add_argument('--store', type=Path, default=Path.home() / '.openfact' / kind, help='the folder for the key and the events (default: %(default)s)')
    group.add_argument('--refused', action='store_true', help='list the events that the server refused, and end')
    group.add_argument('--clear-refused', action='store_true', help='list them and take them off, and end')


def tell(words):
    print(words, file=sys.stderr, flush=True)


def join(args, kind, name):
    """The open station, enrolled with the code if it has one. Ends the program, with the reason, when it cannot."""
    if sys.version_info < (3, 11):
        sys.exit('A connected station needs Python 3.11 or later.')
    from client import StationError, folder_store, open
    try:
        station = open(args.server, folder_store(args.store), name=name, kind=kind, software=f'openfact-{kind} 1.0')
        state = station.state()['state']
        if args.refused or args.clear_refused:
            for refused in station.refused():
                event = refused['event']
                print(event['at'], event['type'], (event['code'] or {}).get('value', '-'), event['data'] or '', refused['words'] or refused['code'], sep='  ')
                if args.clear_refused:
                    station.clear_refused(event['id'])
            station.close()
            sys.exit()
        if state == 'new' and not args.code:
            sys.exit('This station has not joined the server yet. Make a code for it there and add --code.')
        if state == 'new' or (state == 'waiting' and args.code):
            try:
                station.enrol(args.code)
            except StationError as e:
                if state == 'new':
                    raise
                tell(f'The code was not used: {e}')
        if state == 'revoked':
            tell('The server revoked this station. To join again, use a new code and a new --store.')
    except StationError as e:
        sys.exit(str(e))
    if station.state()['state'] == 'waiting':
        tell(f'Fingerprint {station.state()["fingerprint"]}. Compare it with the one at the server, and approve this station there.')
    return station


def connection(state):
    """The state of the connection in a few words, for the top of a screen."""
    waiting = state['waiting']
    if state['state'] == 'revoked':
        return 'REVOKED' + (f'  {waiting} NOT SENT' if waiting else '')
    words = 'WAITING FOR APPROVAL' if state['state'] != 'active' else 'CONNECTED'
    if state['problem'] and state['problem']['code'] == 'no_answer':
        words = 'NO ANSWER'
    if state['full']:
        words = 'FULL'
    # An event that is on its way for a moment is not worth a new picture.
    return words + (f'  {waiting} TO SEND' if waiting and state['problem'] else '') + (f'  {state["refused"]} REFUSED' if state['refused'] else '')


class Asker:
    """Asks about a code without holding up the program, and knows whether an answer is still on its way."""

    def __init__(self, station):
        self.station, self.asking = station, set()
        self.held = {}  # by bay: the last hold that was heard of about its code

    def ask(self, code, bay=None):
        def work():
            try:
                self.station.ask(code, bay)
            finally:
                self.asking.discard(key)
        key = (bay, code['value'], time.monotonic())
        self.asking.add(key)
        threading.Thread(target=work, daemon=True).start()

    def clear(self, bay=None):
        self.held.pop(bay, None)
        self.station.clear(bay)

    def _hold(self, value, bay, view):
        """The last hold on this code. Only another confirmed answer ends it, so a station that can no longer ask
        still shows a hold as a hold."""
        held = self.held.get(bay)
        if view and view.answer == 'held':
            held = {'value': value, 'name': view.job['label'] if view.job else value, 'words': view.words, 'as_of': view.as_of}
        elif (held and held['value'] != value) or (view and view.confirmed):
            held = None
        self.held[bay] = held
        return held

    def shown(self, value, bay=None):
        """What a screen shows about this code at this bay: one status word, and the words beside it.
        Read it again for each drawing, because an answer runs out. HOLD without confirmed is a hold that could not be
        confirmed since: a screen says NOT CONFIRMED beside it."""
        from client import ms

        def at(as_of):
            return time.strftime('%H:%M', time.localtime(ms(as_of) / 1000))
        view, revoked = self.station.answer(bay), self.station.state()['state'] == 'revoked'
        if view is not None and view.code['value'] != value:
            view = None
        held = self._hold(value, bay, view)
        made = {'status': 'NOT CONFIRMED', 'name': value, 'words': '', 'answer': None, 'confirmed': False, 'job': None}
        if held and not (view and view.confirmed):
            return {**made, 'status': 'HOLD', 'name': held['name'], 'answer': view and view.answer, 'job': view and view.job and view.job['label'],
                    'words': ('The server revoked this station. ' if revoked else '') + re.sub(r'(?<![.!?…])$', '.', held['words']) + f' Last answer at {at(held["as_of"])}.'}
        if revoked:
            return {**made, 'words': 'The server revoked this station.'}
        if view is None or view.answer is None:
            if any(key[:2] == (bay, value) for key in list(self.asking)):
                return {**made, 'status': 'ASKING', 'words': 'Asking the server.'}
            return {**made, 'words': 'No answer from the server.'}
        made.update(answer=view.answer, confirmed=view.confirmed, job=view.job and view.job['label'], name=view.job['label'] if view.job else value)
        if made['confirmed']:
            return {**made, 'status': ANSWERS[view.answer], 'words': view.words}
        if view.answer == 'not_confirmed':
            return {**made, 'words': view.words}
        return {**made, 'words': f'Last answer at {at(view.as_of)}: {ANSWERS[view.answer].lower()}. {view.words}'}


def cut(text, room, width=len):
    """Text cut to a width, after a whole word where one ends near. Whoever draws it gives the measure."""
    text = ' '.join(text.split())
    if width(text) <= room:
        return text
    n = len(text)
    while n and width(text[:n].rstrip() + '…') > room:
        n -= 1
    if not n:
        return ''
    first = text[:n].rstrip()
    word = first if ' ' in text[n - 1:n + 1] else re.sub(r'\s+\S*$', '', first)
    return re.sub(r'[\s.,:;]+$', '', word if len(word) > len(first) * .6 else first) + '…'
