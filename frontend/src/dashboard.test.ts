import { expect, test } from 'vitest';
import { buildDashboard } from './dashboard';

const entities = { house_context: 'sensor.renamed_context' };

test('shows one section per context, gated by the resolved house context entity', () => {
  const { views } = buildDashboard(entities, {});
  expect(views).toHaveLength(1);
  expect(views[0]).toMatchObject({ type: 'sections', max_columns: 1 });
  const [header, ...sections] = views[0].sections;
  expect(header).toMatchObject({
    type: 'grid',
    cards: expect.arrayContaining([expect.objectContaining({
      type: 'custom:dynamic-dashboard-header', entity: 'sensor.renamed_context',
    })]),
  });
  const contextHeadings = [
    ['morning', 'Morning'], ['daytime', 'Daytime'], ['evening', 'Evening'],
    ['leaving', 'Heading out?'], ['arriving', 'Welcome home'], ['away', 'Away'], ['bedtime', 'Bedtime'],
  ];
  expect(sections).toMatchObject(contextHeadings.map(([state, heading]) => ({
    type: 'grid',
    visibility: [{ condition: 'state', entity: 'sensor.renamed_context', state }],
    cards: expect.arrayContaining([expect.objectContaining({ type: 'heading', heading })]),
  })));
});

test('shows the ETA banner across house contexts only when the car is heading home', () => {
  const car = 'sensor.renamed_car_context';
  const [header] = buildDashboard({ ...entities, car_context: car }, {}).views[0].sections;
  expect(header).not.toHaveProperty('visibility');
  expect(header.cards).toContainEqual(expect.objectContaining({
    type: 'custom:dynamic-dashboard-eta-banner',
    entity: car,
    visibility: [{ condition: 'state', entity: car, state: 'heading_home' }],
  }));
  expect(buildDashboard(entities, {}).views[0].sections[0].cards)
    .not.toContainEqual(expect.objectContaining({ type: 'custom:dynamic-dashboard-eta-banner' }));
});

const fullEntities = {
  ...entities,
  car_context: 'sensor.car_context',
  lights_on: 'sensor.lights_on',
  doors_open: 'sensor.doors_open',
  all_clear: 'binary_sensor.all_clear',
};
const fullOptions = {
  weather: 'weather.home',
  calendar: 'calendar.family',
  car_battery: 'sensor.battery',
  car_range: 'sensor.range',
  car_cable: 'binary_sensor.cable',
  preheat: 'sensor.preheat',
  lights: ['light.hall', 'light.desk'],
  media: ['media_player.tv'],
  pv_sensors: ['sensor.solar'],
};

function contextCards(...args: Parameters<typeof buildDashboard>) {
  const [, ...sections] = buildDashboard(...args).views[0].sections;
  return Object.fromEntries(sections.flatMap((section) => 'visibility' in section
    ? [[section.visibility[0].state, section.cards] as const] : []));
}

test('fills each context with its configured information and controls', () => {
  const sections = contextCards(fullEntities, fullOptions);
  const content = Object.fromEntries(Object.entries(sections).map(([context, cards]) => [context,
    cards.flatMap((card) => {
      if (['tile', 'weather-forecast'].includes(card.type) && 'entity' in card && card.entity) return [card.entity];
      return [];
    }).sort(),
  ]));
  expect(content).toEqual({
    morning: ['calendar.family', 'sensor.battery', 'sensor.lights_on', 'sensor.preheat', 'sensor.range', 'weather.home'],
    daytime: ['binary_sensor.cable', 'light.desk', 'light.hall', 'sensor.solar'],
    evening: ['light.desk', 'light.hall', 'media_player.tv'],
    leaving: ['sensor.car_context', 'sensor.lights_on'],
    arriving: [],
    away: ['sensor.car_context', 'sensor.doors_open', 'sensor.lights_on', 'sensor.solar'],
    bedtime: ['binary_sensor.all_clear'],
  });
  expect(sections.leaving).toContainEqual(expect.objectContaining({ type: 'heading', heading: 'Heading out?' }));
  expect(sections.arriving).toContainEqual(expect.objectContaining({ type: 'heading', heading: 'Welcome home' }));
});

test('shows the next calendar event in a large tile, without calendar navigation', () => {
  const { morning } = contextCards(fullEntities, fullOptions);
  expect(morning).toContainEqual(expect.objectContaining({
    type: 'tile', entity: 'calendar.family', state_content: 'message',
    grid_options: { columns: 6, rows: 2 },
    icon_tap_action: { action: 'none' },
  }));
  expect(morning).not.toContainEqual(expect.objectContaining({ type: 'calendar' }));
});

test('daytime shows charging instead of cable when configured, only at home', () => {
  const { daytime } = contextCards(fullEntities, { ...fullOptions, car_charging: 'sensor.charging' });
  expect(daytime).toContainEqual(expect.objectContaining({
    type: 'tile', entity: 'sensor.charging',
    visibility: [{ condition: 'state', entity: 'sensor.car_context', state: 'home' }],
  }));
  expect(daytime).not.toContainEqual(expect.objectContaining({ entity: 'binary_sensor.cable' }));
});

test('uses positive home visibility on every car tile', () => {
  const sections = contextCards(fullEntities, fullOptions);
  const carIds = ['sensor.car_context', 'sensor.battery', 'sensor.range', 'binary_sensor.cable'];
  const carTiles = Object.values(sections).flat().filter((card) =>
    'entity' in card && card.entity && carIds.includes(card.entity),
  );
  expect(carTiles).toHaveLength(5);
  for (const card of carTiles) {
    expect(card).toMatchObject({
      visibility: [{ condition: 'state', entity: 'sensor.car_context', state: 'home' }],
    });
  }
});

test('groups configured lights by area in daytime and evening, including unassigned lights', () => {
  const sections = contextCards(fullEntities, {
    lights: ['light.hall', 'light.desk', 'light.pendant', 'light.lamp'],
  }, {
    entities: {
      'light.hall': { area_id: 'hall', device_id: 'office_device' },
      'light.desk': { device_id: 'office_device' },
      'light.pendant': { area_id: 'hall' },
    },
    devices: { office_device: { area_id: 'office' } },
    areas: { hall: { name: 'Hallway' }, office: { name: 'Home office' } },
  });
  for (const context of ['daytime', 'evening']) {
    expect(sections[context].slice(1).map((card) =>
      card.type === 'heading' && 'heading' in card ? card.heading : 'entity' in card ? card.entity : undefined,
    )).toEqual(['Hallway', 'light.hall', 'light.pendant', 'Home office', 'light.desk', 'Unassigned lights', 'light.lamp']);
  }
});

test('offers large All off buttons that call the dashboard service, and turns on only configured lights after sunset', () => {
  const sections = contextCards(fullEntities, fullOptions);
  for (const context of ['leaving', 'away']) {
    expect(sections[context]).toContainEqual(expect.objectContaining({
      type: 'button', name: 'All off', grid_options: { columns: 12, rows: 2 },
      tap_action: { action: 'perform-action', perform_action: 'dynamic_dashboard.lights_off' },
    }));
  }
  expect(sections.arriving).toContainEqual(expect.objectContaining({
    type: 'button', name: 'Lights on', grid_options: { columns: 12, rows: 2 },
    tap_action: {
      action: 'perform-action', perform_action: 'light.turn_on',
      target: { entity_id: ['light.hall', 'light.desk'] },
    },
    visibility: [{ condition: 'state', entity: 'sun.sun', state: 'below_horizon' }],
  }));
});

test('keeps core checks but omits optional content with a minimal configuration', () => {
  const { car_context, ...minimal } = fullEntities;
  const sections = contextCards(minimal, {});
  const tiles = Object.fromEntries(Object.entries(sections).map(([context, cards]) => [context,
    cards.flatMap((card) => card.type === 'tile' && 'entity' in card ? [card.entity] : []),
  ]));
  expect(tiles).toEqual({
    morning: ['sensor.lights_on'], daytime: [], evening: [], leaving: ['sensor.lights_on'],
    arriving: [], away: ['sensor.lights_on', 'sensor.doors_open'], bedtime: ['binary_sensor.all_clear'],
  });
  expect(Object.values(sections).flat()).not.toContainEqual(expect.objectContaining({
    type: expect.stringMatching(/^(weather-forecast|calendar|button)$/),
  }));
});

test('shows only a setup hint if the house context entity is missing', () => {
  const { views } = buildDashboard({ car_context: 'sensor.car' }, {});
  expect(views[0].sections).toEqual([{
    type: 'grid',
    cards: [{ type: 'markdown', content: expect.stringMatching(/set up.*dynamic dashboard/i) }],
  }]);
});

test('passes weather to the header only when configured', () => {
  const persons = ['person.alex', 'person.jamie'];
  const withoutWeather = buildDashboard(entities, { persons });
  expect(withoutWeather.views[0].sections[0].cards[0]).toMatchObject({ persons });
  expect(withoutWeather.views[0].sections[0].cards[0]).not.toHaveProperty('weather');

  const withWeather = buildDashboard(entities, { persons, weather: 'weather.home' });
  expect(withWeather.views[0].sections[0].cards[0]).toMatchObject({ weather: 'weather.home', persons });
});
