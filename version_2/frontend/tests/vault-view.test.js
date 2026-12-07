import test from 'node:test';
import assert from 'node:assert/strict';
import { filterAccounts, policyLabel, updatedLabel } from '../src/vaultView.js';
const rows = [
  { revision: 0, metadata: { display_name: 'Zeta', domain: 'code.example', username: 'Alice', policy: { symbols: true }, updated_at: '2026-10-22T12:00:00Z' } },
  { revision: 2, metadata: { display_name: 'Alpha', domain: 'mail.example', username: 'Bob', policy: { symbols: false }, updated_at: '2026-10-23T12:00:00Z' } },
  { revision: 0, metadata: { display_name: 'Older', domain: 'old.example', username: 'Carol', policy: { symbols: false } } },
];
test('Search combines names, domains and usernames case-insensitively with filters', () => {
  assert.equal(filterAccounts(rows, ' ALICE ', 'all')[0], rows[0]);
  assert.equal(filterAccounts(rows, 'MAIL', 'revised')[0], rows[1]);
  assert.equal(filterAccounts(rows, 'alpha', 'symbols').length, 0);
  assert.equal(filterAccounts(rows, 'missing', 'all').length, 0);
});
test('Real symbol/revision filters and sort order leave original account order intact', () => {
  assert.deepEqual(filterAccounts(rows, '', 'symbols'), [rows[0]]);
  assert.deepEqual(filterAccounts(rows, '', 'no-symbols'), [rows[1], rows[2]]);
  assert.deepEqual(filterAccounts(rows, '', 'revised'), [rows[1]]);
  assert.deepEqual(filterAccounts(rows, '', 'recent'), [rows[1], rows[0], rows[2]]);
  assert.deepEqual(filterAccounts(rows, '', 'az'), [rows[1], rows[2], rows[0]]);
  assert.equal(rows[0].metadata.display_name, 'Zeta');
});
test('Policy displays only selected classes as readable text', () => {
  assert.equal(policyLabel({ length: 15, uppercase: true, lowercase: false, digits: true, symbols: false }), '15 chars · A–Z · 0–9');
  assert.equal(policyLabel({ length: 20, uppercase: true, lowercase: true, digits: true, symbols: true }), '20 chars · A–Z · a–z · 0–9 · Symbols');
});
test('Missing historic timestamps remain unknown; valid recorded dates are readable', () => {
  assert.equal(updatedLabel(undefined), 'Not recorded');
  assert.equal(updatedLabel('invalid'), 'Not recorded');
  assert.match(updatedLabel('2026-10-23T12:00:00Z'), /23 Oct 2026/);
});
