import sys
import os
import secrets
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
if (ROOT / '.deps').exists(): sys.path.insert(0, str(ROOT / '.deps'))
# Automated tests never use the real provider or the user's server factor key.
os.environ['V2_OTP_PROVIDER'] = 'development'
os.environ['V2_SMS_FACTOR_KEY'] = secrets.token_urlsafe(32)
