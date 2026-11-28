import struct, sys

PATH = "Payload/SWCampus.app/SWCampus"
TEXT_VA, TEXT_OFF, TEXT_SIZE = 0x100014000, 0x4000, 0x3e30bbc

data = open(PATH, "rb").read()

def u32(va):
    return struct.unpack("<I", data[TEXT_OFF + (va - TEXT_VA): TEXT_OFF + (va - TEXT_VA) + 4])[0]

def refs_to(target):
    hits = []
    n = TEXT_SIZE // 4
    adrp = {}
    for i in range(n):
        va = TEXT_VA + i * 4
        w = u32(va)
        if (w & 0x9f00001f) == 0x90000000:
            rd = w & 0x1f
            immlo = (w >> 29) & 3
            immhi = (w >> 5) & 0x7ffff
            imm = (immhi << 2) | immlo
            if imm & (1 << 20):
                imm -= 1 << 21
            adrp[rd] = (va & ~0xfff) + (imm << 12)
            continue
        # add xd, xn, #imm12  (64-bit, sh=0)
        if (w & 0x7f800000) == 0x11000000:
            rn = (w >> 5) & 0x1f
            rd = w & 0x1f
            imm12 = (w >> 10) & 0xfff
            if rn in adrp and adrp[rn] + imm12 == target:
                hits.append((va, "add"))
        # ldr xt, [xn, #imm12*8]
        if (w & 0xffc00000) == 0xf9400000:
            rn = (w >> 5) & 0x1f
            imm12 = (w >> 10) & 0xfff
            if rn in adrp and adrp[rn] + imm12 * 8 == target:
                hits.append((va, "ldr"))
    return hits

for a in sys.argv[1:]:
    t = int(a, 16)
    print(hex(t), refs_to(t))
