import { useState } from 'react';
import { Button } from './components.jsx';
export default function PasswordDisplay({ value, busy, onCopy, candidate }) {
  const [show, setShow] = useState(false);
  return <div className="password-result"><div className="password-value"><small>{candidate ? 'Candidate password' : 'Temporary password'}</small><strong data-testid="password-mask">{value ? '•'.repeat(Math.min(value.length, 32)) : 'Not generated'}</strong>{show && value && <input aria-label="Generated password" readOnly value={value} autoComplete="off" />}</div><div className="button-row"><Button kind="secondary" disabled={!value || busy} onClick={() => setShow(v => !v)}>{show ? 'Hide' : 'Show'}</Button><Button kind="copy" disabled={!value || busy} onClick={onCopy}>Copy password</Button></div></div>;
}
