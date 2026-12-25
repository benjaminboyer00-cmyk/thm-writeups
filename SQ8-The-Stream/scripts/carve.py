import boto3
SNAP="snap-0d7956171b4747068"
ebs=boto3.client("ebs",region_name="us-west-2")
blocks=[]
tok=None
while True:
    kw={"SnapshotId":SNAP}
    if tok: kw["NextToken"]=tok
    r=ebs.list_snapshot_blocks(**kw)
    blocks+=r["Blocks"]
    tok=r.get("NextToken")
    if not tok: break
print("blocks",len(blocks))
data=bytearray()
idxs=[]
for b in blocks:
    resp=ebs.get_snapshot_block(SnapshotId=SNAP,BlockIndex=b["BlockIndex"],BlockToken=b["BlockToken"])
    chunk=resp["BlockData"].read()
    data+=chunk
    idxs.append((b["BlockIndex"],len(chunk)))
open("/work/aws/snapshot_blocks.bin","wb").write(data)
print("total bytes",len(data))
