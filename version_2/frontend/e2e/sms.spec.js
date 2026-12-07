import { test, expect } from '@playwright/test';
import { spawn } from 'node:child_process';
import net from 'node:net';
import path from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';

let child, endpoint, codes = [], partial = '';
test.setTimeout(180000);
test.beforeAll(async () => {
  const listener = net.createServer(); await new Promise(resolve => listener.listen(0, '127.0.0.1', resolve));
  const port = listener.address().port; await new Promise(resolve => listener.close(resolve));
  endpoint = `http://127.0.0.1:${port}`;
  child = spawn('python', ['-u', '../backend/tests/sms_browser_server.py', String(port)], { env: { ...process.env, V2_DATABASE: path.resolve(`../backend/tests/runtime/sms-browser-${Date.now()}.db`), V2_OTP_PROVIDER: 'development' }, stdio: ['ignore', 'pipe', 'pipe'] });
  child.stdout.on('data', chunk => {
    partial += chunk.toString();
    const lines = partial.split('\n'); partial = lines.pop();
    for (const line of lines) { const match = /code=(\d{6})/.exec(line); if (match) codes.push(match[1]); }
  });
  // Never forward development codes or any stderr body into test reports.
  child.stderr.on('data', () => {});
  for (let i = 0; i < 100; i++) { if (child.exitCode !== null) throw Error('Test SMS backend failed to start'); try { if ((await fetch(endpoint+'/api/health')).ok) return; } catch {} await delay(100); }
  throw Error('Test SMS backend timeout');
});
test.afterAll(async () => { if (child && child.exitCode === null) { child.kill(); await new Promise(resolve => child.once('exit', resolve)); } });

async function sms(page, enrollment=false, phone='2025550144') {
  if (enrollment) { await page.getByLabel('Country Code').fill('+1'); await page.getByLabel('Mobile Number', {exact:true}).fill(phone); }
  const start = codes.length;
  await page.getByRole('button', {name:'Send OTP', exact:true}).click();
  await expect(page.getByText(/No SMS sent\. Read the random OTP/)).toBeVisible();
  await expect.poll(() => codes.length).toBeGreaterThan(start);
  await page.getByLabel('SMS verification code').fill(codes[start] === '000000' ? '111111' : '000000');
  await page.getByRole('button', {name:'Verify OTP', exact:true}).click();
  await expect(page.getByRole('alert').filter({hasText:'Incorrect or expired OTP'})).toBeVisible();
  await page.getByLabel('SMS verification code').fill(codes[start]);
  await page.getByRole('button', {name:'Verify OTP', exact:true}).click();
  await expect(page.getByText('Phone verified.', {exact:false})).toBeVisible();
}
async function generate(page) {
  await page.getByRole('button', {name:'Generate password', exact:true}).click();
  await page.getByRole('button', {name:'Copy password', exact:true}).click();
  return page.evaluate(() => window.__copied);
}
function same(a,b) { if (a !== b) throw Error('Root/password invariant failed (values suppressed)'); }

for (const both of [false,true]) test(`${both ? 'Both wrappers' : 'SMS-only'}: actual random OTP, login, master rewrap, same root/password`, async ({page}) => {
  await page.route('**/api/**', async route => { const response = await route.fetch({url:endpoint+new URL(route.request().url()).pathname}); await route.fulfill({response}); });
  await page.addInitScript(() => { Object.defineProperty(navigator, 'clipboard', {value:{writeText:async value => {window.__copied=value;}}, configurable:true}); });
  if (both) {
    const cdp = await page.context().newCDPSession(page); await cdp.send('WebAuthn.enable');
    await cdp.send('WebAuthn.addVirtualAuthenticator', {options:{protocol:'ctap2', ctap2Version:'ctap2_1', transport:'internal', hasResidentKey:true, hasUserVerification:true, isUserVerified:true, automaticPresenceSimulation:true, hasPrf:true}});
  }
  const handle = both ? 'both-browser-synthetic' : 'sms-browser-synthetic';
  const oldMP = 'SyntheticBrowserMaster!2026', nextMP = 'SyntheticChangedMaster!2026';
  await page.goto('/register'); await page.getByLabel('User identifier').fill(handle);
  await page.getByLabel('Master password', {exact:true}).fill(oldMP); await page.getByLabel('Confirm master password').fill(oldMP);
  await page.getByRole('button', {name:'Continue to device registration'}).click();
  await page.getByLabel('Choose Authentication Method').selectOption(both ? 'both' : 'sms');
  if (both) { await page.getByRole('button', {name:'Register device & test PRF'}).click(); await expect(page.getByText('Supported (output observed)',{exact:true})).toBeVisible(); }
  await sms(page, true, both ? '2025550145' : '2025550144');
  await page.getByRole('button', {name:'Generate & encrypt 256-bit R'}).click();
  const root = await page.getByTestId('registration-fingerprint').textContent();
  const recovery = await page.getByLabel('Recovery key', {exact:true}).inputValue();
  await page.getByLabel('I saved this recovery key',{exact:false}).check(); await page.getByRole('button',{name:'Open accounts'}).click();
  await page.getByRole('link', { name: 'New account', exact: true }).click();
  await page.getByLabel('Display name',{exact:true}).fill('Synthetic SMS account'); await page.getByLabel('Website user ID',{exact:true}).fill('benchmark-user'); await page.getByLabel('Domain',{exact:true}).fill('example.test');
  await page.getByRole('button',{name:'Add account',exact:true}).click(); const password = await generate(page);
  await page.getByRole('button',{name:'Log out'}).click();
  async function loginSMS(mp, wrongMP) {
    await page.getByLabel('User identifier').fill(handle); await page.getByLabel('Master password',{exact:true}).fill(mp);
    await page.getByLabel('Unlock Using').selectOption('sms'); await sms(page);
    if (wrongMP) {
      await page.getByLabel('Master password',{exact:true}).fill(wrongMP);
      await page.getByRole('button',{name:'Verify device & unlock'}).click();
      await expect(page.getByRole('alert').filter({hasText:'Authentication failed'})).toBeVisible();
      await page.getByLabel('Master password',{exact:true}).fill(mp);
    }
    await page.getByRole('button',{name:'Verify device & unlock'}).click(); await expect(page.getByRole('heading',{name:'Accounts',exact:true})).toBeVisible();
  }
  // Test-only wait avoids the real 30s resend guard on the same enrolled number.
  await delay(31000); await loginSMS(oldMP, 'wrong-synthetic-master'); same(password, await generate(page));
  await page.getByRole('link',{name:'Crypto Trace'}).click(); await expect(page.getByTestId('current-fingerprint')).toHaveText(root);
  await expect(page.getByText('Authentication method comparison',{exact:true})).toBeVisible();
  await page.getByRole('link',{name:'Change master password',exact:true}).click();
  await page.getByLabel('Old master password').fill(oldMP); await page.getByLabel('New master password',{exact:true}).fill(nextMP); await page.getByLabel('Confirm new master password').fill(nextMP);
  await delay(31000); await sms(page);
  await page.getByRole('button',{name:'Verify device & change master password'}).click(); await expect(page.getByRole('status').filter({hasText:'Same R rewrapped'})).toBeVisible();
  await page.getByRole('button',{name:'Log out'}).click(); await delay(31000); await loginSMS(nextMP, oldMP); same(password, await generate(page));
  if (both) {
    await page.getByRole('button',{name:'Log out'}).click(); await page.getByLabel('User identifier').fill(handle); await page.getByLabel('Master password',{exact:true}).fill(nextMP);
    await page.getByRole('button',{name:'Verify device & unlock'}).click(); await expect(page.getByRole('heading',{name:'Accounts',exact:true})).toBeVisible(); same(password, await generate(page));
  }
  await page.getByRole('button',{name:'Log out'}).click();
  await page.getByRole('link',{name:'Forgot master password / lost device'}).click();
  await page.getByLabel('User identifier').fill(handle); await page.getByLabel('Recovery key',{exact:true}).fill(recovery);
  await page.getByLabel('New master password',{exact:true}).fill(nextMP); await page.getByLabel('Confirm master password').fill(nextMP);
  await page.getByRole('button',{name:'Recover R & set up device'}).click();
  await page.getByLabel('Choose Authentication Method').selectOption('sms'); await sms(page,true,both?'2025550155':'2025550154');
  await page.getByRole('button',{name:'Rewrap same R'}).click(); await expect(page.getByTestId('registration-fingerprint')).toHaveText(root);
  await page.getByLabel('I saved this recovery key',{exact:false}).check(); await page.getByRole('button',{name:'Open accounts'}).click(); same(password,await generate(page));
  await page.getByRole('button',{name:'Log out'}).click(); await delay(31000); await loginSMS(nextMP); same(password,await generate(page));
});
