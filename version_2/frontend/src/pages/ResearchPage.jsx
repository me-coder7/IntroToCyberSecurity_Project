import { useEffect, useState } from 'react';
import { fingerprint } from '../security/rootKey.js';
import { api } from '../api.js';
import { Notice, ModeBadge } from '../components.jsx';
import { PageHeader } from '../ui.jsx';
export default function ResearchPage({ session }) {
  const [current, setCurrent] = useState(''), [rows, setRows] = useState(null), [error, setError] = useState('');
  useEffect(() => { fingerprint(session.root).then(setCurrent); api('/accounts', undefined, session.token).then(setRows).catch(e => setError(e.message)); }, [session]);
  const env = session.envelope;
  const sms = env.auth_method === 'sms' || session.method === 'sms';
  const storage = [
    ['Master password', 'NOT STORED', 'Client input only'], ['AuthSalt', env.auth_salt ? 'STORED' : 'Absent', 'PUBLIC · 16 random bytes'],
    ['WebAuthn public credential', session.deviceVerified ? 'STORED' : 'Not verified in this session', 'PUBLIC verification material'],
    ['Second factor', sms ? 'SERVER ENCRYPTED; released only after OTP verification' : 'NOT STORED by application', sms ? 'Random 256-bit SMS factor; server secret outside SQLite' : env.mode === 'secure' ? 'Authenticator mediated PRF · private key never extracted' : 'User-held development key · copyable, no hardware protection'],
    ['K_MP / K_device / K_unlock', 'NOT STORED', 'SECRET · TEMPORARY'], ['Root key R', 'NO PLAINTEXT', 'ENCRYPTED wrapper stored'],
    ['K_site / K_metadata', 'NOT STORED', 'SECRET · TEMPORARY'], ['Website password', 'NOT STORED', 'Regenerated in client memory'],
    ['Account metadata', rows === null ? 'Loading…' : `${rows.length} encrypted record(s)`, 'AES-GCM authenticated'],
    ['AccountID / revision / versions', 'STORED when accounts exist', 'PUBLIC identifiers, integrity bound to metadata'],
    ['Recovery secret', 'NOT STORED by application', 'User-held offline kit'], ['Recovery wrapper', env.recovery_encrypted_root ? 'STORED' : 'Absent', 'ENCRYPTED with independent high-entropy recovery key'],
    ['Root demo fingerprint', 'STORED', 'PUBLIC · truncated SHA-256 · demo only'], ['Root authorization public key', 'STORED', 'PUBLIC · Ed25519 verification only'],
  ];
  return <section className="research stack"><PageHeader eyebrow="RESEARCH / CRYPTO TRACE" title="A stable root. A clear trail.">Follow the real key lifecycle without exposing secret values.</PageHeader><ModeBadge mode={env.mode} authentication={env.auth_method} method={session.method} />
    {sms ? <Notice>SMS fallback is active. The backend controls the protected stable factor; SMS/SIM-swap and server compromise are additional dependencies. OTP itself is never a key.</Notice> : env.mode === 'compatibility' && <Notice>Development factor emulation is active. The hardware possession claims below apply only to Secure PRF Mode.</Notice>}
    {env.auth_method === 'both' && <Notice>Both methods wrap the SAME R. Enabling SMS allows an independent fallback with a weaker server-assisted trust model, even if you logged in with a passkey.</Notice>}
    <div className="card trace-summary"><h3>Authentication method comparison</h3><div className="table-scroll"><table><thead><tr><th>Property</th><th>Passkey / WebAuthn — Recommended</th><th>SMS OTP — Fallback</th></tr></thead><tbody>{[
      ['User experience', 'Cross-device QR + phone unlock, or a local passkey', 'SMS verification code'],
      ['Possession proof', 'Authenticator credential', 'Phone-number / SMS access'],
      ['Stable crypto factor', 'Genuine WebAuthn PRF when supported', 'Server-protected random 256-bit factor'],
      ['Phishing resistance', 'Stronger; bound to manager origin', 'Weaker; codes can be relayed'],
      ['SIM-swap / SMS dependency', 'No SMS dependency', 'Yes'],
      ['Trust boundary', 'Authenticator-mediated secret', 'Backend + server secret + SMS provider'],
      ['Recommended', 'YES — PRF support must be observed', 'Fallback only; not equivalent security'],
    ].map(row => <tr key={row[0]}>{row.map((value, i) => <td key={i}>{value}</td>)}</tr>)}</tbody></table></div></div>
    <div className="card trace-summary"><h3>Root key lifecycle</h3><p>{session.traceEvent || 'Encrypted root recovered after client-side factor processing.'}</p>
      <div className="fingerprints"><div><small>Registration fingerprint · PUBLIC demo identifier</small><strong>{env.demo_fingerprint}</strong></div><div><small>Current unlocked fingerprint</small><strong data-testid="current-fingerprint">{current || 'Computing…'}</strong></div><b>{current && (current === env.demo_fingerprint ? 'MATCH ✓' : 'MISMATCH')}</b></div>
      <p>✓ 256-bit R held temporarily · Plaintext R: HIDDEN<br />✓ Master-password factor derived · {sms ? 'Verified SMS fallback factor' : 'Device factor'} obtained · HKDF unlock key derived<br />✓ AES-256-GCM root wrapper persisted · Plaintext R not persisted</p>
      <small>The fingerprint is stored solely for this comparison. It is not used for password derivation or authentication. The server stores a separate public authorization key.</small>
    </div>
    <div className="pipeline"><div className="trace-node"><h3>Master password</h3><p>Argon2id · 64 MiB · t=3 · p=2</p><code>K_MP [SECRET · hidden]</code><small>NOT STORED</small></div><div className="trace-node"><h3>{sms ? 'SMS fallback factor' : env.mode === 'secure' ? 'Device authenticator' : 'Development device key'}</h3><p>{sms ? 'OTP-authorized random factor · OTP never enters KDF' : env.mode === 'secure' ? 'WebAuthn PRF output observed' : 'Random 256-bit emulation · NOT PRF'}</p><code>{sms ? 'K_sms_factor' : 'K_device'} [SECRET · hidden]</code><small>{sms ? 'SERVER ASSISTED — WEAKER TRUST MODEL' : env.mode === 'secure' ? 'AUTHENTICATOR MEDIATED' : 'USER HELD · COPYABLE'}</small></div>
    <div className="trace-node wide"><h3>↓ HKDF(K_MP || {sms ? 'K_sms_factor' : 'K_device'})</h3><p>password-manager-root-unlock-v1</p><code>K_unlock [SECRET · hidden · NOT STORED]</code></div>
    <div className="trace-node wide"><h3>↓ AES-256-GCM authenticated decryption</h3><p>Encrypted root wrapper + public nonce → R</p><code>R [TEMPORARY · hidden · NO PLAINTEXT STORAGE]</code></div>
    <div className="trace-node"><h3>↓ HKDF → K_site</h3><p>AccountID + Revision + DerivationVersion</p><p>HMAC-SHA256 → Versioned formatter</p><code>Website password · NEVER STORED</code></div><div className="trace-node"><h3>↓ HKDF → K_metadata</h3><p>Independent account-metadata-encryption-v1 context</p><p>AES-GCM encrypts human-readable metadata and policy.</p><code>Metadata · ENCRYPTED · STORED</code></div></div>
    <div className="card trace-summary"><h3>Observed encrypted storage</h3><p>Root ciphertext (truncated): <code>{env.encrypted_root_key.slice(0, 18)}…</code><br />Crypto version: {env.crypto_version} · Recovery version: {env.recovery_crypto_version}</p><div className="table-scroll"><table><thead><tr><th>Value</th><th>Storage</th><th>Protection / scope</th></tr></thead><tbody>{storage.map(row => <tr key={row[0]}>{row.map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody></table></div><Notice error>{error}</Notice></div>
    <div className="card trace-summary"><h3>Version 1 → Version 2</h3><div className="table-scroll"><table><thead><tr><th>Property</th><th>Actual Version 1 baseline</th><th>Version 2</th></tr></thead><tbody>{[
      ['Root', 'Human M in U || D || M || S', 'Random 256-bit R'], ['Authentication', 'Development mobile OTP; no M verifier', 'Root proof after device + M unlock'],
      ['M changes', 'Different generation input → different output', 'Rewrap same R → same site output'], ['Username / domain edits', 'Derivation inputs (no edit API)', 'Editable encrypted metadata → same password'],
      ['Rotation', 'Immediate salt replacement', 'Candidate revision; explicit confirmation'], ['Recovery', 'No master-password recovery', 'Recover R with user-held high-entropy key'], ['Metadata', 'Plaintext U / D / S / L', 'Encrypted metadata; stable public AccountID'], ['Website passwords', 'Not stored', 'Not stored'],
    ].map(r => <tr key={r[0]}>{r.map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody></table></div><p className="muted">A compromised client can read runtime secrets. A stolen recovery key can recover R. Copying a generated password to a phishing site remains possible.</p></div>
  </section>;
}
