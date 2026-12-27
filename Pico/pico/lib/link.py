# Optional isolated bench UDP transport. No external service dependencies.
class Link:
    def __init__(self,server,receiver):
        import wifi,socketpool
        self.server=server
        self.receiver=receiver
        pool=socketpool.SocketPool(wifi.radio)
        self.pool=pool
        self.sock=pool.socket(pool.AF_INET,pool.SOCK_DGRAM)
        self.sock.settimeout(0)
        self.buf=bytearray(96)

    def send(self,data,host,port):
        try:
            self.sock.sendto(data,(host,port))
        except OSError:
            pass

    def query(self,token,uid):
        self.send(('Q1 '+token+' '+uid).encode(),self.server,47833)

    def receive(self):
        try:
            n,source=self.sock.recvfrom_into(self.buf)
            if source[0]!=self.server or source[1]!=47833:
                return
            prefix,token,job,status=bytes(self.buf[:n]).decode().split()
            if prefix!='R1' or len(job)!=5:
                return
            if (job=='-----' and status=='UNPAIRED') or (
                all(c in '0123456789' for c in job) and status in ('READY','CHECK','HOLD')):
                return token,(job,status)
        except (OSError,ValueError,UnicodeError):
            return
