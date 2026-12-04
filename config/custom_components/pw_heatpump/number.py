"""User parameters held in parameter group 1 (DP 118). The pump applies setpoints only via this array, as the
Smart Life app does; writing DP 110-112 is accepted by the cloud but ignored by the pump (tested 2026-12-02)."""
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature

from .control import HPControl

GROUP_CODE, GROUP_DP = "parameter_group_1", 118
C = UnitOfTemperature.CELSIUS
# (key, name, icon, index in DP 118, min, max, unit) - ranges: EN technical manual appendix A (p. 139-141).
# Indexes confirmed by change-and-read-back: P03-P05 (2026-12-02), P18 (2026-12-03), P23 (2026-12-04).
NUMBERS = [
    ("heating_target", "Heating target", "mdi:radiator", 4, 15, 70, C),
    ("hot_water_target", "Hot water target", "mdi:water-boiler", 2, 28, 70, C),
    ("cooling_target", "Cooling target", "mdi:snowflake", 3, 7, 30, C),
    ("restart_differential_p01", "Restart differential P01", "mdi:delta", 0, 2, 18, C),
    ("curve_ambient_point_p23", "Curve ambient point P23", "mdi:chart-bell-curve", 12, 0, 40, C),
    ("curve_slope_p24", "Curve slope P24", "mdi:slope-uphill", 13, 1, 30, None),  # x0.1
]


async def async_setup_platform(hass, config, add, discovery_info=None):
    add([HPNumber(hass, *n) for n in NUMBERS])


class HPNumber(HPControl, NumberEntity):
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, hass, key, name, icon, index, lo, hi, unit):
        super().__init__(hass, key, name, icon)
        self._idx = index
        self._attr_native_min_value, self._attr_native_max_value = lo, hi
        self._attr_native_unit_of_measurement = unit

    def _read(self):
        arr = self._data.get("dp%d" % GROUP_DP)
        return arr[self._idx] if arr and self._idx < len(arr) else None

    @property
    def native_value(self):
        return self._read()

    async def async_set_native_value(self, value: float) -> None:
        v = int(round(value))
        if not self._attr_native_min_value <= v <= self._attr_native_max_value:
            raise ValueError(f"{v} outside {self._attr_native_min_value}-{self._attr_native_max_value}")
        await self._write(self._data["api"].set_param(GROUP_CODE, GROUP_DP, self._idx, v))
