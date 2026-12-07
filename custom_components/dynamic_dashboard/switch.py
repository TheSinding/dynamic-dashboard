"""Restorable bedtime snooze and dashboard chime switches."""

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import cast

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util

from . import const
from .coordinator import DashboardEntry
from .entity import DashboardControlEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up the two dashboard switches."""
    async_add_entities(
        [
            BedtimeSnoozeSwitch(entry),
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
        self._restore_state(await self.async_get_last_state())

    def _restore_state(self, last: State | None) -> None:
        if last and last.state in (STATE_ON, STATE_OFF):
            self._attr_is_on = last.state == STATE_ON

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()


class BedtimeSnoozeSwitch(DashboardSwitch):
    """Keep a single expiry deadline for both service and switch calls."""

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_BEDTIME_SNOOZE, "mdi:sleep", default=False)
        self._minutes = cast(
            int,
            entry.options.get(const.CONF_SNOOZE_MINUTES, const.DEFAULTS[const.CONF_SNOOZE_MINUTES]),
        )
        self._expires_at: datetime | None = None
        self._cancel_expiry: Callable[[], None] | None = None

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        """Persist the absolute deadline with the restored state."""
        return {const.ATTR_EXPIRES_AT: self._expires_at.isoformat()} if self._expires_at else None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.coordinator.snooze_switch = self
        self.async_on_remove(self._async_detach)

    def _restore_state(self, last: State | None) -> None:
        super()._restore_state(last)
        if self.is_on and last:
            now = dt_util.utcnow()
            saved = last.attributes.get(const.ATTR_EXPIRES_AT)
            # Older restored states have no deadline; give them one default interval.
            expires = (
                dt_util.parse_datetime(saved) if saved else now + timedelta(minutes=self._minutes)
            )
            if expires is not None and expires.tzinfo is not None and expires > now:
                self._async_schedule_expiry(expires)
            else:
                self._attr_is_on = False

    async def async_turn_on(self, **kwargs) -> None:
        await self.async_snooze_for()

    async def async_snooze_for(self, minutes: int | None = None) -> None:
        """Start or extend the snooze for the supplied or configured duration."""
        duration = self._minutes if minutes is None else minutes
        self._async_schedule_expiry(dt_util.utcnow() + timedelta(minutes=duration))
        await super().async_turn_on()

    async def async_turn_off(self, **kwargs) -> None:
        self._async_clear_expiry()
        await super().async_turn_off(**kwargs)

    @callback
    def _async_schedule_expiry(self, expires: datetime) -> None:
        self._async_clear_expiry()
        self._expires_at = expires
        self._cancel_expiry = async_track_point_in_utc_time(self.hass, self._async_expire, expires)

    @callback
    def _async_expire(self, now: datetime) -> None:
        self._cancel_expiry = None
        self._expires_at = None
        self._attr_is_on = False
        self.async_write_ha_state()

    @callback
    def _async_clear_expiry(self) -> None:
        if self._cancel_expiry is not None:
            self._cancel_expiry()
            self._cancel_expiry = None
        self._expires_at = None

    @callback
    def _async_detach(self) -> None:
        self._async_clear_expiry()
        self.coordinator.snooze_switch = None
