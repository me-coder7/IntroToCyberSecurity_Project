export const utf8 = s => new TextEncoder().encode(s);
export const text = b => new TextDecoder('utf-8', { fatal: true }).decode(b);
export const random = (n = 32) => crypto.getRandomValues(new Uint8Array(n));
export const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replaceAll('+', '-').replaceAll('/', '_').replaceAll('=', '');
export function unb64(s) {
  if (typeof s !== 'string' || !/^[A-Za-z0-9_-]+$/.test(s)) throw Error('Invalid base64url');
  return Uint8Array.from(atob(s.replaceAll('-', '+').replaceAll('_', '/')), c => c.charCodeAt(0));
}
export function join(...parts) {
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let offset = 0;
  for (const p of parts) { out.set(p, offset); offset += p.length; }
  return out;
}
export function u32(n) {
  if (!Number.isInteger(n) || n < 0 || n > 0xffffffff) throw Error('Invalid uint32');
  const b = new Uint8Array(4); new DataView(b.buffer).setUint32(0, n); return b;
}
export const wipe = (...values) => values.forEach(v => v instanceof Uint8Array && v.fill(0));
export function size(b, n) { if (b.length !== n) throw Error(`Expected ${n} bytes`); return b; }
