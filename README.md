# Dynamic Dashboard

Home Assistant custom integration (HACS) + bundled dashboard strategy for a portrait hallway tablet. It infers bedtime from presence sensors, shows the car's ETA when it's heading home, and pops up a bedtime checklist (lights, car plug/lock, doors, media).

> Work in progress — see the issues for status.

- Design: [`docs/superpowers/specs/2026-12-06-dynamic-dashboard-design.md`](docs/superpowers/specs/2026-12-06-dynamic-dashboard-design.md)
- Plan: [`docs/superpowers/plans/2026-12-06-dynamic-dashboard-plan.md`](docs/superpowers/plans/2026-12-06-dynamic-dashboard-plan.md)

## Install (HACS)

1. HACS → ⋮ → Custom repositories → `https://github.com/TheSinding/dynamic-dashboard`, category **Integration**.
2. Install **Dynamic Dashboard**, restart Home Assistant.
3. Settings → Devices & services → Add integration → **Dynamic Dashboard**, and follow the setup steps.
4. Settings → Dashboards → Add dashboard → **Dynamic dashboard**.

## Fast car polling

With **Fast car polling** enabled in Options, Dynamic Dashboard calls `homeassistant.update_entity` every 60 seconds when the configured car is not home and either its online sensor is on or its speed is above zero. Only the configured tracker, speed, navigation ETA, navigation distance, traffic delay, and route tracker are refreshed. Polling stops at home, when the car is no longer online or moving, or when the integration unloads.

**Off by default.** Enable it only after verifying that your Tesla Fleet integration fetches fresh data. Automated tests verify the action calls, not the live fetch.

1. With the car awake and moving, have a passenger or someone off the road open **Developer Tools → Actions** and run `homeassistant.update_entity` on the configured location tracker. Check the tracker's `last_updated` and location attributes before and after the call. Repeat if needed to distinguish a fresh location returned after the call from Tesla Fleet's normal updates; an unchanged report alone is inconclusive.
2. If the action fetches fresh data, enable **Fast car polling** and check that the location updates roughly once a minute during a drive and that the car still goes to sleep after parking.
3. If the action does not fetch fresh data, leave **Fast car polling** off. If the car no longer sleeps normally after enabling it, turn it off again.
