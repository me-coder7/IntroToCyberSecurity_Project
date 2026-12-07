import { hkdf } from './hkdf.js';
import { encrypt, decrypt } from './aead.js';
import { utf8, text, wipe } from './bytes.js';
// Binding revision/versions in AAD detects accidental server-side edits and cross-account substitution.
export const metadataAAD = (uid, a) => JSON.stringify(['metadata', 1, uid, a.account_id, a.revision, a.derivation_version, a.format_version]);
export async function encryptMetadata(root, uid, account, metadata) {
  const key = await hkdf(root, 'account-metadata-encryption-v1');
  const bytes = utf8(JSON.stringify(metadata));
  try { const w = await encrypt(key, bytes, metadataAAD(uid, account)); return { encrypted_metadata: w.ciphertext, metadata_nonce: w.nonce }; }
  finally { wipe(key, bytes); }
}
export async function decryptMetadata(root, uid, account) {
  const key = await hkdf(root, 'account-metadata-encryption-v1');
  let bytes;
  try {
    bytes = await decrypt(key, { ciphertext: account.encrypted_metadata, nonce: account.metadata_nonce }, metadataAAD(uid, account));
    return JSON.parse(text(bytes));
  } finally { wipe(key, bytes); }
}
