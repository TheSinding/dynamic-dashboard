"""Restorable bedtime snooze and dashboard chime switches."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const
from .coordinator import DashboardEntry
from .entity import DashboardControlEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the two dashboard switches."""
    async_add_entities(
        [
            DashboardSwitch(entry, const.KEY_BEDTIME_SNOOZE, "mdi:sleep", default=False),
            DashboardSwitch(entry, const.KEY_DASHBOARD_CHIME, "mdi:bell-ring", default=True),
        ]
    )


class DashboardSwitch(DashboardControlEntity, SwitchEntity):
    """A switch whose last valid on/off state survives restart."""

    def __init__(self, entry: DashboardEntry, key: str, icon: str, *, default: bool) -> None:
        super().__init__(entry, key, icon)
        self._attr_is_on = default

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.state in (STATE_ON, STATE_OFF):
            self._attr_is_on = last.state == STATE_ON

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()
