"""Dashboard actions registered independently of the config entry lifecycle."""

import probatio as p
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, STATE_ON
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized

from . import const
from .coordinator import DashboardEntry
from .engine import MEDIA_OFF_STATES


@callback
def async_register_services(hass: HomeAssistant) -> None:
    """Register dashboard actions once, resolving the entry on each invocation."""

    def loaded_entry() -> DashboardEntry:
        entries = hass.config_entries.async_loaded_entries(const.DOMAIN)
        if len(entries) != 1:
            raise HomeAssistantError("Exactly one Dynamic Dashboard entry must be loaded")
        return entries[0]

    async def call_targets(call: ServiceCall, domain: str, action: str, targets: list[str]) -> None:
        if targets:
            await hass.services.async_call(
                domain, action, {ATTR_ENTITY_ID: targets}, blocking=True, context=call.context
            )

    async def turn_off_lights(call: ServiceCall, entry: DashboardEntry) -> None:
        await call_targets(
            call,
            "light",
            SERVICE_TURN_OFF,
            [
                eid
                for eid in entry.options.get(const.CONF_LIGHTS, [])
                if hass.states.is_state(eid, STATE_ON)
            ],
        )

    async def lights_off(call: ServiceCall) -> None:
        await turn_off_lights(call, loaded_entry())

    async def good_night(call: ServiceCall) -> None:
        entry = loaded_entry()
        await turn_off_lights(call, entry)
        await call_targets(
            call,
            "media_player",
            SERVICE_TURN_OFF,
            [
                eid
                for eid in entry.options.get(const.CONF_MEDIA, [])
                if (state := hass.states.get(eid)) is not None
                and state.state not in MEDIA_OFF_STATES
            ],
        )
        if (lock := entry.options.get(const.CONF_CAR_LOCK)) and hass.states.is_state(
            lock, "unlocked"
        ):
            await call_targets(call, "lock", "lock", [lock])

    async def snooze(call: ServiceCall) -> None:
        switch = loaded_entry().runtime_data.snooze_switch
        if switch is None:
            raise HomeAssistantError("The bedtime snooze switch is not available")
        if call.context.user_id is not None:
            user = await hass.auth.async_get_user(call.context.user_id)
            if user is None or not user.permissions.check_entity(switch.entity_id, POLICY_CONTROL):
                raise Unauthorized(context=call.context, entity_id=switch.entity_id)
        switch.async_set_context(call.context)
        await switch.async_turn_on(minutes=call.data.get(const.ATTR_MINUTES))

    empty_schema = p.Schema({})
    hass.services.async_register(
        const.DOMAIN, const.SERVICE_LIGHTS_OFF, lights_off, schema=empty_schema
    )
    hass.services.async_register(
        const.DOMAIN, const.SERVICE_GOOD_NIGHT, good_night, schema=empty_schema
    )
    hass.services.async_register(
        const.DOMAIN,
        const.SERVICE_SNOOZE,
        snooze,
        schema=p.Schema({p.Optional(const.ATTR_MINUTES): p.All(int, p.Range(min=1, max=180))}),
    )
