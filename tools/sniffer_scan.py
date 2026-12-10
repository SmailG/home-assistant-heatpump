"""Scan every captured Modbus reply on the display<->board bus and report, per register, how it behaved.

Usage: python3 -I tools/sniffer_scan.py MAP_TXT OUT.tsv LOG [LOG ...]   (LOG: uart_debug logs, plain or .gz)
MAP_TXT is `pdftotext -layout docs/heatpump_modbus_protocol_CC1010B_v1.0.pdf` output; a register is "documented" when its
address appears there at the start of a row. Receive-only analysis of recorded text; touches no device.
Per register: replies seen, distinct values, min, max, first, last, values while the compressor ran (0x001E > 0) and while off,
and for bit registers the bits ever set. Prints a summary; writes the full table to OUT.tsv.
"""
import collections
import gzip
import re
import sys


def crc(b):
    c = 0xFFFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def ok(b):
    return len(b) >= 4 and crc(b[:-2]) == (b[-2] | b[-1] << 8)


def read_bytes(paths):
    out = bytearray()
    for p in paths:
        f = gzip.open(p, "rt", errors="replace") if p.endswith(".gz") else open(p, errors="replace")
        for line in f:
            if "<<<" in line:
                out.extend(int(h, 16) for h in re.findall(r"\b[0-9A-F]{2}\b", line.split("<<<", 1)[1]))
    return out


def pairs(stream):
    """Yield (start, count, data) for each request followed by a CRC-valid reply."""
    i, req = 0, None
    while i < len(stream) - 4:
        if stream[i] == 1 and stream[i + 1] == 3:
            if ok(stream[i:i + 8]):
                req = (stream[i + 2] << 8 | stream[i + 3], stream[i + 4] << 8 | stream[i + 5])
                i += 8
                continue
            for end in range(i + 5, min(len(stream), i + 800) + 1):
                if ok(stream[i:end]):
                    if req and end - i - 5 == 2 * req[1]:
                        yield req[0], req[1], bytes(stream[i + 3:end - 2])
                    req = None
                    i = end
                    break
            else:
                i += 1
            continue
        i += 1


def main():
    map_txt, out_tsv, logs = sys.argv[1], sys.argv[2], sys.argv[3:]
    documented = {int(a, 16) for a in re.findall(r"^\s*(?:R|RW)\s+(0x[0-9A-Fa-f]{4})", open(map_txt).read(), re.M)}
    vals = collections.defaultdict(list)          # addr -> [(value, running)]
    replies = collections.Counter()
    running = False
    for start, count, data in pairs(read_bytes(logs)):
        regs = [int.from_bytes(data[k:k + 2], "big", signed=True) for k in range(0, len(data), 2)]
        replies[(start, count)] += 1
        if start == 0x0000 and count > 0x1E:
            running = regs[0x1E] > 0
        for k, v in enumerate(regs):
            vals[start + k].append((v, running))
    print("replies per block:", {f"0x{a:04X}x{n}": c for (a, n), c in sorted(replies.items())})
    with open(out_tsv, "w") as f:
        f.write("addr\tdocumented\treplies\tdistinct\tmin\tmax\tfirst\tlast\trun_min\trun_max\toff_min\toff_max\tbits_ever_set\n")
        for a in sorted(vals):
            vs = [v for v, _ in vals[a]]
            run = [v for v, r in vals[a] if r]
            off = [v for v, r in vals[a] if not r]
            bits = 0
            for v in vs:
                bits |= v & 0xFFFF
            f.write("\t".join(map(str, [f"0x{a:04X}", int(a in documented), len(vs), len(set(vs)), min(vs), max(vs), vs[0], vs[-1],
                                        min(run) if run else "", max(run) if run else "", min(off) if off else "",
                                        max(off) if off else "", f"{bits:016b}"])) + "\n")
    seen = set(vals)
    print(f"registers seen {len(seen)}; documented {len(seen & documented)}; undocumented {len(seen - documented)}")
    print(f"undocumented and non-zero at some point: {sum(1 for a in seen - documented if any(v for v, _ in vals[a]))}")


if __name__ == "__main__":
    main()
