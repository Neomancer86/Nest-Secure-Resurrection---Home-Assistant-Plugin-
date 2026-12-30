"""Delays, chime, pathlight and placement."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory

from .entity import DetectEntity, GuardEntity, add_detects

PREALARM = ["0", "15", "30", "45", "60", "120", "180", "300"]
GUARD = {
    "exit_allowance_sec": ["0", "10", "15", "30", "45", "60", "120", "180", "300"],
    "prealarm_home_sec": PREALARM,
    "prealarm_away_sec": PREALARM,
}
DETECT = {
    "chime_mode": ["OFF", "SINGLE", "DOUBLE"],
    "pathlight_mode": ["OFF", "LOW", "MEDIUM", "HIGH"],
    "placement": ["DOOR", "WINDOW", "WALL", "OBJECT"],
}


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities([GuardSelect(coordinator, key) for key in GUARD])
    add_detects(
        entry,
        async_add_entities,
        lambda node_id: [DetectSelect(coordinator, node_id, key) for key in DETECT],
    )


class GuardSelect(GuardEntity, SelectEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, key) -> None:
        super().__init__(coordinator, key)
        self.key = self._attr_translation_key = key
        self._attr_options = GUARD[key]

    @property
    def current_option(self):
        value = (self.coordinator.data.get("guard_options") or {}).get(self.key)
        return None if value is None else str(value)

    async def async_select_option(self, option: str) -> None:
        client = self.coordinator.client
        await self.coordinator.change(client.set_guard_option(self.key, int(option)))


class DetectSelect(DetectEntity, SelectEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, node_id, key) -> None:
        super().__init__(coordinator, node_id, key)
        self.key = self._attr_translation_key = key
        self._attr_options = [o.lower() for o in DETECT[key]]

    @property
    def current_option(self):
        value = self.detect.get(self.key)
        return value.lower() if value else None

    async def async_select_option(self, option: str) -> None:
        client = self.coordinator.client
        await self.coordinator.change(
            client.set_detect_setting(self.node_id, self.key, option.upper())
        )
