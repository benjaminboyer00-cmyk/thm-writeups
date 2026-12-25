import base64,hashlib,hmac,sys
pairs=[("c2lkPTY2ODY0ZTgzZTQ3YTdkZTQ2OTZlYTY2ZWRmMjVjNmUxJnVzZXI9Z3Vlc3Qmcm9sZT12aWV3ZXI","b5c24d01be6c770ae4319fa2f71e3a39")]
b64,sig=pairs[0]
raw=base64.urlsafe_b64decode(b64+"=="*((4-len(b64)%4)%4))
inputs={"raw":raw,"b64":b64.encode(),"b64pad":(b64+"="*((4-len(b64)%4)%4)).encode()}
def schemes(secret,msg):
    sb=secret.encode()
    return {
     "hmacmd5":hmac.new(sb,msg,hashlib.md5).hexdigest(),
     "hmacsha256_32":hmac.new(sb,msg,hashlib.sha256).hexdigest()[:32],
     "hmacsha1_32":hmac.new(sb,msg,hashlib.sha1).hexdigest()[:32],
     "md5_s_m":hashlib.md5(sb+msg).hexdigest(),
     "md5_m_s":hashlib.md5(msg+sb).hexdigest(),
     "sha256_s_m_32":hashlib.sha256(sb+msg).hexdigest()[:32],
     "md5_s_dot_m": hashlib.md5(sb+b"."+msg).hexdigest(),
    }
focus=["peak404","Peak404","aurora","Aurora","summit","Summit","cypher","CypherCreek","beacon","quartermaster",
"station","summitstation","summit-station","aurora-beacon","peak404-secret","changeme","secret","key","s3cr3t",
"snow","winter","christmas","xmas2026","aoc2026","adventofcyber","thm","tryhackme","sq7","peak","404","summitkey",
"supersecret","peak404!","CypherCreek2026","AuroraBeacon","dev-secret","flask-secret"]
hit=False
for inp_name,msg in inputs.items():
    for s in focus:
        for sch,v in schemes(s,msg).items():
            if v==sig: print("MATCH input=%s scheme=%s secret=%r"%(inp_name,sch,s)); hit=True
if hit: sys.exit()
# rockyou over the most likely: hmacmd5 and hmacsha256_32 on raw and b64
wl=sys.argv[1] if len(sys.argv)>1 else None
if wl:
    n=0
    for line in open(wl,"rt",encoding="latin-1"):
        w=line.rstrip("\n"); sb=w.encode(); n+=1
        if (hmac.new(sb,raw,hashlib.md5).hexdigest()==sig or
            hmac.new(sb,b64.encode(),hashlib.md5).hexdigest()==sig or
            hmac.new(sb,raw,hashlib.sha256).hexdigest()[:32]==sig or
            hmac.new(sb,b64.encode(),hashlib.sha256).hexdigest()[:32]==sig):
            print("ROCKYOU MATCH %r after %d"%(w,n)); sys.exit()
        if n%2000000==0: print("...",n)
    print("no rockyou hit",n)
