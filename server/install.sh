#!/bin/bash
# Installs (or updates) DORA's server. Run on the server itself, from a clone of this repository:
#   sudo bash server/install.sh [timezone]        e.g. sudo bash server/install.sh America/New_York
# Meant for a fresh Ubuntu 24.04 or newer that does nothing else, already joined to your tailnet
# (see README.md). Safe to run again: it keeps the token, the certificate and the history.
set -euo pipefail
cd "$(dirname "$0")"
fail() { echo "error: $*" >&2; exit 1; }

# ---- is this the right kind of machine?
[ "$(id -u)" = 0 ] || fail "run this as root (sudo bash server/install.sh)"
command -v apt-get > /dev/null || fail "this needs Ubuntu (or another Debian-like system)"
systemctl is-active -q systemd-resolved && grep -q '^nameserver 127\.0\.0\.53' /etc/resolv.conf ||
    fail "this needs systemd-resolved as the system's resolver. If systemctl status systemd-resolved says it runs, do this and try again:
  ln -sf /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf"
[ -e /proc/net/if_inet6 ] || fail "IPv6 is switched off in this machine's kernel, and nginx needs it (no IPv6 address is needed)"
command -v tailscale > /dev/null || fail "install Tailscale first (see README.md)"
STATUS=$(tailscale status --json 2> /dev/null) || STATUS=
grep -q '"BackendState": *"Running"' <<< "$STATUS" || fail "join your tailnet first: tailscale up (see README.md)"
for f in /etc/nginx/sites-enabled/*; do
    case "${f##*/}" in
        default | dora | '*') ;;
        *) fail "nginx already serves ${f##*/} here; DORA wants a server of her own" ;;
    esac
done
OTHERS=$(ss -ltnpH 'sport = :443' | grep -v -e nginx -e tailscaled || true)
[ -z "$OTHERS" ] || fail "something else already uses port 443"

echo "== packages"
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
apt-get -q update > /dev/null
apt-get -y -q install nginx openssl nftables conntrack ethtool dnsmasq-base bind9-dnsutils iproute2 tzdata python3 > /dev/null

python3 -B test_anger.py 2> /dev/null || fail "the tests failed: python3 server/test_anger.py"
nft -c -f exitnode/dora.nft

# ---- settings
install -d -m 755 /etc/dora
TIMEZONE=${1:-}
if [ -z "$TIMEZONE" ] && [ -s /etc/dora/dora.env ]; then TIMEZONE=$(sed -n 's/^DORA_TZ=//p' /etc/dora/dora.env); fi
[ -n "$TIMEZONE" ] || TIMEZONE=$(timedatectl show -p Timezone --value)
python3 -c 'import sys, zoneinfo; zoneinfo.ZoneInfo(sys.argv[1])' "$TIMEZONE" 2> /dev/null || fail "unknown timezone: $TIMEZONE"
TSNAME=$(python3 -c 'import json, sys; print(json.load(sys.stdin)["Self"].get("DNSName", "").rstrip("."))' <<< "$STATUS")
printf 'DORA_TZ=%s\nDORA_HOST=%s\n' "$TIMEZONE" "$TSNAME" > /etc/dora/dora.env
[ -s /etc/dora/token ] || (umask 077; openssl rand -hex 32 > /etc/dora/token)
if [ ! -s /etc/dora/key.pem ] || [ ! -s /etc/dora/cert.pem ]; then
    (umask 077; openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 7300 \
        -subj /CN=dora -addext subjectAltName=DNS:dora -keyout /etc/dora/key.pem -out /etc/dora/cert.pem 2> /dev/null)
    chmod 644 /etc/dora/cert.pem
fi

echo "== exit node"
echo nf_conntrack > /etc/modules-load.d/dora.conf
# a machine that forwards IPv6 ignores router advertisements, unless told otherwise: it would lose its own route
: > /etc/sysctl.d/99-dora.conf
for RA in /proc/sys/net/ipv6/conf/*/accept_ra; do
    DEV=$(basename "$(dirname "$RA")")
    case "$DEV" in all | default | lo | tailscale*) continue ;; esac
    [ "$(cat "$RA")" = 0 ] || echo "net/ipv6/conf/$DEV/accept_ra = 2" >> /etc/sysctl.d/99-dora.conf
done
cat >> /etc/sysctl.d/99-dora.conf << 'EOF'
net.ipv4.ip_forward = 1
net.ipv6.conf.all.forwarding = 1
# bytes per connection, for discover.py
net.netfilter.nf_conntrack_acct = 1
EOF
modprobe nf_conntrack || true
sysctl -q -e -p /etc/sysctl.d/99-dora.conf
tailscale set --advertise-exit-node --accept-dns=false --accept-routes=false

# ---- files. The counters are only reloaded if they changed: that forgets the addresses learned so far.
NFT_SAME=no
if cmp -s exitnode/dora.nft /opt/dora/dora.nft && nft list table inet dora > /dev/null 2>&1; then NFT_SAME=yes; fi
install -d -m 755 /opt/dora
install -m 644 anger.py dashboard.py dora_counters.py dora_server.py store.py /opt/dora/
OLD_DNSMASQ=$(cat /opt/dora/dnsmasq-dora.conf 2> /dev/null || true)   # back to it if the new one fails
install -m 644 exitnode/discover.py exitnode/dora.nft exitnode/dnsmasq-dora.conf /opt/dora/
install -m 755 exitnode/gro.sh /opt/dora/
rm -rf /opt/dora/dashboard
cp -r dashboard /opt/dora/
chmod -R u=rwX,go=rX /opt/dora/dashboard
install -m 644 ./*.service exitnode/*.service /etc/systemd/system/
install -m 644 nginx-dora.conf /etc/nginx/sites-available/dora

echo "== services"
systemctl daemon-reload
systemctl enable -q dora dora-counters dora-nft dora-dns dora-gro nginx
[ "$NFT_SAME" = yes ] || systemctl restart dora-nft
systemctl restart dora-dns dora-gro || true   # checked right below

# only send the system's DNS through dnsmasq once that answers, and undo it if it doesn't work out
for _ in 1 2 3 4 5; do
    sleep 1
    # dig writes its errors to stdout (";; ..."): only an address counts
    ANSWER=$(dig +short +time=3 +tries=1 -p 5353 @127.0.0.1 example.com 2> /dev/null | grep -v '^;') || ANSWER=
    [ -z "$ANSWER" ] || break
done
if [ -z "$ANSWER" ]; then
    [ -n "$OLD_DNSMASQ" ] || fail "dnsmasq does not answer (journalctl -u dora-dns). The system's DNS was left alone."
    echo "$OLD_DNSMASQ" > /opt/dora/dnsmasq-dora.conf
    systemctl restart dora-dns
    fail "dnsmasq does not answer with the new dnsmasq-dora.conf (journalctl -u dora-dns); the old one is back"
fi
install -d -m 755 /etc/systemd/resolved.conf.d
OLD=$(cat /etc/systemd/resolved.conf.d/dora.conf 2> /dev/null || true)
install -m 644 exitnode/resolved-dora.conf /etc/systemd/resolved.conf.d/dora.conf
if ! systemctl restart systemd-resolved || ! sleep 1 || ! resolvectl query example.com > /dev/null 2>&1; then
    if [ -n "$OLD" ]; then echo "$OLD" > /etc/systemd/resolved.conf.d/dora.conf; else rm /etc/systemd/resolved.conf.d/dora.conf; fi
    systemctl restart systemd-resolved
    fail "DNS through dnsmasq does not work; the old DNS settings are back"
fi

rm -f /etc/nginx/sites-enabled/default     # nginx's welcome page
ln -sf ../sites-available/dora /etc/nginx/sites-enabled/dora
nginx -t -q
systemctl restart dora-counters dora
systemctl reload-or-restart nginx
tailscale serve --bg --http=80 http://127.0.0.1:8788 > /dev/null
if command -v ufw > /dev/null && ufw status | grep 'Status: active' > /dev/null; then
    ufw allow 443/tcp > /dev/null      # DORA
    ufw allow 41641/udp > /dev/null    # Tailscale, direct connections
fi
sleep 2
for s in dora dora-counters dora-nft dora-dns nginx; do
    systemctl is-active -q "$s" || fail "$s is not running (journalctl -u $s)"
done

ADDRESS=$(ip -4 -o route get 1.1.1.1 | sed -n 's/.* src \([^ ]*\).*/\1/p')
cat << EOF

DORA's server is running (timezone: $TIMEZONE).

Dashboard, from any device on your tailnet:  http://${TSNAME:-$(tailscale ip -4 | head -n 1)}/

Put these lines in firmware/main/secrets.h. They are secret. If $ADDRESS is not your
server's public address, replace it.

#define ANGER_URL      "https://$ADDRESS/mood"
#define ANGER_TOKEN    "$(cat /etc/dora/token)"
#define ANGER_CERT     "$(awk '{printf "%s\\n", $0}' /etc/dora/cert.pem)"

Still to do, once: approve this machine as an exit node in the Tailscale admin console (see README.md).
EOF
