import * as C from './contract';

export type DashboardEntities = Readonly<Record<string, string | undefined>>;
export type DashboardOptions = {
  [C.CONF_PERSONS]?: readonly string[];
  [C.CONF_WEATHER]?: string;
  [C.CONF_CALENDAR]?: string;
  [C.CONF_CAR_BATTERY]?: string;
  [C.CONF_CAR_RANGE]?: string;
  [C.CONF_CAR_CABLE]?: string;
  [C.CONF_CAR_CHARGING]?: string;
  [C.CONF_CAR_LOCK]?: string;
  [C.CONF_PREHEAT]?: string;
  [C.CONF_LIGHTS]?: readonly string[];
  [C.CONF_MEDIA]?: readonly string[];
  [C.CONF_DOORS]?: readonly string[];
  [C.CONF_PV_SENSORS]?: readonly string[];
};

export type DashboardRegistry = {
  entities?: Readonly<Record<string, { area_id?: string | null; device_id?: string | null } | undefined>>;
  devices?: Readonly<Record<string, { area_id?: string | null } | undefined>>;
  areas?: Readonly<Record<string, { name: string } | undefined>>;
};

const headings = {
  morning: 'Morning',
  daytime: 'Daytime',
  evening: 'Evening',
  leaving: 'Heading out?',
  arriving: 'Welcome home',
  away: 'Away',
  bedtime: 'Bedtime',
};

const stateIs = (entity: string, state: string) => ({ condition: 'state', entity, state });

// A default sections row is 56px. Use two rows and the whole tile as the target.
const touchTile = { grid_options: { columns: 6, rows: 2 }, icon_tap_action: { action: 'none' } };
const touchButton = {
  type: 'button', grid_options: { columns: 12, rows: 2 }, hold_action: { action: 'none' },
};

function tiles(...ids: (string | undefined)[]) {
  return ids.filter((id): id is string => !!id).map((entity) => ({ type: 'tile', entity, ...touchTile }));
}

function lightCards(lights: readonly string[], registry: DashboardRegistry) {
  const groups = new Map<string | null, string[]>();
  for (const entity of lights) {
    const entry = registry.entities?.[entity];
    const area = entry?.area_id ?? (entry?.device_id ? registry.devices?.[entry.device_id]?.area_id : undefined);
    const key = area && registry.areas?.[area] ? area : null;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(entity);
  }
  return Array.from(groups).flatMap(([area, ids]) => [
    { type: 'heading', heading: (area ? registry.areas?.[area]?.name : undefined) ?? 'Unassigned lights' },
    ...tiles(...ids).map((tile) => ({
      ...tile, tap_action: { action: 'toggle' }, hold_action: { action: 'more-info' },
    })),
  ]);
}

export function buildDashboard(entities: DashboardEntities, options: DashboardOptions, registry: DashboardRegistry = {}) {
  const entity = entities[C.KEY_HOUSE_CONTEXT];
  const { [C.KEY_CAR_CONTEXT]: car, [C.KEY_LIGHTS_ON]: lightsOn, [C.KEY_DOORS_OPEN]: doorsOpen,
    [C.KEY_ALL_CLEAR]: allClear } = entities;
  const { [C.CONF_WEATHER]: weather, [C.CONF_CALENDAR]: calendar, [C.CONF_CAR_BATTERY]: battery,
    [C.CONF_CAR_RANGE]: range, [C.CONF_CAR_CABLE]: cable, [C.CONF_PREHEAT]: preheat } = options;
  const pv = tiles(...options[C.CONF_PV_SENSORS] ?? []);
  const lightIds = options[C.CONF_LIGHTS] ?? [];
  const lights = lightCards(lightIds, registry);
  const allOff = lightIds.length ? [{
    ...touchButton, name: 'All off', icon: 'mdi:lightbulb-off-outline',
    tap_action: { action: 'perform-action', perform_action: `${C.DOMAIN}.${C.SERVICE_LIGHTS_OFF}` },
  }] : [];
  const carTiles = (...ids: (string | undefined)[]) => car ? tiles(...ids).map((tile) => ({
    ...tile, visibility: [stateIs(car, 'home')],
  })) : [];
  const content = {
    morning: [
      ...(weather ? [{ type: 'weather-forecast', entity: weather, forecast_type: 'daily' }] : []),
      ...tiles(calendar).map((tile) => ({ ...tile, state_content: C.ATTR_CALENDAR_MESSAGE })),
      ...carTiles(battery, range), ...tiles(preheat, lightsOn),
    ],
    daytime: [...pv, ...carTiles(options[C.CONF_CAR_CHARGING] ?? cable), ...lights],
    evening: [...lights, ...tiles(...options[C.CONF_MEDIA] ?? [])],
    leaving: [...tiles(lightsOn), ...allOff, ...carTiles(car)],
    arriving: lightIds.length ? [{
      ...touchButton, name: 'Lights on', icon: 'mdi:lightbulb-on-outline',
      tap_action: { action: 'perform-action', perform_action: `${C.HA_LIGHT}.${C.SERVICE_TURN_ON}`, target: { [C.ATTR_ENTITY_ID]: [...lightIds] } },
      visibility: [stateIs(C.SUN_ENTITY_ID, 'below_horizon')],
    }] : [],
    away: [...tiles(lightsOn, doorsOpen), ...allOff, ...pv, ...carTiles(car)],
    bedtime: allClear ? tiles(allClear) : [{ type: 'markdown', content: 'Time to wind down.' }],
  };
  return {
    views: [{
      title: 'Hallway',
      path: 'hallway',
      type: 'sections',
      max_columns: 1,
      sections: !entity ? [{
        type: 'grid',
        cards: [{
          type: 'markdown',
          content: 'Set up the Dynamic Dashboard integration and enable its House context sensor.',
        }],
      }] : [
        {
          type: 'grid',
          cards: [{
            type: 'custom:dynamic-dashboard-header',
            entity,
            [C.CONF_PERSONS]: options[C.CONF_PERSONS] ?? [],
            ...(weather ? { [C.CONF_WEATHER]: weather } : {}),
          }, ...(car ? [{
            type: 'custom:dynamic-dashboard-eta-banner',
            entity: car,
            visibility: [stateIs(car, 'heading_home')],
          }] : []), {
            type: 'custom:dynamic-dashboard-popup',
            [C.ATTR_ENTITIES]: entities,
            [C.CONF_CAR_LOCK]: options[C.CONF_CAR_LOCK],
          }],
        },
        ...(Object.keys(headings) as (keyof typeof headings)[]).map((state) => ({
          type: 'grid',
          visibility: [stateIs(entity, state)],
          cards: [{ type: 'heading', heading: headings[state] }, ...content[state]],
        })),
      ],
    }],
  };
}
