import sys, re

path = sys.argv[1]
pattern = re.compile(sys.argv[2])
maxlen = int(sys.argv[3]) if len(sys.argv) > 3 else 160

for line in open(path, encoding="utf-8"):
    off, _, text = line.rstrip("\n").partition("\t")
    if len(text) > maxlen:
        continue
    if pattern.search(text):
        print(off, text, sep="\t")
