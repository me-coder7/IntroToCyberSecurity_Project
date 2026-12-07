import { test, expect } from '@playwright/test';
import { randomUUID } from 'node:crypto';

test('Redesigned vault: real search/filter/edit/delete, research evidence and mobile drawer', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', { value: { writeText: async value => { window.__copied = value; } }, configurable: true }));
  await page.goto('/register');
  await page.getByLabel('User identifier').fill('design-' + randomUUID());
  await page.getByLabel('Master password', { exact: true }).fill('SyntheticDesignMaster!2026');
  await page.getByLabel('Confirm master password').fill('SyntheticDesignMaster!2026');
  await page.getByRole('button', { name: 'Continue to device registration' }).click();
  await page.getByLabel('Device mode').selectOption('compatibility');
  await page.getByLabel('I saved the development device key', { exact: false }).check();
  await page.getByRole('button', { name: 'Generate & encrypt 256-bit R' }).click();
  await page.getByLabel('I saved this recovery key', { exact: false }).check();
  await page.getByRole('button', { name: 'Open accounts' }).click();
  async function add(name, user, domain, symbols) {
    await page.getByRole('link', { name: 'New account', exact: true }).click();
    await page.getByLabel('Display name', { exact: true }).fill(name);
    await page.getByLabel('Website user ID', { exact: true }).fill(user);
    await page.getByLabel('Domain', { exact: true }).fill(domain);
    await page.getByLabel('Symbols', { exact: true }).setChecked(symbols);
    await page.getByRole('button', { name: 'Add account', exact: true }).click();
    await expect(page.getByRole('dialog')).toHaveCount(0);
  }
  await add('GitHub', 'alice-test', 'github.example', true);
  await add('Mail', 'bob-test', 'mail.example', false);
  await expect(page.locator('.summary-card').filter({ hasText: 'Saved accounts' }).locator('strong')).toHaveText('2');
  await expect(page.locator('.account-table tbody tr')).toHaveCount(2);
  await expect(page.locator('.account-table')).not.toContainText('{e.');
  await expect(page.locator('.account-table')).not.toContainText('Not recorded');
  const search = page.getByRole('textbox', { name: 'Search accounts' });
  for (const query of ['GITHUB', 'alice-test', 'github.example']) {
    await search.fill(query); await expect(page.locator('.account-table tbody tr')).toHaveCount(1);
    await expect(page.locator('.account-table')).toContainText('GitHub');
  }
  await search.fill('no-such-account'); await expect(page.getByRole('heading', { name: 'No accounts match "no-such-account"' })).toBeVisible();
  await page.getByRole('button', { name: 'Clear search' }).click();
  const filter = page.getByRole('combobox', { name: 'Filter accounts' });
  await filter.selectOption('symbols'); await expect(page.locator('.account-table tbody tr')).toHaveCount(1); await expect(page.locator('.account-table')).toContainText('GitHub');
  await filter.selectOption('no-symbols'); await expect(page.locator('.account-table')).toContainText('Mail');
  await filter.selectOption('revised'); await expect(page.getByRole('heading', { name: 'No accounts match this filter' })).toBeVisible();
  await filter.selectOption('az'); await expect(page.locator('.account-table tbody tr').first()).toContainText('GitHub');
  await page.getByRole('button', { name: 'Edit Mail', exact: true }).click();
  await page.getByLabel('Edit username', { exact: true }).fill('updated-test-user');
  await page.getByRole('button', { name: 'Save metadata' }).click();
  await expect(page.locator('.account-table')).toContainText('updated-test-user');
  await page.getByRole('button', { name: 'Delete Mail', exact: true }).click();
  await page.getByRole('button', { name: 'Cancel', exact: true }).click();
  await expect(page.locator('.account-table tbody tr')).toHaveCount(2);
  await page.getByRole('button', { name: 'Delete Mail', exact: true }).click();
  await page.keyboard.press('Escape'); await expect(page.locator('.account-table tbody tr')).toHaveCount(2);
  await page.getByRole('button', { name: 'Delete Mail', exact: true }).click();
  await page.getByRole('button', { name: 'Delete account', exact: true }).click();
  await expect(page.locator('.account-table tbody tr')).toHaveCount(1);
  await page.getByRole('button', { name: 'Generate password', exact: true }).click();
  await page.getByRole('button', { name: 'Copy password', exact: true }).click();
  if (!(await page.evaluate(() => typeof window.__copied === 'string' && window.__copied.length === 20))) throw Error('Password clipboard check failed (value suppressed)');
  await page.getByRole('button', { name: 'Show', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Generated password' })).toBeVisible();
  await page.getByRole('button', { name: 'Hide', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Generated password' })).toHaveCount(0);
  await page.evaluate(() => scrollTo(0, 0));
  await page.screenshot({ path: '../research/ui-vault-desktop.png', fullPage: true });
  await page.getByRole('link', { name: 'Review', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Development key', exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Benchmarks', exact: true }).click();
  await expect(page.locator('.summary-card').filter({ hasText: 'Measured observations' }).locator('strong')).toHaveText('720');
  await expect(page.locator('.benchmark-figure')).toHaveCount(5);
  for (const image of await page.locator('.benchmark-figure img').all()) expect((await page.request.get(await image.getAttribute('src'))).ok()).toBe(true);
  await page.getByRole('link', { name: 'Comparison', exact: true }).click();
  await expect(page.getByRole('table')).toContainText('Random AccountID');
  await page.getByRole('link', { name: 'Crypto Trace', exact: true }).click();
  await expect(page.getByText('MATCH ✓', { exact: true })).toBeVisible();
  for (const width of [1024, 768, 390]) {
    await page.setViewportSize({ width, height: 900 });
    if (width < 960) { await page.getByRole('button', { name: 'Open navigation' }).click(); await page.getByRole('dialog', { name: 'Navigation' }).getByRole('link', { name: 'Vault', exact: true }).click(); }
    else await page.getByRole('link', { name: 'Vault', exact: true }).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  }
  await page.screenshot({ path: '../research/ui-vault-mobile.png', fullPage: true });
  expect(errors).toEqual([]);
});
