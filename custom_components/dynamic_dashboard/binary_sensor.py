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
    entities: list[BinarySensorEntity] = [
        PresenceSensor(entry),
        CheckFlagSensor(entry, const.KEY_ALL_CLEAR, "mdi:check-circle-outline"),
    ]
    if entry.runtime_data.has_car:
        entities.extend(
            [
                CheckFlagSensor(entry, const.KEY_CAR_NEEDS_PLUG, "mdi:ev-plug-type2"),
                CarUnsecuredSensor(entry),
                CarPlugReminder(entry),
            ]
        )
    async_add_entities(entities)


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


class CheckFlagSensor(DashboardOutputEntity, BinarySensorEntity):
    """A boolean bedtime check result."""

    @property
    def is_on(self) -> bool:
        return getattr(self.coordinator.data.checks, self.translation_key)


class CarUnsecuredSensor(CheckFlagSensor):
    """Whether the car is home and unsecured, with the security problems listed."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_CAR_UNSECURED, "mdi:car-door-lock")

    @property
    def extra_state_attributes(self) -> dict:
        car = self.coordinator.data.car
        return {"problems": list(car.problems) if car is not None else []}


class CarPlugReminder(DashboardOutputEntity, BinarySensorEntity):
    """Whether to show the car plug reminder."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_CAR_PLUG_REMINDER, "mdi:ev-station")

    @property
    def is_on(self) -> bool:
        return self.coordinator.data.car_plug_reminder
