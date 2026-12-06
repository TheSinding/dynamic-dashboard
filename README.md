# dynamic-dashboard

Context-aware Home Assistant dashboard for a portrait hallway tablet: infers bedtime from presence sensors, shows car ETA when heading home, and pops up a bedtime checklist.

- Design: [`docs/superpowers/specs/2026-12-06-dynamic-dashboard-design.md`](docs/superpowers/specs/2026-12-06-dynamic-dashboard-design.md)
- Plan: [`docs/superpowers/plans/2026-12-06-dynamic-dashboard-plan.md`](docs/superpowers/plans/2026-12-06-dynamic-dashboard-plan.md)
- Tasks: GitHub issues

## Layout

```
ha/<domain>/*.yaml     HA config, merged per domain (template, input_*, script, automation)
dashboards/hallway.yaml  YAML-mode Lovelace dashboard
install/                 one-time files copied into /config
```

## Install (once)

In the HA SSH / Terminal add-on:

```sh
git clone https://github.com/TheSinding/dynamic-dashboard /config/dynamic-dashboard
cp /config/dynamic-dashboard/install/dynamic_dashboard.yaml /config/packages/dynamic_dashboard.yaml
```

Then add the contents of `install/configuration_snippet.yaml` to `/config/configuration.yaml`,
run **Developer tools → YAML → Check configuration**, and restart.

## Update

```sh
git -C /config/dynamic-dashboard pull
```

Then **Check configuration** and reload the affected domain (Developer tools → YAML: Template entities, Input booleans/numbers/selects, Scripts, Automations). Dashboard changes only need a browser refresh. New folders under `ha/` require updating `/config/packages/dynamic_dashboard.yaml` and a restart.

## Rules

Public repo: never commit secrets, tokens, coordinates or VINs.
