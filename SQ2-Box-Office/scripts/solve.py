import sys
from collections import deque
d=open(sys.argv[1],'rb').read()
base=0xd65176-0x400000
G=[[chr(d[base+y*76+x]^((0x37+11*x+29*y)&0xff)) for x in range(76)] for y in range(28)]
crates={};tiles={}
for y in range(28):
    for x in range(76):
        c=G[y][x]
        if c=='@': P=(x,y)
        elif 'a'<=c<='z': crates[c]=(x,y)
        elif 'A'<=c<='Z': tiles[(x,y)]=c
names=sorted(crates)
start=(P,tuple(crates[n] for n in names))
wall=lambda p:G[p[1]][p[0]]=='#'
seen={start:None};q=deque([start]);goals=[]
D={'w':(0,-1),'s':(0,1),'a':(-1,0),'d':(1,0)}
while q:
    st=q.popleft();p,cs=st
    if all(c in tiles for c in cs) and all(cs[i][0]<cs[i+1][0] for i in range(len(cs)-1)):
        goals.append(st)
    for k,(dx,dy) in D.items():
        np=(p[0]+dx,p[1]+dy)
        if wall(np):continue
        ncs=list(cs)
        if np in cs:
            i=cs.index(np);bp=(np[0]+dx,np[1]+dy)
            if wall(bp) or bp in cs:continue
            ncs[i]=bp
        ns=(np,tuple(ncs))
        if ns not in seen: seen[ns]=(st,k);q.append(ns)
print('states',len(seen),'tiles',tiles)
res={}
for g in goals:
    row=dict(tiles)
    for n,c in zip(names,g[1]): row[c]=n.upper()
    xs=sorted(row); s=''
    for x in range(min(t[0] for t in tiles),max(t[0] for t in tiles)+1):
        s+=row.get((x,6),'-')
    if s not in res:
        path='';st=g
        while seen[st]: st,k=seen[st];path=k+path
        res[s]=path
for s,pth in res.items(): print(s,len(pth),pth)
