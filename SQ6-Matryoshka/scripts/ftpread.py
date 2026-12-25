import ftplib,io
T="<TARGET_IP>"; P=7319
f=ftplib.FTP(); f.connect(T,P,timeout=6); f.login("anonymous","a@x")
for name in ["sample-telemetry.log"]:
    b=io.BytesIO(); 
    try:
        f.retrbinary("RETR "+name,b.write); print("== %s =="%name); print(b.getvalue().decode(errors="replace"))
    except Exception as e: print(name,"ERR",e)
print("== processed/ =="); 
L=[]; 
try: f.retrlines("LIST processed",L.append)
except Exception as e: L=["err %s"%e]
print("\n".join(L))
f.quit()
