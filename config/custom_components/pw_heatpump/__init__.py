"""Decode Power World heat pump raw Tuya DPs into sensors; optional controls via Tuya OpenAPI."""
import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.discovery import async_load_platform
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_interval

from .api import TuyaOpenAPI, decode_ints

_LOGGER = logging.getLogger(__name__)
DOMAIN = "pw_heatpump"
SIGNAL = "pw_heatpump_update"
DEFAULT_ENDPOINT = "https://openapi.tuyaeu.com"
TICK = timedelta(seconds=30)
# Shadow poll fills DPs the MQ stream only pushes on change (modes, setpoints). Keep it slow: API quota.
SHADOW_POLL = timedelta(minutes=15)
FIRST_ATTACH_DELAY_S = 20


def store(data: dict, dp: int, val) -> None:
    """Keep the raw value; decode base64 int32 arrays (dp >= 100) into data['dp<N>']."""
    data["raw"][dp] = val
    if isinstance(val, str) and dp >= 100:
        try:
            data["dp%d" % dp] = decode_ints(val)
        except ValueError:  # not base64 int32: keep raw only
            pass


async def async_setup(hass: HomeAssistant, config):
    conf = config.get(DOMAIN, {})
    dev_id = conf.get("device_id")
    data = hass.data[DOMAIN] = {"dev_id": dev_id, "dp101": None, "dp140": None, "mq": None,
                                "raw": {}, "api": None}

    def listener(msg):
        try:
            d = msg.get("data", {})
            if d.get("devId") != dev_id:
                return
            for s in d.get("status", []):
                dp = s.get("dpId")
                if dp is None:
                    continue
                if dp not in data["raw"]:
                    _LOGGER.info("new dp %s (%s): %r", dp, s.get("code"), s.get("value"))
                store(data, dp, s.get("value"))
        except Exception:  # never break the tuya MQ thread
            _LOGGER.exception("decode failed")

    @callback
    def tick(_now=None):
        # (re)attach to the current tuya MQ: it is recreated on token refresh
        for entry in hass.config_entries.async_entries("tuya"):
            mgr = getattr(getattr(entry, "runtime_data", None), "manager", None)
            mq = getattr(mgr, "mq", None)
            if mq is not None and data["mq"] is not mq:
                mq.add_message_listener(listener)
                data["mq"] = mq
                _LOGGER.info("attached to tuya MQ")
        async_dispatcher_send(hass, SIGNAL)

    async_track_time_interval(hass, tick, TICK)
    hass.loop.call_later(FIRST_ATTACH_DELAY_S, tick)
    hass.async_create_task(async_load_platform(hass, "sensor", DOMAIN, {}, config))

    # Controls are optional: logging above never depends on OpenAPI credentials or Tuya's IoT Core trial.
    if conf.get("access_id") and conf.get("access_secret"):
        data["api"] = TuyaOpenAPI(async_get_clientsession(hass), conf.get("endpoint", DEFAULT_ENDPOINT),
                                  conf["access_id"], conf["access_secret"], dev_id)

        async def poll(_now=None):
            await async_refresh_shadow(hass)

        async_track_time_interval(hass, poll, SHADOW_POLL)
        hass.async_create_task(poll())
        for platform in ("select", "number", "switch"):
            hass.async_create_task(async_load_platform(hass, platform, DOMAIN, {}, config))
    return True


async def async_refresh_shadow(hass: HomeAssistant) -> None:
    data = hass.data[DOMAIN]
    try:
        for dp, val in (await data["api"].get_shadow()).items():
            store(data, dp, val)
        data["controls_ok"] = True
    except Exception as err:  # noqa: BLE001 - report and keep running
        if data.get("controls_ok", True):
            _LOGGER.warning("Tuya OpenAPI shadow read failed, controls unavailable: %s", err)
        data["controls_ok"] = False
    async_dispatcher_send(hass, SIGNAL)
