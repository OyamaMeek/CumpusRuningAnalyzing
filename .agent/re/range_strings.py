import sys

path = sys.argv[1]
lo = int(sys.argv[2], 16)
hi = int(sys.argv[3], 16)
maxlen = int(sys.argv[4]) if len(sys.argv) > 4 else 300

for line in open(path, encoding="utf-8"):
    off, _, text = line.rstrip("\n").partition("\t")
    o = int(off, 16)
    if lo <= o <= hi and len(text) <= maxlen:
        print(off, text, sep="\t")
