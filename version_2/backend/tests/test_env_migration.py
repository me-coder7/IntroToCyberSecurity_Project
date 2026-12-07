import base64
import importlib.util
from pathlib import Path
import pytest
from dotenv import dotenv_values

spec=importlib.util.spec_from_file_location('sms_env_migration',Path(__file__).resolve().parents[1]/'tools/configure_sms_env.py')
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)

def test_private_env_migration_preserves_key_and_restores_shareable_template(tmp_path,capsys):
    token='synthetic-token-for-config-test'
    (tmp_path/'.env.example').write_text(f'TWILIO_ACCOUNT_SID=AC{"a"*32}\nTWILIO_AUTH_TOKEN={token}\nTWILIO_VERIFY_SERVICE_SID=VA{"b"*32}\nV2_OTP_PROVIDER=development\nV2_SMS_FACTOR_KEY=\n')
    (tmp_path/'data').mkdir(); old=bytes(range(32)); (tmp_path/'data/development-sms-factor.key').write_bytes(old)
    module.migrate(tmp_path)
    values=dotenv_values(tmp_path/'.env')
    assert values['V2_OTP_PROVIDER']=='twilio' and values['TWILIO_AUTH_TOKEN']==token
    assert base64.urlsafe_b64decode(values['V2_SMS_FACTOR_KEY']+'=')==old
    assert token not in (tmp_path/'.env.example').read_text()
    assert token not in capsys.readouterr().out
    assert (tmp_path/'data/development-sms-factor.key').read_bytes()==old

def test_existing_private_config_is_never_overwritten(tmp_path):
    (tmp_path/'.env').write_text('unchanged')
    with pytest.raises(ValueError): module.migrate(tmp_path)
    assert (tmp_path/'.env').read_text()=='unchanged'
