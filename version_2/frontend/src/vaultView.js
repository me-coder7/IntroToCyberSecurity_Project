export function policyLabel(p) { return `${p.length} chars · ${[p.uppercase && 'A–Z', p.lowercase && 'a–z', p.digits && '0–9', p.symbols && 'Symbols'].filter(Boolean).join(' · ')}`; }
export function updatedLabel(value) { const date = new Date(value); return !value || !Number.isFinite(date.getTime()) ? 'Not recorded' : new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }).format(date); }
export function filterAccounts(accounts, query, filter) {
  const search = query.trim().toLocaleLowerCase();
  const rows = accounts.filter(a => { const m = a.metadata; return (!search || [m.display_name, m.domain, m.username].some(v => String(v || '').toLocaleLowerCase().includes(search))) && (filter !== 'revised' || a.revision > 0) && (filter !== 'symbols' || m.policy.symbols) && (filter !== 'no-symbols' || !m.policy.symbols); });
  if (filter === 'az') rows.sort((a, b) => a.metadata.display_name.localeCompare(b.metadata.display_name));
  if (filter === 'recent') rows.sort((a, b) => (Date.parse(b.metadata.updated_at) || 0) - (Date.parse(a.metadata.updated_at) || 0));
  return rows;
}
