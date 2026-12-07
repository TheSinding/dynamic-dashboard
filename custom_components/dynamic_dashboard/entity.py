"""Identity and device shared by all Dynamic Dashboard entities."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEFAULT_NAME, DOMAIN
from .coordinator import DashboardCoordinator, DashboardEntry


class DashboardEntity(Entity):
    """An entity on the Dynamic Dashboard service device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: DashboardEntry, key: str, icon: str) -> None:
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=DEFAULT_NAME,
            entry_type=DeviceEntryType.SERVICE,
        )


class DashboardOutputEntity(CoordinatorEntity[DashboardCoordinator], DashboardEntity):
    """An entity that republishes its coordinator's output."""

    def __init__(self, entry: DashboardEntry, key: str, icon: str) -> None:
        CoordinatorEntity.__init__(self, entry.runtime_data)
        DashboardEntity.__init__(self, entry, key, icon)


class DashboardControlEntity(DashboardEntity, RestoreEntity):
    """A restorable input to the coordinator."""

    def __init__(self, entry: DashboardEntry, key: str, icon: str) -> None:
        super().__init__(entry, key, icon)
        self.coordinator = entry.runtime_data

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            self.coordinator.async_watch_control(self._attr_translation_key, self.entity_id)
        )
