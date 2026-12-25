import sys
d=open(sys.argv[1],'rb').read()
base=0xd65176-0x400000
for y in range(28):
    print(''.join(chr(d[base+y*76+x]^((0x37+11*x+29*y)&0xff)) for x in range(76)))
