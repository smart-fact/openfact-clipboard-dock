"""Optional isolated network demo. Run python3 server.py <LAN IPv4>."""
import socket,sys
from pico.lib.jobs import JOBS
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
    sock.bind((sys.argv[1],47833))
    while True:
        packet,addr=sock.recvfrom(128)
        parts=packet.split()
        if len(parts)!=3 or parts[0]!=b'Q1' or not parts[1].isdigit():
            continue
        job,status=JOBS.get(parts[2].decode('ascii','ignore'),('-----','UNPAIRED'))
        sock.sendto(b'R1 '+parts[1]+b' '+job.encode()+b' '+status.encode(),addr)
