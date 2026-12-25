import boto3,os
s=boto3.session.Session(region_name="us-west-2")
sts=s.client("sts"); 
try: print("caller:",sts.get_caller_identity()["Arn"])
except Exception as e: print("STS err",e)
s3=s.client("s3")
B="cypher-creek-archive-h6b1qxev"
try:
    r=s3.list_objects_v2(Bucket=B)
    for o in r.get("Contents",[]): print(o["Key"], o["Size"])
except Exception as e:
    print("list err",e)
    # try list all buckets
    try:
        for b in s3.list_buckets()["Buckets"]: print("bucket:",b["Name"])
    except Exception as e2: print("listbuckets err",e2)
