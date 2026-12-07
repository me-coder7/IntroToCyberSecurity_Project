const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      ...options.headers,
    },
  });

  if (response.status === 204) return null;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.detail || "The request could not be completed.");
  }
  return body;
}

export const api = {
  requestRegistrationOtp: (mobile_number) =>
    request("/auth/register/request-otp", {
      method: "POST",
      body: JSON.stringify({ mobile_number }),
    }),
  verifyRegistrationOtp: (mobile_number, otp) =>
    request("/auth/register/verify-otp", {
      method: "POST",
      body: JSON.stringify({ mobile_number, otp }),
    }),
  completeRegistration: (mobile_number, registration_token) =>
    request("/auth/register/complete", {
      method: "POST",
      body: JSON.stringify({ mobile_number, registration_token }),
    }),
  requestLoginOtp: (mobile_number) =>
    request("/auth/login/request-otp", {
      method: "POST",
      body: JSON.stringify({ mobile_number }),
    }),
  login: (mobile_number, otp) =>
    request("/auth/login", {
      method: "POST",
      body: JSON.stringify({ mobile_number, otp }),
    }),
  logout: (token) => request("/auth/logout", { method: "POST", token }),
  listAccounts: (token) => request("/accounts", { token }),
  addAccount: (token, website_user_id, domain, password_length) =>
    request("/accounts", {
      method: "POST",
      token,
      body: JSON.stringify({ website_user_id, domain, password_length }),
    }),
  generatePassword: (token, accountId, master_password, length) =>
    request(`/accounts/${accountId}/generate`, {
      method: "POST",
      token,
      body: JSON.stringify({ master_password, length }),
    }),
  changePassword: (token, accountId, master_password, length) =>
    request(`/accounts/${accountId}/change-password`, {
      method: "POST",
      token,
      body: JSON.stringify({ master_password, length }),
    }),
};

