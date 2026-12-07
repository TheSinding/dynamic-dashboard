// @vitest-environment happy-dom
import { expect, test } from 'vitest';
import type { LitElement } from 'lit';
import './eta-banner';

async function renderBanner(attributes: Record<string, unknown>) {
  const banner = document.createElement('dynamic-dashboard-eta-banner') as LitElement & {
    setConfig(config: { entity: string }): void;
    hass: { states: Record<string, { state: string; attributes: Record<string, unknown> }> };
  };
  const entity = 'sensor.renamed_car_context';
  banner.setConfig({ entity });
  banner.hass = { states: { [entity]: { state: 'heading_home', attributes } } };
  document.body.append(banner);
  await banner.updateComplete;
  const text = banner.shadowRoot?.querySelector('ha-card')?.textContent;
  banner.remove();
  return text;
}

test('shows arrival minutes, distance and battery from the car context', async () => {
  const text = await renderBanner({ minutes_left: 0, distance_km: 12.5, battery: 44 });
  expect(text).toContain('0 min');
  expect(text).toContain('12.5 km');
  expect(text).toContain('44%');
});

test('omits missing metrics and shows no banner when all metrics are missing', async () => {
  expect(await renderBanner({})).toBeUndefined();
  const text = await renderBanner({ minutes_left: 2, distance_km: null });
  expect(text).toContain('2 min');
  expect(text).not.toMatch(/km|Battery|%/);
});
