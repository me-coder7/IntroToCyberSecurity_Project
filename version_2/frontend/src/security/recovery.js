import { b64, unb64, random, size, wipe } from './bytes.js';
import { hkdf } from './hkdf.js';
import { encrypt, decrypt } from './aead.js';
export const newRecoverySecret = () => b64(random(32));
export async function recoveryKey(secret) {
  const bytes = size(unb64(secret.trim()), 32);
  try { return await hkdf(bytes, 'root-recovery-encryption-v1'); } finally { wipe(bytes); }
}
export async function wrapRecovery(root, secret, uid) {
  const key = await recoveryKey(secret);
  try { return await encrypt(key, size(root, 32), JSON.stringify(['recovery', 1, uid])); } finally { wipe(key); }
}
export async function recoverRoot(wrapper, secret, uid) {
  const key = await recoveryKey(secret);
  try { return size(await decrypt(key, wrapper, JSON.stringify(['recovery', 1, uid])), 32); } finally { wipe(key); }
}
