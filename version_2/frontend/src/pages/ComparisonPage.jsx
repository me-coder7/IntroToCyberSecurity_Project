import { PageHeader } from '../ui.jsx';
const rows = [
  ['Password root', 'Human master password in U || D || M || S', 'Independent random 256-bit root R'],
  ['Authentication factor', 'Mobile OTP; baseline uses terminal development codes', 'Verified WebAuthn PRF; optional server-assisted SMS fallback'],
  ['Master-password change', 'Different generation input changes site output', 'Rewraps the same R; site passwords stay reproducible'],
  ['Recovery', 'No master-password or root recovery', 'Offline recovery key restores the same R'],
  ['Stable account identity', 'Username, domain and per-account salt are inputs', 'Random AccountID; display metadata edits preserve output'],
  ['Password rotation', 'Immediate salt replacement', 'Candidate revision; explicit external-website confirmation'],
  ['Metadata encryption', 'Website user ID, domain, salt and length stored in plaintext', 'AES-GCM authenticated encrypted metadata'],
  ['Algorithm versioning', 'Fixed generation algorithm', 'Stored derivation/format versions; unknown versions reject'],
  ['Password storage', 'Generated passwords not stored', 'Generated passwords not stored'],
];
export default function ComparisonPage() { return <section className="stack-lg"><PageHeader eyebrow="RESEARCH / COMPARISON" title="Same task. A different foundation.">The actual frozen baseline alongside our improved implementation.</PageHeader><div className="card table-scroll"><table><thead><tr><th>Property</th><th>Original paper / Version 1</th><th>Improved / Version 2</th></tr></thead><tbody>{rows.map(row => <tr key={row[0]}>{row.map((v, i) => <td key={i}>{v}</td>)}</tr>)}</tbody></table></div><p className="muted">Based on the baseline implementation and VERSION_COMPARISON.md. SMS fallback and development-key compatibility do not provide equivalent protection to genuine PRF. These prototypes are research implementations, not audited production password managers.</p></section>; }
