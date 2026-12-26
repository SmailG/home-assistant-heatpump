"""Write the frequency mode (DP 2: smart | mute | strong), read it back, and diff EVERY parameter group.

Same discipline as param_write.py (every write is followed by a whole-set diff of DP 118-124, 126), for one of
the two non-parameter writes (the other: power_write.py) this project makes from outside HA. Runs inside the HA container; prints no secret.
    ssh odroid 'docker exec -i homeassistant python3 - <smart|mute|strong>' < tools/mode_write.py
"""
import asyncio
import sys

import aiohttp
import yaml

sys.path.insert(0, "/config/custom_components/pw_heatpump")
from api import TuyaOpenAPI, decode_ints  # noqa: E402

GROUPS = {"parameter_group_%d" % i: dp for i, dp in zip(range(1, 9), (118, 119, 120, 121, 122, 123, 124, 126))}
MODES = ("smart", "mute", "strong")
READBACK_DELAY_S = 6


class SecretLoader(yaml.SafeLoader):
    pass


SecretLoader.add_constructor("!secret", lambda l, n: yaml.safe_load(open("/config/secrets.yaml"))[n.value])
SecretLoader.add_multi_constructor("!", lambda l, s, n: None)


async def snapshot(api):
    shadow = await api.get_shadow(list(GROUPS) + ["mode"])
    groups = {dp: decode_ints(shadow[dp]) for dp in GROUPS.values() if isinstance(shadow.get(dp), str)}
    return groups, shadow.get(2)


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
        print("mode before:", mode_before)
        if mode_before == mode:
            print("unchanged: mode already", mode)
            return
        await api.issue({"mode": mode})
        print("sent: mode =", mode)
        await asyncio.sleep(READBACK_DELAY_S)
        groups_after, mode_after = await snapshot(api)
        print("mode after: ", mode_after, "OK" if mode_after == mode else "NOT APPLIED")
        side = side_effects(groups_before, groups_after)
        print("parameter groups:", "no change in DP 118-124, 126" if not side else "SIDE EFFECTS " + repr(side))


mode = sys.argv[1] if len(sys.argv) > 1 else ""
if mode not in MODES:
    sys.exit(f"usage: mode_write.py {'|'.join(MODES)}")
asyncio.run(main(mode))
