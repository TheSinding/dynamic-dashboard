// @vitest-environment happy-dom
import type { LitElement } from 'lit';
import { afterEach, expect, test, vi } from 'vitest';
import * as C from './contract';
import { buildDashboard, type DashboardOptions } from './dashboard';
import './index';

const entities = {
  [C.KEY_HOUSE_CONTEXT]: 'sensor.house', [C.KEY_CAR_CONTEXT]: 'sensor.car', [C.KEY_LIGHTS_ON]: 'sensor.lights',
  [C.KEY_DOORS_OPEN]: 'sensor.doors', [C.KEY_MEDIA_ON]: 'sensor.media', [C.KEY_ALL_CLEAR]: 'binary_sensor.clear',
  [C.KEY_CAR_NEEDS_PLUG]: 'binary_sensor.needs_plug', [C.KEY_CAR_UNSECURED]: 'binary_sensor.unsecured',
  [C.KEY_CAR_PLUG_REMINDER]: 'binary_sensor.reminder', [C.KEY_DISMISS_CAR_PLUG_REMINDER]: 'button.dismiss',
  [C.KEY_BEDTIME_SNOOZE]: 'switch.snooze',
};
type States = Record<string, { state: string; attributes: Record<string, unknown> }>;
const state = (state: string, attributes = {}) => ({ state, attributes });

function mountPopup(options: DashboardOptions = {}) {
  const { sections } = buildDashboard(entities, options).views[0];
  const isPopup = ({ type }: { type: string }) => type === 'custom:dynamic-dashboard-popup';
  expect(sections.flatMap<{ type: string }>((section) => section.cards).filter(isPopup)).toHaveLength(1);
  const config = sections[0].cards.find(isPopup);
  expect(config).toBeDefined();
  expect(config).not.toHaveProperty('visibility');
  const card = document.createElement('dynamic-dashboard-popup') as LitElement & {
    setConfig(config: unknown): void;
    hass: { states: States; callService: ReturnType<typeof vi.fn> };
  };
  const callService = vi.fn().mockResolvedValue(undefined);
  card.setConfig(config);
  document.body.append(card);
  return {
    callService,
    async update(states: States) {
      card.hass = { states, callService };
      await card.updateComplete;
    },
    dialog: () => card.shadowRoot!.querySelector('dialog'),
    async cancel() {
      card.shadowRoot!.querySelector('dialog')!.dispatchEvent(new Event('cancel', { cancelable: true }));
      await Promise.resolve();
      await card.updateComplete;
    },
    async click(label: string, rowLabel?: string) {
      const row = rowLabel ? [...card.shadowRoot!.querySelectorAll('li')].find((item) => item.textContent?.includes(rowLabel)) : card.shadowRoot;
      const button = [...row?.querySelectorAll('button') ?? []].find((item) => item.textContent?.trim() === label);
      expect(button).toBeDefined();
      button!.click();
      await Promise.resolve();
      await card.updateComplete;
    },
  };
}

afterEach(() => document.body.replaceChildren());

test('strategy uses the permission-filtered entity IDs from the WebSocket response', async () => {
  const strategy = customElements.get('ll-strategy-dashboard-dynamic-dashboard') as unknown as {
    generate(config: { type: string }, hass: unknown): Promise<ReturnType<typeof buildDashboard>>;
  };
  const hass = {
    entities: {
      'sensor.unreadable': {
        [C.ATTR_ENTITY_ID]: 'sensor.unreadable', platform: C.DOMAIN, translation_key: C.KEY_HOUSE_CONTEXT,
      },
    },
    callWS: vi.fn().mockResolvedValue({ [C.WS_OPTIONS]: {}, [C.ATTR_ENTITIES]: { [C.KEY_HOUSE_CONTEXT]: 'sensor.readable' } }),
  };
  const dashboard = await strategy.generate({ type: 'custom:dynamic-dashboard' }, hass);
  expect(hass.callWS).toHaveBeenCalledWith({ type: C.WS_CONFIG });
  expect(dashboard.views[0].sections[0].cards[0]).toMatchObject({ entity: 'sensor.readable' });
});

test('opens bedtime on entry and closes without calling a service on exit', async () => {
  const popup = mountPopup();
  await popup.update({ [entities.house_context]: state('evening') });
  expect(popup.dialog()?.open).not.toBe(true);
  await popup.update({ [entities.house_context]: state('bedtime') });
  expect(popup.dialog()?.open).toBe(true);
  expect(popup.dialog()?.textContent).toContain('Bedtime');
  await popup.update({ [entities.house_context]: state('evening') });
  expect(popup.dialog()?.open).not.toBe(true);
  expect(popup.callService).not.toHaveBeenCalled();
});

test('bedtime takes precedence over a car-plug reminder until bedtime ends', async () => {
  const popup = mountPopup();
  const reminder = { [entities.car_plug_reminder]: state('on') };
  await popup.update({ ...reminder, [entities.house_context]: state('evening') });
  expect(popup.dialog()?.open).toBe(true);
  expect(popup.dialog()?.textContent).toContain('Plug in the car');
  await popup.update({ ...reminder, [entities.house_context]: state('bedtime') });
  expect(popup.dialog()?.open).toBe(true);
  expect(popup.dialog()?.textContent).toContain('Bedtime');
  expect(popup.dialog()?.textContent).not.toContain('Plug in the car');
  await popup.update({ ...reminder, [entities.house_context]: state('morning') });
  expect(popup.dialog()?.textContent).toContain('Plug in the car');
  await popup.update({ [entities.car_plug_reminder]: state('off') });
  expect(popup.dialog()?.open).not.toBe(true);
});

const bedtime = { [entities.house_context]: state('bedtime') };

test('Good night calls the composite service', async () => {
  const popup = mountPopup();
  await popup.update(bedtime);
  await popup.click('Good night');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.DOMAIN, C.SERVICE_GOOD_NIGHT, {});
});

test('Not yet closes during snooze and reopens at expiry with the bedtime override held', async () => {
  const popup = mountPopup();
  await popup.update(bedtime);
  await popup.click('Not yet');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.DOMAIN, C.SERVICE_SNOOZE, {});
  await popup.update({ ...bedtime, [entities.bedtime_snooze]: state('on'), [entities.car_plug_reminder]: state('on') });
  expect(popup.dialog()?.open).toBe(false);
  await popup.update({ ...bedtime, [entities.bedtime_snooze]: state('off') });
  expect(popup.dialog()?.open).toBe(true);
});

test.each(['close button', 'Escape'])('manual close via %s snoozes bedtime', async (method) => {
  const popup = mountPopup();
  await popup.update(bedtime);
  if (method === 'Escape') await popup.cancel();
  else await popup.click('Close');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.DOMAIN, C.SERVICE_SNOOZE, {});
  await popup.update({ ...bedtime, [entities.bedtime_snooze]: state('on') });
  expect(popup.dialog()?.open).toBe(false);
});

test('OK presses the configured reminder dismiss button', async () => {
  const popup = mountPopup();
  await popup.update({ [entities.car_plug_reminder]: state('on') });
  await popup.click('OK');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.HA_BUTTON, C.SERVICE_PRESS, { [C.ATTR_ENTITY_ID]: 'button.dismiss' });
});

test('only shows lights when the count is positive and Off calls lights_off', async () => {
  const popup = mountPopup();
  await popup.update({ ...bedtime, [entities.lights_on]: state('0') });
  expect(popup.dialog()?.textContent).not.toContain('Lights on');
  await popup.update({ ...bedtime, [entities.lights_on]: state('2') });
  await popup.click('Off', 'Lights on');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.DOMAIN, C.SERVICE_LIGHTS_OFF, {});
});

test('shows active media only and Off targets those media players', async () => {
  const popup = mountPopup();
  await popup.update({ ...bedtime, [entities.media_on]: state('unavailable') });
  expect(popup.dialog()?.textContent).not.toContain('Media on');
  await popup.update({ ...bedtime, [entities.media_on]: state('2', { [C.ATTR_ENTITIES]: ['media_player.tv', 'media_player.radio'] }) });
  await popup.click('Off', 'Media on');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.HA_MEDIA_PLAYER, C.SERVICE_TURN_OFF, {
    [C.ATTR_ENTITY_ID]: ['media_player.tv', 'media_player.radio'],
  });
});

test('lists open doors by friendly name with entity ID fallback, and shows all-clear when resolved', async () => {
  const popup = mountPopup();
  await popup.update({ ...bedtime, [entities.doors_open]: state('2', { [C.ATTR_ENTITIES]: ['binary_sensor.entry', 'binary_sensor.garage'] }),
    'binary_sensor.entry': state('on', { [C.ATTR_FRIENDLY_NAME]: 'Front door' }), [entities.all_clear]: state('off'),
  });
  expect(popup.dialog()?.textContent).toContain('Doors open: Front door, binary_sensor.garage');
  expect(popup.dialog()?.textContent).not.toContain('All good');
  await popup.update({ ...bedtime, [entities.doors_open]: state('0'), [entities.all_clear]: state('on') });
  expect(popup.dialog()?.textContent).not.toContain('Doors open');
  expect(popup.dialog()?.textContent).toContain('All good — sleep well');
});

const car = { [entities.car_context]: state('home', {
  [C.ATTR_BATTERY]: 34, [C.ATTR_LAST_SEEN]: new Date(2026, 11, 6, 21, 5).toISOString(),
}) };

test('shows the car plug row only when needed, with battery and last-seen time', async () => {
  const popup = mountPopup();
  await popup.update({ ...bedtime, ...car, [entities.car_needs_plug]: state('off') });
  expect(popup.dialog()?.textContent).not.toContain('Plug in the car');
  await popup.update({ ...bedtime, ...car, [entities.car_needs_plug]: state('on') });
  expect(popup.dialog()?.textContent).toContain('Plug in the car · 34% battery (as of 21:05)');
});

test('shows the unsecured-car row with last-seen time and Lock targets the configured lock', async () => {
  const popup = mountPopup({ [C.CONF_CAR_LOCK]: 'lock.renamed_car' });
  await popup.update({ ...bedtime, ...car, [entities.car_unsecured]: state('off') });
  expect(popup.dialog()?.textContent).not.toContain('Car unsecured');
  await popup.update({ ...bedtime, ...car, [entities.car_unsecured]: state('on') });
  expect(popup.dialog()?.textContent).toContain('Car unsecured (as of 21:05)');
  await popup.click('Lock', 'Car unsecured');
  expect(popup.callService).toHaveBeenCalledExactlyOnceWith(C.HA_LOCK, C.SERVICE_LOCK, { [C.ATTR_ENTITY_ID]: 'lock.renamed_car' });
});
