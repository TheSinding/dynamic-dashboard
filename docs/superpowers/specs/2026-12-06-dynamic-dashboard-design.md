# Dynamic Hallway Dashboard — Design

Date: 2026-12-06
Status: Draft, awaiting user review

## Goal

A single Home Assistant dashboard for the hallway wall tablet (Samsung SM-T510, portrait, running View Assist Companion App / VACA) that adapts to what is happening in the house: time of day, who is home, whether the car is home or on its way, which lights are on, and — most importantly — infers bedtime from presence sensors and prompts with a checklist pop-up.

## Non-goals

- Phone layouts (tablet only).
- Car pre-heating (separate automation, out of scope; the dashboard only *displays* pre-heat status if such an entity exists).
- Changing the Tesla integration. Self-hosted Fleet Telemetry streaming is a possible later sub-project; this design must not depend on it.
- Laundry and "tomorrow" items in the bedtime checklist.

## Architecture

Logic lives in Home Assistant (template sensors, helpers, scripts, automations) in one package. The dashboard is a thin view that shows/hides cards based on those entities. This keeps logic testable, reusable by automations, and light on the old tablet. A future custom frontend can reuse the same entities unchanged.

```
ha/
  input_boolean/ input_number/ input_select/   helpers
  template/presence.yaml       binary_sensor.downstairs_presence
  template/house_context.yaml  sensor.house_context
  template/car_context.yaml    sensor.car_context (+ car mapping block)
  template/checks.yaml         bedtime checklist sensors
  script/*.yaml                good_night, downstairs_lights_off, bedtime_snooze, dashboard_chime
  automation/*.yaml            fast car polling, snooze reset, chime, car-plug reminder
dashboards/
  hallway.yaml                 YAML-mode Lovelace dashboard (sections view, portrait)
install/
  dynamic_dashboard.yaml       stub package, copied once to /config/packages/
  configuration_snippet.yaml   lovelace dashboard registration, added once
```

The repo is the source of truth. It is cloned to `/config/dynamic-dashboard`; a one-time stub package in `/config/packages/` includes `ha/<domain>/` folders (the existing `!include_dir_named packages/` does not follow symlinks and would treat the dashboard file as a package). The dashboard is YAML mode, read directly from the clone, so `git pull` updates everything.

## Unit 1 — Downstairs presence

`binary_sensor.downstairs_presence` (template, on if any member is on):

| Floor | Entity | Area |
|---|---|---|
| Ground | `binary_sensor.living_room_presense_presence` | Living Room |
| Ground | `binary_sensor.dinner_table_presense_presence` | Dining room |
| Ground | `binary_sensor.kitchen_coffee_pir_occupancy` | Kitchen |
| Basement | `binary_sensor.0xa4c13870481cca11_presence` | Simons Office |

Excluded: hallway `binary_sensor.0xa4c138ac8d02eb6b_presence`.
Unassigned PIR `binary_sensor.0x000d6f0014bbef68_occupancy` is excluded until the user confirms its location.

Members in `unavailable`/`unknown` count as "no presence". Attribute `unavailable_sensors` lists them.

## Unit 2 — `sensor.house_context`

Trigger-based template sensor. Re-evaluates on any input change and every minute. Exactly one state, first match wins:

| # | State | Condition |
|---|---|---|
| 0 | *(override)* | `input_select.house_context_override` ≠ `auto` → use that value |
| 1 | `away` | `person.bigdaddy` and `person.louise` both `not_home` |
| 2 | `arriving` | a person or `device_tracker.fabia_location` changed to `home` within the last 10 min |
| 3 | `leaving` | `binary_sensor.front_door_contact_contact` opened within the last 2 min and `downstairs_presence` is off |
| 4 | `bedtime` | see below |
| 5 | `morning` | 05:30–09:00 and `downstairs_presence` on |
| 6 | `evening` | `sun.sun` is `below_horizon` |
| 7 | `daytime` | fallback |

Bedtime:
- **Enter** when someone is home, time is 21:00–02:00, `downstairs_presence` has been off for 10 min (`input_number.bedtime_quiet_minutes`, default 10), and `input_boolean.bedtime_snoozed` is off.
- **Stay** (latched) until `downstairs_presence` turns on or 05:30, whichever first. Leaving the 21:00–02:00 window does not exit bedtime.

Attributes: `since` (timestamp mode started), `reason` (human-readable, includes unavailable sensors).

## Unit 3 — `sensor.car_context`

All car entities are referenced through one mapping block (YAML anchors / variables at the top of `car_context.yaml`) so changing integration later only edits that block:

| Role | Entity (Tesla Fleet today) |
|---|---|
| location | `device_tracker.fabia_location` |
| speed | `sensor.fabia_speed` |
| online | `binary_sensor.fabia_status` |
| battery | `sensor.fabia_battery_level` |
| range | `sensor.fabia_battery_range` |
| cable | `binary_sensor.fabia_charge_cable` |
| lock | `lock.fabia_lock` |
| windows | `cover.fabia_windows` |
| trunk / frunk | `cover.fabia_trunk`, `cover.fabia_frunk` |
| nav ETA | `sensor.fabia_time_to_arrival` |
| nav distance | `sensor.fabia_distance_to_arrival` |
| traffic delay | `sensor.fabia_traffic_delay` |
| route destination | `device_tracker.fabia_route` |

States:

| State | Condition |
|---|---|
| `home` | location is `home` |
| `heading_home` | not home and a nav route is active with destination within 200 m of `zone.home` |
| `away` | not home, otherwise |
| `unavailable` | location tracker unavailable or not updated for > 30 min while not home |

ETA is taken only from the Tesla integration (nav ETA, distance, traffic delay). Without an active route home there is no ETA and the car is `away`.

Attributes: `eta`, `minutes_left`, `distance_km`, `traffic_delay_min`, `battery`, `range_km`, `plugged`, `secured` (locked and windows/trunk/frunk closed), `last_seen`.

### Fast polling while driving

Automation: while location ≠ `home` and (`online` on or speed > 0), call `homeassistant.update_entity` on the location, speed and nav entities every 60 s. Stops when parked or home, so the car can sleep. Implementation must first verify that `update_entity` triggers a fresh Fleet API call; if it does not, drop this automation and document the limitation.

## Unit 4 — Bedtime checks

Template sensors used by the pop-up. Each is "on"/non-zero only when action is needed:

| Entity | Meaning |
|---|---|
| `sensor.bedtime_lights_on` | count of on lights labelled `bedtime_lights`; attribute `entities` |
| `binary_sensor.bedtime_car_needs_plug` | car `home`, not plugged, battery < `input_number.car_plug_threshold` (default 50) |
| `binary_sensor.bedtime_car_unsecured` | car `home` and not `secured` |
| `sensor.bedtime_doors_open` | count of open: front, basement, conservatory, garage door contacts; attribute `entities` |
| `sensor.bedtime_media_on` | count of downstairs TVs/speakers not `off`/`idle`/`standby`/`unavailable`; attribute `entities` |
| `binary_sensor.bedtime_all_clear` | all of the above are zero/off |

### Choosing the lights

The lights covered by the checklist and scripts are chosen by the user in the HA UI with the label **`Bedtime lights`** (`label_id: bedtime_lights`, created during implementation). Template: `label_entities('bedtime_lights') | select('match', 'light\.')`. Adding/removing the label takes effect immediately; no YAML change. The existing `lights` label is not reused.

## Unit 5 — Scripts

- `script.downstairs_lights_off` — turns off every entity in `sensor.bedtime_lights_on.entities`.
- `script.good_night` — `downstairs_lights_off`, turns off media in `bedtime_media_on.entities`, locks car if unlocked. Does not touch doors or charging (reminders only).
- `script.bedtime_snooze` — turns on `input_boolean.bedtime_snoozed`; an automation turns it off after 30 min.
- `script.dashboard_chime` — if `input_boolean.dashboard_chime` is on, plays a short chime at 30 % volume on `media_player.vaca_samsung_smt510_b0bf_media_player`, falling back to `media_player.hallway_speaker` if the VACA player is unavailable.

## Unit 6 — Pop-ups

Bubble Card pop-ups with auto-open triggers. One pop-up per situation, each combining all relevant items.

**Bedtime pop-up** (`#bedtime`)
- Opens when `sensor.house_context` becomes `bedtime`; closes when it leaves.
- Rows, each shown only if relevant: lights on [Off], car needs plug (reminder), car unsecured [Lock], doors open (reminder), media on [Off].
- Buttons: [🌙 Good night] → `script.good_night`; [Not yet] → `script.bedtime_snooze`.
- Closing manually = snooze.
- If `bedtime_all_clear`: "All good — sleep well".

**Car plug pop-up** (`#car-plug`)
- Driven by `input_boolean.car_plug_reminder`, set by automation when the car has been `home` for 10 min, is not plugged, and battery < threshold. Cleared when plugged, or by the pop-up's [OK] button.
- Not shown during `bedtime` (the bedtime pop-up already covers it).

The chime automation runs `script.dashboard_chime` once each time either pop-up's trigger turns on.

## Unit 7 — Dashboard layout (portrait, single column)

Sections view, one column. Cards: Bubble Card and button-card (already installed). Touch targets ≥ 64 px.

```
Header (always): clock, date, weather, house_context chip, Simon/Louise presence
ETA banner (car_context == heading_home): "🚗 Home in 12 min · 8.4 km · 74%"
Context area (one block visible, by house_context)
Action buttons pinned at bottom (per context)
```

| Context | Content |
|---|---|
| morning | weather today, today's calendar, car battery/range (if car home), pre-heat status (if entity exists), lights on |
| daytime | PV: `sensor.enecsys_connect_daily_solar_produced`, `sensor.power_production_now_2`, forecast today/tomorrow; car charging (if home); quick room lights |
| evening | lights by room (kitchen, living room, dining room); media (living room TV, hallway speaker) |
| leaving | "Heading out?", lights on [All off], car status |
| arriving | "Welcome home", lights [On] (if after sunset), laundry status |
| away | lights on [All off], doors, PV, car (if home) |
| bedtime | short summary; the bedtime pop-up holds the checklist |

Rules: car card only when `car_context == home`; ETA banner in every context when `heading_home`.

## Helpers (new)

- Label `bedtime_lights` ("Bedtime lights")

- `input_select.house_context_override`: `auto`, `morning`, `daytime`, `evening`, `leaving`, `arriving`, `away`, `bedtime`
- `input_boolean.bedtime_snoozed`
- `input_boolean.car_plug_reminder`
- `input_boolean.dashboard_chime` (default on)
- `input_number.bedtime_quiet_minutes` (default 10)
- `input_number.car_plug_threshold` (default 50)

## Error handling

- Unavailable presence sensors count as "no presence" and are listed in `house_context.reason`.
- Stale car data: checklist rows show "(as of HH:MM)" using `car_context.last_seen`.
- VACA offline: the dashboard is a normal HA dashboard and works in any browser; the chime falls back to the hallway speaker.
- Guests downstairs keep presence on, so bedtime does not trigger (intended).

## Testing

- Every template is checked with `ha_eval_template` against live state before deploy.
- `ha_check_config` before each reload.
- `house_context_override` forces each context to verify layout and pop-ups on the tablet.
- After deploy, review `sensor.house_context` history over several evenings and tune `bedtime_quiet_minutes`.

## Open items for the user

- Location of the unassigned PIR `binary_sensor.0x000d6f0014bbef68_occupancy`.
- VACA is currently `unavailable`; it must be online for the motion wake and the tablet chime.
- Which `weather.*` and `calendar.*` entities to use in the header/morning context (to be picked from existing entities at the start of implementation and confirmed with the user).
