"""Fault decoding. Bit order: the Tuya thing model's label list for DP 15 'fault' (read 2026-12-02).
Texts: Power World English technical manual v1.4, sections 10.1 and 10.3 (p. 92-129); same codes as the German manual 12.1.
Er73: only in the LWP rebadge manual of the same controller (heatpump_manual_EN_rebadge_LWP.pdf)."""

BITMAP_LABELS = ["Er03", "Er73", "Er05", "Er06", "Er09", "Er10", "Er12", "Er14", "Er15", "Er16", "Er18",
                 "Er20", "Er21", "Er23", "Er26", "Er27", "Er29", "Er32", "Er33", "Er34", "Er42", "Er62",
                 "Er63", "Er64", "Er66", "Er67", "Er68", "Er69", "Er70", "Er01"]

ER_TEXT = {
    "Er01": "Wrong phase order on the 3-phase supply (swap two phases, power off)",
    "Er03": "Water flow failure",
    "Er04": "Antifreeze protection (winter)",
    "Er05": "High-pressure fault",
    "Er06": "Low-pressure fault",
    "Er09": "Communication fault",
    "Er10": "Inverter module communication fault",
    "Er12": "Discharge temperature too high (protection)",
    "Er14": "Water tank temperature sensor fault",
    "Er15": "Water inlet temperature sensor fault",
    "Er16": "Evaporator coil temperature sensor fault",
    "Er18": "Discharge temperature sensor fault",
    "Er20": "Inverter module protection (see detail)",
    "Er21": "Ambient temperature sensor fault",
    "Er23": "Cooling outlet water too cold (protection)",
    "Er26": "Heat sink temperature fault",
    "Er27": "Water outlet temperature sensor fault",
    "Er29": "Return gas temperature sensor fault",
    "Er32": "Heating outlet water too hot (protection)",
    "Er33": "Coil temperature too high",
    "Er34": "Inverter module temperature too high",
    "Er35": "Compressor over-current protection",
    "Er42": "Cooling coil temperature sensor fault",
    "Er46": "DC fan motor failure",
    "Er62": "Economizer inlet temperature fault",
    "Er63": "Economizer outlet temperature fault",
    "Er64": "DC fan 1 fault",
    "Er66": "DC fan 2 fault",
    "Er67": "Low-pressure switch fault",
    "Er68": "High-pressure switch fault",
    "Er69": "Low-pressure protection (pressure too low)",
    "Er70": "High-pressure protection (pressure too high)",
    "Er73": "Expansion board communication error",
}

# Er 20 detail: two classes; codes in one class add up when several are active (manual p.56-57).
ER20_DETAIL = {
    1: "IPM overcurrent", 2: "Compressor out of sync", 8: "Compressor output phase missing",
    16: "DC bus undervoltage", 32: "DC bus overvoltage", 64: "Heat sink overtemperature",
    128: "Heat sink temperature sensor fault",
    257: "Inverter gets no command from main controller", 258: "AC input phase missing",
    260: "AC input overcurrent", 264: "AC input undervoltage", 272: "Compressor high-pressure fault",
    288: "IPM overtemperature", 320: "Compressor peak current too high", 384: "PFC module overtemperature",
}
SECOND_CLASS_BASE = 256


def active_codes(bitmap: int) -> list[str]:
    return [label for i, label in enumerate(BITMAP_LABELS) if bitmap >> i & 1]


def describe(code: str) -> str:
    return ER_TEXT.get(code, "Not in the manual")


def er20_detail(value: int) -> list[str]:
    """Split an Er 20 detail value into its parts. Unverified that DP 199 carries it: shown as a hint only."""
    if value <= 0:
        return []
    base, bits = (SECOND_CLASS_BASE, value - SECOND_CLASS_BASE) if value > SECOND_CLASS_BASE else (0, value)
    return [ER20_DETAIL.get(base + b, f"code {base + b}") for b in (1 << i for i in range(8)) if bits & b]
