#!/bin/sh
# Faster UDP forwarding for an exit node (tailscale.com/s/ethtool-config-udp-gro)
dev=$(ip -o route get 1.1.1.1 | sed -n 's/.* dev \([^ ]*\).*/\1/p')
exec ethtool -K "$dev" rx-udp-gro-forwarding on rx-gro-list off
