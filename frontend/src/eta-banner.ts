import { css, html, LitElement, nothing } from 'lit';
import { property, state } from 'lit/decorators.js';
import { ATTR_BATTERY, ATTR_DISTANCE_KM, ATTR_MINUTES_LEFT } from './contract';

const TAG = 'dynamic-dashboard-eta-banner';

class DynamicDashboardEtaBanner extends LitElement {
  @property({ attribute: false }) hass?: {
    states: Record<string, { attributes: Record<string, unknown> } | undefined>;
  };
  @state() private entity?: string;

  static styles = css`
    ha-card { padding: 16px; }
    strong { font-size: 1.25rem; }
    .metrics { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-block-start: 8px; }
    .metrics span { font-size: 1.5rem; }
  `;

  setConfig(config: { entity: string }) { this.entity = config.entity; }

  getGridOptions() { return { columns: 'full', rows: 'auto' } as const; }

  render() {
    const attributes = this.entity ? this.hass?.states[this.entity]?.attributes : undefined;
    if (!attributes) return nothing;
    const metrics = [
      [attributes[ATTR_MINUTES_LEFT], '', ' min'],
      [attributes[ATTR_DISTANCE_KM], '', ' km'],
      [attributes[ATTR_BATTERY], 'Battery ', '%'],
    ].flatMap(([value, prefix, unit]) =>
      typeof value === 'number' && Number.isFinite(value) ? [`${prefix}${value}${unit}`] : [],
    );
    if (!metrics.length) return nothing;
    return html`<ha-card>
      <strong>Car heading home</strong>
      <div class="metrics">${metrics.map((metric) => html`<span>${metric}</span>`)}</div>
    </ha-card>`;
  }
}

if (!customElements.get(TAG)) customElements.define(TAG, DynamicDashboardEtaBanner);
