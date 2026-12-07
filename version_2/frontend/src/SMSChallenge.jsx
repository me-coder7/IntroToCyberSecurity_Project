import { useEffect, useRef, useState } from 'react';
import { api } from './api.js';
import { Field, Button, Notice } from './components.jsx';
import { verifySMS } from './security/workflows.js';

export default function SMSChallenge({ ensureFlow, enrollment = false, onVerified, disabled = false }) {
  const [config, setConfig] = useState(null), [country, setCountry] = useState('+91'), [mobile, setMobile] = useState('');
  const [code, setCode] = useState(''), [flow, setFlow] = useState(null), [sent, setSent] = useState(false);
  const [phase, setPhase] = useState('idle'), [error, setError] = useState(''), [notice, setNotice] = useState('');
  const [retryAt, setRetryAt] = useState(0), [now, setNow] = useState(Date.now);
  const inFlight = useRef(false);
  const busy = phase === 'sending' || phase === 'verifying', verified = phase === 'approved';
  const remaining = Math.max(0, Math.ceil((retryAt - now) / 1000));
  useEffect(() => { api('/auth/config').then(setConfig).catch(e => setError(e.message)); }, []);
  useEffect(() => {
    if (!retryAt) return;
    // Use an absolute deadline: throttled/background tabs resume at the right value.
    const tick = () => { const time = Date.now(); setNow(time); if (time >= retryAt) clearInterval(timer); };
    const timer = setInterval(tick, 250);
    tick(); document.addEventListener('visibilitychange', tick);
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', tick); };
  }, [retryAt]);
  function cooldown(seconds) {
    const duration = Math.max(0, Math.min(3600, Number(seconds) || 0)), time = Date.now();
    setNow(time); setRetryAt(time + duration * 1000);
  }
  async function run(working, fn) {
    if (inFlight.current) return;
    inFlight.current = true; setPhase(working); setError('');
    try { await fn(); }
    catch (e) { if (e.retryAfterSeconds) cooldown(e.retryAfterSeconds); setError(e.message); setPhase('error'); }
    finally { inFlight.current = false; }
  }
  async function send() {
    if (remaining > 0 || verified) return;
    await run('sending', async () => {
      if (enrollment && !mobile.trim()) throw Error('Enter your mobile number before sending an OTP.');
      if (enrollment && !/^\+[1-9][0-9]{0,2}$/.test(country)) throw Error('Enter a country code such as +91.');
      const current = flow || await ensureFlow();
      setFlow(current);
      const response = await api('/sms/send', { ticket: current.ticket, ...(enrollment ? { country_code: country, mobile_number: mobile } : {}) });
      cooldown(response.resend_after_seconds ?? config?.resend_after_seconds ?? 30);
      setCode(''); setSent(true); setPhase('code_sent'); setNotice(response.message + ' Destination: ' + response.destination);
    });
  }
  async function verify() {
    if (verified) return;
    await run('verifying', async () => {
      if (!/^[0-9]{6}$/.test(code)) throw Error('Enter the six-digit verification code.');
      const factor = await verifySMS(flow, code);
      onVerified(factor, flow); setCode(''); setPhase('approved'); setNotice('Phone verified. Continue below to finish registration or unlock your vault.');
    });
  }
  const sendLabel = phase === 'sending' ? 'Sending OTP…' : remaining > 0 ? `${sent ? 'Resend' : 'Send'} OTP in ${remaining}s` : sent ? 'Resend OTP' : 'Send OTP';
  return <fieldset className="sms-challenge" data-state={phase} aria-busy={busy} disabled={disabled || busy || verified}>
    <legend>Mobile SMS OTP — fallback</legend>
    <Notice>{config?.label || 'Loading OTP provider…'}</Notice>
    <small>Phone-number authentication has weaker phishing/SIM-swap protection and depends on the server. The code is never used as an encryption key.</small>
    {enrollment && <><Field label="Country Code" value={country} onChange={e => setCountry(e.target.value)} maxLength={4} pattern="\+[1-9][0-9]{0,2}" disabled={sent} />
      <Field label="Mobile Number" value={mobile} onChange={e => setMobile(e.target.value)} inputMode="tel" pattern="\+?[0-9]{6,15}" maxLength={16} placeholder="10 digits for India, or full +91… number" disabled={sent} /></>}
    {!enrollment && <small>OTP will go only to your previously enrolled phone.</small>}
    <Button type="button" kind="secondary" onClick={send} disabled={!config || busy || verified || remaining > 0}>{sendLabel}</Button>
    {sent && <><Field label="SMS verification code" value={code} onChange={e => setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" maxLength={6} />
      <Button type="button" onClick={verify} disabled={busy || !/^[0-9]{6}$/.test(code)}>{phase === 'verifying' ? 'Verifying OTP…' : 'Verify OTP'}</Button></>}
    <Notice>{notice}</Notice><Notice error>{error}</Notice>
  </fieldset>;
}
