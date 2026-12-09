"""Read-only: print the pump's Tuya parameter groups (DP 118-124, 126) from the OpenAPI device shadow.

Runs inside the HA container, which holds the credentials; prints only the decoded arrays, never a secret.
    ssh odroid 'docker exec -i homeassistant python3 - [code ...]' < tools/shadow_read.py
No codes = all parameter groups. Example code: parameter_group_2.
--json: print one JSON object {dp: array} for the requested groups instead of one line per group (tools/shadow_snapshot.sh
saves it to logs/shadow/ and diffs it against the previous snapshot, the mechanical whole-set diff after an owner write).
"""
import asyncio
import json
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
        decoded = {GROUPS[code]: (decode_ints(v) if isinstance(v := shadow.get(GROUPS[code]), str) else v) for code in codes}
        if as_json:
            print(json.dumps(decoded, sort_keys=True))
            return
        for code in codes:
            print(GROUPS[code], code, decoded[GROUPS[code]])


args = sys.argv[1:]
as_json = "--json" in args
args = [a for a in args if a != "--json"]
asyncio.run(main(args or list(GROUPS)))
