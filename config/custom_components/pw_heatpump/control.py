"""Shared base for heat pump control entities (state from MQ push + shadow poll, writes via OpenAPI)."""
import asyncio

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from . import DOMAIN, SIGNAL, async_refresh_shadow

CONFIRM_DELAY_S = 6  # the pump re-reports a changed DP within ~5 s (tested 2026-12-02)


class HPControl:
    _attr_should_poll = False

    def __init__(self, hass, key: str, name: str, icon: str):
        self.hass = hass
        self._attr_unique_id = f"pw_heatpump_{key}"
        self._attr_name = f"Heat pump {name}"
        self._attr_icon = icon

    @property
    def _data(self) -> dict:
        return self.hass.data[DOMAIN]

    @property
    def available(self) -> bool:
        return bool(self._data.get("controls_ok")) and self._read() is not None

    def _read(self):
        raise NotImplementedError

    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._upd))

    @callback
    def _upd(self):
        self.async_write_ha_state()

    async def _write(self, coro) -> None:
        try:
            await coro
        except Exception as err:
            raise HomeAssistantError(f"Heat pump command failed: {err}") from err
        await asyncio.sleep(CONFIRM_DELAY_S)
        await async_refresh_shadow(self.hass)
