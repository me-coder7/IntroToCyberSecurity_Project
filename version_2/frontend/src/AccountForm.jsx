import { useState } from 'react';
import { Field, Button } from './components.jsx';
import { DEFAULT_POLICY, validatePolicy } from './security/passwordFormatter.js';
import { policyLabel } from './vaultView.js';
export default function AccountForm({ initial, busy, onSave, onCancel }) {
  const [display, setDisplay] = useState(initial?.display_name || ''), [username, setUsername] = useState(initial?.username || ''), [domain, setDomain] = useState(initial?.domain || '');
  const [policy, setPolicy] = useState({ ...(initial?.policy || DEFAULT_POLICY) }), [error, setError] = useState('');
  async function submit(e) { e.preventDefault(); setError(''); try { validatePolicy(policy); await onSave({ display_name: display, username, domain, policy }); } catch (e) { setError(e.message); } }
  return <form className="stack" onSubmit={submit}>
    <Field label={initial ? 'Edit display name' : 'Display name'} value={display} onChange={e => setDisplay(e.target.value)} required maxLength={128} />
    <Field label={initial ? 'Edit username' : 'Website user ID'} value={username} onChange={e => setUsername(e.target.value)} required maxLength={256} />
    <Field label={initial ? 'Edit domain' : 'Domain'} value={domain} onChange={e => setDomain(e.target.value)} required maxLength={256} />
    {initial ? <p className="muted">{policyLabel(policy)}. Editing these details preserves the password. Create a new account for a different policy.</p> : <><Field label="Password length" type="number" value={policy.length} min="8" max="128" onChange={e => setPolicy({ ...policy, length: Number(e.target.value) })} required /><fieldset><legend>Password policy</legend><div className="policy-checks">{['uppercase', 'lowercase', 'digits', 'symbols'].map(k => <label className="check" key={k}><input type="checkbox" checked={policy[k]} onChange={e => setPolicy({ ...policy, [k]: e.target.checked })} />{k[0].toUpperCase() + k.slice(1)}</label>)}</div><Field label="Allowed symbols" value={policy.allowed_symbols} onChange={e => setPolicy({ ...policy, allowed_symbols: e.target.value })} maxLength={32} /></fieldset></>}
    {error && <p role="alert" className="notice notice--error">{error}</p>}<div className="button-row"><Button disabled={busy}>{busy ? 'Saving…' : initial ? 'Save metadata' : 'Add account'}</Button><Button type="button" kind="secondary" disabled={busy} onClick={onCancel}>Cancel</Button></div>
  </form>;
}
