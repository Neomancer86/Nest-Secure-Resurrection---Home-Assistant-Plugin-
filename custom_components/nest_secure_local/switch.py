"""On/off settings for the Guard and each Detect."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory

from .entity import DetectEntity, GuardEntity, add_detects

GUARD = [
    "arming_requires_auth", "motion_detection_enabled", "pet_rejection_enabled",
    "bypass_feature_enabled", "home_motion_enabled", "away_motion_enabled",
    "home_glass_break_enabled", "away_glass_break_enabled", "microphone_enabled",
]
DETECT = ["quiet_open_enabled", "motion_enabled", "home_enabled", "away_enabled"]


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities([GuardSwitch(coordinator, key) for key in GUARD])
    add_detects(
        entry,
        async_add_entities,
        lambda node_id: [DetectSwitch(coordinator, node_id, key) for key in DETECT],
    )


class GuardSwitch(GuardEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, key) -> None:
        super().__init__(coordinator, key)
        self.key = self._attr_translation_key = key

    @property
    def is_on(self):
        return (self.coordinator.data.get("guard_options") or {}).get(self.key)

    async def _set(self, value: bool) -> None:
        await self.coordinator.change(self.coordinator.client.set_guard_option(self.key, value))

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)


class DetectSwitch(DetectEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator, node_id, key) -> None:
        super().__init__(coordinator, node_id, key)
        self.key = self._attr_translation_key = key

    @property
    def is_on(self):
        return self.detect.get(self.key)

    async def _set(self, value: bool) -> None:
        client = self.coordinator.client
        await self.coordinator.change(client.set_detect_setting(self.node_id, self.key, value))

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)
