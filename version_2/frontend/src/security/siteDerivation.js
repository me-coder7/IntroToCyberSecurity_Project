import { hkdf, hmac } from './hkdf.js';
import { utf8, join, unb64, size, u32, wipe } from './bytes.js';
import { formatV1 } from './passwordFormatter.js';
export const derivationInput = a => join(utf8('account-password-v1'), size(unb64(a.account_id), 16), u32(a.revision), u32(a.derivation_version));
async function deriveV1(root, account) {
  const key = await hkdf(root, 'site-password-generation-v1');
  try { return await hmac(key, derivationInput(account)); } finally { wipe(key); }
}
const derivations = new Map([[1, deriveV1]]), formats = new Map([[1, formatV1]]);
export async function sitePassword(root, account, policy) {
  const derive = derivations.get(account.derivation_version), format = formats.get(account.format_version);
  if (!derive || !format) throw Error('Unsupported derivation or format version; no automatic migration');
  const material = await derive(root, account);
  try { return await format(material, policy); } finally { wipe(material); }
}
