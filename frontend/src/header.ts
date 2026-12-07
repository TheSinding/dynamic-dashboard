import { css, html, LitElement, nothing } from 'lit';
import { property, state } from 'lit/decorators.js';
import type { DashboardOptions } from './dashboard';

const TAG = 'dynamic-dashboard-header';
type HeaderConfig = DashboardOptions & { entity?: string };

type HeaderHass = {
  states: Record<string, {
    state: string;
    attributes: {
      friendly_name?: string;
      temperature?: number;
      temperature_unit?: string;
    };
  } | undefined>;
};

class DynamicDashboardHeader extends LitElement {
  @property({ attribute: false }) hass?: HeaderHass;
  @state() private config: HeaderConfig = {};
  @state() private now = new Date();
  private clock?: number;
  private static timeFormat = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' });
  private static dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'full' });

  static styles = css`
    ha-card { padding: 16px; }
    .clock { font-size: 2rem; font-weight: 600; }
    .details { display: flex; flex-wrap: wrap; gap: 8px; margin-block-start: 12px; }
    .chip {
      background: var(--secondary-background-color, #eee);
      border-radius: 1em;
      padding: 4px 10px;
    }
  `;

  static getStubConfig() { return {}; }

  setConfig(config: HeaderConfig) { this.config = config; }

  getCardSize() { return 2; }

  getGridOptions() { return { columns: 'full', rows: 'auto' } as const; }

  connectedCallback() {
    super.connectedCallback();
    this.now = new Date();
    this.clock = window.setInterval(() => { this.now = new Date(); }, 1000);
  }

  disconnectedCallback() {
    window.clearInterval(this.clock);
    super.disconnectedCallback();
  }

  render() {
    const states = this.hass?.states;
    const { entity, weather, persons } = this.config;
    const context = entity ? states?.[entity]?.state ?? 'unknown' : undefined;
    const weatherState = weather ? states?.[weather] : undefined;
    const temperature = weatherState?.attributes.temperature;
    const unit = weatherState?.attributes.temperature_unit ?? '';

    return html`<ha-card>
      <time class="clock" datetime=${this.now.toISOString()}>${DynamicDashboardHeader.timeFormat.format(this.now)}</time>
      <div>${DynamicDashboardHeader.dateFormat.format(this.now)}</div>
      <div class="details">
        ${context ? html`<span class="chip">House: ${context}</span>` : nothing}
        ${weather ? html`<span class="chip">Weather: ${weatherState?.state ?? 'unknown'}${
          temperature == null ? nothing : ` · ${temperature}${unit}`
        }</span>` : nothing}
        ${persons?.map((id) => {
          const person = states?.[id];
          return html`<span class="chip">${person?.attributes.friendly_name ?? id}: ${person?.state ?? 'unknown'}</span>`;
        })}
      </div>
    </ha-card>`;
  }
}

if (!customElements.get(TAG)) customElements.define(TAG, DynamicDashboardHeader);

const win = window as Window & { customCards?: { type: string; name: string; description?: string }[] };
const cards = (win.customCards ??= []);
if (!cards.some((card) => card.type === TAG)) {
  cards.push({ type: TAG, name: 'Dynamic Dashboard header', description: 'Clock, weather and presence.' });
}
