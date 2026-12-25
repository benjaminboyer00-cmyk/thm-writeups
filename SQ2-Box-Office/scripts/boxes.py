import struct,sys
data=open(sys.argv[1],'rb').read()
CONT={b'moov',b'trak',b'mdia',b'minf',b'stbl',b'udta',b'edts',b'dinf',b'meta',b'ilst',b'mvex',b'moof',b'traf'}
def walk(off,end,depth):
    while off+8<=end:
        size,typ=struct.unpack('>I4s',data[off:off+8]);hdr=8
        if size==1: size=struct.unpack('>Q',data[off+8:off+16])[0];hdr=16
        elif size==0: size=end-off
        print('  '*depth+f'{typ!r} off={off} size={size}')
        if typ in CONT:
            s=off+hdr+(4 if typ==b'meta' else 0)
            walk(s,off+size,depth+1)
        elif typ not in (b'mdat',) and size<400:
            print('  '*depth+'   ',data[off+hdr:off+size][:200])
        if size<8: print('bad');break
        off+=size
    if off<end: print('  '*depth+f'TRAILING {end-off} bytes at {off}: {data[off:off+100]!r}')
walk(0,len(data),0)
print('len',len(data))
