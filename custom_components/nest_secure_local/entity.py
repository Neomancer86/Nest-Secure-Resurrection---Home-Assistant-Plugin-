"""Shared base for Guard and Detect entities."""

from __future__ import annotations

from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import NestSecureCoordinator


def guard_id(coordinator: NestSecureCoordinator) -> str:
    return coordinator.config_entry.unique_id


class GuardEntity(CoordinatorEntity[NestSecureCoordinator]):
    _attr_has_entity_name = True
    needs_guard_online = True

    def __init__(self, coordinator: NestSecureCoordinator, key: str) -> None:
        super().__init__(coordinator)
        gid = guard_id(coordinator)
        self._attr_unique_id = f"{gid}_{key}"
        device = coordinator.data.get("device") or {}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, gid)},
            manufacturer="Nest",
            model="Nest Guard",
            name=device.get("guard_label") or "Nest Guard",
            serial_number=device.get("serial_number"),
            sw_version=device.get("sw_version"),
        )

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        return not self.needs_guard_online or bool(self.coordinator.data.get("online"))


class DetectEntity(CoordinatorEntity[NestSecureCoordinator]):
    _attr_has_entity_name = True
    needs_detect_online = True

    def __init__(self, coordinator: NestSecureCoordinator, node_id: str, key: str) -> None:
        super().__init__(coordinator)
        self.node_id = node_id
        self._attr_unique_id = f"{node_id}_{key}"
        detect = self.detect
        name = " ".join(
            part for part in (detect.get("where_label"), detect.get("fixture_label")) if part
        )
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, node_id)},
            manufacturer="Nest",
            model="Nest Detect",
            name=name or f"Nest Detect {node_id[-4:]}",
            serial_number=detect.get("serial_number"),
            sw_version=detect.get("sw_version"),
            via_device=(DOMAIN, guard_id(coordinator)),
        )

    @property
    def detect(self) -> dict[str, Any]:
        for detect in self.coordinator.data.get("detects") or []:
            if detect.get("node_id") == self.node_id:
                return detect
        return {}

    @property
    def available(self) -> bool:
        if not super().available or not self.detect:
            return False
        return not self.needs_detect_online or bool(self.detect.get("online"))


def add_detects(entry, async_add_entities, factory) -> None:
    """Add entities for each Detect, including ones paired after startup."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add() -> None:
        new = {d["node_id"] for d in coordinator.data.get("detects") or []} - known
        if new:
            known.update(new)
            async_add_entities([e for node_id in sorted(new) for e in factory(node_id)])

    _add()
    entry.async_on_unload(coordinator.async_add_listener(_add))
