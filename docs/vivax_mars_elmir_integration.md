# Elmir's Vivax heat pump (Midea Mars): Home Assistant integration notes

**Separate from the Power World pump.** Everything about the owner's own PW060-DKZLRS-E lives in the `heatpump_*` documents. This file
is the only place for Elmir's unit. Nothing here is wired into `pw_heatpump`, `hp_analyse.py` or the Power World dashboard, and the
Power World rules (one write a night, the watchers, the param timeline) do not apply to this unit until something is actually connected.

Research done 2026-12-17 01:30 to 01:45 CET (web sources and a read-only probe from the Odroid). State line: **Elmir already runs the pump
in a Home Assistant on his own PC (owner, 12-17 01:58); it records nothing while the PC is off or asleep, which is why it moves to the Odroid.
His PC reads it over Modbus through an EBYTE Wi-Fi RS-485 gateway, the vendor of the Ethernet gateway at Raduša 3 (192.168.0.33, Modbus TCP on 502; owner, 12-17 02:04).
EBYTE's Wi-Fi model NA611 ships in AP mode, TCP server at 192.168.1.1 port 8888 (manualslib, NA611 S manual), the same address as Elmir's router:
if the gateway still runs its own access point, his PC can reach it only while joined to that Wi-Fi (unchecked: his model and settings).
The gateway is not found from the Odroid (section 3); its IP, port and network are the next fact needed.**

## 1. The unit

| Item | Value | Source |
|---|---|---|
| Vivax model | HPM-120CH350AEMA R290-3 (AEMA series, 26 / 30 / 35 kW, three-phase) | Vivax heat pump catalogue 2025 |
| Midea original (catalogue match) | Mars MHC-V35WD2RN7 | Mars brochure HM-M202402V1; Sinclair "Mars Series 26-35kW" manual |
| Matching figures | 1384 × 1816 × 523 mm, 260 / 285 kg, R290 2.9 kg, 8400 W input and COP 4.17 at A7W35, DN32, flow switch 0.87 m³/h, heating water 25 to 85 °C | both catalogues |
| Compressor | EVI scroll, inverter | Mars brochure |
| Controller | Colour touch wired controller, built-in Wi-Fi, Midea SmartHome app, Modbus | midea.bg product page; Mars brochure |

**Lowest speed** (owner, 2026-12-28 05:42): Elmir's pump, which the owner called a Philips / Midea R290 larger than the Power World unit, "modulates down to 25hz even". Not confirmed: the Mars engineering manual V7 gives no frequency; it lists 100 % as 35 kW and a table minimum of 37.5 %, 13.1 kW (research 12-28, Power World findings 05:52).

It is not the M-Thermal Arctic (4 to 16 kW, twin rotary). The smaller Vivax AENA series is that family. Confirm the match on the
nameplate when someone is at the unit (the Vivax plate usually carries the Midea model code too).

## 2. Integration options

| Option | What it is | Verdict |
|---|---|---|
| Modbus RTU on the wired controller (H1 / H2) through an RS-485 gateway, read by HA core `modbus` or the `heatman` custom integration (NetoSimoes/ha-heatman) | Manufacturer-documented BMS port: Mars manual Annex 3, "H1 and H2 are the Modbus communication ports", 9600 8N1, Modbus RTU, slave address = "HMI address for BMS" (serviceman menu 16.1) | **First choice.** No cloud, no token, no firmware dependency. Gives frequency, water in/out, T3 / T4 / Tp / Th, pressures, flow, kWh, power, COP |
| Midea LAN protocol: HA core `midea` (2026.8+, the former `midea_ac_lan` by wuwentao), device type C3 "Heat Pump Wi-Fi Controller" | Local TCP 6444 to the controller's Wi-Fi module; needs a token / key fetched once from the SmartHome cloud | Zero hardware, so try it first as a probe. Core exposes far fewer C3 entities than the HACS fork (home-assistant discussion #5673); the fork stays installable through HACS. Risk: a 2026 R290 unit could not get a token (midea_ac_lan issue #1143, error 3201, NetHome Plus account), no resolution on record |
| georgezhao2010/midea_ac_lan | The original repository, HA 2022.5 era, unmaintained | No |
| mkroiss/midea-thermal-artic-r290-modbus | HA `modbus:` YAML, dashboard and a full register dump from one 10 kW Arctic behind an Elfin EW11-A | Not for installing; a register reference |

### Why the Arctic register map should fit the Mars

The wired controller's register 190 ("hydraulic module sub-model") enumerates 0 = R32-P, 1 = Aqua, 2 = C-R32-P, 3 = R290-A, 4 = R290-N,
5 = C-R290-A, 6 = C-R290-N, 7 = R32-A, 8 = C-R32-A, **9 = R290-M**, 10 = R32-H (mkroiss `register_dump.txt`; heatman's profile lists 3, 4, 9).
One controller firmware serves the whole family, Mars included. **Unchecked:** the Mars manual's own Annex 3 table body was not readable in the
PDF text extract; only its header was. The one expected difference is the heating setpoint ceiling: registers 203 / 204 (T1s heating upper /
lower limit) read 55 / 25 on the Arctic and the Mars allows 85. heatman's `midea_mthermal_a.yaml` caps the heating setpoint number at 65 and
would need that raised.

### Modbus hardware

- Two screw terminals H1 / H2 on the wired controller backplate (BUS A+ to H2, B− to H1 per the Planet Devices quick start for the
  M-Thermal; the Mars manual shows the same "E A+ B− Modbus" block on the controller). The controller must stay connected to the unit.
- Gateway: Elfin EW11-A (Wi-Fi) or a Waveshare RS485-to-Ethernet, in Modbus TCP ↔ RTU mode, serial 9600 8N1, TCP 502, fixed IP on Elmir's
  subnet. An ESPHome `modbus_controller` node is the alternative (Mosibi/Midea-heat-pump-ESPHome has Midea configs); unlike the Power
  World sniffer this is a proper master on a slave port, so writes are allowed by design.
- Bulk reads work for registers 0 to 22 and 100 to 199; 200 to 290 are read one at a time (mkroiss). Negative temperatures are 16-bit
  two's complement; 32-bit values are high × 65536 + low, ÷ 100.

## 3. Network, as read from the Odroid 2026-12-17 01:4x

Elmir's home and the Raduša house share a routed VPN; they are different subnets.

| Fact | Reading |
|---|---|
| Odroid address | 192.168.0.117 (eth0), default route via 192.168.0.1 |
| Elmir's subnet | 192.168.1.0/24, reached through 192.168.0.1 (no direct route on the Odroid); 192.168.1.1 answers ping in 3 ms |
| Hosts answering ping on 192.168.1.x | .1, .5, .24, .252, .254 |
| Ports open on those hosts | .5:80, .24:80; none has TCP 6444 (Midea LAN) or 502 (Modbus TCP) |
| Gateway default ports on 192.168.1.1–254 (EBYTE 8887 / 8888, USR 8234 / 23 / 26 / 20108, 4196, 8899, 10123), 12-17 02:1x | none open |
| 192.168.1.5 | a TP-Link WR740N / WR741ND (HTTP realm): a second router; anything behind its NAT is invisible from here |
| Modbus gateways on the Odroid's own LAN (192.168.0.x, port 502) | .32, .50 (Siemens-style web), .33 (HTTP realm "EBYTE"), .51 (telnet + 502, realm "USER LOGIN"), .55 |
| Full TCP scan of 192.168.1.1–254 (not only ping responders), ports 6444 / 8123 / 502 / 80, 12-17 02:0x | only .5:80 and .24:80 open (the control: the scan does find open ports); no 6444, no 502, no 8123 (Elmir's PC HA off or on another subnet at that hour) |
| Midea discovery (`midealocal.discover`, directed to the broadcast address and to every host) | nothing found |
| HA container network | Docker bridge `homeassistant_default`, not host: UDP broadcast discovery does not even reach the Odroid's own LAN |

Consequences:

- Either path is reachable from HA once the device or gateway has a fixed IP on 192.168.1.x. Devices are added by IP, never by discovery.
- The pump's Wi-Fi module is not on 192.168.1.x today: not paired (Midea controllers join a network only through the app's Smart Link step),
  or on a separate SSID. Unchecked: whether the router returns UDP discovery replies across the tunnel; the TCP 6444 check does not depend
  on that and also found nothing.

Probe commands (read-only, from the Odroid; the library is already in the HA image):

```bash
ssh odroid 'docker exec homeassistant python3 -c "
import asyncio
from midealocal.discover import discover
print(asyncio.run(discover(ip_address=\"192.168.1.X\")))"'
ssh odroid 'timeout 2 bash -c "echo > /dev/tcp/192.168.1.X/6444" && echo 6444 open'
```

## 4. Next steps (owner follows up with Elmir; no outcome recorded by 12-26)

The path is decided by what Elmir already has: Modbus RTU from the controller through an EBYTE Wi-Fi gateway, working in HA on his PC.
The Midea LAN and cloud options in section 2 are not needed while that runs.

**From Elmir (one message):**

1. The gateway's model (label; NA611 is the likely Wi-Fi model, unchecked), its current IP, port and Wi-Fi mode (AP or STA), from its web page.
2. Which Wi-Fi his PC is on, and whether his PC sits behind the TP-Link at 192.168.1.5 (its own subnet) or on 192.168.1.x directly.
3. A copy of the `modbus:` block (or the heatman profile) his PC's HA uses: registers, slave address, scan interval. No secrets in it.
4. Whether he wants the history from his PC's HA kept (the recorder database can be imported once).
5. Nameplate photo, to confirm the Midea model code (section 1).

**What Elmir changes in the gateway's web page:**

| Setting | Value | Why |
|---|---|---|
| Wi-Fi mode | STA (client) on his main home Wi-Fi | in AP mode it is reachable only from a device joined to its own Wi-Fi |
| IP | static on 192.168.1.x, outside the router's DHCP pool, never .1 (the router) | HA connects by IP; the NA611 factory address 192.168.1.1 collides with his router |
| Network protocol | Modbus TCP server (Modbus gateway, TCP ↔ RTU), port 502 | as the Raduša 3 EBYTE (192.168.0.33 answers on 502) |
| Serial | 9600, 8 data bits, no parity, 1 stop bit | the Mars manual's BMS port (Annex 3) |

**On the Odroid, once the gateway answers:**

1. Probe from the Odroid: `ssh odroid 'timeout 2 bash -c "echo > /dev/tcp/192.168.1.X/502" && echo open'`, then read one register
   (read-only; e.g. 101 water outlet on the Arctic map) to confirm slave address and map.
2. Decide where it runs (owner decision, open): a **separate HA container** on the Odroid (recommended: Elmir's changes and restarts never
   touch the Power World HA or its recorder; own users; costs memory on the Odroid) or the existing HA with its own dashboard and user.
3. Move his `modbus:` configuration with only host and port changed; config check, restart, entities read.
4. His PC's HA stops polling the gateway the same hour (two Modbus TCP clients on one RTU line collide).
5. Optional: import his PC's recorder history.

## Older options, kept for reference

- Midea LAN probe (core `midea`, TCP 6444) and SmartHome pairing: only if the Modbus path fails. No 6444 found on 192.168.1.x (section 3).

## Sources

- Vivax catalogue 2025: vivax.com/wp-content/uploads/2023/01/ENG_Dizalice-topline_Katalog_2025-LQ-WEB-3.pdf
- Midea Mars brochure: midea.com/content/dam/midea-aem/de/hvac/luft-wasser-wärmepumpen/mars-serie/Mars-Series-Brochure-HM-M202402V1.pdf
- Ebyte NA611 S manual (factory AP mode, TCP server 192.168.1.1:8888): manualslib.com/manual/3000762/Ebyte-Na611-S.html (page 23)
- Mars service manual (Modbus address DIP S3, HMI address for BMS): doc.entratek.de/Midea_R290_Mars_Service-Manual.pdf
- Mars installation manual with Annex 3 Modbus mapping table (Sinclair Yukon rebrand): sinclair-solutions.com, `sinclair_OIM_yukon_monoblock_SMHM-260_400P-3_en.pdf`
- Planet Devices M-Thermal R32/R290 Modbus quick start (H1 / H2 polarity): planetdevices.com, `Midea_M_Thermal_Quick_Start_Guide_V02.pdf`
- github.com/mkroiss/midea-thermal-artic-r290-modbus (`register_dump.txt`, `resources/midea-modbus-protocol.pdf`)
- github.com/NetoSimoes/ha-heatman (`docs/target/midea-mthermal.md`, `hardware-mthermal.md`, profile `midea_mthermal_a.yaml`)
- github.com/wuwentao/midea_ac_lan (`doc/C3.md`, issue #1143); home-assistant.io/integrations/midea; github.com/orgs/home-assistant/discussions/5673
- github.com/Mosibi/Midea-heat-pump-ESPHome
