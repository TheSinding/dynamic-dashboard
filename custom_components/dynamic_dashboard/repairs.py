"""Report configured sources that are absent from Home Assistant's state machine."""

from datetime import timedelta

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.helpers.start import async_at_started

from .const import DOMAIN
from .coordinator import DashboardEntry

_STARTUP_GRACE = timedelta(minutes=1)


@callback
def async_watch_missing_entities(hass: HomeAssistant, entry: DashboardEntry) -> None:
    """Check after startup settles, then follow state creation and removal."""
    issue_ids = {
        entity_id: f"missing_{entry.entry_id}_{entity_id}"
        for entity_id in entry.runtime_data.source_entity_ids
    }
    if not issue_ids:
        return

    @callback
    def check(entity_id: str) -> None:
        issue_id = issue_ids[entity_id]
        if hass.states.get(entity_id) is None:
            ir.async_create_issue(
                hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="missing_entity",
                translation_placeholders={"entity_id": entity_id},
            )
        else:
            ir.async_delete_issue(hass, DOMAIN, issue_id)

    @callback
    def state_changed(event: Event[EventStateChangedData]) -> None:
        if event.data["old_state"] is None or event.data["new_state"] is None:
            check(event.data["entity_id"])

    @callback
    def begin_checks(_now) -> None:
        for entity_id in issue_ids:
            check(entity_id)
        entry.async_on_unload(async_track_state_change_event(hass, issue_ids, state_changed))

    @callback
    def started(_hass: HomeAssistant) -> None:
        entry.async_on_unload(async_call_later(hass, _STARTUP_GRACE, begin_checks))

    @callback
    def clear_issues() -> None:
        for issue_id in issue_ids.values():
            ir.async_delete_issue(hass, DOMAIN, issue_id)

    entry.async_on_unload(clear_issues)
    entry.async_on_unload(async_at_started(hass, started))
