import { buildDashboard, type DashboardOptions, type DashboardRegistry } from './dashboard';

// Shared with custom_components/dynamic_dashboard/const.py.
const DOMAIN = 'dynamic_dashboard';
const WS_CONFIG = 'dynamic_dashboard/config';
const TYPE = 'dynamic-dashboard';
const TAG = `ll-strategy-dashboard-${TYPE}`;

type StrategyHass = DashboardRegistry & {
  entities: Record<string, {
    entity_id: string;
    platform?: string;
    translation_key?: string;
  } | undefined>;
  callWS<T>(message: { type: string }): Promise<T>;
};

class DynamicDashboardStrategy extends HTMLElement {
  static async generate(_config: { type: string }, hass: StrategyHass) {
    const entities = Object.fromEntries(Object.values(hass.entities).flatMap((entry) =>
      entry?.platform === DOMAIN && entry.translation_key
        ? [[entry.translation_key, entry.entity_id] as const]
        : [],
    ));

    try {
      const { options } = await hass.callWS<{ options?: DashboardOptions }>({ type: WS_CONFIG });
      return options ? buildDashboard(entities, options, hass) : buildDashboard({}, {});
    } catch (error) {
      console.warn('Could not load Dynamic Dashboard configuration', error);
      return buildDashboard({}, {});
    }
  }
}

if (!customElements.get(TAG)) customElements.define(TAG, DynamicDashboardStrategy);

const win = window as Window & { customStrategies?: {
  type: string;
  strategyType: string;
  name?: string;
  description?: string;
}[] };
const strategies = (win.customStrategies ??= []);
if (!strategies.some((strategy) => strategy.type === TYPE && strategy.strategyType === 'dashboard')) {
  strategies.push({
    type: TYPE,
    strategyType: 'dashboard',
    name: 'Dynamic dashboard',
    description: 'A hallway dashboard that adapts to your house context.',
  });
}
