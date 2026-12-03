from homeassistant.components.sensor import SensorEntity, SensorStateClass, SensorDeviceClass as D
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from . import DOMAIN, SIGNAL
from .faults import active_codes, describe, er20_detail

C, W, V, A, HZ, P = "°C", "W", "V", "A", "Hz", "%"
# (key, name, dp, index, scale, unit, device_class)
MAP = [
 ("water_in","Water inlet",101,0,1,C,D.TEMPERATURE),
 ("water_out","Water outlet",101,1,1,C,D.TEMPERATURE),
 ("ambient","Ambient",101,2,1,C,D.TEMPERATURE),
 ("discharge","Discharge gas",101,3,1,C,D.TEMPERATURE),
 ("suction","Suction gas",101,4,1,C,D.TEMPERATURE),
 ("evap_coil","Evaporator coil",101,5,1,C,D.TEMPERATURE),
 ("cond_coil","Cooling coil (condenser liquid)",101,6,1,C,D.TEMPERATURE),
 ("tank","Water tank",101,7,1,C,D.TEMPERATURE),
 ("eev_main","Main EEV",101,8,1,"steps",None),
 ("eev_aux","Aux EEV",101,9,1,"steps",None),
 ("comp_current","Compressor current",101,10,1,A,D.CURRENT),
 ("heatsink","Heatsink",101,11,1,C,D.TEMPERATURE),
 ("dc_bus","DC bus",101,12,1,V,D.VOLTAGE),
 ("comp_hz","Compressor frequency",101,13,1,HZ,D.FREQUENCY),
 ("fan1","Fan 1",101,14,1,"rpm",None),
 ("fan2","Fan 2",101,15,1,"rpm",None),
 ("lp_bar","Low pressure",101,16,1,"bar",D.PRESSURE),
 ("lp_sat","Low pressure saturation",101,17,1,C,D.TEMPERATURE),
 ("heat_out","Heat output",140,0,0.1,"kW",D.POWER),
 ("flow","Water flow",140,1,0.01,"m³/h",D.VOLUME_FLOW_RATE),
 ("machine_current","Machine current per phase",140,2,0.1,A,D.CURRENT),  # status value 27, EN technical manual p. 80
 ("voltage","Supply voltage",140,3,1,V,D.VOLTAGE),
 ("power","Electrical power",140,4,1,W,D.POWER),
 ("cop","COP",140,5,0.1,None,None),
 ("pump_target","Pump target",140,6,1,P,None),
 ("pump_actual","Pump actual",140,7,0.1,P,None),
 ("unknown_140_10","Unknown 140[10]",140,10,1,None,None),
 ("pump_speed_setting","Circulation pump speed setting",119,1,1,P,None),  # changes by itself while running (owner-identified 2026-12-04); from the 15-min shadow poll
]

# (key, name, dp): plain values; 0 = no fault. Filled by the shadow poll or an MQ push.
RAW = [("fault", "Fault bitmap", 15), ("fault_code", "Fault code", 199)]

async def async_setup_platform(hass, config, add, discovery_info=None):
    add([HP(hass, *m) for m in MAP] + [RawHP(hass, *r) for r in RAW] + [FaultSummary()])

class RawHP(SensorEntity):
    _attr_should_poll = False
    _attr_icon = "mdi:alert-circle-outline"
    def __init__(self, hass, key, name, dp):
        self._dp = dp
        self._attr_unique_id = f"pw_heatpump_{key}"
        self._attr_name = f"Heat pump {name}"
    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._upd))
    @callback
    def _upd(self):
        v = self.hass.data[DOMAIN]["raw"].get(self._dp)
        if v is not None:
            self._attr_native_value = v
            self.async_write_ha_state()

class HP(SensorEntity):
    _attr_should_poll = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    def __init__(self, hass, key, name, dp, idx, scale, unit, dc):
        self._dp, self._idx, self._scale = dp, idx, scale
        self._attr_unique_id = f"pw_heatpump_{key}"
        self._attr_name = f"Heat pump {name}"
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = dc
        if scale != 1:
            self._attr_suggested_display_precision = 1 if scale == 0.1 else 2
    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._upd))
    @callback
    def _upd(self):
        arr = self.hass.data[DOMAIN].get(f"dp{self._dp}")
        if not arr or self._idx >= len(arr):
            return
        v = arr[self._idx] * self._scale
        self._attr_native_value = round(v, 2) if self._scale != 1 else v
        self.async_write_ha_state()

class FaultSummary(SensorEntity):
    """'OK' or the active Er codes with the manual's text (DP 15 bitmap + DP 199)."""
    _attr_should_poll = False
    _attr_unique_id = "pw_heatpump_faults"
    _attr_name = "Heat pump faults"
    _attr_icon = "mdi:alert-octagon-outline"
    MAX_STATE = 255
    async def async_added_to_hass(self):
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self._upd))
    @callback
    def _upd(self):
        raw = self.hass.data[DOMAIN]["raw"]
        bitmap = raw.get(15)
        if bitmap is None:
            return
        codes = active_codes(int(bitmap))
        detail = int(raw.get(199) or 0)
        self._attr_native_value = ("; ".join(f"{c} {describe(c)}" for c in codes) or "OK")[:self.MAX_STATE]
        self._attr_extra_state_attributes = {
            "codes": codes, "bitmap": int(bitmap), "detail_code": detail,
            "er20_detail_hint": er20_detail(detail) if "Er20" in codes else [],
            "manual": "heatpump_manuals_and_parameters.md section Faults; EN technical manual 10.1/10.3 (p. 92-129)",
        }
        self.async_write_ha_state()
