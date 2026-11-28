
import struct
path='/Volumes/SamsungSSD990PRO/GitHub/CumpusRuningAnalyzing/Payload/SWCampus.app/SWCampus'
D=open(path,'rb').read()
base=0x100000000
start=0x14000; end=min(start+0x3e30bbc,len(D))
# TBZ/TBNZ with bit14 (0x4000)
res=[]
for i in range(start,end,4):
    w=struct.unpack_from('<I',D,i)[0]
    if (w & 0x7F000000) in (0x36000000,0x37000000):
        b5=(w>>31)&1; b40=(w>>19)&0x1f
        bit=(b5<<5)|b40
        if bit in (14,8,9,16,17):
            res.append((base+i,bit,hex(w)))
from collections import Counter
print(Counter(r[1] for r in res))
for a,b,w in res:
    if b!=16 and b!=8: print(hex(a),b,w)
