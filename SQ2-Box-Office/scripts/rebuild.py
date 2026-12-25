import struct,sys,re
d=bytearray(open(sys.argv[1],'rb').read())
tail=d[-7487:]
m=re.search(rb'\n\n([0-9a-f]+)\n\n',tail)
hdr=bytes.fromhex(m.group(1).decode()); print(len(hdr), hdr.hex())
d[:64]=hdr
(ident,etype,mach,ver,entry,phoff,shoff,flags,ehsz,phesz,phn,shesz,shn,shstr)=struct.unpack('<16sHHIQQQIHHHHHH',hdr)
print(hex(entry),hex(phoff),phn,phesz,'filelen',hex(len(d)))
for i in range(phn):
    p=struct.unpack('<IIQQQQQQ',d[phoff+i*56:phoff+i*56+56]); print([hex(x) for x in p])
print('phdr at file off', phoff, 'tail starts', len(d)-7487)
open(sys.argv[2],'wb').write(d)
