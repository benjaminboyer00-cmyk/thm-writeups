from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
import boto3
data=open("/work/aws/snapshot_blocks.bin","rb").read()
ct=boto3.client("s3",region_name="us-west-2").get_object(Bucket="cypher-creek-archive-h6b1qxev",Key="town_ledger.txt.enc")["Body"].read()
print("ct len",len(ct))
def trydec(key,iv):
    try:
        d=Cipher(algorithms.AES(key),modes.CBC(iv)).decryptor()
        pt=d.update(ct)+d.finalize()
        pad=pt[-1]
        if pad<1 or pad>16: return None
        if pt[-pad:]!=bytes([pad])*pad: return None
        body=pt[:-pad]
        if all(32<=c<127 or c in (9,10,13) for c in body): return body
    except: pass
    return None
found=None
for step in (16,8,4,1):
    for off in range(0,len(data)-48,step):
        r=trydec(data[off:off+32],data[off+32:off+48])
        if r:
            found=(off,step,r); break
    if found: break
if found:
    off,step,r=found
    print("FOUND at offset",off,"step",step)
    print(r.decode(errors="replace"))
else:
    print("not found")
