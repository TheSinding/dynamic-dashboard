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
