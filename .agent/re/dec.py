
v = 0xf140401f
print("sf", (v>>31)&1, "op", (v>>30)&1, "S", (v>>29)&1, "opc", bin((v>>23)&0x3f))
sh = (v>>22)&3
imm12 = (v>>10)&0xfff
rn = (v>>5)&0x1f
rd = v&0x1f
print("sh", sh, "imm12", hex(imm12), "value", hex(imm12<<(12*sh)), "rn", rn, "rd", rd)
v2 = 0xf108001f
print("---")
sh2=(v2>>22)&3; imm2=(v2>>10)&0xfff
print("sh",sh2,"imm12",hex(imm2),"value",hex(imm2<<(12*sh2)))
