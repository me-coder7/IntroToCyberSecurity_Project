import { getPublicKeyAsync, signAsync } from '@noble/ed25519';
import { hkdf } from './hkdf.js';
import { b64, unb64, wipe } from './bytes.js';
// A public verification key permits proof of recovered R without transmitting a root/recovery secret.
export async function publicKey(root) {
  const seed = await hkdf(root, 'root-authorization-ed25519-v1');
  try { return b64(await getPublicKeyAsync(seed)); } finally { wipe(seed); }
}
export async function signProof(root, challenge) {
  const seed = await hkdf(root, 'root-authorization-ed25519-v1');
  try { return b64(await signAsync(unb64(challenge), seed)); } finally { wipe(seed); }
}
