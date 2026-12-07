import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import Notice from "../components/Notice";
import { api } from "../services/api";

export default function AccessPage({ mode, onAuthenticated }) {
  const isRegister = mode === "register";
  const navigate = useNavigate();
  const [mobile, setMobile] = useState("");
  const [otp, setOtp] = useState("");
  const [masterPassword, setMasterPassword] = useState("");
  const [registrationToken, setRegistrationToken] = useState("");
  const [stage, setStage] = useState("mobile");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function sendOtp() {
    setBusy(true);
    setError("");
    try {
      if (isRegister) await api.requestRegistrationOtp(mobile);
      else await api.requestLoginOtp(mobile);
      setStage("otp");
      setMessage("OTP sent. In development mode, read it from the backend terminal.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function verifyRegistrationOtp() {
    setBusy(true);
    setError("");
    try {
      const result = await api.verifyRegistrationOtp(mobile, otp);
      setRegistrationToken(result.registration_token);
      setStage("master");
      setMessage("Mobile number verified. Create the master password used for generation.");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (stage === "mobile") return sendOtp();
    if (isRegister && stage === "otp") return verifyRegistrationOtp();

    setBusy(true);
    try {
      const result = isRegister
        ? await api.completeRegistration(mobile, registrationToken)
        : await api.login(mobile, otp);
      setMasterPassword("");
      onAuthenticated(result);
      navigate("/accounts");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusy(false);
    }
  }

  const needsOtp = stage !== "mobile";
  const needsMaster = isRegister && stage === "master";

  return (
    <section className="access-layout">
      <div className="access-intro">
        <p className="eyebrow">Two-factor dynamic password scheme</p>
        <h2>{isRegister ? "Create your baseline account" : "Welcome back"}</h2>
        <p>
          OTP possession authenticates you. Your master password is never retained in
          the session; enter it directly whenever generating or changing a password.
        </p>
        <div className="formula">U + D + M + S → Argon2id → Password</div>
      </div>

      <form className="card access-card" onSubmit={submit}>
        <div className="step-label">{isRegister ? "Registration" : "Login"}</div>
        <label>
          Phone number
          <input
            value={mobile}
            onChange={(event) => setMobile(event.target.value)}
            placeholder="Enter your phone number"
            disabled={stage !== "mobile"}
            required
          />
        </label>
        {needsOtp && (
          <label>
            OTP
            <input
              value={otp}
              onChange={(event) => setOtp(event.target.value)}
              placeholder="Enter the OTP"
              inputMode="numeric"
              disabled={isRegister && stage === "master"}
              required
            />
          </label>
        )}
        {needsMaster && (
          <label>
            Master password
            <input
              type="password"
              value={masterPassword}
              onChange={(event) => setMasterPassword(event.target.value)}
              placeholder="Create master password"
              autoComplete="off"
              required
            />
            <small>
              Choose and remember it. This value is discarded and must be entered again
              for every password generation.
            </small>
          </label>
        )}
        <Notice>{message}</Notice>
        <Notice kind="error">{error}</Notice>
        <button className="button button--primary" disabled={busy}>
          {busy
            ? "Working…"
            : stage === "mobile"
              ? "Send OTP"
              : isRegister && stage === "otp"
                ? "Verify OTP"
                : isRegister
                  ? "Complete registration"
                  : "Login"}
        </button>
        <p className="switch-link">
          {isRegister ? "Already registered? " : "New to the baseline? "}
          <Link to={isRegister ? "/login" : "/register"}>
            {isRegister ? "Log in" : "Register"}
          </Link>
        </p>
      </form>
    </section>
  );
}

