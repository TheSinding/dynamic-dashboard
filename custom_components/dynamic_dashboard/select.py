"""Restorable house context override."""

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const, engine
from .coordinator import DashboardEntry
from .entity import DashboardControlEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the house context override."""
    async_add_entities([HouseContextOverride(entry)])


class HouseContextOverride(DashboardControlEntity, SelectEntity):
    """Select automatic context or force one of the house states."""

    _attr_options = [engine.AUTO, *engine.HOUSE_STATES]
    _attr_current_option = engine.AUTO

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_HOUSE_CONTEXT_OVERRIDE, "mdi:home-switch")

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state in self.options:
            self._attr_current_option = last.state

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option
        self.async_write_ha_state()
