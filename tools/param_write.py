"""Write ONE value of a Tuya parameter group (DP 118; DP 119-123 only as a test the owner asked for), then read it back and diff EVERY group.

Before the write it snapshots all parameter groups (DP 118-124, 126); after it, it snapshots again and prints any index
that moved outside the target (the 2026-12-04 lesson: a write to DP 124[17] silently set DP 124[1] from 5 to 16).

Runs inside the HA container, which holds the credentials; prints only the arrays, never a secret.
    ssh odroid 'docker exec -i homeassistant python3 - <group_code> <index> <value>' < tools/param_write.py
Example: parameter_group_1 11 1   (P22, heating curve on). Positions: docs/heatpump_manuals_and_parameters.md
§ Where settings sit in Tuya. It refuses DP 124: any cloud write there sets B63 from 5 to 16, and
only the display can set it back. DP 125 (reset) is not reachable. Never write an index whose meaning is a guess.
"""
import asyncio
import sys

import aiohttp
import yaml

sys.path.insert(0, "/config/custom_components/pw_heatpump")
from api import TuyaError, TuyaOpenAPI, decode_ints  # noqa: E402

GROUPS = {"parameter_group_%d" % i: dp for i, dp in zip(range(1, 7), (118, 119, 120, 121, 122, 123))}
ALL_GROUPS = dict(GROUPS, parameter_group_7=124, parameter_group_8=126)  # read and diffed, never written
READBACK_DELAY_S = 6


class SecretLoader(yaml.SafeLoader):
    pass


SecretLoader.add_constructor("!secret", lambda l, n: yaml.safe_load(open("/config/secrets.yaml"))[n.value])
SecretLoader.add_multi_constructor("!", lambda l, s, n: None)


async def snapshot(api):
    shadow = await api.get_shadow(list(ALL_GROUPS))
    return {dp: decode_ints(shadow[dp]) for dp in ALL_GROUPS.values() if isinstance(shadow.get(dp), str)}


def side_effects(before, after, dp, index):
    out = []
    for g in sorted(set(before) | set(after)):
        a, b = before.get(g), after.get(g)
        if a is None or b is None:
            out.append((g, "missing in one snapshot"))
            continue
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y and not (g == dp and i == index):
                out.append((g, i, x, y))
    return out


async def main(code, index, value):
    dp = GROUPS[code]
    conf = yaml.load(open("/config/configuration.yaml"), Loader=SecretLoader)["pw_heatpump"]
    async with aiohttp.ClientSession() as session:
        api = TuyaOpenAPI(session, conf.get("endpoint", "https://openapi.tuyaeu.com"),
                          conf["access_id"], conf["access_secret"], conf["device_id"])
        snap_before = await snapshot(api)
        before = snap_before[dp]
        print("before", dp, before)
        if before[index] == value:
            print("unchanged: value already", value)
            return
        try:
            print("landed", dp, await api.set_param(code, dp, index, value))
        except TuyaError as err:  # still print the whole-set diff below
            print("NOT CONFIRMED:", err)
        await asyncio.sleep(READBACK_DELAY_S)
        snap_after = await snapshot(api)
        after = snap_after[dp]
        print("after ", dp, after)
        diff = [i for i, (x, y) in enumerate(zip(before, after)) if x != y]
        print("changed indexes:", diff, "OK" if diff == [index] else "UNEXPECTED")
        side = side_effects(snap_before, snap_after, dp, index)
        print("other groups:", "no change in DP 118-124, 126" if not side else "SIDE EFFECTS " + repr(side))


code, index, value = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
if code == "parameter_group_7":
    sys.exit("refused: a cloud write to DP 124 sets B63 to 16; change DP 124 at the display")
if code not in GROUPS:
    sys.exit(f"unknown group {code}")
asyncio.run(main(code, index, value))
