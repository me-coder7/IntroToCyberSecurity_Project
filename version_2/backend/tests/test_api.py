"""Real verification with a software test authenticator; no fake production verifier."""
import hashlib
import json
import secrets
import struct
import time
import cbor2
import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from app.main import create_app
from app.ceremonies import encode as b64, decode, Ephemeral

class Authenticator:
    def __init__(self):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.id = secrets.token_bytes(32)
        self.count = 0

    def client(self, challenge, kind, origin='http://localhost:5174'):
        return json.dumps({'type': kind, 'challenge': challenge, 'origin': origin, 'crossOrigin': False}, separators=(',', ':')).encode()

    def create(self, options, origin='http://localhost:5174', flags=0x45):
        numbers = self.key.public_key().public_numbers()
        cose = {1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, 'big'), -3: numbers.y.to_bytes(32, 'big')}
        data = hashlib.sha256(options['rp']['id'].encode()).digest() + bytes([flags]) + struct.pack('>I', 0) + bytes(16) + struct.pack('>H', len(self.id)) + self.id + cbor2.dumps(cose)
        return {'id': b64(self.id), 'rawId': b64(self.id), 'type': 'public-key', 'response': {
            'clientDataJSON': b64(self.client(options['challenge'], 'webauthn.create', origin)),
            'attestationObject': b64(cbor2.dumps({'fmt': 'none', 'authData': data, 'attStmt': {}})), 'transports': ['internal']}}

    def get(self, options, origin='http://localhost:5174', flags=0x05):
        self.count += 1
        client = self.client(options['challenge'], 'webauthn.get', origin)
        data = hashlib.sha256(options['rpId'].encode()).digest() + bytes([flags]) + struct.pack('>I', self.count)
        signature = self.key.sign(data + hashlib.sha256(client).digest(), ec.ECDSA(hashes.SHA256()))
        return {'id': b64(self.id), 'rawId': b64(self.id), 'type': 'public-key', 'response': {
            'clientDataJSON': b64(client), 'authenticatorData': b64(data), 'signature': b64(signature), 'userHandle': None}}

def envelope(key, mode='compatibility'):
    return dict(auth_salt=b64(secrets.token_bytes(16)), prf_salt=b64(secrets.token_bytes(32)), mode=mode,
        crypto_version=1, encrypted_root_key=b64(secrets.token_bytes(48)), root_nonce=b64(secrets.token_bytes(12)),
        recovery_encrypted_root=b64(secrets.token_bytes(48)), recovery_nonce=b64(secrets.token_bytes(12)), recovery_crypto_version=1,
        auth_public_key=b64(key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)), demo_fingerprint='ABCD-1234-EFAB-5678')

def proof(flow, key):
    return dict(ticket=flow['ticket'], signature=b64(key.sign(decode(flow['challenge']))))

def hdr(session): return {'Authorization': 'Bearer ' + session['token']}

def register(client, name='alice', secure=False):
    key = ed25519.Ed25519PrivateKey.generate()
    flow = client.post('/api/register/start', json={'handle': name}).json()
    authn = None
    if secure:
        authn = Authenticator()
        options = client.post('/api/device/register/options', json={'ticket': flow['ticket']}).json()
        response = client.post('/api/device/register/verify', json={'ticket': flow['ticket'], 'credential': authn.create(options)})
        assert response.status_code == 200, response.text
        response = client.post('/api/device/probe', json={'ticket': flow['ticket'], 'credential': authn.get(response.json()), 'prf_supported': True})
        assert response.status_code == 200, response.text
    env = envelope(key, 'secure' if secure else 'compatibility')
    response = client.post('/api/register/complete', json={**proof(flow, key), 'envelope': env})
    assert response.status_code == 200, response.text
    return response.json(), key, env, authn

@pytest.fixture
def context(tmp_path):
    path = tmp_path / 'test-vault.db'
    app = create_app(path)
    with TestClient(app) as client:
        yield client, app, path

def add(client, session):
    a = dict(account_id=b64(secrets.token_bytes(16)), encrypted_metadata=b64(secrets.token_bytes(100)), metadata_nonce=b64(secrets.token_bytes(12)), revision=0, derivation_version=1, format_version=1)
    response = client.post('/api/accounts', headers=hdr(session), json=a)
    assert response.status_code == 201, response.text
    return response.json()

def test_delete_requires_authentication_and_explicit_confirmation(context):
    client, _, _ = context
    session, *_ = register(client)
    row = add(client, session)
    url = '/api/accounts/' + row['account_id']
    assert client.request('DELETE', url, json={'expected_record_version':0, 'confirmed':True}).status_code == 401
    for body in ({'expected_record_version':0}, {'expected_record_version':0, 'confirmed':False}):
        assert client.request('DELETE', url, headers=hdr(session), json=body).status_code == 422
    assert len(client.get('/api/accounts', headers=hdr(session)).json()) == 1

def test_delete_enforces_owner_and_record_version(context):
    client, _, _ = context
    alice, *_ = register(client)
    bob, *_ = register(client, 'bob')
    row = add(client, alice)
    url = '/api/accounts/' + row['account_id']
    assert client.request('DELETE', url, headers=hdr(bob), json={'expected_record_version':0, 'confirmed':True}).status_code == 404
    assert client.request('DELETE', url, headers=hdr(alice), json={'expected_record_version':1, 'confirmed':True}).status_code == 409
    assert len(client.get('/api/accounts', headers=hdr(alice)).json()) == 1
    assert client.request('DELETE', url, headers=hdr(alice), json={'expected_record_version':0, 'confirmed':True}).status_code == 200
    assert client.get('/api/accounts', headers=hdr(alice)).json() == []
    assert client.request('DELETE', url, headers=hdr(alice), json={'expected_record_version':0, 'confirmed':True}).status_code == 404

def test_registration_login_requires_proof_logout(context):
    client, app, path = context
    s, key, env, _ = register(client)
    assert client.get('/api/accounts', headers=hdr(s)).status_code == 200
    flow = client.post('/api/login/start', json={'handle': 'alice'}).json()
    assert client.post('/api/login/complete', json=proof(flow, ed25519.Ed25519PrivateKey.generate())).status_code == 401
    # Invalid proof also consumes the ticket.
    assert client.post('/api/login/complete', json=proof(flow, key)).status_code == 401
    flow = client.post('/api/login/start', json={'handle': 'alice'}).json()
    new = client.post('/api/login/complete', json=proof(flow, key)).json()
    assert client.get('/api/accounts', headers=hdr(new)).status_code == 200
    client.post('/api/logout', headers=hdr(new))
    assert client.get('/api/accounts', headers=hdr(new)).status_code == 401

def test_real_webauthn_registration_assertion_and_root_proof(context):
    client, _, _ = context
    s, key, env, authn = register(client, secure=True)
    flow = client.post('/api/login/start', json={'handle': 'alice'}).json()
    assert client.post('/api/login/complete', json=proof(flow, key)).status_code == 401
    flow = client.post('/api/login/start', json={'handle': 'alice'}).json()
    assertion = authn.get(flow['options'])
    assert client.post('/api/login/device', json={'ticket': flow['ticket'], 'credential': assertion}).status_code == 200
    assert client.post('/api/login/device', json={'ticket': flow['ticket'], 'credential': assertion}).status_code == 401
    assert client.post('/api/login/complete', json=proof(flow, key)).status_code == 200

@pytest.mark.parametrize('mutation', ['origin', 'signature', 'challenge', 'uv', 'credential'])
def test_webauthn_rejects_bad_assertions(context, mutation):
    client, _, _ = context
    _, key, _, authn = register(client, secure=True)
    flow = client.post('/api/login/start', json={'handle': 'alice'}).json()
    assertion = authn.get(flow['options'], origin='https://attacker.test' if mutation == 'origin' else 'http://localhost:5174', flags=1 if mutation == 'uv' else 5)
    if mutation == 'signature': assertion['response']['signature'] = b64(bytes(70))
    if mutation == 'challenge': assertion['response']['clientDataJSON'] = b64(authn.client(b64(secrets.token_bytes(32)), 'webauthn.get'))
    if mutation == 'credential': assertion['id'] = b64(secrets.token_bytes(32))
    assert client.post('/api/login/device', json={'ticket': flow['ticket'], 'credential': assertion}).status_code == 401

def test_secure_registration_cannot_skip_device(context):
    client, _, _ = context
    key = ed25519.Ed25519PrivateKey.generate()
    flow = client.post('/api/register/start', json={'handle': 'alice'}).json()
    assert client.post('/api/register/complete', json={**proof(flow, key), 'envelope': envelope(key, 'secure')}).status_code == 400

def test_unsupported_prf_recorded_and_secure_mode_refused(context):
    client, _, _ = context
    key = ed25519.Ed25519PrivateKey.generate()
    flow = client.post('/api/register/start', json={'handle': 'alice'}).json()
    authn = Authenticator()
    options = client.post('/api/device/register/options', json={'ticket': flow['ticket']}).json()
    options = client.post('/api/device/register/verify', json={'ticket': flow['ticket'], 'credential': authn.create(options)}).json()
    result = client.post('/api/device/probe', json={'ticket': flow['ticket'], 'credential': authn.get(options), 'prf_supported': False})
    assert result.json() == {'webauthn_verified': True, 'prf_supported': False}
    assert client.post('/api/register/complete', json={**proof(flow, key), 'envelope': envelope(key, 'secure')}).status_code == 400

def test_26_27_rotation_requires_confirmation_and_compare_and_swap(context):
    client, _, _ = context
    s, _, _, _ = register(client)
    a = add(client, s)
    # Staging and cancellation are local: persisted revision remains zero.
    assert client.get('/api/accounts', headers=hdr(s)).json()[0]['revision'] == 0
    payload = {k: v for k, v in a.items() if k not in ('owner_user_id', 'record_version')}
    payload.update(revision=1, expected_record_version=0)
    url = '/api/accounts/' + a['account_id'] + '/rotate'
    assert client.post(url, json=payload, headers=hdr(s)).status_code == 422
    assert client.post(url, json={**payload, 'confirmed': False}, headers=hdr(s)).status_code == 422
    response = client.post(url, json={**payload, 'confirmed': True}, headers=hdr(s))
    assert response.status_code == 200
    assert response.json()['revision'] == 1
    assert client.post(url, json={**payload, 'confirmed': True}, headers=hdr(s)).status_code == 409
    payload.update(revision=2)
    assert client.post(url, json={**payload, 'confirmed': True}, headers=hdr(s)).status_code == 409

def test_28_cross_user_access_rejected(context):
    client, _, _ = context
    first, _, _, _ = register(client, 'alice')
    a = add(client, first)
    second, _, _, _ = register(client, 'other')
    assert client.get('/api/accounts', headers=hdr(second)).json() == []
    payload = {k: v for k, v in a.items() if k not in ('owner_user_id', 'record_version')}
    payload['expected_record_version'] = 0
    assert client.put('/api/accounts/' + a['account_id'], json=payload, headers=hdr(second)).status_code == 404
    assert client.post('/api/accounts/' + a['account_id'] + '/rotate', json={**payload, 'revision': 1, 'confirmed': True}, headers=hdr(second)).status_code == 404

def test_metadata_update_cannot_change_identity_or_revision(context):
    client, _, _ = context
    s, _, _, _ = register(client)
    a = add(client, s)
    payload = {k: v for k, v in a.items() if k not in ('owner_user_id', 'record_version')}
    payload.update(expected_record_version=0, revision=1)
    assert client.put('/api/accounts/' + a['account_id'], json=payload, headers=hdr(s)).status_code == 409

def test_master_rewrap_revokes_sessions_and_preserves_accounts(context):
    client, _, _ = context
    s, key, env, _ = register(client)
    a = add(client, s)
    flow = client.post('/api/security/change/start', json={}, headers=hdr(s)).json()
    changed = {**env, 'auth_salt': b64(secrets.token_bytes(16)), 'root_nonce': b64(secrets.token_bytes(12)), 'encrypted_root_key': b64(secrets.token_bytes(48))}
    response = client.post('/api/security/commit', json={**proof(flow, key), 'envelope': changed})
    assert response.status_code == 200
    assert client.get('/api/accounts', headers=hdr(s)).status_code == 401
    assert client.get('/api/accounts', headers=hdr(response.json())).json() == [a]

def test_recovery_requires_root_proof_replaces_device_and_invalidates_old_sessions(context):
    client, _, _ = context
    s, key, env, _ = register(client, secure=True)
    a = add(client, s)
    flow = client.post('/api/recover/start', json={'handle': 'alice'}).json()
    assert client.post('/api/security/commit', json={**proof(flow, ed25519.Ed25519PrivateKey.generate()), 'envelope': env}).status_code == 401
    flow = client.post('/api/recover/start', json={'handle': 'alice'}).json()
    new_authn = Authenticator()
    options = client.post('/api/device/register/options', json={'ticket': flow['ticket']}).json()
    options = client.post('/api/device/register/verify', json={'ticket': flow['ticket'], 'credential': new_authn.create(options)}).json()
    assert client.post('/api/device/probe', json={'ticket': flow['ticket'], 'credential': new_authn.get(options), 'prf_supported': True}).status_code == 200
    response = client.post('/api/security/commit', json={**proof(flow, key), 'envelope': env})
    assert response.status_code == 200
    assert client.get('/api/accounts', headers=hdr(s)).status_code == 401
    assert client.get('/api/accounts', headers=hdr(response.json())).json() == [a]
    flow = client.post('/api/login/start', json={'handle': 'alice'}).json()
    assert flow['options']['allowCredentials'][0]['id'] == b64(new_authn.id)

def test_restart_persists_envelopes_accounts_but_revokes_sessions(context):
    client, _, path = context
    s, key, env, _ = register(client)
    a = add(client, s)
    with TestClient(create_app(path)) as second:
        assert second.get('/api/accounts', headers=hdr(s)).status_code == 401
        flow = second.post('/api/login/start', json={'handle': 'alice'}).json()
        assert flow['envelope']['encrypted_root_key'] == env['encrypted_root_key']
        new = second.post('/api/login/complete', json=proof(flow, key)).json()
        assert second.get('/api/accounts', headers=hdr(new)).json() == [a]

def test_18_to_24_no_secret_columns_and_unexpected_secret_payload_rejected(context):
    client, app, path = context
    s, _, _, _ = register(client)
    a = add(client, s)
    forbidden = ['master_password', 'plaintext_R', 'K_MP', 'K_device', 'K_unlock', 'K_site', 'K_metadata', 'website_password', 'recovery_secret', 'username', 'domain']
    columns = set()
    for table in ('users', 'credentials', 'accounts'):
        columns.update(r['name'] for r in app.state.database.all(f'PRAGMA table_info({table})'))
    assert not columns.intersection(forbidden)
    for field in forbidden:
        response = client.post('/api/accounts', json={**{k: v for k, v in a.items() if k not in ('record_version', 'owner_user_id')}, field: 'known-temporary-secret-never-persist'}, headers=hdr(s))
        assert response.status_code == 422
        assert 'known-temporary-secret-never-persist' not in response.text
    assert b'known-temporary-secret-never-persist' not in path.read_bytes()

def test_single_use_expiring_tickets():
    e = Ephemeral()
    token = e.issue('test', ttl=0)
    with pytest.raises(Exception): e.get(token, 'test')
    token = e.issue('test')
    e.get(token, 'test', consume=True)
    with pytest.raises(Exception): e.get(token, 'test')
