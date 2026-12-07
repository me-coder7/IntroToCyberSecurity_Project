import { api } from '../api.js';
import { b64, unb64, random, size, wipe } from './bytes.js';
import { createCredential, getCredential } from './webauthn.js';
import { newRoot, wrapRoot, unwrapRoot, fingerprint } from './rootKey.js';
import { newRecoverySecret, wrapRecovery, recoverRoot } from './recovery.js';
import { publicKey, signProof } from './proof.js';

export async function registerDevice(flow, prfSalt) {
  const options = await api('/device/register/options', { ticket: flow.ticket });
  const created = await createCredential(options);
  const probe = await api('/device/register/verify', { ticket: flow.ticket, credential: created.credential });
  // Always run a subsequent assertion: creation-time enabled alone is not enough to wrap a root.
  const result = await getCredential(probe, prfSalt);
  const verified = await api('/device/probe', { ticket: flow.ticket, credential: result.credential, prf_supported: !!result.device });
  return { ...verified, device: result.device, creation_enabled: created.creationEnabled };
}

export async function createEnvelope(root, mp, device, uid, mode, prfSalt, recoverySecret, previous, authentication = 'legacy', smsFactor) {
  const salt = random(16);
  const wrapper = await wrapRoot(root, mp, salt, authentication === 'sms' ? smsFactor : device, uid, authentication === 'sms' ? 'sms' : mode);
  const recovery = previous ? { ciphertext: previous.recovery_encrypted_root, nonce: previous.recovery_nonce } : await wrapRecovery(root, recoverySecret, uid);
  const sms = ['sms', 'both'].includes(authentication) ? (authentication === 'sms' ? wrapper : await wrapRoot(root, mp, salt, smsFactor, uid, 'sms')) : null;
  return { auth_salt: b64(salt), prf_salt: b64(prfSalt), mode, crypto_version: 1, auth_method: authentication,
    encrypted_root_key: wrapper.ciphertext, root_nonce: wrapper.nonce,
    recovery_encrypted_root: recovery.ciphertext, recovery_nonce: recovery.nonce, recovery_crypto_version: 1,
    auth_public_key: await publicKey(root), demo_fingerprint: await fingerprint(root),
    sms_auth_salt: sms ? b64(salt) : null, sms_encrypted_root: sms?.ciphertext ?? null, sms_root_nonce: sms?.nonce ?? null };
}

export async function finishRegistration(flow, mp, factor, mode, prfSalt, authentication = 'legacy', smsFactor) {
  const root = newRoot(), recoverySecret = newRecoverySecret();
  try {
    const envelope = await createEnvelope(root, mp, factor, flow.user_id, mode, prfSalt, recoverySecret, null, authentication, smsFactor);
    const session = await api('/register/complete', { ticket: flow.ticket, envelope, signature: await signProof(root, flow.challenge) });
    return { ...session, root, envelope, recoverySecret, deviceVerified: mode === 'secure' };
  } catch (e) { wipe(root); throw e; }
}

export async function beginUnlock(handle, method = 'passkey') {
  return api('/login/start', { handle, method });
}
export async function verifySMS(flow, code) {
  const result = await api('/sms/verify', { ticket: flow.ticket, code });
  return size(unb64(result.sms_factor), 32);
}
export async function unlock(handle, mp, compatibilityKey, options = {}) {
  const flow = options.flow || await beginUnlock(handle, options.method || 'passkey');
  const env = flow.envelope;
  let device, root;
  try {
    if (flow.method === 'sms') {
      if (!options.smsFactor) throw Error('Verify your SMS code first');
      device = new Uint8Array(size(options.smsFactor, 32));
    } else if (flow.options) {
      const result = await getCredential(flow.options, unb64(env.prf_salt));
      device = result.device;
      await api('/login/device', { ticket: flow.ticket, credential: result.credential });
    }
    if (flow.method !== 'sms' && env.mode === 'compatibility') {
      wipe(device);
      device = size(unb64(compatibilityKey.trim()), 32);
    } else if (!device) throw Error('PRF output unavailable. Secure mode cannot fall back; use recovery.');
    root = await unwrapRoot({ ciphertext: flow.method === 'sms' ? env.sms_encrypted_root : env.encrypted_root_key,
      nonce: flow.method === 'sms' ? env.sms_root_nonce : env.root_nonce }, mp,
      unb64(flow.method === 'sms' ? env.sms_auth_salt : env.auth_salt), device, flow.user_id, flow.method === 'sms' ? 'sms' : env.mode);
    if (await publicKey(root) !== env.auth_public_key || await fingerprint(root) !== env.demo_fingerprint) throw Error('Root identity mismatch');
    const session = await api('/login/complete', { ticket: flow.ticket, signature: await signProof(root, flow.challenge) });
    return { ...session, root, envelope: env, method: flow.method, deviceVerified: !!flow.options, prfSupported: flow.prf_supported };
  } catch (e) { wipe(root); throw e; }
  finally { wipe(device); }
}

export async function recoveryStart(handle, secret) {
  const flow = await api('/recover/start', { handle });
  const env = flow.envelope;
  const root = await recoverRoot({ ciphertext: env.recovery_encrypted_root, nonce: env.recovery_nonce }, secret, flow.user_id);
  if (await publicKey(root) !== env.auth_public_key || await fingerprint(root) !== env.demo_fingerprint) { wipe(root); throw Error('Recovery identity mismatch'); }
  return { flow, root };
}
export async function finishRecovery(flow, root, mp, factor, mode, prfSalt, authentication = 'legacy', smsFactor) {
  // Rotate the recovery key after use; preserve the SAME root and account identities.
  const recoverySecret = newRecoverySecret();
  const envelope = await createEnvelope(root, mp, factor, flow.user_id, mode, prfSalt, recoverySecret, null, authentication, smsFactor);
  const session = await api('/security/commit', { ticket: flow.ticket, envelope, signature: await signProof(root, flow.challenge) });
  return { ...session, root, envelope, recoverySecret, deviceVerified: mode === 'secure' };
}
export async function changeMaster(session, oldMP, newMP, compatibilityKey, smsOptions = {}) {
  // Fresh old-password unlock AND a new device ceremony before rewrapping.
  const smsOnly = session.envelope.auth_method === 'sms';
  const fresh = await unlock(session.handle, oldMP, compatibilityKey, smsOnly ? smsOptions : {});
  try {
    const flow = await api('/security/change/start', {}, fresh.token);
    let device;
    try {
      if (fresh.envelope.mode === 'secure') {
        const login = await api('/login/start', { handle: session.handle });
        const result = await getCredential(login.options, unb64(fresh.envelope.prf_salt));
        try { await api('/login/device', { ticket: login.ticket, credential: result.credential }); }
        catch (e) { wipe(result.device); throw e; }
        device = result.device;
        if (!device) throw Error('PRF output unavailable');
      } else if (!smsOnly) device = size(unb64(compatibilityKey.trim()), 32);
      if (['sms', 'both'].includes(fresh.envelope.auth_method) && !smsOptions.smsFactor) throw Error('Verify SMS before changing the master password. Both enabled wrappers must be updated.');
      const envelope = await createEnvelope(fresh.root, newMP, device, fresh.user_id, fresh.envelope.mode, unb64(fresh.envelope.prf_salt), null, fresh.envelope, fresh.envelope.auth_method || 'legacy', smsOptions.smsFactor);
      const updated = await api('/security/commit', { ticket: flow.ticket, envelope, signature: await signProof(fresh.root, flow.challenge) });
      return { ...session, ...updated, envelope };
    } finally { wipe(device); }
  } finally { wipe(fresh.root); await api('/logout', {}, fresh.token).catch(() => {}); }
}
