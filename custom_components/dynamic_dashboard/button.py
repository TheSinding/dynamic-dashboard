"""Dismiss the car plug reminder for the current home visit."""

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const
from .coordinator import DashboardEntry
from .entity import DashboardControlEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the dismissal action only when the car is configured."""
    if entry.runtime_data.entity_enabled(const.KEY_DISMISS_CAR_PLUG_REMINDER):
        async_add_entities([DismissCarPlugReminder(entry)])


class DismissCarPlugReminder(DashboardControlEntity, ButtonEntity):
    """Dismiss the reminder until the next arrival."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_DISMISS_CAR_PLUG_REMINDER, "mdi:bell-off-outline")

    async def async_press(self) -> None:
        """Recompute after HA writes the restorable last-pressed timestamp."""
        self.coordinator.async_recompute()
