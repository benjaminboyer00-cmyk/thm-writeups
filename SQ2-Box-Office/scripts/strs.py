import sys
d=open(sys.argv[1],'rb').read()
V=lambda a:a-0x400000
print('banner:')
for r,edi in enumerate(range(4,14,2)):
    k=(edi*0xde-0x1e)
    row=''
    for c in range(44):
        row+=chr(d[V(0xd65096)+r*44+c]^((k+0x6d*c)&0xff))
    print(row)
def dec(a,n):
    return bytes(d[V(a)+i]^((0x5a+0x6d*i)&0xff) for i in range(n))
print(dec(0xd65016,64))
print(dec(0xd65056,64))
print(d[V(0xd64ec4):V(0xd64f76)])
