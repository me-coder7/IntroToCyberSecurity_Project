import { test, expect } from '@playwright/test';
import { randomUUID } from 'node:crypto';

test('Cancelled passkey request stays locked and retry uses a fresh verified ceremony', async ({ page, context }) => {
  const cdp = await context.newCDPSession(page);
  await cdp.send('WebAuthn.enable');
  await cdp.send('WebAuthn.addVirtualAuthenticator', { options: { protocol:'ctap2',ctap2Version:'ctap2_1',transport:'internal',hasResidentKey:true,hasUserVerification:true,isUserVerified:true,automaticPresenceSimulation:true,hasPrf:true } });
  const handle = 'retry-' + randomUUID(), mp = 'SyntheticPasskeyRetry!2026';
  await page.goto('/register'); await page.getByLabel('User identifier').fill(handle);
  await page.getByLabel('Master password', {exact:true}).fill(mp); await page.getByLabel('Confirm master password').fill(mp);
  await page.getByRole('button',{name:'Continue to device registration'}).click();
  await page.getByRole('button',{name:'Register device & test PRF'}).click();
  await expect(page.getByText('Supported (output observed)',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Generate & encrypt 256-bit R'}).click();
  await page.getByLabel('I saved this recovery key',{exact:false}).check(); await page.getByRole('button',{name:'Open accounts'}).click();
  await page.getByRole('button',{name:'Log out'}).click();
  await page.getByLabel('User identifier').fill(handle); await page.getByLabel('Master password',{exact:true}).fill(mp);
  const tickets = []; let completed = 0;
  page.on('response', async response => { if (response.url().endsWith('/api/login/start') && response.ok()) tickets.push((await response.json()).ticket); });
  page.on('request', request => { if (request.url().endsWith('/api/login/complete')) completed++; });
  await page.evaluate(() => {
    const get = navigator.credentials.get.bind(navigator.credentials); let cancelOnce = true;
    navigator.credentials.get = async options => {
      if (cancelOnce) { cancelOnce = false; throw new DOMException('Raw browser privacy URL must not be displayed', 'NotAllowedError'); }
      return get(options);
    };
  });
  await page.getByRole('button',{name:'Verify device & unlock'}).click();
  await expect(page.getByRole('alert')).toContainText('Passkey request was not completed');
  await expect(page.getByRole('alert')).not.toContainText('privacy URL');
  await expect(page.getByLabel('Unlock Using')).toHaveValue('passkey');
  await expect(page.getByText('Keep Bluetooth enabled', {exact:false})).toBeVisible();
  expect(completed).toBe(0);
  await page.getByRole('button',{name:'Verify device & unlock'}).click();
  await expect(page.getByRole('heading',{name:'Accounts',exact:true})).toBeVisible();
  expect(tickets.length).toBe(2);
  if (tickets[0] === tickets[1]) throw Error('Retry reused a ceremony (values suppressed)');
  expect(completed).toBe(1);
});
