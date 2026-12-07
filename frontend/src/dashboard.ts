export type DashboardEntities = Readonly<Record<string, string | undefined>>;
export type DashboardOptions = { weather?: string; persons?: readonly string[] };

// Keys shared with custom_components/dynamic_dashboard/const.py.
const KEY_HOUSE_CONTEXT = 'house_context';
const headings = {
  morning: 'Morning',
  daytime: 'Daytime',
  evening: 'Evening',
  leaving: 'Leaving',
  arriving: 'Arriving',
  away: 'Away',
  bedtime: 'Bedtime',
};

export function buildDashboard(entities: DashboardEntities, options: DashboardOptions) {
  const entity = entities[KEY_HOUSE_CONTEXT];
  const car = entities.car_context;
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
            visibility: [{ condition: 'state', entity: car, state: 'heading_home' }],
          }] : [])],
        },
        ...Object.entries(headings).map(([state, heading]) => ({
          type: 'grid',
          visibility: [{ condition: 'state', entity, state }],
          cards: [{ type: 'heading', heading }],
        })),
      ],
    }],
  };
}
