"""Heating curve P22 (DP 118[11]). On: the pump heats to 20 + P24/10 * (P23 - ambient) C, clamped 20-70, and
ignores P05 without rewriting it; the change applies at once (tested 2026-12-04: compressor stopped within a
minute of P22 = 1 with the return 2 K below P05, and P05 stayed unchanged in DP 118)."""
from homeassistant.components.switch import SwitchEntity

from .control import HPControl

GROUP_CODE, GROUP_DP, INDEX = "parameter_group_1", 118, 11


async def async_setup_platform(hass, config, add, discovery_info=None):
    add([HPCurveSwitch(hass)])


class HPCurveSwitch(HPControl, SwitchEntity):
    def __init__(self, hass):
        super().__init__(hass, "heating_curve_p22", "Heating curve P22", "mdi:chart-bell-curve-cumulative")

    def _read(self):
        arr = self._data.get("dp%d" % GROUP_DP)
        return arr[INDEX] if arr and INDEX < len(arr) else None

    @property
    def is_on(self):
        return self._read() == 1

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(1)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(0)

    async def _set(self, value: int) -> None:
        await self._write(self._data["api"].set_param(GROUP_CODE, GROUP_DP, INDEX, value))
