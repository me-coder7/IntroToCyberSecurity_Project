import json
import secrets
import pytest
from app.ceremonies import encode
from app.webauthn_service import WebAuthnService

def test_phone_transports_returned_without_changing_credential_or_verification():
    service = WebAuthnService('localhost', 'http://localhost:5174')
    identifier = encode(secrets.token_bytes(32))
    credential = {'credential_id':identifier, 'transports':json.dumps(['hybrid','internal'])}
    options = service.authentication_options(credential)
    assert options['allowCredentials'] == [{'id':identifier,'type':'public-key','transports':['hybrid','internal']}]
    assert options['userVerification'] == 'required'
    assert options['rpId'] == 'localhost'
    assert options['timeout'] == 120000
    assert options['challenge'] != service.authentication_options(credential)['challenge']
    assert service.registration_options('synthetic-id', 'synthetic-user')['timeout'] == 120000

@pytest.mark.parametrize('stored', [None, '', '[]', 'invalid JSON', '{}', '[4]'])
def test_legacy_or_invalid_transport_hints_do_not_remove_the_credential_restriction(stored):
    service = WebAuthnService('localhost', 'http://localhost:5174')
    identifier = encode(secrets.token_bytes(32))
    options = service.authentication_options({'credential_id':identifier, 'transports':stored})
    assert options['allowCredentials'] == [{'id':identifier,'type':'public-key'}]
    assert options['userVerification'] == 'required'
