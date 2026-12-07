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
    cards: [{ type: 'custom:dynamic-dashboard-header', entity: 'sensor.renamed_context' }],
  });
  const contextHeadings = [
    ['morning', 'Morning'], ['daytime', 'Daytime'], ['evening', 'Evening'],
    ['leaving', 'Leaving'], ['arriving', 'Arriving'], ['away', 'Away'], ['bedtime', 'Bedtime'],
  ];
  expect(sections).toEqual(contextHeadings.map(([state, heading]) => ({
    type: 'grid',
    visibility: [{ condition: 'state', entity: 'sensor.renamed_context', state }],
    cards: [{ type: 'heading', heading }],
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
