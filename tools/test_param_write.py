"""Tests for the DP 118 read-modify-write in config/custom_components/pw_heatpump/api.py, against a shadow that lags a write.

Run: python3 -I tools/test_param_write.py [path to api.py]
Case 1 is the 2026-12-20 11:22:59 loss: P22 and P23 written 16 ms apart, P23 landed and P22 did not.
"""
import asyncio
import importlib.util
import pathlib
import runpy
import sys
import types
import unittest
from unittest import mock

sys.modules.setdefault("aiohttp", types.ModuleType("aiohttp"))
sys.modules["aiohttp"].ClientSession = object
API = pathlib.Path(sys.argv.pop(1)) if len(sys.argv) > 1 else (
    pathlib.Path(__file__).resolve().parents[1] / "config/custom_components/pw_heatpump/api.py")
spec = importlib.util.spec_from_file_location("hp_api", API)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)
api.CONFIRM_POLL_S, api.CONFIRM_TIMEOUT_S = 0.005, 0.8  # far above LAG_S: at 0.06 a busy machine failed it (12-26)

CODE, DP, P22, P23 = "parameter_group_1", 118, 11, 12
LAG_S = 0.02


class LaggingPump(api.TuyaOpenAPI):
    """The shadow reports an issued array only LAG_S later; the first `drop` issues are accepted and never applied."""

    def __init__(self, drop=0, other_writer=None):
        super().__init__(None, "", "", "", "")
        self.shadow, self.sent = [0] * 20, []
        self.drop, self.other_writer = drop, other_writer

    async def get_shadow(self, codes=None):
        await asyncio.sleep(0)
        return {DP: api.encode_ints(self.shadow)}

    async def issue(self, props):
        arr = api.decode_ints(props[CODE])
        self.sent.append(arr)
        if self.other_writer:
            self.shadow = self.other_writer(list(self.shadow))
        if self.drop:
            self.drop -= 1
            return
        asyncio.get_running_loop().call_later(LAG_S, setattr, self, "shadow", arr)


class ParamWrite(unittest.IsolatedAsyncioTestCase):
    async def test_two_writes_at_once_both_land(self):
        pump = LaggingPump()
        await asyncio.gather(pump.set_param(CODE, DP, P22, 1), pump.set_param(CODE, DP, P23, 30))
        await asyncio.sleep(LAG_S * 2)
        self.assertEqual((pump.shadow[P22], pump.shadow[P23]), (1, 30))

    async def test_a_dropped_write_is_sent_again_on_the_fresh_array(self):
        def app_sets_p05(arr):
            arr[4] = 44
            return arr
        pump = LaggingPump(drop=1, other_writer=app_sets_p05)
        landed = await pump.set_param(CODE, DP, P23, 30)
        self.assertEqual((landed[P23], landed[4]), (30, 44))

    async def test_a_write_that_never_lands_raises(self):
        pump = LaggingPump(drop=99)
        with self.assertRaises(api.TuyaError):
            await pump.set_param(CODE, DP, P23, 30)
        self.assertEqual(len(pump.sent), 2)

    async def test_a_different_value_from_the_app_is_not_overwritten(self):
        def app_sets_p23(arr):
            arr[P23] = 25
            return arr
        pump = LaggingPump(drop=99, other_writer=app_sets_p23)
        with self.assertRaises(api.TuyaError):
            await pump.set_param(CODE, DP, P23, 30)
        self.assertEqual(len(pump.sent), 1)

    async def test_index_outside_the_array_raises_before_sending(self):
        pump = LaggingPump()
        with self.assertRaises(api.TuyaError):
            await pump.set_param(CODE, DP, 20, 1)
        self.assertEqual(pump.sent, [])


class LoaderStub:
    add_constructor = add_multi_constructor = classmethod(lambda cls, tag, fn: None)


class ParamWriteTool(unittest.TestCase):
    """tools/param_write.py with its libraries stubbed: which groups it lets through to the write."""

    def start(self, group):
        with mock.patch.dict(sys.modules, aiohttp=mock.MagicMock(), yaml=types.SimpleNamespace(SafeLoader=LoaderStub), api=mock.MagicMock()), \
                mock.patch.object(sys, "argv", ["param_write.py", group, "17", "0"]), \
                mock.patch("asyncio.run", side_effect=lambda coro: coro.close()) as run:
            try:
                self.names = runpy.run_path(str(pathlib.Path(__file__).with_name("param_write.py")))
            except SystemExit as stop:
                return run.call_count, str(stop)
            return run.call_count, ""

    def test_dp_124_is_refused_before_anything_is_sent(self):
        calls, why = self.start("parameter_group_7")
        self.assertEqual(calls, 0)
        self.assertIn("DP 124", why)

    def test_user_and_factory_test_groups_go_through(self):
        for group in ("parameter_group_1", "parameter_group_6"):
            self.assertEqual(self.start(group), (1, ""))

    def test_the_diff_reads_every_group_at_its_own_dp(self):
        self.start("parameter_group_1")
        expected = {f"parameter_group_{n}": 117 + n for n in range(1, 8)} | {"parameter_group_8": 126}
        self.assertEqual(self.names["ALL_GROUPS"], expected)
        self.assertNotIn("parameter_group_7", self.names["GROUPS"])


if __name__ == "__main__":
    unittest.main()
