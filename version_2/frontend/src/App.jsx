import { useState, useRef, useEffect, useCallback } from 'react';
import { Link, Navigate, Route, Routes, useNavigate, useLocation } from 'react-router-dom';
import AccessPage from './pages/AccessPage.jsx';
import AccountsPage from './pages/AccountsPage.jsx';
import ResearchPage from './pages/ResearchPage.jsx';
import ChangeMasterPage from './pages/ChangeMasterPage.jsx';
import SecurityPage from './pages/SecurityPage.jsx';
import BenchmarksPage from './pages/BenchmarksPage.jsx';
import ComparisonPage from './pages/ComparisonPage.jsx';
import Sidebar from './Sidebar.jsx';
import { Brand, Icon } from './ui.jsx';
import { Button } from './components.jsx';
import { wipe } from './security/bytes.js';
import { api } from './api.js';
export default function App() {
  const [session, setSession] = useState(null), current = useRef(null), navigate = useNavigate();
  const location = useLocation(), pageName = ({ '/accounts': 'Vault', '/security': 'Security', '/change-master': 'Master password', '/research': 'Crypto Trace', '/benchmarks': 'Benchmarks', '/comparison': 'Comparison' })[location.pathname] || 'Welcome';
  const mobileNav = useRef(null);
  const closeNav = () => mobileNav.current?.close();
  useEffect(() => { const resized = () => { if (innerWidth > 960) mobileNav.current?.close(); }; window.addEventListener('resize', resized); return () => window.removeEventListener('resize', resized); }, []);
  const logout = useCallback(async () => {
    const prior = current.current; current.current = null; setSession(null); wipe(prior?.root); mobileNav.current?.close();
    navigate('/login'); if (prior) await api('/logout', {}, prior.token).catch(() => {});
  }, [navigate]);
  function authenticated(result) { current.current = result; setSession(result); navigate('/accounts'); }
  function updated(result) { current.current = result; setSession(result); }
  useEffect(() => {
    if (!session) return;
    let timer;
    const reset = () => { clearTimeout(timer); timer = setTimeout(logout, 10 * 60 * 1000); };
    const clearMemory = () => { void logout(); };
    const restore = event => { if (event.persisted) void logout(); };
    window.addEventListener('pointerdown', reset); window.addEventListener('keydown', reset); window.addEventListener('pagehide', clearMemory); window.addEventListener('pageshow', restore); reset();
    return () => { clearTimeout(timer); window.removeEventListener('pointerdown', reset); window.removeEventListener('keydown', reset); window.removeEventListener('pagehide', clearMemory); window.removeEventListener('pageshow', restore); };
  }, [session, logout]);
  return <div className={`app-shell ${session ? 'is-unlocked' : 'is-locked'}`}>
    <a className="skip-link" href="#main-content">Skip to content</a>
    {session && <><aside className="sidebar"><Sidebar session={session} onLogout={logout} /></aside><dialog ref={mobileNav} className="mobile-navigation" aria-label="Navigation"><Button kind="icon" aria-label="Close navigation" onClick={closeNav}><Icon name="close" /></Button><Sidebar session={session} onLogout={logout} onNavigate={closeNav} /></dialog></>}
    <div className="main-shell"><header className="topbar">{session ? <><Button kind="icon mobile-menu" aria-label="Open navigation" onClick={() => mobileNav.current.showModal()}><Icon name="menu" /></Button><div className="breadcrumbs">{['/research', '/benchmarks', '/comparison'].includes(location.pathname) ? 'Research' : 'Workspace'} <span>/</span> {pageName}</div><span className="session-indicator"><span />Vault unlocked</span></> : <><Link to="/login" className="brand-link"><Brand /></Link><span className="muted">Password manager · Research Version 2</span></>}</header>
    <main id="main-content" tabIndex="-1"><Routes>{['login', 'register', 'recover'].map(action => <Route key={action} path={`/${action}`} element={session ? <Navigate to="/accounts" /> : <AccessPage key={action} action={action} onAuthenticated={authenticated} />} />)}
      <Route path="/accounts" element={session ? <AccountsPage key={session.token} session={session} /> : <Navigate to="/login" />} />
      <Route path="/research" element={session ? <ResearchPage session={session} /> : <Navigate to="/login" />} />
      <Route path="/change-master" element={session ? <ChangeMasterPage session={session} onUpdated={updated} /> : <Navigate to="/login" />} />
      <Route path="/security" element={session ? <SecurityPage session={session} /> : <Navigate to="/login" />} />
      <Route path="/benchmarks" element={session ? <BenchmarksPage /> : <Navigate to="/login" />} />
      <Route path="/comparison" element={session ? <ComparisonPage /> : <Navigate to="/login" />} />
      <Route path="*" element={<Navigate to={session ? '/accounts' : '/login'} />} /></Routes></main>
    <footer><span>rootkey. · Academic research project</span><span>Passwords derived on demand. Never persisted.</span></footer></div></div>;
}
