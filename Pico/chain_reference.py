"""Compile the upstream packet encoder without Arduino serial I/O."""
from pathlib import Path
import subprocess,sys,tempfile
sys.path[:0]=['pico/lib','sim']
import chainrgb
root=Path(sys.argv[1])/'src/ChainCommon'
cpp=(root/'ChainCommon.cpp').read_text()
hpp=(root/'ChainCommon.hpp').read_text()
encoder=cpp[cpp.index('uint8_t ChainCommon::calculateCRC'):cpp.index('bool ChainCommon::addRecord')]
source="""#include <cstdint>
#include <cstring>
#include <cstdio>
struct Sink{void write(uint8_t *buf,int len){fwrite(buf,1,len,stdout);}};
Sink sink,*serialPort=&sink;
uint8_t sendBuffer[256]; int sendBufferSize;
"""
source+='\n'.join(l for l in hpp.splitlines() if l.startswith('#define PACK_'))+'\n'
source+=encoder.replace('ChainCommon::','')
source+="""
int main(){
 uint8_t data[128]={0};
 sendPacket(255,254,data,1);
 sendPacket(1,251,data,0);
 sendPacket(1,16,data,1);
 data[0]=15;
 sendPacket(1,226,data,2);
 data[0]=0;
 sendPacket(1,224,data,2);
 for(int i=0;i<128;i++) data[i]=i;
 sendPacket(1,49,data,128);
 sendPacket(1,51,data,0);
 sendPacket(255,253,data,0);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=tmp+'/encode'
    subprocess.run(['c++','-x','c++','-std=c++11','-o',exe,'-'],input=source.encode(),check=True)
    expected=subprocess.check_output([exe])
    cases=[(255,254,b'\0'),(1,251),(1,16,b'\0'),(1,226,b'\x0f\0'),(1,224,b'\0\0'),
           (1,49,bytes(range(128))),(1,51),(255,253)]
    assert expected==b''.join(chainrgb.packet(*case) for case in cases)
    print('PASS eight UART packet encodings match M5Chain C++ byte for byte')
