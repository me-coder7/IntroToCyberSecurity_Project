import { useEffect, useRef, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../api.js';
import { Button, Notice, copy } from '../components.jsx';
import { Icon, SummaryCard, EmptyState, Dialog, protection } from '../ui.jsx';
import AccountForm from '../AccountForm.jsx';
import PasswordDisplay from '../PasswordDisplay.jsx';
import { filterAccounts, policyLabel, updatedLabel } from '../vaultView.js';
import { b64, random } from '../security/bytes.js';
import { encryptMetadata, decryptMetadata } from '../security/metadataCrypto.js';
import { sitePassword } from '../security/siteDerivation.js';

const publicAccount = a => ({ account_id: a.account_id, revision: a.revision, derivation_version: a.derivation_version, format_version: a.format_version });
export default function AccountsPage({ session }) {
  const [accounts, setAccounts] = useState([]), [id, setID] = useState(''), [loaded, setLoaded] = useState(false);
  const [query, setQuery] = useState(''), [filter, setFilter] = useState('all'), [editing, setEditing] = useState(null), [deleting, setDeleting] = useState(null);
  const [generated, setGenerated] = useState(''), [candidate, setCandidate] = useState(null);
  const [error, setError] = useState(''), [notice, setNotice] = useState(''), [busy, setBusy] = useState(false);
  const inFlight = useRef(false), [params, setParams] = useSearchParams();
  const selected = accounts.find(a => a.account_id === id), adding = params.get('add') === '1';
  const visible = filterAccounts(accounts, query, filter);
  async function run(fn) {
    if (inFlight.current) return;
    inFlight.current = true; setBusy(true); setError('');
    try { await fn(); } catch (e) { setError(e.message); } finally { inFlight.current = false; setBusy(false); }
  }
  async function load() {
    const rows = await api('/accounts', undefined, session.token);
    const decrypted = await Promise.all(rows.map(async a => ({ ...a, metadata: await decryptMetadata(session.root, session.user_id, a) })));
    // Authenticate every record before rendering any decrypted metadata.
    setAccounts(decrypted); setID(decrypted[0]?.account_id || ''); setLoaded(true);
  }
  useEffect(() => { run(load); }, []);
  useEffect(() => { if (!generated) return; const t = setTimeout(() => setGenerated(''), 60000); return () => clearTimeout(t); }, [generated]);
  function select(a) { setID(a.account_id); setGenerated(''); setCandidate(null); setNotice(''); setError(''); }
  async function add(metadata) {
    await run(async () => {
      const a = { account_id: b64(random(16)), revision: 0, derivation_version: 1, format_version: 1 };
      const timestamp = new Date().toISOString(); metadata = { ...metadata, created_at: timestamp, updated_at: timestamp };
      const encrypted = await encryptMetadata(session.root, session.user_id, a, metadata);
      const row = await api('/accounts', { ...a, ...encrypted }, session.token);
      const saved = { ...row, metadata }; setAccounts(old => [...old, saved]); select(saved); setParams({}); setNotice('Account added. Your password will be generated only when you need it.');
    });
  }
  function replace(row, metadata) { setAccounts(old => old.map(a => a.account_id === row.account_id ? { ...row, metadata } : a)); }
  async function generate(rotate = false) {
    await run(async () => {
      const a = rotate ? { ...selected, revision: selected.revision + 1 } : candidate || selected;
      setGenerated(await sitePassword(session.root, a, selected.metadata.policy));
      if (rotate) { setCandidate(a); setNotice('Candidate only. Update the external website before confirming. Your current revision has not changed.'); }
    });
  }
  async function commit() {
    await run(async () => {
      const metadata = { ...selected.metadata, updated_at: new Date().toISOString() };
      const encrypted = await encryptMetadata(session.root, session.user_id, candidate, metadata);
      const row = await api(`/accounts/${id}/rotate`, { ...publicAccount(candidate), ...encrypted, expected_record_version: selected.record_version, confirmed: true }, session.token);
      replace(row, metadata); setCandidate(null); setGenerated(''); setNotice('Confirmed revision committed. Regenerate the new password whenever needed.');
    });
  }
  async function edit(data) {
    await run(async () => {
      const metadata = { ...editing.metadata, ...data, updated_at: new Date().toISOString() };
      const encrypted = await encryptMetadata(session.root, session.user_id, editing, metadata);
      const row = await api(`/accounts/${editing.account_id}`, { ...publicAccount(editing), ...encrypted, expected_record_version: editing.record_version }, session.token, 'PUT');
      replace(row, metadata); setEditing(null); setNotice('Metadata updated. AccountID, revision, policy, and password remain unchanged.');
    });
  }
  async function remove() {
    await run(async () => {
      await api(`/accounts/${deleting.account_id}`, { expected_record_version: deleting.record_version, confirmed: true }, session.token, 'DELETE');
      const remaining = accounts.filter(a => a.account_id !== deleting.account_id); setAccounts(remaining);
      if (id === deleting.account_id) { setID(remaining[0]?.account_id || ''); setGenerated(''); setCandidate(null); }
      setDeleting(null); setNotice('Account metadata and revision state deleted.');
    });
  }
  return <section className="vault-page stack-lg">
    <section className="hero"><div><p className="eyebrow">YOUR PERSONAL PASSWORD VAULT</p><h1>Your digital life,<br /><em>under your control.</em></h1><p>Generate unique passwords for every account.<br />Derived on demand. Never stored.</p><Link className="button button--secondary" to="/security"><Icon />Security overview</Link></div><div className="hero-art" aria-hidden="true"><div className="orbit" /><div className="orbit orbit-two" /><span className="hero-lock"><Icon name="lock" size={52} /></span><span className="hero-chip"><Icon name="key" size={16} />One stable root</span></div></section>
    <div className="summary-grid"><SummaryCard label="Saved accounts" value={loaded ? accounts.length : '…'} icon="globe">Encrypted account metadata</SummaryCard><SummaryCard label="Root key" value={`${session.root.length * 8}-bit`} icon="key">Stable across master password changes</SummaryCard><SummaryCard label="Protection" value={protection(session)} action={<Link className="text-link" to="/security">Review <Icon name="arrow" size={15} /></Link>} /></div>
    <section className="card vault-table"><div className="section-heading"><div><p className="eyebrow">YOUR VAULT</p><h2>Accounts</h2><p className="muted">A quieter place for your digital essentials.</p></div><Link className="button" to="/accounts?add=1"><Icon name="plus" size={18} />New account</Link></div>
      <div className="table-tools"><label className="search-field"><Icon name="search" /><input aria-label="Search accounts" placeholder="Search websites, domains or usernames" value={query} onChange={e => setQuery(e.target.value)} /></label><label className="filter-field"><span className="sr-only">Filter accounts</span><select aria-label="Filter accounts" value={filter} onChange={e => setFilter(e.target.value)}><option value="all">All accounts</option><option value="recent">Recently updated</option><option value="revised">Revision changed</option><option value="symbols">Symbols enabled</option><option value="no-symbols">No symbols</option><option value="az">A–Z</option></select></label></div>
      {!loaded ? <div className="empty-state" role="status">{error ? 'Account list unavailable.' : 'Loading your encrypted vault…'}</div> : visible.length ? <div className="table-scroll"><table className="account-table"><thead><tr>{['Website', 'Username', 'Policy', 'Revision', 'Updated', 'Actions'].map(v => <th key={v}>{v}</th>)}</tr></thead><tbody>{visible.map(a => <tr key={a.account_id} className={id === a.account_id ? 'selected-row' : ''}><td><button className="website-button" disabled={busy || !!candidate} onClick={() => select(a)}><span className="site-avatar">{a.metadata.display_name.slice(0, 1).toUpperCase()}</span><span><strong>{a.metadata.display_name}</strong><small>{a.metadata.domain}</small></span></button></td><td>{a.metadata.username}</td><td><span className="policy-pill">{policyLabel(a.metadata.policy)}</span></td><td>{a.revision}</td><td>{updatedLabel(a.metadata.updated_at)}</td><td><div className="row-actions"><Button kind="icon" aria-label={`Edit ${a.metadata.display_name}`} title="Edit account" disabled={busy || !!candidate} onClick={() => setEditing(a)}><Icon name="edit" size={18} /></Button><Button kind="icon-danger" aria-label={`Delete ${a.metadata.display_name}`} title="Delete account" disabled={busy || !!candidate} onClick={() => setDeleting(a)}><Icon name="trash" size={18} /></Button></div></td></tr>)}</tbody></table></div> : <EmptyState title={accounts.length ? query ? `No accounts match "${query}"` : 'No accounts match this filter' : 'Your vault starts here'} action={accounts.length > 0 && <Button kind="secondary" onClick={() => { setQuery(''); setFilter('all'); }}>Clear search</Button>}>{accounts.length ? 'Try another search or choose All accounts.' : 'Choose New account to save your first website and password policy.'}</EmptyState>}
    </section>
    {selected && <section className="card generator-card"><div className="section-heading"><div><p className="eyebrow">GENERATE ON DEMAND</p><h2>{selected.metadata.display_name}</h2><p className="muted">{selected.metadata.username} · {selected.metadata.domain}</p></div><span className="status-badge">Revision <span data-testid="revision">{selected.revision}</span></span></div><p className="muted">{policyLabel(selected.metadata.policy)}</p>
      <div className="button-row"><Button disabled={busy} onClick={() => generate(false)}>{busy ? 'Working…' : candidate ? 'Regenerate candidate' : 'Generate password'}</Button><Button kind="secondary" disabled={busy || !!candidate || selected.revision >= 4294967295} onClick={() => generate(true)}>Change password</Button><Button kind="quiet" disabled={busy || !!candidate} onClick={() => setEditing(selected)}>Edit display metadata</Button></div>
      {candidate && <div className="rotation-panel"><ol className="step-indicator"><li className="active">1. Candidate generated</li><li>2. Update website</li><li>3. Confirm & commit</li></ol><h3>Revision {selected.revision} → Candidate revision {candidate.revision}</h3><p>Copy the candidate below and update the password on the external website. Confirm only after the website accepts it.</p><div className="button-row"><Button disabled={busy} onClick={commit}>Yes, website accepted — commit</Button><Button kind="quiet" disabled={busy} onClick={() => { setCandidate(null); setGenerated(''); setNotice('Rotation cancelled. Original revision remains active.'); }}>Cancel rotation</Button></div></div>}
      <PasswordDisplay key={`${id}-${!!candidate}-${!!generated}`} value={generated} busy={busy} candidate={!!candidate} onCopy={() => run(async () => { await copy(generated); setNotice('Password copied. Clipboard retention is controlled by your operating system.'); })} />
      <p className="storage-note">Never stored. Cleared here after 60 seconds, account selection, navigation or logout.</p>
      <details className="security-details"><summary>Security details</summary><dl><dt>AccountID</dt><dd data-testid="account-id">{id}</dd><dt>Algorithm</dt><dd>Root-key derivation · Derivation v{selected.derivation_version} · Format v{selected.format_version}</dd></dl><Link to="/research">Open Crypto Trace</Link></details>
    </section>}
    <Notice>{notice}</Notice><Notice error>{error}</Notice>
    {(adding || editing) && <Dialog title={editing ? 'Edit account' : 'Add account'} busy={busy} onClose={() => { setParams({}); setEditing(null); }}><AccountForm initial={editing?.metadata} busy={busy || !loaded} onSave={editing ? edit : add} onCancel={() => { setParams({}); setEditing(null); }} /><Notice error>{error}</Notice></Dialog>}
    {deleting && <Dialog title={`Delete "${deleting.metadata.display_name}"?`} busy={busy} onClose={() => setDeleting(null)}><p>{deleting.metadata.domain}<br />{deleting.metadata.username}</p><p>This removes its saved metadata and revision state. The generated website password is not stored. Removing this record prevents future regeneration from this vault.</p><div className="button-row"><Button kind="danger" disabled={busy} onClick={remove}>{busy ? 'Deleting…' : 'Delete account'}</Button><Button kind="secondary" disabled={busy} onClick={() => setDeleting(null)}>Cancel</Button></div><Notice error>{error}</Notice></Dialog>}
  </section>;
}
