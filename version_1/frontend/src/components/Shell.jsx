export default function Shell({ mobileNumber, onLogout, children }) {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Research baseline · Version 1</p>
          <h1>Paper Password Manager</h1>
        </div>
        {mobileNumber && (
          <div className="topbar__account">
            <span>{mobileNumber}</span>
            <button className="button button--quiet" onClick={onLogout}>Log out</button>
          </div>
        )}
      </header>
      <main>{children}</main>
      <footer>
        <span>Original paper implementation</span>
        <span>Generated website passwords are never stored</span>
      </footer>
    </div>
  );
}

