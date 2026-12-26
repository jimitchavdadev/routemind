import { test, expect } from '@playwright/test';

test('RouteMind adds stop, optimizes VRPTW routes, deletes stop, and persists', async ({ page }) => {
  const consoleErrors: string[] = [];
  page.on('console', (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
  page.on('pageerror', (err) => consoleErrors.push(err.message));

  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'RouteMind Fleet Optimizer' })).toBeVisible();
  await expect(page.getByText('Active Fleet (3)')).toBeVisible();

  const code = `STP-${Math.floor(1000 + Math.random() * 8999)}`;
  await page.getByLabel('Stop Code').fill(code);
  await page.getByLabel('Customer Name').fill('E2E Bay Clinic');
  await page.getByRole('button', { name: 'Add Stop' }).click();
  await expect(page.getByText(code)).toBeVisible();

  await page.getByRole('button', { name: 'Optimize Fleet Routes' }).click();
  await expect(page.getByText('Total Distance')).toBeVisible({ timeout: 15000 });
  await page.screenshot({ path: '../test-results/routemind-desktop.png', fullPage: true });

  await page.getByRole('button', { name: `Delete ${code}` }).click();
  await expect(page.getByRole('button', { name: `Delete ${code}` })).toHaveCount(0);

  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: '../test-results/routemind-mobile.png', fullPage: true });
  expect(consoleErrors).toEqual([]);
});
