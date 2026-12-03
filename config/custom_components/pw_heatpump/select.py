"""Operating mode (DP 5) and frequency mode (DP 2), written directly as Tuya properties."""
from homeassistant.components.select import SelectEntity

from .control import HPControl

# (key, name, icon, dp, tuya code, {tuya value: label})
SELECTS = [
    ("operating_mode", "Operating mode", "mdi:heat-pump", 5, "work_mode",
     {"heat": "Heating", "wth": "Hot water", "wth_heat": "Heating + hot water",
      "cool": "Cooling", "wth_cool": "Cooling + hot water"}),
    ("frequency_mode", "Frequency mode", "mdi:speedometer", 2, "mode",
     {"smart": "Smart", "mute": "Silent", "strong": "Power"}),
]


async def async_setup_platform(hass, config, add, discovery_info=None):
    add([HPSelect(hass, *s) for s in SELECTS])


class HPSelect(HPControl, SelectEntity):
    def __init__(self, hass, key, name, icon, dp, code, labels):
        super().__init__(hass, key, name, icon)
        self._dp, self._code, self._labels = dp, code, labels
        self._attr_options = list(labels.values())

    def _read(self):
        return self._data["raw"].get(self._dp)

    @property
    def current_option(self):
        return self._labels.get(self._read())

    async def async_select_option(self, option: str) -> None:
        value = next(k for k, v in self._labels.items() if v == option)
        await self._write(self._data["api"].issue({self._code: value}))
