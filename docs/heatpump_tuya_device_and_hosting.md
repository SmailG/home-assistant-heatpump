# Tuya device, network and hosting

What the pump is to Tuya, how it can be reached, and how the Home Assistant host is set up. The pump itself
(manuals, settings, faults) is in `heatpump_manuals_and_parameters.md`; the data points in `heatpump_dp_map.md`.

## The pump in Tuya

| Item | Value |
|---|---|
| Device ID | `bf5cdb699289878caesovl` (also in `configuration.yaml`) |
| Product ID | `74jzzoqr2ghxyu1p` |
| Model / category | `PW58410` / `znrb` (heat pump) |
| Name in Smart Life | "My house heat pump" |
| Added to Tuya | 2024-10-11 |
| Cloud data points | Only DP 1 `switch` and DP 6 `temp_unit_convert` are described in Tuya's cloud model. All telemetry is in the raw DPs 101 and 140, which is why `pw_heatpump` exists. |
| Local access | `support_local: true` |
| LAN address (home) | by DHCP, TCP 6668; MAC `fc:67:1f:32:7d:3f`. It was `192.168.68.51` on 12-09; on 12-26 that address belongs to the RS485 sniffer: look the MAC up (`arp -an`) |
| Device time zone | +02:00 rather than +01:00. Cosmetic: logging is not affected. |
| Community reference | `eksek/PowerWorld-PW-Tuya-HA-MQTT` on GitHub, same product ID |

The **local key** (the encryption key for local access) appears in Tuya, Xtend Tuya and localtuya diagnostics
exports. Those exports sit in `private/tuya-exports/` in the repo checkout, which git ignores; the key
is never copied into a tracked file. Re-pairing the pump in Smart Life
issues a new key.

## Tuya cloud project

- iot.tuya.com, project "Home Assistant", Central Europe data centre, simple-mode Access ID/Secret
  (`secrets.yaml`, never printed).
- **Access token:** Tuya hands every caller the same token with its remaining life (two requests 1 s apart, 2026-12-31 03:55), so two calls
  refused together cannot cancel each other's. A refused token gives code 1010. Since 12-31 06:38 `api.py` then asks for a new one, repeats the call once
  and logs a warning; no real refusal has been seen since (findings 12-31 03:57, 06:42).
- The IoT Core extension expires **2027-06-02**. Without it the controls stop; logging through the core
  `tuya` integration's stream continues.

## Local mode (not used)

Local mode means HA talks to the pump directly at its LAN address, port 6668. The pump is on the home LAN and
the Odroid is at another site, so the Odroid cannot reach it unless the home LAN is routed into ZeroTier.

| Option | What it takes | Verdict |
|---|---|---|
| A. Cloud path (current) | Nothing | In use. Depends on the internet and Tuya's cloud. |
| B. Home bridge into ZeroTier | An always-on device at home on ZeroTier with IP forwarding, plus a managed route for `192.168.68.0/24` via it in ZeroTier Central | Enables local mode on the Odroid; one more device to maintain |
| C. HA (or a local reader) at home | The same always-on home device runs HA, or forwards to the Odroid | Simplest, if a home device is added anyway |

With B or C in place: reserve the pump's IP in DHCP (MAC above), find its Tuya protocol version (3.3, 3.4 or
3.5) with a `tinytuya` scan, add a local `tinytuya` listener for DPs 101 and 140 to `pw_heatpump` with the
cloud stream as fallback, and enter the local key in HA directly (never in a chat or this repo).

## Host (Odroid M1S)

- HA lives on the NVMe at `/srv/nvme/docker-apps/homeassistant`, not under `~`: the root filesystem is the
  58 GB eMMC, and the NVMe takes the database writes. Docker's data root is on the NVMe too. `/srv/nvme`
  is root-owned; the app directory belongs to `odroid`.
- `compose.yml`: `mem_limit: 1g` is a RAM cap (HA idles around 640 MiB; over the cap the process is
  killed and Docker restarts it), `restart: unless-stopped`, Docker starts at boot. The Odroid also serves
  `cms.comex.ba` and a GitHub runner, so the cap protects them.
- Recorder: `commit_interval: 30` (fewer writes; up to 30 s of data lost on a crash), `purge_keep_days: 60`.
- macOS `._*` files must not reach the config: two of them once broke HA's blueprint YAML parsing.
- After an HA update, check that `sensor.heat_pump_*` still update: `pw_heatpump` uses an internal of the core
  Tuya integration (`entry.runtime_data.manager.mq.add_message_listener`).

## Network access

- UI, reached over ZeroTier: `http://10.121.16.152:8123`, network `vpn-1` (`f40342c29e74f7ce`). If the Odroid
  seems down from the Mac, check ZeroTier membership first (`zerotier-cli join f40342c29e74f7ce`).
- On the Odroid's own LAN it is `http://192.168.0.117:8123` (DHCP; no reservation known). Only a request from
  the Odroid itself has been tested. Port 8123 listens on every address of the host (0.0.0.0, read 2026-12-31), so it answers on the LAN and on the
  WireGuard address 10.88.0.11 as well, as far as the firewalls between allow; nothing limits it to ZeroTier.
- The Odroid is COMEX WireGuard peer `odroid-comex` (10.88.0.11, interface `wg-comex`, `wg-quick@wg-comex` at boot, owner 2026-12-10),
  routing **only** the RS485 sniffer 10.88.0.10/32 through it; its route to the rest of `10.88.0.0/24` still goes over ZeroTier to the
  hub. Setup: `tools/wg-comex-setup.sh` (root). Home Assistant itself is used over ZeroTier.
- Host `ss` does not show remote clients of a published container port (Docker DNAT): check inside the
  container or with conntrack before concluding nobody is connected.

## A throwaway Home Assistant on the Odroid

To see what an automation or a restart does without the live instance or the pump: run the live container's own image with no network and a
synthetic configuration, read `docker logs` or its recorder database, then remove the container (`docker rm -f ha_scratch`).

```bash
I=$(docker inspect -f '{{.Config.Image}}' homeassistant)
docker run -d --pull never --network none --name ha_scratch -v /tmp/ha_scratch/configuration.yaml:/config/configuration.yaml:ro "$I"
```

`--network none` is what keeps it away from the pump and Tuya. Used for a queued run's stale variables (findings 12-25 13:00) and how removed and
broken automations differ in the recorder (12-26 16:06). The double start count after a restart (12-25 08:38) was reproduced with `hass` from a
throwaway venv on the Mac instead.

## The Mac copy

`~/docker-apps/homeassistant` on the MacBook is the pre-migration install (2026-12-02), stopped, still there
on 2026-12-26 as a rollback. Never start it while the Odroid instance runs: both would refresh the same
Tuya session tokens. To roll back: `docker compose down` on the Odroid, `docker compose up -d` on the Mac;
history recorded on the Odroid meanwhile is not merged back.
