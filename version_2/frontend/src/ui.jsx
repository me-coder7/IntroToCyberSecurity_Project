import { useEffect, useId, useRef } from 'react';
import { Button } from './components.jsx';
const paths = {
  shield: 'M12 3 4 6v6c0 5 8 9 8 9s8-4 8-9V6l-8-3Z M8 12l3 3 5-6',
  lock: 'M6 10h12v11H6z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3',
  key: 'M15 3a6 6 0 1 0 0 12 6 6 0 0 0 0-12Z M10 13 3 20v-4h4v-3 M17 7h.01',
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  plus: 'M12 5v14 M5 12h14', search: 'M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14Z M15 15l6 6',
  edit: 'm15 4 5 5 M4 20l5-1L21 7l-5-5L4 14v6Z',
  trash: 'M3 6h18 M9 6V3h6v3 M6 6l1 15h10l1-15 M10 10v7 M14 10v7',
  logout: 'M9 3H3v18h6 M9 12h12 M16 7l5 5-5 5',
  menu: 'M3 6h18 M3 12h18 M3 18h18', close: 'm5 5 14 14 M19 5 5 19',
  chart: 'M4 3v18h17 M8 16v-5 M13 16V7 M18 16V4',
  trace: 'M4 3h6v6H4z M14 15h6v6h-6z M7 9v9h7 M14 6h6 M17 3v6',
  compare: 'M8 3v18 M16 3v18 M3 7l5-4 5 4 M11 17l5 4 5-4',
  arrow: 'M4 12h16 M14 6l6 6-6 6', globe: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Z M2 12h20 M12 2c-6 6-6 14 0 20 6-6 6-14 0-20',
};
export function Icon({ name = 'shield', size = 20 }) { return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] || paths.shield} /></svg>; }
export function Brand() { return <span className="brand"><span className="brand-icon"><Icon /></span>rootkey<span className="brand-dot">.</span></span>; }
export function PageHeader({ eyebrow, title, children, action }) { return <header className="page-header"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1>{children && <p className="muted">{children}</p>}</div>{action}</header>; }
export function SummaryCard({ label, value, children, icon = 'shield', action }) { return <div className="card summary-card"><span className="summary-icon"><Icon name={icon} /></span><div><small>{label}</small><strong>{value}</strong>{children && <small>{children}</small>}</div>{action}</div>; }
export function EmptyState({ title, children, action }) { return <div className="empty-state"><span className="empty-icon"><Icon name="grid" size={28} /></span><h3>{title}</h3><p>{children}</p>{action}</div>; }
export function Dialog({ title, children, onClose, busy = false, className = '' }) {
  const dialog = useRef(null), id = useId();
  useEffect(() => { const d = dialog.current; d.showModal(); return () => d.close(); }, []);
  return <dialog ref={dialog} className={`modal ${className}`} aria-labelledby={id} onCancel={e => { e.preventDefault(); if (!busy) onClose(); }}><div className="modal-head"><h2 id={id}>{title}</h2><Button type="button" kind="icon" aria-label="Close dialog" disabled={busy} onClick={onClose}><Icon name="close" /></Button></div>{children}</dialog>;
}
export function protection(session) { const env = session.envelope; return env.auth_method === 'both' ? 'Passkey + SMS' : env.auth_method === 'sms' ? 'SMS fallback enabled' : env.mode === 'secure' ? 'Passkey enabled' : 'Development key'; }
