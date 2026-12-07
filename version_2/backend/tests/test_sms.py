"""Real random development OTPs; official Twilio SDK with mocked transport, no SMS units."""
import json
import re
import secrets
import time
from unittest.mock import Mock, patch
import pytest
from fastapi.testclient import TestClient
from cryptography.hazmat.primitives.asymmetric import ed25519
from app.main import create_app
from app.otp import DevelopmentOTPProvider, TwilioVerifyProvider, phone_number, configured_provider
from app.sms_factor import SMSFactorProtector, configured_protector
from app.ceremonies import encode, decode
from test_api import envelope, proof, Authenticator, hdr
from app.storage import SCHEMA
import sqlite3
from twilio.rest import Client
from twilio.http.http_client import TwilioHttpClient
from twilio.http.response import Response


def sdk_provider():
    http = TwilioHttpClient(timeout=15)
    http.request = Mock(return_value=Response(201,json.dumps({'sid':'VE'+'c'*32,'status':'pending'})))
    client = Client('AC'+'a'*32,'synthetic-test-token',http_client=http)
    return TwilioVerifyProvider('AC'+'a'*32,'synthetic-test-token','VA'+'b'*32,client=client), http.request


@pytest.fixture
def sms_context(tmp_path):
    provider = DevelopmentOTPProvider()
    protector = SMSFactorProtector(secrets.token_bytes(32))
    app = create_app(tmp_path/'sms.db', otp_provider=provider, sms_protector=protector)
    with TestClient(app) as client:
        yield client, app, protector


def send_and_verify(client, flow, capsys, enrollment=False):
    body = {'ticket': flow['ticket']}
    if enrollment: body.update(country_code='+1', mobile_number='2025550123')
    response = client.post('/api/sms/send', json=body)
    assert response.status_code == 200, response.text
    assert response.json()['real_sms'] is False
    code = re.findall(r'code=(\d{6})', capsys.readouterr().out)[-1]
    response = client.post('/api/sms/verify', json={'ticket': flow['ticket'], 'code': code})
    assert response.status_code == 200, response.text
    return response.json()['sms_factor']


def enroll(client, capsys, both=False):
    key = ed25519.Ed25519PrivateKey.generate()
    flow = client.post('/api/register/start', json={'handle': 'sms-synthetic-user'}).json()
    authn = None
    if both:
        authn = Authenticator()
        options = client.post('/api/device/register/options', json={'ticket': flow['ticket']}).json()
        options = client.post('/api/device/register/verify', json={'ticket': flow['ticket'], 'credential': authn.create(options)}).json()
        assert client.post('/api/device/probe', json={'ticket': flow['ticket'], 'credential': authn.get(options), 'prf_supported': True}).status_code == 200
    factor = send_and_verify(client, flow, capsys, True)
    env = envelope(key, 'secure' if both else 'compatibility')
    env.update(auth_method='both' if both else 'sms', sms_auth_salt=env['auth_salt'],
               sms_encrypted_root=encode(secrets.token_bytes(48)) if both else env['encrypted_root_key'],
               sms_root_nonce=encode(secrets.token_bytes(12)) if both else env['root_nonce'])
    response = client.post('/api/register/complete', json={**proof(flow, key), 'envelope': env})
    assert response.status_code == 200, response.text
    return response.json(), key, env, authn, factor


@pytest.mark.parametrize('both', [False, True])
def test_sms_gate_encrypted_factor_same_factor_and_no_passkey_bypass(sms_context, capsys, monkeypatch, both):
    client, app, protector = sms_context
    session, key, env, authn, first = enroll(client, capsys, both)
    stored = app.state.database.one('SELECT * FROM sms_factors WHERE user_id=?', (session['user_id'],))
    actual, phone = protector.open(session['user_id'], stored['protected_factor'], stored['factor_nonce'])
    assert encode(actual) == first
    database_bytes = app.state.database.path.read_bytes()
    assert actual not in database_bytes and first.encode() not in database_bytes and phone.encode() not in database_bytes
    flow = client.post('/api/login/start', json={'handle': session['handle'], 'method': 'sms'}).json()
    assert flow['options'] is None and 'sms_factor' not in json.dumps(flow)
    assert client.post('/api/login/complete', json=proof(flow, key)).status_code == 401
    flow = client.post('/api/login/start', json={'handle': session['handle'], 'method': 'sms'}).json()
    assert client.post('/api/sms/send', json={'ticket': flow['ticket'], 'country_code': '+1', 'mobile_number': '2025550199'}).status_code == 400
    assert client.post('/api/sms/verify', json={'ticket': flow['ticket'], 'code': '000000'}).status_code == 401
    now = time.monotonic()
    monkeypatch.setattr(time, 'monotonic', lambda: now+31)
    second = send_and_verify(client, flow, capsys)
    assert second == first  # different OTP ceremonies release the same stable factor
    assert client.post('/api/sms/verify', json={'ticket': flow['ticket'], 'code': '000000'}).status_code == 401
    assert client.post('/api/login/complete', json=proof(flow, key)).status_code == 200
    if both:
        flow = client.post('/api/login/start', json={'handle': session['handle'], 'method': 'passkey'}).json()
        assertion = authn.get(flow['options'])
        assert client.post('/api/login/device', json={'ticket': flow['ticket'], 'credential': assertion}).status_code == 200
        assert client.post('/api/login/complete', json=proof(flow, key)).status_code == 200
    else:
        assert client.post('/api/login/start', json={'handle': session['handle'], 'method': 'passkey'}).status_code == 400
    assert client.post('/api/login/start', json={'handle': session['handle'], 'method': 'legacy'}).status_code == 400


def test_otp_attempt_limit_expiry_and_replay(sms_context, capsys):
    client, app, _ = sms_context
    flow = client.post('/api/register/start', json={'handle': 'limited-user'}).json()
    body = {'ticket': flow['ticket'], 'country_code': '+1', 'mobile_number': '2025550133'}
    assert client.post('/api/sms/send', json=body).status_code == 200
    code = re.findall(r'code=(\d{6})', capsys.readouterr().out)[-1]
    wrong = '000000' if code != '000000' else '111111'
    assert client.post('/api/sms/send', json=body).status_code == 429
    for _ in range(5):
        assert client.post('/api/sms/verify', json={'ticket': flow['ticket'], 'code': wrong}).status_code == 401
    assert client.post('/api/sms/verify', json={'ticket': flow['ticket'], 'code': code}).status_code == 401
    app.state.tickets.items[flow['ticket']]['expires'] = 0
    assert client.post('/api/sms/send', json=body).status_code == 401


def test_sms_enrollment_and_recovery_cannot_skip_phone(sms_context):
    client, _, _ = sms_context
    key = ed25519.Ed25519PrivateKey.generate()
    flow = client.post('/api/register/start', json={'handle': 'not-verified'}).json()
    env = envelope(key)
    env.update(auth_method='sms', sms_auth_salt=env['auth_salt'], sms_encrypted_root=env['encrypted_root_key'], sms_root_nonce=env['root_nonce'])
    assert client.post('/api/register/complete', json={**proof(flow, key), 'envelope': env}).status_code == 400


def test_server_factor_aad_and_tamper_rejected():
    p = SMSFactorProtector(secrets.token_bytes(32))
    factor = secrets.token_bytes(32)
    c, n = p.seal('one', factor, '+12025550123')
    assert p.open('one', c, n)[0] == factor
    with pytest.raises(Exception): p.open('two', c, n)
    with pytest.raises(Exception): SMSFactorProtector(secrets.token_bytes(32)).open('one', c, n)
    altered = bytearray(decode(c)); altered[0] ^= 1
    with pytest.raises(Exception): p.open('one', encode(altered), n)


def test_sms_recovery_requires_new_verification_replaces_factor_and_revokes_stale_flow(sms_context, capsys):
    client, app, _ = sms_context
    session, key, env, _, old_factor = enroll(client, capsys)
    stale = client.post('/api/login/start', json={'handle': session['handle'], 'method': 'sms'}).json()
    flow = client.post('/api/recover/start', json={'handle': session['handle']}).json()
    assert client.post('/api/security/commit', json={**proof(flow,key),'envelope':env}).status_code == 400
    flow = client.post('/api/recover/start', json={'handle': session['handle']}).json()
    assert client.post('/api/sms/send', json={'ticket':flow['ticket'],'country_code':'+1','mobile_number':'2025550193'}).status_code == 200
    code = re.findall(r'code=(\d{6})',capsys.readouterr().out)[-1]
    checked = client.post('/api/sms/verify',json={'ticket':flow['ticket'],'code':code})
    assert checked.status_code == 200
    assert checked.json()['sms_factor'] != old_factor
    response = client.post('/api/security/commit',json={**proof(flow,key),'envelope':env})
    assert response.status_code == 200
    assert client.get('/api/accounts',headers=hdr(session)).status_code == 401
    assert client.post('/api/sms/send',json={'ticket':stale['ticket']}).status_code == 409


def test_additive_migration_preserves_existing_user_and_account(tmp_path):
    path = tmp_path/'old-schema.db'
    key = ed25519.Ed25519PrivateKey.generate()
    env = envelope(key)
    values = {'id':'existing-v2-user','handle':'existing-v2-user',**env}
    with sqlite3.connect(path) as con:
        con.executescript(SCHEMA)
        con.execute(f"INSERT INTO users ({','.join(values)}) VALUES ({','.join('?' for _ in values)})",tuple(values.values()))
        con.execute('INSERT INTO accounts VALUES (?,?,?,?,?,?,?,?)',('synthetic-id','existing-v2-user','opaque-metadata','public-nonce',0,1,1,0))
    with TestClient(create_app(path,otp_provider=DevelopmentOTPProvider(),sms_protector=SMSFactorProtector(secrets.token_bytes(32)))) as client:
        flow = client.post('/api/login/start',json={'handle':'existing-v2-user'}).json()
        assert flow['envelope']['auth_method'] == 'legacy'
        assert flow['envelope']['encrypted_root_key'] == env['encrypted_root_key']
        response = client.post('/api/login/complete',json=proof(flow,key))
        assert response.status_code == 200
        accounts = client.get('/api/accounts',headers=hdr(response.json())).json()
        assert accounts[0]['account_id'] == 'synthetic-id' and accounts[0]['encrypted_metadata'] == 'opaque-metadata'


def test_twilio_contract_approved_only_and_fail_closed():
    p, request = sdk_provider()
    sid = p.send('+12025550123')
    assert request.call_args.kwargs['data'] == {'To':'+12025550123','Channel':'sms'}
    request.return_value = Response(200,json.dumps({'sid':sid,'status':'approved','valid':False}))
    assert p.verify('+12025550123',sid,'123456')
    assert request.call_args.kwargs['data'] == {'Code':'123456','VerificationSid':sid}
    request.return_value = Response(200,json.dumps({'sid':sid,'status':'pending','valid':True}))
    assert not p.verify('+12025550123',sid,'123456')
    with pytest.raises(ValueError): TwilioVerifyProvider('', '', '')


@pytest.mark.parametrize('status,code,checking,expected,message',[
    (400,21608,False,400,'pre-verified'),
    (401,20003,False,503,'authentication'),
    (404,20404,False,503,'Service was not found'),
    (404,20404,True,401,'expired'),
    (429,60202,True,429,'Too many verification attempts'),
    (429,60203,False,429,'limit reached'),
    (429,60212,False,429,'limit reached'),
    (400,60200,False,422,'phone number'),
    (403,575001,False,403,'trial account'),
    (500,99999,False,502,'Unable to complete'),
])
def test_sdk_errors_are_safe_actionable(status,code,checking,expected,message):
    p, request = sdk_provider()
    request.return_value=Response(status,json.dumps({'code':code,'message':'private-provider-detail-never-return','more_info':'https://example.invalid/private'}))
    with pytest.raises(Exception) as caught:
        p.verify('+12025550123','VE'+'c'*32,'123456') if checking else p.send('+12025550123')
    assert caught.value.status_code == expected
    assert message.lower() in caught.value.detail.lower()
    assert 'private-provider-detail' not in caught.value.detail and 'synthetic-test-token' not in caught.value.detail
    if expected==429: assert int(caught.value.headers['Retry-After']) > 0


def test_sdk_network_failure_and_sdk_logging_disabled():
    from requests.exceptions import Timeout
    p, request=sdk_provider(); request.side_effect=Timeout('private-transport-error')
    with pytest.raises(Exception) as caught: p.send('+12025550123')
    assert caught.value.status_code == 502 and 'private-transport-error' not in caught.value.detail
    actual = TwilioVerifyProvider('AC'+'a'*32,'synthetic-test-token','VA'+'b'*32)
    assert actual.client.http_client.logger.disabled
    assert actual.client.http_client.timeout == 15


def test_real_mode_api_through_mocked_sdk_approval_releases_factor_only_after_check(tmp_path):
    p, request=sdk_provider()
    with TestClient(create_app(tmp_path/'mock-sdk.db',otp_provider=p,sms_protector=SMSFactorProtector(secrets.token_bytes(32)))) as client:
        assert client.get('/api/auth/config').json()['real_sms'] is True
        flow=client.post('/api/register/start',json={'handle':'sdk-synthetic-user'}).json()
        body={'ticket':flow['ticket'],'country_code':'+1','mobile_number':'2025550123'}
        sent=client.post('/api/sms/send',json=body)
        assert sent.status_code == 200 and sent.json()['status']=='pending'
        assert sent.json()['resend_after_seconds']==30 and 'sms_factor' not in sent.json()
        blocked=client.post('/api/sms/send',json=body)
        assert blocked.status_code==429 and int(blocked.headers['Retry-After'])>=29
        request.return_value=Response(200,json.dumps({'sid':'VE'+'c'*32,'status':'pending'}))
        assert client.post('/api/sms/verify',json={'ticket':flow['ticket'],'code':'123456'}).status_code==401
        request.return_value=Response(200,json.dumps({'sid':'VE'+'c'*32,'status':'approved'}))
        checked=client.post('/api/sms/verify',json={'ticket':flow['ticket'],'code':'123456'})
        assert checked.status_code==200 and checked.json()['status']=='approved'
        assert len(decode(checked.json()['sms_factor']))==32
        assert client.post('/api/sms/verify',json={'ticket':flow['ticket'],'code':'123456'}).status_code==401


def test_real_sms_configuration_never_silently_falls_back(tmp_path, monkeypatch):
    monkeypatch.setenv('V2_OTP_PROVIDER','twilio')
    for key in ['TWILIO_ACCOUNT_SID','TWILIO_AUTH_TOKEN','TWILIO_VERIFY_SERVICE_SID','V2_SMS_FACTOR_KEY']:
        monkeypatch.delenv(key,raising=False)
    with pytest.raises(ValueError): configured_provider()
    provider=TwilioVerifyProvider('AC'+'a'*32,'synthetic-token','VA'+'b'*32)
    with pytest.raises(ValueError): configured_protector(provider,tmp_path/'database.db')
    assert not (tmp_path/'development-sms-factor.key').exists()


@pytest.mark.parametrize('country,mobile', [('+0', '123456789'), ('91', '123456789'), ('+91', '12x'), ('+123', '12345678901234')])
def test_phone_validation(country, mobile):
    with pytest.raises(Exception): phone_number(country, mobile)


@pytest.mark.parametrize('country,mobile', [('+91','6000000000'),('+91','+916000000000'),('+1','+12025550123')])
def test_e164_input_is_not_prefixed_twice(country,mobile):
    result=phone_number(country,mobile)
    assert result == (mobile if mobile.startswith('+') else country+mobile)


@pytest.mark.parametrize('mobile',['','06000000000','916000000000','+91 6000000000','+12025550123'])
def test_india_malformed_missing_or_mismatched_phone_rejected(mobile):
    with pytest.raises(Exception): phone_number('+91',mobile)
