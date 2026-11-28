
import struct
from collections import Counter
path='/Volumes/SamsungSSD990PRO/GitHub/CumpusRuningAnalyzing/Payload/SWCampus.app/SWCampus'
D=open(path,'rb').read()
base=0x100000000
start=0x14000; end=min(start+0x3e30bbc,len(D))
targets={0x100,0x200,0x4000,0x10000,0x20000,0x10,0x400,0x800}
hits=[]
i=start
while i+4<=end:
    w=struct.unpack_from('<I',D,i)[0]
    # movz (32/64): 0x5280/0x5280 with sf; base pattern: (w & 0x7F800000)==0x52800000
    if (w & 0x7F800000)==0x52800000:
        imm16=(w>>5)&0xffff
        sh=(w>>21)&3
        rd=w&0x1f
        val=imm16<<(16*sh)
        if val in targets:
            hits.append((base+i,val,rd,sh))
    i+=4
print('total',len(hits))
print(Counter((h[1]) for h in hits))
for a,v,rd,sh in hits:
    print(hex(a), hex(v), 'rd',rd,'sh',sh)
