import { test } from 'node:test';
import assert from 'node:assert/strict';
import { random, b64, unb64, utf8, wipe } from '../src/security/bytes.js';
import { ARGON2, masterKey } from '../src/security/argon2.js';
import { newRoot, fingerprint, wrapRoot, unwrapRoot } from '../src/security/rootKey.js';
import { newRecoverySecret, wrapRecovery, recoverRoot } from '../src/security/recovery.js';
import { encryptMetadata, decryptMetadata } from '../src/security/metadataCrypto.js';
import { DEFAULT_POLICY, validatePolicy } from '../src/security/passwordFormatter.js';
import { sitePassword, derivationInput } from '../src/security/siteDerivation.js';
import { publicKey, signProof } from '../src/security/proof.js';
import { verifyAsync } from '@noble/ed25519';
import { hkdf } from '../src/security/hkdf.js';
import { publicCredential } from '../src/security/webauthn.js';

const root = newRoot(), device = random(32), salt = random(16), uid = 'test-user', mp = 'known-temporary-master-password';
const account = { account_id: b64(random(16)), revision: 0, derivation_version: 1, format_version: 1 };
const metadata = { display_name: 'Test', username: 'alice@example.test', domain: 'example.test', policy: { ...DEFAULT_POLICY } };
let wrapper;
test('1–2. root uses CSPRNG and is exactly 256 bits', () => {
  assert.equal(root.length, 32); const roots = Array.from({ length: 100 }, () => b64(newRoot())); assert.equal(new Set(roots).size, 100);
});
test('Argon2id settings and normative vector', async () => {
  assert.deepEqual(ARGON2, { memorySize: 65536, iterations: 3, parallelism: 2, hashLength: 32 });
  // Cross-checked against Python argon2-cffi in backend tests.
  const key = await masterKey('vector-password', new Uint8Array(16).fill(1));
  assert.equal(b64(key), 'oTp-nfwlnkCK1VcFkGAcuW92nkhTivOZ7F396D8dIFU');
});
test('3, 6. root wrap/unwrap requires correct factors', async () => {
  wrapper = await wrapRoot(root, mp, salt, device, uid, 'secure');
  assert.deepEqual(await unwrapRoot(wrapper, mp, salt, device, uid, 'secure'), root);
  assert.equal(unb64(wrapper.ciphertext).length, 48); assert.equal(unb64(wrapper.nonce).length, 12);
});
test('4. wrong master password fails AEAD', async () => { await assert.rejects(unwrapRoot(wrapper, 'wrong', salt, device, uid, 'secure'), /Authentication failed/); });
test('5. wrong device factor fails AEAD', async () => { await assert.rejects(unwrapRoot(wrapper, mp, salt, random(32), uid, 'secure'), /Authentication failed/); });
test('mode and user wrapper substitution rejected', async () => {
  await assert.rejects(unwrapRoot(wrapper, mp, salt, device, uid, 'compatibility'));
  await assert.rejects(unwrapRoot(wrapper, mp, salt, device, 'other', 'secure'));
});
test('7. password deterministic regeneration', async () => { assert.equal(await sitePassword(root, account, metadata.policy), await sitePassword(root, account, metadata.policy)); });
test('8. distinct AccountID changes password', async () => { assert.notEqual(await sitePassword(root, account, metadata.policy), await sitePassword(root, { ...account, account_id: b64(random(16)) }, metadata.policy)); });
test('9. distinct revision changes password', async () => { assert.notEqual(await sitePassword(root, account, metadata.policy), await sitePassword(root, { ...account, revision: 1 }, metadata.policy)); });
for (const field of ['username', 'domain']) test(`10–11. ${field} metadata edit leaves password unchanged`, async () => {
  const changed = { ...metadata, [field]: 'different.example' };
  const cipher = await encryptMetadata(root, uid, account, changed);
  const loaded = await decryptMetadata(root, uid, { ...account, ...cipher });
  assert.equal(loaded[field], changed[field]);
  assert.equal(await sitePassword(root, account, metadata.policy), await sitePassword(root, account, loaded.policy));
});
test('12–13, 57. master change rewraps SAME root, same fingerprint and password; old MP fails', async () => {
  const before = await sitePassword(root, account, metadata.policy), f = await fingerprint(root);
  const opened = await unwrapRoot(wrapper, mp, salt, device, uid, 'secure');
  const newSalt = random(16), next = await wrapRoot(opened, 'new-strong-master-password', newSalt, device, uid, 'secure'); wipe(opened);
  const loaded = await unwrapRoot(next, 'new-strong-master-password', newSalt, device, uid, 'secure');
  assert.equal(await fingerprint(loaded), f); assert.equal(await sitePassword(loaded, account, metadata.policy), before);
  await assert.rejects(unwrapRoot(next, mp, newSalt, device, uid, 'secure')); wipe(loaded);
});
test('14–15, 58. forgotten-MP + lost-device recovery preserves root and site password', async () => {
  const secret = newRecoverySecret(), recovery = await wrapRecovery(root, secret, uid);
  const before = await sitePassword(root, account, metadata.policy), f = await fingerprint(root);
  const recovered = await recoverRoot(recovery, secret, uid), newDevice = random(32), newSalt = random(16);
  const next = await wrapRoot(recovered, 'recovered-master-password', newSalt, newDevice, uid, 'secure'); wipe(recovered);
  const loaded = await unwrapRoot(next, 'recovered-master-password', newSalt, newDevice, uid, 'secure');
  assert.equal(await fingerprint(loaded), f); assert.equal(await sitePassword(loaded, account, metadata.policy), before);
  await assert.rejects(recoverRoot(recovery, newRecoverySecret(), uid)); wipe(loaded);
});
test('16. metadata AEAD round trip', async () => { const w = await encryptMetadata(root, uid, account, metadata); assert.deepEqual(await decryptMetadata(root, uid, { ...account, ...w }), metadata); });
test('17. one-byte metadata ciphertext modification is rejected', async () => {
  const w = await encryptMetadata(root, uid, account, metadata), altered = unb64(w.encrypted_metadata); altered[0] ^= 1;
  await assert.rejects(decryptMetadata(root, uid, { ...account, ...w, encrypted_metadata: b64(altered) }), /Authentication failed/);
});
test('metadata identity, revision, versions and user are authenticated', async () => {
  const w = await encryptMetadata(root, uid, account, metadata);
  for (const changed of [{ ...account, revision: 1 }, { ...account, account_id: b64(random(16)) }, { ...account, format_version: 2 }, { ...account, derivation_version: 2 }]) await assert.rejects(decryptMetadata(root, uid, { ...changed, ...w }));
  await assert.rejects(decryptMetadata(root, 'other', { ...account, ...w }));
});
test('25. explicit version dispatch and unknown-version rejection', async () => {
  assert.equal(typeof await sitePassword(root, account, metadata.policy), 'string');
  for (const field of ['derivation_version', 'format_version']) await assert.rejects(sitePassword(root, { ...account, [field]: 2 }, metadata.policy), /Unsupported/);
});
test('56. fingerprint survives serialized wrapper reload after wiping initial reference', async () => {
  let first = newRoot(); const f1 = await fingerprint(first);
  const persisted = JSON.stringify(await wrapRoot(first, mp, salt, device, uid, 'secure')); wipe(first); first = null;
  const second = await unwrapRoot(JSON.parse(persisted), mp, salt, device, uid, 'secure');
  assert.equal(f1, await fingerprint(second)); wipe(second);
});
test('formatter enforces enabled classes without excluded characters', async () => {
  for (const length of [8, 20, 128]) {
    const p = await sitePassword(root, account, { ...DEFAULT_POLICY, length, allowed_symbols: '!?' });
    assert.equal(p.length, length); for (const re of [/[A-Z]/, /[a-z]/, /[0-9]/, /[!?]/]) assert.match(p, re);
    assert.match(p, /^[A-Za-z0-9!?]+$/);
  }
  const p = await sitePassword(root, account, { ...DEFAULT_POLICY, uppercase: false, lowercase: false, symbols: false }); assert.match(p, /^\d+$/);
});
test('invalid policy rejected', () => {
  for (const p of [{ ...DEFAULT_POLICY, length: 1 }, { ...DEFAULT_POLICY, allowed_symbols: 'aaa' }, { ...DEFAULT_POLICY, allowed_symbols: '!!' }, { ...DEFAULT_POLICY, uppercase: false, lowercase: false, symbols: false, digits: false }]) assert.throws(() => validatePolicy(p));
});
test('keys separated by context; binary input encoding has fixed width', async () => {
  const ks = await hkdf(root, 'site-password-generation-v1'), km = await hkdf(root, 'account-metadata-encryption-v1'); assert.notDeepEqual(ks, km); assert.equal(derivationInput(account).length, utf8('account-password-v1').length + 24);
});
test('root authorization signature verifies; wrong root does not', async () => {
  const challenge = b64(random(32)), signature = await signProof(root, challenge), pub = await publicKey(root);
  assert.equal(await verifyAsync(unb64(signature), unb64(challenge), unb64(pub)), true);
  assert.equal(await verifyAsync(unb64(signature), unb64(challenge), unb64(await publicKey(newRoot()))), false);
});
test('WebAuthn serialization never forwards PRF extension output', () => {
  const c = { id: b64(random(32)), rawId: random(32), type: 'public-key', authenticatorAttachment: 'platform',
    response: { clientDataJSON: utf8('public-client-data'), authenticatorData: random(37), signature: random(70), userHandle: null },
    getClientExtensionResults: () => { throw Error('Secret extension output must not be consulted by public serializer'); } };
  const serialized = publicCredential(c);
  assert.deepEqual(Object.keys(serialized).sort(), ['authenticatorAttachment', 'id', 'rawId', 'response', 'type']);
  assert.equal('clientExtensionResults' in serialized, false);
});
