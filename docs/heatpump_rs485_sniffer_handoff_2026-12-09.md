# RS485 sniffer — session handoff (2026-12-09 18:00 CET)

Handoff from session `home-assistant-heatpump-6b` to `home-assistant-heatpump-fd`.
Goal: get a **passive, receive-only** RS485/Modbus tap at the indoor display working, to read the
real suction-superheat margin (register `0x0028`, low-pressure saturation ×0.1) that Tuya rounds to
whole degrees. Hardware: **LilyGO T-CAN485** (ESP32 + MAX13487E auto-direction transceiver) flashed
with ESPHome, listening on the display↔outdoor-board Modbus bus (9600 8N1).

## State now (2026-12-31): read this first; everything from "Board state on 12-09" down to the 12-10 entries is the 12-09 log

- **The tap works.** A/B sit on CN1's captive cable, yellow / blue wires, GND on the white wire; the display's spare screw terminals carry nothing (10:00–10:11,
  RO idle); on CN1 RO shows about 530 edges a second (10:28). The display polls slave 1 with three blocks (0x0000 × 63, 0x003F × 310, 0x7FF0 × 10) about every 2.4 s.
- **Firmware:** `docs/heatpump_rs485_sniffer.yaml` with `docs/heatpump_rs485_decode.h` decodes every CRC-valid block 0x0000 reply into Home Assistant entities and flags;
  fast readings (`10 s`) and slow readings (`30 s`: pump speed, powers, currents, fan, DC bus, unmapped registers) publish synchronously from one frame via `hp::frame_gate` and `hp::due_gate`, forcing an immediate flush on compressor start/stop or defrost transitions (OTA 12-18 15:3x over `10.88.0.10`, replacing per-sensor `hp::due` timers that caused `5–10 s` transition skew across stops). Raw frame traces can be parsed with `tools/sniffer_trace.py`. Receive-only: no `modbus`, no `uart.write`.
  Since 12-18 03:40 (`docs/components/gree_relay/`, OTA over 10.88.0.10) the same image also relays Gree/EWPE UDP 7000 by adapter MAC onto the home LAN, for the Odroid (10.88.0.11) only since 12-25. A scan and a status read of `502cc69f27a9` came back through that address, and block 0x0000 frames were still arriving about every 2.4 s.
  Reflash over Wi-Fi (OTA 3232) or the Mac's USB.
- **Where it runs:** powered permanently from CN1's red (12 V) / white (GND), the display's 12 V, since 12-16 23:31 (owner 23:36; the pump was off 23:04:23 to 23:34:36 for the wiring; bus replies 25 / min from 23:31; findings 12-16 23:4x). Before that it ran on the Mac's USB (continuous capture `tools/sniffer_capture.py`, `logs/sniffer/stream/`, git-ignored) or a power bank, and was off the bus from 12-11 13:06 to 12-16 23:31. Home Assistant reaches it over
  COMEX WireGuard (peer `hp-rs485-sniffer` 10.88.0.10; the Odroid is peer `odroid-comex` 10.88.0.11, routing only 10.88.0.10/32; `tools/wg-comex-setup.sh`).
  Twenty-one `*_best` sensors (one stream per reading, 12-11) take the bus while it reports ≥ 10 replies a minute, else Tuya, with the Tuya history merged in; every consumer reads them. Merged and not-merged pairs: reference doc § Modbus protocol; `hp_analyse.py pairs` decides, `hydro` prints the bus superheat.
- **The crashes:** the 12-09 boot loops were on the power bank; the same UART build runs on the Mac's USB with the same traffic. A supply cause is the best fit (unchecked against
  the power bank itself); the 10:28 freeze came with a USB-C the owner then found loose. The 5 V-RO latch-up hypothesis was never settled and RO to GND was never measured here.
  /RE high does not mute RO (the MAX13487E AutoDirection keeps the receiver on).
- **Registers identified since:** 0x0032 is the machine current ×0.1 A (equals Tuya DP 140[2]); 0x002D is not the Tuya heatsink (2 K apart).
- **Open:** registers 0x0036 / 0x0037 unidentified (tracker item 23). The heater flags were read 12-27 (chassis flag on in the cold, through runs too; backup-heater flag on in every defrost and only then, findings 12-27 14:43) and the floor superheat by bus 12-18 and 12-31 (tracker item 22). The merged readings' raw entities are no longer recorded (12-11 08:29, tracker item 24).
  What is built and how to read it: reference doc § Modbus protocol.

## SAFETY — do not break this
- **Receive-only, always.** The MAX13487E asserts its driver ONLY when TX (GPIO22) sends data.
  Never add a `modbus`/`modbus_controller` master or any `uart.write` — that makes the board a
  second master on a single-master bus → **Er 09** fault on the pump.
- Never write to the pump bus. This board only listens.

## Board state on 12-09 (superseded by State now)
- **Board IP:** use the mDNS name, the address drifts (`192.168.68.51` on 12-25; `.58` was then the Mac's own) (mDNS `hp-rs485-sniffer.local`; it has drifted across the /24 when
  power was unstable — re-resolve with `dns-sd -G v4 hp-rs485-sniffer.local`).
- **API `:6053` is OPEN and PLAINTEXT right now** (the board rolled back to an earlier scratch build
  that had no encryption). Connect with `esphome logs <cfg> --device hp-rs485-sniffer.local` — no key needed.
- **OTA `:3232` is open** — full remote reflash works, no USB needed.
- **Running firmware:** a rolled-back scratch build = transceiver powered (GPIO16/19/17 on) but
  **no UART sniffer** → it is stable but captures nothing. (ESP-IDF app-rollback reverts any crashing
  build to the last good one within 60 s; see below.)
- **Committed config** `docs/heatpump_rs485_sniffer.yaml` is the canonical **encrypted-API** full
  sniffer (restored). The board is NOT running it (it crashes — see below).
- The scratch test configs of 12-09 are gone (temporary folder); the important ones are reproduced below.

## Hardware / wiring (12-09; corrected 12-10: the live bus is CN1 yellow / blue, not the spare A/B terminals)
- Display = wired controller **PWS8410**, board **CC1247 / C20231117**, Modbus **master**; outdoor
  board **CC1010B** = slave. Captive cable display↔outdoor runs on connector **CN1**.
- **CN1 is a 4-pin connector: `12V`, `GND`, `A`, `B`** (silkscreen `12V`/`GND` legible; the captive
  cable carries all four — this is the live bus, NOT the display's spare screw terminals).
- **Cable colors (owner read at the unit):** 12 V = **red**; **GND = the white wire next to red**.
  A/B = the other two. (Owner should still meter: white→~0 V, red→~12 V, confirms SELV.)
- (12-09, replaced by CN1 yellow / blue on 12-10.) The owner wired the board to the **bottom spare A/B screw terminals** (soldered to the board) and
  took **GND from the CN1 white wire**. Connecting GND is what made the tap go live (see Finding 1).
- **Power (since 12-16 23:31): CN1 red / white, the display's 12 V, permanent** (findings 12-16 23:4x); no USB supply is needed. The earlier power-bank instability was a **loose power cable** (owner fixed the
  board's position), not auto-cutoff.
- **Supply from the bus itself (looked up 12-14 00:58, owner's question):** the T-CAN485 has a 2-pin DC screw terminal rated 5–12 V
  (LilyGO product page and GitHub README; Tinytronics lists 7 V minimum on the terminal, and the Battery-Emulator wiki notes boards that are
  not stable at 5 V on it, so 12 V is the intended input). CN1's red (12 V) and white (GND) feed the board directly, no converter
  (the board's regulator makes its 5 V); that is the supply in use since 12-16 23:31. The findings record "CN1 red / white" and not which board terminal, nor a metered
  red-against-white voltage or a rail check under the ESP32's Wi-Fi bursts (unchecked); the board has stayed up from 23:31 (bus replies 25 / min). The display's spare
  screw terminals carry nothing, so power as well as A/B comes from the captive cable's conductors.

## Pins (authoritative, LilyGO pin_config.h, branch arduino-esp32-libs_v3.0.1)
- `ME2107_EN GPIO16` → HIGH powers the RS485 boost (mandatory, else transceiver dead)
- `RS485_EN/SHDN GPIO19` → HIGH (transceiver awake)
- `RS485_RE GPIO17` → driven HIGH in on_boot (per LilyGO RS485.ino example). NOTE: the committed
  config's top comment legend says LOW enables RX while on_boot drives it HIGH — a stale-comment
  contradiction never resolved; the "receive enable" polarity is unverified and worth re-checking
  against the datasheet, but it is NOT the crash cause (bare reception crashes regardless).
- `RS485_RX GPIO21`, `RS485_TX GPIO22`

## 12-09 blocker: the crash (bisected on 12-09 over about 11 OTA cycles; history, see State now for the cause)

Every build that **powers the transceiver AND runs the UART reading the live bus** resets within
~seconds and ESP-IDF rolls it back. Bisection results (all over WiFi/OTA):

| Build | Transceiver | UART reading real data | Result |
|---|---|---|---|
| minimal (wifi+api+ota only) | off | no | **boots, stable** |
| + UART only (no on_boot) | **off** (RO inactive) | no real data | **boots, stable** |
| + GPIO outputs declared, not turned on | off | no | **boots, stable** |
| + on_boot turns pins on, **no UART** | **on** | no | **boots, stable** |
| full / robust(INFO) / byte-counter / reduced-WiFi-power / **bare-RX-no-processing** | **on** | **yes** | **crash → rollback, every time** |

**Ruled out as the cause:** per-frame logging volume (byte-counter build with one log line / 3 s still
crashed), WiFi TX current (`output_power: 8.5dB` didn't help), software processing (bare RX with no
debug/no drain still crashed), flash/NVS corruption (minimal build is perfectly healthy), encryption.

**What it is:** a **peripheral/signal-level reset** the moment the UART peripheral receives the live,
GND-referenced signal. The exact reset reason (brownout / panic / watchdog) prints **only on the
board's USB serial (UART0) at the instant of the crash** — invisible remotely because the network API
dies with the board. That serial line is the one piece of evidence we do not have.

### Finding 1 (the win): the tap is LIVE
The board only began crashing the instant real data flowed (right after GND-on-white was connected).
A dead line cannot cause a reception-triggered reset. **So GND-on-white worked; frames are arriving.**

## 12-09 next steps (done or moot)
1. **Swap A and B at the terminal** (10 s, owner at the wall). If polarity is reversed, the UART sees
   an inverted idle / continuous framing-error storm, which can reset the ESP. Re-flash the committed
   full config over OTA and re-check `:6053` + stream logs. This is the cheapest shot and may fix it.
2. **One 30-second USB serial capture** (`esphome logs docs/heatpump_rs485_sniffer.yaml` with the
   board on USB — port appears as `/dev/cu.usbserial-*`). The serial console prints the panic /
   "Brownout detector was triggered" / watchdog line that the network cannot show. This is the
   definitive diagnosis if the A/B swap doesn't clear it.
3. Hypotheses to check with that serial line: (a) over-voltage on GPIO21 if the MAX13487E RO swings
   to the 5 V boost rail (ESP32 GPIO is 3.3 V) — but note the "transceiver-on, no-UART" build drove
   GPIO21 with the same signal and survived, which argues against a pure level issue; (b) a
   framing-error ISR storm from wrong polarity or a noisy/floating line.

## How to drive the board remotely (no wall)
```bash
cd /Users/smail/Documents/Projects/home-assistant-heatpump
# locate it (IP drifts):
dns-sd -G v4 hp-rs485-sniffer.local            # or: for i in $(seq 40 90); do nc -z -G1 192.168.68.$i 6053 2>/dev/null && echo .$i; done
# stream logs (plaintext API right now):
esphome logs <config.yaml> --device hp-rs485-sniffer.local
# reflash over the air:
esphome run <config.yaml> --device hp-rs485-sniffer.local --no-logs
```
ESPHome is installed via pipx on Python 3.12 (`esphome` on PATH; 2026.11.2). `docs/secrets.yaml`
(gitignored) holds wifi_ssid/password + api_encryption_key.

### Flood-proof byte-counter build (best "is it alive" probe once it stops crashing)
If you get it to survive, this confirms frames without a logging flood — logs `drained N bytes / 3s`:
```yaml
# scratchpad/sniffer_count.yaml — adds to the minimal+on_boot+output config:
uart:
  id: rs485_bus
  rx_pin: GPIO21
  tx_pin: GPIO22
  baud_rate: 9600
  rx_buffer_size: 2048
interval:
  - interval: 3s
    then:
      - lambda: |-
          int n = 0; uint8_t b;
          while (id(rs485_bus).available() && n < 4096) { id(rs485_bus).read_byte(&b); n++; }
          ESP_LOGI("rs485", "drained %d bytes in last 3s", n);
```

## 12-09 plan for captured frames (done 12-10 12:10–13:14)
Decode Modbus RTU against the board register map (`docs/heatpump_modbus_protocol_CC1010B_v1.0.pdf`,
reference doc § Modbus protocol). The display's **request** frames carry the register address in
bytes 3–4 — confirm it polls `0x0028`; the **response** frames carry the value. Build a decoder
(Python, CoolProp for R290 saturation, in the `hp_analyse.py` style) or an ESPHome Modbus parser to
expose the real superheat margin. Active polling of registers the display never requests, or any
write, is a **separate** decision (single-master bus — would need the display's cooperation).

## 12-09 housekeeping (history; the CN1 pinout is in the reference doc § Wiring facts)
- This handoff and the committed sniffer config restore are uncommitted. The ESPHome build cache
  (`docs/.esphome/`) and `docs/secrets.yaml` are gitignored.
- Earlier this session's doc updates (CN1 4-pin pinout, red=12V/white=GND) are described here but not
  yet folded into `docs/heatpump_manuals_and_parameters.md` § wiring — do that when convenient.

## Session fd, 18:05–18:30 (continuation)

**Pump check first:** no fault row since the transceiver went live (fault code 0, `sensor.heat_pump_faults` OK), the 16:42 and 17:30 runs normal.

**Datasheet (MAX13487E, 19-0740 Rev 1, p.11–13), read by a researcher agent:** /RE low = RO enabled; /RE HIGH = AutoDirection controls
the receiver, which is ON whenever the driver is off (driver on only while DI is low). So GPIO17 HIGH does NOT mute the receiver, and the
config's top-comment legend ("LOW enables RX") is the stale half of the contradiction; both polarities listen. /SHDN active-low (HIGH = run).
VCC 5 V ±5 %; RO VOH ≥ VCC − 1.5 V, i.e. RO swings to about 5 V; no 3.3 V-input note. DI has a weak 100 µA pull-up (driver off when DI
floats). Not found: the T-CAN485 schematic (the repo holds no schematic PDF), so whether RO reaches GPIO21 directly or through a divider is
unverified. The README names the boost ME2107A50M5G (5.0 V, inferred from the part name).

**Diagnostic build `sniffer_diag.yaml` (this session's scratchpad), NO UART:** stable base + `debug` reset-reason text sensor + a
`pulse_counter` (PCNT) on GPIO21 + a 50 ms `digitalRead(21)` sampler + GPIO17 alternated every 20 s; GPIO22 (DI) driven HIGH explicitly before the
transceiver is powered. Predictions: reset reason "Software reset", pulses > 0 in both /RE states, RO high > 90 % of samples.
**Result: it crashed like the UART builds.** OTA at 18:08 succeeded, the API never came up in 110 s; at 18:10 OTA :3232 was open and the API closed
(ESPHome safe mode), by 18:13 the board was off the network entirely (no ping, no mDNS, no OTA window through 18:30; a flash of the base image
`sniffer_base_debug.yaml` into the next window was attempted in a loop and never got one).
So: **any configuration of GPIO21 as an input (UART or GPIO/PCNT) with the transceiver powered resets the board; GPIO21 left untouched is stable.**
That narrows the cause to the pad itself, consistent with a 5 V RO level on a 3.3 V input once the pad's input buffer is enabled (hypothesis; the
reset reason is the test: a brownout or a hard reset with no panic points at the pad, a panic or watchdog at software).

**Board state now:** unreachable. Likely a tight crash loop of the diag image before Wi-Fi comes up (and possibly the power bank cutting off on
the low average draw). Recovery needs the owner at the board:
1. Power-cycle it. If it reappears (mDNS `hp-rs485-sniffer.local`, port 3232 open): flash `sniffer_base_debug.yaml` over OTA at once (it has no
   GPIO21 use and reports the reset reason); if only 3232 is open, that is safe mode and the same flash works.
2. If it does not reappear: plug it into the Mac over USB and run `esphome run sniffer_base_debug.yaml --device /dev/cu.usbserial-*` from the
   scratchpad (serial flash; also prints the boot log, which carries the reset reason of the previous crash: the one piece of evidence missing).
3. With the meter, measure RO (the MAX13487E pin 1) or GPIO21 against GND with the transceiver powered and the bus idle: about 5 V confirms the pad
   hypothesis; then a series resistor or a 2:1 divider (for example 1.8 kΩ series, 3.3 kΩ to GND) on RO → GPIO21 is the remedy, hardware, owner's decision.

**Safety unchanged:** receive-only in every build; GPIO22 driven HIGH explicitly in the new builds. The API on the scratch builds is plaintext on the house
LAN; the committed config stays encrypted. Scratch files: `/private/tmp/claude-501/s/963725693843/scratchpad/sniffer_diag.yaml`, `sniffer_base_debug.yaml`,
`secrets.yaml` (copied by path), logs `diag_build.log`, `diag_stream.log`, `base_build*.log`.

## 22:17–22:31: board back, base image also falls into safe mode, minimal image stable

| Time | Observation |
|---|---|
| 22:17 | Board answers ping, mDNS and OTA (3232); API (6053) closed: safe mode |
| 22:18 | `sniffer_base_debug.yaml` flashed by OTA (successful) |
| 22:18–22:28 | API never opens; at 22:23:11 OTA drops 11 s and returns (the 300 s safe-mode reboot), then safe mode again |
| 22:29 | `sniffer_min.yaml` (Wi-Fi, API, OTA only; no pin touched, transceiver unpowered) flashed by OTA |
| 22:29–22:31 | API and OTA open and steady past the 60 s good-boot mark |

What this settles: the ESP32 and its Wi-Fi are healthy. The base image, which leaves GPIO21 untouched but powers the transceiver
(GPIO16 boost enable, GPIO19 /SHDN) and drives GPIO22 / GPIO17, no longer reaches a normal boot, against the earlier result that the
untouched pin was stable. Cause not identified: no reset reason could be read (the API never opened). Candidates, all unchecked:
powering the transceiver now crashes the board (supply or RO into the pad); the added debug component; damage from the earlier runs.

Board state at 22:31: running `sniffer_min.yaml`, transceiver unpowered, nothing on the bus from the board. The next discriminating
step needs the owner at the board: USB serial (the console prints the crash and its reset reason) or a meter on RO / GPIO21 against
GND with the transceiver powered.

## 2026-12-10 07:37–07:53: on the Mac's USB, both images that crashed run stable

The owner plugged the board into the Mac (bridge "USB Single Serial", `/dev/cu.usbserial-58880033821`). Both images were flashed over serial with
the console recorded (`logs/sniffer/usb_base_20261210_0737.log`, `logs/sniffer/usb_diag_20261210_0746.log`, console part only).

| Image | 12-09 on the power bank | 12-10 on Mac USB |
|---|---|---|
| `sniffer_base_debug.yaml` (transceiver powered, GPIO21 untouched) | safe mode within about 11 s | 07:37:57 to 07:45, no reset; good-boot mark at 60 s, Wi-Fi −47 dBm, API 6053 open |
| `sniffer_diag.yaml` (GPIO21 input: pulse counter and level sampler, /RE toggled every 20 s) | reset within seconds | 07:46:22 to 07:53, no reset; good-boot mark 07:47:22 |
| Reset reason at boot | never read | power-on event (the flash); no panic, watchdog or brownout line in either capture |
| RO (GPIO21) | never read | high in every sample of all 84 five-second windows (82 full windows of 100, plus the first two, whose pulse count was not yet read); 0 pulses/min; both /RE states |

Reading: the supply differs between the two nights, and a sagging supply when the transceiver and the ME2107 boost power up fits both
crashes (the power bank's loose cable is on record above). The GPIO21 5 V hypothesis is not supported by this run. Not settled: RO idles high
with no edges at all, so either the bus was silent or the board is not on the bus now (owner asked, 12-10 07:48). Board left running
`sniffer_diag.yaml` on Mac USB at 07:53. Next: the same image on the original supply with the console attached, or a meter on the power
bank's 5 V under load.

### 2026-12-10 08:40: correction, the stable runs saw no bus data

The owner confirms the board's A/B are still on the bus (08:38 "Yes"). The 12-09 bisection above records that every crash came the moment
the UART received live frames, after the GND from the CN1 white wire was connected; a dead line did not crash. On 12-10 the hardware pulse
counter on RO read 0 in all 84 windows, in both /RE states, on a bus the display polls continuously. So the two stable images on USB had
no data reaching RO, and the 07:53 reading above ("the supply differs, the GPIO21 hypothesis is not supported") is withdrawn: the supply was
not isolated. Candidates for the missing data, unchecked: the GND wire from the CN1 white is not connected while the board sits at the
Mac (no common reference), or the A/B wiring moved. Next: with the GND wire attached as on 12-09 and the console on USB, the diagnostic
image gives the reset reason at the first frame. A GND wire from the pump's CN1 to a board on the Mac's USB ties the Mac's ground to the
pump's low-voltage ground (CN1 is 12 V SELV): the owner's call.

### 2026-12-10 09:35–09:41: GND connected, still no edge on RO and no crash

The owner reconnected the GND from the CN1 white wire (09:35 "Try now gnd is connected"); the board stayed on the Mac's USB running
`sniffer_diag.yaml` (log `logs/sniffer/usb_gnd_20261210_0935.log`). 60 five-second windows, 09:35:58 to 09:40:53, both /RE states: RO high in
100 of 100 samples in every window, the hardware pulse counter 0 in every window; no reset, no boot line (the board ran on from 07:46).

Reading: no data reaches RO with A/B on the display's bottom spare screw terminals and a common ground. The receiver's idle-high output is
what a fail-safe receiver gives on an idle or open line, so this cannot tell a silent port from a missing connection. This file's own pinout
note says the live display↔outdoor bus is CN1's captive cable, "NOT the display's spare screw terminals"; the spare terminals may be a
separate, idle port. The 12-09 inference "the tap is live" rested on the crashes, not on observed frames, and the crashes on 12-09 came with
the GND connected on the power bank; today the same GND on the Mac's USB gives no crash. Both the crash cause and the tap point are open.
Next (owner at the unit): meter A−B at the spare terminals and at CN1 with the display on (an idle RS485 line reads a steady few hundred mV;
polling makes it flicker), then move the tap to whichever carries the polling.

### 2026-12-10 10:00–10:06: the other spare A/B terminal, also silent

The owner moved A/B to the display's other free A/B terminal (10:00, GND still on the CN1 white wire). The board dropped off USB and the network
during the move and came back on USB at 10:02:44 (a replug: good-boot mark 10:03:43, no crash line). Log `logs/sniffer/usb_ab2_20261210_1003.log`:
36 five-second windows to 10:05:49, both /RE states, RO high in 100 of 100 samples and 0 pulses in every one.

Reading: neither spare A/B terminal pair shows an edge. Two explanations remain and the board cannot separate them, because a fail-safe receiver
reads high both on an idle line and when its own receive path is broken: (1) the spare terminals are not on the polled bus (CN1's captive cable
is); (2) the receive path is dead (transceiver, boost, or the GPIO21 pad after the 12-09 crashes). Next, owner with a meter, display on:
A−B at CN1 and at the spare terminals (a polled line flickers, an idle one sits steady); RO (MAX13487E pin 1) to GND with the board powered.

10:09–10:11 (owner "Check again"): 24 windows, both /RE states, RO high 100 of 100 and 0 pulses in every one; no boot or crash line (`logs/sniffer/usb_chk3_20261210_1009.log`).

### 2026-12-10 10:25: CN1 pin order, what the manuals say

The owner reads the two signal wires of the captive cable as **yellow and blue** (12 V red, GND white as above). No manual in `docs/` gives the
display cable's pin order or wire colours. The PW055/060 wiring diagram (technical manual PW030-070-E, PDF page 66, printed 56) draws the wired
controller as a 4-pin box on one line to the CC1010B main board's 4-pin `CN2` ("Controller"), with no pin names; the A/B pair beside it goes to the
driver board's `CN485` (main board to driver, not the display). The "Circuit Board Connect Procedure" photo (PDF page 61) shows the controller's
4-core cable in a green terminal, too small to read. The Modbus protocol states RS485 at 9600 8N1 only. The only "yellow / blue" in the manuals
is the 230 V terminal example (manual line "yellow to neutral wire port, blue wire to 3-way valve"), unrelated. So which of yellow / blue is A
is unknown: meter each against the white GND with the display on; on an idle bus A sits above B. A swapped pair on this receive-only tap only
inverts the signal (RO idles low and edges appear), it harms nothing.

### 2026-12-10 10:28: on CN1 yellow/blue, data reaches RO, then the board freezes

The owner moved A/B onto CN1's yellow and blue wires (10:28 "Try now reading"; board on the Mac's USB, `sniffer_diag.yaml`, log
`logs/sniffer/usb_cn1_20261210_1028.log`). Three five-second windows, /RE low: RO high in 79, 74 and 75 of 100 samples, the pulse counter 31,980 to
33,528 pulses/min (about 530 edges a second). **The tap is on the polled bus, and the receive path works.** That settles 10:00–10:11: the spare
A/B terminals carry nothing, and the board's receiver is not dead.

After 10:28:59 the console went silent: no further line, no ROM boot output, no reset reason, Wi-Fi gone; a second 30 s listen at about 10:32
heard nothing. The /RE toggle due at about 10:29:04 never logged. A reset (brownout, panic, watchdog) prints boot lines on this console, so this
is a freeze, not a reset. One hypothesis fits the freeze and the 12-09 boot loops on the weaker power bank, unchecked: RO is a 5 V output of
the MAX13487E (powered from the ME2107 boost) driving GPIO21, a 3.3 V input; a toggling 5 V signal on a 3.3 V pad can latch the chip up (hang,
high current) or, with less supply headroom, brown it out. The meter test that settles it: RO (pin 1) to GND with the bus idle; above about
3.6 V confirms. The remedy would be a divider or series resistor on RO, or a 3.3 V transceiver.

The pump was not disturbed: its 10:26 stop was a normal run end (return 40 = curve target 40, 10 min run), flow 1.82 m³/h and the circulation
pump ran on, no fault-code row since 12-09 17:28, no power-switch change.

### 2026-12-10 11:09–11:16: the frozen board revives on an EN reset; no traffic since

The owner reseated the USB-C (11:09 "the usb c might have been lose"). The serial port had stayed present through the freeze, and a 2 min listen at
11:10 still heard nothing. An EN reset through the USB bridge (RTS, IO0 held high, no write; `logs/sniffer/usb_reset_20261210_1112.log`) gave a
clean boot: `rst:0x1 (POWERON_RESET)`, setup finished, 0 unsuccessful boot attempts, the good-boot mark passed. From 11:12 to 11:16 (the reset
log's windows plus 26 more in `logs/sniffer/usb_cn1d_20261210_1114.log`, both /RE states) RO read high in 98 to 100 of 100 samples and the pulse
counter 0 in every window: the 10:28 traffic (74 to 79 % high, about 32,000 pulses/min) is gone, and the board has not frozen.

Reading: an EN reset clears the freeze. CMOS latch-up usually needs the supply removed, so this weakens the 10:28 latch-up hypothesis; a hang
inside the chip that a reset clears (a peripheral or interrupt state under 530 edges/s) fits as well; neither is checked. The pattern holds
across 12-09 and 12-10: no traffic on RO, no failure; traffic on RO, failure within seconds (reset loops on the power bank, a freeze on USB).
The missing traffic now most likely means the yellow/blue (or GND) connection moved when the USB-C was reseated (unchecked). The RO-to-GND
voltage remains the deciding measurement for the 5 V question.

### 2026-12-10 11:30–11:36: traffic back on CN1, the board runs on

After the owner re-checked the wiring (11:30 "try now"), RO carries the polling again and the board does not freeze: 11:30:50 to 11:35:50, 57
windows over two captures (`logs/sniffer/usb_cn1e_20261210_1130.log`, `usb_cn1f_20261210_1132.log`), RO high 68 to 83 % of samples, 32,000 to
36,000 pulses/min, no zero-pulse window, no reset or boot line, `sniffer_diag.yaml` on the Mac's USB.

| /RE state | windows | mean RO high | mean pulses/min |
|---|---|---|---|
| low | 19 (second capture) | 74 % | 33,027 |
| high | 19 (second capture) | 76 % | 33,580 |

What this changes:
- **Traffic alone does not stop the board.** Five minutes of the same traffic that preceded the 10:28 freeze passed cleanly, so "traffic on RO,
  failure within seconds" no longer holds. The 10:28 freeze came with a USB-C the owner then found loose, which fits a supply dip as well (unchecked).
  The 12-09 failures were on the power bank. A supply cause is back in front; the 5 V RO question stays open (meter RO to GND).
- **/RE high does not mute RO, as designed.** On the MAX13487E, /RE low forces the receiver on and /RE high hands it to the AutoDirection
  state machine, which keeps it on while the driver is off (Analog Devices MAX13487E/MAX13488E datasheet Rev. 3, pin 2 and the receiving
  function table). RO toggling in both states is expected (corrected 12-10 11:45).

### 2026-12-10 11:42: frames decoded, the board runs

`docs/heatpump_rs485_sniffer.yaml` (UART RX on GPIO21, 9600 8N1, no `modbus`, no `uart.write`) plus a `debug:` reset reporter, flashed over USB
at 11:41 (owner go 11:40 "Proceed"), board on the Mac's USB, A/B on CN1 yellow/blue. Clean boot (power-on reset, 0 unsuccessful attempts, good-boot
mark passed at 11:43:16); still logging frames at 11:45. Log `logs/sniffer/uart_run1_20261210_1142.log`: 541 hex lines, **268 frames with a valid
Modbus CRC** from 11:42:17 to 11:44:25; the rest are long responses split across the 20 ms grouping timeout, not errors (unchecked one by one).

| Display request (slave 1, function 03) | Times in 2 min 8 s |
|---|---|
| read 0x0000, 63 registers | 53 |
| read 0x003F, 310 registers | 54 |
| read 0x7FF0, 10 registers | 54 |

So the display polls three blocks about every 2.4 s. The supply explanation now carries the failures: the same UART build that crashed on the
power bank (12-09) runs on the Mac's USB with the bus traffic it crashed on (unchecked against the power bank itself). Next: decode the three
blocks against `docs/heatpump_modbus_protocol_CC1010B_v1.0.pdf` (0x0028 is the low-pressure saturation the project wants), then a supply the
board can run on unattended.

### 2026-12-10 12:10: the three blocks decoded

`tools/sniffer_frames.py LOG OUT.json` reassembles the capture into request/response pairs by CRC (161 complete pairs in
`uart_run1_20261210_1142.log`, none missing); `tools/sniffer_blocks.py OUT.json` decodes the newest reply of each block.

| Block | Reply | What it is |
|---|---|---|
| 0x0000 × 63 | 126 bytes | live values and status (0x0000–0x003E) |
| 0x003F × 310 | 620 bytes, byte-count field 109 (the one-byte field overflows; the protocol's "no more than 120 registers per visit" is exceeded by the display itself) | every RW parameter 0x003F–0x0174 |
| 0x7FF0 × 10 | 20 bytes | not in the map: [215, 323, 26, 3072, 0 …] at 11:44, which reads like tank ×0.1, inlet ×0.1, ambient raw, then a status word (unchecked) |

**Parameters (block 0x003F) match the live settings register for register** at 11:44: A01 25, heating opening 00 175 (= 350 displayed), opening 04
80 (= A18 160), 0x0061 35 (= 70), A02–A06 7 / 6 / 6 / 7 / 7, P01 5, P14 6, P23 34, P24 7, R08 50, R09 65, R12 35, B63 5, pump mode 2 with
manual speed 80. So the decode and the Tuya index map agree.

**Live values (block 0x0000) against the recorder at 11:44:24** (compressor off): the scales and the corrections to the protocol are in the reference
doc § Modbus protocol, live-values row. The gain over Tuya: low-pressure saturation 0x0028 at 0.1 K (13.4 against HA's integer 13), suction 0x0015
at 0.5 K, low pressure 0x002B at 0.01 bar. Outlet 0x0012 and tank 0x000F are ×0.1, not the protocol's ×0.5; 0x002B is ×0.01 bar gauge, not ×0.1.
Still open: a capture with the compressor running (frequency, current, fan and compressor-power scales read 0 here), and a supply for unattended use.

### 2026-12-10 12:28: continuous capture on the Mac

Owner 12:27: record continuously, not in 3 h windows. `tools/sniffer_capture.py` (ESPHome venv python, pyserial) runs under `caffeinate -i -s` and
writes the console with Mac-clock stamps to `logs/sniffer/stream/YYYYMMDD_HH.log`, gzips each closed hour, reopens the port after any error, and never
writes to it. The stream is git-ignored (about 4 MB an hour raw). Starting it reset the board once (power-on boot at 12:28:10, clean). Limits: it lives
as long as the Mac is awake and on AC power with the board on its USB; the 3.5 min of the stopped 3 h capture is `uart_run2_20261210_1225.log`.
Start: `(nohup caffeinate -i -s ~/.local/pipx/venvs/esphome/bin/python -I tools/sniffer_capture.py /dev/cu.usbserial-58880033821 "$PWD/logs/sniffer/stream" >/dev/null 2>&1 &)`.

Remote path (owner asked for ZeroTier on the ESP or the Deco; looked up 12:30): no ZeroTier client exists for ESPHome; the only ESP32 port
(github.com/Boilerplate4u/zerotier-esp32) is experimental and verified in QEMU only. Deco routers have no ZeroTier; select models offer a WireGuard
VPN server (TP-Link FAQ 3988), client-to-server only. Routes that work: a home ZeroTier bridge (any always-on Linux device or a router with ZeroTier,
plus a managed route for 192.168.68.0/24, option B in `heatpump_tuya_device_and_hosting.md`), or the Odroid as a WireGuard client of the Deco's
server (needs a public IPv4 at home, unchecked, and departs from "ZeroTier only"). Owner decision.

### 2026-12-10 12:49: the sniffer is a COMEX WireGuard peer

Owner 12:43: add the ESP to the COMEX WireGuard, check whether a PR is needed and whether the Odroid is already on the hub.

- **No PR is needed.** comex-server `wireguard/peers.md`: the mesh is declared in Neon and rendered onto the hub; a peer is added through the NOC
  `/wireguard` screen or `ansible/playbooks/wg-add-peer.yml` (host-direct on the hub), never with `wg set`. The NOC sign-in is the owner's, so the
  playbook was used: `peer_name=hp-rs485-sniffer peer_ip=10.88.0.10 peer_kind=device`, public key `C9LfyeIJ3UJXSC4EDrJwDZXFHcLwI0CxX6AW5MFpZg4=`
  (keypair made on the Mac with `wg genkey`; the private key never printed, kept in `docs/secrets.yaml` and `~/.config/hp-sniffer/`). The play
  ended `failed=0` and refreshed the NOC; `wg show` on the hub lists 10.88.0.10/32.
- **Build:** `docs/heatpump_rs485_sniffer.yaml` gained `debug:`, SNTP time and `wireguard:` (address 10.88.0.10/24, hub 129.159.29.27:51820,
  allowed 10.88.0.0/24, keepalive 25 s, `reboot_timeout: 0s`). It compiles on the Arduino framework; flashed over USB at 12:48. Console:
  SNTP synchronized 12:48:38, connection started, remote peer online with a handshake at 12:48:39. The hub pings 10.88.0.10 (2 of 2), and frames
  kept flowing into the capture (369 in the first two minutes after the flash).
- **The Odroid is not on the WireGuard mesh.** It has no `wg` interface; it reaches the hub's own 10.88.0.1 over ZeroTier (route via
  10.121.16.151, ping 2 of 2), but a ping from the Odroid to 10.88.0.4, .100 and .101 fails with host-prohibited errors while the hub reaches
  them: the hub's FORWARD chain accepts wg0 to wg0 and ends in a REJECT, with no rule for the ZeroTier interface (`iptables -S FORWARD`,
  read-only). So Home Assistant cannot reach 10.88.0.10 yet. Options: make the Odroid a WireGuard peer too (wg0→wg0 is already forwarded;
  routing only 10.88.0.10/32 through it leaves its ZeroTier route to 10.88.0.0/24 as it is), or a hub forward rule from ZeroTier to wg0 (a
  hub-host role change in comex-server). Owner decision.

### 2026-12-10 13:05: the Odroid reaches the sniffer through the hub

Owner 12:58: option A (the Odroid as a WireGuard peer), named `odroid-comex`. The Odroid has no password-less sudo, so the owner ran
`/tmp/wg-comex-setup.sh` as root in a terminal (13:03): `wireguard-tools` 1.0.20210914 installed, key generated in `/etc/wireguard` on the Odroid
(only the public key printed: `5EslJWyNXXd3en7o2psekJqLamq3dokSS5L/oSAfpSo=`), interface `wg-comex` at 10.88.0.11/32 with **AllowedIPs
10.88.0.10/32 only**, `wg-quick@wg-comex` enabled and active (the script's "Timeout was reached" line came from `systemctl` and did not stop
it). Declared on the hub with `wg-add-peer.yml`: `odroid-comex`, 10.88.0.11, kind device, `failed=0`.

Checks from the Odroid at 13:05: `ip route get 10.88.0.10` → `dev wg-comex src 10.88.0.11`; ping 10.88.0.10 2 of 3 (130–177 ms, the first lost
while the tunnel came up); TCP 6053 open from the host and from inside the `homeassistant` container. Unchanged: 10.88.0.4 still routes via
ZeroTier (`ztg2otmnkq`) and is still refused there, as before. Undo: `systemctl disable --now wg-quick@wg-comex`, remove `/etc/wireguard`, remove
the peer with the NOC or the playbook.

Next: decoded sensors in the firmware (the build only logs hex, so Home Assistant would see a device with no entities), then the ESPHome
integration in HA at 10.88.0.10:6053.

### 2026-12-10 13:14: the firmware decodes block 0x0000 into sensors

`docs/heatpump_rs485_sniffer.yaml` now includes `docs/heatpump_rs485_decode.h`: the UART debug lambda feeds every received byte into a buffer,
`hp::take_block0` finds each complete, CRC-valid 0x0000 × 63 reply (131 bytes) and the lambda publishes 26 sensors and 2 binary sensors
(names "Bus …"), with the scales measured at 11:44, plus "Bus block 0x0000 replies per minute" as a health figure. Still receive-only: no
`modbus`, no write. Replayed on the Mac before flashing (the header compiled with a test driver against `uart_run1_20261210_1142.log`): 54
replies decoded with the 11:44 values; the same log with every frame's last byte zeroed decoded 0. Flashed over Wi-Fi 13:11 (OTA to 192.168.68.58;
the USB capture kept running).

Read over the board's API at 13:13 (compressor running) against the Tuya side in the recorder at 13:14:

| Value | Bus | Tuya (HA) |
|---|---|---|
| compressor Hz (actual / target) | 37 / 38 | 38 |
| compressor current (0x0023) | 9 | 9 (`compressor_current`): ✔ ×1 A |
| DC bus | 525 V | 525 |
| fan 1 | 612 rpm | 613 |
| main EEV | 251 | 251 |
| discharge | 46 °C | 46 |
| water outlet / inlet | 41.9 / 38.0 °C | 41 / 38 |
| low pressure | 3.94 bar g | 3 |
| low-pressure saturation | 1.3 °C | 1 |
| suction gas | 6.0 °C | 6 |
| suction superheat | 4.7 K | 5.0 |
| unit power (0x0035) | 2434 W | 2501 (`electrical_power`, a different instant) |
| compressor power (0x002E, raw) | 2125 | no Tuya equivalent; scale unchecked |
| replies per minute | 25 | |

The Tuya low pressure is the bus value truncated to whole bar (3.94 → 3, and 6.01 → 5 at 11:44 is still unexplained). The ESPHome device is not
yet added to Home Assistant.

### 2026-12-10 13:23: recorder load throttled

Owner 13:16 (on a side agent's note): keep the database growth reasonable. Measured with the unthrottled build: 125 recorder rows in the board's
first 0.7 min, about 180 a minute (about 260,000 a day) against 41,386 rows in the whole recorder over the previous 24 h (database 94 MB). The
firmware now sends each measured value as a 30 s mean (`throttle_average: 30s`, 18 sensors) and each step value (EEV steps, Hz, target Hz,
state bits) as its latest value at most every 30 s (`throttle: 30s`, 5 sensors); fault words and the two binary sensors stay immediate.
Home Assistant already stores a row only when a state changes, so an unchanged value costs nothing. Flashed 13:17 over Wi-Fi. Measured
13:19:30–13:22:56 with the compressor running: 74 rows, about 22 a minute (about 32,000 a day, at most 2 a minute per sensor). The 30 s step
equals the analysis tool's grid; per-reply detail stays in the Mac capture while it runs.

### 2026-12-10 13:35: bus first, Tuya as fallback; rounding dedupes steady values

Owner 13:11: keep the Tuya path as the data stream when the board drops. `config/configuration.yaml` gained four template sensors,
`sensor.heat_pump_{suction_superheat,low_pressure_saturation,water_outlet,water_inlet}_best`: the bus value while the bus entity has a value and
"Bus block 0x0000 replies per minute" reads 10 or more (25 is normal), else the Tuya value. Low pressure is left out (Tuya 5 bar against the
bus's 6.01 at 11:44, unexplained). Every existing consumer (dashboard, notifications, `hp_analyse.py`) still reads the Tuya entities; both
streams are recorded on their own. HA restarted 13:25 (Tuya attach 13:26:00, no template errors).

Fallback proven by a reboot of the board (re-flash of the same build, 13:26:24): bus entities unavailable at 13:26:36 and the best-of
outlet / superheat went to Tuya's 36.0 / 7.0 in the same second; the board's health figure returned 2 (a partial minute, kept on Tuya) at
13:26:57 and 25 at 13:27:40, when the best-of outlet returned to the bus value. The bus side lags a reboot by up to a minute by design.

Each 30 s mean is now rounded to its sensor's resolution (`round:` = its `accuracy_decimals`), so a steady value repeats exactly and HA
stores no row for it. Flashed 13:28. Measured 13:29:30–13:33:06: 52 rows, about 14 a minute (from about 22 unrounded, about 180 unthrottled),
about 21,000 a day against 41,386 for the whole recorder on the previous day. What still changes every 30 s are the water and coil
temperatures during an off period's cool-down, which is real change.

### 2026-12-10 14:20: full register scan (owner question 14:02)

`tools/sniffer_scan.py` over every capture 11:42–14:05 (about 2,450 replies per block, 588 replies with the compressor running): 383 registers,
352 in the manufacturer's map, 31 not. Table: `logs/sniffer/scan_20261210_1228-1405.tsv`. Identification of the unmapped ones by correlation
with the Tuya entities at the same instants (recorder) and by side-by-side rows:

| Register | Seen | Reading |
|---|---|---|
| 0x0030 (unmapped) | 182–184 | water flow ×0.01 m³/h: equals Tuya within 0.004 |
| 0x0031 (unmapped) | 217–231 | supply voltage V: Tuya within 1.1 V |
| 0x0032 (unmapped) | 11 off, 37–55 running | a current ×0.1 A, tracks power (r 0.98); candidate: machine current per phase (no Tuya rows to compare) |
| 0x0035 (unmapped) | 22–3354 | unit electrical power W: Tuya within 46 W |
| 0x0036 (unmapped) | 0 off, 3192–4682 running | tracks Tuya heat output (r 0.99) at about half of it (3192 vs 6.1 kW, 4469 vs 8.8 kW); 1.4 × unit power; unknown |
| 0x0037 (unmapped) | 0 off, 25–29 running (one 832 at a stop) | follows Tuya COP ×10 roughly (27 vs 2.7, 25 vs 2.9); not 10 × 0x0036 / 0x0035; unknown |
| 0x0038 (unmapped), 0x0022 (reserved) | 80 constant | unknown |
| 0x002D (reserved) | 34–37, median 36 off, 37 running | a temperature-like value; Tuya heatsink reads 40; unknown |
| 0x002F (reserved) | 100; 82 at 30–34 Hz, 88 at 35–39 Hz | a percentage reduced at the low speeds; unknown |
| 0x0000 / 0x0001 (reserved) | 902 / 218 constant | candidates: version or model codes |
| 0x0013 (reserved), 0x002C (reserved n×0.1 bar) | −100 / 0 constant | empty sensor slots (a second pressure input, likely high pressure, not fitted) |
| 0x016F–0x0174 (beyond the map's parameters) | 1, then 0 | unknown parameters |
| block 0x7FF0 ×10 (not in the map) | | [0]–[2] repeat tank, inlet, ambient raw (same distinct values); [3] = 3072 / 3074, bit 1 toggles only in off periods like 0x0006 bit 1 |

Mapped values Tuya does not give: target frequency (0x0024), compressor power alone (0x002E), the board's own flags (0x0003 bit 7 defrosting;
0x0004 bit 0 compressor, bit 5 fan, bit 6 four-way valve; 0x0005 bit 0 chassis (base-plate) heater, bit 5 / 7 electric heaters, bit 6 three-way
valve; 0x0006 bit 1 crankcase heater), the inverter fault words (0x001F / 0x0020), and all 310 parameters every 2.4 s. In this mild window
(ambient 8.5–13 °C) the chassis heater bit never set and the crankcase bit set in 4 off-period replies only (unit power 76 W then, 23 W
otherwise); 0x0006 bit 0 (water pump) never set although the pump ran. No parameter changed during the capture.

### 2026-12-10 14:35: flags and unknown registers published (owner go 14:31)

The firmware now also publishes seven output flags as binary sensors (fan, four-way valve, three-way valve, chassis (base-plate) heater,
crankcase heater, heating and tank electric heaters, from 0x0004 bits 5 / 6, 0x0005 bits 0 / 5 / 6 / 7, 0x0006 bit 1) and five raw registers to
identify (0x002D, 0x002F, 0x0032 ×0.1 A, 0x0036, 0x0037), each 30 s throttled. Flashed 14:31; read over the API at 14:33 with the compressor
at 39 Hz: fan on, every heater and valve off, 0x002D 36, 0x002F 100, 0x0032 3.0, 0x0036 433 and 0x0037 4 (30 s means over a start ramp).
Home Assistant created the entities. To read on the first cold night: whether the chassis heater flag explains the off-period draw.

### 2026-12-11 02:07: later changes (the entries above stay as written; State now is current)

Supersedes three lines above: (1) the 13:23 / 13:35 30 s-mean and throttle policy was replaced by on-change publishing at 01:11 (`hp::due`, 10 s floor, 30 s for the noisy registers); (2) "Low pressure is left out (Tuya 5 bar against the bus's 6.01, unexplained)": Tuya floors low pressure to whole bar, median −0.56 bar over 1401 rows, so the readings agree and low pressure is merged; the 11:44 single instant is not read as a disagreement; (3) 0x0032 is the machine current, no longer a candidate. The 12-10 "Four `*_best`" are now eighteen. Detail and tables: findings 12-11 01:20.
