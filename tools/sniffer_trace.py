#!/usr/bin/env python3
"""sniffer_trace.py: decode raw ESPHome uart_debug RS485 captures (.log / .log.gz) per timestamped frame.

Why: HA entities are throttled (10/30 s) and miss sub-10 s valve sweeps (550 -> 500 -> 350 homing), exact pre-start
valve positioning lead times, and the full 0x003F..0x0174 parameter blocks. This tool parses CRC-valid Modbus RTU
request/reply pairs alongside their capture timestamps and provides three subcommands plus --selftest:
  python3 -I tools/sniffer_trace.py --stops  LOG [LOG ...]
  python3 -I tools/sniffer_trace.py --starts LOG [LOG ...]
  python3 -I tools/sniffer_trace.py --params LOG [LOG ...]
  python3 -I tools/sniffer_trace.py --diff   LOG_A LOG_B
  python3 -I tools/sniffer_trace.py --selftest
Receive-only analysis of recorded logs; touches no device.
"""
import gzip
import re
import sys

TS_RE = re.compile(r"\[(\d{2}:\d{2}:\d{2}(?:\.\d+)?)\]")
HEX_RE = re.compile(r"\b[0-9A-F]{2}\b")


def _make_crc_table():
    tbl = []
    for x in range(256):
        c = x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
        tbl.append(c)
    return tuple(tbl)


CRC_TABLE = _make_crc_table()


def crc16(b):
    c = 0xFFFF
    for x in b:
        c = (c >> 8) ^ CRC_TABLE[(c ^ x) & 0xFF]
    return c


def crc_ok(b):
    return len(b) >= 4 and crc16(b[:-2]) == (b[-2] | (b[-1] << 8))


def parse_hms(s):
    h, m, sec = map(float, s.split(":"))
    return h * 3600 + m * 60 + sec


def fmt_hms(sec):
    s = int(round(sec)) % 86400
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def read_byte_stream(paths):
    """Return (bytes_list, ts_per_byte) preserving each byte's [HH:MM:SS] capture clock (with midnight rollover)."""
    buf, ts_list = bytearray(), []
    day_offset, prev_hms = 0, None
    last_ts = 0
    for p in paths:
        opener = gzip.open if p.endswith(".gz") else open
        with opener(p, "rt", errors="replace") as f:
            for line in f:
                m = TS_RE.search(line)
                if m:
                    hms = parse_hms(m.group(1))
                    if prev_hms is not None and hms < prev_hms - 43200:
                        day_offset += 86400
                    prev_hms = hms
                    last_ts = day_offset + hms
                if "<<<" not in line:
                    continue
                bs = [int(h, 16) for h in HEX_RE.findall(line.split("<<<", 1)[1])]
                buf.extend(bs)
                ts_list.extend([last_ts] * len(bs))
    return bytes(buf), ts_list


def iter_frames(paths):
    """Yield (ts, start_reg, regs_signed) for every CRC-valid Modbus function 03 request/reply pair."""
    stream, ts_list = read_byte_stream(paths)
    i, req = 0, None
    n = len(stream)
    while i < n - 4:
        if stream[i] == 1 and stream[i + 1] == 3:
            if i + 8 <= n and crc_ok(stream[i:i + 8]):
                req = ((stream[i + 2] << 8) | stream[i + 3], (stream[i + 4] << 8) | stream[i + 5])
                i += 8
                continue
            if req is not None:
                exp_len = 5 + 2 * req[1]
                if i + exp_len <= n and crc_ok(stream[i:i + exp_len]):
                    data = stream[i + 3:i + exp_len - 2]
                    regs = [int.from_bytes(data[k:k + 2], "big", signed=True) for k in range(0, len(data), 2)]
                    yield ts_list[i], req[0], regs
                    req = None
                    i += exp_len
                    continue
        i += 1


def block0_rows(paths):
    """Extract chronological block 0x0000 snapshots: (ts, hz, eev, sh_k)."""
    out = []
    for t, start, regs in iter_frames(paths):
        if start == 0x0000 and len(regs) >= 32:
            hz = regs[0x1E]
            eev = regs[0x1C]
            sh = regs[0x15] * 0.5 - regs[0x28] * 0.1 if len(regs) > 0x28 else None
            out.append((t, hz, eev, sh))
    return out


def analyse_stops(rows):
    """Detect compressor stops (hz > 0 -> 0) and measure post-stop EEV homing kinematics."""
    out = []
    for i in range(1, len(rows)):
        t_stop, hz, eev, _ = rows[i]
        if rows[i - 1][1] > 0 and hz == 0:
            pre_eev = rows[i - 1][2]
            win = [r for r in rows[i:] if r[0] <= t_stop + 240 and (r is rows[i] or r[1] == 0)]
            if len(win) < 2:
                continue
            # stop early if compressor restarted inside 240 s
            for j in range(1, len(win)):
                if win[j][1] > 0:
                    win = win[:j]
                    break
            homing_start = next((r[0] for r in win if r[2] != eev), None)
            dwell = (homing_start - t_stop) if homing_start is not None else None
            eevs = [r[2] for r in win]
            peak_idx = max(range(len(win)), key=lambda k: eevs[k])
            peak = eevs[peak_idx]
            park = eevs[-1]
            v_up, v_down = [], []
            for k in range(1, len(win)):
                d = eevs[k] - eevs[k - 1]
                dt_s = win[k][0] - win[k - 1][0]
                if dt_s <= 0 or dt_s > 10:
                    continue
                if d > 0 and k <= peak_idx:
                    v_up.append(d)
                elif d < 0 and k > peak_idx:
                    v_down.append(-d)
            min_sh = min((r[3] for r in win if r[3] is not None), default=None)
            out.append({
                "t": t_stop, "pre_eev": pre_eev, "dwell": dwell,
                "v_up": max(v_up) if v_up else None, "peak": peak,
                "v_down": max(v_down) if v_down else None, "park": park,
                "sum_v": (max(v_up) + max(v_down)) if (v_up and v_down) else None,
                "min_sh": min_sh,
            })
    return out


def analyse_starts(rows):
    """Detect compressor starts (hz == 0 -> > 0) and measure pre-start valve positioning lead time."""
    out = []
    for i in range(1, len(rows)):
        t_start, hz, eev, sh = rows[i]
        if rows[i - 1][1] == 0 and hz > 0:
            # Look back up to 60 s for 350 -> open transition while hz == 0
            back = [r for r in rows[max(0, i - 30):i] if t_start - r[0] <= 60 and r[1] == 0]
            park = back[0][2] if back else rows[i - 1][2]
            open_row = next((r for r in back if r[2] != park), None)
            lead = (t_start - open_row[0]) if open_row else 0
            open_eev = open_row[2] if open_row else eev
            fwd = [r for r in rows[i:min(len(rows), i + 30)] if r[0] - t_start <= 60 and r[1] > 0]
            min_sh = min((r[3] for r in fwd if r[3] is not None), default=None)
            out.append({
                "t": t_start, "park": park, "open_eev": open_eev,
                "lead": lead, "first_hz": hz, "min_sh": min_sh,
            })
    return out


def extract_params(paths):
    """Return {reg_addr: unsigned_16bit_val} from the latest capture of every register seen outside 0x0000..0x003E."""
    regs = {}
    for _, start, vals in iter_frames(paths):
        for k, v in enumerate(vals):
            addr = start + k
            if addr >= 0x003F:
                regs[addr] = v & 0xFFFF
    return regs


def cmd_stops(paths):
    rows = block0_rows(paths)
    stops = analyse_stops(rows)
    print("stop      pre_eev  dwell_s  max_up  peak  max_dn  park  min_sh")
    f = lambda x, w=6: f"{int(round(x)):{w}d}" if x is not None else " " * (w - 1) + "-"
    for s in stops:
        shs = f"{s['min_sh']:6.1f}" if s["min_sh"] is not None else "     -"
        print(f"{fmt_hms(s['t'])}  {f(s['pre_eev'], 7)}  {f(s['dwell'], 7)}  {f(s['v_up'], 6)}  {f(s['peak'], 4)}  "
              f"{f(s['v_down'], 6)}  {f(s['park'], 4)}  {shs}")
    print(f"# {len(stops)} stops from {len(rows)} block-0x0000 frames")


def cmd_starts(paths):
    rows = block0_rows(paths)
    starts = analyse_starts(rows)
    print("start     park  open_eev  lead_s  first_hz  min_sh_60s")
    for s in starts:
        shs = f"{s['min_sh']:10.1f}" if s["min_sh"] is not None else "         -"
        print(f"{fmt_hms(s['t'])}  {s['park']:4d}  {s['open_eev']:8d}  {int(round(s['lead'])):6d}  {s['first_hz']:8d}  {shs}")
    print(f"# {len(starts)} starts from {len(rows)} block-0x0000 frames")


def cmd_params(paths):
    regs = extract_params(paths)
    print("addr    dec    hex     binary             note")
    for a in sorted(regs):
        v = regs[a]
        s_v = v - 65536 if v >= 32768 else v
        print(f"0x{a:04X}  {s_v:5d}  0x{v:04X}  {v:016b}")
    print(f"# {len(regs)} registers >= 0x003F")


def cmd_diff(path_a, path_b):
    ra, rb = extract_params([path_a]), extract_params([path_b])
    print(f"addr    {path_a} -> {path_b}")
    diffs = 0
    for a in sorted(set(ra) | set(rb)):
        va, vb = ra.get(a), rb.get(a)
        if va != vb:
            diffs += 1
            fa = f"0x{va:04X} ({va:016b})" if va is not None else "missing"
            fb = f"0x{vb:04X} ({vb:016b})" if vb is not None else "missing"
            xor = f" xor=0x{va ^ vb:04X}" if (va is not None and vb is not None) else ""
            print(f"0x{a:04X}  {fa} -> {fb}{xor}")
    print(f"# {diffs} differing registers")


def make_rtu_pair(ts_str, start, vals):
    """Build synthetic uart_debug lines for a CRC-valid Modbus 03 request + reply."""
    req = bytes([1, 3, (start >> 8) & 0xFF, start & 0xFF, (len(vals) >> 8) & 0xFF, len(vals) & 0xFF])
    rc = crc16(req)
    req += bytes([rc & 0xFF, rc >> 8])
    payload = b"".join(int(v).to_bytes(2, "big", signed=True) for v in vals)
    rep = bytes([1, 3, len(payload)]) + payload
    pc = crc16(rep)
    rep += bytes([pc & 0xFF, pc >> 8])
    hx = lambda b: ":".join(f"{x:02X}" for x in b)
    return f"[{ts_str}][D][uart_debug:158]: <<< {hx(req)}\n[{ts_str}][D][uart_debug:158]: <<< {hx(rep)}\n"


def selftest():
    import tempfile
    fails = []
    chk = lambda name, ok: None if ok else fails.append(name)

    def b0(hz, eev, gas=10, te=50):
        r = [0] * 63
        r[0x15] = gas   # * 0.5 C
        r[0x1C] = eev
        r[0x1E] = hz
        r[0x28] = te    # * 0.1 C
        return r

    lines = [
        make_rtu_pair("12:00:00", 0x0000, b0(0, 350)),
        make_rtu_pair("12:00:10", 0x0000, b0(0, 200)),
        make_rtu_pair("12:00:22", 0x0000, b0(32, 200, 14, 40)),  # SH = 7.0 - 4.0 = 3.0 K, lead = 12 s
        make_rtu_pair("12:05:00", 0x0000, b0(35, 80, 14, 50)),
        make_rtu_pair("12:05:10", 0x0000, b0(0, 80, 10, 50)),    # stop at 12:05:10
        make_rtu_pair("12:06:50", 0x0000, b0(0, 80, 10, 50)),    # dwell 100 s
        make_rtu_pair("12:06:52", 0x0000, b0(0, 200, 10, 50)),   # +120
        make_rtu_pair("12:06:55", 0x0000, b0(0, 500, 10, 50)),   # +300 -> 500 clamp
        make_rtu_pair("12:06:58", 0x0000, b0(0, 350, 10, 50)),   # -150 -> 350 park
        make_rtu_pair("12:06:58", 0x003F, [0x0051, 0x0000, 0x0031]),
    ]
    with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as fa, \
         tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as fb:
        fa.write("".join(lines))
        fa.flush()
        fb.write(make_rtu_pair("12:07:00", 0x003F, [0x0053, 0x0000, 0x0031]))
        fb.flush()
        rows = block0_rows([fa.name])
        chk("block0 count", len(rows) == 9)
        st = analyse_starts(rows)
        chk("start pre-position lead 12 s, park 350 -> 200, min_sh 3.0",
            len(st) == 1 and st[0]["park"] == 350 and st[0]["open_eev"] == 200 and st[0]["lead"] == 12 and abs(st[0]["min_sh"] - 3.0) < 1e-9)
        sp = analyse_stops(rows)
        chk("stop homing dwell 102 s, peak 500, park 350, v_up=300, v_down=150",
            len(sp) == 1 and sp[0]["dwell"] == 102 and sp[0]["peak"] == 500 and sp[0]["park"] == 350 and sp[0]["v_up"] == 300 and sp[0]["v_down"] == 150)
        pa, pb = extract_params([fa.name]), extract_params([fb.name])
        chk("params 0x0041 == 0x0031 and diff catches 0x003F bit 1", pa[0x0041] == 0x0031 and (pa[0x003F] ^ pb[0x003F]) == 0x0002)
    print(f"selftest FAILED: {fails}" if fails else "selftest: all passed")
    return not fails


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    cmd = args[0]
    if cmd == "--selftest":
        sys.exit(0 if selftest() else 1)
    if cmd == "--stops" and len(args) >= 2:
        return cmd_stops(args[1:])
    if cmd == "--starts" and len(args) >= 2:
        return cmd_starts(args[1:])
    if cmd == "--params" and len(args) >= 2:
        return cmd_params(args[1:])
    if cmd == "--diff" and len(args) == 3:
        return cmd_diff(args[1], args[2])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
