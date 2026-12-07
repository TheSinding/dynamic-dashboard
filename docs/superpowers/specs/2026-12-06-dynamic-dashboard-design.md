# Dynamic Dashboard — Design

Date: 2026-12-06
Status: Approved design, v2 (HACS custom integration)

## Goal

A HACS-installable Home Assistant custom integration (`dynamic_dashboard`) plus a bundled dashboard strategy for the hallway wall tablet (Samsung SM-T510, portrait, View Assist Companion App / VACA). The dashboard adapts to what is happening: time of day, who is home, whether the car is home or on its way, which lights are on, and — most importantly — infers bedtime from presence sensors and prompts with a checklist pop-up.

Everything is configured in the HA UI. No YAML.

## Non-goals

- Phone layouts (tablet first; strategy may render acceptably elsewhere but is not designed for it).
- Car pre-heating (separate automation; the dashboard only *displays* pre-heat status if an entity is configured).
- Changing the Tesla integration or self-hosted Fleet Telemetry (possible later sub-project; nothing here depends on it).
- Laundry and "tomorrow" items in the bedtime checklist.
- A Supervisor add-on.

## Architecture

```
custom_components/dynamic_dashboard/
  manifest.json
  __init__.py          setup/unload, services, serves frontend bundle + chime
  const.py             keys, defaults
  config_flow.py       config flow + options flow
  engine.py            PURE logic (no homeassistant imports)
  coordinator.py       subscribes to configured entities + 1-min tick; builds engine input; runs side effects
  entity.py            base entity
  sensor.py            house_context, car_context, lights_on, doors_open, media_on
  binary_sensor.py     downstairs_presence, car_needs_plug, car_unsecured, all_clear, car_plug_reminder
  switch.py            bedtime_snooze, dashboard_chime
  select.py            house_context_override
  button.py            dismiss_car_plug_reminder
  services.yaml, strings.json, translations/en.json
  frontend/dynamic-dashboard.js   built bundle (release artifact)
  sounds/chime.mp3
frontend/              TypeScript + Lit source, build → custom_components/.../frontend/
tests/                 pytest: engine unit tests + HA integration tests
hacs.json
.github/workflows/     hassfest, HACS validation, tests, release (build frontend, zip)
```

### Data flow

1. `coordinator` listens (`async_track_state_change_event`) to every configured entity and to its own switches/select, plus a 1-minute timer.
2. On any trigger it builds an immutable `EngineInput` snapshot (states, `last_changed`, attributes, `now`, options, previous outputs).
3. `engine.evaluate(EngineInput) -> EngineOutput` returns house context, car context, checks, reasons. Pure and deterministic.
4. Entities read from the coordinator's latest `EngineOutput`.
5. Side effects (chime, snooze expiry, fast polling, reminder timers) are performed by the coordinator based on output transitions, never by the engine.

Single config entry (one house). Multiple entries are not supported in v1.

## Unit 1 — Configuration (config flow + options)

All steps are editable later through **Options**. Entity selectors filter by domain/device_class.

| Step | Fields | This house (example) |
|---|---|---|
| 1. People & presence | persons (multi) | `person.bigdaddy`, `person.louise` |
| | downstairs presence sensors (multi, binary_sensor occupancy/motion/presence) | living room, dining table, kitchen PIR, office |
| | entry door (binary_sensor door) | `binary_sensor.front_door_contact_contact` |
| 2. Car (optional, skippable) | location tracker | `device_tracker.fabia_location` |
| | speed, online, battery, range, charge cable | `sensor.fabia_speed`, `binary_sensor.fabia_status`, `sensor.fabia_battery_level`, `sensor.fabia_battery_range`, `binary_sensor.fabia_charge_cable` |
| | optional charging status (`sensor.*`) | charging state, distinct from cable connection |
| | lock; windows/trunk/frunk covers (multi) | `lock.fabia_lock`; `cover.fabia_windows`, `cover.fabia_trunk`, `cover.fabia_frunk` |
| | nav ETA, nav distance, traffic delay, route tracker | `sensor.fabia_time_to_arrival`, `sensor.fabia_distance_to_arrival`, `sensor.fabia_traffic_delay`, `device_tracker.fabia_route` |
| 3. Bedtime checks | lights (multi) | user picks downstairs lights, incl. area-less bulbs |
| | doors (multi) | front, basement, conservatory, garage contacts |
| | media players (multi) | living room TV(s), hallway speaker, kitchen |
| 4. Dashboard content (optional) | weather, calendar, PV sensors (multi), pre-heat status entity | chosen at setup |
| 5. Behaviour | bedtime window start/end (21:00/02:00), bedtime latch end (05:30), morning window (05:30–09:00), quiet minutes (10), arriving minutes (10), leaving minutes (2), snooze minutes (30), plug threshold % (50), plug reminder delay min (10), chime player + fallback player, chime volume (0.3), fast car polling (off) | defaults shown |

Validation: at least one person and one presence sensor; car step either skipped entirely or location tracker given.

## Unit 2 — Downstairs presence

`binary_sensor.<entry>_downstairs_presence`: on if any configured presence sensor is `on`. Sensors in `unavailable`/`unknown` count as off; attribute `unavailable_sensors` lists them. The hallway sensor is simply not configured.

## Unit 3 — House context

`sensor.<entry>_house_context` (enum). Exactly one state, first match wins:

| # | State | Condition |
|---|---|---|
| 0 | *(override)* | `select.house_context_override` ≠ `auto` → that value |
| 1 | `away` | all configured persons `not_home` (any non-`home` state) |
| 2 | `arriving` | a person or the car tracker changed to `home` within *arriving minutes* |
| 3 | `leaving` | entry door opened within *leaving minutes* and downstairs presence is off |
| 4 | `bedtime` | see below |
| 5 | `morning` | in morning window and downstairs presence on |
| 6 | `evening` | `sun.sun` is `below_horizon` |
| 7 | `daytime` | fallback |

Bedtime:
- **Enter**: someone home, now in bedtime window (window may cross midnight), downstairs presence off for ≥ *quiet minutes*, `switch.bedtime_snooze` off.
- **Latch**: once in bedtime, stay until downstairs presence turns on or *latch end* time is reached. Leaving the window does not exit.
- Higher-priority states (away, arriving, leaving) still win while latched; the latch persists underneath.

Attributes: `since`, `reason` (human-readable, mentions unavailable sensors), `latched`.

## Unit 4 — Car context

`sensor.<entry>_car_context` (enum). Not created if the car step was skipped.

| State | Condition |
|---|---|
| `home` | tracker `home` |
| `heading_home` | not home, nav route active, route tracker coordinates within 200 m of `zone.home` |
| `away` | not home otherwise |
| `unavailable` | tracker unavailable, or not updated for > 30 min while not home |

ETA comes only from the configured nav entities. No route home → no ETA → `away`.

Attributes: `eta`, `minutes_left`, `distance_km`, `traffic_delay_min`, `battery`, `range_km`, `plugged`, `secured` (locked and all covers closed), `last_seen`.

### Fast polling while driving

Off by default. Enable in Options only after the [live Tesla Fleet probe](../../../README.md#fast-car-polling) confirms that `homeassistant.update_entity` retrieves fresh data. When enabled, the coordinator refreshes the tracker, speed and nav entities every 60 s while the car is not `home` and either online or moving. Polling stops at home or when the car is no longer online or moving. Leave it off if the probe fails.

## Unit 5 — Checks

| Entity | Meaning |
|---|---|
| `sensor.<entry>_lights_on` | count of configured lights `on`; attribute `entities` |
| `binary_sensor.<entry>_car_needs_plug` | car home, not plugged, battery < threshold |
| `binary_sensor.<entry>_car_unsecured` | car home and not secured; attribute `problems` (unlocked/windows/trunk/frunk) |
| `sensor.<entry>_doors_open` | count of configured doors open; attribute `entities` |
| `sensor.<entry>_media_on` | count of configured media players not in `off`/`idle`/`standby`/`unavailable`/`unknown`; attribute `entities` |
| `binary_sensor.<entry>_all_clear` | all of the above zero/off |
| `binary_sensor.<entry>_car_plug_reminder` | car home ≥ reminder delay, not plugged, battery < threshold, not dismissed since arrival |

## Unit 6 — Controls & actions

Entities:
- `switch.<entry>_bedtime_snooze` — on = snoozed; coordinator turns it off after *snooze minutes*.
- `switch.<entry>_dashboard_chime` — default on.
- `select.<entry>_house_context_override` — `auto`, `morning`, `daytime`, `evening`, `leaving`, `arriving`, `away`, `bedtime`.
- `button.<entry>_dismiss_car_plug_reminder` — clears reminder until the car next arrives.

Services:
- `dynamic_dashboard.lights_off` — turn off configured lights that are on.
- `dynamic_dashboard.good_night` — `lights_off`, turn off media that is on, lock car if unlocked. Does not touch doors or charging.
- `dynamic_dashboard.snooze` — turn on bedtime snooze (optional `minutes`, up to the same 1,440-minute maximum as Options).

Chime: when `house_context` enters `bedtime` or `car_plug_reminder` turns on, and chime switch is on, play the bundled chime (`/dynamic_dashboard/chime.mp3`) on the chime player at chime volume, falling back to the fallback player if the first is unavailable. Once per transition.

## Unit 7 — Frontend

One bundle `dynamic-dashboard.js`, served by the integration and registered with `add_extra_js_url`. No dependency on Bubble Card or other HACS cards.

**Dashboard strategy** `custom:dynamic-dashboard`: user adds a dashboard and picks "Dynamic dashboard". The strategy uses the integration's WebSocket command to get readable entity IDs from the entity registry (platform `dynamic_dashboard`) and readable dashboard options. It generates one sections view, `max_columns: 1`:

```
dynamic-dashboard-header     clock, date, weather, context chip, people
dynamic-dashboard-eta-banner visible when car_context == heading_home
context sections             one per house_context state, native visibility conditions
dynamic-dashboard-popup      bedtime + car-plug modals
```

| Context | Content (standard tile/entity cards where possible) |
|---|---|
| morning | weather, next calendar event on a large tile, car battery/range (if car home), pre-heat status, lights on |
| daytime | PV sensors, charging state (if home; cable status when no charging sensor is configured), configured lights grouped by area |
| evening | configured lights grouped by area, media players |
| leaving | "Heading out?", lights on + [All off], car status |
| arriving | "Welcome home", lights [On] (after sunset) |
| away | lights on + [All off], doors open, PV, car (if home) |
| bedtime | short summary; pop-up holds checklist |

Rules: car card only when `car_context == home`; ETA banner shows in every context. Touch targets ≥ 64 px. Portrait layout.

**Pop-up card** `dynamic-dashboard-popup` (full-screen modal over the dashboard):
- *Bedtime*: opens while `house_context` is `bedtime` and snooze is off. Closes when the context leaves bedtime or snooze turns on, and reopens when snooze turns off if still at bedtime. Rows only if relevant: lights on [Off], car needs plug (reminder), car unsecured [Lock], doors open (reminder), media on [Off]. Buttons [🌙 Good night] → `good_night`, [Not yet] → `snooze`. Closing manually = snooze. All clear → "All good — sleep well".
- *Car plug*: opens when `car_plug_reminder` on and not bedtime. [OK] → dismiss button.
- One modal at a time; bedtime wins.

## Error handling

- Unavailable presence sensors count as no presence and are named in `reason`.
- Missing/removed configured entities: entity treated as unavailable, repair issue raised (`issue_registry`) naming it.
- Stale car data: pop-up rows show "(as of HH:MM)" from `last_seen`.
- VACA offline: the dashboard works in any browser; chime falls back.
- Guests downstairs keep presence on → no bedtime (intended).
- Frontend: if integration entities are missing, the strategy renders a single card explaining setup.

## Testing

- `engine.py`: table-driven pytest for every state, priority order, midnight-crossing windows, latch enter/exit, snooze, unavailable sensors, car states, checks, reminder timing. Time injected, no HA.
- Integration tests with `pytest-homeassistant-custom-component`: config flow (happy path, skip car, validation), options update reloads, entities created, services act on correct entities, snooze auto-off, chime fallback (mocked `media_player.play_media`).
- CI: hassfest, HACS action, pytest, frontend type-check/build.
- Manual on tablet: walk every override value; real-evening checks; tune quiet minutes.

## Distribution

- Public repo `TheSinding/dynamic-dashboard`, added to HACS as a custom repository (category Integration).
- `hacs.json` with `zip_release: true`; GitHub Action on tag builds frontend, zips `custom_components/dynamic_dashboard`, attaches to release.
- Public repo: never commit secrets, tokens, coordinates or VINs.

## Open items

- Location of unassigned PIR `binary_sensor.0x000d6f0014bbef68_occupancy` (user decides whether to add it in the config flow).
- VACA currently `unavailable`; needed for motion wake and tablet chime.
- Verify Tesla Fleet `update_entity` fetches fresh data (fast polling).
