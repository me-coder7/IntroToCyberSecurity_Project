import { masterKey } from './argon2.js';
import { hkdf } from './hkdf.js';
import { encrypt, decrypt } from './aead.js';
import { random, size, join, wipe } from './bytes.js';
export const newRoot = () => random(32);
export async function fingerprint(root) {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', size(root, 32))).slice(0, 8), b => b.toString(16).padStart(2, '0')).join('').toUpperCase().match(/.{4}/g).join('-');
}
export async function unlockKey(mp, salt, device) {
  size(device, 32);
  const kmp = await masterKey(mp, salt);
  const input = join(kmp, device); // Two fixed-width, 32-byte fields; no ambiguous text concatenation.
  try { return await hkdf(input, 'password-manager-root-unlock-v1'); }
  finally { wipe(kmp, input); }
}
export const rootAAD = (uid, mode) => JSON.stringify(['root', 1, uid, mode]);
export async function wrapRoot(root, mp, salt, device, uid, mode) {
  size(root, 32);
  const key = await unlockKey(mp, salt, device);
  try { return await encrypt(key, root, rootAAD(uid, mode)); } finally { wipe(key); }
}
export async function unwrapRoot(wrapper, mp, salt, device, uid, mode) {
  const key = await unlockKey(mp, salt, device);
  try { return size(await decrypt(key, wrapper, rootAAD(uid, mode)), 32); } finally { wipe(key); }
}
