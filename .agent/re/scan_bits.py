
import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
TEXT_PA=0x14000; TEXT_VA=0x100014000; TEXT_SZ=0x3e30bbc
t=d[TEXT_PA:TEXT_PA+TEXT_SZ]
# scan for movz wN,#0x2,lsl16 (0x52A0xxxx encoding: sf=0 opc=10 hw=10 -> 0x52A00000|Rd)
import re
hits={}
for i in range(0,len(t)-8,4):
    w=struct.unpack_from('<I',t,i)[0]
    if (w & 0xFFE0001F)==0x52A00000:  # movz wN, #0x2, lsl 16  => 0x20000
        rd=w&31; va=TEXT_VA+i
        hits.setdefault('0x20000',[]).append((va,rd))
print('0x20000 sites:',len(hits.get('0x20000',[])))
for va,rd in hits.get('0x20000',[])[:60]: print('  %#x w%d'%(va,rd))

