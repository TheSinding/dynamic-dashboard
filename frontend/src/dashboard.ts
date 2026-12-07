export type DashboardEntities = Readonly<Record<string, string | undefined>>;
export type DashboardOptions = {
  persons?: readonly string[];
  weather?: string;
  calendar?: string;
  car_battery?: string;
  car_range?: string;
  car_cable?: string;
  car_charging?: string;
  car_lock?: string;
  preheat?: string;
  lights?: readonly string[];
  media?: readonly string[];
  pv_sensors?: readonly string[];
};

export type DashboardRegistry = {
  entities?: Readonly<Record<string, { area_id?: string | null; device_id?: string | null } | undefined>>;
  devices?: Readonly<Record<string, { area_id?: string | null } | undefined>>;
  areas?: Readonly<Record<string, { name: string } | undefined>>;
};

// Keys shared with custom_components/dynamic_dashboard/const.py.
const KEY_HOUSE_CONTEXT = 'house_context';
const LIGHTS_OFF_ACTION = 'dynamic_dashboard.lights_off';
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
  const entity = entities[KEY_HOUSE_CONTEXT];
  const { car_context: car, lights_on, doors_open, all_clear } = entities;
  const { weather, calendar, car_battery, car_range, car_cable, preheat } = options;
  const pv = tiles(...options.pv_sensors ?? []);
  const lightIds = options.lights ?? [];
  const lights = lightCards(lightIds, registry);
  const allOff = lightIds.length ? [{
    ...touchButton, name: 'All off', icon: 'mdi:lightbulb-off-outline',
    tap_action: { action: 'perform-action', perform_action: LIGHTS_OFF_ACTION },
  }] : [];
  const carTiles = (...ids: (string | undefined)[]) => car ? tiles(...ids).map((tile) => ({
    ...tile, visibility: [stateIs(car, 'home')],
  })) : [];
  const content = {
    morning: [
      ...(weather ? [{ type: 'weather-forecast', entity: weather, forecast_type: 'daily' }] : []),
      ...tiles(calendar).map((tile) => ({ ...tile, state_content: 'message' })),
      ...carTiles(car_battery, car_range), ...tiles(preheat, lights_on),
    ],
    daytime: [...pv, ...carTiles(options.car_charging ?? car_cable), ...lights],
    evening: [...lights, ...tiles(...options.media ?? [])],
    leaving: [...tiles(lights_on), ...allOff, ...carTiles(car)],
    arriving: lightIds.length ? [{
      ...touchButton, name: 'Lights on', icon: 'mdi:lightbulb-on-outline',
      tap_action: { action: 'perform-action', perform_action: 'light.turn_on', target: { entity_id: [...lightIds] } },
      visibility: [stateIs('sun.sun', 'below_horizon')],
    }] : [],
    away: [...tiles(lights_on, doors_open), ...allOff, ...pv, ...carTiles(car)],
    bedtime: all_clear ? tiles(all_clear) : [{ type: 'markdown', content: 'Time to wind down.' }],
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
            persons: options.persons ?? [],
            ...(options.weather ? { weather: options.weather } : {}),
          }, ...(car ? [{
            type: 'custom:dynamic-dashboard-eta-banner',
            entity: car,
            visibility: [stateIs(car, 'heading_home')],
          }] : []), {
            type: 'custom:dynamic-dashboard-popup',
            entities,
            car_lock: options.car_lock,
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
