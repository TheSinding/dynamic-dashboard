"""Presence and bedtime check flags."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const
from .coordinator import DashboardEntry
from .entity import DashboardOutputEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up presence and check flags."""
    async_add_entities([PresenceSensor(entry), AllClearSensor(entry)])


class PresenceSensor(DashboardOutputEntity, BinarySensorEntity):
    """Combined downstairs presence, with missing or unavailable inputs listed."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_DOWNSTAIRS_PRESENCE, "mdi:motion-sensor")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.presence.on

    @property
    def extra_state_attributes(self) -> dict:
        return {"unavailable_sensors": list(self.coordinator.data.presence.unavailable)}


class AllClearSensor(DashboardOutputEntity, BinarySensorEntity):
    """Whether every bedtime check passes."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_ALL_CLEAR, "mdi:check-circle-outline")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.checks.all_clear
