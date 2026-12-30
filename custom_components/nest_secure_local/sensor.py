"""Battery readings, temperature and last motion."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass as Cls
from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricPotential,
    UnitOfTemperature,
)
from homeassistant.util import dt as dt_util

from .entity import DetectEntity, GuardEntity, add_detects


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            GuardBattery(coordinator, "battery"),
            GuardVoltage(coordinator, "battery_voltage"),
            AlarmTrigger(coordinator, "alarm_trigger"),
            NestTags(coordinator, "nest_tags"),
        ]
    )
    add_detects(
        entry,
        async_add_entities,
        lambda node_id: [
            DetectVoltage(coordinator, node_id, "battery_voltage"),
            DetectTemperature(coordinator, node_id, "battery_temperature"),
            DetectLastMotion(coordinator, node_id, "last_motion"),
            DetectLastSeen(coordinator, node_id, "last_seen"),
            DetectBatteryHealth(coordinator, node_id, "battery_health"),
        ],
    )


class GuardBattery(GuardEntity, SensorEntity):
    _attr_device_class = Cls.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return (self.coordinator.data.get("power") or {}).get("battery_pct")


class DetectVoltage(DetectEntity, SensorEntity):
    _attr_device_class = Cls.VOLTAGE
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "battery_voltage"

    @property
    def native_value(self):
        return self.detect.get("battery_voltage_v")


class DetectTemperature(DetectEntity, SensorEntity):
    _attr_device_class = Cls.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "battery_temperature"

    @property
    def native_value(self):
        return self.detect.get("battery_temperature_c")


class DetectLastMotion(DetectEntity, SensorEntity):
    _attr_device_class = Cls.TIMESTAMP
    _attr_translation_key = "last_motion"

    @property
    def native_value(self):
        value = self.detect.get("last_motion_utc")
        return dt_util.parse_datetime(value) if value else None


class GuardVoltage(GuardEntity, SensorEntity):
    _attr_device_class = Cls.VOLTAGE
    _attr_native_unit_of_measurement = UnitOfElectricPotential.MILLIVOLT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "battery_voltage"

    @property
    def native_value(self):
        return (self.coordinator.data.get("power") or {}).get("battery_mv")


class AlarmTrigger(GuardEntity, SensorEntity):
    _attr_translation_key = "alarm_trigger"

    @property
    def native_value(self):
        return self.coordinator.data.get("trigger_summary") or "None"


class NestTags(GuardEntity, SensorEntity):
    _attr_translation_key = "nest_tags"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        tags = self.coordinator.data.get("tags")
        return None if tags is None else len(tags)

    @property
    def extra_state_attributes(self):
        keys = ("label", "person_name", "enabled", "active")
        return {"tags": [{k: t.get(k) for k in keys} for t in self.coordinator.data.get("tags") or []]}


class DetectLastSeen(DetectEntity, SensorEntity):
    _attr_device_class = Cls.TIMESTAMP
    _attr_translation_key = "last_seen"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    needs_detect_online = False

    @property
    def native_value(self):
        value = self.detect.get("last_seen_utc")
        return dt_util.parse_datetime(value) if value else None


class DetectBatteryHealth(DetectEntity, SensorEntity):
    _attr_translation_key = "battery_health"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.detect.get("battery_health")
