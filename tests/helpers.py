"""Shared setup for Home Assistant integration tests."""

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dynamic_dashboard.const import DOMAIN


async def setup_dashboard(hass: HomeAssistant, options: dict) -> MockConfigEntry:
    """Load a dashboard entry and wait for its platforms to settle."""
    entry = MockConfigEntry(domain=DOMAIN, options=options)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
