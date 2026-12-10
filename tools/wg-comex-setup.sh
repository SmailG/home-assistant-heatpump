#!/bin/bash
# Make the Odroid a COMEX WireGuard peer (odroid-comex, 10.88.0.11) that routes ONLY the RS485 sniffer (10.88.0.10/32).
# Run once as root: sudo bash /tmp/wg-comex-setup.sh
# The private key is generated here and never leaves this machine; only the public key is printed.
# ZeroTier and every other route stay as they are. Undo: systemctl disable --now wg-quick@wg-comex; rm -r /etc/wireguard
set -euo pipefail

apt-get install -y wireguard-tools

install -d -m 700 /etc/wireguard
if [ ! -s /etc/wireguard/odroid-comex.key ]; then
  (umask 077; wg genkey > /etc/wireguard/odroid-comex.key)
fi

cat > /etc/wireguard/wg-comex.conf <<'EOF'
# COMEX WireGuard peer odroid-comex: reaches only the heat-pump RS485 sniffer (10.88.0.10) through the hub.
[Interface]
Address = 10.88.0.11/32
PostUp = wg set %i private-key /etc/wireguard/odroid-comex.key

[Peer]
PublicKey = GTHJ/CbCOGT/vBUnzW+ZWl2N4f7mxXiQJqdSJhIwkzc=
Endpoint = 129.159.29.27:51820
AllowedIPs = 10.88.0.10/32
PersistentKeepalive = 25
EOF
chmod 600 /etc/wireguard/wg-comex.conf

systemctl enable --now wg-quick@wg-comex
echo "PUBLIC KEY: $(wg pubkey < /etc/wireguard/odroid-comex.key)"
ip route get 10.88.0.10
