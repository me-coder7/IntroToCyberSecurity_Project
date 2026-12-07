import { test, expect } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const mp1 = 'test-only-master-before-1234', mp2 = 'test-only-master-after-5678', mp3 = 'test-only-recovered-master-9012';
test.beforeAll(async ({ browser }) => { console.log('Validation browser: Chrome', browser.version()); });
async function setup(page) {
  await page.addInitScript(() => {
    // Test-only memory observations. These are never logged, serialized, or put in browser storage.
    window.__testClipboard = '';
    window.__testRandom = [];
    const original = crypto.getRandomValues.bind(crypto);
    crypto.getRandomValues = value => { const result = original(value); if (value.length === 32) window.__testRandom.push(Array.from(result)); return result; };
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: async value => { window.__testClipboard = value; } }, configurable: true });
  });
}
async function clipboard(page) { return page.evaluate(() => window.__testClipboard); }
async function generate(page) {
  await page.getByRole('button', { name: 'Generate password', exact: true }).click();
  await page.getByRole('button', { name: 'Copy password', exact: true }).click();
  return clipboard(page);
}
function same(a, b, label) { if (a !== b) throw Error(label + ': mismatch (secret values suppressed)'); }
function different(a, b, label) { if (a === b) throw Error(label + ': unchanged (secret values suppressed)'); }
async function login(page, mp, key, handle = 'browser-alice') {
  await page.getByLabel('User identifier').fill(handle);
  await page.getByLabel('Master password', { exact: true }).fill(mp);
  if (key) { await page.getByLabel('Unlock Using').selectOption('legacy'); await page.getByLabel('Development device key (Compatibility Mode only)').fill(key); }
  await page.getByRole('button', { name: 'Verify device & unlock' }).click();
  await expect(page.getByRole('heading', { name: 'Accounts', exact: true })).toBeVisible();
}
async function fingerprint(page) {
  await page.getByRole('link', { name: 'Crypto Trace', exact: true }).click();
  const f = page.getByTestId('current-fingerprint'); await expect(f).not.toHaveText('Computing…');
  const result = await f.textContent(); await expect(page.getByText('MATCH ✓', { exact: true })).toBeVisible();
  return result;
}

test('Complete compatibility lifecycle, persisted-secret search, and live metadata tamper rejection', async ({ page }) => {
  await setup(page);
  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('/register');
  await page.getByLabel('User identifier').fill('browser-alice');
  await page.getByLabel('Master password', { exact: true }).fill(mp1);
  await page.getByLabel('Confirm master password').fill(mp1);
  await page.getByRole('button', { name: 'Continue to device registration' }).click();
  await page.getByLabel('Device mode').selectOption('compatibility');
  await expect(page.getByText('RESEARCH COMPATIBILITY MODE', { exact: true })).toBeVisible();
  const device1 = await page.getByLabel('New development device key — save now').inputValue();
  await page.getByLabel('I saved the development device key', { exact: false }).check();
  await page.getByRole('button', { name: 'Generate & encrypt 256-bit R' }).click();
  const recovery1 = await page.getByLabel('Recovery key', { exact: true }).inputValue();
  const initialFingerprint = await page.getByTestId('registration-fingerprint').textContent();
  const randomValues = await page.evaluate(() => window.__testRandom);
  await page.getByLabel('I saved this recovery key', { exact: false }).check();
  await page.getByRole('button', { name: 'Open accounts' }).click();
  await page.getByRole('link', { name: 'New account', exact: true }).click();
  await page.getByLabel('Display name', { exact: true }).fill('Gmail research');
  await page.getByLabel('Website user ID', { exact: true }).fill('known-private-username@example.test');
  await page.getByLabel('Domain', { exact: true }).fill('known-private-domain.example');
  await page.getByRole('button', { name: 'Add account', exact: true }).click();
  await page.getByText('Security details', { exact: true }).click();
  await expect(page.getByTestId('account-id')).toBeVisible();
  const id = await page.getByTestId('account-id').textContent();
  const p1 = await generate(page);
  const originalPrfSalt = await page.evaluate(async () => (await (await fetch('/api/recover/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ handle: 'browser-alice' }) })).json()).envelope.prf_salt);
  same(initialFingerprint, await fingerprint(page), 'registration/root fingerprint');
  await page.screenshot({ path: '../research/desktop-research-demo.png', fullPage: true });
  await page.getByRole('button', { name: 'Log out' }).click();
  // A real page reload discards all original client state and factors.
  await page.reload();
  await login(page, mp1, device1);
  same(p1, await generate(page), 'password after reload and login');
  same(initialFingerprint, await fingerprint(page), 'root after reload and login');
  await page.getByRole('link', { name: 'Change master password', exact: true }).click();
  await page.getByLabel('Old master password').fill(mp1);
  await page.getByLabel('New master password', { exact: true }).fill(mp2);
  await page.getByLabel('Confirm new master password').fill(mp2);
  await page.getByLabel('Development device key', { exact: true }).fill(device1);
  await page.getByRole('button', { name: 'Verify device & change master password' }).click();
  await expect(page.getByRole('status')).toContainText('Same R rewrapped');
  await page.getByRole('button', { name: 'Log out' }).click();
  await login(page, mp2, device1);
  same(p1, await generate(page), 'password after master change');
  same(initialFingerprint, await fingerprint(page), 'root after master change');
  await page.getByRole('link', { name: 'Vault', exact: true }).click();
  await page.getByRole('button', { name: 'Edit display metadata' }).click();
  await page.getByLabel('Edit username', { exact: true }).fill('edited-private-user@example.test');
  await page.getByRole('button', { name: 'Save metadata' }).click();
  same(p1, await generate(page), 'password after username edit');
  await page.getByRole('button', { name: 'Edit display metadata' }).click();
  await page.getByLabel('Edit domain', { exact: true }).fill('edited-private-domain.example');
  await page.getByRole('button', { name: 'Save metadata' }).click();
  same(p1, await generate(page), 'password after domain edit');
  same(id, await page.getByTestId('account-id').textContent(), 'stable account identity');
  await page.getByRole('button', { name: 'Change password', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Copy password', exact: true })).toBeEnabled();
  await page.getByRole('button', { name: 'Copy password', exact: true }).click();
  const candidate = await clipboard(page); different(p1, candidate, 'candidate password');
  await expect(page.getByTestId('revision')).toHaveText('0');
  await page.getByRole('button', { name: 'Cancel rotation' }).click();
  same(p1, await generate(page), 'cancelled rotation password');
  await page.getByRole('button', { name: 'Change password', exact: true }).click();
  await page.getByRole('button', { name: 'Yes, website accepted — commit' }).click();
  await expect(page.getByTestId('revision')).toHaveText('1');
  const p2 = await generate(page); same(candidate, p2, 'committed candidate');
  await page.getByRole('button', { name: 'Log out' }).click();
  await page.getByRole('link', { name: 'Forgot master password / lost device' }).click();
  await page.getByLabel('User identifier').fill('browser-alice');
  await page.getByLabel('Recovery key', { exact: true }).fill(recovery1);
  await page.getByLabel('New master password', { exact: true }).fill(mp3);
  await page.getByLabel('Confirm master password').fill(mp3);
  const invalidFields = () => page.locator('form').evaluate(f => [...f.elements].filter(e => e.validity && !e.validity.valid).map(e => ({
    label: e.closest('label')?.firstChild?.textContent || e.name || e.tagName,
    missing: e.validity.valueMissing, short: e.validity.tooShort, pattern: e.validity.patternMismatch,
  })));
  await expect.poll(invalidFields).toEqual([]); // Wait for controlled inputs; report labels/flags, never values.
  await page.getByRole('button', { name: 'Recover R & set up device' }).click();
  await expect(page.locator('select').or(page.getByRole('alert')).first()).toBeVisible({ timeout: 10000 });
  if (await page.getByRole('alert').count()) throw Error('Recovery UI rejected: ' + await page.getByRole('alert').textContent());
  await page.getByLabel('Device mode').selectOption('compatibility');
  const device2 = await page.getByLabel('New development device key — save now').inputValue(); different(device1, device2, 'replacement device key');
  await page.getByLabel('I saved the development device key', { exact: false }).check();
  await page.getByRole('button', { name: 'Rewrap same R' }).click();
  const recovery2 = await page.getByLabel('Recovery key', { exact: true }).inputValue(); different(recovery1, recovery2, 'rotated recovery secret');
  same(initialFingerprint, await page.getByTestId('registration-fingerprint').textContent(), 'recovered root');
  await page.getByLabel('I saved this recovery key', { exact: false }).check();
  await page.getByRole('button', { name: 'Open accounts' }).click();
  same(p2, await generate(page), 'password after recovery');
  await page.getByRole('button', { name: 'Log out' }).click();
  await login(page, mp3, device2);
  same(p2, await generate(page), 'password after recovery and new-device login');
  const storage = await page.evaluate(() => ({ local: Object.keys(localStorage), session: Object.keys(sessionStorage) }));
  expect(storage).toEqual({ local: [], session: [] });
  const data = fs.readFileSync(process.env.V2_E2E_DATABASE);
  const publicPrfSalt = await page.evaluate(async () => (await (await fetch('/api/recover/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ handle: 'browser-alice' }) })).json()).envelope.prf_salt);
  const secrets = [mp1, mp2, mp3, p1, p2, recovery1, recovery2, device1, device2, 'known-private-username@example.test', 'known-private-domain.example', 'edited-private-user@example.test', 'edited-private-domain.example'];
  for (const value of secrets) if (data.includes(Buffer.from(value))) throw Error('Persisted plaintext secret found (value suppressed)');
  for (const value of randomValues) {
    const bytes = Buffer.from(value);
    if ([publicPrfSalt, originalPrfSalt].includes(bytes.toString('base64url'))) continue; // Evaluation salts are deliberately PUBLIC.
    for (const encoding of [bytes, Buffer.from(bytes.toString('hex')), Buffer.from(bytes.toString('base64url'))]) if (data.includes(encoding)) throw Error('Persisted raw random secret found (value suppressed)');
  }
  // Native browser derives known temporary factor keys; only presence booleans leave the check.
  const safe = await page.evaluate(async ({ database, mp, dev, recovery }) => {
    const { masterKey } = await import('/src/security/argon2.js');
    const { unlockKey } = await import('/src/security/rootKey.js');
    const { recoverRoot } = await import('/src/security/recovery.js');
    const { hkdf } = await import('/src/security/hkdf.js');
    const { unb64, b64, wipe } = await import('/src/security/bytes.js');
    const f = await (await fetch('/api/recover/start', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ handle: 'browser-alice' }) })).json();
    const env = f.envelope, factor = unb64(dev), kmp = await masterKey(mp, unb64(env.auth_salt)), ku = await unlockKey(mp, unb64(env.auth_salt), factor);
    const root = await recoverRoot({ ciphertext: env.recovery_encrypted_root, nonce: env.recovery_nonce }, recovery, f.user_id);
    const ks = await hkdf(root, 'site-password-generation-v1'), km = await hkdf(root, 'account-metadata-encryption-v1');
    const db = unb64(database), values = [factor, kmp, ku, root, ks, km];
    const contains = needle => { outer: for (let i = 0; i <= db.length - needle.length; i++) { for (let j = 0; j < needle.length; j++) if (db[i+j] !== needle[j]) continue outer; return true; } return false; };
    const result = values.every(v => !contains(v) && !contains(new TextEncoder().encode(b64(v))));
    wipe(...values); return result;
  }, { database: data.toString('base64url'), mp: mp3, dev: device2, recovery: recovery2 });
  expect(safe).toBe(true);
  // Tamper with the persisted test record, then reload the real application.
  const script = "import sqlite3,sys,base64; c=sqlite3.connect(sys.argv[1]); s=c.execute('SELECT encrypted_metadata FROM accounts WHERE account_id=?',(sys.argv[2],)).fetchone()[0]; b=bytearray(base64.urlsafe_b64decode(s+'='*(-len(s)%4))); b[0]^=1; c.execute('UPDATE accounts SET encrypted_metadata=? WHERE account_id=?',(base64.urlsafe_b64encode(b).rstrip(b'=').decode(),sys.argv[2])); c.commit(); c.close()";
  const result = spawnSync('python', ['-c', script, process.env.V2_E2E_DATABASE, id]);
  expect(result.status).toBe(0);
  await page.reload();
  await login(page, mp3, device2);
  await expect(page.getByRole('alert')).toContainText('Authentication failed');
  expect(errors).toEqual([]);
});

test('Real browser WebAuthn credential with unsupported PRF is detected and Secure Mode refuses to continue', async ({ page, context }) => {
  await setup(page);
  const cdp = await context.newCDPSession(page);
  await cdp.send('WebAuthn.enable');
  await cdp.send('WebAuthn.addVirtualAuthenticator', { options: { protocol: 'ctap2', transport: 'internal', hasResidentKey: true, hasUserVerification: true, isUserVerified: true, automaticPresenceSimulation: true } });
  await page.goto('/register');
  await page.getByLabel('User identifier').fill('browser-no-prf');
  await page.getByLabel('Master password', { exact: true }).fill(mp1);
  await page.getByLabel('Confirm master password').fill(mp1);
  await page.getByRole('button', { name: 'Continue to device registration' }).click();
  await page.getByRole('button', { name: 'Register device & test PRF' }).click();
  await expect(page.getByText('Unsupported (no output)', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Generate & encrypt 256-bit R' })).toBeDisabled();
  await expect(page.getByText('SECURE PRF MODE', { exact: true })).toBeVisible();
});

test('Secure Mode with browser virtual PRF: registration, wrong MP rejection, stable login, rewrap and recovery', async ({ page, context }) => {
  await setup(page);
  const cdp = await context.newCDPSession(page);
  await cdp.send('WebAuthn.enable');
  await cdp.send('WebAuthn.addVirtualAuthenticator', { options: { protocol: 'ctap2', ctap2Version: 'ctap2_1', transport: 'internal', hasResidentKey: true, hasUserVerification: true, isUserVerified: true, automaticPresenceSimulation: true, hasPrf: true } });
  await page.goto('/register');
  await page.getByLabel('User identifier').fill('browser-secure');
  await page.getByLabel('Master password', { exact: true }).fill(mp1);
  await page.getByLabel('Confirm master password').fill(mp1);
  await page.getByRole('button', { name: 'Continue to device registration' }).click();
  await page.getByRole('button', { name: 'Register device & test PRF' }).click();
  await expect(page.getByText('Supported (output observed)', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Generate & encrypt 256-bit R' }).click();
  const recovery = await page.getByLabel('Recovery key', { exact: true }).inputValue();
  const first = await page.getByTestId('registration-fingerprint').textContent();
  await page.getByLabel('I saved this recovery key', { exact: false }).check();
  await page.getByRole('button', { name: 'Open accounts' }).click();
  await page.getByRole('link', { name: 'New account', exact: true }).click();
  await page.getByLabel('Display name', { exact: true }).fill('PRF test account');
  await page.getByLabel('Website user ID', { exact: true }).fill('secure-test-user');
  await page.getByLabel('Domain', { exact: true }).fill('secure-test.example');
  await page.getByRole('button', { name: 'Add account', exact: true }).click();
  const password = await generate(page);
  await page.getByRole('button', { name: 'Log out' }).click();
  await page.getByLabel('User identifier').fill('browser-secure');
  await page.getByLabel('Master password', { exact: true }).fill('incorrect-master');
  await page.getByRole('button', { name: 'Verify device & unlock' }).click();
  await expect(page.getByRole('alert')).toContainText('Authentication failed');
  await login(page, mp1, null, 'browser-secure');
  same(password, await generate(page), 'secure PRF login');
  same(first, await fingerprint(page), 'secure PRF root');
  await page.screenshot({ path: '../research/secure-virtual-prf-demo.png', fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: '../research/mobile-research-demo.png', fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByRole('link', { name: 'Change master password', exact: true }).click();
  await page.getByLabel('Old master password').fill(mp1);
  await page.getByLabel('New master password', { exact: true }).fill(mp2);
  await page.getByLabel('Confirm new master password').fill(mp2);
  await page.getByRole('button', { name: 'Verify device & change master password' }).click();
  await expect(page.getByRole('status')).toContainText('Same R rewrapped');
  await page.getByRole('button', { name: 'Log out' }).click();
  await login(page, mp2, null, 'browser-secure');
  same(password, await generate(page), 'secure MP rewrap');
  await page.getByRole('button', { name: 'Log out' }).click();
  await page.getByRole('link', { name: 'Forgot master password / lost device' }).click();
  await page.getByLabel('User identifier').fill('browser-secure');
  await page.getByLabel('Recovery key', { exact: true }).fill(recovery);
  await page.getByLabel('New master password', { exact: true }).fill(mp3);
  await page.getByLabel('Confirm master password').fill(mp3);
  await page.getByRole('button', { name: 'Recover R & set up device' }).click();
  await page.getByRole('button', { name: 'Register device & test PRF' }).click();
  await expect(page.getByText('Supported (output observed)', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Rewrap same R' }).click();
  same(first, await page.getByTestId('registration-fingerprint').textContent(), 'secure recovery same root');
  await page.getByLabel('I saved this recovery key', { exact: false }).check();
  await page.getByRole('button', { name: 'Open accounts' }).click();
  same(password, await generate(page), 'secure recovery same site password');
  await page.getByRole('button', { name: 'Log out' }).click();
  await login(page, mp3, null, 'browser-secure');
  same(password, await generate(page), 'replacement credential PRF login');
  await page.evaluate(() => dispatchEvent(new PageTransitionEvent('pagehide', { persisted: true })));
  await expect(page.getByRole('button', { name: 'Verify device & unlock' })).toBeVisible();
  await login(page, mp3, null, 'browser-secure');
  same(password, await generate(page), 'password after page-hide memory lock');
});
