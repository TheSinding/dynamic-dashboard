# Dynamic Dashboard — Implementation Plan (v2, HACS integration)

Spec: `docs/superpowers/specs/2026-12-06-dynamic-dashboard-design.md`

## Conventions

- Repo: public `github.com/TheSinding/dynamic-dashboard`; one GitHub issue per task; one PR or commit series per task referencing the issue.
- Python ≥ the version required by the targeted HA release; `ruff` for lint/format; type hints throughout.
- `engine.py` has no `homeassistant` imports and is developed test-first.
- A task is done only when its **Verify** passes (CI green + listed checks).
- Public repo: never commit secrets, tokens, coordinates or VINs.
- Deploy to the real HA only through HACS (custom repository → install/update → restart).

---

## Task 0 — Scaffold, CI, first HACS install

1. Remove v1 files (`ha/`, `install/`, `dashboards/`); rewrite `README.md`.
2. `custom_components/dynamic_dashboard/`: `manifest.json` (domain, name, version, `config_flow: true`, `iot_class: calculated`, `integration_type: service`, `single_config_entry: true`, no dependencies yet), `__init__.py` (setup/unload entry), `const.py`, minimal `config_flow.py` (single "Name" step), `strings.json`, `translations/en.json`.
3. `hacs.json` (`name`, `zip_release: true`, `filename: dynamic_dashboard.zip`, `homeassistant` min version).
4. Dev tooling: `pyproject.toml` (ruff, pytest config), `requirements_test.txt` (`pytest-homeassistant-custom-component`), `tests/conftest.py`, one test that the config flow creates an entry.
5. Workflows: `validate.yml` (hassfest + HACS action), `test.yml` (ruff + pytest), `release.yml` (on tag: zip `custom_components/dynamic_dashboard` → release asset).
6. Tag `v0.0.1`.

**Verify:** CI green. On HA: HACS → Custom repositories → add repo (Integration) → install → restart → Settings → Add integration "Dynamic Dashboard" → entry created, no log errors.

## Task 1 — Engine: presence & house context (TDD)

`engine.py`: dataclasses `EntitySnapshot(state, last_changed, attributes)`, `Options`, `EngineInput`, `EngineOutput`; `evaluate()`.
Implement downstairs presence (+ `unavailable_sensors`) and house context per spec Unit 2–3 including override, priority, midnight-crossing windows, latch, snooze, `since`/`reason`/`latched`.

Tests (table-driven, injected `now`): every state; priority conflicts; bedtime enter after exactly quiet minutes, not before; latch survives 02:01; exits on presence and at 05:30; snooze blocks entry; away overrides latched bedtime then latch resumes; unavailable sensor named in reason.

**Verify:** `pytest tests/test_engine_house.py` green; coverage of `engine.py` house paths 100 %.

## Task 2 — Engine: car context, checks, reminder (TDD)

Add car context (home / heading_home / away / unavailable, 200 m route check, 30 min staleness), attributes, `secured`; checks (lights_on, doors_open, media_on, car_needs_plug, car_unsecured, all_clear); car plug reminder timing and dismissal-until-next-arrival. Car absent from config → car outputs `None`.

**Verify:** `pytest tests/test_engine_car.py tests/test_engine_checks.py` green.

## Task 3 — Config flow & options flow

Steps per spec Unit 1 with entity selectors and defaults; car step skippable, with an optional charging-state sensor; validation rules; options flow edits every step and reloads the entry. Translations for all fields.

Tests: happy path; skip car; validation errors; options change persists and reloads.

**Verify:** tests green; on HA: configure with this house's entities (see spec table) via the UI.

## Task 4 — Coordinator & entities

`coordinator.py`: subscribe to all configured entities + own switch/select + `sun.sun` + 1-min timer; build `EngineInput`; store `EngineOutput`; notify entities.
Entities per spec Units 2–6 (sensor, binary_sensor, switch, select, button) with device info "Dynamic Dashboard", enum device classes, attributes, translations, icons.

Tests: entities exist after setup; state changes of a fake presence sensor drive `house_context`; override select works; car entities absent when car skipped.

**Verify:** tests green; on HA: entities visible, `house_context` reacts live, override select forces each state.

## Task 5 — Services & side effects

Services `lights_off`, `good_night`, `snooze` (+ `services.yaml`). Snooze auto-off after snooze minutes. Dismiss button. Chime on transitions with fallback player and volume; serve `sounds/chime.mp3` via `async_register_static_paths`. Repair issue for missing configured entities.

Tests: services call `light.turn_off` / `media_player.turn_off` / `lock.lock` only for the right entities; snooze expiry (time travel); chime once per transition, fallback when primary unavailable, silent when switch off.

**Verify:** tests green; on HA: run `good_night` from Developer tools and check logbook; chime audible on fallback speaker.

## Task 6 — Fast car polling (gated)

1. Ship the coordinator loop per spec Unit 4 (60 s, only while away and online/moving) behind an option that defaults to off.
2. Before opting in, use the README steps to probe `homeassistant.update_entity` on the configured tracker while the car is awake and moving. Confirm it fetches fresh data, not just a normal scheduled update.
3. If verified, enable Fast car polling and verify update cadence and normal car sleep; otherwise leave the option off.

**Verify:** test with mocked service calls (starts/stops correctly); on a real drive location updates ~60 s; car still sleeps when parked.

## Task 7 — Frontend scaffold & strategy skeleton

`frontend/`: TypeScript + Lit + Rollup/Vite; output to `custom_components/dynamic_dashboard/frontend/dynamic-dashboard.js`. Add `dependencies: [http, frontend]` to the manifest and `home-assistant-frontend` to `requirements_test.txt`. Integration serves it and calls `add_extra_js_url`. Strategy `custom:dynamic-dashboard` discovers entities via entity registry (platform `dynamic_dashboard`) and renders header card + empty context sections with visibility conditions; setup-hint card when entities missing. Release workflow builds frontend before zipping.

**Verify:** `npm run build` + type-check in CI; on HA (after HACS update): add dashboard → "Dynamic dashboard" appears in picker → header renders on tablet; override select switches visible section.

## Task 8 — Context sections & ETA banner

Fill each context per spec Unit 7 using standard tile/entity cards; lights grouped by area; ETA banner card; car card only when home. Use a next-event calendar tile in the morning and prefer the configured charging-state sensor over cable status in daytime. Portrait, ≥ 64 px targets.

**Verify:** walk every override value on the tablet; readable from ~2 m; buttons call the right services.

## Task 9 — Pop-up card

`dynamic-dashboard-popup`: bedtime and car-plug modals per spec Unit 7; conditional rows; actions; manual close → snooze; reopen after snooze if still at bedtime; one modal at a time, bedtime wins.

**Verify:** override → `bedtime` opens modal within seconds (and chime); → `evening` closes it; manual close sets snooze; car-plug modal driven by reminder + dismiss.

## Task 10 — Tablet setup & tuning

VACA online, pointed at the dynamic dashboard, motion-wake on. Override back to `auto`. Observe `house_context` history 3–5 evenings; tune quiet minutes; document findings. Tag `v1.0.0`.

**Verify:** a real bedtime produces the pop-up in the hallway; no false bedtime during the day or while sitting downstairs.

---

## Open items (resolve during tasks)

- Task 3: which lights / doors / media players to select; whether to include PIR `0x000d6f0014bbef68`.
- Task 3: weather, calendar, PV entities.
- Task 6: Fleet `update_entity` behaviour.
- Task 10: VACA availability.
