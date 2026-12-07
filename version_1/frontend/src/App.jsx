import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { useState } from "react";

import Shell from "./components/Shell";
import AccessPage from "./pages/AccessPage";
import AccountsPage from "./pages/AccountsPage";
import { api } from "./services/api";

export default function App() {
  // Deliberately memory-only: no localStorage or sessionStorage.
  const [session, setSession] = useState(null);
  const navigate = useNavigate();

  async function logout() {
    const current = session;
    setSession(null);
    if (current) await api.logout(current.token).catch(() => {});
    navigate("/login");
  }

  return (
    <Shell mobileNumber={session?.mobile_number} onLogout={logout}>
      <Routes>
        <Route path="/login" element={session ? <Navigate to="/accounts" /> : <AccessPage mode="login" onAuthenticated={setSession} />} />
        <Route path="/register" element={session ? <Navigate to="/accounts" /> : <AccessPage mode="register" onAuthenticated={setSession} />} />
        <Route path="/accounts" element={session ? <AccountsPage session={session} /> : <Navigate to="/login" />} />
        <Route path="*" element={<Navigate to={session ? "/accounts" : "/login"} />} />
      </Routes>
    </Shell>
  );
}

