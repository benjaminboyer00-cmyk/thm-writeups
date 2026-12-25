import socket,concurrent.futures
T="<TARGET_IP>"
ports=[int(x) for x in open("/tmp/ports.txt")]
def probe(p):
    res=[]
    # Redis
    try:
        s=socket.create_connection((T,p),timeout=4); s.sendall(b"PING\r\n"); d=s.recv(64); s.close()
        if d.startswith(b"+PONG"): res.append("REDIS")
    except: pass
    # FTP / generic banner
    try:
        s=socket.create_connection((T,p),timeout=4); s.settimeout(4); d=s.recv(128); 
        if d[:3]==b"220" and b"FTP" in d.upper() or d[:3]==b"220":
            s.sendall(b"USER anonymous\r\n"); d2=s.recv(128)
            s.sendall(b"PASS anonymous\r\n"); d3=s.recv(128)
            if b"230" in d3: res.append("FTP-ANON")
            elif d[:3]==b"220": res.append("FTP?:"+d[:40].decode(errors='replace').strip())
        s.close()
    except: pass
    # SSH
    try:
        s=socket.create_connection((T,p),timeout=4); s.settimeout(4); d=s.recv(64); s.close()
        if d.startswith(b"SSH-"): res.append("SSH:"+d.strip().decode(errors='replace'))
    except: pass
    return p,res
with concurrent.futures.ThreadPoolExecutor(max_workers=40) as ex:
    for p,r in ex.map(probe,ports):
        if r: print(p,r)
