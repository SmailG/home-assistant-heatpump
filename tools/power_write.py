"""Write the power switch (DP 1: on | off), read it back, and diff EVERY parameter group.

Same discipline as param_write.py (every write is followed by a whole-set diff of DP 118-124, 126), for one of
the two non-parameter writes (the other: mode_write.py) this project makes from outside HA. Runs inside the HA container; prints no secret.
    ssh odroid 'docker exec -i homeassistant python3 - <on|off>' < tools/power_write.py
Used for the controlled baseline start of 2026-12-08 (design doc § 7 item 5). Off also stops the circulation pump, so the next start is one
after a power cut: it boosts at frequency point 10 on a stagnant return sensor.
"""
import asyncio
import sys

import aiohttp
import yaml

sys.path.insert(0, "/config/custom_components/pw_heatpump")
from api import TuyaOpenAPI, decode_ints  # noqa: E402

GROUPS = {"parameter_group_%d" % i: dp for i, dp in zip(range(1, 9), (118, 119, 120, 121, 122, 123, 124, 126))}
MODES = {"on": True, "off": False}
READBACK_DELAY_S = 6


class SecretLoader(yaml.SafeLoader):
    pass


SecretLoader.add_constructor("!secret", lambda l, n: yaml.safe_load(open("/config/secrets.yaml"))[n.value])
SecretLoader.add_multi_constructor("!", lambda l, s, n: None)


async def snapshot(api):
    shadow = await api.get_shadow(list(GROUPS) + ["switch"])
    groups = {dp: decode_ints(shadow[dp]) for dp in GROUPS.values() if isinstance(shadow.get(dp), str)}
    return groups, shadow.get(1)


def side_effects(before, after):
    out = []
    for g in sorted(set(before) | set(after)):
        a, b = before.get(g), after.get(g)
        if a is None or b is None:
            out.append((g, "missing in one snapshot"))
            continue
        out.extend((g, i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y)
    return out


async def main(mode):
    conf = yaml.load(open("/config/configuration.yaml"), Loader=SecretLoader)["pw_heatpump"]
    async with aiohttp.ClientSession() as session:
        api = TuyaOpenAPI(session, conf.get("endpoint", "https://openapi.tuyaeu.com"),
                          conf["access_id"], conf["access_secret"], conf["device_id"])
        groups_before, mode_before = await snapshot(api)
        print("switch before:", mode_before)
        if mode_before == MODES[mode]:
            print("unchanged: switch already", mode)
            return
        await api.issue({"switch": MODES[mode]})
        print("sent: switch =", MODES[mode])
        await asyncio.sleep(READBACK_DELAY_S)
        groups_after, mode_after = await snapshot(api)
        print("switch after: ", mode_after, "OK" if mode_after == MODES[mode] else "NOT APPLIED")
        side = side_effects(groups_before, groups_after)
        print("parameter groups:", "no change in DP 118-124, 126" if not side else "SIDE EFFECTS " + repr(side))


mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode not in MODES:
    sys.exit("usage: power_write.py on|off")
asyncio.run(main(mode))
