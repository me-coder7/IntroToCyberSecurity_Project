import test from 'node:test';
import assert from 'node:assert/strict';
import { createEnvelope } from '../src/security/workflows.js';
import { newRoot, unwrapRoot, fingerprint } from '../src/security/rootKey.js';
import { sitePassword } from '../src/security/siteDerivation.js';
import { DEFAULT_POLICY } from '../src/security/passwordFormatter.js';
import { b64, unb64, random, wipe } from '../src/security/bytes.js';

test('passkey and separate SMS wrappers open SAME root; both rewrap without changing passwords', async () => {
  const root = newRoot(), device = random(32), sms = random(32), prf = random(32);
  const account = { account_id: b64(random(16)), revision: 0, derivation_version: 1, format_version: 1 };
  const before = await sitePassword(root, account, DEFAULT_POLICY);
  const env = await createEnvelope(root, 'synthetic-master-before', device, 'synthetic', 'secure', prf, b64(random(32)), null, 'both', sms);
  const passkeyRoot = await unwrapRoot({ ciphertext: env.encrypted_root_key, nonce: env.root_nonce }, 'synthetic-master-before', unb64(env.auth_salt), device, 'synthetic', 'secure');
  const smsRoot = await unwrapRoot({ ciphertext: env.sms_encrypted_root, nonce: env.sms_root_nonce }, 'synthetic-master-before', unb64(env.sms_auth_salt), sms, 'synthetic', 'sms');
  assert.deepEqual(root, passkeyRoot); assert.deepEqual(root, smsRoot);
  assert.notEqual(env.encrypted_root_key, env.sms_encrypted_root);
  await assert.rejects(unwrapRoot({ ciphertext: env.sms_encrypted_root, nonce: env.sms_root_nonce }, 'synthetic-master-before', unb64(env.sms_auth_salt), sms, 'synthetic', 'secure'));
  const next = await createEnvelope(root, 'synthetic-master-after', device, 'synthetic', 'secure', prf, null, env, 'both', sms);
  for (const [wrapper, factor, mode] of [[{ciphertext: next.encrypted_root_key, nonce: next.root_nonce}, device, 'secure'], [{ciphertext: next.sms_encrypted_root, nonce: next.sms_root_nonce}, sms, 'sms']]) {
    const opened = await unwrapRoot(wrapper, 'synthetic-master-after', unb64(next.auth_salt), factor, 'synthetic', mode);
    assert.equal(await fingerprint(opened), env.demo_fingerprint);
    assert.equal(await sitePassword(opened, account, DEFAULT_POLICY), before);
    await assert.rejects(unwrapRoot(wrapper, 'synthetic-master-before', unb64(next.auth_salt), factor, 'synthetic', mode));
    wipe(opened);
  }
  wipe(root, device, sms, passkeyRoot, smsRoot);
});
