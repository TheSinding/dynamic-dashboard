# Dynamic Hallway Dashboard — Implementation Plan

Spec: `docs/superpowers/specs/2026-12-06-dynamic-dashboard-design.md`

## Conventions

- All HA config lives in `ha/<domain>/` in this repo (merged per domain by the stub package); dashboard in `dashboards/hallway.yaml` (YAML mode).
- Repo: public `github.com/TheSinding/dynamic-dashboard`. Tasks tracked as GitHub issues.
- Deploy = `git -C /config/dynamic-dashboard pull` (SSH / Terminal add-on), then **Developer tools → YAML → Check configuration**, then reload the affected domain (template / input_* / script / automation). Full restart only where noted.
- Public repo: never commit secrets, tokens, coordinates or VINs.
- Every template is first evaluated against live state (`ha_eval_template` or Developer tools → Template) before it is committed.
- One commit per task. A task is done only when its **Verify** step passes.
- Entity IDs are taken from the spec; if one differs in HA, fix it in the file and note it in the commit.

---

## Task 0 — Deploy path & packages

Not the official Git pull add-on (it replaces all of `/config`). Existing config already has `homeassistant: packages: !include_dir_named packages/`, which does not follow symlinked dirs, so a stub package is used.

1. Repo skeleton: `ha/<domain>/` folders, `dashboards/hallway.yaml` (placeholder view), `install/dynamic_dashboard.yaml` (stub package), `install/configuration_snippet.yaml` (lovelace YAML dashboard), `README.md`. Push.
2. On HA (SSH / Terminal add-on):
   ```sh
   git clone https://github.com/TheSinding/dynamic-dashboard /config/dynamic-dashboard
   cp /config/dynamic-dashboard/install/dynamic_dashboard.yaml /config/packages/dynamic_dashboard.yaml
   ```
3. Append `install/configuration_snippet.yaml` to `/config/configuration.yaml`. Check configuration, restart.
4. Optional: check whether `git` exists in the HA core container; if yes add `shell_command.dynamic_dashboard_pull` so updates can be pulled from the UI.

**Verify:** config check passes; restart OK; "Hallway" appears in the sidebar showing the placeholder; editing the placeholder text, pushing, `git pull` and refreshing shows the change.

## Task 1 — Helpers & label

`ha/input_boolean/dynamic_dashboard.yaml`, `ha/input_number/dynamic_dashboard.yaml`, `ha/input_select/dynamic_dashboard.yaml`:
- `input_select.house_context_override` (auto, morning, daytime, evening, leaving, arriving, away, bedtime), initial `auto`
- `input_boolean.bedtime_snoozed`, `input_boolean.car_plug_reminder`, `input_boolean.dashboard_chime` (initial on)
- `input_number.bedtime_quiet_minutes` (1–60, default 10), `input_number.car_plug_threshold` (10–100, default 50)

Label: create **Bedtime lights** (`bedtime_lights`) in Settings → Labels (UI; labels are not YAML). User tags the downstairs lights.

**Verify:** all helpers exist with defaults; `{{ label_entities('bedtime_lights') }}` returns the tagged lights.

## Task 2 — Downstairs presence

`ha/template/presence.yaml`: template `binary_sensor.downstairs_presence` (device_class occupancy), on if any of the 4 member sensors is `on`; attribute `unavailable_sensors` = members in `unavailable`/`unknown`.

**Verify:** walk into the kitchen → on; leave all four areas → off after the sensors clear; hallway motion has no effect. Temporarily check `unavailable_sensors` by evaluating the template with a fake member list.

## Task 3 — House context

`ha/template/house_context.yaml`: trigger-based template `sensor.house_context`.
- Triggers: state change of persons, Fabia location, front door, `downstairs_presence`, `bedtime_snoozed`, `house_context_override`, `sun.sun`; `time_pattern` every minute.
- Priority order and bedtime enter/latch/exit exactly as in spec Unit 2. Latch implemented by reading the sensor's own current state (`this.state`).
- "Changed within N min" uses `last_changed` of the relevant entity.
- Attributes `since` (keep previous value unless state changes), `reason`.
- Automation in `ha/automation/bedtime_snooze_reset.yaml`: turn off `bedtime_snoozed` 30 min after it turns on.

**Verify (via override + live):**
- Each override value is reflected immediately; `auto` returns to live logic.
- Live: at ≥21:00 with nobody downstairs for 10 min → `bedtime`; sitting in the living room → leaves bedtime; snooze blocks re-entry for 30 min.
- `reason` text is sensible for each state.

## Task 4 — Car context

`ha/template/car_context.yaml`:
- Mapping block at top (variables) per spec Unit 3.
- Template `sensor.car_context` with states `home` / `heading_home` / `away` / `unavailable` and listed attributes. `heading_home` = active route whose `device_tracker.fabia_route` coordinates are within 200 m of `zone.home` (`distance()`), else `away`.

**Verify:** now (car home) → `home` with battery/range/plugged/secured correct. Set a nav destination home on a drive (or test template with substituted coordinates) → `heading_home` with `eta`, `minutes_left`, `distance_km`.

## Task 5 — Fast polling while driving (gated)

1. Probe: with the car awake, call `homeassistant.update_entity` on `device_tracker.fabia_location` and confirm `last_updated` moves and coordinates change while driving (check logbook / history).
2. If it works: automation — while not home and (online or speed > 0), every 60 s `update_entity` on location, speed and nav sensors; stops when home or parked.
3. If it does not: skip the automation, document the limitation in `README.md`.

**Verify:** during a drive, location updates ~every 60 s; when parked the car is allowed to sleep (`binary_sensor.fabia_status` goes off within normal time).

## Task 6 — Bedtime checks

`ha/template/checks.yaml`: template sensors from spec Unit 4:
`sensor.bedtime_lights_on`, `binary_sensor.bedtime_car_needs_plug`, `binary_sensor.bedtime_car_unsecured`, `sensor.bedtime_doors_open`, `sensor.bedtime_media_on`, `binary_sensor.bedtime_all_clear`, each with an `entities` attribute where applicable.

Media list (downstairs): `media_player.lg_webos_tv_oled65cx6la_3`, `media_player.living_room_tv_2`, `media_player.hallway_speaker`, `media_player.kokken` — confirm with user which are real duplicates and trim.

**Verify:** toggle a labelled light → count changes; open the basement door → doors count 1; car currently plugged & locked → both car checks off; all clear → `bedtime_all_clear` on.

## Task 7 — Scripts

`ha/script/dynamic_dashboard.yaml`: `downstairs_lights_off`, `good_night`, `bedtime_snooze`, `dashboard_chime` as in spec Unit 5. Chime: a short sound file in `/config/www/dynamic_dashboard/chime.mp3` (served as `/local/...`), volume 0.3, fallback player when VACA is unavailable.

**Verify:** run each script from Developer tools; `good_night` only turns off labelled lights and listed media, and locks the car only if unlocked (check logbook); chime plays on the fallback speaker while VACA is offline and is silent when `dashboard_chime` is off.

## Task 8 — Car plug reminder

`ha/automation/car_plug_reminder.yaml`, `ha/automation/dashboard_chime.yaml`:
- Turn on `car_plug_reminder` when `car_context` has been `home` for 10 min, not plugged, battery < threshold, and `house_context` ≠ `bedtime`.
- Turn off when plugged or car leaves.
- Chime automation: run `dashboard_chime` when `house_context` → `bedtime` or `car_plug_reminder` → on.

**Verify:** simulate by lowering `car_plug_threshold` above the current battery and unplugging (or temporarily evaluating the condition template) → reminder on, chime plays once; plugging in clears it.

## Task 9 — Dashboard skeleton

`dashboards/hallway.yaml` (YAML mode, registered in Task 0 as `dashboard-hallway`): one sections view, `max_columns: 1`.
- Header: clock/date, weather, `house_context` chip, Simon/Louise.
- ETA banner, visible when `car_context == heading_home`.
- Empty context sections, each with `visibility` on `house_context`.

Deployed by `git pull` + browser refresh.

**Verify:** on the tablet (portrait), header and banner render; switching `house_context_override` shows the matching (empty) section only.

## Task 10 — Context sections

Fill each context per spec Unit 7 using Bubble Card / button-card. Car card only when `car_context == home`. Touch targets ≥ 64 px.

**Verify:** walk every override value on the tablet; nothing overlaps, text readable from ~2 m, buttons call the right scripts.

## Task 11 — Pop-ups

Bubble Card pop-ups:
- `#bedtime`: trigger on `house_context == bedtime`, close when not; conditional rows from Task 6; buttons → `good_night`, `bedtime_snooze`; close action → `bedtime_snooze`; all-clear message.
- `#car-plug`: trigger on `car_plug_reminder == on`; [OK] turns it off.

**Verify:** override → `bedtime` opens the pop-up within a few seconds with chime; override → `evening` closes it; manual close sets snooze; car-plug pop-up opens/closes with the helper.

## Task 12 — Tablet setup & tuning

1. Bring VACA back online; point it at `/hallway`; enable motion-wake.
2. Set `house_context_override` to `auto`.
3. Watch `sensor.house_context` history for 3–5 evenings; tune `bedtime_quiet_minutes`; note false triggers in `README.md`.

**Verify:** a real evening going to bed produces the pop-up in the hallway; no false bedtime during the day or while sitting downstairs.

---

## Open items (resolve during tasks)

- Task 1: which lights get the `Bedtime lights` label (user).
- Task 2: location of `binary_sensor.0x000d6f0014bbef68_occupancy`.
- Task 6: which downstairs media players are real vs duplicates.
- Task 9: weather and calendar entity choice.
