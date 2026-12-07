import { useState, useRef, useEffect } from 'react';
import { Field, Button, Notice } from '../components.jsx';
import { changeMaster, beginUnlock } from '../security/workflows.js';
import { wipe } from '../security/bytes.js';
import SMSChallenge from '../SMSChallenge.jsx';
import { PageHeader } from '../ui.jsx';
export default function ChangeMasterPage({ session, onUpdated }) {
  const [old, setOld] = useState(''), [next, setNext] = useState(''), [confirm, setConfirm] = useState(''), [device, setDevice] = useState('');
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [notice, setNotice] = useState('');
  const sms = useRef(null), [verified, setVerified] = useState(false), [attempt, setAttempt] = useState(0);
  const inFlight = useRef(false);
  const hasSMS = ['sms', 'both'].includes(session.envelope.auth_method);
  useEffect(() => () => wipe(sms.current?.smsFactor), []);
  async function submit(e) {
    e.preventDefault(); if (inFlight.current) return; inFlight.current = true; setBusy(true); setError('');
    try {
      if (next.length < 12 || next !== confirm) throw Error('Use matching new passwords of at least 12 characters');
      const updated = await changeMaster(session, old, next, device, sms.current || {});
      onUpdated(updated); setNotice('Master password updated. Same R rewrapped. Root Key unchanged ✓ Website passwords unchanged ✓');
    } catch (e) { setError(e.message); }
    finally { inFlight.current = false; wipe(sms.current?.smsFactor); sms.current = null; setVerified(false); setAttempt(a => a+1); setOld(''); setNext(''); setConfirm(''); setDevice(''); setBusy(false); }
  }
  return <section className="narrow card access-card"><PageHeader eyebrow="SECURITY" title="Change master password">Verify your current password and authentication method. Existing website passwords will stay the same.</PageHeader><form className="stack" onSubmit={submit}>
    <Field label="Old master password" type="password" value={old} onChange={e => setOld(e.target.value)} autoComplete="off" required />
    <Field label="New master password" type="password" value={next} onChange={e => setNext(e.target.value)} autoComplete="off" minLength={12} required />
    <Field label="Confirm new master password" type="password" value={confirm} onChange={e => setConfirm(e.target.value)} autoComplete="off" required />
    {session.envelope.mode === 'compatibility' && !hasSMS && <Field label="Development device key" type="password" value={device} onChange={e => setDevice(e.target.value)} autoComplete="off" required />}
    {hasSMS && <><p>All enabled wrappers must be re-encrypted with your new master password. Verify SMS; when both methods are enabled, your passkey will also be requested.</p><SMSChallenge key={attempt} ensureFlow={() => beginUnlock(session.handle, 'sms')} onVerified={(factor, flow) => { sms.current = { smsFactor: factor, flow }; setVerified(true); }} disabled={busy} /></>}
    <Button disabled={busy || hasSMS && !verified}>{busy ? 'Verifying & rewrapping…' : 'Verify device & change master password'}</Button>
  </form><Notice>{notice}</Notice><Notice error>{error}</Notice></section>;
}
