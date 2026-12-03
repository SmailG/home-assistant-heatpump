"""Read-only: print the pump's Tuya parameter groups (DP 118-124, 126) from the OpenAPI device shadow.

Runs inside the HA container, which holds the credentials; prints only the decoded arrays, never a secret.
    ssh odroid 'docker exec -i homeassistant python3 - [code ...]' < tools/shadow_read.py
No codes = all parameter groups. Example code: parameter_group_2.
"""
import asyncio
import sys

import aiohttp
import yaml

sys.path.insert(0, "/config/custom_components/pw_heatpump")
from api import TuyaOpenAPI, decode_ints  # noqa: E402

GROUPS = {"parameter_group_%d" % i: dp for i, dp in zip(range(1, 9), (118, 119, 120, 121, 122, 123, 124, 126))}


class SecretLoader(yaml.SafeLoader):
    pass


SecretLoader.add_constructor("!secret", lambda l, n: yaml.safe_load(open("/config/secrets.yaml"))[n.value])
SecretLoader.add_multi_constructor("!", lambda l, s, n: None)


async def main(codes):
    conf = yaml.load(open("/config/configuration.yaml"), Loader=SecretLoader)["pw_heatpump"]
    async with aiohttp.ClientSession() as session:
        api = TuyaOpenAPI(session, conf.get("endpoint", "https://openapi.tuyaeu.com"),
                          conf["access_id"], conf["access_secret"], conf["device_id"])
        shadow = await api.get_shadow(codes)
        for code in codes:
            val = shadow.get(GROUPS[code])
            print(GROUPS[code], code, decode_ints(val) if isinstance(val, str) else val)


asyncio.run(main(sys.argv[1:] or list(GROUPS)))
