"""Play the bundled chime on dashboard transitions."""

import logging

from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.network import get_url

from . import const
from .coordinator import DashboardEntry, DashboardOutput
from .engine import BEDTIME

_LOGGER = logging.getLogger(__name__)


@callback
def async_watch_chime(hass: HomeAssistant, entry: DashboardEntry) -> None:
    """Subscribe after control restoration, without replaying the initial state."""
    coordinator = entry.runtime_data

    async def play(player: str) -> None:
        try:
            url = f"{get_url(hass)}{const.CHIME_URL}"
            await hass.services.async_call(
                "media_player",
                "volume_set",
                {
                    ATTR_ENTITY_ID: player,
                    "volume_level": entry.options.get(
                        const.CONF_CHIME_VOLUME, const.DEFAULTS[const.CONF_CHIME_VOLUME]
                    ),
                },
                blocking=True,
            )
            await hass.services.async_call(
                "media_player",
                "play_media",
                {ATTR_ENTITY_ID: player, "media_content_id": url, "media_content_type": "music"},
                blocking=True,
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Could not play dashboard chime on %s: %s", player, err)

    @callback
    def on_transition(old: DashboardOutput, new: DashboardOutput) -> None:
        enters_bedtime = new.house.state == BEDTIME and old.house.state != BEDTIME
        starts_reminder = new.car_plug_reminder and not old.car_plug_reminder
        if not (enters_bedtime or starts_reminder) or not coordinator.chime_enabled:
            return
        for key in (const.CONF_CHIME_PLAYER, const.CONF_CHIME_FALLBACK):
            if (
                (player := entry.options.get(key))
                and (state := hass.states.get(player)) is not None
                and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)
            ):
                entry.async_create_background_task(hass, play(player), "play dashboard chime")
                return

    entry.async_on_unload(coordinator.async_add_transition_listener(on_transition))
