"""The integration's Tuya client against a stub server: what happens when the access token is refused.
uv run -q --with aiohttp python tools/test_tuya_api.py    (no network: the HTTP session is a stub)"""
import asyncio
import importlib.util
import pathlib
import unittest

API = pathlib.Path(__file__).resolve().parent.parent / "config/custom_components/pw_heatpump/api.py"
spec = importlib.util.spec_from_file_location("pw_api", API)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class Reply:
    def __init__(self, data):
        self.data = data

    async def __aenter__(self):
        await asyncio.sleep(0)
        return self

    async def __aexit__(self, *_exc):
        return False

    async def json(self, content_type=None):
        return self.data


class Tuya:
    """Hands out tokens t1, t2, ... and refuses every token in `refused` with `code`; keeps one parameter group that a write changes.
    same_token: hands out t1 every time, as Tuya does while a token lives (12-31 03:55), and refuses the first `same_token` calls."""

    def __init__(self, refused=(), code=1010, no_token=(), same_token=0):
        self.refused, self.code, self.no_token, self.same_token = set(refused), code, set(no_token), same_token
        self.tokens, self.calls, self.group = 0, [], [1, 2, 3]

    def request(self, method, url, data=None, headers=None, timeout=None):
        token = headers.get("access_token", "")
        if "/token?" in url:
            self.tokens += 1
            if self.tokens in self.no_token:
                return Reply({"success": False, "code": 500, "msg": "system error"})
            return Reply({"success": True, "result": {"access_token": "t1" if self.same_token else f"t{self.tokens}", "expire_time": 7200}})
        self.calls.append((method, token))
        if token in self.refused or len(self.calls) <= self.same_token:
            return Reply({"success": False, "code": self.code, "msg": "token invalid"})
        if method == "POST":
            body = api.json.loads(api.json.loads(data)["properties"])
            self.group = api.decode_ints(body["parameter_group_1"])
            return Reply({"success": True, "result": {}})
        return Reply({"success": True, "result": {"properties": [{"dp_id": 118, "value": api.encode_ints(self.group)}]}})


def client(server):
    return api.TuyaOpenAPI(server, "https://stub", "id", "secret", "dev")


class TokenRefused(unittest.TestCase):
    def setUp(self):
        api.CONFIRM_POLL_S = 0
        api._LOGGER.disabled = True

    def test_a_refused_token_is_replaced_and_the_write_lands(self):
        for code in (1010, 1011, 1012):
            server = Tuya(refused=["t1"], code=code)
            self.assertEqual(asyncio.run(client(server).set_param("parameter_group_1", 118, 1, 9)), [1, 9, 3])
            self.assertEqual((server.group, server.tokens), ([1, 9, 3], 2))
            self.assertEqual(server.calls, [("GET", "t1"), ("GET", "t2"), ("POST", "t2"), ("GET", "t2")])

    def test_a_write_refused_by_its_own_token_is_sent_again_once(self):
        server = Tuya()
        tuya = client(server)

        async def go():
            await tuya.get_shadow()
            server.refused.add("t1")
            await tuya.issue({"parameter_group_1": api.encode_ints([4, 5, 6])})
        asyncio.run(go())
        self.assertEqual((server.group, server.calls[1:]), ([4, 5, 6], [("POST", "t1"), ("POST", "t2")]))

    def test_a_second_refusal_is_reported_and_not_repeated(self):
        server = Tuya(refused=["t1", "t2", "t3"])
        with self.assertRaisesRegex(api.TuyaError, "1010"):
            asyncio.run(client(server).get_shadow())
        self.assertEqual((len(server.calls), server.tokens), (2, 2))

    def test_no_new_token_reports_the_write_as_failed_and_the_next_call_recovers(self):
        server = Tuya(refused=["t1"], no_token=[2])
        tuya = client(server)

        async def go():
            with self.assertRaisesRegex(api.TuyaError, "500"):
                await tuya.issue({"parameter_group_1": api.encode_ints([4, 5, 6])})
            self.assertEqual(server.group, [1, 2, 3])
            await tuya.issue({"parameter_group_1": api.encode_ints([4, 5, 6])})
        asyncio.run(go())
        self.assertEqual((server.group, server.tokens), ([4, 5, 6], 3))

    def test_a_refusal_is_logged(self):
        api._LOGGER.disabled = False
        with self.assertLogs(api._LOGGER, "WARNING") as log:
            asyncio.run(client(Tuya(refused=["t1"])).get_shadow())
        self.assertEqual(len(log.output), 1)
        self.assertIn("1010", log.output[0])
        for hidden in ("t1", "t2", "secret"):
            self.assertNotIn(hidden, log.output[0])

    def test_the_same_token_handed_out_again_works_if_accepted_and_fails_loudly_if_not(self):
        new = {"parameter_group_1": api.encode_ints([4, 5, 6])}
        accepted = Tuya(same_token=1)
        asyncio.run(client(accepted).issue(new))
        self.assertEqual((accepted.group, accepted.calls), ([4, 5, 6], [("POST", "t1"), ("POST", "t1")]))
        refused = Tuya(same_token=2)
        with self.assertRaisesRegex(api.TuyaError, "1010"):
            asyncio.run(client(refused).issue(new))
        self.assertEqual((refused.group, len(refused.calls)), ([1, 2, 3], 2))

    def test_a_poll_and_a_write_refused_together_both_finish(self):
        for poll_first in (True, False):
            server = Tuya()
            tuya = client(server)

            async def go():
                await tuya.get_shadow()
                server.refused.add("t1")
                jobs = [tuya.get_shadow(), tuya.set_param("parameter_group_1", 118, 1, 9)]
                await asyncio.gather(*(jobs if poll_first else jobs[::-1]))
            asyncio.run(go())
            self.assertEqual((server.group, sum(m == "POST" for m, _ in server.calls)), ([1, 9, 3], 1))

    def test_another_error_is_not_repeated(self):
        server = Tuya(refused=["t1"], code=2001)
        with self.assertRaisesRegex(api.TuyaError, "2001"):
            asyncio.run(client(server).get_shadow())
        self.assertEqual((len(server.calls), server.tokens), (1, 1))

    def test_a_good_token_is_kept(self):
        server = Tuya()
        tuya = client(server)

        async def go():
            await tuya.get_shadow()
            await tuya.get_shadow()
        asyncio.run(go())
        self.assertEqual(server.tokens, 1)

    def test_a_token_already_replaced_by_another_call_is_kept(self):
        server = Tuya(refused=["t1"])
        tuya = client(server)
        real = tuya._call

        async def call(method, path, body=None, token=""):
            if token == "t1":  # while this call waits, another one has already fetched t2
                tuya._token, server.tokens = "t2", 2
            return await real(method, path, body, token)
        tuya._call = call
        asyncio.run(tuya.get_shadow())
        self.assertEqual((server.calls, server.tokens), ([("GET", "t1"), ("GET", "t2")], 2))


if __name__ == "__main__":
    unittest.main()
