import { test, expect } from '@playwright/test';

test('Mobile authentication choices fit the viewport and label real/development SMS honestly', async ({ page }) => {
  await page.setViewportSize({width:390,height:844});
  await page.goto('/register');
  await page.getByLabel('User identifier').fill('mobile-layout-synthetic');
  await page.getByLabel('Master password',{exact:true}).fill('SyntheticMobileMaster!2026');
  await page.getByLabel('Confirm master password').fill('SyntheticMobileMaster!2026');
  await page.getByRole('button',{name:'Continue to device registration'}).click();
  for (const method of ['sms','both','passkey']) {
    await page.getByLabel('Choose Authentication Method').selectOption(method);
    if (method !== 'passkey') {
      await expect(page.getByText('DEVELOPMENT OTP MODE — backend terminal only; no SMS sent',{exact:true})).toBeVisible();
      await expect(page.getByLabel('Country Code')).toBeVisible();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  }
});
