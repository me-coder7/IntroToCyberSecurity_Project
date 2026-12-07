import { b64, unb64, random, size, utf8 } from './bytes.js';
export async function encrypt(keyBytes, plaintext, aad) {
  const nonce = random(12);
  const key = await crypto.subtle.importKey('raw', size(keyBytes, 32), 'AES-GCM', false, ['encrypt']);
  const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv: nonce, additionalData: utf8(aad), tagLength: 128 }, key, plaintext);
  return { ciphertext: b64(ciphertext), nonce: b64(nonce) };
}
export async function decrypt(keyBytes, wrapper, aad) {
  const key = await crypto.subtle.importKey('raw', size(keyBytes, 32), 'AES-GCM', false, ['decrypt']);
  try {
    return new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: size(unb64(wrapper.nonce), 12), additionalData: utf8(aad), tagLength: 128 }, key, unb64(wrapper.ciphertext)));
  } catch { throw Error('Authentication failed: wrong factors or modified encrypted data.'); }
}
