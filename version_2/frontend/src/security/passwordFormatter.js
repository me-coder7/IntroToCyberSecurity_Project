import { hmac } from './hkdf.js';
import { utf8, join, u32, wipe } from './bytes.js';
export const DEFAULT_POLICY = Object.freeze({ length: 20, uppercase: true, lowercase: true, digits: true, symbols: true, allowed_symbols: '!@#$%&*+-=?' });
export function validatePolicy(p) {
  if (!Number.isInteger(p.length) || p.length < 8 || p.length > 128) throw Error('Password length must be 8–128');
  for (const name of ['uppercase', 'lowercase', 'digits', 'symbols']) if (typeof p[name] !== 'boolean') throw Error('Invalid policy flag');
  if (typeof p.allowed_symbols !== 'string' || !/^[!-/:-@[-`{-~]*$/.test(p.allowed_symbols) || new Set(p.allowed_symbols).size !== p.allowed_symbols.length) throw Error('Use unique printable ASCII punctuation for symbols');
  const groups = [p.uppercase && 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', p.lowercase && 'abcdefghijklmnopqrstuvwxyz', p.digits && '0123456789', p.symbols && p.allowed_symbols].filter(Boolean);
  if (!groups.length || (p.symbols && !p.allowed_symbols.length)) throw Error('Choose at least one nonempty character class');
  return groups;
}
export async function formatV1(material, policy) {
  const groups = validatePolicy(policy), alphabet = groups.join('');
  let block = new Uint8Array(), offset = 0, counter = 0;
  async function nextByte() {
    if (offset === block.length) { wipe(block); block = await hmac(material, join(utf8('password-format-v1'), u32(counter++))); offset = 0; }
    return block[offset++];
  }
  async function sample(n) {
    const limit = 256 - (256 % n);
    let b; do { b = await nextByte(); } while (b >= limit);
    return b % n;
  }
  try {
    // Rejection of complete strings gives uniform sampling over strings satisfying every enabled class.
    for (let attempt = 0; attempt < 100000; attempt++) {
      let password = '';
      for (let i = 0; i < policy.length; i++) password += alphabet[await sample(alphabet.length)];
      if (groups.every(g => [...password].some(c => g.includes(c)))) return password;
    }
    throw Error('Policy sampling limit reached');
  } finally { wipe(block); }
}
