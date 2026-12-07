export async function api(path, body, token, method) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method: method || (body === undefined ? 'GET' : 'POST'),
      headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}), cache: 'no-store',
    });
  } catch {
    throw Error('Cannot connect to the password manager service. Make sure the frontend and Version 2 backend are running.');
  }
  const raw = await response.text();
  if (response.status === 204) return null;
  let data;
  try {
    data = JSON.parse(raw);
  } catch {
    // Vite's proxy can return an empty/plain-text error when FastAPI is stopped.
    // Never echo a non-JSON response body; it could contain debugging details.
    throw Error(`The password manager service returned an invalid response (HTTP ${response.status}). Start the Version 2 backend on port 8002 and try again.`);
  }
  if (!response.ok) {
    const error = Error(typeof data?.detail === 'string' ? data.detail : 'Request rejected');
    error.status = response.status;
    const retry = response.headers.get('Retry-After');
    if (retry && /^\d+$/.test(retry)) error.retryAfterSeconds = Math.min(3600, Number(retry));
    throw error;
  }
  return data;
}
