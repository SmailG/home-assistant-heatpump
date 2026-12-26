import json, sys
B = json.load(open(sys.argv[1]))
def regs(key):
    t, n, h = B[key]; d = bytes.fromhex(h)
    return t, [int.from_bytes(d[k:k + 2], "big", signed=True) for k in range(0, len(d), 2)]
t, r = regs("0000")
names = {0x03:("operating state bits",None),0x04:("output sign 1 bits",None),0x05:("output sign 2 bits",None),0x06:("output sign 3 bits",None),
 0x07:("fault 1",None),0x08:("fault 2",None),0x09:("fault 3",None),0x0A:("fault 4",None),0x0B:("fault 5",None),0x0C:("fault 6",None),0x0D:("fault 7",None),
 0x0E:("water inlet",0.1),0x0F:("water tank",0.1),0x11:("ambient",0.5),0x12:("water outlet",0.1),0x15:("suction gas",0.5),0x16:("evaporator coil",0.5),
 0x1A:("internal coil",0.5),0x1B:("discharge",1),0x1C:("main EEV opening",None),0x1D:("assistant EEV opening",None),0x1E:("compressor Hz actual",None),
 0x1F:("inverter fault low",None),0x20:("inverter fault high",None),0x21:("DC bus V",None),0x23:("compressor current",None),0x24:("target Hz",None),
 0x26:("fan 1 rpm",None),0x27:("fan 2 rpm",None),0x28:("low-pressure saturation temp",0.1),0x2A:("DC pump speed",None),0x2B:("low pressure bar",0.01),
 0x2C:("reserved (n*0.1 bar)",0.1),0x2E:("compressor power",None)}
print(f"block 0x0000 at {t}")
for a, v in enumerate(r):
    nm, sc = names.get(a, ("(unnamed/reserved)", None))
    if a in names or v: print(f"  0x{a:04X} {nm:30s} raw {v:6d}" + (f"  = {v*sc:g}" if sc else (f"  bits {v & 0xFFFF:016b}" if 'bits' in nm or 'fault' in nm else "")))
t, p = regs("003F")
print(f"block 0x003F at {t}: {len(p)} registers")
want = {0x003F:"parameter sign 1 (bits)",0x0043:"mode",0x0047:"A01 action cycle s",0x0048:"opening 00 heating (n*2P)",0x004C:"opening 04 heating (n*2P)",
 0x0058:"lower limit 00 (n*2P)",0x0061:"min opening 0x0061 (n*2P)",0x00C0:"P05 heating set",0x00CE:"P23",0x00E7:"P01",0x00EA:"P14",
 0x00EC:"A02",0x00ED:"A03",0x00EE:"A04",0x00EF:"A05",0x00F0:"A06",0x0100:"B63",0x0127:"R08",0x0128:"R09",0x012B:"R12",0x0148:"P24",0x015F:"DC pump mode",0x0161:"manual pump speed"}
for a, nm in want.items():
    print(f"  0x{a:04X} {nm:28s} {p[a - 0x3F]}")
t, z = regs("7FF0")
print(f"block 0x7FF0 at {t}: {z}")
