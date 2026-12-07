import { css, html, LitElement, nothing } from 'lit';
import { property, query, state } from 'lit/decorators.js';
import type { DashboardEntities } from './dashboard';

const TAG = 'dynamic-dashboard-popup';
const clock = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
type PopupConfig = { entities: DashboardEntities; car_lock?: string };
type Hass = {
  states: Record<string, { state: string; attributes: Record<string, unknown> } | undefined>;
  callService(domain: string, service: string, data: Record<string, unknown>): Promise<unknown>;
};

class DynamicDashboardPopup extends LitElement {
  @property({ attribute: false }) hass?: Hass;
  @state() private config?: PopupConfig;
  @state() private pending = false;
  @state() private failed = false;
  @state() private bedtimeDismissed = false;
  @query('dialog') private dialog?: HTMLDialogElement;

  static styles = css`
    :host { display: block; }
    dialog {
      box-sizing: border-box;
      inset: 0;
      margin: 0;
      border: 0;
      padding: clamp(16px, 4vw, 40px);
      inline-size: 100%;
      block-size: 100%;
      max-inline-size: none;
      max-block-size: none;
      background: var(--primary-background-color, #fff);
      color: var(--primary-text-color, #222);
      font: inherit;
      font-size: 1.25rem;
    }
    .content { max-inline-size: 36rem; margin-inline: auto; }
    header, li, footer { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
    header, li { justify-content: space-between; }
    ul { list-style: none; padding: 0; }
    li { padding-block: 12px; border-block-end: 1px solid var(--divider-color, #ccc); }
    footer > button { flex: 1; }
    .primary { background: var(--primary-color, #246299); color: var(--text-primary-color, #fff); }
    button {
      min-block-size: 64px;
      min-inline-size: 64px;
      padding-inline: 16px;
      border: 1px solid currentColor;
      border-radius: 12px;
      background: var(--card-background-color, #fff);
      color: inherit;
      font: inherit;
      cursor: pointer;
    }
  `;

  setConfig(config: PopupConfig) { this.config = config; }

  getGridOptions() { return { columns: 1, rows: 'auto' } as const; }

  connectedCallback() {
    super.connectedCallback();
    this.requestUpdate();
  }

  disconnectedCallback() {
    this.dialog?.close();
    super.disconnectedCallback();
  }

  private entityId(key: string) { return this.config?.entities[key]; }

  private entityState(key: string) {
    const id = this.entityId(key);
    return id ? this.hass?.states[id] : undefined;
  }

  private get mode() {
    if (this.entityState('house_context')?.state === 'bedtime') return 'bedtime';
    if (this.entityId('dismiss_car_plug_reminder') && this.entityState('car_plug_reminder')?.state === 'on') {
      return 'car-plug';
    }
  }

  protected updated() {
    if (!this.dialog) return;
    const mode = this.mode;
    if (mode !== 'bedtime') this.bedtimeDismissed = false;
    if (this.isConnected && mode && !this.bedtimeDismissed) {
      if (!this.dialog.open) this.dialog.showModal();
    } else if (this.dialog.open) {
      this.dialog.close();
    }
  }

  private async call(domain: string, service: string, data = {}) {
    if (!this.hass || this.pending) return false;
    this.pending = true;
    this.failed = false;
    try {
      await this.hass.callService(domain, service, data);
      return true;
    } catch {
      this.failed = true;
      return false;
    } finally {
      this.pending = false;
    }
  }

  private async snooze() {
    if (this.mode === 'bedtime' && await this.call('dynamic_dashboard', 'snooze')) {
      // A forced bedtime override can keep the context unchanged after snoozing.
      this.bedtimeDismissed = this.mode === 'bedtime';
    }
  }

  private count(key: string) { return Number(this.entityState(key)?.state) || 0; }

  private action(label: string, domain: string, service: string, data: Record<string, unknown> = {}) {
    return html`<button ?disabled=${this.pending} @click=${() => this.call(domain, service, data)}>${label}</button>`;
  }

  private list(key: string, attribute: string) {
    const value = this.entityState(key)?.attributes[attribute];
    return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
  }

  private get carDetails() {
    const { battery, last_seen } = this.entityState('car_context')?.attributes ?? {};
    const seen = typeof last_seen === 'string' ? Date.parse(last_seen) : NaN;
    return {
      battery: typeof battery === 'number' && Number.isFinite(battery) ? ` · ${battery}% battery` : '',
      asOf: Number.isFinite(seen) ? ` (as of ${clock.format(seen)})` : '',
    };
  }

  private checklist() {
    const { battery, asOf } = this.carDetails;
    const lock = this.config?.car_lock;
    const lights = this.count('lights_on');
    const doors = this.count('doors_open');
    const doorNames = this.list('doors_open', 'entities').map((id) => this.hass?.states[id]?.attributes.friendly_name ?? id);
    const media = this.count('media_on');
    const players = this.list('media_on', 'entities').filter((id) => id.startsWith('media_player.'));
    return html`<ul>
      ${lights > 0 ? html`<li><span>Lights on: ${lights}</span>${this.action('Off', 'dynamic_dashboard', 'lights_off')}</li>` : nothing}
      ${this.entityState('car_needs_plug')?.state === 'on' ? html`<li>Plug in the car${battery}${asOf}</li>` : nothing}
      ${this.entityState('car_unsecured')?.state === 'on' ? html`<li>
        <span>Car unsecured${asOf}</span>
        ${lock ? this.action('Lock', 'lock', 'lock', { entity_id: lock }) : nothing}
      </li>` : nothing}
      ${doors > 0 ? html`<li>Doors open: ${doorNames.join(', ') || doors}</li>` : nothing}
      ${media > 0 ? html`<li><span>Media on: ${media}</span>
        ${players.length ? this.action('Off', 'media_player', 'turn_off', { entity_id: players }) : nothing}
      </li>` : nothing}
    </ul>`;
  }

  private cancel(event: Event) {
    event.preventDefault();
    void this.snooze();
  }

  render() {
    const bedtime = this.mode === 'bedtime';
    const dismiss = this.entityId('dismiss_car_plug_reminder');
    const { battery, asOf } = this.carDetails;
    return html`<dialog aria-labelledby="popup-title" @cancel=${this.cancel}>
      <div class="content">
        <header>
          <h1 id="popup-title" tabindex="-1" autofocus>${bedtime ? 'Bedtime' : 'Plug in the car'}</h1>
          ${bedtime ? html`<button ?disabled=${this.pending} @click=${this.snooze}>Close</button>` : nothing}
        </header>
        ${bedtime ? html`
          ${this.checklist()}
          ${this.entityState('all_clear')?.state === 'on' ? html`<p>All good — sleep well</p>` : nothing}
          <footer>
            <button class="primary" ?disabled=${this.pending}
              @click=${() => this.call('dynamic_dashboard', 'good_night')}>Good night</button>
            <button ?disabled=${this.pending} @click=${this.snooze}>Not yet</button>
          </footer>
        ` : dismiss ? html`
          <p>Remember to plug in the car${battery}${asOf}.</p>
          <footer>${this.action('OK', 'button', 'press', { entity_id: dismiss })}</footer>
        ` : nothing}
        ${this.failed ? html`<p role="alert">Action failed. Please try again.</p>` : nothing}
      </div>
    </dialog>`;
  }
}

if (!customElements.get(TAG)) customElements.define(TAG, DynamicDashboardPopup);
