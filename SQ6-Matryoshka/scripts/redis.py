import socket
T="<TARGET_IP>"
redis_ports=[1506,1511,1520,1534,1540,1544,1545,2301,2314,2325,2341,2343,4138,4149,5712,5721,5727,5729,7300,7311,7312,7323,7329,7343,7344,7345]
def q(p,cmd):
    try:
        s=socket.create_connection((T,p),timeout=4); s.settimeout(4)
        s.sendall(cmd); d=b""
        while True:
            try: c=s.recv(4096)
            except: break
            if not c: break
            d+=c
            if len(d)>2000: break
        s.close(); return d.decode(errors="replace")
    except Exception as e: return "ERR:%s"%e
for p in redis_ports:
    r=q(p,b"KEYS *\r\n")
    # real redis returns *N\r\n$len\r\nkey...
    if "cypher" in r or (r.startswith("*") and "$" in r):
        print("PORT",p,"=>",repr(r[:200]))
