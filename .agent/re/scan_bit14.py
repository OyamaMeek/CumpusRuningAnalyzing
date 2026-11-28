
import struct
from collections import Counter
path='/Volumes/SamsungSSD990PRO/GitHub/CumpusRuningAnalyzing/Payload/SWCampus.app/SWCampus'
D=open(path,'rb').read()
base=0x100000000
start=0x14000; end=min(start+0x3e30bbc,len(D))
# bitmask immediate ORR/AND/EOR/BIC with single bit 14 (immr=14, imms=0)
res=[]
for i in range(start,end,4):
    w=struct.unpack_from('<I',D,i)[0]
    if (w & 0x7FE0FC00) == 0x320E0000:   # ORR w/ #0x4000
        res.append((base+i,'orr',w&0x1f,(w>>5)&0x1f))
    elif (w & 0x7FE0FC00) == 0x120E0000: # AND #0x4000
        res.append((base+i,'and',w&0x1f,(w>>5)&0x1f))
print(len(res))
for a,op,rd,rn in res: print(hex(a),op,'rd',rd,'rn',rn)
