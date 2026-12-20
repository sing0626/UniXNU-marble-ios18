#!/usr/bin/env python3
"""Host-only: scope dropbear's listener to the Wi-Fi interface on Darwin (IP_BOUND_IF)."""
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
p = root / 'src/netio.c'
t = p.read_text()
old = "\t\tset_sock_nodelay(sock);\n\n\t\tif (bind(sock, res->ai_addr, res->ai_addrlen) < 0) {"
new = '''\t\tset_sock_nodelay(sock);

#ifdef MARBLE_BIND_IFACE
\t\t/* marble: Wi-Fi only. Darwin has no SO_BINDTODEVICE; scope the listener to the Wi-Fi interface. */
\t\t{
\t\t\tunsigned idx = if_nametoindex(MARBLE_BIND_IFACE);
\t\t\tif (!idx) {
\t\t\t\tdropbear_log(LOG_WARNING, "Wi-Fi interface %s not present yet", MARBLE_BIND_IFACE);
\t\t\t\terr = ENXIO;
\t\t\t\tclose(sock);
\t\t\t\tcontinue;
\t\t\t}
\t\t\tif (res->ai_family == AF_INET6)
\t\t\t\tsetsockopt(sock, IPPROTO_IPV6, IPV6_BOUND_IF, &idx, sizeof(idx));
\t\t\telse
\t\t\t\tsetsockopt(sock, IPPROTO_IP, IP_BOUND_IF, &idx, sizeof(idx));
\t\t}
#endif

\t\tif (bind(sock, res->ai_addr, res->ai_addrlen) < 0) {'''
if 'MARBLE_BIND_IFACE' not in t:
    assert t.count(old) == 1, 'netio.c bind site changed'
    t = t.replace(old, new, 1)
    inc = '#include "netio.h"'
    assert inc in t
    t = t.replace(inc, inc + '\n#include <net/if.h>\n#include <netinet/in.h>', 1)
    p.write_text(t)
lo = root / 'localoptions.h'
if 'MARBLE_BIND_IFACE' not in lo.read_text():
    with lo.open('a') as f:
        f.write('#define MARBLE_BIND_IFACE "en0"\n')
r = subprocess.run(['make', '-j8', 'PROGRAMS=dropbear'], cwd=root, capture_output=True, text=True)
if r.returncode:
    print((r.stdout + r.stderr)[-3000:])
    raise SystemExit(r.returncode)
d = root / 'dropbear'
print(subprocess.check_output(['xcrun', 'lipo', '-archs', str(d)], text=True).strip())
print(subprocess.check_output(['xcrun', 'vtool', '-show-build', str(d)], text=True))
print(subprocess.check_output(['shasum', '-a', '256', str(d)], text=True).strip())
print('marker strings:', subprocess.check_output(f"strings {d} | grep -c 'not present yet'", shell=True, text=True).strip())
