import struct, sys

path = "Payload/SWCampus.app/SWCampus"
data = open(path, "rb").read()

magic, cputype, cpusub, ftype, ncmds, sizeofcmds, flags, _ = struct.unpack_from("<IiiIIIII", data, 0)
print("magic %x ncmds %d" % (magic, ncmds))

off = 32
sections = []
for _ in range(ncmds):
    cmd, cmdsize = struct.unpack_from("<II", data, off)
    if cmd == 0x19:
        segname = data[off+8:off+24].rstrip(b"\x00").decode()
        vmaddr, vmsize, fileoff, filesize, maxprot, initprot, nsects, flags2 = struct.unpack_from("<QQQQiiII", data, off+24)
        so = off + 72
        for i in range(nsects):
            sname = data[so:so+16].rstrip(b"\x00").decode()
            sseg = data[so+16:so+32].rstrip(b"\x00").decode()
            addr, size, offset = struct.unpack_from("<QQI", data, so+32)
            sections.append((sseg, sname, addr, size, offset))
            so += 80
    off += cmdsize

for s in sections:
    print(s[0], s[1], hex(s[2]), hex(s[3]))
