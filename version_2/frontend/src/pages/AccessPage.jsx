import { useState, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api.js';
import { Field, Button, Notice, ModeBadge, copy, downloadKit } from '../components.jsx';
import { random, b64, wipe } from '../security/bytes.js';
import { registerDevice, finishRegistration, unlock, recoveryStart, finishRecovery } from '../security/workflows.js';
import { beginUnlock } from '../security/workflows.js';
import SMSChallenge from '../SMSChallenge.jsx';
import { Icon } from '../ui.jsx';
import PasskeyHelp from '../PasskeyHelp.jsx';

export default function AccessPage({ action, onAuthenticated }) {
  const [handle, setHandle] = useState(''), [mp, setMP] = useState(''), [confirm, setConfirm] = useState('');
  const [secret, setSecret] = useState(''), [compatKey, setCompatKey] = useState('');
  const [mode, setMode] = useState('secure'), [flow, setFlow] = useState(null), [probe, setProbe] = useState(null);
  const [authentication, setAuthentication] = useState('passkey'), [smsVerified, setSmsVerified] = useState(false);
  const [smsAttempt, setSmsAttempt] = useState(0);
  const smsFactor = useRef(null);
  const [stage, setStage] = useState('identity'), [pending, setPending] = useState(null);
  const [saved, setSaved] = useState(false), [savedDevice, setSavedDevice] = useState(false);
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [notice, setNotice] = useState('');
  const [passkeyIssue, setPasskeyIssue] = useState(false);
  const prfSalt = useRef(random(32)), factor = useRef(null), recovered = useRef(null), pendingRef = useRef(null);
  const isLogin = action === 'login', isRecovery = action === 'recover';
  useEffect(() => () => { wipe(factor.current, smsFactor.current, recovered.current, pendingRef.current?.root); }, []);

  const inFlight = useRef(false);
  async function run(fn) { if (inFlight.current) return; inFlight.current = true; setBusy(true); setError(''); setPasskeyIssue(false); try { await fn(); } catch (e) { setError(e.message); setPasskeyIssue(e.name === 'PasskeyError'); } finally { inFlight.current = false; setBusy(false); } }
  async function begin(e) {
    e.preventDefault();
    await run(async () => {
      if (isLogin) {
        if (authentication === 'sms' && !smsVerified) throw Error('Send and verify your SMS code first');
        const result = await unlock(handle, mp, compatKey, authentication === 'sms' ? { flow, smsFactor: smsFactor.current } : {});
        wipe(smsFactor.current); smsFactor.current = null;
        setMP(''); setCompatKey(''); onAuthenticated(result); return;
      }
      if (mp.length < 12 || mp !== confirm) throw Error('Use at least 12 characters and matching master passwords');
      if (isRecovery) {
        const result = await recoveryStart(handle, secret);
        recovered.current = result.root; setFlow(result.flow); setSecret('');
      } else setFlow(await api('/register/start', { handle }));
      setStage('device');
    });
  }
  async function verifyDevice() {
    await run(async () => {
      wipe(factor.current); factor.current = null;
      const result = await registerDevice(flow, prfSalt.current);
      setProbe(result); factor.current = result.device;
      setNotice(result.prf_supported ? 'WebAuthn verified. PRF output obtained in a subsequent authentication ceremony.' : 'WebAuthn verified. PRF unsupported: Secure Mode cannot continue. You may explicitly select Research Compatibility Mode.');
    });
  }
  function selectMode(next) {
    setMode(next); setSavedDevice(false);
    if (next === 'compatibility') {
      wipe(factor.current); factor.current = random(32); setCompatKey(b64(factor.current));
    } else { wipe(factor.current); factor.current = null; setCompatKey(''); setProbe(null); }
  }
  function selectAuthentication(next) {
    setAuthentication(next); setSmsVerified(false); wipe(smsFactor.current); smsFactor.current = null;
    if (isLogin) { setFlow(null); return; }
    selectMode(next === 'sms' ? 'compatibility' : 'secure');
    // SMS fallback never requires or exports a development device key.
    if (next === 'sms') { wipe(factor.current); factor.current = null; setCompatKey(''); }
  }
  async function finish() {
    await run(async () => {
      if (authentication !== 'sms' && !factor.current) throw Error('Obtain the device factor first');
      if (authentication === 'legacy' && mode === 'compatibility' && !savedDevice) throw Error('Save the development device key and acknowledge its limitations');
      if (['sms', 'both'].includes(authentication) && !smsVerified) throw Error('Verify SMS first');
      const result = isRecovery
        ? await finishRecovery(flow, recovered.current, mp, factor.current, mode, prfSalt.current, authentication, smsFactor.current)
        : await finishRegistration(flow, mp, factor.current, mode, prfSalt.current, authentication, smsFactor.current);
      result.deviceVerified = !!probe?.webauthn_verified;
      result.prfSupported = mode === 'secure' && !!probe?.prf_supported;
      result.traceEvent = isRecovery ? 'Same root recovered and rewrapped; recovery key rotated' : 'Cryptographically random 256-bit root generated and wrapped';
      if (isRecovery) recovered.current = null; // Ownership moves to the pending session.
      pendingRef.current = result; setPending(result); setMP(''); setConfirm('');
      wipe(factor.current, smsFactor.current); factor.current = null; smsFactor.current = null; setStage('recovery-kit');
    });
  }
  function openVault() {
    const result = { ...pending }; delete result.recoverySecret;
    pendingRef.current = null; setPending(null); setCompatKey(''); onAuthenticated(result);
  }
  const title = isLogin ? 'Welcome back.' : isRecovery ? 'A fresh start. The same vault.' : 'Your passwords. Your control.';
  return <section className="access-layout">
    <div className="access-intro"><span className="auth-emblem"><Icon name="lock" size={38} /></span><p className="eyebrow">A LITTLE LESS TO REMEMBER</p><h2>{title}</h2>
      <p>{isRecovery ? 'Use your saved recovery key to restore access and set a new master password.' : 'Unique passwords for every account, generated when you need them. Your master password and chosen authentication method protect access.'}</p>
      <div className="auth-points"><span><Icon name="shield" />Encrypted vault</span><span><Icon name="key" />Passwords never stored</span></div>
    </div>
    <div className="card access-card">
      <div><p className="eyebrow">{stage === 'identity' ? 'LET’S GET STARTED' : stage === 'device' ? 'PROTECT YOUR VAULT' : 'ONE LAST STEP'}</p><h2 className="step-label">{isLogin ? 'Login' : isRecovery ? 'Recovery' : 'Registration'}</h2></div>
      {stage === 'identity' && <form onSubmit={begin} className="stack">
        <Field label="User identifier" value={handle} disabled={isLogin && smsVerified} onChange={e => setHandle(e.target.value)} required minLength={3} maxLength={128} pattern="[a-zA-Z0-9@._+\-]+" autoComplete="username" placeholder="e.g. research-alice" />
        {isRecovery && <Field label="Recovery key" type="password" value={secret} onChange={e => setSecret(e.target.value)} autoComplete="off" required />}
        <Field label={isRecovery ? 'New master password' : 'Master password'} type="password" value={mp} onChange={e => setMP(e.target.value)} autoComplete="off" minLength={isLogin ? 1 : 12} required />
        {!isLogin && <Field label="Confirm master password" type="password" value={confirm} onChange={e => setConfirm(e.target.value)} autoComplete="off" required />}
        {isLogin && <><label>Unlock Using<select value={authentication} disabled={busy || smsVerified} onChange={e => selectAuthentication(e.target.value)}><option value="passkey">Passkey / Phone — Recommended</option><option value="sms">SMS OTP — Fallback / weaker trust model</option><option value="legacy">Existing development device key</option></select></label>
          {authentication === 'sms' ? <><SMSChallenge key={`${handle}-${smsAttempt}`} ensureFlow={async () => { const current = await beginUnlock(handle, 'sms'); setFlow(current); return current; }} onVerified={(value, current) => { wipe(smsFactor.current); smsFactor.current = value; setFlow(current); setSmsVerified(true); }} />
          <Button type="button" kind="quiet" disabled={busy} onClick={() => { wipe(smsFactor.current); smsFactor.current = null; setFlow(null); setSmsVerified(false); setSmsAttempt(a => a+1); }}>Restart SMS verification</Button></> : <>
          {authentication === 'legacy' ? <><Field label="Development device key (Compatibility Mode only)" type="password" value={compatKey} onChange={e => setCompatKey(e.target.value)} autoComplete="off" required /><small>Use the saved key from your older development account. This copyable factor is not WebAuthn PRF.</small></> : <small>Use your phone, Windows Hello or another compatible passkey. Secure mode requires verified PRF support.</small>}</>}</>}
        <Button disabled={busy}>{busy ? 'Working…' : isLogin ? 'Verify device & unlock' : isRecovery ? 'Recover R & set up device' : 'Continue to device registration'}</Button>
      </form>}
      {stage === 'device' && <div className="stack">
        <label>Choose Authentication Method<select value={authentication} disabled={busy || smsVerified || !!factor.current && mode === 'secure'} onChange={e => selectAuthentication(e.target.value)}><option value="passkey">Passkey / Phone — Recommended</option><option value="sms">Mobile SMS OTP — Fallback</option><option value="both">Enable Both — same root; SMS fallback weakens protection</option><option value="legacy">Advanced: development key only</option></select></label>
        {authentication !== 'sms' && <label>Device mode<select value={mode} disabled={busy || authentication === 'both'} onChange={e => { setAuthentication(e.target.value === 'compatibility' ? 'legacy' : 'passkey'); selectMode(e.target.value); }}><option value="secure">Secure PRF Mode</option><option value="compatibility">Research Compatibility Mode (development only)</option></select></label>}
        <ModeBadge mode={mode} authentication={authentication} />
        {mode === 'secure' ? <><p>Register a cross-device passkey, then test its PRF output. If the browser offers a QR, scan it using your phone's passkey interface and unlock the phone. Your authenticator private key stays with the authenticator.</p><Button disabled={busy || !!factor.current} onClick={verifyDevice}>Register device & test PRF</Button></> : authentication === 'legacy' ? <>
          <Notice>Development emulation only. This downloadable secret is copyable and has no hardware protection. It is excluded from Secure Mode security claims.</Notice>
          <Field label="New development device key — save now" readOnly value={compatKey} />
          <Button kind="secondary" disabled={busy} onClick={() => downloadKit('v2-development-device-key.txt', `RESEARCH COMPATIBILITY MODE ONLY\nIdentifier: ${handle}\nDevelopment device key: ${compatKey}\nCopyable development factor; not WebAuthn PRF. Keep separately from your master password.\n`)}>Download development device key</Button>
          <label className="check"><input type="checkbox" checked={savedDevice} onChange={e => setSavedDevice(e.target.checked)} />I saved the development device key and understand this is not genuine PRF security.</label>
        </> : null}
        {['sms', 'both'].includes(authentication) && <SMSChallenge ensureFlow={async () => flow} enrollment onVerified={value => { wipe(smsFactor.current); smsFactor.current = value; setSmsVerified(true); }} disabled={busy} />}
        {authentication === 'sms' ? <dl className="status-grid"><dt>Phone verification</dt><dd>{smsVerified ? 'Verified' : 'Not verified'}</dd><dt>Protection</dt><dd>SMS fallback + master password</dd></dl> : <dl className="status-grid"><dt>Device registered</dt><dd>{probe?.webauthn_verified ? 'Yes' : 'No'}</dd><dt>WebAuthn</dt><dd>{probe?.webauthn_verified ? 'Verified' : 'Not verified'}</dd><dt>PRF support</dt><dd>{probe ? probe.prf_supported ? 'Supported (output observed)' : 'Unsupported (no output)' : 'Not tested'}</dd></dl>}
        <Button disabled={busy || (authentication !== 'sms' && !factor.current) || (authentication === 'legacy' && !savedDevice) || (['sms', 'both'].includes(authentication) && !smsVerified)} onClick={finish}>{busy ? 'Encrypting…' : isRecovery ? 'Rewrap same R' : 'Generate & encrypt 256-bit R'}</Button>
      </div>}
      {stage === 'recovery-kit' && pending && <div className="stack">
        {isRecovery && <Notice>Root Key recovered. Your old master password was not recovered. Existing website passwords remain reproducible.</Notice>}
        <ModeBadge mode={pending.envelope.mode} authentication={pending.envelope.auth_method} /><h3>Recovery key generated — save once</h3>
        <Field label="Recovery key" value={pending.recoverySecret} readOnly />
        <Button kind="secondary" onClick={() => run(async () => { await copy(pending.recoverySecret); setNotice('Recovery key copied. Save it offline.'); })}>Copy recovery key</Button>
        <Button kind="secondary" onClick={() => downloadKit('v2-recovery-kit.txt', `Version 2 Recovery Kit\nIdentifier: ${handle}\nRecovery key: ${pending.recoverySecret}\nRecover at /recover. Choose a new master password and register a new device. The previous recovery key is invalidated after successful recovery.\nKeep offline: this key alone can recover your vault root. No root key is included in this kit.\n`)}>Download recovery kit</Button>
        <p>Root fingerprint: <strong data-testid="registration-fingerprint">{pending.envelope.demo_fingerprint}</strong><br />Plaintext R: HIDDEN. Encrypted root persisted.</p>
        <label className="check"><input type="checkbox" checked={saved} onChange={e => setSaved(e.target.checked)} />I saved this recovery key. Losing my master password and recovery key may make recovery impossible; losing the device without recovery can also lock me out.</label>
        <Button disabled={!saved} onClick={openVault}>Open accounts</Button>
      </div>}
      <Notice>{notice}</Notice><Notice error>{error}</Notice>
      {stage !== 'recovery-kit' && mode === 'secure' && !['sms', 'legacy'].includes(authentication) && <PasskeyHelp expanded={passkeyIssue} />}
      <nav className="switch-link"><Link to="/login">Login</Link> · <Link to="/register">Register</Link> · <Link to="/recover">Forgot master password / lost device</Link></nav>
    </div>
  </section>;
}
