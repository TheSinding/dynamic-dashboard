"""Context and bedtime check counts."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import const, engine
from .coordinator import DashboardEntry
from .entity import DashboardOutputEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: DashboardEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Set up context and count sensors."""
    entities: list[SensorEntity] = [
        HouseContextSensor(entry),
        CheckCountSensor(entry, const.KEY_LIGHTS_ON, "mdi:lightbulb-group"),
        CheckCountSensor(entry, const.KEY_DOORS_OPEN, "mdi:door-open"),
        CheckCountSensor(entry, const.KEY_MEDIA_ON, "mdi:television"),
        CarContextSensor(entry),
    ]
    async_add_entities(e for e in entities if entry.runtime_data.entity_enabled(e.translation_key))


class HouseContextSensor(DashboardOutputEntity, SensorEntity):
    """Current house context and its explanation."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(engine.HOUSE_STATES)

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_HOUSE_CONTEXT, "mdi:home-clock")

    @property
    def native_value(self) -> str:
        return self.coordinator.data.house.state

    @property
    def extra_state_attributes(self) -> dict:
        house = self.coordinator.data.house
        return {"since": house.since.isoformat(), "reason": house.reason, "latched": house.latched}


class CarContextSensor(DashboardOutputEntity, SensorEntity):
    """Current car context, condition and arrival estimate."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(engine.CAR_STATES)

    def __init__(self, entry: DashboardEntry) -> None:
        super().__init__(entry, const.KEY_CAR_CONTEXT, "mdi:car")

    @property
    def _car(self) -> engine.CarContext:
        car = self.coordinator.data.car
        assert car is not None  # The entity is only added with a configured tracker.
        return car

    @property
    def native_value(self) -> str:
        return self._car.state

    @property
    def extra_state_attributes(self) -> dict:
        car = self._car
        return {
            "eta": car.eta.isoformat() if car.eta is not None else None,
            "minutes_left": car.minutes_left,
            "distance_km": car.distance_km,
            "traffic_delay_min": car.traffic_delay_min,
            "battery": car.battery,
            "range_km": car.range_km,
            "plugged": car.plugged,
            "secured": car.secured,
            "problems": list(car.problems),
            "last_seen": car.last_seen.isoformat(),
        }


class CheckCountSensor(DashboardOutputEntity, SensorEntity):
    """A check count with the matching entity IDs."""

    @property
    def _entities(self) -> tuple[str, ...]:
        return getattr(self.coordinator.data.checks, self.translation_key)

    @property
    def native_value(self) -> int:
        return len(self._entities)

    @property
    def extra_state_attributes(self) -> dict:
        return {"entities": list(self._entities)}
