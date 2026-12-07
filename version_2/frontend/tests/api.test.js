import { test, afterEach, mock } from 'node:test';
import assert from 'node:assert/strict';
import { api } from '../src/api.js';

afterEach(() => mock.restoreAll());

test('empty proxy failure explains how to start backend', async () => {
  mock.method(globalThis, 'fetch', async () => new Response('', { status: 502 }));
  await assert.rejects(api('/register/start', { handle: 'synthetic-user' }), /Start the Version 2 backend on port 8002/);
});
test('non-JSON proxy errors do not expose their body', async () => {
  mock.method(globalThis, 'fetch', async () => new Response('private-debug-response', { status: 500 }));
  await assert.rejects(api('/health'), e => e.message.includes('HTTP 500') && !e.message.includes('private-debug-response'));
});
test('network failures show connection guidance', async () => {
  mock.method(globalThis, 'fetch', async () => { throw new TypeError('Failed to fetch'); });
  await assert.rejects(api('/health'), /Cannot connect to the password manager service/);
});
test('valid backend validation errors remain readable', async () => {
  mock.method(globalThis, 'fetch', async () => new Response(JSON.stringify({ detail: 'Identifier already registered' }), { status: 409 }));
  await assert.rejects(api('/register/start', { handle: 'synthetic-user' }), /Identifier already registered/);
});
test('valid JSON success and empty no-content success are supported', async () => {
  mock.method(globalThis, 'fetch', async () => Response.json({ status: 'ok' }));
  assert.deepEqual(await api('/health'), { status: 'ok' });
  globalThis.fetch.mock.mockImplementation(async () => new Response(null, { status: 204 }));
  assert.equal(await api('/logout', {}), null);
});

test('rate-limit error retains safe status and server retry interval', async () => {
  mock.method(globalThis, 'fetch', async () => Response.json({detail:'Wait before trying again'}, {status:429,headers:{'Retry-After':'21'}}));
  await assert.rejects(api('/sms/send',{}), error => error.status===429 && error.retryAfterSeconds===21 && error.message==='Wait before trying again');
});
