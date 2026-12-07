import { argon2id } from 'hash-wasm';
import { size, utf8, wipe } from './bytes.js';
export const ARGON2 = Object.freeze({ memorySize: 65536, iterations: 3, parallelism: 2, hashLength: 32 });
export async function masterKey(password, salt) {
  if (!password) throw Error('Master password required');
  size(salt, 16);
  const input = utf8(password);
  try { return await argon2id({ ...ARGON2, password: input, salt, outputType: 'binary' }); }
  finally { wipe(input); }
}
