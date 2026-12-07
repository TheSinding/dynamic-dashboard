import { ATTR_ENTITIES, WS_CONFIG, WS_OPTIONS } from './contract';
import { buildDashboard, type DashboardEntities, type DashboardOptions, type DashboardRegistry } from './dashboard';
const TYPE = 'dynamic-dashboard';
const TAG = `ll-strategy-dashboard-${TYPE}`;

type StrategyHass = DashboardRegistry & {
  callWS<T>(message: { type: string }): Promise<T>;
};

class DynamicDashboardStrategy extends HTMLElement {
  static async generate(_config: { type: string }, hass: StrategyHass) {
    try {
      const { [WS_OPTIONS]: options, [ATTR_ENTITIES]: entities } = await hass.callWS<{
        [WS_OPTIONS]?: DashboardOptions;
        [ATTR_ENTITIES]?: DashboardEntities;
      }>({ type: WS_CONFIG });
      return options && entities ? buildDashboard(entities, options, hass) : buildDashboard({}, {});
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
