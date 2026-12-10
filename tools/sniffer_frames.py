"""Reassemble Modbus RTU frames from an ESPHome uart_debug log (receive-only capture) and print each block's registers."""
import re, sys, collections
def crc(b):
    c = 0xFFFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c
def ok(b): return len(b) >= 4 and crc(b[:-2]) == b[-2] | b[-1] << 8
stream, stamps = bytearray(), []
for l in open(sys.argv[1], errors="replace"):
    if "<<<" not in l: continue
    t = l[1:13]
    for h in re.findall(r"\b[0-9A-F]{2}\b", l.split("<<<", 1)[1]):
        stream.append(int(h, 16)); stamps.append(t)
frames, i = [], 0
while i < len(stream) - 4:
    if stream[i] == 1 and stream[i + 1] == 3:
        if ok(stream[i:i + 8]):                      # request: addr fn reg(2) count(2) crc(2)
            frames.append(("req", stamps[i], bytes(stream[i:i + 8]))); i += 8; continue
        hit = None
        for end in range(i + 5, min(len(stream), i + 800) + 1):   # response: find the shortest CRC-valid span
            if ok(stream[i:end]): hit = end; break
        if hit:
            frames.append(("rsp", stamps[i], bytes(stream[i:hit]))); i = hit; continue
    i += 1
pairs, last_req = [], None
for kind, t, b in frames:
    if kind == "req": last_req = (t, b[2] << 8 | b[3], b[4] << 8 | b[5])
    elif last_req: pairs.append((last_req, t, b)); last_req = None
print(f"frames {len(frames)}, request/response pairs {len(pairs)}, bytes {len(stream)}")
kinds = collections.Counter((r[1], r[2], len(b) - 5, b[2]) for r, t, b in pairs)
for (a, n, dl, bc), k in sorted(kinds.items()):
    print(f"read 0x{a:04X} x{n}: data {dl} bytes (byte-count field {bc}), {k} replies")
latest = {}
for r, t, b in pairs:
    latest[r[1]] = (t, r[2], b[3:-2])
import json
json.dump({f"{a:04X}": [t, n, d.hex()] for a, (t, n, d) in latest.items()}, open(sys.argv[2], "w"))
