"""Loopback only, using desktop sockets in place of CircuitPython sockets."""
import sys,socket,subprocess,time
sys.path[:0]=['pico/lib','sim']
from link import Link
from station import Dock
host='127.0.0.1'
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
    sock.settimeout(.2)
    demo=Link.__new__(Link)
    demo.server=host
    demo.sock=sock
    demo.buf=bytearray(96)
    proc=subprocess.Popen([sys.executable,'server.py',host])
    try:
        for i in range(10):
            assert proc.poll() is None
            demo.query('42','01020305')
            if demo.receive()==('42',('14283','HOLD')):
                break
        else:
            raise AssertionError('no response')
        demo.query('43','12345678')
        assert demo.receive()==('43',('-----','UNPAIRED'))
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as receiver:
            receiver.bind((host,47832))
            receiver.settimeout(.3)
            dock=Dock()
            dock.keys=['01020305','EMPTY','FAULT']
            for m in dock.reports():
                demo.send(m,host,47832)
            assert [receiver.recv(96) for _ in range(3)]==[b'D1 1 01020305',b'D1 2 NONE',b'D1 3 FAULT']
        print('PASS real loopback UDP sample server + D1 receiver packets')
    finally:
        proc.terminate()
        proc.wait()
