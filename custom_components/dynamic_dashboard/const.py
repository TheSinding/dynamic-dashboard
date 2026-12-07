"""Constants for Dynamic Dashboard.

This module is the shared contract between config flow, coordinator, entities
and the frontend. Change keys here only, never inline.
"""

from typing import Final

DOMAIN: Final = "dynamic_dashboard"
DEFAULT_NAME: Final = "Dynamic Dashboard"
SUN_ENTITY_ID: Final = "sun.sun"

# --- Config keys (stored in ConfigEntry.options) ------------------------------
# People & presence
CONF_PERSONS: Final = "persons"  # list[str] person.*
CONF_PRESENCE_SENSORS: Final = "presence_sensors"  # list[str] binary_sensor.*
CONF_ENTRY_DOOR: Final = "entry_door"  # str | None binary_sensor.*

# Car (all optional; car disabled if CONF_CAR_TRACKER missing)
CONF_CAR_TRACKER: Final = "car_tracker"  # device_tracker.*
CONF_CAR_SPEED: Final = "car_speed"  # sensor.*
CONF_CAR_ONLINE: Final = "car_online"  # binary_sensor.*
CONF_CAR_BATTERY: Final = "car_battery"  # sensor.*
CONF_CAR_RANGE: Final = "car_range"  # sensor.*
CONF_CAR_CABLE: Final = "car_cable"  # binary_sensor.*
CONF_CAR_CHARGING: Final = "car_charging"  # sensor.*
CONF_CAR_LOCK: Final = "car_lock"  # lock.*
CONF_CAR_COVERS: Final = "car_covers"  # list[str] cover.*
CONF_CAR_NAV_ETA: Final = "car_nav_eta"  # sensor.* (timestamp)
CONF_CAR_NAV_DISTANCE: Final = "car_nav_distance"  # sensor.*
CONF_CAR_TRAFFIC_DELAY: Final = "car_traffic_delay"  # sensor.*
CONF_CAR_ROUTE: Final = "car_route"  # device_tracker.* (destination coords)
CAR_KEYS: Final = (
    CONF_CAR_TRACKER,
    CONF_CAR_SPEED,
    CONF_CAR_ONLINE,
    CONF_CAR_BATTERY,
    CONF_CAR_RANGE,
    CONF_CAR_CABLE,
    CONF_CAR_CHARGING,
    CONF_CAR_LOCK,
    CONF_CAR_COVERS,
    CONF_CAR_NAV_ETA,
    CONF_CAR_NAV_DISTANCE,
    CONF_CAR_TRAFFIC_DELAY,
    CONF_CAR_ROUTE,
)

# Bedtime checks
CONF_LIGHTS: Final = "lights"  # list[str] light.*
CONF_DOORS: Final = "doors"  # list[str] binary_sensor.*
CONF_MEDIA: Final = "media"  # list[str] media_player.*

# Dashboard content (optional)
CONF_WEATHER: Final = "weather"  # weather.*
CONF_CALENDAR: Final = "calendar"  # calendar.*
CONF_PV_SENSORS: Final = "pv_sensors"  # list[str] sensor.*
CONF_PREHEAT: Final = "preheat"  # any entity

# Behaviour (times stored as "HH:MM:SS" strings)
CONF_BEDTIME_START: Final = "bedtime_start"
CONF_BEDTIME_END: Final = "bedtime_end"
CONF_LATCH_END: Final = "latch_end"
CONF_MORNING_START: Final = "morning_start"
CONF_MORNING_END: Final = "morning_end"
CONF_QUIET_MINUTES: Final = "quiet_minutes"
CONF_ARRIVING_MINUTES: Final = "arriving_minutes"
CONF_LEAVING_MINUTES: Final = "leaving_minutes"
CONF_SNOOZE_MINUTES: Final = "snooze_minutes"
CONF_PLUG_THRESHOLD: Final = "plug_threshold"
CONF_PLUG_REMINDER_DELAY: Final = "plug_reminder_delay"
CONF_CHIME_PLAYER: Final = "chime_player"  # media_player.*
CONF_CHIME_FALLBACK: Final = "chime_fallback"  # media_player.*
CONF_CHIME_VOLUME: Final = "chime_volume"  # float 0..1
CONF_FAST_POLLING: Final = "fast_polling"  # bool

DEFAULTS: Final[dict[str, object]] = {
    CONF_BEDTIME_START: "21:00:00",
    CONF_BEDTIME_END: "02:00:00",
    CONF_LATCH_END: "05:30:00",
    CONF_MORNING_START: "05:30:00",
    CONF_MORNING_END: "09:00:00",
    CONF_QUIET_MINUTES: 10,
    CONF_ARRIVING_MINUTES: 10,
    CONF_LEAVING_MINUTES: 2,
    CONF_SNOOZE_MINUTES: 30,
    CONF_PLUG_THRESHOLD: 50,
    CONF_PLUG_REMINDER_DELAY: 10,
    CONF_CHIME_VOLUME: 0.3,
    CONF_FAST_POLLING: False,
}

# --- Entity keys ---------------------------------------------------------------
# Each entity uses translation_key == key and unique_id f"{entry_id}_{key}".
# The frontend discovers entities via hass.entities[...].platform == DOMAIN
# and .translation_key == key. Do not rename.
KEY_HOUSE_CONTEXT: Final = "house_context"  # sensor (enum)
KEY_CAR_CONTEXT: Final = "car_context"  # sensor (enum), only if car configured
KEY_LIGHTS_ON: Final = "lights_on"  # sensor (count), attr entities
KEY_DOORS_OPEN: Final = "doors_open"  # sensor (count), attr entities
KEY_MEDIA_ON: Final = "media_on"  # sensor (count), attr entities
KEY_DOWNSTAIRS_PRESENCE: Final = "downstairs_presence"  # binary_sensor, attr unavailable_sensors
KEY_CAR_NEEDS_PLUG: Final = "car_needs_plug"  # binary_sensor
KEY_CAR_UNSECURED: Final = "car_unsecured"  # binary_sensor, attr problems
KEY_ALL_CLEAR: Final = "all_clear"  # binary_sensor
KEY_CAR_PLUG_REMINDER: Final = "car_plug_reminder"  # binary_sensor
KEY_BEDTIME_SNOOZE: Final = "bedtime_snooze"  # switch
KEY_DASHBOARD_CHIME: Final = "dashboard_chime"  # switch
KEY_HOUSE_CONTEXT_OVERRIDE: Final = "house_context_override"  # select
KEY_DISMISS_CAR_PLUG_REMINDER: Final = "dismiss_car_plug_reminder"  # button
CAR_ENTITY_KEYS: Final = frozenset(
    {
        KEY_CAR_CONTEXT,
        KEY_CAR_NEEDS_PLUG,
        KEY_CAR_PLUG_REMINDER,
        KEY_CAR_UNSECURED,
        KEY_DISMISS_CAR_PLUG_REMINDER,
    }
)

# --- Published attributes ----------------------------------------------------
ATTR_SINCE: Final = "since"
ATTR_REASON: Final = "reason"
ATTR_LATCHED: Final = "latched"
ATTR_ETA: Final = "eta"
ATTR_MINUTES_LEFT: Final = "minutes_left"
ATTR_DISTANCE_KM: Final = "distance_km"
ATTR_TRAFFIC_DELAY_MIN: Final = "traffic_delay_min"
ATTR_BATTERY: Final = "battery"
ATTR_RANGE_KM: Final = "range_km"
ATTR_PLUGGED: Final = "plugged"
ATTR_SECURED: Final = "secured"
ATTR_PROBLEMS: Final = "problems"
ATTR_LAST_SEEN: Final = "last_seen"
ATTR_ENTITIES: Final = "entities"
ATTR_UNAVAILABLE_SENSORS: Final = "unavailable_sensors"
ATTR_EXPIRES_AT: Final = "expires_at"

# --- Services --------------------------------------------------------------------
SERVICE_LIGHTS_OFF: Final = "lights_off"
SERVICE_GOOD_NIGHT: Final = "good_night"
SERVICE_SNOOZE: Final = "snooze"  # optional field "minutes"
ATTR_MINUTES: Final = "minutes"
MAX_SNOOZE_MINUTES: Final = 24 * 60

# --- Frontend --------------------------------------------------------------------
URL_BASE: Final = "/dynamic_dashboard"
FRONTEND_JS: Final = f"{URL_BASE}/dynamic-dashboard.js"
CHIME_URL: Final = f"{URL_BASE}/chime.mp3"
# Websocket command returning the entry's options + entity_id map:
# {"type": "dynamic_dashboard/config"} -> {"options": {...}, "entities": {key: entity_id}}
WS_CONFIG: Final = f"{DOMAIN}/config"
WS_OPTIONS: Final = "options"

# Home Assistant fields and actions used by the frontend (no HA build dependency).
ATTR_ENTITY_ID: Final = "entity_id"
ATTR_FRIENDLY_NAME: Final = "friendly_name"
ATTR_TEMPERATURE: Final = "temperature"
ATTR_TEMPERATURE_UNIT: Final = "temperature_unit"
ATTR_CALENDAR_MESSAGE: Final = "message"
HA_BUTTON: Final = "button"
HA_LIGHT: Final = "light"
HA_LOCK: Final = "lock"
HA_MEDIA_PLAYER: Final = "media_player"
SERVICE_PRESS: Final = "press"
SERVICE_LOCK: Final = "lock"
SERVICE_TURN_ON: Final = "turn_on"
SERVICE_TURN_OFF: Final = "turn_off"
