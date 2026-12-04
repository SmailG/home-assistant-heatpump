"""Write ONE value of a Tuya parameter group (DP 118-124), then read it back.

Runs inside the HA container, which holds the credentials; prints only the arrays, never a secret.
    ssh odroid 'docker exec -i homeassistant python3 - <group_code> <index> <value>' < tools/param_write.py
Example: parameter_group_1 11 1   (P22, heating curve on). Positions: config/heatpump_manuals_and_parameters.md
§ Where settings sit in Tuya. Never use this on DP 125 (reset) and never on an index whose meaning is a guess.
"""
import asyncio
import sys

import aiohttp
import yaml

sys.path.insert(0, "/config/custom_components/pw_heatpump")
from api import TuyaOpenAPI, decode_ints  # noqa: E402

GROUPS = {"parameter_group_%d" % i: dp for i, dp in zip(range(1, 8), (118, 119, 120, 121, 122, 123, 124))}
READBACK_DELAY_S = 6


class SecretLoader(yaml.SafeLoader):
    pass


SecretLoader.add_constructor("!secret", lambda l, n: yaml.safe_load(open("/config/secrets.yaml"))[n.value])
SecretLoader.add_multi_constructor("!", lambda l, s, n: None)


async def main(code, index, value):
    dp = GROUPS[code]
    conf = yaml.load(open("/config/configuration.yaml"), Loader=SecretLoader)["pw_heatpump"]
    async with aiohttp.ClientSession() as session:
        api = TuyaOpenAPI(session, conf.get("endpoint", "https://openapi.tuyaeu.com"),
                          conf["access_id"], conf["access_secret"], conf["device_id"])
        before = decode_ints((await api.get_shadow([code]))[dp])
        print("before", dp, before)
        if before[index] == value:
            print("unchanged: value already", value)
            return
        sent = await api.set_param(code, dp, index, value)
        print("sent  ", dp, sent)
        await asyncio.sleep(READBACK_DELAY_S)
        after = decode_ints((await api.get_shadow([code]))[dp])
        print("after ", dp, after)
        diff = [i for i, (x, y) in enumerate(zip(before, after)) if x != y]
        print("changed indexes:", diff, "OK" if diff == [index] else "UNEXPECTED")


code, index, value = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
if code not in GROUPS:
    sys.exit(f"unknown group {code}")
asyncio.run(main(code, index, value))
