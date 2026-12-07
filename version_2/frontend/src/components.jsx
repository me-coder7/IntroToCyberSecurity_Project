export function Notice({ children, error = false }) {
  return children ? <div role={error ? 'alert' : 'status'} className={`notice ${error ? 'notice--error' : ''}`}>{children}</div> : null;
}
export function Field({ label, ...props }) { return <label>{label}<input {...props} /></label>; }
export function Button({ children, kind = 'primary', ...props }) { return <button className={`button button--${kind}`} {...props}>{children}</button>; }
export function ModeBadge({ mode, authentication, method }) {
  const sms = authentication === 'sms' || method === 'sms';
  return <span className={`mode ${mode === 'compatibility' || sms ? 'compat' : ''}`}>{sms ? 'SMS FALLBACK — SERVER ASSISTED' : authentication === 'both' ? 'SECURE PRF + SMS FALLBACK ENABLED' : mode === 'compatibility' ? 'RESEARCH COMPATIBILITY MODE' : 'SECURE PRF MODE'}</span>;
}
export async function copy(value) {
  if (!navigator.clipboard) throw Error('Clipboard unavailable; use localhost or HTTPS');
  await navigator.clipboard.writeText(value);
}
export function downloadKit(filename, value) {
  const url = URL.createObjectURL(new Blob([value], { type: 'text/plain' }));
  const a = document.createElement('a'); a.href = url; a.download = filename; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
