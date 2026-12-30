"""Open/closed, motion, tamper, power, battery and connectivity."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass as Cls
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory

from .entity import DetectEntity, GuardEntity, add_detects

DIAG = EntityCategory.DIAGNOSTIC

# key: (device class, category, reader returning True/False/None)
GUARD = {
    "motion": (Cls.MOTION, None, lambda d: d.get("ambient_motion_detected")),
    "tamper": (Cls.TAMPER, DIAG, lambda d: d.get("tamper_state") == "TAMPERED"),
    "mains_power": (Cls.PLUG, DIAG, lambda d: (d.get("power") or {}).get("ac_present")),
    "connectivity": (Cls.CONNECTIVITY, DIAG, lambda d: d.get("online")),
    "problem": (Cls.PROBLEM, DIAG, lambda d: bool(d.get("health_alerts"))),
    "charging": (Cls.BATTERY_CHARGING, DIAG, lambda d: (d.get("power") or {}).get("charging")),
}
DETECT = {
    "opening": (
        Cls.OPENING,
        None,
        lambda d: {"OPEN": True, "CLOSED": False}.get(d.get("open_close_state")),
    ),
    "motion": (Cls.MOTION, None, lambda d: d.get("motion_detected")),
    "tamper": (Cls.TAMPER, DIAG, lambda d: d.get("tamper_state") == "TAMPERED"),
    "battery_low": (Cls.BATTERY, DIAG, lambda d: d.get("battery_status") in ("LOW", "CRITICAL")),
    "connectivity": (Cls.CONNECTIVITY, DIAG, lambda d: d.get("online")),
    "battery_degraded": (Cls.PROBLEM, DIAG, lambda d: d.get("battery_degraded")),
}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities([GuardBinary(coordinator, key) for key in GUARD])
    add_detects(
        entry,
        async_add_entities,
        lambda node_id: [DetectBinary(coordinator, node_id, key) for key in DETECT],
    )


class GuardBinary(GuardEntity, BinarySensorEntity):
    def __init__(self, coordinator, key) -> None:
        super().__init__(coordinator, key)
        self._attr_device_class, self._attr_entity_category, self._read = GUARD[key]
        self.needs_guard_online = key not in ("connectivity", "problem")
        if key == "problem":
            self._attr_translation_key = "problem"

    @property
    def is_on(self):
        return self._read(self.coordinator.data)

    @property
    def extra_state_attributes(self):
        if self.device_class != Cls.PROBLEM:
            return None
        alerts = self.coordinator.data.get("health_alerts") or []
        return {"alerts": [f"{a.get('title')}: {a.get('body')}" for a in alerts]}


class DetectBinary(DetectEntity, BinarySensorEntity):
    def __init__(self, coordinator, node_id, key) -> None:
        super().__init__(coordinator, node_id, key)
        self._attr_device_class, self._attr_entity_category, self._read = DETECT[key]
        self.needs_detect_online = key != "connectivity"
        if key == "battery_degraded":
            self._attr_translation_key = key
        if key == "opening":
            placement = self.detect.get("placement")
            self._attr_device_class = {"DOOR": Cls.DOOR, "WINDOW": Cls.WINDOW}.get(
                placement, Cls.OPENING
            )

    @property
    def is_on(self):
        return self._read(self.detect)
