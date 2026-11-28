
import struct
d=open('Payload/SWCampus.app/SWCampus','rb').read()
SEC=[(0x100014000,0x14000,0x3e30bbc),(0x104001880,0x4001880,0x291397),
     (0x104292c17,0x4292c17,0x31b9b),(0x1042c47b2,0x42c47b2,0x2c2b46),
     (0x1045daf60,0x45daf60,0x1e9377),(0x104e65518,0x4e65518,0x14fc80),
     (0x1049bf234,0x49bf234,0xe1340),(0x104cb36f0,0x4cb36f0,0x1b1e28)]
BASE=0x100000000
def off(va):
    for v,p,s in SEC:
        if v<=va<v+s: return p+(va-v)
    return None
for a in [0x104e710c18,0x104e710bf8,0x104e710c38]:
    o=off(a)
    words=struct.unpack_from('<QQQQ',d,o)
    print('%#x'%a, [hex(x) for x in words])

