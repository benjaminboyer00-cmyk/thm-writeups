import ftplib,concurrent.futures
T="<TARGET_IP>"
ports=[1513,1514,1521,1530,1532,1539,1549,2121,2308,2309,2318,2322,2330,2334,2338,2344,4102,4105,4107,4113,4124,4126,4132,4137,4140,4141,4147,4148,5701,5703,5706,5707,5717,5722,5728,5736,7306,7310,7319,7321,7338,7340,7346]
def probe(p):
    try:
        f=ftplib.FTP(); f.connect(T,p,timeout=5); f.login("anonymous","anon@x")
        lines=[]; f.retrlines("LIST",lines.append)
        # try write test
        wr="?"
        try:
            import io; f.storbinary("STOR .wtest",io.BytesIO(b"x")); wr="WRITABLE"
            try: f.delete(".wtest")
            except: pass
        except Exception as e: wr="ro"
        f.quit()
        return p,wr,lines[:8]
    except Exception as e:
        return p,"ERR:%s"%str(e)[:40],[]
with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
    for p,wr,lines in ex.map(probe,ports):
        if lines or wr=="WRITABLE":
            print("PORT %d [%s]"%(p,wr))
            for l in lines: print("   ",l)
