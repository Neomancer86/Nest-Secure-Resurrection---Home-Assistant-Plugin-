"""The alarm itself."""

from __future__ import annotations

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
    AlarmControlPanelState,
    CodeFormat,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api import ApiError
from .entity import GuardEntity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_add_entities([GuardAlarm(entry.runtime_data, "alarm")])


class GuardAlarm(GuardEntity, AlarmControlPanelEntity):
    _attr_name = None
    _attr_code_format = CodeFormat.NUMBER
    _attr_code_arm_required = False
    _attr_supported_features = (
        AlarmControlPanelEntityFeature.ARM_HOME
        | AlarmControlPanelEntityFeature.ARM_AWAY
        | AlarmControlPanelEntityFeature.TRIGGER
    )

    @property
    def alarm_state(self) -> AlarmControlPanelState:
        data = self.coordinator.data
        if data.get("combined_alarm_state") == "ALARMING":
            return AlarmControlPanelState.TRIGGERED
        if data.get("combined_alarm_state") == "PREALARMING":
            return AlarmControlPanelState.PENDING
        if data.get("arm_state") == "ARMING":
            return AlarmControlPanelState.ARMING
        return {
            "HOME_AND_GUARDING": AlarmControlPanelState.ARMED_HOME,
            "AWAY_AND_GUARDING": AlarmControlPanelState.ARMED_AWAY,
        }.get(data.get("arm_mode"), AlarmControlPanelState.DISARMED)

    @property
    def changed_by(self) -> str | None:
        for event in self.coordinator.data.get("history") or []:
            if event.get("kind") in ("DISARMED", "ARMED_HOME", "ARMED_AWAY"):
                return event.get("actor")
        return None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data
        return {
            "trigger": data.get("trigger_summary"),
            "disturbances": [d.get("label") for d in data.get("active_disturbances") or []],
            "faults": [f.get("label") for f in data.get("blocking_issues") or []],
            "installation_mode": data.get("installation_mode"),
        }

    async def _run(self, *calls) -> None:
        try:
            for call in calls:
                await call
        except ApiError as err:
            raise HomeAssistantError(str(err)) from err
        finally:
            for call in calls:
                call.close()
        await self.coordinator.async_request_refresh()

    async def async_alarm_arm_home(self, code: str | None = None) -> None:
        await self._run(self.coordinator.client.arm("HOME_AND_GUARDING", code))

    async def async_alarm_arm_away(self, code: str | None = None) -> None:
        await self._run(self.coordinator.client.arm("AWAY_AND_GUARDING", code))

    async def async_alarm_disarm(self, code: str | None = None) -> None:
        if not code:
            raise ServiceValidationError("Enter your Nest passcode to disarm")
        calls = []
        if self.coordinator.data.get("panic_state", "NOT_ALARMING") != "NOT_ALARMING":
            calls.append(self.coordinator.client.panic("END", code))
        calls.append(self.coordinator.client.disarm(code))
        await self._run(*calls)

    async def async_alarm_trigger(self, code: str | None = None) -> None:
        await self._run(self.coordinator.client.panic("TRIGGER"))
