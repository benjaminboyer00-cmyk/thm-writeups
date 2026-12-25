import base64,hashlib,hmac,itertools
pairs=[("sid=66864e83e47a7de4696ea66edf25c6e1&user=guest&role=viewer","b5c24d01be6c770ae4319fa2f71e3a39"),
       ("sid=cacaa8ca1e509d242b53df8082aa7f0a&user=hax&role=climber","18975ec3d16193c826303fba992deae7")]
d0=pairs[0][0].encode(); s0=pairs[0][1]
def check(secret):
    sb=secret.encode()
    cands={
     "hmac-md5":hmac.new(sb,d0,hashlib.md5).hexdigest(),
     "hmac-sha256[:32]":hmac.new(sb,d0,hashlib.sha256).hexdigest()[:32],
     "hmac-sha1[:32]":hmac.new(sb,d0,hashlib.sha1).hexdigest()[:32],
     "md5(s+d)":hashlib.md5(sb+d0).hexdigest(),
     "md5(d+s)":hashlib.md5(d0+sb).hexdigest(),
     "sha256(s+d)[:32]":hashlib.sha256(sb+d0).hexdigest()[:32],
    }
    for k,v in cands.items():
        if v==s0: return k
    return None
import sys
wl=sys.argv[1]
import gzip
op=gzip.open if wl.endswith(".gz") else open
n=0
for line in op(wl,"rt",encoding="latin-1"):
    w=line.rstrip("\n"); n+=1
    r=check(w)
    if r: print("FOUND secret=%r scheme=%s (after %d)"%(w,r,n)); break
    if n%500000==0: print("...",n)
else:
    print("not found in",n)
