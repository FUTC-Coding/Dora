"""See what the phone talks to: bytes per second per watched app, and at the end the busiest addresses
with the domains they were looked up as. Run on the server as root: python3 /opt/dora/discover.py [seconds]

Only while it runs, dnsmasq logs its DNS queries (to memory, read and deleted at the end), and
conntrack entries are compared before and after. Nothing is kept.
"""

import collections
import ipaddress
import json
import pathlib
import re
import signal
import subprocess
import sys
import time

SECS = int(sys.argv[1]) if len(sys.argv) > 1 else 60
CONF = pathlib.Path("/run/dora-dns/discover.conf")
LOG = pathlib.Path("/run/dora-dns/queries.log")
TAILNET = [ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48")]


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def counters():
    out = json.loads(run("nft", "-j", "list", "counters", "table", "inet", "dora"))["nftables"]
    return {o["counter"]["name"]: o["counter"]["bytes"] for o in out if "counter" in o}


def sets():
    """ip -> app, from the nftables sets"""
    out = {}
    for s in ("instagram4", "instagram6", "tiktok4", "tiktok6"):
        for o in json.loads(run("nft", "-j", "list", "set", "inet", "dora", s))["nftables"]:
            for e in o.get("set", {}).get("elem", []):
                out[e["elem"]["val"] if isinstance(e, dict) else e] = s[:-1]
    return out


def flows():
    """(client, remote, port, proto, sport) -> bytes both ways, for connections coming from the tailnet"""
    out = {}
    for fam in ("ipv4", "ipv6"):
        for line in run("conntrack", "-L", "-f", fam, "-o", "extended").splitlines():
            m = re.search(r"(tcp|udp)\s.*?src=(\S+) dst=(\S+) sport=(\d+) dport=(\d+) packets=\d+ bytes=(\d+)"
                          r".*?src=\S+ dst=\S+ sport=\d+ dport=\d+ packets=\d+ bytes=(\d+)", line)
            if m:
                proto, src, dst, sport, dport, up, down = m.groups()
                if any(ipaddress.ip_address(src) in n for n in TAILNET):
                    out[src, str(ipaddress.ip_address(dst)), dport, proto, sport] = int(up) + int(down)
    return out


for s in (signal.SIGHUP, signal.SIGTERM):   # a lost SSH connection must not leave the logging on
    signal.signal(s, lambda *_: sys.exit(1))
LOG.unlink(missing_ok=True)
try:
    CONF.write_text(f"log-queries=extra\nlog-facility={LOG}\n")
    run("systemctl", "kill", "dora-dns")   # systemd starts it again, now with logging
    time.sleep(2)
    start_flows, prev = flows(), counters()
    begin = prev
    best = dict(start_flows)
    print(f"watching {SECS} s; kB/s down (up)")
    for i in range(SECS):
        time.sleep(1)
        now = counters()
        d = {k: (now[k] - prev[k]) / 1000 for k in now}
        prev = now
        if i % 2 == 0:
            for k, v in flows().items():   # short flows vanish before the end
                best[k] = max(v, best.get(k, 0))
        print(f"{i + 1:4d}s  instagram {d['instagram_down']:8.1f} ({d['instagram_up']:6.1f})   "
              f"tiktok {d['tiktok_down']:8.1f} ({d['tiktok_up']:6.1f})   all {d['all_down']:8.1f} ({d['all_up']:6.1f})",
              flush=True)
finally:
    log = LOG.read_text(errors="replace") if LOG.exists() else ""
    CONF.unlink(missing_ok=True)
    LOG.unlink(missing_ok=True)
    subprocess.run(["systemctl", "kill", "dora-dns"])

names = collections.defaultdict(set)
asked = {}   # dnsmasq numbers each query; an answer behind a CNAME still carries the number
for line in log.splitlines():
    m = re.search(r"]: (\d+) \S+ query\[\w+\] (\S+) from", line)
    if m:
        asked[m.group(1)] = m.group(2)
        continue
    m = re.search(r"]: (\d+) \S+ reply (\S+) is (\S+)$", line)
    if m:
        try:
            names[str(ipaddress.ip_address(m.group(3)))].add(asked.get(m.group(1), m.group(2)))
        except ValueError:   # <CNAME>, NODATA...
            pass

total = collections.Counter()
for k, v in best.items():
    total[k[0], k[1], f"{k[3]}/{k[2]}"] += max(0, v - start_flows.get(k, 0))
tags = sets()
print("\nbusiest addresses:")
for (client, ip, port), n in total.most_common(60):
    if n:
        print(f"{n / 1000:10.1f} kB  {client[-9:]:9} {ip:40} {port:8} {tags.get(ip, '-'):10} {', '.join(sorted(names.get(ip, {'?'})))[:90]}")
end = counters()
print("\ntotals kB: " + ", ".join(f"{k} {(end[k] - begin[k]) / 1000:.0f}" for k in end))
