import { b64, unb64, size } from './bytes.js';
function browserError(error) {
  const messages = {
    NotAllowedError: 'Passkey request was not completed. It may have been cancelled, timed out, or no matching passkey was available. Check that you are using your registered passkey, then retry.',
    SecurityError: 'The browser rejected the passkey origin. Open the configured localhost address and retry. A different hostname requires matching server configuration.',
    InvalidStateError: 'This authenticator already has a matching passkey. Try signing in with the saved passkey instead.',
    NotSupportedError: 'This browser or authenticator cannot complete the requested passkey operation. Use a compatible passkey provider or your recovery key.',
    AbortError: 'Passkey request was interrupted. Retry when no other passkey request is open.',
  };
  const result = Error(messages[error?.name] || 'Passkey verification could not be completed. Retry with the authenticator that holds your registered passkey.');
  result.name = 'PasskeyError';
  return result;
}
function requireWebAuthn() {
  if (!window.PublicKeyCredential || !navigator.credentials) throw Error('WebAuthn unavailable. Use a supported browser on localhost or HTTPS.');
}
function optionsFromJSON(options, prfSalt, create = false) {
  const o = structuredClone(options);
  o.challenge = unb64(o.challenge);
  if (o.user) o.user.id = unb64(o.user.id);
  for (const field of ['allowCredentials', 'excludeCredentials']) if (o[field]) o[field] = o[field].map(c => ({ ...c, id: unb64(c.id) }));
  o.extensions = { prf: create ? {} : { eval: { first: size(prfSalt, 32) } } };
  return o;
}
// Serialize only public verification data. Never forward PRF extension results to the API.
export function publicCredential(c) {
  const response = { clientDataJSON: b64(c.response.clientDataJSON) };
  if (c.response.attestationObject) {
    response.attestationObject = b64(c.response.attestationObject);
    response.transports = c.response.getTransports?.() || [];
  } else {
    response.authenticatorData = b64(c.response.authenticatorData);
    response.signature = b64(c.response.signature);
    response.userHandle = c.response.userHandle ? b64(c.response.userHandle) : null;
  }
  return { id: c.id, rawId: b64(c.rawId), type: c.type, response, authenticatorAttachment: c.authenticatorAttachment };
}
export async function createCredential(options) {
  requireWebAuthn();
  const publicKey = optionsFromJSON(options, null, true);
  let c;
  try { c = await navigator.credentials.create({ publicKey }); }
  catch (error) { throw browserError(error); }
  if (!c) throw browserError({ name: 'NotAllowedError' });
  return { credential: publicCredential(c), creationEnabled: c.getClientExtensionResults()?.prf?.enabled === true };
}
export async function getCredential(options, prfSalt) {
  requireWebAuthn();
  const publicKey = optionsFromJSON(options, prfSalt);
  let c;
  try { c = await navigator.credentials.get({ publicKey }); }
  catch (error) { throw browserError(error); }
  if (!c) throw browserError({ name: 'NotAllowedError' });
  const first = c.getClientExtensionResults()?.prf?.results?.first;
  return { credential: publicCredential(c), device: first ? size(new Uint8Array(first), 32) : null };
}
