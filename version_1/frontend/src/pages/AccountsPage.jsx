import { useEffect, useMemo, useState } from "react";

import Notice from "../components/Notice";
import { api } from "../services/api";

export default function AccountsPage({ session }) {
  const [accounts, setAccounts] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [websiteUserId, setWebsiteUserId] = useState("");
  const [domain, setDomain] = useState("");
  const [accountLength, setAccountLength] = useState(10);
  const [masterPassword, setMasterPassword] = useState("");
  const [length, setLength] = useState(10);
  const [generated, setGenerated] = useState(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const selected = useMemo(
    () => accounts.find((account) => account.id === selectedId),
    [accounts, selectedId],
  );

  async function loadAccounts(preferredId = selectedId) {
    try {
      const result = await api.listAccounts(session.token);
      const account = result.find((item) => item.id === preferredId) || result[0];
      setAccounts(result);
      setSelectedId(account?.id || null);
      if (account) setLength(account.password_length);
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  useEffect(() => {
    loadAccounts();
  }, []);

  function selectAccount(account) {
    setSelectedId(account.id);
    setMasterPassword("");
    setLength(account.password_length);
    setGenerated(null);
    setNotice("");
    setError("");
  }

  async function addAccount(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const account = await api.addAccount(
        session.token,
        websiteUserId,
        domain,
        Number(accountLength),
      );
      setAccounts((current) => [...current, account]);
      selectAccount(account);
      setWebsiteUserId("");
      setDomain("");
      setAccountLength(10);
      setNotice("Account saved with a fresh 128-bit salt.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function generate(changeSalt = false) {
    if (!selected) return;
    if (!masterPassword) {
      setError("Enter the master password for this generation.");
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = changeSalt
        ? await api.changePassword(
            session.token,
            selected.id,
            masterPassword,
            Number(length),
          )
        : await api.generatePassword(
            session.token,
            selected.id,
            masterPassword,
            Number(length),
          );
      setGenerated(result.password);
      setNotice(result.notice);
      setAccounts((current) =>
        current.map((account) =>
          account.id === selected.id
            ? { ...account, salt: result.salt, password_length: result.length }
            : account,
        ),
      );
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setMasterPassword("");
      setBusy(false);
    }
  }

  async function copyPassword() {
    if (!generated) return;
    try {
      await navigator.clipboard.writeText(generated);
      setNotice("Password copied. Set it on the selected external account.");
    } catch {
      setError("Clipboard access was denied by the browser.");
    }
  }

  return (
    <section className="workspace">
      <aside className="card account-list">
        <div className="section-heading">
          <div>
            <p className="eyebrow">Stored metadata</p>
            <h2>Accounts</h2>
          </div>
          <span className="count">{accounts.length}</span>
        </div>
        {accounts.length === 0 ? (
          <p className="muted">Add an account to begin.</p>
        ) : (
          <div className="account-items">
            {accounts.map((account) => (
              <button
                key={account.id}
                className={`account-item ${selectedId === account.id ? "is-selected" : ""}`}
                onClick={() => selectAccount(account)}
              >
                <strong>{account.domain}</strong>
                <span>{account.website_user_id}</span>
              </button>
            ))}
          </div>
        )}

        <form className="add-account" onSubmit={addAccount}>
          <h3>Add account</h3>
          <label>
            Website user ID
            <input
              value={websiteUserId}
              onChange={(event) => setWebsiteUserId(event.target.value)}
              placeholder="e.g. william757"
              required
            />
          </label>
          <label>
            Domain
            <input
              value={domain}
              onChange={(event) => setDomain(event.target.value)}
              placeholder="e.g. axis.bank.in"
              required
            />
            <small>Stored exactly as entered. No normalization.</small>
          </label>
          <label>
            Password length
            <input
              type="number"
              min="1"
              value={accountLength}
              onChange={(event) => setAccountLength(event.target.value)}
              required
            />
          </label>
          <button className="button button--secondary" disabled={busy}>Add account</button>
        </form>
      </aside>

      <div className="card generator-card">
        <p className="eyebrow">Dynamic generation</p>
        <h2>{selected ? selected.domain : "Select an account"}</h2>
        {selected ? (
          <>
            <dl className="account-details">
              <div><dt>User ID (U)</dt><dd>{selected.website_user_id}</dd></div>
              <div><dt>Domain (D)</dt><dd>{selected.domain}</dd></div>
              <div><dt>Salt (S)</dt><dd>{selected.salt}</dd></div>
            </dl>
            <div className="generation-inputs">
              <label>
                Master password (M)
                <input
                  type="password"
                  value={masterPassword}
                  onChange={(event) => setMasterPassword(event.target.value)}
                  placeholder="Enter for this generation"
                  autoComplete="off"
                  required
                />
              </label>
              <label className="length-field">
                Password length (L)
                <input
                  type="number"
                  min="1"
                  value={length}
                  onChange={(event) => setLength(event.target.value)}
                  required
                />
              </label>
            </div>
            <div className="button-row">
              <button className="button button--primary" onClick={() => generate(false)} disabled={busy || !masterPassword}>
                Generate password
              </button>
              <button className="button button--danger" onClick={() => generate(true)} disabled={busy || !masterPassword}>
                Change &amp; save
              </button>
            </div>
            <div className="password-result" aria-live="polite">
              <div>
                <span>Temporary password</span>
                <strong>{generated ? "•".repeat(generated.length) : "Not generated"}</strong>
              </div>
              <button className="button button--copy" onClick={copyPassword} disabled={!generated}>
                Copy password
              </button>
            </div>
            <p className="storage-note">Generated website passwords are not stored.</p>
            <Notice>{notice}</Notice>
            <Notice kind="error">{error}</Notice>
          </>
        ) : (
          <div className="empty-state">
            <span>U · D · M · S</span>
            <p>Select or add an account to generate its deterministic password.</p>
          </div>
        )}
      </div>
    </section>
  );
}

