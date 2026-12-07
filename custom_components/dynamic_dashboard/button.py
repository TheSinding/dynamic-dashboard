"""Dismiss the car plug reminder for the current home visit."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const
from .coordinator import DashboardEntry
from .entity import DashboardEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the dismissal action only when the car is configured."""
    if entry.runtime_data.has_car:
        async_add_entities([DismissCarPlugReminder(entry)])


class DismissCarPlugReminder(DashboardEntity, ButtonEntity):
    """Dismiss the reminder until the next arrival."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_DISMISS_CAR_PLUG_REMINDER, "mdi:bell-off-outline")
        self._coordinator = entry.runtime_data

    async def async_press(self) -> None:
        self._coordinator.async_dismiss_car_plug_reminder()
