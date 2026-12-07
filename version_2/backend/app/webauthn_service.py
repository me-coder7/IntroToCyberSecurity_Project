import json
from webauthn import (generate_registration_options, generate_authentication_options,
                     verify_registration_response, verify_authentication_response, options_to_json)
from webauthn.helpers.structs import (AuthenticatorSelectionCriteria, UserVerificationRequirement,
                                     PublicKeyCredentialDescriptor, ResidentKeyRequirement)
from .ceremonies import encode, decode

class WebAuthnService:
    # Allow time to scan a browser-owned QR and unlock a nearby phone. The
    # browser may adjust this hint; the server's five-minute ceremony still expires.
    timeout_ms = 120000
    def __init__(self, rp_id, origin):
        self.rp_id, self.origin = rp_id, origin

    def registration_options(self, uid, handle):
        options = generate_registration_options(
            rp_id=self.rp_id, rp_name='Research Password Manager V2', user_id=uid.encode(),
            user_name=handle, timeout=self.timeout_ms, authenticator_selection=AuthenticatorSelectionCriteria(
                user_verification=UserVerificationRequirement.REQUIRED,
                resident_key=ResidentKeyRequirement.PREFERRED))
        return json.loads(options_to_json(options))

    def verify_registration(self, credential, challenge):
        result = verify_registration_response(credential=credential, expected_challenge=decode(challenge),
            expected_rp_id=self.rp_id, expected_origin=self.origin, require_user_verification=True)
        return dict(credential_id=encode(result.credential_id), public_key=encode(result.credential_public_key),
                    sign_count=result.sign_count, transports=json.dumps(credential.get('response', {}).get('transports', [])), prf_supported=0)

    def authentication_options(self, credential):
        options = generate_authentication_options(rp_id=self.rp_id,
            allow_credentials=[PublicKeyCredentialDescriptor(id=decode(credential['credential_id']))],
            user_verification=UserVerificationRequirement.REQUIRED, timeout=self.timeout_ms)
        result = json.loads(options_to_json(options))
        try:
            transports = json.loads(credential.get('transports') or '[]')
        except (ValueError, TypeError):
            transports = []
        # Preserve the authenticator's stored hints, including hybrid. Never
        # force a phone-only transport or expand the credential allow-list.
        if isinstance(transports, list) and transports and all(isinstance(t, str) for t in transports):
            result['allowCredentials'][0]['transports'] = transports
        return result

    def verify_authentication(self, response, challenge, credential):
        if response.get('id') != credential['credential_id']:
            raise ValueError('Wrong credential')
        result = verify_authentication_response(credential=response, expected_challenge=decode(challenge),
            expected_rp_id=self.rp_id, expected_origin=self.origin,
            credential_public_key=decode(credential['public_key']),
            credential_current_sign_count=credential['sign_count'], require_user_verification=True)
        return result.new_sign_count
