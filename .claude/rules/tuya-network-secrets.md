# Tuya, network and secrets

Applies to every session (no `paths`): the credentials and the link are met through `ssh` and tool runs, not file edits.

- **`config/secrets.yaml` (mode 600) holds the Tuya project Access ID and Secret; the Mac copy is in Keychain service `tuya-openapi`.** Never
  print them. `tools/shadow_read.py` loads them inside the container and prints only the arrays.
- **Query parameters in a signed Tuya URL are sorted by name,** or Tuya answers `1004 sign invalid`.
- **The IoT Core extension expires 2027-06-02:** renew it or the controls stop (logging continues).
- **The free quota is about 80k calls a month; this setup uses about 3.7k** (15-min shadow poll plus tokens): keep polling slow.
- **Remote access is ZeroTier only** (network `f40342c29e74f7ce`). Never route this setup through the COMEX WireGuard mesh or comex-central.
- **"Host is down" for 10.121.16.152 from the Mac has been the ZeroTier link every time** (the Odroid's uptime unbroken, the recorder
  complete): wait and restart nothing.

What triggered this: `config/heatpump_tuya_device_and_hosting.md`; `config/heatpump_findings_2026-12-04_cycling.md` entry 2026-12-07 15:40
(link drops).
