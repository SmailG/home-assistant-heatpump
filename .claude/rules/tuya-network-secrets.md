# Tuya, network and secrets

Applies to every session (no `paths`): the credentials and the link are met through `ssh` and tool runs, not file edits.

- **`config/secrets.yaml` (mode 600) holds the Tuya project Access ID and Secret; the Mac copy is in Keychain service `tuya-openapi`.** Never
  print them. `tools/shadow_read.py` loads them inside the container and prints only the arrays.
- **Query parameters in a signed Tuya URL are sorted by name,** or Tuya answers `1004 sign invalid`.
- **The IoT Core extension expires 2027-06-02:** renew it or the controls stop (logging continues).
- **The free quota is about 80k calls a month; this setup uses about 3.7k** (15-min shadow poll plus tokens): keep polling slow.
- **Home Assistant is used over ZeroTier** (network `f40342c29e74f7ce`), though its port 8123 listens on the LAN and WireGuard addresses too (12-31). The RS485 sniffer is a COMEX WireGuard peer
  (`hp-rs485-sniffer`, 10.88.0.10, owner 2026-12-10 12:43): add or remove it with comex-server `wg-add-peer.yml` or the NOC `/wireguard` screen, never with
  `wg set`. Its private key is in `docs/secrets.yaml` (git-ignored) and `~/.config/hp-sniffer/`, never printed.
- **"Host is down" for 10.121.16.152 from the Mac has been the ZeroTier link every time** (the Odroid's uptime unbroken, the recorder
  complete): wait and restart nothing. A read that hangs can also be this Mac asleep on battery (12-27, `pmset -g log`).

What triggered this: `docs/heatpump_tuya_device_and_hosting.md`; `docs/heatpump_findings_2026-12-04_cycling.md` entry 2026-12-07 15:40
(link drops).
