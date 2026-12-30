"""Activity history (who armed, alarms, doors) and Detect button presses."""

from __future__ import annotations

from homeassistant.components.event import EventDeviceClass, EventEntity
from homeassistant.core import callback

from .entity import DetectEntity, GuardEntity, add_detects

KINDS = [
    "alarm", "armed_away", "armed_home", "battery_degraded", "battery_low", "device_moved",
    "disarmed", "door_closed", "door_open", "glass_break", "issue", "motion", "offline",
    "online", "panic", "power_out", "power_restored", "prealarm", "quiet_open", "tamper",
    "tamper_cleared", "window_closed", "window_open", "other",
]


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities([Activity(coordinator, "activity")])
    add_detects(entry, async_add_entities, lambda node_id: [DetectButton(coordinator, node_id, "button")])


class Activity(GuardEntity, EventEntity):
    _attr_event_types = KINDS
    _attr_translation_key = "activity"
    needs_guard_online = False

    def __init__(self, coordinator, key) -> None:
        super().__init__(coordinator, key)
        history = coordinator.data.get("history")
        # Anything already in the history is old: never replay it into automations.
        self._last_id = None if history is None else max((e["id"] for e in history), default=0)

    @callback
    def _handle_coordinator_update(self) -> None:
        history = self.coordinator.data.get("history")
        if history:
            newest = max(e["id"] for e in history)
            if self._last_id is not None:
                for event in sorted(history, key=lambda e: e["id"]):
                    if event["id"] <= self._last_id:
                        continue
                    kind = str(event.get("kind", "")).lower()
                    self._trigger_event(
                        kind if kind in KINDS else "other",
                        {
                            "title": event.get("title"),
                            "detail": event.get("subtitle"),
                            "actor": event.get("actor"),
                            "device": event.get("device_name"),
                            "time": event.get("ts_utc"),
                        },
                    )
                    self.async_write_ha_state()
            self._last_id = newest
        super()._handle_coordinator_update()


class DetectButton(DetectEntity, EventEntity):
    _attr_device_class = EventDeviceClass.BUTTON
    _attr_event_types = ["press"]

    def __init__(self, coordinator, node_id, key) -> None:
        super().__init__(coordinator, node_id, key)
        self._count = self.detect.get("button_presses") or 0

    @callback
    def _handle_coordinator_update(self) -> None:
        count = self.detect.get("button_presses")
        if count is not None:
            if count > self._count:
                self._trigger_event("press")
            self._count = count
        super()._handle_coordinator_update()
