"""Start and stop the Guard motion test."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory

from .entity import GuardEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [MotionTest(coordinator, "motion_test_start"), MotionTest(coordinator, "motion_test_stop")]
    )


class MotionTest(GuardEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, key) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._enabled = key.endswith("start")

    async def async_press(self) -> None:
        await self.coordinator.change(self.coordinator.client.motion_test(self._enabled))
