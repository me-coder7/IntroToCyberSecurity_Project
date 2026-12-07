"""Read-only Verify Service check. Never sends SMS or prints credentials/phone/code."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT)); sys.path.insert(0,str(ROOT/'.deps'))
from dotenv import load_dotenv
load_dotenv(ROOT/'.env',override=False)
from fastapi import HTTPException
from app.otp import configured_provider
import twilio

def check():
    report={'sdk_loaded':True,'sdk_version':twilio.__version__,'real_sms_selected':False,'credentials_detected':False,'verify_service_detected':False,'service_reachable':False,'sends_sms':False}
    try:
        provider=configured_provider()
        if provider.mode != 'twilio':
            raise ValueError('Real SMS mode is not selected. Set V2_OTP_PROVIDER=twilio in the private backend .env.')
        report.update(real_sms_selected=True,credentials_detected=True,verify_service_detected=True)
        service=provider.call(provider.service.fetch)
        report['service_reachable']=True
        report['service_code_length']=service.code_length
        report['six_digit_code_configured']=service.code_length==6
        if service.code_length != 6:
            report['error']='Configure a six-digit verification code for this Verify Service to match the application.'
    except HTTPException as exc:
        report.update(error=exc.detail,http_status=exc.status_code)
    except ValueError:
        report['error']='Real SMS configuration is missing or invalid; check the private backend .env.'
    except Exception:
        report['error']='Service check failed. No provider exception/secret details have been printed.'
    return report

if __name__=='__main__':
    result=check()
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['service_reachable'] and result.get('six_digit_code_configured') else 1)
