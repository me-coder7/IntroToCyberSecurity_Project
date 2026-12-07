import test from 'node:test';
import assert from 'node:assert/strict';
import { getCredential, createCredential } from '../src/security/webauthn.js';
const options = { challenge: Buffer.alloc(32, 1).toString('base64url'), rpId: 'localhost' };
async function withBrowser(credentials, fn) {
  const priorWindow = Object.getOwnPropertyDescriptor(globalThis, 'window');
  const priorNavigator = Object.getOwnPropertyDescriptor(globalThis, 'navigator');
  Object.defineProperty(globalThis, 'window', { configurable: true, value: { PublicKeyCredential: function () {} } });
  Object.defineProperty(globalThis, 'navigator', { configurable: true, value: { credentials } });
  try { await fn(); } finally {
    if (priorWindow) Object.defineProperty(globalThis, 'window', priorWindow); else delete globalThis.window;
    if (priorNavigator) Object.defineProperty(globalThis, 'navigator', priorNavigator); else delete globalThis.navigator;
  }
}
test('Native timeout/cancellation gives honest guidance without echoing raw browser text', async () => {
  await withBrowser({ get: async () => { throw new DOMException('raw internal privacy URL and details', 'NotAllowedError'); } }, async () => {
    await assert.rejects(getCredential(options, new Uint8Array(32)), e => e.name === 'PasskeyError' && /cancelled, timed out, or no matching/.test(e.message) && !/privacy URL/.test(e.message));
  });
});
test('Native origin failure does not imply wrong password or weaken verification', async () => {
  await withBrowser({ get: async () => { throw new DOMException('internal details', 'SecurityError'); } }, async () => {
    await assert.rejects(getCredential(options, new Uint8Array(32)), /configured localhost address/);
  });
});
test('Cancelled creation and null assertion both remain failed ceremonies', async () => {
  await withBrowser({ create: async () => null, get: async () => null }, async () => {
    await assert.rejects(createCredential(options), /Passkey request was not completed/);
    await assert.rejects(getCredential(options, new Uint8Array(32)), /Passkey request was not completed/);
  });
});
