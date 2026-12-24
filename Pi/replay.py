"""Exercise the local D1 receiver without radio hardware or LAN broadcasts."""
import argparse
import socket
import time


def stages(count):
    rack = ['01020305', '01020306', '01020307', '01020308', '01020304'][:count]
    yield 'Held job at the front', rack.copy(), 3
    rack[0], rack[-1] = rack[-1], rack[0]
    yield 'Held job at the rear', rack.copy(), 3
    rack[1] = rack[0]
    yield 'Two readers report one tag', rack.copy(), 3
    rack[1] = '01020306'
    yield 'Reports restored', rack.copy(), 2
    rack[1] = None
    yield 'Bay 2 stops reporting', rack.copy(), 7
    rack[1] = 'NONE'
    yield 'Bay 2 reports no tag', rack.copy(), 3
    rack[1] = '01020306'
    yield 'Bay 2 restored', rack.copy(), 3


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--bays', type=int, choices=(3, 5), default=3)
    args = parser.parse_args()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        for label, values, seconds in stages(args.bays):
            print(label, flush=True)
            for _ in range(seconds * 2):
                for bay, value in enumerate(values, 1):
                    if value is not None:
                        sock.sendto(f'D1 {bay} {value}'.encode('ascii'), ('127.0.0.1', 47832))
                time.sleep(.5)
