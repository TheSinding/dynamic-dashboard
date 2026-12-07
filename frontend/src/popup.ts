import { css, html, LitElement, nothing } from 'lit';
import { property, query, state } from 'lit/decorators.js';
import * as C from './contract';
import type { DashboardEntities } from './dashboard';

const TAG = 'dynamic-dashboard-popup';
const clock = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
type PopupConfig = { [C.ATTR_ENTITIES]: DashboardEntities; [C.CONF_CAR_LOCK]?: string };
type Hass = {
  states: Record<string, { state: string; attributes: Record<string, unknown> } | undefined>;
  callService(domain: string, service: string, data: Record<string, unknown>): Promise<unknown>;
};

class DynamicDashboardPopup extends LitElement {
  @property({ attribute: false }) hass?: Hass;
  @state() private config?: PopupConfig;
  @state() private pending = false;
  @state() private failed = false;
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

  private entityId(key: string) { return this.config?.[C.ATTR_ENTITIES][key]; }

  private entityState(key: string) {
    const id = this.entityId(key);
    return id ? this.hass?.states[id] : undefined;
  }

  private get mode() {
    if (this.entityState(C.KEY_HOUSE_CONTEXT)?.state === 'bedtime') return 'bedtime';
    if (this.entityId(C.KEY_DISMISS_CAR_PLUG_REMINDER) && this.entityState(C.KEY_CAR_PLUG_REMINDER)?.state === 'on') {
      return 'car-plug';
    }
  }

  protected updated() {
    if (!this.dialog) return;
    const mode = this.mode;
    const snoozed = mode === 'bedtime' && this.entityState(C.KEY_BEDTIME_SNOOZE)?.state === 'on';
    if (this.isConnected && mode && !snoozed) {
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
    if (this.mode === 'bedtime') await this.call(C.DOMAIN, C.SERVICE_SNOOZE);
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
    const { [C.ATTR_BATTERY]: battery, [C.ATTR_LAST_SEEN]: lastSeen } = this.entityState(C.KEY_CAR_CONTEXT)?.attributes ?? {};
    const seen = typeof lastSeen === 'string' ? Date.parse(lastSeen) : NaN;
    return {
      battery: typeof battery === 'number' && Number.isFinite(battery) ? ` · ${battery}% battery` : '',
      asOf: Number.isFinite(seen) ? ` (as of ${clock.format(seen)})` : '',
    };
  }

  private checklist() {
    const { battery, asOf } = this.carDetails;
    const lock = this.config?.[C.CONF_CAR_LOCK];
    const lights = this.count(C.KEY_LIGHTS_ON);
    const doors = this.count(C.KEY_DOORS_OPEN);
    const doorNames = this.list(C.KEY_DOORS_OPEN, C.ATTR_ENTITIES)
      .map((id) => this.hass?.states[id]?.attributes[C.ATTR_FRIENDLY_NAME] ?? id);
    const media = this.count(C.KEY_MEDIA_ON);
    const players = this.list(C.KEY_MEDIA_ON, C.ATTR_ENTITIES).filter((id) => id.startsWith(`${C.HA_MEDIA_PLAYER}.`));
    return html`<ul>
      ${lights > 0 ? html`<li><span>Lights on: ${lights}</span>${this.action('Off', C.DOMAIN, C.SERVICE_LIGHTS_OFF)}</li>` : nothing}
      ${this.entityState(C.KEY_CAR_NEEDS_PLUG)?.state === 'on' ? html`<li>Plug in the car${battery}${asOf}</li>` : nothing}
      ${this.entityState(C.KEY_CAR_UNSECURED)?.state === 'on' ? html`<li>
        <span>Car unsecured${asOf}</span>
        ${lock ? this.action('Lock', C.HA_LOCK, C.SERVICE_LOCK, { [C.ATTR_ENTITY_ID]: lock }) : nothing}
      </li>` : nothing}
      ${doors > 0 ? html`<li>Doors open: ${doorNames.join(', ') || doors}</li>` : nothing}
      ${media > 0 ? html`<li><span>Media on: ${media}</span>
        ${players.length ? this.action('Off', C.HA_MEDIA_PLAYER, C.SERVICE_TURN_OFF, { [C.ATTR_ENTITY_ID]: players }) : nothing}
      </li>` : nothing}
    </ul>`;
  }

  private cancel(event: Event) {
    event.preventDefault();
    void this.snooze();
  }

  render() {
    const bedtime = this.mode === 'bedtime';
    const dismiss = this.entityId(C.KEY_DISMISS_CAR_PLUG_REMINDER);
    const { battery, asOf } = this.carDetails;
    return html`<dialog aria-labelledby="popup-title" @cancel=${this.cancel}>
      <div class="content">
        <header>
          <h1 id="popup-title" tabindex="-1" autofocus>${bedtime ? 'Bedtime' : 'Plug in the car'}</h1>
          ${bedtime ? html`<button ?disabled=${this.pending} @click=${this.snooze}>Close</button>` : nothing}
        </header>
        ${bedtime ? html`
          ${this.checklist()}
          ${this.entityState(C.KEY_ALL_CLEAR)?.state === 'on' ? html`<p>All good — sleep well</p>` : nothing}
          <footer>
            <button class="primary" ?disabled=${this.pending}
              @click=${() => this.call(C.DOMAIN, C.SERVICE_GOOD_NIGHT)}>Good night</button>
            <button ?disabled=${this.pending} @click=${this.snooze}>Not yet</button>
          </footer>
        ` : dismiss ? html`
          <p>Remember to plug in the car${battery}${asOf}.</p>
          <footer>${this.action('OK', C.HA_BUTTON, C.SERVICE_PRESS, { [C.ATTR_ENTITY_ID]: dismiss })}</footer>
        ` : nothing}
        ${this.failed ? html`<p role="alert">Action failed. Please try again.</p>` : nothing}
      </div>
    </dialog>`;
  }
}

if (!customElements.get(TAG)) customElements.define(TAG, DynamicDashboardPopup);
